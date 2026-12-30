"use client";

import { useState } from "react";
import { useRomaji } from "@/lib/romaji";

const CHOICES = [
  { on: false, name: "Kana only", roma: "", why: "What many teachers suggest. You learn to read it in the first lessons." },
  { on: true, name: "Kana with romaji", roma: "arigatō", why: "An easier first week. Turn it off once you know the kana." },
];

const WARNING =
  "Romaji is Japanese written in our alphabet. Many teachers advise against relying on it: you start reading Japanese with English sounds, which can hurt your accent, and it slows down learning kana.";

function Options({ value, onChange }: { value: boolean | null; onChange: (on: boolean) => void }) {
  return (
    <fieldset className="variant-choice">
      <legend>Show Japanese as</legend>
      {CHOICES.map((c) => (
        <div key={c.name} className={`variant-option${value === c.on ? " on" : ""}`}>
          <label>
            <input type="radio" name="romaji" checked={value === c.on} onChange={() => onChange(c.on)} />
            <span className="variant-text">
              <b>{c.name}</b>
              <span className="variant-says">
                <span lang="ja">ありがとう</span>
                {c.roma && <span className="romaji"> {c.roma}</span>}
              </span>
              <span className="variant-where">{c.why}</span>
            </span>
          </label>
        </div>
      ))}
    </fieldset>
  );
}

/** First visit to Japanese: with or without romaji, and what that costs. */
export function RomajiGate({ onChosen }: { onChosen: (on: boolean) => void }) {
  const [value, setValue] = useState<boolean | null>(null);
  return (
    <section className="variant-gate">
      <h2>Do you want romaji?</h2>
      <p className="dim">{WARNING}</p>
      <Options value={value} onChange={setValue} />
      <p className="dim small">You can switch any time: tap “romaji” in a lesson, or go to Me.</p>
      <button className="primary" disabled={value === null} onClick={() => value !== null && onChosen(value)}>
        Start learning
      </button>
    </section>
  );
}

/** The same choice as a setting, under Me. */
export function RomajiSetting() {
  const [on, setOn] = useRomaji();
  if (on === undefined) return null;
  return (
    <section className="side-box">
      <h2>Romaji</h2>
      <p className="muted small">{WARNING}</p>
      <Options value={on ?? false} onChange={setOn} />
    </section>
  );
}
