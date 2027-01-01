"""OBS Studio from inside Worshiply: its state, going live, recording, scenes."""

from typing import Literal

from fastapi import Request
from pydantic import BaseModel, Field

from app.api import operator_router
from app.services import ServicesDep

router = operator_router()

SOURCES = {
    "words": ("Worshiply words", "/display?mode=overlay&transparent=1"),
    "slide": ("Worshiply slide", "/display?mode=stream"),
}


class Switch(BaseModel):
    on: bool


class Scene(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class Source(BaseModel):
    which: Literal["words", "slide"]


@router.get("/obs")
def obs_status(s: ServicesDep):
    return s.obs.status()


@router.post("/obs/stream")
def obs_stream(body: Switch, s: ServicesDep):
    return s.obs.set_streaming(body.on)


@router.post("/obs/record")
def obs_record(body: Switch, s: ServicesDep):
    return s.obs.set_recording(body.on)


@router.post("/obs/scene")
def obs_scene(body: Scene, s: ServicesDep):
    return s.obs.set_scene(body.name)


@router.post("/obs/add")
def obs_add(body: Source, request: Request, s: ServicesDep):
    name, path = SOURCES[body.which]
    port = request.url.port or 80
    return s.obs.add_browser_source(name, f"http://localhost:{port}{path}")
