"""Lines of the course that were said ahead of time, by voices too slow to speak on the spot.

One zip (`LM_RECORDED_VOICES_PATH`), made by the steps in docs/SOUNDS.md: `index.json`, and an MP3 for each
line at natural speed. Without the file, or for a line it doesn't have, the other voices speak.

The voices: two volunteers from Colombia in Google's recordings (https://www.openslr.org/72/, CC BY-SA 4.0),
spoken by Qwen3-TTS (Apache 2.0).
"""

import io
import json
import threading
import zipfile
from pathlib import Path

VARIANT = "es-419"  # the only course that has them


def mark(path: str) -> str:
    """Names this file's contents: sound kept from before it was there, or from an older one, isn't used. "" without one."""
    try:
        at = Path(path).stat()
    except OSError:
        return ""
    return f"{at.st_size}-{at.st_mtime_ns}"


class RecordedVoices:
    def __init__(self, path: str) -> None:
        self._zip = zipfile.ZipFile(path)
        self._lines: dict[str, dict[str, str]] = json.loads(self._zip.read("index.json"))["lines"]
        self._lock = threading.Lock()  # a ZipFile reads one thing at a time

    def has(self, text: str, voice: str) -> bool:
        return text in self._lines.get(voice, {})

    def say(self, text: str, voice: str):
        """The line's samples (-1 to 1) and their rate. `voice`: "f" or "m"."""
        import av  # [speech] extra
        import numpy as np

        with self._lock:
            sound = self._zip.read(self._lines[voice][text])
        with av.open(io.BytesIO(sound)) as file:
            rate = file.streams.audio[0].rate
            mono = av.AudioResampler(format="flt", layout="mono", rate=rate)
            parts = [part.to_ndarray().reshape(-1) for frame in file.decode(audio=0) for part in mono.resample(frame)]
        return np.concatenate(parts), rate
