"use client";

import { type ReactNode, useCallback, useEffect, useMemo, useRef, useState } from "react";
import Icon from "@/components/Icon";
import { Choose } from "@/components/LessonPlayer";
import { Sounding } from "@/components/Phrasebook";
import { Furi, Md, Target } from "@/components/Target";
import { type CourseCode } from "@/lib/course";
import { type Question, dealt, lookUp, mix, shuffled } from "@/lib/grammar";
import { lessonHref } from "@/lib/learn";
import { useRomaji } from "@/lib/romaji";
import { type Speak, useHash, useSpeak } from "@/lib/speak";
import type { Grammar, GrammarNote, LText, MarkedText, Rich } from "@/lib/types";

const Words = ({ text }: { text: Rich }) => (
  <>
    {text.map((p, i) => {
      const t = p.lang ? (
        <span lang={p.lang}>
          <Furi text={p.t} ruby={p.ruby} />
        </span>
      ) : (
        p.t
      );
      return p.b ? <b key={i}>{t}</b> : p.i ? <i key={i}>{t}</i> : <span key={i}>{t}</span>;
    })}
  </>
);

const Pieces = ({ pieces, lang }: { pieces: MarkedText[]; lang: string }) => (
  <span lang={lang}>
    {pieces.map((p, i) => {
      const t = <Furi text={p.text ?? ""} ruby={p.ruby} />;
      return p.mark ? <mark key={i}>{t}</mark> : <span key={i}>{t}</span>;
    })}
  </span>
);

