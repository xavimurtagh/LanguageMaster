"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { stopAudio } from "@/lib/learn";

const QUIET = 0.012; // loudness (0 to 1) below which nobody is speaking
const PAUSE_MS = 1400; // this long without speech after some: they've finished
const LONGEST_MS = 15000;
const LOOK_MS = 50;
const A_WORD = { ms: 600, said: 1500 }; // held for less than this, nothing can have been said yet
const TYPES = ["audio/webm", "audio/mp4"]; // iPhones record webm only from iOS 18.4

type Ear = { spoke: () => boolean; close: () => void };

/** Listens along with a recording. Calls `done` when someone has spoken and then stopped, or when it has gone on too long. */
function listenAlong(stream: MediaStream, pause: number, done: () => void): Ear {
  let timer: ReturnType<typeof setInterval> | undefined;
  let audio: AudioContext | undefined;
  const from = Date.now();
  const longest = pause > PAUSE_MS ? 2 * LONGEST_MS : LONGEST_MS;
  const heard: [at: number, loud: number][] = [];
  let floor = 1; // the room itself: a fan or a street mustn't count as speech
  let nothing = 0; // looks in a row without any sound at all
  // Looked at again each time: a word said at once is only known as speech when the quiet follows.
  const spokeAt = (): number | undefined => {
    const loud = heard.map(([, l]) => l > Math.max(QUIET, 2.5 * floor));
    // The finger leaving the glass is loud too, but for a moment: even "sí" lasts longer.
    const at = heard.findLastIndex((_, i) => loud[i] && loud.slice(Math.max(0, i - 4), i + 1).filter(Boolean).length >= 3);
    return heard[at]?.[0];
  };
  try {
    audio = new AudioContext();
    void audio.resume(); // a phone may start it asleep
    const meter = audio.createAnalyser();
    meter.fftSize = 2048;
    audio.createMediaStreamSource(stream).connect(meter);
    const wave = new Float32Array(meter.fftSize);
    timer = setInterval(() => {
      meter.getFloatTimeDomainData(wave);
      const now = Date.now();
      const loud = Math.sqrt(wave.reduce((s, x) => s + x * x, 0) / wave.length);
      // A microphone that is still opening sends nothing. One that does so between sounds hides the quiet:
      // without this, the word itself would be the quietest thing heard, and count as the room.
      nothing = loud > 0 ? 0 : nothing + 1;
      if (loud > 0 || (floor < 1 && nothing >= 3)) floor = Math.min(floor, loud);
      heard.push([now, loud]);
      const spoke = spokeAt();
      if ((spoke && now - spoke > pause) || now - from > longest) done();
    }, LOOK_MS);
  } catch {
    timer = setInterval(() => Date.now() - from > longest && done(), 500); // a tap still ends it
  }
  return {
    spoke: () => spokeAt() !== undefined,
    close: () => {
      clearInterval(timer);
      audio?.close().catch(() => undefined);
    },
  };
}

/** Records speech; calls onAudio with the finished clip and its type. `start` and `stop` for a button that
 * is held; after `handsFree` it stops by itself when the learner stops speaking for `pause` ms. */
export function useRecorder(onAudio: (audio: ArrayBuffer, type: string) => void, pause = PAUSE_MS) {
  const [recording, setRecording] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const onAudioRef = useRef(onAudio);
  onAudioRef.current = onAudio;

  // Is the button still held? Opening the microphone takes a moment (or a permission
  // prompt): if it was let go meanwhile, recording must not start.
  const heldRef = useRef(false);
  const sinceRef = useRef<number | null>(null); // when it began to record; null: it doesn't
  const freeRef = useRef(false);
  const droppedRef = useRef(false);
  const earRef = useRef<Ear | null>(null);

  const start = useCallback(async () => {
    if (heldRef.current || recorderRef.current?.state === "recording") return;
    heldRef.current = true;
    freeRef.current = false;
    stopAudio(); // or the microphone hears the app's own voice
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (!heldRef.current || goneRef.current) {
        stream.getTracks().forEach((t) => t.stop());
        return;
      }
      const chunks: Blob[] = [];
      const recorder = new MediaRecorder(stream, { mimeType: TYPES.find((t) => MediaRecorder.isTypeSupported(t)) });
      recorder.ondataavailable = (e) => chunks.push(e.data);
      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        earRef.current?.close();
        earRef.current = null;
        const ms = Date.now() - (sinceRef.current ?? Date.now());
        sinceRef.current = null;
        const dropped = droppedRef.current;
        droppedRef.current = false;
        if (goneRef.current || dropped) return; // they moved on: nobody is waiting for this
        const blob = new Blob(chunks, { type: recorder.mimeType });
        // Judged by time, not size: an iPhone packs a few quiet seconds into next to nothing.
        if (ms >= A_WORD.ms && blob.size > 0) onAudioRef.current(await blob.arrayBuffer(), blob.type);
        else setError("That was too short to hear. Tap the button, speak, and it stops by itself.");
      };
      recorder.start();
      recorderRef.current = recorder;
      sinceRef.current = Date.now();
      earRef.current = listenAlong(stream, pause, () => freeRef.current && stopRef.current());
      setError(null);
      setRecording(true);
    } catch {
      heldRef.current = false;
      setError("The microphone isn't available. Allow it in the browser, or skip this step.");
    }
  }, [pause]);

  const stop = useCallback(() => {
    heldRef.current = false;
    freeRef.current = false;
    const recorder = recorderRef.current;
    if (recorder && recorder.state !== "inactive") recorder.stop();
    setRecording(false);
  }, []);

  /** Stop, and throw away what was recorded. */
  const cancel = useCallback(() => {
    if (recorderRef.current?.state === "recording") droppedRef.current = true;
    stop();
  }, [stop]);

  const stopRef = useRef(stop);
  // Leaving the page or the step must switch the microphone off.
  const goneRef = useRef(false);
  useEffect(() => {
    goneRef.current = false;
    return () => {
      goneRef.current = true;
      stopRef.current();
    };
  }, []);

  /** The button was tapped, not held: keep listening until they stop speaking. */
  const handsFree = useCallback(() => {
    if (heldRef.current) freeRef.current = true;
  }, []);

  /** Can they have said something by now? The microphone of a phone opens well after the finger came down. */
  const saidSomething = useCallback(() => {
    const ms = sinceRef.current === null ? 0 : Date.now() - sinceRef.current;
    return ms >= A_WORD.said || (ms >= A_WORD.ms && !!earRef.current?.spoke());
  }, []);

  return { recording, error, start, stop, cancel, handsFree, saidSomething };
}
