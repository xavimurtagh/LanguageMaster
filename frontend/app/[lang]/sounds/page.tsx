"use client";

import { useEffect, useState } from "react";
import NavLinks from "@/components/NavLinks";
import SoundPractice from "@/components/SoundPractice";
import { api } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { coursePath } from "@/lib/course";
import { rememberVariant } from "@/lib/learn";
import type { Sounds } from "@/lib/types";
import { useCourse } from "@/lib/useCourse";

/** One sound at a time (docs/SOUNDS.md). Only the rolling rr so far, so the page opens on it. */
export default function SoundsPage() {
  const lang = useCourse();
  const [data, setData] = useState<Sounds | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let live = true;
    setData(null);
    setFailed(false);
    api(`/api/sounds?lang=${lang}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((s: Sounds) => {
        if (!live) return;
        rememberVariant(lang, s.variant);
        setData(s);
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
          {APP_NAME} <span>· sounds</span>
        </h1>
        <NavLinks />
      </header>
      <main className="page-narrow sound">
        {failed && (
          <p className="error-text" role="alert">
            Couldn&apos;t load this page. Check your connection and reload it.
          </p>
        )}
        {!data && !failed && <p className="muted">Loading…</p>}
        {data && data.sounds.length === 0 && (
          <section className="calm-end">
            <h2>Not ready yet</h2>
            <p>Practice for single sounds is still being made.</p>
            <a className="button primary big-btn" href={coursePath(lang, "/speak")}>
              Back to Speak
            </a>
          </section>
        )}
        {data && data.sounds.length > 0 && <SoundPractice key={data.sounds[0].id} card={data.sounds[0]} lang={lang} />}
      </main>
    </>
  );
}
