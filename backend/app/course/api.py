"""The Learn path API: the course map, lessons, answer checking, completion,
and cached audio for course content."""

from collections.abc import Collection
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field

from app import billing
from app.auth import current_user, fair_use
from app.course import answers, content, exercises, goals, grammar, kana, placement, sound, talks
from app.languages import LANGUAGES, CastVoice, find_variant, language_config, tts_speed, variant_state, variants
from app.tutor.ruby import reading_of

router = APIRouter(prefix="/api")
User = Annotated[str, Depends(current_user)]
MAX_TEXT = 200
MAX_AUDIO_BYTES = 10 * 1024 * 1024
MAX_AGO = 366 * 86400  # a lesson finished without a connection may wait this long to be sent


def _lang(lang: str) -> str:
    if lang not in LANGUAGES or not (content.CONTENT_DIR / lang).is_dir():
        raise HTTPException(400, "No course for that language yet.")
    return lang


def learner_variant(request: Request, user: str, lang: str) -> str | None:
    """The learner's variant of `lang` (their choice, else the default); None if the
    language has none."""
    v = find_variant(lang, request.app.state.store.get_variant(user, lang))
    return v.code if v else None


def _unit_or_404(unit_id: str, request: Request, user: str) -> content.Unit:
    lang = unit_id.split("-")[0]
    variant = learner_variant(request, user, lang) if lang in LANGUAGES else None
    unit = content.unit(unit_id, variant)
    if unit is None:
        raise HTTPException(404, "Unit not found.")
    return unit


def _lesson_list(unit: content.Unit, done: dict, skipped: Collection[str] = ()) -> list[dict]:
    out = []
    for lesson_id, title in exercises.lessons(unit):
        p = done.get(f"{unit.id}/{lesson_id}")
        out.append({"id": lesson_id, "title": title, "done": p is not None,
                    "best": p["best"] if p else None,
                    "skipped": p is None and f"{unit.id}/{lesson_id}" in skipped})
    return out


def _stamped_at(firsts: list[str | None]) -> str | None:
    """When a unit (or kana set) was finished: the moment its last lesson was first
    done, so practising it again later doesn't move the stamp. None if unfinished."""
    if not firsts or None in firsts:
        return None
    return max(firsts)


def _unit_node(
    unit: content.Unit, done: dict, access: billing.Access = billing.Access(), known: Collection[str] = (),
    skipped: Collection[str] = (),
) -> dict:
    lessons = _lesson_list(unit, done, skipped)
    firsts = [(done.get(f"{unit.id}/{l['id']}") or {}).get("first") for l in lessons]
    return {
        "type": "unit",
        "id": unit.id,
        "order": unit.order,
        "level": unit.level,
        "title": unit.title,
        "title_en": unit.title_en,
        "can_do": unit.can_do,
        "after_kana": unit.after_kana,
        "lessons": lessons,
        "done": sum(l["done"] for l in lessons),
        "total": len(lessons),
        "stamped_at": _stamped_at(firsts),
        "locked": access.locked(unit.id, unit.lang),
        "known": unit.id in known,
        "skipped": any(l["skipped"] for l in lessons) and all(l["done"] or l["skipped"] for l in lessons),
    }


def _kana_node(set_id: str, done: dict, known: Collection[str] = (), skipped: Collection[str] = ()) -> dict:
    _sid, title, script, chars = kana.set_by_id(set_id)
    p = done.get(f"kana/{set_id}")
    return {
        "type": "kana",
        "id": set_id,
        "title": title,
        "script": script,
        "chars": [k for k, _ in chars][:6],
        "count": len(chars),
        "done": 1 if p else 0,
        "total": 1,
        "best": p["best"] if p else None,
        "stamped_at": p["first"] if p else None,
        "known": set_id in known,
        "skipped": p is None and f"kana/{set_id}" in skipped,
    }


