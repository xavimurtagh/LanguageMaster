"use client";

import { useCallback, useEffect, useState } from "react";

const KEY = "lm_romaji";

/** Whether Japanese is also shown in romaji, one choice for the whole app.
 *  undefined: not read yet; null: the learner hasn't chosen. */
export function useRomaji(): [boolean | null | undefined, (on: boolean) => void] {
  const [on, setOn] = useState<boolean | null | undefined>(undefined);
  useEffect(() => {
    try {
      const saved = localStorage.getItem(KEY);
      setOn(saved === null ? null : saved === "1");
    } catch {
      setOn(null);
    }
  }, []);
  const choose = useCallback((next: boolean) => {
    setOn(next);
    try {
      localStorage.setItem(KEY, next ? "1" : "0");
    } catch {} // private mode: it lasts until the page is left
  }, []);
  return [on, choose];
}
