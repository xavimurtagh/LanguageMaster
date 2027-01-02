import type { JaCheck } from "@/lib/answers";

export interface RubySeg {
  t: string;
  furi: string | null;
  roma: string | null;
}

export interface Correction {
  original: string;
  corrected: string;
  explanation: string;
  error_type: string;
}

export interface VocabItem {
  term: string;
  reading: string | null;
  meaning_en: string;
  example: string;
}

export interface Timing {
  stt_ms?: number;
  first_token_ms?: number;
  reply_ms?: number;
  first_audio_ms?: number;
  total_ms?: number;
}

export type ServerMessage =
  | { type: "greeting"; text: string; ruby?: RubySeg[] }
  | { type: "ready" }
  | { type: "stt"; text: string }
  | { type: "reply_delta"; text: string }
  | { type: "reply"; text: string; ruby?: RubySeg[] }
  | {
      type: "analysis";
      corrections: Correction[];
      new_vocab: VocabItem[];
      cards_added: string[];
      level_estimate: string | null;
      suggested_level: string | null;
    }
  | ({ type: "timing" } & Timing)
  | {
      type: "scenario_progress";
      goals_met: number[];
      total: number;
      complete: boolean;
    }
  | { type: "error"; message: string };

export interface Scenario {
  id: string;
  title: string;
  emoji: string;
  min_level: string;
  setting: string;
  learner_role: string;
  goals: string[];
}

export interface ChatMessage {
  role: "me" | "buddy" | "sys";
  text: string;
  ruby?: RubySeg[];
  streaming?: boolean;
}

export interface Health {
  mode: string;
  languages: Record<string, string>;
  levels: string[];
}

/** A regional form of a language, e.g. the Spanish of Spain ("es-ES"). */
export interface Variant {
  code: string;
  region: string;
}

/** The learner's variant of a course; all empty for a language without variants. */
/** A woman or a man to pick from; the numbered ones are other people in scenes and stories. */
export type Voice = "f" | "m" | "f2" | "f3" | "m2" | "m3";

/** A line of the phrasebook, with what people may say back. */
export type BookPhrase = {
  line: LText;
  en: string;
  /** English pieces, and words of the language between them. */
  note: ({ t: string } | LText)[] | null;
  hear: { line: LText; en: string }[];
  kept: boolean; // the learner has it in their cards
};
export type BookSection = { id: string; title: LText; title_en: string; pics: string[]; phrases: BookPhrase[] };
export type Book = VariantState & { lang: string; sections: BookSection[]; numbers: { figure: string; line: LText }[] };

/** English, or words of the language with furigana, in a note of the grammar page. */
export type Rich = { t: string; b?: boolean; i?: boolean; lang?: string; ruby?: RubySeg[] | null }[];
export type GapQuestion = Extract<LessonItem, { kind: "choose" }>;
export type MarkedText = LText & { mark: boolean };
/** A sentence of the lessons with one word marked, and the same one as a question. */
export type GrammarLine = { unit: number; line: LText; en: string; pieces: MarkedText[]; quiz: GapQuestion };
export type GrammarNote = {
  id: string;
  title: string;
  name: Rich;
  ask: string; // what it lets you say
  unit: { id: string; order: number; title: string; title_en: string; lesson: string };
} & (
  | { met: true; body: Rich; examples: { line: LText; en: string }[]; quiz: GapQuestion[] }
  | { met: false; locked: boolean }
);
export type GrammarPair = {
  id: string;
  title: string;
  name: Rich;
  notes: string[];
  ask: string;
  trap: Rich;
  sides: { name: LText; when: string; lines: GrammarLine[] }[];
};
export type VerbForm = { say: string; whole: boolean; line: LText; pieces: MarkedText[] };
export type Grammar = VariantState & {
  lang: string;
  met: number;
  topics: { title: string; notes: GrammarNote[] }[];
  pairs: GrammarPair[];
  words: { word: LText; jobs: ({ does: string; note: string | null } & GrammarLine)[] }[];
  table: {
    title: string;
    intro: Rich;
    about: string;
    tabs: { id: string; title: string; says: string; rows: { name: string; en: string; note: string }[] }[];
    verbs: { verb: LText; en: string; kind: string; forms: Record<string, VerbForm[]> }[];
  } | null;
  order: { title: string; intro: Rich; lines: { line: LText; en: string; pieces: { line: LText; en: string }[] }[] } | null;
};

