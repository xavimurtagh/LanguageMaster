# Roadmap: Spain Spanish alongside Latin American Spanish

Goal: a learner of Spanish picks **España** or **Latinoamérica** once (onboarding, frame 6 of
`docs/design/drafts.html`) and can switch later without losing progress. Codes: `es-ES` and `es-419`
(the standard tag for Latin American Spanish).

## Status (Dec 2026)

Steps 1–6 are built and tested: learners pick Spain or Latin America on their first
visit to `/es` ("Which Spanish?", with a sample to hear) and can switch under
Me → Progress; progress is shared. The Latin American audio had been in Spain's
accent (espeak `es` is Castilian) and now uses `es-419`. **Spain's
own voices (Dec 2026):** Kokoro can't say the Castilian *z/ce/ci* ("grasias"), so Spain now uses two speakers
from Spain (`tts_piper.py`), a man by default: he says it more reliably (`REAL_MODELS.md`, 13). Words already in a review
deck stay in the form they were learnt. Left: step 7 (more overrides, native review).

**Step 7, first pass done (30 Dec 2026):** every line sorted by Claude; changes and sources in `docs/review/spanish.md`. A word can carry
a `note`, shown on its card, for how other regions say it (Spain's own, or none, with `es_ES = { note = "" }`). From unit 5 on, a
learner who guesses a word right doesn't see its card, so not its note either. **Left:** a native speaker from each side; units 5
and 6 after the learner test; *vos* only to understand, later.

**Unit 19, "¿Vamos juntos?" (Dec 2026)** is the first with plural verbs. Spain learns *vosotros* and *he comido* (also for today); Latin
America learns *ustedes* and *he estado* for things done in your life, and keeps *hoy comí*. It is in the old lesson form until the learner test
is decided.

**Unit 20, "Nuestras vacaciones" (Dec 2026)** adds the plural of the past and *nuestro*: Spain learns *comisteis* and *vuestro*, Latin America
*comieron* and *su* for several people.

**Unit 21, "¿Nos vemos el sábado?" (Dec 2026)** adds *nos levantamos*, *nos* and *les*: Spain learns *os levantáis* and *os*, Latin America
*se levantan* and *los / les* for several people.

**Unit 22, "¡Ven a mi casa!" (Dec 2026)** adds commands: *ven, dime, espera* in both; to several friends Spain learns *venid*, Latin America
*vengan*. *Vos* forms (*vení, decime*) are only in the notes. **Not taught yet:** "don't" (*no vengas*; only *no te preocupes*, as a phrase),
two small words together (*se lo doy*), and the future.

## Principle: one course, two variants

At A1–A2 the two are about 95% the same. Writing a second course would double content and review work and
let the two drift apart. Instead:

- **One Spanish course** (`content/es/`), written in a neutral base that is Latin American today.
- **Per-item overrides** for the few places Spain differs, in the same TOML file, next to the base text.
- **Progress and the FSRS deck are shared**: cards stay keyed by the base word id, and are shown in the
  learner's variant. Switching variant changes what you see and hear, not what you've learnt.
- **The other variant's word is never wrong.** Typing *celular* in the Spain course is accepted with a note:
  "Right. In Spain people usually say *el móvil*." Learners will meet both.

## What differs (A1–A2)

| Area | España (`es-ES`) | Latinoamérica (`es-419`) | Affects |
|---|---|---|---|
| "You" plural | **vosotros** (informal), ustedes (formal) | ustedes for both | Grammar units that teach plural verbs; Kai's prompt |
| Vocabulary | el móvil, el coche, el ordenador, el billete, el camarero, el zumo, las patatas, conducir, coger el autobús, vale | el celular, el carro / auto, la computadora, el boleto, el mesero, el jugo, las papas, manejar, tomar el bus | Words, examples, phrases, dialogues |
| Recent past | *Hoy **he comido** paella* (present perfect for today) | *Hoy **comí** paella* | Units 13–14 notes; a perfect-tense point later at A2 |
| Sound of z, ce, ci | θ ("gra**θ**ias", distinción) | s (seseo) | Audio, the pronunciation coach's expected sounds |
| Sound of j, ge, gi | strong x | often softer, sometimes h | Coach only (already treated as equivalent) |
| Settings | Madrid, Sevilla, euros | Lima, Ciudad de México, local money | Dialogue flavour, optional |

**Lines in today's course that need a Spain override** (found by search; the native review will find more):

| Unit | Line | Spain form |
|---|---|---|
| 05 Café | speaker "Mesero" (×2) | Camarero |
| 16 Médico | example "…con la computadora…" | con el ordenador |
| 17 Viaje | word "el boleto", its example, the phrase "Un boleto para Lima" and its accepts | el billete; "Un billete para Madrid" |
| 17 Viaje | accept "…que el camión" (bus in Mexico; a lorry in Spain) | drop from Spain accepts |
| 18 Ahora | example "…lavando el carro" | el coche |
| 18 Ahora | word "el celular", its example, the phrase "Ana no contesta el celular" and its accepts | el móvil |

Plural verb forms, and so **vosotros**, arrive in unit 19, not as a change to earlier units.

## Steps (each one small and tested on its own)

### Step 1: variant in the language registry (backend, ~half a day)
- `languages.py`: add `variants` to Spanish: `es-419` (default) and `es-ES`, each with its own `tts_lang`,
  `tts_voice`, `prompt_addendum` (Spain: tú/vosotros, Spain vocabulary, present perfect for today; written
  as a worked example, which is what made Qwen3 obey the Latin American rule) and a display name.
- **Check the voice first.** Kokoro speaks Spanish through espeak-ng, and espeak's plain `es` is
  *Castilian* (θ). Today `tts_lang="es"`, so the Latin American course **probably already says
  "graθias"**. Confirm by synthesising "gracias, cerveza, cine" and running it through the phoneme model;
  if it's θ, the Latin American variant needs `tts_lang="es-419"` (espeak's Latin American voice), which also
  fixes a likely current bug. Re-generate the cached audio afterwards.
