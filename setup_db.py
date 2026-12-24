"""Create the database and fill it with sample data.

    python setup_db.py           create the tables, add sample data if empty
    python setup_db.py --reset   delete everything first
    python setup_db.py --admin someone@example.com   let that account open /admin
"""
import os
import random
import sys
from datetime import datetime, time, timedelta
from pathlib import Path

import mysql.connector
from mysql.connector import errorcode
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

from parkshare.places import AREAS
from parkshare.timeutil import now

DEMO_PASSWORD = "parkshare-demo"
KINDS = [
    # name, address, hourly price, bays, largest vehicle, opens, closes, features
    ("{a} apartment basement", "Block B, {n}th Street", 40, 2, "suv", 0, 1440, "covered cctv guarded"),
    ("House driveway, {a}", "{n}, 2nd Cross Street", 25, 1, "car", 420, 1320, ""),
    ("{a} shop-front bays", "{n}, Main Road", 35, 4, "car", 540, 1260, "cctv"),
    ("Bike shed near {a} bus stop", "{n}, Station Road", 8, 12, "bike", 300, 1440, "covered guarded"),
    ("{a} office car park", "Tower {n}, Office Park", 55, 8, "suv", 360, 1380, "covered cctv guarded ev_charging"),
]

SAMPLE_DETAILS = [
    ("%apartment basement", "basement", True, "Sample listing. Marked bays in an apartment basement with a ramp from the main gate. The guard notes your vehicle number when you arrive."),
    ("House driveway%", "driveway", False, "Sample listing. An open driveway in front of a house on a quiet street. Easy to reverse out of."),
    ("%shop-front bays", "lot", False, "Sample listing. Open bays in front of a row of shops, right on the main road."),
    ("Bike shed%", "shed", False, "Sample listing. A roofed two-wheeler stand a short walk from the bus stop, with an attendant."),
    ("%office car park", "garage", True, "Sample listing. Covered parking inside an office building, with chargers near the lift lobby."),
]


def main():
    load_dotenv()
    name = os.getenv("DB_NAME", "parkshare")
    if not name.replace("_", "").isalnum():
        sys.exit("DB_NAME can only use letters, numbers and underscores.")
    db = mysql.connector.connect(host=os.getenv("DB_HOST", "localhost"), port=int(os.getenv("DB_PORT") or 3306),
                                 user=os.getenv("DB_USER", "root"), password=os.getenv("DB_PASSWORD", ""))
    cur = db.cursor()
    if "--reset" in sys.argv:
        cur.execute(f"DROP DATABASE IF EXISTS `{name}`")
    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4")
    cur.execute(f"USE `{name}`")
    run_file(cur, "database/schema.sql")
    try:
        cur.execute("SELECT COUNT(*) FROM users")
    except mysql.connector.Error:
        sys.exit(f"'{name}' already holds the old ParkShare+ tables. Set a new DB_NAME in .env, such as parkshare_v2.")
    has_people = cur.fetchone()[0]
    run_file(cur, "database/upgrades.sql")
    if "--admin" in sys.argv:
        email = sys.argv[-1].strip().lower()
        cur.execute("UPDATE users SET role = 'admin' WHERE email = %s", (email,))
        db.commit()
        print(f"{email} is now an admin." if cur.rowcount else f"No change: {email} has no account, or is already an admin.")
        return
    if not has_people:
        seed(cur)
        run_file(cur, "database/upgrades.sql")  # again, to fill the new columns of the sample bookings
    describe_samples(cur)
    db.commit()
    if has_people:
        print("Tables are ready. Your existing data was kept.")
        return
    print(f"Ready. Log in as praveen@example.com with the password {DEMO_PASSWORD}")


def run_file(cur, path):
    """Run every statement in a file, skipping columns that are already there."""
    sql = "\n".join(line.split("--")[0] for line in Path(path).read_text(encoding="utf-8").splitlines())
    for statement in filter(str.strip, sql.split(";")):
        try:
            cur.execute(statement)
        except mysql.connector.Error as error:
            if error.errno != errorcode.ER_DUP_FIELDNAME:
                raise


