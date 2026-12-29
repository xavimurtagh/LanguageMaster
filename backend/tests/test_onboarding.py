from app.tutor import onboarding


def test_seed_summary():
    assert onboarding.seed_summary(None, "") is None
    s = onboarding.seed_summary("travel", "cooking, football")
    assert "travel" in s and "cooking" in s
    assert onboarding.seed_summary("bogus", "anime") == "Interests: anime."
