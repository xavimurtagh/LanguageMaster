"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { playThrough, stopAudio } from "@/lib/learn";
import type { Voice } from "@/lib/types";

type How = { slow?: boolean; fast?: boolean; voice?: Voice };
export type Speak = { saying: string | null; say: (text: string, how?: How) => void };

/** Says a line, and which one is being said: the first time a voice may take a moment. */
export function useSpeak(lang: string): Speak & { silent: boolean } {
  const [saying, setSaying] = useState<string | null>(null);
  const [silent, setSilent] = useState(false);
  const turn = useRef(0);
  useEffect(() => stopAudio, []);
  const say = useCallback(
    (text: string, how: How = {}) => {
      const mine = ++turn.current;
      setSaying(text);
      setSilent(false);
      void playThrough(lang, text, how).then((done) => {
        if (turn.current !== mine) return; // another line took over
        setSaying(null);
        setSilent(!done);
      });
    },
    [lang],
  );
  return { saying, say, silent };
}

/** The part of the address after #: the place that is open. The phone's back button works. */
export function useHash(): string {
  const [hash, setHash] = useState("");
  useEffect(() => {
    const read = () => setHash(window.location.hash.slice(1));
    read();
    window.addEventListener("hashchange", read);
    return () => window.removeEventListener("hashchange", read);
  }, []);
  return hash;
}
