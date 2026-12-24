"""Chennai areas the search understands: name -> (latitude, longitude, other spellings)."""
import math

AREAS = {
    "T Nagar": (13.0418, 80.2341, ["t. nagar", "t.nagar", "tnagar", "thyagaraya nagar", "pondy bazaar"]),
    "Nungambakkam": (13.0569, 80.2425, ["nungambakam"]),
    "Egmore": (13.0732, 80.2609, ["egmore station"]),
    "Marina Beach": (13.0500, 80.2824, ["marina"]),
    "Mylapore": (13.0368, 80.2676, ["mylapur", "kapaleeshwarar temple"]),
    "Adyar": (13.0012, 80.2565, ["adayar"]),
    "Besant Nagar": (13.0003, 80.2667, ["bessie", "elliots beach", "elliot's beach"]),
    "Thiruvanmiyur": (12.9830, 80.2594, ["tiruvanmiyur"]),
    "Guindy": (13.0067, 80.2206, []),
    "Velachery": (12.9815, 80.2180, ["velacheri", "phoenix mall", "phoenix marketcity"]),
    "Anna Nagar": (13.0850, 80.2101, ["annanagar"]),
    "Vadapalani": (13.0500, 80.2121, ["vadapalani", "forum mall"]),
    "Porur": (13.0382, 80.1565, []),
    "Perungudi": (12.9654, 80.2461, []),
    "Sholinganallur": (12.9010, 80.2279, ["sholinganalur"]),
    "Navalur": (12.8459, 80.2265, []),
    "Medavakkam": (12.9171, 80.1923, []),
    "Pallavaram": (12.9675, 80.1491, []),
    "Chromepet": (12.9516, 80.1462, ["chrompet"]),
    "Tambaram": (12.9249, 80.1000, []),
    "Urappakkam": (12.8722, 80.0692, ["urapakkam"]),
    "Guduvanchery": (12.8459, 80.0606, ["guduvancheri"]),
    "Kattankulathur": (12.8230, 80.0444, ["srm", "srmist", "potheri"]),
}

# Rough box around Greater Chennai, so a pin can't be saved in another city.
BOUNDS = (12.60, 13.35, 79.95, 80.36)


def match_area(text):
    """Return the known area for a name or alternative spelling, or None."""
    wanted = " ".join(str(text).lower().split())
    for name, (_, _, others) in AREAS.items():
        if wanted == name.lower() or wanted in others:
            return name
    return None


def in_chennai(lat, lng):
    south, north, west, east = BOUNDS
    return south <= lat <= north and west <= lng <= east


def distance_km(lat1, lng1, lat2, lng2):
    """Straight-line distance (haversine)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2)
    return 12742 * math.asin(math.sqrt(a))


def nearest_area(lat, lng):
    return min(AREAS, key=lambda name: distance_km(lat, lng, *AREAS[name][:2]))
