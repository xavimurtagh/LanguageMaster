# The grammar page

Built on 1 Jan 2027: `/es/grammar`, `/ja/grammar`, opened from the home page once a first note is met, and from "How it works" on a review card.

## What helps a learner
Every note was already in the lessons (47 Spanish, 28 Japanese). A list of them, unit by unit, is what other apps have. Four things help more:

1. **Found by what they want to say.** "Say how you feel", not "estar". School names ("preterite") work in the search, and so does a form they saw
   somewhere: *fuiste*, *nomanai*.
2. **Telling things apart.** Learners know *ser* and know *estar*, and still pick the wrong one. Each pair gives one question to ask yourself, the trap
   English sets, and mixed questions to try. The questions come mixed on purpose: in a conversation nobody says which rule is next. Studies of mixed
   practice lean in its favour for grammar; for the two Spanish pasts one found a gain and one found none.
3. **Trying, not only reading.** Every page asks something. The verb table can be covered. Nothing is scored or kept.
4. **Only what they have met.** A note that comes later is found by the search, with its unit.

## Two languages, two problems
| | Spanish | Japanese |
|---|---|---|
| What is hard | the ending changes with the person and the time | the small words (は, が, に, で), and the verb at the end |
| The table | six people, three times | no people: one verb in eleven endings, from ます to たい |
| Own page | | how a sentence is built, piece by piece |
| Pairs | ser/estar, hay/está, gusta/gustan, el/los lunes, fui/iba, lo/le, tú/usted | これ/この, あります/います, は/が, を/が, くない/じゃない, に/で |

## Where it is
- `backend/app/course/content/<lang>/grammar.toml`: topics, pairs, small words, table. **Sentences must be ones the lessons teach**, word for word, in both
  kinds of Spanish; `[right|wrong]` marks the word. Their English comes from the lesson. `tests/test_grammar.py` checks it.
- `backend/app/course/grammar.py`: cuts it down to what the learner has met. `frontend/components/Grammar.tsx`, `frontend/lib/grammar.ts`.
- A new unit: give each note a line under a topic (without one it lands under "More", and the test fails).

## For the native reader
No new sentences. New are the verb tables, the wrong choices in the questions (is each one really wrong?) and the English of the pairs.
Look hardest at は/が, fui/iba and lo/le.

## Not done
- The app doesn't notice yet which grammar someone gets wrong in lessons. It could then offer that pair by itself.
- The voice says a verb with its person (*yo hablo*), as a word alone is often unclear. Nobody has listened to these yet.
