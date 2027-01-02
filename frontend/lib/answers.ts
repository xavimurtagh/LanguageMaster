/** Checks a typed answer without the server, for when there is no connection. The same rules and words as
 * `backend/app/course/answers.py`, which decides whenever it can be reached: e2e/typed.js compares the two
 * over the whole course. No imports, so that it can. */

type Verdict = { verdict: "correct" | "almost" | "wrong"; expected: string; note: string; romaji?: string | null };
/** Sent along with a Japanese lesson that is kept (`ja_targets`, `offline.py`). */
export type JaCheck = {
  text: string; romaji: string; spoken: string; spelled: string;
  other: Record<string, string>; other_kana: Record<string, string>; readings: Record<string, string>;
}[];
type Typed = { accepted: string[]; also?: string[]; answer_lang: string; check?: JaCheck };

const bare = (s: string) => s.normalize("NFD").replace(/\p{Mn}/gu, "");

/** Are they the same but for one letter added, left out or changed? */
function oneApart(a: string, b: string): boolean {
  const [x, y] = [[...a], [...b]];
  if (Math.abs(x.length - y.length) > 1) return false;
  let i = 0;
  while (i < x.length && i < y.length && x[i] === y[i]) i++;
  let [p, q] = [x.length, y.length];
  while (p > i && q > i && x[p - 1] === y[q - 1]) p--, q--;
  return p - i <= 1 && q - i <= 1;
}

// -- Spanish ----------------------------------------------------------------------

