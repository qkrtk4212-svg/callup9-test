/* v255 치어리더 — CALLUP9-Cheer-Integration(field.js · lobby.js) 이식. 그림은 assets 의 cheer 폴더(merge.py 가 인라인).
   구매: G.player.cheer = 산 순서대로의 치어리더 번호(0 하린 · 1 유나 · 2 서윤). 산 치어리더만 경기장에 서고 메인 캐릭터로 고를 수 있다.
   메인 캐릭터 기본값은 기존 선수(3). 로비 시트 11·13·14·16~18(교체 전 비교 자료)은 반응 경로가 부르지 않아 넣지 않는다. */
const CHEER_NAMES=['하린','유나','서윤'];
function c9CheerOwned(){try{const a=(G&&G.player&&G.player.cheer)||[];return a.filter((k,i)=>[0,1,2].includes(k)&&a.indexOf(k)===i)}catch(e){return []}}
// C9_FIELD_CELS_V1_BEGIN
const C9Cheer=(()=>{
 'use strict'
 // Roster and result hooks are supplied by the game. No grant, save or profile writes.
 const spots={paradise:[1255,1458,860,366,329,22,-15,40],pro:[626,826,768,403,301,19,-17,39],empty:[500.66,609.75,570,483,360,22,-14,33],school:[500,685,560,380,331,17,-16,38],town:[501,724,760,380,321,22,-12,42],retro:[1250,1515,1050,385,298,18,-14,44],dome:[1264,1817,1420,404,257,17,-21,47]};
 const sheets=['assets/cheer/field/harin-v1.png','assets/cheer/field/yuna-v1.png','assets/cheer/field/seoyun-v1.png'].map(src=>{const im=new Image();im.src=src;return im})
 const team=[{"cols":6,"clips":{"idle":[[0,620],[16,260],[17,230],[18,260],[19,52],[20,92],[21,110],[22,270],[23,260],[0,340]],"cheer":[[0,240],[1,95],[2,103],[3,65],[4,76],[5,75],[6,59],[7,62],[8,114],[9,68],[10,62],[11,85],[12,84],[13,78],[14,85],[15,100],[0,210]],"encourage":[[0,145],[24,118],[25,126],[26,95],[27,95],[28,122],[29,290],[30,96],[31,330],[30,82],[29,89],[32,330],[33,130],[34,125],[35,120],[0,200]]}},{"cols":6,"clips":{"idle":[[0,775],[17,224],[18,232],[19,58],[20,97],[21,121],[22,298],[23,269],[0,420]],"cheer":[[0,105],[16,75],[1,90],[2,84],[3,75],[4,72],[5,72],[6,66],[7,65],[8,89],[9,75],[10,174],[9,68],[11,65],[12,77],[13,84],[14,90],[15,94],[0,141]],"encourage":[[0,140],[24,94],[25,102],[26,87],[27,84],[28,135],[29,328],[30,122],[31,320],[30,111],[32,290],[33,176],[34,154],[35,145],[0,205]]}},{"cols":6,"clips":{"idle":[[0,570],[1,285],[2,340],[3,60],[4,63],[5,140],[6,295],[7,365],[0,462]],"cheer":[[0,90],[8,78],[9,105],[10,80],[11,58],[12,69],[13,65],[14,60],[15,92],[16,238],[17,96],[18,70],[19,68],[20,65],[21,60],[22,90],[23,130],[0,196]],"encourage":[[0,100],[24,118],[25,120],[26,114],[27,95],[28,92],[29,290],[30,80],[31,318],[30,65],[32,380],[33,150],[34,138],[35,131],[0,205]]}}]
 const motions=team.map(({clips})=>[clips.idle,clips.cheer,clips.encourage])
 function actorHeight(k){
 if(typeof SPR_K==='number')return 92*SPR_K*BG_SPR_K*BG_SPR_REF*540/(1.12*spots[k][2])
 return {paradise:37,empty:47,dome:40,pro:38,school:41,town:42,retro:41}[k]
}
function loc(k,i){
 const h=actorHeight(k)
 const [x,y,dx,dy]={paradise:[360,332,27,-13],empty:[270,446,44,0],dome:[342,327,32,-11],pro:[341,332,31,-9],school:[369,336,25,-17],town:[337,342,34,-9],retro:[343,324,31,-7]}[k]
 return {X:x+i*dx,Y:y+i*dy,H:h}
}
 const SLOT_I={BL:-1,B0:0,BR:1,FL:-.5,FR:.5}
function formation(n){return [[],['B0'],['FL','FR'],['FL','FR','B0'],['FL','FR','BL','BR'],['FL','FR','BL','B0','BR']][Math.max(0,Math.min(5,n|0))]}
 function slotPos(key,name){
  if(typeof C9StadiumPack!=='undefined'&&C9StadiumPack.has(key)){
   const p=C9StadiumPack.slot(key,'first',name,spots[key])
   return p?{...p,H:actorHeight(key)}:null
  }
  // Compatibility with the original game before the stadium pack.
  const p=loc(key,SLOT_I[name])
  if(name[0]==='F')p.Y+=p.H*.42
  return p
 }
 function liveClock(actor){
  const group=motions[actor]
  let clip=0,pos=0,request=null,next=0,direction=1
  function reset(now){
   clip=0;pos=0;direction=1;request=null;next=now+group[0][0][1]
  }
  function cue(n,now){
   request=n
   if(!clip){
    const row=group[0]
    let before=0,after=0
    while(pos-before>0&&row[pos-before][0]!==0)before++
    while(pos+after<row.length&&row[pos+after][0]!==0)after++
    direction=before<after?-1:1
    next=Math.min(next,now+(row[pos][0]===0?0:28))
   }
  }
  function frame(now){
   if(now>=next){
    const row=group[clip]
    if(request!==null&&row[pos][0]===0&&(!clip||pos===row.length-1)){
     clip=request;request=null;pos=0;direction=1
    }else{
     pos+=direction
     if(pos<0||pos>=row.length){clip=request||0;request=null;pos=0;direction=1}
    }
    const ms=group[clip][pos][1],paced=clip?ms/Math.min(2,Math.max(1,gameSpeed)):ms
    next=Math.max(next,now-12)+(request!==null&&!clip?Math.min(ms,28):paced)
   }
   return group[clip][pos][0]
  }
  function state(){return {actor,clip,pos,request,cell:group[clip][pos][0]}}
  return {state,frame,cue,reset}
 }
 const live=team.map((_,k)=>liveClock(k))
 let action=0,lastSeen=0
 function reset(now=performance.now()){
  action=0;lastSeen=now
  live.forEach(c=>c.reset(now))
 }
 function result(side,attackWon){
  if(gameSkipped||inningSkip||side==='idle'){reset();return}
  action=(side==='player')===Boolean(attackWon)?1:2
  const now=performance.now()
  lastSeen=now
  live.forEach(c=>c.cue(action,now))
 }
 function sample(now,i){
  const own=c9CheerOwned()
  const j=formation(own.length).findIndex(n=>SLOT_I[n]===i)
  return j===-1?0:live[own[j]].frame(now)
 }
 function draw(g,key,now=performance.now()){
  if(!Object.prototype.hasOwnProperty.call(spots,key))return
  if((gameSkipped||inningSkip)&&action)reset(now)
  if(action&&now-lastSeen>2600)reset(now)
  lastSeen=now
  const own=c9CheerOwned()
  if(!own.length)return
  const [px,py,w]=spots[key],s=w*1.12/540*bgScale
  if(!(s>0))return
  const seats=[]
  formation(own.length).forEach((name,j)=>{
   const p=slotPos(key,name)
   if(p&&sheets[own[j]])seats.push({...p,k:own[j]})
  })
  seats.sort((a,b)=>a.Y-b.Y)
  g.save()
  try{
   g.translate(bgX+px*bgScale-270*s,bgY+py*bgScale-282*s)
   g.scale(s,s)
   for(const {X,Y,H,k} of seats){
    const im=sheets[k]
    if(im.naturalWidth!==768||im.naturalHeight!==768)continue
    const p=live[k].frame(now),cols=team[k].cols
    const src={x:128*(p%cols),y:128*Math.floor(p/cols)}
    g.save()
    try{
     g.translate(X,Y)
     g.fillStyle='#07152155';g.beginPath();g.ellipse(0,0,H*.30,H*.065,0,0,7);g.fill()
     const factor=s*H/116
     g.scale(1/s,1/s)
     if(typeof c9DrawPlayerCell==='function'){
      const zoom=typeof _lblView==='undefined'?1:(_lblView?.z||1)
      c9DrawPlayerCell(g,im,src,-64*factor,-122*factor,factor,zoom)
     }else{
      g.imageSmoothingEnabled=true
      g.drawImage(im,src.x,src.y,128,128,-64*factor,-122*factor,128*factor,128*factor)
     }
    }finally{g.restore()}
   }
  }finally{g.restore()}
 }
 const state=k=>live[k]?.state()
 reset()
 return {draw,result,reset,loc,sample,spots,formation,slotPos,state}
})();
// C9_FIELD_CELS_V1_END


