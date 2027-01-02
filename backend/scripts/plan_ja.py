"""The plan for the Japanese lessons still to be written (backend/drafts/ja/plan/, read its README.md first).
Spanish has its own, scripts/plan.py.

    python scripts/plan_ja.py status        how much is taught, how much is planned
    python scripts/plan_ja.py check         every rule a machine can check
    python scripts/plan_ja.py brief ja-15   everything the writer of a unit needs on one page
    python scripts/plan_ja.py new ja-15     start the unit's file from the plan (never overwrites)
    python scripts/plan_ja.py reword        write the waiting rewordings (drafts/ja/rewrites.toml) into the course
"""

import argparse
import re
import sys
import tomllib
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.course import content  # noqa: E402
from app.course.goals import GOALS  # noqa: E402

PLAN = BACKEND / "drafts" / "ja" / "plan"
BOOK = PLAN.parent / "phrasebook.toml"
LANGS = ("ja",)
UNIT_WORDS = {"A2": 12, "B1": 20}
PACK_WORDS = {"A": 20, "B1": 25}
A2_ENDS = 30  # the last A2 unit, in both courses
KANJI = re.compile(r"[一-鿿]")
KANA_ONLY = re.compile(r"^[ぁ-ゖァ-ヺー〜、。？！… ]+$")
ARTS = set(content.Art.__args__)


@dataclass(frozen=True)
class Word:
    term: str  # Spanish as Latin America says it; Japanese with all its kanji
    meaning: str
    spain: str | None = None
    reading: str | None = None

    @property
    def forms(self) -> tuple[str, ...]:
        return tuple(f for f in (self.term, self.spain) if f)


@dataclass
class Group:
    """A planned unit or word pack: a set of words that belongs somewhere in the course."""

    id: str
    title: str
    order: int  # the unit's own number, or the one a pack follows
    words: list[Word]
    raw: dict = field(repr=False)

    @property
    def is_unit(self) -> bool:
        return "level" in self.raw


def parse_word(line: str, lang: str) -> Word:
    parts = [p.strip() for p in line.split("|")]
    if any(not p for p in parts) or len(parts) not in (2, 3):
        raise ValueError(f"can't read the word {line!r}")
    if lang == "ja":
        return Word(parts[0], parts[-1], reading=parts[1] if len(parts) == 3 else None)
    term, spain = in_spain(parts[0])
    return Word(term, parts[1], spain=spain)


def lines(block: str) -> list[str]:
    return [x.strip() for x in block.strip().splitlines() if x.strip()]


def pairs(block: str) -> list[tuple[str, ...]]:
    return [tuple(p.strip() for p in x.split("|")) for x in lines(block)]


def in_spain(text: str) -> tuple[str, str | None]:
    """“Me da dos. {Me pone dos.}”: how Latin America says it, and Spain if it differs."""
    m = re.fullmatch(r"([^{}]+?)(?: \{([^{}]+)\})?", text)
    if not m:
        raise ValueError(f"can't read {text!r}")
    return m[1], m[2]


def _load(lang: str, name: str) -> dict:
    with open(PLAN / f"{name}.toml", "rb") as f:
        return tomllib.load(f)


@lru_cache(maxsize=None)
def planned_units(lang: str) -> tuple[Group, ...]:
    return tuple(Group(u["id"], u["title"], int(u["id"].split("-")[1]),
                       [parse_word(x, lang) for x in lines(u["words"])], u)
                 for u in _load(lang, "units")["units"])


@lru_cache(maxsize=None)
def packs(lang: str) -> tuple[Group, ...]:
    return tuple(Group(p["id"], p["title"], p["after"],
                       [parse_word(x, lang) for x in lines(p["words"])], p)
                 for p in _load(lang, "packs")["packs"])


@lru_cache(maxsize=None)
def planned_stories(lang: str) -> tuple[dict, ...]:
    return tuple(_load(lang, "stories")["stories"])


@lru_cache(maxsize=None)
def cast(lang: str) -> dict[str, str]:
    return _load(lang, "stories")["cast"]


