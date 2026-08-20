from dataclasses import dataclass


@dataclass(frozen=True)
class LanguageConfig:
    code: str
    name_en: str
    native_name: str
    stt_code: str
    tts_voice: str
    tts_lang: str
    prompt_addendum: str
    level_note: str  # shown in UI next to CEFR levels


LANGUAGES: dict[str, LanguageConfig] = {
    "es": LanguageConfig(
        code="es",
        name_en="Spanish",
        native_name="Español",
        stt_code="es",
        tts_voice="ef_dora",
        tts_lang="es",
        prompt_addendum=(
            "Use neutral Latin American Spanish and the tú form. "
            "Prefer high-frequency vocabulary."
        ),
        level_note="CEFR",
    ),
    "ja": LanguageConfig(
        code="ja",
        name_en="Japanese",
        native_name="日本語",
        stt_code="ja",
        tts_voice="jf_alpha",
        tts_lang="ja",
        prompt_addendum=(
            "At A1-A2, prefer kana and only very common kanji, simple particles, and the "
            "polite です/ます form. From B1, use normal kanji and mix polite/casual as "
            "context suggests. Never write romaji: the app renders reading help itself, "
            "and romaji would be spoken aloud twice."
        ),
        level_note="CEFR (≈JLPT: A1≈N5, A2≈N4, B1≈N3, B2≈N2, C1≈N1)",
    ),
}

LEVELS = ["A1", "A2", "B1", "B2", "C1"]

# Slower buddy speech for lower levels; 1.0 is natural speed.
TTS_SPEED_BY_LEVEL = {"A1": 0.8, "A2": 0.85, "B1": 0.9, "B2": 0.95, "C1": 1.0}


def tts_speed(level: str) -> float:
    return TTS_SPEED_BY_LEVEL.get(level, 1.0)
