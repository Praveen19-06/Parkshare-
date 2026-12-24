"""Finding spaces, working out when they are free, and what they cost."""
from datetime import datetime, time, timedelta

from . import db
from .filters import FEATURES, VEHICLES
from .places import AREAS, distance_km
from .timeutil import minute_label, now

DAY = 1440
EVERY_DAY = 127
# always_open isn't a column. It means open 24 hours, all week.
FEATURE_SQL = {**{f: f"s.{f}" for f in FEATURES},
               "always_open": f"(s.open_minute = 0 AND s.close_minute = {DAY} AND s.open_days = {EVERY_DAY})"}
# A bay is taken by a confirmed booking, or by one whose driver still has time left to pay.
HOLDS_A_BAY = "(status = 'confirmed' OR (status = 'pending' AND hold_expires_at > %s))"


def peak_overlap(bookings, start, end):
    """The most bookings that are in the space at any one moment between start and end.

    Counting every booking that touches the window would be too strict: two
    back-to-back bookings use one bay, not two. So walk through arrivals and
    departures in order, handling a departure before an arrival at the same time.
    """
    events = []
    for b_start, b_end in bookings:
        if b_start < end and b_end > start:
            events += [(max(b_start, start), 1), (min(b_end, end), -1)]
    here = peak = 0
    for _, change in sorted(events):
        here += change
        peak = max(peak, here)
    return peak


def closed_on(space, day):
    """Closed all day: a weekday the owner doesn't open, or a date they blocked."""
    closed_days = (space.get("closed_days") or "").split(",")
    return not space["open_days"] >> day.weekday() & 1 or day.isoformat() in closed_days


def problem(space, start, end, at=None):
    """Why this space's own rules don't allow the window, or None if they do."""
    at = at or now()
    length = end - start
    if space["notice_minutes"] and start < at + timedelta(minutes=space["notice_minutes"]):
        return f"The owner needs {duration_label(space['notice_minutes'])} notice before you arrive."
    if length < timedelta(minutes=space["min_minutes"]):
        return f"The shortest booking here is {duration_label(space['min_minutes'])}."
    if length > timedelta(hours=space["max_hours"]):
        return f"The longest booking here is {space['max_hours']} hours."
    day, last = start.date(), (end - timedelta(minutes=1)).date()
    while day <= last:
        if closed_on(space, day):
            return f"The space is closed on {day:%A} {day.day} {day:%b}."
        day += timedelta(days=1)
    opens, closes = space["open_minute"], space["close_minute"]
    if (opens, closes) != (0, DAY):
        midnight = datetime.combine(start.date(), time())
        if start < midnight + timedelta(minutes=opens) or end > midnight + timedelta(minutes=closes):
            return f"The space is closed for part of that time. It opens {minute_label(opens)} to {minute_label(closes)}."
    return None


def duration_label(minutes):
    hours, rest = divmod(int(minutes), 60)
    parts = [f"{hours} hour{'s' if hours != 1 else ''}"] if hours else []
    return " ".join(parts + ([f"{rest} minutes"] if rest else [])) or "0 minutes"


