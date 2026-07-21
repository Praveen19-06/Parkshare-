from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from config import db, cursor
from datetime import datetime, timedelta
from functools import wraps
import json
import math
from urllib.parse import urlencode
from urllib.request import Request, urlopen

app = Flask(__name__)
app.secret_key = 'parkshare_secret_key_2026'

PARKING_OWNER_COLUMN = None
PARKING_SLOT_COLUMNS = None
BOOKING_COLUMNS = None
USER_COLUMNS = None
PAYMENT_COLUMNS = None
ENHANCEMENTS_READY = False

CHENNAI_AREA_REFERENCE_COORDS = {
    't nagar': (13.0418, 80.2337),
    'velachery': (12.9815, 80.2180),
    'tambaram': (12.9249, 80.1000),
    'urappakkam': (12.8722, 80.0692),
    'guduvanchery': (12.8459, 80.0606),
    'anna nagar': (13.0849, 80.2101),
    'adyar': (13.0012, 80.2565),
    'omr': (12.9120, 80.2295),
    'sholinganallur': (12.8996, 80.2279),
    'chromepet': (12.9516, 80.1462),
    'perungalathur': (12.9180, 80.0892),
    'besant nagar': (13.0003, 80.2667),
    'pallavaram': (12.9677, 80.1491),
    'medavakkam': (12.9235, 80.1918),
    'navalur': (12.8452, 80.2267)
}


def ensure_parking_enhancements():
    """Create additive schema enhancements required for status and ratings."""
    global ENHANCEMENTS_READY, PARKING_SLOT_COLUMNS
    if ENHANCEMENTS_READY:
        return

    try:
        cursor.execute(
            """CREATE TABLE IF NOT EXISTS parking_ratings (
                   rating_id INT AUTO_INCREMENT PRIMARY KEY,
                   booking_id INT NOT NULL,
                   slot_id INT NOT NULL,
                   user_id INT NOT NULL,
                   rating TINYINT NOT NULL,
                   comment TEXT,
                   created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                   updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                   UNIQUE KEY uq_booking_rating (booking_id),
                   KEY idx_parking_ratings_slot (slot_id),
                   KEY idx_parking_ratings_user (user_id),
                   CONSTRAINT chk_rating_range CHECK (rating BETWEEN 1 AND 5),
                   FOREIGN KEY (booking_id) REFERENCES booking(booking_id) ON DELETE CASCADE,
                   FOREIGN KEY (slot_id) REFERENCES parking_slot(slot_id) ON DELETE CASCADE,
                   FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
               )"""
        )

        cursor.execute("SHOW COLUMNS FROM parking_slot LIKE 'booking_capacity'")
        has_capacity = cursor.fetchone() is not None
        if not has_capacity:
            cursor.execute(
                """ALTER TABLE parking_slot
                       ADD COLUMN booking_capacity INT NOT NULL DEFAULT 10"""
            )
            PARKING_SLOT_COLUMNS = None

        db.commit()
    except Exception as exc:
        db.rollback()
        print(f"[schema] enhancement setup skipped: {exc}")
    finally:
        ENHANCEMENTS_READY = True


def get_active_booking_condition_sql(alias='b'):
    """Return SQL predicate that defines active (capacity-consuming) bookings."""
    booking_status_col = get_booking_status_column()
    if booking_status_col:
        status_filter = f"COALESCE({alias}.{booking_status_col}, 'confirmed') NOT IN ('cancelled', 'completed')"
    else:
        status_filter = "1 = 1"
    return f"{status_filter} AND {alias}.end_time >= NOW()"


def get_availability_status(active_bookings, booking_capacity, is_available_flag):
    """Derive availability state for map rendering."""
    capacity = max(int(booking_capacity or 10), 1)
    active = max(int(active_bookings or 0), 0)

    if not bool(is_available_flag) or active >= capacity:
        return 'fully_booked'

    if active >= math.ceil(capacity * 0.7):
        return 'limited'

    return 'available'


def ensure_user_listed_slots_table():
    """Create helper table to track slots listed through Rent flow."""
    cursor.execute(
        """CREATE TABLE IF NOT EXISTS user_listed_slots (
               id INT AUTO_INCREMENT PRIMARY KEY,
               user_id INT NOT NULL,
               slot_id INT NOT NULL,
               created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
               UNIQUE KEY uq_user_slot (user_id, slot_id),
               KEY idx_user_listed_slots_user (user_id),
               KEY idx_user_listed_slots_slot (slot_id)
           )"""
    )


def get_user_columns():
    """Return available column names for users table."""
    global USER_COLUMNS
    if USER_COLUMNS is not None:
        return USER_COLUMNS

    cursor.execute("SHOW COLUMNS FROM users")
    rows = cursor.fetchall()
    USER_COLUMNS = {row[0] for row in rows}
    return USER_COLUMNS


def get_parking_owner_column():
    """Return the owner FK column used by parking_slot table (user_id or owner_id)."""
    global PARKING_OWNER_COLUMN
    if PARKING_OWNER_COLUMN:
        return PARKING_OWNER_COLUMN

    cursor.execute("SHOW COLUMNS FROM parking_slot LIKE 'user_id'")
    has_user_id = cursor.fetchone() is not None

    if has_user_id:
        PARKING_OWNER_COLUMN = 'user_id'
        return PARKING_OWNER_COLUMN

    cursor.execute("SHOW COLUMNS FROM parking_slot LIKE 'owner_id'")
    has_owner_id = cursor.fetchone() is not None
    if has_owner_id:
        PARKING_OWNER_COLUMN = 'owner_id'
        return PARKING_OWNER_COLUMN

    # Fall back to expected column name if schema introspection fails.
    PARKING_OWNER_COLUMN = 'user_id'
    return PARKING_OWNER_COLUMN


def get_parking_slot_columns():
    """Return available column names for parking_slot table."""
    global PARKING_SLOT_COLUMNS
    if PARKING_SLOT_COLUMNS is not None:
        return PARKING_SLOT_COLUMNS

    cursor.execute("SHOW COLUMNS FROM parking_slot")
    rows = cursor.fetchall()
    PARKING_SLOT_COLUMNS = {row[0] for row in rows}
    return PARKING_SLOT_COLUMNS


