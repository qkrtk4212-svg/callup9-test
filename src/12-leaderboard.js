/* ════════════════════════════════════════════════════════════════════════════
   12-leaderboard.js — 리더보드 (v169)
   ────────────────────────────────────────────────────────────────────────────
   설계 근거는 docs/LEADERBOARD_DESIGN.md 에 정리했다. 코드 쪽 요약만 남긴다.

   ■ 왜 '승점 단일 랭킹' 이 아닌가
     단일 전체 랭킹은 상위 1%만 동기부여되고 나머지는 첫 조회에서 이탈한다.
     (자기 순위가 3,000등이면 다음 목표가 보이지 않는다.)
     따라서 세 층으로 나눈다.
       ① 리그(티어) 안에서만 겨루는 승점 랭킹  — 항상 '비슷한 사람들' 사이에 놓인다
       ② 주간 리셋 랭킹                       — 늦게 시작해도 매주 0에서 다시 출발
       ③ 부문별 기록 랭킹(홈런·타율·평균자책) — 승률이 낮아도 1등 할 자리가 있다

   ■ 커뮤니티(엠팍) 특화 축
       ④ 구단 랭킹 — 유저가 고른 응원 구단끼리 집계. 개인 성적이 구단 점수에 합산된다.
         게시판 기반 커뮤니티는 '내 팀' 정체성이 이미 강해서, 개인 순위보다
         소속 단위 경쟁이 화제를 만든다. 하위권 유저도 기여도로 참여할 수 있다.

   ■ 서버 이전 전제
     순위는 전적으로 서버 권위 데이터다. 지금은 LocalBackend 가 결정론적 더미를
     생성해 UI·정렬·본인 하이라이트를 검증할 수 있게 한다.
     ⚠ 더미는 '표시 검증용'이며 실제 경쟁이 아니다. 화면에도 그렇게 표기한다.
   ════════════════════════════════════════════════════════════════════════════ */

// 랭킹 축 정의 ---------------------------------------------------------------
/* v173: 축 순서를 바꿨다. **누적 부문을 비율 부문보다 앞에** 둔다.
   비율 지표(타율·평균자책)는 모집단이 커질수록 극단값이 1위를 먹는 구조적 한계가 있다
   (240명 시뮬 기준 최고 카드가 1위할 확률 6% 남짓). 누적 지표는 운으로 얻어걸리지 않고
   실력과 꾸준함을 반영하므로, 눈에 먼저 띄는 자리를 준다. */
const LB_BOARDS = [
  { key:'tier',   name:'리그',     desc:'같은 티어끼리 겨루는 승점 순위',            unit:'승점',   icon:'🏅' },
  { key:'weekly', name:'주간',     desc:'이번 주 획득 승점 · 매주 월요일 04시 초기화', unit:'주간 승점', icon:'📅' },
  { key:'hr',     name:'홈런',     desc:'시즌 팀 홈런 수 (누적)',                   unit:'홈런',   icon:'💥' },
  { key:'hits',   name:'안타',     desc:'시즌 팀 안타 수 (누적)',                   unit:'안타',   icon:'🏏' },
  { key:'so',     name:'탈삼진',   desc:'시즌 팀 탈삼진 수 (누적)',                 unit:'탈삼진', icon:'🔥' },
  { key:'avg',    name:'타율',     desc:'규정 타석을 채운 타자 중 최고 조정타율',      unit:'조정타율', icon:'📊' },
  { key:'era',    name:'평균자책', desc:'규정 이닝을 채운 투수 중 최저 조정평균자책점',     unit:'조정평균자책점', icon:'🧤' },
  { key:'club',   name:'구단',     desc:'응원 구단별 소속 유저 기여도 합계',          unit:'구단 점수', icon:'🏟️' }
];

/* ════════════ v173: 규정 타석/이닝 · 조정 지표 ════════════
   ■ 왜 바꿨나 — 기존 기준은 KBO 계수(타석 3.1/경기, 이닝 1.0/경기)를 그대로 옮겼는데,
     이 게임은 타선이 9명이 아니라 4명이고 투수 교체가 수동이라 전제가 다르다.

       구분              KBO        콜업나인(실측)
       타자 경기당 타석   약 4.2      10.4      → 3.1 은 풀타임의 30% (KBO 는 74%)
       선발 경기당 이닝   약 1.3      9.0       → 1.0 은 풀타임의 11% (KBO 는 75%)

     그 결과 ① 1경기만 뛰어도 타격왕 자격(하한 10타석 ≒ 1경기 누적)
            ② 하한 3이닝에서 무실점 확률 19.9% → 240명 중 약 48명이 ERA 0.00
            ③ 240명 시뮬에서 14타석 .626 타자가 타격왕, 최고 카드 1위 확률 1.2%

   ■ 조치 — KBO 와 같은 비율(약 70~75%)이 되도록 계수를 재산출했다. */
const LB_QUAL_PA_PER_GAME   = 7.5;   // 실측 10.4타석의 72%
const LB_QUAL_PA_MIN        = 75;    // 하한 = 약 7경기 상당
const LB_QUAL_OUTS_PER_GAME = 19;    // 실측 27아웃의 70% (= 6.3이닝/경기)
const LB_QUAL_OUTS_MIN      = 189;   // 하한 = 63이닝 (ERA 0.00 소멸선)

