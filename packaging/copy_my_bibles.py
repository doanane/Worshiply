"""Copy a church's own Bible files into data/library/bibles-more/, so they come with the installer.

    python packaging/copy_my_bibles.py <folder> [<folder> ...]

Reads EasyWorship .ewb files (and any other Bible file Worshiply can open). A Bible that is already
in the app, or that appeared in an earlier folder, is skipped. Files in an older EasyWorship format
cannot be read and are listed at the end. That folder is kept out of git: these Bibles belong to
the church that made the installer, so it stays on that computer and goes only into its installer."""

import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.library.bible import Bible, _summary  # noqa: E402
from app.library.bible_import import BibleFileError, parse_bible  # noqa: E402

LIBRARY = ROOT / "data" / "library"
OUT = LIBRARY / "bibles-more"


def main(folders: list[Path]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    have = Bible(LIBRARY / "bible.json.gz", None, LIBRARY / "bibles").versions()
    seen = {(v["short"].upper(), v["verses"]) for v in have}
    shorts = {v["short"].upper() for v in have}
    ids = {v["id"] for v in have}
    added, skipped, unreadable = [], [], []
    for folder in folders:
        for path in sorted(folder.glob("*.ewb"), key=lambda p: p.name.lower()):
            if path.name.startswith("._"):
                continue
            try:
                parsed = parse_bible(path.read_bytes(), path.name)
            except BibleFileError:
                unreadable.append(path.name)
                continue
            if path.stem.lower() in {i for i in ids}:  # the same file name as one that is already in the app
                skipped.append(path.name)
                continue
            short = re.sub(r"[^\w-]", "", (parsed.get("short") or path.stem).upper())[:10] or "BIBLE"
            verses = sum(len(c) for b in parsed["books"] for c in b["chapters"])
            if (short, verses) in seen:
                skipped.append(path.name)
                continue
            if short in shorts:  # another Bible with the same short name: tell them apart by the file name
                short = re.sub(r"[^\w-]", "", path.stem.upper())[:10]
            base = re.sub(r"[^a-z0-9]", "", short.lower()) or "bible"
            ident, number = base, 2
            while ident in ids:
                ident, number = f"{base}{number}", number + 1
            details = {k: str(parsed[k])[:300] for k in ("copyright", "site", "full") if parsed.get(k)}
            version = {
                "id": ident, "short": short, "name": parsed["name"][:80], "language": parsed.get("language", ""),
                **details, "file": path.name, "books": parsed["books"],
            }
            with gzip.open(OUT / f"{ident}.json.gz", "wt", encoding="utf-8", compresslevel=9) as out:
                json.dump(version, out, ensure_ascii=False, separators=(",", ":"))
            (OUT / f"{ident}.meta.json").write_text(json.dumps(_summary(version), ensure_ascii=False), encoding="utf-8")
            seen.add((short, verses))
            shorts.add(short)
            ids.add(ident)
            added.append(f"{short} ({parsed['name']})")
    print(f"Copied {len(added)}: " + ", ".join(added))
    print(f"Already in the app: {len(skipped)}")
    if unreadable:
        print(f"Older format, cannot be read ({len(unreadable)}): " + ", ".join(unreadable))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main([Path(a) for a in sys.argv[1:]])