def get_booking_columns():
    """Return available column names for booking table."""
    global BOOKING_COLUMNS
    if BOOKING_COLUMNS is not None:
        return BOOKING_COLUMNS

    cursor.execute("SHOW COLUMNS FROM booking")
    rows = cursor.fetchall()
    BOOKING_COLUMNS = {row[0] for row in rows}
    return BOOKING_COLUMNS


def get_booking_user_column():
    """Return booking FK column to use for new writes (prefer user_id)."""
    cols = get_booking_columns()
    if 'user_id' in cols:
        return 'user_id'
    if 'driver_id' in cols:
        return 'driver_id'
    return 'user_id'


def get_booking_user_match_expression(alias='b'):
    """Return SQL expression that matches legacy and current user FK columns."""
    cols = get_booking_columns()
    prefix = f"{alias}." if alias else ""

    has_user_id = 'user_id' in cols
    has_driver_id = 'driver_id' in cols

    if has_user_id and has_driver_id:
        return f"COALESCE({prefix}user_id, {prefix}driver_id)"
    if has_user_id:
        return f"{prefix}user_id"
    if has_driver_id:
        return f"{prefix}driver_id"
    return f"{prefix}user_id"


def get_booking_status_column():
    """Return booking status column name (booking_status or status)."""
    cols = get_booking_columns()
    if 'booking_status' in cols:
        return 'booking_status'
    if 'status' in cols:
        return 'status'
    return None


def get_payment_columns():
    """Return available column names for payment table."""
    global PAYMENT_COLUMNS
    if PAYMENT_COLUMNS is not None:
        return PAYMENT_COLUMNS

    cursor.execute("SHOW COLUMNS FROM payment")
    rows = cursor.fetchall()
    PAYMENT_COLUMNS = {row[0] for row in rows}
    return PAYMENT_COLUMNS


def build_full_address(address=None, area=None, city=None, fallback=None):
    """Build a user-friendly address string from available parts."""
    parts = [str(p).strip() for p in [address, area, city] if p and str(p).strip()]
    if parts:
        return ", ".join(parts)
    return fallback or "Address not available"


def _parse_datetime_value(value):
    """Parse DB or ISO datetime values into a datetime object."""
    if value is None:
        return None

    if isinstance(value, datetime):
        return value

    value_text = str(value).strip()
    if not value_text:
        return None

    iso_candidates = [value_text, value_text.replace('Z', '+00:00')]
    for candidate in iso_candidates:
        try:
            return datetime.fromisoformat(candidate)
        except ValueError:
            continue

    known_formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M"
    ]
    for fmt in known_formats:
        try:
            return datetime.strptime(value_text, fmt)
        except ValueError:
            continue

    return None


def format_datetime_12h(value):
    """Format datetime in 12-hour user-friendly style."""
    dt_value = _parse_datetime_value(value)
    if not dt_value:
        return str(value) if value else "N/A"

    hour_text = dt_value.strftime("%I").lstrip("0") or "12"
    return f"{hour_text}:{dt_value.strftime('%M %p')} - {dt_value.strftime('%d %b %Y')}"


def format_time_12h(value):
    """Format only time portion in 12-hour style."""
    dt_value = _parse_datetime_value(value)
    if not dt_value:
        return "N/A"

    hour_text = dt_value.strftime("%I").lstrip("0") or "12"
    return f"{hour_text}:{dt_value.strftime('%M %p')}"


def is_likely_water_coordinate(lat, lng):
    """Best-effort filter to hide parking markers that appear in sea areas."""
    if lat is None or lng is None:
        return True

    # Basic India sanity bounds; excludes clearly invalid coordinates.
    if not (6.0 <= lat <= 38.0 and 68.0 <= lng <= 98.0):
        return True

    # Chennai/Bay-of-Bengal coastal heuristic: points too far east are likely in water.
    if 12.60 <= lat <= 13.35 and lng >= 80.34:
        return True

    return False