/* ■ 조정 지표(평균 회귀) — 표본이 적으면 리그 평균 쪽으로 끌어당긴다.
     표본이 같으면 축소는 순위를 바꾸지 않는 단조 변환이지만, 유저마다 경기 수가
     다른 이 게임에서는 '10타석 5안타'가 '300타석 고타율'을 이기는 일을 막아 준다.
     240명 시뮬: 최고 카드 1위 확률 1.2% → 6.2%, 1위 표시 타율 .626 → .357
   ■ 리그 평균은 실측값이다(168경기 · 13,053타수). */
const LB_LEAGUE_AVG   = 0.324;   // 실측 리그 평균 타율
const LB_LEAGUE_ERA   = 5.04;    // 실측 리그 평균 자책(전 실점을 자책으로 간주)
const LB_SHRINK_AB    = 200;     // 조정타율 사전표본(타수)
const LB_SHRINK_OUTS  = 200;     // 조정 ERA 사전표본(아웃)

const LB_PAGE = 20;              // 한 번에 보여줄 순위 수
const LB_NEAR = 5;               // '내 주변' 모드에서 위아래로 보여줄 수

// 주차 키 — 월요일 04:00 KST 기준(일일/주간 리셋과 같은 기준을 공유한다)
function lbWeekKey(){
  const now = (typeof Api!=='undefined' && Api.now) ? Api.now() : Date.now();
  const d = new Date(now - RESET_HOUR*3600*1000);
  const day = (d.getDay() + 6) % 7;                 // 월=0
  const mon = new Date(d.getFullYear(), d.getMonth(), d.getDate() - day);
  return mon.getFullYear()+'-'+(mon.getMonth()+1)+'-'+mon.getDate();
}

/* 주간 승점 집계 — 경기 결과 반영 시 호출된다(07-main.js).
   주차가 바뀌면 0에서 다시 시작한다. */
function lbWeeklyBucket(){
  if(!G.lbWeek || G.lbWeek.key !== lbWeekKey()){
    G.lbWeek = { key: lbWeekKey(), rp:0, w:0, l:0, d:0, hr:0 };
  }
  return G.lbWeek;
}
function lbAddWeekly(deltaRP, result, hr){
  const b = lbWeeklyBucket();
  b.rp += (deltaRP|0);
  if(result === 'w') b.w++; else if(result === 'l') b.l++; else b.d++;
  b.hr += (hr|0);
}

/* 응원 구단 — 리더보드 '구단' 축의 소속. 언제든 바꿀 수 있지만
   바꾸면 이번 주 기여도는 새 구단으로 따라가지 않는다(어뷰징 방지). */
function lbMyClub(){ return G.player.club || null; }
function lbSetClub(id){
  if(!teamById(id)) return;
  G.player.club = id;
  try{ saveGame(); }catch(e){}
  gameToast('응원 구단 설정', teamName(id)+' 를(을) 응원 구단으로 지정했습니다.\n'
    + '앞으로의 성적이 이 구단 점수에 합산됩니다.', teamColor(id));
  renderLeaderboard();
}

/* 내 기록에서 각 축의 값을 뽑는다 — 서버 전환 시 이 값이 그대로 제출된다. */
function lbMyValue(key){
  const c = (typeof ensureCareer==='function') ? ensureCareer() : (G.career||{});
  const t = c.team || {};
  switch(key){
    case 'tier':   return G.player.points2|0;
    case 'weekly': return lbWeeklyBucket().rp|0;
    case 'hr':     return t.hr|0;
    case 'hits':   return t.h|0;      // v173: 누적 안타
    case 'so':     return t.so|0;     // v173: 누적 탈삼진
    case 'avg':    return lbBestRateStat('avg');
    case 'era':    return lbBestRateStat('era');
    case 'club':   return lbClubScore();
    default:       return 0;
  }
}

/* 규정 타석/이닝을 채운 선수 중 최고값.
   ⚠ 규정 미달자를 걸러내지 않으면 1타수 1안타가 10할로 1위가 된다.
     기준: 팀 경기수 × 3.1타석 (KBO 규정타석 3.1 을 축소 적용) / 팀 경기수 × 1.0이닝 */
function lbTeamGames(){ return (G.career && G.career.team && G.career.team.g) | 0; }
function lbQualifyPA(){   return Math.max(LB_QUAL_PA_MIN,   Math.round(lbTeamGames()*LB_QUAL_PA_PER_GAME)); }
function lbQualifyOuts(){ return Math.max(LB_QUAL_OUTS_MIN, Math.round(lbTeamGames()*LB_QUAL_OUTS_PER_GAME)); }
function lbQualifyInn(){  return Math.round(lbQualifyOuts()/3); }

/* 조정타율 = (안타 + k×리그평균) / (타수 + k) */
function lbAdjAvg(h, ab){ return (h + LB_SHRINK_AB*LB_LEAGUE_AVG) / (ab + LB_SHRINK_AB); }
/* 조정 ERA = (자책 + 리그평균자책률×k) × 27 / (아웃 + k) */
function lbAdjEra(er, outs){
  const leaguePerOut = LB_LEAGUE_ERA / 27;
  return (er + leaguePerOut*LB_SHRINK_OUTS) * 27 / (outs + LB_SHRINK_OUTS);
}
/* v173: **규정 타석/이닝을 채운 선수 중 가장 뛰어난 기록**을 유저의 대표값으로 삼는다.
   순위 비교는 조정 지표(평균 회귀 적용)로 하되, 화면에는 조정값을 그대로 보여 준다.
   ⚠ '내 선수 중 최고'를 뽑는 것 자체가 극단값을 한 번 더 고르는 행위다.
     보유 카드가 많을수록 유리해지므로, 조정 지표가 없으면 이 편향이 그대로 순위가 된다.
   반환 {value, name, raw, pa|outs} — 없으면 null */
