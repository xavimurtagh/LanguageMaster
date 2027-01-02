// After `next build`: writes out/sw.js, with the list of files the lessons need without a connection.
import { createHash } from "node:crypto";
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const out = new URL("../out/", import.meta.url);
const read = (path) => readFileSync(new URL(`.${path}`, out));
const langs = readdirSync(out).filter((d) => /^[a-z]{2}$/.test(d));
const pages = ["/", "/offline/", ...langs.flatMap((l) => [`/${l}/`, `/${l}/learn/`, `/${l}/review/`])];

const files = new Set(pages);
for (const page of pages) {
  const html = read(join(page, "index.html").replaceAll("\\", "/")).toString();
  for (const [, file] of html.matchAll(/(\/_next\/static\/[^"'\\?\s)]+\.(?:js|css|woff2))/g)) files.add(file);
}
// The fonts are named in the styles, by where they are from there.
for (const css of [...files].filter((f) => f.endsWith(".css")))
  for (const [, url] of read(css).toString().matchAll(/url\(([^)]+\.woff2)\)/g)) files.add(new URL(url, `http://x${css}`).pathname);

const list = [...files].sort(); // as the browser asks for them: %5Blang%5D
const version = createHash("sha256");
for (const f of list) version.update(f).update(read(f.endsWith("/") ? `${f}index.html` : decodeURI(f)));
const sw = readFileSync(new URL("sw.js", import.meta.url), "utf8");
version.update(sw);
writeFileSync(new URL("sw.js", out), sw.replace('"__VERSION__"', `"mono-${version.digest("hex").slice(0, 16)}"`).replace('["__FILES__"]', JSON.stringify(list)));
console.log(`Offline: ${list.length} files for ${pages.length} pages in sw.js`);
