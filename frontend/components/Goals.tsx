"use client";

import { useEffect, useRef, useState } from "react";
import Icon from "@/components/Icon";
import StoryCard, { storyHref, storyState } from "@/components/StoryCard";
import { api } from "@/lib/api";
import { COURSES, type CourseCode, coursePath } from "@/lib/course";
import { GOALS, saveGoal } from "@/lib/goals";
import type { Course, CourseNode, Goal, GoalId } from "@/lib/types";

/** On the home page: asks once why they are learning, then shows what the course has for
 * it. It never stands in the way of the next lesson, which is above it. */
export default function GoalSection({ course, lang }: { course: Course; lang: CourseCode }) {
  const [goal, setGoal] = useState<Goal | null>(course.goal);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const answer = useRef<HTMLElement>(null);
  const chosenHere = useRef(false);

  // The buttons are gone after choosing: take the reader to what replaced them.
  useEffect(() => {
    if (goal && chosenHere.current) answer.current?.focus({ preventScroll: true });
  }, [goal]);

  async function choose(id: GoalId) {
    setBusy(true);
    setError(null);
    try {
      const saved = await saveGoal(lang, id);
      chosenHere.current = true;
      setGoal(saved);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  if (!goal)
    return (
      <section className="goal" aria-labelledby="goal-title">
        <h2 id="goal-title">What are you learning {COURSES[lang].name} for?</h2>
        <div className="goal-choices">
          {GOALS.map((g) => (
            <button key={g.id} disabled={busy} onClick={() => void choose(g.id)}>
              <b>{g.label}</b>
              <small>{g.about}</small>
            </button>
          ))}
        </div>
        {error && (
          <p className="error-text" role="alert">
            {error}
          </p>
        )}
      </section>
    );

  if (goal.id === "fun")
    return chosenHere.current ? (
      <section className="goal" ref={answer} tabIndex={-1}>
        <p>Then follow {COURSES[lang].way}, and read any story you like. You can change this in Me.</p>
      </section>
    ) : null;

  const units = goal.units
    .map((id) => course.path.find((n) => n.id === id))
    .filter((n): n is Extract<CourseNode, { type: "unit" }> => n?.type === "unit");
  // The next side trip gets the picture; the others wait in a list below it.
  const next = goal.stories.find((s) => !s.done) ?? goal.stories.at(-1);
  const others = goal.stories.filter((s) => s !== next);
  return (
    <section className="goal" aria-labelledby="goal-title" ref={answer} tabIndex={-1}>
      <div className="goal-head">
        <h2 id="goal-title">{GOALS.find((g) => g.id === goal.id)?.title}</h2>
        <a href={coursePath(lang, "/progress#goal")}>Change</a>
      </div>
      <div className="goal-body">
        {next && (
          <div>
            <StoryCard story={next} lang={lang} tag="Side trip" />
            {others.length > 0 && (
              <ul className="goal-units goal-trips" aria-label="Other side trips">
                {others.map((s) => (
                  <li key={s.id}>
                    <a href={storyHref(s, lang)}>
                      <span className="goal-mark" aria-hidden="true">
                        <Icon name={s.done ? "check" : s.locked ? "lock" : "story"} size={16} />
                      </span>
                      <span>
                        <b lang={lang}>{s.title}</b>
                        <small>
                          {storyState(s)}
                          {s.locked && " · Plus"}
                        </small>
                      </span>
                    </a>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
        <div>
          <h3>Units that will help you most</h3>
          <ul className="goal-units">
            {units.map((u) => (
              <li key={u.id}>
                <a href={`#${u.id}`}>
                  <span className="goal-mark" aria-hidden="true">
                    {u.stamped_at || u.known ? <Icon name="check" size={16} /> : u.order}
                  </span>
                  <span>
                    <b lang={lang}>{u.title}</b>
                    <small>
                      {u.title_en}
                      {u.stamped_at ? " · done" : u.known ? " · known" : u.locked ? " · Plus" : ""}
                    </small>
                  </span>
                </a>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}

/** In Me: change it any time. */
export function GoalSetting({ lang }: { lang: CourseCode }) {
  const [value, setValue] = useState<GoalId | null>(null);
  const [error, setError] = useState<string | null>(null);
  const box = useRef<HTMLElement>(null);
  // "Change" on the home page points here, but this appears only once the page has loaded.
  useEffect(() => {
    if (window.location.hash === "#goal") box.current?.scrollIntoView();
  }, []);
  const latest = useRef(0); // a slow answer must not undo a newer choice
  useEffect(() => {
    let live = true;
    const asked = ++latest.current;
    api(`/api/learn/stories?lang=${lang}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((d: { goal: GoalId | null }) => live && asked === latest.current && setValue(d.goal))
      .catch(() => undefined); // choosing still works
    return () => {
      live = false;
    };
  }, [lang]);

  async function choose(id: GoalId) {
    const before = value;
    const mine = ++latest.current;
    setValue(id);
    setError(null);
    try {
      await saveGoal(lang, id);
    } catch (e) {
      if (mine !== latest.current) return;
      setValue(before);
      setError(e instanceof Error ? e.message : String(e));
    }
  }

  return (
    <section className="side-box" id="goal" ref={box}>
      <h2>What it&apos;s for</h2>
      <fieldset className="variant-choice">
        <legend>You&apos;re learning {COURSES[lang].name} for</legend>
        {GOALS.map((g) => (
          <div key={g.id} className={`variant-option${value === g.id ? " on" : ""}`}>
            <label>
              <input type="radio" name="goal" checked={value === g.id} onChange={() => void choose(g.id)} />
              <span className="variant-text">
                <b>{g.label}</b>
              </span>
            </label>
          </div>
        ))}
      </fieldset>
      {error && (
        <p className="error-text" role="alert">
          {error}
        </p>
      )}
      <p className="muted small">This picks your side trips. The units and your progress stay the same.</p>
    </section>
  );
}
