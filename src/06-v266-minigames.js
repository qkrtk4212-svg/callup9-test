/* v266 [인계 §3 · 확정 v7] 벤치클리어링 · 도루 저지 미니게임.
   ① 시안(work/mg — field · reactions · steal · steal-reactions · game · broadcast · match) 그리기 코드를 그대로 옮긴다.
      바꾼 것은 이름표(글꼴 Slug → CallupDisplay · Dugout → Noto Sans KR 700)와 그림 주소 · 효과음 키뿐이다.
   ② 시안의 고정 경기 상황 · 선수 값은 실제 값(덱 스탯 차 · 투수 수비력 · 주자 주력 · 출발 루)으로 바꾼다.
   ③ 판정만 여기서 내린다. 사기 · 루 · 아웃 · 득점 반영은 엔진(04-engine)이 판정 순간에 한 번만 한다.
   ④ 연출 시간은 배속을 따르고(최대 2배), 입력 시간(연타 4초 · 송구 3.8초)은 실제 시간이다.
   ⑤ 스킵 · 자동 전환 · 중단(기권 메뉴 · 앱 전환)은 _pendingSkipResolve 한 자리로 받는다.
   ⑥ 자동 진행(벤치)은 정한 자동 판정 쪽으로 게이지를 짧게 훑어 보인다(입력 없음 · 판정 그대로).
   ⑦ 열 때 펼친 문자중계 · 투구 이력은 접고, 복귀 연출이 시작되면 경기 화면 표시(c9-mg-on)를 되살린다. */
