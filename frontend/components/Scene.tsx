"use client";

import { type ReactNode, useEffect, useRef, useState } from "react";
import Icon from "@/components/Icon";
import { play, playThrough, stopAudio } from "@/lib/learn";
import type { CardPicture, Mood, DayTime, LessonInfo, Picture, SceneArtName, SceneLine } from "@/lib/types";

type SceneInfo = Extract<LessonInfo, { type: "scene" }>;

const INK = "#1e2a3b";
const PAPER = "#fffdf8";
const SUN = "#f6c445";
const RED = "#c8442e";
const GREEN = "#2e7d4f";
const INDIGO = "#3b4a9e";

type Look = { skin: string; hair: string; top: string; style: "bob" | "short" | "curls" | "bun"; beard?: boolean; glasses?: boolean; apron?: boolean };

/** The people of the course: always drawn the same, so they become familiar. */
const CAST: Record<string, Look> = {
  Mateo: { skin: "#e9b48c", hair: "#5a2d1c", top: "#8cc5a0", style: "short" }, // Ana's brother: her skin and hair
  Ana: { skin: "#e9b48c", hair: "#5a2d1c", top: RED, style: "bob" },
  Carlos: { skin: "#c98d62", hair: INK, top: GREEN, style: "short", beard: true },
  Lucía: { skin: "#a86c46", hair: INK, top: INDIGO, style: "curls" },
  Eva: { skin: "#f1c9a5", hair: "#b5652b", top: PAPER, style: "bun", apron: true },
  Pedro: { skin: "#e3aa7d", hair: "#8d8a86", top: SUN, style: "short", glasses: true },
  Marta: { skin: "#d9a47a", hair: "#7a3b22", top: INDIGO, style: "bob" },
  Luis: { skin: "#c98f68", hair: "#8d8a86", top: "#7fa7c9", style: "short", beard: true },
  Diego: { skin: "#e0ae84", hair: "#3b2a20", top: INDIGO, style: "short" },
  Sofía: { skin: "#d29a6e", hair: "#2f2320", top: "#8cc5a0", style: "bun", glasses: true },
};
const KEN: Look = { skin: "#eabf95", hair: INK, top: INDIGO, style: "short" };
Object.assign(CAST, {
  けん: KEN,
  ケン: KEN,
  ゆみ: { skin: "#f2cda8", hair: "#2f2320", top: "#e8a0a0", style: "bob" },
  アナ: CAST.Ana, // the same Ana, on her trip to Japan
  たなか: { skin: "#e6b88e", hair: "#8d8a86", top: GREEN, style: "short", glasses: true },
  フロント: { skin: "#f0c9a2", hair: INK, top: INDIGO, style: "bun" },
  おかあさん: { skin: "#efc79f", hair: "#8d8a86", top: "#8cc5a0", style: "bun" },
  えきいん: { skin: "#e6b88e", hair: INK, top: "#4d6a8f", style: "short" },
  てんいん: { skin: "#eabf95", hair: INK, top: SUN, style: "bun", apron: true },
  やまだ: { skin: "#eabf95", hair: INK, top: SUN, style: "bun", apron: true }, // works everywhere, always in that apron
} satisfies Record<string, Look>);
// Met in the closing conversations of the units, mostly once.
Object.assign(CAST, {
  Andrés: { skin: "#c98d62", hair: "#3b2a20", top: "#7fa7c9", style: "short", glasses: true },
  Camila: { skin: "#a86c46", hair: "#2f2320", top: "#e8a0a0", style: "bun" },
  Cliente: { skin: "#e3aa7d", hair: "#3b2a20", top: SUN, style: "short", beard: true },
  Elena: { skin: "#f1c9a5", hair: "#8d8a86", top: GREEN, style: "bob", glasses: true },
  Javier: { skin: "#d9a47a", hair: INK, top: RED, style: "short" },
  Lucas: { skin: "#f1c9a5", hair: "#b5652b", top: GREEN, style: "curls" },
  Martín: { skin: "#a86c46", hair: INK, top: "#e6b98f", style: "short", beard: true },
  Médica: { skin: "#d29a6e", hair: "#3b2a20", top: PAPER, style: "bun", glasses: true },
  Pablo: { skin: "#e9b48c", hair: "#3b2a20", top: "#8cc5a0", style: "curls" },
  Paciente: { skin: "#c98f68", hair: "#8d8a86", top: INDIGO, style: "short" },
  Paula: { skin: "#c98d62", hair: "#5a2d1c", top: SUN, style: "curls" },
  Sara: { skin: "#f1c9a5", hair: INK, top: "#7fa7c9", style: "bob" },
  Tom: { skin: "#f2cda8", hair: "#b5652b", top: RED, style: "short" },
  Tomás: { skin: "#c98f68", hair: "#2f2320", top: SUN, style: "curls", beard: true },
  Valeria: { skin: "#d9a47a", hair: "#2f2320", top: RED, style: "curls" },
  Vendedora: { skin: "#d29a6e", hair: "#7a3b22", top: INDIGO, style: "bob", apron: true },
} satisfies Record<string, Look>);
const SOMEONE: Look = { skin: "#d29a6e", hair: INK, top: SUN, style: "short" };

