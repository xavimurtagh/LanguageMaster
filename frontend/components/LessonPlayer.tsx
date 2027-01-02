"use client";

import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { flushSync } from "react-dom";
import Figure from "@/components/Figure";
import HearYourself, { useOwnVoice } from "@/components/HearYourself";
import HoldToTalk from "@/components/HoldToTalk";
import Icon from "@/components/Icon";
import Mission from "@/components/Mission";
import { Portrait, SceneArt, SceneCard } from "@/components/Scene";
import LessonDone, { NextStep } from "@/components/LessonDone";
import Replay from "@/components/Replay";
import ThenNow from "@/components/ThenNow";
import { Furi, FuriganaContext, Md, Target } from "@/components/Target";
import { checkHere } from "@/lib/answers";
import { api, errorText, ONLY_A_MOMENT, unreachable, within } from "@/lib/api";
import { COURSES, coursePath, isCourse } from "@/lib/course";
import { useCourse } from "@/lib/useCourse";
import { autoPlay, autoPlayAll, play, playAll, stopAudio } from "@/lib/learn";
import { keepDone, rememberCourse } from "@/lib/offline";
import { useRomaji } from "@/lib/romaji";
import { chime, setSoundOn, soundOn } from "@/lib/sfx";
import { useRecorder } from "@/lib/useRecorder";
import type { CheckResult, Course, LText, Lesson, LessonInfo, LessonItem, LessonPlace, PronAssessment, Voice } from "@/lib/types";

// "error": the answer couldn't be checked (no connection); nothing is counted.
type Tone = "right" | "almost" | "wrong" | "error";
type Feedback = { tone: Tone; title: string; answer?: string; roma?: string | null; note?: string; form?: string | null; audio?: LText; said?: LText; pic?: string };

const SHEET: Record<Tone, { title: string; icon: "check" | "almost" | "cross" }> = {
  right: { title: "Right", icon: "check" },
  almost: { title: "Almost", icon: "almost" },
  wrong: { title: "Not yet", icon: "cross" },
  error: { title: "Couldn't check that", icon: "cross" },
};

function Audio({ lang, text, label = "Play", voice, by }: { lang: string; text: string; label?: string; voice?: Voice; by?: Voice }) {
  return (
    <span className="audio-btns">
      <button className="icon-btn" aria-label={label} title="Listen" onClick={() => play(lang, text, { voice, by })}>
        <Icon name="sound" size={20} />
      </button>
      <button className="icon-btn slow-btn" aria-label={`${label} slowly`} onClick={() => play(lang, text, { slow: true, voice, by })}>
        Slow
      </button>
    </span>
  );
}

/** What is said aloud once a question is answered, right or wrong: the whole sentence if
 * there is one, else the right answer, else the question. */
function aloud(item: LessonItem): LText | undefined {
  if (item.full?.text) return item.full;
  if (item.kind !== "choose") return undefined;
  const right = item.choices[item.answer];
  if (right.text && right.lang !== "en") return right;
  const p = item.prompt;
  return p && p.lang !== "en" ? { ...p, text: p.audio ?? p.text } : undefined;
}

/** A kanji alone has several readings, so it isn't read out. */
const sayable = (t?: LText | null): t is LText & { text: string } =>
  !!t?.text && !(t.lang === "ja" && /^[\u3400-\u9fff]$/.test(t.text));

// ------------------------------------------------------------------ info cards

function PanelCard({ info, lang, showRoma }: { info: Extract<LessonInfo, { type: "panel" }>; lang: string; showRoma: boolean }) {
  const { line, picture, voice } = info;
  const [english, setEnglish] = useState(false);
  const [kept, setKept] = useState<"no" | "saving" | "yes" | "failed">("no");
  async function keep() {
    setKept("saving");
    const resp = await api("/api/cards", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lang, term: line.text, meaning_en: line.en, example: "" }),
    }).catch(() => null);
    setKept(resp?.ok ? "yes" : "failed");
  }
  return (
    <div className="panel">
      <SceneArt picture={picture} talking />
      <div className="panel-line">
        <span className="speaker">{picture.speaker}</span>
        <span className="panel-says">
          <Target t={line} showRoma={showRoma} /> <Audio lang={lang} text={line.text ?? ""} voice={voice} />
        </span>
        {info.glossed.map((g) => (
          <span key={g.text} className="scene-gloss">
            <b lang={lang}>{g.text}</b> {g.en}
          </span>
        ))}
        {english ? (
          <span className="dim">{line.en}</span>
        ) : (
          <button className="linklike" onClick={() => setEnglish(true)}>
            What does it mean?
          </button>
        )}
      </div>
      <button className="panel-keep" onClick={keep} disabled={kept === "saving" || kept === "yes"}>
        {kept === "yes" ? "Kept: it comes back in your cards" : kept === "failed" ? "Not saved. Try again" : "Keep this picture as a card"}
      </button>
    </div>
  );
}

