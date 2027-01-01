"""The grammar page: every note the learner has met, found by what they want to say, and what a note alone can't
give: pairs that are easy to mix up, the small words with their jobs, and the verbs in one table (docs/GRAMMAR.md).

The notes come from the units. content/<lang>/grammar.toml only arranges them: its sentences are ones the lessons
teach, with their English from there, so nothing on the page is new to who sees it. Spanish asks who does it, so its
table has people; Japanese asks what the ending says and which small word follows, so its table has forms."""

import random
import re
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from app import billing
from app.auth import current_user
from app.course import content
from app.course.exercises import Ctx, gap, part, said
from app.languages import LANGUAGES, variant_state, variants
from app.tutor.ruby import _romaji as romaji

router = APIRouter(prefix="/api")
User = Annotated[str, Depends(current_user)]

CHOICE = re.compile(r"\[([^\]]+)\]")  # [right|wrong|wrong]
JAPANESE = re.compile(r"[぀-ヿ㐀-鿿々]+")
# Alone in a note, without the sentence that tells how it is read.
ALONE = {"〜時": "じ", "〜分": "ふん", "何": "なに"}


class Topic(BaseModel):
    title: str
    notes: list[tuple[str, str]]  # "es-02/0", and what it lets you say


class Side(BaseModel):
    name: str
    when: str
    lines: list[str] = Field(min_length=2)


class Pair(BaseModel):
    """Two things English says alike, or nearly."""
    id: str
    title: str
    notes: list[str] = Field(min_length=1)  # it shows once all of these are met
    ask: str  # the question that decides it
    trap: str
    sides: list[Side] = Field(min_length=2, max_length=2)


class Job(BaseModel):
    does: str
    line: str
    note: str | None = None


class SmallWord(BaseModel):
    word: str
    jobs: list[Job] = Field(min_length=1)


class Order(BaseModel):
    """How a sentence is put together, piece by piece."""
    class Built(BaseModel):
        pieces: list[tuple[str, str]]

    title: str
    intro: str
    lines: list[Built]


class Tab(BaseModel):
    id: str
    title: str
    says: str
    rows: list[tuple[str, str, str, str]]  # its name, in English, what the voice says before it, the note that teaches it


class Verb(BaseModel, extra="allow"):
    verb: str
    en: str
    kind: str
    after: int

    def said_in(self, tab: str) -> list[str]:
        return (self.model_extra.get(tab) or "").split()


class Table(BaseModel):
    title: str
    intro: str
    about: str
    tabs: list[Tab]
    verbs: list[Verb]


class Shelf(BaseModel):
    topics: list[Topic]
    pairs: list[Pair]
    words: list[SmallWord]
    table: Table
    order: Order | None = None


@content.made_once
def shelf(lang: str) -> Shelf | None:
    return next((Shelf.model_validate(d) for d in content._read(lang, "grammar.toml")), None)


@content.made_once
def taught(lang: str, variant: str | None) -> dict[str, tuple[str, int]]:
    """Every sentence of the lessons: its English, and the first unit that has it."""
    out: dict[str, tuple[str, int]] = {}
    for u in content.units(lang, variant):
        lines = [(w.example, w.example_en) for w in u.words]
        for g in u.grammar:
            lines += [*g.examples, *((c.sentence.replace("___", c.options[c.answer]), c.en) for c in g.practice)]
        lines += [(x.text, x.en) for x in (*u.phrases, *u.dialogue, *(line for s in u.scenes for line in s.lines))]
        for text, en in lines:
            out.setdefault(text, (en, u.order))
    return out


def plain(line: str) -> str:
    return CHOICE.sub(lambda m: m[1].split("|")[0], line)


def _question(lang: str, c: content.Cloze) -> dict:
    """As in the lessons; the page shuffles the choices."""
    return gap(Ctx(lang, random.Random(c.sentence)), c)


def _line(lang: str, variant: str | None, line: str, why: str) -> dict:
    """A taught sentence with its word marked, and the same one as a question."""
    m = CHOICE.search(line)
    options = m[1].split("|")
    whole = plain(line)
    en, unit = taught(lang, variant)[whole]
    cuts = [(0, m.start()), (m.start(), m.start() + len(options[0])), (m.start() + len(options[0]), len(whole))]
    return {
        "unit": unit, "line": said(lang, whole), "en": en,
        "pieces": [{**part(lang, whole, a, b), "mark": i == 1} for i, (a, b) in enumerate(cuts) if a < b],
        "quiz": _question(lang, content.Cloze(sentence=line[:m.start()] + "___" + line[m.end():], options=options,
                                             answer=0, en=en, explain=why)),
    }


