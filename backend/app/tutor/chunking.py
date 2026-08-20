import re

# Sentence boundary: western/CJK terminators, optionally followed by closing
# quotes/brackets and whitespace. A newline also ends a chunk.
_SENTENCE_RE = re.compile(r'.*?(?:[.!?。！？…]+|\n)[\s"\'」』)\]]*', re.DOTALL)


class SentenceChunker:
    """Splits a token stream into complete sentences so TTS can start speaking
    the first sentence while the model is still writing the rest."""

    def __init__(self) -> None:
        self._buf = ""

    def feed(self, text: str) -> list[str]:
        self._buf += text
        out: list[str] = []
        while True:
            m = _SENTENCE_RE.match(self._buf)
            if not m or m.end() == 0:
                return out
            sentence = m.group(0).strip()
            self._buf = self._buf[m.end() :]
            if sentence:
                out.append(sentence)

    def flush(self) -> str:
        rest = self._buf.strip()
        self._buf = ""
        return rest


def split_sentences(text: str) -> list[str]:
    chunker = SentenceChunker()
    parts = chunker.feed(text)
    tail = chunker.flush()
    if tail:
        parts.append(tail)
    return parts
