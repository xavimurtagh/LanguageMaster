"use client";

// Short, soft answer sounds, made in the browser (no files to download).
// On by default; one switch in the lesson turns them off, remembered here.

const KEY = "lm_sound";
let ctx: AudioContext | null = null;

export function soundOn(): boolean {
  try {
    return localStorage.getItem(KEY) !== "0";
  } catch {
    return true;
  }
}

export function setSoundOn(on: boolean): void {
  try {
    localStorage.setItem(KEY, on ? "1" : "0");
  } catch {
    // Storage off: the choice lasts for this page only.
  }
}

function note(at: number, freq: number, length: number, type: OscillatorType, volume: number): void {
  if (!ctx) return;
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.type = type;
  osc.frequency.value = freq;
  // A quick rise and an exponential fall: a soft "tock", never a beep.
  gain.gain.setValueAtTime(0.0001, at);
  gain.gain.exponentialRampToValueAtTime(volume, at + 0.012);
  gain.gain.exponentialRampToValueAtTime(0.0001, at + length);
  osc.connect(gain).connect(ctx.destination);
  osc.start(at);
  osc.stop(at + length + 0.02);
}

/** The sound for a verdict, if sounds are on and the browser can make them. */
export function chime(kind: "right" | "almost" | "wrong"): void {
  if (!soundOn() || typeof window === "undefined" || !("AudioContext" in window)) return;
  try {
    ctx ??= new AudioContext();
    if (ctx.state === "suspended") void ctx.resume();
    const t = ctx.currentTime + 0.01;
    if (kind === "right") {
      note(t, 659, 0.12, "sine", 0.12);
      note(t + 0.08, 988, 0.16, "sine", 0.1);
    } else if (kind === "almost") {
      note(t, 587, 0.18, "sine", 0.1);
    } else {
      note(t, 196, 0.2, "triangle", 0.12);
    }
  } catch {
    // No audio device, or blocked: the sheet still says it in words.
  }
}
