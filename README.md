# LanguageMaster

A **free**, evidence-based, voice-first AI **language buddy** for the web — a
patient partner you can *talk to* anytime about your day, your hobbies, or the
show you're watching, that quietly does the pedagogy in the background:
level-adapted conversation, gentle correction, pronunciation help, and spaced
review built from your own conversations.

**Mission: accessible to all** — free, open-source, funded by donations and
light (non-intrusive) advertising, not subscriptions.

> **Status: Phase 1 built and running end to end on real open-source models**
> (a structured **Learn path** course, talk, placement, roleplays, reading studio
> with proofreading, pronunciation coach, review, progress), with accounts and a one-command deploy
> ([`docs/DEPLOY.md`](docs/DEPLOY.md)). Measurements: [`docs/REAL_MODELS.md`](docs/REAL_MODELS.md).
> Scope, research basis and roadmap: **[`docs/PROJECT_PLAN.md`](docs/PROJECT_PLAN.md)**.

What works today: sentence-streamed voice conversation (Spanish + Japanese) with
live transcript, gentle in-flow corrections + per-turn analysis, vocab flowing
into an FSRS review deck, **session memory** (Kai summarizes each session into a
learner profile it reads next time), **automatic level suggestions** from your
recent turns, Japanese **furigana/romaji** rendering (Sudachi readings plus a hand-built
counter-phonology engine, so 今日は→きょうは, 三本→さんぼん, 一分→いっぷん,
四月→しがつ, 市場→いちば), and per-turn latency readouts.