function lbBestQualified(kind){
  const ps = (G.career && G.career.players) || {};
  let best = null;
  for(const id in ps){
    const e = ps[id];
    if(kind === 'avg'){
      const b = e.bat;
      if(!b || (b.pa|0) < lbQualifyPA() || !(b.ab > 0)) continue;
      const v = lbAdjAvg(b.h|0, b.ab|0);
      if(!best || v > best.value) best = {value:v, id, raw:(b.h||0)/b.ab, pa:b.pa|0, ab:b.ab|0};
    } else {
      const p = e.pit;
      if(!p || (p.outs|0) < lbQualifyOuts()) continue;
      const v = lbAdjEra(p.er|0, p.outs|0);
      if(!best || v < best.value) best = {value:v, id, raw:(p.er||0)*27/Math.max(1,p.outs), outs:p.outs|0};
    }
  }
  if(best){ const c = findCard(best.id); best.name = c ? c.name : best.id; }
  return best;
}
function lbBestRateStat(kind){
  const b = lbBestQualified(kind);
  return b ? (kind === 'era' ? Math.round(b.value*100)/100 : Math.round(b.value*1000)/1000) : null;
}

/* 구단 점수 = 소속 유저들의 기여도 합.
   개인 기여도는 '승점 + 홈런×2' 로 잡는다. 승률이 낮아도 홈런으로 기여할 수 있어
   하위권 유저의 참여 여지를 남긴다. */
function lbClubScore(){
  const c = (G.career && G.career.team) || {};
  return (G.player.points2|0) + (c.hr|0)*2;
}

// 표시 형식 ------------------------------------------------------------------
function lbFormat(key, v){
  if(v === null || v === undefined) return '—';
  if(key==='avg') return v.toFixed(3).replace(/^0/,'');
  if(key==='era') return v.toFixed(2);
  return (v|0).toLocaleString();
}
// 누적 부문인가 — 화면에서 '운에 덜 흔들리는 지표'임을 표시한다
function lbIsCumulative(key){ return key==='hr' || key==='hits' || key==='so'; }
// 값이 클수록 좋은 축인가 (era 만 반대)
function lbHigherIsBetter(key){ return key !== 'era'; }

/* ════════════════════ 리더보드 화면 ════════════════════ */
let _lbBoard = 'tier';
/* v170: '내 주변'(위아래 5명) → '내 티어'(티어 전원 스크롤).
   본인 위아래 15위가 처음 보이도록 자동 스크롤하고, 위아래로 계속 훑으면
   티어 전체 인원을 확인할 수 있다. 순위표의 목적은 '내 위치를 아는 것'이므로
   맥락(위아래)이 잘리면 안 된다. */
let _lbScope = 'top';           // 'top' = 상위 20위 / 'tier' = 내 티어 전원
let _lbReq = 0;                 // 응답 경쟁 방지 토큰
const LB_TIER_VIEW = 15;        // 내 티어 모드에서 본인 위아래로 처음 보일 인원

function openLeaderboard(board){
  if(board) _lbBoard = board;
  /* v179: 화면 진입 연출 — 세그먼트와 본문이 살짝 아래에서 올라온다.
     goScreen 이 .scr.on 을 붙이는 것과 별개로, 리더보드는 내용이 비동기로 채워지므로
     껍데기만 먼저 움직이고 목록은 lbPlayEnter 가 이어받는다. */
  const wrap = document.querySelector('#s-leaderboard .lbd-wrap');
  if(wrap){
    wrap.classList.remove('lbd-in'); void wrap.offsetWidth; wrap.classList.add('lbd-in');
  }
  renderLeaderboard();
}
function switchLbBoard(key){
  if(_lbBoard === key) return;
  _lbBoard = key;
  _lbInfoOpen = false;          // v174: 다른 지표의 설명이 열린 채 남지 않도록
  /* v179: 예전엔 renderLeaderboard() 직후 playTabFx 를 불렀는데, 순위 조회가 **비동기**라
     애니메이션이 '아직 안 바뀐 옛 내용'에 걸렸다. 새 내용이 들어간 뒤 걸어야 한다.
     → 목록 애니메이션은 renderLeaderboard 의 응답 처리부에서 lbPlayEnter() 로 건다. */
  renderLeaderboard();
}
function setLbScope(scope){
  if(_lbScope === scope) return;
  _lbScope = scope;
  renderLeaderboard();
}
// 하위 호환(기존 호출부·검증 스크립트)
function toggleLbNear(){ setLbScope(_lbScope === 'tier' ? 'top' : 'tier'); }

