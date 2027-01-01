"""Other lyrics websites: the song is named exactly first, the first words win, a miss is remembered."""

import json

from app.listening.lyric_sources import LyricSources, has_title, lrc_words
from app.listening.online import OnlineFinder

DEEZER = json.dumps(
    {
        "data": [
            {"title": "Oceans (Where Feet May Fail)", "artist": {"name": "Hillsong United"}},
            {"title": "Salvation & Glory (Live)", "artist": {"name": "Hillsong United"}},
        ]
    }
)
VERSES = "Line one<br>Line two<br>Line three<br>Line four<br>Line five"
MANIA = f'<div class="lyrics-body">{VERSES}</div>'
PAROLES = f'<article class="lyrics" aria-label="x"><h2 class="a">Paroles</h2><div>{VERSES}</div></article>'


def fetch_with(pages: dict[str, str], seen: list[str] | None = None):
    def fetch(url: str) -> str:
        if seen is not None:
            seen.append(url)
        for start, answer in pages.items():
            if url.startswith(start):
                if isinstance(answer, Exception):
                    raise answer
                return answer
        raise OSError("404")

    return fetch


def sources(pages, **kw):
    return LyricSources(fetch=fetch_with({"https://api.deezer.com": DEEZER, **pages}), **kw)


def test_the_title_in_full_is_found_from_the_typed_words():
    found = sources({"https://www.lyricsmania.com/oceans_lyrics_hillsong_united.html": MANIA}).find(
        "oceans where feet may fail hillsong united"
    )
    assert [(s["title"], s["artist"], s["source"]) for s in found] == [("Oceans", "Hillsong United", "LyricsMania")]
    assert found[0]["lyrics"].startswith("Line one\nLine two")


def test_another_song_by_the_same_singer_is_not_taken_for_it():
    found = sources({"https://www.lyricsmania.com": MANIA, "https://www.paroles.net": PAROLES}).find("glory hillsong united")
    assert found == []


def test_a_refusing_source_is_skipped_and_the_next_one_answers():
    found = sources(
        {"https://www.lyricsmania.com": OSError("403"), "https://www.paroles.net/hillsong-united/paroles-oceans": PAROLES}
    ).find("oceans hillsong united")
    assert found[0]["source"] == "Paroles.net"


def test_a_page_with_no_lyrics_is_not_a_song():
    found = sources({"https://www.lyricsmania.com": "<html>Not here</html>"}).find("oceans hillsong united")
    assert found == []


def test_a_miss_is_not_asked_again_until_six_hours_have_passed():
    seen: list[str] = []
    now = [0.0]
    finder = LyricSources(fetch=fetch_with({"https://api.deezer.com": DEEZER}, seen), clock=lambda: now[0])
    finder.find("oceans hillsong united")
    first = len(seen)
    finder.find("oceans hillsong united")
    assert len([u for u in seen[first:] if "deezer" not in u]) == 0
    now[0] = 6 * 3600 + 1
    finder.find("oceans hillsong united")
    assert len([u for u in seen[first:] if "deezer" not in u]) > 0


def test_a_source_can_be_turned_off():
    seen: list[str] = []
    finder = LyricSources(
        fetch=fetch_with({"https://api.deezer.com": DEEZER, "https://www.lyricsmania.com": MANIA}, seen),
        disabled="lyricsmania, netease, parolesnet",
    )
    assert finder.find("oceans hillsong united") == []
    assert not [u for u in seen if "lyricsmania" in u]


def test_netease_lyrics_lose_their_times_and_credits():
    lrc = "[ti:Oceans]\n[00:01.00]作词 : Someone\n[00:02.50]Line one\n[00:09.00]Line two\n"
    assert lrc_words(lrc) == "Line one\nLine two"


def test_netease_is_read_from_its_search_and_lyric_services():
    search = json.dumps({"result": {"songs": [{"id": 7, "name": "Oceans", "artists": [{"name": "Hillsong United"}]}]}})
    lyric = json.dumps({"lrc": {"lyric": "\n".join(f"[00:0{i}.00]Words {i}" for i in range(6))}})
    found = sources({"https://music.163.com/api/search": search, "https://music.163.com/api/song/lyric?id=7": lyric}).find(
        "oceans hillsong united"
    )
    assert found[0]["source"] == "NetEase"
    assert found[0]["lyrics"].splitlines()[0] == "Words 0"


def test_has_title_tells_a_named_song_from_another_by_the_singer():
    assert has_title("the glory uche agu", [{"title": "The Glory (Live)"}])
    assert not has_title("the glory uche agu", [{"title": "Salvation & Glory (Live)"}])


def test_the_online_search_tries_the_other_websites_only_when_the_title_is_missing():
    asked: list[str] = []

    class Other:
        def find(self, text):
            asked.append(text)
            return [{"source": "LyricsMania", "title": "Oceans", "artist": "Hillsong United", "lyrics": VERSES, "synced": "", "verified": True}]

    online = OnlineFinder(lambda url, params: [], pause=lambda _: None, lyric_sources=Other())
    result = online.search("oceans hillsong united", everything=True)
    assert asked == ["oceans hillsong united"]
    assert result["results"][0]["title"] == "Oceans"


def test_lyrics_ovh_answers_when_the_others_do_not_have_the_song():
    ovh = json.dumps({"lyrics": "Line one\r\n\r\nLine two\nLine three\nLine four\nLine five"})
    found = sources({"https://api.lyrics.ovh/v1/Hillsong%20United/Oceans": ovh}).find("oceans hillsong united")
    assert found[0]["source"] == "Lyrics.ovh" and found[0]["lyrics"].startswith("Line one\nLine two")
