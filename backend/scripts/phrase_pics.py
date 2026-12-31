"""Fetch the small drawings of the phrase cards into frontend/public/pics (docs/PHRASES.md).

    npm pack @iconify-json/fluent-emoji-flat && tar xf iconify-json-fluent-emoji-flat-*.tgz
    python scripts/phrase_pics.py package/icons.json

Microsoft's Fluent Emoji, flat, MIT licence. Only the ones a card names are kept; run it after adding a name.
"""

import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.course import content  # noqa: E402

PICS = BACKEND.parent / "frontend" / "public" / "pics"


def wanted() -> set[str]:
    return {name for lang in ("es", "ja") for p in content.phrase_cards(lang).values() for name in p.picture.shows}


def main(icons: str) -> None:
    data = json.loads(Path(icons).read_text(encoding="utf-8"))
    PICS.mkdir(parents=True, exist_ok=True)
    names = wanted()
    for name in names:
        icon = data["icons"][data.get("aliases", {}).get(name, {}).get("parent", name)]
        w, h = icon.get("width", data.get("width", 32)), icon.get("height", data.get("height", 32))
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">{icon["body"]}</svg>\n'
        (PICS / f"{name}.svg").write_text(svg, encoding="utf-8")
    for old in PICS.glob("*.svg"):
        if old.stem not in names:
            old.unlink()
    print(f"{len(names)} drawings")


if __name__ == "__main__":
    main(sys.argv[1])