def distance_km(lat1, lng1, lat2, lng2):
    """Compute great-circle distance in kilometers."""
    radius_km = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lng = math.radians(lng2 - lng1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lng / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return radius_km * c


def is_coordinate_plausible_for_area(area, city, lat, lng):
    """Filter out outlier coordinates when area says Chennai locality but marker is far away."""
    if not area:
        return True

    city_text = (city or '').strip().lower()
    area_text = str(area).strip().lower()

    # Apply strict area plausibility checks for Chennai entries only.
    if city_text and city_text != 'chennai':
        return True

    reference = CHENNAI_AREA_REFERENCE_COORDS.get(area_text)
    if not reference:
        return True

    reference_lat, reference_lng = reference
    # Keep points within a generous radius from expected locality center.
    return distance_km(lat, lng, reference_lat, reference_lng) <= 12.0


def get_current_booking_for_user(user_id, booking_id=None):
    """Fetch the latest (or specific) booking enriched with parking details."""
    ensure_parking_enhancements()
    booking_cols = get_booking_columns()
    slot_cols = get_parking_slot_columns()
    booking_user_match_expr = get_booking_user_match_expression('b')
    booking_status_col = get_booking_status_column()

    status_expr = f"b.{booking_status_col}" if booking_status_col else "'confirmed'"
    total_price_expr = "b.total_price" if 'total_price' in booking_cols else "TIMESTAMPDIFF(MINUTE, b.start_time, b.end_time) / 60.0 * ps.price_per_hour"
    name_expr = "COALESCE(ps.name, ps.location)"
    type_expr = "ps.parking_type" if 'parking_type' in slot_cols else "'Parking'"
    address_expr = "ps.address" if 'address' in slot_cols else "ps.location"
    area_expr = "ps.area" if 'area' in slot_cols else "NULL"
    city_expr = "ps.city" if 'city' in slot_cols else "'Chennai'"
    order_expr = "b.created_at DESC" if 'created_at' in booking_cols else "b.booking_id DESC"

    if booking_id is not None:
        where_extra = "AND b.booking_id = %s"
    else:
        where_extra = "AND b.end_time >= NOW()"
        if booking_status_col:
            where_extra += f" AND COALESCE(b.{booking_status_col}, 'confirmed') NOT IN ('cancelled', 'completed')"
    params = (user_id, booking_id) if booking_id is not None else (user_id,)

    cursor.execute(
        f"""SELECT b.booking_id, b.slot_id,
                  {name_expr} AS parking_name,
                  {type_expr} AS parking_type,
                  {address_expr} AS address,
                  {area_expr} AS area,
                  {city_expr} AS city,
                  ps.location,
                        ps.latitude,
                        ps.longitude,
                  ps.price_per_hour,
                  b.start_time,
                  b.end_time,
                  {total_price_expr} AS total_price,
                        {status_expr} AS booking_status,
                        pr.rating AS user_rating
           FROM booking b
           JOIN parking_slot ps ON b.slot_id = ps.slot_id
              LEFT JOIN parking_ratings pr ON pr.booking_id = b.booking_id
           WHERE {booking_user_match_expr} = %s {where_extra}
           ORDER BY {order_expr}
           LIMIT 1""",
        params
    )
    row = cursor.fetchone()
    if not row:
        return None

    return {
        "booking_id": row[0],
        "slot_id": row[1],
        "parking_name": row[2] or row[7],
        "parking_type": row[3] or "Parking",
        "address": row[4],
        "area": row[5],
        "city": row[6] or "Chennai",
        "location": row[7],
        "lat": float(row[8]) if row[8] is not None else None,
        "lng": float(row[9]) if row[9] is not None else None,
        "price_per_hour": float(row[10]) if row[10] is not None else 0.0,
        "start_time": format_datetime_12h(row[11]),
        "end_time": format_datetime_12h(row[12]),
        "start_time_raw": str(row[11]),
        "end_time_raw": str(row[12]),
        "total_price": float(row[13]) if row[13] is not None else 0.0,
        "status": str(row[14] or "confirmed").lower(),
        "user_rating": int(row[15]) if row[15] is not None else None,
        "full_address": build_full_address(row[4], row[5], row[6], row[7])
    }


def ensure_session_user_exists():
    """Ensure session user is valid; recreate or remap after DB resets if possible."""
    session_user_id = session.get('user_id')
    session_email = (session.get('user_email') or '').strip()
    session_name = (session.get('user_name') or '').strip() or 'ParkShare User'

    try:
        if session_user_id:
            cursor.execute(
                "SELECT user_id, name, email FROM users WHERE user_id = %s",
                (session_user_id,)
            )
            row = cursor.fetchone()
            if row:
                session['user_id'] = row[0]
                session['user_name'] = row[1]
                session['user_email'] = row[2]
                return row[0]

        if not session_email:
            return None

        cursor.execute(
            "SELECT user_id, name, email FROM users WHERE email = %s",
            (session_email,)
        )
        row = cursor.fetchone()
        if row:
            session['user_id'] = row[0]
            session['user_name'] = row[1]
            session['user_email'] = row[2]
            return row[0]

        cursor.execute(
            "INSERT INTO users (name, email) VALUES (%s, %s)",
            (session_name, session_email)
        )
        db.commit()
        new_user_id = cursor.lastrowid
        session['user_id'] = new_user_id
        session['user_name'] = session_name
        session['user_email'] = session_email
        return new_user_id
    except Exception:
        db.rollback()
        return None

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))

        valid_user_id = ensure_session_user_exists()
        if not valid_user_id:
            session.clear()
            return redirect(url_for('login'))

        return f(*args, **kwargs)
    return decorated_function

# ==================== AUTHENTICATION ROUTES ====================

@app.route('/')
@login_required
def home():
    # Protected landing page - only for logged-in users
    user_name = session.get('user_name', '')
    user_id = session.get('user_id')
    current_booking = None

    try:
        if user_id:
            current_booking = get_current_booking_for_user(user_id)
    except Exception:
        current_booking = None

    return render_template("index.html", user_name=user_name, current_booking=current_booking)

@app.route('/login', methods=['GET', 'POST'])
def login():
    # If user is already logged in, redirect to choose action
    if 'user_id' in session:
        return redirect(url_for('choose_action'))
    if request.method == 'POST':
        data = request.get_json()
        email = data.get('email')
        name = data.get('name')
        
        try:
            # Check if user exists
            cursor.execute("SELECT user_id, name, email FROM users WHERE email = %s", (email,))
            user = cursor.fetchone()
            
            if user:
                session['user_id'] = user[0]
                session['user_name'] = user[1]
                session['user_email'] = user[2]
                return jsonify({"success": True, "user_id": user[0]}), 200
            else:
                # Create new user
                cursor.execute(
                    "INSERT INTO users (name, email) VALUES (%s, %s)",
                    (name, email)
                )
                db.commit()
                user_id = cursor.lastrowid
                
                session['user_id'] = user_id
                session['user_name'] = name
                session['user_email'] = email
                return jsonify({"success": True, "user_id": user_id}), 200
        except Exception as e:
            db.rollback()
            return jsonify({"error": str(e)}), 500
    
    return render_template("login.html")

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/choose-action')
@login_required
def choose_action():
    user_name = session.get('user_name', '')
    return render_template("choose_action.html", user_name=user_name)

@app.route('/profile')
@login_required
def profile():
    try:
        user_id = session.get('user_id')
        user_columns = get_user_columns()
        phone_expr = 'phone' if 'phone' in user_columns else 'NULL'
        cursor.execute(
            f"SELECT user_id, name, email, {phone_expr} AS phone FROM users WHERE user_id = %s",
            (user_id,)
        )
        user = cursor.fetchone()
        
        if user:
            user_data = {
                'user_id': user[0],
                'name': user[1],
                'email': user[2],
                'phone': user[3] if user[3] else 'Not provided'
            }
            return render_template("profile.html", user=user_data)
        else:
            session.clear()
            return redirect(url_for('login'))
    except Exception as e:
        return redirect(url_for('choose_action'))


