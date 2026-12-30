"use client";

import { useEffect } from "react";
import { type CourseCode, LAST_COURSE_KEY } from "@/lib/course";
import { knownVariant, showVariant } from "@/lib/learn";

export default function RememberCourse({ lang }: { lang: CourseCode }) {
  useEffect(() => {
    showVariant(knownVariant(lang));
    try {
      localStorage.setItem(LAST_COURSE_KEY, lang);
    } catch {
      // private mode or storage full: the course still works, it just isn't remembered
    }
  }, [lang]);
  return null;
}
