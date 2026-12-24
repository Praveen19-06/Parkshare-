"""For people who rent out a space: listings, photos, reservations and earnings."""
import os
import re
import secrets
from datetime import date, timedelta
from pathlib import Path

from flask import Blueprint, abort, current_app, flash, g, jsonify, redirect, render_template, request, url_for
from PIL import Image, ImageOps

from . import booking, db, spaces
from .auth import login_required
from .places import in_chennai, nearest_area
from .routes import TYPE_LABELS, VEHICLE_LABELS
from .timeutil import now
from .trips import SHOW, page_of

bp = Blueprint("owner", __name__)
TICKS = ("covered", "cctv", "guarded", "ev_charging", "step_free", "indoor")
MAX_PHOTOS = 8
MAX_CLOSURES = 60
# Money the owner has earned: finished bookings, and what was kept from late cancellations.
EARNED = "((b.status = 'confirmed' AND b.ends_at <= %s) OR (b.status = 'cancelled' AND b.owner_amount > 0))"


def own_space(space_id):
    found = spaces.get(space_id)
    if not found or found["owner_id"] != g.user["user_id"]:
        abort(404, "That isn't one of your spaces.")
    return found


# --- Listings ---

@bp.get("/my-spaces")
@login_required
def my_spaces():
    me, at = g.user["user_id"], now()
    mine = db.rows(f"{spaces.SELECT} WHERE s.owner_id = %s ORDER BY s.created_at DESC, s.space_id DESC", (me,))
    counts = db.row("""SELECT COUNT(CASE WHEN b.status = 'pending' AND b.hold_expires_at > %s THEN 1 END) AS pending,
                              COUNT(CASE WHEN b.status = 'confirmed' AND b.ends_at > %s THEN 1 END) AS confirmed,
                              COUNT(CASE WHEN b.status = 'confirmed' AND b.ends_at <= %s THEN 1 END) AS completed,
                              COUNT(CASE WHEN b.status = 'cancelled' THEN 1 END) AS cancelled
                         FROM bookings b JOIN spaces s ON s.space_id = b.space_id WHERE s.owner_id = %s""", (at, at, at, me))
    performance = {p["space_id"]: p for p in db.rows(f"""
        SELECT b.space_id, COUNT(*) AS bookings, SUM(b.owner_amount) AS earned FROM bookings b JOIN spaces s ON s.space_id = b.space_id
         WHERE s.owner_id = %s AND {EARNED} GROUP BY b.space_id""", (me, at))}
    guests = db.rows("""SELECT b.*, s.title, u.name AS driver FROM bookings b JOIN spaces s ON s.space_id = b.space_id
                          JOIN users u ON u.user_id = b.user_id
                         WHERE s.owner_id = %s AND b.status = 'confirmed' AND b.ends_at > %s ORDER BY b.starts_at LIMIT 5""", (me, at))
    return render_template("my_spaces.html", mine=mine, counts=counts, performance=performance, guests=guests,
                           earned=sum(float(p["earned"] or 0) for p in performance.values()), at=at)


