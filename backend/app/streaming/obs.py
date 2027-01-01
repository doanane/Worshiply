"""Control OBS Studio from Worshiply, through the WebSocket server that OBS has built in (OBS 28 and later).

Worshiply connects only when asked (a window is open, a button is pressed, or the live screen
changes with automatic scenes on), does one thing and disconnects. Nothing is kept running."""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import re
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

from websockets.exceptions import ConnectionClosed, InvalidHandshake, WebSocketException
from websockets.sync.client import connect

log = logging.getLogger(__name__)

TIMEOUT = 3.0  # seconds to wait for OBS to answer
DEFAULT_ADDRESS = "localhost:4455"
HOW_TO = "In OBS choose Tools, WebSocket Server Settings, tick Enable WebSocket Server, then set the password here."

# What is on the live screen, in the words of the three scene boxes.
SONG, SCRIPTURE, MEDIA = "song", "scripture", "media"
_PASSAGE = re.compile(r"^.+ \d+(:\d+(-\d+)?)? \([A-Za-z0-9-]+\)$")  # "John 3:16 (KJV)", how a shown passage is titled


class ObsError(Exception):
    """What went wrong, in words for the person at the laptop."""


def kind_of(state: dict) -> str | None:
    """Which scene box a live screen belongs to, or None when it shows nothing that picks a scene."""
    if state.get("black") or state.get("logo") or state.get("countdown_end"):
        return None
    if state.get("media"):
        return MEDIA
    if not state.get("song_id") or state.get("clear"):
        return None
    return SCRIPTURE if _PASSAGE.match(state.get("title") or "") else SONG


def _answer(password: str, salt: str, challenge: str) -> str:
    secret = base64.b64encode(hashlib.sha256((password + salt).encode()).digest()).decode()
    return base64.b64encode(hashlib.sha256((secret + challenge).encode()).digest()).decode()


def split_address(address: str) -> tuple[str, int]:
    host, _, port = (address.strip() or DEFAULT_ADDRESS).rpartition(":")
    if not host:
        host, port = port, "4455"
    return host, int(port) if port.isdigit() else 4455


class Session:
    """One conversation with OBS: connect, say who we are, ask, hang up."""

    def __init__(self, address: str, password: str) -> None:
        host, port = split_address(address)
        try:
            self._ws = connect(
                f"ws://{host}:{port}", subprotocols=["obswebsocket.json"], open_timeout=TIMEOUT, close_timeout=1, max_size=2**22, legacy=True
            )
            self._identify(password)
        except ObsError:
            self.close()
            raise
        except ConnectionClosed as error:
            code = error.rcvd.code if error.rcvd else 0
            raise ObsError("The password is wrong." if code == 4009 else "OBS closed the connection.") from error
        except (OSError, TimeoutError, InvalidHandshake) as error:
            raise ObsError(f"OBS does not answer at {host}:{port}. Is OBS open? {HOW_TO}") from error
        except WebSocketException as error:
            raise ObsError("OBS could not be reached.") from error

    def _read(self) -> dict:
        return json.loads(self._ws.recv(timeout=TIMEOUT))

    def _identify(self, password: str) -> None:
        hello = self._read()
        if hello.get("op") != 0:
            raise ObsError("That is not OBS.")
        identify: dict = {"rpcVersion": 1, "eventSubscriptions": 0}
        needs = hello["d"].get("authentication")
        if needs:
            if not password:
                raise ObsError("OBS asks for a password. Type it here.")
            identify["authentication"] = _answer(password, needs["salt"], needs["challenge"])
        self._ws.send(json.dumps({"op": 1, "d": identify}))
        if self._read().get("op") != 2:
            raise ObsError("OBS did not accept the connection.")
        self.version = hello["d"].get("obsStudioVersion") or hello["d"].get("obsWebSocketVersion", "")

    def ask(self, kind: str, data: dict | None = None) -> dict:
        number = uuid.uuid4().hex
        self._ws.send(json.dumps({"op": 6, "d": {"requestType": kind, "requestId": number, **({"requestData": data} if data else {})}}))
        while True:
            reply = self._read()
            if reply.get("op") == 7 and reply["d"].get("requestId") == number:
                break
        status = reply["d"]["requestStatus"]
        if not status["result"]:
            raise ObsError(status.get("comment") or f"OBS refused {kind}.")
        return reply["d"].get("responseData") or {}

    def close(self) -> None:
        try:
            self._ws.close()
        except (AttributeError, OSError, WebSocketException):
            pass

    def __enter__(self) -> "Session":
        return self

    def __exit__(self, *_) -> None:
        self.close()


