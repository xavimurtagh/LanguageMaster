"use client";

import { type ReactNode, useCallback, useEffect, useRef, useState } from "react";
import HoldToTalk from "@/components/HoldToTalk";
import Icon from "@/components/Icon";
import Mouth from "@/components/Mouth";
import { type CourseCode, coursePath } from "@/lib/course";
import { audioUrl, playUrl, stopAudio } from "@/lib/learn";
import { chime } from "@/lib/sfx";
import { keep, kept, type Question, questions, today } from "@/lib/sounds";
import type { SoundCard, Voice } from "@/lib/types";
import { useRecorder } from "@/lib/useRecorder";

const PARTS = ["Hear it", "Which one?", "Make it", "In a line", "Hear yourself"];
const ENOUGH = 5; // of 6: guessing alone gets there once in nine times
const GAP_MS = 350;

/** One thing to hear: a text in a voice, or the learner's own recording. */
type Clip = { text: string; voice?: Voice; slow?: boolean } | { url: string };
type Speaker = { playing: string | null; broken: boolean; say: (name: string, clips: Clip[]) => Promise<void>; hush: () => void };

/** Plays clips one after the other and knows which button they belong to. */
function useSpeaker(lang: string, accent: string | null): Speaker {
  const [playing, setPlaying] = useState<string | null>(null);
  const [broken, setBroken] = useState(false);
  const turn = useRef(0);
  const hush = useCallback(() => {
    turn.current++;
    setPlaying(null);
    stopAudio();
  }, []);
  useEffect(() => hush, [hush]);
  const say = useCallback(
    async (name: string, clips: Clip[]) => {
      const mine = ++turn.current;
      setPlaying(name);
      setBroken(false);
      for (const [n, c] of clips.entries()) {
        if (n) await new Promise((r) => setTimeout(r, GAP_MS));
        if (turn.current !== mine) return;
        // At natural speed: the voices say single words more clearly than at a beginner's.
        const how = "url" in c ? c.url : audioUrl(lang, c.text, { variant: accent ?? undefined, voice: c.voice, slow: c.slow, fast: !c.slow });
        const end = await playUrl(how);
        if (turn.current !== mine) return;
        if (end === "broken") setBroken(true);
        if (end !== "heard") break;
      }
      setPlaying(null);
    },
    [lang, accent],
  );
  return { playing, broken, say, hush };
}

function Play({ on, onClick, icon = "sound", children }: { on: boolean; onClick: () => void; icon?: "sound" | "slow" | "me" | "again"; children: ReactNode }) {
  return (
    <button className={`sound-play${on ? " on" : ""}`} onClick={onClick}>
      <Icon name={icon} size={22} />
      <span>{children}</span>
    </button>
  );
}

/** The five parts of a sound, one to two minutes together. Nothing here judges what the learner says:
 * no check of rr was right often enough on real people (docs/SOUNDS.md). */
