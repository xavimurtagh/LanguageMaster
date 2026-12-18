import type { RubySeg } from "@/lib/types";

interface Props {
  text: string;
  ruby?: RubySeg[] | null;
  showFurigana: boolean;
  onTap: (word: string) => void;
}

// Letters (any script) with inner apostrophes/hyphens: "también", "l'eau", "bien-être".
const WORD_RE = /(\p{L}+(?:['’-]\p{L}+)*)/u;
const HAS_LETTER = /\p{L}/u;

/** Text where every word can be tapped for a gloss. Japanese uses the server's
 * word segmentation (so 勉強 is one tap target); other languages split on letters. */
export default function TappableText({ text, ruby, showFurigana, onTap }: Props) {
  if (ruby && ruby.length > 0) {
    return (
      <>
        {ruby.map((seg, i) => {
          const tappable = HAS_LETTER.test(seg.t);
          const inner =
            showFurigana && seg.furi ? (
              <ruby>
                {seg.t}
                <rt>{seg.furi}</rt>
              </ruby>
            ) : (
              seg.t
            );
          return tappable ? (
            <button key={i} type="button" className="word" onClick={() => onTap(seg.t)}>
              {inner}
            </button>
          ) : (
            <span key={i}>{inner}</span>
          );
        })}
      </>
    );
  }
  return (
    <>
      {text.split(WORD_RE).map((part, i) =>
        i % 2 === 1 ? (
          <button key={i} type="button" className="word" onClick={() => onTap(part)}>
            {part}
          </button>
        ) : (
          <span key={i}>{part}</span>
        ),
      )}
    </>
  );
}
