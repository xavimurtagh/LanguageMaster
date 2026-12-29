"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import KaiAway from "@/components/KaiAway";
import NavLinks from "@/components/NavLinks";
import TappableText from "@/components/TappableText";
import { AudioQueue } from "@/lib/audioQueue";
import { api } from "@/lib/api";
import { coursePath } from "@/lib/course";
import { useCourse } from "@/lib/useCourse";
import { useKai } from "@/lib/useKai";
import type { Gloss, Profile, Proofread, ReadingSummary, ReadingText, Topics } from "@/lib/types";
import { APP_NAME } from "@/lib/brand";

const LANG_NAMES: Record<string, string> = { es: "Spanish", ja: "Japanese" };

interface OpenGloss {
  word: string;
  sentence: string;
  result: Gloss | null;
  error: string | null;
  added: boolean | null;
}

async function errorText(resp: Response): Promise<string> {
  try {
    const body = await resp.json();
    return typeof body.detail === "string" ? body.detail : "Something went wrong.";
  } catch {
    return "Something went wrong.";
  }
}

/** The sentence around a tapped word: the gloss is meaning-in-context. */
function sentenceAround(paragraph: string, word: string): string {
  const sentences = paragraph.match(/[^.!?。！？]+[.!?。！？]*/g) ?? [paragraph];
  return sentences.find((s) => s.includes(word))?.trim() ?? paragraph;
}

