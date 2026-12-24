"""Search, bookings and the search model. Run everything with: pytest"""
import json
import threading
from datetime import datetime, timedelta

import pytest
from conftest import log_in, token, window

from parkshare import booking, db, spaces
from parkshare.ask import ModelError, ask, ask_model

THURSDAY = datetime(2026, 1, 15, 10, 10)


def test_two_drivers_cannot_take_the_last_bay(app, space):
    start, end = window()
    results, gate = [], threading.Barrier(12)

    def attempt():
        with app.app_context():
            db.connection()
            gate.wait()
            try:
                booking.book(space, 1, start, end, "car", "TN09AB1234")
                results.append("booked")
            except booking.BookingError:
                results.append("full")

    threads = [threading.Thread(target=attempt) for _ in range(12)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(results) == ["booked"] + ["full"] * 11


def test_back_to_back_bookings_share_a_bay(app, space):
    start, end = window()
    with app.app_context():
        booking.book(space, 1, start, end, "car", "TN09AB1234")
        booking.book(space, 3, end, end + timedelta(hours=1), "car", "TN09AB1235")


def test_peak_overlap_counts_one_moment_not_the_whole_window():
    at = lambda h: datetime(2026, 1, 1, h)
    assert spaces.peak_overlap([(at(9), at(10)), (at(10), at(11))], at(9), at(11)) == 1
    assert spaces.peak_overlap([(at(9), at(11)), (at(10), at(12))], at(9), at(12)) == 2


def test_owner_cannot_book_own_space(app, space):
    with app.app_context(), pytest.raises(booking.BookingError):
        booking.book(space, 2, *window(), "car", "TN09AB1234")


def test_booked_space_leaves_the_results(app, space):
    client = app.test_client()
    start, end = window()
    url = f"/api/spaces?area=Adyar&start={start.isoformat()}&end={end.isoformat()}"
    listed = lambda: space in [r["id"] for r in client.get(url).json["results"]]
    assert listed()
    csrf = log_in(client)
    reply = client.post(f"/space/{space}/book", data={"csrf_token": csrf, "start": start.isoformat(), "end": end.isoformat(),
                                                      "vehicle": "car", "plate": "TN 09 AB 1234"})
    assert reply.status_code == 302
    assert not listed()


def test_every_page_loads(app):
    client = app.test_client()
    log_in(client)
    for page in ("/", "/account", "/find", "/space/1", "/space/1/book", "/bookings", "/bookings?show=completed", "/bookings?show=cancelled", "/my-spaces",
                 "/my-spaces/new", "/rentals", "/rentals?show=completed", "/earnings", "/favourites", "/notifications", "/profile", "/help"):
        assert client.get(page).status_code == 200, page


def test_listing_a_space_and_only_editing_your_own(app):
    client = app.test_client()
    csrf = log_in(client)
    form = {"csrf_token": csrf, "title": "My driveway", "address": "4, Test Street, Adyar", "lat": "13.001", "lng": "80.256",
            "price_per_hour": "20", "capacity": "1", "open_minute": "480", "close_minute": "1320", "largest_vehicle": "car", "covered": "on",
            "pincode": "600020", "description": "A quiet driveway behind a gate.", "parking_type": "driveway", "open_days": ["0", "1", "2", "3", "4", "5", "6"]}
    assert client.post("/my-spaces/new", data=form).status_code == 302
    assert "My driveway" in client.get("/my-spaces").text
    assert client.get("/my-spaces/1/edit").status_code == 404
    assert "outside Chennai" in client.post("/my-spaces/new", data={**form, "lat": "28.6", "lng": "77.2"}).text


def test_login_needs_the_password_and_forms_need_a_token(app):
    client = app.test_client()
    data = {"csrf_token": token(client), "email": "praveen@example.com", "password": "wrong"}
    assert "match" in client.post("/login", data=data).text
    assert client.post("/login", data={"email": "praveen@example.com", "password": "parkshare-demo"}).status_code == 400


def test_login_does_not_redirect_to_other_sites(app):
    client = app.test_client()
    reply = client.post("/login", data={"csrf_token": token(client), "email": "praveen@example.com",
                                        "password": "parkshare-demo", "next": "//evil.example"})
    assert reply.location == "/account"


# --- Search with the model: a fake model stands in, so no key is needed ---

def fake_model(*arguments):
    replies, seen = list(arguments), []

    def call(messages, _config):
        seen.append([m["role"] for m in messages])
        return {"tool_calls": [{"id": "1", "function": {"name": "search_parking", "arguments": json.dumps(replies.pop(0))}}]}
    call.seen = seen
    return call


def test_model_reply_becomes_filters():
    filters, unsupported = ask_model("x", {}, THURSDAY, fake_model({"area": "Adyar", "max_price": 40, "unsupported": "near a lift"}))
    assert (filters["area"], filters["max_price"], unsupported) == ("Adyar", 40, "near a lift")


def test_model_gets_one_chance_to_fix_a_bad_reply():
    call = fake_model({"area": "Bengaluru"}, {"area": "Guindy"})
    assert ask_model("x", {}, THURSDAY, call)[0]["area"] == "Guindy"
    assert call.seen[1][-1] == "tool"
    with pytest.raises(ModelError):
        ask_model("x", {}, THURSDAY, fake_model({"vehicle": "boat"}, {"vehicle": "boat"}))


def test_rules_answer_when_the_model_is_down():
    config = {"LLM_API_KEY": "x", "LLM_BASE_URL": "http://127.0.0.1:9", "LLM_MODEL": "x"}
    filters, _, source = ask("covered parking in Adyar", config, THURSDAY)
    assert (filters["area"], filters["features"], source) == ("Adyar", ["covered"], "rules")
