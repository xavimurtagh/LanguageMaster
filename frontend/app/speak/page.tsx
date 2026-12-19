"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import NavLinks from "@/components/NavLinks";
import RubyText from "@/components/RubyText";
import { AudioQueue } from "@/lib/audioQueue";
import { BACKEND_URL } from "@/lib/config";
import { useRecorder } from "@/lib/useRecorder";
import type { Profile, PronAssessment, PronIssue, PronPractice, RubySeg } from "@/lib/types";

const USER = "default";
const LANG_NAMES: Record<string, string> = { es: "Spanish", ja: "Japanese" };
const STATUS = {
  good: { mark: "✓", label: "clear" },
  close: { mark: "~", label: "understood, but a sound is off" },
  unclear: { mark: "✗", label: "heard as something else" },
} as const;

const METHOD_NOTE: Record<PronAssessment["method"], string> = {
  "sounds+words":
    "Kai listens to each sound you make and checks whether each word was understood.",
  words: "Kai checks whether each word was understood.",
  beats:
    "Kai checks what a listener understood, beat by beat - the level where long vowels, っ and ん live.",
};

async function errorText(resp: Response): Promise<string> {
  try {
    const body = await resp.json();
    return typeof body.detail === "string" ? body.detail : "Something went wrong.";
  } catch {
    return "Something went wrong.";
  }
}

