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

export interface CanDoItem {
  id: string;
  level: string;
  text: string;
}

export interface OnboardingInfo {
  can_do: CanDoItem[];
  prompts: { prompt: string; hint: string }[];
  goals: Record<string, string>;
}

export interface OnboardingResult {
  ok: boolean;
  level: string;
  can_do_level: string;
  sample_level: string | null;
  summary: string | null;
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

export interface Profile {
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
}
