"""The learner test runs on whatever laptop is to hand (docs/LEARNER_TEST.md)."""

import json
import os
import re
import subprocess
import sys
import time
import tomllib
from pathlib import Path
from types import SimpleNamespace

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
    from app.providers.phonemes import OnnxPhonemeRecognizer

    (tmp_path / "vocab.json").write_text(json.dumps({"ɾ": 1, "ʝ": 2}, ensure_ascii=False), encoding="utf-8")
    real = Path.read_text
    monkeypatch.setattr(Path, "read_text", lambda self, encoding="cp1252", **k: real(self, encoding=encoding, **k))
    session = SimpleNamespace(get_inputs=lambda: [SimpleNamespace(name="x")])
    fake = SimpleNamespace(InferenceSession=lambda *a, **k: session)
    monkeypatch.setitem(sys.modules, "onnxruntime", fake)
    assert OnnxPhonemeRecognizer(str(tmp_path))._vocab == {1: "ɾ", 2: "ʝ"}


def _fake_tunnel(tmp_path, monkeypatch, says):
    (tmp_path / "said.txt").write_text(says, encoding="utf-8")
    code = f"print(open({str(tmp_path / 'said.txt')!r}).read(), flush=True); import time; time.sleep({30 if 'https' in says else 0})"
    real = subprocess.Popen
    asked = []
    monkeypatch.setattr(learner_test.subprocess, "Popen",
                        lambda args, **kw: asked.append(args) or real([sys.executable, "-c", code], **kw))
    return asked


def _until(true, seconds=10):
    end = time.monotonic() + seconds
    while not true() and time.monotonic() < end:
        time.sleep(0.05)
    assert true()


def test_a_phone_is_told_where_to_go(tmp_path, monkeypatch, capfd):
    from app.config import settings

    says = ("INF Requesting new quick Tunnel on trycloudflare.com...\nINF |  Your quick Tunnel has been created!  |\n"
            "INF |  https://some-four-odd-words.trycloudflare.com  |\nINF Registered tunnel connection\n")
    asked = _fake_tunnel(tmp_path, monkeypatch, says)
    monkeypatch.setattr(settings, "allowed_origins", [])
    monkeypatch.setattr(learner_test, "_wait_until_up", lambda port: None)
    app = SimpleNamespace(state=SimpleNamespace())
    tunnel, seen = learner_test.open_to_phones(app, 8000), []
    try:
        _until(lambda: seen.append(capfd.readouterr().out) or "/test/" in "".join(seen))
        address = "https://some-four-odd-words.trycloudflare.com"
        assert asked == [["cloudflared", "tunnel", "--url", "http://127.0.0.1:8000"]]
        assert app.state.public_url == address and settings.allowed_origins == [address]
        assert f"{address}/es/" in "".join(seen)
    finally:
        tunnel.terminate()
        tunnel.wait()


def test_a_tunnel_that_fails_says_why(tmp_path, monkeypatch, capfd):
    why = 'failed to request quick Tunnel: Post "https://api.trycloudflare.com/tunnel": no such host'
    _fake_tunnel(tmp_path, monkeypatch, why.replace("https", "http"))
    app, seen = SimpleNamespace(state=SimpleNamespace()), []
    learner_test.open_to_phones(app, 8000).wait()
    _until(lambda: seen.append(capfd.readouterr().err) or "no such host" in "".join(seen))
    assert not hasattr(app.state, "public_url")
    assert not learner_test.PUBLIC.search(why)


def test_phones_need_one_more_program(monkeypatch, capsys):
    monkeypatch.setattr(learner_test, "problems", lambda site, port: [])
    monkeypatch.setattr(learner_test.shutil, "which", lambda name: None)
    assert learner_test.main(phone=True) == 1
    assert "winget install --id Cloudflare.cloudflared" in capsys.readouterr().err


def test_plus_is_switched_on_only_when_asked(tmp_path, monkeypatch):
    """Without it the owner is a free learner, and "Save for offline" isn't there."""
    for name in ("LM_PROVIDERS", "LM_FRONTEND_DIR", "LM_DB_PATH", "LM_PAYWALL", "HF_HUB_DISABLE_SYMLINKS_WARNING"):
        monkeypatch.setenv(name, "as it was")  # main changes them; put back afterwards
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(learner_test, "problems", lambda site, port: [])
    monkeypatch.setitem(sys.modules, "fetch_models", SimpleNamespace(main=lambda: 1))  # stops before the app starts
    assert learner_test.main() == 1
    assert os.environ["LM_PAYWALL"] == "as it was"
    assert learner_test.main(plus=True) == 1
    assert os.environ["LM_PAYWALL"] == "false"
