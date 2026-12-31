"""The public-domain Bibles that come with the app, and looking for a church's own Bibles."""

import gzip
import json
from pathlib import Path

import pytest

from app.library import bible_find
from app.library.bible import Bible
from app.library.bible_find import Finder

LIBRARY = Path(__file__).resolve().parents[2] / "data" / "library"
FILE = LIBRARY / "bible.json.gz"
SHIPPED = LIBRARY / "bibles"


@pytest.fixture
def bible(tmp_path):
    return Bible(FILE, tmp_path / "bibles", SHIPPED)


def test_the_public_domain_bibles_are_listed_after_the_two_built_in(bible):
    shorts = [v["short"] for v in bible.versions()]
    assert shorts[:2] == ["KJV", "BBE"]
    assert {"ASV", "DARBY", "YLT", "DRV", "WB"} <= set(shorts)
    assert all(v["copyright"].startswith("Public domain") for v in bible.versions())


def test_a_shipped_bible_opens_and_is_found_in_a_search(bible):
    found = bible.lookup("John 3:16", "asv")
    assert found and "God so loved the world" in found["verses"][0]["text"]
    assert "first-born" in bible.lookup("Colossians 1:15", "ylt")["verses"][0]["text"].lower()


def test_a_shipped_bible_cannot_be_removed_and_stays_listed(bible):
    with pytest.raises(LookupError):
        bible.remove("asv")
    assert "asv" in {v["id"] for v in bible.versions()}


def test_no_licensed_bible_is_shipped():
    shipped = {p.name.split(".")[0] for p in SHIPPED.glob("*.json.gz")}
    assert shipped == {"asv", "darby", "ylt", "drv", "wb"}
    for meta in SHIPPED.glob("*.meta.json"):
        assert json.loads(meta.read_text(encoding="utf-8"))["copyright"].startswith("Public domain")


def test_a_damaged_summary_does_not_hide_the_others(tmp_path):
    folder = tmp_path / "shipped"
    folder.mkdir()
    (folder / "bad.meta.json").write_text("{not json", encoding="utf-8")
    for name in ("asv.json.gz", "asv.meta.json"):
        (folder / name).write_bytes((SHIPPED / name).read_bytes())
    assert [v["id"] for v in Bible(FILE, None, folder).versions()][-1] == "asv"


def test_the_usual_places_include_the_easyworship_program_folder(tmp_path, monkeypatch):
    shared = tmp_path / "ProgramData"
    (shared / "Softouch" / "EasyWorship.v7" / "Plugins" / "Bibles").mkdir(parents=True)
    monkeypatch.setenv("PROGRAMDATA", str(shared))
    monkeypatch.setenv("PUBLIC", str(tmp_path / "nobody"))
    assert shared / "Softouch" in bible_find.places(tmp_path / "home")


def test_a_chosen_folder_is_looked_through(app, client, tmp_path):
    class Spy(Finder):
        asked = None

        def start(self, roots=None, wait=False):
            Spy.asked = roots
            return True

    app.state.services.bible_finder = Spy(app.state.services.bible)
    folder = tmp_path / "usb"
    folder.mkdir()
    assert client.post("/api/bible/find", json={"folder": str(folder)}).status_code == 202
    assert Spy.asked == [folder]
    assert client.post("/api/bible/find", json={"folder": str(tmp_path / "missing")}).status_code == 400
    client.post("/api/bible/find")
    assert Spy.asked is None  # no folder: the usual places
