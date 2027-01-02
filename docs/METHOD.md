# The method: the help goes away

Written Dec 2026 after the first learner test. Testers said it felt too much like Duolingo: a lot of the same
thing, and little sense of getting anywhere. This is the plan for that, and for the owner's other notes.
Nothing here is built unless it says **done**.

## What is wrong, measured
Counted from the generated lessons:

| | Steps per unit | About one single word | Speaking steps | Lines of conversation |
|---|---|---|---|---|
| Spanish unit 1 (scenes) | 117 | 57% | 29 | 33 |
| Spanish units 2 to 18 | 75 to 78 | 63 to 65% | 3 | 4 |
| Japanese units 1 to 14 | 73 to 102 | 48 to 67% | 3 | 3 or 4 |

**Unit 18 is the same lesson as unit 2 with other words.** A learner can't feel progress because the app never
asks more of them. Unit 1 has the best story and speaking, but also the most steps.

## The idea
Repetition stays, but its form changes: from *the same word in the same drill* to *the same word in a new
situation*. Each stage takes one kind of help away.

| | 1. With help (units 1–4) | 2. Less help (5–10) | 3. On your own (11–22) |
|---|---|---|---|
| Story | short scene, line by line | 1-minute episode, heard first without text | 2-minute episode at natural speed |
| New words | taught one at a time | met in the episode; tap the ones you need | guessed first, then checked, by who came with some of the language; else shown first |
| Drills | every new word | only words you missed or tapped | none in the lesson; Review carries them |
| Questions | in English | in simple Spanish or Japanese | in the language, about why, not only what |
| Speaking | say it, then answer from memory | answer, then retell the episode in 3 sentences | a mission with a surprise in it |
| Text on screen | shown | after listening | only when asked for |

**Rules**
1. **Never drill what is known.** Right first time in two different kinds of step: no more picking questions about
   the word in this lesson. Writing it from memory stays, because that is harder than recognising it.
2. **One story, not 18 topics.** Ana, Carlos and Lucía have a story that runs through the course, and each
   episode ends on something unsettled. Wanting to know what happens is the pull, instead of a streak.
3. **Old words come back in new episodes.** A test checks that each episode reuses words from earlier units.
4. **Every unit ends in a mission:** order the meal, find the flat, calm the neighbour. Something goes wrong
   (no table, wrong bus). This works without AI: a few branches, each with accepted answers.
5. **Show it before asking it.** What a picture can show (a number, a time) is learned from the picture, in small steps, and
   the same picture comes back after every answer and on the review card, as a reminder.
6. **Tell the same story again, faster.** Retelling something with less time each round helps fluency.

## Funny, with a drama under it
**Does comedy get in the way of learning? No, if the joke is in the situation.** A learner who laughs has understood, and we didn't have to test it.
The research is thin and doesn't all agree (`COURSE_PLAN.md`, "Drama with comedy").
So we do it for the reason we know: people come back to stories they enjoy.

It does get in the way when the learner needs an explanation to laugh. The rules:
1. **The joke is in the picture or in words they have.** A cat that has its own office chair works in unit 11. A play on words doesn't.
2. **The new sentence is what the joke turns on,** so that remembering the joke is remembering the sentence. *Is this one all right? No, that's the cat's chair.*
3. **Drama carries, comedy lands.** Something is at stake over the season (a letter, a hotel, two people who don't say it). Each episode is funny
   on the way there and leaves one question open.
4. **Repeat with a turn.** Three times the same question, the third time a surprise. Good comedy and good practice are built the same way.
5. **Characters laugh at the situation and at themselves.** Never at an accent, a body, a country, or the learner's mistakes.
6. **One joke per episode, and a straight face for** illness, emergencies and money trouble.

Every story marks its punchline (`laugh`), and a test checks rule 1: nothing in it may need explaining there.
Faces help: a story picture can set `mood` for the speaker (shock, angry, tired, unsure…). Try it on ja-s11 to ja-s14 in `backend/drafts/ja/stories`.

## Progress you can feel
- **Then and now:** every few units, an old episode plays again at full speed without text. "In week 1 you
  needed 9 lines explained. Today: 1." The number is counted, never invented.
- **Hear yourself:** the unit 1 conversation recorded again at units 5 and 10, played one after the other.
  Off unless the learner turns it on, and kept on their own device, because today we promise that recordings are thrown away.
- **"You can now…"** ticked by doing the mission, not by finishing screens.
- **The app looks quieter** as help goes: fewer buttons, bigger pictures.

## Build it in this order
1. **Done: stop drilling known words** (rule 1). Two different right answers and the picking questions for a word stop; a
   few are still typed from memory. From unit 5, **who was placed past units 1 to 4** guesses a word in a sentence before it is taught: a right guess drops
   its card, a wrong one opens it and isn't a mistake. Everyone else sees the card first and is asked by ear right after it (since 1 Jan 2027: for testers
   who knew nothing, guessing was almost a waste of time). Measured on Spanish unit 8, first lesson: 14 steps for someone
   who knows the words, 23 for someone who knows none. Since 1 Jan 2027 the wrong answers are of the same kind as the right
   one ("I want" beside "I have" and "you are", not beside coffee and tea), and the card of a verb says which form it is,
   what the formal one is and which unit covers the rest. Testers found the old choices too easy and the forms unexplained.
