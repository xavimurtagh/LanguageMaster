# LanguageMaster

A **free**, evidence-based, voice-first AI **language buddy** for the web — a
patient partner you can *talk to* anytime about your day, your hobbies, or the
show you're watching, that quietly does the pedagogy in the background:
level-adapted conversation, gentle correction, pronunciation help, and spaced
review built from your own conversations.

**Mission: accessible to all** — free, open-source, funded by donations and
light (non-intrusive) advertising, not subscriptions.

> **Status: voice-loop spike built.** Full scope, research basis, architecture,
> cost model, and roadmap: **[`docs/PROJECT_PLAN.md`](docs/PROJECT_PLAN.md)**.

## Quickstart

**Try it instantly (mock mode — no models needed):**

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/uvicorn app.main:app --reload
# open http://localhost:8000  (canned replies + beep audio, full loop works)
.venv/bin/pytest   # run the test suite
```

**Real models, fully local & free (Spanish + Japanese):**

```bash
# 1. LLM: install Ollama (https://ollama.com) and pull the brain
ollama pull qwen3:8b

# 2. STT + TTS: install the local extra
cd backend && .venv/bin/pip install -e ".[local]"

# 3. Kokoro TTS assets (one-time, ~350 MB) into backend/models/
mkdir -p models
curl -L -o models/kokoro-v1.0.onnx  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -L -o models/voices-v1.0.bin   https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin

# 4. Run with real providers
LM_PROVIDERS=local .venv/bin/uvicorn app.main:app
```

**No GPU / weak machine?** Point the LLM at any OpenAI-compatible free tier and
keep STT/TTS local (Whisper `small` + Kokoro run fine on CPU):

```bash
LM_PROVIDERS=local \
LM_LLM_BASE_URL=https://api.groq.com/openai/v1 \
LM_LLM_API_KEY=... \
LM_LLM_MODEL=llama-3.3-70b-versatile \
.venv/bin/uvicorn app.main:app
```

Configuration is all env vars with the `LM_` prefix — see `backend/app/config.py`.
`/review` is the FSRS flashcard queue built from your own conversations.

## The idea in one loop
1. You talk (voice or text) in your target language.
2. It adapts to your level and keeps the conversation flowing.
3. It gently corrects you and captures new words + your mistakes.
4. Those become a personalized spaced-repetition (FSRS) review deck.
5. It remembers you — goals, interests, history — so every session builds on the last.

## Why it's different
Most apps optimize engagement (streaks, points), not proficiency — so people quit
still unable to hold a conversation. LanguageMaster fuses what actually works —
**comprehensible input + real interaction + spaced retrieval + targeted
feedback** — with deep memory of the learner, real pronunciation coaching, and a
**language-agnostic** core. **Spanish** at launch, **Japanese** as a
differentiator.

## How it stays free
No per-token API meter. The model layer is **open-source and self-hosted**, so
cost is a shared, fixed GPU bill (cents/user/month, ~$0 for on-device users) that
donations + light ads + grants can cover.

## Planned stack (MVP)
Next.js (web, with optional on-device WebGPU models) · **Python / FastAPI**
(backend) · PostgreSQL · streaming voice pipeline — **faster-whisper** (STT) →
**Qwen3** (open LLM brain, self-hosted via vLLM) → **Kokoro / MeloTTS / CosyVoice 2**
(TTS) · **FSRS** spaced repetition. Open phoneme-level pronunciation scoring and
comprehensible-input/media features follow in later phases.

See [`docs/PROJECT_PLAN.md`](docs/PROJECT_PLAN.md) for details and open decisions.