@lru_cache(maxsize=None)
def phrasebook(lang: str) -> tuple[content.BookSection, ...]:
    with open(BOOK if BOOK.exists() else content.CONTENT_DIR / lang / BOOK.name, "rb") as f:  # a draft, or published
        return tuple(content.Phrasebook.model_validate(tomllib.load(f)).sections)


def book_lines(lang: str) -> list[tuple[str, str]]:
    """Every line of the phrasebook with the section it is in: what you say and what you hear."""
    return [(s.title_en, x.text) for s in phrasebook(lang) for p in s.phrases for x in (p, *p.hear)]


@lru_cache(maxsize=None)
def kanji_plan() -> dict[str, dict]:
    out = {}
    for char, meaning, on, *kun in pairs(_load("ja", "kanji")["kanji"]):
        kinds = [f"{r} ({name})" for r, name in ((on, "on"), ("".join(kun), "kun")) if r]
        out[char] = {"meaning": meaning, "readings": " / ".join(kinds)}
    return out


@lru_cache(maxsize=None)
def normal_spelling() -> dict[str, str]:
    """Words the course first writes in kana: how they are normally written."""
    return {kana: kanji for kanji, kana in pairs(_load("ja", "kanji")["normal"])}


def written(lang: str) -> dict[str, content.Unit]:
    return {u.id: u for u in content._authored(lang)}


def draft(unit_id: str) -> Path | None:
    """The lesson waiting in the drafts drawer (backend/drafts), which counts for more than the plan."""
    lang, n = unit_id.split("-")
    return next(iter(sorted((content.DRAFTS_DIR / lang).glob(f"{n}-*.toml"))), None)


def to_write(lang: str) -> list[Group]:
    """Planned units that have no lesson file yet. Once written, the file is what counts."""
    done = written(lang)
    return [u for u in planned_units(lang) if u.id not in done]


def taught(lang: str) -> list[tuple[Word, str]]:
    out = []
    for u in content._authored(lang):
        for w in u.words:
            spain = (w.es_ES or {}).get("term") if lang == "es" else None
            out.append((Word(w.term, w.meaning, spain=spain, reading=w.reading), u.id))
    return out


def key(term: str, lang: str) -> str:
    """The same word however it is written down: without article, capitals or marks."""
    t = unicodedata.normalize("NFKC", term).lower().strip("¿?¡!…。〜 ")
    if lang == "es":
        return re.sub(r"^(el|la|los|las) ", "", t)
    return t.replace(" ", "")


# --- Japanese: which kanji may be shown when -------------------------------------------------


def taught_kanji(order: int) -> set[str]:
    """Kanji known once the unit `order` is done, taught already or planned."""
    done = written("ja")
    out = {k.char for u in done.values() if u.order <= order for k in u.kanji}
    return out | {k for u in to_write("ja") if u.order <= order for k in u.raw.get("kanji", "")}


def shown(w: Word, order: int, level: str = "A2") -> str:
    """How a word is written in a lesson. Up to A2 a part with a kanji not taught yet is written
    in kana; from B1 every word has its normal kanji, with furigana."""
    if not w.reading or level == "B1":
        return w.term
    known = taught_kanji(order)
    return " ".join(t if set(KANJI.findall(t)) <= known else r
                    for t, r in zip(w.term.split(" "), w.reading.split(" "), strict=True))


def shown_text(text: str, order: int, level: str) -> str:
    """The same for a sentence: 毎朝 シャワーを 浴びます while 浴 isn't taught is … あびます."""
    if level == "B1":
        return text
    from app.tutor.ruby import annotate

    known = taught_kanji(order)
    return "".join(x["furi"] if x["furi"] and not set(KANJI.findall(x["t"])) <= known else x["t"]
                   for x in annotate(text, "ja"))


# --- Checks ----------------------------------------------------------------------------------


def _groups(lang: str) -> list[Group]:
    return [*to_write(lang), *packs(lang)]


