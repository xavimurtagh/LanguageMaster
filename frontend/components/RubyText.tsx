import type { RubySeg } from "@/lib/types";

interface Props {
  text: string;
  ruby?: RubySeg[];
  showFurigana: boolean;
  showRomaji: boolean;
}

export default function RubyText({ text, ruby, showFurigana, showRomaji }: Props) {
  if (!ruby || ruby.length === 0) {
    return <span>{text}</span>;
  }
  return (
    <span>
      <span>
        {ruby.map((seg, i) =>
          showFurigana && seg.furi ? (
            <ruby key={i}>
              {seg.t}
              <rt>{seg.furi}</rt>
            </ruby>
          ) : (
            <span key={i}>{seg.t}</span>
          ),
        )}
      </span>
      {showRomaji && (
        <span className="romaji">
          {ruby
            .map((seg) => seg.roma ?? "")
            .filter(Boolean)
            .join(" ")}
        </span>
      )}
    </span>
  );
}
