# LanguageMaster: handoff for a new session

Read this first in a new chat, then the two or three docs it names for your task. Repo: `xavimurtagh/LanguageMaster`.
**One trunk: branch `project/wonderful-turing-k6hea3`** (since 1 Jan 2027). It holds all finished work: both languages, both plans, all drafts, Listen, the phrasebook page,
the practice page for rr and the grammar page. Merge it into your branch before you begin and before you finish. How finished work gets into it is in the instructions of the owner's
project; without any, push your branch, tell the owner, and open no pull request. Short rules for every chat are in `CLAUDE.md`.

## Now
1. **The test has begun** (1 Jan 2027: the owner on an iPhone, and some testers; no score sheets yet). The owner found the five-person test (`METHOD_TEST.md`) hard to get done, so there is a short one: three people on
   their own phones, by link (`PHONE_TEST.md`). The owner tries it alone first. Ask for the score sheet and decide with the table in that guide. Don't
   convert units 6–18 before that.
2. **A separate chat checks the language** of both courses (`CONTENT_REVIEW.md`; results in `docs/review/`).
3. **Decided:** Mono helps everyone. People who know a bit but are stuck are a target too, **not instead of beginners**
   (`FLUENCY.md`). After the test, take turns: a step for beginners (`METHOD.md`), a step for people who are stuck. The first
   of those is a two-week trial of Kai by voice message.

4. **The rest of the course is planned and partly written.** Spanish, the cards and the order of building: `COURSE_PLAN.md`. Japanese:
   `COURSE_PLAN_JA.md`. Drafts wait in `backend/drafts`, where no learner sees them: Spanish units 23–32, 19 Spanish and 11 Japanese stories, 37 word packs,
   1,460 sentences for the cards, the Japanese phrasebook, 15 sound cards, the outline to B2. Before writing anything new, run `backend/scripts/plan.py`
   (Spanish) or `backend/scripts/plan_ja.py` (Japanese). Don't publish a draft before a native speaker has read it.
   **Decided on 31 Dec 2026:** the Spanish stays general (Latin America and Spain); no waiting for a reader from every country. Whether drafts may open
   without any native reader wasn't said: ask.
   **All the Japanese was read again for how people really talk** (2 Jan 2027, by Claude; still no native speaker): `review/japanese.md`, part 6. Mistakes and stiff
   lines are changed (the owner said yes the same day). Seven new stories (ja-s35 to ja-s41) wait in `drafts/ja/stories` for the owner's yes: `LM_DRAFTS=true` shows them,
   `scripts/plan.py publish ja-s35` puts one in the course.
5. **The cards are part of the course** (`PHRASES.md`): 220 Spanish and 190 Japanese phrases with a drawn hint, then the sentences of finished units, a few
   a day. The phrases are live before a native has read them, because the
   owner asked for them in the app, so they come first for the native reader. **The pack for that reader is ready** (1 Jan 2027, `PHRASES.md`): one PDF for a
   phone, made by `scripts/reader_pack.py`. **On 1 Jan 2027 the owner passed on that a native speaker went through the packs and had no complaints.** Not known yet: whether that was both
   packs (Latin America and Spain), and to the end. Ask before writing more than that anywhere. The three phrasebook PDFs are in `docs/phrasebook/`.
   **The Spanish phrasebook is open** (2 Jan 2027, `PHRASES.md`): free, from the first day, with a card on the home page. The Japanese one stays hidden. **Open:** 285 of its 338 Latin American
   lines have no Colombian recording, so the voice changes from line to line until they are said too (`scripts/unrecorded.py`).
6. **The Latin American course speaks with two voices from Colombia** (1 Jan 2027; the owner said yes to the samples, and hears them in the app next). Every line was said ahead of time and
   checked by computer; they are in one file, `voices-colombia.zip`, which isn't in the repository: it goes into `backend/models` as it is, and the start of `learner_test.py` says whether it is there.
   Without it, or for a line it lacks, the older voices speak (Kokoro, often unclear on single words). Kai and the voice of Spain are as they were. **Whoever changes or adds a Spanish line:** run
   `backend/scripts/unrecorded.py` and have the new lines said too, or the voice changes in the middle of a conversation. How, and what is open: `SOUNDS.md`, *The voices from Colombia*.
   **Speech gets quicker along the course** (`PACE` in `course/api.py`): 0.8 in units 1–2, 0.9 from unit 3, natural from unit 5, 1.1 from unit 10, by the furthest unit with a finished
   lesson or known already. The slow button stays. The three steps are our guess, not measured with learners. Spanish only.
   **A trial, hidden (2 Jan 2027):** unit 5's bill scene again as people really say it, with *pues*, *o sea* and *es que* (`METHOD.md`, step 2; `learner_test.py --natural`). The plain scene has a new
   ending too, for everyone: Eva says Ana's brother is here before Mateo speaks. No native has read either. Newest `voices-colombia.zip`: 2 Jan 2027.
