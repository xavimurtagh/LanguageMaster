# The whole course: plan and drafts

Written 31 Dec 2026, when the owner asked for a plan of everything the app should still have, with the heavy work done
now so that it can be switched on after the learner tests. How lessons work is in [METHOD.md](METHOD.md); who the app is for
and Kai are in [FLUENCY.md](FLUENCY.md). This page says **what the course teaches, from the first word to B2.**

**Three words used here**
- **Live:** in the app now.
- **Drafted:** written out in full and checked by computer, but no learner sees it. It waits in `backend/drafts`, the
  "drawer". Publishing a draft means moving its file.
- **Outlined:** decided (story, grammar, words, mission), but the lines still have to be written.

## Where we stand

| Spanish | Live | Drafted now | Outlined now |
|---|---|---|---|
| Units (A1–A2) | 22 | 10: the end of A2 | a story beat for each unit that changes form |
| Episodes (B1–B2) | 0 | 0 | 48, in six seasons |
| Words to learn | 264 | 860: 120 in units, 740 in word packs | 2,647 |
| Stories | 11 | 19 | inside the episodes |
| Short talks to listen to | 0 | 37, one per word pack | |
| **Sentences people really say**, for Review | 218, from the units | 1,460 | |
| Survival phrasebook | 154 sentences and 151 answers you may hear | 0 | |
| Sound cards | 0 | 15 | one sound per episode |
| Everyday phrases | in units | | 275, sorted by what they do |
| "What's written, what you hear" | 0 | | 41 |

Japanese has its own plan, to unit 54: [COURSE_PLAN_JA.md](COURSE_PLAN_JA.md).

**Nobody whose first language is Spanish has read any of these drafts.** (The phrasebook, now live, was in the pack a native speaker went through: [PHRASES.md](PHRASES.md).) What the computer checked is listed at the end.

## What we found by measuring
Counted on 400,000 lines of film dialogue. Films are close to speech, but hold more guns and fewer kitchens than life.

