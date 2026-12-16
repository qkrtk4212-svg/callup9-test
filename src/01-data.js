/* ══════════════════════════════════════════════════════════════
   01-data.js — 카드·등급·구종·확률 등 순수 데이터 테이블
   원본 game.js 1~337행에서 분할 (v95).
   ※ 클래식 스크립트다. 파일 간 전역 스코프를 공유하므로 로드 순서가
     곧 의존 순서다. game.html 의 <script> 순서를 바꾸지 말 것.
     (인라인 onclick 60곳이 전역 함수를 참조해 ES module 로 못 바꾼다)
   ══════════════════════════════════════════════════════════════ */



// ════════════════════════════════ DATA ════════════════════════════════

// ── 9등급 한국 야구 위계 (v2.4) ──
const TIERS = ['캐치볼러','동네야구','사회인리거','선출','육성선수','퓨처스','1군','올스타','레전드'];
const TIER_RANK = {};
TIERS.forEach((t,i)=>TIER_RANK[t]=i);
const TIER_LAUNCH_MAX = '육성선수';  // 출시 시 가챠로 획득 가능한 최고 등급

// 등급별 스탯 범위 [하한, 상한] — def·atk·spd 공통
const TIER_RANGE = {
  '캐치볼러':[20,29],'동네야구':[30,39],'사회인리거':[40,49],
  '선출':[50,59],'육성선수':[60,69],'퓨처스':[70,79],
  '1군':[80,89],'올스타':[90,94],'레전드':[95,99]
};

// 등급별 가챠 확률(%) — 출시 시점
const GACHA_PROB = {
  '캐치볼러':50,'동네야구':25,'사회인리거':15,'선출':8,'육성선수':2
};

// 도루 모델 (v2.6): 시도·성공 모두 '주자 spd vs 수비 배터리(투수 def)' 상대값 + 상한.
//  → 카드 등급이 올라가면 투수 def도 함께 올라가므로, 고등급 경기에서도 도루 빈도·성공률이
//     일정 범위로 수렴(도루 대잔치 방지). battery 미지정 시 55 기준.
const STEAL = {
  // 일반(1→2루, 2→3루) 시도 확률(%) / 기회 = clamp(attBase + attSlope*(spd-battery), 0, attMax)
  attBase: 10, attSlope: 0.40, attMax: 15,
  // 홈스틸(3→홈) — 매우 드물게
  homeAttBase: 1.2, homeAttSlope: 0.06, homeAttMax: 3,
  // 일반 성공 임계(%) = clamp(succBase + succSlope*(spd-battery), succMin, succMax)
  succBase: 64, succSlope: 0.55, succMin: 35, succMax: 82,
  // 홈스틸 성공 임계(%)
  homeSuccBase: 26, homeSuccSlope: 0.40, homeSuccMin: 8, homeSuccMax: 52,
  // 유저 수동 공격에서 '도루 찬스' 노출 배율(AI 자동 시도율 대비). 1.0=동일, ↑일수록 자주 제안
  userOfferMult: 1.5,
};
// v111: 4번째 인자 st = 팀 세트 도루 보정 {att,succ,cap}. 주자 카드(__st)에서 전달된다.
function stealAttemptPct(spd, battery, isHome, st){
  const b = (typeof battery==='number') ? battery : 55;
  const add = (st&&st.att)||0, cap = (st&&st.cap)||0;
  if(isHome) return Math.max(0, Math.min(STEAL.homeAttMax+cap, STEAL.homeAttBase + STEAL.homeAttSlope*(spd-b) + add));
  return Math.max(0, Math.min(STEAL.attMax+cap, STEAL.attBase + STEAL.attSlope*(spd-b) + add));
}
function stealSuccessPct(spd, battery, isHome, st){
  const b = (typeof battery==='number') ? battery : 55;
  const add = (st&&st.succ)||0, cap = (st&&st.cap)||0;
  if(isHome) return Math.max(STEAL.homeSuccMin, Math.min(STEAL.homeSuccMax+cap, STEAL.homeSuccBase + STEAL.homeSuccSlope*(spd-b) + add));
  return Math.max(STEAL.succMin, Math.min(STEAL.succMax+cap, STEAL.succBase + STEAL.succSlope*(spd-b) + add));
}

// 등급별 훈련 재료 환산 exp (×2 등비)
const TRAIN_EXP = {
  '캐치볼러':5,'동네야구':10,'사회인리거':20,'선출':40,'육성선수':80,
  '퓨처스':160,'1군':320,'올스타':640,'레전드':1280
};

// 등급 구간 스탯 1 상승 비용 (유저캐 훈련)
const STAT_COST = {
  '캐치볼러':5,'동네야구':10,'사회인리거':20,'선출':40,'육성선수':80,
  '퓨처스':160,'1군':320,'올스타':640,'레전드':1280
};

// 일반 카드 콜업 게이지 (현재 등급 → 다음 등급, ×2 가중 적용)
const CALLUP_GAUGE = {
  '캐치볼러':80,'동네야구':160,'사회인리거':320,'선출':1280,
  '육성선수':2560,'퓨처스':10240,'1군':20480,'올스타':81920
};

// 다음 등급 조회
function nextTier(t){ const i=TIER_RANK[t]; return i<TIERS.length-1?TIERS[i+1]:null; }
// 등급 비교 (rank 차이)
function tierRank(t){ return TIER_RANK[t]??-1; }

// ── v2.5: 카드 등급별 색상 (등급명/배지에 적용) ──
// 9개 티어 → 흰·파·녹·노 + 코퍼·실버·골드·플래티넘(실버계열 그라데이션)·다이아(자주계열 그라데이션)
const TIER_COLOR = {
  '캐치볼러':  { bg:'#e8eef5', fg:'#1b2638' },  // 흰색
  '동네야구':  { bg:'#3f9bff', fg:'#04101f' },  // 파란색
  '사회인리거':{ bg:'#2ec46b', fg:'#03140a' },  // 녹색
  '선출':      { bg:'#ffd23c', fg:'#3a2a00' },  // 노란색
  '육성선수':  { bg:'#c8743c', fg:'#1c0d02' },  // 코퍼
  '퓨처스':    { bg:'#8b5cf6', fg:'#ffffff' },  // 보라
  '1군':       { bg:'#e23b3b', fg:'#ffffff' },  // 적색
  '올스타':    { grad:'linear-gradient(135deg,#f6f9fc,#aebccd 42%,#e8eff7 66%,#9fb0c4)', fg:'#1b2330' }, // 플래티넘(실버 그라데이션)
  '레전드':    { grad:'linear-gradient(135deg,#67e8f9,#22d3ee 45%,#a5f3fc 70%,#ecfeff)',  fg:'#063b44' }  // 다이아(시안 그라데이션)
};
function tierColor(t){ return TIER_COLOR[t] || { bg:'#9fb0c4', fg:'#10131a' }; }
// v217 [사용자 지시] 등급명 → 카드 스킨 에셋 키 (에셋 폴더 cards/<key>_frame.svg · <key>_bg.svg, 29-v217-cards.css [data-cskin]).
//   캐치볼러~선출 4종은 첨부 에셋 원본 그대로, 육성선수~레전드 5종은 같은 SVG 구조에 TIER_COLOR 계열 팔레트를
//   넣어 생성했다(docs/CARD_ASSETS.md). 모르는 등급은 캐치볼러 스킨으로 떨어진다.
const TIER_ASSET = {
  '캐치볼러':'catchballer','동네야구':'neighborhood','사회인리거':'amateur','선출':'former_pro',
  '육성선수':'trainee','퓨처스':'futures','1군':'first','올스타':'allstar','레전드':'legend'
};
function tierAssetKey(t){ return TIER_ASSET[t] || 'catchballer'; }
// 등급 배지(카드 우상단)용: 솔리드/그라데이션 배경 + 대비 글자색
function tierBadgeStyle(t){ const c=tierColor(t); return `background:${c.grad||c.bg};color:${c.fg}`; }
// 등급명 텍스트용: 솔리드는 글자색, 그라데이션은 텍스트 클립
function tierTextStyle(t){
  const c=tierColor(t);
  if(c.grad) return `background:${c.grad};-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;color:transparent;font-weight:900`;
  return `color:${c.bg};font-weight:900`;
}
// 콜업 컷신 등급명 배경(클립 텍스트용 원시 배경값)
function tierRawBg(t){ const c=tierColor(t); return c.grad||c.bg; }
// 전술창 상대 투수 정보 패널 (공격 작전 시): 이름(등급색)+구종(숙련도 제외)+스탯
// v54: 커맨드창 3단계(접기/축약/풀)를 위해 상대 정보를 두 블록으로 분리한다.
//   .opp-stat = 상대 투수/타자 스탯(이름·방어력·체력·구종)  → 축약에서 숨김
//   .opp-log  = 상대 노림수(투구·노림 이력)                → 축약에서도 표시
function tacticOppoHTML(statHTML, logHTML){
  const a = statHTML || '', b = logHTML || '';
  if(!a && !b) return '';
  return `<div class="opp-stat">${a}</div><div class="opp-log">${b}</div>`;
}
function oppPitcherInfoHTML(p){
  if(!p) return '';
  ensureRepertoire(p);
  const pitches = p.pitches.map(pt=>`<span class="opp-pchip">${pt.ace?'⭐':''}${pt.type}</span>`).join('');
  const st = typeof p.stamina==='number' ? Math.round(p.stamina) : 100;
  return `<div class="opp-head"><span class="opp-role">상대 투수</span><span class="opp-name" style="${tierTextStyle(p.tier)}">${p.name}</span></div>`
    + `<div class="opp-stats"><span>방어력 <b>${p.def}</b></span><span>체력 <b>${st}%</b></span></div>`
    + `<div class="opp-pitches">${pitches}</div>`;
}
// 전술창 상대 타자 정보 패널 (투수 선택 시): 이름(등급색)+스탯
function oppBatterInfoHTML(b){
  if(!b) return '';
  return `<div class="opp-head"><span class="opp-role">상대 타자</span><span class="opp-name" style="${tierTextStyle(b.tier)}">${b.name}</span></div>`
    + `<div class="opp-stats"><span>공격력 <b>${b.atk}</b></span><span>주력 <b>${b.spd}</b></span></div>`;
}
/* v242 [AI 수싸움 이력 키] 맞대결 기록(G._pitcherLog · G._batterLog)의 키는 여기서만 만든다.
   v241 까지 쓰는 쪽(playHalfLive → playAtBatLive · countBuildup · playEvent)은 복합키
   ('이름#P'+uid · '이름#타순')로 쓰고, AI 가 읽는 두 곳 — aiTactic(투수 성향 읽기) · pickPitch(타자 노림 회피) —
   은 생이름으로 읽어 늘 빈 값이었다(실측: 한 경기 aiTactic 32회 · pickPitch 305회 모두 undefined).
   uid 는 카드 '객체'마다 하나다. 경기 시작 때 두 팀 덱을 따로 복제하므로(05-playback cloneCard),
   두 팀에 같은 카드가 들어 이름·타순이 같아도(동명 선수) 키가 갈린다. 옛 키의 '#P0' 은 _uid 를 어디서도
   넣지 않아 생긴 값이라 두 팀 같은 투수의 기록이 한 키에 섞였다. 투수를 바꾸면 새 객체라 새 키(이번 등판 기록). */
