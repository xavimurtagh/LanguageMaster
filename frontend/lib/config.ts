/** Where the API lives. Production serves the app and API from one origin
 * (the backend serves the built frontend), so the default there is "" - same
 * origin. In development the Next.js dev server (:3000) talks to :8000. */
export const BACKEND_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL ??
  (process.env.NODE_ENV === "development" ? "http://localhost:8000" : "");

export function wsUrl(path: string): string {
  if (BACKEND_URL) return BACKEND_URL.replace(/^http/, "ws") + path;
  const proto = window.location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${window.location.host}${path}`;
}
