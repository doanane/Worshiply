"""Make the file people download, for the system this runs on.

    python packaging/build.py

    Windows  release/Worshiply-Setup-<version>.exe          (needs Inno Setup 6)
    macOS    release/Worshiply-<version>-macos-<arm64|x64>.dmg
    Linux    release/Worshiply-<version>-linux-x64.tar.gz

Needs the packages in backend/requirements-build.txt. The speech model is NOT
inside: Worshiply fetches it the first time it is wanted (Settings > Listening), which
keeps the download small. For an installer with the model already inside, for
churches with no internet, run `python packaging/build.py --with-model` (it needs
the model: install-listening.bat, or `python -m app.listening.whisper download`
from backend/). Only the program, the songs that come with it and a few
public-domain hymns go in: never this laptop's own songs, pictures or settings.
"""

import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
PREPARED = BUILD / "prepared"
MODEL = ROOT / "data" / "models" / "whisper-base"
WITH_MODEL = "--with-model" in sys.argv
# Public domain only: the setup file is shared with other churches.
HYMNS = (
    "amazing-grace.txt",
    "blessed-assurance.txt",
    "crown-him-with-many-crowns.txt",
    "down-by-the-riverside.txt",
    "holy-holy-holy.txt",
    "it-is-well-with-my-soul.txt",
    "jesus-loves-me.txt",
    "rock-of-ages.txt",
    "swing-low-sweet-chariot.txt",
    "there-is-a-fountain.txt",
    "to-god-be-the-glory.txt",
    "wade-in-the-water.txt",
    "what-a-friend-we-have-in-jesus.txt",
    "when-i-survey-the-wondrous-cross.txt",
    "when-the-saints-go-marching-in.txt",
)
PRIVATE = (".db", ".db-wal", ".db-shm", ".log")


def version() -> str:
    text = (ROOT / "backend" / "app" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r'__version__ = "([\d.]+)"', text).group(1)


def version_resource(number: str) -> str:
    """What Windows shows in the program's properties."""
    four = tuple(int(part) for part in (number + ".0.0.0").split(".")[:4])
    details = {
        "CompanyName": "Worshiply",
        "FileDescription": "Worshiply",
        "FileVersion": number,
        "ProductName": "Worshiply",
        "ProductVersion": number,
        "OriginalFilename": "Worshiply.exe",
    }
    strings = ", ".join(f"StringStruct({k!r}, {v!r})" for k, v in details.items())
    return (
        f"VSVersionInfo(ffi=FixedFileInfo(filevers={four}, prodvers={four}),\n"
        f"  kids=[StringFileInfo([StringTable('040904B0', [{strings}])]),\n"
        "  VarFileInfo([VarStruct('Translation', [1033, 1200])])])\n"
    )


def prepare(number: str) -> None:
    if WITH_MODEL and not (MODEL / "model.bin").is_file():
        sys.exit(
            "The speech model is missing. Run install-listening.bat first "
            "(or `python -m app.listening.whisper download` from backend/)."
        )
    shutil.rmtree(PREPARED, ignore_errors=True)
    (PREPARED / "seed").mkdir(parents=True)
    for name in HYMNS:
        shutil.copy2(ROOT / "data" / "seed" / name, PREPARED / "seed" / name)
    shutil.copytree(ROOT / "data" / "backgrounds", PREPARED / "backgrounds")
    (PREPARED / "catalog").mkdir()
    shutil.copy2(
        ROOT / "data" / "catalog" / "gospel.csv", PREPARED / "catalog" / "gospel.csv"
    )
    (PREPARED / "library").mkdir()
    shutil.copy2(
        ROOT / "data" / "library" / "songs.jsonl.gz",
        PREPARED / "library" / "songs.jsonl.gz",
    )
    shutil.copy2(ROOT / "data" / "library" / "bible.json.gz", PREPARED / "library" / "bible.json.gz")
    shutil.copytree(ROOT / "data" / "library" / "bibles", PREPARED / "library" / "bibles")  # more public-domain Bibles
    more = ROOT / "data" / "library" / "bibles-more"  # the church's own Bibles, kept out of git
    if more.is_dir():
        shutil.copytree(more, PREPARED / "library" / "bibles-more")
    if WITH_MODEL:
        target = PREPARED / "models" / MODEL.name
        target.mkdir(parents=True)
        for file in MODEL.iterdir():
            if file.is_file():
                shutil.copy2(file, target / file.name)
    (PREPARED / "version.txt").write_text(version_resource(number), encoding="utf-8")
    (PREPARED / "version-number.txt").write_text(number, encoding="utf-8")


def pack() -> Path:
    subprocess.run(
        [
            sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
            "--log-level", "WARN",
            "--distpath", str(BUILD / "dist"),
            "--workpath", str(BUILD / "work"),
            str(ROOT / "packaging" / "worshiply.spec"),
        ],
        check=True,
        cwd=ROOT,
    )  # fmt: skip
    folder = BUILD / "dist" / "Worshiply"
    private = [p for p in folder.rglob("*") if p.name.lower().endswith(PRIVATE)]
    if private:
        sys.exit(f"Stopped: private files would be shared: {private[:5]}")
    return folder