/** How the face of a phrase card says it: eyes, brows and mouth. */
function Face({ mood, ink, talking }: { mood: Mood; ink: string; talking: boolean }) {
  const eyes = mood === "tired" ? (
    <path d="M38 52q5 3 10 0M55 52q5 3 10 0" fill="none" />
  ) : mood === "love" ? (
    <path d="M43 55c-8-5-5-10 0-6 5-4 8 1 0 6zM60 55c-8-5-5-10 0-6 5-4 8 1 0 6z" fill={RED} strokeWidth="1" />
  ) : mood === "shock" ? (
    <g strokeWidth="1.5"><circle cx="43" cy="51" r="5" fill={PAPER} /><circle cx="60" cy="51" r="5" fill={PAPER} /><circle cx="43" cy="51" r="1.8" fill={INK} /><circle cx="60" cy="51" r="1.8" fill={INK} /></g>
  ) : (
    <g fill={INK} stroke="none"><circle cx="43" cy="51" r="2.6" /><circle cx="60" cy="51" r="2.6" /></g>
  );
  const brows: Partial<Record<Mood, string>> = {
    sad: "M37 46l8-4M66 46l-8-4", angry: "M37 41l9 4M66 41l-9 4", shock: "M38 42q5-4 9-1M65 42q-5-4-9-1", unsure: "M38 44h9M56 41q5-4 10 0",
  };
  const mouths: Record<Mood, string> = {
    happy: "M46 64c4 4 8 4 12 0", love: "M45 63c4 6 10 6 14 0", sad: "M46 68c4-5 8-5 12 0", angry: "M46 67c4-3 8-3 12 0", tired: "M48 66h8", unsure: "M46 66c3-3 5 2 8-1 2-1 3-1 4 0", shock: "",
  };
  return (
    <>
      {eyes}
      {brows[mood] && <path d={brows[mood]} fill="none" strokeWidth="2.5" />}
      {mood === "shock" || talking ? <ellipse cx="52" cy="67" rx="4.5" ry="6" fill={ink === PAPER ? PAPER : RED} /> : <path d={mouths[mood]} fill="none" stroke={ink} />}
    </>
  );
}

/** A snow monkey, with the towel where it belongs. */
function Monkey() {
  return (
    <g stroke={INK} strokeWidth="2.5" strokeLinejoin="round">
      <path d="M22 120c0-24 10-34 28-34s28 10 28 34z" fill="#b59a7a" />
      <circle cx="24" cy="56" r="8" fill="#e2897b" />
      <circle cx="76" cy="56" r="8" fill="#e2897b" />
      <path d="M50 24c20 0 30 14 30 32s-12 34-30 34-30-16-30-34 10-32 30-32z" fill="#b59a7a" />
      <path d="M50 46c6-8 21-6 21 8 0 8-4 12-6 16-3 8-8 12-15 12s-12-4-15-12c-2-4-6-8-6-16 0-14 15-16 21-8z" fill="#e2897b" />
      <path d="M36 55q4 4 8 0M56 55q4 4 8 0M43 71q7 5 14 0" fill="none" strokeLinecap="round" />
      <path d="M47 63h1M52 63h1" strokeLinecap="round" />
      <path d="M24 18h52a4 4 0 0 1 4 4v8a4 4 0 0 1-4 4H24a4 4 0 0 1-4-4v-8a4 4 0 0 1 4-4z" fill={PAPER} />
      <path d="M30 18v16M70 18v16" stroke={RED} />
    </g>
  );
}

/** Head and shoulders, 100 wide, feet of the drawing at y = 120. */
export function Person({ name, talking = false, flip = false, mood }: { name: string; talking?: boolean; flip?: boolean; mood?: Mood }) {
  if (name === "さる") return <Monkey />;
  const p = CAST[name] ?? SOMEONE;
  return (
    <g transform={flip ? "translate(100 0) scale(-1 1)" : undefined} stroke={INK} strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round">
      {p.style === "bob" && <path d="M22 78V42a28 28 0 0 1 56 0v36z" fill={p.hair} />}
      {p.style === "curls" && (
        <path d="M24 74a13 13 0 0 1-4-23 14 14 0 0 1 8-24 17 17 0 0 1 22-13 17 17 0 0 1 22 13 14 14 0 0 1 8 24 13 13 0 0 1-4 23z" fill={p.hair} />
      )}
      {p.style === "bun" && <circle cx="42" cy="11" r="10" fill={p.hair} />}
      <path d="M8 121c0-24 18-34 42-34s42 10 42 34z" fill={p.top} />
      {p.apron && <path d="M32 121V92l8 8h20l8-8v29z" fill={GREEN} />}
      <path d="M41 74v15a9 9 0 0 0 18 0V74z" fill={p.skin} />
      <path d="M29 45a21 23 0 0 1 42 0v11a21 23 0 0 1-42 0z" fill={p.skin} />
      {p.beard && <path d="M29 54c4 6 9 7 12 6 6-3 12-3 18 0 3 1 8 0 12-6v3a21 22 0 0 1-42 0z" fill={p.hair} />}
      {p.style === "bob" && <path d="M29 47c12 0 24-5 30-15 2 7 6 12 12 15v-4a21 23 0 0 0-42 0z" fill={p.hair} />}
      {p.style === "short" && <path d="M27 48c-2-20 8-30 24-30 15 0 24 9 22 30-3-3-4-8-5-12-12 2-25 1-35-1-1 5-2 9-6 13z" fill={p.hair} />}
      {p.style === "curls" && <path d="M29 46c3-9 9-13 21-13s18 4 21 13v-5a21 21 0 0 0-42 0z" fill={p.hair} />}
      {p.style === "bun" && <path d="M28 47c0-19 9-27 22-27s22 8 22 27c-6-3-11-8-13-14-7 7-18 12-31 14z" fill={p.hair} />}
      {mood ? (
        <Face mood={mood} ink={p.beard ? PAPER : INK} talking={talking} />
      ) : (
        <g fill={INK} stroke="none">
          <circle cx="43" cy="51" r="2.6" />
          <circle cx="60" cy="51" r="2.6" />
        </g>
      )}
      {p.glasses && (
        <g fill="none" strokeWidth="2">
          <circle cx="42" cy="51" r="7" />
          <circle cx="61" cy="51" r="7" />
          <path d="M49 50h5" />
        </g>
      )}
      {mood ? null : talking ? <ellipse cx="52" cy="65" rx="5" ry="4.5" fill={p.beard ? PAPER : RED} /> : <path d="M46 64c4 4 8 4 12 0" fill="none" stroke={p.beard ? PAPER : INK} />}
    </g>
  );
}

