"""More places to look for a song's words when LRCLIB and the gospel sites have nothing.

First Deezer (free, no account) turns the typed words into an exact title and
singer. Then every source below is asked for that song at the same time and the
first one with words wins. A miss is remembered for six hours so asking again
does not call every source again.

Used: NetEase Cloud Music (its open JSON service), LyricsMania and Paroles.net
(their song pages). Not used, on purpose:
  - AZLyrics says on every page that copying its lyrics is prohibited.
  - Genius' terms forbid copying its lyrics by program.
  - Letras and Lyrics.com refuse programs (403, or an empty page).
  - eLyrics does not put the words in the page.
A song from those can be brought in with Import.

LYRICS_DISABLED_SOURCES turns sources off: a comma-separated list of netease,
lyricsmania, parolesnet.
"""

from __future__ import annotations

import json
import os
import re
import time
import unicodedata
import urllib.parse
from collections.abc import Callable
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

from app.library.normalize import normalize
from app.listening.sites import fetch_text, page_text

DEEZER = "https://api.deezer.com/search"
NETEASE = "https://music.163.com/api"
MISS_FOR = 6 * 3600  # seconds a song that was not found is not asked for again
MAX_SONGS = 2  # songs looked up for one search
MIN_LINES = 4  # fewer lines than this is not a song's words
_STOP = frozenset("the a an and of live".split())
_LRC_TAG = re.compile(r"\[\d{1,3}:\d{2}(?:[.:]\d{1,3})?\]")
_LRC_HEAD = re.compile(r"^\[[a-z]{2,8}:.*\]$", re.I)
_CREDIT = re.compile(r"^(作词|作曲|编曲|制作人|混音|lyrics?|music|composer|producer)\s*[:：]", re.I)
_LYRICS_MANIA = re.compile(r'<div class="lyrics-body">(.*?)</div>', re.S)
_PAROLES = re.compile(r'<article class="lyrics".*?</h2>\s*<div>(.*?)</div>', re.S)


def _words(text: str) -> list[str]:
    return [w for w in normalize(text).split() if w not in _STOP]


