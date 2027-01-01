import type { Book, BookPhrase, LText } from "@/lib/types";

/** Words an English speaker may type for the same thing: either finds the lines with the other. */
const SAME = [
  "bathroom toilet restroom washroom loo wc", "check bill", "subway metro underground", "pharmacy drugstore chemist",
  "phone cell cellphone mobile", "wifi internet", "airport flight plane", "taxi cab uber", "doctor hospital sick ill",
  "police thief theft stolen robbed stole", "allergic allergy allergies", "suitcase luggage baggage bag bags", "ticket tickets",
  "reservation booking booked reserved", "slow slowly slower", "hello hi hey", "bye goodbye", "cost costs price much expensive cheap charge",
  "cash money", "store shop", "elevator lift", "vegetarian vegan meat", "beer wine drink", "sorry excuse pardon",
  "please thanks thank", "beach sea", "left right straight", "hurt hurts pain ache", "size bigger smaller",
].map((line) => line.split(" "));

/** So common that finding them says nothing. */
export const SMALL = new Set("a an the i im my me is are am to of for in on at do does can could you your it this that and or with some please where how what im whats wheres no not dont".split(" "));

/** Lower case, no accents or marks: "¿Dónde está?" and "donde esta" are the same to a search. */
export function words(text: string): string[] {
  return text
    .toLowerCase()
    .normalize("NFD")
    .replace(/['’](ll|ve|re|s|m|d)\b/g, " ") // "I'll" is not "ill"
    .replace(/[\u0300-\u036f'’-]/g, "")
    .replace(/\bcheck (in|out)\b/g, "check$1")
    .split(/[^\p{L}\p{M}\p{N}]+/u)
    .filter(Boolean);
}

/** What a line can be found by: how it is written, read and spelled. */
export function forms(t: LText): string[] {
  const reading = t.ruby?.map((s) => s.furi ?? s.t).join("") ?? "";
  return [t.text ?? "", reading, t.roma ?? ""];
}

export type Found = { phrase: BookPhrase; section: string; /** The answers they were looking for, if it wasn't the phrase. */ heard: boolean };

type Entry = Found & { said: string[]; all: string[]; solid: string };

function entries(book: Book): Entry[] {
  return book.sections.flatMap((s) =>
    s.phrases.map((phrase) => {
      const said = words([...forms(phrase.line), phrase.en].join(" "));
      const more = [...phrase.hear.flatMap((h) => [...forms(h.line), h.en]), ...(phrase.note ?? []).map((n) => ("t" in n ? n.t : forms(n).join(" ")))];
      const all = [...said, ...words(more.join(" "))];
      return { phrase, section: s.title_en, heard: false, said, all, solid: all.join("") };
    }),
  );
}

/** The lines with the most of what was typed; those that say it before those that only answer it. */
export function find(book: Book, typed: string): Found[] {
  const asked = words(typed);
  const telling = asked.filter((w) => !SMALL.has(w));
  const wanted = (telling.length ? telling : asked).map((w) => [w, ...SAME.filter((g) => g.includes(w)).flat()]);
  if (!wanted.length) return [];
  // Japanese has no spaces to begin a word after.
  const has = (e: Entry, among: string[], w: string) =>
    among.some((x) => x.startsWith(w)) || (/[\u3040-\u30ff\u4e00-\u9fff]/.test(w) && e.solid.includes(w));
  const scored = entries(book)
    .map((e) => {
      const count = (among: string[]) => wanted.filter((ws) => ws.some((w, i) => (i ? among.includes(w) : has(e, among, w)))).length;
      const typedIn = asked.filter((w) => e.said.includes(w)).length; // their very words, small ones too
      return { e, all: count(e.all), said: count(e.said), typedIn };
    })
    .filter((x) => x.all > 0);
  const best = Math.max(0, ...scored.map((x) => x.all));
  return scored
    .filter((x) => x.all === best)
    .sort((a, b) => b.said - a.said || b.typedIn - a.typedIn)
    .map(({ e, said }) => ({ phrase: e.phrase, section: e.section, heard: said === 0 }));
}
