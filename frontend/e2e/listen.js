// Listen: one sound for the whole round, no text until they ask, the lock screen's buttons, a bus without a connection, and the end.
const {chromium}=require('playwright');const [,,B,SP]=process.argv;let bad=0;const ok=(n,c)=>{console.log(c?'PASS':'FAIL',n);if(!c)bad++};
const runs=[['es',390,'light',1],['es',1280,'dark',1],['ja',390,'dark',1],['es',320,'light',2],['ja',1280,'light',1]];
const one=async(br,[lang,w,scheme,zoom])=>{const T=`${lang}-${w}`;const c=await br.newContext({viewport:{width:w,height:844},colorScheme:scheme});const p=await c.newPage();p.setDefaultTimeout(12000);
const errs=[],sounds=new Set(),said=[],heard=[];p.on('pageerror',e=>errs.push(e.message));
p.on('request',r=>{const u=new URL(r.url());if(u.pathname==='/api/listen/sound')sounds.add(u.search);if(u.pathname==='/api/audio')said.push(u.searchParams);if(u.pathname==='/api/listen/heard')heard.push(r.postDataJSON())});
await p.addInitScript(()=>{window.hands={};const o=navigator.mediaSession.setActionHandler.bind(navigator.mediaSession);navigator.mediaSession.setActionHandler=(k,f)=>{window.hands[k]=f;return o(k,f)}});
const big=async()=>{if(zoom>1)await p.addStyleTag({content:'html{font-size:200%!important}'})};
const look=async n=>{await big();await p.waitForTimeout(150);const f=await p.evaluate(()=>({wide:document.documentElement.scrollWidth-innerWidth,out:[...document.querySelectorAll('main *')].filter(e=>e.getBoundingClientRect().right>innerWidth+1).map(e=>e.className+e.textContent.slice(0,15)).slice(0,3),small:[...document.querySelectorAll('main button, main .button, main summary, main label')].filter(b=>b.offsetParent&&b.offsetHeight<43.5).map(b=>b.innerText||b.ariaLabel)}));
 ok(`${T} ${n} fits ${f.out} ${f.small}`,f.wide<=0&&!f.out.length&&!f.small.length);await p.screenshot({path:`${SP}/li-${T}-${n}.png`,fullPage:true})};
// Other pages have their own checks: here only that nothing sticks out of them.
const page=async n=>{await big();await p.waitForTimeout(150);ok(`${T} ${n} fits`,await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await p.screenshot({path:`${SP}/li-${T}-${n}.png`,fullPage:true})};
const a=f=>p.evaluate(f);const audio=()=>a(()=>{const x=document.querySelector('audio');return x&&{t:x.currentTime,paused:x.paused,rate:x.playbackRate,keep:x.preservesPitch}});
const jump=t=>p.evaluate(t=>{document.querySelector('audio').currentTime=t},t);const click=t=>p.click(`main button:has-text("${t}")`);
await p.request.get(`${B}/api/auth/me`);if(lang==='es')await p.request.put(`${B}/api/profile/variant`,{data:{lang,variant:w===1280?'es-ES':'es-419'}});else await p.addInitScript(()=>localStorage.setItem('lm_romaji','off'));
// nothing met yet
await p.goto(`${B}/${lang}/listen/`);await p.waitForSelector('text=Nothing to hear yet');await look('empty');
await p.goto(`${B}/${lang}/`);await p.waitForSelector('.side-trips');ok(`${T} not on the home page of a beginner`,!(await p.innerText('.side-trips')).includes('Listen'));
const units=(await(await p.request.get(`${B}/api/learn/course?lang=${lang}`)).json()).path.filter(n=>n.type==='unit').slice(0,4);
for(const u of units)for(const l of u.lessons)await p.request.post(`${B}/api/learn/complete`,{data:{item:`${u.id}/${l.id}`,correct:1,total:1}});
await p.goto(`${B}/${lang}/`);await p.waitForSelector('.side-trips a[href*="/listen"]');ok(`${T} the home page says how long`,/\d min of/.test(await p.innerText('.side-trips a[href*="/listen"]')));await page('home');
// the voices are made first, and it says so
await p.route('**/api/listen/track*',async r=>{await new Promise(x=>setTimeout(x,120));await r.continue()});const fresh=(await(await p.request.get(`${B}/api/listen?lang=${lang}`)).json()).talks.some(t=>!t.sound);
await p.click('.side-trips a[href*="/listen"]');await p.waitForSelector('.listen-main');if(fresh){await p.waitForSelector('text=Getting the voices ready').catch(()=>null)}
await p.waitForSelector('.listen-main.primary:enabled',{timeout:60000});await look('ready');
const R=await(await p.request.get(`${B}/api/listen?lang=${lang}`)).json();let at=0;const L=[],K=[];R.talks.forEach((t,k)=>{K.push({from:at,to:at+t.sound.seconds,...t});t.lines.forEach((l,i)=>L.push({...l,k,from:at+t.sound.starts[i]}));at+=t.sound.seconds});
const readable=async()=>{const x=await p.innerText('main');return L.filter(l=>x.includes(l.text)||x.includes(l.en)).map(l=>l.text)};
ok(`${T} says how to use it, not what they say`,!(await readable()).length&&(await p.innerText('.listen')).includes('Wait, what?'));
ok(`${T} slower before unit 5`,await p.locator('.listen-speed .on').innerText()==='A bit slower');
await p.click('.listen-main');await p.waitForSelector('text=Wait, what?');await p.waitForFunction(()=>document.querySelector('audio').currentTime>1.2);let s=await audio();ok(`${T} plays, slower, in the same voice ${JSON.stringify(s)}`,!s.paused&&s.rate===0.85&&s.keep);
ok(`${T} no text while it plays ${await readable()}`,!(await readable()).length);await look('playing');
await p.click('text=As people talk');await p.waitForTimeout(60);ok(`${T} speed changes at once`,(await audio()).rate===1);
// lost: the line, its meaning, slowly; then on from there
const l2=L.findIndex(l=>l.k===0&&l.from>L[0].from);await jump(L[l2].from+0.65);said.length=0;const top=await p.evaluate(()=>document.querySelector('.listen-main').getBoundingClientRect().top);await click('Wait, what?');await p.waitForSelector('.listen-line');const b=await p.innerText('.listen-line');ok(`${T} shows the line and what it means`,b.includes(L[l2].en)&&(lang==='ja'||b.includes(L[l2].text)));
await p.waitForTimeout(150);ok(`${T} says it slowly`,said.length===1&&said[0].get('text')===L[l2].text&&!said[0].get('fast')&&said[0].get('voice')===L[l2].voice);const main=()=>p.evaluate(()=>document.querySelector('.listen-main').getBoundingClientRect().top);if(w!==320)ok(`${T} the big button stays where it was ${top} ${await main()}`,Math.abs(await main()-top)<30);ok(`${T} the talk waits`,(await audio()).paused);await look('asked');
await p.keyboard.press('Enter');await p.waitForSelector('text=Wait, what?');await p.waitForTimeout(60);s=await audio();ok(`${T} goes on with that line ${s.t} ${L[l2].from}`,!s.paused&&s.t>=L[l2].from-0.2&&s.t<L[l2].from+0.5&&!await p.locator('.listen-line').count());
await jump(L[l2].from+0.1);await click('Wait, what?');await p.waitForSelector('.listen-line');ok(`${T} asked right at the start: the one before`,(await p.innerText('.listen-line')).includes(L[l2-1].en));await click('Go on');await p.waitForSelector('text=Wait, what?');
// once more, pause, and somebody else pausing it
const l3=l2+1;await jump(L[l3].from+0.7);await click('Say it again');await p.waitForTimeout(60);s=await audio();ok(`${T} says it again ${s.t}`,!s.paused&&s.t<L[l3].from+0.4&&s.t>=L[l3].from-0.2);
await click('Pause');await p.waitForSelector('main button:has-text("Go on")');ok(`${T} pausing explains nothing`,!await p.locator('.listen-line').count());await click('Go on');await p.waitForSelector('text=Wait, what?');await a(()=>document.querySelector('audio').pause());await p.waitForSelector('main button:has-text("Go on")');ok(`${T} a phone call pauses it`,true);
// the lock screen
await a(()=>window.hands.play());await p.waitForSelector('text=Wait, what?');ok(`${T} lock screen: play`,!(await audio()).paused);ok(`${T} lock screen: what it is`,await a(()=>navigator.mediaSession.metadata?.title)===K[0].title);
await jump(L[l3].from+0.7);await a(()=>window.hands.previoustrack());await p.waitForTimeout(60);ok(`${T} lock screen: back says it again`,(await audio()).t<L[l3].from+0.4);await a(()=>window.hands.pause());await p.waitForSelector('main button:has-text("Go on")');await a(()=>window.hands.play());
// a slow connection says so, a jump doesn't
const ev=e=>p.evaluate(e=>document.querySelector('audio').dispatchEvent(new Event(e)),e);const wait='text=Waiting for the connection';await ev('waiting');await p.waitForTimeout(300);ok(`${T} a short gap is nothing`,!await p.locator(wait).count());await p.waitForSelector(wait);await ev('playing');await p.waitForTimeout(80);ok(`${T} a long one is said, until it goes on`,!await p.locator(wait).count());
// no connection: what was heard waits
await p.route('**/api/listen/heard',r=>r.abort());await jump(K[0].to-0.3);await p.waitForFunction(t=>document.querySelector('audio').currentTime>t+0.2,K[0].to);await p.waitForTimeout(200);ok(`${T} the next talk has its own name`,(await p.innerText('.listen-where')).includes(K[1].title));
await p.unroute('**/api/listen/heard');heard.length=0;await a(()=>window.dispatchEvent(new Event('online')));await p.waitForTimeout(400);ok(`${T} sent once there is a connection ${JSON.stringify(heard)}`,heard.length===1&&heard[0].talk===K[0].id&&heard[0].helped===2);
// skip the second one, hear the rest
await click('Next one');await p.waitForTimeout(80);s=await audio();ok(`${T} on to the next ${s.t} ${K[2].from}`,s.t>=K[2].from-0.05&&s.t<K[2].from+0.6);
heard.length=0;for(let k=2;k<K.length;k++){await jump(K[k].to-0.25);await p.waitForTimeout(330)}
await p.waitForSelector('.listen-end');await p.waitForTimeout(300);const rest=K.slice(2).map(k=>k.id);ok(`${T} heard are the ones heard to the end ${heard.map(h=>h.talk)}`,JSON.stringify(heard.map(h=>h.talk))===JSON.stringify(rest));ok(`${T} one sound for all of it`,sounds.size===1);
const dd=await p.locator('.standing dd').allInnerTexts();ok(`${T} the numbers are what happened ${dd}`,Number(dd[0])===L.filter(l=>l.k!==1).length&&dd[1]==='2');
await click('in your cards');await p.waitForSelector('text=Kept: back soon');const due=(await(await p.request.get(`${B}/api/review/due?lang=${lang}&limit=300`)).json()).cards.map(x=>x.term);ok(`${T} the lines are in Review`,due.includes(L[l2].text)&&due.includes(L[l2-1].text));
await p.locator('.listen-text summary').first().click();ok(`${T} the text, for wet hands`,(await p.innerText('.listen-text details[open]')).includes(L[0].en));await look('end');
// more: the one they skipped comes back, at the speed they chose
// the right speed from the first moment, not the other one first
await a(()=>{window.seen=[];new MutationObserver(()=>{const e=document.querySelector('.listen-speed .on');if(e)window.seen.push(e.innerText)}).observe(document.body,{subtree:true,childList:true,attributes:true})});await click('Listen to more');await p.waitForSelector('.listen-main.primary:enabled',{timeout:60000});ok(`${T} speed kept`,await p.evaluate(()=>window.seen.length>0&&window.seen.every(x=>x==='As people talk')));
const again=(await(await p.request.get(`${B}/api/listen?lang=${lang}`)).json()).talks.map(t=>t.id);ok(`${T} the skipped one is still to come`,again.includes(K[1].id));
// the sound doesn't come
await p.route('**/api/listen/sound*',r=>r.abort());await p.reload();await p.waitForSelector('.listen-main.primary:enabled');await p.click('.listen-main');await p.waitForSelector('main [role=alert]');ok(`${T} no sound: says so`,(await p.innerText('main [role=alert]')).includes("won't play"));await look('silent');await p.unroute('**/api/listen/sound*');await click('Go on');await p.waitForSelector('text=Wait, what?');await p.waitForFunction(()=>document.querySelector('audio').currentTime>0.3);ok(`${T} and plays once it can`,!await p.locator('main [role=alert]').count());
await p.route('**/api/listen?*',r=>r.abort());await p.reload();await p.waitForSelector('main [role=alert]');ok(`${T} no connection: says so`,(await p.innerText('main')).includes('Check your connection'));await p.unroute('**/api/listen?*');
await p.goto(`${B}/${lang}/progress/`);await p.waitForSelector('.kpi-row');await p.click('.table-view summary');await page('me');ok(`${T} Me counts it`,(await p.innerText('.kpi-row')).includes('Listened'));
ok(`${T} errors ${errs}`,!errs.length);await c.close()};
(async()=>{const br=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});await Promise.all(runs.map(x=>one(br,x).catch(e=>ok(x.join(' ')+' '+e.message.slice(0,400),false))));await br.close();process.exit(bad?1:0)})();
