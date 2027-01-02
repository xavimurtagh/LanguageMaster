"use client";

import { useEffect, useState } from "react";
import GoalSection from "@/components/Goals";
import CardsPanel, { useCardsToday, warmUp } from "@/components/CardsToday";
import Icon from "@/components/Icon";
import NavLinks from "@/components/NavLinks";
import { NoConnection } from "@/components/Offline";
import { RomajiGate } from "@/components/RomajiChoice";
import RailLine from "@/components/RailLine";
import Street from "@/components/Street";
import { spotOf } from "@/components/UnitDetail";
import UpNext, { legs } from "@/components/UpNext";
import { VariantGate } from "@/components/VariantChoice";
import { api, ONLY_A_MOMENT, unreachable, within } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { COURSES, coursePath } from "@/lib/course";
import { useRomaji } from "@/lib/romaji";
import { useCourse } from "@/lib/useCourse";
import { useKai } from "@/lib/useKai";
import { pickedVoice, rememberVariant, thenHref, timeZone } from "@/lib/learn";
import { anySaved, freshen, keepCards, recallCourse, rememberCourse, sendDone, withUnsent } from "@/lib/offline";
import type { Course } from "@/lib/types";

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

// -- the page ----------------------------------------------------------------------

export default function LearnPage() {
  const lang = useCourse();
  const [course, setCourse] = useState<Course | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [round, setRound] = useState(0); // reloads the course after a choice
  const cards = useCardsToday(lang, round);

  const [away, setAway] = useState(false); // no connection: the map as it last was
  const [skipped, setSkipped] = useState<{ title: string; ids: string[]; lesson?: string } | null>(null); // just now

  /** Pass over a lesson, or all that is left of some units or kana sets; `on` false brings it back. */
  async function skip(ids: string[], on: boolean, lesson?: string, title?: string) {
    setError(null);
    try {
      for (const id of ids) {
        const node = course?.path.find((n) => n.id === id);
        if (on && node && node.done === node.total) continue; // a finished kana set beside the one they skip
        const resp = await api("/api/learn/skip", {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ lang, id, lesson, on }),
        });
        if (!resp.ok) throw new Error();
      }
      const resp = await api(`/api/learn/course?lang=${lang}&tz=${timeZone()}`);
      if (!resp.ok) throw new Error();
      setCourse(await resp.json());
      setSkipped(on && title ? { title, ids, lesson } : null);
    } catch {
      setError("That wasn't saved. Check your connection and try again.");
    }
  }

  function skipNext() {
    const next = course?.recommended;
    if (next) skip([next.id], true, next.type === "unit" ? next.lesson : undefined, next.type === "unit" ? next.lesson_title : next.title);
  }

  useEffect(() => {
    let live = true; // a slower, older answer must not replace a newer one
    setCourse(null);
    setSkipped(null);
    setError(null);
    const show = (c: Course) => {
      rememberVariant(lang, c.variant);
      setCourse(c);
    };
    async function load() {
      await within(sendDone(), ONLY_A_MOMENT).catch(() => undefined); // first, so that the map has it
      const asked = api(`/api/learn/course?lang=${lang}&tz=${timeZone()}`);
      try {
        const resp = await (anySaved() ? within(asked, ONLY_A_MOMENT) : asked);
        if (unreachable(resp)) throw new Error();
        if (!resp.ok) return live && setError(`Can't reach the ${APP_NAME} server - check your connection.`);
        const c: Course = await resp.json();
        void rememberCourse(c);
        const now = await withUnsent(c);
        if (!live) return;
        setAway(false);
        show(now);
        void freshen(c, pickedVoice(lang)).then(() => keepCards(lang, pickedVoice(lang))).catch(() => undefined);
      } catch {
        const c = await recallCourse(lang);
        if (!live) return;
        setAway(true);
        if (c) show(c);
        else setError(`Can't reach the ${APP_NAME} server - check your connection.`);
      }
    }
    void load();
    return () => {
      live = false;
    };
  }, [lang, round]);

  useEffect(() => {
    if (!away) return;
    const again = () => setRound((n) => n + 1);
    window.addEventListener("online", again);
    return () => window.removeEventListener("online", again);
  }, [away]);

  const [romaji, setRomaji] = useRomaji();
  const kai = useKai();
  const choosing = course !== null && course.variants.length > 0 && !course.variant_chosen;
  const started = course?.path.some((n) => n.done > 0 || n.known) ?? false;
  const askRomaji = lang === "ja" && course !== null && !started && romaji === null;
  const way = course ? legs(course.path) : [];
  const offline = { plus: course?.plan === "plus", away };
  const units = course?.path.filter((n) => n.type === "unit").length ?? 0;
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

        {away && course && <NoConnection lang={lang} />}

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

            {/* With enough of them due the cards are the warm-up; else they follow the lesson. */}
            {cards && warmUp(cards) && <CardsPanel cards={cards} lang={lang} />}
            <UpNext course={course} lang={lang} onSkip={away ? undefined : skipNext} offline={offline} />
            <p className="skipped-now" role="status">
              {skipped && (
                <>
                  Skipped: {skipped.title}.{" "}
                  <button className="linklike" onClick={() => skip(skipped.ids, false, skipped.lesson)}>
                    Bring it back
                  </button>
                </>
              )}
            </p>
            {cards && !warmUp(cards) && <CardsPanel cards={cards} lang={lang} />}

            <nav className="side-trips" aria-label="More practice">
              {!started && (
                <a href={coursePath(lang, "/onboarding")}>
                  <b>Not a beginner?</b>
                  <span>find where to start</span>
                </a>
              )}
              {course.listen !== null && (
                <a href={coursePath(lang, "/listen")}>
                  <b>Listen</b>
                  <span>{course.listen} min of what you know</span>
                </a>
              )}
              {course.grammar > 0 && (
                <a href={coursePath(lang, "/grammar")}>
                  <b>Grammar</b>
                  <span>look up what you&apos;ve met</span>
                </a>
              )}
              {course.phrasebook && (
                <a href={coursePath(lang, "/phrasebook")}>
                  <b>Phrasebook</b>
                  <span>for the café, the taxi, the doctor</span>
                </a>
              )}
              {course.then && (
                <a href={thenHref(lang, course.then.unit)}>
                  <b>Then and now</b>
                  <span>{course.then.done ? "your first unit, once more" : "hear how far you've come"}</span>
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

            {(!away || course.goal) && <GoalSection key={lang} course={course} lang={lang} />}

            {way.map((leg, i) => {
              const spots = leg.groups.map((g) => spotOf(g));
              const open = spots.filter((x) => x.at).length;
              const known = spots.filter((x) => x.known).length;
              const numbers = leg.groups.flatMap((g) => (g.kind === "unit" ? [g.node.order] : []));
              const Way = lang === "es" ? Street : RailLine;
              return (
                <section key={leg.level || "kana"} className="leg" aria-labelledby={`leg-${leg.level || "kana"}`}>
                  <div className="leg-head">
                    <h2 id={`leg-${leg.level || "kana"}`}>
                      {numbers.length > 0 && `Units ${numbers[0]} to ${numbers[numbers.length - 1]}`}
                    </h2>
                    <span>
                      {open} of {spots.length} finished
                      {known > 0 && `, ${known} known`}
                    </span>
                    <p>
                      {lang === "es" ? `Calle ${leg.level}` : `${leg.level} Line`}
                      {LEVEL_NAMES[leg.level] && ` · ${LEVEL_NAMES[leg.level]}`}
                    </p>
                  </div>
                  {i === 0 && (
                    <details className="way-help" open={!course.path.some((n) => n.stamped_at)}>
                      <summary>{lang === "es" ? "How this street works" : "How this line works"}</summary>
                      {lang === "es" ? (
                        <p>
                          <b>Each house is a unit.</b> The aim is to go through all {units} of them in order, from unit 1: each one
                          builds on those before it. Tap a house to see its lessons, and finish them to open its shutters. If you
                          already know what&apos;s in one, you can skip it.
                        </p>
                      ) : (
                        <p>
                          <b>Each station is a unit</b>, after two that teach the letters. The aim is to go through all of them in
                          order, from the top to unit {units}: each one builds on those before it. Tap a station to see its lessons,
                          and finish them to get its stamp. If you already know what&apos;s in one, you can skip it.
                        </p>
                      )}
                    </details>
                  )}
                  <Way groups={leg.groups} nextId={course.recommended?.id} onSkip={skip} offline={offline} />
                </section>
              );
            })}
          </>
        )}
      </main>
    </div>
  );
}