- **Learn path** (`/`, the home page): a structured beginner course that needs no
  AI model to run, from first word to **A2**. Japanese starts with **hiragana and
  katakana** (17 short sets, with memory aids, listening and real words built only
  from kana you've learned), then 14 units (N5 and the start of N4) that bring in
  54 kanji a few at a time, always with furigana; Spanish has 22 units
  (Latin American Spanish: numbers and time through past tenses, routines, the
  doctor, travel and comparisons). Each unit has five ~5-minute lessons -
  new words, more words, how it works (grammar), phrases, conversation - using six
  exercise types: pick the meaning, pick the word, listen and choose, build the
  sentence from tiles, type it (accents and long vowels get a kind "almost"; Japanese
  can be typed in kana, kanji or romaji; Spanish numbers in words or digits), and say it (checked by the pronunciation
  coach). Mistakes come back at the end of the lesson; finished lessons put their
  words into your review deck. A **Today** box shows the next lesson, words due and
  a nudge to talk with Kai. Audio is made once per sentence and cached, so the
  course costs almost nothing to serve. Content is plain TOML that's easy to review
  ([how to add a unit](#adding-course-content)).
- **Listen** (`/listen`): a few minutes of what you have already met, as one sound without text,
  for the bus or the dishes. "Wait, what?" stops, shows the line and says it slowly.
- **Phrasebook** (`/phrasebook`): sentences for the café, the taxi or the doctor, with what you may hear back; free, no lessons
  needed. Spanish; the Japanese one is hidden until a native speaker has read it.
- **Placement test** (`/es/onboarding`, `/ja/onboarding`; ~4 min, no AI needed): up to 12 questions made from
  the course itself, harder after a right answer and easier after a wrong one (Japanese checks kana first).
  The course then starts at the first unit you'd struggle with; earlier ones are marked "known".
- **Task-based roleplays**: café, introductions, directions, hotel, doctor, job
  interview — each with a 3-goal mission that ticks off live as you accomplish it
  (judged on communication, not grammar). Roleplay is kept out of your learner
  profile and free-chat history; vocab from scenes still lands in your deck.
- **Reading studio** (`/read`): graded stories written at your level (seeded
  with words you're learning and your interests) or *any* text you paste,
  adapted to your level. Tap any word for an in-context gloss and add it to your
  deck; listen per paragraph; answer a short comprehension check; then
  **"Discuss it with Kai"** — a voice conversation about what you just read.
  Every text is **reviewed before you see it**: a sense check (nonsense is rewritten,
  or refused), grammar proofreading with an A-or-B verification step, exact rules
  for common Japanese errors, and an English quiz at A1–A2.
- **Pronunciation coach** (`/speak`): listen to Kai (normal or slow), say the
  sentence, and see which words came through and which sounds to work on - with a
  short physical tip and practice sentences. Aims for **being understood**, not a
  native accent. Spanish is checked sound by sound (open-source phoneme recognizer)
  and word by word; Japanese beat by beat (long vowels, っ, ん). Practise Kai's own
  sentences from your conversations, your deck examples, or sound drills; recurring
  weak sounds show up on Progress.
- **Daily topic**: a fresh conversation starter each day on the Talk page (`/es/talk`, `/ja/talk`).
- **Weak-spot focus**: recurring error patterns (≥2×) are fed back into Kai's
  prompt so it creates natural chances to practise them.
- **Progress & journal** (`/progress`): days practised (no streaks, no guilt),
  a 5-week activity calendar, words learned vs. due, recall rate (only after
  enough reviews to mean something), level timeline, missions, a session
  journal, and **delete all my data** in one click.
- **Accounts without the friction**: start learning instantly as a guest; add a
  username and password to keep your progress and use other devices. No email
  needed: a one-time recovery code replaces email resets. No tracking, no
  analytics, voice recordings never stored ([privacy page](frontend/app/privacy/page.tsx)).

## Quickstart

**Try it instantly (mock mode — no models needed):**

```bash
# Backend (terminal 1)
cd backend
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/uvicorn app.main:app --reload      # http://localhost:8000
.venv/bin/pytest                             # 428-test suite

# Frontend (terminal 2)
cd frontend
npm install && npm run dev                   # http://localhost:3000
```

In development the frontend (`:3000`) talks to the backend at
`http://localhost:8000`; set `NEXT_PUBLIC_BACKEND_URL` to change it. Every visitor
gets a guest account automatically (`LM_AUTH_MODE=single` turns accounts off for a
personal install). In production the backend serves the built frontend itself
(`npm run build` → `frontend/out`, `LM_FRONTEND_DIR`), so everything is one origin.

**Put it online (one server, HTTPS, no per-token costs):**

```bash
cp deploy/env.example .env        # set LM_DOMAIN
docker compose up -d --build      # Caddy (HTTPS) -> app -> llm (llama.cpp)
```

See **[`docs/DEPLOY.md`](docs/DEPLOY.md)**: hardware sizing, backups, updates, GPU.

**Real models, fully local & free (Spanish + Japanese):**

Tested end to end on a 4-core CPU with no GPU (Qwen3-8B Q4_K_M, Whisper small,
Kokoro): Kai's first spoken word arrives **5–8 s** after you stop talking. A GPU
brings that to about 1–2 s. Measurements and what we learned are in
**[`docs/REAL_MODELS.md`](docs/REAL_MODELS.md)**.

```bash
# 1. LLM server with TWO slots: one for the conversation, one for background
#    grammar analysis (see docs/REAL_MODELS.md for why this matters).
#    Either llama.cpp (tested):
llama-server -hf Qwen/Qwen3-8B-GGUF:Q4_K_M --alias qwen3:8b -np 2 -c 12288 --port 8080
export LM_LLM_BASE_URL=http://localhost:8080/v1
#    ...or Ollama:
#    OLLAMA_NUM_PARALLEL=2 OLLAMA_CONTEXT_LENGTH=8192 ollama serve & ollama pull qwen3:8b

# 2. STT + TTS (+ Japanese phonemizer): install the local extra
cd backend && .venv/bin/pip install -e ".[local]"

# 3. Phoneme recognizer for the Spanish pronunciation coach (int8 ONNX, ~355 MB;
#    optional - without it Spanish feedback is word-level only)
mkdir -p models/phoneme
for f in onnx/model_quantized.onnx vocab.json; do
  curl -L -o models/phoneme/$(basename $f | sed 's/model_quantized/model/') \
    https://huggingface.co/KraZho/wav2vec2-xlsr-53-espeak-cv-ft-ONNX-int8/resolve/main/$f
done

# 4. Kokoro TTS assets (one-time, ~340 MB) into backend/models/
mkdir -p models
curl -L -o models/kokoro-v1.0.onnx  https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -L -o models/voices-v1.0.bin   https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin

# 5. Check the stack (speech, pronunciation, tutor quality, latency) - then run it
.venv/bin/python scripts/check_local_models.py --only speech,pron,llm
LM_PROVIDERS=local .venv/bin/uvicorn app.main:app
```

Qwen3's slow "thinking" phase is switched off automatically (`LM_LLM_THINKING`).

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

## Adding course content

Units live in `backend/app/course/content/<lang>/NN-name.toml`: words (with an
example each), grammar notes with fill-the-gap practice, phrases (with tiles for
Japanese) and a short dialogue. Exercises are generated from them by code. Kana
sets and their memory aids are in `content/ja/kana.toml`. `tests/test_course.py`
checks every edit: Japanese units may only use kana taught before them
(`after_kana`), pass the Japanese grammar rules, and have readable romaji; Spanish
keeps its accents and opening ¿ ¡; every exercise must be answerable. Kanji
must be introduced (`[[kanji]]`) before any text uses them, and the readings you
write for kanji words must match the furigana the learner sees.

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
