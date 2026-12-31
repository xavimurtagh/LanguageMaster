"""The plan for the rest of the course: what is built, drafted and outlined, and whether it holds together.

    python scripts/plan.py                what there is, stage by stage
    python scripts/plan.py check          look for words planned twice, places that don't exist, broken drafts
    python scripts/plan.py where dejar    where a word is taught, drafted or planned
    python scripts/plan.py gaps 1500      which of the 1,500 most frequent words nobody teaches
    python scripts/plan.py new es-33      start a unit from its outline, as a draft
    python scripts/plan.py publish es-23  move a draft into the course, and say what else to do

Drafts are in backend/drafts: the same folders as the course (app/course/content), read by the app only
with LM_DRAFTS=true. Outlines are in backend/drafts/<language>/plan. The plan itself: docs/COURSE_PLAN.md.
"""

import argparse
import json
import re
import shutil
import sys
import tomllib
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from pydantic import BaseModel, ConfigDict, Field  # noqa: E402

from app.course import content  # noqa: E402

PLAN = content.DRAFTS_DIR / "es" / "plan"
_ARTICLE = re.compile(r"^(el|la|los|las|un|una) ")


class Planned(BaseModel):
    model_config = ConfigDict(extra="forbid")  # a misspelled key is an error, not silence


class Episode(Planned):
    id: str
    title: str
    title_en: str
    can_do: str
    happens: str
    ends_on: str
    grammar: list[str] = Field(min_length=1)
    sound: str
    region: str
    mission: str
    again: list[str] = Field(default_factory=list)  # B2 draws on everything
    words: list[tuple[str, str]] = Field(min_length=10)
    field_title: str
    field: list[tuple[str, str]] = Field(min_length=15)
    more: list[tuple[str, str]] = Field(default_factory=list)  # frequent words that had no place yet


class Season(Planned):
    id: str
    level: str
    title: str
    title_en: str
    about: str
    episodes: list[Episode] = Field(min_length=8, max_length=8)


class Beat(Planned):
    unit: int
    shape: str
    people: list[str]
    happens: str
    ends_on: str
    mission: str


class Stage(Planned):
    id: str
    title: str
    units: tuple[str, str]
    packs: list[str]
    words: int
    share: int
    hours: tuple[int, int]
    can_do: str
    proof: str


def load(name: str) -> dict:
    return tomllib.loads((PLAN / name).read_text("utf-8"))


def seasons() -> list[Season]:
    return [Season.model_validate(load(p.name)) for p in sorted(PLAN.glob("season*.toml"))]


def episodes() -> list[Episode]:
    return [e for s in seasons() for e in s.episodes]


def number(unit_id: str) -> int:
    """The order of a unit or an episode: B1 and B2 follow the 32 units of A1 and A2."""
    ids = [e.id for e in episodes()]
    return 33 + ids.index(unit_id) if unit_id in ids else int(unit_id.split("-")[1])


def plain(term: str) -> str:
    """A word without what the plan and the course write around it."""
    return _ARTICLE.sub("", re.sub(r"\(.*?\)|[¿?¡!….,]", "", term).strip().lower()).strip()


class Taught(BaseModel):
    word: str
    meaning: str
    where: str
    state: str  # built, drafted or planned


def taught() -> list[Taught]:
    """Every word of the course and of the plan, in the order a learner meets them."""
    out = []
    content.try_drafts(False)
    built = {u.id for u in content.units("es")} | {p.id for p in content.packs("es")}
    content.try_drafts()
    for item in (*content.units("es"), *content.packs("es")):
        state = "built" if item.id in built else "drafted"
        out += [Taught(word=w.term, meaning=w.meaning, where=item.id, state=state) for w in item.words]
    for e in episodes():
        if content.unit(f"es-{number(e.id)}"):
            continue  # already written: counted above
        out += [Taught(word=w, meaning=m, where=e.id, state="planned") for w, m in (*e.words, *e.field, *e.more)]
    return out


