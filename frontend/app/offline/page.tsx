"use client";

import { useEffect, useState } from "react";
import { APP_NAME } from "@/lib/brand";
import { type CourseCode, COURSES, coursePath, lastCourse } from "@/lib/course";

/** In place of a page that isn't on this device, when there is no connection (offline/sw.js). */
export default function NoConnection() {
  const [course, setCourse] = useState<CourseCode | null>(null);
  useEffect(() => setCourse(lastCourse()), []);
  return (
    <main className="choose-shell">
      <p className="choose-brand">{APP_NAME}</p>
      <h1>This page needs a connection</h1>
      <p>The lessons you saved work without one.</p>
      <p>
        <a className="button primary" href={course ? coursePath(course) : "/"}>
          {course ? `Back to ${COURSES[course].way}` : "Back to your lessons"}
        </a>
      </p>
    </main>
  );
}
