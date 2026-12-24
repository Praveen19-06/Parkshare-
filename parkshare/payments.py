"""Online payments through Razorpay.

A payment counts only after three checks on the server: the signature Razorpay
gives the browser, the payment's own record fetched from Razorpay, and that its
order and amount match what we asked for. The browser is never trusted.
"""
import hashlib
import hmac
import logging

import requests
from flask import current_app

from . import db
from .booking import details, free_bays, tell_both
from .notify import notify
from .timeutil import now

log = logging.getLogger(__name__)
API = "https://api.razorpay.com/v1"


class PaymentError(Exception):
    pass


def enabled():
    """Test keys only, unless RAZORPAY_LIVE=1 is set on purpose."""
    key = current_app.config["RAZORPAY_KEY_ID"]
    return bool(key and current_app.config["RAZORPAY_KEY_SECRET"]
                and (key.startswith("rzp_test_") or current_app.config["RAZORPAY_LIVE"]))


def call(method, path, body=None):
    config = current_app.config
    try:
        reply = requests.request(method, API + path, json=body, timeout=15,
                                 auth=(config["RAZORPAY_KEY_ID"], config["RAZORPAY_KEY_SECRET"]))
        reply.raise_for_status()
        return reply.json()
    except (requests.RequestException, ValueError) as error:
        log.warning("Razorpay %s failed: %s", path.split("/")[1], type(error).__name__)
        raise PaymentError("The payment service isn't answering. You haven't been charged by us. Try again in a minute.") from error


def paise(rupees):
    return round(float(rupees) * 100)


def signed(message, signature, secret):
    expected = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode(), (signature or "").encode())


def order_for(booking):
    """The Razorpay order for a pending booking. Asking twice gives the same order, so nobody pays twice."""
    existing = db.row("SELECT gateway_order_id FROM payments WHERE booking_id = %s", (booking["booking_id"],))
    if existing:
        return existing["gateway_order_id"]
    order = call("POST", "/orders", {"amount": paise(booking["total_price"]), "currency": "INR",
                                     "receipt": f"PS{booking['booking_id']}"})
    try:
        db.run("INSERT INTO payments (booking_id, gateway_order_id, amount) VALUES (%s, %s, %s)",
               (booking["booking_id"], order["id"], booking["total_price"]))
    except db.DuplicateKey:  # Two tabs asked at once: use the order that was saved first
        return db.row("SELECT gateway_order_id FROM payments WHERE booking_id = %s", (booking["booking_id"],))["gateway_order_id"]
    return order["id"]


def verify(booking_id, payment_id, signature):
    """Check what the browser sent back after paying, then settle the booking."""
    row = db.row("SELECT gateway_order_id FROM payments WHERE booking_id = %s", (booking_id,))
    if not row or not signed(f"{row['gateway_order_id']}|{payment_id}".encode(), signature, current_app.config["RAZORPAY_KEY_SECRET"]):
        raise PaymentError("The payment couldn't be verified, so the booking isn't confirmed.")
    return settle(call("GET", f"/payments/{payment_id}"))


def check(booking_id):
    """Ask Razorpay about a booking whose payment was slow or whose page was closed."""
    row = db.row("SELECT gateway_order_id FROM payments WHERE booking_id = %s", (booking_id,))
    if row:
        for payment in call("GET", f"/orders/{row['gateway_order_id']}/payments")["items"]:
            if payment["status"] in ("captured", "authorized"):
                return settle(payment)
    return "waiting"


def settle(payment):
    """Record a payment that came from Razorpay itself. Safe to run twice for the same payment.

    Returns 'confirmed', 'waiting', or 'refunding' when the bay was lost before the money arrived.
    """
    row = db.row("""SELECT p.booking_id, p.amount, b.space_id FROM payments p JOIN bookings b ON b.booking_id = p.booking_id
                     WHERE p.gateway_order_id = %s""", (payment.get("order_id"),))
    if not row or payment.get("currency") != "INR" or payment.get("amount") != paise(row["amount"]):
        raise PaymentError("The payment doesn't match this booking, so the booking isn't confirmed.")
    if payment["status"] == "authorized":
        payment = call("POST", f"/payments/{payment['id']}/capture", {"amount": payment["amount"], "currency": "INR"})
    if payment["status"] == "failed":
        db.run("UPDATE payments SET status = 'failed' WHERE booking_id = %s AND status = 'created'", (row["booking_id"],))
        return "waiting"
    if payment["status"] != "captured":
        return "waiting"

    with db.transaction():
        # The same lock order as booking.book(): the space first.
        space = db.row("SELECT * FROM spaces WHERE space_id = %s FOR UPDATE", (row["space_id"],))
        paid = db.row("SELECT status FROM payments WHERE booking_id = %s FOR UPDATE", (row["booking_id"],))
        booking = db.row("SELECT * FROM bookings WHERE booking_id = %s FOR UPDATE", (row["booking_id"],))
        if paid["status"] not in ("created", "failed"):  # already handled
            return "confirmed" if booking["status"] == "confirmed" else "refunding"
        keep = booking["status"] in ("pending", "expired") and booking["ends_at"] > now() and free_bays(
            space, booking["starts_at"], booking["ends_at"], except_booking=booking["booking_id"]) >= 1
        db.run("""UPDATE payments SET status = %s, gateway_payment_id = %s, method = %s, refund_amount = %s WHERE booking_id = %s""",
               ("paid" if keep else "refund_pending", payment["id"], payment.get("method"), 0 if keep else row["amount"], row["booking_id"]))
        if keep:
            db.run("UPDATE bookings SET status = 'confirmed', pay_method = 'online' WHERE booking_id = %s", (row["booking_id"],))
    if keep:
        tell_both(row["booking_id"])
        return "confirmed"
    send_refund(row["booking_id"])
    return "refunding"


def send_refund(booking_id):
    """Send a refund that has been recorded as due. If Razorpay is down it stays pending, and an admin can retry."""
    row = db.row("SELECT * FROM payments WHERE booking_id = %s AND status = 'refund_pending'", (booking_id,))
    if not row:
        return False
    try:
        # Razorpay refuses to refund more than was paid, so a repeat can't send the full amount twice.
        done = call("GET", f"/payments/{row['gateway_payment_id']}")
        if (done.get("amount_refunded") or 0) < paise(row["refund_amount"]):
            call("POST", f"/payments/{row['gateway_payment_id']}/refund", {"amount": paise(row["refund_amount"])})
    except PaymentError:
        return False
    db.run("UPDATE payments SET status = 'refunded' WHERE booking_id = %s", (booking_id,))
    notify(details(booking_id)["user_id"], "Refund sent", f"₹{row['refund_amount']} is on its way back to you.", f"/bookings/{booking_id}")
    return True
