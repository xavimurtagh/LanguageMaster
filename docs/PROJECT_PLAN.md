# LanguageMaster — Project Plan

*An evidence-based, voice-first AI "language buddy" for the web.*

Status: **Planning / pre-build.** This document is the founding scope for the
project. It captures (1) what actually works in language learning, (2) what the
current AI-tutor market gets right and wrong, (3) the product vision, (4) a
concrete MVP, architecture, and cost model, and (5) a feature roadmap.

> Scoping decisions locked with the product owner:
> **Real product, MVP-first · Web app (voice + chat) · Language-agnostic
> architecture · explanations pitched for "some coding experience."**

---

## 1. What actually works in language learning

The research literature and the lived experience of successful self-learners
point to the same conclusion, and it is *not* what most popular apps optimize
for. Five things drive real acquisition:

### 1.1 Comprehensible input (necessary, but not sufficient)
- **Krashen's Input Hypothesis**: we acquire language by understanding messages
  slightly above our current level ("i+1"). This is the engine behind the
  comprehensible-input (CI) movement — e.g. *Dreaming Spanish* and "calibrated
  listening input," which learners genuinely **enjoy** and stick with because
  it feels like consuming content, not studying.
- **Caveat from the critics**: input *alone* is slow and tends to leave gaps in
  grammatical accuracy and the ability to *produce* language. Pure-input learners
  often understand far more than they can say. Input is the foundation, not the
  whole house.
- **Design takeaway**: the buddy must speak to the learner at a level they can
  *mostly* understand, and make harder input understandable in context (rephrase,
  simplify on demand) rather than dumping vocabulary lists.

### 1.2 Output + interaction (the part most apps skip)
- **Swain's Output Hypothesis**: producing language ("pushed output") forces
  deeper processing than comprehension alone — you notice the gaps in what you
  can say.
- **Long's Interaction Hypothesis**: acquisition is accelerated by *negotiating
  meaning* — asking "what do you mean?", being asked to clarify, getting
  reformulations mid-conversation.
- This is exactly what a **conversation partner** provides and what a flashcard
  app cannot. It is the single biggest reason a talking buddy can outperform
  Duolingo for real-world speaking ability.

### 1.3 Spaced repetition & retrieval practice (for durable vocabulary)
- The **spacing effect** and the **testing/retrieval effect** are among the most
  robust findings in cognitive science: actively recalling an item at expanding
  intervals beats re-reading.
- Modern scheduling has moved past the 1980s **SM-2** algorithm (still used by
  many apps) to **FSRS** (Free Spaced Repetition Scheduler) — an open-source,
  data-driven model (difficulty/stability/retrievability) that hits a target
  retention with materially fewer reviews. It's the default in modern Anki.
- **Design takeaway**: vocabulary the learner meets *in their own conversations*
  should flow automatically into a personalized FSRS review queue. This ties the
  fun part (talking) to the durable part (retention) — something competitors do
  weakly or not at all.

### 1.4 Corrective feedback (yes, it helps — if done right)
- Meta-analytic evidence supports error correction, but **type and timing
  matter**:
  - **Recasts** (implicitly reformulating what the learner said correctly) keep
    conversation flowing and are good for fluency, but are easy to miss.
  - **Prompts / explicit correction** (nudging the learner to self-repair, or
    briefly explaining the rule) produce stronger "noticing" and longer-term
    gains, but interrupt flow.
  - Over-correcting raises anxiety and kills willingness to speak.
- **Design takeaway**: correct *gently and in-flow* during conversation (a quick
  recast), then surface a concise, batched "here's what to review" summary
  *after* the turn or session — and feed those errors into the review system.

### 1.5 Pronunciation training (intelligibility, not a native accent)
- What works: **shadowing** (repeating audio in real time), **high-variability
  input** (many voices/contexts), **perception training** (training the ear to
  hear contrasts before producing them), **minimal pairs**, and **phoneme-level
  feedback**.
- The modern, evidence-based goal is **intelligibility and confidence**, not a
  flawless native accent. Chasing "no accent" is demotivating and largely
  unnecessary.
