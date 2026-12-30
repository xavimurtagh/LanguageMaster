# Adding a language

The lesson engine, the review schedule, accounts, plans and screens are shared. A new course is mostly
**content, a voice and a look**. The code still names `es` and `ja` in about 40 places; those that matter
are listed below.

## Which language next
The voice decides, because every line is heard and copied.

| Language | Voices in the model we already use | Extra work |
|---|---|---|
| Italian, Brazilian Portuguese | woman and man | lightest: close to Spanish |
| French | one woman only | find a man's voice; silent letters and liaison in the coach |
| English (for Spanish speakers) | many | the app's own texts must be translated first |
| Hindi | women and men | new script to teach, like kana |
| Mandarin | women and men | tones in the coach, characters, pinyin |
| Korean, German, others | none | a different voice model first (licence must allow paid use) |

**Recommendation:** bring Spanish to B1 first, then Brazilian Portuguese or Italian. A second half-course
earns less than one that takes people somewhere, and the first extra language is where the gaps in this
guide will show.

## The steps
1. **Voice test, before anything else.** Read 30 lines with each voice, transcribe them with Whisper, and
   check the sounds learners must copy with the phoneme model. Then ask a native speaker whether they would
   copy it. This is what we got wrong with Spain: the voice said "grasias".
2. **Register it.** `backend/app/languages.py` (names, voices, accent, variants) and
   `frontend/lib/course.ts` (`COURSES`: name, what the way through the course is called). The pages at `/xx/` build themselves from that.
3. **Its rules.**
   - Typed answers: `course/answers.py`. Anything that isn't Japanese goes through `check_es` today, so add
     a checker for the language's own accents and contractions.
   - Pronunciation: `pronunciation/` needs spelling-to-sound rules and the usual mistakes of English speakers.
     Until then the coach can compare words only, as it does when the sound model is missing.
   - Script: a new writing system needs its own first lessons (see `content/ja/kana.toml`) and reading help.
   - Small lists: accent keys in `LessonPlayer.tsx`, the sample line in `VoiceSetting.tsx`, `_ARTICLES` in
     `store.py`, and `_MEN` in `exercises.py`. A new script also needs its own stages in `course/placement.py`.
4. **Content.** `content/xx/NN-name.toml`, written in that language, not translated from Spanish: people
   greet, order and joke differently. A first release is 5 free units, 5 paid ones and 3 stories.
5. **Tests.** Add the code to the language lists in `test_course.py` and `test_stories.py`. They catch words used
   before they're taught, gap-fills with two right answers, and lines without sound.
6. **Its look** (`docs/design/worlds.html`). Ask: *how does a street there name and number itself?* Spain has
   tile numbers, Japan has station signs. That gives the map, the stamp and the pattern. Buttons and their places
   never change, so a learner of two languages doesn't relearn the app. In code: one component for the map and its
   "up next" picture (`Street.tsx`, `RailLine.tsx`), chosen in `app/[lang]/page.tsx`; the keepsake in `Keepsake.tsx`;
   a drawing per unit in `Motif.tsx`; the pattern and the day and night colours at the end of `globals.css`.
   What a unit opens (`UnitDetail.tsx`) is shared.
7. **A native speaker** reads every line and hears every voice before anyone pays.

## What it costs
Rough planning figures, not quotes: engine work is small next to content. Each unit needs writing, a
second read, a native speaker's check and pictures. Get one quote for a native reviewer on unit 1 and
multiply. Server cost barely moves: lesson audio is made once and kept (~25 KB a line).

## Tidy up when the third language starts, not before
Move the per-language lists of step 3 into one folder per language. With two languages the lists are easy to
find; with four they won't be.
