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
from app.course import content, exercises  # noqa: E402
from app.languages import variants  # noqa: E402
from app.providers.recorded import VARIANT, RecordedVoices  # noqa: E402


FEW = 8  # a few single words never came out well, and keep the older voice


def lines() -> set[str]:
    only = [v for v in variants("es") if v.code == VARIANT]
    with patch.object(exercises, "lang_variants", lambda _lang: only):
        return set(exercises.course_texts.__wrapped__("es"))


def todo_for(there: RecordedVoices | None) -> dict[str, list[str]]:
    """What each voice still has to say. Course lines are said by both, as a learner can pick a voice; the scenes as
    people really say them (`natural`) only by their own speakers."""
    told = [l for u in content.units("es", VARIANT) for s in u.scenes if s.natural for l in s.natural.lines]
    plain = {l.text for u in content.units("es", VARIANT) for s in u.scenes for l in s.lines}
    only = {l.text: exercises.voice_of(l.speaker)[0] for l in told if l.text not in plain}
    return {voice: sorted(t for t in lines() if only.get(t, voice) == voice and not (there and there.has(t, voice)))
            for voice in ("f", "m")}


def main(out: str | None = None) -> int:
    path = settings.recorded_voices_path
    there = RecordedVoices(path) if Path(path).is_file() else None
    if not there:
        print(f"No recordings at {path}.")
    todo = todo_for(there)
    for voice, missing in todo.items():
        print(f"{'woman' if voice == 'f' else 'man'}: {len(missing)} without a recording", *missing[:40], sep="\n  ")
    if out:
        Path(out).write_text(json.dumps(todo, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


def at_start() -> str:
    """What the owner reads when the app starts on their laptop."""
    path = Path(settings.recorded_voices_path)
    if not path.is_file():
        return ("The Colombian voices aren't there, so the older ones speak. To add them, put voices-colombia.zip in "
                "backend\\models (don't unzip it) and start again.")
    try:
        lacking = max(map(len, todo_for(RecordedVoices(str(path))).values()))
    except Exception:  # cut off while it was copied, or unzipped and zipped again
        return "The file voices-colombia.zip can't be read, so the older voices speak. Download it again."
    if lacking > FEW:
        return (f"The Colombian voices are there, but {lacking} lines are newer than the file, so an older voice says those. "
                "Put the newest voices-colombia.zip in backend\\models.")
    return "The Colombian voices are there."


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))
