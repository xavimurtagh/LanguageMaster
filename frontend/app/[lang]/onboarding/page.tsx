"use client";

import { useEffect, useRef, useState } from "react";
import AboutYou from "@/components/AboutYou";
import Icon from "@/components/Icon";
import { Choose, Prompt, Tiles, TypeIt } from "@/components/LessonPlayer";
import { FuriganaContext } from "@/components/Target";
import NavLinks from "@/components/NavLinks";
import UpNext from "@/components/UpNext";
import { api, errorText } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { COURSES, type CourseCode, coursePath } from "@/lib/course";
import { autoPlay, stopAudio } from "@/lib/learn";
import { useRomaji } from "@/lib/romaji";
import { useCourse } from "@/lib/useCourse";
import { useKai } from "@/lib/useKai";
import type { Course, CourseNode, LessonItem, PlacementStep } from "@/lib/types";

type Background = "some" | "chat";

async function send<T>(path: string, method: "GET" | "POST" | "PUT", body?: unknown): Promise<T> {
  const resp = await api(path, {
    method,
    ...(body !== undefined && { headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }),
  });
  if (!resp.ok) throw new Error(await errorText(resp));
  return resp.json();
}

/** Saves what the learner knew before this course, and returns the course as it now stands. */
async function startAfter(lang: CourseCode, known: string[]): Promise<Course> {
  const { level } = await send<{ level: string }>("/api/learn/known", "PUT", { lang, known });
  try {
    localStorage.setItem("lm_level", level);
  } catch {} // private mode: the server keeps it too
  return send<Course>(`/api/learn/course?lang=${lang}`, "GET");
}

/** Where to start: a short test that gets harder until it is too hard. */
export default function PlacementPage() {
  const lang = useCourse();
  const [background, setBackground] = useState<Background | null>(null);
  const [answers, setAnswers] = useState<boolean[]>([]);
  const [step, setStep] = useState<PlacementStep | null>(null);
  const [course, setCourse] = useState<Course | null>(null); // the result, once saved
  const [error, setError] = useState<string | null>(null);
  // The buttons are in the page before its code is: off until they work, or a quick tap is lost.
  const [busy, setBusy] = useState(true);
  useEffect(() => setBusy(false), []);
  const seed = useRef(0);
  const retry = useRef<() => void>(() => undefined);

  /** Runs one request at a time; if it fails, "Try again" runs the same one. */
  async function run(job: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await job();
    } catch (e) {
      retry.current = () => void run(job);
      // A failed fetch is a TypeError with the browser's own words; ours are clearer.
      setError(e instanceof Error && !(e instanceof TypeError) ? e.message : `Can't reach the ${APP_NAME} server. Check your connection.`);
    } finally {
      setBusy(false);
    }
  }

  const save = (known: string[]) => run(async () => setCourse(await startAfter(lang, known)));

  const ask = (from: Background, given: boolean[]) =>
    run(async () => {
      const next = await send<PlacementStep>("/api/learn/placement", "POST", { lang, seed: seed.current, background: from, answers: given });
      if (next.item) {
        setAnswers(given);
        setStep(next);
      } else setCourse(await startAfter(lang, next.known ?? []));
    });

  function begin(from: Background) {
    seed.current = Math.floor(Math.random() * 1_000_000);
    setBackground(from);
    void ask(from, []);
  }

  function again() {
    setCourse(null);
    setStep(null);
    setBackground(null);
    setAnswers([]);
  }

  const trouble = error && (
    <div className="notice" role="alert">
      <p>{error}</p>
      <button onClick={() => retry.current()} disabled={busy}>
        Try again
      </button>
    </div>
  );

  if (background && step?.item && !course)
    return (
      <Question
        key={step.item.id}
        step={{ ...step, item: step.item }}
        lang={lang}
        busy={busy || error !== null}
        trouble={trouble}
        onAnswer={(right) => void ask(background, [...answers, right])}
      />
    );

  return (
    <div className="learn-shell">
      <header className="topbar">
        <h1>
          {APP_NAME} <span>· where to start</span>
        </h1>
        <NavLinks />
      </header>
      <main className="learn-main">
        {course ? (
          <Result course={course} lang={lang} busy={busy} trouble={trouble} onStartAfter={save} onAgain={again} />
        ) : (
          <div className="place">
            <h2>How much {COURSES[lang].name} do you know?</h2>
            <div className="place-choices">
              <button disabled={busy} onClick={() => void save([])}>
                <b>None yet</b>
                <small>Start from the beginning, no questions</small>
              </button>
              <button disabled={busy} onClick={() => begin("some")}>
                <b>Some words and phrases</b>
                <small>A few questions, starting easy</small>
              </button>
              <button disabled={busy} onClick={() => begin("chat")}>
                <b>I can hold a simple conversation</b>
                <small>A few questions, starting in the middle</small>
              </button>
            </div>
            {trouble}
            <p className="dim">
              It takes about {lang === "ja" ? "five" : "four"} minutes. The questions get harder until they are too hard: that is how it
              finds your place, so everyone misses some. If you don&apos;t know, say so rather than guess.
            </p>
          </div>
        )}
      </main>
    </div>
  );
}

