"use client";

import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import { playUrl } from "@/lib/learn";

/** What they just said, kept only while it is on screen. */
export function useOwnVoice() {
  const [mine, setMine] = useState<string | null>(null);
  useEffect(() => () => void (mine && URL.revokeObjectURL(mine)), [mine]);
  return { mine, keep: (audio: ArrayBuffer, type: string) => setMine(URL.createObjectURL(new Blob([audio], { type }))), forget: () => setMine(null) };
}

/** Without a connection nobody can check what was said: then they judge by ear. */
export default function HearYourself({ mine, onModel }: { mine: string; onModel: () => void }) {
  return (
    <div className="hear-self" role="status">
      <p>No connection, so this can&apos;t be checked. Listen to yourself, then to the voice. Is it close?</p>
      <div>
        <button onClick={() => void playUrl(mine)}>
          <Icon name="speak" size={20} /> You
        </button>
        <button onClick={onModel}>
          <Icon name="sound" size={20} /> The voice
        </button>
      </div>
    </div>
  );
}
