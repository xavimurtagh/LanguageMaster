import { BACKEND_URL } from "@/lib/config";
import { type CourseCode, coursePath } from "@/lib/course";
import { anySaved, savedSound } from "@/lib/offline";
import { type Heard, voice as player } from "@/lib/player";
import { soundOn } from "@/lib/sfx";
import type { ReviewCard, Voice } from "@/lib/types";

const variantKey = (lang: string) => `lm_variant_${lang}`;

/** The learner's variant of `lang` as the server last told us (course, lesson or
 * setting), kept so every audio address carries the right accent. */
export function rememberVariant(lang: string, variant: string | null | undefined): void {
  try {
    if (variant) localStorage.setItem(variantKey(lang), variant);
    else localStorage.removeItem(variantKey(lang));
  } catch {
    // Storage off (private mode): the server falls back to the learner's own variant.
  }
  showVariant(variant);
}

/** Tells the styles which Spanish it is: Spain's look has tiles, Latin America's cut paper. */
export function showVariant(variant: string | null | undefined): void {
  if (variant) document.documentElement.dataset.variant = variant;
  else delete document.documentElement.dataset.variant;
}

export function knownVariant(lang: string): string | null {
  try {
    return localStorage.getItem(variantKey(lang));
  } catch {
    return null;
  }
}

const voiceKey = (lang: string) => `lm_voice_${lang}`;

/** The voice picked for a course in this browser; null: the course's own. */
export function pickedVoice(lang: string): Voice | null {
  try {
    const v = localStorage.getItem(voiceKey(lang));
    return v === "f" || v === "m" ? v : null;
  } catch {
    return null;
  }
}

export function pickVoice(lang: string, voice: Voice): void {
  try {
    localStorage.setItem(voiceKey(lang), voice);
  } catch {} // private mode: the course's own voice
}

/** `fast`: natural speed, not a beginner's. `voice`: the person who says it. `by`: who reads it, unless the learner has picked a voice to copy. */
type Said = { slow?: boolean; fast?: boolean; variant?: string; voice?: Voice; by?: Voice };

/** Course audio is cached on the server and in the browser, so the same URL
 * for the same sentence matters: always build it here. Variant and voice are part of
 * it, so switching never plays the old one from the browser's cache. */
export function audioUrl(lang: string, text: string, { slow, fast, variant, voice, by }: Said = {}): string {
  const params = new URLSearchParams({ lang, text: text.replace(/〜/g, "") });
  if (slow) params.set("slow", "true");
  if (fast) params.set("fast", "true");
  const v = variant ?? knownVariant(lang);
  if (v) params.set("variant", v);
  const who = voice ?? pickedVoice(lang) ?? by;
  if (who) params.set("voice", who);
  return `${BACKEND_URL}/api/audio?${params}`;
}

const SLOW = 0.7; // how fast the slow button speaks, as in course/api.py
let turn = 0; // goes up whenever a sound starts or is stopped

/** `variant` and `voice` only to play another accent or person than the learner's own. */
export function play(lang: string, text: string, how: Said = {}): void {
  void playThrough(lang, text, how);
}

/** Like play, but says when it's over. Resolves true if it was heard to the end, false if
 * it couldn't play (a browser allows no sound before the first tap) or something else took over. */
export async function playThrough(lang: string, text: string, how: Said = {}): Promise<boolean> {
  const url = audioUrl(lang, text, how);
  if (!anySaved()) return (await playUrl(url)) === "heard";
  const mine = ++turn;
  player.stop();
  // Saved for when there is no connection: then it is used always, as it comes at once.
  const { slow, fast = false, variant, voice, by } = how;
  const saved = await savedSound(
    lang, variant ?? knownVariant(lang), text.replace(/〜/g, "").trim(), voice ?? pickedVoice(lang) ?? by ?? null, fast,
  );
  if (turn !== mine) return false;
  if (!saved) return (await playUrl(url)) === "heard";
  const speed = slow ? SLOW : fast ? Math.max(1, saved.speed) : saved.speed;
  const heard = await player.play(saved.url, speed / saved.speed);
  URL.revokeObjectURL(saved.url);
  return heard === "heard";
}

/** Any sound in place of the one that is playing, such as the learner's own recording, and how it ended. */
export function playUrl(url: string): Promise<Heard> {
  turn++;
  return player.play(url);
}

/** Minutes east of UTC, so the server's "today" is the learner's. */
export const timeZone = (): number => -new Date().getTimezoneOffset() || 0;

/** A file from the learner's own Anki deck: its picture or its sound. */
export function deckFile(name: string): string {
  return `${BACKEND_URL}/api/anki/media/${name}`;
}

/** The front of a review card: the deck's own sound if it has one, otherwise our voice. */
export async function playCard(lang: string, card: ReviewCard): Promise<void> {
  if (card.phrase) return play(lang, card.phrase.line.text, { voice: card.phrase.voice });
  if (card.sound) {
    turn++;
    // A sound this browser can't play (some decks have odd ones) shouldn't leave the card silent.
    if ((await player.play(deckFile(card.sound))) !== "broken") return;
  }
  play(lang, card.term, { voice: card.picture?.voice });
}

/** Sound that comes by itself, not from a tap: only while the lesson's sound is on. */
export function autoPlay(lang: string, text: string, how: Said = {}): void {
  if (soundOn()) play(lang, text, how);
}

type Line = { text: string; voice?: Voice; by?: Voice };
let round = 0; // the last set of lines begun

/** Several lines one after the other; stops when anything else plays. `onLine` hears which one is being said,
 * and -1 once it's over or was stopped (unless it was begun again). */
export async function playAll(lang: string, lines: Line[], onLine?: (i: number) => void): Promise<void> {
  const me = ++round;
  for (const [i, l] of lines.entries()) {
    onLine?.(i);
    if (!(await playThrough(lang, l.text, { voice: l.voice, by: l.by }))) break;
    const mine = turn;
    await new Promise((r) => setTimeout(r, 350));
    if (turn !== mine) break;
  }
  if (me === round) onLine?.(-1);
}

/** The same without a tap: only while the lesson's sound is on. */
export async function autoPlayAll(lang: string, lines: Line[], onLine?: (i: number) => void): Promise<void> {
  if (soundOn()) await playAll(lang, lines, onLine);
}

export function stopAudio(): void {
  turn++;
  player.stop();
}

export function lessonHref(
  lang: CourseCode,
  r: { type: "kana"; id: string } | { type: "unit"; id: string; lesson: string },
): string {
  const q = r.type === "kana" ? `kana=${encodeURIComponent(r.id)}` : `unit=${encodeURIComponent(r.id)}&lesson=${encodeURIComponent(r.lesson)}`;
  return coursePath(lang, `/learn?${q}`);
}

export const thenHref = (lang: CourseCode, unit: string): string => coursePath(lang, `/learn?then=${encodeURIComponent(unit)}`);

/** Tiny, safe markdown for grammar notes: **bold** and *italic* only. */
export function inlineMarkdown(text: string): { t: string; b?: boolean; i?: boolean }[] {
  const out: { t: string; b?: boolean; i?: boolean }[] = [];
  const re = /\*\*(.+?)\*\*|\*(.+?)\*/g;
  let last = 0;
  let m: RegExpExecArray | null;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push({ t: text.slice(last, m.index) });
    if (m[1] !== undefined) out.push({ t: m[1], b: true });
    else out.push({ t: m[2], i: true });
    last = re.lastIndex;
  }
  if (last < text.length) out.push({ t: text.slice(last) });
  return out;
}