export default function SoundPractice({ card, lang }: { card: SoundCard; lang: CourseCode }) {
  const [part, setPart] = useState(0);
  const [done, setDone] = useState<"all" | "ears" | null>(null);
  const [days, setDays] = useState(0);
  const speaker = useSpeaker(lang, card.accent);
  const { hush } = speaker;
  const top = useRef<HTMLHeadingElement>(null);
  const moved = useRef(false);

  // A new part begins at its top; the first one is where they already are.
  useEffect(() => {
    if (!moved.current) return;
    window.scrollTo(0, 0);
    top.current?.focus({ preventScroll: true });
  }, [part, done]);

  const go = (to: number) => {
    moved.current = true;
    hush();
    setDone(null);
    setPart(to);
  };
  const finish = (how: "all" | "ears") => {
    moved.current = true;
    hush();
    const k = kept(card.id);
    const all = [...new Set([...k.days, today()])];
    keep(card.id, { ...k, days: all });
    setDays(all.length);
    setDone(how);
  };

  if (done)
    return (
      <section className="calm-end">
        <h2 ref={top} tabIndex={-1}>
          That&apos;s it for today
        </h2>
        <p>
          {done === "ears"
            ? "Hearing the difference comes first, and it grows with a little practice every day. Your mouth can wait."
            : "Few people get this one in a day. Come back tomorrow for another minute."}
        </p>
        <p className="dim">
          {days === 1 ? "First day of practice." : `${days} days of practice.`} {card.promise}
        </p>
        <a className="button primary big-btn" href={coursePath(lang, "/speak")}>
          Back to Speak
        </a>
        <button className="big-btn" onClick={() => go(done === "ears" ? 2 : 0)}>
          {done === "ears" ? "Go on anyway" : "Once more"}
        </button>
      </section>
    );

  const title = (text: string) => (
    <h2 ref={top} tabIndex={-1}>
      {text}
    </h2>
  );
  const [it, other] = card.pairs[0];
  const next = (
    <button className="primary big-btn" onClick={() => (part === PARTS.length - 1 ? finish("all") : go(part + 1))}>
      {part === PARTS.length - 1 ? "Finish for today" : `Next: ${PARTS[part + 1]}`}
    </button>
  );

  return (
    <>
      <nav className="sound-parts" aria-label="Parts of this practice">
        {PARTS.map((name, n) => (
          <button key={name} aria-label={`${n + 1}. ${name}`} aria-current={n === part ? "step" : undefined} onClick={() => go(n)}>
            {n + 1}
          </button>
        ))}
      </nav>

      {part === 0 && (
        <>
          {title(card.title)}
          <p>{card.promise}</p>
          <div className="sound-pair">
            {[other, it].map((w) => (
              <Play key={w.text} on={speaker.playing === w.text} onClick={() => void speaker.say(w.text, [{ text: w.text }])}>
                <b lang={lang}>{w.text}</b> <small>{w.en}</small>
              </Play>
            ))}
          </div>
          <Play icon="again" on={speaker.playing === "both"} onClick={() => void speaker.say("both", [{ text: other.text }, { text: it.text }])}>
            One after the other
          </Play>
          <Mouth
            label="A mouth from the side: the tip of the tongue just behind the top teeth, loose, shaking in the air."
            move={speaker.playing === it.text ? "flutter" : speaker.playing === other.text ? "tap" : null}
          />
          <dl className="sound-about">
            <dt>Sounds like</dt>
            <dd>{card.like}</dd>
            <dt>Your mouth</dt>
            <dd>{card.how}</dd>
            <dt>Remember</dt>
            <dd>{card.hook}</dd>
          </dl>
          {next}
        </>
      )}
      {part === 1 && (
        <>
          {title("Which one did you hear?")}
          <Ears card={card} lang={lang} speaker={speaker} next={next} onEnough={() => finish("ears")} />
        </>
      )}
      {part === 2 && <Make card={card} lang={lang} speaker={speaker} next={next} title={title} />}
      {part === 3 && (
        <>
          {title("Say it in a line")}
          <p>Slowly first. Keep the line moving, even if one of them doesn&apos;t roll.</p>
          <HearYourself lang={lang} speaker={speaker} items={[{ show: card.line, en: card.line_en, model: [card.line] }]} />
          {next}
        </>
      )}
      {part === 4 && (
        <>
          {title("Hear yourself")}
          <p>Say both words in one go. Then listen to the voice and to yourself: are your two words as different as the voice&apos;s?</p>
          <HearYourself
            lang={lang}
            speaker={speaker}
            items={card.pairs.map(([a, b]) => ({ show: `${b.text}, ${a.text}`, en: `${b.en} / ${a.en}`, model: [b.text, a.text] }))}
          />
          {next}
        </>
      )}
      {speaker.broken && (
        <p className="error-text" role="alert">
          That sound didn&apos;t play. Check your connection and tap it again.
        </p>
      )}
    </>
  );
}