function InfoCard({ item, lang, showRoma, guessed, saying, onSaying, onHeard, onAsk, onHelp }: { item: Extract<LessonItem, { kind: "info" }>; lang: string; showRoma: boolean; guessed: boolean; saying: number; onSaying: (i: number) => void; onHeard: () => void; onAsk: (term: string) => void; onHelp: (line: number) => void }) {
  const info = item.info;
  const [shown, setShown] = useState<Set<number>>(new Set());
  if (info.type === "scene") {
    return <SceneCard scene={info} lang={lang} onHeard={onHeard} onAsk={onAsk} onHelp={onHelp} renderLine={(l) => <Target t={l} showRoma={showRoma} />} />;
  }
  if (info.type === "panel") return <PanelCard info={info} lang={lang} showRoma={showRoma} />;
  if (info.type === "pictures") {
    return (
      <div className="info-card">
        <div className="info-kicker">Look and listen</div>
        <h3>{info.title}</h3>
        {info.note && (
          <p className="figure-note">
            <Md text={info.note} />
          </p>
        )}
        {/* On a phone nothing sounds by itself before the first tap, and a lesson may begin here. */}
        <button className="figure-all" onClick={() => playAll(lang, info.rows.map((r) => ({ text: r.text ?? "", voice: r.voice, by: r.by })), onSaying)}>
          <Icon name="sound" size={20} /> Hear them all
        </button>
        <div className={`figure-set${info.rows[0].pic.includes(":") ? " times" : ""}`}>
          {info.rows.map((r, i) => (
            <button key={r.text} className={i === saying ? "now" : undefined} onClick={() => play(lang, r.text ?? "", { voice: r.voice, by: r.by })}>
              <Figure pic={r.pic} />
              <b>
                <Target t={r} showRoma={showRoma} />
              </b>
              {r.kanji && <span lang={lang}>{r.kanji}</span>}
              <small>{r.en}</small>
            </button>
          ))}
        </div>
      </div>
    );
  }
  if (info.type === "word") {
    return (
      <div className="info-card">
        <div className="info-kicker">{guessed ? "New to you, so here it is" : "New word"}</div>
        {info.pic && <Figure pic={info.pic} size="l" />}
        <div className="info-term">
          <span lang={lang}>
            <Furi text={info.term} ruby={info.ruby} />
          </span>
          <Audio lang={lang} text={item.prompt?.audio ?? info.term} voice={item.prompt?.voice} by={item.prompt?.by} />
        </div>
        {showRoma && info.roma && <div className="romaji">{info.roma}</div>}
        <div className="info-meaning">{info.meaning}</div>
        <div className="info-example">
          <div>
            <span lang={lang}>
              <Furi text={info.example} ruby={info.example_ruby} />
            </span>{" "}
            <Audio lang={lang} text={info.example} label="Play example" voice={info.example_voice} />
          </div>
          {showRoma && info.example_roma && <div className="romaji">{info.example_roma}</div>}
          <div className="dim">{info.example_en}</div>
        </div>
        {info.form && (
          <p className="info-form">
            <b>Which form is this?</b> <Md text={info.form} />
          </p>
        )}
        {info.note && (
          <p className="info-note">
            <Md text={info.note} />
          </p>
        )}
      </div>
    );
  }
  if (info.type === "grammar") {
    return (
      <div className="info-card">
        <div className="info-kicker">How it works</div>
        <h3>{info.title}</h3>
        <p className="grammar-body">
          <Md text={info.body} />
        </p>
        <ul className="examples">
          {info.examples.map((ex, i) => (
            <li key={i}>
              <Target t={ex} showRoma={showRoma} /> {ex.text && <Audio lang={lang} text={ex.text} voice={ex.voice} by={ex.by} />}
              <div className="dim">{ex.en}</div>
            </li>
          ))}
        </ul>
      </div>
    );
  }
  if (info.type === "dialogue") {
    return (
      <div className="info-card">
        <div className="info-kicker">Conversation · {info.title}</div>
        <p className="dim small">Listen to each line. Tap “meaning” only if you need it.</p>
        <ul className="dialogue">
          {info.lines.map((l, i) => (
            <li key={i} className={i % 2 ? "right" : ""}>
              <span className="speaker">{l.speaker}</span>
              <div className="bubble">
                <Target t={l} showRoma={showRoma} /> {l.text && <Audio lang={lang} text={l.text} voice={l.voice} />}
                {shown.has(i) ? (
                  <div className="dim">{l.en}</div>
                ) : (
                  <button className="linklike small" onClick={() => setShown(new Set(shown).add(i))}>
                    meaning
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      </div>
    );
  }
  if (info.type === "kanji") {
    return (
      <div className="info-card center">
        <div className="info-kicker">New kanji</div>
        <div className="kana-hero" lang="ja">
          {info.kanji}
        </div>
        <div className="info-meaning">{info.meaning}</div>
        <div className="dim small" lang="ja">
          {info.readings}
        </div>
        <ul className="kanji-words" lang="ja">
          {info.words.map((w) => (
            <li key={w}>{w}</li>
          ))}
        </ul>
      </div>
    );
  }
  if (info.type === "kana-set") {
    return (
      <div className="info-card">
        <div className="info-kicker">{info.script === "hiragana" ? "Hiragana" : "Katakana"}</div>
        <h3 lang="ja">{info.title}</h3>
        <p>{info.body}</p>
        <div className="kana-grid">
          {info.grid.map((g) => (
            <button key={g.kana} className="kana-cell" onClick={() => !g.romaji.startsWith("(") && play("ja", g.kana)}>
              <span lang="ja">{g.kana}</span>
              <small>{g.romaji}</small>
            </button>
          ))}
        </div>
      </div>
    );
  }
  return (
    <div className="info-card center">
      <div className="info-kicker">New character</div>
      <div className="kana-hero" lang="ja">
        {info.kana}
      </div>
      <div className="info-meaning">
        {info.romaji} {item.prompt?.audio && <Audio lang="ja" text={item.prompt.audio} />}
      </div>
      {info.mnemonic && (
        <p className="mnemonic">
          <b>Remember it: </b>
          {info.mnemonic}
        </p>
      )}
    </div>
  );
}

// ------------------------------------------------------------------ exercises

export function Prompt({ item, lang, showRoma }: { item: LessonItem; lang: string; showRoma: boolean }) {
  const p = item.prompt;
  if (!p) return null;
  const listenOnly = !p.text && p.audio;
  return (
    <div className="prompt">
      {p.pic && <Figure pic={p.pic} size="l" />}
      {listenOnly ? (
        <div className="listen-big">
          <button className="play-big" aria-label="Play again" onClick={() => play(p.lang, p.audio!, { voice: p.voice, by: p.by, fast: p.fast })}>
            <Icon name="sound" size={36} />
          </button>
          <button className="icon-btn slow-btn" aria-label="Play slowly" onClick={() => play(p.lang, p.audio!, { slow: true, voice: p.voice, by: p.by })}>
            Slow
          </button>
        </div>
      ) : (
        <div className="prompt-text">
          <Target t={p} showRoma={showRoma && p.lang !== "en"} />
          {p.audio && p.text && <Audio lang={p.lang === "en" ? lang : p.lang} text={p.audio} voice={p.voice} by={p.by} />}
        </div>
      )}
      {item.kind === "choose" && item.context && (
        <div className="guess-context">
          <Target t={item.context} showRoma={showRoma} />
        </div>
      )}
      {p.en && item.kind !== "speak" && item.kind !== "type" && <div className="dim">{p.en}</div>}
    </div>
  );
}

export function Choose({ item, onAnswer, locked, showRoma }: { item: Extract<LessonItem, { kind: "choose" }>; onAnswer: (ok: boolean, picked: number) => void; locked: number | null; showRoma: boolean }) {
  useEffect(() => {
    function key(e: KeyboardEvent) {
      const n = Number(e.key);
      if (locked === null && n >= 1 && n <= item.choices.length) onAnswer(n - 1 === item.answer, n - 1);
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [item, locked, onAnswer]);
  return (
    <div className={`choices${item.choices[0].pic ? " pictured" : ""}`}>
      {item.choices.map((c, i) => {
        const mark = locked === null ? null : i === item.answer ? "right" : i === locked ? "wrong" : null;
        return (
          <button key={i} className={`choice${mark ? ` ${mark}` : ""}`} disabled={locked !== null} onClick={() => onAnswer(i === item.answer, i)}>
            <kbd className="choice-key" aria-hidden="true">{i + 1}</kbd>
            {c.pic && <Figure pic={c.pic} />}
            <Target t={c} showRoma={showRoma && locked !== null} />
            {/* Never colour alone: a mark, and words for screen readers. */}
            {mark && (
              <span className="choice-mark">
                <Icon name={mark === "right" ? "check" : "cross"} size={22} />
                <span className="sr-only">{mark === "right" ? "right answer" : "your answer"}</span>
              </span>
            )}
          </button>
        );
      })}
    </div>
  );
}

export function Tiles({ item, onCheck, locked }: { item: Extract<LessonItem, { kind: "tiles" }>; onCheck: (ok: boolean) => void; locked: boolean }) {
  const [picked, setPicked] = useState<number[]>([]);
  const joiner = item.lang === "ja" ? "" : " ";
  return (
    <div className="tiles">
      <div className="tile-answer" aria-label="Your sentence">
        {picked.length === 0 && <span className="dim small">Tap the words in order</span>}
        {picked.map((ti, i) => (
          <button key={i} className="tile" disabled={locked} lang={item.lang} onClick={() => setPicked(picked.filter((_, j) => j !== i))}>
            <Furi text={item.tiles[ti]} ruby={item.tile_ruby?.[item.tiles[ti]]} />
          </button>
        ))}
      </div>
      <div className="tile-bank">
        {item.tiles.map((t, ti) => (
          <button key={ti} className="tile" lang={item.lang} disabled={locked || picked.includes(ti)}
            onClick={() => {
              setPicked([...picked, ti]);
              // は and へ alone would be said "ha" and "he"; as particles they are "wa" and "e".
              if (sayable({ text: t, lang: item.lang }) && !(item.lang === "ja" && (t === "は" || t === "へ"))) autoPlay(item.lang, t);
            }}
          >
            <Furi text={t} ruby={item.tile_ruby?.[t]} />
          </button>
        ))}
      </div>
      {!locked && (
        <button
          className="primary check-btn"
          disabled={picked.length === 0}
          onClick={() => onCheck(picked.map((i) => item.tiles[i]).join(joiner) === item.answer.join(joiner))}
        >
          Check
        </button>
      )}
    </div>
  );
}

// Spanish letters a keyboard may not have. The checker ignores ¿ and ¡, but they are
// offered anyway: writing them is part of learning Spanish.
const ES_KEYS = ["á", "é", "í", "ó", "ú", "ü", "ñ", "¿", "¡"];

export function TypeIt({ item, variant, onResult, locked }: { item: Extract<LessonItem, { kind: "type" }>; variant?: string | null; onResult: (r: CheckResult | null) => void; locked: boolean }) {
  const [value, setValue] = useState("");
  const [busy, setBusy] = useState(false);
  const ref = useRef<HTMLInputElement>(null);
  useEffect(() => ref.current?.focus(), []);
  // "I don't know" while an answer is being checked: that answer no longer counts.
  const open = useRef(true);
  useEffect(() => {
    open.current = !locked;
    return () => {
      open.current = false;
    };
  }, [locked]);
  async function submit() {
    if (!value.trim() || busy) return;
    setBusy(true);
    try {
      const resp = await within(api("/api/learn/check", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lang: item.answer_lang, answer: value, accepted: item.accepted, also: item.also ?? [] }),
      }), ONLY_A_MOMENT);
      if (unreachable(resp)) throw new Error();
      const result = resp.ok ? await resp.json() : null;
      if (open.current) onResult(result);
    } catch {
      if (open.current) onResult(checkHere(item, value, variant)); // no connection
    } finally {
      setBusy(false);
    }
  }
  return (
    <form
      className="type-it"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <input
        ref={ref}
        type="text"
        value={value}
        disabled={locked}
        lang={item.answer_lang}
        autoComplete="off"
        autoCapitalize="off"
        spellCheck={false}
        placeholder={item.answer_lang === "ja" ? "かな or romaji" : "Type here"}
        onChange={(e) => setValue(e.target.value)}
      />
      {item.answer_lang === "es" && !locked && (
        <div className="accent-keys" role="group" aria-label="Spanish letters">
          {ES_KEYS.map((k) => (
            <button
              key={k}
              type="button"
              className="accent-key"
              lang="es"
              // Keep the caret in the box: insert where it is, then put it after the letter.
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => {
                const input = ref.current;
                const start = input?.selectionStart ?? value.length;
                const end = input?.selectionEnd ?? value.length;
                // Drawn at once, so the caret is back before anything else is typed.
                flushSync(() => setValue(value.slice(0, start) + k + value.slice(end)));
                input?.focus();
                input?.setSelectionRange(start + k.length, start + k.length);
              }}
            >
              {k}
            </button>
          ))}
        </div>
      )}
      {!locked && (
        <button className="primary check-btn" disabled={!value.trim() || busy}>
          {busy ? "Checking…" : "Check"}
        </button>
      )}
    </form>
  );
}

function SpeakIt({ item, lang, showRoma, onDone }: { item: Extract<LessonItem, { kind: "speak" }>; lang: string; showRoma: boolean; onDone: () => void }) {
  const [result, setResult] = useState<PronAssessment | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // In a conversation the words are recalled, not read out: they show on request, or after.
  const { cue, after } = item;
  const [meaning, setMeaning] = useState(false); // of what was said to them
  const [shown, setShown] = useState(!cue && !item.recall);
  const text = item.prompt?.text ?? "";
  // Skipping on is allowed while a recording is checked: its result is then ignored.
  const gone = useRef(false);
  const { mine, keep, forget } = useOwnVoice(); // only without a connection
  useEffect(() => {
    gone.current = false;
    return () => {
      gone.current = true;
    };
  }, []);
  const onAudio = useCallback(
    async (audio: ArrayBuffer, type: string) => {
      setBusy(true);
      setError(null);
      forget();
      try {
        const resp = await api(`/api/pronunciation/assess?${new URLSearchParams({ lang, text })}`, { method: "POST", body: audio });
        if (unreachable(resp)) throw new Error();
        if (!resp.ok) {
          setError(await errorText(resp));
          return;
        }
        const r: PronAssessment = await resp.json();
        if (gone.current) return;
        setResult(r);
        setShown(true);
        if (r.total > 0 && after?.text) autoPlay(lang, after.text, { voice: after.voice });
        onDone();
      } catch {
        if (gone.current) return;
        setResult(null);
        keep(audio, type);
        setShown(true);
        onDone();
      } finally {
        setBusy(false);
      }
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [lang, text, after, onDone],
  );
  const pictures = item.pictures ?? [];
  const rec = useRecorder(onAudio, pictures.length > 1 ? 3000 : undefined); // a story needs time to think
  // On a phone the button, and then what came through, would be below the edge of the screen.
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    box.current?.lastElementChild?.scrollIntoView({ block: "nearest" });
    // With large text not all of it fits: then what to say comes first, unless there is an answer to read.
    if (!result && !mine && !error && !rec.error) box.current?.querySelector(".say-goal")?.scrollIntoView({ block: "nearest" });
  }, [shown, result, error, rec.error, mine]);
  return (
    <div className="speak-it" ref={box}>
      {pictures.length > 0 && (
        <div className={`tell-pictures${pictures.length > 1 ? " many" : ""}`}>
          {pictures.map((p, i) => (
            <SceneArt key={i} picture={p} />
          ))}
        </div>
      )}
      {item.recall && <p className="say-goal">{item.prompt?.en}</p>}
      {cue && (
        <Said lang={lang} t={cue} speaker={cue.speaker} showRoma={showRoma}>
          {meaning ? (
            <span className="dim">{cue.en}</span>
          ) : (
            <button className="linklike" onClick={() => setMeaning(true)}>
              What does it mean?
            </button>
          )}
        </Said>
      )}
      {cue && (
        <p className="say-goal">
          <span className="label">
            Answer {cue.speaker}
            {isCourse(lang) && ` in ${COURSES[lang].name}`}
          </span>
          {item.prompt?.en}
        </p>
      )}
      {shown ? (
        <>
          {item.prompt?.pic && <Figure pic={item.prompt.pic} size="l" />}
          <div className="prompt-text">
            <Target t={item.prompt!} showRoma={showRoma} big={!cue} />
            <Audio lang={lang} text={item.prompt?.audio ?? text} voice={item.prompt?.voice} by={item.prompt?.by} />
          </div>
          {text.endsWith("…") && !result && <div className="dim">Say your own name where the dots are.</div>}
        </>
      ) : (
        <button
          className="show-how"
          onClick={() => {
            setShown(true);
            autoPlay(lang, item.prompt?.audio ?? text);
          }}
        >
          Show me the words
        </button>
      )}
      {!cue && !item.recall && <div className="dim">{item.prompt?.en}</div>}
      <HoldToTalk recorder={rec} busy={busy} label={result || mine ? "Say it again" : "Tap and say it"} quiet={result !== null || mine !== null} />
      {(rec.error || error) && <div className="error small">{rec.error || error}</div>}
      {result && (
        <div className="speak-result" role="status">
          {result.words.map((w, i) => (
            <span key={i} className={`pron-word ${w.status ?? ""}`}>
              {w.text}
            </span>
          ))}
          <div className="dim small">
            {result.total ? `${result.clear} of ${result.total} clear` : "Nothing came through clearly."}{result.heard && <> · heard: “{result.heard}”</>}
          </div>
          {result.clear < Math.max(result.total, 1) && (
            <div className="small">The microphone isn&apos;t always right. If you said it, go on.</div>
          )}
        </div>
      )}
      {mine && <HearYourself mine={mine} onModel={() => play(lang, item.prompt?.audio ?? text, { voice: item.prompt?.voice, by: item.prompt?.by })} />}
      {((result && result.total > 0) || mine) && after && cue && (
        <Said lang={lang} t={after} speaker={cue.speaker} showRoma={showRoma} />
      )}
    </div>
  );
}

/** A line someone says to the learner in a conversation. */
function Said({ lang, t, speaker, showRoma, children }: { lang: string; t: LText; speaker: string; showRoma: boolean; children?: ReactNode }) {
  return (
    <div className="said">
      <Portrait name={speaker} />
      <div className="said-bubble">
        <span className="speaker">{speaker}</span>
        <span>
          <Target t={t} showRoma={showRoma} /> <Audio lang={lang} text={t.audio ?? t.text ?? ""} label={`Hear ${speaker}`} voice={t.voice} />
        </span>
        {children}
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ the player

export default function LessonPlayer({ lesson, onRestart }: { lesson: Lesson; onRestart: () => void }) {
  const lang = lesson.lang;
  const course = useCourse();
  const [queue, setQueue] = useState<LessonItem[]>(lesson.items);
  const [pos, setPos] = useState(0);
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [picked, setPicked] = useState<number | null>(null);
  const [spoken, setSpoken] = useState(false);
  const [missed, setMissed] = useState<Set<string>>(new Set());
  const [finished, setFinished] = useState<{ cards: number; right: number; place: LessonPlace | null; missed: LessonItem[]; helped: Set<number>; kept: boolean } | null>(null);
  // Practising the ones missed: a short extra round, not recorded as the lesson again.
  const [practising, setPractising] = useState(false);
  const [practiceDone, setPracticeDone] = useState(false);
  const [next, setNext] = useState<Course["recommended"]>(null);
  const [then, setThen] = useState<Course["then"]>(null);
  const [romaji, setRomaji] = useRomaji();
  const showRoma = !!romaji;
  const [showFuri, setShowFuri] = useState(true);
  const [sound, setSound] = useState(true);
  const [asked, setAsked] = useState<Set<string>>(new Set()); // questions answered, guesses left out
  const [onMission, setOnMission] = useState(false);
  const skipTurn = useRef<() => void>(() => undefined);
  const [guessed, setGuessed] = useState(false); // the card on screen follows a wrong guess
  const [saying, setSaying] = useState(-1); // the picture of a set being said
  const rightKinds = useRef(new Map<string, Set<string>>()); // per word: the kinds of question got right
  const [answers, setAnswers] = useState(0); // answers given, to ask before leaving
  const hasKanji = useMemo(() => JSON.stringify(lesson.items).includes('"furi":"'), [lesson]);

  const item = queue[pos];
  const isGuess = item?.kind === "choose" && !!item.guess;
  const isScene = item?.kind === "info" && item.info.type === "scene" && !item.info.read; // its one main button is Play, until heard
  const graded = asked.size;

  useEffect(() => {
    try {
      setShowFuri(localStorage.getItem("lm_furigana") !== "0");
    } catch {}
    setSound(soundOn());
  }, []);

  // Everything that can be heard is heard, without asking for it.
  useEffect(() => {
    if (!item) return;
    const p = item.prompt;
    if (item.kind === "info" && item.info.type === "dialogue")
      void autoPlayAll(lang, item.info.lines.map((l) => ({ text: l.text ?? "", voice: l.voice })));
    else if (item.kind === "info" && item.info.type === "pictures")
      void autoPlayAll(lang, item.info.rows.map((r) => ({ text: r.text ?? "", voice: r.voice, by: r.by })), setSaying);
    else if (item.kind === "info" && item.info.type === "word" && p?.audio)
      void autoPlayAll(lang, [{ text: p.audio, voice: p.voice, by: p.by }, { text: item.info.example, voice: item.info.example_voice }]);
    else if (item.kind === "speak" && item.cue?.audio) autoPlay(item.cue.lang, item.cue.audio, { voice: item.cue.voice });
    else if (p?.audio && !(item.kind === "speak" && item.recall)) autoPlay(p.lang === "en" ? lang : p.lang, p.audio, { voice: p.voice, by: p.by, fast: p.fast });
  }, [item, lang]);

  useEffect(() => () => stopAudio(), []);
  // Each step starts at its top, before a step that needs more brings its button into view.
  useLayoutEffect(() => {
    window.scrollTo(0, 0);
  }, [item]);
  const onSpoken = useCallback(() => setSpoken(true), []);
  // Lines of the lesson's scene they needed explained; it only counts once the scene was heard or read.
  const helped = useRef(new Set<number>());
  const sceneMet = useRef(false);
  const again = item?.kind === "info" && item.info.type === "scene" && !!item.info.natural; // what is said there isn't counted
  const onHelp = useCallback((line: number) => void (again || helped.current.add(line)), [again]);
  const onScene = useCallback(() => {
    if (!again) sceneMet.current = true;
    setSpoken(true);
  }, [again]);

  function toggleFuri() {
    setShowFuri(!showFuri);
    try {
      localStorage.setItem("lm_furigana", showFuri ? "0" : "1");
    } catch {}
  }

  function toggleSound() {
    setSound(!sound);
    setSoundOn(!sound);
    if (sound) stopAudio();
  }

  /** Nobody is drilled on what they know: the word just got right isn't taught or asked the same
   * way again, and after two different kinds of question only writing it from memory is left. */
  function dropKnown(): boolean {
    const { term } = item;
    if (!term || practising || lesson.items.some((i) => i.term === term && missed.has(i.id))) return false;
    const kinds = rightKinds.current.get(term) ?? new Set();
    rightKinds.current.set(term, kinds.add(item.skill));
    const known = kinds.size >= 2 || (item.kind === "choose" && !!item.enough);
    const goes = (i: LessonItem) => i.term === term && i.kind !== "type" && (known || i.kind === "info" || i.skill === item.skill);
    setQueue((q) => q.filter((i, at) => at <= pos || !goes(i)));
    const later = queue.filter((i, at) => at > pos && i.term === term);
    return known && later.length > 0 && later.every(goes);
  }

  /** `tone`: "almost" counts as right (a slip such as a missing accent) but says so. */
  function answered(tone: "right" | "almost" | "wrong", fb: Omit<Feedback, "tone" | "title">) {
    const ok = tone !== "wrong";
    const full = (item as { full?: LText }).full;
    // A right answer still shows the whole sentence once, read aloud: reinforcement.
    // After a wrong one it goes with the picture of a number or a time, unless the answer says it already.
    const said = full?.text && (ok || (item.pic && fb.answer !== full.text)) ? full : undefined;
    const enough = tone === "right" && dropKnown() ? "You know this word. It's done for today." : undefined;
    // Guessed right, so its card won't come: what it says about the verb form does.
    const form = ok && item.kind === "choose" ? item.form : undefined;
    setFeedback({ tone, title: SHEET[tone].title, said, form, pic: item.pic, ...fb, note: fb.note || enough });
    if (!isGuess) setAsked((a) => new Set(a).add(item.id));
    setAnswers((n) => n + 1);
    chime(tone);
    if (!ok) {
      setMissed((m) => new Set(m).add(item.id));
      if (item.kind === "choose" && item.line !== undefined) onHelp(item.line);
      // Mistakes come back at the end. A lucky guess took the word's card away: teach it now.
      const card = practising ? undefined : lesson.items.find((i) => i.kind === "info" && i.term && i.term === item.term);
      setQueue((q) => (card && !q.includes(card) ? [...q.slice(0, pos + 1), card, ...q.slice(pos + 1), item] : [...q, item]));
    }
    const say = aloud(item) ?? fb.audio;
    if (sayable(say)) autoPlay(say.lang, say.text, { voice: say.voice, by: say.by });
  }

  /** They looked a new word up while reading: no guessing, it is taught. */
  const onAsk = useCallback(
    (term: string) => setQueue((q) => q.filter((i, at) => at <= pos || !(i.kind === "choose" && i.guess && i.term === term))),
    [pos],
  );

  /** A wrong guess is no mistake: the word's card comes next. */
  function teach() {
    stopAudio();
    setPicked(null);
    setGuessed(true);
    setPos(pos + 1);
  }

  function dontKnow() {
    if (isGuess) return teach();
    if (item.kind === "choose") {
      setPicked(-1); // nothing picked: only the right one is marked
      const right = item.choices[item.answer];
      answered("wrong", { answer: right.text ?? "", roma: right.roma, note: item.explain, audio: aloud(item) });
    } else if (item.kind === "tiles") {
      answered("wrong", { answer: item.full?.text ?? "", roma: item.full?.roma, audio: item.full });
    } else if (item.kind === "type") {
      answered("wrong", { answer: item.accepted[0], audio: { text: item.accepted[0], lang: item.answer_lang } });
    }
  }

  const saving = useRef(false);
  async function finish() {
    if (practising) {
      setPracticeDone(true);
      return;
    }
    const correct = Math.max(0, graded - missed.size);
    // A lesson of nothing but speaking has no right or wrong: done is done.
    const done = {
      item: lesson.item, correct: graded ? correct : 1, total: Math.max(graded, 1),
      helped: sceneMet.current ? helped.current.size : null,
    };
    const resp = await within(api("/api/learn/complete", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(done),
    }), ONLY_A_MOMENT).catch(() => null);
    // No connection: it waits here. A replay is left out, as only the server knows what came before it.
    const kept = (!resp || unreachable(resp)) && !lesson.then ? await keepDone({ ...done, lang }) : null;
    const data = resp?.ok ? await resp.json() : kept;
    setFinished({
      cards: data?.cards_added ?? 0,
      right: correct,
      place: data?.place ?? null,
      missed: lesson.items.filter((i) => missed.has(i.id)),
      helped: new Set(helped.current),
      kept: kept !== null,
    });
    if (kept) return setNext(kept.course?.recommended ?? null);
    api(`/api/learn/course?lang=${lang}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((c: Course) => {
        void rememberCourse(c);
        setNext(c.recommended);
        setThen(c.then);
      })
      .catch(() => undefined);
  }

  function practiseMissed() {
    if (!finished?.missed.length) return;
    setQueue(finished.missed);
    setPos(0);
    setMissed(new Set());
    setFeedback(null);
    setPicked(null);
    setSpoken(false);
    setAnswers(0);
    setPractising(true);
    setPracticeDone(false);
  }

  const advance = useCallback(() => {
    stopAudio();
    if (pos + 1 >= queue.length) {
      // The last answer stays on screen while it's saved: cleared, the question would ask itself again.
      if (saving.current) return;
      saving.current = true;
      finish().finally(() => (saving.current = false));
      return;
    }
    setFeedback(null);
    setPicked(null);
    setSpoken(false);
    setGuessed(false);
    setPos(pos + 1);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pos, queue.length, asked]);

  // Enter continues.
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (e.key !== "Enter" || (finished && !practising) || practiceDone) return;
      // A button inside the picture card does its own thing.
      if (e.target instanceof Element && e.target.closest(".panel button, .scene button")) return;
      if (feedback?.tone === "error") {
        e.preventDefault();
        setFeedback(null); // try the same question again
      } else if (feedback || (item?.kind === "info" && (!isScene || spoken))) {
        e.preventDefault();
        advance();
      }
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [feedback, item, isScene, spoken, advance, finished, practising, practiceDone]);

  if (finished && (!practising || practiceDone)) {
    if (practiceDone) {
      return (
        <div className="lesson-done">
          <h2>That&apos;s them all</h2>
          <p className="done-cando">The ones you missed will come back in your cards too.</p>
          <div className="done-actions">
            <NextStep course={course} unit={lesson.unit?.id} next={next} />
          </div>
          {next && (
            <p className="done-more">
              <a href={coursePath(course)}>Back to {COURSES[course].way}</a>
            </p>
          )}
        </div>
      );
    }
    if (lesson.then)
      return (
        <ThenNow
          lesson={lesson}
          course={course}
          helped={finished.helped}
          saved={finished.place !== null}
          nextStep={<NextStep course={course} next={next} />}
          onRestart={onRestart}
        />
      );
    return (
      <LessonDone
        lesson={lesson}
        course={course}
        place={finished.place}
        kept={finished.kept}
        cards={finished.cards}
        rightFirstTime={finished.right}
        graded={graded}
        missed={finished.missed.length}
        next={next}
        then={then}
        onPractiseMissed={practiseMissed}
        onRestart={onRestart}
      />
    );
  }

  if (!item) return null;

  return (
    <FuriganaContext.Provider value={showFuri}>
    <div className="player">
      <div className="player-top">
        <a
          href={coursePath(course)}
          className="icon-btn"
          aria-label="Leave lesson"
          onClick={(e) => {
            // Leaving is always possible; ask only once there is something to lose.
            if (answers > 3 && !window.confirm("Leave this lesson? Your answers so far won't be saved.")) e.preventDefault();
          }}
        >
          <Icon name="close" size={22} />
        </a>
        <div
          className={`segments${queue.length > 16 ? " many" : ""}`}
          role="progressbar"
          aria-label="Lesson progress"
          aria-valuemin={0}
          aria-valuemax={queue.length}
          aria-valuenow={pos}
          aria-valuetext={`Step ${pos + 1} of ${queue.length}`}
          style={{ gridTemplateColumns: `repeat(${queue.length}, 1fr)` }}
        >
          {queue.map((q, i) => (
            <i key={i} className={i < pos ? "done" : i === pos ? "now" : undefined} />
          ))}
        </div>
        <button className="icon-btn" onClick={toggleSound} aria-pressed={sound} aria-label="Play sound by itself" title={sound ? "Sound plays by itself" : "Sound only when you tap"}>
          <Icon name={sound ? "sound" : "mute"} size={20} />
        </button>
        {lang === "ja" && hasKanji && (
          <button className={`chip${showFuri ? " active" : ""}`} onClick={toggleFuri} aria-pressed={showFuri}>
            furigana
          </button>
        )}
        {lang === "ja" && (
          <button className={`chip${showRoma ? " active" : ""}`} onClick={() => setRomaji(!showRoma)} aria-pressed={showRoma}>
            romaji {showRoma ? "on" : "off"}
          </button>
        )}
      </div>

      <div className="player-body" key={`${pos}-${item.id}`}>
        {item.kind === "info" ? (
          <InfoCard item={item} lang={lang} showRoma={showRoma} guessed={guessed} saying={saying} onSaying={setSaying} onHeard={onScene} onAsk={onAsk} onHelp={onHelp} />
        ) : (
          <>
            {item.instruction && <h3 className="instruction">{item.instruction}</h3>}
            {item.kind !== "speak" && item.kind !== "mission" && item.kind !== "replay" && <Prompt item={item} lang={lang} showRoma={showRoma} />}
            {item.kind === "choose" && (
              <Choose
                item={item}
                locked={picked}
                showRoma={showRoma}
                onAnswer={(ok, i) => {
                  if (isGuess && !ok) return teach();
                  setPicked(i);
                  const right = item.choices[item.answer];
                  answered(ok ? "right" : "wrong", { answer: ok ? undefined : right.text ?? "", roma: right.roma, note: item.explain, audio: aloud(item) });
                }}
              />
            )}
            {item.kind === "tiles" && (
              <Tiles
                item={item}
                locked={feedback !== null}
                onCheck={(ok) => answered(ok ? "right" : "wrong", { answer: ok ? undefined : item.full?.text ?? "", roma: item.full?.roma, audio: item.full })}
              />
            )}
            {item.kind === "type" && (
              <TypeIt
                item={item}
                variant={lesson.variant}
                locked={feedback !== null}
                onResult={(r) => {
                  if (!r) {
                    setFeedback({ tone: "error", title: SHEET.error.title, note: "Check your connection, then try again." });
                    return;
                  }
                  answered(r.verdict === "correct" ? "right" : r.verdict === "almost" ? "almost" : "wrong", {
                    answer: r.verdict === "correct" ? undefined : r.expected,
                    roma: r.romaji,
                    note: r.note,
                    audio: { text: r.expected, lang: item.answer_lang },
                  });
                }}
              />
            )}
            {item.kind === "replay" && <Replay item={item} lang={lang} onHelp={onHelp} onHeard={onScene} />}
            {item.kind === "mission" && <Mission item={item} lang={lang} skip={skipTurn} onStart={() => setOnMission(true)} onDone={onSpoken} />}
            {item.kind === "speak" && <SpeakIt item={item} lang={lang} showRoma={showRoma} onDone={onSpoken} />}
          </>
        )}
      </div>

      <div className={`player-foot${feedback ? ` sheet ${feedback.tone}` : ""}`}>
        {feedback && (
          <div className="feedback" role="status">
            <b className="feedback-title">
              <span className="feedback-icon">
                <Icon name={SHEET[feedback.tone].icon} size={20} />
              </span>
              {feedback.title}
            </b>
            {feedback.answer && (
              <div>
                Answer: <span lang={lang}>{feedback.answer}</span>
                {feedback.roma && <span className="romaji"> {feedback.roma}</span>}
                {sayable(feedback.audio) && <Audio lang={feedback.audio.lang} text={feedback.audio.text} voice={feedback.audio.voice} by={feedback.audio.by} />}
              </div>
            )}
            {feedback.said?.text && (
              <div>
                <span lang={feedback.said.lang}>
                  <Furi text={feedback.said.text} ruby={feedback.said.ruby} />
                </span>
                {feedback.said.roma && <span className="romaji"> {feedback.said.roma}</span>}
                {feedback.said.en && <span className="dim small said-en">{feedback.said.en}</span>}
              </div>
            )}
            {feedback.pic && <Figure pic={feedback.pic} size="s" label={feedback.pic === "?" ? undefined : feedback.pic} />}
            {feedback.form && (
              <div className="small">
                <Md text={feedback.form} />
              </div>
            )}
            {feedback.note && <div className="small">{feedback.note}</div>}
          </div>
        )}
        {feedback?.tone === "error" && (
          <button className="primary" onClick={() => setFeedback(null)} autoFocus>
            Try again
          </button>
        )}
        {isScene && !spoken ? (
          <button onClick={advance}>Skip the scene</button>
        ) : (
          ((feedback && feedback.tone !== "error") || item.kind === "info") && (
            <button className="primary" onClick={advance} autoFocus>
              Continue
            </button>
          )
        )}
        {/* Nobody should be stuck: the answer is shown, and the question comes back at the end. */}
        {!feedback && (item.kind === "choose" || item.kind === "tiles" || item.kind === "type") && (
          <button onClick={dontKnow}>I don&apos;t know</button>
        )}
        {item.kind === "replay" &&
          (spoken ? (
            <button className="primary" onClick={advance} autoFocus>
              Continue
            </button>
          ) : (
            <a className="button" href={coursePath(course)}>
              Come back later
            </a>
          ))}
        {item.kind === "mission" && (
          <button className={spoken ? "primary" : ""} onClick={spoken || !onMission ? advance : () => skipTurn.current()}>
            {spoken ? "Continue" : onMission ? "Skip this turn" : "Skip the mission"}
          </button>
        )}
        {item.kind === "speak" && !feedback && (
          <button className={spoken ? "primary" : ""} onClick={advance}>
            {spoken ? "Continue" : "Skip this one"}
          </button>
        )}
      </div>
    </div>
    </FuriganaContext.Provider>
  );
}
