import { BACKEND_URL } from "@/lib/config";
import { type CourseCode, coursePath } from "@/lib/course";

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
}

function knownVariant(lang: string): string | null {
  try {
    return localStorage.getItem(variantKey(lang));
  } catch {
    return null;
  }
}

/** Course audio is cached on the server and in the browser, so the same URL
 * for the same sentence matters: always build it here. The variant is part of
 * it, so switching accent never plays the old one from the browser's cache. */
export function audioUrl(lang: string, text: string, slow = false, variant?: string): string {
  const params = new URLSearchParams({ lang, text });
  if (slow) params.set("slow", "true");
  const v = variant ?? knownVariant(lang);
  if (v) params.set("variant", v);
  return `${BACKEND_URL}/api/audio?${params}`;
}

let current: HTMLAudioElement | null = null;

/** `variant` only to play another accent than the learner's (the sample in the picker). */
export function play(lang: string, text: string, slow = false, variant?: string): void {
  current?.pause();
  current = new Audio(audioUrl(lang, text, slow, variant));
  current.play().catch(() => undefined); // autoplay blocked until the first tap: fine
}

/** Like play, but says when it's over. Resolves true if it was heard to the end, false if
 * it couldn't play or something else took over. */
export function playThrough(lang: string, text: string): Promise<boolean> {
  current?.pause();
  const audio = new Audio(audioUrl(lang, text));
  current = audio;
  return new Promise((resolve) => {
    audio.onended = () => resolve(true);
    audio.onerror = () => resolve(false);
    audio.onpause = () => !audio.ended && resolve(false);
    audio.play().catch(() => resolve(false));
  });
}

export function stopAudio(): void {
  current?.pause();
  current = null;
}

export function lessonHref(
  lang: CourseCode,
  r: { type: "kana"; id: string } | { type: "unit"; id: string; lesson: string },
): string {
  const q = r.type === "kana" ? `kana=${encodeURIComponent(r.id)}` : `unit=${encodeURIComponent(r.id)}&lesson=${encodeURIComponent(r.lesson)}`;
  return coursePath(lang, `/learn?${q}`);
}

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
