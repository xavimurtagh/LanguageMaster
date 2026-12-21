"use client";

import { useEffect } from "react";
import { type CourseCode, LAST_COURSE_KEY } from "@/lib/course";

export default function RememberCourse({ lang }: { lang: CourseCode }) {
  useEffect(() => {
    try {
      localStorage.setItem(LAST_COURSE_KEY, lang);
    } catch {
      // private mode or storage full: the course still works, it just isn't remembered
    }
  }, [lang]);
  return null;
}
