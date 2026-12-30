/** Each language is its own course, at its own address: /es/..., /ja/... */
export const COURSES = {
  // Each course has a look taken from how its places number and name themselves (docs/ADD_A_LANGUAGE.md):
  // `way` is the learner's way through it, `kept` what a finished unit leaves them.
  es: { name: "Spanish", native: "Español", way: "your street", kept: "Your house numbers" },
  ja: { name: "Japanese", native: "日本語", way: "the line", kept: "Your station stamps" },
} as const;

export type CourseCode = keyof typeof COURSES;
export const COURSE_CODES = Object.keys(COURSES) as CourseCode[];

/** The browser remembers the last course, so the site root can send people back to it. */
export const LAST_COURSE_KEY = "lm_lang";

export function isCourse(x: unknown): x is CourseCode {
  return typeof x === "string" && Object.prototype.hasOwnProperty.call(COURSES, x);
}

/** A page inside a course: coursePath("ja", "/review") -> "/ja/review/". */
export function coursePath(lang: CourseCode, path = "/"): string {
  const rest = path.replace(/^\/+/, "");
  if (!rest) return `/${lang}/`;
  const q = rest.search(/[?#]/);
  const p = q === -1 ? rest : rest.slice(0, q);
  const query = q === -1 ? "" : rest.slice(q);
  return `/${lang}/${p.endsWith("/") || !p ? p : `${p}/`}${query}`;
}

/** The last course this browser used, or null (read it in an effect: no localStorage on the server). */
export function lastCourse(): CourseCode | null {
  try {
    const v = localStorage.getItem(LAST_COURSE_KEY);
    return isCourse(v) ? v : null;
  } catch {
    return null;
  }
}
