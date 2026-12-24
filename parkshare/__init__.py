import hmac
import os
import secrets
from datetime import timedelta
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv
from flask import Flask, abort, jsonify, render_template, request, session

from .timeutil import clock, day_label, minute_label

ROOT = Path(__file__).resolve().parent.parent
PHOTO_UPLOAD_BYTES = 8 * 1024 * 1024


def create_app(overrides=None):
    load_dotenv()
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("HTTPS") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(days=30),
        MAX_CONTENT_LENGTH=64 * 1024,
        SITE_URL=(os.getenv("SITE_URL") or "http://localhost:5000").rstrip("/"),
        DB_HOST=os.getenv("DB_HOST", "localhost"),
        DB_PORT=int(os.getenv("DB_PORT") or 3306),
        DB_USER=os.getenv("DB_USER", "root"),
        DB_PASSWORD=os.getenv("DB_PASSWORD", ""),
        DB_NAME=os.getenv("DB_NAME", "parkshare"),
        LLM_API_KEY=os.getenv("LLM_API_KEY", ""),
        LLM_BASE_URL=os.getenv("LLM_BASE_URL") or "https://api.groq.com/openai/v1",
        LLM_MODEL=os.getenv("LLM_MODEL") or "openai/gpt-oss-120b",
        RAZORPAY_KEY_ID=os.getenv("RAZORPAY_KEY_ID", ""),
        RAZORPAY_KEY_SECRET=os.getenv("RAZORPAY_KEY_SECRET", ""),
        RAZORPAY_WEBHOOK_SECRET=os.getenv("RAZORPAY_WEBHOOK_SECRET", ""),
        RAZORPAY_LIVE=os.getenv("RAZORPAY_LIVE") == "1",
        PLATFORM_FEE_PERCENT=float(os.getenv("PLATFORM_FEE_PERCENT") or 5),
        GST_PERCENT=float(os.getenv("GST_PERCENT") or 0),
        SMTP_HOST=os.getenv("SMTP_HOST", ""),
        SMTP_PORT=int(os.getenv("SMTP_PORT") or 587),
        SMTP_USER=os.getenv("SMTP_USER", ""),
        SMTP_PASSWORD=os.getenv("SMTP_PASSWORD", ""),
        MAIL_FROM=os.getenv("MAIL_FROM") or "ParkShare+ <no-reply@localhost>",
        GEOCODER_URL=os.getenv("GEOCODER_URL") or "https://nominatim.openstreetmap.org/search",
        UPLOAD_DIR=str(ROOT / "uploads"),
        OUTBOX_DIR=str(ROOT / "outbox"),
    )
    app.config.update(overrides or {})

    from . import account, admin, auth, db, owner, routes, trips

    db.init_app(app)
    for part in (auth, routes, trips, owner, account, admin):
        app.register_blueprint(part.bp)

    app.jinja_env.filters.update(clock=clock, day=day_label, minute=minute_label, rupees=rupees)

    @app.before_request
    def check_csrf():
        """Every request that changes something must carry this session's token."""
        if request.endpoint == "static":
            return
        session.setdefault("csrf_token", secrets.token_urlsafe(32))
        if request.endpoint == "owner.add_photo":
            request.max_content_length = PHOTO_UPLOAD_BYTES
        # Razorpay's own calls can't have a token. They are checked by signature instead.
        if request.method in ("GET", "HEAD", "OPTIONS") or request.endpoint == "trips.webhook":
            return
        sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
        if not hmac.compare_digest(sent.encode(), session["csrf_token"].encode()):
            abort(400, "This page expired. Reload it and try again.")

    @app.context_processor
    def template_globals():
        user = auth.current_user()
        unread = user and db.row("SELECT COUNT(*) AS n FROM notifications WHERE user_id = %s AND NOT is_read", (user["user_id"],))["n"]
        return {"csrf_token": session.get("csrf_token", ""), "current_user": user, "unread": unread or 0}

    def show_error(error):
        if request.path.startswith("/api/") or request.headers.get("X-CSRF-Token"):
            return jsonify(error=error.description), error.code
        return render_template("error.html", message=error.description, code=error.code), error.code

    for code in (400, 401, 403, 404, 405, 413, 429):
        app.register_error_handler(code, show_error)

    @app.errorhandler(mysql.connector.Error)
    @app.errorhandler(500)
    def broken(error):
        app.logger.error("Unexpected error", exc_info=getattr(error, "original_exception", None) or error)
        message = "Something went wrong on our side. Try again in a minute."
        if request.path.startswith("/api/") or request.headers.get("X-CSRF-Token"):
            return jsonify(error=message), 500
        # A page with no database lookups, because the database may be what failed.
        return app.send_static_file("error-500.html"), 500
    return app


def rupees(value):
    value = float(value or 0)
    return f"₹{value:,.0f}" if value.is_integer() else f"₹{value:,.2f}"
