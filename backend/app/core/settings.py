"""App settings, stored in the database."""

import json
import secrets
from typing import Any

from app.core.db import Database

DEFAULTS: dict[str, Any] = {
    "lines_per_slide": 2,
    "three_as_e": True,
    "font_min": 32,
    "same_size": True,  # one text size on every slide; long lines wrap
    "auto_save_schedule": True,  # the schedule is copied to a file by itself after each change
    "auto_save_online": False,  # a song found online is kept at once, not only when Save is pressed
    "highlight_words": False,  # on Auto, the word being sung has its own colour
    "highlight_color": "#ffd400",
    "default_theme": "",
    "scripture_theme": "",  # the theme new Bible passages use; "" is the default theme
    "presentation_theme": "",  # the theme new presentations use; "" is the default theme
    "logo_media": "",
    "alert_templates": None,  # the church's alert templates; None until they are first changed
    "alert_nursery_enabled": True,
    "alert_nursery_color": "#ff0000",
    "alert_nursery_opacity": 100,
    "alert_nursery_location": "top-right",
    "alert_nursery_remove_after": 60,  # seconds; 0 keeps it until it is removed
    "alert_message_enabled": True,
    "alert_message_color": "",  # "" is no background
    "alert_message_opacity": 100,
    "alert_message_location": "bottom",
    "alert_message_speed": 50,
    "alert_message_size": 5,  # percent of the screen's height
    "screen_virtual": "[]",  # NDI and placeholder outputs made in Screen Configuration, as JSON
    "screen_output": "",  # the monitor the live screen opens on; "" is the first that is not the main one
    "screen2_output": "",  # the monitor the second screen opens on; "" is another one than the main screen uses
    "screen_fullscreen": True,  # Live opens the screen full size by itself
    "screen_ratio": "auto",  # auto matches the monitor; or 16:9, 16:10, 4:3
    "screen_fit": "fill",  # pictures and videos: fill (crop the edges), fit (show it all) or stretch
    "screen_color": "#000000",  # what shows where the picture does not reach
    "screen_test": "",  # a test pattern on the live screen: bars, grid or white (never kept)
    "screen_margin_x": 5,  # percent of the width kept clear at each side, for projectors that cut the edges
    "screen_margin_y": 6,  # percent of the height kept clear at the top and bottom
    "startup_live": False,  # the live screen opens by itself when Worshiply starts
    "scripture_verse_numbers": True,  # each verse is led by its raised number
    "scripture_reference": "bottom",  # where the reference is written: bottom, top or none
    "scripture_per_verse": False,  # every verse gets its own slide
    "sermon_record": True,  # while Worshiply listens, what the pastor says is kept as sermon notes
    "sermon_ai": True,  # with an AI key, notes are written from it as the sermon goes on
    "church_name": "",
    "remote_pin": "",
    "ai_provider": "gemini",  # which AI service the assistant tab uses
    "ai_key": "",  # the church's key for that service
    "ai_model_found": "",  # the Google model that answered last (not shown)
    "ai_model": "",  # "" is the service's cheap default
    "obs_address": "localhost:4455",  # where OBS's WebSocket server is
    "obs_password": "",  # the password set in OBS for it
    "obs_auto": False,  # OBS goes to the scene chosen below when what is on the live screen changes
    "obs_scene_song": "",  # the scene for words (songs and presentations)
    "obs_scene_scripture": "",  # the scene for Bible passages
    "obs_scene_media": "",  # the scene for pictures and videos
    "listen_engine": "auto",  # auto, whisper or browser
    "whisper_language": "en",  # en, or auto to let the model guess
    "follow_mode": "time",  # automatic slides: time, words or both
    "follow_seconds": 0,  # seconds a line; 0 works it out from the words
    "listen_mic": "",  # a microphone's name; "" is the one Windows uses
    "seeded_files": [],  # seed files already imported
    "seeded_media": [],  # built-in backgrounds already added
    "library_version": 0,  # the bundled song list already added
    "scripture_confirm": True,  # a place that is heard waits to be accepted before it is shown
    "scripture_listen": False,  # a place spoken aloud ("John 3:16") is shown by itself
    "bibles_looked": False,  # the computer has been searched once for Bible files
    "check_updates": True,  # look for a newer Worshiply when it starts
    "update_skipped": "",  # a version the church chose to skip
    "update_remind": 0,  # not before this time (seconds), after "Remind me later"
    # Used before themes existed; read once to build the "Classic" theme.
    "font_max": 110,
    "background_color": "#000000",
    "text_color": "#ffffff",
    "background_image": "",
}

_HIDDEN = frozenset(
    {"screen_virtual", "alert_templates", "ai_model_found", "library_version", "update_skipped", "update_remind", "seeded_files", "seeded_media", "bibles_looked", "font_max", "background_color", "text_color", "background_image"}
)

# Settings every screen may see. Anything else (the PIN) stays on the laptop.
DISPLAY_KEYS = (
    "lines_per_slide",
    "font_min",
    "same_size",
    "church_name",
    "auto_save_online",
    "auto_save_schedule",
    "highlight_words",
    "highlight_color",
    "screen_fit",
    "screen_ratio",
    "screen_color",
    "screen_test",
    "screen_margin_x",
    "screen_margin_y",
    "scripture_listen",
    "scripture_confirm",
)


class Settings:
    def __init__(self, db: Database) -> None:
        self._db = db
        if not self.get("remote_pin"):
            self.set("remote_pin", f"{secrets.randbelow(10_000):04d}")

    def get(self, key: str) -> Any:
        row = self._db.query_one("SELECT value FROM settings WHERE key = ?", [key])
        return json.loads(row["value"]) if row else DEFAULTS[key]

    def set(self, key: str, value: Any) -> None:
        if key not in DEFAULTS:
            raise KeyError(key)
        encoded = json.dumps(value)
        with self._db.transaction():
            row = self._db.query_one("SELECT id FROM settings WHERE key = ?", [key])
            if row:
                self._db.update("settings", row["id"], value=encoded)
            else:
                self._db.insert("settings", key=key, value=encoded)

    def editable(self) -> dict[str, Any]:
        """Everything shown on the operator's settings screen."""
        return {key: self.get(key) for key in DEFAULTS if key not in _HIDDEN}

    def for_screens(self) -> dict[str, Any]:
        return {key: self.get(key) for key in DISPLAY_KEYS}
