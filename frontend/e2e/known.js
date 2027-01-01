const {chromium}=require('playwright');const [,,B,SP]=process.argv;let bad=0;const ok=(n,c)=>{console.log(c?'PASS':'FAIL',n);if(!c)bad++};
(async()=>{const br=await chromium.launch();
for(const [lang,unit,w,scheme,zoom] of [['es','es-08',390,'light',1],['ja','ja-06',1280,'dark',1],['ja','ja-06',320,'light',2]])for(const who of zoom>1?['none']:['knows','none','lucky']){const T=`${unit} ${w} ${who}`;const c=await br.newContext({viewport:{width:w,height:844},colorScheme:scheme});const p=await c.newPage();p.setDefaultTimeout(10000);const errs=[];p.on('pageerror',e=>errs.push(e.message));let sent;p.on('request',r=>{if(r.url().endsWith('/learn/complete'))sent=r.postDataJSON()});
await p.goto(`${B}/${lang}/`);await p.waitForTimeout(300);if(lang==='es')await p.request.put(`${B}/api/profile/variant`,{data:{lang:'es',variant:'es-ES'}});
// only who was placed past the first units guesses
const ids=(await(await p.request.get(`${B}/api/learn/course?lang=${lang}`)).json()).path.map(n=>n.id);await p.request.put(`${B}/api/learn/known`,{data:{lang,known:ids.slice(0,ids.indexOf(unit))}});
const L=await(await p.request.get(`${B}/api/learn/lesson/${unit}/words1?seed=0`)).json();await p.goto(`${B}/${lang}/learn/?unit=${unit}&lesson=words1`);await p.waitForSelector('.player-body');if(zoom>1)await p.addStyleTag({content:'html{font-size:200%!important}'});
let steps=0,typed=0,done=0,lucky=0,shot={},fit=true,q=[...L.items],asked=new Set();
const snap=async n=>{fit=fit&&await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth);if(!shot[n]){shot[n]=1;await p.screenshot({path:`${SP}/known-${unit}-${w}-${n}.png`,fullPage:true})}};
while(!await p.locator('.lesson-done').count()&&steps<80){await p.waitForTimeout(40);const h=await p.evaluate(()=>document.querySelector('.instruction')?.innerText??'');if(await p.locator('.lesson-done').count())break;steps++;
 if(await p.locator('.info-card').count()){if((await p.innerText('.info-card')).toLowerCase().includes('new to you'))await snap('card');await p.click('.player-foot .primary');await p.waitForTimeout(40);continue}
 // which item is this? match by its prompt and choices
 const text=await p.innerText('.player-body');
 if(await p.locator('.type-it').count()){const it=L.items.filter(i=>i.kind==='type').find(i=>text.includes(i.prompt.text));typed++;asked.add(it.id);await p.fill('.type-it input',it.accepted[0]);await p.click('.check-btn');await p.waitForSelector('.player-foot.right')}
 else{const sig=await p.locator('.choice .target').evaluateAll(a=>a.map(x=>{const c=x.firstElementChild.cloneNode(true);c.querySelectorAll('rt').forEach(r=>r.remove());return c.textContent}).join('|'));
  const it=L.items.find(i=>i.kind==='choose'&&i.choices.map(x=>x.text).join('|')===sig&&i.instruction.toLowerCase()===h.toLowerCase());if(!it)throw new Error('no item for '+h+sig);
  if(it?.guess){await snap('guess');if(who!=='none')await p.locator('.choice').nth(it.answer).click();else{if(steps%2)await p.click("text=I don't know");else await p.locator('.choice').nth((it.answer+1)%it.choices.length).click();await p.waitForSelector('.info-card');continue}}
  else{const t=it;asked.add(t.id);if(who==='lucky'&&!lucky){lucky=1;await p.click("text=I don't know");await p.waitForSelector('.player-foot.wrong');await p.click('.player-foot .primary');await p.waitForSelector('.info-term');ok(`${T} the word is taught after all`,(await p.locator('.info-term').count())===1&&(await p.innerText('.info-card')).includes(L.items.find(i=>i.guess&&i.term===t.term).choices[L.items.find(i=>i.guess&&i.term===t.term).answer].text));continue}await p.locator('.choice').nth(t.answer).click()}
  await p.waitForTimeout(60)}
 if((await p.innerText('.player-foot')).includes('done for today')){done++;await snap('enough')}
 await p.click('.player-foot .primary');await p.waitForSelector('.player-foot.right, .player-foot.wrong, .player-foot.almost',{state:'detached'})}
console.log(T,'steps',steps,'of',L.items.length,'words done',done,JSON.stringify(sent));
ok(`${T} finishes`,await p.locator('.lesson-done').count()===1);ok(`${T} score counts what was asked, guesses left out`,sent&&sent.total===asked.size&&sent.correct===sent.total-lucky);
const words=L.items.filter(i=>i.guess).length,kanji=L.items.filter(i=>i.info?.type==='kanji').length;
if(who==='knows'){ok(`${T} about two steps a word, and still types ${typed}`,steps<=2*words+kanji+2)}else if(who==='none')ok(`${T} taught every word`,steps>=3*words+kanji);ok(`${T} fits`,fit);ok(`${T} no errors ${errs}`,!errs.length);await p.screenshot({path:`${SP}/known-${unit}-${w}-${who}-done.png`});await c.close()}
await br.close();process.exit(bad?1:0)})().catch(e=>{console.log('FAIL',e.message.slice(0,500));process.exit(1)});