def check_shape(lang: str) -> list[str]:
    out = []
    units = planned_units(lang)
    ids = [u.order for u in units]
    if ids != list(range(ids[0], ids[0] + len(ids))):
        out.append("unit numbers have a gap")
    last_written = max(u.order for u in written(lang).values())
    if ids[0] > last_written + 1:
        out.append(f"units {last_written + 1} to {ids[0] - 1} are neither written nor planned")
    for u in units:
        for f in ("title", "title_en", "can_do", "grammar", "words", "phrases", "story", "mission", "culture", "back"):
            if not u.raw.get(f):
                out.append(f"{u.id}: no {f}")
        if len(u.words) != UNIT_WORDS[u.raw["level"]]:
            out.append(f"{u.id}: {len(u.words)} words instead of {UNIT_WORDS[u.raw['level']]}")
        if len(u.raw["grammar"]) != 2:
            out.append(f"{u.id}: {len(u.raw['grammar'])} grammar points instead of 2")
        if len(lines(u.raw["phrases"])) != 4 or any(len(p) != 2 for p in pairs(u.raw["phrases"])):
            out.append(f"{u.id}: needs four phrases, each with its English")
    last = units[-1].order
    seen = [p.id for p in packs(lang)]
    if seen != [f"{i:02}" for i in range(1, len(seen) + 1)]:
        out.append("pack ids are not 01, 02, …")
    for p in packs(lang):
        want = PACK_WORDS["A" if p.order <= A2_ENDS else "B1"]
        if len(p.words) != want:
            out.append(f"pack {p.id}: {len(p.words)} words instead of {want}")
        if not 1 <= p.order <= last:
            out.append(f"pack {p.id}: there is no unit {p.order}")
    return out


def check_words(lang: str) -> list[str]:
    """No word twice, and no two with the same English: lessons ask for either."""
    out, where, means = [], {}, {}
    for w, place in taught(lang):
        if place in {u.id for u in planned_units(lang)}:
            continue  # it may teach a word earlier than planned: brief() says so to who writes the later one
        for f in w.forms:
            where.setdefault(key(f, lang), place)
        if w.reading:
            where.setdefault(key(w.reading, lang), place)
        means.setdefault(w.meaning.lower(), (place, w.term))
    # A word taught in kana is the same word when it comes back with its kanji.
    for g in _groups(lang):
        name = g.id if g.is_unit else f"pack {g.id}"
        mine = {key(f, lang) for w in g.words for f in w.forms}
        if len(mine) < len(g.words):
            out.append(f"{name}: a word twice")
        for w in g.words:
            for f in dict.fromkeys(key(f, lang) for f in w.forms):
                if f in where:
                    out.append(f"{name}: {f} is already in {where[f]}")
            if lang == "ja" and w.reading and where.get(key(w.reading, lang), "").startswith("ja-"):
                first = where[key(w.reading, lang)]
                if first in written("ja") and HOMOPHONES.get(w.term) != first:
                    out.append(f"{name}: {w.term} ({w.reading}) sounds like a word in {first}")
            if w.meaning.lower() in means:
                there, term = means[w.meaning.lower()]
                out.append(f"{name}: {w.term} and {term} ({there}) both mean “{w.meaning}”")
            means.setdefault(w.meaning.lower(), (name, w.term))
        for w in g.words:
            for f in w.forms:
                where.setdefault(key(f, lang), name)
    return out


# Different words that sound like one already taught in kana, and where that one is.
HOMOPHONES = {
    "熱い": "ja-14", "厚い": "ja-14", "置きます": "ja-05", "生きます": "ja-05", "縁": "ja-04",
    "居間": "ja-10", "効きます": "ja-10", "機能": "ja-09", "革": "ja-13",
}


# Words with two readings, where the furigana engine takes the other one when the word stands alone.
# Look at the furigana in the lesson's sentences too; what is wrong there goes in app/tutor/ruby.py.
TWO_READINGS = {
    "降ります", "空きます", "数", "白髪", "角", "絵を 描きます", "一日", "寒気", "間", "十分", "半日",
}