1. **Words are the biggest hole.** Someone who knows every word of today's 22 units, the ones in the sentences included, knows
   68% of the words said in films. The drafts bring that to 85%, B1 to 90%, and the 5,000 words of B2 to 95%. A study of
   Spanish found about the same: 3,000 to 4,000 words for 95% ([Davies, 2005](http://www.lingref.com/cpp/hls/7/paper1091.pdf)).
2. **The first thousand words do most of the work,** so they come first, by how common they are and not only by topic.
   Of the 1,000 most common words, all but 19 now have a place; what is left is mostly film talk (*sargento, comisario*).
3. **The present is 64% of all verbs,** the simple past 10%, the present subjunctive 7%, the future 7%, the imperfect 6%. So the
   subjunctive isn't an "advanced extra": it opens B1.
4. **Eight new cards a day is about ten minutes.** A simulation of our Review gives, for 5, 8 and 12 new cards a day, about 33, 53 and
   80 cards a day after three months, and 39, 62 and 96 after half a year. So the learner picks: about 5, 10 or 15 minutes.
5. **Lessons alone aren't enough hours.** [Cambridge](https://support.cambridgeenglish.org/hc/en-gb/articles/202838506-Guided-learning-hours)
   gives 180 to 200 hours for A2, 350 to 400 for B1 and 500 to 600 for B2 as a guideline. Our 32 units are under 30 hours, at about
   50 minutes each. Review adds perhaps 60 in a year. The rest has to be listening and talking, which is where the app is
   thinnest today.

## The road

| | A1 | A2 | B1 | B2 |
|---|---|---|---|---|
| **You can** | meet, order, buy, find your way | tell what happened, arrange, solve small problems by phone | say what you want, feel, doubt and imagine | argue, joke, follow news and most films |
| **Made of** | units 1–12, packs 1–16 | units 13–32, packs 17–37 | seasons 1–3 (24 episodes) | seasons 4–6 (24 episodes) |
| **Words by the end** | 460 | 1,120 | 2,440 | 3,770 from us, 5,000 with your own |
| **Of film dialogue** | 72% | 85% | 90% | 95% |
| **Hours in total** | 60–100 | 160–200 | 360–400 | 560–650 |
| **The proof** | 2 minutes with a stranger | tell a story in 5 minutes | 15 minutes, no English | 30 minutes, any subject |

The hours are the usual estimates for a whole level, from zero; schools differ.

**Be honest about time.** Half an hour a day is about 180 hours a year: A2 in one year, B1 in two, B2 in three to four. With 15
minutes it takes twice as long. No app shortens this; a good one makes people stay.

## What gets taught

### Words
- **Units** carry the 12 words their story needs. **Word packs** carry the rest: about 20 words on one topic, each in a sentence
  with at most one other new word, and a short talk between two people that uses only words met by then. A test checks both.
- **How a pack works:** hear the talk first, guess, tap what you didn't get. Those words go into Review, five a day. Words you
  know are skipped. The app already feeds imported Anki decks into Review this way, so the engine exists.
- **B1 and B2** episodes have about 15 words of their own and 40 on their topic. B2 stops being ours alone: people collect words from
  what they read, watch and talk about.
- **Always with its article** (*la mano*), always in a sentence, always with a voice.

### Sentences, the heart of Review
**1,460 short sentences that people really say,** given out a few a day after each unit (`drafts/es/sentences/`). They show word order and verb
patterns again and again, without a lesson about them. How we chose them:
- **Counted, not invented.** Each was said at least 8 times, word for word, in about 15 million sentences of film and series subtitles; half
  of them more than 300 times. The number stands beside each sentence (`said`). About one film sentence in 40 is exactly one of ours.
- **One new thing at a time.** A sentence uses only words and grammar the learner has met, with one new word at most, or it is a set phrase learned
  whole (*Me da igual*).
- **In families.** 65 patterns (*Tengo…*, *¿Me das…?*, *Hay que…*), each with 3 or more sentences, so that the pattern shows: the part that stays
  the same is marked, and the answer lists others you already know. Plus 28 moments: thanking, being sorry, being surprised.
- **Both variants.** Latin America first, with Spain's own version where it differs.

Why sentences: people remember a word better when they pull it up inside one than when they only read it
([van den Broek and others](https://pmc.ncbi.nlm.nih.gov/articles/PMC9285746)), and they pick up a pattern from several different examples of it.

### Phrases
Fluent people don't build every sentence; they reach for ready ones. Studies link this to fluency, though not yet which way of
teaching works best ([review](https://eric.ed.gov/?id=EJ1253795)). So we teach phrases by **what they do**: win time (*a ver…*), react
(*¡no me digas!*), disagree kindly, invite, complain, keep a story going. The first useful ones come in A1, not at the end.

### Grammar
In the order people need it, a little at a time, always for something you want to say. The full order and where each point comes back
is in `drafts/es/plan/grammar.toml`.
- **A2 ends with** *me lo das*, *no toques*, *hablaré*, *me gustaría*, *llevo dos años*.
- **B1:** wishes and feelings (*quiero que vengas*), then the past in layers (*había comido*, *dijo que vendría*), then *si tuviera…*
- **B2:** linking and softening ideas, formal Spanish, *vos*, and each country's own way.

### Sounds and listening
- **Sound cards:** how the mouth makes it, the nearest English sound, a memory hook, and word pairs that differ only there (*pero, perro*).
  They appear the first time a word needs one, and when the coach hears that sound go wrong.
- **What's written, what you hear:** *para allá* becomes *pa'llá*. One at a time, from A2.
- **Speed:** slow voices are for the first hearing only. From unit 5, natural speed first; from B2, news speed, noise and bad phone lines. **Built on 1 Jan 2027** (`PACE` in
  `course/api.py`): a little slow in units 1–4, natural from unit 5, a little quicker from unit 10.
- **Accents:** Latin America or Spain as the home accent, as now. From B1, one new accent an episode, only to understand.

### People and places
Something true about a country in every episode, told by someone from there: who pays, how late is late, when *usted* is warm.
Never as a joke about an accent or a people.

## One story, from unit 1 to the last episode
**La casa del Hotel Sol.** Carlos moves into a house full of neighbors, looking for a hotel that everyone says was never there. His
grandfather has written it a letter every year since 1968. The café downstairs *is* the hotel. Eva knows, and won't say why.

| | What happens | What it teaches |
|---|---|---|
| **Units 1–32** | The neighbors, the letters, the key number seven, the door behind the wall | A1 and A2 |
| **Season 1: Eva's café** | Sixty days to save it; Eva has to tell her mother | *quiero que…*, *ojalá*, advice, doubt |
| **Season 2: Hotel Sol** | 1968: why the letters never arrived, and who hid them | telling the past in layers |
| **Season 3: If I were you** | They could buy it. Ana could leave. Pedro could finally say it | *si yo fuera*, *si hubiera* |
| **Season 4: Corner Radio** | Lucía's program: news, debate, a scam, a comedy night, a flood | speed, opinion, humor |
| **Season 5: The neighborhood** | Rents, red tape, a trial, new neighbors, a wedding | arguing, formal Spanish, tact |
| **Season 6: The journey** | Veracruz, Havana, Bogotá, Lima, Santiago, Buenos Aires, Seville, and a goodbye in Osaka | the Spanish of seven places |

Ana leaves for Osaka at the end of season 3. She is アナ in the Japanese course, so one story joins the two.
Who everyone is, what they hide and when it comes out is in `plan/story.toml`. **Read it before writing any scene.**

### Drama with comedy
**Does it ruin the learning? No, if the joke is the lesson.** Studies of humor in teaching don't all agree
([review of 50 years](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11814177/)): humor that belongs to the subject tends to help, or at least does no
harm. In [one small study](https://ccsenet.org/journal/index.php/elt/article/view/52122), learners kept more English words from funny texts. What does hurt is the
interesting extra that has nothing to do with the lesson ([58 studies](https://news.wsu.edu/press-release/2020/03/19/seductive-details-inhibit-learning)):
people remember that instead. So, in short (all the rules are in `plan/story.toml`):
- **The drama leads, and every episode has one laugh.** Room seven stays a mystery, and the cat is the ghost.
- **The joke comes from people:** Pedro has hated coffee for twelve years, and drinks it every morning because of Eva.
- **If you laugh, you understood.** The punchline uses only words the learner already has. A test checks this for every new story (`laugh`).
- **No wordplay, no accents, no peoples.** Wordplay needs explaining; the others hurt someone.
- **Six running jokes** come back changed, and one day each of them pays off (`[[gags]]`).

**Every episode has the same bones:** hear it (2 minutes, no text) → what did you get? → read it, tap what you missed → one thing about
the language → say it back, three times, faster → a mission where something goes wrong → what you can say now that you couldn't before.

## Cards in Review
**Built (31 Dec 2026): the cards are part of the course.** The tab is called **Cards**. Most people won't bring their own decks, so the course fills
it. With 5 or more cards due it comes first on the home page: "First, a warm-up", then the lesson. Nothing is lost by skipping a day.
How it works in full: `PHRASES.md`.
- **What comes in:** phrases with a picture first, up to five a day, from the units you have begun; then the sentences of every unit you finish; the 1,460 sentences and the word packs join
  when they are published. New ones wait while 40 or more cards are due, so it never piles up.
- **Each card gets harder as you know it:** first you read and hear it, then you only hear it, then you say it, from the English or from the picture. "Again" takes it one
  step back. Words and sentences you knew before coming here start at the last step.
- **The answer teaches:** the pattern is marked, with a one-line note and up to three sentences of the same kind you already know.
- **The learner sets the pace:** Calm (5 new a day, the phrases among them), Steady (8), Fast (12), and "5 more now" for a good day.
- **Where you stand:** how many you understand by ear, and how many you can say, by your own answers.
- **Own Anki decks** work as before.

| Card | Front | Back | State |
|---|---|---|---|
| Word | the word, seen and heard | what it means, in a sentence | live |
| **Sentence** | a sentence people really say | what it means, and how it is built | live for the units; 1,460 more drafted |
| **By ear** | only the voice | the words and what they mean | live, second step of every course card |
| **The other way** | what it means | say it aloud, then check | live, third step of every course card |
| Moment | a line from a story, with its picture | what it means | live |
| Your own Anki cards | yours | yours | live |
| **Phrase** | the sentence, or its picture and situation | what it means, or the sentence | **live**: 220 Spanish, 190 Japanese. 275 more collected here for later units |
| **Sound** | a voice: *pero* or *perro*? | the word, and how to make the sound | 15 cards drafted |
| **Heard** | a voice: *¿pa' qué?* | *¿para qué?* | 41 collected |
| **Verb** | "yesterday, I, *tener*" | *tuve*, in a sentence | to build |
| **Which one?** | *por* or *para*, *ser* or *estar*, in a sentence | the answer, and why in one line | to build; the sentences exist in the units |
| **Couldn't say** | what you wanted to say to Kai, in English | how to say it | with Kai |

**Next: Sound.** Then stop and watch: more kinds make the cards harder to understand, not better.

## A day, 15 minutes
Review first (5, at the calm pace) · one new thing: a scene, part of an episode or a pack (6) · say something aloud (2) · listen to something you already
know (2). At the normal pace Review takes about 10, and the day about 20.

**Listen is built** (`/es/listen`, `/ja/listen`). One button plays about four minutes of what you have already met: scenes, the closing
conversations of units, stories you have read. No text. "Wait, what?" stops, shows the line, says it slowly and goes on from there.
- **What comes next:** first what you haven't heard there yet, newest first; then what you haven't heard for the longest.
- **Speed:** a bit slower before unit 5, natural after it. You can switch at any time.
- **With the phone in your pocket:** a round is one sound, so it goes on with the screen off. The buttons on headphones and on the
  lock screen work too; "back" says the last line again. **Still to try on a real iPhone and Android phone:** so far only a
  computer's browser has tested this.
- **At the end:** how many lines you heard and how many you asked about, those lines for Review, and the whole text. It doesn't claim
  you understood the rest: we can't know that.
- **How much there is:** 11 minutes of Spanish today, 35 with the drafts. A word pack's talk joins once you have had all its words in
  Review. So publishing drafts is what makes Listen last; today a learner has heard everything after three rounds.

## What Duolingo's learners miss, and our answer
From two long reviews ([one](https://testprepinsight.com/reviews/duolingo-spanish-review/),
[two](https://alphes-corner.com/2025/11/10/i-finished-the-duolingo-spanish-course-my-honest-thoughts/)). Two people aren't a survey, but our first
testers also said the app felt too much like Duolingo: the same thing again and again, and little sense of progress.

| They miss | We have, or plan |
|---|---|
| Explanations, and a way to look them up again | A **grammar shelf**: every note you have met, searchable, with the lesson where you met it. **Built** (`GRAMMAR.md`) |
| Speaking | An answer aloud in every scene, a retelling and a mission in every episode |
| Producing, not only recognizing | Words you'll need to say are asked from English; the rest only have to be understood |
| Real speed | Natural voices at natural speed, then faster |
| A reason for the sentences | One story, and people in it |

## Free, Plus, Pro
As in [BUSINESS_MODEL.md](BUSINESS_MODEL.md): **free** is units 1–5 and the phrasebook, **Plus** is everything else that is written, **Pro** adds Kai.
**My suggestion, for you to decide:** make packs 1–5 and the sound cards free too. The packs need only units 1–5, and Review is what brings
people back the next day.

## What to build, in this order
Nothing here waits for a programmer to invent something; the content for steps 1 to 6 is in the drawer.

| | Step | Needs first |
|---|---|---|
| 1 | **The short test** with three people on their phones ([PHONE_TEST.md](PHONE_TEST.md)), and a decision about how lessons work | you |
| 2 | **A native reader** for the drafts (list below). One is enough: the owner decided on 31 Dec 2026 not to wait for one per country | a person |
| 3 | **Sentences and word packs into Review.** Review itself is built: publishing them is moving files. The biggest gain: 264 words become 1,124, and 218 sentences become 1,678 | 2 |
| 4 | **Phrasebook page**, free, with sound. A reason to open the app before a trip. Open since 2 Jan 2027 | done |
| 5 | **Listen**: built. It gets longer with every draft that is published | done |
| 6 | **Units 23–32 and the 19 stories**, a few at a time | 1 and 2, ten drawings |
| 6b | **Sounds**: a page for each sound, rr first ([SOUNDS.md](SOUNDS.md)). The page for rr is built and hidden; the owner tries it first | a clearer Latin American voice |
| 7 | **The Kai trial**, as decided in FLUENCY.md | a rented graphics card |
| 8 | **"Where are you stuck?"**, then **season 1** | 1, 7, more voices |
| 9 | Grammar shelf (built), phrase cards, monthly "same question, one month later" | nothing |
| 10 | Seasons 2 and 3, then Japanese, then B2 | people who finish season 1 |

**What the test changes**

| If | Then |
|---|---|
| **People prefer unit 5** and remember as much | Turn units 2–4 and 6–10 into scenes and episodes. `plan/beats.toml` says what happens in each. Units 23–32 are published as they are and converted last |
| **They like it but forget more** | Keep the story, add a little more practice of new words after it, test again with three people |
| **They prefer unit 6** | Keep the units as they are. Packs, stories, phrasebook and Listen don't depend on this. The seasons become stories with exercises |
| **They get lost in the mission** | Give more help in the first two missions before writing any others |

## For whoever builds it

```bash
cd backend
.venv/bin/python scripts/plan.py                 # live, drafted, outlined
.venv/bin/python scripts/plan.py check           # words planned twice, places that don't exist
.venv/bin/python scripts/plan.py where dejar     # is a word taken?
.venv/bin/python scripts/plan.py gaps 1500       # common words nobody teaches
.venv/bin/python scripts/plan.py new es-33       # start an episode from its outline
.venv/bin/python scripts/plan.py publish es-23   # move a draft into the course, and what to do next
.venv/bin/python scripts/plan.py publish sentences   # the 1,460 sentences, into Review
.venv/bin/python scripts/plan.py publish ja-phrasebook   # opens the Japanese phrasebook (the Spanish one is open)
.venv/bin/python scripts/reader_sheet.py sentences:1-10   # a sheet with room for a reader's notes
.venv/bin/python scripts/reader_pack.py                   # the cards and the phrasebook as a PDF to send to a reader
.venv/bin/python scripts/content_sheet.py es-p01 --drafts --meaning   # print it for a reader
```

- On Windows, write `.venv\Scripts\python` instead of `.venv/bin/python`.
- **To try the drafts** on your own computer, start the server with `LM_DRAFTS=true` (never while testing with learners). Units and stories then show up in the app, and the
  sentences and pack words in Review, and the Japanese phrasebook gets its card on the home page; pack talks and 14 of the 15 sound cards have no screen yet. Never set it on the real server.
- **Drafts obey the course's tests** (`tests/test_drafts.py`): the course, variant, story and sheet tests run on them too.
- **Cards:** `app/course/phrases.py` the phrases with a picture, `deck.py` what else the course puts in and how each card is asked; `app/course/review.py` is its API; `store.give` hands
  out the day's new cards. Pack words and sentences unlock by `after`. A pack's talk still needs a screen.
- **Files:** `drafts/es/*.toml` units, `sentences/` (with `families.toml`), `packs/`, `stories/`, `sounds.toml`; in `plan/`: `stages`, `story`, `beats`, `grammar`,
  `phrases`, `spoken`, `regional`, `season1` to `season6`, `frequent.txt`. Japanese: `drafts/ja/plan/`, `scripts/plan_ja.py`.
- **Before the seasons:** Eva and Sofía share a voice, and so do Ana and Marta, Luis and Pedro, Diego and Mateo. They can't be in one
  scene until they have their own. Rosa, Julián and Mr. Vega need a voice and a drawing.

## For a native reader, in this order
Print with `content_sheet.py … --drafts`. Ask two people: one from Latin America, one from Spain (`--variant es-ES`).
1. **The phrase cards and the phrasebook,** in one PDF: `reader_pack.py` ([PHRASES.md](PHRASES.md)). A native speaker went through it on 1 Jan 2027, with no complaints;
   whether both packs, and to the end, is still to ask.
2. **The sentences for Review,** units 1–10 first. People will learn these by heart. Would you say it? Is the English right? Is it warm or cold?
3. **Units 23–32.**
4. **Word packs:** 740 sentences and 37 short talks. Which sound translated? Which jokes don't work?
5. **The 19 stories.** Did you smile? Where?
6. **`plan/regional.toml` and `plan/phrases.toml`:** is each word really said there, and is it as casual as we say?
7. **Season 6:** its slang comes from general knowledge. Ask someone from each country before writing its episode.

**Doubts we already have:** slang ages fast (*chido, bacán, guay*); which *usted* is warm in Bogotá; Cuban and Chilean forms; what a hotel in
each country calls the ground floor.

## Checked, and not checked
**Checked by computer:** spelling in Mexican and Spain dictionaries; *el* or *la* against how films use each noun; that every word a
pack talk uses has come up before, and that a pack sentence holds at most one other new word; that no word is taught twice; that Spain's words stay out of the Latin American course and the other way round; that
each sound card's words hold their sound; that word pairs in sentences and phrases occur in film dialogue, with the rare ones read again; that each Review sentence was really said, holds one new word at
most, and accepts every other sentence with the same English; that every punchline can be understood.

**Seen in a browser,** with made-up voices: with `LM_DRAFTS=true`, a lesson of unit 23, one of unit 32 and story 30 open; without it, none of
them can be reached.

**About the sentences:** film subtitles are often translated, some films are old, and Spain and Latin America are mixed. A high count shows that a sentence is used, not
that it is the best one to teach. I chose them and wrote the English and the notes; a native reader decides.

**Not checked:** whether it sounds natural to a native; whether it is funny; how the voices say it; whether people learn from it. The level
labels follow common course outlines and published word counts ([Milton and Alexiou](https://www.enl.auth.gr/gala/14th/Papers/English%20papers/Milton&Alexiou.pdf));
the Instituto Cervantes' own list couldn't be opened from here. Hours and review loads are estimates.

## Decided while planning
Say so if you disagree; each is easy to change now.
1. **32 units end A2**, not 30, because *conmigo*, *por/para* and *se lo di* didn't fit in fewer.
2. **From B1 there are episodes, not units,** eight to a season, so there is an end to look forward to.
3. **Word packs belong to Review, not to the path.** The street of units stays short and about the story.
   **Review comes before the lesson** once 5 cards are due, and takes its sentences from the course (the owner asked for this, 31 Dec 2026).
4. **Japanese is planned to B1, and mostly not drafted yet.** Spanish to B1 comes first, as decided before.
5. **Packs and phrasebook come before the Kai trial** in the list above, because they help beginners and stuck people alike and most
   of the work is done. `FLUENCY.md` puts Kai right after the test; both orders work, and it is your call.
6. **No exam training.** The grammar follows the same levels, but passing an exam (DELE) needs its own practice.
