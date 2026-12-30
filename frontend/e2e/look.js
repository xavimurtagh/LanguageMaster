const {chromium}=require('playwright');const [,,B,SP]=process.argv;let bad=0;const ok=(n,c)=>{console.log(c?'PASS':'FAIL',n);if(!c)bad++};
(async()=>{const br=await chromium.launch();
await Promise.all([['es','es-ES',390,'light'],['es','es-419',390,'dark'],['ja',null,390,'light'],['ja',null,390,'dark'],['es','es-ES',1280,'light'],['ja',null,1280,'light']].map(async([lang,v,w,scheme])=>{const T=`${v||lang}-${w}-${scheme}`;
const c=await br.newContext({viewport:{width:w,height:844},colorScheme:scheme});const p=await c.newPage();p.setDefaultTimeout(12000);const errs=[];p.on('pageerror',e=>errs.push(e.message));
const shot=(n,full)=>p.screenshot({path:`${SP}/lk-${n}-${T}.png`,fullPage:!!full});const wide=async n=>ok(`${T} ${n} fits`,await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));

await p.goto(`${B}/${lang}/`);await p.waitForSelector('.variant-gate,.up-next');if(v)await p.request.put(`${B}/api/profile/variant`,{data:{lang,variant:v}});
const course=async()=>(await(await p.request.get(`${B}/api/learn/course?lang=${lang}`)).json());
if(lang==='ja'){await p.waitForSelector('.up-next,.variant-gate');if(await p.locator('.variant-gate').count()){await p.click('text=Kana only');await p.click('.variant-gate .primary')}}
await p.goto(`${B}/${lang}/`);await p.waitForSelector('.up-next');await wide('fresh');await shot('fresh');
const post=item=>p.request.post(`${B}/api/learn/complete`,{data:{item,correct:9,total:10}});
let k=0;for(const n of (await course()).path){if(n.type==='kana'){await post('kana/'+n.id);continue}k++;if(k>3)break;for(const l of n.lessons.slice(0,k===3?1:9))await post(`${n.id}/${l.id}`)}
await p.goto(`${B}/${lang}/`);await p.waitForSelector('.up-next');await wide('home');await shot('home',1);
const items=p.locator(lang==='es'?'.home':'.sign');const next=p.locator(lang==='es'?'.home.next':'.stop.next .sign');ok(`${T} one next`,await next.count()===1);
await next.click();await p.waitForSelector('.unit-detail');ok(`${T} opens lessons`,await p.locator('.lesson-pill').count()===5);await wide('open');await shot('open',1);
await items.nth(0).focus();await p.keyboard.press('Enter');ok(`${T} one open at a time, by keyboard`,await p.locator('.unit-detail').count()===1&&await p.locator('.unit-detail .keepsake').count()===1);
await p.goto(`${B}/${lang}/progress/`);await p.waitForSelector('.passport-stamps');await wide('me');await shot('me');
ok(`${T} no errors ${errs}`,!errs.length);await c.close()}));await br.close();process.exit(bad?1:0)})().catch(e=>{console.log('FAIL',e.message.slice(0,400));process.exit(1)});
