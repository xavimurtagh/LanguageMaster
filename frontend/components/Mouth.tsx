/** A mouth from the side, looking left: the tip of the tongue just behind the top teeth. While a word is
 * heard it moves: one tap for a quick r, a flutter for rr. */
export default function Mouth({ label, move }: { label: string; move: "tap" | "flutter" | null }) {
  return (
    <svg className="mouth" viewBox="0 0 260 210" role="img" aria-label={label}>
      <path className="mouth-face" d="M70 4C62 26 50 44 34 60c-5 6-2 11 6 12l10 2c1 6-1 10-8 13-9 4-10 11-1 14l14 3-14 4c-8 4-7 12 2 15l8 4c1 8-2 12-2 20 0 20 16 28 40 28h40l20 31h109V4z" />
      <path className="mouth-inside" d="M56 103c8-3 14-5 20-13 8-12 26-22 54-22 44 0 72 22 74 62v76h-40c2-20-6-34-24-40-26-6-56-6-72-18-8-8-10-28-12-45z" />
      <path className="mouth-tooth" d="M58 78l15 3-3 21c-1 4-5 4-6 0z" />
      <path className="mouth-tooth" d="M60 131l13-4-2-13c-1-4-6-4-7 0z" />
      <path className="mouth-tongue" d="M166 202c4-20-6-34-24-40-22-5-46-5-58-14-6-6-4-14 4-16 26-4 54-22 78-10 20 10 26 34 26 80z" />
      <path className={`mouth-tip${move ? ` ${move}` : ""}`} d="M104 146c-16 2-26-4-26-16 0-14 4-26 10-35 3-4 8-2 7 3-3 13 0 24 16 30z" />
      <path className="mouth-air" d="M150 92h-34M138 106h-26" />
      <circle className="mouth-spot" cx="88" cy="88" r="15" />
    </svg>
  );
}
