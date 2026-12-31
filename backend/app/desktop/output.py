"""The live screen: which monitor it uses, and putting it on that monitor full screen.

The projector page is opened in its own browser window, started full screen on the
chosen monitor, so one click on Live is enough. (A page cannot make itself full
screen without a click inside it.)"""

import ctypes
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path

from app.desktop.window import close_windows, find_browser

PROJECTOR_FLAGS = (
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-sync",
    "--disable-background-mode",
    "--disable-features=Translate",
    "--disable-infobars",
    "--autoplay-policy=no-user-gesture-required",  # videos start with sound
)


class OutputUnavailable(Exception):
    """No browser to draw the live screen, so the page opens its own window instead."""


def list_monitors() -> list[dict]:
    """Every screen connected, with its name and size, as Windows reports them.

    Other systems return an empty list: the browser then uses its own main screen."""
    if sys.platform != "win32":
        return []
    try:
        return _windows_monitors()
    except (OSError, AttributeError, ValueError):
        return []


def _windows_monitors() -> list[dict]:
    from ctypes import wintypes

    class MonitorInfo(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD),
            ("rcMonitor", wintypes.RECT),
            ("rcWork", wintypes.RECT),
            ("dwFlags", wintypes.DWORD),
            ("szDevice", wintypes.WCHAR * 32),
        ]

    class Device(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("DeviceName", wintypes.WCHAR * 32),
            ("DeviceString", wintypes.WCHAR * 128),
            ("StateFlags", wintypes.DWORD),
            ("DeviceID", wintypes.WCHAR * 128),
            ("DeviceKey", wintypes.WCHAR * 128),
        ]

    class Mode(ctypes.Structure):  # only the start of DEVMODEW matters here
        _fields_ = [
            ("dmDeviceName", wintypes.WCHAR * 32),
            ("dmSpecVersion", wintypes.WORD),
            ("dmDriverVersion", wintypes.WORD),
            ("dmSize", wintypes.WORD),
            ("dmDriverExtra", wintypes.WORD),
            ("dmFields", wintypes.DWORD),
            ("dmPosition", ctypes.c_long * 2),
            ("dmDisplayOrientation", wintypes.DWORD),
            ("dmDisplayFixedOutput", wintypes.DWORD),
            ("dmColor", ctypes.c_short),
            ("dmDuplex", ctypes.c_short),
            ("dmYResolution", ctypes.c_short),
            ("dmTTOption", ctypes.c_short),
            ("dmCollate", ctypes.c_short),
            ("dmFormName", wintypes.WCHAR * 32),
            ("dmLogPixels", wintypes.WORD),
            ("dmBitsPerPel", wintypes.DWORD),
            ("dmPelsWidth", wintypes.DWORD),
            ("dmPelsHeight", wintypes.DWORD),
            ("dmDisplayFlags", wintypes.DWORD),
            ("dmDisplayFrequency", wintypes.DWORD),
            ("padding", ctypes.c_byte * 64),
        ]

    user32 = ctypes.windll.user32
    found: list[dict] = []
    callback_type = ctypes.WINFUNCTYPE(
        wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM
    )

    def visit(monitor, _dc, _rect, _data):
        info = MonitorInfo()
        info.cbSize = ctypes.sizeof(MonitorInfo)
        if not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            return True
        device = Device()
        device.cb = ctypes.sizeof(Device)
        name = ""
        if user32.EnumDisplayDevicesW(info.szDevice, 0, ctypes.byref(device), 0):
            name = device.DeviceString.strip()
        mode = Mode()
        mode.dmSize = ctypes.sizeof(Mode) - 64
        width, height = info.rcMonitor.right - info.rcMonitor.left, info.rcMonitor.bottom - info.rcMonitor.top
        if user32.EnumDisplaySettingsW(info.szDevice, -1, ctypes.byref(mode)) and mode.dmPelsWidth:
            width, height = mode.dmPelsWidth, mode.dmPelsHeight  # real pixels, whatever the text scaling
        found.append(
            {
                "id": info.szDevice,
                "name": name or "Display",
                "x": info.rcMonitor.left,
                "y": info.rcMonitor.top,
                "width": int(width),
                "height": int(height),
                "primary": bool(info.dwFlags & 1),
            }
        )
        return True

    user32.EnumDisplayMonitors(None, None, callback_type(visit), 0)
    found.sort(key=lambda m: (not m["primary"], m["x"], m["y"]))
    for number, monitor in enumerate(found, 1):
        monitor["number"] = number
    return found


