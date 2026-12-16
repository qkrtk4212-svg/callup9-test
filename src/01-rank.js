/* ══════════════════════════════════════════════════════════════
   01-rank.js — 랭크 티어 · 승점 · 시즌 이월 · 챌린저 자격 · 매칭 후보 (v239)
   [사용자 지시 30차 · 2026-12-07] "콜업나인 티어 및 승점 운영"
   ──────────────────────────────────────────────────────────────
   이 파일이 랭크 규칙의 **단일 출처**다. 티어 표(TIER_TABLE) · 로비 진행 막대(LB_TIER_STEP) ·
   티어 상세 창 · 더미 순위표(api.js) · 서버 계약(docs/RANK.md)이 전부 여기 숫자를 읽는다.
   위쪽 절반은 **순수 함수**(G 를 읽지 않는다 — 서버가 같은 식을 그대로 옮기면 된다),
   아래쪽은 이 기기의 상태(G.rank)를 다루는 얇은 층이다.
   모든 계산은 정수 연산이다(부동소수점 곱 없음).
   ※ 클래식 스크립트다. 01-data.js 뒤 · 02-state.js 앞에 실린다.
   ══════════════════════════════════════════════════════════════ */

/* ── 티어 표 ───────────────────────────────────────────────────────
   lo   : 진입점(이 점수에 닿으면 즉시 승급 · 승급전 없음 · 초과 승점 유지)
   win/draw/loss : 그 **승점 구간**에서 경기를 시작했을 때의 등락폭
   챌린저는 승점 구간이 아니라 자격이다(1,400점 + 자격 심사) — 구간으로는 다이아몬드에 든다. */
const RANK_TIERS = [
  { name:'아이언',     lo:0,    win:25, draw:0, loss:10 },
  { name:'브론즈',     lo:100,  win:25, draw:0, loss:15 },
  { name:'실버',       lo:250,  win:25, draw:0, loss:20 },
  { name:'골드',       lo:450,  win:25, draw:0, loss:25 },
  { name:'플래티넘',   lo:700,  win:25, draw:0, loss:25 },
  { name:'다이아몬드', lo:1000, win:25, draw:0, loss:25 },
];
const RANK_CHALLENGER = '챌린저';
const RANK_DEMOTE_BUFFER = 25;          // 진입점보다 25점 낮은 점수까지 유지, 그 미만이면 강등
const RANK_SEASON_KEEP_PCT = 80;        // 시즌 초기화: 종료 승점의 80% 보전

/* 챌린저 운영 기준(초기값) */
const RANK_CHAL = {
  minPoints: 1400,                      // 최소 승점
  minGames: 30,                         // 시즌 정상 완료 경기(몰수 · 무효 제외)
  activeDays: 14,                       // 최근 14일 안에 정상 완료 경기 1회 이상
  quotaPct: 1, quotaMin: 1, quotaMax: 100,   // 정원 = 이전 시즌 검증된 활동 계정 수의 1% (1~100명)
  firstSeasonQuota: 30,                 // 첫 시즌 정원
  activeAccountGames: 30,               // 활동 계정 = 이전 시즌 정상 완료 랭크 30경기 이상(제재 · 테스트 계정 제외)
  refreshHour: 4,                       // 순위 갱신: 매일 오전 4시(= RESET_HOUR)
};

/* 상대 수준 보정 — **경쟁전 도입 시** 켠다. 켜면 기본 등락폭을 **대체**한다(더하지 않는다).
   예상 승률을 어떻게 구하는지는 아직 정해지지 않았다 — 켜기 전에 정한다(docs/RANK.md). */
let RANK_OPP_ADJUST_ENABLED = false;
const RANK_OPP_ADJUST = {
  strong: { win:35, loss:15 },          // 강한 상대 — 예상 승률 30%
  even:   { win:25, loss:25 },          // 동급 상대 — 예상 승률 50%
  weak:   { win:15, loss:35 },          // 약한 상대 — 예상 승률 70%
};

/* 매칭: 승점 차이 단계. 후보가 need 명 이상이면 그 단계에서 고른다. */
const RANK_MATCH = { stages:[100, 150, 200], need:20 };
const RANK_RULES_VERSION = 1;           // 출전 명단 규칙 버전(선발 1 · 타자 4 · 불펜 0~2)

