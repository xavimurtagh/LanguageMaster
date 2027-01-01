# Sounds: help with each sound, rr first

A brief for the chat that builds this. The owner wants **a part that helps with every sound**, above all the rolling *rr*, and the best
version of it we can make. Written 31 Dec 2026.

## To start that chat
Open a new chat on this repository and paste:

> Merge the newest branch (docs/HANDOFF.md names it) into yours, then read docs/HANDOFF.md and docs/SOUNDS.md. Build the Sounds part, rr first, in the
> order docs/SOUNDS.md gives. Start with step 1 and step 2 and show me the result before you build the screen. After each step, tell me what you measured,
> what you couldn't check, and what you need me to listen to or record. Push to your own branch, and stay out of the files other chats own.

**What makes it work well:**
- **One sound finished before fifteen begun.** rr is the hardest; whatever helps there helps everywhere.
- **You are its ears.** No chat can hear whether a voice sounds natural. When it asks you to listen, that decides more than any code.
- **Real recordings beat computer voices.** If you can, record yourself and one Spanish speaker saying: *pero, perro, caro, carro, coro, corro, ahora,
  ahorra, para, parra, cero, cerro*. A phone's voice recorder is fine. Attach the files in the chat; they never go into the repository.
- **One chat per area.** Units and stories can go on in another chat meanwhile; only this one touches the Sounds part.

## What exists
- **15 Spanish sound cards**, drafted, no screen: `backend/drafts/es/sounds.toml` (class `SoundCard` in `course/content.py`): the nearest English sound, what the
  mouth does, a memory hook, five words, word pairs that differ only there, a sentence. Spain has its own text for *z* and *j*. Japanese has none yet.
- **The coach** (`/speak`, `backend/app/pronunciation/`): writes down the sounds it hears and compares them with the ones expected. `phones` on a card uses
  its spelling, so a card can be offered when the coach hears that sound go wrong.
- **Two actors per accent**; the other voices are the same two, higher or deeper.
- **`lib/player.ts` and `useRecorder.ts`**: one player for all sound, and recording that works on older iPhones. Use them; don't make a new `Audio`.

## What we know
1. **The coach can't tell *pero* from *perro*.** The sound recogniser writes both as the same r, so the coach accepts both (REAL_MODELS.md §11). rr needs a check of its own.
2. **The Latin American voice says single words unclearly.** A speech recogniser understood 23 of 46 at normal speed and 11 of 46 at lesson speed; whole
   sentences 77 of 83. Sound practice lives on single words, so this comes first. Spain's voice was fine on single words.
   Measured again with another list of words: *Which voice for single words*, below.
