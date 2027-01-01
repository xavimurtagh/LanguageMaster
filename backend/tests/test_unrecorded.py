"""The list of lines that still have to be recorded (scripts/unrecorded.py)."""

import importlib
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from app.course import exercises  # noqa: E402

unrecorded = importlib.import_module("unrecorded")


def test_lists_the_lines_each_voice_lacks_in_the_latin_american_course_only(tmp_path, monkeypatch, capsys):
    pack = tmp_path / "voices.zip"
    with zipfile.ZipFile(pack, "w") as z:
        z.writestr("index.json", json.dumps({"lines": {"f": {"¿También con leche?": "f/a.mp3"}, "m": {}}}))
    monkeypatch.setattr(unrecorded.settings, "recorded_voices_path", str(pack))
    unrecorded.main(str(tmp_path / "todo.json"))
    todo = json.loads((tmp_path / "todo.json").read_text(encoding="utf-8"))
    assert set(todo["m"]) - set(todo["f"]) == {"¿También con leche?"}
    assert any("ustedes" in t for t in todo["m"])
    spain = exercises.course_texts("es") - set(todo["m"])
    assert any("vosotros" in t.lower() or "¿Queréis" in t for t in spain)  # Spain's course has its own voice
    assert f"man: {len(todo['m'])} without a recording" in capsys.readouterr().out


def test_says_so_when_there_are_no_recordings(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(unrecorded.settings, "recorded_voices_path", str(tmp_path / "none.zip"))
    assert unrecorded.main() == 0
    assert "No recordings at" in capsys.readouterr().out
