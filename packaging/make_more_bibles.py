"""Make data/library/bibles/, the extra Bibles that come with Worshiply.

    python packaging/make_more_bibles.py <folder with EasyWorship .ewb files>

Only translations in the public domain are listed here (their copyright has run out).
Licensed ones such as NKJV, NIV or ESV are never added: a church brings its own copy and
Worshiply finds it. Run this only when the list needs to change."""

import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.library.bible import _summary  # noqa: E402
from app.library.bible_import import parse_bible  # noqa: E402

OUT = ROOT / "data" / "library" / "bibles"
# file, id, short name, full name, year the text is from
PUBLIC_DOMAIN = (
    ("asv.ewb", "asv", "ASV", "American Standard Version", 1901),
    ("darby.ewb", "darby", "DARBY", "Darby Translation", 1890),
    ("ylt.ewb", "ylt", "YLT", "Young's Literal Translation", 1898),
    ("drv.ewb", "drv", "DRV", "Douay-Rheims Version", 1752),
    ("wb.ewb", "wb", "WB", "Webster's Bible", 1833),
)


def main(folder: Path) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for file, ident, short, name, year in PUBLIC_DOMAIN:
        parsed = parse_bible(( folder / file).read_bytes(), file)
        if len(parsed["books"]) != 66:
            raise SystemExit(f"{name}: expected 66 books, got {len(parsed['books'])}")
        version = {
            "id": ident, "short": short, "name": name, "full": name, "language": "EN",
            "copyright": f"Public domain ({year})", "books": parsed["books"],
        }
        with gzip.open(OUT / f"{ident}.json.gz", "wt", encoding="utf-8", compresslevel=9) as out:
            json.dump(version, out, ensure_ascii=False, separators=(",", ":"))
        summary = _summary(version)
        (OUT / f"{ident}.meta.json").write_text(json.dumps(summary, ensure_ascii=False), encoding="utf-8")
        print(f"{name}: {summary['verses']} verses")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]))
