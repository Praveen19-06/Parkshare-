"""Time helpers. The site runs on Chennai time, whatever the server's clock is set to."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

CHENNAI = ZoneInfo("Asia/Kolkata")


def now():
    return datetime.now(CHENNAI).replace(tzinfo=None, second=0, microsecond=0)


def next_half_hour(moment):
    return moment + timedelta(minutes=(-moment.minute) % 30)


def clock(moment):
    return minute_label(moment.hour * 60 + moment.minute)


def minute_label(minute):
    """540 -> '9 am', 1410 -> '11:30 pm', 1440 -> 'midnight'"""
    if minute in (0, 1440):
        return "midnight"
    hour, mins = divmod(minute, 60)
    suffix = "am" if hour < 12 else "pm"
    return f"{hour % 12 or 12}{f':{mins:02d}' if mins else ''} {suffix}"


def day_label(moment):
    days = (moment.date() - now().date()).days
    if days in (0, 1, -1):
        return {0: "Today", 1: "Tomorrow", -1: "Yesterday"}[days]
    return f"{moment:%a} {moment.day} {moment:%b}"
