"use client";

import { useEffect, useState } from "react";
import { AnkiAtRest, count } from "@/components/Anki";
import { api } from "@/lib/api";
import { type CourseCode, coursePath } from "@/lib/course";
import { timeZone } from "@/lib/learn";
import type { Pace, Standing } from "@/lib/types";

// What a day of review comes to after a few months (docs/COURSE_PLAN.md).
const PACES: { id: Pace; name: string; time: string }[] = [
  { id: "calm", name: "Calm", time: "about 5 minutes a day" },
  { id: "steady", name: "Steady", time: "about 10 minutes a day" },
  { id: "fast", name: "Fast", time: "about 15 minutes a day" },
];

const send = (path: string, method: string, body: object) =>
  api(path, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then((r) =>
    r.ok ? r.json() : Promise.reject(),
  );

/** Nothing left to review: where they stand, a few more if they like, and how many come a day. */
export default function ReviewRest({ lang, done, away, onMore }: {
  lang: CourseCode;
  done: number;
  /** No connection: only the cards on this device are done. */
  away: boolean;
  onMore: (phrases?: boolean) => Promise<unknown>;
}) {
  const [at, setAt] = useState<Standing | null>(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let live = true;
    api(`/api/review/standing?lang=${lang}&tz=${timeZone()}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((s) => live && setAt(s))
      .catch(() => undefined); // the page is complete without it
    return () => {
      live = false;
    };
  }, [lang]);

  async function change(what: () => Promise<unknown>) {
    setBusy(true);
    setFailed(false);
    try {
      await what();
    } catch {
      setFailed(true);
    }
    setBusy(false);
  }
  const waiting = at ? at.phrases + at.waiting : 0;
  const started = at !== null && (waiting > 0 || at.understand > 0);
  const extra = at ? Math.min(at.more, at.phrases || at.waiting) : 0; // phrases with a picture first

  if (away)
    return (
      <section className="calm-end">
        <span className="label">{done > 0 ? `${done} reviewed` : "Nothing due"}</span>
        <h2>Done for now</h2>
        <p>That&apos;s all that is due on this device. New cards come when you&apos;re back online.</p>
        <a className="button primary big-btn" href={coursePath(lang)}>
          Back to your lessons
        </a>
      </section>
    );
  return (
    <section className="calm-end">
      <span className="label">{done > 0 ? `${done} reviewed` : "Nothing due"}</span>
      <h2>All caught up</h2>
      {at !== null && at.understand > 0 && (
        <dl className="standing">
          <div>
            <dd>{at.understand.toLocaleString("en")}</dd>
            <dt>you understand by ear</dt>
          </div>
          <div>
            <dd>{at.say.toLocaleString("en")}</dd>
            <dt>you can say yourself</dt>
          </div>
        </dl>
      )}
      <p>
        Words and sentences come back here just before you&apos;d forget them, each time with a little less help.{" "}
        {waiting > 0 ? "New ones come every day from the units you know." : "New ones arrive with each lesson."}
      </p>
      <a className="button primary big-btn" href={coursePath(lang)}>
        Go to your next lesson
      </a>
      {extra > 0 && (
        <button
          className="big-btn"
          disabled={busy}
          onClick={() =>
            change(async () => {
              if (at?.phrases) return onMore(true);
              await send("/api/review/more", "POST", { lang });
              await onMore();
            })
          }
        >
          {extra} more new {extra === 1 ? "one" : "ones"} now
        </button>
      )}
      {failed && (
        <p className="error-text" role="alert">
          That didn&apos;t work. Check your connection and try again.
        </p>
      )}
      {started && (
        <fieldset className="pace" disabled={busy}>
          <legend>New cards a day</legend>
          <p>Phrases with a picture first, then sentences from your units. The words of a new lesson come on top.</p>
          <div>
            {PACES.map((p) => (
              <label key={p.id} className={at.pace === p.id ? "on" : undefined}>
                <input
                  type="radio"
                  name="pace"
                  checked={at.pace === p.id}
                  onChange={() =>
                    change(async () => {
                      await send("/api/review/pace", "PUT", { lang, pace: p.id });
                      setAt({ ...at, pace: p.id });
                    })
                  }
                />
                <span>
                  <b>
                    {p.name}: {at.paces[p.id]}
                  </b>
                  <small>{p.time}</small>
                </span>
              </label>
            ))}
          </div>
        </fieldset>
      )}
      <AnkiAtRest lang={lang} onMore={() => onMore()} />
    </section>
  );
}

/** Between two sets: more to do, or the new ones for the second time. A stop, never a push. */
export function ReviewPause({ lang, done, left, again, onGo }: { lang: CourseCode; done: number; left: number; again: boolean; onGo: () => void }) {
  return (
    <section className="calm-end">
      <span className="label">{done > 0 ? `${done} reviewed` : "Nothing due"}</span>
      <h2>{again ? "Once more, with less help" : "Good place for a break"}</h2>
      <p>
        {again
          ? `${count(left, "new one comes", "new ones come")} round again while ${left === 1 ? "it's" : "they're"} fresh. This is what makes ${left === 1 ? "it" : "them"} stay.`
          : `${left === 1 ? "One more card is" : `${left} more cards are`} ready. They'll wait if you'd rather stop here.`}
      </p>
      <button className="primary big-btn" onClick={onGo}>
        {again ? `Go again, ${count(left, "card")}` : "Keep going"}
      </button>
      <a className="button big-btn" href={coursePath(lang)}>
        {again ? "Later" : "Back to your lessons"}
      </a>
    </section>
  );
}