def problems() -> list[str]:
    """What doesn't hold together. Bad files stop earlier, with an error of their own."""
    out = []
    first: dict[str, Taught] = {}
    for t in taught():
        before = first.setdefault(plain(t.word), t)
        if before is not t and t.state == "planned":
            out.append(f"{t.where}: {t.word} is already in {before.where} ({before.word} = {before.meaning})")
    eps = episodes()
    known = {e.id for e in eps} | {u.id for u in content.units("es")}
    for group in load("grammar.toml")["groups"]:
        for point, _, places in group["points"]:
            out += [f"grammar.toml: {point}: there is no {p}" for p in places if p not in known]
    beats = [Beat.model_validate(b) for b in load("beats.toml")["beats"]]
    for u in content.units("es"):
        if u.order <= 32 and not u.scenes and u.order not in {b.unit for b in beats}:
            out.append(f"beats.toml: nothing for unit {u.order}")
    pairs = load("regional.toml")["words"]
    out += [f"regional.toml: {p}: Latin America, Spain and English, please" for p in pairs if len(p) != 3]
    said = [p[0] for f in load("phrases.toml")["functions"] for p in f["phrases"]]
    people = {p["name"] for p in load("story.toml")["people"]}
    told = known | {s.id for s in content.stories("es")}
    out += [f"story.toml: {g['who']}'s joke: there is no {s}" for g in load("story.toml")["gags"]
            for s in (*g["seen"], g["pays_off"]) if s not in told]
    out += [f"beats.toml: unit {b.unit}: who is {p}?" for b in beats for p in b.people
            if p[0].isupper() and p not in people | {"Javier"}]
    stages = [Stage.model_validate(s) for s in load("stages.toml")["stages"]]
    out += [f"stages.toml: {s.id}: there is no {u}" for s in stages for u in s.units if u not in known]
    ends = [p for s in stages for p in s.packs]
    if ends and (ends[0], ends[-1]) != (content.packs("es")[0].id, content.packs("es")[-1].id):
        out.append(f"stages.toml: the packs run from {content.packs('es')[0].id} to {content.packs('es')[-1].id}")
    families = {s.family for s in content.sentences("es")}
    out += [f"sentences: there is no family {f}" for f in sorted(families - set(content.families("es")))]
    out += [f"families.toml: nothing in {f}" for f in sorted(set(content.families("es")) - families)]
    if len(said) < 200:
        out.append("phrases.toml: fewer than 200 phrases")
    return out


def stage_of(where: str) -> str:
    if "-b" in where:
        return where.split("-")[1].upper()
    if where.startswith("es-p"):
        after = next(p.after for p in content.packs("es") if p.id == where)
        return "A1" if after <= 12 else "A2"
    n = int(where.split("-")[1])
    return "A1" if n <= 12 else "A2" if n <= 32 else "B1" if n <= 56 else "B2"


def status() -> str:
    words = taught()

    def count() -> dict[str, int]:
        return {"units": len(content.units("es")), "stories": len(content.stories("es")),
                "word packs": len(content.packs("es")), "sound cards": len(content.sounds("es")),
                "phrasebook sentences": sum(len(s.phrases) for s in content.phrasebook("es")),
                "sentences for Review": len(content.sentences("es"))}

    content.try_drafts(False)
    live = count()
    content.try_drafts()
    drafted = {what: n - live[what] for what, n in count().items()}
    lines, total = [], 0
    for name, counts in (("live", live), ("drafted", drafted)):
        lines.append(f"Spanish, {name}: " + ", ".join(f"{n} {what}" for what, n in counts.items() if n))
    lines.append("")
    lines.append(f"{'':4}{'live':>7}{'drafted':>9}{'outlined':>10}{'in all':>8}{'goal':>7}{'follows':>9}")
    for stage in load("stages.toml")["stages"]:
        here = [t.state for t in words if stage_of(t.where) == stage["id"]]
        total += len(here)
        lines.append(f"{stage['id']:4}{here.count('built'):>7}{here.count('drafted'):>9}"
                     f"{here.count('planned'):>10}{total:>8}{stage['words']:>7}{stage['share']:>8}%")
    lines.append("(words to learn; “in all” adds the stages before; “follows” is how much of film dialogue the goal covers)")
    return "\n".join(lines)