/* v179: 목록이 위에서부터 차례로 펼쳐지는 진입 연출.
   행마다 --i 를 심어 CSS 가 지연을 계산한다. 행이 많으면 마지막까지 기다리기 지루하므로
   지연 상한을 두고(12행) 그 뒤는 동시에 나타나게 한다.
   ⚠ 스크롤 컨테이너(내 티어 모드) 안에서도 동작해야 하므로 transform 기반으로 만든다
     (margin/height 를 건드리면 스크롤 위치 계산이 흔들린다). */
function lbPlayEnter(body){
  if(!body) return;
  const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(reduce) return;
  body.classList.remove('lbd-enter');
  void body.offsetWidth;
  const rows = body.querySelectorAll('.lbd-row');
  rows.forEach((r,i)=> r.style.setProperty('--i', Math.min(i, 12)));
  body.classList.add('lbd-enter');
}

function renderLeaderboard(){
  const seg = document.getElementById('lb-seg-b');
  const body = document.getElementById('lb-body');
  if(!seg || !body) return;
  seg.innerHTML = LB_BOARDS.map(b=>
    '<button class="'+(b.key===_lbBoard?'on':'')+'" data-cum="'+(lbIsCumulative(b.key)?1:0)+'"'
    + ' onclick="switchLbBoard(\''+b.key+'\')">'
    + '<i>'+b.icon+'</i>'+b.name+'</button>').join('');

  const def = LB_BOARDS.find(b=>b.key===_lbBoard) || LB_BOARDS[0];
  body.innerHTML = '<div class="lbd-load">순위를 불러오는 중…</div>';

  /* ⚠ 축·스코프를 빠르게 바꾸면 이전 요청이 나중에 도착해 화면을 덮어쓴다.
     (실측: setLbScope('top') → setLbScope('tier') 연타 시 tier 래퍼 안에
      top 목록 20행이 그려졌다.) 요청 토큰으로 마지막 응답만 반영한다. */
  const token = ++_lbReq;
  const board = _lbBoard, scope = _lbScope;
  Api.fetchLeaderboard(board, { scope:scope, limit:LB_PAGE }).then(r=>{
    if(token !== _lbReq) return;                 // 더 최신 요청이 있다 → 버린다
    if(!r.ok){ body.innerHTML = '<div class="lbd-err">'+r.message+'</div>'; return; }
    const d = r.data;
    body.innerHTML = (board==='club') ? lbClubHTML(def, d) : lbRankHTML(def, d);
    lbPlayEnter(body);                           // v179: 새 내용이 들어간 뒤에 건다
    if(board!=='club' && scope==='tier') scrollLbToMe(d);
  }).catch(()=>{
    if(token !== _lbReq) return;
    body.innerHTML = '<div class="lbd-err">순위를 불러오지 못했습니다.</div>';
  });
}

/* 내 티어 목록에서 본인이 화면 가운데 오도록 스크롤한다.
   목록은 티어 전원이므로 위아래로 계속 훑을 수 있다. */
function scrollLbToMe(d){
  const box = document.getElementById('lbd-scroll');
  const me  = box && box.querySelector('.lbd-row.me');
  if(!box || !me) return;
  requestAnimationFrame(()=>{
    /* ⚠ offsetTop 을 쓰면 안 된다. offsetParent 는 '가장 가까운 positioned 조상'이라
       스크롤 박스가 아닐 수 있고(실측: 542px 어긋남), 그러면 엉뚱한 곳으로 스크롤된다.
       두 요소의 rect 차이로 계산하면 조상 구조와 무관하게 정확하다. */
    const bR = box.getBoundingClientRect();
    const mR = me.getBoundingClientRect();
    const delta = (mR.top - bR.top) - (box.clientHeight/2 - mR.height/2);
    box.scrollTop = Math.max(0, Math.min(box.scrollHeight - box.clientHeight, box.scrollTop + delta));
    me.classList.remove('flash'); void me.offsetWidth; me.classList.add('flash');
  });
}
// 외부(로비 배지)에서 '내 티어 위치로' 진입할 때 쓴다
function openLeaderboardAtMe(board){
  _lbBoard = board || 'tier';
  _lbScope = 'tier';
  goScreen('leaderboard');
}

/* v174: 조정 지표 설명 패널 (인라인 접기)
   축을 바꾸면 자동으로 닫는다 — 다른 지표의 설명이 열린 채로 남으면 오해를 부른다. */
let _lbInfoOpen = false;
/* v175: 전체 재렌더로 패널을 붙였다 떼면 접히는 연출을 넣을 수 없다(요소가 즉시 사라진다).
   패널을 항상 DOM 에 두고 래퍼의 grid-template-rows 0fr↔1fr 만 토글한다.
   0fr↔1fr 은 '내용 높이를 모르는 상태'에서도 자연 높이로 전이되므로
   max-height 를 임의로 크게 잡아 생기는 속도 불균일(끝에서 툭 끊김)이 없다. */
function toggleLbInfo(){
  _lbInfoOpen = !_lbInfoOpen;
  const wrap = document.getElementById('lbd-info-wrap');
  const btn  = document.querySelector('#lb-body .lbd-i');
  if(!wrap){ renderLeaderboard(); return; }
  wrap.classList.toggle('open', _lbInfoOpen);
  wrap.setAttribute('aria-hidden', _lbInfoOpen ? 'false' : 'true');
  if(btn){
    btn.classList.toggle('on', _lbInfoOpen);
    btn.setAttribute('aria-expanded', _lbInfoOpen ? 'true' : 'false');
  }
}

