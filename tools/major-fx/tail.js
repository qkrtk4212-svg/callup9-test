// ── work/mg/pace/scene.js · projection.js (배치 규칙 원본 그대로 · 입력만 실제 화면) ──
const presets=MajorFX.presets, KEYS=Object.freeze(Object.keys(presets));
const defaults=Object.freeze({homerun:0,reverse:0,doublePlay:1,triplePlay:1,fullcount:2,grandslam:2,walkoff:1,cycle:2});
const fixedPercents={mobile:[70,70,80],tablet:[50,50,70],pc:[35,35,50],custom:[50,50,60]};
const heroSpan={mobile:640,tablet:984,pc:1000,custom:640};
// 조립이 끝난 본체 폭(빛 · 파편 제외) — 640×660 마스터 기준
const bounds={
  homerun:[592,293,236],reverse:[592,293,236],
  doublePlay:[540,326,203],triplePlay:[540,329,202],walkoff:[580,348,247],
  fullcount:[640,342,194],grandslam:[640,340,238],cycle:[640,338,237]
};
function geometry(id,k,width,v){
  const {w,top,bottom}=v, [ref,h,origin]=bounds[k];
  const hero=defaults[k]===2,span=hero?heroSpan[id]:ref;
  const height=width*h/span,margin=8+height*.04;
  // A wide PC viewport has no HUD above the mound. Its upper centre is
  // usable, while portrait screens need to clear the entire scoreboard.
  const sidePlay=['cycle','doublePlay','triplePlay'].includes(k);
  const fraction=sidePlay?.245:{mobile:hero?.18:.203,tablet:.197,pc:.079,custom:.184}[id];
  const mid=Math.max(top+(bottom-top)*fraction,(id==='pc'?v.y0+6:top)+height/2+margin);
  return {x:v.x0+w*.5,y:mid,height,origin,scale:width/span,span};
}
// 화면 구분 — 시안(pace/ui.js)의 규칙을 '보이는 경기 영역'의 CSS 크기에 그대로 쓴다
function viewClass(w,h){
  return w<=650?'mobile':(w>=760&&w<=1024&&h>w)?'tablet':w>=1050?'pc':'custom';
}
/* 놓일 띠 — v12 실측(qa/v10frames.py)과 같은 규칙: 위 = 점수판 · 메뉴 단추 아래, 아래 = 화면 아래 1/3 안쪽에서 가장 높은 하단 조작부.
   숨김 상태의 전술창도 상자를 갖고 있어 자동 · 수동이 같은 자리에 놓인다. 캔버스 요소 좌표(CSS px)로 돌려준다. */
