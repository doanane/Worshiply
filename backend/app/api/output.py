"""The live screens: which monitors there are, and opening each full screen on one."""

from typing import Annotated

from fastapi import HTTPException, Query, Request
from pydantic import BaseModel, Field

from app.api import operator_router
from app.desktop.output import OutputUnavailable, choose_monitor, list_monitors
from app.desktop.window import find_browser
from app.services import Services, ServicesDep

router = operator_router()

# 1 is the main screen; 2 is the second screen, which shows its own content.
Screen = Annotated[int, Query(ge=1, le=2)]


class OpenScreen(BaseModel):
    monitor: str = Field(default="", max_length=100)


def _projector(s: Services, screen: int):
    return s.projector2 if screen == 2 else s.projector


def _state(s: Services) -> dict:
    return {
        "monitors": list_monitors(),
        "open": s.projector.is_open(),
        "open2": s.projector2.is_open(),
        "supported": find_browser() is not None,
    }


def _monitor_for(s: Services, monitors: list[dict], screen: int, wanted: str) -> dict | None:
    if screen == 1:
        return choose_monitor(monitors, wanted or s.settings.get("screen_output"))
    wanted = wanted or s.settings.get("screen2_output")
    if not wanted and len(monitors) > 1:
        # The second screen goes to another monitor than the main one, when there is one.
        main = choose_monitor(monitors, s.settings.get("screen_output"))
        others = [m for m in monitors if main is None or m["id"] != main["id"]]
        return choose_monitor(others, "")
    return choose_monitor(monitors, wanted)


@router.get("/output")
def output(s: ServicesDep):
    return _state(s)


@router.get("/output/status")
def output_status(s: ServicesDep):
    return {"open": s.projector.is_open(), "open2": s.projector2.is_open()}


@router.post("/output/alive")
def output_alive(s: ServicesDep, screen: Screen = 1):
    """Called every second by an open live screen, so Live knows it is on, and off when it is closed."""
    return {"open": _projector(s, screen).seen()}


@router.post("/output/open")
def open_output(body: OpenScreen, request: Request, s: ServicesDep, screen: Screen = 1):
    monitors = list_monitors()
    monitor = _monitor_for(s, monitors, screen, body.monitor)
    port = request.url.port or 80
    url = f"http://localhost:{port}/display" + ("?screen=2" if screen == 2 else "")
    try:
        _projector(s, screen).open(url, monitor)
    except OutputUnavailable:
        raise HTTPException(501, "No browser was found to draw the live screen.")
    return {**_state(s), "monitors": monitors, "open2" if screen == 2 else "open": True}


@router.post("/output/close")
def close_output(s: ServicesDep, screen: Screen = 1):
    _projector(s, screen).close()
    s.hub.publish({"type": "close_screen", "screen": screen})  # a live screen in a window of the browser closes itself
    if screen == 1 and s.settings.get("screen_test"):
        s.settings.set("screen_test", "")
        s.hub.publish(s.screen_settings())
    return {"open": False}
