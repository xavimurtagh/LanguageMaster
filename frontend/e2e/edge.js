const {chromium}=require('playwright');const [,,B,SP]=process.argv;let bad=0;const ok=(n,c)=>{console.log(c?'PASS':'FAIL',n);if(!c)bad++};
(async()=>{const br=await chromium.launch();
await Promise.all(['es','ja'].flatMap(l=>[[l,'free'],[l,'all'],[l,'big'],[l,'dark']]).map(async([lang,k])=>{const T=`${lang}-${k}`;
const c=await br.newContext({viewport:{width:k==='dark'?1100:320,height:760},colorScheme:k==='dark'?'dark':'light',reducedMotion:'reduce'});const p=await c.newPage();p.setDefaultTimeout(15000);const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.goto(`${B}/${lang}/`);await p.waitForSelector('.variant-gate,.up-next');if(lang==='es')await p.request.put(`${B}/api/profile/variant`,{data:{lang,variant:'es-ES'}});else{await p.click('text=Kana only');await p.click('.variant-gate .primary');await p.waitForSelector('.up-next')}
await p.route('**/api/learn/course**',async r=>{const x=await r.fetch();const j=await x.json();const us=j.path.filter(n=>n.type==='unit');
 const fin=n=>{n.done=n.total;n.stamped_at='2026-12-03T10:00:00+00:00';if(n.lessons)n.lessons.forEach(l=>{l.done=true;l.best=1})};
 if(k==='free'){j.path.forEach(n=>{if(!n.locked)fin(n)});const n=us.find(n=>n.locked);j.recommended={type:'unit',id:n.id,lesson:n.lessons[0].id,title:n.title,lesson_title:n.lessons[0].title,locked:true}}
 if(k==='all'){j.path.forEach(n=>{n.locked=false;fin(n)});j.recommended=null}
 await r.fulfill({response:x,json:j})});
await p.goto(`${B}/${lang}/`);await p.waitForSelector('.up-next');if(k==='big')await p.addStyleTag({content:'html{font-size:200%!important}'});await p.waitForTimeout(200);
const t=await p.innerText('.up-next');const w=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth);ok(`${T} fits (${w})`,w<=0);if(w>0)console.log(await p.evaluate(()=>[...document.querySelectorAll('body *')].filter(e=>!e.closest('svg,.tabbar')&&e.getBoundingClientRect().right>innerWidth+1).map(e=>e.tagName+'.'+(e.className.baseVal??e.className)+' '+Math.round(e.getBoundingClientRect().right)).slice(0,12).join(' | ')));
if(k==='free')ok(T+' plus link',/Free basics complete/i.test(t)&&/\/plus/.test(await p.getAttribute('.up-next-go','href')));
if(k==='all')ok(T+' done',/All done/i.test(t)&&!await p.locator('.up-next-go').count());
const L=p.locator(lang==='es'?'.home.locked':'.stop.locked .sign');if(k==='free'){await L.first().click();ok(T+' locked opens plus',await p.locator('.unit-plus').count()===1&&!await p.locator('.lesson-pill').count());ok(T+' says so',/in Plus/.test(await L.first().getAttribute('aria-label')))}
// text must not run under the door drawing
if(lang==='es')ok(T+' text clear of door',await p.evaluate(()=>{const d=document.querySelector('.door-art').getBoundingClientRect();return [...document.querySelectorAll('.wall-text > *')].every(e=>{const r=document.createRange();r.selectNodeContents(e);return [...r.getClientRects()].every(q=>q.right<=d.left+d.width*0.06||q.bottom<=d.top||q.top>=d.bottom||q.bottom<=d.top+8)})}));
const small=await p.evaluate(()=>[...document.querySelectorAll('main a,main button')].filter(e=>{const r=e.getBoundingClientRect();return r.height&&r.height<44&&getComputedStyle(e).display!=='inline'}).map(e=>e.className));ok(`${T} targets ${small}`,!small.length);
await p.screenshot({path:`${SP}/ed-${T}.png`,fullPage:true});ok(`${T} errors ${errs}`,!errs.length);await c.close()}));await br.close();process.exit(bad?1:0)})().catch(e=>{console.log('FAIL',e.message.slice(0,400));process.exit(1)});
