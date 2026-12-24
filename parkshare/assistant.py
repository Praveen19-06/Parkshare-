"""The parking assistant: a model that chooses tools, reads the results and decides what to do next.

    request -> model -> tool -> result -> model -> tool -> ... -> answer

Limits that don't depend on the model behaving:
- It gets five tool calls for each request.
- It can only talk about spaces that a tool returned. Others are cut from the answer.
- No tool can make a booking or a payment. prepare_booking only fills in the
  booking page, where the driver must review and confirm it.
- Tools run as the signed-in user, so it can't see anyone else's bookings.
"""
import json
import logging
import re
import time

import requests

from . import db, spaces
from .ask import TOOL, ModelError, ask, merge, post, system_prompt
from .booking import quote
from .filters import FilterError, clean, to_json
from .timeutil import minute_label, now

log = logging.getLogger(__name__)
MAX_TOOL_CALLS = 5
MAX_MESSAGE = 500

RULES = """

You are the ParkShare+ parking assistant, and you can take several steps.
- Use search_parking to find spaces. Read the results. If nothing fits, relax one thing, search again, and say what you relaxed.
  Never relax the vehicle, date or times. If nothing cheaper or closer exists, say so.
- For a question about spaces already shown, use get_space_details or compare_parking_spaces instead of a new search.
- When they want to book a space, call prepare_booking. It only opens a page for them to review.
  You can't book, pay or cancel. Never say something is booked, reserved, confirmed or paid for.
- Use get_user_bookings only for questions about their own bookings.
- Only mention spaces that a tool returned or that are listed as shown. Never invent a space, price or feature.
- Write each space as [#id], like [#12]. The page turns that into its name. Don't write the name yourself.
- Recommend one or two and say why, using the price, distance, features or rating.
- Answer in one to four short plain sentences, in the language they used. No markdown or tables.
- If the request isn't about parking, say what you can help with. Don't call a tool."""


def tool(name, description, properties, required=()):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": properties, "required": list(required)}}}


ID = {"type": "integer", "description": "The space's id"}
TOOLS = [
    TOOL,
    tool("get_space_details", "Price, features, hours and reviews of one space.", {"space_id": ID}, ["space_id"]),
    tool("compare_parking_spaces", "Compare 2 to 4 spaces side by side.",
         {"space_ids": {"type": "array", "items": {"type": "integer"}}}, ["space_ids"]),
    tool("prepare_booking", "Prepare a booking page for the driver to review, for the current search times. Books nothing.",
         {"space_id": ID}, ["space_id"]),
    tool("get_user_bookings", "The signed-in driver's own upcoming and recent bookings.", {}),
]


