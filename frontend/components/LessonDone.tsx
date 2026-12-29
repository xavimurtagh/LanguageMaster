"use client";

import { useEffect } from "react";
import Icon from "@/components/Icon";
import { COURSES, type CourseCode, coursePath } from "@/lib/course";
import { lessonHref, play } from "@/lib/learn";
import { chime } from "@/lib/sfx";
import type { Course, Lesson, LessonItem, LessonPlace } from "@/lib/types";

const ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"];

/** "22 · XII · 26": a passport-stamp date, the same in every language. */
function stampDate(d: Date): string {
  return `${d.getDate()} · ${ROMAN[d.getMonth()]} · ${String(d.getFullYear()).slice(-2)}`;
}

type Sayable = { text: string; en: string; lang: string; audio?: string | null };

/** What the lesson taught, as things the learner can now say (up to six). */
export function sayables(items: LessonItem[], lang: string): Sayable[] {
  const out: Sayable[] = [];
  const seen = new Set<string>();
  const add = (s: Sayable) => {
    if (s.text && !seen.has(s.text)) {
      seen.add(s.text);
      out.push(s);
    }
  };
  // What was said in a conversation comes first: that is what the lesson was for.
  for (const it of items) if (it.kind === "speak" && it.cue && it.prompt?.text) add({ text: it.prompt.text, en: it.prompt.en ?? "", lang, audio: it.prompt.audio });
  for (const it of items) {
    if (it.kind === "info" && it.info.type === "word") add({ text: it.info.term, en: it.info.meaning, lang });
    else if (it.kind === "info" && it.info.type === "kana") add({ text: it.info.kana, en: it.info.romaji, lang: "ja" });
    else if (it.kind === "tiles" && it.full?.text && it.prompt?.lang === "en" && it.prompt.text)
      add({ text: it.full.text, en: it.prompt.text, lang: it.full.lang });
  }
  return out.slice(0, 6);
}

function lowerFirst(s: string): string {
  return s.charAt(0).toLowerCase() + s.slice(1);
}

/** The end of a lesson (peak-end rule): a stamp, what you can say now, and one clear next step.
 * No percentage up front: what was learnt matters more than the score. */
export default function LessonDone({
  lesson,
  course,
  place,
  cards,
  rightFirstTime,
  graded,
  missed,
  next,
  onPractiseMissed,
  onRestart,
}: {
  lesson: Lesson;
  course: CourseCode;
  place: LessonPlace | null;
  cards: number;
  rightFirstTime: number;
  graded: number;
  missed: number;
  next: Course["recommended"];
  onPractiseMissed: () => void;
  onRestart: () => void;
}) {
  useEffect(() => chime("stamp"), []);
  const stamped = place?.stamped_now ?? false;
  const where = lesson.unit?.title ?? lesson.title;
  const story = lesson.story;
  const say = sayables(lesson.items, lesson.lang);
  // No place: the lesson couldn't be saved, so claim nothing about the unit.
  const whole = place !== null && place.done >= place.total; // finished (now or before)
  const centre = !place ? "✓" : whole ? COURSES[course].stamp : `${place.done}/${place.total}`;
  // After the last lesson of a unit, "Next" is in another unit: say which.
  const nextLabel = !next ? null : next.type === "kana" ? (
    <>
      kana <span lang="ja">{next.title}</span>
    </>
  ) : next.id === lesson.unit?.id ? (
    next.lesson_title
  ) : (
    <>
      <span lang={course}>{next.title}</span> · {next.lesson_title}
    </>
  );

  return (
    <div className="lesson-done">
      <div
        className={`big-stamp${whole ? " whole" : ""}${stamped ? " new" : ""}`}
        role="img"
        aria-label={
          stamped
            ? `Stamp: ${lesson.unit?.title_en ?? where} complete`
            : place
              ? `Stamp: lesson ${place.done} of ${place.total} done`
              : "Stamp: lesson done"
        }
      >
        <small lang={lesson.lang}>{where}</small>
        <b lang={whole ? course : undefined}>{centre}</b>
        <small>{stampDate(new Date())}</small>
      </div>

      <h2>{story ? "The end" : stamped ? (lesson.unit ? "Unit complete" : "Set complete") : "Lesson complete"}</h2>
      {!place && (
        <p className="error-text" role="alert">
          Your progress couldn&apos;t be saved - check your connection, then do this lesson again.
        </p>
      )}
      {place?.can_do &&
        (whole ? (
          <p className="done-cando">You can now {lowerFirst(place.can_do)}.</p>
        ) : (
          <p className="done-cando">
            {place.done} of {place.total} lessons towards: {lowerFirst(place.can_do)}.
          </p>
        ))}

      {say.length > 0 && (
        <section className="done-say" aria-labelledby="done-say-title">
          <h3 id="done-say-title" className="label">
            {lesson.unit || story ? "You can say" : "You can read"}
          </h3>
          <ul>
            {say.map((s) => (
              <li key={s.text}>
                <button className="icon-btn" aria-label={`Listen: ${s.text}`} onClick={() => play(s.lang, s.audio ?? s.text)}>
                  <Icon name="sound" size={18} />
                </button>
                <span>
                  <b lang={s.lang}>{s.text}</b>
                  <span className="dim">{s.en}</span>
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <p className="done-facts">
        {cards > 0 && (
          <>
            {cards} new word{cards === 1 ? "" : "s"} in your <a href={coursePath(course, "/review")}>review deck</a>:
            they come back just before you&apos;d forget.{" "}
          </>
        )}
        <span className="dim">
          Right first time: {rightFirstTime} of {graded}.
        </span>
      </p>

      <div className="done-actions">
        {next?.type === "unit" && next.locked ? (
          <a className="button primary" href={coursePath(course, "/plus")}>
            <span>Next unit: see Plus</span>
          </a>
        ) : next ? (
          <a className="button primary" href={lessonHref(course, next)}>
            <span>Next: {nextLabel}</span>
          </a>
        ) : (
          <a className="button primary" href={coursePath(course)}>
            Back to your trip
          </a>
        )}
        {missed > 0 && (
          <button onClick={onPractiseMissed}>
            Practise the {missed} you missed
          </button>
        )}
      </div>
      <p className="done-more">
        {story ? <a href={coursePath(course, "/read")}>More stories</a> : next && <a href={coursePath(course)}>Back to your trip</a>}
        {(story || next) && " · "}
        <button className="linklike" onClick={onRestart}>
          {story ? "Read it again" : "Do this lesson again"}
        </button>
      </p>
    </div>
  );
}