class Obs:
    """OBS as the settings describe it. Every method answers in plain words and never raises."""

    def __init__(self, settings) -> None:
        self._settings = settings
        self._lock = threading.Lock()
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="obs-scenes")  # one at a time, in order
        self._last_kind: str | None = None

    def _open(self) -> Session:
        return Session(self._settings.get("obs_address") or DEFAULT_ADDRESS, self._settings.get("obs_password") or "")

    def _do(self, work):
        """Run `work(session)`; the answer, or {"error": words} when OBS cannot do it."""
        with self._lock:
            try:
                with self._open() as session:
                    return work(session)
            except ObsError as error:
                return {"error": str(error)}

    # ------------------------------------------------------------- reading

    def status(self) -> dict:
        def read(session: Session) -> dict:
            scenes = session.ask("GetSceneList")
            stream = session.ask("GetStreamStatus")
            record = session.ask("GetRecordStatus")
            return {
                "connected": True,
                "version": session.version,
                "scenes": [s["sceneName"] for s in reversed(scenes.get("scenes", []))],
                "scene": scenes.get("currentProgramSceneName", ""),
                "streaming": bool(stream.get("outputActive")),
                "recording": bool(record.get("outputActive")),
            }

        found = self._do(read)
        return found if found.get("connected") else {"connected": False, "error": found.get("error", "")}

    # -------------------------------------------------------------- acting

    def _command(self, kind: str, data: dict | None = None) -> dict:
        found = self._do(lambda session: session.ask(kind, data))
        return {"ok": "error" not in found, **({"error": found["error"]} if "error" in found else {})}

    def set_streaming(self, on: bool) -> dict:
        current = self.status()
        if not current["connected"]:
            return {"ok": False, "error": current["error"]}
        if current["streaming"] == on:
            return {"ok": True}  # already so: a second press changes nothing
        return self._command("StartStream" if on else "StopStream")

    def set_recording(self, on: bool) -> dict:
        current = self.status()
        if not current["connected"]:
            return {"ok": False, "error": current["error"]}
        if current["recording"] == on:
            return {"ok": True}
        return self._command("StartRecord" if on else "StopRecord")

    def set_scene(self, name: str) -> dict:
        return self._command("SetCurrentProgramScene", {"sceneName": name})

    def add_browser_source(self, name: str, url: str) -> dict:
        """A Browser source in the scene that is on now, 1920 by 1080, showing `url`."""

        def make(session: Session) -> dict:
            scene = session.ask("GetSceneList").get("currentProgramSceneName", "")
            names = {i["inputName"] for i in session.ask("GetInputList").get("inputs", [])}
            if name in names:
                return {"error": f"OBS already has a source called {name}."}
            session.ask(
                "CreateInput",
                {
                    "sceneName": scene, "inputName": name, "inputKind": "browser_source", "sceneItemEnabled": True,
                    "inputSettings": {"url": url, "width": 1920, "height": 1080, "fps": 30, "reroute_audio": True},
                },
            )
            return {"scene": scene}

        found = self._do(make)
        return {"ok": "error" not in found, **found}

    # ------------------------------------------------------ automatic scenes

    def on_live(self, state: dict) -> None:
        """The live screen changed. With automatic scenes on, OBS goes to the scene chosen for what is shown."""
        if not self._settings.get("obs_auto"):
            return
        kind = kind_of(state)
        if kind is None or kind == self._last_kind:
            return  # nothing that picks a scene, or the same kind of thing as just now
        scene = self._settings.get(f"obs_scene_{kind}")
        if not scene:
            return
        self._last_kind = kind
        self._worker.submit(self._switch, scene)

    def _switch(self, scene: str) -> None:
        answer = self.set_scene(scene)
        if not answer["ok"]:
            self._last_kind = None  # try again at the next change
            log.warning("OBS scene %r not set: %s", scene, answer.get("error"))
