const fs=require('fs'),path=require('path');
const {pathToFileURL}=require('url');
const {chromium}=require(process.env.CALLUP_PLAYWRIGHT || 'playwright');
const root=path.resolve(__dirname,'..'),out=path.join(__dirname,'character-camera-results');
const report={checks:[],errors:[],externalRequests:[]};
const ck=(n,v,d)=>{report.checks.push({name:n,pass:!!v,detail:d});if(!v)console.log('FAIL',n,d);};
async function start(p){
 await p.evaluate(()=>{window.TapGate?.disable();const seen={};ALL_CARDS.filter(c=>c.type!=='userchar').forEach(c=>{seen[c.type]=(seen[c.type]||0)+1;if(seen[c.type]<=10)G.collection.push({cardId:c.id,count:1});});const P=ALL_CARDS.filter(c=>c.type==='pitcher'),B=ALL_CARDS.filter(c=>c.type==='batter'),d=getActiveDeck();d.pitcher=P[0].id;d.bullpen=[P[1].id,P[2].id];d.batters=B.slice(0,4).map(c=>c.id);G.player.tickets=5;G.player.firstTeam=G.activeDeck;G.player.stadium='retro';saveGame();startBattle();});
 // v229: 대전 준비 화면의 버튼 글자가 '경기 시작' → '게임 시작' 으로 바뀌었다("게임 시작 전은 전달한 것을 토대로 화면 새로 구성." — 참고 그림). 둘 다 받는다(_game_harness.enter_game 과 같은 규칙).
 for(let i=0;i<75;i++){await p.waitForTimeout(250);let scr=await p.evaluate(()=>currentScreen());if(scr==='faceoff')await p.evaluate(()=>{[...document.querySelectorAll('#s-faceoff button')].find(x=>['게임 시작','경기 시작'].some(w=>x.textContent.includes(w)))?.click();});if(scr==='game')return true;}return false;
}
(async()=>{
const b=await chromium.launch({...(process.env.CHROME_BIN?{executablePath:process.env.CHROME_BIN}:{channel:'chrome'}),headless:true,args:['--disable-background-networking','--disable-component-update','--no-first-run']});
for(const build of ['source','merged']){
 const p=await b.newPage({viewport:{width:430,height:868},deviceScaleFactor:2});
 await p.addInitScript(()=>{let seed=196;Math.random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};});
 p.on('pageerror',e=>report.errors.push(build+': '+String(e)));
 await p.route('**/*',r=>{const u=new URL(r.request().url());
  if(u.protocol==='file:'||u.protocol==='data:')return r.continue();
  if(u.hostname!=='callup.local'){report.externalRequests.push(u.href);return r.abort();}
  const f=path.resolve(root,'.'+decodeURIComponent(u.pathname));if(!f.startsWith(root+path.sep)||!fs.existsSync(f)||!fs.statSync(f).isFile())return r.fulfill({status:404,body:''});return r.fulfill({path:f});});
 await p.goto(build==='source'?'http://callup.local/game.html':pathToFileURL(path.join(root,'callup-nine-merged.html')).href);
 // Simulate a previous match left zoomed/panned: the next first paint must reset.
 await p.evaluate(()=>{userZoom=.7;_uzTarget=.7;userPanX=90;userPanY=-50;});
 ck(build+'/actual battle entry',await start(p));
 await p.waitForFunction(()=>!$('tactic-panel').classList.contains('hidden'),{timeout:15000});await p.waitForTimeout(1000);
 const initial=await p.evaluate(()=>({z:$('zoom-lv').textContent,batter:SC.batter.x,home:PLATE.x,loaded:Object.values(CHARACTER_IMAGES).filter(x=>x.complete&&x.naturalWidth).length,save:SAVE_KEY}));
 ck(build+'/default camera',initial.z==='150%',initial);ck(build+'/right handed stance',initial.batter<initial.home);ck(build+'/12 atlas textures decoded',initial.loaded===12);
 ck(build+'/catcher minigame fallback retains equipment',await p.evaluate(()=>SPRITE_FR.c_run.every(f=>f.texture==='anchors/03_catcher_anchor_8way.png')));
 await p.screenshot({path:path.join(out,build+'-game.png')});
 // Rotate a live match with an open tactics panel and return to portrait.
 await p.setViewportSize({width:932,height:430});await p.waitForTimeout(900);
 const wide=await p.evaluate(()=>{syncSize();window.__viewDiag=true;drawScene(false);return {wide:$('s-game').classList.contains('wide-game'),fw:document.querySelector('.field-w').getBoundingClientRect().toJSON(),wrap:$('cw-wrap').getBoundingClientRect().toJSON(),panel:$('tactic-panel').getBoundingClientRect().toJSON(),view:window.__viewState};});
 ck(build+'/landscape field/UI side by side',wide.wide&&wide.wrap.x>=wide.fw.right-1&&wide.fw.height>=428,wide);
 ck(build+'/landscape tactics do not cover field',wide.panel.left>=wide.fw.right-1,wide);
 if(build==='source')await p.screenshot({path:path.join(out,'landscape-game.png')});
 await p.setViewportSize({width:430,height:868});await p.waitForTimeout(1000);
 ck(build+'/portrait restored',await p.evaluate(()=>!$('s-game').classList.contains('wide-game')&&Math.abs(document.querySelector('.field-w').getBoundingClientRect().width-430)<1));
 await p.evaluate(()=>{window.__seenClips={};window.__liveSamples=[];const original=drawSprite;drawSprite=function(a,r){original(a,r);if(a.vis&&a._packClip){window.__seenClips[a._packClip]=(window.__seenClips[a._packClip]||0)+1;if(a===SC.batter&&window.__liveSamples.length<1000)window.__liveSamples.push({frame:a._packFrame,x:a.x,y:a.y,run:a.run,atBat:a._atBat});}};gameSpeed=3;if(!G.autoTactic)toggleAutoTactic();});
 await p.waitForTimeout(15000);
 const live=await p.evaluate(()=>({seen:window.__seenClips,samples:window.__liveSamples,comm:$('commentary').textContent,pending:!!_pendingSkipResolve,screen:currentScreen()}));
 fs.writeFileSync(path.join(out,build+'-live.json'),JSON.stringify(live,null,2));
 ck(build+'/live pitching rendered',Object.keys(live.seen).some(k=>k.startsWith('pitcher.pitch.')),Object.keys(live.seen));
 ck(build+'/live catcher action rendered',Object.keys(live.seen).some(k=>k.startsWith('catcher.catch_back.')));
 ck(build+'/real pitches advance commentary',/스트라이크|볼|안타|아웃|파울|홈런/.test(live.comm));
 ck(build+'/running hitter never carries a bat',live.samples.filter(s=>s.run).every(s=>s.frame.startsWith('runner_')));
 // Existing v196 skip/result route must still resolve, including tactics waiters.
 await p.evaluate(()=>skipGame());
 for(let i=0;i<100;i++){
   if(await p.evaluate(()=>currentScreen()==='result'))break;
   if(await p.locator('#game-end-fx, #tier-up-fx').count())await p.keyboard.press('Enter');
   await p.waitForTimeout(200);
 }
 try{await p.waitForFunction(()=>currentScreen()==='result',null,{timeout:30000});}
 catch(e){const diag=await p.evaluate(()=>({screen:currentScreen(),skipped:gameSkipped,playing:gamePlaying,pending:!!_pendingSkipResolve,tweens:_tweens.length,comm:$('commentary').textContent.slice(0,1800),ad:!!adCallback}));ck(build+'/result timeout',false,diag);await p.screenshot({path:path.join(out,build+'-timeout.png')});await p.close();continue;}
 const result=await p.evaluate(()=>({screen:currentScreen(),score:$('post-final-score').textContent,pending:!!_pendingSkipResolve,save:!!localStorage.getItem(SAVE_KEY),panel:$('tactic-panel').classList.contains('hidden')}));
 ck(build+'/game completes with score and saved progression',result.screen==='result'&&/\d/.test(result.score)&&result.save,result);
 ck(build+'/skip leaves no pending tactics',!result.pending&&result.panel,result);
 await p.close();
}
await b.close();ck('no runtime errors',report.errors.length===0,report.errors);ck('no external requests',report.externalRequests.length===0,report.externalRequests);
report.passed=report.checks.filter(c=>c.pass).length;report.failed=report.checks.filter(c=>!c.pass).length;fs.writeFileSync(path.join(out,'release-results.json'),JSON.stringify(report,null,2));console.log(JSON.stringify({passed:report.passed,failed:report.failed,errors:report.errors}));process.exitCode=report.failed?1:0;
})().catch(e=>{console.error(e);fs.writeFileSync(path.join(out,'release-results.json'),JSON.stringify({...report,fatal:String(e)},null,2));process.exitCode=1});
