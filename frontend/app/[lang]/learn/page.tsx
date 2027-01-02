"use client";

import { useEffect, useState } from "react";
import LessonPlayer from "@/components/LessonPlayer";
import { api, errorText, ONLY_A_MOMENT, unreachable, within } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { coursePath, isCourse } from "@/lib/course";
import { rememberVariant } from "@/lib/learn";
import { savedLesson } from "@/lib/offline";
import { useCourse } from "@/lib/useCourse";
import type { Lesson } from "@/lib/types";

/** One lesson: /es/learn/?unit=es-01&lesson=words1 /ja/learn/?kana=h1 /es/learn/?story=es-s1 or /es/learn/?then=es-01 */
export default function LessonPage() {
  const [lesson, setLesson] = useState<Lesson | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [round, setRound] = useState(0);
  const course = useCourse();

  useEffect(() => {
    const q = new URLSearchParams(window.location.search);
    const kana = q.get("kana");
    const story = q.get("story");
    const then = q.get("then");
    const unit = q.get("unit");
    const name = q.get("lesson");
    const path = kana
      ? `/api/learn/kana/${encodeURIComponent(kana)}`
      : story
        ? `/api/learn/story/${encodeURIComponent(story)}`
      : then
        ? `/api/learn/then/${encodeURIComponent(then)}`
      : unit && name
        ? `/api/learn/lesson/${encodeURIComponent(unit)}/${encodeURIComponent(name)}`
        : null;
    if (!path) {
      setError("That lesson doesn't exist.");
      return;
    }
    setLesson(null);
    // A new shuffle each round, so practising again isn't a memory test of positions.
    const seed = round === 0 ? 0 : Math.floor(Math.random() * 1_000_000);
    const load = async (): Promise<Response | Lesson> => {
      const saved = kana || unit ? await savedLesson(kana ? `kana/${kana}` : `${unit}/${name}`) : null;
      if (!saved) return api(`${path}?seed=${seed}`);
      // Saved here: used when there is no connection, or too little of one.
      if (!navigator.onLine) return saved;
      return within(api(`${path}?seed=${seed}`), ONLY_A_MOMENT).then((r) => (unreachable(r) ? saved : r), () => saved);
    };
    load()
      .then(async (r) => {
        if (!(r instanceof Response)) return r;
        // A Plus unit for a free learner: the server says so, the paywall explains.
        if (r.status === 402) {
          window.location.replace(coursePath(course, "/plus"));
          return new Promise<never>(() => undefined);
        }
        return r.ok ? r.json() : Promise.reject(await errorText(r));
      })
      .then((l: Lesson) => {
        // A lesson opened under the other course (an old or hand-typed link): go to its own course.
        if (l.lang !== course && isCourse(l.lang)) {
          window.location.replace(coursePath(l.lang, `/learn${window.location.search}`));
          return;
        }
        if (l.variant !== undefined) rememberVariant(l.lang, l.variant); // unit lessons say which
        setLesson(l);
      })
      .catch((e) =>
        setError(
          typeof e === "string" ? e
            : navigator.onLine ? `Can't reach the ${APP_NAME} server.`
            : "This lesson isn't saved on this device, so it needs a connection.",
        ),
      );
  }, [round, course]);

  return (
    <div className="lesson-shell">
      {error && (
        <div className="lesson-done">
          <p className="error">{error}</p>
          <a className="button" href={coursePath(course)}>
            Back to course
          </a>
        </div>
      )}
      {!lesson && !error && <p className="dim center">Loading…</p>}
      {lesson && (
        <>
          <div className="lesson-title">
            {lesson.story ? "Story · " : lesson.unit ? `${lesson.unit.title} · ` : "Kana · "}
            {lesson.title}
          </div>
          <LessonPlayer key={round} lesson={lesson} onRestart={() => setRound(round + 1)} />
        </>
      )}
    </div>
  );
}
