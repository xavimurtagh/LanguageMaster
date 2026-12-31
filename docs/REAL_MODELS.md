# Running LanguageMaster on real models

Mock mode proves the plumbing. This document is what happened when the whole app
first ran on the real open-source stack: what broke, what we changed, and the
numbers before and after. Everything here was measured, mostly with
`backend/scripts/check_local_models.py`, which drives the app's own prompts and
parsers and scores the output.

## Test machine and stack

| | |
|---|---|
| Hardware | 4 vCPU, 15 GB RAM, **no GPU** (a modest cloud VM, about a mid-range laptop) |
| LLM | Qwen3-8B, Q4_K_M GGUF, served by llama.cpp `llama-server` with 2 slots |
| Speech-to-text | faster-whisper `small`, int8, CPU |
| Text-to-speech | Kokoro-82M v1.0 (ONNX), CPU |

A CPU-only box is the hardest case, which is why we tested on one. Raw speed on
this machine: the 8B model **reads** prompts at about 40 tokens/s and **writes** at
about 4 tokens/s. Kokoro speaks about 3–4× faster than real time; Whisper
transcribes a 3 s clip in about 1.5 s.

## Results

| What | First real run | After fixes |
|---|---|---|
| Kai's first spoken word, first turn (es / ja) | 49.5 s / 60.6 s | **4.8 s / 7.9 s** |
| …later turns, while earlier analyses are still running | 38–76 s | **5–13 s** |
| Greeting, first spoken word (es / ja) | 10.4 s / 27.2 s | **3–9 s / 7–11 s** |
| Tutor-quality checks (`--only llm`) | 19 / 26 | **26 / 26** (old checks), then 13 / 14 on the stricter conversation checks |
| Japanese speech intelligibility (Whisper round-trip) | 0.50–0.57 | **0.83–1.00** |
| Correct sentence → grammar analysis time | 37–52 s, with fake corrections | **5–6 s, clean** |
| LLM server memory | 11.4 GB (killed by the OS) | 5.9–6.7 GB |

The ranges are real variation between runs on a shared 4-core CPU. On a GPU, the
same model writes 15–25× faster (not measured here), so expect first words in
about 1–2 s and analyses within a few seconds.

## What we found, and what changed

### 1. Qwen3 "thinks" for a minute before every reply
Qwen3 runs a hidden reasoning phase by default. On CPU, Kai took **66–95 s** to
start a two-sentence reply; with reasoning off, **1.9–2.3 s**, and the reply was
just as good. The LLM client now adds Qwen3's `/no_think` switch automatically
(`LM_LLM_THINKING=true` turns reasoning back on). It works the same on llama.cpp,
Ollama and vLLM.

### 2. Japanese speech was unintelligible
Kokoro-onnx converts text to sounds with espeak-ng, which can't read Japanese: it
read every kanji aloud as "Chinese letter" and dropped vowels from kana. Whisper
heard *「エンチャイニーズやレト…」*. Kokoro's Japanese voices were trained on
sounds from misaki's converter, which needs a large dictionary download.
`app/providers/ja_phonemes.py` keeps misaki's exact kana→sound rules, takes word
readings from OpenJTalk (a dictionary built for Japanese TTS), and applies the
same reading corrections our furigana use (市場 → いちば, 日本 → にほん). Whisper
now transcribes Kai's Japanese back exactly (similarity 1.0). The one "miss",
市場 heard as 「1倍」, was pronounced correctly; Whisper just chose the wrong
kanji.

### 3. The reply queued behind the grammar analysis
Each turn starts a second LLM call (corrections, vocabulary, mission goals). It
was fired at the same moment as the reply, but llama.cpp, default Ollama and any
CPU box handle **one request at a time**, so the reply waited for the whole
analysis: about 48 s of silence. The analysis now starts as soon as the reply
*text* is complete, overlapping the speech. GPU servers that batch requests (vLLM)
can set `LM_ANALYSIS_PARALLEL=true`.

### 4. The app didn't listen while the analysis ran
The WebSocket loop waited for each turn's analysis before reading the learner's
next message. Now the turn is saved as soon as Kai has spoken, the app listens
straight away, and corrections and cards are filled in when the analysis lands.
If the learner leaves first, the analysis is still saved.

