"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

/** `there`: Kai can answer now (null until we know). `later`: Kai isn't part of the app yet.
 *  If we can't tell, assume there: the request itself will say what is wrong. */
export function useKai(): { there: boolean | null; later: boolean } {
  const [kai, setKai] = useState<{ there: boolean | null; later: boolean }>({ there: null, later: false });
  useEffect(() => {
    let live = true;
    api("/api/kai")
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((d: { available: boolean; later: boolean }) => live && setKai({ there: d.available, later: d.later }))
      .catch(() => live && setKai({ there: true, later: false }));
    return () => {
      live = false;
    };
  }, []);
  return kai;
}
