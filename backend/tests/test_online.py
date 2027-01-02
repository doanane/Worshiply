"""Online search, with pretend services. No test touches the internet."""

import io
import urllib.error

import pytest

from app.core.db import _MIGRATIONS, Database
from app.listening import online
from app.listening.online import OnlineFinder, phrase_queries
from tests.conftest import add_song, command

LYRICS = "Golden harvest in the valley\nGather all your people\n\nSing a new morning"
ITEM = {"trackName": "Golden Harvest", "artistName": "Ama", "plainLyrics": LYRICS}


class Services:
    """Pretend LRCLIB, remembering what was asked."""

    def __init__(self, lrclib=None):
        self.lrclib = lrclib if lrclib is not None else {"golden harvest": [ITEM]}
        self.asked: list[str] = []

    def get(self, url, params):
        self.asked.append(params["q"])
        return self.lrclib.get(params["q"].lower(), [])

    def finder(self) -> OnlineFinder:
        return OnlineFinder(self.get, pause=lambda _: None)


def test_typed_title_and_singer():
    services = Services({"golden harvest ama": [ITEM]})
    [result] = services.finder().search("golden harvest ama")["results"]
    assert (result["title"], result["source"]) == ("Golden Harvest", "LRCLIB")
    assert result["confidence"] == "strong"


def test_results_without_words_and_copies_are_dropped():
    copy = {**ITEM, "trackName": "Golden Harvest (Official Video)"}
    empty = {**ITEM, "trackName": "Silent", "plainLyrics": None}
    services = Services({"golden": [ITEM, copy, empty, "junk"]})
    results = services.finder().search("golden")["results"]
    assert [r["title"] for r in results] == ["Golden Harvest"]


def test_equal_matches_keep_the_service_order():
    known = {**ITEM, "trackName": "A Very Well Known Long Title"}
    obscure = {**ITEM, "trackName": "Odd", "artistName": "Other"}
    services = Services({"gather all your": [known, obscure]})
    results = services.finder().search("gather all your")["results"]
    assert [r["title"] for r in results] == ["A Very Well Known Long Title", "Odd"]


def test_heard_words_find_a_song_through_its_title():
    heard = "oh golden harvest in the valley golden harvest gather all your people"
    services = Services()
    results = services.finder().search(heard, heard=True)["results"]
    assert results[0]["title"] == "Golden Harvest"
    assert results[0]["confidence"] == "strong"
    assert services.asked[0] == "golden harvest"  # the repeated phrase first
    assert len(services.asked) == 1  # stops at a strong match


def test_heard_words_drop_unrelated_songs():
    other = {**ITEM, "trackName": "Purple Sky", "plainLyrics": "nothing alike here"}
    services = Services({"purple elephants": [other]})
    answer = services.finder().search("purple elephants", heard=True)
    assert answer["results"] == []


def test_typed_words_from_inside_the_song():
    services = Services()
    answer = services.finder().search("golden harvest in the valley gather")
    assert answer["results"][0]["title"] == "Golden Harvest"


def test_phrase_queries():
    assert phrase_queries("") == []
    assert phrase_queries("the and of") == ["the and of"]
    queries = phrase_queries("way maker you are way maker here working way maker")
    assert queries[0] == "way maker"
    assert len(queries) <= 6


@pytest.mark.parametrize(
    "failure",
    [
        urllib.error.URLError("offline"),
        TimeoutError(),
        urllib.error.HTTPError("u", 429, "busy", {}, io.BytesIO()),
        urllib.error.HTTPError("u", 500, "broken", {}, io.BytesIO()),
    ],
)
def test_network_trouble_is_explained(monkeypatch, failure):
    def fail(*_, **__):
        raise failure

    monkeypatch.setattr(online.urllib.request, "urlopen", fail)
    answer = OnlineFinder(pause=lambda _: None).search("golden harvest")
    assert answer["results"] == []
    assert len(answer["problems"]) == 1
    assert "u" != answer["problems"][0]


# ---- through the app


@pytest.fixture
def services(app):
    pretend = Services()
    app.state.services.online = pretend.finder()
    return pretend