2. **Done: Spanish unit 5 as the stage 2 trial.** Ana and Lucía at Eva's café, in three parts: heard first, asked about
   in Spanish, then read with words to tap; only the unknown ones are taught. Then the learner tells the story back and
   runs a mission: Eva is out of milk, and someone has paid the bill. It is the last free unit, so it is also what
   people see just before they decide to pay. Measured: about 50 steps for someone who knows the words and 77 for
   someone who knows none (75 for everybody before), and 15 speaking turns (3 before).
   *Known limits:* with computer voices as learners, 79 of 84 spoken answers led the mission the right way; one-word
   answers and "té" are misheard most, so the app asks for a whole sentence, and typing or skipping always works. The
   Spanish has not been read by a native speaker.
3. **Done: Then and now**, Spanish only. After unit 5, all 33 lines of unit 1 play in one go (about a minute) at full
   speed, without text. "What was that?" stops and explains a line; three questions by ear follow. The end shows both
   numbers, counted the same way: lines explained. The first time is counted from this version on, so whoever
   did unit 1 earlier sees no "then" number, and whoever was placed past unit 1 isn't offered it. Full speed was checked with
   computer ears: 32 of 33 lines understood in each accent. Japanese needs scenes in its unit 1 first.
4. **Ready: the test**, first the short one with 3 people on their phones ([PHONE_TEST.md](PHONE_TEST.md)), then, only if in doubt, with 5 people who know a little Spanish, in [METHOD_TEST.md](METHOD_TEST.md). Some do unit 5 first,
   some unit 6, which still has the old form; the next day they swap. **Keep it if** at least 4 of 5 prefer unit 5 *and* they can say at
   least as much of it the next day without help. Otherwise change it before converting more units.
   **A trial, hidden** (2 Jan 2027): *How people really say it*, at the end of unit 5's third lesson. The bill scene again, at natural speed, with the small words people
   really use (*pues, bueno, o sea, es que, a ver*), first heard, then read; a tap on one says what it does. The owner asked for it: learners should hear Spanish as its
   speakers talk, and take in the mannerisms by listening. Nothing is drilled or scored. `natural` in `05-cafe.toml`, shown with `LM_NATURAL=true` or `learner_test.py
   --natural`; Latin America only. **Before learners see it:** the owner tries it, and a native reads the lines, because such words differ by country. Our evidence so far is the owner's ear.
5. Units 2–4 as scenes, 6–10 as stage 2, then 11–22 as stage 3. What happens in each is outlined in
   `backend/drafts/es/plan/beats.toml`.

**What the evidence says:** reading and listening to a lot of understandable language, spaced practice, and
repeated retelling each have research behind them. No study tests this exact mix, so step 4 matters.

## Pronunciation help
*The 15 Spanish sound cards are drafted (`backend/drafts/es/sounds.toml`); the page for rr is built and hidden. The plan for it: [SOUNDS.md](SOUNDS.md).*

Hearing the difference comes first, then making it.
1. **Sound cards**, about 12 for Spanish and 10 for Japanese: a drawing of the mouth, the nearest English
   sound, a memory hook, two words that differ only in that sound (*pero / perro*). Examples: Spanish *r* is the
   quick *tt* in American "butter"; Spain's *z* is the *th* in "think"; Japanese *tsu* is the end of "cats" plus *u*.