@app.route('/profile/update', methods=['POST'])
@login_required
def update_profile():
    try:
        user_id = session.get('user_id')
        user_columns = get_user_columns()
        data = request.get_json(silent=True) or request.form

        name = (data.get('name') or '').strip()
        email = (data.get('email') or '').strip()
        phone = (data.get('phone') or '').strip()

        if not name or not email:
            return jsonify({"error": "Name and email are required"}), 400

        if 'phone' in user_columns:
            cursor.execute(
                """UPDATE users
                      SET name = %s,
                          email = %s,
                          phone = NULLIF(%s, '')
                    WHERE user_id = %s""",
                (name, email, phone, user_id)
            )
        else:
            cursor.execute(
                """UPDATE users
                      SET name = %s,
                          email = %s
                    WHERE user_id = %s""",
                (name, email, user_id)
            )

        if cursor.rowcount == 0:
            db.rollback()
            return jsonify({"error": "User not found"}), 404

        db.commit()
        session['user_name'] = name
        session['user_email'] = email

        return jsonify(
            {
                "success": True,
                "user": {
                    "name": name,
                    "email": email,
                    "phone": phone or 'Not provided'
                }
            }
        ), 200
    except Exception as e:
        db.rollback()
        if "Duplicate entry" in str(e) and "email" in str(e):
            return jsonify({"error": "Email is already in use by another account"}), 409
        return jsonify({"error": str(e)}), 500

# ==================== RENT PARKING ROUTES ====================

@app.route('/rent-parking', methods=['GET', 'POST'])
@login_required
def rent_parking():
    if request.method == 'POST':
        try:
            ensure_user_listed_slots_table()
            data = request.get_json()
            name = data.get('name')
            parking_type = data.get('parking_type')
            apartment_name = data.get('apartment_name')
            address = data.get('address')
            area = data.get('area')
            city = data.get('city')
            location = data.get('location')
            available_from = data.get('available_from')
            available_to = data.get('available_to')
            price_per_hour = data.get('price_per_hour')
            latitude = data.get('latitude')
            longitude = data.get('longitude')
            user_id = session.get('user_id')
            owner_column = get_parking_owner_column()
            slot_columns = get_parking_slot_columns()
            
            # Build INSERT dynamically based on available columns
            insert_cols = [owner_column, 'location', 'price_per_hour', 'latitude', 'longitude']
            insert_vals = [user_id, location, price_per_hour, latitude, longitude]
            
            if 'name' in slot_columns and name:
                insert_cols.append('name')
                insert_vals.append(name)
            
            if 'parking_type' in slot_columns and parking_type:
                insert_cols.append('parking_type')
                insert_vals.append(parking_type)
            
            if 'address' in slot_columns and address:
                insert_cols.append('address')
                insert_vals.append(address)
            
            if 'area' in slot_columns and area:
                insert_cols.append('area')
                insert_vals.append(area)
            
            if 'city' in slot_columns and city:
                insert_cols.append('city')
                insert_vals.append(city)
            
            if 'available_from' in slot_columns:
                insert_cols.append('available_from')
                insert_vals.append(available_from)
            
            if 'available_to' in slot_columns:
                insert_cols.append('available_to')
                insert_vals.append(available_to)
            
            if 'available' in slot_columns:
                insert_cols.append('available')
                insert_vals.append(True)
            
            placeholders = ', '.join(['%s'] * len(insert_vals))
            columns_sql = ', '.join(insert_cols)
            
            cursor.execute(
                f"""INSERT INTO parking_slot ({columns_sql})
                VALUES ({placeholders})""",
                tuple(insert_vals)
            )
            slot_id = cursor.lastrowid

            cursor.execute(
                """INSERT INTO user_listed_slots (user_id, slot_id)
                   VALUES (%s, %s)
                   ON DUPLICATE KEY UPDATE created_at = created_at""",
                (user_id, slot_id)
            )

            db.commit()
            
            return jsonify({"success": True, "slot_id": slot_id}), 201
        except Exception as e:
            db.rollback()
            return jsonify({"error": str(e)}), 500
    
    return render_template("rent_parking.html")

# ==================== BOOK PARKING ROUTES ====================

@app.route('/book-parking')
@login_required
def book_parking():
    return render_template("book_parking.html")


@app.route('/geocode')
@login_required
def geocode_address():
    query = (request.args.get('query') or '').strip()
    if len(query) < 3:
        return jsonify({"error": "Please provide a longer address query"}), 400

    try:
        common_params = {
            'format': 'json',
            'limit': 1,
            'addressdetails': 1
        }
        query_candidates = [query, f"{query}, Chennai, Tamil Nadu, India"]
        payload = []

        for query_text in query_candidates:
            params = urlencode({**common_params, 'q': query_text})
            url = f"https://nominatim.openstreetmap.org/search?{params}"
            req = Request(
                url,
                headers={
                    'Accept': 'application/json',
                    'User-Agent': 'ParkSharePlus/1.0 (Flask geocoding proxy)'
                }
            )

            with urlopen(req, timeout=10) as response:
                payload = json.loads(response.read().decode('utf-8'))

            if payload:
                break

        if not payload:
            return jsonify({"error": "Location not found"}), 404

        result = payload[0]
        return jsonify({
            "lat": float(result['lat']),
            "lng": float(result['lon']),
            "display_name": result.get('display_name', query)
        })
    except Exception as exc:
        return jsonify({"error": f"Geocoding failed: {str(exc)}"}), 502