class Turn:
    """Everything one request can see and change."""

    def __init__(self, user, current, shown, at):
        self.user, self.at = user, at
        self.current = current                          # filters as plain JSON, or None
        self.known = {s["space_id"] for s in shown}     # ids the model may talk about
        self.results, self.proposal, self.tools_used, self.tokens = None, None, [], 0

    def filters(self):
        return clean(merge(self.current, {}, self.at), self.at)

    def space(self, space_id):
        found = spaces.get(space_id) if space_id in self.known else None
        if not found:
            raise ToolError(f"No space {space_id} has been shown. Search first.")
        return found

    # --- Tools. Each returns plain data for the model to read. ---

    def search_parking(self, **raw):
        if self.results is not None:  # Searching again to relax something: a car can't become a bike
            raw["vehicle"] = self.current["vehicle"]
        filters = clean(merge(self.current, raw, self.at), self.at)
        self.results = spaces.search(filters)
        self.current = to_json(filters)
        self.known |= {r["id"] for r in self.results[:6]}
        return {"filters_used": {k: v for k, v in self.current.items() if v not in (None, [])},
                "total_found": len(self.results), "spaces": [brief(r) for r in self.results[:6]]}

    def get_space_details(self, space_id):
        s, f = self.space(space_id), self.filters()
        reviews = db.rows("SELECT stars, comment FROM ratings WHERE space_id = %s AND comment IS NOT NULL ORDER BY created_at DESC LIMIT 3",
                          (space_id,))
        return {**facts(s, f), "about": s["description"], "reviews": reviews,
                "can_book_current_times": spaces.problem(s, f["start"], f["end"]) or "allowed by the owner's rules"}

    def compare_parking_spaces(self, space_ids):
        if not isinstance(space_ids, list) or not 2 <= len(space_ids) <= 4:
            raise ToolError("Give 2 to 4 space ids.")
        filters = self.filters()
        return [facts(self.space(i), filters) for i in space_ids]

    def prepare_booking(self, space_id):
        s, f = self.space(space_id), self.filters()
        rule = spaces.problem(s, f["start"], f["end"])
        if rule:
            raise ToolError(rule)
        if not any(r["id"] == space_id for r in spaces.search({**f, "area": None, "lat": None, "min_price": None, "max_price": None,
                                                               "features": [], "setting": None})):
            raise ToolError("That space is full, or doesn't fit the vehicle, for those times.")
        times = to_json(f)
        self.proposal = {"space_id": space_id, "title": s["title"], "start": times["start"], "end": times["end"],
                         "vehicle": f["vehicle"], "total": quote(s, f["start"], f["end"])["total"]}
        return {**self.proposal, "status": "NOT booked. The driver must review and confirm it on the page."}

    def get_user_bookings(self):
        if not self.user:
            raise ToolError("They aren't signed in. Ask them to sign in to see their bookings.")
        found = db.rows("""SELECT b.booking_id, b.status, b.starts_at, b.ends_at, b.total_price, b.pay_method, s.title
                             FROM bookings b JOIN spaces s ON s.space_id = b.space_id
                            WHERE b.user_id = %s AND b.status IN ('confirmed', 'cancelled')
                            ORDER BY b.starts_at DESC LIMIT 6""", (self.user["user_id"],))
        return [{**b, "ended": b["ends_at"] <= self.at} for b in found]


class ToolError(Exception):
    pass


def brief(r):
    keep = {k: r[k] for k in ("id", "title", "area", "price_per_hour", "total", "km", "free", "features", "indoor", "rating")}
    return {k: v for k, v in keep.items() if v is not None}


def facts(s, filters):
    return {"id": s["space_id"], "title": s["title"], "area": s["area"], "price_per_hour": float(s["price_per_hour"]),
            "total_for_current_times": spaces.price(s, filters["start"], filters["end"]),
            "features": spaces.features_of(s), "indoor": bool(s["indoor"]), "largest_vehicle": s["largest_vehicle"],
            "hours": f"{minute_label(s['open_minute'])} to {minute_label(s['close_minute'])}",
            "rating": float(s["rating"]) if s["rating"] else None, "rating_count": s["rating_count"]}


def run_tool(turn, name, arguments):
    """Run one tool. A mistake goes back to the model as text it can fix."""
    if name not in {t["function"]["name"] for t in TOOLS}:
        return {"error": f"There is no tool called {str(name)[:40]}."}
    turn.tools_used.append(name)
    try:
        arguments = json.loads(arguments or "{}")
        if not isinstance(arguments, dict):
            raise ToolError("The arguments must be an object.")
        return getattr(turn, name)(**arguments)
    except (ToolError, FilterError) as error:
        return {"error": str(error)}
    except (TypeError, ValueError):
        return {"error": "Those arguments don't fit this tool. Check their names and types."}


def call_agent(messages, config, may_use_tools):
    try:
        return post(config, {"messages": messages, "tools": TOOLS, "tool_choice": "auto" if may_use_tools else "none"})
    except requests.RequestException as error:
        raise ModelError(f"request failed: {type(error).__name__}") from error


