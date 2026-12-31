# Master plan: the finished app

Written 31 Dec 2026. What Mono should have when it is done, in which order to build it, and what is already prepared.
The unit-by-unit part is data, in `backend/plan/` (how to use it: `backend/plan/README.md`).

**Written by Claude and checked by machine. No native speaker has read it.** Your five-person test decides the lesson format,
so the plan says *what* to teach and leaves *how much help to give* open.

## 1. The short version

| | Spanish today | Spanish planned | Japanese today | Japanese planned |
|---|---|---|---|---|
| Units | 22 | 54 | 14 | 54 |
| Words | 264 | 2,530 | 168 | 2,550 |
| Kanji | | | 65 | 625 |
| Picture stories | 11 | 36 | 10 | 34 |
| Survival phrasebook | none | 149 phrases | none | 148 phrases |
| Level at the end | early A2 | B1 | early A2 | first half of B1 |

- **B1 is the finish line of this plan:** managing on a trip, telling a story, giving a reason, following a clear conversation.
  Not "fluent". Fluency needs more, above all hours of listening and talking (section 9).
- **Everything not written yet has a plan:** 72 units with their words, grammar, phrases, episode, mission and culture note; 151 word
  packs; 49 story ideas with a twist; both phrasebooks; meaning and readings for 560 kanji.
- **Starting a unit is one command.** It makes the lesson file with all of that filled in. What remains is the real writing: example
  sentences, scenes, the mission.

### Two chats worked on Spanish at the same time

The Spanish chat has meanwhile written **full drafts of units 23–32 and 31 word packs** (`backend/drafts/es`, off unless `LM_DRAFTS=true`). They aren't
in the numbers above. The two agree closely: 605 of its 737 words are in this plan too. So:
- **Spanish 23–32: use the drafts.** This plan's own 23–32 only serve as a list of ideas. Three things in them are missing from the drafts and
  need a place: describing how someone looks, amounts with recipes (*demasiado*, *se corta*), and *the most, the best* (*el más alto*).
- **Spanish packs:** the 31 drafts come first. From this plan come the packs whose theme isn't covered, and the B1 ones (31–60, 65–70, 73, 74).
- **From Spanish 33 on, and for all of Japanese,** this plan is what there is. About 30 words of Spanish 33–54 are already in the drafts; `plan.py brief`
  marks each one, so the writer picks another.
- Its file format for packs, the phrasebook and sound cards (`app/course/content.py`) is the one to use for both languages.

## 2. What the finished app has

One daily rhythm of about 15 minutes: **review → one lesson → one thing you enjoy** (a story, a pack, a chat).

| Part | What it does | Today | To do |
|---|---|---|---|
| **Learn** | The units. Help goes away: scenes (1–4), episodes (5–10), on your own (11 on) | 2 Spanish units in the new format | Convert or write after the test |
| **Words** | Packs by theme: 5 new words at a time, with sound, a sentence, then the deck | 31 Spanish packs drafted, no page | New page. **Medium** |
| **Stories** | Pictures and one line at a time, with a twist | 21 stories | 49 planned. Small each, but drawings |
| **Listen** | The same episodes and stories with the text hidden, at two speeds; later "radio" of 2–3 minutes | Inside lessons only | New page from existing sound. **Medium** |
| **Speak** | Sound pairs you can't hear yet, then saying them; shadowing a line | Pronunciation coach | Sound pairs and shadowing. **Medium** |
| **Review** | The deck: spaced review of everything met | Works, Anki import too | More card types (section 5). **Medium** |
| **Phrasebook** | About 150 phrases by situation, with sound. No lesson needed, free, works offline | Text ready | One simple page. **Small. Build this first** |
| **Read** | Short texts with only words you know, plus a few new ones | The Read page needs the AI model | Written readers instead. **Medium** |
| **Talk** | Kai by voice message | Locked | Two-week trial (`FLUENCY.md`) |
| **Me** | What you *can do*, words that stick, then and now | Days, stamps, then and now | A "can do" list from the units. **Small** |

**Small** is a page or a script, **medium** a new kind of exercise or data. The tab bar can't hold ten items on a phone. Keep it at
five: Learn, Stories (with Listen and Read), Words (with Review), Speak (with Talk), Me. The phrasebook is one tap from Learn.

## 3. The language itself

- **Spanish:** Latin American by default, what Spain says is marked next to it. *Vosotros* arrives in unit 19 for Spain;
  others only learn to recognise it. *Vos* appears in unit 43, to recognise. Words that are rude in one region are avoided (*coger*).
- **Japanese:** polite *desu/masu* first, casual among friends from unit 12, honorific and humble speech in units 39–41, a little
  Osaka in unit 43. Learners always know who may say a line to whom.
- **Romaji** only as a crutch. My proposal: offer to turn it off at unit 5, and keep it one tap away.
- **Explanations** are in plain English. The screen texts must move into files before other languages are possible (Spanish speakers
  learning Japanese are the obvious second group).
