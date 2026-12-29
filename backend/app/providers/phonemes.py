"""Phoneme recognition: hear the sounds actually produced.

wav2vec2-xlsr-53-espeak-cv-ft (Apache-2.0), int8 ONNX: ~355 MB, ~0.3 s for 3 s of
speech on a 4-core CPU, run with onnxruntime (already installed for Kokoro), so
no PyTorch. Outputs espeak-style IPA. Used for Spanish only: on Japanese it
misheard native speech (see app/pronunciation/coach.py).
"""

import asyncio
import io
import json
from pathlib import Path

from app.config import Settings

MAX_SECONDS = 20
_SPECIAL = {"<pad>", "<s>", "</s>", "<unk>"}


class OnnxPhonemeRecognizer:
    def __init__(self, model_dir: str) -> None:
        import onnxruntime as ort  # lazy: [speech] extra

        d = Path(model_dir)
        # utf-8 said out loud: Windows would otherwise read the IPA symbols wrongly.
        vocab = json.loads((d / "vocab.json").read_text(encoding="utf-8"))
        self._vocab = {i: tok for tok, i in vocab.items()}
        self._session = ort.InferenceSession(str(d / "model.onnx"), providers=["CPUExecutionProvider"])
        self._input = self._session.get_inputs()[0].name

    async def recognize(self, audio: bytes, hint: list[str] | None = None) -> list[str]:
        return await asyncio.to_thread(self._recognize_sync, audio)

    def _recognize_sync(self, audio: bytes) -> list[str]:
        import numpy as np
        from faster_whisper.audio import decode_audio  # decodes webm/opus/wav via PyAV

        x = decode_audio(io.BytesIO(audio), sampling_rate=16000).astype(np.float32)
        x = x[: 16000 * MAX_SECONDS]
        if x.size < 1600:  # under 0.1 s: nothing to hear
            return []
        x = (x - x.mean()) / (x.std() + 1e-7)
        ids = self._session.run(None, {self._input: x[None, :]})[0][0].argmax(-1)
        out: list[str] = []
        prev = -1
        for i in ids:  # CTC: collapse repeats, drop blanks
            tok = self._vocab.get(int(i), "<unk>")
            if i != prev and tok not in _SPECIAL:
                out.append(tok)
            prev = i
        return out


class MockPhonemeRecognizer:
    """Echoes the expected sounds with an English r, so the coaching UI can be
    built and tested without models. Real recognizers ignore `hint`."""

    async def recognize(self, audio: bytes, hint: list[str] | None = None) -> list[str]:
        return ["ɹ" if p in ("r", "ɾ") else p for p in (hint or [])]


def get_phoneme_recognizer(settings: Settings):
    if settings.providers == "mock":
        return MockPhonemeRecognizer()
    path = Path(settings.phoneme_model_dir)
    if not (path / "model.onnx").exists():
        return None  # Spanish coaching falls back to word-level (Whisper) only
    return OnnxPhonemeRecognizer(str(path))
