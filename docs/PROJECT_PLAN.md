# LanguageMaster — Project Plan

*A free, evidence-based, voice-first AI "language buddy" for the web — accessible
to everyone, funded by donations and light advertising.*

Status: **Phase 1 built (mock mode verified end to end); parts of Phases 2–4
pulled forward** — see the ✅ / 🟡 / ⬜ markers in §8. This document is the
founding scope for the project. It captures (1) what actually works in language learning, (2) what the
current AI-tutor market gets right and wrong, (3) the product vision, (4) a
concrete MVP, an **open-source, self-hostable architecture with near-zero
marginal cost**, and a **sustainability model**, and (5) a feature roadmap.

> **Decisions locked with the product owner:**
> - **Real product, MVP-first**, designed to grow.
> - **Web app** (voice + chat), no install.
> - **Languages:** launch with **Spanish**, and implement **Japanese** as a
>   differentiator. Architecture stays **language-agnostic**.
> - **Backend:** **Python**.
> - **Mission:** **free and accessible to all**, funded by **donations +
>   (non-intrusive) advertising** — *not* per-user subscriptions.
> - **Model layer:** **open-source, self-hosted models — not paid per-token APIs
>   (no Claude/OpenAI as the default)** — so marginal cost per user trends to ~0.
> - Explanations pitched for **"some coding experience."**

---

## 1. What actually works in language learning

The research literature and the lived experience of successful self-learners
point to the same conclusion, and it is *not* what most popular apps optimize
for. Five things drive real acquisition:

### 1.1 Comprehensible input (necessary, but not sufficient)
- **Krashen's Input Hypothesis**: we acquire language by understanding messages
  slightly above our current level ("i+1"). This is the engine behind the
  comprehensible-input (CI) movement — e.g. *Dreaming Spanish* and "calibrated
  listening input," which learners genuinely **enjoy** and stick with.
- **Caveat from the critics**: input *alone* is slow and leaves gaps in accuracy
  and the ability to *produce* language. Pure-input learners often understand far
  more than they can say. Input is the foundation, not the whole house.
- **Takeaway**: speak to the learner at a level they can *mostly* understand, and
  make harder input understandable in context (rephrase, simplify on demand).

### 1.2 Output + interaction (the part most apps skip)
- **Swain's Output Hypothesis**: producing language ("pushed output") forces
  deeper processing than comprehension alone — you notice the gaps.
- **Long's Interaction Hypothesis**: acquisition accelerates when you *negotiate
  meaning* — clarify, get reformulated, ask "what do you mean?".
- This is exactly what a **conversation partner** provides and a flashcard app
  cannot. It's the biggest reason a talking buddy beats Duolingo for speaking.

### 1.3 Spaced repetition & retrieval practice (durable vocabulary)
- The **spacing effect** and **testing/retrieval effect** are among the most
  robust findings in cognitive science.
- Use **FSRS** (Free Spaced Repetition Scheduler) — open-source, data-driven,
  hits a target retention with fewer reviews than the old **SM-2** most apps use.
- **Takeaway**: vocabulary met *in the learner's own conversations* flows
  automatically into a personalized FSRS queue. Ties the fun part (talking) to
  the durable part (retention) — weakly done by competitors.

### 1.4 Corrective feedback (helps — if done right)
- Meta-analytic evidence supports correction, but **type and timing matter**:
  **recasts** (implicit reformulation) keep flow but are easy to miss; **prompts/
  explicit correction** produce stronger "noticing" but interrupt; over-correcting
  raises anxiety.
- **Takeaway**: correct *gently in-flow* (a quick recast), then surface a concise
  batched "what to review" summary after the turn/session — and feed errors into
  the review system.

### 1.5 Pronunciation training (intelligibility, not a native accent)
- What works: **shadowing**, **high-variability input**, **perception training**,
  **minimal pairs**, **phoneme-level feedback**.
- The evidence-based goal is **intelligibility and confidence**, not a flawless
  accent. Chasing "no accent" is demotivating and largely unnecessary.

### 1.6 Motivation, anxiety, and the plateau
- **Affective filter / foreign-language anxiety** suppresses acquisition and,
  crucially, *speaking*. Many learners read/listen well above their speaking
  level purely because speaking to a human is scary.