export type SoundWord = { text: string; en: string };
/** A sound to practise: how it is made, two words that differ only there, and what to try, from easy to hard. */
export type SoundCard = {
  id: string;
  title: string;
  promise: string;
  like: string;
  how: string;
  hook: string;
  accent: string | null; // whose voices say it, if not the learner's own variant
  pairs: [SoundWord, SoundWord][]; // the sound itself comes first
  frames: string[]; // sentences for either word, at {}
  steps: { title: string; how: string; say: string; words: SoundWord[] }[];
  line: string;
  line_en: string;
};
export type Sounds = VariantState & { lang: string; sounds: SoundCard[] };

export interface VariantState {
  variant: string | null;
  variant_chosen: boolean;
  variants: Variant[];
  /** The voice this course uses until the learner picks one. */
  voice: Voice;
}

export interface Profile extends VariantState {
  level: string;
  summary: string | null;
  onboarded: boolean;
  suggested_level: string | null;
}

export interface ReviewCard {
  id: number;
  term: string;
  reading: string | null;
  meaning_en: string;
  example: string;
  due: string;
  /** A line kept from a story comes back with its picture. */
  picture: (Picture & { voice: Voice }) | null;
  /** A number or a time, drawn: comes with the answer. */
  figure: string | null;
  /** Files that came with a card from the learner's own Anki deck. */
  image: string | null;
  sound: string | null;
  /** How much help is left: 0 read and heard, 1 only heard, 2 said from the English. */
  stage: 0 | 1 | 2;
  /** Never met before, not in a lesson either. */
  first: boolean;
  /** What the course knows about it; null for the learner's own Anki cards and words from talks. */
  about: CardAbout | null;
  /** A phrase with a picture: the course shows it whole, in place of `term`. */
  phrase: PhraseCard | null;
  /** Japanese from the course, with its furigana and romaji. */
  line: LText | null;
}

export type Mood = "happy" | "sad" | "shock" | "angry" | "tired" | "love" | "unsure";
/** The drawn hint of a phrase card; `shows` names files in public/pics. */
export type CardPicture = Picture & { mood: Mood; shows: string[] };
export interface PhraseCard {
  id: string;
  line: LText & { text: string };
  en: string;
  words: (LText & { text: string; en: string })[];
  cue: string;
  note: string | null;
  swaps: (LText & { text: string; en: string })[];
  picture: CardPicture;
  voice: Voice;
}
/** What the cards hold today. */
export interface CardsToday {
  due: number;
  new: number;
  peek: CardPicture | null;
}

export interface CardAbout {
  kind: "sentence" | "word";
  /** The sentence (of a word: its example) in pieces, the part to notice marked. */
  pieces: { t: string; mark?: boolean }[];
  /** When it is said, if the English alone doesn't tell. */
  when: string;
  example_en: string;
  new: { t: string; en: string }[];
  accept: string[];
  /** What it shares with others, and those of them the learner has met. */
  pattern: { title: string | null; title_en: string; note: string; /** Its note on the grammar page. */ ref?: string; alike: { t: string; en: string }[] } | null;
}

export type Pace = "calm" | "steady" | "fast";

/** Where a learner stands in Review, by their own answers. */
export interface Standing {
  understand: number;
  say: number;
  /** Phrases with a picture beyond today's. */
  phrases: number;
  waiting: number;
  more: number;
  pace: Pace;
  paces: Record<Pace, number>;
}

export type CardPart = "term" | "reading" | "meaning" | "example";

/** One kind of card in an uploaded Anki deck, and our guess at which field is what. */
export interface AnkiKind {
  id: string;
  name: string;
  count: number;
  fields: { name: string; samples: { text: string; reading: string }[] }[];
  guess: Record<CardPart, number | null>;
  pictures: boolean;
  sounds: boolean;
  started: number;
}

