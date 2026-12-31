# The plan for the rest of the course

What each lesson still to be written should teach, as data a script can check. The thinking behind it: `docs/MASTER_PLAN.md`.
Learners never see these files; the app loads only `app/course/content/`.

| File | Holds |
|---|---|
| `es/units.toml`, `ja/units.toml` | one entry per unit: what the learner can do, grammar, words, phrases, episode, mission, culture note |
| `es/packs.toml`, `ja/packs.toml` | word packs by theme, for the Words page; `after` is the unit that opens them |
| `es/stories.toml`, `ja/stories.toml` | who is who, and one idea per picture story, with its twist |
| `es/phrasebook.toml`, `ja/phrasebook.toml` | the free survival phrasebook, by situation |
| `ja/kanji.toml` | meaning and readings of every kanji the units teach |

## Write a unit

```bash
cd backend
.venv/bin/python scripts/plan.py status        # what is next
.venv/bin/python scripts/plan.py brief ja-15   # everything on one page: words, words to bring back, grammar known so far, who is who
.venv/bin/python scripts/plan.py new ja-15     # makes app/course/content/ja/15.toml.draft with all the plan knows
```

On Windows it is `.venv\Scripts\python`.

1. Fill in every `TODO`, and add the scenes, retell and mission in the shape of `content/es/05-cafe.toml`.
2. Rename the file to `15-name.toml` (or put it in `backend/drafts/ja` until it is proofread). Once it is in `content/` the course loads it, and the plan counts the unit as written.
3. `.venv/bin/pytest -q tests/test_course.py tests/test_plan.py`, and for Japanese `scripts/check_voice.py`.
4. Read it aloud once as the learner, then have someone else proofread it.

Units already in `backend/drafts/` (Spanish 23–32) count for more than the plan; `brief` says so, and marks words they took.

The plan may be wrong. If a better word or scene turns up while writing, use it, and change the plan if a word moved.

## Rules

`scripts/plan.py check` (also a test) checks these:
- A unit has 12 words up to A2, 20 at B1; 2 grammar points; 4 phrases. A pack has 20 words up to unit 30, then 25.
- No word is taught twice, in units, packs or the written course, and no two words have the same English.
- Japanese: every reading is the one the app's furigana shows, and every kanji taught is used by a word known by then.
  Up to A2 a word is written with kanji only once all its kanji are taught, otherwise in kana. From B1 all words have their
  normal kanji, with furigana; only the taught ones are tested.
- Spanish is Latin American; `{…}` holds what Spain says instead.
- A story uses pictures we have (`new_art` says what must be drawn) and people from the cast.

It can't check whether a line sounds natural. **Claude wrote the plan and machines checked it. No native speaker has read it.**