export default function GrammarShelf({ data, lang }: { data: Grammar; lang: CourseCode }) {
  const { saying, say, silent } = useSpeak(lang);
  const [romaji] = useRomaji();
  const roma = lang === "ja" && romaji === true;
  const [typed, setTyped] = useState("");
  const [verb, setVerb] = useState(0);
  const [tab, setTab] = useState<string | null>(null);
  const place = useHash();
  const top = useRef<HTMLHeadingElement>(null);
  const been = useRef(false);
  useEffect(() => {
    if (place) been.current = true;
    if (!been.current) return;
    window.scrollTo(0, 0);
    top.current?.focus({ preventScroll: true });
  }, [place]);

  const notes = useMemo(() => new Map(data.topics.flatMap((t) => t.notes).map((n) => [n.id, n])), [data]);
  const found = useMemo(() => lookUp(data, typed), [data, typed]);
  const voice = { saying, say, roma, lang };
  const head = (title: ReactNode, under?: ReactNode) => (
    <>
      <a className="book-back" href="#">
        <Icon name="back" size={20} /> All grammar
      </a>
      <header className="gram-head">
        <h2 ref={top} tabIndex={-1}>
          {title}
        </h2>
        {under && <p>{under}</p>}
      </header>
    </>
  );
  const noteLinks = (ids: string[], title: string) => {
    const mine = [...new Set(ids)].flatMap((id) => notes.get(id) ?? []);
    return (
      mine.length > 0 && (
        <section className="gram-part">
          <h3>{title}</h3>
          <NoteList notes={mine} />
        </section>
      )
    );
  };

  const note = notes.get(place);
  const pair = place.startsWith("pair-") ? data.pairs.find((p) => `pair-${p.id}` === place) : undefined;
  const { table, order } = data;
  let page: ReactNode;
  if (note?.met) {
    const near = data.pairs.filter((p) => p.notes.includes(note.id));
    page = (
      <>
        {head(<Words text={note.name} />, `To ${note.ask}.`)}
        <p className="gram-body">
          <Words text={note.body} />
        </p>
        <Lines {...voice} lines={note.examples} />
        <Try key={place} {...voice} questions={note.quiz.map((quiz) => ({ quiz, href: "", from: "" }))} />
        {near.length > 0 && (
          <section className="gram-part">
            <h3>Easy to mix up</h3>
            <ul className="gram-list">
              {near.map((p) => (
                <Row key={p.id} href={`#pair-${p.id}`} title={<Words text={p.name} />} under={p.ask} />
              ))}
            </ul>
          </section>
        )}
        <a className="button big-btn" href={lessonHref(lang, { type: "unit", id: note.unit.id, lesson: note.unit.lesson })}>
          Do its lesson again: unit {note.unit.order}
        </a>
      </>
    );
  } else if (note)
    page = (
      <>
        {head(<Words text={note.name} />, `To ${note.ask}.`)}
        <p className="gram-body">
          This comes in unit {note.unit.order}, <b lang={lang}>{note.unit.title}</b> ({note.unit.title_en}). Its note opens here once you have done the lesson.
        </p>
      </>
    );
  else if (pair)
    page = (
      <>
        {head(<Words text={pair.name} />)}
        <p className="gram-ask">
          <small>Ask yourself</small>
          <b>{pair.ask}</b>
        </p>
        <div className="gram-sides">
          {pair.sides.map((s) => (
            <section key={s.when}>
              <h3>
                <Target t={s.name} showRoma={roma} />
              </h3>
              <p>{s.when}</p>
              <Lines {...voice} lines={s.lines.slice(0, 2)} />
            </section>
          ))}
        </div>
        <p className="gram-trap">
          <b>Watch out.</b> <Words text={pair.trap} />
        </p>
        <Try key={place} {...voice} questions={pair.sides.flatMap((s) => s.lines).map((l) => ({ quiz: l.quiz, href: "", from: "" }))} />
        {noteLinks(pair.notes, "The notes")}
      </>
    );
  else if (place === "mix")
    page = (
      <>
        {head("Five quick ones", "From all you have met, mixed. In a real conversation nobody tells you which rule is next.")}
        <Mix key={place} {...voice} data={data} />
      </>
    );
  else if (place === "words")
    page = (
      <>
        {head("Small words", "They are short, they are everywhere, and each has its own jobs.")}
        <dl className="gram-words">
          {data.words.map((w) => (
            <div key={w.word.text}>
              <dt>
                <Target t={w.word} showRoma={roma} />
              </dt>
              {w.jobs.map((j) => (
                <dd key={j.does}>
                  <p>{j.note ? <a href={`#${j.note}`}>{j.does}</a> : j.does}</p>
                  <Lines {...voice} lines={[j]} />
                </dd>
              ))}
            </div>
          ))}
        </dl>
        <Try key={place} {...voice} title="Which small word?" questions={data.words.flatMap((w) => w.jobs).map((j) => ({ quiz: j.quiz, href: "", from: "" }))} />
      </>
    );
  else if (place === "order" && order)
    page = (
      <>
        {head(order.title)}
        <p className="gram-body">
          <Words text={order.intro} />
        </p>
        <ul className="gram-order">
          {order.lines.map((l) => (
            <li key={l.line.text}>
              <button className="gram-built" onClick={() => say(l.line.text ?? "")}>
                <Sounding on={saying === l.line.text} />
                {l.pieces.map((p, i) => (
                  <span key={i} className="gram-piece">
                    <Target t={p.line} showRoma={roma} />
                    <small>{p.en}</small>
                  </span>
                ))}
              </button>
              <p className="dim">{l.en}</p>
            </li>
          ))}
        </ul>
      </>
    );
  else if (place === "verbs" && table)
    page = (
      <>
        {head(table.title, <Words text={table.intro} />)}
        <VerbTable {...voice} table={table} verb={verb} onVerb={setVerb} tab={tab} onTab={setTab} />
        {noteLinks((table.tabs.find((t) => t.id === tab) ?? table.tabs[0]).rows.map((r) => r.note), "The notes")}
      </>
    );
  else
    page = (
      <>
        <header className="book-top">
          <h2 ref={top} tabIndex={-1}>
            Grammar
          </h2>
          <p>What you have met so far, by what you want to say.</p>
        </header>
        <label className="book-search">
          <span className="sr-only">Find in your grammar</span>
          <Icon name="search" size={22} />
          <input
            type="search"
            value={typed}
            onChange={(e) => setTyped(e.target.value)}
            placeholder={lang === "es" ? "Find: past, this, fuiste…" : "Find: past, want, tabemasu…"}
            autoComplete="off"
            enterKeyHint="search"
          />
        </label>
        {typed.trim() ? (
          <>
            <p className="dim" role="status">
              {found.notes.length + found.verbs.length === 0 ? "Nothing with that. Try one word, in English or in the language itself." : `${found.notes.length + found.verbs.length} found`}
            </p>
            <ul className="gram-list">
              {found.verbs.map((f) => (
                <Row
                  key={`${f.index}${f.tab}${f.who}`}
                  href="#verbs"
                  onOpen={() => {
                    setVerb(f.index);
                    setTab(f.tab);
                  }}
                  title={<Target t={f.form} showRoma={roma} />}
                  under={
                    <>
                      from <span lang={lang}><Furi text={f.verb.text ?? ""} ruby={f.verb.ruby} /></span> ({f.verbEn}): {lang === "es" ? `${f.who}, ${table?.tabs.find((t) => t.id === f.tab)?.title.toLowerCase()}` : f.whoEn}
                    </>
                  }
                />
              ))}
            </ul>
            <NoteList notes={found.notes} />
          </>
        ) : (
          <>
            <a className="button primary big-btn" href="#mix">
              Five quick questions
            </a>
            {data.pairs.length > 0 && (
              <section className="gram-part">
                <h3>Easy to mix up</h3>
                <ul className="gram-cards">
                  {data.pairs.map((p) => (
                    <li key={p.id}>
                      <a href={`#pair-${p.id}`}>
                        <b>
                          <Words text={p.name} />
                        </b>
                      </a>
                    </li>
                  ))}
                </ul>
              </section>
            )}
            {(table || data.words.length > 0 || order) && (
              <section className="gram-part">
                <h3>All in one place</h3>
                <ul className="gram-list">
                  {order && <Row href="#order" title={order.title} under="the verb last, and the small words behind the rest" />}
                  {data.words.length > 0 && (
                    <Row href="#words" title="Small words" under={<span lang={lang}>{data.words.map((w) => w.word.text).join(lang === "ja" ? "　" : " · ")}</span>} />
                  )}
                  {table && <Row href="#verbs" title={table.title} under={table.about} />}
                </ul>
              </section>
            )}
            {data.topics.map((t) => {
              const mine = t.notes.filter((n) => n.met);
              const later = t.notes.length - mine.length;
              return (
                mine.length > 0 && (
                  <section key={t.title} className="gram-part">
                    <h3>{t.title}</h3>
                    <NoteList notes={mine} />
                    {later > 0 && <p className="dim small">{later} more {later === 1 ? "comes" : "come"} later in the course.</p>}
                  </section>
                )
              );
            })}
          </>
        )}
      </>
    );

  return (
    <>
      {page}
      {silent && (
        <p className="book-silent" role="alert">
          No sound: it needs a connection.
        </p>
      )}
    </>
  );
}

