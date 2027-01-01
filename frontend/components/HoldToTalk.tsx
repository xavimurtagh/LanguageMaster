import { useRef } from "react";
import Icon from "@/components/Icon";
import type { useRecorder } from "@/lib/useRecorder";

const TAP_MS = 400;

/** The microphone button (finger, mouse, Space or Enter). Tap it and speak: it stops when you
 * do, or when you tap again. Holding it while speaking works too. */
export default function HoldToTalk({
  recorder,
  label,
  busy = false,
  disabled = false,
  quiet = false,
}: {
  recorder: ReturnType<typeof useRecorder>;
  label: string;
  busy?: boolean;
  disabled?: boolean;
  quiet?: boolean; // another button is the main one now
}) {
  const isTalkKey = (key: string) => key === " " || key === "Enter";
  const pressed = useRef<number | null>(null); // since when; null: not pressed
  const tapped = useRef(false); // it was a tap, so it goes on without a finger

  function press() {
    if (tapped.current && recorder.recording) {
      tapped.current = false;
      recorder.stop();
      return;
    }
    tapped.current = false;
    pressed.current = Date.now();
    recorder.start();
  }
  function release() {
    if (pressed.current === null) return;
    // A slow tap is still a tap: whoever lets go before they can have spoken is about to.
    tapped.current = Date.now() - pressed.current < TAP_MS || !recorder.saidSomething();
    pressed.current = null;
    if (tapped.current) recorder.handsFree();
    else recorder.stop();
  }
  return (
    <button
      className={`${quiet ? "" : "primary "}hold-btn${recorder.recording ? " talk-recording" : ""}`}
      disabled={busy || disabled}
      onPointerDown={(e) => {
        e.preventDefault();
        press();
      }}
      onPointerUp={release}
      onPointerLeave={release}
      onPointerCancel={release}
      onContextMenu={(e) => e.preventDefault()} // a long press is talking, not a menu
      onKeyDown={(e) => {
        if (!isTalkKey(e.key)) return;
        e.preventDefault();
        if (!e.repeat) press();
      }}
      onKeyUp={(e) => {
        if (isTalkKey(e.key)) release();
      }}
      onBlur={release}
    >
      <Icon name="speak" size={22} />
      {busy ? "Checking…" : recorder.recording ? "Listening… tap when you're done" : label}
    </button>
  );
}
