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
- temperature 0.2 for grading, glosses and placement (0.7 to 0.8 for chat and stories);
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

## Known limitations (still true)

- **8B-model grammar slips.** Kai occasionally makes a learner-level mistake
  ("¿Qué pasas…?", 「どんな遊びましたか」), echoes the learner's sentence as if it were
  its own, or picks odd story titles. These come from the model. A larger model fixes
  most of this but needs a GPU or more RAM; Qwen3-30B-A3B (a mixture-of-experts
  model, ~3B active) would be the next thing to try on a 32 GB CPU box.
- **Stories can contain mistakes.** A real A1 story (screenshot
  `docs/screenshots/real-04-read-ja-real.png`) said おいしいかったです, which
  should be おいしかったです. That's the same i-adjective error learners make, now
  in text meant to teach them. That story also wrote its quiz questions in Japanese,
  although A1–A2 questions should be in English. This is the most important quality
  gap: a proofreading pass (a second LLM call that checks the story) or a larger
  model before stories reach real learners.
- **Grading is good, not perfect.** The analysis can return a whole-sentence
  correction instead of pinpointing each error, and its vocabulary terms are not
  always in dictionary form (いきます instead of いく).
- **Errors in a later sentence can be missed.** In 「…えいがを みました。とても
  たのしいでした。」 the analysis missed たのしいでした (should be たのしかったです) in
  4/4 runs. The same error on its own is caught every time and labelled correctly.
  A worked example of this exact pattern didn't fix it. Analysing each sentence
  separately would, at the cost of more LLM time per turn on CPU; on a GPU that's cheap.
- **Speech-to-text errors can look like learner errors.** If Whisper picks the
  wrong kanji for a correct Japanese sentence, the analysis may "correct" it. Not
  yet seen in testing; worth watching with real learners.
- **On CPU, stories take 1–2 minutes** and feedback can trail a fast
  conversation by a minute or two. A GPU removes both.
- **Ollama wasn't tested here** (its model registry was unreachable from the test
  machine). It runs the same llama.cpp engine; `OLLAMA_NUM_PARALLEL=2` is the
  equivalent setting.
- **The checks are automated proxies.** They catch regressions; they don't prove
  learning. Real learners and a teacher's review are the next step.

## Reproduce

```bash
# LLM: llama.cpp server with 2 slots (Q4_K_M, ~6 GB RAM)
llama-server -hf Qwen/Qwen3-8B-GGUF:Q4_K_M --alias qwen3:8b -np 2 -c 12288 -lm none --port 8080

cd backend
.venv/bin/pip install -e ".[local]"          # faster-whisper, kokoro-onnx, misaki[ja], pyopenjtalk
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
