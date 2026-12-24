"""Prices, payments, refunds and earnings. FakeRazorpay stands in for the real service."""
import hashlib
import hmac
import json
import uuid
from datetime import timedelta

import pytest
from conftest import FAKE_KEYS, log_in, window

from parkshare import booking, db, payments, spaces
from parkshare.timeutil import now

SPACE = {"price_per_hour": 30}


class FakeRazorpay:
    def __init__(self):
        self.name = uuid.uuid4().hex[:12]
        self.orders, self.payments, self.refunds, self.down = {}, {}, [], False

    def __call__(self, method, path, body=None):
        if self.down:
            raise payments.PaymentError("down")
        parts = path.strip("/").split("/")
        if path == "/orders":
            order_id = f"order_{self.name}_{len(self.orders)}"
            self.orders[order_id] = body
            return {"id": order_id}
        if parts[0] == "orders":
            return {"items": [p for p in self.payments.values() if p["order_id"] == parts[1]]}
        payment = self.payments[parts[1]]
        if parts[-1] == "capture":
            payment["status"] = "captured"
        if parts[-1] == "refund":
            self.refunds.append(body["amount"])
            payment["amount_refunded"] = payment.get("amount_refunded", 0) + body["amount"]
        return payment

    def pay(self, order_id, /, status="captured", **changes):
        payment_id = f"pay_{self.name}_{len(self.payments)}"
        self.payments[payment_id] = {"id": payment_id, "order_id": order_id, "amount": self.orders[order_id]["amount"], "currency": "INR",
                                     "status": status, "method": "upi", **changes}
        return payment_id


def sign(text, secret):
    return hmac.new(secret.encode(), text.encode(), hashlib.sha256).hexdigest()


@pytest.fixture
def gateway(monkeypatch):
    fake = FakeRazorpay()
    monkeypatch.setattr(payments, "call", fake)
    return fake


@pytest.fixture
def driver(app):
    client = app.test_client()
    client.csrf = log_in(client)
    client.send = lambda url, body=None: client.post(url, json=body or {}, headers={"X-CSRF-Token": client.csrf})
    return client


def hold(app, space, hours=24, user=1, coupon=None):
    with app.app_context():
        return booking.book(space, user, *window(hours), "car", "TN09AB1234", coupon)


def state(app, booking_id):
    with app.app_context():
        return booking.details(booking_id)


def pay(driver, gateway, booking_id):
    order = driver.send(f"/checkout/{booking_id}/order").json
    payment_id = gateway.pay(order["order_id"])
    return driver.send(f"/checkout/{booking_id}/verify", {"razorpay_payment_id": payment_id,
                       "razorpay_signature": sign(f"{order['order_id']}|{payment_id}", FAKE_KEYS["RAZORPAY_KEY_SECRET"])})


# --- Prices ---

def test_prices_use_the_cheapest_rate_that_fits():
    evening = now().replace(hour=21, minute=0)
    hours = lambda n, **rates: spaces.price({**SPACE, **rates}, evening, evening + timedelta(hours=n))
    assert hours(2) == 60 and hours(1.2) == 45  # half hours, rounded up
    assert hours(10, price_per_day=200) == 200
    assert hours(26, price_per_day=200) == 260
    assert hours(10, price_overnight=120) == 120
    assert hours(20, price_overnight=120) == 600  # leaves after 9 am
    assert hours(2, extra_fee=10) == 70


def test_the_page_cannot_set_its_own_price(app, driver, space):
    start, end = window(26)
    reply = driver.post(f"/space/{space}/book", data={"csrf_token": driver.csrf, "start": start.isoformat(), "end": end.isoformat(), "vehicle": "car",
                                                     "plate": "TN09AB1234", "total_price": "1", "total": "1"})
    b = state(app, int(reply.location.split("/")[-1]))
    assert (float(b["parking_charge"]), float(b["platform_fee"]), float(b["total_price"])) == (60, 3, 63)


def test_pressing_book_twice_makes_one_booking(driver, space):
    start, end = window(28)
    data = {"csrf_token": driver.csrf, "start": start.isoformat(), "end": end.isoformat(), "vehicle": "car", "plate": "TN 09 AB 1234"}
    assert driver.post(f"/space/{space}/book", data=data).location == driver.post(f"/space/{space}/book", data=data).location


# --- Paying ---

