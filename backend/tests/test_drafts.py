"""The drafts (backend/drafts, docs/COURSE_PLAN.md) are held to the same rules as the course,
so that publishing one is moving a file."""

import html
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND / "scripts"))

import content_sheet  # noqa: E402
import plan  # noqa: E402
import reader_pack  # noqa: E402
import reader_sheet  # noqa: E402

from app.course import content  # noqa: E402
from app.course.answers import check_es  # noqa: E402
from app.course.exercises import voice_of  # noqa: E402
from app.pronunciation.es_g2p import word_phones  # noqa: E402
from tests.test_content_sheet import strings  # noqa: E402

SPAIN, LATAM = "es-ES", "es-419"
# Said on one side only. *Piso* and *manta* are said on both, with another meaning or another word beside them.
LATAM_ONLY = {"celular", "carro", "computadora", "boleto", "mesero", "jugo", "papas", "manejar", "refrigerador",
              "enojado", "enojada", "extraño a", "apartamento", "lentes", "billetera", "estacionar", "rentar"}
SPAIN_ONLY = {"móvil", "coche", "ordenador", "billete", "camarero", "zumo", "patatas", "conducir",
              r"(?<!cuánto )vale(?! la pena)",  # OK; ¿cuánto vale? and vale la pena are said everywhere
              "nevera",
              "enfadado", "enfadada", "gafas", "cartera", "aparcar", "alquilar un coche", "vosotros", "habéis", "tenéis",
              "sois", "estáis", "vuestro", "vuestra", "vuestros", "vuestras", "os", "venid", "esperad", "abrid", "queréis"}


@pytest.fixture(autouse=True)
def drafts():
    content.try_drafts()
    yield
    content.try_drafts(False)


_ARTICLE = re.compile(r"^(el|la|los|las) ")


def _words(text: str) -> list[str]:
    return re.findall(r"[a-záéíóúñü]+", text.lower())


def _family(word: str) -> set[str]:
    """How a word may start in its other forms: compr, compra, comprar. Rough on purpose."""
    word = word.translate(str.maketrans("áéíóú", "aeiou")).removesuffix("s")
    return {word[:n] for n in range(min(len(word), max(3, len(word) - 3)), len(word) + 1)}


def test_nothing_drafted_is_in_the_app():
    content.try_drafts(False)
    assert not content.packs("es") and not content.sounds("es")
    assert bool(content.phrasebook("es")) == (content.CONTENT_DIR / "es" / "phrasebook.toml").exists()
    assert not content.sentences("es") and not content.families("es")
    assert all((content.CONTENT_DIR / "es").glob("**/*.toml"))
    live = {p.relative_to(content.CONTENT_DIR) for p in content.CONTENT_DIR.rglob("*.toml")}
    assert not live & {p.relative_to(content.DRAFTS_DIR) for p in content.DRAFTS_DIR.rglob("*.toml")}


def test_the_drafts_pass_the_course_tests():
    """Every test of the course, read with the drafts in it. The one left out counts today's stories."""
    halves = (["tests/test_course.py"],
              ["tests/test_variants.py", "tests/test_stories.py", "tests/test_content_sheet.py",
               "--deselect", "tests/test_stories.py::test_both_courses_have_stories"])
    runs = [subprocess.Popen(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *half], cwd=BACKEND, text=True,
        env={**os.environ, "LM_DRAFTS": "true"}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
    ) for half in halves]  # at the same time: half the wait
    pages = [run.communicate()[0] for run in runs]
    for run, page in zip(runs, pages):
        assert run.returncode == 0, page[-3000:]


def test_the_plan_holds_together():
    assert plan.problems() == []


@pytest.mark.parametrize("variant", [SPAIN, LATAM])
def test_pack_words_come_in_sentences_a_learner_can_read(variant):
    """At most one word in a sentence is new besides the pack's own."""
    hard = []
    packs = content.packs("es", variant)
    assert [p.order for p in packs] == list(range(1, len(packs) + 1))
    assert [p.after for p in packs] == sorted(p.after for p in packs)
    for pack in packs:
        met = {f for u in content.units("es", variant) if u.order <= pack.after
               for text in [x for i in u.words for x in (i.term, i.example)]
               + [t for g in u.grammar for t, _ in g.examples] + [p.text for p in u.phrases]
               + [line.text for line in u.dialogue] for w in _words(text) for f in _family(w)}
        met |= {f for p in packs if p.order <= pack.order for i in p.words
                for text in (i.term, i.example if p is not pack else "") for w in _words(text) for f in _family(w)}
        for item in pack.words:
            new = {w for w in _words(item.example) if not _family(w) & met}
            new -= {w.lower() for w in re.findall(r"(?<=\s)[A-ZÁÉÍÓÚ]\w+", item.example)}  # names
            if len(new) > 1:
                hard.append((pack.id, item.example, sorted(new)))
        met |= {f for i in pack.words for w in _words(i.example) for f in _family(w)}
        for line in pack.listen:
            new = {w for w in _words(line.text) if not _family(w) & met}
            new -= {w.lower() for w in re.findall(r"[A-ZÁÉÍÓÚ]\w+", line.text)}
            if new:
                hard.append((pack.id, line.text, sorted(new)))
    assert not hard


