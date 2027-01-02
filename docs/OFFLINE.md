# Lessons and cards without a connection

Built on 2 Jan 2027, for the phone app. Checked in Chromium with made-up voices; **not on a real phone yet**.

## What the learner gets
- **Save for offline**, a button with a download sign: on the Start card for the unit that is up next, and under each house or station (since
  2 Jan 2027; the owner couldn't find the small link it was). Removing is under the house. It keeps the unit's five lessons (or the kana sets of a script) and all their sounds on
  the device. Measured with the Colombian voices: 90 to 130 sounds, about 1 MB a unit. The pages add 1 MB, once.
- Without a connection the map opens as it last was, with a line that says so. Saved lessons work to the end, and the next one opens.
- **Finished lessons are kept and sent later**, and count for the day they were done. This also works for someone who saved nothing and loses the connection
  in the middle of a lesson.
- **The cards** (2 Jan 2027): with a saved unit come the cards that are due now and in the next three days (100 at most), with their sounds and pictures. They
  are renewed whenever the map opens, at most every ten minutes. Answers are kept, sent later and count from when they were given. A forgotten card comes
  back after a minute, like online. New phrases and more new cards wait for a connection, and so do cards from someone's own Anki deck.
- **Typed answers** are checked on the device by the same rules.
- **Speaking can't be checked** without the server: the learner hears themselves, then the voice, and decides. In a mission they see the words and go on.
  Recordings stay in memory while they are on screen, and are never stored.

Part of Plus (`BUSINESS_MODEL.md`): without Plus the button isn't there and the server answers 402. Not on the Plus page yet: ask the owner.

**Not in it:** Listen, Stories, the grammar page, the phrasebook, the Speak page and Kai need a connection.

## How it works
| Part | Where |
|---|---|
| A unit's lessons and list of sounds; the sounds, 12 at a time | `backend/app/course/offline.py` |
| What is on the device: units, sounds, the map, lessons to send (IndexedDB, by account: `key` of `/api/auth/me`) | `frontend/lib/offline.ts` |
| The cards of the next days: `GET /api/offline/cards`. Their answers, sent later: `POST /api/review/late` | `offline.py`, `backend/app/course/review.py`; on the device `keepCards`, `cardsHere`, `keepGrade` in `frontend/lib/offline.ts` |
| The button, and sending when the connection is back | `frontend/components/Offline.tsx` |
| Checking typed answers | `frontend/lib/answers.ts`, the same rules as `course/answers.py` |
| Opening pages (service worker), and its list of files | `frontend/offline/`, run by `npm run build` |

- The service worker is only switched on when someone saves a unit. With a connection, pages always come from the server, so an update shows at once.
- Saved units are compared with the course once a day, and when the variant or the voice changes. Only new sounds are fetched (each has a `key`).
- Slow is the same sound played slower; no second file.
- A lesson or an answer sent twice counts once (`store.complete_lesson` and `grade_card`, `ago`). An older answer never undoes a newer one from another device.
- With little signal: a saved lesson opens after 6 seconds without an answer.

## When you change something
- **A new place where a lesson plays a sound:** add it to `_texts` in `offline.py`. `e2e/offline.js` fails if a sound was missing.
- **The rules for typed answers:** change `answers.py` *and* `answers.ts`. `e2e/typed.js` compares them over both courses. Only kana that is misspelled may
  differ, between "almost" and "wrong", because the server guesses at it with a dictionary. Kanji a lesson doesn't hold (私 for わたし) count as "almost" here.
- **A page that should open without a connection:** add it to `pages` in `offline/build.mjs`.

## For the app from the stores
The pages are then inside the app, and iPhones may allow no service worker there: `canSave` and `keepPages` in `lib/offline.ts` need a change.
The rest is made to stay as it is. Not tried yet.

## To check on a real phone
Start the app with Plus, or the link isn't there (the plain address opens it as a free learner):

```bat
.venv\Scripts\python scripts\learner_test.py --plus --phone
```

1. Save a unit, switch on airplane mode, close the browser, open the app again and do a lesson and some cards, sound included.
2. Switch airplane mode off: the lesson is in the account, and the cards aren't asked again.
3. iPhone: Safari may clear what a site stored when it isn't opened for a week. A reason for the real app.
The test link changes each time the laptop's server starts, and what was saved belongs to the old link. So save and test in one go.
