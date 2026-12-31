"use client";

import { useEffect, useState } from "react";
import Listen from "@/components/Listen";
import NavLinks from "@/components/NavLinks";
import { api } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { coursePath } from "@/lib/course";
import { rememberVariant } from "@/lib/learn";
import type { ListenRound } from "@/lib/types";
import { useCourse } from "@/lib/useCourse";

/** Listen: what they have met in lessons and stories, once more by ear alone. */
export default function ListenPage() {
  const lang = useCourse();
  const [round, setRound] = useState<ListenRound | null>(null);
  const [failed, setFailed] = useState(false);
  const [turn, setTurn] = useState(0); // the next round after this one
  useEffect(() => {
    let live = true;
    setRound(null);
    setFailed(false);
    api(`/api/listen?lang=${lang}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((r: ListenRound) => {
        if (!live) return;
        rememberVariant(lang, r.variant);
        setRound(r);
      })
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
    };
  }, [lang, turn]);

  return (
    <>
      <header className="topbar">
        <h1>
          {APP_NAME} <span>· listen</span>
        </h1>
        <NavLinks />
      </header>
      <main className="page-narrow">
        {failed && (
          <p className="error-text" role="alert">
            Couldn&apos;t load anything to listen to. Check your connection and reload the page.
          </p>
        )}
        {!round && !failed && <p className="muted">Loading…</p>}
        {round && round.talks.length === 0 && (
          <section className="calm-end">
            <h2>Nothing to hear yet</h2>
            <p>
              After a lesson or a story, its conversation waits here without the text, for the bus or the dishes. One is
              enough to start.
            </p>
            <a className="button primary big-btn" href={coursePath(lang)}>
              Go to your next lesson
            </a>
          </section>
        )}
        {round && round.talks.length > 0 && <Listen key={turn} round={round} lang={lang} onMore={() => setTurn((n) => n + 1)} />}
      </main>
    </>
  );
}
