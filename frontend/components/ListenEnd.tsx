"use client";

import { useState } from "react";
import { count } from "@/components/Anki";
import Icon from "@/components/Icon";
import RubyText from "@/components/RubyText";
import { api } from "@/lib/api";
import { type CourseCode, coursePath } from "@/lib/course";
import { play } from "@/lib/learn";
import type { Round, RoundLine } from "@/lib/listen";

function Line({ line, lang }: { line: RoundLine; lang: string }) {
  return (
    <li>
      <button className="icon-btn" aria-label={`Hear: ${line.text}`} onClick={() => play(lang, line.text ?? "", { voice: line.voice, fast: true })}>
        <Icon name="sound" size={18} />
      </button>
      <span>
        <span className="speaker">{line.speaker}</span>
        <b lang={lang}>
          <RubyText text={line.text ?? ""} ruby={line.ruby ?? undefined} showFurigana showRomaji={false} />
        </b>
        <span className="dim">{line.en}</span>
      </span>
    </li>
  );
}

/** After the last talk: what was heard, the lines they stopped at, and all of the text, for whoever
 * had wet hands. The numbers are what happened, not a guess at what was understood. */
export default function ListenEnd({ round, heard, helped, minutes, lang, onMore }: {
  round: Round;
  heard: ReadonlySet<number>;
  helped: ReadonlySet<number>;
  minutes: number | null; // listened in all, if the server could say
  lang: CourseCode;
  onMore: () => void;
}) {
  const [kept, setKept] = useState<"no" | "saving" | "yes" | "failed">("no");
  const stopped = [...helped].sort((a, b) => a - b).map((i) => round.lines[i]);
  const lines = round.lines.filter((l) => heard.has(l.talk)).length;

  async function keep() {
    setKept("saving");
    const sent = await Promise.all(
      stopped.map((l) =>
        api("/api/cards", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ lang, term: l.text, meaning_en: l.en, example: "" }),
        }).then((r) => r.ok, () => false),
      ),
    );
    setKept(sent.every(Boolean) ? "yes" : "failed");
  }

  return (
    <section className="listen-end">
      <h2>{stopped.length === 0 && lines > 0 ? "Straight through" : "That was the last one"}</h2>
      {lines > 0 && (
        <dl className="standing">
          <div>
            <dd>{lines}</dd>
            <dt>{lines === 1 ? "line" : "lines"} heard without text</dt>
          </div>
          <div>
            <dd>{stopped.length}</dd>
            <dt>{stopped.length === 1 ? "line" : "lines"} you asked about</dt>
          </div>
          {minutes !== null && minutes > 0 && (
            <div>
              <dd>{minutes}</dd>
              <dt>{minutes === 1 ? "minute" : "minutes"} listened so far</dt>
            </div>
          )}
        </dl>
      )}
      {stopped.length > 0 && (
        <div className="done-say">
          <h3>You asked about</h3>
          <ul>
            {stopped.map((l) => (
              <Line key={l.from} line={l} lang={lang} />
            ))}
          </ul>
          <button className="big-btn" onClick={keep} disabled={kept === "saving" || kept === "yes"}>
            {kept === "yes" ? "Kept: back soon in your cards" : kept === "failed" ? "Not all saved. Try again" : `Keep ${count(stopped.length, "line")} in your cards`}
          </button>
        </div>
      )}
      <a className="button primary big-btn" href={coursePath(lang)}>
        Go to your next lesson
      </a>
      <button className="big-btn" onClick={onMore}>
        Listen to more
      </button>
      <div className="done-say listen-text">
        <h3>Everything they said</h3>
        {round.talks.map((x, t) => (
          <details key={x.talk.id}>
            <summary>
              <b>{x.talk.title}</b> <span className="dim">Unit {x.talk.unit}</span>
            </summary>
            <ul>
              {round.lines
                .filter((l) => l.talk === t)
                .map((l) => (
                  <Line key={l.from} line={l} lang={lang} />
                ))}
            </ul>
          </details>
        ))}
      </div>
    </section>
  );
}
