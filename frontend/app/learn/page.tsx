"use client";

import { useEffect, useState } from "react";
import LessonPlayer from "@/components/LessonPlayer";
import { api, errorText } from "@/lib/api";
import type { Lesson } from "@/lib/types";

/** One lesson: /learn/?unit=es-01&lesson=words1 or /learn/?kana=h1 */
export default function LessonPage() {
  const [lesson, setLesson] = useState<Lesson | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [round, setRound] = useState(0);

  useEffect(() => {
    const q = new URLSearchParams(window.location.search);
    const kana = q.get("kana");
    const unit = q.get("unit");
    const name = q.get("lesson");
    const path = kana
      ? `/api/learn/kana/${encodeURIComponent(kana)}`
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
    api(`${path}?seed=${seed}`)
      .then(async (r) => (r.ok ? r.json() : Promise.reject(await errorText(r))))
      .then(setLesson)
      .catch((e) => setError(typeof e === "string" ? e : "Can't reach the LanguageMaster server."));
  }, [round]);

  return (
    <div className="lesson-shell">
      {error && (
        <div className="lesson-done">
          <p className="error">{error}</p>
          <a className="button" href="/">
            Back to course
          </a>
        </div>
      )}
      {!lesson && !error && <p className="dim center">Loading…</p>}
      {lesson && (
        <>
          <div className="lesson-title">
            {lesson.unit ? `${lesson.unit.title} · ` : "Kana · "}
            {lesson.title}
          </div>
          <LessonPlayer key={round} lesson={lesson} onRestart={() => setRound(round + 1)} />
        </>
      )}
    </div>
  );
}
