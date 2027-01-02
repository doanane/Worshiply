"""NDI output: the live slide as a video source that OBS, vMix and other computers on the network can take.

A hidden browser draws the slide page (`/display?mode=stream`) at the chosen size, Chrome's screen
capture hands over each picture as it changes, and a second thread sends the latest picture to NDI
at the chosen frame rate. The slide is drawn by the same page as the projector, so both match."""

import io
import json
import logging
import os
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

from websockets.sync.client import connect

from app.desktop.window import find_browser

log = logging.getLogger(__name__)

SIZES = {"720p": (1280, 720), "1080p": (1920, 1080), "4K": (3840, 2160)}
RATES = (25, 30, 50, 60)


def _library():
    try:
        import NDIlib  # the NDI runtime comes inside this package

        return NDIlib if NDIlib.initialize() else None
    except (ImportError, OSError):
        return None


def available() -> bool:
    return _library() is not None


class NdiStream:
    """One NDI source, started and stopped like a screen."""

    def __init__(self, name: str, url: str, width: int, height: int, fps: int) -> None:
        self.name, self.url, self.width, self.height, self.fps = name, url, width, height, fps
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []
        self._process: subprocess.Popen | None = None
        self._profile = Path(tempfile.mkdtemp(prefix="worshiply-ndi-"))
        self._frame = None  # the latest picture: a numpy array of height x width x 4
        self._lock = threading.Lock()
        self.sent = 0  # pictures sent to NDI, for the status
        self.error = ""

    @property
    def running(self) -> bool:
        return bool(self._threads) and not self._stop.is_set() and self._process is not None and self._process.poll() is None

    def start(self) -> None:
        ndi = _library()
        if ndi is None:
            raise RuntimeError("NDI is not available on this computer.")
        browser = find_browser()
        if browser is None:
            raise RuntimeError("No browser was found to draw the slide.")
        self._process = subprocess.Popen(
            [
                str(browser), "--headless=new", "--remote-debugging-port=0", f"--user-data-dir={self._profile}",
                f"--window-size={self.width},{self.height}", "--hide-scrollbars", "--mute-audio", "--disable-gpu-vsync",
                "--no-first-run", "--no-default-browser-check", "--disable-background-timer-throttling",
                "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows", "about:blank",
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        endpoint = self._endpoint()
        for target, args in ((self._capture, (endpoint,)), (self._send, (ndi,))):
            thread = threading.Thread(target=target, args=args, daemon=True, name=f"ndi-{self.name}")
            thread.start()
            self._threads.append(thread)

    def _endpoint(self) -> str:
        """The page's DevTools address, read once the hidden browser has started."""
        port_file = self._profile / "DevToolsActivePort"
        end = time.monotonic() + 15
        while time.monotonic() < end:
            if port_file.exists() and (lines := port_file.read_text().split()):
                port = int(lines[0])
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=3) as answer:
                    pages = [t for t in json.load(answer) if t.get("type") == "page"]
                if pages:
                    return pages[0]["webSocketDebuggerUrl"]
            time.sleep(0.2)
        self.stop()
        raise RuntimeError("The hidden browser did not start.")

    def _capture(self, endpoint: str) -> None:
        from PIL import Image
        import numpy

        try:
            with connect(endpoint, max_size=2**26, open_timeout=5, legacy=True) as ws:
                number = 0

                def call(method: str, **params) -> None:
                    nonlocal number
                    number += 1
                    ws.send(json.dumps({"id": number, "method": method, "params": params}))

                call("Page.enable")
                call("Emulation.setDeviceMetricsOverride", width=self.width, height=self.height, deviceScaleFactor=1, mobile=False)
                call("Page.navigate", url=self.url)
                call("Page.startScreencast", format="jpeg", quality=85, maxWidth=self.width, maxHeight=self.height, everyNthFrame=1)
                while not self._stop.is_set():
                    try:
                        message = json.loads(ws.recv(timeout=1))
                    except TimeoutError:
                        continue
                    if message.get("method") != "Page.screencastFrame":
                        continue
                    params = message["params"]
                    call("Page.screencastFrameAck", sessionId=params["sessionId"])
                    import base64

                    picture = Image.open(io.BytesIO(base64.b64decode(params["data"]))).convert("RGBA")
                    if picture.size != (self.width, self.height):
                        picture = picture.resize((self.width, self.height))
                    with self._lock:
                        self._frame = numpy.ascontiguousarray(numpy.asarray(picture))
        except Exception as error:  # the browser closed, or the page went away
            if not self._stop.is_set():
                self.error = "The hidden browser stopped."
                log.warning("NDI %s capture stopped: %s", self.name, error)
                self._stop.set()

    def _send(self, ndi) -> None:
        settings = ndi.SendCreate()
        settings.ndi_name = self.name
        settings.clock_video = True
        sender = ndi.send_create(settings)
        if not sender:
            self.error = "NDI could not start."
            self._stop.set()
            return
        frame = ndi.VideoFrameV2()
        frame.FourCC = ndi.FOURCC_VIDEO_TYPE_RGBX
        frame.frame_rate_N, frame.frame_rate_D = self.fps * 1000, 1000
        try:
            while not self._stop.is_set():
                with self._lock:
                    picture = self._frame
                if picture is None:
                    time.sleep(0.05)
                    continue
                frame.data = picture
                frame.line_stride_in_bytes = self.width * 4
                ndi.send_send_video_v2(sender, frame)  # waits for the next tick of the frame rate
                self.sent += 1
        finally:
            ndi.send_destroy(sender)

    def stop(self) -> None:
        self._stop.set()
        process, self._process = self._process, None
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(3)
            except subprocess.TimeoutExpired:
                process.kill()
        for thread in self._threads:
            if thread is not threading.current_thread():
                thread.join(3)
        self._threads = []
        shutil.rmtree(self._profile, ignore_errors=True)
