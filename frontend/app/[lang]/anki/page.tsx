"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { count, MoreCards } from "@/components/Anki";
import NavLinks from "@/components/NavLinks";
import { api, errorText } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { COURSES, type CourseCode, coursePath } from "@/lib/course";
import type { AnkiDeck, AnkiKind, CardPart } from "@/lib/types";
import { useCourse } from "@/lib/useCourse";

const PARTS: { id: CardPart; name: string; needed: boolean }[] = [
  { id: "term", name: "Word or line", needed: true },
  { id: "reading", name: "Reading (kana)", needed: false },
  { id: "meaning", name: "Meaning", needed: true },
  { id: "example", name: "Example", needed: false },
];

type Choice = { on: boolean; parts: Record<CardPart, number | null> };
type Upload = { upload: string; name: string; kinds: AnkiKind[] };
type Added = { added: number; skipped: { had: number; empty: number; long: number }; no_room: number };

/** What's wrong with a choice of fields, in words; null if it can be added. */
function problem({ on, parts }: Choice): string | null {
  if (!on) return null;
  if (parts.term === null) return "Choose where the word is.";
  if (parts.meaning === null) return "Choose where the meaning is.";
  const used = Object.values(parts).filter((x) => x !== null);
  return new Set(used).size < used.length ? "Two parts use the same field. Give each its own." : null;
}

/** One kind of card: what it will look like here, and what to do if a part is in the wrong place. */
function KindCheck({
  kind,
  lang,
  choice,
  many,
  onChange,
}: {
  kind: AnkiKind;
  lang: CourseCode;
  choice: Choice;
  many: boolean;
  onChange: (c: Choice) => void;
}) {
  const [at, setAt] = useState(0);
  const guessed = kind.guess.term !== null && kind.guess.meaning !== null;
  const wrong = problem(choice);
  const samples = kind.fields[0]?.samples.length ?? 0;
  const show = (part: CardPart) => {
    const i = choice.parts[part];
    return i === null ? undefined : kind.fields[i].samples[at];
  };
  const term = show("term");
  const reading = show("reading")?.reading || show("reading")?.text || term?.reading;
  return (
    <section className="deck-kind">
      {many && (
        <label className="deck-on">
          <input type="checkbox" checked={choice.on} onChange={(e) => onChange({ ...choice, on: e.target.checked })} />
          <span>
            <b>{kind.name}</b> <small>{count(kind.count, "card")}</small>
          </span>
        </label>
      )}
      {choice.on && (
        <>
          <div className="deck-sample">
            <span className="label">
              Card {at + 1} of {samples} to look at
            </span>
            <b className="deck-term" lang={lang}>
              {term?.text || "–"}
            </b>
            {reading && reading !== term?.text && <span lang={lang}>{reading}</span>}
            <span className="deck-meaning">{show("meaning")?.text || "–"}</span>
            {show("example")?.text && (
              <span className="muted" lang={lang}>
                {show("example")?.text}
              </span>
            )}
          </div>
          {samples > 1 && (
            <button className="linklike" onClick={() => setAt((at + 1) % samples)}>
              Look at another card
            </button>
          )}
          <details open={!guessed || undefined}>
            <summary>Something in the wrong place?</summary>
            <div className="deck-fields">
              {PARTS.filter((p) => p.id !== "reading" || lang === "ja").map((p) => (
                <label key={p.id}>
                  <span>{p.name}</span>
                  <select
                    value={choice.parts[p.id] ?? ""}
                    onChange={(e) =>
                      onChange({
                        ...choice,
                        parts: { ...choice.parts, [p.id]: e.target.value === "" ? null : Number(e.target.value) },
                      })
                    }
                  >
                    <option value="">{p.needed ? "Choose…" : "None"}</option>
                    {kind.fields.map((f, i) => {
                      const like = f.samples.find((s) => s.text)?.text;
                      return (
                        <option key={i} value={i}>
                          {f.name}
                          {like && `: ${like.slice(0, 30)}`}
                        </option>
                      );
                    })}
                  </select>
                </label>
              ))}
            </div>
          </details>
          {wrong && (
            <p className="error-text" role="status">
              {wrong}
            </p>
          )}
        </>
      )}
    </section>
  );
}

