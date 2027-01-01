// The strict rule of iPhones: a player that never started from a tap makes no sound. One tap must be
// enough for a whole scene, for the sound that comes by itself after it, and for the Speak page.
// A tap counts for about 5 s here, and Playwright looking at the page counts as one: so the sounds
// come slowly, and while they should play this only waits.
const { chromium } = require('playwright');
const [, , B, SP] = process.argv;
let bad = 0;
const ok = (n, c) => { console.log(c ? 'PASS' : 'FAIL', n); if (!c) bad++; };
(async () => {
  const br = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--autoplay-policy=user-gesture-required'] });
  await Promise.all([true, false].map(async (webm) => { // an iPhone before iOS 18.4 can't record webm
    const c = await br.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, permissions: ['microphone'] });
    const p = await c.newPage(); p.setDefaultTimeout(12000);
    const errs = []; p.on('pageerror', (e) => errs.push(e.message));
    const sent = []; p.on('request', (r) => r.url().includes('/assess') && sent.push(r.postDataBuffer()?.length ?? 0));
    await p.addInitScript((webm) => {
      window.sounds = [];
      const real = HTMLMediaElement.prototype.play;
      HTMLMediaElement.prototype.play = function () {
        const s = { src: this.src.slice(0, 200), ok: null }; window.sounds.push(s);
        const r = real.call(this); r.then(() => { s.ok = true; }, (e) => { s.ok = e.name; }); return r;
      };
      if (webm) return;
      const R = window.MediaRecorder; const sees = R.isTypeSupported.bind(R);
      window.MediaRecorder = class extends R {
        constructor(s, o) { if (/webm/.test(o?.mimeType ?? '')) throw new DOMException('no webm here', 'NotSupportedError'); super(s); Object.defineProperty(this, 'mimeType', { value: 'audio/mp4' }); }
        static isTypeSupported(t) { return !/webm/.test(t) && (t === 'audio/mp4' || sees(t)); }
      };
    }, webm);
    const blocked = () => p.evaluate(() => window.sounds.filter((s) => s.ok === 'NotAllowedError').length);
    const spoken = () => p.evaluate(() => window.sounds.filter((s) => s.ok === true && s.src.includes('/api/audio')).length);
    const T = webm ? 'phone' : 'older iPhone';
    await p.goto(`${B}/es/`); await p.waitForSelector('.variant-gate');
    await p.request.put(`${B}/api/profile/variant`, { data: { lang: 'es', variant: 'es-ES' } });
    const L = await (await p.request.get(`${B}/api/learn/lesson/es-01/words1?seed=0`)).json();
    await p.goto(`${B}/es/learn/?unit=es-01&lesson=words1`); await p.waitForSelector('.scene');
    await p.route('**/api/audio?**', async (r) => { await new Promise((f) => setTimeout(f, 2200)); await r.continue(); });
    await p.tap('text=Play the scene'); await p.waitForTimeout(14000);
    ok(`${T}: one tap plays all ${L.items[0].info.lines.length} lines`, (await spoken()) >= L.items[0].info.lines.length && (await blocked()) === 0);
    await p.unroute('**/api/audio?**');
    const before = await spoken();
    await p.tap('.player-foot .primary'); await p.waitForTimeout(1500);
    ok(`${T}: the next step speaks by itself`, (await spoken()) > before && (await blocked()) === 0);
    await p.goto(`${B}/es/speak/?text=Hola`); await p.waitForSelector('.hold-btn');
    await p.route('**/api/speak', async (r) => { await new Promise((f) => setTimeout(f, 5500)); await r.continue(); });
    await p.locator('button:has-text("Listen")').first().tap(); await p.waitForTimeout(7000);
    ok(`${T}: Listen on the Speak page is heard`, (await p.evaluate(() => window.sounds.some((s) => s.ok === true && s.src.startsWith('blob:')))) && (await blocked()) === 0);
    await p.locator('.hold-btn').first().tap(); await p.waitForTimeout(1500);
    await p.locator('.hold-btn').first().tap(); await p.waitForTimeout(2500);
    ok(`${T}: what they say is sent`, sent.length === 1 && sent[0] > 1000);
    await p.screenshot({ path: `${SP}/phone-${webm ? 'new' : 'old'}.png` });
    await p.setViewportSize({ width: 390, height: 664 }); // what Safari's own bars leave of it
    const clear = (sel) => p.waitForFunction((s) => { const a = [...document.querySelectorAll(s)].at(-1)?.getBoundingClientRect(); const f = document.querySelector('.player-foot')?.getBoundingClientRect(); return a && f && a.top >= 0 && a.bottom <= f.top; }, sel, { timeout: 3000 }).then(() => true, () => false);
    await p.goto(`${B}/es/learn/?unit=es-05&lesson=dialogue`); await p.tap('.task .primary'); await p.waitForSelector('.task .hold-btn');
    ok(`${T}: in the conversation, what to say and the button are in view`, (await clear('.task .say-goal')) && (await clear('.task .hold-btn')));
    await p.tap('text=Skip this turn'); await p.waitForTimeout(300);
    ok(`${T}: on the next turn too`, (await clear('.task .say-goal')) && (await clear('.task .hold-btn')));
    await p.goto(`${B}/es/learn/?unit=es-05&lesson=phrases`); await p.waitForSelector('.scene');
    for (let i = 0; i < 9 && !(await p.locator('.tell-pictures.many').count()); i++) { await p.locator('.player-foot .primary, .player-foot button').last().tap(); await p.waitForTimeout(150); }
    ok(`${T}: telling the whole story, the button is in view`, await clear('.speak-it .hold-btn'));
    ok(`${T}: no errors ${errs}`, errs.length === 0);
    await c.close();
  }));
  await br.close(); process.exit(bad ? 1 : 0);
})();
