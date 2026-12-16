const fs=require('fs'),path=require('path'),assert=require('assert');
const {chromium}=require(process.env.CALLUP_PLAYWRIGHT || 'playwright');
const root=path.resolve(__dirname,'..'),out=path.join(__dirname,'character-camera-results');
fs.mkdirSync(out,{recursive:true});
const report={checks:[],errors:[],externalRequests:[],stadiums:[],views:[]};
const ck=(name,ok,detail)=>{report.checks.push({name,pass:!!ok,...(detail?{detail}: {})});if(!ok)console.log('FAIL',name,JSON.stringify(detail));};
async function routeLocal(p){await p.route('**/*',r=>{
 const u=new URL(r.request().url());if(u.hostname!=='callup.local'){report.externalRequests.push(u.origin);return r.abort();}
 const f=path.resolve(root,'.'+decodeURIComponent(u.pathname));if(!f.startsWith(root+path.sep)||!fs.existsSync(f)||!fs.statSync(f).isFile())return r.fulfill({status:404,body:''});return r.fulfill({path:f});
});p.on('pageerror',e=>report.errors.push(String(e)));}
const prepare=()=>{window.TapGate?.disable();goScreen('game');initCanvas();showGameHud(true);layoutGame();window.__viewDiag=true;window.__characterDiag=true;};
async function shotState(p,key){return p.evaluate(k=>{
 G.player.stadium=k;applyStadiumConfig(k);refitField();resetFieldVisual();resetCamera();userZoom=1;_uzTarget=1;SC.ball.vis=false;
 for(const a of Object.values(SC.fielders))a.name=a.id;
 SC.batter.name='Batter';_lscDur=0;drawScene(false);updateZoomUI();
 const view=window.__viewState;
 const zoom=view.draw,px=view.mapL-bgX*zoom,py=view.mapT-bgY*zoom;
 return {key:k,label:$('zoom-lv').textContent,w:cvW,h:_coverFieldH,min:_zoomMinDyn,
  home:{x:(TX(PLATE.x)*zoom+px)/cvW,y:(TY(PLATE.y)*zoom+py)/_coverFieldH},
  cf:{x:(TX(FHOME.cf.x)*zoom+px)/cvW,y:(TY(FHOME.cf.y)*zoom+py)/_coverFieldH},view,characters:window.__characterRects,
  batterOnLeft:SC.batter.x<PLATE.x};
},key);}
(async()=>{
 const b=await chromium.launch({...(process.env.CHROME_BIN?{executablePath:process.env.CHROME_BIN}:{channel:'chrome'}),headless:true,args:['--disable-background-networking','--disable-component-update','--no-first-run']});
 for(const [name,w,h] of [['mobile',430,868],['small',320,568],['tablet',768,1024],['desktop',1366,900],['landscape',932,430]]){
  const p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:2});await routeLocal(p);await p.goto('http://callup.local/game.html');await p.evaluate(prepare);await p.waitForTimeout(700);
  // Exercise the actual tactics layout, with its opaque bottom control bar.
  await p.evaluate(()=>{showTacticPanel(true);$('tactic-btns').innerHTML='<button>몸쪽</button><button>한가운데</button><button>바깥쪽</button>';$('tactic-title').textContent='노림 (이 투구)';_tacticView='mini';applyTacticFold();layoutGame();});await p.waitForTimeout(800);
  await p.waitForFunction(()=>Object.values(CHARACTER_IMAGES).length===12&&Object.values(CHARACTER_IMAGES).every(i=>i.complete&&i.naturalWidth>0));
  for(const key of ['empty','town','school','pro','retro','dome','paradise']){
   const state=await shotState(p,key);report.stadiums.push({viewport:name,...state});
   ck(name+'/'+key+'/default 150%',state.label==='150%',state.label);
   ck(name+'/'+key+'/home centered',Math.abs(state.home.x-.5)<.005,state.home);
   ck(name+'/'+key+'/right-hand batter left box',state.batterOnLeft);
   ck(name+'/'+key+'/all 10 characters rendered',state.characters.length===10,state.characters.length);
   const clipped=state.characters.filter(a=>a.L<-.5||a.T<-.5||a.R>state.w+.5||a.B>state.h+.5);
   ck(name+'/'+key+'/default sprites within view',!clipped.length,clipped);
   if(name==='mobile')await p.locator('.field-w').screenshot({path:path.join(out,key+'-150.png')});
   const limits=await p.evaluate(()=>{
    _uzSmooth=false;setUserZoom(-100);drawScene(false);const atMin={...window.__viewState},z=userZoom;
    let failures=[];
    // Test both pan extremes and multiple animation camera values at minimum.
    for(const cam of [.8,1.5,2.5])for(const pan of [-100000,0,100000]){
     camZoom=cam;userPanX=pan;userPanY=-pan;drawScene(false);const v=window.__viewState;
     if(v.mapL>.02||v.mapT>.02||v.mapR<cvW-.02||v.mapB<_coverFieldH-.02)failures.push(v);
    }
    resetCamera();userPanX=userPanY=0;drawScene(false);updateZoomUI();
    return {atMin,z,min:_zoomMinDyn,failures,shortAxis:Math.min(atMin.mapR-atMin.mapL-cvW,atMin.mapB-atMin.mapT-_coverFieldH)};
   });
   ck(name+'/'+key+'/minimum clamped',Math.abs(limits.z-limits.min)<1e-8);
   ck(name+'/'+key+'/no blank edges under pan/camera',!limits.failures.length,limits.failures);
   ck(name+'/'+key+'/exact cover boundary',Math.abs(limits.shortAxis)<.02,limits.shortAxis);
   if(name==='mobile')await p.locator('.field-w').screenshot({path:path.join(out,key+'-minimum.png')});
   await p.evaluate(()=>{_uzSmooth=true;resetView();userZoom=1;});
  }
  // Layout changes and a reset must return to the identical default contract.
  for(const v of ['fold','mini','full']){
   await p.evaluate(v=>{_tacticView=v;applyTacticFold();},v);await p.waitForTimeout(650);
   const s=await shotState(p,'retro');ck(name+'/layout '+v+'/150%',s.label==='150%');
   ck(name+'/layout '+v+'/cover',s.view.mapL<=.02&&s.view.mapR>=s.w-.02&&s.view.mapT<=.02&&s.view.mapB>=s.h-.02);
  }
  if(name==='mobile'){
   const poses=await p.evaluate(()=>{
    const failures=[],seen=new Set();let count=0;
    for(const [key,clip] of Object.entries(CHARACTER_PACK.clips))for(const k of clip.keys){
     const f=packFrame(k.frame),im=packTexture(f);count++;
     if(!im||f.x<0||f.y<0||f.x+f.w>im.naturalWidth||f.y+f.h>im.naturalHeight)failures.push(k.frame);
     if(packClipFrame(key,k.start_ms+1).id!==k.frame)failures.push('timing '+key);seen.add(k.frame);
    }
    const run=[];
    for(let d=0;d<8;d++){
     // v198: 달리기 위상은 '실제로 이동한 거리'(_runM)로 돈다. 시간 기준(_runEpoch)은 없어졌다.
     const a={dir:d,vis:true,run:true,_runner:true,_runM:0,_runT0:-1e7};
     run.push(Array.from({length:6},(_,i)=>{a._runM=(i+0.5)*(RUN_CYCLE_M/6);return actorPackPose(a,'plain',performance.now()).id;}));
    }
    const ready=actorPackPose({_atBat:true,vis:true,dir:4},'plain',0).id;
    const swing=PACK_TIMELINE['batter.swing_back.BODY_RIGHT_HEAD_UP'];
    return {failures,count,unique:seen.size,run,ready,first:swing.keys[0].frame,last:swing.keys.at(-1).frame,mirrors:typeof SPRITES_RED};
   });
   ck('all 277 imported frames and timing keys valid',poses.unique===277&&!poses.failures.length,poses);
   ck('runner six different bare-handed frames in every direction',poses.run.every(r=>new Set(r).size===6&&r.every(k=>k.startsWith('runner_run.'))));
   ck('batter recovery and ready share exact cell',poses.ready===poses.first&&poses.ready===poses.last);
   // Observe the real rAF timeline, not just pose selection.
   const runtime=await p.evaluate(async()=>{
    resetFieldVisual();gameSpeed=1;const samples=[];let active=true;
    const capture=()=>{if(!active)return;samples.push({t:performance.now(),p:SC.fielders.pitcher._packFrame,b:SC.batter._packFrame,c:SC.fielders.catcher._packFrame,ball:SC.ball.vis});requestAnimationFrame(capture);};requestAnimationFrame(capture);
    await animatePackPitch(true,false);await sleep(80);active=false;
    return {samples,ready:SC.batter._packFrame,ball:SC.ball.vis};
   });
   fs.writeFileSync(path.join(out,'pitch-swing-runtime.json'),JSON.stringify(runtime,null,2));
   const ids=new Set(runtime.samples.map(s=>s.b));
   ck('real rAF observes takeback/kick/contact/follow-through/recovery', ['02','06','09','12','16'].every(s=>ids.has('batter_swing_back.BODY_RIGHT_HEAD_UP.'+s)),[...ids]);
   ck('real pitch ends ready without floating ball',runtime.ready==='batter_swing_back.BODY_RIGHT_HEAD_UP.00'&&!runtime.ball,runtime.ready);
  }
  report.views.push(name);await p.close();
 }
 ck('no JavaScript runtime errors',report.errors.length===0,report.errors);
 await b.close();report.passed=report.checks.filter(c=>c.pass).length;report.failed=report.checks.filter(c=>!c.pass).length;
 fs.writeFileSync(path.join(out,'integration-results.json'),JSON.stringify(report,null,2));console.log(JSON.stringify({passed:report.passed,failed:report.failed,errors:report.errors,externalRequests:report.externalRequests}));
 process.exitCode=report.failed?1:0;
})().catch(e=>{console.error(e);process.exitCode=1});
