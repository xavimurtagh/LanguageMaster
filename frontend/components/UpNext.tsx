import { Platform } from "@/components/RailLine";
import { Door } from "@/components/Street";
import { type Group, type KanaNode, spotOf } from "@/components/UnitDetail";
import { type CourseCode, coursePath } from "@/lib/course";
import { lessonHref } from "@/lib/learn";
import type { Course, CourseNode } from "@/lib/types";

/** Consecutive kana sets of one script share one stop. */
function groupPath(path: CourseNode[]): Group[] {
  const out: Group[] = [];
  for (const node of path) {
    const last = out[out.length - 1];
    if (node.type === "kana") {
      if (last?.kind === "kana" && last.nodes[0].script === node.script) last.nodes.push(node);
      else out.push({ kind: "kana", nodes: [node] });
    } else out.push({ kind: "unit", node });
  }
  return out;
}

/** Places by level: the kana come before the first unit, so they join its level. */
export function legs(path: CourseNode[]): { level: string; groups: Group[] }[] {
  const out: { level: string; groups: Group[] }[] = [];
  let pending: Group[] = [];
  for (const g of groupPath(path)) {
    if (g.kind === "kana") {
      (out.length ? out[out.length - 1].groups : pending).push(g);
      continue;
    }
    if (out.length === 0 || out[out.length - 1].level !== g.node.level) out.push({ level: g.node.level, groups: [] });
    const leg = out[out.length - 1];
    leg.groups.push(...pending, g);
    pending = [];
  }
  if (pending.length) out.push({ level: "", groups: pending });
  return out;
}

// -- up next -----------------------------------------------------------------------

interface Next {
  kicker: string;
  title: string;
  titleLang?: string;
  en: string | null;
  text: string;
  lesson: string;
  mark: string | null;
  go: { href: string; label: string } | null;
  before?: string;
  after?: string;
}

/** What to do now, in words; the two looks draw it differently. */
function nextUp(course: Course, lang: CourseCode, groups: Group[]): Next {
  const rec = course.recommended;
  const placed = course.path.some((n) => n.known); // they came knowing part of it
  const done = lang === "es" ? "Every door is open." : "Every station is stamped.";
  if (!rec && placed)
    return {
      kicker: "Past the last unit", title: lang === "es" ? "You know this whole street." : "You know the whole line.",
      en: null, lesson: "", mark: null, go: { href: coursePath(lang, "/read"), label: "Read a story" },
      text: "New units are on the way. Until then there are stories, and any unit you'd like to polish.",
    };
  if (!rec)
    return {
      kicker: "All done", title: done, en: null, lesson: "", mark: null, go: null,
      text: "More units are on the way. Keep your words fresh in Review, and read the stories again.",
    };
  const node = course.path.find((n) => n.id === rec.id);
  const here = groups.findIndex((g) => (g.kind === "unit" ? g.node.id === rec.id : g.nodes.some((n) => n.id === rec.id)));
  const spot = groups[here] && spotOf(groups[here]);
  const base = {
    title: rec.title, titleLang: lang, mark: spot?.mark ?? null,
    before: groups[here - 1] && spotOf(groups[here - 1]).title,
    after: groups[here + 1] && spotOf(groups[here + 1]).title,
  };
  if (rec.type === "unit" && rec.locked) {
    const gift = course.path.find((n) => n.id === course.gift?.unit);
    // What is free is done: the next step is Plus. Said plainly, once, here.
    return {
      ...base,
      kicker: !course.gift ? "Free basics complete" : gift?.type === "unit" && gift.stamped_at ? "Free unit complete" : "Your next unit", en: node?.type === "unit" ? node.title_en : null, lesson: "",
      text: course.gift
        ? "This one is part of Plus. The units you have free stay open, and Review keeps your words fresh."
        : "Your next unit is part of Plus. Everything so far stays free, and Review keeps your words fresh.",
      go: { href: coursePath(lang, "/plus"), label: "See Plus" },
    };
  }
  const go = { href: lessonHref(lang, rec), label: lang === "es" ? "Knock" : "Get on" };
  const kicker = lang === "es" ? "Next door · 5 min" : "Next train · 5 min";
  if (rec.type === "unit" && node?.type === "unit") {
    const index = node.lessons.findIndex((l) => l.id === rec.lesson);
    return {
      ...base, kicker, go, en: node.title_en,
      text: rec.id === course.gift?.unit ? `${node.can_do}. This unit is free for you; the ones after it are part of Plus.` : node.can_do,
      lesson: `Lesson ${index + 1} of ${node.lessons.length}: ${rec.lesson_title}`,
    };
  }
  if (node?.type === "kana") {
    const sets = course.path.filter((n): n is KanaNode => n.type === "kana" && n.script === node.script);
    return {
      ...base, kicker, go, en: node.script === "hiragana" ? "Hiragana" : "Katakana",
      text: `${node.count} new characters, with words you can already read.`,
      lesson: `Set ${sets.findIndex((n) => n.id === node.id) + 1} of ${sets.length}`,
    };
  }
  return { ...base, kicker, go, en: null, text: "", lesson: "" };
}

/** From this many cards on, a day begins with Review. */
export const WORTH_IT = 5;
const SET = 20; // cards in one sitting: the review page stops there and asks

/** Review before the lesson: what is about to be forgotten comes first, and it warms up. */
export function ReviewFirst({ lang, due }: { lang: CourseCode; due: number }) {
  const minutes = Math.max(1, Math.round((Math.min(due, SET) * 9) / 60)); // 9 seconds a card
  return (
    <section className="review-first" aria-labelledby="review-first-title">
      <div>
        <h2 id="review-first-title">First, a warm-up</h2>
        <p>
          {due <= SET ? due : `${SET} of ${due}`} cards · {minutes} min
        </p>
      </div>
      <a className="button" href={coursePath(lang, "/review")}>
        Review
      </a>
    </section>
  );
}

/** The one thing to do now, drawn as the course's own place. */
export default function UpNext({ course, lang }: { course: Course; lang: CourseCode }) {
  const groups = legs(course.path).flatMap((l) => l.groups);
  const n = nextUp(course, lang, groups);
  const title = (
    <h2 id="up-next-title">
      <span lang={n.titleLang}>{n.title}</span>
      {n.en && <span className="up-next-en">{n.en}</span>}
    </h2>
  );
  const rest = (
    <>
      {n.text && <p>{n.text}</p>}
      {n.lesson && <span className="up-next-lesson">{n.lesson}</span>}
      {n.go && (
        <a className="button primary up-next-go" href={n.go.href}>
          {n.go.label}
        </a>
      )}
    </>
  );
  if (lang === "ja")
    return (
      <section className="up-next platform" aria-labelledby="up-next-title">
        <div className="platform-view">
          <Platform />
          <div className="big-sign">
            {n.mark && (
              <span className="sign-mark" lang="ja" aria-hidden="true">
                {n.mark}
              </span>
            )}
            {title}
            <i aria-hidden="true" />
            {(n.before || n.after) && (
              <span className="big-sign-ends" lang="ja" aria-hidden="true">
                <span>{n.before}</span>
                <span>{n.after && `${n.after} ▸`}</span>
              </span>
            )}
          </div>
        </div>
        <div className="platform-text">
          <span className="up-next-kicker">{n.kicker}</span>
          {rest}
        </div>
      </section>
    );
  return (
    <section className="up-next wall" aria-labelledby="up-next-title">
      <div className="wall-text">
        <span className="up-next-kicker">{n.kicker}</span>
        {title}
        {rest}
      </div>
      <Door n={n.mark ? Number(n.mark) : null} />
    </section>
  );
}
