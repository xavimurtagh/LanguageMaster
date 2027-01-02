"use client";

import { useEffect, useState } from "react";
import { type CourseCode, coursePath } from "@/lib/course";
import { pickedVoice } from "@/lib/learn";
import { anySaved, canSave, dropUnits, savedUnits, saveUnit, sendDone } from "@/lib/offline";

/** On every page of a course: sends what was finished without a connection as soon as there is one. */
export function SendLater() {
  useEffect(() => {
    const send = () => void sendDone().catch(() => undefined); // next time, then
    send();
    window.addEventListener("online", send);
    if (anySaved() && canSave()) void navigator.serviceWorker.register("/sw.js").catch(() => undefined); // looks for a newer one
    return () => window.removeEventListener("online", send);
  }, []);
  return null;
}

/** On the course map while there is no connection: what still works. */
export function NoConnection({ lang }: { lang: CourseCode }) {
  const [any, setAny] = useState<boolean | null>(null);
  useEffect(() => void savedUnits(lang).then((u) => setAny(u.length > 0)), [lang]);
  return (
    <p className="no-connection" role="status">
      <b>No connection.</b>{" "}
      {any === false
        ? "No lessons are saved on this device. Once you're back online, you can save a unit from its page here."
        : "The lessons you saved work as usual. What you finish is kept here and sent to your account later."}
    </p>
  );
}

type State = "asking" | "no" | "saving" | "yes" | "failed";

/** Keep a unit, or the kana sets of one script, on this device. */
export default function SaveOffline({ ids, lang, away }: { ids: string[]; lang: CourseCode; away: boolean }) {
  const [state, setState] = useState<State>("asking");
  const [part, setPart] = useState(0);
  const all = ids.join();

  useEffect(() => {
    let live = true;
    if (canSave())
      savedUnits(lang).then((have) => live && setState(all.split(",").every((id) => have.includes(id)) ? "yes" : "no"));
    return () => {
      live = false;
    };
  }, [all, lang]);

  async function save() {
    setState("saving");
    setPart(0);
    try {
      for (const [i, id] of ids.entries()) await saveUnit(id, pickedVoice(lang), (p) => setPart((i + p) / ids.length));
      setState("yes");
    } catch {
      setState("failed");
    }
  }
  async function remove() {
    await dropUnits(ids).catch(() => undefined);
    setState("no");
  }

  if (state === "asking") return null;
  return (
    <div className="save-offline">
      {state === "yes" ? (
        <>
          <span role="status">✓ Saved for offline</span>
          <button className="linklike" onClick={remove}>
            Remove
          </button>
        </>
      ) : state === "saving" ? (
        <span role="status">Saving, {Math.round(100 * part)}%. Keep this page open.</span>
      ) : away ? (
        <span>Not saved on this device, so it needs a connection.</span>
      ) : (
        <>
          <button className="linklike" onClick={save}>
            {state === "failed" ? "Try again" : "Save for offline"}
          </button>
          {state === "failed" && <span role="alert">That didn&apos;t work. Check your connection, and that there is space left.</span>}
        </>
      )}
    </div>
  );
}
