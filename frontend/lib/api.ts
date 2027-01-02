import { BACKEND_URL } from "@/lib/config";
import type { Me } from "@/lib/types";

let session: Promise<Me> | null = null;

/** Who am I? The first call of a page starts a guest session if there is none
 * (the server sets an HttpOnly cookie). Shared, so parallel requests on a first
 * visit don't each create a guest. */
export function getMe(refresh = false): Promise<Me> {
  if (!session || refresh) {
    session = fetch(`${BACKEND_URL}/api/auth/me`, { credentials: "include" }).then(async (r) => {
      if (!r.ok) throw new Error(`session: ${r.status}`);
      const me: Me = await r.json();
      try {
        localStorage.setItem("lm_me", me.key); // whose saved lessons these are, without a connection (lib/offline.ts)
      } catch {} // private mode: nothing can be saved there anyway
      return me;
    });
    session.catch(() => {
      session = null;
    });
  }
  return session;
}

/** fetch() for our API: same session cookie, session first. */
export async function api(path: string, init: RequestInit = {}): Promise<Response> {
  try {
    await getMe();
  } catch {
    // Let the request itself fail visibly (e.g. backend down).
  }
  const resp = await fetch(`${BACKEND_URL}${path}`, { ...init, credentials: "include" });
  if (resp.status === 401) {
    // Session ended (signed out elsewhere, expired): start a fresh one and retry once.
    await getMe(true).catch(() => undefined);
    return fetch(`${BACKEND_URL}${path}`, { ...init, credentials: "include" });
  }
  return resp;
}

export const ONLY_A_MOMENT = 6000;

/** The same promise, but it fails after `ms`. With one bar of signal a request can hang for a minute. */
export function within<T>(promise: Promise<T>, ms: number): Promise<T> {
  let timer: ReturnType<typeof setTimeout>;
  const late = new Promise<never>((_, reject) => (timer = setTimeout(() => reject(new Error("too slow")), ms)));
  return Promise.race([promise, late]).finally(() => clearTimeout(timer));
}

/** Did somebody in between answer, because the server itself couldn't be reached? */
export const unreachable = (resp: Response): boolean => (resp.status >= 502 && resp.status <= 504) || resp.status >= 520;

export async function errorText(resp: Response): Promise<string> {
  try {
    const body = await resp.json();
    return typeof body.detail === "string" ? body.detail : "Something went wrong.";
  } catch {
    return "Something went wrong.";
  }
}
