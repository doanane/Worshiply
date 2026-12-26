"""Sermon notes: kept while Worshiply listens, written up by the AI, saved as a document."""

import threading

from fastapi import HTTPException, Response
from pydantic import BaseModel, Field

from app.api import operator_router
from app.assistant import AssistantError
from app.library.sermons import SermonNotFound, Sermons, find_places, words_in
from app.services import Services, ServicesDep

router = operator_router()

NOTES_EVERY_WORDS = 120  # new words needed before the notes are brought up to date
NOTES_EVERY_SECONDS = 75
WRITER = (
    "You write notes for a church sermon from an automatic transcript. The transcript may have "
    "misheard words, so use only what is clearly said and never add anything that was not said. "
    "Write plain text, no markdown, no asterisks. Use these headings on their own lines: "
    "Main message (one or two sentences), Key points (a numbered list, each one short sentence), "
    "Bible places (as named by the speaker), and Call to action (only if there was one). "
    "Answer in the language of the sermon. When earlier notes are given, return the complete "
    "updated notes, keeping what is still right."
)


class Words(BaseModel):
    text: str = Field(default="", max_length=4000)
    sermon_id: str | None = Field(default=None, max_length=40)


class Title(BaseModel):
    title: str = Field(min_length=1, max_length=120)


def _view(s: Services, sermon: dict) -> dict:
    return {**sermon, "words": sum(words_in(line["text"]) for line in sermon["lines"]), "writing": sermon["id"] in s.sermon_writing, "ai": s.assistant.ready and bool(s.settings.get("sermon_ai"))}


def _get(s: Services, sermon_id: str) -> dict:
    try:
        return s.sermons.get(sermon_id)
    except SermonNotFound:
        raise HTTPException(404, "That sermon is no longer saved.")


def _finder(s: Services):
    version = "kjv"

    def lookup(q: str):
        return s.bible.lookup(q, version) if s.bible.versions() else None

    def quote(text: str):
        return s.bible.quote(text, version) if s.bible.versions() else []

    return lambda text: find_places(text, lookup, quote)


def write_notes(s: Services, sermon_id: str) -> None:
    """Write (or bring up to date) the notes of a sermon from what was said. Runs in a thread."""
    if sermon_id in s.sermon_writing:
        return
    s.sermon_writing.add(sermon_id)
    s.hub.publish({"type": "sermon"})
    try:
        sermon = s.sermons.get(sermon_id)
        total = sum(words_in(line["text"]) for line in sermon["lines"])
        said = s.sermons.transcript(sermon)
        # Earlier notes and only the newest part of what was said, so a long sermon stays small.
        prompt = (f"Earlier notes:\n{sermon['notes']}\n\n" if sermon["notes"] else "") + f"Transcript:\n{said[-9000:]}"
        notes = s.assistant.write(WRITER, prompt)
        if notes:
            s.sermons.set_notes(sermon_id, notes, total)
    except (AssistantError, SermonNotFound):
        pass  # the transcript is kept; the notes are tried again with the next words
    finally:
        s.sermon_writing.discard(sermon_id)
        s.hub.publish({"type": "sermon"})


def _maybe_write(s: Services, sermon: dict) -> None:
    if not (s.settings.get("sermon_ai") and s.assistant.ready) or sermon["id"] in s.sermon_writing:
        return
    total = sum(words_in(line["text"]) for line in sermon["lines"])
    if total - sermon["notes_words"] < NOTES_EVERY_WORDS:
        return
    from datetime import UTC, datetime

    if sermon["notes_at"]:
        last = datetime.strptime(sermon["notes_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        if (datetime.now(UTC) - last).total_seconds() < NOTES_EVERY_SECONDS:
            return
    threading.Thread(target=write_notes, args=(s, sermon["id"]), daemon=True).start()


@router.post("/sermon/words")
def add_words(body: Words, s: ServicesDep):
    """What was just said. Called by the page that is listening; the notes follow by themselves."""
    if not s.settings.get("sermon_record"):
        return {"kept": False}
    try:
        sermon = s.sermons.add_words(body.text, _finder(s), body.sermon_id)
    except SermonNotFound:
        raise HTTPException(404, "That sermon is no longer saved.")
    s.hub.publish({"type": "sermon"})
    _maybe_write(s, sermon)
    return {"kept": True, "id": sermon["id"]}


@router.get("/sermon")
def current(s: ServicesDep):
    sermon = s.sermons.current()
    return _view(s, sermon) if sermon else None


@router.post("/sermon/new", status_code=201)
def new_sermon(s: ServicesDep):
    sermon = s.sermons.create()
    s.hub.publish({"type": "sermon"})
    return _view(s, sermon)


@router.get("/sermons")
def sermons(s: ServicesDep):
    return s.sermons.all()


@router.get("/sermons/{sermon_id}")
def one(sermon_id: str, s: ServicesDep):
    return _view(s, _get(s, sermon_id))


@router.patch("/sermons/{sermon_id}")
def rename(sermon_id: str, body: Title, s: ServicesDep):
    _get(s, sermon_id)
    sermon = s.sermons.rename(sermon_id, body.title)
    s.hub.publish({"type": "sermon"})
    return _view(s, sermon)


@router.delete("/sermons/{sermon_id}", status_code=204)
def forget(sermon_id: str, s: ServicesDep):
    _get(s, sermon_id)
    s.sermons.delete(sermon_id)
    s.hub.publish({"type": "sermon"})


@router.post("/sermons/{sermon_id}/notes", status_code=202)
def write_now(sermon_id: str, s: ServicesDep):
    """Write the notes now, without waiting for the next words."""
    _get(s, sermon_id)
    if not s.assistant.ready:
        raise HTTPException(409, "Add your AI key first (Settings > Integrations).")
    threading.Thread(target=write_notes, args=(s, sermon_id), daemon=True).start()
    return {"writing": True}


@router.get("/sermons/{sermon_id}/export")
def export(sermon_id: str, s: ServicesDep, format: str = "txt"):
    sermon = _get(s, sermon_id)
    name = "".join(c for c in sermon["title"] if c.isalnum() or c in " -_").strip() or "Sermon"
    if format == "docx":
        return Response(
            Sermons.docx_of(sermon),
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f'attachment; filename="{name}.docx"'},
        )
    return Response(
        Sermons.text_of(sermon),
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{name}.txt"'},
    )
