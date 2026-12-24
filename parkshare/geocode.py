"""Turn a typed street or landmark into a point on the map, using OpenStreetMap's Nominatim.

Its rules allow one request a second and ask sites to remember answers, so both
happen here. Known areas never leave the site.
"""
import logging
import threading
import time
from functools import lru_cache

import requests
from flask import current_app

from .places import AREAS, BOUNDS, in_chennai, match_area

log = logging.getLogger(__name__)
lock = threading.Lock()
last_call = 0.0


class GeocodeError(Exception):
    pass


def find_place(text):
    """Returns {"area": name} or {"place": label, "lat": .., "lng": ..}, or None if not found."""
    text = " ".join(text.split())[:120]
    area = match_area(text)
    if area:
        return {"area": area, "lat": AREAS[area][0], "lng": AREAS[area][1], "place": area}
    found = look_up(text.lower(), current_app.config["GEOCODER_URL"])
    return found and {"area": None, "place": text, "lat": found[0], "lng": found[1]}


@lru_cache(maxsize=1000)
def look_up(text, url):
    global last_call
    south, north, west, east = BOUNDS
    with lock:
        time.sleep(max(0, 1 - (time.monotonic() - last_call)))
        last_call = time.monotonic()
        try:
            reply = requests.get(url, timeout=8, headers={"User-Agent": "parking-search-demo/1.0"}, params={
                "q": f"{text}, Chennai", "format": "json", "limit": 1, "countrycodes": "in",
                "viewbox": f"{west},{north},{east},{south}", "bounded": 1})
            reply.raise_for_status()
            found = reply.json()
        except (requests.RequestException, ValueError) as error:
            log.warning("Place lookup failed: %s", type(error).__name__)
            raise GeocodeError("Place search isn't answering. Choose an area from the list instead.") from error
    if not found:
        return None
    lat, lng = float(found[0]["lat"]), float(found[0]["lon"])
    return (lat, lng) if in_chennai(lat, lng) else None