### 5. Analyses piled up and blocked the conversation
On a CPU an analysis takes 30–60 s, but a learner speaks every 10–15 s. With two
server slots, two analyses in flight filled both and Kai stalled again (48 s on
turn 3). The app now runs **at most one analysis at a time**
(`LM_ANALYSIS_CONCURRENCY`) and queues the rest, never dropping them. Give the LLM
server one more slot than that (`llama-server -np 2` / `OLLAMA_NUM_PARALLEL=2`), so
a conversation reply always finds a free slot. Feedback can lag a minute behind
a fast talker on CPU, but Kai never waits.

### 6. Grammar feedback was unreliable
At the server's default temperature the same sentence was graded differently on
each run ("yo sabo / la problema": caught once, missed once). The model also
"corrected" sentences into themselves ("fui → fui", *no error*), and it put words
the learner had used perfectly ("casa", "ayer") into their review deck. Fixes:
- temperature 0.2 for grading and glosses (0.7 to 0.8 for chat and stories);
- code drops no-op corrections, and whole-sentence corrections that only repeat the specific ones;
- code drops vocabulary the learner used correctly (it appears in what they said and no correction touches it);
- **two worked examples per language** in the analysis prompt, one with an error and one correct with empty lists.

On the six test sentences: from 2/6 correct to 6/6. Correct sentences now come back
in 5–6 s instead of 40 s, because the model writes less.

### 7. Lesson: small models copy examples, not rules
Twice, a clear rule in the prompt was ignored and a single worked example fixed it:
- **Spanish register:** asked for Latin American Spanish, Kai still said
  *¿Qué comprasteis?* (Spain-only *vosotros*) in **5/6** replies. Rewording the rule:
  4/6. Adding one example exchange (*"¿Qué película vieron?" (vieron, never visteis)*): **0/6**.
- **Japanese politeness:** at A1 the prompt asks for です/ます, yet Kai said
  「いいね！映画面白かった？」 in 2/6 replies. With an example: **0/6** (6/6 polite).

When the model ignores an instruction, we add an example before we add more words.

### 8. Memory invented facts about the learner
The end-of-session profile summary added an age the learner never mentioned
("Marta, 25") and struggles that never happened. Those would then be repeated to
Kai in every future session. The prompt now allows only stated facts and asks for a
quoted real mistake ("said 'yo jugo' for 'yo juego'"). A code guard also removes
any number that appears in neither the conversation nor the existing profile.

### 9. Smaller fixes
- **Readings match the furigana.** The model glossed 市場 as しじょう while the
  text above showed いちば. Gloss and flashcard readings now come from the same
  engine as the furigana.
- **Greetings stream** sentence by sentence like replies, instead of waiting for
  the whole greeting.
- **Parentheticals are shown but not spoken.** A Spanish voice reading an English
  hint (or a rephrase of its own question) sounded broken.
- **Japanese A1 stories** had English titles and kanji like 浜 and 貝; the reader
  prompt now asks for the title in the target language and mostly hiragana at
  A1–A2.
- **Timeouts:** adapting a pasted article takes about 2 minutes on CPU, so the LLM
  timeout went from 120 s to 300 s, and the Read page shows an elapsed-time
  counter with an honest note.
- **Memory:** llama.cpp kept the weights twice (memory-mapped file plus a CPU
  repack), 11.4 GB in total, until the OS killed it. Loading without mmap (`-lm none`)
  brings it to about 6 GB.
- **Japanese warm-up:** OpenJTalk now loads at startup, not during the learner's
  first Japanese sentence.

