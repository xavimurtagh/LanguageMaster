// Phrase cards: the home panel, meeting five new phrases, the first recall, and less help each time.
const {chromium}=require('playwright');const {execFileSync}=require('child_process');const [,,B,SP]=process.argv;let bad=0;const ok=(n,c)=>{console.log(c?'PASS':'FAIL',n);if(!c)bad++};
const runs=[['es',390,844,'light',1],['ja',390,844,'dark',1],['es',1280,800,'dark',1],['ja',1280,800,'light',1],['ja',320,640,'light',2],['es',320,640,'dark',1]];
(async()=>{const br=await chromium.launch();const one=async([lang,w,h,scheme,zoom])=>{const T=`${lang}${w}`;const c=await br.newContext({viewport:{width:w,height:h},colorScheme:scheme});const p=await c.newPage();p.setDefaultTimeout(12000);let heardOnly=0;const errs=[],heard=[];p.on('pageerror',e=>errs.push(e.message));p.on('response',r=>{if(r.url().includes('/pics/')&&r.status()>=400)errs.push(r.url())});
await p.exposeFunction('heardIt',u=>heard.push(u));await p.addInitScript(()=>{const o=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){window.heardIt(this.src);return o.call(this)}});
const look=async n=>{if(zoom>1)await p.addStyleTag({content:'html{font-size:200%!important}'});ok(`${T} ${n} fits`,await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await p.screenshot({path:`${SP}/ph-${T}-${n}.png`,fullPage:n!=='answer'&&n!=='meaning'})};
await p.goto(`${B}/${lang}/`);await p.waitForSelector('.variant-gate');await p.request.put(`${B}/api/profile/variant`,{data:{lang:'es',variant:'es-419'}});await p.evaluate(()=>localStorage.setItem('lm_romaji',innerWidth===390?'1':'0'));
await p.request.post(`${B}/api/learn/complete`,{data:{item:`${lang}-01/words1`,correct:1,total:1}});
await p.goto(`${B}/${lang}/`);await p.waitForSelector('.cards-today .card-art');ok(`${T} home says what waits`,/cards? and 5 new phrases/.test(await p.innerText('.cards-today')));await look('home');
await p.click('.cards-today a');
// the lesson's words come first
await p.waitForSelector('.review-card');for(let i=0;i<30&&!(await p.locator('.new-phrase').count());i++){await p.click('main .primary.big-btn');await p.waitForSelector('.review-grades');await p.keyboard.press('3');await p.waitForSelector('.review-grades',{state:'detached'});await p.waitForSelector('.review-card, .calm-end')}
await p.waitForSelector('.new-phrase');ok(`${T} the meaning waits`,await p.locator('.phrase-en').count()===0);await look('new');
const box=await p.locator('.review-card').boundingBox();ok(`${T} the card is large (${Math.round(box.height)})`,box.height>=h*0.45&&box.width>=Math.min(w-40*zoom,640));
heard.length=0;await p.click('text=Show the meaning');ok(`${T} word by word`,await p.locator('.phrase-words li').count()>=(lang==='es'?3:0));await look('meaning');ok(`${T} focus on the answer`,await p.evaluate(()=>document.activeElement.classList.contains('review-back')));
const said=await p.locator('.new-phrase .review-front .target').innerText();
if(await p.locator('.phrase-swaps button').count()){await p.click('.phrase-swaps button >> nth=0');await p.waitForTimeout(150);ok(`${T} a swap can be heard`,heard.length>=1)}
await p.route('**/api/phrases/keep',r=>r.abort());await p.click('text=Next phrase');await p.waitForSelector('main .error-text');ok(`${T} a lost save is explained`,true);await p.unroute('**/api/phrases/keep');
await p.click('text=Next phrase');for(let i=1;i<5;i++){await p.waitForSelector(`text=New phrase ${i+1} of 5`);await p.click('text=Show the meaning');await p.click(i<4?'text=Next phrase':'text=Now try them')}
await p.waitForSelector('text=What does it mean?');ok(`${T} asked at once, picture away`,await p.locator('.card-art').count()===0&&(await p.locator('.review-front .target').innerText())===said);await look('asked');
await p.click('text=Hint: show the picture');await p.waitForSelector('.card-art');await look('hint');
for(let i=0;i<5;i++){await p.click('main .primary.big-btn');await p.waitForSelector('.review-grades');if(!i)await look('answer');await p.keyboard.press('3');await p.waitForSelector('.review-grades',{state:'detached'});await p.waitForSelector('.review-card, .calm-end')}
await p.waitForSelector('text=Once more, with less help');await p.click('.calm-end .primary');
// the second time only the voice
for(let i=0;i<30&&!(await p.locator('text=All caught up').count());i++){if(!i){await p.waitForSelector('.ear-btn')}
 if(await p.locator('text=Hint: show the picture').count()&&!heardOnly){heardOnly=1;ok(`${T} only heard`,await p.locator('.review-front, .card-art').count()===0);await look('ear');await p.click('text=Hint: show the picture');await p.waitForSelector('.card-art');await p.click('text=Show the words');await p.waitForSelector('.review-front.phrase')}
 await p.click('main .primary.big-btn');await p.waitForSelector('.review-grades');await p.keyboard.press('3');await p.waitForSelector('.review-grades',{state:'detached'});await p.waitForSelector('.review-card, .calm-end')}
ok(`${T} the phrases came by ear`,heardOnly===1);await p.waitForSelector('.pace');await look('end');await p.click('text=5 more new ones now');await p.waitForSelector('text=New phrase 1 of 5');ok(`${T} more when asked`,true);
await p.goto(`${B}/${lang}/`);await p.waitForSelector('.up-next');await p.waitForTimeout(400);ok(`${T} home: done for today`,await p.locator('.cards-today').count()===0);
// weeks later: known twice, so now the picture asks
const tokens=(await c.cookies()).map(k=>k.value);
const overdue=()=>execFileSync('python3',['-c',`import hashlib,sqlite3,sys
c=sqlite3.connect(sys.argv[1],timeout=20);u=next(r for r in (c.execute('select user_id from sessions where token_hash=?',(hashlib.sha256(t.encode()).hexdigest(),)).fetchone() for t in sys.argv[2:]) if r)
c.execute("update cards set due='2020-01-01T00:00:00+00:00' where id=(select min(id) from cards where user_id=? and phrase is not null)",u);c.commit()`,`${SP}/8765.db`,...tokens]);
overdue();await p.goto(`${B}/${lang}/review/`);await p.waitForSelector('text=Your turn');ok(`${T} the answer isn't given away`,!(await p.innerText('.review-card')).includes(said.split('\n')[0]));await look('say');
await p.click('text=Give me a hint');await p.waitForSelector('.phrase-hint');await look('say-hint');heard.length=0;await p.click('main .primary.big-btn');await p.waitForSelector('.review-front.phrase');await p.waitForTimeout(200);ok(`${T} then it is said`,heard.length===1);await look('said');
ok(`${T} no page errors ${errs.join('|')}`,errs.length===0);await c.close()};
await Promise.all(runs.map(r=>one(r).catch(e=>ok(`${r.slice(0,2)} ${e.message.split('\n').slice(0,3).join(' ')}`,false))));await br.close();process.exit(bad?1:0)})();
