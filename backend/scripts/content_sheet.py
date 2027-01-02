"""Print the course as plain lines, for someone to check the language (docs/CONTENT_REVIEW.md).

    python scripts/content_sheet.py es-05              only the Spanish: no English, no answers
    python scripts/content_sheet.py es-05 --meaning    with the English we meant, and the answers
    python scripts/content_sheet.py ja                 the whole course: units, stories, kana words

    python scripts/content_sheet.py cards-ja --meaning the phrase cards (cards-es, cards-ja)

    python scripts/content_sheet.py es-p01 --drafts    something not in the app yet: a unit, a story, a word
                                                       pack, "phrasebook", "sentences", a sound card, or
                                                       everything (es)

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
    "Pack": ("title",),
    "BookSection": ("title",),
    "BookPhrase": ("text", "accept"),
    "Reply": ("text",),
    "PhraseSet": ("title",),
    "PhraseCard": ("text",),
    "SoundCard": ("spelled", "line", "frames"),
    "SoundStep": ("say",),
    "SoundPair": ("a", "b"),
    "Sentence": ("text", "accept"),
    "Family": ("title",),
    "Row": ("text",),
}
ENGLISH = {
    "Unit": ("title_en", "can_do"),
    "Story": ("title_en", "about"),
    "Word": ("meaning", "example_en", "form", "note"),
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
    "Pack": ("title_en", "can_do"),
    "BookSection": ("title_en",),
    "BookPhrase": ("en", "note"),
    "Reply": ("en",),
    "PhraseSet": ("title_en",),
    "PhraseCard": ("en", "cue", "note"),
    "SoundCard": ("title", "like", "how", "hook", "line_en", "promise"),
    "SoundStep": ("title", "how"),
    "SoundPair": ("a_en", "b_en"),
    "Sentence": ("en", "when"),
    "Family": ("title_en", "note"),
    "PictureSet": ("title", "note"),
    "Row": ("en",),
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
    for pairs in {"Grammar": ("examples",), "SoundCard": ("words",), "SoundStep": ("words",), "Sentence": ("new",), "PhraseCard": ("words", "swaps")}.get(kind, ()):
        for n, (text, english) in enumerate(getattr(item, pairs)):
            if meaning or kind != "PhraseCard" or pairs == "swaps":  # word by word only says something with the English
                out.append(f"{where}.{pairs}[{n}]: {text}" + (f"  = {english}" if meaning else ""))
    for text, english in getattr(item, "glossed", ()):
        out.append(f"{where}.glossed: {text}" + (f"  = {english}" if meaning else ""))
    for text, does in getattr(item, "small", ()):
        out.append(f"{where}.small: {text}" + (f"  = {does}" if meaning else ""))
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
    """The lines of a unit, a story, or a whole course ("es", "ja"). Packs, the phrasebook, the
    sentences and sound cards are only there with the drafts switched on (content.try_drafts)."""
    lang = "es" if what in ("phrasebook", "sentences") else what.removeprefix("cards-")[:2]
    if lang not in ("es", "ja"):
        raise SystemExit(f"Say es, ja, a unit (es-05) or a story (es-s1), not {what!r}.")
    whole = (*content.units(lang, variant), *content.stories(lang, variant), *content.packs(lang, variant),
             *content.sounds(lang, variant))
    items = [(i.id, i.id, i) for i in whole]
    items += [("phrasebook", f"phrasebook[{n}]", s) for n, s in enumerate(content.phrasebook(lang, variant))]
    items += [(f"cards-{lang}", f"cards[{s.after}]", s) for s in content.phrase_sets(lang, variant)]
    items += [("sentences", f"families.{f.id}", f) for f in content.families(lang).values()]
    items += [("sentences", f"sentences.{s.after}[{n}]", s) for n, s in enumerate(content.sentences(lang, variant))]
    chosen = [(where, item) for name, where, item in items if what in (lang, name)]
    if not chosen:
        raise SystemExit(f"There is no {what}. There are: {', '.join(dict.fromkeys(i[0] for i in items))}")
    out = [line for where, item in chosen for line in lines(item, where, meaning)]
    if what in (lang, "phrasebook"):
        out += [f"phrasebook.numbers: {figure} {word}" for figure, word in content.book_numbers(lang)]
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
    ask.add_argument("--drafts", action="store_true", help="read what isn't in the app yet too")
    args = ask.parse_args()
    content.try_drafts(args.drafts)
    sys.stdout.reconfigure(encoding="utf-8")  # Windows windows aren't by default
    out = sheet(args.what, args.variant, args.meaning)
    if args.only_different:
        usual = set(sheet(args.what, None, args.meaning))
        out = [line for line in out if line not in usual]
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
