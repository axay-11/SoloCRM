from tests.conftest import ADMIN, API, login

PASSWORD = "s3cret-pass"


def audit(client, **params):
    res = client.get(f"{API}/audit-logs", params=params)
    assert res.status_code == 200, res.text
    return res.json()


def changes(entry):
    return {c["field"]: (c["old"], c["new"]) for c in entry["changes"]}


def test_contact_and_interaction_history(client):
    contact = client.post(f"{API}/contacts", json={"name": "Asha Rao", "company": "Acme"}).json()
    cid = contact["id"]
    client.patch(f"{API}/contacts/{cid}", json={"company": "Globex", "name": "Asha Rao"})
    client.patch(f"{API}/contacts/{cid}", json={"company": "Globex"})  # no real change: not logged
    interaction = client.post(
        f"{API}/contacts/{cid}/interactions",
        json={"contacted_on": "2026-06-15", "channel": "email", "next_follow_up": "2026-06-18"},
    ).json()
    client.patch(
        f"{API}/interactions/{interaction['id']}",
        json={"response_type": "positive", "response": "Sure"},
    )
    client.delete(f"{API}/interactions/{interaction['id']}")
    client.delete(f"{API}/contacts/{cid}")

    page = audit(client, contact_id=cid)
    entries = page["items"][::-1]  # oldest first
    assert page["total"] == 6
    assert [e["action"] for e in entries] == [
        "contact.created", "contact.updated", "interaction.created",
        "interaction.updated", "interaction.deleted", "contact.deleted",
    ]
    for entry in entries:
        assert entry["actor"]["username"] == "admin"  # who
        assert entry["created_at"]  # when
        assert entry["entity_label"] == "Asha Rao"

    assert changes(entries[1]) == {"company": ("Acme", "Globex")}
    assert changes(entries[2]) == {
        "contacted_on": (None, "2026-06-15"),
        "channel": (None, "email"),
        "response_type": (None, "awaiting"),
        "status": ("new", "contacted"),
        "next_follow_up": (None, "2026-06-18"),
    }
    assert changes(entries[3]) == {
        "response_type": ("awaiting", "positive"),
        "response": (None, "Sure"),
        "status": ("contacted", "replied"),
    }


def test_deleting_contact_notes_removed_interactions(client):
    contact = client.post(f"{API}/contacts", json={"name": "Asha Rao"}).json()
    body = {"contacted_on": "2026-06-15", "channel": "call"}
    client.post(f"{API}/contacts/{contact['id']}/interactions", json=body)
    client.delete(f"{API}/contacts/{contact['id']}")
    entry = audit(client, category="contact")["items"][0]
    assert entry["action"] == "contact.deleted"
    assert entry["note"] == "Also deleted 1 interaction(s)"


def test_user_and_login_events(client):
    body = {"username": "priya", "name": "Priya", "password": PASSWORD}
    user = client.post(f"{API}/users", json=body).json()
    client.patch(f"{API}/users/{user['id']}", json={"role": "admin", "password": "new-password-1"})
    client.patch(f"{API}/users/{user['id']}", json={"is_active": False})

    user_entries = audit(client, category="user")["items"][::-1]
    assert [e["action"] for e in user_entries] == ["user.created", "user.updated", "user.updated"]
    assert changes(user_entries[0]) == {"name": (None, "Priya"), "role": (None, "user")}
    assert changes(user_entries[1]) == {"role": ("user", "admin")}
    assert user_entries[1]["note"] == "Password reset"
    assert changes(user_entries[2]) == {"is_active": (True, False)}

    client.cookies.clear()
    client.post(f"{API}/auth/login", json={"username": "priya", "password": "new-password-1"})
    client.post(f"{API}/auth/login", json={"username": "admin", "password": "wrong"})
    client.post(f"{API}/auth/login", json={"username": "ghost", "password": "wrong"})
    login(client, *ADMIN)
    client.post(f"{API}/auth/logout")
    login(client, *ADMIN)

    auth_entries = audit(client, category="auth")["items"]
    summary = [(e["action"], e["entity_label"], e["note"]) for e in auth_entries[::-1]]
    assert summary[1:] == [  # [0] is the login done by the test fixture
        ("auth.login_failed", "priya", "Account is deactivated"),
        ("auth.login_failed", "admin", "Wrong password"),
        ("auth.login_failed", "ghost", "Unknown username"),
        ("auth.login", "admin", None),
        ("auth.logout", "admin", None),
        ("auth.login", "admin", None),
    ]
    assert all(e["actor"] is None for e in auth_entries if e["action"] == "auth.login_failed")

    # Nothing secret ends up in the log.
    text = client.get(f"{API}/audit-logs", params={"limit": 200}).text
    assert PASSWORD not in text and "new-password-1" not in text and "password_hash" not in text


def test_filters_and_paging(client):
    client.post(f"{API}/users", json={"username": "priya", "name": "Priya", "password": PASSWORD})
    contact = client.post(f"{API}/contacts", json={"name": "Asha Rao"}).json()
    priya = login(client, "priya", PASSWORD)
    client.patch(f"{API}/contacts/{contact['id']}", json={"status": "on_hold"})
    login(client, *ADMIN)

    mine = audit(client, actor_id=priya["id"])
    assert [e["action"] for e in mine["items"]] == ["contact.updated", "auth.login"]

    everything = audit(client)
    newest = audit(client, limit=2)
    assert newest["total"] == everything["total"] and len(newest["items"]) == 2
    assert newest["items"] == everything["items"][:2]  # newest first
    assert audit(client, limit=2, skip=2)["items"] == everything["items"][2:4]

    today = everything["items"][0]["created_at"][:10]
    assert audit(client, date_from=today, date_to=today)["total"] == everything["total"]
    assert audit(client, date_to="2000-01-01")["total"] == 0
    assert audit(client, date_from="2999-01-01")["total"] == 0
    assert client.get(f"{API}/audit-logs", params={"category": "nope"}).status_code == 422


def test_audit_log_is_admin_only_and_read_only(client):
    client.post(f"{API}/users", json={"username": "priya", "name": "Priya", "password": PASSWORD})
    login(client, "priya", PASSWORD)
    assert client.get(f"{API}/audit-logs").status_code == 403
    client.cookies.clear()
    assert client.get(f"{API}/audit-logs").status_code == 401
    login(client, *ADMIN)
    assert client.delete(f"{API}/audit-logs").status_code == 405
    assert client.post(f"{API}/audit-logs", json={}).status_code == 405