function band(){
  const r=cv.getBoundingClientRect(), cw=cv.clientWidth||1, ch=cv.clientHeight||1;
  const kx=(r.width/cw)||1, ky=(r.height/ch)||1;
  const vx0=Math.max(r.left,0), vx1=Math.min(r.right,innerWidth), vy0=Math.max(r.top,0), vy1=Math.min(r.bottom,innerHeight);
  const box=s=>{const e=document.querySelector(s); if(!e) return null; const b=e.getBoundingClientRect(); return b.height>2&&b.width>2?b:null;};
  let top=vy0;
  for(const s of ['#game-hud','#c9-menu-toggle']){ const b=box(s); if(b && b.bottom>top && b.bottom<vy0+(vy1-vy0)*.5) top=b.bottom; }
  let bottom=vy1;
  for(const s of ['#c9-matchup','#c9-history','#tactic-panel','#tactic-btns','#cw-wrap']){ const b=box(s); if(b && b.top>innerHeight/3 && b.top<bottom) bottom=b.top; }
  const v={cw,ch,kx,ky,left:r.left,topPx:r.top,iw:innerWidth,ih:innerHeight,
    x0:(vx0-r.left)/kx, y0:(vy0-r.top)/ky, w:Math.max(1,(vx1-vx0)/kx), h:Math.max(1,(vy1-vy0)/ky),
    top:(Math.ceil(top)-r.top)/ky, bottom:(Math.floor(bottom)-r.top)/ky};
  v.spec=specView(innerWidth,innerHeight);
  if(v.spec){ if(!(v.bottom-v.top>80)){ v.top=v.y0+v.h*.08; v.bottom=v.y0+v.h*.7; } }
  else {
    /* 표 밖 화면: 띠 아래의 조작부를 상자째 들고 있다가(lower) 본체 세로 열과 가로로 겹치는 것만 아래 경계로 친다 — 가로 폰은 맞대결 카드 · 작전창이 옆에 붙는다.
       수동 작전이면 옆에 붙은 작전창은 열릴 때 위로 자란다 — 숨은 상자 대신 그 열을 띠 위부터 비운다. */
    const man=typeof G!=='undefined' && G && G.autoTactic===false, cx=(vx0+vx1)/2;
    v.lower=[];
    for(const s of ['#c9-matchup','#c9-history','#tactic-panel','#tactic-btns','#cw-wrap']){
      const b=box(s); if(!b || b.bottom<=top || b.top>=vy1) continue;
      const side=b.left>=cx || b.right<=cx;
      const t=(man && side && (s==='#tactic-panel'||s==='#tactic-btns')) ? top : Math.max(b.top,top);
      v.lower.push({l:(b.left-r.left)/kx, r:(b.right-r.left)/kx, t:(Math.floor(t)-r.top)/ky});
    }
  }
  v.cls=viewClass(v.w,v.h);
  return v;
}
/* v12 표의 네 화면(390×844 · 820×1180 · 1440×900 · 710×800)은 표 폭 그대로 둔다.
   그 밖의 화면(가로 폰 844×390 · 667×375 · 568×320 등)은 본체가 띠(위 · 아래 여백 포함)에 들어가게 폭을 줄인다 — 표 폭보다 커지지 않는다.
   폭 = min(표 폭, (띠 높이 − 16) / 1.08 × span / h) — geometry 의 여백 8 + 높이 × 0.04 를 위아래에 둔 높이.
   띠 높이는 조작부마다 따진다 — 본체 열 옆으로 비켜 가는 폭(가운데에서 상자까지 × 2)과 그 위에 들어가는 폭 가운데 큰 쪽. */
const SPEC_VIEWS=[[390,844],[820,1180],[1440,900],[710,800]];
function specView(iw,ih){ return SPEC_VIEWS.some(([w,h])=>Math.abs(iw-w)<=1&&Math.abs(ih-h)<=1); }
function bandTop(v){ return v.cls==='pc' ? v.y0+6 : v.top; }
function fitWidth(v,k,table){
  const [ref,h]=bounds[k], span=defaults[k]===2?heroSpan[v.cls]:ref, top=bandTop(v), cx=v.x0+v.w*.5;
  const wAt=bot=>Math.max(0,(bot-top-16)/1.08)*span/h;   // 띠 아래 경계 → 들어가는 본체 폭
  let W=Math.min(table==null?Infinity:table, wAt(v.y0+v.h));
  for(const e of v.lower||[]){
    const side=e.l>=cx ? 2*(e.l-cx) : e.r<=cx ? 2*(cx-e.r) : 0;
    W=Math.min(W, Math.max(side, wAt(e.t)));
  }
  return Math.max(40,W);
}
// 폭 W 인 본체 열과 가로로 겹치는 조작부 가운데 가장 높은 윗변(없으면 화면 아래)
function colBand(v,W){
  const cx=v.x0+v.w*.5; let b=v.y0+v.h;
  for(const e of v.lower||[]) if(e.l<cx+W/2 && e.r>cx-W/2 && e.t<b) b=e.t;
  return Object.assign({},v,{bottom:b});
}
// 줄인 본체가 띠 안에 오게 가운데 y 를 묶는다(위를 먼저 지킨다 — 점수판과 겹치지 않게)
function fitY(g,v){
  const m=8+g.height*.04;
  g.y=Math.max(Math.min(g.y, v.bottom-g.height/2-m), bandTop(v)+g.height/2+m);
}

