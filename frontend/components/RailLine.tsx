"use client";

import { useState } from "react";
import Icon from "@/components/Icon";
import { Keepsake } from "@/components/Keepsake";
import UnitDetail, { type Group, type Offline, type OnSkip, spokenSpot, spotOf } from "@/components/UnitDetail";

const INK = "#1e2a3b";

/** The front of the train, on the stop where the learner is. */
function TrainFront() {
  return (
    <svg className="train-front" viewBox="0 0 34 36" aria-hidden="true">
      <g stroke={INK} strokeWidth="2.4" strokeLinejoin="round">
        <path d="M4 30V11q0-8 8-8h10q8 0 8 8v19z" fill="#fffdf4" />
        <path d="M8 9h18v9H8z" fill="#a9c6d8" />
        <path d="M4 22h26v5H4z" fill="#c93c22" />
        <path d="M8 30l-3 4M26 30l3 4" />
      </g>
    </svg>
  );
}

/** The Japanese course as a railway line: a station sign per unit, and its lessons under it. */
export default function RailLine({ groups, nextId, onSkip, offline }: { groups: Group[]; nextId?: string; onSkip: OnSkip; offline: Offline }) {
  const [open, setOpen] = useState<string | null>(null);
  return (
    <ol className="rail">
      {groups.map((g) => {
        const s = spotOf(g, nextId);
        const on = open === s.id;
        return (
          <li key={s.id} className={`stop${s.at ? " done" : ""}${s.next ? " next" : ""}${s.known ? " known" : s.locked ? " locked" : ""}`}>
            {s.next && !s.locked && <TrainFront />}
            <button
              id={s.id} className="sign" aria-expanded={on} aria-controls={on ? `${s.id}-detail` : undefined}
              aria-label={spokenSpot(s, g.kind === "unit" ? "Unit" : "Script")} onClick={() => setOpen(on ? null : s.id)}
            >
              <span className="sign-mark" lang="ja">
                {s.mark}
              </span>
              <span className="sign-name">
                <b lang="ja">{s.title}</b>
                <span>{g.kind === "unit" ? `Unit ${s.mark} · ${s.en}` : s.en}</span>
              </span>
              {s.at ? (
                <Keepsake lang="ja" place={g.kind === "unit" ? { unit: g.node.order } : { kana: s.mark }} at={s.at} />
              ) : s.known ? (
                <span className="sign-state">Known</span>
              ) : s.locked ? (
                <span className="sign-state">
                  <Icon name="lock" size={13} /> Plus
                </span>
              ) : s.next ? (
                <span className="sign-state">Up next</span>
              ) : s.skipped ? (
                <span className="sign-state">Skipped</span>
              ) : s.done > 0 ? (
                <span className="sign-state">
                  {s.done} of {s.total}
                </span>
              ) : null}
            </button>
            {on && <UnitDetail id={`${s.id}-detail`} group={g} spot={s} lang="ja" nextId={nextId} onSkip={onSkip} offline={offline} />}
          </li>
        );
      })}
    </ol>
  );
}

/** The country line behind "up next": hills, roofs, wires and the waiting train. */
export function Platform() {
  return (
    <svg className="platform-art" viewBox="0 0 640 232" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
      <defs>
        <linearGradient id="platform-sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" style={{ stopColor: "var(--sky-1)" }} />
          <stop offset=".75" style={{ stopColor: "var(--sky-2)" }} />
          <stop offset="1" style={{ stopColor: "var(--sky-3)" }} />
        </linearGradient>
      </defs>
      <rect width="640" height="232" fill="url(#platform-sky)" />
      <circle cx="446" cy="46" r="25" fill="var(--sky-disc)" />
      <path d="M0 126c60-26 112-6 170-24s96 0 158-12 70-26 144-24 104 18 168 8v122H0z" fill="var(--hill-1)" />
      <path d="M0 146c70-20 122 2 182-10s120-18 196-6 150-22 262 2v80H0z" fill="var(--hill-2)" />
      <g fill="var(--roof)" stroke={INK} strokeWidth="2" strokeLinejoin="round">
        <path d="M44 170l14-20h58l14 20zM150 170l14-20h58l14 20zM250 172l12-16h44l12 16zM560 170l14-20h58l14 20z" />
        <path d="M52 170h68v32H52zM158 170h68v32h-68zM258 172h52v30h-52zM568 170h64v32h-64z" />
      </g>
      <path
        d="M62 178h12v12H62zM96 178h12v12H96zM168 178h12v12h-12zM202 178h12v12h-12zM276 179h12v11h-12zM580 178h12v12h-12zM612 178h12v12h-12z"
        fill="var(--windows)"
      />
      <path d="M334 200V88M322 98h24M324 108h20M96 200V92M84 102h24M560 200V90M548 100h24M0 98q50 10 96 4 120 24 238-4 120 22 226 2 40 6 80 0M0 110q50 10 96 4 120 22 238-4 120 20 226 2 40 6 80 0" stroke={INK} strokeWidth="2" fill="none" />
      <g stroke={INK} strokeWidth="2.4" strokeLinejoin="round">
        <path d="M304 180h340v44H298v-32q0-12 6-12z" fill="#fffdf4" />
        <path d="M299 208h345v8H299z" fill="#c93c22" />
        <path d="M304 188h20v14h-24q0-10 4-14zM336 188h26v14h-26zM370 188h26v14h-26zM430 188h26v14h-26zM464 188h26v14h-26zM498 188h26v14h-26zM558 188h26v14h-26zM592 188h26v14h-26z" fill="var(--train-glass)" />
        <path d="M404 186h18v37h-18zM532 186h18v37h-18z" fill="#d6dbe2" />
      </g>
      <path d="M0 224h640v8H0z" fill={INK} />
    </svg>
  );
}
