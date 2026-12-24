/* ══ v266 A급 판정 연출 — v12 확정본(1안 스타디움 보드 · 2안 골든 윙 · 3안 히어로 컷인) ══════════════════════
   [지시] "A·B·C급 이벤트 연출 … 최종 확정되었으므로 실제 인게임에 통합할 것" · "디자인, 애니메이션, 기기별 크기 및 재생시간 모두 v12 기준"
   원본: work/mg/pace/art.js(MajorFX) · work/mg/size/stadium.js · work/mg/major/icons.js(메달) · work/mg/pace/projection.js(배치).
   그림 코드는 원본 그대로 옮겼다. 바꾼 곳은 아래 생성기 주석 ①~⑤뿐이다.
     ① 시안의 고정 점수(games) → 이 플레이의 실제 점수(공격팀 직전 → 직후 · 상대 점수). 왼쪽 = 공격팀, 색은 팀 색(우리 하늘색 · 상대 빨강)
     ② 두 자리 점수 — 원본 7세그먼트 표는 0~9 뿐이라, 같은 칸 안에 두 숫자를 0.6배 폭으로 나란히 그린다
     ③ 시안의 고정 얼굴 → 이 플레이 선수의 실제 포트레이트(PORTRAITS · 유저캐는 ucPortraitSrc). 없으면 원본 기본 얼굴.
        카드 포트레이트(224px)는 시안 그대로 그리고, 큰 원화(유저캐 1122×1402 상반신)는 늘이지 않고 같은 구도로 잘라 그린다(faceImg)
     ④ 글꼴 'Slug' → 게임 표시 글꼴 CallupDisplay(같은 BlackHanSans 파일)
     ⑤ 글자 캐시를 비우는 출구(글꼴이 늦게 도착하면 다시 굽는다)
   상태는 06-render 의 curFx(풀카운트 외 7종) · curFullCount(풀카운트)에 둔다 — 스킵 · 새 타석 · 중단의 기존 초기화가 그대로 지운다.
   그리기는 메인 루프(drawFx · drawFullCount)에서만 한다 — 따로 도는 타이머 · rAF 가 없다. */
