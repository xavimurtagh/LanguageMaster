const {chromium}=require('playwright');const [,,B,SP]=process.argv;let bad=0;const ok=(n,c)=>{console.log(c?'PASS':'FAIL',n);if(!c)bad++};
(async()=>{const br=await chromium.launch({args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream',`--use-file-for-fake-audio-capture=${__dirname}/files/mic-now.wav`]});const c=await br.newContext({permissions:['microphone']});const p=await c.newPage();p.setDefaultTimeout(12000);
await p.goto(`${B}/es/`);await p.waitForSelector('.variant-gate');await p.request.put(`${B}/api/profile/variant`,{data:{lang:'es',variant:'es-ES'}});
const L=await(await p.request.get(`${B}/api/learn/lesson/es-01/words1?seed=0`)).json();await p.goto(`${B}/es/learn/?unit=es-01&lesson=words1`);await p.waitForSelector('.scene');await p.click('text=Read it without sound');await p.click('.player-foot .primary');let spoke=0;
for(const it of L.items.slice(1)){await p.waitForTimeout(60);
 if(it.kind==='info'){await p.click('.player-foot .primary');continue}
 if(it.kind==='speak'){if(!spoke){spoke=1;const t=Date.now();await p.click('.hold-btn');await p.waitForSelector('.speak-result',{timeout:20000}).catch(()=>{});const d=Date.now()-t;ok(`speech at once: stops after ${d} ms`,d<6000);await p.click('.player-foot .primary')}else await p.click('text=Skip this one');continue}
 if(it.kind==='type'){await p.route('**/api/learn/check',async r=>{await new Promise(s=>setTimeout(s,1200));await r.continue()});await p.fill('.type-it input',it.accepted[0]);await p.click('.check-btn');await p.click("text=I don't know");await p.waitForSelector('.player-foot.wrong');const n=await p.locator('.segments i').count();await p.waitForTimeout(1800);ok('late answer is ignored',await p.locator('.player-foot.wrong').count()===1&&await p.locator('.segments i').count()===n);break}
 await p.click("text=I don't know");await p.click('.player-foot .primary')}
await br.close();process.exit(bad?1:0)})().catch(e=>{console.log('FAIL',e.message.slice(0,400));process.exit(1)});