@app.route('/get_slots')
def get_slots():
    try:
        ensure_parking_enhancements()
        owner_column = get_parking_owner_column()
        slot_columns = get_parking_slot_columns()
        active_booking_condition = get_active_booking_condition_sql('b')
        available_expr = "available" if 'available' in slot_columns else "TRUE"
        available_from_expr = "available_from" if 'available_from' in slot_columns else "NULL"
        available_to_expr = "available_to" if 'available_to' in slot_columns else "NULL"
        capacity_expr = "booking_capacity" if 'booking_capacity' in slot_columns else "10"
        parking_name_expr = "COALESCE(name, location)" if 'name' in slot_columns else "location"
        parking_type_expr = "parking_type" if 'parking_type' in slot_columns else "'Parking'"
        address_expr = "address" if 'address' in slot_columns else "location"
        area_expr = "area" if 'area' in slot_columns else "NULL"
        city_expr = "city" if 'city' in slot_columns else "'Chennai'"

        cursor.execute(
            f"""SELECT ps.slot_id, ps.{owner_column}, ps.location, ps.price_per_hour, ps.latitude, ps.longitude,
                      {parking_name_expr.replace('name', 'ps.name').replace('location', 'ps.location')} AS parking_name,
                      {parking_type_expr.replace('parking_type', 'ps.parking_type')} AS parking_type,
                      {address_expr.replace('address', 'ps.address').replace('location', 'ps.location')} AS address,
                      {area_expr.replace('area', 'ps.area')} AS area,
                      {city_expr.replace('city', 'ps.city')} AS city,
                      {available_expr.replace('available', 'ps.available')} AS available,
                      {available_from_expr.replace('available_from', 'ps.available_from')} AS available_from,
                      {available_to_expr.replace('available_to', 'ps.available_to')} AS available_to,
                      {capacity_expr.replace('booking_capacity', 'ps.booking_capacity')} AS booking_capacity,
                      COALESCE(ab.active_booking_count, 0) AS active_booking_count,
                      COALESCE(rt.avg_rating, 0) AS avg_rating,
                      COALESCE(rt.rating_count, 0) AS rating_count
             FROM parking_slot ps
             LEFT JOIN (
                 SELECT b.slot_id, COUNT(*) AS active_booking_count
                 FROM booking b
                 WHERE {active_booking_condition}
                 GROUP BY b.slot_id
             ) ab ON ab.slot_id = ps.slot_id
             LEFT JOIN (
                 SELECT pr.slot_id,
                        ROUND(AVG(pr.rating), 1) AS avg_rating,
                        COUNT(*) AS rating_count
                 FROM parking_ratings pr
                 GROUP BY pr.slot_id
             ) rt ON rt.slot_id = ps.slot_id"""
        )
        rows = cursor.fetchall()
        slots = []
        for r in rows:
            try:
                # Skip malformed rows instead of failing the full endpoint.
                if r[3] is None or r[4] is None or r[5] is None:
                    continue

                lat = float(r[4])
                lng = float(r[5])

                slots.append({
                    "id": r[0],
                    "owner_id": r[1],
                    "location": r[2],
                    "price": float(r[3]),
                    "lat": lat,
                    "lng": lng,
                    "name": r[6] or r[2],
                    "parking_type": r[7] or "Parking",
                    "address": r[8],
                    "area": r[9],
                    "city": r[10] or "Chennai",
                    "full_address": build_full_address(r[8], r[9], r[10], r[2]),
                    "available": bool(r[11]),
                    "available_from": str(r[12]) if r[12] else None,
                    "available_to": str(r[13]) if r[13] else None,
                    "booking_capacity": int(r[14]) if r[14] is not None else 10,
                    "active_bookings": int(r[15]) if r[15] is not None else 0,
                    "avg_rating": float(r[16]) if r[16] is not None else 0.0,
                    "rating_count": int(r[17]) if r[17] is not None else 0,
                    "available_from_display": format_datetime_12h(r[12]) if r[12] else "N/A",
                    "available_to_display": format_datetime_12h(r[13]) if r[13] else "N/A",
                    "available_window_display": (
                        f"{format_time_12h(r[12])} - {format_time_12h(r[13])}"
                        if r[12] and r[13] else "N/A"
                    ),
                    "availability_status": get_availability_status(r[15], r[14], r[11])
                })
            except (TypeError, ValueError):
                continue

        urappakkam_count = sum(
            1
            for slot in slots
            if 'urappakkam' in str(slot.get('area') or '').lower()
            or 'urappakkam' in str(slot.get('address') or '').lower()
            or 'urappakkam' in str(slot.get('location') or '').lower()
        )
        print(f"[get_slots] total={len(slots)} urappakkam_matches={urappakkam_count}")
        if slots:
            first = slots[0]
            print(
                f"[get_slots] sample id={first.get('id')} lat={first.get('lat')} lng={first.get('lng')} "
                f"name={first.get('name')}"
            )

        return jsonify(slots)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/get_slot/<int:slot_id>')