def course_path(
    lang: str, done: dict, variant: str | None = None, access: billing.Access = billing.Access(),
    known: Collection[str] = (), skipped: Collection[str] = (),
) -> list[dict]:
    """The course in learning order. For Japanese the kana sets come first and
    each unit sits right after the kana set it needs. Kana sets are never locked."""
    units = list(content.units(lang, variant))
    if lang != "ja":
        return [_unit_node(u, done, access, known, skipped) for u in units]
    path = []
    for set_id in kana.SET_IDS:
        path.append(_kana_node(set_id, done, known, skipped))
        path.extend(_unit_node(u, done, access, known, skipped) for u in units if u.after_kana == set_id)
    placed = {n["id"] for n in path}
    path.extend(_unit_node(u, done, access, known, skipped) for u in units if u.id not in placed)
    return path


def _recommended(path: list[dict], last: str | None = None) -> dict | None:
    """The next unfinished step after the lesson they did `last`, so that who jumped ahead isn't sent back to the
    start; then the ones left behind it. If every open one is done, the first locked unit (the home page then
    offers Plus). In Japanese this keeps a free learner on the kana sets that come after a locked unit. What the
    learner knew already or skipped is passed over, though it stays open."""
    steps = [(n, l) for n in path for l in n.get("lessons", [None])]
    at = next((i for i, (n, l) in enumerate(steps) if _item(n, l) == last), -1)
    todo = [(bool(n.get("locked")), i <= at, i) for i, (n, l) in enumerate(steps)
            if not (l or n)["done"] and not n["known"] and not (l or n).get("skipped")]
    if not todo:
        return None
    node, lesson = steps[min(todo)[2]]
    if lesson is None:
        return {"type": "kana", "id": node["id"], "title": node["title"]}
    return {"type": "unit", "id": node["id"], "title": node["title"],
            "lesson": lesson["id"], "lesson_title": lesson["title"], "locked": node["locked"]}


def _item(node: dict, lesson: dict | None) -> str:
    """What a step is called in the learner's progress."""
    return f"{node['id']}/{lesson['id']}" if lesson else f"kana/{node['id']}"


def _last_done(path: list[dict], done: dict, since: str | None) -> str | None:
    """The lesson they did last, unless they chose where to start after it."""
    items = {_item(n, l) for n in path for l in n.get("lessons", [None])}
    last = max((i for i in items if i in done), key=lambda i: done[i]["last"], default=None)
    return last if last and (since is None or done[last]["last"] > since) else None


def _can_replay(unit_id: str, path: list[dict]) -> bool:
    """Then and now: for who finished both units here. Someone placed past the first has no "then"."""
    nodes = {n["id"]: n for n in path}
    both = [nodes.get(unit_id), nodes.get(exercises.REPLAYS.get(unit_id))]
    return all(n and n["stamped_at"] and not n["locked"] for n in both)


@router.get("/learn/course")
def course(request: Request, user: User, lang: str = "es", tz: int = 0) -> dict:
    """`tz`: the learner's minutes east of UTC, so "practised" uses their days."""
    _lang(lang)
    if not -14 * 60 <= tz <= 14 * 60:
        raise HTTPException(400, "tz must be minutes east of UTC")
    store = request.app.state.store
    state = variant_state(lang, store.get_variant(user, lang))
    access = billing.access(request, user, lang)
    done, known = store.lesson_progress(user, lang), store.known_items(user, lang)
    path = course_path(lang, done, state["variant"], access, known, store.skipped(user, lang))
    goal = store.get_goal(user, lang)
    replay = next((u for u in reversed(exercises.REPLAYS) if _can_replay(u, path)), None)
    now = datetime.now(timezone.utc)  # one clock for "today" and the week, even at midnight
    today = (now + timedelta(minutes=tz)).date()
    return {
        "lang": lang, **state, "plan": access.plan, "path": path,
        "recommended": _recommended(path, _last_done(path, done, store.placed_at(user, lang))),
        # The free unit of a learner placed past the free ones.
        "gift": {"unit": access.gift, "used": access.gift_used} if access.gift else None,
        "goal": _goal(lang, goal, state["variant"], done, access, known) if goal else None,
        # The early unit they can hear again at full speed, and the unit that opened it.
        "then": {"unit": replay, "after": exercises.REPLAYS[replay], "done": f"then/{replay}" in done} if replay else None,
        # Minutes of what they have met, ready to be heard without text (listen.py).
        "listen": talks.minutes(talks.open_to(store, user, lang, state["variant"], access)),
        "phrasebook": bool(content.phrasebook(lang)),
        "grammar": len(grammar.met(lang, state["variant"], done, set(known), access)),  # notes they can look up
        # The last 7 local days with any practice, for the week on the home page.
        "today": today.isoformat(),
        "practised": store.practised_days(user, lang, tz, now=now),
    }


