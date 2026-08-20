from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Runtime configuration. All fields can be set via env vars with the LM_ prefix."""

    # "mock" runs with no models installed; "local" uses the real providers below.
    providers: str = "mock"

    # Any OpenAI-compatible chat endpoint: Ollama (default), vLLM, Groq, OpenRouter...
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_key: str = ""
    llm_model: str = "qwen3:8b"

    # faster-whisper model size: tiny/base/small/medium/large-v3 (or distil variants)
    stt_model: str = "small"
    stt_device: str = "auto"
    stt_compute_type: str = "auto"

    # Kokoro ONNX assets (download once; see README)
    kokoro_model_path: str = "models/kokoro-v1.0.onnx"
    kokoro_voices_path: str = "models/voices-v1.0.bin"

    db_path: str = "languagemaster.db"

    model_config = {"env_prefix": "LM_"}


settings = Settings()
