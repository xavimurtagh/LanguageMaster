import type { ReactNode } from "react";
import Icon from "@/components/Icon";
import SaveOffline from "@/components/Offline";
import { Keepsake } from "@/components/Keepsake";
import { type CourseCode, coursePath } from "@/lib/course";
import { lessonHref } from "@/lib/learn";
import type { CourseNode } from "@/lib/types";

export type UnitNode = Extract<CourseNode, { type: "unit" }>;
export type KanaNode = Extract<CourseNode, { type: "kana" }>;
export type Group = { kind: "unit"; node: UnitNode } | { kind: "kana"; nodes: KanaNode[] };

/** Lessons can be saved (part of Plus), and whether there is no connection now. */
export type Offline = { plus: boolean; away: boolean };

/** Pass over what isn't done in these units or kana sets, or (`on` false) bring it back. */
export type OnSkip = (ids: string[], on: boolean) => void;

/** What both looks need to know about one place on the way through a course. */
export interface Spot {
  id: string;
  /** On its number plate. */
  mark: string;
  title: string;
  en: string;
  done: number;
  total: number;
  /** When it was finished, if it is. */
  at: string | null;
  next: boolean;
  /** Known before the course, by the placement test: passed over, not finished. */
  known: boolean;
  /** All that isn't done of it was skipped. */
  skipped: boolean;
  locked: boolean;
}

export function spotOf(g: Group, nextId?: string): Spot {
  if (g.kind === "unit") {
    const n = g.node;
    return {
      id: n.id, mark: String(n.order), title: n.title, en: n.title_en, done: n.done, total: n.total,
      at: n.stamped_at, next: n.id === nextId, locked: n.locked, known: n.known && !n.stamped_at, skipped: n.skipped,
    };
  }
  const hira = g.nodes[0].script === "hiragana";
  const done = g.nodes.filter((n) => n.done).length;
  return {
    id: `kana-${g.nodes[0].id}`, mark: hira ? "あ" : "ア", title: hira ? "ひらがな" : "カタカナ", en: hira ? "Hiragana" : "Katakana",
    done, total: g.nodes.length, known: done < g.nodes.length && g.nodes.every((n) => n.known || n.done), next: g.nodes.some((n) => n.id === nextId), locked: false,
    skipped: done < g.nodes.length && g.nodes.every((n) => n.skipped || n.done),
    // The script is finished the day its last set was.
    at: done === g.nodes.length ? g.nodes.reduce((m, n) => (n.stamped_at && n.stamped_at > m ? n.stamped_at : m), "") || null : null,
  };
}

/** For screen readers: everything the drawing says, and the visible title for voice control. */
export function spokenSpot(s: Spot, what: string): string {
  const state = s.known ? "already known" : s.locked ? "in Plus" : s.at ? "finished" : s.next ? "up next" : s.skipped ? "skipped" : s.done > 0 ? `${s.done} of ${s.total} done` : "not started";
  return `${what} ${s.mark}: ${s.title}, ${s.en}, ${state}`;
}

function Meter({ done, total }: { done: number; total: number }) {
  return (
    <div
      className="meter" role="progressbar" aria-label="Lessons done"
      aria-valuemin={0} aria-valuemax={total} aria-valuenow={done} aria-valuetext={`${done} of ${total} lessons`}
    >
      <b style={{ width: `${(100 * done) / total}%` }} />
    </div>
  );
}

/** What opens under a house or a station: what it's about, and its lessons. */
export default function UnitDetail({ group, spot, lang, nextId, id, onSkip, offline }: {
  group: Group;
  spot: Spot;
  lang: CourseCode;
  nextId?: string;
  id: string;
  onSkip: OnSkip;
  offline: Offline;
}) {
  const kana = group.kind === "kana" ? group.nodes : null;
  const about = group.kind === "unit" ? group.node.can_do : kana![0].script === "hiragana" ? "Read the sounds of Japanese." : "Read borrowed words and names.";
  let inside: ReactNode;
  if (group.kind === "kana")
    inside = (
      <ul className="kana-tiles" aria-label={`${spot.en} sets`}>
        {group.nodes.map((n) => (
          <li key={n.id}>
            <a
              href={lessonHref("ja", { type: "kana", id: n.id })}
              className={`kana-tile${n.done ? " done" : ""}${n.id === nextId ? " next" : ""}`}
              aria-label={`${n.title}${n.done ? ", done" : n.known ? ", known" : n.skipped ? ", skipped" : `, ${n.count} new`}`}
            >
              <span className="kana-chars" lang="ja">
                {n.chars.slice(0, n.chars[0].length > 1 ? 1 : 3).join("")}
              </span>
              <span className="kana-label" aria-hidden="true">
                {n.done ? "✓" : n.known ? "known" : n.skipped ? "skipped" : `${n.count} new`}
              </span>
            </a>
          </li>
        ))}
      </ul>
    );
  else if (spot.locked)
    inside = (
      <a className="unit-plus" href={coursePath(lang, "/plus")}>
        <Icon name="lock" size={16} /> This one is in Plus. See Plus
      </a>
    );
  else
    inside = (
      <ul className="lesson-pills" aria-label={`Lessons in ${spot.en}`}>
        {group.node.lessons.map((l) => (
          <li key={l.id}>
            <a
              className={`lesson-pill${l.done ? " done" : ""}`}
              href={lessonHref(lang, { type: "unit", id: group.node.id, lesson: l.id })}
              title={l.best !== null ? `Best: ${Math.round(l.best * 100)}%` : undefined}
            >
              {l.done && <span aria-label="done">✓</span>}
              {l.title}
              {l.skipped && <span className="dim">(skipped)</span>}
            </a>
          </li>
        ))}
      </ul>
    );
  const steps = group.kind === "unit" ? group.node.lessons : group.nodes;
  const ids = group.kind === "unit" ? [group.node.id] : group.nodes.map((n) => n.id);
  const place = lang === "es" ? "house" : "station";
  return (
    <div className="unit-detail" id={id}>
      <div className="unit-detail-head">
        <div>
          <h3>
            <span lang={lang}>{spot.title}</span> <span className="unit-en">{spot.en}</span>
          </h3>
          <p>{about}</p>
        </div>
        {spot.at && <Keepsake lang={lang} place={group.kind === "unit" ? { unit: group.node.order } : { kana: spot.mark }} at={spot.at} />}
      </div>
      {spot.known && <p>You knew this before you came.{!spot.locked && ` It stays open: finish it to earn its ${lang === "es" ? "number" : "stamp"}.`}</p>}
      {!spot.at && spot.done > 0 && <Meter done={spot.done} total={spot.total} />}
      {inside}
      {offline.plus && !spot.locked && <SaveOffline ids={ids} lang={lang} away={offline.away} />}
      {!offline.away && !spot.locked && !spot.known && !spot.at && (
        <div className="unit-skip">
          {!spot.skipped && (
            <button className="linklike" onClick={() => onSkip(ids, true)}>
              Skip this {place}
            </button>
          )}
          {steps.some((l) => l.skipped) && (
            <button className="linklike" onClick={() => onSkip(ids, false)}>
              {spot.skipped ? `Bring this ${place} back` : "Bring back what you skipped"}
            </button>
          )}
        </div>
      )}
    </div>
  );
}
