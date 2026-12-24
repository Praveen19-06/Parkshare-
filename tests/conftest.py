"""Shared setup for the tests. They need the database settings in .env.

They use their own database, <DB_NAME>_test, which is deleted and recreated.
Set TEST_RUN to a different word for each process to run several at once.
"""
import os
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pytest
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")
os.environ["DB_NAME"] = os.getenv("DB_NAME", "parkshare").removesuffix("_test") + "_test" + os.getenv("TEST_RUN", "")

from parkshare import create_app, db  # noqa: E402
from parkshare.timeutil import now  # noqa: E402

FAKE_KEYS = {"RAZORPAY_KEY_ID": "rzp_test_fake", "RAZORPAY_KEY_SECRET": "fake-secret", "RAZORPAY_WEBHOOK_SECRET": "fake-hook"}


@pytest.fixture(scope="session")
def app(tmp_path_factory):
    subprocess.run([sys.executable, "setup_db.py", "--reset"], cwd=ROOT, check=True)
    files = tmp_path_factory.mktemp("files")
    return create_app({"TESTING": True, "LLM_API_KEY": "", "DB_POOL_SIZE": 20, "SMTP_HOST": "", "PLATFORM_FEE_PERCENT": 5, "GST_PERCENT": 0,
                       "UPLOAD_DIR": str(files / "uploads"), "OUTBOX_DIR": str(files / "outbox"), "RAZORPAY_LIVE": False, **FAKE_KEYS})


@pytest.fixture
def space(app):
    """A fresh one-bay space owned by Bala (user 2), open all day."""
    with app.app_context():
        space_id, _ = db.run("""INSERT INTO spaces (owner_id, title, address, area, latitude, longitude, price_per_hour)
                                VALUES (2, 'Test bay', 'Test Street', 'Adyar', 13.0012, 80.2565, 30)""")
    return space_id


def window(hours_from_now=24, length=2):
    start = now().replace(minute=0) + timedelta(hours=hours_from_now)
    return start, start + timedelta(hours=length)


def token(client):
    client.get("/")
    with client.session_transaction() as session:
        return session["csrf_token"]


def log_in(client, email="praveen@example.com", password="parkshare-demo"):
    client.post("/login", data={"csrf_token": token(client), "email": email, "password": password})
    return token(client)