// ── 실제 경기 연결 ──
const FLOOR=.75;   // 배속에서도 판정 연출은 이보다 짧아지지 않는다(초) — 예전 A급 하한 0.7초와 같은 몫
const WINDUP=.91;  // 풀카운트: 판정 뒤 다음 투구 동작 시작(v12 1배속 · 컷인 끝 1.36 · 릴리스 1.53)
const RELEASE=1.53; // 풀카운트 다음 공이 손을 떠나는 때(v12 1배속) — 배속에서도 컷인이 걷힌 뒤에 떠나게 투구 동작을 그만큼 늦춘다
const TEAM_TINT={user:'#5eeaff',ai:'#ff6858'};   // 시안의 두 색 — 우리 하늘색 · 상대 빨강(경기 UI 의 아군 파랑 · 상대 빨강)
const faces=new Map();
const log=[];      // 최근 발동 기록(검사기 · 개발 도구용 — 화면에는 쓰지 않는다)
let last=null;     // 마지막으로 그린 장면의 배치(CSS px)
function reduced(){ try{ return typeof c9Reduced==='function' && !!c9Reduced(); }catch(e){ return false; } }
function speed(){ return (typeof gameSpeed==='number' && gameSpeed>0 && gameSpeed<50) ? gameSpeed : 1; }
function rateFor(key,gs){ return Math.max(.05, Math.min(gs, presets[key].length/FLOOR)); }
function faceSrc(c){
  if(!c) return null;
  try{
    if(c.type==='userchar' && typeof ucPortraitSrc==='function') return ucPortraitSrc(c)||null;
    return typeof portraitSrc==='function' ? (portraitSrc(c.id)||null) : null;
  }catch(e){ return null; }
}
function image(src){
  if(!src) return null;
  let im=faces.get(src);
  if(!im){ im=new Image(); im.decoding='async'; im.src=src; faces.set(src,im); }
  return im;
}
function ready(im){ return im && im.complete && im.naturalWidth>0 ? im : null; }
// 히어로 컷인의 얼굴 — 만루 홈런 · 사이클링 히트는 친 타자, 풀카운트는 우리 팀 선수(공격이면 타자 · 수비면 투수)
function heroCard(key,opt){
  if(key==='fullcount'){ const w=opt.who||{}; return w.userBats ? w.batter : w.pitcher; }
  return opt.event ? opt.event.batter : null;
}
function start(key,opt){
  opt=opt||{};
  if(!presets[key]) return null;
  if(typeof gameSkipped!=='undefined' && (gameSkipped||inningSkip)) return null;
  const ev=opt.event||null;
  if(ev && ev._majorShown && !(opt.force && ev._majorShown===key)) return null;   // 한 플레이에 대표 연출 하나
  if(ev) ev._majorShown=key;
  const now=performance.now(), gs=speed(), still=reduced();
  const sp=(ev && ev._spScore) || null;
  const userBats=sp ? !!sp.userBats : true;
  const card=defaults[key]===2 ? heroCard(key,opt) : null;
  const src=faceSrc(card) || (typeof portraitSrc==='function' ? portraitSrc(presets[key].portrait) : null);
  const inst={key, t0:now, s0:(opt.lead && key==='triplePlay') ? -relayStart : 0, gs, rate:rateFor(key,gs),
    lead:!!(opt.lead && key==='triplePlay'), released:false, still, gated:false, band:null,
    im:image(src), faceId:(card && src===faceSrc(card)) ? String(card.id||'') : presets[key].portrait,
    tall:(card && card.type==='userchar' && src===faceSrc(card)) ? 'uc-'+(typeof ucRole==='function' ? ucRole(card) : 'batter') : '',
    score: sp ? {before:sp.before|0, after:sp.after|0, opp:sp.opp|0,
                 batTint:userBats?TEAM_TINT.user:TEAM_TINT.ai, oppTint:userBats?TEAM_TINT.ai:TEAM_TINT.user} : null,
    rec:{key, at:Math.round(now), lead:!!opt.lead, still, gs, frames:0, maxS:-9, geo:null, score:sp?[sp.before|0,sp.after|0,sp.opp|0]:null}};
  log.push(inst.rec); if(log.length>64) log.shift();
  return inst;
}
/* 같은 시계 — 배속이 바뀌면 그 순간을 기준으로 다시 잰다. 삼중살 앞부분(더블 플레이 날개)은 pace 가 정한 빠르기로 흐르고,
   셋째 아웃이 그보다 늦으면 날아가기 직전(-0.035)에서 기다린다. */
