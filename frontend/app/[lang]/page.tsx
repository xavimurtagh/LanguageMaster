"use client";

import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import NavLinks from "@/components/NavLinks";
import { RomajiGate } from "@/components/RomajiChoice";
import RailLine, { Platform } from "@/components/RailLine";
import Street, { Door } from "@/components/Street";
import { type Group, type KanaNode, spotOf } from "@/components/UnitDetail";
import { VariantGate } from "@/components/VariantChoice";
import { api } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { COURSES, type CourseCode, coursePath } from "@/lib/course";
import { useRomaji } from "@/lib/romaji";
import { useCourse } from "@/lib/useCourse";
import { useKai } from "@/lib/useKai";
import { lessonHref, rememberVariant } from "@/lib/learn";
import type { Course, CourseNode } from "@/lib/types";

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

// -- the way through the course ----------------------------------------------------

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
  const done = lang === "es" ? "Every door is open." : "Every station is stamped.";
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
    // The free basics are done: the next step is Plus. Said plainly, once, here.
    return {
      ...base, kicker: "Free basics complete", en: node?.type === "unit" ? node.title_en : null, lesson: "",
      text: "Your next unit is part of Plus. Everything so far stays free, and Review keeps your words fresh.",
      go: { href: coursePath(lang, "/plus"), label: "See Plus" },
    };
  }
  const go = { href: lessonHref(lang, rec), label: lang === "es" ? "Knock" : "Get on" };
  const kicker = lang === "es" ? "Next door · 5 min" : "Next train · 5 min";
  if (rec.type === "unit" && node?.type === "unit") {
    const index = node.lessons.findIndex((l) => l.id === rec.lesson);
    return {
      ...base, kicker, go, en: node.title_en, text: node.can_do,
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

function UpNext({ course, lang, groups }: { course: Course; lang: CourseCode; groups: Group[] }) {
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

  const [romaji, setRomaji] = useRomaji();
  const kai = useKai();
  const choosing = course !== null && course.variants.length > 0 && !course.variant_chosen;
  const started = course?.path.some((n) => n.done > 0) ?? false;
  const askRomaji = lang === "ja" && course !== null && !started && romaji === null;
  const way = course ? legs(course.path) : [];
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

        {course && askRomaji && <RomajiGate onChosen={setRomaji} />}

        {course && !choosing && !askRomaji && (
          <>
            <div className="home-top">
              <span className="home-course">
                <b lang={lang}>{COURSES[lang].native}</b>
                {region && <span> · {region}</span>}
              </span>
              <Week today={course.today} practised={course.practised} />
            </div>

            <UpNext course={course} lang={lang} groups={way.flatMap((l) => l.groups)} />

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
                <b>Stories</b>
                <span>look, listen, answer</span>
              </a>
              <a className={kai.later ? "later" : undefined} href={coursePath(lang, "/talk")}>
                <b>
                  Talk {kai.later && <Icon name="lock" size={15} />}
                </b>
                <span>{kai.later ? "with Kai: comes later" : "with Kai, out loud"}</span>
              </a>
            </nav>

            {!started && (
              <p className="dim small home-hint">
                Not a beginner? Start at any unit that suits you, or{" "}
                <a href={coursePath(lang, "/onboarding")}>take the placement</a> to find your level.
              </p>
            )}

            {way.map((leg) => {
              const spots = leg.groups.map((g) => spotOf(g));
              const open = spots.filter((x) => x.at).length;
              const Way = lang === "es" ? Street : RailLine;
              return (
                <section key={leg.level || "kana"} className="leg" aria-labelledby={`leg-${leg.level || "kana"}`}>
                  <div className="leg-head">
                    <h2 id={`leg-${leg.level || "kana"}`}>
                      {lang === "es" ? `Calle ${leg.level}` : `${leg.level} Line`}
                    </h2>
                    <span>
                      {open} of {spots.length} {lang === "es" ? "homes open" : "stations stamped"}
                    </span>
                    {LEVEL_NAMES[leg.level] && <p>{LEVEL_NAMES[leg.level]}</p>}
                  </div>
                  <Way groups={leg.groups} nextId={course.recommended?.id} />
                </section>
              );
            })}
          </>
        )}
      </main>
    </div>
  );
}
