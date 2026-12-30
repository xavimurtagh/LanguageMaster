import Icon from "@/components/Icon";
import { SceneArt } from "@/components/Scene";
import { type CourseCode, coursePath } from "@/lib/course";
import type { StoryShelfItem } from "@/lib/types";

export const storyState = (s: StoryShelfItem) =>
  s.done ? "Read · again?" : s.unit.finished ? "Ready for you" : `Easiest after unit ${s.unit.order}`;

export const storyHref = (s: StoryShelfItem, lang: CourseCode) =>
  coursePath(lang, s.locked ? "/plus" : `/learn?story=${encodeURIComponent(s.id)}`);

/** A picture story, as a card that opens it. `tag`: why it is for this learner. */
export default function StoryCard({ story: s, lang, tag }: { story: StoryShelfItem; lang: CourseCode; tag?: string }) {
  const state = storyState(s);
  return (
    <a className={`story-card${s.locked ? " locked" : ""}`} href={storyHref(s, lang)}>
      <SceneArt picture={s.picture} />
      <span className="story-text">
        <span className="label">{tag ? `${tag} · ${state}` : state}</span>
        <b lang={lang}>{s.title}</b>
        <span className="dim">{s.title_en}</span>
        <span>{s.about}</span>
        {s.locked && (
          <span className="story-lock">
            <Icon name="lock" size={16} /> Plus
          </span>
        )}
      </span>
    </a>
  );
}
