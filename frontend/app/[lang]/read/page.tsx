"use client";

import { useEffect, useState } from "react";
import KaiStories from "@/components/KaiStories";
import NavLinks from "@/components/NavLinks";
import StoryCard from "@/components/StoryCard";
import { api } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { type CourseCode, coursePath } from "@/lib/course";
import { GOALS } from "@/lib/goals";
import { rememberVariant } from "@/lib/learn";
import type { GoalId, StoryShelfItem } from "@/lib/types";
import { useCourse } from "@/lib/useCourse";
import { useKai } from "@/lib/useKai";

function Shelf({ lang }: { lang: CourseCode }) {
  const [stories, setStories] = useState<StoryShelfItem[] | null>(null);
  const [goal, setGoal] = useState<GoalId | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let live = true;
    setStories(null);
    setFailed(false);
    api(`/api/learn/stories?lang=${lang}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((d: { variant: string | null; goal: GoalId | null; stories: StoryShelfItem[] }) => {
        if (!live) return;
        rememberVariant(lang, d.variant);
        setGoal(d.goal);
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
    <>
      {stories.some((s) => s.done) && (
        <p>
          <a className="shelf-listen" href={coursePath(lang, "/listen")}>
            Hear the ones you know again, without the text
          </a>
        </p>
      )}
      <ul className="shelf">
        {stories.map((s) => (
          <li key={s.id}>
            <StoryCard story={s} lang={lang} tag={s.goal && s.goal === goal ? GOALS.find((g) => g.id === goal)?.title : undefined} />
          </li>
        ))}
      </ul>
    </>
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
