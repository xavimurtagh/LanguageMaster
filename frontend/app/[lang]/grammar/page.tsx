"use client";

import { useEffect, useState } from "react";
import GrammarShelf from "@/components/Grammar";
import NavLinks from "@/components/NavLinks";
import { api } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { coursePath } from "@/lib/course";
import { rememberVariant } from "@/lib/learn";
import type { Grammar } from "@/lib/types";
import { useCourse } from "@/lib/useCourse";

/** Every grammar note they have met, to look up again. */
export default function GrammarPage() {
  const lang = useCourse();
  const [data, setData] = useState<Grammar | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let live = true;
    setData(null);
    setFailed(false);
    api(`/api/grammar?lang=${lang}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((g: Grammar) => {
        if (!live) return;
        rememberVariant(lang, g.variant);
        setData(g);
      })
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
    };
  }, [lang]);

  return (
    <>
      <header className="topbar">
        <h1>
          {APP_NAME} <span>· grammar</span>
        </h1>
        <NavLinks />
      </header>
      <main className="page-narrow book gram">
        {failed && (
          <p className="error-text" role="alert">
            Couldn&apos;t load your grammar. Check your connection and reload the page.
          </p>
        )}
        {!data && !failed && <p className="muted">Loading…</p>}
        {data && data.met === 0 && (
          <section className="calm-end">
            <h2>Nothing to look up yet</h2>
            <p>Each grammar note you meet in a lesson is kept here, to find again when you need it.</p>
            <a className="button primary big-btn" href={coursePath(lang)}>
              Go to your next lesson
            </a>
          </section>
        )}
        {data && data.met > 0 && <GrammarShelf data={data} lang={lang} />}
      </main>
    </>
  );
}