function Question({
  step, lang, busy, trouble, onAnswer,
}: {
  step: PlacementStep & { item: LessonItem };
  lang: CourseCode;
  busy: boolean;
  trouble: React.ReactNode;
  onAnswer: (right: boolean) => void;
}) {
  const { item, asked, most } = step;
  const [romaji] = useRomaji();
  const [unchecked, setUnchecked] = useState(false); // a typed answer the server couldn't check
  const answered = useRef(false); // a second tap must not answer the next question too

  useEffect(() => {
    if (item.prompt?.audio) autoPlay(item.prompt.lang, item.prompt.audio);
    return () => stopAudio();
  }, [item]);

  function answer(right: boolean) {
    if (answered.current) return;
    answered.current = true;
    onAnswer(right);
  }

  return (
    <FuriganaContext.Provider value={true}>
      <div className="lesson-shell">
        <div className="lesson-title">
          Question {asked + 1} of up to {most}
        </div>
        <div className="player">
          <div className="player-top">
            <a
              className="icon-btn" href={coursePath(lang)} aria-label="Leave the test"
              onClick={(e) => {
                if (asked > 3 && !window.confirm("Leave the test? Your answers so far won't be kept.")) e.preventDefault();
              }}
            >
              <Icon name="close" size={22} />
            </a>
            <div
              className="segments many" role="progressbar" aria-label="Test progress" aria-valuemin={0} aria-valuemax={most}
              aria-valuenow={asked} aria-valuetext={`Question ${asked + 1} of up to ${most}`} style={{ gridTemplateColumns: `repeat(${most}, 1fr)` }}
            >
              {Array.from({ length: most }, (_, i) => (
                <i key={i} className={i < asked ? "done" : i === asked ? "now" : undefined} />
              ))}
            </div>
          </div>
          <div className="player-body">
            <h2 className="instruction">{item.instruction}</h2>
            <Prompt item={item} lang={lang} showRoma={!!romaji} />
            {/* Right or wrong isn't shown: by design many are too hard, and that is no failure. */}
            {item.kind === "choose" && <Choose item={item} locked={null} showRoma={false} onAnswer={(ok) => answer(ok)} />}
            {item.kind === "tiles" && <Tiles item={item} locked={busy} onCheck={answer} />}
            {item.kind === "type" && (
              <TypeIt
                item={item} locked={busy}
                onResult={(r) => {
                  setUnchecked(r === null);
                  if (r) answer(r.verdict !== "wrong");
                }}
              />
            )}
            {unchecked && (
              <p className="error" role="alert">
                Couldn&apos;t check that. Check your connection, then try again.
              </p>
            )}
            {trouble}
          </div>
          <div className="player-foot">
            <button className="place-skip" disabled={busy} onClick={() => answer(false)}>
              I don&apos;t know this one
            </button>
          </div>
        </div>
      </div>
    </FuriganaContext.Provider>
  );
}

type Unit = Extract<CourseNode, { type: "unit" }>;

/** "hiragana and units 1 to 6": what the test found, in words. */
function knownInWords(path: CourseNode[]): string {
  const out: string[] = [];
  for (const script of ["hiragana", "katakana"]) {
    const sets = path.filter((n) => n.type === "kana" && n.script === script);
    const known = sets.filter((n) => n.known).length;
    if (known) out.push(known === sets.length ? script : `most of ${script}`);
  }
  const units = path.filter((n): n is Unit => n.type === "unit" && n.known);
  if (units.length === 1) out.push("unit 1");
  else if (units.length) out.push(`units 1 to ${units[units.length - 1].order}`);
  return out.length > 1 ? `${out.slice(0, -1).join(", ")} and ${out[out.length - 1]}` : out[0] ?? "";
}

function Result({
  course, lang, busy, trouble, onStartAfter, onAgain,
}: {
  course: Course;
  lang: CourseCode;
  busy: boolean;
  trouble: React.ReactNode;
  onStartAfter: (known: string[]) => void;
  onAgain: () => void;
}) {
  const kai = useKai();
  const known = course.path.filter((n) => n.known);
  const units = known.filter((n): n is Unit => n.type === "unit");
  const last = units[units.length - 1];
  return (
    <div className="place">
      <div role="status">
        <h2>{!course.recommended ? "You're past our last unit" : known.length ? "You start here" : course.path.some((n) => n.done > 0) ? "You carry on here" : "You start at the beginning"}</h2>
        {known.length > 0 && <p>You already know {knownInWords(course.path)}.{!known.some((n) => n.type === "unit" && n.locked) && " It all stays open if you want it."}</p>}
      </div>
      <UpNext course={course} lang={lang} />
      {units.length > 0 && (
        <div>
          <h3>You can already</h3>
          <ul className="place-can">
            {units.slice(-3).reverse().map((u) => (
              <li key={u.id}>{u.can_do}</li>
            ))}
          </ul>
        </div>
      )}
      {trouble}
      {known.length > 0 && (
        <>
          <p>Not quite right? A test this short can be off by a unit or two.</p>
          <div className="place-other">
            {/* Their one free unit no longer moves once used, so going back to a Plus unit would change nothing. */}
            {last && !(last.locked && course.gift?.used) && (
              <button disabled={busy} onClick={() => onStartAfter(known.filter((n) => n !== last).map((n) => n.id))}>
                Start one unit earlier
              </button>
            )}
            <button disabled={busy} onClick={() => onStartAfter([])}>
              Start from the beginning
            </button>
            <button disabled={busy} onClick={onAgain}>
              Take it again
            </button>
          </div>
        </>
      )}
      {!kai.later && <AboutYou lang={lang} />}
      <p>
        <a href={coursePath(lang)}>See {COURSES[lang].way}</a>
      </p>
    </div>
  );
}
