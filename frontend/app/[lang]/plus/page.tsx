"use client";

import { useEffect, useRef, useState } from "react";
import Icon from "@/components/Icon";
import { api } from "@/lib/api";
import { COURSES, coursePath } from "@/lib/course";
import { type Interval, PLUS_PRICES, type Reach, money, yearly } from "@/lib/plans";
import type { Offer } from "@/lib/types";
import { useCourse } from "@/lib/useCourse";

const PADDLE_JS = "https://cdn.paddle.com/paddle/v2/paddle.js";

// The small part of Paddle.js used here.
type PaddleEvent = { name?: string };
interface PaddleJs {
  Environment: { set(env: string): void };
  Initialize(opts: { token: string; eventCallback?: (e: PaddleEvent) => void }): void;
  Checkout: {
    open(opts: {
      items: { priceId: string; quantity: number }[];
      customData: Record<string, string>;
      settings?: { displayMode?: "overlay"; locale?: string };
    }): void;
  };
}
declare global {
  interface Window {
    Paddle?: PaddleJs;
  }
}

let paddleReady: Promise<PaddleJs> | null = null;

/** Loads Paddle.js once, only when the learner asks to pay. */
function loadPaddle(offer: NonNullable<Offer["paddle"]>, onEvent: (e: PaddleEvent) => void): Promise<PaddleJs> {
  paddleReady ??= new Promise<PaddleJs>((resolve, reject) => {
    const s = document.createElement("script");
    s.src = PADDLE_JS;
    s.async = true;
    s.onload = () => {
      const P = window.Paddle;
      if (!P) return reject(new Error("no Paddle"));
      if (offer.environment === "sandbox") P.Environment.set("sandbox");
      P.Initialize({ token: offer.client_token, eventCallback: onEvent });
      resolve(P);
    };
    s.onerror = () => reject(new Error("blocked"));
    document.head.appendChild(s);
  }).catch((e) => {
    paddleReady = null; // let a retry load it again
    throw e;
  });
  return paddleReady;
}

/** The upgrade screen. Honest by design (docs/design/drafts.html, frame 5): what
 * stays free comes first, the price per month is shown, the trial terms are plain,
 * and "Not now" is as easy to find as the button. No countdowns. */
