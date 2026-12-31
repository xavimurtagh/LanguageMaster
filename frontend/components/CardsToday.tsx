"use client";

import { useEffect, useState } from "react";
import { CardArt } from "@/components/Scene";
import { api } from "@/lib/api";
import { type CourseCode, coursePath } from "@/lib/course";
import { timeZone } from "@/lib/learn";
import type { CardsToday } from "@/lib/types";

/** What the cards hold today; null until it's known (or if it can't be). */
export function useCardsToday(lang: CourseCode): CardsToday | null {
  const [cards, setCards] = useState<CardsToday | null>(null);
  useEffect(() => {
    let live = true; // a slower, older answer must not replace a newer one
    setCards(null);
    api(`/api/cards/today?lang=${lang}&tz=${timeZone()}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((d) => live && setCards(d))
      .catch(() => undefined); // an extra: the page is complete without it
    return () => {
      live = false;
    };
  }, [lang]);
  return cards;
}

/** "12 cards to review and 5 new phrases" */
export function inWords({ due, new: fresh }: CardsToday): string {
  const parts = [];
  if (due > 0) parts.push(`${due} card${due === 1 ? "" : "s"} to review`);
  if (fresh > 0) parts.push(`${fresh} new phrase${fresh === 1 ? "" : "s"}`);
  return parts.join(" and ");
}

/** The other half of the day, beside the next lesson. */
export default function CardsPanel({ cards, lang }: { cards: CardsToday | null; lang: CourseCode }) {
  if (!cards || cards.due + cards.new === 0) return null;
  return (
    <section className={`cards-today${cards.peek ? "" : " plain"}`} aria-labelledby="cards-today-title">
      {cards.peek && <CardArt picture={cards.peek} />}
      <div>
        <span className="up-next-kicker">Your cards today</span>
        <h2 id="cards-today-title">{cards.new > 0 ? "What are they saying?" : "Still know them?"}</h2>
        <p>{inWords(cards)}.</p>
        <a className="button primary big-btn" href={coursePath(lang, "/review")}>
          Open your cards
        </a>
      </div>
    </section>
  );
}