const ONES = ["cero", "", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce", "trece", "catorce", "quince", "dieciséis", "diecisiete", "dieciocho", "diecinueve", "veinte", "veintiuno", "veintidós", "veintitrés", "veinticuatro", "veinticinco", "veintiséis", "veintisiete", "veintiocho", "veintinueve"];
const TENS: Record<string, number> = { treinta: 30, cuarenta: 40, cincuenta: 50, sesenta: 60, setenta: 70, ochenta: 80, noventa: 90 };
const number = (word: string) => (["uno", "una", "un"].includes(word) ? 1 : word === "veintiún" ? 21 : word ? ONES.indexOf(word) : -1);

const plain = (s: string) => s.toLowerCase().normalize("NFC").replace(/’/g, "'").replace(/[^\p{L}\p{N}_\s]/gu, " ").trim().split(/\s+/).join(" ");

/** Number words as digits: "tengo 20 años" is "tengo veinte años". Not un, una, uno: usually articles. */
function inDigits(s: string): string {
  const words = s.split(" ");
  const out: string[] = [];
  for (let i = 0; i < words.length; i++) {
    const w = words[i];
    if (w in TENS) {
      const more = words[i + 1] === "y" ? number(words[i + 2] ?? "") : -1;
      const joined = more > 0 && more < 10;
      out.push(String(TENS[w] + (joined ? more : 0)));
      if (joined) i += 2;
    } else if (w === "cien") out.push("100");
    else if (number(w) >= 0 && number(w) !== 1) out.push(String(number(w)));
    else out.push(w);
  }
  return out.join(" ");
}

function checkEs(answer: string, accepted: string[]): Verdict {
  const given = plain(answer);
  const all = accepted.map((a) => ({ a, n: plain(a) }));
  const wrong: Verdict = { verdict: "wrong", expected: accepted[0], note: "" };
  if (!given) return wrong;
  const exact = all.find(({ n }) => n === given) ?? (/\d/.test(given) ? all.find(({ n }) => inDigits(n) === given) : undefined);
  if (exact) return { verdict: "correct", expected: exact.a, note: "" };
  const slip = (find: (n: string) => boolean, note: (n: string) => string): Verdict | null => {
    const hit = all.find(({ n }) => find(n));
    return hit ? { verdict: "almost", expected: hit.a, note: note(hit.n) } : null;
  };
  return (
    slip((n) => bare(n) === bare(given), (n) => {
      const want = n.split(" ");
      const got = given.split(" ");
      if (n.includes("ñ") && !given.includes("ñ")) return `Remember the ñ: ${want.filter((w) => w.includes("ñ")).join(", ")}`;
      const words = want.filter((w, i) => w !== got[i] && bare(w) === got[i]);
      return words.length ? `Watch the accents: ${words.join(", ")}` : "Check the accents.";
    }) ??
    slip((n) => bare(n).replace(/ /g, "") === bare(given).replace(/ /g, ""), () => "Watch the spaces between the words.") ??
    slip((n) => n.length >= 6 && oneApart(bare(given), bare(n)), () => "Small typo - check the spelling.") ??
    wrong
  );
}

// -- Japanese ---------------------------------------------------------------------

const ROWS: [string, string][] = [
  ["あいうえお", "a i u e o"], ["かきくけこ", "ka ki ku ke ko"], ["がぎぐげご", "ga gi gu ge go"],
  ["さしすせそ", "sa shi su se so"], ["ざじずぜぞ", "za ji zu ze zo"], ["たちつてと", "ta chi tsu te to"],
  ["だぢづでど", "da ji zu de do"], ["なにぬねの", "na ni nu ne no"], ["はひふへほ", "ha hi fu he ho"],
  ["ばびぶべぼ", "ba bi bu be bo"], ["ぱぴぷぺぽ", "pa pi pu pe po"], ["まみむめも", "ma mi mu me mo"],
  ["やゆよ", "ya yu yo"], ["らりるれろ", "ra ri ru re ro"], ["わをんゔ", "wa wo n vu"], ["ぁぃぅぇぉゃゅょ", "a i u e o ya yu yo"],
];
const KANA = new Map(ROWS.flatMap(([kana, roma]) => roma.split(" ").map((r, i) => [[...kana][i], r] as const)));
const PAIRS: Record<string, string> = {
  てぃ: "ti", でぃ: "di", とぅ: "tu", どぅ: "du", うぃ: "wi", うぇ: "we", うぉ: "wo", ふぁ: "fa", ふぃ: "fi", ふぇ: "fe", ふぉ: "fo",
  しぇ: "she", じぇ: "je", ちぇ: "che", ゔぁ: "va", ゔぃ: "vi", ゔぇ: "ve", ゔぉ: "vo",
};

/** Kana as it is written, letter by letter: は is "ha" also where it is said "wa". */
function spell(text: string): string {
  const kana = [...text].map((c) => (c >= "ァ" && c <= "ヶ" ? String.fromCharCode(c.charCodeAt(0) - 0x60) : c));
  let out = "";
  let double = false; // after a small っ
  const add = (roma: string) => {
    out += (double ? (roma.startsWith("ch") ? "t" : roma[0]) : "") + roma;
    double = false;
  };
  for (let i = 0; i < kana.length; i++) {
    const [c, next] = [kana[i], kana[i + 1] ?? ""];
    const roma = KANA.get(c);
    if (PAIRS[c + next]) add(PAIRS[c + next]), i++;
    else if (roma && /[ゃゅょ]/.test(next) && roma.length > 1 && roma.endsWith("i")) {
      const glide = KANA.get(next)!;
      add(roma.slice(0, -1) + (/^(sh|ch|j)/.test(roma) ? glide.slice(1) : glide));
      i++;
    } else if (c === "っ") double = true;
    else if (c === "ー") out += /[aiueo]$/.exec(out)?.[0] ?? "";
    else if (roma) add(roma);
    else out += c; // already letters, or a kanji
  }
  return out;
}

const KUNREI: [string, string][] = [
  ["sya", "sha"], ["syu", "shu"], ["syo", "sho"], ["tya", "cha"], ["tyu", "chu"], ["tyo", "cho"], ["zya", "ja"], ["zyu", "ju"], ["zyo", "jo"],
  ["jya", "ja"], ["jyu", "ju"], ["jyo", "jo"], ["si", "shi"], ["ti", "chi"], ["tu", "tsu"], ["hu", "fu"], ["zi", "ji"], ["di", "ji"], ["du", "zu"],
];
const LONG: Record<string, string> = { ā: "aa", ī: "ii", ū: "uu", ē: "ee", ō: "ou", â: "aa", î: "ii", û: "uu", ê: "ee", ô: "ou" };

/** One spelling for each sound, however it was typed. `#` stands for kanji that couldn't be read. */
function canon(roma: string): string {
  let s = roma.toLowerCase().replace(/[āīūēōâîûêô]/g, (c) => LONG[c]).replace(/[^a-z#]/g, "");
  s = s.replaceAll("shi", "\0").replaceAll("chi", "\x01").replaceAll("tsu", "\x02");
  for (const [from, to] of KUNREI) s = s.replaceAll(from, to);
  s = s.replaceAll("\0", "shi").replaceAll("\x01", "chi").replaceAll("\x02", "tsu");
  return s.replaceAll("mb", "nb").replaceAll("mp", "np").replaceAll("mm", "nm").replaceAll("ou", "oo");
}

const short = (s: string) => s.replace(/([aiueo])\1/g, "$1");

function checkJa(answer: string, accepted: string[], check: JaCheck): Verdict {
  const inKana = /[\u3040-\u30ff\u3400-\u9fff]/.test(answer);
  /** What they typed, its kanji read as they are in this answer. */
  const reading = ({ readings }: JaCheck[number]): string => {
    if (!inKana) return canon(answer);
    let text = answer.normalize("NFKC");
    for (const k of Object.keys(readings).sort((a, b) => b.length - a.length)) text = text.replaceAll(k, readings[k]);
    return canon(spell(text.replace(/[\u3400-\u9fff々]+/g, "#")));
  };
  const targets = check.map((t) => ({ ...t, given: reading(t), forms: inKana ? [t.spelled, t.spoken] : [t.spoken] }));
  type Target = (typeof targets)[number];
  const say = (t: Target, verdict: Verdict["verdict"], note = ""): Verdict => ({ verdict, expected: t.text, note, romaji: t.romaji });
  const wrong: Verdict = { verdict: "wrong", expected: accepted[0], note: "", romaji: check.find((t) => t.text === accepted[0])?.romaji ?? null };
  const rules: ((t: Target) => Verdict | false)[] = [
    (t) => t.forms.includes(t.given) && say(t, "correct"),
    (t) => t.given === t.spelled && say(t, "almost", "As particles, は is said 'wa', を 'o' and へ 'e'."),
    // Kanji this answer doesn't hold, such as 私 for わたし: there is no dictionary here to read them with.
    (t) => t.given.includes("#") && t.forms.some((f) => new RegExp(`^${t.given.replace(/#/g, "[a-z]+")}$`).test(f)) &&
      say(t, "almost", "Without a connection your kanji can't be read. Compare them with the answer."),
    (t) => {
      const word = (inKana && t.other_kana[t.given]) || t.other[t.given];
      return !!word && say(t, "wrong", `Close, but "${word}" is a different word.`);
    },
    (t) => t.forms.some((f) => short(f) === short(t.given)) && say(t, "almost", `Mind the long vowels: ${t.romaji}. Holding a vowel changes the word.`),
    (t) => t.spoken.length >= 6 && t.forms.some((f) => oneApart(t.given, f)) && say(t, "almost", "Small typo - check the spelling."),
  ];
  for (const rule of rules) {
    for (const t of targets) {
      const found = t.given && rule(t);
      if (found) return found;
    }
  }
  return wrong;
}

// -- both -------------------------------------------------------------------------

const REGION: Record<string, string> = { "es-419": "Latin America", "es-ES": "Spain" };

/** Null if it can't be checked here: a Japanese lesson that wasn't kept. */
export function checkHere(item: Typed, answer: string, variant?: string | null): Verdict | null {
  const accepted = item.accepted.filter((a) => a.trim());
  if (item.answer_lang === "ja") return item.check ? checkJa(answer, accepted, item.check) : null;
  const result = checkEs(answer, accepted);
  const also = (item.also ?? []).filter((a) => a.trim());
  if (result.verdict === "correct" || !also.length || checkEs(answer, also).verdict !== "correct") return result;
  const here = variant === "es-ES" ? "es-ES" : "es-419";
  const there = here === "es-ES" ? "es-419" : "es-ES";
  return {
    verdict: "correct", expected: accepted[0],
    note: `Also right: that's how it's said in ${REGION[there]}. In ${REGION[here]} you'll usually hear "${accepted[0]}".`,
  };
}
