import type { Ref } from "react";
import Figure from "@/components/Figure";
import Icon from "@/components/Icon";
import { SceneArt } from "@/components/Scene";
import { COURSES, type CourseCode, coursePath } from "@/lib/course";
import { Target } from "@/components/Target";
import { deckFile, inlineMarkdown, play, playCard } from "@/lib/learn";
import { useRomaji } from "@/lib/romaji";
import type { CardAbout, ReviewCard } from "@/lib/types";

export const READ = 0;
export const HEAR = 1;
export const SAY = 2;

function Marked({ pieces }: { pieces: CardAbout["pieces"] }) {
  return (
    <>
      {pieces.map((p, i) => (p.mark ? <mark key={i}>{p.t}</mark> : <span key={i}>{p.t}</span>))}
    </>
  );
}

function Note({ text }: { text: string }) {
  return (
    <>
      {inlineMarkdown(text).map((x, i) => (x.b || x.i ? <i key={i}>{x.t}</i> : <span key={i}>{x.t}</span>))}
    </>
  );
}

/** Only the voice: the words, slower or written, are there for whoever asks. */
export function Ear({ onPlay, onWords }: { onPlay: (slow?: boolean) => void; onWords: () => void }) {
  return (
    <div className="review-ear">
      <button className="ear-btn" aria-label="Listen again" onClick={() => onPlay()}>
        <Icon name="sound" size={34} />
      </button>
      <span>
        <button className="linklike" onClick={() => onPlay(true)}>
          Slower
        </button>
        <button className="linklike" onClick={onWords}>
          Show the words
        </button>
      </span>
    </div>
  );
}

const ends = /[.!?…。！？]$/;

function task(card: ReviewCard, words: boolean, lang: CourseCode): string {
  if (card.stage === SAY) return `Say it in ${COURSES[lang].name}, then check`;
  if (card.stage === HEAR && !words) return "Listen. What does it mean?";
  return card.first ? "New. What could it mean?" : "Say what it means, then check";
}

/** One card, asked with as much help as it still needs: read and heard, only heard, or said from
 * the English. The answer shows how the sentence is built, with others like it. */
export default function ReviewFace({ card, lang, revealed, words, hint, onWords, onHint, answerRef }: {
  card: ReviewCard;
  lang: CourseCode;
  revealed: boolean;
  /** They asked to see a card they were to hear. */
  words: boolean;
  /** They asked how a card they were to say begins. */
  hint: boolean;
  onWords: () => void;
  onHint: () => void;
  answerRef: Ref<HTMLDivElement>;
}) {
  const { about, stage } = card;
  const [romaji] = useRomaji();
  const say = stage === SAY;
  const heard = stage === HEAR && !words && !revealed;
  const sentence = about?.kind === "sentence";
  const long = card.picture !== null || (say ? card.meaning_en.length > 18 : card.term.length > (lang === "ja" ? 7 : 18));
  const listen = (
    <button className="icon-btn" aria-label={`Listen: ${card.term}`} onClick={() => playCard(lang, card)}>
      <Icon name="sound" size={20} />
    </button>
  );
  // Japanese from the course is shown as in the lessons, its reading over the kanji.
  const reading = !card.line && card.reading && card.reading !== card.term && (
    <div className="review-reading" lang={lang}>
      {card.reading}
    </div>
  );
  const term = card.line ? (
    <Target t={card.line} showRoma={romaji === true} />
  ) : (
    <span lang={lang}>{revealed && sentence ? <Marked pieces={about.pieces} /> : card.term}</span>
  );
  const first = card.term.split(/\s+/);
  return (
    <section className="review-card">
      <span className="label">{revealed ? "Did you know it?" : task(card, words, lang)}</span>
      {card.picture && <SceneArt picture={card.picture} />}
      {heard ? (
        <Ear
          onPlay={(slow) => (slow ? play(lang, card.term, { slow, voice: card.picture?.voice }) : playCard(lang, card))}
          onWords={onWords}
        />
      ) : (
        <div className={`review-front${long ? " line" : ""}`}>
          {say ? <span>{card.meaning_en}</span> : term}
          {!say && listen}
        </div>
      )}
      {!say && !heard && reading}
      {say && about?.when && <p className="review-when">{about.when}</p>}
      {say && !revealed && first.length > 1 && (
        <p className="review-hint" aria-live="polite">
          {hint ? (
            <span lang={lang}>{first[0]} …</span>
          ) : (
            <button className="linklike" onClick={onHint}>
              How does it begin?
            </button>
          )}
        </p>
      )}
      {revealed && (
        <div className="review-back" ref={answerRef} tabIndex={-1}>
          {say ? (
            <>
              <div className="review-said">
                <b>{term}</b>
                {listen}
              </div>
              {reading}
            </>
          ) : (
            <b>{card.meaning_en}</b>
          )}
          {say && about && about.accept.length > 0 && (
            <p>
              Also right: <span lang={lang}>{about.accept.slice(0, 3).map((a) => (ends.test(a) ? a : `${a}.`)).join(" ")}</span>
            </p>
          )}
          {card.figure && <Figure pic={card.figure} />}
          {about?.new.map((n) => (
            <p key={n.t}>
              <b className="review-new" lang={lang}>
                {n.t}
              </b>{" "}
              {n.en}
            </p>
          ))}
          {card.example && (
            <p className="review-example">
              <span lang={lang}>{about && !sentence ? <Marked pieces={about.pieces} /> : card.example}</span>
              {about?.example_en && <span> {about.example_en}</span>}
            </p>
          )}
          {/* With the answer, not the question: in many decks the picture gives the word away. */}
          {card.image && <img className="deck-picture" src={deckFile(card.image)} alt="From your deck" />}
          {about?.pattern && (about.pattern.note || about.pattern.ref || about.pattern.alike.length > 0) && (
            <div className="review-pattern">
              <b>
                {about.pattern.title ? (
                  <>
                    <span lang={lang}>{about.pattern.title}</span> <small>{about.pattern.title_en}</small>
                  </>
                ) : (
                  about.pattern.title_en
                )}
              </b>
              {about.pattern.note && (
                <p>
                  <Note text={about.pattern.note} />
                </p>
              )}
              {about.pattern.alike.length > 0 && (
                <ul aria-label="You know these too">
                  {about.pattern.alike.map((a) => (
                    <li key={a.t}>
                      <span lang={lang}>{a.t}</span> <small>{a.en}</small>
                    </li>
                  ))}
                </ul>
              )}
              {about.pattern.ref && (
                <a className="review-how" href={coursePath(lang, `/grammar#${about.pattern.ref}`)}>
                  How it works
                </a>
              )}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
