"""Japanese TTS phonemes. Needs the [speech] extra, so it is skipped in a plain dev install."""

import pytest

pytest.importorskip("pyopenjtalk")
pytest.importorskip("jaconv")

from app.providers.ja_phonemes import japanese_phonemes  # noqa: E402

# Kokoro v1.0's phoneme vocabulary (the symbols misaki's ja converter can emit
# that Kokoro knows). Anything outside it is silently dropped by Kokoro.
KOKORO_JA_SYMBOLS = set("abdefhijkmnoprstuvwzɕɡɨɯɲɴɸɾʔʥʦʨʣʲβçŋː .,!?—“”«»:;") | {"\u0303"}


@pytest.mark.parametrize(
    "text, expected",
    [
        ("今日は", "kʲoː βa"),  # きょうは: particle は said わ
        ("市場へ行きます", "iʨiba e ikʲimasɨ"),  # override: いちば, not しじょう
        ("日本へ", "ɲihoɴ e"),  # override: にほん, not にっぽん
        ("日本人です", "ɲihoɲʥiɴ desɨ"),
        ("三本", "saɴ boɴ"),
        ("八百", "haʔpʲakɯ"),  # not やお, as in 八百屋
        ("八百屋", "jaoja"),
        ("一分", "iʔpɯɴ"),
        ("お母さん", "okaːsaɴ"),
        ("これは いちまん円です。", "koɾe βa iʨi maɴeɴ desɨ."),  # not まる, "circle"
        ("ノ", "no"),  # was silent
        ("怒り", "ikaɾʲi"),  # the noun
        ("怒ります", "okoɾʲimasɨ"),  # and the verb
        ("丈夫", "ʥoːbɯ"),  # not じょうふ
        ("べんきょう", "beŋkʲoː"),  # ん assimilates before k
        ("何ですか", "naɴ desɨ ka"),
        ("何時ですか", "naɲʥi desɨ ka"),
        ("何曜日", "naɴjoːbʲi"),
        ("入っても いいですか。", "haiʔte mo ii desɨ ka."),  # っ survives the word split
        ("行きません", "ikʲimaseɴ"),
        ("会いましょう！", "aimaɕoː!"),
        ("読んでください", "jonde kɯdasai"),
        ("お茶", "oʨa"),
        ("12月25日", "ʥɨːɲiɡaʦɨ ɲi ʥɨː ɡo ɲiʨi"),
        ("「はい」と言った。", "“hai” to iʔta."),
    ],
)
def test_readings(text, expected):
    assert japanese_phonemes(text) == expected


def test_every_symbol_is_in_kokoro_vocab():
    text = "きゃりーぱみゅぱみゅ、ぎょうざ、りょこう、びょういん。がっこうで、3時に会いましょう！"
    assert set(japanese_phonemes(text)) <= KOKORO_JA_SYMBOLS


def test_empty_text():
    assert japanese_phonemes("") == ""


def test_the_voice_reads_what_the_lessons_show():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import check_voice

    wrong = [w for w in check_voice.misread(check_voice.texts())]
    assert not wrong, wrong[:5]