function lbInfoHTML(board){
  const avg = (board === 'avg');
  const title   = avg ? '조정타율이란?' : '조정평균자책점이란?';
  const formula = avg
    ? '조정타율 = (안타 + 200 × 리그평균) ÷ (타수 + 200)'
    : '조정평균자책점 = (자책 + 리그평균자책률 × 200) × 27 ÷ (아웃 + 200)';
  /* 200아웃 = 66.2이닝 — 야구 표기(정수이닝.남은아웃)를 따른다 */
  const halfPoint = avg
    ? '200타수를 채우면 실제 타율과 리그 평균의 정확히 중간이 되고, 그보다 많이 치면 실제 타율에 가까워집니다.'
    : '200아웃(66.2이닝)을 채우면 실제 자책과 리그 평균의 정확히 중간이 되고, 그보다 많이 던지면 실제 기록에 가까워집니다.';
  const why = avg
    ? '<p>타석이 적으면 우연히 높은 타율이 나옵니다. 그래서 <b>표본이 적을수록 리그 평균 쪽으로 끌어당겨</b> 계산합니다.</p>'
    : '<p>이닝이 적으면 우연히 낮은 자책이 나옵니다. 보정이 없으면 <b>3이닝 무실점만으로 평균자책점 0.00</b>이 되어 순위가 의미를 잃습니다.</p>';
  const facts = avg
    ? [['규정 타석', lbQualifyPA().toLocaleString()+'타석'],
       ['리그 평균', LB_LEAGUE_AVG.toFixed(3).replace(/^0/,'')],
       ['보정 기준', LB_SHRINK_AB.toLocaleString()+'타수']]
    : [['규정 이닝', lbQualifyInn().toLocaleString()+'이닝'],
       ['리그 평균 자책', LB_LEAGUE_ERA.toFixed(2)],
       ['보정 기준', LB_SHRINK_OUTS.toLocaleString()+'아웃']];
  return '<div class="lbd-info">'
    + '<div class="lbd-info-h"><b>'+title+'</b>'
    +   '<span class="lbd-info-x" onclick="toggleLbInfo()" role="button" aria-label="닫기">✕</span></div>'
    + '<div class="lbd-f">'+formula+'</div>'
    + why
    + '<p>'+halfPoint+'</p>'
    + '<div class="lbd-facts">'
    +   facts.map(f=>'<span><small>'+f[0]+'</small><b>'+f[1]+'</b></span>').join('')
    + '</div>'
    + '</div>';
}

function lbHeadHTML(def, d){
  const myV = lbFormat(_lbBoard, d.myValue);
  const inTier = (_lbScope==='tier');
  const rank = inTier
    ? (d.myTierRank ? ('#'+d.myTierRank.toLocaleString()) : '순위 없음')
    : (d.myRank ? ('#'+d.myRank.toLocaleString()) : '순위 없음');
  const tot = inTier
    ? (d.tierTotal ? (' / '+d.tierTotal.toLocaleString()+'명 · '+(d.scopeLabel||G.player.tier)) : '')
    : (d.total ? (' / '+d.total.toLocaleString()+'명') : '');
  let note = '';
  if(!d.myRank){
    note = (_lbBoard==='avg') ? '규정 타석 '+lbQualifyPA().toLocaleString()+'타석을 채운 타자가 없습니다.'
         : (_lbBoard==='era') ? '규정 이닝 '+lbQualifyInn().toLocaleString()+'이닝을 채운 투수가 없습니다.'
         : '경기를 치르면 순위가 등재됩니다.';
  } else if(_lbBoard==='avg' || _lbBoard==='era'){
    const b = lbBestQualified(_lbBoard);
    if(b) note = '내 최고 기록: ' + b.name
      + (_lbBoard==='avg' ? ' · '+b.ab.toLocaleString()+'타수' : ' · '+(b.outs/3).toFixed(1)+'이닝')
      + ' (실제 ' + (_lbBoard==='avg' ? b.raw.toFixed(3).replace(/^0/,'') : b.raw.toFixed(2)) + ')';
  }
  /* v174: 조정 지표는 '왜 내 숫자가 실제와 다른가'가 즉시 안 읽힌다.
     단위 옆 인포 버튼(?)을 눌러 산출식·사유·적용값을 요약 카드 **바로 아래**에 펼친다.
     모달이 아니라 인라인이라 설명을 보면서 내 기록을 계속 볼 수 있다. */
  const hasInfo = (_lbBoard==='avg' || _lbBoard==='era');
  const infoBtn = hasInfo
    ? '<button class="lbd-i'+(_lbInfoOpen?' on':'')+'" onclick="toggleLbInfo()"'
      + ' aria-expanded="'+(_lbInfoOpen?'true':'false')+'"'
      + ' aria-label="'+def.unit+' 설명">?</button>'
    : '';
  return '<div class="lbd-me">'
    + '<div class="lbd-me-l"><small>'+def.desc+'</small>'
    +   '<div class="lbd-me-r">'+rank+'<span>'+tot+'</span></div></div>'
    + '<div class="lbd-me-v"><b>'+myV+'</b><small>'+def.unit+infoBtn+'</small></div>'
    + '</div>'
    + (hasInfo ? '<div class="lbd-info-wrap'+(_lbInfoOpen?' open':'')+'" id="lbd-info-wrap"'
                 + ' aria-hidden="'+(_lbInfoOpen?'false':'true')+'">'
                 + lbInfoHTML(_lbBoard) + '</div>' : '')
    + (note ? '<p class="lbd-note">'+note+'</p>' : '')
    + '<div class="lbd-tools">'
    +   '<button class="'+(_lbScope==='top'?'on':'')+'" onclick="setLbScope(\'top\')">상위 '+LB_PAGE+'위</button>'
    +   '<button class="'+(_lbScope==='tier'?'on':'')+'" onclick="setLbScope(\'tier\')">내 티어'
    +     (d.tierTotal?'<span>'+d.tierTotal.toLocaleString()+'명</span>':'')+'</button>'
    + '</div>';
}

