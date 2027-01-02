/** Lessons kept on this device, for when there is no connection (docs/OFFLINE.md): the lessons of a saved
 * unit with their sounds, the course map as it last was, and the lessons finished since, until they are sent. With them the cards of the next days, and what was answered on them.
 * It is all in the browser's own database, so an app from a store can use it unchanged. Only the pages
 * themselves need the service worker (offline/sw.js). Someone who never saved a unit notices none of this. */
import { api, getMe, ONLY_A_MOMENT, unreachable, within } from "@/lib/api";
import type { Course, CourseLesson, CourseNode, Lesson, LessonPlace, ReviewCard, Voice } from "@/lib/types";

type SoundAsked = { text: string; voice: Voice | null; fast: boolean; key: string; speed: number };
type Pack = { id: string; lang: string; variant: string | null; lessons: Lesson[]; sounds: SoundAsked[]; at_once: number };
type Unit = {
  key: string; who: string; id: string; lang: string; variant: string | null;
  voice: Voice | null; // the learner's choice when it was saved
  at: number; // when it was last compared with the server
  lessons: Lesson[];
  sounds: string[]; // ids in `sounds`, which units share
};
type Sound = { id: string; key: string; type: string; speed: number; data: ArrayBuffer };
type Done = { n?: number; who: string; lang: string; item: string; correct: number; total: number; helped: number | null; at: number };
type Cards = {
  key: string; who: string; lang: string; variant: string | null; voice: Voice | null;
  at: number; // when they came from the server
  cards: (ReviewCard & { from: number })[]; // `from`: due, by this device's clock
  sounds: string[];
};
type Grade = { n?: number; who: string; lang: string; card: number; rating: number; at: number };

const A_MINUTE = 60_000;
const A_DAY = 1440 * A_MINUTE;
// Each "1" if so: whoever has neither never waits for the database.
const SAVED = "lm_saved"; // a unit was saved
const UNSENT = "lm_unsent"; // a finished lesson or an answered card is waiting here

// -- the database -----------------------------------------------------------------

let opened: Promise<IDBDatabase> | null = null;

function open(): Promise<IDBDatabase> {
  return (opened ??= new Promise<IDBDatabase>((resolve, reject) => {
    const ask = indexedDB.open("mono", 2);
    ask.onupgradeneeded = (e) => {
      if (e.oldVersion < 1) {
        ask.result.createObjectStore("units", { keyPath: "key" });
        ask.result.createObjectStore("sounds", { keyPath: "id" });
        ask.result.createObjectStore("courses");
        ask.result.createObjectStore("done", { keyPath: "n", autoIncrement: true });
      }
      ask.result.createObjectStore("cards", { keyPath: "key" });
      ask.result.createObjectStore("grades", { keyPath: "n", autoIncrement: true });
    };
    ask.onsuccess = () => {
      ask.result.onversionchange = () => {
        ask.result.close();
        opened = null;
      };
      resolve(ask.result);
    };
    ask.onerror = ask.onblocked = () => reject(ask.error ?? new Error("storage"));
  }).catch((e) => {
    opened = null;
    throw e;
  }));
}

type Store = "units" | "sounds" | "courses" | "done" | "cards" | "grades";

/** One step in the database; resolves once it is really written. */
async function db<T>(store: Store, write: boolean, step: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const t = (await open()).transaction(store, write ? "readwrite" : "readonly");
  return new Promise((resolve, reject) => {
    const ask = step(t.objectStore(store));
    t.oncomplete = () => resolve(ask.result);
    t.onerror = t.onabort = () => reject(t.error ?? new Error("storage"));
  });
}

/** One thing at a time, also between tabs: two at once would send a lesson twice, or tidy away new sounds. */
const last: Record<string, Promise<unknown>> = {};
function inTurn<T>(name: "units" | "done", work: () => Promise<T>): Promise<T> {
  const alone = () => (navigator.locks ? (navigator.locks.request(`mono-${name}`, work) as Promise<T>) : work());
  const mine = (last[name] ?? Promise.resolve()).then(alone);
  last[name] = mine.catch(() => undefined);
  return mine;
}

