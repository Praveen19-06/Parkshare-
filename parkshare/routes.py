"""The home page, account overview, search, space pages and the assistant's API."""
from datetime import timedelta
from urllib.parse import urlencode

from flask import (Blueprint, abort, current_app, g, jsonify, redirect, render_template, request,
                   send_from_directory, session, url_for)

from . import booking, db, geocode, spaces
from .assistant import chat
from .auth import current_user, login_required
from .filters import FilterError, clean, to_json
from .limits import limit
from .places import AREAS
from .timeutil import next_half_hour, now

bp = Blueprint("routes", __name__)
FEATURE_LABELS = {"covered": "Covered", "cctv": "CCTV", "guarded": "Security guard", "ev_charging": "EV charging",
                  "step_free": "Accessible", "always_open": "Open 24/7"}
VEHICLE_LABELS = {"bike": "Two-wheeler", "car": "Car", "suv": "SUV"}
TYPE_LABELS = {"driveway": "Driveway", "garage": "Garage", "basement": "Basement", "lot": "Open lot", "shed": "Shed"}
SEARCH_FIELDS = ("area", "place", "lat", "lng", "start", "end", "min_price", "max_price", "max_km", "vehicle", "setting", "sort")


@bp.app_context_processor
def labels():
    return {"feature_labels": FEATURE_LABELS, "vehicle_labels": VEHICLE_LABELS, "type_labels": TYPE_LABELS, "areas": sorted(AREAS)}


@bp.after_app_request
def security_headers(response):
    pay = " https://checkout.razorpay.com" if request.endpoint == "trips.checkout" else ""
    policy = ("default-src 'self'; img-src 'self' data: blob: https://tile.openstreetmap.org; "
              f"style-src 'self' 'unsafe-inline'; script-src 'self'{pay}; "
              "frame-ancestors 'none'; form-action 'self'; base-uri 'self'; object-src 'none'")
    if pay:
        policy += ("; frame-src https://api.razorpay.com https://checkout.razorpay.com"
                   "; connect-src 'self' https://api.razorpay.com https://lumberjack.razorpay.com")
    response.headers["Content-Security-Policy"] = policy
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.endpoint != "static" and current_user():
        response.headers["Cache-Control"] = "no-store"  # The back button mustn't show a page after logging out
    return response


# --- Home and account ---

@bp.get("/")
def home():
    """The public front page. Everything it says about spaces is counted from the database."""
    start = next_half_hour(now())
    places = db.rows("""SELECT area, COUNT(*) AS spaces, MIN(price_per_hour) AS cheapest FROM spaces
                         WHERE is_active AND NOT is_blocked GROUP BY area ORDER BY spaces DESC, area LIMIT 12""")
    return render_template("home.html", places=places, start=start, end=start + timedelta(hours=2), policy=booking)


@bp.get("/account")
@login_required
def account():
    me, at = g.user["user_id"], now()
    upcoming = db.rows("""SELECT b.*, s.title, s.area FROM bookings b JOIN spaces s ON s.space_id = b.space_id
                           WHERE b.user_id = %s AND b.status = 'confirmed' AND b.ends_at > %s ORDER BY b.starts_at LIMIT 3""", (me, at))
    recent = db.rows("""SELECT b.*, s.title, s.area FROM bookings b JOIN spaces s ON s.space_id = b.space_id
                         WHERE b.user_id = %s AND (b.status = 'cancelled' OR (b.status = 'confirmed' AND b.ends_at <= %s))
                         ORDER BY b.starts_at DESC LIMIT 4""", (me, at))
    hosting = db.row("""SELECT COUNT(DISTINCT s.space_id) AS listings,
                               COUNT(CASE WHEN b.status = 'confirmed' AND b.ends_at > %s THEN 1 END) AS guests
                          FROM spaces s LEFT JOIN bookings b ON b.space_id = s.space_id WHERE s.owner_id = %s""", (at, me))
    return render_template(
        "dashboard.html", welcome=session.pop("welcome", None), at=at, upcoming=upcoming, recent=recent, hosting=hosting,
        favourites=favourite_spaces(me, 3),
        searches=db.rows("SELECT label, params FROM searches WHERE user_id = %s ORDER BY search_id DESC LIMIT 4", (me,)),
        news=db.rows("SELECT * FROM notifications WHERE user_id = %s ORDER BY notification_id DESC LIMIT 3", (me,)))


def favourite_spaces(user_id, limit_to=100):
    return db.rows(f"""{spaces.SELECT} JOIN favourites f ON f.space_id = s.space_id
                       WHERE f.user_id = %s AND NOT s.is_blocked ORDER BY f.created_at DESC LIMIT %s""", (user_id, limit_to))


# --- Search ---

def read_filters():
    raw = {k: request.args.get(k) for k in SEARCH_FIELDS}
    raw["features"] = request.args.getlist("features")
    return clean(raw)


def favourite_ids():
    user = current_user()
    return [f["space_id"] for f in db.rows("SELECT space_id FROM favourites WHERE user_id = %s", (user["user_id"],))] if user else []


@bp.get("/find")
def find():
    try:
        filters = read_filters()
    except FilterError:
        filters = clean({})
    return render_template("find.html", page={
        "filters": to_json(filters), "results": spaces.search(filters), "labels": FEATURE_LABELS,
        "types": TYPE_LABELS, "favourites": favourite_ids(), "signed_in": bool(g.user),
        "areas": {name: spot[:2] for name, spot in AREAS.items()}})