export interface AnkiDeck {
  id: number;
  name: string;
  cards: number;
  waiting: number;
}

export interface GlossItem {
  term: string;
  reading: string | null;
  meaning_en: string;
}

export interface ReadingQuestion {
  question: string;
  options: string[];
  answer: number;
}

export interface ReadingText {
  id: number;
  language: string;
  level: string;
  kind: "story" | "adapted";
  topic: string | null;
  title: string;
  created_at: string;
  paragraphs: string[];
  glossary: GlossItem[];
  questions: ReadingQuestion[];
  ruby: RubySeg[][] | null;
  proofread?: Proofread;
}

export interface ProofreadFix {
  original: string;
  corrected: string;
  why: string;
  by: "rule" | "proofreader";
}

export interface Proofread {
  fixes: ProofreadFix[];
  questions_translated: boolean;
  rejected?: number;
  sense_ok?: boolean | null;
  sense_problem?: string;
  rewrites?: number;
  translation?: string;
}

export interface ReadingSummary {
  id: number;
  level: string;
  kind: "story" | "adapted";
  topic: string | null;
  title: string;
  created_at: string;
}

export interface Gloss {
  term: string;
  reading: string | null;
  meaning_en: string;
  note: string;
}

export interface Topics {
  daily: string;
  suggestions: string[];
}

export interface ActivityDay {
  date: string;
  turns: number;
  reviews: number;
  texts: number;
  lessons: number;
  listens: number;
}

export interface FocusArea {
  error_type: string;
  count: number;
  examples: { original: string; corrected: string }[];
}

export interface JournalEntry {
  session_id: string;
  started_at: string;
  ended_at: string;
  scenario: string | null;
  turns: number;
  corrections: number;
}

export interface ProgressData {
  today: string;
  activity: ActivityDay[];
  days_active_7: number;
  days_active_30: number;
  totals: {
    turns: number;
    sessions: number;
    texts: number;
    cards: number;
    cards_established: number;
    cards_due: number;
    missions: number;
    /** Seconds of talk heard in Listen. */
    listened: number;
  };
  retention: { reviews: number; recalled: number; rate: number | null };
  level_history: { level: string; source: string; changed_at: string }[];
  focus: FocusArea[];
  missions: { scenario: string; completed_at: string }[];
  journal: JournalEntry[];
  pronunciation?: {
    attempts: number;
    clear_words: number;
    total_words: number;
    issues: { id: string; title: string; count: number }[];
  };
}

// ---------------------------------------------------------------- pronunciation

export interface PronIssue {
  id: string;
  title: string;
  tip: string;
  words?: string[];
  drills: string[];
  count?: number;
}

export interface PronWord {
  text: string;
  status: "good" | "close" | "unclear" | null;
  issues: string[];
  sounds: string[];
}

export interface PronAssessment {
  lang: string;
  text: string;
  heard: string;
  method: "sounds+words" | "words" | "beats";
  clear: number;
  total: number;
  words: PronWord[];
  issues: PronIssue[];
}

export interface PronPractice {
  method: PronAssessment["method"];
  summary: { attempts: number; clear_words: number; total_words: number };
  weak: PronIssue[];
  drills: PronIssue[];
  from_conversation: string[];
  from_deck: string[];
}

// ---------------------------------------------------------------- accounts

export interface Me {
  mode: "accounts" | "single";
  username: string | null;
  is_guest: boolean;
  has_data: boolean;
  key: string; // tells accounts apart in this browser, and says nothing else
  created_at?: string;
  recovery_code?: string; // only right after register / recover
}

// ---------------------------------------------------------------- learn path

export interface LText {
  text: string | null;
  lang: string;
  roma?: string | null;
  ruby?: RubySeg[]; // furigana, for Japanese with kanji
  audio?: string | null;
  en?: string;
  big?: boolean;
  voice?: Voice; // who says it, in a scene or story
  by?: Voice; // who reads it, unless the learner has picked a voice
  fast?: boolean; // heard at natural speed
  pic?: string; // a number or a time to draw (components/Figure.tsx)
}

