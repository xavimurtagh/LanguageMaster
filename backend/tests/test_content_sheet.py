"""The sheet a language reviewer reads must hold every line, and the blind one no answers."""

import sys
import tomllib
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import content_sheet  # noqa: E402

from app.course.content import CONTENT_DIR  # noqa: E402

# Not language to check: ids, pictures, names, and the same words cut into tiles.
SKIP = {"variant", "id", "level", "lesson", "art", "time", "who", "speaker", "tokens", "after_kana", "goal"}
SKIP |= {"need", "never", "go", "at", "es_ES", "words", "mood", "shows", "pics", "pic", "before"}


def strings(node, key=""):
    if isinstance(node, dict):
        for k, v in node.items():
            # `words` is a list of tables in a unit, and a list of ids in a scene
            if k in SKIP and not (k == "words" and v and isinstance(v[0], dict)):
                continue
            yield from strings(v, k)
    elif isinstance(node, list):
        for v in node:
            yield from strings(v, key)
    elif isinstance(node, str) and node:
        yield " ".join(node.split())


@pytest.mark.parametrize("lang", ["es", "ja"])
def test_every_line_of_the_course_is_on_the_sheet(lang):
    page = "\n".join(content_sheet.sheet(lang, meaning=True))
    folder = CONTENT_DIR / lang
    files = [*folder.glob("[0-9]*.toml"), *folder.glob("stories/*.toml"), folder / "phrases.toml",
             *folder.glob("phrasebook.toml")]
    assert len(files) > 20
    missing = {
        (path.name, text)
        for path in files
        for text in strings(tomllib.loads(path.read_text("utf-8")))
        if text not in page
    }
    assert not missing


def test_the_blind_sheet_gives_nothing_away():
    page = "\n".join(content_sheet.sheet("es-05"))
    assert "¿Qué quiere Lucía?" in page
    assert ".answer" not in page and "coffee" not in page and " = " not in page


def test_spain_and_mistakes():
    usual, spain = set(content_sheet.sheet("es")), set(content_sheet.sheet("es", "es-ES"))
    assert any("ordenador" in line for line in spain - usual)
    with pytest.raises(SystemExit, match="There is no es-99"):
        content_sheet.sheet("es-99")
    with pytest.raises(SystemExit):
        content_sheet.sheet("fr")
