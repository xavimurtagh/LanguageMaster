import { COURSES, type CourseCode } from "@/lib/course";

/** A passport stamp with the day a unit (or a script) was finished. */
export default function Stamp({ lang, at }: { lang: CourseCode; at: string }) {
  const d = new Date(at);
  if (Number.isNaN(d.getTime())) return null;
  const date =
    lang === "ja"
      ? new Intl.DateTimeFormat("ja-JP", { month: "numeric", day: "numeric" }).format(d)
      : new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "short" }).format(d).replace(".", "").toUpperCase();
  const spoken = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long" }).format(d);
  return (
    <span className={`stamp stamp-${lang}`} role="img" aria-label={`Finished on ${spoken}`}>
      <b lang={lang}>{COURSES[lang].stamp}</b>
      <small>{date}</small>
    </span>
  );
}