3. **Counting the taps of rr from the sound looks possible, but isn't proven.** A quick try on 31 Dec 2026, eight pairs like *pero / perro* with four voices, counting short
   dips in loudness (400–3,500 Hz, 24 ms window, 1.5 dB) and the length of the consonant. With the two Latin American voices the rr was longer in 15 of 16 pairs and had more taps in 13 of 16. With
   the two voices of Spain it worked in only 6 and 5 of 16: either the count is too simple or those voices don't roll their rr. Somebody has to listen.
   [A study of 3,560 trills by 356 speakers](https://arxiv.org/pdf/2609.17424) found two closures to be typical, about 36 ms apart, and advises counting closures that
   have a real release, not peaks of loudness. (Read only as a search summary; read the paper before building.)
4. **Listening practice helps, and carries over to speaking in part**: reviews of [31 studies](https://www.cambridge.org/core/product/E38D8F5CE65DC708137B0E95F97C6BC7) and
   [79 studies](https://www.cambridge.org/core/product/6ABB8C1F32D88D53EA8D05A4565E76F6/core-reader). Whether several voices beat one is
   [less clear](https://pubs.asha.org/doi/10.1044/2021_JSLHR-21-00181).
5. **Tap and trill can be trained**: in [a study with American learners](https://core.ac.uk/download/213394009.pdf) all three kinds of training helped. We found nothing that settles which way is best for rr.
   (4 and 5 too: summaries only.)

## What a learner sees
A page **Sounds** inside Speak: a tile for every sound met so far, and one suggestion for today. A sound takes one to two minutes:

1. **Hear it.** The word pair, one after the other. A drawing of the mouth, the nearest English sound, the memory hook.
2. **Which one did you hear?** Six quick ones, different voices, then the same words inside short sentences. If they can't hear it yet, that is the whole lesson for today.
3. **Make it.** One instruction for the mouth, then words, from easy to hard.
4. **Say it in a line** from a scene they know, so that it isn't only an exercise.
5. **Hear yourself** next to the voice, one tap for each. For many sounds this teaches more than any verdict.

It appears in three places: after the unit in `after`; when the coach hears that sound go wrong twice; and on the page itself. Difficult sounds come back after a day, three days and a week, like the cards.

## rr, step by step
Weeks, a minute a day. The app says so on the first screen, and that **people understand you meanwhile**.

1. **Ears:** *pero / perro, caro / carro, ahora / ahorra*. Which one?
2. **The quick r first**, since it is the same place in the mouth: "pot o' tea" said fast is *para ti*. Many English speakers have it already, in *butter* the American way.
3. **Whisper *tr… tr…***, tongue loose, more and more air. No voice yet: that makes it easier. Then *tres, cuatro, otro*, then *dr*.
4. **Hold it:** *trrr*, then the voice on top.
5. **Between vowels:** *arroz, perro, correr*. **Then at the start:** *rojo, rápido, Roma*. Then the line: *El perro rojo corre rápido.*
6. **Tongue counter** (if step 2 of the work below succeeds): their own recording as a row of beats: one for a quick r, two or more for rr. No score, no "wrong"; "one tap: that's *pero*. Two or more make *perro*." If the count
   isn't sure, it says nothing and plays both recordings.

Some native speakers never roll it, and nobody needs it to be understood in a sentence. Don't make anyone feel they failed.

## What each sound can be checked with
| Sounds | Check | State |
|---|---|---|
| vowels, d, b, g, j, ll, ñ, l, z in Spain | the coach's recogniser: did it hear the sound, or the English one? | exists; measure per sound how often it is right before showing a verdict |
| rr against r | count the closures | to be built |
| p, t, k without a puff | length of the breath after the sound, in ms | to be tried |
| stress (*hablo, habló*) | which beat is longest, loudest, highest | to be tried |
| silent h | the recogniser hears an h | exists |
| words that run together | none; hear yourself | |

**The rule for every check:** a verdict only where it is right at least 9 times in 10 on real people. Below that, "hear yourself" and no verdict. A learner who did it well and is told it was wrong stops trusting the app.

## Order of work
1. **A clearer Latin American voice.** Try a Mexican voice from Piper, the family Spain's voice comes from. Check its licence for use in a paid app. Measure single words the way item 2 above was
   measured, make ten sample files, and let the owner listen. If none is good enough, sound practice uses words cut from whole sentences.
   **Done, 1 Jan 2027: today's two voices stay** (*Which voice for single words*, below).
2. **The tongue counter as an experiment,** without a screen: closures with a real release, on computer voices, on open recordings of many real speakers (candidates: Mozilla Common Voice, and the Latin American
   Spanish sets on OpenSLR; check each licence), and on the owner's recordings. Report how often it is right. Under 9 in 10: leave it out and go on.
3. **The page with rr only**, all five parts, on a phone. The owner tries it for three days before anything else is built.
4. **The other 14 sounds**, in the order of `after`. The mouth: one drawing with a movable tongue, reused for all.
5. **Links** from the coach and from the end of a unit; sounds that come back like cards.
6. **Japanese**, together with the Japanese chat: about ten, such as *tsu*, *fu*, the Japanese r, long vowels, small っ, ん, the silent *u* in *desu*.

## Which voice for single words (step 1, measured 31 Dec 2026)
**Decided on 1 Jan 2027: today's voices stay.** The owner listened: today's man sounds more Latin American than the man of Spain with Latin American sounds, and left the choice to us. The
score below is about being clear, not about the accent; and today's voices seem to roll their rr, where the voices of Spain may not (item 3 above).
**Changed instead** (`tts_kokoro.py`, `slowed`): a word alone is said at normal speed and the recording slowed down. At lesson speed the woman went from 72 to 84 of 130, the man from 74 to 85.
That is a modest gain. **For the Sounds page, cut words from sentences** where there is one (28 of 35 below), and try that on more words first.

Whisper small wrote down single words of the course, each voice through the app's own code. A word counts if it sounds the same in Latin America (accents, *b/v*, *s/z* and figures don't
matter). The first measurement's word list and rules weren't kept, so its 23 and 11 of 46 can't be compared with these. "Lesson" is speed 0.8.

| Voice | Normal | Lesson | May a paid app use it? |
|---|---|---|---|
| Man of Spain's voice (Sharvard), given Latin American sounds | 105 of 130 | 101 of 130 | yes, with credit (CC BY 3.0; base voice CC BY 4.0) |
| `es_ES-carlfm-medium`, given Latin American sounds | 91 of 130 | 91 of 130 | yes (public domain; base voice CC0) |
| Today's woman (`ef_dora`) | 90 of 130 | 72 of 130 | yes (Apache 2.0) |
| Today's man (`em_alex`) | 84 of 130 | 74 of 130 | yes (Apache 2.0) |
| Woman of Spain's voice (Sharvard), given Latin American sounds | 34 of 46 | 35 of 46 | as the man |
| `es_MX-claude-high`, Mexico | 32 of 46 | 27 of 46 | unclear: labelled Apache 2.0, base voice not documented |
| `es_AR-daniela-high`, Argentina | 18 of 46 | 22 of 46 | no: built on lessac, research use only |
| `es_ES-davefx-medium`, given Latin American sounds | 19 of 46 | 16 of 46 | yes (CC0) |
| `es_MX-ald-medium`, Mexico | 5 of 46 | 5 of 46 | doubtful: the uploader may not hold the rights |

- **Licences:** [Piper's page on commercial use](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md) and the model cards, read on 31 Dec 2026. Not legal advice.
  The base voice of Sharvard is Hi-Fi TTS (CC BY 4.0), which asks for credit too; the privacy page names both.
- **"Given Latin American sounds"** is `tts_lang="es-419"` with the voice of Spain: it says *grasias* (the sound recogniser heard θ once in 12 sentences). The speaker is still from Spain.
  The model file is the one the app already downloads.
- **Words cut from course sentences** (35 of the first 46 words have one), the man, lesson speed: 28 of 35, against 22 for the same words said alone and 31 for the Sharvard man. It only works when the cut is lined up
  sound by sound (the coach's model); with Whisper's word times it was 15 of 35. Cut from one fixed sentence it failed.
- **Chatterbox for Latin America** (MIT): 10 of 19, with made-up words after the real one and a crash on *es*. Not usable as it is.
- **Voices from Colombia and Peru (1 Jan 2027; picked: Colombia; not in the app until the owner has reviewed them).** No ready-made voice from Colombia, Peru or Chile that we found may be used in a paid app
  (the MMS ones are CC BY-NC). So: Qwen3-TTS 0.6B (Apache 2.0) speaking like a volunteer from Google's recordings ([Colombia](https://www.openslr.org/72/), [Peru](https://www.openslr.org/73/); both CC BY-SA 4.0,
  read at the source: paid use allowed, with credit; whether share-alike reaches the audio we make is unsettled). Six speakers tried per country.

  | Voice | 12 course sentences | 12 single words |
  |---|---|---|
  | Colombia, woman 610 and man 9334 | 12 and 12 | 12 and 12 |
  | Peru, woman 02121 and man 01208 | 12 and 12 | 12 and 11 |
  | Today's woman and man | 11 and 11 | 7 and 8 |

  Small numbers, normal speed, and chosen as the best of six. **The recording the voice copies must end in half a second of silence and its text in a full stop**; without that its last sound leaks into the next line
  ("te cantar") and the voice often runs on. Still cap the length of each line, try again when it runs on, and check every line with Whisper. About 7 s of work per second of speech on two cores, so the
  2,150 Spanish texts have to be made ahead. Kai's live voice would stay as it is. Lesson speed: slow the recording down (`slowed`).
- **Not known:** how the slowed-down words sound to a person. Samples and scripts are in the project's files, `sounds-voice/`, not in the repository.

## Don't
- Don't give a score for the accent, and don't compare with a "native".
- Don't write "checked by a native speaker" until one has.
- Don't store recordings. They are checked and thrown away, like today.
- Don't use sound from films, shows or other apps.
- Don't loosen the coach to make a test pass.

Everything else about how to work, and what to run before each commit, is in `HANDOFF.md`.
