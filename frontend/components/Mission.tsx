"use client";

import { useCallback, useEffect, useRef, useState, type RefObject } from "react";
import HoldToTalk from "@/components/HoldToTalk";
import HearYourself, { useOwnVoice } from "@/components/HearYourself";
import Icon from "@/components/Icon";
import { SceneArt } from "@/components/Scene";
import { api, errorText, unreachable } from "@/lib/api";
import { autoPlay, play } from "@/lib/learn";
import { useRecorder } from "@/lib/useRecorder";
import type { LessonItem, MissionTurn } from "@/lib/types";

type MissionItem = Extract<LessonItem, { kind: "mission" }>;

/** A conversation without a script. What the learner says decides what comes next; they hear
 * the other person first, and the text, its meaning and the words to say are one tap away.
 * `skip`: filled in for the player's own Skip button, once the conversation has `started`. */
export default function Mission({ item, lang, skip, onStart, onDone }: {
  item: MissionItem;
  lang: string;
  skip: RefObject<() => void>;
  onStart: () => void;
  onDone: () => void;
}) {
  const [at, setAt] = useState<string | null>(null); // the turn; null: not started
  const [reached, setReached] = useState<Set<string>>(new Set());
  const [show, setShow] = useState<Set<"text" | "meaning" | "words" | "typing">>(new Set());
  const [heard, setHeard] = useState<string | null>(null); // not understood
  const [said, setSaid] = useState<string | null>(null); // understood, on the turn before
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [alone, setAlone] = useState({ turns: 0, helped: 0 });
  const [unheard, setUnheard] = useState(false); // no connection: they compare it themselves
  const everUnheard = useRef(false);
  const own = useOwnVoice();
  const turn = item.turns.find((t) => t.id === at);
  const ended = at === "end";
  const goalRef = useRef<HTMLParagraphElement>(null);
  const asking = useRef(0); // goes up when they move on: an answer still being checked no longer counts
  useEffect(
    () => () => {
      asking.current += 1;
    },
    [],
  );

  const speaker: MissionTurn | MissionItem["ending"] = turn ?? item.ending;
  const reveal = (what: "text" | "meaning" | "words" | "typing") => setShow((s) => new Set(s).add(what));

  const enter = useCallback(
    (go: string) => {
      const next = item.turns.find((t) => t.id === go) ?? item.ending;
      setAt(go);
      setReached((r) => new Set(r).add(go));
      setShow(new Set());
      setHeard(null);
      setTyped("");
      setUnheard(false);
      own.forget();
      autoPlay(lang, next.text ?? "", { voice: next.voice });
      if (go === "end") onDone();
      else setTimeout(() => goalRef.current?.focus({ preventScroll: true }), 0);
    },
    [item, lang, onDone],
  );

  const answer = useCallback(
    async (body: ArrayBuffer | string, type = "") => {
      if (!turn) return;
      const mine = ++asking.current;
      setBusy(true);
      setError(null);
      setUnheard(false);
      own.forget();
      try {
        const url = `/api/learn/mission/${item.unit}/${turn.id}`;
        const resp =
          typeof body === "string"
            ? await api(`${url}?${new URLSearchParams({ text: body })}`, { method: "POST" })
            : await api(url, { method: "POST", body });
        if (unreachable(resp)) throw new Error();
        const problem = resp.ok ? null : await errorText(resp);
        const r: { heard: string; go: string | null } | null = resp.ok ? await resp.json() : null;
        if (asking.current !== mine) return;
        if (!r) {
          setError(problem);
          return;
        }
        if (r.go) {
          setSaid(r.heard);
          setAlone((a) => ({ turns: a.turns + 1, helped: a.helped + Number(show.has("words")) }));
          enter(r.go);
        } else {
          setHeard(r.heard);
          autoPlay(lang, item.again, { voice: turn.voice });
        }
      } catch {
        if (asking.current !== mine) return;
        // Nobody to answer them: the words to compare with, and on they go.
        everUnheard.current = true;
        setUnheard(true);
        if (typeof body !== "string") own.keep(body, type);
        reveal("words");
      } finally {
        if (asking.current === mine) setBusy(false);
      }
    },
    [turn, item, lang, show, enter],
  );
  const rec = useRecorder(answer);

  // On a phone the picture and the goals fill the screen: bring what they can do now into view.
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (at === null) return;
    box.current?.lastElementChild?.scrollIntoView({ block: "nearest" });
    // With large text not all of it fits: then what to say comes first, unless there is an answer to read.
    if (heard === null && !error && !rec.error) goalRef.current?.scrollIntoView({ block: "nearest" });
  }, [at, show, heard, error, rec.error]);

  useEffect(() => {
    skip.current = () => {
      if (!turn) return;
      asking.current += 1;
      rec.cancel();
      setBusy(false);
      setError(null);
      setSaid(null);
      setAlone((a) => ({ turns: a.turns + 1, helped: a.helped + 1 }));
      enter(turn.go);
    };
  });

  const goals = (
    <ul className="task-goals">
      {item.goals.map((g) => (
        <li key={g.at} className={reached.has(g.at) ? "done" : undefined}>
          <span className="task-tick">{reached.has(g.at) && <Icon name="check" size={16} />}</span>
          {g.text}
          {reached.has(g.at) && <span className="sr-only"> (done)</span>}
        </li>
      ))}
    </ul>
  );

  if (at === null)
    return (
      <div className="task">
        <SceneArt picture={{ art: item.art, time: null, who: [item.turns[0].speaker], speaker: item.turns[0].speaker }} />
        <p>{item.setting}</p>
        {goals}
        <button className="primary scene-play" onClick={() => {
            onStart();
            enter(item.turns[0].id);
          }}>
          Start
        </button>
      </div>
    );

  return (
    <div className="task" ref={box}>
      <SceneArt picture={{ art: item.art, time: null, who: [speaker.speaker], speaker: speaker.speaker }} talking={!ended} />
      {goals}
      {said && (
        <p className="task-said">
          <span className="label">You</span> <span lang={lang}>{said}</span>
        </p>
      )}
      <div className="said-bubble">
        <span className="speaker">{speaker.speaker}</span>
        <span className="audio-btns">
          <button className="icon-btn" aria-label={`Hear ${speaker.speaker} again`} onClick={() => play(lang, speaker.text ?? "", { voice: speaker.voice })}>
            <Icon name="sound" size={20} />
          </button>
          <button className="icon-btn slow-btn" aria-label={`Hear ${speaker.speaker} slowly`} onClick={() => play(lang, speaker.text ?? "", { slow: true, voice: speaker.voice })}>
            Slow
          </button>
        </span>
        {show.has("text") || ended ? <span lang={lang}>{speaker.text}</span> : null}
        {show.has("meaning") || ended ? (
          <span className="dim">{speaker.en}</span>
        ) : (
          <button className="linklike" onClick={() => reveal(show.has("text") ? "meaning" : "text")}>
            {show.has("text") ? "What does it mean?" : "Show the text"}
          </button>
        )}
      </div>
      {ended ? (
        <p className="say-goal" role="status">
          You did it.{" "}
          {everUnheard.current
            ? "Do it again with a connection, and they'll answer what you say."
            : alone.helped === 0
            ? "And without looking at the words once."
            : `${alone.turns - alone.helped} of ${alone.turns} answers were all your own.`}
        </p>
      ) : (
        turn && (
          <>
            <p className="say-goal" ref={goalRef} tabIndex={-1}>
              <span className="label">Your turn, in your own words</span>
              {turn.say}
            </p>
            {show.has("words") ? (
              <div className="prompt-text">
                <span className="target" lang={lang}>
                  {turn.reply.text}
                </span>
                <button className="icon-btn" aria-label="Hear it" onClick={() => play(lang, turn.reply.text ?? "")}>
                  <Icon name="sound" size={20} />
                </button>
              </div>
            ) : (
              <button
                className="show-how"
                onClick={() => {
                  reveal("words");
                  autoPlay(lang, turn.reply.text ?? "");
                }}
              >
                Show me the words
              </button>
            )}
            <HoldToTalk recorder={rec} busy={busy} label={unheard ? "Say it again" : heard !== null ? "Try again" : "Tap and say it"} quiet={unheard} />
            {unheard &&
              (own.mine ? (
                <HearYourself mine={own.mine} onModel={() => play(lang, turn.reply.text ?? "")} />
              ) : (
                <p role="status">No connection, so this can&apos;t be checked. Compare it with the words above.</p>
              ))}
            {unheard && (
              <button
                className="primary"
                onClick={() => {
                  setSaid(null);
                  setAlone((a) => ({ ...a, turns: a.turns + 1 }));
                  enter(turn.go);
                }}
              >
                Go on
              </button>
            )}
            {(rec.error || error) && <div className="error small">{rec.error || error}</div>}
            {heard !== null && (
              <p className="task-again" role="status">
                {turn.speaker} didn&apos;t get that{heard ? <>: “<span lang={lang}>{heard}</span>”</> : null}. Try a whole sentence, or look at the words.
              </p>
            )}
            {show.has("typing") ? (
              <form
                className="task-type"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (typed.trim() && !busy) void answer(typed.trim());
                }}
              >
                <input value={typed} onChange={(e) => setTyped(e.target.value)} lang={lang} maxLength={200} autoFocus aria-label="Type your answer" autoComplete="off" autoCapitalize="off" spellCheck={false} />
                <button disabled={!typed.trim() || busy}>Send</button>
              </form>
            ) : (
              <button className="linklike" onClick={() => reveal("typing")}>
                Type it instead
              </button>
            )}
          </>
        )
      )}
    </div>
  );
}
