# How PyInstaller packs Worshiply into one folder with Worshiply.exe in it.
# Run through packaging/build.py, which prepares the build folder first.

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_submodules

ROOT = Path(SPECPATH).parent
PREPARED = ROOT / "build" / "prepared"
VERSION = (PREPARED / "version-number.txt").read_text(encoding="utf-8").strip()

datas = [
    (str(ROOT / "frontend"), "frontend"),
    (str(PREPARED / "seed"), "seed"),
    (str(PREPARED / "backgrounds"), "backgrounds"),
    (str(PREPARED / "catalog"), "catalog"),
    (str(PREPARED / "library"), "library"),
]
if (PREPARED / "models").is_dir():  # only in the offline installer
    datas.append((str(PREPARED / "models"), "models"))
binaries = []
hidden = collect_submodules("uvicorn") + collect_submodules("websockets")
for package in ("faster_whisper", "ctranslate2", "NDIlib"):
    more_datas, more_binaries, more_hidden = collect_all(package)
    datas += more_datas
    binaries += more_binaries
    hidden += more_hidden

analysis = Analysis(
    [str(ROOT / "packaging" / "worshiply_app.py")],
    pathex=[str(ROOT / "backend")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hidden,
    # onnxruntime only serves Whisper's voice filter, which Worshiply turns off;
    # hf_xet only speeds up downloads, and the model is already inside.
    excludes=["pytest", "tkinter", "ruff", "onnxruntime", "hf_xet"],
)
windows = sys.platform == "win32"
mac = sys.platform == "darwin"
program = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="Worshiply",
    console=False,  # no black window
    icon=str(ROOT / "packaging" / ("worshiply.ico" if windows else "worshiply.icns")),
    version=str(PREPARED / "version.txt") if windows else None,
    upx=False,  # packed programs are often mistaken for viruses
)
bundle = COLLECT(program, analysis.binaries, analysis.datas, name="Worshiply", upx=False)
if mac:
    app = BUNDLE(
        bundle,
        name="Worshiply.app",
        icon=str(ROOT / "packaging" / "worshiply.icns"),
        bundle_identifier="app.worshiply.desktop",
        info_plist={
            "CFBundleName": "Worshiply",
            "CFBundleDisplayName": "Worshiply",
            "CFBundleShortVersionString": VERSION,
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "11.0",
        },
    )