def find_compiler() -> Path:
    places = [shutil.which("ISCC")]
    for variable in ("LOCALAPPDATA", "PROGRAMFILES(X86)", "PROGRAMFILES"):
        root = os.environ.get(variable, "")
        sub = "Programs" if variable == "LOCALAPPDATA" else ""
        places.append(str(Path(root) / sub / "Inno Setup 6" / "ISCC.exe"))
    for place in places:
        if place and Path(place).is_file():
            return Path(place)
    sys.exit("Inno Setup 6 was not found. Get it from https://jrsoftware.org/isdl.php")


def megabytes(size: int) -> str:
    return f"{size / 1024**2:,.0f} MB"


def checksum(file: Path) -> None:
    digest = hashlib.sha256(file.read_bytes()).hexdigest()
    (file.parent / f"{file.name}.sha256").write_text(f"{digest}  {file.name}\n")
    print(f"Done: {file} ({megabytes(file.stat().st_size)})")


def make_dmg(number: str) -> None:
    arch = "arm64" if platform.machine() == "arm64" else "x64"
    app = BUILD / "dist" / "Worshiply.app"
    stage = BUILD / "dmg"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    shutil.copytree(app, stage / "Worshiply.app", symlinks=True)
    (stage / "Applications").symlink_to("/Applications")
    out = ROOT / "release" / f"Worshiply-{number}-macos-{arch}.dmg"
    out.parent.mkdir(exist_ok=True)
    out.unlink(missing_ok=True)
    subprocess.run(
        ["hdiutil", "create", "-volname", "Worshiply", "-srcfolder", str(stage),
         "-ov", "-format", "UDZO", str(out)],
        check=True,
    )  # fmt: skip
    checksum(out)


LAUNCHER = """[Desktop Entry]
Type=Application
Name=Worshiply
Comment=Lyrics and media for church services
Exec={exec}
Icon={icon}
Terminal=false
Categories=AudioVideo;Presentation;
"""

INSTALL = """#!/bin/sh
# Puts Worshiply in your home folder and adds it to the applications menu.
set -e
here="$(cd "$(dirname "$0")" && pwd)"
target="$HOME/.local/opt/Worshiply"
mkdir -p "$HOME/.local/opt" "$HOME/.local/share/applications" "$HOME/.local/bin"
rm -rf "$target"
cp -r "$here/Worshiply" "$target"
ln -sf "$target/Worshiply" "$HOME/.local/bin/worshiply"
cp "$here/worshiply.png" "$target/worshiply.png"
sed "s|@HOME@|$HOME|g" "$here/worshiply.desktop" > "$HOME/.local/share/applications/worshiply.desktop"
echo "Worshiply is installed. Find it in your applications menu, or run: worshiply"
"""


def make_tarball(number: str, folder: Path) -> None:
    stage = BUILD / "linux" / f"Worshiply-{number}"
    shutil.rmtree(stage.parent, ignore_errors=True)
    stage.mkdir(parents=True)
    shutil.copytree(folder, stage / "Worshiply", symlinks=True)
    shutil.copy2(ROOT / "packaging" / "worshiply-512.png", stage / "worshiply.png")
    (stage / "worshiply.desktop").write_text(
        LAUNCHER.format(exec="@HOME@/.local/opt/Worshiply/Worshiply", icon="@HOME@/.local/opt/Worshiply/worshiply.png"),
        encoding="utf-8",
    )
    script = stage / "install.sh"
    script.write_text(INSTALL, encoding="utf-8", newline="\n")
    script.chmod(0o755)
    out = ROOT / "release" / f"Worshiply-{number}-linux-x64.tar.gz"
    out.parent.mkdir(exist_ok=True)
    with tarfile.open(out, "w:gz") as archive:
        archive.add(stage, arcname=stage.name)
    checksum(out)


def main() -> None:
    number = version()
    compiler = find_compiler() if sys.platform == "win32" else None
    print(f"Building Worshiply {number} ...", flush=True)
    prepare(number)
    folder = pack()
    size = sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())
    print(f"Program folder: {folder} ({megabytes(size)})", flush=True)
    if sys.platform == "darwin":
        return make_dmg(number)
    if sys.platform != "win32":
        return make_tarball(number, folder)
    print("Making the Setup file (a few minutes) ...", flush=True)
    subprocess.run(
        [
            str(compiler),
            "/Qp",
            f"/DVersion={number}",
            *(["/FWorshiply-Setup-" + number + "-offline"] if WITH_MODEL else []),
            str(ROOT / "packaging" / "installer.iss"),
        ],
        check=True,
    )
    setup = ROOT / "release" / f"Worshiply-Setup-{number}{'-offline' if WITH_MODEL else ''}.exe"
    checksum(setup)


if __name__ == "__main__":
    main()