def rich(lang: str, text: str) -> list[dict]:
    """A note in pieces: {"t", "b"/"i"}, and for Japanese its words apart, with furigana."""
    out: list[dict] = []
    for m in re.finditer(r"\*\*(.+?)\*\*|\*(.+?)\*|([^*]+)", " ".join(text.split())):
        words = next(g for g in m.groups() if g is not None)
        style = {"b": True} if m[1] else {"i": True} if m[2] else {}
        at = 0
        for j in JAPANESE.finditer(words) if lang == "ja" else ():
            if words[at:j.start()]:
                out.append({"t": words[at:j.start()], **style})
            alone = ALONE.get(words[max(j.start() - 1, 0):j.end()]) or ALONE.get(j[0])
            ruby = [{"t": j[0], "furi": alone, "roma": None}] if alone else said(lang, j[0]).get("ruby")
            out.append({"t": j[0], "ruby": ruby, "lang": lang, **style})
            at = j.end()
        if words[at:]:
            out.append({"t": words[at:], **style})
    return out


def _lesson(unit: content.Unit) -> str:
    """The lesson that teaches the unit's notes."""
    return next((s.lesson for s in unit.scenes if s.grammar), "grammar")


@content.made_once
def _notes(lang: str, variant: str | None) -> dict[str, dict]:
    out = {}
    for u in content.units(lang, variant):
        for i, g in enumerate(u.grammar):
            out[f"{u.id}/{i}"] = {
                "id": f"{u.id}/{i}", "title": g.title, "name": rich(lang, g.title), "ask": "",
                "unit": {"id": u.id, "order": u.order, "title": u.title, "title_en": u.title_en, "lesson": _lesson(u)},
                "body": rich(lang, g.explanation),
                "examples": [{"line": said(lang, t), "en": en} for t, en in g.examples],
                "quiz": [_question(lang, c) for c in g.practice],
            }
    return out


@content.made_once
def _topics(lang: str, variant: str | None) -> tuple[tuple[str, tuple[dict, ...]], ...]:
    notes, placed = _notes(lang, variant), shelf(lang).topics
    out = [(t.title, tuple({**notes[ref], "ask": ask} for ref, ask in t.notes if ref in notes)) for t in placed]
    rest = tuple(n for ref, n in notes.items() if ref not in {ref for t in placed for ref, _ in t.notes})
    return (*out, ("More", rest)) if rest else tuple(out)


@content.made_once
def _pairs(lang: str, variant: str | None) -> tuple[dict, ...]:
    return tuple({
        "id": p.id, "title": p.title, "name": rich(lang, p.title), "notes": p.notes, "ask": p.ask, "trap": rich(lang, p.trap),
        "sides": [{"name": said(lang, s.name), "when": s.when,
                   "lines": [_line(lang, variant, line, f"{s.name}: {s.when}") for line in s.lines]} for s in p.sides],
    } for p in shelf(lang).pairs)


@content.made_once
def _words(lang: str, variant: str | None) -> tuple[dict, ...]:
    return tuple({
        "word": said(lang, w.word),
        "jobs": [{"does": j.does, "note": j.note, **_line(lang, variant, j.line, f"{plain_word(j.line)}: {j.does}")} for j in w.jobs],
    } for w in shelf(lang).words)


def plain_word(line: str) -> str:
    return CHOICE.search(line)[1].split("|")[0]


def _rows(tab: Tab, variant: str | None) -> list[tuple[int, tuple[str, str, str, str]]]:
    """The people or forms of a tab; vosotros is for the Spanish of Spain."""
    return [(i, r) for i, r in enumerate(tab.rows) if r[0] != "vosotros" or variant == "es-ES"]


def _cell(lang: str, form: str, before: str) -> dict:
    whole, cut = form.replace("|", ""), form.find("|")
    at = max(cut, 0)
    line = said(lang, whole)
    if lang == "ja":  # one word, which the reader of whole sentences would cut up (mata nai)
        kana = "".join(s["furi"] or s["t"] for s in line.get("ruby", [{"t": whole, "furi": None}]))
        line["roma"] = re.sub(r"(desu|deshita)$", r" \1", romaji(kana))
    return {"say": f"{before} {whole}".strip(), "whole": cut < 0, "line": line,
            "pieces": [{**part(lang, whole, a, b), "mark": mark} for a, b, mark in ((0, at, False), (at, len(whole), True)) if a < b]}