@pytest.mark.parametrize("variant", [SPAIN, LATAM])
def test_sentences_add_one_word_at_a_time(variant):
    """At most one word is new, and it is explained. A short set phrase may bring two: it is learned whole."""
    met, order, wrong = set(), 0, []
    units = {u.order: u for u in content.units("es", variant)}
    for s in content.sentences("es", variant):
        for order in range(order + 1, s.after + 1):
            u = units[order]
            texts = [x for i in u.words for x in (i.term, i.example)] + [t for g in u.grammar for t, _ in g.examples]
            texts += [p.text for p in u.phrases] + [line.text for line in u.dialogue]
            met |= {f for t in texts for w in _words(t) for f in _family(w)}
        order = s.after
        words = _words(s.plain)
        new = {w for w in words if not _family(w) & met}
        new -= {w.lower() for w in re.findall(r"(?<=\s)[A-ZÁÉÍÓÚ]\w+", s.plain)}  # names
        told = {w for text, _ in s.new for w in _words(text)}
        if new - told or len(new) > (2 if len(words) <= 4 else 1):
            wrong.append((s.after, s.plain, sorted(new), s.new))
        met |= {f for w in words for f in _family(w)}
    assert not wrong


@pytest.mark.parametrize("variant", [SPAIN, LATAM])
def test_sentences_are_said_and_said_once(variant):
    deck = content.sentences("es", variant)
    texts = [s.plain.lower() for s in deck]
    assert len(deck) > 1400 and not {t for t in texts if texts.count(t) > 1}
    assert min(s.said for s in deck) >= 8
    assert not [s.text for s in deck if not s.en or s.text.count("[") != s.text.count("]")]
    # Asked for the English, two sentences with the same meaning must each say when it is that one.
    first = {}
    unfair = [(a.plain, b.plain) for b in deck
              if (a := first.setdefault((b.en.lower(), b.when), b)) is not b
              and check_es(a.plain, [b.plain, *b.accept])["verdict"] != "correct"
              and check_es(b.plain, [a.plain, *a.accept])["verdict"] != "correct"]
    assert not unfair


def test_every_family_has_its_sentences():
    deck, families = content.sentences("es"), content.families("es")
    assert {s.family for s in deck} == set(families)
    alike = {f: [s for s in deck if s.family == f] for f in families}
    # A pattern is met in several sentences, and most of them show its frame.
    patterns = [f for f, about in families.items() if about.title]
    assert len(patterns) > 60 and not [f for f in patterns if len(alike[f]) < 3]
    bare = [f for f in patterns if sum("[" in s.text for s in alike[f]) * 2 < len(alike[f])]
    assert not bare


@pytest.mark.parametrize("variant", [SPAIN, LATAM])
def test_a_punchline_needs_no_dictionary(variant):
    """If you laugh, you understood: the joke is made of words from the units, the stories before
    or the panels before, never of one explained under it."""
    met = {f for word in ("sí", "no", "ay") for f in _family(word)}
    order, hard = 0, []
    units = {u.order: u for u in content.units("es", variant)}
    drafted = {p.stem.replace("s", "es-s") for p in (content.DRAFTS_DIR / "es" / "stories").glob("*.toml")}
    for story in sorted(content.stories("es", variant), key=lambda s: (s.after, int(s.id[4:]))):
        for order in range(order + 1, story.after + 1):
            u = units[order]
            texts = [x for i in u.words for x in (i.term, i.example)] + [t for g in u.grammar for t, _ in g.examples]
            texts += [p.text for p in u.phrases] + [line.text for line in u.dialogue]
            met |= {f for t in texts for w in _words(t) for f in _family(w)}
        met |= {f for p in story.panels for name in p.who for w in _words(name) for f in _family(w)}
        for n, panel in enumerate(story.panels):
            if n == story.laugh:
                hard += [(story.id, panel.text, w) for w in _words(panel.text) if not _family(w) & met]
            met |= {f for w in _words(panel.text) for f in _family(w)}
        assert story.id not in drafted or story.laugh is not None, story.id
    assert not hard