const Hero9=(()=>{
// v259 — 로비 15차: 부위를 이어 붙이던 그리기를 전신 프레임 재생으로 바꿨다. 데이터는 05-v259-lobby-data.js(LOBBY15).
const names=['하린','유나','서윤','선수'],traits=['열혈 주장','장난꾸러기','차분한 전략가','기존 메인 비주얼'];
const greet=['준비됐죠? 첫 구부터 집중!','오늘 안타 몇 개 칠까요?','오늘은 바람이 좋네요.'];
let who=0,game=false,root,cv,g,say,act=null,held=null,raf=0,timer=0,last=0,shown=-1;
// 팩 mobile/engine.js 의 재생기(하린 · 유나 공통). 다음 동작을 미리 뽑아 두어(next) 그림을 먼저 풀어 놓는다.
class Actor{
 constructor(d){this.d=d;this.bags={normal:[],ng:[]};this.last={normal:null,ng:null};this.next={};this.reset(0);this.next.normal=this.draw('normal');this.next.ng=this.draw('ng')}
 get id(){return this.seq[this.pos][0]}
 get remaining(){return this.seq[this.pos][1]-this.elapsed}
 reset(i){this.key=null;this.amb=false;this.seq=this.d.idle;this.pos=i;this.elapsed=0}
 group(x,y){x=Math.floor(x);y=Math.floor(y);for(const [y0,rows] of this.d.ng[this.amb?0:this.pos]||[]){const r=rows[y-y0];if(r&&r[0]>=0&&r[0]<=x&&x<=r[1])return 'ng'}return 'normal'}
 draw(p){
  let deck=this.bags[p]
  if(!deck.length){deck=this.bags[p]=this.d.pools[p].slice();for(let i=deck.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[deck[i],deck[j]]=[deck[j],deck[i]]}}
  if(deck.length>1&&deck[deck.length-1]===this.last[p]){const j=Math.floor(Math.random()*(deck.length-1));[deck[j],deck[deck.length-1]]=[deck[deck.length-1],deck[j]]}
  return this.last[p]=deck.pop()
 }
 // v260 [사용자 지시] 서윤은 대기 그림이 없어 '첫 공 전 호흡'(s05)을 대기처럼 가끔 돌린다 — 대사는 그대로, 누르면 끊고 반응한다.
 breathe(){this.seq=this.d.clips[this.d.breath].frames;this.key=this.d.breath;this.amb=true;this.back=0;this.pos=0;this.elapsed=0}
 start(p){
  const key=this.next[p],c=this.d.clips[key]
  const [enter,exit,to]=c.routes[this.pos],hold=Math.min(40,Math.max(20,this.remaining))
  this.back=to;this.seq=[[this.id,hold],...enter,...c.frames,...exit];this.key=key;this.amb=false;this.pos=0;this.elapsed=0;this.next[p]=this.draw(p)
  return c
 }
 tick(ms){   // 갱신당 한 장만 넘긴다
  this.elapsed+=Math.max(0,Math.min(55,ms))
  if(this.remaining>0)return
  const extra=Math.min(this.d.debt,-this.remaining)
  if(this.pos+1<this.seq.length)this.pos++;else this.reset(this.key?this.back:0)
  this.elapsed=extra
 }
}
// 그림은 고른 한 명 것만, 지금 쓸 것(대기 · 재생 중 · 다음 두 동작)만 풀어 둔다 — 서윤은 263장이라 다 들고 있으면 휴대폰 메모리가 크다.
const pool=new Map();
// Seoyun 21 – 모든 표시는 전신 한 장. 기준 그림부터 앞으로만 연결한다.
class SeoyunActor extends Actor {
 breathe(){
  // 호흡을 연달아 뽑지 않는다. 다음 터치가 호흡이면 다른 한 장과 순서만 바꾼다.
  const k=this.d.breath
  if(this.next.normal===k){
   let deck=this.bags.normal
   if(deck.length){
    this.next.normal=this.draw('normal')
    deck.unshift(k)
   }else{
    this.next.normal=this.draw('normal')
    deck=this.bags.normal
    // 마지막 한 장은 자동으로 노출했다. 새 덱에 중복으로 더하지 않는다.
   }
   // 호흡이 덱 경계에 끼어도 직전의 일반 터치와 같은 반응은 뒤로 보낸다.
   if(this.next.normal===this.previousNormal){
    const j=deck.findIndex(id=>id!==k && id!==this.previousNormal)
    if(j>=0){
     this.next.normal=this.last.normal=deck[j]
     deck[j]=this.previousNormal
    }
   }
  }
  super.breathe()
 }
 start(p){
  const key=this.next[p], c=this.d.clips[key], lead=[]
  if(this.amb && this.id!==this.d.idle[0][0]){
   // 호흡의 어느 시점에서든 남은 눈뜨기만 거쳐 기본 자세로 복귀.
   // 지금 그림이 한 번도 노출되지 않은 채로 넘어가지 않도록 한다.
   lead.push([this.id, Math.min(48,Math.max(16,55-this.elapsed))])
   for(const pos of this.d.release[this.pos])lead.push([this.seq[pos][0],55])
  }
  this.seq=lead.concat(c.frames)
  this.back=0;this.key=key;this.amb=false;this.pos=0;this.elapsed=0
  if(p==='normal')this.previousNormal=key
  this.next[p]=this.draw(p)
  return c
 }
 tick(ms){
  const frame=this.pos
  super.tick(ms)
  if(this.pos!==frame)this.elapsed=Math.min(this.elapsed, Math.max(0,this.seq[this.pos][1]-40))
 }
}
function needSeoyun(){
 const d=act.d, ids=new Set([d.idle[0][0]])
 // 진행 중인 장면을 우선 로드한다. 다른 동작은 첫 진입부만 준비하고 탭에서 나머지를 푼다.
 if(!c9Reduced()){
  for(const r of act.seq.slice(act.pos))ids.add(r[0])
  for(const r of d.clips[d.breath].frames)ids.add(r[0])
  for(const k of [act.next.normal,act.next.ng])
   for(const r of d.clips[k].frames.slice(0,5))ids.add(r[0])
 }
 for(const i of pool.keys())if(!ids.has(i))pool.delete(i)
 for(const id of ids)if(!pool.has(id))loadSeoyun(d,id,0)
}
function loadSeoyun(d,id,retry){
 const im=new Image()
 pool.set(id,im);im.valid=false;im.decoding='async'
 const current=()=>pool.get(id)===im && act && act.d===d
 const fail=()=>{
  if(!current())return
  if(!retry)return loadSeoyun(d,id,1)
  im.bad=true
 }
 im.onload=async()=>{
  if(!current())return
  if(im.decode){try{await im.decode()}catch{if(!im.naturalWidth)return fail()}}
  if(current())im.valid=im.naturalWidth===d.w && im.naturalHeight===d.h
  if(!im.valid && current())fail()
 }
 im.onerror=fail
 im.src=d.files[id]
}

function need(){
 if(act instanceof SeoyunActor)return needSeoyun()
 const d=act.d,ids=new Set(d.idle.map(r=>r[0]));act.seq.forEach(r=>ids.add(r[0]));
 for(const k of [act.next.normal,act.next.ng,...(d.breath?[d.breath]:[])])d.clips[k].frames.forEach(r=>ids.add(r[0]));
 for(const i of pool.keys())if(!ids.has(i))pool.delete(i);
 for(const i of ids)if(!pool.has(i)){const im=new Image;im.src=d.files[i];pool.set(i,im);if(im.decode)im.decode().catch(()=>{})}
}
const ready=i=>{const im=pool.get(i);return !!(im && (act instanceof SeoyunActor ? im.valid : im.complete&&im.naturalWidth))};
function paint(){
 if(act.id===shown||!ready(act.id))return
 const d=act.d;g.clearRect(0,0,cv.width,cv.height)
 g.drawImage(pool.get(act.id),Math.round(d.at[0]/d.scale-d.eye[0]),Math.round(d.at[1]/d.scale-d.eye[1]));shown=act.id
}
const visible=()=>!document.hidden&&(!game||document.getElementById('s-lobby').classList.contains('on'));
function stop(){cancelAnimationFrame(raf);clearTimeout(timer);raf=timer=0}
function loop(now){
 raf=0;if(who===3||!act)return
 // v258 [사용자 지시] 연출 효과 끔이면 로비 치어리더도 멈춘다 — 기본 자세 한 장만.
 if(c9Reduced()){
  if(act.key||act.pos)act.reset(0)
  if(who===2){need();if(pool.get(act.id)?.bad)return}
  paint();if(shown!==act.id)timer=setTimeout(loop,60);return
 }
 if(!visible()){last=0;timer=setTimeout(loop,220);return}
 now=performance.now();const was=act.key
 const n=act.pos+1<act.seq.length?act.seq[act.pos+1][0]:act.id
 if(who===2 && (pool.get(act.id)?.bad||pool.get(n)?.bad)){
  if(pool.get(0)?.bad){stop();return}
  act.reset(0);say.textContent=greet[who];need()
 }else if(ready(act.id)&&ready(n))act.tick(last?now-last:0)   // 다음 장이 아직이면 건너뛰지 않고 기다린다
 last=now;paint()
 if(was&&!act.key){say.textContent=greet[who];need()}
 if(!act.key&&act.d.idle.length===1&&shown===act.id){last=0;timer=setTimeout(()=>{if(who!==3&&act&&!act.key&&visible()&&!c9Reduced()){
  act.breathe();if(who===2)need()
 }loop()},1600+Math.random()*1800);return}   // 서윤: 원화로 1.6~3.4초 쉬고 호흡
 raf=requestAnimationFrame(loop)
}
function wake(){stop();last=0;loop()}
function choice(){let v=3;try{const s=game?G.player.settings?.homeHero:localStorage.getItem('callup9hero');if(s!==undefined&&s!==null&&s!=='')v=Number(s)}catch{}return v===3||c9CheerOwned().includes(v)?v:3}
function select(k,save=true){
 who=k;held=null;if(save){try{if(game){G.player.settings=G.player.settings||{};G.player.settings.homeHero=k;saveGame()}else localStorage.setItem('callup9hero',k)}catch{}}
 stop();pool.clear();act=null;root.hidden=k===3;root.closest('#s-lobby')?.classList.toggle('h9active',k!==3)
 if(k<3){
  const d=LOBBY15[k];act=k===2?new SeoyunActor(d):new Actor(d);shown=-1;cv.width=Math.round(368/d.scale);cv.height=Math.round(760/d.scale);cv.style.imageRendering=k===2?'auto':'pixelated'
  say.dataset.name=names[k];say.style.setProperty('--accent',['#62efe0','#ffbd61','#d3baff'][k]);say.textContent=greet[k];cv.setAttribute('aria-label',names[k]+' 응원하기');need();wake()
 }
 document.querySelectorAll('[data-h9]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.h9===k))
}
function options(){const own=c9CheerOwned();return '<div class="h9options">'+[...own.slice().sort(),3].map(i=>'<button type="button" data-h9="'+i+'" aria-pressed="'+(i===who)+'" onclick="Hero9.select('+i+')"><b>'+names[i]+'</b><small>'+traits[i]+'</small></button>').join('')+'</div>'+(own.length?'':'<div class="h9note">굿즈샵에서 치어리더를 데려오면 메인 캐릭터로 고를 수 있습니다.</div>')}
function speak(line){say.textContent=line;say.classList.remove('fresh');void say.offsetWidth;say.classList.add('fresh')}
function react(p){
 if(!act||(act.key&&!act.amb))return   // 동작 중에는 새 입력을 받지 않는다(팩 규칙)
 if(c9Reduced()){const k=act.next[p];act.next[p]=act.draw(p);speak(act.d.clips[k].line);return}   // v258: 끔 — 대사만 바뀌고 몸은 그대로
 speak(act.start(p).line);need();wake()
}
function hit(e){   // 화면 → 원화 좌표 · 지금 장의 불투명 칸만
 const r=cv.getBoundingClientRect(),cx=Math.floor((e.clientX-r.left)*cv.width/r.width),cy=Math.floor((e.clientY-r.top)*cv.height/r.height),d=act.d
 if(cx<0||cy<0||cx>=cv.width||cy>=cv.height||!g.getImageData(cx,cy,1,1).data[3])return null
 return act.group(cx-Math.round(d.at[0]/d.scale-d.eye[0]),cy-Math.round(d.at[1]/d.scale-d.eye[1]))
}
function connect(){
 select(choice(),false)
 cv.onpointerdown=e=>{if(!e.isPrimary||e.button!==0||!act||(act.key&&!act.amb))return;const p=hit(e);if(!p)return;held={id:e.pointerId,p};cv.setPointerCapture(e.pointerId)}
 cv.onpointerup=e=>{if(held?.id!==e.pointerId)return;const p=held.p;held=null;react(p)}
 cv.onlostpointercapture=cv.onpointercancel=()=>held=null
 cv.onkeydown=e=>{if(!e.repeat&&(e.key==='Enter'||e.key===' ')){e.preventDefault();react('normal')}}
}
function setup(host,isgame){
 game=isgame;root=document.createElement('div');root.className='h9hero';host.append(root);
 root.innerHTML='<canvas width="368" height="760" tabindex="0" role="button"></canvas><span class="h9say" aria-live="polite"></span>';
 cv=root.firstChild;g=cv.getContext('2d');say=root.lastChild;
 const st=document.createElement('style');st.textContent=`
 #s-lobby.h9active .lb-hero-pl{visibility:hidden!important}.h9hero{position:absolute;inset:0;pointer-events:none;overflow:hidden}.h9hero[hidden]{display:none!important}.h9hero canvas{display:block;position:absolute;left:50%;transform:translateX(-50%);height:100%;aspect-ratio:300/300;width:auto;max-width:none;touch-action:none;cursor:pointer;pointer-events:auto;image-rendering:pixelated}
 #s-lobby .lb-hero .h9hero{inset:-3px 0 -64px -5%;z-index:0}#s-lobby .h9hero canvas{left:48%;height:auto;width:98%;bottom:45px}#s-lobby .lb-quick{z-index:4}#s-lobby .lb-cta{position:relative;z-index:5}
 .h9say{position:absolute;bottom:4%;left:50%;transform:translateX(-50%);font:800 clamp(12px,3.45vw,16px) system-ui;white-space:nowrap;color:#102c51;padding:9px 15px;border-radius:15px;background:#fff;border:2px solid #142d56;box-shadow:0 3px #10264b55}
 #s-lobby .h9say{bottom:calc(64px + 5%);left:46%}.h9say.fresh{animation:h9pop .23s ease-out}html.c9-rm .h9say.fresh{animation:none}@keyframes h9pop{from{opacity:.25;transform:translate(-50%,7px)}}
 .h9options{display:grid;grid-template-columns:repeat(2,1fr);gap:7px;margin:8px 0}.h9options button{padding:10px 5px;border-radius:12px;background:#102d53;border:1px solid #527197;color:#fff;cursor:pointer;font:700 15px system-ui}.h9options small{display:block;margin-top:3px;font:500 12px system-ui}.h9options button[aria-pressed=true]{color:#06374a;background:#72f3de;border-color:#89ffff}`;document.head.append(st);
 connect();
 window.addEventListener('c9motion',()=>{if(who===2 && act){if(c9Reduced()&&act.key)say.textContent=greet[who];need()}if(who!==3)wake()})   // v258: 연출 효과를 바꾸면 바로 멈추거나 다시 움직인다
 if(game)new MutationObserver(()=>{if(choice()!==who)select(choice(),false)}).observe(document.getElementById('s-lobby'),{attributes:true,attributeFilter:['class']});
}
function thumb(c,k){const d=LOBBY15[k],[x0,y0,s]=d.face,im=Object.assign(new Image,{src:d.files[d.idle[0][0]]});im.addEventListener('load',()=>{const x=c.getContext('2d');x.clearRect(0,0,c.width,c.height);x.imageSmoothingEnabled=true;x.imageSmoothingQuality='high';x.drawImage(im,x0,y0,s,s,0,0,c.width,c.height)},{once:true})}
return {setup,options,select,react,thumb,stop,state:()=>act&&{who,key:act.key,amb:act.amb,pos:act.pos,id:act.id,shown,held:pool.size,next:{...act.next}},current:()=>who,sync:()=>{if(root&&choice()!==who)select(choice(),false)}}
})();
function setupCaptain(){const hero=document.querySelector('#s-lobby .lb-hero');if(hero&&!hero.querySelector('.h9hero'))Hero9.setup(hero,true)}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',setupCaptain);else setupCaptain();

