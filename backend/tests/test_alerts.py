"""Alerts over the live screen."""

from datetime import timedelta

from app.presentation import alerts as alert_module


def test_a_church_starts_with_alerts_it_can_use_straight_away(client):
    answer = client.get("/api/alerts").json()
    names = [t["name"] for t in answer["templates"]]
    assert {"Car park", "Nursery call", "Service starts soon"} <= set(names)
    assert answer["state"]["nursery"] is None and answer["state"]["message"] is None


def test_a_template_is_shown_and_removed(client):
    shown = client.post("/api/alerts/message", json={"template": "car-park"}).json()
    message = shown["message"]
    assert message["text"].startswith("Car number") and message["end"] is None
    assert message["location"] == "bottom"
    assert client.delete(f"/api/alerts/message?id=wrong").json()["message"] is not None  # not that one
    assert client.delete(f"/api/alerts/message?id={message['id']}").json()["message"] is None


def test_the_timer_token_gives_an_end_time_and_waits_for_it(client):
    message = client.post("/api/alerts/message", json={"template": "service-soon", "minutes": 7}).json()["message"]
    assert message["end"] and message["count"] == "until_token" and message["token"] == "cdtimer"


def test_until_token_without_a_token_stays_until_removed(client):
    templates = client.get("/api/alerts").json()["templates"]
    templates.append({**templates[0], "id": "odd", "name": "Odd", "text": "No timer here", "count": "until_token"})
    client.put("/api/alerts/templates", json={"templates": templates})
    assert client.post("/api/alerts/message", json={"template": "odd"}).json()["message"]["count"] == "until_removed"


def test_a_renamed_token_is_the_one_that_counts(client):
    template = {**client.get("/api/alerts").json()["templates"][0], "id": "late", "name": "Late", "text": "Back in {lunch}", "token": "lunch", "count": "until_token"}
    client.put("/api/alerts/templates", json={"templates": [template]})
    assert client.post("/api/alerts/message", json={"template": "late"}).json()["message"]["end"]


def test_words_typed_on_the_spot_are_shown_without_a_template(client):
    message = client.post("/api/alerts/message", json={"text": "Service moves to 10am", "method": "static", "count": "5"}).json()["message"]
    assert message["text"] == "Service moves to 10am" and message["method"] == "static" and message["count"] == "5"


def test_the_nursery_alert_uses_the_options_and_goes_by_itself(client, monkeypatch):
    client.patch("/api/settings", json={"alert_nursery_color": "#0000ff", "alert_nursery_remove_after": 30, "alert_nursery_location": "bottom-left"})
    nursery = client.post("/api/alerts/nursery", json={"text": "12, 5"}).json()["nursery"]
    assert nursery["text"] == "12, 5" and nursery["color"] == "#0000ff" and nursery["location"] == "bottom-left"
    later = alert_module.now() + timedelta(seconds=31)
    monkeypatch.setattr(alert_module, "now", lambda: later)
    assert client.get("/api/alerts").json()["state"]["nursery"] is None


def test_an_alert_turned_off_in_options_is_refused(client):
    client.patch("/api/settings", json={"alert_message_enabled": False})
    assert client.post("/api/alerts/message", json={"template": "car-park"}).status_code == 409


def test_templates_are_checked_and_kept(client):
    first = client.get("/api/alerts").json()["templates"][0]
    assert client.put("/api/alerts/templates", json={"templates": [first, first]}).status_code == 422
    assert client.put("/api/alerts/templates", json={"templates": [{**first, "color": "orange"}]}).status_code == 422
    kept = client.put("/api/alerts/templates", json={"templates": [{**first, "name": "Parking"}]}).json()
    assert [t["name"] for t in kept] == ["Parking"]
    assert [t["name"] for t in client.get("/api/alerts").json()["templates"]] == ["Parking"]


def test_a_screen_that_connects_is_told_what_is_showing(client):
    client.post("/api/alerts/nursery", json={"text": "3"})
    with client.websocket_connect("/ws") as socket:
        socket.send_json({"type": "get_state"})
        kinds = [socket.receive_json()["type"] for _ in range(4)]
    assert "alerts" in kinds