const _mlogUidMap = new WeakMap(); let _mlogUidSeq = 0;
function mlogUid(o){
  if(!o || typeof o!=='object') return 0;
  let u = _mlogUidMap.get(o);
  if(u==null){ u = ++_mlogUidSeq; _mlogUidMap.set(o, u); }
  return u;
}
function pitcherLogKey(p){ return p ? (p.name||'') + '#P' + mlogUid(p) : ''; }
function batterLogKey(b, slot){ return b ? (b.name||'') + '#' + slot + 'u' + mlogUid(b) : ''; }
// 현재 타석(맞대결) 선택 기록 HTML — 공격 시 상대 투수 코스 기록, 수비 시 상대 타자 노림 기록.
// 지금 등판 중인 투수 / 지금 타석에 선 타자의 기록만 표시한다.
// who: 호출 측에서 현재 선수명을 직접 넘기면 전역 변수 갱신 타이밍과 무관하게 정확히 그 선수 기록만 표시.
function matchupLogHTML(forOffense, who){
  const courseChip = (c, idx, type)=>{
    const col = c==='몸쪽'?'#ff8a8a':(c==='바깥쪽'?'#8ad0ff':'#ffe27a');
    const typeTxt = type ? `<span class="mlog-type">${type}</span>` : '';
    return `<span class="mlog-chip" style="color:${col}"><span class="mlog-num">${idx}</span>${c}${typeTxt}</span>`;
  };
  const infoIcon = (kind)=> `<span class="mlog-info" onclick="showMlogTip('${kind}',event)" title="효과 설명">ⓘ</span>`;
  if(forOffense){
    // 공격: 지금 등판 중인 상대 투수가 이 등판에서 실제 던진 구종+코스 이력(누적). 최신이 왼쪽.
    const key = (who!==undefined) ? who : G._curPitcherName;
    const items = (G._pitcherLog && key) ? (G._pitcherLog[key]||[]) : [];
    if(!items.length) return `<div class="mlog"><span class="mlog-h">상대 투수 투구 이력(구종·코스)${infoIcon('pitch')}</span><span class="mlog-empty">아직 없음</span></div>`;
    const chips = items.map((p,i)=>({c:p.course, n:i+1, t:p.type})).reverse().map(o=>courseChip(o.c, o.n, o.t)).join('');
    return `<div class="mlog"><span class="mlog-h">상대 투수 투구 이력(구종·코스)${infoIcon('pitch')} <span class="mlog-cnt">${items.length}구</span></span><span class="mlog-row">${chips}</span></div>`;
  } else {
    // 수비: 지금 타석에 선 상대 타자가 노린 코스 이력(누적). 최신이 왼쪽. (타자는 코스를 노림 — 구종 없음)
    const key = (who!==undefined) ? who : G._curBatterName;
    const items = (G._batterLog && key) ? (G._batterLog[key]||[]) : [];
    if(!items.length) return `<div class="mlog"><span class="mlog-h">상대 타자 노림 이력(코스)${infoIcon('course')}</span><span class="mlog-empty">아직 없음</span></div>`;
    const chips = items.map((c,i)=>({c, n:i+1})).reverse().map(o=>courseChip(o.c, o.n)).join('');
    return `<div class="mlog"><span class="mlog-h">상대 타자 노림 이력(코스)${infoIcon('course')} <span class="mlog-cnt">${items.length}회</span></span><span class="mlog-row">${chips}</span></div>`;
  }
}
// 구종·코스 효과 툴팁: 인포 아이콘 클릭 시 반투명 팝업 표시(우측 상단 X로 닫음).
function showMlogTip(kind, ev){
  if(ev){ ev.stopPropagation(); }
  closeMlogTip();
  const courseRows = `
    <div class="mtip-sec">코스</div>
    <div class="mtip-row"><b style="color:#ff8a8a">몸쪽</b> 땅볼 유도 ↑ · 사구(맞는 공) 위험</div>
    <div class="mtip-row"><b style="color:#ffe27a">한가운데</b> 맞히기 쉬움(안정) · 실투 시 장타 위험</div>
    <div class="mtip-row"><b style="color:#8ad0ff">바깥쪽</b> 헛스윙·삼진 유도 ↑ · 볼넷 위험</div>`;
  const pitchRows = `
    <div class="mtip-sec">구종</div>
    <div class="mtip-row"><b>파워</b>(포심·투심·커터) 삼진 ↑ · 장타 위험</div>
    <div class="mtip-row"><b>브레이킹</b>(슬라이더·커브·슬러브) 삼진 ↑↑ · 볼넷 위험</div>
    <div class="mtip-row"><b>무브먼트</b>(체인지업·포크볼·스플리터) 땅볼 유도 ↑↑ · 장타 위험</div>`;
  const body = kind==='pitch' ? (pitchRows + courseRows) : courseRows;
  const title = kind==='pitch' ? '구종 · 코스 효과' : '코스 효과';
  const el = document.createElement('div');
  el.id = 'mlog-tip';
  el.className = 'mtip';
  el.innerHTML = `<div class="mtip-head"><span>${title}</span><span class="mtip-x" onclick="closeMlogTip()">✕</span></div>${body}`;
  document.body.appendChild(el);
}
function closeMlogTip(){ const e=document.getElementById('mlog-tip'); if(e) e.remove(); }

// ── v2.5: 카드 본체(배경/테두리)를 등급별로 채색 (기존 투수=보라/타자=파랑 대체) ──
const TIER_CARD = {
  '캐치볼러':  { bd:'#d4dce8', bg:'linear-gradient(157deg,#28303d,#141a24)' },
  '동네야구':  { bd:'#4aa3ff', bg:'linear-gradient(157deg,#103663,#06182f)' },
  '사회인리거':{ bd:'#34cf78', bg:'linear-gradient(157deg,#0e3c28,#051f14)' },
  '선출':      { bd:'#ffd23c', bg:'linear-gradient(157deg,#3b3514,#1c1808)' },
  '육성선수':  { bd:'#d6843f', bg:'linear-gradient(157deg,#3a2414,#1c1109)' },
  '퓨처스':    { bd:'#8b5cf6', bg:'linear-gradient(157deg,#241a3e,#120c20)', glow:'#8b5cf6' },
  '1군':       { bd:'#e23b3b', bg:'linear-gradient(157deg,#3a1414,#1c0909)', glow:'#e23b3b' },
  '올스타':    { bd:'#dbe6f2', bg:'linear-gradient(157deg,#2e3a48,#161d28)', glow:'#aebccd' },
  '레전드':    { bd:'#22d3ee', bg:'linear-gradient(157deg,#0c2f38,#06181d)', glow:'#22d3ee' }
};
// v217 [사용자 지시] 도감/덱 카드를 첨부 에셋(프레임·배경 SVG)으로 — 본체 채색은 29-v217-cards.css 의
//   .cd-bg/.cd-frame 레이어가 맡는다. 인라인 background/border-color 는 에셋 배경을 덮으므로 더 이상 내지 않고,
//   등급색을 **커스텀 속성으로만** 넘긴다(에셋이 못 뜰 때의 폴백 그라데이션). 함수명·호출자(cardHTML)는 그대로다.
function cardBodyStyle(t){ const c=TIER_CARD[t]||TIER_CARD['캐치볼러']; return `--tier-bd:${c.bd};--tier-bg:${c.bg}`; }
function tierGlow(t){ const c=TIER_CARD[t]||{}; return c.glow||c.bd||'#ffd24a'; }