def use(client, **choice) -> dict:
    body = {"title": "Golden Harvest", "artist": "Ama", "lyrics": LYRICS, **choice}
    response = client.post("/api/online/use", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def library(client) -> list[str]:
    return [s["title"] for s in client.get("/api/songs").json()]


def test_show_without_saving(client, services):
    song = use(client, show=True)
    assert song["temporary"] is True
    state = client.get("/api/live").json()
    assert state["temporary"] is True
    assert state["current"]["lines"][0] == "Golden harvest in the valley"
    assert library(client) == []
    assert client.get("/api/search?q=golden").json() == []
    command(client, "next")


def test_save_the_song_that_was_shown(client, services):
    song = use(client, show=True)
    command(client, "next")
    saved = client.post(f"/api/songs/{song['id']}/save").json()
    assert saved["temporary"] is False
    assert library(client) == ["Golden Harvest"]
    assert client.get("/api/search?q=gather all").json()[0]["song_id"] == song["id"]
    state = client.get("/api/live").json()
    assert (state["temporary"], state["slide_index"]) == (False, 1)


def test_saving_twice_makes_one_song(client, services):
    first = use(client, show=True)
    second = use(client, save=True)
    third = use(client, save=True, show=True)
    assert first["id"] == second["id"] == third["id"]
    assert library(client) == ["Golden Harvest"]
    assert third["credit"] == "Found online"


def test_a_different_version_is_a_separate_song(client, services):
    use(client, save=True)
    use(client, save=True, lyrics="Other words entirely")
    assert len(library(client)) == 2


def test_adding_to_a_setlist_saves_the_song(client, services):
    song = use(client)
    setlist = client.post(
        "/api/setlists", json={"name": "S", "service_date": "2026-11-29"}
    ).json()
    client.post(f"/api/setlists/{setlist['id']}/items", json={"song_id": song["id"]})
    assert library(client) == ["Golden Harvest"]


def test_editing_a_temporary_song_saves_it(client, services):
    song = use(client)
    client.put(f"/api/songs/{song['id']}", json={"text": song["text"]})
    assert library(client) == ["Golden Harvest"]


def test_empty_lyrics_refused(client, services):
    response = client.post("/api/online/use", json={"title": "x", "lyrics": "\n\n"})
    assert response.status_code == 422


def test_heard_words_also_search_saved_songs(client, services):
    saved = add_song(client)
    answer = client.post(
        "/api/online/search",
        json={"text": "um yeda wo ase awurade wo ye osoro nyame", "heard": True},
    ).json()
    first = answer["results"][0]
    assert (first["source"], first["song_id"]) == ("Your songs", saved["id"])


@pytest.mark.parametrize(
    "typed",
    ["Aseda", "aseda ama", "yeda wo ase", "um yeda wo ase awurade wo ye osoro"],
)
def test_typed_search_finds_saved_songs_without_internet(client, app, typed):
    def get(url, params):
        raise AssertionError("saved songs must not need the internet")

    app.state.services.online = OnlineFinder(get)
    saved = add_song(
        client,
        "Title: Aseda\nArtist: Ama\n\nYɛda wo ase Awurade\nWo ye ɔsoro Nyame",
    )
    answer = client.post(
        "/api/online/search", json={"text": typed, "source": "saved"}
    ).json()
    assert [r["song_id"] for r in answer["results"]] == [saved["id"]]
    assert answer["problems"] == []


def test_online_source_leaves_saved_songs_out(client, services):
    add_song(client, "Title: Golden Harvest\n\nA different song of our own")
    answer = client.post(
        "/api/online/search", json={"text": "golden harvest", "source": "online"}
    ).json()
    assert all(r["source"] != "Your songs" for r in answer["results"])


def test_audd_is_gone(client):
    assert client.post("/api/listen/recognize", content=b"junk").status_code in (404, 405)
    assert "audd_token" not in client.get("/api/settings").json()
    assert "audd" not in client.get("/api/listen/engines").json()
    answer = client.post("/api/online/search", json={"text": "golden harvest"}).json()
    assert "audd" not in answer


def test_old_database_is_upgraded_and_keeps_songs(tmp_path, monkeypatch):
    monkeypatch.setattr("app.core.db._MIGRATIONS", _MIGRATIONS[:1])
    old = Database(tmp_path / "a.db")
    old.insert(
        "songs",
        title="Kept",
        title_normalized="kept",
        title_compact="kept",
        status="approved",
    )
    old.close()
    monkeypatch.setattr("app.core.db._MIGRATIONS", _MIGRATIONS)
    new = Database(tmp_path / "a.db")
    row = new.query_one("SELECT title, temporary FROM songs")
    assert (row["title"], row["temporary"]) == ("Kept", 0)


def test_one_shared_phrase_does_not_name_a_song():
    from app.library.matching import score_match

    other = "Verse\nI will praise you all my days\nYour mercy is new every morning"
    heard = "way maker miracle worker promise keeper light in the darkness"
    assert score_match(heard, "Another Song", other) < 50
    assert score_match("oh oh yeah yeah oh oh", "Any", other) == 0
    real = "Way maker, miracle worker, promise keeper\nLight in the darkness, my God"
    assert score_match(heard, "Way Maker", real) >= 75


def test_a_failed_request_is_tried_once_more(monkeypatch):
    calls = []

    class Answer:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self, *_):
            return b"[]"

    def flaky(request, timeout=None):
        calls.append(1)
        if len(calls) == 1:
            raise OSError("the connection had just woken up")
        return Answer()

    monkeypatch.setattr(online.urllib.request, "urlopen", flaky)
    assert online._open(online.urllib.request.Request("http://x"), pause=0) == []
    assert len(calls) == 2


def test_two_failures_say_the_internet_could_not_be_reached(monkeypatch):
    def down(request, timeout=None):
        raise OSError("down")

    monkeypatch.setattr(online.urllib.request, "urlopen", down)
    with pytest.raises(online.OnlineError, match="Could not reach the internet"):
        online._open(online.urllib.request.Request("http://x"), pause=0)


def test_asked_for_by_name_a_song_the_gospel_list_lacks_is_still_found(tmp_path):
    from app.library.catalog import Catalog

    file = tmp_path / "gospel.csv"
    file.write_text("title,artist\nOceans,Hillsong United\n", encoding="utf-8")
    item = {"trackName": "Enimnyan Nka Nedin", "artistName": "No Tribe", "plainLyrics": "a line\nb line\nc line\nd line"}
    finder = OnlineFinder(get=lambda url, params: [item], pause=lambda _s: None, catalog=Catalog(file), web=lambda q: [])
    assert finder.search("enimnyan nka nedin no tribe")["results"] == []  # the list decides
    found = finder.search("enimnyan nka nedin no tribe", everything=True)["results"]
    assert [(r["title"], r["artist"]) for r in found] == [("Enimnyan Nka Nedin", "No Tribe")]
