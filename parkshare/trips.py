"""A driver's bookings: booking, checkout, payment, the pass, cancelling and rating."""
import json
from datetime import datetime

import segno
from flask import Blueprint, abort, current_app, flash, g, jsonify, make_response, redirect, render_template, request, url_for

from . import booking, db, payments
from .auth import login_required
from .filters import FilterError, clean, to_json
from .notify import notify
from .routes import visible_space
from .timeutil import CHENNAI, now

bp = Blueprint("trips", __name__)
PER_PAGE = 10
SHOW = {
    "upcoming": "((b.status = 'confirmed' AND b.ends_at > %s) OR b.status = 'pending')",
    "completed": "(b.status = 'confirmed' AND b.ends_at <= %s)",
    "cancelled": "(b.status IN ('cancelled', 'expired') AND %s IS NOT NULL)",
}


def page_of(select, where, params, order):
    """One page of rows, and whether there is another."""
    page = max(1, request.args.get("page", 1, int))
    found = db.rows(f"{select} WHERE {where} ORDER BY {order} LIMIT %s OFFSET %s", (*params, PER_PAGE + 1, (page - 1) * PER_PAGE))
    return found[:PER_PAGE], page, len(found) > PER_PAGE


def my_booking(booking_id):
    found = booking.details(booking_id)
    if not found or found["user_id"] != g.user["user_id"]:
        abort(404, "That isn't one of your bookings.")
    return found


# --- Book: times, vehicle, review ---

@bp.route("/space/<int:space_id>/book", methods=["GET", "POST"])
@login_required
def book(space_id):
    found = visible_space(space_id)
    values, status = request.values, 200
    if request.method == "POST":
        try:
            start, end = datetime.fromisoformat(values.get("start", "")), datetime.fromisoformat(values.get("end", ""))
            # Pressing the button twice goes back to the booking that is already being paid for.
            same = db.row("""SELECT booking_id FROM bookings WHERE space_id = %s AND user_id = %s AND status = 'pending'
                              AND hold_expires_at > %s AND starts_at = %s AND ends_at = %s AND vehicle_number = %s""",
                          (space_id, g.user["user_id"], now(), start, end, booking.tidy_plate(values.get("plate"))))
            booking_id = same["booking_id"] if same else booking.book(
                space_id, g.user["user_id"], start, end, values.get("vehicle"), values.get("plate"), values.get("coupon"))
            return redirect(url_for("trips.checkout", booking_id=booking_id))
        except ValueError:
            flash("Choose a start and an end time.", "error")
        except booking.BookingError as error:
            flash(str(error), "error")
        status = 409
    try:
        filters = clean({k: values.get(k) for k in ("start", "end", "vehicle")})
    except FilterError:
        filters = clean({})
    last = db.row("SELECT vehicle_number FROM bookings WHERE user_id = %s ORDER BY booking_id DESC LIMIT 1", (g.user["user_id"],))
    plate = values.get("plate") or (last["vehicle_number"] if last else "")
    return render_template("book.html", s=found, filters=to_json(filters), plate=plate[:15], coupon=values.get("coupon", "")[:20],
                           policy=booking), status


# --- Checkout ---

@bp.get("/checkout/<int:booking_id>")
@login_required
def checkout(booking_id):
    booking.expire_holds()
    b = my_booking(booking_id)
    if b["status"] in ("confirmed", "cancelled"):
        return redirect(url_for("trips.show", booking_id=booking_id))
    left = max(0, int((b["hold_expires_at"] - datetime.now(CHENNAI).replace(tzinfo=None)).total_seconds()))
    return render_template("checkout.html", b=b, seconds=left, online=payments.enabled(), policy=booking,
                           test_mode=current_app.config["RAZORPAY_KEY_ID"].startswith("rzp_test_"))


def pending(booking_id):
    booking.expire_holds()
    b = my_booking(booking_id)
    if b["status"] != "pending":
        abort(409 if b["status"] == "expired" else 400, "The time to pay for this booking has run out. Please book again."
              if b["status"] == "expired" else "This booking is already finished.")
    return b


@bp.post("/checkout/<int:booking_id>/arrival")
@login_required
def pay_on_arrival(booking_id):
    try:
        booking.confirm_on_arrival(booking_id, g.user["user_id"])
    except booking.BookingError as error:
        flash(str(error), "error")
        return redirect(url_for("trips.checkout", booking_id=booking_id))
    return redirect(url_for("trips.show", booking_id=booking_id, new=1))


@bp.post("/checkout/<int:booking_id>/order")
@login_required
def create_order(booking_id):
    b = pending(booking_id)
    if not payments.enabled():
        abort(400, "Online payment isn't set up on this site yet.")
    try:
        order_id = payments.order_for(b)
    except payments.PaymentError as error:
        abort(400, str(error))
    return jsonify(key=current_app.config["RAZORPAY_KEY_ID"], order_id=order_id, amount=payments.paise(b["total_price"]),
                   name=g.user["name"], email=g.user["email"], phone=g.user["phone"] or "", title=b["title"])


@bp.post("/checkout/<int:booking_id>/verify")
@login_required
def verify(booking_id):
    my_booking(booking_id)
    body = request.get_json(silent=True) or {}
    try:
        result = payments.verify(booking_id, str(body.get("razorpay_payment_id", ""))[:40], str(body.get("razorpay_signature", ""))[:200])
    except payments.PaymentError as error:
        abort(400, str(error))
    return jsonify(result=result, next=url_for("trips.show", booking_id=booking_id, new=1))


@bp.post("/checkout/<int:booking_id>/check")
@login_required
def check(booking_id):
    my_booking(booking_id)
    try:
        result = payments.check(booking_id)
    except payments.PaymentError as error:
        abort(400, str(error))
    return jsonify(result=result, next=url_for("trips.show", booking_id=booking_id, new=1))