// ── 카드 데이터 (v111: 8개 팀 × 10장 = 80종) ──
//  팀 소속(team)·소개문(bio)·투수 구종(pitches)이 마스터 데이터로 승격됐다.
//  구종은 더 이상 genRepertoire() 로 무작위 생성하지 않는다(카드 정체성 고정).
// PITCHERS — 28장 (캐치 4 / 동네 6 / 사회 6 / 선출 4 / 육성 8 = 팀당 1)
const PITCHERS = [
  ["p126","물장사 9단","사회인리거",48,"team_boyak","얼음물 스무 잔을 한 손에 나르는 손목. 힘과 넉살이 모두 프로급이다.",[{type:"포심",arch:"파워",mastery:"C"},{type:"슬라이더",arch:"브레이킹",mastery:"B",ace:true}]],
  ["p127","불맛 조절사","선출",55,"team_boyak","웍의 불꽃을 다루듯 강약을 섞는다. 최고 화력은 마지막 손님용이다.",[{type:"포심",arch:"파워",mastery:"B",ace:true},{type:"투심",arch:"파워",mastery:"B"},{type:"체인지업",arch:"무브먼트",mastery:"C"}]],
  ["p128","비법 육수","육성선수",65,"team_boyak","레시피는 본인 머릿속에만 있다. 결정구 그립은 주방장 특권으로 비공개.",[{type:"포심",arch:"파워",mastery:"B"},{type:"포크볼",arch:"무브먼트",mastery:"A",ace:true},{type:"슬라이더",arch:"브레이킹",mastery:"B"}]],
  ["p116","냉각수","동네야구",33,"team_geopo","달아오른 경기를 식히러 나온다. 가끔 본인이 먼저 끓어서 문제다.",[{type:"포심",arch:"파워",mastery:"C",ace:true},{type:"체인지업",arch:"무브먼트",mastery:"D"}]],
  ["p117","야금야금","사회인리거",44,"team_geopo","야금(冶金) 전공. 타자의 타이밍을 야금야금 갉아먹는 완급의 장인.",[{type:"포심",arch:"파워",mastery:"C"},{type:"체인지업",arch:"무브먼트",mastery:"B",ace:true}]],
  ["p118","고로 반장","선출",54,"team_geopo","고로 앞 30년 내공. 불같은 강속구를 은근한 불씨처럼 아껴 쓴다.",[{type:"포심",arch:"파워",mastery:"B",ace:true},{type:"투심",arch:"파워",mastery:"B"},{type:"포크볼",arch:"무브먼트",mastery:"C"}]],
  ["p131","쇳물 심장","육성선수",68,"team_geopo","심장이 1,500도라는 소문의 파이어볼러. 공도 본인도 식는 법을 아직 못 배웠다.",[{type:"포심",arch:"파워",mastery:"A",ace:true},{type:"투심",arch:"파워",mastery:"B"},{type:"슬라이더",arch:"브레이킹",mastery:"B"}]],
  ["p112","수습 나사","캐치볼러",24,"team_jegu","아직 조이는 법을 배우는 중. 그래도 한가운데만큼은 절대 안 놓친다.",[{type:"포심",arch:"파워",mastery:"C",ace:true},{type:"슬라이더",arch:"브레이킹",mastery:"D"}]],
  ["p113","공차 0.1","동네야구",37,"team_jegu","허용 오차 0.1mm. 공이 존 밖으로 나가면 그날 밤 잠을 못 잔다.",[{type:"포심",arch:"파워",mastery:"C"},{type:"커터",arch:"파워",mastery:"C",ace:true}]],
  ["p114","황금 각도기","선출",56,"team_jegu","슬라이더 각을 도면으로 그려 온다. 심판도 가끔 자로 재 보고 싶어진다.",[{type:"포심",arch:"파워",mastery:"B"},{type:"슬라이더",arch:"브레이킹",mastery:"B",ace:true},{type:"커브",arch:"브레이킹",mastery:"C"}]],
  ["p115","미크론","육성선수",69,"team_jegu","천분의 일 단위로 던진다는 에이스. 포수 미트가 움직인 적이 없다.",[{type:"포심",arch:"파워",mastery:"B"},{type:"커터",arch:"파워",mastery:"B"},{type:"슬라이더",arch:"브레이킹",mastery:"A",ace:true}]],
  ["p105","빗자루 투법","캐치볼러",25,"team_nakyeop","쓸어 담듯 던진다. 다만 존 구석은 청소가 안 된 지 오래다.",[{type:"포심",arch:"파워",mastery:"D"},{type:"포크볼",arch:"무브먼트",mastery:"C",ace:true}]],
  ["p106","물청소 전문","동네야구",35,"team_nakyeop","마운드가 지저분하면 못 던지는 성격. 이닝 사이마다 흙부터 고르고 시작한다.",[{type:"투심",arch:"파워",mastery:"C",ace:true},{type:"체인지업",arch:"무브먼트",mastery:"C"}]],
  ["p107","먼지털이","사회인리거",45,"team_nakyeop","먼지 나게 맞던 시절을 지나 이제는 먼지만 남긴다. 헛스윙 유도가 특기.",[{type:"포심",arch:"파워",mastery:"C"},{type:"슬라이더",arch:"브레이킹",mastery:"B",ace:true}]],
  ["p130","희망 수거함","육성선수",62,"team_nakyeop","팬들이 버린 희망을 모아 마지막 이닝에 나온다는 수호신. 수거함은 올해도 만원이다.",[{type:"포심",arch:"파워",mastery:"B"},{type:"포크볼",arch:"무브먼트",mastery:"A",ace:true},{type:"커브",arch:"브레이킹",mastery:"B"}]],
  ["p121","골든타임","사회인리거",43,"team_saebyeok","아내가 깨기까지 남은 시간에만 전력투구. 마감이 있어야 강해지는 타입.",[{type:"포심",arch:"파워",mastery:"B",ace:true},{type:"체인지업",arch:"무브먼트",mastery:"C"}]],
  ["p122","전직 에이스","선출",58,"team_saebyeok","고교 시절 노히터의 주인공. 구속은 줄었는데 여우짓은 늘었다.",[{type:"포심",arch:"파워",mastery:"C"},{type:"슬라이더",arch:"브레이킹",mastery:"B",ace:true},{type:"체인지업",arch:"무브먼트",mastery:"B"}]],
  ["p132","전설의 자유인","육성선수",63,"team_saebyeok","새벽 리그 10년 무결석 에이스. 정작 집에서는 그 전설을 아무도 모른다.",[{type:"포심",arch:"파워",mastery:"B"},{type:"슬라이더",arch:"브레이킹",mastery:"A",ace:true},{type:"체인지업",arch:"무브먼트",mastery:"B"}]],
  ["p108","견습 기사","캐치볼러",23,"team_jeonmu","면허 딴 지 두 달. 공이 어디로 갈지는 공도 본인도 아직 모른다.",[{type:"포심",arch:"파워",mastery:"D",ace:true},{type:"커브",arch:"브레이킹",mastery:"D"}]],
  ["p109","사다리차 팔","동네야구",36,"team_jeonmu","고층 작업으로 단련된 팔 각도. 공이 위에서 뚝 떨어진다는 평이다.",[{type:"포심",arch:"파워",mastery:"C"},{type:"포크볼",arch:"무브먼트",mastery:"C",ace:true}]],
  ["p110","완충재","사회인리거",47,"team_jeonmu","급한 불은 일단 감싸고 본다. 실점 위기 등판이 취미이자 특기다.",[{type:"투심",arch:"파워",mastery:"C"},{type:"체인지업",arch:"무브먼트",mastery:"B",ace:true}]],
  ["p111","마지막 에이스","육성선수",66,"team_jeonmu","다 떠나고 남은 마지막 작품. 구단은 이번엔 진짜 안 보낸다고 했다. 작년에도 했던 말이다.",[{type:"포심",arch:"파워",mastery:"B"},{type:"슬라이더",arch:"브레이킹",mastery:"A",ace:true},{type:"체인지업",arch:"무브먼트",mastery:"B"}]],
  ["p102","하청의 하청","동네야구",34,"team_wangjo","원청이 시키는 대로 던진다. 볼배합 결정권은 없지만 납기 하나는 칼같이 지킨다.",[{type:"투심",arch:"파워",mastery:"C",ace:true},{type:"체인지업",arch:"무브먼트",mastery:"C"}]],
  ["p103","연봉협상가","사회인리거",46,"team_wangjo","마운드에서도 밀당을 한다. 유리한 카운트가 아니면 절대 승부하지 않는다.",[{type:"포심",arch:"파워",mastery:"B",ace:true},{type:"슬라이더",arch:"브레이킹",mastery:"C"}]],
  ["p129","계약금 100억","육성선수",67,"team_wangjo","기자회견만 세 번 한 초특급 유망주 투수. 1군 타자를 아직 못 만나 봤는데 광고는 네 편 찍었다.",[{type:"포심",arch:"파워",mastery:"B"},{type:"커터",arch:"파워",mastery:"A",ace:true},{type:"슬라이더",arch:"브레이킹",mastery:"B"}]],
  ["p123","경로당 신인","캐치볼러",26,"team_yadeokri","일흔둘, 팀 공식 신인. 공은 느려도 신인왕 욕심만큼은 진심이다.",[{type:"포심",arch:"파워",mastery:"D"},{type:"커브",arch:"브레이킹",mastery:"C",ace:true}]],
  ["p124","밭일 어깨","동네야구",38,"team_yadeokri","경운기 없던 시절부터 밭을 갈던 어깨. 공 끝이 흙내 나게 묵직하다.",[{type:"투심",arch:"파워",mastery:"C",ace:true},{type:"포크볼",arch:"무브먼트",mastery:"C"}]],
  ["p125","느림의 미학","육성선수",64,"team_yadeokri","최고 구속은 비밀. 타이밍을 뺏는 데 스피드건은 필요 없다는 주의다.",[{type:"포심",arch:"파워",mastery:"B"},{type:"체인지업",arch:"무브먼트",mastery:"A",ace:true},{type:"커브",arch:"브레이킹",mastery:"B"}]],
].map(([id,name,tier,def,team,bio,pitches])=>({id,name,tier,def,team,bio,pitches,em:'⚾',type:'pitcher'}));

