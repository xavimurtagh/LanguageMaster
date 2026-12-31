import { api } from "@/lib/api";
import { BACKEND_URL } from "@/lib/config";
import type { Talk, TalkSound } from "@/lib/types";

/** A line of a round, with where it is in the one sound of all talks (seconds). */
export type RoundLine = Talk["lines"][number] & { talk: number; from: number; to: number };
/** A round ready to play: its address, its lines, and where each talk begins and ends. */
export type Round = { url: string; seconds: number; lines: RoundLine[]; talks: { talk: Talk; from: number; to: number }[] };

const AFTER_LINE = 0.55; // the silence between two lines, and
const AFTER_TALK = 1.1; // after the last one (backend: course/sound.py)

/** Puts the talks one after the other, as the server does with their sound. */
export function layOut(lang: string, talks: Talk[], sounds: TalkSound[]): Round {
  let at = 0;
  const lines: RoundLine[] = [];
  const placed = talks.map((talk, t) => {
    const { seconds, starts } = sounds[t];
    const from = at;
    talk.lines.forEach((line, i) =>
      lines.push({
        ...line,
        talk: t,
        from: from + starts[i],
        to: from + (i + 1 < starts.length ? starts[i + 1] - AFTER_LINE : seconds - AFTER_TALK),
      }),
    );
    at += seconds;
    return { talk, from, to: at };
  });
  const of = talks.map((t) => t.id).join(",");
  const v = sounds.map((s) => s.key.slice(0, 6)).join(""); // another voice or text: another address
  return { url: `${BACKEND_URL}/api/listen/sound?${new URLSearchParams({ lang, of, v })}`, seconds: at, lines, talks: placed };
}

/** The line being said at a moment, or the last one said; in the notes before a talk, its first. */
export function lineAt(round: Round, time: number): number {
  const now = round.talks.findIndex((x) => time < x.to);
  const t = now < 0 ? round.talks.length - 1 : now;
  const first = round.lines.findIndex((l) => l.talk === t);
  let at = first;
  for (let i = first; i < round.lines.length && round.lines[i].talk === t && round.lines[i].from <= time + 0.1; i++) at = i;
  return at;
}

export function clock(seconds: number): string {
  const s = Math.max(0, Math.round(seconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

/** What was heard to its end, sent as it happens. On a bus the connection comes and goes: what
 * couldn't be sent waits for the next time. Answers with the minutes listened in all, if known. */
export function heardLog(lang: string) {
  const waiting: { talk: string; helped: number }[] = [];
  let sending = false;
  return async function send(more?: { talk: string; helped: number }): Promise<number | null> {
    if (more) waiting.push(more);
    if (sending) return null;
    sending = true;
    let minutes: number | null = null;
    try {
      while (waiting.length) {
        const resp = await api("/api/listen/heard", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ lang, ...waiting[0] }),
        });
        if (resp.status >= 500) break;
        waiting.shift();
        if (resp.ok) minutes = (await resp.json()).minutes;
      }
    } catch {
      // No connection: they stay in line.
    }
    sending = false;
    return minutes;
  };
}