def test_a_japanese_punchline_needs_no_dictionary_either():
    """What isn't taught by then is explained under its panel (test_stories.py), so in the panel
    with the joke, whatever is explained must have been met in a panel before."""
    drafted = {p.stem.replace("s", "ja-s") for p in (content.DRAFTS_DIR / "ja" / "stories").glob("*.toml")}
    met, hard = set(), []
    for story in content.stories("ja"):
        assert story.id not in drafted or story.laugh is not None, story.id
        for n, panel in enumerate(story.panels):
            words = {term for term, _ in panel.glossed}
            hard += [(story.id, w) for w in words - met if n == story.laugh]
            met |= words
    assert drafted and not hard


def test_every_pack_is_heard_in_a_talk_between_two_voices():
    for variant in (SPAIN, LATAM):
        for pack in content.packs("es", variant):
            people = {line.speaker for line in pack.listen}
            assert len(pack.listen) >= 5 and len(people) == len({voice_of(p) for p in people}) == 2, pack.id
            said = {w[:3] for line in pack.listen for w in _words(line.text)}
            used = [w.term for w in pack.words if {x[:3] for x in _words(_ARTICLE.sub("", w.term))} <= said]
            assert len(used) >= 3, (pack.id, used)


@pytest.mark.parametrize("variant", [SPAIN, LATAM])
def test_two_words_with_the_same_meaning_accept_each_other(variant):
    """Asked for "the doctor", a learner who knows two words for it is right with either."""
    first, unfair = {}, []
    for item in (*content.units("es", variant), *content.packs("es", variant)):
        for word in item.words:
            before = first.setdefault(word.meaning.lower(), word)
            if before is not word and check_es(before.term, [word.term, *word.accept])["verdict"] != "correct":
                unfair.append((item.id, word.term, before.term, word.meaning))
    assert not unfair


def _everything(variant):
    """Every Spanish text of the packs, the sentences, the phrasebook, the stories and the sound cards."""
    yield from ((s.after, s.plain) for s in content.sentences("es", variant))
    for pack in content.packs("es", variant):
        yield from ((pack.id, t) for w in pack.words for t in (w.term, w.example))
        yield from ((pack.id, line.text) for line in pack.listen)
    for section in content.phrasebook("es", variant):
        for phrase in section.phrases:
            yield from ((section.title_en, t) for t in (phrase.text, *(r.text for r in phrase.hear)))
    for story in content.stories("es", variant):
        yield from ((story.id, t) for t in (*(p.text for p in story.panels), story.turn.text, story.turn.reply))
    for card in content.sounds("es", variant):
        yield from ((card.id, t) for t in (*(w for w, _ in card.words), *(w for s in card.steps for w, _ in s.words), card.line))


@pytest.mark.parametrize("variant,foreign", [(SPAIN, LATAM_ONLY), (LATAM, SPAIN_ONLY)])
def test_drafts_keep_to_one_variant(variant, foreign):
    clash = [(where, text) for where, text in _everything(variant)
             for word in foreign if re.search(rf"\b{word}\b", text.lower())]
    assert not clash


@pytest.mark.parametrize(("lang", "variant", "enough", "answered"), [
    ("es", SPAIN, 150, 100), ("es", LATAM, 150, 100), ("ja", None, 145, 80),
])
def test_the_phrasebook_is_ready_sentences(lang, variant, enough, answered):
    phrases = [p for s in content.phrasebook(lang, variant) for p in s.phrases]
    texts = [p.text for p in phrases]
    assert len(texts) >= enough and len(set(texts)) == len(texts)
    assert all(p.en and all(r.en for r in p.hear) for p in phrases)
    assert sum(bool(p.hear) for p in phrases) > answered  # what you may hear back is half of it


@pytest.mark.parametrize("variant", [SPAIN, LATAM])
def test_sound_cards_hold_their_sound(variant):
    cards = content.sounds("es", variant)
    assert len({c.id for c in cards}) == len(cards) and [c.after for c in cards] == sorted(c.after for c in cards)
    spain = variant == SPAIN
    for card in cards:
        for word, _ in card.words:
            if card.phones:
                said = [p for w in _words(word) for p in word_phones(w, spain)]
                assert set(card.phones) & set(said), (card.id, word)
        for pair in card.pairs:
            a, b = word_phones(pair.a, spain), word_phones(pair.b, spain)
            if a == b:  # told apart by the stress alone: papa, papá
                assert pair.a != pair.b, (card.id, pair)
            else:
                assert len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1, (card.id, pair)


