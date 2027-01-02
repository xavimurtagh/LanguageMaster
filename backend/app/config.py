from typing import Literal

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Runtime configuration. All fields can be set via env vars with the LM_ prefix."""

    # "mock" runs with no models installed; "local" uses the real providers below.
    providers: str = "mock"

    # Kai (Talk, and stories written on request) needs a language model on a fast graphics
    # card. Off: the app says Kai comes later and everything else works.
    kai: bool = False

    # Show what is written but not published yet (backend/drafts, docs/COURSE_PLAN.md): to try
    # new units and stories on your own computer. Never in production.
    drafts: bool = False
    # Only the Sounds page of those drafts (docs/SOUNDS.md), the rest as learners see it.
    sounds: bool = False
    # Scenes heard again the way people really talk (`natural` in the course files): a trial, in unit 5 only.
    natural: bool = False

    # Any OpenAI-compatible chat endpoint: Ollama (default), vLLM, Groq, OpenRouter...
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_key: str = ""
    llm_model: str = "qwen3:8b"
    # Hybrid reasoning models (Qwen3) "think" before answering by default: on CPU
    # that is tens of seconds of silence per turn. A voice buddy needs replies now.
    llm_thinking: bool = False
    # Long generations (stories, adaptations) take minutes on a CPU.
    llm_timeout_s: float = 300.0
    # Start the per-turn analysis together with the reply. Only for servers that
    # batch concurrent requests (vLLM, Ollama with OLLAMA_NUM_PARALLEL>1 on a GPU);
    # on single-slot servers it would make the reply wait behind the analysis.
    analysis_parallel: bool = False
    # How many turn analyses may run at once across the whole app; the rest queue.
    # Give the LLM server at least this many slots PLUS one, so a conversation
    # reply always finds a free slot (llama-server -np 2 / OLLAMA_NUM_PARALLEL=2
    # for the default of 1). On a CPU an analysis outlasts a learner's turn, so
    # without this cap they pile up and fill every slot.
    analysis_concurrency: int = 1
    # Proofread stories and adapted texts before the learner sees them (a second
    # LLM call; ~30 s extra on a CPU, about a second on a GPU).
    proofread_texts: bool = True

    # faster-whisper model size: tiny/base/small/medium/large-v3 (or distil variants)
    stt_model: str = "small"
    stt_device: str = "auto"
    stt_compute_type: str = "auto"

    # Kokoro ONNX assets (download once; see README)
    kokoro_model_path: str = "models/kokoro-v1.0.onnx"
    kokoro_voices_path: str = "models/voices-v1.0.bin"

    # The voices of Spain (Piper; needs the .onnx.json next to it). Without them, Spain's
    # Spanish is spoken by the Latin American voices.
    spain_voice_path: str = "models/es_ES-sharvard-medium.onnx"

    # The voices from Colombia: the Latin American course's lines, recorded ahead (docs/SOUNDS.md).
    # Without the file, or for a line it doesn't have, Kokoro's voices speak.
    recorded_voices_path: str = "models/voices-colombia.zip"

    # Pronunciation coach: int8 ONNX phoneme recognizer (model.onnx + vocab.json).
    # Without it, Spanish feedback is word-level only. See docs/REAL_MODELS.md.
    phoneme_model_dir: str = "models/phoneme"

    db_path: str = "languagemaster.db"
    # Spoken audio for course content is made once and kept here (a few MB per
    # language), so lessons cost no speech synthesis after the first learner.
    audio_cache_dir: str = "audio-cache"
    # Pictures and sounds from learners' own Anki decks, a private folder for each learner.
    media_dir: str = "card-media"
    anki_upload_mb: int = 300  # the biggest deck file
    anki_media_mb: int = 300  # kept per learner; past it, cards come without picture and sound

    # -- plans & payments (docs/BUSINESS_MODEL.md) ----------------------------
    # Units after the free ones need Plus for that course. Only in "accounts" mode:
    # a personal "single" install always has everything.
    paywall: bool = True
    # Paddle Billing. Payments are off until the client token, the webhook secret
    # and the prices are set. `paddle_prices` maps "<course or both>/<month|year>"
    # to a Paddle price id, e.g. {"es/year": "pri_01h...", "both/month": "pri_01h..."}.
    paddle_environment: Literal["sandbox", "production"] = "sandbox"
    paddle_client_token: str = ""
    paddle_webhook_secret: str = ""
    paddle_prices: dict[str, str] = {}

    # -- accounts & hosting ---------------------------------------------------
    # "accounts": every visitor gets a guest account (optionally named with a
    # password). "single": a personal install with one learner and no login.
    auth_mode: Literal["accounts", "single"] = "accounts"
    # Send the session cookie over HTTPS only. Turn on in production.
    cookie_secure: bool = False
    # Browser origins allowed to call the API (besides the server's own origin).
    allowed_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    # Behind a reverse proxy (Caddy, nginx): read the client IP from X-Forwarded-For.
    trust_proxy: bool = False
    # Daily fair-use limits per learner (see app/auth.py LIMITS).
    fair_use: bool = True
    # Guest accounts unused for this many days are deleted with their data.
    guest_retention_days: int = 180
    # Serve the built frontend (next build -> out/) from this directory, so the
    # whole app is one origin. Empty: API only (use `npm run dev` for the UI).
    frontend_dir: str = ""

    model_config = {"env_prefix": "LM_"}


settings = Settings()
