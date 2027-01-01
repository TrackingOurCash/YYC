"""Copy the upcoming council meetings and agendas (data/meetings/upcoming.json,
from collectors/meetings.py) to the site, for the front page's "Next council
meeting" notice."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "meetings" / "upcoming.json"
OUT = ROOT / "site" / "data" / "meetings.json"


def main() -> None:
    data = json.loads(SRC.read_text()) if SRC.exists() else {"council": [], "committees": []}
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(data['council'])} council meetings, {len(data['committees'])} committee meetings")


if __name__ == "__main__":
    main()
