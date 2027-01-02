/** Lessons kept on this device, for when there is no connection (docs/OFFLINE.md): the lessons of a saved
 * unit with their sounds, the course map as it last was, and the lessons finished since, until they are sent.
 * It is all in the browser's own database, so an app from a store can use it unchanged. Only the pages
 * themselves need the service worker (offline/sw.js). Someone who never saved a unit notices none of this. */
import { api, getMe, ONLY_A_MOMENT, unreachable, within } from "@/lib/api";
import type { Course, CourseLesson, CourseNode, Lesson, LessonPlace, Voice } from "@/lib/types";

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

const A_DAY = 86_400_000;
// Each "1" if so: whoever has neither never waits for the database.
const SAVED = "lm_saved"; // a unit was saved
const UNSENT = "lm_unsent"; // a finished lesson is waiting here

// -- the database -----------------------------------------------------------------

let opened: Promise<IDBDatabase> | null = null;

function open(): Promise<IDBDatabase> {
  return (opened ??= new Promise<IDBDatabase>((resolve, reject) => {
    const ask = indexedDB.open("mono", 1);
    ask.onupgradeneeded = () => {
      ask.result.createObjectStore("units", { keyPath: "key" });
      ask.result.createObjectStore("sounds", { keyPath: "id" });
      ask.result.createObjectStore("courses");
      ask.result.createObjectStore("done", { keyPath: "n", autoIncrement: true });
    };
    ask.onsuccess = () => {
      ask.result.onversionchange = () => ask.result.close();
      resolve(ask.result);
    };
    ask.onerror = ask.onblocked = () => reject(ask.error ?? new Error("storage"));
  }).catch((e) => {
    opened = null;
    throw e;
  }));
}

type Store = "units" | "sounds" | "courses" | "done";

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

async function fetchUnit(id: string, voice: Voice | null, onPart?: (part: number) => void): Promise<void> {
  const kind = /-/.test(id) ? "unit" : "kana";
  const resp = await api(`/api/offline/${kind}/${encodeURIComponent(id)}${voice ? `?voice=${voice}` : ""}`);
  if (resp.status === 402 || resp.status === 404) throw new NotYours();
  if (!resp.ok) throw new Error(`${resp.status}`);
  const pack: Pack = await resp.json();
  const me = (await getMe()).key;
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
        lang: pack.lang, variant: pack.variant, unit: kind === "unit" ? id : null,
        sounds: some.map(({ text, voice, fast }) => ({ text, voice, fast })),
      }),
    });
    if (!got.ok) throw new Error(`${got.status}`);
    const sounds = await unpack(got);
    for (const [n, s] of some.entries()) await db("sounds", true, (t) => t.put({ ...sounds[n], id: s.id, key: s.key }));
  }
  const unit: Unit = {
    key: `${me}|${id}`, who: me, id, lang: pack.lang, variant: pack.variant, voice, at: Date.now(),
    lessons: pack.lessons, sounds: wanted.map((s) => s.id),
  };
  await db("units", true, (t) => t.put(unit));
}

/** Sounds no saved unit plays any more. */
async function tidy(): Promise<void> {
  const used = new Set((await db<Unit[]>("units", false, (t) => t.getAll())).flatMap((u) => u.sounds));
  for (const id of await db("sounds", false, (t) => t.getAllKeys())) if (!used.has(id as string)) await db("sounds", true, (t) => t.delete(id));
}

/** Keep a unit or a kana set here. `onPart`: how much of it is there, 0 to 1. What arrived before a
 * connection broke needn't come again. */
export function saveUnit(id: string, voice: Voice | null, onPart?: (part: number) => void): Promise<void> {
  return inTurn("units", async () => {
    await keepPages();
    await fetchUnit(id, voice, onPart);
    localStorage.setItem(SAVED, "1");
    void navigator.storage?.persist?.().catch(() => undefined); // ask the browser not to clear it by itself
  });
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

/** Send what was finished without a connection, oldest first. The server counts each once, however often it is sent. */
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
    if (!(await db("done", false, (t) => t.count()))) localStorage.removeItem(UNSENT);
  });
}

/** Their account is deleted: nothing of it stays in this browser. */
export async function forgetAll(): Promise<void> {
  const me = who();
  for (const d of await waiting()) await db("done", true, (t) => t.delete(d.n!));
  const keys = await db("courses", false, (t) => t.getAllKeys()).catch(() => []);
  for (const k of keys) if (String(k).startsWith(`${me}|`)) await db("courses", true, (t) => t.delete(k));
  const units = await db<Unit[]>("units", false, (t) => t.getAll()).catch(() => []);
  await dropUnits(units.filter((u) => u.who === me).map((u) => u.id)).catch(() => undefined);
}
