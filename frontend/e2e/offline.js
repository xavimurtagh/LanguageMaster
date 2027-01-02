// A unit is saved, the connection goes, and its lessons are done to the end: pages, sounds, typed and spoken
// answers, a conversation. Then it comes back, and what was done arrives once. The server is reached through
// a small go-between here, which can be cut: "gone" (nobody answers), "hang" (one bar of signal) or "bad"
// (the tunnel answers in its place).
const http = require('http');
const { chromium } = require('playwright');
const [, , B, SP] = process.argv;
let bad = 0;
const ok = (n, c) => { console.log(c ? 'PASS' : 'FAIL', n); if (!c) bad++; };

function between() {
  const state = { mode: 'ok', seen: [] };
  const server = http.createServer((q, r) => {
    state.seen.push(q.url);
    if (state.mode === 'gone') return q.socket.destroy();
    if (state.mode === 'hang') return;
    if (state.mode === 'bad') return r.writeHead(530).end('tunnel error');
    const on = http.request(B + q.url, { method: q.method, headers: q.headers }, (a) => { r.writeHead(a.statusCode, a.headers); a.pipe(r); });
    on.on('error', () => r.destroy());
    q.pipe(on);
  });
  return new Promise((f) => server.listen(0, '127.0.0.1', () => f({ state, server, url: `http://localhost:${server.address().port}` })));
}

/** Goes through the lesson on screen to its end, whatever comes. */
async function through(p, L, seen) {
  const rights = new Map();
  const typed = L.items.filter((i) => i.kind === 'type'); // never dropped, and always answered right here
  for (let step = 0; step < 200; step++) {
    await p.waitForSelector('.player-foot button, .lesson-done');
    if (await p.isVisible('.lesson-done')) return true;
    const body = await p.textContent('.player-body');
    if (await p.isVisible('.scene')) {
      if (await p.isVisible('text=Read it without sound')) await p.click('text=Read it without sound');
    } else if (await p.locator('.choice').count()) {
      const known = rights.get(body);
      await p.locator('.choice').nth(known ?? 0).click();
      await p.waitForTimeout(60);
      if (await p.locator('.choice.right').count()) rights.set(body, await p.locator('.choice').evaluateAll((c) => c.findIndex((x) => x.classList.contains('right'))));
      else continue; // a guess: its card follows
    } else if (await p.locator('.tile-bank').count()) {
      for (const t of L.items.find((i) => i.kind === 'tiles' && body.includes(i.prompt?.text ?? i.prompt?.en)).answer) await p.locator('.tile-bank .tile:enabled', { has: p.locator(`xpath=self::*[normalize-space(.)="${t}"]`) }).first().click();
      await p.click('.check-btn');
    } else if (await p.locator('.type-it').count()) {
      const it = typed.shift();
      await p.fill('.type-it input', seen.slip && !seen.typed ? seen.slip(it) : it.accepted[0]);
      await p.click('.check-btn');
      await p.waitForSelector('.player-foot.sheet');
      seen.typed = seen.typed ?? await p.textContent('.player-foot');
      seen.tones = [...(seen.tones ?? []), await p.getAttribute('.player-foot', 'class')];
    } else if (await p.locator('.task').count()) {
      if (await p.locator('.task .scene-play').count()) await p.click('.task .scene-play');
      if (seen.mission) await seen.mission();
      while (!(await p.locator('.player-foot .primary').count())) {
        await p.click('text=Type it instead'); await p.fill('.task-type input', 'un café, por favor'); await p.click('.task-type button');
        await p.click('.task button:has-text("Go on")');
      }
      seen.end = await p.textContent('.task');
    } else if (await p.locator('.hold-btn').count()) {
      if (!seen.spoke) {
        seen.spoke = true;
        await p.locator('.hold-btn').click(); await p.waitForTimeout(1700); await p.locator('.hold-btn').click();
        await p.waitForSelector('.hear-self');
        if (seen.spoken) await seen.spoken();
      } else { await p.click('.player-foot button'); await p.waitForTimeout(60); continue; }
    }
    await p.click('.player-foot .primary'); await p.waitForTimeout(60);
  }
  return false;
}