// BATTERS — 52장 (캐치 12 / 동네 14 / 사회 10 / 선출 12 / 육성 4)
//  팀마다 [컨택형(atk-spd>=3) / 밸런스형 / 준족형(spd-atk>=3)] 이 최소 1장씩 존재한다.
const BATTERS = [
  ["b146","오픈발 3일","캐치볼러",25,25,"team_boyak","개업 효과는 딱 사흘. 타격감도 시즌 첫 사흘이 최고점이었다."],
  ["b147","서비스 안주","캐치볼러",22,29,"team_boyak","시키지도 않았는데 나간다. 대타든 대주자든 일단 나가고 보는 성격."],
  ["b148","브레이크타임","동네야구",37,33,"team_boyak","오후 3시부터 5시까지만 강하다. 하필 경기가 늘 그 시간에 잡힌다."],
  ["b149","정량의 사나이","동네야구",34,34,"team_boyak","리뷰가 뭐라 하든 양은 안 늘린다. 스트라이크존도 딱 정량만 지킨다."],
  ["b150","단골 몰이꾼","사회인리거",47,43,"team_boyak","지나가는 손님도 자리에 앉힌다. 지나가는 공도 일단 배트에 앉힌다."],
  ["b151","웍질 스윙","선출",55,53,"team_boyak","웍 돌리던 손목 스냅이 그대로 스윙이 됐다. 참기름 향이 난다는 증언이 있다."],
  ["b152","별점 5.0","육성선수",64,63,"team_boyak","맛도 스윙도 별 다섯 개. 악명 높은 별점 테러범도 이 타격엔 5점을 줬다."],
  ["b126","용광로 견학생","캐치볼러",27,22,"team_geopo","견학 왔다가 눌러앉았다. 아직은 쇳물보다 몸이 먼저 식는 단계다."],
  ["b127","쇳가루 알레르기","캐치볼러",23,28,"team_geopo","공장 체질이 아니라 밖에서 뛰는 담당. 재채기하다가도 1루는 간다."],
  ["b128","함마질 3년","동네야구",38,31,"team_geopo","함마 소리로 박자를 배웠다. 스윙에서 쇳소리가 난다는 목격담이 있다."],
  ["b129","쇠망치 소년","동네야구",36,35,"team_geopo","생일 선물로 배트 대신 망치를 받고 자랐다. 결과적으로 차이가 없었다."],
  ["b130","단조 전문가","사회인리거",48,41,"team_geopo","두들겨서 모양을 만드는 직업. 몸쪽 공을 두들기는 게 본업이자 부업."],
  ["b131","천장 수리비","선출",59,55,"team_geopo","실내 훈련장 천장을 네 번 뚫었다. 수리비가 연봉보다 많이 나온다."],
  ["b120","불량 검수원","캐치볼러",25,26,"team_jegu","나쁜 공은 절대 안 친다. 좋은 공도 가끔 안 쳐서 그게 문제다."],
  ["b121","야근 측정반","동네야구",35,34,"team_jegu","퇴근 전 그날 스윙 궤적을 리포트로 쓴다. 결론은 늘 '보완 필요'다."],
  ["b122","도면대로","사회인리거",46,43,"team_jegu","설계도에 그린 코스만 노린다. 도면에 없는 공에는 방망이가 안 나간다."],
  ["b123","품질보증서","사회인리거",44,47,"team_jegu","출루하면 환불 불가. 1루 도착 보증 기간은 평생이라고 적혀 있다."],
  ["b124","규격 외 인간","선출",57,52,"team_jegu","정밀의 회사에서 유일한 오차. 스윙은 투박한데 결과가 늘 규격을 넘는다."],
  ["b125","오차범위 밖","육성선수",64,61,"team_jegu","측정기가 포기한 타구 속도. 공장 규격 밖이라 출하가 안 될 뻔했다."],
  ["b107","새벽 미화원","캐치볼러",24,27,"team_nakyeop","첫차보다 먼저 출근한다. 1루까지 가는 길만큼은 리그에서 제일 부지런하다."],
  ["b108","은행나무 원수","동네야구",36,33,"team_nakyeop","가을 은행잎에 원한이 있다. 노란 게 날아오면 일단 후려치고 본다."],
  ["b109","재활용 수거왕","동네야구",33,38,"team_nakyeop","버려진 기회를 주워 담는 재주. 빗맞은 타구도 어떻게든 살려 나간다."],
  ["b110","리어카 4번타자","사회인리거",47,42,"team_nakyeop","리어카 끌던 어깨로 친다. 오르막길에서 단련된 하체는 덤이다."],
  ["b111","가을의 사나이","선출",54,56,"team_nakyeop","팀에서 유일하게 가을에 바쁘다. 낙엽 청소 때문이지만 본인은 큰 경기 체질이라 우긴다."],
  ["b112","만년 유망주","선출",58,54,"team_nakyeop","10년째 '내년이 기대되는 선수'로 불린다. 올해도 어김없이 기대를 받는 중이다."],
  ["b133","현관문 닌자","캐치볼러",23,27,"team_saebyeok","소리 없이 나가는 기술만 10년째. 도루 스타트가 발소리부터 다르다."],
  ["b134","핑계 제조기","동네야구",38,32,"team_saebyeok","낚시, 세차, 조기 축구. 오늘의 알리바이에 야구만 없으면 된다."],
  ["b135","장바구니 알리바이","사회인리거",44,45,"team_saebyeok","계란 한 판 사 오는 데 네 시간. 장바구니 안에는 글러브가 들어 있다."],
  ["b136","결혼 전 4번","선출",58,51,"team_saebyeok","결혼 전엔 진짜 4번이었다. 증거 영상은 화질이 나쁘지만 스윙은 그대로다."],
  ["b138","각서 12장","육성선수",65,62,"team_saebyeok","이번이 진짜 마지막이라는 각서만 열두 장. 열세 장째를 쓰러 오늘도 나왔다."],
  ["b155","새벽 알람 5개","캐치볼러",24,25,"team_saebyeok","네 개까지는 끄고 다섯 번째에 일어난다. 타격감도 다섯 번째 타석쯤 깨어난다."],
  ["b156","이불 탈출","동네야구",31,39,"team_saebyeok","이불의 인력을 이겨낸 사나이. 1루 리드 폭이 이불 밖 세상만큼 넓다."],
  ["b114","박스 접는 남자","캐치볼러",25,24,"team_jeonmu","하루 박스 800개 접는 손. 손목 스냅 하나는 선출급이라는 소문이 있다."],
  ["b115","에어캡 수집가","동네야구",35,35,"team_jeonmu","뽁뽁이를 터뜨리며 멘탈을 지킨다. 만루 상황에서도 손끝이 안 떨린다."],
  ["b116","이삿날 장정","동네야구",34,39,"team_jeonmu","5층 계단 냉장고 운반 출신. 베이스 사이는 평지라 시시하다고 말한다."],
  ["b117","포장의 달인","사회인리거",48,42,"team_jeonmu","어떤 타구든 안전하게 보낸다. 파울로 포장하며 버티는 끈질김이 일품."],
  ["b118","떠날 준비","선출",57,54,"team_jeonmu","짐 싸는 속도 리그 1위. 올겨울 FA라는 소문에 팬들이 미리 울고 있다."],
  ["b119","5톤 어깨","선출",53,57,"team_jeonmu","5톤 트럭 짐칸을 혼자 채우는 어깨. 야수로 쓰기 아까운 송구라는 평."],
  ["b101","회장님 조카","캐치볼러",26,23,"team_wangjo","낙하산 계보의 다른 축. 그래도 삼촌보다는 스윙이 낫다는 게 스카우트팀 공식 입장이다."],
  ["b102","골프접대왕","동네야구",37,32,"team_wangjo","본업은 접대 골프. 스윙 궤적이 드라이버라 공이 뜨면 일단 멀리 간다."],
  ["b103","법인카드 요정","동네야구",34,37,"team_wangjo","결제는 빠르고 발은 더 빠르다. 회식 자리도 1루도 남들보다 먼저 도착한다."],
  ["b104","이적료 폭탄","사회인리거",46,45,"team_wangjo","몸값 얘기가 나올 때마다 타율이 오른다. 프런트가 가장 무서워하는 유형이다."],
  ["b105","돈방망이","선출",59,54,"team_wangjo","배트가 순금이라는 소문이 있다. 본인은 부정하지 않고 씩 웃기만 한다."],
  ["b153","FA 싹쓸이","선출",56,55,"team_wangjo","겨울마다 팀을 옮겨 봐서 어느 덕아웃도 초면이 아니다. 명함 지갑이 배팅 장갑보다 두껍다."],
  ["b154","낙하산 3세","캐치볼러",27,21,"team_wangjo","회장 손자. 입단 테스트는 없었다. 스윙은 느리지만 타석 매너 하나는 이사회급이라는 평."],
  ["b139","이장님 픽","캐치볼러",26,22,"team_yadeokri","이장님이 마을 방송으로 직접 영입했다. 마을 방송은 거절이 불가능하다."],
  ["b140","청년회 막내","동네야구",32,39,"team_yadeokri","쉰여덟, 팀에서 제일 어려서 주루 전담이다. 무릎보다 책임감으로 뛴다."],
  ["b141","왕년 타격왕","사회인리거",48,40,"team_yadeokri","면 대회 3연패의 주인공. 트로피는 마을회관에, 폼은 아직 몸에 있다."],
  ["b142","마을회관 벽","사회인리거",45,44,"team_yadeokri","공이 오면 일단 몸으로 막고 본다. 마을회관 벽보다 튼튼하다는 평이다."],
  ["b143","환갑 슬러거","선출",59,51,"team_yadeokri","환갑잔치 대신 홈런 더비를 열었다. 그날 참석자 전원이 공을 주웠다."],
  ["b144","짬에서 나온 수","선출",54,55,"team_yadeokri","수비 위치를 반 발 먼저 옮긴다. 이유를 물으면 '짬'이라고만 답한다."],
  ["b145","야덕리 전설","육성선수",64,62,"team_yadeokri","면 단위 야구 40년의 살아 있는 기록. 마을 입구 벽화의 주인공이다."],
].map(([id,name,tier,atk,spd,team,bio])=>({id,name,tier,atk,spd,team,bio,pos:'타자',em:'⚾',type:'batter'}));

const ALL_CARDS = [...PITCHERS,...BATTERS];

