"""Alerts shown over the live screen: the nursery call and message alerts.

An alert sits on top of whatever is on screen and never changes the slide. A message
alert is made from a template (its words and style), so a church keeps the ones it
uses every week. The words may hold tokens: {cdtimer} is a countdown (the token name can
be changed), {time} the time now and {date} today's date."""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from app.core.settings import Settings
from app.presentation.hub import Hub

COUNTS = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "until_removed", "until_token")


def _template(id: str, name: str, text: str, color: str = "#ffffff", method: str = "scrolling", count: str = "2", token: str = "cdtimer", minutes: int = 5) -> dict:
    return {
        "id": id,
        "name": name,
        "text": text,
        "font": "Noto Sans",
        "color": color,
        "bold": True,
        "italic": False,
        "underline": False,
        "shadow": True,
        "outline": False,
        "method": method,
        "align": "center",
        "count": count,
        "token": token,
        "minutes": minutes,
    }


# Alerts a church uses every week, ready to show or to change.
DEFAULT_TEMPLATES: list[dict] = [
    _template("car-park", "Car park", "Car number ____, please come to the car park.", "#ffb020", "scrolling", "3"),
    _template("nursery", "Nursery call", "Parents, please come to the nursery.", "#ffffff", "scrolling", "3"),
    _template("lost-child", "Lost child", "A child is looking for their parents. Please see an usher.", "#ffb020", "scrolling", "3"),
    _template("medical", "Medical help", "Is there a nurse or a doctor in the church? Please come to the front.", "#ff5a4f", "scrolling", "3"),
    _template("service-soon", "Service starts soon", "Service starts in {cdtimer}", "#ffffff", "static", "until_token", "cdtimer", 5),
    _template("break", "Break time", "Break. Back in {cdtimer}", "#ffffff", "static", "until_token", "cdtimer", 10),
    _template("phones", "Silence phones", "Please silence your phones.", "#ffffff", "scrolling", "2"),
    _template("welcome", "Welcome visitors", "Welcome! Please fill in a visitor card and meet an usher.", "#9be7a6", "scrolling", "2"),
    _template("offering", "Offering", "Offering time. Thank you for giving with a cheerful heart.", "#ffffff", "static", "3"),
    _template("prayer", "Prayer line", "Prayer is available at the altar. Please come forward.", "#ffffff", "scrolling", "2"),
    _template("announce", "See announcements", "Please see the announcements in your bulletin.", "#ffffff", "scrolling", "2"),
    _template("thanks", "Thank you", "Thank you for worshipping with us. God bless you.", "#ffffff", "static", "3"),
    _template("tithe-timer", "Counting down", "Starting in {cdtimer}", "#ffffff", "static", "until_token", "cdtimer", 3),
]


def now() -> datetime:
    return datetime.now(timezone.utc)


def _stamp(moment: datetime) -> str:
    return moment.isoformat(timespec="milliseconds")


class Alerts:
    def __init__(self, settings: Settings, hub: Hub) -> None:
        self._settings = settings
        self._hub = hub
        self._nursery: dict | None = None
        self._message: dict | None = None

    # ---------------------------------------------------------- templates

    def templates(self) -> list[dict]:
        saved = self._settings.get("alert_templates")
        return [dict(t) for t in (DEFAULT_TEMPLATES if saved is None else saved)]

    def save_templates(self, templates: list[dict]) -> list[dict]:
        self._settings.set("alert_templates", templates)
        return self.templates()

    def find(self, template_id: str) -> dict | None:
        return next((t for t in self.templates() if t["id"] == template_id), None)

    # ---------------------------------------------------------- showing

    def state(self) -> dict:
        """What is on screen now. An alert that has run its course is gone."""
        moment = now()
        nursery, message = self._nursery, self._message
        if nursery and nursery["expires_at"] and datetime.fromisoformat(nursery["expires_at"]) <= moment:
            nursery = self._nursery = None
        if message and message["count"] == "until_token" and message["end"] and datetime.fromisoformat(message["end"]) <= moment:
            message = self._message = None
        return {"type": "alerts", "nursery": nursery, "message": message}

    def _publish(self) -> dict:
        state = self.state()
        self._hub.publish(state)
        return state

    def show_nursery(self, text: str) -> dict:
        get = self._settings.get
        if not get("alert_nursery_enabled"):
            raise ValueError("The nursery alert is turned off in Options > Alerts.")
        after = int(get("alert_nursery_remove_after"))
        self._nursery = {
            "text": text.strip(),
            "color": get("alert_nursery_color"),
            "opacity": get("alert_nursery_opacity"),
            "location": get("alert_nursery_location"),
            "size": get("alert_message_size"),
            "expires_at": _stamp(now() + timedelta(seconds=after)) if after > 0 else None,
        }
        return self._publish()

    def clear_nursery(self) -> dict:
        self._nursery = None
        return self._publish()

    def show_message(self, template: dict, minutes: int | None = None) -> dict:
        get = self._settings.get
        if not get("alert_message_enabled"):
            raise ValueError("Message alerts are turned off in Options > Alerts.")
        token = template.get("token") or "cdtimer"
        timed = "{" + token + "}" in template["text"]
        count = template["count"] if template["count"] in COUNTS else "2"
        if count == "until_token" and not timed:
            count = "until_removed"  # nothing to wait for, so it stays until it is removed
        end = None
        if timed:
            end = _stamp(now() + timedelta(minutes=minutes or template.get("minutes") or 5))
        self._message = {
            "id": uuid.uuid4().hex,
            "text": template["text"],
            "font": template.get("font", "Noto Sans"),
            "color": template.get("color", "#ffffff"),
            "bold": template.get("bold", True),
            "italic": template.get("italic", False),
            "underline": template.get("underline", False),
            "shadow": template.get("shadow", True),
            "outline": template.get("outline", False),
            "method": template.get("method", "scrolling"),
            "align": template.get("align", "center"),
            "count": count,
            "token": token,
            "end": end,
            "bg": get("alert_message_color"),
            "opacity": get("alert_message_opacity"),
            "location": get("alert_message_location"),
            "speed": get("alert_message_speed"),
            "size": get("alert_message_size"),
        }
        return self._publish()

    def clear_message(self, instance: str | None = None) -> dict:
        """Take the message away. With `instance`, only if it is still that one."""
        if instance is None or (self._message and self._message["id"] == instance):
            self._message = None
        return self._publish()

    def clear(self) -> dict:
        self._nursery = self._message = None
        return self._publish()


def simple_template(text: str, method: str = "scrolling", count: str = "2", **style: Any) -> dict:
    """An alert made on the spot, without saving a template."""
    return {**_template("simple", "Message", text, method=method, count=count), **style}
