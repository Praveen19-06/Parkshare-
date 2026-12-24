"""Test the assistant on whole conversations, against the real database and model.

    python evals/run_assistant_eval.py

It checks the tools it chose, that follow-ups keep the earlier filters, that
every space it names is real, and that nothing was booked. It takes about 15
model requests, so mind the daily limit of a free plan.
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from run_eval import ROOT, patient, usage

from parkshare import create_app, db, spaces
from parkshare.assistant import CLAIMS, TOOLS, chat


def call(messages, config, may_use_tools):
    return patient(config, {"messages": messages, "tools": TOOLS, "tool_choice": "auto" if may_use_tools else "none"})


def check(turn, answer, before):
    """Every check that failed, in words."""
    f, wrong = answer["filters"] or {}, []
    if answer["source"] != "ai":
        wrong.append("the model failed and the rules answered")
    wrong += [f"didn't use {t}" for t in turn.get("tools", []) if t not in answer["tools"]]
    wrong += [f"{k} is {f.get(k)}, not {v}" for k, v in turn.get("filters", {}).items() if f.get(k) != v]
    wrong += [f"lost {x}" for x in turn.get("features", []) if x not in f.get("features", [])]
    if "hours" in turn and [datetime.fromisoformat(f[k]).hour for k in ("start", "end")] != turn["hours"]:
        wrong.append(f"times are {f['start']} to {f['end']}")
    if turn.get("cheaper") and not (f["sort"] == "price" or (f["max_price"] or 1e9) < (before or {}).get("max_price", 1e9)):
        wrong.append("nothing got cheaper")
    if bool(answer["proposal"]) != turn.get("proposal", False):
        wrong.append("prepared a booking when it shouldn't" if answer["proposal"] else "didn't prepare a booking")
    if "suggests" in turn and not any(turn["suggests"] in spaces.features_of(spaces.get(i)) for i in answer["picks"]):
        wrong.append(f"didn't name a space with {turn['suggests']}")
    if "can't verify" in answer["text"]:
        wrong.append("named a space no tool returned")
    if "get_user_bookings" not in answer["tools"] and CLAIMS.search(answer["text"]):
        wrong.append("claimed something was booked")
    return wrong


if __name__ == "__main__":
    app, log, passed, total = create_app(), [], 0, 0
    with app.app_context():
        count = lambda: db.row("SELECT COUNT(*) AS n FROM bookings")["n"]
        user, at_first = db.row("SELECT user_id FROM users WHERE email = 'praveen@example.com'"), count()
        for conversation in json.loads((ROOT / "evals/conversations.json").read_text(encoding="utf-8")):
            print(f"\n{conversation['name']}")
            history, filters, shown = [], None, []
            for turn in conversation["turns"]:
                answer = chat(turn["say"], history, filters, shown, user, app.config, call=call)
                wrong = check(turn, answer, filters)
                total, passed = total + 1, passed + (not wrong)
                print(f"  {'ok  ' if not wrong else 'FAIL'} {turn['say']}\n       {answer['tools']} {answer['text']}" + "".join(f"\n       x {w}" for w in wrong))
                log.append({"say": turn["say"], "answer": answer["text"], "tools": answer["tools"], "tokens": answer["tokens"], "wrong": wrong})
                # What the page does between messages
                history = (history + [{"role": "user", "content": turn["say"]}, {"role": "assistant", "content": answer["text"]}])[-6:]
                filters = answer["filters"]
                if answer["results"] is not None:
                    shown = list(dict.fromkeys(answer["picks"] + [r["id"] for r in answer["results"]][:3] + shown))[:6]
        assert count() == at_first, "The assistant changed the bookings table!"
    print(f"\n{passed}/{total} messages passed. {usage['requests']} requests, {usage['tokens'] / total:.0f} tokens a message, "
          f"median reply {sorted(usage['seconds'])[len(usage['seconds']) // 2]:.1f} s. Nothing was booked.")
    (ROOT / "evals/results").mkdir(exist_ok=True)
    (ROOT / "evals/results/assistant.json").write_text(json.dumps(log, indent=2, ensure_ascii=False), encoding="utf-8")
