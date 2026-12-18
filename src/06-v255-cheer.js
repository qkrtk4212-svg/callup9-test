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
const names=['하린','유나','서윤','선수'],traits=['열혈 주장','장난꾸러기','차분한 전략가','기존 메인 비주얼'];
const words=[
['준비됐죠? 첫 구부터 집중!','리본 꽉 묶고, 출발!','바람이 꽤 세네요!','좋아, 기세를 몰아서!','눈빛부터 이기고 가요!','어디 보세요? 저쪽요?','좋아요, 사인 확인!','파이팅! 한 번 더!','손바닥 맞춰 볼까요?','승리를 향해 주먹 위로!','9번은 제가 지킬게요!','유니폼 각 잡고!','팀 컬러, 어때요?','응원 준비 완료!','이쪽으로 흔들까요?','더 크게! 다 같이!'],
['오늘 안타 몇 개 칠까요?','이 별핀, 귀엽죠?','앗, 앞머리 사수!','바람 머리 완성!','눈싸움? 제가 이겼죠!','고개가 빙글빙글~','눈빛으로 통했죠?','안녕! 사진 찍어 줘요!','자, 제 박자 따라 해요!','짜잔! 홈런 예고!','9를 거꾸로 하면?','구김 펴 주는 거예요?','유니폼도 춤춘다!','반짝이 폭탄 갑니다!','살랑살랑, 이렇게요?','팡팡! 터져라 안타!'],
['오늘은 바람이 좋네요.','머리띠, 잘 어울리나요?','천천히 빗어 주세요.','바람이 지나갔네요.','조용히 눈을 맞춰요.','시선은 공을 따라서.','알겠어요. 비밀 사인이죠?','약속해요, 끝까지.','이 속도로 맞출게요.','호흡이 딱 맞네요.','제가 좋아하는 번호예요.','옷매무새가 정리됐네요.','한결 가벼워졌어요.','작은 응원도 닿을 거예요.','물결처럼 부드럽게.','이번엔 저도 힘껏!']];
let who=0,game=false,root,cv,g,say,portrait=[],model,stamp=-9999,region=0,gesture=0,held=null,dx=0,dy=0,wind=1,prev=0;
const clamp=(a,l=0,h=1)=>Math.max(l,Math.min(h,a)),sq=x=>x*x;
function choice(){let v=3;try{const s=game?G.player.settings?.homeHero:localStorage.getItem('callup9hero');if(s!==undefined&&s!==null&&s!=='')v=Number(s)}catch{}return v===3||c9CheerOwned().includes(v)?v:3}
function select(k,save=true){who=k;const hint=document.getElementById('reactionHint');if(hint)hint.textContent='손을 톡 누르거나 폼폼을 위로 쓸어보세요.';held=null;dx=dy=0;stamp=-9999;if(save){try{if(game){G.player.settings=G.player.settings||{};G.player.settings.homeHero=k;saveGame()}else localStorage.setItem('callup9hero',k)}catch{}}
 stop();root.hidden=k===3;root.closest('#s-lobby')?.classList.toggle('h9active',k!==3);if(k<3){model=portrait[k];say.dataset.name=names[k];say.style.setProperty('--accent',['#62efe0','#ffbd61','#d3baff'][k]);idle();say.textContent=words[k][0];cv.setAttribute('aria-label',names[k]+' 응원하기')}
 document.querySelectorAll('[data-h9]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.h9===k))}
function options(){const own=c9CheerOwned();return '<div class="h9options">'+[...own.slice().sort(),3].map(i=>'<button type="button" data-h9="'+i+'" aria-pressed="'+(i===who)+'" onclick="Hero9.select('+i+')"><b>'+names[i]+'</b><small>'+traits[i]+'</small></button>').join('')+'</div>'+(own.length?'':'<div class="h9note">굿즈샵에서 치어리더를 데려오면 메인 캐릭터로 고를 수 있습니다.</div>')}
const files=[["assets/cheer/lobby/0-00.webp", "assets/cheer/lobby/0-01.webp", "assets/cheer/lobby/0-02.webp", "assets/cheer/lobby/0-03.webp", "assets/cheer/lobby/0-04.webp", "assets/cheer/lobby/0-05.webp", "assets/cheer/lobby/0-06.webp", "assets/cheer/lobby/0-07.webp", "assets/cheer/lobby/0-08.webp", "assets/cheer/lobby/0-09.webp", "assets/cheer/lobby/0-10.webp", "", "assets/cheer/lobby/0-12.webp", "", "", "assets/cheer/lobby/0-15.webp", "", "", "", "assets/cheer/lobby/0-19.webp", "assets/cheer/lobby/0-20.webp", "assets/cheer/lobby/0-21.webp", "assets/cheer/lobby/0-22.webp", "assets/cheer/lobby/0-23.webp", "assets/cheer/lobby/0-24.webp", "assets/cheer/lobby/0-25.webp", "assets/cheer/lobby/0-26.webp", "assets/cheer/lobby/0-27.webp", "assets/cheer/lobby/0-28.webp"], ["assets/cheer/lobby/1-00.webp", "assets/cheer/lobby/1-01.webp", "assets/cheer/lobby/1-02.webp", "assets/cheer/lobby/1-03.webp", "assets/cheer/lobby/1-04.webp", "assets/cheer/lobby/1-05.webp", "assets/cheer/lobby/1-06.webp", "assets/cheer/lobby/1-07.webp", "assets/cheer/lobby/1-08.webp", "assets/cheer/lobby/1-09.webp", "assets/cheer/lobby/1-10.webp", "", "assets/cheer/lobby/1-12.webp", "", "", "assets/cheer/lobby/1-15.webp", "", "", "", "assets/cheer/lobby/1-19.webp", "assets/cheer/lobby/1-20.webp", "assets/cheer/lobby/1-21.webp", "assets/cheer/lobby/1-22.webp", "assets/cheer/lobby/1-23.webp", "assets/cheer/lobby/1-24.webp", "assets/cheer/lobby/1-25.webp", "assets/cheer/lobby/1-26.webp", "assets/cheer/lobby/1-27.webp", "assets/cheer/lobby/1-28.webp"], ["assets/cheer/lobby/2-00.webp", "assets/cheer/lobby/2-01.webp", "assets/cheer/lobby/2-02.webp", "assets/cheer/lobby/2-03.webp", "assets/cheer/lobby/2-04.webp", "assets/cheer/lobby/2-05.webp", "assets/cheer/lobby/2-06.webp", "assets/cheer/lobby/2-07.webp", "assets/cheer/lobby/2-08.webp", "assets/cheer/lobby/2-09.webp", "assets/cheer/lobby/2-10.webp", "", "assets/cheer/lobby/2-12.webp", "", "", "assets/cheer/lobby/2-15.webp", "", "", "", "assets/cheer/lobby/2-19.webp", "assets/cheer/lobby/2-20.webp", "assets/cheer/lobby/2-21.webp", "assets/cheer/lobby/2-22.webp", "assets/cheer/lobby/2-23.webp", "assets/cheer/lobby/2-24.webp", "assets/cheer/lobby/2-25.webp", "assets/cheer/lobby/2-26.webp", "assets/cheer/lobby/2-27.webp", "assets/cheer/lobby/2-28.webp"]],solo=-1;
// Offsets in 300px character space. Register the pelvis, never the moving hand or hair.
const base=[
 [[-14,23],[-11,12],[12,13],[-11,7],[9,12],[-3,12],[-4,20],[2,17],[8,20],[11,22],[-8,13],[-14,15],[0,15],[5,15],[0,13]],
 [[-4,24],[-8,4],[9,12],[-2,9],[5,10],[3,0],[-7,10],[0,19],[3,18],[4,21],[-2,20],[0,16],[1,4],[3,4],[-2,5]],
 [[-6,29],[-5,11],[6,24],[0,11],[3,10],[-1,11],[-7,20],[-3,19],[0,23],[3,26],[-3,24],[-14,24],[7,12],[9,12],[-2,21]]
];
function registration(k,n,j){
 let [x,y]=base[k][n];
 if(n===6)x=0;
 if(n===4&&k===2)x+=11;
 if(n===0)y-=[[0,3,4,5,9,16],[0,3,8,13,19,23],[0,6,11,16,21,28]][k][j];
 if(n===2)x-=[[0,2,2,4,7,10],[0,3,5,5,8,11],[0,0,1,2,4,6]][k][j];
 if(n===4)x-=[[0,4,6,8,11,13],[0,4,7,9,10,11],[0,5,12,18,25,33]][k][j];
 if(n===11)x+=[[0,15,27,33,27,14],[0,12,21,24,20,12],[0,14,25,32,26,16]][k][j];
 if(n===12&&k===1)y += [0,0,0,0,3,2][j];
 return [x,y]
}
const motion=['고개 끄덕이기','머리 정돈','바람 맞기','윙크','시선 따라가기','볼 옆 사인','안녕','하이파이브','파이팅','등번호 가리키기','옷매무새 정돈','돌아서기','폼폼 모으기','폼폼 올리기','더블 응원','대기'];
const fits=[[[171.02, 73.96, 1.02, 42], [174.0, 84.94, 0.94, 26], [148, 86, 0.91, 27], [174, 92, 1, 15], [158.0, 88.94, 0.94, 39], [165.06, 87.0, 0.94, 27], [165.9, 80.0, 0.9, 29], [160.0, 83.9, 0.9, 31], [156.89, 80.89, 0.89, 30], [148.0, 78.0, 0.85, 28], [171.82, 86.91, 0.91, 40], [154, 81, 1, 40], [162.0, 86.0, 0.92, 28], [147, 82, 0.94, 29], [162, 89, 0.87, 27], [174, 92, 1, 0], [161, 90, 0.97, 33], [128, 87, 0.98, 43], [159, 97, 0.85, 33], [174, 92, 1, 11], [174, 92, 1, 11], [166, 91, 1, 30], [166, 90, 1, 31], [166, 89, 1, 31], [166, 89, 1, 31], [169, 85, 0.94, 32], [169, 84, 0.94, 33], [169, 84, 0.94, 33], [169, 84, 0.94, 33]], [[164, 51, 1, 40], [167, 81, 1, 36], [146, 77, 0.93, 32], [161, 77, 1, 18], [156.0, 75.08, 0.92, 29], [156, 84, 1, 34], [167.0, 75.0, 0.97, 33], [156.0, 72.0, 0.94, 35], [149.0, 68.0, 0.91, 30], [145.0, 67.88, 0.88, 38], [156.0, 68.0, 0.91, 31], [157, 70, 1, 35], [157.0, 79.97, 0.97, 30], [151, 79, 0.97, 32], [157, 81, 0.89, 33], [162, 76, 1, 0], [150, 78, 1, 32], [133, 82, 0.98, 45], [158, 79, 0.9, 40], [161, 76, 1, 15], [161, 76, 1, 15], [163, 75, 0.97, 26], [162, 75, 0.97, 27], [162, 75, 0.97, 27], [162, 75, 0.97, 27], [157, 75, 0.97, 33], [157, 74, 0.97, 34], [157, 75, 0.97, 34], [157, 75, 0.97, 34]], [[157.0, 48.2, 0.98, 40], [161.0, 78.0, 0.94, 28], [143, 70, 0.91, 29], [156, 78, 1, 16], [149.0, 79.0, 0.98, 33], [155, 78, 1, 27], [161.94, 72.06, 0.94, 27], [152.07, 71.0, 0.93, 37], [149.0, 72.0, 0.89, 27], [149.85, 66.15, 0.85, 35], [153.0, 66.0, 0.88, 32], [153, 71, 0.95, 43], [146.0, 76.0, 0.95, 29], [141, 76, 0.94, 33], [152, 75, 0.87, 32], [156, 78, 1, 0], [146, 77, 1, 32], [117, 80, 1, 50], [151, 78, 0.84, 38], [156, 77, 1, 13], [156, 77, 1, 12], [146, 77, 1, 27], [146, 76, 1, 27], [146, 76, 1, 26], [146, 76, 1, 26], [150, 76, 1, 33], [150, 77, 1, 33], [150, 76, 1, 32], [150, 76, 1, 32]]];
const legs=new Image,pom=new Image;legs.src="assets/cheer/lobby/clean19.webp";pom.src="assets/cheer/lobby/legs19.webp";
let timer,active=15,idling=true,serial=0,current=null,queue=[],pending=null,phase='idle',lastTick=0;
const speed=[.98,.92,1.06]
function stop(){clearTimeout(timer);++serial;pending=null;queue=[];current=null}
function rest(){
 const hold=[630,225,178,210,195,296]
 const q=[]
 for(let n=0;n<4;n++){
  for(let i=0;i<6;i++)q.push([15,i,hold[i]])
  if(n===1||n===3)q.push([3,1,42],[3,2,37],[3,3,70],[3,2,38],[3,1,44],[15,0,240])
 }
 return q
}
function reversePath(q){
 return q.slice(0,-1).reverse().map(([s,j,d])=>[s,j,Math.min(90,d)])
}
function idle(){
 stop();if(who===3)return
 active=15;phase='idle';idling=true;say.textContent=words[who][0];queue=rest();tick()
}
function eventIdle(){
 phase='event'
 const q=[0,1,2,3,4,5].map((j)=>[19,j,[100,90,95,115,135,900][j]])
 queue=[...q,...reversePath(q),[15,0,250]]
}
function pathway(k,n){
 const row=(s,js,ms=60)=>js.map(j=>[s,j,ms])
 const chest=row(21,[0,1,2,3,4,5],53)
 const lower=[...chest,...row(22,[0,1,2,3,4],58)]
 const loose=[...chest,...row(22,[1,2],56),...row(20,[3,4],65)]
 const intro=()=>{
  if(n===11&&k===0)return [...loose,[20,5,65]]
  if(n===2||n===9)return [...loose,[20,5,62]]
  if(n===14)return [...lower,[22,5,70]]
  if([5,7,8].includes(n))return chest
  if(k===1&&[1,6,10].includes(n))return chest.slice(0,n===1?4:5)
  if(k===0&&n===1)return chest.slice(0,2)
  if(k===2&&n===6)return chest.slice(0,3)
  return []
 }
 const prep=intro()
 let body=[]
 if(n===11)body=[...row(23,[0,1,2,3,4,5],70),...row(24,[0,1,2,3,4,5],79)]
 else if(n>=12){
  if(n===12)body=[...row(12,[0,1,2],68),...row(25,[0,1,2,3,4,5],83)]
  if(n===13)body=row(26,[0,1,2,3,4,5],91)
  if(n===14)body=[...row(27,[0,1,2,3,4,5],64),...row(28,[0,1,2,3,4,5],74)]
  body[body.length-1][2]=235
 }else{
  const beats=n===6?[0,1,2,3,4,3,2,3,4,5]:n===0?[1,2,3,4,5]:[0,1,2,3,4,5]
  body=beats.map(j=>[n,j,(n===3?[68,54,46,54,75,185]:[68,73,79,83,95,195])[j]])
 }
 if(n===11)body[body.length-1][2]=248
 return [...prep,...body,...reversePath(body),...prep.slice().reverse()]
}
function start(n){
 active=n;phase='reaction';idling=false
 react(Math.floor(n/3),n%3)
 queue=[...pathway(who,n),[15,0,124]]
}

function preview(n){
 if(who===3||n<0||n>14)return
 if(phase==='reaction'){pending=n;return}
 const [s,j]=current||[15,0]
 clearTimeout(timer)
 start(n)
 let settle=[]
 if(s===19||s===3){for(let p=j-1;p>=0;p--)settle.push([s,p,55,true]);settle.push([15,0,50])}
 else if(s===15&&j){if(j<=2){for(let p=j-1;p>=0;p--)settle.push([15,p,48])}else{for(let p=j+1;p<=5;p++)settle.push([15,p,48]);settle.push([15,0,48])}}
 queue.unshift(...settle)
 tick()
}
function tick(){
 if(who===3)return
 if(document.hidden||!cv.offsetWidth){timer=setTimeout(tick,220);return}
 if(!queue.length){
  if(pending!==null){const n=pending;pending=null;start(n)}
  else if(phase==='idle')eventIdle()
  else return idle()
 }
 const next=queue[0],im=portrait[who][next[0]]
 if(!im.naturalWidth||!legs.naturalWidth||!pom.naturalWidth){timer=setTimeout(tick,40);return}
 current=queue.shift()
 render(current[0],current[1],current[3])
 timer=setTimeout(tick,current[2]*speed[who])
}
function choose(n){stop();active=n;phase='reaction';idling=false;render(n,0)}
function seek(j){render(active,j)}


function render(sheet,pose,settling=false){
 const k=who,im=portrait[k][sheet],w=im.naturalHeight
 const [cx,eye,ratio]=fits[k][sheet],s=1/ratio
 const reg=sheet<15?registration(k,sheet,pose):[0,0],ref=sheet<15?registration(k,sheet,0):[0,0]
 let xx=184,yy=[119,104,104][k]
 if(sheet===0)yy-=[14,16,18][k]
 if(sheet===17)xx-=[18,15,22][k]
 if(sheet===18)xx-=6
 if(sheet===23||sheet===24){
  const t=pose+(sheet===24?6:0)
  xx+=[[0,0,2,6,12,17,21,24,24,23,23,23],[0,0,1,4,7,11,13,14,14,13,12,12],[0,0,1,4,7,9,11,12,12,11,10,10]][k][t]
 }
 const x=Math.round(xx+(reg[0]-ref[0]-cx)*s),y=Math.round(yy+(reg[1]-ref[1]-eye)*s)
 const [ax,ay,z]=[[254,461,.595],[638,467,.565],[1028,438,.61]][k]
 const bx=[196,183,175][k],by=yy+[172,168,172][k]+(sheet===0?[14,16,18][k]:0)
 const low=sheet<11||sheet===15||(sheet>=19&&sheet<=21)
 g.clearRect(0,0,368,760);g.save();g.imageSmoothingEnabled=false
 const fullHem=k===2&&[2,6,7,8,9,10,14,18].includes(sheet)
 const startY=fullHem?528:ay+12
 g.drawImage(low&&!fullHem?pom:legs,k*418,startY,418,1200-startY,Math.round(bx+(418*k-ax)*z),by+Math.round((startY-ay)*z),418*z,(1200-startY)*z)
 g.translate(x,y);g.scale(s,s)
 g.drawImage(im,w*pose,0,w,w,0,0,300,300)
 if(!settling&&sheet===3&&phase==='reaction'&&active===3&&!idling&&pose>=2){
  const [u,v]=[[158,96],[145,81],[142,82]][k]
  g.beginPath();g.ellipse(u,v,14,10,-.2,0,Math.PI*2);g.clip()
  g.drawImage(im,w,0,w,w,0,0,300,300)
 }
 g.restore()
}

const previous=Array.from({length:3},()=>Array(5).fill(-1))
function randomMotion(zone){
 if(who===3)return
 let last=previous[who][zone],v=Math.floor(Math.random()*(last<0?3:2))
 if(last>=0&&v>=last)v++
 previous[who][zone]=v
 preview(zone*3+v)
}
function connect(){
 portrait=files.map(row=>row.map(url=>{let im=new Image;if(url)im.src=url;return im}))
 select(choice(),false)
 cv.onpointerdown=e=>{
  if(!e.isPrimary||e.button!==0)return
  const r=cv.getBoundingClientRect(),x=(e.clientX-r.left)*368/r.width-8,y=(e.clientY-r.top)*760/r.height-(who===0?31:19)
  const zone=x>209&&y>193?4:x<134&&y>(who===1?65:99)?2:y<63||(y<125&&Math.abs(x-176)>51)?0:y<132?1:3
  held={id:e.pointerId,zone};cv.setPointerCapture(e.pointerId)
 }
 cv.onpointerup=e=>{if(held?.id!==e.pointerId)return;const zone=held.zone;held=null;randomMotion(zone)}
 cv.onlostpointercapture=cv.onpointercancel=()=>held=null
 cv.onkeydown=e=>{if(!e.repeat&&(e.key==='Enter'||e.key===' ')){e.preventDefault();randomMotion(region)}}
}


function react(i,j){stamp=performance.now();const hint=document.getElementById('reactionHint');if(hint){document.getElementById('zone').selectedIndex=i;document.getElementById('kind').selectedIndex=j}if(hint)hint.textContent=names[who]+'  ·  '+['머리','얼굴','손과 팔','유니폼','폼폼'][i]+'  /  '+['탭','드래그','스와이프'][j];region=i;gesture=j;say.textContent=words[who][1+i*3+j];say.classList.remove('fresh');void say.offsetWidth;say.classList.add('fresh')}
function setup(host,isgame){
 game=isgame;root=document.createElement('div');root.className='h9hero';host.append(root);
 root.innerHTML='<canvas width="368" height="760" tabindex="0" role="button"></canvas><span class="h9say" aria-live="polite"></span>';
 cv=root.firstChild;g=cv.getContext('2d');say=root.lastChild;
 const st=document.createElement('style');st.textContent=`
 #s-lobby.h9active .lb-hero-pl{visibility:hidden!important}.h9hero{position:absolute;inset:0;pointer-events:none;overflow:hidden}.h9hero[hidden]{display:none!important}.h9hero canvas{display:block;position:absolute;left:50%;transform:translateX(-50%);height:100%;aspect-ratio:300/300;width:auto;max-width:none;touch-action:none;cursor:pointer;pointer-events:auto;image-rendering:pixelated}
 #s-lobby .lb-hero .h9hero{inset:-3px 0 -64px -5%;z-index:0}#s-lobby .h9hero canvas{left:48%;height:auto;width:98%;bottom:45px}#s-lobby .lb-quick{z-index:4}#s-lobby .lb-cta{position:relative;z-index:5}
 .h9say{position:absolute;bottom:4%;left:50%;transform:translateX(-50%);font:800 clamp(12px,3.45vw,16px) system-ui;white-space:nowrap;color:#102c51;padding:9px 15px;border-radius:15px;background:#fff;border:2px solid #142d56;box-shadow:0 3px #10264b55}
 #s-lobby .h9say{bottom:calc(64px + 5%);left:46%}.h9say.fresh{animation:h9pop .23s ease-out}@keyframes h9pop{from{opacity:.25;transform:translate(-50%,7px)}}
 .h9options{display:grid;grid-template-columns:repeat(2,1fr);gap:7px;margin:8px 0}.h9options button{padding:10px 5px;border-radius:12px;background:#102d53;border:1px solid #527197;color:#fff;cursor:pointer;font:700 15px system-ui}.h9options small{display:block;margin-top:3px;font:500 12px system-ui}.h9options button[aria-pressed=true]{color:#06374a;background:#72f3de;border-color:#89ffff}`;document.head.append(st);
 connect();
 if(game)new MutationObserver(()=>{if(choice()!==who)select(choice(),false)}).observe(document.getElementById('s-lobby'),{attributes:true,attributeFilter:['class']});
}
function thumb(c,k){const im=portrait[k]?.[15]||Object.assign(new Image,{src:files[k][15]});const go=()=>{const x=c.getContext('2d');x.clearRect(0,0,c.width,c.height);x.imageSmoothingEnabled=true;x.drawImage(im,40,0,220,220,0,0,c.width,c.height)};if(im.complete&&im.naturalWidth)go();else im.addEventListener('load',go,{once:true})}
return {setup,options,select,preview,idle,seek,stop,choose,thumb,current:()=>who,sync:()=>{if(root&&choice()!==who)select(choice(),false)}}
})();
function setupCaptain(){const hero=document.querySelector('#s-lobby .lb-hero');if(hero&&!hero.querySelector('.h9hero'))Hero9.setup(hero,true)}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',setupCaptain);else setupCaptain();

