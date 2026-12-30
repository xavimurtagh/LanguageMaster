"use client";

import { useEffect, useRef, useState } from "react";
import Icon from "@/components/Icon";
import { SceneArt, pictureAt } from "@/components/Scene";
import { audioUrl, play, playThrough, stopAudio } from "@/lib/learn";
import { soundOn } from "@/lib/sfx";
import type { LessonItem } from "@/lib/types";

type ReplayItem = Extract<LessonItem, { kind: "replay" }>;
type State = "ready" | "playing" | "paused" | "asked" | "over";

const GAP = 450; // between two lines
const LATE = 600; // asking this soon after a line began is about the one before it

/** Then and now: a unit from the start again, in one go, at full speed and without its text.
 * Asking about a line stops the story, explains it, and counts; pausing doesn't. */
export default function Replay({ item, lang, onHelp, onHeard }: {
  item: ReplayItem;
  lang: string;
  onHelp: (line: number) => void;
  onHeard: () => void;
}) {
  const [state, setState] = useState<State>("ready");
  const [at, setAt] = useState(0); // the line, counted through all scenes
  const [silent, setSilent] = useState(false); // the sound wouldn't play
  const run = useRef(0); // the newest playing wins; leaving ends it
  const began = useRef(0);
  const mainRef = useRef<HTMLButtonElement>(null);

  const lines = item.scenes.flatMap((scene, s) => scene.lines.map((line, i) => ({ line, scene, s, i })));
  const now = lines[at];

  useEffect(
    () => () => {
      run.current += 1;
      stopAudio();
    },
    [],
  );
  useEffect(() => {
    if (state === "asked" || state === "paused") mainRef.current?.focus();
  }, [state]);

  async function playFrom(first: number) {
    const mine = ++run.current;
    setSilent(false);
    setState("playing");
    for (let i = first; i < lines.length; i++) {
      const { line } = lines[i];
      setAt(i);
      began.current = Date.now();
      const next = lines[i + 1]?.line;
      if (next) new Audio(audioUrl(lang, next.text ?? "", { voice: next.voice, fast: true })).preload = "auto";
      const loud = soundOn();
      const heard = await playThrough(lang, line.text ?? "", { voice: line.voice, fast: true });
      if (run.current !== mine) return;
      if (!heard) {
        // Without sound there is nothing to understand: say so, and count nothing. Unless they
        // have just switched the lesson's sound off: then it is a pause.
        setSilent(!loud || soundOn());
        setState("paused");
        return;
      }
      await new Promise((r) => setTimeout(r, GAP));
      if (run.current !== mine) return;
      if (next && loud && !soundOn()) {
        setAt(i + 1);
        setState("paused");
        return;
      }
    }
    setState("over");
    onHeard();
  }

  function halt(to: "paused" | "asked") {
    run.current += 1;
    stopAudio();
    setState(to);
  }

  function ask() {
    const about = at > 0 && Date.now() - began.current < LATE ? at - 1 : at;
    halt("asked");
    setAt(about);
    onHelp(about);
  }

  return (
    <div className="scene replay">
      <SceneArt picture={pictureAt(now.scene, now.i)} talking={state === "playing"} />
      {state === "ready" && (
        <>
          <p>
            Remember these people? This is everything they said in your first unit. Back then it was slower, and you had
            the text. Now it&apos;s at full speed, with no text.
          </p>
          <button className="scene-play primary" onClick={() => playFrom(0)}>
            <Icon name="sound" size={22} />
            Play it
          </button>
        </>
      )}
      {(state === "playing" || state === "paused" || state === "asked") && (
        <p className="dim">
          {now.s + 1} of {item.scenes.length}. {now.scene.setting}
        </p>
      )}
      {state === "playing" && (
        <>
          <button className="scene-play" onClick={ask}>
            What was that?
          </button>
          <button className="linklike scene-read" onClick={() => halt("paused")}>
            Pause
          </button>
        </>
      )}
      {state === "asked" && (
        <div className="said-bubble" role="status">
          <span className="speaker">{now.line.speaker}</span>
          <div className="replay-line">
            <b lang={lang}>{now.line.text}</b>
            <button className="icon-btn" aria-label="Hear it slower" onClick={() => play(lang, now.line.text ?? "", { voice: now.line.voice })}>
              <Icon name="sound" size={20} />
            </button>
          </div>
          <div className="dim">{now.line.en}</div>
        </div>
      )}
      {silent && (
        <p className="error-text" role="alert">
          The sound won&apos;t play. Check your connection and your volume, then go on.
        </p>
      )}
      {(state === "asked" || state === "paused") && (
        <button ref={mainRef} className="scene-play primary" onClick={() => playFrom(at)}>
          Go on
        </button>
      )}
      {state === "over" && <p role="status">That was the whole unit. Now three of those lines, by ear.</p>}
    </div>
  );
}