7. **On phones:** `learner_test.py --phone` opens the app through a Cloudflare quick tunnel (`LEARNER_TEST.md`, *On a phone*). `/test/` answers only on the
   laptop; testers get `/go/<code>` links. All course sound goes through one player (`lib/player.ts`), because an iPhone silences a new one that no tap has
   started. **Rehearsed on 1 Jan 2027** with the real voices at phone size, from a tester's link to the end of unit 5: the speak button was below the edge of the
   screen in the café conversation, and the end of a lesson sent testers to the cards (`tester_page.cards_today` now keeps them in their unit). **Open:** the coach marked
   about 1 word in 6 yellow in unit 5's lines when the app's own voices said them (33 of 204), nearly always a sound the recogniser dropped. Ask the owner whether
   their own well-said words turn yellow before changing it.
   **Tried on 1 Jan 2027** by the owner: Windows, the real tunnel and an iPhone work, and it looks and sounds good there. Fixed the same day, from their notes and the testers':
   - *"That was too short to hear"* (iPhone, unit 5): a tap slower than 0.35 s counted as holding, and a finger's knock as speech, so the recording ended before the
     words (`useRecorder.ts`, `HoldToTalk.tsx`; `e2e/mic.js`). The owner tried it on the iPhone the same day: it works.
     Later that day a second fault: with a microphone that sends nothing at all between words, the word itself was taken for the noise of the room, so the recording didn't stop by itself. Fixed.
   - *"un té" heard as "unte":* the recogniser now gets the words that may come (`exercises.may_be_said`; in the coach, the Spanish line itself), and a space in the
     wrong place no longer counts (`exercises.fits`, `coach._understood`, `answers.check_es`). Said alone by computer voices, "un té" came out wrong nearly every time; with the hint, 3 of 4 voices were understood. The hint
     didn't make it hear words that weren't said. Not in Japanese: there it would hide a missing long vowel or small っ.
   - *Verb forms:* a card says which form it is, the formal one, and the unit that covers it (`form` in the TOML). No native has read these 64 notes. Add `form` when a drafted unit opens:
     `tests/test_choices.py` asks for it.
   - *Wrong answers* are of the same kind as the right one, met ones first (`course/choices.py`). Two that could both be right never stand together.
   - *The street* wasn't understood: it now says that each house is a unit and the aim is to go through them all from unit 1, and every house and station carries "Unit 1", "Unit 2".
   - *Skipping:* a lesson or a whole house or station, and back (`PUT /api/learn/skip`, table `skipped`). "Next" goes on after the last lesson done, not from the start.
   - *Unit 6 was too big a jump* (1 Jan 2027, testers who did units 5 and 6; they were frustrated). It began at 10, 12, 15, 20, 50 and 100, and 1 to 9 were never taught. Now
     1 to 9, the hours, 11 to 15 and the tens come first, as sets of pictures with sound (`[[sets]]`), and each number or time has a picture (`pic`: dots to count, a clock) on its card, as an
     answer to pick, **after every answer** and on its review card (`components/Figure.tsx`, `e2e/numbers.js`, `tests/test_pictures.py`). **Tried on 2 Jan 2027:** unit 6 was much easier for the tester, and unit 5 works on the phone (the owner). No native has read the new lines.
   - *Guessing a word before it is taught* was a waste of time for people who know nothing. Only who was placed past units 1 to 4 still does it (`exercises.may_guess`); everyone else, testers
     included, sees and hears a word first and is asked right after. In both languages, unit 5 included. **Next:** which way do the testers want, unit 5 (a story) or unit 6 (exercises)? The table in `PHONE_TEST.md` decides with that.
   - *The same for Japanese* (2 Jan 2027). Unit 4 opened with twelve kanji cards without sound and never said 1 to 10 aloud; unit 5 taught one hour, 四時. Now unit 4 begins with 1 to 5 and 6 to 10
     (sound, dots, kana and the kanji: `kanji` on a row, which then has no card of its own; 百 and 円 keep theirs), later tens and hundreds with the ones whose sound changes. Unit 5 has the hours,
     4, 7 and 9 on their own; unit 8 has 一つ to とお. Above 100 the picture is blocks: a square is 100, a bar 10. 八百 alone was spoken as やお; fixed in `ja_phonemes.py`. Long lines with furigana ran
     off a small screen with large text; fixed. "Listen to more" showed the wrong speed for a moment; fixed. **No native has read the new lines, and no beginner has tried them.**
   - *Cards:* after a hint, Hard is the highlighted grade and a line says why.
   - *Speech that gets quicker, and "¿También con leche?" as a question:* item 6.