function clock(inst,now){
  const gs=speed(), lead=inst.lead && !inst.released;
  let s=inst.s0+(now-inst.t0)/1000*(lead && inst.leadRate ? inst.leadRate : inst.rate);
  const hold=lead && s>-.035;
  if(hold){ s=-.035; if(!inst.rec.holdAt) inst.rec.holdAt=now; }
  if(gs!==inst.gs || hold){
    inst.s0=s; inst.t0=now;
    if(gs!==inst.gs){ const r=rateFor(inst.key,gs); if(inst.leadRate) inst.leadRate=Math.min(r, inst.leadRate*gs/inst.gs); inst.gs=gs; inst.rate=r; }
  }
  return s;
}
/* 삼중살 앞부분을 셋째 아웃 예상 시각에 맞춘다 — ms = 지금부터 셋째 아웃까지의 실제 시간 어림(06-render 가 송구 계산으로 준다).
   v12 의 둘째 → 셋째 아웃은 0.56초, 실제 경기는 더 길다(1배속 약 1.1초). 멈춰 기다리는 대신 날개 시계를 그만큼 늦춘다(원래 빠르기의 0.3배까지).
   어림보다 늦으면 -0.035 에서 기다리고, 이르면 release 가 그 자리에서 넘긴다. */
function pace(inst,ms){
  if(!inst || !inst.lead || inst.released || inst.still || !(ms>0)) return;
  const now=performance.now(), s=clock(inst,now), left=-.035-s;
  if(left<=0) return;
  inst.s0=s; inst.t0=now;
  inst.leadRate=Math.max(inst.rate*.3, Math.min(inst.rate, left/(ms/1000)));
  inst.rec.pace={ms:Math.round(ms), rate:+inst.leadRate.toFixed(3)};
}
function release(inst){
  if(!inst || inst.released) return;
  const now=performance.now(), s=clock(inst,now);
  inst.rec.sRel=+s.toFixed(3); inst.rec.held=inst.rec.holdAt ? Math.round(now-inst.rec.holdAt) : 0;
  inst.released=true; inst.s0=inst.still ? 0 : Math.max(s,-.031); inst.t0=now;
  inst.rec.released=Math.round(now);
}
// 풀카운트 다음 공: 투구 동작은 판정 0.91초(1배속 기준 연출 시계)에 시작한다 — 남은 시간을 게임 ms 로(sleep 이 배속으로 나눈다)
function untilWindup(inst){
  if(!inst || inst.key!=='fullcount') return 0;
  const s=clock(inst,performance.now()), gs=speed(), len=presets.fullcount.length;
  // 1배속: 0.91초에 투구 동작 → 1.36초 컷인 끝 → 1.53초 릴리스. 배속(연출 하한 0.75초)에서는 릴리스가 컷인 끝보다 앞서지 않게 둘 중 늦은 쪽.
  const wall=Math.max((WINDUP-s)/inst.rate, (len-s)/inst.rate-(RELEASE-WINDUP)/gs);
  return Math.max(0,wall*1000*gs);
}
function sNow(inst){ return inst ? clock(inst,performance.now()) : 0; }
// 한 장면 — 06-render 의 drawFx · drawFullCount 가 부른다. 끝났으면 false.
function draw(inst){
  if(!inst || typeof cv==='undefined' || !cv || typeof ctx==='undefined' || !ctx) return false;
  if(typeof gameSkipped!=='undefined' && (gameSkipped||inningSkip)) return false;
  const now=performance.now(), key=inst.key, p=presets[key], s=clock(inst,now);
  if(s>=p.length) return false;
  let B=inst.band;
  if(!B || B.cw!==cv.clientWidth || B.ch!==cv.clientHeight || B.iw!==innerWidth || B.ih!==innerHeight) B=inst.band=band();
  const table=B.w*fixedPercents[B.cls][defaults[key]]/100;
  const width=B.spec ? table : Math.min(table, fitWidth(B,key,table));   // 네 화면은 표 그대로 · 그 밖은 띠에 맞춰 줄인다
  const BC=B.spec ? B : colBand(B,width);   // 그 밖은 본체 열에 걸리는 조작부만 아래 경계
  // projection.js renderFrame 의 덮개 부분(원본 그대로) — 화면 16% 어둡게 · 등장 섬광 · 본체
  const t=s/p.length,chain=key==='triplePlay'&&inst.lead,alpha=smooth((s+(chain?relayStart:0))/.09)*(1-smooth((t-.74)/.26));
  const g=geometry(B.cls,key,width,BC);
  if(!B.spec) fitY(g,BC);
  if(alpha>0){
    const c=ctx;
    c.save();
    try{
      c.setTransform(cvW/B.cw,0,0,cvH/B.ch,0,0);   // 캔버스 요소의 CSS px — 카메라 줌 · fxSizeK · 기기 배율과 무관
      c.globalAlpha=.16*alpha;c.fillStyle='#021334';c.fillRect(0,0,B.cw,B.ch);
      const {x,y,scale,origin,span}=g;
      const pulse=smooth((t-.07)/.024)*(1-smooth((t-.094)/.085));
      if(pulse>0&&key!=='fullcount'&&!inst.still){
        const gr=c.createRadialGradient(x,y,0,x,y,width*.84);
        gr.addColorStop(0,'#fff9ca');gr.addColorStop(1,'#fff9ca00');
        c.globalAlpha=.55*pulse;c.fillStyle=gr;c.fillRect(0,0,B.cw,B.ch);
      }
      // 동작 줄이기: 멈춘 한 장면(원본 still)을 움직임 없이 흐리게 넣고 뺀다
      c.globalAlpha=inst.still?alpha:1;c.save();c.translate(x,y);c.scale(scale,scale);c.translate(-320,-origin);
      c.imageSmoothingEnabled=true;c.imageSmoothingQuality='high';
      const face=ready(inst.im);
      L=Object.assign({before:0,after:1,opp:0,batTint:TEAM_TINT.user,oppTint:TEAM_TINT.ai}, inst.score||{},
        {face, faceId:inst.faceId, smooth:!!(face && face.naturalHeight>600), tall:inst.tall});
      FACE_LAST=null;
      if(inst.still && inst.lead && !inst.released) MajorFX.draw(c,'doublePlay',defaults.doublePlay,presets.doublePlay.length*.5,false,true,span);
      else MajorFX.draw(c,key,defaults[key],s,false,inst.still,span);
      if(FACE_LAST) inst.rec.faceFit=FACE_LAST;   // 이 장면에서 실제로 그린 얼굴(검사기용)
      c.restore();
    } finally { c.restore(); }
  }
  const geo={key,cls:B.cls,s:+s.toFixed(3),t:+t.toFixed(3),w:B.w,h:B.h,top:B.top,bottom:BC.bottom,spec:B.spec,table:+table.toFixed(2),
    width:+width.toFixed(2),height:+g.height.toFixed(2),x:+g.x.toFixed(2),y:+g.y.toFixed(2),span:g.span,
    vp:{l:B.left+(g.x-width/2)*B.kx, t:B.topPx+(g.y-g.height/2)*B.ky, r:B.left+(g.x+width/2)*B.kx, b:B.topPx+(g.y+g.height/2)*B.ky},
    lead:inst.lead&&!inst.released, still:inst.still, face:!!ready(inst.im), rate:inst.rate, faceFit:defaults[key]===2?FACE_LAST:null};
  last=geo; inst.rec.frames++; inst.rec.maxS=Math.max(inst.rec.maxS,geo.s); if(!inst.rec.geo || (t>.3&&!inst.rec.geoHold)){ inst.rec.geo=geo; if(t>.3) inst.rec.geoHold=true; }
  return true;
}
// 결과 화면 전에 남은 연출을 기다린다(끝내기 등) — 상한 2.2초 · 스킵이면 바로
function idle(maxMs){
  const t0=performance.now(), cap=maxMs||2200;
  return new Promise(res=>{
    const step=()=>{
      const busy=(typeof curFx!=='undefined' && curFx) || (typeof curFullCount!=='undefined' && curFullCount);
      if(!busy || (typeof gameSkipped!=='undefined' && (gameSkipped||inningSkip)) || performance.now()-t0>=cap) return res();
      setTimeout(step,50);
    };
    step();
  });
}
/* 첫 사용 끊김 방지 — 글자(약 42자 × 2장)와 선수 얼굴을 경기 시작 뒤 한가할 때 미리 굽는다(v236 첫 실행 규칙). */
let warmJob=0;
function warm(){
  clearTimeout(warmJob);
  warmJob=setTimeout(()=>{
    const fontOk=()=>{ try{ return document.fonts.check(FONT144); }catch(e){ return true; } };
    const go=()=>{
      try{
        const r=typeof G!=='undefined' && G.battle && G.battle.result;
        if(r) for(const d of [r.deck1,r.deck2]) if(d) for(const c of [d.pitcher,...(d.bullpen||[]),...(d.batters||[])]) image(faceSrc(typeof c==='string'&&typeof findCard==='function'?findCard(c):c));
      }catch(e){}
      const todo=[];
      for(const k of KEYS){ const kind=defaults[k]===0?3:defaults[k]===1?1:2; for(const ch of presets[k].ko) todo.push([ch,presets[k],kind]); }
      for(const ch of presets.doublePlay.ko) todo.push([ch,presets.doublePlay,1]);
      const idleCb=window.requestIdleCallback||(f=>setTimeout(()=>f({timeRemaining:()=>8}),60));
      const chunk=dl=>{
        while(todo.length && dl.timeRemaining()>3){ const [ch,p,kind]=todo.shift(); try{ MajorFX.glyph(ch,p,kind); }catch(e){ todo.length=0; } }
        if(todo.length) idleCb(chunk);
      };
      idleCb(chunk);
    };
    if(fontOk()) go();
    else try{ document.fonts.load(FONT144,'홈런역전더블트리플풀카운트만루끝내기사이클링히트!').then(()=>{ reset(); go(); },()=>{}); }catch(e){}
  },1200);
}
// 글꼴이 늦게 도착했으면 대체 글꼴로 구운 글자를 버린다
function reset(){ try{ MajorFX.glyphs.clear(); }catch(e){} }
// 중단 · 새 경기 · 스킵 · 결과 화면 — 상태 변수는 06-render 가 지운다. 여기서는 미리 굽기를 다시 건다.
function cancel(){ warm(); }
return Object.freeze({start,release,pace,draw,clock:sNow,untilWindup,idle,warm,reset,cancel,
  keys:KEYS,presets,defaults,fixedPercents,heroSpan,bounds,viewClass,band,specView,fitWidth,
  get last(){ return last; }, log});
})();
