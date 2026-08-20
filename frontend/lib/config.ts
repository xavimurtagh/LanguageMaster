export const BACKEND_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000";

export function wsUrl(path: string): string {
  return BACKEND_URL.replace(/^http/, "ws") + path;
}
