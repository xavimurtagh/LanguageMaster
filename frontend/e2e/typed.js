// The app's own checker of typed answers (lib/answers.ts, for when there is no connection) must say what the
// server says: every answer of both courses, as it is, and with the slips people make.
const fs = require('fs');
const path = require('path');
const ts = require('typescript');
const [, , B] = process.argv;
let bad = 0;
const ok = (n, c) => { console.log(c ? 'PASS' : 'FAIL', n); if (!c) bad++; };
const code = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../lib/answers.ts'), 'utf8'), { compilerOptions: { module: 'commonjs', target: 'es2022' } }).outputText;
const mod = { exports: {} };
new Function('exports', 'module', code)(mod.exports, mod);
const { checkHere } = mod.exports;

let cookie = '';
async function call(url, body) {
  const r = await fetch(B + url, { headers: { cookie, 'content-type': 'application/json' }, method: body ? 'POST' : 'GET', body: body && JSON.stringify(body) });
  cookie = r.headers.get('set-cookie')?.split(';')[0] ?? cookie;
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r.json();
}
const bare = (s) => s.normalize('NFD').replace(/\p{Mn}/gu, '');
function esTries(item) {
  const a = item.accepted[0];
  const mid = Math.floor(a.length / 2);
  return [...item.accepted, ...(item.also ?? []), bare(a), a.replace(/ /g, ''), a.slice(0, mid) + a.slice(mid + 1), `${a}s`, `${a.slice(0, mid)}x${a.slice(mid + 1)}`,
    ` ${a.toUpperCase()}!`, a.replace(/\bveinte\b/, '20').replace(/\bdos\b/, '2').replace(/\btreinta y cinco\b/, '35'), 'no sé', '¿?'];
}
function jaTries(item) {
  return item.check.slice(0, 2).flatMap((t) => {
    const kana = Object.entries(t.readings).reduce((s, [k, r]) => s.replaceAll(k, r), t.text);
    const swap = [['は', 'が'], ['が', 'は'], ['を', 'に'], ['に', 'で'], ['これ', 'それ'], ['ここ', 'そこ'], ['の', 'も']].map(([x, y]) => kana.replace(x, y));
    return [t.text, kana, t.romaji, t.spelled, t.romaji.replace(/ /g, ''), t.romaji.replace('shi', 'si').replace('tsu', 'tu'), t.romaji.replace(/([aiueo])\1|ou/, (m) => m[0]),
      kana.slice(0, -1), t.romaji.slice(0, -1), `${t.romaji}n`, kana.replace('う', ''), kana.replace('っ', ''), ...swap, ...Object.keys(t.other).slice(0, 3), 'わからない', '?'];
  });
}
(async () => {
  await call('/api/auth/me');
  for (const lang of ['es', 'ja']) {
    const nodes = (await call(`/api/learn/course?lang=${lang}`)).path;
    const tries = new Map();
    for (const n of nodes) {
      const pack = await call(`/api/offline/${n.type}/${n.id}`);
      for (const item of pack.lessons.flatMap((l) => l.items).filter((i) => i.kind === 'type'))
        for (const answer of new Set((lang === 'es' ? esTries : jaTries)(item))) tries.set(`${item.accepted}|${answer}`, [item, answer, pack.variant]);
    }
    const all = [...tries.values()];
    const off = [];
    let notes = 0;
    let guesses = 0;
    const one = async ([item, answer, variant]) => {
      const there = await call('/api/learn/check', { lang, answer, accepted: item.accepted, also: item.also ?? [] });
      const here = checkHere(item, answer, variant);
      // A word misspelled in kana: the server's dictionary guesses at it, and sometimes takes it for another one
      // (はいた, "I put on"). Whether that is "almost" or "wrong" may differ; what is right never does.
      if (here.verdict !== there.verdict && /[ぁ-ヿ]/.test(answer) && ![here.verdict, there.verdict].includes('correct')) guesses++;
      else if (here.verdict !== there.verdict) off.push(`${item.accepted} <- ${answer}: ${there.verdict} (${there.note}), here ${here.verdict} (${here.note})`);
      else if (here.expected !== there.expected || here.note !== there.note || (here.romaji ?? null) !== (there.romaji ?? null)) notes++;
    };
    const wait = [...all];
    await Promise.all([...Array(8)].map(async () => { while (wait.length) await one(wait.pop()); }));
    off.slice(0, 25).forEach((o) => console.log('  ', o));
    ok(`${lang}: ${all.length} answers, ${off.length} judged otherwise, ${notes} with another note, ${guesses} misspelled kana`, all.length > 500 && off.length === 0 && notes === 0 && guesses < all.length / 200);
  }
  process.exit(bad ? 1 : 0);
})();
