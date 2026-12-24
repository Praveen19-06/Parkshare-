"""The search filters, and the checks every set of filters goes through.

The form, the rule-based parser and the language model all produce the same
plain dict. Nothing reaches the database until clean() has accepted it.
"""
from datetime import datetime, timedelta

from .places import AREAS, in_chennai, match_area
from .timeutil import next_half_hour, now

FEATURES = ("covered", "cctv", "guarded", "ev_charging", "step_free", "always_open")
VEHICLES = ("bike", "car", "suv")
SETTINGS = ("indoor", "outdoor")
SORTS = ("recommended", "distance", "price", "rating")
MAX_HOURS = 72
MAX_DAYS_AHEAD = 60
RADIUS_KM = 5


class FilterError(ValueError):
    pass


def parse_time(value, name):
    try:
        moment = datetime.fromisoformat(str(value))
    except ValueError:
        raise FilterError(f"{name} must be a date and time like 2026-01-31T18:00.") from None
    return moment.replace(tzinfo=None, second=0, microsecond=0)


def number(raw, name, label, low, high):
    if raw.get(name) in (None, ""):
        return None
    try:
        value = float(raw[name])
    except (TypeError, ValueError):
        raise FilterError(f"{label} must be a number.") from None
    if not low <= value <= high:
        raise FilterError(f"{label} must be between {low:g} and {high:g}.")
    return value


def choice(raw, name, label, allowed, default):
    if not raw.get(name):
        return default
    if raw[name] not in allowed:
        raise FilterError(f"{label} must be one of: {', '.join(allowed)}.")
    return raw[name]


def clean(raw, at=None):
    """Validate raw filters and fill in defaults. Raises FilterError with a fixable message."""
    at = at or now()
    out = {"area": None, "place": None, "lat": None, "lng": None}
    if raw.get("area"):
        out["area"] = match_area(raw["area"])
        if not out["area"]:
            raise FilterError(f"'{str(raw['area'])[:40]}' isn't an area we cover. Choose one of: {', '.join(AREAS)}.")
    elif raw.get("lat") not in (None, "") and raw.get("lng") not in (None, ""):
        out["lat"], out["lng"] = number(raw, "lat", "Latitude", -90, 90), number(raw, "lng", "Longitude", -180, 180)
        if not in_chennai(out["lat"], out["lng"]):
            raise FilterError("That place is outside Chennai, the only city we cover so far.")
        out["place"] = str(raw.get("place") or "your location")[:80]

    out["min_price"] = number(raw, "min_price", "The lowest price", 0, 10000) or None
    out["max_price"] = number(raw, "max_price", "The highest price", 1, 10000)
    if out["min_price"] and out["max_price"] and out["min_price"] > out["max_price"]:
        raise FilterError("The lowest price can't be more than the highest price.")
    out["max_km"] = number(raw, "max_km", "Distance", 0.2, 15) or RADIUS_KM
    out["vehicle"] = choice(raw, "vehicle", "Vehicle", VEHICLES, "car")
    out["setting"] = choice(raw, "setting", "Setting", SETTINGS, None)
    out["sort"] = choice(raw, "sort", "Sort", SORTS, "recommended")

    wanted = raw.get("features") or []
    if not isinstance(wanted, (list, tuple)) or any(f not in FEATURES for f in wanted):
        raise FilterError(f"Features must come from: {', '.join(FEATURES)}.")
    out["features"] = [f for f in FEATURES if f in wanted]

    start = parse_time(raw["start"], "Start") if raw.get("start") else next_half_hour(at)
    end = parse_time(raw["end"], "End") if raw.get("end") else start + timedelta(hours=2)
    out["start"], out["end"] = check_window(start, end, at)
    return out


def check_window(start, end, at=None):
    at = at or now()
    if start < at - timedelta(minutes=5):
        raise FilterError("The start time has already passed. Choose a later one.")
    if start > at + timedelta(days=MAX_DAYS_AHEAD):
        raise FilterError(f"You can book up to {MAX_DAYS_AHEAD} days ahead.")
    if end - start < timedelta(minutes=30):
        raise FilterError("The end time must be at least 30 minutes after the start.")
    if end - start > timedelta(hours=MAX_HOURS):
        raise FilterError(f"One booking can last up to {MAX_HOURS} hours.")
    return start, end


def to_json(filters):
    return {**filters, "start": filters["start"].isoformat(timespec="minutes"),
            "end": filters["end"].isoformat(timespec="minutes")}
