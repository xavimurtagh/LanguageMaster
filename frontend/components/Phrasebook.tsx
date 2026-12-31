"use client";

import { type ReactNode, useCallback, useEffect, useMemo, useRef, useState } from "react";
import Icon from "@/components/Icon";
import { Md, Target } from "@/components/Target";
import { api } from "@/lib/api";
import { type CourseCode, coursePath } from "@/lib/course";
import { pickedVoice, playThrough, stopAudio } from "@/lib/learn";
import { find } from "@/lib/phrasebook";
import type { Book, BookPhrase, LText, Voice } from "@/lib/types";

type How = { slow?: boolean; fast?: boolean; voice?: Voice };
type Speak = { saying: string | null; say: (text: string, how?: How) => void };

/** Says a line, and which one is being said: the first time a voice may take a moment. */
function useSpeak(lang: string): Speak & { silent: boolean } {
  const [saying, setSaying] = useState<string | null>(null);
  const [silent, setSilent] = useState(false);
  const turn = useRef(0);
  useEffect(() => stopAudio, []);
  const say = useCallback(
    (text: string, how: How = {}) => {
      const mine = ++turn.current;
      setSaying(text);
      setSilent(false);
      void playThrough(lang, text, how).then((done) => {
        if (turn.current !== mine) return; // another line took over
        setSaying(null);
        setSilent(!done);
      });
    },
    [lang],
  );
  return { saying, say, silent };
}

/** The part of the address after #: the place that is open. The phone's back button works. */
function useHash(): string {
  const [hash, setHash] = useState("");
  useEffect(() => {
    const read = () => setHash(window.location.hash.slice(1));
    read();
    window.addEventListener("hashchange", read);
    return () => window.removeEventListener("hashchange", read);
  }, []);
  return hash;
}

const Pics = ({ names }: { names: readonly string[] }) => (
  <span className="book-pics" aria-hidden="true">
    {names.map((n) => (
      // eslint-disable-next-line @next/next/no-img-element
      <img key={n} src={`/pics/${n}.svg`} alt="" width={40} height={40} />
    ))}
  </span>
);

const NUMBERS = ["hundred-points", "money-bag"];
const YOURS = ["star-struck", "red-heart"];

export default function Phrasebook({ book, lang }: { book: Book; lang: CourseCode }) {
  const [kept, setKept] = useState<ReadonlySet<string>>(
    () => new Set(book.sections.flatMap((s) => s.phrases).filter((p) => p.kept).map((p) => p.line.text ?? "")),
  );
  const [typed, setTyped] = useState("");
  const { saying, say, silent } = useSpeak(lang);
  const place = useHash();
  const top = useRef<HTMLHeadingElement>(null);
  const been = useRef(false);

  // A new page of the book begins at its top; the first one is where they already are.
  useEffect(() => {
    if (place) been.current = true;
    if (!been.current) return;
    window.scrollTo(0, 0);
    top.current?.focus({ preventScroll: true });
  }, [place]);

  const found = useMemo(() => find(book, typed), [book, typed]);
  const other: Voice = (pickedVoice(lang) ?? book.voice) === "m" ? "f" : "m"; // who answers
  const keep = async (p: BookPhrase): Promise<boolean> => {
    const ok = await api("/api/cards", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lang, term: p.line.text, meaning_en: p.en.replace(/\*/g, ""), example: "" }),
    }).then((r) => r.ok, () => false);
    if (ok) setKept((k) => new Set(k).add(p.line.text ?? ""));
    return ok;
  };
  const list = (items: { phrase: BookPhrase; about?: string }[]) => (
    <Lines key={place || "found"} items={items} other={other} kept={kept} onKeep={keep} saying={saying} say={say} />
  );

  const at = book.sections.findIndex((s) => s.id === place);
  const section = book.sections[at];
  const next = book.sections[at + 1];
  const mine = book.sections.flatMap((s) => s.phrases.filter((p) => kept.has(p.line.text ?? "")).map((phrase) => ({ phrase, about: s.title_en })));
  const head = (title: string, pics: readonly string[], own?: ReactNode) => (
    <>
      <a className="book-back" href="#">
        <Icon name="back" size={20} /> All places
      </a>
      <header className="book-head">
        <div>
          <h2 ref={top} tabIndex={-1}>
            {title}
          </h2>
          {own}
        </div>
        <Pics names={pics} />
      </header>
    </>
  );

  let page: ReactNode;
  if (section)
    page = (
      <>
        {head(section.title_en, section.pics, <Target t={section.title} showRoma />)}
        {list(section.phrases.map((phrase) => ({ phrase })))}
        <a className="button big-btn" href={next ? `#${next.id}` : "#numbers"}>
          Next: {next ? next.title_en : "Numbers"}
        </a>
      </>
    );
  else if (place === "yours")
    page = (
      <>
        {head("Your lines", YOURS)}
        {mine.length ? list(mine) : <p>Nothing here yet. Tap a line, then &ldquo;Keep&rdquo;: it waits here, and comes back in your cards until you know it.</p>}
      </>
    );
  else if (place === "numbers")
    page = (
      <>
        {head("Numbers", NUMBERS)}
        <ul className="book-numbers">
          {book.numbers.map((n) => (
            <li key={n.figure}>
              <button className={saying === n.line.text ? "on" : undefined} onClick={() => say(n.line.text ?? "", { fast: true })}>
                <b>{n.figure}</b>
                <Target t={n.line} showRoma />
              </button>
            </li>
          ))}
        </ul>
      </>
    );
  else
    page = (
      <>
        <header className="book-top">
          <h2 ref={top} tabIndex={-1}>
            Phrasebook
          </h2>
          <p>Ready sentences for real places, and what people may say back. Tap a line to hear it.</p>
        </header>
        <label className="book-search">
          <span className="sr-only">Find a line</span>
          <Icon name="search" size={22} />
          <input type="search" value={typed} onChange={(e) => setTyped(e.target.value)} placeholder="Find: bathroom, bill, train…" autoComplete="off" enterKeyHint="search" />
        </label>
        {typed.trim() ? (
          <>
            <p className="dim" role="status">
              {found.length === 0
                ? "Nothing with that. Try one word, in English or in the language itself."
                : `${found.length} ${found.length === 1 ? "line" : "lines"}`}
            </p>
            {list(found.map((f) => ({ phrase: f.phrase, about: f.heard ? `${f.section} · in the answer` : f.section })))}
          </>
        ) : (
          <>
            <ul className="book-places">
              {mine.length > 0 && <Place href="#yours" title="Your lines" pics={YOURS} own={`${mine.length} kept`} />}
              {book.sections.map((s) => (
                <Place key={s.id} href={`#${s.id}`} title={s.title_en} pics={s.pics} own={<span lang={lang}>{s.title.text}</span>} />
              ))}
              <Place href="#numbers" title="Numbers" pics={NUMBERS} own="prices, times, platforms" />
            </ul>
            {book.variants.length > 0 && (
              <p className="dim">
                In the Spanish of {book.variants.find((v) => v.code === book.variant)?.region}. <a href={coursePath(lang, "/progress")}>Change it in Me</a>
              </p>
            )}
          </>
        )}
      </>
    );

  return (
    <>
      {page}
      {silent && (
        <p className="book-silent" role="alert">
          No sound: it needs a connection. You can still show the line to someone.
        </p>
      )}
    </>
  );
}

