"""The live screen: choosing a monitor, opening it full screen, and its settings."""

from pathlib import Path

from app.desktop import output
from app.desktop.output import choose_monitor, projector_command
from tests.conftest import add_song

MAIN = {"id": "A", "name": "Laptop", "x": 0, "y": 0, "width": 1920, "height": 1080, "primary": True, "number": 1}
SIDE = {"id": "B", "name": "Projector", "x": 1920, "y": 0, "width": 1280, "height": 720, "primary": False, "number": 2}


def test_the_projector_is_the_screen_that_is_not_the_laptops_own():
    assert choose_monitor([MAIN, SIDE]) == SIDE
    assert choose_monitor([MAIN]) == MAIN
    assert choose_monitor([]) is None


def test_a_chosen_monitor_wins_and_a_missing_one_falls_back():
    assert choose_monitor([MAIN, SIDE], "A") == MAIN
    assert choose_monitor([MAIN, SIDE], "gone") == SIDE


def test_the_live_screen_opens_full_screen_on_its_monitor():
    command = projector_command(Path("edge.exe"), "http://localhost:8000/display", Path("profile"), SIDE)
    assert "--app=http://localhost:8000/display" in command
    assert "--kiosk" in command
    assert "--start-fullscreen" not in command
    assert "--window-position=1980,60" in command  # inside the second monitor
    assert any(part.startswith("--user-data-dir=") for part in command)


def test_the_live_screen_without_a_known_monitor_is_still_full_screen():
    command = projector_command(Path("edge.exe"), "http://localhost:8000/display", Path("profile"), None)
    assert "--kiosk" in command
    assert not any(part.startswith("--window-position") for part in command)


def test_opening_and_closing_the_live_screen(client, monkeypatch):
    opened = []
    monkeypatch.setattr(output, "list_monitors", lambda: [MAIN, SIDE])
    monkeypatch.setattr("app.api.output.list_monitors", lambda: [MAIN, SIDE])
    monkeypatch.setattr("app.services.Projector.open", lambda self, url, monitor: opened.append((url, monitor)))
    monkeypatch.setattr("app.services.Projector.close", lambda self: opened.append("closed"))
    answer = client.post("/api/output/open", json={}).json()
    assert answer["open"] is True
    assert opened[0][1] == SIDE and opened[0][0].endswith("/display")
    client.post("/api/output/close")
    assert opened[-1] == "closed"


def test_without_a_browser_the_page_is_told_to_open_its_own_window(client, monkeypatch):
    def refuse(self, url, monitor):
        raise output.OutputUnavailable

    monkeypatch.setattr("app.services.Projector.open", refuse)
    assert client.post("/api/output/open", json={}).status_code == 501


def test_screen_settings_are_checked_and_reach_the_screens(client):
    assert client.patch("/api/settings", json={"screen_fit": "stretch", "screen_ratio": "4:3", "screen_color": "#112233"}).status_code == 200
    shown = client.get("/api/settings").json()
    assert (shown["screen_fit"], shown["screen_ratio"], shown["screen_color"]) == ("stretch", "4:3", "#112233")
    assert client.patch("/api/settings", json={"screen_fit": "wide"}).status_code == 422
    assert client.patch("/api/settings", json={"screen_color": "red"}).status_code == 422


def test_a_test_pattern_is_not_kept_for_next_time(app, client):
    client.patch("/api/settings", json={"screen_test": "bars"})
    assert client.get("/api/settings").json()["screen_test"] == "bars"
    client.post("/api/output/close")
    assert client.get("/api/settings").json()["screen_test"] == ""


def test_the_second_screen_has_its_own_content_and_window(client, monkeypatch):
    # Screen 2 keeps its own song, apart from the main screen.
    song = add_song(client)["id"]
    main = client.post("/api/live", json={"action": "goto", "song_id": song, "slide_index": 0}).json()
    assert main["screen"] == 1
    assert client.get("/api/live?screen=2").json()["song_id"] is None
    second = client.post("/api/live?screen=2", json={"action": "goto", "song_id": song, "slide_index": 0}).json()
    assert second["screen"] == 2 and second["song_id"] == song
    client.post("/api/live", json={"action": "black", "value": True})
    assert client.get("/api/live?screen=2").json()["black"] is False
    assert client.post("/api/live?screen=3", json={"action": "next"}).status_code == 422

    opened = []
    monkeypatch.setattr("app.api.output.list_monitors", lambda: [MAIN, SIDE])
    monkeypatch.setattr("app.services.Projector.open", lambda self, url, monitor: opened.append((url, monitor)))
    assert client.post("/api/output/open?screen=2", json={}).json()["open2"] is True
    assert opened[0][0].endswith("/display?screen=2")
