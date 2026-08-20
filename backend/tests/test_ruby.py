from app.tutor.ruby import annotate


def test_non_japanese_returns_none():
    assert annotate("hola amigo", "es") is None
    assert annotate("", "ja") is None


def test_kanji_segments_get_furigana():
    segments = annotate("日本語を勉強しています", "ja")
    assert segments is not None
    by_text = {s["t"]: s for s in segments}
    assert by_text["日本語"]["furi"] == "にほんご"
    assert any(s["t"] == "を" and s["furi"] is None for s in segments)


def test_segments_reassemble_original_text():
    text = "今日は元気ですか？"
    segments = annotate(text, "ja")
    assert "".join(s["t"] for s in segments) == text


def test_romaji_is_available():
    segments = annotate("勉強", "ja")
    assert segments[0]["roma"].startswith("benkyo")