/** Whose lessons these are. Without a connection: whoever was here last. */
function who(): string | null {
  try {
    return localStorage.getItem("lm_me");
  } catch {
    return null;
  }
}

function flag(name: string): boolean {
  try {
    return localStorage.getItem(name) === "1";
  } catch {
    return false;
  }
}

export const anySaved = (): boolean => flag(SAVED);

/** Can units be saved here? Pages open without a connection only through a service worker. */
export const canSave = (): boolean => "serviceWorker" in navigator && "indexedDB" in window;

// -- saving a unit ----------------------------------------------------------------

const soundId = (lang: string, variant: string | null, text: string, voice: string | null, fast: boolean) =>
  [lang, variant ?? "", text, voice ?? "", fast ? "fast" : ""].join("|");

async function keepPages(): Promise<void> {
  await navigator.serviceWorker.register("/sw.js");
  await navigator.serviceWorker.ready; // the pages are there once it is
}

/** The sounds of one answer of `/api/offline/sounds` (the shape is described there). */
async function unpack(resp: Response): Promise<Omit<Sound, "id" | "key">[]> {
  const data = await resp.arrayBuffer();
  const head = new DataView(data).getUint32(0, true);
  let at = 4 + head;
  const list: { size: number; type: string; speed: number }[] = JSON.parse(new TextDecoder().decode(new Uint8Array(data, 4, head)));
  return list.map(({ size, type, speed }) => ({ type, speed, data: data.slice(at, (at += size)) }));
}

/** Gone from Plus, or from the course. */
class NotYours extends Error {}

/** Returns its language. */
async function fetchUnit(id: string, voice: Voice | null, onPart?: (part: number) => void): Promise<string> {
  const kind = /-/.test(id) ? "unit" : "kana";
  const resp = await api(`/api/offline/${kind}/${encodeURIComponent(id)}${voice ? `?voice=${voice}` : ""}`);
  if (resp.status === 402 || resp.status === 404) throw new NotYours();
  if (!resp.ok) throw new Error(`${resp.status}`);
  const pack: Pack = await resp.json();
  const me = (await getMe()).key;
  const sounds = await fetchSounds(pack, kind === "unit" ? id : null, onPart);
  const unit: Unit = {
    key: `${me}|${id}`, who: me, id, lang: pack.lang, variant: pack.variant, voice, at: Date.now(),
    lessons: pack.lessons, sounds,
  };
  await db("units", true, (t) => t.put(unit));
  return pack.lang;
}

/** The sounds in the list that aren't here yet. Returns the ids of them all. */
async function fetchSounds(pack: Pick<Pack, "lang" | "variant" | "sounds" | "at_once">, unit: string | null, onPart?: (part: number) => void): Promise<string[]> {
  const wanted = pack.sounds.map((s) => ({ ...s, id: soundId(pack.lang, pack.variant, s.text, s.voice, s.fast) }));
  const missing = [];
  for (const s of wanted) if ((await db<Sound | undefined>("sounds", false, (t) => t.get(s.id)))?.key !== s.key) missing.push(s);
  const have = wanted.length - missing.length;
  for (let i = 0; i < missing.length; i += pack.at_once) {
    onPart?.((have + i) / wanted.length);
    const some = missing.slice(i, i + pack.at_once);
    const got = await api("/api/offline/sounds", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        lang: pack.lang, variant: pack.variant, unit,
        sounds: some.map(({ text, voice, fast }) => ({ text, voice, fast })),
      }),
    });
    if (!got.ok) throw new Error(`${got.status}`);
    const sounds = await unpack(got);
    for (const [n, s] of some.entries()) await db("sounds", true, (t) => t.put({ ...sounds[n], id: s.id, key: s.key }));
  }
  return wanted.map((s) => s.id);
}

