"use client";

import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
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
        ? "No lessons are saved on this device. Once you're back online, you can save one here with the button Save for offline."
        : "The lessons you saved work as usual. What you finish is kept here and sent to your account later."}
    </p>
  );
}

type State = "asking" | "no" | "saving" | "yes" | "failed";

/** The same unit can be on screen twice, on the "up next" card and under its house: both show what one does. */
const TOLD = "mono-saving";
interface Told {
  all: string;
  state: State;
  part: number;
}

/** Keep a unit, or the kana sets of one script, on this device. `brief`: on the "up next" card, where it can't be removed. */
export default function SaveOffline({ ids, lang, away, brief }: { ids: string[]; lang: CourseCode; away: boolean; brief?: boolean }) {
  const [state, setState] = useState<State>("asking");
  const [part, setPart] = useState(0);
  const all = ids.join();

  useEffect(() => {
    let live = true; // until the answer, or until something newer is told
    setState("asking");
    if (canSave())
      savedUnits(lang).then((have) => live && setState(all.split(",").every((id) => have.includes(id)) ? "yes" : "no"));
    const hear = (e: Event) => {
      const told = (e as CustomEvent<Told>).detail;
      if (told.all !== all) return;
      live = false;
      setState(told.state);
      setPart(told.part);
    };
    window.addEventListener(TOLD, hear);
    return () => {
      live = false;
      window.removeEventListener(TOLD, hear);
    };
  }, [all, lang]);

  const tell = (now: State, part = 0) => window.dispatchEvent(new CustomEvent<Told>(TOLD, { detail: { all, state: now, part } }));

  async function save() {
    tell("saving");
    try {
      for (const [i, id] of ids.entries()) await saveUnit(id, pickedVoice(lang), (p) => tell("saving", (i + p) / ids.length));
      tell("yes");
    } catch {
      tell("failed");
    }
  }
  async function remove() {
    await dropUnits(ids).catch(() => undefined);
    tell("no");
  }

  if (state === "asking") return null;
  return (
    <div className="save-offline">
      {state === "yes" ? (
        <>
          <span role="status">✓ Saved for offline</span>
          {!brief && (
            <button className="linklike" onClick={remove}>
              Remove
            </button>
          )}
        </>
      ) : state === "saving" ? (
        <span role="status">Saving, {Math.round(100 * part)}%. Keep this page open.</span>
      ) : away ? (
        <span>Not saved on this device, so it needs a connection.</span>
      ) : (
        <>
          <button className="save-btn" onClick={save}>
            <Icon name="download" size={20} />
            {state === "failed" ? "Try again" : "Save for offline"}
          </button>
          {state === "failed" && <span role="alert">That didn&apos;t work. Check your connection, and that there is space left.</span>}
        </>
      )}
    </div>
  );
}