export interface LessonItemBase {
  id: string;
  skill: string;
  instruction?: string;
  prompt?: LText;
  term?: string;
  explain?: string;
  full?: LText;
  pic?: string; // shown with the answer, as a reminder
}

export type DayTime = "morning" | "afternoon" | "night";
export type SceneArtName = "doorstep" | "street" | "cafe" | "day" | "party" | "station" | "school" | "konbini" | "hotel" | "home" | "office" | "concert" | "cinema" | "onsen" | "plain";
/** One picture: a place and one or two people, `speaker` being the one who talks. */
export type Picture = { art: SceneArtName; time: DayTime | null; who: string[]; speaker: string; mood?: Mood | null };
export type SceneLine = LText & {
  speaker: string;
  en: string;
  time: DayTime | null;
  parts?: { t: string; en?: string; term?: string }[]; // with `en`: can be tapped; `term`: a new word
};
/** A conversation whose next turn depends on what the learner says; the server decides. */
export type MissionTurn = LText & { id: string; speaker: string; en: string; say: string; reply: LText; go: string };

/** A talk's own sound: how long it is and when each line begins. */
export type TalkSound = { key: string; seconds: number; starts: number[] };
/** Something the learner has met, to be heard without its text. */
export type Talk = {
  id: string;
  kind: "scene" | "talk" | "story";
  title: string;
  setting: string;
  unit: number;
  lines: (LText & { speaker: string; en: string; picture: Picture })[];
  sound: TalkSound | null; // null: nobody has heard it before, so it has to be made
};
export type ListenRound = { lang: string; variant: string | null; natural: boolean; talks: Talk[] };

export type LessonInfo =
  | { type: "word"; term: string; ruby?: RubySeg[] | null; roma: string | null; meaning: string; example: string; example_ruby?: RubySeg[] | null; example_roma: string | null; example_en: string; note?: string | null; form?: string | null; pic?: string; example_voice?: Voice }
  | { type: "pictures"; title: string; note: string | null; rows: (LText & { en: string; pic: string; kanji?: string })[] }
  | { type: "kanji"; kanji: string; meaning: string; readings: string; words: string[] }
  | { type: "grammar"; title: string; body: string; examples: (LText & { en: string })[] }
  | { type: "dialogue"; title: string; lines: (LText & { speaker: string; en: string })[] }
  // `listen`: heard before it is read; `read`: the text, whose words can be tapped. `natural`: the scene again, as people really say it.
  | { type: "scene"; title: string; setting: string; art: SceneArtName; lines: SceneLine[]; glossed: { text: string; en: string }[]; listen?: boolean; read?: boolean; natural?: boolean }
  | { type: "panel"; picture: Picture; voice: Voice; line: LText & { en: string }; glossed: { text: string; en: string }[] }
  | { type: "kana-set"; title: string; body: string; script: string; grid: { kana: string; romaji: string }[] }
  | { type: "kana"; kana: string; romaji: string; mnemonic: string };

export type LessonItem =
  | (LessonItemBase & { kind: "info"; info: LessonInfo })
  | (LessonItemBase & {
      kind: "choose";
      choices: LText[];
      answer: number;
      enough?: boolean; // one right answer and the word needs no more questions
      guess?: boolean; // not taught yet: its card follows, and is dropped if the guess is right
      form?: string | null; // about its verb form, in case the card is dropped
      context?: LText; // the sentence it was met in
      line?: number; // in a replay: the line it asks about
    })
  | (LessonItemBase & { kind: "tiles"; tiles: string[]; tile_ruby?: Record<string, RubySeg[]>; answer: string[]; lang: string })
  // `also`: the other variant's way of saying it, right but answered with a note. `check`: in a saved lesson.
  | (LessonItemBase & { kind: "type"; accepted: string[]; also?: string[]; answer_lang: string; check?: JaCheck })
  // `cue`: someone speaks to the learner, whose turn it is; `after` is what they say back.
  // `recall`: said from memory, about `pictures`; the words show only when asked for.
  | (LessonItemBase & { kind: "speak"; cue?: LText & { speaker: string }; after?: LText; recall?: boolean; pictures?: Picture[] })
  | (LessonItemBase & {
      kind: "replay"; // an early unit again, in one go
      scenes: { setting: string; art: SceneArtName; lines: SceneLine[] }[];
    })
  | (LessonItemBase & {
      kind: "mission";
      unit: string;
      setting: string;
      art: SceneArtName;
      glossed: { text: string; en: string }[];
      goals: { text: string; at: string }[];
      again: string;
      turns: MissionTurn[];
      ending: LText & { speaker: string; en: string };
    });