### 10. Stories are reviewed before a learner sees them
A real A1 story said おいしいかったです (should be おいしかったです), wrote its A1 quiz
in Japanese, and another was grammatical nonsense ("the fireworks were father,
grandfather and grandmother"). A text that teaches a mistake is worse than no text.
Every story and adapted text now passes four layers (`app/tutor/proofread.py`):

1. **Sense check.** The model translates the text into English, then judges the
   English. Asked directly, it called the fireworks story fine; translating first, it
   caught it 2/2 and passed sensible stories 4/4. A failing text is rewritten once
   with the problem as feedback. If it still fails, it is **never shown**: the learner
   is asked to try again. The translation is offered after the quiz ("check
   yourself").
2. **Rules for Japanese** (`app/tutor/ja_grammar.py`), using Sudachi's grammar tags:
   i-adjective past (おいしいかった, たのしいでした) and fixed particles for a closed list
   of predicates (好き/嫌い/上手/下手/欲しい/分かる take が; 乗る/会う take に). The model
   judged ねこを すきです correct and never proposed a fix, so rules do it. They
   leave look-alikes such as きれいでした, ほんを よみました and えきを あるきました alone
   (all covered by tests).
3. **LLM proofreader.** Shown a whole text, it fixed one error and stopped (missed
   1 of 2 Spanish errors 3/3), and it "fixed" correct Japanese in 2/3 runs. Now it
   gives a verdict on **every numbered sentence**, and each proposed fix must win an
   **A-or-B check** ("is A already correct?") before it is applied. Code also rejects
   fixes whose text isn't there, and edits too big to be a fix.
4. **Quiz language.** A1–A2 quizzes must be in English. Code detects the language,
   and a targeted call translates if needed. The model wrote A2 quizzes in Spanish
   in 2 of 2 fresh Spanish stories; both were translated.

Measured (`--only llm`, proofread group, Qwen3-8B on CPU):

| Case | Before | After |
|---|---|---|
| Spanish story with 2 seeded errors | 1 of 2 fixed (3/3 runs) | **2 of 2 fixed, 3/3** |
| Clean Spanish story (should not change) | untouched 3/3 | **untouched 3/3** |
| Japanese story, seeded adjective + particle errors | particle missed 3/3 | **both fixed, 3/3** (rules) |
| Clean Japanese story (should not change) | wrongly changed 2/3 | **untouched 3/3** |
| Fresh stories (2 Spanish A2, 2 Japanese A1) | – | 3 accepted; 1 nonsense Japanese story **caught and refused** after one rewrite |

Cost on CPU: the review adds about 20–60 s to a 60–120 s story, plus a second
draft when the first fails the sense check (one Japanese story in four). On a GPU
it adds a second or two. `LM_PROOFREAD_TEXTS=false` turns it off.

The rules also back up learner feedback: in Japanese turns, a rule-detected error
the model missed is added to the corrections. That fixes the たのしいでした miss below.

### 11. The pronunciation coach
Goal: show which words a listener would understand and which sounds got in the
way, with a short physical tip, not an "accent score".

**Spanish: sounds and words.** An open phoneme recognizer
(wav2vec2-xlsr-53-espeak-cv-ft, Apache-2.0, int8 ONNX, 355 MB, run on the
onnxruntime already installed for Kokoro, so no PyTorch) hears the sounds actually
produced, with no language model to "autocorrect" toward real words. The int8 and
full-precision models gave identical output, and it takes about 0.3 s per 3 s of speech.
Expected sounds come from a rule-based Latin American converter
(`app/pronunciation/es_g2p.py`) instead of espeak, whose Castilian θ and ʎ would
mark a good Latin American "s" or "y" as errors. An optimal weighted alignment treats
allophones and regional variants as correct (b/β, d/ð, ll/y, s/θ, j/h, e/ɛ). It also
treats tap and trill as the same r: the recognizer can't tell them apart, so the coach
doesn't claim to. Whisper separately says whether each word was understood.

**Japanese: beats.** On Japanese the recognizer misheard *native* speech (き as
dʒ/tʃ/ɕ, no っ, stray tone digits from other languages), and false alarms on correct
speech would be the worst failure. So Japanese uses Whisper's transcript, turned
into kana by the furigana engine and compared beat by beat. That catches long vowels,
っ and ん, the contrasts that change words (おばさん "aunt" vs おばあさん
"grandmother"). Whisper is unreliable on single words (きって came back as 言って
even from a native voice), so practice always uses sentences.

Measured with `--only pron` (Kokoro voices as speakers; American voices reading
through English pronunciation rules as "learners"):

| Speaker | Words judged clear | Runs with any issue |
|---|---|---|
| Native Spanish, 3 voices × 3 sentences | **81 / 81** | **0 / 9** |
| American-accented Spanish | 7 / 54 | 6 / 6 (r, vowel reduction, glides, silent h, ll) |
| Good Spanish with only an English r | 15 / 27 | 3 / 3, r flagged on every r-word |
| Native Japanese, 2 voices × 4 sentences | **24 / 24** | **0 / 8** |
| American-accented Japanese | 0 / 12 | 4 / 4 |
| Japanese with one long vowel or っ dropped | – | 3 / 5 caught |

Two early false alarms on native speech were fixed rather than tolerated. The
recognizer emitted a held consonant twice ("tʃ tʃ" in *mucho*), and Whisper wrote お
for the particle を (same sound). An assessment takes about 2 s on CPU. A real
browser microphone recording (Chromium fed the audio as a fake mic) went through
the whole page: `docs/screenshots/real-06-speak-es.png`, `real-07-speak-ja.png`.

### 12. One-word phrases (unit 1's speaking steps)
Asking for single words showed three faults that whole sentences had hidden:
- **The voice.** Lines opening on a vowel got a consonant in front: "hola" was heard as "vola" or "gola"
  by both recognizers, in every Spanish voice. The app now has the voice say "Bueno." first and cuts that
  off (`tts_kokoro.py`). `_VOICE_VERSION` in `course/api.py` retires the old cached audio.
- **The coach.** On two or three words the phoneme recognizer mishears native vowels and adds sounds at
  the edges. In phrases of up to three words, a word Whisper understood is now marked only for an English
  r, an l for ll, or a spoken h.
- **The install.** `av` 19 removed an option that faster-whisper 1.2 passes, so no recording could be
  opened. `av` is held below 19.

Every line a learner says in unit 1, by native voices with four different names (201 words): **191 clear,
10 "close", none "not understood"**. A strongly English-accented voice still gets corrected on most words.
These are synthetic voices; real learners come next (`LEARNER_TEST.md`).

### 13. The voices of Spain, and a woman and a man everywhere
Kokoro can't say Castilian *z/ce/ci*, so Spain uses Piper's `es_ES-sharvard-medium` (two speakers, 77 MB; Sharvard
corpus, University of Edinburgh, CC BY 3.0, credited on the privacy page). It runs on the onnxruntime we already have.
With the noise setting lowered to 0.2, on 26 short lines, the phoneme model heard θ **24 of 25 times from the man
and 16 of 25 from the woman**, so the man is the default. All of this is measured by machines; a person from Spain
should still judge it.

Story lines, each read by its own speaker and written down by Whisper: Spain **18 of 20** the same, Japanese **13 of 14**,
Latin America 11 of 16 (four of the five misses are only accents). The new men's voices on 26 ordinary course
lines: Latin American 20, Japanese 22; very short words alone ("vivir", すわります) are the weak spot.

## Known limitations (still true)

- **8B-model grammar slips.** Kai occasionally makes a learner-level mistake
  ("¿Qué pasas…?", 「どんな遊びましたか」), echoes the learner's sentence as if it were
  its own, or picks odd story titles. These come from the model. A larger model fixes
  most of this but needs a GPU or more RAM; Qwen3-30B-A3B (a mixture-of-experts
  model, ~3B active) would be the next thing to try on a 32 GB CPU box.
- **The proofreader still misses some errors.** A fresh Spanish story kept
  *se riían* (should be *se reían*) through review (screenshot
  `docs/screenshots/real-05-read-es-proofread.png`). Misspellings that aren't
  real words could be caught exactly by a Hunspell dictionary with conjugation rules.
  We tried `pyspellchecker`, but its Spanish list lacks ordinary verb forms (*quería*,
  *sentaron*), so it was dropped. Japanese rules cover only the listed patterns.
- **Qwen3-8B writes weak A1 Japanese stories.** One in four was nonsense even
  after a rewrite, and so was refused; accepted ones can be very short. A larger
  model would help most here.
- **Grading is good, not perfect.** The analysis can return a whole-sentence
  correction instead of pinpointing each error, and its vocabulary terms are not
  always in dictionary form (いきます instead of いく).
- **Errors in a later sentence can be missed** by the model's analysis (it missed
  たのしいでした after a correct sentence in 4/4 runs). For the patterns the Japanese
  rules know, the rules now add the correction. Other error types in later sentences
  can still slip through; analysing each sentence separately would catch more, at
  the cost of LLM time on CPU.
- **Speech-to-text errors can look like learner errors.** If Whisper picks the
  wrong kanji for a correct Japanese sentence, the analysis may "correct" it. Not
  yet seen in testing; worth watching with real learners.
- **On CPU, stories take 1–2 minutes** and feedback can trail a fast
  conversation by a minute or two. A GPU removes both.
- **Ollama wasn't tested here** (its model registry was unreachable from the test
  machine). It runs the same llama.cpp engine; `OLLAMA_NUM_PARALLEL=2` is the
  equivalent setting.
