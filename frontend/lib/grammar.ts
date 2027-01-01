import { SMALL, forms, words } from "@/lib/phrasebook";
import type { GapQuestion, Grammar, GrammarNote, LText, Rich } from "@/lib/types";

const text = (r: Rich) => r.map((p) => `${p.t} ${p.ruby?.map((s) => s.furi ?? s.t).join("") ?? ""}`).join(" ");

/** What people call it in school, for those who know the name; the notes avoid these words. */
const CALLED: Record<string, string> = {
  "es-04/0": "gender article articles masculine feminine", "es-10/0": "adjective adjectives agreement plural",
  "es-10/1": "demonstrative that those", "es-07/0": "present tense conjugation regular", "es-07/1": "present tense conjugation regular",
  "es-12/0": "reflexive verbs", "es-12/1": "stem changing irregular verbs", "es-13/0": "preterite past tense", "es-13/1": "preterite past tense",
  "es-14/0": "preterite irregular past went was", "es-14/1": "preterite irregular past had did", "es-15/0": "imperfect past tense used to",
  "es-15/1": "imperfect preterite past", "es-19/2": "present perfect participle", "es-18/0": "gerund progressive continuous ing",
  "es-18/1": "direct object pronoun pronouns", "es-21/1": "object pronoun pronouns", "es-21/2": "indirect object pronoun pronouns",
  "es-22/0": "imperative command commands", "es-22/1": "imperative command commands", "es-22/2": "imperative command commands formal",
  "es-11/0": "future going", "es-20/2": "possessive", "es-17/0": "comparative than", "es-17/1": "comparative than",
  "ja-01/0": "topic particle be", "ja-02/0": "particle question", "ja-03/0": "demonstrative", "ja-03/1": "particle possessive",
  "ja-05/0": "particle object verbs present future tense", "ja-05/1": "particle time", "ja-06/0": "particle there is exist", "ja-07/0": "adjective adjectives",
  "ja-07/1": "particle like want", "ja-08/0": "counter counters", "ja-09/0": "past tense", "ja-09/1": "invite lets",
  "ja-10/0": "te form request imperative", "ja-10/1": "te form progressive continuous ing", "ja-11/0": "te form permission can",
  "ja-12/0": "dictionary form plain casual informal", "ja-13/0": "past tense plain experience ever", "ja-13/1": "want tai", "ja-14/0": "comparative than",
  "ja-14/1": "superlative",
};

export type FormFound = { verb: LText; verbEn: string; form: LText; tab: string; who: string; whoEn: string; index: number };

/** Notes with all of what was typed, those not met yet last; and the verb a form belongs to. */
export function lookUp(g: Grammar, typed: string): { notes: GrammarNote[]; verbs: FormFound[] } {
  const asked = words(typed);
  const telling = asked.filter((w) => !SMALL.has(w));
  const wanted = telling.length ? telling : asked;
  if (!wanted.length) return { notes: [], verbs: [] };
  const japanese = (w: string) => /[\u3040-\u30ff\u4e00-\u9fff]/.test(w);
  const score = (n: GrammarNote): number => {
    const first = words(`${text(n.name)} ${n.title} ${n.ask} ${CALLED[n.id] ?? ""}`);
    const rest = n.met ? words([text(n.body), ...n.examples.flatMap((e) => [...forms(e.line), e.en])].join(" ")) : [];
    const has = (among: string[], w: string) => among.some((x) => x.startsWith(w)) || (japanese(w) && among.join("").includes(w));
    if (!wanted.every((w) => has(first, w) || has(rest, w))) return 0;
    return 1 + wanted.filter((w) => has(first, w)).length + (n.met ? 0.5 : 0);
  };
  const notes = g.topics
    .flatMap((t) => t.notes)
    .map((n) => ({ n, s: score(n) }))
    .filter((x) => x.s > 0)
    .sort((a, b) => b.s - a.s)
    .map((x) => x.n);
  const whole = asked.join("");
  const verbs: FormFound[] = [];
  g.table?.verbs.forEach((v, index) =>
    g.table?.tabs.forEach((t) =>
      v.forms[t.id]?.forEach((f, i) => {
        if (forms(f.line).some((x) => words(x).join("") === whole))
          verbs.push({ verb: v.verb, verbEn: v.en, form: f.line, tab: t.id, who: t.rows[i].name, whoEn: t.rows[i].en, index });
      }),
    ),
  );
  return { notes, verbs };
}

export type Question = { quiz: GapQuestion; href: string; from: string };

export function shuffled<T>(list: readonly T[]): T[] {
  const out = [...list];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

/** The choices in a new order, so the place of the right one can't be learned. */
export function dealt(q: GapQuestion): GapQuestion {
  const order = shuffled(q.choices.map((_, i) => i));
  return { ...q, choices: order.map((i) => q.choices[i]), answer: order.indexOf(q.answer) };
}

/** A few questions from different places, the pairs first: telling things apart is what a single note can't train. */
export function mix(g: Grammar, many = 5): Question[] {
  const pairs = g.pairs.map((p) => p.sides.flatMap((s) => s.lines).map((l) => ({ quiz: l.quiz, href: `#pair-${p.id}`, from: p.title })));
  const small = g.words.map((w) => w.jobs.map((j) => ({ quiz: j.quiz, href: "#words", from: `${w.word.text}: ${j.does}` })));
  const notes = g.topics.flatMap((t) => t.notes).flatMap((n) => (n.met ? [n.quiz.map((quiz) => ({ quiz, href: `#${n.id}`, from: n.title }))] : []));
  const one = (from: Question[][], n: number) => shuffled(from.filter((x) => x.length)).slice(0, n).map((x) => shuffled(x)[0]);
  const out: Question[] = [];
  const asked = new Set<string>();
  for (const q of [...one(pairs, 2), ...one(small, 1), ...one(notes, many + 3)]) {
    const line = q.quiz.full?.text ?? "";
    if (out.length < many && !asked.has(line)) out.push(q);
    asked.add(line);
  }
  return shuffled(out);
}
