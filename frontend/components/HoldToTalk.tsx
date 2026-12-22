import Icon from "@/components/Icon";
import type { useRecorder } from "@/lib/useRecorder";

/** The microphone button: hold it (finger, mouse, Space or Enter) while speaking. */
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
  return (
    <button
      className={`${quiet ? "" : "primary "}hold-btn${recorder.recording ? " talk-recording" : ""}`}
      disabled={busy || disabled}
      onPointerDown={(e) => {
        e.preventDefault();
        recorder.start();
      }}
      onPointerUp={recorder.stop}
      onPointerLeave={recorder.stop}
      onPointerCancel={recorder.stop}
      onContextMenu={(e) => e.preventDefault()} // a long press is talking, not a menu
      onKeyDown={(e) => {
        if (!isTalkKey(e.key)) return;
        e.preventDefault();
        if (!e.repeat) recorder.start();
      }}
      onKeyUp={(e) => {
        if (isTalkKey(e.key)) recorder.stop();
      }}
      onBlur={recorder.stop}
    >
      <Icon name="speak" size={22} />
      {busy ? "Checking…" : recorder.recording ? "Listening. Let go when you're done" : label}
    </button>
  );
}