/** Sounds no saved unit and no kept card plays any more. The cards stay for as long as a unit of their course does. */
async function tidy(): Promise<void> {
  const units = await db<Unit[]>("units", false, (t) => t.getAll());
  const decks = await db<Cards[]>("cards", false, (t) => t.getAll());
  const kept = decks.filter((c) => units.some((u) => u.who === c.who && u.lang === c.lang));
  for (const c of decks) if (!kept.includes(c)) await db("cards", true, (t) => t.delete(c.key));
  const used = new Set([...units, ...kept].flatMap((x) => x.sounds));
  for (const id of await db("sounds", false, (t) => t.getAllKeys())) if (!used.has(id as string)) await db("sounds", true, (t) => t.delete(id));
}

/** Keep a unit or a kana set here. `onPart`: how much of it is there, 0 to 1. What arrived before a
 * connection broke needn't come again. */
export async function saveUnit(id: string, voice: Voice | null, onPart?: (part: number) => void): Promise<void> {
  const lang = await inTurn("units", async () => {
    await keepPages();
    const lang = await fetchUnit(id, voice, (p) => onPart?.(0.8 * p));
    localStorage.setItem(SAVED, "1");
    void navigator.storage?.persist?.().catch(() => undefined); // ask the browser not to clear it by itself
    return lang;
  });
  await keepCards(lang, voice, (p) => onPart?.(0.8 + 0.2 * p)).catch(() => undefined); // the unit is there all the same
}

export function dropUnits(ids: string[]): Promise<void> {
  return inTurn("units", async () => {
    for (const id of ids) await db("units", true, (t) => t.delete(`${who()}|${id}`));
    await tidy();
  });
}

async function unitsHere(lang: string): Promise<Unit[]> {
  if (!anySaved()) return [];
  const all = await db<Unit[]>("units", false, (t) => t.getAll()).catch(() => []);
  return all.filter((u) => u.who === who() && u.lang === lang);
}

export const savedUnits = async (lang: string): Promise<string[]> => (await unitsHere(lang)).map((u) => u.id);

/** With a connection, once a day: are the saved units still as they are in the course, in the
 * learner's variant and voice? Only what changed is fetched. */
export async function freshen(course: Course, voice: Voice | null): Promise<void> {
  const old = (await unitsHere(course.lang)).filter((u) => Date.now() - u.at > A_DAY || u.variant !== course.variant || u.voice !== voice);
  if (!old.length) return;
  await keepPages().catch(() => undefined);
  await inTurn("units", async () => {
    for (const u of old) {
      try {
        await fetchUnit(u.id, voice);
      } catch (e) {
        if (!(e instanceof NotYours)) return; // the connection went: another time
        await db("units", true, (t) => t.delete(u.key));
      }
    }
    await tidy();
  }).catch(() => undefined);
}

// -- the cards --------------------------------------------------------------------

const PICS = "kept-pics"; // a cache of its own, which offline/sw.js looks into
const AGAIN_SOON = 10 * A_MINUTE; // not asked for more often than this

