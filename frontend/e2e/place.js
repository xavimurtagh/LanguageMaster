const {chromium}=require('playwright');const [,,B,SP]=process.argv;let bad=0;const ok=(n,c)=>{console.log(c?'PASS':'FAIL',n);if(!c)bad++};
(async()=>{const br=await chromium.launch();
const runs=[['es',390,'light','chat',.8],['es',1280,'dark','chat',1],['es',320,'light','some',0],['ja',390,'light','chat',.85],['ja',390,'dark','some',.6],['ja',320,'light','some',0]];
await Promise.all(runs.map(async([lang,w,scheme,bg,skill],ri)=>{const T=`${lang}-${w}-${scheme}-${bg}-${skill}`;const c=await br.newContext({viewport:{width:w,height:844},colorScheme:scheme});const p=await c.newPage();p.setDefaultTimeout(12000);const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('dialog',d=>d.accept());
const shot=n=>p.screenshot({path:`${SP}/pl-${n}-${T}.png`,fullPage:true});const fits=async n=>ok(`${T} ${n} fits`,await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
await p.goto(`${B}/${lang}/`);await p.waitForSelector('.variant-gate,.up-next');
if(lang==='es'){await p.request.put(`${B}/api/profile/variant`,{data:{lang,variant:'es-ES'}});await p.reload()}else{await p.click('text=Kana only');await p.click('.variant-gate .primary')}
await p.click('.side-trips >> text=Not a beginner?');await p.waitForSelector('.place-choices');await fits('start');await shot('start');
let last=null,n=0,failed=false;p.on('response',async r=>{if(r.url().endsWith('/learn/placement')&&r.ok())try{last=await r.json()}catch{}});
if(ri===0){let k=0;await p.route('**/api/learn/placement',r=>++k===3?r.abort():r.continue())}
await p.click(bg==='chat'?'text=I can hold a simple':'text=Some words and phrases');
let rnd=ri*7+3;const rand=()=>(rnd=(rnd*48271)%2147483647)/2147483647;const kinds=new Set();
while(true){await p.waitForSelector('.place h2[class], .place [role=status], .lesson-title');
 await p.waitForFunction(n=>document.querySelector('.place [role=status]')||document.querySelector('.lesson-title')?.textContent.includes(`Question ${n+1} `),n);
 if(await p.locator('.place [role=status]').count())break;
 const it=last.item;if(!kinds.has(it.kind+it.skill)){kinds.add(it.kind+it.skill);await fits(it.kind);await shot(`q${it.kind}-${it.skill}`)}
 const right=rand()<skill||(it.skill==='reading'&&skill>.5);
 if(!right){if(it.kind==='choose')await p.locator('.choice').nth((it.answer+1)%it.choices.length).click();else await p.click('.place-skip')}
 else if(it.kind==='choose')await p.locator('.choice').nth(it.answer).dblclick();
 else if(it.kind==='type'){await p.fill('.type-it input',it.accepted[0]);await p.keyboard.press('Enter')}
 else{const left=it.tiles.map((t,i)=>[t,i]);for(const a of it.answer){const j=left.findIndex(x=>x[0]===a);await p.locator('.tile-bank .tile').nth(left[j][1]).click();left.splice(j,1)}await p.click('.check-btn')}
 if(ri===0&&n===1){await p.waitForSelector('.notice');ok(T+' failure is shown and retried',await p.locator('.choice,.place-skip').first().isVisible());failed=true;await p.click('.notice button')}
 n++;if(n>25){ok(T+' ends',false);break}}
await p.waitForSelector('.place .up-next');await fits('result');await shot('result');const head=await p.innerText('.place h2');
const c1=await(await p.request.get(`${B}/api/learn/course?lang=${lang}`)).json();const kn=c1.path.filter(x=>x.known).map(x=>x.id);
console.log('  ',T,n,'questions →',head,'|',kn.length,'known | next',c1.recommended?.id,c1.recommended?.locked);
if(skill===1)ok(T+' past the end',/past our last/.test(head)&&c1.recommended===null);if(skill===0)ok(T+' beginning',/beginning/.test(head)&&!kn.length);
const before=kn.filter(x=>x.includes('-')).length;
if(before){await p.click('text=Start one unit earlier');await p.waitForFunction(async([b,lang])=>{const r=await(await fetch(`/api/learn/course?lang=${lang}`)).json();return r.path.filter(x=>x.known&&x.type==='unit').length===b-1},[before,lang]);await p.waitForTimeout(200);ok(T+' one earlier',true)}
await p.click('text=/^See (your street|the line)/');await p.waitForSelector('.leg');await fits('home');await shot('home');
if(kn.length>1){const L=p.locator(lang==='es'?'.home':'.sign').first();ok(T+' map says known',/already known/.test(await L.getAttribute('aria-label')));await L.click();ok(T+' note',await p.locator('.unit-detail >> text=You knew this').count()===1);ok(T+' hint gone',!await p.locator('text=Not a beginner?').count())}
await p.goto(`${B}/${lang}/onboarding/`);await p.click('text=None yet');await p.waitForSelector('.place [role=status]');const c2=await(await p.request.get(`${B}/api/learn/course?lang=${lang}`)).json();ok(T+' reset',!c2.path.some(x=>x.known));
if(ri===0)ok(T+' failure path ran',failed);ok(`${T} errors ${errs}`,!errs.length);await c.close()}));await br.close();process.exit(bad?1:0)})().catch(e=>{console.log('FAIL',e.message.slice(0,500));process.exit(1)});
