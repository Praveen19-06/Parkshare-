"""Accounts, listings, photos, and who may see or change what."""
import io
import re
from datetime import timedelta
from pathlib import Path

import pytest
from conftest import log_in, token, window
from PIL import Image

from parkshare import booking, db
from parkshare.timeutil import now

LISTING = {"title": "Quiet garage", "address": "9, Test Street, Adyar", "pincode": "600020", "description": "A dry garage behind a gate.",
           "lat": "13.001", "lng": "80.256", "price_per_hour": "20", "capacity": "1", "open_minute": "480", "close_minute": "1320",
           "largest_vehicle": "car", "parking_type": "garage", "open_days": list("0123456")}


def sign_up(client, email, password="long-enough-1"):
    return client.post("/signup", data={"csrf_token": token(client), "name": "Esha", "email": email, "password": password})


def test_sign_up_welcomes_once_and_stays_signed_in(app):
    client = app.test_client()
    reply = sign_up(client, "esha@example.com")
    assert reply.status_code == 302
    cookie = reply.headers["Set-Cookie"]
    assert "Expires=" in cookie and "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert reply.location == "/account" and "Welcome, Esha" in client.get("/account").text
    assert "Welcome, Esha" not in client.get("/account").text
    assert client.get("/login").status_code == 302  # already signed in


def test_sign_up_refuses_bad_details(app):
    client = app.test_client()
    assert "8 characters" in sign_up(client, "short@example.com", "short").text
    assert "already has an account" in sign_up(client, "praveen@example.com").text
    assert "email address like" in sign_up(client, "nonsense").text


def test_log_out_ends_the_session(app):
    client = app.test_client()
    csrf = log_in(client)
    client.post("/logout", data={"csrf_token": csrf})
    assert client.get("/account").location.startswith("/login")
    assert client.get("/bookings").status_code == 302


def test_reset_link_works_once_and_ends_other_sessions(app):
    phone, laptop = app.test_client(), app.test_client()
    sign_up(phone, "farah@example.com")
    client = app.test_client()
    known = client.post("/forgot-password", data={"csrf_token": token(client), "email": "farah@example.com"}).text
    unknown = client.post("/forgot-password", data={"csrf_token": token(client), "email": "nobody@example.com"}).text
    strip = lambda page: re.sub(r'content="[^"]+"', "", page)
    assert strip(known) == strip(unknown)  # doesn't reveal who has an account
    mail = max(Path(app.config["OUTBOX_DIR"]).glob("*.txt"), key=lambda f: f.stat().st_mtime).read_text(encoding="utf-8")
    link = re.search(r"/reset-password/\S+", mail).group()
    form = {"csrf_token": token(laptop), "password": "brand-new-pass", "again": "brand-new-pass"}
    assert "don&#39;t match" in laptop.post(link, data={**form, "again": "different-pass"}).text
    assert laptop.post(link, data=form).location == "/login"
    assert laptop.get(link).location == "/forgot-password"
    assert phone.get("/bookings").status_code == 302  # signed out
    log_in(laptop, "farah@example.com", "brand-new-pass")
    assert laptop.get("/bookings").status_code == 200


def test_too_many_logins_are_slowed_down(app):
    app.config["TEST_LIMITS"] = True
    try:
        client = app.test_client()
        data = {"csrf_token": token(client), "email": "bala@example.com", "password": "wrong"}
        assert [client.post("/login", data=data).status_code for _ in range(11)][-1] == 429
    finally:
        app.config["TEST_LIMITS"] = False


# --- Listings ---

@pytest.mark.parametrize("field, value, message", [
    ("pincode", "12", "PIN code"), ("description", "Nice", "at least 20"), ("lat", "nan", "outside Chennai"), ("price_per_hour", "nan", "Price per hour"),
    ("price_per_hour", "0", "Price per hour"), ("open_days", [], "at least one day"), ("close_minute", "60", "after the opening"),
    ("closed_days", "soon", "Closed dates"), ("parking_type", "castle", "type of parking")])
def test_bad_listings_are_not_published(app, field, value, message):
    client = app.test_client()
    csrf = log_in(client)
    count = lambda: db.row("SELECT COUNT(*) AS n FROM spaces")["n"]
    with app.app_context():
        before = count()
    assert message in client.post("/my-spaces/new", data={**LISTING, "csrf_token": csrf, field: value}).text
    with app.app_context():
        assert count() == before


def new_listing(client, csrf, **changes):
    return client.post("/my-spaces/new", data={**LISTING, **changes}, headers={"X-CSRF-Token": csrf}).json["space_id"]


def test_owner_rules_are_enforced_when_booking(app):
    client = app.test_client()
    csrf = log_in(client)
    day = now().date() + timedelta(days=3)
    space_id = new_listing(client, csrf, min_minutes="120", closed_days=(day + timedelta(days=1)).isoformat(),
                           open_days=[str(d) for d in range(7) if d != (day + timedelta(days=2)).weekday()])
    at = lambda days, hour: now().replace(hour=hour, minute=0) + timedelta(days=3 + days)
    with app.app_context():
        for start, end, reason in [(at(0, 10), at(0, 11), "shortest"), (at(1, 10), at(1, 13), "closed on"),
                                   (at(2, 10), at(2, 13), "closed on"), (at(0, 6), at(0, 9), "closed for part")]:
            with pytest.raises(booking.BookingError, match=reason):
                booking.book(space_id, 2, start, end, "car", "TN09AB1234")
        booking.book(space_id, 2, at(0, 10), at(0, 12), "car", "TN09AB1234")


