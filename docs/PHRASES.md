# Phrase cards

Whole sentences people really say, a few a day, each with a picture. With the sentences of the units they make the other half of the day, beside the lesson.
Most learners will never bring an Anki deck, so the app has to bring the cards.

| | Spanish | Japanese |
|---|---|---|
| Phrases | 220 (14 differ in Spain) | 190 |
| Where they open | with the first lesson of a unit, 10 each | the same; 20 in units 5, 9, 10, 12 and 13 |
| Source | `backend/app/course/content/es/phrases.toml` | `.../ja/phrases.toml` |

**Claude wrote them and machines checked them.** The Spanish ones were in the pack that a native speaker went through (1 Jan 2027, below). No native speaker has read the Japanese ones:
`python scripts/content_sheet.py cards-es --meaning` (or `cards-ja`) prints them all.

**The pack for a Spanish reader** (1 Jan 2027): `python scripts/reader_pack.py` makes one PDF for a phone, `--variant es-ES` the one for Spain. First our own
doubts (5 minutes), then the 220 cards (about 25), then the phrasebook (about 15). Every line has a number, and the reader only writes back the numbers that
sound wrong. The numbers follow the order of the files, so don't add or remove a phrase between sending it and working in the answers. The app's word-by-word
glosses aren't in it. Japanese has no pack yet.
**What came back:** on 1 Jan 2027 the owner passed on that a native speaker went through the packs and had no complaints. Not known: whether they read both packs, and to the end. No line was changed because of it.

## What a learner sees
1. **A new phrase.** Picture, sentence and sound. "What could it mean?" They guess first.
2. **The meaning,** word by word, so the order of the words and the shape of the verb are visible. Then one or two sentences built the same way
   (*¿Qué tal el viaje?*, *¿Qué tal el café?*), to hear with a tap. No grammar terms.
3. **Read it.** Right after the new ones, the picture is gone. "Hint: show the picture" brings it back.
4. **Hear it.** The same day or the next, only the voice. "Slower", "Show the words" and the picture are there for whoever asks.
5. **Say it.** From then on the picture asks: "You bump into Lucía on the street. Greet her and ask how things are." They say it, then
   compare. The hint gives the English and the first word.

"Again" takes a card one step back. Every card of the course climbs the same three steps, words and sentences too; those have no picture, so they are
said from the English. Units a learner knew before coming here start at the last step. The scheduler (FSRS) decides when a card returns.

## How the cards became part of the course
- With five or more due, the home page begins with them: "First, a warm-up". With fewer, they follow the lesson.
- A lesson ends with "Then your cards" while there are new phrases left that day.
- The tab is called **Cards**. A card fills the screen, and the buttons stay within reach under a long answer.
- Anki import still works. It is one small line at the end of the cards, and nowhere else.

## How many
**One number covers everything new:** Calm 5, Steady 8 (the start), Fast 12 a day. Phrases with a picture come first, up to five; sentences from finished units
fill the rest. The words of a new lesson come on top. "5 more new ones now" is there for a good day. No new sentences while 40 or more cards wait.
A line that is both a phrase with a picture and a sentence of a unit comes only once, with its picture.
The code: `backend/app/course/phrases.py` (phrases), `deck.py` (the rest, and the steps), `review.py` (the API).

## Which phrases, and how we know people say them
We counted whole lines in film and TV subtitles: 9.25 million pairs with Spanish, 7.8 million lines or blocks of Japanese. We only counted; no
text was copied.

| | Spanish, of 220 | Japanese, of 190 |
|---|---|---|
| said as a whole line 100 times or more | 148 | 99 |
| at least 20 times (Japanese: among the most frequent lines) | 183 | 108 |

The rest are sentences films rarely contain but a day abroad does: *Quiero un café, por favor*, ふくろは いりません.

**What the count can't tell.** Subtitles are mostly translated from English, shortened, and the Spanish ones are largely from Spain. They show that
a sentence is common, not that it is the natural one in Mexico or in a shop in Osaka. That is the native reader's job.

## The pictures
Drawn by the app from four things: where, who, how the speaker feels, and one or two drawings in the bubble. The picture shows the **situation**,
not the word, because "No pasa nada" can't be drawn but a spilled drink and a thumbs up can. The small drawings are Microsoft's Fluent Emoji (MIT
licence, `frontend/public/pics/LICENSE.txt`). A new one: name it in `shows`, then run `scripts/phrase_pics.py`.

## Adding phrases
Ids stay for good, because learners' cards point at them. `tests/test_phrases.py` checks the rest: ten to a set, only kanji taught by then, a voice for the
speaker, a drawing for every name, no two phrases alike, both Spanishes.

## The phrasebook
`docs/phrasebook/` has three PDFs (Spanish for Latin America, Spanish for Spain, Japanese), about 150 sentences each, by situation, with what you may hear
back. A5 pages: readable on a phone, two to a sheet on paper. They are made by `scripts/phrasebook_pdf.py` from `phrasebook.toml`: the Spanish one
in `backend/app/course/content/es`, the Japanese one in `backend/drafts/ja`. The PDFs still say that no native speaker has read them: change that for Spanish when the owner has said which packs were read, and how far.
Different job from the cards: the book is for looking up at the counter, the cards are for having it in your head.

**In the app** the same sentences are a page of their own, `/es/phrasebook` and `/ja/phrasebook`, free for everyone and open from the first day:
- Pick a place, or type a word ("toilet" finds *bathroom*, `donde esta el bano` finds *¿Dónde está el baño?*; Japanese can be typed in romaji).
- A tap says the line and opens it: slowly, **Show it** (the sentence fills the screen, to hold out to someone), **Keep** (it becomes a card), and what you may
  hear back, said by the other voice at natural speed.
- The text comes all at once, so searching and showing work when the connection drops. The sound needs one. Making it work with no connection at all,
  with sound, is a good next step: about 330 short sounds for one learner.

**Spanish is open** (2 Jan 2027). **Japanese is hidden** until a native speaker has read the sentences and `scripts/plan.py publish ja-phrasebook` has moved them into the course: no card on
the home page, and the address says "Not ready yet". To look at it before that, start the app with `LM_DRAFTS=true` on your own computer.

**The voices:** of the 338 different lines and numbers of the Latin American book, 53 have a recording by the voices from Colombia, because the lessons use them too. The older voices say the other 285, so the voice
changes from line to line until those are recorded (`SOUNDS.md`, *The voices from Colombia*). Spain has its own voices for every line.
