from tests.conftest import ADMIN, API, login

PASSWORD = "s3cret-pass"


def use_token(client, token):
    client.cookies.clear()
    client.cookies.set("solocrm_session", token)


def make_user(client, username="priya", role="user", **fields):
    body = {"username": username, "name": username.title(), "password": PASSWORD, "role": role}
    res = client.post(f"{API}/users", json={**body, **fields})
    assert res.status_code == 201, res.text
    return res.json()


def make_contact(client, name="Asha Rao"):
    res = client.post(f"{API}/contacts", json={"name": name})
    assert res.status_code == 201, res.text
    return res.json()


def test_login_required(client):
    client.cookies.clear()
    assert client.get(f"{API}/contacts").status_code == 401
    assert client.get(f"{API}/dashboard").status_code == 401
    assert client.get(f"{API}/users").status_code == 401
    assert client.get(f"{API}/auth/me").status_code == 401
    assert client.patch(f"{API}/interactions/65f000000000000000000000", json={}).status_code == 401


def test_login_logout(client):
    client.cookies.clear()
    bad = client.post(f"{API}/auth/login", json={"username": "admin", "password": "wrong"})
    assert bad.status_code == 401
    unknown = client.post(f"{API}/auth/login", json={"username": "nobody", "password": "wrong"})
    assert unknown.status_code == 401 and unknown.json() == bad.json()

    me = login(client, " Admin ", ADMIN[1])  # usernames ignore case and outer spaces
    assert me["role"] == "admin" and me["is_super_admin"] is True
    assert "password_hash" not in me
    assert client.get(f"{API}/auth/me").json()["username"] == "admin"

    token = client.cookies["solocrm_session"]
    assert client.post(f"{API}/auth/logout").status_code == 204
    use_token(client, token)  # a logged-out token is dead
    assert client.get(f"{API}/auth/me").status_code == 401


def test_admin_creates_users(client):
    user = make_user(client, "Priya", name="Priya N")
    assert user["username"] == "priya" and user["role"] == "user" and user["is_active"]
    assert user["created_by"]["username"] == "admin"
    assert "password" not in user and "password_hash" not in user

    dup = client.post(
        f"{API}/users", json={"username": "PRIYA", "name": "Other", "password": PASSWORD}
    )
    assert dup.status_code == 409
    short = client.post(f"{API}/users", json={"username": "sam", "name": "Sam", "password": "short"})
    assert short.status_code == 422
    bad_role = client.post(
        f"{API}/users", json={"username": "sam", "name": "Sam", "password": PASSWORD, "role": "owner"}
    )
    assert bad_role.status_code == 422

    assert [u["username"] for u in client.get(f"{API}/users").json()] == ["admin", "priya"]


def test_user_role_permissions(client):
    contact = make_contact(client)
    make_user(client)
    login(client, "priya", PASSWORD)

    # Can see everything and work the pipeline...
    assert client.get(f"{API}/contacts").json()["total"] == 1
    assert client.get(f"{API}/dashboard").status_code == 200
    res = client.patch(f"{API}/contacts/{contact['id']}", json={"status": "in_talks"})
    assert res.status_code == 200 and res.json()["updated_by"]["username"] == "priya"
    res = client.post(
        f"{API}/contacts/{contact['id']}/interactions",
        json={"contacted_on": "2026-06-15", "channel": "email"},
    )
    assert res.status_code == 201
    interaction = res.json()
    assert interaction["created_by"]["username"] == "priya"
    res = client.patch(f"{API}/interactions/{interaction['id']}", json={"response_type": "positive"})
    assert res.status_code == 200

    # ...but cannot create or delete contacts, delete interactions, or manage users.
    assert client.post(f"{API}/contacts", json={"name": "Nope"}).status_code == 403
    assert client.delete(f"{API}/contacts/{contact['id']}").status_code == 403
    assert client.delete(f"{API}/interactions/{interaction['id']}").status_code == 403
    assert client.get(f"{API}/users").status_code == 403
    body = {"username": "eve", "name": "Eve", "password": PASSWORD, "role": "admin"}
    assert client.post(f"{API}/users", json=body).status_code == 403

    login(client, *ADMIN)
    assert client.get(f"{API}/contacts").json()["total"] == 1
    assert client.delete(f"{API}/interactions/{interaction['id']}").status_code == 204
    assert client.delete(f"{API}/contacts/{contact['id']}").status_code == 204