@router.get("/learn/unit/{unit_id}")
def unit_overview(unit_id: str, request: Request, user: User) -> dict:
    unit = _unit_or_404(unit_id, request, user)
    done = request.app.state.store.lesson_progress(user, unit.lang)
    roma = (lambda t: answers.ja_romaji(t)) if unit.lang == "ja" else (lambda t: None)
    return {
        **_unit_node(unit, done, billing.access(request, user, unit.lang),
                     request.app.state.store.known_items(user, unit.lang)),
        "lang": unit.lang,
        "words": [{"term": w.term, "roma": roma(w.term), "meaning": w.meaning} for w in unit.words],
        "grammar": [g.title for g in unit.grammar],
    }


def _came_knowing(request: Request, user: str, lang: str) -> bool:
    """They were placed past the first units, by the test or their own word. People in our own test are put
    there without being asked (scripts/tester_page.py), so they are taught like beginners."""
    store = request.app.state.store
    profile = store.get_profile(user, lang)
    return bool(profile and profile["onboarded"]) and exercises.may_guess(store.known_items(user, lang), lang)


@router.get("/learn/lesson/{unit_id}/{lesson}")
def unit_lesson(unit_id: str, lesson: str, request: Request, user: User, seed: int = 0) -> dict:
    unit = _unit_or_404(unit_id, request, user)
    billing.require_unlocked(request, user, unit.id, unit.lang)
    if lesson not in exercises.LESSON_IDS:
        raise HTTPException(404, "Lesson not found.")
    title = dict(exercises.lessons(unit))[lesson]
    return {
        "lang": unit.lang,
        "variant": unit.variant,
        "item": f"{unit.id}/{lesson}",
        "title": title,
        "unit": {"id": unit.id, "order": unit.order, "title": unit.title, "title_en": unit.title_en},
        "items": exercises.unit_lesson(unit, lesson, seed, guess=_came_knowing(request, user, unit.lang)),
    }


def _replay_unit(unit_id: str, request: Request, user: str) -> content.Unit:
    unit = _unit_or_404(unit_id, request, user)
    if unit_id not in exercises.REPLAYS:
        raise HTTPException(404, "There is nothing to hear again here.")
    billing.require_unlocked(request, user, unit.id, unit.lang)
    path = course_path(unit.lang, request.app.state.store.lesson_progress(user, unit.lang), unit.variant,
                       billing.access(request, user, unit.lang))
    if not _can_replay(unit_id, path):
        after = _unit_or_404(exercises.REPLAYS[unit_id], request, user)
        raise HTTPException(403, f"This opens once you have finished units {unit.order} and {after.order}.")
    return unit


@router.get("/learn/then/{unit_id}")
def then_and_now(unit_id: str, request: Request, user: User, seed: int = 0) -> dict:
    """An early unit again, at full speed and without its text. `then`: the first time, as it
    was counted; `helped` is null when it wasn't (never a guess)."""
    unit = _replay_unit(unit_id, request, user)
    store = request.app.state.store
    done, first = store.lesson_progress(user, unit.lang), store.first_helped(user, unit.lang)
    counts = [(first.get(f"{unit.id}/{s.lesson}"), len(s.lines)) for s in unit.scenes]
    known = all(n is not None for n, _ in counts)
    return {
        "lang": unit.lang,
        "variant": unit.variant,
        "item": f"then/{unit.id}",
        "title": "Then and now",
        "unit": {"id": unit.id, "order": unit.order, "title": unit.title, "title_en": unit.title_en},
        "then": {"at": done[f"{unit.id}/{unit.scenes[0].lesson}"]["first"], "lines": sum(n for _, n in counts),
                 "helped": sum(min(n, most) for n, most in counts) if known else None},
        "items": exercises.replay_items(unit, seed),
    }


@router.get("/learn/kana/{set_id}")
def kana_lesson(set_id: str, user: User, seed: int = 0) -> dict:
    found = kana.set_by_id(set_id)
    if found is None:
        raise HTTPException(404, "Kana set not found.")
    return {
        "lang": "ja",
        "item": f"kana/{set_id}",
        "title": found[1],
        "items": exercises.kana_lesson(set_id, seed),
    }


