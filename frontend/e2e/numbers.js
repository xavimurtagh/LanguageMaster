// Unit 6, and the Japanese units with numbers and times, for someone who starts from nothing: every number and
// time is seen and heard before it is asked, is never guessed, and its picture comes back with every answer, in the lesson and in the cards.
const { chromium } = require('playwright');
const [, , B, SP] = process.argv;
let bad = 0;
const ok = (n, c) => { console.log(c ? 'PASS' : 'FAIL', n); if (!c) bad++; };
const one = async (br, [w, colorScheme, zoom, lang = 'es', unit = 'es-06', lessons = ['words1', 'words2', 'grammar', 'phrases', 'dialogue']]) => {
  const T = `${unit} ${w} ${colorScheme}${zoom > 1 ? ' 200%' : ''}`;
  const c = await br.newContext({ viewport: { width: w, height: 844 }, colorScheme, deviceScaleFactor: 1 });
  const p = await c.newPage(); p.setDefaultTimeout(8000);
  const errs = []; p.on('pageerror', (e) => errs.push(e.message));
  await p.addInitScript(() => { // what was said, in order: also what the browser had already
    window.said = [];
    const real = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () { window.said.push(new URL(this.src).searchParams.get('text')); return real.call(this); };
  });
  await p.request.get(`${B}/api/auth/me`); await p.goto(`${B}/${lang}/`);
  if (lang === 'es') { await p.waitForSelector('.variant-gate'); await p.request.put(`${B}/api/profile/variant`, { data: { lang, variant: 'es-ES' } }); } else await p.waitForLoadState();
  // What is written, without the small reading over it.
  const plain = (sel) => p.locator(sel).evaluateAll((all) => all.map((x) => { const c = x.cloneNode(true); c.querySelectorAll('rt, .romaji').forEach((r) => r.remove()); return c.textContent; }));
  const wide = []; const taken = new Set();
  const look = async (name) => {
    const over = await p.evaluate(() => [document.documentElement, ...document.querySelectorAll('.choice, .figure-set button, .info-card, .player-foot')]
      .filter((e) => e.scrollWidth > e.clientWidth + (e === document.documentElement ? 0 : 1)).map((e) => `${e.className || e.tagName} ${e.scrollWidth}/${e.clientWidth} ${e.innerText.slice(0, 20)}`));
    if (over.length) wide.push(`${name}: ${over}`);
    if (taken.has(name)) return; taken.add(name);
    await p.screenshot({ path: `${SP}/numbers-${unit}-${w}-${name}.png`, fullPage: true });
  };
  for (const lesson of lessons) {
    const L = await (await p.request.get(`${B}/api/learn/lesson/${unit}/${lesson}?seed=0`)).json();
    await p.goto(`${B}/${lang}/learn/?unit=${unit}&lesson=${lesson}`); await p.waitForSelector('.player-body');
    if (zoom > 1) await p.addStyleTag({ content: 'html{font-size:200%!important}' });
    let missed = false, reminded = 0, pictured = 0, sets = 0;
    for (let n = 0; n < 90 && !await p.locator('.lesson-done').count(); n++) {
      await p.waitForSelector('.player-foot button, .lesson-done');
      if (await p.locator('.lesson-done').count()) break;
      const step = `${lesson}-${await p.getAttribute('.segments', 'aria-valuenow')}`;
      const next = async (b = '.player-foot .primary') => { await p.click(b); await p.waitForFunction((s) => document.querySelector('.lesson-done') || document.querySelector('.segments')?.getAttribute('aria-valuenow') !== s, step.split('-')[1]); };
      if (await p.locator('.figure-set').count()) {
        sets++;
        const first = unit === 'es-06' && lesson === 'words1' && sets === 1;
        if (first) { await p.waitForTimeout(100); await p.click('text=Hear them all'); await p.waitForFunction(() => document.querySelector('.figure-set .now')); }
        await look(`${lesson}-set${sets}`);
        if (first) {
          ok(`${T} the picture being said stands out`, true);
          await p.waitForFunction(() => !document.querySelector('.figure-set .now'));
          ok(`${T} all five are heard`, await p.evaluate(() => window.said.slice(-5).join()) === 'uno,dos,tres,cuatro,cinco');
        }
        await next(); continue;
      }
      if (await p.locator('.info-card').count()) { if (await p.locator('.info-card .figure').count()) await look(`${lesson}-card`); await next(); continue; }
      if (await p.locator('.speak-it').count()) { await look(`${lesson}-speak`); await next('text=Skip this one'); continue; }
      const [text] = await plain('.player-body'); const head = await p.innerText('.instruction');
      let it; const heard = await p.locator('.play-big').count() ? await p.evaluate(() => window.said.at(-1)) : null;
      if (await p.locator('.type-it').count()) {
        it = L.items.find((i) => i.kind === 'type' && (heard ? i.prompt.audio === heard : i.prompt.text && text.includes(i.prompt.text)));
        await look(`${lesson}-type`); await p.fill('.type-it input', it.accepted[0]); await p.click('.check-btn');
      } else if (await p.locator('.tiles').count()) {
        it = L.items.find((i) => i.kind === 'tiles' && text.includes(i.prompt.text));
        await look(`${lesson}-tiles`);
        for (const t of it.answer) await p.locator('.tile-bank .tile').evaluateAll((all, t) => all.find((x) => { const c = x.cloneNode(true); c.querySelectorAll('rt').forEach((r) => r.remove()); return !x.disabled && c.textContent === t; }).click(), t);
        await p.click('.check-btn');
      } else {
        const sig = (await plain('.choice .target')).join('|');
        it = L.items.find((i) => i.kind === 'choose' && i.instruction === head && i.choices.map((x) => x.text).join('|') === sig && (heard ? i.prompt.audio === heard : i.prompt.text && text.includes(i.prompt.text.split('___')[0].trim())));
        if (!it) throw new Error(`${T} ${lesson}: no item for ${head} ${sig}`);
        if (it.guess) throw new Error(`${T} a beginner is asked to guess ${it.term}`);
        if (it.choices[0].pic) { pictured++; await look(`${lesson}-choose`); if (it.choices[0].pic.includes(':') && it.term) await look(`${lesson}-parts`); } else if (it.prompt.pic) await look(`${lesson}-name`);
        const wrong = !missed && it.pic && it.choices[0].pic; if (wrong) missed = it;
        await p.locator('.choice').nth(wrong ? (it.answer + 1) % it.choices.length : it.answer).click();
      }
      await p.waitForSelector('.player-foot.right, .player-foot.wrong');
      const shown = await p.locator('.player-foot .figure').count();
      if (it.pic ? shown !== 1 || await p.getAttribute('.player-foot .figure', 'aria-label') !== (it.pic === '?' ? null : it.pic) : shown) { ok(`${T} ${step} ${it.instruction} ${it.pic} has its picture after the answer`, false); } else if (it.pic) reminded++;
      await look(`${lesson}-${await p.locator('.player-foot.wrong').count() ? 'wrong' : it.pic ? 'right' : 'plain'}`);
      await next();
    }
    ok(`${T} ${lesson} is done: ${sets} sets, ${pictured} questions with pictures, ${reminded} reminders`, await p.locator('.lesson-done').count() === 1 && reminded > 0);
  }
  await p.goto(`${B}/${lang}/review/`);
  let figure = false;
  for (let n = 0; n < 12 && !figure; n++) {
    const show = p.locator('button', { hasText: /show|answer|check/i }).first();
    if (!await show.waitFor().then(() => true, () => false)) break; // the cards may take a moment to come
    await show.click(); await p.waitForTimeout(100);
    figure = await p.locator('.review-back .figure').count() > 0;
    if (figure) { await look('review'); break; }
    await p.keyboard.press('3');
  }
  ok(`${T} the picture comes with the answer of its card`, figure);
  ok(`${T} nothing runs over the edge ${wide}`, !wide.length);
  ok(`${T} no errors ${errs}`, !errs.length);
  await c.close();
};
(async () => {
  const br = await chromium.launch({ args: ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'] });
  await Promise.all([[390, 'light', 1], [1280, 'dark', 1], [320, 'dark', 2],
    [390, 'dark', 1, 'ja', 'ja-04', ['words1', 'grammar']], [320, 'light', 2, 'ja', 'ja-04', ['words1', 'grammar']],
    [1280, 'light', 1, 'ja', 'ja-05', ['words1', 'grammar']], [390, 'light', 1, 'ja', 'ja-08', ['words1', 'grammar']]].map((x) => one(br, x).catch((e) => ok(`${x[4] ?? 'es-06'} ${x[0]}: ${e.message.slice(0, 300)}`, false))));
  await br.close(); process.exit(bad ? 1 : 0);
})().catch((e) => { console.log('FAIL', e.message.slice(0, 600)); process.exit(1); });