/* 최초 티어 달성 보상 — 시즌 · 티어별 1회, 재승급 때는 다시 주지 않는다.
   ⚠ 금액은 **임시값**이다(지시에 금액이 없다). 확정되면 이 표만 바꾼다. */
const RANK_FIRST_REWARD = {
  '브론즈':     { points:500 },
  '실버':       { points:1000 },
  '골드':       { points:2000 },
  '플래티넘':   { points:3000 },
  '다이아몬드': { points:5000 },
  '챌린저':     { points:10000 },
};

/* ════════════════ 순수 규칙 ════════════════ */
function rankInt(v){ v = Math.floor(Number(v)); return (isFinite(v) && v > 0) ? v : 0; }

/* 승점 → 구간 번호(0 = 아이언 … 5 = 다이아몬드). 챌린저 여부와 무관하다. */
function rankBandIndex(points){
  const p = rankInt(points);
  let i = 0;
  for(let k = 0; k < RANK_TIERS.length; k++) if(p >= RANK_TIERS[k].lo) i = k;
  return i;
}
function rankBand(points){ return RANK_TIERS[rankBandIndex(points)]; }
/* 승점만으로 본 티어 이름(보호 구간 없음) — 시즌 시작 배치 · 더미 순위표가 쓴다. */
function rankTierByPoints(points){ return rankBand(points).name; }
/* 티어 이름 → 순번(0~5, 챌린저 6). 모르는 이름은 0. */
function rankTierIndex(name){
  if(name === RANK_CHALLENGER) return RANK_TIERS.length;
  const i = RANK_TIERS.findIndex(t => t.name === name);
  return i < 0 ? 0 : i;
}
/* 티어의 진입점 · 강등선(그 미만이면 강등 · 아이언은 없음 · 챌린저는 자격 재심사라 없음) */
function rankEntry(name){ return name === RANK_CHALLENGER ? RANK_CHAL.minPoints : RANK_TIERS[rankTierIndex(name)].lo; }
function rankDemoteLine(name){
  if(name === RANK_CHALLENGER) return null;
  const i = rankTierIndex(name);
  return i <= 0 ? null : RANK_TIERS[i].lo - RANK_DEMOTE_BUFFER;
}

/* 경기 1건의 등락폭. startPoints = **경기 시작 시 실제 승점**(보호 중이어도 실제 점수의 구간을 본다).
   outcome 'win' | 'draw' | 'lose'. oppLevel 은 보정이 켜져 있을 때만 본다('strong' | 'even' | 'weak'). */
function rankDelta(startPoints, outcome, oppLevel){
  const b = rankBand(startPoints);
  if(outcome === 'draw') return b.draw;
  const adj = (RANK_OPP_ADJUST_ENABLED && oppLevel && RANK_OPP_ADJUST[oppLevel]) || null;
  if(outcome === 'win') return adj ? adj.win : b.win;
  return -(adj ? adj.loss : b.loss);
}
/* 등락폭을 적용한 승점 — 최저 0점. 보호 중 감점도 실제 승점에서 그대로 깎는다(복구 없음). */
function rankApplyDelta(points, delta){ return Math.max(0, rankInt(points) + (delta | 0)); }

/* 승급 · 강등 판정. 지금 티어와 실제 승점으로 다음 티어를 낸다.
   · 승급: 다음 티어 진입점에 닿으면 즉시(여러 단계도 한 번에).
   · 강등: 진입점 − 25 미만이면(브론즈~다이아몬드). 재승급은 원래 진입점을 다시 채워야 한다.
   · 챌린저: 여기서 바뀌지 않는다(매일 04시 자격 심사가 정한다 — rankChallengerSet). */
function rankResolveTier(tier, points){
  if(tier === RANK_CHALLENGER) return tier;
  const p = rankInt(points);
  let i = rankTierIndex(tier);
  while(i < RANK_TIERS.length - 1 && p >= RANK_TIERS[i + 1].lo) i++;
  while(i > 0 && p < RANK_TIERS[i].lo - RANK_DEMOTE_BUFFER) i--;
  return RANK_TIERS[i].name;
}

/* 시즌 초기화 — 다음 시즌 승점 = floor(종료 승점 × 80 ÷ 100). 정수 연산. */
function rankSeasonCarry(points){ return Math.floor(rankInt(points) * RANK_SEASON_KEEP_PCT / 100); }

