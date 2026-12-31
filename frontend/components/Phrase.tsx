"use client";

import { useEffect, useRef, useState, type RefObject } from "react";
import Icon from "@/components/Icon";
import { Ear, HEAR, SAY } from "@/components/ReviewFace";
import { Md, Target } from "@/components/Target";
import { CardArt } from "@/components/Scene";
import { autoPlay, play } from "@/lib/learn";
import { useRomaji } from "@/lib/romaji";
import type { LText, PhraseCard, ReviewCard, Voice } from "@/lib/types";

function Listen({ lang, text, voice }: { lang: string; text: string; voice: Voice }) {
  return (
    <button className="icon-btn" aria-label={`Listen: ${text}`} onClick={() => play(lang, text, { voice })}>
      <Icon name="sound" size={20} />
    </button>
  );
}

/** The phrase itself, big, with its sound. */
function Line({ lang, phrase }: { lang: string; phrase: PhraseCard }) {
  const [romaji] = useRomaji();
  return (
    <div className="review-front phrase">
      <Target t={{ ...phrase.line, lang } as LText} showRoma={romaji === true} />
      <Listen lang={lang} text={phrase.line.text} voice={phrase.voice} />
    </div>
  );
}

/** What it means, and how it is put together: the part that shows word order and verbs at work. */
function Meaning({ lang, phrase }: { lang: string; phrase: PhraseCard }) {
  const [romaji] = useRomaji();
  const roma = romaji === true;
  return (
    <>
      <b className="phrase-en">{phrase.en}</b>
      {phrase.words.length > 1 && (
        <ul className="phrase-words" aria-label="Word by word">
          {phrase.words.map((w, i) => (
            <li key={i}>
              <Target t={w} showRoma={roma} />
              <small>{w.en}</small>
            </li>
          ))}
        </ul>
      )}
      {phrase.note && (
        <p>
          <Md text={phrase.note} />
        </p>
      )}
      {phrase.swaps.length > 0 && (
        <div className="phrase-swaps">
          <span className="label">You can also say</span>
          <ul>
            {phrase.swaps.map((s) => (
              <li key={s.text}>
                <Listen lang={lang} text={s.text} voice={phrase.voice} />
                <span>
                  <Target t={s} showRoma={roma} />
                  <small>{s.en}</small>
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </>
  );
}

/** A phrase met for the first time: look, listen and guess; then what it means. */
export function NewPhrase({ lang, phrase, at, of, onKeep }: {
  lang: string;
  phrase: PhraseCard;
  at: number;
  of: number;
  onKeep: () => Promise<boolean>;
}) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const back = useRef<HTMLDivElement>(null);
  useEffect(() => autoPlay(lang, phrase.line.text, { voice: phrase.voice }), [lang, phrase]);
  useEffect(() => {
    if (open) back.current?.focus();
  }, [open]);
  async function keep() {
    setBusy(true);
    setFailed(false);
    if (!(await onKeep())) {
      setFailed(true);
      setBusy(false);
    }
  }
  return (
    <>
      <section className="review-card new-phrase">
        <span className="label">
          New phrase {at} of {of}
        </span>
        <CardArt picture={phrase.picture} />
        <Line lang={lang} phrase={phrase} />
        {open ? (
          <div className="review-back" ref={back} tabIndex={-1}>
            <Meaning lang={lang} phrase={phrase} />
          </div>
        ) : (
          <p className="phrase-ask">Look at the picture and listen. What could it mean?</p>
        )}
      </section>
      {failed && (
        <p className="error-text" role="alert">
          That wasn&apos;t saved. Check your connection and try again.
        </p>
      )}
      {open ? (
        <button className="primary big-btn" disabled={busy} onClick={keep}>
          {at < of ? "Next phrase" : "Now try them"}
        </button>
      ) : (
        <button className="primary big-btn" onClick={() => setOpen(true)}>
          Show the meaning
        </button>
      )}
    </>
  );
}

/** A phrase that comes back, with less help each time: read, only heard, then said from its picture. */
export function PhraseReview({ lang, phrase, stage, revealed, words, hint, onWords, onHint, answerRef }: {
  lang: string;
  phrase: PhraseCard;
  stage: ReviewCard["stage"];
  revealed: boolean;
  /** They asked to see one they were to hear. */
  words: boolean;
  /** They asked for the picture, or for how one they were to say begins. */
  hint: boolean;
  onWords: () => void;
  onHint: () => void;
  answerRef: RefObject<HTMLDivElement | null>;
}) {
  const say = stage === SAY;
  const heard = stage === HEAR && !words && !revealed;
  const first = phrase.words[0];
  const task = say ? "Your turn: what would you say?" : heard ? "Listen. What does it mean?" : "What does it mean?";
  return (
    <section className="review-card">
      <span className="label">{revealed ? "Did you know it?" : task}</span>
      {(say || hint || revealed) && <CardArt picture={phrase.picture} />}
      {(say || revealed) && <p className="phrase-cue">{phrase.cue}</p>}
      {say && !revealed && hint && (
        <p className="phrase-hint">
          &ldquo;{phrase.en}&rdquo;
          {phrase.words.length > 1 && (
            <>
              {" "}
              It starts with <b lang={lang}>{first.text.replace(/[,.、。]$/, "")}</b>
            </>
          )}
        </p>
      )}
      {heard && <Ear onPlay={(slow) => play(lang, phrase.line.text, { slow, voice: phrase.voice })} onWords={onWords} />}
      {((!say && !heard) || revealed) && <Line lang={lang} phrase={phrase} />}
      {!revealed && !hint && (
        <button className="linklike phrase-hint-btn" onClick={onHint}>
          {say ? "Give me a hint" : "Hint: show the picture"}
        </button>
      )}
      {revealed && (
        <div className="review-back" ref={answerRef} tabIndex={-1}>
          <Meaning lang={lang} phrase={phrase} />
        </div>
      )}
    </section>
  );
}