export function Portrait({ name }: { name: string }) {
  return (
    <svg className="portrait" viewBox="2 4 96 96" aria-hidden="true">
      <Person name={name} />
    </svg>
  );
}

const SKY: Record<DayTime, string> = { morning: "#fcebc0", afternoon: "#cfe3ee", night: "#26304f" };

function Sky({ time }: { time: DayTime }) {
  return (
    <>
      <rect width="400" height="190" fill={SKY[time]} />
      {time === "morning" && <circle cx="200" cy="112" r="30" fill={SUN} stroke={INK} strokeWidth="2.5" />}
      {time === "afternoon" && <circle cx="200" cy="36" r="20" fill={SUN} stroke={INK} strokeWidth="2.5" />}
      {time === "night" && (
        <g fill={PAPER}>
          <path d="M208 20a22 22 0 1 0 16 36 24 24 0 0 1-16-36z" fill={SUN} />
          <circle cx="60" cy="24" r="2" />
          <circle cx="120" cy="44" r="2" />
          <circle cx="292" cy="22" r="2" />
          <circle cx="350" cy="40" r="2" />
        </g>
      )}
    </>
  );
}

function Backdrop({ art, time }: { art: SceneArtName; time: DayTime }) {
  const night = time === "night";
  const s = { stroke: INK, strokeWidth: 2.5, strokeLinejoin: "round" as const };
  // A conversation the course gives no place to: a wall and a floor.
  if (art === "plain")
    return (
      <>
        <rect width="400" height="190" fill="#f0d9b8" />
        <path d="M0 150h400v40H0z" fill="#e6b98f" />
        <path d="M0 150h400" stroke={INK} strokeWidth="2.5" />
      </>
    );
  if (art === "doorstep")
    return (
      <>
        <rect width="400" height="190" fill="#f0d9b8" />
        <g {...s}>
          <path d="M44 190V38h96v152z" fill={INDIGO} />
          <path d="M260 190V38h96v152z" fill={RED} />
          <path d="M60 54h64v40H60zM276 54h64v40h-64z" fill="none" />
          <rect x="180" y="58" width="40" height="28" rx="4" fill={PAPER} />
          <path d="M150 190v-34h40v34M170 156c-14-6-16-22-8-28 8 4 12 14 8 28zm0 0c2-16 10-24 20-22 2 10-6 20-20 22z" fill={GREEN} />
          <path d="M150 156h40l-5 34h-30z" fill="#d98a4e" />
        </g>
        <path d="M188 68h24M188 76h16" stroke={INK} strokeWidth="2.5" strokeLinecap="round" />
      </>
    );
  if (art === "street")
    return (
      <>
        <rect width="400" height="190" fill="#dfe6d3" />
        <g {...s}>
          <path d="M0 190v-22h70v-22h70v-22h70v-22h70V80h70V58h50v132z" fill="#e6b98f" />
          <path d="M20 118 390 4" fill="none" stroke={RED} strokeWidth="7" />
          <path d="M20 118 390 4" fill="none" strokeWidth="1.5" />
          <rect x="80" y="20" width="44" height="54" fill="#cfe3ee" />
          <path d="M102 20v54M80 47h44" />
        </g>
      </>
    );
  if (art === "cafe")
    return (
      <>
        <rect width="400" height="190" fill="#f3dcc0" />
        <g {...s}>
          <path d="M0 0h400v24H0z" fill={RED} />
          <path d="M0 24h50a25 14 0 0 1-50 0zM100 24h50a25 14 0 0 1-50 0zM200 24h50a25 14 0 0 1-50 0zM300 24h50a25 14 0 0 1-50 0z" fill={RED} />
          <path d="M50 24h50a25 14 0 0 1-50 0zM150 24h50a25 14 0 0 1-50 0zM250 24h50a25 14 0 0 1-50 0zM350 24h50a25 14 0 0 1-50 0z" fill={PAPER} />
          <path d="M150 74h100" />
          <path d="M160 74V56h16v18zM184 74V50h14v24zM208 74V58h20v16z" fill={INDIGO} />
        </g>
      </>
    );
  if (art === "party")
    return (
      <>
        <rect width="400" height="190" fill="#dcdff0" />
        <path d="M0 14c60 30 140 30 200 6 60 24 140 24 200-6" fill="none" stroke={INK} strokeWidth="2.5" />
        <g {...s}>
          <path d="M40 27l24 6-14 20zM100 35l24 0-12 22zM280 34l24 1-13 21zM340 32l22-6-8 24z" fill={RED} />
          <path d="M70 33l24 2-13 21zM160 32l22-6-8 24zM220 27l22 5-14 20zM310 35l24-3-10 22z" fill={SUN} />
        </g>
      </>
    );
  if (art === "station")
    return (
      <>
        <rect width="400" height="190" fill="#f6dfae" />
        {/* An iron roof, a train at the platform, and the suitcase it is all about. */}
        <g {...s}>
          <path d="M0 0h400v22l-50 20-50-20-50 20-50-20-50 20-50-20-50 20L0 22z" fill={GREEN} />
          <path d="M96 40v66M296 40v66" strokeWidth="6" />
          <path d="M0 72h400v84H0z" fill={RED} />
          <path d="M0 122h400v12H0z" fill={PAPER} />
          <path d="M14 84h52v30H14zM86 84h52v30H86zM262 84h52v30h-52zM334 84h52v30h-52z" fill="#cfe3ee" />
          <path d="M168 80h64v76h-64zM200 80v76" fill="#a83824" />
          <circle cx="200" cy="46" r="17" fill={PAPER} />
          <path d="M200 36v10l7 4" fill="none" strokeLinecap="round" />
          <path d="M0 156h400v34H0z" fill="#c9b48e" />
          <path d="M184 132v-10h32v10" fill="none" strokeWidth="4" />
          <rect x="172" y="132" width="56" height="46" rx="5" fill={INDIGO} />
          <path d="M186 132v46M214 132v46" />
        </g>
      </>
    );
  if (art === "school")
    return (
      <>
        <Sky time={time} />
        {/* The school behind its gate, with the clock every Japanese school has, and a cherry tree. */}
        <g {...s}>
          <path d="M70 190V74h96V48h68v26h96v116z" fill="#efe6d2" />
          <circle cx="200" cy="66" r="11" fill={PAPER} />
          <path d="M200 60v6l4 3" fill="none" />
          <path d="M84 90h66v18H84zM250 90h66v18h-66zM84 124h66v18H84zM250 124h66v18h-66z" fill="#a9c6d8" />
          <path d="M106 90v18M128 90v18M272 90v18M294 90v18M106 124v18M128 124v18M272 124v18M294 124v18" />
          <path d="M180 190v-54h40v54zM200 136v54" fill={INDIGO} />
          <path d="M16 190V96h14v94zM30 128 44 112" fill="#6d4630" />
          <path d="M-8 92c-6-22 10-36 24-34 6-18 34-18 40 0 18-2 24 20 12 32-8 12-26 10-32 4-12 10-36 10-44-2z" fill="#f2b8bd" />
          <path d="M366 190v-60h26v60z" fill="#b8b2a4" />
        </g>
        <g fill="#f2b8bd">
          <circle cx="92" cy="60" r="3" />
          <circle cx="120" cy="34" r="3" />
          <circle cx="74" cy="118" r="3" />
          <circle cx="262" cy="42" r="3" />
        </g>
      </>
    );
  if (art === "konbini")
    return (
      <>
        <rect width="400" height="190" fill="#1f2a4a" />
        {/* The one bright window on a dark street. */}
        <g {...s}>
          <path d="M22 36h356v154H22z" fill="#fff3c9" />
          <path d="M14 14h372v30H14z" fill={PAPER} />
          <path d="M14 24h372v7H14z" fill={GREEN} />
          <path d="M14 34h372v5H14z" fill={RED} />
          <path d="M34 62h110v76H34zM256 62h110v76H256z" fill="#dff0ea" />
          <path d="M34 88h110M34 114h110M256 88h110M256 114h110" />
          <path d="M42 88V72h9v16zM56 88V72h9v16zM92 88V68h12v20zM264 88V70h11v18zM306 88V72h9v16zM320 88V72h9v16z" fill={GREEN} />
          <path d="M72 88V74h14v14zM110 88V74h16v14zM282 88V74h16v14zM336 88V70h12v18zM264 114v-14h20v14zM42 114v-13h18v13z" fill={RED} />
          <path d="M68 114v-14h12v14zM88 114v-14h20v14zM292 114v-16h10v16zM310 114v-12h22v12z" fill={SUN} />
          <path d="M156 62h88v128h-88zM200 62v128" fill="#cfe3ee" />
        </g>
      </>
    );
  if (art === "hotel")
    return (
      <>
        <rect width="400" height="190" fill="#e9d3b4" />
        {/* The board of keys behind every small front desk, one key missing. */}
        <g {...s}>
          <path d="M0 0h400v18H0z" fill={RED} />
          <path d="M126 34h148v92H126z" fill="#a8643a" />
          <path d="M126 65h148M126 96h148M163 34v92M200 34v92M237 34v92" />
          <path d="M20 190V52a28 28 0 0 1 56 0v138zM48 24v166M20 96h56" fill={night ? SKY.night : "#cfe3ee"} />
          <path d="M330 118h34l12 30h-58zM347 118V70" fill={SUN} />
        </g>
        <g fill="none" stroke={SUN} strokeWidth="3" strokeLinecap="round">
          <path d="M144 44v12M181 44v12M218 44v12M255 44v12M144 75v12M181 75v12M255 75v12M144 106v12M218 106v12M255 106v12" />
        </g>
        <g fill={SUN} stroke={INK} strokeWidth="1.5">
          {[[144, 44], [181, 44], [218, 44], [255, 44], [144, 75], [181, 75], [255, 75], [144, 106], [218, 106], [255, 106]].map(([x, y]) => (
            <circle key={`${x}-${y}`} cx={x} cy={y} r="4.5" />
          ))}
        </g>
      </>
    );
  if (art === "home")
    return (
      <>
        <rect width="400" height="190" fill="#dfe8d8" />
        {/* A living room: the family photo everyone asks about, a lamp, a plant. */}
        <g {...s}>
          <path d="M0 150h400v40H0z" fill="#c98d62" />
          <path d="M14 24h78v72H14z" fill="#cfe3ee" />
          <path d="M53 24v72M14 60h78" />
          <path d="M8 18h26c0 34-6 56-20 82H8zM98 18H72c0 34 6 56 20 82h6z" fill={RED} />
          <path d="M164 30h72v58h-72z" fill={SUN} />
          <path d="M172 38h56v42h-56z" fill={PAPER} />
          <circle cx="190" cy="55" r="7" fill="#c98d62" />
          <path d="M177 80c0-12 6-17 13-17s13 5 13 17z" fill={GREEN} />
          <circle cx="212" cy="60" r="5.5" fill="#e9b48c" />
          <path d="M202 80c0-9 4-13 10-13s10 4 10 13z" fill={RED} />
          <path d="M316 60h44l12 34h-68zM338 94v56" fill={PAPER} />
          <path d="M150 168v-32a10 10 0 0 1 10-10h80a10 10 0 0 1 10 10v32z" fill={INDIGO} />
        </g>
      </>
    );
  if (art === "office")
    return (
      <>
        <rect width="400" height="190" fill="#e4e7f2" />
        {/* The coffee corner, where offices really happen: notes on the board, the city behind. */}
        <g {...s}>
          <path d="M14 20h112v84H14z" fill={SKY[time]} />
          <path d="M14 104V74h20V58h22v24h18V48h24v34h28v22z" fill="#a9b4cf" />
          <path d="M14 20h112v84H14zM70 20v84" fill="none" />
          <path d="M280 24h106v70H280z" fill={PAPER} />
          <path d="M290 34h26v20h-26z" fill={SUN} />
          <path d="M324 38h26v20h-26z" fill="#f2b8bd" />
          <path d="M296 64h26v20h-26z" fill="#a9d3bb" />
          <path d="M334 76l12-12 10 8 18-20" fill="none" stroke={RED} strokeWidth="3.5" strokeLinecap="round" />
          <circle cx="200" cy="38" r="17" fill={PAPER} />
          <path d="M200 28v10l8 3" fill="none" strokeLinecap="round" />
          <path d="M136 146h128v44H136z" fill="#a8643a" />
          <path d="M168 146V92h52v14h-24v26h24v14z" fill={INK} />
          <path d="M202 120h16v26h-16z" fill={PAPER} />
        </g>
        <circle cx="180" cy="104" r="4" fill={RED} />
      </>
    );
  if (art === "concert")
    return (
      <>
        <rect width="400" height="190" fill="#2a2350" />
        {/* The band far away, the lights, and everyone else's hands. */}
        <path d="M60 0 8 130h110zM340 0 282 130h110z" fill={SUN} opacity="0.35" />
        <path d="M200 0l-64 118h128z" fill="#e8a0a0" opacity="0.45" />
        <g {...s}>
          <path d="M44 0h32v14H44zM184 0h32v14h-32zM324 0h32v14h-32z" fill={PAPER} />
          <path d="M120 112h160v26H120z" fill="#6d4630" />
          <path d="M136 112V84h22v28zM242 112V84h22v28z" fill={INDIGO} />
          <circle cx="200" cy="64" r="9" fill="#c98d62" />
          <path d="M187 112c0-24 4-36 13-36s13 12 13 36z" fill={RED} />
          <path d="M178 96l38-10 4 8-38 10z" fill={SUN} />
          <circle cx="147" cy="98" r="6" fill={PAPER} />
          <circle cx="253" cy="98" r="6" fill={PAPER} />
        </g>
        <g fill={INK}>
          <circle cx="150" cy="176" r="16" />
          <circle cx="188" cy="182" r="15" />
          <circle cx="226" cy="176" r="16" />
          <circle cx="262" cy="184" r="15" />
        </g>
        <g strokeLinecap="round" strokeWidth="6">
          <path d="M168 168v-22" stroke="#f2b8bd" />
          <path d="M208 172v-26" stroke={SUN} />
          <path d="M246 170v-20" stroke="#8fd0c0" />
        </g>
        <g fill="none" stroke={PAPER} strokeWidth="2.5" strokeLinecap="round">
          <path d="M160 58V40l12-4v18M232 50V32l12-4v18" />
        </g>
        <g fill={PAPER}>
          <circle cx="156.5" cy="58" r="4" />
          <circle cx="168.5" cy="54" r="4" />
          <circle cx="228.5" cy="50" r="4" />
          <circle cx="240.5" cy="46" r="4" />
        </g>
      </>
    );
  if (art === "onsen")
    return (
      <>
        <Sky time={time} />
        {/* The bath outdoors: mountains, a bamboo fence, a stone lantern. */}
        <g {...s}>
          <path d="M-10 110 70 34l52 50 50-40 74 66z" fill="#8fb29c" />
          <path d="M200 110 300 24l110 86z" fill="#a9c6d8" />
          <path d="M273 47l27-23 30 23-15 9-15-8-14 8z" fill={PAPER} />
          <path d="M0 92h400v50H0z" fill="#d9b56b" />
          <path d="M20 92v50M40 92v50M60 92v50M80 92v50M100 92v50M120 92v50M140 92v50M160 92v50M180 92v50M200 92v50M220 92v50M240 92v50M260 92v50M280 92v50M300 92v50M320 92v50M340 92v50M360 92v50M380 92v50" strokeWidth="1.5" />
          <path d="M0 104h400M0 128h400" />
          <path d="M184 140v-22h32v22zM174 118l26-18 26 18zM190 124h20v10h-20z" fill="#b8b2a4" />
        </g>
      </>
    );
  if (art === "cinema")
    return (
      <>
        <rect width="400" height="190" fill="#3a1f33" />
        {/* Seen from the screen: the projector's beam, and the rows behind them. */}
        <path d="M194 26-30 190h460L206 26z" fill="#f7e3a6" opacity="0.22" />
        <g {...s}>
          <path d="M0 0h34c4 40-4 80-20 112H0zM400 0h-34c-4 40 4 80 20 112h14z" fill={RED} />
          <path d="M170 12h60v26h-60z" fill="#6d4630" />
          <circle cx="200" cy="25" r="8" fill={SUN} />
          {[62, 108, 154, 200, 246, 292, 338].map((x) => (
            <path key={x} d={`M${x - 19} 104V84a10 10 0 0 1 10-10h18a10 10 0 0 1 10 10v20z`} fill="#8e2f2a" />
          ))}
          <circle cx="62" cy="68" r="12" fill={INK} />
          <circle cx="338" cy="68" r="12" fill={INK} />
          {[38, 92, 146, 200, 254, 308, 362].map((x) => (
            <path key={x} d={`M${x - 23} 150v-28a12 12 0 0 1 12-12h22a12 12 0 0 1 12 12v28z`} fill={RED} />
          ))}
        </g>
      </>
    );
  return (
    <>
      <Sky time={time} />
      <g {...s} fill={night ? "#3a4570" : "#e6b98f"}>
        <path d="M0 190v-78h44V84h52v106zM304 190V96h44v28h52v66z" />
        <path d="M96 190v-40h208v40z" />
      </g>
      <g fill={night ? SUN : PAPER} stroke={INK} strokeWidth="2">
        <path d="M12 126h14v16H12zM58 100h14v16H58zM320 110h14v16h-14zM370 138h14v16h-14z" />
      </g>
    </>
  );
}