/** Six quick ones. This judges the learner's ears, not their mouth: what was played is known. */
function Ears({ card, lang, speaker, next, onEnough }: { card: SoundCard; lang: string; speaker: Speaker; next: ReactNode; onEnough: () => void }) {
  const [round, setRound] = useState<Question[] | null>(null);
  const [at, setAt] = useState(0);
  const [picked, setPicked] = useState<string | null>(null);
  const [right, setRight] = useState(0);
  const onward = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (picked) onward.current?.focus();
  }, [picked]);

  const hear = (q: Question) => void speaker.say("question", [{ text: q.text, voice: q.voice }]);
  const start = () => {
    const six = questions(card);
    setRound(six);
    setAt(0);
    setRight(0);
    setPicked(null);
    hear(six[0]);
  };
  if (!round)
    return (
      <>
        <p>Six quick ones, in two voices. First the words alone, then inside a sentence.</p>
        <button className="primary big-btn" onClick={start}>
          Play the first one
        </button>
      </>
    );
  if (at === round.length)
    return (
      <>
        <p className="sound-score" role="status">
          You heard {right} of {round.length}.
        </p>
        {right >= ENOUGH ? (
          <>
            <p>Your ears have it. Now your mouth.</p>
            {next}
          </>
        ) : (
          <>
            <p>It&apos;s hard to make a sound you can&apos;t hear yet, so this is enough for today. Try six more, or come back tomorrow.</p>
            <button className="primary big-btn" onClick={start}>
              Six more
            </button>
            <button className="big-btn" onClick={onEnough}>
              Finish for today
            </button>
          </>
        )}
      </>
    );
  const q = round[at];
  const pick = (text: string) => {
    const ok = text === q.answer.text;
    speaker.hush();
    setPicked(text);
    if (ok) setRight(right + 1);
    chime(ok ? "right" : "wrong");
  };
  const mark = (text: string) => (!picked ? "" : text === q.answer.text ? " right" : text === picked ? " wrong" : "");
  return (
    <>
      <p className="dim">
        {at + 1} of {round.length}
      </p>
      <Play icon="again" on={speaker.playing === "question"} onClick={() => hear(q)}>
        Play it again
      </Play>
      <div className="sound-options">
        {q.options.map((w) => (
          <button key={w.text} className={`option${mark(w.text)}`} disabled={picked !== null} onClick={() => pick(w.text)}>
            <b lang={lang}>{w.text}</b> <small>{w.en}</small>
            {mark(w.text) && <Icon name={mark(w.text) === " right" ? "check" : "cross"} size={22} />}
          </button>
        ))}
      </div>
      <div role="status">
        {picked && (
          <p>
            {picked === q.answer.text ? "Yes: " : "It was "}
            <b lang={lang}>{q.answer.text}</b> ({q.answer.en}).
          </p>
        )}
      </div>
      {picked && (
        <>
          <Play on={speaker.playing === "compare"} onClick={() => void speaker.say("compare", [{ text: q.text, voice: q.voice }, { text: q.other, voice: q.voice }])}>
            This one, then the other
          </Play>
          <button
            ref={onward}
            className="primary big-btn"
            onClick={() => {
              setPicked(null);
              setAt(at + 1);
              if (round[at + 1]) hear(round[at + 1]);
              else speaker.hush();
            }}
          >
            {at + 1 < round.length ? "Next one" : "How did I do?"}
          </button>
        </>
      )}
    </>
  );
}