function Row({ href, title, under, onOpen }: { href: string; title: ReactNode; under: ReactNode; onOpen?: () => void }) {
  return (
    <li>
      <a href={href} onClick={onOpen}>
        <b>{title}</b>
        <small>{under}</small>
      </a>
    </li>
  );
}

const capital = (t: string) => t.charAt(0).toUpperCase() + t.slice(1);

/** First what it lets you say, as few people look for "the preterite". */
const NoteList = ({ notes }: { notes: GrammarNote[] }) => (
  <ul className="gram-list">
    {notes.map((n) => (
      <Row key={n.id} href={`#${n.id}`} title={capital(n.ask || n.title)} under={<>{n.ask && <Words text={n.name} />}{!n.met && ` · comes in unit ${n.unit.order}${n.locked ? ", part of Plus" : ""}`}</>} />
    ))}
  </ul>
);

type Spoken = Speak & { roma: boolean; lang: CourseCode };

function Lines({ lines, saying, say, roma, lang }: Spoken & { lines: { line: LText; en: string; pieces?: MarkedText[] }[] }) {
  return (
    <ul className="gram-lines">
      {lines.map((l) => (
        <li key={l.line.text}>
          <button className="book-line" onClick={() => say(l.line.text ?? "")}>
            <Sounding on={saying === l.line.text} />
            <span>
              {l.pieces ? (
                <span className="target">
                  <Pieces pieces={l.pieces} lang={lang} />
                  {roma && <span className="romaji">{l.line.roma}</span>}
                </span>
              ) : (
                <Target t={l.line} showRoma={roma} />
              )}
              <span className="dim">{l.en}</span>
            </span>
          </button>
        </li>
      ))}
    </ul>
  );
}

const Mix = ({ data, ...voice }: Spoken & { data: Grammar }) => {
  const [round, setRound] = useState(0);
  // eslint-disable-next-line react-hooks/exhaustive-deps -- a new round, new questions
  const questions = useMemo(() => mix(data), [data, round]);
  return <Try key={round} {...voice} title="" questions={questions} onAgain={() => setRound(round + 1)} />;
};