def read_space_form(form):
    """Check a listing. Returns (columns, closed dates) or raises ValueError with a message to show."""
    def number(name, low, high, label, kind=float, optional=False, default=None):
        text = form.get(name, "").strip()
        if not text and (optional or default is not None):
            return default
        try:
            value = kind(text)
        except ValueError:
            raise ValueError(f"{label} must be a number.") from None
        if not low <= value <= high:  # also refuses "nan"
            raise ValueError(f"{label} must be between {low} and {high}.")
        return value

    def text(name, low, high, message):
        value = form.get(name, "").strip()
        if not low <= len(value) <= high:
            raise ValueError(message)
        return value

    address = text("address", 5, 255, "Enter the full address, so drivers can find it.")
    pincode = text("pincode", 6, 6, "Enter the 6-digit PIN code.")
    if not re.fullmatch(r"[1-9]\d{5}", pincode):
        raise ValueError("Enter the 6-digit PIN code.")
    try:
        lat, lng = float(form.get("lat", "")), float(form.get("lng", ""))
    except ValueError:
        raise ValueError("Click the map to put the pin on your space.") from None
    if not in_chennai(lat, lng):
        raise ValueError("The pin is outside Chennai. Move it onto your space.")
    title = text("title", 3, 100, "Give the space a name of 3 to 100 characters.")
    description = text("description", 20, 1500, "Describe the space in at least 20 characters.")
    if form.get("parking_type") not in TYPE_LABELS:
        raise ValueError("Choose the type of parking.")
    if form.get("largest_vehicle") not in VEHICLE_LABELS:
        raise ValueError("Choose the largest vehicle that fits.")
    opens = number("open_minute", 0, 1440, "Opening time", int)
    closes = number("close_minute", 0, 1440, "Closing time", int)
    if closes <= opens:
        raise ValueError("The closing time must be after the opening time.")
    days = {int(d) for d in form.getlist("open_days") if d in "0123456" and len(d) == 1}
    if not days:
        raise ValueError("Choose at least one day when the space is open.")
    shortest = number("min_minutes", 30, 1440, "Shortest booking", int, default=30)
    longest = number("max_hours", 1, 72, "Longest booking", int, default=72)
    if shortest > longest * 60:
        raise ValueError("The shortest booking can't be longer than the longest booking.")

    closed = set()
    for item in filter(None, re.split(r"[,\s]+", form.get("closed_days", ""))):
        try:
            day = date.fromisoformat(item)
        except ValueError:
            raise ValueError("Closed dates must look like 2026-01-31.") from None
        if day >= now().date():
            closed.add(day)
    if len(closed) > MAX_CLOSURES:
        raise ValueError(f"Choose up to {MAX_CLOSURES} closed dates.")

    return {
        "title": title, "description": description, "address": address, "pincode": pincode,
        "area": nearest_area(lat, lng), "latitude": lat, "longitude": lng, "parking_type": form["parking_type"],
        "largest_vehicle": form["largest_vehicle"], "capacity": number("capacity", 1, 200, "Number of bays", int),
        "max_height_cm": number("max_height_cm", 100, 600, "Height limit", int, optional=True),
        "max_length_cm": number("max_length_cm", 100, 1500, "Length limit", int, optional=True),
        "open_minute": opens, "close_minute": closes, "open_days": sum(1 << d for d in days),
        "min_minutes": shortest, "max_hours": longest,
        "notice_minutes": number("notice_minutes", 0, 2880, "Notice", int, default=0),
        "price_per_hour": number("price_per_hour", 1, 1000, "Price per hour"),
        "price_per_day": number("price_per_day", 1, 10000, "Price per day", optional=True),
        "price_overnight": number("price_overnight", 1, 10000, "Overnight price", optional=True),
        "extra_fee": number("extra_fee", 0, 1000, "Extra charge", default=0),
        "notes": form.get("notes", "").strip()[:400] or None, **{t: t in form for t in TICKS},
    }, closed


@bp.route("/my-spaces/new", methods=["GET", "POST"])
@bp.route("/my-spaces/<int:space_id>/edit", methods=["GET", "POST"])
@login_required
def edit_space(space_id=None):
    existing = own_space(space_id) if space_id else None
    shown = existing or {"open_minute": 480, "close_minute": 1320, "open_days": 127, "capacity": 1, "largest_vehicle": "car",
                         "min_minutes": 30, "max_hours": 72, "notice_minutes": 0, "parking_type": "driveway"}
    if request.method == "POST":
        try:
            columns, closed = read_space_form(request.form)
        except ValueError as error:
            if request.headers.get("X-CSRF-Token"):  # Sent by the step-by-step form
                abort(400, str(error))
            flash(str(error), "error")
            shown = {**request.form.to_dict(), "latitude": request.form.get("lat"), "longitude": request.form.get("lng"),
                     "open_days": sum(1 << int(d) for d in set(request.form.getlist("open_days")) if d in list("0123456"))}
            for name in ("open_minute", "close_minute", "min_minutes", "max_hours", "notice_minutes"):
                shown[name] = int(shown[name]) if str(shown.get(name, "")).isdigit() else 0
        else:
            saved_id = save_space(space_id, columns, closed)
            after = url_for("owner.edit_space", space_id=saved_id) if existing else url_for("owner.listed", space_id=saved_id)
            if request.headers.get("X-CSRF-Token"):
                return jsonify(space_id=saved_id, next=after)
            if existing:
                flash("Changes saved.", "ok")
            return redirect(after)
    return render_template("space_form.html", s=shown, editing=bool(existing), photos=spaces.photos(space_id) if existing else [],
                           max_photos=MAX_PHOTOS)


def save_space(space_id, columns, closed):
    """Column names come from read_space_form, never from the request."""
    with db.transaction():
        if space_id:
            sets = ", ".join(f"{c} = %s" for c in columns)
            db.run(f"UPDATE spaces SET {sets} WHERE space_id = %s", (*columns.values(), space_id))
            db.run("DELETE FROM space_closures WHERE space_id = %s", (space_id,))
        else:
            marks = ", ".join(["%s"] * (len(columns) + 1))
            space_id, _ = db.run(f"INSERT INTO spaces (owner_id, {', '.join(columns)}) VALUES ({marks})", (g.user["user_id"], *columns.values()))
        for day in closed:
            db.run("INSERT INTO space_closures (space_id, day) VALUES (%s, %s)", (space_id, day))
    return space_id


@bp.get("/my-spaces/<int:space_id>/listed")
@login_required
def listed(space_id):
    return render_template("listed.html", s=own_space(space_id))


