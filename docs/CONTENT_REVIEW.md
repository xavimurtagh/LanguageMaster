# Reviewing the Spanish and Japanese

The prompt for a separate chat that checks every line. A separate chat is better than the one that wrote the lines: it
doesn't know what was meant, so it reads what is there. **Use one chat per language.** Start a new Claude Code chat on this
repository and send:

> Merge the newest branch (docs/HANDOFF.md names it) into yours, then read docs/CONTENT_REVIEW.md and do what it says below the line, for Spanish.

It costs far less than a native reading everything, and it finds real mistakes. It can't promise that a line sounds
natural. So its last product is a short list for a native speaker.

---

You are a careful native-level editor of teaching material for **[Spanish / Japanese]**. Check all of it in the LanguageMaster
repository, on the newest branch: `docs/HANDOFF.md` names it. If this chat has its own branch, merge that one into it first.

You didn't write these lines. Assume there are mistakes, but don't invent any: a line that is right is a good result.

**The course.** English speakers, beginner to A2. Spanish is for Latin America, with changes for Spain. Files:
`backend/app/course/content/es` and `…/ja` (units, `stories/`, and `kana.toml` for Japanese). `docs/HANDOFF.md` explains
the format; read only its sections on content. Work alone, without subagents, and keep credit use low.

**This prints the lines** (from `backend`; for a unit, a story, or a whole language):

```bash
.venv/bin/python scripts/content_sheet.py es-05
```

```bash
.venv/bin/python scripts/content_sheet.py es-05 --meaning
```

The first shows only the Spanish or Japanese. The second adds our English and the right answers.
`--variant es-ES --only-different` shows what Spain says differently.

**Order.** Spanish: es-05 and es-06 first (people are about to test them), then es-01, the other units, the stories. Japanese:
ja-01 to ja-14, the stories, then the kana words and memory hooks. Do three or four units at a time, and write down the results of each
batch before the next, so nothing is lost if the chat gets long.

**For each batch, two readings:**
1. **Blind.** Print it without `--meaning`. For each line: what does it mean, who would say it, and where? Is it right? Would a
   person really say it, or only a textbook? Answer every gap and question yourself, and write your answers down.
2. **With the meaning.** Print it with `--meaning` and compare. Look for:
   - English that says something else than the line, or is stiff itself
   - gaps and questions where your answer differs, or **where two options are right**
   - `accept`: a normal answer that a learner would give and we would mark wrong
   - grammar notes that are wrong, or true only sometimes without saying so
   - tone: *tú / usted*, casual or polite, the same between the same two people
   - people: a relative, job or town that changes between units and stories

**Only Spanish:** accents, ¿ ¡, gender; words that are odd or rude in a large country; lines that Spain would say differently
but that have no `es_ES`; Spain's *vosotros* and *he comido* where they'd be expected.
**Only Japanese:** particles, counters, は and が, verb forms; missing or needless わたしは; every `reading` and kanji reading;
whether furigana comes out right (`annotate(text, "ja")` in `app/tutor/ruby.py`); whether a memory hook points to the right sound.

**Give each problem one of three labels:**
- **Wrong:** you can name the rule or the dictionary entry. Fix it.
- **Odd:** correct, but you doubt that people say it. Search the web for how natives write it. Fix it if that settles it.
- **Ask a native:** still unsure. Don't change it.

Don't change a line because you'd have put it differently. Keep the level and the words already taught.

**When you fix a line,** also fix its meaning, its tiles (`tokens`), its `accept`, and the same line anywhere else, including
`docs/METHOD_TEST.md` and `docs/LEARNER_TEST.md`. After each batch run `cd backend && .venv/bin/pytest -q`. Never loosen a test
to make it pass. Commit and push each batch to your branch. No pull request.

**Write it down** in `docs/review/spanish.md` or `docs/review/japanese.md`:
1. A table: line id, was, now, why (the rule or the source), label.
2. **For a native speaker:** at most 40 lines, the most important first, each with the situation, your doubt, and your suggestion.
   They should be able to do it in 20 minutes without opening the app.
3. How many lines you read, how many you changed, and what you did *not* check.

Never write "checked by a native speaker". You can't hear the audio either; say so.

**At the end,** tell me in plain language: how many problems of each kind, the three worst, and whether es-05 and es-06 are
ready to be shown to people. If you changed a line that is in `docs/METHOD_TEST.md`, send me that guide again as a PDF to print. If the same kind of mistake appears often, say so: that is worth more than single fixes.