def _story_or_404(story_id: str, request: Request, user: str) -> content.Story:
    lang = story_id.split("-")[0]
    variant = learner_variant(request, user, lang) if lang in LANGUAGES else None
    story = next((s for s in content.stories(lang, variant) if s.id == story_id), None) if lang in LANGUAGES else None
    if story is None:
        raise HTTPException(404, "Story not found.")
    return story


def _shelf_item(s: content.Story, done: dict, access: billing.Access, known: Collection[str]) -> dict:
    unit = _unit_node(content.story_unit(s), done, access, known)
    return {
        "id": s.id, "title": s.title, "title_en": s.title_en, "about": s.about, "goal": s.goal,
        "picture": exercises.panel_picture(s, 0), "done": f"story/{s.id}" in done,
        "unit": {"id": unit["id"], "order": unit["order"], "title": unit["title"],
                 "finished": unit["stamped_at"] is not None or unit["known"]},
        "locked": unit["locked"],
    }


def _goal(lang: str, goal: str, variant: str | None, done: dict, access: billing.Access,
          known: Collection[str]) -> dict:
    """A learner's reason for learning, with its side trips and the units that help it most."""
    return {
        "id": goal, "units": goals.unit_ids(lang, goal),
        "stories": [_shelf_item(s, done, access, known) for s in content.stories(lang, variant) if s.goal == goal],
    }


class GoalIn(BaseModel):
    lang: str
    goal: goals.Goal


@router.put("/learn/goal")
def set_goal(body: GoalIn, request: Request, user: User) -> dict:
    _lang(body.lang)
    store = request.app.state.store
    store.set_goal(user, body.lang, body.goal)
    return _goal(body.lang, body.goal, learner_variant(request, user, body.lang),
                 store.lesson_progress(user, body.lang), billing.access(request, user, body.lang),
                 store.known_items(user, body.lang))


@router.get("/learn/stories")
def stories(request: Request, user: User, lang: str = "es") -> dict:
    _lang(lang)
    variant = learner_variant(request, user, lang)
    done = request.app.state.store.lesson_progress(user, lang)
    known = request.app.state.store.known_items(user, lang)
    access = billing.access(request, user, lang)
    return {
        "lang": lang, "variant": variant, "goal": request.app.state.store.get_goal(user, lang),
        "stories": [_shelf_item(s, done, access, known) for s in content.stories(lang, variant)],
    }


@router.get("/learn/story/{story_id}")
def story(story_id: str, request: Request, user: User, seed: int = 0) -> dict:
    s = _story_or_404(story_id, request, user)
    billing.require_unlocked(request, user, content.story_unit(s).id, s.lang)
    return {
        "lang": s.lang,
        "variant": s.variant,
        "item": f"story/{s.id}",
        "title": s.title,
        "story": {"title_en": s.title_en},
        "items": exercises.story_items(s, seed),
    }


class CheckIn(BaseModel):
    lang: str
    answer: str = Field(max_length=MAX_TEXT)
    accepted: list[str] = Field(min_length=1, max_length=10)
    also: list[str] = Field(default_factory=list, max_length=10)  # the other variant's forms


@router.post("/learn/check")
def check_answer(body: CheckIn, request: Request, user: User) -> dict:
    _lang(body.lang)
    if any(len(a) > MAX_TEXT for a in body.accepted + body.also):
        raise HTTPException(400, "Answer too long.")
    here = find_variant(body.lang, learner_variant(request, user, body.lang))
    there = next((v for v in variants(body.lang) if here and v.code != here.code), None)
    try:
        return answers.check(
            body.lang, body.answer, body.accepted, body.also if there else None,
            here.region if here else None, there.region if there else None,
        )
    except ValueError:
        raise HTTPException(400, "Nothing to compare with.")


