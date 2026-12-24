"""Making, confirming and cancelling bookings.

A booking starts as 'pending' and holds the bay for a few minutes while the
driver pays. It becomes 'confirmed' only through confirm().
"""
import re
import secrets
from datetime import timedelta

from flask import current_app

from . import db
from .filters import VEHICLES, FilterError, check_window
from .notify import notify, send_email
from .spaces import HOLDS_A_BAY, peak_overlap, price, problem
from .timeutil import clock, day_label, now

PLATE = re.compile(r"^[A-Z]{2}\d{1,2}[A-Z]{0,3}\d{4}$|^\d{2}BH\d{4}[A-Z]{1,2}$")
HOLD_MINUTES = 15
FREE_CANCEL_HOURS = 2
LATE_REFUND_PERCENT = 50


class BookingError(Exception):
    pass


def tidy_plate(plate):
    plate = re.sub(r"[\s-]", "", plate or "").upper()
    if not PLATE.match(plate):
        raise BookingError("Enter the vehicle number as on the plate, like TN 09 AB 1234.")
    return plate


def quote(space, start, end, coupon=None):
    """The full price breakdown for paying online. Always worked out here, never in the browser."""
    charge = price(space, start, end)
    off = min(charge * coupon["percent_off"] / 100, float(coupon["max_off"])) if coupon else 0
    fee = charge * current_app.config["PLATFORM_FEE_PERCENT"] / 100
    tax = fee * current_app.config["GST_PERCENT"] / 100
    parts = {"parking_charge": charge, "discount": round(off, 2), "platform_fee": round(fee, 2), "tax": round(tax, 2)}
    parts["total"] = round(charge - parts["discount"] + parts["platform_fee"] + parts["tax"], 2)
    return parts


def find_coupon(code, user_id):
    code = (code or "").strip().upper()
    if not code:
        return None
    coupon = db.row("SELECT * FROM coupons WHERE code = %s AND is_active AND expires_on >= %s", (code, now().date()))
    if not coupon:
        raise BookingError("That coupon code isn't valid or has expired.")
    if db.row(f"SELECT 1 FROM bookings WHERE user_id = %s AND coupon_code = %s AND {HOLDS_A_BAY} LIMIT 1", (user_id, code, now())):
        raise BookingError("You've already used that coupon.")
    return coupon


def free_bays(space, start, end, except_booking=0):
    """Call this inside a transaction that has locked the space's row.

    A locking read sees rows committed after this transaction began.
    """
    taken = db.rows(
        f"""SELECT starts_at, ends_at FROM bookings
             WHERE space_id = %s AND booking_id <> %s AND {HOLDS_A_BAY} AND starts_at < %s AND ends_at > %s
               FOR UPDATE""", (space["space_id"], except_booking, now(), end, start))
    return space["capacity"] - peak_overlap([(b["starts_at"], b["ends_at"]) for b in taken], start, end)


def book(space_id, user_id, start, end, vehicle, plate, coupon_code=None):
    """Hold one bay. Safe when several people go for the last bay at once.

    SELECT ... FOR UPDATE locks the space's row until this transaction ends, so
    a second request for the same space waits here. When it carries on, it
    counts bookings again and sees the one that was just made.
    """
    try:
        check_window(start, end)
    except FilterError as error:
        raise BookingError(str(error)) from None
    plate = tidy_plate(plate)
    if vehicle not in VEHICLES:
        raise BookingError("Choose a bike, car or SUV.")

    with db.transaction():
        space = db.row("SELECT * FROM spaces WHERE space_id = %s FOR UPDATE", (space_id,))
        if not space or not space["is_active"] or space["is_blocked"]:
            raise BookingError("The owner isn't taking bookings for this space right now.")
        if space["owner_id"] == user_id:
            raise BookingError("This is your own space, so you can't book it.")
        if VEHICLES.index(vehicle) > VEHICLES.index(space["largest_vehicle"]):
            raise BookingError(f"This space only fits a {space['largest_vehicle']} or smaller.")
        closed = db.rows("SELECT day FROM space_closures WHERE space_id = %s", (space_id,))
        space["closed_days"] = ",".join(c["day"].isoformat() for c in closed)
        rule = problem(space, start, end)
        if rule:
            raise BookingError(rule)
        if free_bays(space, start, end) < 1:
            raise BookingError("Someone has just taken the last bay for that time. Try another time or space.")
        coupon = find_coupon(coupon_code, user_id)
        cost = quote(space, start, end, coupon)
        booking_id, _ = db.run(
            """INSERT INTO bookings (space_id, user_id, vehicle_type, vehicle_number, starts_at, ends_at,
                                     status, hold_expires_at, pay_method, coupon_code, pass_token,
                                     parking_charge, discount, platform_fee, tax, total_price, owner_amount)
               VALUES (%s, %s, %s, %s, %s, %s, 'pending', %s, 'online', %s, %s, %s, %s, %s, %s, %s, %s)""",
            (space_id, user_id, vehicle, plate, start, end, now() + timedelta(minutes=HOLD_MINUTES),
             coupon and coupon["code"], secrets.token_hex(16), cost["parking_charge"], cost["discount"],
             cost["platform_fee"], cost["tax"], cost["total"], cost["parking_charge"]))
    return booking_id


