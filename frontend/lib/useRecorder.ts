"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { stopAudio } from "@/lib/learn";

const QUIET = 0.012; // loudness (0 to 1) below which nobody is speaking
const PAUSE_MS = 1400; // this long without speech after some: they've finished
const LONGEST_MS = 15000;
const TYPES = ["audio/webm", "audio/mp4"]; // iPhones record webm only from iOS 18.4

/** Calls `done` once someone has spoken and then stopped, or when it has gone on too long. */
function whenQuiet(stream: MediaStream, pause: number, done: () => void): () => void {
  let timer: ReturnType<typeof setInterval> | undefined;
  let audio: AudioContext | undefined;
  const from = Date.now();
  const longest = pause > PAUSE_MS ? 2 * LONGEST_MS : LONGEST_MS;
  const heard: [at: number, loud: number][] = [];
  let floor = 1; // the room itself: a fan or a street mustn't count as speech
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
      if (loud > 0) floor = Math.min(floor, loud);
      heard.push([now, loud]);
      // Looked at again each time: a word said at once is only known as speech when the quiet follows.
      const spokeAt = heard.findLast(([, l]) => l > Math.max(QUIET, 2.5 * floor))?.[0];
      if ((spokeAt && now - spokeAt > pause) || now - from > longest) done();
    }, 100);
  } catch {
    timer = setInterval(() => Date.now() - from > longest && done(), 500); // a tap still ends it
  }
  return () => {
    clearInterval(timer);
    audio?.close().catch(() => undefined);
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
  const streamRef = useRef<MediaStream | null>(null);
  const freeRef = useRef(false);
  const droppedRef = useRef(false);
  const unwatchRef = useRef<(() => void) | null>(null);

  const watch = useCallback((stream: MediaStream) => {
    unwatchRef.current?.();
    unwatchRef.current = whenQuiet(stream, pause, () => stopRef.current());
  }, [pause]);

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
        unwatchRef.current?.();
        unwatchRef.current = null;
        streamRef.current = null;
        const dropped = droppedRef.current;
        droppedRef.current = false;
        if (goneRef.current || dropped) return; // they moved on: nobody is waiting for this
        const blob = new Blob(chunks, { type: recorder.mimeType });
        if (blob.size > 1000) onAudioRef.current(await blob.arrayBuffer(), blob.type);
        else setError("That was too short to hear. Tap the button, speak, and it stops by itself.");
      };
      recorder.start();
      recorderRef.current = recorder;
      streamRef.current = stream;
      if (freeRef.current) watch(stream);
      setError(null);
      setRecording(true);
    } catch {
      heldRef.current = false;
      setError("The microphone isn't available. Allow it in the browser, or skip this step.");
    }
  }, [watch]);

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
    if (!heldRef.current) return;
    freeRef.current = true;
    if (streamRef.current) watch(streamRef.current);
  }, [watch]);

  return { recording, error, start, stop, cancel, handsFree };
}