(async () => {
  const br = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--autoplay-policy=no-user-gesture-required'] });
  async function visitor(width, scheme) {
    const net = await between();
    const c = await br.newContext({ viewport: { width, height: 844 }, colorScheme: scheme, permissions: ['microphone'], hasTouch: width < 800 });
    const p = await c.newPage(); p.setDefaultTimeout(12000);
    const errs = []; p.on('pageerror', (e) => errs.push(e.message));
    await p.addInitScript(() => {
      window.sounds = [];
      const real = HTMLMediaElement.prototype.play;
      HTMLMediaElement.prototype.play = function () { const s = { src: this.src, rate: this.playbackRate, kept: this.preservesPitch }; window.sounds.push(s); const r = real.call(this); r.then(() => (s.ok = true), (e) => (s.ok = e.name)); return r; };
    });
    const cut = async (mode) => { net.state.mode = mode; net.state.seen = []; net.server.closeAllConnections(); await c.setOffline(mode === 'gone'); };
    const json = async (path) => (await p.request.get(`${B}${path}`, { headers: { cookie: (await c.cookies()).map((k) => `${k.name}=${k.value}`).join('; ') } })).json();
    const shot = (n, full = false) => p.screenshot({ path: `${SP}/offline-${n}.png`, fullPage: full });
    const fits = () => p.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth);
    return { net, c, p, errs, cut, json, shot, fits, url: net.url, end: async () => { await c.close(); net.server.closeAllConnections(); net.server.close(); } };
  }
  const silent = (p) => p.evaluate(() => window.sounds.filter((s) => !s.src.startsWith('blob:') || (s.ok !== true && s.ok !== 'AbortError')).map((s) => `${s.ok} ${decodeURIComponent(s.src)}`));
  const house = async (p, mark) => { const h = p.locator(`#${mark}`); if ((await h.getAttribute('aria-expanded')) !== 'true') await h.click(); };

  const spanish = async () => {
    const v = await visitor(390, 'light'); const { p } = v;
    await p.goto(`${v.url}/es/`); await p.waitForSelector('.variant-gate');
    await p.request.put(`${v.url}/api/profile/variant`, { data: { lang: 'es', variant: 'es-419' } });
    await p.goto(`${v.url}/es/`); await house(p, 'es-01');
    await v.shot('before');
    ok('nothing is stored before a unit is saved', await p.evaluate(async () => !(await navigator.serviceWorker.getRegistration()) && localStorage.getItem('lm_saved') === null));
    await p.click('.up-next .save-btn'); await p.waitForSelector('#es-01-detail >> text=Saving'); // one tap, both places say so
    await p.waitForSelector('.up-next >> text=✓ Saved for offline', { timeout: 60000 });
    ok('saved from the card: the house knows too', (await p.locator('#es-01-detail >> text=✓ Saved for offline').count()) === 1 && (await p.locator('.save-btn').count()) === 0);
    await v.shot('saved');
    ok('saved, and it fits', await v.fits());
    const L = await v.json('/api/learn/lesson/es-01/words1?seed=0');
    const G = await v.json('/api/learn/lesson/es-01/words2?seed=0');

    await v.cut('gone');
    await p.goto(`${v.url}/es/`); await p.waitForSelector('.no-connection');
    await house(p, 'es-02'); await p.waitForSelector('#es-02-detail .save-offline'); ok('a unit that isn\'t saved says so', /Not saved on this device/.test(await p.textContent('#es-02-detail')));
    await v.shot('home', true);
    await p.click('.up-next-go'); await p.waitForSelector('.scene'); await p.click('text=Play the scene'); await p.waitForSelector('text=Play it again', { timeout: 30000 });
    ok('the whole scene is heard', (await p.evaluate(() => window.sounds.filter((s) => s.ok === true).length)) >= L.items[0].info.lines.length);
    await p.click('.player-foot .primary'); await p.waitForTimeout(300);
    const seen = { slip: (it) => it.accepted[0].normalize('NFD').replace(/\p{Mn}/gu, '') };
    seen.spoken = async () => { await p.click('.hear-self button:has-text("You")'); await p.waitForTimeout(300); await p.click('.hear-self button:has-text("The voice")'); await p.waitForTimeout(300); await v.shot('speaking'); ok('speaking fits', await v.fits()); };
    ok('a lesson is done to its end without a connection', await through(p, L, seen));
    await p.waitForTimeout(500); await v.shot('done', true);
    const done = await p.textContent('.lesson-done');
    ok('it says the lesson is kept, and where they stand', /kept on this device/.test(done) && /1 of 5 lessons/.test(done) && !/couldn't be saved/.test(done));
    ok(`every sound was on the device ${await silent(p)}`, (await silent(p)).length === 0);
    await p.click('.done-actions a:has-text("Next")'); await p.waitForSelector('.player');
    ok('the next lesson opens, and is done', /lesson=words2/.test(p.url()) && await through(p, G, seen));
    ok(`every sound of it too ${await silent(p)}`, (await silent(p)).length === 0);
    await p.goto(`${v.url}/es/`); await p.waitForSelector('.no-connection');
    ok('the map knows what was done', /Lesson 3 of 5/.test(await p.textContent('.up-next')) && (await p.locator('.week-day.today.done').count()) === 1);
    await p.goto(`${v.url}/es/review/`); ok('a page that isn\'t here says so', /needs a connection/.test(await p.textContent('main')));
    await v.shot('elsewhere');
    await p.goto(`${v.url}/es/learn/?unit=es-02&lesson=words1`); await p.waitForSelector('.lesson-done .error');
    ok('a lesson that isn\'t here says so', /isn't saved on this device/.test(await p.textContent('.lesson-done')));
    await p.goto(`${v.url}/es/`); await p.waitForSelector('.no-connection');

    v.net.state.mode = 'ok'; v.net.state.seen = []; await v.c.setOffline(false);
    await p.waitForSelector('.no-connection', { state: 'detached' }); await p.waitForSelector('.up-next');
    ok('back online, the map comes from the server again', !(await p.locator('.no-connection').count()));
    const at = (await v.json('/api/learn/course?lang=es')).path[0];
    ok('back online, the lessons are in the account', at.lessons[0].done && at.lessons[1].done && at.done === 2);
    ok('each was sent once', v.net.state.seen.filter((u) => u.includes('/complete')).length === 2);
    v.net.state.seen = [];
    await p.reload(); await p.waitForSelector('.up-next'); await p.waitForTimeout(500);
    ok('and not again', !v.net.state.seen.some((u) => u.includes('/complete')) && /Lesson 3 of 5/.test(await p.textContent('.up-next')));

    for (const mode of ['bad', 'hang']) { // the phone thinks it is online
      await v.cut(mode);
      await p.goto(`${v.url}/es/learn/?unit=es-01&lesson=words1`, { waitUntil: 'commit' }); await p.waitForSelector('.scene', { timeout: 25000 });
      ok(`${mode}: the saved lesson opens`, true);
    }
    await v.cut('ok');
    await p.goto(`${v.url}/es/`); await house(p, 'es-01'); await p.click('#es-01-detail >> text=Remove'); await p.waitForSelector('#es-01-detail .save-btn');
    ok('removed, nothing is left of it', await p.evaluate(() => new Promise((f) => { const o = indexedDB.open('mono'); o.onsuccess = () => { const q = o.result.transaction('sounds').objectStore('sounds').count(); q.onsuccess = () => f(q.result === 0); }; })));
    ok(`no page errors ${v.errs}`, !v.errs.length); await v.end();
  };

  const conversation = async () => {
    const v = await visitor(1280, 'dark'); const { p } = v;
    await p.goto(`${v.url}/es/`); await p.waitForSelector('.variant-gate');
    await p.request.put(`${v.url}/api/profile/variant`, { data: { lang: 'es', variant: 'es-ES' } });
    await p.goto(`${v.url}/es/`); await house(p, 'es-05'); await p.click('#es-05-detail >> text=Save for offline');
    await p.waitForSelector('text=✓ Saved for offline', { timeout: 60000 }); await v.shot('desktop');
    const L = {}; for (const l of ['words2', 'phrases', 'dialogue']) L[l] = await v.json(`/api/learn/lesson/es-05/${l}?seed=0`);
    await v.cut('gone');
    for (const l of ['words2', 'phrases', 'dialogue']) {
      await p.goto(`${v.url}/es/learn/?unit=es-05&lesson=${l}`); await p.waitForSelector('.player');
      const seen = {};
      if (l === 'dialogue') seen.mission = async () => {
        await p.waitForSelector('.task .hold-btn'); await p.locator('.hold-btn').click(); await p.waitForTimeout(1700); await p.locator('.hold-btn').click();
        await p.waitForSelector('.hear-self'); await v.shot('mission', true); await p.click('.task button:has-text("Go on")');
      };
      ok(`unit 5 ${l}: done without a connection`, await through(p, L[l], seen));
      if (l === 'dialogue') ok('the conversation ends, and claims nothing it doesn\'t know', /You did it\./.test(seen.end) && !/all your own|without looking/.test(seen.end));
      ok(`unit 5 ${l}: every sound was on the device ${await silent(p)}`, (await silent(p)).length === 0);
    }
    ok(`unit 5: no page errors ${v.errs}`, !v.errs.length); await v.end();
  };

  const japanese = async () => {
    const v = await visitor(320, 'dark'); const { p } = v;
    await p.goto(`${v.url}/ja/`); await p.evaluate(() => localStorage.setItem('lm_romaji', '1')); await p.goto(`${v.url}/ja/`);
    await p.waitForSelector('.up-next');
    await house(p, 'ja-01'); await p.click('#ja-01-detail >> text=Save for offline'); await p.waitForSelector('#ja-01-detail >> text=✓ Saved for offline', { timeout: 60000 });
    const k = (await v.json('/api/learn/course?lang=ja')).path[0].id;
    await house(p, `kana-${k}`); await p.click(`#kana-${k}-detail >> text=Save for offline`); await p.waitForSelector(`#kana-${k}-detail >> text=✓ Saved for offline`, { timeout: 90000 });
    await v.shot('japanese'); ok('Japanese fits at 320', await v.fits());
    const K = await v.json(`/api/learn/kana/${k}?seed=0`); const L = await v.json('/api/learn/lesson/ja-01/phrases?seed=0');
    await v.cut('gone');
    await p.goto(`${v.url}/ja/learn/?kana=${k}`); await p.waitForSelector('.player');
    const a = {}; ok('a kana set is done without a connection', await through(p, K, a));
    ok('and is complete', /Set complete/.test(await p.textContent('.lesson-done')));
    ok(`every kana was on the device ${await silent(p)}`, (await silent(p)).length === 0);
    await p.goto(`${v.url}/ja/learn/?unit=ja-01&lesson=phrases`); await p.waitForSelector('.player');
    const b = {}; ok('a Japanese lesson too', await through(p, L, b));
    const tones = [...(a.tones ?? []), ...(b.tones ?? [])];
    ok(`typed Japanese is checked on the device (${tones.length})`, tones.length > 0 && tones.every((t) => /right/.test(t)));
    ok(`its sounds too ${await silent(p)}`, (await silent(p)).length === 0);
    await v.shot('japanese-done', true); ok('the end fits at 320', await v.fits());
    ok(`Japanese: no page errors ${v.errs}`, !v.errs.length); await v.end();
  };

  // Nothing saved: a connection that breaks in the middle loses nothing either.
  const unprepared = async () => {
    const v = await visitor(390, 'dark'); const { p } = v;
    await p.goto(`${v.url}/es/`); await p.waitForSelector('.variant-gate');
    await p.request.put(`${v.url}/api/profile/variant`, { data: { lang: 'es', variant: 'es-ES' } });
    await p.route('**/api/learn/course**', async (r) => { const a = await r.fetch(); await r.fulfill({ json: { ...(await a.json()), plan: 'free' } }); });
    await p.goto(`${v.url}/es/`); await p.waitForSelector('.up-next'); await house(p, 'es-01'); await p.waitForTimeout(400);
    ok('saving is part of Plus: others aren\'t offered it', !(await p.locator('.save-offline').count()));
    await p.unroute('**/api/learn/course**');
    const L = await v.json('/api/learn/lesson/es-04/phrases?seed=0');
    await p.goto(`${v.url}/es/learn/?unit=es-04&lesson=phrases`); await p.waitForSelector('.player');
    await v.cut('gone');
    ok('a lesson that was open is done to its end', await through(p, L, {}));
    ok('and kept', /kept on this device/.test(await p.textContent('.lesson-done')));
    v.net.state.mode = 'ok'; await v.c.setOffline(false); await p.waitForTimeout(1500);
    ok('it arrives by itself', (await v.json('/api/learn/course?lang=es')).path[3].lessons[3].done);
    ok(`unprepared: no page errors ${v.errs}`, !v.errs.length); await v.end();
  };

  const only = process.env.ONLY?.split(',');
  const parts = { spanish, conversation, japanese, unprepared };
  await Promise.all(Object.entries(parts).filter(([n]) => !only || only.includes(n)).map(([n, f]) => f().catch((e) => ok(`${n}: ${e.message.split('\n').slice(0, 4).join(' ')}`, false))));
  await br.close();
  process.exit(bad ? 1 : 0);
})();
