"use client";

import { useCallback, useEffect, useState } from "react";
import NavLinks, { MeLinks } from "@/components/NavLinks";
import { RomajiSetting } from "@/components/RomajiChoice";
import { Keepsake } from "@/components/Keepsake";
import { GoalSetting } from "@/components/Goals";
import { VariantSetting } from "@/components/VariantChoice";
import VoiceSetting from "@/components/VoiceSetting";
import { useKai } from "@/lib/useKai";
import { api, getMe } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { COURSE_CODES, COURSES, type CourseCode, coursePath } from "@/lib/course";
import { rememberVariant } from "@/lib/learn";
import { useCourse } from "@/lib/useCourse";
import type { ActivityDay, Course, ProgressData, Scenario } from "@/lib/types";

const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
// Sequential single hue (green, from the theme tokens): near-zero recedes
// toward the paper, more activity steps darker.
const STEPS = [
  { min: 1, color: "var(--heat-1)" },
  { min: 5, color: "var(--heat-2)" },
  { min: 15, color: "var(--heat-3)" },
  { min: 30, color: "var(--heat-4)" },
];
const ERROR_NAMES: Record<string, string> = {
  conjugation: "Verb conjugation",
  gender: "Gender & agreement",
  particle: "Particles",
  "word-order": "Word order",
  vocabulary: "Word choice",
  politeness: "Politeness level",
};
const LEVEL_SOURCES: Record<string, string> = {
  placement: "placement test",
  manual: "you chose it",
  suggestion: "you accepted Kai's suggestion",
};

// A recall rate over a handful of reviews is noise, not progress.
const MIN_REVIEWS_FOR_RATE = 5;

function plural(n: number, word: string, many = `${word}s`) {
  return `${n} ${n === 1 ? word : many}`;
}

const COLUMNS = { lessons: "Lessons", reviews: "Reviews", listens: "Talks heard", turns: "Things said", texts: "Texts" };

function total(d: ActivityDay) {
  return d.lessons + d.reviews + d.listens + d.turns + d.texts;
}

function cellColor(n: number): string | undefined {
  let color: string | undefined;
  for (const s of STEPS) if (n >= s.min) color = s.color;
  return color;
}

function fmtDay(iso: string) {
  return new Date(`${iso}T12:00:00`).toLocaleDateString(undefined, {
    weekday: "short",
    day: "numeric",
    month: "short",
  });
}