export default function SpeakPage() {
  const [lang, setLang] = useState("es");
  const [level, setLevel] = useState("A2");
  const [practice, setPractice] = useState<PronPractice | null>(null);
  const [phrase, setPhrase] = useState("");
  const [custom, setCustom] = useState("");
  const [ruby, setRuby] = useState<RubySeg[] | undefined>(undefined);
  const [result, setResult] = useState<PronAssessment | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showFurigana, setShowFurigana] = useState(true);
  const [openDrill, setOpenDrill] = useState<string | null>(null);
  const audioRef = useRef<AudioQueue | null>(null);
  const isJa = lang === "ja";

  const loadPractice = useCallback((code: string) => {
    fetch(`${BACKEND_URL}/api/pronunciation/practice?user=${USER}&lang=${code}`)
      .then((r) => r.json())
      .then(setPractice)
      .catch(() => setPractice(null));
  }, []);

  const choose = useCallback(
    (text: string) => {
      setPhrase(text);
      setResult(null);
      setError(null);
      history.replaceState(null, "", `/speak?text=${encodeURIComponent(text)}`);
    },
    [],
  );

  useEffect(() => {
    audioRef.current = new AudioQueue();
    const code = localStorage.getItem("lm_lang") ?? "es";
    setLang(code);
    setLevel(localStorage.getItem("lm_level") ?? "A2");
    fetch(`${BACKEND_URL}/api/profile?user=${USER}&lang=${code}`)
      .then((r) => r.json())
      .then((p: Profile) => p.onboarded && setLevel(p.level))
      .catch(() => {});
    loadPractice(code);
    const text = new URLSearchParams(window.location.search).get("text");
    if (text) setPhrase(text);
    return () => audioRef.current?.clear();
  }, [loadPractice]);

  // Furigana for the sentence being practised.
  useEffect(() => {
    if (!isJa || !phrase) {
      setRuby(undefined);
      return;
    }
    fetch(`${BACKEND_URL}/api/ruby?lang=ja&text=${encodeURIComponent(phrase)}`)
      .then((r) => r.json())
      .then((d) => setRuby(d.ruby ?? undefined))
      .catch(() => setRuby(undefined));
  }, [phrase, isJa]);

  async function listen(slow: boolean) {
    if (!phrase) return;
    audioRef.current?.clear();
    const resp = await fetch(`${BACKEND_URL}/api/speak`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: phrase, lang, level, slow }),
    });
    if (resp.ok) audioRef.current?.enqueue(await resp.arrayBuffer());
  }

  const onAudio = useCallback(
    async (audio: ArrayBuffer) => {
      if (!phrase) return;
      setBusy(true);
      setError(null);
      try {
        const params = new URLSearchParams({ user: USER, lang, text: phrase });
        const resp = await fetch(`${BACKEND_URL}/api/pronunciation/assess?${params}`, {
          method: "POST",
          body: audio,
        });
        if (!resp.ok) {
          setError(await errorText(resp));
          return;
        }
        setResult(await resp.json());
        loadPractice(lang);
      } catch {
        setError(`Backend unreachable at ${BACKEND_URL}.`);
      } finally {
        setBusy(false);
      }
    },
    [phrase, lang, loadPractice],
  );
  const recorder = useRecorder(onAudio);

  const chips = (items: string[]) => (
    <div className="chip-list">
      {items.map((s) => (
        <button key={s} className={s === phrase ? "chip active" : "chip"} onClick={() => choose(s)}>
          {s}
        </button>
      ))}
    </div>
  );

  const drillBlock = (issue: PronIssue, extra?: string) => (
    <div key={issue.id} className="drill">
      <button
        className="linklike"
        aria-expanded={openDrill === issue.id}
        onClick={() => setOpenDrill(openDrill === issue.id ? null : issue.id)}
      >
        {issue.title}
        {extra}
      </button>
      {openDrill === issue.id && (
        <>
          <p className="muted">{issue.tip}</p>
          {chips(issue.drills)}
        </>
      )}
    </div>
  );

  return (
    <>
      <header className="topbar">
        <h1>
          LanguageMaster <span>· speak with Kai</span>
        </h1>
        <span className="muted">
          {LANG_NAMES[lang] ?? lang} · {level}
        </span>
        <NavLinks />
      </header>

      <main className="read-layout">
        <aside>
          <div className="side-box">
            <h2>Say anything</h2>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (custom.trim()) choose(custom.trim());
              }}
            >
              <input
                type="text"
                className="wide-input"
                aria-label="A sentence to practise"
                value={custom}
                maxLength={200}
                placeholder={isJa ? "にほんごの ぶんを かいてください" : "Type a sentence…"}
                onChange={(e) => setCustom(e.target.value)}
              />
            </form>
          </div>

          {practice && practice.weak.length > 0 && (
            <div className="side-box">
              <h2>Sounds to work on</h2>
              <p className="muted">From your recent attempts.</p>
              {practice.weak.map((w) => drillBlock(w, ` · ${w.count}×`))}
            </div>
          )}

          {practice && practice.from_conversation.length > 0 && (
            <div className="side-box">
              <h2>From your conversations</h2>
              {chips(practice.from_conversation)}
            </div>
          )}

          {practice && practice.from_deck.length > 0 && (
            <div className="side-box">
              <h2>From your deck</h2>
              {chips(practice.from_deck)}
            </div>
          )}

          {practice && (
            <div className="side-box">
              <h2>Sound drills</h2>
              {practice.drills.map((d) => drillBlock(d))}
            </div>
          )}
        </aside>

        <section className="reader">
          {!phrase ? (
            <div className="reader-empty">
              <h2>Practise saying it</h2>
              <p className="muted">
                Pick a sentence on the left - from your own conversations, your deck, or a
                sound drill. Listen to Kai, then hold the button and say it.
              </p>
              <p className="muted">
                Kai aims for <strong>being understood</strong>, not a perfect accent: it shows
                which words came through and which sounds made them harder to follow.
              </p>
            </div>
          ) : (
            <>
              <div className="reader-head">
                <div className="speak-phrase" lang={lang}>
                  <RubyText text={phrase} ruby={ruby} showFurigana={showFurigana} showRomaji={false} />
                </div>
                {isJa && (
                  <label className="muted">
                    <input
                      type="checkbox"
                      checked={showFurigana}
                      onChange={(e) => setShowFurigana(e.target.checked)}
                    />{" "}
                    Furigana
                  </label>
                )}
              </div>

              <div className="speak-controls">
                <button onClick={() => listen(false)}>▶ Listen</button>
                <button onClick={() => listen(true)}>🐢 Slowly</button>
                <button
                  className={recorder.recording ? "primary talk-recording" : "primary"}
                  disabled={busy}
                  onPointerDown={(e) => {
                    e.preventDefault();
                    recorder.start();
                  }}
                  onPointerUp={recorder.stop}
                  onPointerLeave={recorder.stop}
                  onKeyDown={(e) => {
                    if ((e.key === " " || e.key === "Enter") && !e.repeat) {
                      e.preventDefault();
                      recorder.start();
                    }
                  }}
                  onKeyUp={(e) => {
                    if (e.key === " " || e.key === "Enter") recorder.stop();
                  }}
                >
                  {busy ? "Listening to you…" : recorder.recording ? "● Recording - release to finish" : "🎙 Hold and say it"}
                </button>
              </div>
              {recorder.error && <p className="error-text">{recorder.error}</p>}
              {error && <p className="error-text">{error}</p>}

              {result && (
                <div className="side-box pron-result" aria-live="polite">
                  <p className="pron-summary">
                    {result.clear} of {result.total} {result.total === 1 ? "word" : "words"} came
                    through clearly
                  </p>
                  <div className="pron-words" lang={lang}>
                    {result.words.map((w, i) =>
                      w.status ? (
                        <span
                          key={i}
                          className={`pron-word ${w.status}`}
                          title={STATUS[w.status].label}
                        >
                          <span aria-hidden="true">{STATUS[w.status].mark}</span> {w.text}
                          <span className="sr-only"> - {STATUS[w.status].label}</span>
                        </span>
                      ) : (
                        <span key={i} className="pron-punct">
                          {w.text}
                        </span>
                      ),
                    )}
                  </div>
                  <p className="pron-legend muted">
                    {result.method === "beats"
                      ? "✓ clear · ✗ heard as something else"
                      : "✓ clear · ~ understood, but a sound is off · ✗ heard as something else"}
                  </p>

                  {result.issues.slice(0, 2).map((issue) => (
                    <div key={issue.id} className="issue-card">
                      <h3>{issue.title}</h3>
                      <p>{issue.tip}</p>
                      <p className="muted">In: {issue.words?.join(", ")}</p>
                      {issue.drills.length > 0 && (
                        <>
                          <p className="muted">Practise it:</p>
                          {chips(issue.drills)}
                        </>
                      )}
                    </div>
                  ))}
                  {result.issues.length === 0 && result.clear === result.total && (
                    <p>Every word came through. Try it a little faster, or pick a longer sentence.</p>
                  )}

                  <p className="muted">
                    Kai heard: “{result.heard || "…"}” · {METHOD_NOTE[result.method]}
                  </p>
                </div>
              )}
            </>
          )}
        </section>
      </main>
    </>
  );
}
