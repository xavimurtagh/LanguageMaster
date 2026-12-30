const { chromium } = require('playwright');
const B = 'http://localhost:8765', SP = process.argv[2];
const strip = (s) => s.normalize('NFD').replace(/[\u0301\u0303\u0308]/g, '').normalize('NFC');
(async () => {
  const browser = await chromium.launch();
  const results = []; const ok = (n, c) => results.push(`${c ? 'PASS' : 'FAIL'} ${n}`);
  for (const scheme of ['light', 'dark']) {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, colorScheme: scheme });
    const page = await ctx.newPage(); const errors = []; page.on('pageerror', e => errors.push(e.message));
    await page.goto(`${B}/es/`); await page.waitForSelector('.variant-gate');
    await page.request.put(`${B}/api/profile/variant`, { data: { lang: 'es', variant: 'es-ES' } });
    const shot = async (name) => { if (scheme === 'light' || /sheet|choose/.test(name) || name === 'many') await page.screenshot({ path: `${SP}/player-${name}-${scheme}.png` }); };

    // the last answer's sheet has gone, so the next question is there
    const moved = async () => { await page.waitForFunction(() => !document.querySelector('.player-foot.right, .player-foot.wrong, .player-foot.almost')); await page.waitForTimeout(150); };
    // --- phrases lesson: tiles, typing, sheets, speak
    const lesson = await (await page.request.get(`${B}/api/learn/lesson/es-04/phrases?seed=0`)).json();
    await page.goto(`${B}/es/learn/?unit=es-04&lesson=phrases`); await page.waitForSelector('.player');
    const text0 = await page.textContent('.lesson-shell');
    ok('no emoji in the player', !/[🔊🐢🎤💡✕]/u.test(text0));
    ok('segments match items', (await page.locator('.segments i').count()) === lesson.items.length);
    const queue = [...lesson.items]; let pos = 0, wrongDone = false, almostDone = false, accentDone = false, shotTiles = false;
    let askedLeave = false;
    while (pos < queue.length) {
      const it = queue[pos];
      if (pos === 6 && scheme === 'light' && !askedLeave) {
        askedLeave = true; let asked = false;
        page.once('dialog', async (d) => { asked = true; await d.dismiss(); });
        await page.click('a[aria-label="Leave lesson"]'); await page.waitForTimeout(300);
        ok('leaving mid-lesson asks first, and staying keeps the lesson', asked && page.url().includes('lesson=phrases') && await page.isVisible('.player'));
      }
      if (it.kind === 'tiles') {
        if (!shotTiles) { await shot('tiles'); shotTiles = true; }
        const used = new Set();
        for (const t of it.answer) {
          const btns = page.locator('.tile-bank .tile');
          const n = await btns.count();
          for (let i = 0; i < n; i++) { if (!used.has(i) && (await btns.nth(i).getAttribute('lang')) && (await btns.nth(i).innerText()).trim() === t && await btns.nth(i).isEnabled()) { used.add(i); await btns.nth(i).click(); break; } }
        }
        await page.click('.check-btn');
      } else if (it.kind === 'type') {
        const want = it.accepted[0];
        if (!wrongDone && strip(want) === want) {
          await page.fill('.type-it input', 'xyz qwerty'); await page.click('.check-btn');
          await page.waitForSelector('.player-foot.wrong'); ok('wrong sheet says Not yet', /Not yet/.test(await page.textContent('.player-foot')));
          ok('wrong answer queued again', (await page.locator('.segments i').count()) === queue.length + 1);
          await shot('sheet-wrong'); queue.push(it); wrongDone = true;
          await page.keyboard.press('Enter'); pos++; await moved(); continue;
        }
        if (!almostDone && strip(want) !== want) {
          await page.fill('.type-it input', strip(want)); await page.click('.check-btn');
          await page.waitForSelector('.player-foot.almost'); ok('almost sheet', /Almost/.test(await page.textContent('.player-foot')));
          await page.waitForTimeout(250); await shot('sheet-almost'); almostDone = true;
          await page.keyboard.press('Enter'); pos++; await moved(); continue;
        }
        if (!accentDone) {
          await page.fill('.type-it input', 'cafe');
          await page.locator('.type-it input').evaluate((e) => e.setSelectionRange(3, 4));
          await page.click('.accent-key:text-is("é")');
          ok('accent key replaces the selection', (await page.inputValue('.type-it input')) === 'café');
          await shot('type-accents'); accentDone = true;
        }
        await page.fill('.type-it input', want); await page.click('.check-btn');
        await page.waitForSelector('.player-foot.right');
      } else if (it.kind === 'speak') {
        await page.click('.player-foot button:has-text("Skip")'); pos++; await moved(); continue;
      } else if (it.kind === 'info') {
        await page.keyboard.press('Enter'); pos++; await moved(); continue;
      }
      if (it.kind === 'tiles' && pos === 0) await shot('sheet-right');
      await page.waitForSelector('.player-foot.sheet');
      await page.keyboard.press('Enter'); pos++; await moved();
    }
    await page.waitForSelector('.lesson-done', { timeout: 10000 });
    ok('phrases lesson finishes', true);

    // --- words lesson: number keys on a choice, marks, sound switch, leave confirm
    const words = await (await page.request.get(`${B}/api/learn/lesson/es-04/words1?seed=0`)).json();
    await page.goto(`${B}/es/learn/?unit=es-04&lesson=words1`); await page.waitForSelector('.player');
    let i = 0;
    while (words.items[i].kind === 'info') { await page.keyboard.press('Enter'); i++; await page.waitForTimeout(120); }
    const firstChoose = words.items.findIndex((x, j) => j >= i && x.kind === 'choose');
    while (i < firstChoose) { // answer anything else right
      const it = words.items[i];
      if (it.kind === 'type') { await page.fill('.type-it input', it.accepted[0]); await page.click('.check-btn'); await page.waitForSelector('.player-foot.sheet'); }
      if (it.kind !== 'speak') await page.keyboard.press('Enter'); else await page.click('.player-foot button');
      i++; await page.waitForTimeout(120);
    }
    const ch = words.items[firstChoose]; const wrongIdx = ch.answer === 0 ? 1 : 0;
    await page.keyboard.press(String(wrongIdx + 1));
    await page.waitForSelector('.player-foot.wrong');
    ok('number key answers a choice', true);
    ok('right and wrong choices both marked', (await page.locator('.choice .choice-mark').count()) === 2);
    await page.waitForTimeout(250); await shot('sheet-choose');
    await page.click('button[aria-label="Play sound by itself"]');
    ok('sound switch turns off and is kept', (await page.getAttribute('button[aria-label="Play sound by itself"]', 'aria-pressed')) === 'false' && (await page.evaluate(() => localStorage.getItem('lm_sound'))) === '0');
    if (scheme === 'light') {
      // Few answers: leaving asks nothing.
      let asked = false; page.once('dialog', async (d) => { asked = true; await d.dismiss(); });
      await page.click('a[aria-label="Leave lesson"]'); await page.waitForURL(`${B}/es/`);
      ok('leaving early asks nothing', !asked);
    }
    ok(`no page errors (${scheme})`, errors.length === 0); if (errors.length) console.log(errors);
    await ctx.close();
  }
  console.log(results.join('\n')); await browser.close();
})();