8. **The pronunciation part gets a chat of its own:** the brief and the prompt are in `SOUNDS.md`. Leave the Sounds page, `backend/app/pronunciation/`,
   `drafts/es/sounds.toml` and the choice of a new Latin American voice to it. **The page for rr is built and hidden:** `LM_SOUNDS=true`, or
   `learner_test.py --sounds`, shows it. The owner tries it for three days before the other 14 sounds are built.
9. **The grammar page is built and open** (`GRAMMAR.md`): notes by what you want to say, pairs that get mixed up, small words, verb tables. Its sentences are
   the lessons' own; the verb tables and the pairs still need the native reader.

10. **Lessons work without a connection** (built on 2 Jan 2027, `OFFLINE.md`): the "Save for offline" button on the Start card, and under each house or station, keeps the unit with its sounds,
   about 1 MB. Finished lessons wait on the device and are sent later, also for someone who saved nothing. Part of Plus, as `BUSINESS_MODEL.md` says; without the
   paywall everyone has it. On the laptop that takes `learner_test.py --plus`: on 2 Jan 2027 the owner couldn't find the link, because the app there opens as
   a free learner. Not tried on a real phone yet. Cards, Listen and Stories still need a connection: the cards are the next step.

## How the owner wants us to work
- Small steps, each checked; few credits (no subagents unless asked). Plain language: the owner isn't a programmer, reads in the
  Claude app, and runs the app on a **Windows** laptop. Commands go in separate code blocks.
- A human code review is expensive, so before every commit: `cd backend && .venv/bin/pytest -q` (30 s);
  `cd frontend && npx tsc --noEmit`, then `npm run build`; the browser checks (`bash e2e/run.sh`, or only the names you touched);
  look at screenshots of changed screens on a phone and a desktop, light and dark, at 320 px and with 200% text; then read your own diff for bugs.
- Say what wasn't checked. Real voices, Windows and iPhones can't be tried from a cloud chat.
- **How the owner updates:** download the branch as a ZIP, replace the files, `npm run build` in `frontend`,
  `.venv\Scripts\pip install -e ".[speech]"` in `backend` if the packages changed, `.venv\Scripts\python scripts\learner_test.py`, Ctrl+F5.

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
- **UI overhaul** to the "Passport" design (built): `docs/UI_OVERHAUL.md`. Don't grep `docs/design/`: its pages hold sound and picture data.
- **No paid per-token AI API.** Everything is open-source and self-hosted: Qwen3 via llama.cpp, faster-whisper, Kokoro TTS.

## Where it stands (all working, tests pass)
- **Learn path** (`/`, home): 17 kana sets, then **22 Spanish and 14 Japanese units, A1 to A2**, with 65 kanji shown with furigana.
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
  - listen (`/listen`): what they have met, as one sound without text
  - guest-first accounts
  - Docker + Caddy deploy (`docs/DEPLOY.md`)

## Map of the code
- **Backend** (`backend/`, FastAPI, SQLite): run `cd backend && .venv/bin/pytest`.
  - `app/course/content/<lang>/NN-*.toml`: the course (units). `content/ja/kana.toml`: kana sets and memory aids.
  - `drafts/<lang>/`: the same kind of files, not in the app yet; `drafts/<lang>/plan/` is the outline.
  - `app/course/content.py`: the schema. `exercises.py`: lessons are generated from it, deterministic per seed.
  - `app/course/answers.py`: the answer checker and romaji spacing (`ja_romaji`).
  - `app/course/api.py`: `/api/learn/*` and `/api/audio`, which caches TTS on disk for course text only.
  - `app/course/deck.py`, `review.py`: what the course puts in Review, how each card is asked, and the Review API.
  - `app/course/talks.py` (what can be heard, and what comes next), `sound.py` (one file for a round: iPhones won't start a
    second one with the screen off), `listen.py` (the Listen API). `scripts/make_sound.py` makes all of it ahead.
  - `app/course/phrasebook.py`: the phrasebook, `/api/phrasebook`. It reads `content/<lang>/phrasebook.toml`, or the draft with `LM_DRAFTS=true`.
  - `app/course/offline.py`: a unit to keep on the device, and its sounds (`OFFLINE.md`).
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
  - `app/[lang]/phrasebook/page.tsx` with `components/Phrasebook.tsx`; `lib/phrasebook.ts` is its search.
  - `lib/offline.ts` (what is kept on the device), `lib/answers.ts` (checks typed answers there), `offline/` (the service worker, filled in by `npm run build`).
  - `components/NavLinks.tsx`: tab bar, course switcher and the Me sub-links.
  - Check with `npx tsc --noEmit && npm run build`.