window.C9MG=(()=>{
'use strict';
// ── 그림(병합본은 merge.py 가 주소를 문서 안으로 넣는다) ──
const ART={field:'assets/minigame/field.webp',bench:'assets/minigame/bench-clearing.webp',steal:'assets/minigame/steal-attempt.webp',ball:'assets/game-ball.png'};
const IMG={};
function loadArt(){
  for(const [k,src] of Object.entries(ART)){
    if(IMG[k]) continue;
    try{ if(typeof C9Load!=='undefined'){ const e=C9Load.entry(src,5,false,'game'); if(e&&e.im){ IMG[k]=e.im; continue; } } }catch(e){}
    const im=new Image(); try{ im.decoding='async'; }catch(_){} im.src=src; IMG[k]=im;
  }
}
loadArt();
const ok=im=>!!(im&&im.complete&&im.naturalWidth);
const FD='CallupDisplay', FB="'Noto Sans KR'";
// 시안 options — 세션마다 한 번 정한다(연출 효과 스위치는 시작 순간 값으로 고정)
//   batDir = 맞은 타자 쪽(-1 빨강 = 상대 타자 · 시안 기본, 1 파랑 = 우리 타자). 패널 헬멧 · 선두 자세가 이 쪽을 따른다(색은 그대로).
const options={calm:false,base:1,level:0,batDir:-1};
// 시안 그림 id → 경기 팩 텍스처(파랑 = 우리 팀 · 의상 반영, _red = 상대)
const SHEET={runner_run:'atlases/runner_run.png',runner_slide:'atlases/runner_slide.png',fielder_run:'atlases/fielder_run.png',
  pitcher_pitch:'atlases/pitcher_pitch.png',fielder_field:'atlases/fielder_field.png',fielder_throw:'atlases/fielder_throw.png',
  fielder_dive:'atlases/fielder_dive.png',runner_idle:'anchors/05_runner_anchor_8way.png',pitcher_idle:'anchors/01_pitcher_anchor_8way.png',
  fielder_idle:'anchors/04_fielder_anchor_8way.png',catcher:'anchors/03_catcher_anchor_8way.png'};
function sheet(id){
  const red=id.endsWith('_red'), key=SHEET[red?id.slice(0,-4):id];
  if(!key||typeof CHARACTER_IMAGES==='undefined') return null;
  let im=red?CHARACTER_IMAGES_RED[key]:CHARACTER_IMAGES[key];
  if(!red&&typeof C9Wear!=='undefined'){ try{ const w=C9Wear.tex(key); if(w) im=w; }catch(e){} }
  return ok(im)?im:null;
}

// ════════ field.js ════════
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const mix=(a,b,u)=>a+(b-a)*clamp(u);
const smooth=x=>clamp(x)**2*(3-2*clamp(x));
const ease=x=>1-(1-clamp(x))**3;
const rnd=n=>{const v=Math.sin(91.783*n+23.31)*47111.7;return v-Math.floor(v)};
function poly(c,points,color){
  c.fillStyle=color;c.beginPath();
  for(let j=0;j<points.length;j+=2)c.lineTo(points[j],points[j+1]);
  c.closePath();c.fill();
}
function player(c,id,row,col,x,y,s,angle=0,lift=0,face=null,who=null){
  if(DOT9.on&&dotPlayer(c,id,row,col,x,y,s,angle,lift,face,who))return;   // v267: 새 도트
  c.save();
  c.translate(Math.round(x),Math.round(y));
  c.fillStyle='rgba(94,40,19,.38)';c.beginPath();
  c.ellipse(0,-1,(id.includes('slide')?54:35)*s,6*s,0,0,2*Math.PI);c.fill();
  c.translate(0,-lift);
  c.rotate(angle);
  c.imageSmoothingEnabled=false;
  const im=sheet(id);
  if(im)c.drawImage(im,128*clamp(Math.floor(col),0,11),128*row,128,128,-64*s,-122*s,128*s,128*s);
  if(face){
    c.scale(s,s);c.translate(-64,-122);
    expression(c,row===5,col,face);
  }
  c.restore();
}
/* ════════ v267 새 도트(src/05-v267b-dots.js) — DOT9.on 이 아니면 아래는 쓰이지 않고 위 player() 가 v266 시트를 그대로 그린다 ════════
   옛 시트의 (id · 방향 행 · 열 0~11)을 같은 순간의 새 그림으로 바꾼다. 열은 소수도 된다 — 사이 그림까지 이어져 부드럽다.
   DOT_LOOP = 되풀이 동작(열 ÷ 12 = 한 바퀴의 자리) · DOT_ONCE = 한 번 하는 동작(열마다 그 순간의 시각 ms).
   열 대신 {ms} 를 주면 그 시각 그대로. 동작 길이를 넘는 시각은 제자리로 돌아오는 나머지 그림이다. */
const DOT_LOOP={runner_run:'runner.run',fielder_run:'fielder.run',runner_idle:'runner.anchor',runner_lead:'runner.lead',fielder_idle:'fielder.anchor',catcher:'catcher.stand'};
const DOT_ONCE={
  pitcher_pitch:['pitcher.pitch',0,60,130,200,260,420,460,520,600,690,1000,1300],
  fielder_field:['fielder.field',1010,800,640,440,330,250,250,330,460,560,740,1010],
  fielder_throw:['fielder.catch',760,700,0,160,200,280,40,700,700,700,700,760],      // 벤치의 몸짓 — 공 없이 글러브를 모으고 팔을 드는 그림
  fielder_dive:['fielder.sliding_catch',0,60,130,200,260,320,380,440,500,560,610,650],
  runner_slide:['runner.slide',0,41,83,124,166,207,250,290,330,380,420,440],
  fielder_toss:['fielder.throw'],fielder_catch:['fielder.catch'],catcher_tag:['catcher.throw_back'],catcher_block:['catcher.block'],
};
function dotPose(id,row,col){
  const dir=DIRS[row], n=typeof col==='number'?((col%12)+12)%12:0;
  if(id==='pitcher_idle'){                     // 세트 자세로 숨쉬기 · {ms} 를 주면 정면으로 편히 선 그림
    const key=(typeof col==='number'?'pitcher.anchor.':'pitcher.stand.')+dir, tl=DOT9.timeline(key);
    return tl?DOT9.clipFrame(key,n/12*tl.duration,true):null;
  }
  if(DOT_LOOP[id]){
    const key=(id==='catcher'&&!row?'catcher.anchor':DOT_LOOP[id])+'.'+dir, tl=DOT9.timeline(key);
    return tl?DOT9.clipFrame(key,n/12*tl.duration,true):null;
  }
  const list=DOT_ONCE[id], key=list&&list[0]+'.'+dir, tl=key&&DOT9.timeline(key); if(!tl)return null;
  let ms=col.ms;
  if(ms==null){ const j=clamp(Math.floor(col),0,11),a=list[1+j],b=list[Math.min(12,2+j)]; ms=Math.abs(b-a)>260?a:mix(a,b,col-j); }
  if(ms<tl.duration||!tl.tail)return DOT9.clipFrame(key,ms);
  return DOT9.tail(key,Math.min(ms-tl.duration,tl.tail.duration-1));
}
// 새 그림의 배율 · 바닥 — 머리~발 높이를 v266 과 같게(원화 92/116) 맞추고, 두 발 사이(pivot)와 앞발 바닥의 가운데를 바닥선에 놓는다
const DOT_FOOT=5, dotScale=(f,s)=>s*f.scale*116/92;
let cast={};   // 이번 장면의 선수 — {id: 카드(얼굴 · 등번호), pos: 포지션(우리 팀이 단 장비)}
const wornBy=(who,role)=>{ try{ return who.pos?GearUI.items(who.pos,role):null; }catch(e){ return null; } };
const dotImage=(f,red,who)=>DOT9.plain(f,red,who.id,red?null:{fit:DOT9.fit(),items:wornBy(who,f.dot[0])});
function dotPlayer(c,id,row,col,x,y,s,angle,lift,face,who){
  const red=id.endsWith('_red'), q=dotPose(red?id.slice(0,-4):id,row,col), f=q&&q.frame; if(!f)return false;
  const im=dotImage(f,red,who||cast[(red?'red_':'')+f.dot[0]]||{}), k=dotScale(f,s); if(!im)return false;
  c.save();
  c.translate(Math.round(x),Math.round(y));
  c.fillStyle='rgba(94,40,19,.38)';c.beginPath();
  c.ellipse(id.includes('slide')?((f.ink[0]+f.ink[2])/2-f.pivot[0])*k:0,-1,(id.includes('slide')?50:36)*s,8*s,0,0,2*Math.PI);c.fill();
  c.translate(0,-lift);
  c.rotate(angle);
  c.imageSmoothingEnabled=false;
  c.drawImage(im,-f.pivot[0]*k,-(f.pivot[1]+DOT_FOOT)*k,128*k,128*k);
  if(face&&!face.happy&&face.tear>0&&face.tear<1){          // 표정은 새 얼굴에 덧칠하지 않는다 — 머리 옆으로 땀방울만 흐른다
    const side=row>4?1:-1, dx=Math.round(((side>0?f.ink[2]-7:f.ink[0]+3)-f.pivot[0])*k), dy=Math.round((f.ink[1]+14+18*face.tear-f.pivot[1]-DOT_FOOT)*k), w=Math.round(k*1.4);
    c.fillStyle='#123a66';c.fillRect(dx-w,dy,w*4,w*4);c.fillRect(dx,dy-2*w,w*2,w*7);
    c.fillStyle='#7fdcff';c.fillRect(dx,dy,w*2,w*4);c.fillStyle='#e8fbff';c.fillRect(dx,dy+w,w,w);
  }
  c.restore();
  return true;
}
/* 그림 안의 자리(손에 든 공 · 글러브)를 화면 좌표로 — 공이 실제 손에서 나와 실제 글러브로 들어가게 */
function dotSpot(what,id,row,col,x,y,s,other){
  const q=DOT9.on&&dotPose(id,row,col), f=q&&q.frame, p=f&&DOT9.spot(f,what); if(!p)return other;
  const k=dotScale(f,s); return [x+(p.x-f.pivot[0])*k,y+(p.y-f.pivot[1]-DOT_FOOT)*k];
}
/* 이번 장면에 나올 선수 — 경기장에 선 선수와 두 팀 덱의 카드. 모르면 기본 얼굴 */
const onField=a=>{ try{ return a?c9RosterId(a):null; }catch(e){ return null; } };
function stealCast(runner,base){
  const F=(typeof SC!=='undefined'&&SC.fielders)||{}, P=['','1b','2b','3b'], man=(slot,pos)=>({id:onField(F[slot]),pos}), r=runner&&(runner._card||runner);
  return {pitcher:man('pitcher','P'),catcher:man('catcher','C'),fielder:man(P[base]||'1b',(P[base]||'1b').toUpperCase()),next:man(P[base+1]||'3b',(P[base+1]||'3b').toUpperCase()),red_runner:{id:r&&r.id}};
}
function benchCast(batDir){
  const R=(typeof G!=='undefined'&&G.battle&&G.battle.result)||{}, id=c=>typeof c==='string'?c:c&&c.id, order=['C','SS','CF','1B'], F=(typeof SC!=='undefined'&&SC.fielders)||{};
  const side=(d,dir)=>{                                      // [뒤, 헬멧, 옆, 맨 앞] + 벤치에서 뛰어나오는 넷
    const bats=((d&&d.batters)||[]).map((c,i)=>({id:id(c),pos:order[i]})), pen=((d&&d.bullpen)||[]).map(c=>({id:id(c),pos:'P'}));
    const up=dir===batDir?onField(SC.batter):onField(F.pitcher), lead=dir===batDir?bats.find(b=>b.id===up)||bats[0]||{}:{id:up||id(d&&d.pitcher),pos:'P'}, rest=bats.filter(b=>b!==lead).concat(pen,[{}, {}, {}, {}]);
    return {near:[rest[0],rest[1],rest[2],lead],run:[rest[2],rest[3],rest[0],rest[1]]};
  };
  return {blue:side(R.deck1,1),red:side(R.deck2,-1)};
}
const mate=(i,dir)=>{ const t=dir<0?cast.red:cast.blue; return t?t.near[i]:null; };
function field(c,zoom=1,cx=480,cy=300,dx=0,dy=0){
  c.save();
  c.translate(480+dx,300+dy);c.scale(zoom,zoom);
  c.translate(-clamp(cx,480/zoom,960-480/zoom),-clamp(cy,300/zoom,600-300/zoom));
  if(ok(IMG.field))c.drawImage(IMG.field,-12,-8,984,616);
  else{c.fillStyle='#3c7a2c';c.fillRect(-12,-8,984,616);}
}
function word(c,text,x,y,col='#fff',size=44){
  c.save();c.translate(x,y);c.transform(1,0,-.095,1,0,0);
  c.font=size+'px '+FD;c.textAlign='center';c.lineJoin='round';
  c.lineWidth=size*.185;c.strokeStyle='#06132b';c.strokeText(text,0,3);
  c.strokeText(text,0,0);c.fillStyle=col;c.fillText(text,0,0);c.restore();
}
function dust(c,x,y,t,dir,spread=1){
  if(t<0||t>.54)return;
  c.save();c.translate(x,y);c.scale(dir*spread,spread);
  for(let i=0;i<25;i++){
    const u=clamp((t-rnd(4*i)*.09)/(.28+rnd(3*i)*.16));
    if(!u||u>=1)continue;
    c.globalAlpha=(1-u)*.93;
    c.fillStyle=i%3===0?'#b4662e':(i%3===1?'#ffdf97':'#fff0bc');
    const r=(3+rnd(i)*10)*(1-u*.5);
    c.fillRect(Math.round(u*(55+140*rnd(8*i))-12),Math.round(-u*(1-u)*(60+240*rnd(9*i))),r*1.3,r);
  }
  c.restore();
}
function spark(c,x,y,age,big=false,col='#ffdd43'){
  if(age<0||age>.29||options.calm)return;
  const u=age/.29;c.save();c.translate(x,y);c.rotate(-.2);c.globalAlpha=1-u;
  const f=(big?1.8:1)*(.8+.3*u);
  c.scale(f,f);
  for(let i=0;i<11;i++){
    c.rotate(Math.PI*2/11);
    const r=20+u*85;
    poly(c,[r,0,r+25+rnd(i)*45,-3,r+2,8*(1-u)],i%3?col:'#fffde2');
  }
  if(u<.5)poly(c,[-26,0,-8,-8,0,-44,9,-7,33,0,7,6,0,45,-7,10],'#fffbd1');
  c.restore();
}
function bag(c,x,y,home=false){
  c.save();c.translate(x,y);
  if(home){
    poly(c,[-46,-10,46,-10,46,2,0,21,-46,2],'#6a422b');
    poly(c,[-42,-8,42,-8,42,0,0,17,-42,0],'#fff');
  }else{
    poly(c,[-49,7,-48,-5,-32,-19,35,-19,48,-5,49,7,41,11,-44,10],'#74442f');
    poly(c,[-45,-4,-31,-17,34,-17,45,-4,45,5,-45,5],'#fffdf4');
    c.fillStyle='#ddd4d6';c.fillRect(-44,-2,88,9);
    c.fillStyle='#c4a696';c.fillRect(-42,4,17,3);c.fillRect(29,2,11,3);
  }
  c.restore();
}
function pointer(c,x,y,col){
  poly(c,[x-22,y-17,x+22,y-17,x,y+8],'#081934');
  poly(c,[x-15,y-14,x+15,y-14,x,y+3],col);
}
function baseball(c,x,y,angle,r){
  if(!ok(IMG.ball))return;
  c.save();c.translate(x,y);c.rotate(angle);
  c.drawImage(IMG.ball,-r,-r,r*2,r*2);c.restore();
}
// Break up the scrum in depth order. Each player turns, takes a few steps, then plants.
function settle(c,i,dir,winner,x,y,s,post,reaction){
  const red=dir<0,off=red?'_red':'',helmet=i===1||(i===3&&dir===options.batDir);   // 헬멧 = 맞은 타자 쪽 선두(벤치 명세 위험 1)
  const lag=[.07,.12,.03,0][i],len=[.47,.55,.52,.41][i];
  const u=clamp((post-lag)/len),q=smooth(u);
  let to,ground,row,id,cell=0,angle=0;
  if(winner){
    to=[203,103,343,492][i];
    ground=[403,463,481,453][i];
    row=[red?2:6,red?7:1,red?5:3,red?2:6][i];
    id=helmet?'runner_idle':'fielder_throw';
    if(!helmet&&i===3)cell=1;
  }else{
    to=[732,1080,840,644][i];
    ground=[365,408,477,459][i];
    row=[red?1:7,red?2:6,red?5:3,red?7:1][i];
    id=helmet?DOT9.on?'runner_lead':'runner_idle':'fielder_field';   // v267: 진 쪽 헬멧은 무릎을 짚고 숙인다
  }
  const tx=(winner?dir:-dir)===1?to:960-to;
  const X=mix(x,tx,q),Y=mix(y,ground,q);
  const moving=u<.87&&Math.abs(tx-x)>25;
  if(moving){
    id=helmet?'runner_run':'fielder_run';
    row=tx>x?(ground<y-11?1:2):(ground<y-11?7:6);
    cell=(1+Math.abs(X-x)/14)%12;
    if(Math.abs(tx-x)>85)dust(c,X,Y,(post+lag)%.31,tx>x?-1:1,.46);
  }else if(winner){
    const nod=Math.sin(clamp((post-.365-lag-i*.015)/.29)*Math.PI);
    angle=(row<=3?1:-1)*(.028+nod*.057);
    if(i===2&&u<.97)cell=1;
  }else{
    const sink=smooth((post-lag-.87*len)/(.18+i*.028));
    if(!helmet)cell=(i===0?3:5)*sink;
    if(!DOT9.on)cell=Math.round(cell);   // v267: 새 도트는 사이 그림까지 이어서 주저앉는다
    angle=(row>4?-1:1)*sink*(helmet?.13:.052);
  }
  if(reaction>=0){
    reactionPlayer(c,i,dir,winner,X,Y,s,row,id,cell,angle,reaction);
    return;
  }
  player(c,id+off,row,cell,X,Y,s,angle,0,null,mate(i,dir));
  if(!winner&&i===3&&post>.56){
    const droop=ease((post-.56)/.23);
    c.save();c.globalAlpha=droop;
    for(let j=0;j<3;j++){
      const h=[17,26,13][j]*droop;
      const dx=X+dir*(48+j*10),dy=Y-111*s+4*j;
      c.fillStyle='#071931';c.fillRect(dx-4,dy-3,9,h+6);
      c.fillStyle='#99c7ff';c.fillRect(dx-1,dy,3,h);
    }
    c.restore();
  }
  if(winner&&!options.calm&&post>.43){
    for(const h of [-1,1]){
      const f=clamp((post-.43-i*.033-(h===1?.06:0))/.39);
      const r=Math.sin(Math.PI*f)*11;
      const a=X+h*s*34,b=Y-148-f*59;
      poly(c,[a-r,b,a-r*.2,b-r*.25,a,b-r*1.5,a+r*.2,b-r*.25,a+r,b,a+r*.2,b+r*.25,a,b+r*1.5,a-r*.2,b+r*.25],'#ffe354');
    }
  }
}
// The contact point follows the same normalized advantage as the HUD.
function benchField(g,t,post){
  const c=g.ctx,clock=Math.max(0,t)+post,phase=g.state;
  const intro=clamp(1+t/.88);
  const won=g.win,ending=phase==='finish'||phase==='result';
  const reaction=phase==='result'?Math.max(0,post-g.post):-1;
  const end=ending?smooth(post/.48):0;
  const hit=clock-g.lastTap,beat=1-clamp(hit/.17),pressure=beat*beat;
  const cx=480+g.pos*205, k=options.calm?0:1;
  const impact=ending?Math.max(0,1-post*4):pressure;
  const z=1+(.07*smooth(intro)+impact*.018-end*.043)*k;
  field(c,z,480+g.pos*37*(1-end),303,impact*4*k*Math.sin(hit*87),impact*3*k*Math.cos(hit*76));
  c.fillStyle='#fff1c96b';
  for(let i=0;i<12;i++)c.fillRect(476,358+i*19,8,13);
  const slots=[
    [372,1.52,156,.07,'fielder'],[418,1.64,298,.13,'runner'],
    [457,1.93,200,.08,'fielder'],[472,2.11,75,0,'leader']
  ];
  for(let i=0;i<slots.length;i++){
    for(const dir of [1,-1]){
      const [y,s,space,delay,role]=slots[i],red=dir===-1,bat=dir===options.batDir;   // bat = 맞은 타자 쪽(선두가 타자)
      const off=red?'_red':'',winSide=red?!won:won;
      const enter=ease((intro-delay)/(.84-delay));
      const cycle=Math.max(0,t)*(15+i*1.6)+(red?4:0)+i*3;
      const push=(red?-16:12)*(ending?0:pressure);
      const stride=Math.sin(cycle*.67);
      const close=role==='leader',crowded=Math.abs(g.pos)*space*.21;
      const distance=space-crowded+(1-enter)*(500-space+140*i)+stride*5-push;
      const x=cx-dir*distance;
      if(ending){
        settle(c,i,dir,winSide,x,y,s,post,reaction);
        if(close)dust(c,x,y,post,-dir,1.25);
        continue;
      }
      let row=red?6:2,cell=(Math.max(0,t+.98)*19+i*4+(red?3:0))%12;
      let id=(role==='runner'||(close&&bat))?'runner_run':'fielder_run';
      let lift=0,angle=0;
      if(enter>=.998&&DOT9.on){
        // v267: 새 도트 — 연타할 때마다 맨 앞이 두 팔을 뻗어 밀고(헬멧 쪽은 다리를 버틴다) 사이에는 제자리에서 달려든다. 옆 · 뒤는 팔을 들어 거든다
        const shove=1-clamp((hit-.05)/.13);
        if(close&&!bat){id=shove>.05?'fielder_catch':'fielder_run';cell=shove>.05?{ms:75-65*shove}:clock*20;}
        else if(close){id='runner_run';cell=shove>.05?4.6-shove:clock*20;}
        else if(i===1){row=red?5:3;id='runner_run';cell=cycle*1.15;}
        else{row=red?6:3;id='fielder_catch';cell={ms:85+85*Math.sin(cycle*(i===2?.6:.4))};}
        angle=close?dir*(.07+stride*.02+(red?-1:1)*pressure*.05):i===2?dir*(.05+stride*.03):0;
      }else if(enter>=.998){
        if(close){
          if(!bat){id='fielder_throw';cell=hit<.12?4:Math.sin(clock*13)>.3?3:2;}
          else{ id='runner_run';cell=hit<.14?1:(Math.sin(clock*11)>.1?9:4);}
          angle=dir*(.09+stride*.025+(red?-1:1)*pressure*.064);
        }else if(i===2){
          id='fielder_throw';row=red?5:3;cell=Math.sin(cycle*.6)>.16?6:2;
          angle=dir*(.07+stride*.04);
        }else if(i===0){
          row=red?5:3;id='fielder_throw';cell=Math.sin(cycle*.4)>.2?3:0;
        }else{
          row=red?5:3;cell=[2,3,4,5,7,8,9,10][Math.floor(cycle)%8];
        }
      }else if(i!==3)row=red?5:3;
      if(i>0)dust(c,x-dir*s*18,y,(t+1.4+i*.077)% .42,-dir,i===3?.69:.48);
      player(c,id+off,row,cell,x,y,s,angle,lift,null,mate(i,dir));
      if(close) {
        if(t<0&&intro>.5)word(c,'!',x-dir*22,y-s*117-3,'#ffde48',53);
        if(hit<.45)dust(c,x-dir*35,y,hit,-dir,.85);
      }
    }
  }
  if(t>=0&&!ending){
    spark(c,cx,339,hit);
    if(g.taps>=1&&g.taps%5===0&&hit<.26)
      word(c,'+',cx-8,292-110*hit,'#ffdc2a',47);
    if(hit<.15&&g.taps%3===0) spark(c,cx+28,301,hit+.06,false,'#f9f6d4');
  }
  if(ending)spark(c,cx,369,post,true);
  if(reaction>=0)victoryGlints(c,won,reaction);
  c.restore();
  if(phase==='live'){
    word(c,g.taps+' 연타',480,120,g.taps>=10?'#ffe35e':'#fff',68);
    const a=clock-g.burst;
    if(a<.71&&a>=0&&!options.calm) {
      const u=a/.71;
      baseball(c,clamp(480+g.pos*230+230*u,45,915),294-600*u*(1-u),u*10,15);
    }
  }
}

// ════════ reactions.js ════════
const showingReaction=g=>g.state==='result'&&!options.calm;
function animateResult(g,now){
  if(!showingReaction(g)||now-g.lastReaction<1000/25)return;
  g.lastReaction=now;
  const age=Math.max(0,now-g.resultAt)/1000*g.ts;
  if(g.bench)benchField(g,g.ended,g.post+age);
  else stealReaction(g.ctx,g,age);
}
function expression(c,red,cell,face){
  const {happy,closed,tear}=face;
  const head=happy?[[0,-1],[1,0],[1,1],[0,0],[2,0],[5,0]][cell]:[1,cell===3?15:cell===4?18:21];
  c.save();
  if(red){c.translate(128,0);c.scale(-1,1)}
  c.translate(...head);
  const rect=(color,x,y,w,h)=>{c.fillStyle=color;c.fillRect(x,y,w,h)};
  const skin='#fbcfa2',ink='#351423',blush=happy?'#fa9871':'#e5a781';
  if(closed){
    rect(skin,58,42,9,5);rect(skin,59,44,10,7);rect(skin,60,41,6,1);
    rect(skin,75,45,7,6);rect(skin,76,44,5,1);
    if(happy){
      rect(ink,59,46,2,3);rect(ink,60,45,3,2);rect(ink,62,44,4,2);
      rect(ink,65,45,2,2);rect(ink,66,46,2,2);
      rect(ink,75,47,2,2);rect(ink,76,46,2,2);rect(ink,77,45,3,2);rect(ink,79,46,2,2);
    }else{
      rect(ink,58,46,3,2);rect(ink,60,47,7,2);rect(ink,66,46,2,2);
      rect(ink,75,47,2,2);rect(ink,76,48,4,2);rect(ink,79,47,2,2);
      rect('#ab5e4b',61,49,4,1);
    }
  }
  rect(blush,58,52,6,2);rect(blush,78,52,3,1);
  rect(skin,66,55,10,3);
  if(happy){
    rect(ink,66,54,10,2);rect(ink,67,56,8,2);rect(ink,68,58,6,1);
    rect('#ffefdc',67,54,8,1);rect('#c43638',68,56,6,2);rect('#ff7e70',69,57,4,1);
  }else{
    rect(ink,68,56,6,1);rect(ink,67,57,2,1);rect(ink,73,57,2,1);
    if(tear>0&&tear<1){
      const dy=Math.round(tear*5);
      rect('#378bc4',59,49,4,2+dy);rect('#8aebff',60,49,2,2+dy);
      rect('#e1fbff',60,50+dy,2,2);
    }
  }
  c.restore();
}
function shine(c,x,y,r,col){
  if(r<.2)return;
  c.save();c.translate(x,y);c.scale(r,r);
  poly(c,[-1,0,-.23,-.22,0,-1.35,.23,-.22,1,0,.23,.22,0,1.35,-.23,.22],col);
  poly(c,[-.53,0,0,-.76,.53,0,0,.76],'#fffde9');c.restore();
}
function cheerRays(c,x,y,dir,u){
  if(u<=0||u>=1)return;
  c.save();c.translate(x,y);c.scale(dir,1);
  c.globalAlpha=Math.min(1,(1-u)*3);
  for(let j=-1;j<=1;j++){
    c.save();c.rotate(-.48+j*.53);c.translate(10+15*u,0);
    const L=(j===0?34:22)*Math.sin(u*Math.PI);
    poly(c,[0,0,L,-7,L+2,4],'#633410');
    poly(c,[0,-1,L,-5,L,2],j===0?'#fff8ab':'#ffcf27');
    c.restore();
  }
  c.restore();
}
// The two foreground teammates meet at the glove. The other two answer on offbeats.
function reactionPlayer(c,i,dir,won,x,y,s,row,id,cell,angle,age){
  const red=dir===-1,off=red?'_red':'',helmet=i===1||(i===3&&dir===options.batDir);
  if(!won&&i===1)return;
  const calm=options.calm;
  const a=calm?.39:age;
  const at=(offset,period)=>a<offset?-1:(a-offset)%period;
  const pulse=(time,start,len)=>Math.sin(Math.PI*clamp((time-start)/len));
  const arc=(time,start,len)=>{const p=clamp((time-start)/len);return 4*p*(1-p)};
  let lift=0,face=null;
  if(won){
    if(i===2){
      const t=at(0,3.34);
      const high=(t>.135&&t<.54)||(t>.79&&t<1.24)||(t>2.16&&t<2.53);
      const wind=t<.135||t>=.54&&t<=.79||t>=1.24&&t<1.36||t>2.04&&t<=2.16||t>=2.53&&t<2.66;
      cell=high?3:wind?2:1;
      if(t<.055)cell=0;
      if(DOT9.on){                                             // v267: 정면으로 돌아 글러브를 모았다가 두 팔을 번쩍 든다
        const on=(a,b)=>smooth((t-a)/.1)*(1-smooth((t-b)/.13)), up=Math.max(on(.08,.5),on(.74,1.2),on(2.1,2.5));
        id='fielder_catch';row=4;cell={ms:up>.05?190*up:720};
      }
      lift=calm?0:31*arc(t,.14,.385)+16*arc(t,2.17,.31);
      const meet=pulse(t,.755,.46);
      angle=dir*(.028-.056*arc(t,.14,.385)-.016*meet);
      x+=dir*6*meet;
      face={happy:true,closed:high||t>1.6&&t<1.71};
      if(!calm){
        const hit=t<1.7?t-.14:t-2.17;
        cheerRays(c,x-dir*83,y-lift-168,-dir,hit/.41);
        dust(c,x-42*dir,y,t-.52,-dir,.36);
        dust(c,x+32*dir,y,t-.52,dir,.29);
        shine(c,x+dir*76,y-208-lift,16*pulse(t,.16,.5),'#ffe55e');
      }
    }else if(i===3){
      const t=at(0,3.34),bump=pulse(t,.74,.5);
      const reply=pulse(t,1.3,.46)+pulse(t,1.93,.35);
      cell=helmet?Math.round(5*bump+3*reply):bump>.15?1:reply>.46?2:1;
      if(DOT9.on&&!helmet){id='fielder_catch';cell={ms:reply>.2?150*Math.min(1,reply*1.3):720-200*bump};}   // v267: 글러브를 맞대고 답한다
      angle=-dir*(.028-.022*bump-.044*reply);
      x-=dir*6*bump;
      lift=calm?0:16*arc(t,1.31,.345);
      if(DOT9.on&&helmet&&lift>5){id='runner_run';cell=4.5;}   // v267: 뛰어오르는 순간
      if(!calm){
        cheerRays(c,x+dir*40,y-211-lift,dir,(t-1.29)/.46);
      }
    }else if(i===0){
      const t=at(.46,2.43);
      const clap=pulse(t,0,.35)+pulse(t,.36,.35)+pulse(t,.89,.31);
      cell=clap>.77?2:clap>.22?1:0;
      if(DOT9.on){id='fielder_catch';cell={ms:800-250*clap};}   // v267: 글러브에 손뼉
      angle=-dir*(.028+.053*clap);
      if(!calm)shine(c,x-dir*26,y-69,12*Math.max(0,(clap-.72)/.28),'#ffcf23');
    }else{
      const t=at(.26,2.74);
      const jump=arc(t,.03,.32)+.77*arc(t,.47,.285);
      cell=DOT9.on?a*5:Math.floor(a*8)%12;
      if(!calm&&jump>.28){id='runner_run';cell=t>.43?10:4}
      lift=calm?0:37*jump;
      angle=dir*(.025-.082*jump+.05*pulse(t,.35,.11));
      if(!calm){
        dust(c,x-dir*20,y,t-.34,-dir,.34);
        dust(c,x-dir*20,y,t-.75,-dir,.25);
        cheerRays(c,x-dir*55,y-lift-146,-dir,(t-.13)/.49);
      }
    }
  }else if(i===0){
    const t=at(.29,3.68);
    if(t>=0){
      id='fielder_dive';cell=11;
      angle=-dir*(.03+.085*smooth(t/.58)-.05*pulse(t,1.53,1.36));
      if(!calm&&a<1)dust(c,x,y,t,dir,.31);
    }
  }else if(i===2){
    const t=at(0,3.61),sigh=pulse(t,1.17,1.3);
    cell=DOT9.on?5-2*sigh:sigh>.81?3:sigh>.22?4:5;
    const shiver=pulse(t,.34,.46)+pulse(t,2.6,.55);
    angle=dir*(.052+.046*smooth(t/.41)-.066*sigh+.024*shiver*Math.sin(38*t));
    face={happy:false,closed:t<1.49||t>2.14,tear:calm?0:((t+.09)%1.87)/1.15};
    if(!calm){
      const fall=clamp(((t+.09)%1.87-1.14)/.34);
      if(fall>0&&fall<1){
        const xx=x-dir*18,yy=y-91+80*fall*fall;
        c.fillStyle='#24609b';c.fillRect(xx-4,yy,9,12);
        c.fillStyle='#a3efff';c.fillRect(xx-2,yy,5,8);
      }
    }
  }else{
    const t=at(0,2.95),wince=pulse(t,.08,.95)+pulse(t,1.92,.56);
    cell=DOT9.on?(helmet?t*4:3+2*wince):helmet?Math.floor(t*6)%12:3+Math.round(2*wince);
    angle=dir*((helmet?.125:.052)+.056*wince+.018*wince*Math.sin(t*37));
    if(!calm){
      for(let j=0;j<3;j++){
        const u=clamp((t-.045*j)/1.54);
        if(u>=1)continue;
        c.save();c.globalAlpha=clamp((1-u)*4);
        const h=[19,32,15][j]*clamp(.68+u*1.2);
        const dx=x+dir*(40+j*13),dy=y-116*s+5*j+u*21;
        c.fillStyle='#071931';c.fillRect(dx-4,dy-3,9,h+6);
        c.fillStyle='#89ceff';c.fillRect(dx-1,dy,3,h);
        c.restore();
      }
    }
  }
  player(c,id+off,row,cell,x,y,s,angle,lift,face,mate(i,dir));
  if(won&&i===3&&!calm){
    const t=at(0,3.34),xg=x-dir*48;
    shine(c,xg,y-80,23*pulse(t,.826,.28),'#ffb32a');
    shine(c,xg+dir*17,y-105,10*pulse(t,.927,.32),'#ffe26a');
  }
}
function victoryGlints(c,won,age){
  if(options.calm)return;
  for(let i=0;i<13;i++){
    const t=(age-.07-rnd(i+11)*.55)%3.34;
    if(t<0||t>1.41)continue;
    const u=t/1.41;
    const x=54+354*rnd(i+47)+19*Math.sin(i+u*6);
    const y=193+47*rnd(i*7)-62*4*u*(1-u)+133*u;
    const r=10*Math.sin(Math.PI*u)**.6;
    shine(c,won?x:960-x,y,r*(i%3?.74:1.27),i%3?'#ffcd2f':'#fefdb4');
  }
}

// ════════ steal.js (stareDown 은 경기 안에서 쓰지 않는다) ════════
function stealTimes(g){
  if(g.timeout)return {release:Infinity,catch:Infinity,cut:.18,relay:Infinity,base:.61,receive:Infinity,tag:Infinity,end:.82};
  if(!g.win)return {release:.166,catch:.393,cut:.622,relay:.582,base:1.01,receive:1.103,tag:1.19,end:1.325};
  const caught=g.perfect?.34:.408;
  return {release:.166,catch:caught,cut:Infinity,relay:Infinity,base:Infinity,receive:Infinity,tag:caught+.143,end:caught+.407};
}
function fastball(c,age,duration,x0,y0,x1,y1,bend,bright=false){
  if(age<0||age>=duration)return;
  const u=age/duration,r=bright?17:14;
  const point=a=>[x0+(x1-x0)*a,y0+(y1-y0)*a-bend*4*a*(1-a)];
  const [x,y]=point(u);
  c.save();
  if(!options.calm){
    for(const [width,length,color] of [[r*.91,.34,'#1cbaff9c'],[r*.74,.285,'#fff8ad'],[r*.4,.24,'#fff']]){
      const path=[],a0=Math.max(0,u-length);
      for(const side of [1,-1]){
        for(let j=0;j<9;j++){
          const v=side===1?j/8:1-j/8,[px,py]=point(mix(a0,u,v));
          path.push(px,py+side*v*width);
        }
      }
      poly(c,path,color);
    }
    c.shadowBlur=14;c.shadowColor='#ffffff';
  }
  baseball(c,x,y,u*8,r);c.restore();
}
function rush(c,amount,dir){
  if(options.calm||amount<=0)return;
  c.save();c.globalAlpha=.76*clamp(amount);
  for(let i=0;i<28;i++){
    const side=i%2===0?1:-1,x=side===1?0:960;
    const y=104+rnd(32+i)*398;
    const len=(24+175*rnd(i+2))*amount*(dir===side?1:.55);
    poly(c,[x,y,x,y+2+rnd(i)*6,x+side*len,y+(295-y)*.1],i%3?'#fffc':'#a2eaffcc');
  }
  c.restore();
}
function stepDust(c,x,y,t,dir){
  if(t<0)return;
  const r=t%.135;
  dust(c,x+dir*(27+220*r),y,r*2.05,dir,.65);
}
function slideDirt(c,x,y,age,dir){
  dust(c,x+dir*47,y,age,dir,1.28);
  dust(c,x+dir*24,y-7,age-.057,dir,.88);
  if(age<0||age>.46)return;
  c.save();c.globalAlpha=clamp(1-age/.46)*.82;
  for(let i=0;i<15;i++){
    const v=clamp((age-rnd(i)*.06)/.36);
    const xx=x+dir*(29+v*(120+111*rnd(i*2)));
    const yy=y-9-v*(1-v)*(86+295*rnd(i*3));
    c.fillStyle=i%2?'#a45a24':'#fff1c2';
    c.fillRect(xx,yy,5+rnd(i)*9,4+rnd(i)*6);
  }
  c.restore();
}
function baseNote(c,x,y,label){
  word(c,label,x,y,'#fff',36);
}
// Plant, test a step, freeze when the pitcher reacts, pull back. Measured in field pixels.
function caution(t){
  const at=(a,d)=>smooth((t-a)/d);
  const inch=12*at(.02,.23)+10*at(.29,.17)-18*at(.57,.12)
    +17*at(1,.23)+9*at(1.27,.18)-8*at(1.56,.1)-16*at(1.74,.16)
    +21*at(2.09,.32)+11*at(2.5,.21)-26*at(2.78,.145)+17*at(3.24,.21)+10*at(3.52,.16);
  const fake=at(.36,.09)-at(.5,.1)+at(1.38,.11)-at(1.54,.09)+at(2.59,.095)-at(2.75,.09)+at(3.54,.15);
  const recoil=at(.54,.07)-at(.68,.18)+at(1.54,.08)-at(1.68,.2)+at(2.76,.07)-at(2.92,.17);
  return {inch,fake,recoil};
}
function leadField(g,t,x,lead,move){
  const c=g.ctx;
  const age=t+g.intro;
  field(c);
  const step=DOT9.on?Math.max(0,age)/.2%12:Math.floor(Math.max(0,age)/.15)%12;   // v267: 새 도트는 이어지는 숨쉬기
  const {fake,recoil}=move;
  player(c,'pitcher_idle',3,(step+3)%12,144,436,1.85,.053*recoil);
  player(c,'fielder_idle',5,(step+7)%12,797-7*fake,423,1.83,-.038*fake);
  bag(c,774,436);
  const length=774-x-74;
  c.fillStyle='#70442a88';c.fillRect(x+33,461,length,5);
  c.fillStyle='#fffbda';for(let j=0;j<length-3;j+=22)c.fillRect(x+33+j,460,14,4);
  const crouch=fake>.54;
  player(c,crouch?'runner_run_red':DOT9.on?'runner_lead_red':'runner_idle_red',5,crouch?(t>1.1&&t<2?6:0):step,x,451,1.67,   // v267: 새 도트에는 리드 자세가 있다
    -.018-.024*fake+.09*recoil,2*recoil);
  if(!options.calm)for(const at of [.57,1.56,2.78])dust(c,x-35,448,t-at,-1,.25);
  if(g.state==='live'){
    pointer(c,x-6-15*fake,(DOT9.on?236:248)+Math.sin(t*7)*4+14*fake,'#ff626e');
    baseNote(c,774,493,options.base+'루');
    word(c,'리드 '+(1.8+lead*2.2+move.inch*.012).toFixed(1)+' m',480,116,'#fff',54);
  }
  c.restore();
}
function pickoffShot(g,startX,s,times){
  const c=g.ctx,hold=options.calm,win=g.win;
  const contact=s-times.tag;
  const zoomUp=win?smooth((s-.115)/.365):0;
  const jolt=hold?0:1-clamp(Math.abs(contact-.035)/.085);
  const zoom=hold?1:1+zoomUp*.60+jolt*.033;
  field(c,zoom,480+zoomUp*144,300+zoomUp*56,5*jolt*Math.sin(s*110),2*jolt*Math.cos(s*91));
  const pitchSeq=[0,2,4,5,6,7,8,9,10,11];
  let frame=g.timeout?0:pitchSeq[clamp(Math.floor(s*6/times.release),0,9)];
  // v267: 새 도트 — 릴리스(600 ms) 그림이 공이 떠나는 순간에 오고, 그 뒤는 제 속도로 마무리한다
  const dot=DOT9.on, pitchAt=g.timeout?{ms:0}:{ms:s<times.release?600*s/times.release:600+1000*(s-times.release)};
  const reachUp=1.7*smooth((s-times.release)/(times.catch-times.release));   // 공이 오는 동안 글러브를 앞으로 든다(시간 초과면 그대로)
  player(c,'pitcher_pitch',3,dot?pitchAt:frame,144,436,1.85);
  if(!g.timeout)dust(c,103,435,s-.09,-1,.72);
  const tagProgress=smooth((s-times.catch)/.143);
  if(win){
    const reach=tagProgress;
    player(c,'fielder_field',5,dot?reachUp+(4-reachUp)*reach:Math.round(4*reach),797-92*reach,423+4*reach,1.83);
  }else{
    const transfer=g.timeout?0:clamp((s-times.catch)/(times.relay-times.catch));
    const sequence=[0,1,2,3,4,5,6,7];
    const f=g.timeout||s<times.catch?0:sequence[Math.min(7,Math.floor(transfer*6+Math.max(0,s-times.relay)*26))];
    if(!dot)player(c,'fielder_throw',5,f,797,423,1.83);
    else if(g.timeout||s<times.catch)player(c,'fielder_field',5,g.timeout?0:reachUp,797,423,1.83);
    else player(c,'fielder_toss',5,{ms:s<times.relay?352*(s-times.catch)/(times.relay-times.catch):352+1000*(s-times.relay)},797,423,1.83);   // 중계 송구
  }
  bag(c,774,436);
  if(win){
    const progress=clamp((s-.035)/(times.tag-.035));
    const u=progress+progress*progress*(1-progress)*.75;
    const x=mix(startX,610,u);
    const slideAge=s-(times.tag-(dot?.17:.251));   // v267: 새 슬라이딩은 첫 그림부터 누워 있어 조금 늦게 시작한다
    if(slideAge<0){
      player(c,'runner_run_red',3,dot?s*31:Math.floor(s*31)%12,x,451,1.7);
      stepDust(c,x,450,s,-1);
    }else{
      const cell=dot?{ms:Math.min(420,1000*slideAge)}:Math.min(9,Math.floor(slideAge*31));
      player(c,'runner_slide_red',2,cell,x,451,1.8);
      slideDirt(c,x,450,slideAge-.03,-1);
    }
    if(contact>0)spark(c,...dotSpot('glove','fielder_field',5,4,705,427,1.83,[704,405]),contact,true,g.perfect?'#fff066':'#b8faff');
    if(contact>.055&&contact<.255)word(c,'태그!',616,245,'#ffe153',41);
  }else{
    const drive=clamp(s/.622);
    const x=mix(startX,263,drive*(.68+.32*drive));
    player(c,'runner_run_red',5,dot?(g.ended+s)*24:Math.floor((g.ended+s)*24)%12,x,451,1.67,dot?0:.035);
    stepDust(c,x,447,s,1);
  }
  if(!g.timeout){
    // v267: 새 도트는 실제 손 · 글러브 자리에서 공이 오간다(옛 그림이면 뒤의 고정 자리)
    const hand=dotSpot('ball','pitcher_pitch',3,{ms:600},144,436,1.85,[211,307]), mitt=dotSpot('glove','fielder_field',5,1.7,797,423,1.83,[751,363]);
    fastball(c,s-times.release,times.catch-times.release,...hand,...mitt,54,true);
    if(!win){
      spark(c,...mitt,s-times.catch,false,'#aefaff');
      fastball(c,s-times.relay,.195,...dotSpot('ball','fielder_toss',5,{ms:340},797,423,1.83,[721,300]),21,242,53);
    }
  }
  c.restore();
  const inFlight=clamp((s-.1)/.09)*clamp((times.catch+.061-s)/.096);
  rush(c,g.timeout?.42:inFlight,win?1:-1);
}
// Cut on the relay. The destination defender, glove and bag share a single local camera.
function nextBagShot(g,s,times){
  const c=g.ctx,dt=s-times.cut,home=options.base===3;
  const touch=s-times.base,late=s-times.receive;
  const close=smooth(dt/.295),k=options.calm?0:1;
  const punch=k*(1-clamp(Math.abs(touch-.03)/.093));
  const z=1.16+k*(.27*close+.029*punch);
  field(c,z,477-34*close*k,322+8*close*k,punch*4*Math.sin(dt*125),punch*2*Math.cos(dt*119));
  const bagX=371,bagY=440;
  const reach=g.timeout?0:smooth(late/.087);
  const dot=DOT9.on, ready=g.timeout?0:1.7*smooth((s-times.receive+.232)/.232);   // v267: 공이 오는 동안 글러브를 든다
  if(home){
    if(dot)player(c,'catcher_tag',3,{ms:1310-520*reach},312+32*reach,432+6*reach,1.98);   // 미트를 뻗고 기다리다 땅으로 내려 태그
    else player(c,'catcher',3,0,312+32*reach,432+6*reach,1.98,.22*reach);
  }else{
    player(c,'fielder_field',3,dot?ready+(4-ready)*reach:Math.round(4*reach),316+70*reach,426+7*reach,1.96,0,0,null,cast.next);
  }
  bag(c,bagX,bagY,home);
  const u=clamp(dt/(times.base-times.cut)),brake=.49;
  const progress=u<brake?u*1.14:brake*1.14+(1-brake*1.14)*(1-Math.pow((1-u)/(1-brake),1.34));
  const rx=mix(863,509,progress)-16*ease(touch/.115);
  const age=touch+(dot?.16:.236);   // v267
  if(age<0){
    player(c,'runner_run_red',5,dot?dt*28+3:Math.floor(dt*28+3)%12,rx,451,1.86);
    stepDust(c,rx,449,dt,1);
  }else{
    const pose=dot?{ms:Math.min(420,1000*age)}:Math.min(11,Math.floor(age*32));
    player(c,'runner_slide_red',6,pose,rx,451,1.91);
    slideDirt(c,rx,451,age-.03,1);
  }
  if(!g.timeout) {
    const mitt=home?dotSpot('glove','catcher_tag',3,{ms:1310},312,432,1.98,[369,368]):dotSpot('glove','fielder_field',3,1.7,316,426,1.96,[367,364]);
    fastball(c,s-times.receive+.232,.232,930,198,...mitt,38);
    if(late>0)spark(c,...(dot?mitt:[367,364]),late,false,'#b3efff');
  }
  spark(c,410,426,touch,false,'#fff9c4');
  baseNote(c,bagX,481,home?'홈':(options.base+1)+'루');
  c.restore();
  rush(c,.87*clamp(1-dt/.38),-1);
}
function stealField(g,t,post){
  if(g.state==='result'){stealReaction(g.ctx,g,0);return}
  const lead=.55-options.level*.14;
  const move=caution(t),x=583-178*lead-move.inch;
  if(g.state!=='finish'&&g.state!=='result'){leadField(g,t,x,lead,move);return}
  const times=stealTimes(g);
  if(post<times.cut)pickoffShot(g,x,post,times);
  else nextBagShot(g,post,times);
}

// ════════ steal-reactions.js ════════
function fieldReaction(c,age,out,home,x,y,scale){
  const a=options.calm?.7:age;
  const beat=(u,at,d)=>Math.sin(Math.PI*clamp((u-at)/d));
  if(out){
    const t=a%2.84,pump=beat(t,.3,.58)+beat(t,1.32,.37);
    const lift=smooth((a-.05)/.28);
    const fist=t>.32&&t<.83||t>1.32&&t<1.66||t>2.5;
    if(lift<.95){
      player(c,'fielder_field',5,DOT9.on?4-2.3*lift:Math.round(4*(1-lift)),x,y,scale);
    }else{
      const up=DOT9.on?Math.max(...[[.3,.86],[1.3,1.7],[2.48,2.8]].map(([a,b])=>smooth((t-a)/.12)*(1-smooth((t-b)/.12)))):0;
      if(DOT9.on)player(c,'fielder_catch',lift<1&&a<.4?5:4,{ms:660-370*up},x,y,scale,0,calmLift(9*pump));   // v267: 정면으로 돌아 주먹을 번쩍 든다
      else player(c,'fielder_throw',5,fist?5:1,x,y,scale,.012+.053*pump,0,
        {happy:true,closed:fist,gloveUp:fist});
      if(!options.calm){
        cheerRays(c,x+80,y-166,1,(t-(t<1?.31:1.31))/.39);
        shine(c,x+55,y-196,12*pump,'#ffe348');
        shine(c,x-75,y-154,11*beat(t,.51,.58),'#ffefa4');
      }
    }
    return;
  }
  const t=a%3.43,sigh=beat(t,1.55,1.32);
  const sink=smooth((a-.075)/.38);
  const tremble=.019*beat(t,.51,.51)*Math.sin(t*35);
  if(home){
    const turn=a<.12?3:a<.205?2:a<.29?1:0;
    if(DOT9.on)player(c,turn?'catcher':'catcher_block',turn,turn?0:{ms:60+320*smooth((a-.29)/.3)-170*sigh},x,y,scale,tremble);   // v267: 돌아서서 무릎을 꿇는다
    else player(c,'catcher',turn,0,x,y,scale,turn?.22*(1-sink):-.071*sink+.07*sigh+tremble);
  }else{
    const cell=DOT9.on?4+sink-1.6*sigh:Math.round(4+sink-2*sigh);
    player(c,'fielder_field',DOT9.on&&a>=.1?a<.18?4:5:3,cell,DOT9.on?x-16*sink:x,y,scale,DOT9.on?tremble:sink*(.101-.071*sigh)+tremble,0,   // v267: 일어서는 주자에게서 고개를 돌린다(서로 겹치지 않는다)
      a>.16?{happy:false,closed:t<1.9||t>2.54,tear:options.calm?0:(t-.33)/1.13}:null,cast.next);
  }
  if(!options.calm)gloom(c,DOT9.on&&!home?x-110:x-54,y-(home?212:DOT9.on?199:185),-1,t);
}
function gloom(c,x,y,d,t){
  for(let j=0;j<3;j++){
    const u=(t-.2-j*.055)/1.2;
    if(u<=0||u>=1)continue;
    c.save();c.globalAlpha=clamp((1-u)*3);
    const h=[18,30,13][j]*ease(u/.2),xx=x+d*11*j,yy=y+u*21+j*5;
    c.fillStyle='#061638';c.fillRect(xx-2,yy-3,8,h+6);
    c.fillStyle='#85caff';c.fillRect(xx,yy,4,h);c.restore();
  }
}
const calmLift=n=>options.calm?0:n;
/* v267: 새 도트의 주자 — 아웃이면 앉은 채 고개를 떨구고, 세이프면 일어나 베이스 위에서 뛰며 좋아한다(얼굴 · 팔은 덧그리지 않는다) */
function dotRunnerReaction(c,a,safe,x,y,s){
  const age=options.calm?.65:a, t=age%3.12, beat=(at,d)=>Math.sin(Math.PI*clamp((t-at)/d)), up=smooth((age-.06)/.42);
  if(!safe){
    player(c,'runner_slide_red',2,{ms:430+140*up-70*beat(1.65,1.12)},x,y,s,0,0,age>.4?{happy:false,tear:options.calm?0:(t-.45)/1.1}:null);
    if(!options.calm)gloom(c,x-71,y-190,-1,t);
    return;
  }
  // 일어나는 그림은 발이 있던 자리에 선다 — 서 있는 그림(두 발 가운데가 기준)으로 바뀔 때 몸이 튀지 않게 그 차이만큼 옮긴다
  const mid=q=>(q.frame.ink[0]+q.frame.ink[2])/2-q.frame.pivot[0], k=dotScale(dotPose('runner_idle',5,0).frame,s), rise=(age-.04)/.6;
  const shift=24*smooth(rise), foot=(mid(dotPose('runner_slide',6,{ms:1170}))-mid(dotPose('runner_idle',5,0)))*k;
  if(rise<1){ player(c,'runner_slide_red',6,{ms:430+750*Math.max(0,rise)},x+shift,y,s); return; }
  const v=age-.64, j=v%3.12, hop=(at,d)=>{const p=clamp((j-at)/d);return 4*p*(1-p)}, high=Math.max(hop(.1,.36),.8*hop(.52,.33),.7*hop(1.9,.33)), X=x+shift+foot, lift=calmLift(44*high);
  player(c,!options.calm&&high>.22?'runner_run_red':'runner_idle_red',v<.08?5:4,high>.22?(j>.5&&j<1.2?10.5:4.5):v*4.4,X,y,s,0,lift);
  if(options.calm)return;
  dust(c,X-26,y,j-.46,-1,.34);dust(c,X+26,y,j-.46,1,.34);
  shine(c,X+70,y-190-lift,15*high,'#ffdb42');shine(c,X-68,y-160-lift,11*hop(.3,.5),'#fff9ac');
  cheerRays(c,X+62,y-214-lift,1,(j-(j<.5?.12:j<1.4?.54:1.92))/.43);
}
function runnerReaction(c,a,safe,x,y,s){
  if(DOT9.on){dotRunnerReaction(c,a,safe,x,y,s);return;}   // v267
  const img=sheet('runner_slide_red'), col=safe?11:9,row=safe?6:2;
  const age=options.calm?.65:a, t=age%3.12;
  const wave=(at,d)=>Math.sin(Math.PI*clamp((t-at)/d));
  const up=smooth((age-.06)/.34),pump=wave(.21,.51)+.9*wave(.87,.44)+.64*wave(2.07,.4);
  const nod=safe?.08*pump:-.155*up+.09*wave(1.65,1.12)+.02*wave(.62,.6)*Math.sin(28*t);
  c.save();c.translate(Math.round(x),Math.round(y));c.imageSmoothingEnabled=false;
  c.fillStyle='rgba(94,40,19,.38)';c.beginPath();c.ellipse(0,-1,54*s,6*s,0,0,Math.PI*2);c.fill();
  c.scale(safe?s:-s,s);c.translate(-64,-122);
  const cel=()=>{
    if(!img)return;
    c.save();if(!safe){c.translate(128,0);c.scale(-1,1)}
    c.drawImage(img,col*128,row*128,128,128,0,0,128,128);c.restore();
  };
  const clip=points=>{
    c.beginPath();for(let j=0;j<points.length;j+=2)c.lineTo(points[j],points[j+1]);c.closePath();c.clip();
  };
  c.save();clip([0,94,44,94,51,92,57,92,60,86,75,84,85,84,89,87,128,87,128,128,0,128]);cel();c.restore();
  poly(c,[58,89,61,83,78,81,86,88,74,92,63,91],'#fff9f2');
  poly(c,[64,81,81,78,80,88,72,89],'#de865e');
  const elbow=[45+2*up,86+(safe?3-2*pump:5)*up];
  const hand=safe?[33+15*up,86-(6+6*pump)*up]:[35+7*up,86+10*up];
  c.save();c.lineCap='round';c.lineJoin='round';
  for(const [color,w] of [['#210e1c',12],['#f9c99a',8]]){
    c.strokeStyle=color;c.lineWidth=w;c.beginPath();c.moveTo(61,87);
    c.lineTo(...elbow);c.lineTo(...hand);c.stroke();
  }
  c.strokeStyle='#dc8255';c.lineWidth=1.8;c.beginPath();c.moveTo(56,90);c.lineTo(elbow[0],elbow[1]+3);c.stroke();
  c.save();c.translate(...hand);c.rotate(Math.atan2(elbow[1]-hand[1],elbow[0]-hand[0]));
  c.fillStyle='#b6072d';c.fillRect(6,-4,4,8);c.fillStyle='#fff0e6';c.fillRect(7,-4,1,8);
  c.restore();c.translate(...hand);c.rotate(safe?up*.35:0);
  poly(c,[-6,-3,-2,-7,4,-7,8,-2,6,5,1,7,-6,4],'#270f1d');
  poly(c,[-4,-2,-1,-5,3,-5,6,-1,4,4,0,5,-4,3],'#ffd4a3');
  c.fillStyle='#db8557';c.fillRect(-3,1,5,2);c.fillRect(-4,-2,2,1);c.fillRect(2,-1,2,3);c.restore();
  c.save();c.translate(76,84);c.rotate(nod);c.translate(-76,-84);
  c.save();clip([40,0,128,0,128,85,89,87,81,82,69,87,61,85,54,79,40,76]);cel();c.restore();
  if(age>.17){
    const rect=(color,xx,yy,w,h)=>{c.fillStyle=color;c.fillRect(xx,yy,w,h)};
    const ink='#260f1c',skin='#fccfa3';
    if(!safe)c.translate(1,2);
    const closed=safe?pump>.13||t>1.84&&t<1.97:t<1.97||t>2.53;
    if(closed){
      rect(skin,61,64,7,9);rect(skin,62,63,5,2);rect(skin,63,65,6,5);
      if(safe){
        rect(ink,61,68,2,3);rect(ink,62,67,5,2);rect(ink,66,68,2,3);
      }else{
        rect(ink,61,69,6,2);rect(ink,66,68,2,2);
        rect('#52c2f6',64,71,3,2+Math.round(4*wave(.33,1.04)));
        rect('#ddffff',64,72,1,2);
      }
    }
    rect(skin,60,77,5,3);rect('#fa9b70',67,74,4,2);
    if(safe){
      rect(ink,60,76,7,3);rect(ink,61,79,5,2);rect('#fff',61,76,5,1);
      rect('#ed5750',62,79,3,1);
    }else{
      rect(ink,60,78,5,1);rect(ink,64,79,2,1);
    }
  }
  c.restore();c.restore();
  if(!options.calm){
    if(safe){
      shine(c,x+64,y-159,15*pump,'#ffdb42');
      shine(c,x-61,y-128,11*wave(.36,.56),'#fff9ac');
      cheerRays(c,x+78,y-130,1,(t-(t<.84?.25:t<2?.88:2.05))/.43);
    }else gloom(c,x-71,y-168,-1,t);
  }
}
function stealReaction(c,g,age){
  const out=g.win,home=options.base===3;
  if(out){
    field(c,options.calm?1:1.6,624,356);
    player(c,'pitcher_pitch',3,DOT9.on?{ms:600+1000*(stealTimes(g).end-stealTimes(g).release+age)}:11,144,436,1.85);
    fieldReaction(c,age,true,false,705,427,1.83);
    bag(c,774,436);
    runnerReaction(c,age,false,610,451,1.8);
  }else{
    const normal=!options.calm;
    field(c,normal?1.43:1.16,normal?443:477,normal?330:322);
    const reach=g.timeout?0:1;
    const x=home?312+32*reach:316+70*reach;
    const y=home?432+6*reach:426+7*reach;
    if(g.timeout&&!home&&age<.22&&!options.calm){
      player(c,'fielder_field',3,DOT9.on?4*smooth(age/.22):Math.round(4*smooth(age/.22)),x,y,1.96,0,0,null,cast.next);
    }else fieldReaction(c,age,false,home,x,y,home?1.98:1.96);
    bag(c,371,440,home);
    runnerReaction(c,age,true,493,451,1.91);
    baseNote(c,371,481,home?'홈':target());
  }
  c.restore();
}

// ════════ broadcast.js — fieldLabel · film (경기장 그림 drawPark 는 실제 경기장이 맡는다) ════════
function fieldLabel(c,name,x,y,size,fill='#04172ac9',text='#ffffff'){
  c.save();c.font='700 '+size+'px '+FB;c.textAlign='center';c.textBaseline='middle';
  const w=c.measureText(name).width+size*.85,h=size*1.42;
  c.fillStyle=fill;c.beginPath();
  if(c.roundRect)c.roundRect(x-w/2,y-h/2,w,h,size*.38);else c.rect(x-w/2,y-h/2,w,h);
  c.fill();
  c.fillStyle=text;c.fillText(name,x,y-size*.06);c.restore();
}
// 대치 컷 원화(bench-clearing · steal-attempt)는 고정 그림이다 — 벤치는 '파랑 투수 vs 빨강 헬멧 타자'라 우리 타자가 맞아도 그대로다.
//   역할을 바꾸려면 새 원화가 필요하다(사용자 확인 사항). 패널 그림(settle · benchField · reactionPlayer)은 options.batDir 를 따른다.
function film(c,W,H,m,t){
  const bench=m.n===0, calm=options.calm, art=bench?IMG.bench:IMG.steal;
  const gold=bench?'#ffd437':'#50eeff';
  const unit=Math.min(W/960,H/560);
  const pulse=calm?0:1-clamp(Math.abs(t-1.16)/.14);
  const enter=clamp(t/.16);
  const panelH=Math.min(W*(bench?.51:H>W?.545:.405),H*.68);
  const cy=H*.468,top=cy-panelH/2,bot=top+panelH;
  const bands=smooth(t/.29)*.084*H;
  c.save();
  c.fillStyle='rgba(1,10,27,'+(.80*enter)+')';c.fillRect(0,0,W,H);
  c.fillStyle='#010611';c.fillRect(0,0,W,bands);c.fillRect(0,H-bands,W,bands);
  const eyes=bench?[[693,403],[957,409]]:[[531,369],[1336,427]];
  const mid=W*.5, slant=panelH*.175;
  const full=bench&&(t>1.09);
  for(const right of [false,true]){
    const a=clamp((t-(right?.31:0))/.25);
    if(!a)continue;
    const enter=calm?1:ease(a),edge=right?W:0;
    const x1=mix(edge,mid+slant,enter),x2=mix(edge,mid-slant,enter);
    const color=right?'#ff4362':'#2db4ff';
    c.save();
    c.beginPath();c.moveTo(edge,top);c.lineTo(x1,top);c.lineTo(x2,bot);c.lineTo(edge,bot);c.closePath();c.clip();
    if(calm)c.globalAlpha=a;
    c.fillStyle=right?'#9d152e':'#12409a';c.fillRect(0,top,W,panelH);
    const [sx,sy]=eyes[+right];
    const zoom=(bench?W/450:W/(H>W?474:553))*(calm?1:1.02+.065*clamp(t));
    const px=right?W*.73:W*.27;
    c.imageSmoothingEnabled=false;
    if(ok(art)){
      if(!full){
        c.drawImage(art,px-sx*zoom,cy-sy*zoom,art.width*zoom,art.height*zoom);
      }else{
        const scale=Math.max(W/1410,panelH/790)*(calm?1:1+.066*(1-ease((t-1.09)/.39)));
        c.drawImage(art,mid-836*scale,cy-469*scale,art.width*scale,art.height*scale);
      }
    }
    const grad=c.createLinearGradient(edge,0,mid,0);
    grad.addColorStop(0,right?'#760824aa':'#032e78aa');grad.addColorStop(.37,'#0000');
    grad.addColorStop(.79,'#0000');grad.addColorStop(1,full?'#0000':'#03091f8a');
    c.fillStyle=grad;c.fillRect(0,top,W,panelH);
    c.restore();
    c.save();c.translate(0,top);
    const line=unit*5;
    poly(c,[edge,0,x1,0,x1,line,edge,line],color);
    poly(c,[edge,panelH,x2,panelH,x2,panelH-line,edge,panelH-line],color);
    if(!full){
      const d=right?1:-1;
      poly(c,[x1,0,x2,panelH,x2+d*unit*11,panelH,x1+d*unit*11,0],'#061327');
      poly(c,[x1,0,x2,panelH,x2+d*unit*4,panelH,x1+d*unit*4,0],'#fff');
    }
    c.restore();
  }
  if(!calm){
    const u=clamp((t-.53)/.34);
    const sx=mix(mid+slant,mid-slant,u),sy=mix(top,bot,u);
    c.save();c.translate(sx,sy);c.scale(unit,unit);
    spark(c,0,0,t-.54,true);c.restore();
    if(t>.51){
      c.save();c.translate(0,top);c.scale(W/960,panelH/600);
      rush(c,.81*(1-clamp((t-.51)/.83))+.3*pulse,1);c.restore();
    }
  }
  if(t>.62){
    const a=calm?1:ease((t-.62)/.22);
    const bandY=top-7*unit;
    const bandScale=unit*(H>W?1.16:1);
    c.save();c.translate(mid,bandY);c.scale(bandScale,bandScale);c.globalAlpha=a;c.transform(1,0,-.19,1,0,0);
    const w=bench?206:188;
    poly(c,[-w,-50,w,-50,w,0,-w,0],'#071326');
    c.fillStyle=gold;c.fillRect(-w-9,-50,8,50);c.fillRect(w+1,-50,8,50);
    c.font='700 27px '+FB;c.fillStyle='#fff';c.textAlign='center';
    c.fillText(bench?'사구 발생  ·  양 팀 대치':options.base+'루 주자  ·  '+target()+' 노린다',0,-15);c.restore();
  }
  if(t>1.09){
    const k=calm?1:ease((t-1.09)/.22);
    const y=bot-12*unit;
    c.save();c.translate(mid,y);c.scale(unit,unit);c.globalAlpha=k;
    c.rotate(-.047);c.translate((1-k)*170,0);
    const w=bench?370:300;
    poly(c,[-w-81,40,-w+19,-50,w+90,-62,w-4,34],'#020e25ed');
    poly(c,[-w-44,44,w+3,35,w-20,49,-w-122,49],gold);
    word(c,bench?'벤치클리어링!':'도루 저지!',0,21,gold,104+14*(1-k));
    c.restore();
  }
  if(t>1.39){
    const u=clamp((t-1.39)/.19);
    c.globalAlpha=u;const size=clamp(28*unit,13,H*.05);
    const y=Math.min(H*.94,bot+size*3.65);
    fieldLabel(c,bench?'4초 동안 연타해 상대를 밀어내세요':'하늘색 구간에 맞춰 한 번만 누르세요',mid,y,size,'#020916ca');
  }
  if(pulse){c.fillStyle='rgba(255,252,215,'+.39*pulse+')';c.fillRect(0,0,W,H)}
  c.restore();
}

// ════════ game.js — 패널 상태 기계(경기 모드) ════════
const target=()=>options.base===3?'홈':(options.base+1)+'루';
const contextText=()=>options.base+'루 → '+target()+' 도루 시도';
const setText=(el,value)=>{if(el&&el.textContent!==value)el.textContent=value;};
const setHTML=(el,value)=>{if(el&&el._text!==value){el.innerHTML=value;el._text=value}};
const icon=(el,name)=>{if(el&&el.getAttribute('href')!=='#c9mg-'+name)el.setAttribute('href','#c9mg-'+name);};
const rateNow=()=>clamp(typeof gameSpeed==='number'?gameSpeed:1,1,2);   // 연출 배속(바닥 = 1배 시간의 절반)
function sfx(key){ try{ if(typeof gameSfx==='function') gameSfx(key); }catch(e){} }
function phase(g,name){
  if(g.state===name)return;
  g.state=name;g.el.dataset.state=name;
}
function resetGame(g){
  const arm=g.arm,speed=g.spd,adv=g.adv,gap=arm-speed;
  Object.assign(g,{
    duration:g.bench?4:3.8,intro:g.bench?.88:.78,taps:0,tapWin:[],lastTap:-8,burst:-8,
    win:false,perfect:false,timeout:false,ended:0,post:0,elapsed:0,releaseLock:0,delta:0,
    pos:clamp(adv*.003,-.15,.15),ai:.29*(1-clamp(adv/120,-.6,.6)),
    zone:clamp(.27+gap*.0035,.14,.42),rate:.78*clamp(1.02-gap*.009,.55,1.7),
    mark:.16,cursorT:0,auto:false,caught:false,touched:false,relayed:false
  });
  phase(g,'idle');
  g.el.style.setProperty('--zone',(g.zone*100)+'%');
  g.stamp.classList.remove('lost');g.el.classList.remove('dim');
  g.btn.classList.remove('down');g.flash.style.opacity='0';g.speed.style.opacity='0';
  g.left.innerHTML=g.bench?'<svg><use href="#c9mg-cap"/></svg>우리 팀':'송구 <b>'+arm+'</b>';
  g.right.innerHTML=g.bench?'상대 팀<svg><use href="#c9mg-cap"/></svg>':'주력 <b>'+speed+'</b>';
  icon(g.tagIcon,g.bench?'bolt':'cross');
}
function begin(g,automatic,now){
  resetGame(g);
  g.start=now;g.auto=automatic;g.ts=rateNow();
  if(!g.bench)g.mark=0;
  phase(g,'intro');frame(g,-g.intro);
}
function end(g,t,win,timeout=false){
  if(g.auto&&typeof g.autoRes==='boolean')win=g.autoRes;   // 자동 진행 — 미리 정한 결과 그대로(훑기 모습과 어긋나도 판정은 바뀌지 않는다)
  g.ended=t;g.win=win;g.timeout=timeout;
  g.endAt=g.liveAt+t*1000;g.ts=rateNow();
  phase(g,'finish');
  if(g.onDecide)g.onDecide(g);
}
function pushBack(g,to){
  const dt=to-g.elapsed;
  if(dt<=0)return;
  const fall=(g.pos+1)/g.ai;
  if(fall<=dt){g.pos=-1;end(g,g.elapsed+fall,false);return}
  g.pos=clamp(g.pos-dt*g.ai,-1,1);
  g.elapsed=to;
}
function tap(g,t){
  if(g.state!=='live')return;
  g.taps++;g.tapWin=g.tapWin.filter(x=>t-x<1);g.tapWin.push(t);
  sfx('tap');
  const rate=g.tapWin.length;
  g.pos=clamp(g.pos+.10*(rate<=8?1:Math.max(.4,8/rate)),-1,1);
  g.lastTap=t;if(g.taps%6===0)g.burst=t;
  if(g.pos>=1)end(g,t,true);
}
function aim(g,t){
  g.cursorT=t;
  g.mark=1-Math.abs(1-((t*g.rate)%2));
}
function pitch(g,t){
  sfx('throw');
  const offset=Math.abs(g.mark-.5);
  g.perfect=offset<=g.zone*.17;
  g.delta=Math.round(1000*offset/g.rate);
  g.lastTap=t;
  end(g,t,offset<=g.zone*.5);
}
// 자동 진행 — 이미 정한 결과(autoRes)를 향해 연타 계획을 tap · pushBack 그대로 탄다(시안 시범 계획과 같은 길). 실제 입력은 쓰지 않는다.
//   훑기 시계 = 연출 배속 × AUTO_K — 4초 창을 1배속 2.5초 · 2배속 1.25초 안에 훑는다.
const AUTO_K=1.6;
function benchSim(g,plan){
  let pos=g.pos,el=g.elapsed,win=g.tapWin.slice();
  const fell=to=>{ const dt=to-el; if(dt<=0) return false; if((pos+1)/g.ai<=dt) return true; pos=clamp(pos-dt*g.ai,-1,1); el=to; return false; };
  for(const at of plan){
    if(fell(at)) return false;
    win=win.filter(x=>at-x<1); win.push(at);
    pos=clamp(pos+.10*(win.length<=8?1:Math.max(.4,8/win.length)),-1,1);
    if(pos>=1) return true;
  }
  if(fell(g.duration)) return false;
  return pos>=0;
}
function benchPlan(g,want,from){
  // 이기는 쪽은 초당 6.5 → 8회, 지는 쪽은 상대 미는 힘보다 약하게(→ 0회). 모의 판정이 목표와 맞는 첫 계획을 쓴다.
  const rates=want?[6.5,8]:[g.ai*5,g.ai*2.5,0];
  let plan=[];
  for(const r of rates){
    plan=[];
    if(r>0) for(let t=from+.14;t<g.duration;t+=(1+.2*(rnd(plan.length*7+3)-.5))/r) plan.push(Math.round(t*1000)/1000);
    if(benchSim(g,plan)===want) break;
  }
  return plan;
}
function autoStart(g,from,now){
  if(typeof g.autoRes!=='boolean') g.autoRes=!!g.autoWin();
  g.simT0=from; g.simAt=now; g.plan=g.bench?benchPlan(g,g.autoRes,from):[];
}
function autoLive(g,now){
  const t=g.simT0+Math.max(0,now-g.simAt)/1000*g.ts*AUTO_K, capped=Math.min(t,g.duration);
  if(g.bench){
    while(g.state==='live'&&g.plan.length&&capped>=g.plan[0]){ const at=g.plan.shift(); pushBack(g,at); tap(g,at); }
    if(g.state==='live') pushBack(g,capped);
    if(g.state==='live'&&t>=g.duration) end(g,g.duration,g.pos>=0);
  }else end(g,0,g.autoRes);
  if(g.state!=='live') g.endAt=now;   // 마무리 연출은 지금부터(훑기 시계 ≠ 실제 시계)
  return t;
}
function advance(g,now){
  if(g.state==='intro'){
    const t=(now-g.start)/1000*g.ts-g.intro;
    if(t<0){frame(g,t);return}
    // 입력 시계는 소개가 끝난 순간부터 실제 시간으로 잰다(컷신 · 소개는 입력 시간을 쓰지 않는다)
    g.liveAt=g.start+g.intro/g.ts*1000;
    phase(g,'live');
    sfx('mgStart');
    if(g.auto) autoStart(g,0,g.liveAt);
  }
  if(g.state==='live'&&g.auto){
    const t=autoLive(g,now);
    if(g.state==='live'){frame(g,t);return}
  }else if(g.state==='live'){
    const t=(now-g.liveAt)/1000;
    const capped=Math.min(t,g.duration);
    if(g.bench){
      if(g.state==='live')pushBack(g,capped);
    }else aim(g,capped);
    if(g.state==='live'&&t>=g.duration)end(g,g.duration,g.bench&&g.pos>=0,!g.bench);
    if(g.state==='live'){frame(g,t);return}
  }
  if(g.state==='finish'){
    const times=g.bench?null:stealTimes(g);
    const length=g.bench?.84:times.end;
    g.post=clamp((now-g.endAt)/1000*g.ts,0,length);
    if(!g.caught&&g.post>=(g.bench?.075:times.catch)){
      g.caught=true;
      sfx('mitt');
    }
    if(times&&!g.touched&&g.post>=Math.min(times.tag,times.base)){
      g.touched=true;sfx(g.win?'out':'slide');
    }
    if(times&&!g.relayed&&g.post>=times.receive){
      g.relayed=true;sfx('catch');
    }
    if(g.post>=length-.0001){
      phase(g,'result');g.releaseLock=now+270;
      g.resultAt=now;g.lastReaction=now;g.ts=rateNow();
      if(g.win)sfx('crowd_roar');
    }
    frame(g,g.ended,g.post);
  }
}
function frame(g,t=0,post=0){
  const idle=g.state==='idle',intro=g.state==='intro',live=g.state==='live',
    finish=g.state==='finish',result=g.state==='result',after=finish||result;
  const b=g.bench,won=g.win;
  const remaining=clamp(g.duration-t,0,g.duration);
  const near=Math.abs(g.mark-.5)<=g.zone/2,perfect=Math.abs(g.mark-.5)<=g.zone*.17;
  const hitAge=t+post-g.lastTap;
  const p=b?.5+g.pos*.5:g.mark;
  g.el.style.setProperty('--pos',100*p+'%');
  g.el.style.setProperty('--time',remaining/g.duration*100+'%');
  g.clock.classList.toggle('urgent',live&&remaining<=1);
  setText(g.time,(Math.ceil(remaining*10-.0000001)/10).toFixed(1));
  setText(g.tag,(g.auto&&!result?'자동 · ':'')+(b?'연타 대결':'타이밍'));
  setText(g.cue,b?(after?(g.auto?'자동 진행':g.taps+'회 연타'):live?'사기 쟁탈전':'사구 발생'):contextText());
  let title='',sub='',tip='',button='',symbol=b?'tap':'cross',stat='';
  if(idle){
    tip=b?'<em>4초 동안 연타</em>해 상대 팀을 밀어내세요!':'공이 <em>하늘색 구간</em>에 오면 한 번 누르세요!';
    button=b?'연타 대결 시작':'견제 시작';
  }else if(intro){
    title=b?'연타 준비!':'견제 준비!';   // 시안 경기 모드 제목(시안 시범 = 자동 진행도 같은 제목)
    tip=g.auto?'<em>자동 진행</em>  ·  결과를 기다리세요':b?'준비!  <em>신호가 뜨면 연타하세요</em>':'공이 움직이면 <em>하늘색 구간</em>을 노리세요!';
    button='준비';symbol='timer';
  }else if(live){
    if(b){
      tip=remaining<=1?'<em>마지막 1초!</em>  끝까지 밀어내세요!':'파란 게이지가 <em>중앙을 넘도록</em> 연타하세요!';
      button='밀어내기!';
    }else{
      tip='<em>하늘색은 성공</em>  ·  <em class="gold">노란색은 퍼펙트!</em>';
      button=near?'지금 송구!':'견제 송구';
    }
  }else if(finish){
    button=b?'승부 판정 중':g.timeout?'주자 출발':won?'견제 송구!':target()+' 승부!';symbol='timer';
    tip=b?(won?'<em>상대를 밀어냈습니다!</em>':'상대에게 밀렸습니다.'):(g.timeout?'시간 초과!  주자가 뛰었습니다.':won?g.perfect?'<em class="gold">퍼펙트!</em>  정확한 송구입니다.':'<em>좋은 송구!</em>  주자가 돌아갑니다.':'<em>'+target()+'까지 전력 질주!</em>  중계 플레이!');
  }else{
    symbol='play';button=g.closing?'경기 복귀 중':'경기 복귀';
    if(b){
      title=won?'사기 충천!':'사기 저하';
      sub=g.moraleSub||(won?'사기 +1    공격 +5    수비 +3':'사기 −1    공격 −5    수비 −3');
      tip=(won?'<em>승리!</em>':'패배')+'  '+(g.auto?'자동 진행':g.taps+'회 연타')+'  ·  '+(won?'우리 팀이 밀어냈습니다.':'상대 팀이 밀어냈습니다.');
    }else{
      title=won?'아웃!':'세이프!';
      sub=won?options.base+'루 견제사':options.base===3?'홈스틸 허용 · 1실점':target()+' 도루 허용';
      tip=g.timeout?'시간 초과  ·  <em>3.8초 안에 송구하세요.</em>':
        (g.perfect?'<em class="gold">퍼펙트!</em>':won?'<em>도루 저지 성공!</em>':'도루 저지 실패')+'  ·  중앙과 '+(g.delta/1000).toFixed(3)+'초 차이';
    }
  }
  if(b){
    stat=Math.abs(g.pos)<.025?'팽팽':g.pos>0?'우리 팀 우세':'상대 팀 우세';
    g.mid.style.color=Math.abs(g.pos)<.025?'':g.pos>0?'var(--blue)':'#ff8387';
  }else{
    stat=after?(g.timeout?'TIME UP':g.perfect?'PERFECT':won?'GOOD':'MISS'):'PERFECT';
    g.mid.style.color=after&&!won?'#ff8284':after&&!g.perfect?'#6deaff':'';
    g.el.classList.toggle('hot',live&&near);g.el.classList.toggle('bull',live&&perfect);
  }
  if(g.auto&&!result){button=live?(b?'자동 연타':'자동 견제'):'자동 진행 중';symbol='play'}
  setText(g.mid,stat);
  setText(g.title,title);setText(g.sub,sub);g.stamp.classList.toggle('lost',result&&!won);
  setHTML(g.line,tip);setText(g.label,button);icon(g.use,symbol);
  g.btn.classList.toggle('down',hitAge<.082);
  if(idle)return;
  if(b)benchField(g,t,post);else stealField(g,t,post);
  const f=clamp((t+g.intro)/.33);
  g.speed.style.opacity=options.calm||!b?0:intro?.94*(1-f):.45*clamp(1-hitAge/.15);
  const beat=b?.03:won?stealTimes(g).tag:stealTimes(g).base;
  g.flash.style.opacity=options.calm?0:intro&&b?.45*Math.sin(f*Math.PI):finish?
    .22*clamp(1-Math.abs(post-beat)/.073):0;
}

// ════════ 화면 구성(시안 index.html 의 #panel · 기호) ════════
const SYMBOLS='<svg class="mg-symbols" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">'+
 '<symbol id="c9mg-play" viewBox="0 0 24 24"><path stroke="none" fill="currentColor" d="M5 3.4Q5 1.5 7 2.6l14 8.3q1.7 1.1 0 2.2L7 21.4Q5 22.5 5 20.6Z"/></symbol>'+
 '<symbol id="c9mg-timer" viewBox="0 0 24 24"><circle cx="12" cy="14" r="8"/><path d="M9.5 2h5M12 2v3m6.5 3 2-2M12 14l3-4"/></symbol>'+
 '<symbol id="c9mg-cross" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/><path d="M12 1v5M12 18v5M1 12h5m12 0h5"/><circle cx="12" cy="12" r="2" stroke="none" fill="currentColor"/></symbol>'+
 '<symbol id="c9mg-bolt" viewBox="0 0 24 24"><path stroke="none" fill="currentColor" d="M11 1h10l-7 9h6L5 24l4-10H3z"/></symbol>'+
 '<symbol id="c9mg-tap" viewBox="0 0 24 24"><path d="M6 10A6 6 0 1 1 17 7" stroke-width="1.9"/><path d="M10 14V7C10 4.3 13.5 4.3 13.5 7V11h1q2-2 3 .7 2-.6 2.5 1.4 2.7-.1 2.4 2.6l-.6 3.2-2 3.1h-9L5 15q-.8-2.7 2.1-2.1z" stroke-width="1.9"/></symbol>'+
 '<symbol id="c9mg-again" viewBox="0 0 24 24"><path d="M3 11A9 9 0 1 1 6 19M3 4v7h7"/></symbol>'+
 '<symbol id="c9mg-cap" viewBox="0 0 32 24"><path d="M2 17v-4C2 6 6 3 13 3s10 5 10 12l7.5 3.3-2 2.4-14-2.9-7 1.5Z" fill="currentColor" stroke-width="1"/><path d="M14 4c-3 2-4 8-3 12m3-1 8 1" stroke="#0a1838" stroke-width="1.6"/></symbol>'+
 '<symbol id="c9mg-arrows" viewBox="0 0 36 24"><path fill="currentColor" stroke="none" d="M2 3h6l7 9-7 9H2l7-9zm11 0h6l7 9-7 9h-6l7-9zm11 0h6l6 9-6 9h-6l6-9z"/></symbol>'+
 '</svg>';
function panelHTML(bench){
  const key=bench?'bench':'steal',name=bench?'벤치클리어링':'도루 저지';
  return '<section class="game current '+key+'" data-state="idle" aria-label="'+name+'">'+
   '<div class="rim"><div class="inner">'+
    '<div class="screen">'+
     '<canvas width="960" height="600" aria-hidden="true"></canvas>'+
     '<div class="shade"></div><div class="flash"></div><div class="speed"></div>'+
     '<div class="category"><svg><use/></svg><span></span></div>'+
     '<div class="clock"><svg><use href="#c9mg-timer"/></svg><b></b><small>초</small></div>'+
     '<div class="titlewrap"><div class="cue"></div><h2>'+name+'</h2></div>'+
     '<div class="stamp" aria-live="polite"><b></b><span></span></div>'+
     '<div class="timebar"></div>'+
    '</div>'+
    '<div class="controls">'+
     '<div class="tip"></div>'+
     '<div class="stats"><span class="left"></span><strong></strong><span class="right"></span></div>'+
     '<div class="track" aria-hidden="true">'+
      '<div class="rail"><div class="fill"></div><div class="core"></div></div>'+
      '<div class="cursor"><div class="pin"><svg><use href="#c9mg-bolt"/></svg><img alt=""></div></div>'+
     '</div>'+
     '<button type="button" class="action no-press"><span class="buttonface"><svg class="symbol"><use/></svg><b></b><svg class="go"><use href="#c9mg-arrows"/></svg></span></button>'+
    '</div>'+
   '</div></div>'+
  '</section>';
}

// ════════ 실제 경기장 위 연출(도루 E · 벤치 F · 복귀 R) ════════
let cur=null, openN=0;   // 진행 중인 세션은 하나뿐 · 연 횟수(검수용)
const DIRS=['UP','UP-RIGHT','RIGHT','DOWN-RIGHT','DOWN','DOWN-LEFT','LEFT','UP-LEFT'];
const pad2=n=>String(n).padStart(2,'0');
function mgPose(sheetId,dir,cell,clip){
  if(DOT9.on){ const q=dotPose(sheetId.replace('_anchor','_idle'),DIRS.indexOf(dir),cell); if(q) return {id:q.id,clip:q.clip}; }   // v267
  return {id:sheetId+'.'+dir+'.'+pad2(Math.floor(((cell%12)+12)%12)),clip:clip+'.'+dir};
}
// 시안 경기장(청춘 야구장 반 해상도) 단위 → 실제 경기장 좌표. 가로는 1·3루 폭, 세로는 홈 → 마운드 길이로 맞춘다.
const unitX=()=>Math.abs(BASEPT[1].x-BASEPT[3].x)/205;
const unitY=()=>Math.abs(PLATE.y-MOUND.y)/86;
const parkToWorld=(x,y)=>({x:PLATE.x+(x-625)*unitX(),y:PLATE.y+(y-759)*unitY()});
function cssView(S){
  const v=typeof _lblView!=='undefined'?_lblView:null;
  if(!v||!cvW||!S.root) return null;
  const cr=(typeof _cvCssRatio==='number'&&_cvCssRatio>0)?_cvCssRatio:.5;
  const cv=document.getElementById('field-canvas');
  let ox=0,oy=0;
  if(cv){ const a=cv.getBoundingClientRect(),b=S.root.getBoundingClientRect(); ox=a.left-b.left; oy=a.top-b.top; }
  return {v,cr,ox,oy,k:v.z*cr};
}
function toCss(V,x,y){ const v=V.v; return {x:V.ox+(v.px+v.fx+v.z*(TX(x)-v.fx))*V.cr, y:V.oy+(v.py+v.fy+v.z*(TY(y)-v.fy))*V.cr}; }
// 카메라 — 마운드(기본 시점의 중심)에서 주시점 L 로 밀어 들어간다. 최대 배율은 경기 전체의 상한(camLegacy(1.9))을 넘지 않는다.
function setCam(S,focus,L,factor,syEnd){
  if(!cvW||typeof idleZoom!=='function') return;
  const iz=idleZoom();
  if(!S.camIdle){ const p=camIdlePoint(); S.camIdle={x:p.x+iz*(TX(MOUND.x)-p.x), y:p.y+iz*(TY(MOUND.y)-p.y)}; }
  const cap=Math.max(1,Math.min(factor,(typeof camLegacy==='function'?camLegacy(1.9):iz*1.52)/iz));
  const z=iz*(1+(options.calm?0:(cap-1)*focus));
  if(Math.abs(z-1)<.01) return;
  const px=mix(MOUND.x,L.x,focus),py=mix(MOUND.y,L.y,focus);
  const sx=mix(S.camIdle.x,cvW*.5,focus),sy=mix(S.camIdle.y,cvH*syEnd,focus);
  camZoom=z; camFX=(z*TX(px)-sx)/(z-1); camFY=(z*TY(py)-sy)/(z-1);
  _cdur=0; _camIdleOn=false; S.camDirty=true;
}
function releaseActors(S){
  const L=S.live; if(!L) return;
  for(const a of [L.r,L.p,L.nf,L.b]){
    if(!a) continue;
    a._mgPose=null; a._mgTilt=0; a._moveT=0; a._fastT=0; a._fast=false; a._mps=0; a._moving=false; a._runPx=null; a._runPy=null;
  }
  if(L.r){ L.r.x=L.bx; L.r.y=L.by; if(L.rdir!=null) L.r.dir=L.rdir; }
  if(L.nf){ L.nf.x=L.nfx; L.nf.y=L.nfy; }
  if(L.b){ L.b.x=L.bx; L.b.y=L.by; if(L.bdir!=null) L.b.dir=L.bdir; }
  if(L.p&&L.pdir!=null) L.p.dir=L.pdir;
  S.live=null; S.ring=null; S.crewT=null; S.bang=null;
}
function stealSetup(S){
  const fb=S.base, r=SC.runners&&SC.runners[fb-1], p=SC.fielders&&SC.fielders.pitcher, nf=SC.fielders&&SC.fielders[{1:'1b',2:'2b',3:'3b'}[fb]];
  const o=occXY(fb);
  S.live={r:r&&r.vis?r:null,p,nf,bx:o.x,by:o.y,rdir:r?r.dir:null,pdir:p?p.dir:null,nfx:nf?nf.x:0,nfy:nf?nf.y:0};
  if(S.live.r){ stopTweens(r); if(typeof _leadSeq==='number') r._leadTok=++_leadSeq; r.run=false; r.act=null; r.x=o.x; r.y=o.y; }
  if(p){ p.act=null; }
}
// 도루 E — 리드 · 움찔 · 귀루 흉내(caution) · 투수 견제 시선 · 카메라 압박 (시안 drawPark 도루 갈래)
function stealE(S,t,now){
  const L=S.live, fb=S.base; if(!L) return;
  const lean=caution(t+.03), cell=DOT9.on?now/200:Math.floor(now/1000/.14)%12, kx=unitX();   // v267
  if(L.r){
    const d=fb===3?1:-1, lead=5+lean.inch*.32, row=fb===3?'DOWN-RIGHT':'DOWN-LEFT';
    L.r.x=L.bx+d*lead*kx; L.r.y=L.by;
    if(lean.fake>.55){ L.r._mgPose=mgPose('runner_run',row,t<1?0:6,'runner.run'); L.r._mgTilt=0; }
    else{ L.r._mgPose=mgPose(DOT9.on?'runner_lead':'runner_anchor',row,(cell+3)%12,'runner.anchor'); L.r._mgTilt=lean.recoil*.074*(fb===3?-1:1); }
  }
  if(L.p){
    const checking=t>.34, turn={1:'DOWN-RIGHT',2:'UP-RIGHT',3:'DOWN-LEFT'}[fb];
    L.p._mgPose=mgPose('pitcher_anchor',checking?turn:'DOWN',DOT9.on&&checking&&fb===3?{ms:0}:cell,'pitcher.anchor');   // v267: 3루를 볼 때는 가슴을 연 그림(세트 자세는 등이 보인다)
    L.p._mgTilt=checking?lean.recoil*.06:0;
  }
  if(L.nf){ L.nf.x=L.nfx+(fb===3?1:-1)*lean.fake*4*kx; }
  const B=BASEPT[fb];
  S.ring={x:B.x,y:B.y,inch:lean.inch,a:clamp((t-.27)/.22)};
  const focus=smooth((t-.06)/.72);
  setCam(S,focus,{x:B.x*.66+MOUND.x*.34,y:B.y*.67+MOUND.y*.33},1.62,.475);
  if(t>=.55&&!S.cueE){ S.cueE=1; if(typeof addComm==='function'&&!gameSkipped&&!inningSkip) addComm('👀 한 발, 다시 한 발… 투수와 주자의 눈치싸움!','c-info'); }
  // 화면 글자(움찔! · 다시 한 발… · 견제!)
  const V=cssView(S), c=S.fctx; if(!c) return;
  c.clearRect(0,0,S.W,S.H);
  if(!V||t<=.38) return;
  const label=t<1.04?'움찔!':t<1.82?'다시 한 발…':'견제!';
  const zp=unitY()*vSy*V.k, s=toCss(V,B.x,B.y);
  let y=s.y-51*zp;
  if(L.r&&L.r._labelDy){ const h=toCss(V,L.r.x,L.r.y).y+L.r._labelDy*V.k; y=Math.min(y,h-22); }
  word(c,label,clamp(s.x,S.W*.18,S.W*.82),Math.max(S.H*.216,y),'#ffe54c',clamp(15*zp,22,48));
}
function benchSetup(S){
  const b=SC.batter, p=SC.fielders&&SC.fielders.pitcher;
  S.live={b,p,bx:b.x,by:b.y,bdir:b.dir,pdir:p?p.dir:null};
  stopTweens(b); b.act=null; b.run=false; if(p) p.act=null;
}
// 벤치 F — 타자가 마운드 쪽으로 나서고 양 팀 벤치가 쏟아져 나온다 (시안 drawPark 벤치 갈래 t 1.47 → 3.02)
function benchF(S,t1,now){
  const L=S.live; if(!L) return;
  const t=1.47+t1, cell=DOT9.on?now/200:Math.floor(now/1000/.14)%12, kx=unitX(), ky=unitY();   // v267
  const fwd=smooth((t-1.56)/.79);
  L.b.x=L.bx+7*fwd*kx; L.b.y=L.by-43*fwd*ky;
  L.b._mgPose=fwd<1?mgPose('runner_run','UP-RIGHT',t*16,'runner.run'):mgPose('runner_anchor','UP-RIGHT',cell,'runner.anchor');
  if(L.p) L.p._mgPose=mgPose('pitcher_anchor',DOT9.on?'DOWN':'DOWN-LEFT',cell,'pitcher.anchor');   // v267: 새 세트 자세는 DOWN 이 v266 의 DOWN-LEFT 와 같은 모습(다가오는 타자를 본다)
  S.crewT=t;
  const pf=smooth((t-.06)/.72)*(1-.65*smooth((t-1.4)/.66));
  setCam(S,pf*smooth(t1/.4),parkToWorld(614,722),1.79,.478);
  if(t>=1.9&&!S.cueF){ S.cueF=1; sfx('crowd_swell'); }
  const V=cssView(S), c=S.fctx; if(!c) return;
  c.clearRect(0,0,S.W,S.H);
  if(V&&t>1.87&&t<2.79){
    // 시안: 타자 발(604+7f, 761−43f) 기준 '!' 는 (610, 703−42f) — 머리 위 (6−7f, −58+f) 시안 단위
    const s=toCss(V,L.b.x+(6-7*fwd)*kx,L.b.y+(-58+fwd)*ky);
    word(c,'!',s.x,s.y,'#ff5d51',Math.max(18,16*ky*vSy*V.k));
  }
}
// drawScene 이 부른다 — 액터 정렬 전. 반지(도루)는 선수 밑에, 벤치 군중은 원근 정렬에 끼워 넣는다.
function scene(ctx,list){
  const S=cur; if(!S||S.dead||!(S.act==='event'||S.act==='film')) return;
  // 시안처럼 컷신 동안은 경기장 이름표를 내린다(시안 이름표는 경기 대기 상태에서만 그린다) — drawScene 이 매 프레임 다시 단다.
  //   복귀(return) 동안은 내리지 않는다 — 사기 · 주자 변화가 보이는 순간이다.
  for(const a of list) if(a) a._lbl='';
  try{
    if(S.ring&&S.ring.a>0){
      const u=unitX()*vSx, r=S.ring;
      ctx.save(); ctx.globalAlpha=r.a; ctx.strokeStyle='#ffda52'; ctx.lineWidth=1.35*u;
      ctx.beginPath(); ctx.ellipse(TX(r.x),TY(r.y)+4*u,(20+r.inch*.25)*u,7*u,0,0,Math.PI*2); ctx.stroke(); ctx.restore();
    }
    if(S.crewT!=null){
      const t=S.crewT, enter=ease((t-1.96)/1.44);
      if(enter>0){
        const u=unitX()*vSx;
        for(const a of [0,1,2,3]){
          const k=clamp(enter-a*.092),r=DOT9.on?t*17+a*4:Math.floor(t*17+a*4)%12;   // v267
          for(const side of [-1,1]){
            const w=parkToWorld(625+side*mix(166,32+7*a,k),mix(731+a*4,690+a*14,k));
            dust(ctx,TX(w.x),TY(w.y),(t+a*.119)%.35,side,.094*u);
            list.push({x:w.x,y:w.y,_mgDraw:c=>drawCrew(c,w,side,r,a)});
          }
        }
      }
    }
  }catch(e){ if(!S.err){ S.err=1; console.warn('[C9MG] scene',e); } }
}
function drawCrew(c,w,side,r,a){
  if(DOT9.on){                                               // v267: 새 도트 — 덱의 선수들이 뛰어나온다
    const q=dotPose('fielder_run',side===1?6:2,r), f=q&&q.frame, team=side===1?cast.red:cast.blue, im=f&&dotImage(f,side===1,(team&&team.run[a])||{}); if(!im) return;
    const g=vS*SPR_K*BG_SPR_K*f.scale*((.394+a*.007)/.416);
    c9DrawPlayerCell(c,im,f,TX(w.x)-f.pivot[0]*g,TY(w.y)-f.pivot[1]*g,g,(typeof _lblView!=='undefined'&&_lblView&&_lblView.z)||1); return;
  }
  const dir=side===1?'LEFT':'RIGHT', id='fielder_run.'+dir+'.'+pad2(r), fr=packFrame(id); if(!fr) return;
  let im=side===1?CHARACTER_IMAGES_RED[fr.texture]:packTexture(fr);
  if(side!==1&&typeof C9Wear!=='undefined'){ try{ const x=C9Wear.tex(fr.texture); if(x) im=x; }catch(e){} }
  if(!ok(im)) return;
  const clip='fielder.run.'+dir;
  const g=vS*SPR_K*BG_SPR_K*clipBodyScale(clip)*(fr.scale||1)*((.394+a*.007)/.416);
  c9DrawPlayerCell(c,im,fr,TX(w.x)-(fr.pivot[0]+clipRegX(clip))*g,TY(w.y)-fr.pivot[1]*g,g,(typeof _lblView!=='undefined'&&_lblView&&_lblView.z)||1);
}

// ════════ 세션 ════════
// 펼친 문자중계(#cw-wrap z 70) · 투구 이력(#c9-history z 65)은 패널(44) 위에 떠 단추를 덮는다 — 열 때 접는다.
//   기존 단추 처리기(18 · 22 가 감싼 onclick)를 불러 단추 글자 · aria · 이력 펼침 상태(historyExpanded)를 같이 맞춘다.
function collapsePanels(host){
  if(!host||!host.classList) return;
  const fold=(cls,btn)=>{
    for(let k=0;k<2&&host.classList.contains(cls);k++){
      try{ if(btn&&typeof btn.onclick==='function') btn.onclick.call(btn); else break; }catch(e){ break; }
    }
    host.classList.remove(cls);   // 처리기가 없거나 실패했으면 클래스만이라도 걷는다
  };
  fold('c9-commentary-open',document.querySelector('#c9-live-label button'));
  fold('c9-history-open',document.getElementById('c9-history-more'));
}
function mount(S){
  const host=document.getElementById('s-game')||document.body;
  collapsePanels(host);
  const root=document.createElement('div');
  root.id='c9-mg'; root.className='mg-match'+(options.calm?' calm':''); root.dataset.act='event';
  root.innerHTML=SYMBOLS+'<canvas class="mg-film" aria-hidden="true"></canvas>'+
    '<button type="button" class="mg-skip no-press">건너뛰기<svg><use href="#c9mg-arrows"/></svg></button>'+
    '<div class="mg-main"><div class="mg-stage">'+panelHTML(S.kind==='bench')+'</div></div>';
  host.appendChild(root);
  S.root=root; S.host=host;
  host.classList.add('c9-mg-on'); document.body.classList.add('c9-mg-on');
  S.film=root.querySelector('.mg-film'); S.fctx=S.film.getContext('2d');
  const el=root.querySelector('.game'), at=s=>el.querySelector(s);
  const g={n:S.kind==='bench'?0:1,bench:S.kind==='bench',el,ctx:at('canvas').getContext('2d',{alpha:false}),btn:at('.action'),screen:at('.screen'),
    use:at('.symbol use'),label:at('.action b'),clock:at('.clock'),time:at('.clock b'),line:at('.tip'),
    cue:at('.cue'),tag:at('.category span'),tagIcon:at('.category use'),stamp:at('.stamp'),
    title:at('.stamp b'),sub:at('.stamp span'),left:at('.left'),right:at('.right'),mid:at('.stats strong'),
    flash:at('.flash'),speed:at('.speed'),pin:at('.pin'),canvas:at('canvas'),state:'',
    arm:S.data.arm||0,spd:S.data.spd||0,adv:S.data.adv||0,ts:1};
  const ball=at('.pin img'); if(ball) ball.src=ART.ball;
  g.autoWin=()=>S.kind==='bench'?S.data.autoWin():false;
  g.onDecide=gg=>decide(S,gg);
  S.g=g;
  resetGame(g);
  // 입력 — 한 번 누름 = 한 번(포인터 · 키보드 · 보조기기 클릭이 겹치지 않게)
  S.onKey=e=>{
    if(S.dead||!(e.code==='Space'||e.key==='Enter'||e.key===' '))return;
    if(e.altKey||e.ctrlKey||e.metaKey||S.act==='return')return;
    const tg=e.target; if(tg&&tg.closest&&tg.closest('#c9-tools,#c9-menu-toggle,dialog'))return;
    e.preventDefault(); e.stopImmediatePropagation(); S.kbdAt=performance.now();
    if(e.type!=='keydown'||e.repeat)return;
    if(S.act==='event'||S.act==='film') enterMini(S,performance.now());
    else input(S);
  };
  window.addEventListener('keydown',S.onKey,true); window.addEventListener('keyup',S.onKey,true);
  g.btn.addEventListener('pointerdown',e=>{
    if(e.button!==0||!e.isPrimary)return;
    e.preventDefault();try{g.btn.focus({preventScroll:true});}catch(_){}
    input(S);
  });
  g.btn.addEventListener('click',e=>{ if(e.detail===0&&performance.now()-(S.kbdAt||0)>400) input(S); });
  g.screen.addEventListener('pointerdown',e=>{
    if(e.isPrimary&&e.button===0&&S.act==='mini'&&g.state==='live'){e.preventDefault();input(S);}
  });
  root.querySelector('.mg-skip').addEventListener('click',()=>{ if(S.act==='event'||S.act==='film') enterMini(S,performance.now()); });
  root.addEventListener('contextmenu',e=>e.preventDefault());
  root.addEventListener('dragstart',e=>e.preventDefault());
  // 숨김(백그라운드) — 이어하기가 경기를 끊지 않는 경우에도 시계가 앞서 나가지 않게 옮긴다
  S.onVis=()=>{
    const now=performance.now();
    if(document.hidden){ S.hiddenAt=now; return; }
    if(S.hiddenAt){ shift(S,now-S.hiddenAt); S.hiddenAt=0; }
  };
  document.addEventListener('visibilitychange',S.onVis);
  const size=()=>{
    const ratio=Math.min(window.devicePixelRatio||1,2);
    S.W=root.clientWidth||1; S.H=root.clientHeight||1;
    S.film.width=Math.max(1,Math.round(S.W*ratio)); S.film.height=Math.max(1,Math.round(S.H*ratio));
    S.fctx.setTransform(ratio,0,0,ratio,0,0);
    // 시안의 위쪽 메뉴 띠(--nav) 자리 = 경기 메뉴 단추 · 점수판 아래. 건너뛰기는 메뉴 단추 바로 아래.
    const menu=document.getElementById('c9-menu-toggle'), hud=document.getElementById('game-hud'), skip=root.querySelector('.mg-skip');
    const r=root.getBoundingClientRect(); let top=0;
    for(const el of [menu,hud]){ if(!el) continue; const m=el.getBoundingClientRect(); if(m.height&&m.bottom>r.top) top=Math.max(top,m.bottom-r.top); }
    if(top) root.style.setProperty('--mg-top',Math.round(top+8)+'px');
    if(menu&&skip){ const m=menu.getBoundingClientRect(); if(m.height){ skip.style.top=Math.round(m.bottom-r.top+10)+'px'; skip.style.right=Math.round(r.right-m.right)+'px'; } }
  };
  S.size=size; size();
  try{ S.ro=new ResizeObserver(size); S.ro.observe(root); }catch(e){}
  try{ const a=document.activeElement; if(a&&a!==document.body&&a.blur) a.blur(); }catch(e){}
  try{ document.fonts&&document.fonts.load&&(document.fonts.load('40px '+FD),document.fonts.load('700 16px '+FB)); }catch(e){}
}
function shift(S,dt){
  S.t0+=dt; if(S.resultT0) S.resultT0+=dt;
  const g=S.g; if(!g) return;
  for(const k of ['start','liveAt','endAt','resultAt','lastReaction','releaseLock']) if(typeof g[k]==='number') g[k]+=dt;
}
function setAct(S,name,now){ S.act=name; S.t0=now; S.ts=rateNow(); S.cue=0; if(S.root) S.root.dataset.act=name; }
function enterMini(S,now){
  if(S.dead||!(S.act==='event'||S.act==='film')) return;
  releaseActors(S);
  if(S.camDirty&&cvW){ try{ resetCamera(); }catch(e){} S.camDirty=false; }
  if(S.fctx) S.fctx.clearRect(0,0,S.W,S.H);
  setAct(S,'mini',now);
  const g=S.g, auto=S.kind==='bench'&&!!G.autoTactic;
  if(auto) S.autoClose=true;
  begin(g,auto,now);
  if(!auto) try{ g.btn.focus({preventScroll:true}); }catch(e){}
}
function input(S){
  const g=S.g; if(!g||S.dead) return;
  const now=performance.now();
  if(S.act==='result'){ if(g.releaseLock<now) close(S); return; }
  if(S.act!=='mini'||g.state!=='live'||g.auto) return;   // 자동 훑기 동안 실제 입력은 세지 않는다
  if(g.bench){
    advance(g,now);
    if(g.state!=='live')return;
    tap(g,g.elapsed);frame(g,g.elapsed);
  }else{
    const t=(now-g.liveAt)/1000;
    if(t>=g.duration){advance(g,now);return}
    pitch(g,t);frame(g,t);
  }
}
// 판정 — 엔진이 이 순간 결과를 반영 · 저장한다(이후의 중단 · 기권 취소가 결과를 바꾸지 못한다)
function decide(S,g){
  if(S.decision) return;
  if(S.kind==='bench'){
    const s=(G.morale&&G.morale.s1)||0;
    const n=typeof benchMoraleNext==='function'?benchMoraleNext(g.win):clamp(s+(g.win?1:-1),-2,2);
    const d=n-s;
    g.moraleSub=d>0?'사기 +1    공격 +5    수비 +3':d<0?'사기 −1    공격 −5    수비 −3':(g.win?'사기 최대 +2 유지':'사기 최저 −2 유지');
    S.decision={win:!!g.win,shown:true,auto:!!g.auto};
  }else{
    S.decision={win:!!g.win,perfect:!!g.perfect,timeout:!!g.timeout,delta:g.delta||0};
  }
  // 판정 뒤 경기장은 기본 상태로(패널 아래) — 시안의 미니게임 동안 경기장과 같다
  S._dec(S.decision);
}
function close(S){
  if(S.closing||S.dead) return;
  S.closing=true; if(S.g) S.g.closing=true;
  release(S);
  if(S.g){ setText(S.g.label,'경기 복귀 중'); icon(S.g.use,'play'); }
  S._done();
  // 엔진이 복귀를 부르지 않으면(오류 등) 스스로 걷는다
  S.backTimer=setTimeout(()=>{ if(!S.backCalled) S.kill(); },4000);
}
function release(S){ if(_pendingSkipResolve===S.resolver) _pendingSkipResolve=null; }
// 스킵 · 자동 전환 · 중단 — 판정이 이미 났으면 그대로 두고, 아니면 자동 판정 식으로 정한다
// 자동 판정 — 자동 훑기가 이미 정한 결과가 있으면 그것(다시 굴리지 않는다)
const autoPick=S=>(S.g&&typeof S.g.autoRes==='boolean')?S.g.autoRes:!!S.data.autoWin();
function onSkip(S){
  if(S.dead) return;
  if(S.gen!==_playGen){ S.kill(); return; }
  if(gameSkipped||inningSkip){
    if(!S.decision){ S.decision=S.kind==='bench'?{win:autoPick(S),shown:false,auto:true}:{auto:true}; S._dec(S.decision); }
    S.kill(); return;
  }
  if(G.autoTactic){
    const g=S.g;
    if(!S.decision){
      if(S.kind==='steal'){ S.decision={auto:true}; S._dec(S.decision); S.kill(); return; }
      if(S.act==='mini'&&g&&!g.auto&&(g.state==='intro'||g.state==='live')){
        // 연타 중 자동 전환 — 지금 게이지에서 자동 판정 쪽으로 훑는다(소개 중이면 시작부터 훑는다)
        const now=performance.now();
        if(g.state==='live') pushBack(g,clamp((now-g.liveAt)/1000,0,g.duration));
        if(g.state==='intro'||g.state==='live'){ g.auto=true; if(g.state==='live') autoStart(g,g.elapsed,now); }
      }
    }
    S.autoClose=true;
    if(S.act==='result'){ S.resultT0=performance.now(); if(g){ setText(g.label,'경기 복귀 중'); icon(g.use,'play'); } }
  }
  if(!S.dead&&!S.closing&&!_pendingSkipResolve) _pendingSkipResolve=S.resolver;
}
function step(S,now){
  const t=(now-S.t0)/1000*S.ts;
  if(S.act==='event'){
    if(S.kind==='steal') stealE(S,t,now); else benchF(S,t,now);
    if(t>=S.toFilm){
      setAct(S,'film',now);
      sfx(S.kind==='bench'?'warn2':'reveal');
    }
  }else if(S.act==='film'){
    const c=S.fctx; c.clearRect(0,0,S.W,S.H);
    film(c,S.W,S.H,{n:S.kind==='bench'?0:1},t);
    if(t>.32&&S.cue===0){S.cue=1;sfx('throw');}
    if(t>1.09&&S.cue===1){S.cue=2;sfx('mitt');sfx('crowd_swell');}
    if(t>=2.48) enterMini(S,now);
  }else if(S.act==='mini'){
    const g=S.g; advance(g,now);
    if(g.state==='result'){
      setAct(S,'result',now); S.resultT0=now;
      if(S.autoClose){ setText(g.label,'경기 복귀 중'); icon(g.use,'play'); }
    }
  }else if(S.act==='result'){
    const g=S.g; animateResult(g,now);
    if(S.autoClose&&!S.closing&&(now-S.resultT0)/1000*g.ts>=(S.kind==='bench'?2.95:2.82)) close(S);
  }else if(S.act==='return'){
    stepReturn(S,now);
  }
}
function loop(S){
  S.raf=0; if(S.dead) return;
  if(S.gen!==_playGen){ S.kill(); return; }
  if(gameSkipped||inningSkip){ onSkip(S); if(S.dead) return; }
  try{ step(S,performance.now()); }
  catch(e){
    console.error('[C9MG]',e);
    // 연출 오류가 경기를 세우지 않게 — 판정 전이면 자동 판정
    if(!S.decision){ S.decision=S.kind==='bench'?{win:autoPick(S),shown:false,auto:true}:{auto:true}; S._dec(S.decision); }
    S.kill(); return;
  }
  if(!S.dead) S.raf=requestAnimationFrame(()=>loop(S));
}
// 복귀 R — 패널을 걷고 도착 루(벤치는 타석) 확대에서 기본 시점으로 풀리며 자막이 뜬다
function back(S,info){
  S.backCalled=true; clearTimeout(S.backTimer);
  if(S.dead) return Promise.resolve();
  if(S.gen!==_playGen||gameSkipped||inningSkip||!cvW){ S.kill(); return Promise.resolve(); }
  const p=new Promise(r=>S._back=r);
  releaseActors(S);
  const now=performance.now();
  setAct(S,'return',now);
  // 복귀가 시작되면 경기 화면 표시(사기 배지 · 상황 자막 · 득점 팝 · 이름표)를 되살린다 — 사기가 바뀌는 순간이다.
  //   루트는 남아 자막을 그리지만 [data-act=return] 이라 누름을 통과시킨다(59 css).
  if(S.host) S.host.classList.remove('c9-mg-on'); document.body.classList.remove('c9-mg-on');
  S.camIdle=null; S.retInfo=info||{};
  if(S.kind==='bench'){
    S.retL=parkToWorld(614,722); S.retF=1.79; S.retSy=.478; S.retEnd=1.36;
    S.caption='1루 출루'; S.capColor=S.decision&&S.decision.win?'#ffdf4c':'#fff';
    S.capSide=G._userDefenseHalf?'ai':'player'; S.capEvent={};
  }else{
    const win=!!(S.decision&&S.decision.win), fb=S.base;
    const nb=win?0:fb===3?0:fb+1, B=nb?BASEPT[nb]:PLATE;
    S.retL={x:B.x*.66+MOUND.x*.34,y:B.y*.67+MOUND.y*.33}; S.retF=1.62; S.retSy=.475; S.retEnd=1.12;
    S.caption=win?'견제 아웃!':fb===3?'홈스틸!':(fb+1)+'루 도루!'; S.capColor=win?'#ffdf4c':'#fff';
    S.capSide='ai'; S.capEvent={steal:{success:!win}};
  }
  S.camOwner=true;
  stepReturn(S,now);
  return p;
}
function stepReturn(S,now){
  const age=(now-S.t0)/1000*S.ts;
  if(S.camOwner){
    if(_cdur>0) S.camOwner=false;   // 다른 연출이 카메라를 잡았다 — 넘긴다
    else setCam(S,1-smooth(age/.84),S.retL,S.retF,S.retSy);
  }
  const c=S.fctx;
  if(c){
    c.clearRect(0,0,S.W,S.H);
    if(age<1.06&&typeof CallupEvent!=='undefined'){
      const u=clamp(age/.15)*(1-smooth((age-.79)/.26));
      c.save();c.globalAlpha=u;
      try{ CallupEvent.call(c,{text:S.caption,x:S.W*.5,y:S.H*.31,size:Math.min(S.W*.092,S.H*.077),color:S.capColor,t:age/1.06,
        side:S.capSide,event:S.capEvent,calm:options.calm,font:typeof C9_EVENT_FONT!=='undefined'?C9_EVENT_FONT:FD}); }catch(e){}
      c.restore();
    }
  }
  if(age>=S.retEnd){
    if(S.camOwner&&S.camDirty&&cvW&&!gameSkipped&&!inningSkip){ try{ resetCamera(); }catch(e){} }
    S.camDirty=false;
    S.kill();
  }
}
function open(kind,data){
  if(cur) cur.kill();
  const S={kind,data,gen:_playGen,act:'',t0:0,ts:1,cue:0,dead:false,decision:null,autoClose:false,closing:false,base:data.base||0,
    toFilm:kind==='bench'?1.55:2.28,W:1,H:1,n:++openN};
  S.decided=new Promise(r=>S._dec=r); S.done=new Promise(r=>S._done=r);
  options.calm=typeof c9Reduced==='function'?!!c9Reduced():false; options.base=data.base||1; options.level=data.level||0;
  options.batDir=data.batDir===1?1:-1;
  try{ cast=kind==='bench'?benchCast(options.batDir):stealCast(data.runner,options.base); }catch(e){ cast={}; }   // v267
  // 컷신 시작 — 남은 풀카운트 컷인은 걷는다(벤치 명세 위험 8 · A급 장면은 엔진이 C9Major.idle 로 기다린 뒤 연다)
  try{ if(typeof curFullCount!=='undefined') curFullCount=null; }catch(e){}
  cur=S;
  S.kill=()=>{
    if(S.dead) return; S.dead=true;
    if(S.raf) cancelAnimationFrame(S.raf); S.raf=0; clearTimeout(S.backTimer);
    window.removeEventListener('keydown',S.onKey,true); window.removeEventListener('keyup',S.onKey,true);
    document.removeEventListener('visibilitychange',S.onVis);
    try{ S.ro&&S.ro.disconnect(); }catch(e){}
    releaseActors(S);
    try{ S.root&&S.root.remove(); }catch(e){}
    S.host&&S.host.classList.remove('c9-mg-on'); document.body.classList.remove('c9-mg-on');
    release(S);
    if(S.camDirty&&S.gen===_playGen&&gamePlaying&&cvW){ try{ resetCamera(); }catch(e){} }
    S.camDirty=false;
    if(!S.decision){
      // 자동 훑기가 정한 결과가 있으면 그대로, 없으면 중단(엔진이 버리거나 자동 판정 식으로 정한다)
      S.decision=(S.g&&typeof S.g.autoRes==='boolean')?{win:S.g.autoRes,shown:false,auto:true}:{win:false,auto:true,aborted:true}; S._dec(S.decision);
    }
    S._done(); if(S._back) S._back();
    if(cur===S) cur=null;
  };
  S.resolver=()=>onSkip(S);
  try{
    mount(S);
    if(kind==='steal') stealSetup(S); else benchSetup(S);
  }catch(e){
    console.error('[C9MG] mount',e);
    S.decision=kind==='bench'?{win:!!data.autoWin(),shown:false,auto:true}:{auto:true}; S._dec(S.decision);
    S.kill(); return api(S);
  }
  _pendingSkipResolve=S.resolver;
  setAct(S,'event',performance.now());
  S.raf=requestAnimationFrame(()=>loop(S));
  return api(S);
}
function api(S){ return {decided:S.decided,done:S.done,back:info=>back(S,info),kill:()=>S.kill()}; }
// 벤치클리어링 — adv = 우리 덱 스탯 합 − 상대 덱 스탯 합, opt.autoWin() = 자동 판정(엔진과 같은 식)
//   batDir — 유저 공격 반이닝(우리 타자가 맞음)이면 1, 아니면 -1(시안 기본: 우리 투수가 상대 타자를 맞힘)
function bench(adv,opt){ return open('bench',{adv:+adv||0,autoWin:(opt&&opt.autoWin)||(()=>Math.random()<1/(1+Math.exp(-(+adv||0)/40))),
  batDir:(opt&&(opt.batDir===1||opt.batDir===-1))?opt.batDir:((typeof G!=='undefined'&&G._userDefenseHalf===false)?1:-1)}); }
// 도루 저지 — 실제 투수 수비력(송구)과 주자 주력, 출발 루
function steal(runner,fromBase,battery){
  const arm=typeof battery==='number'?battery:60, spd=(runner&&typeof runner.spd==='number')?runner.spd:55;
  return open('steal',{arm,spd,runner,base:fromBase,level:clamp((arm-spd-7)/22,-1,1),autoWin:()=>false});
}
// 검수용 상태(경기 규칙과 무관)
function debug(){
  const S=cur; if(!S) return null; const g=S.g||{};
  return {kind:S.kind,act:S.act,state:g.state,taps:g.taps,pos:g.pos,mark:g.mark,zone:g.zone,rate:g.rate,win:g.win,perfect:g.perfect,timeout:g.timeout,
    delta:g.delta,auto:!!g.auto,autoClose:!!S.autoClose,liveAt:g.liveAt,duration:g.duration,ts:g.ts,decision:S.decision,closing:S.closing,base:S.base,calm:options.calm,
    sub:g.moraleSub||'',adv:g.adv,arm:g.arm,spd:g.spd,n:S.n,now:performance.now(),
    autoRes:typeof g.autoRes==='boolean'?g.autoRes:null,plan:Array.isArray(g.plan)?g.plan.length:null,batDir:options.batDir,elapsed:g.elapsed};
}
return {bench,steal,scene,debug,active:()=>!!(cur&&!cur.dead),kill:()=>{ if(cur) cur.kill(); }};
})();