- **A patient AI partner is a real advantage**: no judgment, infinite patience,
  available anytime → higher **willingness to communicate**, often the real
  bottleneck.
- **The intermediate plateau** comes from running out of rich, level-appropriate
  input and real use. The fix is more compelling input + more real interaction at
  the edge of ability — the buddy's job.

---

## 2. What people enjoy — and why they quit

### 2.1 Why people churn from Duolingo & gamified apps
- The mechanics (streaks, XP, leaderboards) are tuned to **engagement, not
  proficiency**: great at *getting you in the door and keeping you coming back* —
  "not the same thing as getting you to fluency."
- **Streaks flip from motivator to obligation**; when one breaks, users lose the
  habit and **quit all at once**.
- A real **gap between in-app progress and real-world comprehension**; speaking,
  listening, and pronunciation are barely addressed.

### 2.2 What learners enjoy and stick with
- **Comprehensible, compelling input** (shows, stories, podcasts).
- **Real conversation** about what they care about (relevance + autonomy).
- **Visible, honest progress** toward a goal they chose.
- **Low-pressure practice** that builds confidence to speak with humans.

### 2.3 Design principle
> Build for **proficiency + intrinsic motivation**; let engagement be a
> *byproduct*. Supportive habit scaffolding (a daily conversation prompt, gentle
> nudges, a progress journal) — **never streak-guilt**.

---

## 3. The competitive landscape (2026) and the opening

| Product | Core modality | Strengths | Gaps |
|---|---|---|---|
| **Langua** | Real-time voice | Best cloned voices, conversation history, adaptive vocab | Premium price (~$20–30/mo); fewer languages |
| **Speak** | Voice + lessons | Polished, beginner structure | Narrow language set; lesson-led |
| **TalkPal** | Voice + text | Cheap (~$6/mo), many languages, roleplay | **Shallow pronunciation feedback** |
| **Praktika / Loora / Quazel / Univerbal / Jumpspeak** | Voice / roleplay | Avatars, conversation reps | Repetitive convos; thin memory; variable corrections |
| **ELSA** | Pronunciation | Strong phoneme scoring | **English only**; not conversational |
| **Duolingo Max** | Gamified + AI | Reach; Roleplay, Video Call | Gamification-first; shallow speaking |

**Table-stakes:** live voice, roleplay, in-line corrections, many languages.

**Recurring gaps (the opening):**
1. **Shallow memory** of the learner → generic, repetitive conversations.
2. **Conversation and retention are disconnected** — few turn *your own* talks
   into a personalized spaced-review system.
3. **No real progression / honest proficiency measurement.**
4. **Pronunciation feedback is usually shallow** (ELSA excepted — English-only).
5. **Media/immersion isn't integrated.**

**LanguageMaster's thesis:** do the *synthesis* well — genuine, level-adapted
conversation **+** deep memory **+** automatic spaced review from your own talks
**+** real pronunciation coaching **+** honest progress — **free, accessible to
all, and language-agnostic** (Spanish first, Japanese as a differentiator). The
moat is doing the whole loop well *and* making it free.

---

## 4. Product vision

**A patient language partner you can talk to anytime — about your day, your
hobbies, the show you're watching, or a topic you want to master — that quietly
does the pedagogy in the background, and is free for everyone.**

### The core loop
1. **You talk** (voice or text) about something real, in your target language.
2. **It adapts** to your level ("i+1"), simplifying on demand.
3. **It interacts** — follow-ups, negotiation of meaning, gentle in-flow recasts.
4. **It captures** — new words and recurring mistakes, from the real conversation.
5. **It reviews** — those become **personalized FSRS flashcards**; a quick daily
   review reinforces exactly what *you* struggled with.
6. **It coaches pronunciation** — phoneme/word feedback + shadowing (Phase 2).
7. **It remembers** — goals, interests, history, progress.

### Design principles
- **Input + output + review, fused into one loop.**
- **Correct kindly in flow; teach in summary.**
- **Measure proficiency, not streaks.**
- **Lower the affective filter** — warm, patient, judgment-free.
- **Compelling and personal** — talk about what the learner cares about.
- **Free and accessible** — near-zero marginal cost via open, self-hosted models;
  donations + light ads, not paywalls.
