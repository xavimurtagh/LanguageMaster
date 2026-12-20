"use client";

import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import type { OnboardingInfo, OnboardingResult } from "@/lib/types";
import { useRecorder } from "@/lib/useRecorder";

const LEVELS = ["A1", "A2", "B1", "B2", "C1"];
const PASS = 2; // statements per band needed to climb (matches backend)
const JLPT: Record<string, string> = { A1: "N5", A2: "N4", B1: "N3", B2: "N2", C1: "N1" };

type Step = "language" | "cando" | "speak" | "goals" | "result";

export default function OnboardingPage() {
  const [step, setStep] = useState<Step>("language");
  const [lang, setLang] = useState("es");
  const [info, setInfo] = useState<OnboardingInfo | null>(null);
  const [bandIdx, setBandIdx] = useState(0);
  const [checked, setChecked] = useState<Set<string>>(new Set());
  const [answers, setAnswers] = useState<string[]>(["", "", ""]);
  const [goal, setGoal] = useState<string | null>(null);
  const [interests, setInterests] = useState("");
  const [result, setResult] = useState<OnboardingResult | null>(null);
  const [busy, setBusy] = useState(false);
  const activePrompt = useRef(0);

  const recorder = useRecorder(async (audio) => {
    const idx = activePrompt.current;
    setBusy(true);
    try {
      const res = await api(`/api/transcribe?lang=${lang}`, {
        method: "POST",
        body: audio,
      }).then((r) => r.json());
      if (res.ok) {
        setAnswers((a) =>
          a.map((v, i) => (i === idx ? (v ? `${v} ${res.text}` : res.text) : v)),
        );
      }
    } finally {
      setBusy(false);
    }
  });

  useEffect(() => {
    setLang(localStorage.getItem("lm_lang") ?? "es");
  }, []);

  async function chooseLanguage(code: string) {
    setLang(code);
    const data = await api(`/api/onboarding?lang=${code}`).then((r) =>
      r.json(),
    );
    setInfo(data);
    setStep("cando");
  }

  const band = LEVELS[bandIdx];
  const bandItems = info?.can_do.filter((c) => c.level === band) ?? [];

  function toggle(id: string) {
    setChecked((s) => {
      const next = new Set(s);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function nextBand() {
    const passed = bandItems.filter((c) => checked.has(c.id)).length >= PASS;
    if (passed && bandIdx < LEVELS.length - 1) setBandIdx(bandIdx + 1);
    else setStep("speak");
  }

  async function submit() {
    setBusy(true);
    try {
      const res: OnboardingResult = await api(`/api/onboarding`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          lang,
          can_do: Array.from(checked),
          answers,
          goal,
          interests,
        }),
      }).then((r) => r.json());
      setResult(res);
      localStorage.setItem("lm_lang", lang);
      localStorage.setItem("lm_level", res.level);
      setStep("result");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="onboard-shell">
      <header className="topbar" style={{ width: "100%" }}>
        <h1>
          LanguageMaster <span>· placement check (about 2 minutes)</span>
        </h1>
        <a href="/">Skip →</a>
      </header>

      <div className="onboard-card">
        {step === "language" && (
          <>
            <h2>What would you like to learn?</h2>
            <div className="choice-grid">
              <button className="choice" onClick={() => chooseLanguage("es")}>
                🇪🇸 Spanish <small>Español</small>
              </button>
              <button className="choice" onClick={() => chooseLanguage("ja")}>
                🇯🇵 Japanese <small>日本語</small>
              </button>
            </div>
          </>
        )}

        {step === "cando" && (
          <>
            <h2>Which of these can you do?</h2>
            <p className="muted">
              Tick what's true today — be honest, starting a little easy is better
              than starting too hard.
            </p>
            {bandItems.map((c) => (
              <label key={c.id} className="cando-row">
                <input
                  type="checkbox"
                  checked={checked.has(c.id)}
                  onChange={() => toggle(c.id)}
                />
                {c.text}
              </label>
            ))}
            <div className="onboard-nav">
              <span className="muted">
                Step {bandIdx + 1} of up to {LEVELS.length}
              </span>
              <button className="primary" onClick={nextBand}>
                Next
              </button>
            </div>
          </>
        )}

        {step === "speak" && info && (
          <>
            <h2>A few quick questions</h2>
            <p className="muted">
              Answer out loud or type — a few words is fine, and skipping is fine
              too. This only helps Kai pitch things at the right level.
            </p>
            {info.prompts.map((p, i) => (
              <div key={i} className="prompt-block">
                <div className="prompt-text">
                  {p.prompt} <span className="muted">({p.hint})</span>
                </div>
                <textarea
                  rows={2}
                  value={answers[i]}
                  placeholder="…or leave blank to skip"
                  onChange={(e) =>
                    setAnswers((a) => a.map((v, j) => (j === i ? e.target.value : v)))
                  }
                />
                <button
                  className={
                    recorder.recording && activePrompt.current === i ? "talk-recording" : ""
                  }
                  disabled={busy}
                  onPointerDown={(e) => {
                    e.preventDefault();
                    activePrompt.current = i;
                    recorder.start();
                  }}
                  onPointerUp={recorder.stop}
                  onPointerLeave={recorder.stop}
                >
                  🎙 Hold to answer
                </button>
              </div>
            ))}
            {recorder.error && <p className="muted">{recorder.error}</p>}
            <div className="onboard-nav">
              <span />
              <button className="primary" disabled={busy} onClick={() => setStep("goals")}>
                Next
              </button>
            </div>
          </>
        )}

        {step === "goals" && info && (
          <>
            <h2>Why are you learning?</h2>
            <div className="choice-grid">
              {Object.entries(info.goals).map(([key, label]) => (
                <button
                  key={key}
                  className={`choice ${goal === key ? "selected" : ""}`}
                  onClick={() => setGoal(key)}
                >
                  {label}
                </button>
              ))}
            </div>
            <h2 style={{ marginTop: "1.5rem" }}>What do you love talking about?</h2>
            <input
              type="text"
              style={{ width: "100%" }}
              placeholder="e.g. cooking, football, anime, travel stories"
              value={interests}
              maxLength={200}
              onChange={(e) => setInterests(e.target.value)}
            />
            <div className="onboard-nav">
              <span className="muted">Kai will use this to make chats about you.</span>
              <button className="primary" disabled={busy} onClick={submit}>
                {busy ? "Working…" : "Finish"}
              </button>
            </div>
          </>
        )}

        {step === "result" && result && (
          <>
            <h2>You're starting at {result.level}</h2>
            {lang === "ja" && (
              <p className="muted">That's roughly JLPT {JLPT[result.level]}.</p>
            )}
            <p>
              Kai will speak at your level, a small step above, so it stays
              understandable but stretching. You can change your level any time,
              and Kai will suggest moving up when your conversations show you're
              ready.
            </p>
            <p className="muted">
              Self-assessment: {result.can_do_level}
              {result.sample_level && ` · your answers: ${result.sample_level}`}
            </p>
            <a href="/" className="start-link">
              Go to your course →
            </a>{" "}
            <a href="/talk" className="start-link" style={{ background: "var(--panel-2)", color: "var(--ink)" }}>
              Talk with Kai
            </a>
          </>
        )}
      </div>
    </div>
  );
}