export interface Lesson {
  lang: string;
  variant?: string | null;
  item: string;
  title: string;
  unit?: { id: string; order: number; title: string; title_en: string };
  story?: { title_en: string };
  /** Then and now: the first time. `helped`: lines they needed explained, null if that wasn't counted. */
  then?: { at: string; lines: number; helped: number | null };
  items: LessonItem[];
}

/** Why someone learns; see lib/goals.ts. */
export type GoalId = "travel" | "family" | "work" | "media" | "fun";

export interface Goal {
  id: GoalId;
  /** The units that help it most, in course order. */
  units: string[];
  stories: StoryShelfItem[];
}

export interface StoryShelfItem {
  id: string;
  title: string;
  title_en: string;
  about: string;
  picture: Picture;
  /** A side trip for learners with this goal. */
  goal: GoalId | null;
  done: boolean;
  unit: { id: string; order: number; title: string; finished: boolean };
  locked: boolean;
}

export interface CheckResult {
  verdict: "correct" | "almost" | "wrong";
  expected: string;
  note: string;
  romaji?: string | null;
}

export interface CourseLesson {
  id: string;
  title: string;
  done: boolean;
  skipped: boolean;
  best: number | null;
}

export type CourseNode =
  | { type: "unit"; id: string; order: number; level: string; title: string; title_en: string; can_do: string; lessons: CourseLesson[]; done: number; total: number; stamped_at: string | null; locked: boolean; known: boolean; skipped: boolean }
  | { type: "kana"; id: string; title: string; script: string; chars: string[]; count: number; done: number; total: number; best: number | null; stamped_at: string | null; known: boolean; skipped: boolean };

export interface Course extends VariantState {
  lang: string;
  path: CourseNode[];
  /** The learner's local date (YYYY-MM-DD) and their days with any practice in the last 7. */
  today: string;
  practised: string[];
  plan: Plan;
  /** Placed past the free units: the one more they get free. Once used, it no longer moves. */
  gift: { unit: string; used: boolean } | null;
  /** An early unit to hear again at full speed, opened by finishing the unit `after`. */
  then: { unit: string; after: string; done: boolean } | null;
  /** Minutes of talk they have met, ready for Listen; null while there is too little. */
  listen: number | null;
  /** Whether this course has a phrasebook yet. */
  phrasebook: boolean;
  /** How many grammar notes they have met and can look up. */
  grammar: number;
  /** Null until they say why they are learning. */
  goal: Goal | null;
  recommended:
    | { type: "kana"; id: string; title: string }
    | { type: "unit"; id: string; title: string; lesson: string; lesson_title: string; locked: boolean }
    | null;
}

export type Plan = "free" | "plus";

/** /api/billing/offer: what the paywall needs. */
export interface Offer {
  lang: string;
  plan: Plan;
  free_units: number;
  /** The number of the one more unit this learner has free, if any. */
  gift_unit: number | null;
  total_units: number;
  guest: boolean;
  payments: boolean;
  paddle?: {
    environment: "sandbox" | "production";
    client_token: string;
    prices: { one: Record<"year" | "month", string>; both?: Record<"year" | "month", string> };
    custom_data: { user_id: string };
  };
}

/** Where a learner stands after finishing a lesson (from /api/learn/complete). */
export interface LessonPlace {
  done: number;
  total: number;
  can_do: string | null;
  /** This lesson finished the unit (or kana set) for the first time. */
  stamped_now: boolean;
  stamped_at: string | null;
}

/** One step of the placement test: a question, or what the learner already knows. */
export interface PlacementStep {
  item: LessonItem | null;
  asked: number;
  most: number;
  known: string[] | null;
}