- **Language-agnostic** — Spanish first, Japanese as the differentiator.

---

## 5. The MVP — the smallest thing that delivers the magic

**Goal:** a learner has a natural, level-appropriate spoken conversation in the
browser, sees a live transcript, gets gentle corrections, and has new
words/mistakes turn into a spaced-review deck — and the buddy remembers them.

### In scope (MVP)
- **Web app**, voice + text, desktop & mobile browsers, no install.
- **Spanish first**; **Japanese** brought up in parallel as the differentiator
  (validates the language-agnostic design + script/pronunciation features).
- **Voice conversation** via a streaming **pipeline** (mic → STT → LLM → TTS →
  playback) with a **live transcript**.
- **Level adaptation** (short onboarding + ongoing estimate; CEFR for ES, JLPT
  for JA).
- **Gentle in-flow correction** + an **end-of-turn/session review summary**.
- **Personalized review**: captured words/mistakes → **FSRS** queue + a simple
  daily review screen.
- **Learner memory/profile**: goals, interests, level, recurring errors, history.
- **Starters**: free chat + a few roleplay scenarios.
- **Japanese essentials from day one**: furigana, romaji toggle, kana/kanji input.

### Deferred (post-MVP)
- Phoneme-level **pronunciation scoring** (Phase 2).
- **Media import / CI content engine** (Phase 3).
- More languages **live** (architecture is ready; we QA one+JA first).
- Native **mobile apps**, social features, full curriculum tree.

---

## 6. Architecture — open-source, self-hostable, near-zero marginal cost

The whole system is a conversation loop around four parts. Two design choices
make it **free-to-all sustainable**: (a) a **pipeline** of **open models we host
or run on-device** (no per-token API meter), and (b) pushing compute **to the
browser** wherever the device can handle it.

### 6.1 The voice loop (the heart of it)
There is no single "talk-to-it" model that also gives us the *text* a teacher
needs, so we assemble the loop — the **pipeline** approach:

```
🎙  Browser mic
      │ (stream audio over WebSocket)
      ▼
 ① Speech-to-Text (STT)  ──►  text of what the learner said (+ timestamps)
      ▼
 ② LLM (the "brain")     ──►  the buddy's reply text  +  structured data
      │                        (corrections, new-vocab list) as JSON
      ▼
 ③ Text-to-Speech (TTS)  ──►  natural audio of the reply
      ▼
 🔊 Browser playback  + live transcript on screen
```

- **Why a pipeline, not a black-box speech-to-speech model?** The pipeline exposes
  **text** at every step — exactly what a *teacher* needs (transcripts,
  corrections, pronunciation scoring, vocab capture).
- **Latency target:** ~500–700 ms end-of-speech → start-of-reply, via streaming at
  each stage (start TTS on the LLM's first tokens).

### 6.2 Recommended open-source components

| Layer | Recommendation (MVP) | Why (Spanish **and** Japanese) | Notes / alternatives |
|---|---|---|---|
| **Frontend** | **Next.js / React**, Web Audio API, WebSocket; **WebGPU/transformers.js** for on-device offload | Cross-platform, no install; on-device models cut server cost to ~0 on capable devices | SvelteKit |
| **Backend** | **Python + FastAPI** | Best AI ecosystem; async + WebSockets | — |
| **LLM (brain)** | **Qwen3** (8B → 14B/30B as budget allows), Apache-2.0, self-hosted via **vLLM** | Top open multilingual model; **strong Japanese/CJK** *and* Spanish; permissive license | Route JA to a JP-specialized model (**ELYZA**, **Swallow**, **CALM3**) for extra quality; **Gemma 3**, **Llama 4**, **Mistral Small** as alternates |
| **STT** | **faster-whisper** (Whisper large-v3 / distil), self-hosted; streaming | Strong ES & JA, word timestamps, handles **learner accents** | Browser Whisper (transformers.js) for on-device; Moonshine for tiny/fast |
| **TTS** | **Kokoro** (82M, ~4GB VRAM, fast) or **MeloTTS** (**CPU-only viable**) for cheap; **CosyVoice 2** (~150 ms streaming) for low latency | All speak **JA + ES**; speed control for slow learner speech | Fish Speech (JA-strong). **Avoid XTTS** (Coqui shut down) |
| **Pronunciation (Phase 2)** | Open **GOP / wav2vec2 phoneme** scoring; forced alignment (MFA) | Phoneme-level feedback with **no paid API**; enables JA pitch-accent work | — |
| **Database** | **PostgreSQL** (+ **pgvector** later) | Users, profile/memory, conversations, vocab + FSRS state | — |
| **Review scheduler** | **FSRS** (open-source) | Fewer reviews for target retention; pure logic, zero model cost | not SM-2 |
| **Serving / infra** | **vLLM** on a rented GPU (RunPod/Vast/Lambda); autoscale | Efficient batching → one GPU serves many concurrent users | Ollama for local/dev |

### 6.3 How the LLM is used (the pedagogy lives here)
- **System prompt = teacher's brief + learner profile** (persona, target language,
  CEFR/JLPT level, goals, interests, recurring-mistake digest). Kept **stable** so
  the bulk of each request is reusable (prefix caching in vLLM keeps it cheap).
