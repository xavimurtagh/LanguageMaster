"use client";

import { useEffect, useState } from "react";
import NavLinks from "@/components/NavLinks";
import { api } from "@/lib/api";
import { coursePath } from "@/lib/course";
import { useCourse } from "@/lib/useCourse";
import { play } from "@/lib/learn";
import type { ReviewCard } from "@/lib/types";
import { APP_NAME } from "@/lib/brand";

export default function ReviewPage() {
  const [queue, setQueue] = useState<ReviewCard[] | null>(null);
  const [revealed, setRevealed] = useState(false);
  const lang = useCourse();

  useEffect(() => {
    api(`/api/review/due?lang=${lang}`)
      .then((r) => r.json())
      .then((data) => setQueue(data.cards))
      .catch(() => setQueue([]));
  }, [lang]);

  const current = queue?.[0];

  async function grade(rating: number) {
    if (!current) return;
    await api(`/api/review/grade`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ card_id: current.id, rating }),
    });
    setQueue((q) => (q ? q.slice(1) : q));
    setRevealed(false);
  }

  return (
    <div className="review-shell">
      <header className="topbar" style={{ width: "100%" }}>
        <h1>
          {APP_NAME} <span>· review</span>
        </h1>
        <NavLinks />
      </header>

      {queue === null && <div className="review-done">Loading…</div>}

      {queue !== null && !current && (
        <div className="review-done">
          All done for now 🎉 New words arrive as you finish <a href={coursePath(lang)}>lessons</a>, read, and talk with Kai.
        </div>
      )}

      {current && (
        <div className="review-card">
          <div className="review-front">
            {current.term}{" "}
            <button className="icon-btn" aria-label="Play" onClick={() => play(lang, current.term.replace("〜", ""))}>
              🔊
            </button>
          </div>
          {current.reading && current.reading !== current.term && (
            <div className="review-reading">{current.reading}</div>
          )}
          {revealed ? (
            <>
              <div className="review-back">
                <div>{current.meaning_en}</div>
                <div className="review-example">{current.example}</div>
              </div>
              <div className="review-grades">
                <button onClick={() => grade(1)}>Again</button>
                <button onClick={() => grade(2)}>Hard</button>
                <button className="primary" onClick={() => grade(3)}>
                  Good
                </button>
                <button onClick={() => grade(4)}>Easy</button>
              </div>
            </>
          ) : (
            <button className="primary" onClick={() => setRevealed(true)}>
              Show answer
            </button>
          )}
          <div className="review-count">{queue.length} card(s) due</div>
        </div>
      )}
    </div>
  );
}
