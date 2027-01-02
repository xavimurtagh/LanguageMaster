"use client";

import { useState } from "react";
import Icon from "@/components/Icon";
import { NumberTile } from "@/components/Keepsake";
import { Motif, motifOf } from "@/components/Motif";
import { Person } from "@/components/Scene";
import UnitDetail, { type Group, type Offline, type OnSkip, type Spot, spokenSpot, spotOf } from "@/components/UnitDetail";

const INK = "#1e2a3b";
const TRIMS = ["#2450a4", "#2e7d4f", "#c8442e"];
const CAST = ["Ana", "Carlos", "Lucía", "Eva", "Pedro", "Sofía"];

function Pot({ x, y, flower }: { x: number; y: number; flower: string }) {
  return (
    <>
      <path d={`M${x} ${y}h14l-2 10h-10z`} fill="#b9582f" stroke={INK} strokeWidth="1.8" />
      <g fill={flower} stroke={INK} strokeWidth="1.4">
        <circle cx={x + 2} cy={y - 4} r="4" />
        <circle cx={x + 12} cy={y - 4} r="4" />
        <circle cx={x + 7} cy={y - 8} r="4.6" />
      </g>
    </>
  );
}

/** One house. Finished: shutters open on the unit's drawing, with flowers. Next: the door is open. */
function House({ n, spot }: { n: number; spot: Spot }) {
  const trim = TRIMS[(n - 1) % 3];
  const wall = `var(--wall-${(n - 1) % 6})`;
  const roof = [0, 1, 2, 1, 2, 0][(n - 1) % 6];
  const top = 22;
  const lit = spot.at !== null;
  const seen = lit || spot.known; // shutters open; the flowers are for finishing it
  const open = seen || (spot.next && !spot.locked);
  return (
    <svg className="house" viewBox="0 0 104 172" aria-hidden="true">
      <g stroke={INK} strokeWidth="2.4" strokeLinejoin="round">
        <path d={`M4 160V${top}h96v138z`} fill={wall} />
        {roof === 1 ? (
          <path d={`M4 ${top}q24-3 30-16h36q6 13 30 16z`} fill={wall} />
        ) : (
          <path d={`M1 ${top + 2}v-9h102v9z`} fill={roof === 2 ? "#c65f35" : "#fdf6e6"} />
        )}
        <path d="M5.2 141h93.6v19H5.2z" fill={trim} stroke="none" />
      </g>
      <g stroke={INK} strokeWidth="2">
        {open ? (
          <>
            <rect x="35" y="34" width="34" height="38" fill={seen ? "var(--glass)" : "var(--lit)"} />
            <path d="M35 34h-11v38h11zM69 34h11v38h-11z" fill={trim} />
            {seen ? (
              <g color={INK}>
                <Motif name={motifOf("es", n)} x={40} y={36} size={24} />
              </g>
            ) : (
              <path d="M52 34v38M35 51h34" strokeWidth="1.6" />
            )}
          </>
        ) : (
          <>
            <rect x="35" y="34" width="34" height="38" fill={trim} />
            <path d="M52 34v38" />
            <path d="M39 42h9M39 49h9M39 56h9M39 63h9M56 42h9M56 49h9M56 56h9M56 63h9" strokeOpacity=".5" strokeWidth="1.5" />
          </>
        )}
      </g>
      {lit && <Pot x={29} y={64} flower="#c8442e" />}
      {lit && <Pot x={61} y={64} flower="#e58ba0" />}
      <path d="M24 74h56v4H24z" fill={INK} />
      <path d="M26 78v11M34 78v11M42 78v11M52 78v11M62 78v11M70 78v11M78 78v11M25 89h54" stroke={INK} strokeWidth="1.7" />
      <path d="M64 160v-32a13 13 0 0 1 26 0v32z" fill={open && !seen ? "var(--lit)" : trim} stroke={INK} strokeWidth="2.2" />
      {open && !seen ? (
        <path d="M64 160v-32q0-6 4-10l-12 6v36z" fill={trim} stroke={INK} strokeWidth="2" strokeLinejoin="round" />
      ) : (
        <>
          <path d="M77 160v-45" stroke={INK} strokeWidth="1.6" />
          <circle cx="81" cy="142" r="1.8" fill="#e9a92c" />
        </>
      )}
      <NumberTile n={n} x={12} y={104} size={30} />
      <path d="M0 160h104v12H0z" fill="var(--pavement)" />
      <path d="M0 160h104" stroke={INK} strokeWidth="2.4" />
    </svg>
  );
}

/** The Spanish course as a street: a house per unit, and its lessons when you tap it. */
export default function Street({ groups, nextId, onSkip, offline }: { groups: Group[]; nextId?: string; onSkip: OnSkip; offline: Offline }) {
  const [open, setOpen] = useState<string | null>(null);
  return (
    <ol className="street">
      {groups.map((g) => {
        if (g.kind !== "unit") return null;
        const s = spotOf(g, nextId);
        const on = open === s.id;
        return (
          <li key={s.id}>
            <button
              id={s.id} className={`home${s.at ? " done" : ""}${s.next ? " next" : ""}${s.locked && !s.known ? " locked" : ""}`}
              aria-expanded={on} aria-controls={on ? `${s.id}-detail` : undefined} aria-label={spokenSpot(s, "Unit")}
              onClick={() => setOpen(on ? null : s.id)}
            >
              <House n={g.node.order} spot={s} />
              <span className="home-unit">Unit {s.mark}</span>
              <span className="home-name" lang="es">
                {s.title}
              </span>
              <span className="home-state">
                {s.known ? (
                  "Known"
                ) : s.locked ? (
                  <>
                    <Icon name="lock" size={13} /> Plus
                  </>
                ) : s.next ? (
                  "Up next"
                ) : s.skipped ? (
                  "Skipped"
                ) : !s.at && s.done > 0 ? (
                  `${s.done} of ${s.total}`
                ) : (
                  s.en
                )}
              </span>
            </button>
            {on && <UnitDetail id={`${s.id}-detail`} group={g} spot={s} lang="es" nextId={nextId} onSkip={onSkip} offline={offline} />}
          </li>
        );
      })}
    </ol>
  );
}

/** The open door beside "up next", with someone waiting in it. */
export function Door({ n }: { n: number | null }) {
  return (
    <svg className="door-art" viewBox="0 0 150 206" aria-hidden="true">
      <circle className="only-night" cx="126" cy="26" r="15" fill="#ffe9b0" />
      <g stroke={INK} strokeWidth="3" strokeLinejoin="round">
        <path d="M26 208V72a40 40 0 0 1 80 0v136z" fill="var(--lit-door)" />
        <path d="M26 208V72q0-22 14-32L6 57v151z" fill="#2450a4" />
      </g>
      <path d="M13 72v52M20 68v56M13 136v56M20 136v58" stroke="#8fb0ea" strokeWidth="2" />
      <svg x="29.5" y="98" width="73" height="108" viewBox="4 0 92 122" preserveAspectRatio="xMidYMax meet">
        <Person name={CAST[((n ?? 1) - 1) % CAST.length]} />
      </svg>
      {n !== null && <NumberTile n={n} x={114} y={92} size={30} />}
    </svg>
  );
}
