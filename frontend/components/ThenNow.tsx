"use client";

import { type ReactNode, useEffect } from "react";
import Icon from "@/components/Icon";
import { SceneArt, pictureAt } from "@/components/Scene";
import { COURSES, type CourseCode, coursePath } from "@/lib/course";
import { play } from "@/lib/learn";
import { chime } from "@/lib/sfx";
import type { Lesson, LessonItem, SceneLine } from "@/lib/types";

const lineCount = (n: number) => `${n === 0 ? "No" : n} line${n === 1 ? "" : "s"}`;

/** The end of Then and now. Both numbers were counted the same way: lines they needed explained.
 * With no count from the first time, none is claimed. */
export default function ThenNow({ lesson, course, helped, saved, nextStep, onRestart }: {
  lesson: Lesson;
  course: CourseCode;
  helped: Set<number>;
  saved: boolean;
  nextStep: ReactNode;
  onRestart: () => void;
}) {
  useEffect(() => chime("stamp"), []);
  const replay = lesson.items.find((i): i is Extract<LessonItem, { kind: "replay" }> => i.kind === "replay");
  const then = lesson.then;
  if (!replay || !then) return null;
  const scene = replay.scenes[0];
  const last = scene.lines.length - 1;
  const lines = replay.scenes.flatMap((s) => s.lines);
  const missed = [...helped].sort((a, b) => a - b).map((i) => lines[i]);
  const today = missed.length;
  const headline =
    then.helped !== null && today < then.helped
      ? "Look how far you've come"
      : today * 4 <= lines.length
        ? "Full speed, and you followed it"
        : "Full speed is still hard";

  return (
    <div className="lesson-done then-now">
      <h2>{headline}</h2>
      <div className="then-panels">
        <Panel
          title="Then"
          when={new Date(then.at).toLocaleDateString(undefined, { day: "numeric", month: "long" })}
          how="Slower, with the text"
          count={then.helped}
          picture={<SceneArt picture={pictureAt(scene, last)} />}
          subtitle={scene.lines[last]}
          lang={lesson.lang}
        />
        <Panel title="Today" when="" how="Full speed, no text" count={today} picture={<SceneArt picture={pictureAt(scene, last)} talking />} />
      </div>
      {!saved && (
        <p className="error-text" role="alert">
          This couldn&apos;t be saved. Check your connection if you want to do it again.
        </p>
      )}
      {missed.length > 0 && (
        <section className="done-say" aria-labelledby="then-missed">
          <h3 id="then-missed" className="label">
            Hear {missed.length === 1 ? "this one" : "these"} again
          </h3>
          <ul>
            {missed.map((l, i) => (
              <li key={i}>
                <button className="icon-btn" aria-label={`Listen: ${l.text}`} onClick={() => play(lesson.lang, l.text ?? "", { voice: l.voice, fast: true })}>
                  <Icon name="sound" size={18} />
                </button>
                <span>
                  <b lang={lesson.lang}>{l.text}</b>
                  <span className="dim">{l.en}</span>
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
      <div className="done-actions">{nextStep}</div>
      <p className="done-more">
        <a href={coursePath(course)}>Back to {COURSES[course].way}</a>
        {" · "}
        <button className="linklike" onClick={onRestart}>
          Hear it again
        </button>
      </p>
    </div>
  );
}

function Panel({ title, when, how, count, picture, subtitle, lang }: {
  title: string;
  when: string;
  how: string;
  count: number | null;
  picture: ReactNode;
  subtitle?: SceneLine;
  lang?: string;
}) {
  return (
    <section className="then-panel">
      <h3>
        {title}
        {when && <span className="dim"> {when}</span>}
      </h3>
      <div className="then-picture">
        {picture}
        {subtitle && (
          <div className="then-subtitle" aria-hidden="true">
            <b lang={lang}>{subtitle.text}</b>
            <span>{subtitle.en}</span>
          </div>
        )}
      </div>
      <p>{how}</p>
      {count !== null && (
        <p className="then-count">
          <b>{lineCount(count)}</b> explained
        </p>
      )}
    </section>
  );
}