export default function ReadPage() {
  const lang = useCourse();
  const kaiThere = useKai();
  const [level, setLevel] = useState("A2");
  const [mode, setMode] = useState<"story" | "adapt">("story");
  const [topic, setTopic] = useState("");
  const [source, setSource] = useState("");
  const [topics, setTopics] = useState<Topics | null>(null);
  const [library, setLibrary] = useState<ReadingSummary[]>([]);
  const [text, setText] = useState<ReadingText | null>(null);
  const [busy, setBusy] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [showFurigana, setShowFurigana] = useState(true);
  const [gloss, setGloss] = useState<OpenGloss | null>(null);
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [inDeck, setInDeck] = useState<Set<string>>(new Set());
  const audioRef = useRef<AudioQueue | null>(null);

  const loadLibrary = useCallback((code: string) => {
    api(`/api/reading?lang=${code}`)
      .then((r) => r.json())
      .then((d) => setLibrary(d.texts ?? []))
      .catch(() => setLibrary([]));
  }, []);

  const openText = useCallback(async (id: number) => {
    const resp = await api(`/api/reading/${id}`);
    if (!resp.ok) {
      setError(await errorText(resp));
      return;
    }
    const data: ReadingText = await resp.json();
    setText(data);
    setAnswers({});
    setGloss(null);
    setInDeck(new Set());
    history.replaceState(null, "", coursePath(lang, `/read?id=${id}`));
  }, [lang]);

  useEffect(() => {
    audioRef.current = new AudioQueue();
    const code = lang;
    setLevel(localStorage.getItem("lm_level") ?? "A2");
    api(`/api/profile?lang=${code}`)
      .then((r) => r.json())
      .then((p: Profile) => p.onboarded && setLevel(p.level))
      .catch(() => {});
    const tz = -new Date().getTimezoneOffset();
    api(`/api/topics?tz=${tz}`)
      .then((r) => r.json())
      .then(setTopics)
      .catch(() => {});
    loadLibrary(code);
    const id = new URLSearchParams(window.location.search).get("id");
    if (id) openText(Number(id));
    return () => audioRef.current?.clear();
  }, [loadLibrary, openText, lang]);

  // A graded text takes seconds on a GPU but a minute or two on a CPU-only
  // home server; show progress so a long wait doesn't look like a hang.
  useEffect(() => {
    if (!busy) return;
    setElapsed(0);
    const started = Date.now();
    const timer = setInterval(() => setElapsed(Math.round((Date.now() - started) / 1000)), 1000);
    return () => clearInterval(timer);
  }, [busy]);

  async function create() {
    setBusy(true);
    setError(null);
    try {
      const resp =
        mode === "story"
          ? await api(`/api/reading/story`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ lang, level, topic }),
            })
          : await api(`/api/reading/adapt`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ lang, level, text: source }),
            });
      if (!resp.ok) {
        setError(await errorText(resp));
        return;
      }
      const data: ReadingText = await resp.json();
      setText(data);
      setAnswers({});
      setGloss(null);
      setInDeck(new Set());
      history.replaceState(null, "", coursePath(lang, `/read?id=${data.id}`));
      loadLibrary(lang);
    } catch {
      setError(`Can't reach the ${APP_NAME} server - check your connection.`);
    } finally {
      setBusy(false);
    }
  }

  async function play(indices: number[]) {
    if (!text) return;
    audioRef.current?.clear();
    for (const p of indices) {
      const resp = await api(`/api/reading/${text.id}/audio?p=${p}`);
      if (resp.ok) audioRef.current?.enqueue(await resp.arrayBuffer());
    }
  }

  async function tap(word: string, paragraph: string) {
    if (!text) return;
    const sentence = sentenceAround(paragraph, word);
    setGloss({ word, sentence, result: null, error: null, added: null });
    const resp = await api(`/api/gloss`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lang: text.language, level: text.level, word, sentence }),
    });
    const next = resp.ok
      ? { result: (await resp.json()) as Gloss, error: null }
      : { result: null, error: await errorText(resp) };
    setGloss((g) => (g && g.word === word ? { ...g, ...next } : g));
  }

  async function addToDeck(term: string, reading: string | null, meaning: string, example: string) {
    if (!text) return false;
    const resp = await api(`/api/cards`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        lang: text.language,
        term,
        reading,
        meaning_en: meaning,
        example,
      }),
    });
    if (!resp.ok) return false;
    setInDeck((s) => new Set(s).add(term));
    return (await resp.json()).added as boolean;
  }

  const isJa = text?.language === "ja";
  const answered = Object.keys(answers).length;
  const correct = text
    ? text.questions.filter((q, i) => answers[i] === q.answer).length
    : 0;

  return (
    <>
      <header className="topbar">
        <h1>
          {APP_NAME} <span>· read with Kai</span>
        </h1>
        <span className="muted">
          {LANG_NAMES[lang] ?? lang} · {level}
        </span>
        <NavLinks />
      </header>

      <main className="read-layout">
        <aside>
          {kaiThere === false && <KaiAway lang={lang} what="New stories need Kai to write them." />}
          {kaiThere !== false && <div className="side-box">
            <div className="tabs" role="tablist">
              <button
                role="tab"
                aria-selected={mode === "story"}
                className={mode === "story" ? "tab active" : "tab"}
                onClick={() => setMode("story")}
              >
                New story
              </button>
              <button
                role="tab"
                aria-selected={mode === "adapt"}
                className={mode === "adapt" ? "tab active" : "tab"}
                onClick={() => setMode("adapt")}
              >
                My own text
              </button>
            </div>

            {mode === "story" ? (
              <>
                <h2 className="read-how-title">A story written for you</h2>
                <ol className="read-how">
                  <li>Pick a topic below, or type your own.</li>
                  <li>Kai writes a short story about it, at your level, using words you&apos;ve been learning.</li>
                  <li>Read it or listen. Tap any word to see what it means and save it to Review.</li>
                </ol>
                <label htmlFor="story-topic" className="read-topic-label">
                  What should it be about?
                </label>
                <input
                  id="story-topic"
                  type="text"
                  style={{ width: "100%" }}
                  maxLength={100}
                  placeholder={topics ? `e.g. ${topics.daily}` : "e.g. a trip to the beach"}
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                />
                <div className="chips">
                  {topics?.suggestions.map((t) => (
                    <button key={t} className="chip" onClick={() => setTopic(t)}>
                      {t}
                    </button>
                  ))}
                </div>
              </>
            ) : (
              <>
                <h2 className="read-how-title">Something you already like</h2>
                <p className="muted">
                  Paste an article, song lyrics or subtitles, in any language. Kai retells it in simple{" "}
                  {LANG_NAMES[lang] ?? "words"} you can read.
                </p>
                <textarea
                  className="source-input"
                  rows={7}
                  maxLength={6000}
                  placeholder="Paste text here…"
                  value={source}
                  onChange={(e) => setSource(e.target.value)}
                />
              </>
            )}
            <button className="primary wide" disabled={busy} onClick={create}>
              {busy
                ? `Kai is writing… ${elapsed}s`
                : mode === "story"
                  ? "Write my story"
                  : "Make it readable for me"}
            </button>
            {!busy && !error && <p className="muted">Takes a minute or two. Kai checks it before you see it.</p>}
            {busy && elapsed >= 10 && (
              <p className="muted" role="status">
                Kai writes the text, then proofreads it. That takes a while — up to a
                couple of minutes if Kai runs on a computer without a graphics card.
              </p>
            )}
            {error && <p className="error-text" role="alert">{error}</p>}
          </div>}

          <div className="side-box">
            <h2>Your stories</h2>
            {library.length === 0 && <p className="muted">Nothing yet.</p>}
            <ul className="library">
              {library.map((t) => (
                <li key={t.id}>
                  <button
                    className={text?.id === t.id ? "lib-item active" : "lib-item"}
                    onClick={() => openText(t.id)}
                  >
                    {t.title}
                    <small>
                      {t.kind === "adapted" ? "adapted" : t.topic} · {t.level}
                    </small>
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </aside>

        {(text || kaiThere !== false) && <section className="reader">
          {!text && (
            <div className="reader-empty">
              <h2>Your story opens here</h2>
              <p className="muted">
                Reading where you already know nearly every word is one of the best ways to pick up the rest. Tap
                any word you don&apos;t know.
              </p>
            </div>
          )}

          {text && (
            <>
              <div className="reader-head">
                <div>
                  <h2 className="reader-title">{text.title}</h2>
                  <span className="muted">
                    {text.level} · {text.kind === "adapted" ? "adapted text" : text.topic}
                  </span>
                  {text.proofread && <ProofreadNote report={text.proofread} />}
                </div>
                <div className="reader-actions">
                  {isJa && (
                    <label className="toggles">
                      <input
                        type="checkbox"
                        checked={showFurigana}
                        onChange={(e) => setShowFurigana(e.target.checked)}
                      />
                      Furigana
                    </label>
                  )}
                  <button onClick={() => play(text.paragraphs.map((_, i) => i))}>
                    ▶ Listen to all
                  </button>
                </div>
              </div>

              {text.paragraphs.map((p, i) => (
                <div key={i} className="para">
                  <button
                    className="para-play"
                    aria-label={`Listen to paragraph ${i + 1}`}
                    onClick={() => play([i])}
                  >
                    ▶
                  </button>
                  <p>
                    <TappableText
                      text={p}
                      ruby={text.ruby?.[i]}
                      showFurigana={showFurigana}
                      onTap={(w) => tap(w, p)}
                    />
                  </p>
                </div>
              ))}

              {gloss && (
                <div className="gloss-card" role="dialog" aria-label={`Meaning of ${gloss.word}`}>
                  <button
                    className="gloss-close"
                    aria-label="Close"
                    onClick={() => setGloss(null)}
                  >
                    ×
                  </button>
                  {!gloss.result && !gloss.error && <p className="muted">Looking up “{gloss.word}”…</p>}
                  {gloss.error && <p className="error-text">{gloss.error}</p>}
                  {gloss.result && (
                    <>
                      <div className="gloss-term">
                        {gloss.result.term}
                        {gloss.result.reading && (
                          <span className="muted"> ({gloss.result.reading})</span>
                        )}
                      </div>
                      <div>{gloss.result.meaning_en}</div>
                      {gloss.result.note && <div className="muted">{gloss.result.note}</div>}
                      <button
                        className="primary"
                        disabled={inDeck.has(gloss.result.term)}
                        onClick={async () => {
                          const r = gloss.result!;
                          const added = await addToDeck(r.term, r.reading, r.meaning_en, gloss.sentence);
                          setGloss((g) => (g ? { ...g, added } : g));
                        }}
                      >
                        {inDeck.has(gloss.result.term)
                          ? gloss.added === false
                            ? "Already in your deck"
                            : "✓ Added to deck"
                          : "+ Add to my deck"}
                      </button>
                    </>
                  )}
                </div>
              )}

              {text.glossary.length > 0 && (
                <div className="side-box">
                  <h2>New words</h2>
                  <ul className="glossary">
                    {text.glossary.map((g) => (
                      <li key={g.term}>
                        <span>
                          <b>{g.term}</b>
                          {g.reading && <span className="muted"> ({g.reading})</span>} —{" "}
                          {g.meaning_en}
                        </span>
                        <button
                          disabled={inDeck.has(g.term)}
                          onClick={() =>
                            addToDeck(
                              g.term,
                              g.reading,
                              g.meaning_en,
                              text.paragraphs.find((p) => p.includes(g.term)) ?? "",
                            )
                          }
                        >
                          {inDeck.has(g.term) ? "✓ in deck" : "+ deck"}
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {text.questions.length > 0 && (
                <div className="side-box">
                  <h2>Did you get it?</h2>
                  {text.questions.map((q, qi) => (
                    <div key={qi} className="question">
                      <div className="question-text">{q.question}</div>
                      <div className="options">
                        {q.options.map((opt, oi) => {
                          const chosen = answers[qi] === oi;
                          const reveal = answers[qi] !== undefined;
                          const cls = !reveal
                            ? "option"
                            : oi === q.answer
                              ? "option right"
                              : chosen
                                ? "option wrong"
                                : "option";
                          return (
                            <button
                              key={oi}
                              className={cls}
                              disabled={reveal}
                              onClick={() => setAnswers((a) => ({ ...a, [qi]: oi }))}
                            >
                              {reveal && oi === q.answer ? "✓ " : reveal && chosen ? "✗ " : ""}
                              {opt}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  ))}
                  {answered === text.questions.length && (
                    <p className="muted">
                      {correct} of {text.questions.length} —{" "}
                      {correct === text.questions.length
                        ? "great reading!"
                        : "re-read the paragraph and tap any words that tripped you up."}
                    </p>
                  )}
                </div>
              )}

              {text.proofread?.translation && (
                <details className="side-box translation">
                  <summary>Rough English translation — check yourself after reading</summary>
                  <p>{text.proofread.translation}</p>
                </details>
              )}

              <a className="start-link" href={coursePath(lang, `/talk?text=${text.id}`)}>
                Discuss it with Kai →
              </a>
            </>
          )}
        </section>}
      </main>
    </>
  );
}

/** "Checked by Kai" - what the proofreading pass changed, if anything. Seeing a
 * corrected mistake is itself useful input, and it keeps the app honest. */
function ProofreadNote({ report }: { report: Proofread }) {
  const n = report.fixes.length;
  if (n === 0) {
    return <p className="proofread muted">✓ Proofread by Kai — no mistakes found</p>;
  }
  return (
    <details className="proofread muted">
      <summary>
        ✓ Proofread by Kai — fixed {n} {n === 1 ? "mistake" : "mistakes"}
      </summary>
      <ul>
        {report.fixes.map((f, i) => (
          <li key={i}>
            <s>{f.original}</s> → <strong>{f.corrected}</strong>
            {f.why && <span> · {f.why}</span>}
          </li>
        ))}
      </ul>
    </details>
  );
}
