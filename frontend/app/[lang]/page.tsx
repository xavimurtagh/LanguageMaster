"use client";

import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import NavLinks from "@/components/NavLinks";
import { VariantGate } from "@/components/VariantChoice";
import { api } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { COURSES, type CourseCode, coursePath } from "@/lib/course";
import { useCourse } from "@/lib/useCourse";
import { lessonHref, rememberVariant } from "@/lib/learn";
import type { Course, CourseNode } from "@/lib/types";

type UnitNode = Extract<CourseNode, { type: "unit" }>;
type KanaNode = Extract<CourseNode, { type: "kana" }>;

const LEVEL_NAMES: Record<string, string> = {
  A1: "Beginner: everyday basics",
  A2: "Elementary: past, plans and routines",
};

// -- dates -------------------------------------------------------------------------

/** "2026-12-21" as a local date (noon, so no time zone can move it to another day). */
function localDay(iso: string): Date {
  return new Date(`${iso.slice(0, 10)}T12:00:00`);
}

function isoDay(d: Date): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

// -- the week ----------------------------------------------------------------------

const DAY_LETTERS = ["M", "T", "W", "T", "F", "S", "S"];
const DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

/** Days practised this week, Monday to Sunday. A count of days, never a streak to lose. */
function Week({ today, practised }: { today: string; practised: string[] }) {
  const now = localDay(today);
  const monday = new Date(now);
  monday.setDate(now.getDate() - ((now.getDay() + 6) % 7));
  const done = new Set(practised);
  const days = DAY_LETTERS.map((letter, i) => {
    const d = new Date(monday);
    d.setDate(monday.getDate() + i);
    const iso = isoDay(d);
    return { letter, name: DAY_NAMES[i], done: done.has(iso), today: iso === today, future: iso > today };
  });
  const count = days.filter((d) => d.done).length;
  return (
    <div className="week" role="img" aria-label={`Practised on ${count} ${count === 1 ? "day" : "days"} this week`}>
      {days.map((d) => (
        <span
          key={d.name}
          className={`week-day${d.done ? " done" : ""}${d.today ? " today" : ""}${d.future ? " future" : ""}`}
          title={d.name}
        >
          <i />
          {d.letter}
        </span>
      ))}
    </div>
  );
}

// -- stamps ------------------------------------------------------------------------

