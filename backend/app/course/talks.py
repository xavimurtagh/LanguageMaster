"""What Listen can play: the conversations a learner has met, and which of them come next.

Nothing is written for it. Whatever has people talking in the course is a talk: the scenes of a
unit, its closing conversation, a story, and the conversation of a word pack."""

from collections.abc import Mapping
from dataclasses import dataclass

from app.billing import Access
from app.course import content, exercises
from app.languages import CastVoice, LanguageConfig, language_config
from app.store import Store

ROUND = 240  # seconds: a few minutes, from the bus stop to the bus
ENOUGH = 40  # with less than this there is nothing to sit down for yet
_LETTERS = {"es": 14.5, "ja": 7.0}  # a second at natural speed; measured for Spanish
_PER_LINE, _PER_TALK = 0.55, 2.0  # the silence around them (sound.py)


@dataclass(frozen=True)
class Talk:
    id: str  # as its lesson is called when finished: "es-01/words1", "story/es-s1"; or "pack/<id>"
    unit: content.Unit  # the unit whose words it needs
    kind: str  # "scene", "talk" or "story"
    title: str
    setting: str
    lines: tuple[content.Line, ...]
    pictures: tuple[dict, ...]
    words: frozenset[str] = frozenset()  # a pack's: all of them have to be met first

    @property
    def voices(self) -> list[CastVoice]:
        return [exercises.voice_of(l.speaker) for l in self.lines]

    @property
    def spoken(self) -> list[tuple[LanguageConfig, str]]:
        """Its lines, each with the voice that says it, for sound.py."""
        return [(language_config(self.unit.lang, self.unit.variant, v), l.text) for v, l in zip(self.voices, self.lines)]

    @property
    def seconds(self) -> float:
        """About how long it takes, for before it is made."""
        letters = sum(len(l.text.replace(" ", "")) if self.unit.lang == "ja" else len(l.text) for l in self.lines)
        return letters / _LETTERS.get(self.unit.lang, 14.0) + _PER_LINE * len(self.lines) + _PER_TALK


def _pictures(lines: list, art: str) -> tuple[dict, ...]:
    """Who is there with every line: the one who talks and the one they talk to, always on the same
    side. `time` separates the moments of a scene."""
    side = {name: i for i, name in enumerate(dict.fromkeys(l.speaker for l in lines))}
    out = []
    for i, l in enumerate(lines):
        time = getattr(l, "time", None)
        nearest = sorted((o for o in range(len(lines)) if getattr(lines[o], "time", None) == time), key=lambda o: (abs(o - i), o))
        other = next((lines[o].speaker for o in nearest if lines[o].speaker != l.speaker), None)
        who = sorted({l.speaker, *([other] if other else [])}, key=side.__getitem__)
        out.append({"art": art, "time": time, "who": who, "speaker": l.speaker})
    return tuple(out)


@content.made_once
def all_talks(lang: str, variant: str | None = None) -> tuple[Talk, ...]:
    """Every talk of a course, in its order."""
    out = []
    for u in content.units(lang, variant):
        for s in u.scenes:
            out.append(Talk(f"{u.id}/{s.lesson}", u, "scene", s.title, s.setting, tuple(s.lines), _pictures(s.lines, s.art)))
        if u.dialogue:
            out.append(Talk(f"{u.id}/dialogue", u, "talk", u.title_en, "", tuple(u.dialogue), _pictures(u.dialogue, "plain")))
        for p in content.packs(lang, variant):
            if p.after == u.order and p.listen:
                out.append(Talk(f"pack/{p.id}", u, "talk", p.title_en, "", tuple(p.listen), _pictures(p.listen, "plain"),
                                frozenset(w.term for w in p.words)))
        for s in content.stories(lang, variant):
            if s.after == u.order:
                out.append(Talk(f"story/{s.id}", u, "story", s.title_en, "", tuple(s.panels),
                                tuple(exercises.panel_picture(s, i) for i in range(len(s.panels)))))
    return tuple(out)


def open_to(store: Store, user: str, lang: str, variant: str | None, access: Access) -> list[Talk]:
    """The talks a learner has heard in a lesson or knew all along, and those of the packs whose
    words they have all had in Review; in the order of the course."""
    every = all_talks(lang, variant)
    done, known = store.lesson_progress(user, lang), store.known_items(user, lang)
    words = {c["term"] for c in store.learned(user, lang)} if any(t.words for t in every) else set()

    def met(t: Talk) -> bool:
        if t.words:
            return t.words <= words
        return t.id in done or (t.kind != "story" and t.unit.id in known)

    return [t for t in every if met(t) and not access.locked(t.unit.id, lang)]


def minutes(mine: list[Talk]) -> int | None:
    """How long the next round is, for the home page; None while there is too little."""
    total = sum(t.seconds for t in mine)
    return max(1, round(min(total, ROUND) / 60)) if total >= ENOUGH else None


def next_round(talks: list[Talk], heard: Mapping[str, dict]) -> list[Talk]:
    """About four minutes: first what they haven't heard here yet, the newest first, then what they
    haven't heard for the longest. Played in the order of the course, so the story of its people goes
    forward and the easy ones come first. A unit's scenes stay together: they are one episode."""
    episodes: dict[str, list[Talk]] = {}
    for t in talks:
        episodes.setdefault(t.unit.id if t.kind == "scene" else t.id, []).append(t)
    place = {t.id: i for i, t in enumerate(talks)}

    def turn(episode: list[Talk]):
        last = [heard[t.id]["last"] if t.id in heard else "" for t in episode]
        return min(last), -place[episode[0].id]

    out: list[Talk] = []
    total = 0.0
    for episode in sorted(episodes.values(), key=turn):
        length = sum(t.seconds for t in episode)
        if out and total + length > ROUND * 1.2:
            continue
        out += episode
        total += length
    return sorted(out, key=lambda t: place[t.id])
