"use client";

import { useEffect, useState } from "react";
import { CardArt } from "@/components/Scene";
import { api, ONLY_A_MOMENT, within } from "@/lib/api";
import { type CourseCode, coursePath } from "@/lib/course";
import { timeZone } from "@/lib/learn";
import { anySaved, cardsHere, sendDone } from "@/lib/offline";
import type { CardsToday } from "@/lib/types";

async function ask(lang: CourseCode): Promise<CardsToday | null> {
  await within(sendDone(), ONLY_A_MOMENT).catch(() => undefined); // first, so that the answered ones aren't counted
  try {
    const asked = api(`/api/review/today?lang=${lang}&tz=${timeZone()}`);
    const resp = await (anySaved() ? within(asked, ONLY_A_MOMENT) : asked);
    if (!resp.ok) throw new Error();
    return await resp.json();
  } catch {
    const here = await cardsHere(lang); // without a connection: those that are kept on this device
    return here && { due: here.length, new: 0, peek: null };
  }
}

/** What the cards hold today; null until it's known (or if it can't be). `round`: another number asks again. */
export function useCardsToday(lang: CourseCode, round = 0): CardsToday | null {
  const [cards, setCards] = useState<CardsToday | null>(null);
  useEffect(() => {
    let live = true; // a slower, older answer must not replace a newer one
    setCards(null);
    void ask(lang).then((d) => live && setCards(d)); // an extra: the page is complete without it
    return () => {
      live = false;
    };
  }, [lang, round]);
  return cards;
}

const WORTH_IT = 5; // from this many cards on, a day begins with them
const SET = 20; // cards in one sitting: the page stops there and asks

/** What is about to be forgotten comes before the lesson; a few cards can wait until after it. */
export const warmUp = ({ due }: CardsToday): boolean => due >= WORTH_IT;

/** "12 cards and 5 new phrases" */
export function inWords({ due, new: fresh }: CardsToday): string {
  if (due > SET) return `${SET} of ${due} cards`;
  const parts = [];
  if (due > 0) parts.push(`${due} card${due === 1 ? "" : "s"}`);
  if (fresh > 0) parts.push(`${fresh} new phrase${fresh === 1 ? "" : "s"}`);
  return parts.join(" and ");
}

/** About how long that takes: 9 seconds a card, half a minute to meet a phrase and be asked it. */
function minutes({ due, new: fresh }: CardsToday): number {
  return Math.max(1, Math.round((Math.min(due, SET) * 9 + (due > SET ? 0 : fresh * 30)) / 60));
}

/** The other half of the day, beside the next lesson. */
export default function CardsPanel({ cards, lang }: { cards: CardsToday; lang: CourseCode }) {
  if (cards.due + cards.new === 0) return null;
  const peek = cards.due > SET ? null : cards.peek; // that far they won't get in this sitting
  return (
    <section className={`cards-today${peek ? "" : " plain"}`} aria-labelledby="cards-today-title">
      {peek && <CardArt picture={peek} />}
      <div>
        <span className="up-next-kicker">{warmUp(cards) ? "First, a warm-up" : "Your cards today"}</span>
        <h2 id="cards-today-title">{peek ? "What are they saying?" : "Still know them?"}</h2>
        <p>
          {inWords(cards)}, about {minutes(cards)} min
        </p>
        <a className="button primary big-btn" href={coursePath(lang, "/review")}>
          Open your cards
        </a>
      </div>
    </section>
  );
}
