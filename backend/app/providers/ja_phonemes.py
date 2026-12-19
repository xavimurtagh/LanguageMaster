"""Japanese text -> Kokoro phonemes.

Kokoro-onnx phonemizes with espeak-ng, whose Japanese support is unusable: every
kanji is read aloud as "Chinese letter" and kana lose their vowels. Kokoro's
Japanese voices were trained on phonemes from misaki's cutlet converter, which
needs the full UniDic download. We keep misaki's kana->phoneme rules (so the
voices hear exactly the symbols they were trained on) but take word readings
from OpenJTalk, a dictionary built for Japanese TTS, and correct the few
everyday words it misreads with the same overrides the furigana use.

Requires the [local] extra (misaki[ja], pyopenjtalk). pyopenjtalk downloads its
dictionary (~23 MB, from GitHub) on first use.
"""

import re
import threading

from app.tutor.ruby import READING_OVERRIDES

# OpenJTalk reads these compounds as にっぽん-; everyday speech says にほん-.
_TTS_OVERRIDES = {"日本人": "にほんじん"}
_KANA_ONLY = re.compile(r"[^\u3040-\u30ffー]")
_lock = threading.Lock()  # OpenJTalk's frontend is not thread-safe
_converter = None


def _build_converter():
    import jaconv
    import pyopenjtalk
    from misaki.cutlet import HEPBURN, Cutlet, Word

    overrides = {
        k: jaconv.hira2kata(v) for k, v in {**READING_OVERRIDES, **_TTS_OVERRIDES}.items()
    }

    class OpenJTalkCutlet(Cutlet):
        def __init__(self) -> None:  # skip the UniDic tagger
            self.table = dict(HEPBURN)
            self.exceptions = {}

        def __call__(self, text: str) -> tuple[str, None]:
            if not text.strip():
                return "", None
            text = self._normalize_text(text)
            words = []
            for node in pyopenjtalk.run_frontend(text):
                surface = node["string"]
                if node["pos"] == "記号" or node["mora_size"] == 0:
                    words.append(Word(surface, surface, 3))
                    continue
                pron = overrides.get(surface) or _KANA_ONLY.sub("", node["pron"])
                words.append(Word(surface, jaconv.kata2hira(pron), 6))
            tokens = self._romaji_tokens(words)
            out = "".join(str(t) for t in tokens)
            ps = re.sub(r"\s+", " ", out.strip()).replace("(", "«").replace(")", "»")
            ps = re.sub(r'(?<![!",.:;?»—…”]) (?=ʔ)|(?<=ʔ) (?!["«“])', "", ps)
            return ps, None

    return OpenJTalkCutlet()


def japanese_phonemes(text: str) -> str:
    global _converter
    with _lock:
        if _converter is None:
            _converter = _build_converter()
        phonemes, _ = _converter(text)
    return phonemes
