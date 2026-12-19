import pytest

from app.pronunciation.es_g2p import sentence_phones, word_phones


@pytest.mark.parametrize(
    "word, phones",
    [
        ("perro", "p e r o"),
        ("pero", "p e ɾ o"),
        ("rápido", "r a p i d o"),  # initial r trills
        ("honra", "o n r a"),  # r after n trills; h silent
        ("hermano", "e ɾ m a n o"),
        ("calle", "k a ʝ e"),  # yeísmo
        ("cielo", "s i e l o"),  # seseo
        ("zapato", "s a p a t o"),
        ("queso", "k e s o"),
        ("guitarra", "ɡ i t a r a"),
        ("pingüino", "p i n ɡ u i n o"),
        ("gente", "x e n t e"),
        ("jardín", "x a ɾ d i n"),
        ("chico", "tʃ i k o"),
        ("niño", "n i ɲ o"),
        ("vaca", "b a k a"),
        ("yo", "ʝ o"),
        ("hoy", "o i"),
        ("muy", "m u i"),
        ("y", "i"),
        ("taxi", "t a k s i"),
        ("café", "k a f e"),
    ],
)
def test_word_phones(word, phones):
    assert " ".join(word_phones(word)) == phones


def test_sentence_keeps_words_and_drops_punctuation():
    out = sentence_phones("¡Hola, Ana! ¿Qué tal?")
    assert [w for w, _ in out] == ["Hola", "Ana", "Qué", "tal"]
    assert out[0][1] == ["o", "l", "a"]