/** What stands in front of the people: the counter, the table. */
function Front({ art }: { art: SceneArtName }) {
  if (art === "konbini")
    return (
      <g stroke={INK} strokeWidth="2.5" strokeLinejoin="round">
        <rect x="-4" y="164" width="408" height="34" fill={PAPER} />
        <path d="M-4 174h408" stroke={GREEN} strokeWidth="6" />
        <path d="M184 164v-15a16 9 0 0 1 32 0v15z" fill="#d98a4e" />
      </g>
    );
  if (art === "hotel")
    return (
      <g stroke={INK} strokeWidth="2.5" strokeLinejoin="round">
        <rect x="-4" y="164" width="408" height="34" fill="#6d4630" />
        <path d="M184 164a16 16 0 0 1 32 0z" fill={SUN} />
        <path d="M178 164h44M200 148v-5" strokeLinecap="round" />
      </g>
    );
  if (art === "onsen") // up to the chin in hot water, so nobody needs to ask
    return (
      <g stroke={INK} strokeWidth="2.5" strokeLinejoin="round">
        <path d="M-4 146q25-7 50 0t50 0 50 0 50 0 50 0 50 0 50 0 60 0v50H-4z" fill="#8fd0c0" />
        <path d="M30 164h40M130 172h54M250 162h36M330 174h40" stroke={PAPER} strokeLinecap="round" />
        <path d="M-6 192c-4-16 24-22 34-10 10-10 34-6 34 10zM336 192c0-14 24-20 34-9 12-8 34-2 34 11z" fill="#9a958a" />
        <path d="M176 134c-9-10 9-14 0-26M200 128c-9-10 9-14 0-26M224 134c-9-10 9-14 0-26" fill="none" stroke={PAPER} strokeWidth="4" strokeLinecap="round" />
      </g>
    );
  if (art === "cinema")
    return (
      <g stroke={INK} strokeWidth="2.5" strokeLinejoin="round">
        <path d="M180 150a9 9 0 0 1 8-13 10 10 0 0 1 14-5 10 10 0 0 1 13 8 8 8 0 0 1 5 10z" fill="#fbe7a8" />
        <path d="M176 150h48l-6 44h-36z" fill={PAPER} />
        <path d="M188 150l3 44M200 150v44M212 150l-3 44" stroke={RED} strokeWidth="6" />
        <path d="M176 150h48l-6 44h-36z" fill="none" />
      </g>
    );
  if (art !== "cafe" && art !== "party") return null;
  return (
    <g stroke={INK} strokeWidth="2.5" strokeLinejoin="round">
      <rect x="-4" y="168" width="408" height="30" fill={art === "cafe" ? "#a8643a" : PAPER} />
      <path d="M186 146h28l-3 22h-22z" fill={PAPER} />
      <path d="M214 150c10 0 10 12-2 12" fill="none" />
      <path d="M194 138c-4-5 4-7 0-13M206 138c-4-5 4-7 0-13" fill="none" strokeLinecap="round" />
    </g>
  );
}