// ════════════ 팀 마스터 (v111) ════════════
//  세트 효과: 같은 팀 카드를 편성 7장(선발1+불펜2+타자4) 중 3장/5장 모으면 발동.
//  중첩 규칙 = nested: 5장이면 3세트와 5세트가 동시 적용된다. 서로 다른 팀의 3세트도 함께 발동.
//  scope: 'team_cards'=해당 팀 카드에만 / 'deck'=우리 덱 전체 / 'opponent'=상대 팀에 적용.
const TEAMS = [
  {
    "team_id": "team_wangjo",
    "short": "왕조",
    "emblem": "assets/emblem-wangjo.png",
    "name": "왕조건설",
    "tagline": "이 바닥 우승, 저희가 시공합니다",
    "description": "돈으로 안 되는 게 없다는 걸 증명하려고 창단했다. 스타는 사 오면 되고 우승은 지으면 된다. 다만 구단 역사관은 아직 전시품이 없어서 우승 조감도만 걸려 있다.",
    "set_bonus_3": {
      "text": "스타 군단: 팀 카드 공격력 +2, 방어력 +1",
      "effect": {
        "kind": "stat",
        "value": {
          "atk": 2,
          "def": 1
        },
        "scope": "team_cards"
      }
    },
    "set_bonus_5": {
      "text": "우승 DNA: 경기 시작 시 아군 사기 1단계 상승",
      "effect": {
        "kind": "morale",
        "value": {
          "start_stage": 1
        },
        "scope": "deck"
      }
    },
    "color_primary": "#d4af37",
    "color_secondary": "#16181d",
    "ip_risk_note": "'재벌 구단' 유형만 차용. 실존 대기업·건설사·과거 구단명, 연고지·엠블럼·유니폼 색조합 표지는 의도적으로 미사용."
  },
  {
    "team_id": "team_nakyeop",
    "short": "낙엽",
    "emblem": "assets/emblem-nakyeop.png",
    "name": "낙엽동환경미화단",
    "tagline": "낙엽도 희망도, 쓸어 담습니다",
    "description": "낙엽동 미화원들의 팀. 매년 가을 낙엽은 저희가 다 줍는데 정작 가을야구는 20년째 못 줍고 있다. 민원은 구청 말고 프런트로 넣어 달라는 현수막을 직접 걸었다.",
    "set_bonus_3": {
      "text": "미화단 근성: 팀 카드 공격력 +1, 방어력 +1, 주력 +8",
      "effect": {
        "kind": "stat",
        "value": {
          "atk": 1,
          "spd": 8,
          "def": 1
        },
        "scope": "team_cards"
      }
    },
    "set_bonus_5": {
      "text": "눈야구: 팀 타자 출루 판정 +2.4",
      "effect": {
        "kind": "onbase",
        "value": {
          "threshAdj": 2.4
        },
        "scope": "team_cards"
      }
    },
    "color_primary": "#8a5a2b",
    "color_secondary": "#d97b29",
    "ip_risk_note": "'만년 하위권+충성 팬덤' 유형만 차용. '가을 낙엽'은 특정 구단에 귀속되지 않은 일반 팬 자조 표현이며 실존 구단·응원 문화의 고유 표지 미사용."
  },
  {
    "team_id": "team_jeonmu",
    "short": "전무",
    "emblem": "assets/emblem-jeonmu.png",
    "name": "전무포장이사",
    "tagline": "여기 왔다 하면 다들 커져서 나갑니다",
    "description": "육성은 리그 최고. 다 키워놓으면 FA로 떠나 남는 선수가 전무하다. 이별에 익숙해졌다고 말하면서 매년 겨울 운다. 구단 달력은 12월이 제일 얇다.",
    "set_bonus_3": {
      "text": "유망주 체력: 팀 카드 방어력 +1, 주력 +16",
      "effect": {
        "kind": "stat",
        "value": {
          "spd": 16,
          "def": 1
        },
        "scope": "team_cards"
      }
    },
    "set_bonus_5": {
      "text": "지치지 않는 젊음: 팀 투수 체력 소모 감소",
      "effect": {
        "kind": "stamina",
        "value": {
          "per_ab_cost": -1,
          "power_pitch_cost": -4
        },
        "scope": "team_cards"
      }
    },
    "color_primary": "#0f7a5c",
    "color_secondary": "#ffe08a",
    "ip_risk_note": "'육성 명가·FA 유출' 유형만 차용. 팀명은 직급 전무(專務)+이사(理事)와 '전무(全無)' 중의 말장난이며, 실존 구단·군 스포츠단·이사업체 상호 표지는 미사용."
  },
  {
    "team_id": "team_jegu",
    "short": "제구",
    "emblem": "assets/emblem-jegu.png",
    "name": "제구정밀",
    "tagline": "스트라이크존 안에서만 놉니다",
    "description": "존을 지배한다는 사훈답게 볼넷을 내주면 사내 반성문을 쓴다. 반성문 용지는 A4가 아니라 스트라이크존 실물 크기. 회사 간판도 자로 잰 듯 정중앙에 걸려 있다.",
    "set_bonus_3": {
      "text": "칼제구: 팀 카드 방어력 +3",
      "effect": {
        "kind": "stat",
        "value": {
          "def": 3
        },
        "scope": "team_cards"
      }
    },
    "set_bonus_5": {
      "text": "존 지배: 상대 타자 출루 판정 -2",
      "effect": {
        "kind": "onbase",
        "value": {
          "threshAdj": -2.0
        },
        "scope": "opponent"
      }
    },
    "color_primary": "#1e3a5f",
    "color_secondary": "#b8c4d0",
    "ip_risk_note": "'투수 왕국' 유형만 차용. 실존 구단·정밀공업 기업·특정 투수의 식별 표지 미사용."
  },
  {
    "team_id": "team_geopo",
    "short": "거포",
    "emblem": "assets/emblem-geopo.png",
    "name": "거포제철",
    "tagline": "맞으면 넘어갑니다, 안 맞아서 문제죠",
    "description": "삼진 셋과 홈런 하나면 남는 장사라는 계산으로 야구한다. 실내 훈련장 천장 수리비가 구단 운영비보다 많이 나온다. 전광판에 번트 칸은 애초에 만들지 않았다.",
    "set_bonus_3": {
      "text": "일단 후려친다: 팀 카드 공격력 +3",
      "effect": {
        "kind": "stat",
        "value": {
          "atk": 3
        },
        "scope": "team_cards"
      }
    },
    "set_bonus_5": {
      "text": "용광로 타선: 팀 타자 장타 판정 +1.5",
      "effect": {
        "kind": "slug",
        "value": {
          "scoreAdj": 1.5
        },
        "scope": "team_cards"
      }
    },
    "color_primary": "#ff5a1f",
    "color_secondary": "#4a4f57",
    "ip_risk_note": "'홈런 공장' 유형만 차용. 실존 제철 기업·구단·특정 거포의 식별 표지 미사용."
  },
  {
    "team_id": "team_saebyeok",
    "short": "새벽",
    "emblem": "assets/emblem-saebyeok.png",
    "name": "자유남편새벽야구단",
    "tagline": "해 뜨기 전까지만 자유입니다",
    "description": "해 뜨기 전 두 시간, 세상에서 제일 자유로운 남편들의 리그. 홈에서 미끄러지면 그대로 귀가해 자는 척한다. 단체 대화방 이름은 위장을 위해 «새벽 등산»이다.",
    "set_bonus_3": {
      "text": "귀가 시간 임박: 팀 카드 공격력 +1, 주력 +16",
      "effect": {
        "kind": "stat",
        "value": {
          "atk": 1,
          "spd": 16
        },
        "scope": "team_cards"
      }
    },
    "set_bonus_5": {
      "text": "혼란 전염: 상대 수비 실책률 +1.5%p",
      "effect": {
        "kind": "error",
        "value": {
          "opp_error_pct": 1.5
        },
        "scope": "opponent"
      }
    },
    "color_primary": "#3b3f8f",
    "color_secondary": "#c6ff42",
    "ip_risk_note": "'사회인 새벽 야구' 일반 유형만 차용. 실존 동호회·단체명·리그 표지 미사용."
  },
  {
    "team_id": "team_yadeokri",
    "short": "야덕",
    "emblem": "assets/emblem-yadeokri.png",
    "name": "야덕리청년회",
    "tagline": "마을 최연소 팀, 평균 예순하나",
    "description": "야덕리 청년회 소속. 막내가 쉰여덟이라 마을에서는 아직 애들 취급이다. 발은 느려졌지만 타구 방향은 치기 전에 알고, 경기 후 회식은 20년째 같은 감자탕집이다.",
    "set_bonus_3": {
      "text": "몸이 기억한다: 팀 카드 방어력 +2, 공격력 +1",
      "effect": {
        "kind": "stat",
        "value": {
          "atk": 1,
          "def": 2
        },
        "scope": "team_cards"
      }
    },
    "set_bonus_5": {
      "text": "노련한 수비 위치: 아군 수비 병살 유도 +10%p",
      "effect": {
        "kind": "error",
        "value": {
          "own_dp_pct": 10
        },
        "scope": "deck"
      }
    },
    "color_primary": "#7a2434",
    "color_secondary": "#c9a25e",
    "ip_risk_note": "'은퇴 선수·노장 군단' 유형만 차용. '야덕리'는 가공의 마을 지명이며 특정 실존 선수·구단·지역을 지시하지 않음."
  },
  {
    "team_id": "team_boyak",
    "short": "보약",
    "emblem": "assets/emblem-boyak.png",
    "name": "바른청년열정인생보약야구단",
    "tagline": "야구는 보약, 리뷰는 사양합니다",
    "description": "젊은 요식업 사장님들이 보약 같은 야구의 중독성에 빠져 만든 야구단. 묘하게 가격에 비해 음식 양이 적은 느낌...[삭제된 리뷰입니다]",
    "set_bonus_3": {
      "text": "열정 하나로: 팀 카드 주력 +24",
      "effect": {
        "kind": "stat",
        "value": {
          "spd": 24
        },
        "scope": "team_cards"
      }
    },
    "set_bonus_5": {
      "text": "배달은 직접 뜁니다: 도루 시도 +5%p, 성공 +10%p",
      "effect": {
        "kind": "steal",
        "value": {
          "att_pct": 5,
          "succ_pct": 10,
          "cap_lift": 5
        },
        "scope": "team_cards"
      }
    },
    "color_primary": "#12b5cb",
    "color_secondary": "#f4f9fb",
    "ip_risk_note": "'신생·자영업자 구단' 유형만 차용. 소개문은 사용자 확정 원안이며 실존 업체·플랫폼·리뷰 서비스 표지 미사용."
  }
];
const TEAM_BY_ID = {}; TEAMS.forEach(t=>{ TEAM_BY_ID[t.team_id]=t; });
function teamById(id){ return TEAM_BY_ID[id] || null; }
function teamShort(id){ const t=teamById(id); return t?(t.short||t.name.slice(0,2)):''; }
function teamEmblem(id){ const t=teamById(id); return t&&t.emblem ? t.emblem : ''; }
// 구단 엠블럼 마크업. 전용 아트(PNG)가 있으면 이미지를, 없으면 절차적 SVG 방패를 쓴다.
function teamEmblemHTML(teamId, size){
  const src=teamEmblem(teamId);
  if(!src) return teamEmblemSVG(teamId, size);
  const s=size||48;
  return '<img class="temb-img" src="'+src+'" width="'+s+'" height="'+s+'" alt="">';   // lazy 미사용: 8장뿐이고 병합본에선 base64 인라인이라 지연 로드가 화면 깜빡임만 만든다
}
// 팀 컬러를 '텍스트'에 쓸 때 쓰는 보정색.
//  제구정밀(#1e3a5f)·자유남편새벽야구단(#3b3f8f)·야덕리청년회(#7a2434) 처럼 어두운 원색은
//  짙은 남색 배경(#0b2450) 위에서 거의 읽히지 않는다. 상대 휘도가 기준 미만이면
//  HSL 명도를 끌어올려 대비를 확보한다. 면적 요소(엠블럼·게이지·테두리)는 원색을 그대로 쓴다.
function _hexRGB(h){ const x=String(h||'').replace('#',''); const v=x.length===3
  ? x.split('').map(c=>parseInt(c+c,16)) : [parseInt(x.slice(0,2),16),parseInt(x.slice(2,4),16),parseInt(x.slice(4,6),16)];
  return v.map(n=>isNaN(n)?0:n); }
function _lum(rgb){ const a=rgb.map(v=>{ v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055,2.4); });
  return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2]; }
function teamTextColor(id){
  const t=teamById(id); if(!t) return '#a9c0df';
  const rgb=_hexRGB(t.color_primary);
  if(_lum(rgb) >= 0.22) return t.color_primary;         // 이미 충분히 밝다
  // HSL 로 바꿔 명도만 68% 로 올린다(색상·채도 유지 = 구단 정체성 보존)
  const [r,g,b2]=rgb.map(v=>v/255);
  const mx=Math.max(r,g,b2), mn=Math.min(r,g,b2), d=mx-mn;
  let h=0; if(d){ h = mx===r ? ((g-b2)/d+(g<b2?6:0)) : mx===g ? ((b2-r)/d+2) : ((r-g)/d+4); h*=60; }
  const l=0.68, sat=Math.max(0.42, d ? d/(1-Math.abs(2*((mx+mn)/2)-1)||1) : 0);
  const c=(1-Math.abs(2*l-1))*Math.min(1,sat), x=c*(1-Math.abs((h/60)%2-1)), m=l-c/2;
  let rr,gg,bb;
  if(h<60){rr=c;gg=x;bb=0;} else if(h<120){rr=x;gg=c;bb=0;} else if(h<180){rr=0;gg=c;bb=x;}
  else if(h<240){rr=0;gg=x;bb=c;} else if(h<300){rr=x;gg=0;bb=c;} else {rr=c;gg=0;bb=x;}
  const to=v=>('0'+Math.round((v+m)*255).toString(16)).slice(-2);
  return '#'+to(rr)+to(gg)+to(bb);
}
// 팀 엠블럼 — 전용 아트가 나오기 전까지 팀 컬러 2색 + 약칭으로 그리는 절차적 방패.
//  size: px. inline SVG 라 등급색·팀색과 함께 어느 배경에서도 또렷하다.
function teamEmblemSVG(teamId, size){
  const t=teamById(teamId); if(!t) return '';
  const s=size||48, uid='em'+teamId.replace(/[^a-z0-9]/gi,'');
  return '<svg class="temb" width="'+s+'" height="'+s+'" viewBox="0 0 48 48" aria-hidden="true">'
   + '<defs><linearGradient id="'+uid+'" x1="0" y1="0" x2="0" y2="1">'
   +   '<stop offset="0" stop-color="'+t.color_primary+'"/>'
   +   '<stop offset="1" stop-color="'+t.color_secondary+'"/></linearGradient></defs>'
   + '<path d="M24 2 L44 9 L44 26 Q44 40 24 46 Q4 40 4 26 L4 9 Z" fill="url(#'+uid+')" stroke="rgba(0,0,0,.55)" stroke-width="2"/>'
   + '<path d="M24 6 L40 11 L40 26 Q40 37 24 42 Q8 37 8 26 L8 11 Z" fill="none" stroke="rgba(255,255,255,.35)" stroke-width="1.5"/>'
   + '<circle cx="24" cy="20" r="7.5" fill="rgba(255,255,255,.92)" stroke="rgba(0,0,0,.45)" stroke-width="1.2"/>'
   + '<path d="M19 15.5 Q24 20 19 24.5 M29 15.5 Q24 20 29 24.5" fill="none" stroke="#c8323c" stroke-width="1.3"/>'
   + '<text x="24" y="37" text-anchor="middle" font-size="10" font-weight="900" fill="#fff"'
   +   ' stroke="rgba(0,0,0,.6)" stroke-width="2.4" paint-order="stroke">'+teamShort(teamId)+'</text>'
   + '</svg>';
}