/** For someone with a saved unit of this course: the cards of the next days, with their sounds and pictures. */
export async function keepCards(lang: string, voice: Voice | null, onPart?: (part: number) => void): Promise<void> {
  const units = await unitsHere(lang);
  if (!units.length || (await answered(lang)).length) return; // what was answered here goes first
  const key = `${who()}|${lang}`;
  const had = await db<Cards | undefined>("cards", false, (t) => t.get(key));
  if (had && Date.now() - had.at < AGAIN_SOON && had.voice === voice && had.variant === units[0].variant) return;
  await inTurn("units", async () => {
    const asked = Date.now();
    const resp = await api(`/api/offline/cards?lang=${lang}&tz=${-new Date().getTimezoneOffset()}${voice ? `&voice=${voice}` : ""}`);
    if (resp.status === 402) return void (await db("cards", true, (t) => t.delete(key)));
    if (!resp.ok) throw new Error(`${resp.status}`);
    const pack: Pick<Pack, "lang" | "variant" | "sounds" | "at_once"> & { now: string; cards: ReviewCard[] } = await resp.json();
    const sounds = await fetchSounds(pack, null, onPart);
    await keepPics(pack.cards);
    const from = (c: ReviewCard) => asked + Date.parse(c.due) - Date.parse(pack.now);
    await db("cards", true, (t) => t.put({
      key, who: who()!, lang, variant: pack.variant, voice, at: asked, sounds,
      cards: pack.cards.map((c) => ({ ...c, from: from(c) })),
    } satisfies Cards));
    await tidy();
  });
}

async function keepPics(cards: ReviewCard[]): Promise<void> {
  const cache = await caches.open(PICS);
  for (const pic of new Set(cards.flatMap((c) => c.phrase?.picture.shows ?? []))) {
    const path = `/pics/${pic}.svg`;
    if (!(await cache.match(path))) await cache.add(path);
  }
}

/** The kept cards that are due, soonest first; null if none were kept. */
export async function cardsHere(lang: string): Promise<ReviewCard[] | null> {
  if (!anySaved()) return null;
  const kept = await db<Cards | undefined>("cards", false, (t) => t.get(`${who()}|${lang}`)).catch(() => undefined);
  return kept ? kept.cards.filter((c) => c.from <= Date.now()).sort((a, b) => a.from - b.from) : null;
}

/** A card was answered, here or on the server: the kept one is done with, or comes back in a minute with more help. */
export async function cardDone(lang: string, card: number, rating: number): Promise<void> {
  if (!anySaved()) return;
  const t = (await open()).transaction("cards", "readwrite").objectStore("cards");
  await new Promise<void>((resolve, reject) => {
    const ask: IDBRequest<Cards | undefined> = t.get(`${who()}|${lang}`);
    ask.onsuccess = () => {
      const kept = ask.result;
      if (!kept) return;
      const back = (c: Cards["cards"][number]) => ({ ...c, from: Date.now() + A_MINUTE, first: false, stage: Math.max(0, c.stage - 1) as ReviewCard["stage"] });
      kept.cards = kept.cards.flatMap((c) => (c.id !== card ? [c] : rating === 1 ? [back(c)] : []));
      t.put(kept);
    };
    t.transaction.oncomplete = () => resolve();
    t.transaction.onerror = t.transaction.onabort = () => reject(t.transaction.error ?? new Error("storage"));
  });
}

/** Keep an answer until it can be sent. False if nothing can be kept here. */
export async function keepGrade(lang: string, card: number, rating: number, at: number): Promise<boolean> {
  const me = who();
  if (!me || !anySaved()) return false;
  try {
    await db("grades", true, (t) => t.add({ who: me, lang, card, rating, at } satisfies Grade));
    localStorage.setItem(UNSENT, "1");
  } catch {
    return false;
  }
  await cardDone(lang, card, rating).catch(() => undefined);
  return true;
}

/** Answers that aren't sent yet. */
async function answered(lang?: string): Promise<Grade[]> {
  if (!flag(UNSENT)) return [];
  const me = who();
  const all = await db<Grade[]>("grades", false, (t) => t.getAll()).catch(() => []);
  return all.filter((g) => g.who === me && (!lang || g.lang === lang));
}

// -- using what is here -----------------------------------------------------------

export async function savedLesson(item: string): Promise<Lesson | null> {
  const [id] = item.startsWith("kana/") ? [item.slice(5)] : item.split("/");
  if (!anySaved()) return null;
  const unit = await db<Unit | undefined>("units", false, (t) => t.get(`${who()}|${id}`)).catch(() => undefined);
  return unit?.lessons.find((l) => l.item === item) ?? null;
}

