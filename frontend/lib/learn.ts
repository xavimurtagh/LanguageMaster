import { BACKEND_URL } from "@/lib/config";
import { type CourseCode, coursePath } from "@/lib/course";

/** Course audio is cached on the server and in the browser, so the same URL
 * for the same sentence matters: always build it here. */
export function audioUrl(lang: string, text: string, slow = false): string {
  const params = new URLSearchParams({ lang, text });
  if (slow) params.set("slow", "true");
  return `${BACKEND_URL}/api/audio?${params}`;
}

let current: HTMLAudioElement | null = null;

export function play(lang: string, text: string, slow = false): void {
  current?.pause();
  current = new Audio(audioUrl(lang, text, slow));
  current.play().catch(() => undefined); // autoplay blocked until the first tap: fine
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