- **Browser checks** (`frontend/e2e/`): one script per feature, run by `run.sh` against four servers with made-up voices (the fourth shows the drafts).
- **Lines to read or review:** `scripts/content_sheet.py` prints any unit, story or course as plain text.
- **Docs:** `README.md`, `docs/COURSE_PLAN.md` and `docs/COURSE_PLAN_JA.md` (what comes next), `docs/PROJECT_PLAN.md` (the first research), `docs/REAL_MODELS.md`, `docs/DEPLOY.md`, `docs/ADD_A_LANGUAGE.md`.

## How to add content (the cheap, high-value work)
- Copy an existing unit TOML. Each unit has:
  - 12 words (Japanese words with kanji need `reading`; `accept` lists other right answers to the English; `note` says how other regions say it; `form` says which form a verb is in, see `tests/test_choices.py`)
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
5. **A language partner that remembers you** (Kai, paid tier, off for now; never call it "AI partner" on screen): talk, roleplay missions, reading discussion, weak spots fed back into the conversation.
6. **No guilt mechanics.** Days practised, not streaks; privacy first; an honest paywall (easy cancel, trial reminder).

## What I learnt (avoid repeating mistakes)
- **Nothing on the home page may prepare Japanese text** (1 Jan 2027). Counting the grammar notes read them all first, and ten learners at once after a restart waited 6 s.
  `content.made_once` now lets one do the work while the others wait. Three browser checks failed "now and then" because of it: look for the cause, don't run them again.
  "ECONNRESET" in a browser check was the test server closing a quiet connection after 5 s just as the script used it again; `run.sh` now keeps them open (2 Jan 2027).
- **Content quality is the product.** Write, then have a *separate* proofreader pass.
  - The most common bugs: gap-fills with two right answers; missing `accept` variants; words used before they're taught.
- **The furigana engine can be wrong in context.** Known cases are fixed: 何時, 十分 after 時, 富士山, kana numbers. Always dump the readings for new Japanese text, and run
  `scripts/check_voice.py`: it compares what the voice will say with what the lessons show.
- **Generate audio with real TTS and transcribe it with Whisper** to catch content and checker bugs; that's how the digits and 富士山 issues were found.
- **Test fixtures:**
  - clients must call `/api/auth/me` first
  - fair-use limits are reset per test
  - don't delete the DB under a running server
- **The sandbox:** model files live in the session scratchpad (gone in a new session); Docker builds needed a proxy-aware Dockerfile; ghcr.io is blocked.

## How well the course teaches today (audit, Dec 2026)
Measured from the generated lessons, not from the plan:
- **Spanish units 1 and 5 are rebuilt** (*Scenes* and *Episodes* below); the other 30 units are as described here.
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
drawing. The first learner test ran in Dec 2026 (its notes led to `METHOD.md`). A native speaker hasn't read it.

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

**Voices and speaking** (changed after the first learner test): `VOICES` in `exercises.py` gives everyone in the
course a voice, and `_give_voices` marks each text with `voice` (its speaker) or `by` (unless the learner picked one). Add
new names to `VOICES`. Audio made while the Spain voice is missing isn't kept. The microphone button works by
tapping (it stops when the learner does) or holding; every question has "I don't know", every speaking step "Skip this one".

## After the test
Build order, and what each test result changes: `COURSE_PLAN.md`.
1. **If unit 5 wins:** units 2–4 as scenes, 6–10 like unit 5 (`METHOD.md`, step 5). 11–18 come later.
   **Taking turns with** the Kai trial, then the "where are you stuck?" check (`FLUENCY.md`, Order).
2. **Pronunciation help**, then **moving screen texts into files** so the app can be translated (`METHOD.md`).
3. **Before charging:** a native speaker for both languages, recorded voices, prices, the name's trademark check, Paddle switched
   on (`BUSINESS_MODEL.md`, `ROADMAP.md`), an illustrator for the drawings.
4. **Then** the web launch, the app stores, B1 Spanish. Later: ads.
