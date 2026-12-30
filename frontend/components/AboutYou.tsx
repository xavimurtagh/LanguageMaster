"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import type { CourseCode } from "@/lib/course";

/** What they like to talk about, for Kai's first conversation. */
export default function AboutYou({ lang }: { lang: CourseCode }) {
  const [interests, setInterests] = useState("");
  const [state, setState] = useState<"open" | "saving" | "saved" | "failed">("open");

  async function save() {
    setState("saving");
    const resp = await api("/api/onboarding", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lang, interests }),
    }).catch(() => null);
    setState(resp?.ok ? "saved" : "failed");
  }

  return (
    <section className="place-kai">
      <h3>So Kai can talk about what you like</h3>
      <label>
        What do you love talking about?
        <input
          type="text" value={interests} maxLength={200} placeholder="e.g. cooking, football, anime, travel stories"
          onChange={(e) => { setInterests(e.target.value); setState("open"); }}
        />
      </label>
      <button onClick={save} disabled={state === "saving" || !interests.trim()}>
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
