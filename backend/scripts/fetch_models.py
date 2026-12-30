"""Download the speech models LanguageMaster needs (idempotent).

  Kokoro TTS (~340 MB)          -> $LM_KOKORO_MODEL_PATH, $LM_KOKORO_VOICES_PATH
  voices of Spain (~75 MB)      -> $LM_SPAIN_VOICE_PATH
  phoneme recognizer (~355 MB)  -> $LM_PHONEME_MODEL_DIR (Spanish pronunciation coach)

Whisper downloads itself into $HF_HOME on first start. A connection that drops
part-way is picked up where it stopped, and a file is only put in place once its
checksum is right. A file cut short by an earlier version of this script is repaired.
"""

import hashlib
import http.client
import os
import shutil
import ssl
import sys
import time
import urllib.request
from pathlib import Path
from typing import NamedTuple

KOKORO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
# A fixed revision, so the checksums below stay true.
PHONEMES = (
    "https://huggingface.co/KraZho/wav2vec2-xlsr-53-espeak-cv-ft-ONNX-int8/resolve/"
    "65a4450e0c663fd15a8e288660246ee8cd3890ab"
)
SPAIN = (
    "https://huggingface.co/rhasspy/piper-voices/resolve/b35e8d70c72a6e090b48d2886a80bce91d8a9593/"
    "es/es_ES/sharvard/medium/es_ES-sharvard-medium.onnx"
)
TRIES = 5  # in a row without receiving anything


class Model(NamedTuple):
    url: str
    dest: Path
    name: str  # the usual file name; any other means someone chose their own model
    size: int
    sha256: str


def targets() -> list[Model]:
    kokoro = Path(os.environ.get("LM_KOKORO_MODEL_PATH", "models/kokoro-v1.0.onnx"))
    voices = Path(os.environ.get("LM_KOKORO_VOICES_PATH", "models/voices-v1.0.bin"))
    phon = Path(os.environ.get("LM_PHONEME_MODEL_DIR", "models/phoneme"))
    spain = Path(os.environ.get("LM_SPAIN_VOICE_PATH", "models/es_ES-sharvard-medium.onnx"))
    return [
        Model(f"{KOKORO}/kokoro-v1.0.onnx", kokoro, "kokoro-v1.0.onnx", 325532387,
              "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"),
        Model(f"{KOKORO}/voices-v1.0.bin", voices, "voices-v1.0.bin", 28214398,
              "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
        Model(SPAIN, spain, "es_ES-sharvard-medium.onnx", 76753841,
              "234dc4cf0fdb53ccb76b9b2c4d7ef1330364762674c1b78c1b62d8608c528a54"),
        Model(f"{SPAIN}.json", spain.with_name(f"{spain.name}.json"), "es_ES-sharvard-medium.onnx.json", 6160,
              "c3d92a576c2fb5ac5120c9feeb6dd09e6577a564e20c75b91981ee1ceb441a90"),
        Model(f"{PHONEMES}/onnx/model_quantized.onnx", phon / "model.onnx", "model.onnx", 355377040,
              "4a37c09cf848075f9d35e7b9e28418615a1514066009000b5bca9e338313c7bf"),
        Model(f"{PHONEMES}/vocab.json", phon / "vocab.json", "vocab.json", 4637,
              "d732ab2456c0c017930001dc9af0b41b3b93d25b2eb9740bf9d925508d7d87d0"),
    ]


def tls() -> ssl.SSLContext:
    """The system's certificates plus certifi's: Python from python.org on a Mac
    has none of its own until "Install Certificates" is run."""
    context = ssl.create_default_context()
    try:
        import certifi

        context.load_verify_locations(certifi.where())
    except ImportError:
        pass
    return context


def size_of(path: Path) -> int:
    return path.stat().st_size if path.exists() else 0


def receive(url: str, part: Path) -> None:
    """Add what is missing to the end of `part`. A connection that closes early
    is not an error here: the caller compares sizes."""
    have = size_of(part)
    headers = {"User-Agent": "languagemaster-fetch-models"}
    if have:
        headers["Range"] = f"bytes={have}-"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60, context=tls()) as resp:
        # 206: the rest of the file. Anything else is the whole file again.
        with open(part, "ab" if resp.status == 206 else "wb") as out:
            while chunk := resp.read(1 << 20):
                out.write(chunk)


def starts_with(whole: Path, start: Path) -> bool:
    with open(whole, "rb") as w, open(start, "rb") as s:
        while chunk := s.read(1 << 20):
            if w.read(len(chunk)) != chunk:
                return False
    return True


def checksum(path: Path) -> str:
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(model: Model) -> None:
    url, dest, name, size, sha256 = model
    have = size_of(dest)
    if have >= size or (have and dest.name != name):
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    # A short file is almost always a download that was cut off, but it could be
    # someone's own model, so it is only thrown away once that is certain.
    old = dest.with_suffix(dest.suffix + ".old")
    if have:
        print(f"{name} is incomplete; fetching the rest", flush=True)
        dest.replace(old)
        shutil.copyfile(old, part)
    print(f"downloading {name} ({max(1, size >> 20)} MB) ...", flush=True)

    failures = damaged = 0
    furthest = size_of(part)
    while True:
        error = None
        if size_of(part) < size:
            try:
                receive(url, part)
            except (OSError, http.client.HTTPException) as e:  # timeouts and urllib's own included
                error = e
        now = size_of(part)
        if now >= size:
            if checksum(part) == sha256:
                part.replace(dest)
                print("  ok", flush=True)
                if old.exists():
                    if starts_with(dest, old):
                        old.unlink()
                    else:
                        print(f"  the file that was there before is kept as {old.name}", flush=True)
                return
            part.unlink()  # not the right file: start it again
            damaged += 1
            furthest = 0
            if damaged >= 3:
                raise ValueError("the download is damaged each time")
        elif now > furthest:
            failures, furthest = 0, now
        else:
            failures += 1
        if failures >= TRIES:
            raise error or ConnectionError("the connection keeps closing")
        print(f"  interrupted at {100 * size_of(part) // size}%, carrying on ...", flush=True)
        time.sleep(2)


def main() -> int:
    failed = 0
    for model in targets():
        try:
            fetch(model)
        except Exception as e:  # keep going: the app degrades without some models
            failed += 1
            print(f"  FAILED {model.name}: {e}", file=sys.stderr, flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
