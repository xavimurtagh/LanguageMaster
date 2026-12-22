"""Spanish spelling -> expected sounds: Latin American norms, or Spain's with `distincion`.

Spanish spelling is regular enough for rules, and rules let us choose the norm:
espeak's Spanish is Castilian (θ for z/ce/ci, ʎ for ll), which would mark a
perfectly good Latin American "s" or "y" as an error. Output symbols match the
phoneme recognizer's vocabulary (espeak-style IPA).

Allophones (b~β, d~ð, g~ɣ, n~ŋ) are produced in their base form; the aligner
treats them as equivalent, as it does regional variants (ll/y, s/θ, j/h).
"""

import re
import unicodedata

_VOWELS = set("aeiou")
_STRIP_ACCENTS = str.maketrans("áéíóúü", "aeiouu")
_WORD = re.compile(r"[a-záéíóúüñ]+", re.IGNORECASE)


def words(text: str) -> list[str]:
    """Orthographic words, in order (punctuation and digits dropped)."""
    return _WORD.findall(unicodedata.normalize("NFC", text))


def word_phones(word: str, distincion: bool = False) -> list[str]:
    """`distincion`: Spain's θ for z and for c before e / i (Latin America says s)."""
    w = unicodedata.normalize("NFC", word.lower())
    has_diaeresis = "ü" in w
    w = w.translate(_STRIP_ACCENTS)
    out: list[str] = []
    i, n = 0, len(w)

    def nxt(k: int = 1) -> str:
        return w[i + k] if i + k < n else ""

    while i < n:
        c = w[i]
        two = w[i : i + 2]
        if two == "ch":
            out.append("tʃ")
            i += 2
            continue
        if two == "ll":
            out.append("ʝ")
            i += 2
            continue
        if two == "rr":
            out.append("r")
            i += 2
            continue
        if two == "qu" and nxt(2) in ("e", "i"):
            out.append("k")
            i += 2
            continue
        if two == "gu" and nxt(2) in ("e", "i"):
            out.append("ɡ")
            if has_diaeresis:  # pingüino: the u is pronounced
                out.append("u")
            i += 2
            continue
        if c == "c":
            out.append(("θ" if distincion else "s") if nxt() in ("e", "i") else "k")
        elif c == "g":
            out.append("x" if nxt() in ("e", "i") else "ɡ")
        elif c == "j":
            out.append("x")
        elif c == "z":
            out.append("θ" if distincion else "s")
        elif c == "h":
            pass  # silent
        elif c == "v":
            out.append("b")
        elif c == "ñ":
            out.append("ɲ")
        elif c == "r":
            # Trill at the start of a word and after n, l, s; tap elsewhere.
            prev = w[i - 1] if i else ""
            out.append("r" if i == 0 or prev in ("n", "l", "s") else "ɾ")
        elif c == "y":
            # Vowel-like at the end of a word or on its own (y, hoy, muy).
            out.append("i" if i == n - 1 else "ʝ")
        elif c == "x":
            out.extend(["s"] if i == 0 else ["k", "s"])
        elif c == "w":
            out.append("u")
        elif c in _VOWELS or c in "bdfklmnpst":
            out.append(c)
        # anything else (foreign letters) is dropped
        i += 1
    return out


def sentence_phones(text: str, distincion: bool = False) -> list[tuple[str, list[str]]]:
    """[(word, phones)] for each word that has at least one sound."""
    return [(w, p) for w in words(text) if (p := word_phones(w, distincion))]