def choose_monitor(monitors: list[dict], wanted: str = "") -> dict | None:
    """The monitor asked for; else the first one that is not the laptop's main screen."""
    if not monitors:
        return None
    for monitor in monitors:
        if wanted and monitor["id"] == wanted:
            return monitor
    others = [m for m in monitors if not m["primary"]]
    return others[0] if others else monitors[0]


def projector_command(browser: Path, url: str, profile: Path, monitor: dict | None) -> list[str]:
    # Kiosk, not plain full screen: no "move the mouse to the top to exit" message and no
    # browser bar. Esc is handled by the page itself and closes the screen.
    command = [str(browser), f"--app={url}", f"--user-data-dir={profile}", *PROJECTOR_FLAGS, "--kiosk", "--edge-kiosk-type=fullscreen"]
    if monitor:
        # A point well inside the monitor, so the window opens there whatever the text scaling.
        command += [f"--window-position={monitor['x'] + 60},{monitor['y'] + 60}", "--window-size=800,600"]
    return command


BEAT_SECONDS = 3.0  # a live screen that has not said "I am here" for this long is gone
START_SECONDS = 20.0  # a window that was just asked for is counted as open while it starts
SHUT_SECONDS = 2.0  # a last word from a window that was just closed is ignored


class Projector:
    """The live screen's own browser window, and the one place that knows whether it is on.

    Live is a switch. Whether it is on is decided here, from three things: the window's page says
    it is there every second, the browser process is running, or the window was asked for a moment
    ago. The lock makes two quick clicks start one window, never two."""

    def __init__(self, profile: Path, clock: Callable[[], float] = time.monotonic) -> None:
        self.profile = profile
        self._clock = clock
        self._lock = threading.Lock()
        self._process: subprocess.Popen | None = None
        self._started: float | None = None  # when the window was asked for
        self._beat: float | None = None  # when its page last said it is there
        self._shut: float | None = None  # when it was closed

    def _on(self) -> bool:
        now = self._clock()
        if self._beat is not None:
            return now - self._beat < BEAT_SECONDS  # the page has spoken: believe it
        if self._process is not None and self._process.poll() is None:
            return True
        return self._started is not None and now - self._started < START_SECONDS

    def is_open(self) -> bool:
        with self._lock:
            return self._on()

    def seen(self) -> bool:
        """The live page says it is there (every second). Returns whether Live is on."""
        with self._lock:
            now = self._clock()
            if self._shut is None or now - self._shut > SHUT_SECONDS:
                self._beat = now
            return self._on()

    def open(self, url: str, monitor: dict | None) -> bool:
        """Open the window unless one is already open. True when a window was started."""
        browser = find_browser()
        if browser is None:
            raise OutputUnavailable
        with self._lock:
            if self._on():
                return False
            self.profile.mkdir(parents=True, exist_ok=True)
            self._process = subprocess.Popen(projector_command(browser, url, self.profile, monitor))
            self._started, self._beat, self._shut = self._clock(), None, None
            return True

    def close(self) -> None:
        with self._lock:
            process, self._process = self._process, None
            self._started = self._beat = None
            self._shut = self._clock()
            never_opened = process is None and not self.profile.exists()
        if never_opened:
            return  # nothing to close
        if process is not None and process.poll() is None:
            process.terminate()
        close_windows(self.profile)