/** A kept sound as an address to play, and how fast it is said; null if there is none. In another voice if need be. */
export async function savedSound(lang: string, variant: string | null, text: string, voice: string | null, fast: boolean): Promise<{ url: string; speed: number } | null> {
  try {
    const any = [lang, variant ?? "", text, ""].join("|");
    const found = await db<Sound[]>("sounds", false, (t) => t.getAll(IDBKeyRange.bound(any, `${any}\uffff`)));
    const fits = (s: Sound) => Number(s.id === soundId(lang, variant, text, voice, fast)) * 2 + Number(s.id.startsWith(`${any}${voice ?? ""}|`));
    const best = found.sort((a, b) => fits(b) - fits(a))[0];
    return best ? { url: URL.createObjectURL(new Blob([best.data], { type: best.type })), speed: best.speed } : null;
  } catch {
    return null;
  }
}

/** The course map as the server last sent it. */
export async function rememberCourse(course: Course): Promise<void> {
  const me = who();
  if (me) await db("courses", true, (t) => t.put(course, `${me}|${course.lang}`)).catch(() => undefined);
}

/** The course map from the server, with what hasn't been sent yet. */
export const withUnsent = async (course: Course): Promise<Course> => (flag(UNSENT) ? withDone(course, await waiting(course.lang)) : course);

/** The course map without a connection, with what was finished since. */
export async function recallCourse(lang: string): Promise<Course | null> {
  const course = await db<Course | undefined>("courses", false, (t) => t.get(`${who()}|${lang}`)).catch(() => undefined);
  return course ? withDone(course, await waiting(lang)) : null;
}

// -- finished here, not sent yet --------------------------------------------------

async function waiting(lang?: string): Promise<Done[]> {
  const me = who();
  const all = await db<Done[]>("done", false, (t) => t.getAll()).catch(() => []);
  return all.filter((d) => d.who === me && (!lang || d.lang === lang));
}

const day = (at: number): string => {
  const d = new Date(at);
  return [d.getFullYear(), d.getMonth() + 1, d.getDate()].map((n) => String(n).padStart(2, "0")).join("-");
};

/** The map as it will be once these lessons are sent. Follows `_recommended` in course/api.py. */
export function withDone(course: Course, done: Done[], now = Date.now()): Course {
  if (!done.length) return { ...course, today: day(now) };
  const c: Course = structuredClone(course);
  const at = (d: Done) => new Date(d.at).toISOString();
  for (const d of done) {
    const [head, tail] = d.item.split("/");
    const score = Math.round((1000 * Math.min(d.correct, d.total)) / d.total) / 1000;
    for (const n of c.path) {
      if (n.type === "kana" && head === "kana" && n.id === tail) {
        Object.assign(n, { done: 1, best: Math.max(n.best ?? 0, score), stamped_at: n.stamped_at ?? at(d), skipped: false });
      } else if (n.type === "unit" && n.id === head) {
        const lesson = n.lessons.find((l) => l.id === tail);
        if (lesson) Object.assign(lesson, { done: true, best: Math.max(lesson.best ?? 0, score), skipped: false });
        n.done = n.lessons.filter((l) => l.done).length;
        if (n.done === n.total) n.stamped_at ??= at(d);
      }
    }
  }
  c.today = day(now);
  c.practised = [...new Set([...c.practised, ...done.map((d) => day(d.at))])].sort();
  type Step = { n: CourseNode; l: CourseLesson | null; item: string };
  const steps = c.path.flatMap((n): Step[] => (n.type === "kana" ? [{ n, l: null, item: `kana/${n.id}` }] : n.lessons.map((l) => ({ n, l, item: `${n.id}/${l.id}` }))));
  const here = steps.findIndex((s) => s.item === done[done.length - 1].item);
  const open = steps.map((s, i) => ({ ...s, i })).filter(({ n, l }) => !(l ?? n).done && !n.known && !(l ?? n).skipped);
  const rank = (s: (typeof open)[number]) => (s.n.type === "unit" && s.n.locked ? 2e6 : 0) + (s.i <= here ? 1e6 : 0) + s.i;
  const next = open.sort((a, b) => rank(a) - rank(b))[0];
  c.recommended = !next ? null
    : next.n.type === "kana" ? { type: "kana", id: next.n.id, title: next.n.title }
    : { type: "unit", id: next.n.id, title: next.n.title, lesson: next.l!.id, lesson_title: next.l!.title, locked: next.n.locked };
  return c;
}