def _slug(text: str, glue: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return glue.join(re.findall(r"[a-z0-9]+", ascii_text.lower()))


def _tidy_title(title: str) -> str:
    """"The Glory (Live) [feat. X]" → "The Glory"."""
    return re.sub(r"\s*[\(\[].*?[\)\]]", "", title).strip()


def lrc_words(lrc: str) -> str:
    """The sung words of an LRC file: no times, no credits."""
    lines = []
    for raw in lrc.replace("\r", "").split("\n"):
        line = _LRC_TAG.sub("", raw).strip()
        if not line or _LRC_HEAD.match(raw.strip()) or _CREDIT.match(line):
            continue
        lines.append(line)
    return "\n".join(lines)


def _enough(lyrics: str) -> bool:
    return len([l for l in lyrics.split("\n") if l.strip()]) >= MIN_LINES


class LyricSources:
    def __init__(
        self,
        fetch: Callable[[str], str] = fetch_text,
        clock: Callable[[], float] = time.time,
        disabled: str | None = None,
    ) -> None:
        self._fetch = fetch
        self._clock = clock
        off = os.environ.get("LYRICS_DISABLED_SOURCES", "") if disabled is None else disabled
        self._off = {name.strip().lower() for name in off.split(",") if name.strip()}
        self._misses: dict[str, float] = {}
        self._sources: list[tuple[str, Callable[[str, str], str]]] = [
            ("netease", self._netease),
            ("lyricsmania", self._lyricsmania),
            ("parolesnet", self._paroles),
            ("lyricsovh", self._ovh),
        ]

    def find(self, text: str) -> list[dict]:
        """Songs named by `text` whose words some source has (at most MAX_SONGS)."""
        found: list[dict] = []
        for title, artist in self._songs(text)[:MAX_SONGS]:
            song = self._lyrics_of(title, artist)
            if song:
                found.append(song)
        return found

    # ----------------------------------------------------------- which song

    def _songs(self, text: str) -> list[tuple[str, str]]:
        """Exact (title, singer) pairs that Deezer knows for the typed words.

        A song counts only if its title is made of typed words and the typed
        words are all in its title or singer, so another song by the same singer
        is never taken for it.
        """
        typed = set(_words(text))
        if not typed:
            return []
        try:
            answer = json.loads(
                self._fetch(f"{DEEZER}?{urllib.parse.urlencode({'q': text, 'limit': 10})}")
            )
        except (OSError, ValueError):
            return []
        songs: list[tuple[str, str]] = []
        for row in answer.get("data", []) if isinstance(answer, dict) else []:
            try:
                full = row["title"]
                title = _tidy_title(full)
                artist = row["artist"]["name"]
            except (KeyError, TypeError):
                continue
            title_words = set(_words(title))
            if not title_words or not title_words <= typed:
                continue
            if not typed <= set(_words(full)) | set(_words(artist)):
                continue
            if (title, artist) not in songs:
                songs.append((title, artist))
        return songs

    # ----------------------------------------------------- ask every source

    def _lyrics_of(self, title: str, artist: str) -> dict | None:
        key = f"{normalize(title)}|{normalize(artist)}"
        if self._misses.get(key, 0) > self._clock():
            return None
        asked = [(n, f) for n, f in self._sources if n not in self._off]
        pool = ThreadPoolExecutor(max_workers=max(1, len(asked)))
        try:
            pending = {pool.submit(f, title, artist): n for n, f in asked}
            while pending:
                done, _ = wait(pending, return_when=FIRST_COMPLETED)
                for future in done:
                    name = pending.pop(future)
                    try:
                        lyrics = future.result()
                    except (OSError, ValueError, KeyError, TypeError):
                        continue  # a site that is down or refuses is skipped
                    if lyrics and _enough(lyrics):
                        return {
                            "source": name_of(name),
                            "title": title[:200],
                            "artist": artist[:200],
                            "lyrics": lyrics[:20_000],
                            "synced": "",
                            "verified": True,
                        }
        finally:
            pool.shutdown(wait=False, cancel_futures=True)
        self._misses[key] = self._clock() + MISS_FOR
        return None

    # ------------------------------------------------------------ the sources

    def _netease(self, title: str, artist: str) -> str:
        query = urllib.parse.urlencode({"s": f"{title} {artist}", "type": 1, "limit": 10})
        rows = json.loads(self._fetch(f"{NETEASE}/search/get?{query}")).get("result", {}).get("songs", [])
        for row in rows:
            names = " ".join(a.get("name", "") for a in row.get("artists", []))
            if set(_words(title)) != set(_words(row.get("name", ""))):
                continue
            if not set(_words(artist)) <= set(_words(names)):
                continue
            lyric = json.loads(self._fetch(f"{NETEASE}/song/lyric?id={row['id']}&lv=1"))
            words = lrc_words((lyric.get("lrc") or {}).get("lyric") or "")
            if words:
                return words
        return ""

    def _lyricsmania(self, title: str, artist: str) -> str:
        page = self._fetch(f"https://www.lyricsmania.com/{_slug(title, '_')}_lyrics_{_slug(artist, '_')}.html")
        match = _LYRICS_MANIA.search(page)
        return page_text(match.group(1)) if match else ""

    def _ovh(self, title: str, artist: str) -> str:
        quote = urllib.parse.quote
        answer = json.loads(self._fetch(f"https://api.lyrics.ovh/v1/{quote(artist, safe='')}/{quote(title, safe='')}"))
        text = answer.get("lyrics", "") if isinstance(answer, dict) else ""
        return "\n".join(line.rstrip() for line in text.replace("\r", "").split("\n") if line.strip()) if text else ""

    def _paroles(self, title: str, artist: str) -> str:
        page = self._fetch(f"https://www.paroles.net/{_slug(artist, '-')}/paroles-{_slug(title, '-')}")
        match = _PAROLES.search(page)
        return page_text(match.group(1)) if match else ""


def has_title(text: str, songs: list[dict]) -> bool:
    """Is one of these songs named by the typed words (its title made of them)?"""
    typed = set(_words(text))
    return any(
        (words := set(_words(_tidy_title(s["title"])))) and words <= typed for s in songs
    )


def name_of(key: str) -> str:
    return {"netease": "NetEase", "lyricsmania": "LyricsMania", "parolesnet": "Paroles.net", "lyricsovh": "Lyrics.ovh"}.get(key, key)
