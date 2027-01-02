"use client";

import { useEffect } from "react";
import Icon from "@/components/Icon";
import { COURSES, type CourseCode, coursePath } from "@/lib/course";
import { lessonHref, play, thenHref } from "@/lib/learn";
import { BigKeepsake, type Place } from "@/components/Keepsake";
import { inWords, useCardsToday } from "@/components/CardsToday";
import { chime } from "@/lib/sfx";
import type { Course, Lesson, LessonItem, LessonPlace } from "@/lib/types";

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

/** Where to go from here, as the main button (`second`: something else comes first). */
export function NextStep({ course, unit, next, second = false }: {
  course: CourseCode;
  unit?: string; // the unit just worked on: after its last lesson, "Next" is in another one, so say which
  next: Course["recommended"];
  second?: boolean;
}) {
  const look = `button${second ? "" : " primary"}`;
  if (!next)
    return (
      <a className={look} href={coursePath(course)}>
        Back to {COURSES[course].way}
      </a>
    );
  if (next.type === "unit" && next.locked)
    return (
      <a className={look} href={coursePath(course, "/plus")}>
        <span>Next unit: see Plus</span>
      </a>
    );
  return (
    <a className={look} href={lessonHref(course, next)}>
      <span>
        Next:{" "}
        {next.type === "kana" ? (
          <>
            kana <span lang="ja">{next.title}</span>
          </>
        ) : next.id === unit ? (
          next.lesson_title
        ) : (
          <>
            <span lang={course}>{next.title}</span> · {next.lesson_title}
          </>
        )}
      </span>
    </a>
  );
}

/** The end of a lesson (peak-end rule): a keepsake, what you can say now, and one clear next step.
 * No percentage up front: what was learnt matters more than the score. */
export default function LessonDone({
  lesson,
  course,
  place,
  kept,
  cards,
  rightFirstTime,
  graded,
  missed,
  next,
  then,
  onPractiseMissed,
  onRestart,
}: {
  lesson: Lesson;
  course: CourseCode;
  place: LessonPlace | null;
  kept: boolean; // finished without a connection: here now, in their account later
  cards: number;
  rightFirstTime: number;
  graded: number;
  missed: number;
  next: Course["recommended"];
  then: Course["then"];
  onPractiseMissed: () => void;
  onRestart: () => void;
}) {
  useEffect(() => chime("stamp"), []);
  const today = useCardsToday(course);
  const stamped = place?.stamped_now ?? false;
  const where = lesson.unit?.title ?? lesson.title;
  const story = lesson.story;
  const say = sayables(lesson.items, lesson.lang);
  // No place: the lesson couldn't be saved, so claim nothing about the unit.
  const whole = place !== null && place.done >= place.total; // finished (now or before)
  const kana = lesson.item.startsWith("kana/");
  const spot: Place = lesson.unit ? { unit: lesson.unit.order } : kana ? { kana: lesson.items.flatMap((i) => (i.kind === "info" && i.info.type === "kana" ? [i.info.kana] : []))[0] ?? "あ" } : { story: true };
  const headline = story
    ? "The end"
    : stamped && lesson.unit
      ? course === "es" ? "That number is yours" : `Station ${lesson.unit.order}, stamped`
      : stamped ? "Set complete" : "Lesson complete";
  // This unit opened Then and now: that comes first, while it's fresh.
  const replay = then && !then.done && whole && then.after === lesson.unit?.id ? then : null;

  const phrases = (today?.new ?? 0) > 0 && place !== null;

  return (
    <div className="lesson-done">
      {place && (
        <BigKeepsake
          lang={course} place={spot} title={where} done={place.done} total={place.total} whole={whole}
          date={new Date(place.stamped_at ?? Date.now())}
        />
      )}

      <h2>{headline}</h2>
      {kept && (
        <p className="no-connection" role="status">
          <b>No connection.</b> This lesson is kept on this device and sent to your account when you&apos;re back online.
        </p>
      )}
      {!place && !kept && (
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
            {cards} new word{cards === 1 ? "" : "s"} in your <a href={coursePath(course, "/review")}>cards</a>:
            they come back just before you&apos;d forget.{" "}
          </>
        )}
        {whole && lesson.unit && <>The sentences of this unit join them, a few a day.{" "}</>}
        <span className="dim">
          {graded > 0 && <>Right first time: {rightFirstTime} of {graded}.</>}
        </span>
      </p>

      <div className="done-actions">
        {replay && (
          <a className="button primary then-offer" href={thenHref(course, replay.unit)}>
            <span>Hear your first unit again</span>
            <small>Full speed, no text. See how far you&apos;ve come.</small>
          </a>
        )}
        {/* New phrases go with the lesson: a few minutes now, while the day's words are warm. */}
        {phrases && (
          <a className={`button${replay ? "" : " primary"} then-offer`} href={coursePath(course, "/review")}>
            <span>Then your cards</span>
            <small>{inWords(today!)}</small>
          </a>
        )}
        <NextStep course={course} unit={lesson.unit?.id} next={next} second={replay !== null || phrases} />
        {missed > 0 && (
          <button onClick={onPractiseMissed}>
            Practise the {missed} you missed
          </button>
        )}
      </div>
      <p className="done-more">
        {story ? <a href={coursePath(course, "/read")}>More stories</a> : next && <a href={coursePath(course)}>Back to {COURSES[course].way}</a>}
        {(story || next) && " · "}
        <button className="linklike" onClick={onRestart}>
          {story ? "Read it again" : "Do this lesson again"}
        </button>
      </p>
    </div>
  );
}