def test_a_native_reader_gets_every_line_of_the_drafts():
    page = "\n".join(content_sheet.sheet("es", meaning=True))
    folder = content.DRAFTS_DIR / "es"
    for path in (*folder.glob("packs/*.toml"), *folder.glob("sentences/*.toml"), *folder.glob("phrasebook.toml"),
                 folder / "sounds.toml"):
        data = tomllib.loads(path.read_text("utf-8"))
        for card in data.get("sounds", ()):
            del card["phones"]  # for the pronunciation coach
            card.pop("accent", None)  # which voices say it
        for sentence in data.get("sentences", ()):
            del sentence["family"]  # a name for us; its title is on the sheet
        assert not [t for t in strings(data) if t not in page], path.name
    assert "phrasebook[0]" in page and " = " not in "\n".join(content_sheet.sheet("es-p01"))


def test_a_sheet_for_a_native_reader():
    page = reader_sheet.page(["phrasebook"], SPAIN)
    assert all(html.escape(p.text) in page for s in content.phrasebook("es", SPAIN) for p in s.phrases)
    page = reader_sheet.page(["sentences:1-2", "es-p01", "es-s12", "es-23"], LATAM)
    assert page.count("<h2") == 5 and "Latin America" in page and "¿Por qué no?" in page
    with pytest.raises(SystemExit):
        reader_sheet.page(["es-p99"], LATAM)


@pytest.mark.parametrize("variant", [LATAM, SPAIN])
def test_the_pack_for_a_native_reader(variant):
    cards, book = reader_pack.parts(variant)
    rows = [r for part in (cards, book) for _, _, some in part for r in some]
    assert len({r.key for r in rows}) == len(rows) > 370 and max(len(r.more) for r in rows) <= 4  # a number each, a to d
    page = reader_pack.page(variant)
    for r in rows:
        for text in (r.text, r.en, *(w for m in r.more for w in m)):
            assert reader_pack._text(text) in page, text
    assert {key for key, _ in reader_pack.DOUBTS[variant]} <= {r.key for r in rows}


@pytest.fixture
def copies(monkeypatch, tmp_path):
    """The course and its drafts, to move files about in."""
    monkeypatch.setattr(plan, "BACKEND", tmp_path)
    for name, folder in (("CONTENT_DIR", content.CONTENT_DIR), ("DRAFTS_DIR", content.DRAFTS_DIR)):
        shutil.copytree(folder, tmp_path / name)
        monkeypatch.setattr(content, name, tmp_path / name)
    content.try_drafts()
    return tmp_path


def test_publishing_moves_a_draft_into_the_course(copies):
    with pytest.raises(SystemExit, match="needs unit 23 first"):
        plan.publish("es-24")
    plan.publish("es-23")
    plan.publish("es-24")
    todo = plan.publish("es-s12")
    assert any("test_both_courses_have_stories" in line for line in todo)
    assert {"es-23", "es-24"} <= {u.id for u in content.units("es")}
    assert "es-s12" in {s.id for s in content.stories("es")}
    assert any("build that screen first" in line for line in plan.publish("es-p01"))
    for book in {p.parent.name for p in (copies / "DRAFTS_DIR").glob("*/phrasebook.toml")}:
        assert any("home page" in line for line in plan.publish(f"{book}-phrasebook"))
    assert "sentences" in plan.publish("sentences")[0]
    content.try_drafts(False)
    assert {s.after for s in content.sentences("es")} == set(range(1, 25)) and content.families("es")
    assert content.phrasebook("es") and content.phrasebook("ja") and content.unit("es-24")
    assert [p.id for p in content.packs("es")] == ["es-p01"]
    assert not list((copies / "DRAFTS_DIR").glob("es/23-*.toml"))
    with pytest.raises(SystemExit, match="no draft called es-23"):
        plan.publish("es-23")


def test_a_unit_can_be_started_from_its_outline(copies):
    path = plan.scaffold("es-33")
    text = path.read_text("utf-8")
    assert text.count("[[words]]") == 15 and 'title = "Quiero que me escuchen"' in text
    content.try_drafts()
    assert content.unit("es-33") is None  # unfinished: not even a draft yet
    with pytest.raises(SystemExit):
        plan.scaffold("es-33")
    with pytest.raises(SystemExit):
        plan.scaffold("es-99")
