// The scene again as people really say it (LM_NATURAL): heard first, at natural speed, then read, its small words tapped.
const { chromium } = require('playwright');
const [, , B, OUT] = process.argv;
let bad = 0;
const ok = (n, c) => { console.log(c ? 'PASS' : 'FAIL', n); if (!c) bad++; };

async function one(br, [w, scheme, zoom]) {
  const T = `${w} ${scheme}${zoom > 1 ? ' 200%' : ''}`;
  const c = await br.newContext({ viewport: { width: w, height: 844 }, colorScheme: scheme });
  const p = await c.newPage();
  p.setDefaultTimeout(10000);
  const errs = [], played = [];
  let sent;
  p.on('pageerror', (e) => errs.push(e.message));
  p.on('request', (r) => {
    const u = new URL(r.url());
    if (u.pathname === '/api/audio') played.push(u.searchParams);
    if (u.pathname.endsWith('/learn/complete')) sent = r.postDataJSON();
  });
  await p.goto(`${B}/es/`);
  await p.waitForSelector('.variant-gate');
  await p.request.put(`${B}/api/profile/variant`, { data: { lang: 'es', variant: 'es-419' } });
  const lesson = await (await p.request.get(`${B}/api/learn/lesson/es-05/grammar?seed=0`)).json();
  ok(`${T} last in the lesson`, lesson.items.slice(-2).every((i) => i.info?.natural) && !lesson.items.slice(0, -2).some((i) => i.info?.natural));
  await p.route('**/api/learn/lesson/es-05/grammar**', (r) => r.fulfill({ json: { ...lesson, items: lesson.items.slice(-2) } }));
  const lines = lesson.items.at(-1).info.lines;
  const fits = async (n) => ok(`${T} ${n}: nothing sticks out`, await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));

  await p.goto(`${B}/es/learn/?unit=es-05&lesson=grammar`);
  await p.waitForSelector('.scene');
  if (zoom > 1) await p.addStyleTag({ content: 'html{font-size:200%!important}' });
  ok(`${T} heard before it is read`, (await p.innerText('.scene')).includes('How people really say it') && await p.locator('.scene-lines').count() === 0);
  await fits('listening');
  await p.screenshot({ path: `${OUT}/natural-${w}-listen.png`, fullPage: true });
  await p.click('.scene-play');
  await p.waitForFunction(() => document.querySelector('.scene-read')?.innerText === 'Show the text', null, { timeout: 60000 });
  const said = played.filter((q) => q.get('text') === lines[0].text || lines.some((l) => l.text === q.get('text')));
  ok(`${T} every line said, in order and at natural speed`, said.map((q) => q.get('text')).join('|') === lines.map((l) => l.text).join('|') && said.every((q) => q.get('fast') === 'true'));
  await p.click('.player-foot .primary');

  await p.waitForSelector('.tap-word');
  ok(`${T} its text, with the small words marked`, await p.locator('.scene-lines li').count() === lines.length && (await p.innerText('.scene')).includes('see what it does'));
  played.length = 0;
  await p.locator('.tap-word', { hasText: /^pues$/ }).first().click();
  ok(`${T} a small word says what it does`, (await p.innerText('.scene-lines .scene-gloss')).includes('buys a moment to think'));
  await p.waitForTimeout(300);
  ok(`${T} and is heard in its line`, played[0]?.get('text') === lines[1].text);
  await p.locator('.scene-lines').getByText('meaning').first().click();
  await fits('reading');
  await p.screenshot({ path: `${OUT}/natural-${w}-read.png`, fullPage: true });
  await p.click('.player-foot .primary');
  await p.waitForSelector('.lesson-done');
  ok(`${T} words explained here don't count as help with the scene`, sent.helped === null);
  ok(`${T} errors ${errs}`, !errs.length);
  await c.close();
}

(async () => {
  const br = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  await Promise.all([[390, 'light', 1], [1280, 'dark', 1], [320, 'light', 2]].map((x) => one(br, x)));
  await br.close();
  process.exit(bad ? 1 : 0);
})().catch((e) => { console.log('FAIL', e.message.slice(0, 500)); process.exit(1); });
