"""The learner test runs on whatever laptop is to hand (docs/LEARNER_TEST.md)."""

import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND / "scripts"))

import learner_test  # noqa: E402


def test_speech_needs_no_compiler():
    extras = tomllib.loads((BACKEND / "pyproject.toml").read_text(encoding="utf-8"))["project"]["optional-dependencies"]
    # pyopenjtalk has no Windows or Mac build; misaki refuses Python 3.13 and newer.
    assert not [d for d in extras["speech"] if re.match(r"pyopenjtalk(?!-plus)|misaki", d)]
    assert any(d.startswith("pyopenjtalk-plus") for d in extras["speech"])
    assert extras["local"] == ["languagemaster-backend[speech]"]


def test_says_what_is_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(learner_test, "find_spec", lambda name: None)
    found = learner_test.problems(tmp_path, port=1)
    assert len(found) == 2
    assert "pip install" in found[0] and "npm run build" in found[1]


def test_no_problems_when_ready(tmp_path, monkeypatch):
    monkeypatch.setattr(learner_test, "find_spec", lambda name: object())
    (tmp_path / "es").mkdir()
    (tmp_path / "es" / "index.html").write_text("ok", encoding="utf-8")
    assert learner_test.problems(tmp_path, port=1) == []


def test_scripts_run_when_the_system_calls_js_plain_text(tmp_path):
    """Windows' registry often does; the browser would then refuse the page's code."""
    (tmp_path / "a.js").write_text("1", encoding="utf-8")
    code = (
        "import mimetypes; mimetypes.add_type('text/plain', '.js')\n"
        "from fastapi.testclient import TestClient\n"
        "from app.main import app\n"
        "print(TestClient(app).get('/a.js').headers['content-type'])"
    )
    env = {**os.environ, "LM_FRONTEND_DIR": str(tmp_path), "LM_DB_PATH": str(tmp_path / "t.db")}
    out = subprocess.run([sys.executable, "-c", code], cwd=BACKEND, env=env, capture_output=True, text=True)
    assert out.stdout.startswith("text/javascript"), out.stderr


def test_sound_list_is_read_as_utf8(tmp_path, monkeypatch):
    """Read in Windows' own encoding, the IPA symbols come out as other letters."""
    from types import SimpleNamespace

    from app.providers.phonemes import OnnxPhonemeRecognizer

    (tmp_path / "vocab.json").write_text(json.dumps({"ɾ": 1, "ʝ": 2}, ensure_ascii=False), encoding="utf-8")
    real = Path.read_text
    monkeypatch.setattr(Path, "read_text", lambda self, encoding="cp1252", **k: real(self, encoding=encoding, **k))
    session = SimpleNamespace(get_inputs=lambda: [SimpleNamespace(name="x")])
    fake = SimpleNamespace(InferenceSession=lambda *a, **k: session)
    monkeypatch.setitem(sys.modules, "onnxruntime", fake)
    assert OnnxPhonemeRecognizer(str(tmp_path))._vocab == {1: "ɾ", 2: "ʝ"}