def test_a_verified_payment_confirms_the_booking_and_makes_a_pass(app, driver, gateway, space):
    booking_id = hold(app, space)
    assert state(app, booking_id)["status"] == "pending"
    assert pay(driver, gateway, booking_id).json["result"] == "confirmed"
    b = state(app, booking_id)
    assert (b["status"], b["payment_status"], b["pay_method"]) == ("confirmed", "paid", "online")
    assert "<svg" in driver.get(f"/bookings/{booking_id}?new=1").text
    download = driver.get(f"/bookings/{booking_id}/pass")
    assert "attachment" in download.headers["Content-Disposition"] and "TN09AB1234" in download.text


def test_forged_and_mismatched_payments_do_not_count(app, driver, gateway, space):
    booking_id = hold(app, space)
    order_id = driver.send(f"/checkout/{booking_id}/order").json["order_id"]
    verify = lambda pid, signature: driver.send(f"/checkout/{booking_id}/verify", {"razorpay_payment_id": pid, "razorpay_signature": signature}).status_code
    good = lambda pid: sign(f"{order_id}|{pid}", FAKE_KEYS["RAZORPAY_KEY_SECRET"])
    assert verify(gateway.pay(order_id), "0" * 64) == 400
    cheap = gateway.pay(order_id, amount=100)
    assert verify(cheap, good(cheap)) == 400
    elsewhere = gateway.pay(order_id, order_id="order_other")
    assert verify(elsewhere, good(elsewhere)) == 400
    assert state(app, booking_id)["status"] == "pending"


def test_a_failed_payment_can_be_tried_again(app, driver, gateway, space):
    booking_id = hold(app, space)
    order_id = driver.send(f"/checkout/{booking_id}/order").json["order_id"]
    failed = gateway.pay(order_id, status="failed")
    with app.app_context():
        assert payments.settle(gateway.payments[failed]) == "waiting"
    assert (state(app, booking_id)["status"], state(app, booking_id)["payment_status"]) == ("pending", "failed")
    assert driver.send(f"/checkout/{booking_id}/order").json["order_id"] == order_id  # never a second order
    assert pay(driver, gateway, booking_id).json["result"] == "confirmed"


def test_the_same_payment_twice_counts_once(app, driver, gateway, space):
    booking_id = hold(app, space)
    pay(driver, gateway, booking_id)
    payment = list(gateway.payments.values())[-1]
    with app.app_context():
        told = lambda: db.row("SELECT COUNT(*) AS n FROM notifications WHERE link = %s", (f"/bookings/{booking_id}",))["n"]
        before = told()
        assert payments.settle(payment) == "confirmed"
        assert told() == before
    assert gateway.refunds == []


def test_webhook_needs_razorpays_signature(app, driver, gateway, space):
    booking_id = hold(app, space)
    order_id = driver.send(f"/checkout/{booking_id}/order").json["order_id"]
    payment = gateway.payments[gateway.pay(order_id, status="authorized")]
    body = json.dumps({"event": "payment.authorized", "payload": {"payment": {"entity": payment}}})
    outside = app.test_client()
    send = lambda signature: outside.post("/webhooks/razorpay", data=body, headers={"X-Razorpay-Signature": signature}).status_code
    assert send("wrong") == 400 and state(app, booking_id)["status"] == "pending"
    assert send(sign(body, FAKE_KEYS["RAZORPAY_WEBHOOK_SECRET"])) == 204
    assert state(app, booking_id)["status"] == "confirmed"


def expire(app, booking_id):
    with app.app_context():
        db.run("UPDATE bookings SET hold_expires_at = %s WHERE booking_id = %s", (now() - timedelta(minutes=1), booking_id))


def test_a_hold_that_runs_out_frees_the_bay(app, driver, space):
    first = hold(app, space)
    with pytest.raises(booking.BookingError):
        hold(app, space, user=3)
    expire(app, first)
    hold(app, space, user=3)
    assert "ran out" in driver.get(f"/checkout/{first}").text
    assert driver.send(f"/checkout/{first}/order").status_code == 409


def test_late_money_confirms_if_free_and_is_refunded_if_not(app, driver, gateway, space):
    late = hold(app, space)
    order_id = driver.send(f"/checkout/{late}/order").json["order_id"]
    expire(app, late)
    gateway.pay(order_id)
    assert driver.send(f"/checkout/{late}/check").json["result"] == "confirmed"

    lost = hold(app, space, hours=48)
    order_id = driver.send(f"/checkout/{lost}/order").json["order_id"]
    expire(app, lost)
    hold(app, space, hours=48, user=3)
    gateway.pay(order_id)
    assert driver.send(f"/checkout/{lost}/check").json["result"] == "refunding"
    assert gateway.refunds == [6300] and state(app, lost)["payment_status"] == "refunded"


