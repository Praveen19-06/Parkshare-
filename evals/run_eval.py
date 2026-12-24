"""Score the search parsers on the labelled queries.

    python evals/run_eval.py            both, if LLM_API_KEY is set
    python evals/run_eval.py rules      only the rule-based baseline
    python evals/run_eval.py holdout    the 15 queries that were never used to tune the prompt

A query counts as correct only if every field matches. Per-field scores show
where a parser goes wrong. The clock is fixed so the answers never change.
"""
import json
import os
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402

import requests  # noqa: E402

from parkshare.ask import TOOL, ModelError, ask_model, parse_rules, post  # noqa: E402
from parkshare.filters import FilterError, clean, to_json  # noqa: E402

NOW = datetime(2026, 1, 15, 10, 10)  # a Thursday
FIELDS = ("area", "start", "end", "min_price", "max_price", "max_km", "vehicle", "setting", "features", "sort")


def by_rules(query):
    return clean(parse_rules(query, NOW), NOW)


sys.stdout.reconfigure(encoding="utf-8")  # Windows terminals can't print ₹ otherwise
usage = {"requests": 0, "tokens": 0, "seconds": []}


def patient(config, body, tries=15):
    """Ask the model, waiting out the free plan's per-minute limit so it isn't scored as a wrong answer."""
    for _ in range(tries):
        began = time.perf_counter()
        try:
            reply = post(config, body)
        except requests.HTTPError as error:
            if error.response.status_code != 429:
                raise
            wait = float(error.response.headers.get("retry-after") or 10)
            if wait > 90:
                sys.exit(f"The model's daily limit is used up. Try again in {wait / 60:.0f} minutes.")
            time.sleep(wait + 1)
            continue
        usage["seconds"].append(time.perf_counter() - began)  # without the waiting
        usage["requests"] += 1
        usage["tokens"] += (reply.get("usage") or {}).get("total_tokens", 0)
        return reply
    raise ModelError("still busy")


def by_model(config):
    def call(messages, _config):
        return patient(config, {"messages": messages, "tools": [TOOL],
                                "tool_choice": {"type": "function", "function": {"name": "search_parking"}}})["choices"][0]["message"]
    return lambda query: ask_model(query, config, NOW, call)[0]


def score(name, parse, cases, label=""):
    exact, field_hits, tags, misses = 0, defaultdict(int), defaultdict(lambda: [0, 0]), []
    for case in cases:
        want = to_json(clean(case["expect"], NOW))
        try:
            got = to_json(parse(case["query"]))
        except (ModelError, FilterError) as error:
            got = {"error": str(error)}
        wrong = [f for f in FIELDS if got.get(f, "missing") != want[f]]
        for f in FIELDS:
            field_hits[f] += f not in wrong
        exact += not wrong
        for tag in case["tags"]:
            tags[tag][0] += not wrong
            tags[tag][1] += 1
        if wrong:
            misses.append({"query": case["query"], "error": got.get("error"),
                           "wrong": {f: {"want": want[f], "got": got.get(f)} for f in wrong}})

    total = len(cases)
    print(f"\n{name}: {exact}/{total} fully correct ({exact / total:.0%})")
    print("  by field: " + ", ".join(f"{f} {field_hits[f]}/{total}" for f in FIELDS))
    print("  by type:  " + ", ".join(f"{t} {a}/{b}" for t, (a, b) in sorted(tags.items())))
    if usage["requests"]:
        print(f"  median reply: {sorted(usage['seconds'])[usage['requests'] // 2]:.1f} s, tokens per query: {usage['tokens'] / total:.0f}")
    for miss in misses:
        print(f"  x {miss['query']}\n      {miss['error'] or miss['wrong']}")
    out = ROOT / "evals" / "results"
    out.mkdir(exist_ok=True)
    (out / f"{name.replace('/', '_').replace(' ', '_')}{label}.json").write_text(
        json.dumps({"parser": name, "exact": exact, "total": total, "fields": field_hits, "misses": misses,
                    "tokens_per_query": round(usage["tokens"] / total)},
                   indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    load_dotenv(ROOT / ".env")
    holdout = "holdout" in sys.argv[1:]
    cases = [json.loads(line) for line in (ROOT / f"evals/{'holdout' if holdout else 'queries'}.jsonl").read_text(encoding="utf-8").splitlines()]
    score("rules", by_rules, cases, "_holdout" if holdout else "")
    if "rules" not in sys.argv[1:]:
        if os.getenv("LLM_API_KEY"):
            config = {"LLM_API_KEY": os.environ["LLM_API_KEY"],
                      "LLM_BASE_URL": os.getenv("LLM_BASE_URL") or "https://api.groq.com/openai/v1",
                      "LLM_MODEL": os.getenv("LLM_MODEL") or "openai/gpt-oss-120b"}
            score(config["LLM_MODEL"], by_model(config), cases, "_holdout" if holdout else "")
        else:
            print("\nSet LLM_API_KEY in .env to score the language model too.")
