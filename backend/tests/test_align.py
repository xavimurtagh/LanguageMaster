from app.pronunciation.align import align, same_es
from app.pronunciation.es_g2p import sentence_phones


def heard(s: str) -> list[str]:
    return s.split()


def expected(text: str) -> list[list[str]]:
    return [p for _, p in sentence_phones(text)]


def test_native_recognizer_output_aligns_with_no_errors():
    # Real recognizer output for Kokoro's native Spanish voice (docs/REAL_MODELS.md).
    text = "El perro de mi hermano corre rápido por la calle."
    out = align(expected(text), heard("e l p e r o ð e m i e r m a n o k o r e r a p i ð o p o r l a k a dʒ e"))
    assert len(out) == 10 and all(not w.errors for w in out)


def test_english_accented_output_flags_the_right_words():
    # Real recognizer output for an American voice reading the same sentence.
    text = "El perro de mi hermano corre rápido por la calle."
    out = align(expected(text), heard("ɛ l p ɛ ɹ oː d ə m aɪ h ɚ m ɑː n oʊ k ɔ d ɹ a p iː d oː p oː l ə k æ l"))
    words = [w for w, _ in sentence_phones(text)]
    flagged = {words[i] for i, w in enumerate(out) if w.errors}
    assert {"perro", "de", "mi", "hermano"} <= flagged
    perro = [(s.expected, s.heard) for s in out[1].errors]
    assert ("r", "ɹ") in perro


def test_regional_variants_and_allophones_are_not_errors():
    assert same_es("ʝ", "dʒ") and same_es("ʝ", "ʎ")  # ll/y
    assert same_es("s", "θ")  # seseo/distinción
    assert same_es("b", "β") and same_es("d", "ð") and same_es("ɡ", "ɣ")
    assert same_es("r", "ɾ")  # the recognizer can't tell tap from trill
    assert same_es("e", "ɛ") and same_es("o", "oː")
    assert not same_es("r", "ɹ") and not same_es("e", "ə") and not same_es("o", "oʊ")
    assert not same_es("ɲ", "n")  # año vs ano


def test_insertion_at_start_belongs_to_first_word():
    out = align([["o", "l", "a"]], heard("x o l a"))
    assert [(s.op, s.heard) for s in out[0].errors] == [("ins", "x")]
