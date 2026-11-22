from app.tutor.ruby import annotate, split_okurigana


def segs(text):
    return annotate(text, "ja")


def furi_of(segments, t):
    return next(s["furi"] for s in segments if s["t"] == t)


def test_non_japanese_returns_none():
    assert annotate("hola amigo", "es") is None
    assert annotate("", "ja") is None


def test_segments_reassemble_original_text_exactly():
    for text in [
        "今日は元気ですか？",
        "日本語の勉強、頑張っていますね。",
        "お茶を飲みます。 Hello 123!",
        "東京へ行きたいです",
    ]:
        assert "".join(s["t"] for s in segs(text)) == text


def test_context_reading_kyou_not_konnichiwa():
    s = segs("今日は何をしましたか？")
    assert furi_of(s, "今日") == "きょう"


def test_nani_vs_nan():
    assert furi_of(segs("何を食べますか"), "何") == "なに"
    assert furi_of(segs("何でですか"), "何") == "なん"


def test_nihon_override():
    assert furi_of(segs("日本に行きます"), "日本") == "にほん"


def test_furigana_only_over_kanji():
    s = segs("頑張っています")
    assert {"t": "頑張", "furi": "がんば"}.items() <= next(x for x in s if x["t"] == "頑張").items()
    assert any(x["t"] == "っ" and x["furi"] is None for x in s)
    # kana-only words never get furigana
    assert all(x["furi"] is None for x in s if x["t"] in ("て", "い", "ます"))


def test_particles_romanized_as_spoken():
    s = segs("こんにちは！東京へ行きます。私は本を読みます")
    roma = " ".join(x["roma"] for x in s if x["roma"])
    assert "konnichiwa" in roma
    assert " e " in f" {roma} "  # へ particle
    assert " wa " in f" {roma} "  # は particle
    assert " o " in f" {roma} "  # を particle


def test_split_okurigana_unit():
    assert split_okurigana("頑張っ", "がんばっ") == [("頑張", "がんば"), ("っ", None)]
    assert split_okurigana("お茶", "おちゃ") == [("お", None), ("茶", "ちゃ")]
    assert split_okurigana("勉強", "べんきょう") == [("勉強", "べんきょう")]
