"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

/** Whether Kai can answer now; null until we know. If we can't tell, assume yes:
 *  the request itself will say what is wrong. */
export function useKai(): boolean | null {
  const [there, setThere] = useState<boolean | null>(null);
  useEffect(() => {
    let live = true;
    api("/api/kai")
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((d: { available: boolean }) => live && setThere(d.available))
      .catch(() => live && setThere(true));
    return () => {
      live = false;
    };
  }, []);
  return there;
}
