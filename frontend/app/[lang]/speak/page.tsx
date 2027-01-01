"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import HoldToTalk from "@/components/HoldToTalk";
import Icon, { type IconName } from "@/components/Icon";
import NavLinks from "@/components/NavLinks";
import RubyText from "@/components/RubyText";
import { AudioQueue } from "@/lib/audioQueue";
import { api } from "@/lib/api";
import { coursePath } from "@/lib/course";
import { pickedVoice } from "@/lib/learn";
import { useRomaji } from "@/lib/romaji";
import { useCourse } from "@/lib/useCourse";
import { useRecorder } from "@/lib/useRecorder";
import type { Profile, PronAssessment, PronIssue, PronPractice, RubySeg, SoundCard, Sounds } from "@/lib/types";
import { APP_NAME } from "@/lib/brand";

const STATUS: Record<"good" | "close" | "unclear", { icon: IconName; label: string }> = {
  good: { icon: "check", label: "clear" },
  close: { icon: "almost", label: "understood, but a sound is off" },
  unclear: { icon: "cross", label: "heard as something else" },
};

const METHOD_NOTE: Record<PronAssessment["method"], string> = {
  "sounds+words":
    "The coach listens to each sound you make and checks whether each word was understood.",
  words: "The coach checks whether each word was understood.",
  beats:
    "The coach checks what a listener understood, beat by beat - the level where long vowels, っ and ん live.",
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
  const lang = useCourse();
  const [level, setLevel] = useState("A2");
  const [practice, setPractice] = useState<PronPractice | null>(null);
  const [sounds, setSounds] = useState<SoundCard[]>([]);
  const [phrase, setPhrase] = useState("");
  const [custom, setCustom] = useState("");
  const [ruby, setRuby] = useState<RubySeg[] | undefined>(undefined);
  const [result, setResult] = useState<PronAssessment | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showFurigana, setShowFurigana] = useState(true);
  const [showRomaji, setShowRomaji] = useRomaji();
  const audioRef = useRef<AudioQueue | null>(null);
  const phraseRef = useRef<HTMLHeadingElement>(null);
  const isJa = lang === "ja";

  const loadPractice = useCallback((code: string) => {
    api(`/api/pronunciation/practice?lang=${code}`)
      .then((r) => r.json())
      .then(setPractice)
      .catch(() => setPractice(null));
  }, []);

  const choose = useCallback(
    (text: string) => {
      setPhrase(text);
      setResult(null);
      setError(null);
      history.replaceState(null, "", coursePath(lang, `/speak?text=${encodeURIComponent(text)}`));
      // The sentence is at the top of the page; the lists it's picked from are below.
      window.scrollTo(0, 0);
      requestAnimationFrame(() => phraseRef.current?.focus({ preventScroll: true }));
    },
    [lang],
  );

  useEffect(() => {
    audioRef.current = new AudioQueue();
    const code = lang;
    setLevel(localStorage.getItem("lm_level") ?? "A2");
    api(`/api/profile?lang=${code}`)
      .then((r) => r.json())
      .then((p: Profile) => p.onboarded && setLevel(p.level))
      .catch(() => {});
    loadPractice(code);
    api(`/api/sounds?lang=${code}`)
      .then((r) => r.json())
      .then((s: Sounds) => setSounds(s.sounds ?? []))
      .catch(() => {}); // the rest of the page works without them
    const text = new URLSearchParams(window.location.search).get("text");
    if (text) setPhrase(text);
    return () => audioRef.current?.clear();
  }, [loadPractice, lang]);

  // Furigana for the sentence being practised.
  useEffect(() => {
    if (!isJa || !phrase) {
      setRuby(undefined);
      return;
    }
    api(`/api/ruby?lang=ja&text=${encodeURIComponent(phrase)}`)
      .then((r) => r.json())
      .then((d) => setRuby(d.ruby ?? undefined))
      .catch(() => setRuby(undefined));
  }, [phrase, isJa]);

  async function listen(slow: boolean) {
    if (!phrase) return;
    audioRef.current?.clear();
    setError(null);
    try {
      const resp = await api(`/api/speak`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: phrase, lang, level, slow, voice: pickedVoice(lang) }),
      });
      if (resp.ok) audioRef.current?.enqueue(await resp.arrayBuffer());
      else setError(await errorText(resp));
    } catch {
      setError(`Can't reach the ${APP_NAME} server - check your connection.`);
    }
  }

  const onAudio = useCallback(
    async (audio: ArrayBuffer) => {
      if (!phrase) return;
      setBusy(true);
      setError(null);
      try {
        const params = new URLSearchParams({ lang, text: phrase });
        const resp = await api(`/api/pronunciation/assess?${params}`, {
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
        setError(`Can't reach the ${APP_NAME} server - check your connection.`);
      } finally {
        setBusy(false);
      }
    },
    [phrase, lang, loadPractice],
  );
  const recorder = useRecorder(onAudio);

  const sentences = (items: string[]) => (
    <ul className="say-list">
      {items.map((t) => (
        <li key={t}>
          <button lang={lang} aria-current={t === phrase ? "true" : undefined} onClick={() => choose(t)}>
            {t}
          </button>
        </li>
      ))}
    </ul>
  );

  const drill = (issue: PronIssue, count?: number) => (
    <details key={issue.id} className="drill">
      <summary>
        {issue.title}
        {count !== undefined && <span className="drill-count">{count}×</span>}
      </summary>
      <p className="muted">{issue.tip}</p>
      {sentences(issue.drills)}
    </details>
  );

  return (
    <>
      <header className="topbar">
        <h1>
          {APP_NAME} <span>· speak</span>
        </h1>
        <NavLinks />
      </header>

      <main className="speak-page">
        <section className="speak-stage" aria-label="Practise a sentence">
          {!phrase ? (
            <>
              <h2>Say it so people understand</h2>
              <p>
                Pick a sentence, listen, then say it. You&apos;ll see which words came through and which sounds to fix. The
                goal is to be understood, not to lose your accent.
              </p>
            </>
          ) : (
            <>
              <span className="label">Say this</span>
              <h2 className="speak-phrase" lang={lang} ref={phraseRef} tabIndex={-1}>
                <RubyText text={phrase} ruby={ruby} showFurigana={showFurigana} showRomaji={!!showRomaji} />
              </h2>
              <div className="speak-listen">
                <button onClick={() => listen(false)}>
                  <Icon name="sound" size={20} /> Listen
                </button>
                <button onClick={() => listen(true)}>
                  <Icon name="slow" size={20} /> Slower
                </button>
                {isJa && (
                  <>
                    <label className="muted">
                      <input type="checkbox" checked={showFurigana} onChange={(e) => setShowFurigana(e.target.checked)} />{" "}
                      Furigana
                    </label>
                    <label className="muted">
                      <input type="checkbox" checked={!!showRomaji} onChange={(e) => setShowRomaji(e.target.checked)} />{" "}
                      Romaji
                    </label>
                  </>
                )}
              </div>
              <HoldToTalk recorder={recorder} busy={busy} label="Tap and say it" />
              {(recorder.error || error) && (
                <p className="error-text" role="alert">
                  {recorder.error || error}
                </p>
              )}

              {result && (
                <div className="pron-result" aria-live="polite">
                  <p className="pron-summary">
                    {result.clear} of {result.total} {result.total === 1 ? "word" : "words"} came through clearly
                  </p>
                  <div className="pron-words" lang={lang}>
                    {result.words.map((w, i) =>
                      w.status ? (
                        <span key={i} className={`pron-word ${w.status}`}>
                          <Icon name={STATUS[w.status].icon} size={16} /> {w.text}
                          <span className="sr-only" lang="en">
                            {" "}
                            - {STATUS[w.status].label}
                          </span>
                        </span>
                      ) : (
                        <span key={i} className="pron-punct">
                          {w.text}
                        </span>
                      ),
                    )}
                  </div>
                  <ul className="pron-legend muted" aria-hidden="true">
                    {(["good", "close", "unclear"] as const)
                      .filter((k) => k !== "close" || result.method !== "beats")
                      .map((k) => (
                        <li key={k}>
                          <Icon name={STATUS[k].icon} size={14} /> {STATUS[k].label}
                        </li>
                      ))}
                  </ul>

                  {result.issues.slice(0, 2).map((issue) => (
                    <div key={issue.id} className="issue-card">
                      <h3>{issue.title}</h3>
                      <p>{issue.tip}</p>
                      <p className="muted">In: {issue.words?.join(", ")}</p>
                      {issue.drills.length > 0 && (
                        <>
                          <p className="muted">Practise it:</p>
                          {sentences(issue.drills)}
                        </>
                      )}
                    </div>
                  ))}
                  {result.issues.length === 0 && result.clear === result.total && (
                    <p>Every word came through. Try it a little faster, or pick a longer sentence.</p>
                  )}
                  <p className="muted">
                    What was heard: “{result.heard || "…"}”. {METHOD_NOTE[result.method]}
                  </p>
                </div>
              )}
            </>
          )}
        </section>

        <div className="speak-lists">
          {sounds.length > 0 && (
            <section>
              <h2 className="label">One sound at a time</h2>
              {sounds.map((s) => (
                <a key={s.id} className="sound-tile" href={coursePath(lang, "/sounds")}>
                  <b>{s.title}</b>
                  <span className="dim">A minute or two a day: hear it, make it, hear yourself.</span>
                </a>
              ))}
            </section>
          )}
          {practice && practice.weak.length > 0 && (
            <section>
              <h2 className="label">Sounds to work on</h2>
              {practice.weak.map((w) => drill(w, w.count))}
            </section>
          )}
          {practice && practice.from_deck.length > 0 && (
            <section>
              <h2 className="label">With words you know</h2>
              {sentences(practice.from_deck)}
            </section>
          )}
          {practice && practice.from_conversation.length > 0 && (
            <section>
              <h2 className="label">From your conversations</h2>
              {sentences(practice.from_conversation)}
            </section>
          )}
          <section>
            <h2 className="label">Your own sentence</h2>
            <form
              className="say-own"
              onSubmit={(e) => {
                e.preventDefault();
                if (custom.trim()) choose(custom.trim());
              }}
            >
              <input
                type="text"
                aria-label="A sentence to practise"
                lang={lang}
                value={custom}
                maxLength={200}
                placeholder={isJa ? "にほんごの ぶんを かいてください" : "Type a sentence…"}
                onChange={(e) => setCustom(e.target.value)}
              />
              <button type="submit" disabled={!custom.trim()}>
                Practise
              </button>
            </form>
          </section>
          {practice && (
            <section>
              <h2 className="label">Sound by sound</h2>
              {practice.drills.map((d) => drill(d))}
            </section>
          )}
        </div>
      </main>
    </>
  );
}
