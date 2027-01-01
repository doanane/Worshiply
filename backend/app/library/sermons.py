"""Sermon notes: what the pastor said, the Bible places named, and notes written from it.

Each sermon is one small JSON file in the data folder, so a power cut loses at most the last
few words, and an old sermon can be opened, copied or saved as a document."""

from __future__ import annotations

import io
import json
import re
import threading
import time
import uuid
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from xml.sax.saxutils import escape

from app.library.spoken import spoken_reference

ACTIVE_FOR = 3 * 3600  # a sermon that has had words in the last three hours is still going
WINDOW = 14  # words looked at together for a named place
MAX_LINE = 2000


def _now() -> datetime:
    return datetime.now(UTC)


def _stamp(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def words_in(text: str) -> int:
    return len(text.split())


class SermonNotFound(Exception):
    pass


class Sermons:
    def __init__(self, folder: Path) -> None:
        self._folder = folder
        self._lock = threading.RLock()

    # ------------------------------------------------------------------ files

    def _path(self, sermon_id: str) -> Path:
        if not re.fullmatch(r"[0-9a-f]{32}", sermon_id):
            raise SermonNotFound(sermon_id)
        return self._folder / f"{sermon_id}.json"

    def get(self, sermon_id: str) -> dict:
        path = self._path(sermon_id)
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise SermonNotFound(sermon_id) from None

    def _write(self, sermon: dict) -> None:
        self._folder.mkdir(parents=True, exist_ok=True)
        path = self._path(sermon["id"])
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(sermon, ensure_ascii=False), encoding="utf-8")
        temp.replace(path)

    def all(self) -> list[dict]:
        """Every sermon, newest first, without its words."""
        found = []
        for path in self._folder.glob("*.json") if self._folder.exists() else []:
            try:
                sermon = json.loads(path.read_text(encoding="utf-8"))
                written = (sermon.get("touched", 0), path.stat().st_mtime_ns)
            except (OSError, ValueError):
                continue
            found.append((self.summary(sermon), written))
        # The times are kept to the second. Two sermons touched in the same second are told apart by
        # the finer time kept with each, so "New sermon" is always the one that goes on.
        found.sort(key=lambda item: (item[0]["updated"], item[1]), reverse=True)
        return [summary for summary, _ in found]

    @staticmethod
    def summary(sermon: dict) -> dict:
        return {
            "id": sermon["id"],
            "title": sermon["title"],
            "started": sermon["started"],
            "updated": sermon["updated"],
            "words": sum(words_in(line["text"]) for line in sermon["lines"]),
        }

    # ---------------------------------------------------------------- sermons

    def create(self, title: str = "") -> dict:
        with self._lock:
            moment = _now()
            sermon = {
                "id": uuid.uuid4().hex,
                "title": title.strip() or "Sermon of " + moment.astimezone().strftime("%d %B %Y"),
                "started": _stamp(moment),
                "updated": _stamp(moment),
                "touched": time.time_ns(),
                "lines": [],
                "mentioned": [],
                "quoted": [],
                "notes": "",
                "notes_at": None,
                "notes_words": 0,
            }
            self._write(sermon)
            return sermon

    def current(self, create: bool = False) -> dict | None:
        """The sermon that is going on: the newest one with words in the last few hours."""
        with self._lock:
            newest = self.all()[:1]
            if newest:
                last = datetime.strptime(newest[0]["updated"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
                if (_now() - last).total_seconds() < ACTIVE_FOR:
                    return self.get(newest[0]["id"])
            return self.create() if create else None

    def rename(self, sermon_id: str, title: str) -> dict:
        with self._lock:
            sermon = self.get(sermon_id)
            sermon["title"] = title.strip() or sermon["title"]
            self._write(sermon)
            return sermon

    def delete(self, sermon_id: str) -> None:
        with self._lock:
            self.get(sermon_id)
            self._path(sermon_id).unlink(missing_ok=True)

    def add_words(self, text: str, find: "Finder", sermon_id: str | None = None) -> dict:
        """Add what was just said. `find` names the Bible places in it."""
        text = " ".join(text.split())[:MAX_LINE]
        with self._lock:
            sermon = self.get(sermon_id) if sermon_id else self.current(create=True)
            if text:
                moment = _now()
                sermon["lines"].append({"at": _stamp(moment), "text": text})
                sermon["updated"] = _stamp(moment)
                sermon["touched"] = time.time_ns()
                mentioned, quoted = find(text)
                known = {p["reference"] for p in sermon["mentioned"]}
                sermon["mentioned"] += [p for p in mentioned if p["reference"] not in known]
                known = {p["reference"] for p in sermon["mentioned"] + sermon["quoted"]}
                sermon["quoted"] += [p for p in quoted if p["reference"] not in known]
                self._write(sermon)
            return sermon

    def set_notes(self, sermon_id: str, notes: str, upto_words: int) -> dict:
        with self._lock:
            sermon = self.get(sermon_id)
            sermon["notes"] = notes.strip()
            sermon["notes_at"] = _stamp(_now())
            sermon["notes_words"] = upto_words
            self._write(sermon)
            return sermon

    # ---------------------------------------------------------------- reading

    @staticmethod
    def transcript(sermon: dict) -> str:
        return "\n".join(line["text"] for line in sermon["lines"])

    @staticmethod
    def text_of(sermon: dict) -> str:
        """The whole sermon as plain text: for Copy, Save as text and handing to an AI."""
        local = lambda s: datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC).astimezone()
        parts = [sermon["title"], local(sermon["started"]).strftime("%A %d %B %Y, %H:%M")]
        if sermon["notes"]:
            parts += ["", "NOTES", sermon["notes"]]
        if sermon["mentioned"]:
            parts += ["", "SCRIPTURES MENTIONED", *[p["reference"] for p in sermon["mentioned"]]]
        if sermon["quoted"]:
            parts += ["", "READ OR QUOTED, PLEASE CHECK", *[p["reference"] for p in sermon["quoted"]]]
        parts += ["", "WHAT WAS SAID"]
        for line in sermon["lines"]:
            parts.append(f"{local(line['at']).strftime('%H:%M')}  {line['text']}")
        return "\n".join(parts) + "\n"

    @staticmethod
    def docx_of(sermon: dict) -> bytes:
        """The same, as a Word document (written by hand: a zip of three small files)."""
        paragraphs = []
        for number, line in enumerate(Sermons.text_of(sermon).split("\n")):
            if not line:
                paragraphs.append("<w:p/>")
                continue
            heading = number == 0 or line.isupper()
            run = f'<w:r><w:rPr>{"<w:b/><w:sz w:val=\"28\"/>" if heading else ""}</w:rPr><w:t xml:space="preserve">{escape(line)}</w:t></w:r>'
            paragraphs.append(f"<w:p>{run}</w:p>")
        body = "".join(paragraphs)
        document = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            f"<w:body>{body}</w:body></w:document>"
        )
        content_types = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>"
        )
        rels = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            "</Relationships>"
        )
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("[Content_Types].xml", content_types)
            archive.writestr("_rels/.rels", rels)
            archive.writestr("word/document.xml", document)
        return buffer.getvalue()


