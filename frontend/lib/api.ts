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
      return r.json();
    });
    session.catch(() => {
      session = null;
    });
  }
  return session;
}

/** fetch() for the LanguageMaster API: same session cookie, session first. */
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

export async function errorText(resp: Response): Promise<string> {
  try {
    const body = await resp.json();
    return typeof body.detail === "string" ? body.detail : "Something went wrong.";
  } catch {
    return "Something went wrong.";
  }
}
