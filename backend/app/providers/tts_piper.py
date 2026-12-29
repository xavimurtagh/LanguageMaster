"""The voices of Spain: a woman and a man recorded there, in one Piper model.

Kokoro's Spanish voice can't make the sound of c and z in Spain ("grasias" for
"graθias"), whatever sounds it is given. The model runs directly on ONNX Runtime;
its format is documented by the .json file that comes with it.

Voices: Sharvard corpus, University of Edinburgh, CC BY 3.0
(https://datashare.ed.ac.uk/handle/10283/574), model by the Piper project.
"""

import asyncio
import json
import re
import threading
import unicodedata
from pathlib import Path

from app.languages import LanguageConfig
from app.providers.tts_kokoro import pcm_float_to_wav

_BREAK_S = 0.3  # between sentences
_NOISE = 0.2  # how much each reading varies; clearer on single words than the model's own 0.5
_LEVEL = 0.8  # every sentence as loud as the next, and as loud as the other voices
# A sentence and the mark that ends it. A dash starts someone else's words.
_SENTENCE = re.compile(r"[^.!?…—]+[.!?…]*")


def sentences(text: str) -> list[str]:
    parts = (p.strip(" ¿¡«»\"“”") for p in _SENTENCE.findall(text))
    return [p for p in parts if any(c.isalnum() for c in p)]


def phoneme_ids(phonemes: str, table: dict[str, list[int]]) -> list[int]:
    """The numbers the model reads: a start mark, each sound followed by a pad, an end mark.
    Sounds it has as a pair (aɪ) are read as one."""
    phonemes = unicodedata.normalize("NFD", phonemes)
    out, i = list(table["^"]) + list(table["_"]), 0
    while i < len(phonemes):
        pair = phonemes[i:i + 2]
        sound = pair if len(pair) == 2 and pair in table else phonemes[i]
        i += len(sound)
        if sound in table:
            out += list(table[sound]) + list(table["_"])
    return out + list(table["$"])


class PiperTTS:
    """`lang.tts_voice` is "piper:" and the name of a speaker in the model."""

    def __init__(self, model_path: str) -> None:
        import onnxruntime as ort  # lazy: [speech] extra
        from kokoro_onnx.tokenizer import Tokenizer

        meta = json.loads(Path(f"{model_path}.json").read_text(encoding="utf-8"))
        self._table = meta["phoneme_id_map"]
        self._speakers = meta["speaker_id_map"]
        self._rate = meta["audio"]["sample_rate"]
        self._phonemize = Tokenizer(vocab={c: 0 for key in self._table for c in key}).phonemize
        self._model = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
        self._lock = threading.Lock()

    async def synthesize(self, text: str, lang: LanguageConfig, speed: float) -> bytes:
        return await asyncio.to_thread(self._synthesize_sync, text, lang, speed)

    def _synthesize_sync(self, text: str, lang: LanguageConfig, speed: float) -> bytes:
        import numpy as np

        speaker = self._speakers[lang.tts_voice.removeprefix("piper:")]
        out = []
        for sentence in sentences(text):
            if sentence[-1] not in ".!?":
                sentence = sentence.rstrip("…,;:") + "."  # without an end, the last sound is swallowed
            ids = phoneme_ids(self._phonemize(sentence, lang.tts_lang), self._table)
            with self._lock:
                audio = self._model.run(None, {
                    "input": np.array([ids], dtype=np.int64),
                    "input_lengths": np.array([len(ids)], dtype=np.int64),
                    "scales": np.array([_NOISE, 1 / speed, _NOISE], dtype=np.float32),
                    "sid": np.array([speaker], dtype=np.int64),
                })[0].squeeze()
            if out:
                out.append(np.zeros(int(self._rate * _BREAK_S), dtype=np.float32))
            out.append(audio * (_LEVEL / max(float(np.abs(audio).max()), 1e-4)))
        return pcm_float_to_wav(np.concatenate(out) if out else [], self._rate)
