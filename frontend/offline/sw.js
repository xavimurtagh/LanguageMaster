// Opens the app's pages without a connection. The lessons themselves are in the browser's database
// (lib/offline.ts). `build.mjs` fills in the two lines below and puts this file beside the pages.
// It is only switched on by saving a unit. With a connection the pages always come from the server,
// so an update shows at once.
const VERSION = "__VERSION__";
const FILES = ["__FILES__"];
const PICS = "kept-pics"; // the small pictures of the kept cards, put there by lib/offline.ts
const NO_PAGE = "/offline/"; // for the pages that aren't here
const WAIT_MS = 4000; // with a saved page to show, this long for the server

self.addEventListener("install", (e) => {
  self.skipWaiting();
  e.waitUntil(
    (async () => {
      const cache = await caches.open(VERSION);
      await Promise.all(
        FILES.map(async (f) => {
          // Files with a fingerprint in their name never change: those of the last version are still good.
          const had = f.startsWith("/_next/static/") && (await caches.match(f));
          if (had) return cache.put(f, had);
          const resp = await fetch(f, { cache: "no-cache" });
          if (!resp.ok) throw new Error(`${f}: ${resp.status}`);
          return cache.put(f, resp);
        }),
      );
    })(),
  );
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    (async () => {
      for (const name of await caches.keys()) if (name.startsWith("mono-") && name !== VERSION) await caches.delete(name);
      await self.clients.claim();
    })(),
  );
});

async function page(request, path) {
  const saved = await caches.match(path);
  const asked = fetch(request).then((resp) => {
    if ((resp.status >= 502 && resp.status <= 504) || resp.status >= 520) throw new Error("no server");
    return resp;
  });
  const late = new Promise((_, reject) => setTimeout(reject, WAIT_MS, new Error("too slow")));
  try {
    return await (saved ? Promise.race([asked, late]) : asked);
  } catch {
    asked.catch(() => undefined);
    return saved ?? (await caches.match(NO_PAGE)) ?? Response.error();
  }
}

/** A kept picture at once; if it was drawn anew, the new one comes next time. */
async function picture(e) {
  const path = new URL(e.request.url).pathname;
  const kept = await caches.match(path, { cacheName: PICS });
  if (!kept) return fetch(e.request);
  const renew = async () => {
    const resp = await fetch(path);
    if (resp.ok) await (await caches.open(PICS)).put(path, resp);
  };
  e.waitUntil(renew().catch(() => undefined));
  return kept;
}

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  if (e.request.mode === "navigate") {
    // Only the app's own pages: not the testers' links, which have to reach the server.
    if (/^\/(api|go|test|ws)(\/|$)/.test(url.pathname)) return;
    e.respondWith(page(e.request, url.pathname.endsWith("/") ? url.pathname : `${url.pathname}/`));
  } else if (FILES.includes(url.pathname)) {
    e.respondWith(caches.match(url.pathname).then((had) => had ?? fetch(e.request)));
  } else if (url.pathname.startsWith("/pics/")) {
    e.respondWith(picture(e));
  }
});
