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
    assert "¿También con leche?" in todo["m"] and "¿También con leche?" not in todo["f"]
    said = "Pues nada… es que te extrañaba."  # a scene as people really say it: by its own speaker only, a man here
    assert said in todo["m"] and said not in todo["f"]
    assert any("ustedes" in t for t in todo["m"])
    spain = exercises.course_texts("es") - set(todo["m"])
    assert any("vosotros" in t.lower() or "¿Queréis" in t for t in spain)  # Spain's course has its own voice
    assert f"man: {len(todo['m'])} without a recording" in capsys.readouterr().out


def test_says_so_when_there_are_no_recordings(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(unrecorded.settings, "recorded_voices_path", str(tmp_path / "none.zip"))
    assert unrecorded.main() == 0
    assert "No recordings at" in capsys.readouterr().out


def test_the_start_of_the_app_says_what_to_do_about_the_recordings(tmp_path, monkeypatch):
    pack = tmp_path / "voices.zip"
    monkeypatch.setattr(unrecorded.settings, "recorded_voices_path", str(pack))
    assert "put voices-colombia.zip in backend\\models" in unrecorded.at_start()
    pack.write_bytes(b"half a file")
    assert "Download it again" in unrecorded.at_start()
    all_of = unrecorded.todo_for(None)

    def save(without):
        with zipfile.ZipFile(pack, "w") as z:
            z.writestr("index.json", json.dumps({"lines": {v: dict.fromkeys(t[without:], "x.mp3") for v, t in all_of.items()}}))

    save(20)
    assert "20 lines are newer than the file" in unrecorded.at_start()
    save(3)
    assert unrecorded.at_start() == "The Colombian voices are there."
