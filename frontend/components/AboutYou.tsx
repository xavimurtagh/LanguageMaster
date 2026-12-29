"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { CourseCode } from "@/lib/course";

/** Why they are learning and what they like, for Kai's first conversation. */
export default function AboutYou({ lang }: { lang: CourseCode }) {
  const [goals, setGoals] = useState<Record<string, string>>({});
  const [goal, setGoal] = useState<string | null>(null);
  const [interests, setInterests] = useState("");
  const [state, setState] = useState<"open" | "saving" | "saved" | "failed">("open");

  useEffect(() => {
    api(`/api/onboarding?lang=${lang}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((d) => setGoals(d.goals))
      .catch(() => undefined); // optional: the interests box still works
  }, [lang]);

  async function save() {
    setState("saving");
    const resp = await api("/api/onboarding", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lang, goal, interests }),
    }).catch(() => null);
    setState(resp?.ok ? "saved" : "failed");
  }

  return (
    <section className="place-kai">
      <h3>So Kai can talk about what you like</h3>
      <div className="choice-grid" role="group" aria-label="Why are you learning?">
        {Object.entries(goals).map(([key, label]) => (
          <button key={key} className={`choice${goal === key ? " selected" : ""}`} aria-pressed={goal === key} onClick={() => { setGoal(key); setState("open"); }}>
            {label}
          </button>
        ))}
      </div>
      <label>
        What do you love talking about?
        <input
          type="text" value={interests} maxLength={200} placeholder="e.g. cooking, football, anime, travel stories"
          onChange={(e) => { setInterests(e.target.value); setState("open"); }}
        />
      </label>
      <button onClick={save} disabled={state === "saving" || (!goal && !interests.trim())}>
        {state === "saving" ? "Saving…" : state === "saved" ? "Saved" : "Save"}
      </button>
      {state === "failed" && (
        <p className="error" role="alert">
          Couldn&apos;t save. Check your connection, then try again.
        </p>
      )}
    </section>
  );
}
