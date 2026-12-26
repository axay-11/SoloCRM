import os

# Must be set before the app (and its cached settings) is imported.
# Every setting is given here, so the tests never depend on (or touch) what is in backend/.env.
os.environ.update({
    "SOLOCRM_APP_NAME": "SoloCRM",
    "SOLOCRM_MONGODB_URI": os.environ.get("SOLOCRM_TEST_MONGODB_URI", "mongodb://localhost:27017"),
    "SOLOCRM_MONGODB_DB": "solocrm_test",
    "SOLOCRM_ADMIN_USERNAME": "admin",
    "SOLOCRM_ADMIN_PASSWORD": "test-admin-pass",
    "SOLOCRM_ADMIN_NAME": "Super Admin",
    "SOLOCRM_SESSION_DAYS": "7",
    "SOLOCRM_COOKIE_SECURE": "false",
    "SOLOCRM_COOKIE_PATH": "/",
    "SOLOCRM_SMTP_HOST": "",  # never send real email from tests
})

import pytest
from fastapi.testclient import TestClient
from pymongo import MongoClient

from app.core.config import get_settings
from app.main import create_app

API = "/api/v1"
ADMIN = ("admin", "test-admin-pass")


def login(client, username, password):
    """Switch the shared client to this user (replaces its session cookie)."""
    client.cookies.clear()
    res = client.post(f"{API}/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    return res.json()


@pytest.fixture(scope="session")
def client():
    settings = get_settings()
    assert settings.mongodb_db == "solocrm_test"
    with MongoClient(settings.mongodb_uri) as mongo:
        mongo.drop_database(settings.mongodb_db)  # leftovers from an interrupted run
    with TestClient(create_app()) as test_client:
        yield test_client
    with MongoClient(settings.mongodb_uri) as mongo:
        mongo.drop_database(settings.mongodb_db)


@pytest.fixture(autouse=True)
def clean_db(client):
    """Every test starts with an empty database, logged in as the super admin."""
    settings = get_settings()
    with MongoClient(settings.mongodb_uri) as mongo:
        db = mongo[settings.mongodb_db]
        db.contacts.delete_many({})
        db.interactions.delete_many({})
        db.sessions.delete_many({})
        db.audit_logs.delete_many({})
        db.users.delete_many({"is_super_admin": {"$ne": True}})
    login(client, *ADMIN)
