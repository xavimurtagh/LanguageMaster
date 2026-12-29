"use client";

import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import { api } from "@/lib/api";
import { pickedVoice, pickVoice, play } from "@/lib/learn";
import type { Profile, Voice } from "@/lib/types";

const SAMPLE: Record<string, string> = { es: "Hola, ¿cómo te llamas?", ja: "はじめまして、けんです。" };
const VOICES: { id: Voice; name: string }[] = [
  { id: "f", name: "A woman" },
  { id: "m", name: "A man" },
];

/** Who reads words and answers aloud. People in scenes and stories keep their own voice. */
export default function VoiceSetting({ lang }: { lang: string }) {
  const [voice, setVoice] = useState<Voice | null>(null);
  useEffect(() => {
    let live = true;
    setVoice(pickedVoice(lang));
    if (pickedVoice(lang)) return;
    api(`/api/profile?lang=${lang}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((p: Profile) => live && setVoice((v) => v ?? p.voice))
      .catch(() => undefined);
    return () => {
      live = false;
    };
  }, [lang]);
  return (
    <section className="side-box">
      <h2>The voice you copy</h2>
      <fieldset className="variant-choice">
        <legend>Words and answers are read by</legend>
        {VOICES.map((v) => (
          <div key={v.id} className={`variant-option${voice === v.id ? " on" : ""}`}>
            <label>
              <input
                type="radio"
                name="voice"
                checked={voice === v.id}
                onChange={() => {
                  setVoice(v.id);
                  pickVoice(lang, v.id);
                  play(lang, SAMPLE[lang], { voice: v.id });
                }}
              />
              <span className="variant-text">
                <b>{v.name}</b>
              </span>
            </label>
            <button type="button" className="icon-btn" aria-label={`Hear ${v.name.toLowerCase()}`} title="Listen" onClick={() => play(lang, SAMPLE[lang], { voice: v.id })}>
              <Icon name="sound" size={20} />
            </button>
          </div>
        ))}
      </fieldset>
      <p className="muted small">In scenes and stories, each person keeps their own voice.</p>
    </section>
  );
}
