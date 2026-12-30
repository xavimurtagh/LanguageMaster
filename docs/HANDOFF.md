# LanguageMaster: handoff for a new session

Paste this file (or point the new chat at it) to continue. Repo: `xavimurtagh/LanguageMaster`.
Working branch: `project/bold-galileo-egd90k` (continues `claude/blissful-ride-ktzwk9`) (all work is pushed; no PR is open; don't open one unless asked).

## Mission and constraints (decided by the owner, don't re-litigate)
- **Name: Mono** (provisional; a trademark and domain check is still to do). The name lives in one
  constant, `frontend/lib/brand.ts`. Mono is ものmono, "thing", in Japanese, and in Spain mono means
  "monkey" and "cute" (¡qué mono!).
- A web app for learning **Spanish and Japanese, as two separate courses** at their own addresses
  (`/es/…`, `/ja/…`), each with its own colour, progress and deck. Account, Login and Privacy are shared.
  Language-agnostic core.
- **Paid, with a free tier** (Dec 2026 decision, replaces "free + donations"): Free teaches the basics
  (kana, units 1–5, a survival phrasebook); **Plus** unlocks everything; **Pro** adds Kai later.
  Plans are **per language**, with a bundle for both. Placed past unit 5, the unit you start at is free too.
  Later, more content becomes free with ads. Maths and prices: `docs/BUSINESS_MODEL.md`.
- **Spanish in two variants**: Latin American (`es-419`, today's default) and Spain (`es-ES`).
  Plan: `docs/SPANISH_VARIANTS.md`.
- **UI overhaul** to the "Passport" design: `docs/UI_OVERHAUL.md`, drafts in `docs/design/drafts.html`.
- **No paid per-token AI API.** Everything is open-source and self-hosted: Qwen3 via llama.cpp, faster-whisper, Kokoro TTS.
- **Quality gate, every step** (a human review is expensive): backend `pytest`, frontend `npx tsc --noEmit && npm run build`,
  screenshots of touched screens, and a code-review pass before each commit.
- Be **frugal with credits**: no fan-out of many agents; do small, verified steps.

## Where it stands (all working, 954 backend tests passing)
- **Learn path** (`/`, home): 17 kana sets, then **18 Spanish and 14 Japanese units, A1 to A2**, with 54 kanji shown with furigana.
  - Each unit has 5 lessons: words ×2, grammar, phrases, conversation.
  - Exercise types: choose (meaning, word, listening, gap-fill), tiles, type, speak.
  - Typed answers are checked kindly ("almost" for accents, long vowels, particles and typos; kana, kanji or romaji accepted; Spanish digits accepted).
  - Mistakes come back at the end of a lesson; finished lessons add their words to the FSRS deck; a Today box suggests what to do next.
- **Picture stories** (Stories tab): `content/<lang>/stories/*.toml`, one picture and one line at a time, then questions and
  a turn to speak. One with `goal` set is a side trip for learners with that goal (`course/goals.py`, `components/Goals.tsx`).
  A kept line becomes a review card with its picture. Drawings: `components/Scene.tsx`.
- **Everything with a sound plays it** (`autoPlay` in `lib/learn.ts`); the sound button in a lesson stops that.
  Each course has a woman's and a man's voice (`VoiceSetting.tsx`, `tts_voices` in `languages.py`).
- **Kai is locked** unless `LM_KAI=true`: the Talk page says it comes later, and Kai's own stories are hidden.
- **Also built:**
  - Talk with Kai (`/es/talk`, `/ja/talk`; voice, needs the LLM)
  - placement test (`/onboarding`; no AI), roleplays (with Kai)
  - reading studio with proofreading
  - pronunciation coach (`/speak`)
  - review, progress
  - guest-first accounts
  - Docker + Caddy deploy (`docs/DEPLOY.md`)

## Map of the code
- **Backend** (`backend/`, FastAPI, SQLite): run `cd backend && .venv/bin/pytest`.
  - `app/course/content/<lang>/NN-*.toml`: the course (units). `content/ja/kana.toml`: kana sets and memory aids.
  - `app/course/content.py`: the schema. `exercises.py`: lessons are generated from it, deterministic per seed.
  - `app/course/answers.py`: the answer checker and romaji spacing (`ja_romaji`).
  - `app/course/api.py`: `/api/learn/*` and `/api/audio`, which caches TTS on disk for course text only.
  - `app/course/placement.py`: the placement test. It keeps nothing between questions: the answers so far lead to the
    next one. `PUT /api/learn/known` saves the result (table `known_items`); known is not finished, so no stamp.
  - `app/tutor/ruby.py`: the furigana engine (Sudachi). Fix misreadings with `READING_OVERRIDES` or the number rules there.
  - `tests/test_course.py`: content guardrails:
    - kana and kanji only after they've been taught
    - authored readings match the engine
    - no duplicate words or meanings
    - Spanish keeps its accents and ¿¡
    - every exercise is answerable
- **Frontend** (`frontend/`, Next.js static export):
  - `app/[lang]/…`: every course page, built once per language (`generateStaticParams` in `app/[lang]/layout.tsx`).
    Pages get their course from `useCourse()` (`lib/useCourse.ts`) and build links with `coursePath()` (`lib/course.ts`).
  - `app/page.tsx`: the "which language?" chooser; it sends returning learners to their last course.
  - `app/[lang]/page.tsx`: course map, drawn as a street for Spanish (`Street.tsx`) and a railway line for Japanese
    (`RailLine.tsx`); `Keepsake.tsx` is the house number or station stamp, `Motif.tsx` the drawing per unit.
    `UpNext.tsx` is the card with the one thing to do now, here and after the placement test.
  - `app/[lang]/learn/page.tsx` with `components/LessonPlayer.tsx`: the lesson player.
  - `components/NavLinks.tsx`: tab bar, course switcher and the Me sub-links.
  - Check with `npx tsc --noEmit && npm run build`.
- **Docs:** `README.md`, `docs/PROJECT_PLAN.md` (research and roadmap), `docs/REAL_MODELS.md`, `docs/DEPLOY.md`, `docs/ADD_A_LANGUAGE.md`.

## How to add content (the cheap, high-value work)
- Copy an existing unit TOML. Each unit has:
  - 12 words (Japanese words with kanji need `reading`)
  - 2 grammar points, each with 2–3 gap-fills that have **exactly one** correct option
  - 5 phrases (with `accept` alternatives; Japanese also needs `tokens`)
  - a 4-line dialogue (lines 2 and 4 are the learner's lines)
- Japanese: spaces between phrases; only kanji from earlier `[[kanji]]` tables.
- Run `pytest tests/test_course.py`. To check readings, run `scratchpad`-style dumps: `annotate(text,'ja')` shows the furigana.

## Where we beat other apps (protect these)
1. **Real grammar explanations plus production.** Learners type and speak, not only tap tiles; checking is forgiving with a reason ("almost: watch the accent").
2. **Japanese done properly:**
   - kana-gated content (nothing unreadable)
   - kanji introduced deliberately, always with furigana
   - IME, kana or romaji input
   - textbook-spaced romaji
3. **Pronunciation coach aimed at being understood.** Spanish is checked sound by sound (open phoneme model); Japanese beat by beat (long vowels, っ, ん).
4. **Your own deck:** words from lessons, reading and conversation all go into one FSRS deck.
5. **AI partner that remembers you** (paid tier): talk, roleplay missions, reading discussion, weak spots fed back into the conversation.
6. **No guilt mechanics.** Days practised, not streaks; privacy first; an honest paywall (easy cancel, trial reminder).

## What I learnt (avoid repeating mistakes)
- **Content quality is the product.** Write, then have a *separate* proofreader pass.
  - The most common bugs: gap-fills with two right answers; missing `accept` variants; words used before they're taught.
- **The furigana engine can be wrong in context.** Known cases are fixed: 何時, 十分 after 時, 富士山, kana numbers. Always dump the readings for new Japanese text.
- **Generate audio with real TTS and transcribe it with Whisper** to catch content and checker bugs; that's how the digits and 富士山 issues were found.
- **Test fixtures:**
  - clients must call `/api/auth/me` first
  - fair-use limits are reset per test
  - don't delete the DB under a running server
- **The sandbox:** model files live in the session scratchpad (gone in a new session); Docker builds needed a proxy-aware Dockerfile; ghcr.io is blocked.

## How well the course teaches today (audit, Dec 2026)
Measured from the generated lessons, not from the plan:
- **Spanish unit 1 is rebuilt as a trial** (see *Scenes* below); the other 31 units are as described here.
- **Speaking starts late:** the first "say it" step is step 64 of Spanish and 66 of Japanese (lesson 4). About 4% of steps are speaking (54 of 1,387; 42 of 1,207).
- **Very little input:** each unit's only connected text is a 3–4 line dialogue, in the last lesson. There is no story, listening library or set of graded readers; the Read page generates texts and needs the LLM.
- **Words come first, alone, with English:** lessons 1–2 are word cards and translation choices before any scene.
- **Talk and Speak default to A2**, also for someone who has just finished lesson 1.

### Scenes: the story-first lesson format
A unit's TOML may carry five `[[scenes]]`, one per lesson id (`words1` … `dialogue`; ids are kept so
progress and stamps survive). Example: `content/es/01-hola.toml`; model: `Scene` in `content.py`;
lessons: `_scene_lesson` in `exercises.py`; screen: `components/Scene.tsx` (drawings, recurring cast).
Each lesson: hear the scene, two questions on what happened, each new word seen, said and heard,
mixed practice, then a conversation the learner answers aloud from memory. Tests require that a scene
only uses words already met, just introduced or glossed, and that speaking starts within six steps.
In a `reply`, a final `…` stands for the learner's own name; the coach doesn't judge it.
To convert a unit: write its scenes, drop its `phrases` and `dialogue`. A new cast member or place needs a
drawing. Not proven yet: no learner has tried it, and a native speaker hasn't read it. The plan for both is
`docs/LEARNER_TEST.md`; its result decides whether more units are converted.

### Episodes: the format with less help
Example: `content/es/05-cafe.toml`. A unit with `[retell]` and `[mission]` has scenes for `words1`, `words2` and `grammar`
only (parts of one episode); `checks` carry `en` and are asked in Spanish. Lessons: `_episode_lesson`, `_retell_lesson`,
`_mission_lesson`; screens: `Scene.tsx` (`listen`, `read`) and `Mission.tsx`. A mission is a graph of turns; `fits()` decides
the next one from what was said (`need`, `never`; "=té" keeps the accent). Tests check that every way ends, that the reply
we show works, and that only known or glossed words are used. Spanish only so far: the tappable text has no furigana.
Before naming a new relative, search the stories: Diego is Ana's boss, Luis is Sofía's father, Mateo is Ana's brother.

**Then and now** (`/es/learn/?then=es-01`): `exercises.REPLAYS` says which unit is heard again and which one opens it;
the replayed unit needs scenes. `Replay.tsx` plays it, `ThenNow.tsx` ends it. `lessons.helped` keeps how many lines of a
scene were explained (the "meaning" link or a tapped word), sent by `LessonPlayer` only if the scene was heard or read; the first
time counts (`store.first_helped`). Null means not counted: never show a number for it.

**Testing with people:** `docs/METHOD_TEST.md` (unit 5 against unit 6). `scripts/learner_test.py` adds a page at `/test/`
(`scripts/tester_page.py`, never part of the real app) that gives each person a prepared account and times the lessons.
Wait for its result before converting units 6–18.

**Anki import** (`/es/anki`, `/ja/anki`): `app/anki.py` reads the file (current and older format; treat it as hostile),
`app/decks.py` guesses the fields and serves the endpoints, `app/card_media.py` keeps pictures and sounds, and
`Store.let_in` brings waiting cards into review (10 new and 20 known a day, fewer if the last ones weren't reviewed).
The test decks were exported by Anki itself. Not in yet: Anki's text export, choosing the sound field.

## Next steps, in priority order
**Read `docs/METHOD.md` and `docs/ROADMAP.md` first: they are newer than this list and set the order.**

**Voices and speaking** (changed after the first learner test): `VOICES` in `exercises.py` gives everyone in the
course a voice, and `_give_voices` marks each text with `voice` (its speaker) or `by` (unless the learner picked one). Add
new names to `VOICES`. Audio made while the Spain voice is missing isn't kept. The microphone button works by
tapping (it stops when the learner does) or holding; every question has "I don't know", every speaking step "Skip this one".

1. **Owner sign-off** on the plans: prices, free-tier boundary, the "Passport" direction (open questions at the end of `UI_OVERHAUL.md`).
2. **UI overhaul**, done (steps 1–9 of `UI_OVERHAUL.md`), and turning on Paddle (see BUSINESS_MODEL.md, Status).
3. **Spain variant content**: more `es_ES` overrides and a native review (steps 1–6 done, see `SPANISH_VARIANTS.md`).
4. **Entitlements and payments** (`BUSINESS_MODEL.md` section 7): plan on the user, 402 on locked units, Paddle webhooks, paywall.
6. **Native-speaker review** of both courses (especially the Japanese and the kana memory aids).
7. **Better Review**, verb-conjugation trainers, checkpoint quizzes, graded readers (cheap content work).
8. **Launch** on a cheap CPU server: PWA/offline for Plus. **Later:** ads (phase 2), B1 units, kanji practice, Kai as Pro.
