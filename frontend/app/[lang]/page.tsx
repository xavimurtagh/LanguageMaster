"use client";

import { useEffect, useState } from "react";
import NavLinks from "@/components/NavLinks";
import { VariantGate } from "@/components/VariantChoice";
import { api } from "@/lib/api";
import { APP_NAME } from "@/lib/brand";
import { coursePath } from "@/lib/course";
import { useCourse } from "@/lib/useCourse";
import { lessonHref, rememberVariant } from "@/lib/learn";
import type { Course, CourseNode } from "@/lib/types";

const LEVEL_NAMES: Record<string, string> = {
  A1: "Beginner - everyday basics",
  A2: "Elementary - past, plans and routines",
};

function UnitCard({ node, next }: { node: Extract<CourseNode, { type: "unit" }>; next: boolean }) {
  const lang = useCourse();
  const complete = node.done === node.total;
  return (
    <section className={`unit-card${next ? " next" : ""}${complete ? " complete" : ""}`} id={node.id}>
      <div className="unit-head">
        <span className="unit-level">
          Unit {node.order} · {node.level}
        </span>
        <span className="unit-count">
          {complete ? "✓ done" : `${node.done}/${node.total}`}
        </span>
      </div>
      <h2>
        {node.title} <span>{node.title_en}</span>
      </h2>
      <p className="unit-cando">You&apos;ll be able to: {node.can_do.charAt(0).toLowerCase() + node.can_do.slice(1)}</p>
      <div className="lesson-pills">
        {node.lessons.map((l) => (
          <a
            key={l.id}
            className={`lesson-pill${l.done ? " done" : ""}`}
            href={lessonHref(lang, { type: "unit", id: node.id, lesson: l.id })}
            title={l.best !== null ? `Best: ${Math.round(l.best * 100)}%` : undefined}
          >
            {l.done ? "✓ " : ""}
            {l.title}
          </a>
        ))}
      </div>
    </section>
  );
}

function KanaRow({ nodes, nextId }: { nodes: Extract<CourseNode, { type: "kana" }>[]; nextId?: string }) {
  const done = nodes.filter((n) => n.done).length;
  const script = nodes[0].script;
  return (
    <section className="kana-block">
      <div className="unit-head">
        <span className="unit-level">{script === "hiragana" ? "Hiragana ひらがな" : "Katakana カタカナ"}</span>
        <span className="unit-count">
          {done}/{nodes.length}
        </span>
      </div>
      <div className="kana-tiles">
        {nodes.map((n) => (
          <a
            key={n.id}
            href={lessonHref("ja", { type: "kana", id: n.id })}
            className={`kana-tile${n.done ? " done" : ""}${n.id === nextId ? " next" : ""}`}
            title={n.title}
          >
            <span className="kana-chars" lang="ja">
              {n.chars.slice(0, n.chars[0].length > 1 ? 1 : 3).join("")}
            </span>
            <span className="kana-label">{n.done ? "✓" : `${n.count} new`}</span>
          </a>
        ))}
      </div>
    </section>
  );
}

/** Consecutive kana sets of one script are shown together as a strip of tiles. */
function groupPath(path: CourseNode[]) {
  const out: ({ kind: "unit"; node: Extract<CourseNode, { type: "unit" }> } | { kind: "kana"; nodes: Extract<CourseNode, { type: "kana" }>[] })[] = [];
  for (const node of path) {
    const last = out[out.length - 1];
    if (node.type === "kana") {
      if (last?.kind === "kana" && last.nodes[0].script === node.script) last.nodes.push(node);
      else out.push({ kind: "kana", nodes: [node] });
    } else out.push({ kind: "unit", node });
  }
  return out;
}