export default function PlusPage() {
  const lang = useCourse();
  const other = lang === "es" ? "ja" : "es";
  const [offer, setOffer] = useState<Offer | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reach, setReach] = useState<Reach>("one");
  const [period, setPeriod] = useState<Interval>("year");
  const [opening, setOpening] = useState(false);
  const [paid, setPaid] = useState(false);
  const live = useRef(true);

  useEffect(() => {
    live.current = true;
    api(`/api/billing/offer?lang=${lang}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((o: Offer) => live.current && setOffer(o))
      .catch(() => live.current && setError("Can't reach the server - check your connection and reload."));
    return () => {
      live.current = false;
    };
  }, [lang]);

  // After paying, Paddle tells the server by webhook; wait (up to a minute) for it.
  useEffect(() => {
    if (!paid) return;
    let tries = 0;
    const timer = window.setInterval(() => {
      tries += 1;
      api(`/api/billing/offer?lang=${lang}`)
        .then((r) => (r.ok ? r.json() : null))
        .then((o: Offer | null) => {
          if (o?.plan === "plus") {
            window.clearInterval(timer);
            setOffer(o);
            setPaid(false);
          }
        })
        .catch(() => undefined);
      if (tries >= 30) {
        window.clearInterval(timer);
        setPaid(false);
        setError("Your payment went through, but your units are taking a while to open. Reload this page in a minute.");
      }
    }, 2000);
    return () => window.clearInterval(timer);
  }, [paid, lang]);

  async function checkout() {
    if (!offer?.paddle) return;
    const prices = reach === "both" && offer.paddle.prices.both ? offer.paddle.prices.both : offer.paddle.prices.one;
    setOpening(true);
    setError(null);
    try {
      const P = await loadPaddle(offer.paddle, (e) => {
        if (e.name === "checkout.completed") setPaid(true);
      });
      P.Checkout.open({
        items: [{ priceId: prices[period], quantity: 1 }],
        customData: offer.paddle.custom_data,
        settings: { displayMode: "overlay", locale: "en" },
      });
    } catch {
      setError("The payment window didn't open. Check your connection (or an ad blocker) and try again.");
    } finally {
      setOpening(false);
    }
  }

  const name = COURSES[lang].name;
  const both = !!offer?.paddle?.prices.both || !offer?.payments; // show the bundle unless it isn't sold
  const price = PLUS_PRICES[reach];
  const y = yearly(reach);
  const back = (
    <a className="button paywall-not-now" href={coursePath(lang)}>
      Not now
    </a>
  );

  return (
    <main className="paywall">
      <a className="icon-btn paywall-close" href={coursePath(lang)} aria-label={`Close, back to ${COURSES[lang].way}`}>
        <Icon name="close" size={20} />
      </a>

      {!offer ? (
        error ? (
          <p className="error-text" role="alert">
            {error}
          </p>
        ) : (
          <p className="dim">Loading…</p>
        )
      ) : offer.plan === "plus" ? (
        <>
          <h1>You have Plus for {name}</h1>
          <p className="dim">Every unit is open. Thank you for supporting a small app.</p>
          <a className="button primary paywall-go" href={coursePath(lang)}>
            Back to {COURSES[lang].way}
          </a>
        </>
      ) : (
        <>
          <h1>Keep travelling with Plus</h1>
          <p className="dim">
            Units 1–{offer.free_units} teach the basics, and they stay free.{offer.gift_unit && ` So does unit ${offer.gift_unit}, your starting point.`} Plus opens the rest of {COURSES[lang].way}.
          </p>

          <h2 className="label">Always free</h2>
          <ul className="ticks have">
            <li>
              Units 1–{offer.free_units}
              {offer.gift_unit && `, unit ${offer.gift_unit}`}
              {lang === "ja" && " and all the kana"}, your words and your cards
            </li>
            <li>Practice with the pronunciation coach</li>
          </ul>
          <h2 className="label">Plus adds</h2>
          <ul className="ticks">
            <li>Every {name} unit, A1 to A2: {offer.total_units} instead of {offer.free_units + (offer.gift_unit ? 1 : 0)}</li>
            <li>New units as they&apos;re added</li>
            <li>No ads, ever</li>
          </ul>

          {both && (
            <fieldset className="plan-group">
              <legend className="label">Courses</legend>
              <label className={`plan${reach === "one" ? " pick" : ""}`}>
                <input type="radio" name="reach" checked={reach === "one"} onChange={() => setReach("one")} />
                <span>
                  <b>{name}</b>
                </span>
              </label>
              <label className={`plan${reach === "both" ? " pick" : ""}`}>
                <input type="radio" name="reach" checked={reach === "both"} onChange={() => setReach("both")} />
                <span>
                  <b>
                    {name} and {COURSES[other].name}
                  </b>
                  <small className="dim">Both courses, about 30% off two plans</small>
                </span>
              </label>
            </fieldset>
          )}

          <fieldset className="plan-group">
            <legend className="label">Billing</legend>
            <label className={`plan${period === "year" ? " pick" : ""}`}>
              <input type="radio" name="interval" checked={period === "year"} onChange={() => setPeriod("year")} />
              <span>
                <b>
                  Yearly <span className="save">Save {y.save}%</span>
                </b>
                <small className="dim">{money(y.perMonth)} a month</small>
              </span>
              <span className="plan-price">
                <b>{money(price.year)}</b>
                <small>a year</small>
              </span>
            </label>
            <label className={`plan${period === "month" ? " pick" : ""}`}>
              <input type="radio" name="interval" checked={period === "month"} onChange={() => setPeriod("month")} />
              <span>
                <b>Monthly</b>
              </span>
              <span className="plan-price">
                <b>{money(price.month)}</b>
                <small>a month</small>
              </span>
            </label>
          </fieldset>

          <div className="paywall-dock">
            {error && (
              <p className="error-text" role="alert">
                {error}
              </p>
            )}
            {paid ? (
              <p role="status">Thank you! Opening your units… (this takes a few seconds)</p>
            ) : !offer.payments ? (
              <p className="paywall-note" role="status">
                Payments open soon. Everything you&apos;ve learnt stays yours.
              </p>
            ) : offer.guest ? (
              <>
                <p className="paywall-note">
                  Plus belongs to your account, so save your progress first: pick a username and a password. It takes a
                  minute, and you come straight back here.
                </p>
                <a
                  className="button primary paywall-go"
                  href={`/account/?next=${encodeURIComponent(coursePath(lang, "/plus"))}`}
                >
                  Save your progress
                </a>
              </>
            ) : (
              <>
                <button className="primary paywall-go" onClick={checkout} disabled={opening}>
                  {opening ? "Opening…" : period === "year" ? "Start 7 free days" : "Continue to payment"}
                </button>
                <p className="fine">
                  {period === "year"
                    ? `Free for 7 days, then ${money(price.year)} a year. Cancel before then and you pay nothing.`
                    : `${money(price.month)} a month.`}{" "}
                  Cancel any time with the link in your receipt email. Prices include VAT; checkout may show your
                  local currency.
                </p>
              </>
            )}
            {back}
          </div>
        </>
      )}
    </main>
  );
}
