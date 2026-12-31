"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { type CourseCode, coursePath } from "@/lib/course";
import type { AnkiDeck } from "@/lib/types";

export const count = (n: number, one: string, many = `${one}s`) => `${n.toLocaleString("en")} ${n === 1 ? one : many}`;

/** Cards still waiting to come into review, and a way to have more of them today. */
export function MoreCards({ lang, waiting, onMore }: { lang: CourseCode; waiting: number; onMore: () => Promise<unknown> }) {
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  async function more() {
    setBusy(true);
    setFailed(false);
    try {
      const resp = await api("/api/anki/more", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lang }),
      });
      if (!resp.ok) throw new Error();
      await onMore();
    } catch {
      setFailed(true);
    }
    setBusy(false);
  }
  return (
    <>
      <p>
        {count(waiting, "Anki card")} {waiting === 1 ? "is" : "are"} waiting. A few come in each day, so reviews stay
        short.
      </p>
      <button className="big-btn" disabled={busy} onClick={more}>
        Get more today
      </button>
      {failed && (
        <p className="error-text" role="alert">
          That didn&apos;t work. Check your connection and try again.
        </p>
      )}
    </>
  );
}

/** Under "All caught up": more Anki cards, or the way to bring some. */
export function AnkiAtRest({ lang, onMore }: { lang: CourseCode; onMore: () => Promise<unknown> }) {
  const [decks, setDecks] = useState<AnkiDeck[] | null>(null);
  useEffect(() => {
    let live = true;
    api(`/api/anki?lang=${lang}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((d) => live && setDecks(d.decks))
      .catch(() => undefined); // an extra: the page is complete without it
    return () => {
      live = false;
    };
  }, [lang]);
  if (!decks) return null;
  const waiting = decks.reduce((n, d) => n + d.waiting, 0);
  return (
    <div className="anki-rest">
      {waiting > 0 ? (
        <MoreCards lang={lang} waiting={waiting} onMore={onMore} />
      ) : (
        <p className="dim">
          Coming from Anki? <a href={coursePath(lang, "/anki")}>Bring your deck</a>
        </p>
      )}
    </div>
  );
}