@bp.get("/api/spaces")
def api_spaces():
    limit("search", 120, 60)
    try:
        filters = read_filters()
    except FilterError as error:
        abort(400, str(error))
    if request.args.get("save") and current_user():
        remember_search(g.user["user_id"], filters)
    return jsonify(filters=to_json(filters), results=spaces.search(filters))


def remember_search(user_id, filters):
    """Keep the last few searches, without their times, which soon pass."""
    keep = {k: v for k, v in filters.items() if v not in (None, []) and k not in ("start", "end")
            and (k, v) not in (("max_km", 5), ("sort", "recommended"))}
    words = [filters["area"] or filters["place"] or "All of Chennai", VEHICLE_LABELS[filters["vehicle"]]]
    if filters["max_price"]:
        words.append(f"up to ₹{filters['max_price']:g} an hour")
    words += [FEATURE_LABELS[f] for f in filters["features"]]
    label = ", ".join(words)[:160]
    db.run("DELETE FROM searches WHERE user_id = %s AND label = %s", (user_id, label))
    db.run("INSERT INTO searches (user_id, label, params) VALUES (%s, %s, %s)", (user_id, label, urlencode(keep, doseq=True)[:500]))


@bp.get("/api/place")
def api_place():
    text = request.args.get("q", "").strip()
    if len(text) < 2:
        abort(400, "Type an area, street or landmark.")
    limit("place", 20, 60)
    try:
        found = geocode.find_place(text)
    except geocode.GeocodeError as error:
        abort(400, str(error))
    if not found:
        abort(400, f"Couldn't find “{text[:60]}” in Chennai. Try a nearby landmark or area.")
    return jsonify(found)


@bp.post("/api/assistant")
def api_assistant():
    body = request.get_json(silent=True) or {}
    message = str(body.get("message") or "").strip()
    if not message:
        abort(400, "Type what you need, like: covered parking in Adyar tomorrow 6 to 9pm.")
    limit("assistant", 15, 60)
    history = [{"role": turn["role"], "content": str(turn.get("text", ""))[:600]}
               for turn in list_of(body.get("history"), dict)[-6:] if turn.get("role") in ("user", "assistant")]
    try:
        answer = chat(message, history, body.get("filters") if isinstance(body.get("filters"), dict) else None,
                      list_of(body.get("shown"), int), current_user(), current_app.config)
    except FilterError as error:
        abort(400, str(error))
    names = {}
    for space_id in answer["picks"]:
        s = spaces.get(space_id)
        names[space_id] = {"title": s["title"], "price": float(s["price_per_hour"]), "area": s["area"]}
    current_app.logger.info("assistant source=%s tools=%s tokens=%s ms=%s",
                            answer["source"], answer["tools"], answer["tokens"], answer["ms"])
    return jsonify({**answer, "spaces": names})


def list_of(value, kind):
    return [v for v in value if isinstance(v, kind)] if isinstance(value, list) else []


# --- One space ---

def visible_space(space_id):
    """A space this visitor may see. Owners still see their own when it is paused or blocked."""
    found = spaces.get(space_id)
    if not found or (found["is_blocked"] and not (current_user() and found["owner_id"] == g.user["user_id"])):
        abort(404, "That parking space doesn't exist or was removed.")
    return found


@bp.get("/space/<int:space_id>")
def space(space_id):
    found = visible_space(space_id)
    try:
        filters = clean({k: request.args.get(k) for k in ("start", "end", "vehicle")})
    except FilterError:
        filters = clean({})
    reviews = db.rows("""SELECT r.stars, r.comment, r.created_at, u.name FROM ratings r
                           JOIN bookings b ON b.booking_id = r.booking_id JOIN users u ON u.user_id = b.user_id
                          WHERE r.space_id = %s ORDER BY r.created_at DESC LIMIT 20""", (space_id,))
    return render_template("space.html", s=found, photos=spaces.photos(space_id), filters=to_json(filters), reviews=reviews,
                           calendar=spaces.calendar(found), features=spaces.features_of(found), policy=booking,
                           is_favourite=space_id in favourite_ids())


@bp.get("/api/space/<int:space_id>/quote")
def api_quote(space_id):
    """The price and availability for some times, worked out on the server."""
    found = visible_space(space_id)
    limit("quote", 120, 60)
    try:
        filters = clean({k: request.args.get(k) for k in ("start", "end", "vehicle")})
        coupon = None
        if request.args.get("coupon"):
            if not current_user():
                abort(401, "Log in to use a coupon.")
            limit("coupon", 20, 300)
            coupon = booking.find_coupon(request.args["coupon"], g.user["user_id"])
    except (FilterError, booking.BookingError) as error:
        abort(400, str(error))
    start, end = filters["start"], filters["end"]
    day = start.replace(hour=0, minute=0)
    booked = spaces.bookings_for([space_id], day, max(end, day.replace(hour=23, minute=59)))[space_id]
    free = found["capacity"] - spaces.peak_overlap(booked, start, end)
    problem = spaces.problem(found, start, end)
    if spaces.VEHICLES.index(filters["vehicle"]) > spaces.VEHICLES.index(found["largest_vehicle"]):
        problem = f"This space only fits a {VEHICLE_LABELS[found['largest_vehicle']].lower()} or smaller."
    if not found["is_active"]:
        problem = "The owner has paused this space."
    return jsonify(cost=booking.quote(found, start, end, coupon), problem=problem or ("Every bay is taken for part of that time." if free < 1 else None),
                   free=max(0, free), duration=spaces.duration_label((end - start).total_seconds() // 60),
                   full=spaces.full_periods(found, booked, start.date()))


@bp.get("/photos/<name>")
def photo(name):
    response = send_from_directory(current_app.config["UPLOAD_DIR"], name, mimetype="image/jpeg")
    return response
