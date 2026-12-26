"""The live screen: which monitors there are, and opening it full screen on one."""

from fastapi import HTTPException, Request
from pydantic import BaseModel, Field

from app.api import operator_router
from app.desktop.output import OutputUnavailable, choose_monitor, list_monitors
from app.desktop.window import find_browser
from app.services import ServicesDep

router = operator_router()


class OpenScreen(BaseModel):
    monitor: str = Field(default="", max_length=100)


def _state(s) -> dict:
    return {"monitors": list_monitors(), "open": s.projector.is_open(), "supported": find_browser() is not None}


@router.get("/output")
def output(s: ServicesDep):
    return _state(s)


@router.get("/output/status")
def output_status(s: ServicesDep):
    return {"open": s.projector.is_open()}


@router.post("/output/open")
def open_output(body: OpenScreen, request: Request, s: ServicesDep):
    monitors = list_monitors()
    monitor = choose_monitor(monitors, body.monitor or s.settings.get("screen_output"))
    port = request.url.port or 80
    try:
        s.projector.open(f"http://localhost:{port}/display", monitor)
    except OutputUnavailable:
        raise HTTPException(501, "No browser was found to draw the live screen.")
    return {"monitors": monitors, "open": True, "supported": True}


@router.post("/output/close")
def close_output(s: ServicesDep):
    s.projector.close()
    if s.settings.get("screen_test"):
        s.settings.set("screen_test", "")
        s.hub.publish(s.screen_settings())
    return {"open": False}
