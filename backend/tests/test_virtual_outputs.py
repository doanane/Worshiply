"""NDI and placeholder outputs, with a stand-in for the NDI stream (the real one is checked by hand)."""

import pytest

from app.streaming import ndi
from tests.conftest import open_client


class FakeStream:
    made: list = []

    def __init__(self, name, url, width, height, fps):
        self.name, self.url, self.size, self.fps = name, url, (width, height), fps
        self.running = False
        self.error = ""
        FakeStream.made.append(self)

    def start(self):
        self.running = True

    def stop(self):
        self.running = False


@pytest.fixture
def fake_ndi(monkeypatch):
    FakeStream.made = []
    monkeypatch.setattr(ndi, "NdiStream", FakeStream)
    monkeypatch.setattr(ndi, "available", lambda: True)
    return FakeStream


def test_make_choose_and_turn_on_an_ndi_output(app, fake_ndi):
    with open_client(app) as c:
        made = c.post("/api/output/virtual", json={"kind": "ndi", "size": "720p", "fps": 60}).json()
        assert made["id"] == "ndi:Worshiply NDI 1" and (made["width"], made["height"]) == (1280, 720)
        again = c.post("/api/output/virtual", json={"kind": "ndi"}).json()
        assert again["name"] == "Worshiply NDI 2"
        assert [o["id"] for o in c.get("/api/output").json()["virtual"]] == [made["id"], again["id"]]
        c.patch("/api/settings", json={"screen_output": made["id"]})
        assert c.post("/api/output/open", json={}).json()["open"] is True
        assert c.get("/api/output/status").json()["open"] is True
        stream = fake_ndi.made[0]
        assert stream.running and stream.fps == 60 and stream.url.endswith("/display?mode=stream")
        c.post("/api/output/open", json={})  # a second press starts nothing more
        assert len(fake_ndi.made) == 1
        c.post("/api/output/close")
        assert not stream.running and c.get("/api/output/status").json()["open"] is False


def test_a_placeholder_opens_nothing_but_is_on(app, fake_ndi):
    with open_client(app) as c:
        made = c.post("/api/output/virtual", json={"kind": "placeholder"}).json()
        assert made["name"] == "Placeholder 1"
        c.patch("/api/settings", json={"screen_output": made["id"]})
        assert c.post("/api/output/open", json={}).json()["open"] is True
        assert fake_ndi.made == []
        c.post("/api/output/close")
        assert c.get("/api/output/status").json()["open"] is False


def test_removing_the_output_in_use_turns_it_off_and_resets_the_choice(app, fake_ndi):
    with open_client(app) as c:
        made = c.post("/api/output/virtual", json={"kind": "ndi"}).json()
        c.patch("/api/settings", json={"screen_output": made["id"]})
        c.post("/api/output/open", json={})
        assert c.delete("/api/output/virtual", params={"id": made["id"]}).status_code == 200
        assert not fake_ndi.made[0].running
        assert c.get("/api/output").json()["virtual"] == []
        assert c.get("/api/settings").json()["screen_output"] == ""
        assert c.delete("/api/output/virtual", params={"id": made["id"]}).status_code == 404


def test_a_stream_that_dies_switches_live_off(app, fake_ndi):
    with open_client(app) as c:
        made = c.post("/api/output/virtual", json={"kind": "ndi"}).json()
        c.patch("/api/settings", json={"screen_output": made["id"]})
        c.post("/api/output/open", json={})
        fake_ndi.made[0].running = False
        assert c.get("/api/output/status").json()["open"] is False


def test_ndi_missing_says_so(app, monkeypatch):
    monkeypatch.setattr(ndi, "available", lambda: False)
    with open_client(app) as c:
        assert c.post("/api/output/virtual", json={"kind": "ndi"}).status_code == 501
        assert c.post("/api/output/virtual", json={"kind": "placeholder"}).status_code == 200
        assert c.get("/api/output").json()["ndi"] is False


def test_bad_sizes_and_other_computers_are_refused(app, fake_ndi):
    with open_client(app) as c:
        assert c.post("/api/output/virtual", json={"kind": "ndi", "size": "9K"}).status_code == 422
    with open_client(app, host="192.168.0.9") as c:
        assert c.post("/api/output/virtual", json={"kind": "ndi"}).status_code in (401, 403)