function lbRankHTML(def, d){
  const inTier = (_lbScope==='tier');
  const rows = (d.rows||[]).map(e=>{
    const n = inTier ? (e.tierRank||e.rank) : e.rank;
    const medal = (!inTier && n<=3)
      ? '<span class="lbd-m m'+n+'">'+['🥇','🥈','🥉'][n-1]+'</span>'
      : '<span class="lbd-r">'+n+'</span>';
    const t = e.title ? '<span class="lbd-t" style="--tc:'+(e.titleColor||'#8fa6c8')+'">'+e.title+'</span>' : '';
    const club = e.club ? '<span class="lbd-cl" style="--club:'+teamColor(e.club)+';--clubT:'+teamOnColor(e.club)+'">'+teamShort(e.club)+'</span>' : '';
    // v170: 행을 누르면 그 유저의 1군 덱을 본다
    const uid = e.uid || '';
    return '<li class="lbd-row'+(e.me?' me':'')+'" role="button" tabindex="0"'
      + ' onclick="openUserDeck(\''+uid+'\')"'
      + ' onkeydown="if(event.key===\'Enter\'){openUserDeck(\''+uid+'\')}">'
      + medal
      + '<span class="lbd-n">'+club+e.name+t+'</span>'
      + '<span class="lbd-v">'+lbFormat(_lbBoard, e.value)+'</span>'
      + '<span class="lbd-go">›</span></li>';
  }).join('');
  const list = '<ol class="lbd-list">'
    + (rows || '<li class="lbd-empty">아직 등재된 기록이 없습니다.</li>') + '</ol>';
  return lbHeadHTML(def, d)
    + (inTier ? '<div class="lbd-scroll" id="lbd-scroll">'+list+'</div>' : list)
    + (inTier ? '<p class="lbd-hint">위아래로 스크롤하면 '+(d.scopeLabel||G.player.tier)
                + ' 티어 전체 인원을 볼 수 있습니다.</p>' : '')
    + lbFootHTML(d);
}

function lbClubHTML(def, d){
  const mine = lbMyClub();
  /* v173: 하단 순위 리스트는 2글자 배지 대신 **구단 로고(엠블럼)** 를 쓴다.
     상단 선택 버튼은 좁은 격자라 배지가 적합하지만, 리스트는 한 줄을 통째로 쓰므로
     로고가 훨씬 빨리 식별된다. 로고가 없는 구단은 배지로 자동 폴백한다. */
  const rows = (d.rows||[]).map(e=>{
    const t = teamById(e.club);
    const nm = t ? t.name : e.club;
    const logo = (t && t.emblem)
      ? '<span class="lbd-em"><img src="'+t.emblem+'" alt="" loading="lazy"></span>'
      : '<span class="lbd-cl big" style="--club:'+teamColor(e.club)+';--clubT:'+teamOnColor(e.club)+'">'+teamShort(e.club)+'</span>';
    return '<li class="lbd-row club'+(e.me?' me':'')+'">'
      + '<span class="lbd-r">'+e.rank+'</span>'
      + logo
      + '<span class="lbd-n">'+nm+'<small>'+e.members.toLocaleString()+'명 참여</small></span>'
      + '<span class="lbd-v">'+e.value.toLocaleString()+'</span></li>';
  }).join('');
  const picker = TEAMS.map(t=>
    '<button class="lbd-pick'+(mine===t.team_id?' on':'')+'" onclick="lbSetClub(\''+t.team_id+'\')" '
    + 'title="'+t.name+'" '
    + 'style="--club:'+t.color_primary+';--clubT:'+teamOnColor(t.team_id)+'">'
    + '<span>'+t.short+'</span><em>'+t.name+'</em></button>').join('');
  return '<div class="lbd-club-h">'
    +   '<div><strong>'+(mine ? teamName(mine) : '응원 구단 미지정')+'</strong>'
    +   '<small>'+(mine ? '내 기여도 '+lbClubScore().toLocaleString()+'점 (승점 + 홈런×2)'
                        : '구단을 고르면 내 성적이 그 구단 점수에 합산됩니다')+'</small></div></div>'
    + '<div class="lbd-picks">'+picker+'</div>'
    + '<ol class="lbd-list">'+rows+'</ol>'
    + lbFootHTML(d);
}

function lbFootHTML(d){
  return '<p class="lbd-foot">'
    + (d.stub
        ? '⚠ 현재는 <b>표시 검증용 예시 순위</b>입니다. 서버 연동 후 실제 유저 순위로 대체됩니다.'
        : '갱신 '+(d.updatedText||'방금 전'))
    + '</p>';
}

