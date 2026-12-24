"""Messages to people: notifications on the site, and email."""
import logging
import os
import smtplib
import threading
from email.message import EmailMessage
from pathlib import Path

from flask import current_app

from . import db
from .timeutil import now

log = logging.getLogger(__name__)


def notify(user_id, title, body, link=None):
    db.run("INSERT INTO notifications (user_id, title, body, link, created_at) VALUES (%s, %s, %s, %s, %s)",
           (user_id, title[:120], body[:400], link, now()))


def email_is_set_up():
    return bool(current_app.config["SMTP_HOST"])


def send_email(to, subject, text):
    """Send in the background, so a slow mail server never holds up a page.

    Without SMTP settings the message is saved in the outbox folder instead,
    which lets you test password resets on your own computer.
    """
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = current_app.config["MAIL_FROM"], to, subject
    message.set_content(text)
    config = {k: current_app.config[k] for k in ("SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD")}
    if not config["SMTP_HOST"]:
        folder = Path(current_app.config["OUTBOX_DIR"])
        folder.mkdir(exist_ok=True)
        (folder / f"{now():%Y%m%d-%H%M}-{os.urandom(3).hex()}.txt").write_text(
            f"To: {to}\nSubject: {subject}\n\n{text}", encoding="utf-8")
        return

    def deliver():
        try:
            with smtplib.SMTP(config["SMTP_HOST"], config["SMTP_PORT"], timeout=15) as server:
                server.starttls()
                if config["SMTP_USER"]:
                    server.login(config["SMTP_USER"], config["SMTP_PASSWORD"])
                server.send_message(message)
        except (OSError, smtplib.SMTPException) as error:
            log.error("Email could not be sent: %s", type(error).__name__)

    threading.Thread(target=deliver, daemon=True).start()
