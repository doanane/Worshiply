"""Outputs that are not a monitor: NDI sources and placeholders, as in ProPresenter's Screen Configuration."""

import json
import threading

from app.streaming import ndi

NDI, PLACEHOLDER = "ndi", "placeholder"


def kind_of_output(output_id: str) -> str:
    """"ndi" or "placeholder" for a made output, else "" (a monitor)."""
    prefix = output_id.split(":", 1)[0]
    return prefix if prefix in (NDI, PLACEHOLDER) and ":" in output_id else ""


class Virtual:
    """The made outputs, and the one of them that is on."""

    def __init__(self, settings) -> None:
        self._settings = settings
        self._lock = threading.Lock()
        self._stream: ndi.NdiStream | None = None
        self._on: str = ""
        self.error = ""

    def all(self) -> list[dict]:
        try:
            found = json.loads(self._settings.get("screen_virtual") or "[]")
        except ValueError:
            return []
        return [o for o in found if isinstance(o, dict) and "id" in o]

    def _save(self, outputs: list[dict]) -> None:
        self._settings.set("screen_virtual", json.dumps(outputs))

    def add(self, kind: str, size: str = "1080p", fps: int = 30) -> dict:
        outputs = self.all()
        word = "Worshiply NDI" if kind == NDI else "Placeholder"
        number = 1
        while any(o["name"] == f"{word} {number}" for o in outputs):
            number += 1
        name = f"{word} {number}"
        width, height = ndi.SIZES[size]
        made = {"id": f"{kind}:{name}", "kind": kind, "name": name, "size": size, "width": width, "height": height, "fps": fps}
        self._save([*outputs, made])
        return made

    def remove(self, output_id: str) -> bool:
        outputs = self.all()
        kept = [o for o in outputs if o["id"] != output_id]
        if len(kept) == len(outputs):
            return False
        if self._on == output_id:
            self.stop()
        self._save(kept)
        if self._settings.get("screen_output") == output_id:
            self._settings.set("screen_output", "")
        return True

    def find(self, output_id: str) -> dict | None:
        return next((o for o in self.all() if o["id"] == output_id), None)

    def is_on(self) -> bool:
        with self._lock:
            if self._stream is not None and not self._stream.running:
                self._drop()  # the hidden browser went away
            return bool(self._on)

    def _drop(self) -> None:
        stream, self._stream, self._on = self._stream, None, ""
        if stream is not None:
            self.error = stream.error
            stream.stop()

    def start(self, output_id: str, url: str) -> bool:
        """Turn the output on, unless one is on already. Raises RuntimeError when it cannot."""
        output = self.find(output_id)
        if output is None:
            raise RuntimeError("That output was removed.")
        with self._lock:
            if self._on:
                return False
            self.error = ""
            if output["kind"] == NDI:
                stream = ndi.NdiStream(output["name"], url, output["width"], output["height"], output["fps"])
                stream.start()
                self._stream = stream
            self._on = output_id
            return True

    def stop(self) -> None:
        with self._lock:
            self._drop()