/** One instruction for the mouth and its words. They move on when they feel ready, which may take days. */
function Make({ card, lang, speaker, next, title }: { card: SoundCard; lang: string; speaker: Speaker; next: ReactNode; title: (text: string) => ReactNode }) {
  const [step, setStep] = useState(() => Math.min(kept(card.id).step, card.steps.length - 1));
  const s = card.steps[step];
  const to = (n: number) => {
    speaker.hush();
    keep(card.id, { ...kept(card.id), step: n });
    setStep(n);
  };
  return (
    <>
      {title("Make it")}
      <section className="sound-step" aria-label={`Step ${step + 1} of ${card.steps.length}: ${s.title}`}>
        <p className="dim">
          Step {step + 1} of {card.steps.length}
        </p>
        <h3>{s.title}</h3>
        <p>{s.how}</p>
      </section>
      <HearYourself
        key={step}
        lang={lang}
        speaker={speaker}
        items={[...(s.say ? [{ show: s.say, en: "", model: [] }] : []), ...s.words.map((w) => ({ show: w.text, en: w.en, model: [w.text] }))]}
      />
      <p className="dim">One step a day is plenty. Go to the next when this one works most of the time; the app remembers where you are.</p>
      <div className="sound-steps">
        <button disabled={step === 0} onClick={() => to(step - 1)}>
          Step back
        </button>
        <button disabled={step === card.steps.length - 1} onClick={() => to(step + 1)}>
          Next step
        </button>
      </div>
      {next}
    </>
  );
}

type Item = { show: string; en: string; model: string[] }; // `model`: what the voice says; a noise has none

/** The voice and the learner side by side, one tap for each. The recording stays in this page. */
function HearYourself({ items, lang, speaker }: { items: Item[]; lang: string; speaker: Speaker }) {
  const [at, setAt] = useState(0);
  const [mine, setMine] = useState<string | null>(null);
  const url = useRef<string | null>(null);
  const { hush, playing, say } = speaker;
  const replace = useCallback((to: string | null) => {
    if (url.current) URL.revokeObjectURL(url.current);
    url.current = to;
    setMine(to);
  }, []);
  useEffect(() => () => void (url.current && URL.revokeObjectURL(url.current)), []);
  const recorder = useRecorder(useCallback((audio, type) => replace(URL.createObjectURL(new Blob([audio], { type }))), [replace]));
  const item = items[at];
  const voice = item.model.map((text) => ({ text }));

  return (
    <div className="sound-say">
      {items.length > 1 && (
        <div className="sound-words" role="group" aria-label="What to say">
          {items.map((i, n) => (
            <button
              key={i.show}
              className={`chip${n === at ? " active" : ""}`}
              aria-pressed={n === at}
              lang={lang}
              onClick={() => {
                recorder.cancel();
                hush();
                replace(null);
                setAt(n);
              }}
            >
              {i.show}
            </button>
          ))}
        </div>
      )}
      <p className="sound-target">
        <b lang={lang}>{item.show}</b>
        {item.en && <span className="dim">{item.en}</span>}
      </p>
      {voice.length > 0 && (
        <div className="sound-two">
          <Play on={playing === "voice"} onClick={() => void say("voice", voice)}>
            The voice
          </Play>
          <Play icon="slow" on={playing === "slow"} onClick={() => void say("slow", voice.map((c) => ({ ...c, slow: true })))}>
            Slower
          </Play>
        </div>
      )}
      <HoldToTalk recorder={recorder} label={mine ? "Record again" : "Tap and say it"} quiet={mine !== null} />
      {recorder.error && (
        <p className="error-text" role="alert">
          {recorder.error}
        </p>
      )}
      <div role="status">{mine && !recorder.recording && <p>Got it. Now listen to yourself.</p>}</div>
      {mine && !recorder.recording && (
        <div className="sound-two">
          <Play icon="me" on={playing === "you"} onClick={() => void say("you", [{ url: mine }])}>
            You
          </Play>
          {voice.length > 0 && (
            <Play icon="again" on={playing === "two"} onClick={() => void say("two", [...voice, { url: mine }])}>
              The voice, then you
            </Play>
          )}
        </div>
      )}
      <p className="dim small">Only you hear this. It isn&apos;t sent anywhere, and it is gone when you leave the page.</p>
    </div>
  );
}