/** Whoever opens the scene stays on the left, in the picture and in the text. */
const isRight = (lines: SceneLine[], speaker: string) => speaker !== lines[0].speaker;

/** Who is in the picture: the two people of the moment (`time` separates moments). */
function pair(lines: SceneLine[], at: number): string[] {
  const time = lines[at].time;
  let here = [...new Set(lines.filter((l) => l.time === time).map((l) => l.speaker))];
  if (here.length > 2) {
    // The one who talks and the last one who did.
    const other = [...lines.slice(0, at).reverse(), ...lines.slice(at)].find((l) => l.time === time && l.speaker !== lines[at].speaker)!;
    here = [lines[at].speaker, other.speaker];
  }
  return here.sort((a, b) => Number(isRight(lines, a)) - Number(isRight(lines, b)));
}

export const pictureAt = (scene: Pick<SceneInfo, "art" | "lines">, at: number): Picture => ({
  art: scene.art, time: scene.lines[at].time, who: pair(scene.lines, at), speaker: scene.lines[at].speaker,
});

/** One picture. `talking` moves the speaker's mouth. */
export function SceneArt({ picture, talking = false }: { picture: Picture; talking?: boolean }) {
  const { art, time, who, speaker, mood } = picture;
  const [left, right] = who;
  const face = (name: string) => (speaker === name ? mood ?? undefined : undefined);
  return (
    <svg className="scene-art" viewBox="0 0 400 190" role="img" aria-label={`${left}${right ? ` and ${right}` : ""}${time ? `, ${time === "night" ? "at night" : `in the ${time}`}` : ""}`}>
      <Backdrop art={art} time={time ?? "afternoon"} />
      <g transform="translate(58 46) scale(1.2)">
        <Person name={left} talking={talking && speaker === left} mood={face(left)} />
      </g>
      {right && (
        <g transform="translate(222 46) scale(1.2)">
          <Person name={right} talking={talking && speaker === right} mood={face(right)} flip />
        </g>
      )}
      <Front art={art} />
    </svg>
  );
}

