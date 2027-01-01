"""OBS control, against a faithful stand-in for OBS's WebSocket server (protocol v5)."""

import base64
import hashlib
import json
import threading
import time

import pytest
from websockets.sync.server import serve

from app.streaming.obs import Obs, kind_of, split_address
from tests.conftest import open_client

SALT, CHALLENGE = "salty", "challenge"


def proof(password: str) -> str:
    secret = base64.b64encode(hashlib.sha256((password + SALT).encode()).digest()).decode()
    return base64.b64encode(hashlib.sha256((secret + CHALLENGE).encode()).digest()).decode()


class FakeObs:
    def __init__(self, password: str = ""):
        self.password = password
        self.scene = "Scene"
        self.scenes = ["Scene", "myscreen"]  # OBS lists the last one first
        self.streaming = self.recording = False
        self.inputs: list[str] = []
        self.log: list[tuple[str, dict]] = []
        self.server = serve(self.handle, "127.0.0.1", 0, subprotocols=["obswebsocket.json"])
        self.address = "127.0.0.1:%d" % self.server.socket.getsockname()[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def stop(self):
        self.server.shutdown()

    def handle(self, ws):
        hello: dict = {"obsWebSocketVersion": "5.5.0", "rpcVersion": 1}
        if self.password:
            hello["authentication"] = {"challenge": CHALLENGE, "salt": SALT}
        ws.send(json.dumps({"op": 0, "d": hello}))
        ident = json.loads(ws.recv())["d"]
        if self.password and ident.get("authentication") != proof(self.password):
            ws.close(4009, "Authentication failed.")
            return
        ws.send(json.dumps({"op": 2, "d": {"negotiatedRpcVersion": 1}}))
        for raw in ws:
            d = json.loads(raw)["d"]
            kind, data = d["requestType"], d.get("requestData") or {}
            self.log.append((kind, data))
            ok, code, comment, out = True, 100, "", {}
            if kind == "GetSceneList":
                out = {"currentProgramSceneName": self.scene, "scenes": [{"sceneName": n} for n in self.scenes]}
            elif kind == "GetStreamStatus":
                out = {"outputActive": self.streaming}
            elif kind == "GetRecordStatus":
                out = {"outputActive": self.recording}
            elif kind in ("StartStream", "StopStream"):
                self.streaming = kind == "StartStream"
            elif kind in ("StartRecord", "StopRecord"):
                self.recording = kind == "StartRecord"
            elif kind == "SetCurrentProgramScene":
                if data["sceneName"] in self.scenes:
                    self.scene = data["sceneName"]
                else:
                    ok, code, comment = False, 600, "No scene was found by that name."
            elif kind == "GetInputList":
                out = {"inputs": [{"inputName": n} for n in self.inputs]}
            elif kind == "CreateInput":
                self.inputs.append(data["inputName"])
            ws.send(json.dumps({"op": 7, "d": {
                "requestType": kind, "requestId": d["requestId"],
                "requestStatus": {"result": ok, "code": code, "comment": comment}, "responseData": out}}))

    def count(self, kind: str) -> int:
        return sum(1 for k, _ in self.log if k == kind)


class Settings(dict):
    def get(self, key, default=""):
        return super().get(key, default)


@pytest.fixture
def fake():
    made = []

    def make(password=""):
        f = FakeObs(password)
        made.append(f)
        return f

    yield make
    for f in made:
        f.stop()


def obs_for(f, password=""):
    return Obs(Settings(obs_address=f.address, obs_password=password))


def test_status_without_a_password(fake):
    f = fake()
    s = obs_for(f).status()
    assert s == {"connected": True, "version": "5.5.0", "scenes": ["myscreen", "Scene"], "scene": "Scene",
                 "streaming": False, "recording": False}


def test_status_with_the_right_password(fake):
    f = fake("secret")
    assert obs_for(f, "secret").status()["connected"] is True


def test_wrong_password_says_so(fake):
    f = fake("secret")
    s = obs_for(f, "nope").status()
    assert s["connected"] is False and "password is wrong" in s["error"]


def test_missing_password_asks_for_it(fake):
    f = fake("secret")
    assert "asks for a password" in obs_for(f, "").status()["error"]


def test_nothing_listening_says_how_to_enable():
    s = Obs(Settings(obs_address="127.0.0.1:1", obs_password="")).status()
    assert s["connected"] is False and "Is OBS open" in s["error"] and "WebSocket Server Settings" in s["error"]


def test_start_and_stop_streaming_and_a_repeat_does_nothing(fake):
    f = fake()
    o = obs_for(f)
    assert o.set_streaming(True) == {"ok": True} and f.streaming
    assert o.set_streaming(True) == {"ok": True} and f.count("StartStream") == 1
    assert o.set_streaming(False) == {"ok": True} and not f.streaming
    assert o.set_streaming(False) == {"ok": True} and f.count("StopStream") == 1


def test_recording(fake):
    f = fake()
    o = obs_for(f)
    o.set_recording(True)
    assert f.recording and o.status()["recording"] is True
    o.set_recording(False)
    assert not f.recording


def test_scene_switch_and_unknown_scene(fake):
    f = fake()
    o = obs_for(f)
    assert o.set_scene("myscreen") == {"ok": True} and f.scene == "myscreen"
    bad = o.set_scene("Nothing")
    assert bad["ok"] is False and "No scene" in bad["error"]


def test_commands_without_obs_report_the_reason():
    r = Obs(Settings(obs_address="127.0.0.1:1")).set_streaming(True)
    assert r["ok"] is False and r["error"]


def test_add_source_once(fake):
    f = fake()
    o = obs_for(f)
    r = o.add_browser_source("Worshiply words", "http://localhost:8000/display?mode=overlay&transparent=1")
    assert r["ok"] and r["scene"] == "Scene" and f.inputs == ["Worshiply words"]
    create = [d for k, d in f.log if k == "CreateInput"][0]
    assert create["inputKind"] == "browser_source" and create["inputSettings"]["width"] == 1920
    again = o.add_browser_source("Worshiply words", "x")
    assert again["ok"] is False and "already has" in again["error"] and len(f.inputs) == 1


def test_kind_of():
    assert kind_of({"song_id": 1, "title": "Amazing Grace"}) == "song"
    assert kind_of({"song_id": 2, "title": "John 3:16 (KJV)"}) == "scripture"
    assert kind_of({"song_id": 2, "title": "1 John 4:7-8 (NKJV)"}) == "scripture"
    assert kind_of({"song_id": 3, "title": "x", "media": {"x": 1}}) == "media"
    assert kind_of({"song_id": 1, "title": "x", "black": True}) is None
    assert kind_of({"song_id": 1, "title": "x", "logo": True}) is None
    assert kind_of({"song_id": 1, "title": "x", "clear": True}) is None
    assert kind_of({"title": "x"}) is None


def wait_for(check, seconds=5):
    end = time.time() + seconds
    while time.time() < end:
        if check():
            return True
        time.sleep(0.05)
    return False


def auto(f, **extra):
    return Obs(Settings(obs_address=f.address, obs_auto=True, obs_scene_song="Scene",
                        obs_scene_scripture="myscreen", obs_scene_media="", **extra))


def test_automatic_scenes_follow_what_is_shown(fake):
    f = fake()
    o = auto(f)
    o.on_live({"song_id": 2, "title": "John 3:16 (KJV)"})
    assert wait_for(lambda: f.scene == "myscreen")
    o.on_live({"song_id": 2, "title": "John 3:17 (KJV)"})  # same kind: no second switch
    o.on_live({"song_id": 1, "title": "Amazing Grace"})
    assert wait_for(lambda: f.scene == "Scene")
    time.sleep(0.2)
    assert f.count("SetCurrentProgramScene") == 2
    o.on_live({"song_id": 5, "title": "Film", "media": {"a": 1}})  # no scene chosen for media
    time.sleep(0.2)
    assert f.count("SetCurrentProgramScene") == 2


def test_automatic_scenes_off_does_nothing(fake):
    f = fake()
    o = Obs(Settings(obs_address=f.address, obs_auto=False, obs_scene_scripture="myscreen"))
    o.on_live({"song_id": 2, "title": "John 3:16 (KJV)"})
    time.sleep(0.3)
    assert f.count("SetCurrentProgramScene") == 0


def test_a_failed_switch_is_tried_again_at_the_next_change():
    o = Obs(Settings(obs_address="127.0.0.1:1", obs_auto=True, obs_scene_song="Scene"))
    o.on_live({"song_id": 1, "title": "Grace"})
    assert wait_for(lambda: o._last_kind is None)
    o._worker.shutdown(wait=True)


def test_split_address():
    assert split_address("localhost:4455") == ("localhost", 4455)
    assert split_address("192.168.0.5") == ("192.168.0.5", 4455)


def test_api_end_to_end(fake, app):
    f = fake("pw")
    with open_client(app) as c:
        assert c.get("/api/obs").json()["connected"] is False
        assert c.patch("/api/settings", json={"obs_address": f.address, "obs_password": "pw"}).status_code == 200
        st = c.get("/api/obs").json()
        assert st["connected"] is True and "obs_password" not in st
        assert c.post("/api/obs/stream", json={"on": True}).json() == {"ok": True} and f.streaming
        assert c.post("/api/obs/record", json={"on": True}).json() == {"ok": True} and f.recording
        assert c.post("/api/obs/scene", json={"name": "myscreen"}).json() == {"ok": True}
        assert c.post("/api/obs/add", json={"which": "slide"}).json()["ok"] is True
        assert c.post("/api/obs/add", json={"which": "bad"}).status_code == 422
    url = [d for k, d in f.log if k == "CreateInput"][0]["inputSettings"]["url"]
    assert url.endswith("/display?mode=stream") and url.startswith("http://localhost")


def test_other_computers_cannot_use_it(app):
    with open_client(app, host="192.168.0.20") as c:
        assert c.get("/api/obs").status_code in (401, 403)
        assert c.post("/api/obs/stream", json={"on": True}).status_code in (401, 403)