@router.post("/learn/mission/{unit_id}/{turn_id}")
async def mission_turn(unit_id: str, turn_id: str, request: Request, user: User,
                       text: str | None = Query(None, max_length=MAX_TEXT)) -> dict:
    """What the learner said (a recording, or `text` if they typed it) and the turn it leads
    to; `go` is null if it can't be made out. Nothing is kept."""
    unit = _unit_or_404(unit_id, request, user)
    billing.require_unlocked(request, user, unit.id, unit.lang)
    turn = next((t for t in unit.mission.turns if t.id == turn_id), None) if unit.mission else None
    if turn is None:
        raise HTTPException(404, "Turn not found.")
    if text is None:
        audio = await request.body()
        if not audio or len(audio) > MAX_AUDIO_BYTES:
            raise HTTPException(400, "Empty or oversized recording.")
        fair_use("assess", user)
        text = await request.app.state.providers[0].transcribe(
            audio, LANGUAGES[unit.lang].stt_code, hint=exercises.may_be_said(turn))
    return {"heard": text.strip(), "go": exercises.fits(turn, text)}


class CompleteIn(BaseModel):
    item: str  # "es-01/words1", "kana/h3", "story/es-s1" or "then/es-01"
    correct: int = Field(ge=0)
    total: int = Field(ge=1, le=500)
    helped: int | None = Field(None, ge=0, le=500)  # lines of the scene they needed explained
    ago: float | None = Field(None, ge=0, le=MAX_AGO)  # seconds since it was finished, if it was sent later


@router.post("/learn/complete")
def complete(body: CompleteIn, request: Request, user: User) -> dict:
    store = request.app.state.store
    head, _, tail = body.item.partition("/")
    cards: list[tuple[str, str | None, str, str]] = []
    if head == "kana":
        if kana.set_by_id(tail) is None:
            raise HTTPException(404, "Kana set not found.")
        lang = "ja"
        cards = [(w, None, m, "") for w, _r, m in exercises.kana_cards(tail)]
    elif head == "story":
        s = _story_or_404(tail, request, user)
        lang = s.lang
        unit = content.story_unit(s)
        billing.require_unlocked(request, user, unit.id, lang)
    elif head == "then":
        unit = _replay_unit(tail, request, user)
        lang = unit.lang
    else:
        unit = _unit_or_404(head, request, user)
        billing.require_unlocked(request, user, unit.id, unit.lang)
        if tail not in exercises.LESSON_IDS:
            raise HTTPException(404, "Lesson not found.")
        lang = unit.lang
        for w in exercises.lesson_terms(unit, tail):
            reading = reading_of(w.term) if lang == "ja" else None
            if reading == w.term:
                reading = None  # all kana already: nothing to add
            cards.append((w.term, reading, w.meaning, w.example))
    correct = min(body.correct, body.total)
    before = store.lesson_progress(user, lang)
    store.complete_lesson(user, lang, body.item, correct, body.total, body.helped, body.ago)
    after = store.lesson_progress(user, lang)
    if head not in ("kana", "then"):
        billing.use_gift(request, user, unit.id, lang)
    added = sum(store.add_card(user, lang, t, r, m, e) for t, r, m, e in cards)
    # Where the learner stands now, for the end-of-lesson screen. `stamped_now`: this
    # lesson finished the unit (or kana set) for the first time, so the stamp is new.
    if head in ("kana", "story", "then"):
        place = {"done": 1, "total": 1, "can_do": None,
                 "stamped_now": body.item not in before, "stamped_at": after[body.item]["first"]}
    else:
        was, now = _unit_node(unit, before), _unit_node(unit, after)
        place = {"done": now["done"], "total": now["total"], "can_do": unit.can_do,
                 "stamped_now": was["stamped_at"] is None and now["stamped_at"] is not None,
                 "stamped_at": now["stamped_at"]}
    return {"ok": True, "cards_added": added, "score": round(correct / body.total, 3), "place": place}


# -- where to start -----------------------------------------------------------


class PlacementIn(BaseModel):
    lang: str
    seed: int = Field(ge=0, lt=2**31)
    background: Literal["some", "chat"]
    answers: list[bool] = Field(default_factory=list, max_length=40)  # so far, in order


@router.post("/learn/placement")
def placement_step(body: PlacementIn, request: Request, user: User) -> dict:
    """The next question of the placement test, or, once it is sure enough, what the
    learner already knows. Finding it out changes nothing: PUT /learn/known does."""
    _lang(body.lang)
    step = placement.step(body.lang, learner_variant(request, user, body.lang), body.seed,
                          body.background, body.answers)
    return {"item": step.item, "asked": step.asked, "most": step.most,
            "known": None if step.item else step.known}