/** The hint on a phrase card: who says it, how they feel, and in the bubble what it is about. */
export function CardArt({ picture }: { picture: CardPicture }) {
  const { art, time, who, mood, shows } = picture;
  const [speaker, other] = who;
  const box = other ? { x: 128, w: 144, h: shows.length > 1 ? 74 : 84 } : { x: 158, w: 214, h: 108 };
  const size = other ? (shows.length > 1 ? 58 : 66) : 84;
  const gap = (box.w - size * shows.length) / (shows.length + 1);
  const words = shows.map((s) => s.replace(/-/g, " ")).join(", ");
  return (
    <svg className="scene-art card-art" viewBox="0 0 400 200" role="img" aria-label={`${who.join(" and ")}. In the bubble: ${words}`}>
      <g transform="scale(1.053)">
        <Backdrop art={art} time={time ?? "afternoon"} />
      </g>
      <rect width="400" height="200" fill={PAPER} opacity="0.35" />
      <g transform="translate(6 54) scale(1.24)">
        <Person name={speaker} mood={mood} />
      </g>
      {other && (
        <g transform="translate(270 54) scale(1.24)">
          <Person name={other} flip />
        </g>
      )}
      <g transform="translate(0 12)">
        <path
          d={`M${box.x + 14} 0h${box.w - 28}a14 14 0 0 1 14 14v${box.h - 28}a14 14 0 0 1-14 14h${-(box.w - 62)}l-32 20 8-20h-4a14 14 0 0 1-14-14V14a14 14 0 0 1 14-14z`}
          fill={PAPER} stroke={INK} strokeWidth="3" strokeLinejoin="round"
        />
        {shows.map((s, i) => (
          <image key={s} href={`/pics/${s}.svg`} x={box.x + gap + i * (size + gap)} y={(box.h - size) / 2} width={size} height={size} />
        ))}
      </g>
    </svg>
  );
}

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