def describe_samples(cur):
    """Give the made-up spaces the details that newer listings have."""
    for ending, kind, indoor, text in SAMPLE_DETAILS:
        cur.execute("""UPDATE spaces s JOIN users u ON u.user_id = s.owner_id
                          SET s.parking_type = %s, s.indoor = %s, s.description = %s
                        WHERE s.title LIKE %s AND s.description IS NULL AND u.email LIKE '%@example.com'""".replace("'%@", "'%%@"),
                    (kind, indoor, text, ending))


def seed(cur):
    rng = random.Random(7)
    password = generate_password_hash(DEMO_PASSWORD)
    people = [("Praveen", "praveen@example.com"), ("Bala", "bala@example.com"), ("Charu", "charu@example.com"), ("Dev", "dev@example.com")]
    ids = []
    for i, (person, email) in enumerate(people):
        cur.execute("INSERT INTO users (name, email, phone, password_hash) VALUES (%s, %s, %s, %s)",
                    (person, email, f"00000 0000{i}", password))
        ids.append(cur.lastrowid)
    praveen, owners = ids[0], ids[1:]

    space_rows = []
    for area, (lat, lng, _) in AREAS.items():
        # The bay-front areas get pins only to the west, so none land in the sea.
        coast = area in ("Marina Beach", "Besant Nagar", "Thiruvanmiyur")
        for kind in rng.sample(KINDS, 3):
            title, address, price, bays, vehicle, opens, closes, features = kind
            values = (rng.choice(owners), title.format(a=area), f"{address.format(n=rng.randint(2, 48))}, {area}, Chennai", area,
                      round(lat + rng.uniform(-0.009, 0.009), 6),
                      round(lng + (rng.uniform(-0.014, -0.004) if coast else rng.uniform(-0.009, 0.009)), 6),
                      max(5, price + rng.choice([-10, -5, 0, 5, 10]) if price > 10 else price + rng.choice([-2, 0, 2])),
                      bays, vehicle, opens, closes, *(f in features.split() for f in ("covered", "cctv", "guarded", "ev_charging")))
            cur.execute(f"""INSERT INTO spaces (owner_id, title, address, area, latitude, longitude, price_per_hour, capacity,
                              largest_vehicle, open_minute, close_minute, covered, cctv, guarded, ev_charging)
                            VALUES ({', '.join(['%s'] * 15)})""", values)
            space_rows.append((cur.lastrowid, values))

    def add_booking(space_id, user, start, hours, price, vehicle):
        cur.execute("""INSERT INTO bookings (space_id, user_id, vehicle_type, vehicle_number, starts_at, ends_at, total_price)
                       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    (space_id, user, vehicle, "TN00AA0000", start, start + timedelta(hours=hours), price * hours))
        return cur.lastrowid

    today = datetime.combine(now().date(), time())
    for space_id, v in space_rows:
        owner, price, bays, vehicle, opens = v[0], v[6], v[7], v[8], v[9]
        drivers = [p for p in ids if p != owner]
        for day in range(0, 4):  # Busy periods, so availability has something to show
            if rng.random() < 0.6:
                begin = today + timedelta(days=day, minutes=max(opens, 540) + 60 * rng.randint(0, 5))
                for _ in range(bays if rng.random() < 0.7 else max(1, bays // 2)):
                    add_booking(space_id, rng.choice(drivers[1:] or drivers), begin, rng.choice([2, 3]), price, vehicle)
        for k in range(rng.randint(0, 3)):
            old = add_booking(space_id, rng.choice(drivers[1:] or drivers), today - timedelta(days=5 + k * 3, hours=-11), 2, price, vehicle)
            cur.execute("INSERT INTO ratings (booking_id, space_id, stars, comment) VALUES (%s, %s, %s, %s)",
                        (old, space_id, rng.choice([3, 4, 4, 5, 5]), rng.choice([None, "Easy to find.", "Tight turn at the gate.", "Owner answered quickly."])))
    # Praveen has something in every section of the account pages
    first = space_rows[0]
    add_booking(first[0], praveen, today + timedelta(days=5, hours=18), 3, first[1][6], first[1][8])
    add_booking(space_rows[4][0], praveen, today - timedelta(days=2, hours=-10), 2, space_rows[4][1][6], space_rows[4][1][8])
    cur.execute("UPDATE spaces SET owner_id = %s WHERE space_id = %s", (praveen, space_rows[7][0]))
    cur.execute("DELETE FROM bookings WHERE space_id = %s AND user_id = %s", (space_rows[7][0], praveen))


if __name__ == "__main__":
    main()