- **Design takeaway**: offer pronunciation feedback at the phoneme/word level
  (Phase 2), framed around being understood, plus shadowing and minimal-pair
  drills for sounds the learner struggles with.

### 1.6 Motivation, anxiety, and the plateau
- **Affective filter / foreign-language anxiety**: stress and fear of judgment
  suppress acquisition and, crucially, suppress *speaking*. Many learners can
  read/listen far above their speaking level purely because speaking to a human
  is scary.
- **A patient AI partner is a genuine advantage here**: no judgment, infinite
  patience, available at 2am — it raises **willingness to communicate**, which is
  often the real bottleneck.
- **The intermediate plateau** comes from running out of rich, level-appropriate
  input and real opportunities to use the language. The fix is more compelling
  input + more real interaction at the edge of ability — exactly the buddy's job.

---

## 2. What people enjoy — and why they quit

### 2.1 Why people churn from Duolingo & gamified apps
- The mechanics (streaks, XP, leaderboards, gems) are tuned to **engagement
  metrics, not proficiency**. As one critique puts it: the app is great at
  *getting you in the door and keeping you coming back* — which "is not the same
  thing as getting you to fluency."
- **Streaks flip from motivator to obligation.** Users report feeling guilt over
  a 30-day streak; when it finally breaks, they lose the streak *and* the habit,
  and tend to **quit all at once** rather than taper.
- There's a real **gap between in-app progress and real-world comprehension**;
  speaking, listening comprehension, and pronunciation are barely addressed.
- Net: people quit because after months they still **can't hold a conversation**,
  and the extrinsic rewards stop feeling meaningful.

### 2.2 What learners actually enjoy and stick with
- **Comprehensible, compelling input**: media-based learning (shows, podcasts,
  graded stories) — Dreaming Spanish-style — because it's *content*, not drills.
