"""Print the course as plain lines, for someone to check the language (docs/CONTENT_REVIEW.md).

    python scripts/content_sheet.py es-05              only the Spanish: no English, no answers
    python scripts/content_sheet.py es-05 --meaning    with the English we meant, and the answers
    python scripts/content_sheet.py ja                 the whole course: units, stories, kana words

Spanish is printed as Latin America says it; `--variant es-ES` prints Spain's. Add
`--only-different` to see just the lines where Spain's differ.
"""

import argparse
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from pydantic import BaseModel  # noqa: E402

from app.course import content  # noqa: E402

# Fields in the language being taught, by the kind of thing they stand in. The rest is English.
TAUGHT = {
    "Unit": ("title",),
    "Story": ("title",),
    "Word": ("term", "accept", "example"),
    "Line": ("text",),
    "SceneLine": ("text",),
    "Panel": ("text",),
    "Phrase": ("text", "accept"),
    "Turn": ("text", "reply", "after"),
    "Moment": ("text",),
    "Mission": ("again",),
    "MissionTurn": ("text", "reply"),
}
ENGLISH = {
    "Unit": ("title_en", "can_do"),
    "Story": ("title_en", "about"),
    "Word": ("meaning", "example_en", "note"),
    "Line": ("en",),
    "SceneLine": ("en",),
    "Panel": ("en",),
    "Phrase": ("en",),
    "Turn": ("en", "say", "after_en"),
    "Moment": ("say",),
    "Mission": ("title", "setting"),
    "MissionTurn": ("en", "say"),
    "Scene": ("title", "setting"),
    "Retell": ("title",),
    "Grammar": ("title", "explanation"),
    "MissionGoal": ("text",),
    "Kanji": ("meaning",),
}


def lines(item: BaseModel, where: str, meaning: bool) -> list[str]:
    kind = type(item).__name__
    out: list[str] = []

    def add(field: str, value, note: str = "") -> None:
        if isinstance(value, list):
            value = " / ".join(value)
        if value:
            out.append(f"{where}.{field}{note}: {' '.join(str(value).split())}")

    who = f" ({item.speaker})" if getattr(item, "speaker", None) else ""
    if kind == "Kanji":
        add("char", f"{item.char}  {item.readings}  {' / '.join(item.words)}")
    if kind == "Cloze":
        add("gap", f"{item.sentence}   [{' | '.join(sorted(item.options))}]")
        if meaning:
            add("answer", f"{item.options[item.answer]}  = {item.en}  ({item.explain})")
    if kind in ("SceneCheck", "StoryQuestion"):
        question = item.question if kind == "SceneCheck" else item.text
        add("question", f"{question}   [{' | '.join(sorted(item.options))}]")
        if meaning:
            right = item.options[item.answer if kind == "SceneCheck" else 0]
            add("answer", f"{right}  = {item.en or 'asked in English'}")
    for field in TAUGHT.get(kind, ()):
        add(field, getattr(item, field), who if field != "reply" else " (learner)")
    if kind == "Word" and item.reading:
        add("reading", item.reading)
    if meaning:
        for field in ENGLISH.get(kind, ()):
            add(field, getattr(item, field))
    if kind == "Grammar":
        for n, (text, english) in enumerate(item.examples):
            out.append(f"{where}.examples[{n}]: {text}" + (f"  = {english}" if meaning else ""))
    for text, english in getattr(item, "glossed", ()):
        out.append(f"{where}.glossed: {text}" + (f"  = {english}" if meaning else ""))
    for field in type(item).model_fields:
        value = getattr(item, field)
        if isinstance(value, BaseModel):
            out += lines(value, f"{where}.{field}", meaning)
        elif isinstance(value, list):
            for n, part in enumerate(value):
                if isinstance(part, BaseModel):
                    out += lines(part, f"{where}.{field}[{n}]", meaning)
    return out


def sheet(what: str, variant: str | None = None, meaning: bool = False) -> list[str]:
    """The lines of a unit, a story, or a whole course ("es", "ja")."""
    lang = what[:2]
    if lang not in ("es", "ja"):
        raise SystemExit(f"Say es, ja, a unit (es-05) or a story (es-s1), not {what!r}.")
    items = [*content.units(lang, variant), *content.stories(lang, variant)]
    chosen = [i for i in items if what in (lang, i.id)]
    if not chosen:
        raise SystemExit(f"There is no {what}. There are: {', '.join(i.id for i in items)}")
    out = [line for item in chosen for line in lines(item, item.id, meaning)]
    if what == "ja":
        hints, sets = content.kana_content()
        for name, kana in sets.items():
            for word in kana.words:
                out.append(f"kana.{name}: {word.word}" + (f"  = {word.meaning}" if meaning else ""))
        if meaning:
            out += [f"kana.hint: {char}  = {hint}" for char, hint in hints.items()]
    return out


def main() -> int:
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("what", help="es, ja, a unit (es-05) or a story (es-s1)")
    ask.add_argument("--meaning", action="store_true")
    ask.add_argument("--variant", choices=("es-419", "es-ES"))
    ask.add_argument("--only-different", action="store_true")
    args = ask.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # Windows windows aren't by default
    out = sheet(args.what, args.variant, args.meaning)
    if args.only_different:
        usual = set(sheet(args.what, None, args.meaning))
        out = [line for line in out if line not in usual]
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