/* v238 이전 승점(0 · 10 · 30 · 60 · 100 · 150 · 200 구간 · 승 +10)을 새 눈금으로 옮긴다.
   같은 티어 · 같은 구간 진행도를 지킨다(구간별 정수 보간). 200 초과는 승리 등락폭 비(25/10)로. */
const RANK_LEGACY_LO = [0, 10, 30, 60, 100, 150, 200];
const RANK_LEGACY_TO = [0, 100, 250, 450, 700, 1000, 1400];
function rankMigrateLegacy(points){
  const p = rankInt(points), n = RANK_LEGACY_LO.length;
  if(p >= RANK_LEGACY_LO[n - 1]) return RANK_LEGACY_TO[n - 1] + Math.floor((p - RANK_LEGACY_LO[n - 1]) * 5 / 2);
  let i = 0;
  for(let k = 0; k < n - 1; k++) if(p >= RANK_LEGACY_LO[k]) i = k;
  return RANK_LEGACY_TO[i] + Math.floor((p - RANK_LEGACY_LO[i]) * (RANK_LEGACY_TO[i + 1] - RANK_LEGACY_TO[i]) / (RANK_LEGACY_LO[i + 1] - RANK_LEGACY_LO[i]));
}

/* ── 챌린저 ──
   정원: 첫 시즌 30명 · 그 뒤 이전 시즌 검증된 활동 계정 수의 1%(최소 1 · 최대 100). 시즌 중에는 바꾸지 않는다. */
function rankChallengerQuota(prevActiveAccounts, firstSeason){
  if(firstSeason) return RANK_CHAL.firstSeasonQuota;
  const q = Math.floor(rankInt(prevActiveAccounts) * RANK_CHAL.quotaPct / 100);
  return Math.max(RANK_CHAL.quotaMin, Math.min(RANK_CHAL.quotaMax, q));
}
/* 이전 시즌 '검증된 활동 계정' 인가 — 정상 완료 랭크 30경기 이상 · 제재/테스트 계정 제외 */
function rankIsActiveAccount(a){
  return !!a && !a.sanctioned && !a.test && rankInt(a.prevSeasonGames) >= RANK_CHAL.activeAccountGames;
}
/* 한 계정의 챌린저 자격(정원과 무관한 조건). a = { points, seasonGames, lastGameAt, sanctioned, test } */
function rankChallengerEligible(a, nowMs){
  if(!a || a.sanctioned || a.test) return false;
  if(rankInt(a.points) < RANK_CHAL.minPoints) return false;
  if(rankInt(a.seasonGames) < RANK_CHAL.minGames) return false;
  const last = Number(a.lastGameAt);
  if(!isFinite(last) || last <= 0) return false;
  return (nowMs - last) <= RANK_CHAL.activeDays * 86400000;
}
/* 챌린저 명단 — 자격자를 승점 내림차순, 동점이면 **그 점수에 먼저 도달한 계정** 우선으로 세워 정원만큼.
   자격자가 모자라면 남는 자리는 공석이다. 돌려주는 것은 uid 배열(순위순). */
function rankChallengerSet(accounts, quota, nowMs){
  const ok = (accounts || []).filter(a => rankChallengerEligible(a, nowMs));
  ok.sort((a, b) => (rankInt(b.points) - rankInt(a.points))
                 || ((Number(a.reachedAt) || 0) - (Number(b.reachedAt) || 0))
                 || String(a.uid).localeCompare(String(b.uid)));
  return ok.slice(0, Math.max(0, quota | 0)).map(a => a.uid);
}

/* ── 매칭 ──
   후보 조건. d = 등록 덱 한 건:
   { uid, points, rulesVersion, starters(선발 수), batters(타자 수), bullpen(불펜 수),
     verified(서버가 카드 소유권 · 강화 · 시너지 · 전력을 검증), sanctioned, test, latest(그 계정의 최신 1군 등록 버전) } */