- **Real conversation** about things they care about (their hobbies, the show
  they're watching, their job) — relevance and autonomy drive intrinsic
  motivation.
- **Visible, honest progress** toward a goal they chose (travel, a CEFR level, a
  conversation with in-laws) — not arbitrary points.
- **Low-pressure practice** that builds confidence to eventually speak with
  humans.

### 2.3 The design principle that follows
> Build for **proficiency and intrinsic motivation**, and let engagement be a
> *byproduct* — not the target. Make the core loop (talking about things you
> care about, getting better at saying them) the reward. Use habit scaffolding
> that is **supportive, not punitive** (a daily conversation prompt, gentle
> nudges, a progress journal) rather than streak-guilt.

---

## 3. The competitive landscape (2026) and the opening

| Product | Core modality | Strengths | Weaknesses / gaps |
|---|---|---|---|
| **Langua / LanguaTalk** | Real-time voice convo | Best-in-class cloned native voices, permanent conversation history, adaptive vocab, optional grammar drills from your mistakes | Premium price (~$20–30/mo); fewer languages |
| **Speak** | Voice + structured lessons | Polished mobile UX, good for beginners, structured curriculum | Narrower language set (~15+); lesson-led more than free conversation |
| **TalkPal** | Voice + text chat | Best value (~$6/mo annual), many languages, debate/roleplay modes, grammar corrections | Less polished; **pronunciation feedback is shallow** |
| **Talkio AI** | Voice practice | 40+ languages, 134 dialects | Practice-tool feel; light on curriculum/progression |
| **Praktika / Loora / Quazel / Univerbal / Jumpspeak** | Voice convo / roleplay | Avatars, scenarios, conversation reps | Conversations can feel repetitive; thin learner memory; variable correction quality |
| **ELSA** | Pronunciation | Strong phoneme-level pronunciation scoring | **English only**; not a conversation partner |
| **Duolingo Max** | Gamified + AI add-ons | Massive reach, Roleplay & "Explain my answer", Video Call | Still gamification-first; speaking depth limited |

**What's now table-stakes:** live voice conversation, roleplay/scenarios,
in-conversation corrections, multi-language support.

**Recurring gaps across the field (the opening):**
1. **Shallow memory of the learner** — most don't deeply remember your goals,
   recurring mistakes, interests, and history, so conversations feel generic and
   repetitive.
2. **Conversation and retention are disconnected** — few turn *your own* dialogue
   into a personalized, spaced review system. Vocabulary you struggled with this
   morning rarely comes back tomorrow.
3. **No real curriculum/progression or honest proficiency measurement** —
   practice tools without a sense of "where am I and what's next."
4. **Pronunciation feedback is usually shallow** (ELSA is the exception, and it's
   English-only and not conversational).
5. **Comprehensible-input/media is rarely integrated** — you can't easily bring
   "the show I'm watching" or "this article" into the practice.

**LanguageMaster's thesis:** be the buddy that does the *synthesis* well —
genuine, level-adapted conversation **+** deep memory of you **+** automatic
spaced review built from your own talks **+** real pronunciation coaching **+**
honest progress — and make it **language-agnostic** so it can grow. None of the
individual pieces is novel; **doing them together, well, is the moat.**

---

## 4. Product vision

**LanguageMaster is a patient, knowledgeable language partner you can talk to
anytime — about your day, your hobbies, the show you're watching, or a topic you
want to master — that quietly does the pedagogy in the background.**

### The core loop
1. **You talk** (voice or text) about something real, in your target language.
2. **It adapts** to your level — speaking at "i+1," simplifying on demand, and
   keeping you in the language as much as you can handle.
3. **It interacts** — asks follow-ups, negotiates meaning, gently recasts errors
   so the conversation flows.
4. **It captures** — new words and your recurring mistakes are logged from the
   real conversation.
5. **It reviews** — those items become **personalized FSRS flashcards**; a quick
   daily review reinforces exactly what *you* struggled with.
6. **It coaches pronunciation** — phoneme/word feedback and shadowing on the
   sounds you find hard (Phase 2).
7. **It remembers** — your goals, interests, history, and progress, so every
   session builds on the last.

### Design principles
- **Input + output + review, all in one loop.** Don't make people choose between
  "fun conversation" and "real learning" — fuse them.
- **Correct kindly, in flow; teach in summary.** Never punish a sentence attempt.
- **Measure proficiency, not streaks.** Track real, CEFR-aligned progress; use
  supportive habit nudges, never guilt.
- **Lower the affective filter.** Be warm, patient, and judgment-free so people
  actually speak.
- **Compelling and personal.** Talk about what the learner cares about; pull in
  their media and goals.
- **Language-agnostic from the start**, with one well-supported launch language.

---

## 5. The MVP — the smallest thing that delivers the magic

**Goal:** a learner can have a natural, level-appropriate spoken conversation
with the buddy in the browser, see a live transcript, get gentle corrections,
and have new words/mistakes turn into a spaced-review deck — and the buddy
remembers them next time.

### In scope (MVP)
- **Web app**, voice + text, works on desktop and mobile browsers (no install).
- **One launch language** (architecture supports many — see decision in §8).
- **Voice conversation** via a streaming **pipeline**: mic → speech-to-text →
  Claude → text-to-speech → playback, with a **live transcript** shown.
- **Level adaptation**: a short onboarding + ongoing estimate keeps the buddy at
  the learner's level (CEFR-ish A1–C1 band).
- **Gentle in-flow correction** + an **end-of-turn/session "review card"** of
  fixes and new vocab.
- **Personalized review**: captured words/mistakes → **FSRS** flashcard queue;
  a simple daily review screen.
- **Learner memory/profile**: goals, interests, level, recurring errors, history
  — injected into the buddy so sessions build on each other.
- **A small set of starters**: free chat + a few roleplay scenarios (café, intro,
  travel) so users aren't staring at a blank page.

### Explicitly deferred (post-MVP)
- Phoneme-level **pronunciation scoring** (Phase 2 — high value, added once the
  core loop is solid).
- **Media import** ("discuss this article/clip") and a CI content engine.
- **Multiple languages live** at launch (the *architecture* is language-agnostic
  from day one; we only *populate/QA* one first).
- Native **mobile apps**, social features, and a full curriculum/lesson tree.

### What "done" looks like for the MVP
A daily user can hold 10–15 minutes of comfortable conversation, leaves with 5–10
review items pulled from that talk, comes back the next day to a 2-minute review
and a buddy that remembers what they talked about — and *feels* themselves
getting more fluent over a few weeks.

---

## 6. Architecture (pitched for "some coding experience")

The whole system is four moving parts around a conversation loop. Here's the
shape, with the *why* behind each choice.

### 6.1 The voice loop (the heart of it)
Because there is **no single Anthropic "talk-to-it" voice API**, we assemble the
loop from best-in-class parts — the **pipeline** approach:

```
🎙  Browser mic
      │ (stream audio over WebSocket)
      ▼
 ① Speech-to-Text (STT)  ──►  text of what the learner said (+ timestamps)
      ▼
 ② Claude (the "brain")  ──►  the buddy's reply text  +  structured data
      │                        (corrections, new-vocab list) via tool calls
      ▼
 ③ Text-to-Speech (TTS)  ──►  natural audio of the reply
      ▼
 🔊 Browser playback  + live transcript on screen
```

- **Why a pipeline, not a single "realtime" speech model?** The pipeline gives us
  the **text** at every step — which is exactly what a *teacher* needs: to show
  transcripts, highlight corrections, score pronunciation, and save vocab. A
  black-box speech-to-speech model is lower-latency but hides the text and the
  control we need for pedagogy. (We can revisit realtime later for casual "just
  chat" mode.)
- **Latency target:** ~500–700 ms from end-of-speech to start-of-reply is the
  realistic, human-acceptable budget for a pipeline; we hit it with streaming at
  each stage (start TTS as soon as Claude starts producing text).

### 6.2 Recommended components

| Layer | Recommendation (MVP) | Why | Alternatives |
|---|---|---|---|
| **Frontend** | **Next.js / React**, Web Audio API, WebSocket streaming | Cross-platform, no install, rich UI for transcripts & feedback; huge ecosystem | SvelteKit |
| **Backend** | **Python + FastAPI** | Best AI/ML ecosystem; async + WebSocket support; you'll be close to the LLM tooling | Node/TypeScript (fine if you prefer one language end-to-end) |
| **STT** | **Deepgram** streaming (≈ \$0.005/min) or **ElevenLabs Scribe v2 Realtime** (<150 ms) | Low-latency streaming, word timestamps, decent on **accented/non-native** speech (important — learners have accents) | Whisper (self/host or API), AssemblyAI, Azure |
| **LLM (brain)** | **Claude Sonnet 4.6** (`claude-sonnet-4-6`, \$3/\$15 per 1M, 1M context) | Best balance of quality, latency, and cost for the per-turn workhorse; strong at level-adaptation, gentle correction, and **structured output** | **Haiku 4.5** for cheap structured jobs (card generation); **Opus 4.8** for heavy lesson-planning/analysis |
| **TTS** | **Cartesia Sonic** (~90 ms, ~\$35/1M chars) or **ElevenLabs Flash v2.5** (~75 ms, ~\$50/1M chars) | Natural multilingual voices, very low streaming latency, speed control (slow speech for learners) | Azure Neural TTS, OpenAI TTS, Google |
| **Pronunciation (Phase 2)** | **Azure Pronunciation Assessment** (billed as STT; phoneme/word/fluency scores) or **SpeechAce** (patented phoneme/syllable scoring) | Real, phoneme-level scoring we can turn into targeted drills | — |
| **Database** | **PostgreSQL** | Users, profile/memory, conversations, vocab + FSRS card state | + **pgvector** later for semantic search over content |
| **Audio storage** | Object storage (S3-compatible) | Store user/buddy audio if we want playback/analysis | — |
| **Review scheduler** | **FSRS** (open-source library) | Best-in-class spaced repetition with fewer reviews for target retention | SM-2 (don't — it's the old default) |

### 6.3 How Claude is used (the pedagogy lives here)
- **System prompt = the teacher's brief + the learner's profile.** It encodes the
  buddy's persona, the target language, the learner's CEFR level, goals,
  interests, and a digest of recurring mistakes. Kept **stable** so we can use…
- **Prompt caching.** The bulk of each request (system prompt + profile + recent
  history) is reused every turn. Cached reads cost ~**0.1×** of normal input —
  this is what makes a per-turn voice tutor economically viable.
- **Structured outputs / tool calls.** Alongside the spoken reply, Claude returns
  structured JSON: `corrections[]` (what the learner said → corrected form →
  one-line why), `new_vocab[]` (word, meaning, the sentence it appeared in),
  and an updated `level_estimate`. The app renders these and feeds vocab/errors
  into FSRS. (Strict JSON schema guarantees we can parse it.)
- **Level adaptation** is instruction-driven: the system prompt tells Claude to
  speak at "i+1," simplify on request, and keep the learner in the language.
- **Memory** is app-managed: after each session, Claude summarizes what happened
  and updates the learner profile row; that summary is loaded next time.

### 6.4 Rough cost model (be honest: voice is the cost driver)
Per spoken exchange, at MVP settings:
- **STT** ~\$0.001–0.002 · **LLM** ~\$0.003–0.005 (mostly cached input + short
  output) · **TTS** ~\$0.010–0.015 (the dominant cost).
- ≈ **\$0.015–0.03 per exchange.** A 15-minute session (~30–50 exchanges) ≈
  **\$0.50–1.25**; a daily user ≈ **\$10–30/month in raw API.**

**Implications (designed-in from day one):**
- Use an efficient TTS (Cartesia / ElevenLabs Flash), **cap reply length**
  (short, conversational turns are also *better pedagogy*), cache common audio
  (greetings, prompts), offer a **text-only mode**, and set **fair-use limits**.
- Route cheap structured work (card generation, summaries) to **Haiku 4.5**.
- Pricing should land near the **\$15–30/month** range competitors charge; a
  limited free tier (e.g. daily minutes) for acquisition.

> ⚠️ The per-minute and per-character figures above are indicative (from 2026
> provider comparisons; see Sources) — **verify current pricing before
> committing to a provider or setting subscription prices.**

---

## 7. Feature roadmap

### Phase 1 — MVP: the core conversation loop (see §5)
Voice conversation, transcript, gentle correction + review summary, FSRS review
from your own talks, learner memory, one launch language.

### Phase 2 — Pronunciation & smarter feedback
- **Pronunciation coach**: phoneme/word scoring (Azure/SpeechAce), framed around
  intelligibility; flag the specific sounds you miss.
- **Shadowing mode** and **minimal-pair drills** targeted at your weak sounds.
- Richer correction analytics: track error *types* over time (e.g. ser/estar,
  verb endings) and weave deliberate practice into conversation.

### Phase 3 — Comprehensible input & media (high "enjoyment" payoff)
- **CI content engine**: Claude generates **graded stories/dialogues** at exactly
  your level on topics you choose — endless level-appropriate input.
- **"Talk about my show / this article"**: paste a link or text (or pick from a
  library); the buddy summarizes it at your level, teaches key vocab, then
  discusses it with you. This is the immersion learners love, made interactive.
- **Listening mode**: narrated input with click-to-explain.

### Phase 4 — Progression, goals & honest motivation
- **CEFR-aligned proficiency tracking** with a real "where am I, what's next"
  view — a **language journal** of conversations and milestones.
- **Goal paths** (travel, work, exam like DELE/JLPT, "talk to family").
- **Supportive habit system**: a daily conversation prompt and gentle nudges —
  progress and reflection, explicitly *not* punitive streaks.

### Phase 5 — Scale & reach
- **More languages live** (the architecture already supports it — this is
  populating voices/QA per language, prioritized by tooling quality and demand).
- **Native mobile apps**; offline review.
- **Optional realtime speech-to-speech mode** for casual free-flow chat (lower
  latency), keeping the pipeline for "teaching" sessions.
- Light **social/accountability** (share progress, optional human tutor
  hand-off) — additive, never the core.

### Standout features that differentiate (woven across phases)
- **Conversation → personalized SRS** (Phase 1): your own dialogue becomes your
  review deck. Few competitors close this loop.
- **Deep, persistent learner memory** (Phase 1): goals, interests, mistakes,
  history — so it never feels generic.
- **Bring-your-own-media discussion** (Phase 3): the immersion people love,
  scaffolded.
- **Real pronunciation coaching inside a conversation** (Phase 2): ELSA-grade
  feedback, but in any language and in dialogue.
- **Honest proficiency tracking** (Phase 4): trust through real measurement, not
  points.

---

## 8. Key decisions & risks

### Decisions needed to start building
1. **Launch language.** Architecture is language-agnostic, but we build/QA one
   first. **Recommendation: Spanish** — huge learner demand, best STT/TTS/
   pronunciation tooling, and a thriving CI culture (Dreaming Spanish) to point
   users to. Strong alternatives: **French/German** (similar tooling) or
   **Japanese/Korean** (high demand, harder — scripts/tones — and a clearer
   differentiator). *Owner to confirm.*
2. **Stack confirmation.** Proposed: Next.js + FastAPI(Python) + Postgres +
   Deepgram(STT) + Claude Sonnet 4.6 + Cartesia/ElevenLabs(TTS) + FSRS. *Owner to
   confirm or adjust (e.g. all-TypeScript).*
3. **First build target.** Recommendation: a **voice-loop spike** — get
   mic → STT → Claude → TTS → playback working end-to-end with acceptable latency
   before building UI/features around it. This de-risks the hardest part first.

### Risks & mitigations
- **Latency** (voice feels laggy) → stream every stage; start TTS on first
  tokens; measure the budget continuously.
- **Cost** (voice is expensive) → reply-length caps, efficient TTS, prompt
  caching, text mode, fair-use limits, cheaper models for side tasks.
- **Pronunciation per-language coverage** varies → launch pronunciation scoring
  only for languages the chosen API supports well.
- **Media/content licensing** (Phase 3) → favor user-supplied content and
  LLM-generated graded input over redistributing copyrighted media.
- **Proving real learning** → instrument CEFR-ish progress and retention from the
  start so we can show (and improve) actual outcomes, not vanity engagement.
- **Privacy** (we record voice) → clear consent, retention controls, the ability
  to delete audio/history.

---

## 9. Immediate next steps
1. Confirm the **launch language** and **stack** (§8).
2. Scaffold the repo: `frontend/` (Next.js), `backend/` (FastAPI), `docs/`,
   environment/secrets handling, and a session-start setup so tests/lint run in
   web sessions.
3. Build the **voice-loop spike** (mic → STT → Claude → TTS → playback) and
   measure latency.
4. Layer in transcript UI, the structured-correction/vocab capture, and the FSRS
   review screen.
5. Add the learner profile/memory and onboarding level check.
6. Close the loop end-to-end for a single language; dogfood daily; iterate.

---

## Sources / further reading
Indicative figures (pricing, latency, market positioning) are drawn from 2026
provider and review sources below; **verify before relying on them for budgeting
or pricing.** The deep, multi-source citation pass was rate-limited during
planning, so pedagogy claims here reflect well-established SLA findings
(Krashen, Swain, Long, FSRS, corrective-feedback meta-analyses) and should be
re-confirmed with primary sources as we formalize the learning design.

- Best AI language speaking apps 2026 — https://www.talkio.ai/blog/best-ai-language-speaking-practice-apps-in-2026
- What's the best AI for language learning (2026) — https://languatalk.com/blog/whats-the-best-ai-for-language-learning/
- Best AI language learning apps tested (2026) — https://lingostar.ai/best-ai-language-learning-app/
- Why people quit Duolingo (analysis) — https://my-senpai.com/insights/why-people-quit-duolingo.html
- Duolingo alternatives for intermediate learners — https://www.clozemaster.com/blog/duolingo-alternative-for-intermediate-learners/
- Best STT providers 2026 (benchmarks) — https://www.coval.ai/blog/best-speech-to-text-providers-in-2026-independent-benchmarks-and-how-to-choose/
- Best TTS providers 2026 — https://www.coval.ai/blog/best-text-to-speech-providers-in-2026-how-to-choose-(and-why-vendor-benchmarks-lie)/
- AI voice agent cost/latency calculator (2026) — https://softcery.com/ai-voice-agents-calculator
- Real-time vs turn-based voice architecture (2026) — https://softcery.com/lab/ai-voice-agents-real-time-vs-turn-based-tts-stt-architecture
- Azure Pronunciation Assessment — https://learn.microsoft.com/en-us/azure/ai-services/speech-service/how-to-pronunciation-assessment
- SpeechAce API — https://www.speechace.com/api-plans/