// ════════════ 랭크 티어 (v114) ════════════
//  승점(points2) 구간과 티어 엠블럼·혜택을 한 표로 모은다.
//  [주의] bonus 는 v114 에서 새로 도입한 값이다. v113 까지 티어는 표시 전용이었고
//  경기 보상은 승 250 / 무 100 / 패 50 고정이었다. 아래 배율은 제안값이며 확정 전이다.
//  v239: 승점 구간(lo · hi)의 출처는 src/01-rank.js 의 RANK_TIERS 다 — 그 파일이 실릴 때 아래 lo · hi 를 다시 채운다
//  (여기 숫자는 읽는 사람을 위한 사본이다. 두 곳이 다르면 verify_v239 R1 이 운다).
const TIER_TABLE = [
  {name:'아이언',   lo:0,    hi:100,  icon:'assets/tier-iron.png',   cls:'tier-iron',   bonus:1.00},
  {name:'브론즈',   lo:100,  hi:250,  icon:'assets/tier-bronze.png', cls:'tier-bronze', bonus:1.05},
  {name:'실버',     lo:250,  hi:450,  icon:'assets/tier-silver.png', cls:'tier-silver', bonus:1.10},
  {name:'골드',     lo:450,  hi:700,  icon:'assets/tier-gold.png',   cls:'tier-gold',   bonus:1.15},
  {name:'플래티넘', lo:700,  hi:1000, icon:'assets/tier-plat.png',   cls:'tier-plat',   bonus:1.20},
  {name:'다이아몬드',lo:1000, hi:1400, icon:'assets/tier-dia.png',    cls:'tier-dia',    bonus:1.25},
  {name:'챌린저',   lo:1400, hi:null, icon:'assets/tier-chal.png',   cls:'tier-chal',   bonus:1.30}
];
function tierInfo(name){ return TIER_TABLE.find(t=>t.name===name) || TIER_TABLE[0]; }
function tierIcon(name){ return tierInfo(name).icon; }
function tierBonus(name){ return tierInfo(name).bonus; }
// 경기 보상에 티어 배율을 적용한다(내림).
function applyTierBonus(base, name){ return Math.floor(base * tierBonus(name)); }
function teamName(id){ const t=teamById(id); return t?t.name:''; }
/* v168: 구단색 '위에' 얹는 글자색.
   ⚠ teamTextColor() 와 용도가 다르다. 그쪽은 '어두운 배경 위의 구단색 글자'를 만드는
     함수라, 구단색 배경 위에 그대로 쓰면 글자색 = 배경색이 되어 사라진다
     (실측: 왕조 #d4af37 · 보약 #12b5cb · 거포 #ff5a1f 캡슐의 글자가 보이지 않았다).
   WCAG 상대휘도로 흰색·먹색 중 대비가 큰 쪽을 고른다. */
function _srgbLin(v){ v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }
function _relLum(hex){
  const [r,g,b] = _hexRGB(hex);
  return 0.2126*_srgbLin(r) + 0.7152*_srgbLin(g) + 0.0722*_srgbLin(b);
}
function teamOnColor(id){
  const t = teamById(id); if(!t) return '#ffffff';
  const L = _relLum(t.color_primary);
  const cWhite = 1.05 / (L + 0.05);            // 흰 글자 대비
  const cDark  = (L + 0.05) / (0.0233 + 0.05); // 먹색(#0b1220) 대비
  return cDark > cWhite ? '#0b1220' : '#ffffff';
}

// v168: 도감 카드용 2글자 축약. 구단명이 길어 카드(130px) 안에서는 전체명을 못 쓴다.
//   '○○야구단/구단/청년회' 같은 접미사를 떼고 앞 2글자를 취한다.
function teamShort(id){
  const t = teamById(id); if(!t) return '';
  if(t.short) return t.short;                       // 데이터에 축약이 있으면 우선
  let n = String(t.name||'').replace(/\s+/g,'');
  n = n.replace(/(야구단|야구회|청년회|구단|팀)$/,'');
  return n.slice(0,2) || String(t.name||'').slice(0,2);
}
function teamColor(id){ const t=teamById(id); return t?t.color_primary:'#9fb0c4'; }

// 편성 카드 배열 → 팀별 보유 수.
//  유저캐릭터는 무소속이라 기본적으로 세트에서 제외된다. 다만 v112 부터
//  상점에서 산 '구단 AD카드'를 장착한 상태로 덱에 넣으면 그 구단 카드 1장으로 계산한다.
//  (장착은 한 번에 하나만 유효 — G.player.adActive)
function teamCounts(cards){
  const m={};
  let adTeam=null;
  try{ if(G && G.player && G.player.adActive && (G.player.adCards||[]).includes(G.player.adActive)) adTeam=G.player.adActive; }catch(e){}
  (cards||[]).forEach(c=>{
    if(!c) return;
    if(c.type==='userchar'){ if(adTeam) m[adTeam]=(m[adTeam]||0)+1; return; }
    if(c.team) m[c.team]=(m[c.team]||0)+1;
  });
  return m;
}
// 발동 세트 목록 → [{team_id,name,count,tiers:[3,5],bonuses:[...]}]
function activeSets(cards){
  const m=teamCounts(cards), out=[];
  for(const tid in m){
    const t=teamById(tid); if(!t) continue;
    const n=m[tid], tiers=[], bonuses=[];
    if(n>=3){ tiers.push(3); bonuses.push(t.set_bonus_3); }
    if(n>=5){ tiers.push(5); bonuses.push(t.set_bonus_5); }   // 중첩: 3세트와 동시 발동
    if(tiers.length) out.push({team_id:tid,name:t.name,count:n,tiers,bonuses,color:t.color_primary});
  }
  return out.sort((a,b)=>b.count-a.count);
}
// 발동 세트 → 엔진이 쓰는 보정 묶음. 카드 단위(byTeam)와 덱 단위(deck/opponent)를 분리한다.
function setMods(cards){
  const mods={ stat:{}, onbase:{}, slug:{}, steal:{}, stamina:{}, oppOnbase:0, oppError:0, ownDP:0, moraleStart:0, sets:[] };
  const sets=activeSets(cards);
  mods.sets=sets;
  sets.forEach(s=>{
    s.bonuses.forEach(b=>{
      const e=b&&b.effect; if(!e) return;
      const v=e.value||{}, tid=s.team_id;
      if(e.kind==='stat'){
        const o=mods.stat[tid]||(mods.stat[tid]={atk:0,def:0,spd:0});
        o.atk+=v.atk||0; o.def+=v.def||0; o.spd+=v.spd||0;
      } else if(e.kind==='onbase'){
        if(e.scope==='opponent') mods.oppOnbase += v.threshAdj||0;
        else mods.onbase[tid]=(mods.onbase[tid]||0)+(v.threshAdj||0);
      } else if(e.kind==='slug'){
        mods.slug[tid]=(mods.slug[tid]||0)+(v.scoreAdj||0);
      } else if(e.kind==='steal'){
        const o=mods.steal[tid]||(mods.steal[tid]={att:0,succ:0,cap:0});
        o.att+=v.att_pct||0; o.succ+=v.succ_pct||0; o.cap+=v.cap_lift||0;
      } else if(e.kind==='stamina'){
        const o=mods.stamina[tid]||(mods.stamina[tid]={per:0,power:0});
        o.per+=v.per_ab_cost||0; o.power+=v.power_pitch_cost||0;
      } else if(e.kind==='error'){
        if(e.scope==='opponent') mods.oppError += (v.opp_error_pct||0)/100;
        else mods.ownDP += v.own_dp_pct||0;
      } else if(e.kind==='morale'){
        mods.moraleStart += v.start_stage||0;
      }
    });
  });
  return mods;
}
// 카드 객체에 세트 보정을 직접 얹는다(덱 실체화 시 1회). 이후 엔진은 보정된 값만 읽는다.
//  __setStat 은 UI 표기용(원본 대비 증감), __ob/__sl/__st/__sp 는 엔진 훅용.
function applySetToCard(c, mods){
  if(!c || !mods) return c;
  const tid=c.team; if(!tid) return c;
  const st=mods.stat[tid];
  if(st){
    c.__setStat={atk:st.atk||0,def:st.def||0,spd:st.spd||0};
    if(typeof c.def==='number') c.def=Math.min(99,c.def+(st.def||0));
    if(typeof c.atk==='number') c.atk=Math.min(99,c.atk+(st.atk||0));
    if(typeof c.spd==='number') c.spd=Math.min(99,c.spd+(st.spd||0));
  }
  if(mods.onbase[tid])  c.__ob=mods.onbase[tid];
  if(mods.slug[tid])    c.__sl=mods.slug[tid];
  if(mods.steal[tid])   c.__st=mods.steal[tid];
  if(mods.stamina[tid]) c.__sp=mods.stamina[tid];
  return c;
}
// 덱 실체화 직후 1회 호출 — 편성 7장 스캔 → 세트 발동 → 카드/덱 보정 일괄 적용.
//  카드 단위(__setStat/__ob/__sl/__st/__sp) + 덱 단위(__oppErr/__ownDP/__oppOnbase)를 함께 얹는다.
//  덱 단위 값을 카드에도 복사하는 이유: 라이브 엔진은 (batter,pitcher) 2개만 받으므로
//  덱 객체에 접근할 수 없다. 공격측 값은 타자가, 수비측 값은 투수가 운반한다.
function applySetToDeck(d){
  if(!d) return null;
  const list=[d.pitcher, ...(d.bullpen||[]), ...(d.batters||[])].filter(Boolean);
  const m=setMods(list);
  d.__mods=m;
  list.forEach(c=>{
    applySetToCard(c,m);
    c.__oppErr=m.oppError||0;      // 공격 시: 상대 수비 실책률 가산
    c.__ownDP=m.ownDP||0;          // 수비 시: 아군 병살 유도 가산
    c.__oppOnbase=m.oppOnbase||0;  // 수비 시: 상대 타자 출루 억제
  });
  return m;
}
// 덱(문자열 id 또는 카드 객체) → 편성 7장 카드 배열
function deckCardList(d){
  if(!d) return [];
  const f=x=> (typeof x==='string' ? findCard(x) : x);
  return [f(d.pitcher), ...(d.bullpen||[]).map(f), ...(d.batters||[]).map(f)].filter(Boolean);
}


