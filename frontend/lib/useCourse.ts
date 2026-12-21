"use client";

import { useParams } from "next/navigation";
import { type CourseCode, isCourse } from "./course";

/** The course of the page being shown. Only meaningful inside app/[lang]/. */
export function useCourse(): CourseCode {
  const params = useParams<{ lang?: string }>();
  const lang = params?.lang;
  return isCourse(lang) ? lang : "es";
}
