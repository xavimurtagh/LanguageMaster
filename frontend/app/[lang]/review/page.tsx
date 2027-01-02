"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import NavLinks from "@/components/NavLinks";
import { NewPhrase, PhraseReview } from "@/components/Phrase";
import ReviewFace, { SAY } from "@/components/ReviewFace";
import ReviewRest, { ReviewPause } from "@/components/ReviewRest";
import { api, ONLY_A_MOMENT, unreachable, within } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { autoPlay, playCard, stopAudio, timeZone } from "@/lib/learn";
import { anySaved, cardDone, cardsHere, keepGrade, sendDone } from "@/lib/offline";
import { soundOn } from "@/lib/sfx";
import { useCourse } from "@/lib/useCourse";
import type { PhraseCard, ReviewCard } from "@/lib/types";

// What each grade means, in words: the scheduler (FSRS) sets the next date from it.
const GRADES = [
  { rating: 1, name: "Again", hint: "I forgot" },
  { rating: 2, name: "Hard", hint: "it took a while" },
  { rating: 3, name: "Good", hint: "I knew it" },
  { rating: 4, name: "Easy", hint: "instantly" },
];

const A_SET = 20; // as many as the server gives at once

export default function ReviewPage() {
  const lang = useCourse();
  const [queue, setQueue] = useState<ReviewCard[] | null>(null);
  const [fresh, setFresh] = useState<PhraseCard[]>([]); // today's new phrases, met after what is due
  const [met, setMet] = useState(0); // how many of them are kept
  const [done, setDone] = useState(0); // in this set
  const [total, setTotal] = useState(0); // due when the set began, those after it too
  const [again, setAgain] = useState(false); // this set is today's new ones, for the second time
  const [paused, setPaused] = useState(false); // a set is finished, and there is more to do
  const [revealed, setRevealed] = useState(false);
  const [words, setWords] = useState(false); // show what was to be heard
  const [hint, setHint] = useState(false);
  const [away, setAway] = useState(false); // no connection: the cards kept on this device
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const answerRef = useRef<HTMLDivElement>(null);
  const showRef = useRef<HTMLButtonElement>(null);

  /** `more`: today's phrases are done and they want another handful. */
  const load = useCallback(async (more = false) => {
    setError(null);
    await within(sendDone(), ONLY_A_MOMENT).catch(() => undefined); // first, or they would be asked again
    try {
      const asked = Promise.all([
        api(`/api/review/due?lang=${lang}&tz=${timeZone()}`),
        api(`/api/phrases/new?lang=${lang}&tz=${timeZone()}${more ? "&more=true" : ""}`),
      ]);
      const [due, phrases] = await (anySaved() ? within(asked, ONLY_A_MOMENT) : asked);
      if (!due.ok || !phrases.ok) throw new Error();
      const got: { cards: ReviewCard[]; again: ReviewCard[]; total: number } = await due.json();
      const next: { phrases: PhraseCard[] } = await phrases.json();
      const second = got.cards.length === 0 && next.phrases.length === 0 && got.again.length > 0;
      const cards = second ? got.again : got.cards;
      setAway(false);
      setQueue(cards);
      setFresh(next.phrases);
      setMet(0);
      setTotal(got.total);
      setAgain(second);
      if (second) setPaused(true); // nothing has to be done: offer it
      return cards.length;
    } catch {
      const here = await cardsHere(lang);
      if (here) {
        setAway(true);
        setQueue(here.slice(0, A_SET));
        setFresh([]);
        setTotal(here.length);
        setAgain(false);
        return here.length;
      }
      setError("Couldn't load your cards. Check your connection and try again.");
      return 0;
    }
  }, [lang]);

  useEffect(() => {
    load();
  }, [load]);

  const current = paused ? undefined : queue?.[0];
  const helped = hint || words; // they needed the picture, or to see what was to be heard
  const phrase = paused || current || queue === null ? undefined : fresh[met];

  /** Seen for the first time: it joins the cards, and after the last one they are all asked. */
  async function keep(): Promise<boolean> {
    if (!phrase) return false;
    try {
      const resp = await api("/api/phrases/keep", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lang, id: phrase.id }),
      });
      if (!resp.ok) return false;
    } catch {
      return false;
    }
    if (met + 1 < fresh.length) setMet(met + 1);
    else {
      setQueue(null);
      setDone(0);
      await load();
    }
    return true;
  }

  const grade = useCallback(
    async (rating: number) => {
      if (!current || busy) return;
      setBusy(true);
      setError(null);
      const at = Date.now();
      const sent = async () => {
        const asked = api(`/api/review/grade`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ card_id: current.id, rating }),
        });
        const resp = await (anySaved() ? within(asked, ONLY_A_MOMENT) : asked);
        if (!resp.ok && !unreachable(resp)) return false;
        if (!resp.ok) throw new Error();
        await cardDone(lang, current.id, rating).catch(() => undefined);
        return true;
      };
      // Without a connection it is kept here, for someone who saves lessons, and sent later.
      const keep = async () => {
        const kept = await keepGrade(lang, current.id, rating, at);
        if (kept) setAway(true);
        return kept;
      };
      if (!(await (away ? keep() : sent().catch(keep)))) {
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
    [current, busy, queue, load, lang, away],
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
          {APP_NAME} <span>· cards</span>
        </h1>
        <NavLinks />
      </header>

      <main className="page-narrow cards-page">
        {away && queue !== null && (
          <p className="no-connection" role="status">
            <b>No connection.</b> These are the cards kept on this device. Your answers are kept too, and sent to your account later.
          </p>
        )}
        {queue === null && !error && <p className="muted">Loading…</p>}

        {queue === null && error && (
          <>
            <p className="error-text" role="alert">
              {error}
            </p>
            <button onClick={() => load()}>Try again</button>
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

        {phrase && <NewPhrase key={phrase.id} lang={lang} phrase={phrase} at={met + 1} of={fresh.length} onKeep={keep} />}

        {queue !== null && !paused && !current && !phrase && (
          <ReviewRest
            lang={lang}
            done={done}
            away={away}
            onMore={(phrases) => {
              setDone(0);
              return load(phrases);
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
            {current.phrase ? (
              <PhraseReview
                key={current.id}
                lang={lang}
                phrase={current.phrase}
                stage={current.stage}
                revealed={revealed}
                words={words}
                hint={hint}
                onWords={() => setWords(true)}
                onHint={() => setHint(true)}
                answerRef={answerRef}
              />
            ) : (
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
            )}
            {error && (
              <p className="error-text" role="alert">
                {error}
              </p>
            )}
            {revealed && helped && (
              <p className="review-advice" role="note">
                You needed some help, so choose <b>Hard</b> at most. The card comes back sooner, and next time you can
                do it from {current.stage === SAY ? "memory" : "the sound"} alone.
              </p>
            )}
            {revealed ? (
              <div className="review-grades">
                {GRADES.map((g) => (
                  <button
                    key={g.rating}
                    className={g.rating === (helped ? 2 : 3) ? "primary" : undefined}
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
