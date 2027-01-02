// The way through a course says how it works, and a lesson or a whole house can be skipped and brought back.
// Then a verb's card: which form it is.
const {chromium}=require('playwright');const [,,B,SP]=process.argv;let bad=0;const ok=(n,c)=>{console.log(c?'PASS':'FAIL',n);if(!c)bad++};
const runs=[['es',390,'light',1],['es',1280,'dark',1],['es',320,'light',2],['ja',390,'dark',1],['ja',1280,'light',1],['ja',320,'dark',2]];
(async()=>{const br=await chromium.launch();
const one=async([lang,w,scheme,zoom])=>{const T=`${lang}-${w}`;const c=await br.newContext({viewport:{width:w,height:844},colorScheme:scheme});const p=await c.newPage();p.setDefaultTimeout(12000);const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.addInitScript(()=>{try{localStorage.setItem('lm_romaji','off')}catch{}});
const look=async n=>{if(zoom>1)await p.addStyleTag({content:'html{font-size:200%!important}'});await p.waitForTimeout(150);ok(`${T} ${n} fits`,await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));const out=await p.evaluate(()=>[...document.querySelectorAll('main *')].filter(e=>!e.closest('svg')&&e.getBoundingClientRect().right>innerWidth+1).slice(0,4).map(e=>e.className+' '+e.textContent.slice(0,30)).join(' | '));if(out)console.log(out);await p.screenshot({path:`${SP}/sk-${T}-${n}.png`,fullPage:true})};
await p.request.get(`${B}/api/auth/me`);if(lang==='es')await p.request.put(`${B}/api/profile/variant`,{data:{lang,variant:'es-419'}});
const next=()=>p.getAttribute('.up-next-go','href');const moved=was=>p.waitForFunction(h=>document.querySelector('.up-next-go').getAttribute('href')!==h,was);
await p.goto(`${B}/${lang}/`);await p.waitForSelector('.up-next');const first=await next();
ok(T+' says how it works, to who is new',await p.isVisible('.way-help p'));ok(T+' plain button',(await p.innerText('.up-next-go')).trim()==='Start');ok(T+' says they are units, to do in order',/is a unit/.test(await p.innerText('.way-help'))&&/in\s+order/.test(await p.innerText('.way-help'))&&/Units 1 to/.test(await p.innerText('.leg-head h2 >> nth=0'))&&(await p.innerText('.leg >> nth=0')).includes('Unit 1'));await look('new');
await p.click('text=Skip this lesson');await moved(first);ok(T+' says what was skipped',/Skipped: .+/.test(await p.innerText('.skipped-now')));await look('skipped');
const second=await next();await p.click('text=Bring it back');await moved(second);ok(T+' brought back',await next()===first&&!(await p.innerText('.skipped-now')));
const place=p.locator(lang==='es'?'#es-01':'#ja-01');const word=lang==='es'?'house':'station';
await place.click();await look('open');await p.click(`text=Skip this ${word}`);await p.waitForSelector(`text=Bring this ${word} back`);ok(T+' marked as skipped',/Skipped/.test(await place.innerText())&&/skipped/.test(await place.getAttribute('aria-label')));
if(lang==='es')ok(T+' next is the house after it',(await next()).includes('es-02'));await look('house');
await p.click(`text=Bring this ${word} back`);await p.waitForSelector(`text=Skip this ${word}`);ok(T+' the whole of it back',!/Skipped/.test(await place.innerText())&&await next()===first);
// Who jumped ahead goes on from there.
await p.request.post(`${B}/api/learn/complete`,{data:{item:`${lang}-03/words1`,correct:5,total:5}});await p.goto(`${B}/${lang}/`);await p.waitForSelector('.up-next');ok(T+' goes on from where they were',(await next()).includes(`${lang}-03`));
// A failed save says so and changes nothing.
await p.route('**/api/learn/skip',r=>r.abort());const was=await next();await p.click('text=Skip this lesson');await p.waitForSelector('.learn-main .error');ok(T+' a skip that fails says so',await next()===was);await p.unroute('**/api/learn/skip');
// The card of a verb.
await p.goto(`${B}/${lang}/learn?unit=${lang==='es'?'es-02&lesson=words1':'ja-01&lesson=words1'}`);await p.waitForSelector('.player');
for(let i=0;i<12&&!await p.locator('.info-form').count();i++){if(await p.locator('.choice').count()){await p.click("text=I don't know");await p.waitForSelector('.player-foot.wrong')}await p.click('.player-foot .primary');await p.waitForTimeout(80)}
ok(T+' the card says which form',/Which form is this/.test(await p.innerText('.info-form')));await look('form');
ok(T+' no errors '+errs.join('|'),errs.length===0);await c.close()};
await Promise.all(runs.map(r=>one(r).catch(e=>ok(r.join('-')+' '+e.message.split('\n')[0],false))));await br.close();process.exit(bad?1:0)})();