/* ════════════════════ v170: 유저 1군 덱 보기 ════════════════════
   순위표에서 이름을 누르면 그 유저의 1군 덱을 연다.
   보여 주는 것 — 선발/불펜/타자 카드와 스탯, 팀 세트 현황, 적용 아이템(구장·AD카드).
   ⚠ 공개 정보만 담는다. 포인트·대전권 등 재화는 노출하지 않는다. */
function openUserDeck(uid){
  if(!uid) return;
  closeUserDeck();
  const m = document.createElement('div');
  m.id = 'user-deck';
  m.innerHTML = '<div class="ud-box"><div class="ud-load">덱을 불러오는 중…</div></div>';
  m.addEventListener('click', e=>{ if(e.target===m) closeUserDeck(); });
  document.body.appendChild(m);
  Api.fetchUserDeck(uid).then(r=>{
    const box = m.querySelector('.ud-box');
    if(!box) return;
    if(!r.ok){ box.innerHTML = '<div class="ud-load">덱을 불러오지 못했습니다.</div>'; return; }
    box.innerHTML = userDeckHTML(r.data);
  }).catch(()=>{
    const box = m.querySelector('.ud-box');
    if(box) box.innerHTML = '<div class="ud-load">덱을 불러오지 못했습니다.</div>';
  });
}
function closeUserDeck(){
  const e = document.getElementById('user-deck');
  if(!e) return;
  if(typeof closeModalFx==='function') closeModalFx(e); else e.remove();
}

/* ── 덱 구성 집계 ────────────────────────────────────────────────────────
   ⚠ 전역 teamCounts() 는 **로컬 플레이어의** G.player.adActive 를 읽는다.
     남의 덱을 셀 때 쓰면 내 AD카드가 상대 세트에 반영되는 오류가 난다.
     그래서 adActive 를 인자로 받는 별도 집계를 쓴다. */
function udTeamCounts(cards, adActive){
  const m = {};
  (cards||[]).forEach(c=>{
    if(!c) return;
    if(c.type==='userchar'){ if(adActive) m[adActive] = (m[adActive]||0)+1; return; }
    if(c.team) m[c.team] = (m[c.team]||0)+1;
  });
  return m;
}

// 카드 한 장 — 이름·등급·포지션·스탯·장착 아이템
function udCardHTML(c, slot){
  if(!c) return '<div class="ud-c empty"><span class="ud-slot">'+slot+'</span><em>미편성</em></div>';
  const isP = c.type==='pitcher';
  /* v172: 강화(훈련)로 올라간 값이 있으면 그 값을 쓰고, 기본값을 함께 표기한다.
     stat.{k}Base 가 있으면 강화분이 존재한다는 뜻이다. */
  const S = c.stat || {};
  const val = k => (typeof S[k]==='number') ? S[k] : c[k];
  const base = k => (typeof S[k+'Base']==='number') ? S[k+'Base'] : null;
  const stats = isP ? [['방어력','def']] : [['공격력','atk'], ['주력','spd']];
  const club = c.team
    ? '<span class="ud-club" style="--club:'+teamColor(c.team)+';--clubT:'+teamOnColor(c.team)+'">'+teamShort(c.team)+'</span>'
    : (c.type==='userchar' ? '<span class="ud-club uc">유저캐</span>' : '');
  /* 선수별 장착 아이템 — 서버가 items[] 를 채우면 그대로 렌더된다.
     아직 기능이 열리지 않아 대부분 빈 배열이며, 그때는 슬롯 줄을 그리지 않는다. */
  const items = Array.isArray(c.items) ? c.items : [];
  const eq = items.length
    ? '<div class="ud-eq">' + items.map(it=>
        '<span class="ud-eqi" title="'+(it.desc||'')+'">'+(it.icon||'▪')+' '+(it.name||'아이템')+'</span>'
      ).join('') + '</div>'
    : '';
  return '<div class="ud-c">'
    + '<span class="ud-slot">'+slot+'</span>'
    + '<div class="ud-nm">'+club+'<b>'+c.name+'</b></div>'
    + '<div class="ud-meta"><span style="'+tierTextStyle(c.tier)+'">'+c.tier+'</span>'
    +   (c.baseTier ? '<span class="ud-up" title="'+c.baseTier+' → '+c.tier+' 콜업">▲'+(c.up||1)+'</span>' : '')
    +   '<span class="ud-pos">'+(isP?'투수':(c.pos||'타자'))+'</span></div>'
    + '<div class="ud-st">'+stats.map(([l,k])=>{
        const v = val(k), b = base(k);
        return '<span><small>'+l+'</small><b>'+(v!=null?v:'-')
             + (b!=null ? '<i class="ud-up" title="기본 '+b+' → 강화 '+v+'">+'+(v-b)+'</i>' : '')
             + '</b></span>';
      }).join('')+'</div>'
    + eq
    + '</div>';
}

