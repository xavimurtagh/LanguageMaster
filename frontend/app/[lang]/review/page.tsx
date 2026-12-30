"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Icon from "@/components/Icon";
import { AnkiAtRest } from "@/components/Anki";
import { SceneArt } from "@/components/Scene";
import NavLinks from "@/components/NavLinks";
import { api } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { COURSES, coursePath } from "@/lib/course";
import { autoPlay, deckFile, playCard, stopAudio } from "@/lib/learn";
import { soundOn } from "@/lib/sfx";
import { useCourse } from "@/lib/useCourse";
import type { ReviewCard } from "@/lib/types";

// What each grade means, in words: the scheduler (FSRS) sets the next date from it.
const GRADES = [
  { rating: 1, name: "Again", hint: "I forgot" },
  { rating: 2, name: "Hard", hint: "it took a while" },
  { rating: 3, name: "Good", hint: "I knew it" },
  { rating: 4, name: "Easy", hint: "instantly" },
];

export default function ReviewPage() {
  const lang = useCourse();
  const [queue, setQueue] = useState<ReviewCard[] | null>(null);
  const [done, setDone] = useState(0); // in this set
  const [paused, setPaused] = useState(false); // a set is finished, and more words are due
  const [revealed, setRevealed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const answerRef = useRef<HTMLDivElement>(null);
  const showRef = useRef<HTMLButtonElement>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const resp = await api(`/api/review/due?lang=${lang}`);
      if (!resp.ok) throw new Error();
      const cards: ReviewCard[] = (await resp.json()).cards;
      setQueue(cards);
      return cards.length;
    } catch {
      setError("Couldn't load your words. Check your connection and try again.");
      return 0;
    }
  }, [lang]);

  useEffect(() => {
    load();
  }, [load]);

  const current = paused ? undefined : queue?.[0];

  const grade = useCallback(
    async (rating: number) => {
      if (!current || busy) return;
      setBusy(true);
      setError(null);
      try {
        const resp = await api(`/api/review/grade`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ card_id: current.id, rating }),
        });
        if (!resp.ok) throw new Error();
      } catch {
        setError("That wasn't saved. Check your connection and choose again.");
        setBusy(false);
        return;
      }
      const last = queue?.length === 1;
      setRevealed(false);
      setDone((n) => n + 1);
      // After the last one the list is unknown again (not empty) until the server answers.
      setQueue((q) => (q && !last ? q.slice(1) : null));
      if (last && (await load()) > 0) setPaused(true); // more are due: ask, don't just go on
      setBusy(false);
    },
    [current, busy, queue, load],
  );

  // Hear the word with the question, and its example with the answer.
  useEffect(() => {
    if (current && soundOn()) playCard(lang, current);
  }, [current, lang]);
  useEffect(() => {
    if (revealed && current?.example) autoPlay(lang, current.example);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [revealed]);
  useEffect(() => () => stopAudio(), []);

  // Keep the keyboard in the card: to the answer when it opens, back to the button after.
  useEffect(() => {
    if (revealed) answerRef.current?.focus();
    else if (done > 0) showRef.current?.focus();
  }, [revealed, done]);

  useEffect(() => {
    if (!revealed) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey || e.repeat) return;
      const g = GRADES.find((x) => String(x.rating) === e.key);
      if (g) grade(g.rating);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [revealed, grade]);

  return (
    <>
      <header className="topbar">
        <h1>
          {APP_NAME} <span>· review</span>
        </h1>
        <NavLinks />
      </header>

      <main className="page-narrow">
        {queue === null && !error && <p className="muted">Loading…</p>}

        {queue === null && error && (
          <>
            <p className="error-text" role="alert">
              {error}
            </p>
            <button onClick={load}>Try again</button>
          </>
        )}

        {queue !== null && paused && (
          <section className="calm-end">
            <span className="label">{done} reviewed</span>
            <h2>Good place for a break</h2>
            <p>
              {queue.length === 1 ? "One more word is" : `${queue.length >= 20 ? "At least 20" : queue.length} more words are`}{" "}
              ready. They&apos;ll wait if you&apos;d rather stop here.
            </p>
            <button
              className="primary big-btn"
              onClick={() => {
                setDone(0);
                setPaused(false);
              }}
            >
              Keep going
            </button>
            <a className="button big-btn" href={coursePath(lang)}>
              Back to {COURSES[lang].way}
            </a>
          </section>
        )}

        {queue !== null && !paused && !current && (
          <section className="calm-end">
            <span className="label">{done > 0 ? `${done} reviewed` : "Nothing due"}</span>
            <h2>All caught up</h2>
            <p>Words come back here just before you&apos;d forget them. New ones arrive with each lesson.</p>
            <a className="button primary big-btn" href={coursePath(lang)}>
              Go to your next lesson
            </a>
            <AnkiAtRest
              lang={lang}
              onMore={() => {
                setDone(0);
                return load();
              }}
            />
          </section>
        )}

        {current && queue && (
          <>
            <div className="review-top">
              <div
                className="meter"
                role="progressbar"
                aria-label="Words reviewed"
                aria-valuemin={0}
                aria-valuemax={done + queue.length}
                aria-valuenow={done}
              >
                <b style={{ width: `${(100 * done) / (done + queue.length)}%` }} />
              </div>
              <span>{queue.length} to go</span>
            </div>
            <section className="review-card" key={current.id}>
              <span className="label">{revealed ? "Did you know it?" : "Say what it means, then check"}</span>
              {current.picture && <SceneArt picture={current.picture} />}
              <div className={`review-front${current.picture ? " line" : ""}`}>
                <span lang={lang}>{current.term}</span>
                <button
                  className="icon-btn"
                  aria-label={`Listen: ${current.term}`}
                  onClick={() => playCard(lang, current)}
                >
                  <Icon name="sound" size={20} />
                </button>
              </div>
              {current.reading && current.reading !== current.term && (
                <div className="review-reading" lang={lang}>
                  {current.reading}
                </div>
              )}
              {revealed && (
                <div className="review-back" ref={answerRef} tabIndex={-1}>
                  <b>{current.meaning_en}</b>
                  {current.example && <p lang={lang}>{current.example}</p>}
                  {/* With the answer, not the question: in many decks the picture gives the word away. */}
                  {current.image && <img className="deck-picture" src={deckFile(current.image)} alt="From your deck" />}
                </div>
              )}
            </section>
            {error && (
              <p className="error-text" role="alert">
                {error}
              </p>
            )}
            {revealed ? (
              <div className="review-grades">
                {GRADES.map((g) => (
                  <button
                    key={g.rating}
                    className={g.rating === 3 ? "primary" : undefined}
                    disabled={busy}
                    onClick={() => grade(g.rating)}
                  >
                    <b>{g.name}</b>
                    <small>{g.hint}</small>
                  </button>
                ))}
              </div>
            ) : (
              <button className="primary big-btn" ref={showRef} disabled={busy} onClick={() => setRevealed(true)}>
                Show answer
              </button>
            )}
          </>
        )}
      </main>
    </>
  );
}
