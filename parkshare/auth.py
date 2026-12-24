"""Accounts: sign up, log in, stay logged in, and reset a password."""
import hashlib
import re
import secrets
from datetime import timedelta
from functools import wraps

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from . import db
from .limits import limit
from .notify import email_is_set_up, notify, send_email
from .timeutil import now

bp = Blueprint("auth", __name__)
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
NO_USER_HASH = generate_password_hash("no such user")
RESET_MINUTES = 30


def current_user():
    """The signed-in user. A password change raises session_version, which ends older sessions."""
    if "user" not in g:
        user_id = session.get("user_id")
        user = user_id and db.row("""SELECT user_id, name, email, phone, role, session_version, created_at
                                       FROM users WHERE user_id = %s""", (user_id,))
        g.user = user if user and user["session_version"] == session.get("version") else None
    return g.user


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user():
            if request.path.startswith("/api/"):
                abort(401, "Log in first.")
            back = request.full_path.rstrip("?") if request.method == "GET" else "/"
            return redirect(url_for("auth.login", next=back))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "admin":
            abort(404, "That page doesn't exist.")
        return view(*args, **kwargs)
    return wrapped


def safe_next(target):
    """Only follow links inside this site, so a login link can't send people elsewhere."""
    ok = target and target.startswith("/") and not target.startswith("//") and "\\" not in target
    return target if ok else url_for("routes.account")


def sign_in(user_id, welcome):
    version = db.row("SELECT session_version FROM users WHERE user_id = %s", (user_id,))["session_version"]
    session.clear()
    session.permanent = True  # Stay signed in for 30 days, in a cookie that scripts can't read
    session.update(user_id=user_id, version=version, welcome=welcome)


def password_problem(password, again=None):
    if len(password) < 8:
        return "Use at least 8 characters for the password."
    if len(password) > 200:
        return "Use a password of up to 200 characters."
    if again is not None and password != again:
        return "The two passwords don't match."
    return None


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET" and current_user():
        return redirect(safe_next(request.args.get("next")))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()[:190]
        limit("login", 10, 300)
        limit("login-email", 10, 300, email)
        user = db.row("SELECT user_id, password_hash FROM users WHERE email = %s", (email,))
        # Check a hash either way, so timing doesn't reveal which emails have accounts.
        matches = check_password_hash(user["password_hash"] if user else NO_USER_HASH, request.form.get("password", "")[:200])
        if user and matches:
            sign_in(user["user_id"], "back")
            return redirect(safe_next(request.form.get("next")))
        flash("That email and password don't match. Check both and try again.", "error")
    return render_template("login.html", next=request.values.get("next", "")), 200


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "GET" and current_user():
        return redirect(safe_next(request.args.get("next")))
    if request.method == "POST":
        limit("signup", 10, 3600)
        name = request.form.get("name", "").strip()[:80]
        email = request.form.get("email", "").strip().lower()[:190]
        password = request.form.get("password", "")
        problem = ("Enter your name." if not name else
                   "Enter an email address like name@example.com." if not EMAIL.match(email) else password_problem(password))
        if problem:
            flash(problem, "error")
        else:
            try:
                user_id, _ = db.run("INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
                                    (name, email, generate_password_hash(password)))
            except db.DuplicateKey:
                flash("That email already has an account. Log in instead.", "error")
            else:
                notify(user_id, "Welcome to ParkShare+", "Book a space near you, or list one you aren't using.", "/find")
                sign_in(user_id, "new")
                return redirect(safe_next(request.form.get("next")))
    return render_template("signup.html", next=request.values.get("next", ""))


@bp.post("/logout")
def logout():
    session.clear()
    flash("You're logged out.", "ok")
    return redirect(url_for("routes.home"))


@bp.route("/forgot-password", methods=["GET", "POST"])
def forgot():
    """The answer is the same whether or not the email has an account."""
    if request.method == "POST":
        limit("forgot", 5, 900)
        email = request.form.get("email", "").strip().lower()[:190]
        user = db.row("SELECT user_id, name FROM users WHERE email = %s", (email,))
        if user:
            token = secrets.token_urlsafe(32)
            db.run("DELETE FROM password_resets WHERE user_id = %s OR expires_at < %s", (user["user_id"], now()))
            db.run("INSERT INTO password_resets (token_hash, user_id, expires_at) VALUES (%s, %s, %s)",
                   (digest(token), user["user_id"], now() + timedelta(minutes=RESET_MINUTES)))
            link = current_app.config["SITE_URL"] + url_for("auth.reset", token=token)
            send_email(email, "Reset your ParkShare+ password",
                       f"Hello {user['name']},\n\nOpen this link within {RESET_MINUTES} minutes to choose a new password:\n\n{link}\n\n"
                       "If you didn't ask for this, ignore this email.\n")
        return render_template("forgot.html", sent=True, real_email=email_is_set_up())
    return render_template("forgot.html", sent=False)


def digest(token):
    """Only a hash is stored, so a leaked table can't be used to reset passwords."""
    return hashlib.sha256(token.encode()).hexdigest()


@bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset(token):
    found = db.row("SELECT user_id FROM password_resets WHERE token_hash = %s AND expires_at > %s", (digest(token), now()))
    if not found:
        flash("That link has expired or was already used. Ask for a new one.", "error")
        return redirect(url_for("auth.forgot"))
    if request.method == "POST":
        problem = password_problem(request.form.get("password", ""), request.form.get("again", ""))
        if not problem:
            set_password(found["user_id"], request.form["password"])
            db.run("DELETE FROM password_resets WHERE user_id = %s", (found["user_id"],))
            session.clear()
            flash("Your password is changed. Log in with the new one.", "ok")
            return redirect(url_for("auth.login"))
        flash(problem, "error")
    return render_template("reset.html")


def set_password(user_id, password):
    db.run("UPDATE users SET password_hash = %s, session_version = session_version + 1 WHERE user_id = %s",
           (generate_password_hash(password), user_id))
