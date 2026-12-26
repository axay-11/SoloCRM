import asyncio
import smtplib
from datetime import datetime, timezone

import pytest
from pymongo import AsyncMongoClient, MongoClient

from app.core.config import get_settings
from app.core.email import send_email
from app.repositories.contact_repository import ContactRepository
from app.repositories.reminder_repository import ReminderRepository
from app.services import reminder_service
from app.services.reminder_service import ReminderService
from tests.conftest import API

MORNING = datetime(2026, 6, 15, 4, 0, tzinfo=timezone.utc)  # 09:30 in India
BEFORE_NINE = datetime(2026, 6, 15, 3, 0, tzinfo=timezone.utc)  # 08:30 in India
LATE_UTC = datetime(2026, 6, 14, 20, 0, tzinfo=timezone.utc)  # already 01:30 on the 15th


@pytest.fixture
def settings():
    base = get_settings()
    with MongoClient(base.mongodb_uri) as mongo:
        mongo[base.mongodb_db].reminders.delete_many({})
    return base.model_copy(update={
        "smtp_host": "smtp.test", "reminder_from": "crm@test.in",
        "reminder_to": "a@test.in, b@test.in", "app_url": "https://crm.test/",
        "reminder_timezone": "Asia/Kolkata", "reminder_hour": 9,
    })


@pytest.fixture
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(reminder_service, "send_email", lambda _, *mail: sent.append(mail))
    return sent


def run(settings, now):
    async def go():
        async with AsyncMongoClient(settings.mongodb_uri, tz_aware=True) as mongo:
            db = mongo[settings.mongodb_db]
            reminders = ReminderRepository(db)
            await reminders.ensure_indexes()
            return await ReminderService(ContactRepository(db), reminders, settings).send_due(now)

    return asyncio.run(go())


def add(client, name, due, **fields):
    res = client.post(f"{API}/contacts", json={"name": name, "next_follow_up": due, **fields})
    assert res.status_code == 201
    return res.json()


def test_emails_tomorrows_follow_ups_once(client, settings, outbox):
    asha = add(client, "Asha", "2026-06-16", company="Acme", phone="12345")
    add(client, "Today", "2026-06-15")
    add(client, "Later", "2026-06-17")

    assert run(settings, BEFORE_NINE) == 0
    assert run(settings, LATE_UTC) == 0
    assert run(settings, MORNING) == 1
    subject, body = outbox[0]
    assert subject == "1 follow-up due tomorrow (Tue 16 Jun)"
    assert "Asha - Acme" in body and "12345" in body
    assert f"https://crm.test/#/contacts/{asha['id']}" in body
    assert "Today" not in body and "Later" not in body

    assert run(settings, MORNING) == 0  # not repeated
    add(client, "Added late", "2026-06-16")
    assert run(settings, MORNING) == 1  # scheduled after the first email went out
    assert "Added late" in outbox[1][1] and "Asha" not in outbox[1][1]


def test_rescheduled_follow_up_is_reminded_again(client, settings, outbox):
    contact = add(client, "Asha", "2026-06-16")
    assert run(settings, MORNING) == 1
    client.patch(f"{API}/contacts/{contact['id']}", json={"next_follow_up": "2026-06-20"})
    assert run(settings, MORNING.replace(day=19)) == 1


def test_failed_email_is_retried(client, settings, monkeypatch):
    add(client, "Asha", "2026-06-16")

    def fail(*_):
        raise smtplib.SMTPException("down")

    monkeypatch.setattr(reminder_service, "send_email", fail)
    with pytest.raises(smtplib.SMTPException):
        run(settings, MORNING)
    monkeypatch.setattr(reminder_service, "send_email", lambda *_: None)
    assert run(settings, MORNING) == 1


def test_email_is_encrypted_and_addressed(settings, monkeypatch):
    calls = []

    class FakeSMTP:
        def __init__(self, host, port, **_):
            calls.append((host, port))

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def starttls(self, **_):
            calls.append("starttls")

        def login(self, *credentials):
            calls.append(credentials)

        def send_message(self, message):
            calls.append((message["To"], message["Subject"]))

    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    config = settings.model_copy(update={"smtp_username": "u", "smtp_password": "p"})
    send_email(config, "Hi", "Body")
    assert calls == [("smtp.test", 587), "starttls", ("u", "p"), ("a@test.in, b@test.in", "Hi")]


def test_off_unless_configured(settings):
    assert settings.reminder_emails_enabled
    assert not get_settings().model_copy(update={"smtp_host": None}).reminder_emails_enabled
    assert not settings.model_copy(update={"reminder_to": " , "}).reminder_emails_enabled