@content.made_once
def _table(lang: str, variant: str | None) -> dict:
    t = shelf(lang).table
    return {
        "title": t.title, "intro": rich(lang, t.intro), "about": t.about,
        "tabs": [{"id": tab.id, "title": tab.title, "says": tab.says,
                  "rows": [{"name": r[0], "en": r[1], "note": r[3]} for _, r in _rows(tab, variant)]} for tab in t.tabs],
        "verbs": [{"verb": said(lang, v.verb), "en": v.en, "kind": v.kind, "after": v.after, "forms": {
            tab.id: [_cell(lang, v.said_in(tab.id)[i], r[2]) for i, r in _rows(tab, variant)] for tab in t.tabs if v.said_in(tab.id)
        }} for v in t.verbs],
    }


@content.made_once
def _order(lang: str, variant: str | None) -> dict | None:
    o = shelf(lang).order
    return None if o is None else {"title": o.title, "intro": rich(lang, o.intro), "lines": [
        {"unit": taught(lang, variant)[text][1], "line": said(lang, text), "en": taught(lang, variant)[text][0],
         "pieces": [{"line": said(lang, t), "en": en} for t, en in b.pieces]}
        for b in o.lines for text in [" ".join(t for t, _ in b.pieces).replace("、 ", "、")]]}


def sayings(lang: str) -> set[str]:
    """What the page may ask the voice for and the lessons don't have: the verbs of the table."""
    if shelf(lang) is None:
        return set()
    return {c["say"] for v in [v.code for v in variants(lang)] or [None] for verb in _table(lang, v)["verbs"]
            for cells in verb["forms"].values() for c in cells}


def met(lang: str, variant: str | None, done: dict, known: set[str] | frozenset[str], access: billing.Access) -> set[str]:
    """The notes a learner has had: in a lesson, or before they came here. Not those of a locked unit."""
    # From the units, not from _notes: the home page only counts them, and needn't wait for the Japanese to be read.
    return {f"{u.id}/{i}" for u in content.units(lang, variant) if u.grammar
            and (f"{u.id}/{_lesson(u)}" in done or u.id in known) and not access.locked(u.id, lang) for i in range(len(u.grammar))}


@router.get("/grammar")
def grammar(request: Request, user: User, lang: str = "es") -> dict:
    """Notes not met yet come with their title and unit only, so a search can say where they wait.
    All the rest is cut down to what the learner has met."""
    if lang not in LANGUAGES or shelf(lang) is None:
        raise HTTPException(400, "No course for that language yet.")
    store = request.app.state.store
    state = variant_state(lang, store.get_variant(user, lang))
    variant, access = state["variant"], billing.access(request, user, lang)
    mine = met(lang, variant, store.lesson_progress(user, lang), set(store.known_items(user, lang)), access)
    units = {_notes(lang, variant)[ref]["unit"]["order"] for ref in mine}

    def open_lines(lines: list[dict]) -> list[dict]:
        return [x for x in lines if x["unit"] in units]

    pairs = [{**p, "sides": [{**s, "lines": open_lines(s["lines"])} for s in p["sides"]]}
             for p in _pairs(lang, variant) if set(p["notes"]) <= mine]
    words = [{**w, "jobs": jobs} for w in _words(lang, variant)
             if (jobs := [j if j["note"] in mine else {**j, "note": None} for j in open_lines(w["jobs"])])]
    table, order = _table(lang, variant), _order(lang, variant)
    tabs = []
    keep: dict[str, list[int]] = {}
    for tab in table["tabs"]:
        keep[tab["id"]] = [i for i, r in enumerate(tab["rows"]) if r["note"] in mine]
        if keep[tab["id"]]:
            tabs.append({**tab, "rows": [tab["rows"][i] for i in keep[tab["id"]]]})
    verbs = [{**v, "forms": {t["id"]: [v["forms"][t["id"]][i] for i in keep[t["id"]]] for t in tabs if t["id"] in v["forms"]}}
             for v in table["verbs"] if v["after"] in units]
    built = open_lines(order["lines"]) if order else []
    return {
        "lang": lang, **state, "met": len(mine),
        "topics": [{"title": title, "notes": [
            {**n, "met": True} if n["id"] in mine else
            {**{k: n[k] for k in ("id", "title", "name", "ask", "unit")}, "met": False, "locked": access.locked(n["unit"]["id"], lang)}
            for n in notes]} for title, notes in _topics(lang, variant)],
        "pairs": [p for p in pairs if all(s["lines"] for s in p["sides"])],
        "words": words,
        "table": {**table, "tabs": tabs, "verbs": verbs} if tabs and verbs else None,
        "order": {**order, "lines": built} if built else None,
    }
