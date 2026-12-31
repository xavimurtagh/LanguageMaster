# Roadmap: from beginner to fluent

Written Dec 2026 from the owner's feedback after the first run on a Windows laptop. Order matters: each
step makes the next one worth more. Prices and plans are in `BUSINESS_MODEL.md`.
**After the first learner test, how lessons change as people improve is in `METHOD.md`; it comes first.**
**Decided on 30 Dec 2026:** Mono is for beginners and for people who know a bit but are stuck, with equal weight. See `FLUENCY.md`.

**31 Dec 2026:** what every coming unit, word pack and story should hold is in `COURSE_PLAN.md` (Spanish) and `COURSE_PLAN_JA.md`.

## Where we are, honestly
- **Course size:** 22 Spanish units teach 264 words; 14 Japanese units teach 168 words plus kana and 65 kanji.
  That is a good start on A1–A2, not a road to fluency.
- **Only Spanish unit 1** has the story-first format. The learner test decides whether the rest follow.
- **Picture stories:** 11 Spanish, 10 Japanese. Enough to try the idea, not enough to live on. The newest 16 (two per
  goal and language) haven't been read by a native speaker.
- **Kai is locked** ("comes later"): too slow without a strong graphics card. Stories with questions take that
  place. Unlock with `LM_KAI=true`; ask learners first whether they miss free conversation.
- **Looks:** distinctive type and colour, but no pictures outside unit 1.

## 1. A voice worth copying
1. **Done:** Spain has its own two voices, from Spain; every course has a woman and a man to choose from (Me).
   Each person keeps their own in scenes, stories and every question about them. They are two actors per accent:
   the others are the same two, deeper or higher (`PITCH` in `languages.py`), until more people are recorded. The Spain woman sometimes turns *z* into *s*, so the man
   is the default.
2. **Before charging:** a native speaker from Spain records the course. It is 703 lines, about 2,700
   words. Get a written licence for app use, and a second voice (one woman, one man) for dialogues.
   Computer voices stay for Kai and for text made on the spot. The same for Japanese (758 lines). The goal stories
   add 165 Spanish and 149 Japanese lines to that.
3. **Shadowing mode** in Speak: hear a line, say it *with* the voice, then hear both one after the other.

## 2. Start where you belong
**Done:** a placement test without AI: up to 12 questions (Japanese adds up to 8 on kana), harder after a right
answer and easier after a wrong one, drawn from the units themselves: understand a line you hear, fill a gap,
build a sentence, recall a word. The course starts at the first unit you'd struggle with; earlier ones say "Known".
The learner can start one unit earlier, start over or retake it.
- **Checked only with simulated learners** (`tests/test_placement.py`): most land within two units. How often each
  kind of question is guessed or slipped on is an estimate; tune it once real learners have taken it.
- **It doesn't test speaking.** It can only place people within the course we have, so advanced learners need step 5.
- A free learner placed past unit 5 gets the unit they start at free (`billing.access`).

## 3. Your reason for learning
**Done, first version:** the home page asks once, under the next lesson: a trip, family or a partner, work, shows and
music, or just curious (`course/goals.py`). It then shows a **side trip** (a picture story for that goal: the first
inside the free units, the second after units 7–10, in Plus) and the units that will help most. Changeable in Me; Kai uses it too when switched on.
- **The order of units stays the same for everyone.** Checked: from unit 7 on, each Spanish unit reuses words from almost
  every unit before it (9 to 27 of them), and grammar builds the same way. Reordering would break lessons.
- **Next:** a third side trip per goal, in the A2 units (after 13–15), so the goal keeps paying off.
- **Exams** (DELE, JLPT) aren't offered as a goal until the course has exam practice and reaches those levels.

## 4. Moment cards: the Anki idea, without the copyright problem
A card is a moment, not a word: a picture, a voice and a line on the front; meaning and note on the back.
- **File size isn't the obstacle.** 3 s of sound (~25 KB) plus a picture (~40 KB) is ~65 KB. 5,000 cards are
  ~325 MB on the server, and a phone fetches only the day's 20 cards (~1.3 MB).
- **Rights are.** Clips from films and shows need permission in a paid app; "fair use" is weakest for
  commercial products. Ask a lawyer before using any.
- **So, in this order:** (a) **done:** a picture and a line from our own stories, kept with one tap and
  reviewed with its picture; (b) **done: import your own Anki deck**, pictures, sound
  and progress included, private to that learner, a few cards a day (`backend/app/anki.py`, `decks.py`);
  (c) short clips we film or license; (d) deals with small creators.
- **Public-domain films:** possible, but as an extra for B1 and up. Old films have old speech and poor sound, the
  status differs by country, and a restored or subtitled copy can have new rights. "It's on the Internet
  Archive" is no proof. Each clip needs its film, year, country and copy checked and written down.

## 5. The course, level by level
The plan word by word and episode by episode, with measured numbers, is in [COURSE_PLAN.md](COURSE_PLAN.md).

Word counts are planning targets: published figures per level disagree.

| Stage | Adds | Words, total | You can |
|---|---|---|---|
| A1–A2 (finish) | scenes in every unit, ~12 more units | ~1,000 | get by on a trip, small talk |
| B1 | stories in episodes, past and future, opinions, listening at natural speed | ~2,500 | hold a conversation, follow the gist |
| B2 | real articles and audio with help, idioms, debate, regional accents | ~5,000 | watch shows with some effort, work in it |
| After B2 | the learner's own books, shows and people; Kai; shadowing | open | what most people call fluent |

- No app alone makes someone fluent. US diplomats need about 600–750 class hours for Spanish and 2,200 for
  Japanese. Say so in the app; it builds trust.
- **Depth before breadth:** take Spanish to B1 first, then Japanese. Two half-courses lose to one good one.
- Each unit: written, checked by a second pass, checked by a native speaker, recorded, tested with learners.

## 6. Make it a pleasure to look at
Done: a street for Spanish and a railway line for Japanese, a drawing per unit, a house number or station stamp to
keep, and dark mode as night with lit windows. Left:
1. **An illustrator** to redraw the 32 unit drawings in one hand (`Motif.tsx`): the surest way not to look AI-made.
2. **The cast everywhere:** Ana, Carlos and Lucía wait at the door now; next, in reviews and at the end of lessons.
Test it like the lessons: show five people the home screen for five seconds and ask what they remember.

## 7. Easier than Anki, deeper than Duolingo
| | What people like | Where they get stuck | What we do |
|---|---|---|---|
| Anki | remembers at the right moment; your own cards | you build and tune everything yourself | the same kind of schedule, no settings; one tap keeps a line with picture and voice |
| Duolingo | starts in seconds; feels like a game | many taps, little speaking or explaining | every step is heard; short, real grammar notes; you speak from lesson 1 (Spanish unit 1 and stories so far; the rest still starts too late) |
| Both | | words and sentences without a situation | people, places and a story you can follow |

Rules to keep: one obvious button on the home screen; five minutes is a full lesson; no lost streaks or
hearts; anything you hear can be kept; a wrong answer always ends with the right one, said aloud.
**Prove it, don't claim it:** in the learner test, ask people a day and a week later what they can still say.

## 8. More languages
See `ADD_A_LANGUAGE.md`. Not before Spanish reaches B1.

## Order
First learner test (**done**) → stop drilling known words → unit 5 pilot and "then and now" → second learner test →
the other units → computer checks of every line → rest of A2 → paid launch on the web → the app stores → B1 Spanish.