2. **Shown when needed:** the first time a word has the sound, and when the coach hears it go wrong.
3. **Which one did you hear?** Ten seconds, with different voices.
4. **Shadowing:** hear a line, say it with the voice, then hear both one after the other.
Kana already have memory hooks. Words get them only where a good one exists; a forced one is worse than none.

## Checking the language without a native for every line
One reader has blind spots, and whoever wrote a line reads what they meant. So use different checks:
1. **Second reading** by a separate pass that sees only the Spanish or Japanese, not the intended English.
2. **Translate back** with an independent model; compare with the English we meant.
3. **Rules:** a grammar and spelling checker; readings from a dictionary for Japanese.
4. **Real use:** is the phrase found in text written by natives? Rare or absent means doubtful.
5. **"Something's wrong with this line"** button in every lesson.
Lines that all checks agree on ship. **A native reads only the doubtful ones, plus unit 1 and every line that is
sold as a mission.** For Japanese that turns 758 lines into a short list. These checks find mistakes; they don't
prove that a line sounds natural, so say "checked by computer" until a person has read it.

## For people who don't speak English
Teaching Spanish to Germans needs **no new voice and no new course**: only the explanations change.
- **Size:** about 4,900 words of English in the Spanish course and 4,000 in the Japanese, plus the app's screens.
- **Steps:** (1) move all screen texts into one file per language; (2) let each course text hold several
  languages; (3) translate; (4) *rewrite* grammar notes and sound cards, since comparisons with English don't help a
  Japanese speaker; (5) check as above.
- **Competition:** since April 2025 Duolingo offers its seven most popular non-English courses in all 28 of its
  languages, mostly at beginner level. So "exists in German" isn't enough. "Takes you further, in German" is.
- **Order:** do steps 1 and 2 early (cheap now, dear later), translate after the method is proven. First Spanish for
  German speakers, then French; Spanish for Japanese speakers later. Teaching *English* is a bigger market, but a new course.

## App Store and Google Play
1. **Online first**, with accounts and payments: the apps talk to the same server.
2. **Works on phones in the browser**: the sound follows the iPhone's rule (one player, started by a tap; `lib/player.ts`), and recording
   falls back to MP4 where Safari can't make WebM. Both are checked in Chromium (`e2e/phone.js`), not yet on a real iPhone.
3. **Wrap it as an app** (for example with Capacitor). Apple often refuses apps that are only a website, so it needs
   real app features: lessons offline (built on 2 Jan 2027, `OFFLINE.md`), the phone's microphone, a reminder the learner sets.
4. **Payments:** check both stores' current rules on selling subscriptions before building. Apple's small business
   rate is 15%; put it into `BUSINESS_MODEL.md` when prices are fixed.
5. **Google Play:** a new personal account must first run a test with at least 12 people for 14 days in a row.
   Start gathering them early; the learner test is where to ask.
6. **Also needed:** delete-my-account inside the app, privacy forms, screenshots, a support address, and the name
   "Mono" checked as a trademark.
**When:** after the pilot works and Spanish reaches the end of A2. First reviews stick.

## The guide for learners
One page, "How Mono works", linked from the home page and shown once after lesson 1, not before:
1. **The method in three pictures:** with help, less help, on your own.
2. **A good day, 15 minutes:** Review (5), one lesson (8), one story line said aloud (2).
3. **Where things are:** Learn, Review, Read, Speak, Me; one sentence and one picture each.
4. **What we can't do:** make you fluent alone. When to start talking to people, and how.
Write it after the pilot, so that it describes what is really there.

## Why us
**"Mono takes the help away."** Other apps keep you tapping for years; here, each stage has less app and more
Spanish. It only counts once steps 1 to 3 are built, because today it isn't true.
- **Proof, not claims:** Then and now shows it to every learner.
- **The reel, 15 seconds:** the same person and the same scene. *Day 1:* lost, subtitles on. *Day 30:* no subtitles,
  answers aloud. Last line: "Same scene. No subtitles." Use real learners and real dates, with permission.
- **Second reasons:** you choose Spain or Latin America, with different voices for different people; you can
  bring your Anki deck; no streaks or lost hearts.
