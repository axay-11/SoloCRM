from tests.conftest import API

TODAY = "2026-06-15"


def make_contact(client, **fields):
    res = client.post(f"{API}/contacts", json={"name": "Asha Rao", **fields})
    assert res.status_code == 201, res.text
    return res.json()


def log(client, contact_id, **fields):
    body = {"contacted_on": TODAY, "channel": "email", **fields}
    res = client.post(f"{API}/contacts/{contact_id}/interactions", json=body)
    assert res.status_code == 201, res.text
    return res.json()


def get_contact(client, contact_id):
    return client.get(f"{API}/contacts/{contact_id}").json()


def test_contact_crud(client):
    contact = make_contact(client, company="  Acme  ", email="")
    assert contact["company"] == "Acme"
    assert contact["email"] is None
    assert contact["status"] == "new"
    assert contact["interaction_count"] == 0

    res = client.patch(f"{API}/contacts/{contact['id']}", json={"status": "in_talks", "company": None})
    assert res.json()["status"] == "in_talks"
    assert res.json()["company"] is None
    assert res.json()["name"] == "Asha Rao"

    assert client.delete(f"{API}/contacts/{contact['id']}").status_code == 204
    assert client.get(f"{API}/contacts/{contact['id']}").status_code == 404


def test_validation_and_not_found(client):
    assert client.post(f"{API}/contacts", json={"name": "   "}).status_code == 422
    contact = make_contact(client)
    assert client.patch(f"{API}/contacts/{contact['id']}", json={"name": None}).status_code == 422
    assert client.get(f"{API}/contacts/not-an-id").status_code == 404
    assert client.get(f"{API}/contacts/65f000000000000000000000").status_code == 404
    assert client.patch(f"{API}/interactions/65f000000000000000000000", json={}).status_code == 404


def test_logging_interaction_updates_contact(client):
    contact = make_contact(client)
    log(client, contact["id"], message="Intro email", next_follow_up="2026-06-18")

    updated = get_contact(client, contact["id"])
    assert updated["status"] == "contacted"
    assert updated["next_follow_up"] == "2026-06-18"
    assert updated["last_contacted_on"] == TODAY
    assert updated["last_response_type"] == "awaiting"
    assert updated["interaction_count"] == 1


def test_recording_a_response_later(client):
    contact = make_contact(client)
    interaction = log(client, contact["id"], next_follow_up="2026-06-18")

    res = client.patch(
        f"{API}/interactions/{interaction['id']}",
        json={"response_type": "positive", "response": "Let's talk next week"},
    )
    assert res.status_code == 200

    updated = get_contact(client, contact["id"])
    assert updated["status"] == "replied"
    assert updated["last_response"] == "Let's talk next week"
    assert updated["next_follow_up"] == "2026-06-18"  # untouched: not in the payload


def test_explicit_status_and_cleared_follow_up(client):
    contact = make_contact(client, status="proposal_sent", next_follow_up="2026-06-20")
    log(client, contact["id"], response_type="positive", status="won", next_follow_up=None)

    updated = get_contact(client, contact["id"])
    assert updated["status"] == "won"
    assert updated["next_follow_up"] is None


def test_late_stage_status_is_not_auto_changed(client):
    contact = make_contact(client, status="in_talks")
    log(client, contact["id"], response_type="neutral")
    assert get_contact(client, contact["id"])["status"] == "in_talks"


def test_deleting_interaction_recomputes_summary(client):
    contact = make_contact(client)
    log(client, contact["id"], contacted_on="2026-06-10", response="old", response_type="neutral")
    newest = log(client, contact["id"], contacted_on="2026-06-14", response="new", response_type="positive")

    timeline = client.get(f"{API}/contacts/{contact['id']}/interactions").json()
    assert [i["contacted_on"] for i in timeline] == ["2026-06-14", "2026-06-10"]

    assert client.delete(f"{API}/interactions/{newest['id']}").status_code == 204
    updated = get_contact(client, contact["id"])
    assert updated["interaction_count"] == 1
    assert updated["last_contacted_on"] == "2026-06-10"
    assert updated["last_response"] == "old"


def test_deleting_contact_removes_its_interactions(client):
    contact = make_contact(client)
    interaction = log(client, contact["id"])
    client.delete(f"{API}/contacts/{contact['id']}")
    assert client.patch(f"{API}/interactions/{interaction['id']}", json={}).status_code == 404


def test_list_search_filter_and_sort(client):
    make_contact(client, name="Zed", company="Globex", next_follow_up="2026-06-20")
    make_contact(client, name="amy", company="Initech (Pvt)", next_follow_up="2026-06-16")
    make_contact(client, name="Bob", status="won")

    page = client.get(f"{API}/contacts").json()
    assert page["total"] == 3
    assert [c["name"] for c in page["items"]] == ["amy", "Zed", "Bob"]  # no follow-up sorts last

    by_name = client.get(f"{API}/contacts", params={"sort": "name"}).json()
    assert [c["name"] for c in by_name["items"]] == ["amy", "Bob", "Zed"]

    found = client.get(f"{API}/contacts", params={"search": "initech ("}).json()
    assert [c["name"] for c in found["items"]] == ["amy"]

    won = client.get(f"{API}/contacts", params={"status": "won"}).json()
    assert [c["name"] for c in won["items"]] == ["Bob"]

    none = client.get(f"{API}/contacts", params={"follow_up": "none"}).json()
    assert [c["name"] for c in none["items"]] == ["Bob"]

    paged = client.get(f"{API}/contacts", params={"limit": 1, "skip": 1}).json()
    assert paged["total"] == 3 and [c["name"] for c in paged["items"]] == ["Zed"]


def test_dashboard_buckets(client):
    make_contact(client, name="Overdue", next_follow_up="2026-06-10")
    make_contact(client, name="Today", next_follow_up=TODAY)
    make_contact(client, name="Soon", next_follow_up="2026-06-22")
    make_contact(client, name="Later", next_follow_up="2026-07-30")
    make_contact(client, name="Unscheduled", status="lost")

    data = client.get(f"{API}/dashboard", params={"today": TODAY}).json()
    assert data["total_contacts"] == 5
    assert data["by_status"] == {"new": 4, "lost": 1}
    assert [c["name"] for c in data["overdue"]["items"]] == ["Overdue"]
    assert [c["name"] for c in data["due_today"]["items"]] == ["Today"]
    assert [c["name"] for c in data["upcoming"]["items"]] == ["Soon"]
