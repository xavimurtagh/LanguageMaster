from app.tutor.level import suggest_level


def test_needs_minimum_samples():
    assert suggest_level("A2", ["B1"] * 4) is None
    assert suggest_level("A2", ["B1"] * 5) == "B1"


def test_moves_one_band_toward_median_only():
    assert suggest_level("A1", ["C1"] * 6) == "A2"
    assert suggest_level("B2", ["A1"] * 6) == "B1"


def test_no_suggestion_when_median_matches():
    assert suggest_level("A2", ["A2", "A2", "A1", "B1", "A2"]) is None


def test_ignores_junk_estimates():
    assert suggest_level("A2", ["??", "B1", "B1", "B1", "B1", "B1"]) == "B1"
    assert suggest_level("A2", ["??"] * 10) is None


def test_unknown_current_level_is_safe():
    assert suggest_level("N5", ["B1"] * 6) is None