def _hira(text: str) -> str:
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def check_japanese() -> list[str]:
    out = []
    from app.tutor.ruby import reading_of

    def reads(term: str) -> str | None:
        return "".join(_hira(reading_of(t) or t) for t in term.split(" "))

    for g in _groups("ja"):
        name = g.id if g.is_unit else f"pack {g.id}"
        for w in g.words:
            if bool(KANJI.search(w.term)) != bool(w.reading):
                out.append(f"{name}: {w.term} needs a reading exactly when it has kanji")
                continue
            if w.reading:
                if not KANA_ONLY.match(w.reading):
                    out.append(f"{name}: the reading {w.reading} isn't kana")
                if len(w.term.split(" ")) != len(w.reading.split(" ")):
                    out.append(f"{name}: {w.term} and {w.reading} are spaced differently")
                elif w.term not in TWO_READINGS and reads(w.term) != _hira(w.reading.replace(" ", "")):
                    out.append(f"{name}: the furigana for {w.term} would be {reads(w.term)}, not {w.reading}")
    done = written("ja")
    before = {k.char: u.id for u in done.values() for k in u.kanji}
    table = kanji_plan()
    kana_words = {w.term for w, _ in taught("ja") if not w.reading}
    out += [f"kanji.toml: the course doesn't teach {k} in kana" for k in normal_spelling() if k not in kana_words]
    out += [f"kanji.toml: {k} is in no unit" for k in table if k not in {c for u in planned_units("ja") for c in u.raw["kanji"]}]
    for u in to_write("ja"):
        chars = u.raw.get("kanji", "")
        if not chars:
            out.append(f"{u.id}: no kanji")
        for c in chars:
            if c in before:
                out.append(f"{u.id}: {c} is already taught in {before[c]}")
            before[c] = u.id
            if c not in table:
                out.append(f"{u.id}: {c} is missing from kanji.toml")
            elif not usable(c, u.order):
                out.append(f"{u.id}: no word known by then uses {c}")
    return out


def taught_already(w: Word, unit_id: str, lang: str) -> str | None:
    """The written or drafted unit that got to this planned word first."""
    for uid, terms in _written_words(lang):
        if uid != unit_id and terms & {key(f, lang) for f in w.forms}:
            return uid
    return None


def _written_words(lang: str) -> list[tuple[str, set[str]]]:
    out: dict[str, set[str]] = {}
    for w, uid in taught(lang):
        out.setdefault(uid, set()).update(key(f, lang) for f in w.forms)
    for path in sorted((content.DRAFTS_DIR / lang).glob("[0-9]*.toml")):
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        out.setdefault(data["id"], set()).update(key(w["term"], lang) for w in data["words"])
    return list(out.items())


def words_by(order: int, lang: str) -> list[Word]:
    """Every word met by the end of a unit, in units and in the packs open by then."""
    done = written(lang)
    return ([w for w, uid in taught(lang) if done[uid].order <= order]
            + [w for g in _groups(lang) if g.order <= order for w in g.words])


def usable(char: str, order: int) -> list[str]:
    """Words known by then that are written with this kanji (also ones first taught in kana)."""
    by_then = [f"{w.term} ({w.reading})" for w in words_by(order, "ja") if char in w.term and w.reading]
    known = {w.term for w in words_by(order, "ja")}
    return by_then + [f"{kanji} ({kana})" for kana, kanji in normal_spelling().items() if char in kanji and kana in known]


def check_stories(lang: str) -> list[str]:
    out, seen = [], {s.id for s in content.stories(lang)}
    last = planned_units(lang)[-1].order
    for s in planned_stories(lang):
        if s["id"] in seen:
            out.append(f"{s['id']}: twice, or already written")
        seen.add(s["id"])
        for f in ("title", "title_en", "about", "twist", "who", "art"):
            if not s.get(f):
                out.append(f"{s['id']}: no {f}")
        if not 1 <= s["after"] <= last:
            out.append(f"{s['id']}: there is no unit {s['after']}")
        if s.get("goal") and s["goal"] not in GOALS:
            out.append(f"{s['id']}: no goal called {s['goal']}")
        out += [f"{s['id']}: {w} isn't in the cast" for w in s["who"] if w not in cast(lang)]
        out += [f"{s['id']}: no picture called {a}" for a in s["art"] if a not in ARTS]
    return out


