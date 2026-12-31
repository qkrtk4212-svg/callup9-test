/* ══════════════════════════════════════════════════════════════
   06-render.js — Canvas 2D 렌더링, 스프라이트, 트윈, 주루/수비 연출
   원본 game.js 4592~6900행에서 분할 (v95).
   ※ 클래식 스크립트다. 파일 간 전역 스코프를 공유하므로 로드 순서가
     곧 의존 순서다. game.html 의 <script> 순서를 바꾸지 말 것.
     (인라인 onclick 60곳이 전역 함수를 참조해 ES module 로 못 바꾼다)
   ══════════════════════════════════════════════════════════════ */

// ════════════════════ CANVAS 2D 경기 엔진 (재설계) ════════════════════
// 논리 필드 좌표 400×400. 캔버스 버퍼는 컨테이너 크기에 맞춰 동적 생성.
// viewBox 스케일링 없이 실제 픽셀 좌표 기반 + 32×32 스프라이트.

const FW = 560, FH = 420;                       // 경기장 이미지(1200×900) 비율 4:3
// ── 기본(공터 기준) 논리좌표. 구장 전환 시 applyFieldGeometry()가 맵별 값으로 덮어쓴다. ──
let PLATE  = { x:274, y:332 };
let MOUND  = { x:277, y:270 };
let BASEPT = { 1:{x:322,y:288}, 2:{x:274,y:249}, 3:{x:226,y:288}, home:{x:274,y:332} };
// v63: 펜스 반경을 '구장별 변수'로 전환.
//   이전엔 전역 상수(174/172, asset_10=pro 1회 실측)였는데, deriveFielders()는 구장별 ofK로
//   외야수 정위치(FHOME)를 독립 계산한다. ofK가 큰 구장(공터 depth 1.5)은 FHOME 반경이
//   174를 넘어(실측 r=211) clampToField(허용≈144) 밖에 놓였다.
//   → moveActor(외야수)는 목적지를 클램프해 (182,219)까지만 이동하는데,
//     returnFielders()는 클램프 안 된 FHOME(140,168)으로 강제대입 → 65유닛 순간이동.
//     lf/cf/rf가 Promise.all로 동시에 발생 → "야수들이 한 번에 이상해짐"(v58~v62 미해결).
//   해결: 펜스 반경을 구장별로 두고, deriveFielders 산출 깊이에서 역산해 항상 FHOME을 감싸게 한다.
//   기본값은 pro 실측(174/172). applyFieldGeometry()가 구장 전환 시 갱신한다.
let FENCE_RP = 174, FENCE_RC = 172;            // 펜스 반경(구장별). RP=파울선쪽, RC=중앙
let FHOME = {
  pitcher:{x:277,y:270}, catcher:{x:274,y:357},
  '1b':{x:320,y:281}, '2b':{x:300,y:255}, ss:{x:248,y:255}, '3b':{x:228,y:281},
  lf:{x:212,y:232}, cf:{x:274,y:214}, rf:{x:336,y:232}
};
let STADIUM = null;                            // 경기장 배경 이미지
let BALL_IMG = null, BALL_IMG_OK = false;      // 경기용 공 이미지(asset_4)
// ── 특별 메시지(이펙트) 시스템 ──
/* v266: A급 8종은 v12 확정 연출(src/06-v266-major-fx.js · C9Major)로 바뀌었다. 옛 그림(fx-*.webp)은 받지도 그리지도 않는다 —
   옛 그림과 새 연출이 겹쳐 나오지 않게 표 자체를 뺐다. */
const MAJOR_KEYS = new Set(['homerun','reverse','doublePlay','triplePlay','fullcount','grandslam','walkoff','cycle']);
let curFullCount = null;   // 풀카운트 히어로 컷인(C9Major 장면)
let _fcShownThisAB = false;   // 이 타석에서 풀카운트를 이미 표시했는지(타석당 1회 보장)
let curFx = null;        // A급 장면(풀카운트 외 7종 · C9Major)
let pushedFx = null;     // v161 의 밀려나는 그림 — v266 부터 쓰지 않는다(더블 → 트리플 전환은 한 장면 안에서)
let curBanner = null;    // B급 코드 배너 {text,sub,t0,dur,warm}
let floats = [];         // C급 플로팅 텍스트 [{x,y,text,color,t0,dur}]
// ── 구장(배경) 시스템 v2.7 ──
// 선수 논리좌표(PLATE/BASEPT/FHOME)는 고정. 구장마다 배경 다이아몬드 위치·종횡비가 달라
//  홈플레이트 픽셀(plateX/Y) + 가로/세로 스케일(sclX/sclY, anisotropic)만 구장별로 보정한다.
//  (탑다운 구장은 sclX≈sclY, 아이소메트릭/원근 구장은 sclX≠sclY)
/* v238(신규맵 통합): src 는 **새 그림을 옛 그림과 같은 크기 · 같은 자리에 합성한 기본 그림**이다(tools/build_maps.py) — 썸네일 · 미리보기 ·
   고해상도 층(06-maps — 3072 월드 + 중앙 원본 + 상세층)이 준비되기 전의 화면 · maps 폴더 없이 HTML 만 열었을 때 쓴다.
   W/H · plate · scl · fieldW 는 옛 그림 좌표 그대로다(경기 좌표계의 기준 — 바꾸지 않는다).
   v240(원본 비율 — 사용자 지시 31차 "공터 맵이 상하로 눌린다 · 원본대로"): 에셋팩 등록값은 새 그림을 세로로 눌러(공터 0.66배 ·
   파라다이스 0.89배) 또는 늘려(동네 1.10배) 이 표의 좌표에 맞췄다. 이제 **그림은 원본 비율**로 그리고, 그만큼(fy = C9_MAP_REG 의 fy)은
   경기 좌표가 세로로 옮겨 간다 — applyStadiumConfig 가 plateY · top · bot · sclY 에 fy 를 건다(틀의 가운데 H/2 기준).
   **이 표는 고치지 않는다**(v237 실측값 = 보정의 출처). 선수가 서는 그림 위 자리는 v239 와 같다(verify_v240 G2). */
const STADIUMS = {
  // 공터: 펜스 없는 넓은 벌판이므로 카메라는 넓게 잡고(기본 = 이전 기준 60% 줌 수준, fieldW 667),
  //   대신 선수 스프라이트만 2배(sprK:2)로 키워 잘 보이게 한다. → 선수 유효 크기 vS≈3.37 (town 3.41과 동급)
  empty:  { key:'empty',  name:'공터',       step:1, price:0,    src:'assets/stadium-base-empty.webp', W:1000,H:1000, fieldW:570, top:300, bot:660, plateX:500.65949361832463, plateY:609.7510117853653,   /* v253 공터 R7 */ sclX:1.56, sclY:1.41, sprK:1.5 },
  town:   { key:'town',   name:'동네야구장', step:2, price:1000, src:'assets/stadium-base-town.webp', W:1000,H:1000, fieldW:760, top:250, bot:760, plateX:501, plateY:724, sclX:2.958, sclY:3.145 },
  school: { key:'school', name:'학교야구장', step:3, price:3000, src:'assets/stadium-base-school.webp', W:1000,H:1000, fieldW:560, top:270, bot:725, plateX:500, plateY:685, sclX:2.052, sclY:2.349 },
  pro:    { key:'pro',    name:'프로경기장', step:4, price:6000, src:'assets/stadium-base-pro.webp', W:1254,H:1254, fieldW:768, top:232, bot:920, plateX:626, plateY:826, sclX:2.795,sclY:2.795 },
  retro:  { key:'retro',  name:'복고풍 경기장', step:5, price:10000, src:'assets/stadium-base-retro.webp', W:2508,H:2508, fieldW:1050, top:762, bot:1820, plateX:1250, plateY:1515, sclX:4.30, sclY:3.98 },
  dome:   { key:'dome',   name:'돔 구장',     step:6, price:16000, src:'assets/stadium-base-dome.webp', W:2508,H:2508, fieldW:1420, top:760, bot:1980, plateX:1264, plateY:1817, sclX:6.365, sclY:5.277 },
  paradise:{ key:'paradise',name:'베이스볼 파라다이스', step:7, price:25000, src:'assets/stadium-base-paradise.webp', W:2508,H:2508, fieldW:860, top:900, bot:1540, plateX:1255, plateY:1458, sclX:3.12, sclY:3.08 },
};
const STADIUM_ORDER = ['empty','town','school','pro','retro','dome','paradise'];
let BG_W=1254, BG_H=1254, BG_FIELD_W=768, BG_PLATE_X=626, BG_PLATE_Y=826;
let BG_SPR_K=1;   // 구장별 스프라이트 크기 보정(배경 다이아몬드 크기 편차 흡수)
let BG_PLAYER_TOP=232, BG_PLAYER_BOT=920, BG_IMG_SCALE_X=2.795, BG_IMG_SCALE_Y=2.795;
let BG_SPR_REF=2.795;   // v240: 선수 · 공 · 효과 크기의 기준 배율 = √(sclX·sclY) — **표의 값으로**(fy 를 타지 않는다 · 그림을 폈다고 선수가 커지지 않는다)
/* v240: 구장 그림을 원본 비율로 펴는 세로 배율(없으면 1). 출처는 생성 파일 06-maps-reg.js(tools/build_maps.py uniform_t). */
function stadiumFy(k){
  const m = (typeof C9_MAP_REG !== 'undefined' && C9_MAP_REG.maps) ? C9_MAP_REG.maps[k] : null;
  return (m && m.fy > 0) ? m.fy : 1;
}
let bgScale=1, bgX=0, bgY=0;
const STADIUM_IMGS = {};   // key -> Image(필요할 때 C9Load 큐로 받는다)
let STADIUM_KEY = 'empty';   // v238: 지금 적용된 구장 키(applyStadiumConfig)
/* v238: 그림이 덮는 범위(옛 그림 좌표). 고해상도 층이 준비되면 3072 월드 전체(_mapWide), 아니면 옛 그림 범위 그대로(v237 과 같다).
   카메라의 '빈 곳 금지' 경계(줌 하한 · 팬)는 이 범위를 본다. 경기 좌표 · 기본 프레이밍(bgScale)은 보지 않는다. */
let _mapX0=0, _mapY0=0, _mapW=1254, _mapH=1254, _mapWide=false, _cvCssRatio=0.5, _panDragging=false;
function refreshMapBounds(){
  const b = (typeof C9Maps !== 'undefined') ? C9Maps.bounds(STADIUM_KEY) : null;
  if(b){ _mapX0=b[0]; _mapY0=b[1]; _mapW=b[2]; _mapH=b[3]; _mapWide=true; }
  else { _mapX0=0; _mapY0=0; _mapW=BG_W; _mapH=BG_H; _mapWide=false; }
}
/* v237: 구장 그림은 **필요할 때** 받는다 — 장착 구장(로비 · 덮개 아래 준비) · 장착을 바꿀 때 · 경기를 시작할 때.
   예전에는 부팅 직후 7장(13.3 MB · 2508² PNG 셋)을 다 받아 첫 실행 회선을 24초 동안 차지했다(실측 · 10 Mbps).
   상점 · 도감 썸네일(같은 원본 주소를 CSS 배경으로 쓴다)은 로비 대기 맨 뒤(7 · 'menu')에서 받아 둔다.
   prio: 4 = 경기 몫(로비에 들어올 때까지 잠김) · 1 = 덮개 아래 준비 문. 다 받으면(다시 받은 때도) 지금 구장이면 refitField. */
function stadiumImg(k, prio, dec, kind){
  if(!STADIUMS[k]) return null;
  const src = STADIUMS[k].src;
  if(typeof C9Load === 'undefined'){ let im = STADIUM_IMGS[k]; if(!im){ im = new Image(); im.onload = ()=>{ if(STADIUM===im) refitField(); }; im.src = src; STADIUM_IMGS[k] = im; } return im; }
  const e = C9Load.entry(src, prio == null ? 4 : prio, dec, kind || 'game');
  if(STADIUM_IMGS[k] !== e.im){ STADIUM_IMGS[k] = e.im; e.im.addEventListener('load', () => { if(STADIUM === e.im) refitField(); }); }
  return e.im;
}
/* 검사 · 운영용 — 7장을 다 큐에 넣는다(부팅에서는 부르지 않는다) */
function preloadStadiums(){ STADIUM_ORDER.forEach(k => stadiumImg(k, 6)); }
function refitField(){ cvW=0; cvH=0; try{ if(typeof syncSize==='function') syncSize(); }catch(e){ /* 경기 화면이 아직 없을 때 호출될 수 있다 */ } }
function setStadium(key){           // 굿즈샵/도감에서 구장 장착
  if(!STADIUMS[key]) return;
  G.player.stadium = key;
  applyStadiumConfig(key);
  refitField();
}
function applyStadiumConfig(key){
  const s = STADIUMS[key] || STADIUMS.empty;
  STADIUM_KEY = s.key;
  const fy=stadiumFy(s.key), cy=s.H/2, yy=v=>cy + (v - cy)*fy;   // v240: 원본 비율 — 세로만 틀 가운데 기준으로 옮긴다
  BG_W=s.W; BG_H=s.H; BG_FIELD_W=s.fieldW; BG_PLATE_X=s.plateX; BG_PLATE_Y=yy(s.plateY);
  BG_PLAYER_TOP=yy(s.top); BG_PLAYER_BOT=yy(s.bot); BG_IMG_SCALE_X=s.sclX; BG_IMG_SCALE_Y=s.sclY*fy;
  BG_SPR_REF=Math.sqrt(s.sclX*s.sclY);
  BG_SPR_K = 1; // pack pixels already share one character scale
  _forceResync = true;   // 카메라(스케일·정렬) 재계산 필요
  STADIUM = stadiumImg(s.key) || STADIUM;   // v237: 없으면 지금 큐에 넣는다(다 받으면 refitField)
  applyFieldGeometry(key);   // 맵별 베이스·마운드·야수 좌표 적용
  // The empty lot has a 1.75× wider formation. Compensate character size
  // without changing its base/fielder coordinates or the approved pixels.
  BG_SPR_K=key==='empty' ? 1.75 : (FHOME.rf.x-FHOME.lf.x)/152.72; // empty-r3: preserve actor scale while widening the field
}

// ── 맵별 필드 지오메트리 ──────────────────────────────────────────────
// 모든 구장은 캘리브레이션(plateX/Y·scl)으로 같은 논리좌표계에 정합되므로 베이스/마운드는 공통이 기본.
// 단, 배경 다이아몬드 비율이 다른 맵은 STADIUMS[key].geom 으로 베이스를 개별 오버라이드할 수 있다.
// 야수는 베이스로부터 파생 계산하되, 맵별 미세조정(fielderTune)도 허용한다.
const BASE_GEOM = {
  PLATE:{x:274,y:332}, MOUND:{x:274,y:294},
  BASEPT:{ 1:{x:322,y:288}, 2:{x:274,y:249}, 3:{x:226,y:288}, home:{x:274,y:332} }
};
// 맵별 베이스 오버라이드(측정 기반). 없으면 BASE_GEOM 사용.
// 대부분 구장은 캘리브레이션(plateX/Y·scl)으로 공통 BASEPT에 정합되나,
// 배경 다이아몬드 비율이 정사각형과 다른 구장(돔)은 베이스를 개별 지정한다.
const STADIUM_GEOM = {
  // 공터: 베이스 석판 실측 정합 — 공용 BASE_GEOM(1·3루 x±48)은 1·3루가 다이아몬드 안쪽에 떠
  //   배경 석판과 어긋남. 전용 오버라이드로 1·3루를 실제 석판 위치(x±70, y294)로 보정.
  //   (2루·홈은 기존값 유지 — 다른 맵의 공용 BASE_GEOM에는 영향 없음)
  empty: {
    /* v253 공터 R7(empty_sports_r7_20261214) */
    BASEPT:{1:{x:356.5576647429251,y:283.7867295374591},2:{x:274,y:235.57345907491828},3:{x:191.4423352570749,y:283.7867295374591},home:{x:274,y:332}},
    MOUND:{x:274,y:286.16529345603897},

    // v51: 공터는 펜스가 없는 벌판이라 카메라를 넓게(fieldW 667) 잡는다. 그 결과 같은 논리좌표라도
    //   화면상 외야 확산이 31%까지 좁아져 선수가 가운데 뭉쳐 보였다. 펜스 제약이 없으므로
    //   외야를 넓게 벌려 타 구장(49~59%) 수준으로 맞춘다.
    ofK: { depth:1.5, spread:1.75 }   // v57: 외야를 더 뒤로·더 넓게
  },
  // 돔: 배경 다이아몬드 흰 베이스 마커 실측(stadium-6-dome.png) → 논리좌표 환산값.
  //   (구버전은 1·3루가 너무 높고(y작음) 넓어(x±48) 상단 뭉침 발생 → 실측으로 재정합)
  dome: {
    BASEPT:{ 1:{x:307,y:292}, 2:{x:274,y:253}, 3:{x:241,y:292}, home:{x:274,y:332} },
    MOUND:{x:274,y:290}
  },
};
/* v253: 공터 R7 시설 표시 · 펜스 · 출입문 · 전용 기하 — empty_sports_r7_20261214 후보판에서 그대로 옮김 */
// One renderer for game ground markings and static world-map exports.
// Pixels are presentation only; no collision/running anchor is changed.
(function(root){
'use strict';
function readability(o){o=o||{};return {enabled:o.minimumReadability!==false,minBaseWidthCss:o.minBaseWidthCss||20,minHomeWidthCss:o.minHomeWidthCss||16,maxReadabilityScale:o.maxReadabilityScale||2.2};}
function geometry(S){
  const rt=Math.SQRT2,L=S.baseSideMetres,d=L/rt;
  const bases=['first','second','third'].map(name=>{
    const q=S.basesMetres[name].slice();
    if(name==='first')q[0]-=d;if(name==='third')q[0]+=d;
    return {name,center:q,points:[[q[0]-d,q[1]],[q[0],q[1]+d],[q[0]+d,q[1]],[q[0],q[1]-d]]};
  });
  const w=S.homePlateWidthMetres,h=w/2,v=S.pitchingRubberMetres[1],rw=S.pitchingRubberWidthMetres/2,rd=S.pitchingRubberDepthMetres;
  const inner=h+S.batterBoxPlateGapMetres,back=h-S.batterBoxLengthMetres/2,front=h+S.batterBoxLengthMetres/2;
  return {bases,home:[[0,0],[-h,h],[-h,w],[h,w],[h,h]],rubber:[[-rw,v],[rw,v],[rw,v+rd],[-rw,v+rd]],
    chalk:[[S.fairPoleMetres[0],[0,0],S.fairPoleMetres[1]],...[-1,1].map(side=>{const a=side*inner,b=side*(inner+S.batterBoxWidthMetres);return [[a,back],[b,back],[b,front],[a,front],[a,back]];})]};
}
function draw(ctx,S,project,options){
  const o=options||{},readable=readability(o),screen=Math.max(.0001,o.screenScale||1),G=geometry(S),px=1/screen;
  const path=(P,close)=>{ctx.beginPath();P.forEach((p,i)=>i?ctx.lineTo(p[0],p[1]):ctx.moveTo(p[0],p[1]));if(close)ctx.closePath();};
  const convert=P=>P.map(p=>project(p[0],p[1]));
  const origin=project(0,0),unit=project(1,0),ppm=Math.hypot(unit[0]-origin[0],unit[1]-origin[1]);
  const bag=(points,name)=>{
    let P=convert(points);const xs=P.map(p=>p[0]),width=Math.max(...xs)-Math.min(...xs);
    if(name&&readable.enabled){
      const target=name==='home'?readable.minHomeWidthCss:readable.minBaseWidthCss;
      const scale=Math.min(readable.maxReadabilityScale,Math.max(1,target/(width*screen)));
      const c=name==='home'?P[0]:P.reduce((a,p)=>[a[0]+p[0]/P.length,a[1]+p[1]/P.length],[0,0]);
      P=P.map(p=>[c[0]+(p[0]-c[0])*scale,c[1]+(p[1]-c[1])*scale]);
    }
    // One CSS-pixel edge and a low side shadow isolate the bag from fine dirt.
    path(P.map(p=>[p[0],p[1]+1.2*px]),true);ctx.fillStyle='#474b39';ctx.fill();
    path(P,true);ctx.lineWidth=2*px;ctx.strokeStyle='#454b3d';ctx.stroke();
    // Fill after the wide stroke so the full physical top stays white. The
    // remaining one-pixel outline lies outside; it does not consume tiny bags.
    ctx.fillStyle='#fffdf4';ctx.fill();
  };
  ctx.save();
  try{
    ctx.globalAlpha=1;ctx.globalCompositeOperation='source-over';ctx.lineJoin='miter';ctx.lineCap='butt';
    ctx.strokeStyle='#f7f2df';ctx.lineWidth=Math.max(.1016*ppm,.8*px);
    for(const P of G.chalk){path(convert(P),false);ctx.stroke();}
    for(const b of G.bases)bag(b.points,b.name);
    bag(G.home,'home');bag(G.rubber,null);
  }finally{ctx.restore();}
  return {minimumReadability:readable.enabled,readability:readable,physicalBaseSideMetres:S.baseSideMetres,outlineCssPixels:1};
}
const fenceCache=new WeakMap();
function fencePanels(S){
  if(fenceCache.has(S))return fenceCache.get(S);
  const P=S.boundaryMetres,N=P.length,corner=[];
  for(let i=0;i<N;i++){
    const a=P[(i+N-1)%N],b=P[i],c=P[(i+1)%N],ax=b[0]-a[0],ay=b[1]-a[1],bx=c[0]-b[0],by=c[1]-b[1];
    const angle=Math.acos(Math.max(-1,Math.min(1,(ax*bx+ay*by)/(Math.hypot(ax,ay)*Math.hypot(bx,by)))));
    if(angle>.14||i===0)corner.push(i);
  }
  const posts=[];
  for(let ci=0;ci<corner.length;ci++){
    const start=corner[ci],end=corner[(ci+1)%corner.length],chain=[P[start]];
    for(let i=(start+1)%N;;i=(i+1)%N){chain.push(P[i]);if(i===end)break;}
    const dist=[0];for(let i=1;i<chain.length;i++)dist.push(dist.at(-1)+Math.hypot(chain[i][0]-chain[i-1][0],chain[i][1]-chain[i-1][1]));
    const total=dist.at(-1),count=Math.max(1,Math.round(total/3));let j=0;
    for(let k=0;k<count;k++){const target=total*k/count;while(dist[j+1]<target)j++;const t=(target-dist[j])/(dist[j+1]-dist[j]);posts.push([chain[j][0]+(chain[j+1][0]-chain[j][0])*t,chain[j][1]+(chain[j+1][1]-chain[j][1])*t]);}
  }
  const far=S.fairPoleMetres[0][1];
  const result=posts.map((a,i)=>{const b=posts[(i+1)%posts.length],mid=[(a[0]+b[0])/2,(a[1]+b[1])/2];return {a,b,phase:mid[1]>=far-.01?'back':'front',backstop:Math.abs(mid[0])<=7.01&&mid[1]<-18};});
  fenceCache.set(S,result);return result;
}
const fencePathCache=new WeakMap();
function fencePaths(S,phase){
  let cache=fencePathCache.get(S);if(!cache){cache={};fencePathCache.set(S,cache);}if(cache[phase])return cache[phase];
  const panels=fencePanels(S).filter(p=>phase==='all'||phase===p.phase);
  const names=['shade','shadowFoot','shadowRail','shadowPost','tint','meshFar','meshNear','bottom','top','shine','middle','post','lit','cap','capLit','socket'];
  const paths=Object.fromEntries(names.map(n=>[n,new Path2D()]));
  const project=(u,v)=>[9.4*u,-7.52*v];
  const line=(n,a,b)=>{paths[n].moveTo(...a);paths[n].lineTo(...b);};
  const face=(n,a,b,c,d)=>{const p=paths[n];p.moveTo(...a);p.lineTo(...b);p.lineTo(...c);p.lineTo(...d);p.closePath();};
  const offset=(p,x,y)=>[p[0]+x,p[1]+y],cast=(p,h)=>offset(p,.22*h,.14*h);
  const posts=new Map();
  for(const panel of panels){
    const a=project(...panel.a),b=project(...panel.b),h=panel.backstop?58:23;
    const A=offset(a,0,-h),B=offset(b,0,-h),sa=cast(a,h),sb=cast(b,h);
    face('shade',a,b,sb,sa);line('shadowRail',sa,sb);line('shadowFoot',a,b);
    face('tint',a,b,B,A);
    // Calculate spacing in projected horizontal pixels. Keep both wire directions
    // on one stroke and clip them analytically before caching the two detail levels.
    const dx=b[0]-a[0],dy=b[1]-a[1],width=Math.abs(dx),span=Math.hypot(dx,dy);
    for(const [n,pitch] of [['meshFar',10],['meshNear',6.6]]){
      if(width<pitch*.58)continue;
      const cols=Math.max(1,Math.round((width*.68+span*.32)/pitch));
      const rows=Math.max(1,Math.round(h/pitch)),slice=h/rows;
      const map=(u,z)=>[a[0]+dx*u/cols,a[1]+dy*u/cols-z*slice];
      for(let i=-rows;i<=cols+rows;i++)for(const sign of [-1,1]){
        const lo=Math.max(0,sign>0?-i:i-cols),hi=Math.min(rows,sign>0?cols-i:i);
        if(hi>lo)line(n,map(i+sign*lo,lo),map(i+sign*hi,hi));
      }
    }
    line('bottom',a,b);line('top',A,B);line('shine',offset(A,0,-.52),offset(B,0,-.52));
    if(panel.backstop)line('middle',offset(a,0,-h*.5),offset(b,0,-h*.5));
    for(const q of [panel.a,panel.b]){
      const key=q.join(',');if(!posts.has(key)||posts.get(key).h<h)posts.set(key,{q,h});
    }
  }
  for(const {q,h}of posts.values()){
    const a=project(...q),t=offset(a,0,-h-1);
    line('shadowPost',a,cast(a,h));line('post',a,t);
    line('lit',offset(a,-.76,-.5),offset(t,-.76,0));
    paths.socket.rect(a[0]-2.3,a[1]-1.8,4.6,2.5);
    paths.cap.rect(t[0]-2.2,t[1]-1.9,4.4,3.2);
    paths.capLit.rect(t[0]-1.45,t[1]-1.35,2.45,1.18);
  }
  return cache[phase]={paths,count:panels.length};
}
function drawFence(ctx,S,project,options){
  const o=options||{},phase=o.phase||'all',screen=Math.max(.0001,o.screenScale||1),O=project(0,0),U=project(1,0),V=project(0,1);
  const ux=(U[0]-O[0])/9.4,uy=(U[1]-O[1])/9.4,vx=(V[0]-O[0])/-7.52,vy=(V[1]-O[1])/-7.52,unit=Math.max(.0001,Math.hypot(ux,uy));
  const Q=fencePaths(S,phase),k=screen*unit,clamp=x=>Math.max(0,Math.min(1,x));
  let calls=0;
  const fill=(n,color)=>{ctx.fillStyle=color;ctx.fill(Q.paths[n]);};
  const stroke=(n,color,w,minimum=0)=>{ctx.lineWidth=Math.max(w,minimum/k);ctx.strokeStyle=color;ctx.stroke(Q.paths[n]);calls++;};
  ctx.save();try{
    ctx.globalAlpha=1;ctx.globalCompositeOperation='source-over';ctx.lineCap='butt';ctx.lineJoin='round';ctx.transform(ux,uy,vx,vy,O[0],O[1]);
    fill('shade','rgba(21,50,35,.105)');
    stroke('shadowRail','rgba(19,48,34,.13)',1.48);
    stroke('shadowPost','rgba(21,45,33,.22)',2.45);
    stroke('shadowFoot','rgba(18,37,26,.24)',3.32);
    fill('tint','rgba(12,68,64,.105)');
    const detail=clamp((k-.75)/.20),opacity=.44+.34*clamp((k-.24)/.55);
    if(detail<1){ctx.globalAlpha=opacity*(1-detail);stroke('meshFar','#123e40',.88,.4);}
    if(detail>0){ctx.globalAlpha=opacity*detail;stroke('meshNear','#10383b',.65);}
    ctx.globalAlpha=1;ctx.lineCap='square';
    stroke('bottom','#112f32',1.62,.82);
    stroke('middle','#17373a',1.55,.85);
    stroke('top','#0a262c',2.58,1.45);
    stroke('shine','#519982',.86,.37);
    stroke('post','#0c252b',3.58,1.85);
    stroke('post','#216058',2.05,.88);
    stroke('lit','#76b89b',.78,.32);
    fill('socket','#183533');fill('cap','#0c262d');fill('capLit','#b8daba');
  }finally{ctx.restore();}
  return {panels:Q.count,phase,heightWorldPixels:{normal:23,backstop:58},heightIsArtProjection:true,strokeCalls:calls,pathCache:true};
}
root.C9EmptyMarkingsR3={geometry,draw,readability,fencePanels,drawFence};
})(typeof window!=='undefined'?window:globalThis);

// === EMPTY_FIELD_R3_BEGIN ===
const EMPTY_FIELD_R3 = {"version":"empty-r3-20261213","idleCornersMetres":{"first":[16.897353221509373,23.897353221509373],"third":[-16.897353221509373,23.897353221509373],"basis":"5.15m away from base reference, inward and deeper; BASEPT/runner targets unchanged"},"markerPresentation":{"physicalBaseSideMetres":0.4572,"baseWorldBoundingBox":[6.0778373427396035,4.862269874191683],"outlineCssPixels":1,"sideShadowCssPixels":1,"minimumReadability":{"enabledByDefault":true,"minBaseWidthCss":20,"minHomeWidthCss":16,"maxScale":2.2,"affectsPhysics":false},"staticExportRequired":true,"staticExportSameRenderer":true},"homeWorld":[1536,1736],"pixelsPerMetre":[9.4,7.52],"homeLogical":[274,332],"unitsPerMetre":[4.256130400892965,2.485559236456964],"boundaryMetres":[[-67.8907362752828,67.8907362752828],[-66.63933111259453,70.2232026884694],[-65.3105020544093,72.53466093140467],[-63.90312994037977,74.82095196392687],[-62.41635771999259,77.07778266969346],[-60.84960227067484,79.3007456064393],[-59.20256467480536,81.48533966392746],[-57.47523888769012,83.62699150669474],[-55.66791873838322,85.72107767371362],[-53.78120321541858,87.76294720289711],[-51.815999999999995,89.74794464498896],[-49.77352721991374,91.67143332883097],[-47.65531340831296,93.5288187382955],[-45.46319566250912,95.31557186032676],[-43.1993160089252,97.0272523635551],[-40.86611599135102,98.65953146783166],[-38.46632951052354,100.20821436677335],[-36.002973953769654,101.66926206800017],[-33.47933966392745,103.03881251916799],[-30.898977806941364,104.31320089213658],[-28.2656867073435,105.48897890263021],[-25.583496730227186,106.56293304852424],[-22.856653797232028,107.53210165638285],[-20.08960163243743,108.39379063304592],[-17.286962841851434,109.14558782687067],[-14.453518937336781,109.78537591162672],[-11.594189422291524,110.31134371497397],[-8.71401006215767,110.72199592286181],[-5.818110467832851,111.01616110102094],[-2.911691124275702,111.19299798491338],[0,111.252],[2.911691124275702,111.19299798491338],[5.818110467832851,111.01616110102094],[8.71401006215767,110.72199592286181],[11.594189422291524,110.31134371497397],[14.453518937336781,109.78537591162672],[17.286962841851434,109.14558782687067],[20.08960163243743,108.39379063304592],[22.856653797232028,107.53210165638285],[25.583496730227186,106.56293304852424],[28.2656867073435,105.48897890263021],[30.898977806941364,104.31320089213658],[33.47933966392745,103.03881251916799],[36.002973953769654,101.66926206800017],[38.46632951052354,100.20821436677335],[40.86611599135102,98.65953146783166],[43.1993160089252,97.0272523635551],[45.46319566250912,95.31557186032676],[47.65531340831296,93.5288187382955],[49.77352721991374,91.67143332883097],[51.815999999999995,89.74794464498896],[53.78120321541858,87.76294720289711],[55.66791873838322,85.72107767371362],[57.47523888769012,83.62699150669474],[59.20256467480536,81.48533966392746],[60.84960227067484,79.3007456064393],[62.41635771999259,77.07778266969346],[63.90312994037977,74.82095196392687],[65.3105020544093,72.53466093140467],[66.63933111259453,70.2232026884694],[67.8907362752828,67.8907362752828],[68.52054228685486,66.0806710816565],[68.69098262188477,64.01546110546214],[68.43011006998356,61.711396261897676],[67.76597742076217,59.18476646616095],[66.72663746383154,56.45186163344982],[65.34014298880274,53.52897167896225],[63.63454678528665,50.43238651789606],[61.63790164289433,47.17839606544921],[59.378260351236676,43.783290236819504],[56.8836756999247,40.26335894720487],[54.18220047856941,36.63489211180324],[51.30188747678173,32.91417964581241],[48.27078948417266,29.117511464430336],[45.11695929035317,25.261177482854876],[41.86844968493424,21.36146761628394],[38.55331345752685,17.4346717799154],[35.19960339774195,13.497079888947141],[31.83537229519056,9.564981858577067],[28.488672939483628,5.654667604003053],[25.187558120232115,1.7824270404229834],[21.96008062704703,-2.035449916965238],[18.834293249539336,-5.782673352963732],[15.838248777319993,-9.442953352374623],[13,-13],[7,-18.288],[-7,-18.288],[-13,-13],[-15.838248777319993,-9.442953352374623],[-18.834293249539336,-5.782673352963732],[-21.96008062704703,-2.035449916965238],[-25.187558120232115,1.7824270404229834],[-28.488672939483628,5.654667604003053],[-31.83537229519056,9.564981858577067],[-35.19960339774195,13.497079888947141],[-38.55331345752685,17.4346717799154],[-41.86844968493424,21.36146761628394],[-45.11695929035317,25.261177482854876],[-48.27078948417266,29.117511464430336],[-51.30188747678173,32.91417964581241],[-54.18220047856941,36.63489211180324],[-56.8836756999247,40.26335894720487],[-59.378260351236676,43.783290236819504],[-61.63790164289433,47.17839606544921],[-63.63454678528665,50.43238651789606],[-65.34014298880274,53.52897167896225],[-66.72663746383154,56.45186163344982],[-67.76597742076217,59.18476646616095],[-68.43011006998356,61.711396261897676],[-68.69098262188477,64.01546110546214],[-68.52054228685486,66.0806710816565]],"fairPoleMetres":[[-67.8907362752828,67.8907362752828],[67.8907362752828,67.8907362752828]],"basesMetres":{"home":[0,0],"first":[19.39735322150937,19.39735322150937],"second":[0,38.79470644301874],"third":[-19.39735322150937,19.39735322150937]},"pitchingRubberMetres":[0,18.4404],"baseSideMetres":0.4572,"homePlateWidthMetres":0.4318,"pitchingRubberWidthMetres":0.6096,"pitchingRubberDepthMetres":0.1524,"batterBoxWidthMetres":1.2192,"batterBoxLengthMetres":1.8288,"batterBoxPlateGapMetres":0.1524,"metresPerLegacyMargin":0.1,"markingScope":"Base references remain the gameplay anchors. First/third bags sit inside the foul lines; second is centered on its reference. Home origin is the rear point; pitching distance reaches the front edge of the rubber."};
function emptyFieldMetricPoint(x,y){
  return [(x-EMPTY_FIELD_R3.homeLogical[0])/EMPTY_FIELD_R3.unitsPerMetre[0],
          (EMPTY_FIELD_R3.homeLogical[1]-y)/EMPTY_FIELD_R3.unitsPerMetre[1]];
}
function emptyFieldLogicalPoint(u,v){
  return {x:EMPTY_FIELD_R3.homeLogical[0]+u*EMPTY_FIELD_R3.unitsPerMetre[0],
          y:EMPTY_FIELD_R3.homeLogical[1]-v*EMPTY_FIELD_R3.unitsPerMetre[1]};
}
function emptyFieldSegmentDistance(u,v,a,b){
  const dx=b[0]-a[0],dy=b[1]-a[1],dd=dx*dx+dy*dy;
  const t=dd?Math.max(0,Math.min(1,((u-a[0])*dx+(v-a[1])*dy)/dd)):0;
  return Math.hypot(u-a[0]-t*dx,v-a[1]-t*dy);
}
function emptyFieldMetricState(u,v){
  const P=EMPTY_FIELD_R3.boundaryMetres;
  let inside=false,distance=Infinity;
  for(let i=0,j=P.length-1;i<P.length;j=i++){
    const a=P[j],b=P[i];
    distance=Math.min(distance,emptyFieldSegmentDistance(u,v,a,b));
    if((a[1]>v)!==(b[1]>v) && u<(b[0]-a[0])*(v-a[1])/(b[1]-a[1])+a[0]) inside=!inside;
  }
  return {inside:inside||distance<1e-8,distance};
}
function emptyFieldContainsLogical(x,y,clearance){
  const p=emptyFieldMetricPoint(x,y),q=emptyFieldMetricState(p[0],p[1]);
  return q.inside && q.distance+1e-7>=(clearance||0);
}
function emptyFieldRayMetres(du,dv){
  const P=EMPTY_FIELD_R3.boundaryMetres;
  const n=Math.hypot(du,dv)||1;du/=n;dv/=n;
  let nearest=Infinity;
  for(let i=0,j=P.length-1;i<P.length;j=i++){
    const a=P[j],b=P[i],ex=b[0]-a[0],ey=b[1]-a[1],cross=du*ey-dv*ex;
    if(Math.abs(cross)<1e-10)continue;
    const ray=(a[0]*ey-a[1]*ex)/cross;
    const edge=(a[0]*dv-a[1]*du)/cross;
    if(ray>=-1e-8 && edge>=-1e-8 && edge<=1+1e-8)nearest=Math.min(nearest,ray);
  }
  return Number.isFinite(nearest)?Math.max(0,nearest):0;
}
function emptyFieldFenceRadius(deg){
  const a=deg*Math.PI/180;
  const du=Math.cos(a)/EMPTY_FIELD_R3.unitsPerMetre[0],dv=-Math.sin(a)/EMPTY_FIELD_R3.unitsPerMetre[1];
  return emptyFieldRayMetres(du,dv)/(Math.hypot(du,dv)||1);
}
function emptyFieldClamp(x,y,margin){
  const p=emptyFieldMetricPoint(x,y),r=Math.hypot(p[0],p[1]);
  const clear=Math.max(0,Math.min(10,(margin==null?28:margin)*EMPTY_FIELD_R3.metresPerLegacyMargin));
  const state=emptyFieldMetricState(p[0],p[1]);
  if(state.inside && state.distance+1e-7>=clear)return {x,y};
  if(r<1e-9)return {x,y};
  const du=p[0]/r,dv=p[1]/r;
  let lo=0,hi=Math.min(r,emptyFieldRayMetres(du,dv));
  // The home point is safely within every supported clearance. Find the last
  // point along this ray that is inside the authored fence with metric clearance.
  for(let i=0;i<34;i++){
    const mid=(lo+hi)*.5,q=emptyFieldMetricState(du*mid,dv*mid);
    if(q.inside && q.distance>=clear)lo=mid;else hi=mid;
  }
  return emptyFieldLogicalPoint(du*lo,dv*lo);
}
function emptyMarkCanvasPoint(u,v){
  const m=EMPTY_FIELD_R3,t=C9_MAP_REG.maps.empty.t;
  const wx=m.homeWorld[0]+u*m.pixelsPerMetre[0],wy=m.homeWorld[1]-v*m.pixelsPerMetre[1];
  return [bgX+(t[2]+t[0]*wx)*bgScale,bgY+(t[3]+t[1]*wy)*bgScale];
}
function drawEmptyFieldMarkingsR3(drawZoom){
  if(STADIUM_KEY!=='empty' || !(bgScale>0))return;
  return window.C9EmptyMarkingsR3.draw(ctx,EMPTY_FIELD_R3,emptyMarkCanvasPoint,{
    screenScale:Math.max(.01,(drawZoom||1)*(_cvCssRatio||1)),
    minimumReadability:window.C9EmptyBaseReadability!==false,
    minBaseWidthCss:20,minHomeWidthCss:16,maxReadabilityScale:2.2
  });
}
function drawEmptyFieldFenceR3(drawZoom,phase){
  if(STADIUM_KEY!=='empty' || !(bgScale>0))return;
  return window.C9EmptyMarkingsR3.drawFence(ctx,EMPTY_FIELD_R3,emptyMarkCanvasPoint,{
    screenScale:Math.max(.01,(drawZoom||1)*(_cvCssRatio||1)),phase:phase
  });
}
function emptyFieldAuditR3(){
  const keys=['home',1,2,3,'home'],legs=[];
  for(let i=0;i<4;i++){
    const a=BASEPT[keys[i]],b=BASEPT[keys[i+1]];legs.push(fieldMetres(b.x-a.x,b.y-a.y));
  }
  const homes={};for(const [id,p] of Object.entries(FHOME))homes[id]=emptyFieldContainsLogical(p.x,p.y,0);
  return {active:STADIUM_KEY==='empty',version:EMPTY_FIELD_R3.version,basePathMetres:legs,
    pitchDistanceMetres:fieldMetres(MOUND.x-PLATE.x,MOUND.y-PLATE.y),metric:[FIELD_UX,FIELD_UY],
    actorScale:BG_SPR_K,homesInside:homes,basePoints:JSON.parse(JSON.stringify(BASEPT)),
    mound:{...MOUND},plate:{...PLATE},bgPlate:[BG_PLATE_X,BG_PLATE_Y],
    markingSpec:EMPTY_FIELD_R3,fieldBoundsSharedWithArt:true};
}
window.C9EmptyFieldR3={spec:EMPTY_FIELD_R3,audit:emptyFieldAuditR3,
  get readability(){return window.C9EmptyMarkingsR3.readability({minimumReadability:window.C9EmptyBaseReadability!==false});},
  metricPoint:emptyFieldMetricPoint,logicalPoint:emptyFieldLogicalPoint,
  contains:emptyFieldContainsLogical,clamp:emptyFieldClamp,fenceRadius:emptyFieldFenceRadius,
  metricState:emptyFieldMetricState,
  markingGeometry:()=>window.C9EmptyMarkingsR3.geometry(EMPTY_FIELD_R3),
  renderMarkings:(context,project,options)=>window.C9EmptyMarkingsR3.draw(context,EMPTY_FIELD_R3,project,options),
  renderFence:(context,project,options)=>window.C9EmptyMarkingsR3.drawFence(context,EMPTY_FIELD_R3,project,options)};
// === EMPTY_FIELD_R3_END ===

// === PARK_ENTRY_R4_COSMETIC_BEGIN ===
// R4 cosmetic CLOSED gate hardware. R3 fence mesh, posts and physics are untouched.
(function(root){
'use strict';
const spec={panelIndex:99,aWorld:[1470.2,1873.52576],bWorld:[1451.4,1860.2705066666667],centerWorld:[1460.8,1866.8981333333334],heightWorld:23,closed:true,collisionChange:false};
function hardware(){
  const lerp=t=>spec.aWorld.map((v,i)=>v+(spec.bWorld[i]-v)*t),A=lerp(.1),B=lerp(.9),at=(p,z)=>[p[0],p[1]-z];
  const frame=[at(A,1),at(A,21),at(B,21),at(B,1),at(A,1)];
  const boxes=[{kind:'hinge',x:B[0]-1.2,y:B[1]-7.8,w:2.4,h:1.6},{kind:'hinge',x:B[0]-1.2,y:B[1]-16.8,w:2.4,h:1.6},{kind:'latch',x:A[0]-3,y:A[1]-12.3,w:3.4,h:1.8}];
  return {frame,boxes};
}
function draw(ctx,project){
  const g=hardware(),map=p=>project((p[0]-1536)/9.4,(1736-p[1])/7.52),O=project(0,0),U=project(1,0),k=Math.hypot(U[0]-O[0],U[1]-O[1])/9.4;
  const poly=(P,close)=>{ctx.beginPath();P.forEach((p,i)=>{const q=map(p);i?ctx.lineTo(...q):ctx.moveTo(...q);});if(close)ctx.closePath();};
  ctx.save();try{
    ctx.globalAlpha=1;ctx.globalCompositeOperation='source-over';ctx.lineJoin='miter';ctx.lineCap='square';
    poly(g.frame,false);ctx.strokeStyle='#1d3b27';ctx.lineWidth=1.15*k;ctx.stroke();
    poly(g.frame.map(p=>[p[0]-.18,p[1]-.18]),false);ctx.strokeStyle='#7f9b65';ctx.lineWidth=.32*k;ctx.stroke();
    for(const b of g.boxes){const P=[[b.x,b.y],[b.x+b.w,b.y],[b.x+b.w,b.y+b.h],[b.x,b.y+b.h]];poly(P,true);ctx.fillStyle=b.kind==='latch'?'#b6ae79':'#87a16c';ctx.fill();ctx.strokeStyle='#183a25';ctx.lineWidth=.65*k;ctx.stroke();}
  }finally{ctx.restore();}
  return {closed:true,collisionChange:false,panelIndex:99};
}
root.C9ParkEntryR4={spec,hardware,draw};
})(typeof window!=='undefined'?window:globalThis);

// C9_STADIUM_PACK_20261218_BEGIN
// v255 classic script. Use the registry transform inside the existing drawScene camera.
const C9StadiumPack = (() => {
 'use strict';
 const parts = {"empty":[{"file":"cheer-20261218/empty/park-picnic-third.webp","size":[1296,1296],"rect":[672,1210,648,648]},{"file":"cheer-20261218/empty/park-picnic-first.webp","size":[1296,1296],"rect":[1752,1210,648,648]}],"town":[{"file":"cheer-20261218/town/dugout-apron-third.webp","size":[900,1260],"rect":[1064,1360,300,420]},{"file":"cheer-20261218/town/dugout-apron-first.webp","size":[900,1260],"rect":[1708,1360,300,420]}],"school":[{"file":"cheer-20261218/school/school-cheer-third.webp","size":[708,618],"rect":[1074,1493.3333333333333,300,300]},{"file":"cheer-20261218/school/school-cheer-first.webp","size":[708,618],"rect":[1698,1493.3333333333333,300,300]}],"pro":[{"file":"cheer-20261218/pro/home-bowl.webp","size":[2496,1200],"rect":[1120,1490,832,400]}],"retro":[{"file":"cheer-20261218/retro/cheongchun-stand-third.webp","size":[1200,1020],"rect":[1120,1430,400,340]},{"file":"cheer-20261218/retro/cheongchun-stand-first.webp","size":[1200,1020],"rect":[1550,1430,400,340]}],"dome":[{"file":"cheer-20261218/dome/dome-stand-third.webp","size":[1305,1260],"rect":[1095,1590,435,420]},{"file":"cheer-20261218/dome/dome-stand-first.webp","size":[1305,1260],"rect":[1556,1590,435,420]}],"paradise":[{"file":"cheer-20261218/paradise/paradise-stand-third.webp","size":[840,795],"rect":[1240,1450,280,265]},{"file":"cheer-20261218/paradise/paradise-stand-first.webp","size":[840,795],"rect":[1552,1450,280,265]}]};
 const layouts = {"empty":{"first":{"FL":[1877.642254592,1658.0346464088],"FR":[1941.2830625616,1607.1220000331],"BL":[1897.3591920304,1747.9126463757],"B0":[1961,1697],"BR":[2024.6408079696,1646.0873536243]},"third":{"FL":[1130.7169374384,1607.1220000331],"FR":[1194.357745408,1658.0346464088],"BL":[1047.3591920304,1646.0873536243],"B0":[1111,1697],"BR":[1174.6408079696,1747.9126463757]}},"town":{"first":{"FL":[1734.527680767,1638.3441461211],"FR":[1780.5233690022,1596.0281129448],"BL":[1754.861454622,1706.601747462],"B0":[1800.8571428571,1664.2857142857],"BR":[1846.8528310923,1621.9696811094]},"third":{"FL":[1292.956808307,1596.4866432404],"FR":[1338.0209964395,1639.7933280357],"BL":[1226.0786690104,1620.9790294904],"B0":[1271.1428571429,1664.2857142857],"BR":[1316.2070452753,1707.592399081]}},"school":{"first":{"FL":[1804.7708954254956,1634.417044642498],"FR":[1852.38087361775,1584.4741775188231],"BL":[1821.4992477630756,1698.0284605052957],"B0":[1869.10922595533,1648.0855933816208],"BR":[1916.7192041475844,1598.142726257946]},"third":{"FL":[1219.61912638225,1584.4741775188231],"FR":[1267.2291045745044,1634.417044642498],"BL":[1155.2807958524156,1598.142726257946],"B0":[1202.89077404467,1648.0855933816208],"BR":[1250.5007522369244,1698.0284605052957]}},"pro":{"first":{"FL":[1666.1317648607,1702.2885761541],"FR":[1710.7627744154,1661.0740703809],"BL":[1687.235657112,1769.9145057732],"B0":[1731.8666666667,1728.7],"BR":[1776.4976762213,1687.4854942268]},"third":{"FL":[1361.0912511751,1661.0286892048],"FR":[1405.8110907311,1702.146792883],"BL":[1295.4134937773,1687.5818963219],"B0":[1340.1333333333,1728.7],"BR":[1384.8531728893,1769.8181036781]}},"retro":{"first":{"FL":[1698.219296392,1633.2866141],"FR":[1739.485252979,1598.070377404],"BL":[1710.40071008,1689.346236696],"B0":[1751.666666667,1654.13],"BR":[1792.932623253,1618.913763304]},"third":{"FL":[1330.488067445,1598.064586743],"FR":[1371.770778403,1633.261181407],"BL":[1277.050622376,1618.933405336],"B0":[1318.333333333,1654.13],"BR":[1359.616044291,1689.326594664]}},"dome":{"first":{"FL":[1755.073694452,1817.868764617],"FR":[1804.09223923,1769.806255654],"BL":[1775.581455222,1887.812508964],"B0":[1824.6,1839.75],"BR":[1873.618544778,1791.687491036]},"third":{"FL":[1281.840679444,1769.786622088],"FR":[1330.905290775,1817.80210308],"BL":[1212.335388668,1791.734519008],"B0":[1261.4,1839.75],"BR":[1310.464611332,1887.765480992]}},"paradise":{"first":{"FL":[1687.554077095,1611.337170327],"FR":[1714.958977625,1584.296064082],"BL":[1701.595099469,1652.974439577],"B0":[1729,1625.933333333],"BR":[1756.404900531,1598.892227089]},"third":{"FL":[1357.165773462,1584.3383413],"FR":[1384.489490952,1611.46147649],"BL":[1315.676282509,1598.810198144],"B0":[1343,1625.933333333],"BR":[1370.323717491,1653.056468523]}}};
 const byCount = [[],['B0'],['FL','FR'],['FL','FR','B0'],['FL','FR','BL','BR'],['FL','FR','BL','B0','BR']];
 const has = key=>Object.prototype.hasOwnProperty.call(parts,key);
 let active = null;
 function base(){return (window.C9_MAPS_BASE || C9_MAP_REG.dir).replace(/\/?$/,'/')}
 function load(key){
   if(!has(key))return false;
   const root=base();
   if(active && active.key===key && active.root===root && (!active.retry || Date.now()<active.retry))return true;
   const entry={key,root,retry:0,images:[]};
   active=entry;
   for(const part of parts[key]){
     const image=new Image();
     image.decoding='async';
     const fail=()=>{entry.retry=Date.now()+30000};
     image.onerror=fail;
     image.onload=()=>{if(image.naturalWidth!==part.size[0]||image.naturalHeight!==part.size[1])fail()};
     entry.images.push(image);
     image.src=root+part.file;
   }
   return true;
 }
 function ready(key){
   return !!(active && active.key===key && active.root===base() && !active.retry &&
     active.images.length===parts[key].length && active.images.every((im,i)=>im.complete &&
       im.naturalWidth===parts[key][i].size[0] && im.naturalHeight===parts[key][i].size[1]));
 }
 function points(key,side,n){
   if(!has(key)||!['third','first'].includes(side)||!Number.isInteger(n)||n<1||n>5)return [];
   return byCount[n].map(s=>layouts[key][side][s].slice());
 }
 function slot(key,side,name,spot){
   if(!has(key)||!spot||!['third','first'].includes(side))return null;
   const point=layouts[key][side][name];if(!Array.isArray(point))return null;
   const [x,y]=point,[px,py,w]=spot,[sx,sy,dx,dy]=C9_MAP_REG.maps[key].t,k=w*1.12/540;
   return {X:270+(x*sx+dx-px)/k,Y:282+(y*sy+dy-py)/k};
 }
// Campus court. Assemble the two landings once per loaded map. World origin (1024,1480),
// mirrored about 1536, 3 drawing units per world pixel. Keep the approved sprites intact.
function schoolLanding(stand,detail,first,make){
 const cv=make(900,900),g=cv.getContext('2d');
 const s=823.1196172248804*3,ox=(1126.88995215311-1024)*3,oy=(1139.1387559808613-1480)*3;
 g.imageSmoothingEnabled=true;g.imageSmoothingQuality='high';
 if(first){g.translate(900,0);g.scale(-1,1)}
 g.translate(-150,-40);
 const terrain=()=>{g.save();if(first){g.translate(3072,0);g.scale(-1,1)}g.drawImage(detail,ox,oy,s,s);g.restore()};
 function poly(a,close=true){
  g.beginPath();g.moveTo(...a[0]);for(const p of a.slice(1))g.lineTo(...p);if(close)g.closePath()
 }
 function area(a,color){poly(a);g.fillStyle=color;g.fill()}
 function line(a,color,w=1){poly(a,false);g.strokeStyle=color;g.lineWidth=w;g.stroke()}
 function clipped(a,fn){g.save();poly(a);g.clip();fn();g.restore()}
 const between=(a,b,t)=>[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t];
 function stone(floor){
  let seed=73;const rnd=()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296};
  clipped(floor,()=>{
   g.fillStyle='#885c43';g.fillRect(150,40,900,900);
   for(let j=10;j<68;j++)for(let i=14;i<72;i++){
    let x=i*13.65+1,y=j*13.65+2,h=Math.round(22*rnd()-11);
    g.fillStyle='rgb('+(209+h)+','+(174+h)+','+(142+h)+')';g.fillRect(x,y,12.8,12.8);
    g.fillStyle='#ffedcb83';g.fillRect(x+.4,y+.3,11.8,1.4);g.fillRect(x+.45,y+2,1.1,9.6);
    g.fillStyle='#6b311532';g.fillRect(x+11.5,y+1,1.2,11.6);g.fillRect(x+.2,y+11.6,11.8,1);
    for(let l=0;l<7;l++){g.fillStyle=l%2?'#5a2a141b':'#fff0d030';g.fillRect(x+rnd()*10,y+rnd()*10,1+rnd()*3,1+rnd()*2)}
   }
  })
 }
 function pattern(a,x,y,w,h){
  const pat=make(w,h),c=pat.getContext('2d');c.translate(-x,-y);c.drawImage(detail,ox,oy,s,s);area(a,g.createPattern(pat,'repeat'))
 }
 const plaza=[[314,160],[385,150],[567,198],[815,489],[889,665],[804,760],[782,803],[723,809],[613,699],[312,394]];
 stone(plaza);
 // Continue the school footpath along the outside face of the steps.
 const path=first?[[270,269],[315,265],[316,380],[723,798],[708,816],[670,818],[375,507],[315,482],[274,460]]:[[292,248],[315,249],[315,380],[723,798],[708,814],[668,821],[365,517],[283,459],[278,390],[287,366]];
 clipped(path,()=>{
   const w=make(560,620),c=w.getContext('2d');
   c.translate(-220,-230);
   for(let j=0;j<45;j++)for(let i=0;i<43;i++){
     const x=219+i*13.5,y=228+j*13.5,f=Math.sin(i*293+j*23)*8;
     c.fillStyle='rgb('+(222+f)+','+(190+f)+','+(161+f)+')';c.fillRect(x,y,14,14);
     c.fillStyle='#936e52';c.fillRect(x,y,1.3,14);c.fillRect(x,y,14,1.3);
     c.fillStyle='#f7ddb898';c.fillRect(x+2,y+2,11,1.2);c.fillRect(x+2,y+2,1.2,11);
     c.fillStyle='#6632151f';c.fillRect(x+11,y+3,2,10);c.fillRect(x+2,y+11,10,2);
   }
   c.globalCompositeOperation='destination-in';
   const a=c.createLinearGradient(322,423,300,445);
   a.addColorStop(0,'#000');a.addColorStop(1,'#0000');c.fillStyle=a;c.fillRect(218,220,600,640);
   const b=c.createLinearGradient(315,0,275,0);
   b.addColorStop(0,'#000');b.addColorStop(1,'#0000');c.fillStyle=b;c.fillRect(218,220,600,640);
   g.drawImage(w,220,230);
 });
 
 const dirt=[[382,124],[444,98],[450,112],[562,156],[575,164],[920,507],[928,523],[928,592],[919,618],[913,638],[918,651],[940,682],[947,718],[850,680],[813,658],[870,538],[551,223],[382,164]];
 pattern(dirt,411,78,25,26);
 line(dirt.slice(1,13),'#92522699',2.2);
 const front=[[381,164],[551,223],[871,539],[871,587],[815,645]];
 function edging(a,b,n,depth){
  const add=(p,y)=>[p[0],p[1]+y],p=(t,y=0)=>add(between(a,b,t),y);
  area([a,b,add(b,depth),add(a,depth)],'#836953');
  line([add(a,depth),add(b,depth)],'#382717',3);
  for(let j=0;j<n;j++){
   area([p(j/n),p((j+1)/n),p((j+1)/n,depth-1.2),p(j/n,depth-1.2)],['#8d7761','#8a6d51','#79614f','#967a61'][j%4]);
   line([p(j/n),p(j/n,depth)],'#4c3a2e',1.6);
  }
  line([a,b],'#38261e',4.5);line([add(a,1),add(b,1)],'#d7b386',1.55)
 }
 const bed=[[315,160],[346,160],[379,160],[477,197],[407,251],[361,247],[315,215]];
 clipped(bed,()=>{g.save();g.translate(249,39);g.scale(1.03,1.03);if(first){g.translate(708,0);g.scale(-1,1)}g.drawImage(stand,0,0);g.restore()});
 line([[316,157],[373,157]],"#57422c",2);edging([315,159],[379,159],4,5);for(const [i,a] of bed.entries())if(i>=2&&i<=5)edging(a,bed[i+1],4,4);
 edging([316,159],[316,351],12,1);
 line([[315,381],[670,746],[722,796]],'#7c5634',4);
 line([[315,382],[671,748],[722,798]],'#e3c6a3',1.8);
 line([[315,388],[669,751],[724,802]],'#996d48',1.5);
 line([[315,351],[315,383]],'#856141',2.5);
 line([[722,796],[768,751]],'#9a7357',2);
 area([[766,700],[808,665],[872,702],[852,784],[784,790],[765,764]],'#51311831');
 
 function fence(a,b,n){
  const up=(p,t)=>[p[0],p[1]-t];
  const edge=[a,b,up(b,59),up(a,59)];
  area(edge,'#063630c9');
  clipped(edge,()=>{
   const len=Math.ceil((b[0]-a[0])/7);
   for(let i=-12;i<len+12;i++){
    const p=between(a,b,i/len);
    for(const sign of [-1,1])line([p,up(between(a,b,(i+sign*7)/len),60)],'#193230',1.6)
   }
  });
  for(const h of [2,27,58]){
    line([up(a,h),up(b,h)],'#101f20',5.4);line([up(a,h+.5),up(b,h+.5)],h===58?'#efba46':'#1a7162',3.4);
    line([up(a,h+1.55),up(b,h+1.55)],h===58?'#fff4a7':'#77ab8e',1.2)
  }
  for(let k=0;k<=n;k++){
    const p=between(a,b,k/n);
    line([p,up(p,60)],'#101e1d',9);line([p,up(p,60)],'#13604f',5);line([[p[0]-1.3,p[1]],[p[0]-1.3,p[1]-60]],'#81cda7',1.8);
    for(const [r,c] of [[4.7,'#101b1c'],[3.1,'#b1c9bd']]){g.fillStyle=c;g.beginPath();g.ellipse(p[0],p[1]-60,r,r*.78,0,0,7);g.fill()}
  }
 }
 for(let j=1;j<front.length;j++)fence(front[j-1],front[j],[0,3,5,1,1][j]);
 const deck=[[124,225],[211,163],[245,191],[245,161],[273,142],[274,111],[280,105],[330,75],[340,78],[342,111],[348,118],[373,135],[619,368],[635,405],[631,419],[610,438],[461,570],[451,577],[446,572],[125,234]];
 
 g.save();g.translate(177,99);g.scale(1.1,1.1);
 g.save();g.translate(-1,10);g.shadowBlur=10;g.shadowColor='#3a1c10aa';area(deck,'#492d1a85');g.restore();
 clipped(deck,()=>{if(first){g.translate(708,0);g.scale(-1,1)}g.drawImage(stand,0,0)});
 edging([124,225],[450,562],11,15);edging([450,562],[536,492],4,15);
 edging([536,492],[555,472],1,16);edging([555,472],[630,409],3,16);
 line([[124,225],[214,162]],'#412b1a',2);
 g.restore();
 // Terrace ends before the team shelter. Move its outer bay in along the roof ridge.
 const cut=first?1551:1562;
 g.save();
 clipped([[754,cut-754],[949,cut-949],[1010,796],[932,899],[790,897]],terrain);
 const dx=first?76:78,dy=first?81:82;
 g.translate(dx,dy);
 const dug=[[717,581],[first?780:784,first?526:528],[970,721],[978,806],[894,885],[871,890],[703,708],[705,655],[721,645],[721,590]];
 const end=cut-dx-dy+2;
 clipped([[697,454],[909,437],[936,end-936],[669,end-669]],()=>clipped(dug,terrain));
 g.restore();
 return cv
}
 function draw(g,key){
   if(!(bgScale>0)||!load(key)||!ready(key)||!C9Maps.ready(key)||C9Maps.lite(key))return false;
   const [sx,sy,dx,dy]=C9_MAP_REG.maps[key].t, x0=bgX+bgScale*dx, y0=bgY+bgScale*dy;
   const k=bgScale*sx,h=bgScale*sy;
   let images=active.images;
   if(key==='school'){
     const detail=C9Maps._layerLevel(1,0);
     if(!detail || detail.width!==2304 || detail.height!==2304)return false;
     if(active.detail!==detail){
       const make=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c};
       const pair=images.map((im,i)=>schoolLanding(im,detail,i===1,make));
       active.courts=pair;active.detail=detail;
     }
     images=active.courts;
   }
   g.save();
   try{
     g.imageSmoothingEnabled=true;g.imageSmoothingQuality='high';
     parts[key].forEach(({rect:[x,y,w,v]},i)=>g.drawImage(images[i],x0+k*x,y0+h*y,k*w,h*v));
   } finally {g.restore()}
   return true;
 }
 return Object.freeze({has,load,ready,points,slot,draw});
})();
window.C9StadiumPack=C9StadiumPack;
// C9_STADIUM_PACK_20261218_END
function drawParkEntryR4(){
  if(STADIUM_KEY!=='empty'||!(bgScale>0))return;
  return window.C9ParkEntryR4.draw(ctx,emptyMarkCanvasPoint);
}
// === PARK_ENTRY_R4_COSMETIC_END ===
// 맵별 야수 미세조정(파생값에 더해지는 보정). dx>0=우, dy>0=아래(홈쪽).
const FIELDER_TUNE = {
  // 기본은 보정 없음. 필요한 맵만 지정.
  // 동네야구장(공원): 외야수 3명이 외야 펜스(분수·벤치)에 바짝 붙어 보임 → 약간 홈쪽(아래)으로 내림.
  town: { lf:{x:0,y:12}, cf:{x:0,y:16}, rf:{x:0,y:12} },
};
function deriveFielders(BP, MND, ofK){
  // 베이스 중심/방향 기반으로 9포지션을 산출.
  const home=BP.home, b1=BP[1], b2=BP[2], b3=BP[3];
  // 홈→2루 단위벡터(필드 깊이 방향, 화면상 위쪽)
  const fx=b2.x-home.x, fy=b2.y-home.y; const fl=Math.hypot(fx,fy)||1;
  const ux=fx/fl, uy=fy/fl;                      // 깊이(외야) 방향
  const homeDist=fl;                              // 홈~2루 거리(필드 스케일 기준)
  // 좌우(1↔3루) 축 단위벡터  (vx>0 방향이 1루(우)쪽)
  const rx=b1.x-b3.x, ry=b1.y-b3.y; const rl=Math.hypot(rx,ry)||1; const vx=rx/rl, vy=ry/rl;
  // 내야수(1·2·3루수·유격수) 공통 하단 보정: 현재보다 미세하게 홈쪽(화면 아래)으로 내린다.
  //   depth축(ux,uy)은 홈→2루(화면 위) 방향이므로, 그 반대로 빼면 홈쪽(아래)으로 이동.
  const infDrop=homeDist*0.035;
  // 1·3루수: 각 베이스에서 외야쪽으로 약간 올리고(up), 1루수는 살짝 우측 위·3루수는 살짝 좌측 위로.
  //   단 좌우 이동은 작게 줘서 파울라인(홈-1루, 홈-3루 연장) 안쪽을 유지한다.
  const cornerUp=homeDist*0.08;       // 베이스보다 외야쪽(위)
  const cornerSide=homeDist*0.05;     // 1루수=우(+v), 3루수=좌(-v)로 살짝
  const f1b={x:b1.x+ux*(cornerUp-infDrop)+vx*cornerSide, y:b1.y+uy*(cornerUp-infDrop)+vy*cornerSide};
  const f3b={x:b3.x+ux*(cornerUp-infDrop)-vx*cornerSide, y:b3.y+uy*(cornerUp-infDrop)-vy*cornerSide};
  // 2루수·유격수(키스톤): 2루 베이스보다 확실히 외야쪽(뒤)에 두어 2루 주자와 겹치지 않게 한다.
  //   실제 야구에서도 2루수·유격수는 베이스 라인보다 외야쪽에 수비한다.
  // 2루수·유격수(키스톤): 2루 베이스보다 약간만 외야쪽으로, 좌우로 충분히 벌려
  //   2루수는 1·2루 사이, 유격수는 2·3루 사이 내야 흙 가장자리에 둔다.
  //   (너무 외야로 올리면 내야가 비어 보이고, 2루에 붙이면 주자와 겹친다)
  const keysUp=homeDist*0.12;                     // 2루보다 살짝 외야쪽
  const sideKeys=homeDist*0.46;                   // 좌우 — 1·2루/2·3루 사이
  const keyCX=b2.x + ux*(keysUp-infDrop), keyCY=b2.y + uy*(keysUp-infDrop);
  const f2b={x:keyCX+vx*sideKeys, y:keyCY+vy*sideKeys};
  const fss={x:keyCX-vx*sideKeys, y:keyCY-vy*sideKeys};
  // 외야수: 다이아몬드 바깥(2루 너머)으로 적정 거리.
  // v51: 구장별 외야 배율. 카메라 축척(fieldW/scl)이 구장마다 달라 같은 논리좌표라도
  //   화면상 외야 확산폭이 달라진다(공터 31% vs 동네 59%). 배율로 보정한다.
  const _kD = (ofK && ofK.depth)  || 1;
  const _kS = (ofK && ofK.spread) || 1;
  const ofDepth=homeDist*0.78*_kD;   // 2루에서 외야로 나가는 깊이
  const ofSpread=homeDist*0.92*_kS;  // 좌우 펼침
  const ofCX=b2.x+ux*ofDepth, ofCY=b2.y+uy*ofDepth;
  // 중견수는 가장 깊게, 좌·우익수는 좌우로 벌리되 중견수보다 '아래로(홈쪽)' 내려 V자 포메이션.
  const cf={x:ofCX, y:ofCY};
  const cornerDrop=homeDist*0.20;    // 좌·우익수를 중견수보다 홈쪽으로 내리는 양(일자 방지)
  const lf={x:ofCX - vx*ofSpread, y:ofCY - vy*ofSpread - uy*cornerDrop};
  const rf={x:ofCX + vx*ofSpread, y:ofCY + vy*ofSpread - uy*cornerDrop};
  return {
    pitcher:{x:MND.x, y:MND.y}, catcher:{x:home.x, y:home.y+(home.y-MND.y)*0.30},
    '1b':f1b, '2b':f2b, ss:fss, '3b':f3b, lf:lf, cf:cf, rf:rf
  };
}
function applyFieldGeometry(key){
  const g = STADIUM_GEOM[key] || {};
  const BP = g.BASEPT || BASE_GEOM.BASEPT;
  const MND = g.MOUND || BASE_GEOM.MOUND;
  const PL = g.PLATE || { x:BP.home.x, y:BP.home.y };
  // 전역 베이스/마운드/홈 갱신(깊은 복사)
  BASEPT = { 1:{...BP[1]}, 2:{...BP[2]}, 3:{...BP[3]}, home:{...BP.home} };
  MOUND = {...MND};
  PLATE = {...PL};
  // 야수 파생 + 맵별 미세조정
  const der = deriveFielders(BASEPT, MOUND, g.ofK);
  const tune = FIELDER_TUNE[key] || {};
  const out = {};
  for(const id of ['pitcher','catcher','1b','2b','ss','3b','lf','cf','rf']){
    const t = tune[id] || {x:0,y:0};
    out[id] = { x: der[id].x + (t.x||0), y: der[id].y + (t.y||0) };
  }
  if(key==='empty'){
    out['1b']=emptyFieldLogicalPoint(EMPTY_FIELD_R3.idleCornersMetres.first[0],EMPTY_FIELD_R3.idleCornersMetres.first[1]);
    out['3b']=emptyFieldLogicalPoint(EMPTY_FIELD_R3.idleCornersMetres.third[0],EMPTY_FIELD_R3.idleCornersMetres.third[1]);
  }
  FHOME = out;
  // v63: 펜스 반경을 이 구장의 실제 외야수 정위치에서 역산한다.
  //   clampToField 는 (외야수 목적지) 반경을 (fenceR(deg) - margin) 로 조인다.
  //   FHOME 외야수(lf/cf/rf)가 그 안에 들어오도록 펜스를 정위치보다 넉넉히 밖에 둔다.
  //   → moveActor 클램프 결과 == FHOME 이 되어 returnFielders 강제대입 시 순간이동이 사라진다.
  //   RC(중앙)=cf 깊이 기준, RP(파울선쪽)=lf/rf 깊이 기준. 여기에 클램프 마진(28) + 여유(14)를 더한다.
  {
    const CLAMP_MARGIN = 28, SLACK = 14, pad = CLAMP_MARGIN + SLACK;
    const rOf = id => Math.hypot(FHOME[id].x - PLATE.x, FHOME[id].y - PLATE.y);
    const rCF = rOf('cf');
    const rCorner = Math.max(rOf('lf'), rOf('rf'));
    // 펜스는 항상 정위치보다 밖(+pad). 단 기존 최소치(pro 실측)보다 작아지지 않게 하한을 둔다.
    if(key==='empty'){
      FENCE_RC=emptyFieldFenceRadius(-90);
      FENCE_RP=Math.max(emptyFieldFenceRadius(foulLineDeg(1)),emptyFieldFenceRadius(foulLineDeg(3)));
    } else {
      FENCE_RC = Math.max(172, rCF + pad);
      FENCE_RP = Math.max(174, rCorner + pad);
    }
  }
  // 이미 생성된 야수 액터가 있으면 홈포지션 즉시 반영
  if(typeof SC!=='undefined' && SC.fielders){
    for(const id of ['pitcher','catcher','1b','2b','ss','3b','lf','cf','rf']){
      const a=SC.fielders[id]; if(a){ a.x=FHOME[id].x; a.y=FHOME[id].y; }
    }
  }
  // v198: 구장마다 다이아몬드 크기가 달라 논리단위↔미터 환산도 달라진다.
  refreshFieldMetric();
}
const FIELDER_IDS = ['pitcher','catcher','1b','2b','ss','3b','lf','cf','rf'];
const FNAME_KO = { pitcher:'투수', catcher:'포수', '1b':'1B','2b':'2B', ss:'SS','3b':'3B', lf:'LF', cf:'CF', rf:'RF' };
// v199: 이름표에 쓰는 한국어 포지션명(카드가 모자라 이름을 채울 수 없는 자리에 쓴다).
const FPOS_KO = { pitcher:'투수', catcher:'포수', '1b':'1루수', '2b':'2루수', ss:'유격수',
                  '3b':'3루수', lf:'좌익수', cf:'중견수', rf:'우익수' };

// 팀 팔레트
const TEAMPAL = {
  blue:{ cap:'#4385ec', capDk:'#1c3a92', jer:'#3c74da', jerDk:'#1d3d88', hi:'#7fb0ff' },
  red :{ cap:'#ef5252', capDk:'#7e1d1d', jer:'#dd3c3c', jerDk:'#8a1f1f', hi:'#ff9a9a' }
};
const SKIN='#f0c69e', GLOVE='#9c5a22', SHOE='#23262e', WHITE='#f5f5f5', OUTLINE='#10131c';

// 8방향 단위벡터 (0=S 1=SE 2=E 3=NE 4=N 5=NW 6=W 7=SW), 화면좌표(+y=아래)
const DIRV = [[0,1],[0.707,0.707],[1,0],[0.707,-0.707],[0,-1],[-0.707,-0.707],[-1,0],[-0.707,0.707]];

/* ══════════════════════════════════════════════════════════════════════════
   v198: 실제 속도 기반 이동 물리 (MOTION MODEL)
   ══════════════════════════════════════════════════════════════════════════
   [배경] v197 까지 주루·송구 시간은 연출 감각으로 고른 상수(230~620 ms)였다.
     100초 실측 결과 주자 중앙값 18.7 m/s(최대 238), 공 중앙값 59.4 m/s(최대 299)로
     실제 야구의 5~30배였다. 그래서 주자는 다리 모션이 따라오지 못한 채 미끄러지고,
     송구는 공이 '휙' 지나갔다.
   [모델] 논리좌표 → 미터 환산을 먼저 만들고, 모든 이동 시간을 **실제 m/s** 에서 계산한다.
     · 논리좌표는 축척이 비등방이다(원본 다이아몬드가 세로로 눌려 있다).
       네 변(각 27.432 m = 90 ft)의 |dx|·|dy| 평균에서 축별 units/m 를 구한다.
     · 구장을 바꾸면 BASEPT 가 바뀌므로 applyFieldGeometry() 가 다시 부른다.
   ⚠ 이 파일에서 '거리 → 시간' 을 직접 상수로 쓰지 말고 travelMs() 를 쓴다. */
const BASE_PATH_M = 27.432;            // 베이스 간 90 ft
const PITCH_DIST_M = 18.44;            // 마운드 ~ 홈 60 ft 6 in
/* 연출 압축 계수. 1 = 실제 시간 그대로.
   ⚠ v199: 1.0(실제 시간)은 **화면에서 너무 느리게 보인다**(사용자 보고).
     구장이 크게 축소돼 있어(홈→1루가 430 px 화면에서 약 108 CSS px) 실제 4.8초짜리
     주루가 초당 22 px 로 기어가는 것처럼 읽힌다. 속도의 **비율**(등급차·주자 vs 송구)은
     그대로 두고 경기 시계만 압축한다.
     0.38 = 홈→1루 약 2.1초(실제 4.8초). 캐릭터가 구장에 비해 크게 그려져 있어
     '몸길이/초' 기준으로 보면 이 정도가 실제 달리기처럼 읽힌다.
     다리 사이클은 이동 거리로 돌아가므로(RUN_CYCLE_M) 압축해도 발이 지면과 맞는다.
     배속(gameSpeed 1·2·3)은 tweenTo/ballArc/sleep 이 따로 나누므로 여기서 건드리지 않는다. */
const PLAY_TIME_SCALE = 0.30;
let FIELD_UX = 3.6, FIELD_UY = 2.1;    // 논리 단위/미터 (가로·세로)
function refreshFieldMetric(){
  const legs = [
    [BASEPT[1].x-PLATE.x,     BASEPT[1].y-PLATE.y],
    [BASEPT[2].x-BASEPT[1].x, BASEPT[2].y-BASEPT[1].y],
    [BASEPT[3].x-BASEPT[2].x, BASEPT[3].y-BASEPT[2].y],
    [PLATE.x-BASEPT[3].x,     PLATE.y-BASEPT[3].y]
  ];
  const half = BASE_PATH_M/Math.SQRT2;  // 각 변은 다이아몬드 축에서 45° → 축 성분 = 27.432/√2 m
  let sx=0, sy=0;
  for(const [dx,dy] of legs){ sx += Math.abs(dx); sy += Math.abs(dy); }
  FIELD_UX = Math.max(0.5, (sx/legs.length)/half);
  FIELD_UY = Math.max(0.5, (sy/legs.length)/half);
}
function fieldMetres(dx,dy){ return Math.hypot(dx/FIELD_UX, dy/FIELD_UY); }
function metresBetween(ax,ay,bx,by){ return fieldMetres(bx-ax, by-ay); }
/* v211: (fx,fy)→(tx,ty) 선을 **D 미터 더 지난**(D<0 이면 모자란) 점.
   실책 과송구/약송구, 빠진 공이 구르는 거리를 구장 metric 으로 재기 위한 것이다.
   화면 유닛으로 직접 더하면 구장마다 실제 거리가 2배까지 달라진다(FIELD_UX 1.70~3.61). */
function beyondM(fx,fy,tx,ty,D){
  const dx=tx-fx, dy=ty-fy, m=fieldMetres(dx,dy)||1, k=(m+D)/m;
  return clampToField(fx+dx*k, fy+dy*k, 24);
}
// 실제 속도(m/s)로 (ax,ay)→(bx,by) 를 가는 데 걸리는 시간(ms).
function travelMs(ax,ay,bx,by,mps,minMs){
  const m = metresBetween(ax,ay,bx,by);
  return Math.max(minMs||0, (m/Math.max(0.5,mps))*1000*PLAY_TIME_SCALE);
}

/* ── 등급 → 실제 속도 ──────────────────────────────────────────────────
   카드 스탯은 9등급 위계와 1:1 이다(01-data.js TIER_RANGE):
     캐치볼러 20~29 · 동네야구 30~39 · 사회인리거 40~49 · 선출 50~59 ·
     육성선수 60~69 · 퓨처스 70~79 · 1군 80~89 · 올스타 90~94 · 레전드 95~99
   [송구] 캐치볼러 ≈ 18 m/s(65 km/h, 동네 캐치볼) → 사회인리거 ≈ 27 m/s(97 km/h)
     → 육성선수 ≈ 34 m/s(122 km/h ≈ 76 mph, KBO 퓨처스 내야 송구) → 레전드 42 m/s(151 km/h).
     지수 0.75 로 상위 등급의 증가폭을 눌러 최상위에서 비현실적으로 빨라지지 않게 한다.
   [주루] 20 → 5.6 m/s, 99 → 8.2 m/s. (MLB 평균 스프린트 속도 ≈ 8.2 m/s,
     홈→1루 평균 4.3초 ≈ 6.4 m/s 구간과 일치) */
const STAT_MIN = 20, STAT_MAX = 99;
function statNorm(s){
  const v = (typeof s==='number' && isFinite(s)) ? s : 55;
  return Math.max(0, Math.min(1, (v-STAT_MIN)/(STAT_MAX-STAT_MIN)));
}
const THROW_MPS_MIN = 18, THROW_MPS_MAX = 42;
function throwMps(stat, role){
  const v = THROW_MPS_MIN + (THROW_MPS_MAX-THROW_MPS_MIN)*Math.pow(statNorm(stat), 0.75);
  // 외야 송구가 가장 강하고, 포수는 앉은 자세라 약간 낮다.
  return v * (role==='of' ? 1.08 : role==='c' ? 0.98 : 1);
}
const RUN_MPS_MIN = 5.6, RUN_MPS_MAX = 8.2;
function runMps(stat){ return RUN_MPS_MIN + (RUN_MPS_MAX-RUN_MPS_MIN)*statNorm(stat); }
// 정지 상태(타석·귀루)에서 출발하는 구간은 가속 손실을 반영해 조금 느리다.
const RUN_STANDING_START = 0.85;
// 투구 구속: 캐치볼러 ≈ 26 m/s(94 km/h) → 육성선수 ≈ 38 m/s(137 km/h) → 레전드 43 m/s(155 km/h)
function pitchMps(stat){ return 26 + 17*Math.pow(statNorm(stat), 0.8); }
/* 액터에 실린 카드 스탯. setFieldDefense/playEvent 가 실어 준다.
   미지정(카드 정보가 없는 임시 주자 등)이면 중간 등급(선출)으로 본다. */
function actorStat(a, fallback){ const v=a&&a._stat; return (typeof v==='number'&&isFinite(v)) ? v : (fallback||55); }
function fielderRole(id){ return (id==='lf'||id==='cf'||id==='rf') ? 'of' : (id==='catcher' ? 'c' : 'if'); }
refreshFieldMetric();   // 기본(공터) 지오메트리 기준 초기값. 구장 전환 시 갱신된다.

// ───── 캔버스 / 뷰 ─────
let cv, ctx, fieldBuf, fieldCtx;
let cvW=0, cvH=0, vS=1, vSx=1, vSy=1, vX=0, vY=0;
let runTick=0, _lastRunMark=0, _loopOn=false;
// Screenshot framing is the new 150% baseline; animation zoom ratios stay relative.
const CAMERA_BASE_REF_ZOOM = 1.25; // historical cinematic ratios only
const CAM_IDLE_ZOOM = 1.50;
/* ══ v216 PC 기본 시점 140% ════════════════════════════════════════════════════
   [사용자 지시] "PC에서는 기본 카메라 구도가 선수 이름을 잘라서 어색함. 기본확대율을 140%로."
   [함정] CAM_IDLE_ZOOM 은 **화폐단위**다 — syncSize 가 bgScale = defaultScale / CAM_IDLE_ZOOM 으로
     세계 배율을 정하므로, 상수 자체를 1.40 으로 바꾸면 **표시만 140% 가 되고 픽셀은 1px 도 안 변한다**
     (A/B 실측: 스프라이트 박스·이름표 위치 전부 동일, 중견수 이름 여전히 잘림).
   [고침] **아이들 카메라 목표**만 getter 로 낮춘다. bgScale 의 나눗셈은 상수 그대로 두므로
     그려지는 배율이 정확히 1.40/1.50 = 93.3% 가 된다 — 중견수 이름표 칩이 −3px → +19~25px 로
     화면 안에 들어오고(710×800), 커버 하한 0.89~1.12 < 1.40 이라 레터박스가 없으며,
     travelMs·metresBetween 은 논리 좌표라 투구·송구·주루 시간은 변하지 않는다.
   [PC 판정] 게임 컨테이너 폭 ≥ 600 — 00-layout-width.js 의 토큰(한 계약 한 자리).
   ⚠ 아래 두 자리는 '아이들' 이 아니라 **기준 단위**라 상수를 그대로 쓴다:
       syncSize 의 baseScale=defaultScale/CAM_IDLE_ZOOM, verify_v210 의 문자열 핀. */
/* v241 [사용자 지시 32차] "PC에서는 기본 확대 배율을 200%로." — 아이들 목표만 바꾼다(위 [함정] 그대로 · 타구 연출 배율은 camLegacy 로 같이 비례). */
/* v249 [사용자 지시] "710×800 에서 300%, 모바일에서 210% 를 기본 배율로" — 표시 배율(zoom-lv = effectiveViewZoom × 100) 기준. 아이들 목표만(CAM_IDLE_ZOOM 은 기준 단위 그대로). */
const PC_IDLE_ZOOM = 3.00, MOBILE_IDLE_ZOOM = 2.10;
function idleZoom(){
  return (window.LayoutW && typeof LayoutW.is==='function' && LayoutW.is(600)) ? PC_IDLE_ZOOM : MOBILE_IDLE_ZOOM;
}
let userZoom=1, userPanX=0, userPanY=0;
let _baseScale=1, _zoomMinDyn=0.05, _viewZoomMin=0.1, _autoZoomFloor=0.1, _visibleFieldH=0, _coverFieldH=0;   // v238: _autoZoomFloor = 옛 그림 cover(자동 카메라의 바닥)
let _forceResync=false, _cameraFitH=0;
const ZOOM_MIN=0.05, ZOOM_MAX=2.00;
/* v195 가 남긴 죽은 상수(CAMERA_REF_FIELD_RATIO=0.72)는 v198 에서 제거했다.
   '카메라 기준 높이를 레이아웃과 분리한다'는 의도는 살아 있지만, 실제 기준은
   syncSize() 의 frameH(= 캔버스 높이 − 하단 바)다. 참조되지 않는 상수를 남겨 두면
   다음 사람이 그것이 적용 중이라고 오해한다(이 버그가 정확히 그렇게 생겼다). */

// ───── 씬 (동적 액터) ─────
/* v200: 액터마다 고정 식별자. 진단·검증기가 '같은 선수'를 프레임 간에 추적하려면
   그리기 시점의 역할(batter/runner)이 아니라 **슬롯**이 기준이어야 한다.
   (타자가 주자로 바뀌면 그리기 id 는 바뀌지만 사람은 같다 → 크기 급변 같은 결함을 놓친다.) */
const SC = {
  defTeam:'red', atkTeam:'blue',
  fielders:{}, // id -> {x,y,dir,name,run}
  batter:{ x:0,y:0,dir:0,name:'타자',vis:true,run:false,sw:0 },
  runners:[ {x:0,y:0,dir:0,vis:false,run:false,name:""},
            {x:0,y:0,dir:0,vis:false,run:false,name:""},
            {x:0,y:0,dir:0,vis:false,run:false,name:""} ],
  // 안타/도루 애니메이션 전용 임시 액터 (슬롯 충돌 방지)
  tempRunners:[ {x:0,y:0,dir:0,vis:false,run:false,name:"",act:null},
                {x:0,y:0,dir:0,vis:false,run:false,name:"",act:null},
                {x:0,y:0,dir:0,vis:false,run:false,name:"",act:null} ],
  ball:{ x:200,y:243,z:0,vis:true }
};
FIELDER_IDS.forEach(id=>{ SC.fielders[id]={x:FHOME[id].x,y:FHOME[id].y,dir:0,name:FNAME_KO[id],run:false,vis:true,id:id,_slot:id}; });
SC.batter._slot='batter';
SC.runners.forEach((r,i)=>{ r._slot='r'+i; });
SC.tempRunners.forEach((r,i)=>{ r._slot='t'+i; });
// Bind at label assignment. Actor slots are reused and runner wrappers hold _card.
const c9RosterIds = new Set(ALL_CARDS.map(c=>c.id));
const c9RosterByActor = new WeakMap(), trialRoster = new WeakMap();
function c9BindRoster(a,source){
  const card=source?._card || source; trialRoster.set(a,card);
  const id=typeof card==='string' ? card : card?.id;
  if(c9RosterIds.has(id)) c9RosterByActor.set(a,id);
  else c9RosterByActor.delete(a);
}
function c9RosterId(a,role){
  return a && a.vis!==false ? (c9RosterByActor.get(a)||null) : null;
}


// Engine direction 0=S, 1=SE, …; pack rows start at UP and turn clockwise.
const PACK_DIRECTIONS=['UP','UP-RIGHT','RIGHT','DOWN-RIGHT','DOWN','DOWN-LEFT','LEFT','UP-LEFT'];
const PACK_DIR=[4,3,2,1,0,7,6,5];
const CHARACTER_IMAGES={};
let SPRITES=null, SPRITES_RED=null;
/* v198: 선수 표시 크기.
   0.208 에서 0.234 로 12.5% 키웠다(사용자 보고: "선수가 전반적으로 너무 작다").
   실측 기준 — 430×932 공터에서 서 있는 선수 몸높이 85 → 96 디바이스 px.
   ⚠ 원화를 리사이즈하지 않는다. 표시 배율만 바꾼다. */
const SPR_K=0.234;
/* 타격 클립 전용 배율.
   v209: 1.40 → 1.27 → **1.35**.
   v200 이 적어 둔 의도는 "타석 자세를 서 있는 선수와 **같게** 맞춘다" 였는데, 그때 쓴 주자 몸높이
   89 px 는 실제 범위(89~94)의 **최솟값**이었다. 팩 전수 실측(머리~발 = pivot.y − ink.top 중앙값):
     batter_swing_back 69 · batter_anchor 92 · runner_anchor 93 · runner_run 92 · fielder_run 92
   69 × 1.27 = 87.6 → **타자만 주자보다 5.4% 작게** 그려지고 있었다. 69 × 1.35 = 93.2 로 맞춘다.
   ⚠ 사람 크기를 **잉크 박스**(ink[3]−ink[1])로 재면 안 된다 — 타석 자세는 배트가 머리 위로 나와
     박스가 부푼다(batter.anchor 잉크 112 px vs 머리~발 92 px, 차이는 전부 배트다).
     **pivot 기준(머리~발)**으로 잰다.
   프레임별 개별 보정은 하지 않는다(클립 전체에 같은 상수). */
const BATTER_BODY_SCALE=1.35;
/* `batter.anchor`(타석으로 걸어 들어오는 자세)는 원화가 타격 자세와 다르다 —
   머리~발 92 px 로 **주자(93)와 사실상 같다**. 따라서 93/92 ≈ 1.01.
   ⚠ v209 초안에서 0.96 을 쓴 것은 잉크 박스(배트 포함 112 px)로 역산했기 때문이고, 틀렸다.
   ⚠ 프레임별 보정은 하지 않는다 — 계약대로 **클립 계열마다 상수 하나**다. */
const BATTER_ANCHOR_BODY_SCALE=1.01;
/* 클립 계열 → 몸 배율. 여기 없으면 1.00(주자·야수 원화 기준). */
/* ══ v211 [영상검토 ①] "포수가 앉은 채로 미묘하게 움직임" — 진짜 원인 ═════════════
   [실측] 포수의 **월드 좌표는 전혀 움직이지 않는다**(100초 중 5887/6002 프레임이 정확히 FHOME).
     그런데 승인 팩의 포수 클립 10개가 전부 pivot [64,112] 를 선언하는데, **원화의 몸이
     시트마다 어긋나 있다.** 직접 측정(알파 가중 머리띠 중심, anchor.UP.00 기준):
       머리띠 중심  catch_back.BACK.00~05 = -3.23 / -3.96 / -2.71 / -2.80 / -3.41 / -3.26 px
       몸 전체 중심            〃            = -2.44 / -3.38 / -4.03 / -2.65 / -2.19 / -1.81 px
     보정값은 **전환이 일어나는 셀**(진입 00, 복귀 05)의 몸 중심 이동을 최소화하도록 고른다:
       -2.5 → 진입 +0.06 px, 복귀 -0.69 px (무보정 -2.44 / +1.81 에서 줄어든다)
     즉 catch 시트는 anchor 시트보다 약 3 px **왼쪽**에 그려져 있고, pivot 이 같으니
     아무것도 그 차이를 상쇄하지 않는다.
   [화면] animatePackPitch 가 매 투구마다 actAt(c,'catch',…) 로 이 클립을 틀고, 0.75초 뒤
     act 가 끝나면 anchor 로 돌아온다. 100초에 43회 — 앉은 자세 그대로 몸만 좌우로 3 px 씩
     튀는 것이 **투구마다 두 번** 반복된다. 다른 선수도 시트 오차는 있지만 그들은 그때
     실제로 뛰거나 던지고 있어 오차가 동작 안에 숨는다. 포수만 멈춘 채로 이걸 한다.
   [처리] 원화는 **건드리지 않는다**(리사이즈·미러·리컬러 금지 계약). 같은 픽셀을
     **그리는 지점만** 되돌린다. pivot.x 에 보정을 더하면 그만큼 오른쪽으로 그려진다.
   ⚠ 클립군당 상수 하나다 — 프레임별 보정은 금지(타격 배율에서 세운 규칙과 같다).
   ⚠ catcher.throw_back 에는 쓰지 않는다. 측정값이 -3.7 / -3.6 / -3.1 / -6.5 / +8.0 / -17.9 로
     뒤 셀은 **실제 송구 동작**이다. 상수로 덮으면 동작을 망가뜨린다. */
const PACK_REG_X = {};   // v247: V8.5 포수 원화는 등록이 맞다 — v246 의 catch_back -2.5 보정은 옛 원화 전용(legacy/v246-character-pack)
function clipRegX(clip){ return PACK_REG_X[clip] || 0; }
function clipBodyScale(clip){
  if(DOT9.has(clip)) return 1;   // v267: 새 도트는 모든 동작의 키가 같다(프레임 배율 하나)
  if(clip.startsWith('batter.anchor.')) return BATTER_ANCHOR_BODY_SCALE;
  if(clip.startsWith('batter.'))        return BATTER_BODY_SCALE;
  return 1;
}
/* 클립 계열이 바뀌면 배율도 바뀐다(타석 1.27 → 주루 1.00). 한 프레임에 갈아끼우면
   **같은 선수가 갑자기 작아진다**(실측 0.328 → 0.234, 한 프레임에 −29%).
   사람이 바뀐 게 아니므로 배율은 이 시간 동안 이어 붙인다. */
const BODY_SCALE_BLEND_MS=140;
// v267: 새 도트가 켜져 있으면 옛 프레임 이름도 같은 순간의 새 그림으로 바뀐다(src/05-v267b-dots.js). 꺼지면 v266 팩 그대로.
function packFrame(id){ return (DOT9.on && (DOT9.frame(id) || DOT9.alias(id))) || CHARACTER_PACK.frames[id]; }
function packTexture(fr){ return fr && (fr.dot ? DOT9.plain(fr, false) : CHARACTER_IMAGES[fr.texture]); }
function packTextureRed(fr){ return fr && (fr.dot ? DOT9.plain(fr, true) : CHARACTER_IMAGES_RED[fr.texture]); }
const CHARACTER_IMAGES_RED = {};
/* v249: 이 선수가 상대(AI) 팀인가 — 수비수는 AI 수비 하프에, 타자·주자는 유저 수비 하프에 빨강. */
function actorIsRival(a, role){ const k=actorKind(a, role); return k.fielder ? !G._userDefenseHalf : !!G._userDefenseHalf; }

/* ══════════════════════════════════════════════════════════════════════════
   v198: 클립 재생 계약 (PLAYBACK CONTRACT)
   ══════════════════════════════════════════════════════════════════════════
   [문제 ①] playAct(f,'throw',400) 은 8셀짜리 투구 클립을 400 ms 에 욱여넣는다.
     100초 실측에서 송구 셀 8장이 각각 16~50 ms 만 유지돼 rAF 1프레임도 못 받은 셀이
     생겼다 — "수비수가 송구 모션을 모두 사용하지 않는다"의 실제 원인이다.
   [문제 ②] 투구 1240 ms 중 400 ms(32%), 스윙 1920 ms 중 780 ms(41%)가 '마무리 복귀'다.
     동작은 이미 끝났는데 화면이 멈춰 있어 전체가 느리게 보였다.
   [계약]
     ① 모든 셀은 최소 MIN_CEL_MS 동안 화면에 남는다  → 버려지는 셀이 없다.
     ② 마무리 구간(phase)만 PHASE_WARP 로 압축한다   → 동작은 빨라지고 핵심 셀은 원화 속도.
     ③ playAct(dur) 의 dur 은 이제 **하한**이다. 셀 수 × MIN_CEL_MS 보다 짧게는 못 준다.
   ⚠ 셀을 건너뛰어 속도를 내지 말 것. 속도는 PHASE_WARP 로만 조절한다. */
const MIN_CEL_MS = 48;                       // 60 Hz 에서 약 3프레임 — 눈에 확실히 남는 하한
const PHASE_WARP = {
  // 동작 직전 준비 자세: 조금만 줄인다
  set:0.70, ready:0.70, ready_squat:0.70, receive:0.80, approach:0.85,
  // 마무리·복귀: 크게 압축한다
  followthrough:0.60, recovery:0.35, secure:0.45, secure_recover:0.45,
  relax:0.45, recover_forward_up:0.45, recover_front_right:0.45,
  lower_front_right:0.45, raise_horizontal:0.45, raise_bat:0.45,
  ready_return:0.45, ready_settle:0.45
};
/* 워프된 타임라인을 클립마다 1회 만들어 둔다. 원본 CHARACTER_PACK 은 건드리지 않는다
   (프레임 좌표/키는 생성물이라 손으로 고치지 않는다는 v197 계약 유지). */
const PACK_TIMELINE = {};
(function buildPackTimelines(){
  for(const [key,clip] of Object.entries(CHARACTER_PACK.clips)){
    let t=0; const keys=[];
    for(const k of clip.keys){
      const w = (k.phase && PHASE_WARP[k.phase]!=null) ? PHASE_WARP[k.phase] : 1;
      const d = Math.max(MIN_CEL_MS, Math.round(k.duration_ms*w));
      keys.push({frame:k.frame, phase:k.phase, start:t, dur:d});
      t += d;
    }
    PACK_TIMELINE[key] = {keys, duration:t, cels:clip.keys.length,
                          floor:clip.keys.length*MIN_CEL_MS, source:clip.duration_ms};
  }
})();
/* v198: 파생 클립 — 주자 슬라이딩.
   승인 팩에는 '주자 전용 슬라이드' 원화가 없다(CONTINUATION_v197.known_asset_gaps).
   글러브를 낀 fielder.sliding_catch 를 맨손 주자에게 쓸 수는 없으므로,
   주자 달리기 사이클에서 **다리를 가장 크게 뻗은 셀**(.02)을 붙잡고
   slideIntoBase() 가 실제 지면 이동·감속·흙먼지를 만든다.
   → 원화를 새로 만들지 않고도 "제자리에 엎어진다"가 사라진다.
   ⚠ 진짜 슬라이딩 포즈가 필요하면 새 원화 승인이 먼저다. 여기서 셀을 회전·반전하지 않는다. */
/* v199: 평범한 포구 전용 파생 클립.
   fielder_sliding_catch 6셀은 '달려옴 → 자세 낮춤 → 몸을 던짐 → 엎드려 포구 → 미끄러짐 → 일어남'
   이라는 **다이빙 캐치** 한 동작이다. v198 까지는 평범한 땅볼 포구(catch/field)도 이 6셀을
   통째로 돌려, 굴러오는 공에 매번 몸을 던지는(엎드리는) 것처럼 보였다.
   서 있는 3셀(달려옴·자세 낮춤·공 잡고 일어남)만 뽑아 평범한 포구를 만든다.
   엎드리는 3셀은 실제 다이빙(dive/slide)에서 계속 쓰이므로 버려지는 셀은 없다. */
const FIELD_CATCH_CELS = [0, 1, 5];
const FIELD_CATCH_MS = [150, 170, 230];
const RUNNER_SLIDE_MS = 520;
for(const dir of PACK_DIRECTIONS){
  const frame = 'runner_run.'+dir+'.02';
  if(!CHARACTER_PACK.frames[frame] || CHARACTER_PACK.clips['runner.slide.'+dir]) continue;   // v247: V8.5 전용 슬라이딩이 있으면 그것을 쓴다
  PACK_TIMELINE['runner.slide.'+dir] = {
    keys:[{frame, phase:'slide', start:0, dur:RUNNER_SLIDE_MS}],
    duration:RUNNER_SLIDE_MS, cels:1, floor:MIN_CEL_MS, source:RUNNER_SLIDE_MS, derived:true
  };
}
for(const dir of PACK_DIRECTIONS){
  const keys=[]; let t=0;
  for(let i=0;i<FIELD_CATCH_CELS.length;i++){
    const frame='fielder_sliding_catch.'+dir+'.0'+FIELD_CATCH_CELS[i];
    if(!CHARACTER_PACK.frames[frame]){ keys.length=0; break; }
    const d=Math.max(MIN_CEL_MS, FIELD_CATCH_MS[i]);
    keys.push({frame, phase:i===0?'approach':i===1?'drop':'secure', start:t, dur:d});
    t+=d;
  }
  if(keys.length) PACK_TIMELINE['fielder.field.'+dir]={keys, duration:t, cels:keys.length,
    floor:keys.length*MIN_CEL_MS, source:t, derived:true};
}
/* ══ v212 [사용자 지시] "타자 타석에서 대기 시 약한 아이들링 모션을 줄 것" ═══════════
   [현상] `batter.ready.BODY_RIGHT_HEAD_UP` 는 **셀 한 장짜리 루프**다
     (batter_swing_back.BODY_RIGHT_HEAD_UP.00 을 1000 ms 동안 그대로 유지).
     투구를 기다리는 내내 타자가 완전히 정지한 그림이라, 다른 선수들이 움직이는 화면에서
     혼자 정지 화상처럼 보인다.
   [처리] **승인 셀만** 쓴다(새 원화 없음, 리사이즈·미러·리컬러 없음).
     swing_back 의 00(ready) 과 01(takeback) 은 실측상 몸 중심이 (0.3, 1.1) px 밖에
     차이나지 않는 **거의 같은 타격 준비 자세**다 — 배트 끝이 살짝 서고 무게중심이
     조금 내려앉는 정도. 두 셀을 느리게 오가면 실제 타자의 **배트 웨글/호흡**으로 읽힌다.
   ⚠ 02(left_leg_lift) 이후는 쓰지 않는다. 다리가 들려 **스윙을 시작하는 것처럼** 보인다.
   ⚠ 느려야 한다. 빠르면 '떨고 있는' 것처럼 보인다 — 한 주기 1.9초(실제 타자 웨글과 같은 템포).
   ⚠ 이 클립은 batter.* 라 clipBodyScale 이 BATTER_BODY_SCALE(1.35)을 준다.
     ready 와 같은 시트·같은 배율이므로 전환에 크기 변화가 없다. */
const BATTER_IDLE_MS = [760, 420, 720];        // 00 → 01 → 00, 한 주기 1900 ms
{
  const _d = 'BODY_RIGHT_HEAD_UP';
  const _rd = CHARACTER_PACK.frames['batter_ready.'+_d+'.01'];   // v247: V8.5 는 전용 준비 2자세 — 스윙 01(앞발 들기)을 쓰지 않는다
  const _f0 = (_rd?'batter_ready.':'batter_swing_back.')+_d+'.00', _f1 = (_rd?'batter_ready.':'batter_swing_back.')+_d+'.01';
  if(CHARACTER_PACK.frames[_f0] && CHARACTER_PACK.frames[_f1]){
    const keys=[]; let t=0;
    [[_f0,'settle'],[_f1,'waggle'],[_f0,'settle']].forEach(([frame,phase],i)=>{
      const d=Math.max(MIN_CEL_MS, BATTER_IDLE_MS[i]);
      keys.push({frame, phase, start:t, dur:d}); t+=d;
    });
    PACK_TIMELINE['batter.idle.'+_d]={keys, duration:t, cels:keys.length,
      floor:keys.length*MIN_CEL_MS, source:t, derived:true};
  }
}
// v267: 새 도트에만 있는 동작(뜬공 포구 · 포수 달리기 · 블로킹 · 리드 자세)의 길이를 등록한다. 옛 동작의 길이는 건드리지 않는다.
for(const k of Object.keys(DOT9.clips)) if(!PACK_TIMELINE[k]) PACK_TIMELINE[k]=DOT9.clips[k];
// 이 클립을 '한 셀도 빠뜨리지 않고' 재생하는 데 필요한 최소 시간(ms).
function clipMinMs(key){ const tl=PACK_TIMELINE[key]; return tl ? tl.duration : 0; }
function packClipFrame(key, elapsed, loop=false){
  if(DOT9.has(key)) return DOT9.clipFrame(key, elapsed, loop);   // v267
  const tl=PACK_TIMELINE[key];
  if(!tl) return null;
  const t=loop ? Math.max(0,elapsed)%tl.duration : Math.min(tl.duration-0.001,Math.max(0,elapsed));
  const k=tl.keys.find(k=>t<k.start+k.dur)||tl.keys[tl.keys.length-1];
  return {frame:packFrame(k.frame),id:k.frame,clip:key,phase:k.phase};
}
function setupSprites(){
  if(DOT9.wanted && DOT9.state!=='fail' && !(typeof C9Load!=='undefined')) DOT9.boot();   // v267: 대기열이 없는 환경(검사)에서는 바로
  for(const [key,src] of Object.entries(CHARACTER_PACK.textures)){
    if(CHARACTER_IMAGES[key]) continue;
    if(typeof C9Load !== 'undefined'){   // v237: 경기 몫(4 · 로비 뒤) — 오프닝 · 로비 그림을 먼저 받는다 · 실패하면 같은 Image 로 다시 받는다
      const e=C9Load.entry(src, 4, false, 'game'); CHARACTER_IMAGES[key]=e.im;
      e.im.addEventListener('load', ()=>{ if(typeof POS_SPRITE!=='undefined') POS_SPRITE._ready=false; });
      continue;
    }
    const im=new Image();CHARACTER_IMAGES[key]=im;
    im.onload=()=>{if(typeof POS_SPRITE!=='undefined')POS_SPRITE._ready=false;};
    im.src=src;
  }
  // Legacy minigames/card previews use frame metadata, never the old atlas.
  SPRITES=CHARACTER_IMAGES['anchors/01_pitcher_anchor_8way.png'];
  SPRITES_RED=null; // Preserve the approved navy/ivory palette for both teams.
  /* v249 [사용자 지시] 상대팀은 빨강 — 같은 아틀라스의 빨강 판(bake_v8_pack.py red())을 함께 받는다. drawSprite 가 팀으로 고른다. */
  for(const [key,src] of Object.entries(CHARACTER_PACK.textures_red||{})){
    if(CHARACTER_IMAGES_RED[key]) continue;
    if(typeof C9Load !== 'undefined'){ CHARACTER_IMAGES_RED[key]=C9Load.entry(src, 4, false, 'game').im; continue; }
    const im=new Image(); CHARACTER_IMAGES_RED[key]=im; im.src=src;
  }
}
function bakeSprites(){setupSprites();}

/* v198: 액터·동작 → 클립 키. playAct 와 actorPackPose 가 **같은 규칙**을 쓴다.
   (예전엔 actorPackPose 안에만 있어 playAct 가 자기 동작의 길이를 알 수 없었고,
    그래서 8셀 송구를 400 ms 에 넣는 호출이 그대로 통과했다.) */
function actorKind(a, role){
  const id = a && (a._id || a.id);
  const r  = role || (a && a._role) || (id ? 'fielder' : 'plain');
  const fielder = (r==='fielder') && !!id;
  return {
    catcher: fielder && id==='catcher',
    pitcher: fielder && id==='pitcher',
    fielder,
    atBat: !fielder && !!(a && a._atBat) && !(a && a.run),
    runner: !fielder && !(a && a._atBat && !a.run)
  };
}
function actClipKey(a, kind, dirIdx, role){
  const k = actorKind(a, role);
  const dir = PACK_DIRECTIONS[PACK_DIR[(dirIdx|0)&7]];
  if(DOT9.on){ const q=DOT9.action(k, kind, dir); if(q) return q; }   // v267
  if(k.atBat && kind==='swing') return 'batter.swing_back.BODY_RIGHT_HEAD_UP';
  if(k.catcher && ['catch','field','block','slide','dive','charge'].includes(kind)) return 'catcher.catch_back.BACK';
  if(k.catcher && ['throw','relay'].includes(kind)) return 'catcher.throw_back.BACK';
  // v247: V8.5 는 야수 송구가 따로 있다(릴리스 350 ms). 투수의 투구만 pitcher.pitch
  if(k.fielder && ['throw','relay'].includes(kind) && CHARACTER_PACK.clips['fielder.throw.'+dir]) return 'fielder.throw.'+dir;
  if(k.fielder && ['pitch','throw','relay'].includes(kind)) return 'pitcher.pitch.'+dir;
  // 몸을 던지는 동작만 6셀 다이빙 클립을 쓴다. 평범한 포구는 서 있는 3셀 파생 클립.
  if(k.fielder && ['slide','dive'].includes(kind)) return 'fielder.sliding_catch.'+dir;
  if(k.fielder && ['catch','field','charge'].includes(kind))
    return PACK_TIMELINE['fielder.field.'+dir] ? 'fielder.field.'+dir : 'fielder.sliding_catch.'+dir;
  // v198: 주자 전용 슬라이드 원화가 승인 팩에 없다. 달리기 사이클의 '최대 스트라이드' 셀을
  //   붙잡은 채 실제로 미끄러져 들어가게 해, 제자리에 엎어지지 않고 슬라이딩으로 읽히게 한다.
  //   (맨손 계약 유지 — 글러브가 있는 fielder.sliding_catch 를 주자에게 쓰지 않는다.)
  if(k.runner && ['slide','dive'].includes(kind)) return 'runner.slide.'+dir;
  return null;
}
/* 배속에서도 지킬 셀당 절대 하한(약 2 렌더 프레임). MIN_CEL_MS 는 1배속 기준값이다. */
const HARD_CEL_MS = 34;
/* ══ v211 [영상검토 ⑧] "아웃된 이후의 송구는 더 빠르게 처리할 것" ═══════════════════
   ⚠ **v210 의 같은 지시는 실제로는 적용되지 않았다.** v210 은 마무리 송구에 {actMs:180} 을
     넘겼는데, 아래 `Math.max(requestedMs, tl.duration)` 때문에 actMs 는 **하한**이다 —
     요청 180 은 pitcher.pitch 클립 길이 870 ms 에 그대로 먹혔다. 게다가 throwFrom 은
     릴리스 지점(전체의 74.3%)까지 기다리므로 송구 한 번마다 **646 ms 의 와인드업**이
     선행한다. 공이 날아가는 시간은 0.04~0.4초인데 그 앞이 0.65초였다.
   [고침] 셀을 건너뛰지 않고 **클립 전체를 빠르게** 돌릴 수 있는 배율(k)을 연다.
     8셀 × 45% = 392 ms → 셀당 49 ms 로 HARD_CEL_MS(34) 위라 모든 셀이 그대로 보인다.
     드라마가 필요한 '아웃을 만드는 송구' 는 k=1 로 둔다 — 빠르게 할 곳은 죽은 공뿐이다. */
const DOT_CATCH_MS=440;
function actWallMs(key, requestedMs, k){
  const tl = PACK_TIMELINE[key];
  if(!tl) return Math.max(60, requestedMs/Math.max(1,gameSpeed));
  // 요청값은 '최소 요구'다. 모든 셀을 보여주는 데 필요한 시간보다 짧게는 재생하지 않는다.
  // v269: 일반 포구만 짧게. 원화의 시각표와 판정 시계는 v268 그대로 둔다.
  // 투구를 받는 포수의 비행시간 보정이 더 빠른 경우에는 그 속도를 유지한다.
  if(DOT9.on && /^(fielder\.(field|catch)|catcher\.catch_back)\./.test(key)){
    const catchMs=Math.min(DOT_CATCH_MS,tl.duration*(k||1));
    return Math.max(catchMs/Math.max(1,gameSpeed),tl.cels*HARD_CEL_MS);
  }
  const want = Math.max(requestedMs||0, tl.duration*(k||1));
  return Math.max(want/Math.max(1,gameSpeed), tl.cels*HARD_CEL_MS);
}
/* ══════════════════════════════════════════════════════════════════════════
   v199: 수비수 다이빙·슬라이딩은 **몸을 던져 미끄러진다**
   ══════════════════════════════════════════════════════════════════════════
   v198 까지 'dive'/'slide' 는 fielder.sliding_catch 클립을 **제자리에서** 돌렸다.
   그래서 공을 향해 몸을 던지는 게 아니라 서 있던 자리에 그냥 엎어져 보였다(사용자 보고).
   실제 다이빙 캐치는 바라보는 방향으로 2.5~3.5 m 를 미끄러진다.
   playAct 에서 클립이 sliding_catch 로 정해지면 같은 프레임에 전진 트윈을 건다.
   ⚠ 여기서 거는 트윈은 진행 중이던 접근 트윈을 대체한다(tweenTo 의 stopTweens 계약).
     그것이 의도다 — 마지막 접근 구간이 곧 다이빙이 된다. */
const DIVE_M = 2.9;                    // 몸을 던져 미끄러지는 거리
const DIVE_TRAVEL_FRAC = 0.62;         // 클립에서 'slide' 가 끝나는 지점(나머지는 일어나는 동작)
/* ══ v228 [사용자 지시 19차] "뜬공 다이빙 포구 이슈 해결할 것" (v227 d81) ═══════════════════════════════════════════════
   [실측] 다이빙·슬라이딩 뜬공 아웃은 **매번** 포구 순간 공과 야수가 3.7~4.8 m 떨어져 있었다(6분 자동 경기: 다이빙·슬라이딩 3/3, 보통 포구 0 m 3/3).
     holdBall 의 이음새가 그 거리를 0.1초에 끌어 붙여 '공이 혼자 날아와 꽂힌다'(play_feel F22 — v227 2차 게이트).
   [원인 넷] ① 런지가 공 도착이 아니라 **고정 440 ms** 에 시작했다(actAt) — 그 순간 tweenTo 의 stopTweens 가 달려가던 접근을 끊었다.
     ② 출발점을 '공에서 홈 쪽으로 2.4 m'(SLIDE_M — 주자 슬라이드 상수)로 잡았는데 외야수는 그쪽에서 오지 않는다(낙구점은 정위치보다 기껏 1 m 깊다).
     ③ 런지 방향이 공이 아니라 **바라보는 8방향**(DIRV[a.dir])이었다. ④ 런지 길이(2.9 m)와 출발 간격(2.4 m)도 달랐다.
     같은 원인이 땅볼·번트의 투수 슬라이딩에도 있었다(지연 0 → 달리기를 바로 끊고 엉뚱한 쪽으로 미끄러짐).
   [고침] 런지에 **겨냥점**(a._diveAim — 호출부가 공이 닿는 자리를 준다)이 있으면 그쪽으로 정확히 미끄러진다(길이 = 남은 거리, 상한 3.5 m — 위 설명의 2.5~3.5 m).
     겨냥점이 없으면 예전 그대로(바라보는 방향 2.9 m — 카드·검증 코드의 맨몸 playAct). 끝점 클램프도 그대로(겨냥점은 이미 같은 봉투 안이라 바뀌지 않는다).
     런지 트윈의 약속을 a._lungeP 에 남긴다 — 호출부가 '미끄러짐이 끝난 뒤 공을 쥔다'.
     playAct 의 모양(verify_v214 핀)은 그대로 두고 겨냥점은 actAtAim 이 재생 직전에 얹었다가 바로 걷는다(다른 런지에 새지 않는다). 검출기 verify/dive_catch_probe.py */
const DIVE_AIM_MAX_M = 3.5;
/* 런지(미끄러지는 구간)가 걸리는 **게임 ms**(배속 1 기준 — travelMs·hitFlightMs 와 같은 단위). 그 동작이 sliding_catch 가 아니면 0 */
function lungeGameMs(a, kind, reqMs){
  const key = actClipKey(a, kind, a ? (a.dir|0) : 0);
  if(!key || !key.startsWith('fielder.sliding_catch.')) return 0;
  return actWallMs(key, reqMs) * DIVE_TRAVEL_FRAC * Math.max(1, gameSpeed);
}
/* actAt 과 같되, 재생하는 그 순간에만 겨냥점을 얹는다(런지가 아니면 아무 일도 하지 않고 걷힌다) */
function actAtAim(a, kind, dur, delay, aim){
  setTimeout(()=>{ if(gameSkipped || inningSkip || !a) return; a._diveAim = aim || null; playAct(a, kind, dur); a._diveAim = null; },
             Math.max(0, (delay||0)/gameSpeed));
}
/* v228: 땅볼·번트의 슬라이딩 — 달려가다 공까지 **런지 길이만 남은 순간** 공을 향해 미끄러진다(예전: 지연 0 — 달리기를 바로 끊고 바라보는 쪽으로 2.9 m).
   달리기는 호출부의 runActor(fielder, tx, ty, {minMs:200}) 그대로(등속) — 그 경로의 (dm − L)/dm 지점에 닿는 시각이 곧 런지 시작이다.
   그 동작이 sliding_catch 가 아니면(포수의 'slide' 는 catch_back) false — 호출부가 예전 actAt 을 쓴다. */
function _groundLunge(f, kind, req, tx, ty){
  if(!f || !lungeGameMs(f, kind, req)) return false;
  const dm = metresBetween(f.x, f.y, tx, ty), L = Math.min(DIVE_M, dm);
  const runDur = travelMs(f.x, f.y, tx, ty, runMps(actorStat(f)), 200);
  f._lungeP = null;
  actAtAim(f, kind, req, dm > 0.001 ? runDur * Math.max(0, dm - L) / dm : 0, {x:tx, y:ty});
  return true;
}
function lungeIntoDive(a, key, durMs){
  if(!a || gameSkipped || inningSkip) return;
  const aim = a._diveAim; a._diveAim = null;
  let tx, ty;
  if(aim){
    const m = metresBetween(a.x, a.y, aim.x, aim.y), s = (m > DIVE_AIM_MAX_M) ? DIVE_AIM_MAX_M / m : 1;
    tx = a.x + (aim.x - a.x)*s; ty = a.y + (aim.y - a.y)*s;
  } else {
  const v = DIRV[(a.dir|0)&7];
  // 미터 → 논리단위(축척이 비등방이라 축별로 환산한다)
  const dx = v[0]*DIVE_M*FIELD_UX, dy = v[1]*DIVE_M*FIELD_UY;
  tx = a.x+dx; ty = a.y+dy;
  }
  /* v205: 다이빙 목적지도 **액터 기준**으로 클램프한다. 기본 마진(28)·여유 0 으로 두면
     파울선 쪽 다이빙에서 우익수가 통째로 화면 밖으로 나간다(실측 박스 x 1083..1174 / 화면 1080).
     이 경로가 빠져 있어서 moveActor 쪽만 고쳐서는 F7 이 안 없어졌다. */
  if(a.id==='lf'||a.id==='cf'||a.id==='rf'){
    const c=clampToField(tx,ty,ACTOR_CLAMP_MARGIN,ACTOR_DEG_INSET);
    tx=clampToIdleView(c.x); ty=c.y; }   // v207: 다이빙 목적지도 창 안으로
  a._slideT0 = performance.now();
  a._slideDur = durMs*DIVE_TRAVEL_FRAC;
  a.run = false;                       // 미끄러지는 중에는 달리기 사이클을 돌리지 않는다
  a._lungeP = tweenTo(a, {x:tx, y:ty}, durMs*DIVE_TRAVEL_FRAC*gameSpeed, easeOut);   // v228: 호출부가 끝을 기다린다
}
function playAct(a,kind,dur,k){
  if(!a)return;
  const dirIdx = a.dir|0;
  const key = actClipKey(a, kind, dirIdx);
  const wall = key?actWallMs(key,dur,k):Math.max(60,dur/gameSpeed);
  a.act={kind, t0:performance.now(), dur:wall, dir:dirIdx, key:key||null};
  if(key && key.startsWith('fielder.sliding_catch.') && (kind==='dive'||kind==='slide')) lungeIntoDive(a, key, wall);
}
function actAt(a,kind,dur,delay){
  // 일반 야수 포구를 미리 예약한 경우 접구 자세(원화 320 ms)가 오는 순간을 유지한다.
  if(DOT9.on && kind==='field' && delay>0)delay+=320*(1-DOT_CATCH_MS/680);
  setTimeout(()=>{if(!gameSkipped&&!inningSkip)playAct(a,kind,dur);},Math.max(0,(delay||0)/gameSpeed));}

// Compatibility aliases are used only by card/minigame code. Every entry comes
// from this pack. Missing specialist motions retain equipment-correct poses.
const SPRITE_FR={};
for(const [p,c] of Object.entries({p:'pitcher',f:'fielder',c:'catcher',b:'batter'})){
  SPRITE_FR[p+'_idle']=PACK_DIR.map(d=>packFrame(c+'_anchor.'+PACK_DIRECTIONS[d]+'.00'));
}
for(const p of ['p','f','b','c']){
  const c=p==='b'?'runner':'fielder';
  SPRITE_FR[p+'_run']=PACK_DIR.map(d=>packFrame(c+'_run.'+PACK_DIRECTIONS[d]+'.00'));
}
SPRITE_FR.c_run=SPRITE_FR.c_idle; // no catcher run clip: retain mask/pads/mitt
for(const p of ['p','f']){
  SPRITE_FR[p+'_throw']=CHARACTER_PACK.clips['pitcher.pitch.DOWN'].keys.slice(3).map(k=>packFrame(k.frame));
  for(const k of ['catch','field','relay'])SPRITE_FR[p+'_'+k]=SPRITE_FR[p+'_idle'];
  for(const k of ['dive','slide'])SPRITE_FR[p+'_'+k]=CHARACTER_PACK.clips['fielder.sliding_catch.RIGHT'].keys.map(k=>packFrame(k.frame));
}
for(const [k,clip] of Object.entries({c_catch:'catcher.catch_back.BACK',c_block:'catcher.catch_back.BACK',c_throw:'catcher.throw_back.BACK',b_swing:'batter.swing_back.BODY_RIGHT_HEAD_UP'}))SPRITE_FR[k]=CHARACTER_PACK.clips[clip].keys.map(k=>packFrame(k.frame));
// v198: 주자 슬라이드는 달리기 사이클의 최대 스트라이드 셀을 쓴다(서 있는 기준 자세 아님).
SPRITE_FR.b_slide=PACK_DIR.map(d=>packFrame('runner_run.'+PACK_DIRECTIONS[d]+'.02'));
SPRITE_FR.c_charge=SPRITE_FR.c_idle;SPRITE_FR.c_slide=SPRITE_FR.c_catch;
SPRITE_FR.b_stance=[packFrame('batter_swing_back.BODY_RIGHT_HEAD_UP.00')];

/* v198: 달리기 사이클은 '실제로 이동한 거리'로 돌린다.
   6셀 = 2보, 보폭 약 2.05 m → 한 사이클 4.1 m.
   예전엔 시계(now-_runEpoch)로만 돌려서, 주자가 한 베이스(27.4 m)를 230~360 ms 에
   통과할 때 다리는 3~4셀밖에 못 돌았다 — 그래서 "달리기 모션 없이 미끄러져" 보였다.
   거리로 돌리면 배속을 올려도, 이동 속도를 바꿔도 발이 지면과 항상 맞는다. */
/* v209: 4.1 → 4.3 → 4.7. 4.3 에서 재 보니 p90 22.8 화면 m/s = 5.30 사이클/s 로
   상한(4.90)을 여전히 8% 넘었다(최고 24.8 = 5.77/s, 18% 초과).
   4.7 에서도 최고 25.6 화면 m/s = 5.96 사이클/s 로 피크가 22% 초과였다.
   5.0 이면 피크 5.12/s(4% 초과), p90 4.34/s, 중앙 3.98/s — **상한에 걸리는 구간이 사실상 없다.**
   ⚠ 상한 아래에서는 사이클이 이동 거리로 돌기 때문에 발이 항상 지면과 맞는다.
     '미끄러짐'은 상한에 **걸릴 때만** 생긴다 — 그러니 피크를 상한 안에 넣는 것이 곧 해결이다.
   한 걸음 2.5 m — 전력질주 보폭 그대로다. */
const RUN_CYCLE_M = 5.0;
/* 다리 사이클의 최소 셀 유지 시간. 이보다 빨리 돌면 다리가 잔상으로 뭉개진다.
   v209: 6셀 × 40 ms = 240 ms 는 초당 4.17 사이클 = 화면 17.1 m/s 가 상한이었다.
   실측(v208) 주자 최고 속도는 29.9 화면 m/s — 즉 전력질주 구간에서 다리가
   상한에 걸려 '미끄러지는' 상태였다. 렌더러의 하드 하한(6×HARD_CEL_MS=204 ms,
   초당 4.90 사이클)까지 열어 전력질주에서도 발이 지면과 맞게 한다. */
const RUN_CYCLE_MIN_MS = 6*HARD_CEL_MS;
/* v200: '이동 중'은 플래그가 아니라 **실제 변위**로 판정한다.
   [왜] a.run 은 연출 코드가 손으로 켜고 끄는 값이라, 트윈은 아직 액터를 옮기고 있는데
     플래그만 꺼진 구간이 생긴다. 그 구간에서 선수는 **서 있는 자세로 미끄러진다**
     (실측: 타자가 볼넷 출루 중 runner.anchor 로 7.6 m/s 이동, 1루수 8.7 m/s, 우익수 14.8 m/s).
   [계약] 화면에서 움직이면 반드시 이동 모션이 재생된다. 이 판정은 그리기 직전의
     실제 좌표 변화에서 나오므로 연출 코드가 무엇을 하든 어긋날 수 없다.
   MOVING_HOLD_MS 동안 관성을 주어 프레임 단위 떨림으로 클립이 깜빡이지 않게 한다. */
/* v201: 0.035 m/프레임(≈화면 2.1 m/s ≈ 실제 5.5 m/s)는 너무 높았다.
   그 아래에서는 조깅하는 속도로 움직여도 서 있는 자세로 그려졌다.
   ⚠ 검증기 play_feel.py 의 RUN_IDLE_M(0.02) 보다는 커야 한다. 작으면 '달리기
     모션인데 사실상 제자리'(F3) 와 서로 모순된다. */
const MOVING_EPS_M = 0.022;      // 프레임당 이 이상 움직이면 이동 중(≈2 m/s @60fps)
/* v201: 서 있는 자세로 움직여도 어색하지 않은 한계(화면 m/s).
   사람 걷는 속도 근처. 검증기 play_feel.py 의 STAND_MAX_MPS 와 쌍이다. */
const STAND_MAX_MPS = 1.5;
const MOVING_HOLD_MS = 120;      // 멈춘 뒤에도 이 시간까지는 이동 중으로 본다
function advanceRunPhase(a, now){
  if(a._runPx==null || a._runPy==null){ a._runPx=a.x; a._runPy=a.y; a._runM=a._runM||0; return; }
  const d=fieldMetres(a.x-a._runPx, a.y-a._runPy);
  a._runPx=a.x; a._runPy=a.y;
  // 순간이동(좌표 강제 대입·임시주자 재사용)은 사이클에도 이동 판정에도 넣지 않는다.
  /* v202: a.run 이 **켜지는 순간**을 이동 시작으로 본다.
     자세 판정에서 a.run 플래그를 빼면(아래 참조) 출발 첫 프레임이 서 있는 자세로 샌다.
     플래그의 상승 에지만 이동 근거로 쓰고, 그 뒤는 실제 좌표 변화가 이어받는다. */
  if(a.run && !a._runPrev) a._moveT = now;
  a._runPrev = !!a.run;
  if(d>0 && d<3){
    a._runM=(a._runM||0)+d;
    if(d>=MOVING_EPS_M) a._moveT=now;
  }
  /* v201: 화면 이동 속도(m/s)와 '빠르게 움직이는 중' 판정.
     자세 선택이 '움직이는가'뿐 아니라 '얼마나 빨리'까지 보게 한다.
     좌표 변화에서 직접 나오므로 연출 코드가 플래그를 깜빡해도 어긋나지 않는다.

     ⚠ 평활화(EMA)도, 긴 감기(decay)도 쓰지 않는다. 둘 다 한 번씩 실패했다.
       ⓐ EMA 는 움직이기 시작한 첫 프레임을 느리게 보고해(실제 6.7 → 2.68)
         정확히 그 구간에서 서 있는 자세로 미끄러졌다.
       ⓑ 올라갈 땐 즉시·내려올 땐 천천히(×0.85)는 멈춘 뒤에도 달리기 사이클을
         끌고 가 '달리는데 제자리'(F3) 를 14건 만들었다.
     → _moving 과 **똑같은 모양**으로 둔다: 임계를 넘긴 순간 바로 켜지고,
       MOVING_HOLD_MS 동안만 유지된다. 꺼지는 시점이 _moving 과 같으므로
       달리기 사이클의 꼬리가 이전보다 길어지지 않는다. */
  const dtMs = (a._runPt!=null) ? (now-a._runPt) : 0; a._runPt=now;
  let inst = (dtMs>0 && d<3) ? d/(dtMs/1000) : 0;
  // 좌표 강제 대입(슬롯 재사용·리셋)은 속도가 아니다. 사람이 낼 수 없는 값은 버린다.
  if(inst>25) inst = 0;
  a._mps = inst;
  if(inst > STAND_MAX_MPS) a._fastT = now;
  a._fast = !!(a._fastT && (now-a._fastT)<=MOVING_HOLD_MS);
  a._moving = !!(a._moveT && (now-a._moveT)<=MOVING_HOLD_MS);
  if(!a.run && !a._moving) a._runT0=null;   // 정지하면 사이클 시간 기준을 초기화한다
  if(!a._atBat) a._idleT0=null;             // v212: 타석을 벗어나면 아이들 위상 초기화
}
function actorPackPose(a,role,now=performance.now()){
  const catcher=role==='fielder'&&(a._id||a.id)==='catcher';
  const pitcher=role==='fielder'&&(a._id||a.id)==='pitcher';
  /* ⚠ v201: 이동 상태를 **먼저** 갱신한다. 이 호출이 아래에 있으면
     atBat · fastMove 가 직전 프레임 값으로 자세를 고르게 되어,
     움직이기 시작한 첫 프레임은 서 있는 자세로 그려진다. */
  advanceRunPhase(a, now);
  if(a._mgPose){ const p=a._mgPose, f=packFrame(p.id); if(f) return {frame:f,id:p.id,clip:p.clip,phase:null}; }   // v266 미니게임 연출(src/06-v266-minigames.js)
  /* v201: ⚠ `!a.run` 만 보면 v200 이전의 결함이 여기에 남는다.
     a.run 은 연출 코드가 손으로 켜고 끄는 플래그라, 트윈은 아직 타자를
     옮기는데 플래그만 꺼진 구간이 생긴다. 그 동안 타격 자세로 미끄러졌다. */
  if(DOT9.on && a===SC.batter && role!=='fielder'){ const q=DOT9.follow(a, now); if(q) return q; }   // v267: 치고 나서 팔로스루를 잠깐 더 보여 준 뒤 뛴다 — 맞는 순간 방망이가 사라지지 않게
  if(DOT9.on && a===SC.fielders.pitcher && role==='fielder' && !a._moving){ const q=DOT9.settle(a, now); if(q) return q; }   // v267: 연달아 던질 때 발을 모으는 그림을 짧게 잇는다
  const atBat=role!=='fielder'&&a._atBat&&!a.run&&!a._moving;
  const runner=role!=='fielder'&&!atBat;
  /* v201: 서 있는 자세로 허용되는 최대 화면 속도를 넘어선 상태.
     걸음 원화가 없으므로 걷는 속도까지는 정지 자세가 최선이고,
     그보다 빠르면 반드시 달리기 사이클로 넘긴다. */
  const fastMove=!!a._fast;
  let dir=PACK_DIRECTIONS[PACK_DIR[(a.dir|0)&7]], key, elapsed=0, loop=false;
  let act=a.act;
  if(act&&now-act.t0>=act.dur){ a._dotTail=DOT9.on&&act.key?{key:act.key,t0:act.t0+act.dur}:null; a.act=null;act=null; }
  else if(act) a._dotTail=null;
  if(act){
    const t=Math.max(0,Math.min(1,(now-act.t0)/act.dur));
    // 동작 시작 시점에 확정한 클립을 그대로 쓴다(playAct 와 길이 계약이 어긋나지 않게).
    key = act.key || actClipKey(a, act.kind, act.dir, role);
    if(key && !PACK_TIMELINE[key]) key=null;
    /* v200: **제자리 동작은 이동을 이기지 못한다.**
       포구 동작이 도착 전에 예약되면(actAt 의 고정 지연) 선수가 포구 자세인 채로
       공 쪽으로 끌려간다(실측: 유격수가 fielder.field 자세로 17.6 m/s 이동).
       몸을 던지는 동작(sliding_catch)은 이동이 연출의 일부이므로 예외다. */
    if(key && a._moving && !/\.(run|slide|sliding_catch)\./.test(key)) key=null;
    if(key) elapsed = t*PACK_TIMELINE[key].duration;
  }
  /* v267: 새 도트는 동작이 끝나도 곧바로 기준 자세로 튀지 않고, 제자리로 돌아오는 나머지 그림을 마저 보여 준다(움직이기 시작하면 바로 끊는다). */
  if(!key && a._dotTail){
    const q=!a._moving&&!fastMove&&!a.run ? DOT9.tail(a._dotTail.key, (now-a._dotTail.t0)*Math.max(1,gameSpeed)) : null;
    if(q) return q;
    a._dotTail=null; a._idleT0=null;
  }
  if(!key){
    /* v198: 타석에 '들어서는' 동안은 배트를 든 8방향 기준 자세를 쓴다.
       이 클립이 v197 에서는 어느 경로에서도 선택되지 않아 batter_anchor 8장이
       경기 화면에서 통째로 사장돼 있었다(정적 도달성 분석 결과). */
    /* v201: 타석 입장은 걷는 속도까지만 정지 자세로 그릴 수 있다.
       출루하는 순간에 _walkUp 을 끄지 않고 달려가는 경로가 있어
       타자가 서 있는 자세로 6.7 m/s 로 미끄러졌다(v201 실측).
       호출부를 다 찾는 대신 **속도가 직접 자세를 거부하게** 한다. */
    if(a._walkUp && role!=='fielder' && !fastMove) key='batter.anchor.'+dir;
    else if(atBat){
      /* v212: 타석 대기는 정지 화상이 아니라 **약한 아이들링**이다.
         원화가 없으면(파생 실패) 종전의 1셀 ready 로 조용히 되돌아간다. */
      const _idle='batter.idle.BODY_RIGHT_HEAD_UP';
      if(PACK_TIMELINE[_idle]){
        key=_idle; loop=true;
        if(a._idleT0==null) a._idleT0=now;
        elapsed=(now-a._idleT0)*Math.max(1,gameSpeed);   // 배속에서는 아이들도 함께 빨라진다
      } else key='batter.ready.BODY_RIGHT_HEAD_UP';
    }
    /* ⚠ v202: 여기에 `a.run` 을 다시 넣지 말 것.
       a.run 은 연출 코드가 손으로 끄는 플래그라, 주자가 베이스에 **도착해 멈춘 뒤에도**
       켜져 있는 구간이 있다. 그 동안 달리기 사이클이 제자리에서 돈다
       (play_feel F3 실측: batter 가 runner.run.UP-RIGHT 자세로 정지).
       출발 첫 프레임은 advanceRunPhase 가 a.run 의 상승 에지를 이동으로 쳐서 메운다. */
    else if((a._moving||fastMove)&&(!catcher||DOT9.on)){   // v267: 새 도트에는 포수 달리기가 있다
      key=(runner?'runner':catcher?'catcher':'fielder')+'.run.'+dir;loop=true;
      const cyc=PACK_TIMELINE[key].duration;
      elapsed=((a._runM||0)/(DOT9.on?DOT9.stride(catcher):RUN_CYCLE_M))*cyc;
      /* 아주 빠른 구간(연출상 순간 가속)에서 다리가 뭉개지지 않도록 사이클 속도에 상한을 둔다.
         걸린 시간보다 사이클이 더 빨리 돌지 않게 실제 경과 시간으로 한 번 더 조인다. */
      if(a._runT0==null) a._runT0=now;
      const byTime=((now-a._runT0)/Math.max(1,RUN_CYCLE_MIN_MS/Math.max(1,gameSpeed)))*cyc;
      elapsed=Math.min(elapsed, byTime);
    }else{
      key=(runner?'runner':catcher?'catcher':pitcher?'pitcher':'fielder')+'.anchor.'+dir;
      if(DOT9.on){ const q=DOT9.stance(a, key, dir, now); key=q.key; elapsed=q.t; loop=true; }   // v267: 서 있는 동안 잔잔한 숨쉬기
    }
  }
  return packClipFrame(key,elapsed,loop);
}

/* v198: 슬라이딩 흙먼지. 주자 전용 슬라이드 원화가 없으므로,
   '진행 방향 뒤로 깔리는 먼지 + 실제 전진'이 슬라이딩을 읽게 하는 주 수단이다. */
function drawSlideDust(a){
  const t0=a._slideT0, dur=a._slideDur||RUNNER_SLIDE_MS;
  if(!t0) return;
  const k=(performance.now()-t0)/dur;
  if(k<0||k>1){ if(k>1){a._slideT0=null;} return; }
  const v=DIRV[(a.dir|0)&7];
  const px=TX(a.x), py=TY(a.y);
  ctx.save();
  // 뒤로 길게 깔리는 흙자국 + 피어오르는 먼지. 이것이 없으면 위에서 본 화면에서는
  // '미끄러지는 중'과 '서 있는 중'이 구분되지 않는다.
  for(let i=0;i<6;i++){
    const back=(i+1)*5.4*vS*(0.6+k*1.1);
    const r=(4.2+i*2.1)*vS*(0.55+k*0.8);
    /* 흙 위에서 흙색 먼지는 보이지 않는다(공터·내야는 바탕이 갈색이다).
       실제 흙먼지처럼 바탕보다 **밝게** 띄워야 슬라이딩이 읽힌다. */
    ctx.globalAlpha=Math.max(0,(1-k*0.7)*(0.62-i*0.075));
    ctx.fillStyle=i<2?'#efe6cf':'#fbf6e9';
    ctx.beginPath();
    ctx.ellipse(px-v[0]*back, py-v[1]*back*0.55, r, r*0.44, 0, 0, 7);
    ctx.fill();
  }
  ctx.restore();
  ctx.globalAlpha=1;
}
// Player-only sampler. Keep the original rect, foot pivot and continuous camera.
// Do not round world coordinates or change the animation/event clock.
const c9DrawPlayerCell = (() => {
  const tiles = new Map();
  const cap = 48; // v250: 두 팀 몫 — 최대 12 MiB RGBA, 필요할 때만
  let c9TileSeq = 0;
  let disabled = false;
  function tileFor(img, fr, factor) {
    // v250: 같은 셀이라도 팀 텍스처(파랑/빨강 — v249)가 다르면 다른 캐시 — 안 그러면 두 팀이 번갈아 매 프레임 다시 만든다
    const id = img.__c9tid || (img.__c9tid = ++c9TileSeq);
    const key = id + "|" + fr.x + "|" + fr.y + "|" + factor;
    let rec = tiles.get(key);
    if (rec) {
      tiles.delete(key);
      if (rec.img === img) {
        tiles.set(key, rec);
        return rec.tile;
      }
    } else if (tiles.size >= cap) {
      const oldest = tiles.keys().next().value;
      rec = tiles.get(oldest);
      tiles.delete(oldest);
    }
    const tile = rec ? rec.tile : document.createElement("canvas");
    const size = 128 * factor;
    if (tile.width !== size || tile.height !== size) tile.width = tile.height = size;
    const c = tile.getContext("2d");
    if (!c || c.isContextLost?.()) return null;
    c.imageSmoothingEnabled = false;
    c.clearRect(0,0,size,size);
    c.drawImage(img,fr.x,fr.y,128,128,0,0,size,size);
    tiles.set(key, {img, tile});
    return tile;
  }
  return function paint(ctx, img, fr, dx, dy, g, zoom) {
    const k = g * zoom, w = 128 * g;
    // v269 · DOT9의 한 칸은 원화 그대로 찍고, 카메라가 움직일 때 물리 픽셀에 맞춘다.
    if (fr && fr.dot) {
      ctx.save();
      try {
        ctx.imageSmoothingEnabled = false;
        const m = ctx.getTransform && ctx.getTransform();
        if (m && !m.b && !m.c && m.a && m.d) {
          dx = (Math.round(m.a * dx + m.e) - m.e) / m.a;
          dy = (Math.round(m.d * dy + m.f) - m.f) / m.d;
        }
        ctx.drawImage(img, fr.x, fr.y, 128, 128, dx, dy, w, w);
      } finally { ctx.restore(); }
      return;
    }
    // Isolate minified cells before using area filtering. At larger scales,
    // double original pixels exactly, then blend only across pixel boundaries.
    const factor = k >= 1.5 ? 2 : k < 0.75 ? 1 : 0;
    let tile = null;
    if (factor && !disabled) {
      try { tile = tileFor(img, fr, factor); }
      catch (_) { disabled = true; tiles.clear(); }
    }
    ctx.save();
    try {
      ctx.imageSmoothingEnabled = true;
      ctx.imageSmoothingQuality = k < 0.75 && tile ? "medium" : "low";
      if (tile) ctx.drawImage(tile,dx,dy,w,w);
      else ctx.drawImage(img,fr.x,fr.y,128,128,dx,dy,w,w);
    } finally { ctx.restore(); }
  };
})();
function drawSprite(a,role){
  if(!a.vis)return;
  const pose=Try6.pose(a,role,actorPackPose(a,role));if(!pose)return;
  const fr=pose.frame, dot=!!(fr&&fr.dot);   // v267: 새 도트 — 팀 색 · 얼굴 · 의상 · 장비를 한 번에 합친 칸
  let im=dot?DOT9.cell(a,role,pose):packTexture(fr);
  if(!dot){ const r=fr&&actorIsRival(a,role)&&CHARACTER_IMAGES_RED[fr.texture]; if(r&&r.complete&&r.naturalWidth) im=r; }   // v249: 상대팀 빨강
  if(!dot&&fr&&typeof C9Wear!=='undefined'&&!actorIsRival(a,role)&&!Try6.full(a,role,fr)){ const w=C9Wear.tex(fr.texture); if(w) im=w; }   // v255: 아군 인게임 의상(src/05-v255c-wear.js)
  if(!im?.complete||!im.naturalWidth)return;
  if(a._slideT0) drawSlideDust(a);
  /* The approved swing was drawn with a smaller head than the neutral sheets.
     One constant per clip family keeps its character height consistent; never
     rescale individual frames or move the right-foot pivot during the swing.
     v198: 1.25 → BATTER_BODY_SCALE. 타석 자세의 원화 몸높이는 70 px 로 서 있는
     주자(89 px)보다 낮아, 같은 배율에서는 타자만 작아 보였다(사용자 보고).
     클립 **전체**에 같은 상수를 적용하는 계약은 그대로다. */
  const targetScale=clipBodyScale(pose.clip);
  // v200: 배율 급변 방지 — 목표가 바뀌면 BODY_SCALE_BLEND_MS 동안 이어 붙인다.
  const _now=performance.now();
  /* ══ v203: 안 보이다가 다시 나타난 액터는 **이어 붙이지 않는다** ═══════════════
     블렌딩은 '같은 사람이 계속 보이는 중' 의 전환을 매끄럽게 하려는 것이다.
     그런데 타자 액터는 타석마다 숨겼다가(vis=false) 다시 쓴다. 그 사이 배율 상태
     (_bsShown)가 **주자였을 때의 1.00 으로 남아 있어**, 타석에 다시 나타나면
     1.00 에서 1.27 로 150 ms 동안 부풀었다 — 선수가 제자리에 선 채 27% 커진다
     (v203 실측: 0.2340 → 0.2972). 사용자가 말한 "일시적으로 선수 크기가 커짐".
     이어 붙일 과거가 없으면 목표 배율로 **즉시** 맞춘다. */
  /* ⚠ v209 [중대] 계열이 바뀌면 **원화 자체가 바뀐다.** 승수(1.27/0.96/1.00)는 그 원화 크기 차를
     *보정하려고* 다르게 주는 값이므로, 새 원화에 옛 승수를 얹으면 크기가 맞지 않는다.
     실측: 타자가 타석에 발을 붙이는 프레임(batter.anchor→batter.ready)에서
       그려진 높이 126 px → **97 px(−23%)** → 140 ms 에 걸쳐 129 px 로 복귀.
     v200 이 블렌딩을 넣은 근거("한 프레임에 −29%")는 **승수**를 잰 것이고, 그려진 크기는
     원래 일정했다 — 즉 블렌딩이 없애려던 팝을 블렌딩이 만들고 있었다.
     → 계열이 바뀌면 v203 의 '다시 나타난 액터' 처리와 똑같이 **즉시 목표 배율로 맞춘다.**
       블렌딩은 같은 원화 안에서 목표가 바뀔 때만 의미가 있다. */
  const _bsFam = pose.clip.split('.').slice(0,2).join('.');
  if(_now - (a._bsSeen||0) > BODY_SCALE_BLEND_MS || a._bsFam !== _bsFam){
    a._bsShown=targetScale; a._bsFrom=targetScale; a._bsTarget=targetScale; a._bsT0=null;
  }
  a._bsFam=_bsFam; a._bsSeen=_now;
  if(a._bsTarget!==targetScale){
    a._bsFrom=(a._bsShown!=null)?a._bsShown:targetScale;
    a._bsTarget=targetScale; a._bsT0=_now;
  }
  let bodyScale=targetScale;
  if(a._bsT0!=null){
    const k=Math.min(1,(_now-a._bsT0)/BODY_SCALE_BLEND_MS);
    bodyScale=a._bsFrom+(targetScale-a._bsFrom)*k;
    if(k>=1) a._bsT0=null;
  }
  a._bsShown=bodyScale;
  const g=vS*SPR_K*BG_SPR_K*bodyScale*(fr.scale||1),lift=(a.z||0)*vS;   // v247: 프레임 배율(V8.5 = 92/116)
  const dx=TX(a.x)-(fr.pivot[0]+clipRegX(pose.clip))*g,dy=TY(a.y)-fr.pivot[1]*g-lift;
  a._fw=128;a._fh=fr.pivot[1]-fr.ink[1];a._labelDy=-(a._fh*g)-Math.max(4,4*vS);
  a._packFrame=pose.id;a._packClip=pose.clip;
  const cardCell=dot?null:c9CardCell(im,fr,pose,a,role);   // v252: 카드 얼굴(23-v252-faces.js)
  const trialCell=dot?null:Try6.cell(im,fr,cardCell,a,role);
  const _mgT=a._mgTilt; if(_mgT){ const fx=TX(a.x),fy=TY(a.y)-lift; ctx.save(); ctx.translate(fx,fy); ctx.rotate(_mgT); ctx.translate(-fx,-fy); }   // v266 미니게임: 발 기준 기울기
  const artY=im.__hunterY?dy+im.__hunterY*g:dy;
  if(im.__hunter269)Hunter269.draw(ctx,a,pose,dx,artY,g,_now,true);
  c9DrawPlayerCell(ctx,trialCell?.image??cardCell?.image??im,trialCell?.frame??cardCell?.frame??fr,dx,artY,g,_lblView?.z || 1);
  if(im.__hunter269)Hunter269.draw(ctx,a,pose,dx,artY,g,_now,false);
  if(trialCell?.glow) Try6.drawEffect(ctx,trialCell.glow,dx,dy,g);
  if(_mgT) ctx.restore();
  // Diagnostic bounds are computed in the actual canvas transform for QA.
  if(window.__characterDiag){
    const tr=ctx.getTransform(),b=fr.ink;
    const lo=new DOMPoint(dx+b[0]*g,dy+b[1]*g).matrixTransform(tr);
    const hi=new DOMPoint(dx+b[2]*g,dy+b[3]*g).matrixTransform(tr);
    (window.__characterRects||(window.__characterRects=[])).push({
      id:a._id||a.id||(a._atBat?'batter':'runner'),
      slot:a._slot||a._id||a.id||'?',      // 프레임 간 동일 인물 추적용 고정 키
      scale:+(SPR_K*BG_SPR_K*bodyScale).toFixed(5),   // 표시 배율(원화 크기 차를 보정하는 값 — 이것만 보면 안 된다)
      /* v209: 원화의 **머리~발 높이**(pivot.y − ink.top). `fh × scale` 이 곧 화면에 그려지는
         사람 키이며, 달리기 사이클에도 91~93 으로 거의 흔들리지 않는다.
         잉크 박스는 배트·뻗은 다리를 포함해 포즈마다 크게 변하므로 크기 판정에 쓸 수 없다. */
      fh: fr.pivot[1]-fr.ink[1],
      /* v211: 원화 안에서 몸이 pivot 대비 어디에 있는가(프레임 픽셀). 카메라·배율과 무관하므로
         '좌표는 그대로인데 그려진 몸이 튀는' 시트 등록 오차를 이것 하나로 잡을 수 있다. */
      ix: +(((fr.ink[0]+fr.ink[2])/2) - fr.pivot[0] + clipRegX(pose.clip)).toFixed(2),
      /* v201: `moving` 은 이름과 달리 a.run **플래그**라 진단에 쓸모가 없었다.
         좌표에서 끈어낸 값과 속도를 함께 내보낸다. */
      moving:!!a.run, moved:!!a._moving, mps:+((a._mps||0).toFixed(2)), walkUp:!!a._walkUp,
      lead:!!a._lead,                      // v209: 리드오프/귀루 중(연출이 의도한 이동)
      name:a.name||'',
      frame:pose.id,clip:pose.clip,L:lo.x,T:lo.y,R:hi.x,B:hi.y});
  }
}


// ════════════ 필드 렌더링 (정적 → fieldBuf 1회 베이크) ════════════
const D2R = Math.PI/180;
const fpt = (deg,r)=>({ x:PLATE.x + r*Math.cos(deg*D2R), y:PLATE.y + r*Math.sin(deg*D2R) });
function fenceR(deg){
  if(STADIUM_KEY==='empty')return emptyFieldFenceRadius(deg);
  const t=(Math.max(-135,Math.min(-45,deg))+135)/90;
  return FENCE_RP + (FENCE_RC-FENCE_RP)*Math.sin(t*Math.PI);
}
const fencePt = deg => fpt(deg, fenceR(deg));

// 외야 클램프: (x,y)가 펜스 바깥이면 펜스 안쪽 마진 위치로 끌어당김.
// 외야 방위(-135°~-45°)에 한해 펜스 반경 클램프 적용.
// 그 외 방위는 PLATE 기준 최소 반경(내야 경계)보다 가까워지지 않도록 클램프.
/* ══ v215 [사용자 지시] clampToField 의 방위창을 **그 구장의 실제 파울선**에서 얻는다 ══
   [무엇이 문제였나] −135°/−45° 는 **어느 구장도 아닌 표준 다이아몬드의 근사치**다.
     BASEPT 에서 역산한 실제 1루 파울선은 공터 −28.5° · 표준 −42.5° · 돔 −50.5° 다.
     그 결과 **베이스 자체가 클램프 밖**이라 1·3루 근처를 노린 좌표가 밀린다 —
     공터 **9.36 m** · 표준 1.24 m · 돔 4.34 m (기하가 좌우 대칭이라 양쪽 같다).
     공터는 가격 0 = 기본 구장이다.
   [왜 ±FOUL_OUT_DEG 까지 여는가] 실제 파울선만 쓰면 **돔(−50.5°)은 지금(−45°)보다 좁아져**
     지금 통과하던 좌표가 새로 잘린다. 파울선 바깥 FOUL_OUT_DEG 까지 열면
     공터 [−164.5,−15.5] · 표준 [−150.5,−29.5] · 돔 [−142.5,−37.5] 로
     **세 구장 모두 [−135,−45] 의 상위집합** 이 되어 새로 잘리는 좌표가 0 이다.
   ⚠ 같은 방위창이 moveActor 의 isOutfield0(아래)에도 하드코딩되어 있다. 둘은 같이 움직여야 한다.
   ⚠ fenceR 는 파울선 쪽에 **가장 큰** 반경(FENCE_RP)을 준다 — 각도만 열면 공이 파울선에서
     16.6~20.2 m(더그아웃·관중석 위)까지 나간다. 그래서 깊이도 함께 묶는다(fairWindow 참조). */
const FOUL_DEPTH_M = 6.0;         // 파울선에서 이 이상은 더그아웃·관중석이다
function fairWindow(){
  const d1 = foulLineDeg(1), d3 = foulLineDeg(3);
  return { lo: Math.min(d1, d3) - FOUL_OUT_DEG, hi: Math.max(d1, d3) + FOUL_OUT_DEG,
           f1: Math.max(d1, d3), f3: Math.min(d1, d3) };
}
/* 파울 지역으로 나간 좌표를 **파울선에서 FOUL_DEPTH_M 안쪽**으로 되민다. */
function capFoulDepth(x, y){
  const w = fairWindow();
  const deg = Math.atan2(y - PLATE.y, x - PLATE.x) * 180/Math.PI;
  const over = (deg > w.f1) ? (deg - w.f1) : (deg < w.f3 ? (w.f3 - deg) : 0);
  if(over <= 0) return {x, y};
  const r = Math.hypot(x - PLATE.x, y - PLATE.y);
  const depth = r * Math.sin(over*Math.PI/180) / ((FIELD_UX + FIELD_UY) * 0.5);   // 근사 미터
  if(depth <= FOUL_DEPTH_M) return {x, y};
  const k = Math.asin(Math.min(1, FOUL_DEPTH_M * ((FIELD_UX + FIELD_UY)*0.5) / Math.max(1, r))) * 180/Math.PI;
  const nd = (deg > w.f1) ? (w.f1 + k) : (w.f3 - k);
  const rad = nd*Math.PI/180;
  return { x: PLATE.x + Math.cos(rad)*r, y: PLATE.y + Math.sin(rad)*r };
}
function clampToField(x, y, margin, degInset){
  if(STADIUM_KEY==='empty')return emptyFieldClamp(x,y,margin);
  margin = (margin==null) ? 28 : margin;  // 스프라이트 머리(~22) 솟음 고려
  /* v205: 방위 여유. 파울라인 바로 위(-135°/-45°)는 **기본 시점의 좌우 끝**이라,
     거기까지 쫓아간 외야수는 스프라이트가 화면 밖으로 삐져나온다
     (실측: 좌익수 박스 x −42..47, 우익수 1003..1109 / 화면 폭 1080).
     공 낙구점은 파울라인까지 가도 되지만 **사람은 화면 안에 있어야** 하므로,
     액터 경로에서만 방위를 몇 도 안쪽으로 당긴다. */
  const inset = degInset || 0;
  const dx = x - PLATE.x, dy = y - PLATE.y;
  const r = Math.hypot(dx, dy);
  if(r < 1) return {x, y};
  const deg = Math.atan2(dy, dx) * 180/Math.PI;
  // 파울라인 바깥(deg < -135 or deg > -45)은 가장 가까운 경계각으로 투영
  const _w = fairWindow();
  const clampedDeg = Math.max(_w.lo+inset, Math.min(_w.hi-inset, deg));
  const maxR = fenceR(clampedDeg) - margin;
  if(deg >= _w.lo+inset && deg <= _w.hi-inset){
    // 외야 유효 방위: 반경만 클램프
    if(r > maxR){
      const s = maxR / r;
      return capFoulDepth(PLATE.x + dx*s, PLATE.y + dy*s);
    }
    const minR = 60;
    if(r < minR){
      const s = minR / r;
      return capFoulDepth(PLATE.x + dx*s, PLATE.y + dy*s);
    }
  } else {
    // 비유효 방위: 경계각 방향으로 꺾은 뒤 반경 클램프
    const bdRad = clampedDeg * Math.PI/180;
    const cr = Math.min(r, maxR);
    return { x: PLATE.x + Math.cos(bdRad)*cr, y: PLATE.y + Math.sin(bdRad)*cr };
  }
  return capFoulDepth(x, y);
}

/* ══ v215 [사용자 지시 ②] "악송구 시 그라운드 라인 바깥으로 빠져서 수비수가 주우러 가도 됨"
   [무엇이 막고 있었나] 위 clampToField 는 유효 방위를 **−135°~−45° 로 못 박는다.** 벗어난
     좌표는 버려지지 않고 **경계각 위로 투영**된다 — 파울 지역 좌표가 소리 없이 페어 지역이 된다.
   [게다가 그 각도는 어느 구장과도 맞지 않는다] BASEPT[1] 에서 역산한 실제 1루 파울선은
     공터 −28.5° · 표준 −42.5° · 돔 −50.5° 다. 그래서 공터에서는 1루 베이스 자체가
     클램프 밖이고, 1루 근처를 노린 좌표가 9.4 m 씩 밀린다(이번 지시와 별개의 기존 결함).
   [여기서는] **그 구장의 실제 파울선**을 기준으로 바깥 FOUL_OUT_DEG 만큼을 열어 준다.
   ⚠ 무제한으로 열면 더그아웃·관중석 위에 공이 놓인다. 각도와 반경을 둘 다 묶는다.
   ⚠ clampToField 는 그대로 둔다 — 액터 경로·타구 낙구점이 전부 그것을 쓰고,
     verify_v214 가 `clampToField(_o.x, _o.y, 24)` 를 통째로 pin 하고 있다. */
const FOUL_OUT_DEG = 13;          // 파울선 바깥으로 허용할 각도
const OUTFIELD_IDS = { lf:1, cf:1, rf:1 };   // v215 [⑥]: 외야수 판정 한 자리
function foulLineDeg(baseIdx){
  const b = BASEPT[baseIdx];
  return Math.atan2(b.y - PLATE.y, b.x - PLATE.x) * 180/Math.PI;
}
function clampToPlayable(x, y, margin){
  /* v215: clampToField 가 이미 그 구장의 실제 파울선 ±FOUL_OUT_DEG 를 쓰므로
     같은 불변식을 두 벌 두지 않는다(한 계약 한 자리). 이름은 호출부를 위해 남긴다. */
  return clampToField(x, y, margin);
}

/* v194: 구장 원본 밖을 임의 생성한 풍경으로 채우지 않는다.
   단, 최대 줌아웃은 '원본 전체 contain'이 아니라 **현재 보이는 경기영역을 원본 맵이 빈틈없이 cover하는 최저 배율**이다.
   따라서 축소해도 검은/중립 레터박스가 보이지 않는다. */
// ── 줌/팬 조작 API ─────────────────────────────────────────
/* v187: 줌은 **항상 부드럽게** 바뀐다.
   ±버튼은 한 번에 1.25배라 즉시 반영하면 화면이 튄다. 목표값(_uzTarget)만 정하고
   매 프레임 지수 감쇠로 따라가게 한다(핀치는 연속 입력이라 사실상 즉시 추종).
   ⚠ 클램프(_zoomMinDyn)는 목표·현재 양쪽에 걸어야 배경 바깥이 노출되지 않는다. */
let _uzTarget = 1, _uzSmooth = true, _uzLastT=0;
/* v198: 사용자가 마지막으로 '의도한' 배율. 레이아웃 때문에 하한이 올라가 잠시
   끌어올려졌더라도, 하한이 내려오면 이 값으로 되돌아간다. 부드러운 추종(stepUserZoom)
   중간값(userZoom)과 구분해야 하므로 별도 변수로 둔다. */
let _uzWanted = 1;
function refreshViewZoomBounds(){
  if(!(bgScale>0) || cvW<2) return;
  /* v195: '공백이 실제로 보이는 영역'까지만 cover한다. .gctrl은 화면 하단을
     가로 전체로 덮는 불투명 UI이므로 그 뒤의 맵까지 억지로 채우느라 줌아웃을
     조기에 막지 않는다. _coverFieldH는 syncSize()가 gctrl 상단까지의 노출 높이로 실측한다. */
  /* v248 [사용자 지시] 'gctrl 뒤는 안 보인다' 는 v243 이후 반투명 HUD 에선 틀렸다 — 캔버스 전체 높이를 맵이 덮어야 바깥이 안 보인다. */
  const visH=Math.max(2,cvH);
  // 원본 맵이 **노출된 경기영역**을 가로·세로 모두 덮는 정확한 최저 배율.
  const coverScale=Math.max(cvW / BG_W, visH / BG_H);
  /* v238: 새 월드(3072)가 준비되면 '빈 곳 금지' 하한은 월드 범위로 내려간다(외곽까지 축소 · 팬).
     다만 **자동 카메라(기본 시점 · 타구 연출)의 바닥은 옛 그림 cover 그대로** 둔다(_autoZoomFloor) — 사용자 배율 100% 이상에서는
     v237 과 같은 숫자가 나온다(effectiveViewZoom). 그 아래(사용자가 직접 축소)에서만 월드 하한까지 내려간다. */
  refreshMapBounds();
  const coverWide=_mapWide ? Math.max(cvW / _mapW, visH / _mapH) : coverScale;
  const prevMin=_zoomMinDyn;
  _viewZoomMin=coverWide / bgScale;
  _autoZoomFloor=Math.max(_viewZoomMin, coverScale / bgScale);
  _zoomMinDyn=Math.max(ZOOM_MIN, Math.min(1, _viewZoomMin / Math.max(_autoZoomFloor, idleZoom())));
  /* v198: 전술창이 열리고 닫히며 하한이 오르내려도 사용자가 맞춰 둔 배율로 돌아간다.
     v197 은 `userZoom < _zoomMinDyn` 일 때 끌어올리기만 하고 복원이 없어,
     투수 차례 ↔ 타자 차례를 오갈 때마다 줌이 한 방향으로 계속 밀렸다.
     _uzWanted = '사용자가 마지막으로 의도한 값'. 하한이 움직인 프레임에만 다시 겨냥한다. */
  if(Math.abs(_zoomMinDyn-prevMin) > 1e-6){
    _uzTarget = Math.max(_zoomMinDyn, Math.min(ZOOM_MAX, (_uzWanted!=null?_uzWanted:userZoom)));
  }
  if(userZoom < _zoomMinDyn) userZoom = _zoomMinDyn;
  if(_uzTarget < _zoomMinDyn) _uzTarget = _zoomMinDyn;
}
function effectiveViewZoom(camZ){
  const c=(camZ==null?camZoom:camZ);
  /* v249: 펜스 타구 줌아웃이 옛 그림 cover(모바일 173%)에 막혔다 — 월드가 있으면 자동 카메라도 월드 cover(_viewZoomMin)까지 내려간다(바깥은 여전히 안 보인다). */
  if(userZoom>=1 || !_mapWide) return Math.max(_mapWide ? _viewZoomMin : _autoZoomFloor, c * userZoom);
  return Math.max(_viewZoomMin, Math.max(_autoZoomFloor, c) * userZoom);          // v238: 직접 축소 — 100% 때의 화면에서 비례해 넓어진다
}
function manualViewZoom(){ return effectiveViewZoom(idleZoom()); }
/* v238: 사용자 팬 한계. 옛 식((배율−1) × 긴 변 ÷ 2)은 100% 이하에서 0 이라 넓어진 월드를 끌어 볼 수 없다 —
   월드가 화면보다 넓은 만큼을 더 준다(가장자리에서 멈추는 것은 drawScene 의 경계 보정). 월드가 없으면 v237 그대로. */
function panLimits(){
  const z=manualViewZoom(), lim=Math.max(0, z-1) * Math.max(cvW, cvH) * 0.5;
  if(!_mapWide) return {x:lim, y:lim};
  const vh=Math.max(2,cvH);   // v254: 가장자리 보정과 같은 높이
  return {x:Math.max(lim, _mapW*bgScale*z - cvW), y:Math.max(lim, _mapH*bgScale*z - vh)};
}
function canPanView(){
  if(manualViewZoom()>1.001 || (_mapWide && userZoom>_zoomMinDyn+0.001)) return true;
  /* v241 [32차] "드래그하여 맵을 둘러볼 수 있도록" — 최대 축소에서도 월드가 화면보다 넓은 축(PC 세로 기둥의 가로 등)은 끈다. */
  if(!_mapWide) return false;
  const vh=Math.max(2,cvH), z=manualViewZoom();   // v254
  return _mapW*bgScale*z > cvW+2 || _mapH*bgScale*z > vh+2;
}
function stepUserZoom(now){
  const lo = Math.max(ZOOM_MIN, _zoomMinDyn), hi = ZOOM_MAX;
  _uzTarget = Math.max(lo, Math.min(hi, _uzTarget));
  const d = _uzTarget - userZoom;
  if(Math.abs(d) < 0.0008){ if(userZoom !== _uzTarget) applyUserZoom(_uzTarget); updateZoomUI(); _uzLastT=now||performance.now(); return; }
  // v194: 프레임 수 기반 22% 감쇠는 4K/저FPS에서 같은 0.85초 뒤에도 218%처럼 덜 수렴했다.
  // 시간 기반 지수 감쇠로 바꿔 디스플레이 부하와 무관하게 약 0.45~0.60초에 목표값에 정착시킨다.
  const t=now||performance.now(), dt=Math.min(80, Math.max(8, _uzLastT ? t-_uzLastT : 16.67));
  _uzLastT=t;
  const k=1-Math.exp(-dt/95);
  applyUserZoom(userZoom + d*k);
}
function applyUserZoom(nz){
  userZoom = Math.max(Math.max(ZOOM_MIN, _zoomMinDyn), Math.min(ZOOM_MAX, nz));
  const lim = panLimits();
  userPanX = Math.max(-lim.x, Math.min(lim.x, userPanX));
  userPanY = Math.max(-lim.y, Math.min(lim.y, userPanY));
  if(userZoom<=_zoomMinDyn+0.001 && !_mapWide){ userPanX=0; userPanY=0; }   // v241: 월드가 있으면 최대 축소에서도 끈 자리를 지킨다(가장자리는 drawScene 이 막는다)
  updateZoomUI();
}
function setUserZoom(z, cx, cy){
  // 원 요청값을 기억한다(하한 때문에 깎이기 전). 하한이 풀리면 여기로 복귀한다.
  _uzWanted = Math.max(ZOOM_MIN, Math.min(ZOOM_MAX, z));
  const nz = Math.max(Math.max(ZOOM_MIN, _zoomMinDyn), Math.min(ZOOM_MAX, z));
  if(Math.abs(nz-_uzTarget) < 0.0005) return;
  _uzTarget = nz;
  if(_uzSmooth) return;                        // 매 프레임 stepUserZoom 이 따라간다
  userZoom = nz;
  const lim = panLimits();
  userPanX = Math.max(-lim.x, Math.min(lim.x, userPanX));
  userPanY = Math.max(-lim.y, Math.min(lim.y, userPanY));
  if(userZoom<=_zoomMinDyn+0.001){ userPanX=0; userPanY=0; }
  updateZoomUI();
}
function zoomIn(){ setUserZoom((_uzSmooth?_uzTarget:userZoom)*1.25); }
function zoomOut(){ setUserZoom((_uzSmooth?_uzTarget:userZoom)/1.25); }
// UI 기본 상태로 복귀 — 사용자 배율 1 × 기본 카메라 1.50 = 150%.
function resetView(){ _uzTarget=1; _uzWanted=1; userPanX=0; userPanY=0; resetCamera(); updateZoomUI(); }
function updateZoomUI(){
  // 사용자 배율만 표시하면 기본 화면이 100%로 보이고 타구 카메라 연출도 숫자상 보이지 않는다.
  // 실제 합성 배율(단, 현재 화면을 원본 맵이 cover하는 동적 하한 미만 금지)을 그대로 표시한다.
  const effective = effectiveViewZoom();
  const el=document.getElementById('zoom-lv'); if(el) el.textContent=Math.round(effective*100)+'%';
  const rb=document.getElementById('zoom-reset'); if(rb) rb.style.display = (Math.abs(userZoom-1)<0.0005&&userPanX===0&&userPanY===0)?'none':'inline-block';
}
// 캔버스 제스처(휠/핀치/드래그) 바인딩 — 확대 상태에서만 드래그 팬 허용
function bindZoomGestures(){
  if(!cv || cv._zoomBound) return; cv._zoomBound=true;
  /*  v216: 엠팍 페이지(세로 스크롤 문서) 안에서 필드 위 휠이 **페이지 스크롤을 뺏어** 줌을 바꿨다
      — 사용자가 본 '160%' 의 유력 원인. 웹 관례대로 Ctrl/⌘ + 휠(트랙패드 핀치도 ctrlKey)일 때만 줌한다. */
  cv.addEventListener('wheel', (e)=>{ if(!(e.ctrlKey||e.metaKey)) return; e.preventDefault(); setUserZoom(userZoom * (e.deltaY<0?1.12:1/1.12)); }, {passive:false});
  let pts=new Map(), startDist=0, startZoom=1, dragging=false, lx=0, ly=0;
  cv.addEventListener('pointerdown', (e)=>{
    cv.setPointerCapture && cv.setPointerCapture(e.pointerId);
    pts.set(e.pointerId,{x:e.clientX,y:e.clientY});
    if(pts.size===2){
      const [a,b]=[...pts.values()];
      startDist=Math.hypot(a.x-b.x, a.y-b.y); startZoom=userZoom; dragging=false;   // 핀치 기준 고정
    } else if(pts.size===1 && canPanView()){ dragging=true; lx=e.clientX; ly=e.clientY; }
    _panDragging=dragging;
  });
  cv.addEventListener('pointermove', (e)=>{
    if(!pts.has(e.pointerId)) return;
    if(e.cancelable) e.preventDefault();
    pts.set(e.pointerId,{x:e.clientX,y:e.clientY});
    if(pts.size===2){
      // 연속 핀치: 시작 시점의 손가락 간격 대비 '절대 배율'로 매끄럽게 확대/축소
      const [a,b]=[...pts.values()];
      const d=Math.hypot(a.x-b.x, a.y-b.y);
      if(startDist>4) setUserZoom(startZoom * (d/startDist));
      dragging=false; _panDragging=false;
    } else if(dragging && canPanView()){
      const dpr=Math.min(Math.max(window.devicePixelRatio||1,2),3);
      userPanX += (e.clientX-lx)*dpr; userPanY += (e.clientY-ly)*dpr;
      lx=e.clientX; ly=e.clientY;
      const lim=panLimits();
      userPanX=Math.max(-lim.x,Math.min(lim.x,userPanX)); userPanY=Math.max(-lim.y,Math.min(lim.y,userPanY));
      updateZoomUI();
    }
  });
  const up=(e)=>{ pts.delete(e.pointerId); if(pts.size<2) startDist=0; if(pts.size===0) dragging=false; _panDragging=dragging; };
  cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up); cv.addEventListener('pointerleave', up);
}

function bakeField(){
  if(!fieldBuf){ fieldBuf=document.createElement('canvas'); fieldCtx=fieldBuf.getContext('2d'); }
  fieldBuf.width=cvW; fieldBuf.height=cvH;
  const f=fieldCtx;
  f.clearRect(0,0,cvW,cvH);
  f.fillStyle='#08101c'; f.fillRect(0,0,cvW,cvH);
  /* v193: 경기장 원본은 drawScene에서 직접 그린다.
     캔버스 크기로 미리 잘라 굽고 나서 축소하면 이미 잘린 바깥 맵을 복구할 수 없기 때문이다. */
}

// ════════════ 좌표 변환 ════════════
const TX = x => vX + x*vSx;
const TY = y => vY + y*vSy;

// ── 카메라(줌/이동) 시스템: 홈런 줌인 등 연출용 ──
let camZoom=idleZoom(), camFX=0, camFY=0;   // 현재 줌배율 / 줌 중심(화면좌표)
const camLegacy = z => idleZoom() * (z / CAMERA_BASE_REF_ZOOM);   // v216: 아이들에 상대적 — PC 에서는 전 연출이 같이 6.7% 넓어진다 // v193(기본 1.25) 카메라 연출의 상대 강도를 v194 2.20 기준으로 보존
/* v192: 컬럼 전환 성능을 위해 캔버스 backing store를 최종 크기로 먼저 잡으면
   syncSize()가 최종 bgScale을 즉시 계산한다. CSS 필드 높이는 아직 이전 값이라
   구장만 한 프레임 먼저 줌되는 문제가 생긴다.
   → 선할당 직전의 '보이는 배율'을 layoutScaleComp로 정확히 상쇄하고,
     실제 필드 높이 보간 시간에 맞춰 1.0으로 풀어 성능 최적화와 시각 연속성을 함께 지킨다.
   camZoom 자체는 v194 기본 2.20 계약을 유지하므로 카메라 상태/판정과도 분리된다. */
let _layoutScaleComp=1, _lsc0=1, _lscT0=0, _lscDur=0;
function layoutScaleCompNow(){
  if(_lscDur<=0){ _layoutScaleComp=1; return 1; }
  const t=Math.min(1,Math.max(0,(performance.now()-_lscT0)/_lscDur));
  const e=t<0.5 ? 2*t*t : 1-Math.pow(-2*t+2,2)/2;
  _layoutScaleComp=_lsc0+(1-_lsc0)*e;
  if(t>=1){ _lscDur=0; _layoutScaleComp=1; }
  return _layoutScaleComp;
}
function armLayoutScaleComp(start,dur){
  start=Number.isFinite(start)?start:1;
  if(Math.abs(start-1)<0.002){ _lscDur=0; _layoutScaleComp=1; return; }
  _lsc0=start; _layoutScaleComp=start; _lscT0=performance.now();
  _lscDur=Math.max(220,Math.min(980,dur||480));
}
let _camNeedsInit=false;           // v67: 게임 시작 시 카메라를 기본 시점으로 즉시 스냅할지
let _cz0=idleZoom(),_cz1=idleZoom(),_cfx0=0,_cfx1=0,_cfy0=0,_cfy1=0,_ct0=0,_cdur=0;
let _camTgtZ=idleZoom(), _camTgtX=0, _camTgtY=0;   // v63: 현재 트윈의 '목표' 보관(진행 중 동일목표 재호출 판별용)
function tweenCamera(zoom, fx, fy, dur){
  _cz0=camZoom; _cz1=zoom; _cfx0=camFX; _cfx1=fx; _cfy0=camFY; _cfy1=fy;
  _camTgtZ=zoom; _camTgtX=fx; _camTgtY=fy;
  // v63: 카메라 전환 시간도 배속으로 나눈다. 이전엔 실시간 고정값이라 3배속에서
  //   타석 진행(3배속)이 카메라 복귀(실시간 480~660ms)보다 빨라, 복귀가 끝나기 전에
  //   다음 타구의 camFollowBall 이 끼어들어 카메라가 '튀는' 것처럼 보였다(실측: 3배속 진행중 재호출 8회).
  _ct0=performance.now(); _cdur=Math.max(1, dur/Math.max(1,gameSpeed));
}
function resetCamera(){
  camZoom=idleZoom(); _cdur=0; _camIdleOn=true;
  if(cvW){ const p=camIdlePoint(); camFX=p.x; camFY=p.y; } else { camFX=0; camFY=0; }
  _camTgtZ=camZoom; _camTgtX=camFX; _camTgtY=camFY; updateZoomUI();
}

// ── v59: 경기 동적 카메라 ────────────────────────────────────────────────
//  기본 = 마운드와 1·3루가 담기도록 살짝 줌인(CAM_IDLE_ZOOM).
//  타구가 뻗어나가면 낙구 지점이 화면에 들어올 만큼만 줌아웃했다가 플레이 종료 후 복귀.
//  '정신없지 않게' — 배율 상한 1.5 / 전환 480~660ms / 중심은 기본점과 낙구점의 중간(급격한 팬 방지).
//  홈런 연출(2.1 → 1.15 → 1)은 자체 시퀀스를 쓰므로 건드리지 않는다.
// v61: 특정 액터로 줌인 (실책 연출 등)
function camToActor(a, zoom, dur){
  if(gameSkipped || inningSkip || !cvW || !a) return;
  tweenCamera(zoom||camLegacy(1.95), TX(a.x), TY(a.y) - cvH*0.02, dur==null?300:dur);
}
// v61: 수비 실책 연출 — 해당 수비수로 살짝 줌인 → 머리 위 '실책!' → 기본 시점 복귀
async function playErrorFx(fid){
  if(gameSkipped || inningSkip || !cvW) return;
  const a = SC.fielders[fid]; if(!a) return;
  camToActor(a, camLegacy(1.95), 300);
  await sleep(Math.max(120, 340/gameSpeed));
  floatText(a.x, a.y - 26, '실책!', '#ff6b6b');
  playAct(a, 'idle', 1);
  await sleep(Math.max(220, 700/gameSpeed));
  camToIdle(480);
  await sleep(Math.max(80, 200/gameSpeed));
}
let _camIdleOn = false;
function camIdlePoint(){
  // Solve the existing fixed-point zoom transform so home lands at 82% height,
  // matching the supplied rear-stand view (center field about 26%).
  const h=Math.max(2,_coverFieldH||_visibleFieldH||cvH),z=idleZoom();
  /* v198: 세계의 배율은 전술창과 무관하게 고정됐다(syncSize frameH). 그 대신
     노출 높이가 짧아지면 **카메라가 내려가서** 중견수 머리까지 화면에 담는다.
     (예전처럼 배율을 줄여 맞추면 투수 차례마다 구장이 통째로 작아진다.)
     필요한 깊이 = (홈 − 중견수) × 줌 + 머리 여유. 기본 0.82 를 그보다 아래로는
     내리지 않고, 홈이 화면 밖으로 밀려나지 않게 0.97 에서 멈춘다. */
  const headPx=110*vS*SPR_K*BG_SPR_K*z;                 // 스프라이트 머리 여유(그려지는 실제 픽셀)
  const depth=(TY(PLATE.y)-TY(FHOME.cf.y))*z+headPx;    // 화면상 홈→중견수 깊이
  /* 아래쪽 한계: 포수는 홈 뒤에 서므로 그만큼은 반드시 남긴다.
     둘이 동시에 만족되지 않는 아주 작은 화면(320×568 + 전술창)에서는
     홈·포수 쪽을 지킨다 — 타격과 투구가 거기서 일어난다. */
  /* v249 [사용자 지시] "투수 마운드가 화면 가운데에 있을 것" — 기본 시점의 고정점을 마운드가 캔버스 한가운데 오는 점으로 푼다(위의 홈 82% 규칙 대신). */
  void depth; void h;
  return {x:(z*TX(MOUND.x)-cvW*0.5)/(z-1),
          y:(z*TY(MOUND.y)-cvH*0.5)/(z-1)};
}
/* v210: 투구는 **기본 시점에서** 시작해야 한다(F8). camToIdle 은 트윈만 걸고 끝나므로,
   앞 연출이 짧아지면 복귀가 끝나기 전에 다음 공이 나간다 — v210 에서 1루 아웃 뒤
   포수 귀구를 없애자 실제로 그렇게 됐다(실측: 투구 시작 시 204%, 2건).
   카메라가 기본 시점에 닿을 때까지 **상한을 두고** 기다린다. */
async function camSettleIdle(maxMs){
  if(gameSkipped || inningSkip || !cvW) return;
  camToIdle(280);
  const t0 = performance.now(), cap = maxMs || 700;
  while(performance.now() - t0 < cap){
    if(_cdur <= 0 && Math.abs(camZoom - idleZoom()) <= 0.02) return;
    await sleep(40);
  }
}
/* ══ v211 [영상검토 ⑩] "심지어 포수가 없는데도 다음 투구가 진행됨" ═══════════════
   [원인] 다음 투구를 막는 관문은 awaitBallHome() 과 camSettleIdle(700) 뿐이었다.
     그런데 awaitBallHome 이 기다리는 returnBallToCatcher 는 공을 **포수의 현재 좌표**로
     던진다 — 포수가 3루선 근처에 있으면 거기로 간다. 즉 '공이 포수에게 갔다' 는
     '포수가 홈에 있다' 를 전혀 뜻하지 않았다. 그 사이 returnFielders 는 비차단이라
     포수는 아직 걸어오는 중이었고(위 상한 때문에 최대 6.3초), 투수는 그냥 던졌다.
   [고침] 포수가 홈에 설 때까지 기다린다. 복귀 트윈이 끊겨 있으면 다시 걸고(v61 실패 모드),
     상한 안에 못 오면 좌표로 확정한다 — 어떤 경우에도 빈 홈플레이트로 던지지 않는다.
   ⚠ 이 함수는 모든 투구마다 돈다. 상한(1200 ms)이 멈춘 포수가 경기를 세우는 것을 막는다. */
const CATCHER_HOME_TOL = 3;
async function awaitCatcherHome(maxMs){
  if(gameSkipped || inningSkip) return;
  const c = SC.fielders && SC.fielders.catcher, home = FHOME && FHOME.catcher;
  if(!c || !home) return;
  const off = ()=> Math.hypot(c.x-home.x, c.y-home.y) > CATCHER_HOME_TOL;
  if(off() && !c._homing){
    c._homing = true;
    moveActor(c, home.x, home.y, 0, false, easeLinear).catch(()=>{}).then(()=>{ c._homing=false; });
  }
  const t0 = performance.now(), cap = maxMs || 1200;
  while(off() && performance.now()-t0 < cap) await sleep(40);
  if(off()){ stopTweens(c); c.x=home.x; c.y=home.y; c.run=false; faceActor(c, MOUND.x, MOUND.y); }
}
function camToIdle(dur){
  if(gameSkipped || inningSkip || !cvW) return;
  const p = camIdlePoint();
  // v62: 이미 기본 시점에 있으면 재트윈하지 않는다.
  //   camToIdle 이 7곳에서 불려(타석 리셋·안타 종료·수비 복귀×2·실책·벤치클리어링 등)
  //   같은 목표로 반복 트윈이 걸렸고, 진행 중이던 트윈의 시작점이 매번 갱신되어
  //   카메라가 끊기고 튀는 것처럼 보였다.
  if(_camIdleOn && Math.abs(camZoom - idleZoom()) < 0.02
     && Math.abs(camFX - p.x) < 6 && Math.abs(camFY - p.y) < 6) return;
  // v63: '이미 기본 시점으로 트윈 중'이면 재호출도 무시한다(도착 전 재트윈 = 시작점 갱신으로 끊김).
  //   진행 중(_cdur>0)이고 목표가 기본 시점과 거의 같으면 그대로 둔다.
  if(_cdur > 0 && Math.abs(_camTgtZ - idleZoom()) < 0.02
     && Math.abs(_camTgtX - p.x) < 6 && Math.abs(_camTgtY - p.y) < 6) return;
  _camIdleOn = true;
  tweenCamera(idleZoom(), p.x, p.y, dur == null ? 480 : dur);
}
// 낙구 지점(논리좌표)을 향해 팬 + 타구 종류별 '정해진 줌아웃'.
// v65: fit 기반 공식은 외야폭·기본중심 거리 때문에 튜닝이 어렵고(1루타에 과하거나 장타에 안 빠짐),
//   결과가 들쭉날쭉했다. 타구 종류별 목표 줌을 명시해 예측 가능하고 일관된 줌아웃을 준다.
//   중심은 낙구점 쪽으로 당겨(팬) 공이 항상 화면에 남게 하되, 급격한 팬을 막으려 기본중심과의 중점을 쓴다.
function camFollowBall(lx, ly, dur, shotType){
  if(gameSkipped || inningSkip || !cvW) return;
  // v194: v193의 125→(112/106/100/104)% 상대 변화량을 220% 기본 시점에 그대로 이식한다.
  // 절대값 1.0대에 그대로 두면 220%→100%로 과도하게 빠져 연출이 아니라 장면 전환처럼 보인다.
  let target = shotType==='홈런' ? camLegacy(0.86)   // v209: 담장까지 담아야 넘어가는 게 보인다
               : shotType==='3루타' ? camLegacy(1.00)
               : shotType==='2루타' ? camLegacy(1.06)
               : shotType==='1루타' ? camLegacy(1.12)
               : shotType==='플라이볼' ? camLegacy(1.04)
               : camLegacy(1.08);                      // 실책 등 기타 외야 타구
  target = camFitShotZoom(lx, ly, target, shotType);   // v249: 낙구점 · 홈이 다 보이게
  const p = camIdlePoint();
  const bx = TX(lx), by = TY(ly);
  // 줌아웃할수록 낙구점을 더 담아야 하므로 중심을 낙구점 쪽으로 더 당긴다.
  const w = target >= idleZoom() ? 0.0 : 0.5;      // 외야로 빠질수록 낙구점 쪽으로 완만하게 팬
  const fx = p.x + (bx - p.x) * w;
  /* v209: 홈런만 화면 중심을 **아래로** 내린다. 포물선 정점은 낙구점보다 훨씬 위에 찍히므로,
     중심을 낙구점 쪽으로 당기는 것(w)만으로는 정점 여유가 생기지 않는다(실측: w=1.0 으로 올려도
     화면 밖 시간이 635→618 ms 로 거의 그대로였다). 중심을 내려야 위쪽 여유가 생긴다. */
  let fy = p.y + (by - p.y) * w + (shotType==='홈런' ? cvH*0.10 : 0);
  /* v241 [사용자 지시 32차] "PC 확대상태에서 안타 등으로 줌아웃이 발생할 시 줌아웃이 화면 위가 아닌 아래로 이뤄진다."
     [원인] 줌의 고정점(camFY)이 기본점과 낙구점의 중간(위쪽)에 있어, 줄어들 때 홈이 그 점 쪽으로 **올라가고** 넓어진 몫이 홈 아래(백네트 뒤)로 생겼다.
       확대 상태(사용자 배율 > 1 · PC 200%)일수록 배율 차가 커서 더 눈에 띈다(실측 PC: 홈 1246 → 1118 · 위로 넓어진 몫 255 vs 아래 426 px).
     [고침] 고정점을 **홈이 지금 화면 자리에 그대로 남는 점**으로 푼다 — 넓어진 몫이 전부 위(외야 · 낙구점 쪽)로 간다.
       홈런은 담장 너머가 보이게 홈을 화면 아래쪽으로 조금(6%) 내린다(예전의 '중심을 10% 내림' 과 같은 뜻). 가로는 예전대로 낙구점 쪽으로 반쯤.
       배율이 거의 1 인 목표(폰 홈런 등)는 고정점이 의미가 없어 예전 식을 쓴다. */
  {
    const vh=Math.max(2,_coverFieldH||_visibleFieldH||cvH);
    const z0=effectiveViewZoom(idleZoom()), z1=effectiveViewZoom(target), hy=TY(PLATE.y);
    const cur0=(_cdur>0 || !_camIdleOn) ? p.y : camFY;
    const H0=cur0 + z0*(hy-cur0);
    const H1=shotType==='홈런' ? Math.min(vh*0.95, H0 + vh*0.06) : H0;
    if(z1 < z0 - 0.01 && Math.abs(z1-1) > 0.06) fy=(z1*hy - H1)/(z1-1);
  }
  _camIdleOn = (target >= idleZoom());
  _camTgtZ = target; _camTgtX = fx; _camTgtY = fy;
  tweenCamera(target, fx, fy, dur == null ? 620 : dur);
}
/* v249 [사용자 지시] "공이 외야 펜스까지 나갈 때 줌아웃이 따라가지 못한다" — 기본 배율이 210/300% 로 오르자 '기본의 0.69~0.9배' 상대 목표로는
   펜스가 화면에 안 들어왔다. 낙구점(홈런은 그 너머)과 홈이 둘 다 보이는 배율을 직접 풀어, 상대 목표보다 크면 그만큼 더 뺀다(하한은 맵 cover — effectiveViewZoom). */
function camFitShotZoom(lx, ly, rel, shotType){
  const vh=Math.max(2,cvH), head=110*vS*SPR_K*BG_SPR_K;
  const dy=Math.max(1, TY(PLATE.y)-TY(ly)) + head*(shotType==='홈런'?1.6:1.0);
  const dx=Math.max(1, Math.abs(TX(lx)-TX(PLATE.x))*2) + head;
  const zf=Math.min(vh*0.62/dy, cvW*0.86/dx);
  return Math.min(rel, Math.max(ZOOM_MIN, zf));
}
function updateCamera(){
  if(_cdur<=0){ updateZoomUI(); return; }
  const t=Math.min(1,(performance.now()-_ct0)/_cdur);
  const e=t<0.5 ? 2*t*t : 1-Math.pow(-2*t+2,2)/2;   // easeInOutQuad
  camZoom=_cz0+(_cz1-_cz0)*e;
  camFX=_cfx0+(_cfx1-_cfx0)*e;
  camFY=_cfy0+(_cfy1-_cfy0)*e;
  if(t>=1){ _cdur=0; camZoom=_cz1; camFX=_cfx1; camFY=_cfy1; }
  updateZoomUI();
}

// ── v51: 화면에 '실제로 보이는' 상단 오버레이 측정 ────────────────────────────
// 경기 중에는 .sb 가 hide-in-game(display:none)이고 #game-hud 가 실제 오버레이다.
// 기존 코드가 .sb 만 참조해 경기 중 상단 마진이 0으로 계산 → 펜스/이름이 HUD와 겹쳤다.
function visibleTopOverlays(){
  const out=[];
  const cvEl=document.getElementById('field-canvas');
  if(!cvEl) return out;
  const cr=cvEl.getBoundingClientRect();
  if(cr.height<1||cr.width<1) return out;
  for(const sel of ['#game-hud','.sb','#zoom-ctrl']){   // v216: 줌 컨트롤(좌상단)이 좌익수 이름을 가렸다(710 공터 실측)
    const e=document.querySelector(sel);
    if(!e) continue;
    const st=getComputedStyle(e);
    if(st.display==='none'||st.visibility==='hidden'||parseFloat(st.opacity||'1')<0.05) continue;
    const r=e.getBoundingClientRect();
    if(r.height<1) continue;
    if(r.bottom<=cr.top || r.top>=cr.top+cr.height*0.5) continue;   // 캔버스 상단을 덮는 것만
    out.push({ bottomCss:r.bottom-cr.top, leftCss:r.left-cr.left, rightCss:r.right-cr.left,
               crW:cr.width, crH:cr.height });
  }
  return out;
}
function topOverlayHCss(){
  const o=visibleTopOverlays();
  return o.length ? Math.max.apply(null,o.map(v=>v.bottomCss)) : 0;
}
/* ★ v191: 컬럼 보간 중 **버퍼 재할당 잠금**.
   [실측] PC(3840×1400+) 버퍼 재할당 1회가 100~350ms 를 먹는다. 이닝 전환에서
   필드 보간(0.45s)이 2~42px 스텝으로 13회 재할당을 일으켜 프레임 스파이크
   9건(117~350ms)이 전부 재할당과 동반됐다(진단 훅 상관 실측).
   → 보간 시작 시 목표 크기로 1회 선할당하고, 잠금 동안 세로는 CSS 스케일로만
     따라간다(#field-canvas 는 inset:0/100% 스트레치라 기하 일관, 세로 배율만 수렴).
     드래그(즉시 경로)는 손 추종이 우선이라 잠금을 걸지 않는다. */
let _bufLockUntil = 0;
function fieldBufPrealloc(targetCssH){
  if(!cv) return;
  const cw = cv.clientWidth;
  /* v193: 전술창 보간은 field-w의 clip 높이만 바꾼다. 캔버스 자체는 72% 기준 높이 고정이므로
     targetF로 백버퍼를 선할당하면 오히려 다시 세로 스트레치가 생긴다. */
  targetCssH = cv.clientHeight;
  if(cw < 2 || !(targetCssH > 2)) return;
  const dpr = Math.min(Math.max(window.devicePixelRatio||1, 2), 3);
  const bw = Math.round(cw*dpr), bh = Math.round(targetCssH*dpr);
  const cssDelta = 0;
  const compDur = Math.max(280, Math.min(960, cssDelta/420*1000 + 80));
  _bufLockUntil = performance.now() + Math.max(560, compDur + 80);
  if(bw === cvW && Math.abs(bh - cvH) <= 8) return; // 미세 목표 변동은 만료 정합에서 흡수
  /* 이미 보정 전이 중이면 그 순간의 실제 보이는 배율을 이어받는다.
     연속된 layout pass가 보정을 1로 리셋해 다시 튀는 것을 막는다. */
  const oldVisibleScale = (bgScale||1) * layoutScaleCompNow();
  if(cvW > 0 && cvH > 0){
    // v193: 필드 높이 변화는 카메라 프레이밍 변화가 아니다. 같은 폭이면 초점 좌표를 유지한다.
    const r = bw / cvW;
    if(typeof camFX === 'number') camFX = camFX * r;
    if(typeof camFY === 'number') camFY = camFY * r;
  }
  cvW=bw; cvH=bh; cv.width=bw; cv.height=bh;
  if(typeof camFX === 'number') camFX = Math.max(0, Math.min(cvW, camFX));
  if(typeof camFY === 'number') camFY = Math.max(0, Math.min(cvH, camFY));
  _forceResync = true;                              // 마진·스케일을 새 버퍼로 즉시 재계산
  try{
    syncSize();
    if(bgScale>0 && oldVisibleScale>0) armLayoutScaleComp(oldVisibleScale/bgScale, compDur);
    /* v192: cv.width/cv.height 대입은 현재 픽셀을 즉시 지운다. 다음 rAF까지 기다리면
       .field-w의 녹색 배경이 한 프레임 노출되어 '로딩/깜빡임'처럼 보인다.
       같은 JS 작업 안에서 **스케일 보정까지 적용한 상태로** 즉시 다시 그려
       compositor에 빈 프레임이나 선행 줌 프레임을 넘기지 않는다. */
    if(fieldBuf && ctx) drawScene(false);
  }catch(e){}
}
function syncSize(){
  const cw=cv.clientWidth, ch=cv.clientHeight;
  if(cw<2||ch<2) return false;
  // PC(devicePixelRatio=1)에서도 백버퍼를 2배 이상으로 렌더(SSAA)해 글자 계단현상 제거
  const dpr=Math.min(Math.max(window.devicePixelRatio||1, 2), 3);
  const fwVisible=document.querySelector('#s-game .field-w');
  _visibleFieldH = fwVisible ? Math.max(2, Math.round(fwVisible.clientHeight*dpr)) : Math.round(ch*dpr);
  /* v195: 배속/스킵 바(.gctrl)는 하단 전체 폭을 **불투명**하게 덮는다.
     사용자가 실제로 보는 맵의 하단은 gctrl 상단이므로, 최대 줌아웃 cover 판정도
     그 지점까지만 요구한다. 이렇게 해야 '공백이 나오지 않는 한' 원본 맵 여유분을
     끝까지 사용할 수 있다. */
  _coverFieldH = _visibleFieldH;
  if(fwVisible){
    const gc=document.querySelector('#s-game .gctrl');
    if(gc){
      const fr=fwVisible.getBoundingClientRect(), gr=gc.getBoundingClientRect();
      const spansWidth = gr.width >= fr.width - 3;
      const docksBottom = Math.abs(gr.bottom - fr.bottom) <= 3;
      if(spansWidth && docksBottom){
        const exposedCss=Math.max(2, gr.top - fr.top);
        _coverFieldH=Math.max(2, Math.round(exposedCss*dpr));
      }
    }
  }
  let bw=Math.round(cw*dpr), bh=Math.round(ch*dpr);
  _cvCssRatio = cw / Math.max(1, bw);   // v238: 맵 층의 보간 판정(원본 픽셀 → CSS 픽셀)에 쓴다
  /* 잠금 중에는 세로 버퍼를 유지한다(선할당 목표 좌표계). CSS 가 세로만 수렴시킨다. */
  if(performance.now() < _bufLockUntil && bw === cvW) bh = cvH;
  /* 잠금 밖에서도 세로 1~6px 잔떨림(패널 need 미세 변동)이 재할당을 일으키면
     그 한 번이 곧 100ms+ 스파이크다(실측: 만료 후 2px 스텝 3연속).
     미세 차이는 재할당을 생략하고, 300ms 뒤 트레일링 정합 1회로 오차를 0 으로 만든다. */
  if(bw === cvW && bh !== cvH && Math.abs(bh - cvH) <= 6){
    bh = cvH;
    clearTimeout(syncSize._settle);
    syncSize._settle = setTimeout(()=>{ _forceResync = true; try{ syncSize(); }catch(e){} }, 300);
  }
  // 구장이 바뀌면(BG_* 파라미터 변경) 캔버스 크기가 같아도 반드시 재계산해야 한다.
  //   이 조기 반환 때문에 구장을 바꿔도 이전 구장의 스케일이 그대로 남아,
  //   공터 등에서 선수/다이아몬드 크기가 엉뚱하게 보이는 문제가 있었다.
  if(Math.abs(_cameraFitH-_coverFieldH)>1){_forceResync=true;_cameraFitH=_coverFieldH;}
  if(!_forceResync && bw===cvW && bh===cvH) return true;
  _forceResync=false;
  if(bw!==cvW || bh!==cvH){
    /* ⚠ v186: 연출 카메라 초점(camFX/camFY)은 **화면 좌표**다. 캔버스 크기가 바뀌면
       같이 옮겨야 한다. 예전엔 그대로 두어, 중계창을 끝까지 올려 캔버스가
       1366 → 560 으로 줄었을 때 초점이 1052(캔버스 밖)에 남았다.
       camZoom 1.45 가 그 점을 기준으로 확대하므로 화면에는 **버퍼 바깥**(560~713)이 잡혀
       아래쪽에 빈 띠가 생겼다(실측). 비율을 유지해 옮기고 캔버스 안으로 가둔다. */
    if(cvW > 0 && cvH > 0){
      // v193: 세로 레이아웃(전술창 자연 높이)이 바뀌어도 카메라 초점은 같은 맵 좌표에 남긴다.
      const r = bw / cvW;
      if(typeof camFX === 'number') camFX = camFX * r;
      if(typeof camFY === 'number') camFY = camFY * r;
    }
    if(window.__cvDiag){ (window.__cvLog||(window.__cvLog=[])).push(
        {t:Math.round(performance.now()), bw, bh, from:cvW+'x'+cvH}); }
    cvW=bw; cvH=bh; cv.width=bw; cv.height=bh;
    if(typeof camFX === 'number') camFX = Math.max(0, Math.min(cvW, camFX));
    if(typeof camFY === 'number') camFY = Math.max(0, Math.min(cvH, camFY));
  }
  // 스코어보드(.sb)가 캔버스 위에 오버레이 — 그 높이만큼 상단 마진 확보
  const sbH = topOverlayHCss();          // v51: 보이는 오버레이(경기중 #game-hud / 로비 .sb)
  const sbDev = Math.ceil(sbH * dpr);
  /* ⚠ v185: 선수 **이름표**는 스프라이트 위에 그려진다. 스프라이트만 기준으로 여백을 잡으면
     외야수 이름표가 HUD(스코어·SBO)를 파고든다(실측). 라벨 높이만큼 더 확보한다.
     라벨은 약 20px(CSS) 이므로 dpr 을 곱해 더한다. */
  /* 라벨(약 22px) + 스프라이트 상반신 여유(약 20px).
     여백은 '필드 기하'에만 걸리는데 스프라이트는 그 위로 솟는다.
     둘을 더하지 않으면 우측 외야수가 HUD 아래에 반쯤 묻힌다(실측). */
  /* 라벨(약 22px) + 스프라이트 상반신 여유(약 20px).
     여백은 '필드 기하'에만 걸리는데 스프라이트와 그 위 라벨은 그 위로 솟는다.
     ⚠ 이보다 더 키울 근거는 없다 — fillText 후킹 실측 결과 라벨 11개가 모두
       HUD(우상단 x328~424 · y0~112) 밖에 그려진다(우익수 라벨 322,225).
       v185 초판에서 68px 까지 키웠던 것은 스크린샷 오독에 따른 과잉 조치였다. */
  const LABEL_H = Math.ceil(42 * dpr);
  let MARGIN_TOP = sbDev + LABEL_H + Math.max(18, Math.round(bh*0.02));
  /* ⚠ v187: `.gctrl`(배속·스킵 바)은 **.field-w 안의 하단 오버레이**다.
     그 높이를 빼지 않으면 포수·타자 스프라이트가 바 뒤로 잘린다(사용자 보고).
     라벨/스프라이트가 아래로도 솟으므로 여유를 더한다. */
  const _gc = document.querySelector('#s-game .gctrl');
  const gcDev = _gc ? Math.ceil(_gc.getBoundingClientRect().height * dpr) : 0;
  let MARGIN_BOT = gcDev + Math.ceil(16 * dpr) + Math.max(40, Math.round(bh*0.04));
  /* ⚠ v186: 여백은 **절대값**(HUD 높이 등)이라 화면이 작아지면 비율이 폭증한다.
     중계창을 끝까지 올려 필드가 280px 가 되면 MARGIN_TOP 이 캔버스의 58% 를 먹어
     맞춤 계산이 무너지고 구장 위가 잘리며 아래에 초록 공백이 남았다(실측).
     여백 합이 캔버스의 55% 를 넘지 않도록 비례 축소한다. */
  const marginCap = Math.round(bh * 0.55);
  if(MARGIN_TOP + MARGIN_BOT > marginCap){
    const k = marginCap / (MARGIN_TOP + MARGIN_BOT);
    MARGIN_TOP = Math.round(MARGIN_TOP * k);
    MARGIN_BOT = Math.round(MARGIN_BOT * k);
  }
  // 폭 제약: 구장 좌우 끝단(펜스~펜스)이 반드시 화면 안에 들어오도록 여유를 둔다.
  //   (기존 0.92/0.86은 구장이 화면을 꽉 채워 좌우 끝이 잘릴 수 있었다)
  const fieldRatio = (cw<620) ? 0.88 : 0.82;
  const scaleByW = fieldRatio * bw / BG_FIELD_W;
  // 높이 제약: 스코어보드 아래 ~ 포수 아래까지의 사용가능 높이에 외야~포수 수직 범위가 들어가도록
  const usableH = Math.max(120, bh - MARGIN_TOP - MARGIN_BOT);
  const scaleByH = usableH / (BG_PLAYER_BOT - BG_PLAYER_TOP);
  /* ⚠ v190: 폭이 넓은 화면(PC)에서는 `scaleByW` 가 커서 min 을 취해도
     선수 범위가 세로에 다 들어가지 않는 경우가 있었다(실측: 스프라이트 상단 −59px).
     세로 제약을 **반드시** 지키도록 scaleByH 를 상한으로 명시한다. */
  // Calibrate every stadium using its real home/CF/LF/RF image coordinates.
  // Reference photo: LF/RF span ~86% width, CF→home spans ~56% height.
  // Preserve image aspect ratio; the tighter axis wins on unusual screens.
  /* ══ v198: 프레이밍 기준 높이를 전술창에서 분리한다 ══════════════════════
     [버그] "투수 차례가 되면 줌인/아웃 비율이 변경된다"(사용자 보고).
     [원인] 여기서 `visH`(= 지금 실제로 보이는 필드 높이)로 defaultScale 을 잡았다.
       투수 차례에는 투구 선택 전술창이 열린 채 반이닝 내내 유지되므로
       노출 높이가 통째로 줄고, 그대로 bgScale·vS 가 줄어 구장과 선수가 같이 축소됐다.
       실측(전술창 닫힘 → 열림):
         320×568  bgScale 0.874 → 0.427 (−51%)   1루 베이스패스 159.5 → 77.8 px
         360×640  bgScale 0.990 → 0.582 (−41%)   180.6 → 106.2 px
         768×1024 bgScale 2.112 → 1.996 (−5.5%)
       세로가 제약이 아닌 폭(390~430)에서도 _viewZoomMin 이 1.243 → 0.993 으로 움직여
       사용자가 축소해 둔 상태에서는 표시 배율이 150% → 124% → 103% 로 저절로 바뀌었다.
     [조치] 화면 배율(bgScale)은 **레이아웃과 무관한 기준 높이**로만 계산한다.
       기준 = 캔버스 버퍼 높이(뷰포트별 고정, layoutGame 의 canvasMaxFieldH) − .gctrl.
       전술창이 열고 닫혀도 세계의 크기는 그대로고, 대신 카메라가 팬해서 홈플레이트를
       노출 영역 안에 유지한다(camIdlePoint 는 계속 `_coverFieldH` 를 본다).
       공백 금지 계약은 그대로다 — cover 하한(_viewZoomMin)은 아래에서 **실제 노출
       높이**로 계산하므로, 전술창이 열려도 맵 바깥이 드러나지 않는다.
     ⚠ 여기에 다시 visH 를 넣지 말 것. 그 순간 이 버그가 되돌아온다. */
  /* 기준 = 캔버스 버퍼 높이 − 하단 바(.gctrl).
     캔버스 높이는 layoutGame 이 뷰포트별 고정 최대치(canvasMaxFieldH)로 미리 잡아 두므로
     전술창 상태와 무관하다. 그 값에서 불투명 하단 바만 빼면 **전술창이 닫혔을 때의
     노출 높이**와 정확히 같다 → v197 의 기본 프레이밍을 그대로 유지하면서
     전술창이 열려도 배율이 변하지 않는다. */
  const frameH=Math.max(2, bh - gcDev);
  const spanX=(FHOME.rf.x-FHOME.lf.x)*BG_IMG_SCALE_X;
  const spanY=(PLATE.y-FHOME.cf.y)*BG_IMG_SCALE_Y;
  let defaultScale=Math.min(bw*0.86/spanX,frameH*0.56/spanY);
  // At 150% the complete formation must fit, including head/foot pixels.
  // On short landscape canvases shrink the formation to preserve HUD space.
  const hudH=topOverlayHCss()*dpr;
  const projectedHead=100*SPR_K*BG_SPR_K*BG_SPR_REF;   // v240: 선수 크기 기준(fy 를 타지 않는다)
  const rightDepth=(PLATE.y-FHOME.rf.y)*BG_IMG_SCALE_Y+projectedHead;
  const room=Math.max(frameH*0.25,frameH*0.82-hudH-8*dpr);
  defaultScale=Math.min(defaultScale,room/rightDepth);
  /* 원본이 이 화면비에 비해 작으면 cover 가 우선한다.
     ⚠ v198: 여기서도 기준 높이는 frameH 다. visH 를 쓰면 전술창이 열릴 때 이 항이
       binding 이 되어 배율이 다시 흔들린다(320×568 실측에서 실제로 그랬다).
       '빈 여백 금지'의 실질 보증은 refreshViewZoomBounds() 의 _viewZoomMin 이며,
       그쪽은 계속 실제 노출 높이(_coverFieldH)를 본다. */
  const coverScale=Math.max(bw/BG_W,frameH/BG_H);
  defaultScale=Math.max(defaultScale,coverScale);
  let baseScale=defaultScale/CAM_IDLE_ZOOM;
  const refBH=frameH;
  _baseScale=baseScale;

  // 정적 맵은 '100% 경기 프레이밍' 좌표에 둔다. 실제 사용자/타구 줌은 drawScene 합성 단계에서만 적용.
  bgScale=baseScale;
  refreshViewZoomBounds();
  vSx=bgScale * BG_IMG_SCALE_X;
  vSy=bgScale * BG_IMG_SCALE_Y;
  vS=bgScale * BG_SPR_REF;   // v240: √(vSx·vSy) 였다 — 세로 보정(fy)이 선수 · 공 크기를 키우지 않게 표의 값으로

  const _imgW=BG_W * bgScale, _imgH=BG_H * bgScale;
  bgX=Math.round((bw - _imgW) / 2);
  // 가상 72% 필드 중앙에 고정 → 실제 필드가 공격/수비 전술창 때문에 변해도 맵 좌표는 그대로.
  bgY=Math.round((refBH - _imgH) / 2);
  // engine PLATE 좌표 정렬 (가로=sclX, 세로=sclY)
  vX = Math.round(bgX + BG_PLATE_X*bgScale - 274*vSx);
  vY = Math.round(bgY + BG_PLATE_Y*bgScale - 332*vSy);
  // idle 상태에서는 레이아웃 높이가 변해도 자동 카메라 중심을 같은 맵 기준점에 정확히 고정한다.
  if(_camIdleOn && _cdur<=0 && cvW){
    const ip=camIdlePoint(); camFX=ip.x; camFY=ip.y;
    _camTgtX=camFX; _camTgtY=camFY; _camTgtZ=idleZoom(); camZoom=idleZoom();
  }
  ctx.imageSmoothingEnabled=false;
  bakeField();
  return true;
}

// ════════════ 렌더 루프 ════════════
/* v215 [지시 ⑧]: 그림자가 **고도를 거의 알려 주지 않았다.**
   호출부는 `drawShadow(b.x, b.y, 3.0 + b.z*0.05)` 하나뿐이라 z=5 에서 반지름이 8% 커질 뿐이고
   알파는 0.30 고정이었다. 공이 떠 있는지 붙어 있는지 화면에서 구분이 안 된다.
   뜰수록 **넓고 옅게**, 붙을수록 **좁고 진하게** — 이 대비가 바운드를 읽히게 한다.
   ⚠ 호출부가 하나뿐이라(공 전용) 부작용 범위가 없다. 선수에게는 그림자가 없다. */
function drawShadow(x,y,rx,z){
  const _z = z || 0;
  const a = Math.max(0.10, 0.36 - Math.min(0.24, _z*0.013));
  ctx.fillStyle='rgba(0,0,0,'+a.toFixed(3)+')';
  ctx.beginPath();
  ctx.ellipse(TX(x),TY(y),Math.max(0.1,rx*vS),Math.max(0.1,rx*0.45*vS),0,0,7); ctx.fill();
}
/* v200: 이름표 팀 구분.
   양 팀이 같은 카드 풀을 쓰므로 수비수와 타자가 같은 이름으로 동시에 뜬다
   (실측 90초에 12건: batter+cf, cf+r0, batter+r1). 어느 편인지 색으로 즉시 구분한다.
   공격(주자·타자)=따뜻한 금색 / 수비=차가운 청색.
   v203: 구분은 유지하되 **선이 아니라 면**으로 준다(아래 참조). */
/* v203: 이름표 팀 구분. 테두리(선)는 글자를 가려 뺐고, **아주 옅은 색면**만 덧입힌다.
   기본 칩(rgba(8,12,22,0.66)) 위에 얹히므로 알파를 낮게 둬야 글자 대비가 안 떨어진다. */
const LBL_ATK_BG='rgba(120,88,16,0.34)', LBL_DEF_BG='rgba(22,58,104,0.34)';
let _lblView=null;   // v216: drawScene 이 매 프레임 채우는 현재 카메라 변환(로컬 → 디바이스)
function drawLabel(text, x, y, screenDy, side){
  // 가독성 강화: 폰트 크기/외곽선 최소값 보장, 한글 시스템 폰트 우선
  const fs = Math.max(6, Math.round(6.5*vS));
  const lw = Math.max(1.4, 2.0*vS);
  ctx.font=`800 ${fs}px "Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",system-ui,sans-serif`;
  ctx.textAlign='center'; ctx.textBaseline='alphabetic'; ctx.lineJoin='round';
  ctx.lineWidth=lw; ctx.strokeStyle='rgba(0,0,0,0.96)';
  const px=Math.round(TX(x));
  let py=Math.round(TY(y) + (screenDy||0));   // screenDy: 화면 픽셀 오프셋(음수=위)
  const tw=ctx.measureText(text).width, padX=Math.max(2,fs*0.30), padY=Math.max(1.5,fs*0.18);
  // v51: 보이는 상단 오버레이(경기중 #game-hud / 로비 .sb)와 '가로로 겹치는' 라벨만 아래로 클램프.
  //   기존엔 경기 중 숨겨진 .sb 를 참조해 클램프가 아예 동작하지 않았고(우익수 이름이 HUD에 묻힘),
  //   전체 클램프는 중견수처럼 HUD와 무관한 라벨까지 끌어내려 스프라이트에서 떨어뜨린다.
  /* ⚠ v188: 예전엔 '라벨 폭 + 여유' 라는 **근사치**로 겹침을 판정해 경계에서 빗나갔다.
     실측 결과 HUD 두 박스 사이 틈(68~72px)에 라벨이 그대로 노출됐다.
     이제 **실제로 그릴 칩 사각형**을 먼저 만들고 그것과 오버레이의 교차를 본다.
     겹치면 칩 상단이 오버레이 바로 아래에 오도록 py 를 옮긴다. */
  const _padX = Math.max(2, fs*0.30), _padY = Math.max(1.5, fs*0.18);
  const chipRect = ()=>({ x:px-tw/2-_padX, y:py-fs-_padY*0.4,
                          w:tw+_padX*2,    h:fs+_padY*1.4 });
  const _ovs = visibleTopOverlays();
  /*  ⚠ v216 [좌표계 불일치 교정] 칩(chipRect)은 **로컬(맵) 좌표**이고 HUD 는 **디바이스 좌표**다.
      v188 은 둘을 그대로 비교해 150% 기본 시점에서 클램프가 죽어 있었다 — 우익수 이름이 HUD 뒤에
      숨었다(360 프로·710 공터 실측). drawScene 이 남긴 변환으로 칩을 디바이스 좌표로 옮겨 비교하고,
      밀어낼 양은 다시 로컬로 나눠 준다. */
  const _V=_lblView||{z:1,fx:0,fy:0,px:0,py:0};
  const _dx=x=>_V.fx+_V.z*(x-_V.fx)+_V.px, _dy=y=>_V.fy+_V.z*(y-_V.fy)+_V.py;
  for(const o of _ovs){
    const kx = cvW / o.crW, ky = cvH / o.crH;
    const oL = o.leftCss*kx, oR = o.rightCss*kx, oB = o.bottomCss*ky;
    const c = chipRect();
    const dL=_dx(c.x), dR=_dx(c.x+c.w), dT=_dy(c.y);
    if(dR <= oL || dL >= oR) continue;           // 가로로 안 겹치면 통과
    if(dT >= oB) continue;                        // 이미 오버레이 아래면 통과
    py += Math.ceil((oB - dT)/Math.max(0.001,_V.z)) + 3;   // 칩 상단을 오버레이 바로 아래로(로컬 px)
  }
  /* v188 진단 훅 — 활성화되면 클램프 판정 과정을 기록한다(검증 전용, 평소엔 비활성). */
  if(window.__lblTrace){
    const c2 = chipRect();
    window.__lblTrace.push({t:String(text), px, py,
      top:Math.round(c2.y), left:Math.round(c2.x), right:Math.round(c2.x+c2.w),
      ov:_ovs.map(o=>({L:Math.round(o.leftCss*(cvW/o.crW)),
                       R:Math.round(o.rightCss*(cvW/o.crW)),
                       B:Math.round(o.bottomCss*(cvH/o.crH))}))});
  }
  if(floats.length){
    const chip = chipRect();
    for(const f of floats){
      const box = c9CallBounds(f, ctx);
      if(chip.x < box.x+box.hw && chip.x+chip.w > box.x-box.hw &&
         chip.y < box.y+box.hh && chip.y+chip.h > box.y-box.hh-box.rise) return;
    }
  }
  // 가독성: 텍스트 뒤 반투명 어두운 칩 (겹쳐도 분리되어 보이도록)
  const rx=px-tw/2-padX, ry=py-fs-padY*0.4, rw=tw+padX*2, rh=fs+padY*1.4, rr=Math.min(rh*0.5,fs*0.45);
  ctx.fillStyle='rgba(8,12,22,0.66)';
  ctx.beginPath();
  ctx.moveTo(rx+rr,ry); ctx.arcTo(rx+rw,ry,rx+rw,ry+rh,rr); ctx.arcTo(rx+rw,ry+rh,rx,ry+rh,rr);
  ctx.arcTo(rx,ry+rh,rx,ry,rr); ctx.arcTo(rx,ry,rx+rw,ry,rr); ctx.closePath(); ctx.fill();
  /* v203: 팀 구분 **테두리**는 뺀다(사용자 보고: "시인성이 너무 안 좋음").
     v200에서 동명이인을 구분하려고 넣었는데, 작은 칩 둘레에 1px 유채색 선이 들어가니
     글자와 경쟁해 오히려 이름이 안 읽힌다. 구분은 칩 배경 색조로만 준다 —
     선이 아니라 면이라 글자를 건드리지 않는다. */
  if(side){
    ctx.fillStyle=(side==='atk')?LBL_ATK_BG:LBL_DEF_BG;
    ctx.fill();
  }
  ctx.fillStyle='#fff'; ctx.fillText(text, px, py);
}
function drawBat(){
  const b=SC.batter; if(!b.vis) return;
  if(Math.abs(b.x-PLATE.x)>46 || Math.abs(b.y-PLATE.y)>46) return;
  const ang = -0.85 + b.sw*2.5;          // 대기 → 스윙
  ctx.save();
  ctx.translate(TX(b.x)+6*vS, TY(b.y)-9*vS);
  ctx.rotate(ang);
  ctx.fillStyle='#c8904c'; ctx.fillRect(0,-1.6*vS, 17*vS, 3.4*vS);
  ctx.fillStyle='#a06a2c'; ctx.fillRect(14*vS,-2.2*vS, 4*vS, 4.6*vS);
  ctx.restore();
}
function drawBall(){
  const b=SC.ball; if(!b.vis) return;
  /* v249 [사용자 지시] '수비수가 공을 갖고 다닐 때 선수 아래에 공이 따라다닌다' — 쥔 공(_held)은 발밑 좌표를 따라가므로 그리면 발밑에 붙는다.
     쥔 공은 글러브 안에 있다 — 그리지 않는다(날아가는 순간 ballArc/throwArc 가 소유권을 풀고 다시 보인다). */
  if(b._held && b.z < 0.5) return;
  const lift=b.z*vS;
  drawShadow(b.x, b.y, 2.2 + b.z*0.08, b.z);   // v249: 공을 줄인 만큼 그림자도 · v215 [⑧]: 뜰수록 넓고 옅게
  const x=TX(b.x), y=TY(b.y)-lift;
  if(BALL_IMG_OK){
    // asset_4 공 이미지 사용. 기존 네모 덩어리(6.6*vS)보다 다소 작게.
    const size=3.6*vS, h=size/2;   // v249: '공이 너무 크다' — 5.4 → 3.6(선수 키의 약 1/14)
    ctx.save();
    ctx.imageSmoothingEnabled=true;
    ctx.drawImage(BALL_IMG, x-h, y-h, size, size);
    ctx.restore();
  } else {
    // 이미지 로드 전 폴백(기존 방식)
    const r=3.3*vS;
    ctx.fillStyle='#fafafa';
    ctx.fillRect(x-r,y-r,r*2,r*2);
    ctx.fillStyle='#c0392b';
    ctx.fillRect(x-r,y-r,r*0.66,r*0.66);
    ctx.fillRect(x+r*0.34,y+r*0.34,r*0.66,r*0.66);
  }
}

function drawScene(advanceCamera){
  if(cvW<2) return;
  if(window.__characterDiag)window.__characterRects=[];
  ctx.clearRect(0,0,cvW,cvH);
  /* v194: 화면 밖을 임의 풍경으로 채우지 않는다. 동시에 원본 맵이 visible field를 항상 cover하게 해 축소 여백도 금지한다. */
  ctx.fillStyle='#08101c'; ctx.fillRect(0,0,cvW,cvH);
  if(advanceCamera !== false) updateCamera();
  refreshViewZoomBounds(); // field-w clip 높이가 바뀌어도 같은 프레임에 cover 하한을 갱신
  ctx.save();
  const _layoutComp = layoutScaleCompNow();
  // 레이아웃 스케일 보정 중에도 실제 drawZoom이 cover 하한 아래로 내려가 여백을 만들지 않게 역보정한다.
  const _viewZoom = Math.max(effectiveViewZoom(), _viewZoomMin / Math.max(0.001,_layoutComp));
  const _drawZoom = _viewZoom * _layoutComp;
  /* 사용자 줌이 cover 하한에 가까워질수록 자동 카메라 중심에서 원본 맵 중심/현재 visible field 중심으로
     부드럽게 이동한다. 최저 배율에서도 원본 맵이 visible field를 완전히 덮으므로 여백은 없다. */
  /* v238: 자동 카메라(사용자 팬 0)는 v237 과 한 픽셀도 다르지 않게 한다 — 두 단계.
     ① v237 의 식 그대로: 옛 그림 중심으로 섞고(fullBlend) 옛 그림 범위로 가장자리를 보정한다. 월드가 준비됐으면 사용자 팬을 빼고 자동 몫만 본다.
        옛 그림이 화면보다 작아지는 배율(월드가 있을 때만 생긴다)에서는 옛 그림을 그 축의 가운데에 둔다 — 옛 하한(꼭 맞게 덮음 = 가운데)에서 끊김 없이 이어진다.
     ② 사용자 팬을 더한 전체를 그림이 덮는 범위(_map* — 월드)로 막는다. 월드가 없으면 ① 이 곧 v237 의 보정 전체다(_autoZoomFloor = 옛 _viewZoomMin). */
  const _iz=idleZoom();
  const idleManual=Math.max(_autoZoomFloor, _iz * userZoom);
  const den=Math.max(0.001, _iz - _autoZoomFloor);
  const fullBlend=Math.max(0,Math.min(1,(_iz-idleManual)/den));
  const _oL=bgX, _oT=bgY, _oR=bgX + BG_W*bgScale, _oB=bgY + BG_H*bgScale;
  const mapCX=(_oL+_oR)*0.5, mapCY=(_oT+_oB)*0.5;
  const centeredX=camFX + _drawZoom*(mapCX-camFX);
  const centeredY=camFY + _drawZoom*(mapCY-camFY);
  let autoPanX=(cvW*0.5-centeredX)*fullBlend;
  /* v195: 최대 축소에서 맵은 실제 노출 영역(gctrl 위) 중앙에 맞춘다. */
  let autoPanY=(Math.max(2,_coverFieldH||_visibleFieldH)*0.5-centeredY)*fullBlend;
  /* 원본 맵 가장자리가 검은 바탕을 노출하지 않도록 필요한 만큼만 팬을 보정한다.
     v194의 동적 cover 하한 때문에 정상 범위에서는 항상 어느 축이든 충분히 덮을 수 있다. */
  /* v254 [사용자 지시] '맵 바깥쪽 영역이 보이는 것이 여전함' — 가장자리 보정이 HUD 윗변(_coverFieldH)까지만 막아, 최대 축소 · 팬에서 반투명 HUD 뒤(306~648 캔버스 px)가 비었다.
     v248 의 cover 하한(refreshViewZoomBounds = cvH)과 같은 높이로 막는다. */
  const visH=Math.max(2,cvH);
  const _mL=bgX + _mapX0*bgScale, _mT=bgY + _mapY0*bgScale, _mR=_mL + _mapW*bgScale, _mB=_mT + _mapH*bgScale;
  {
    /* v241 [사용자 지시 32차] "맵은 중앙부 1타일이 아닌 주변부를 포함한 9타일 모두를 볼 수 있도록"
       자동 카메라(기본 시점 · 타구 줌아웃)의 가장자리 보정이 월드가 있어도 **옛 틀**(가운데 한 칸) 경계를 썼다 — 줌아웃하면 화면이 틀 안으로 밀려
       주변부가 안 보였고(위가 막혀 아래로만 넓어졌다), 그래서 v237 과 픽셀이 같았다. 월드가 있으면 월드 경계로 막는다. */
    const prePanX=(_mapWide ? 0 : userPanX)+autoPanX, prePanY=(_mapWide ? 0 : userPanY)+autoPanY;
    const eL=_mapWide?_mL:_oL, eR=_mapWide?_mR:_oR, eT=_mapWide?_mT:_oT, eB=_mapWide?_mB:_oB;
    const mapL=camFX + _drawZoom*(eL-camFX) + prePanX;
    const mapR=camFX + _drawZoom*(eR-camFX) + prePanX;
    const mapT=camFY + _drawZoom*(eT-camFY) + prePanY;
    const mapB=camFY + _drawZoom*(eB-camFY) + prePanY;
    if(mapR-mapL >= cvW-1){
      if(mapL>0) autoPanX-=mapL;
      else if(mapR<cvW) autoPanX+=cvW-mapR;
    } else if(_mapWide) autoPanX+=cvW*0.5-(mapL+mapR)*0.5;
    if(mapB-mapT >= visH-1){
      if(mapT>0) autoPanY-=mapT;
      else if(mapB<visH) autoPanY+=visH-mapB;
    } else if(_mapWide) autoPanY+=visH*0.5-(mapT+mapB)*0.5;
  }
  if(_mapWide){
    const pX=userPanX+autoPanX, pY=userPanY+autoPanY;
    const wL=camFX + _drawZoom*(_mL-camFX) + pX, wR=camFX + _drawZoom*(_mR-camFX) + pX;
    const wT=camFY + _drawZoom*(_mT-camFY) + pY, wB=camFY + _drawZoom*(_mB-camFY) + pY;
    let _edgeX=0, _edgeY=0;
    if(wR-wL >= cvW-1){
      if(wL>0) _edgeX=-wL;
      else if(wR<cvW) _edgeX=cvW-wR;
    }
    if(wB-wT >= visH-1){
      if(wT>0) _edgeY=-wT;
      else if(wB<visH) _edgeY=visH-wB;
    }
    /* 끄는 동안에는 가장자리 보정을 사용자 팬에 되적는다 — 넓어진 한계(panLimits) 때문에 가장자리 밖으로 쌓인 팬이
       되돌아올 때 '안 움직이는 구간' 이 되지 않게. 끌지 않을 때는 그 프레임에만 보정한다. */
    if(_panDragging){ userPanX+=_edgeX; userPanY+=_edgeY; }
    else { autoPanX+=_edgeX; autoPanY+=_edgeY; }
  }
  if(window.__viewDiag){
    const px=userPanX+autoPanX, py=userPanY+autoPanY;
    window.__viewState={t:Math.round(performance.now()),view:_viewZoom,draw:_drawZoom,visH,visibleFieldH:_visibleFieldH,coverFieldH:_coverFieldH,
      mapL:camFX+_drawZoom*(_mL-camFX)+px,
      mapR:camFX+_drawZoom*(_mR-camFX)+px,
      mapT:camFY+_drawZoom*(_mT-camFY)+py,
      mapB:camFY+_drawZoom*(_mB-camFY)+py,
      wide:_mapWide, min:_viewZoomMin, floor:_autoZoomFloor, uz:userZoom, panX:px, panY:py,
      bgL:camFX+_drawZoom*(bgX-camFX)+px, bgT:camFY+_drawZoom*(bgY-camFY)+py, bgK:bgScale*_drawZoom};   // v238: map* = 그림이 덮는 범위(월드가 준비되면 월드) · bg* = 옛 그림 자리
  }
  /*  v216: drawLabel 의 HUD 겹침 클램프가 이 변환을 알아야 한다 — 칩은 로컬 좌표, HUD 는 디바이스 좌표. */
  _lblView={z:_drawZoom, fx:camFX, fy:camFY, px:userPanX+autoPanX, py:userPanY+autoPanY};
  ctx.translate(userPanX+autoPanX,userPanY+autoPanY);
  if(Math.abs(_drawZoom-1)>0.0005){ ctx.translate(camFX,camFY); ctx.scale(_drawZoom,_drawZoom); ctx.translate(-camFX,-camFY); }
  /* v238: 배경 — 고해상도 층이 준비됐으면 월드 → 중앙 원본 → 상세층(06-maps · 옛 그림 좌표에 놓는다 · 카메라 변환은 위에서 이미 걸렸다).
     아니면 기본 그림 한 장(v237 과 같은 호출). 선수 · 공 · 효과는 이 아래에서 예전 그대로 그린다. */
  if(_mapWide && C9Maps.draw(ctx, STADIUM_KEY, {bgX, bgY, bgScale, drawZoom:_drawZoom, cssRatio:_cvCssRatio,
       fx:camFX, fy:camFY, px:userPanX+autoPanX, py:userPanY+autoPanY, cvW, cvH:visH})){
    if(C9Maps.lite && C9Maps.lite(STADIUM_KEY) && STADIUM && STADIUM.complete && STADIUM.naturalWidth>0){   // v241: 문서 안 전체보기 판 + 기본 그림
      ctx.imageSmoothingEnabled=true; ctx.imageSmoothingQuality='high';
      ctx.drawImage(STADIUM,0,0,STADIUM.naturalWidth,STADIUM.naturalHeight,bgX,bgY,BG_W*bgScale,BG_H*bgScale);
    }
    ctx.imageSmoothingEnabled=false;
  } else if(STADIUM && STADIUM.complete && STADIUM.naturalWidth>0){
    ctx.imageSmoothingEnabled=true; ctx.imageSmoothingQuality='high';
    ctx.drawImage(STADIUM,0,0,STADIUM.naturalWidth,STADIUM.naturalHeight,
                  bgX,bgY,BG_W*bgScale,BG_H*bgScale);
    ctx.imageSmoothingEnabled=false;
  }
  const _c9StandVisible = C9StadiumPack.draw(ctx,STADIUM_KEY);
  drawEmptyFieldFenceR3(_drawZoom,'back');
  drawEmptyFieldMarkingsR3(_drawZoom);
  // 액터 수집 후 y정렬
  const list=[];
  FIELDER_IDS.forEach(id=>{ const a=SC.fielders[id]; a._team=SC.defTeam; a._role='fielder'; a._id=id; a._lbl=a.name; list.push(a); });
  // 주자 수집: 실제 주자 우선, 같은 위치(겹침)의 임시 주자는 제외해 '루상 1명'을 시각적으로 보장.
  const runnerActors=[];
  if(SC.batter.vis){ SC.batter._team=SC.atkTeam; SC.batter._role='plain'; SC.batter._lbl=SC.batter.name; SC.batter._keep=false; runnerActors.push(SC.batter); }   // 타자 먼저(주루 중 우선 표시)
  SC.runners.forEach(r=>{ if(r.vis){ r._team=SC.atkTeam; r._role='plain'; r._runner=true; r._lbl=r.name||''; r._keep=true; runnerActors.push(r); } });   // 실제 루상 주자: 항상 표시
  SC.tempRunners.forEach(r=>{ if(r.vis){ r._team=SC.atkTeam; r._role='plain'; r._runner=true; r._lbl=r.name||''; r._keep=false; runnerActors.push(r); } });
  // 중복 제거 원칙(간헐적 '루 앞 주자 사라짐' 방지):
  //   같은 인물이 '실제 주자'와 '임시 주자'로 이중 표시되는 경우만 제거한다(인계 순간의 겹침).
  //   좌표 근접만으로 지우면(구 로직) 서로 다른 주자가 베이스 근처에 몰릴 때 멀쩡한 주자가 사라진다.
  const dedup=[];
  for(const r of runnerActors){
    if(r.run || r._keep){ dedup.push(r); continue; }   // 주루 중 또는 실제 주자면 무조건 표시
    let dup=false;
    for(const k of dedup){
      if(!k._keep) continue;
      const sameName = (r._lbl||'') !== '' && (r._lbl||'') === (k._lbl||'');
      if(sameName && Math.abs(r.x-k.x)<26 && Math.abs(r.y-k.y)<26){ dup=true; break; }   // 동일 인물 이중 표시만 제거
    }
    if(!dup) dedup.push(r);
  }
  dedup.forEach(r=>list.push(r));
  // 그리기 순서: 기본은 y(원근) 정렬. 단 '실제 루상 주자(_keep)'는 베이스가 마운드·야수와
  //   가까운 구장에서 투수/야수 스프라이트에 가려지지 않도록 항상 맨 위에 그린다.
  //   (주자는 베이스 정확한 위치에 고정하되, 시각적으로 가려지는 것만 방지)
  if(typeof C9MG!=='undefined') C9MG.scene(ctx,list);   // v266 미니게임: 반지 · 벤치 군중(가짜 액터)
  list.sort((p,q)=>{
    const pk = p._keep ? 1 : 0;
    const qk = q._keep ? 1 : 0;
    if(pk !== qk) return pk - qk;   // 루상 주자(_keep)를 가장 나중에(위에) 그림
    return p.y - q.y;               // 그 외에는 원근(y) 순서
  });
  for(const a of list){ if(a._mgDraw) a._mgDraw(ctx); else drawSprite(a, a._role); }
  Try6.fireLayer(ctx);
  drawEmptyFieldFenceR3(_drawZoom,'front');
  drawParkEntryR4();
  if (_c9StandVisible || !C9StadiumPack.has(STADIUM_KEY)) C9Cheer.draw(ctx,STADIUM_KEY);
  /* v200: 같은 팀에 같은 이름이 둘 이상 보이면(덱이 타자 4장이라 4타석마다 같은 카드가
     다시 타석에 서는데 앞선 타석의 주자가 아직 루상에 있는 경우) 이름표만으로는
     "한 선수가 출루 중인데 동시에 타석에 서 있는" 것처럼 읽힌다.
     표시상으로라도 서로 다른 선수임이 드러나게 순번 표식을 붙인다.
     ⚠ 근본적으로는 라인업 구성(타자 4명)의 문제다. 모델을 바꾸려면 별도 결정이 필요하다. */
  const _dupMark={};
  {
    const seen={};
    for(const a of list){
      if(!a._lbl) continue;
      const side=(a._role==='fielder')?'d':'a';
      const k=side+'|'+a._lbl;
      (seen[k]=seen[k]||[]).push(a);
    }
    const MARK=['','②','③','④'];
    for(const k in seen){
      const arr=seen[k];
      if(arr.length<2) continue;
      arr.forEach((a,i)=>{ _dupMark[a._slot||a._id||a.id||('x'+i)] = MARK[Math.min(i,3)]; });
    }
  }
  for(const a of list){
    if(!a._lbl || (a===SC.batter && Try6.trailVisible())) continue;
    // 라벨을 스프라이트 '머리 꼭대기' 바로 위에 붙인다(화면 픽셀 기준).
    //   기존엔 논리좌표 고정 오프셋(-38)이라 줌 레벨에 따라 라벨이 머리에서 멀리 떴다.
    //   머리 높이 ≈ dh*0.93, 여기에 폰트 절반 + 소량 간격만 띄워 거리를 절반 이하로 줄인다.
    // v51: BG_SPR_K(구장별 스프라이트 배율) 누락 버그 수정.
    //   공터(sprK:2)는 스프라이트를 2배로 그리는데 오프셋은 1배라 라벨이 몸통에 박혔다.
    //   프레임 높이도 포지션마다 다르므로(타자 ~120, 야수 ~95) 고정 100 대신 실측치 사용.
    const _fh = a._fh || 100;
    /* v199: 포수 이름표만 캐릭터 **아래**에 붙인다.
       포수는 홈플레이트 바로 뒤에 서고 타자는 그 위에 겹쳐 서므로,
       포수 머리 위 라벨이 타자 몸통을 가린다(사용자 보고).
       포수 아래는 백스톱 쪽이라 가릴 것이 없다. */
    const below = (a._id||a.id)==='catcher';
    const headDy = below
      ? Math.max(9, 9*vS) + Math.max(4,4*vS)
      : (a._labelDy ?? (-(_fh * vS * SPR_K * BG_SPR_K) - Math.max(4,4*vS)));
    const _mk=_dupMark[a._slot||a._id||a.id];
    drawLabel(a._lbl+(_mk||''), a.x, a.y, headDy, a._role==='fielder' ? 'def' : 'atk');
  }
  drawBall();
  const _ballOver = majorBallPoint();   // v266: A급 장면 아래로 지나가는 날아가는 공의 화면 위치(카메라 적용 뒤)
  drawSparks();   // v210: 홈인 폭죽 (액터 위, 텍스트 아래)
  drawFloats();   // C급: 필드 좌표 (액터 위)
  ctx.restore();
  drawFx();       // A급: v12 스타디움 보드 · 골든 윙 · 히어로 컷인 (카메라 밖, 화면 고정)
  majorBallOver(_ballOver);
  drawBanner();   // B급: 중앙 코드 배너 (카메라 밖)
  drawFullCount(); // 풀카운트: 히어로 컷인 (카메라 밖)
}
/* v266: 홈런 보드(점수판 아래 위쪽 띠)는 담장을 넘어가는 타구가 지나가는 자리다 — 실측 390×844 에서 보드 진행 34~40% 동안 공이 보드 뒤로 숨었다.
   A급 장면이 떠 있는 동안 날고 있는 공(z>0.5)만 장면 위에 같은 위치 · 크기로 한 번 더 그린다(연출 디자인은 그대로). */
function majorBallPoint(){
  const b=SC.ball;
  if(!curFx || !b || !b.vis || b.z<=0.5 || !BALL_IMG_OK) return null;
  const m=ctx.getTransform(), x=TX(b.x), y=TY(b.y)-b.z*vS;
  return {x:m.a*x+m.c*y+m.e, y:m.b*x+m.d*y+m.f, h:1.8*vS*Math.hypot(m.a,m.b)};
}
function majorBallOver(p){
  if(!p || !curFx) return;
  ctx.save();
  ctx.setTransform(1,0,0,1,0,0); ctx.globalAlpha=1; ctx.imageSmoothingEnabled=true;
  ctx.drawImage(BALL_IMG, p.x-p.h, p.y-p.h, p.h*2, p.h*2);
  ctx.restore();
  curFx._ballOver=(curFx._ballOver||0)+1;
}
/* v241 [사용자 지시 32차] "PC에서 풀카운트, 홈런 등의 표시가 너무 큼. 다소 줄일 것."
   화면 고정 연출(A급 이미지 · B급 배너 · 풀카운트)은 캔버스 **폭의 비율**로 그린다 — PC 경기 기둥(656 ~ 900 CSS px)은 폰(390)보다 1.7 ~ 2.3배 넓어
   같은 비율이 훨씬 크게 보였다. PC 에서는 0.7배로, 아주 넓은 기둥에서는 CSS 폭 460px 기준으로 더 줄인다(폰은 그대로). */
function fxSizeK(){
  if(!(window.LayoutW && typeof LayoutW.is==='function' && LayoutW.is(600))) return 1;
  const css=cvW*(_cvCssRatio||0.5);
  return Math.max(0.4, Math.min(0.7, 460/Math.max(1,css)));
}
/* v266 A급(v12): 장면은 C9Major 가 그린다 — 보이는 경기 영역의 CSS 폭 기준 고정 비율(모바일 70/80% · 태블릿 50/70% · PC 35/50% · 710×800 50/60%),
   카메라 줌 · fxSizeK · 기기 배율과 무관. 메인 루프에서만 그리므로 스킵 · 중단 · 새 경기에서 같이 멈춘다. */
function drawFx(){
  pushedFx=null;
  if(curFx && !(window.C9Major && C9Major.draw(curFx))) curFx=null;
}
/* A급 시작 — 한 장면만 산다(새 장면이 앞 장면을 지운다). 스킵 중 · 같은 플레이에 이미 띄운 대표 연출이 있으면 띄우지 않는다.
   opt = {event, lead, who, force} */
function majorFx(key, opt){
  if(gameSkipped || inningSkip || !MAJOR_KEYS.has(key) || !window.C9Major) return null;
  const inst=C9Major.start(key, opt||{});
  if(!inst) return null;
  if(key==='fullcount'){ curFullCount=inst; curFx=null; }
  else { curFx=inst; curFullCount=null; }
  pushedFx=null;
  return inst;
}
/* 삼중살 확정(셋째 아웃) — 둘째 아웃에서 띄운 더블 플레이 날개가 같은 장면 안에서 트리플 플레이로 넘어간다(한 번만).
   앞부분이 없으면 트리플 플레이를 바로 띄운다. 타이머가 없어 스킵 · 중단 때 남지 않는다. */
function majorFxDecide(key, opt){
  if(curFx && curFx.key===key && curFx.lead && !curFx.released){ C9Major.release(curFx); return curFx; }
  return majorFx(key, Object.assign({}, opt||{}, {force:true}));
}
/* 삼중살 앞부분(더블 플레이 날개)의 시계를 셋째 아웃 예상 시각에 맞춘다(C9Major.pace) — 셋째 아웃 직전에 약 0.5초 멈춰 있던 날개가 계속 흐른다.
   셋째 아웃까지 = preMs(송구 전 남은 기다림 · 실제 ms) + 릴리스(throwFrom 과 같은 계산) + 비행(throwArc 와 같은 계산).
   어림이 어긋나면 모듈이 날아가기 직전에서 기다리거나(늦을 때) 그 자리에서 넘긴다(이를 때). */
function majorTpPace(inst, thrower, fromX, fromY, toX, toY, preMs, opt){
  if(!inst || !inst.lead || inst.released || !thrower || !window.C9Major || !C9Major.pace) return;
  try{
    const o=opt||{}, gs=gameSpeed>0 ? gameSpeed : 1;
    const d=dirOf(toX-fromX, toY-fromY);
    const key=actClipKey(thrower, o.kind||'throw', d!=null ? d : thrower.dir);
    const rel=key ? clipPhaseEndFrac(key, ['release','transfer'])*actWallMs(key, o.actMs||0, o.actK) : 0;
    const mps=o.mps || throwMps(actorStat(thrower), fielderRole(thrower._id||thrower.id));
    C9Major.pace(inst, Math.max(0, preMs||0) + rel + Math.max(16, travelMs(fromX, fromY, toX, toY, mps, 90)/gs));
  }catch(e){}
}
/* 병살 · 삼중살 연출이 A급을 직접 띄워도 되는가 — 대표 연출은 플레이당 하나, evalSpecialLive 우선순위를 따른다
   (끝내기 > 만루 홈런 > 사이클 > 홈런 > 역전 > 동점 > 삼자범퇴 > 삼중살 > 병살). 병살보다 위(동점 B급 포함)면 그쪽을 꼬리(applySpecial)에서 띄운다. */
function dpFxAllowed(event){
  const k=event && event.special;
  return !k || k==='doublePlay' || k==='triplePlay';
}
/* 판정 연출 정리 — 중단(stopLoop) · 새 경기 · 경기/이닝 스킵 · 결과 화면. 남은 A · B · C급 장면을 지운다. */
function cancelMatchFx(){
  curFx=null; pushedFx=null; curBanner=null; curFullCount=null; floats.length=0;
  try{ if(window.C9Major) C9Major.cancel(); }catch(e){}
}
// 풀카운트(3-2) — v12 3안 히어로 컷인. who = {batter, pitcher, userBats}: 우리 팀 선수(공격이면 타자 · 수비면 투수)의 얼굴.
function triggerFullCount(who){
  if(curFullCount) return;   // 이미 표시 중이면 중복 트리거 방지(전술선택 전/투구 후 재표시 차단)
  if(_fcShownThisAB) return;  // 이 타석에서 이미 풀카운트를 보여줬으면 재표시 안 함(타석당 1회 — 3-2 뒤 파울로 다시 뜨지 않는다)
  if(gameSkipped || inningSkip) return;
  /* v213 [#15]: 화면은 이 게임의 긴장 연출인데 **소리가 없었다.** 같은 소리가
     05-playback 의 replay 경로에 있지만 그 경로는 실제 경기에서 실행되지 않는다.
     트리거 안으로 옮겨 모든 호출부를 한 번에 덮는다(위 가드가 타석당 1회를 보장한다). */
  gameSfx('fullcount', {gain:0.9});
  _fcShownThisAB = true;
  majorFx('fullcount', {who});
}
function drawFullCount(){
  if(curFullCount && !(window.C9Major && C9Major.draw(curFullCount))) curFullCount=null;
}

// v7 판정 연출. 기본 C급 1안, B급 2안, 우리 팀의 성공 판정은 픽셀 스파크.
const C9_EVENT_FONT = '"CallupDisplay", "Noto Sans KR", sans-serif';
function c9EventCalm(){
  return typeof c9Reduced === 'function' && c9Reduced();
}
// 베이스 부근의 주자와 야수 이름표를 비켜 갑니다. 아웃 점멸 중에도 위치는 고정합니다.
function c9CallLift(x, y, o){
  let lift = computePlateLift(x, y);
  if(!o.event || (Math.abs(x-PLATE.x)<30 && Math.abs(y-PLATE.y)<48)) return lift;
  const near = [SC.batter, ...SC.runners, ...SC.tempRunners, ...Object.values(SC.fielders)];
  for(const a of near){
    if(!a || !a.vis || a._labelDy == null || Math.abs(a.x-x)>21 || a.y-y<2 || a.y-y>38) continue;
    const top = TY(a.y) + a._labelDy - 19*vS;
    lift = Math.min(lift, top - TY(y));
  }
  return lift;
}
// 필드와 PC 이름표 레이어가 동일한 표시 위치와 크기를 사용합니다.
function c9EventFloatBox(f){
  return {
    x: TX(f.x),
    y: TY(f.y) + plateFloatLift(f),
    size: Math.max(1, Math.round(11 * vS * (f.scale || 1))),
  };
}
function c9CallBounds(f, c){
  const { x, y, size } = c9EventFloatBox(f);
  const label = CallupEvent.displayText(f.text, f.style);
  if(f._boundsSize !== size){
    c.save();
    c.font = size + 'px ' + C9_EVENT_FONT;
    f._labelHalf = c.measureText(label).width * 0.60;
    c.restore();
    f._boundsSize = size;
  }
  return {x, y, label, hw: f._labelHalf + size * 0.66 + 2, hh: size * 0.83 + 2, rise: size * 0.48};
}

// Standalone CALLUP9 canvas event graphics. All animation paths are sampled from
// normalised game time, including time spent in slow motion and replay scrubbing.
const CallupEvent=(()=>{
  // Styles use zero-based indices. "side" is the batting team at the decision.
  const styles=Object.freeze({B:1,C:0,spark:2});
  const hits=new Set(['안타','1루타','2루타','3루타']);
  const steals=new Set(['세이프','도루 성공','2루 도루','3루 도루','홈스틸']);
  const caught=new Set(['도루 실패','견제 아웃','도루 저지']);
  const outs=new Set(['삼진 아웃','삼진','아웃','땅볼 아웃','플라이 아웃','태그업 아웃','병살 완성','삼중살 완성','트리플 플레이']);
  function callStyle(text,side,event){
    const e=event||{},key=String(text).trim().replace(/!+$/,'');
    if(side!=='player'&&side!=='ai')return styles.C;
    // A steal following a hit is a new play, independent of runs on that hit.
    if(steals.has(key))return side==='player'&&e.steal?.success!==false&&
      !e.stealRelayErr&&!e.steal?.stealRelayErr?styles.spark:styles.C;
    if(caught.has(key))return side==='ai'&&!e.steal?.success?styles.spark:styles.C;
    if(side==='player')return hits.has(key)?styles.spark:styles.C;
    if(!outs.has(key)||e.runsScored?.length||e.sacFly||e.rbiGroundout||
       e.outType==='번트'||e.tagUp2)return styles.C;
    // Intermediate outs (including a strikeout before a throw-out) stay quiet.
    if(e.caughtStealing)return styles.C;
    if(e.triplePlay&&key!=='삼중살 완성'&&key!=='트리플 플레이')return styles.C;
    if(e.doublePlay&&!e.triplePlay&&key!=='병살 완성'&&key!=='태그업 아웃')return styles.C;
    return styles.spark;
  }
  const ink='#06142e',white='#fff9e7',PI=Math.PI;
  const cap=x=>Math.max(0,Math.min(1,x));
  const s=x=>cap(x)**2*(3-2*cap(x));
  const out=x=>1-(1-cap(x))**3;
  const pop=x=>{const q=cap(x)-1;return 1+2.47*q*q*q+1.47*q*q};
  const between=(t,a,b)=>cap((t-a)/(b-a));
  const curve=(t,a,b)=>s((t-a)/(b-a));
  const pts=(c,p,col)=>{
    c.fillStyle=col;c.beginPath();for(let k=0;k<p.length;k+=2)c.lineTo(p[k],p[k+1]);c.closePath();c.fill();
  };
  const rect=(c,col,x,y,w,h)=>{c.fillStyle=col;c.fillRect(x,y,w,h)};
  const grad=(c,y,d,colors)=>{
    const g=c.createLinearGradient(0,y,0,y+d);
    colors.forEach((v,i)=>g.addColorStop(i/(colors.length-1),v));return g;
  };
  const shape=(c,w,h,k,col)=>{
    pts(c,[-w+k,-h,w-k,-h,w,-h+k,w,h-k,w-k,h,-w+k,h,-w,h-k,-w,-h+k],col);
  };
  const px=(c,x,y,r,col)=>{
    if(r<.01)return;
    c.save();c.translate(x,y);c.scale(r/9,r/9);
    for(const [a,b] of [[2,10],[4,5],[9,2]])rect(c,col,-a,-b,a*2,b*2);
    rect(c,'#fff',-2,-2,4,4);c.restore();
  };
  const sides=(c,draw)=>{for(const d of [-1,1]){c.save();c.scale(d,1);draw(d);c.restore()}};
  function type(c,text,x,y,sz,font,fill,edge,depth,italic,maxW){
    c.save();c.translate(x,y);c.transform(1,0,-italic,1,0,0);
    c.textBaseline='alphabetic';c.font='400 '+sz+'px '+font;
    c.lineJoin='round';c.textAlign='center';c.miterLimit=2;
    const m=c.measureText(text),base=(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)*.5;
    if(maxW&&m.width>maxW)c.scale(maxW/m.width,1);
    c.strokeStyle=ink;c.lineWidth=edge;
    c.strokeText(text,0,base+depth);c.strokeText(text,0,base);
    c.fillStyle=fill;c.fillText(text,0,base);c.restore();
  }
  function label(c,v,x,y,size,color,maxW){
    c.save();c.translate(x,y);c.font='italic 1000 '+size+'px Arial, sans-serif';
    c.textAlign='center';c.textBaseline='middle';c.fillStyle=color;
    c.fillText(v,0,1,maxW);c.restore();
  }
  const themes=[
    {light:'#fff9bf',main:'#ffce34',dark:'#f68a11',base:'#e94332',shadow:'#9c1627',deep:'#4e1230',ray:'#ffb82e'},
    {light:'#eaffff',main:'#49ecff',dark:'#138dda',base:'#1767da',shadow:'#16389b',deep:'#092d59',ray:'#55c7ff'}
  ];
  function ball(c,x,y,r,angle){
    c.save();c.translate(x,y);c.rotate(angle);c.scale(r/32,r/32);
    for(const [R,col] of [[36,ink],[31,'#b7cde2'],[28,'#fffce4']]){
      c.fillStyle=col;c.beginPath();c.arc(0,R===28?-3:0,R,0,PI*2);c.fill();
    }
    sides(c,()=>{
      c.beginPath();c.moveTo(20,-23);c.quadraticCurveTo(1,0,20,23);
      c.strokeStyle='#c63a36';c.lineWidth=3;c.stroke();
      for(let i=-2;i<=2;i++){
        c.save();c.translate(11+i*i*1.55,8*i);c.rotate(-i*.28);
        rect(c,'#de3c36',-4,-1.5,9,3);c.restore();
      }
    });c.restore();
  }
  function star(c,x,y,r,fill){
    const p=[];for(let i=0;i<10;i++){
      const a=PI*(i*.2-.5),d=r*(i%2?.5:1);p.push(x+d*Math.cos(a),y+d*Math.sin(a));
    }pts(c,p,fill);
  }
  // 01. A pair of folded pennants fans out as the center plate locks into place.
  function ribbon(c,p,t,o){
    const tail=out((t-.077)/.21)*(1-curve(t,.70,.878));
    const enter=pop(t/.227),exit=curve(t,.842,1);
    if(enter<=0)return;
    c.save();c.translate(0,(-125*(1-enter)+106*exit));c.scale(enter*(1-.82*exit),1-.63*exit);
    sides(c,()=>{
      c.translate(138+41*tail,15+15*(1-tail));c.rotate((1-tail)*.84);
      pts(c,[-14,-31,121,-41,95,6,124,42,7,41,-15,27],ink);
      pts(c,[-4,-24,109,-34,86,7,111,34,6,34],p.main);
      pts(c,[5,-16,97,-26,76,7,99,26,6,26],p.base);
      pts(c,[6,3,76,7,99,26,6,26],p.shadow);
      pts(c,[8,12,39,33,8,33],ink);
    });
    c.save();c.translate(0,-8);
    shape(c,214,76,27,ink);shape(c,207,68,24,p.dark);shape(c,206,63,21,p.light);
    shape(c,202,60,20,p.main);shape(c,197,54,18,ink);
    shape(c,191,49,17,grad(c,-49,98,[p.base,p.shadow,p.deep]));
    pts(c,[-187,-32,-173,-46,175,-46,189,-29,188,-18,-188,2],'#ffffff1c');
    sides(c,()=>{
      for(let i=0;i<4;i++)rect(c,'#ffffff42',171-i*7,-34+i*10,3,3);
      rect(c,p.light,119,-64,58,4);
      const z=pop((t-.13)/.16)*(1-curve(t,.725,.819));
      if(z>0){c.translate(202,0);c.scale(z,z);ball(c,0,0,26,(1-z)*3+.44)}
    });
    c.restore();
    const k=out((t-.159)/.116)*(1-curve(t,.713,.817));
    c.save();c.translate(0,51+26*(1-k));c.scale(k,k);
    shape(c,138,27,17,ink);shape(c,131,22,15,p.main);shape(c,126,18,12,ink);
    label(c,o.sub,0,0,24,p.light,166);
    for(const d of [-1,1])star(c,d*102,0,10,p.main);
    c.restore();c.restore();
    return {y:-16,size:87,max:335,skew:.103,fill:[p.light,p.main,p.dark]};
  }
  // 02. Opposed streaks, a fastball and a short diagonal speed line.
  function speed(c,p,t,o){
    const mid=out(t/.185),strip=out((t-.09)/.174),leave=curve(t,.803,1);
    const tuck=curve(t,.708,.918);
    c.save();c.rotate(-.063);c.transform(1,0,-.235,1,0,0);
    c.save();c.translate(-612*(1-mid)+620*leave,-6);
    for(const d of [-1,1]){
      c.save();c.scale(d,1);
      for(let j=0;j<4;j++)rect(c,j%2?white:p.main,174,-56+j*25,134-j*16,3+j%2*2);
      c.restore();
    }
    rect(c,ink,-241,-61,493,124);
    rect(c,p.dark,-235,-55,481,106);
    rect(c,p.light,-235,-56,481,5);
    rect(c,grad(c,-48,94,[p.base,p.shadow,p.deep]),-229,-48,468,94);
    pts(c,[-229,-47,240,-47,240,-32,-229,14],'#ffffff21');
    for(let j=0;j<4;j++)rect(c,j%2?ink:p.light,210+j*11,-55,5,108);
    c.restore();
    c.save();c.translate(542*(1-strip)-601*tuck,54);
    rect(c,ink,-147,-23,355,47);rect(c,p.main,-141,-18,340,34);
    for(let i=0;i<3;i++)rect(c,ink,144+14*i,-18,7,34);
    c.transform(1,0,.235,1,0,0);label(c,o.sub,4,-1,25,ink,244);
    c.restore();c.restore();
    const run=pop((t-.045)/.202);
    c.save();c.translate(-211-321*(1-run)+610*curve(t,.808,1),8-39*(1-run));
    for(let i=-1;i<=1;i++)pts(c,[-15,i*16-8,-105+19*Math.abs(i),i*16+1,-15,i*16+6],i?p.main:white);
    ball(c,0,0,41,(run-1)*5+.57+leave*8);c.restore();
    return {x:13,y:-15,size:88,max:343,skew:.168,tilt:-.063,fill:['#fff',white,p.main]};
  }
  // 03. The board halves slide on rails, then individual lamp rows switch on.
  function board(c,p,t,o){
    const track=out(t/.173)*(1-curve(t,.82,1));
    const lock=out((t-.082)/.172)*(1-curve(t,.734,.92));
    const lamps=curve(t,.121,.272)*(1-curve(t,.72,.82));
    c.save();c.translate(0,-1);c.scale(1,.47+.53*track);
    sides(c,()=>{
      for(let i=0;i<3;i++){
        const k=out((t-i*.02)/.17)*(1-curve(t,.8+i*.018,.942+i*.018));
        rect(c,ink,185,-36+26*i,101*k,23);rect(c,p.dark,189,-31+26*i,92*k,11);
        rect(c,p.main,189,-31+26*i,91*k,5);
      }
    });
    for(const d of [-1,1]){
      c.save();c.translate(0,d*109*(1-track));
      c.beginPath();c.rect(-250,d<0?-122:-.5,500,123);c.clip();
      for(const [col,w,h,r] of [[ink,238,91,21],[p.dark,231,83,17],[p.light,231,79,17],[p.main,226,75,15],[ink,219,69,11]]){
        pts(c,[-w+r,-h,w-r,-h,w-r,-h+r/2,w-r/2,-h+r/2,w-r/2,-h+r,w,-h+r,w,h-r,w-r/2,h-r,w-r/2,h-r/2,w-r,h-r/2,w-r,h,-w+r,h,-w+r,h-r/2,-w+r/2,h-r/2,-w+r/2,h-r,-w,h-r,-w,-h+r,-w+r/2,-h+r,-w+r/2,-h+r/2,-w+r,-h+r/2],col);
      }
      for(let j=0;j<28;j++){
        const x=-203+j*15,lit=lamps*15>Math.abs(j-13.5);
        rect(c,lit?((j+Math.floor(t*13))%6? p.main:white):p.deep,x,55*d-4,8,8);
      }
      c.restore();
    }
    if(lock>0){
      c.save();c.scale(lock,1);
      for(let j=0;j<9;j++)for(let i=0;i<46;i++)
        rect(c,'#709fe427',-202+i*9,-43+j*10,3,3);
      sides(c,()=>{
        for(let j=0;j<2;j++)for(let h=-2;h<=2;h++){
          const x=169+16*j+Math.abs(h)*6;
          rect(c,(1-j)/2<lamps?p.main:p.deep,x,-14+7*h,7,7);
        }
      });
      rect(c,p.base,-149,24,298,26);rect(c,p.dark,-149,47,298,3);
      label(c,o.sub,0,36,21,white,236);
      for(const d of [-1,1])px(c,d*122,36,7,p.main);
      c.restore();
    }
    c.restore();
    return {y:-17,size:79,max:320,skew:.078,fill:[white,p.light,p.main]};
  }
  function banner(c,o){
    const t=o.calm?.47:cap(o.t),style=o.style??styles.B,theme=themes[o.warm?0:1];
    if(o.t<=0||o.t>=1)return;
    c.save();c.translate(o.x,o.y);
    const u=o.width/620;c.scale(u,u);
    c.globalAlpha*=curve(o.t,0,.07)*(1-curve(o.t,.899,1));
    const geom=[ribbon,speed,board][style](c,theme,t,o);
    if(geom){
      const size=geom.size,split=Array.from(o.text);
      const body=out((t-.11)/.15)*(1-curve(t,.74,.865));
      if(body>0){
        c.save();c.rotate(geom.tilt||0);c.translate(geom.x||0,geom.y);
        const spacing=Math.min(size*.963,geom.max/split.length);
        const glyphs=split.map((ch,i)=>{
          const ratio=split.length===1?0:i/(split.length-1);
          const op=pop((t-.094-.062*ratio)/.132);
          const retract=curve(t,.71+.04*ratio,.815+.04*ratio);
          const d=i-(split.length-1)*.5;
          const x=d*spacing+(style===1?(1-op)*163:d*26*(1-op))+d*39*retract;
          const y=(1-op)*(i%2?46:-41)+(i%2?-49:53)*retract;
          const z=op*(1-.92*retract);
          return {ch,x,y,z};
        });
        // Two passes keep the thick outlines behind adjacent letters.
        for(const edge of [true,false])for(const g of glyphs){
          if(g.z<.04)continue;
          c.save();c.translate(g.x,g.y);c.scale(g.z,g.z);
          const fill=grad(c,-size*.45,size*.94,geom.fill);
          if(edge)type(c,g.ch,0,0,size,o.font||'Slug',ink,size*.19,6,geom.skew,spacing*1.044);
          else type(c,g.ch,0,0,size,o.font||'Slug',fill,1,0,geom.skew,spacing*1.044);
          c.restore();
        }
        c.restore();
      }
      if(!o.calm)for(let i=0;i<6;i++){
        const v=between(t,.19+.019*i,.42+.026*i);
        const r=Math.sin(v*PI)*(i%3===0?14:9);
        px(c,(i%2?1:-1)*(166+(i%3)*49+30*v),((i%3===2)?1:-1)*(39+48*v),r,theme.main);
      }
    }
    c.restore();
  }
  function displayText(text,style){
    if(style===styles.spark&&text==='도루 실패!')return '도루 저지!';
    if(text==='놓침'||text==='놓침!')return '볼 놓침!';
    return /^(사구|파울|스트라이크)$/.test(text)?text+'!':text;
  }
  function call(c,o){
    if(o.t<0||o.t>=1)return;
    const style=o.style??callStyle(o.text,o.side,o.event);
    const text=displayText(o.text,style);
    const t=o.calm?.5:cap(o.t),hbp=/사구/.test(text);
    const color=hbp?'#ff4546':text==='도루 저지!'?'#ffca3a':o.color||'#ffce39',size=o.size,font=o.font||'Slug';
    const entry=pop(t/.235),drop=curve(t,.772,1);
    const build=out(t/.17),leave=curve(t,.86,1);
    if(entry<=0)return;
    c.save();c.translate(o.x,o.y);
    const k=size/80;c.scale(k,k);
    c.globalAlpha*=curve(o.t,0,.087)*(1-curve(o.t,.829,1));
    c.font='400 80px '+font;
    const w=c.measureText(text).width,half=w/2;
    if(style===0){
      c.translate(0,18*(1-entry)-34*drop);c.scale(.37+.63*entry-.13*leave,entry-.16*leave);
      type(c,text,0,0,80,font,color,15,6,.095);
    }else if(style===1){
      c.rotate(-.056);
      const slide=out(t/.19);
      c.translate(-83*(1-slide)+73*leave,8*(1-slide)-24*drop);
      const h=curve(t,.074,.27)*(1-curve(t,.705,.9));
      const length=(half+22)*h;
      pts(c,[-length-19,51,length+7,36,length,47,-length-33,57],ink);
      pts(c,[-length-16,50,length,39,length-12,44,-length-23,53],color);
      for(let i=0;i<3;i++){
        const a=(1-curve(t,.2,.52))*build+curve(t,.74,.94);
        rect(c,i===1?color:'#fff',-half-16-(50-11*i)*a,-18+i*16,(43-10*i)*a,4);
      }
      c.scale(1,entry-.17*drop);
      type(c,text,0,0,80,font,color,16,6,.155);
    }else{
      const j=.12*(1-curve(t,.192,.36));
      c.translate(0,-30*drop);
      const parts=Array.from(text);
      let x=-half;
      for(let i=0;i<parts.length;i++){
        const part=parts[i],r=i/Math.max(1,parts.length-1);
        const z=pop((t-r*.11)/.161),bye=curve(t,.718+.095*r,.894+.095*r);
        const m=c.measureText(part).width;
        if(z>0&&bye<1){
          c.save();c.translate(x+m*.5,(1-z)*25-bye*(i%2?-12:10));
          c.scale(z*(1-.68*bye),z*(1-.7*bye));c.rotate((i%2?1:-1)*j);
          type(c,part,0,0,80,font,color,14,6,.095);c.restore();
        }
        x+=m;
      }
      sides(c,d=>{
        const v=between(t,d===1?.17:.10,d===1?.66:.61);
        const r=15*Math.sin(v*PI),y=d*25-17*v,x=half+16+18*v;
        px(c,x,y,r*1.24,ink);px(c,x,y,r,'#ffda38');
        const w=between(t,.23,.77),a=8*Math.sin(w*PI);
        px(c,half+14+w*4,d*-19-w*10,a*1.24,ink);
        px(c,half+14+w*4,d*-19-w*10,a,white);
      });
    }
    c.restore();
  }
  return {banner,call,styles,callStyle,displayText};
})();

// B급 배너는 카메라 변환 밖의 화면 중앙에 그립니다.
function drawBanner(){
  if(!curBanner) return;
  if(gameSkipped || inningSkip){ curBanner = null; return; }
  const t = (performance.now() - curBanner.t0) / curBanner.dur;
  if(t < 0 || t >= 1){ curBanner = null; return; }
  const width = Math.max(1, Math.min(cvW * 0.72 * fxSizeK(), cvH * 0.9));
  ctx.save();
  try {
    CallupEvent.banner(ctx, {
      text: curBanner.text, sub: curBanner.sub, warm: curBanner.warm,
      x: cvW * 0.5, y: cvH * (curBanner.yFrac || 0.5), width, t,
      style: CallupEvent.styles.B, calm: c9EventCalm(), font: C9_EVENT_FONT,
    });
  } finally { ctx.restore(); }
}
// C급 플로팅 텍스트는 선수의 필드 좌표에 고정하고 퇴장 때만 띄웁니다.
/* v202: 판정 문구(볼·스트라이크·파울)가 **타자 이름표와 정확히 포개져** 둘 다 읽을 수
   없었다(영상 실측: "스트라이크" 가 "야덕리 전설" 이름표 위에 겹침).
   두 글자 다 홈플레이트 바로 위 같은 높이에 그려지기 때문이다.
   → 홈플레이트 근처 문구는 타자 이름표 **위**로 올린다. 이름표의 화면 위치는
     drawSprite 가 매 프레임 _labelDy(화면 px)로 남기므로 배율·구장과 무관하게 맞는다.
   ⚠ 위로만 올린다(min(0,...)). 아래로 밀면 포수 이름표와 겹친다. */
/* ══ v213 [사용자 지시] "플라이아웃 시 플라이아웃이 위아래 2개 번갈아 깜빡임. 하나로 통일." ══
   [원인] 이 보정은 `b.vis` 에 의존한다. 그런데 아웃된 타자는 blinkOutActor 로 **점멸**하므로
     `vis` 가 프레임마다 뒤집히고, 그때마다 보정이 켜졌다 꺼져 **플로트가 위아래로 튄다.**
     30fps 화면 녹화에서는 두 위치가 겹쳐 '텍스트가 두 개' 로 보인다.
     플라이아웃 플로트는 타자가 1루로 75% 간 지점(≈(310,299))에 뜨는데, 그 좌표가
     아래 창(|Δx|<40, |Δy|<45) 안이라 정확히 이 경로를 탄다.
   [고침] 보정을 **플로트가 생길 때 한 번** 계산해 박아 둔다. 그 뒤 무엇이 바뀌어도
     같은 자리에 머문다 — 판정 텍스트는 뜬 자리에 가만히 있어야 한다. */
function plateFloatLift(f){
  return f._lift || 0;
}
function computePlateLift(x, y){
  const b = SC.batter;
  if(!b || b._labelDy == null) return 0;
  if(Math.abs(x - PLATE.x) > 40 || Math.abs(y - PLATE.y) > 45) return 0;
  const lblFs = Math.max(6, Math.round(6.5*vS));
  const labelTop = TY(b.y) + b._labelDy - lblFs*1.25;
  const want = labelTop - Math.max(9, 9*vS)*0.5 - Math.max(5, 5*vS);
  return Math.min(0, want - TY(y));
}
/* ══ v210: 홈인 폭죽 ═══════════════════════════════════════════════════════
   사용자 지시: "홈을 밟은 주자는 경기장 끝까지 달리지 말고 홈을 밟자마자 **작은 폭죽효과**와
   함께 그대로 사라질 것." 승인 원화를 쓰지 않는 순수 캔버스 연출이라 자산이 늘지 않는다. */
let sparks = [];   // [{x,y,t0,dur,seed}]
const SPARK_N = 10;
function burstSparks(x, y){
  if(gameSkipped || inningSkip) return;
  sparks.push({ x, y, t0:performance.now(), dur:Math.max(300, 520/gameSpeed), seed:Math.random()*6.283 });
}
function drawSparks(){
  if(!sparks.length) return;
  const now=performance.now();
  for(let i=sparks.length-1;i>=0;i--){
    const s=sparks[i]; const t=(now-s.t0)/s.dur;
    if(t>=1){ sparks.splice(i,1); continue; }
    const cx=TX(s.x), cy=TY(s.y);
    ctx.save();
    // 터지는 순간의 섬광
    if(t<0.22){
      ctx.globalAlpha=(1-t/0.22)*0.75;
      ctx.fillStyle='#fff6c8';
      ctx.beginPath(); ctx.arc(cx, cy, (3+t*26)*vS, 0, 7); ctx.fill();
    }
    // 방사형 불꽃 — 퍼지면서 가라앉는다
    const COL=['#ffe066','#ff9f4a','#ffffff','#7ad7ff'];
    for(let k=0;k<SPARK_N;k++){
      const a=s.seed + k*(6.283/SPARK_N);
      const r=(4 + t*30)*vS;
      const px=cx+Math.cos(a)*r, py=cy+Math.sin(a)*r*0.58 + t*t*9*vS;
      ctx.globalAlpha=Math.max(0,(1-t)*(1-t));
      ctx.fillStyle=COL[k%COL.length];
      const sz=Math.max(1, (2.1-t*1.3)*vS);
      ctx.fillRect(px-sz/2, py-sz/2, sz, sz);
    }
    ctx.restore();
  }
  ctx.globalAlpha=1;
}
function drawFloats(){
  if(!floats.length) return;
  if(gameSkipped || inningSkip){ floats.length = 0; return; }
  const now = performance.now();
  for(let i = floats.length - 1; i >= 0; i--){
    const f = floats[i], t = (now - f.t0) / f.dur;
    if(t >= 1){ floats.splice(i, 1); continue; }
    if(t < 0) continue;
    const { x, y, size } = c9EventFloatBox(f);
    // 동점 안타·삼자범퇴를 끝낸 삼진에서는 두 판정이 동시에 읽히도록 분리합니다.
    if(curBanner && !curBanner.yFrac && t < 0.79){
      const m = ctx.getTransform();
      const screenY = (m.b*x + m.d*y + m.f) / cvH;
      curBanner.yFrac = Math.abs(screenY-0.5) > 0.22 ? 0.5 : screenY >= 0.48 ? 0.30 : 0.64;
    }
    ctx.save();
    try {
      CallupEvent.call(ctx, {
        text: f.text, color: f.color || '#fff', x, y, size, t,
        style: f.style, calm: c9EventCalm(), font: C9_EVENT_FONT,
      });
    } finally { ctx.restore(); }
  }
}
function triggerBanner(text, sub, warm){
  if(gameSkipped || inningSkip) return;
  curBanner={ text, sub, warm:!!warm, t0:performance.now(), dur:Math.max(600, 900/gameSpeed) };
}
/* ══ v211 [영상검토 ⑥] "플라이아웃이 2개 중복표시되는 문제" ═══════════════════════
   [실측] 150초 재생에서 **('삼진 아웃!', '스트라이크') 조합이 115프레임(≈1.9초) 동시 표시**됐다.
     같은 텍스트가 두 번 뜨는 게 아니다 — 판정 텍스트가 **두 개 겹쳐 뜬다.**
     둘 다 홈플레이트 위 같은 x 에 10 유닛 차이로 놓이고, drawFloats 의 `-t*20*vS` 상승이
     각 플로트의 **자기 진행도**로 계산되므로 먼저 뜬 '스트라이크'가 '삼진 아웃!'을
     **통과하며 올라간다.** 글자가 겹친 프레임이 '두 개가 중복 표시'로 보인다
     (제출 영상 152.65~152.80초 구간에서 획이 겹쳐 그려진 것을 프레임으로 확인).
     타구 결과(플라이/땅볼)도 같은 구조다 — 결정구 판정 텍스트가 아직 살아 있을 때 결과가 뜬다.
   [고침] 판정 텍스트는 **한 자리에 하나**다. 새 텍스트가 뜨면 같은 세로 통로(중앙정렬이라
     x 가 가까우면 반드시 겹친다)에 있는 기존 텍스트를 걷어낸다. 야구 중계도 그렇게 한다 —
     스트라이크 콜은 아웃 콜로 **대체되지, 나란히 붙지 않는다.** */
const FLOAT_LANE_U = 30;     // 중앙정렬 텍스트 폭의 절반 — 이 안쪽 x 면 글자가 반드시 겹친다
/* ⚠ x 만 보면 안 된다. **PLATE.x 와 BASEPT[2].x 가 같은 274 다** — 2루에 뜬 '2루타' 가
   83 유닛 떨어진 홈플레이트의 '볼'/'스트라이크' 콜을 소리 없이 지워 버린다(겹친 적이 없는데도).
   플로트는 수명 동안 약 20 유닛만큼 떠오르므로, 그 범위를 덮는 40 이면
   실제로 겹치는 쌍(삼진 Δy 10, 같은 자리 재호출 Δy 0)은 전부 잡고 홈↔2루(83)는 건드리지 않는다. */
const FLOAT_LANE_V = 40;
/* ══ v215 [사용자 지시 ③④⑤] 실책 등급별 글자 크기 ═══════════════════════════════
   [지시] "실책 시 작게 어떤 실책인지 텍스트 효과로 표시할 것."
          "실책 텍스트는 일반적인 알림 텍스트보다 작아야 함."
   [등급] A 결정적(실점 또는 2베이스 이상) / B 기록된 실책 / C 실책성 플레이(기록 아님).
   (v215 은 셋 다 1.0 미만 — 일반 알림보다 작게. v227 18차 "아예 안 보임" 으로 C = 1.0 · B 1.05 · A 1.15 — 등급 순서는 그대로.)
   기준은 크기 9(=1.0). */
/* v227 [사용자 지시 18차] "마이너한 실수 폰트 크기도 그냥 키우는 게 낫겠다. 아예 안 보임." — C등급(실책성 플레이: 놓침 · 바운드 처리 미스 · 높은 송구 · 더듬음)이
   390 폰에서 4.4 CSS px(일반 알림 7.2 · 이름표 5.3)라 테두리에 묻혀 읽히지 않았다. v215 의 '실책 문구는 일반 알림보다 작게'를 이 지시가 뒤집는다:
   가장 작은 C 를 일반 알림 크기(1.0)로 올리고, 등급 순서(A > B > C)는 그대로 둔다. 검출기 verify_v227 ①. */
const FLOAT_SCALE = { A: 1.15, B: 1.05, C: 1.0 };
function floatText(x, y, text, color, opt){
  if(gameSkipped || inningSkip) return;
  const o = opt || {};
  /* ⚠ v215: 겹침 판정이 **글자 길이와 크기를 무시**하고 있었다. FLOAT_LANE_U(30)는
     '중앙정렬 3글자 폭의 절반' 을 전제로 박은 값인데, v215 가 추가한 C등급 문구는
     '바운드 처리 미스'(8글자)처럼 길다 — 실측으로 F17(텍스트 겹침)이 새로 잡혔다.
     실제 폭은 글자 수와 scale 에 비례하므로 통로도 그렇게 잡는다. */
  const _sc = o.scale || 1;
  const _u = FLOAT_LANE_U * Math.max(1, (text||'').length/3) * _sc;
  const _v = FLOAT_LANE_V * _sc;
  for(let i=floats.length-1;i>=0;i--){
    const f = floats[i];
    const fu = FLOAT_LANE_U * Math.max(1, (f.text||'').length/3) * (f.scale||1);
    const fv = FLOAT_LANE_V * (f.scale||1);
    if(Math.abs(f.x - x) < Math.max(_u, fu) && Math.abs(f.y - y) < Math.max(_v, fv)) floats.splice(i,1);
  }
  // 판정 시점에 확정한 스타일만 보관합니다. 다음 공수 전환과 무관합니다.
  const style = o.event && (o.side === 'player' || o.side === 'ai')
    ? CallupEvent.callStyle(text, o.side, o.event) : CallupEvent.styles.C;
  floats.push({ x, y, text, color, style, scale:(o.scale || 1), t0:performance.now(),
                dur:Math.max(500, 800/gameSpeed),
                _lift: c9CallLift(x, y, o) });   // v213: 생길 때 한 번만 — 점멸에 따라 튀지 않게
}
/* 실책 계열 전용 — 등급을 주면 크기가 따라온다. 호출부가 숫자를 고르지 않게 한다. */
function errorFloat(x, y, text, grade){
  floatText(x, y, text, '#ff6b6b', { scale: FLOAT_SCALE[grade] || FLOAT_SCALE.C });
}
/* 특수 이벤트 이미지 연출 (공용).
   병살·삼중살은 **1~3루 플레이를 가리지 않도록 화면 상단(세로 26%)** 에 띄운다.
   삼중살이면 DOUBLE PLAY → (430ms) → TRIPLE PLAY 가 밀어내며 '꽝' 박힌다. */
/* v212: opt 를 받아 위치를 호출부가 조정할 수 있게 한다.
   홈런 이미지가 화면 한가운데(cyFrac 0.5)에 불투명하게 깔려 **담장을 넘는 타구를 가렸다** —
   v209 가 카메라·궤적까지 고쳐 가며 보이게 만든 바로 그 장면이다.
   v164 가 병살/삼중살에 쓴 상단 배치를 홈런에도 열어 준다. */
/* v266: 위치 · 크기는 C9Major 가 v12 배치 규칙으로 정한다(홈런 보드는 화면 위쪽 띠 — 타구를 가리지 않는다). opt = {event} */
function fxForSpecial(k, opt){
  const isDP = (k==='doublePlay' || k==='triplePlay');
  /* v164: 병살·삼중살은 **연출(animateDoublePlay · animateFlyOut) 안에서 아웃 순간에 직접** 띄운다.
     여기서 또 띄우면 타이밍이 어긋나고 두 번 뜬다. (v163 의 setTimeout 삼중살 경로는 v266 에서 뺐다 — 취소할 수 없었다.) */
  if(isDP) return;
  majorFx(k, opt);
}
// 특별메시지 발화: 우선순위로 정해진 event.special 키를 화면에 표시
function applySpecial(event){
  const k=event && event.special;
  if(!k) return;
  if(MAJOR_KEYS.has(k)){ fxForSpecial(k, {event}); return; }   // A급(v12 연출)
  if(event._majorShown) return;   // v266: 이 플레이에 A급(병살 등)이 이미 떴다 — 대표 연출은 하나
  /* v266: '병살' B급 배너를 뺐다 — 더블 플레이는 A급으로만 나온다(B·C급 확정안). */
  const B={                                                     // B급 배너
    tie:        ['동점','TIE', true],
    oneTwoThree:['삼자범퇴','1-2-3 INNING', false],
  };
  if(B[k]){ triggerBanner(B[k][0], B[k][1], B[k][2]); }
}
// C급 위치 텍스트: 결과별 필드 좌표에 짧은 라벨 (홈런은 A급 이미지로 대체)
function applyFloat(event, side){
  // 이벤트 주체/피행위자(타자·주자) 위치에 표시
  const o=event.outcome; let txt=null, x=PLATE.x, y=PLATE.y, col='#ffe9a0';
  if(o==='1루타'){ txt='안타'; x=BASEPT[1].x; y=BASEPT[1].y; col='#9effa0'; }     // 1루로 간 타자
  else if(o==='2루타'){ txt='2루타'; x=BASEPT[2].x; y=BASEPT[2].y; col='#9effa0'; } // 2루
  else if(o==='3루타'){ txt='3루타'; x=BASEPT[3].x; y=BASEPT[3].y; col='#9effa0'; } // 3루
  // v62: '실책' 텍스트는 animateError 가 해당 수비수 머리 위에 띄운다.
  //   여기서 1루(BASEPT[1])에 또 띄우면 '수비수 + 1루수' 두 곳에 뜬다 → 제거.
  else if(o==='실책'){ return; }
  else if(o==='out'){
    // v67~v68: 아웃 텍스트는 각 연출/멘트 단계가 실제 아웃 지점에 이미 한 번 띄운다.
    //   · 내야땅볼/플라이/병살: animateGroundOut/animateFlyOut/animateDoublePlay 내부에서 표시
    //   · 삼진: playEvent 가 animateStrikeout 뒤 '삼진 아웃!'을 홈플레이트에 표시
    //   따라서 여기서 다시 띄우면 '삼진 아웃!' + '삼진'처럼 두 번 겹친다 → 전부 제거.
    return;
  }
  if(txt) floatText(x, y-14, txt, col, {side, event});   // 인물 머리 위
}
function loop(now){
  requestAnimationFrame(loop);
  if(!cv) return;
  /* ⚠ v187: 레이아웃(필드 높이)이 정해지기 **전에** 그리면,
     CSS 기본값(52vh)으로 잡힌 작은 캔버스에 카메라가 맞춰졌다가
     곧 72% 로 커지면서 화면이 '과확대 → 정상'으로 튄다(사용자 보고).
     경기 화면이 켜져 있는데 앵커가 아직 없으면 먼저 레이아웃을 확정한다. */
  const _sg = document.getElementById('s-game');
  if(_sg && _sg.classList.contains('on') && typeof layoutGameColumn === 'function'){
    if(typeof _fieldH === 'undefined' || !_fieldH){ layoutGameColumn(); return; }
  }
  if(!syncSize()) return;
  // v194: 게임 시작 시 카메라를 '기본 시점(220%)'으로 즉시 맞춘다.
  //   이전엔 resetCamera()의 넓은 시점에서 시작해 첫 타석 reset의 camToIdle 전까지
  //   와이드로 보이다가 첫 타격/진행 후에야 줌인 → "처음부터 줌인 아님" 문제.
  //   syncSize 성공(cvW/cvH 확정) 직후 한 번만 즉시(무트윈) 기본 시점으로 스냅한다.
  if(_camNeedsInit && cvW && !gameSkipped && !inningSkip){
    _camNeedsInit = false;
    const p = camIdlePoint();
    /* v194: 첫 화면부터 현재 중심점을 그대로 쓰고 배율을 220%로 확정한다.
       진입 트윈 없이 첫 페인트부터 목표 프레이밍을 사용한다. */
    _camIdleOn = true; _cdur=0;
    camZoom=idleZoom(); camFX=p.x; camFY=p.y;
    _camTgtZ=camZoom; _camTgtX=camFX; _camTgtY=camFY;
  }
  stepUserZoom(now);                            // v194: 시간 기반으로 부드럽게 따라가게 한다
  if(now-_lastRunMark > 130){ runTick++; _lastRunMark=now; }
  updateTweens(now);
  followHeldBall();   // v211: 잡은 사람이 공을 들고 간다(트윈이 없을 때만)
  drawScene();
}

// ════════════ 트윈 시스템 ════════════
let _tweens=[];
const easeIO = k => k<0.5 ? 2*k*k : 1-Math.pow(-2*k+2,2)/2;
const easeOut= k => 1-Math.pow(1-k,2);
const easeIn = k => k*k;
// v198: 등속(달리기·송구). tweenTo 의 기본 easeInOut 은 순간속도가 평균의 2배까지 올라간다.
const easeLinear = k => k;
/* v209: 정지 출발 전용 곡선. easeIn(k*k)은 **전 구간**을 가속하므로
   홈→1루 27.4 m 를 달리면 도착 순간 속도가 평균의 2배가 된다
   (실측 v208: 이동 중 중앙값 15.1 m/s 인데 최고 29.9 m/s — 다리 사이클 상한
   17.1 m/s 를 훌쩍 넘겨 전력질주 구간이 미끄러져 보였다).
   실제 주자는 처음 두세 걸음에서 가속을 끝내고 나머지는 등속이다.
   앞 ACC_FRAC 구간만 2차 가속, 이후 등속. 최고/평균 비 = 1/(1-ACC_FRAC/2) ≈ 1.12. */
const ACC_FRAC = 0.22;
const easeStart = k => (k < ACC_FRAC ? (k*k)/(2*ACC_FRAC) : k - ACC_FRAC/2) / (1 - ACC_FRAC/2);

// v52: 특정 액터에 걸린 좌표 트윈을 즉시 중단한다.
//   x/y를 직접 대입하는 코드(리셋·복귀·임시주자 재사용) 앞에서 반드시 호출해야 한다.
//   호출하지 않으면 살아있는 트윈이 다음 프레임에 대입값을 덮어써 액터가 되끌려간다.
function stopTweens(obj, keys){
  if(!obj || !_tweens.length) return;
  for(let i=_tweens.length-1;i>=0;i--){
    const tw=_tweens[i];
    if(tw.step || tw.obj!==obj) continue;          // ballArc(step 방식)은 대상 아님
    if(keys){
      let hit=false; for(const k of keys){ if(k in tw.target){ hit=true; break; } }
      if(!hit) continue;
    }
    _tweens.splice(i,1);
    if(obj===SC.batter && tw.target && ('x' in tw.target)){
      const rem=Math.hypot((tw.target.x||0)-obj.x,(tw.target.y||0)-obj.y);
      if(rem>6) (window.__twLog||(window.__twLog=[])).push(
        {t:Math.round(performance.now()), k:'stopMid', rem:Math.round(rem),
         at:[Math.round(obj.x),Math.round(obj.y)], to:[tw.target.x,tw.target.y]});
    }
    if(tw.res) tw.res();                            // 대기 중인 await가 영원히 멈추지 않도록 해제
  }
}
function tweenTo(obj, target, dur, ease){
  return new Promise(res=>{
    if(gameSkipped || inningSkip || dur<=0){
      if(obj===SC.batter) (window.__twLog||(window.__twLog=[])).push(
        {t:Math.round(performance.now()), k:'immediate', gs:gameSkipped?1:0, is:inningSkip?1:0, dur});
      Object.assign(obj,target); res(); return; }
    // v52: 같은 액터·같은 키에 걸린 기존 트윈을 취소한 뒤 새 트윈을 건다.
    //   기존엔 취소가 없어 이전 트윈과 새 트윈이 각자의 from을 갖고 동시에 같은 좌표를 썼다.
    //   나중에 끝나는 쪽이 액터를 '이전 목표'로 되끌어 아웃된 선수가 엉뚱한 곳으로 튀었다.
    //   (실측: 1경기당 타자 68~103프레임, 포수 22, 1루수 38 동시 트윈 2개)
    stopTweens(obj, Object.keys(target));
    const from={}; for(const k in target) from[k]=obj[k];
    _tweens.push({ obj, from, target, t0:performance.now(), d:Math.max(16,dur/gameSpeed), ease:ease||easeIO, res });
  });
}
/* ⚠ v213: seam=true 는 '송구가 아니다' 라는 뜻이다 — 집어 들기·구르기·튀기기.
   설계 속도가 7~14 m/s 라 송구(30~38)·투구(33~45)와 **다른 모집단**이고,
   섞어서 재면 밴드가 둘 다 못 지킨다(v212 의 walk-to-first 분리와 같은 이유).
   검출기(verify/motion_contract.py)가 SC.ball._seam 을 읽어 따로 판정한다. */
/* ══ v215 [사용자 지시 ⑧] "바운드볼이 있어도 구장 내에서 공의 움직임으로 확인이 안 됨.
     공이 선수 앞에서 튀는 모습이 보였으면 좋겠음." ═══════════════════════════════════
   [왜 안 보였나] 비행 전체에 포물선이 **하나뿐**이었다(`z = 4·h·k·(1−k)`).
     그리고 화면에서 뜨는 높이는 공 지름 대비 **h/5.4** 다(둘 다 vS·camZoom 이 곱해져 상쇄된다).
       · shortHopBeat h=5 → 공 지름의 **0.93배**
       · hitArc('ground') h=5 → 0.93배
     즉 '한 번, 공 하나만큼' 떴다 가라앉는다 — 바운드로 읽히지 않는다.
   [고침] bounces 를 주면 **높이가 줄어드는 연속 포물선**을 그린다. 수평 이동은 그대로다.
   ⚠ 수평 속도는 건드리지 않는다 — motion_contract 의 ball/ball-seam 밴드는 x·y 변위로 재므로
     z 만 바뀌는 이 변경은 밴드에 영향이 없다(그래서 안전하다).
   ⚠ 바운드 수를 늘리려면 dur 도 함께 봐야 한다. 짧은 시간에 여러 번 튀면 떨림으로 보인다. */
function bounceZ(k, h, n){
  if(!(n > 1)) return 4*h*k*(1-k);
  const seg = 1/n;
  const i = Math.min(n-1, Math.floor(k/seg));
  const t = (k - i*seg)/seg;
  return 4*(h*Math.pow(0.42, i))*t*(1-t);
}
function ballArc(toX,toY,dur,h,ease,seam,bounces){
  if(!seam) Try6.flight();
  SC.ball._held = null;                     // v211: 날아가는 순간 소유권이 풀린다
  SC.ball._seam = !!seam;
  const _bn = bounces|0;
  return new Promise(res=>{
    if(gameSkipped || inningSkip || dur<=0){ SC.ball.x=toX; SC.ball.y=toY; SC.ball.z=0; SC.ball._seam=false; res(); return; }
    const fx=SC.ball.x, fy=SC.ball.y, d=Math.max(16,dur/gameSpeed), t0=performance.now();
    _tweens.push({ res, done:false, step(now){
      let k=(now-t0)/d; if(k>=1){k=1;this.done=true;}
      const e = ease ? ease(k) : k;          // 수평 이동 가감속(등속 방지)
      SC.ball.x=fx+(toX-fx)*e; SC.ball.y=fy+(toY-fy)*e;
      SC.ball.z = bounceZ(k, h, _bn);        // 높이는 포물선(bounces 를 주면 다단)
      if(this.done){ SC.ball.z=0; SC.ball._seam=false; this.res(); }
    }});
  });
}
function updateTweens(now){
  if(!_tweens.length) return;
  if(gameSkipped || inningSkip){          // 스킵/이닝스킵: 잔여 트윈 즉시 종료
    for(const tw of _tweens){
      if(tw.obj===SC.batter) (window.__twLog||(window.__twLog=[])).push(
        {t:Math.round(now), k:'skipFinish', at:[Math.round(tw.obj.x),Math.round(tw.obj.y)],
         to:[tw.target&&tw.target.x, tw.target&&tw.target.y]});
      if(tw.step){ tw.step(now+1e8); }
      else { for(const k in tw.target) tw.obj[k]=tw.target[k]; tw.res(); }
    }
    _tweens=[]; return;
  }
  const keep=[];
  for(const tw of _tweens){
    if(tw.step){ tw.step(now); if(!tw.done) keep.push(tw); }
    else {
      let k=(now-tw.t0)/tw.d; if(k>1)k=1;
      const e=tw.ease(k);
      for(const key in tw.target) tw.obj[key]=tw.from[key]+(tw.target[key]-tw.from[key])*e;
      if(k>=1) tw.res(); else keep.push(tw);
    }
  }
  _tweens=keep;
}

// ════════════ 이동/방향 유틸 ════════════
function dirOf(dx,dy){
  if(Math.abs(dx)<0.6 && Math.abs(dy)<0.6) return null;
  let idx=Math.round((Math.PI/2 - Math.atan2(dy,dx))/(Math.PI/4));
  return ((idx%8)+8)%8;
}
// True eight-way anchors: face home without mirroring either hand/equipment.
function faceIdle(a,id){
  if(!a||a.act)return;
  a._flip=false;faceActor(a,PLATE.x,PLATE.y);
}
/* v244 [검토 runner-1 · 3 · 4 · 5 — 36차 '뒷걸음' 과 같은 원인] 제자리 동작(포구 · 송구 · 태그 …)이 남은 채 이동을 시작하면 아래 faceActor 의
   act 가드에 막혀 옛 방향을 본 채 뒷걸음쳤다(도루 성공 커버 복귀 · 협살 귀루 커버 · 히트앤런 도루자 커버 · 채우기 박자의 공 쫓기).
   이동 중에는 actorPackPose 가 제자리 동작을 어차피 안 그리고(v200), 동작 클립은 시작할 때 방향을 굳혀 둔다(act.key) —
   방향만 새로 잡아도 재생 중인 동작 그림은 안 바뀐다(v212 throwFrom 과 같은 방식). 이동 클립(미끄러짐 · 몸 던지기 — 이동이 그 동작의
   일부) · 포수(방향 없는 포즈) · 타자 · 1 m 미만 밀림은 종전대로 faceActor. */
function faceMove(a,toX,toY){
  if(!a) return;
  const k=a.act&&a.act.key;
  if(a.act && a!==SC.batter && (a._id||a.id)!=='catcher' && !(k && /\.(run|slide|sliding_catch)\./.test(k))
     && metresBetween(a.x,a.y,toX,toY)>=1){
    a._flip=false; const d=dirOf(toX-a.x,toY-a.y);
    /* v244 검토 4차: 동작이 이동보다 오래 남으면(이동 뒤 120 ms 넘게) 시작 때 굳힌 옛 방향 셀이 다시 보였다가 새 방향 기준 자세로 돌아와
       제자리에서 두 번 뒤집혔다(1배속 삼중살의 3루수 — 새 방향 → 옛 방향 → 새 방향). 남은 동작도 새 방향으로 다시 굳힌다. */
    if(d!=null){ a.dir=d; a.act.dir=d; a.act.key=actClipKey(a,a.act.kind,d)||null; }
    return;
  }
  faceActor(a,toX,toY);
}
function faceActor(a,toX,toY){
  if(!a) return;
  // v53: 대기 반전(_flip)은 '대기 자세' 전용. 실제 방향을 잡는 순간 해제한다.
  //   해제하지 않으면 송구·포구 모션이 거울상으로 재생된다. (타자는 b_stance 쪽에서 따로 관리)
  if(a !== SC.batter) a._flip = false;
  // 액션(포구·송구·투구·스윙 등) 재생 중에는 방향을 바꾸지 않는다.
  //   액션 프레임은 방향과 무관한 모션이라, 재생 도중 dir이 갱신되면 액션이 끝나는 순간
  //   엉뚱한 방향 프레임으로 튀어 '제자리에서 360도 도는' 것처럼 보인다.
  if(a.act) return;
  const d=dirOf(toX-a.x,toY-a.y); if(d!=null) a.dir=d;
}
/* v198: 타석 입장 — 타자가 배트를 들고 타석으로 걸어 들어간다.
   대기 위치는 타순마다 바꿔 8방향 기준 시트가 고르게 쓰이게 한다.
   투수가 셋업하는 동안 겹쳐 진행하므로 타석 길이는 늘어나지 않는다(await 하지 않는다). */
/* ══ v215 [사용자 지시 ①] "타자는 조금만 더 포수 쪽으로 붙고" ═══════════════════════
   [왜 유닛 리터럴이면 안 되나] FIELD_UX 는 구장마다 1.70~3.61 로 **2배 넘게** 벌어진다.
     그래서 같은 `-15` 가 공터 4.2 m · 표준 6.1 m · **돔 8.8 m** 가 된다.
     타자↔포수 실거리가 5.4~9.8 m 로, 실제 야구(1.5~2.5 m)의 3~5배였다.
     병목은 y 가 아니라 **x** 다 — y 를 +4→+8 로 키워도 거리는 0.7 m 밖에 줄지 않는다.
   [고침] 미터로 정의하고 그 구장의 환산을 곱한다. 구장이 바뀌어도 그림이 같다.
   ⚠ +y 가 포수 쪽이다(PLATE.y=332 < catcher.y=343.4, MOUND.y=294). 부호를 뒤집으면 반대로 간다.
   ⚠ BOX_Y_M 을 너무 키우면 타자가 화면 아래로 밀린다 — camIdlePoint 의 아래쪽 여유는
     포수까지만 계산한다(behind = (TY(catcher.y)−TY(PLATE.y))·z + 4). */
const BOX_X_M = 1.55, BOX_Y_M = 1.05;      // 홈플레이트에서 3루쪽 1.55 m · 포수쪽 1.05 m
/* v227 [사용자 지시 18차] "타자를 2px만 바깥으로 이동" — 타석의 타자가 포수와 겹쳐 보였다(390 폰 실측).
   지시가 화면 거리라 미터가 아니라 논리 단위로 준다: 2.4 단위 = 390px 폰의 기본 타석 시점에서 화면 2.0 CSS px
   (실측: 1 단위 = 0.837 CSS px — TX 는 캔버스 장치 픽셀을 돌려준다. DPR 3 에서 2.51 장치 px/단위 ÷ 3). 바깥 = 홈플레이트에서 먼 쪽(3루 쪽, −x). 검출기 verify_v227 ②. */
const BOX_OUT_U = 2.4;
/* v267: 타구가 출발하는 높이 — 새 그림은 방망이가 공에 닿은 자리, 이전 그림은 v266 그대로 */
const c9BatY=()=>DOT9.on?DOT9.meet(SPR_K*BG_SPR_K):PLATE.y-4;
function boxXY(){
  const d = DOT9.on ? DOT9.box(SPR_K*BG_SPR_K) : {x:0,y:0};   // v267: 새 타자 그림의 기준점은 두 발 한가운데다. 그림의 폭만큼 바깥 · 위로 세워야 방망이가 포수 뒤로 숨지 않는다
  return { x: PLATE.x - BOX_X_M*FIELD_UX - BOX_OUT_U + d.x, y: PLATE.y + BOX_Y_M*FIELD_UY + d.y };
}
/* 옛 이름 — stepIntoBox 가 쓴다. 정의만 미터 기준으로 바뀌었다. */
const BOX_X_OFF = -15, BOX_Y_OFF = 4;
/* 대기 지점은 타석에서 약 2.2 m(논리단위 x≈8 · y≈4.7) 안쪽이다.
   더 멀리 두면 실제 걷는 속도(≈2.5 m/s)로는 첫 투구 전에 도착하지 못한다. */
/* ══ v203: 타석 입장 ═════════════════════════════════════════════════════════
   [실측] 입장이 화면에서 **6.8 m/s** 로 진행됐다. 걸음이 아니라 전력질주다.
     원인은 travelMs 가 PLAY_TIME_SCALE(0.38)로 압축한다는 것 — '2.6 m/s 걸음'을
     넣으면 화면에서는 2.6/0.38 = 6.8 m/s 가 된다(v201 포수 상한과 **같은 단위 함정**).
   [파급] ⒜ 그 속도는 STAND_MAX_MPS(1.5)를 넘으므로 서 있는 입장 자세(batter.anchor)가
     거부되고 2미터 이동에 달리기 사이클이 돌았다.
     ⒝ 자세가 타격 계열(batter.*)에서 벗어나 표시 배율이 1.27 → 1.00 으로 내려갔다가,
     타석에 서면 다시 1.27 로 올라온다. 선수가 **서 있는 채로 27% 커졌다**
     (실측: 0.2340 → 0.2972, 150 ms). 사용자가 말한 "일시적으로 선수 크기가 커짐"이다.
   [조치] 입장은 연출 시계에 태우지 않고 **화면 속도**로 직접 잰다.
     거리도 절반으로 줄여 '한두 걸음 들어선다'에 맞춘다(방향은 그대로라 8방향 모두 쓴다).
   ⚠ 여기서 travelMs 를 쓰면 같은 결함이 그대로 돌아온다. */
const WALKUP_SCREEN_MPS = 1.25;          // 화면 m/s. STAND_MAX_MPS(1.5) 아래여야 한다.
function walkupMs(ax, ay, bx, by){
  return Math.max(120, (metresBetween(ax, ay, bx, by) / WALKUP_SCREEN_MPS) * 1000);
}
const WALKUP_FROM = [ {x:-3,y:2}, {x:-4,y:0}, {x:-2.5,y:2.5}, {x:-0.5,y:3},
                      {x:-4,y:-1.5}, {x:-3,y:-2.5}, {x:0,y:-3}, {x:2,y:-2.5} ];
let _walkUpSeq = 0, _walkUpToken = 0;
function stepIntoBox(){
  /* ══ v213 [사용자 지시] "타자가 등판 시 느리게 미끄러져 등장하는데, 그냥 제자리에 바로 나타날 것" ══
     v198 이 넣은 입장 연출은 타자를 타석 밖 1.4~1.8 m 로 옮긴 뒤 `batter.anchor`
     — **1프레임짜리 정지 자세** — 로 1.1~1.4초에 걸쳐 끌고 들어왔다. 걷기 원화가 없어
     정지 그림이 미끄러지는 것으로 보일 수밖에 없는 연출이었다. 즉시 배치로 바꾼다.
     ⚠ `stepIntoBox();` 토큰과 이 함수는 verify_v198~v213 이 정적으로 요구한다 — 지우지 말 것.
     ⚠ _walkUp 을 켜지 않으므로 actorPackPose 는 곧바로 batter.idle(v212)을 고른다. */
  const b=SC.batter; if(!b) return Promise.resolve();
  const _bp=boxXY(), bx=_bp.x, by=_bp.y;   // v215 [①]: 미터 기준 한 자리
  stopTweens(b);
  b._walkUp=false; b.x=bx; b.y=by; b.dir=4; b.run=false; b.vis=true;
  return Promise.resolve();
}

/* 클립 안에서 어떤 phase 가 끝나는 지점의 진행도(0~1). 워프된 타임라인 기준이다. */
function clipPhaseEndFrac(key, phases){
  const tl=PACK_TIMELINE[key]; if(!tl) return 1;
  let end=0;
  for(const k of tl.keys){ if(phases.includes(k.phase)) end=Math.max(end, k.start+k.dur); }
  return end>0 ? end/tl.duration : 1;
}
/* v201: 포수는 전용 달리기 원화가 없어 이동해도 **서 있는 자세**로 그려진다
   (actorPackPose 의 `!catcher`). 그 상태로 빠르게 움직이면 미끄러지는 것처럼 보인다
   (실측: 17.5~20.5 m/s). 원화가 들어올 때까지는 **속도를 걸음 수준으로 제한**해
   '포수가 종종걸음으로 움직인다'로 읽히게 한다. 원화가 생기면 이 상한을 없앤다. */
/* ⚠ v201 정정: 상한은 **화면 속도**로 걸어야 한다.
   travelMs 는 PLAY_TIME_SCALE(0.38)로 압축하므로 거기에 '실제 속도'를 넣으면
   화면에서는 2.6배가 된다 — 4.0 으로 막았다고 생각한 것이 실제로는
   화면 10.5 m/s 였다(v201 실측: 11.0 · 10.4). 눈이 보는 것은 화면 속도다.
   3.0 = 걷는 속도의 두 배. 번트 처리 같은 짧은 돌진은 종종걸음으로 읽히고,
   미끄러지는 것처럼 보이던 구간은 사라진다. */
const CATCHER_MAX_SCREEN_MPS = 3.0;
/* ══ v211 [영상검토 ⑨] "포수가 공을 주우러 가는데 말이 안 되게 느리게 움직인다" ══════
   [원인] v201 의 상한은 **속도만** 걸고 시간을 닫지 않았다. 3.0 은 화면(실시간) 기준
     초속이고, 다른 선수는 PLAY_TIME_SCALE 압축으로 화면 22.5 m/s 로 움직인다 —
     포수만 정확히 1/7.5 속도다. 번트 처리(11~19 m)에서 편도 3.6~6.3초, 왕복 7~13초가 됐다.
     같은 화면에서 타자주자는 **더 먼** 26 m 를 1.17초에 간다. 컨베이어 벨트로 읽힌다.
     returnFielders 가 광고하는 2초 상한도 포수에게만 조용히 무효였다(Math.max 로 덮였다).
   [고침] 상한을 시간으로도 닫는다. 짧은 이동(≤2.7 m)은 v201 의 종종걸음 그대로 두고,
     먼 이동만 0.9초로 자른다. 더불어 아래 animateGroundOut 이 **먼 번트는 포수에게
     맡기지 않도록** 해서, 긴 활공 자체가 생기지 않게 한다(근본 원인 제거).
   ⚠ 포수는 달리기 원화가 없어 어떤 속도로도 서 있는 자세로 그려진다(actorPackPose).
     그래서 '얼마나 빠른가' 보다 **'얼마나 오래 미끄러지는가'** 가 어색함을 만든다. */
/* 실측(verify/catcher_probe.py, 번트 14회): 900 ms 상한에서 12.4 m 이동 = 화면 12.9~13.5 m/s.
   주자(22.5 m/s)의 58% 다. 1100 으로 두면 11.3 m/s — **정확히 절반**이라 '장비를 찬 포수가
   느리게 뛴다' 로 읽히고, 그래도 1.1초라 서 있는 자세로 끌리는 시간이 짧다.
   v201 이 '미끄러진다' 고 본 구간은 17.5~20.5 m/s 였다 — 그보다 한참 아래다. */
const CATCHER_MAX_MOVE_MS = 1100;
async function moveActor(a, x, y, dur, run, ease){
  if(a && (a._id||a.id)==='catcher' && !gameSkipped && !inningSkip){
    const capMs = Math.min(CATCHER_MAX_MOVE_MS,
                           (metresBetween(a.x, a.y, x, y)/CATCHER_MAX_SCREEN_MPS)*1000);
    dur = Math.max(dur||0, capMs);
  }
  if(a===SC.batter&&run!==false){
    // A hitter finishes extension before becoming the bare-handed runner.
    // The ball keeps travelling independently during this short follow-through.
    if(a.act?.kind==='swing'){
      // v198: 1040/1920 하드코딩 대신 워프된 타임라인에서 팔로스루가 끝나는 지점을 쓴다.
      const frac=clipPhaseEndFrac('batter.swing_back.BODY_RIGHT_HEAD_UP',['followthrough']);
      const remaining=a.act.dur*frac-(performance.now()-a.act.t0);
      if(remaining>0){a.run=false;a._atBat=true;await sleep(remaining*gameSpeed);}
    }
    a._atBat=false;a._runner=true;a.act=null;a._walkUp=false;   // v198: 주루 전환 시 입장 상태 해제
  }
  if(a && (a.id==='lf' || a.id==='cf' || a.id==='rf')){
    /* 목적지 클램프.
       v200: 공 낙구점용 기본 마진(28)은 **스프라이트 폭**을 고려하지 않아, 파울선 쪽으로
       쫓아간 외야수의 몸이 화면 밖으로 3~5% 삐져나왔다(실측: 우익수 우측 34~54 px).
       액터는 몸 반폭만큼 더 안쪽으로 세운다. */
    const c = clampToField(x, y, ACTOR_CLAMP_MARGIN, ACTOR_DEG_INSET);
    x = clampToIdleView(c.x); y = c.y;   // v207: 화면 창 안으로
    // 현재 위치도 클램프된 범위 안에 있는지 확인
    // 현재 위치가 외야 방위 밖(내야~홈 근처)에 있으면 홈포지션 경유
    const dx0 = a.x - PLATE.x, dy0 = a.y - PLATE.y;
    const r0 = Math.hypot(dx0, dy0);
    const deg0 = Math.atan2(dy0, dx0) * 180/Math.PI;
    /* v215: clampToField 와 **같은 창**을 써야 한다. 여기만 −135/−45 로 남겨 두면,
       파울선 쪽으로 정당하게 나간 외야수가 다음 이동에서 FHOME 경유 우회를 한다
       (아래 분기가 '외야가 아니다' 로 보고 뒤로 달렸다 다시 나가게 만든다). */
    const _w0 = fairWindow();
    const isOutfield0 = STADIUM_KEY==='empty' ? emptyFieldContainsLogical(a.x,a.y,0) : (deg0 >= _w0.lo && deg0 <= _w0.hi && r0 > 55);
    if(!isOutfield0){
      // 홈포지션 경유: 현재→FHOME→목적지
      const home = FHOME[a.id];
      const half = dur * 0.4;
      faceMove(a, home.x, home.y);
      if(run!==false) a.run=true;
      await tweenTo(a,{x:home.x,y:home.y}, half, ease);
      faceMove(a, x, y);
      await tweenTo(a,{x,y}, dur * 0.6, ease);
      a.run=false;
      return;
    }
  }
  faceMove(a,x,y);   // v244: 남은 제자리 동작이 방향을 막지 않게(위 faceMove)
  if(run!==false) a.run=true;
  await tweenTo(a,{x,y},dur,ease);
  a.run=false;
}
function setBall(x,y,dur){ SC.ball._held=null; return tweenTo(SC.ball,{x,y},dur,easeOut); }

/* ══════════════════════════════════════════════════════════════════════════
   v198: 실제 속도로 움직이는 이동 헬퍼
   ══════════════════════════════════════════════════════════════════════════
   아래 세 함수만 쓰면 '몇 ms' 를 손으로 고를 일이 없다. 거리는 구장마다 다르고
   속도는 선수 등급마다 다르므로, 시간은 언제나 거리 ÷ 속도로 나온다. */
// 주자·야수 달리기. 등급 spd 가 그대로 초속이 된다.
async function runActor(a, x, y, opt){
  if(!a) return;
  const o = opt||{};
  const mps = (o.mps || runMps(actorStat(a, o.stat))) * (o.standing ? RUN_STANDING_START : 1);
  const ms  = travelMs(a.x, a.y, x, y, mps, o.minMs!=null?o.minMs:120);
  /* 달리는 중에는 **등속**이다. 기본 easeInOut 을 쓰면 베이스마다 서고 다시 가속해
     중간 순간속도가 평균의 2배까지 올라가 다리와 이동이 어긋난다.
     정지 출발(타석·귀루)만 가속 곡선을 준다. */
  return moveActor(a, x, y, ms, o.run, o.ease || (o.standing ? easeStart : easeLinear));
}
// 송구. 던지는 선수의 등급·포지션이 구속을 정한다.
function throwArc(fromA, toX, toY, opt){
  SC.ball._held = null;                     // v211
  const o = opt||{};
  const role = o.role || (fromA && fielderRole(fromA._id||fromA.id));
  const mps  = o.mps || throwMps(actorStat(fromA, o.stat), role);
  const ms   = travelMs(SC.ball.x, SC.ball.y, toX, toY, mps, o.minMs!=null?o.minMs:90);
  const m    = metresBetween(SC.ball.x, SC.ball.y, toX, toY);
  // 포물선 높이는 거리에 비례(가까운 송구는 라인드라이브, 먼 송구는 산탄).
  const h    = o.h!=null ? o.h : Math.max(6, Math.min(34, m*0.55));
  /* 송구는 등속으로 그린다. easeOut 을 쓰면 릴리스 순간 속도가 평균의 2배가 되어
     같은 34 m/s 송구도 68 m/s 처럼 '휙' 지나간다(사용자 보고). */
  return ballArc(toX, toY, ms, h, o.ease||easeLinear);
}
/* 타구. 실제 타구 속도(exit velocity)는 34~48 m/s 지만 뜬공은 체공시간이 길다.
   땅볼·라인드라이브는 속도로, 뜬공·홈런은 체공시간으로 시간을 잡는다. */
const HIT_MPS = { ground:26, liner:34, fly:22, deep:24, homer:26 };
function hitFlightMs(toX, toY, kind, minMs){
  return travelMs(SC.ball.x, SC.ball.y, toX, toY, HIT_MPS[kind]||HIT_MPS.liner, minMs!=null?minMs:240);
}
function hitArc(toX, toY, kind, opt){
  const o = opt||{};
  const ms  = hitFlightMs(toX, toY, kind, o.minMs);
  const m   = metresBetween(SC.ball.x, SC.ball.y, toX, toY);
  /* v215 [지시 ⑧] "바운드볼이 있어도 구장 내에서 공의 움직임으로 확인이 안 됨."
     땅볼은 h=5 — 화면에서 공 지름의 0.93배다. 한 번 살짝 솟았다 가라앉을 뿐이라
     '구른다' 도 '튄다' 도 아닌 그림이었다. 땅볼만 **세 번 튀게** 한다.
     ⚠ 뜬공·홈런은 그대로다(bounces 없음) — 그쪽은 체공이 연출의 핵심이다. */
  const h   = o.h!=null ? o.h : (kind==='ground' ? 11 : Math.max(10, Math.min(190, m*(kind==='homer'?1.5:kind==='fly'?1.35:0.7))));
  const bn  = (o.bounces!=null) ? o.bounces : (kind==='ground' ? 3 : 0);
  return ballArc(toX, toY, ms, h, o.ease||easeOut, false, bn);
}
/* v199: 송구는 **릴리스 셀 이후**에 손을 떠난다.
   v198 까지는 playAct('throw') 와 ballArc 를 같은 프레임에 시작해, 팔을 들기도 전에
   공이 먼저 날아갔다(플레이해 보면 바로 보인다). 투구는 이미 릴리스 시점을 지키고
   있었는데 야수·포수 송구만 빠져 있었다.
   반환값은 '공이 목표에 도착하는' 약속이다. 호출부는 await 만 하면 된다. */
async function throwFrom(a, toX, toY, opt){
  if(!a) return;
  const o = opt||{};
  /* v212: faceActor 는 `if(a.act) return;` 가드가 있어, 직전 포구 포즈가 아직 재생 중이면
     **방향을 바꾸지 못한다.** 그래서 유격수가 좌익수 쪽을 본 채 1루로 던지고, 좌익수가
     담장을 보고 내야로 던졌다. 바로 다음 줄의 playAct 가 어차피 a.act 를 교체하므로
     그 가드의 근거(동작 중 회전 금지)가 여기서는 성립하지 않는다 — 직접 방향을 잡는다. */
  { const _d = dirOf(toX-a.x, toY-a.y); if(_d!=null){ a._flip=false; a.dir=_d; } }
  playAct(a, o.kind||'throw', o.actMs||0, o.actK);   // v211: actK — 죽은 공 송구는 와인드업을 줄인다
  const key = a.act && a.act.key;
  if(key && !gameSkipped && !inningSkip){
    const rel = clipPhaseEndFrac(key, ['release','transfer']) * a.act.dur;
    if(rel > 0) await sleep(rel*gameSpeed);      // act.dur 은 이미 배속으로 나뉘어 있다
  }
  if(gameSkipped || inningSkip) return;
  if(o.sfx !== false) gameSfx('throw');
  /* v207: 공을 던지는 사람 손으로 **좌표 대입**하면, 떨어져 있던 거리만큼 한 프레임에 튄다
     (실측 F12: 2루(274,249) → 유격수(235.6,242.8) 15.8 m, 외야 11.1 m).
     보이는 상태로 멀리 있으면 짧게 이어 붙여 '포구 → 송구' 로 만든다.
     안 보이면 종전대로 대입한다(튐이 화면에 없다). */
  if(SC.ball.vis && metresBetween(SC.ball.x, SC.ball.y, a.x, a.y) > 1.5
     && !gameSkipped && !inningSkip){
    /* v212: 90 ms 고정이면 거리가 멀수록 속도가 올라간다(15 m → 화면 167 m/s).
       이음새는 '집어 드는 동작' 이지 송구가 아니므로, 시간을 거리에 비례시켜
       어떤 거리에서도 **굴러/튀어 들어오는 속도**로 읽히게 한다.
       ⚠ travelMs 에 넣는 14 는 설계 속도다 — 화면에서는 PLAY_TIME_SCALE 만큼 빨라진다.
       먼 거리에서 이 분기가 도는 것 자체가 결함이다(위 fetchBallIfLoose 가 본래 해답). */
    await ballArc(a.x, a.y, travelMs(SC.ball.x, SC.ball.y, a.x, a.y, 14, 90), 2, null, true);
  }
  SC.ball.x=a.x; SC.ball.y=a.y; SC.ball.z=0; SC.ball.vis=true;
  return throwArc(a, toX, toY, o);
}

/* ══ v211 [영상검토 ⑦] "수비수가 아무도 없는 2루에 공을 송구함" ═══════════════════
   [실측 기하] 2루(274,249) 에서 2루수(300,255)·유격수(248,255) 는 **각각 7.8 m** 떨어져 있다.
     1·3루수는 베이스에서 3.4 m 라 송구가 '루수 품에' 들어가는 것처럼 보이지만,
     2루만은 아무도 그 자리에 없어 공이 **빈 베이스에 떨어지고 미트 소리만 난다.**
   [왜 이렇게 됐나] 베이스 송구가 호출부마다 손으로 쓰여, 커버 야수를 보내는 일도
     호출부 책임이었다. 다섯 곳이 그걸 빠뜨렸다(도루·장타 중계·악송구 2곳·삼중살 2번째 송구).
   [계약] **베이스로 던지기 전에 반드시 이 함수를 부른다.** 반환 좌표로 던지면
     받을 사람이 있는 자리로 간다. 커버는 기존 관용구대로 await 하지 않는다(무비용).
   ⚠ 포수만은 옮기지 않는다 — moveActor 의 포수 화면속도 상한 때문에 홈까지 11.9 m 를
     걸어가면 그 자체가 따로 보고된 '포수가 느리다' 결함이 된다. 홈 송구는 포수가 선 자리로. */
const BASE_COVER_ID = { 1:()=>'1b', 2:()=>(Math.random()<0.5?'2b':'ss'), 3:()=>'3b', home:()=>'catcher' };
function coverBase(baseNum, opt){
  const o = opt || {};
  const key = (baseNum>=4 || baseNum==='home') ? 'home' : baseNum;
  const bp  = (key==='home') ? BASEPT.home : BASEPT[key];
  if(!bp) return null;
  let id = o.prefer || BASE_COVER_ID[key]();
  // 던지는 사람은 자기 송구를 받을 수 없다 — 2루는 남은 한 명이 받는다.
  if(id===o.exclude && key===2) id = (id==='2b') ? 'ss' : '2b';
  if(id===o.exclude) return null;                       // 대체 불가 → 호출부가 판단한다
  const a = SC.fielders[id];
  if(!a) return null;
  if(id==='catcher') return { id, actor:a, x:a.x, y:a.y };
  /* v213 [#40]: +4 는 주자가 서는 지점(occXY==BASEPT, BASE_OCC_OFF 가 전부 0)과 거의 같은 자리라,
     슬라이딩해 들어오는 주자와 **모자 두 개가 융합된 한 덩어리**로 그려졌다.
     applyFielderRunnerShift 가 쓰는 같은 축(홈→2루 = 깊이)으로 비켜 세워,
     야수가 공과 주자 사이에 서면서도 겹치지는 않게 한다. */
  const _h=BASEPT.home, _b2=BASEPT[2];
  const _fx=_b2.x-_h.x, _fy=_b2.y-_h.y, _fl=Math.hypot(_fx,_fy)||1, _off=_fl*0.10;
  const x = bp.x + (_fx/_fl)*_off, y = bp.y + (_fy/_fl)*_off;
  runActor(a, x, y, {minMs: o.minMs!=null ? o.minMs : 200});
  return { id, actor:a, x, y };
}
/* v211: **잡은 사람이 공을 쥔다.** 베이스 커버가 송구를 받은 뒤 정위치로 돌아가면
   (returnFielders 는 연출 꼬리에서 항상 돈다) 공만 베이스 위에 남아, 아무도 없는 루에
   공이 놓인 그림이 됐다 — 검출기 F20 이 강제 시나리오에서 11건 잡았다(야수 5.0 m 밖).
   야구에서 공은 **사람 손에 있다.** 포구 프레임에 공을 그 야수에게 붙인다.
   ballHolderId() 가 다음 송구 주체를 고르는 근거이기도 하다. */
function holdBall(a){
  if(!a) return;
  /* v212: 멀리 있는 공을 손에 **대입**하면 그것 자체가 순간이동이다
     (검출기 F12 실측: 유격수 9.1 m 밖 → 0 m, 17 ms, 화면 511 m/s).
     커버가 아직 베이스에 닿지 않았는데 포구 프레임이 먼저 오면 이렇게 된다.
     그럴 때는 짧게 이어 붙여 '튀어 들어옴' 으로 만들고, 닿은 뒤에 소유권을 잡는다. */
  if(SC.ball.vis && !gameSkipped && !inningSkip
     && metresBetween(SC.ball.x, SC.ball.y, a.x, a.y) > 1.5){   // v212: throwFrom 과 같은 문턱
    /* v237 [d98]: 이음새 약속을 돌려준다 — 귀구(returnBallToPitcher)가 '공이 손에 들어왔다' 까지 기다릴 수 있게. 다른 호출자는 그대로 무시한다. */
    return ballArc(a.x, a.y, travelMs(SC.ball.x, SC.ball.y, a.x, a.y, 14, 90), 2, null, true)
      .then(()=>{ SC.ball._held = a; Try6.caught(a); SC.ball._heldPx = {x:a.x, y:a.y}; }).catch(()=>{});
  }
  SC.ball.x=a.x; SC.ball.y=a.y; SC.ball.z=0; SC.ball.vis=true;
  /* v211 [2차] 한 번 대입하는 것만으로는 부족하다. 커버 야수가 공을 받은 뒤
     정위치로 걸어 돌아가면 **공만 베이스에 남는다**(검출기 F20 이 220초에 3~5건 잡았다).
     소유권을 기록해 두고 매 프레임 따라가게 한다 — 야구에서 공은 사람 손에 있다.
     공이 다시 날아가는 순간(ballArc/throwArc/좌표 리셋)에 소유권이 풀린다. */
  SC.ball._held = a; Try6.caught(a); SC.ball._heldPx = {x:a.x, y:a.y};
}
function releaseBall(){ SC.ball._held = null; SC.ball._heldPx = null; }
/* 매 프레임, 트윈이 끝난 뒤에 호출한다. 트윈이 도는 동안에는 트윈이 이긴다. */
const HELD_FOLLOW_MAX_M = 1.6;      // 사람이 한 프레임에 갈 수 있는 한계(= play_feel TELEPORT_M)
function followHeldBall(){
  const h = SC.ball._held;
  if(!h) return;
  if(!h.vis){ SC.ball._held = null; SC.ball._heldPx = null; return; }
  /* v212: 공은 **걷는 사람**을 따라간다. 좌표 대입으로 순간이동한 사람은 따라가지 않는다 —
     snapFieldersHome·applyFielderRunnerShift(instant) 같은 경계 정리가 야수를 한 프레임에
     옮기는데, 그때 공까지 끌고 가면 그것이 곧 공의 순간이동이다
     (검출기 F12 실측: 9.2 m / 17 ms = 화면 543 m/s, 목적지는 1루수의 회피 좌표). */
  if(SC.ball._heldPx && metresBetween(SC.ball._heldPx.x, SC.ball._heldPx.y, h.x, h.y) > HELD_FOLLOW_MAX_M){
    SC.ball._held = null; SC.ball._heldPx = null; return;
  }
  /* ══ v213 [QA / 검출기 F12] "공이 송구 없이 순간이동" ═════════════════════════════
     [실측] 12.0 m / 17 ms = 화면 705 m/s. 도착점은 좌익수 정확히 0.0 m.
     [원인] 위의 가드는 **소유자가 순간이동했는가**만 본다. 소유자가 멀쩡히 달리고 있어도
       공이 소유자에게서 멀리 떨어져 있을 수 있다 — holdBall 의 이음새 호가
       `a.x, a.y`(호출 시점 좌표)로 날아가는데, 그 사이 야수가 계속 달리기 때문이다.
       호가 끝나면 소유권이 넘어가고, 바로 다음 프레임에 이 줄이 공을 **한 번에** 끌어다 붙였다.
     [조치] 공 자신의 한 프레임 이동도 사람 한 걸음(1.6 m)으로 묶는다.
       그러면 화면 96 m/s 로, 정상 송구(140)보다도 느리다 — '손으로 튀어 들어옴' 으로 읽힌다.
     ⚠ 소유권을 놓지는 않는다. 놓으면 공이 들판에 남아 F20·F22 가 다시 잡는다. */
  const _bgap = metresBetween(SC.ball.x, SC.ball.y, h.x, h.y);
  if(_bgap > HELD_FOLLOW_MAX_M){
    const _k = HELD_FOLLOW_MAX_M / _bgap;
    SC.ball.x += (h.x - SC.ball.x) * _k;
    SC.ball.y += (h.y - SC.ball.y) * _k;
    SC.ball.z = 0;
    SC.ball._heldPx = {x:h.x, y:h.y};
    return;
  }
  SC.ball._heldPx = {x:h.x, y:h.y};
  SC.ball.x = h.x; SC.ball.y = h.y; SC.ball.z = 0;
}
/* ══ v213 [사용자 지시] "주자들이 진루를 마칠 때까지 수비수들이 공을 들고 가만히 서 있는
   모습들이 보임. 바운드 된 공을 수비수가 못 잡는다던가, 송구 미스로 빠진 공을 주우러
   달려간다던가 하는 모습으로 연출을 채울 것." ═══════════════════════════════════════
   [왜 생겼나] v211 이 '송구가 세이프 주자보다 먼저 닿는' 문제를 **순서를 바꿔** 고쳤다
     (주자가 안착한 뒤에 마무리 송구). 그 결과 공을 쥔 야수가 주자를 기다리며 서 있는
     구간이 생겼다 — 결함 하나를 다른 결함으로 바꾼 셈이다.
   [고침] 그 시간을 **실제 야구에서 나오는 장면**으로 채운다. 새 원화는 쓰지 않는다.
     승인된 fielder.field 포즈 + 기존 이동 헬퍼만으로 '한 번에 못 잡고 다시 줍는' 그림을 만든다.
   ⚠ 주자가 이미 다 들어왔으면 채우지 않는다 — 없던 시간을 만들면 그게 다시 죽은 시간이다. */
async function fumbleBeat(f){
  if(!f || gameSkipped || inningSkip) return;
  const away = beyondM(PLATE.x, PLATE.y, f.x, f.y, 3 + Math.random()*3);   // 진행 방향으로 3~6 m
  if(inFillKeepOut(away.x, away.y, _fillKeep)) return false;              // v237: 주자가 밟을 베이스 둘레로는 굴리지 않는다(아래 FILL_KEEP_OUT_M)
  SC.ball._held = null; SC.ball._heldPx = null;
  gameSfx('error', {gain:0.45});
  /* v215 [사용자 지시 ③]: 채우기 박자는 **기록상 실책이 아니다**(아웃카운트·진루 무영향).
     그래서 C 등급 — 가장 작은 글자에 '실책' 이라는 말을 쓰지 않는다. */
  errorFloat(f.x, f.y-26, '놓침', 'C');
  await ballArc(away.x, away.y, travelMs(f.x, f.y, away.x, away.y, 9, 140), 12, easeOut, true, 2);
  faceActor(f, away.x, away.y);
  await runActor(f, away.x, away.y, {minMs:180});
  playAct(f, 'field', 300);
  await sleep(Math.max(80, 180/gameSpeed));
  holdBall(f);
}
/* job 이 끝날 때까지 기다리되, 아직 한참 남았으면 위 장면으로 채운다. */
/* ══ v214 [사용자 지시] ═══════════════════════════════════════════════════════════
   "아직도 2-3루타 발생 시 공을 들고 가만히 서 있는 모습이 관찰됨. 바운드 볼 캐치 미스,
    오버 송구, 잡았다가 놓침 등 여러 상황을 만들고 멀뚱히 서있지 말 것"
   [v213 이 왜 부족했나] 박자를 **한 번만**, 그것도 60% 확률로 넣었다.
     · 3루타의 주루는 화면 2초를 넘는데 박자 하나(약 0.9초)로는 남는 시간이 그대로 정지 화면이다.
     · 40% 는 아예 아무것도 하지 않아 v212 이전과 똑같았다.
   [고침] 주루가 끝날 때까지 **돈다.** 매 회 다른 박자를 뽑고, 박자 사이 공백이
     FILL_IDLE_MAX_MS 를 넘지 않게 한다.
   [박자는 다섯 — 넷은 실책성, 하나는 중립] 전부 실책이면 그것대로 말이 안 된다.
     아웃 카운트에는 영향이 없다(순수 연출).
   ⚠ 거리를 고정 ms 로 옮기지 않는다 — 모든 이동은 travelMs 로 잰다(v211 이 두 번 밟은 함정).
   ⚠ 박자가 공의 주인을 바꿀 수 있다(오버 송구). 마지막 주인을 _fillHolder 로 남겨
     호출부가 **공을 쥔 사람**에게서 마무리 송구를 하게 한다. */
const FILL_IDLE_MAX_MS = 420;     // 박자 사이 최대 정지 시간
let _fillHolder = null;           // 채우기 박자가 끝났을 때 공을 쥔 야수

/* ══ v237 [play_feel F21] "세이프로 판정된 주자보다 송구가 먼저 베이스에 닿음" — 3루타의 '높은 송구' ══════════════
   [실측] 강제 3루타 58판 중 8판(14%)에서 공이 타자주자보다 먼저 3루 4 m 안에 놓였다(최대 1.6초 먼저 · 베이스에서 0.8~1.9 m).
     v235 게이트 2차에서는 자연 경기로도 1건(849 ms · 3루수 2.3 m). 8판 모두 채우기 박자 '높은 송구'였다.
   [원인] overThrowBeat 가 받는 동료로 **3루 커버(3루수)** 를 골랐다. 넘어간 공을 페어 지역(파울선 안쪽 2°)으로 접으면
     3루는 파울선 위에 있으니 공이 베이스 바로 옆에 떨어지고, 3루수가 그 공을 주워 베이스에 선 채 주자를 기다렸다.
     v211 이 순서를 바꿔 막은 '루수가 공을 잡고 베이스에 있는데 세이프'(영상검토 ④)를 채우기 박자가 뒷문으로 되살렸다.
   [고침] 채우기가 도는 동안(주자가 아직 뛰는 동안) 공은 **주자가 아직 밟을 베이스** 둘레 FILL_KEEP_OUT_M 안에 들어가지 않는다.
     · 그 베이스는 이 타구의 진루로 정한다(타자 1..adv · 주자 i+1..i+adv, 4 이상이면 홈 — animateRunnersAfterHit 와 같은 규칙).
     · 그 베이스의 커버는 '높은 송구'를 받지 않는다 — 베이스를 비우고 공을 쫓으면 마무리 송구가 빈 자리로 간다.
     · 박자의 목적지가 그 안이면 그 박자는 아무것도 하지 않고 false 를 돌려준다 → fillUntilRunners 가 쉬지 않고 다른 박자를 뽑는다.
   [반경] 6.5 m = 공이 '베이스 위' 인 F20·F21 의 문턱 4.0 m + 더듬음 박자가 공을 옆으로 띄우는 거리(≤ 2.2 m) + 여유.
     그래서 더듬음은 따로 막지 않는다 — 공을 쥔 사람이 반경 밖에 있으면 띄운 공도 문턱 밖이다.
   마무리 송구는 그대로 주자 도착 뒤다(v211 구조). 대조: FEEL_NEGCTRL=8 · V227_NEGCTRL=keepoff. */
const FILL_KEEP_OUT_M = 6.5;
let _fillKeep = null;             // {pts:[{x,y}], not:[야수]} — 이번 채우기에서 공이 들어가면 안 되는 자리 · 공을 받으면 안 되는 사람
function fillKeepFor(event, type, cover){
  const adv = type==='1루타'?1 : type==='2루타'?2 : type==='3루타'?3 : 4;
  const keys = new Set();
  for(let b=1; b<=Math.min(4, adv); b++) keys.add(b);                                       // 타자
  const bs = (event && event.bases) || [];
  for(let i=0; i<3; i++) if(bs[i]) for(let b=i+2; b<=Math.min(4, i+1+adv); b++) keys.add(b);   // 주자
  const pts = [];
  for(const b of keys){ const p = (b>=4) ? BASEPT.home : BASEPT[b]; if(p) pts.push({x:p.x, y:p.y}); }
  return { pts, not: (cover && cover.actor) ? [cover.actor] : [] };
}
function inFillKeepOut(x, y, keep){
  if(!keep || !keep.pts) return false;
  for(const p of keep.pts) if(metresBetween(x, y, p.x, p.y) < FILL_KEEP_OUT_M) return true;
  return false;
}

/* 가장 앞선 주자(홈에서 가장 먼 주자)의 자리 — 중립 박자가 그쪽을 본다. */
function leadRunnerPoint(){
  let best = null, bd = -1;
  const all = [].concat(SC.runners, SC.tempRunners, [SC.batter]);
  for(const r of all){
    if(!r || !r.vis) continue;
    const d = metresBetween(PLATE.x, PLATE.y, r.x, r.y);
    if(d > bd){ bd = d; best = r; }
  }
  return best ? {x:best.x, y:best.y} : null;
}

/* 바운드 볼 캐치 미스 — 원바운드가 글러브 밑으로 빠진다. 2~4.5 m. */
async function shortHopBeat(f){
  if(!f || gameSkipped || inningSkip) return f;
  const away = beyondM(PLATE.x, PLATE.y, f.x, f.y, 2 + Math.random()*2.5);
  if(inFillKeepOut(away.x, away.y, _fillKeep)) return false;              // v237: 주자가 밟을 베이스 둘레로는 빠뜨리지 않는다
  SC.ball._held = null; SC.ball._heldPx = null;
  playAct(f, 'field', 260);
  gameSfx('ball_bounce', {gain:0.55});
  errorFloat(f.x, f.y-26, '바운드 처리 미스', 'C');
  /* v215 [지시 ⑧]: h=5 는 화면에서 **공 지름의 0.93배**밖에 안 뜬다(정점/지름 = h/5.4).
     '원바운드가 글러브 밑으로 빠진다' 는 장면인데 튀는 것이 보이지 않았다.
     두 번 튀게 하고 첫 정점을 공 지름의 2.4배로 올린다. */
  await ballArc(away.x, away.y, travelMs(f.x, f.y, away.x, away.y, 8, 120), 13, easeOut, true, 2);
  gameSfx('ball_bounce', {gain:0.40});
  faceActor(f, away.x, away.y);
  await runActor(f, away.x, away.y, {minMs:150});
  playAct(f, 'field', 240);
  await sleep(Math.max(70, 150/gameSpeed));
  holdBall(f);
  return f;
}

/* 오버 송구 — 가까운 동료에게 던졌는데 머리 위로 넘어간다. 그 동료가 쫓아가 줍는다. */
/* ══ v227 [사용자 지시 18차] "게임 진행 시 안쪽이 아닌 바깥쪽으로 송구하는 오류 발견." ════════════════════════════
   [원인] v215 ⑥ '송구는 바깥쪽에서 안쪽으로'(animateWildThrow 에만 걸려 있었다)를 이 박자는 지키지 않았다 — '가장 가까운 동료'를
     방향 없이 골라 그 뒤 4~8 m 로 던져, 장타의 중계맨이 코너 내야수 너머 **파울 지역**으로(2루타 49~100%), 이어진 박자에서는
     내야수가 **외야 쪽 더 깊은 곳**으로 던졌다(정적 모형 15~36%).
   [고침] ① 받는 동료는 던지는 사람보다 **홈에 3 m 이상 가까운**(안쪽) 야수 가운데 가장 가까운 사람 — 없으면 이 박자를 건너뛴다.
          ② 넘어간 공의 자리는 **페어 지역 안**(파울선 안쪽 2°)이고 **던진 사람보다 깊지 않다**(홈까지 거리 ≤ 던진 사람 − 1 m).
          ③ 그렇게 접은 자리가 동료에게서 2 m 도 안 떨어지면(머리 위로 넘어가는 그림이 안 된다) 건너뛴다.
   검출기 verify_v227 ③(무작위 자리 2,000번 · 실제 함수). */
/* v237: keep(선택) = fillKeepFor 의 결과. 주자가 밟을 베이스의 커버는 받는 동료에서 빼고, 넘어간 공이 그 베이스 둘레에
   떨어지면 건너뛴다(null). keep 없이 부르면 v227 그대로다(verify_v227 ③ⓐ). */
function overThrowTarget(f, keep){
  if(!f || !SC.fielders) return null;
  const myId = f.id || f._id, rF = metresBetween(PLATE.x, PLATE.y, f.x, f.y);
  let mateId = null, bd = Infinity;
  for(const id of FIELDER_IDS){
    if(id === myId || id === 'pitcher' || id === 'catcher') continue;
    const m = SC.fielders[id]; if(!m || m === f) continue;
    if(keep && keep.not && keep.not.indexOf(m) >= 0) continue;                // v237: 베이스 커버는 베이스를 지킨다
    if(metresBetween(PLATE.x, PLATE.y, m.x, m.y) > rF - 3) continue;          // 안쪽 동료만
    const d = Math.hypot(m.x - f.x, m.y - f.y); if(d < bd){ bd = d; mateId = id; }
  }
  if(!mateId) return null;
  const mate = SC.fielders[mateId];
  const _o = beyondM(f.x, f.y, mate.x, mate.y, 4 + Math.random()*4);   // 동료 뒤 4~8 m
  let over = clampToField(_o.x, _o.y, 24);                            // 화면 밖으로 내보내지 않는다
  const w = fairWindow(), lo = w.f3 + 2, hi = w.f1 - 2;
  let deg = Math.atan2(over.y - PLATE.y, over.x - PLATE.x) * 180/Math.PI, r = Math.hypot(over.x - PLATE.x, over.y - PLATE.y);
  deg = Math.max(lo, Math.min(hi, deg));                                       // 먼저 페어 지역으로 접고
  const ux = Math.cos(deg*Math.PI/180), uy = Math.sin(deg*Math.PI/180);
  const perU = Math.max(0.001, metresBetween(PLATE.x, PLATE.y, PLATE.x + ux, PLATE.y + uy));   // 그 방향의 미터/유닛(가로·세로 환산이 달라 방향마다 다르다)
  r = Math.min(r, Math.max(0, rF - 1) / perU);                                 // 그다음 그 방향에서 '던진 사람 − 1 m' 로 묶는다
  over = { x: PLATE.x + ux*r, y: PLATE.y + uy*r };
  if(metresBetween(mate.x, mate.y, over.x, over.y) < 2) return null;
  if(inFillKeepOut(over.x, over.y, keep)) return null;                         // v237: 주자가 밟을 베이스 둘레에 떨어뜨리지 않는다
  return { mateId, mate, over };
}
async function overThrowBeat(f){
  if(!f || gameSkipped || inningSkip) return f;
  const _t = overThrowTarget(f, _fillKeep);
  if(!_t) return false;                                               // 안쪽으로 넘길 동료가 없다 — 아무것도 안 했다(v237: 곧바로 다른 박자)
  const mate = _t.mate, over = _t.over;
  await throwFrom(f, over.x, over.y, {actK:0.50, mps:THROW_MPS_MAX});
  gameSfx('error', {gain:0.40});
  errorFloat(f.x, f.y-26, '높은 송구', 'C');
  faceActor(mate, over.x, over.y);
  await runActor(mate, over.x, over.y, {minMs:180});
  playAct(mate, 'field', 260);
  await sleep(Math.max(80, 170/gameSpeed));
  holdBall(mate);
  return mate;
}

/* 잡았다 놓쳤다 — 글러브에서 튀어 올랐다 다시 들어온다. 이동이 없어 가장 짧은 박자다. */
async function juggleBeat(f){
  if(!f || gameSkipped || inningSkip) return f;
  SC.ball._held = null; SC.ball._heldPx = null;
  playAct(f, 'field', 220);
  const ux = (Math.random()<0.5 ? -1 : 1) * (1.2 + Math.random());
  await ballArc(f.x + ux*FIELD_UX, f.y - 0.6*FIELD_UY,
                Math.max(110, 200/gameSpeed), 7, easeOut, true);
  gameSfx('mitt', {gain:0.45});
  errorFloat(f.x, f.y-26, '더듬음', 'C');
  await ballArc(f.x, f.y, Math.max(90, 170/gameSpeed), 4, easeIn, true);
  playAct(f, 'field', 200);
  holdBall(f);
  return f;
}

/* 중립 — 앞선 주자를 보고 발을 고쳐 딛는다. 실책만 이어지면 그것대로 말이 안 된다. */
async function setFeetBeat(f){
  if(!f || gameSkipped || inningSkip) return f;
  const lead = leadRunnerPoint();
  if(lead) faceActor(f, lead.x, lead.y);
  playAct(f, 'relay', 300);
  await sleep(Math.max(120, 260/gameSpeed));
  playAct(f, 'field', 200);
  await sleep(Math.max(80, 160/gameSpeed));
  return f;
}

async function fillUntilRunners(job, f){
  let done = false;
  const watched = job.then(v=>{ done = true; return v; }, e=>{ done = true; throw e; });
  const BEATS = [fumbleBeat, shortHopBeat, overThrowBeat, juggleBeat, setFeetBeat];
  let holder = f;
  _fillHolder = f;
  try{
    await sleep(Math.max(60, 140/gameSpeed));
    /* guard 는 폭주 방지용 상한이다. 주루가 끝나면 while 조건이 먼저 끊는다. */
    for(let guard = 0; !done && !gameSkipped && !inningSkip && guard < 6; guard++){
      /* v237: 박자가 false 를 돌려주면 **아무것도 하지 않은 것**이다(목적지가 주자가 밟을 베이스 둘레 · 넘길 동료 없음).
         시간을 쓰지 않았으니 쉬지 않고 다른 박자를 뽑는다 — 중립 박자(setFeetBeat)는 건너뛰지 않으므로 몇 번 안에 끝난다. */
      let nx;
      for(let pick = 0; pick < 8; pick++){
        const beat = BEATS[(Math.random()*BEATS.length)|0];
        try{ nx = await beat(holder); }catch(e){ nx = undefined; }
        if(nx !== false) break;
      }
      if(nx) holder = nx;
      _fillHolder = holder;
      if(done || gameSkipped || inningSkip) break;
      await sleep(Math.max(80, FILL_IDLE_MAX_MS/gameSpeed));
    }
  }finally{
    _fillKeep = null;             // v237: 금지 구역은 이번 채우기에서만 산다(호출부가 부르기 직전에 정한다)
  }
  return watched;
}
/* returnFielders 를 부르지 않는 연출(도루 등)용 — 커버를 정위치로 돌려보낸다. */
function releaseBase(c, dur){
  if(!c || c.id==='catcher' || !FHOME[c.id]) return;
  runActor(c.actor, FHOME[c.id].x, FHOME[c.id].y, {run:false, minMs: dur || 300});
}

/* 베이스 슬라이딩 — 실제로 미끄러져 들어간다.
   주자는 도착 2.4 m 앞에서 몸을 던지고, 그 구간을 감속하며 지나 베이스에 붙는다.
   (v197 은 baseline 도착 후 제자리에서 anchor 포즈를 잡아 "엎어진" 것처럼 보였다.) */
const SLIDE_M = 2.4;
// 액터 전용 클램프 마진: 기본 28 + 스프라이트 반폭 여유. 공 낙구점에는 적용하지 않는다.
/* v205: 포스 주자가 '일단 뛰는' 거리(다음 베이스까지의 비율).
   실제 야구의 리드+스타트 정도. 너무 크면 귀루가 늦어 다음 투구를 밀어낸다. */
const RUNNER_LEAD_FRAC = 0.42;
/* ══ v207: 액터를 **화면 가로 창** 안에 잡아 둔다 ═══════════════════════════════
   [실측] 기본 시점(150%)에서 좌·우익수가 자기 자리에 서 있는데도 스프라이트가 화면 밖으로
     나간다. 좌익수 (185.7,209) 은 담장(192.5) 안, 방위(−125.7°)도 범위 안이라
     clampToField 가 **전혀 건드리지 않는다**(clamped == pos). 그런데 카메라 변환 전 좌표는
     180 인데 그려진 중심은 ≈2 — 178 px 바깥이다.
   [원인] clampToField 는 **담장** 기준인데, 잘림은 **카메라가 보여 주는 가로 창**에서 난다.
     기본 배율이 구장 가로 폭을 다 담지 못한다(docs/F7_outfield_clipping.md).
   [조치] 담장 클램프와 별개로, **기본 시점에서 그려질 화면 x** 를 역산해 창 안으로 당긴다.
     구장·타구 낙구점은 건드리지 않는다 — 사람만 창 안에 둔다.
   ⚠ 현재 카메라가 아니라 **기본 시점** 기준으로 잰다. 타구 추적 중에는 창이 넓어지는데,
     그때 기준으로 잡으면 카메라가 돌아온 순간 다시 밖에 서 있게 된다. */
const ACTOR_VIEW_MARGIN_PX = 56;     // 스프라이트 반폭(실측 박스 ≤105 px) + 여유
function clampToIdleView(fx){
  if(STADIUM_KEY==='empty')return fx; // empty-r3: camera framing must not change the physical catch/actor destination
  if(!(cvW > 0) || !vSx) return fx;
  const comp = layoutScaleCompNow();
  const vz = Math.max(effectiveViewZoom(idleZoom()), _viewZoomMin/Math.max(0.001, comp));
  const dz = vz * comp;
  if(!(dz > 0)) return fx;
  const cfx = camIdlePoint().x;
  const txLo = cfx + (ACTOR_VIEW_MARGIN_PX - cfx)/dz;
  const txHi = cfx + ((cvW - ACTOR_VIEW_MARGIN_PX) - cfx)/dz;
  const a = (txLo - vX)/vSx, b = (txHi - vX)/vSx;
  const lo = Math.min(a, b), hi = Math.max(a, b);
  if(!(hi > lo)) return fx;                       // 창이 너무 좁으면 손대지 않는다
  return Math.max(lo, Math.min(hi, fx));
}
const ACTOR_CLAMP_MARGIN = 40;
/* v205: 액터 전용 방위 여유(도). 파울라인 방향 = 기본 시점의 화면 좌우 끝이다.
   실측 이탈 29~42 px(화면 폭의 2.7~3.9%) ≈ 방위 3.5° 에 해당해 4° 를 준다. */
const ACTOR_DEG_INSET = 4;
async function slideIntoBase(actor, bx, by, mps0, ease0){
  if(!actor) return;
  if(gameSkipped || inningSkip){ actor.x=bx; actor.y=by; actor.run=false; return; }
  // 호출부가 구간 속도를 넘기면 그대로 쓴다(타석 출발 보정 등이 이미 반영된 값).
  const mps = mps0 || runMps(actorStat(actor));
  const dx = bx-actor.x, dy = by-actor.y;
  const total = fieldMetres(dx,dy);
  // 슬라이드 시작점: 베이스에서 SLIDE_M 만큼 앞. 이미 더 가까우면 있는 자리에서 바로 시작.
  if(total > SLIDE_M){
    const k = (total-SLIDE_M)/total;
    /* v209: 접근 주행의 이징을 반드시 넘긴다. 생략하면 tweenTo 의 기본 easeIO 가 걸려
       **순간속도가 평균의 2배**가 된다(실측 v208: 홈→1루 평균 15.1 인데 최고 29.9 화면 m/s).
       그 구간은 다리 사이클 상한을 넘겨 전력질주가 미끄러짐으로 보였다.
       정지 출발이면 easeStart(앞 22%만 가속), 아니면 등속. */
    await moveActor(actor, actor.x+dx*k, actor.y+dy*k,
      travelMs(actor.x,actor.y,actor.x+dx*k,actor.y+dy*k,mps,80), undefined, ease0||easeLinear);
  }
  faceActor(actor, bx, by);
  actor.run = false;
  playAct(actor, 'slide', RUNNER_SLIDE_MS);
  actor._slideT0 = performance.now();
  actor._slideDur = actor.act ? actor.act.dur : RUNNER_SLIDE_MS;
  gameSfx('slide', {gain:.7});
  /* 미끄러지는 동안에도 몸은 계속 나아간다(감속). 이것이 슬라이딩으로 읽히는 핵심이다.
     ⚠ v199: 여기도 travelMs 를 거쳐야 한다. 직접 계산하면 PLAY_TIME_SCALE 이 빠져
       주루만 압축되고 슬라이드는 실제 시간으로 남아 구간마다 속도가 달라진다. */
  await tweenTo(actor, {x:bx, y:by},
    Math.max(120, travelMs(actor.x, actor.y, bx, by, mps, 0)*1.55), easeOut);
}

// ════════════ 외부 인터페이스 ════════════
// v61: 야수를 정위치로 강제 확정. 트윈 결과에 의존하지 않는다.
//   returnFielders 는 6곳 중 3곳이 await 없이 발사되어(4643/4847/4890 부근),
//   후속 moveActor 가 tweenTo→stopTweens 로 복귀 트윈을 취소하면 야수가 중간에 멈춘 채 남는다.
//   (실측 v58: 1b/3b 가 베이스 커버 위치 13.5 이탈, rf 22.5 이탈 — 타석이 바뀌어도 유지)
/* v234 [게이트 visual_qa 악송구_무주자]: 꼬리가 짧은 플레이(악송구 안타 — returnFielders(340) 를 기다리지 않고 0.36초 뒤 끝난다) 뒤에는
   외야수가 아직 정위치로 걸어가는 중에 다음 타석이 시작돼, 타석 시작의 정위치 확정이 그 외야수를 2~3 m 한 프레임에 되돌렸다
   (실측 lf 24.4 · v233 납품본도 시드 7 에서 rf 33.1 — 이전부터 있던 순간이동이 시드 42 의 난수 흐름이 바뀌며 드러났다).
   타석 시작 확정(playEvent)은 **정위치로 걷는 외야수만** 그대로 걷게 두고, 투구 직전에 그 외야수가 닿을 때까지 기다린다(awaitOutfieldReturn — 상한 1.5초).
   ⚠ 확정 시점 자체를 미루면 안 된다 — 1차 고침(playEvent 첫머리 대기)은 확정을 귀구 도중으로 밀어 공이 순간이동했다(visual_qa [17]). */
const FIELDER_RETURN_WAIT_MS = 1500;
function _ofReturning(id){
  const a = SC.fielders && SC.fielders[id];
  if(!a || !(a._homing > 0) || !_tweens.length) return false;   // 복귀 표지(_returnOneNow) + 살아 있는 좌표 트윈
  return _tweens.some(tw => !tw.step && tw.obj === a && tw.target && ('x' in tw.target));
}
function _ofAnyReturning(){ return Object.keys(OUTFIELD_IDS).some(_ofReturning); }
async function awaitOutfieldReturn(cap){
  const t0 = performance.now();
  while(!gameSkipped && !inningSkip && _ofAnyReturning() && performance.now() - t0 < cap){
    await new Promise(r=>setTimeout(r, 16));
  }
}
function snapFieldersHome(opts){
  SC.ball._held = null;            // v211: 정위치 확정은 소유권도 정리한다
  const keepWalking = !!(opts && opts.keepReturning) && !gameSkipped && !inningSkip;
  for(const id of FIELDER_IDS){
    const a = SC.fielders[id]; if(!a) continue;
    if(keepWalking && OUTFIELD_IDS[id] && _ofReturning(id)) continue;   // v234: 정위치로 걷는 외야수는 그대로(투구 직전에 닿기를 기다린다)
    stopTweens(a);
    a.x = FHOME[id].x; a.y = FHOME[id].y;
    a.run = false; a.act = null; a.z = 0;
    faceIdle(a, id);
  }
}
function setFieldDefense(defDeck, currentBatter, defColor, atkColor){
  snapFieldersHome();          // v61: 타석 시작 시 정위치 확정
  const def = typeof defDeck.pitcher==='string' ? {
    pitcher:findCard(defDeck.pitcher), batters:defDeck.batters.map(findCard)
  } : defDeck;
  if(defColor) SC.defTeam=defColor;
  if(atkColor) SC.atkTeam=atkColor;
  const B=def.batters; const c9Defense={pitcher:def.pitcher,catcher:B[0],ss:B[1],cf:B[2],'1b':B[3]};
  /* v199: 덱은 타자 카드 4장인데 수비는 9명이라, v198 까지는 내야 4명이 모두 B[1] 이름,
     외야 3명이 모두 B[2] 이름을 달았다. 화면에 같은 이름이 네 번 겹쳐 떠서
     "같은 선수가 네 명" 처럼 보였다(플레이 중 확인). B[3] 은 아예 쓰이지도 않았다.
     → 카드 4장을 **서로 다른 대표 포지션**에 한 번씩만 세우고, 나머지 자리는
     포지션 이름을 쓴다. 이름이 중복되지 않고 내 카드는 모두 필드에 보인다. */
  const nm = {
    pitcher:def.pitcher.name, catcher:B[0].name,
    ss:B[1] ? B[1].name : FPOS_KO.ss,
    cf:B[2] ? B[2].name : FPOS_KO.cf,
    '1b':B[3] ? B[3].name : FPOS_KO['1b'],
    '2b':FPOS_KO['2b'], '3b':FPOS_KO['3b'], lf:FPOS_KO.lf, rf:FPOS_KO.rf
  };
  /* v198: 송구 구속·주력을 등급에서 뽑기 위해 카드 스탯을 액터에 싣는다.
     투수는 def(제구·구위), 야수는 수비 카드의 def 를 어깨로 본다. */
  // 어깨(송구 구속)는 이름과 무관하게 그 자리를 맡은 카드의 수비 스탯을 쓴다.
  //   이름표에 포지션이 뜨는 자리도 실제로는 내야/외야 카드가 지키는 것으로 본다.
  const inf = B[1] ? B[1].def : (B[0] ? B[0].def : null);
  const ofd = B[2] ? B[2].def : inf;
  const st = {
    pitcher:def.pitcher.def, catcher:B[0].def,
    '1b':(B[3]?B[3].def:inf), '2b':inf, ss:inf, '3b':inf,
    lf:ofd, cf:ofd, rf:ofd
  };
  FIELDER_IDS.forEach(id=>{
    const a=SC.fielders[id];
    a.x=FHOME[id].x; a.y=FHOME[id].y; a.name=nm[id]; c9BindRoster(a,c9Defense[id]); a.run=false; a.vis=true;
    a._stat=(typeof st[id]==='number')?st[id]:null;
    faceActor(a, PLATE.x, PLATE.y);
  });
  SC.batter.name=currentBatter.name; c9BindRoster(SC.batter,currentBatter);
  SC.batter._stat=(typeof currentBatter.spd==='number')?currentBatter.spd:null;
  /* v212: dir=0(위쪽=포수/카메라 쪽) 에 _atBat 도 세우지 않아, 반이닝이 바뀔 때마다
     타석에 **배트 없는 주자 자세**가 투수 반대쪽을 보고 0.7초 서 있었다(경기당 18회).
     resetFieldVisual 과 같은 정규 리셋으로 맞춘다 — dir=4(투수 쪽), _atBat=true. */
  stopTweens(SC.batter); {const _b=boxXY(); SC.batter.x=_b.x; SC.batter.y=_b.y;} SC.batter.dir=4;
  SC.batter.vis=true; SC.batter.run=false; SC.batter.sw=0; SC.batter.act=null;
  SC.batter._runner=false; SC.batter._atBat=true; SC.batter._walkUp=false;
}
function resetRunners(){
  for(let i=0;i<3;i++){
    const r=SC.runners[i], b=BASEPT[i+1];
    r.x=b.x; r.y=b.y; r.vis=false; r.run=false; r.act=null;
  }
  SC.tempRunners.forEach(r=>{ r.vis=false; r.run=false; r.act=null; });
}
function clearRunners(){
  SC.runners.forEach(r=>{ r.vis=false; r.act=null; });
  SC.tempRunners.forEach(r=>{ r.vis=false; r.run=false; r.act=null; });
}
/* v213 [#31]: 3아웃 뒤 루상에 남은 주자가 **한 프레임에 증발**했다. 그러고 빈 다이아몬드에
   수비 9명만 선 채로 0.8초가 흘렀다. 이 프로젝트 자신의 규칙("선수는 절대 그 자리에서
   즉시 사라지지 않는다" — scoreAtHome 주석)과도 어긋난다.
   아웃된 타자와 같은 방식(점멸 후 제거)으로 물러나게 한다. */
async function clearRunnersGraceful(){
  if(gameSkipped || inningSkip){ clearRunners(); return; }
  const left = [].concat(SC.runners, SC.tempRunners).filter(r=>r && r.vis);
  if(!left.length){ clearRunners(); return; }
  left.forEach(r=>{ stopTweens(r); r.run=false; r.act=null; });
  await Promise.all(left.map(r=>blinkOutActor(r, 2).catch(()=>{})));
  clearRunners();
}
// v58: 복귀는 '반드시 정위치에서 끝난다'를 보장한다.
//   v52 에서 tweenTo 에 넣은 stopTweens 때문에, 복귀 트윈이 도는 도중 다른 연출(베이스 커버,
//   협살 등)이 같은 야수에 moveActor 를 걸면 복귀 트윈이 취소되고 await 가 조기 해제되어
//   야수가 필드 한복판에 멈춘 채 남았다(실측: 1b/3b 13.5, rf 22.5 이탈).
//   트윈 결과에 의존하지 않고, 완료 시점에 좌표를 확정한다.
/* ══ v215 [사용자 지시 ⑦] 공을 쥔 채 바깥으로 걸어 나가지 않는다 ═══════════════════
   [지시] "실책에서 선수가 공을 가지고 바깥쪽으로 달리는 모습이 보임. 마찬가지로 있을 수
     없는 일이니 제거하고 방지할 것."
   [실측] 150초에 60프레임 — 1루수 12.7 m · 유격수 5.4 m · 2루수 2.8 m. 한 프레임 0.40 m 씩
     **걸어서** 나간다(순간이동이 아니다). 1루 베이스(홈에서 28.5 m)에서 포구한 1루수가
     공을 쥔 채 정위치(39.9 m)로 돌아가는 구간이다.
   [원인] returnFielders 가 **공을 쥔 야수까지** 정위치로 옮긴다. followHeldBall 이 공을
     따라 붙이므로, 화면에는 공을 들고 외야 쪽으로 걸어 나가는 그림이 된다.
   [고침] 공을 쥔 야수는 **손을 뗄 때까지 제자리**다. 실제 야구에서도 공은 먼저
     투수에게 돌아가고, 야수는 그 뒤에 자리로 돌아간다.
   ⚠ 그냥 건너뛰기만 하면 그 야수가 영영 정위치로 안 돌아간다 — 공이 손을 떠나는
     순간을 지켜보고 그때 보낸다. */
const HOLD_RETURN_WAIT_MS = 2600;      // 손을 뗄 때까지 기다리는 상한
function _returnOne(id, dur){
  const a = SC.fielders[id];
  if(!a) return Promise.resolve();
  if(SC.ball._held !== a) return _returnOneNow(id, dur);
  /* ⚠ 기다리되 **호출부를 붙잡지 않는다.** returnFielders 를 await 하는 꼬리가 있어
     (05-playback.js:386·414) 여기서 promise 를 늦추면 연출 전체가 최대 2.6초 밀린다
     — 실측으로 F15('홈을 밟은 주자가 사라지지 않고 걸어 나감')가 12건으로 늘었다.
     공을 쥔 야수만 뒤에서 조용히 보내고, 반환은 즉시 한다. */
  const t0 = performance.now();
  const tick = ()=>{
    /* ⚠ 공을 놓은 **그 프레임에** 바로 보내면 재생 중이던 동작 셀이 한 프레임 만에 끊긴다
       (검출기 motion_contract 실측: 셀 체류 p10 33 ms · 최소 16 ms — 두 프레임 계약 위반,
        3/3 재현). 임의의 rAF 시점에서 moveActor 가 끼어들기 때문이다.
       포즈가 끝난 뒤에 보낸다. 상한은 그대로라 영영 안 가는 일은 없다. */
    const free = (SC.ball._held !== a) && !a.act;
    if(free || gameSkipped || inningSkip
       || performance.now() - t0 > HOLD_RETURN_WAIT_MS){ _returnOneNow(id, dur); return; }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
  return Promise.resolve();
}
function returnFielders(dur){
  return Promise.all(FIELDER_IDS.map(id=>_returnOne(id, dur)));
}
function _returnOneNow(id, dur){
  /* v234: 정위치 복귀 중이라는 표지(_homing — 겹치면 센다). 타석 시작 확정 · 투구 직전 대기가 좌표가 아니라 이 표지로 '걷는 외야수' 를 안다
     (외야수 목적지는 moveActor 가 여유 40 으로 클램프해 기본 구장에서 FHOME 과 3 유닛 넘게 다르다 — 좌표 비교는 lf/rf 를 놓쳤다). */
  { const _hm = SC.fielders[id]; if(_hm) _hm._homing = (_hm._homing || 0) + 1; }
  return Promise.resolve().then(()=>
    /* v198: 정위치 복귀도 사람이 뛰는 속도에 맞춘다(v197 은 340 ms 고정이라
       외야수가 15 m 를 0.34초에 이동 = 44 m/s 였다). 다만 이 구간은 플레이 사이
       '정리'라 타석 흐름을 끊지 않도록 1.4초 상한을 둔다. */
    moveActor(SC.fielders[id], FHOME[id].x, FHOME[id].y,
      Math.min(2000, Math.max(dur||340, travelMs(SC.fielders[id].x, SC.fielders[id].y, FHOME[id].x, FHOME[id].y, 7.5, 0))),
      // 등속으로 복귀한다. easeInOut 은 구간 중간 순간속도가 평균의 2배까지 올라가
      // 상한(2초) 안에서도 23 m/s 처럼 튀어 보였다(실측).
      false, easeLinear).then(()=>{
      const a=SC.fielders[id];
      if(!a) return;
      a._homing = Math.max(0, (a._homing || 1) - 1);   // v234: 복귀 표지를 내린다(끝났거나 다른 트윈 · 정위치 확정에 끊겼다)
      // 좌표는 act 여부와 무관하게 확정한다.
      //   베이스 커버 중인 1·3루수는 a.act(포구 포즈)가 남아 있어, act 가드를 두면
      //   커버 위치(예: 317,274.3)에 그대로 눌러앉는다(실측 이탈 13.5).
      const d = Math.hypot(a.x-FHOME[id].x, a.y-FHOME[id].y);
      if(d > 0.5){
        stopTweens(a);
        a.x = FHOME[id].x; a.y = FHOME[id].y;
      }
      a.run = false;
      if(a.act) return;                       // 포즈 재생 중이면 시선만 유지
      /* v211: 포수만 예외였다. 그래서 베이스로 송구한 뒤 dir 이 그 베이스를 가리킨 채
         다음 snapFieldersHome(타석당 1회)까지 남았다 — 실측 11.5초 동안 UP-LEFT 로 그려졌고,
         그 클립은 UP 보다 4.2 px 옆이라 방향이 바뀌는 프레임에 몸이 튀었다.
         faceIdle 은 PLATE 를 보게 한다 = 포수의 올바른 대기 방향이다.
         바로 위 `if(a.act) return;` 이 포즈 재생 중인 포수를 이미 보호한다. */
      faceIdle(a, id);
    })
  );
}
function resetFieldVisual(){
  C9Cheer.reset();
  SC.ball._held = null;            // v211
  if(SC.batter) SC.batter._walkUp=false;   // v198: 입장 연출 잔여 상태 제거
  FIELDER_IDS.forEach(id=>{ const a=SC.fielders[id]; stopTweens(a); a.act=null; a.x=FHOME[id].x; a.y=FHOME[id].y; a.run=false; faceIdle(a,id); });
  resetRunners();
  SC.ball.x=MOUND.x; SC.ball.y=MOUND.y; SC.ball.z=0; SC.ball.vis=false;
  stopTweens(SC.batter); {const _b=boxXY(); SC.batter.x=_b.x; SC.batter.y=_b.y;} SC.batter.dir=4; SC.batter.vis=true; SC.batter.run=false; SC.batter.sw=0; SC.batter.act=null; SC.batter._runner=false; SC.batter._atBat=true; SC.batter._walkUp=false;
  camToIdle(420);          // v59: 타석 리셋 = 기본 시점(마운드·1·3루)으로 복귀
}
// 베이스 상태 -> 실제 주자 슬롯 배치. 임시 주자(temp)는 같은 호출에서 끄므로
// "임시 주자 사라짐 → 실제 주자 나타남" 사이 공백(깜빡임)이 발생하지 않는다.
// 베이스 점유 시각 오프셋: 같은 베이스에 주자+타자가 겹쳐 한 점에 모이는 현상 방지.
// 베이스 베이스라인 바깥쪽(파울 방향)으로 살짝 비켜 세운다. 베이스별로 방향 고정.
const BASE_OCC_OFF = { 1:{x:0,y:0}, 2:{x:0,y:0}, 3:{x:0,y:0} };   // 주자는 각 베이스 정확히 위에 선다
function occXY(baseNum){
  const b = BASEPT[baseNum]; const o = BASE_OCC_OFF[baseNum] || {x:0,y:0};
  return { x:b.x+o.x, y:b.y+o.y };
}
// 주자가 점유한 루를 맡는 야수를 살짝 비켜 세워 베이스 위 주자 스프라이트와 겹치지 않게 한다.
//   1루 점유 → 1루수를 좌상단(외야쪽+3루쪽) / 2루 점유 → 2루수를 우상단(외야쪽+1루쪽)으로 살짝.
//   1루수는 페어 지역(좌·상)으로만 밀어 파울라인을 넘지 않게 한다. 주자 없으면 FHOME로 복귀.
//   ※ 정지/대기 포즈에서만 호출(타격·수비 애니메이션 중 호출 금지 — 야수가 튄다).
function applyFielderRunnerShift(bases, instant){
  if(typeof FHOME==='undefined' || !SC.fielders || typeof BASEPT==='undefined') return;
  const home=BASEPT.home, b1=BASEPT[1], b2=BASEPT[2], b3=BASEPT[3];
  const fx=b2.x-home.x, fy=b2.y-home.y, fl=Math.hypot(fx,fy)||1; const ux=fx/fl, uy=fy/fl;   // 깊이(외야=화면 위)
  const rx=b1.x-b3.x, ry=b1.y-b3.y, rl=Math.hypot(rx,ry)||1; const vx=rx/rl, vy=ry/rl;        // 좌우(+=1루(우))
  // 코너 야수(1·3루수)가 주자에게 비켜줄 때는 '걸어서' 이동한다(순간이동 금지).
  //   instant=true인 경우(초기 배치 등)만 좌표를 직접 지정한다.
  const set=(id,dx,dy)=>{
    const a=SC.fielders[id]; if(!a) return;
    const tx=FHOME[id].x+dx, ty=FHOME[id].y+dy;
    if(Math.abs(a.x-tx)<0.5 && Math.abs(a.y-ty)<0.5) return;        // 이미 그 자리
    /* v212: **살아 있는 공 옆에서는 비켜서지 않는다.** 주자 회피를 플레이 꼬리에서도
       걸게 하면서(1루수가 주자와 겹치는 문제), 아직 공이 그 근처에 굴러 있는데 1루수가
       걸어 나가 '아무도 없는 1루에 공이 놓인' 상태가 생겼다(검출기 F20).
       야구에서도 공이 살아 있는 동안 코너 야수는 자리를 뜨지 않는다.
       다음 타석 경계의 호출(instant)이 어차피 회피를 확정한다. */
    if(!instant && SC.ball && SC.ball.vis && !SC.ball._held
       && metresBetween(a.x, a.y, SC.ball.x, SC.ball.y) < 6) return;
    if(instant || gameSkipped || inningSkip){ a.x=tx; a.y=ty; return; }
    runActor(a, tx, ty, {mps:3.4, run:false, minMs:260});            // 부드럽게 이동(걸어서 비켜줌)
  };
  // 코너 야수(1·3루수)는 베이스에 바짝 붙어 있어 주자와 크게 겹친다 → 충분히 비켜준다.
  //   좌·우+상으로만 밀어 페어지역에 머무르므로 각 파울라인을 넘지 않는다.
  /* v209: 0.12/0.11 (≈13.5 유닛) 는 스프라이트 폭보다 작아 여전히 크게 겹쳤다.
     영상 검토에서 '모자 2개가 융합된 한 덩어리'로 보고됨 → 분리 폭을 키운다. */
  const up=fl*0.20, side=fl*0.19;
  if(bases[0]) set('1b', -vx*side+ux*up, -vy*side+uy*up); else set('1b', 0, 0);   // 1루수 좌상단(3루쪽+외야쪽)
  if(bases[2]) set('3b',  vx*side+ux*up,  vy*side+uy*up); else set('3b', 0, 0);   // 3루수 우상단(1루쪽+외야쪽)
}
function setRunnersToBases(bases){
  /* v200: 숨기기만 하면 **살아 있는 트윈이 보이지 않는 액터를 계속 옮긴다.**
     그 액터가 다음 타석에서 다시 보이는 순간 '결과가 난 지 한참인데 아직 달리는 주자'가 된다
     (실측: 결과 선언 12초 뒤에도 임시 주자가 이동 중). 좌표 트윈부터 끊는다. */
  SC.tempRunners.forEach(r=>{ stopTweens(r); r.vis=false; r.run=false; r.act=null; r._moving=false; r._moveT=0; });
  for(let i=0;i<3;i++){
    const r=SC.runners[i], p=occXY(i+1);
    r.x=p.x; r.y=p.y; r.run=false; r.vis=!!bases[i];
    r.name = bases[i] ? (bases[i].name||"") : ""; c9BindRoster(r,bases[i]);
    r._stat = bases[i] && typeof bases[i].spd==="number" ? bases[i].spd : null;   // v198: 주력 등급
    r.act = null;
    if(r.vis) faceActor(r, MOUND.x, MOUND.y);   // 베이스 정지 주자는 투수(마운드)를 바라보는 서있는 자세
  }
}
function updateBasesFromEvent(event){
  setRunnersToBases(event.finalBases || event.bases || [null,null,null]);
}
// 경기 연출 프레임과 직접 결합된 효과음 진입점.
// 스킵/이닝 스킵 때는 겹침 소음을 막는다. 음원 키는 src/08-audio.js 의 BANK 에 정의돼 있다.
function gameSfx(key, opt){
  try{
    if(typeof SFX!=='undefined' && !gameSkipped && !inningSkip) SFX.play(key, opt||{});
  }catch(e){}
}

// ════════════ 스윙 / 투구 ════════════
/* v198: 클립 길이는 PACK_TIMELINE(워프 결과)에서 읽는다. 하드코딩된 1240/1920/1060 은
   원본 길이라, 마무리 구간을 압축한 뒤에도 그만큼 기다려 화면이 멈춰 있었다. */
const PITCH_CLIP_MS = clipMinMs('pitcher.pitch.DOWN');
const SWING_CLIP_MS = clipMinMs('batter.swing_back.BODY_RIGHT_HEAD_UP');
const CATCH_CLIP_MS = clipMinMs('catcher.catch_back.BACK');
/* v212: 포구 클립에서 **공을 받는 셀**이 나오는 지점(ms). 클립 앞부분은 앉아서 공을 쫓는
   준비 동작이므로, 도착 프레임에 맞추려면 이만큼 **미리** 틀어야 한다.
   예전엔 지연 10 ms 로 틀어 receive 셀이 공이 사라진 뒤 0.2~0.4초에 나왔다 —
   포수가 없는 공을 잡는 시늉을 했다. */
const CATCH_RECEIVE_MS = clipPhaseEndFrac('catcher.catch_back.BACK',
  ['ready_squat','tracking','glove_move']) * CATCH_CLIP_MS;
// 클립 안에서 '릴리스'와 '접촉'이 일어나는 절대 시각(ms). 공 등장·타격 타이밍의 기준이다.
const PITCH_RELEASE_MS  = clipPhaseEndFrac('pitcher.pitch.DOWN',['release'])*PITCH_CLIP_MS;
const SWING_CONTACT_MS  = clipPhaseEndFrac('batter.swing_back.BODY_RIGHT_HEAD_UP',['contact'])*SWING_CLIP_MS;
const SWING_FOLLOW_MS   = clipPhaseEndFrac('batter.swing_back.BODY_RIGHT_HEAD_UP',['followthrough'])*SWING_CLIP_MS;

/* ── v209: 리드오프 ───────────────────────────────────────────────────────
   [왜] 루상 주자가 투구마다 못 박힌 듯 정지해 있었다(영상 검토: 1루주자가 6구 동안
     좌표 변화 0 — 12초간 완전 정지). 야구 화면의 기본 리듬은 '투구 때 리드를 잡고
     타격이 없으면 귀루'다. 이게 없으면 주자가 있어도 화면이 죽어 보이고,
     사용자가 말한 '전체적으로 주루가 미흡하다'는 인상의 상당 부분이 여기서 나온다.
   [안전] 타구가 나오면 각 연출이 주자 좌표를 자기 기준으로 다시 잡으므로
     리드 위치에서 이어져도 문제가 없다(오히려 실제 야구에 가깝다).
     타석 경계의 setRunnersToBases 가 베이스 위로 확정하므로 누적 드리프트도 없다. */
const LEADOFF_FRAC = 0.11;          // 다음 베이스까지 거리의 11% (≈3 m — 실제 리드 폭)
const LEADOFF_MPS  = 4.2;           // 종종걸음. 전력질주가 아니다
/* ⚠ 리드오프는 `run:false` 로 움직인다. `run` 플래그는 motion_contract 가 표본을
   'runner'(주루, 5~10 m/s 밴드) 와 'reposition'(자리 옮김) 으로 나누는 기준이다.
   리드는 주루가 아니므로 주루 밴드의 중앙값을 끌어내리면 안 된다.
   화면 포즈는 플래그가 아니라 **실제 변위**로 정해지므로(v200/v201), 플래그를 내려도
   리드 중에는 제대로 걷는/뛰는 모션이 나온다(화면 14 m/s ≫ STAND_MAX_MPS 1.5). */
/* v213: 리드오프/귀루가 공유하는 일련번호. 겹치는 클로저가 서로의 플래그를
   내리지 못하게 한다(위 주석 참조). */
let _leadSeq = 0;
function leadOffRunners(){
  if(gameSkipped || inningSkip) return;
  for(let i=0;i<3;i++){
    const r=SC.runners[i];
    if(!r || !r.vis || r.act) continue;
    const nb = BASEPT[i+2] || BASEPT.home;
    const home = occXY(i+1);
    // 이미 베이스를 벗어나 있으면(도루·진루 연출 중) 건드리지 않는다.
    /* v213 [#23]: 이 가드가 **자기 자신의 귀루 연출**까지 막았다. 비차단 returnLeadRunners 가
       아직 돌고 있으면 주자는 베이스에서 2 유닛 넘게 떨어져 있고, 그러면 다음 투구의 리드가
       통째로 건너뛰어진다 — 투구마다 뛰었다 섰다를 반복하게 된 원인이다.
       리드 연출 중인 주자는 통과시킨다(runActor 의 stopTweens 가 현재 좌표에서 이어 붙인다). */
    if(!r._lead && Math.hypot(r.x-home.x, r.y-home.y) > 2) continue;
    const lx = home.x + (nb.x-home.x)*LEADOFF_FRAC;
    const ly = home.y + (nb.y-home.y)*LEADOFF_FRAC;
    (async()=>{
      /* ⚠ v213: 토큰으로 지킨다. 새 runActor 가 stopTweens 로 앞선 await 를 해제하면
         옛 클로저가 이어서 이 플래그를 내려, **아직 리드 중인데** _lead=false 가 된다.
         그러면 그 프레임들이 base running 표본에 섞여 밴드 중앙값을 4.2 로 끌어내린다
         (v203 의 _walkUpToken 과 같은 해답). */
      r._lead=true; const _tok = ++_leadSeq; r._leadTok = _tok;
      try{
        await runActor(r, lx, ly, {mps:LEADOFF_MPS, minMs:150, run:false});
        /* v244 [검토 4차 — 36차 '귀루 뒷걸음' 과 같은 계열 · v213 부터] 다른 리드 · 귀루(또는 도루)가 이 이동을 이어받으면 stopTweens 가 위 await 를
           일찍 풀고, 옛 클로저가 여기서 마운드를 보게 덮어써 **새 이동이 뒷걸음**이 됐다(볼넷: 결정구 뒤의 귀루와 playEvent 의 귀루가 같은 프레임에 겹침).
           이 클로저가 아직 주자를 쥐고(토큰) 실제로 도착했을 때만 마무리한다 — 이어받은 쪽이 자기 마무리를 한다. */
        if(r._leadTok === _tok && Math.hypot(r.x-lx, r.y-ly) < 1){ r.run=false; faceActor(r, MOUND.x, MOUND.y); }
      }catch(e){}
      if(r._leadTok === _tok) r._lead=false;
    })();
  }
}
function returnLeadRunners(opt){
  const _o = opt || {};
  if(gameSkipped || inningSkip) return Promise.resolve();
  const jobs=[];
  for(let i=0;i<3;i++){
    const r=SC.runners[i];
    if(!r || !r.vis || r.act) continue;
    const home = occXY(i+1);
    const d = Math.hypot(r.x-home.x, r.y-home.y);
    if(d < 1 || d > 22) continue;        // 제자리거나, 리드 범위를 넘어선 진루 중이면 건드리지 않는다
    jobs.push((async()=>{
      r._lead=true; const _tok = ++_leadSeq; r._leadTok = _tok;   // v213: 위와 같은 토큰
      try{
        await runActor(r, home.x, home.y,
          {mps:_o.mps||LEADOFF_MPS, minMs:_o.minMs!=null?_o.minMs:150, run:false});
        if(r._leadTok === _tok && Math.hypot(r.x-home.x, r.y-home.y) < 1){ r.run=false; faceActor(r, MOUND.x, MOUND.y); }   // v244: 위 리드와 같은 이유
      }catch(e){}
      if(r._leadTok === _tok) r._lead=false;
    })());
  }
  return Promise.all(jobs);
}
/* v213 [#21]: 소리가 클립 **시작** 프레임에 있어, 타자가 자세를 잡는 순간(투수는 아직 다리를
   들고 있다) 휙 소리가 나고 정작 배트가 지나가는 프레임에는 아무 소리도 없었다 — 0.74초 어긋남.
   접촉 시각으로 예약한다(actAt 이 쓰는 지연 관용구와 같은 형태).
   silent=true 는 인플레이 타격용 — 그때는 animateGroundOut/animateHit 가 bat_hit 를 울리므로
   여기서 또 울리면 '휙+깡' 이중음이 된다. */
async function swingBat(silent){
  if(gameSkipped||inningSkip)return;
  if(!silent) setTimeout(()=>{ if(!gameSkipped&&!inningSkip) gameSfx('bat_miss',{gain:0.55}); },
                        Math.max(0, SWING_CONTACT_MS)/Math.max(1,gameSpeed));
  playAct(SC.batter,'swing',SWING_CLIP_MS);
  // v198: 스윙 뒤 '준비 자세 복귀' 구간까지 통째로 기다리지 않는다.
  //   복귀 셀은 계속 재생되지만(버려지는 셀 없음) 다음 연출은 팔로스루에서 이어진다.
  await sleep(SWING_FOLLOW_MS);
}
// Shared live/result pitch timeline. Release and contact use the pack markers;
// speed is applied once by sleep/ballArc/playAct, not divided twice.
/* inPlay: 타구가 나오는 투구. holdAtPlate 는 '공을 플레이트에 남긴다' 는 뜻인데,
   v211 까지 그 플래그가 '포수가 포구하지 않는다' 까지 겸해서 **삼진 결정구에서 포수가
   조각상**이었다(야구에서 가장 결정적인 포구인데). 두 뜻을 분리한다. */
/* ══ v213 [#17] 코스·구종·구속을 화면에 그린다 ═══════════════════════════════════
   [실측] 유저가 매 구 코스(몸쪽/한가운데/바깥쪽)와 구종을 직접 고르는데, 공은 언제나
     **똑같은 한 점**으로 똑같은 포물선 높이로 똑같은 시간에 날아갔다. '볼' 판정이 난 공이
     홈플레이트 한가운데를 정확히 가르고, 다음 '스트라이크' 도 같은 자리에 꽂혔다.
     구속도 travelMs 의 하한 180 ms 가 전 구간을 삼켰다 — 26 m/s → 194 ms,
     43 m/s → 117 ms 인데 180 으로 클램프돼 실제 폭이 **7%** 로 줄었다(설계는 65% 차이).
   [고침] 엔진이 이미 손에 쥐고 있는 course·arch 를 연출로 흘려보낸다. 새 원화는 없다 —
     도착점과 포물선 높이와 비행 시간만 바뀐다.
   opt = { course, arch, isBall, foul } */
async function animatePackPitch(willSwing,holdAtPlate=false,inPlay=false,opt,trialFair=false){
  if(gameSkipped||inningSkip)return;
  const _gen=_playGen;     // v266: 중단(stopLoop · 백그라운드) 뒤 남은 고리가 새 경기 위에서 던지지 않게
  await awaitBallHome();   // v209: 앞 플레이의 포수 귀구가 끝나야 다음 공을 던진다
  await awaitCatcherHome();   // v211: 포수가 홈에 없으면 던지지 않는다(영상검토 ⑩)
  await camSettleIdle(700);   // v210: 기본 시점으로 돌아온 뒤에 던진다(F8)
  /* v234: 걸어 돌아오는 외야수가 정위치에 닿은 뒤에 던진다(상한 1.5초). 걷는 외야수가 없으면 await 자체를 하지 않는다 —
     빈 await 한 번(마이크로태스크 한 칸)도 다른 비동기 흐름과의 순서를 바꿔, 삼진 연출의 공이 한 프레임 튀는 경합을 뒤집었다(visual_qa [17] — 시드 42). */
  if(_ofAnyReturning()) await awaitOutfieldReturn(FIELDER_RETURN_WAIT_MS);
  if(gameSkipped||inningSkip||_gen!==_playGen)return;
  leadOffRunners();        // v209: 투구와 함께 루상 주자가 리드를 잡는다
  const p=SC.fielders.pitcher,c=SC.fielders.catcher;
  /* v211: 앞 플레이의 귀구로 공은 **포수 미트에 보이는 상태**로 남아 있다.
     그대로 마운드 좌표를 대입하면 한 프레임에 29.7 m 를 건너뛴다(검출기 F12 실측,
     (274,343.4)→(268,280) / 16 ms = 화면 1858 m/s). 실제 야구처럼 포수가 투수에게
     되돌려 준다 — 짧은 토스라 템포를 해치지 않고, v207 이 송구에 쓴 이음새와 같은 처리다. */
  /* ⚠ v213 [사용자 지시] "포수가 루수나 수비수들에게서 공을 받았을 때 다시 투수에게 공을 주지 말 것."
     v212 는 공이 포수 미트에서 마운드로 순간이동하는 것을 막으려 **진짜 송구**를 넣었는데,
     그 되돌림 자체가 군더더기라는 지적이다. 송구를 없애되 순간이동은 만들지 않는다 —
     **보이지 않게 한 뒤** 좌표를 옮긴다(보이지 않는 이동은 화면에 없다). */
  if(SC.ball.vis){ SC.ball.vis=false; await sleep(Math.max(40, 80/gameSpeed)); }

  SC.ball._held=null;                       // v211: 투구 전에는 아무도 공을 들고 있지 않다
  SC.ball.vis=false;SC.ball.x=MOUND.x;SC.ball.y=MOUND.y;SC.ball.z=0;
  if(p)p.dir=0;
  /* v266 [v12 풀카운트 1.36초 — 다음 투구 준비와 병행]: 3-2 판정 0.91초(연출 시계)에 투구 동작을 시작해, 컷인이 걷힌 직후 공이 손을 떠난다.
     투구 동작만 그 순간까지 기다린다 — 전술 · 투구 선택창은 막지 않고, 시간이 됐다고 저절로 던지지도 않는다. */
  if(curFullCount && !curFullCount.gated && window.C9Major){
    curFullCount.gated=true;
    const _w=C9Major.untilWindup(curFullCount);
    if(_w>0){ await sleep(_w); if(gameSkipped||inningSkip||_gen!==_playGen) return; }
  }
  playAct(p,'pitch',PITCH_CLIP_MS);
  const _p0 = performance.now(), _until = ms=>Math.max(0, ms-(performance.now()-_p0)*gameSpeed);   // v267: 타이머가 늦어도 릴리스 · 스윙 시각이 밀려 쌓이지 않게 시계로 잰다
  /* 손에 공이 그려진 셀(release 까지)에는 외부 공을 띄우지 않는다 — 공이 두 개로 보인다.
     릴리스 직후부터 별도 공이 날아간다. 이 시점은 워프된 타임라인에서 계산한다. */
  const toContact = Math.max(0, SWING_CONTACT_MS);
  // 스윙은 '공이 홈에 닿는 순간' 과 접촉 셀이 맞도록 역산해서 시작한다.
  const _o = opt || {};
  /* 코스: 몸쪽(+) / 한가운데(0) / 바깥쪽(−). 볼이면 존 밖으로 더 밀어낸다.
     ⚠ 값은 논리 유닛이다. 스트라이크존 폭이 약 10 유닛이라 ±4 면 존 안에서 갈린다. */
  const _cz = {'몸쪽':4, '한가운데':0, '바깥쪽':-4}[_o.course] || 0;
  const _ballOff = _o.isBall
    ? { x:(_cz>=0?1:-1)*(3+Math.random()*2), y:(Math.random()<0.5?-1:1)*(4+Math.random()*3) }
    : { x:0, y:0 };
  const _bat = willSwing && (inPlay || trialFair || _o.foul) && !_o.hbp && DOT9.on;   // v267: 방망이에 맞는 공 — 새 그림의 방망이 높이로, 맞는 그림이 나오는 순간에 닿는다
  let _tx = PLATE.x + _cz + _ballOff.x;
  let _ty = PLATE.y - 6 + _ballOff.y;
  /* ══ v214 [사용자 지시] "사구 시 선수 몸에 맞는 타격 같은 느낌이 있었으면 좋겠음" ══
     [실측] 일반 사구(벤치클리어링이 아닌 경우)에는 **임팩트가 아예 없었다** —
       04-engine 이 animatePitchLight(…{isBall:true}) 로 평범한 볼 하나를 던지고
       '사구' 글자만 띄웠다. 공은 타자 몸을 스치지도 않고 포수 미트로 들어갔다.
       슬로모션 연출(animateHBPPitch)은 **벤치클리어링에만** 걸려 있었다.
     [고침] 도착점을 타자 몸으로 돌린다. 포수 포구·미트 소리는 건너뛴다 —
       공이 미트에 닿지 않기 때문이다. 임팩트는 hbpImpact 가 맡는다. */
  if(_o.hbp){ _tx = _o.hbp.x; _ty = _o.hbp.y; }
  if(_bat) _ty = c9BatY();
  /* 구종별 포물선. 파워는 낮고 곧게, 브레이킹은 크게 떨어지고, 무브먼트는 그 사이. */
  const _arc = {'파워':9, '브레이킹':20, '무브먼트':14}[_o.arch] || 13;
  /* ⚠ 하한 180 → 120. 공은 클립이 아니므로 HARD_CEL_MS 와 무관하다.
     이 한 줄이 '레전드와 캐치볼러의 공이 구분되지 않는다' 의 원인이었다. */
  const flightMs = travelMs(MOUND.x,MOUND.y,_tx,_ty, pitchMps(actorStat(p,60)), 120);
  const swingLead = Math.max(0, PITCH_RELEASE_MS + flightMs - toContact);
  let waited=0;
  if(willSwing && swingLead>0){ await sleep(DOT9.on ? _until(swingLead) : swingLead); waited=swingLead; }
  if(gameSkipped||inningSkip)return;
  if(willSwing) swingBat(inPlay);   // v213 [#21]: 인플레이는 bat_hit 가 따로 울린다
  if(PITCH_RELEASE_MS>waited){ await sleep(DOT9.on ? _until(PITCH_RELEASE_MS) : PITCH_RELEASE_MS-waited); waited=PITCH_RELEASE_MS; }
  if(gameSkipped||inningSkip)return;
  gameSfx('pitch');
  SC.ball.x=MOUND.x-6;SC.ball.y=MOUND.y-14;SC.ball.vis=true;
  /* v212: 포구 클립을 **receive 셀이 도착 프레임과 겹치도록** 미리 틀고,
     인플레이가 아닌 모든 투구(삼진 결정구 포함)에서 포수가 실제로 받는다. */
  /* v213: #17 로 비행시간이 120~194 ms 가 되면서 `flightMs - CATCH_RECEIVE_MS`(346) 가
     항상 0 이 됐다 — 즉 클립이 릴리스와 동시에 시작해 receive 셀이 도착보다 150~220 ms
     **늦는다.** v212 가 고친 '없는 공을 잡는 시늉' 이 그대로 되살아난다.
     지연으로는 못 맞추므로(음수가 필요하다) **클립을 줄여** receive 를 도착에 맞춘다.
     k = flightMs / CATCH_RECEIVE_MS → receive 시각 = CATCH_RECEIVE_MS*k = flightMs.
     6셀 × k 가 HARD_CEL_MS(34) 아래로 내려가지 않는지 actWallMs 가 지켜 준다. */
  if(!inPlay && !_o.foul && !_o.hbp && c){
    const _ck = Math.max(0.2, Math.min(1, flightMs / Math.max(1, CATCH_RECEIVE_MS)));
    /* ⚠ 요청 ms 를 함께 넘기면 안 된다 — actWallMs 는 `Math.max(requestedMs, tl.duration*k)` 라
       CATCH_CLIP_MS(=클립 길이) 를 넘기는 순간 배율이 **무효가 된다**(v210 의 {actMs:180} 과 같은 함정).
       0 을 넘겨 배율만 쓰게 한다. */
    playAct(c, 'catch', 0, _ck);
  }
  // 투구 구속은 투수 등급에서 나온다(캐치볼러 ≈ 94 km/h → 레전드 ≈ 155 km/h).
  let _fly = flightMs;
  if(_bat && SC.batter.act && SC.batter.act.key==='batter.swing_back.BODY_RIGHT_HEAD_UP'){
    const _left = SC.batter.act.t0 + SC.batter.act.dur*DOT9.contactAt - performance.now();   // 맞는 그림까지 남은 화면 시간
    _fly = Math.max(90, Math.min(flightMs*1.6, _left*gameSpeed));
  }
  await ballArc(_tx,_ty,_fly,_arc,easeIn);
  /* v212: 라이브 경로에는 **포구 소리가 없었다.** 같은 소리가 countBuildup(05-playback)에
     있지만 그 경로는 _liveBuildup 때문에 실제 경기에서 절대 실행되지 않는 죽은 코드다.
     중계의 기본 메트로놈이 빠져 있어 투구 시퀀스가 음소거처럼 들렸다. */
  /* ══ v213 [#19] 파울 ═══════════════════════════════════════════════════════
     파울인데 화면에서는 배트가 공을 그냥 지나가고 공이 그대로 포수 미트에 꽂혔다.
     소리도 헛스윙 바람(bat_miss)뿐 — 전용 `bat_foul`(08-audio)은 정의만 있고
     **코드베이스 어디에서도 호출되지 않는 죽은 코드**였다. 파울은 타석마다 자주 나온다.
     백네트 쪽으로 높게 튀겨 화면 밖으로 보낸다(위에서 본 화면에서 파울로 읽힌다). */
  if(_o.foul && !gameSkipped && !inningSkip){
    gameSfx('bat_foul', {gain:0.85});
    if(c) playAct(c, 'block', 380);
    const _fx = PLATE.x + (Math.random()<0.5?-1:1)*(18+Math.random()*16);
    await ballArc(_fx, PLATE.y+34, Math.max(220, 420/gameSpeed), 40, easeOut, true);   // v213: 백네트로 뜨는 파울 — 송구도 투구도 아니다
    SC.ball.vis=false; SC.ball.x=MOUND.x; SC.ball.y=MOUND.y; SC.ball.z=0;
    returnLeadRunners();
    return;
  }
  /* v214: 사구는 공이 미트에 닿지 않는다 — 포구 소리를 내면 안 된다. */
  if(_o.hbp){ SC.ball.vis=true; return; }
  if(willSwing && (inPlay || trialFair) && !_o.foul && !_o.hbp) Try6.contact(SC.batter);
  if(!inPlay) gameSfx('mitt', {gain: willSwing ? 0.72 : 0.85});
  if(holdAtPlate){SC.ball.vis=true;return;}
  SC.ball.vis=false;
  /* 팔로스루가 보일 만큼만 유지한다. v197 은 여기서 1160 ms 를 더 기다려
     8셀 투구(915 ms)보다 긴 '정지 화면'이 붙었고, 그것이 "투구가 느리다"의 절반이었다. */
  await sleep(willSwing?Math.max(180,SWING_FOLLOW_MS-SWING_CONTACT_MS):220);
  /* v209: 여기까지 왔다는 것은 **타구가 나오지 않은 공**이라는 뜻이다 —
     인플레이 타격과 결정구는 위 `if(holdAtPlate){…return;}` 에서 이미 빠져나갔다
     (animatePitch 는 holdAtPlate=true 고정, 04-engine 의 삼진·인플레이 경로도 true 를 넘긴다).
     그러니 파울·헛스윙(willSwing=true)도 함께 귀루시킨다 — 공이 죽었으면 주자는 베이스로 돌아온다.
     ⚠ 이 호출만으로는 부족하다. 타석을 끝내는 투구는 조기 반환으로 여기에 닿지 않으므로,
       남은 리드는 playEvent 가 **좌표 확정 전에** 회수한다. */
  returnLeadRunners();
  SC.ball.x=MOUND.x;SC.ball.y=MOUND.y;SC.ball.z=0;
}
/* ══ v214 [사용자 지시] "사구 시 선수 몸에 맞는 타격 같은 느낌" ═══════════════════
   [무엇이 '타격 같은 느낌' 을 만드는가] 새 원화 없이 넷을 겹친다.
     ⓐ 히트스톱 — 접촉 프레임에서 잠깐 모든 것이 멈춘다. 게임의 타격감은 대부분 여기서 나온다.
     ⓑ 카메라 펀치 — 짧게 들어갔다 나온다(기존 camToActor/camToIdle).
     ⓒ 섬광 — burstSparks(기존 헬퍼, 홈인 폭죽과 같은 것).
     ⓓ 소리 — 새 키 `hbp`(나무 공명이 없는 둔탁한 '퍽', 08-audio). 음원 파일은 늘지 않는다.
   ⚠ 리코일은 반드시 **좌표 대입**으로 한다. 트윈을 쓰면 actorPackPose 가 _moving 을 켜
     타격 자세가 달리기 사이클로 바뀌고 표시 배율이 1.35 → 1.00 으로 떨어진다(v213 #24-b 실측).
   ⚠ 히트스톱은 배속으로 완전히 나누지 않는다 — 3배속에서 0 이 되면 임팩트가 사라진다. */
const HBP_STOP_MS = 120;          // 히트스톱(접촉 정지)
async function hbpImpact(hbX, hbY){
  const b = SC.batter;
  if(!b || gameSkipped || inningSkip) return;
  const bx0 = b.x, by0 = b.y;
  stopTweens(b); b.act = null; b.run = false;
  gameSfx('hbp', {gain:1.0});
  burstSparks(hbX, hbY);
  SC.ball.x = hbX; SC.ball.y = hbY; SC.ball.z = 0; SC.ball.vis = true;
  releaseBall();
  camToActor(b, camZoom*1.14, 90);                       // ⓑ 펀치 인
  await sleep(Math.max(70, HBP_STOP_MS/Math.max(1, gameSpeed*0.5)));   // ⓐ 히트스톱
  /* ⚠ v214: 밀리는 폭은 **미터로** 따진다. v213 이 벤치클리어링 연출에 쓰던 10 유닛은
     FIELD_UX(3.6 유닛/m) 기준 2.8 m 다 — 사람이 사구에 2.8 m 밀려나지 않는다.
     4 유닛 ≈ 1.1 m 로 줄여 '한 걸음 휘청' 으로 읽히게 한다. */
  b.x = bx0-4; b.y = by0+2.5;                            // 맞고 휘청인다
  await sleep(Math.max(120, 240/gameSpeed));
  b.x = bx0-2.5;  b.y = by0+1.5;                         // 웅크렸다가
  await sleep(Math.max(90, 170/gameSpeed));
  camToIdle(280);                                        // ⓑ 펀치 아웃
  /* ══ v215 [사용자 지시 ⑨] "사구 시 떨어진 공을 굳이 포수가 주우러 가지 않아도 됨" ══
     [실측] 굴절 착지가 `(hbX-18, hbY+14)` = **(249,344)**, 포수 정위치 **(274,343.4)** —
       거리 **10.1 m**(pro). BALL_PICKUP_M(3.0) 을 크게 넘으니 아래 fetchBallIfLoose 가
       **항상** 포수를 걷게 한다. 영상에서도 3.60~4.68초에 25 유닛을 걸어갔다.
       그리고 그 뒤 17 ms 만에 원위치로 **순간이동**한다(1471 유닛/s).
     [더 중요한 것] 그렇게 주우러 가 봐야 **아무 결과도 남지 않는다** — 바로 아래에서
       공은 숨겨져 마운드로 리셋된다. 사구에는 startBallHome 이 아예 돌지 않는다.
     [고침] 공을 **포수 발 앞**(1.8 m)에 떨어뜨린다. 그러면 fetchBallIfLoose 가
       '가까우니 갈 것 없다' 로 즉시 반환하고, holdBall 이 그 자리에서 집는다.
       사구는 죽은 공이니 굴러갈 이유도 없다.
     ⚠ 여기서 beyondM 을 쓰면 안 된다 — clampToField 의 minR(60)·방위창(−135~−45) 이
       홈플레이트 바로 뒤(포수 자리, PLATE 기준 방위 +90°)를 엉뚱한 곳으로 투영한다.
     ⚠ 착지를 다시 3 m 밖으로 보내면 포수가 걷는 그림이 그대로 돌아온다. */
  const _cc = SC.fielders.catcher;
  const _ccx = _cc ? _cc.x : PLATE.x, _ccy = _cc ? _cc.y : PLATE.y + 8;
  const _vx = hbX - _ccx, _vy = hbY - _ccy;
  const _vm = Math.hypot(_vx/FIELD_UX, _vy/FIELD_UY) || 1;      // 포수→충돌점 미터 거리
  const _k  = Math.min(1, 1.8 / _vm);                            // 포수에게서 1.8 m
  await ballArc(_ccx + _vx*_k, _ccy + _vy*_k,
                Math.max(160, 280/gameSpeed), 8, easeOut, true);
  /* ⚠ v214 [검출기 H6]: fetchBallIfLoose 는 공이 BALL_PICKUP_M(3 m) 안이면 **그냥 반환한다** —
     '가까우니 굳이 달려갈 것 없다' 는 뜻이지 '주웠다' 는 뜻이 아니다. 평소에는 뒤따르는
     throwFrom 의 이음새가 주워 주지만, 사구에는 그 송구가 없다. 그래서 튄 공이
     타자 발치에 보이는 채로 남았다(실측 12회 중 4회). 여기서는 명시적으로 쥐게 한다. */
  await fetchBallIfLoose(SC.fielders.catcher);
  if(SC.ball.vis && !SC.ball._held) holdBall(SC.fielders.catcher);
  await sleep(Math.max(80, 170/gameSpeed));            // 포수가 쥔 것을 보여 준 뒤
  /* 사구는 **죽은 공**이다. 회수를 보여 준 다음 경기에서 빼고 마운드로 돌린다.
     ⚠ 여기서 숨기지 않으면, 타석 경계의 snapFieldersHome 이 포수를 좌표 대입으로 옮기며
       followHeldBall 이 소유권을 놓아(v212 계약) 공이 홈플레이트 옆에 **보이는 채로 남는다**
       (검출기 H6 실측 12회 중 4회). 보이지 않는 이동은 화면에 없다. */
  SC.ball.vis=false; SC.ball.x=MOUND.x; SC.ball.y=MOUND.y; SC.ball.z=0; releaseBall();
  b.x = bx0; b.y = by0; b.dir = 4;                        // 타석 복귀
  /* v215 [지시 ⑨의 부수효과]: 포수가 10 m 를 걸어가 줍던 구간이 사라지면서 사구 박자가
     약 1초 짧아졌다. 그 바람에 타자가 타석에 **돌아오자마자** 1루로 떠나,
     '밀렸다가 제자리로 돌아온다' 가 화면에 남지 않는다
     (검출기 H3 실측: 리코일 12/12 → 4/12, 최대 밀림 1.99 m → 2.82 m —
      1루로 걸어 나가는 첫 걸음이 리코일로 읽혔다).
     맞고 휘청인 사람이 자세를 고쳐 잡는 한 박자를 둔다 — 그래야 '털고 걸어 나간다' 로 읽힌다.
     ⚠ 이 한 박자를 빼면 리코일이 화면에서 사라진다. */
  await sleep(Math.max(110, 230/gameSpeed));
}
/* 일반 사구 — 벤치클리어링이 아닐 때. 슬로모션은 쓰지 않되 임팩트는 똑같이 준다. */
async function animateHBPBeat(opt){
  if(gameSkipped || inningSkip) return;
  const b = SC.batter;
  const _h9 = DOT9.on;                                    // v267: 새 그림은 기준점이 두 발 한가운데라 몸통(허리 높이)을 맞힌다
  const hbX = (b ? b.x : PLATE.x) + (_h9?5:8);
  const hbY = (b ? b.y : PLATE.y) - (_h9?10:6);
  const _o = Object.assign({}, opt || {}, {isBall:true, hbp:{x:hbX, y:hbY}});
  await animatePackPitch(false, false, false, _o);
  await hbpImpact(hbX, hbY);
}
async function animatePitch(willSwing,opt,trialFair){return animatePackPitch(willSwing,true,false,opt,trialFair);}   // v244: opt 없으면 종전과 같다
async function animateStrikeout(finalPitchAlreadyShown){
  // v192: 라이브 카운트 경로에서는 3스트라이크 결정구가 이미 animatePitchLight()로 화면에 나왔다.
  // 결과 연출에서 ballArc를 다시 호출하면 마운드에서 공이 한 번 더 날아오는 '삼진 중복 투구'가 된다.
  const cRef = SC.fielders.catcher;
  const cx = cRef ? cRef.x : PLATE.x;
  const cy = cRef ? cRef.y : PLATE.y+8;
  if(!finalPitchAlreadyShown){
    /* ══ v215 [검출기 F22] "공이 스스로 포수에게 온다" ════════════════════════════
       [실측] {"to":"catcher","ms":264,"ball_travelled_m":26.7,"fielder_moved_m":0.0}
       [원인] v214 부터 플레이는 **투수 손**에서 끝난다(지시 ④). 예전에는 공이 포수 미트에
         남아 있어서 이 호가 0 m 짜리 '포구 동작' 이었는데, 이제 마운드에서 26.7 m 를
         날아온다 — 그런데 **던지는 동작이 없다.** 화면에서는 공이 혼자 날아오는 그림이다.
         v213 이 이 줄에 seam 을 붙인 것도 그때는 짧은 이음새였기 때문이다.
       [고침] 결정구를 아직 그리지 않은 경로이므로, 여기서 **투수가 실제로 던진다.**
         그러면 이것은 이음새가 아니라 투구다 — seam 표시를 떼고 밴드도 ball 쪽으로 돌린다.
       ⚠ 거리를 고정 ms 로 옮기지 않는다(v211 이 두 번 밟은 함정) — travelMs 로 잰다. */
    const _p = SC.fielders.pitcher;
    if(_p && !gameSkipped && !inningSkip){
      _p.dir = 0;
      playAct(_p, 'pitch', PITCH_CLIP_MS);
      await sleep(PITCH_RELEASE_MS);
      SC.ball.x = MOUND.x-6; SC.ball.y = MOUND.y-14; SC.ball.z = 0; SC.ball.vis = true;
    }
    await ballArc(cx, cy-6,
                  travelMs(SC.ball.x, SC.ball.y, cx, cy-6, pitchMps(actorStat(_p, 60)), 120),
                  9, easeIn);
  }
  else {
    /* v206: 좌표 대입은 공을 미트로 **순간이동**시킨다(실측: 홈플레이트 위 (273,321) →
       미트 (274,337.4), 한 프레임 6.7~8.2 m. play_feel F12 4건이 전부 이 삼진 경로였다).
       v192 가 막으려던 것은 **마운드에서 공이 한 번 더 날아오는** 투구 중복이다.
       있던 자리에서 미트까지 짧게 이어 주는 것은 중복이 아니라 포구 동작 그 자체다. */
    /* ══ v215b [검출기 F22] 이 줄이 공을 **5.3 m 끌어당기고 있었다** ═══════════════
       [실측] {"to":"catcher","ms":134,"start_gap_m":8.1,"seam_travelled_m":5.3,
               "episode_m":5.3,"fielder_moved_m":0.0} — 120초 판 7회 중 3회 재현.
       [원인] 위 주석의 전제는 "공이 홈플레이트 위에 있다" 였다. 파울팁·앞 플레이 잔여 등
         공이 멀리 있는 경로가 있고, 그때 이 호는 **포구 동작이 아니라 공이 혼자 날아오는
         그림**이 된다. 포수는 한 발도 움직이지 않는다.
       [원인 ②] `90` 은 **고정 ms** 다 — 거리를 고정 ms 로 옮기지 않는다는 규칙을
         이 줄이 어기고 있었다(5.3 m / 90 ms = 화면 59 m/s).
       [고침] 집을 수 있는 거리(BALL_PICKUP_M) 안일 때만 이어 준다. 그보다 멀면
         공을 **숨겼다가 미트에 놓는다** — 바로 아래 `!vis` 경로가 이미 하는 일이고,
         화면에서는 컷이지 순간이동이 아니다. 거리는 travelMs 로 잰다. */
    const _cd = SC.ball.vis ? metresBetween(SC.ball.x, SC.ball.y, cx, cy-6) : 99;
    if(SC.ball.vis && _cd <= BALL_PICKUP_M){
      await ballArc(cx, cy-6,
                    travelMs(SC.ball.x, SC.ball.y, cx, cy-6, 9, 90), 3, null, true);   // v213: 같은 이유
    }
    else {
      /*  ⚠ v215b 1차 시도는 같은 틱에서 vis 를 껐다 켰다 — **숨은 프레임이 없어서**
          공이 한 프레임에 8.4 m 뛰는 그림이 됐다(F12 3/4판, dt_ms 18~20, 418 m/s).
          F22 를 F12 로 바꿨을 뿐이다. 실제로 **몇 프레임 동안 안 보여야** 컷이 된다. */
      SC.ball.vis=false;
      await sleep(Math.max(50, 90/gameSpeed));
      SC.ball.x=cx; SC.ball.y=cy-6; SC.ball.z=0; SC.ball.vis=true;
    }
  }
  gameSfx('mitt'); gameSfx('strike'); gameSfx('strikeout', {gain:0.9});              // 포구·삼진 판정 프레임
  await sleep(Math.max(80, 140/gameSpeed));
  SC.ball.vis=false;                        // 공 숨김(잔상 제거)
  SC.ball.x=MOUND.x; SC.ball.y=MOUND.y; SC.ball.z=0;   // 마운드로 리셋(다음 투구 대기)
  await sleep(Math.max(60, 120/gameSpeed));
}

/* v209: 결과 중계(로그)를 **필드 연출과 같은 프레임**에 띄운다.
   [왜] 기존엔 msg 를 만들어 두고 `await animate…()` 로 연출을 전부 끝낸 뒤에 addComm 했다.
     실측(v208): 화면에 '아웃!' 이 뜨고 로그가 뜨기까지 땅볼 1.5초, 플라이 2.3~2.4초 지연.
     (삼진·안타는 연출 안에서 텍스트를 띄워 0.00초로 일치 — 범타 아웃만 어긋나 있었다.)
     보는 사람에겐 "이미 아웃인데 중계가 뒤늦게 따라오는" 화면이 된다.
   [방식] 연출 진입 전에 arm 해 두고, 연출이 아웃을 선언하는 지점에서 flush 한다.
     연출이 flush 하지 않았으면 종전대로 꼬리에서 출력한다(경로 누락에 안전). */
let _resComm = null, _resShown = false;
function armResultComm(msg, cls, onShow){ _resComm = {msg, cls, onShow}; _resShown = false; }
function flushResultComm(){
  if(_resComm && !_resShown){ addComm(_resComm.msg, _resComm.cls); _resShown = true; _resComm.onShow?.(); }
}
// ════════════ 아웃 ════════════
async function animateGroundOut(event, side){
  (function(){ const _b = !!(event && (event.outType==='번트' || event.outType==='번트실패'));
    gameSfx(_b ? 'bat_bunt' : 'bat_hit', {gain: _b ? 1.0 : 0.9}); })();   // v158: 번트는 전용 소리                    // 인플레이 타격 순간
  // 처리 야수 결정 — 번트는 포수/투수/코너 내야수가 대시해서 처리(c_charge/p_catch),
  //   일반 땅볼은 내야수 + 낮은 확률로 투수 앞 땅볼(p_catch).
  const isBunt = !!(event && (event.outType==='번트' || event.outType==='번트실패'));
  let fid;
  /* v211: 번트는 **타구가 어디로 굴렀는지 먼저 정하고, 가장 가까운 야수**가 처리한다.
     [왜] 예전엔 야수를 먼저 뽑아 25% 확률로 포수가 걸렸고, 번트 낙구점은 포수에게서
       11~19 m 였다. 포수는 달리기 원화가 없어 이동 상한에 걸리는 유일한 선수라
       그 거리가 곧 '말이 안 되게 느린 활공'(영상검토 ⑨)이 됐다.
     [효과] 실제 야구 그대로 — 홈플레이트 바로 앞 번트는 포수가, 라인 쪽은 코너 내야수가,
       투수 앞은 투수가 잡는다. 포수의 긴 이동이 **구조적으로 생기지 않는다.** */
  let tx, ty;
  if(isBunt){
    tx = PLATE.x + (Math.random()*30-15);
    ty = PLATE.y - 12 - Math.random()*16;
    fid = ['catcher','pitcher','3b','1b'].reduce((a,b)=>
      Math.hypot(FHOME[a].x-tx, FHOME[a].y-ty) <= Math.hypot(FHOME[b].x-tx, FHOME[b].y-ty) ? a : b);
  } else {
    fid = (Math.random()<0.12) ? 'pitcher' : choice(['1b','2b','ss','3b']);   // 12% 투수 앞 땅볼
    const _h = FHOME[fid] || {x:MOUND.x, y:MOUND.y};
    tx = _h.x+(Math.random()*22-11);
    ty = _h.y+(Math.random()*14);
  }
  const h = FHOME[fid] || {x:MOUND.x, y:MOUND.y};
  SC.ball.x=PLATE.x; SC.ball.y=c9BatY();
  const fielder=SC.fielders[fid];
  if(isBunt && fielder){
    // 번트 대시 처리: 포수 c_charge(대시) / 투수 p_catch / 코너 f_field.
    //   30%는 몸을 던져 슬라이딩 처리(c_slide·p_slide·f_slide) — 급한 타구를 낚아채는 연출.
    runActor(fielder, tx, ty+4, {minMs:200});
    const _lunge = Math.random()<0.30;
    const _act = _lunge ? 'slide' : ((fid==='catcher') ? 'charge' : (fid==='pitcher' ? 'catch' : 'field'));
    // v213 [#41]: 상수 300 ms 대신 **공 도착**에 맞춘다 — 글러브 내리는 셀이 보이지 않았다.
    if(!_groundLunge(fielder, _act, 520, tx, ty)) actAt(fielder, _act, _lunge?520:420, Math.max(0, hitFlightMs(tx,ty,'ground') - 320));
  } else if(fielder){
    // 투수 앞 땅볼: 25%는 강습 타구를 슬라이딩으로 막아냄(p_slide), 그 외 포구(p_catch).
    const _act = (fid==='pitcher') ? (Math.random()<0.25 ? 'slide' : 'catch') : 'field';
    if(!_groundLunge(fielder, _act, 500, tx, ty)) actAt(fielder, _act, _act==='slide'?500:380, Math.max(0, hitFlightMs(tx,ty,'ground') - 320));   // v213 [#41]
  }
  // ── 주자 진루: 실제 결과(finalBases)에 맞춰 이동한다. ──
  // v67: 기존엔 '1루 주자는 무조건 2루로 포스진루'시켰는데, 타자가 1루에서 아웃되면
  //   포스가 풀려 주자는 1루에 잔류(finalBases 기준)한다. 그런데 애니는 2루로 보내고
  //   직후 setRunnersToBases(finalBases)가 1루로 되돌려 '2루로 뛰다 1루로 순간이동'했다.
  //   → before(진루 전)와 after(finalBases)를 대조해, 실제로 베이스가 바뀐 주자만 이동시킨다.
  const before = (event && event.bases) || [null,null,null];
  const after  = (event && event.finalBases) || before;
  const nameToAfterBase = {};
  for(let j=0;j<3;j++){ if(after[j]) nameToAfterBase[after[j].name] = j; }
  let tmpIdx=0; const runnerJobs=[];
  for(let i=0;i<3;i++){
    if(!before[i]) continue;
    const nm = before[i].name;
    const destIdx = (nm in nameToAfterBase) ? nameToAfterBase[nm] : null;   // null=사라짐(득점/아웃)
    const _rr=SC.runners[i], _sp=occXY(i+1);
    /* v244 [검토 4차 — 36차 번트] 옛 누적 경로(번트)의 결정구는 리드만 하고 귀루하지 않는다(holdAtPlate) — 리드 지점의 주자를 숨기고 임시 주자를
       베이스에 세워, 번트 순간 주자가 2.7 m 뒤로 순간이동했다. 숨기기 전 자리(리드 범위 안)에서 이어 받는다.
       라이브 땅볼은 playEvent 가 귀루를 먼저 기다리므로 베이스 위 — 종전과 같다. */
    const _from = (_rr && _rr.vis && Math.hypot(_rr.x-_sp.x, _rr.y-_sp.y) <= 22) ? {x:_rr.x, y:_rr.y} : _sp;
    if(_rr) _rr.vis=false;
    const actor=SC.tempRunners[tmpIdx++];
    actor.x=_from.x; actor.y=_from.y; actor.name=nm||""; c9BindRoster(actor,before[i]); actor.vis=true; actor.run=false; actor.act=null;
    if(_from !== _sp){ actor.dir=_rr.dir; actor._flip=false; }
    actor._stat = (before[i] && typeof before[i].spd==="number") ? before[i].spd : null;
    if(destIdx===null){
      // v165: 홈인 후 즉시 소멸(vis=false) → 더그아웃으로 걸어 나간 뒤 사라짐
      runnerJobs.push((async()=>{ await walkPath(actor, i+1, 4, null); await scoreAtHome(actor); })());   // 홈인 → 더그아웃
    } else if(destIdx > i){
      // v212: 땅볼 포스 진루에는 그 베이스로 가는 송구가 없다 — 슬라이딩하지 않는다.
      runnerJobs.push((async()=>{ await walkPath(actor, i+1, destIdx+1, 360, false); })());
    } else {
      /* ══ v205: 같은 베이스에 잔류해도 **포스 주자는 일단 뛴다** ═══════════════
         [사용자 보고] "1루에 선수가 있는데 타격 후 타자가 달리기 시작하지만
           1루 주자가 멈춰있음" — play_feel F11 실측: 타자가 1루에 0.5 m 까지
           갔는데 1루 주자는 2.2초 동안 제자리.
         [야구] 타자가 주자가 되는 순간 앞이 막힌 주자는 뛸 수밖에 없다.
           타자가 1루에서 아웃되면 그때 포스가 풀려 되돌아온다 —
           **잔류 자체는 엔진 판정(finalBases)대로 맞다.** 빠져 있던 것은
           '뛰었다가 돌아오는' 구간이고, 그게 없으니 주자가 얼어 보였다.
         ⚠ 여기서 다시 제자리로 되돌리면 같은 제보가 그대로 돌아온다. */
      const _forced = !!before[0] && (i===0
        || (i===1 && !!before[0]) || (i===2 && !!before[0] && !!before[1]));
      if(_forced && !gameSkipped && !inningSkip){
        runnerJobs.push((async()=>{
          /* v209: `Math.min(3, i+2)` 는 **3루 주자(i=2)의 목표를 자기 베이스로 만든다.**
             BASE_OCC_OFF 가 전부 0 이라 occXY(3)===BASEPT[3] 이므로 변위가 정확히 0 이 되고,
             '제자리에서 달리기 모션만 150 ms×2' 가 된다(2사 만루 내야땅볼에서 발생).
             F11 은 1루 주변 주자만 보므로 이것을 잡지 못한다.
             코드베이스의 기존 관용구(leadOffRunners·animateFlyOut)와 같은 형태로 맞춘다 —
             i+2 는 2·3·4 이고 BASEPT 에 4 가 없으므로 3루 주자는 홈으로 간다. */
          const _nx = BASEPT[i+2] || BASEPT.home;
          const _lx = actor.x + (_nx.x-actor.x)*RUNNER_LEAD_FRAC;
          const _ly = actor.y + (_nx.y-actor.y)*RUNNER_LEAD_FRAC;
          await runActor(actor, _lx, _ly, {minMs:150});          // 포스 — 일단 뛴다
          await sleep(Math.max(70, 150/gameSpeed));
          await runActor(actor, _sp.x, _sp.y, {minMs:150});      // 포스 해제 — 귀루
          actor.run=false;
        })());
      } else {
        actor.run=false;   // 포스가 아니면 제자리(정상)
        if(Math.hypot(actor.x-_sp.x, actor.y-_sp.y) >= 1 && !gameSkipped && !inningSkip)   // v244: 리드 지점에서 이어 받았으면 베이스로 돌아온다
          runnerJobs.push((async()=>{ await runActor(actor, _sp.x, _sp.y, {mps:LEADOFF_MPS, minMs:150, run:false}); actor.run=false; faceActor(actor, MOUND.x, MOUND.y); })());
      }
    }
  }
  // 타자 1루로 — 베이스 바깥쪽(파울 라인 쪽)을 밟아 1루수(베이스 안쪽 커버)와 겹치지 않게.
  const b1=BASEPT[1];
  // 베이스에서 '홈→1루 연장(파울)' 방향 = 타자 주루 레인 바깥쪽
  const foulx=b1.x-PLATE.x, fouly=b1.y-PLATE.y, fl=Math.hypot(foulx,fouly)||1;
  const batX=b1.x+foulx/fl*10, batY=b1.y+fouly/fl*10;   // 타자: 베이스 바깥쪽
  /* v209: 타자는 **타구가 굴러가는 동안** 이미 달리고 있어야 한다.
     기존엔 야수 포구가 끝난 뒤(`await Promise.all([hitArc…])` 다음)에야 출발시켜,
     송구 도착과 타자 도착 사이에 긴 공백이 생겼다(영상 검토 183s: "1초간 한 걸음,
     다음 1초에 1루 도착"). 실제 야구는 배트에 맞는 순간 이미 달린다. */
  /* v210: 이 약속은 **기다리지 않는다.** 아웃이면 포구 순간 stopTweens 가 끊고,
     세이프(실책 등 다른 경로)면 그 경로가 알아서 완주시킨다. */
  runActor(SC.batter, batX, batY, {standing:true});
  // v198: 타구는 실제 타구 속도, 야수는 실제 주력으로 움직인다.
  await Promise.all([
    hitArc(tx,ty,'ground'),
    runActor(fielder,tx,ty,{minMs:200})
  ]);
  /* v213 [#41]: 포구 클립의 남은 셀을 마저 보여준 뒤에 팔을 든다. 예전엔 Promise.all 이
     풀리는 **같은 프레임**에 throwFrom 이 돌아, 공이 야수에게 흡수된 것처럼 보였다. */
  if(fielder && fielder.act && !gameSkipped && !inningSkip){
    const _rem = fielder.act.dur - (performance.now() - fielder.act.t0);
    if(_rem > 0) await sleep(Math.min(230, _rem)*gameSpeed);
  }
  if(fielder && fielder._lungeP && !gameSkipped && !inningSkip) await fielder._lungeP;   // v228: 슬라이딩이 공 위에서 끝난 뒤에 줍는다(아래 송구의 이음새가 공을 끌어 오지 않게)
  Try6.caught(fielder); gameSfx('catch');                                  // 내야 포구
  // 1루 송구 — 받는 야수는 베이스 '안쪽(2루 쪽)' 을 밟아 타자와 분리
  const first=SC.fielders['1b'];
  const innx=BASEPT[2].x-b1.x, inny=BASEPT[2].y-b1.y, il=Math.hypot(innx,inny)||1;
  const coverX=b1.x+innx/il*8, coverY=b1.y+inny/il*8;   // 받는 야수: 베이스 안쪽
  /* v209: 1루수가 타구를 처리하면 **1루 베이스를 아무도 밟지 않은 채** 그 좌표로 송구했다.
     공이 빈 자리에 떨어져 3초간 공중에 뜬 채로 남고, 그 상태에서 '아웃!' 이 선언됐다
     (영상 검토 184s·185s). 실제 야구대로 투수가 1루 커버로 들어온다(3-1 아웃). */
  /* 언어시스티드(3-1 이 필요 없는 경우): 1루수가 타구를 처리했고 베이스가 코앞이면
     송구 없이 공을 들고 그대로 베이스를 밟는다. 이때는 커버가 필요 없다. */
  const _unassisted = (fid==='1b' && metresBetween(fielder.x, fielder.y, coverX, coverY) < 6);
  let receiver, receiverId;
  if(_unassisted){
    receiver = fielder; receiverId = fid;
    await runActor(fielder, coverX, coverY, {minMs:180});
  }else{
    // 1루수가 타구를 처리하면 투수가 1루 커버로 들어온다(3-1). 그 외에는 1루수가 베이스를 밟는다.
    receiverId = (fid==='1b') ? 'pitcher' : '1b';
    receiver = SC.fielders[receiverId];
    const coverJob = runActor(receiver, coverX, coverY, {minMs:200});
    // v212: 포구 포즈는 **도착 프레임**에 튼다(아래). 미리 예약하면 0.67초 먼저 잡는 시늉이 된다.
    // v199: 팔이 릴리스 셀에 닿은 뒤에 공이 손을 떠난다. 구속은 처리 야수 등급.
    /* v209: 커버 도착을 **송구와 함께** 기다린다. 기다리지 않고 공을 receiver 좌표에 붙이면,
       아직 달려오는 중인 야수 위치로 공이 한 프레임에 건너뛴다
       (실측 F12: 1루(321.8,292.0) → 내야(285.0,283.1), 19 ms 에 15.4 m = 화면 813 m/s). */
    await Promise.all([ throwFrom(fielder, coverX, coverY, {actMs:400}), coverJob ]);
    playAct(receiver, 'field', 320);        // v212: 공이 닿는 프레임에 포구
  }
  gameSfx('mitt');                                   // 1루 포구
  /* 포구한 공은 **받은 사람 손에 붙는다.** 기존엔 ballArc 가 끝난 좌표에
     vis=true, z=0 으로 남아, 타자가 도착할 때까지 공이 흙바닥 위 허공에 정지해 있었다. */
  /* v212: 좌표 **대입**은 그 자체가 순간이동이다 — 송구한 야수 손에서 받은 야수 글러브까지
     9.1~9.5 m 를 한 프레임에 건너뛰었다(검출기 F12 실측 화면 505~543 m/s, 매번 같은 목적지).
     holdBall 이 거리를 보고 짧게 이어 붙인 뒤 소유권을 잡는다. */
  holdBall(receiver);
  /* ══ v210: 송구가 먼저 도착했으면 타자주자는 **그 자리에서 아웃**이다 ═══════════════
     사용자 지시: "이미 루수에게 송구되어 1루로 출루하던 주자가 아웃됐다면 주자는 출루를
     완료하지 말고 그대로 아웃처리할 것."
     기존엔 `await batterJob` 으로 **베이스에 닿을 때까지 기다린 뒤** 아웃을 불렀다.
     실측(v209, 땅볼 29건): 포구가 타자 도달보다 중앙 0.50초 빨랐으므로, 그 0.50초 동안
     '이미 아웃인데 계속 달려 베이스를 밟는' 그림이 나왔다.
     stopTweens 가 주루 트윈을 끊고 batterJob 의 await 도 함께 해제한다(v52 계약). */
  stopTweens(SC.batter);
  SC.batter.run=false;
  if(runnerJobs.length) await Promise.all(runnerJobs);   // 포스 진루 주자 도착 대기
  // v67: 타자(타자주자)는 '1루에서' 아웃 판정 → 그 자리에서 점멸시킨다.
  //   기존엔 여기서 곧장 SC.batter 를 홈(PLATE)으로 좌표 리셋만 하고, playEvent 가 그 홈 위치에서
  //   blinkOutActor 를 호출해 '1루로 뛰었다가 홈으로 순간이동한 뒤 점멸'하는 것처럼 보였다.
  //   1루 도착 지점에서 점멸 → 사라지게 한 뒤 좌표를 리셋하고, event._blinked 로 재점멸을 막는다.
  SC.batter.run=false;
  floatText(SC.batter.x, SC.batter.y-24, '아웃!', '#ff6b6b', {side, event});
  flushResultComm();                 // v209: 아웃 선언과 같은 프레임에 중계
  gameSfx('out');
  await blinkOutActor(SC.batter);
  SC.batter.vis=false;
  if(event) event._blinked = true;   // playEvent 의 홈 위치 재점멸 방지
  /* v209: 공을 마운드로 되돌리지 않는다. 공은 지금 **1루에서 잡은 야수 손에** 있고,
     아래 startBallHome 이 거기서 포수로 던진다. 마운드로 리셋하면 ballHolderId() 가
     투수를 고르게 돼, 보는 사람에겐 공이 1루에서 사라졌다가 투수 손에서 나타난다. */
  stopTweens(SC.batter); {const _b=boxXY(); SC.batter.x=_b.x; SC.batter.y=_b.y;} SC.batter.dir=4; SC.batter.run=false;
  /* v165: v160의 `await animateAdvances(event)` 제거.
     위 runnerJobs(v67, before→finalBases 대조)가 포스 진루·홈인을 이미 전부 연출한다.
     꼬리에서 한 번 더 돌리면 같은 임시 주자를 원 베이스 좌표로 되돌려 재주루시켰다
     (실측: 2루 안착한 temp가 1루로 61.7유닛 순간이동 후 다시 2루로 주루). */
  /* v199: 정위치 복귀를 **기다리지 않는다**. 실측 결과 아웃 뒤 최대 2초 동안
     타석이 비어 있고 야수만 걸어 돌아오는 죽은 시간이 생겼다(플레이 중 확인).
     실제 야구도 야수는 다음 타자가 들어서는 동안 돌아온다.
     다음 타석 시작의 snapFieldersHome() 이 stopTweens + 좌표 확정으로 마무리하므로
     복귀가 중간에 끊겨도 정위치는 보장된다(v61 계약). */
  /* ══ v210: 1루 아웃으로 끝난 플레이는 **포수까지 돌리지 않는다** ═══════════════════
     사용자 지시: "포수에게 송구할 필요도 없음. 다만 2, 3루에 주자가 있을 경우에는
     주자가 있던 **가장 높은 루 +1루**까지 송구."
     실제 야구의 마무리 송구 그대로다 — 잡을 주자가 없으면 던지지 않고, 있으면 그 앞 베이스로
     한 번 돌려 주자를 묶는다. v204 의 '항상 포수까지' 는 **안타 계열에만** 남는다(F13 참조). */
  {
    const _bf = (event && event.bases) || [null,null,null];
    let _hi = -1;
    for(let i=1;i<3;i++){ if(_bf[i]) _hi = i; }    // 2루(i=1)·3루(i=2) 만 본다
    if(_hi >= 0 && !gameSkipped && !inningSkip){
      const _tb = (_hi + 2 >= 4) ? BASEPT.home : BASEPT[_hi + 2];
      /* 인플레이가 이미 끝난 뒤의 마무리 송구다 — **빠르게** 처리한다
         (사용자 지시: "이미 주자들이 모두 있는 상황에서 인플레이 상태가 끝난 후의 송구는
         빠르게 처리할 것"). 팔 동작을 짧게 잡고(actK) 구속 상한을 쓴다.
         ⚠ v210 은 여기에 {actMs:180} 을 줬는데 actWallMs 에서 actMs 는 **하한**이라 무효였다.
         v211 의 actK 가 실제로 클립을 줄인다.
         v211: 커버는 coverBase 가 고른다 — 홈이면 **포수를 옮기지 않고 선 자리로 던진다.**
         v210 은 포수를 홈플레이트로 걸어가게 했는데, 포수는 달리기 원화가 없어
         앉은 자세 그대로 3.5 m 를 미끄러졌다(실측 8.2 유닛 / 1.5초) — 사용자가 본
         "포수가 앉은 채로 미묘하게 움직임" 이 이것이다. */
      const _cvB = coverBase(_hi + 2 >= 4 ? 'home' : (_hi + 2), {minMs:160});
      const _cv = _cvB ? _cvB.actor : null;
      await throwFrom(receiver, _cvB?_cvB.x:_tb.x, _cvB?_cvB.y:_tb.y, {actK:0.45, mps:THROW_MPS_MAX});
      gameSfx('mitt');
      if(_cv){ playAct(_cv, 'field', 200); holdBall(_cv); }
    }
  }
  /* ══ v214 [사용자 지시 ④ + 검출기 F14] ═══════════════════════════════════════
     [실측] 희생번트 아웃 뒤 공이 홈플레이트 앞에 **누워 있었다** — 아웃 3.45초 뒤에도
       포수에게서 2.7 m, 다른 야수는 20 m 밖. 이 함수만 귀구를 아예 부르지 않았다.
     [왜 그랬나] v210 이 "1루 아웃이면 **포수에게** 송구할 필요 없음" 이라는 지시를
       '아무 데도 보내지 않는다' 로 구현했다. 그래서 공이 그 자리에 남았다 —
       프로젝트 자신의 계약(ball_in_a_hand)을 어긴다.
     [고침] v214 부터 귀구의 목적지는 **투수**다. 지시 ④ 의 "필요한 인원에게 송구하는
       정도에서 마무리" 가 정확히 이것이고, v210 의 '포수에게 보내지 말 것' 도 그대로 지켜진다.
     ⚠ await 하지 않는다(v199) — 다음 타자가 들어서는 동안 진행된다. */
  startBallHome();
  returnFielders(320);
  camToIdle(520);          // v59: 수비 복귀 후 기본 시점
}
// 병살 애니메이션: 내야 땅볼 → 2루 송구(1루주자 포스아웃) → 1루 송구(타자 아웃).
//   공·수비수·주자의 움직임으로 6-4-3 형태의 병살 과정을 시각적으로 보여준다.
/* v163: 병살·삼중살에서 **주자가 움직이지 않던** 문제.
   실제 병살은 이렇게 흐른다.
     6-4-3 병살: 유격수 포구 → 2루 송구(1루주자 포스아웃) → 1루 송구(타자 아웃)
       · 1루 주자는 2루로 **달리다** 아웃된다(가만히 있지 않는다)
       · 2·3루 주자는 한 베이스씩 진루한다
     5-4-3 삼중살: 3루수 포구 → 3루 밟고 → 2루 송구 → 1루 송구
       · 1·2루 주자 모두 다음 베이스로 달리다 아웃된다
   주자를 '달리게 한 뒤' 아웃 처리해야 야구로 보인다. */
/* ══════ 병살 · 삼중살 연출 (v164 전면 재작성) ══════
   문제: 주자가 공보다 **먼저** 베이스에 도착하고 있었다(주자 560ms vs 공 800ms).
         실제 포스아웃은 **공이 먼저 도착**해야 성립한다.
   원칙
     · 주자 이동 시간을 송구 도착보다 길게 잡아 **공이 항상 먼저 닿는다**
     · 주자는 베이스 **직전에서** 잡힌다(도착해 놓고 아웃되지 않는다)
     · 두 번째 아웃이 완성되는 순간 DOUBLE PLAY 이펙트
     · 삼중살은 한 번 더 송구해 세 번째 아웃 → TRIPLE PLAY 가 DP 를 밀어낸다
   송구 순서
     병살   6-4-3 : 유격수/2루수 포구 → 2루(1루주자) → 1루(타자)
     삼중살 5-4-3 : 3루수 포구 → 3루 밟기(2루주자) → 2루(1루주자) → 1루(타자) */
async function animateDoublePlay(event, side){
  const isTP = !!(event && event.triplePlay);
  gameSfx('bat_hit', {gain:.8});
  /* v266: 대표 연출이 다른 A급(끝내기)이면 병살 그림 대신 그쪽을 꼬리(applySpecial)에서 띄운다. */
  const dpFx = dpFxAllowed(event);
  if(event && dpFx) event._fxDone = true;      // 연출 안에서 직접 띄운다(외부 중복 방지)

  /* v165: 이닝 종료 여부 — 플레이 전 아웃카운트 + 병살2/삼중살3.
     3아웃이 완성되는 순간 잔여 주자는 그 자리에 멈춘다(진루 무효).
     병살(무사)이면 3루주자 홈인은 유효 → 홈 크로스 후 더그아웃으로 퇴장. */
  const outsBefore = (typeof window._liveOuts==='number') ? window._liveOuts : 0;
  const endsInning = isTP || (outsBefore + 2 >= 3);

  // 베이스 '직전'에서 잡히도록 살짝 못 미친 지점을 목표로 준다
  const shy = (bx, by, from) => {
    const dx = from.x - bx, dy = from.y - by, d = Math.hypot(dx, dy) || 1;
    return { x: bx + dx/d*13, y: by + dy/d*13 };
  };

  const fid = isTP ? '3b' : choice(['ss','2b']);
  const h = FHOME[fid];
  const tx = h.x + (Math.random()*16-8), ty = h.y + (Math.random()*10);
  SC.ball.x = PLATE.x; SC.ball.y = c9BatY();
  const fielder = SC.fielders[fid];

  /* ① 타자 1루로 — 실제 야구처럼 1루를 '달려서 통과(오버런)'한다.
     v164까지는 1150ms에 베이스 직전 도착 → 송구 도착(병살 ~1830ms·삼중살 ~2750ms)까지
     0.7~1.7초를 베이스 앞에 서서 기다리다 아웃됐다(실측 정지 대기).
     → 베이스까지 달린 뒤 파울라인 방향으로 계속 달려나가고, 아웃 콜 시점에
       달리는 중 점멸(blinkOutActor가 stopTweens)로 잡히게 한다. */
  const b1 = shy(BASEPT[1].x, BASEPT[1].y, PLATE);
  SC.batter.run = true; SC.batter._atBat = false;
  (async()=>{
    await runActor(SC.batter, b1.x, b1.y, {standing:true});
    if(!SC.batter.vis) return;                          // 이미 아웃 점멸로 제거됨
    SC.batter.run = true;
    // v213: 오버런 제거 — 베이스에서 바로 멈춘다(사용자 지시).
    SC.batter.run = false;
  })();

  /* ② 주자 출발 — 아웃될 주자는 송구보다 '늦게 닿게' 길게 잡고(달리는 중 잡힘),
     살아남는 주자는 정상 진루한다. v165: 살아남는 주자의 도착지는 엔진 결과와 일치한다.
       무사 병살: 2루주자→3루(잔류), 3루주자→홈(득점, 더그아웃 퇴장)
       1사 병살·삼중살(이닝 종료): 3아웃 순간 그 자리 정지 */
  const R = SC.runners || [];
  const r1 = R[0], r2 = R[1], r3 = R[2];
  let _r3AtHome = false;
  const liveJobs = [];
  /* v212: 포스 주자는 **베이스까지** 달린다. 예전엔 shy() 로 13 유닛(≈5.5 m) 못 미친 점을
     목표로 삼아, 주력이 좋은 카드일수록 베이스 앞에서 오래 서서 기다리다 아웃을 선언받았다
     (실측: 주자 도착 ≈970 ms vs 송구 도착 ≈1188 ms — 218 ms, 주력 99 면 387 ms 서 있었다).
     포스 플레이인데 주자가 먼저 포기한 그림이다. 달리게 두고, markOut 안의 blinkOutActor 가
     부르는 stopTweens 가 잡히는 **그 프레임에** 정지시킨다(v210 땅볼에서 쓴 계약과 같다). */
  if(r1 && r1.vis){ r1.run = true; runActor(r1, BASEPT[2].x, BASEPT[2].y); }
  if(r2 && r2.vis){
    if(isTP){ r2.run = true; runActor(r2, BASEPT[3].x, BASEPT[3].y); }   // 3루에서 잡힌다
    else    { r2.run = true;
              liveJobs.push((async()=>{
                await runActor(r2, BASEPT[3].x, BASEPT[3].y);         // 살아서 3루 진루
                r2.run = false;
                if(!endsInning){ playAct(r2,'slide',200); gameSfx('slide',{gain:.68}); }
              })()); }
  }
  if(r3 && r3.vis){ r3.run = true;
    liveJobs.push((async()=>{
      await runActor(r3, PLATE.x, PLATE.y);
      r3.run = false; _r3AtHome = true;
      if(!endsInning){ await scoreAtHome(r3); }        // 무사 병살: 득점 → 더그아웃 퇴장
    })());
  }

  // ③ 포구
  actAt(fielder, 'field', 360, 260);
  await Promise.all([ hitArc(tx, ty, 'ground'), runActor(fielder, tx, ty, {minMs:200}) ]);
  Try6.caught(fielder); gameSfx('catch');

  let outs = 0;
  /* v211: 아웃을 만든 포구 지점에 공을 **그대로 두면** 커버가 정위치로 돌아갈 때
     공만 베이스에 남는다(검출기 F20). 잡은 사람에게 붙인다. */
  const markOut = async (actor, bx, by, label, who) => {
    gameSfx('mitt'); gameSfx('out');
    if(who) holdBall(who);
    floatText(bx, by-26, label, '#ff6b6b', {side, event});
    flushResultComm();               // v209: 아웃 선언과 같은 프레임에 중계
    if(actor){ actor.run = false; await blinkOutActor(actor); actor.vis = false; }
    outs++;
  };

  if(isTP){
    // ④-TP 3루를 밟아 2루 주자 포스아웃 (송구 없이 베이스 터치)
    faceActor(fielder, BASEPT[3].x, BASEPT[3].y);
    await runActor(fielder, BASEPT[3].x, BASEPT[3].y, {minMs:180});
    await markOut(r2, BASEPT[3].x, BASEPT[3].y, '포스 아웃!', fielder);
    await sleep(140);
  }

  // ⑤ 2루 송구 → 1루 주자 포스아웃
  /* v213 [#47]: fid 는 'ss'·'2b'·'3b'(삼중살) 셋이다. 예전 형태는 3루 타구에서 'ss' 를 골라,
     3루수 바로 옆의 유격수가 유격수 구멍을 가로질러 2루로 들어오며 **송구 경로를 끊었다.**
     'ss'→'2b' / '3b'→'2b' / '2b'→'ss' 가 전부 맞는 형태로 뒤집는다. */
  const coverId = (fid === '2b') ? 'ss' : '2b';
  const cover = SC.fielders[coverId];
  runActor(cover, BASEPT[2].x, BASEPT[2].y, {minMs:200});
  faceActor(fielder, BASEPT[2].x, BASEPT[2].y);
  await throwFrom(fielder, BASEPT[2].x, BASEPT[2].y, {actMs:380});
  // ⑦ 의 1루 송구 지점 — ⑥ 에서 셋째 아웃 시각을 어림하려고 먼저 잡는다(값은 ⑦ 과 같다)
  const first = SC.fielders['1b'];
  /* v227 [18차 '바깥쪽으로 송구']: 받는 1루수가 베이스 **바깥(x+6 — 파울 쪽)**에 서고 공은 베이스로 던져, 공이 닿은 뒤 1루수 손으로
     2~3.5 m 바깥으로 끌려갔다. 땅볼 아웃(animateGroundOut)과 같이 베이스 **안쪽(2루 쪽)** 8 유닛에 서고, 그 자리로 던진다. */
  const _b1 = BASEPT[1], _ix = BASEPT[2].x - _b1.x, _iy = BASEPT[2].y - _b1.y, _il = Math.hypot(_ix, _iy) || 1;
  const _dpX = _b1.x + _ix/_il*8, _dpY = _b1.y + _iy/_il*8;
  /* ⑥ v266: 삼중살의 두 번째 아웃 — 공이 2루에 닿는 순간(markOut 이 아웃 콜을 내는 프레임) 더블 플레이 날개가 먼저 뜨고,
     셋째 아웃에서 같은 장면이 트리플 플레이로 넘어간다(v12 relayStart). 병살은 타자를 1루에서 잡아야 완성 → ⑦.
     날개 시계는 셋째 아웃 어림(아래 점멸 4칸 + 150 + 1루 송구)에 맞춰 흐른다(majorTpPace). */
  if(isTP && dpFx){
    const _ld = majorFx('triplePlay', {event, lead:true}); gameSfx('doubleplay', {gain:0.85});
    const _gs = Math.max(1, gameSpeed);
    majorTpPace(_ld, cover, BASEPT[2].x, BASEPT[2].y, _dpX, _dpY, (r1 ? 4*Math.max(75, 130/_gs) : 0)/_gs + 150/_gs, {actMs:380});
  }
  await markOut(r1, BASEPT[2].x, BASEPT[2].y, '포스 아웃!', cover);
  await sleep(150);

  // ⑦ 1루 송구 → 타자 아웃
  const _dpCover = runActor(first, _dpX, _dpY, {minMs:200});
  // v212: 포구 포즈는 송구가 닿는 프레임에 — 예약하면 공보다 0.67초 먼저 잡는 시늉이 된다.
  await Promise.all([ throwFrom(cover, _dpX, _dpY, {actMs:380}), _dpCover ]);
  playAct(first, 'field', 300);
  // v266: 마지막 아웃 순간 — 병살 완성 = 골든 윙 더블 플레이, 삼중살 = 같은 장면이 트리플 플레이로(⑧ 의 늦은 발화를 여기로 당겼다)
  if(dpFx){
    if(isTP){ majorFxDecide('triplePlay', {event}); gameSfx('tripleplay', {gain:1.0}); }
    else    { majorFx('doublePlay', {event}); gameSfx('doubleplay', {gain:0.85}); }
  }
  await markOut(SC.batter, BASEPT[1].x, BASEPT[1].y, isTP ? '삼중살 완성!' : '병살 완성!', first);
  if(event) event._blinked = true;

  /* v165: 3아웃 완성(이닝 종료) 순간 — 아직 달리고 있는 잔여 주자는 그 자리에 멈춘다.
     (진루·득점 무효. 실제 야구에서 3아웃이 포스아웃이면 홈 크로스도 득점이 아니다.)
     이미 홈을 밟은 주자(삼중살의 3루주자 등)는 조용히 더그아웃으로 걸어 나간다. */
  if(endsInning){
    for(const rr of [r2, r3]){
      if(rr && rr.vis){ stopTweens(rr); rr.run = false; }
    }
    if(r3 && r3.vis && _r3AtHome){ await scoreAtHome(r3); }
  }

  // ⑧ (v266: 이펙트는 ⑥ · ⑦ 의 실제 아웃 순간으로 옮겼다 — 홈인 대기 뒤로 밀리지 않는다)

  // v165: 살아남는 주자(무사 병살의 3루주자 홈인·2루주자 진루) 연출 완료 대기
  if(liveJobs.length) await Promise.all(liveJobs);

  await sleep(200);
  SC.ball.vis=false; SC.ball.x=MOUND.x; SC.ball.y=MOUND.y; SC.ball.z=0;
  stopTweens(SC.batter); SC.batter.vis=false; {const _b=boxXY(); SC.batter.x=_b.x; SC.batter.y=_b.y;} SC.batter.dir=4; SC.batter.run=false;
  /* v165: 꼬리 animateAdvances 제거 — 살아남는 주자는 위 ②에서 엔진 결과대로 이미 이동했다.
     (v160~v164에는 event.advances 가 비어 있어 no-op이었지만, v165부터 무사 병살이
      advances(2→3)를 싣기 시작하므로 남겨두면 이중 연출이 된다.) */
  /* v199: 정위치 복귀를 **기다리지 않는다**. 실측 결과 아웃 뒤 최대 2초 동안
     타석이 비어 있고 야수만 걸어 돌아오는 죽은 시간이 생겼다(플레이 중 확인).
     실제 야구도 야수는 다음 타자가 들어서는 동안 돌아온다.
     다음 타석 시작의 snapFieldersHome() 이 stopTweens + 좌표 확정으로 마무리하므로
     복귀가 중간에 끊겨도 정위치는 보장된다(v61 계약). */
  startBallHome();   // v204
  returnFielders(320);
  camToIdle(520);
}
async function animateFlyOut(event, side){
  gameSfx('bat_hit', {gain:.82});                    // 외야 타구 컨택
  // 실제 야구의 플라이 아웃 흐름을 그대로 재현한다.
  //   ① 타구 → 야수 포구(그 순간 타자 점멸 아웃) ② 동시에 주자들은 귀루 시작
  //   ③ 동시에 야수는 (진짜 야구처럼) 베이스로 송구 → 주자가 늦었으면 태그업 아웃(병살/3중살)
  //   ④ 병살 판정이 아니면 주자는 무사 귀루하고, 송구 받은 야수는 상황에 따라 중계/보류.
  /* v209: 예전엔 **야수를 먼저 고르고 그 정위치 ±15 안에** 낙구점을 잡았다.
     그러면 야수가 사실상 제자리에서 잡아, 보는 사람에겐 "타구도 없고 야수도 안 움직이는데
     플라이아웃" 으로 읽힌다(영상 검토 206s: 외야수 3명이 4초 내내 미동 없음).
     실제 야구는 **타구가 먼저 어디로 갈지 정해지고, 거기에 가장 가까운 야수가 달려간다.**
     좌익~우익 사이 아무 곳에나 떨어뜨리고, 담당 야수를 거리로 고른다. */
  const _lane  = Math.random();                     // 0 = 좌익 … 1 = 우익
  const _depth = 0.80 + Math.random()*0.40;         // 정위치 깊이의 80~120%
  const _A=FHOME.lf, _B=FHOME.cf, _C=FHOME.rf;
  const [_p,_q,_u] = _lane<0.5 ? [_A,_B,_lane*2] : [_B,_C,(_lane-0.5)*2];
  const _px=_p.x+(_q.x-_p.x)*_u, _py=_p.y+(_q.y-_p.y)*_u;
  /* v212: 낙구점을 **액터와 같은 봉투**로 클램프한다. 예전엔 공이 margin 28 로,
     야수는 moveActor 에서 margin 40 + 방위 여유 4 + 화면 창 클램프로 잡혀 있어
     **야수가 공보다 12 유닛 안쪽에서 멈췄다** — 보이지 않는 벽에 부딪힌 것처럼 서고
     공은 몇 m 뒤에 떨어지는데 '포구·아웃' 이 선언된다. 공이 사람이 설 수 있는 곳에 떨어져야 한다. */
  const _lp = clampToField(PLATE.x+(_px-PLATE.x)*_depth,
                           PLATE.y+(_py-PLATE.y)*_depth, ACTOR_CLAMP_MARGIN, ACTOR_DEG_INSET);
  const tx = clampToIdleView(_lp.x), ty = _lp.y;
  // v212: 거리는 fieldMetres 로 잰다 — 두 축의 유닛/미터 비율이 달라 Math.hypot 은 엉뚱한 사람을 고른다.
  const fid = ['lf','cf','rf'].reduce((a,b)=>
    fieldMetres(FHOME[a].x-tx, FHOME[a].y-ty) <= fieldMetres(FHOME[b].x-tx, FHOME[b].y-ty) ? a : b);
  SC.ball.x=PLATE.x; SC.ball.y=c9BatY(); SC.ball.vis=true;
  // 호수비 분화: 다이빙 30% / 슬라이딩 캐치 15% / 일반 포구 55%
  const _r = Math.random();
  let _kind = _r<0.30 ? 'dive' : _r<0.45 ? 'slide' : 'field';
  /* v212: 몸을 던지는 포구는 lungeIntoDive 가 바라보는 방향으로 2.5~3.5 m 전진시킨다.
     예전엔 낙구점 자체를 목표로 달린 뒤 그 자리에서 런지해, **공을 한 몸 길이 지나쳐**
     미끄러지고 공은 등 뒤에 떨어졌다. 런지 거리만큼 앞에서 시작하게 한다. */
  /* v228 [19차 '뜬공 다이빙 포구'] 위 v212 의 '런지 거리만큼 앞'은 홈 쪽으로 2.4 m 였고 런지는 바라보는 방향·고정 440 ms 였다 → 공과 3.7~4.8 m 떨어져 끝났다(lungeIntoDive 위 설명).
     이제 **야수가 실제로 오는 선 위**에서 런지 길이만큼 앞(_dv.ap)까지 달린 뒤, 공이 닿는 순간에 맞춰 공을 향해 미끄러진다(겨냥점).
     · 공보다 늦어서 못 미치면(필요 시간 − 체공 > 250 ms) 또는 공이 발밑(1.5 m 안)이면 몸을 던지지 않고 보통 포구다(제자리에서 엎어지는 그림 — v199 사용자 지적).
     · 시간이 남으면(낙구점이 정위치 가까이라 흔하다 — 실측 여유 중앙값 −19~189 ms, 최대 ~700 ms) 먼저 **출발을 늦춘다**(타구 판단 — 최대 0.45초),
       그래도 남으면 달리기를 늦추고(최대 40%), 그래도 0.25초 넘게 남으면 몸을 던질 공이 아니다(보통 포구).
     · 체공은 '출발 + 달리기 + 런지'가 더 길 때만 그만큼(최대 250 ms) 늘어난다 — 타자가 1루 쪽에서 서서 기다리는 시간(v209)이 거의 늘지 않는다. */
  const _dv = (()=>{
    if(_kind === 'field') return null;
    const f = SC.fielders[fid]; if(!f) return null;
    const dm = metresBetween(f.x, f.y, tx, ty);
    if(dm < 1.5) return null;
    const L = Math.min(DIVE_M, dm);
    const ap = (dm > L + 0.05) ? beyondM(f.x, f.y, tx, ty, -L) : {x:f.x, y:f.y};
    const runMs = (dm > L + 0.05) ? travelMs(f.x, f.y, ap.x, ap.y, runMps(actorStat(f)), 320) : 0;
    const lungeMs = lungeGameMs(f, _kind, _kind==='dive' ? 520 : 560);
    if(!lungeMs) return null;
    const fly0 = hitFlightMs(tx, ty, 'fly');
    const extra = fly0 - (runMs + lungeMs);                               // 남는(+) · 모자라는(−) 게임 ms
    if(extra < -250) return null;                                         // 못 미친다
    const delay = Math.max(0, Math.min(450, extra - 60));                 // 타구 판단 — 늦게 출발
    const runFor = runMs + Math.max(0, Math.min(runMs * 0.4, extra - delay - 60));   // 덜 서둘러 달린다(최대 40%)
    const wait = fly0 - lungeMs - delay - runFor;                         // 런지 직전에 남는 시간
    if(wait > 250) return null;                                           // 여유가 너무 크다 — 몸을 던질 공이 아니다
    return { ap, delay, runFor, lungeMs, flyMs: Math.max(fly0, delay + runFor + lungeMs) };
  })();
  if(!_dv) _kind = 'field';
  if(_kind === 'field') actAt(SC.fielders[fid], 'field', 400, 440);
  const partway=(a,b,t)=>a+(b-a)*t;
  // 타자: 타구를 보며 1루 쪽으로 몇 걸음 (아직 아웃 확정 전)
  const _bx=SC.batter.x, _by=SC.batter.y;
  SC.batter.run=true; SC.batter._atBat=false;
  /* v209: 0.45 에서 멈추면 타구가 아직 떠 있는데 타자가 **서서 기다리는** 구간이 생긴다
     (새 템포 계측: 45% 도달 0.65초 vs 뜬공 체공 1.2초 → 0.55초 정지).
     실제 타자는 포구될 때까지 계속 달리고, 잡히는 순간 멈춘다(아래 stopTweens 가 그 역할).
     목표를 0.75 로 올려 **포구 시점에도 여전히 달리는 중**이 되게 하되,
     1루에는 닿지 않게 한다 — 이미 아웃인데 루까지 가는 그림은 사용자가 지적한 결함이다. */
  /* ⚠ 보간 기점은 **타석 좌표가 아니라 홈플레이트**다. 타석(PLATE.x-15)에서 1루로 직선
     보간하면 실제 주로와 평행하게 어긋난 선을 달린다(F9 실측: 주로에서 8.3 m 이탈).
     실제 타자는 타석에서 나와 **주루 레인에 합류**한다 — 땅볼 연출이 쓰는 레인과 같은 선을 쓴다. */
  {
    const _b1=BASEPT[1];
    const _fx=_b1.x-PLATE.x, _fy=_b1.y-PLATE.y, _fl=Math.hypot(_fx,_fy)||1;
    const _laneX=_b1.x+_fx/_fl*10, _laneY=_b1.y+_fy/_fl*10;   // 땅볼과 동일한 바깥쪽 레인
    runActor(SC.batter, partway(PLATE.x,_laneX,0.75), partway(PLATE.y,_laneY,0.75), {standing:true});
  }
  /* v68: 포구 후 주자의 '실제 최종 위치'(finalBases)를 이름으로 매핑 → 태그업 진루/득점 반영.
     v212: 이 정의를 leads 보다 **위로** 올렸다 — 리드 폭이 결과를 알고 정해져야 하기 때문이다. */
  const _fb = (event && event.finalBases) || null;
  const _destBaseOf = (nm)=>{
    if(!_fb || !nm) return null;
    for(let j=0;j<3;j++){ if(_fb[j] && _fb[j].name===nm) return j+1; }
    return 0;   // finalBases 어디에도 없음 = 득점(홈인)했거나 아웃
  };
  /* 루상 주자: 태그업 대비로 다음 베이스 쪽으로 리드. 진행률(lead)을 기록해 둔다.
     ══ v212 ═══════════════════════════════════════════════════════════════
     [왜 고치나] 리드 폭이 **난수로만** 정해져 있었다(루간 28~62%). 그래서 희생플라이에서
       3루주자가 포구 순간 이미 홈까지 3분의 2를 와 있다가 거기서 그대로 홈으로 달려 득점했다 —
       야구를 아는 사람에게는 **리터치하지 않고 먼저 출발한 주자**로 보인다(실제라면 어필 아웃).
     [고침] 태그업해서 진루·득점할 주자는 베이스에 붙어 있고(0.05~0.10),
       병살로 잡힐 주자만 크게 나갔다가 잡히게 둔다(0.28~0.62 — '너무 나갔다' 가 읽혀야 한다).
       그리고 진루 분기는 **먼저 베이스를 다시 밟은 뒤** 출발한다(아래 리터치 한 줄). */
  const _dpBasePre = (event && event.doublePlay) ? 1 : 0;   // leads[0] = 가장 앞 주자
  const leads=[];
  for(let i=0;i<3;i++){
    const r=SC.runners[i];
    if(r && r.vis){
      const nb=BASEPT[i+2] || BASEPT.home;
      const x0=r.x, y0=r.y;
      const _dest=_destBaseOf(r.name);
      const _willAdvance = (_dest===0 || (_dest && _dest > i+1));
      const _willBeOut = _dpBasePre && leads.length===0;
      const t = _willBeOut ? (0.28+Math.random()*0.34)     // 잡힐 주자: 크게 나갔다 잡힌다
              : _willAdvance ? (0.05+Math.random()*0.05)   // 태그업할 주자: 베이스에 붙어 있다
              : (0.10+Math.random()*0.06);                 // 그 외: 얕은 리드
      leads.push({r, x0, y0, base:i+1, lead:t});
      r.run=true;
      runActor(r, partway(x0,nb.x,t), partway(y0,nb.y,t));
    }
  }
  // 타구 비행 → 야수 포구. v192: 외야까지 간 아웃 타구도 낙구점을 따라 줌아웃/팬한다.
  if(!gameSkipped) camFollowBall(tx, ty, 620, '플라이볼');
  if(_dv){
    /* v228: 달리기 → (남으면 잠깐) → 공을 향해 런지 — 순서대로 잇는다(두 타이머를 경주시키면 배속 3 에서 런지가 달리기를 끊는다).
       포구(holdBall)는 런지가 끝난 뒤 — 야수는 이미 공 위에 있다. */
    const _f = SC.fielders[fid];
    await Promise.all([ hitArc(tx, ty, 'fly', {minMs:_dv.flyMs}), (async()=>{
      const t0 = performance.now();
      if(_dv.delay > 0) await sleep(_dv.delay);
      if(gameSkipped || inningSkip) return;
      if(_dv.runFor > 0) await runActor(_f, _dv.ap.x, _dv.ap.y, {minMs:_dv.runFor});
      if(gameSkipped || inningSkip) return;
      const wait = (_dv.flyMs - _dv.lungeMs) - (performance.now() - t0) * gameSpeed;   // 게임 ms
      if(wait > 0) await sleep(wait);
      if(gameSkipped || inningSkip) return;
      faceActor(_f, tx, ty);
      _f._diveAim = {x:tx, y:ty}; _f._lungeP = null;
      playAct(_f, _kind, _kind==='dive' ? 520 : 560);
      _f._diveAim = null;
      if(_f._lungeP) await _f._lungeP;
    })() ]);
  } else {
    await Promise.all([ hitArc(tx,ty,'fly'), runActor(SC.fielders[fid],tx,ty,{minMs:320}) ]);
  }
  gameSfx('catch'); gameSfx('out');                  // 포구와 타자 아웃 판정
  holdBall(SC.fielders[fid]);   // v212: 잡은 공은 그의 손에 있다(v211 이 유일하게 빠뜨린 포구)
  /* v200: 포구를 본 타자주자는 그 자리에서 멈춘다. 예전엔 1루 쪽 주루 트윈이 계속 돌아
     '이미 아웃인데 주자가 라인을 계속 달리는' 화면이 됐다(사용자 보고). */
  stopTweens(SC.batter); SC.batter.run=false;
  await sleep(Math.max(70, 140/gameSpeed));   // v212: 좌표 대입 제거 — holdBall 이 소유권을 잡았다

  // ── 포구 순간: 타자 아웃(점멸) + 주자 귀루 + 야수 송구를 '동시에' 시작 ──
  const dpBase = (event && event.doublePlay) ? (leads.length ? leads[0].base : 0) : 0;   // 병살 대상(가장 앞 주자)
  const tripleTargets = (event && event.triplePlay) ? leads.slice(0,2) : [];             // 3중살
  const jobs=[];

  // (1) 타자: 그 자리에서 점멸하며 아웃 → 더그아웃으로
  jobs.push((async()=>{
    floatText(SC.batter.x, SC.batter.y-24, '플라이 아웃!', '#ff6b6b', {side, event});
    flushResultComm();               // v209: 포구=아웃 선언과 같은 프레임에 중계
    if(event) event._blinked = true;   // v62: playEvent 의 재점멸 방지(홈에서 두 번 깜빡이던 현상)
    // v55: 아웃은 '점멸 후 제거'. 기존엔 exitToDugout 으로 홈플레이트 아래(PLATE.y+22)까지
    //   걸어나가게 해서, 홈이 필드 하단인 구장에서 '경기장 바깥으로 나가는' 모션으로 보였다.
    //   exitToDugout 은 홈인(득점) 연출 전용으로만 남긴다.
    await blinkOutActor(SC.batter);
    SC.batter.vis=false; SC.batter.act=null; SC.batter.run=false;
    stopTweens(SC.batter); SC.batter.x=_bx; SC.batter.y=_by; SC.batter.dir=4; SC.batter.run=false;
  })());

  // (정의는 위 leads 블록 앞으로 옮겼다 — 리드 폭이 결과를 알아야 하기 때문이다.)

  // (2) 주자: 태그업 판정 → 아웃 / 진루(득점) / 무사 귀루
  /* v212: 태그업 아웃은 **송구가 베이스에 닿은 뒤**에 선언한다. 예전엔 고정 sleep(260 ms) 이라
     공이 아직 날아오는 중인 주로 한복판에서 '태그업 아웃!' 이 떴다(송구는 릴리스 291 ms +
     비행 약 370 ms = 660 ms 뒤 도착). v211 이 F21 로 막은 '세이프 주자보다 송구가 먼저' 의
     정확한 거울상이다 — 이쪽은 아웃인데 **공보다 먼저** 선언됐다. */
  let _throwDone;
  const _throwArrived = new Promise(res=>{ _throwDone = res; });
  leads.forEach(L=>{
    jobs.push((async()=>{
      L.r.run=true;
      const isOutTarget = (dpBase && L.base===dpBase) || tripleTargets.includes(L);
      const destBase = _destBaseOf(L.r.name);   // null=정보없음, 0=홈인/소멸, n=해당 베이스
      if(isOutTarget){
        // 송구가 먼저 도착 → 귀루 실패(태그업 아웃)
        runActor(L.r, L.x0, L.y0);
        // v212: 공이 닿아야 아웃이다. 다만 송구 job 이 어떤 이유로든 끝나지 않아도
        //   아웃 선언이 영원히 막히면 안 되므로 상한을 함께 둔다.
        await Promise.race([_throwArrived, sleep(Math.max(600, 1500/gameSpeed))]);
        L.r.run=false;
        floatText(BASEPT[L.base].x, BASEPT[L.base].y-24, '태그업 아웃!', '#ff6b6b', {side, event});
        /* v213 [#14]: 뜬공으로 성립한 병살에는 DOUBLE PLAY 이미지도 소리도 없었다.
           땅볼 병살(animateDoublePlay)과 같은 연출을 같은 위치 상수로 올린다. */
        if(dpBase && L.base===dpBase && !tripleTargets.includes(L) && dpFxAllowed(event)){
          majorFx('doublePlay', {event});   // v266: 골든 윙 — 송구가 닿아 아웃이 선언된 이 프레임
          gameSfx('doubleplay', {gain:0.85});
        }
        await blinkOutActor(L.r);
        L.r.vis=false;
      } else if(destBase===0){
        // v68: 희생플라이 등으로 홈인(득점) — 원베이스로 돌아가지 않고 홈으로 진루.
        // v212: 먼저 **리터치**한다 — 포구 전에 출발한 것처럼 보이면 안 된다.
        if(L.lead > 0.12) await runActor(L.r, L.x0, L.y0);
        await runActor(L.r, BASEPT.home.x, BASEPT.home.y);
        L.r.run=false;
        await scoreAtHome(L.r);   // 득점 연출(홈인 텍스트·사운드)은 runsScored 쪽에서
      } else if(destBase && destBase > L.base){
        // v68: 태그업으로 다음 베이스 진루(2→3루 등).
        if(L.lead > 0.12) await runActor(L.r, L.x0, L.y0);   // v212: 리터치
        const nb = BASEPT[destBase] || BASEPT.home;
        /* v212: 여기는 **송구가 오는 베이스**다 — 실제로 미끄러져 들어간다.
           예전엔 좌표를 먼저 확정한 뒤 playAct('slide') 만 틀어, 변위 0 인 채로
           달리기 셀 한 장이 520 ms 얼어붙고 슬라이딩 소리만 났다. */
        await slideIntoBase(L.r, nb.x, nb.y);
        L.r.run=false; L.r.x=nb.x; L.r.y=nb.y;
      } else {
        /* 무사 귀루(제자리). v212: 슬라이딩하지 않는다 — 포구된 뜬공에 돌아오는 주자는
           미끄러질 이유가 없고, 여기도 변위 0 인 정지 슬라이딩이었다. */
        await runActor(L.r, L.x0, L.y0);
        L.r.run=false; L.r.x=L.x0; L.r.y=L.y0;
      }
    })());
  });

  // (3) 야수: 진짜 야구처럼 베이스로 송구
  jobs.push((async()=>{
    const F=SC.fielders[fid];
    // 송구 대상: 병살 노림이면 그 주자의 원래 베이스, 아니면 가장 앞선 주자의 베이스(견제),
    //            주자가 없으면 중계(내야)로 돌린다.
    let target=null, coverId=null;
    const _idOf = b => b===1?'1b' : b===2?(Math.random()<0.5?'2b':'ss') : b===3?'3b':'catcher';
    if(dpBase){ target=BASEPT[dpBase]; coverId = _idOf(dpBase); }
    else if(leads.length){
      const lead0=leads[leads.length-1];
      /* v212: 송구 여부를 리드 폭이 아니라 **주자가 태그업해서 가는지**로 정한다.
         v211 까지는 `lead0.lead>=0.5` 였는데, 위에서 태그업 주자의 리드를 0.05~0.10 으로
         줄이면 그 조건이 영영 참이 되지 않아 송구가 사라진다. 실제 야구에서 외야수가
         베이스로 던지는 이유는 '리드가 컸다' 가 아니라 **주자가 진루하려 하기 때문**이다. */
      const _d = _destBaseOf(lead0.r.name);
      const _adv = (_d===0) ? 4 : (_d && _d > lead0.base) ? _d : 0;
      if(_adv){ target = _adv>=4 ? BASEPT.home : BASEPT[_adv]; coverId = _idOf(_adv); }
      else if(lead0.lead>=0.5){ target=BASEPT[lead0.base]; coverId = _idOf(lead0.base); }
    }
    /* v209: 주자가 없으면 **잡을 사람도 없다.** 기존엔 외야→마운드로 의례적 송구를 하고
       그것을 Promise.all 이 기다려, 이닝 마지막 아웃 뒤 줌아웃된 빈 화면이 3초 이어졌다
       (영상 검토 207s). 공 회수는 아래 startBallHome() 이 어차피 한다 — 중복이기도 했다. */
    if(!target){ _throwDone(); return; }      // v212: 던지지 않으면 기다리는 쪽도 풀어 준다
    const cover=SC.fielders[coverId];
    /* v227 [18차 '바깥쪽으로 송구']: 커버는 베이스에서 외야 쪽으로 비켜 선 자리로 가는데 공은 베이스로 던져, 공이 커버를 지나쳐
       베이스에 닿은 뒤 커버 손으로 약 3.9 m 끌려 나갔다(바깥으로 튀는 그림). 커버가 서는 그 자리로 던진다. */
    let _tx = target.x, _ty = target.y;
    if(cover && coverId==='catcher'){
      /* v234 [검출기 F18 — 희생플라이]: coverBase 는 홈이면 **포수를 옮기지 않고 선 자리로 던진다**(v211 — 포수는 달리기
         원화가 없어 어떤 속도로도 서 있는 자세로 미끄러진다). 이 블록만 그 예외를 빠뜨려, 희생플라이 홈 송구 때 포수를
         홈 앞 비켜선 자리로 9.2 m 내보냈다가(서서 1.1초) 다시 9.2 m 미끄러져 돌아오게 했다 — play_feel F18
         {1416~1433 ms · 9.2 m · 6.5 m/s}, v226·v227·v233 게이트를 세운 서명이다(강제 희생플라이 14회 중 13회).
         coverBase 와 같은 규칙으로 포수가 선 자리로 던진다. */
      _tx = cover.x; _ty = cover.y;
    } else if(cover && coverId!=='pitcher'){
      // v213 [#40]: coverBase 와 같은 비켜서기를 쓴다(직접 +4 하면 주자와 겹친다).
      const _h2=BASEPT.home, _b22=BASEPT[2];
      const _fx2=_b22.x-_h2.x, _fy2=_b22.y-_h2.y, _fl2=Math.hypot(_fx2,_fy2)||1, _o2=_fl2*0.10;
      _tx = target.x+(_fx2/_fl2)*_o2; _ty = target.y+(_fy2/_fl2)*_o2;
      runActor(cover, _tx, _ty, {minMs:220});
    }
    await throwFrom(F, _tx, _ty, {actK:0.45, mps:THROW_MPS_MAX});   /* v211: 죽은 공(아웃 확정 뒤·귀구) 송구는 와인드업을 45%로 줄인다 — 8셀 모두 재생된다 */
    gameSfx('mitt');
    _throwDone();                              // v212: 이제 아웃을 선언해도 된다
    // v266: 뜬공 삼중살의 둘째 아웃 — 더블 플레이 날개가 먼저 뜨고 셋째 아웃에서 트리플 플레이로 넘어간다(한 장면)
    const _ld = (tripleTargets.length>1 && dpFxAllowed(event)) ? majorFx('triplePlay', {event, lead:true}) : null;
    if(_ld) gameSfx('doubleplay', {gain:0.85});
    if(cover){ playAct(cover,'field',260); holdBall(cover); }
    // 3중살: 받은 야수가 곧바로 다음 베이스로 한 번 더 송구
    if(tripleTargets.length>1){
      const L2=tripleTargets[1];
      const t2=BASEPT[L2.base];
      /* v211: 두 번째 송구에도 받을 사람을 보낸다. 예전엔 커버를 아예 보내지 않고,
         공이 닿은 **뒤에야** c2 를 '2b' 로 하드코딩해 포즈만 틀었다 — 위에서 ss 가 커버했으면
         엉뚱한 선수가 태그 자세를 잡았다. coverBase 가 두 문제를 한 번에 없앤다. */
      const _thrower = (cover||F), _tid = _thrower._id || _thrower.id;
      const cv4 = coverBase(L2.base, {exclude: _tid, minMs:170});
      // v266: 날개 시계를 셋째 아웃(아래 기다림 + 이 송구) 어림에 맞춘다
      majorTpPace(_ld, _thrower, _thrower.x, _thrower.y, cv4?cv4.x:t2.x, cv4?cv4.y:t2.y, Math.max(90, 180/gameSpeed)/gameSpeed, {mps:THROW_MPS_MAX});
      await sleep(Math.max(90, 180/gameSpeed));
      /* 이 송구는 **3번째 아웃을 만드는** 송구다 — 드라마가 목적이라 와인드업을 줄이지 않는다
         (actK 를 주지 않는다). v210 이 넘기던 {actMs:180} 은 actWallMs 에서 하한이라 무효였으므로 뺀다. */
      await throwFrom(_thrower, cv4?cv4.x:t2.x, cv4?cv4.y:t2.y, {mps:THROW_MPS_MAX});
      gameSfx('mitt'); gameSfx('out');
      const c2 = cv4 ? cv4.actor : null;
      if(c2){ playAct(c2,'field',240); holdBall(c2); }
      floatText(t2.x, t2.y-30, '트리플 플레이!', '#ffca3a', {side, event});
      // v213 [#14]: 뜬공 삼중살도 땅볼과 같은 이펙트를 올린다. (v266: 둘째 아웃의 날개가 여기서 트리플 플레이로 넘어간다)
      if(dpFxAllowed(event)) majorFxDecide('triplePlay', {event});
      gameSfx('tripleplay', {gain:1.0});
    }
  })());

  await Promise.all(jobs);
  SC.ball.vis=false;
  /* v165: v160의 `await animateAdvances(event)` 제거.
     태그업 진루(destBase>base)·희생플라이 홈인(destBase===0)은 위 leads 경로가
     실제 주자 액터로 이미 연출한다. 꼬리에서 한 번 더 돌리면 임시 주자가
     원 베이스에서 다시 태어나 같은 진루를 반복했다(실측: temp0 2루 재출현). */
  /* v199: 정위치 복귀를 **기다리지 않는다**. 실측 결과 아웃 뒤 최대 2초 동안
     타석이 비어 있고 야수만 걸어 돌아오는 죽은 시간이 생겼다(플레이 중 확인).
     실제 야구도 야수는 다음 타자가 들어서는 동안 돌아온다.
     다음 타석 시작의 snapFieldersHome() 이 stopTweens + 좌표 확정으로 마무리하므로
     복귀가 중간에 끊겨도 정위치는 보장된다(v61 계약). */
  startBallHome();   // v204
  returnFielders(420);
  /* v200: camFollowBall 로 줌아웃해 놓고 복귀를 부르지 않아, 플라이 아웃 뒤 다음 타석이
     125~134% 로 진행됐다(실측: 최장 17.5초·5투구). 줌아웃한 연출은 반드시 복귀시킨다. */
  camToIdle(560);
}
/* ══ v211 [영상검토 ⑤] 실책 모션 ═══════════════════════════════════════════════
   [사용자 지적] "실책시 공을 코 앞에 패대기치듯 던지는데, 실제 야구에서의 실책
     (송구미스로 과송구, 약송구, 포구미스로 공이 떨어져 땅볼로 굴러감 등)을 참고해
     자연스러운 속도와 모션을 넣을 것."
   [예전 코드] 실책 전체가 한 줄이었다:
       ballArc(h.x+rand(-22,22), h.y+rand(12,42), 320, 14)
     · 거리는 구장에 따라 5.6~24.3 m 인데 **시간은 320 ms 고정**이다. travelMs 를 거치지
       않는 유일한 공 이동이라, 같은 난수라도 구장마다 체감 속도가 2.1배까지 달라졌다.
       13 m / 0.32초 = 화면 41 m/s **등속**으로 날아가 **뚝 멈춘다** — 그게 '패대기'다.
     · 방향이 항상 홈플레이트(카메라) 쪽이라 외야로도, 베이스 쪽으로도 절대 빠지지 않았다.
     · 아무도 공을 쫓아가지 않고, 0.6초 뒤 startBallHome 의 v207 이음새가 공을 그 야수
       손으로 **빨아들였다**.
     · errorType('drop'/'fielding')으로 분기하지 않아 모든 실책이 같은 클립이었다.
   [지금] 세 가지 실제 실책으로 나눈다. 모든 이동 시간은 travelMs 로 재므로
     구장·배속과 무관하게 같은 템포로 읽힌다(⚠ travelMs 에 넣는 수치는 **설계 속도**다).
   ────────────────────────────────────────────────────────────────────────── */
/* ══ v215 [사용자 지시 ④] 실책 등급 ═══════════════════════════════════════════════
   [지시] "기존의 실책 연출(슬로우+줌인)은 실책의 등급을 나누고, 이중 **가장 높은 등급의
     실책에만** 적용. 피로감 이슈 때문."  A 기준은 사용자가 정했다 — **실점 또는 2베이스 이상**.
   [지금까지] 실책 3종 **전부**가 camToActor(f, camLegacy(1.9)) = **228%** 줌을 받았다
     (camLegacy(1.9) = 1.9 × CAM_IDLE_ZOOM/CAMERA_BASE_REF_ZOOM = 1.9 × 1.50/1.25).
     실책은 아웃 타석의 6%(ERROR_RATE) 라 한 경기에 두세 번 그 연출이 반복됐다.
   [실점 판정] event.runsScored 는 **득점자 배열**이다(04-engine applyHit 의 scored).
     숫자로 착각해 `|0` 하면 언제나 0 이 된다.
   ⚠ 여기서 등급을 넓히면 그만큼 줌이 다시 잦아진다 — 피로감이 지시의 이유였다. */
function errorGrade(event){
  if(!event) return 'B';
  const scored = (event.runsScored && event.runsScored.length) || 0;
  if(scored > 0) return 'A';                                  // 실점
  const TWO = {'2루타':1, '3루타':1, '홈런':1};
  if(TWO[event.outcome]) return 'A';                          // 타자주자가 2루 이상
  return 'B';
}
/* 실책을 저지르는 야수 후보 — 뜬공은 외야수, 땅볼 포구 실책은 내야수 넷, 송구 실책(과송구·약송구)은 1루수를 뺀 셋(v227 18차 — 아래 주석). 검출기 verify_v227 ③ */
function errorFielderPool(kind, fly){
  if(fly) return ['lf','cf','rf'];
  return (kind === 'muff') ? ['ss','2b','3b','1b'] : ['ss','2b','3b'];
}
async function animateError(event){
  gameSfx('bat_hit', {gain:.76});                    // 실책도 타구 컨택부터 시작
  // v61: 타구 종류에 맞는 수비수를 고른다(기존엔 내야수만 골라 플라이 실책도 내야에서 났다)
  /* v210 이전 값과의 호환: 엔진이 'drop'/'fielding' 을 주던 시절의 이벤트도 받는다. */
  const kind = (event && event.errorType==='overthrow') ? 'overthrow'
             : (event && event.errorType==='weak')      ? 'weak'
             : 'muff';
  /* v227 [18차 '바깥쪽으로 송구']: 송구 실책(과송구·약송구)은 1루로 던지는 실책이다 — 1루수가 고르면 제 베이스로 던지게 돼
     약송구는 beyondM 의 음수 거리가 베이스와의 거리보다 커서 **반대쪽(파울 지역)으로 5~8 m** 던지고, 과송구는 받을 사람 없는 빈 자리로 던졌다.
     송구 실책이면 1루수는 고르지 않는다(포구 실책은 그대로 네 내야수). */
  const fid = choice(errorFielderPool(kind, !!(event && event.outType==='플라이볼')));
  const h = FHOME[fid];
  const f = SC.fielders[fid];
  const tgt = BASEPT[1];
  SC.ball.x=PLATE.x; SC.ball.y=c9BatY();
  if(kind!=='muff') actAt(f,'field',340,260);        // 깨끗이 잡는 실책(송구 실책)만 포구 포즈
  await Promise.all([
    hitArc(h.x,h.y,(event && event.outType==='플라이볼')?'fly':'ground'),
    runActor(f,h.x,h.y+4,{minMs:240})   // v213 [#43]: y-4 는 외야 쪽 — 타구에서 물러나는 방향이었다
  ]);
  /* v212: 타자는 **타구가 나온 순간부터** 1루로 달린다. 예전엔 실책 연출(포구미스·백업 추격·
     중계 송구)이 전부 끝난 뒤에야 움직여, "살아나갔다!" 중계가 뜨는 내내 타자가 타석에
     가만히 서 있었다. 1루타 분기와 같은 방식으로 주루를 먼저 띄우고 꼬리에서 기다린다. */
  const _errRunJob = Promise.all([
    animateBatterAdvance(1),
    animateRunnersAfterHit(event || {bases:[null,null,null]}, '1루타')
  ]);
  // v61: 실책 연출 — 해당 수비수로 살짝 줌인
  // v215: **A 등급에만** 건다(위 errorGrade 참조). B 는 카메라를 그대로 둔다.
  const _eg = errorGrade(event);
  if(_eg === 'A') camToActor(f, camLegacy(1.9), 280);

  if(kind==='overthrow'){
    // ── 과송구: 깨끗이 잡고 던졌는데 1루를 한참 넘긴다 ──
    Try6.caught(f); gameSfx('catch', {gain:.62});
    playAct(f,'field',280); await sleep(Math.max(90, 200/gameSpeed));
    const over = beyondM(f.x, f.y, tgt.x, tgt.y, 7+Math.random()*6);   // 베이스 7~13 m 뒤
    const cvE = coverBase(1, {exclude: fid});                          // 1루수는 베이스에 있다
    await throwFrom(f, over.x+(Math.random()*16-8), over.y, {actMs:340});  // 구속은 정상 송구 그대로
    gameSfx('error');
    errorFloat(f.x, f.y-26, _eg==='A' ? '송구 실책!' : '송구 실책', _eg);
    flushResultComm();
    /* v212: 클로즈업(228%)을 공이 손을 떠난 뒤에도 야수에게 붙들어 두면, 빠진 공도
       쫓아가는 백업도 **화면 밖**에서 움직인다 — 중계가 설명하는 플레이가 그림 밖에 있다.
       공이 떠나는 순간 놓아준다(기존 헬퍼, 새 상수 없음). */
    if(_eg === 'A') camFollowBall(over.x, over.y, 420, '실책');
    if(cvE) playAct(cvE.actor,'field',220);           // 손 뻗지만 닿지 않는다
    // 백업이 쫓아가 주워 2루로 중계(추가 진루 저지)
    const bId = nearestFielder(over.x, over.y, fid), bk = SC.fielders[bId];
    faceActor(bk, over.x, over.y);
    await runActor(bk, over.x, over.y, {minMs:240});
    playAct(bk,'field',280);
    holdBall(bk);      // v213 [QA/F12]: 좌표 대입 금지 — holdBall 이 잇고 소유권을 잡는다
    await sleep(Math.max(80, 180/gameSpeed));
    const cv2 = coverBase(2, {exclude: bId});
    if(cv2){ await throwFrom(bk, cv2.x, cv2.y, {actK:0.45, mps:THROW_MPS_MAX});
             gameSfx('mitt'); playAct(cv2.actor,'field',220); holdBall(cv2.actor); }
  } else if(kind==='weak'){
    // ── 약송구: 힘없이 던져 베이스 앞에 처박힌다. 1루수가 베이스를 비우고 나온다 ──
    Try6.caught(f); gameSfx('catch', {gain:.62});
    playAct(f,'field',280); await sleep(Math.max(90, 200/gameSpeed));
    const shortP = beyondM(f.x, f.y, tgt.x, tgt.y, -(5+Math.random()*3));   // 베이스 5~8 m 앞
    /* 구속 override 가 핵심이다 — throwArc 가 travelMs 에 넘기므로, 설계 16 m/s 는
       정상 송구(34 m/s)의 **딱 2배 시간**이 된다. 손으로 ms 를 고를 필요가 없다. */
    await throwFrom(f, shortP.x, shortP.y, {mps: THROW_MPS_MIN*0.9, h:8, actMs:360});
    gameSfx('error');
    errorFloat(f.x, f.y-26, _eg==='A' ? '약송구!' : '약송구', _eg);
    flushResultComm();
    const first = SC.fielders['1b'];
    /* v213 [#44]: 공을 주기 전에 **사람을 기다린다.** 예전엔 runActor 를 await 하지 않아
       원바운드가 죽은 뒤 공이 몇 m 뒤로 끌려가 아직 달려오는 1루수에게 붙었다. */
    await Promise.all([
      ballArc(shortP.x, shortP.y-2, travelMs(shortP.x,shortP.y,shortP.x,shortP.y-2, 8, 140), 2, easeOut, true),
      first ? runActor(first, shortP.x, shortP.y, {minMs:180}) : Promise.resolve()
    ]);
    if(first){ playAct(first,'field',260); holdBall(first); }
  } else {
    // ── 포구미스: 글러브에 맞고 튄 뒤 땅볼로 굴러 죽는다. 야수가 쫓아가 줍는다 ──
    const off = beyondM(PLATE.x, PLATE.y, f.x, f.y, 2.5+Math.random());   // 타구 진행 방향으로 계속
    await ballArc(off.x, off.y, Math.max(90, 150/gameSpeed), 9, null, true);   // ① 튄다 — 짧고 높게
    gameSfx('error');
    errorFloat(f.x, f.y-26, _eg==='A' ? '포구 실책!' : '포구 실책', _eg);
    flushResultComm();                 // v209: 실책이 드러나는 프레임에 중계
    // ② 진행 방향 ±30° 로 8~13 m 굴러간다. h:0 + easeOut 이 '굴러서 죽는' 읽기를 만든다.
    const th = Math.atan2(off.y-f.y, off.x-f.x) + (Math.random()*1.05-0.525);
    const D  = 8+Math.random()*5;
    const roll = clampToField(f.x+Math.cos(th)*D*FIELD_UX, f.y+Math.sin(th)*D*FIELD_UY, 24);
    await ballArc(roll.x, roll.y, travelMs(f.x,f.y,roll.x,roll.y, 7.5, 220), 0, easeOut, true);
    // ③ 수비가 쫓아가 줍는다
    faceActor(f, roll.x, roll.y);
    await runActor(f, roll.x, roll.y, {minMs:200});
    playAct(f,'field',280);
    /* ⚠ v213 [QA / F12]: 좌표 대입은 순간이동이다. runActor 는 stopTweens 로 **조기 해제**될 수
       있어(v52 계약) 야수가 roll 에 못 미친 채 여기에 닿는다 — 그 차이가 한 프레임에 튄다
       (실측 7.5 m / 18 ms = 화면 415 m/s, 도착점 중견수 0.0 m).
       holdBall 이 1.5 m 를 넘으면 거리에 비례해 이어 붙이고, 소유권까지 잡는다. */
    holdBall(f);
    await sleep(Math.max(90, 220/gameSpeed));
  }
  camToIdle(500);          // v61: 줌아웃 복귀
  await _errRunJob;        // v212: 주루는 위에서 이미 시작했다 — 여기서 도착만 기다린다
  if(event && event.basesAfterHit) setRunnersToBases(event.basesAfterHit);
  // 출루한 타자 액터 숨김(실제 주자가 1루 담당). 다음 타석에서 복원.
  SC.batter.vis=false; SC.batter.act=null;
  stopTweens(SC.batter); {const _b=boxXY(); SC.batter.x=_b.x; SC.batter.y=_b.y;} SC.batter.dir=4; SC.batter.run=false;
  startBallHome();   // v204
  returnFielders(320);
}

// ════════════ 안타 / 진루 ════════════
// 단일 액터를 fromBase → toBaseNum 까지 베이스 순서대로 이동
/* v198: 주루 시간은 '거리 ÷ 실제 주력'이다.
     segMs(기존 230~360 ms/베이스)는 실측 주자 속도 18.7~66.5 m/s 의 원인이었다.
     이제 등급 spd 가 5.6~8.2 m/s 로 환산돼, 홈→1루가 약 4.0~4.6 초가 된다(실제와 동일).
     segMs 인자는 호환을 위해 남기되 **하한**으로만 쓴다.
   slideIn=true 면 마지막 베이스는 slideIntoBase() 로 미끄러져 들어간다. */
/* ══ v215 [사용자 지시 ①] "뛸 때 쓰리피트라인으로 뛸 것" ═══════════════════════════
   [지금까지] 타석 → 1루가 **직선 보간 하나**였고, 출발점이 홈–1루 선의 **페어(내야) 쪽**
     이라 주자가 라인 안쪽을 비스듬히 잘라 들어왔다(실측 출발 시 공터 1.4 m · 표준 3.1 m ·
     돔 4.9 m 안쪽, 1루에서 0 으로 수렴). 쓰리피트 레인은 구현 자체가 없었다.
   [실제 규칙] 레인은 홈–1루 선의 **파울 쪽** 3피트(0.9 m) 통로이고, **마지막 45피트**에만 적용된다.
   [왜 과장하나] 0.9 m 는 이 화면에서 홈–1루 거리의 **2~4%** 라 눈에 보이지 않는다.
     규칙의 모양(후반부에 파울 쪽으로 붙어 달린다)이 읽히도록 폭을 키운다.
   ⚠ LANE_M 을 4.0 이상으로 키우면 검출기 F9(PATH_OFF_M=4.0)가 주로 이탈로 잡는다.
   ⚠ 경유점이 늘면 경로가 길어진다 — 시간은 반드시 travelMs 로 잰다(고정 ms 금지). */
const LANE_M = 1.9;              // 파울 쪽 레인 폭(과장). F9 상한 4.0 m 아래
const LANE_AT = 0.55;            // 이 지점부터 레인에 붙는다(규칙의 '마지막 45피트')
function laneOffsetToFoul(ax, ay, bx, by, metres){
  const ux = (bx-ax)/FIELD_UX, uy = (by-ay)/FIELD_UY;
  const ul = Math.hypot(ux, uy) || 1;
  let nx = -uy/ul, ny = ux/ul;                                  // 법선(미터 공간)
  const b2 = BASEPT[2];
  const fx = (b2.x-ax)/FIELD_UX, fy = (b2.y-ay)/FIELD_UY;       // 페어(2루) 방향
  if(nx*fx + ny*fy > 0){ nx = -nx; ny = -ny; }                  // 2루 쪽이면 뒤집는다 → 파울 쪽
  return { x: nx*metres*FIELD_UX, y: ny*metres*FIELD_UY };
}
async function walkPath(actor, fromBase, toBaseNum, segMs, slideIn){
  let cur = fromBase;
  actor.run = true;   // 주루 시작 — 전 구간 run 유지(중간 베이스 통과 시 dedup으로 사라지는 문제 방지)
  const mps = runMps(actorStat(actor));
  while(cur < toBaseNum && cur < 4){
    const nx = cur + 1;
    const isFinal = (nx === toBaseNum);
    // 중간 통과 베이스는 라인(베이스)을 정확히 밟고, 최종 잔류 베이스만 점유 오프셋(겹침 최소).
    const pt = nx >= 4 ? BASEPT.home : (isFinal ? occXY(nx) : {x:BASEPT[nx].x, y:BASEPT[nx].y});
    // 타석(0)에서 출발하는 첫 구간만 정지 출발 보정을 받는다.
    const v = mps * (cur===0 ? RUN_STANDING_START : 1);
    /* v212: 슬라이딩은 **그 베이스에 플레이가 있을 때만** 한다.
       [왜] slideIn 은 '최종 베이스면 무조건' 이라는 뜻으로만 쓰여, 송구가 아예 없는 상황
         (단타로 1루, 볼넷 밀어내기, 땅볼 포스 진루)에서도 주자가 몸을 던졌다.
         게다가 **1루는 야구에서 뛰어서 통과하는 베이스**다 — 슬라이딩하면 오히려 늦다.
         같은 파일의 병살 연출은 이미 타자를 1루 너머로 오버런시키고 있어 한 화면 안에서 충돌했다. */
    /* v215 [①]: 타석 → 1루 구간만 파울 쪽 레인을 거친다. 다른 베이스 간에는 레인이 없다. */
    if(cur === 0 && nx === 1 && !gameSkipped && !inningSkip){
      const _off = laneOffsetToFoul(actor.x, actor.y, pt.x, pt.y, LANE_M);
      const _lx = actor.x + (pt.x-actor.x)*LANE_AT + _off.x;
      const _ly = actor.y + (pt.y-actor.y)*LANE_AT + _off.y;
      await moveActor(actor, _lx, _ly,
        travelMs(actor.x, actor.y, _lx, _ly, v, Math.min(segMs||0,160)), true, easeStart);
      actor.run = true;
    }
    if(isFinal && slideIn && nx < 4 && nx !== 1){
      await slideIntoBase(actor, pt.x, pt.y, v, cur===0?easeStart:easeLinear);
    }else{
      await moveActor(actor, pt.x, pt.y, travelMs(actor.x, actor.y, pt.x, pt.y, v, Math.min(segMs||0,160)), true, cur===0?easeStart:easeLinear);
    }
    gameSfx('base_step',{gain:isFinal?.82:.46});      // 베이스를 밟는 실제 도착 프레임
    actor.run = true;   // moveActor가 끝에서 run=false로 만들지만, 다음 구간 위해 즉시 복구
    cur = nx;
  }
  actor.run = false;   // 최종 도착 후에만 정지
  return cur;
}
async function animateBatterAdvance(toBase, segMs){
  const finalBase = toBase;
  const seg = segMs || Math.max(230, 520 / finalBase);
  // 타자가 1루에 머무는 안타: 1루수가 베이스를 비켜줘야 주자와 겹치지 않는다.
  //   1루수를 베이스에서 외야쪽으로 잠깐 물러나게 했다가, 주자 안착 후 홈포지션 복귀.
  const f1b = SC.fielders['1b'];
  let f1bHome=null;
  if(finalBase===1 && f1b){
    f1bHome={x:f1b.x, y:f1b.y};
    // 베이스(BASEPT[1]) 기준 외야+우측으로 한 발 비킴
    const off = { x: BASEPT[1].x + (BASEPT[1].x-PLATE.x)*0.10 + 6, y: BASEPT[1].y - 14 };
    runActor(f1b, off.x, off.y, {minMs:200});
  }
  const finalCur = await walkPath(SC.batter, 0, finalBase, seg, true);
  /* ⚠ v213 [사용자 지시] "진루 시 베이스를 밟고 더 나아갔다가 다시 돌아오는 모션이 보임.
     각 루의 베이스에서 바로 멈출 것." — v212 가 넣은 오버런을 걷어낸다.
     야구 규칙상으로는 1루 오버런이 맞지만, 화면에서는 '지나쳤다 돌아오는' 군더더기로 읽힌다. */
  SC.batter.run = false;
  // v198: 베이스 안착 슬라이딩은 walkPath(slideIn) 안에서 실제로 미끄러지며 끝난다.
  if(finalCur >= 4) await scoreAtHome(SC.batter);   // 홈인(홈런 등) → 더그아웃으로 걸어나감
  // 1루수 홈포지션 복귀(주자 안착 후)
  /* v212: 1루수를 원위치로 되돌리지 않는다. FHOME['1b'] 는 1루 베이스에서 7.3 유닛이라
     주자가 안착한 뒤 되돌리면 **둘이 한 덩어리로 포개진다**(v209 주석이 같은 수치로 이미
     기록한 현상인데, 그때는 snapFieldersHome 경로만 고쳤다). 회피는 applyFielderRunnerShift
     가 담당하고, 타석 경계에서 다시 적용된다. */
  void f1bHome;
  // 타석 복귀/숨김은 animateHit에서 setRunnersToBases와 함께 처리(실제 주자로 교체)
}
/* v165: animateAdvances(v160) 삭제.
   아웃 시 주자 진루는 각 연출이 event.finalBases/advances 를 직접 반영한다:
     · 땅볼/번트  → animateGroundOut 의 runnerJobs(before→finalBases 대조)
     · 플라이     → animateFlyOut 의 leads 경로(태그업 진루·희생플라이 홈인)
     · 병살/삼중살 → animateDoublePlay 의 ② 주자 출발(무사 병살 득점·진루 포함)
   v160이 이 함수를 각 연출 '꼬리'에 덧대면서 같은 진루가 두 번 연출되는 회귀가 있었다. */

async function animateRunnersAfterHit(event, type, segMs){
  const before = event.bases;
  const adv = type==='1루타'?1 : type==='2루타'?2 : type==='3루타'?3 : 4;
  const seg = segMs || 230;

  // 진루는 위치 기반 결정론으로 계산: 각 주자는 자기 베이스 + 타격 진루수만큼 전진.
  // (기존: basesAfterHit 객체 참조 매칭 → 만루 등에서 동일 객체 재활용으로 3루주자가 1루로 가는 오매칭 발생)
  let tmpIdx = 0;
  const assignments = [];
  for(let i=0; i<3; i++){
    if(!before[i]) continue;
    const nm = before[i].name || "";
    const destBase = (i+1) + adv;   // 1루주자+adv, 2루주자+adv, 3루주자+adv (4 이상이면 홈인)
    if(SC.runners[i]) SC.runners[i].vis = false;  // 실제 주자 → 임시 주자로 인계 (겹침/유령 방지)
    const actor = SC.tempRunners[tmpIdx++];
    const _sp = occXY(i+1);
    actor.x = _sp.x;
    actor.y = _sp.y;
    actor.name = nm; c9BindRoster(actor,before[i]);
    actor._stat = (typeof before[i].spd==="number") ? before[i].spd : null;
    actor.vis = true;
    actor.run = false;
    actor.act = null;
    assignments.push({ actor, fromBase: i+1, destBase });
  }

  await Promise.all(assignments.map(({ actor, fromBase, destBase }) => (async()=>{
    const finalCur = await walkPath(actor, fromBase, destBase, seg, true);
    if(finalCur >= 4){
      await scoreAtHome(actor);   // 홈인 → 더그아웃 쪽으로 걸어나간 뒤 사라짐(갑작스런 소멸 금지)
    } else {
      actor.run = false;       // 베이스 잔류 → 그대로 표시. setRunnersToBases가 인계
    }
  })()));
}
// 특정 좌표에서 가장 가까운 야수 id (투수/포수 및 제외 대상 제외 — 내야수/외야수 백업용)
function nearestFielder(x, y, exceptId){
  let best=null, bd=Infinity;
  for(const id of FIELDER_IDS){
    if(id===exceptId || id==='pitcher' || id==='catcher') continue;
    const f=SC.fielders[id]; const d=Math.hypot(f.x-x, f.y-y);
    if(d<bd){ bd=d; best=id; }
  }
  return best || exceptId;
}
/* ══ v204: 타구 처리 뒤 **공을 내야로 돌려보낸다** ═══════════════════════════════
   [사용자 지적] "안타된 공은 주자들이 진루에 성공해도 일단 송구하여 최종적으로
     포수에게 송구 후 마무리".
   [실측] 지금은 그런 과정이 아예 없다. 플레이 영상 캡처에서, 안타 50.5초에 우익수
     옆에 있던 공이 50.8초에 화면에서 사라지고 송구 장면 없이 다음 투구로 넘어간다.
     뜬공 포구(38.5초)도 마찬가지로 공이 그 자리에서 없어진다.
     야구에서 플레이는 **공이 내야로 돌아와야** 끝난다.
   [규칙] 공을 쥔 야수가 멀면 컷오프를 한 번 경유하고, 마지막은 **항상 포수**로 간다.
     포수가 공을 쥐면 그 플레이는 끝난 것이다. */
const RELAY_FROM_M = 34;        // 포수까지 이보다 멀면 컷오프를 한 번 거친다
function ballHolderId(){
  // 공이 실제로 있는 자리에서 가장 가까운 야수 = 방금 처리한 사람.
  let best='pitcher', bd=Infinity;
  for(const id of FIELDER_IDS){
    const f=SC.fielders[id]; if(!f) continue;
    const d=Math.hypot(f.x-SC.ball.x, f.y-SC.ball.y);
    if(d<bd){ bd=d; best=id; }
  }
  return best;
}
/* v209: 포수 귀구(歸球)는 **플레이 꼬리에서 기다리지 않는다**.
   [왜] v204 에서 "안타된 공은 최종적으로 포수에게 송구 후 마무리" 를 만족시키려
     플레이 끝에 await 를 걸었다. 그런데 그 시점엔 타자가 이미 아웃 점멸로 사라진 뒤라,
     실측(v208) 결과 **타자 없는 화면이 2.5~3.3초** 이어졌다. 이는 v199 에서
     returnFielders 의 await 를 걷어내며 없앴던 죽은 시간과 정확히 같은 종류다.
   [계약 유지] 공은 여전히 반드시 포수 손에서 끝난다. 다만 그 송구가
     **다음 타자가 타석으로 걸어 들어오는 동안** 진행된다(실제 야구 그대로).
     다음 투구는 awaitBallHome() 으로 귀구 완료를 보장하고서야 시작한다. */
let _ballHomeJob = null;
function startBallHome(fromId){
  if(gameSkipped || inningSkip){ _ballHomeJob=null; return; }
  _ballHomeJob = returnBallToPitcher(fromId).catch(()=>{});
}
async function awaitBallHome(){
  const j=_ballHomeJob; _ballHomeJob=null;
  if(j) await j;
}
/* ══ v212 [사용자 지적] "외야에 떨어진 공이 아무도 안 주웠는데 스스로 수비수에게 오는 오류" ══
   [원인] 귀구는 `throwFrom(from, …)` 로 시작하는데, throwFrom 의 v207 이음새가
     **공이 어디에 있든 90 ms 짜리 호(arc)로 던지는 사람 손에 끌어다 놓는다.**
     그 이음새는 원래 '포구한 야수가 1~2 m 옆의 공을 집어 던진다' 를 매끄럽게 하려던 것이라
     짧은 거리를 전제한다. 그런데 안타·플라이 타구가 외야에 떨어진 채 아무도 줍지 않으면
     거리가 10~25 m 가 되고, 그 거리를 0.09초에 건너오니 공이 **스스로 날아오는** 그림이 된다.
     (검출기 F12 의 속도 문턱 360 m/s 아래라 조용히 통과했다 — 15 m / 90 ms = 167 m/s.)
   [고침] 공이 **아무의 손에도 없고** 멀리 있으면, 던지기 전에 **주우러 간다.**
     야구에서 공은 저절로 오지 않는다. 그 뒤에는 holdBall 이 소유권을 잡으므로
     이음새 조건(거리 > 1.5 m)에 애초에 걸리지 않는다. */
const BALL_PICKUP_M = 3.0;        // 이 거리 안이면 그 자리에서 집는 것으로 본다
async function fetchBallIfLoose(f){
  if(!f || gameSkipped || inningSkip) return;
  if(!SC.ball.vis || SC.ball._held) return;
  if(metresBetween(f.x, f.y, SC.ball.x, SC.ball.y) <= BALL_PICKUP_M) return;
  const p = { x:SC.ball.x, y:SC.ball.y };
  faceActor(f, p.x, p.y);
  await runActor(f, p.x, p.y, {minMs:200});
  playAct(f, 'field', 280);
  await sleep(Math.max(80, 200/gameSpeed));
  holdBall(f);
}
/* ══ v214 [사용자 지시] 마무리 송구는 **포수가 아니라 투수에게** ═══════════════════
   "공을 주운 뒤 마무리로 포수에게 송구하는 모습이 자주 보이는데, 실제 야구 룰과 플레이를
    검토하여 반드시 포수에게 송구해야 할 상황이 아니라면 필요한 인원에게 송구하는 정도에서
    마무리 할 것."
   [이것은 v204 규칙의 **개정**이다] v204 의 "안타된 공은 … 최종적으로 포수에게 송구 후
     마무리" 도 사용자 지시였다. 이번 지시가 그것을 실제 야구 쪽으로 되돌린다.
   [실제 야구] 플레이가 끝나면 공은 **투수에게** 돌아간다 — 투수가 마운드에서 공을 쥐고
     다음 타자를 맞이하기 때문이다. 포수가 공을 받는 경우는 셋뿐이다.
       ⓐ 투구            ⓑ 홈 승부(주자가 홈으로 뛴다)      ⓒ 포수가 직접 처리(번트·낫아웃·폭투)
     외야 타구는 컷오프맨을 거쳐 내야로 돌아오고, 내야는 그대로 투수에게 토스한다.
   [지시 ③ 도 여기서 사라진다] "야수가 공을 줍고 포수에게 송구했다가 포수가 다시 유격수에게
     송구해서 2루로 태그" — 마무리 송구가 포수를 거치지 않으면 그 경로 자체가 생기지 않는다.
   [부수 이득] 다음 투구는 마운드에서 시작한다. 공이 투수 손에서 끝나면 그 사이 이동이
     아예 없어진다(v211 이 막으려던 29.7 m 순간이동의 근원이 사라진다).
   ⚠ 함수 이름을 바꿨다(returnBallToCatcher → returnBallToPitcher). 진입점인
     startBallHome/awaitBallHome 은 그대로다 — 검증기가 그 토큰을 요구한다. */
function ballHomeTargetId(){
  /* 포수가 이미 쥐고 있으면 더 돌릴 이유가 없다(홈 승부·번트·낫아웃이 여기 해당한다). */
  if(SC.ball._held && SC.ball._held === SC.fielders.catcher) return 'catcher';
  return 'pitcher';
}
/* v227 [18차 '바깥쪽으로 송구']: 귀구의 중계맨 = 던지는 사람과 받는 사람 중간에서 가장 가까운 야수였다 — 파울 지역으로 빠진 공을 주운
   3루수(홈에서 29 m)가 그보다 깊은 유격수(43 m)에게 던지는 그림이 나왔다(실측). v215 ⑥ 대로 중계맨은 **던지는 사람보다 깊지 않은** 야수 가운데서만
   고른다(0.5 m 여유). 없으면 중계 없이 곧장 던진다. 검출기 verify_v227 ③ⓓ. */
function relayCutId(from, tgt, fromId){
  const rFrom = metresBetween(PLATE.x, PLATE.y, from.x, from.y), mx = (from.x+tgt.x)/2, my = (from.y+tgt.y)/2;
  let best = null, bd = Infinity;
  for(const id of FIELDER_IDS){
    if(id === fromId || id === 'pitcher' || id === 'catcher') continue;
    const f = SC.fielders[id]; if(!f || f === from || f === tgt) continue;
    if(metresBetween(PLATE.x, PLATE.y, f.x, f.y) > rFrom + 0.5) continue;
    const d = Math.hypot(f.x - mx, f.y - my); if(d < bd){ bd = d; best = id; }
  }
  return best;
}
async function returnBallToPitcher(fromId){
  if(gameSkipped || inningSkip) return;
  const tgtId = ballHomeTargetId();
  const tgt = SC.fielders[tgtId];
  const from = SC.fielders[fromId || ballHolderId()];
  if(!tgt || !from || from===tgt) return;
  await fetchBallIfLoose(from);          // v212: 스스로 오지 않는다 — 누군가 주우러 간다
  if(gameSkipped || inningSkip) return;
  /* v248 [사용자 지시] "수비된 공은 반드시 투수에게까지 전달될 필요는 없음 — 반드시 투수에게까지 전달되어야 인플레이가 끝나는 상황에만 투수에게".
     [실측 보고] 1루수가 받은 공을 3루수(중계)에게 줬다가 투수가 받는 송구가 나왔다.
     [고침] 내야수·포수가 쥔 공은 이미 플레이가 끝난 공 — 송구하지 않는다(다음 투구가 공을 마운드로 되돌리며 숨긴다).
       외야수가 쥔 공만 내야로 들어온다: 멀면 중계맨에게 던지고 **거기서 끝**(중계맨이 다시 투수에게 던지지 않는다), 가까우면 투수에게 곧장. */
  const _fid = fromId || ballHolderId();
  if(!['lf','cf','rf'].includes(_fid)) return;
  const far = metresBetween(from.x, from.y, tgt.x, tgt.y) > RELAY_FROM_M;
  if(far){
    const cutId = relayCutId(from, tgt, fromId||ballHolderId());
    const cut = cutId ? SC.fielders[cutId] : null;
    if(cut && cut!==from && cut!==tgt){
      await throwFrom(from, cut.x, cut.y, {actK:0.45, mps:THROW_MPS_MAX});
      gameSfx('mitt'); { const _s = holdBall(cut); if(_s) await _s; }
      /* ⚠ v214 [검출기 F24]: 240 ms 고정 클립이 대기보다 짧으면 그 차이만큼 중계맨이
         **마지막 셀로 굳는다** — 주자가 아직 뛰는 중이면 그것이 곧 '멀뚱히 서 있음' 이다
         (실측 1148 ms). 클립이 대기를 덮도록 길이를 맞춘다. */
      const _wait = Math.max(50, 110/gameSpeed);
      playAct(cut, 'field', 220);   // v248: 중계맨이 받고 끝 — 투수에게 다시 던지지 않는다
      return;
    }
  }
  await throwFrom(from, tgt.x, tgt.y, {actK:0.45, mps:THROW_MPS_MAX});   /* v211: 죽은 공(아웃 확정 뒤·귀구) 송구는 와인드업을 45%로 줄인다 — 8셀 모두 재생된다 */
  gameSfx('mitt'); playAct(tgt, 'field', 220);   // v213: 좌표 대입 금지 / v214: 받는 동작을 준다
  /* v237 [d98]: 받는 사람이 그새 걸어 1.5 m 넘게 벗어났으면 holdBall 이 짧은 이음새 호를 띄운다. 그 호까지 끝나야 공이 손에 있다 —
     awaitBallHome 을 기다린 다음 연출(투구 · 도루)이 공을 가져갈 때 남은 호가 공을 되끌지 않게 한다. 이음새가 없으면 기다리지 않는다(마이크로태스크 순서 그대로). */
  { const _seam = holdBall(tgt); if(_seam) await _seam; }
}
// 1차 진루(fromBases) → 최종(toBases)로 각 주자를 추가로 한 베이스씩 진루.
// 주자는 이름으로 목적지를 추적하고, toBases에 없으면 홈인(득점)으로 처리.
async function advanceRunnersStep(fromBases, toBases){
  let tmp=0; const jobs=[];
  for(let i=0; i<3; i++){
    if(!fromBases[i]) continue;
    const nm = fromBases[i].name || "";
    let destIdx=-1;
    for(let j=0;j<3;j++){ if(toBases[j]===fromBases[i]){ destIdx=j; break; } }   // 객체 식별자 매칭
    /* v165: 이름 폴백 — 엔진의 악송구 경로는 1차(stage1)와 최종(basesAfterHit)에서
       toRunner(batter)를 각각 호출해 '같은 타자'가 서로 다른 래퍼 객체가 된다.
       식별자 매칭만 쓰면 타자는 항상 실패해 destB=4(홈)로 계산됐고,
       악송구마다 타자가 홈까지 4바퀴를 돌아 더그아웃으로 퇴장한 뒤
       실제 상태(2루)에 재출현하는 연출 결함이 있었다(Playwright 궤적 실측). */
    if(destIdx<0){
      for(let j=0;j<3;j++){ if(toBases[j] && (toBases[j].name||"")===nm){ destIdx=j; break; } }
    }
    const destB = destIdx>=0 ? destIdx+1 : 4;   // 양쪽 모두 없으면 홈(득점)
    if(SC.runners[i]) SC.runners[i].vis=false;   // 실제 주자 → 임시 주자 인계
    const actor = SC.tempRunners[tmp++];
    if(!actor) break;
    const _sp2 = occXY(i+1);
    actor.x=_sp2.x; actor.y=_sp2.y; actor.name=nm; c9BindRoster(actor,fromBases[i]); actor.vis=true; actor.run=false; actor.act=null;
    actor._stat = (typeof fromBases[i].spd==="number") ? fromBases[i].spd : null;
    jobs.push({actor, fromB:i+1, destB});
  }
  await Promise.all(jobs.map(({actor, fromB, destB}) => (async()=>{
    const fc = await walkPath(actor, fromB, destB, 240, true);
    if(fc>=4){ await scoreAtHome(actor); }   // v165: 홈인 → 더그아웃 퇴장(즉시 소멸 금지)
  })()));
}
// 악송구 연출: 포구한 야수가 내야로 송구 → 빗나가 굴러감 → 백업 야수가 주워 재송구
/* runnersJob: 주어지면 **마지막 회수 송구 직전에** 기다린다(주자가 먼저 안착해야 한다). */
async function animateWildThrow(fielderId, runnersJob, event){
  const f = SC.fielders[fielderId];
  const tgt = BASEPT[2];                          // 2루(컷오프/포스) 방향으로 송구 시도
  const cv2 = coverBase(2, {exclude: fielderId}); // v211: 빈 베이스로 던지지 않는다 — 커버를 먼저 보낸다
  faceActor(f, tgt.x, tgt.y);
  await sleep(60);
  /* ══ v215 [사용자 지시 ⑥] 빠지는 방향을 뒤집는다 ═══════════════════════════════
     [지시] "외야수에게서 송구받은 내야수가 다시 외야수에게 던졌다가 다시 받는 상황 …
       반드시 송구는 바깥쪽에서 안 쪽으로 이뤄져야함."
     [지금까지] `wy = tgt.y − (28~54)` — **항상 홈에서 더 먼 쪽**을 골랐다. 던지는 사람이
       외야수면 결과가 본인보다 15~22 m 더 깊은 무인지대가 된다
       (150초 실측 4건: lf d38.4→d60.8 / cf d35.8→d66.4, 받는 지점에서 가장 가까운 야수가 11~17 m 밖).
     [고침] **송구선을 베이스 너머로 연장한다** — 실제로 빠지는 방향이다.
       외야수가 2루로 던지면 그 연장은 내야 쪽이고, 내야수가 던지면 파울 쪽으로 빠진다.
       둘 다 '바깥 → 안쪽' 을 지킨다. 좌우 산포는 송구선의 법선으로 준다.
     [지시 ②] 파울 지역으로 빠져도 된다 — clampToPlayable 이 그 구장의 실제 파울선까지 열어 준다.
     ⚠ 다시 `tgt.y − …` 로 돌아가면 외야수가 자기 뒤로 던지는 그림이 그대로 돌아온다. */
  let wx, wy;
  {
    const ux = tgt.x - f.x, uy = tgt.y - f.y;
    const ul = Math.hypot(ux, uy) || 1;
    const side = Math.random()<0.5 ? -1 : 1;
    const lat = (3 + Math.random()*4) * side;                           // 법선 방향 3~7 m
    const scatter = (q)=>clampToPlayable(q.x + (-uy/ul)*lat*FIELD_UX,
                                         q.y + ( ux/ul)*lat*FIELD_UY, 24);
    let p = scatter(beyondM(f.x, f.y, tgt.x, tgt.y, 7 + Math.random()*5));  // 베이스 7~12 m 너머
    /* ⚠ 이 구장은 **압축되어 있다.** 외야수가 2루보다 얕다(실측: cf 홈에서 35.0 m,
       2루 42.7 m). 그래서 '베이스 너머 연장' 만으로는 외야수 송구가 여전히 더 깊어진다
       (수정 1차 실측: cf d35.0 → d49.7). 기하에 맡기지 말고 **불변식을 직접 건다** —
       외야수의 악송구는 자기보다 깊은 곳에서 끝나지 않는다. 깊어지면 베이스 너머
       **홈 쪽**으로 돌린다(실제로도 외야 송구는 내야로 튀어 들어간다).
       내야수가 외야로 빠뜨리는 것은 실제 야구에서 정상이므로 그대로 둔다. */
    if(OUTFIELD_IDS[fielderId]){
      const dF = metresBetween(PLATE.x, PLATE.y, f.x, f.y);
      if(metresBetween(PLATE.x, PLATE.y, p.x, p.y) > dF){
        p = scatter(beyondM(tgt.x, tgt.y, PLATE.x, PLATE.y, 5 + Math.random()*4));
      }
    }
    wx = p.x; wy = p.y;
  }
  await throwFrom(f, wx, wy, {h:26, actMs:360});  // 악송구 — 공이 빠져 굴러감
  gameSfx('error');
  /* v215 [지시 ③]: 악송구에는 텍스트가 아예 없었다(소리만). 등급은 errorGrade 가 정한다. */
  {
    const _wg = errorGrade(event);
    errorFloat(f.x, f.y-26, _wg==='A' ? '악송구!' : '악송구', _wg);
  }
  /* v211: 빠진 공은 **구른다.** 예전엔 송구가 끝난 자리에서 공이 그대로 멈춰,
     백업이 '정지한 공'을 주우러 가는 그림이었다. 굴러가는 거리는 travelMs 로 잰다
     — 상수 ms 를 쓰면 구장 metric 에 따라 체감 속도가 2배까지 흔들린다(v211 실책 연출과 동일 규칙). */
  {
    const _rl0 = beyondM(tgt.x, tgt.y, wx, wy, 4+Math.random()*4);
    const _rl = clampToPlayable(_rl0.x, _rl0.y, 24);   // v215 [②]: 파울 지역도 허용
    await ballArc(_rl.x, _rl.y, travelMs(wx,wy,_rl.x,_rl.y, 9, 180), 0, easeOut, true);
    wx = _rl.x; wy = _rl.y;
  }
  // 백업 야수가 공을 쫓아가 주움
  const bId = nearestFielder(wx, wy, fielderId);
  const bk = SC.fielders[bId];
  faceActor(bk, wx, wy);
  await runActor(bk, wx, wy, {minMs:240});
  if(cv2) playAct(cv2.actor, 'field', 220);        // v213 [#46]: 커버도 빠지는 공에 손을 뻗는다
  playAct(bk, 'field', 280);
  holdBall(bk);      // v213: 좌표 대입 금지 — holdBall 이 잇고 소유권을 잡는다(ballHolderId 용)
  await sleep(Math.max(90, 220/gameSpeed));
  // 재송구(중계) → 3루 방향으로 진루 저지 시도
  playAct(bk, 'relay', 340);
  /* v211: 3루에도 **받을 사람을 보낸다.** 주운 사람이 3루수 본인이면 던질 곳이 없으므로
     실제 야구대로 투수 컷오프로 돌린다. */
  if(runnersJob) await runnersJob.catch(()=>{});   // v212: 주자가 안착한 뒤에 회수 송구
  const cv3 = coverBase(3, {exclude: bId});
  const _t3 = cv3 ? cv3 : {x:SC.fielders.pitcher.x, y:SC.fielders.pitcher.y, actor:SC.fielders.pitcher};
  await throwFrom(bk, _t3.x, _t3.y, {actMs:340});
  gameSfx('mitt');
  if(_t3.actor){ playAct(_t3.actor, 'field', 240); holdBall(_t3.actor); }
  releaseBase(cv2, 300);      // v213 [#46]: 이 연출은 returnFielders 를 부르지 않는다
  await sleep(120);
}
async function animateHit(type, batter, event){
  gameSfx(type==='홈런'?'bat_homer':((type==='2루타'||type==='3루타')?'bat_extra':'bat_hit'));
  // v148: 장타 이상은 관중이 크게 반응한다(타구가 뻗는 동안 고조)
  if(type==='홈런'){ gameSfx('homer_fly', {gain:0.9}); gameSfx('crowd_roar', {gain:1.0}); }
  else if(type==='2루타'||type==='3루타') gameSfx('crowd_swell', {gain:0.8});
  const isWild = !!(event && event.errSong && event.basesAfterHitBase);
  // 악송구면 타구 연출은 원래 안타(errSongBase) 기준
  const shotType = isWild ? (event.errSongBase || type) : type;
  let tx,ty,fid=null,_nearIF=null,_nearIFm=0;
  if(shotType==='1루타'){
    /* v211: 예전엔 **야수를 먼저 고르고 그 정위치 ±15 안에** 떨어뜨려, 야수가 제자리에서 받았다.
       v209 가 animateFlyOut 에서 이미 버린 패턴이다(같은 이유: '아무도 안 움직이는데 아웃').
       실제 안타는 타구가 먼저 어디로 갈지 정해지고, 거기에 가장 가까운 야수가 달려간다.
       1루타는 **얕게** 떨어뜨려 야수 앞에 지거나 사이를 빠지게 한다. */
    const _lane=Math.random(), _depth=0.56+Math.random()*0.18;
    const _A=FHOME.lf,_B=FHOME.cf,_C=FHOME.rf;
    const [_p,_q,_u]=_lane<0.5?[_A,_B,_lane*2]:[_B,_C,(_lane-0.5)*2];
    const _px=_p.x+(_q.x-_p.x)*_u, _py=_p.y+(_q.y-_p.y)*_u;
    const _c=clampToField(PLATE.x+(_px-PLATE.x)*_depth, PLATE.y+(_py-PLATE.y)*_depth, 28);
    tx=_c.x; ty=_c.y;
    fid=['lf','cf','rf'].reduce((a,b)=>
      fieldMetres(FHOME[a].x-tx,FHOME[a].y-ty) <= fieldMetres(FHOME[b].x-tx,FHOME[b].y-ty) ? a : b);
    /* v212: 얕은 안타(텍사스성)는 **내야수 바로 옆**에 떨어진다. 그런데 반응하는 사람이
       아무도 없어, 유격수가 고개도 안 돌리는 동안 좌익수가 30 m 뒤에서 걸어와 줍는 그림이었다
       — 보는 사람에겐 '수비 실책을 안타로 기록' 으로 읽힌다.
       가장 가까운 내야수에게 **닿지 않는 반응**을 준다: 가까우면 몸을 던지고(승인된
       sliding_catch 클립 — lungeIntoDive 가 실제로 전진시킨다), 멀면 타구 쪽으로 뛴다.
       ⚠ 거리는 fieldMetres 로 잰다 — 두 축의 유닛/미터 비율이 달라 Math.hypot 은 엉뚱한 사람을 고른다. */
    _nearIF = ['ss','2b','3b','1b'].reduce((a,b)=>
      fieldMetres(FHOME[a].x-tx,FHOME[a].y-ty) <= fieldMetres(FHOME[b].x-tx,FHOME[b].y-ty) ? a : b);
    _nearIFm = fieldMetres(FHOME[_nearIF].x-tx, FHOME[_nearIF].y-ty);
  }
  else if(shotType==='2루타'){ fid=Math.random()<0.5?'lf':'rf'; const h=FHOME[fid]; tx=h.x+(fid==='lf'?-26:26); ty=h.y-2; }
  else if(shotType==='3루타'){ fid=Math.random()<0.5?'lf':'rf'; const ph=fid==='lf'?-122:-58; const p=fpt(ph, fenceR(ph)-25); tx=p.x; ty=p.y; }
  else {
    /* v209: 홈런 타구 목표가 ty=-30 — 그려지는 필드보다 한참 위였다.
       실측(홈런 강제 60초, 캔버스 변환으로 공의 화면 좌표를 직접 계산):
       공이 화면 안에 있는 시간은 0.9초뿐이고, **카메라가 아직 176% 인 동안 화면 위로 빠져나가**
       담장을 넘는 장면이 끝내 보이지 않았다(영상 검토 12.5s 구간과 같은 증상).
       담장 바로 바깥을 목표로 잡아, 넓어진 시야 안에서 **담장을 넘는 것이 보이게** 한다.
       넘어간 뒤 공을 숨기는 것은 기존대로 animateHit 꼬리가 한다. */
    const ph = -122 + Math.random()*64;          // 좌익~우익 파울선 사이
    const p = fpt(ph, fenceR(ph) + 16);          // 담장 바로 바깥
    tx = p.x; ty = p.y;
  }

  // 공 목적지도 펜스 안쪽으로 클램프 (홈런 제외)
  if(shotType !== '홈런'){
    // v212: 야수가 닿을 수 있는 곳에만 떨어뜨린다(ACTOR_CLAMP_MARGIN + 화면 창).
    const clamped = clampToField(tx, ty, ACTOR_CLAMP_MARGIN, ACTOR_DEG_INSET);
    tx = clampToIdleView(clamped.x); ty = clamped.y;
  }

  SC.ball.x=PLATE.x; SC.ball.y=c9BatY();
  event._hitX = tx; event._hitY = ty;   // C급 텍스트 위치(타구 낙구 지점)용
  const isHR = (type==='홈런');
  // 홈런 연출: 타자 클로즈업 줌인 → 극적 정지 → 타구 따라가며 줌아웃(슬로우)
  if(isHR && !gameSkipped){
    const bx=TX(SC.batter.x), by=TY(SC.batter.y);
    /* v209: 2.1(=화면 252%) 은 홈플레이트만 남기고 외야·담장을 전부 잘라냈다.
       영상 검토 실측: 홈런 내내 카메라가 150% → 252% 로 **줌 인**한 뒤 138% 로만 돌아오고,
       타구는 배너가 끝날 무렵 화면 위쪽으로 빠져나가 **끝내 보이지 않았다.**
       홈런은 공이 담장을 넘는 것을 보여줘야 홈런으로 읽힌다. 클로즈업은 남기되 덜 조이고
       (1.6 = 192%), 유지 시간을 절반 이하로 줄여 타구가 뜨는 동안 빠지기 시작한다. */
    tweenCamera(camLegacy(1.6), bx, by-cvH*0.03, 260);
    // A급 이미지(홈런/만루홈런 등)는 줌인된 클로즈업 순간에 노출 (다음 타석과 겹침 방지)
    // v63: dur 2600 을 gameSpeed 로 나눈다. 이전엔 실시간 고정값이라 3배속(타석주기 ~1550ms)에서
    //   재생율 59%로 hold 구간(scale 1.0/alpha 1.0)에서 페이드 없이 끊긴 뒤 즉시 리셋 → "이펙트 미발화"로 보였다.
    //   하한 700ms 로 최저 배속에서도 과도하게 짧아지지 않게 한다.
    /* v266: v12 A급(홈런 · 만루 홈런 · 끝내기 · 사이클링 히트) — 같은 순간에 띄운다. 배치는 v12 규칙(점수판 아래 위쪽 띠)이라
       담장을 넘는 타구를 가리지 않는다(v212 의 cyFrac 0.20 과 같은 목적). */
    if(MAJOR_KEYS.has(event.special)){
      fxForSpecial(event.special, {event});
      event._fxDone=true;
    }
    await sleep(Math.max(180, 480/gameSpeed));       // v209: 1050 → 480. 타구가 뜨는 동안 빠지기 시작한다
    /* v209: 고정 화면 중심(cvW*0.5)으로 빠지면 '줌만 풀리고 아무것도 안 따라가는' 그림이 된다.
       다른 타구와 같은 camFollowBall 을 쓰되, 카메라 목표는 **담장 안쪽 지점**으로 잡는다
       (타구 자체의 ty 는 -30, 즉 그려지는 필드 밖이라 그대로 쓰면 화면이 엉뚱한 데로 간다). */
    const _camPt = clampToField(tx, ty, 8);
    camFollowBall(_camPt.x, _camPt.y, 900, '홈런');
  }
  if(!isHR && !gameSkipped) camFollowBall(tx, ty, 620, shotType);   // v59/v65: 타구 깊이에 비례해 줌아웃
  /* v198: 타구도 실제 속도로 난다. 홈런만은 연출(카메라 추적 슬로우)이 우선이라
     기존의 긴 체공시간을 유지한다. */
  /* v209: 홈런 포물선 높이. 170 → 135 → **100**.
     정점의 화면 상승분은 `z_peak × vS × camZoom` 이다. 실측(360×800, dsf3, cvH 1929):
       h=135 → 135 × 4.05 × 1.14 = **624 px** 인데 타구 지상궤적 위 여유는 **≈460 px** 뿐이라
       매 홈런마다 0.6초 넘게 화면 위로 벗어났다. (h=135 가 전 구간을 담는다던 앞선 기록은 틀렸다.)
     100 으로 낮추고, 아래 camFollowBall 의 홈런 전용 줌·중심 보정과 함께 쓴다. */
  /* v211: 1루타 60 → 26. 정점이 높으면 '잡을 수 있는 뜬공'으로 읽힌다(영상검토 ③).
     낮은 라이너/텍사스 안타로 보이게 낮춘다. */
  const h = shotType==='홈런'?100 : shotType==='3루타'?140 : shotType==='1루타'?26:110;
  const hitKind = shotType==='홈런'?'homer' : shotType==='3루타'?'deep' : shotType==='플라이볼'?'fly':'liner';
  // 타구 체공시간: 실제 타구 속도 기준. 홈런만 카메라 연출용 슬로우를 유지한다.
  /* v209: 2500 ms 는 클로즈업(구 1050 ms)이 끝난 뒤에야 시작돼, 카메라가 이미 좁아진 동안
     공이 천천히 화면 위로 빠졌다. 클로즈업을 480 ms 로 줄인 만큼 체공도 줄여
     **카메라가 넓어져 있는 동안** 담장을 넘게 한다. */
  const dur = (isHR && !gameSkipped) ? 1700 : hitFlightMs(tx,ty,hitKind);
  const ballJob = ballArc(tx,ty,dur,h,easeOut);
  /* v209: 안타 계열 중계도 **타구가 떨어지는 순간**에 띄운다.
     기존엔 msg 를 만들어 두고 주루 연출까지 전부 끝난 뒤 addComm 해서,
     주자가 이미 베이스에 선 뒤에야 "안타!" 가 찍혔다(영상 검토: 최대 9초 지연).
     낙구 전에 띄우면 결과를 미리 알려 버리므로, 정확히 낙구 프레임에 맞춘다. */
  ballJob.then(()=>{
    flushResultComm();
    /* v209: 담장을 넘은 공은 관중석으로 사라진다. 기존엔 animateHit 꼬리에서야 숨겨서,
       타자가 베이스를 도는 2.5초 내내 공이 담장 밖 허공에 멈춰 있었다(실측). */
    if(isHR && !gameSkipped && !inningSkip) SC.ball.vis=false;
  }).catch(()=>{});
  if(fid && shotType!=='홈런'){
    const c = clampToField(tx, ty+6, 28);
    runActor(SC.fielders[fid], c.x, c.y, {minMs:260});
    // 타구별 수비 동작 분화:
    //   3루타 = 항상 다이빙 시도(못 잡고 빠짐) / 2루타 = 35% 다이빙
    //   1루타 = 25% 슬라이딩 차단(f_slide, 미끄러지며 공을 막아 추가 진루 억제) / 그 외 일반 포구
    /* v211: 1루타에는 **포구 포즈를 미리 예약하지 않는다.** field/catch/charge 는 모두
       fielder.field.<dir> 한 원화로 매핑되므로, 도착 전에 틀면 그대로 '플라이 포구' 그림이 된다.
       1루타의 수비 동작은 위 1루타 분기가 **공이 땅에 구른 뒤** 재생한다. */
    const _deep = (shotType==='3루타') || (shotType==='2루타' && Math.random()<0.35);
    if(shotType!=='1루타') actAt(SC.fielders[fid], _deep ? 'dive' : 'field', _deep?520:380, dur-360);
    /* v212: 얕은 안타는 가장 가까운 내야수가 **닿지 않는 반응**을 한다(위 _nearIF 참조).
       6 m 안이면 몸을 던지고(lungeIntoDive 가 실제로 전진시킨다), 그보다 멀면 타구 쪽으로 뛴다.
       어느 쪽도 공을 잡지 않는다 — 공은 그대로 지나가 외야수가 처리한다. */
    if(shotType==='1루타' && _nearIF && SC.fielders[_nearIF]){
      const _fi = SC.fielders[_nearIF];
      faceActor(_fi, tx, ty);
      if(_nearIFm <= 6){ actAt(_fi, 'dive', 520, Math.max(0, dur-300)); }
      else {
        const _p = clampToField(_fi.x+(tx-_fi.x)*0.45, _fi.y+(ty-_fi.y)*0.45, ACTOR_CLAMP_MARGIN, ACTOR_DEG_INSET);
        runActor(_fi, _p.x, _p.y, {minMs:220});
      }
    }
    // ── 중계 플레이(f_relay): 장타 시 내야 컷오프맨이 중간에서 중계 동작 ──
    if(shotType==='2루타' || shotType==='3루타'){
      const cutId = (fid==='lf') ? 'ss' : (fid==='rf') ? '2b' : (Math.random()<0.5?'ss':'2b');
      const cut = SC.fielders[cutId];
      if(cut){
        /* v159 [수정] 중계 목표가 **항상 2루**로 고정돼 있었다.
           3루타인데도 2루 방향으로 중계했고, 주자가 홈으로 들어오는 상황에서도
           아무도 없는 2루로 송구해 마무리하는 것처럼 보였다.
           → 실제 야구처럼 **가장 앞선 주자가 향하는 베이스**를 목표로 잡는다.
             선행 주자가 홈으로 들어오면 홈, 아니면 타자의 최종 베이스. */
        const adv = shotType==='2루타' ? 2 : 3;
        let target = shotType==='2루타' ? 2 : 3;      // 기본: 타자의 도착 베이스
        try{
          const bs = (event && event.bases) || [];
          for(let i=2;i>=0;i--){                      // 3루→1루 순으로 선행 주자 확인
            if(bs[i]){ target = Math.min(4, (i+1) + adv); break; }
          }
        }catch(e){}
        const tp = (target >= 4) ? BASEPT.home : BASEPT[target];
        const cutX = (tx + tp.x)/2, cutY = (ty + tp.y)/2;
        const cc = clampToField(cutX, cutY, 24);
        /* v244 [검토 4차 — 같은 '뒷걸음' 계열 · v159 부터] 이동을 기다리지 않고 곧바로 목표 베이스를 보게 해, 중계 지점까지 그쪽을 본 채 뒷걸음쳤다
           (주자 없는 좌측 2루타 = 유격수가 2루를 보며 왼쪽 위로). 가는 동안은 가는 방향(moveActor), **도착한 뒤** 목표 베이스를 본다 —
           그 사이 중계 동작이 먼저 시작됐으면 그 동작도 같은 방향으로. 다른 이동이 이어받았으면 손대지 않는다. */
        runActor(cut, cc.x, cc.y, {minMs:240}).then(()=>{          // 컷오프 위치로 이동
          if(metresBetween(cut.x, cut.y, cc.x, cc.y) >= 0.5) return;
          const d = dirOf(tp.x-cut.x, tp.y-cut.y); if(d==null) return;
          cut._flip=false; cut.dir=d;                                // 목표 베이스를 보고 중계
          if(cut.act && cut.act.kind==='relay'){ cut.act.dir=d; cut.act.key=actClipKey(cut,'relay',d)||null; }
        }).catch(()=>{});
        actAt(cut, 'relay', 420, dur);                               // 중계 자세(f_relay)
      }
    }
  }

  if(isWild){
    // ── 악송구: 원래 안타로 1차 진루 → 송구 빠짐 → 백업 재송구 → 그 사이 한 베이스 더 ──
    const baseFinal = shotType==='1루타'?1 : shotType==='2루타'?2 : shotType==='3루타'?3 : 4;
    await Promise.all([ ballJob, animateBatterAdvance(baseFinal), animateRunnersAfterHit({bases:event.bases}, shotType) ]);
    // 타자 액터 먼저 숨김 → 그 다음 실제 주자 배치 (베이스 겹침/순간이동 방지)
    SC.batter.vis=false; SC.batter.act=null;
    stopTweens(SC.batter); {const _b=boxXY(); SC.batter.x=_b.x; SC.batter.y=_b.y;} SC.batter.dir=4; SC.batter.run=false;
    setRunnersToBases(event.basesAfterHitBase);   // 1차 진루 위치 확정
    /* 악송구 연출과 추가 진루를 병렬로 (주자는 송구가 빠지는 걸 보고 한 박자 뒤 추가 진루).
       ⚠ v212: 마지막 **회수 송구**는 주자보다 먼저 닿으면 안 된다 — 그 주자는 악송구 덕분에
       한 베이스 더 간 것이고 엔진은 세이프로 기록했다. 검출기 F21 이 2건 잡았다
       (2루 +516 ms, 3루 +416 ms). v211 의 장타 분기와 같은 해법: **주자를 먼저 기다린다.** */
    const _advJob = (async()=>{ await sleep(280);
      await advanceRunnersStep(event.basesAfterHitBase, event.basesAfterHit); })();
    await animateWildThrow(fid, _advJob, event);
    await _advJob;
    setRunnersToBases(event.basesAfterHit);        // 최종 위치 확정
    await sleep(200);
    SC.ball.vis=true;
    startBallHome();   // v204
    returnFielders(340);
    return;
  }

  const finalBase = type==='1루타'?1 : type==='2루타'?2 : type==='3루타'?3 : 4;
  const isXBH = (type==='2루타' || type==='3루타');
  if(isXBH && fid && !gameSkipped){
    // 장타: 외야 낙구 → 외야수 포구 → 컷오프 경유 내야 송구. 그 동안 주자/타자는 계속 주루.
    const seg = type==='3루타' ? 440 : 480;
    const runJob = Promise.all([ animateBatterAdvance(finalBase, seg), animateRunnersAfterHit(event, type, seg) ]);
    await ballJob;                                          // 타구 외야 낙구
    gameSfx('catch');
    playAct(SC.fielders[fid],'field',300);
    await sleep(Math.max(70, 150/gameSpeed));
    const cutoff = (fid==='lf') ? SC.fielders['ss'] : SC.fielders['2b'];   // 컷오프 중계
    /* v209: 외야수 이동(runActor)은 await 되지 않아 **포구 순간 아직 도착하지 않았을 수 있다.**
       그 상태에서 좌표를 대입하면 공이 낙구점에서 야수 손까지 한 프레임에 건너뛴다
       (실측 F12: 우중간 10.0 m / 16 ms = 화면 625 m/s). 짧게 이어 붙여 '굴러/튀어 들어감'으로 만든다.
       v207 이 throwFrom 에서 쓴 것과 같은 처리다. */
    {
      const _F=SC.fielders[fid];
      /* ⚠ v213 [QA / 검출기 F12]: v209 는 여기서 **고정 110 ms** 호를 쓰고 그 뒤에 좌표를 대입했다.
         ⓐ 고정 ms 는 거리가 멀수록 속도가 올라가는 단위 함정이다 — v211 이 두 번 밟은 그것이다.
         ⓑ 호가 도는 동안 외야수는 계속 달린다. 뒤따르는 좌표 대입이 그 차이만큼을
            **한 프레임에** 건너뛰었다(실측: 7.5 m / 18 ms = 화면 415 m/s, 도착점 cf 0.0 m).
         → 이음새는 travelMs 로 거리에 비례시키고, 마무리는 holdBall 에 맡긴다.
           holdBall 이 소유권을 잡으면 followHeldBall 이 한 걸음(1.6 m)씩만 따라간다. */
      SC.ball.vis=true;
      /* v228 [19차 '다이빙 포구' — 같은 결의 장타]: 2·3루타의 다이빙(못 잡고 빠지는 연출)은 바라보는 방향으로 미끄러져 공과 1.6~5.7 m 떨어져 끝났고,
         아래 이음새가 그 거리를 끌어 왔다(공이 혼자 날아와 꽂힘). 다이빙은 그대로 두고, **일어나 공까지 달려가 줍는다**(3 m 밖이면 — fetchBallIfLoose).
         그 뒤 남는 거리는 줍는 손 거리(≤ 3 m)뿐이라 아래 이음새는 '집어 드는 동작'만 잇는다. */
      if(!gameSkipped && !inningSkip) await fetchBallIfLoose(_F);
      if(metresBetween(SC.ball.x, SC.ball.y, _F.x, _F.y) > 1.5 && !gameSkipped && !inningSkip){
        await ballArc(_F.x, _F.y, travelMs(SC.ball.x, SC.ball.y, _F.x, _F.y, 14, 90), 2, null, true);
      }
      holdBall(_F);
    }
    await throwFrom(SC.fielders[fid], cutoff.x, cutoff.y, {actMs:340});   // 외야수 → 컷오프(외야 어깨)
    gameSfx('mitt');
    Try6.caught(cutoff); playAct(cutoff,'relay',280);
    await sleep(Math.max(60, 120/gameSpeed));
    /* ══ v211 [영상검토 ④] "루수가 공을 잡고 베이스에 있는데도 주자가 루 끝까지 달려 안타처리" ══
       [실측] 컷오프 송구(≈31 m/s)는 주자(≈6.8 m/s)보다 **항상** 먼저 닿는다 — 2루타 0.55~1.14초,
         3루타 1.28~2.09초. PLAY_TIME_SCALE 은 둘 다 똑같이 압축하므로 이 비는 절대 뒤집히지 않는다.
         게다가 3루수 정위치는 3루에서 2.4 m 라, 공이 그의 품에 꽂힌 채 주자가 들어오는 그림이 됐다.
         야구 문법으로는 명백한 아웃을 세이프로 부르는 화면이다.
       [고침] 순서를 바꾼다. 실제 야구의 컷오프맨도 주자가 안착할 것 같으면 **공을 들고 있다가**
         플레이가 끝난 뒤 내야로 돌린다. 도착 시간을 예측하지 않고 구조로 보장한다.
         마무리 송구는 v210 땅볼 규칙과 같은 '빠르게'(actMs 180 + 구속 상한) 를 쓴다(지시 ⑧). */
    /* v211: 커버는 **송구 직전이 아니라 미리** 간다. 실제 유격수/2루수는 타구가 뜬 순간
       베이스로 뛴다. 송구 직전에 보내면 7.8 m 를 달리는 동안 공이 먼저 닿아,
       검출기 F20 이 '빈 베이스에 떨어진 공'으로 잡는다(실측: 송구 도착 시 유격수 6.9 m 밖). */
    const tb = BASEPT[Math.min(3, finalBase)] || BASEPT[3];
    const cvX = coverBase(Math.min(3, finalBase), {exclude: (fid==='lf' ? 'ss' : '2b'), minMs:160});
    _fillKeep = fillKeepFor(event, type, cvX);              // v237: 주자가 밟을 베이스 둘레에는 채우기 박자가 공을 들이지 않는다(F21)
    await fillUntilRunners(runJob, cutoff);                 // v213: 기다리는 동안 손을 놀리지 않는다
    /* v214: 오버 송구 박자가 공의 주인을 바꿀 수 있다 — **쥔 사람**이 던진다.
       cutoff 로 고정하면 throwFrom 의 이음새가 공을 그에게 끌어다 놓는다. */
    const _fin = _fillHolder || cutoff;
    await throwFrom(_fin, cvX?cvX.x:tb.x, cvX?cvX.y:tb.y, {actK:0.45, mps:THROW_MPS_MAX});
    gameSfx('mitt');
    if(cvX){ playAct(cvX.actor, 'field', 200); holdBall(cvX.actor); }
  } else if(type==='1루타' && fid && !gameSkipped && !inningSkip){
    /* ══ v211 [영상검토 ③] "모션은 플라이아웃인데 잡은 채로 가만히 있다가 안타 처리" ══
       [원인] 1루타는 ⓐ 낙구점을 **야수 정위치 ±15 안**에 잡고(야수가 사실상 제자리에서 받는다),
         ⓑ 도착 360 ms 전에 'field' 포즈를 예약했다. 그런데 actClipKey 는 catch/field/charge 를
         **같은 원화**(fielder.field.<dir>)로 매핑한다 — 즉 플라이 포구와 글자 그대로 같은 그림이다.
         ⓒ 공이 떨어진 뒤 아무 일도 일어나지 않아, 야수는 '잡고 일어선' 마지막 셀에서 ~0.95초 정지.
         ⓓ 바로 그 프레임에 "안타!" 가 찍힌다. 잡는 걸 보여 주고 안타라고 말하는 화면이다.
       [고침] 실제 안타처럼 **공이 야수 앞/옆에 떨어져 더 굴러가고, 야수가 쫓아가 줍는다.**
         구르는 시간은 반드시 travelMs 로 잰다 — 상수 ms 는 구장 metric 에 따라 체감 속도가
         흔들리고, 그것이 사용자가 말한 "부자연스럽게 느림" 의 원인이 된다.
       [무비용] 타구 체공 0.47초 + 구름 ~0.25초 ≈ 0.71초 < 타자 주루 1.43초. 죽은 시간을 채운다. */
    const runJob = Promise.all([ animateBatterAdvance(finalBase), animateRunnersAfterHit(event,type) ]);
    await ballJob;
    const _F = SC.fielders[fid];
    const _r = beyondM(PLATE.x, PLATE.y, tx, ty, 7+Math.random()*6);   // 진행 방향으로 7~13 m 더
    await Promise.all([
      ballArc(_r.x, _r.y, travelMs(tx,ty,_r.x,_r.y, 11, 180), 0, easeOut, true),   // 낮게 구르다 죽는다
      runActor(_F, _r.x, _r.y, {minMs:200})                                   // 야수는 쫓아간다
    ]);
    /* v213: 좌표 **대입**은 순간이동이다(F12 실측: 좌익수 7.3 m / 한 프레임 = 화면 428 m/s).
       외야수의 목적지는 moveActor 에서 clampToField + clampToIdleView 로 당겨지므로,
       공이 구른 지점과 야수가 실제로 선 자리가 몇 m 어긋난다. holdBall 이 그 차이를 이어 붙인다. */
    holdBall(_F);
    gameSfx('catch'); playAct(_F,'field',300);        // 포즈는 **공이 땅에 있을 때** — 이제야 땅볼 포구다
    _fillKeep = fillKeepFor(event, type, null);       // v237: 위 장타 분기와 같다
    await fillUntilRunners(runJob, _F);               // v213
  } else {
    await Promise.all([ ballJob, animateBatterAdvance(finalBase), animateRunnersAfterHit(event,type) ]);
  }
  // v65: 홈런 종료 카메라 — 기존엔 tweenCamera(1)로 완전 줌아웃한 채 끝나 다음 타석에서 1.0→1.45로 튀었다.
  //   또한 그 뒤 camToIdle 을 더하면 1.15→1.0→1.45 이중 모션이 생긴다.
  //   추적 줌(1.15)에서 곧바로 기본 시점(1.45)으로 한 번에 복귀시켜 부드럽게 마무리한다.
  if(isHR && !gameSkipped) camToIdle(620);                         // 추적샷 → 기본 시점 직행
  else if(!gameSkipped) camToIdle(560);                            // v59: 안타 종료 → 기본 시점 복귀
  // 타자/주자 모두 도착 후 안타 직후(도루 전) 상태를 실제 주자로 확정.
  // 출루(또는 홈인)한 타자 액터를 먼저 숨긴다(타석으로 리셋). 그 다음 실제 주자를 배치해야
  // 1루에서 '타자 액터 + 실제 주자'가 한 프레임 겹치거나 순간이동하는 현상이 없다.
  SC.batter.vis=false; SC.batter.act=null;
  stopTweens(SC.batter); {const _b=boxXY(); SC.batter.x=_b.x; SC.batter.y=_b.y;} SC.batter.dir=4; SC.batter.run=false;
  // 임시 주자→실제 주자를 한 번에 전환해 깜빡임을 없애고,
  // 이어질 도루 애니메이션이 임시 주자 슬롯을 깨끗하게 쓰도록 한다.
  //   basesAfterHit(도루 전 상태)가 없으면 finalBases로라도 즉시 확정해야 공백이 없다.
  if(event.basesAfterHit) setRunnersToBases(event.basesAfterHit);
  else if(event.finalBases) setRunnersToBases(event.finalBases);
  /* v212: 주자를 세운 **직후** 코너 야수를 비켜 세운다(걸어서). 이 줄이 없으면
     1루 베이스 7.3 유닛 옆의 1루수와 주자가 한 덩어리로 겹쳐 다음 타석까지 남는다. */
  applyFielderRunnerShift(event.basesAfterHit || event.finalBases || [null,null,null]);
  if(type==='홈런'){ SC.ball.vis=false; }
  await sleep(isHR && !gameSkipped ? 600 : 220);   // 홈런 줌아웃 복귀 대기
  /* v209: `SC.ball.vis=true` 가 무조건이라, 위에서 숨긴 홈런 타구가 **담장 밖 낙구점에서 다시 켜졌다.**
     홈런은 startBallHome() 도 부르지 않으므로 _ballHomeJob 이 null 이고, 결국 타자가 베이스를
     도는 내내 공이 담장 밖에 떠 있었다. 아랫줄 두 개와 같은 조건을 건다. */
  if(type!=='홈런') SC.ball.vis=true;
  if(type!=='홈런') startBallHome();   // v204 (홈런은 관중석으로 넘어간 공)
  if(fid && type!=='홈런') returnFielders(320);
}

// ════════════ 도루 ════════════
function getTempRunner(name, baseIdx, spd, c9Runner){
  // tempRunners[0~2] 중 vis=false인 슬롯 반환, 없으면 0번 재사용
  const t = SC.tempRunners.find(r=>!r.vis) || SC.tempRunners[0];
  stopTweens(t);            // v52: 슬롯 재사용 시 이전 주루 트윈이 남아 새 위치를 덮어쓰는 것 차단
  const _p = occXY(baseIdx);
  t.x = _p.x; t.y = _p.y;
  t.name = name; c9BindRoster(t,c9Runner); t.vis = true; t.run = false; t.act = null;
  /* v212: **등급을 싣지 않으면 슬롯에 남아 있던 앞사람 등급으로 달린다.**
     tempRunners 는 3개뿐이고 안타 진루 연출이 매번 재사용하므로, 도루 주자는
     '그 슬롯을 마지막으로 쓴 안타 주자' 의 주력으로 달렸다 — 엔진은 정작 본인 spd 로
     성공/실패를 판정하는데 화면 속도는 남의 것이었다(v198 '등급이 화면에 보인다' 계약 위반).
     안타·진루 경로(animateRunnersAfterHit·advanceRunnersStep)는 이미 _stat 을 싣고 있었다. */
  t._stat = (typeof spd === 'number') ? spd : null;
  return t;
}
/* ══ v214: 도루 계열 연출은 '방금 투구가 포수 미트에 꽂혔다' 는 전제로 시작한다.
   그런데 v214 부터 플레이는 **투수 손**에서 끝나므로(지시 ④), 공 좌표를 그대로 대입하면
   마운드에서 홈까지 16.2 m 를 한 프레임에 건너뛴다(검출기 F12 실측: 화면 898 m/s).
   보이지 않게 한 뒤 옮긴다 — 보이지 않는 이동은 화면에 없다(v213 ⑤ 와 같은 처리). */
async function placeBallAtPlate(){
  /* ══ v237 [d98] 공을 가져가기 전에 **날고 있는 귀구가 끝나기를** 기다린다 ═══════════════════════
     [원인] 귀구(startBallHome)는 비차단이고, 투구(animatePackPitch) · 타석(playEvent) · 반이닝 경계는 awaitBallHome 으로 기다리는데
       도루 연출(handleSteal → playStealEvent → animateSteal · animateStealCaught)만 기다리지 않았다. 안타 · 실책 뒤 곧바로 도루가 나오면
       도루가 공을 숨긴(vis=false) 직후 귀구의 throwFrom 이 다시 보이게 하고(vis=true), 홈에 놓은 공을 다음 프레임에 귀구 호가 송구 경로로 되끌었다
       (강제 프로브 실측: 귀구 시작 → 도루의 공 가져가기 간격이 1.1초 고정인데 귀구는 최대 1.12초 · 여유 15 ms 까지 붙었고,
        귀구를 0.3초 늦추면 8번 중 4번 경합 — 홈 (274,332) → (300,258) 79 유닛). 삼진 연출의 57 유닛 튐(visual_qa [17])과 같은 종류 —
       그쪽은 옛 경기 고리(v235 _playGen 이 끊었다)가 같은 공을 쓴 것이었다.
     [고침] 귀구가 남아 있을 때만 기다린다 — 없으면 await 자체를 하지 않는다(빈 await 한 칸도 다른 흐름과의 순서를 바꾼다, v234). */
  if(_ballHomeJob && !gameSkipped && !inningSkip) await awaitBallHome();
  if(SC.ball.vis && !gameSkipped && !inningSkip){
    SC.ball.vis=false; await sleep(Math.max(30, 60/gameSpeed));
  }
  SC.ball._held=null; SC.ball._heldPx=null;
  SC.ball.x=PLATE.x; SC.ball.y=PLATE.y; SC.ball.z=0; SC.ball.vis=true;
}
async function animateSteal(fromBase, toBase, event, side){
  const name = (event && event.steal && event.steal.runner) ? event.steal.runner.name : "";
  if(fromBase>=1 && fromBase<=3 && SC.runners[fromBase-1]) SC.runners[fromBase-1].vis=false; // 실제→임시 인계
  const t = getTempRunner(name, fromBase,
    (event && event.steal && event.steal.runner) ? event.steal.runner.spd : null, event?.steal?.runner);   // v212: 본인 등급으로 달린다
  const dest = toBase>=4 ? BASEPT.home : occXY(toBase);
  // 포수 송구(늦게 도착) + 주자 슬라이딩(먼저 도착 → 세이프)
  await placeBallAtPlate();
  gameSfx('steal');
  /* v211: 도루 송구에 **받는 사람이 없었다.** 형제 연출인 animateStrikeThrowOut(2루 커버 배치)·
     animateStealCaught 는 둘 다 커버를 보내는데 이 함수만 빠져 있었다 — 도루 2루 성공은
     경기에서 가장 흔한 장면이라 사용자가 본 '아무도 없는 2루 송구' 대부분이 여기다. */
  const cv = coverBase(toBase>=4 ? 'home' : toBase);
  const thx = cv ? cv.x : dest.x, thy = cv ? cv.y : dest.y;
  // v198: 주자는 실제 주력으로 달려 슬라이딩으로 들어가고, 포수 송구는 포수 어깨 등급으로 날아간다.
  /* ══ v213 [QA / 검출기 F21] "송구가 주자보다 먼저 닿았는데 세이프" ═══════════════
     [실측] 300초 판정에서 2건 — 2루 633 ms, 3루 416 ms 먼저 공이 놓였다.
     [원인] 주자와 공이 **같은 순간** 출발한다. 주자는 1루→2루 27.4 m 를 설계 7 m/s 로,
       공은 홈→2루 38.8 m 를 설계 34 m/s 로 간다 — 공이 3배 이상 빨리 닿는다.
       실제 도루는 투구가 포수 미트에 꽂히는 동안 주자가 이미 40% 를 가 있고,
       포수는 거기서 포구·스텝·송구(팝타임)를 거친다. 그 팝타임이 통째로 빠져 있었다.
     [조치] 주자를 먼저 출발시키고, 팝타임만큼 뒤에 송구를 시작한다. 성공한 도루에서는
       공이 주자를 앞지르지 않는다. 실패 연출(animateStealCaught·animateStrikeThrowOut)은
       **그대로 둔다** — 그쪽은 송구가 먼저 닿는 것이 곧 아웃의 그림이다.
     ⚠ 거리를 고정 ms 로 옮기지 않는다 — 두 시간 모두 travelMs 로 잰다. */
  const _runMs = travelMs(t.x, t.y, dest.x, dest.y, runMps(actorStat(t)), 300);
  const _thrMs = travelMs(PLATE.x, PLATE.y, thx, thy,
                          throwMps(actorStat(SC.fielders.catcher), 'catcher'), 200);
  /* ⚠ v213: 여유를 뺄 것이 아니라 **더해야** 한다. -90 으로는 송구가 주자를
     405 ms 앞질러 F21(문턱 400)에 걸렸다 — slideIntoBase 의 슬라이드 구간과
     throwFrom 의 릴리스 대기가 추정과 어긋나기 때문이다.
     성공한 도루는 **주자가 먼저 닿는** 장면이므로 공이 뒤에 오도록 잡는다. */
  const _pop   = Math.max(0, _runMs - _thrMs + 120);
  const _slide = slideIntoBase(t, dest.x, dest.y);
  if(_pop > 0 && !gameSkipped && !inningSkip) await sleep(_pop);
  await Promise.all([ _slide,
                      throwFrom(SC.fielders.catcher, thx, thy, {actMs:300}) ]);
  gameSfx('steal_safe');
  /* v213 [#13]: 실패는 '도루 실패!' 가 뜨는데 성공은 화면에 아무 콜도 없었다. */
  floatText(dest.x, dest.y-26, '세이프!', '#9effa0', {side, event});
  flushResultComm();
  if(cv){ playAct(cv.actor, 'field', 240); holdBall(cv.actor); }
  SC.ball.vis=false;
  releaseBase(cv);            // 이 연출은 returnFielders 를 부르지 않는다 — 직접 돌려보낸다
  if(toBase>=4){ await scoreAtHome(t); }   // v165: 홈스틸 성공 득점 → 더그아웃 퇴장(즉시 소멸 금지)
  // 베이스 도루 성공 → 그대로 표시. updateBasesFromEvent가 실제 주자로 인계
}
// v165: '스트라이크아웃-스로우아웃' — 히트앤런 삼진 시 미리 뛴 1루 주자를
//   포수가 2루 송구로 잡는 연출. 기존엔 event.caughtStealing 이어도 아무 연출 없이
//   updateBasesFromEvent 에서 주자가 즉시 소멸했다.
async function animateStrikeThrowOut(event, side){
  const before=(event&&event.bases)||[null,null,null];
  const runner=before[0]; if(!runner) return;
  if(SC.runners[0]) SC.runners[0].vis=false;            // 실제 주자 → 임시 주자 인계
  const t=getTempRunner(runner.name||'', 1, runner.spd, runner);   // v212: 본인 등급으로 달린다
  const dest=occXY(2);
  const coverId=Math.random()<0.5?'2b':'ss';
  const cover=SC.fielders[coverId];
  await placeBallAtPlate();
  gameSfx('steal');
  if(cover) runActor(cover, dest.x+4, dest.y, {minMs:200});
  t.run=true;
  const slideIn=slideIntoBase(t, dest.x-9, dest.y+5);
  await throwFrom(SC.fielders.catcher, dest.x+4, dest.y, {actMs:320});   // 송구가 주자보다 먼저 도착
  gameSfx('mitt');
  if(cover){ playAct(cover,'catch',240); holdBall(cover); }
  await slideIn;
  await sleep(Math.max(100,180/gameSpeed));
  if(cover){ playAct(cover,'field',220); holdBall(cover); }   // 태그
  floatText(dest.x, dest.y-26, '도루 실패!', '#ff6b6b', {side, event});
  gameSfx('steal_out'); gameSfx('out');
  await blinkOutActor(t);
  t.vis=false; SC.ball.vis=false;
  if(cover) runActor(cover, FHOME[coverId].x, FHOME[coverId].y, {run:false, minMs:300});
}
async function animateStealCaught(fromBase, toBase, event, side){
  const name = (event && event.steal && event.steal.runner) ? event.steal.runner.name : "";
  if(fromBase>=1 && fromBase<=3 && SC.runners[fromBase-1]) SC.runners[fromBase-1].vis=false; // 실제→임시 인계
  const t = getTempRunner(name, fromBase,
    (event && event.steal && event.steal.runner) ? event.steal.runner.spd : null, event?.steal?.runner);   // v212
  const destNum = toBase>=4 ? 4 : toBase;
  const dest = destNum>=4 ? BASEPT.home : occXY(destNum);
  const origin = (fromBase>=1 && fromBase<=3) ? occXY(fromBase) : {x:t.x,y:t.y};
  // 베이스 커버 야수 (2루=2루수/유격수, 3루=3루수, 홈=포수)
  const coverId = destNum>=4 ? 'catcher' : destNum===2 ? (Math.random()<0.5?'2b':'ss') : destNum===3 ? '3b' : '1b';
  const cover = SC.fielders[coverId];
  // 1) 포수 송구 → 커버 야수가 베이스 입성하며 포구. 주자는 다음 베이스 근처까지 달림.
  await placeBallAtPlate();
  gameSfx('steal');
  if(cover && coverId!=='catcher') runActor(cover, dest.x+4, dest.y, {minMs:200});
  const approach = slideIntoBase(t, dest.x-10, dest.y+6);
  await throwFrom(SC.fielders.catcher, dest.x + (coverId==='catcher'?0:4), dest.y, {actMs:320});   // 포수 → 베이스 커버
  gameSfx('mitt');
  if(cover){ playAct(cover,'catch',240); holdBall(cover); }                       // 포구
  await approach;
  await sleep(Math.max(90, 150/gameSpeed));
  // 2) 견제/협살: 송구가 먼저 도착한 걸 보고 주자가 원래 베이스로 되돌아가려 한다.
  if(destNum<4){
    const backId = (fromBase>=1) ? (fromBase===1?'1b':fromBase===2?(Math.random()<0.5?'2b':'ss'):'3b') : null;
    const backCover = backId ? SC.fielders[backId] : null;
    t.act=null; t._slideT0=null;   // v244 [사용자 지시 36차 '1루로 복귀할 때 up left 방향으로 뒷걸음'] 남은 슬라이드 act 가 faceActor 를 막아 2루 쪽을 본 채 귀루했다 — 돌아가는 베이스를 보고 뛴다(먼지도 같이 끝)
    t.run=true;
    const retreat = runActor(t, origin.x+8, origin.y);           // 주자 귀루 시도
    // 커버 야수가 원베이스로 송구(협살)

    gameSfx('throw');
    if(backCover && backId!==coverId) runActor(backCover, origin.x+4, origin.y, {minMs:220});
    await throwFrom(cover, origin.x+4, origin.y, {actMs:300});  // 송구가 귀루 지점으로
    gameSfx('mitt');
    await retreat;
    if(backCover){ playAct(backCover,'catch',200); holdBall(backCover); }
    await sleep(Math.max(110, 180/gameSpeed));
    if(backCover){ playAct(backCover,'field',200); holdBall(backCover); }   // 태그
    await sleep(Math.max(110, 200/gameSpeed));
    addComm(`🏃 ${name} 협살에 걸렸다 — 귀루 실패!`, 'c-ou');
    gameSfx('steal_out'); gameSfx('out');
    floatText(origin.x, origin.y-26, '도루 실패!', '#ff6b6b', {side, event});
    await blinkOutActor(t);                                      // 아웃된 주자 점멸 표시
    t.vis=false; SC.ball.vis=false;                              // 협살 아웃
    if(backCover && backId!==coverId) runActor(backCover, FHOME[backId].x, FHOME[backId].y, {run:false, minMs:300});
    if(cover && coverId!=='catcher') runActor(cover, FHOME[coverId].x, FHOME[coverId].y, {run:false, minMs:300});
    return;
  }
  // 홈스틸 실패: 포수 블로킹(c_block) 후 그 자리 태그아웃
  if(cover && coverId==='catcher') playAct(cover,'block',380);
  else if(cover) playAct(cover,'field',220);
  await sleep(Math.max(120, 220/gameSpeed));
  gameSfx('steal_out'); gameSfx('out');
  floatText(dest.x, dest.y-26, '도루 실패!', '#ff6b6b', {side, event});
  await blinkOutActor(t);                                   // 아웃된 주자 점멸 표시
  t.vis=false; SC.ball.vis=false;
  if(cover && coverId!=='catcher') runActor(cover, FHOME[coverId].x, FHOME[coverId].y, {run:false, minMs:300});
}

// 고의사구: 타자가 1루로 걸어 나간다 (밀어내기 주자는 updateBasesFromEvent가 갱신)
async function animateWalk(event){
  SC.ball.vis=false; SC.ball.x=MOUND.x; SC.ball.y=MOUND.y; SC.ball.z=0;   // 볼넷/사구: 공 잔상 제거
  const before = event.bases || [null,null,null];
  // 볼넷/사구: 강제 진루 주자만 한 베이스 이동 (1루부터 연쇄). 실제 주자→임시 주자 인계로 겹침/유령 방지.
  let forced=[false,false,false];
  if(before[0]){ forced[0]=true; if(before[1]){ forced[1]=true; if(before[2]) forced[2]=true; } }
  let tmpIdx=0; const jobs=[];
  for(let i=0;i<3;i++){
    if(!before[i] || !forced[i]) continue;
    if(SC.runners[i]) SC.runners[i].vis=false;
    const actor=SC.tempRunners[tmpIdx++];
    const _sp=occXY(i+1);
    actor.x=_sp.x; actor.y=_sp.y;
    actor.name=before[i].name||""; c9BindRoster(actor,before[i]); actor.vis=true; actor.run=false; actor.act=null;
    actor._stat = (typeof before[i].spd==="number") ? before[i].spd : null;
    jobs.push((async()=>{
      // v212: 볼넷은 죽은 공이다. 밀려나는 주자는 걸어서 진루하고 슬라이딩하지 않는다.
      const fc=await walkPath(actor, i+1, i+2, null, false);
      if(fc>=4){ await scoreAtHome(actor); }   // v165: 밀어내기 홈인 → 더그아웃 퇴장(즉시 소멸 금지)
    })());
  }
  // 타자 → 1루(걸어서). occXY(1) 점유 좌표로 이동해 기존 1루 주자(2루로 진루 중)와 겹침 방지.
  SC.batter.run=true; SC.batter._atBat=false;
  jobs.push((async()=>{
    const _b1=occXY(1);
    /* v212: 볼넷은 **죽은 공**이다. 타자는 배트를 내려놓고 걸어 나간다 — 전력질주가 아니다.
       applyFielderRunnerShift 가 쓰는 '걸어서 이동' 관용구와 같은 설계 속도를 쓴다.
       화면 속도 3.4/0.30 ≈ 11 m/s 라 STAND_MAX_MPS(1.5)를 넘으므로 이동 모션은 그대로 재생된다. */
    /* v212: 죽은 공 구간이라는 표식 — 검증기가 이 구간을 '주루' 밴드(설계 5~10 m/s)로
       재면 볼넷 걸어나가기가 매번 하한 미달로 잡힌다. 리드오프(_lead)·타석 입장(_walkUp)을
       따로 뺀 것과 같은 이유다. */
    SC.batter._deadBall=true;
    await runActor(SC.batter, _b1.x, _b1.y, {mps:6.8, standing:true, minMs:160});   // v213: 2배(사용자 지시)
    SC.batter.run=false; SC.batter._deadBall=false;
  })());
  await Promise.all(jobs);
  // ★ 타자 숨김과 실제 주자 배치를 '같은 프레임'에서 처리 — 둘 사이에 await가 끼면
  //   1루가 잠깐 텅 비어 '루 앞에서 주자가 사라졌다 나타나는' 현상이 생긴다.
  SC.batter.vis=false; SC.batter.act=null;
  stopTweens(SC.batter); {const _b=boxXY(); SC.batter.x=_b.x; SC.batter.y=_b.y;} SC.batter.dir=4; SC.batter.run=false;
  if(event && (event.finalBases||event.basesAfterHit)){
    setRunnersToBases(event.finalBases||event.basesAfterHit);
    applyFielderRunnerShift(event.finalBases||event.basesAfterHit);   // v212: 1루수가 주자와 겹치지 않게
  }
}

// ════════════ 이벤트 플레이백 ════════════
// ── 홈인/퇴장 연출: 선수는 절대 그 자리에서 즉시 사라지지 않는다.
//    홈플레이트를 밟은 주자는 더그아웃(홈 뒤 우측) 쪽으로 몇 걸음 걸어나간 뒤 사라진다.
/* v210: 득점 주자는 **홈을 밟는 그 자리에서** 폭죽과 함께 사라진다.
   사용자 지시: "홈을 밟은 주자는 경기장 끝까지 달리지 말고 홈을 밟자마자 작은 폭죽효과와 함께
   그대로 사라질 것. 점수 카운트 표시는 주자가 홈을 밟음과 동시에 나올 것."
   ⚠ v165 의 '즉시 소멸 금지 → 더그아웃 보행' 결정을 **사용자 지시로 뒤집는다.**
     그 결정은 "갑자기 사라지는 게 어색하다" 였는데, 폭죽이 그 자리를 대신한다.
   ⚠ 이름을 바꿨다(exitToDugout → scoreAtHome). 더 이상 더그아웃으로 가지 않기 때문이다. */
const _scoredSaid = new Set();     // 같은 타석에서 같은 주자의 득점 멘트 중복 방지
let _pendingScoreFlash = null;     // 엔진이 넘긴 점수판 갱신 — 홈 접촉 순간에 터뜨린다
let _pendingScoreLeft  = null;     // v213 [#30]: 아직 홈을 밟지 않은 주자 수를 돌려주는 함수
/* ⚠ v213 [#30]: 예전 flushScoreFlash 는 한 번 부르고 참조를 **지웠다**.
     #30 이 '주자 한 명당 1점' 클로저로 바꾼 뒤로는 그 구조가 곧 결함이 된다 —
     2점 이상 나는 플레이에서 첫 주자만 점수판에 오르고, 나머지는 플레이 꼬리의
     안전망이 한꺼번에 처리하거나(결과가 과정보다 먼저) 아예 누락된다
     (scoreFlash 는 부분합을 **대입**하므로 한 번 덜 부르면 총점이 모자란 채 남는다).
   → 남은 주자가 있으면 참조를 유지한다. 남은 수가 0 이 되면 놓는다. */
function flushScoreFlash(){
  if(!_pendingScoreFlash) return;
  const f = _pendingScoreFlash;
  try{ f(); }catch(e){}
  let left = 0;
  try{ left = _pendingScoreLeft ? _pendingScoreLeft() : 0; }catch(e){ left = 0; }
  if(!(left > 0)){ _pendingScoreFlash = null; _pendingScoreLeft = null; }
}
/* 연출이 주자를 그리지 못한 경로를 위한 안전망 — 남은 몫을 전부 비운다. */
function drainScoreFlash(){
  for(let i=0; i<12 && _pendingScoreFlash; i++) flushScoreFlash();
  _pendingScoreFlash = null; _pendingScoreLeft = null;
}
let _creditedScorers = null;      // v212: 끝내기 무효 득점 주자 필터(null = 전원 인정)
async function scoreAtHome(actor){
  if(!actor) return;
  if(_creditedScorers && !_creditedScorers.has(actor.name || '')){
    stopTweens(actor); actor.run=false; actor.act=null; actor.vis=false;   // v212: 무효 득점
    return;
  }
  if(gameSkipped || inningSkip){ actor.vis=false; flushScoreFlash(); return; }
  stopTweens(actor);
  actor.run=false; actor.act=null;
  burstSparks(actor.x, actor.y-9);
  gameSfx('run_score');
  flushScoreFlash();                       // 점수판은 홈을 밟는 **같은 프레임**에
  const nm = actor.name || '';
  if(nm && !_scoredSaid.has(nm)){ _scoredSaid.add(nm); addComm(`🏃 ${nm} 홈인! 득점!`, 'c-sc'); }
  actor.vis=false;
}

// ── 아웃 연출: 아웃된 선수를 '느리게' 점멸시켜 누가 아웃됐는지 보여준 뒤 사라지게 한다.
//    (예전 오락실 게임에서 라이프를 잃은 캐릭터가 천천히 깜빡이며 사라지는 연출)
//    스킵 중에는 생략. 배속이 올라가도 최소 간격을 보장해 '빠른 점멸'이 되지 않게 한다.
async function blinkOutActor(actor, times){
  if(!actor || gameSkipped || inningSkip) return;
  const n = times || 2;                                 // 2회 점멸
  const d = Math.max(75, 130/Math.max(1,gameSpeed));    // 1배속 130ms (기존 260ms의 2배 속도)
  stopTweens(actor);          // v52: 점멸 중 잔여 트윈이 아웃된 선수를 계속 끌고 다니는 것 차단
  actor.act=null; actor.run=false;
  const wasVis = actor.vis;
  for(let i=0;i<n;i++){
    actor.vis=false; await sleep(d);
    actor.vis=true;  await sleep(d);
  }
  actor.vis=wasVis;
}

async function playEvent(event, offDeck, side, pitchChooser){
  /* v209: 앞 플레이의 포수 귀구를 여기서 회수한다.
     귀구는 비차단으로 던져 두었으므로 그 사이 아웃 점멸·중계 3줄·카메라 복귀가
     같이 흘렀다(= 죽은 시간이 겹침으로 흡수됨). 이 지점에서 마저 기다려야
     바로 아래 snapFieldersHome() 이 송구 중인 야수를 정위치로 잡아채지 않는다. */
  // v61: 타석 시작마다 야수 정위치 확정.
  //   setFieldDefense(→snapFieldersHome) 는 playHalfLive 안에서 반 이닝당 1회만 돈다.
  //   returnFielders 는 6곳 중 3곳이 미await 라 후속 moveActor 에 취소되면 복귀가 미완료로 남고,
  //   그대로 다음 타석까지 이어진다(실측: 1b/3b 가 베이스 커버 위치에 13.5 이탈한 채 유지).
  //   연출 결과에 의존하지 않고 타석 경계에서 확정한다.
  if(!gameSkipped && !inningSkip && typeof snapFieldersHome==='function'){
    snapFieldersHome({keepReturning:true});   // v234: 정위치로 걷는 외야수는 순간이동시키지 않는다(snapFieldersHome 위 주석)
    /* v209: snapFieldersHome 은 **모든 야수를 FHOME 으로 되돌린다** — 그 안에는
       04-engine.js 가 타석 직전에 걸어둔 applyFielderRunnerShift(주자 회피)도 포함된다.
       FHOME['1b'] 는 1루 베이스에서 7 유닛 거리라, 되돌리는 순간 1루수와 1루주자가
       사실상 같은 좌표에 포개진다(영상 검토: 주자·1루수가 12초 넘게 한 덩어리로 렌더링,
       이름표까지 겹쳐 판독 불가). 정위치 확정 직후 회피를 다시 적용한다. */
    if(event && event.bases && typeof applyFielderRunnerShift==='function'){
      applyFielderRunnerShift(event.bases, true);
    }
  }
  /* v200: 타석이 시작되면 **이전 플레이의 잔여 연출은 모두 끝난 상태**여야 한다.
     안 그러면 "결과가 난 지 한참인데 주자가 아직 달리는" 화면이 다음 타석까지 이어진다.
     · 주자 좌표 트윈을 끊고 실제 베이스 상태로 확정한다.
     · 카메라가 기본 시점을 벗어나 있으면 되돌린다(줌아웃 연출이 복귀를 빠뜨린 경우 대비). */
  if(!gameSkipped && !inningSkip){
    /* ⚠ v209 [중대] 리드오프 귀루는 **좌표 확정보다 먼저, 기다려서** 해야 한다.
       [왜] animatePackPitch 의 `if(holdAtPlate){…return;}` 조기 반환이 귀루보다 앞에 있어,
         **타석을 끝내는 투구(삼진·인플레이)에서는 리드가 그대로 남는다.**
         그 상태로 아래 setRunnersToBases 가 돌면 주자가 2.7 m 를 한 프레임에 되돌아간다
         (LEADOFF_FRAC 0.11 × 홈→1루 = 화면 (5.3,−4.8) 유닛). 순간이동이다.
       [왜 뒤에 두면 안 되나] setRunnersToBases 가 이미 베이스 좌표를 대입한 뒤라
         returnLeadRunners 의 `d < 1` 가드가 전부 걸려 **증명 가능한 무효 호출**이 된다.
       타구가 나온 경우엔 연출이 주자를 이미 옮겨 놨으므로 `d > 22` 가드가 건너뛴다. */
    /* v213 [#22]: 인플레이 결정구는 animatePackPitch 의 조기 반환(holdAtPlate) 때문에
       리드를 남긴 채 나온다. 그 상태로 이 귀루를 **평상시 속도로** 기다리면, 배트에 맞은
       공이 홈플레이트 위에 0.22초 멈춰 있는 동안 1루 주자가 몸을 돌려 되돌아 뛰는
       그림이 된다(타구 소리도 그만큼 늦는다).
       ⚠ 기다리는 것 자체를 없애면 안 된다 — 바로 아래 setRunnersToBases 가 좌표를 대입하므로,
         귀루가 끝나지 않은 채로 만나면 주자가 2.7 m 를 한 프레임에 되돌아간다(v209 가 고친 결함).
       → **기다리되 빠르게.** 타구가 나온 플레이에서만 귀루 속도를 올려 정지 구간을 줄인다. */
    const _inPlayEvt = !!(event && (event.outcome==='1루타' || event.outcome==='2루타'
      || event.outcome==='3루타' || event.outcome==='홈런' || event.outcome==='실책'
      || (event.outcome==='out' && event.outType!=='삼진')));
    /* ⚠ 속도를 올리면 motion_contract 의 lead-off 밴드(설계 2.5~6.0 m/s)를 벗어난다 —
       귀루는 '종종걸음' 으로 설계된 구간이고 그 수치가 계약이다. 속도는 그대로 두고
       **시간 하한만** 없앤다(리드는 2.7 m 라 거리로 약 0.19초면 끝난다). */
    await returnLeadRunners(_inPlayEvt ? {minMs:0} : null);
    SC.tempRunners.forEach(r=>{ stopTweens(r); r.run=false; r._moving=false; r._moveT=0; });
    SC.runners.forEach(r=>{ stopTweens(r); r.run=false; r._moving=false; r._moveT=0; });
    if(event && event.bases) setRunnersToBases(event.bases);
    if(Math.abs(camZoom-idleZoom())>0.02) camToIdle(320);
  }
  /* v209: 귀구 회수는 **주자 좌표를 확정한 뒤**에 기다린다.
     [왜] 위 블록의 setRunnersToBases 는 좌표 대입이다. 회수를 그 앞에 두면 대입이
       투구 직전으로 밀려, 검출기 F4(투구 시작 프레임에 주자가 아직 이동 중)에 걸린다
       — 실제로도 "공을 던지는데 주자가 아직 자리를 잡고 있는" 화면이 된다.
     좌표를 먼저 확정하고, 이어지는 귀구 대기가 그대로 정착 시간이 된다. */
  await awaitBallHome();
  // ── 스킵 중: 모든 연출·특수오버레이(홈런/풀카운트 등)·중계를 생략하고 최종 상태만 즉시 반영 ──
  //   pace/sleep이 즉시 반환되는 스킵 상황에서 animateHit/applySpecial이 매 타석 실행되면
  //   여러 타석의 연출이 한 프레임에 한꺼번에 쏟아지는 문제를 차단한다.
  if(gameSkipped || inningSkip){
    curFullCount=null; _fcShownThisAB=false;
    SC.batter.name=event.batter.name; c9BindRoster(SC.batter,event.batter);
    updateBasesFromEvent(event);
    const _reached=(event.outcome==='1루타'||event.outcome==='2루타'||event.outcome==='3루타'||event.outcome==='홈런'||event.outcome==='볼넷'||event.outcome==='실책');
    if(!_reached){ SC.batter.vis=false; SC.batter.act=null; SC.batter.run=false; }
    SC.ball.vis=false;
    return;
  }
  _scoredSaid.clear();
  _pendingScoreFlash = event._scoreFlash || null;   // v210: 홈 접촉 순간에 터뜨린다
  _pendingScoreLeft  = event._scoreFlashLeft || null;   // v213 [#30]: 남은 주자 수
  /* v212: 끝내기에서 엔진은 필요한 점수만 남기고 나머지를 무효화한다
     (04-engine playHalfLive: runsScored.slice(0, need)). 그런데 연출은 finalBases 를 보고
     주자를 전부 홈으로 보냈다 — 폭죽 두 번 + '홈인! 득점!' 두 줄인데 점수판은 1점만 올랐다.
     경기의 마지막 장면에서 '2명 득점 = 1점' 이 되는 셈이다.
     무효 주자는 **득점 연출 없이** 조용히 물러난다(경기는 이미 끝났다). */
  _creditedScorers = (event._walkoffVoided > 0 && Array.isArray(event.runsScored))
    ? new Set(event.runsScored.map(x => (x && x.name) || '')) : null;
  SC.batter.name=event.batter.name; c9BindRoster(SC.batter,event.batter);
  SC.batter._stat=(event.batter && typeof event.batter.spd==='number')?event.batter.spd:null;   // v198: 주력 등급
  stopTweens(SC.batter); {const _b=boxXY(); SC.batter.x=_b.x; SC.batter.y=_b.y;} SC.batter.dir=4; SC.batter.vis=true; SC.batter.run=false; SC.batter.sw=0; SC.batter.act=null; SC.batter._runner=false; SC.batter._atBat=true;
  /* ══ v211 [영상검토 ②] "삼진아웃 시 타자가 제자리에서 정지한 채로 살짝 밀리는 모션" ══
     [원인] 라이브 경로(04-engine playAtBatLive)는 타석 시작에 타자를 이미 세우고 **모든 투구를
       그린 뒤** 결과만 들고 여기로 온다. 그런데 이 줄이 무조건 돌아, 결과 연출이 시작되는
       프레임에 타자를 타석 밖 1.4~1.8 m 로 튕겨 놓고(stepIntoBox 의 WALKUP_FROM 오프셋)
       batter.anchor — **1프레임짜리 정지 자세** — 로 1.2초간 걸어 들어오게 했다.
     [왜 삼진에서만 보이나] 다른 결과는 타자가 곧 1루로 달려 moveActor 가 _walkUp 을 끄고
       주루 사이클로 넘긴다. 삼진은 타자가 움직이지 않는 유일한 결과라, 그 1.2초 미끄러짐이
       화면에 그대로 남는다. 속도(1.25 m/s)가 STAND_MAX_MPS(1.5) 아래라 검출기 F2 도 통과했다.
     [고침] 입장 연출은 **타석이 시작될 때** 하는 것이다. 이미 투구를 그린 경로에서는 돌리지 않는다.
       (04-engine.js 가 타석 시작 시 stepIntoBox 를 부른다 — 그쪽이 본래 자리다.)
     ⚠ `stepIntoBox();` 토큰은 verify_v198~v211 이 정적으로 요구한다. 줄을 지우지 말 것. */
  if(event._liveBuildup){ SC.batter._walkUp=false; SC.batter.dir=4; }
  else stepIntoBox();   // v198: 배트를 들고 타석으로 걸어 들어간다(투수 셋업과 병행)

  const isPlayer = side==='player';
  const defDeck = isPlayer ? G.battle.result.deck2 : G.battle.result.deck1;
  const pitcher = typeof defDeck.pitcher==='string' ? findCard(defDeck.pitcher) : defDeck.pitcher;

  // 홈스틸도 일반 도루와 동일하게 "안타로 주자가 진루한 뒤" 처리한다.
  // (안타 애니메이션 전에 처리하면 아직 비어있는 3루에서 주자가 나타나는 문제가 생김)
  // ── 공 하나에 카운트 하나 ──
  // _liveBuildup: playAtBatLive가 이미 한 구씩 카운트·투구를 라이브로 그렸음 → 누적부 건너뛰고 결과만 처리.
  // 고의사구(intentionalWalk)도 누적부 건너뜀 → 거르기 한 번에 투수가 여러 개 던지는 '연속투구' 방지.
  if(!event._liveBuildup && !event.intentionalWalk){
  const {finalB, finalS} = decideFinalCount(event);
  const {seq, isK, isWalk} = buildPitchSeq(event, finalB, finalS);
  event._finalB=finalB; event._finalS=finalS; event._pitchSeq=seq;
  event._pitchChooser=pitchChooser;
  event._pitcherName=pitcher.name;
  curFullCount=null;          // 이전 타석 풀카운트 잔여 정리(다음 타석 시작 시 재표시 방지)
  _fcShownThisAB=false;       // 새 타석 → 풀카운트 표시 플래그 리셋
  updateCount(0,0);
  await countBuildup(event);                       // 결정구 전 투구들 (공 하나 = 카운트 하나)
  // 결정구 한 구 (실제 결과로 이어지는 공) — 볼넷은 스윙 없음
  let _finalSel=null;
  if(pitchChooser && !gameSkipped && !inningSkip){ _finalSel = await pitchChooser(); }   // 결정구도 매 투구 선택
  // 결정구 코스도 투수 투구 이력에 누적(수동=유저 선택, 자동=결정구 코스).
  //   코스 정보가 없는 결정구(볼넷·삼진 등)도 '실제 던진 1구'이므로 카운트 일치를 위해 기록한다.
  if(event._logPitcherName){
    const fc = (_finalSel && _finalSel.course) || event.pitchCourse || '한가운데';
    const ft = (_finalSel && _finalSel.pitchType) || event.pitchName || '';
    if(!G._pitcherLog) G._pitcherLog = {};
    if(!G._pitcherLog[event._logPitcherName]) G._pitcherLog[event._logPitcherName] = [];
    G._pitcherLog[event._logPitcherName].push({course:fc, type:ft});
  }
  // v63: 벤치클리어링 사구는 슬로모션 투구(몸에 맞음 연출)로 대체. 그 외는 일반 결정구.
  if(event.mistake==='사구' && event._benchClear){ await animateHBPPitch(); }
  else await animatePitch(event.outcome!=='볼넷', event._finalPitchOpt,Try6.fair(event));   // v244(검토 bunt-1): 번트 수동 수비에서 고른 코스 · 구종의 궤적(없으면 종전과 같다)
  // 결정구 결과로 최종 카운트 확정 표시
  updateCount(finalB, finalS);
  // 결정구 투구의 볼/스트라이크 중계 (볼넷=마지막 4구째 볼, 삼진=마지막 3구째 스트라이크)
  if(!gameSkipped && !inningSkip){
    /* v202: 결정구도 타자 이름으로, 그리고 카운트를 되풀이하지 않는다
       (v201 이 라이브 경로에만 적용했던 규칙을 이 경로에도 맞춘다). */
    const _bn = (event.batter && event.batter.name) || '타자';
    if(isWalk){ floatText(PLATE.x, PLATE.y-30, '볼', '#22c55e'); addComm(`⚪ ${_bn} — 볼넷 출루!`, 'c-info'); }
    else if(isK){ floatText(PLATE.x, PLATE.y-30, '스트라이크', '#ffca3a'); addComm(`🟡 ${_bn} — 스트라이크!`, 'c-info'); }
  }
  if(finalB===3 && finalS===2 && !gameSkipped && !inningSkip) triggerFullCount({batter:event.batter, pitcher, userBats:side==='player'});   // 풀카운트 → 히어로 컷인
  }  // end !_liveBuildup
  if(event.intentionalWalk){ updateCount(0,0); if(!gameSkipped && !inningSkip){ addComm(`🚶 ${pitcher.name}, ${event.batter.name} 고의사구 — 1루로 거른다`, 'c-info'); await sleep(Math.max(180, 460/gameSpeed)); } }
  let msg, cls;
  let reacted=false;
  const respond=()=>{
    if(reacted)return;
    reacted=true;
    C9Cheer.result(side,event.outcome!=='out'||!!event.runsScored?.length);
  };
  const announce=(text,style)=>armResultComm(text,style,respond);
  if(event.outcome==='out'){
    if(event.outType==='번트'){ msg=`🏏 ${event.batter.name}, 희생번트! 주자를 진루시킨다`; announce(msg,'c-ou'); await animateGroundOut(event, side); }
    else if(event.outType==='번트실패'){ msg=`😣 ${event.batter.name}, 번트 실패!`; announce(msg,'c-ou'); await animateGroundOut(event, side); }
    else if(event.outType==='플라이볼'){
      // v68: 희생플라이(3루주자 태그업 득점) / 태그업 진루 반영
      if(event.sacFly) msg=`⚾ ${event.batter.name}, 희생플라이! 3루 주자 홈인`;
      else if(event.tagUp2) msg=`⚾ ${event.batter.name}, 외야 플라이 — 주자 태그업 진루`;
      else msg=`⚾ ${event.batter.name}, 외야 플라이로 처리!`;
      announce(msg, 'c-ou');   // v209: 포구 순간에 로그가 뜨도록 미리 장전
      await animateFlyOut(event, side);
    }   // 플로팅 텍스트는 연출 내부에서 포구 시점에 표시
    else if(event.outType==='내야땅볼'){
      if(event.triplePlay){ msg=`🔥 ${pitcher.name}, 삼중살!! 한 번에 3아웃, 이닝 종료!`; announce(msg,'c-ou'); await animateDoublePlay(event, side); }
      else if(event.doublePlay){ msg=`💥 ${pitcher.name}, 병살 처리! 주자와 타자 모두 아웃!`; announce(msg,'c-ou'); await animateDoublePlay(event, side); }
      else {
        // v68: 내야땅볼 타점(3루주자 홈인) / 포스 진루 반영
        if(event.rbiGroundout) msg=`⚾ ${event.batter.name} 내야 땅볼 — 3루 주자 홈인(타점)`;
        else msg=`⚾ ${pitcher.name}, ${event.batter.name}${josa(event.batter.name,'을','를')} 내야 땅볼로 처리!`;
        announce(msg, 'c-ou');   // v209: 1루 아웃 선언 순간에 로그
        // v68: '아웃!' 텍스트는 animateGroundOut 이 타자(1루 지점) 위에 이미 띄운다.
        //   여기서 BASEPT[1]에 또 띄우면 '타자 점멸 시 1회 + 사라진 뒤 1루에 또 1회'로
        //   아웃콜이 두 번 뜬다 → 중복 제거(연출 내부 표시만 사용).
        await animateGroundOut(event, side);
      }
    }
    else { msg=`🔥 ${pitcher.name}, ${event.batter.name}${josa(event.batter.name,'을','를')} 삼진 처리!`; respond(); await animateStrikeout(!!event._liveBuildup); floatText(PLATE.x, PLATE.y-40, '삼진 아웃!', '#ffca3a', {side, event});
      if(event.caughtStealing) await animateStrikeThrowOut(event, side); }   // v165: 히트앤런 삼진+도루자
    cls='c-ou';
  } else if(event.outcome==='볼넷'){
    msg=`🚶 ${event.batter.name}, ${event.mistake==='사구'?'몸에 맞는 공으로':event.mistake==='볼넷'?'볼넷으로':'고의사구로'} 출루`; cls='c-info';
    // v63: 벤치클리어링 사구 — 순서 재배치.
    //   (슬로모션 사구 투구는 위에서 이미 그림) → 몸에 맞음 직후 경고이펙트(정상속도) + 미니게임 → 그 다음 출루.
    if(event._benchClear){
      /* v215 [사용자 지시 ⑩]: '사구!' 가 **타자가 아니라 마운드 밑**에 떴다.
         실측 (274,302) — 투수 (274,294) 바로 아래이고 타자는 (259,336) 이다.
         볼·스트라이크·파울과 같은 일반 투구결과 앵커를 쓰고 있었는데, 사구는
         **누가 맞았는지**가 핵심이라 반대로 읽힌다. 맞은 타자 머리 위로 옮긴다. */
      { const _hb = SC.batter;
        floatText(_hb ? _hb.x : PLATE.x, (_hb ? _hb.y : PLATE.y) - 26, '사구!', '#ff8c8c'); }
      addComm(`💥 ${event.batter.name}, 몸에 맞는 공!`, 'c-err');
      if(SC.fielders.catcher) playAct(SC.fielders.catcher,'block',420);
      { const _g=_playGen; await benchClearFight(event); if(_g!==_playGen) return; }   // v266: v7 컷신 → 연타 대결 → 감정 모션. 판정 순간 benchClearFight 가 _bcWin 기록 · benchClearApply(사기) · 저장(_c9save)을 한 번 한다
      addComm(msg, cls);                           // '출루' 멘트
      await animateWalk(event);                    // ★ 미니게임 뒤에 주자 출루(복귀 연출 '1루 출루' 자막과 겹쳐 흐른다)
      // v266: playHalfLive 는 _bcApplied 면 사기 반영을 건너뛰고(스킵 중 사구만 자동 판정으로 반영), 패널이 결과를 보였으면(_bcShown) benchBanner 도 내지 않는다
    } else {
      await animateWalk(event);
    }
  } else if(event.outcome==='실책'){
    /* v211: 실책 종류가 셋으로 늘었다(muff/overthrow/weak). 연출과 멘트가 어긋나지 않게 맞춘다.
       'drop'/'fielding' 은 v210 이전 이벤트와의 호환용으로 남긴다. */
    msg = (event.errorType==='overthrow')
      ? `🚨 송구 실책!! 공이 1루를 넘어갔다 — ${event.batter.name}${josa(event.batter.name,'이','가')} 살아나갔다!`
      : (event.errorType==='weak')
      ? `🚨 약송구!! 원바운드 — ${event.batter.name}${josa(event.batter.name,'이','가')} 1루에서 살았다!`
      : (event.errorType==='fielding')
      ? `🚨 수비 실책!! ${event.batter.name}${josa(event.batter.name,'이','가')} 1루로!`
      : `🚨 잡았다 놓쳤다!! ${event.batter.name}${josa(event.batter.name,'이','가')} 살아나갔다!`;
    cls='c-err';
    announce(msg, cls);
    await animateError(event);
  } else if(event.outcome==='1루타'){
    msg=`🏏 ${event.batter.name}, 안타! 1루로!`;
    cls='c-sc'; announce(msg, cls); await animateHit('1루타', event.batter, event);
  } else if(event.outcome==='2루타'){
    msg=`💥 ${event.batter.name}, 2루타! 깊은 타구!`; cls='c-sc'; announce(msg, cls); await animateHit('2루타', event.batter, event);
  } else if(event.outcome==='3루타'){
    msg=`⚡ ${event.batter.name}, 3루타!! 외야를 가르는 타구!`; cls='c-sc'; announce(msg, cls); await animateHit('3루타', event.batter, event);
  } else if(event.outcome==='홈런'){
    msg=`🔥 ${event.batter.name}, 홈런!!! 담장을 넘어간다!`; cls='c-hr'; announce(msg, cls); await animateHit('홈런', event.batter, event);
  }

  // 악송구: outcome이 업그레이드되어 있으므로 errSongBase(원래 안타)로 멘트 표시
  if(event.errSong && event.errSongBase){
    msg = `🚨 ${event.batter.name} ${event.errSongBase} + 악송구! 한 베이스씩 더 진루!`;
    cls = 'c-err';
  }

  /* v209: 연출이 아웃 선언 시점에 이미 출력했으면(_resShown) 꼬리에서 다시 쓰지 않는다.
     악송구 업그레이드(errSong)처럼 msg 가 뒤에서 바뀌는 경우는 장전분을 버리고 새 멘트를 쓴다. */
  const _skipTailComm = _resShown && !event.errSong;
  respond();
  _resComm = null; _resShown = false;
  // v63: 벤치클리어링 사구는 위 분기에서 '출루' 멘트를 미니게임 뒤에 이미 출력했으므로 중복 방지.
  if(!_skipTailComm && !(event.outcome==='볼넷' && event._benchClear)) addComm(msg, cls);
  applyFloat(event, side);     // C급: 결과 위치 텍스트 (항상)
  if(!event._fxDone) applySpecial(event);   // A/B급: 홈런 이미지는 줌인 시 이미 발화했으면 건너뜀
  /* v210: 득점 멘트·점수판은 **주자가 홈을 밟는 순간** scoreAtHome() 이 이미 터뜨린다.
     여기 남은 것은 연출이 주자를 그리지 못한 경로(스킵·강제 상태 등)를 위한 **안전망**이다. */
  if(event.runsScored && event.runsScored.length){
    drainScoreFlash();                 // v213 [#30]: 남은 주자분까지 전부
    event._scoreFlash = null;
    for(const runner of event.runsScored){
      if(_scoredSaid.has(runner.name)) continue;
      _scoredSaid.add(runner.name);
      gameSfx('run_score'); addComm(`🏃 ${runner.name} 홈인! 득점!`, 'c-sc'); await sleep(200);
    }
  }
  await sleep(360);

  if(event.steal && event.steal.attempted){
    const r=event.steal.runner, fb=event.steal.fromBase, isHome=event.steal.isHomeSteal;
    if(event.steal.success){
      /* v213 [#13]: 결과를 **뛰기 전에** 찍어, 보는 사람은 답을 알고 경주를 본다.
         armResultComm 으로 장전해 두고 세이프가 확정되는 프레임에 flush 한다(안타와 같은 규칙). */
      if(isHome) armResultComm(`⚡ ${r.name} 홈스틸 성공!! 득점!`, 'c-sc');
      else armResultComm(`💨 ${r.name} ${fb+1}루 도루 성공!`, 'c-st');
      await animateSteal(fb, fb+1, event, side);
      if(event.stealRelayErr) addComm(`(중계 악송구가 도루 성공으로 이어졌다!)`,'c-err');
    } else {
      if(isHome) addComm(`✋ ${r.name} 홈스틸 시도 — 포수가 막았다!`, 'c-info');
      else addComm(`✋ ${r.name} 도루 시도 — 포수 어깨에 막혔다!`, 'c-info');
      await animateStealCaught(fb, fb+1, event, side);
    }
    C9Cheer.result(side,event.steal.success);
    await sleep(360);
  }

  updateBasesFromEvent(event);
  // 아웃된 타자(출루하지 못한 타자)는 타석에서 즉시 퇴장시킨다.
  //   안타·볼넷·실책 등 출루는 이미 주자로 인계되며 batter.vis=false 처리됨.
  //   아웃(삼진/범타/병살/플라이 등)은 여기서 명시적으로 숨겨, 다음 타석 시작 전에
  //   이전 타자가 화면에 남아있다가 새 타자 이름으로 바뀌는 현상을 막는다.
  const _reachedBase = (event.outcome==='1루타'||event.outcome==='2루타'||event.outcome==='3루타'||event.outcome==='홈런'||event.outcome==='볼넷'||event.outcome==='실책');
  if(!_reachedBase){
    // 아웃된 선수를 '느린 점멸'로 표시한 뒤 사라지게 한다(예전 오락실 라이프 손실 연출).
    //   순서: 아웃콜 → 아웃 선수 점멸·퇴장 → 새 선수 등장 → 전술창
    // v62: 연출 쪽(animateFlyOut)에서 이미 점멸했으면 건너뛴다.
    //   기존엔 플라이아웃이 '주루 지점에서 점멸 → 타석(홈)으로 좌표 복원 → 홈에서 재점멸'
    //   순으로 두 번 깜빡였다.
    if(!event._blinked) await blinkOutActor(SC.batter);
    SC.batter.vis=false; SC.batter.act=null; SC.batter.run=false;
  }
  /* v209: 귀구가 아직 날고 있으면 공을 지우지 않는다.
     비차단 전환(startBallHome) 이후엔 이 지점에서 송구가 진행 중일 수 있고,
     그때 vis=false 를 때리면 공이 허공에서 사라진다. */
  if(!_ballHomeJob) SC.ball.vis=false;   // 타석 종료 — 공 정리(다음 투구 시 animatePitch가 다시 표시)
  await sleep(280);
}

// ════════════ 초기화 ════════════
function initCanvas(){
  cv=document.getElementById('field-canvas');
  if(!cv) return;
  ctx=cv.getContext('2d');
  /* v237: 부팅에서 구장 7장을 받지 않는다(stadiumImg — 필요할 때). 공 · 연출 그림은 C9Load 큐로(4 · 5 'game' — 로비 뒤 · 실패하면 같은 Image 로 다시) */
  applyStadiumConfig((G.player && G.player.stadium) || 'empty');
  const _q = (src, prio, done) => { if(typeof C9Load === 'undefined'){ const im = new Image(); im.onload = () => done(im); im.src = src; return im; } const e = C9Load.entry(src, prio, false, 'game'); e.im.addEventListener('load', () => done(e.im)); return e.im; };
  if(!BALL_IMG){
    BALL_IMG=_q('assets/game-ball.png', 4, ()=>{ BALL_IMG_OK=true; });
  }
  /* v266: 옛 A급 그림(fx-*.webp 7장 · 2.4 MB)은 더 받지 않는다. 판정 연출 글꼴(CallupDisplay)을 미리 받아 두고,
     늦게 도착하면 대체 글꼴로 구운 A급 글자를 버린다(C9Major.reset) — 대전 준비 연출을 건너뛰는 재개 진입에서도 첫 판정이 제 글꼴로 뜬다. */
  try{ if(document.fonts && document.fonts.load) document.fonts.load('400 144px CallupDisplay', '홈런역전더블트리플풀카운트만루끝내기사이클링히트사구동점삼자범퇴도루저지!').then(()=>{ if(window.C9Major) C9Major.reset(); }, ()=>{}); }catch(e){}
  bakeSprites();
  resetFieldVisual();
  bindZoomGestures(); updateZoomUI();
  // 모바일 주소창 표시/숨김으로 보이는 높이가 바뀌면 캔버스/카메라를 다시 맞춘다(상하 여백 방지).
  if(!window._vvBound && window.visualViewport){
    window._vvBound=true;
    const _re=()=>{ try{ layoutGame(); syncSize(); }catch(e){ /* 리사이즈 중 경기 화면이 없으면 무시 */ } };
    window.visualViewport.addEventListener('resize', _re);
    window.addEventListener('orientationchange', ()=>setTimeout(_re,120));
  }
  if(!_loopOn){ _loopOn=true; requestAnimationFrame(loop); }
}

/* v201: 같은 프레임에 몰려 들어오는 중계 문구를 한 줄씩 흘려 보낸다.
   [왜] 한 장면에서 2~3줄이 동시에 들어오는 구간이 있다(실측: 0.3초에 4줄).
     ┌ 🟡 스트라이크 (3-2)
     ├ 🎯 몸쪽 커브
     ├ 💨 한가운데 노림이 빗나갔다
     └ 🔥 삼진 처리!
     다 같은 시점에 append 되면 결정적인 문구가 스크롤로 밀려 읽을 수 없다.
   [계약] 순서는 그대로 유지한다. 터울이 있는 단발 문구는 **즉시** 붙인다(기존 동작).
     직전 줄과 COMM_BURST_MS 안에 붙는 줄만 큐에 태워 COMM_GAP_MS 간격으로 내보낸다.
     스킵/이닝 스킵이거나 큐가 길어지면 즉시 전부 비운다(연출이 밀리지 않게). */
const COMM_BURST_MS = 70;    // 이 시간 안에 연달아 오면 '버스트'로 본다
const COMM_GAP_MS   = 110;   // 버스트를 흘려 보내는 간격
const COMM_MAX_Q    = 6;     // 큐가 이보다 길어지면 즉시 전부 출력
let _commQ = [], _commLast = 0, _commTimer = 0;
function _commAppend(text, cls){
  const comm = $('commentary');
  if(!comm) return;
  const div = document.createElement('div');
  div.className = 'cl ' + (cls || '');
  div.textContent = text;
  comm.appendChild(div);
  comm.scrollTop = comm.scrollHeight;
  _commLast = performance.now();
}
function _commFlush(){
  if(_commTimer){ clearTimeout(_commTimer); _commTimer = 0; }
  while(_commQ.length) { const it = _commQ.shift(); _commAppend(it[0], it[1]); }
}
function _commDrain(){
  _commTimer = 0;
  if(!_commQ.length) return;
  const it = _commQ.shift();
  _commAppend(it[0], it[1]);
  if(_commQ.length) _commTimer = setTimeout(_commDrain, COMM_GAP_MS/Math.max(1,gameSpeed));
}
function addComm(text, cls){
  if(gameSkipped || inningSkip){ _commFlush(); _commAppend(text, cls); return; }
  const now = performance.now();
  if(!_commQ.length && (now - _commLast) > COMM_BURST_MS){ _commAppend(text, cls); return; }
  _commQ.push([text, cls]);
  if(_commQ.length > COMM_MAX_Q){ _commFlush(); return; }
  if(!_commTimer) _commTimer = setTimeout(_commDrain, COMM_GAP_MS/Math.max(1,gameSpeed));
}

// ════════════════════════════════ 경기 화면 레이아웃 / 드래그 ════════════════════════════════
// field-w(경기장) 높이를 가변으로: 기본은 크게(상하 바깥 풍경 노출),
// 핸들을 위로 끌면 경기장이 작아지고 중계 영역이 커진다.
let fieldUserSized = false;
/* ⚠ v185: 필드/중계 높이 계산은 **layoutGameColumn()**(04-engine.js) 하나로 합쳤다.
   예전엔 fieldBounds / layoutGame / fBounds 가 각자 계산해 서로 어긋났고,
   전술창 잘림이 세 번 재발했다(TECH_DEBT P1-2 → 해소).
   여기 남은 것은 '진입/리사이즈 시 호출'과 '핸들 드래그' 뿐이다. */
/* v188: **외야 펜스가 모두 보이는 한계 높이**(CSS).
   필드 박스가 이보다 커지면 폭 맞춤 스케일에서 세로 여유가 남아
   펜스 너머(관중석·전광판)까지 화면에 들어온다 — 사용자가 '너무 축소돼 보인다'고 지적한 상태.
   폭 맞춤 스케일에서 '펜스~포수 + 여유'가 차지하는 세로 길이를 그대로 돌려준다. */
function fenceFitFieldH(){
  const fwEl = document.querySelector('#s-game .field-w');
  if(!fwEl) return 0;
  const cssW = fwEl.getBoundingClientRect().width;
  if(!cssW) return 0;
  const dpr = Math.min(Math.max(window.devicePixelRatio||1, 2), 3);
  const bw = Math.round(cssW * dpr);
  const ratio = (cssW < 620) ? 0.88 : 0.82;
  const scaleW = ratio * bw / BG_FIELD_W;
  /* ⚠ v189: 1.62 는 과소평가였다. 실측 결과 이 상한(498px)이 '패널+3줄' 규칙으로 산출한
     필드 높이(685px)를 잘라내, 중계창이 과다해지고(434 vs 기대 245) 스케일이 작아져
     타자/투수 줌인이 풀렸다.
     ⚠ BG_PLAYER_TOP/BOT 은 '선수 배치 범위'이지 '펜스~관중석 경계'가 아니다.
       펜스 바깥 여백까지 포함하려면 배치 범위의 2.3배 정도가 실제 경계에 해당한다.
       (BG_H 대비로도 검증: 배치 455 × 2.3 ≈ 1046 ≒ BG_H 1000 수준) */
  const span = (BG_PLAYER_BOT - BG_PLAYER_TOP) * 2.3;   // 펜스~관중석 경계 + 여유
  return Math.round((span * scaleW) / dpr);
}

/* v190: **외야 펜스가 모두 보이려면 필드가 최소 얼마여야 하는가**(CSS).
   [배경] 사용자가 중계창을 끝까지 올리면 필드가 219~280px 까지 줄었다.
     그런데 카메라 여백(HUD 112px 등)은 **절대값**이라, 짧은 캔버스에서는 그 비중이 커져
     선수·펜스가 들어갈 세로가 남지 않는다 → 경기장 위가 잘린다(사용자 보고).
   [정의] 폭 맞춤 스케일에서 '선수 배치 범위'가 차지하는 세로 + 상하 여백.
     이보다 짧아지면 반드시 무언가 잘린다. 그래서 **드래그 상한(= 중계 최대)** 이 된다.
   ⚠ fenceFitFieldH() 와 짝이다. 저건 '더 키우면 펜스 너머가 보인다'는 상한,
     이건 '더 줄이면 펜스가 안 들어온다'는 하한. */
function fenceMinFieldH(){
  const fwEl = document.querySelector('#s-game .field-w');
  if(!fwEl) return 0;
  const cssW = fwEl.getBoundingClientRect().width;
  if(!cssW) return 0;
  const dpr = Math.min(Math.max(window.devicePixelRatio||1, 2), 3);
  const bw = Math.round(cssW * dpr);
  const ratio = (cssW < 620) ? 0.88 : 0.82;
  const scaleW = ratio * bw / BG_FIELD_W;
  const spanDev = (BG_PLAYER_BOT - BG_PLAYER_TOP) * scaleW;   // 선수 범위 세로(버퍼)
  // 카메라가 쓰는 상하 여백과 같은 식(라벨·HUD·배속 바)
  let sbDev = 0;
  try{
    const ovs = visibleTopOverlays();
    ovs.forEach(o=>{ const b = o.bottomCss * dpr; if(b > sbDev) sbDev = b; });
  }catch(e){}
  const labelDev = Math.ceil(42 * dpr);
  const gc = document.querySelector('#s-game .gctrl');
  const gcDev = gc ? Math.ceil(gc.getBoundingClientRect().height * dpr) : 0;
  const mTop = sbDev + labelDev + 18;
  const mBot = gcDev + Math.ceil(16*dpr) + 40;
  return Math.round((spanDev + mTop + mBot) / dpr);
}

function fieldBounds(){
  const sg = document.getElementById('s-game');
  const gh = (sg && sg.getBoundingClientRect().height) || window.innerHeight;
  return { MIN: Math.round(gh*0.30), MAX: Math.round(gh*0.85) };
}
function layoutGame(){
  if(typeof layoutGameColumn === 'function') layoutGameColumn();
}
window.addEventListener('resize', ()=>{
  if($('s-game') && $('s-game').classList.contains('on')) layoutGame();
});
(function setupFieldResize(){
  const handle = $('cw-handle');
  const cwWrap = $('cw-wrap');
  if(!handle || !cwWrap) return;
  let startY=0, startWrapH=0, dragging=false;
  const getY = e => (e.touches && e.touches[0]) ? e.touches[0].clientY : e.clientY;
  function onDown(e){
    e.preventDefault(); e.stopPropagation();
    dragging=true; startY=getY(e);
    startWrapH = cwWrap.getBoundingClientRect().height;
    document.body.style.userSelect='none';
  }
  function onMove(e){
    if(!dragging) return;
    e.preventDefault();
    /* 핸들을 위로 끌면(Y 감소) **중계가 커지고** 필드가 줄어든다.
       상·하한은 layoutGameColumn 이 잡으므로 여기서는 목표값만 넘긴다. */
    const want = startWrapH + (startY - getY(e));
    if(typeof cwSetUserHeight === 'function') cwSetUserHeight(want);
  }
  function onUp(){
    if(!dragging) return;
    dragging=false;
    document.body.style.userSelect='';
  }
  handle.addEventListener('mousedown', onDown);
  handle.addEventListener('touchstart', onDown, {passive:false});
  handle.addEventListener('pointerdown', onDown);
  window.addEventListener('mousemove', onMove);
  window.addEventListener('touchmove', onMove, {passive:false});
  window.addEventListener('pointermove', onMove);
  window.addEventListener('mouseup', onUp);
  window.addEventListener('touchend', onUp);
  window.addEventListener('pointerup', onUp);
  window.addEventListener('pointercancel', onUp);
})();

