"""Alerts over the live screen: the nursery call, message alerts and their templates."""

from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.api import operator_router
from app.core.models import HEX_COLOR
from app.presentation.alerts import simple_template
from app.services import ServicesDep

router = operator_router()

Method = Literal["static", "scrolling", "needed"]
Count = Literal["1", "2", "3", "4", "5", "6", "7", "8", "9", "until_removed", "until_token"]


class Template(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    name: str = Field(min_length=1, max_length=60)
    text: str = Field(min_length=1, max_length=500)
    font: str = Field(default="Noto Sans", max_length=60)
    color: str = Field(default="#ffffff", pattern=HEX_COLOR)
    bold: bool = True
    italic: bool = False
    underline: bool = False
    shadow: bool = True
    outline: bool = False
    method: Method = "scrolling"
    align: Literal["left", "center", "right"] = "center"
    count: Count = "2"
    token: str = Field(default="cdtimer", pattern=r"^[A-Za-z0-9_]{1,30}$")
    minutes: int = Field(default=5, ge=1, le=720)


class Templates(BaseModel):
    templates: list[Template] = Field(max_length=100)


class Nursery(BaseModel):
    text: str = Field(min_length=1, max_length=60)


class Show(BaseModel):
    """A saved template by `template`, or words typed on the spot by `text`."""

    template: str | None = Field(default=None, max_length=40)
    text: str | None = Field(default=None, min_length=1, max_length=500)
    method: Method = "scrolling"
    count: Count = "2"
    minutes: int | None = Field(default=None, ge=1, le=720)


def _unique(templates: list[Template]) -> None:
    ids = [t.id for t in templates]
    if len(set(ids)) != len(ids):
        raise HTTPException(422, "Two alerts have the same id.")


@router.get("/alerts")
def alerts(s: ServicesDep):
    return {"state": s.alerts.state(), "templates": s.alerts.templates()}


@router.put("/alerts/templates")
def save_templates(body: Templates, s: ServicesDep):
    _unique(body.templates)
    return s.alerts.save_templates([t.model_dump() for t in body.templates])


@router.post("/alerts/nursery")
def show_nursery(body: Nursery, s: ServicesDep):
    try:
        return s.alerts.show_nursery(body.text)
    except ValueError as problem:
        raise HTTPException(409, str(problem))


@router.delete("/alerts/nursery")
def clear_nursery(s: ServicesDep):
    return s.alerts.clear_nursery()


@router.post("/alerts/message")
def show_message(body: Show, s: ServicesDep):
    if body.template:
        template = s.alerts.find(body.template)
        if template is None:
            raise HTTPException(404, "That alert no longer exists.")
    elif body.text:
        template = simple_template(body.text, body.method, body.count)
    else:
        raise HTTPException(422, "Choose an alert or type the words.")
    try:
        return s.alerts.show_message(template, body.minutes)
    except ValueError as problem:
        raise HTTPException(409, str(problem))


@router.delete("/alerts/message")
def clear_message(s: ServicesDep, id: str | None = None):
    return s.alerts.clear_message(id)


@router.delete("/alerts")
def clear_alerts(s: ServicesDep):
    return s.alerts.clear()