def test_without_keys_or_with_live_keys_online_payment_is_off(app, driver, space):
    booking_id = hold(app, space)
    for changes in ({"RAZORPAY_KEY_ID": ""}, {"RAZORPAY_KEY_ID": "rzp_live_x"}):
        app.config.update(changes)
        try:
            page = driver.get(f"/checkout/{booking_id}").text
            assert "isn't switched on" in page and 'id="pay"' not in page
            assert driver.send(f"/checkout/{booking_id}/order").status_code == 400
        finally:
            app.config.update(FAKE_KEYS)
    driver.post(f"/checkout/{booking_id}/arrival", data={"csrf_token": driver.csrf})
    b = state(app, booking_id)
    assert (b["status"], b["pay_method"], float(b["total_price"]), float(b["platform_fee"])) == ("confirmed", "arrival", 60, 0)
    assert "Pay on arrival" in driver.get(f"/bookings/{booking_id}").text


# --- Cancelling, coupons and earnings ---

@pytest.mark.parametrize("hours, by, refund", [(24, 1, 6300), (1, 1, 3150), (1, 2, 6300)])
def test_refund_depends_on_time_and_who_cancels(app, driver, gateway, space, hours, by, refund):
    if window(hours)[0] <= now():
        hours += 1
    booking_id = hold(app, space, hours=hours)
    pay(driver, gateway, booking_id)
    canceller = driver
    if by == 2:
        canceller = app.test_client()
        canceller.csrf = log_in(canceller, "bala@example.com")
    canceller.post(f"/bookings/{booking_id}/cancel", data={"csrf_token": canceller.csrf})
    assert gateway.refunds == [refund]
    assert (state(app, booking_id)["status"], state(app, booking_id)["payment_status"]) == ("cancelled", "refunded")


def test_a_refund_waits_if_the_gateway_is_down(app, driver, gateway, space):
    booking_id = hold(app, space)
    pay(driver, gateway, booking_id)
    gateway.down = True
    driver.post(f"/bookings/{booking_id}/cancel", data={"csrf_token": driver.csrf})
    assert state(app, booking_id)["payment_status"] == "refund_pending"
    gateway.down = False
    with app.app_context():
        assert payments.send_refund(booking_id) and not payments.send_refund(booking_id)
    assert gateway.refunds == [6300]


def test_coupons_work_once_and_not_on_arrival(app, driver, space):
    with app.app_context():
        db.run("REPLACE INTO coupons VALUES ('HALF', 50, 20, %s, TRUE), ('OLD', 50, 20, %s, TRUE)",
               (now().date(), now().date() - timedelta(days=1)))
    b = state(app, hold(app, space, coupon="half"))
    assert (float(b["discount"]), float(b["total_price"]), float(b["owner_amount"])) == (20, 43, 60)
    for code in ("HALF", "OLD", "NOPE"):
        with pytest.raises(booking.BookingError, match="coupon"):
            hold(app, space, hours=50, coupon=code)
    with app.app_context():
        booking.confirm_on_arrival(b["booking_id"], 1)
    assert float(state(app, b["booking_id"])["total_price"]) == 60


def test_earnings_count_only_finished_bookings(app, space):
    owner = app.test_client()
    csrf = log_in(owner, "bala@example.com")
    with app.app_context():
        db.run("UPDATE spaces SET owner_id = 4 WHERE owner_id = 2 AND space_id <> %s", (space,))
        booking_id = booking.book(space, 1, *window(5), "car", "TN09AB1234")
        booking.confirm_on_arrival(booking_id, 1)
    assert "Your monthly earnings will show here" in owner.get("/earnings").text
    with app.app_context():
        db.run("UPDATE bookings SET starts_at = %s, ends_at = %s WHERE booking_id = %s", (now() - timedelta(hours=3), now() - timedelta(hours=1), booking_id))
    page = owner.get("/earnings").text
    assert f"PS{booking_id}" in page and "₹60" in page
    driver = app.test_client()
    driver_csrf = log_in(driver)
    driver.post(f"/bookings/{booking_id}/rate", data={"csrf_token": driver_csrf, "stars": "4", "comment": "Easy"})
    assert "Easy" in driver.get(f"/space/{space}").text