@bp.post("/webhooks/razorpay")
def webhook():
    """Razorpay calls this when a payment changes, even if the driver closed the page."""
    secret = current_app.config["RAZORPAY_WEBHOOK_SECRET"]
    if not secret or not payments.signed(request.get_data(), request.headers.get("X-Razorpay-Signature"), secret):
        abort(400, "Bad signature.")
    event = json.loads(request.get_data())
    if event.get("event") in ("payment.authorized", "payment.captured", "payment.failed"):
        try:
            payments.settle(event["payload"]["payment"]["entity"])
        except payments.PaymentError as error:
            current_app.logger.warning("Webhook: %s", error)
    return "", 204


# --- Bookings ---

@bp.get("/bookings")
@login_required
def bookings():
    booking.expire_holds()
    show = request.args.get("show") if request.args.get("show") in SHOW else "upcoming"
    found, page, more = page_of(
        """SELECT b.*, s.title, s.address, s.area, p.status AS payment_status, r.stars FROM bookings b
             JOIN spaces s ON s.space_id = b.space_id LEFT JOIN payments p ON p.booking_id = b.booking_id
             LEFT JOIN ratings r ON r.booking_id = b.booking_id""",
        f"b.user_id = %s AND {SHOW[show]}", (g.user["user_id"], now()), "b.starts_at" + ("" if show == "upcoming" else " DESC"))
    return render_template("bookings.html", bookings=found, show=show, page=page, more=more, at=now())


def pass_link(b):
    return current_app.config["SITE_URL"] + url_for("trips.check_pass", token=b["pass_token"])


@bp.get("/bookings/<int:booking_id>")
@login_required
def show(booking_id):
    booking.expire_holds()
    b = my_booking(booking_id)
    if b["status"] in ("pending", "expired"):
        return redirect(url_for("trips.checkout", booking_id=booking_id))
    return render_template("booking.html", b=b, at=now(), new=request.args.get("new"), refund=booking.refund_due(b), policy=booking,
                           qr=segno.make(pass_link(b), error="m").svg_inline(scale=5, border=2, dark="#10151c", light="#fff"))


@bp.get("/bookings/<int:booking_id>/pass")
@login_required
def download_pass(booking_id):
    """The pass as one file that opens without a connection."""
    b = my_booking(booking_id)
    if b["status"] != "confirmed":
        abort(400, "Only a confirmed booking has a pass.")
    qr = segno.make(pass_link(b), error="m").svg_inline(scale=6, border=2, dark="#10151c", light="#fff")
    response = make_response(render_template("pass_file.html", b=b, qr=qr))
    response.headers["Content-Disposition"] = f"attachment; filename=parkshare-pass-PS{booking_id}.html"
    return response


@bp.post("/bookings/<int:booking_id>/cancel")
@login_required
def cancel(booking_id):
    before = booking.details(booking_id)
    try:
        refund = booking.cancel(booking_id, g.user["user_id"])
    except booking.BookingError as error:
        flash(str(error), "error")
    else:
        if refund:
            sent = payments.send_refund(booking_id)
            flash(f"Booking cancelled. ₹{refund:g} " + ("is being refunded." if sent else "will be refunded once the payment service answers."), "ok")
        else:
            flash("Booking cancelled.", "ok")
    by_owner = before and before["owner_id"] == g.user["user_id"]
    return redirect(url_for("owner.rentals") if by_owner else url_for("trips.bookings"))


@bp.post("/bookings/<int:booking_id>/rate")
@login_required
def rate(booking_id):
    stars, b = request.form.get("stars", ""), my_booking(booking_id)
    if b["status"] != "confirmed" or b["ends_at"] > now() or stars not in {"1", "2", "3", "4", "5"}:
        flash("You can rate a space from 1 to 5 stars once your booking has ended.", "error")
    else:
        try:
            db.run("INSERT INTO ratings (booking_id, space_id, stars, comment) VALUES (%s, %s, %s, %s)",
                   (booking_id, b["space_id"], int(stars), request.form.get("comment", "").strip()[:300] or None))
            notify(b["owner_id"], "New review", f"{b['title']} got {stars} out of 5.", url_for("routes.space", space_id=b["space_id"]))
            flash("Thanks. Your review is on the listing.", "ok")
        except db.DuplicateKey:
            flash("You've already rated this booking.", "error")
    return redirect(url_for("trips.show", booking_id=booking_id))


# --- Checking a pass at the gate ---

def booking_for_pass(token):
    found = db.row("SELECT booking_id FROM bookings WHERE pass_token = %s", (token,))
    b = found and booking.details(found["booking_id"])
    if not b or g.user["user_id"] not in (b["owner_id"], b["user_id"]):
        abort(404, "This pass isn't for one of your spaces or bookings.")
    return b


@bp.route("/pass/<token>", methods=["GET", "POST"])
@login_required
def check_pass(token):
    """Where the QR code leads. The owner sees whether the booking is real, and can check the driver in."""
    b = booking_for_pass(token)
    is_owner = g.user["user_id"] == b["owner_id"]
    valid = b["status"] == "confirmed" and b["ends_at"] > now()
    if request.method == "POST":
        if not is_owner or not valid:
            abort(400, "This pass can't be checked in.")
        db.run("UPDATE bookings SET checked_in_at = %s WHERE booking_id = %s AND checked_in_at IS NULL", (now(), b["booking_id"]))
        flash("Driver checked in.", "ok")
        return redirect(url_for("trips.check_pass", token=token))
    return render_template("pass_check.html", b=b, valid=valid, is_owner=is_owner, at=now())
