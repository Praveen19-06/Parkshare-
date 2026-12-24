"""Favourites, notifications, profile and help."""
from flask import Blueprint, abort, flash, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from . import booking, db
from .auth import login_required, password_problem, set_password, sign_in
from .limits import limit
from .routes import favourite_spaces
from .timeutil import now

bp = Blueprint("account", __name__)


@bp.get("/favourites")
@login_required
def favourites():
    return render_template("favourites.html", found=favourite_spaces(g.user["user_id"]))


@bp.post("/api/favourites/<int:space_id>")
@login_required
def toggle_favourite(space_id):
    me = g.user["user_id"]
    _, removed = db.run("DELETE FROM favourites WHERE user_id = %s AND space_id = %s", (me, space_id))
    if not removed:
        if not db.row("SELECT 1 FROM spaces WHERE space_id = %s AND NOT is_blocked", (space_id,)):
            abort(404, "That space doesn't exist.")
        db.run("INSERT IGNORE INTO favourites (user_id, space_id) VALUES (%s, %s)", (me, space_id))
    return jsonify(saved=not removed)


@bp.get("/notifications")
@login_required
def notifications():
    found = db.rows("SELECT * FROM notifications WHERE user_id = %s ORDER BY notification_id DESC LIMIT 50", (g.user["user_id"],))
    db.run("UPDATE notifications SET is_read = TRUE WHERE user_id = %s", (g.user["user_id"],))
    return render_template("notifications.html", found=found)


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        name, phone = request.form.get("name", "").strip()[:80], request.form.get("phone", "").strip()
        if not name:
            flash("Enter your name.", "error")
        elif phone and not (phone.lstrip("+").replace(" ", "").isdigit() and 10 <= len(phone) <= 16):
            flash("Enter a phone number like 98765 43210, or leave it empty.", "error")
        else:
            db.run("UPDATE users SET name = %s, phone = %s WHERE user_id = %s", (name, phone or None, g.user["user_id"]))
            flash("Changes saved.", "ok")
            return redirect(url_for("account.profile"))
    return render_template("profile.html")


@bp.post("/profile/password")
@login_required
def change_password():
    limit("password", 10, 600)
    me = g.user["user_id"]
    stored = db.row("SELECT password_hash FROM users WHERE user_id = %s", (me,))["password_hash"]
    problem = password_problem(request.form.get("password", ""), request.form.get("again", ""))
    if not check_password_hash(stored, request.form.get("current", "")[:200]):
        flash("Your current password isn't right.", "error")
    elif problem:
        flash(problem, "error")
    else:
        set_password(me, request.form["password"])
        sign_in(me, None)
        flash("Password changed. Other devices are now logged out.", "ok")
    return redirect(url_for("account.profile"))


@bp.route("/help", methods=["GET", "POST"])
@login_required
def support():
    me = g.user["user_id"]
    if request.method == "POST":
        limit("support", 10, 3600)
        message, booking_id = request.form.get("message", "").strip()[:1500], request.form.get("booking_id", "")
        mine = booking_id.isdigit() and booking.details(int(booking_id))
        if len(message) < 10:
            flash("Tell us a little more, in at least 10 characters.", "error")
        elif booking_id and not (mine and me in (mine["user_id"], mine["owner_id"])):
            flash("Choose one of your own bookings.", "error")
        else:
            db.run("INSERT INTO support_requests (user_id, booking_id, message, created_at) VALUES (%s, %s, %s, %s)",
                   (me, int(booking_id) if booking_id else None, message, now()))
            flash("Sent. The reply will appear here and in your notifications.", "ok")
            return redirect(url_for("account.support"))
    return render_template(
        "help.html", policy=booking,
        asked=db.rows("SELECT * FROM support_requests WHERE user_id = %s ORDER BY request_id DESC LIMIT 20", (me,)),
        recent=db.rows("""SELECT b.booking_id, b.starts_at, s.title FROM bookings b JOIN spaces s ON s.space_id = b.space_id
                           WHERE %s IN (b.user_id, s.owner_id) AND b.status IN ('confirmed', 'cancelled')
                           ORDER BY b.booking_id DESC LIMIT 20""", (me,)))