// ════ 투수 구종 레퍼토리 (v2.8) ════
// 카드 비(非)스탯 속성: pitches=[{type,arch,mastery,ace}]. def=제구(실투 억제), 레퍼토리=구위·구종 다양성.
const PITCH_POOL = {
  '파워':    ['포심','투심','커터'],
  '브레이킹':['슬라이더','커브','슬러브'],
  '무브먼트':['체인지업','포크볼','스플리터']
};
// 아키타입 효과: ko=삼진율 가산%, def=구위 보정, ground=땅볼 비중 가산%, miss=기본 실투%, risk=실투 시 위험
const PITCH_ARCH = {
  '파워':    { ko: 2, def: 1, ground:  0, miss: 8, risk:'장타' },
  '브레이킹':{ ko: 8, def: 3, ground: -5, miss:18, risk:'볼넷' },
  '무브먼트':{ ko: 4, def: 2, ground: 15, miss:16, risk:'장타' }
};
// 숙련도 S~D: missAdj=실투 가감%, defAdj=구위 보정
const MASTERY = {
  'S':{ missAdj:-16, defAdj: 6 }, 'A':{ missAdj:-11, defAdj: 4 },
  'B':{ missAdj: -6, defAdj: 2 }, 'C':{ missAdj:  0, defAdj: 0 }, 'D':{ missAdj: 6, defAdj:-3 }
};
const TIER_ORDER = ['캐치볼러','동네야구','사회인리거','선출','육성선수','퓨처스','1군','올스타','레전드'];
function _pick(a){ return a[Math.floor(Math.random()*a.length)]; }

// 티어별 레퍼토리 자동 생성 (상위 등급일수록 구종 수·숙련도↑)
function genRepertoire(tier){
  const ti = Math.max(0, TIER_ORDER.indexOf(tier));
  const n = ti<=1 ? 2 : ti===2 ? 2 : ti<=4 ? 3 : 4;   // 하위 2구 / 사회인리거 2구 / 선출~퓨처스 3구 / 1군~레전드 4구
  const masterTable = [
    ['D','D','C'],['D','C','C'],['C','C','B'],['C','B','B'],['B','B','A'],
    ['B','A','A'],['A','A','S'],['A','S','S'],['S','S','A']
  ][Math.min(8,ti)];
  const archs = Object.keys(PITCH_POOL);
  const pitches = [], used = new Set();
  const add = (arch)=>{
    const pool = PITCH_POOL[arch].filter(t=>!used.has(t));
    const type = _pick(pool.length?pool:PITCH_POOL[arch]); used.add(type);
    pitches.push({ type, arch, mastery:_pick(masterTable) });
  };
  add('파워');                                  // 첫 구종은 직구 계열 보유
  for(let i=1;i<n;i++) add(_pick(archs));
  // 결정구(ace)는 2구종 이상일 때만 — 가장 숙련도 높은 구종 1개를 비장의 무기로.
  if(pitches.length>=2){
    let best=0; pitches.forEach((p,i)=>{ if('SABCD'.indexOf(p.mastery) < 'SABCD'.indexOf(pitches[best].mastery)) best=i; });
    pitches[best].ace = true;
  }
  return pitches;
}
function ensureRepertoire(p){ if(p){ if(!p.pitches) p.pitches=genRepertoire(p.tier||'육성선수'); if(!p.recent) p.recent=[]; } }

// 코스(몸쪽/한가운데/바깥쪽): 구위 보정·삼진·땅볼·실투·실투 위험유형
const PITCH_COURSE = {
  '몸쪽':    { def: 2, ko: 2, ground: 15, miss: 4, risk:'사구' },   // 땅볼 유도, 사구 위험
  '한가운데':{ def:-3, ko:-3, ground:  0, miss:-6, risk:'장타' },   // 안정(맞기 쉬움), 실투 시 장타
  '바깥쪽':  { def: 5, ko: 8, ground: -5, miss: 5, risk:'볼넷' }    // 헛스윙 유도, 볼넷 위험
};

// AI/자동 구종+코스 선택 — 상황(주자·타자)·볼배합(직전 회피) 반영
// bLogKey: 이 타자의 노림 기록 키(batterLogKey). 라이브 타석(playAtBatLive)이 넘긴다.
function pickPitch(pitcher, batter, bases, bLogKey){
  ensureRepertoire(pitcher);
  const reps = pitcher.pitches, lastRaw = pitcher.recent[pitcher.recent.length-1];
  const lastArch = lastRaw ? String(lastRaw).split('|')[0] : null;
  const onBase = bases && (bases[0]||bases[1]||bases[2]), strong = batter.atk>=60;
  const sc = (p)=>{
    let s = 1 + 'DCBAS'.indexOf(p.mastery)*0.6;
    if(onBase && p.arch==='무브먼트') s += 1.2;
    if(strong && p.arch==='브레이킹') s += 1.2;
    if(!strong && p.arch==='파워') s += 0.8;
    if(lastArch && lastArch===p.arch) s -= 1.4;
    // ace(결정구)는 아껴 쓴다: 평상시 점수를 낮춰 가끔만 선택되게(매 투구 결정구 표시 방지).
    // 강타자 상대일 때만 ace 가치를 회복(승부처에서 결정구).
    if(p.ace){ s -= strong ? 0.6 : 2.4; }
    return Math.max(0.1, s) * (0.7 + Math.random()*0.6);
  };
  const pitch = reps.slice().sort((a,b)=>sc(b)-sc(a))[0];
  // 코스 선택: 한가운데를 기본으로, 상황별로 몸쪽/바깥쪽을 가끔 섞는다.
  // (기존: 주자 있으면 무조건 몸쪽, 주자 없어도 50% 몸쪽 → 사구 남발의 원인. 몸쪽 비중 대폭 축소)
  const courseRoll = Math.random();
  let course;
  if(strong){
    // 강타자: 바깥쪽 위주(피장타 회피), 가끔 몸쪽으로 흔들기
    course = courseRoll<0.55 ? '바깥쪽' : (courseRoll<0.8 ? '한가운데' : '몸쪽');
  } else {
    // 일반 타자: 한가운데 위주, 코스 다양화
    course = courseRoll<0.5 ? '한가운데' : (courseRoll<0.75 ? '바깥쪽' : '몸쪽');
  }
  // ── 전술싸움: 상대 타자가 자주 노린 코스를 읽고 회피한다(사람과의 수싸움). ──
  //   타자 노림 기록(G._batterLog)이 충분히 쌓이면, 가장 많이 노린 코스를 피해 다른 코스로 던진다.
  try {
    //   v242: 생이름(batter.name)으로 읽어 늘 null 이었다 — 쓰는 쪽과 같은 키로 읽는다.
    //   키를 못 받은 호출(pitchPlan)은 지금 타석의 키가 이 타자 것일 때만 그것을 쓴다.
    let _bk = bLogKey || '';
    if(!_bk && typeof G!=='undefined' && G._curBatterName && batter && String(G._curBatterName).indexOf((batter.name||'')+'#')===0) _bk = G._curBatterName;
    const blog = (typeof G!=='undefined' && G._batterLog && _bk) ? G._batterLog[_bk] : null;
    if(blog && blog.length >= 3){
      const cnt = {몸쪽:0, 한가운데:0, 바깥쪽:0};
      blog.forEach(c=>{ if(cnt[c]!=null) cnt[c]++; });
      const courses = ['몸쪽','한가운데','바깥쪽'];
      const mostGuessed = courses.reduce((a,b)=> cnt[b]>cnt[a]?b:a, '한가운데');
      // 타자가 한 코스를 두드러지게 노렸고(전체의 45%+), 현재 선택이 그 코스면 → 60% 확률로 회피
      const total = blog.length;
      if(cnt[mostGuessed]/total >= 0.45 && course===mostGuessed && Math.random()<0.6){
        const others = courses.filter(c=>c!==mostGuessed);
        course = others[Math.floor(Math.random()*others.length)];
      }
    }
  } catch(e){ /* 기록 없으면 기본 코스 유지 */ }
  return { pitch, course };
}

// 구종+코스 → 타석 판정 보정. override={pitchType,course,manual} 있으면 유저 선택 사용(수동 보너스).
function pitchPlan(pitcher, batter, bases, override){
  ensureRepertoire(pitcher);
  let pitch, course, manual=false;
  if(override && override.pitchType){
    pitch = pitcher.pitches.find(p=>p.type===override.pitchType) || pickPitch(pitcher,batter,bases).pitch;
    course = override.course || '한가운데';
    manual = !!override.manual;
  } else {
    const ai = pickPitch(pitcher, batter, bases); pitch = ai.pitch; course = ai.course;
  }
  const A = PITCH_ARCH[pitch.arch], M = MASTERY[pitch.mastery]||MASTERY['C'], C = PITCH_COURSE[course]||PITCH_COURSE['한가운데'];
  const rec = pitcher.recent;
  const key = pitch.arch + '|' + course;   // 볼배합: 구종+코스 조합으로 패턴 판정(코스 달리하면 패턴 깨짐)
  const predictable = rec.length>=2 && rec[rec.length-1]===key && rec[rec.length-2]===key;
  rec.push(key); if(rec.length>4) rec.shift();
  const mDef = manual?7:0, mMiss = manual?10:0;   // 수동 집중 보너스(구위↑·실투↓) → 자동보다 확실히 유리
  return {
    pitch, course, predictable, manual,
    defAdj: A.def + M.defAdj + C.def - (predictable?5:0) + mDef,
    koAdj: (A.ko + C.ko)/100,
    groundAdj: (A.ground + C.ground)/100,
    baseMiss: A.miss + M.missAdj + C.miss + (predictable?6:0) - mMiss,
    risk: C.risk
  };
}



/* ══════════════════════════════════════════════════════════════════════════
   v167 — 리텐션 · 메타 시스템 데이터
   ══════════════════════════════════════════════════════════════════════════ */

// ── 일일/주간 리셋 기준 시각 ──────────────────────────────────────────────
//  자정 리셋은 야구 커뮤니티 특성상 경기 종료 후 심야 접속층의 하루를 끊는다.
//  국내 모바일게임 표준인 04:00 을 채택한다.
const RESET_HOUR = 4;

