"""A small rate limiter: at most `limit` calls per `seconds` for each key.

Counts live in this process's memory. Use Redis if you run several processes.
"""
import time
from collections import defaultdict, deque

from flask import abort, current_app, request

calls = defaultdict(deque)


def limit(name, limit, seconds, who=None):
    if current_app.config.get("TESTING") and not current_app.config.get("TEST_LIMITS"):
        return
    key, moment = (name, who or request.remote_addr), time.monotonic()
    recent = calls[key]
    while recent and moment - recent[0] > seconds:
        recent.popleft()
    if len(recent) >= limit:
        abort(429, "Too many tries in a short time. Wait a little and try again.")
    recent.append(moment)
    if len(calls) > 5000:  # forget old visitors, so memory can't grow without end
        for old in [k for k, v in calls.items() if not v or moment - v[-1] > 3600]:
            del calls[old]