- **Pronunciation: Whisper fills in common words.** With the long vowel or っ removed
  from がっこう, Whisper still wrote 学校, so that error passed (2 of the 5 targeted
  Japanese cases). In intelligibility terms a listener would probably understand
  too, but timing errors in very common Japanese words can slip through. Japanese
  pitch accent isn't assessed at all.
- **Pronunciation was tested with synthetic speakers.** Kokoro voices stood in for
  learners; real learner recordings (children, other first languages, noisy rooms)
  are the next test. The Spanish tips assume English-speaking learners.
- **The checks are automated proxies.** They catch regressions; they don't prove
  learning. Real learners and a teacher's review are the next step.

- **Japanese single words that start with a vowel** often get a soft consonant in front (あお heard as "nao"). With Whisper
  as the listener, 18 such words were right 8 to 11 times, depending on the voice (4 tried). Other lead-ins and voice styles
  didn't solve it. Whisper mishears single words too, so this needs a human ear. It comes from the Kokoro model.
- **Japanese readings** (Dec 2026): `scripts/check_voice.py` compares what the voice reads with the furigana, for the course and
  the plan (3,773 texts, all the same now). It found 一万円 written in kana as いちまん円, a silent lone ノ, 丈夫, 章 and a few more.
  `--listen 40` also speaks some texts and has Whisper write them down.