def confirm_on_arrival(booking_id, user_id):
    """The driver will pay the owner in person: no online fee, and no coupon."""
    with db.transaction():
        booking = db.row("SELECT * FROM bookings WHERE booking_id = %s AND user_id = %s FOR UPDATE", (booking_id, user_id))
        if not booking or booking["status"] != "pending" or booking["hold_expires_at"] <= now():
            raise BookingError("The time to finish this booking has run out. Please book again.")
        if db.row("SELECT 1 FROM payments WHERE booking_id = %s AND status = 'paid'", (booking_id,)):
            raise BookingError("This booking has already been paid online.")
        db.run("""UPDATE bookings SET status = 'confirmed', pay_method = 'arrival', coupon_code = NULL, discount = 0,
                         platform_fee = 0, tax = 0, total_price = parking_charge WHERE booking_id = %s""", (booking_id,))
    tell_both(booking_id)


def tell_both(booking_id):
    """Tell the driver and the owner that a booking is confirmed."""
    b = details(booking_id)
    when = f"{day_label(b['starts_at'])}, {clock(b['starts_at'])}"
    due = f"₹{b['total_price']} paid online" if b["pay_method"] == "online" else f"pay ₹{b['total_price']} on arrival"
    notify(b["user_id"], "Booking confirmed", f"{b['title']}, {when}. {due}.", f"/bookings/{booking_id}")
    notify(b["owner_id"], "New booking", f"{b['driver_name']} booked {b['title']} for {when}.", "/rentals")
    send_email(b["driver_email"], f"Your parking booking PS{booking_id}",
               f"Hello {b['driver_name']},\n\nYour booking is confirmed.\n\n{b['title']}\n{b['address']}\n"
               f"From {b['starts_at']:%d %b %Y %H:%M} to {b['ends_at']:%d %b %Y %H:%M}\n"
               f"Vehicle {b['vehicle_number']}\n{due.capitalize()}\n\nYour pass is under My bookings on the site.\n")


def details(booking_id):
    return db.row("""SELECT b.*, s.title, s.address, s.latitude, s.longitude, s.owner_id, s.parking_type, s.notes,
                            o.name AS owner_name, o.phone AS owner_phone, o.email AS owner_email,
                            d.name AS driver_name, d.phone AS driver_phone, d.email AS driver_email,
                            p.status AS payment_status, p.method AS payment_method, p.refund_amount, p.gateway_payment_id,
                            r.stars, r.comment
                       FROM bookings b JOIN spaces s ON s.space_id = b.space_id
                       JOIN users o ON o.user_id = s.owner_id JOIN users d ON d.user_id = b.user_id
                       LEFT JOIN payments p ON p.booking_id = b.booking_id
                       LEFT JOIN ratings r ON r.booking_id = b.booking_id
                      WHERE b.booking_id = %s""", (booking_id,))


def expire_holds():
    """Mark unpaid bookings whose time ran out. Searches already ignore them."""
    db.run("UPDATE bookings SET status = 'expired' WHERE status = 'pending' AND hold_expires_at <= %s", (now(),))


def refund_due(booking, by_owner=False):
    """How much of an online payment goes back if it is cancelled now."""
    if booking["pay_method"] != "online" or booking["status"] != "confirmed":
        return 0.0
    total = float(booking["total_price"])
    if by_owner or booking["starts_at"] - now() >= timedelta(hours=FREE_CANCEL_HOURS):
        return total
    return round(total * LATE_REFUND_PERCENT / 100, 2)


def cancel(booking_id, user_id):
    """Cancel as the driver or as the space's owner. Returns the refund to send, in rupees."""
    with db.transaction():
        b = db.row("""SELECT b.*, s.owner_id, s.title FROM bookings b JOIN spaces s ON s.space_id = b.space_id
                       WHERE b.booking_id = %s FOR UPDATE""", (booking_id,))
        if not b or user_id not in (b["user_id"], b["owner_id"]):
            raise BookingError("That booking wasn't found.")
        if b["status"] not in ("confirmed", "pending") or b["starts_at"] <= now():
            raise BookingError("Only a booking that hasn't started can be cancelled.")
        by_owner = user_id == b["owner_id"]
        if by_owner and b["status"] == "pending":
            raise BookingError("The driver is still paying for this booking.")
        refund = refund_due(b, by_owner)
        # On a late cancellation the owner is paid from what wasn't refunded.
        kept = 0 if b["pay_method"] != "online" or b["status"] != "confirmed" else min(
            float(b["total_price"]) - refund, float(b["parking_charge"]))
        db.run("UPDATE bookings SET status = 'cancelled', owner_amount = %s WHERE booking_id = %s", (kept, booking_id))
        if refund:
            db.run("UPDATE payments SET status = 'refund_pending', refund_amount = %s WHERE booking_id = %s AND status = 'paid'",
                   (refund, booking_id))
    if b["status"] == "confirmed":
        when = f"{day_label(b['starts_at'])}, {clock(b['starts_at'])}"
        other, link = (b["user_id"], f"/bookings/{booking_id}") if by_owner else (b["owner_id"], "/rentals")
        notify(other, "Booking cancelled", f"{b['title']}, {when}, was cancelled by the {'owner' if by_owner else 'driver'}.", link)
    return refund
