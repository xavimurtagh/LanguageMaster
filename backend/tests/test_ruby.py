import pytest

from app.tutor.ruby import annotate, split_okurigana


def segs(text):
    return annotate(text, "ja")


def reading(text):
    """Whole-text reading: furigana where present, the text itself elsewhere."""
    return "".join(s["furi"] or s["t"] for s in segs(text))


def roma(text):
    return " ".join(s["roma"] for s in segs(text) if s["roma"])


def test_non_japanese_returns_none():
    assert annotate("hola amigo", "es") is None
    assert annotate("", "ja") is None


@pytest.mark.parametrize(
    "text",
    ["今日は元気ですか？", "日本語の勉強、頑張っていますね。", "お茶を飲みます。 Hello 123!",
     "東京へ行きたいです", "三本 と ２５日", "😀 絵文字も大丈夫"],
)
def test_segments_reassemble_original_text_exactly(text):
    assert "".join(s["t"] for s in segs(text)) == text


# Every word below was read WRONG by the previous analyzer (unidic-lite) and is
# first-year learner vocabulary. Wrong furigana teaches wrong words.
@pytest.mark.parametrize(
    "word,kana",
    [
        ("お母さん", "おかあさん"), ("お父さん", "おとうさん"), ("日本人", "にほんじん"),
        ("土曜日", "どようび"), ("月曜日", "げつようび"), ("何曜日", "なんようび"),
        ("世界中", "せかいじゅう"), ("日本中", "にほんじゅう"), ("一日中", "いちにちじゅう"),
        ("午前中", "ごぜんちゅう"), ("魚市場", "うおいちば"), ("二十歳", "はたち"),
        ("明日", "あした"), ("今日", "きょう"), ("今年", "ことし"), ("私", "わたし"),
        ("二日", "ふつか"), ("四日", "よっか"), ("二十日", "はつか"), ("六月一日", "ろくがつついたち"),
        ("四月", "しがつ"), ("七月", "しちがつ"), ("九月", "くがつ"),
        ("四時", "よじ"), ("七時", "しちじ"), ("九時", "くじ"),
        ("一分", "いっぷん"), ("三分", "さんぷん"), ("六分", "ろっぷん"),
        ("一本", "いっぽん"), ("三本", "さんぼん"), ("二十一本", "にじゅういっぽん"), ("3本", "さんぼん"),
        ("一杯", "いっぱい"), ("一階", "いっかい"), ("三階", "さんがい"),
        ("一人", "ひとり"), ("三人", "さんにん"), ("三百", "さんびゃく"), ("八百", "はっぴゃく"),
        ("何本", "なんぼん"), ("何階", "なんがい"), ("二〇二六年", "にせんにじゅうろくねん"),
        ("一緒", "いっしょ"), ("一番", "いちばん"), ("一つ", "ひとつ"),
    ],
)
def test_learner_vocabulary_reads_correctly(word, kana):
    assert reading(word) == kana


def test_ambiguous_juppun_vs_juubun_follows_context():
    assert reading("十分です") == "じゅうぶんです"  # "enough"
    assert reading("十分後に").startswith("じゅっぷん")  # "ten minutes later"


def test_context_reading_kyou_not_konnichiwa():
    assert reading("今日は何をしましたか？").startswith("きょうはなにを")


def test_nani_vs_nan():
    assert reading("何を食べますか").startswith("なにを")
    assert reading("何でですか").startswith("なんで")


def test_furigana_only_over_kanji():
    s = segs("頑張っています")
    assert {"t": "頑張", "furi": "がんば"}.items() <= next(x for x in s if x["t"] == "頑張").items()
    assert any(x["t"] == "っ" and x["furi"] is None for x in s)
    assert all(x["furi"] is None for x in s if x["t"] in ("て", "い", "ます"))


def test_particles_and_greetings_romanized_as_spoken():
    r = roma("こんにちは！東京へ行きます。私は本を読みます")
    assert r.startswith("konnichiwa")
    padded = f" {r} "
    assert " e " in padded and " wa " in padded and " o " in padded


def test_sokuon_and_katakana_romaji():
    assert roma("頑張ってください") == "ganbatte kudasai"
    assert roma("ちょっと待ってください").startswith("chotto matte")
    assert roma("コーヒーを三杯").startswith("koohii o sanbai")


def test_split_okurigana_unit():
    assert split_okurigana("頑張っ", "がんばっ") == [("頑張", "がんば"), ("っ", None)]
    assert split_okurigana("お茶", "おちゃ") == [("お", None), ("茶", "ちゃ")]
    assert split_okurigana("勉強", "べんきょう") == [("勉強", "べんきょう")]


@pytest.mark.parametrize("text,reading", [
    ("何時ですか", "なんじですか"),            # not いつ
    ("何時に おきますか", "なんじにおきますか"),
    ("二時四十分です", "にじよんじゅっぷんです"),  # 四 + 十分 split by the dictionary
    ("三時十分", "さんじじゅっぷん"),          # minutes after 〜時, not じゅうぶん
    ("十分です", "じゅうぶんです"),            # "enough" stays
    ("何時何分ですか", "なんじなんぷんですか"),
])
def test_learner_time_readings(text, reading):
    from app.tutor.ruby import annotate, _to_hiragana

    got = "".join(s["furi"] or _to_hiragana(s["t"]) for s in annotate(text, "ja"))
    assert got.replace(" ", "") == reading


@pytest.mark.parametrize("text,roma", [
    ("さんびゃく円です", "sanbyaku en desu"),   # kana numbers stay whole
    ("はっせんごひゃく円", "hassengohyaku en"),
    ("にじゅう円", "nijuu en"),
])
def test_kana_numbers_before_yen(text, roma):
    from app.course.answers import ja_romaji

    assert ja_romaji(text) == roma


@pytest.mark.parametrize("text,reading", [
    ("雨が 降ります。", "あめがふります。"),  # 降 is ふ for rain and snow
    ("あした 雪が 降るでしょう。", "あしたゆきがふるでしょう。"),
    ("雨の 日に バスを 降ります。", "あめのひにばすをおります。"),  # and お for getting off
    ("絵を 描きます。", "えをかきます。"),
    ("この間、会いました。", "このあいだ、あいました。"),
    ("海は 深いです。", "うみはふかいです。"),
    ("避難所は どこですか。", "ひなんじょはどこですか。"),
    ("ホテルに 一泊します。", "ほてるにいっぱくします。"),
    ("正直に 言うべきです。", "しょうじきにいうべきです。"),
    ("日本に いる 間に 会います。", "にほんにいるあいだにあいます。"),
    ("時間に 間に合いました。", "じかんにまにあいました。"),
    ("間もなく 来ます。", "まもなくきます。"),
    ("一時間 待ちます。", "いちじかんまちます。"),
    ("三日間 泊まります。", "みっかかんとまります。"),
    ("カレーは 辛いです。", "かれーはからいです。"),
    ("辛くないですよ。", "からくないですよ。"),
    ("何泊ですか。", "なんぱくですか。"),
    ("何？", "なに？"), ("何してるの？", "なにしてるの？"), ("何、これ？", "なに、これ？"), ("何と言いますか。", "なんといいますか。"),
])
def test_words_the_dictionary_reads_wrong(text, reading):
    from app.tutor.ruby import _to_hiragana, annotate

    got = "".join(s["furi"] or _to_hiragana(s["t"]) for s in annotate(text, "ja"))
    assert got.replace(" ", "") == reading
