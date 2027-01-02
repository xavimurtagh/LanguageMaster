"use client";

import { createContext, useContext } from "react";
import { inlineMarkdown } from "@/lib/learn";
import type { LText, RubySeg } from "@/lib/types";

export const FuriganaContext = createContext(true);

/** Furigana over kanji; plain text when there is none (or it's switched off). The <wbr>: without it Chrome keeps
 * 一、二、三 with furigana on one line, which runs off a small screen with large text. */
export function Furi({ text, ruby }: { text: string; ruby?: RubySeg[] | null }) {
  const on = useContext(FuriganaContext);
  if (!ruby || !on) return <>{text}</>;
  return (
    <>
      {ruby.map((seg, i) =>
        seg.furi ? (
          <ruby key={i}>
            {seg.t}
            <rt>{seg.furi}</rt>
          </ruby>
        ) : (
          <span key={i}>
            {seg.t}
            {/[、。]$/.test(seg.t) && <wbr />}
          </span>
        ),
      )}
    </>
  );
}

export function Target({ t, showRoma, big }: { t: LText; showRoma: boolean; big?: boolean }) {
  if (!t.text) return null;
  return (
    <span className={`target${big || t.big ? " big" : ""}`}>
      <span lang={t.lang === "en" ? "en" : t.lang}>
        <Furi text={t.text} ruby={t.ruby} />
      </span>
      {showRoma && t.roma && <span className="romaji">{t.roma}</span>}
    </span>
  );
}

export function Md({ text }: { text: string }) {
  return (
    <>
      {inlineMarkdown(text).map((p, i) =>
        p.b ? <b key={i}>{p.t}</b> : p.i ? <i key={i}>{p.t}</i> : <span key={i}>{p.t}</span>,
      )}
    </>
  );
}