- **Structured output (JSON)**: alongside the spoken reply, the model returns
  `corrections[]` (said → corrected → one-line why), `new_vocab[]` (word, meaning,
  source sentence), and an updated `level_estimate`. The app renders these and
  feeds vocab/errors into FSRS. (Use constrained/grammar-guided decoding — e.g.
  Outlines/JSON-schema — so smaller open models reliably emit valid JSON.)
- **Level adaptation** is instruction-driven (speak at "i+1," simplify on request,
  keep the learner in the language).
- **Memory** is app-managed: after each session the model summarizes what
  happened and updates the learner-profile row, loaded next time.
- **Language routing**: pick the model/voice/STT config per target language
  (e.g. Qwen3 or a JP-specialized model + a JA voice for Japanese).

### 6.4 Cost model — amortized infrastructure, not per-user tokens
The whole point of self-hosting: **cost is a shared, fixed GPU bill, not a
per-sentence meter.**

- A single **~24 GB GPU** (RTX 4090 / L4 / A10 class, roughly **$0.30–0.50/hr
  on-demand**, less on spot ≈ **$250–400/mo**) running vLLM can serve a quantized
  Qwen3-8B/14B to **dozens of concurrent conversations**; Whisper + Kokoro share
  it or a cheaper/CPU box.
- That puts **marginal cost per active user at roughly cents/month** (vs.
  **$10–30/mo** on paid APIs) — and **on-device** (WebGPU) users cost ~nothing.
- **So a genuinely useful free tier is affordable.** The fixed GPU bill is what
  donations + light ads + grants cover (see §7).

> ⚠️ All figures here (GPU rates, VRAM, model sizes) are indicative (2026
> provider/model comparisons; see Sources) — **benchmark the specific models and
> verify current GPU pricing** before committing. Self-hosting trades per-token
> cost for **ops work** (uptime, scaling, model updates) — a real, deliberate
> tradeoff.

---

## 7. Funding & sustainability ("accessible to all")

The near-zero marginal cost above is what makes free-for-everyone realistic. The
**fixed infrastructure** is covered by:

- **Donations (primary):** open-source the project, then **GitHub Sponsors /
  Open Collective** (transparent, grant-friendly) / Ko-fi / Stripe, plus a
  tasteful **Wikipedia-style "support us"** banner on non-learning screens.
- **Grants & credits:** being free, open, and accessibility-focused unlocks
  **education/accessibility grants**, **nonprofit cloud credits** (AWS/Google/
  Azure nonprofit programs), and community compute grants (e.g. Hugging Face).
- **Light, non-intrusive advertising:** **never inside a conversation** (it would
  wreck the calm, low-anxiety ethos). Ads/affiliate live only on **dashboard,
  review, and landing screens** — language schools, textbooks, tutoring (iTalki),
  travel — plus optional "sponsored lesson of the week."
