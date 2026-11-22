"use client";

import { useCallback, useRef, useState } from "react";

/** Hold-to-talk recording. Calls onAudio with the finished webm clip. */
export function useRecorder(onAudio: (audio: ArrayBuffer) => void) {
  const [recording, setRecording] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const onAudioRef = useRef(onAudio);
  onAudioRef.current = onAudio;

  const start = useCallback(async () => {
    if (recorderRef.current?.state === "recording") return;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const chunks: Blob[] = [];
      const recorder = new MediaRecorder(stream, { mimeType: "audio/webm" });
      recorder.ondataavailable = (e) => chunks.push(e.data);
      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunks, { type: "audio/webm" });
        if (blob.size > 1000) onAudioRef.current(await blob.arrayBuffer());
      };
      recorder.start();
      recorderRef.current = recorder;
      setError(null);
      setRecording(true);
    } catch {
      setError("Microphone unavailable - check browser permissions.");
    }
  }, []);

  const stop = useCallback(() => {
    const recorder = recorderRef.current;
    if (recorder && recorder.state !== "inactive") recorder.stop();
    setRecording(false);
  }, []);

  return { recording, error, start, stop };
}
