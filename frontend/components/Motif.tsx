import type { ReactNode } from "react";

/** One small drawing per unit, 24 by 24: what waits behind the shutters of a finished
 * house, and the picture in a station's stamp. Lines take the colour of their surroundings. */
const DRAWINGS = {
  hello: <><path d="M3 5h18v11H11l-5 4v-4H3z" /><path d="M8 9.5c2.2 2.6 5.8 2.6 8 0" /></>,
  globe: <><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3c-5 5-5 13 0 18M12 3c5 5 5 13 0 18" /></>,
  face: <><circle cx="12" cy="12" r="9" /><path d="M8 14c2 3 6 3 8 0M9 9v.5M15 9v.5" /></>,
  family: <><circle cx="7" cy="7" r="3" /><circle cx="17" cy="7" r="3" /><circle cx="12" cy="14" r="2.3" /><path d="M2 20c0-5 2-7 5-7M22 20c0-5-2-7-5-7M8 21c0-3 2-4 4-4s4 1 4 4" /></>,
  cup: <><path d="M4 9h13v6a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5zM17 10h2a2 2 0 0 1 0 5h-2" /><path d="M8 6V4M13 6V3" /></>,
  clock: <><circle cx="12" cy="12" r="9" /><path d="M12 6v6l4 3" /></>,
  sun: <><circle cx="12" cy="12" r="4.5" /><path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2" /></>,
  pin: <><path d="M12 22C7 16 5 13 5 9.5a7 7 0 0 1 14 0C19 13 17 16 12 22z" /><circle cx="12" cy="9.5" r="2.5" /></>,
  heart: <path d="M12 20C5 15 3 12 3 8.5a4.5 4.5 0 0 1 9-1 4.5 4.5 0 0 1 9 1C21 12 19 15 12 20z" />,
  bag: <><path d="M5 8h14l1.5 13h-17z" /><path d="M8.5 11V7a3.5 3.5 0 0 1 7 0v4" /></>,
  calendar: <><path d="M3 5h18v16H3zM3 10h18M8 2v5M16 2v5" /><path d="M8 15l3 3 5-5" /></>,
  alarm: <><circle cx="12" cy="13" r="7.5" /><path d="M12 9v4l3 1M3 6l3-3M21 6l-3-3M7 19l-2 3M17 19l2 3" /></>,
  moon: <><path d="M14 3a9 9 0 1 0 7 13A9 9 0 0 1 14 3z" /><path d="M19 4v3M17.5 5.5h3" /></>,
  ball: <><circle cx="12" cy="12" r="9" /><path d="M12 8l4 3-1.5 4.5h-5L8 11zM12 8V3M16 11l5-1M14.5 15.5l3 4M9.5 15.5l-3 4M8 11l-5-1" /></>,
  kite: <><path d="M14 2l6 7-9 7-3-8z" /><path d="M8 8l12 1M14 2l-3 14c-1 4-4 1-5 3s-2 2-3 1" /></>,
  plaster: <><path d="M3 15L15 3l6 6L9 21z" /><path d="M8 10l6 6M10 8l6 6M12 11.5v1" /></>,
  suitcase: <><path d="M3 8h18v12H3zM9 8V4h6v4" /><path d="M7.5 8v12M16.5 8v12" /></>,
  music: <><circle cx="7" cy="18" r="3" /><circle cx="18" cy="16" r="3" /><path d="M10 18V5l11-2v13M10 9l11-2" /></>,
  gift: <><path d="M4 11h16v10H4zM3 7h18v4H3zM12 7v14" /><path d="M12 7C7 7 6 2 9 2.5S12 7 12 7s0-4 3-4.5S17 7 12 7z" /></>,
  yen: <><circle cx="12" cy="12" r="9" /><path d="M8 6.5l4 5 4-5M12 11.5V18M8.5 12.5h7M8.5 15h7" /></>,
  rice: <><path d="M3 12h18c0 5-3 8-6 8H9c-3 0-6-3-6-8z" /><path d="M5 12c1-5 13-5 14 0M14 7l6-5M17 8l5-4" /></>,
  onigiri: <><path d="M12 3c2 0 9 11 9 14s-2 4-4 4H7c-2 0-4-1-4-4S10 3 12 3z" /><path d="M8.5 21v-6h7v6" /></>,
  hourglass: <><path d="M5 3h14M5 21h14M7 3c0 5 3 7 5 9 2-2 5-4 5-9M7 21c0-5 3-7 5-9 2 2 5 4 5 9" /><path d="M9.5 18h5" /></>,
  camera: <><path d="M3 7h5l2-3h4l2 3h5v13H3z" /><circle cx="12" cy="13" r="4" /></>,
  friends: <><path d="M2 3h13v8H8l-3 3v-3H2z" /><path d="M18 9h4v8h-3v3l-3-3H9v-3" /></>,
  mountain: <><path d="M2 20L10 5h4l8 15z" /><path d="M7.5 10l2.5 2 2-2 2 2 2.5-2" /></>,
  door: <><path d="M5 21V3h11v18M2 21h20" /><path d="M16 5l4 2v14M12.5 12v.5" /></>,
  scales: <><path d="M12 3v18M7 21h10M4 6h16" /><path d="M4 6l-2.5 7h5zM20 6l-2.5 7h5z" /></>,
  book: <path d="M12 6C10 4.5 7 4 3 4v14c4 0 7 .5 9 2 2-1.5 5-2 9-2V4c-4 0-7 .5-9 2zM12 6v14" />,
} satisfies Record<string, ReactNode>;

type Drawing = keyof typeof DRAWINGS;

/** In unit order. */
const UNITS: Record<string, Drawing[]> = {
  es: ["hello", "globe", "face", "family", "cup", "clock", "sun", "pin", "heart", "bag", "calendar", "alarm", "moon", "ball", "kite", "plaster", "suitcase", "music", "friends", "camera", "gift", "door"],
  ja: ["hello", "globe", "gift", "yen", "rice", "pin", "heart", "bag", "onigiri", "hourglass", "camera", "friends", "mountain", "scales"],
};

export function motifOf(lang: string, order: number): Drawing {
  return UNITS[lang]?.[order - 1] ?? "book";
}

/** For inside another drawing: `x`, `y` is its top left corner, `size` its side. */
export function Motif({ name, x = 0, y = 0, size = 24 }: { name: Drawing; x?: number; y?: number; size?: number }) {
  return (
    <g
      transform={`translate(${x} ${y}) scale(${size / 24})`}
      fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round"
    >
      {DRAWINGS[name]}
    </g>
  );
}