- Accept `lang=es-ES` / `lang=es-419` on the API, mapped to course `es` plus a variant; plain `es` keeps
  meaning Latin American so nothing breaks.
- Store the learner's variant on their profile (one column, a migration with default `es-419`).

### Step 2: overrides in the content schema (~1 day)
- `content.py`: optional `es_ES` table on words, phrases, dialogue lines and grammar examples, holding any of
  the fields it replaces (`term`, `example`, `text`, `accept`, `speaker`, `note`).

  ```toml
  [[words]]
  term = "el celular"
  meaning = "mobile phone"
  example = "¿Dónde está mi celular?"
  es_ES = { term = "el móvil", example = "¿Dónde está mi móvil?" }
  ```
- The loader resolves a unit for a given variant; everything downstream (exercises, answers, audio) only ever
  sees resolved content, so the exercise generator doesn't change.
- Each item keeps its base id, so FSRS cards and lesson progress are shared.

### Step 3: answers and exercises (~half a day)
- `answers.py`: an extra verdict, "correct, other variant", with the note above. The other variant's form
  goes into a separate list, not `accept`, so the note can be shown.
- Exercise generator: a "choose" question must never offer both variants' words as options (that would be
  a question with two right answers, the most common bug in this course's history).

### Step 4: audio and the pronunciation coach (~half a day)
- Audio cache key: add the variant (today it's `providers|lang|speed|text`; the same text can sound
  different in the two variants, e.g. "cerveza").
- `es_g2p.py`: expected sounds per variant (θ for Spain). The aligner already treats s/θ, ll/y and j/h as
  equivalent, so learners are never marked wrong for either accent; only the "how to say it" display changes.
- Whisper needs no change (`es` transcribes both).

### Step 5: guardrail tests (~half a day)
Run every existing content test once per variant, plus:
- an override must change something (no copy-paste overrides);
- an override's words obey "taught before used" in that variant;
- no choose question offers both variants' terms;
- a list of Latin-American-only words (celular, carro, computadora, boleto, mesero, jugo, papas, manejar)
  must not appear in resolved Spain text, and the Spain list (móvil, coche, ordenador, billete, camarero,
  zumo, patatas, conducir, vosotros) not in Latin American text.

### Step 6: frontend (~1 day, done with the UI overhaul)
- Onboarding step "Which Spanish?" (frame 6), a switch in Me, the language pill shows "Español · España".
- `lm_lang` stores `es-ES` or `es-419`; the old value `es` is read as `es-419`.

### Step 7: content and review (~1 day writing, plus a native speaker)
- Write the overrides in the table above, then a full pass over all 18 units for subtler differences
  (*coger*, *vale*, *¿qué tal?*, *ahorita*, greetings, *tomar* vs *beber*).
- **A native speaker from Spain** proofreads the Spain variant, and one from Latin America the base
  (already step 1 of the handoff's next steps). Then the audio check: synthesise every Spain line, transcribe
  it with Whisper, diff against the text, as was done for the base course.

## Order and total
Steps 1–5 are backend work, about 3 days, safe to ship before the UI overhaul because the default stays
Latin American. Step 6 rides along with the new onboarding. Step 7 can start in parallel. With paying users,
put this before the B1 units: learners in the UK and Europe will often want Spain's Spanish.
