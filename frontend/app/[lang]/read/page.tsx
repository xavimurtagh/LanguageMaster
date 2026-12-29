"use client";

import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import KaiStories from "@/components/KaiStories";
import NavLinks from "@/components/NavLinks";
import { SceneArt } from "@/components/Scene";
import { api } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { type CourseCode, coursePath } from "@/lib/course";
import { rememberVariant } from "@/lib/learn";
import type { StoryShelfItem } from "@/lib/types";
import { useCourse } from "@/lib/useCourse";
import { useKai } from "@/lib/useKai";

function Shelf({ lang }: { lang: CourseCode }) {
  const [stories, setStories] = useState<StoryShelfItem[] | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let live = true;
    setStories(null);
    setFailed(false);
    api(`/api/learn/stories?lang=${lang}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((d: { variant: string | null; stories: StoryShelfItem[] }) => {
        if (!live) return;
        rememberVariant(lang, d.variant);
        setStories(d.stories);
      })
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
    };
  }, [lang]);

  if (failed)
    return (
      <p className="error-text" role="alert">
        Couldn&apos;t load the stories. Check your connection and reload the page.
      </p>
    );
  if (!stories) return <p className="muted">Loading…</p>;
  return (
    <ul className="shelf">
      {stories.map((s) => (
        <li key={s.id}>
          <a
            className={`story-card${s.locked ? " locked" : ""}`}
            href={coursePath(lang, s.locked ? "/plus" : `/learn?story=${encodeURIComponent(s.id)}`)}
          >
            <SceneArt picture={s.picture} />
            <span className="story-text">
              <span className="label">
                {s.done ? "Read · again?" : s.unit.finished ? "Ready for you" : `Easiest after unit ${s.unit.order}`}
              </span>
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
        </li>
      ))}
    </ul>
  );
}

/** Stories: picture stories told with the words of each unit, and questions about them. */
export default function StoriesPage() {
  const lang = useCourse();
  const kai = useKai();
  return (
    <>
      <header className="topbar">
        <h1>
          {APP_NAME} <span>· stories</span>
        </h1>
        <NavLinks />
      </header>
      <main>
        <section className="shelf-page">
          <h2>Listen, look, then answer</h2>
          <p className="dim">
            Each picture has one line. You hear it, guess from the picture, and check the meaning if you need it. Then
            someone in the story asks you.
          </p>
          <Shelf lang={lang} />
        </section>
        {kai.there !== null && !kai.later && <KaiStories kaiThere={kai.there} />}
      </main>
    </>
  );
}