function userDeckHTML(d){
  const pitchers = [d.pitcher, ...(d.bullpen||[])].filter(Boolean);
  const batters  = (d.batters||[]).filter(Boolean);
  const all = pitchers.concat(batters);
  const adActive = d.adActive || null;

  /* ── 팀 세트 효과 ──
     v171 까지는 3장 이상만 보여 줬다. 2장 보유 팀을 빼면 '무엇이 덱에 걸려 있는지'가
     절반만 보인다. 덱 화면과 같은 기준(2장부터 표시, 3/5 발동 여부 구분)으로 맞춘다. */
  const counts = udTeamCounts(all, adActive);
  const setRows = Object.keys(counts)
    .sort((a,b)=>counts[b]-counts[a])
    .map(tid=>{
      const t = teamById(tid); if(!t) return '';
      const n = counts[tid];
      if(n < 2) return '';
      const on3 = n>=3, on5 = n>=5;
      const need = n>=5 ? '' : ' <span class="ud-need">('+(n<3?3-n:5-n)+'장 더)</span>';
      const adNote = (adActive===tid && !d.userCharIn) ? '' :
                     (adActive===tid ? ' <span class="ud-need">AD카드 포함</span>' : '');
      return '<div class="ud-set'+(on3?' on':'')+'">'
        + '<span class="ud-dot" style="background:'+t.color_primary+'"></span>'
        + '<div><b>'+t.name+' <span class="ud-cnt">'+n+'/7</span></b>'+need+adNote
        + '<small class="'+(on3?'':'off')+'">3세트 · '+t.set_bonus_3.text+'</small>'
        + '<small class="'+(on5?'':'off')+'">5세트 · '+t.set_bonus_5.text+'</small>'
        + '</div></div>';
    }).filter(Boolean).join('');

  const stKey = d.stadium || 'empty';
  const pk = parkFactorOf(stKey);
  const stName = (typeof STADIUMS!=='undefined' && STADIUMS[stKey]) ? STADIUMS[stKey].name : '공터';
  const ad = adActive ? teamById(adActive) : null;

  // 전력 요약 — 상대 덱에서 가장 먼저 궁금한 값
  const sum = (arr,k)=>arr.reduce((a,c)=>a+((c && c[k])||0),0);
  const avg = (arr,k)=>arr.length ? Math.round(sum(arr,k)/arr.length) : 0;

  const eqPending = all.every(c=>!Array.isArray(c.items) || !c.items.length);

  return '<div class="ud-h"><b>'+(d.name||'유저')+'</b>'
    +   '<span class="ud-sub">1군 덱</span>'
    +   '<span class="ud-x" onclick="closeUserDeck()">✕</span></div>'
    + '<div class="ud-body">'
    +   '<div class="ud-sum">'
    +     '<div><small>평균 공격력</small><b>'+avg(batters,'atk')+'</b></div>'
    +     '<div><small>평균 주력</small><b>'+avg(batters,'spd')+'</b></div>'
    +     '<div><small>평균 방어력</small><b>'+avg(pitchers,'def')+'</b></div>'
    +     '<div><small>편성</small><b>'+all.length+'/7</b></div>'
    +   '</div>'
    +   '<div class="ud-sec">투수</div>'
    +   '<div class="ud-grid">'
    +     udCardHTML(d.pitcher, '선발')
    +     udCardHTML((d.bullpen||[])[0], '불펜 1')
    +     udCardHTML((d.bullpen||[])[1], '불펜 2')
    +   '</div>'
    +   '<div class="ud-sec">타자</div>'
    +   '<div class="ud-grid">'
    +     [0,1,2,3].map(i=>udCardHTML((d.batters||[])[i],'타자 '+(i+1))).join('')
    +   '</div>'
    +   '<div class="ud-sec">팀 세트 효과</div>'
    +   (setRows || '<div class="ud-none">같은 구단 카드가 2장 이상인 팀이 없습니다.</div>')
    +   '<div class="ud-sec">덱에 적용 중인 요소</div>'
    +   '<div class="ud-item '+parkTone(pk)+'">'
    +     '<span class="ud-ic">🏟️</span>'
    +     '<div><b>'+stName+'</b>'+parkBadgeHTML(stKey)
    +     '<small>'+parkSummary(pk)+'</small></div></div>'
    +   '<div class="ud-item">'
    +     '<span class="ud-ic">🎫</span>'
    +     '<div><b>'+(ad ? ad.name+' AD카드' : 'AD카드 미장착')+'</b>'
    /* ⚠ v178 정정: AD카드는 **자체 스탯 보정이 없다**(실측: 유저캐 공격력 20 → 20).
       유저캐릭터를 그 구단 카드 1장으로 세어 세트 달성을 돕는 것이 전부다.
       v177 에서 상점의 set_bonus_3 문구를 옮겨 적은 것은 오표기였다. */
    +     '<small>'+(ad ? (d.userCharIn
                            ? '유저캐릭터가 '+ad.name+' 카드 1장으로 계산됩니다 (세트 달성용 · 스탯 보정 없음)'
                            : '덱에 유저캐릭터가 없어 지금은 계산되지 않습니다')
                        : '장착 중인 구단 AD카드가 없습니다')+'</small></div></div>'
    +   '<div class="ud-item">'
    +     '<span class="ud-ic">🎽</span>'
    +     '<div><b>선수별 장착 아이템</b>'
    +     '<small>'+(eqPending
                      ? '코스튬 · 장비 장착 기능은 준비 중입니다. 열리면 각 카드에 함께 표시됩니다.'
                      : '각 카드 하단에 표시됩니다.')+'</small></div></div>'
    + '</div>'
    + '<button class="ud-close" onclick="closeUserDeck()">닫기</button>';
}
