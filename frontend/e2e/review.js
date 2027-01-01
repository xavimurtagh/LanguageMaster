// The cards of a day: before the lesson, each card with less help, what the answer shows, and the end of a day.
const {chromium}=require('playwright');const [,,B,SP]=process.argv;let bad=0;const ok=(n,c)=>{console.log(c?'PASS':'FAIL',n);if(!c)bad++};
const runs=[['es',390,'light',1],['es',1280,'dark',1],['ja',390,'dark',1],['es',320,'light',2],['ja',1280,'light',1]];
(async()=>{const br=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
const one=async([lang,w,scheme,zoom])=>{const T=`${lang}-${w}`;const c=await br.newContext({viewport:{width:w,height:844},colorScheme:scheme});const p=await c.newPage();p.setDefaultTimeout(12000);const errs=[],heard=[];p.on('pageerror',e=>errs.push(e.message));
await p.exposeFunction('heardIt',u=>heard.push(new URL(u).searchParams));await p.addInitScript(()=>{const o=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){window.heardIt(this.src);return o.call(this)};try{localStorage.setItem('lm_romaji','off')}catch{}});
const big=async()=>{if(zoom>1)await p.addStyleTag({content:'html{font-size:200%!important}'})};const shot=n=>p.screenshot({path:`${SP}/re-${T}-${n}.png`,fullPage:true});
const look=async n=>{await big();await p.waitForTimeout(120);ok(`${T} ${n} fits`,await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth&&['.review-card','.review-grades'].every(q=>{const box=document.querySelector(q)?.getBoundingClientRect();return!box||[...document.querySelectorAll(q+' *')].every(e=>e.scrollWidth<=e.clientWidth+1||getComputedStyle(e).display==='inline'||e.clientWidth===0)&&[...document.querySelectorAll(q+' *')].every(e=>e.getBoundingClientRect().right<=box.right+1)})));await shot(n)};
await p.request.get(`${B}/api/auth/me`);if(lang==='es')await p.request.put(`${B}/api/profile/variant`,{data:{lang,variant:'es-419'}});
const path=(await (await p.request.get(`${B}/api/learn/course?lang=${lang}`)).json()).path;const units=path.filter(n=>n.type==='unit').slice(0,3);
for(const u of units)for(const l of u.lessons)await p.request.post(`${B}/api/learn/complete`,{data:{item:`${u.id}/${l.id}`,correct:5,total:5}});
await p.goto(`${B}/${lang}/`);await p.waitForSelector('.cards-today');await look('home');const above=await p.evaluate(()=>document.querySelector('.cards-today').getBoundingClientRect().top<document.querySelector('.up-next').getBoundingClientRect().top);ok(T+' review comes before the lesson',above);
ok(T+' and is not there twice',await p.locator('.side-trips a[href*="/review"]').count()===0);
await p.click('.cards-today a');await p.waitForSelector('.review-card');await p.waitForTimeout(200);ok(T+' heard with the question',heard.length>=1);
// Through everything that is due: read, then checked.
const grade=async()=>{if(await p.locator('.new-phrase').count()){news++;const was=await p.innerText('.new-phrase .label');await show();await p.waitForFunction(w=>document.querySelector('.new-phrase .label')?.innerText!==w,was)}else{await p.click('.review-grades .primary');await p.waitForSelector('.review-grades',{state:'detached'})}await settle();await p.waitForTimeout(60)};let news=0;const show=()=>p.click('main button.big-btn.primary');
const settle=()=>p.waitForSelector('.review-card, .calm-end');
let n=0;for(;n<80;n++){await settle();if(await p.locator('.calm-end').count()){if((await p.innerText('.calm-end h2')).includes('Once more'))break;await p.click('.calm-end .primary');continue}
 if(!n)await look('new');await show();await p.waitForSelector('.review-back');if(!n)await look('answer');await grade()}
ok(`${T} five phrases with a picture among them (${news})`,news===5);ok(T+' the new ones once more',(await p.innerText('.calm-end h2')).includes('Once more'));await look('again');await p.click('.calm-end .primary');
// By ear: no words to read until they ask.
await p.waitForSelector('.ear-btn');const term=heard.at(-1).get('text');ok(T+' only heard',!(await p.innerText('.review-card')).includes(term));await look('ear');
await p.click('text=Slower');await p.waitForTimeout(100);ok(T+' slower',heard.at(-1).get('slow')==='true');await p.click('text=Show the words');ok(T+' words shown',(await p.innerText('.review-card')).includes(term));
await show();await p.waitForSelector('.review-back');ok(T+' after help: Hard at most',/Hard at most/.test(await p.innerText('.review-advice'))&&(await p.innerText('.review-grades .primary')).includes('Hard'));await look('helped');await grade();ok(T+' no advice without help',await p.locator('.review-advice').count()===0);await p.waitForSelector('.ear-btn');ok(T+' the next is only heard too',true);
for(let i=0;i<80;i++){await settle();if(await p.locator('.calm-end').count()){if((await p.innerText('.calm-end h2')).includes('All caught'))break;await p.click('.calm-end .primary');continue}await show();await p.waitForSelector('.review-back');await grade()}
await p.waitForSelector('.pace');await p.waitForSelector('.anki-rest');await look('rest');ok(T+' understood by ear',Number(await p.innerText('.standing dd >> nth=0'))>10);ok(T+' none said yet',await p.innerText('.standing dd >> nth=1')==='0');
await p.click('.pace label:has-text("Calm")');await p.waitForSelector('.pace label.on:has-text("Calm")');await p.reload();await p.waitForSelector('.pace label.on:has-text("Calm")');ok(T+' pace kept',true);
const more=p.locator('button:has-text("now")');if(await more.count()){await more.click();await p.waitForSelector('text=New phrase 1 of 5');ok(T+' more came, those with a picture first',true)}
await p.goto(`${B}/${lang}/progress/`);await p.waitForSelector('text=Words and sentences');await big();ok(T+' me fits '+await p.evaluate(()=>[...document.querySelectorAll('main *')].filter(e=>e.getBoundingClientRect().right>innerWidth+1).slice(0,4).map(e=>e.className+e.textContent.slice(0,20)).join('|')),await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
// Someone who knew it before: straight to saying it.
await p.goto('about:blank');await c.clearCookies();await p.request.get(`${B}/api/auth/me`);if(lang==='es')await p.request.put(`${B}/api/profile/variant`,{data:{lang,variant:'es-419'}});
const before=path.slice(0,path.findIndex(x=>x.id===units[2].id)+1).map(x=>x.id);ok(T+' placed',(await p.request.put(`${B}/api/learn/known`,{data:{lang,known:before}})).ok());
heard.length=0;await p.goto(`${B}/${lang}/review/`);await p.waitForSelector('.review-card');await p.waitForTimeout(200);const asked=await p.innerText('.review-card');ok(T+' the English first, and quiet '+asked.slice(0,30)+heard.length,/say it in/i.test(asked)&&heard.length===0);await look('say');
if(await p.locator('text=How does it begin?').count()){await p.click('text=How does it begin?');ok(T+' its beginning',/…/.test(await p.innerText('.review-hint')))}
await show();await p.waitForSelector('.review-said');await p.waitForTimeout(150);ok(T+' heard with the answer',heard.length===1);await look('said');
await p.keyboard.press('3');await p.waitForFunction(()=>!document.querySelector('.review-said'));ok(T+' graded by key',true);
ok(`${T} errors ${errs}`,!errs.length);await c.close()};
await Promise.all([0,1].map(async k=>{for(let i=k;i<runs.length;i+=2)await one(runs[i]).catch(e=>ok(runs[i]+' '+e.message.slice(0,400),false))}));await br.close();process.exit(bad?1:0)})();