class KnownIn(BaseModel):
    lang: str
    known: list[str] = Field(max_length=200)  # units and kana sets; empty: start from the beginning


@router.put("/learn/known")
def set_known(body: KnownIn, request: Request, user: User) -> dict:
    """What the learner knew before this course: it is passed over, never locked away or
    counted as finished. Also sets the level they are spoken to at."""
    _lang(body.lang)
    known = set(body.known)
    if known - {n["id"] for n in course_path(body.lang, {})}:
        raise HTTPException(400, "Unknown unit or kana set.")
    store = request.app.state.store
    store.set_known_items(user, body.lang, sorted(known))
    level = placement.level_of(body.lang, body.known)
    store.complete_onboarding(user, body.lang, level)
    return {"ok": True, "level": level}


class SkipIn(BaseModel):
    lang: str
    id: str  # a unit, or a kana set
    lesson: str | None = None  # none: all of it that isn't done
    on: bool = True  # false: bring it back


@router.put("/learn/skip")
def skip(body: SkipIn, request: Request, user: User) -> dict:
    """Pass over a lesson or a unit. It isn't counted as finished, and it stays open."""
    store = request.app.state.store
    path = course_path(_lang(body.lang), store.lesson_progress(user, body.lang), learner_variant(request, user, body.lang))
    items = [_item(n, l) for n in path if n["id"] == body.id for l in n.get("lessons", [None])
             if not (l or n)["done"] and (body.lesson is None or (l and l["id"] == body.lesson))]
    if not items and body.on:
        raise HTTPException(400, "There is nothing there to skip.")
    store.set_skipped(user, body.lang, items, body.on)
    return {"ok": True}


# -- audio -------------------------------------------------------------------


# How fast Spanish is said to a learner: by the last unit they have finished a lesson of, or knew
# already. Natural from unit 5 (docs/COURSE_PLAN.md), then a little quicker than that.
PACE = {"es": ((0, 0.8), (3, 0.9), (5, 1.0), (10, 1.1))}


def learner_pace(request: Request, user: str, lang: str) -> float:
    steps = PACE.get(lang)
    if steps is None:
        return tts_speed("A1")
    store = request.app.state.store
    met = {item.split("/")[0] for item in store.lesson_progress(user, lang)} | store.known_items(user, lang)
    reached = max((u.order for u in content.units(lang) if u.id in met), default=0)
    return max(speed for unit, speed in steps if unit <= reached)


@router.get("/audio")
async def audio(
    request: Request, user: User, lang: str, text: str, slow: bool = False, variant: str | None = None,
    voice: CastVoice | None = None, fast: bool = False,
) -> Response:
    """Course audio at the learner's pace (`fast`: at least natural speed), made once and then served from disk. Text outside the
    course still works, but counts towards fair use and isn't kept. The app puts
    `variant` in the address so the browser keeps each accent apart; without it,
    the learner's own variant is used."""
    if lang not in LANGUAGES:
        raise HTTPException(400, "Unknown language.")
    if variant is not None and variant not in {v.code for v in variants(lang)}:
        raise HTTPException(400, "Unknown variant.")
    cfg = language_config(lang, variant or learner_variant(request, user, lang), voice)
    text = text.strip()
    if not text or len(text) > MAX_TEXT:
        raise HTTPException(400, "Pick a sentence of up to 200 characters.")
    pace = learner_pace(request, user, lang)
    speed = 0.7 if slow else max(1.0, pace) if fast else pace
    _stt, _llm, tts = request.app.state.providers
    if text not in exercises.course_texts(lang):
        fair_use("speak", user)
        return sound.in_parts(request, await sound.passing(tts, cfg, text, speed), "audio/wav", {})
    # Another voice than the right one isn't kept, here or in the browser.
    # A day, not longer: the same line comes quicker once they are further on.
    keep = "no-store" if sound.stands_in(tts, cfg) else "private, max-age=86400"
    return sound.in_parts(request, await sound.line(tts, cfg, text, speed), "audio/wav", {"Cache-Control": keep})
