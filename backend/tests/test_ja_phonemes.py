"""Japanese TTS phonemes. Needs the [local] extra and pyopenjtalk's dictionary,
so it is skipped in a plain dev install."""

import pytest

pytest.importorskip("pyopenjtalk")
pytest.importorskip("misaki")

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
        ("一分", "iʔpɯɴ"),
        ("お母さん", "okaːsaɴ"),
        ("べんきょう", "beŋkʲoː"),  # ん assimilates before k
    ],
)
def test_readings(text, expected):
    assert japanese_phonemes(text) == expected


def test_every_symbol_is_in_kokoro_vocab():
    text = "きゃりーぱみゅぱみゅ、ぎょうざ、りょこう、びょういん。がっこうで、3時に会いましょう！"
    assert set(japanese_phonemes(text)) <= KOKORO_JA_SYMBOLS


def test_empty_text():
    assert japanese_phonemes("") == ""
