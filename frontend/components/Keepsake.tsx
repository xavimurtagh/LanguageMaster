import { Motif, motifOf } from "@/components/Motif";
import type { CourseCode } from "@/lib/course";

/** What a place in the course is: a unit by its number, a kana row by a character, or a story. */
export type Place = { unit: number } | { kana: string } | { story: true };

const drawing = (lang: CourseCode, place: Place) => ("unit" in place ? motifOf(lang, place.unit) : "book");

/** A house number painted on tiles, as on a street in Spain or Mexico. 34 by 34. */
export function NumberTile({ n, x = 0, y = 0, size = 34 }: { n: string | number; x?: number; y?: number; size?: number }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${size / 34})`}>
      <rect x="1" y="1" width="32" height="32" rx="2" fill="#fdf8ea" stroke="#1e2a3b" strokeWidth="2" />
      <rect x="4.5" y="4.5" width="25" height="25" fill="none" stroke="#2450a4" strokeWidth="2" />
      <path d="M4 4l5 5M30 4l-5 5M4 30l5-5M30 30l-5-5" stroke="#e9a92c" strokeWidth="2.5" />
      <text x="17" y={String(n).length > 1 ? 22 : 23} textAnchor="middle" fontSize={String(n).length > 1 ? 14 : 17} fontWeight="700" fill="#2450a4" className="svg-display">
        {n}
      </text>
    </g>
  );
}

/** The date in the language of the course, as it would be stamped: "3 DIC" or "12/3". */
function stampDate(lang: CourseCode, at: Date): string {
  return lang === "ja"
    ? new Intl.DateTimeFormat("ja-JP", { month: "numeric", day: "numeric" }).format(at)
    : new Intl.DateTimeFormat("es-ES", { day: "numeric", month: "short" }).format(at).replace(".", "").toUpperCase();
}

/** A finished unit's keepsake with its date: the house's tile, or the station's stamp. */
export function Keepsake({ lang, place, at }: { lang: CourseCode; place: Place; at: string }) {
  const d = new Date(at);
  if (Number.isNaN(d.getTime())) return null;
  const spoken = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long" }).format(d);
  return (
    <span className={`keepsake keepsake-${lang}`} role="img" aria-label={`Finished on ${spoken}`}>
      {lang === "es" ? (
        <svg viewBox="0 0 34 34" aria-hidden="true">
          <NumberTile n={"unit" in place ? place.unit : ""} />
        </svg>
      ) : (
        <StationStamp place={place} />
      )}
      <small>{stampDate(lang, d)}</small>
    </span>
  );
}

function StationStamp({ place }: { place: Place }) {
  return (
    <svg viewBox="0 0 48 48" aria-hidden="true">
      <circle cx="24" cy="24" r="22" fill="none" stroke="currentColor" strokeWidth="2.6" />
      <circle cx="24" cy="24" r="18.5" fill="none" stroke="currentColor" strokeWidth="1.2" />
      {"kana" in place ? (
        <text x="24" y="32" textAnchor="middle" fontSize="23" fontWeight="700" fill="currentColor">
          {place.kana}
        </text>
      ) : (
        <Motif name={drawing("ja", place)} x={12} y={12} size={24} />
      )}
    </svg>
  );
}

/** The top of the end-of-lesson screen. Whole: the tile or stamp itself. On the way there:
 * one tile painted per lesson, or one stop reached. */
export function BigKeepsake({
  lang, place, title, done, total, whole, date,
}: {
  lang: CourseCode; place: Place; title: string; done: number; total: number; whole: boolean; date: Date;
}) {
  const label = whole ? `${"unit" in place ? `Unit ${place.unit}` : title}: finished` : `${done} of ${total} lessons done`;
  if (!whole)
    return (
      <div className={`steps-done steps-${lang}`} role="img" aria-label={label}>
        {Array.from({ length: total }, (_, i) => (
          <i key={i} className={`${i < done ? "done" : ""}${i === done - 1 ? " last" : ""}`} />
        ))}
      </div>
    );
  return (
    <div className={`big-keepsake big-keepsake-${lang}`} role="img" aria-label={label}>
      {lang === "es" ? (
        <div className="big-tile">
          {"unit" in place ? <b>{place.unit}</b> : <svg viewBox="0 0 24 24" aria-hidden="true"><Motif name="book" /></svg>}
          <span lang="es">{title}</span>
        </div>
      ) : (
        <div className="big-stamp">
          <span lang="ja">
            {title}
          </span>
          {"kana" in place ? (
            <b lang="ja">{place.kana}</b>
          ) : (
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <Motif name={drawing(lang, place)} />
            </svg>
          )}
          <small>
            {stampDate("ja", date)} 済
          </small>
        </div>
      )}
    </div>
  );
}
