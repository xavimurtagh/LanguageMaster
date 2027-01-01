import type { SoundCard, SoundWord, Voice } from "@/lib/types";

export type Question = { text: string; other: string; answer: SoundWord; options: [SoundWord, SoundWord]; voice: Voice };

function shuffled<T>(items: T[]): T[] {
  const out = [...items];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

/** Six times "which one did you hear?", half of them the sound itself. Only the first pair is asked as a
 * word alone: of the others, the voices make the two words alike unless they stand in a sentence (docs/SOUNDS.md). */
export function questions(card: SoundCard): Question[] {
  const rolled = shuffled([0, 0, 0, 1, 1, 1]);
  const voices: Voice[] = ["f", "m", "f", "m", "m", "f"];
  return rolled.map((which, n) => {
    const pair = card.pairs[n < 2 ? 0 : 1 + (n % 2)] ?? card.pairs[0];
    const frame = n < 2 || !card.frames.length ? "{}" : card.frames[n < 4 ? 0 : card.frames.length - 1];
    const say = (w: SoundWord) => frame.replace("{}", w.text);
    return { text: say(pair[which]), other: say(pair[1 - which]), answer: pair[which], options: [pair[1], pair[0]], voice: voices[n] };
  });
}

/** What this browser remembers of a sound: the step they are on, and the days they practised. */
export type Kept = { step: number; days: string[] };

const key = (id: string) => `lm_sound_${id}`;

export function kept(id: string): Kept {
  try {
    const k = JSON.parse(localStorage.getItem(key(id)) ?? "null");
    if (Number.isInteger(k?.step) && k.step >= 0 && Array.isArray(k.days)) return k;
  } catch {} // private mode, or something else wrote there: start afresh
  return { step: 0, days: [] };
}

export function keep(id: string, k: Kept): void {
  try {
    localStorage.setItem(key(id), JSON.stringify(k));
  } catch {}
}

/** Today as the learner's own clock has it. */
export const today = (): string => new Date().toLocaleDateString("sv"); // 2027-01-31
