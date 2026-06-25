# LanguageMaster

An evidence-based, voice-first AI **language buddy** for the web — a patient
partner you can *talk to* anytime about your day, your hobbies, or the show
you're watching, that quietly does the pedagogy in the background: level-adapted
conversation, gentle correction, pronunciation help, and spaced review built
from your own conversations.

> **Status: planning / pre-build.** See the full scope, research basis,
> architecture, cost model, and roadmap in **[`docs/PROJECT_PLAN.md`](docs/PROJECT_PLAN.md)**.

## The idea in one loop
1. You talk (voice or text) in your target language.
2. It adapts to your level and keeps the conversation flowing.
3. It gently corrects you and captures new words + your mistakes.
4. Those become a personalized spaced-repetition review deck.
5. It remembers you — goals, interests, history — so every session builds on the last.

## Why it's different
Most apps optimize engagement (streaks, points), not proficiency — so people
quit still unable to hold a conversation. LanguageMaster fuses what actually
works: **comprehensible input + real interaction + spaced retrieval + targeted
feedback**, with deep memory of the learner, and a **language-agnostic**
architecture.

## Planned stack (MVP)
Next.js (web) · FastAPI (Python) · PostgreSQL · streaming voice pipeline
(speech-to-text → **Claude Sonnet 4.6** → text-to-speech) · FSRS spaced
repetition. Pronunciation scoring and comprehensible-input/media features follow
in later phases.

See [`docs/PROJECT_PLAN.md`](docs/PROJECT_PLAN.md) for details and open decisions.
