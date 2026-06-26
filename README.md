# LanguageMaster

A **free**, evidence-based, voice-first AI **language buddy** for the web — a
patient partner you can *talk to* anytime about your day, your hobbies, or the
show you're watching, that quietly does the pedagogy in the background:
level-adapted conversation, gentle correction, pronunciation help, and spaced
review built from your own conversations.

**Mission: accessible to all** — free, open-source, funded by donations and
light (non-intrusive) advertising, not subscriptions.

> **Status: planning / pre-build.** Full scope, research basis, architecture,
> cost model, and roadmap: **[`docs/PROJECT_PLAN.md`](docs/PROJECT_PLAN.md)**.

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