// ── 주간 보상 (v167) ─────────────────────────────────────────────────────
//  · 광고 시청이 조건이다. 데일리 미션의 '출석 체크'(접속 자동 달성)와 역할이 다르므로
//    이름을 '주간 보상'으로 분리해 개념 중복을 없앤다.
//  · 결번 없음: 하루 1칸씩 순차 진행. 하루 빠져도 다음 접속일에 '가장 최근 칸'부터 잇는다.
//  · 7칸을 모두 받으면 다음 수령부터 새 주기(cycle)가 시작된다.
const WEEKLY_REWARDS = [
  {day:1, points:100,   tickets:0, label:'1차전'},
  {day:2, points:0,     tickets:2, label:'2차전'},
  {day:3, points:300,   tickets:0, label:'3차전'},
  {day:4, points:1000,  tickets:0, label:'4차전', big:true},
  {day:5, points:0,     tickets:5, label:'5차전'},
  {day:6, points:600,   tickets:0, label:'6차전'},
  {day:7, points:1000,  tickets:7, label:'7차전', big:true}
];
const WEEKLY_DAYS = WEEKLY_REWARDS.length;
// 보상 문구 — 카드/모달/토스트가 같은 표기를 쓴다.
function weeklyRewardText(r){
  if(!r) return '';
  const a=[];
  if(r.points)  a.push('P '+r.points.toLocaleString());
  if(r.tickets) a.push('대전권 '+r.tickets);
  return a.join(' + ');
}

// ── 가챠 누적 마일스톤 (v167) ────────────────────────────────────────────
//  선수 풀이 작아 천장(pity)을 두면 상위 등급이 과잉 공급된다. 대신 '누적 개봉'을
//  장기 목표로 삼아, 차기 업데이트 등급(퓨처스)을 아주 낮은 확률로 해금한다.
//  일회성 해금은 도달 즉시 동기가 소진되므로 100회마다 반복 상승하는 사다리로 만든다.
const GACHA_MILESTONE = {
  tier:   '퓨처스',   // 해금 대상 등급 (현행 가챠 풀 최고 = 육성선수)
  step:   100,        // 마일스톤 간격(누적 뽑기 수)
  first:  0.01,       // 최초 100회 달성 시 확률(%)
  inc:    0.01,       // 이후 100회마다 증가폭(%p)
  cap:    0.05        // 상한(%)
};
// 누적 뽑기 수 → 퓨처스 출현 확률(%). 100회 미만이면 0.
function gachaMilestoneRate(total){
  const n = Math.floor((total||0) / GACHA_MILESTONE.step);
  if(n <= 0) return 0;
  const raw = GACHA_MILESTONE.first + (n-1) * GACHA_MILESTONE.inc;
  return Math.min(GACHA_MILESTONE.cap, Math.round(raw*1000)/1000);
}
// 다음 마일스톤까지 남은 뽑기 수 (상한 도달 시 0)
function gachaMilestoneRemain(total){
  if(gachaMilestoneRate(total) >= GACHA_MILESTONE.cap) return 0;
  const s = GACHA_MILESTONE.step;
  return s - ((total||0) % s);
}

// ── 구장별 파크 팩터 (v167) ──────────────────────────────────────────────
//  실제 야구의 파크 팩터를 게임 규모에 맞게 축소 적용한다.
//   onBase : 출루 임계값에 가산(±%p). 타자 친화 구장일수록 +
//   power  : 장타 판정 score 에 가산. + 일수록 2루타 이상이 늘어난다
//   hr     : 홈런 경계(93) 를 낮춰 홈런 비중을 올린다. + 일수록 홈런이 잘 나온다
//  ※ 총 효과는 득점 ±8% 안쪽으로 억제했다. 구장 스킨이 승패를 좌우하면
//    '유료 구장이 유리한 게임'이 되므로, 체감은 있되 밸런스는 흔들지 않는 폭이다.
const PARK_FACTORS = {
  empty:    {onBase: 0.0, power: 0.0, hr: 0.0, name:'중립',       desc:'펜스를 두른 강변 체육공원 야구장. 기준이 되는 중립 구장입니다.'},
  town:     {onBase: 1.2, power: 1.5, hr: 2.0, name:'타자 친화',  desc:'좁은 부지에 담장이 가까워 뜬공이 자주 넘어갑니다.'},
  school:   {onBase: 0.6, power:-0.5, hr:-1.0, name:'중립(내야)', desc:'내야가 거칠어 안타는 늘지만 담장은 멉니다.'},
  pro:      {onBase: 0.0, power: 0.0, hr: 0.0, name:'중립',       desc:'규격을 정확히 지킨 표준 구장입니다.'},
  retro:    {onBase:-0.8, power: 1.0, hr: 1.5, name:'홈런 친화',  desc:'좌우 폴이 짧은 옛 구장. 한 방이 잘 터집니다.'},
  dome:     {onBase:-1.0, power:-1.2, hr:-2.0, name:'투수 친화',  desc:'바람이 없고 외야가 넓어 타구가 뻗지 않습니다.'},
  paradise: {onBase: 1.5, power: 2.0, hr: 2.5, name:'극 타자 친화',desc:'해풍이 등을 밀어 줍니다. 난타전을 각오하세요.'}
};
const PARK_NEUTRAL = {onBase:0, power:0, hr:0, name:'중립', desc:''};

/* v169: 파크 팩터 표기 공통 유틸.
   숫자를 그대로 노출하면 '무슨 단위인지' 알 수 없으므로, 부호·항목명과 함께
   한 줄 요약을 만든다. 상점·도감·경기 전 안내가 같은 문구를 쓴다. */
function parkFactorOf(key){ return PARK_FACTORS[key] || PARK_NEUTRAL; }
function parkIsNeutral(pk){ return !pk || (!pk.onBase && !pk.power && !pk.hr); }
// 성향 태그 색 구분용
function parkTone(pk){
  if(parkIsNeutral(pk)) return 'neutral';
  return (pk.hr > 0 || pk.power > 0) ? 'hitter' : 'pitcher';
}
// 세부 항목 배열 [{label, val, sign}]
function parkRows(pk){
  if(!pk) return [];
  return [
    {label:'출루',   val:pk.onBase},
    {label:'장타',   val:pk.power},
    {label:'홈런',   val:pk.hr}
  ];
}
// "출루 +1.2 · 장타 +1.5 · 홈런 +2.0" 형태의 한 줄
function parkSummary(pk){
  if(parkIsNeutral(pk)) return '보정 없음 (기준 구장)';
  return parkRows(pk).filter(r=>r.val)
    .map(r=>r.label+' '+(r.val>0?'+':'')+r.val.toFixed(1)).join(' · ');
}
// 상점/도감 카드에 넣을 배지 HTML
function parkBadgeHTML(key){
  const pk = parkFactorOf(key);
  return '<span class="park-tag '+parkTone(pk)+'">'+pk.name+'</span>';
}
// 현재 장착 구장의 파크 팩터. 경기 중에는 G.battle.park 로 고정된다(경기 중 변경 방지).
function parkFactor(){
  try{
    if(typeof G!=='undefined' && G.battle && G.battle.park) return G.battle.park;
    const k = (typeof G!=='undefined' && G.player) ? G.player.stadium : 'empty';
    return PARK_FACTORS[k] || PARK_NEUTRAL;
  }catch(e){ return PARK_NEUTRAL; }
}

// ── 칭호 (v167) ──────────────────────────────────────────────────────────
//  로비 닉네임 옆 티어 캡슐을 대체하고, 대진(FACEOFF) 화면에도 함께 표시된다.
//  cond(G) 가 true 면 보유. 별도 재화 없이 플레이 이력으로만 해금된다.
const TITLES = [
  {id:'none',     name:'(칭호 없음)', color:'#7f95b4', desc:'칭호를 표시하지 않습니다.',                    cond:()=>true},
  {id:'rookie',   name:'신인',        color:'#8fd3ff', desc:'첫 경기를 마치면 획득',                        cond:g=>((g.player.wins|0)+(g.player.losses|0))>=1},
  {id:'firstwin', name:'첫 승',       color:'#7be0ff', desc:'1승 달성',                                     cond:g=>(g.player.wins|0)>=1},
  {id:'win10',    name:'10승 클럽',   color:'#5fe08a', desc:'통산 10승',                                    cond:g=>(g.player.wins|0)>=10},
  {id:'win50',    name:'에이스',      color:'#22c55e', desc:'통산 50승',                                    cond:g=>(g.player.wins|0)>=50},
  {id:'win100',   name:'프랜차이즈',  color:'#ffd700', desc:'통산 100승',                                   cond:g=>(g.player.wins|0)>=100},
  {id:'collector',name:'수집가',      color:'#c39bff', desc:'카드 30종 보유',                               cond:g=>((g.collection||[]).length)>=30},
  {id:'scout',    name:'스카우트 팀장',color:'#e07bff', desc:'누적 뽑기 100회',                              cond:g=>((g.player.gachaTotal|0))>=100},
  {id:'builder',  name:'구단주',      color:'#ff9f43', desc:'구장 3개 이상 보유',                            cond:g=>((g.player.ownedStadiums||[]).length)>=3},
  {id:'weekly',   name:'개근',        color:'#ffbf3d', desc:'주간 보상 1주기 완주',                          cond:g=>((g.weekly&&g.weekly.cycle)|0)>=2},
  {id:'season',   name:'시즌 완주',   color:'#ff6b6b', desc:'시즌 1회 마감',                                cond:g=>((g.career&&g.career.season)|0)>=2}
];
function titleById(id){ return TITLES.find(t=>t.id===id) || TITLES[0]; }
function ownedTitles(){ return TITLES.filter(t=>{ try{ return t.cond(G); }catch(e){ return false; } }); }

// ── 프로필 이미지 (v167) ─────────────────────────────────────────────────
//  별도 에셋 없이 시작할 수 있도록, 기본값은 기존 이니셜 아바타다.
//  아이콘 에셋이 준비되면 src 를 채우기만 하면 그대로 노출된다.
const AVATARS = [
  {id:'initial', name:'이니셜',   src:null},
  {id:'ball',    name:'야구공',   src:'assets/icon-avatar-ball.png'},
  {id:'bat',     name:'배트',     src:'assets/icon-avatar-bat.png'},
  {id:'glove',   name:'글러브',   src:'assets/icon-avatar-glove.png'},
  {id:'helmet',  name:'헬멧',     src:'assets/icon-avatar-helmet.png'},
  {id:'cap',     name:'모자',     src:'assets/icon-avatar-cap.png'}
];
function avatarById(id){ return AVATARS.find(a=>a.id===id) || AVATARS[0]; }

// ── 시즌 초기화 ─────────────────────────────────────────────────────────
//  v239: 분기마다 종료 승점의 80% 를 보전한다 — 식은 src/01-rank.js 의 rankSeasonCarry.
//  (v167 의 '절반 이월 · 최소 10점' seasonSoftReset 은 없앴다.)
/* v169: 대전권 포인트 구매.
   광고(무료·1장)와 포인트(100P·1장) 두 경로를 모두 연다. 100P 는 가챠 1회(100P)와
   같은 값으로, '뽑기 한 번 대신 한 판 더' 라는 교환 비율이 직관적으로 읽힌다.
   포인트 구매도 상한(LB_TICKET_MAX)을 넘기지 않는다. */
const TICKET_POINT_PRICE = 100;