export default function LearnPage() {
  const lang = useCourse();
  const [course, setCourse] = useState<Course | null>(null);
  const [due, setDue] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [round, setRound] = useState(0); // reloads the course after a choice

  useEffect(() => {
    let live = true; // a slower, older answer must not replace a newer one
    setCourse(null);
    setError(null);
    api(`/api/learn/course?lang=${lang}`)
      .then((r) => (r.ok ? r.json() : Promise.reject()))
      .then((c: Course) => {
        if (!live) return;
        rememberVariant(lang, c.variant);
        setCourse(c);
      })
      .catch(() => live && setError(`Can't reach the ${APP_NAME} server - check your connection.`));
    return () => {
      live = false;
    };
  }, [lang, round]);

  useEffect(() => {
    api(`/api/review/due?lang=${lang}&limit=100`)
      .then((r) => r.json())
      .then((d) => setDue(d.cards.length))
      .catch(() => setDue(null));
  }, [lang]);

  const choosing = course !== null && course.variants.length > 0 && !course.variant_chosen;
  const rec = course?.recommended ?? null;
  const started = course?.path.some((n) => n.done > 0) ?? false;
  const nextNodeId = rec?.id;

  return (
    <div className="learn-shell">
      <header className="topbar">
        <h1>
          {APP_NAME} <span>· learn</span>
        </h1>
        <NavLinks />
      </header>

      <main className="learn-main">

        {error && <div className="error">{error}</div>}
        {!course && !error && <p className="dim">Loading your course…</p>}

        {course && choosing && (
          <VariantGate lang={lang} variants={course.variants} onChosen={() => setRound((n) => n + 1)} />
        )}

        {course && !choosing && (
          <>
            <section className="today">
              <h2>Today</h2>
              <div className="today-items">
                {rec ? (
                  <a className="today-item primary" href={lessonHref(lang, rec)}>
                    <span className="today-kicker">{started ? "Continue" : "Start here"}</span>
                    <b>{rec.type === "unit" ? `${rec.title} · ${rec.lesson_title}` : `Kana: ${rec.title}`}</b>
                    <span className="today-sub">about 5 minutes</span>
                  </a>
                ) : (
                  <div className="today-item">
                    <b>Course complete 🎉</b>
                    <span className="today-sub">More units are on the way. Keep your words fresh in Review, and talk with Kai.</span>
                  </div>
                )}
                {due !== null && due > 0 && (
                  <a className="today-item" href={coursePath(lang, "/review")}>
                    <span className="today-kicker">Review</span>
                    <b>{due} word{due === 1 ? "" : "s"} due</b>
                    <span className="today-sub">spaced repetition keeps them</span>
                  </a>
                )}
                <a className="today-item" href={coursePath(lang, "/read")}>
                  <span className="today-kicker">Read</span>
                  <b>A short story</b>
                  <span className="today-sub">tap any word for its meaning</span>
                </a>
                <a className="today-item" href={coursePath(lang, "/talk")}>
                  <span className="today-kicker">Practise</span>
                  <b>Talk with Kai</b>
                  <span className="today-sub">use what you learned, out loud</span>
                </a>
              </div>
              {!started && (
                <p className="dim small">
                  Not a beginner? Every unit is open - jump in anywhere, or{" "}
                  <a href={coursePath(lang, "/onboarding")}>take the placement</a> to find your level.
                </p>
              )}
            </section>

            <div className="course-path">
              {groupPath(course.path).map((g, i, all) => {
                if (g.kind === "kana") return <KanaRow key={g.nodes[0].id} nodes={g.nodes} nextId={nextNodeId} />;
                const prevUnit = all.slice(0, i).reverse().find((x) => x.kind === "unit");
                const newLevel = !prevUnit || (prevUnit.kind === "unit" && prevUnit.node.level !== g.node.level);
                return (
                  <div key={g.node.id} className="path-step">
                    {newLevel && (
                      <h2 className="level-head">
                        {g.node.level} <span>{LEVEL_NAMES[g.node.level] ?? ""}</span>
                      </h2>
                    )}
                    <UnitCard node={g.node} next={g.node.id === nextNodeId} />
                  </div>
                );
              })}
            </div>
          </>
        )}
      </main>
    </div>
  );
}