function rankMatchEligible(d, myUid){
  if(!d || d.uid === myUid) return false;                                  // 본인 계정 제외
  if(d.rulesVersion !== RANK_RULES_VERSION) return false;                  // 현재 규칙 버전의 정상 출전 명단
  if(d.starters !== 1 || d.batters !== 4) return false;                    // 선발 1명 · 타자 4명 필수
  if(!(d.bullpen >= 0 && d.bullpen <= 2)) return false;                    // 불펜 0~2명
  if(!d.verified) return false;                                            // 서버 검증 덱
  if(d.sanctioned || d.test) return false;                                 // 제재 · 테스트 계정 제외
  if(!d.latest) return false;                                              // 구버전 덱 제외 — 최신 1군 등록 버전 하나만
  return true;
}
/* 후보 검색 — 기다리지 않고 ±100 → ±150 → ±200 순서로 넓힌다.
   한 단계의 후보가 20명 이상이면 거기서 멈춘다. 3차에서도 모자라면 3차 범위 그대로(1명 이상이면 선정 · 0명이면 시작 불가).
   돌려주는 것: { stage(1~3), range, candidates:[…], ok } */
function rankMatchSearch(myPoints, myUid, decks){
  const me = rankInt(myPoints);
  const pool = (decks || []).filter(d => rankMatchEligible(d, myUid));
  let out = { stage:0, range:0, candidates:[], ok:false };
  for(let s = 0; s < RANK_MATCH.stages.length; s++){
    const range = RANK_MATCH.stages[s];
    const c = pool.filter(d => Math.abs(rankInt(d.points) - me) <= range);
    out = { stage:s + 1, range, candidates:c, ok:c.length > 0 };
    if(c.length >= RANK_MATCH.need) break;
  }
  return out;
}

/* ════════════════ 이 기기의 상태(G.rank) ════════════════
   { scale:2, seasonId, seasonGames, lastGameAt, reachedAt, achieved:{[seasonId]:[티어…]}, chalDay, last:{…직전 시즌 이월 기록} }
   achieved = 이번 시즌에 '달성한 것으로 치는' 티어 장부. 시즌 시작 배치 티어 이하는 보상 없이 처음부터 든다
   (그 티어로 돌아오는 것은 재승급이다). 그 위 티어는 처음 닿을 때 보상과 함께 든다 — 한 시즌 · 한 티어에 한 번. */
function rankNow(){ return (typeof Api !== 'undefined' && Api.now) ? Api.now() : Date.now(); }
function rankState(){
  let r = G.rank;
  if(!r || typeof r !== 'object') r = G.rank = {};
  if(typeof r.seasonGames !== 'number' || !isFinite(r.seasonGames)) r.seasonGames = 0;
  if(typeof r.lastGameAt !== 'number') r.lastGameAt = 0;
  if(typeof r.reachedAt !== 'number') r.reachedAt = 0;
  if(!r.achieved || typeof r.achieved !== 'object') r.achieved = {};
  return r;
}
function rankSeasonIdNow(){
  try{ const c = (typeof Season !== 'undefined') ? Season.current() : null; return (c && c.status === 'active') ? c.id : null; }catch(e){ return null; }
}
function rankSeasonNo(id){ const n = parseInt(String(id || '').replace(/^S/, ''), 10); return isFinite(n) ? n : 0; }
/* 이번 시즌 '달성' 목록에 지금 티어 이하를 채운다(보상 없이). */
function rankMarkPlacement(r, sid, tier){
  if(!sid) return;
  const list = r.achieved[sid] || (r.achieved[sid] = []);
  const top = Math.min(rankTierIndex(tier), RANK_TIERS.length - 1);
  for(let i = 0; i <= top; i++) if(list.indexOf(RANK_TIERS[i].name) < 0) list.push(RANK_TIERS[i].name);
  if(tier === RANK_CHALLENGER && list.indexOf(RANK_CHALLENGER) < 0) list.push(RANK_CHALLENGER);
}