- **Optional supporter perks (don't paywall learning):** donors get premium/cloned
  voices, higher fair-use limits, and an ad-free experience. Core learning stays
  free for everyone.

**Cost-control levers (designed in from day one):** push compute on-device where
possible; cap reply length (also better pedagogy); cache TTS for common phrases;
quantized models; spot GPUs + autoscaling; fair-use daily limits on the free tier.

---

## 8. Feature roadmap

Legend: ✅ built · 🟡 partly built · ⬜ not started.

### Phase 1 — MVP: the core conversation loop (see §5) ✅
✅ Voice conversation, transcript, gentle correction + review summary, FSRS review
from your own talks, learner memory, **Spanish + Japanese**, JA script UI
(furigana/romaji/kana input). ✅ Also built: a placement test, six
task-based roleplays with live missions, level suggestions.
✅ Running on real local models (Qwen3 / Whisper / Kokoro), latency tuned
(docs/REAL_MODELS.md). ✅ Accounts (guest-first, optional username + password,
recovery code, no email) and a one-server Docker deploy with HTTPS (docs/DEPLOY.md).

### Phase 1.5 — A free course anyone can start today 🟡
The free core is curated content plus deterministic exercises plus cached audio:
no per-learner model cost, so it can serve many learners from a small server.
The AI conversation partner becomes the premium tier once people use the app.
- ✅ **Learn path**: kana course (hiragana + katakana, 17 sets with memory aids),
  A1–A2 units (Spanish 18, Japanese 14 with 54 kanji and furigana), five lessons per unit, six exercise types,
  kind answer checking (accents, long vowels, particles, kana/kanji/romaji input),
  lesson progress, words flow into the FSRS deck, a Today plan, cached course audio.
- ✅ Units to A2 in both languages, each proofread by a second pass; content tests
  for kanji order, readings, duplicates and answerable exercises.
- ⬜ Verb-conjugation trainers, checkpoints, B1 units, a native-speaker review.
- ⬜ Better review (audio-first and typed recall), listening lessons, a free
  graded-reader library, dedicated kanji practice (N5–N4), offline/PWA.

### Phase 2 — Pronunciation & smarter feedback
- 🟡 **Pronunciation coach**: open phoneme/word scoring (GOP/wav2vec2), framed around
  intelligibility; **Japanese pitch-accent** visualization. *(Built: Spanish sound-level
  coaching with an int8 wav2vec2 phoneme recognizer plus word-level Whisper checks;
  Japanese beat-level checks (long vowels, っ, ん) via Whisper. Not built: pitch accent;
  phoneme-level Japanese, since the recognizer misheard native Japanese.)*
- 🟡 **Shadowing mode** and **minimal-pair drills** for your weak sounds. *(Built: listen
  (normal/slow) → repeat → feedback, sound drills per issue, weak sounds tracked over
  attempts, and "Practise saying this" on any Kai message.)*
- 🟡 Error-type analytics over time → deliberate practice woven into conversation.
  *(Built: recurring errors ≥2× are fed into Kai's prompt and shown on /progress.)*

### Phase 3 — Comprehensible input & media (high enjoyment payoff)
- ✅ **CI content engine**: the model generates **graded stories/dialogues** at your
  level on topics you choose.
- 🟡 **"Talk about my show / this article"**: *(built for pasted text, with
  tap-to-gloss, quiz and "Discuss it with Kai"; links/URL import not yet)* paste a link/text or pick from a
  library; the buddy teaches key vocab at your level, then discusses it with you.
- 🟡 **Listening mode** with click-to-explain. *(Per-paragraph audio in the
  reader. Listen plays what you have met without text and explains a line when asked.)*

### Phase 4 — Progression, goals & honest motivation
- 🟡 **CEFR (ES) / JLPT (JA) proficiency tracking** + a **language journal** of
  conversations and milestones. *(Built: CEFR level timeline, session journal,
  activity calendar, recall rate. JLPT mapping not yet.)*
- ⬜ **Goal paths** (travel, work, exams like DELE/JLPT, "talk to family").
- 🟡 **Supportive habit system**: *(daily topic built; nudges not)* daily conversation prompt + gentle nudges —
  explicitly *not* punitive streaks.

### Phase 5 — Scale & reach
- **More languages live** (architecture ready; prioritize by tooling + demand).
- **Native mobile apps**; offline review.
- **Optional realtime speech-to-speech** mode for casual free chat.
- Light **social/accountability**; optional human-tutor hand-off.

### Standout differentiators (being built in, not optional)
- **Conversation → personalized FSRS** (Phase 1) — your dialogue becomes your deck.
- **Deep persistent learner memory** (Phase 1).
- **Bring-your-own-media discussion** (Phase 3).
- **Real pronunciation coaching inside conversation, in any language** (Phase 2).
- **Honest proficiency tracking** (Phase 4).

---

## 9. Key decisions & risks

### Confirmed
- Languages: **Spanish first + Japanese differentiator**, language-agnostic core.
- Backend: **Python (FastAPI)**.
- Model layer: **open-source, self-hosted (no paid per-token API as default)**.
- Funding: **donations + light ads + grants**, free for all.
- First build target: **voice-loop spike** (mic → STT → LLM → TTS → playback).

### Open / to validate
- Exact LLM pick (Qwen3 size; whether to add a JP-specialized model) — benchmark
  on real tutoring + JSON-correction tasks.
- Exact TTS pick (Kokoro vs MeloTTS vs CosyVoice 2) — judge on JA/ES naturalness +
  latency + hardware.
- Bootstrap path: local/Ollama for the spike → one rented GPU **or** a free
  inference tier (Groq/Gemini Flash/OpenRouter) to launch → self-hosted at scale.

### Risks & mitigations
- **Latency** → stream every stage; start TTS on first tokens; measure budget.
- **Open-model quality < frontier** → fine for conversation/correction at
  Qwen3-14B/30B; optional paid-API *donor-tier* quality boost/fallback.
- **Ops burden** of self-hosting → start on managed GPU hosts; autoscale; spot.
- **Japanese complexity** (scripts, pitch accent) → furigana/romaji UI; JA model
  routing; pronunciation in Phase 2.
- **Ad UX risk** → ads off the conversation surface; donations primary.
- **Proving real learning** → instrument CEFR/JLPT progress + retention early.
- **Privacy** (voice recording) → clear consent, retention controls, delete option.

---

## 10. Immediate next steps
1. Scaffold the repo: `frontend/` (Next.js), `backend/` (FastAPI), `docs/`,
   plus a SessionStart hook so tests/lint run in web sessions.
2. Build the **voice-loop spike fully locally / open-source**: **Ollama (Qwen3-8B)
   + faster-whisper + Kokoro/MeloTTS**, mic → STT → LLM → TTS → playback. Measure
   latency. Zero API spend.
3. Add the live transcript UI + structured correction/vocab capture.
4. Add the FSRS review screen and learner profile/memory + onboarding level check.
5. Bring up **Spanish and Japanese** through the same pipeline (prove the
   language-agnostic design + JA script UI).
6. Stand up a small self-hosted (or free-tier) deployment; dogfood daily; iterate.
7. Set up the open-source repo + donations (GitHub Sponsors/Open Collective).

---

## Sources / further reading
Indicative figures (pricing, latency, model capabilities, market positioning) are
from 2026 provider/review sources below; **benchmark and verify before relying on
them.** Pedagogy claims reflect well-established SLA findings (Krashen, Swain,
Long, FSRS, corrective-feedback meta-analyses) and should be re-confirmed with
primary sources as we formalize the learning design.

- Best AI language speaking apps 2026 — https://www.talkio.ai/blog/best-ai-language-speaking-practice-apps-in-2026
- What's the best AI for language learning (2026) — https://languatalk.com/blog/whats-the-best-ai-for-language-learning/
- Why people quit Duolingo (analysis) — https://my-senpai.com/insights/why-people-quit-duolingo.html
- Duolingo alternatives for intermediate learners — https://www.clozemaster.com/blog/duolingo-alternative-for-intermediate-learners/
- Best open-source LLMs 2026 — https://www.bentoml.com/blog/navigating-the-world-of-open-source-large-language-models
- Best open-source self-hosted LLMs 2026 — https://huggingface.co/blog/daya-shankar/open-source-llm-models-to-run-locally
- Best open-source TTS 2026 — https://www.bentoml.com/blog/exploring-the-world-of-open-source-text-to-speech-models
- Best open-source STT 2026 (benchmarks) — https://northflank.com/blog/best-open-source-speech-to-text-stt-model-in-2026-benchmarks
- Real-time vs turn-based voice architecture (2026) — https://softcery.com/lab/ai-voice-agents-real-time-vs-turn-based-tts-stt-architecture
- AI voice agent cost/latency calculator (2026) — https://softcery.com/ai-voice-agents-calculator