window.C9Major = (() => {
// ── work/mg/field.js 앞부분(원본 그대로) ──
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const smooth=x=>clamp(x)**2*(3-2*clamp(x));
const ease=x=>1-(1-clamp(x))**3;
const rnd=n=>{const v=Math.sin(91.783*n+23.31)*47111.7;return v-Math.floor(v)};
// ── work/mg/pace/scene.js ──
const relayStart=.56;
const FONT='CallupDisplay, "Noto Sans KR", sans-serif', FONT144='144px '+FONT;
// 그리는 순간의 실제 경기 값(frame 이 MajorFX.draw 직전에 채운다)
let L={before:0,after:1,opp:0,batTint:'#5eeaff',oppTint:'#ff6858',face:null,faceId:'',smooth:false,tall:''};
/* 히어로 컷인 얼굴(③) — 카드 포트레이트(190×224 안팎)는 시안 그대로 칸에 맞춰 그린다.
   유저캐 원화(1122×1402)는 상반신 구도라 머리가 작고 낮다 — 칸에 그대로 넣으면 가로로 약 11% 늘어나고 얼굴이 띠 아래로 내려간다.
   원화마다 두 눈 가운데 · 머리 높이(원화 비율)를 적어 두고, 카드 포트레이트 구도(머리 = 칸 높이의 62% · 눈 = 칸의 60%, 46%)로
   칸과 같은 비율의 영역을 잘라 낸다 — 가로 · 세로 같은 배율이라 찌그러지지 않는다. 표에 없는 큰 원화는 상반신 기본값.
   원화 구분(L.tall)은 카드에서 정한다('uc-' + ucRole — ucPortraitSrc 와 같은 규칙). 합본은 주소가 data: 로 바뀌어 파일 이름을 볼 수 없다. */
const TALL_FRAME={'uc-batter':{x:.695,y:.524,head:.378},'uc-pitcher':{x:.588,y:.346,head:.414}};
let FACE_LAST=null;   // 마지막으로 그린 얼굴의 원본 영역 · 칸(검사기용 — 큰 원화가 찌그러지지 않았는지)
function faceImg(c,im,x,y,w,h){
  const sw=im.naturalWidth||im.width, sh=im.naturalHeight||im.height;
  if(!(sh>300)){ c.drawImage(im,x,y,w,h); FACE_LAST={v12:true,sw,sh,sx:0,sy:0,cw:sw,ch:sh,w,h}; return; }
  const name=L.tall||'';
  const f=TALL_FRAME[name]||{x:.6,y:.4,head:.4};
  let ch=f.head*sh/.62, cw=ch*w/h;
  const k=Math.min(1,sw/cw,sh/ch); cw*=k; ch*=k;
  const sx=Math.max(0,Math.min(sw-cw,f.x*sw-.6*cw)), sy=Math.max(0,Math.min(sh-ch,f.y*sh-.46*ch));
  c.drawImage(im,sx,sy,cw,ch,x,y,w,h);
  FACE_LAST={v12:false,name,sw,sh,sx:+sx.toFixed(1),sy:+sy.toFixed(1),cw:+cw.toFixed(1),ch:+ch.toFixed(1),w,h};
}

// ── work/mg/major/icons.js (원본 그대로) ──
// Native 64 × 48 pixel art. The badge animation owns the transform and opacity.
function drawMedal(c,key,s=0){
  const frame=((Math.floor(s*12)%8)+8)%8;
  const cache=drawMedal.tiles||(drawMedal.tiles=new Map());
  const id=key+':'+frame;
  if(!cache.has(id))cache.set(id,makeMedalTile(key,frame));
  c.save();
  c.imageSmoothingEnabled=false;
  c.drawImage(cache.get(id),-32,-24);
  c.restore();
}

function makeMedalTile(key,f){
  const canvas=()=>{const a=document.createElement('canvas');a.width=64;a.height=48;return a};
  const layer=canvas(), out=canvas(), g=layer.getContext('2d'), t=out.getContext('2d');
  const ink='#06142e',navy='#122651',blue='#2958a3',cyan='#13cffd',sky='#9ef7ff',white='#ffffff';
  const cream='#fffbad',gold='#ffda22',amber='#ff9c0f',bronze='#b04513',wine='#6d1532';
  const scarlet='#c51430',red='#ff3731',fire='#ff6a11',orange='#ffae09';
  const R=(col,x,y,w=1,h=1)=>{g.fillStyle=col;g.fillRect(Math.round(x),Math.round(y),w,h)};
  const D=(col,x,y,r)=>{
    for(let i=-r;i<=r;i++){
      const n=Math.floor(Math.sqrt((r+.27)**2-i*i));
      R(col,x-n,y+i,1+2*n);
    }
  };
  // Scan conversion keeps every edge on the same grid, even with a fractional UI scale.
  const P=(col,...p)=>{
    let min=48,max=0;
    for(let i=1;i<p.length;i+=2){min=Math.min(min,p[i]);max=Math.max(max,p[i])}
    for(let y=min;y<max;y++){
      const xs=[];
      for(let i=0,j=p.length-2;i<p.length;j=i,i+=2){
        const a=p[j+1],b=p[i+1];
        if((a<=y)!==(b<=y))xs.push(Math.round(p[j]+(y+.5-a)*(p[i]-p[j])/(b-a)));
      }
      xs.sort((a,b)=>a-b);
      for(let i=0;i<xs.length;i+=2)R(col,xs[i],y,xs[i+1]-xs[i],1);
    }
  };
  const L=(col,n,...a)=>{
    for(let i=2;i<a.length;i+=2){
      const x=a[i-2],y=a[i-1],dx=a[i]-x,dy=a[i+1]-y,m=Math.max(Math.abs(dx),Math.abs(dy),1);
      for(let j=0;j<=m;j++)R(col,x+j*dx/m-Math.floor(n/2),y+j*dy/m-Math.floor(n/2),n,n);
    }
  };
  const gleam=(x,y,offset=0,color=cream)=>{
    const r=[0,1,2,3,4,3,2,1][(f+offset)%8];
    if(!r)return;
    R(color,x-r,y,2*r+1);R(color,x,y-r,1,r*2+1);
    if(r>2)R(color,x-1,y-1,3,3);
    R(white,x-1,y,3);R(white,x,y-1,1,3);
  };
  function ball(x,y,r,tilt=0){
    D(ink,x,y,r+2);D('#458ad5',x,y,r);
    D('#99d0f3',x-1,y-1,r-1);D('#d8edff',x-1,y-2,r-2);D(white,x-2,y-3,r-4);
    const C=Math.cos(tilt),S=Math.sin(tilt);
    for(const d of [-1,1]){
      const point=(v,w=0,l=0)=>{
        const u=d*(r*(.39+.73*v*v)+w),h=v*r+l;
        return [x+u*C-h*S,y+u*S+h*C];
      };
      const marks=2;
      for(let i=-marks;i<=marks;i++){
        const v=i*.66/marks;
        const shade=v>.22?scarlet:red;
        L(shade,1,...point(v,-2,1),...point(v,2,-1));
        L(shade,1,...point(v,-1,1),...point(v,1,0));
        if(i<marks)L(shade,1,...point(v),...point(v+.66/marks));
      }
    }
    R(white,x-2,y-r+1,4);R(white,x-r+1,y-1,1,3);
  }
  function gem(x,y,r,c1,c2,c3){
    const cut=(col,n)=>P(col,x-n,y,x,y-n,x+n,y,x,y+n);
    cut(bronze,r+2);cut(cream,r+1);cut(c2,r);
    P(c1,x-r,y,x,y-r,x,y);P(c3,x-r,y,x,y+r,x+r,y);
    R(white,x-2,y-2,2,2);R(c1,x-1,y,2,2);
  }
  function home(){
    const u=[0,2,1,0,-2,-1,0,1][f],v=[0,-1,-2,0,2,1,-1,0][f];
    P(scarlet,5,19,15,24,9,8+u,24,17,24,9,30,13,32,2,40,14,45,11,45,19,56,8+v,53,24,60,19,55,33,44,43,22,43,11,35);
    P(red,8,24,19,29,13,14+u,27,22,28,15,32,19,33,6,38,19,43,15,43,21,53,14+v,50,28,57,24,49,37,14,34);
    P(amber,9,25,19,29,13,14+v,25,20,28,14,31,17,32,5,38,17,42,14,43,21,53,14+u,50,29,56,25,46,39,17,37);
    P(gold,12,29,21,32,17,18,26,24,33,8+v,37,19,42,25,51,19,47,32,51,31,42,40,20,36);
    D(gold,18,9+v,2);D(fire,46,6+u,1);
    ball(32,28,15,-.34);
    gleam(20,17,0);gleam(47,33,5);gleam(8,12,4,gold);
  }
  function crown(){
    // Folded gold panels, ruby side stones and a faceted central sapphire.
    P(bronze,7,13,19,21,19,10,27,17,32,6,37,17,45,10,45,21,57,13,50,37,14,37);
    P(gold,19,10,27,18,25,24,19,20);P(gold,45,10,37,18,39,24,45,20);
    P(amber,7,14,21,23,32,6,43,23,57,14,49,34,15,34);
    P(gold,9,17,21,25,32,9,43,25,55,17,48,31,16,31);
    P(cream,9,17,20,24,24,32,18,31);P(orange,22,26,32,10,32,31);
    P(cream,32,10,33,16,25,27);P(orange,55,17,47,27,45,31,49,31);
    L(cream,2,9,17,21,24,32,8,43,24,55,17);
    for(const [x,y] of [[7,13],[19,10],[32,6],[45,10],[57,13]]){
      D(bronze,x,y,3);D(gold,x,y-1,2);R(cream,x-2,y-2,3);R(white,x-1,y-2,1,2);
    }
    P(bronze,13,33,22,30,42,30,51,33,51,42,42,40,22,40,13,42);
    P(gold,13,33,22,31,42,31,51,33,51,39,42,38,22,38,13,39);
    L(cream,2,14,34,22,32,42,32,50,34);
    R(orange,23,35,18,3);R(cream,22,37,20);
    gem(17,33,3,'#ffb3ae',red,scarlet);gem(47,33,3,'#ffb3ae',red,scarlet);
    gem(32,29,9,cyan,blue,'#122c8c');
    P(sky,26,29,32,22,31,27,34,29);P('#257ffd',32,36,34,30,39,29);
    R(white,29,25,2,3);
    gleam(7,11);gleam(46,9,4);gleam(28,27,6,sky);
  }
  function cycle(){
    // Two curved arrows break out beyond the baseball's silhouette.
    for(let i=0;i<2;i++){
      g.save();
      if(i){g.translate(64,48);g.scale(-1,-1)}
      const [dark,mid,hi,light]=i?[scarlet,fire,gold,cream]:['#152e86','#0274da',cyan,sky];
      P(dark,4,27,5,19,11,11,21,5,32,3,43,5,47,8,50,3,58,20,38,20,42,15,33,12,23,14,13,19);
      P(mid,5,24,7,18,14,10,24,5,34,4,46,8,49,6,56,18,41,18,45,14,36,10,24,11,13,16);
      P(hi,6,22,10,15,17,9,26,5,35,5,47,10,50,5,54,16,49,13,47,15,37,9,27,9,16,13);
      L(light,1,10,15,18,9,26,6,35,6,46,10);
      P(light,48,10,50,6,52,13);
      g.restore();
    }
    ball(32,24,13,-.48);
    gleam(17,10,2);gleam(43,35,6,sky);
  }
  function trophy(){
    for(const d of [-1,1]){
      g.save();if(d<0){g.translate(64,0);g.scale(-1,1)}
      L(bronze,5,18,10,7,10,7,17,11,23,19,26,23,26);
      L(gold,3,18,9,6,9,6,17,12,23,19,25);
      L(cream,1,18,8,5,8,5,17,10,22);
      P(scarlet,11,11,16,12,13,20,8,28,3,28,6,24,4,22,9,20);
      P(red,11,11,14,13,10,22,5,25,5,23,9,20);
      g.restore();
    }
    P(bronze,13,5,51,5,49,18,44,25,36,30,36,34,42,38,22,38,28,34,28,30,20,25,15,18);
    P(amber,14,8,50,8,47,19,40,26,32,29,24,26,17,19);
    P(gold,16,9,45,9,43,18,36,26,29,27,21,22);
    P(cream,17,9,22,9,24,19,28,25,22,21);R(white,18,10,3,5);
    P(cream,48,9,51,9,48,18,43,24,46,18);
    R(bronze,12,4,40,5);R(gold,12,4,40,3);R(cream,13,4,37);R(white,15,4,9,2);
    P(bronze,32,10,35,14,40,15,36,19,37,24,32,22,27,24,28,19,24,15,29,14);
    P(cream,32,11,34,15,39,15,35,18,36,22,32,20,28,22,29,18,25,15,30,15);
    R(white,31,14,2,4);R(gold,29,30,5,5);R(cream,29,30,2,5);R(gold,25,35,13,2);
    R(ink,20,37,24,7);R(blue,21,38,22,4);R(navy,23,39,18,4);R(gold,26,38,12,4);R(cream,27,38,8);
    gleam(16,6,1);gleam(46,16,5);gleam(34,15,3);
  }
  function reverse(){
    P(scarlet,3,37,21,14,32,21,41,11,34,6,60,3,56,30,50,24,34,39,22,31,5,42);
    P(fire,4,37,21,14,32,22,43,11,35,6,60,3,55,27,50,21,34,36,22,29,6,40);
    P(gold,5,36,21,15,32,23,45,11,38,7,59,4,55,22,51,17,33,32,22,25);
    P(cream,5,36,21,15,32,23,45,11,38,7,59,4,57,6,44,8,48,11,32,26,21,18);
    P(white,48,7,58,4,55,11,55,7);
    P(amber,34,33,52,16,55,22,50,19);
    ball(21,30,12,.48);gleam(8,23,2);gleam(54,7,5);gleam(41,36,3);
  }
  function bomb(){
    // Braided fuse and a pulsing spark. The shell reflects the hot tip.
    L(wine,5,35,14,40,6,44,5,50,10,53,9);
    L(amber,3,35,14,40,6,44,5,50,10,53,9);
    L(cream,1,35,13,40,5,44,4,50,9,53,8);
    L(bronze,2,39,6,41,8);L(bronze,2,46,6,44,8);
    P(ink,26,12,31,5,43,12,39,20);P(blue,29,11,32,7,41,12,37,17);
    L(cyan,2,31,10,33,8,40,12);
    D(ink,27,28,17);D('#15204c',27,28,16);D('#253575',25,25,13);D('#384f9b',21,22,8);
    L('#6d99ee',3,15,26,18,20,22,17,27,16);L(sky,2,17,25,19,21,23,19);R(white,18,21,3,3);
    L(scarlet,2,26,43,33,42,40,36,42,30);
    L(fire,2,34,41,40,35,41,32);
    L(gold,1,36,39,40,34);L(red,2,35,16,40,21,41,26);
    L(orange,1,35,15,40,20);
    P(ink,21,30,27,32,26,36,20,34,18,29);
    P(ink,31,32,39,26,37,33,32,35);
    P(cream,21,31,26,33,25,35,21,33);P(cream,32,32,37,29,35,33,32,34);
    R(red,26,38,6);R(cream,28,37,2);
    const h=f%3;
    P(red,46,2,52,6,57,2,56,8,61,10,55,12,57,19,51,14,47,17,48,11,43,8,49,8);
    D(orange,52,10,4+h);D(gold,52,10,3+h);gleam(52,10);gleam(19,20,5,sky);
  }
  function glove(prize){
    const [shadow,leather,palm,lit,seam]=prize?[bronze,'#eb7c09',amber,gold,cream]:[wine,'#a43723','#de5a22','#ff9032','#ffd376'];
    g.save();
    g.translate(0,2);
    // Padded fingers and a dark stitched pocket.
    P(shadow,13,26,14,14,38,10,48,15,49,34,40,41,23,41);
    for(let j=0;j<4;j++){
      const x=[36,27,18,10][j],y=[8,7,10,16][j]+(prize?3:0);
      L(ink,12,x,y+1,x+2,21,x+8,29);D(ink,x,y,6);
      L(leather,9,x,y+1,x+2,21,x+8,29);D(leather,x,y,4);
      L(palm,6,x-1,y+1,x+1,20,x+6,28);
      L(lit,3,x-2,y+2,x-1,19,x+3,26);
      L(seam,2,x-2,y,x-1,y-2,x+1,y-2);
      R(ink,x-3,y+5,7,2);R(seam,x-2,y+5,5);
    }
    P(shadow,16,25,24,17,40,12,45,15,46,28,35,38,22,36);
    L(leather,4,18,26,23,32,31,34,39,32);
    L(lit,2,12,25,18,32,25,36,33,37);
    for(let i=0;i<4;i++)L(seam,1,14+i*3,24+i*3,12+i*3,26+i*3);
    L(ink,13,40,33,48,19,53,17);D(ink,53,17,6);
    L(leather,10,40,33,48,19,53,17);D(leather,53,17,4);
    L(palm,7,40,32,49,18,53,17);L(lit,4,42,28,49,17,53,15);L(seam,2,48,18,51,15,54,15);
    L(ink,2,48,21,54,24);L(seam,1,49,21,53,23);
    P(ink,21,35,39,34,47,30,48,38,40,43,23,43);
    P(leather,23,37,40,36,46,33,46,38,39,42,25,42);
    L(lit,2,25,38,39,37,45,34);R(navy,30,37,9,5);R(prize?red:cyan,31,38,7,3);R(white,32,38,4);
    ball(34,22,11,-.35);
    if(prize){
      P(ink,22,1,30,5,34,-1,38,5,47,1,44,13,25,13);
      P(gold,24,3,30,7,34,1,38,7,45,3,42,11,26,11);
      L(cream,1,25,5,30,8,34,2,38,8,43,5);
      R(amber,26,10,17,2);R(red,33,7,3,3);R(white,33,7);
    }
    gleam(47,14,1);gleam(13,26,4);if(prize)gleam(34,4,7);
    g.restore();
  }
  switch(key){
    case 'grandslam':crown();break;
    case 'cycle':cycle();break;
    case 'walkoff':trophy();break;
    case 'reverse':reverse();break;
    case 'fullcount':bomb();break;
    case 'doublePlay':glove(false);break;
    case 'triplePlay':glove(true);break;
    default:home();
  }
  // A two-pixel keyline unifies separated highlights and protects the contour.
  for(let y=-2;y<=2;y++)for(let x=-2;x<=2;x++)if(x*x+y*y<=5)t.drawImage(layer,x,y);
  t.globalCompositeOperation='source-in';t.fillStyle=ink;t.fillRect(0,0,64,48);
  t.globalCompositeOperation='source-over';t.drawImage(layer,0,0);
  return out;
}

// ── work/mg/pace/art.js + work/mg/size/stadium.js (원본 그대로 · 위 ①~⑤만 바꿈) ──
// A급 판정 연출. 모든 요소를 같은 시계로 샘플링해 정지·역재생 탐색 때도 정확히 조립한다.
const MajorFX=(()=>{
 const INK='#04132f',NIGHT='#101c42',CREAM='#fffad8',GOLD='#ffda39',W='#fff',PI=Math.PI,TAU=PI*2;
 const data={
  homerun:   ['홈런!','HOME RUN','b125',1.72,'#ffef64','#ff9822','#ee3425','#a71337'],
  reverse:   ['역전!','COMEBACK','b124',1.80,'#fff26b','#ff972d','#ff3142','#981358'],
  doublePlay:['더블 플레이!','DOUBLE PLAY','p115',1.58,'#8bffff','#11dcfc','#1173eb','#173897'],
  triplePlay:['트리플 플레이!','TRIPLE PLAY','p114',1.82,'#8bfcff','#6cbdff','#7945f9','#351286'],
  fullcount: ['풀카운트','FULL COUNT','p113',1.36,'#fff768','#ffba1c','#ff5b13','#b21928'],
  grandslam: ['만루 홈런!','GRAND SLAM','b124',2.00,'#fff488','#ffbc15','#f43217','#b00f21'],
  walkoff:   ['끝내기!','WALK-OFF','b123',1.93,'#fff36a','#ffb532','#f3406a','#87115f'],
  cycle:     ['사이클링 히트','CYCLE HIT','b122',1.90,'#acfffa','#21f6b1','#0295be','#113090']
 };
 const presets=Object.fromEntries(Object.entries(data).map(([key,[ko,en,portrait,length,light,base,main,dark]])=>
   [key,{key,ko,en,portrait,length,light,base,main,dark,up:['doublePlay','triplePlay','fullcount'].includes(key)}]));
 const u=(x,a,b)=>clamp((x-a)/(b-a)),out=(x,a,b)=>ease(u(x,a,b)),sm=(x,a,b)=>smooth(u(x,a,b));
 const punch=(x,a,b,n=1.58)=>{const k=u(x,a,b)-1;return 1+(n+1)*k*k*k+n*k*k};
 const R=(c,col,x,y,w,h)=>{c.fillStyle=col;c.fillRect(x,y,w,h)};
 function shape(c,p,col,edge,weight=0){
   c.beginPath();c.moveTo(p[0],p[1]);for(let i=2;i<p.length;i+=2)c.lineTo(p[i],p[i+1]);c.closePath();
   if(edge&&weight){c.lineJoin='round';c.lineWidth=weight*2;c.strokeStyle=edge;c.stroke()}
   if(col){c.fillStyle=col;c.fill()}
 }
 function disk(c,x,y,r,col){if(r<=0)return;c.fillStyle=col;c.beginPath();c.arc(x,y,r,0,TAU);c.fill()}
 function line(c,p,col,w){
   c.beginPath();c.moveTo(p[0],p[1]);for(let i=2;i<p.length;i+=2)c.lineTo(p[i],p[i+1]);
   c.strokeStyle=col;c.lineWidth=w;c.stroke();
 }
 function grad(c,y,l,...stops){const g=c.createLinearGradient(0,y,0,y+l);stops.forEach((s,i)=>g.addColorStop(i/(stops.length-1),s));return g}
 function both(c,fn){for(const d of [1,-1]){c.save();c.scale(d,1);fn(d);c.restore()}}
 function star(c,x,y,r,col=GOLD,a=0){
   if(r<1)return;const p=[];for(let i=0;i<10;i++){const v=i*PI/5+a-PI*.5,k=i%2?r*.48:r;p.push(x+k*Math.cos(v),y+k*Math.sin(v))}
   shape(c,p,col,INK,r*.16);
   shape(c,[x,y,p[0],p[1],p[2],p[3],p[4],p[5]],'#fff8a6');
   shape(c,[x,y,p[6],p[7],p[8],p[9],p[10],p[11],p[12],p[13]],'#ff961e')
 }
 function shine(c,x,y,r,col){
   if(r<1.2)return;
   c.save();c.translate(Math.round(x),Math.round(y));c.scale(r/12,r/12);
   for(const [w,h] of [[2,13],[4,6],[7,4],[12,2]])R(c,col,-w,-h,w*2,h*2);
   R(c,W,-2,-6,4,12);R(c,W,-6,-2,12,4);c.restore()
 }
 function ball(c,x,y,r,a){
   c.save();c.translate(x,y);c.scale(r/40,r/40);c.rotate(a);
   disk(c,0,0,44,INK);disk(c,0,0,38,'#718bc1');disk(c,-2,-4,35,'#c9dcf7');disk(c,-6,-6,31,'#fffde7');
   both(c,()=>{
     c.beginPath();c.moveTo(23,-29);c.quadraticCurveTo(0,0,23,29);c.lineWidth=2.8;c.strokeStyle='#ab263b';c.stroke();
     for(let i=-3;i<=3;i++){c.save();c.translate(11.8+i*i*.85,i*8);c.rotate(i*.21);
       line(c,[-5,-2,0,1,5,-2],'#ed392d',2.8);c.restore()}
   });
   R(c,W,-8,-29,10,4);R(c,W,-9,-25,6,3);c.restore()
 }
 // Glyph faces and relief are cached separately so neighbouring outlines never cover a letter.
 const glyphs=new Map();
 function glyph(ch,p,kind){
   const key=[ch,p.key,kind].join('/');
   if(glyphs.has(key))return glyphs.get(key);
   const layer=()=>{const b=document.createElement('canvas');b.width=230;b.height=232;return b};
   const edge=layer(),face=layer(),c=face.getContext('2d'),b=edge.getContext('2d');
   for(const ctx of [b,c]){
     ctx.font=FONT144;ctx.textAlign='center';ctx.textBaseline='alphabetic';ctx.lineJoin='round';ctx.lineCap='round';
   }
   const m=c.measureText(ch),y=107+(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2;
   const stroke=(ct,col,w,d)=>{ct.strokeStyle=col;ct.lineWidth=w;ct.strokeText(ch,115,y+d)};
   const fill=(ct,col,d)=>{ct.fillStyle=col;ct.fillText(ch,115,y+d)};
   const gold=kind===1;
   const hi=gold?'#fff6a4':p.light,mid=gold?'#ffce33':p.base,shade=gold?'#ff8425':p.main;
   const rim=gold?'#924216':p.dark;
   for(const h of [21,10,0])stroke(b,INK,39,h);
   stroke(b,rim,24,16);stroke(b,INK,25,8);stroke(b,INK,25,0);
   stroke(b,shade,8,12);stroke(b,INK,13,1);fill(b,INK,0);
   const g=c.createLinearGradient(0,45,0,174);
   const stops=kind===3?[[0,W],[.36,W],[.49,'#e4f7ff'],[.5,hi],[.9,mid],[1,hi]]:
    kind===2?[[0,W],[.45,W],[.5,'#efffff'],[.51,hi],[.86,mid],[1,hi]]:
    [[0,W],[.16,CREAM],[.43,hi],[.49,hi],[.50,mid],[.82,mid],[1,hi]];
   for(const [f,col]of stops)g.addColorStop(f,col);
   fill(c,g,0);c.globalCompositeOperation='source-atop';
   for(let i=0;i<7;i++)for(let j=0;j<25;j++)R(c,'#ffffff6e',j*9+(i%2)*4,107+i*8,Math.max(1,5-i),Math.max(1,5-i));
   R(c,'#ffffffb5',0,52,230,5);
   const result={edge,face,w:ch===' '?32:Math.max(36,m.width+1)};
   glyphs.set(key,result);return result
 }
 function title(c,p,t,kind,str,x,y,h,max,delay){
   const list=Array.from(str,ch=>glyph(ch,p,kind)),sum=list.reduce((s,g)=>s+g.w,0);
   const kx=Math.min(h/144,max/sum),ky=Math.min(h/144,kx*1.18);
   const long=sum>840;
   c.save();c.translate(x,y);c.transform(1,0,kind===1?-.068:-.145,1,0,0);
   let cur=-sum/2;
   const letters=[];
   list.forEach((g,i)=>{
     const ratio=i/Math.max(1,list.length-1),d=ratio-.5;
     const z=punch(t,delay+.068*ratio,delay+.175+.068*ratio,2.27);
     const bye=sm(t,.746+.045*ratio,.865+.05*ratio);
     const pos=cur+g.w*.5;cur+=g.w;
     if(z<=.01||bye>=1)return;
     const sign=i%2?1:-1;
     const dx=(kind===2?219:pos*.67)*(1-z)+d*67*bye;
     const dy=kind===1?29*d*d:kind===0?13*d*d:0;
     letters.push({g,dx:pos*kx+dx,dy:dy+sign*((1-z)*49+bye*47),ang:(kind===0?d*(long?.07:.13):0)+sign*((1-z)*.23+bye*.21),sx:kx*z*(1-bye*.9),sy:ky*z*(1-bye*.84)});
   });
   for(const layer of ['edge','face'])for(const a of letters){
     c.save();c.translate(a.dx,a.dy);c.rotate(a.ang);c.scale(a.sx,a.sy);
     c.drawImage(a.g[layer],-115,-108);c.restore()
   }
   // A highlight travels left to right, trailing the final letter lock.
   const flash=u(t,.31,.605);
   if(flash>0&&flash<1){
     const w=sum*kx*.5;
     shine(c,(flash*2-1)*w,-ky*51,Math.sin(flash*PI)*13,CREAM)
   }
   c.restore()
 }
 function little(c,text,x,y,h,col,w){
   c.save();c.translate(x,y);c.transform(1,0,-.10,1,0,0);
   c.textAlign='center';c.textBaseline='alphabetic';c.fillStyle=col;
   c.font=/[가-힣]/.test(text)?(h+'px '+FONT):('italic 1000 '+h+'px Arial, sans-serif');
   const m=c.measureText(text);c.fillText(text,0,(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)*.5,w);c.restore()
 }
 function count(c,key,p,t,x,y,col){
   c.save();c.translate(x,y);
   if(key==='fullcount'){
     little(c,'B',-96,0,24,col,30);little(c,'S',26,0,24,col,30);
     for(let i=0;i<5;i++){
       const a=i<3?-67+25*i:55+25*(i-3);
       disk(c,a,0,11,INK);disk(c,a,0,8.6,t>.18+i*.028?(i<3?'#56ff89':'#ffdb38'):'#56607a');
       disk(c,a-2,-3,2.5,W)
     }
   }else if(key==='doublePlay'||key==='triplePlay'){
     const n=key==='doublePlay'?2:3;
     for(let i=0;i<n;i++){
       const x=(i-(n-1)*.5)*34,lit=t>.11+i*.066;
       shape(c,[x-12,0,x,-12,x+12,0,x,12],lit?GOLD:INK,INK,3);
       if(lit)R(c,CREAM,x-4,-5,7,4);
     }
   }
   c.restore()
 }
 function tag(c,p,t,k,sub,x,y){
   const z=punch(t,.178,.324,1.1)*(1-sm(t,.705,.829));
   if(z<.01)return;
   c.save();c.translate(x,y+26*(1-z));c.scale(z,z);
   const w=Math.min(190,Math.max(121,sub.length*11.4+42));
   if(k===1){
     both(c,()=>shape(c,[w-18,-26,w+64,-14,w+44,7,w+49,28,w-17,17],p.dark,INK,6));
     shape(c,[-w,-26,w,-26,w-6,24,-w+6,24],grad(c,-24,48,p.main,p.dark),INK,6);
     R(c,'#ffffff9e',-w+4,-23,w*2-8,4);R(c,GOLD,-w+8,18,w*2-16,4);
   }else{
     shape(c,[-w+12,-22,w+15,-22,w-12,22,-w-15,22],INK,INK,3);
     both(c,()=>{for(let i=0;i<2;i++)shape(c,[w+8+i*15,14,w+23+i*15,-15,w+32+i*15,-15,w+17+i*15,14],i?p.light:p.base,INK,3)})
   }
   little(c,sub,0,-1,28,k===1?W:p.light,w*2-21);c.restore()
 }
 function sweep(c,p,t,k){
   c.save();
   const a=out(t,.073,.359);
   if(a>0&&a<1){
     c.save();c.scale(1,.75);c.lineWidth=4+(1-a)*22;
     c.strokeStyle=CREAM;c.globalAlpha*=(1-a);
     c.beginPath();c.arc(0,0,112+a*365,0,TAU);c.stroke();c.restore()
   }
   for(let j=0;j<53;j++){
     const v=u(t,.068+rnd(j+77)*.058,.29+rnd(87+j)*.42);
     if(v<=0||v>=1)continue;
     const a=rnd(j+75)*TAU,rad=(120+rnd(j+27)*256)*ease(v);
     const z=1+rnd(15+j)*8;
     c.save();c.globalAlpha*=1-v*v;c.translate(rad*Math.cos(a),rad*.75*Math.sin(a)+v*v*63);
     if(k===1){c.rotate(v*8+a);R(c,[W,GOLD,p.light,p.main][j%4],-z*.5,-z,z*1.12,z*1.78)}
     else{c.rotate(a);shape(c,[-z,0,z*5*(1-v),-z*.46,z*6*(1-v),z*.56],j%2?W:p.base)}
     c.restore()
   }
   c.restore()
 }
 function glints(c,p,t,k){
   const f=sm(t,.132,.275)*(1-sm(t,.712,.867));
   for(let i=0;i<14&&f>0;i++){
     const a=TAU*(i+.3)/14,dx=268+rnd(i+56)*44,dy=121+rnd(i+87)*53;
     const pulse=Math.max(0,Math.sin(t*19+7.67*i));
     const r=(6+11*rnd(i+28))*pulse*f;
     shine(c,dx*Math.cos(a),dy*Math.sin(a),r,i%3===0?W:p.light)
   }
 }
 // 01 — A ballpark scoreboard. All motion is sampled from the play clock.
// Each numeric module rolls behind its own faceplate. No comic rays or impact shake.
function stadium(c,p,s,english,still){
  const chain=p.key==='triplePlay'&&!still, lead=chain&&s<0;
  if(s<(chain?-.88:0)||s>=p.length)return;
  const t=still?.44:s/p.length;
  const clock=chain?(s<0?(s+.88)/1.86:.474+t*.526):t;
  const entry=out(clock,0,.173),collapse=sm(t,.83,.983);
  if(entry<=.001||collapse>=1)return;
  const phase=lead?presets.doublePlay:p;
  const cool=phase.key==='cycle'||phase.key==='doublePlay'||phase.key==='triplePlay';
  const violet=phase.key==='triplePlay';
  const face=cool?(violet?'#b5acff':phase.key==='cycle'?'#57ffbb':'#57ecff'):'#ffdf51';
  const core=cool?(violet?'#6a44ff':'#0088dd'):phase.key==='reverse'?'#ed2548':'#ff6c12';
  const chrome='#b4d9f1',slate='#476693',black='#030d20',steel='#253c64';
  const power=sm(clock,.034,.165)*(1-sm(t,.762,.94));
  const flash=(x,start,end)=>Math.sin(u(x,start,end)*PI);
  const impact=flash(clock,.106,.298)+(chain?flash(t,0,.177):0);
  const opacity=sm(clock,0,.044)*(1-sm(t,.863,1));
  const header=out(clock,.045,.212)*(1-sm(t,.764,.887));
  const main=english?phase.en+'!':phase.ko;
  const sub=english?phase.ko.replace(/!$/,''):phase.en;
  const band=(w,h,b,col)=>shape(c,[-w+b,-h,w-b,-h,w,-h+b,w,h-b,w-b,h,-w+b,h,-w,h-b,-w,-h+b],col);
  function haze(x,y,r,col,alpha){
    if(alpha<.004)return;
    const g=c.createRadialGradient(x,y,0,x,y,r);
    g.addColorStop(0,col);g.addColorStop(1,col+'00');
    c.save();c.globalAlpha*=alpha;R(c,g,x-r,y-r,2*r,2*r);c.restore()
  }
  function tower(){
    const v=out(clock,.039,.193)*(1-sm(t,.757,.904));
    if(v<.005)return;
    c.save();c.translate(184+138*(1-v),-114+62*(1-v));c.rotate(.185+.32*(1-v));c.scale(v,v);
    band(67,34,9,black);band(61,29,6,slate);band(58,26,4,INK);
    for(let y=0;y<3;y++)for(let x=0;x<7;x++){
      const k=y*7+x,a=15*x-45,b=y*15-15;
      const lit=sm(clock,.075+k*.003,.118+k*.003)*(1-sm(t,.738+(20-k)*.004,.804+(20-k)*.004));
      const ray=Math.pow(Math.max(0,Math.cos(17*t-.68*x-y*.11)),4);
      R(c,lit>.4?'#548abe':'#314779',a-6,b-6,12,12);
      c.save();c.globalAlpha*=lit;
      R(c,'#c1e9ff',a-5,b-5,10,10);
      R(c,W,a-4,b-4,8,8);
      if(ray>.56)R(c,W,a-6,b-6,12,12);
      c.restore()
    }
    c.save();c.globalCompositeOperation='lighter';
    haze(1,0,83,'#78caff',power*.24+impact*.53);
    haze(-43+89*(.5-.5*Math.cos(t*14)),0,30,'#abedff',power*.63);
    c.restore();c.restore()
  }
  // Seven-segment readout with hard pixel corners.
  function digit(x,n,tint){
    n=Math.max(0,Math.min(99,n|0));
    if(n>9){c.save();c.translate(x,0);c.scale(.6,1);digit(-17,Math.floor(n/10),tint);digit(17,n%10,tint);c.restore();return}
    const lit=[63,6,91,79,102,109,125,7,127,111][n];
    c.save();c.translate(x,0);
    for(const [i,[dx,dy,turn]] of [[0,-20,0],[12,-10,1],[12,10,1],[0,20,0],[-12,10,1],[-12,-10,1],[0,0,0]].entries()){
      c.save();c.translate(dx,dy);
      if(turn)c.rotate(PI*.5);
      const a=turn?9:11;
      shape(c,[-a,0,-a+3,-3.4,a-3,-3.4,a,0,a-3,3.4,-a+3,3.4],lit&(1<<i)?tint:'#102444');
      c.restore()
    }
    c.restore()
  }
  function roll(x,a,b,turn,tint){
    c.save();c.beginPath();c.rect(x-20,-25,40,50);c.clip();
    const f=sm(t,turn,turn+.091);
    c.translate(0,-54*f);
    if(f<1)digit(x,a,tint);
    if(f>0){c.translate(0,54);digit(x,b,tint)}
    c.restore()
  }
  function display(){
    const key=p.key,isDP=key==='doublePlay'||key==='triplePlay',full=key==='fullcount',cycle=key==='cycle';
    const width=cycle?147:full?129:isDP?104:89;
    c.save();c.translate(0,(p.up?-116:-121)+87*(1-header));
    c.scale(.61+.39*header,header);
    band(width+6,44,15,black);band(width,39,11,grad(c,-39,72,chrome,slate,steel));
    band(width-5,34,9,INK);band(width-9,30,6,black);
    if(isDP){
       little(c,'OUT',-46,-1,28,W,64);
       for(let i=0;i<3;i++){
         const v=i===2?(key==='triplePlay'?sm(t,.036,.085):0):sm(clock,.087+i*.046,.125+i*.046);
         const x=10+i*30;
         disk(c,x,0,13,'#354361');disk(c,x,0,10,'#1c2032');
         c.save();c.globalAlpha*=v;
         disk(c,x,0,11,'#ff402a');disk(c,x,0,8,'#ff784b');R(c,'#fff5ce',x-5,-6,7,6);
         haze(x,0,22,'#ff4c20',.39);c.restore()
       }
    }else if(full){
       little(c,'B',-95,0,26,W,23);little(c,'S',34,0,26,W,23);
       for(let i=0;i<5;i++){
         const x=i<3?-67+i*29:65+(i-3)*29;
         const col=i<3?'#37f89b':'#ffcf27';
         const v=sm(t,.11+.034*i,.155+.034*i);
         disk(c,x,0,12,'#223452');c.save();c.globalAlpha*=v;
         disk(c,x,0,10,col);haze(x,0,18,col,.49);R(c,W,x-5,-6,6,5);c.restore()
       }
    }else if(cycle){
       for(const [i,str]of ['1B','2B','3B','HR'].entries()){
         const x=-93+62*i,q=i===2?sm(t,.165,.247):1;
         R(c,q>.5?'#114147':'#142340',x-28,-21,56,42);
         little(c,str,x,0,26,q>.5?(i===2?GOLD:'#82ffd5'):'#527697',49);
         if(i===2)R(c,GOLD,x-26,18,52*q,4)
       }
    }else{
       roll(-33,L.before,L.after,.148,L.batTint);digit(33,L.opp,L.oppTint);
       R(c,W,-3,-10,6,6);R(c,W,-3,4,6,6);
       for(const x of [-68,63])for(const y of [-10,0,10])R(c,'#345072',x,y-2,5,4)
    }
    c.restore()
  }
  function lettering(){
    const cap=lead?u(clock,.063,.30):chain?u(t,0,.129):u(t,.072,.285);
    const y=lead?-sm(s,-.132,0)*165:0;
    const gs=Array.from(main,ch=>glyph(ch,phase,3));
    const total=gs.reduce((sum,g)=>sum+g.w,0);
    const kx=Math.min(.95,458/total),ky=Math.min(.825,kx*1.22);
    let x=-total/2;
    c.save();c.beginPath();c.rect(-263,-67,526,134);c.clip();
    c.translate(0,-6+y);c.transform(1,0,-.076,1,0,0);
    const line=gs.map((g,i)=>{
      const frac=i/Math.max(1,gs.length-1);
      const v=u(cap,.28*frac,.72+.28*frac);
      const drop=sm(t,.716+.029*frac,.821+.028*frac);
      const dx=x+g.w*.5;x+=g.w;
      return {g,x:dx*kx,y:167*(1-ease(v))-9*Math.sin(v*PI)*Math.sin(v*PI)-157*drop,z:.77+.23*ease(v)}
    });
    for(const layer of ['edge','face'])for(const part of line){
      c.save();c.translate(part.x,part.y);c.scale(kx,ky*part.z);
      c.drawImage(part.g[layer],-115,-108);c.restore()
    }
    const gleam=u(t,.286,.432);
    if(gleam>0&&gleam<1){
      c.save();c.globalAlpha*=.145*Math.sin(gleam*PI);
      const dx=690*gleam-345;
      shape(c,[dx,-70,dx+47,-70,dx-26,79,dx-73,79],W);
      shape(c,[dx+57,-70,dx+69,-70,dx-4,79,dx-16,79],W);c.restore()
    }
    c.restore()
  }
  c.save();c.globalAlpha*=opacity;
  c.translate(320,p.up?227:255);
  const z=.91+.09*entry+.036*impact;
  c.scale(z,z);
  // Chasing floodlight beams, then the two rows of lamps switch on inwards.
  both(c,()=>{
    c.save();c.translate(191,-109);c.rotate(-.59+1.01*power+.1*Math.cos(13*t));
    const g=grad(c,0,405,'#dcfaff','#a5e4ff48','#8de4ff00');
    c.globalAlpha*=power*.31;shape(c,[-47,0,47,0,143,405,-137,405],g);
    c.restore()
  });
  haze(0,2,336,core,power*.32);
  both(c,tower);
  if(header>.01)display();
  c.save();
  const width=entry*(1-collapse),height=out(clock,.028,.167)*(1-sm(t,.805,.941));
  c.scale(width,height);
  // Steel frame and beveled enamel surround.
  band(296,89,29,black);
  band(288,81,25,grad(c,-81,162,'#f9ffff','#76a6ca','#3e6698','#142747','#8cb3cf'));
  band(283,76,21,INK);
  band(278,71,19,grad(c,-71,142,core,INK,core));
  band(270,65,16,grad(c,-65,130,'#112e52','#091936','#051026'));
  for(let i=-6;i<=6;i++)for(let j=-24;j<=24;j++){
     R(c,i<0?'#b9edff26':'#68a5ee2c',j*10-1.6,i*9-1.6,3.2,3.2)
  }
  shape(c,[-253,-64,251,-64,268,-46,268,-27,-268,4,-268,-48],'#c5edff11');
  both(c,d=>{
    const beam=out(clock,.039,.214)*(1-sm(t,.732,.904));
    R(c,face,-1,-74,241*beam,5);
    for(let i=0;i<5;i++){
       const pulse=.46+.54*Math.cos(6*i/5+24*t);
       R(c,black,271,-36+16*i,12,11);
       R(c,pulse>.48?CREAM:face,273,-34+16*i,8,7);
    }
    for(let i=0;i<8;i++){
       const x=152+12*i;
       R(c,(i+Math.floor(clock*21))%4===0?W:face,x,69,8,6)
    }
    // The shorter calls leave room for a pair of inward-running LED arrows.
    if(main.length<=3){
      for(let j=0;j<3;j++){
        const x=181+j*24,lit=(j+Math.floor(t*16))%3;
        const k=sm(clock,.09,.231)*(1-sm(t,.703,.815));
        c.save();c.globalAlpha*=k*(.26+.31*lit);
        for(let m=-4;m<=4;m++)R(c,lit===2?face:chrome,x+Math.abs(m)*5-4,m*6-3,9,6);
        c.restore()
      }
    }
    const glow=flash(clock,.067,.35);
    haze(241*beam,-71,38,face,glow*.88)
  });
  if(clock>.055)lettering();
  c.restore();
  const v=out(clock,.107,.256)*(1-sm(t,.717,.823));
  if(v>0){
    c.save();c.translate(0,93+80*(1-v));c.scale(v,v);
    const w=Math.min(188,Math.max(123,sub.length*10.4+41));
    shape(c,[-w-22,-27,w+22,-27,w-7,30,-w+7,30],black,black,5);
    shape(c,[-w-12,-23,w+12,-23,w-12,22,-w+12,22],grad(c,-25,48,CREAM,face,cool?face:'#ffad26'));
    R(c,W,-w-5,-22,w*2+10,3);
    little(c,sub,0,-1,30,INK,w*2-33);
    both(c,()=>{
      for(let i=0;i<3;i++){
        const x=w+18+i*17;
        shape(c,[x,-20,x+11,-20,x-10,20,x-21,20],i===Math.floor(clock*20)%3?W:face,INK,3)
      }
    });
    c.restore()
  }
  c.restore()
}


 // 02. 황금 날개는 여섯 조각씩 펼쳐지고 중앙의 아이콘이 마지막에 찍힌다.
 function wings(c,p,t,main,sub){
   const z=punch(t,.017,.208,1.22)*(1-sm(t,.782,.974));
   if(z<=.001)return;
   c.save();c.translate(0,10-80*(1-z));c.scale(z,z);
   both(c,d=>{
     for(let j=0;j<5;j++){
       const progress=punch(t,.055+.016*j,.238+.018*j,1.25)*(1-sm(t,.731+.007*j,.89+.01*j));
       if(progress<.04)continue;
       c.save();c.translate(77,-65+j*33);
       c.rotate((1-progress)*1.57+j*.067-.045+.018*Math.sin(t*12));
       c.scale(progress,Math.max(.1,progress));
       const x=212-j*22;
       shape(c,[-7,-4,x-44,-24,x,-46,x-8,-7,x-30,15,15,54],INK,INK,5);
       shape(c,[0,3,x-41,-16,x-8,-33,x-16,-10,x-37,10,14,42],grad(c,-25,63,'#fffdec','#fff399','#ffbc29','#e9710f'));
       shape(c,[7,13,x-43,0,x-19,-14,x-43,5,7,30],'#cc530c');
       shape(c,[-7,29,x-72,14,x-34,5,x-54,17,5,47],p.main,INK,3);
       R(c,CREAM,x-60,-12,19,5);c.restore()
     }
   });
   const plate=[-173,-58,-134,-99,-36,-125,0,-143,36,-125,134,-99,173,-58,155,57,91,109,0,155,-91,109,-155,57];
   for(const [k,col,stroke] of [[1,INK,6],[.956,grad(c,-85,217,CREAM,GOLD,'#ea6b12'),0],[.864,INK,0],[.815,grad(c,-96,192,p.base,p.main,p.dark),0]]){
     c.save();c.scale(k,k);shape(c,plate,col,INK,stroke);c.restore()
   }
   both(c,d=>{
     shape(c,[0,-2,108,-67,142,-51,9,28],p.dark);shape(c,[0,78,117,47,72,92,0,130],INK);
     shape(c,[0,106,75,82,0,124],GOLD);
     star(c,117,-75,17,GOLD,.35);star(c,158,-56,12,CREAM,.35);
   });
   const stamp=punch(t,.097,.283,2.07)*(1-sm(t,.717,.826));
   if(stamp>0){
     c.save();c.translate(0,-122-82*(1-stamp)+2*Math.sin(t*12));c.scale(2.88*stamp,2.88*stamp);
     drawMedal(c,p.key,t*p.length);c.restore()
   }
   title(c,p,t,1,main,0,-8,main.length<5?132:117,482,.111);
   tag(c,p,t,1,sub,0,82);
   const down=sm(t,.19,.29)*(1-sm(t,.697,.84));
   if(p.up){
     const w=p.key==='fullcount'?117:66;
     c.save();c.translate(0,121);c.scale(down*.86,down*.86);
     shape(c,[-w,-18,w,-18,w-15,18,-w+15,18],INK,INK,6);count(c,p.key,p,t,0,0,CREAM);c.restore()
   }else for(let i=-1;i<=1;i++)star(c,i*46,119-Math.abs(i)*5,(i===0?23:14)*down,GOLD,i*.17);
   c.restore()
 }
 // 03. 원본 선수의 얼굴을 대각선으로 드러내고, 배경과 타이틀이 반대 방향으로 움직인다.
 function cut(c,p,t,main,sub,span){
   const opening=out(t,.008,.152),leave=sm(t,.818,.988),a=opening*(1-leave);
   if(a<.01)return;
   // Recompose the strip in a wider coordinate system. Only the rails and
   // motion streaks span the extra space. The gaze is never stretched.
   const half=span/2,extra=half-320,wide=extra/180;
   c.save();
   c.beginPath();
   c.moveTo(-half,-215);c.lineTo(half,-215);c.lineTo(half,-132);
   c.lineTo(half-38,120);c.lineTo(half-54,210);c.lineTo(-half,210);
   c.lineTo(-half,132);c.lineTo(-half+48,-180);c.closePath();c.clip();
   c.rotate(-.115*640/span);c.translate(0,-21);
   c.save();c.scale(1,a);
   for(const d of [-1,1]){
     R(c,INK,-half-60,d*109-14,span+120,28);
     R(c,p.base,-half-60,d*111-7,span+120,14);
     R(c,CREAM,-half-60,d*110-2,span+120,4);
   }
   R(c,grad(c,-102,212,p.dark,p.main,p.dark),-half-60,-103,span+120,206);
   for(let i=-2;i<13;i++){
     shape(c,[-455+i*110,-103,-417+i*110,-103,-532+i*110,103,-609+i*110,103],'#0b16474a');
   }
   for(let j=0;j<50+20*wide;j++){
     const v=(rnd(j+38)+t*(1.3+1.4*rnd(j+15)))%1,y=-104+rnd(j+91)*201,r=rnd(j+93),x=half+160-v*(span+460);
     c.globalAlpha=.22+.5*r;
     shape(c,[x,y,x+46+r*177,y-2-r*6,x+68+r*220,y],j%2?W:p.light)
   }
   c.globalAlpha=1;
   // The two portrait planes use separate parallax, with a blown-up gaze in the speed strip.
   const face=L.face,e=out(t,.012,.239);
   c.save();c.beginPath();c.rect(-half-60,-103,span+120,206);c.clip();
   c.globalAlpha=.24;c.globalCompositeOperation='screen';
   if(face)faceImg(c,face,-245+84*t,-349,768,896);c.restore();
   c.save();c.beginPath();c.rect(-half-60,-102,span+120,204);c.clip();
   c.translate(-135-extra*.64-340*(1-e)-360*leave+27*t,-50);
   const v=1+(1-e)*.31;
   c.scale(v,v);c.rotate(.026);
   c.save();
   c.shadowColor=INK;c.shadowOffsetX=6;c.shadowOffsetY=5;c.shadowBlur=0;
   c.imageSmoothingEnabled=!!L.smooth;
   if(face)faceImg(c,face,-271,L.faceId==='b124'?-228:-253,440,492);c.restore();
   c.restore();
   if(extra>0){
     // Illuminated stadium chevrons chase the ball count on both ends.
     for(const d of [1,-1]){
       c.save();c.scale(d,1);c.translate(half-18,-8);
       for(let j=0;j<3;j++){
         c.save();c.translate(-j*21,0);
         const lit=1-((t*4+j/3)%1);
         c.globalAlpha=(.28+.68*lit)*e;
         shape(c,[-28,-74,-12,-74,-47,-8,-24,52,-38,52,-64,-8],j===1?W:p.light,INK,3);
         c.restore()
       }
       c.restore()
     }
   }
   c.save();c.translate(161+extra*.62+384*(1-e)+360*leave,-58);
   // Streaked diamond and a seam crossing the far edge of the strip.
   for(let i=0;i<3;i++){
     const b=75-i*15;
     shape(c,[-b,0,0,-b*.67,b,0,0,b*.67],i===2?p.main:i===1?p.base:INK,INK,4);
   }
   if(p.up){
     c.save();c.scale(p.key==='fullcount'?.78+wide*.23:1,1);
     shape(c,[-109,-21,114,-21,105,21,-118,21],INK,INK,4);
     count(c,p.key,p,t,0,0,W);c.restore();
   }else if(p.key==='homerun')ball(c,0,0,42,-e*4.2-t*1.9);
   else{c.save();c.scale(1.89,1.89);drawMedal(c,p.key,t*p.length);c.restore()}
   c.restore();
   for(const sign of [-1,1]){
     const ls=[],x=sign===1?71+extra*.24:-223-extra*.69;
     for(let i=0;i<10;i++)ls.push(x-i*9+30*rnd(i+Math.floor(t*16)+sign*24),-125+i*24);
     line(c,ls,p.light,8);line(c,ls,W,3)
   }
   c.restore();
   c.save();c.translate((366+extra)*(1-opening)-(596+extra)*leave,50);
   shape(c,[-404-extra,17,-125,-14,420+extra,-8,420+extra,73,172,77,-276-extra,63,-192-extra,46],INK,INK,6);
   shape(c,[-390-extra,29,-132,3,421+extra,3,421+extra,52,87,56,-170-extra,46],p.dark);
   for(let i=0;i<4;i++)R(c,i%2?W:p.light,217+extra+18*i,-5,9,52);
   if(extra>0){
     const run=out(t,.045,.185)*(1-sm(t,.74,.86));
     for(let j=0;j<10;j++){
       const x=-half+42+j*13;
       if(j>=10*run)break;
       const hot=(j+Math.floor(t*19))%10;
       R(c,hot<3?W:p.base,x,27-j,9,5);
       R(c,hot<3?p.light:p.main,x,36-j,9,4)
     }
   }
   c.restore();
   title(c,p,t,2,main,9+extra*.19,53,(main.length<=4?139:121)+wide*9,488+extra*.95,.083);
   tag(c,p,t,2,sub,58,142);
   c.restore()
 }
 function eventAccent(c,p,t){
   const key=p.key;
   if(key==='reverse'){
     // Two runs cross the plate. Successive arrows wipe upwards behind the call.
     for(let i=0;i<2;i++){
       let h=u(t,.072+i*.105,.53+i*.11);
       if(h<=0||h>=1)continue;
       c.save();c.globalAlpha*=Math.sin(PI*h)**.7;
       c.translate(136-279*i,307-712*h);
       shape(c,[-64,30,0,-39,64,30,64,60,0,-4,-64,60],p.light,INK,6);
       shape(c,[-64,85,0,20,64,85,64,105,0,40,-64,105],p.base,INK,5);
       c.restore()
     }
   }
   if(key==='grandslam'||key==='walkoff'||key==='cycle'){
     for(let i=0;i<(key==='grandslam'?4:3);i++){
       const a=u(t,.135+i*.122,.46+i*.122);
       if(a<=0||a>=1)continue;
       c.save();c.translate((i%2?1:-1)*(i<=1?212:169),i<=1?-132:-87);c.globalAlpha*=1-a*a;
       const col=i%2?p.light:CREAM;
       for(let j=0;j<17;j++){
         const d=j*TAU/17,r=(66+48*rnd(11*j+52*i))*ease(a);
         for(let q=1;q<=3;q++){
           const v=r*(1-q*.105),x=v*Math.cos(d),y=v*Math.sin(d)+48*a*a;
           const n=9-q*2;
           R(c,q===1?W:q===2?GOLD:col,x-n*.5,y-n*.5,n,n)
         }
       }
       c.restore()
     }
   }
   if(p.up&&t>.225&&t<.726){
     // Two catch pulses for a double play, three for a triple play.
     const n=key==='doublePlay'?2:3;
     for(let i=0;i<n;i++){
       const q=u(t,.24+i*.13,.46+i*.13);
       if(q<=0||q>=1)continue;
       c.save();c.scale(1,.656);c.lineWidth=11*(1-q);c.strokeStyle=p.light;c.globalAlpha*=(1-q)*.85;
       for(let j=0;j<2;j++){c.beginPath();c.arc(0,0,172+q*193,PI*j-.86,PI*j+.86);c.stroke()}c.restore()
     }
   }
 }
 function effect(c,p,k,t,english,still,span=640){
   if(t<=0||t>=1)return;
   const a=sm(t,0,.04)*(1-sm(t,.847,.996));
   c.save();c.globalAlpha*=a;
   const h=still?0:Math.pow(1-sm(t,.086,.242),2)*sm(t,.065,.086);
   c.translate(320+6*h*Math.sin(t*249),(p.up?207:250)+8*h*Math.cos(t*171));
   if(p.up&&k===1)c.scale(.93,.93);
   if(p.key!=='fullcount')sweep(c,p,t,k);
   if(!still&&p.key!=='fullcount')eventAccent(c,p,t);
   const main=english?p.en+'!':p.ko,sub=english?p.ko.replace('!',''):p.en;
   (k===1?wings:cut)(c,p,t,main,sub,span);
   glints(c,p,t,k);
   // Fragments travel beyond the mask as the lettering breaks away.
   for(let i=0;i<29;i++){
     const w=u(t,.747+.071*rnd(i+69),.955+.043*rnd(25+i));
     if(!w||w===1)continue;
     c.save();const dir=i%2?-1:1;
     c.translate((rnd(i+42)-.5)*403+dir*164*w,(rnd(i+185)-.5)*121+(rnd(i+78)-.5)*294*w);c.rotate(w*3.2);
     const r=(1-w)*rnd(i+58)*13;
     R(c,[p.light,p.main,W][i%3],-r,-r,r*2,r*2);c.restore()
   }
   c.restore()
 }
 function draw(c,key,variant,s,english=false,still=false,span=640){
   const p=presets[key];
   if(variant===0){stadium(c,p,s,english,still);return}
   c.save();
   if(key==='triplePlay'&&s>-relayStart&&s<.112&&!still){
     const f=sm(s,-.031,.11);
     c.save();c.globalAlpha*=1-f;c.translate(-791*f,-53*f);c.rotate(-.14*f);
     effect(c,presets.doublePlay,variant,(s+relayStart)/.85,english,false);c.restore()
   }
   if(s>=0&&s<p.length){
     const q=s/p.length;
     // Lock by 20%, hold through 80%, then clear before the next release.
     const t=key==='fullcount'?(q<.2?q*1.65:q<.8?.33+(q-.2)*.59:.684+(q-.8)*1.58):q;
     effect(c,p,variant,still?.43:t,english,still,span)
   }
   c.restore()
 }
 return {draw,presets,glyph,glyphs};
})();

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
