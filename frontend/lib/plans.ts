// Plus prices (docs/BUSINESS_MODEL.md, section 1), in euros including VAT. Paddle
// charges the price set on its side; keep these in step with the Paddle catalogue.
export const PLUS_PRICES = {
  one: { month: 4.99, year: 39.99 },
  both: { month: 6.99, year: 54.99 },
} as const;

export type Reach = keyof typeof PLUS_PRICES;
export type Interval = "month" | "year";

const eur = new Intl.NumberFormat("en-IE", { style: "currency", currency: "EUR" });
export const money = (n: number) => eur.format(n);

/** A yearly plan per month, rounded down to the cent, and what it saves on 12 months. */
export function yearly(reach: Reach): { perMonth: number; save: number } {
  const p = PLUS_PRICES[reach];
  return {
    perMonth: Math.floor((p.year / 12) * 100) / 100,
    save: Math.floor((1 - p.year / (p.month * 12)) * 100),
  };
}