def check_phrasebook(lang: str) -> list[str]:
    out, seen = [], [{}, {}]  # in the language, in English
    for section in phrasebook(lang):
        for p in section.phrases:
            for text, where in zip((p.text, p.en), seen, strict=True):
                if text in where:
                    out.append(f"{section.title_en}: “{text}” is already in {where[text]}")
                where[text] = section.title_en
    return out


def check_sentences(lang: str) -> list[str]:
    """Spanish opens its questions and exclamations; Japanese ends its sentences and is spaced."""
    out = []
    texts = [(u.id, p[0]) for u in planned_units(lang) for p in pairs(u.raw["phrases"])]
    texts += book_lines(lang)
    for place, text in texts:
        if lang == "es":
            for form in filter(None, in_spain(text)):
                if form.count("?") != form.count("¿") or form.count("!") != form.count("¡"):
                    out.append(f"{place}: marks don't open and close in “{form}”")
        elif not re.search(r"[。？！…]$", text) or re.search(r"[?!.,]", text):
            out.append(f"{place}: how “{text}” ends")
    return out


def check(lang: str) -> list[str]:
    out = check_shape(lang) + check_words(lang) + check_stories(lang) + check_phrasebook(lang)
    out += check_sentences(lang)
    return out + (check_japanese() if lang == "ja" else [])


# --- For the writer --------------------------------------------------------------------------


def find(unit_id: str) -> Group:
    lang = unit_id.split("-")[0]
    if lang not in LANGS:
        raise SystemExit(f"No course called {lang}.")
    for u in planned_units(lang):
        if u.id == unit_id:
            return u
    raise SystemExit(f"{unit_id} isn't in the plan. It has {planned_units(lang)[0].id} to {planned_units(lang)[-1].id}.")


def due(u: Group, lang: str) -> list[tuple[str, list[str]]]:
    """Words to bring back: a word is kept by meeting it again after 1, 3 and 8 units."""
    out = []
    done = written(lang)
    for gap in (1, 3, 8):
        n = u.order - gap
        old = done.get(f"{lang}-{n:02}")
        if old:
            out.append((old.id, [w.term for w in old.words]))
        else:
            out += [(g.id, [shown(w, u.order, u.raw["level"]) if lang == "ja" else w.term for w in g.words])
                    for g in planned_units(lang) if g.order == n]
    return out


def grammar_before(order: int, lang: str) -> list[str]:
    done = written(lang)
    out = [f"{u.id}  {' ; '.join(g.title for g in u.grammar)}" for u in done.values() if u.order < order]
    return out + [f"{u.id}  {' ; '.join(u.raw['grammar'])}" for u in to_write(lang) if u.order < order]


