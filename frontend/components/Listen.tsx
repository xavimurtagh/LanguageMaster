"use client";

import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import Icon from "@/components/Icon";
import ListenEnd from "@/components/ListenEnd";
import RubyText from "@/components/RubyText";
import { SceneArt } from "@/components/Scene";
import { APP_NAME } from "@/lib/brand";
import { COURSES, type CourseCode } from "@/lib/course";
import { play, stopAudio } from "@/lib/learn";
import { type Round, clock, heardLog, layOut, lineAt } from "@/lib/listen";
import { api } from "@/lib/api";
import type { ListenRound, Talk, TalkSound } from "@/lib/types";

type State = "ready" | "playing" | "paused" | "asked" | "over";

const LATE = 0.6; // asking this soon after a line began is about the one before it
const RUN_UP = 0.15; // a little before a line, so its first sound isn't lost
const SLOWER = 0.85;
const SPEED_KEY = "lm_listen_slower";

/** Makes the talks nobody has heard before, one after the other. The sounds, once all are there. */
function useSounds(lang: string, talks: Talk[]) {
  const [sounds, setSounds] = useState<(TalkSound | null)[]>(() => talks.map((t) => t.sound));
  const [failed, setFailed] = useState(false);
  const missing = sounds.indexOf(null);
  useEffect(() => {
    if (missing < 0 || failed) return;
    let live = true;
    api(`/api/listen/track?${new URLSearchParams({ lang, talk: talks[missing].id })}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((s: TalkSound) => live && setSounds((all) => all.map((x, i) => (i === missing ? s : x))))
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
    };
  }, [lang, talks, missing, failed]);
  return { sounds: missing < 0 ? (sounds as TalkSound[]) : null, made: missing, failed, retry: () => setFailed(false) };
}

/** A few minutes of what they know, as one sound, so that it goes on with the screen off. Nothing
 * to read, unless they ask: then it stops, shows the line, says it slowly, and goes on from there. */
export default function Listen({ round: given, lang, onMore }: { round: ListenRound; lang: CourseCode; onMore: () => void }) {
  const { talks } = given;
  const { sounds, made, failed, retry } = useSounds(lang, talks);
  const round = useMemo(() => sounds && layOut(lang, talks, sounds), [lang, talks, sounds]);
  const audio = useRef<HTMLAudioElement>(null);
  const [state, setState] = useState<State>("ready");
  const [time, setTime] = useState(0);
  const [about, setAbout] = useState(0); // the line they asked about
  const [helped, setHelped] = useState<ReadonlySet<number>>(new Set());
  const [waiting, setWaiting] = useState(false); // for the connection
  const patience = useRef<ReturnType<typeof setTimeout>>(undefined); // a jump waits a moment too
  const [silent, setSilent] = useState(false); // the sound wouldn't play
  const [minutes, setMinutes] = useState<number | null>(null);
  const [slower, setSlower] = useState(!given.natural);
  const heard = useRef(new Set<number>()); // talks heard to their end
  const skipped = useRef(new Set<number>());
  const send = useMemo(() => heardLog(lang), [lang]);
  const mainRef = useRef<HTMLButtonElement>(null);

  useLayoutEffect(() => {
    // before anything shows: the other speed was marked for a moment
    try {
      const chosen = localStorage.getItem(SPEED_KEY);
      if (chosen) setSlower(chosen === "1");
    } catch {} // storage off: the speed that fits the unit they are in
  }, []);
  useEffect(() => {
    if (audio.current) audio.current.playbackRate = slower ? SLOWER : 1;
  }, [slower, state]);
  useEffect(() => {
    if (state === "asked") mainRef.current?.focus();
  }, [state]);
  useEffect(() => {
    const again = () => void send().then((m) => m !== null && setMinutes(m));
    window.addEventListener("online", again);
    return () => {
      window.removeEventListener("online", again);
      clearTimeout(patience.current);
      stopAudio();
    };
  }, [send]);

  const at = round ? lineAt(round, time) : 0;
  const now = round?.lines[at] ?? null;
  const talk = talks[now?.talk ?? 0];

  function start(from?: number) {
    const a = audio.current;
    if (!a) return;
    stopAudio(); // the slow line, if it is still being said
    setSilent(false);
    const lost = a.error !== null;
    if (lost) a.load(); // it gave up on the connection: ask again, and go on where it was
    if (lost || from !== undefined) {
      a.currentTime = from ?? time;
      setTime(from ?? time);
    }
    a.playbackRate = slower ? SLOWER : 1;
    a.play().catch((e: DOMException) => {
      if (e.name === "AbortError") return; // paused again before it began
      setSilent(true);
      setState("paused");
    });
  }

  /** Notes every talk whose end has gone by. With the screen off this may come late, not wrong. */
  function note(t: number) {
    round?.talks.forEach((x, i) => {
      if (t < x.to - 0.1 || heard.current.has(i) || skipped.current.has(i)) return;
      heard.current.add(i);
      const asked = [...helped].filter((l) => round.lines[l].talk === i).length;
      void send({ talk: x.talk.id, helped: asked }).then((m) => m !== null && setMinutes(m));
    });
  }

  function ask() {
    const a = audio.current;
    if (!a || !round) return;
    a.pause();
    const i = lineAt(round, a.currentTime);
    const l = round.lines[i];
    const early = a.currentTime - l.from < LATE && round.lines[i - 1]?.talk === l.talk;
    const line = early ? i - 1 : i;
    setAbout(line);
    setHelped((h) => new Set(h).add(line));
    setState("asked");
    play(lang, round.lines[line].text ?? "", { voice: round.lines[line].voice });
  }

  const goOn = () => start(state === "asked" && round ? round.lines[about].from - RUN_UP : undefined);

  /** Once more: the line being said, or the one before if it has only just begun. */
  function again() {
    const a = audio.current;
    if (!a || !round) return;
    const i = lineAt(round, a.currentTime);
    start(Math.max(0, round.lines[a.currentTime - round.lines[i].from < LATE ? Math.max(0, i - 1) : i].from - RUN_UP));
  }

  function skip() {
    const a = audio.current;
    if (!a || !round || !now) return;
    if (!heard.current.has(now.talk)) skipped.current.add(now.talk);
    const next = round.talks[now.talk + 1];
    if (next) return start(next.from);
    a.pause();
    setState("over");
  }

  function ended() {
    note(Infinity);
    setState("over");
  }

  // The buttons on the lock screen and on headphones.
  const hands = useRef({ goOn, again, skip });
  hands.current = { goOn, again, skip };
  useEffect(() => {
    if (!("mediaSession" in navigator)) return;
    const on = (what: MediaSessionAction, how: (() => void) | null) => {
      try {
        navigator.mediaSession.setActionHandler(what, how);
      } catch {} // a button this browser doesn't know
    };
    on("play", () => hands.current.goOn());
    on("pause", () => audio.current?.pause());
    on("previoustrack", () => hands.current.again());
    on("nexttrack", () => hands.current.skip());
    return () => {
      for (const what of ["play", "pause", "previoustrack", "nexttrack"] as const) on(what, null);
      navigator.mediaSession.metadata = null;
    };
  }, []);
  useEffect(() => {
    if ("mediaSession" in navigator && "MediaMetadata" in window)
      navigator.mediaSession.metadata = new MediaMetadata({ title: talk.title, artist: APP_NAME, album: `${COURSES[lang].name}, unit ${talk.unit}` });
  }, [talk, lang]);

  const pickSpeed = useCallback((s: boolean) => {
    setSlower(s);
    try {
      localStorage.setItem(SPEED_KEY, s ? "1" : "0");
    } catch {} // for this round only
  }, []);

  if (state === "over" && round)
    return <ListenEnd round={round} heard={heard.current} helped={helped} minutes={minutes} lang={lang} onMore={onMore} />;

  const length = round ? round.seconds / (slower ? SLOWER : 1) : null;
  const line = state === "asked" && round ? round.lines[about] : null;
  const picture = (line ?? now ?? talk.lines[0]).picture;
  const talking = state === "playing" && !waiting && now !== null && time >= now.from - 0.1 && time < now.to;

  return (
    <section className="listen">
      {round && (
        <audio
          ref={audio}
          src={round.url}
          preload="auto"
          onPlay={() => setState("playing")}
          onPause={() => setState((s) => (s === "playing" ? "paused" : s))}
          onTimeUpdate={(e) => {
            setTime(e.currentTarget.currentTime);
            note(e.currentTarget.currentTime);
          }}
          onWaiting={() => {
            clearTimeout(patience.current);
            patience.current = setTimeout(() => setWaiting(true), 800);
          }}
          onPlaying={() => {
            clearTimeout(patience.current);
            setWaiting(false);
          }}
          onEnded={ended}
          onError={() => state !== "ready" && setSilent(true)}
        />
      )}
      <SceneArt picture={picture} talking={talking} />
      {state === "ready" ? (
        <>
          <h2>Listen</h2>
          <p>
            {length ? `About ${count(length)}` : "A few minutes"} of talk from units you know, without the text. For the
            bus, the walk or the dishes: it goes on with the screen off.
          </p>
          {round || failed ? null : (
            <p className="dim" role="status">
              Getting the voices ready: {made + 1} of {talks.length}. This takes a moment, and only the first time.
            </p>
          )}
          {failed ? (
            <>
              <p className="error-text" role="alert">
                The sound couldn&apos;t be loaded. Check your connection and try again.
              </p>
              <button className="listen-main" onClick={retry}>
                Try again
              </button>
            </>
          ) : (
            <button className="listen-main primary" disabled={!round} onClick={() => start(0)}>
              <Icon name="play" size={34} />
              Play
            </button>
          )}
        </>
      ) : (
        <>
          <div className="listen-now">
            {line ? (
              <div className="said-bubble listen-line" role="status">
                <span className="speaker">{line.speaker}</span>
                <div className="replay-line">
                  <b lang={lang}>
                    <RubyText text={line.text ?? ""} ruby={line.ruby ?? undefined} showFurigana showRomaji={false} />
                  </b>
                  <button className="icon-btn" aria-label="Hear it slowly" onClick={() => play(lang, line.text ?? "", { voice: line.voice })}>
                    <Icon name="sound" size={20} />
                  </button>
                </div>
                <div className="dim">{line.en}</div>
              </div>
            ) : (
              <>
                <div className="listen-where">
                  <b>{talk.title}</b>
                  <span>
                    {talk.setting || (talk.kind === "story" ? "A story" : "A conversation")} · Unit {talk.unit}
                  </span>
                </div>
                {round && <Way round={round} time={time} waiting={waiting && state === "playing"} />}
              </>
            )}
          </div>
          {silent && (
            <p className="error-text" role="alert">
              The sound won&apos;t play. Check your connection and your volume, then go on.
            </p>
          )}
          {state === "playing" ? (
            <button className="listen-main" onClick={ask}>
              Wait, what?
            </button>
          ) : (
            <button ref={mainRef} className="listen-main primary" onClick={goOn}>
              <Icon name="play" size={34} />
              Go on
            </button>
          )}
          <div className="listen-tools">
            <button onClick={again}>
              <Icon name="again" size={26} />
              Say it again
            </button>
            <button onClick={() => audio.current?.pause()} disabled={state !== "playing"}>
              <Icon name="pause" size={26} />
              Pause
            </button>
            <button onClick={skip}>
              <Icon name="next" size={26} />
              {round && now && now.talk === round.talks.length - 1 ? "Finish" : "Next one"}
            </button>
          </div>
        </>
      )}
      <fieldset className="listen-speed">
        <legend>Speed</legend>
        {([true, false] as const).map((s) => (
          <label key={String(s)} className={slower === s ? "on" : undefined}>
            <input type="radio" name="speed" checked={slower === s} onChange={() => pickSpeed(s)} />
            {s ? "A bit slower" : "As people talk"}
          </label>
        ))}
      </fieldset>
      {state === "ready" && (
        <p className="dim">
          Lost? Tap “Wait, what?”: it stops, shows you the line and says it slowly. With headphones on, the back button says
          the last line again.
        </p>
      )}
    </section>
  );
}

/** How far they are, a piece for every talk. */
function Way({ round, time, waiting }: { round: Round; time: number; waiting: boolean }) {
  return (
    <div className="listen-way">
      <div
        className="listen-bar"
        role="progressbar"
        aria-label="How far you are"
        aria-valuemin={0}
        aria-valuemax={Math.round(round.seconds)}
        aria-valuenow={Math.round(time)}
        aria-valuetext={`${clock(time)} of ${clock(round.seconds)}`}
      >
        {round.talks.map((x) => (
          <i key={x.talk.id} style={{ flexGrow: x.to - x.from }}>
            <i style={{ width: `${Math.min(1, Math.max(0, (time - x.from) / (x.to - x.from))) * 100}%` }} />
          </i>
        ))}
      </div>
      {waiting ? <span role="status">Waiting for the connection…</span> : <span aria-hidden="true">{clock(round.seconds - time)} left</span>}
    </div>
  );
}

function count(seconds: number): string {
  const m = Math.round(seconds / 60);
  return m <= 1 ? "a minute" : `${m} minutes`;
}