def where(word: str) -> list[str]:
    asked = plain(word)
    hits = [f"{t.state:8} {t.where:9} {t.word} = {t.meaning}" for t in taught() if asked in plain(t.word).split()]
    for f in load("phrases.toml")["functions"]:
        hits += [f"phrase   {f['id']:9} {p[0]} = {p[1]}" for p in f["phrases"] if asked in plain(p[0]).split()]
    return hits


def gaps(top: int) -> list[str]:
    """The most frequent words that are neither taught nor planned, most frequent first."""
    words = [t.word for t in taught()]
    words += [w.term for i in (*content.units("es", "es-ES"), *content.packs("es", "es-ES")) for w in i.words]
    known = {x for w in words for part in w.split("/") for x in plain(part).split()}
    known |= {x.removesuffix("se") for x in known}
    rows = [line.split() for line in (PLAN / "frequent.txt").read_text("utf-8").splitlines()
            if line and not line.startswith("#")]
    return [forms[0] for forms in rows[:top] if not known & set(forms)]


def scaffold(unit_id: str) -> Path:
    """A draft unit with what its outline already decides; the sentences are left to write."""
    n = number(unit_id)
    outline = next((e for e in episodes() if number(e.id) == n), None)
    if outline is None:
        raise SystemExit(f"There is no outline for {unit_id}. Outlines: es-33 to es-{32 + len(episodes())}.")
    path = content.DRAFTS_DIR / "es" / "unfinished" / f"{n}.toml"
    if path.exists() or content.unit(f"es-{n}"):
        raise SystemExit(f"es-{n} has already been started.")

    def q(text: str) -> str:
        return json.dumps(text, ensure_ascii=False)

    level = next(s.level for s in seasons() if outline in s.episodes)
    out = [f"# {label}: {text}" for label, text in (
        ("What happens", outline.happens), ("Ends on", outline.ends_on), ("Mission", outline.mission),
        ("Sound", outline.sound), ("Region", outline.region), ("Comes back", "; ".join(outline.again)),
        (f"Word pack to write beside it, {outline.field_title}", ", ".join(w for w, _ in outline.field)))]
    out += ["", f'id = "es-{n}"', f"order = {n}", f"level = {q(level)}", f"title = {q(outline.title)}",
            f"title_en = {q(outline.title_en)}", f"can_do = {q(outline.can_do)}"]
    for word, meaning in outline.words:
        out += ["", "[[words]]", f"term = {q(word)}", f"meaning = {q(meaning)}", 'example = ""', 'example_en = ""']
    for point in outline.grammar:
        out += ["", "[[grammar]]", f"title = {q(point)}", 'explanation = ""', "examples = []"]
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(out) + "\n", "utf-8")
    return path


def find_draft(what: str) -> Path:
    lang = what[:2] if "-" in what else "es"  # phrasebook, sounds
    folder = content.DRAFTS_DIR / lang
    for path in sorted(folder.rglob("*.toml")):
        if path.relative_to(folder).parts[0] in ("plan", "unfinished"):
            continue
        if path.stem == what.removeprefix(f"{lang}-") or tomllib.loads(path.read_text("utf-8")).get("id") == what:
            return path
    raise SystemExit(f"There is no draft called {what}. Units: es-23; packs: es-p01; stories: es-s12; phrasebook (ja-phrasebook); sentences; sounds.")