def brief(unit_id: str) -> str:
    u, lang = find(unit_id), unit_id.split("-")[0]
    r, level = u.raw, u.raw["level"]
    out = [f"{u.id}  {u.title} ({r['title_en']}), {level}"]
    if (written(lang)).get(u.id):
        out.append("Already written: the lesson file counts, this is only what was planned.")
    if waiting := draft(u.id):
        out.append(f"A finished draft exists: drafts/{lang}/{waiting.name}. Use that; this page may still hold ideas for it.")
    out += ["", f"By the end the learner can: {r['can_do']}", "", "Grammar"]
    out += [f"  - {g}" for g in r["grammar"]]
    out += [f"  - in passing, without a lesson of its own: {g}" for g in r.get("also", [])]
    out += ["", f"Words ({len(u.words)})"]
    for w in u.words:
        if lang == "ja":
            show = shown(w, u.order, level)
            more = f"   [{w.term}]" if show != w.term else ""
            read = f" ({w.reading})" if w.reading and KANJI.search(show) else ""
            out.append(f"  {show}{read} = {w.meaning}{more}")
        else:
            out.append(f"  {w.term}{f'  (Spain: {w.spain})' if w.spain else ''} = {w.meaning}")
        if not draft(u.id) and (first := taught_already(w, u.id, lang)):
            out[-1] += f"   << {first} teaches this already: choose another word"
    if r.get("kanji"):
        out += ["", "New kanji"]
        for c in r["kanji"]:
            k = kanji_plan()[c]
            out.append(f"  {c}  {k['meaning']}  {k['readings']}  in {', '.join(usable(c, u.order)[:4])}")
        out.append("  All kanji you may use: " + "".join(sorted(taught_kanji(u.order))))
    out += ["", "Phrases"]
    out += [f"  {shown_text(a, u.order, level) if lang == 'ja' else a}  =  {b}" for a, b in pairs(r["phrases"])]
    out += ["", f"Episode: {r['story']}", f"Mission: {r['mission']}", f"Culture note: {r['culture']}"]
    out += ["", "Bring back: " + "; ".join(r["back"])]
    out += [f"  from {uid}: {', '.join(ws)}" for uid, ws in due(u, lang)]
    near = [p for p in packs(lang) if p.order == u.order]
    if near:
        out += ["", "Word packs that open after it: " + ", ".join(p.title for p in near)]
    tales = [s for s in planned_stories(lang) if s["after"] == u.order]
    out += [f"Story after it: {s['title']} ({s['title_en']}). {s['about']}" for s in tales]
    out += ["", "Grammar the learner has already had"] + [f"  {g}" for g in grammar_before(u.order, lang)]
    out += ["", "Who is who"] + [f"  {n}: {d}" for n, d in cast(lang).items()]
    return "\n".join(out)


