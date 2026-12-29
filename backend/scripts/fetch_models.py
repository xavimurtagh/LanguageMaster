"""Download the speech models LanguageMaster needs (idempotent).

  Kokoro TTS (~340 MB)          -> $LM_KOKORO_MODEL_PATH, $LM_KOKORO_VOICES_PATH
  phoneme recognizer (~355 MB)  -> $LM_PHONEME_MODEL_DIR (Spanish pronunciation coach)

Whisper downloads itself into $HF_HOME on first start. Files are written to a
.part file first, so an interrupted download is retried, never half-used.
"""

import os
import ssl
import sys
import urllib.request
from pathlib import Path

KOKORO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
PHONEMES = "https://huggingface.co/KraZho/wav2vec2-xlsr-53-espeak-cv-ft-ONNX-int8/resolve/main"


def targets() -> list[tuple[str, Path]]:
    phon = Path(os.environ.get("LM_PHONEME_MODEL_DIR", "models/phoneme"))
    return [
        (f"{KOKORO}/kokoro-v1.0.onnx", Path(os.environ.get("LM_KOKORO_MODEL_PATH", "models/kokoro-v1.0.onnx"))),
        (f"{KOKORO}/voices-v1.0.bin", Path(os.environ.get("LM_KOKORO_VOICES_PATH", "models/voices-v1.0.bin"))),
        (f"{PHONEMES}/onnx/model_quantized.onnx", phon / "model.onnx"),
        (f"{PHONEMES}/vocab.json", phon / "vocab.json"),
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


def fetch(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    print(f"downloading {dest.name} ...", flush=True)
    req = urllib.request.Request(url, headers={"User-Agent": "languagemaster-fetch-models"})
    with urllib.request.urlopen(req, timeout=60, context=tls()) as resp, open(part, "wb") as out:
        while chunk := resp.read(1 << 20):
            out.write(chunk)
    part.rename(dest)
    print(f"  ok ({dest.stat().st_size // (1 << 20)} MB)", flush=True)


def main() -> int:
    failed = 0
    for url, dest in targets():
        try:
            fetch(url, dest)
        except Exception as e:  # keep going: the app degrades without some models
            failed += 1
            print(f"  FAILED {dest.name}: {e}", file=sys.stderr, flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
