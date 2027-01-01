import io
import zipfile

from app.api import sermons as api
from app.assistant import Assistant
from tests.test_bible import FILE, with_bible  # noqa: F401


def say(client, text, **extra):
    answer = client.post("/api/sermon/words", json={"text": text, **extra})
    assert answer.status_code == 200, answer.text
    return answer.json()


def test_words_are_kept_in_one_sermon_and_places_are_named(with_bible):
    client = with_bible
    assert client.get("/api/sermon").json() is None
    say(client, "Good morning church. Turn with me to John chapter 3 verse 16.")
    say(client, "As David said, the Lord is my shepherd, I shall not want.")
    sermon = client.get("/api/sermon").json()
    assert len(sermon["lines"]) == 2 and sermon["words"] > 15
    assert [p["reference"] for p in sermon["mentioned"]] == ["John 3:16"]
    assert any("Psalm 23:1" in p["reference"] for p in sermon["quoted"])


def test_a_new_sermon_starts_empty_and_old_ones_stay(client):
    say(client, "The first sermon words")
    first = client.get("/api/sermon").json()["id"]
    second = client.post("/api/sermon/new").json()
    assert second["id"] != first and second["lines"] == []
    say(client, "More words")
    assert client.get("/api/sermon").json()["id"] == second["id"]
    assert {s["id"] for s in client.get("/api/sermons").json()} == {first, second["id"]}


def test_recording_can_be_turned_off(client):
    client.patch("/api/settings", json={"sermon_record": False})
    assert say(client, "Nothing kept")["kept"] is False
    assert client.get("/api/sermon").json() is None


def test_notes_are_written_by_the_assistant_as_the_words_come(client, monkeypatch):
    monkeypatch.setattr(api, "NOTES_EVERY_WORDS", 10)
    calls = []

    def write(self, system, prompt, limit=1500):
        calls.append(prompt)
        return "Main message\nGod is love."

    monkeypatch.setattr(Assistant, "write", write)
    monkeypatch.setattr(Assistant, "ready", property(lambda self: True))
    monkeypatch.setattr(api.threading, "Thread", lambda target, args, daemon: type("T", (), {"start": lambda self: target(*args)})())
    say(client, "God is love and he loves us all so much that he gave his only son to save us")
    sermon = client.get("/api/sermon").json()
    assert sermon["notes"].startswith("Main message")
    assert "Transcript:" in calls[0] and sermon["writing"] is False


def test_a_sermon_can_be_saved_as_text_and_as_word(client):
    say(client, "Turn to John 3:16 today")
    sermon_id = client.get("/api/sermon").json()["id"]
    text = client.get(f"/api/sermons/{sermon_id}/export?format=txt")
    assert "WHAT WAS SAID" in text.text and "Turn to John 3:16 today" in text.text
    word = client.get(f"/api/sermons/{sermon_id}/export?format=docx")
    with zipfile.ZipFile(io.BytesIO(word.content)) as archive:
        assert "Turn to John 3:16 today" in archive.read("word/document.xml").decode()


def test_renaming_and_deleting(client):
    say(client, "Some words")
    sermon_id = client.get("/api/sermon").json()["id"]
    assert client.patch(f"/api/sermons/{sermon_id}", json={"title": "Grace"}).json()["title"] == "Grace"
    assert client.delete(f"/api/sermons/{sermon_id}").status_code == 204
    assert client.get(f"/api/sermons/{sermon_id}").status_code == 404
    assert client.get("/api/sermons/not-an-id").status_code == 404


def test_a_new_sermon_made_in_the_same_second_is_the_one_that_goes_on(client, monkeypatch):
    from app.library import sermons

    moment = sermons._now()
    monkeypatch.setattr(sermons, "_now", lambda: moment)  # every time stamp in the same second
    for _ in range(5):
        first = client.post("/api/sermon/new").json()
        second = client.post("/api/sermon/new").json()
        assert client.get("/api/sermon").json()["id"] == second["id"] != first["id"]
