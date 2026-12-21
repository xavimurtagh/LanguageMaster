"use client";

import { useEffect, useState } from "react";
import { APP_NAME } from "@/lib/brand";
import { COURSE_CODES, COURSES, type CourseCode, coursePath, lastCourse } from "@/lib/course";

const PITCH: Record<CourseCode, { hello: string; line: string }> = {
  es: { hello: "¡Hola!", line: "Real grammar, real conversations, kind feedback on your accents." },
  ja: { hello: "こんにちは", line: "Kana first, kanji with furigana, nothing you can't read yet." },
};

/** The site root: back to your last course, or choose one. ?choose shows the choice anyway. */
export default function ChooseCourse() {
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const last = lastCourse();
    if (last && !new URLSearchParams(window.location.search).has("choose")) {
      window.location.replace(coursePath(last));
      return;
    }
    setReady(true);
  }, []);

  if (!ready) return null; // redirecting, or deciding whether to: avoids a flash of the chooser

  return (
    <main className="choose-shell">
      <p className="choose-brand">{APP_NAME}</p>
      <h1>What would you like to learn?</h1>
      <div className="choose-grid">
        {COURSE_CODES.map((code) => (
          <a key={code} className="choose-card" href={coursePath(code)} data-course={code}>
            <span className="choose-hello" lang={code}>
              {PITCH[code].hello}
            </span>
            <b>
              {COURSES[code].name} <span lang={code}>· {COURSES[code].native}</span>
            </b>
            <span className="dim">{PITCH[code].line}</span>
          </a>
        ))}
      </div>
      <p className="dim small">You can add the other language any time; each keeps its own progress.</p>
    </main>
  );
}