/** Keep a finished lesson until it can be sent. Says where the learner stands now, or null if nothing can be kept here. */
export async function keepDone(d: Omit<Done, "who" | "at" | "n">): Promise<{ place: LessonPlace | null; course: Course | null } | null> {
  const me = who();
  if (!me) return null;
  const before = await recallCourse(d.lang);
  try {
    await db("done", true, (t) => t.add({ ...d, who: me, at: Date.now() }));
    localStorage.setItem(UNSENT, "1");
  } catch {
    return null;
  }
  const course = await recallCourse(d.lang);
  const [head, tail] = d.item.split("/");
  const of = (c: Course | null) => c?.path.find((n) => n.id === (head === "kana" ? tail : head));
  const [was, now] = [of(before), of(course)];
  return {
    course,
    place: now ? {
      done: now.done, total: now.total, can_do: now.type === "unit" ? now.can_do : null,
      stamped_now: !was?.stamped_at && !!now.stamped_at, stamped_at: now.stamped_at,
    } : null,
  };
}

/** Send what was finished and answered without a connection, oldest first. The server counts each once, however often it is sent. */
export async function sendDone(): Promise<void> {
  if (!flag(UNSENT) || !navigator.onLine) return;
  await within(getMe(), ONLY_A_MOMENT); // only what was done by whoever is here now is sent
  await inTurn("done", async () => {
    for (const { n, item, correct, total, helped, at } of await waiting()) {
      const resp = await within(api("/api/learn/complete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        // How long ago, not when: the clock of a phone may be wrong.
        body: JSON.stringify({ item, correct, total, helped, ago: Math.max(0, (Date.now() - at) / 1000) }),
      }), ONLY_A_MOMENT);
      if (unreachable(resp)) return;
      // Sent, or a lesson the course no longer has. Anything else (Plus has ended) may be solved later.
      if (resp.ok || [400, 404, 422].includes(resp.status)) await db("done", true, (t) => t.delete(n!));
    }
    const grades = (await answered()).slice(0, 500);
    if (grades.length) {
      const resp = await within(api("/api/review/late", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ grades: grades.map((g) => ({ card_id: g.card, rating: g.rating, ago: Math.max(0, (Date.now() - g.at) / 1000) })) }),
      }), ONLY_A_MOMENT);
      if (!resp.ok) return;
      for (const g of grades) await db("grades", true, (t) => t.delete(g.n!));
    }
    if (!(await db("done", false, (t) => t.count())) && !(await db("grades", false, (t) => t.count()))) localStorage.removeItem(UNSENT);
  });
}

/** Their account is deleted: nothing of it stays in this browser. */
export async function forgetAll(): Promise<void> {
  const me = who();
  for (const d of await waiting()) await db("done", true, (t) => t.delete(d.n!));
  for (const g of await answered()) await db("grades", true, (t) => t.delete(g.n!));
  const keys = await db("courses", false, (t) => t.getAllKeys()).catch(() => []);
  for (const k of keys) if (String(k).startsWith(`${me}|`)) await db("courses", true, (t) => t.delete(k));
  const units = await db<Unit[]>("units", false, (t) => t.getAll()).catch(() => []);
  await dropUnits(units.filter((u) => u.who === me).map((u) => u.id)).catch(() => undefined);
}
