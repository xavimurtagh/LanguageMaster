"""The lines of the Latin American course that have no recording, so another voice says them.

  cd backend && .venv/bin/python scripts/unrecorded.py            how many, and which
  cd backend && .venv/bin/python scripts/unrecorded.py todo.json  also writes them down, to be recorded (docs/SOUNDS.md)
"""

import json
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings  # noqa: E402
from app.course import exercises  # noqa: E402
from app.languages import variants  # noqa: E402
from app.providers.recorded import VARIANT, RecordedVoices  # noqa: E402


def lines() -> set[str]:
    only = [v for v in variants("es") if v.code == VARIANT]
    with patch.object(exercises, "lang_variants", lambda _lang: only):
        return set(exercises.course_texts.__wrapped__("es"))


def main(out: str | None = None) -> int:
    path = settings.recorded_voices_path
    there = RecordedVoices(path) if Path(path).is_file() else None
    if not there:
        print(f"No recordings at {path}.")
    todo = {voice: sorted(t for t in lines() if not (there and there.has(t, voice))) for voice in ("f", "m")}
    for voice, missing in todo.items():
        print(f"{'woman' if voice == 'f' else 'man'}: {len(missing)} without a recording", *missing[:40], sep="\n  ")
    if out:
        Path(out).write_text(json.dumps(todo, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