function fmtWhen(iso: string) {
  return new Date(iso).toLocaleString(undefined, {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function dayDetail(d: ActivityDay) {
  const parts = [];
  if (d.turns) parts.push(plural(d.turns, "conversation turn"));
  if (d.reviews) parts.push(plural(d.reviews, "review"));
  if (d.texts) parts.push(`${plural(d.texts, "text")} read`);
  return parts.length ? parts.join(", ") : "no practice";
}

/** The stamps so far: what the learner has finished, before any number. */
function Passport({ course, lang }: { course: Course; lang: CourseCode }) {
  const units = course.path.filter((n) => n.type === "unit");
  const stamped = units.filter((n) => n.stamped_at);
  return (
    <section className="passport" aria-labelledby="passport-title">
      <h2 id="passport-title">{COURSES[lang].kept}</h2>
      {stamped.length === 0 ? (
        <p>
          Finish a unit and {lang === "es" ? "its number" : "its stamp"} goes here. <a href={coursePath(lang)}>Go to your next lesson</a>
        </p>
      ) : (
        <>
          <p>
            {stamped.length} of {units.length} units finished
          </p>
          <ul className="passport-stamps">
            {stamped.map((n) => (
              <li key={n.id}>
                <Keepsake lang={lang} place={{ unit: n.order }} at={n.stamped_at as string} />
                <span lang={lang}>{n.title}</span>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

export default function ProgressPage() {
  const lang = useCourse();
  const [data, setData] = useState<ProgressData | null>(null);
  const [course, setCourse] = useState<Course | null>(null);
  const [scenarios, setScenarios] = useState<Record<string, Scenario>>({});
  const [hover, setHover] = useState<ActivityDay | null>(null);
  const [error, setError] = useState<string | null>(null);
  const kai = useKai();
  const [erased, setErased] = useState(0); // remounts settings after "delete everything"

  const load = useCallback((code: string) => {
    const tz = -new Date().getTimezoneOffset();
    api(`/api/progress?lang=${code}&tz=${tz}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then(setData)
      .catch(() => setError(`Can't reach the ${APP_NAME} server - check your connection.`));
    api(`/api/learn/course?lang=${code}&tz=${tz}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then(setCourse)
      .catch(() => setCourse(null)); // the stamps are left out; the rest still shows
    api(`/api/scenarios?lang=${code}`)
      .then((r) => r.json())
      .then((d) =>
        setScenarios(Object.fromEntries((d.scenarios as Scenario[]).map((s) => [s.id, s]))),
      )
      .catch(() => {});
  }, []);

  useEffect(() => {
    load(lang);
  }, [load, lang]);

  async function deleteEverything() {
    const ok = window.confirm(
      `Delete all your ${APP_NAME} data — conversations, review deck, texts, and ` +
        "progress — in every language? This can't be undone.",
    );
    if (!ok) return;
    await api(`/api/account`, { method: "DELETE" });
    localStorage.removeItem("lm_level");
    for (const code of COURSE_CODES) rememberVariant(code, null);
    await getMe(true); // the account is gone: start a fresh guest session
    load(lang);
    setErased((n) => n + 1);
  }

  // Calendar grid: weeks as rows, Mon..Sun columns; pad the first week.
  const weeks: (ActivityDay | null)[][] = [];
  if (data) {
    const first = new Date(`${data.activity[0].date}T12:00:00`);
    const lead = (first.getDay() + 6) % 7; // Monday = 0
    const cells: (ActivityDay | null)[] = [...Array(lead).fill(null), ...data.activity];
    while (cells.length % 7) cells.push(null);
    for (let i = 0; i < cells.length; i += 7) weeks.push(cells.slice(i, i + 7));
  }
  const maxFocus = Math.max(1, ...(data?.focus.map((f) => f.count) ?? [1]));
  const t = data?.totals;
  const reviews = data?.retention.reviews ?? 0;
  // Only what they have done: five columns are too many for a phone.
  const columns = (Object.keys(COLUMNS) as (keyof typeof COLUMNS)[]).filter((c) => data?.activity.some((d) => d[c] > 0));
  const rate = reviews >= MIN_REVIEWS_FOR_RATE ? data?.retention.rate : null;

  return (
    <>
      <header className="topbar">
        <h1>
          {APP_NAME} <span>· me</span>
        </h1>
        <NavLinks />
      </header>
      <MeLinks />

      <main className="progress-page">
        {error && <p className="error-text">{error}</p>}
        {data && t && (
          <>
            {course && <Passport course={course} lang={lang} />}

            <section className="kpi-row" aria-label="Summary">
              <div className="stat">
                <div className="stat-label">Days practised</div>
                <div className="stat-value">{data.days_active_7}</div>
                <div className="stat-sub">this week · {data.days_active_30} in the last 30</div>
              </div>
              <div className="stat">
                <div className="stat-label">Words and sentences</div>
                <div className="stat-value">{t.cards}</div>
                <div className="stat-sub">
                  {t.cards_established} well learned
                  {t.cards_due > 0 && (
                    <>
                      {" "}
                      · <a href={coursePath(lang, "/review")}>{t.cards_due} to review</a>
                    </>
                  )}
                </div>
              </div>
              <div className="stat">
                <div className="stat-label">Remembered</div>
                <div className="stat-value">{rate == null ? "–" : `${Math.round(rate * 100)}%`}</div>
                <div className="stat-sub">
                  {rate != null
                    ? `${data.retention.recalled} of ${reviews} reviews`
                    : `shown after ${MIN_REVIEWS_FOR_RATE} reviews (${reviews} so far)`}
                </div>
              </div>
              <div className="stat">
                <div className="stat-label">Listened</div>
                <div className="stat-value">{Math.round(t.listened / 60)}</div>
                <div className="stat-sub">
                  {Math.round(t.listened / 60) === 1 ? "minute" : "minutes"} without text · <a href={coursePath(lang, "/listen")}>Listen</a>
                </div>
              </div>
              {!kai.later && (
                <div className="stat">
                  <div className="stat-label">Things said</div>
                  <div className="stat-value">{t.turns}</div>
                  <div className="stat-sub">
                    in {plural(t.sessions, "conversation")} · {plural(t.texts, "text")} read
                  </div>
                </div>
              )}
            </section>

            <section className="side-box">
              <h2>Last 5 weeks</h2>
              <p className="muted">
                No streaks: practise when life allows.
              </p>
              <div className="calendar" role="grid" aria-label="Practice calendar">
                <div className="cal-row cal-head" role="row">
                  {WEEKDAYS.map((d) => (
                    <span key={d} role="columnheader">
                      {d}
                    </span>
                  ))}
                </div>
                {weeks.map((week, wi) => (
                  <div key={wi} className="cal-row" role="row">
                    {week.map((d, di) =>
                      d ? (
                        <button
                          key={di}
                          role="gridcell"
                          className={d.date === data.today ? "cal-cell today" : "cal-cell"}
                          style={{ background: cellColor(total(d)) }}
                          aria-label={`${fmtDay(d.date)}: ${dayDetail(d)}`}
                          onMouseEnter={() => setHover(d)}
                          onMouseLeave={() => setHover(null)}
                          onFocus={() => setHover(d)}
                          onBlur={() => setHover(null)}
                          onClick={() => setHover(d)}
                        />
                      ) : (
                        <span key={di} className="cal-pad" />
                      ),
                    )}
                  </div>
                ))}
              </div>
              <div className="cal-foot">
                <div className="cal-tip" aria-live="polite">
                  {hover ? (
                    <>
                      <b>{fmtDay(hover.date)}</b> — {dayDetail(hover)}
                    </>
                  ) : (
                    <span className="muted">Tap a day to see what you did.</span>
                  )}
                </div>
                <div className="cal-legend" aria-hidden="true">
                  Less
                  <span className="cal-cell legend" />
                  {STEPS.map((s) => (
                    <span key={s.min} className="cal-cell legend" style={{ background: s.color }} />
                  ))}
                  More
                </div>
              </div>
              <details className="table-view">
                <summary>View as table</summary>
                <table>
                  <thead>
                    <tr>
                      <th>Day</th>
                      {columns.map((c) => (
                        <th key={c}>{COLUMNS[c]}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {data.activity
                      .filter((d) => total(d) > 0)
                      .reverse()
                      .map((d) => (
                        <tr key={d.date}>
                          <td>{fmtDay(d.date)}</td>
                          {columns.map((c) => (
                            <td key={c}>{d[c]}</td>
                          ))}
                        </tr>
                      ))}
                  </tbody>
                </table>
              </details>
            </section>

            <div className="progress-cols">
              <section className="side-box">
                <h2>What to work on</h2>
                {data.focus.length === 0 ? (
                  <p className="muted">
                    {kai.later ? "Patterns in what you say show up here once you can talk with Kai." : <><a href={coursePath(lang, "/talk")}>Talk</a> a few times and patterns in your mistakes show up here.</>}
                  </p>
                ) : (
                  <>
                    <p className="muted">
                      Kai already gives you extra natural practice on your top spots.
                    </p>
                    <ul className="meters">
                      {data.focus.map((f) => (
                        <li key={f.error_type}>
                          <div className="meter-head">
                            <span>{ERROR_NAMES[f.error_type] ?? f.error_type}</span>
                            <span className="meter-count">{f.count}×</span>
                          </div>
                          <div className="meter-track" aria-hidden="true">
                            <div
                              className="meter-fill"
                              style={{ width: `${(f.count / maxFocus) * 100}%` }}
                            />
                          </div>
                          {f.examples.map((e, i) => (
                            <div key={i} className="meter-example">
                              <span className="corr-original">{e.original}</span> →{" "}
                              <span className="corr-fixed">{e.corrected}</span>
                            </div>
                          ))}
                        </li>
                      ))}
                    </ul>
                  </>
                )}
              </section>

              <section className="side-box">
                <h2>Sounds to work on</h2>
                {!data.pronunciation || data.pronunciation.attempts === 0 ? (
                  <p className="muted">
                    Practise saying a few sentences on the <a href={coursePath(lang, "/speak")}>Speak</a> page and
                    the sounds worth working on will show up here.
                  </p>
                ) : (
                  <>
                    <p className="muted">
                      {data.pronunciation.clear_words} of {data.pronunciation.total_words} words
                      came through clearly in your last{" "}
                      {plural(data.pronunciation.attempts, "attempt", "attempts")}.
                    </p>
                    <ul className="meters">
                      {data.pronunciation.issues.map((p) => (
                        <li key={p.id}>
                          <div className="meter-head">
                            <a href={coursePath(lang, "/speak")}>{p.title}</a>
                            <span className="meter-count">{p.count}×</span>
                          </div>
                          <div className="meter-track" aria-hidden="true">
                            <div
                              className="meter-fill"
                              style={{
                                width: `${(p.count / Math.max(1, data.pronunciation!.attempts)) * 100}%`,
                              }}
                            />
                          </div>
                        </li>
                      ))}
                    </ul>
                  </>
                )}
              </section>

              <section className="side-box">
                <h2>Your level</h2>
                {data.level_history.length === 0 ? (
                  <p className="muted">
                    Take the <a href={coursePath(lang, "/onboarding")}>placement test</a> to find it.
                  </p>
                ) : (
                  <ol className="timeline">
                    {data.level_history.map((h, i) => (
                      <li key={i}>
                        <b>{h.level}</b>{" "}
                        <span className="muted">
                          {fmtWhen(h.changed_at)} · {LEVEL_SOURCES[h.source] ?? h.source}
                        </span>
                      </li>
                    ))}
                  </ol>
                )}
                {data.missions.length > 0 && (
                  <>
                    <h2 style={{ marginTop: "1rem" }}>Missions completed</h2>
                    <div className="chips">
                      {[...new Set(data.missions.map((m) => m.scenario))].map((id) => (
                        <span key={id} className="chip static">
                          {scenarios[id]?.title ?? id}
                        </span>
                      ))}
                    </div>
                  </>
                )}
              </section>
            </div>

            <GoalSetting key={`goal-${lang}-${erased}`} lang={lang} />
            <VariantSetting key={erased} lang={lang} />
            <VoiceSetting key={`voice-${lang}`} lang={lang} />
            <section className="side-box">
              <h2>Your Anki decks</h2>
              <p>Cards you made or found in Anki can be reviewed here too.</p>
              <a href={coursePath(lang, "/anki")}>Bring or remove a deck</a>
            </section>
            {lang === "ja" && <RomajiSetting />}

            {data.journal.length > 0 && (
              <section className="side-box">
                <h2>Journal</h2>
                <ul className="journal">
                  {data.journal.map((j) => (
                    <li key={j.session_id}>
                      <span className="journal-kind">
                        {j.scenario ? (scenarios[j.scenario]?.title ?? j.scenario) : "Free chat"}
                      </span>
                      <span className="muted">{fmtWhen(j.started_at)}</span>
                      <span className="muted">
                        {plural(j.turns, "turn")} · {plural(j.corrections, "correction")}
                      </span>
                    </li>
                  ))}
                </ul>
              </section>
            )}

            <section className="side-box privacy">
              <h2>Your data</h2>
              <p className="muted">
                Everything Kai remembers about you lives in this app&apos;s database. You can
                erase all of it, in every language, at any time.
              </p>
              <button className="danger" onClick={deleteEverything}>
                Delete all my data
              </button>
            </section>
          </>
        )}
      </main>
    </>
  );
}