## Reproduce

```bash
# LLM: llama.cpp server with 2 slots (Q4_K_M, ~6 GB RAM)
llama-server -hf Qwen/Qwen3-8B-GGUF:Q4_K_M --alias qwen3:8b -np 2 -c 12288 -lm none --port 8080

cd backend
.venv/bin/pip install -e ".[local]"          # faster-whisper, kokoro-onnx, pyopenjtalk-plus (".[speech]" is the same)
export LM_LLM_BASE_URL=http://localhost:8080/v1 LM_LLM_MODEL=qwen3:8b
export LM_KOKORO_MODEL_PATH=models/kokoro-v1.0.onnx LM_KOKORO_VOICES_PATH=models/voices-v1.0.bin

.venv/bin/python scripts/check_local_models.py --only speech,llm --out report.json
LM_PROVIDERS=local .venv/bin/uvicorn app.main:app --port 8000 &
.venv/bin/python scripts/check_local_models.py --only ws   # multi-turn voice conversation
```

Relevant settings (`LM_` environment variables, see `backend/app/config.py`):

| Setting | Default | Meaning |
|---|---|---|
| `LM_LLM_THINKING` | `false` | Let Qwen3 reason before answering (slow) |
| `LM_LLM_TIMEOUT_S` | `300` | Per-request LLM timeout |
| `LM_ANALYSIS_CONCURRENCY` | `1` | Analyses in flight app-wide; give the server this + 1 slots |
| `LM_ANALYSIS_PARALLEL` | `false` | Start the analysis together with the reply (batching GPU servers only) |
| `LM_PROOFREAD_TEXTS` | `true` | Review stories and adapted texts (sense, grammar, quiz language) before showing them |