def get_slot_details(slot_id):
    try:
        owner_column = get_parking_owner_column()
        slot_columns = get_parking_slot_columns()
        available_filter = "AND ps.available = TRUE" if 'available' in slot_columns else ""
        parking_name_expr = "COALESCE(ps.name, ps.location)" if 'name' in slot_columns else "ps.location"
        parking_type_expr = "ps.parking_type" if 'parking_type' in slot_columns else "'Parking'"
        address_expr = "ps.address" if 'address' in slot_columns else "ps.location"
        area_expr = "ps.area" if 'area' in slot_columns else "NULL"
        city_expr = "ps.city" if 'city' in slot_columns else "'Chennai'"

        cursor.execute(
            f"""SELECT ps.slot_id, ps.{owner_column}, ps.location, ps.price_per_hour, ps.latitude, ps.longitude, 
                      {parking_name_expr} AS parking_name,
                      {parking_type_expr} AS parking_type,
                      {address_expr} AS address,
                      {area_expr} AS area,
                      {city_expr} AS city,
                      u.name, u.email
               FROM parking_slot ps
               JOIN users u ON ps.{owner_column} = u.user_id
               WHERE ps.slot_id = %s {available_filter}""",
            (slot_id,)
        )
        row = cursor.fetchone()
        if row:
            slot = {
                "id": row[0],
                "owner_id": row[1],
                "location": row[2],
                "price": float(row[3]),
                "lat": float(row[4]),
                "lng": float(row[5]),
                "name": row[6] or row[2],
                "parking_type": row[7] or "Parking",
                "address": row[8],
                "area": row[9],
                "city": row[10] or "Chennai",
                "full_address": build_full_address(row[8], row[9], row[10], row[2]),
                "owner_name": row[11],
                "owner_email": row[12]
            }
            return jsonify(slot)
        return jsonify({"error": "Slot not found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/parking/<int:slot_id>')
@login_required
def parking_details(slot_id):
    try:
        owner_column = get_parking_owner_column()
        slot_columns = get_parking_slot_columns()
        parking_name_expr = "COALESCE(ps.name, ps.location)" if 'name' in slot_columns else "ps.location"
        parking_type_expr = "ps.parking_type" if 'parking_type' in slot_columns else "'Parking'"
        address_expr = "ps.address" if 'address' in slot_columns else "ps.location"
        area_expr = "ps.area" if 'area' in slot_columns else "NULL"
        city_expr = "ps.city" if 'city' in slot_columns else "'Chennai'"

        cursor.execute(
            f"""SELECT ps.slot_id, ps.{owner_column}, ps.location, ps.price_per_hour, ps.latitude, ps.longitude,
                      {parking_name_expr} AS parking_name,
                      {parking_type_expr} AS parking_type,
                      {address_expr} AS address,
                      {area_expr} AS area,
                      {city_expr} AS city,
                      u.name, u.email
               FROM parking_slot ps
               JOIN users u ON ps.{owner_column} = u.user_id
               WHERE ps.slot_id = %s""",
            (slot_id,)
        )
        parking = cursor.fetchone()
        if not parking:
            return redirect(url_for('book_parking'))
        
        parking_data = {
            "id": parking[0],
            "owner_id": parking[1],
            "location": parking[2],
            "price": parking[3],
            "latitude": parking[4],
            "longitude": parking[5],
            "name": parking[6] or parking[2],
            "parking_type": parking[7] or "Parking",
            "address": parking[8],
            "area": parking[9],
            "city": parking[10] or "Chennai",
            "full_address": build_full_address(parking[8], parking[9], parking[10], parking[2]),
            "owner_name": parking[11],
            "owner_email": parking[12]
        }
        return render_template("parking_details.html", parking=parking_data)
    except Exception as e:
        return redirect(url_for('book_parking'))

@app.route('/booking/<int:slot_id>', methods=['GET', 'POST'])
@login_required
def booking(slot_id):
    if request.method == 'POST':
        try:
            data = request.get_json(silent=True) or {}
            start_time = (data.get('start_time') or '').strip()
            end_time = (data.get('end_time') or '').strip()
            user_id = session.get('user_id')

            if not start_time or not end_time:
                return jsonify({"error": "Please select both start and end time"}), 400

            start = _parse_datetime_value(start_time)
            end = _parse_datetime_value(end_time)
            if not start or not end:
                return jsonify({"error": "Invalid booking time format"}), 400

            if end <= start:
                return jsonify({"error": "End time must be after start time"}), 400
            
            # Get price per hour
            cursor.execute("SELECT price_per_hour FROM parking_slot WHERE slot_id = %s", (slot_id,))
            price_row = cursor.fetchone()
            if not price_row:
                return jsonify({"error": "Slot not found"}), 404
            
            price_per_hour = float(price_row[0])
            
            # Calculate duration in hours
            duration = (end - start).total_seconds() / 3600
            total_price = price_per_hour * max(duration, 1)
            
            # Store in session for payment page
            session['booking_data'] = {
                'slot_id': slot_id,
                'user_id': user_id,
                'start_time': start_time,
                'end_time': end_time,
                'total_price': total_price,
                'duration': duration
            }
            
            return jsonify({
                "success": True,
                "total_price": total_price,
                "duration": duration
            }), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    return render_template("booking.html", slot_id=slot_id)

@app.route('/payment')
@login_required
def payment():
    booking_data = session.get('booking_data')
    if not booking_data:
        return redirect(url_for('book_parking'))
    
    return render_template("payment.html", booking=booking_data)

@app.route('/complete-payment', methods=['POST'])
@login_required
def complete_payment():
    try:
        ensure_parking_enhancements()
        booking_data = session.get('booking_data')
        if not booking_data:
            return jsonify({"error": "No booking data"}), 400

        valid_user_id = ensure_session_user_exists()
        if not valid_user_id:
            return jsonify({"error": "Your session expired after database reset. Please login again."}), 401
        
        slot_id = booking_data['slot_id']
        user_id = valid_user_id
        start_time = booking_data['start_time']
        end_time = booking_data['end_time']
        total_price = booking_data['total_price']

        slot_columns = get_parking_slot_columns()
        capacity_expr = "booking_capacity" if 'booking_capacity' in slot_columns else "10"
        available_expr = "available" if 'available' in slot_columns else "TRUE"

        cursor.execute(
            f"""SELECT {capacity_expr} AS booking_capacity,
                          {available_expr} AS available_flag
                   FROM parking_slot
                  WHERE slot_id = %s""",
            (slot_id,)
        )
        slot_row = cursor.fetchone()
        if not slot_row:
            return jsonify({"error": "Slot not found"}), 404

        booking_capacity = int(slot_row[0] or 10)
        available_flag = bool(slot_row[1])

        if not available_flag:
            return jsonify({"error": "This parking slot is currently not available"}), 409

        cursor.execute(
            f"""SELECT COUNT(*)
                   FROM booking b
                  WHERE b.slot_id = %s
                    AND {get_active_booking_condition_sql('b')}""",
            (slot_id,)
        )
        active_booking_count = int(cursor.fetchone()[0] or 0)

        if active_booking_count >= max(booking_capacity, 1):
            return jsonify({"error": "This parking slot is fully booked. Please choose another slot."}), 409
        
        booking_cols = get_booking_columns()
        booking_user_col = get_booking_user_column()
        booking_status_col = get_booking_status_column()

        insert_columns = ['slot_id', booking_user_col, 'start_time', 'end_time']
        insert_values = [slot_id, user_id, start_time, end_time]

        if 'total_price' in booking_cols:
            insert_columns.append('total_price')
            insert_values.append(total_price)

        if booking_status_col:
            insert_columns.append(booking_status_col)
            insert_values.append('confirmed')

        placeholders = ', '.join(['%s'] * len(insert_columns))
        column_sql = ', '.join(insert_columns)

        cursor.execute(
            f"""INSERT INTO booking ({column_sql})
               VALUES ({placeholders})""",
            tuple(insert_values)
        )
        booking_id = cursor.lastrowid

        # Insert payment with schema compatibility (status/payment_status, user_id optional).
        payment_cols = get_payment_columns()
        payment_insert_cols = ['booking_id', 'amount']
        payment_insert_vals = [booking_id, total_price]

        if 'user_id' in payment_cols:
            payment_insert_cols.append('user_id')
            payment_insert_vals.append(user_id)

        if 'payment_method' in payment_cols:
            payment_insert_cols.append('payment_method')
            payment_insert_vals.append('GPAY')

        if 'status' in payment_cols:
            payment_insert_cols.append('status')
            payment_insert_vals.append('paid')
        elif 'payment_status' in payment_cols:
            payment_insert_cols.append('payment_status')
            payment_insert_vals.append('SUCCESS')

        payment_placeholders = ', '.join(['%s'] * len(payment_insert_cols))
        payment_cols_sql = ', '.join(payment_insert_cols)

        cursor.execute(
            f"""INSERT INTO payment ({payment_cols_sql})
               VALUES ({payment_placeholders})""",
            tuple(payment_insert_vals)
        )
        db.commit()
        
        # Clear session
        session.pop('booking_data', None)
        
        return jsonify({
            "success": True,
            "booking_id": booking_id,
            "message": "Payment Successful",
            "redirect_url": url_for('current_booking', booking_id=booking_id)
        }), 200
    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500


@app.route('/current-booking')
@app.route('/current-booking/<int:booking_id>')
@login_required
def current_booking(booking_id=None):
    try:
        user_id = session.get('user_id')
        booking = get_current_booking_for_user(user_id, booking_id=booking_id)
        return render_template("current_booking.html", booking=booking)
    except Exception:
        return render_template("current_booking.html", booking=None)


@app.route('/rate-parking/<int:booking_id>', methods=['POST'])
@login_required
def rate_parking(booking_id):
    try:
        ensure_parking_enhancements()
        user_id = session.get('user_id')
        data = request.get_json(silent=True) or request.form

        rating_value = data.get('rating')
        comment = (data.get('comment') or '').strip() if data else ''

        if rating_value is None:
            return jsonify({"error": "Rating is required"}), 400

        try:
            rating_value = int(rating_value)
        except (TypeError, ValueError):
            return jsonify({"error": "Rating must be a number from 1 to 5"}), 400

        if rating_value < 1 or rating_value > 5:
            return jsonify({"error": "Rating must be between 1 and 5"}), 400

        booking_user_match_expr = get_booking_user_match_expression('b')
        booking_status_col = get_booking_status_column()

        status_expr = f"COALESCE(b.{booking_status_col}, 'confirmed')" if booking_status_col else "'confirmed'"

        cursor.execute(
            f"""SELECT b.slot_id, {status_expr} AS booking_status, b.end_time
                  FROM booking b
                 WHERE b.booking_id = %s AND {booking_user_match_expr} = %s""",
            (booking_id, user_id)
        )
        booking_row = cursor.fetchone()

        if not booking_row:
            return jsonify({"error": "Booking not found"}), 404

        slot_id = booking_row[0]
        booking_status = str(booking_row[1] or 'confirmed').lower()
        booking_end_time = booking_row[2]

        if booking_status != 'completed' and (booking_end_time is None or booking_end_time > datetime.now()):
            return jsonify({"error": "You can rate only after booking completion"}), 400

        cursor.execute(
            """INSERT INTO parking_ratings (booking_id, slot_id, user_id, rating, comment)
               VALUES (%s, %s, %s, %s, %s)
               ON DUPLICATE KEY UPDATE
                    rating = VALUES(rating),
                    comment = VALUES(comment),
                    updated_at = CURRENT_TIMESTAMP""",
            (booking_id, slot_id, user_id, rating_value, comment or None)
        )

        cursor.execute(
            """SELECT ROUND(AVG(rating), 1) AS avg_rating, COUNT(*) AS rating_count
                 FROM parking_ratings
                WHERE slot_id = %s""",
            (slot_id,)
        )
        rating_row = cursor.fetchone()

        db.commit()
        return jsonify(
            {
                "success": True,
                "message": "Rating saved",
                "avg_rating": float(rating_row[0]) if rating_row and rating_row[0] is not None else 0.0,
                "rating_count": int(rating_row[1]) if rating_row and rating_row[1] is not None else 0
            }
        ), 200
    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500


@app.route('/cancel-booking/<int:booking_id>', methods=['POST'])
@login_required
def cancel_booking(booking_id):
    try:
        user_id = session.get('user_id')
        booking_user_match_expr = get_booking_user_match_expression('')
        booking_status_col = get_booking_status_column()

        if not booking_status_col:
            return jsonify({"error": "Cancel not supported on current schema"}), 400

        cursor.execute(
            f"""UPDATE booking
                   SET {booking_status_col} = 'cancelled'
                                 WHERE booking_id = %s AND {booking_user_match_expr} = %s""",
            (booking_id, user_id)
        )
        db.commit()
        return jsonify({"success": True}), 200
    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500

@app.route('/delete-booking/<int:booking_id>', methods=['POST'])
@login_required
def delete_booking(booking_id):
    try:
        user_id = session.get('user_id')
        booking_user_match_expr = get_booking_user_match_expression('')

        cursor.execute(
            f"""SELECT booking_id
                  FROM booking
                 WHERE booking_id = %s AND {booking_user_match_expr} = %s""",
            (booking_id, user_id)
        )
        booking_row = cursor.fetchone()

        if not booking_row:
            return jsonify({"error": "Booking not found or unauthorized"}), 404

        # Clean up dependent payment row first for schemas without ON DELETE CASCADE.
        cursor.execute("SHOW TABLES LIKE 'payment'")
        if cursor.fetchone():
            cursor.execute("DELETE FROM payment WHERE booking_id = %s", (booking_id,))

        cursor.execute(
            f"""DELETE FROM booking 
                WHERE booking_id = %s AND {booking_user_match_expr} = %s""",
            (booking_id, user_id)
        )
        db.commit()

        return jsonify({"success": True}), 200
    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500

@app.route('/delete-rental/<int:slot_id>', methods=['POST'])
@login_required
def delete_rental(slot_id):
    try:
        user_id = session.get('user_id')
        owner_column = get_parking_owner_column()
        ensure_user_listed_slots_table()

        cursor.execute(
            f"""SELECT slot_id
                  FROM parking_slot
                 WHERE slot_id = %s AND {owner_column} = %s""",
            (slot_id, user_id)
        )
        slot_row = cursor.fetchone()

        if not slot_row:
            return jsonify({"error": "Parking slot not found or unauthorized"}), 404

        # Remove dependent bookings/payments before deleting the slot.
        cursor.execute("SELECT booking_id FROM booking WHERE slot_id = %s", (slot_id,))
        related_booking_ids = [row[0] for row in cursor.fetchall()]

        if related_booking_ids:
            cursor.execute("SHOW TABLES LIKE 'payment'")
            if cursor.fetchone():
                payment_placeholders = ', '.join(['%s'] * len(related_booking_ids))
                cursor.execute(
                    f"DELETE FROM payment WHERE booking_id IN ({payment_placeholders})",
                    tuple(related_booking_ids)
                )

            cursor.execute("DELETE FROM booking WHERE slot_id = %s", (slot_id,))

        cursor.execute(
            "DELETE FROM user_listed_slots WHERE slot_id = %s AND user_id = %s",
            (slot_id, user_id)
        )

        cursor.execute(
            f"""DELETE FROM parking_slot 
                WHERE slot_id = %s AND {owner_column} = %s""",
            (slot_id, user_id)
        )
        db.commit()

        return jsonify({"success": True}), 200
    except Exception as e:
        db.rollback()
        return jsonify({"error": str(e)}), 500

# ==================== DASHBOARD ROUTES ====================

@app.route('/dashboard')
@login_required
def dashboard():
    try:
        user_id = session.get('user_id')
        ensure_user_listed_slots_table()
        booking_columns = get_booking_columns()
        slot_columns = get_parking_slot_columns()
        booking_user_match_expr = get_booking_user_match_expression('b')
        booking_user_match_expr_no_alias = get_booking_user_match_expression('')
        booking_status_col = get_booking_status_column()
        owner_column = get_parking_owner_column()

        booking_status_expr = f"b.{booking_status_col}" if booking_status_col else "'confirmed'"
        booking_total_expr = "b.total_price" if 'total_price' in booking_columns else "TIMESTAMPDIFF(MINUTE, b.start_time, b.end_time) / 60.0 * ps.price_per_hour"
        booking_order_expr = "b.created_at DESC" if 'created_at' in booking_columns else "b.booking_id DESC"
        slot_name_expr = "COALESCE(ps.name, ps.location)" if 'name' in slot_columns else "ps.location"
        slot_address_expr = "ps.address" if 'address' in slot_columns else "ps.location"
        slot_area_expr = "ps.area" if 'area' in slot_columns else "NULL"
        slot_city_expr = "ps.city" if 'city' in slot_columns else "'Chennai'"
        rental_order_expr = "ps.created_at DESC" if 'created_at' in slot_columns else "ps.slot_id DESC"
        rental_available_from_expr = "ps.available_from" if 'available_from' in slot_columns else "NULL"
        rental_available_to_expr = "ps.available_to" if 'available_to' in slot_columns else "NULL"
        rental_available_expr = "ps.available" if 'available' in slot_columns else "TRUE"

        if booking_status_col:
            cursor.execute(
                f"""UPDATE booking
                       SET {booking_status_col} = 'completed'
                                         WHERE {booking_user_match_expr_no_alias} = %s
                       AND end_time < NOW()
                       AND COALESCE({booking_status_col}, 'confirmed') NOT IN ('cancelled', 'completed')""",
                (user_id,)
            )
            db.commit()
        
        # Get booked slots
        cursor.execute(
            f"""SELECT b.booking_id, {slot_name_expr} AS parking_name,
                      {slot_address_expr} AS address, {slot_area_expr} AS area, {slot_city_expr} AS city,
                      b.start_time, b.end_time, {booking_total_expr} AS total_price,
                      {booking_status_expr} AS booking_status, ps.price_per_hour
               FROM booking b
               JOIN parking_slot ps ON b.slot_id = ps.slot_id
               WHERE {booking_user_match_expr} = %s
               ORDER BY {booking_order_expr}
               LIMIT 100""",
            (user_id,)
        )
        bookings = cursor.fetchall()
        
        # Get rented slots
        cursor.execute(
            f"""SELECT ps.slot_id, ps.location, ps.price_per_hour,
                             {rental_available_from_expr} AS available_from,
                             {rental_available_to_expr} AS available_to,
                             {rental_available_expr} AS available
               FROM parking_slot ps
               JOIN user_listed_slots uls ON uls.slot_id = ps.slot_id
               WHERE ps.{owner_column} = %s AND uls.user_id = %s
                    ORDER BY {rental_order_expr}""",
            (user_id, user_id)
        )
        rented_slots = cursor.fetchall()

        active_bookings_list = []
        history_bookings_list = []
        current_time = datetime.now()
        for booking in bookings:
            start_time = booking[5]
            end_time = booking[6]
            booking_status = str(booking[8] or 'confirmed').lower()
            booking_item = {
                "booking_id": booking[0],
                "location": booking[1],
                "address": build_full_address(booking[2], booking[3], booking[4], booking[1]),
                "start_time": format_datetime_12h(start_time),
                "end_time": format_datetime_12h(end_time),
                "start_time_raw": str(start_time),
                "end_time_raw": str(end_time),
                "total_price": float(booking[7]) if booking[7] is not None else 0.0,
                "status": booking_status,
                "price_per_hour": float(booking[9]) if booking[9] is not None else 0.0
            }

            if booking_status == 'cancelled':
                continue

            if end_time and end_time < current_time:
                booking_item["status"] = "completed"
                history_bookings_list.append(booking_item)
            elif booking_status == 'completed':
                booking_item["status"] = "completed"
                history_bookings_list.append(booking_item)
            else:
                active_bookings_list.append(booking_item)
        
        rented_list = []
        for slot in rented_slots:
            rented_list.append({
                "slot_id": slot[0],
                "location": slot[1],
                "price_per_hour": float(slot[2]),
                "available_from": format_datetime_12h(slot[3]) if slot[3] else "N/A",
                "available_to": format_datetime_12h(slot[4]) if slot[4] else "N/A",
                "available_from_raw": str(slot[3]) if slot[3] else None,
                "available_to_raw": str(slot[4]) if slot[4] else None,
                "available": bool(slot[5])
            })
        
        current_booking = get_current_booking_for_user(user_id)
        return render_template(
            "dashboard.html",
            bookings=active_bookings_list,
            booking_history=history_bookings_list,
            rented_slots=rented_list,
            current_booking=current_booking
        )
    except Exception as e:
        return redirect(url_for('home'))

if __name__ == "__main__":
    app.run(debug=True, host='127.0.0.1', port=5000) 