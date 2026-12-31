"use client";

import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import { api, errorText } from "@/lib/api";
import { play, rememberVariant } from "@/lib/learn";
import type { Profile, Variant } from "@/lib/types";

// Course audio (so it is cached and free to play), with a sound that differs:
// "gracias" has a th in Spain and an s in Latin America.
const SAMPLE = "Muchas gracias.";

const ABOUT: Record<string, { says: string; where: string }> = {
  "es-419": { says: "ustedes · el celular · el carro", where: "Mexico to Argentina, and most Spanish in the US." },
  "es-ES": { says: "vosotros · el móvil · el coche", where: "Spain. \u201cGracias\u201d with a soft th." },
};

/** The variants of a language as radio cards, each with a sample to listen to. */
export function VariantChoice({
  lang,
  variants,
  value,
  onChange,
  disabled = false,
  legend,
}: {
  lang: string;
  variants: Variant[];
  value: string | null;
  onChange: (code: string) => void;
  disabled?: boolean;
  legend: string;
}) {
  return (
    <fieldset className="variant-choice" disabled={disabled}>
      <legend>{legend}</legend>
      {variants.map((v) => (
        <div key={v.code} className={`variant-option${value === v.code ? " on" : ""}`}>
          <label>
            <input
              type="radio"
              name={`variant-${lang}`}
              value={v.code}
              checked={value === v.code}
              onChange={() => onChange(v.code)}
            />
            <span className="variant-text">
              <b>{v.region}</b>
              {ABOUT[v.code] && (
                <>
                  <span className="variant-says" lang={lang}>{ABOUT[v.code].says}</span>
                  <span className="variant-where">{ABOUT[v.code].where}</span>
                </>
              )}
            </span>
          </label>
          <button
            type="button"
            className="icon-btn"
            aria-label={`Hear \u201c${SAMPLE}\u201d as said in ${v.region}`}
            title="Listen"
            onClick={() => play(lang, SAMPLE, { variant: v.code })}
          >
            <Icon name="sound" size={20} />
          </button>
        </div>
      ))}
    </fieldset>
  );
}

async function saveVariant(lang: string, variant: string): Promise<string | null> {
  try {
    const resp = await api("/api/profile/variant", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lang, variant }),
    });
    if (!resp.ok) return await errorText(resp);
    rememberVariant(lang, variant);
    return null;
  } catch {
    return "Couldn't save - check your connection.";
  }
}

/** First visit to a course with variants: pick one before the first lesson. */
export function VariantGate({ lang, variants, go = "Start learning", onChosen }: { lang: string; variants: Variant[]; go?: string; onChosen: () => void }) {
  const [value, setValue] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function confirm() {
    if (!value) return;
    setBusy(true);
    setError(null);
    const problem = await saveVariant(lang, value);
    setBusy(false);
    if (problem) setError(problem);
    else onChosen();
  }

  return (
    <section className="variant-gate">
      <h2>Which Spanish?</h2>
      <p className="dim">
        Both are understood everywhere. Pick the one you&apos;ll hear most. You can switch any time in Me, and
        your progress comes with you.
      </p>
      <VariantChoice
        lang={lang}
        variants={variants}
        value={value}
        onChange={setValue}
        disabled={busy}
        legend="I want to learn the Spanish of"
      />
      {error && <p className="error-text" role="alert">{error}</p>}
      <button className="primary" onClick={confirm} disabled={!value || busy}>
        {busy ? "Saving…" : go}
      </button>
    </section>
  );
}

/** The same choice as a setting, under Me. Renders nothing for a language without variants. */
export function VariantSetting({ lang }: { lang: string }) {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setProfile(null);
    setStatus("");
    api(`/api/profile?lang=${lang}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((p: Profile) => {
        setProfile(p);
        if (p.variants.length) rememberVariant(lang, p.variant);
      })
      .catch(() => undefined); // the page shows its own connection error
  }, [lang]);

  if (!profile || profile.variants.length === 0) return null;

  async function change(code: string) {
    if (!profile || code === profile.variant) return;
    setBusy(true);
    setStatus("");
    const problem = await saveVariant(lang, code);
    setBusy(false);
    if (problem) {
      setStatus(problem);
      return;
    }
    setProfile({ ...profile, variant: code, variant_chosen: true });
    const region = profile.variants.find((v) => v.code === code)?.region ?? code;
    setStatus(`Saved. Lessons and audio now use the Spanish of ${region}.`);
  }

  return (
    <section className="side-box">
      <h2>Your Spanish</h2>
      <VariantChoice
        lang={lang}
        variants={profile.variants}
        value={profile.variant}
        onChange={change}
        disabled={busy}
        legend="Lessons and audio use the Spanish of"
      />
      <p className="muted small" role="status">
        {status || "Switching keeps your progress. Words already in your review deck stay as you learnt them."}
      </p>
    </section>
  );
}