export default function AnkiPage() {
  const lang = useCourse();
  const [decks, setDecks] = useState<AnkiDeck[]>([]);
  const [limits, setLimits] = useState({ max_mb: 300, new_a_day: 10 });
  const [step, setStep] = useState<"start" | "reading" | "check" | "adding" | "done">("start");
  const [upload, setUpload] = useState<Upload | null>(null);
  const [choices, setChoices] = useState<Choice[]>([]);
  const [added, setAdded] = useState<Added | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [removing, setRemoving] = useState<number | null>(null);
  const [ready, setReady] = useState(false); // a tap before the page is live would be lost
  const fileRef = useRef<HTMLInputElement>(null);
  const headRef = useRef<HTMLHeadingElement>(null);

  const load = useCallback(async () => {
    try {
      const resp = await api(`/api/anki?lang=${lang}`);
      if (!resp.ok) return;
      const d = await resp.json();
      setDecks(d.decks);
      setLimits({ max_mb: d.max_mb, new_a_day: d.new_a_day });
    } catch {} // the list is left as it was; bringing a deck says what is wrong
  }, [lang]);
  useEffect(() => {
    setReady(true);
    load();
  }, [load]);
  // Each step is a new screen: readers and keyboards start at its heading.
  useEffect(() => {
    if (step === "check" || step === "done") {
      headRef.current?.focus({ preventScroll: true });
      window.scrollTo(0, 0);
    }
  }, [step]);

  async function send(file: File) {
    setError(null);
    if (file.size > limits.max_mb * 1_000_000) {
      setError(`This file is over ${limits.max_mb} MB. Export the deck in smaller parts, or without its media.`);
      return;
    }
    setStep("reading");
    try {
      const resp = await api(`/api/anki?lang=${lang}`, {
        method: "POST",
        headers: { "Content-Type": "application/octet-stream" },
        body: file,
      });
      if (!resp.ok) {
        setError(await errorText(resp));
        setStep("start");
        return;
      }
      const found: { upload: string; kinds: AnkiKind[] } = await resp.json();
      setUpload({ ...found, name: file.name.replace(/\.(apkg|colpkg)$/i, "").replace(/_+/g, " ") });
      setChoices(
        found.kinds.map((k) => ({ on: k.guess.term !== null && k.guess.meaning !== null, parts: { ...k.guess } })),
      );
      setStep("check");
    } catch {
      setError("The deck didn't arrive. Check your connection and try again.");
      setStep("start");
    }
  }

  async function add() {
    if (!upload) return;
    setError(null);
    setStep("adding");
    try {
      const resp = await api("/api/anki/import", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          lang,
          upload: upload.upload,
          name: upload.name,
          kinds: upload.kinds.flatMap((k, i) => (choices[i].on ? [{ id: k.id, ...choices[i].parts }] : [])),
        }),
      });
      if (!resp.ok) {
        setError(await errorText(resp));
        setStep(resp.status === 404 ? "start" : "check");
        return;
      }
      setAdded(await resp.json());
      setStep("done");
      load();
    } catch {
      setError("The cards weren't added. Check your connection and try again.");
      setStep("check");
    }
  }

  async function remove(deck: AnkiDeck) {
    if (!confirm(`Remove “${deck.name}” and its ${count(deck.cards, "card")}? Your progress on them goes too.`)) return;
    setRemoving(deck.id);
    setError(null);
    try {
      const resp = await api(`/api/anki/${deck.id}`, { method: "DELETE" });
      if (!resp.ok && resp.status !== 404) throw new Error();
      setDecks((ds) => ds.filter((d) => d.id !== deck.id));
    } catch {
      setError("The deck wasn't removed. Check your connection and try again.");
    }
    setRemoving(null);
  }

  const total = upload?.kinds.reduce((n, k, i) => n + (choices[i].on ? k.count : 0), 0) ?? 0;
  const started = upload?.kinds.reduce((n, k, i) => n + (choices[i].on ? k.started : 0), 0) ?? 0;
  const chosen = upload?.kinds.filter((_, i) => choices[i].on) ?? [];
  const extras = [chosen.some((k) => k.pictures) && "pictures", chosen.some((k) => k.sounds) && "sound"].filter(Boolean);
  const blocked = total === 0 || choices.some((c) => problem(c));
  const waiting = decks.reduce((n, d) => n + d.waiting, 0);
  const alert = error && (
    <p className="error-text" role="alert">
      {error}
    </p>
  );

  return (
    <>
      <header className="topbar">
        <h1>
          {APP_NAME} <span>· Anki</span>
        </h1>
        <NavLinks />
      </header>

      <main className="page-narrow deck-page">
        {(step === "start" || step === "reading") && (
          <>
            <h2>Bring your Anki cards</h2>
            <p>
              Your {COURSES[lang].name} deck joins your cards here, with its pictures, its sound and the progress you&apos;ve
              made. About {limits.new_a_day} new cards come in a day, however big the deck is.
            </p>
            <ol className="deck-how">
              <li>
                In Anki on a computer, choose <b>File</b>, then <b>Export</b>.
              </li>
              <li>
                Choose <b>Anki Deck Package (.apkg)</b> and your deck. Tick <b>Include media</b> and{" "}
                <b>Include scheduling information</b>.
              </li>
              <li>Bring the file here.</li>
            </ol>
            <input
              ref={fileRef}
              type="file"
              hidden
              onChange={(e) => {
                const file = e.target.files?.[0];
                e.target.value = ""; // so the same file can be chosen again
                if (file) send(file);
              }}
            />
            {alert}
            <button
              className="primary big-btn"
              disabled={!ready || step === "reading"}
              onClick={() => fileRef.current?.click()}
            >
              {step === "reading" ? "Reading your deck…" : "Choose your deck"}
            </button>
            <p className="muted" role="status">
              {step === "reading"
                ? "A deck with lots of pictures can take a few minutes to arrive. Keep this page open."
                : "Only you see these cards. You can remove a deck whenever you like."}
            </p>
            {decks.length > 0 && (
              <section className="deck-list">
                <h3>Your decks</h3>
                <ul>
                  {decks.map((d) => (
                    <li key={d.id}>
                      <span>
                        <b>{d.name}</b>
                        <small>
                          {count(d.cards, "card")}
                          {d.waiting > 0 && `, ${d.waiting.toLocaleString("en")} still to come`}
                        </small>
                      </span>
                      <button disabled={removing !== null} aria-label={`Remove ${d.name}`} onClick={() => remove(d)}>
                        Remove
                      </button>
                    </li>
                  ))}
                </ul>
                {waiting > 0 && (
                  <MoreCards
                    lang={lang}
                    waiting={waiting}
                    onMore={async () => {
                      window.location.href = coursePath(lang, "/review");
                    }}
                  />
                )}
              </section>
            )}
          </>
        )}

        {(step === "check" || step === "adding") && upload && (
          <>
            <h2 ref={headRef} tabIndex={-1}>
              Does this look right?
            </h2>
            <p>
              This is how cards from <b>{upload.name}</b> will look.
              {extras.length > 0 && ` Their ${extras.join(" and ")} come${extras.join() === "sound" ? "s" : ""} too.`}
              {started > 0 && ` ${count(started, "card")} ${started === 1 ? "keeps its" : "keep their"} progress from Anki.`}
            </p>
            {upload.kinds.map((k, i) => (
              <KindCheck
                key={k.id}
                kind={k}
                lang={lang}
                many={upload.kinds.length > 1}
                choice={choices[i]}
                onChange={(c) => setChoices((cs) => cs.map((x, j) => (j === i ? c : x)))}
              />
            ))}
            {alert}
            <button className="primary big-btn" disabled={blocked || step === "adding"} onClick={add}>
              {step === "adding" ? "Adding your cards…" : total > 0 ? `Add ${count(total, "card")}` : "Choose some cards"}
            </button>
            <button className="big-btn" disabled={step === "adding"} onClick={() => setStep("start")}>
              Choose another deck
            </button>
          </>
        )}

        {step === "done" && added && (
          <section className="calm-end">
            <h2 ref={headRef} tabIndex={-1}>
              {added.added > 0 ? `${count(added.added, "card")} added` : "Nothing new in this deck"}
            </h2>
            {added.added > 0 && (
              <p>The first ones are in your cards now. A few more come in each day, and faster if you ask for them there.</p>
            )}
            {(added.skipped.had > 0 || added.skipped.empty > 0 || added.skipped.long > 0 || added.no_room > 0) && (
              <ul className="deck-left">
                {added.skipped.had > 0 && <li>{count(added.skipped.had, "card")} left out: you have those words already.</li>}
                {added.skipped.empty > 0 && (
                  <li>{count(added.skipped.empty, "card")} left out: no word or no meaning on them.</li>
                )}
                {added.skipped.long > 0 && (
                  <li>{count(added.skipped.long, "card")} left out: too long to be read aloud in one go.</li>
                )}
                {added.no_room > 0 && (
                  <li>{count(added.no_room, "picture or sound", "pictures and sounds")} didn&apos;t fit in your space here.</li>
                )}
              </ul>
            )}
            <a className="button primary big-btn" href={coursePath(lang, added.added > 0 ? "/review" : "/")}>
              {added.added > 0 ? "Start reviewing" : `Back to ${COURSES[lang].way}`}
            </a>
            <button className="big-btn" onClick={() => setStep("start")}>
              Bring another deck
            </button>
          </section>
        )}
      </main>
    </>
  );
}