@bp.post("/my-spaces/<int:space_id>/toggle")
@login_required
def toggle_space(space_id):
    active = not own_space(space_id)["is_active"]
    db.run("UPDATE spaces SET is_active = %s WHERE space_id = %s", (active, space_id))
    flash("Your space is taking bookings again." if active else "Paused. Bookings already made still stand.", "ok")
    return redirect(url_for("owner.my_spaces"))


# --- Photos ---

@bp.post("/my-spaces/<int:space_id>/photos")
@login_required
def add_photo(space_id):
    """Save one photo. It is redrawn as a new JPEG, which drops anything hidden in the file and its location data."""
    own_space(space_id)
    if len(spaces.photos(space_id)) >= MAX_PHOTOS:
        abort(400, f"A space can have up to {MAX_PHOTOS} photos.")
    upload = request.files.get("photo") or abort(400, "Choose a photo.")
    folder = Path(current_app.config["UPLOAD_DIR"])
    folder.mkdir(exist_ok=True)
    name = secrets.token_hex(16) + ".jpg"
    try:
        with Image.open(upload.stream, formats=("JPEG", "PNG", "WEBP")) as image:
            if image.width * image.height > 40_000_000:
                abort(400, "That photo is too large. Use one under 40 megapixels.")
            image = ImageOps.exif_transpose(image).convert("RGB")
            image.thumbnail((1600, 1600))
            image.save(folder / name, "JPEG", quality=82)
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        abort(400, "That file isn't a photo we can read. Use a JPG, PNG or WebP.")
    photo_id, _ = db.run("INSERT INTO space_photos (space_id, filename) VALUES (%s, %s)", (space_id, name))
    return jsonify(photo_id=photo_id, url=url_for("routes.photo", name=name))


@bp.post("/my-spaces/<int:space_id>/photos/<int:photo_id>/remove")
@login_required
def remove_photo(space_id, photo_id):
    own_space(space_id)
    found = db.row("SELECT filename FROM space_photos WHERE photo_id = %s AND space_id = %s", (photo_id, space_id))
    if not found:
        abort(404, "That photo is already gone.")
    db.run("DELETE FROM space_photos WHERE photo_id = %s", (photo_id,))
    try:
        os.remove(Path(current_app.config["UPLOAD_DIR"]) / found["filename"])
    except OSError as error:  # Windows refuses while someone is viewing it. The listing no longer shows it either way
        current_app.logger.warning("Photo file not removed: %s", type(error).__name__)
    return jsonify(ok=True)


# --- Reservations and earnings ---

@bp.get("/rentals")
@login_required
def rentals():
    booking.expire_holds()
    show = request.args.get("show") if request.args.get("show") in SHOW else "upcoming"
    found, page, more = page_of(
        """SELECT b.*, s.title, u.name AS driver, u.phone AS driver_phone, p.status AS payment_status FROM bookings b
             JOIN spaces s ON s.space_id = b.space_id JOIN users u ON u.user_id = b.user_id
             LEFT JOIN payments p ON p.booking_id = b.booking_id""",
        f"s.owner_id = %s AND {SHOW[show]} AND b.status <> 'expired'", (g.user["user_id"], now()),
        "b.starts_at" + ("" if show == "upcoming" else " DESC"))
    return render_template("rentals.html", bookings=found, show=show, page=page, more=more, at=now())


@bp.get("/earnings")
@login_required
def earnings():
    me, at = g.user["user_id"], now()
    join = "FROM bookings b JOIN spaces s ON s.space_id = b.space_id"
    months = {m["month"]: float(m["total"]) for m in db.rows(
        f"""SELECT DATE_FORMAT(b.starts_at, '%Y-%m') AS month, SUM(b.owner_amount) AS total {join}
             WHERE s.owner_id = %s AND {EARNED} GROUP BY month""", (me, at))}
    first, chart = at.date().replace(day=1), []
    for _ in range(6):
        chart.insert(0, {"label": f"{first:%b}", "total": months.get(f"{first:%Y-%m}", 0)})
        first = (first - timedelta(days=1)).replace(day=1)
    totals = db.row(f"""SELECT COALESCE(SUM(b.owner_amount), 0) AS earned,
                               COALESCE(SUM(CASE WHEN b.pay_method = 'online' THEN b.owner_amount END), 0) AS online {join}
                         WHERE s.owner_id = %s AND {EARNED}""", (me, at))
    ahead = db.row(f"SELECT COALESCE(SUM(b.owner_amount), 0) AS total {join} WHERE s.owner_id = %s AND b.status = 'confirmed' AND b.ends_at > %s", (me, at))
    found, page, more = page_of(f"SELECT b.*, s.title {join}",
                                f"s.owner_id = %s AND {EARNED}", (me, at), "b.starts_at DESC")
    return render_template("earnings.html", totals=totals, ahead=ahead["total"], chart=chart,
                           top=max((c["total"] for c in chart), default=0), bookings=found, page=page, more=more)