/** A passport stamp with the day a unit (or a script) was finished. */
function Stamp({ lang, at }: { lang: CourseCode; at: string }) {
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

// -- the trip ----------------------------------------------------------------------

function Meter({ done, total }: { done: number; total: number }) {
  return (
    <div
      className="meter"
      role="progressbar"
      aria-label="Lessons done"
      aria-valuemin={0}
      aria-valuemax={total}
      aria-valuenow={done}
      aria-valuetext={`${done} of ${total} lessons`}
    >
      <b style={{ width: `${(100 * done) / total}%` }} />
    </div>
  );
}

function Postcard({ node, lang, next }: { node: UnitNode; lang: CourseCode; next: boolean }) {
  const state = node.stamped_at ? " done" : node.locked ? " locked" : next ? " next" : "";
  return (
    <li className={`postcard${state}`} id={node.id}>
      <div className="postcard-art" aria-hidden="true">
        {node.order}
      </div>
      <div className="postcard-body">
        <span className="postcard-kicker">
          Unit {node.order}
          {next && !node.locked && <span className="postcard-next"> · up next</span>}
        </span>
        <h3>
          <span lang={lang}>{node.title}</span> <span className="postcard-en">{node.title_en}</span>
        </h3>
        <p className="postcard-cando">{node.can_do}</p>
        {!node.stamped_at && node.done > 0 && (
          <>
            <Meter done={node.done} total={node.total} />
            <span className="postcard-count">
              {node.done} of {node.total} lessons
            </span>
          </>
        )}
        {node.locked ? (
          <a className="postcard-plus" href={coursePath(lang, "/plus")} aria-label={`Unit ${node.order} is in Plus: see Plus`}>
            <Icon name="lock" size={16} /> Plus
          </a>
        ) : (
        /* Lessons are open where the learner is; folded elsewhere, so the trip stays short. */
        <details className="lessons" open={next || (node.done > 0 && !node.stamped_at)}>
          <summary>{node.stamped_at ? "Practise again" : `${node.total} lessons`}</summary>
          <ul className="lesson-pills" aria-label={`Lessons in ${node.title_en}`}>
            {node.lessons.map((l) => (
              <li key={l.id}>
                <a
                  className={`lesson-pill${l.done ? " done" : ""}`}
                  href={lessonHref(lang, { type: "unit", id: node.id, lesson: l.id })}
                  title={l.best !== null ? `Best: ${Math.round(l.best * 100)}%` : undefined}
                >
                  {l.done && <span aria-label="done">✓</span>}
                  {l.title}
                </a>
              </li>
            ))}
          </ul>
        </details>
        )}
      </div>
      {node.stamped_at && <Stamp lang={lang} at={node.stamped_at} />}
    </li>
  );
}

function KanaPostcard({ nodes, nextId }: { nodes: KanaNode[]; nextId?: string }) {
  const script = nodes[0].script;
  const done = nodes.filter((n) => n.done).length;
  const finished = done === nodes.length;
  // The script's stamp: the day its last set was finished.
  const stamped = finished ? nodes.reduce((m, n) => (n.stamped_at && n.stamped_at > m ? n.stamped_at : m), "") : "";
  const next = nodes.some((n) => n.id === nextId);
  return (
    <li className={`postcard${finished ? " done" : next ? " next" : ""}`}>
      <div className="postcard-art kana" aria-hidden="true" lang="ja">
        {script === "hiragana" ? "あ" : "ア"}
      </div>
      <div className="postcard-body">
        <span className="postcard-kicker">
          {script === "hiragana" ? "Script 1" : "Script 2"}
          {next && <span className="postcard-next"> · up next</span>}
        </span>
        <h3>
          <span lang="ja">{script === "hiragana" ? "ひらがな" : "カタカナ"}</span>{" "}
          <span className="postcard-en">{script === "hiragana" ? "Hiragana" : "Katakana"}</span>
        </h3>
        <p className="postcard-cando">
          {script === "hiragana" ? "Read the sounds of Japanese." : "Read borrowed words and names."}
        </p>
        {!finished && (
          <>
            <Meter done={done} total={nodes.length} />
            <span className="postcard-count">
              {done} of {nodes.length} sets
            </span>
          </>
        )}
        <ul className="kana-tiles" aria-label={`${script === "hiragana" ? "Hiragana" : "Katakana"} sets`}>
          {nodes.map((n) => (
            <li key={n.id}>
              <a
                href={lessonHref("ja", { type: "kana", id: n.id })}
                className={`kana-tile${n.done ? " done" : ""}${n.id === nextId ? " next" : ""}`}
                aria-label={`${n.title}${n.done ? ", done" : `, ${n.count} new`}`}
              >
                <span className="kana-chars" lang="ja">
                  {n.chars.slice(0, n.chars[0].length > 1 ? 1 : 3).join("")}
                </span>
                <span className="kana-label" aria-hidden="true">
                  {n.done ? "✓" : `${n.count} new`}
                </span>
              </a>
            </li>
          ))}
        </ul>
      </div>
      {stamped && <Stamp lang="ja" at={stamped} />}
    </li>
  );
}

type Group = { kind: "unit"; node: UnitNode } | { kind: "kana"; nodes: KanaNode[] };

/** Consecutive kana sets of one script share one postcard. */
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

/** Postcards by level: the kana come before the first unit, so they join its level. */
function legs(path: CourseNode[]): { level: string; groups: Group[] }[] {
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

function UpNext({ course, lang }: { course: Course; lang: CourseCode }) {
  const rec = course.recommended;
  const started = course.path.some((n) => n.done > 0);
  if (!rec) {
    return (
      <section className="up-next" aria-labelledby="up-next-title">
        <span className="label">Trip complete</span>
        <h2 id="up-next-title">Every unit is stamped.</h2>
        <p>More units are on the way. Keep your words fresh in Review, and talk with Kai.</p>
      </section>
    );
  }
  const node = course.path.find((n) => n.id === rec.id);
  if (rec.type === "unit" && rec.locked) {
    // The free basics are done: the next step is Plus. Said plainly, once, here.
    return (
      <section className="up-next" aria-labelledby="up-next-title">
        <span className="label">Free basics complete</span>
        <h2 id="up-next-title">
          <span lang={lang}>{rec.title}</span>
          {node?.type === "unit" && <span className="up-next-en">{node.title_en}</span>}
        </h2>
        <p>Your next unit is part of Plus. Everything so far stays free, and Review keeps your words fresh.</p>
        <a className="button primary up-next-go" href={coursePath(lang, "/plus")}>
          See Plus
        </a>
      </section>
    );
  }
  let title = rec.title;
  let sub: string | null = null;
  let detail: string;
  let lessonOf = "";
  if (rec.type === "unit" && node?.type === "unit") {
    const index = node.lessons.findIndex((l) => l.id === rec.lesson);
    sub = node.title_en;
    detail = `You'll be able to: ${node.can_do.charAt(0).toLowerCase()}${node.can_do.slice(1)}`;
    lessonOf = `Lesson ${index + 1} of ${node.lessons.length} · ${rec.lesson_title}`;
  } else if (node?.type === "kana") {
    const sets = course.path.filter((n): n is KanaNode => n.type === "kana" && n.script === node.script);
    sub = node.script === "hiragana" ? "Hiragana" : "Katakana";
    detail = `${node.count} new characters, with words you can already read.`;
    lessonOf = `Set ${sets.findIndex((n) => n.id === node.id) + 1} of ${sets.length}`;
  } else {
    detail = "";
  }
  return (
    <section className="up-next" aria-labelledby="up-next-title">
      <span className="label">Up next · about 5 min</span>
      <h2 id="up-next-title">
        <span lang={lang}>{title}</span>
        {sub && <span className="up-next-en">{sub}</span>}
      </h2>
      {detail && <p>{detail}</p>}
      <span className="up-next-lesson">{lessonOf}</span>
      <a className="button primary up-next-go" href={lessonHref(lang, rec)}>
        {started ? "Continue" : "Start"}
      </a>
    </section>
  );
}

// -- the page ----------------------------------------------------------------------

export default function LearnPage() {
  const lang = useCourse();
  const [course, setCourse] = useState<Course | null>(null);
  const [due, setDue] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [round, setRound] = useState(0); // reloads the course after a choice

  useEffect(() => {
    let live = true; // a slower, older answer must not replace a newer one
    setCourse(null);
    setError(null);
    const tz = -new Date().getTimezoneOffset();
    api(`/api/learn/course?lang=${lang}&tz=${tz}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((c: Course) => {
        if (!live) return;
        rememberVariant(lang, c.variant);
        setCourse(c);
      })
      .catch(() => live && setError(`Can't reach the ${APP_NAME} server - check your connection.`));
    return () => {
      live = false;
    };
  }, [lang, round]);

  useEffect(() => {
    let live = true;
    setDue(null);
    api(`/api/review/due?lang=${lang}&limit=100`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((d) => live && setDue(d.cards.length))
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, [lang]);

  const choosing = course !== null && course.variants.length > 0 && !course.variant_chosen;
  const started = course?.path.some((n) => n.done > 0) ?? false;
  const region = course?.variants.find((v) => v.code === course.variant)?.region;

  return (
    <div className="learn-shell">
      <header className="topbar">
        <h1>
          {APP_NAME} <span>· learn</span>
        </h1>
        <NavLinks />
      </header>

      <main className="learn-main">
        {error && <div className="error">{error}</div>}
        {!course && !error && <p className="dim">Loading your course…</p>}

        {course && choosing && (
          <VariantGate lang={lang} variants={course.variants} onChosen={() => setRound((n) => n + 1)} />
        )}

        {course && !choosing && (
          <>
            <div className="home-top">
              <span className="home-course">
                <b lang={lang}>{COURSES[lang].native}</b>
                {region && <span> · {region}</span>}
              </span>
              <Week today={course.today} practised={course.practised} />
            </div>

            <UpNext course={course} lang={lang} />

            <nav className="side-trips" aria-label="More practice">
              {due !== null && due > 0 && (
                <a href={coursePath(lang, "/review")}>
                  <b>Review</b>
                  <span>
                    {due} word{due === 1 ? "" : "s"} due
                  </span>
                </a>
              )}
              <a href={coursePath(lang, "/read")}>
                <b>Read</b>
                <span>a short story</span>
              </a>
              <a href={coursePath(lang, "/talk")}>
                <b>Talk</b>
                <span>with Kai, out loud</span>
              </a>
            </nav>

            {!started && (
              <p className="dim small home-hint">
                Not a beginner? Every unit is open: jump in anywhere, or{" "}
                <a href={coursePath(lang, "/onboarding")}>take the placement</a> to find your level.
              </p>
            )}

            {legs(course.path).map((leg) => (
              <section key={leg.level || "kana"} className="leg" aria-labelledby={`leg-${leg.level || "kana"}`}>
                <h2 className="label leg-head" id={`leg-${leg.level || "kana"}`}>
                  Your trip{leg.level && ` · ${leg.level}`}
                  {LEVEL_NAMES[leg.level] && <span> · {LEVEL_NAMES[leg.level]}</span>}
                </h2>
                <ol className="trip">
                  {leg.groups.map((g) =>
                    g.kind === "kana" ? (
                      <KanaPostcard key={g.nodes[0].id} nodes={g.nodes} nextId={course.recommended?.id} />
                    ) : (
                      <Postcard key={g.node.id} node={g.node} lang={lang} next={g.node.id === course.recommended?.id} />
                    ),
                  )}
                </ol>
              </section>
            ))}
          </>
        )}
      </main>
    </div>
  );
}