def full_periods(space, bookings, day):
    """Minutes of the day when every bay is taken, as [from, to] pairs for the day strip."""
    midnight = datetime.combine(day, time())
    marks = {0, DAY}
    todays = []
    for b_start, b_end in bookings:
        a = max(0, int((b_start - midnight).total_seconds() // 60))
        z = min(DAY, int((b_end - midnight).total_seconds() // 60))
        if a < z:
            todays.append((a, z))
            marks |= {a, z}
    marks = sorted(marks)
    full = []
    for a, z in zip(marks, marks[1:]):
        if sum(s <= a and e >= z for s, e in todays) >= space["capacity"]:
            if full and full[-1][1] == a:
                full[-1][1] = z
            else:
                full.append([a, z])
    return full


def calendar(space, days=14):
    """The next days with a simple state for each: closed, full, busy or free."""
    first = now().date()
    begin = datetime.combine(first, time())
    booked = bookings_for([space["space_id"]], begin, begin + timedelta(days=days))[space["space_id"]]
    out = []
    for i in range(days):
        day = first + timedelta(days=i)
        full = full_periods(space, booked, day)
        open_minutes = space["close_minute"] - space["open_minute"]
        taken = sum(max(0, min(z, space["close_minute"]) - max(a, space["open_minute"])) for a, z in full)
        state = "closed" if closed_on(space, day) else "full" if taken >= open_minutes else "busy" if taken else "free"
        out.append({"day": day, "state": state})
    return out


def bookings_for(space_ids, start, end):
    """Bookings that hold a bay during the period, grouped by space."""
    grouped = {space_id: [] for space_id in space_ids}
    if grouped:
        marks = ", ".join(["%s"] * len(grouped))
        for b in db.rows(
            f"""SELECT space_id, starts_at, ends_at FROM bookings
                 WHERE {HOLDS_A_BAY} AND space_id IN ({marks})
                   AND starts_at < %s AND ends_at > %s""", (now(), *grouped, end, start)):
            grouped[b["space_id"]].append((b["starts_at"], b["ends_at"]))
    return grouped


SELECT = """SELECT s.*, u.name AS owner_name, u.created_at AS owner_since,
                   (SELECT ROUND(AVG(stars), 1) FROM ratings r WHERE r.space_id = s.space_id) AS rating,
                   (SELECT COUNT(*) FROM ratings r WHERE r.space_id = s.space_id) AS rating_count,
                   (SELECT GROUP_CONCAT(c.day) FROM space_closures c WHERE c.space_id = s.space_id) AS closed_days,
                   (SELECT p.filename FROM space_photos p WHERE p.space_id = s.space_id ORDER BY p.photo_id LIMIT 1) AS photo
              FROM spaces s JOIN users u ON u.user_id = s.owner_id"""


def get(space_id):
    return db.row(f"{SELECT} WHERE s.space_id = %s", (space_id,))


def photos(space_id):
    return db.rows("SELECT photo_id, filename FROM space_photos WHERE space_id = %s ORDER BY photo_id", (space_id,))


def centre(filters):
    """The point distances are measured from, or None for all of Chennai."""
    if filters["area"]:
        return AREAS[filters["area"]][:2]
    return (filters["lat"], filters["lng"]) if filters["lat"] is not None else None


def search(filters):
    """Spaces that are open and have a free bay for the whole window."""
    where, params = ["s.is_active AND NOT s.is_blocked"], []
    point = centre(filters)
    if point:
        # A cheap box first, so the database skips the far side of the city.
        reach = filters["max_km"] / 108
        where.append("s.latitude BETWEEN %s AND %s AND s.longitude BETWEEN %s AND %s")
        params += [point[0] - reach, point[0] + reach, point[1] - reach, point[1] + reach]
    if filters["max_price"]:
        where.append("s.price_per_hour <= %s")
        params.append(filters["max_price"])
    if filters["min_price"]:
        where.append("s.price_per_hour >= %s")
        params.append(filters["min_price"])
    if filters["setting"]:
        where.append("s.indoor" if filters["setting"] == "indoor" else "NOT s.indoor")
    fits = VEHICLES[VEHICLES.index(filters["vehicle"]):]
    where.append(f"s.largest_vehicle IN ({', '.join(['%s'] * len(fits))})")
    params += fits
    where += [FEATURE_SQL[feature] for feature in filters["features"]]

    found = db.rows(f"{SELECT} WHERE {' AND '.join(where)}", params)
    start, end = filters["start"], filters["end"]
    midnight = datetime.combine(start.date(), time())
    taken = bookings_for([s["space_id"] for s in found], midnight, max(end, midnight + timedelta(days=1)))

    results = []
    for s in found:
        km = distance_km(*point, float(s["latitude"]), float(s["longitude"])) if point else None
        if km is not None and km > filters["max_km"]:
            continue
        booked = taken[s["space_id"]]
        free = s["capacity"] - peak_overlap(booked, start, end)
        if free < 1 or problem(s, start, end):
            continue
        results.append(summary(s, km, free, full_periods(s, booked, start.date()), price(s, start, end)))
    return sort_results(results, filters["sort"])


def sort_results(results, sort):
    near = lambda r: r["km"] if r["km"] is not None else 0
    dearest = max((r["total"] for r in results), default=1)
    furthest = max(map(near, results), default=0) or 1

    def recommended(r):
        """Lower is better: mostly how far, then how much, then how well rated (3.5 if unrated)."""
        return 0.45 * near(r) / furthest + 0.35 * r["total"] / dearest + 0.2 * (5 - (r["rating"] or 3.5)) / 4

    order = {
        "recommended": recommended,
        "distance": lambda r: (near(r), r["price_per_hour"]),
        "price": lambda r: (r["total"], near(r)),
        "rating": lambda r: (-(r["rating"] or 0), near(r)),
    }
    return sorted(results, key=order[sort])


def price(space, start, end):
    """The parking charge. Hourly, per half hour rounded up, unless a day or overnight rate is lower."""
    half_hours = -(-int((end - start).total_seconds()) // 1800)
    rate = float(space["price_per_hour"]) / 2
    total = rate * half_hours
    if space.get("price_per_day"):
        day_rate = float(space["price_per_day"])
        days, rest = divmod(half_hours, 48)
        total = min(total, days * day_rate + min(rest * rate, day_rate))
    # Overnight: arrive from 8 pm, leave by 9 am the next day.
    if (space.get("price_overnight") and start.hour >= 20 and end.date() == start.date() + timedelta(days=1)
            and end.time() <= time(9)):
        total = min(total, float(space["price_overnight"]))
    return round(total + float(space.get("extra_fee") or 0), 2)


def summary(s, km, free, full, total):
    return {
        "id": s["space_id"], "title": s["title"], "address": s["address"], "area": s["area"],
        "lat": float(s["latitude"]), "lng": float(s["longitude"]),
        "price_per_hour": float(s["price_per_hour"]), "total": total,
        "km": None if km is None else round(km, 1),
        # Streets are longer than a straight line (x1.3), walked at 5 km an hour.
        "walk": None if km is None else max(1, round(km * 1.3 / 5 * 60)),
        "free": free, "capacity": s["capacity"], "vehicle": s["largest_vehicle"], "type": s["parking_type"],
        "indoor": bool(s["indoor"]), "photo": s["photo"],
        "opens": s["open_minute"], "closes": s["close_minute"], "full": full,
        "features": features_of(s),
        "rating": float(s["rating"]) if s["rating"] else None, "rating_count": s["rating_count"],
    }


def features_of(s):
    always = (s["open_minute"], s["close_minute"], s["open_days"]) == (0, DAY, EVERY_DAY)
    return [f for f in FEATURES if (always if f == "always_open" else s[f])]
