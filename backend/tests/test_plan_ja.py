"""The plan for the lessons still to be written (backend/drafts/ja/plan/) stays usable: scripts/plan_ja.py."""

import sys
import tomllib
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import plan_ja as plan  # noqa: E402

from app.course import content  # noqa: E402

UNITS = [u.id for lang in plan.LANGS for u in plan.to_write(lang)]


@pytest.mark.parametrize("lang", plan.LANGS)
def test_the_plan_is_in_order(lang):
    assert plan.check(lang) == []


def _fresh(monkeypatch, tmp_path, lang, name, change):
    """The plan as it would be after a slip in one file."""
    import shutil

    shutil.copytree(plan.PLAN, tmp_path / "plan")
    path = tmp_path / "plan" / f"{name}.toml"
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
    ("ja", "units", "再会 | さいかい |", "再会 | ざいかい |", "the furigana for 再会"),
    ("ja", "units", "再会 | さいかい |", "再会 |", "needs a reading"),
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
    (tmp_path / "ja").mkdir()
    plan.skeleton("ja-54")  # reads the course before its folder is swapped
    monkeypatch.setattr(content, "CONTENT_DIR", tmp_path)
    monkeypatch.setattr(plan, "find", lambda uid, found=plan.find("ja-54"): found)
    path = plan.new("ja-54")
    assert not list((tmp_path / "ja").glob("[0-9]*.toml"))
    path.write_text("my work", encoding="utf-8")
    with pytest.raises(SystemExit):
        plan.new("ja-54")
    assert path.read_text(encoding="utf-8") == "my work"


def test_a_unit_in_the_drafts_drawer_is_not_started_again(monkeypatch, tmp_path):
    (tmp_path / "ja").mkdir()
    (tmp_path / "ja" / "54-fin.toml").write_text("", encoding="utf-8")
    monkeypatch.setattr(content, "DRAFTS_DIR", tmp_path)
    with pytest.raises(SystemExit, match="already drafted"):
        plan.new("ja-54")
    assert "54-fin.toml" in plan.brief("ja-54")


def test_the_writer_hears_when_a_word_was_taught_earlier(monkeypatch, tmp_path):
    word = plan.find("ja-54").words[0].term
    (tmp_path / "ja").mkdir()
    (tmp_path / "ja" / "23-x.toml").write_text(f'id = "ja-23"\n[[words]]\nterm = "{word}"\n', encoding="utf-8")
    monkeypatch.setattr(content, "DRAFTS_DIR", tmp_path)
    assert plan.brief("ja-54").count("ja-23 teaches this already") == 1


def test_status_counts_everything():
    page = plan.status()
    for lang in plan.LANGS:
        assert f"{len(plan.words_by(99, lang))} words" in page


def test_rewordings_wait_until_they_are_wanted(monkeypatch, tmp_path):
    """Learners keep the old line. The course tests read the new ones too (test_drafts.py)."""
    import shutil

    for name in ("CONTENT_DIR", "DRAFTS_DIR"):
        shutil.copytree(getattr(content, name), tmp_path / name)
        monkeypatch.setattr(content, name, tmp_path / name)
    content.try_drafts(False)
    try:
        waiting = content.rewrites("ja")
        files = {r.file: tmp_path / "CONTENT_DIR" / "ja" / r.file for r in waiting}
        for r in waiting:
            assert files[r.file].read_text("utf-8").count(r.was) == 1 and r.was != r.now and r.why, r.was
            assert content.as_read(files[r.file]) == files[r.file].read_text("utf-8")  # not shown
        content.try_drafts()
        tried = {f: content.as_read(path) for f, path in files.items()}
        assert all(r.now in tried[r.file] for r in waiting)
        assert plan.reword() == sorted(files)
        assert {f: path.read_text("utf-8") for f, path in files.items()} == tried
        assert not content.rewrites("ja")
    finally:
        monkeypatch.undo()
        content.try_drafts(False)