def publish_sentences() -> list[str]:
    """Move the sentences for Review into the course: those whose unit is there."""
    content.try_drafts(False)
    live = {u.order for u in content.units("es")}
    here, there = (folder / "es" / "sentences" for folder in (content.DRAFTS_DIR, content.CONTENT_DIR))
    go = [p for p in sorted(here.glob("*.toml")) if p.stem == "families" or int(p.stem) in live]
    if not any(p.stem != "families" for p in go):
        raise SystemExit("There are no more sentences for the units in the course.")
    there.mkdir(parents=True, exist_ok=True)
    for path in go:
        shutil.move(path, there / path.name)
    content.try_drafts(False)
    return [f"Moved {len(content.sentences('es'))} sentences. Now:", "- run the tests: .venv/bin/pytest",
            "- look at Review as a learner who has finished a unit or two",
            "- after publishing another unit, do this again for its sentences",
            "- update the numbers in docs/HANDOFF.md and README.md"]


def publish(what: str) -> list[str]:
    """Move a draft into the course. A unit goes only when the one before it is there."""
    if what == "sentences":
        return publish_sentences()
    path = find_draft(what)
    lang = path.relative_to(content.DRAFTS_DIR).parts[0]
    data = tomllib.loads(path.read_text("utf-8"))
    content.try_drafts(False)
    live = {u.order for u in content.units(lang)}
    needs = data.get("after", data.get("order", 0) - 1)
    if "id" in data and needs and needs not in live:
        raise SystemExit(f"{what} needs unit {needs} first, and that isn't in the course yet.")
    target = content.CONTENT_DIR / path.relative_to(content.DRAFTS_DIR)
    if target.exists():
        raise SystemExit(f"{target.name} is already in the course.")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(path, target)
    content.try_drafts(False)
    todo = [f"Moved to {target.relative_to(BACKEND)}. Now:", "- run the tests: .venv/bin/pytest"]
    kind = path.parent.name if path.parent.name in ("packs", "stories") else path.stem
    if kind == "stories":
        todo.append("- add its id to test_both_courses_have_stories (tests/test_stories.py)")
    elif kind == "phrasebook":
        todo += ["- the page and the card on the home page are there now: look at them",
                 "- make the PDFs again without the words about a first draft: scripts/phrasebook_pdf.py",
                 "- make its sound ahead of time on the server: scripts/make_sound.py"]
    elif kind in ("packs", "sounds"):
        todo.append(f"- nothing in the app shows {kind} yet: build that screen first (docs/COURSE_PLAN.md)")
    else:
        todo += ["- draw its picture in frontend/components/Motif.tsx (until then it shows a book)",
                 "- say which goals it serves in app/course/goals.py, if any"]
    return todo + ["- update the numbers in docs/HANDOFF.md and README.md",
                   "- add its open questions to the list for a native speaker in docs/review"]


def main() -> int:
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("do", nargs="?", default="status", choices=("status", "check", "where", "gaps", "new", "publish"))
    ask.add_argument("what", nargs="?")
    args = ask.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # Windows windows aren't by default
    if args.do in ("where", "new", "publish") and not args.what:
        ask.error(f"{args.do} what? For example: {dict(where='dejar', new='es-33', publish='es-23')[args.do]}")
    if args.do == "status":
        print(status())
    elif args.do == "check":
        found = problems()
        print("\n".join(found) or "Everything holds together.")
        return 1 if found else 0
    elif args.do == "where":
        print("\n".join(where(args.what)) or f"Nobody teaches {args.what} yet.")
    elif args.do == "gaps":
        missing = gaps(int(args.what or 1000))
        print(f"{len(missing)} of the {args.what or 1000} most frequent words are in no unit, pack or outline:")
        print(", ".join(missing))
    elif args.do == "new":
        print(f"Started {scaffold(args.what).relative_to(BACKEND)}. When it is written, move it up one folder.")
    else:
        print("\n".join(publish(args.what)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