/** Listen first: the scene plays and each line appears as it is said. The English is
 * there for every line, but only when asked for. */
export function SceneCard({
  scene,
  lang,
  onHeard,
  onAsk,
  onHelp,
  renderLine,
}: {
  scene: SceneInfo;
  lang: string;
  onHeard: () => void;
  onAsk: (term: string) => void; // a new word they needed explained
  onHelp: (line: number) => void; // a line, or a word in it, they needed explained
  renderLine: (line: SceneLine) => ReactNode;
}) {
  const [at, setAt] = useState<number | null>(null); // the line being played
  const [seen, setSeen] = useState(scene.read ? scene.lines.length : 0); // how many lines are on the page
  const [heard, setHeard] = useState(false);
  const [asked, setAsked] = useState<Set<string>>(new Set()); // words tapped, as "line:part"
  const [english, setEnglish] = useState<Set<number>>(new Set());
  const run = useRef(0); // the newest playing wins; leaving the card ends it
  const nowRef = useRef<HTMLLIElement>(null);
  const all = scene.lines.length;

  useEffect(
    () => () => {
      run.current += 1;
      stopAudio();
    },
    [],
  );
  useEffect(() => {
    nowRef.current?.scrollIntoView({ block: "nearest" });
  }, [at]);

  async function playAll() {
    const mine = ++run.current;
    for (let i = 0; i < all; i++) {
      setAt(i);
      if (!scene.listen) setSeen((n) => Math.max(n, i + 1));
      const heard = await playThrough(lang, scene.lines[i].text ?? "", { voice: scene.lines[i].voice, fast: scene.lines[i].fast });
      if (run.current !== mine) return;
      await wait(heard ? 350 : 1500); // without sound, leave time to read
      if (run.current !== mine) return;
    }
    setAt(null);
    setHeard(true);
    onHeard();
  }

  function stop() {
    run.current += 1;
    stopAudio();
    setAt(null);
  }

  function readInstead() {
    stop();
    setSeen(all);
    onHeard();
  }

  return (
    <div className="scene">
      <h3>{scene.title}</h3>
      <SceneArt picture={pictureAt(scene, at ?? Math.max(0, seen - 1))} talking={at !== null} />
      <p>{scene.read ? scene.natural ? "Now read it. Tap a marked word to see what it does." : "Now read it. Tap a marked word if you don't know it." : scene.setting}</p>
      {scene.listen && !heard && seen === 0 && <p className="dim">Listen first. The text comes later.</p>}
      {scene.glossed.map((g) => (
        <p key={g.text} className="scene-gloss">
          <b lang={lang}>{g.text}</b> {g.en}
        </p>
      ))}
      {seen > 0 && (
        <ol className="scene-lines">
          {scene.lines.slice(0, seen).map((l, i) => (
            <li key={i} ref={i === at ? nowRef : undefined} className={`${isRight(scene.lines, l.speaker) ? "right" : ""}${i === at ? " now" : ""}`}>
              <span className="speaker">{l.speaker}</span>
              <div className="bubble">
                <div className="bubble-row">
                  {l.parts ? (
                    <span className="read-line" lang={lang}>
                      {l.parts.map((p, k) =>
                        p.en ? (
                          <button
                            key={k}
                            className="tap-word"
                            aria-expanded={asked.has(`${i}:${k}`)}
                            onClick={() => {
                              setAsked(new Set(asked).add(`${i}:${k}`));
                              onHelp(i);
                              if (p.term) onAsk(p.term);
                              // A small word says little by itself: hear it in its line.
                              play(lang, scene.natural ? l.text ?? "" : p.t, { voice: l.voice, fast: l.fast });
                            }}
                          >
                            {p.t}
                          </button>
                        ) : (
                          <span key={k}>{p.t}</span>
                        ),
                      )}
                    </span>
                  ) : (
                    renderLine(l)
                  )}
                  <span className="bubble-tools">
                    {at === null && (
                      <button className="icon-btn" aria-label={`Hear ${l.speaker} again`} onClick={() => play(lang, l.text ?? "", { voice: l.voice, fast: l.fast })}>
                        <Icon name="sound" size={18} />
                      </button>
                    )}
                    {!english.has(i) && (
                      <button className="linklike small" onClick={() => {
                        onHelp(i);
                        setEnglish(new Set(english).add(i));
                      }}>
                        meaning
                      </button>
                    )}
                  </span>
                </div>
                {l.parts?.map((p, k) =>
                  asked.has(`${i}:${k}`) ? (
                    <div key={k} className="scene-gloss" role="status">
                      <b lang={lang}>{p.t}</b> {p.en}
                    </div>
                  ) : null,
                )}
                {english.has(i) && <div className="dim">{l.en}</div>}
              </div>
            </li>
          ))}
        </ol>
      )}
      {at !== null ? (
        <button className="scene-play" onClick={stop}>
          Stop
        </button>
      ) : (
        <button className={`scene-play${seen < all && !heard ? " primary" : ""}`} onClick={playAll}>
          <Icon name="sound" size={22} />
          {seen === 0 && !heard ? "Play the scene" : heard ? "Play it again" : seen < all ? "Play from the start" : "Play it again"}
        </button>
      )}
      {seen < all && at === null && (
        <button className="linklike scene-read" onClick={readInstead}>
          {heard ? "Show the text" : "Read it without sound"}
        </button>
      )}
    </div>
  );
}
