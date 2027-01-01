const { chromium } = require('playwright');
const B='http://localhost:8765', SP=process.argv[2];
(async()=>{
 const br=await chromium.launch({args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--autoplay-policy=no-user-gesture-required']});
 const out=[];const ok=(n,c)=>{out.push(`${c?'PASS':'FAIL'} ${n}`)};
 async function run(id,scheme,width,hear){
  const ctx=await br.newContext({viewport:{width,height:844},colorScheme:scheme,permissions:['microphone']});
  const p=await ctx.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));p.setDefaultTimeout(8000);
  await p.goto(`${B}/es/`);await p.waitForSelector('.variant-gate');
  await p.request.put(`${B}/api/profile/variant`,{data:{lang:'es',variant:'es-ES'}});
  const over=()=>p.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth);
  const small=()=>p.evaluate(()=>[...document.querySelectorAll('.player button,.player a')].filter(e=>e.offsetParent&&e.getBoundingClientRect().height<43.5).map(e=>e.className+':'+e.textContent.trim().slice(0,20)));
  const tag=`u1-${id}-${scheme[0]}${width}`;
  const L=await(await p.request.get(`${B}/api/learn/lesson/es-01/${id}?seed=0`)).json();
  await p.goto(`${B}/es/learn/?unit=es-01&lesson=${id}`);await p.waitForSelector('.scene');
  ok(`${tag}: English hidden, nothing shown before playing`,(await p.locator('.scene-lines li').count())===0);
  if(hear){
   await p.keyboard.press('Enter');ok(`${tag}: Enter doesn't skip the scene`,await p.isVisible('.scene'));
   await p.click('text=Play the scene');await p.waitForSelector('.scene-lines li.now');
   await p.screenshot({path:`${SP}/${tag}-playing.png`});
   await p.waitForSelector('text=Play it again',{timeout:30000});
   ok(`${tag}: every line heard`,(await p.locator('.scene-lines li').count())===L.items[0].info.lines.length);
   await p.locator('.scene-lines button:has-text("meaning")').first().click();
   ok(`${tag}: meaning on request`,(await p.textContent('.scene-lines')).includes(L.items[0].info.lines[0].en));
  } else await p.click('text=Read it without sound');
  await p.waitForSelector('.player-foot .primary');
  await p.screenshot({path:`${SP}/${tag}-scene.png`,fullPage:true});
  const bad=[];const chk=async(w)=>{if(await over())bad.push(w+' overflows');const s=await small();if(s.length)bad.push(w+' small '+s)};
  await chk('scene');await p.click('.player-foot .primary');
  let spoke=0,shotTurn=0;
  for(const it of L.items.slice(1)){
   await chk(it.kind+(it.cue?'-turn':''));
   if(it.kind==='info'){if(id==='words1'&&it.term==='me llamo')await p.screenshot({path:`${SP}/${tag}-word.png`});await p.click('.player-foot .primary')}
   else if(it.kind==='choose'){await p.locator('.choice').nth(it.answer).click();await p.waitForSelector('.player-foot.right');await p.click('.player-foot .primary')}
   else if(it.kind==='tiles'){for(const t of it.answer){await p.locator('.tile-bank .tile:enabled').filter({hasText:new RegExp('^'+t+'$')}).first().click()}await p.click('.check-btn');await p.waitForSelector('.player-foot.right');await p.click('.player-foot .primary')}
   else if(it.kind==='type'){await p.fill('.type-it input',it.accepted[0]);await p.click('.check-btn');await p.waitForSelector('.player-foot.right');await p.click('.player-foot .primary')}
   else{
    if(it.cue&&!shotTurn){shotTurn=1;
     ok(`${tag}: the answer isn't given away`,!(await p.textContent('.speak-it')).includes(it.prompt.text));
     await p.screenshot({path:`${SP}/${tag}-turn.png`});
     const b=await p.locator('.hold-btn').boundingBox();await p.mouse.move(b.x+30,b.y+20);await p.mouse.down();await p.waitForSelector('.talk-recording');await p.waitForTimeout(1600);await p.mouse.up();
     await p.waitForSelector('.speak-result');ok(`${tag}: words shown after speaking`,(await p.textContent('.speak-it .prompt-text')).includes(it.prompt.text));
     if(it.after)ok(`${tag}: they answer back`,(await p.textContent('.speak-it')).includes(it.after.text));
     await p.screenshot({path:`${SP}/${tag}-spoken.png`,fullPage:true});await chk('after speaking');spoke++;
     await p.click('.player-foot .primary')
    } else { if(it.cue){await p.click('text=Show me the words');ok(`${tag}: show me the words`,(await p.textContent('.speak-it')).includes(it.prompt.text))} await p.click('.player-foot button:has-text("Skip")')}
   }
  }
  await p.waitForSelector('.lesson-done');await p.waitForTimeout(400);
  const done=await p.textContent('.lesson-done');const turn=L.items.find(i=>i.cue);
  ok(`${tag}: finish lists what was said`,done.includes(turn.prompt.text)&&spoke===1);await chk('done');
  await p.screenshot({path:`${SP}/${tag}-done.png`,fullPage:true});
  ok(`${tag}: layout ${bad.join('; ')}`,!bad.length);ok(`${tag}: no page errors ${errs}`,!errs.length);
  await ctx.close();
 }
 { const ctx=await br.newContext({viewport:{width:390,height:844},permissions:['microphone']});const p=await ctx.newPage();p.setDefaultTimeout(8000);
  await p.goto(`${B}/es/`);await p.waitForSelector('.variant-gate');await p.request.put(`${B}/api/profile/variant`,{data:{lang:'es',variant:'es-ES'}});
  await p.route('**/api/learn/lesson/**',async r=>{const j=await(await r.fetch()).json();j.items=j.items.slice(-2);await r.fulfill({json:j})});
  let played=[];p.on('request',r=>{if(r.url().includes('/api/audio'))played.push(new URL(r.url()).searchParams.get('text'))});
  await p.route('**/pronunciation/assess**',async r=>{const x=await r.fetch();await new Promise(z=>setTimeout(z,1500));await r.fulfill({response:x})});
  await p.goto(`${B}/es/learn/?unit=es-01&lesson=grammar`);await p.waitForSelector('.hold-btn');
  const b=await p.locator('.hold-btn').boundingBox();await p.mouse.move(b.x+30,b.y+20);await p.mouse.down();await p.waitForSelector('.talk-recording');await p.waitForTimeout(1600);await p.mouse.up();
  await p.waitForSelector('text=Checking');await p.click('.player-foot button:has-text("Skip")');await p.waitForTimeout(2300);
  ok('skipping mid-check: next turn untouched',await p.isVisible('.player-foot button:has-text("Skip")')&&!played.includes('De nada.'));await ctx.close(); }
 const jobs=[['words1','light',390,true],['words2','dark',390,false],['grammar','light',320,true],['phrases','light',390,true],['dialogue','dark',390,false],['phrases','light',1280,false]];
 for(let i=0;i<jobs.length;i+=3)await Promise.all(jobs.slice(i,i+3).map(j=>run(...j).catch(e=>ok(j.join('-')+' '+e.message.split('\n').slice(0,3).join(' '),false))));
 console.log(out.join('\n'));await br.close();
})();
