from app.tutor.chunking import SentenceChunker, split_sentences


def test_splits_western_sentences_across_chunks():
    c = SentenceChunker()
    out = c.feed("¡Qué bien! Yo también quiero practicar. ¿Qué hi")
    out += c.feed("ciste hoy?")
    tail = c.flush()
    assert out == ["¡Qué bien!", "Yo también quiero practicar.", "¿Qué hiciste hoy?"]
    assert tail == ""


def test_splits_japanese_punctuation():
    parts = split_sentences("こんにちは！日本語の勉強、頑張っていますね。今日は何をしましたか？")
    assert parts == ["こんにちは！", "日本語の勉強、頑張っていますね。", "今日は何をしましたか？"]


def test_flush_returns_unterminated_tail():
    c = SentenceChunker()
    assert c.feed("Primero. Y luego") == ["Primero."]
    assert c.flush() == "Y luego"


def test_newline_is_a_boundary():
    assert split_sentences("Hola\n¿qué tal?") == ["Hola", "¿qué tal?"]


def test_ellipsis_and_trailing_quote_stay_attached():
    assert split_sentences('Dijo "hola." Y se fue.') == ['Dijo "hola."', "Y se fue."]