# A function that names the Bible places in some words: (mentioned, quoted), each a list of
# {"reference", "q"}.
from collections.abc import Callable  # noqa: E402

Finder = Callable[[str], tuple[list[dict], list[dict]]]


def find_places(text: str, lookup: Callable[[str], dict | None], quote: Callable[[str], list[dict]]) -> tuple[list[dict], list[dict]]:
    """Places named in `text` ("John three sixteen"), and verses that were quoted without a name."""
    words = text.split()
    mentioned: list[dict] = []
    seen: set[str] = set()
    step = WINDOW // 2
    for start in range(0, max(1, len(words) - step), step):
        said = spoken_reference(" ".join(words[start : start + WINDOW]))
        if not said:
            continue
        found = lookup(said["q"])
        if not found:
            continue
        if said.get("implied"):
            reference = f"{found['book']} {found['chapter']}"  # only a chapter was named
        else:
            verses = [v["n"] for v in found["verses"] if said["first"] <= v["n"] <= said["last"]]
            if not verses:
                continue
            first, last = verses[0], verses[-1]
            reference = f"{found['book']} {found['chapter']}:{first}" + (f"-{last}" if last > first else "")
        if reference not in seen:
            seen.add(reference)
            mentioned.append({"reference": reference, "q": said["q"]})
    quoted: list[dict] = []
    for start in range(0, max(1, len(words) - 8), 8):
        for match in quote(" ".join(words[start : start + 16]))[:1]:
            if match["reference"] not in seen and match["reference"] not in {q["reference"] for q in quoted}:
                quoted.append({"reference": match["reference"], "q": match["q"]})
    return mentioned, quoted
