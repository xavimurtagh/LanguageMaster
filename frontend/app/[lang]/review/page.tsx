"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import NavLinks from "@/components/NavLinks";
import ReviewFace, { SAY } from "@/components/ReviewFace";
import ReviewRest, { ReviewPause } from "@/components/ReviewRest";
import { api } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { autoPlay, playCard, stopAudio } from "@/lib/learn";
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
  const [total, setTotal] = useState(0); // due when the set began, those after it too
  const [again, setAgain] = useState(false); // this set is today's new ones, for the second time
  const [paused, setPaused] = useState(false); // a set is finished, and there is more to do
  const [revealed, setRevealed] = useState(false);
  const [words, setWords] = useState(false); // show what was to be heard
  const [hint, setHint] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const answerRef = useRef<HTMLDivElement>(null);
  const showRef = useRef<HTMLButtonElement>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const resp = await api(`/api/review/due?lang=${lang}`);
      if (!resp.ok) throw new Error();
      const got: { cards: ReviewCard[]; again: ReviewCard[]; total: number } = await resp.json();
      const second = got.cards.length === 0 && got.again.length > 0;
      const cards = second ? got.again : got.cards;
      setQueue(cards);
      setTotal(got.total);
      setAgain(second);
      if (second) setPaused(true); // nothing has to be done: offer it
      return cards.length;
    } catch {
      setError("Couldn't load your cards. Check your connection and try again.");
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
      setWords(false);
      setHint(false);
      setDone((n) => n + 1);
      // After the last one the list is unknown again (not empty) until the server answers.
      setQueue((q) => (q && !last ? q.slice(1) : null));
      if (last && (await load()) > 0) setPaused(true); // more are due: ask, don't just go on
      setBusy(false);
    },
    [current, busy, queue, load],
  );

  // Hear the card with the question, and its example with the answer; one they say, only after.
  useEffect(() => {
    if (current && current.stage !== SAY && soundOn()) playCard(lang, current);
  }, [current, lang]);
  useEffect(() => {
    if (!revealed || !current) return;
    if (current.stage === SAY) {
      if (soundOn()) playCard(lang, current);
    } else if (current.example) autoPlay(lang, current.example);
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
          <ReviewPause
            lang={lang}
            done={done}
            left={again ? queue.length : total}
            again={again}
            onGo={() => {
              setDone(0);
              setPaused(false);
            }}
          />
        )}

        {queue !== null && !paused && !current && (
          <ReviewRest
            lang={lang}
            done={done}
            onMore={() => {
              setDone(0);
              return load();
            }}
          />
        )}

        {current && queue && (
          <>
            <div className="review-top">
              <div
                className="meter"
                role="progressbar"
                aria-label="Cards reviewed"
                aria-valuemin={0}
                aria-valuemax={done + queue.length}
                aria-valuenow={done}
              >
                <b style={{ width: `${(100 * done) / (done + queue.length)}%` }} />
              </div>
              <span>{queue.length} to go</span>
            </div>
            <ReviewFace
              key={current.id}
              card={current}
              lang={lang}
              revealed={revealed}
              words={words}
              hint={hint}
              onWords={() => setWords(true)}
              onHint={() => setHint(true)}
              answerRef={answerRef}
            />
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
                {current.stage === SAY ? "I've said it: check" : "Show answer"}
              </button>
            )}
          </>
        )}
      </main>
    </>
  );
}
