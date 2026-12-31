"""The plan for the lessons still to be written (backend/plan/) stays usable: scripts/plan.py."""

import sys
import tomllib
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import plan  # noqa: E402

from app.course import content  # noqa: E402

UNITS = [u.id for lang in plan.LANGS for u in plan.to_write(lang)]


@pytest.mark.parametrize("lang", plan.LANGS)
def test_the_plan_is_in_order(lang):
    assert plan.check(lang) == []


def _fresh(monkeypatch, tmp_path, lang, name, change):
    """The plan as it would be after a slip in one file."""
    import shutil

    shutil.copytree(plan.PLAN, tmp_path / "plan")
    path = tmp_path / "plan" / lang / f"{name}.toml"
    before = path.read_text(encoding="utf-8")
    after = change(before)
    assert after != before
    path.write_text(after, encoding="utf-8")
    monkeypatch.setattr(plan, "PLAN", tmp_path / "plan")
    cached = [f for f in vars(plan).values() if hasattr(f, "cache_clear")]
    for f in cached:
        f.cache_clear()
    return cached


@pytest.mark.parametrize("lang, name, old, new, says", [
    ("es", "units", "la llave | the key", "gracias | the key", "is already in es-01"),
    ("es", "units", "la llave | the key", "la llave | the table", "both mean"),
    ("ja", "units", "顔 | かお | face", "顔 | がお | face", "the furigana for 顔"),
    ("ja", "units", "顔 | かお | face", "顔 | face", "needs a reading"),
    ("es", "stories", 'art = ["street", "party"]', 'art = ["moon"]', "no picture called moon"),
    ("es", "phrasebook", "¿Dónde está el baño?", "Dónde está el baño?", "don't open and close"),
])
def test_slips_are_caught(monkeypatch, tmp_path, lang, name, old, new, says):
    cached = _fresh(monkeypatch, tmp_path, lang, name, lambda text: text.replace(old, new, 1))
    try:
        assert any(says in problem for problem in plan.check(lang))
    finally:
        monkeypatch.undo()
        for f in cached:
            f.cache_clear()


@pytest.mark.parametrize("unit_id", UNITS)
def test_a_unit_can_be_started_from_the_plan(unit_id):
    lang = unit_id.split("-")[0]
    page = plan.brief(unit_id)
    assert "Episode:" in page and "Bring back:" in page
    unit = content.Unit(**tomllib.loads(plan.skeleton(unit_id)))
    assert (unit.id, len(unit.grammar), len(unit.phrases)) == (unit_id, 2, 4)
    if lang == "ja":
        assert unit.kanji
        if unit.level != "B1":  # no kanji before it is taught
            known = plan.taught_kanji(unit.order)
            texts = [w.term for w in unit.words] + [p.text for p in unit.phrases]
            assert set(plan.KANJI.findall("".join(texts))) <= known


def test_a_draft_is_not_a_lesson_and_is_never_overwritten(monkeypatch, tmp_path):
    (tmp_path / "es").mkdir()
    monkeypatch.setattr(content, "CONTENT_DIR", tmp_path)
    monkeypatch.setattr(plan, "written", lambda lang: {})
    monkeypatch.setattr(plan, "find", lambda uid, found=plan.find("es-54"): found)
    path = plan.new("es-54")
    assert not list((tmp_path / "es").glob("[0-9]*.toml"))
    path.write_text("my work", encoding="utf-8")
    with pytest.raises(SystemExit):
        plan.new("es-54")
    assert path.read_text(encoding="utf-8") == "my work"


def test_status_counts_everything():
    page = plan.status()
    for lang in plan.LANGS:
        assert f"{len(plan.words_by(99, lang))} words" in page