function Place({ href, title, pics, own }: { href: string; title: string; pics: readonly string[]; own: ReactNode }) {
  return (
    <li>
      <a href={href}>
        <Pics names={pics} />
        <b>{title}</b>
        <small>{own}</small>
      </a>
    </li>
  );
}

/** Lines to say. A tap says one and opens it: what may come back, a note, and what else to do with it. */
function Lines({ items, other, kept, onKeep, saying, say }: Speak & {
  items: { phrase: BookPhrase; about?: string }[];
  other: Voice;
  kept: ReadonlySet<string>;
  onKeep: (p: BookPhrase) => Promise<boolean>;
}) {
  const [open, setOpen] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  const [shown, setShown] = useState<LText | null>(null);
  return (
    <>
      <ul className="book-lines">
        {items.map(({ phrase: p, about }) => {
          const text = p.line.text ?? "";
          const on = open === text;
          return (
            <li key={text} className={on ? "open" : undefined}>
              <button
                className="book-line"
                aria-expanded={on}
                onClick={() => {
                  setOpen(text);
                  setFailed(false);
                  say(text);
                }}
              >
                <Sounding on={saying === text} />
                <span>
                  {about && <small className="book-about">{about}</small>}
                  <Target t={p.line} showRoma />
                  <span className="dim">
                    <Md text={p.en} />
                  </span>
                </span>
              </button>
              {on && (
                <div className="book-open">
                  <div className="book-tools">
                    <button onClick={() => say(text, { slow: true })}>
                      <Icon name="slow" size={20} /> Slowly
                    </button>
                    <button onClick={() => setShown(p.line)}>
                      <Icon name="show" size={20} /> Show it
                    </button>
                    <button disabled={kept.has(text)} onClick={() => void onKeep(p).then((ok) => setFailed(!ok))}>
                      <Icon name={kept.has(text) ? "check" : "keep"} size={20} /> {kept.has(text) ? "Kept" : "Keep"}
                    </button>
                  </div>
                  {failed && (
                    <p className="error-text" role="alert">
                      That wasn&apos;t saved. Check your connection and try again.
                    </p>
                  )}
                  {p.hear.length > 0 && (
                    <div className="book-hear">
                      <h3>You may hear</h3>
                      <ul>
                        {p.hear.map((h) => (
                          <li key={h.line.text}>
                            <button className="book-line" onClick={() => say(h.line.text ?? "", { fast: true, voice: other })}>
                              <Sounding on={saying === h.line.text} />
                              <span>
                                <Target t={h.line} showRoma />
                                <span className="dim">
                                  <Md text={h.en} />
                                </span>
                              </span>
                            </button>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {p.note && (
                    <p className="book-note">
                      {p.note.map((n, i) =>
                        "t" in n ? (
                          <span key={i}>{n.t}</span>
                        ) : (
                          <span key={i}>
                            <b>
                              <Target t={n} showRoma={false} />
                            </b>
                            {n.roma && <i> ({n.roma})</i>}
                          </span>
                        ),
                      )}
                    </p>
                  )}
                </div>
              )}
            </li>
          );
        })}
      </ul>
      {shown && <Shown line={shown} onClose={() => setShown(null)} />}
    </>
  );
}

const Sounding = ({ on }: { on: boolean }) => (
  <span className={`book-sound${on ? " on" : ""}`} aria-hidden="true">
    <Icon name="sound" size={20} />
  </span>
);

/** The line alone and as large as the screen lets it be, to hold out to someone. */
function Shown({ line, onClose }: { line: LText; onClose: () => void }) {
  const box = useRef<HTMLDialogElement>(null);
  useEffect(() => box.current?.showModal(), []);
  return (
    <dialog className="book-shown" ref={box} onClose={onClose} aria-label="The line, large">
      <p lang={line.lang}>{line.text}</p>
      <button className="primary big-btn" onClick={() => box.current?.close()}>
        Done
      </button>
    </dialog>
  );
}
