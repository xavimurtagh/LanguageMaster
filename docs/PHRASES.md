# Phrase cards

Whole sentences people really say, a few a day, each with a picture. They are the second half of the day, beside the lesson.
Most learners will never bring an Anki deck, so the app has to bring the cards.

| | Spanish | Japanese |
|---|---|---|
| Phrases | 220 (14 differ in Spain) | 190 |
| Where they open | with the first lesson of a unit, 10 each | the same; 20 in units 5, 9, 10, 12 and 13 |
| Source | `backend/app/course/content/es/phrases.toml` | `.../ja/phrases.toml` |

**Claude wrote them and machines checked them. No native speaker has read them.** They are the first thing in the app a native should read:
`python scripts/content_sheet.py cards-es --meaning` (or `cards-ja`) prints them all.

## What a learner sees
1. **A new phrase.** Picture, sentence and sound. "What could it mean?" They guess first.
2. **The meaning,** word by word, so the order of the words and the shape of the verb are visible. Then one or two sentences built the same way
   (*¿Qué tal el viaje?*, *¿Qué tal el café?*), to hear with a tap. No grammar terms.
3. **The first recall,** right after the five new ones. The picture is gone. "Hint: show the picture" brings it back.
4. **Later, the other way round.** From the third time on, every second time the picture asks: "You bump into Lucía on the street. Greet her and
   ask how things are." They say it, then compare. The hint gives the English and the first word.

After that the scheduler (FSRS) decides when a card returns, as for words.

## How the cards became part of the course
- The home page shows the next lesson and, right under it, "Your cards today", with the first new picture.
- A lesson ends with "Then your cards" while there are new phrases left that day.
- The tab is called **Cards**. A card fills the screen, and the buttons stay within reach under a long answer.
- Anki import still works. It is one small line at the end of the cards, and nowhere else.

## How many
Five new phrases a day; more only if asked for ("A few more phrases"). A simulation of our scheduler gives about 23 cards a day after a month and
39 after half a year at five new cards a day, and 43 and 82 at ten. Words from lessons come on top, so five is already plenty.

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
back. A5 pages: readable on a phone, two to a sheet on paper. They are made from `backend/drafts/<lang>/phrasebook.toml` by `scripts/phrasebook_pdf.py`.
Different job from the cards: the book is for looking up at the counter, the cards are for having it in your head.