/* 세이브를 읽은 뒤 한 번 — 옛 눈금 승점을 새 눈금으로 옮기고 상태를 채운다. 여러 번 불러도 한 번만 옮긴다. */
function rankInit(){
  const p = G.player, had = G.rank && typeof G.rank === 'object' && G.rank.scale === 2;
  const r = rankState();
  if(!had){
    const before = rankInt(p.points2), wasChal = p.tier === RANK_CHALLENGER;
    p.points2 = rankMigrateLegacy(before);
    p.tier = rankTierByPoints(p.points2);         // 옛 눈금은 보호 구간이 없었다 — 구간 그대로(옛 챌린저는 자격 심사 전까지 다이아몬드)
    r.scale = 2;
    r.reachedAt = rankNow();
    r.migrated = { from:before, to:p.points2, wasChallenger:wasChal, at:r.reachedAt };
    r.seasonId = rankSeasonIdNow();
    r.seasonGames = (G.season && G.season.stats && G.season.id === r.seasonId) ? rankInt(G.season.stats.games) : 0;
    rankMarkPlacement(r, r.seasonId, p.tier);
  }
  p.points2 = rankInt(p.points2);
  if(p.tier !== RANK_CHALLENGER && rankTierIndex(p.tier) === 0 && p.tier !== RANK_TIERS[0].name) p.tier = RANK_TIERS[0].name;
  return r;
}

/* 시즌이 바뀌었으면 승점을 이월한다(분기마다 80%). 지난 분기 수만큼 거듭 적용한다.
   돌려주는 것: 이월이 있었으면 { from, to, tierFrom, tierTo, seasons }, 없으면 null. */
function rankSeasonCheck(){
  const sid = rankSeasonIdNow();
  if(!sid) return null;
  const r = rankState(), p = G.player;
  if(!r.seasonId){ r.seasonId = sid; rankMarkPlacement(r, sid, p.tier); return null; }
  if(r.seasonId === sid) return null;
  const steps = Math.max(1, rankSeasonNo(sid) - rankSeasonNo(r.seasonId));
  const from = rankInt(p.points2), tierFrom = p.tier;
  let to = from;
  for(let i = 0; i < steps; i++) to = rankSeasonCarry(to);
  p.points2 = to;
  p.tier = rankTierByPoints(to);                  // 새 시즌 배치 — 챌린저는 새 시즌 자격 심사를 다시 거친다
  const out = { from, to, tierFrom, tierTo:p.tier, seasons:steps, prevSeason:r.seasonId, season:sid, at:rankNow() };
  r.seasonId = sid; r.seasonGames = 0; r.reachedAt = out.at; r.chalDay = null; r.last = out;
  const keep = {}; keep[sid] = [];
  r.achieved = keep;
  rankMarkPlacement(r, sid, p.tier);
  return out;
}

/* 정상 완료 경기 1건 — 시즌 경기 수 · 최근 경기 시각 · 점수 도달 시각 */
function rankOnGame(pointsChanged){
  const r = rankState(), now = rankNow();
  r.seasonGames += 1; r.lastGameAt = now;
  if(pointsChanged) r.reachedAt = now;
  return r;
}

/* 지금 티어까지 중 이번 시즌 장부에 없는 티어를 장부에 적고 그 이름들을 돌려준다(= 이번에 보상을 줄 티어).
   두 번 부르면 두 번째는 빈 배열이다. 지급은 Api.claimTierReward 만 한다. */
function rankNewlyAchieved(tier){
  const sid = rankSeasonIdNow(); if(!sid) return [];
  const r = rankState(), list = r.achieved[sid] || (r.achieved[sid] = []);
  const names = RANK_TIERS.map(t => t.name).concat([RANK_CHALLENGER]);
  const out = [];
  for(let i = 1; i <= rankTierIndex(tier); i++){
    const n = names[i];
    if(list.indexOf(n) < 0){ list.push(n); out.push(n); }
  }
  return out;
}

/* 내 계정을 챌린저 심사용 한 줄로 */
function rankMyAccount(){
  const r = rankState();
  return { uid:'me', points:rankInt(G.player.points2), seasonGames:r.seasonGames, lastGameAt:r.lastGameAt,
           reachedAt:r.reachedAt || 0, sanctioned:false, test:false };
}

/* 티어 표(01-data.js TIER_TABLE)의 승점 구간을 위 표로 채운다 — 구간 숫자의 출처는 이 파일 하나다. */
(function(){
  if(typeof TIER_TABLE === 'undefined') return;
  TIER_TABLE.forEach(t => {
    if(t.name === RANK_CHALLENGER){ t.lo = RANK_CHAL.minPoints; t.hi = null; return; }
    const i = RANK_TIERS.findIndex(x => x.name === t.name); if(i < 0) return;
    t.lo = RANK_TIERS[i].lo;
    t.hi = (i + 1 < RANK_TIERS.length) ? RANK_TIERS[i + 1].lo : RANK_CHAL.minPoints;
  });
})();
