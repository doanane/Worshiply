"""Live is a single switch: one window however often it is clicked, and it knows when it is closed."""

import threading
from pathlib import Path

import pytest

from app.desktop import output
from app.desktop.output import BEAT_SECONDS, START_SECONDS, Projector


class Process:
    def __init__(self, alive=True):
        self.alive = alive
        self.ended = False

    def poll(self):
        return None if self.alive else 0

    def terminate(self):
        self.alive = False
        self.ended = True


class Clock:
    now = 100.0

    def __call__(self):
        return self.now


class Windows(list):
    """The windows that would have been opened; `popen.alive` says whether their program keeps running."""


@pytest.fixture
def started(monkeypatch):
    """Every window that would have been opened, with no browser ever started."""
    made = Windows()

    def popen(command, **_):
        made.append(Process(alive=popen.alive))
        return made[-1]

    popen.alive = True
    monkeypatch.setattr(output.subprocess, "Popen", popen)
    monkeypatch.setattr(output, "find_browser", lambda: Path("edge.exe"))
    monkeypatch.setattr(output, "close_windows", lambda profile: None)
    made.popen = popen
    return made


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def projector(tmp_path, clock):
    return Projector(tmp_path / "profile", clock)


def test_clicking_live_again_never_opens_a_second_window(projector, started):
    assert projector.open("http://x/display", None) is True
    assert projector.open("http://x/display", None) is False
    assert projector.open("http://x/display", None) is False
    assert len(started) == 1
    assert projector.is_open()


def test_many_clicks_at_the_same_moment_open_one_window(projector, started):
    gate = threading.Barrier(12)

    def click():
        gate.wait()
        projector.open("http://x/display", None)

    threads = [threading.Thread(target=click) for _ in range(12)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len(started) == 1


def test_on_off_on_off_makes_a_window_only_when_it_is_on(projector, started, clock):
    for turn in range(3):
        projector.open("http://x/display", None)
        assert projector.is_open()
        clock.now += 10
        projector.close()
        assert not projector.is_open()
        clock.now += 10
    assert len(started) == 3  # one for each time it was switched on
    assert all(p.ended for p in started)


def test_a_browser_that_hands_over_and_exits_still_counts_as_one_open_window(projector, started, clock):
    started.popen.alive = False  # the started process ends at once: the window lives in another process
    projector.open("http://x/display", None)
    assert projector.is_open()
    projector.open("http://x/display", None)
    assert len(started) == 1
    projector.seen()  # the page says it is there
    clock.now += BEAT_SECONDS - 0.5
    assert projector.is_open()


def test_a_window_that_never_appears_is_not_kept_on_for_ever(projector, started, clock):
    started.popen.alive = False
    projector.open("http://x/display", None)
    clock.now += START_SECONDS + 1
    assert not projector.is_open()


def test_a_screen_closed_by_hand_switches_live_off(projector, started, clock):
    projector.open("http://x/display", None)
    projector.seen()
    clock.now += 1
    projector.seen()
    assert projector.is_open()
    clock.now += BEAT_SECONDS + 0.1  # the page stopped saying it is there, though the program still runs
    assert not projector.is_open()


def test_a_late_word_from_a_closed_window_does_not_turn_live_back_on(projector, started, clock):
    projector.open("http://x/display", None)
    projector.seen()
    projector.close()
    assert projector.seen() is False
    assert not projector.is_open()
    clock.now += 5
    projector.open("http://x/display", None)  # a click later opens it again
    assert projector.is_open() and len(started) == 2


def test_a_window_of_the_browser_counts_when_it_says_it_is_there(projector, clock):
    assert not projector.is_open()
    assert projector.seen() is True
    assert projector.is_open()


def test_the_api_keeps_to_one_screen_and_tells_the_page_to_close(client, app, started, monkeypatch):
    sent = []
    monkeypatch.setattr(app.state.services.hub, "publish", lambda message: sent.append(message))
    monkeypatch.setattr("app.api.output.list_monitors", lambda: [])
    for _ in range(4):
        assert client.post("/api/output/open", json={}).json()["open"] is True
    assert len(started) == 1
    assert client.get("/api/output/status").json()["open"] is True
    assert client.post("/api/output/alive").json() == {"open": True}
    client.post("/api/output/close")
    assert {"type": "close_screen", "screen": 1} in sent
    assert client.get("/api/output/status").json()["open"] is False
    assert client.post("/api/output/alive").json() == {"open": False}  # too soon after closing
    assert client.get("/api/output/status").json()["open2"] is False  # screen 2 is separate
