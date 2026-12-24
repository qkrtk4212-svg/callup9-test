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