def picture(kind="PNG"):
    out = io.BytesIO()
    Image.new("RGB", (60, 40), "navy").save(out, kind)
    out.seek(0)
    return out


def test_photos_are_checked_redrawn_and_only_the_owner_can_change_them(app):
    owner, other = app.test_client(), app.test_client()
    csrf, other_csrf = log_in(owner), log_in(other, "bala@example.com")
    space_id = new_listing(owner, csrf)
    send = lambda c, t, file, name: c.post(f"/my-spaces/{space_id}/photos", data={"photo": (file, name)}, headers={"X-CSRF-Token": t})
    assert send(owner, csrf, io.BytesIO(b"<script>alert(1)</script>"), "x.png").status_code == 400
    assert send(other, other_csrf, picture(), "x.png").status_code == 404
    saved = send(owner, csrf, picture(), "x.png")
    assert saved.status_code == 200
    with owner.get(saved.json["url"]) as photo:
        assert photo.mimetype == "image/jpeg" and photo.data[:2] == b"\xff\xd8"
    remove = f"/my-spaces/{space_id}/photos/{saved.json['photo_id']}/remove"
    assert other.post(remove, headers={"X-CSRF-Token": other_csrf}).status_code == 404
    assert owner.post(remove, headers={"X-CSRF-Token": csrf}).status_code == 200
    assert owner.get(saved.json["url"]).status_code == 404
    assert owner.get("/photos/..%5C..%5C.env").status_code == 404


def test_paused_and_blocked_listings_leave_search(app, space):
    client = app.test_client()
    listed = lambda: space in [r["id"] for r in client.get("/api/spaces?area=Adyar").json["results"]]
    assert listed()
    for column in ("is_active = 0", "is_active = 1, is_blocked = 1"):
        with app.app_context():
            db.run(f"UPDATE spaces SET {column} WHERE space_id = %s", (space,))
        assert not listed()
    assert client.get(f"/space/{space}").status_code == 404


# --- Who may do what ---

def test_people_cannot_reach_each_others_things(app, space):
    with app.app_context():
        booking_id = booking.book(space, 1, *window(30), "car", "TN09AB1234")
        booking.confirm_on_arrival(booking_id, 1)
        pass_token = db.row("SELECT pass_token FROM bookings WHERE booking_id = %s", (booking_id,))["pass_token"]
    stranger = app.test_client()
    csrf = log_in(stranger, "charu@example.com")
    for page in (f"/bookings/{booking_id}", f"/bookings/{booking_id}/pass", f"/checkout/{booking_id}", f"/pass/{pass_token}", f"/my-spaces/{space}/edit", "/admin"):
        assert stranger.get(page).status_code == 404, page
    for action in (f"/bookings/{booking_id}/rate", f"/checkout/{booking_id}/order", f"/my-spaces/{space}/toggle", f"/admin/listings/{space}/block"):
        assert stranger.post(action, data={"csrf_token": csrf}).status_code == 404, action
    stranger.post(f"/bookings/{booking_id}/cancel", data={"csrf_token": csrf})
    with app.app_context():
        assert db.row("SELECT status FROM bookings WHERE booking_id = %s", (booking_id,))["status"] == "confirmed"

    owner = app.test_client()
    owner_csrf = log_in(owner, "bala@example.com")
    assert "This pass is valid" in owner.get(f"/pass/{pass_token}").text
    owner.post(f"/pass/{pass_token}", data={"csrf_token": owner_csrf})
    assert "Checked in" in owner.get(f"/pass/{pass_token}").text


def test_favourites_searches_and_help(app, space):
    client = app.test_client()
    csrf = log_in(client, "dev@example.com")
    save = lambda: client.post(f"/api/favourites/{space}", json={}, headers={"X-CSRF-Token": csrf}).json["saved"]
    assert save() is True
    assert f"/space/{space}" in client.get("/favourites").text
    assert save() is False
    client.get("/api/spaces?area=Guindy&max_price=40&save=1")
    assert "Guindy, Car, up to ₹40 an hour" in client.get("/account").text
    client.post("/help", data={"csrf_token": csrf, "message": "The gate was locked when I arrived."})
    with app.app_context():
        db.run("UPDATE users SET role = 'admin' WHERE email = 'charu@example.com'")
        request_id = db.row("SELECT MAX(request_id) AS id FROM support_requests")["id"]
    try:
        admin = app.test_client()
        admin_csrf = log_in(admin, "charu@example.com")
        for tab in ("disputes", "listings", "bookings", "users", "coupons"):
            assert admin.get(f"/admin?tab={tab}").status_code == 200
        admin.post(f"/admin/disputes/{request_id}/reply", data={"csrf_token": admin_csrf, "reply": "Sorry, we have told the owner."})
        assert "we have told the owner" in client.get("/help").text
    finally:
        with app.app_context():
            db.run("UPDATE users SET role = 'user' WHERE email = 'charu@example.com'")


def test_home_page_is_public_and_counts_real_spaces(app):
    page = app.test_client().get("/")
    assert page.status_code == 200 and "Log in" in page.text and "How it works" in page.text
    with app.app_context():
        adyar = db.row("SELECT COUNT(*) AS n FROM spaces WHERE area = 'Adyar' AND is_active AND NOT is_blocked")["n"]
    assert f"{adyar} space" in page.text.split("<strong>Adyar</strong>")[1][:80]
