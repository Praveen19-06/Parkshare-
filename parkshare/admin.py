"""For site staff. Give an account access with: python setup_db.py --admin someone@example.com"""
import re
from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from . import db, payments
from .auth import admin_required
from .notify import notify
from .timeutil import now

bp = Blueprint("admin", __name__, url_prefix="/admin")
TABS = {
    "disputes": """SELECT r.*, u.name, u.email FROM support_requests r JOIN users u ON u.user_id = r.user_id
                    WHERE CONCAT_WS(' ', u.name, u.email, r.message) LIKE %s ORDER BY r.is_open DESC, r.request_id DESC LIMIT 100""",
    "listings": """SELECT s.*, u.name, u.email FROM spaces s JOIN users u ON u.user_id = s.owner_id
                    WHERE CONCAT_WS(' ', s.title, s.area, u.name, u.email) LIKE %s ORDER BY s.space_id DESC LIMIT 100""",
    "bookings": """SELECT b.*, s.title, u.name, p.status AS payment_status, p.refund_amount FROM bookings b
                     JOIN spaces s ON s.space_id = b.space_id JOIN users u ON u.user_id = b.user_id
                     LEFT JOIN payments p ON p.booking_id = b.booking_id
                    WHERE CONCAT_WS(' ', s.title, u.name, b.vehicle_number, b.booking_id) LIKE %s
                    ORDER BY (p.status = 'refund_pending') DESC, b.booking_id DESC LIMIT 100""",
    "users": """SELECT u.user_id, u.name, u.email, u.role, u.created_at,
                       (SELECT COUNT(*) FROM spaces s WHERE s.owner_id = u.user_id) AS listings,
                       (SELECT COUNT(*) FROM bookings b WHERE b.user_id = u.user_id) AS bookings
                  FROM users u WHERE CONCAT_WS(' ', u.name, u.email) LIKE %s ORDER BY u.user_id DESC LIMIT 100""",
    "coupons": "SELECT * FROM coupons WHERE code LIKE %s ORDER BY expires_on DESC LIMIT 100",
}


@bp.get("")
@admin_required
def home():
    tab = request.args.get("tab") if request.args.get("tab") in TABS else "disputes"
    query = request.args.get("q", "").strip()[:80]
    counts = db.row("""SELECT (SELECT COUNT(*) FROM support_requests WHERE is_open) AS disputes, (SELECT COUNT(*) FROM spaces) AS listings,
                              (SELECT COUNT(*) FROM bookings) AS bookings, (SELECT COUNT(*) FROM users) AS users,
                              (SELECT COUNT(*) FROM coupons) AS coupons""")
    return render_template("admin.html", tab=tab, q=query, counts=counts, found=db.rows(TABS[tab], (f"%{query}%",)), today=now().date())


@bp.post("/listings/<int:space_id>/block")
@admin_required
def block(space_id):
    space = db.row("SELECT owner_id, title, is_blocked FROM spaces WHERE space_id = %s", (space_id,)) or abort(404, "No such listing.")
    db.run("UPDATE spaces SET is_blocked = NOT is_blocked WHERE space_id = %s", (space_id,))
    state = "is visible again" if space["is_blocked"] else "was hidden by our team. Contact us under Help"
    notify(space["owner_id"], "About your listing", f"{space['title']} {state}.", "/my-spaces")
    flash(f"{space['title']} is {'visible' if space['is_blocked'] else 'hidden'}.", "ok")
    return redirect(url_for("admin.home", tab="listings"))


@bp.post("/disputes/<int:request_id>/reply")
@admin_required
def reply(request_id):
    found = db.row("SELECT user_id FROM support_requests WHERE request_id = %s", (request_id,)) or abort(404, "No such request.")
    text = request.form.get("reply", "").strip()[:1500]
    if len(text) < 2:
        flash("Write a reply first.", "error")
    else:
        db.run("UPDATE support_requests SET reply = %s, is_open = FALSE WHERE request_id = %s", (text, request_id))
        notify(found["user_id"], "Reply from ParkShare+", text, "/help")
        flash("Reply sent.", "ok")
    return redirect(url_for("admin.home", tab="disputes"))


@bp.post("/bookings/<int:booking_id>/refund")
@admin_required
def retry_refund(booking_id):
    flash(*(("Refund sent.", "ok") if payments.send_refund(booking_id) else ("The refund still couldn't be sent.", "error")))
    return redirect(url_for("admin.home", tab="bookings"))


@bp.post("/coupons")
@admin_required
def add_coupon():
    form, code = request.form, request.form.get("code", "").strip().upper()
    try:
        percent, most, expires = int(form.get("percent_off", "")), float(form.get("max_off", "")), date.fromisoformat(form.get("expires_on", ""))
        if not re.fullmatch(r"[A-Z0-9]{3,20}", code) or not 1 <= percent <= 100 or not 1 <= most <= 5000 or expires < now().date():
            raise ValueError
        db.run("INSERT INTO coupons (code, percent_off, max_off, expires_on) VALUES (%s, %s, %s, %s)", (code, percent, most, expires))
        flash(f"Coupon {code} added.", "ok")
    except ValueError:
        flash("Use a code of 3 to 20 letters and numbers, 1 to 100 percent, a limit up to ₹5,000 and a future date.", "error")
    except db.DuplicateKey:
        flash("That code already exists.", "error")
    return redirect(url_for("admin.home", tab="coupons"))


@bp.post("/coupons/<code>/toggle")
@admin_required
def toggle_coupon(code):
    db.run("UPDATE coupons SET is_active = NOT is_active WHERE code = %s", (code,))
    return redirect(url_for("admin.home", tab="coupons"))