def test_contact_records_who_created_and_updated_it(client):
    make_user(client, "second", role="admin")
    contact = make_contact(client)
    assert contact["created_by"] == {"id": contact["created_by"]["id"], "username": "admin", "name": "Super Admin"}
    assert contact["updated_by"]["username"] == "admin"

    login(client, "second", PASSWORD)
    other = make_contact(client, "Created by second")
    assert other["created_by"]["username"] == "second"
    res = client.patch(f"{API}/contacts/{contact['id']}", json={"company": "Acme"})
    assert res.json()["created_by"]["username"] == "admin"  # unchanged
    assert res.json()["updated_by"]["username"] == "second"


def test_deactivated_user_is_signed_out(client):
    user = make_user(client)
    login(client, "priya", PASSWORD)
    token = client.cookies["solocrm_session"]

    login(client, *ADMIN)
    res = client.patch(f"{API}/users/{user['id']}", json={"is_active": False})
    assert res.status_code == 200 and res.json()["is_active"] is False

    use_token(client, token)
    assert client.get(f"{API}/auth/me").status_code == 401
    client.cookies.clear()
    res = client.post(f"{API}/auth/login", json={"username": "priya", "password": PASSWORD})
    assert res.status_code == 401

    login(client, *ADMIN)
    client.patch(f"{API}/users/{user['id']}", json={"is_active": True})
    login(client, "priya", PASSWORD)


def test_admin_changes_role_and_resets_password(client):
    user = make_user(client)
    res = client.patch(f"{API}/users/{user['id']}", json={"role": "admin", "password": "new-password-1"})
    assert res.status_code == 200 and res.json()["role"] == "admin"

    client.cookies.clear()
    old = client.post(f"{API}/auth/login", json={"username": "priya", "password": PASSWORD})
    assert old.status_code == 401
    login(client, "priya", "new-password-1")
    assert client.post(f"{API}/contacts", json={"name": "Now allowed"}).status_code == 201


def test_super_admin_is_protected(client):
    admin_id = client.get(f"{API}/auth/me").json()["id"]
    # Not even the super admin can demote or deactivate themselves.
    assert client.patch(f"{API}/users/{admin_id}", json={"role": "user"}).status_code == 400
    assert client.patch(f"{API}/users/{admin_id}", json={"is_active": False}).status_code == 400
    assert client.patch(f"{API}/users/{admin_id}", json={"name": "Boss"}).json()["name"] == "Boss"
    client.patch(f"{API}/users/{admin_id}", json={"name": "Super Admin"})

    make_user(client, "second", role="admin")
    login(client, "second", PASSWORD)
    for change in ({"is_active": False}, {"role": "user"}, {"password": "hijacked-pass"}):
        assert client.patch(f"{API}/users/{admin_id}", json=change).status_code == 403
    assert client.patch(f"{API}/users/not-an-id", json={"name": "x"}).status_code == 404


def test_change_own_password(client):
    make_user(client)
    login(client, "priya", PASSWORD)
    other_session = client.cookies["solocrm_session"]
    login(client, "priya", PASSWORD)

    wrong = {"current_password": "wrong", "new_password": "another-pass-1"}
    assert client.post(f"{API}/auth/password", json=wrong).status_code == 400
    weak = {"current_password": PASSWORD, "new_password": "short"}
    assert client.post(f"{API}/auth/password", json=weak).status_code == 422
    good = {"current_password": PASSWORD, "new_password": "another-pass-1"}
    assert client.post(f"{API}/auth/password", json=good).status_code == 204

    assert client.get(f"{API}/auth/me").status_code == 200  # this session survives
    use_token(client, other_session)  # other devices are signed out
    assert client.get(f"{API}/auth/me").status_code == 401
    login(client, "priya", "another-pass-1")
