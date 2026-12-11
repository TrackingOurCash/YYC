"""Copy the latest City Hall news headlines (data/news/latest.json, from
collectors/news.py) to the site, for the "City Hall news" panel."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "news" / "latest.json"
OUT = ROOT / "site" / "data" / "news.json"


def main() -> None:
    data = json.loads(SRC.read_text()) if SRC.exists() else {"sources": {}}
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}: " + ", ".join(f"{k} {len(v)}" for k, v in data["sources"].items()))


if __name__ == "__main__":
    main()