- **Everyday before textbook:** what a friend, a shop assistant or a colleague really says, with short forms and fillers
  (*pues*, *a ver*, ええと, そうですね).

## 4. Words

Each unit teaches the words its story needs. **Word packs** add width: the kitchen, the body, the office, feelings, the news. Both languages
share most themes, so one drawing or idea serves twice.

- **Units:** 12 words up to A2, 20 at B1. **Packs:** 20 words up to A2, 25 at B1. Packs are optional and open as you go.
- **Totals:** about 1,100 words by the end of A2 and 2,530 by the end of B1. Our own targets were 1,000 and 2,500.
- **How they were chosen:** by topic, then compared with word-frequency lists and lists of the basic words. That turned up
  gaps such as *venir* and 色 (color), now filled.
- **Meeting a word once isn't learning it.** Studies of reading suggest at least
  [8 meetings](https://www.wgtn.ac.nz/__data/assets/pdf_file/0008/1626146/Waring-Takaki-2003.pdf), others
  [about 12](https://core.ac.uk/download/323110087.pdf). So the page for each unit lists the words from 1, 3 and 8 units before,
  to be used again; review and stories do the rest.
- **Similar words apart.** Learning a whole set at once (all colors, all days) can mix them up; the
  [evidence is mixed](https://escholarship.org/uc/item/5gh7006b). So packs are scenes ("around the kitchen") rather than lists of opposites.

## 5. Cards

Every card has sound, and a sentence or picture from where you met it. A word starts on the easy side and moves right as it sticks.

| Card | Front → you do | From |
|---|---|---|
| 1. Hear it | sound → choose the meaning | first review |
| 2. Know it | word → think of the meaning | A1 |
| 3. Say it | picture or English → say it aloud | after two good reviews |
| 4. Fill it | the sentence with a gap → type it | A2 |
| 5. The moment | a line from a story with its picture → what happened? | exists today |
| 6. I couldn't say it | your own sentence from a mission or Kai → say it better | with missions |
| 7. Verb form | *yo / ayer / ir* → *fui*; 行く → 行って | from the first past tense |
| 8. Kanji | the kanji in a word → reading, then meaning | Japanese |
| 9. Sound pair | *pero / perro*, おばさん / おばあさん → which one? | from week 1 |

Rules: at most 10 new cards a day; one word never shows two cards on one day; three misses in a row mean a new sentence, not more
repetition; no debt after a holiday (the pile is spread out). Today's deck has kinds 2 and 5; build 1, 3 and 4 next.

## 6. Grammar

Two points per unit, explained in a few lines, always from the story just heard.

**Spanish**

| Units | Main new things |
|---|---|
| 1–22 (written) | present, *gustar*, going to, past tenses, comparisons, plans, commands |
| 23–30, A2 | telling a friend not to, *se lo*, describing people, how much, the future, *hace… que*, *me gustaría* |
| 31–38, B1 | suggesting with *podríamos*, the subjunctive (wishes, requests, opinions, *cuando llegue*), had done |
| 39–46, B1 | *por* and *para*, passing on what was said, *se me cayó*, *usted* and *vos*, *si tuviera* |
| 47–54, B1 | linking ideas, although, it was built, feelings about others, *con quien*, formal letters |

**Japanese**

| Units | Main new things |
|---|---|
| 1–14 (written) | sentences, verbs, adjectives, て-form, casual speech, comparing |
| 15–22, A2 | one thing after another, must, giving and receiving, can do, quoting |
| 23–30, A2 | if and when, plans, "it looks", while, describing with a sentence, change |
| 31–38, B1 | it was done to me, let and make, "the more… the more", in order to, should, it seems, although |
| 39–46, B1 | honorific and humble speech, presenting, casual contractions, reasons and excuses, regrets |
| 47–54, B1 | states left behind, before it's too late, so much that, "must be", slow change |

## 7. Kanji

- 65 taught, 560 planned, about 12 a unit up to A2 and 15 at B1. Each one comes with a word you already know.
- 625 is about the size often given for the N3 exam ([unofficial estimates](https://nihondex.com/learn/kanji/jlpt): N5 about 100, N4 300,
  N3 650). Our *words* fall short of N3, so **don't promise an exam level**.
- Twelve in one sitting is too many: two short kanji steps per unit, four to eight each. Learners who only want to talk may skip them;
  furigana always stays available.
- Reading before writing. Drawing kanji by hand is optional, later.

## 8. Stories, missions and culture

- **Three seasons per language** from unit 31, eight episodes each, so B1 feels like a series.
  Spanish: *El café de Eva* (saving the café), *La ruta de Mateo* (Ana looks for her brother), *Radio Luna* (a voice from 1961).
  Japanese: 「海の 民宿」 (grandmother's inn), 「新入社員 アナ」 (the new employee), 「なぞの 手紙」 (a letter to someone who waited on a bridge).
- **A cast that stays.** The files note who is who and what they have already said, so nobody changes country halfway.
- **Every story turns at the end,** so you want to know what happened, not only what the words mean.
- **Known words first:** aim for 95 to 98% known words in a story. The rest is explained with one tap.
- **Every unit ends in a mission:** get something done with someone who doesn't follow your script. You can always finish it.
- **Culture is one short note** per unit about something you'd get wrong, never "all Japanese people…".

## 9. Pronunciation and listening

1. **Hear it first:** sound pairs, two minutes a day. Spanish: *r/rr*, *b/v* the same, vowels that stay pure, stress.
   Japanese: long and short vowels, small っ, ん, pitch of a few words.
2. **Then say it:** the coach we have. The aim is to be understood, not to have no accent.
3. **Two voices, then many.** People understand the voice they practise with. Real recordings matter most here.
4. **Hours:** 54 units give roughly 40 to 60 hours, by my own count of lessons. Classes to B1 are usually counted in hundreds. So the Listen page, stories and talking with
   people aren't extras.

**A fault in the Japanese voices, not solved.** They tend to put a soft consonant before a word that starts with a vowel (あお sounds like
"nao" to our listening program), mostly in single words. I tried four voices, several ways to lead into the word, and other voice settings: none solved it. It comes from
the free voice model. Until people are recorded: play single words together with their sentence, or try another free model such as VOICEVOX.

## 10. After your five-person test

| What you see | What to do |
|---|---|
| Unit 5 clearly better (more recalled, more fun) | Write all new units like unit 5; convert 6–10, later 11–22 |
| Unit 6 better | Keep today's lessons and write new units that way; use the episodes as stories |
| Unit 5 more fun, same recall | Unit 5 format, plus one more practice round before the mission |
| Unit 5 too hard, people give up | Give scene help until unit 7 and start episodes at 8 |
| People skip the speaking | Speaking in shorter steps, and "say it later" that comes back in review |
| Too long | Three shorter lessons per unit; missions become optional at first |

Nothing in `backend/plan/` changes in any of these cases: words, grammar and stories stay the same.

## 11. Order of work

Each step is useful on its own, so you can stop or change course after any of them.

1. **Your test**, then the table above. At the same time a native speaker reads units 1–5 of each language.
2. **The phrasebook page** (both languages). Small, free tier, text is ready.
3. **The Words page** with the packs up to A2. This is what takes people from 264 or 168 words to about 1,100.
4. **Spanish units 23–32:** proofread the drafts, put them in the format that won, add their stories. Then a pause: two people test it.
5. **Card kinds 1, 3 and 4**, and the "can do" list.
6. **Japanese A2: units 15–30.** The biggest writing job, because nothing is drafted yet.
7. **Listen page**, sound pairs.
8. **Before charging:** native speakers for both courses, recorded voices, drawings, the name check (`BUSINESS_MODEL.md`).
9. **B1, one season at a time,** Spanish first. Launch each season on its own; people come back for it.
10. **Kai**, depending on the trial.

In between, one step for people who are stuck (`FLUENCY.md`): the "where are you stuck?" check, then missions without units.

Every unit goes through the same six steps: brief → draft → automatic checks → read as a learner → second pair of eyes → a native speaker
before anyone pays for it.

## 12. What costs money

Writing and building with Claude uses your credits. These need people:
- **Native proofreaders,** one per language, before charging. Start with units 1–10 and the phrasebook.
- **Voices:** a woman and a man for each of Latin American Spanish, Spain and Japanese, with a written licence for use in an app.
  Record after proofreading, never before.
- **Drawings:** the stories need about nine new places (`new_art` in the files). One illustrator for all of them keeps one style.

## 13. What not to do

- No streak guilt, hearts or leaderboards.
- No exam or "fluent in 3 months" promises.
- No lessons made on the spot by an AI model without a person reading them.
- No third language before both reach A2 and people pay.
- Don't write B1 before A2 has been tested.

## 14. Questions for you (none is urgent)

1. **Kanji:** may learners who only want to talk skip them? I assumed yes.
2. **Packs:** free up to unit 5 and then Plus? I assumed yes, the same line as the units.
3. **Japanese voices:** should I test VOICEVOX? Its licence asks for a credit line, and each voice has its own terms.
4. **Season names and stories:** read `backend/plan/*/stories.toml`. If a character isn't fun, now is the cheap moment to say so.

## How this was checked

- `scripts/plan.py check`: no word twice, no two words with the same English, counts, ids, pictures, cast, Spanish question marks.
- All 72 planned units turn into a lesson file the app can load, and no Japanese one up to A2 shows a kanji too early.
- Japanese readings: the furigana against the plan, and both against what the voice says, for 3,773 words and lines. Mistakes in the
  app's own engine came out of this and are fixed (`docs/review/japanese.md`).
- Planned Japanese words and kanji were compared with the free dictionaries JMdict and KANJIDIC.
- **Not checked:** whether the lines sound natural, whether the jokes work, and whether 72 units is what learners want. That takes people.
