import pytest

from app.tutor.ja_grammar import apply_fixes, find_adjective_errors


@pytest.mark.parametrize(
    "text, original, corrected",
    [
        ("みかんは、おいしいかったです。", "おいしいかった", "おいしかった"),
        ("とても たのしいでした。", "たのしいでした", "たのしかったです"),
        ("さむいでしたね", "さむいでした", "さむかったです"),
        ("大きいかったです", "大きいかった", "大きかった"),
        ("えいがは いいでした。", "いいでした", "よかったです"),
        ("いいかった", "いいかった", "よかった"),
    ],
)
def test_finds_and_fixes_i_adjective_past_errors(text, original, corrected):
    fixes = find_adjective_errors(text)
    assert [(f.original, f.corrected) for f in fixes] == [(original, corrected)]
    assert corrected in apply_fixes(text, fixes)


@pytest.mark.parametrize(
    "text",
    [
        "うみがきれいでした。",  # きれい is a na-adjective: correct
        "ゆうめいでした",
        "きらいでした。",
        "おいしかったです。",
        "かわいかった。",
        "たのしかったです。",
        "おいしいです。",
        "",
    ],
)
def test_leaves_correct_japanese_alone(text):
    assert find_adjective_errors(text) == []


def test_finds_error_in_a_later_sentence():
    """The model's analysis missed exactly this (4/4 runs)."""
    text = "きのう ともだちと えいがを みました。とても たのしいでした。"
    assert [f.corrected for f in find_adjective_errors(text)] == ["たのしかったです"]


from app.tutor.ja_grammar import find_errors, find_particle_errors  # noqa: E402


@pytest.mark.parametrize(
    "text, original, corrected",
    [
        ("わたしは ねこを すきです。", "ねこを すき", "ねこが すき"),
        ("ねこを好きです", "ねこを好き", "ねこが好き"),
        ("テニスを じょうずです", "テニスを じょうず", "テニスが じょうず"),
        ("くるまを ほしいです", "くるまを ほしい", "くるまが ほしい"),
        ("やさいを きらいです", "やさいを きらい", "やさいが きらい"),
        ("バスを のりました", "バスを のり", "バスに のり"),
        ("ともだちを あいました", "ともだちを あい", "ともだちに あい"),
    ],
)
def test_finds_fixed_particle_errors(text, original, corrected):
    fixes = find_particle_errors(text)
    assert [(f.original, f.corrected) for f in fixes] == [(original, corrected)]
    assert fixes[0].error_type == "particle"


@pytest.mark.parametrize(
    "text",
    ["ほんを よみました", "えきを あるきました", "ねこが すきです", "バスに のりました", "ともだちに あいました"],
)
def test_correct_particles_are_left_alone(text):
    assert find_particle_errors(text) == []


def test_find_errors_combines_both_kinds():
    text = "わたしは ねこを すきです。とても かわいいでした。"
    assert {f.corrected for f in find_errors(text)} == {"ねこが すき", "かわいかったです"}
