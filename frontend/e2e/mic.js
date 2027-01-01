// A phone's microphone opens late, the finger knocks on the glass, and who answers from memory thinks first.
// A slow tap must still listen until they have spoken.
const { chromium } = require('playwright');
const [, , B] = process.argv;
let bad = 0;
const ok = (n, c) => { console.log(c ? 'PASS' : 'FAIL', n); if (!c) bad++; };
(async () => {
  const br = await chromium.launch({ args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', '--autoplay-policy=no-user-gesture-required'] });
  await Promise.all([['quick tap', 80], ['slow tap', 650], ['held a second, then spoke', 1100], ['held while speaking', 4200], ['tap, and a microphone that hides the quiet', 80]].map(async ([T, hold]) => {
    const c = await br.newContext({ viewport: { width: 390, height: 664 }, permissions: ['microphone'] });
    const p = await c.newPage(); p.setDefaultTimeout(12000);
    const errs = []; p.on('pageerror', (e) => errs.push(e.message));
    const sent = []; p.on('request', (r) => r.url().includes('/assess') && sent.push(Date.now()));
    // Some phones send nothing at all between words, so that the word is the quietest sound there is.
    if (T.includes('hides')) await p.addInitScript(() => {
      const real = AnalyserNode.prototype.getFloatTimeDomainData;
      AnalyserNode.prototype.getFloatTimeDomainData = function (wave) { real.call(this, wave); if (Math.hypot(...wave) / Math.sqrt(wave.length) < 0.15) wave.fill(0); };
    });
    await p.addInitScript(() => {
      navigator.mediaDevices.getUserMedia = async () => {
        await new Promise((r) => setTimeout(r, 400));
        const a = new AudioContext(); const d = a.createMediaStreamDestination(); const g = a.createGain(); const o = a.createOscillator();
        g.gain.value = 0; o.connect(g).connect(d); o.start();
        const t = a.currentTime;
        g.gain.setValueAtTime(0.6, t + 0.25); g.gain.setValueAtTime(0, t + 0.3); // the finger
        g.gain.setValueAtTime(0.3, t + 2.6); g.gain.setValueAtTime(0, t + 3); // the word
        window.spokenAt = Date.now() + 3000;
        return d.stream;
      };
    });
    await p.goto(`${B}/es/`); await p.waitForSelector('.variant-gate');
    await p.request.put(`${B}/api/profile/variant`, { data: { lang: 'es', variant: 'es-419' } });
    await p.goto(`${B}/es/speak/?text=Hola`); await p.waitForSelector('.hold-btn');
    const b = await p.locator('.hold-btn').first().boundingBox();
    await p.mouse.move(b.x + 30, b.y + 20); await p.mouse.down(); await p.waitForTimeout(hold); await p.mouse.up();
    await p.waitForTimeout(6500 - hold);
    const after = sent.length ? sent[0] - (await p.evaluate(() => window.spokenAt)) : null;
    ok(`${T}: sent once, ${after} ms after the word`, sent.length === 1 && after > -50 && after < 2500);
    ok(`${T}: no complaint, no errors ${errs}`, !errs.length && (await p.locator('text=too short').count()) === 0);
    await c.close();
  }));
  await br.close(); process.exit(bad ? 1 : 0);
})().catch((e) => { console.log('FAIL', e.message.slice(0, 400)); process.exit(1); });
