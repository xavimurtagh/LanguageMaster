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
            # A worked example, not a rule: Qwen3-8B ignored "never use vosotros"
            # (5/6 replies said "comprasteis"); with this example, 0/6.
            "Use neutral Latin American Spanish: tú for one person, ustedes for "
            'several. Example - learner: "Fui al cine con mi novio." You: "¡Qué '
            'divertido! ¿Qué película vieron?" (vieron, never visteis). Prefer '
            "high-frequency vocabulary."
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
            # Worked example: casual endings (いいね！面白かった？) at A1 dropped
            # from 2/6 replies to 0/6 with it; a bare rule did not hold.
            "At A1-A2, prefer kana and only very common kanji, simple particles, and the "
            "polite です/ます form in every sentence (example - learner: "
            '"きのう映画を見ました。" you: "いいですね！どんな映画でしたか？"; never '
            "casual endings like 〜の？ or 〜た？ at these levels). From B1, use normal "
            "kanji and mix polite/casual as context suggests. Never write romaji: the "
            "app renders reading help itself, and romaji would be spoken aloud twice."
        ),
        level_note="CEFR (≈JLPT: A1≈N5, A2≈N4, B1≈N3, B2≈N2, C1≈N1)",
    ),
}

LEVELS = ["A1", "A2", "B1", "B2", "C1"]

# Slower buddy speech for lower levels; 1.0 is natural speed.
TTS_SPEED_BY_LEVEL = {"A1": 0.8, "A2": 0.85, "B1": 0.9, "B2": 0.95, "C1": 1.0}


def tts_speed(level: str) -> float:
    return TTS_SPEED_BY_LEVEL.get(level, 1.0)