/** At most six questions, one at a time. Nothing is kept: it is for finding out, not for a score. */
function Try({ questions, title = "Try it", onAgain, say, roma }: Spoken & { questions: Question[]; title?: string; onAgain?: () => void }) {
  const deal = useCallback(() => shuffled(questions).slice(0, 6).map((q) => ({ ...q, quiz: dealt(q.quiz) })), [questions]);
  const [deck, setDeck] = useState<Question[]>([]);
  const [at, setAt] = useState(0);
  const [picked, setPicked] = useState<number | null>(null);
  const [missed, setMissed] = useState<Question[]>([]);
  const next = useRef<HTMLButtonElement>(null);
  useEffect(() => setDeck(deal()), []); // eslint-disable-line react-hooks/exhaustive-deps -- dealt once
  useEffect(() => {
    if (picked !== null) next.current?.focus({ preventScroll: true });
  }, [picked]);
  if (!deck.length) return null;
  const q = deck[at];
  const right = deck.length - missed.length;
  const again = () => {
    if (onAgain) return onAgain();
    setDeck(deal());
    setAt(0);
    setMissed([]);
  };
  return (
    <section className="player gram-try" aria-label={title || "Questions"}>
      {title && <h3>{title}</h3>}
      {q ? (
        <>
          <p className="dim small">
            {at + 1} of {deck.length}
          </p>
          <div className="prompt">
            <div className="prompt-text">
              <Target t={q.quiz.prompt as LText} showRoma={roma} />
            </div>
            <div className="dim">{q.quiz.prompt?.en}</div>
          </div>
          <Choose
            item={q.quiz}
            locked={picked}
            showRoma={roma}
            onAnswer={(ok, n) => {
              setPicked(n);
              if (!ok) setMissed([...missed, q]);
              if (q.quiz.full?.text) say(q.quiz.full.text);
            }}
          />
          {picked !== null && (
            <div className="gram-why" role="status">
              <p>
                <b>{picked === q.quiz.answer ? "Yes." : "Not this time."}</b> <Md text={q.quiz.explain ?? ""} />
              </p>
              <button
                ref={next}
                className="primary big-btn"
                onClick={() => {
                  setPicked(null);
                  setAt(at + 1);
                }}
              >
                {at + 1 < deck.length ? "Next" : "Done"}
              </button>
            </div>
          )}
        </>
      ) : (
        <div className="gram-why" role="status">
          <p>
            <b>
              {right} of {deck.length} right.
            </b>{" "}
            {missed.length > 0 && missed.some((m) => m.href) && "Worth another look:"}
          </p>
          {missed.some((m) => m.href) && (
            <ul className="gram-list">
              {[...new Map(missed.map((m) => [m.href, m])).values()].map((m) => (
                <Row key={m.href} href={m.href} title={m.from} under={m.quiz.full?.text} />
              ))}
            </ul>
          )}
          <button className="big-btn" onClick={again}>
            {onAgain ? "Five more" : "Once more"}
          </button>
        </div>
      )}
    </section>
  );
}

function VerbTable({ table, verb, onVerb, tab, onTab, say, saying, roma, lang }: Spoken & {
  table: NonNullable<Grammar["table"]>;
  verb: number;
  onVerb: (n: number) => void;
  tab: string | null;
  onTab: (id: string) => void;
}) {
  const [covered, setCovered] = useState(false);
  const [seen, setSeen] = useState<ReadonlySet<number>>(new Set());
  const v = table.verbs[verb] ?? table.verbs[0];
  const tabs = table.tabs.filter((t) => v.forms[t.id]);
  const now = tabs.find((t) => t.id === tab) ?? tabs[0];
  const change = (then: () => void) => {
    setSeen(new Set());
    then();
  };
  if (!now) return null;
  return (
    <section className="gram-table" aria-label={table.title}>
      <div className="chips" role="group" aria-label="Verb">
        {table.verbs.map((x, i) => (
          <button key={x.verb.text} className={`chip${x === v ? " active" : ""}`} aria-pressed={x === v} onClick={() => change(() => onVerb(i))}>
            <span lang={lang}>
              <Furi text={x.verb.text ?? ""} ruby={x.verb.ruby} />
            </span>
          </button>
        ))}
      </div>
      {table.tabs.length > 1 && (
        <div className="chips" role="group" aria-label="When">
          {tabs.map((t) => (
            <button key={t.id} className={`chip${t === now ? " active" : ""}`} aria-pressed={t === now} onClick={() => change(() => onTab(t.id))}>
              {t.title}
            </button>
          ))}
        </div>
      )}
      <p>
        <b lang={lang}>
          <Furi text={v.verb.text ?? ""} ruby={v.verb.ruby} />
        </b>
        , {v.en}. {v.kind}
      </p>
      <ul>
        {now.rows.map((r, i) => {
          const f = v.forms[now.id][i];
          const hidden = covered && !seen.has(i);
          return (
            <li key={r.name}>
              <span className="gram-who">
                <b lang={lang}>{r.name}</b>
                <small>{r.en}</small>
              </span>
              <button
                className={saying === f.say ? "on" : undefined}
                onClick={() => {
                  setSeen(new Set(seen).add(i));
                  say(f.say);
                }}
              >
                {hidden ? (
                  <>
                    <span aria-hidden="true">{f.whole ? "" : <Pieces pieces={f.pieces.filter((p) => !p.mark)} lang={lang} />}…</span>
                    <span className="sr-only">Covered. Say it, then tap to check.</span>
                  </>
                ) : (
                  <span className="target">
                    <Pieces pieces={f.pieces} lang={lang} />
                    {roma && <span className="romaji">{f.line.roma}</span>}
                  </span>
                )}
              </button>
            </li>
          );
        })}
      </ul>
      <button className="big-btn" aria-pressed={covered} onClick={() => change(() => setCovered(!covered))}>
        {covered ? "Show them all" : "Cover them and test yourself"}
      </button>
      {covered && <p className="dim small">Say each one aloud, then tap it to check.</p>}
    </section>
  );
}