def chat(message, history, current, shown_ids, user, config, at=None, call=call_agent):
    """Answer one message. Returns a dict the page can show."""
    at, began = at or now(), time.perf_counter()
    message = " ".join(message.split())[:MAX_MESSAGE]
    shown = [s for s in (spaces.get(i) for i in shown_ids[:6]) if s and s["is_active"] and not s["is_blocked"]]
    if current:
        current = to_json(clean(merge(current, {}, at), at))
    turn = Turn(user, current, shown, at)
    if config.get("LLM_API_KEY"):
        try:
            text = run(turn, message, history, shown, config, call)
            source = "ai"
        except ModelError as error:
            log.warning("Assistant failed, using rules: %s", error)
            text = None
    else:
        text = None
    if text is None:
        text, source = by_rules(turn, message, shown), "rules"

    text, picks = check_answer(text, turn)
    return {"text": text, "picks": picks, "filters": turn.current, "results": turn.results, "proposal": turn.proposal,
            "source": source, "tools": turn.tools_used, "tokens": turn.tokens, "ms": round((time.perf_counter() - began) * 1000)}


def run(turn, message, history, shown, config, call):
    context = with_price(turn.current, shown)
    system = system_prompt(turn.at, context) + RULES
    if shown:
        system += "\nSpaces shown now: " + json.dumps([facts(s, turn.filters()) for s in shown], ensure_ascii=False)
    messages = [{"role": "system", "content": system}, *history, {"role": "user", "content": message}]

    used = 0
    while True:
        reply = call(messages, config, used < MAX_TOOL_CALLS)
        turn.tokens += (reply.get("usage") or {}).get("total_tokens", 0)
        try:
            answer = reply["choices"][0]["message"]
        except (KeyError, IndexError, TypeError) as error:
            raise ModelError("unusable reply") from error
        wanted = (answer.get("tool_calls") or []) if used < MAX_TOOL_CALLS else []
        if not wanted:
            if not (answer.get("content") or "").strip():
                raise ModelError("empty answer")
            return answer["content"].strip()
        wanted = wanted[:MAX_TOOL_CALLS - used]
        messages.append({"role": "assistant", "content": answer.get("content"), "tool_calls": wanted})
        for one in wanted:
            used += 1
            result = run_tool(turn, one["function"]["name"], one["function"].get("arguments"))
            messages.append({"role": "tool", "tool_call_id": one.get("id", "call"),
                             "content": json.dumps(result, ensure_ascii=False, default=str)})


def with_price(current, shown):
    """Add the lowest price on screen, so "cheaper" has a number to beat."""
    if current and shown:
        return {**current, "shown_price": min(float(s["price_per_hour"]) for s in shown)}
    return current


def by_rules(turn, message, shown):
    """No model available: understand what we can and say so."""
    try:
        filters, _, _ = ask(message, {}, turn.at, with_price(turn.current, shown))
        turn.search_parking(**{k: v for k, v in to_json(filters).items() if v is not None})
    except FilterError as error:
        return str(error)
    turn.tools_used.clear()
    if not turn.results and "cheaper" in message.lower():
        return "Nothing cheaper is free for those times. Try other times, or fewer must-haves."
    if not turn.results:
        return "Nothing is free for that. Try a shorter time, a higher price or fewer must-haves."
    best = turn.results[0]
    return (f"The AI isn't available right now, so I matched your words with simple rules. I found {len(turn.results)}. "
            f"The first is [#{best['id']}] at ₹{best['total']:g} in total. Check that the filters match what you meant.")


CLAIMS = re.compile(r"\b(i(?:'ve| have)?|it(?:'s| is)|is|has been|have been|successfully)\s+(?:now\s+|just\s+|already\s+)?"
                    r"(booked|reserved|confirmed|paid|cancelled)\b", re.I)


def check_answer(text, turn):
    """Cut spaces no tool returned, and correct any claim that something was booked."""
    picks = []

    def check(match):
        space_id = int(match.group(1))
        if space_id not in turn.known:
            log.warning("Assistant mentioned unknown space %s", space_id)
            return "(a space I can't verify)"
        if space_id not in picks:
            picks.append(space_id)
        return f"[#{space_id}]"

    text = re.sub(r"[\[【(]?#(\d+)[\]】)]?", check, text.replace("**", ""))
    # Their own past bookings really can be confirmed, so only check answers that didn't look those up.
    if "get_user_bookings" not in turn.tools_used and CLAIMS.search(text):
        text = "Nothing has been booked. " + ("Check the details below, then confirm the booking yourself."
                                               if turn.proposal else "Tell me which space you want and I'll prepare it for you to confirm.")
    return text[:1200], picks
