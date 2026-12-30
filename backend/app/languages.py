from dataclasses import dataclass, replace
from typing import Literal

Voice = Literal["f", "m"]  # the learner picks a woman's or a man's voice
# In scenes everyone has a voice of their own. We have one woman and one man per accent, so the
# others are the same two, deeper (2) or higher (3). A real recording can replace any of them.
CastVoice = Literal["f", "f2", "f3", "m", "m2", "m3"]
PITCH = {"f2": 0.89, "f3": 1.09, "m2": 0.88, "m3": 1.12}


@dataclass(frozen=True)
class LanguageConfig:
    code: str
    name_en: str
    native_name: str
    stt_code: str
    # The first is used until the learner picks. A name of Kokoro's, or "piper:<speaker>" (tts_piper.py)
    tts_voices: dict[Voice, str]
    tts_lang: str
    prompt_addendum: str
    level_note: str  # shown in UI next to CEFR levels
    variant: str | None = None  # e.g. "es-419" or "es-ES"; None for languages without variants
    voice: CastVoice | None = None

    @property
    def tts_voice(self) -> str:
        return self.tts_voices[self.voice[0] if self.voice else next(iter(self.tts_voices))]

    @property
    def pitch(self) -> float:
        return PITCH.get(self.voice or "", 1.0)


LANGUAGES: dict[str, LanguageConfig] = {
    "es": LanguageConfig(
        code="es",
        name_en="Spanish",
        native_name="Español",
        stt_code="es",
        tts_voices={"f": "ef_dora", "m": "em_alex"},
        # espeak's plain "es" is Castilian (graθias); "es-419" says grasias.
        tts_lang="es-419",
        prompt_addendum=(
            # A worked example, not a rule: Qwen3-8B ignored "never use vosotros"
            # (5/6 replies said "comprasteis"); with this example, 0/6.
            "Use neutral Latin American Spanish: tú for one person, ustedes for "
            'several. Example - learner: "Fui al cine con mi novio." You: "¡Qué '
            'divertido! ¿Qué película vieron?" (vieron, never visteis). Prefer '
            "high-frequency vocabulary."
        ),
        level_note="CEFR",
        variant="es-419",
    ),
    "ja": LanguageConfig(
        code="ja",
        name_en="Japanese",
        native_name="日本語",
        stt_code="ja",
        tts_voices={"f": "jf_alpha", "m": "jm_kumo"},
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


@dataclass(frozen=True)
class Variant:
    code: str  # BCP 47, e.g. "es-ES"
    region: str  # "Spain", shown to learners
    content_key: str | None  # the override table in course TOML ("es_ES"); None = the base text
    tts_lang: str
    prompt_addendum: str
    tts_voices: dict[Voice, str] | None = None  # None: the language's own


# A language's variants share one course, one deck and one progress record; the
# learner picks one and can switch. The first is the default and the base text.
VARIANTS: dict[str, tuple[Variant, ...]] = {
    "es": (
        Variant("es-419", "Latin America", None, "es-419", LANGUAGES["es"].prompt_addendum),
        Variant(
            "es-ES",
            "Spain",
            "es_ES",
            "es",
            # A worked example, as for Latin American Spanish: rules alone don't hold.
            "Use the Spanish of Spain: tú for one person, vosotros for several friends, "
            "usted / ustedes to be formal. Use Spain's words (el móvil, el coche, el ordenador, "
            "el billete, vale) and the present perfect for today. Example - learner: "
            '"Hoy fui al cine con mis amigos." You: "¡Qué bien! ¿Y qué película habéis visto?" '
            "(habéis visto, not vieron). Prefer high-frequency vocabulary.",
            # Recorded in Spain: Kokoro's voice says "grasias" even when given θ.
            # The man first: he said 24 of 25 z/ce/ci as θ, the woman 16 (docs/REAL_MODELS.md).
            {"m": "piper:M", "f": "piper:F"},
        ),
    ),
}


def variants(lang: str) -> tuple[Variant, ...]:
    return VARIANTS.get(lang, ())


def default_variant(lang: str) -> str | None:
    vs = variants(lang)
    return vs[0].code if vs else None


def find_variant(lang: str, code: str | None) -> Variant | None:
    """The variant with this code, the default if code is None or unknown, or
    None for a language without variants."""
    vs = variants(lang)
    return next((v for v in vs if v.code == code), vs[0] if vs else None)


def variant_state(lang: str, chosen: str | None) -> dict:
    """What the app shows about a learner's variant of `lang`: the one in use, whether
    they picked it themselves, and the choices (all empty for a language without)."""
    current = find_variant(lang, chosen)
    return {
        "variant": current.code if current else None,
        "variant_chosen": current is not None and chosen == current.code,
        "variants": [{"code": v.code, "region": v.region} for v in variants(lang)],
        "voice": next(iter(language_config(lang, chosen).tts_voices)),  # until they pick another
    }


def language_config(lang: str, variant: str | None = None, voice: CastVoice | None = None) -> LanguageConfig:
    """LANGUAGES[lang] in the learner's variant: its accent, voice and Kai's instructions."""
    base = replace(LANGUAGES[lang], voice=voice)
    v = find_variant(lang, variant)
    if v is None:
        return base
    return replace(base, variant=v.code, tts_lang=v.tts_lang, prompt_addendum=v.prompt_addendum,
                   tts_voices=v.tts_voices or base.tts_voices)