def _q(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def skeleton(unit_id: str) -> str:
    """The unit's file with everything the plan knows; TODO marks what a writer must add."""
    u, lang = find(unit_id), unit_id.split("-")[0]
    r, level = u.raw, u.raw["level"]
    out = [f"id = {_q(u.id)}", f"order = {u.order}", f"level = {_q(level)}", f"title = {_q(u.title)}",
           f"title_en = {_q(r['title_en'])}", f"can_do = {_q(r['can_do'])}"]
    if lang == "ja":
        out.append(f"after_kana = {_q(content._authored('ja')[-1].after_kana)}")
    for c in r.get("kanji", ""):
        k = kanji_plan()[c]
        ws = ", ".join(_q(w) for w in usable(c, u.order)[:3])
        out += ["", "[[kanji]]", f"char = {_q(c)}", f"meaning = {_q(k['meaning'])}",
                f"readings = {_q(k['readings'])}", f"words = [{ws}]"]
    for w in u.words:
        term = shown(w, u.order, level) if lang == "ja" else w.term
        out += ["", "[[words]]", f"term = {_q(term)}"]
        if w.reading and KANJI.search(term):
            out.append(f"reading = {_q(w.reading)}")
        out += [f"meaning = {_q(w.meaning)}", 'example = "TODO"', 'example_en = "TODO"']
        if w.spain:
            out.append(f"es_ES = {{ term = {_q(w.spain)}, example = \"TODO\" }}")
    for g in r["grammar"]:
        out += ["", "[[grammar]]", f"title = {_q(g)}", 'explanation = """', "TODO", '"""',
                'examples = [["TODO", "TODO"]]', "", "[[grammar.practice]]", 'sentence = "TODO ___"',
                'options = ["TODO", "TODO 2"]', "answer = 0", 'en = "TODO"', 'explain = "TODO"']
    for text, en in pairs(r["phrases"]):
        text, spain = in_spain(text) if lang == "es" else (shown_text(text, u.order, level), None)
        out += ["", "[[phrases]]", f"text = {_q(text)}", f"en = {_q(en)}"]
        if spain:
            out.append(f"es_ES = {{ text = {_q(spain)} }}")
        if lang == "ja":
            tiles = [t for t in re.split("[ 、。？！…]", text) if t]
            out.append(f"tokens = [{', '.join(_q(t) for t in tiles)}]")
    out += ["", *(f"# In passing, in a scene and a line of explanation: {g}" for g in r.get("also", []))]
    out += [f"# Episode: {r['story']}", f"# Mission: {r['mission']}", f"# Culture: {r['culture']}",
            "# Scenes, retell and mission: copy the shape of unit 5 (docs/METHOD.md says how much help to give)."]
    return "\n".join(out) + "\n"


def new(unit_id: str) -> Path:
    lang = unit_id.split("-")[0]
    u = find(unit_id)
    if unit_id in written(lang):
        raise SystemExit(f"{unit_id} is already written.")
    if waiting := draft(unit_id):
        raise SystemExit(f"{unit_id} is already drafted: drafts/{lang}/{waiting.name}.")
    # Not .toml: the course loads every numbered .toml, and a draft must not reach a learner.
    path = content.CONTENT_DIR / lang / f"{u.order:02}.toml.draft"
    if path.exists():
        raise SystemExit(f"{path.name} is already there. Delete it first to start again.")
    path.write_text(skeleton(unit_id), encoding="utf-8")
    return path


def status() -> str:
    out = []
    for lang in LANGS:
        have, todo, ps = taught(lang), to_write(lang), packs(lang)
        n_units = sum(len(u.words) for u in todo)
        n_packs = sum(len(p.words) for p in ps)
        out += ["Japanese",
                f"  written   {len(written(lang)):3} units, {len(have)} words, {len(content.stories(lang))} stories",
                f"  planned   {len(todo):3} units, {n_units} words",
                f"            {len(ps):3} word packs, {n_packs} words",
                f"            {len(planned_stories(lang)):3} stories,"
                f" {sum(len(s.phrases) for s in phrasebook(lang))} phrasebook phrases",
                f"  together      {len(have) + n_units + n_packs} words"]
        for level in ("A2", "B1"):
            last = max(u.order for u in planned_units(lang) if u.raw["level"] == level)
            out.append(f"  by the end of {level}: {len(words_by(last, lang))} words"
                       + (f", {len(taught_kanji(last))} kanji" if lang == "ja" else ""))
        if todo:
            waiting = [u.id for u in todo if draft(u.id)]
            if waiting:
                out.append(f"  drafted, not published: {waiting[0]} to {waiting[-1]}")
            following = next((u for u in todo if not draft(u.id)), None)
            if following:
                out.append(f"  next to write: {following.id} {following.title}")
    return "\n".join(out)


def reword() -> list[str]:
    """Write the waiting rewordings into the course: what learners read from then on."""
    done = content.rewrites("ja")
    for r in done:
        path = content.CONTENT_DIR / "ja" / r.file
        text = path.read_text("utf-8")
        if text.count(r.was) != 1:
            raise SystemExit(f"{r.file} has changed: look for this by hand, then start again.\n{r.was}")
        path.write_text(text.replace(r.was, r.now), "utf-8", newline="\n")
    (content.DRAFTS_DIR / "ja" / "rewrites.toml").unlink(missing_ok=True)
    content.try_drafts(False)
    return sorted({r.file for r in done})


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("do", choices=["status", "check", "brief", "new", "reword"])
    p.add_argument("unit", nargs="?", help="for brief and new, e.g. ja-15")
    a = p.parse_args()
    if a.do in ("brief", "new") and not a.unit:
        p.error(f"{a.do} needs a unit, e.g. ja-15")
    if a.do == "status":
        print(status())
    elif a.do == "brief":
        print(brief(a.unit))
    elif a.do == "new":
        print(f"Started {new(a.unit)}. Fill in every TODO, then rename it to NN-name.toml.")
    elif a.do == "reword":
        print("\n".join(["Changed:", *reword(), "Now run the tests, and update docs/review/japanese.md."]))
    else:
        problems = [f"{lang}  {x}" for lang in LANGS for x in check(lang)]
        print("\n".join(problems) or "The plan is in order.")
        sys.exit(bool(problems))


if __name__ == "__main__":
    # A Windows window can't always print kana or ¿.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
