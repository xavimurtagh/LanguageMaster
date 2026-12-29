"""Model downloads survive a bad connection (a tester's laptop once kept half a file)."""

import hashlib
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import fetch_models  # noqa: E402

BODY = bytes(range(256)) * 40  # 10,240 bytes


@pytest.fixture
def server(monkeypatch):
    """Serves BODY, `per_request` bytes at a time before hanging up."""
    monkeypatch.setattr(fetch_models.time, "sleep", lambda s: None)
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")

    class Handler(BaseHTTPRequestHandler):
        per_request, ranges, body, asked = len(BODY), True, BODY, []

        def do_GET(self):
            wanted = self.headers.get("Range")
            Handler.asked.append(wanted)
            start = int(wanted[6:-1]) if wanted and Handler.ranges else 0
            self.send_response(206 if start else 200)
            self.send_header("Content-Length", str(len(Handler.body) - start))
            self.end_headers()
            self.wfile.write(Handler.body[start : start + Handler.per_request])

        def log_message(self, *args):
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    Handler.url = f"http://127.0.0.1:{httpd.server_port}/m"
    yield Handler
    httpd.shutdown()
    httpd.server_close()


def model(server, dest: Path, name="m.onnx") -> fetch_models.Model:
    return fetch_models.Model(server.url, dest, name, len(BODY), hashlib.sha256(BODY).hexdigest())


def test_picks_up_where_the_connection_dropped(server, tmp_path):
    server.per_request = 3000
    fetch_models.fetch(model(server, tmp_path / "new" / "m.onnx"))
    assert (tmp_path / "new" / "m.onnx").read_bytes() == BODY
    assert server.asked == [None, "bytes=3000-", "bytes=6000-", "bytes=9000-"]
    assert not list(tmp_path.rglob("*.part"))


def test_repairs_a_file_that_was_cut_short(server, tmp_path):
    dest = tmp_path / "m.onnx"
    dest.write_bytes(BODY[:4000])
    fetch_models.fetch(model(server, dest))
    assert dest.read_bytes() == BODY and server.asked == ["bytes=4000-"]
    assert [p.name for p in tmp_path.iterdir()] == ["m.onnx"]


def test_never_deletes_someones_own_smaller_model(server, tmp_path):
    dest = tmp_path / "m.onnx"
    dest.write_bytes(b"my own model")
    server.per_request = 3000
    fetch_models.fetch(model(server, dest))
    assert dest.read_bytes() == BODY
    assert (tmp_path / "m.onnx.old").read_bytes() == b"my own model"


def test_starts_again_when_the_first_part_is_damaged(server, tmp_path):
    dest = tmp_path / "m.onnx"
    dest.write_bytes(b"x" * 4000)
    fetch_models.fetch(model(server, dest))
    assert dest.read_bytes() == BODY


def test_server_that_cannot_resume(server, tmp_path):
    server.ranges = False
    dest = tmp_path / "m.onnx"
    dest.write_bytes(BODY[:4000])
    fetch_models.fetch(model(server, dest))
    assert dest.read_bytes() == BODY


@pytest.mark.parametrize("fault", ["silent", "wrong file", "nobody there"])
def test_gives_up_without_leaving_a_broken_file(server, tmp_path, fault):
    dest = tmp_path / "m.onnx"
    m = model(server, dest)
    if fault == "silent":
        server.per_request = 0
    elif fault == "wrong file":
        server.body = b"y" * len(BODY)
    else:
        m = m._replace(url="http://127.0.0.1:1/m")
    with pytest.raises((OSError, ValueError)):
        fetch_models.fetch(m)
    assert not dest.exists()


def test_leaves_complete_and_chosen_files_alone(server, tmp_path):
    whole, own = tmp_path / "m.onnx", tmp_path / "my-voice.onnx"
    whole.write_bytes(BODY)
    own.write_bytes(b"small")
    fetch_models.fetch(model(server, whole))
    fetch_models.fetch(model(server, own))
    assert own.read_bytes() == b"small" and server.asked == []
