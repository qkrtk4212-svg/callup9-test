/* ══════════════════════════════════════════════════════════════
   13-season.js — 시즌 미션 (v217)
   [사용자 지시] "미션에 시즌 보상 추가. 3개월 기준으로 둔 시즌에 이룰 만한
                 다양한 업적들을 미션으로 마련할 것."
   ──────────────────────────────────────────────────────────────
   설계 요지
    · 시즌은 달력 분기다(v239 — seasonDefByNo · 3개월 단위). 날짜 경계는 일일/주간 리셋과
      같은 RESET_HOUR(04:00) 기준이다 — 시즌 첫날 04:00 에 열리고 마지막 날의
      다음 날 04:00 에 닫힌다. 시각은 반드시 Api.now() 로 읽는다.
    · 진행 상태는 G.season 하나에 모은다(세이브/복원은 02-state.js 가 이미 연결).
        { id, startedAt, stats:{…}, claimed:[], history:[{id,stats,claimed,endedAt}] }
      시즌 id 가 바뀌면 이전 시즌을 history 로 보내고(최대 4개) 통계를 비운다.
    · 집계는 **발생 지점에서 한 줄 훅**으로 올린다(Season.track / Season.onGame).
      훅은 전부 `if(window.Season)` 로 감싸 이 파일이 빠져도 게임이 죽지 않게 한다.
    · 보상 지급은 api.js 의 Api.claimSeason() 만 한다(재화 변경은 Api 를 통해서만 —
      api.js 설계 원칙 1). 이 파일은 판정·집계·표시만 맡는다.
   ※ 클래식 스크립트다. 파일 간 전역 스코프를 공유하므로 로드 순서가 곧 의존 순서다.
   ══════════════════════════════════════════════════════════════ */

/* ── 시즌 정의 ────────────────────────────────────────────────────
   start/end 는 KST 달력 날짜. 서버 전환 시 서버가 같은 표를 들고 판정한다
   (docs/SEASON.md, docs/SERVER_CONTRACT.md /season/claim). */
/* v239 [사용자 지시 30차] "1,2,3,4분기 각각을 개별 시즌으로 지정."
   시즌 = 달력 분기(1~3월 · 4~6월 · 7~9월 · 10~12월). 첫 시즌 S1 = 2026년 4분기(베타 시즌 1 — 날짜 그대로),
   그 뒤로 분기마다 S2 · S3 … 가 끊김 없이 이어진다. 표를 손으로 늘리지 않는다 — 번호에서 날짜를 만든다.
   랭크 승점 이월(80%) · 챌린저 정원 · 최초 티어 달성 보상도 이 시즌 id 를 쓴다(src/01-rank.js). */
const SEASON_FIRST = { year:2026, quarter:4, name:'베타 시즌 1' };
function seasonDefByNo(n){
  const k = SEASON_FIRST.year * 4 + (SEASON_FIRST.quarter - 1) + (n - 1);
  const y = Math.floor(k / 4), q = k % 4 + 1, m1 = (q - 1) * 3 + 1, m3 = m1 + 2;
  const p2 = v => (v < 10 ? '0' : '') + v;
  return { id:'S' + n, no:n, year:y, quarter:q,
           name:(n === 1) ? SEASON_FIRST.name : (y + ' ' + q + '분기 시즌'),
           start:y + '-' + p2(m1) + '-01', end:y + '-' + p2(m3) + '-' + p2(new Date(y, m3, 0).getDate()) };
}
/* 그 시각이 드는 시즌 번호(1부터 · S1 시작 전이면 0 이하). 경계는 분기 첫날 RESET_HOUR 시 — 그래서 시각에서 RESET_HOUR 시간을 빼고 달력을 본다. */
function seasonNoAt(ms){
  const d = new Date(ms - RESET_HOUR * 3600000);
  return d.getFullYear() * 4 + Math.floor(d.getMonth() / 3) - (SEASON_FIRST.year * 4 + (SEASON_FIRST.quarter - 1)) + 1;
}
/* 지금 볼 시즌 정의들 — 직전 시즌과 이번 시즌(S1 전이면 S1 하나). */
function seasonDefs(nowMs){
  const n = Math.max(1, seasonNoAt(nowMs));
  return (n > 1) ? [seasonDefByNo(n - 1), seasonDefByNo(n)] : [seasonDefByNo(1)];
}

/* ── 시즌 미션표 ──────────────────────────────────────────────────
   cat   : 경기 | 타격 | 투구 | 주루 | 수집 | 성장 | 활동 | 완주
   metric: stats 키(문자열) 또는 (stats, state) => 숫자
   reward: { points, tickets?, cardId? }  — cardId 는 ALL_CARDS 의 실제 id 여야 한다.
   목표치는 '3개월 동안 가볍게 플레이하면 닿는 수준' 으로 잡았다
   (하루 1경기 × 90일 = 90경기 기준, 30경기·25승은 그 1/3 수준). */
const SEASON_MISSIONS = [
  // 경기
  { id:'s_first',    cat:'경기', name:'시즌 첫 출전',   desc:'시즌 중 경기를 1회 치른다',          metric:'games',      target:1,   reward:{points:300} },
  { id:'s_g10',      cat:'경기', name:'10경기 출전',    desc:'시즌 중 경기를 10회 치른다',         metric:'games',      target:10,  reward:{points:1000} },
  { id:'s_g30',      cat:'경기', name:'30경기 출전',    desc:'시즌 중 경기를 30회 치른다',         metric:'games',      target:30,  reward:{points:3000, tickets:3} },
  { id:'s_w10',      cat:'경기', name:'10승 달성',      desc:'시즌 중 10승을 거둔다',              metric:'wins',       target:10,  reward:{points:2000} },
  { id:'s_w25',      cat:'경기', name:'25승 달성',      desc:'시즌 중 25승을 거둔다',              metric:'wins',       target:25,  reward:{points:5000} },
  { id:'s_streak3',  cat:'경기', name:'3연승',          desc:'3경기를 연달아 이긴다',              metric:'streakBest', target:3,   reward:{points:1500} },
  { id:'s_streak5',  cat:'경기', name:'5연승',          desc:'5경기를 연달아 이긴다',              metric:'streakBest', target:5,   reward:{points:3000} },
  // 타격
  { id:'s_hr10',     cat:'타격', name:'홈런 10개',      desc:'시즌 누적 홈런 10개',                metric:'hr',         target:10,  reward:{points:2000} },
  { id:'s_hits100',  cat:'타격', name:'안타 100개',     desc:'시즌 누적 안타 100개',               metric:'hits',       target:100, reward:{points:2500} },
  // 투구
  { id:'s_so50',     cat:'투구', name:'탈삼진 50개',    desc:'시즌 누적 탈삼진 50개',              metric:'so',         target:50,  reward:{points:2000} },
  // 주루
  { id:'s_sb10',     cat:'주루', name:'도루 10개',      desc:'시즌 누적 도루 10개',                metric:'sb',         target:10,  reward:{points:1500} },
  // 수집
  { id:'s_gacha30',  cat:'수집', name:'카드 뽑기 30회', desc:'시즌 중 카드를 30장 뽑는다',         metric:'gacha',      target:30,  reward:{points:1000} },
  { id:'s_new20',    cat:'수집', name:'새 카드 20종',   desc:'처음 얻는 카드 20종을 모은다',       metric:'newCards',   target:20,  reward:{points:2000} },
  // 성장
  { id:'s_train10',  cat:'성장', name:'카드 강화 10회', desc:'훈련으로 카드를 10회 강화한다',      metric:'trains',     target:10,  reward:{points:1500} },
  // 활동
  { id:'s_shop3',    cat:'활동', name:'굿즈샵 구매 3회', desc:'굿즈샵에서 3회 구매한다',           metric:'shop',       target:3,   reward:{points:1000} },
  { id:'s_login20',  cat:'활동', name:'출석 20일',      desc:'시즌 중 20일 접속한다',              metric:s=>(s.loginDays||[]).length, target:20, reward:{points:3000, tickets:5} },
  { id:'s_daily15',  cat:'활동', name:'홈인 보상 15회', desc:'일일 미션 홈인 보상을 15회 받는다',  metric:'daily',      target:15,  reward:{points:2000} },
  { id:'s_weekly2',  cat:'활동', name:'주간 보상 완주 2회', desc:'주간 보상 7차전까지 2번 완주한다', metric:'weekly',   target:2,   reward:{points:3000} },
  // 완주 — 나머지 전부 달성
  { id:'s_complete', cat:'완주', name:'시즌 완주',      desc:'다른 시즌 미션을 전부 달성한다',
    metric:(s, st)=>SEASON_MISSIONS.filter(m=>m.id!=='s_complete' && Season.progress(m, st).done).length,
    target:18, reward:{points:10000, cardId:'b105'} },
];
const SEASON_CATS = ['경기','타격','투구','주루','수집','성장','활동','완주'];
const SEASON_HISTORY_MAX = 4;
// 완주 미션의 목표 = 나머지 미션 수. 표가 늘어도 손으로 맞출 필요가 없다.
SEASON_MISSIONS.filter(m=>m.cat==='완주').forEach(m=>{ m.target = SEASON_MISSIONS.length - 1; });

function seasonBlankStats(){
  return { games:0, wins:0, losses:0, draws:0, streak:0, streakBest:0,
           hr:0, hits:0, so:0, sb:0, runs:0,
           gacha:0, newCards:0, trains:0, shop:0, daily:0, weekly:0, loginDays:[] };
}
/* 'YYYY-MM-DD' → 그 날 RESET_HOUR 시각(ms, 기기 로컬 타임존). dayOffset 으로 다음날 경계를 만든다. */
function seasonBoundaryMs(ymd, dayOffset){
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(ymd||''));
  if(!m) return NaN;
  return new Date(+m[1], +m[2]-1, +m[3] + (dayOffset||0), RESET_HOUR, 0, 0, 0).getTime();
}
function seasonFmtDate(ymd){ return String(ymd||'').replace(/-/g,'.'); }

const Season = {
  /* 지금 표시해야 할 시즌. 진행 중인 것이 없으면 마지막으로 시작했던 시즌을 '종료' 로,
     아직 아무 시즌도 시작하지 않았으면 첫 시즌을 '예정' 으로 돌려준다. */
  current(){
    const now = (typeof Api!=='undefined' && Api.now) ? Api.now() : Date.now();
    const defs = seasonDefs(now).map(d=>{
      const startMs = seasonBoundaryMs(d.start, 0), endMs = seasonBoundaryMs(d.end, 1);
      const status = (now < startMs) ? 'upcoming' : (now >= endMs ? 'ended' : 'active');
      return Object.assign({}, d, { startMs, endMs, status });
    });
    return defs.find(d=>d.status==='active')
        || defs.filter(d=>d.status==='ended').pop()
        || defs[0];
  },
  /* G.season 을 늦게 만든다. 시즌 id 가 바뀌면 이전 시즌을 history 로 보내고 비운다. */
  state(){
    const cur = Season.current();
    const curId = cur ? cur.id : null;
    let s = G.season;
    if(!s || typeof s!=='object'){
      s = G.season = { id:curId, startedAt:(typeof Api!=='undefined'&&Api.now)?Api.now():Date.now(),
                       stats:seasonBlankStats(), claimed:[], history:[] };
    }
    if(!Array.isArray(s.history)) s.history = [];
    if(s.id !== curId){
      // 시즌 교체 — 이전 시즌을 보관(최대 SEASON_HISTORY_MAX)하고 처음부터
      if(s.id){
        s.history.unshift({ id:s.id, stats:s.stats||seasonBlankStats(), claimed:(s.claimed||[]).slice(),
                            endedAt:(typeof Api!=='undefined'&&Api.now)?Api.now():Date.now() });
        s.history = s.history.slice(0, SEASON_HISTORY_MAX);
      }
      s.id = curId;
      s.startedAt = (typeof Api!=='undefined'&&Api.now)?Api.now():Date.now();
      s.stats = seasonBlankStats();
      s.claimed = [];
    }
    // 구 세이브/부분 상태 보정 — 빠진 통계 키는 0 으로 채운다
    if(!s.stats || typeof s.stats!=='object') s.stats = seasonBlankStats();
    const blank = seasonBlankStats();
    Object.keys(blank).forEach(k=>{
      if(k==='loginDays'){ if(!Array.isArray(s.stats.loginDays)) s.stats.loginDays = []; }
      else if(typeof s.stats[k]!=='number' || !isFinite(s.stats[k])) s.stats[k] = 0;
    });
    if(!Array.isArray(s.claimed)) s.claimed = [];
    return s;
  },
  /* 단순 카운터. ev: stats 키 ('gacha','newCards','trains','shop','daily','weekly',…) 또는 'login'.
     시즌이 진행 중이 아니면(종료/예정) 세지 않는다 — 닫힌 시즌의 업적은 더 늘지 않는다. */
  track(ev, n){
    const cur = Season.current();
    if(!cur || cur.status!=='active') return null;
    const s = Season.state();
    n = (typeof n==='number' && isFinite(n)) ? n : 1;
    if(ev==='login'){
      const day = (typeof lbToday==='function') ? lbToday() : new Date().toDateString();
      if(s.stats.loginDays.indexOf(day) < 0) s.stats.loginDays.push(day);
      return s.stats.loginDays.length;
    }
    if(!(ev in s.stats) || ev==='loginDays') return null;
    s.stats[ev] = (s.stats[ev]||0) + n;
    return s.stats[ev];
  },
  /* 경기 1건. g 는 saveGameRecord() 가 돌려준 기록(또는 {box,score1}) — 데모 기록은 세지 않는다. */
  onGame(g, won, draw){
    const cur = Season.current();
    if(!cur || cur.status!=='active') return null;
    if(g && g.demo) return null;
    const s = Season.state(), st = s.stats;
    const box = (g && g.box) ? g.box : (G.battle && G.battle.box) || null;
    const me = (box && box.player) ? box.player : {batters:[], pitchers:[], h:0};
    const sum = (arr, k)=>(arr||[]).reduce((a,x)=>a+((x && x[k])|0), 0);
    st.games += 1;
    if(won){ st.wins += 1; st.streak += 1; if(st.streak > st.streakBest) st.streakBest = st.streak; }
    else if(draw){ st.draws += 1; }           // 무승부는 연승을 끊지 않는다(기록실 currentStreak 와 다르게, 시즌은 관대하게)
    else { st.losses += 1; st.streak = 0; }
    st.hr   += sum(me.batters, 'hr');
    st.hits += (typeof me.h==='number') ? me.h : sum(me.batters, 'h');
    st.so   += sum(me.pitchers, 'so');
    st.sb   += sum(me.batters, 'sb');
    st.runs += (g && typeof g.score1==='number') ? g.score1 : sum(me.batters, 'r');
    return st;
  },
  /* 미션 진행 — {cur, target, done, claimed} */
  progress(m, st){
    st = st || Season.state();
    const stats = st.stats || seasonBlankStats();
    let cur = 0;
    try{ cur = (typeof m.metric==='function') ? m.metric(stats, st) : (stats[m.metric]|0); }catch(e){ cur = 0; }
    cur = Math.max(0, cur|0);
    const claimed = (st.claimed||[]).indexOf(m.id) >= 0;
    return { cur: Math.min(cur, m.target), target:m.target, done: cur >= m.target, claimed };
  },
  missionById(id){ return SEASON_MISSIONS.find(m=>m.id===id) || null; },
  claimableCount(){
    const st = Season.state();
    return SEASON_MISSIONS.filter(m=>{ const p = Season.progress(m, st); return p.done && !p.claimed; }).length;
  },
  claimedCount(){ return SEASON_MISSIONS.filter(m=>(Season.state().claimed||[]).indexOf(m.id)>=0).length; },
  /* 남은 기간 문구 — D-n / 종료 / 시작 전 */
  ddayText(cur){
    cur = cur || Season.current();
    if(!cur) return '';
    const now = (typeof Api!=='undefined' && Api.now) ? Api.now() : Date.now();
    if(cur.status==='ended') return '종료';
    if(cur.status==='upcoming'){ return 'D-'+Math.max(1, Math.ceil((cur.startMs-now)/86400000))+' 시작'; }
    const left = Math.ceil((cur.endMs - now)/86400000);
    return left <= 1 ? '마지막 날' : ('D-'+left);
  },
  rewardText(r){
    const a = [];
    if(r.points)  a.push((r.points|0).toLocaleString()+'P');
    if(r.tickets) a.push('대전권 '+r.tickets);
    if(r.cardId){ const c = (typeof findCard==='function') ? findCard(r.cardId) : null; a.push(c ? ('카드 '+c.name+'('+c.tier+')') : '카드 1장'); }
    return a.join(' · ');
  },
};
window.Season = Season;

/* ── 미션 화면 '시즌' 탭 본문 — renderMissionScreen 이 _msTab==='season' 일 때 부른다 ── */
function missionSeasonHTML(){
  const cur = Season.current();
  const st  = Season.state();
  const total = SEASON_MISSIONS.length;
  const claimed = Season.claimedCount();
  const groups = SEASON_CATS.map(cat=>{
    const ms = SEASON_MISSIONS.filter(m=>m.cat===cat);
    if(!ms.length) return '';
    const rows = ms.map(m=>{
      const p = Season.progress(m, st);
      const cls = 'ms-row ms-srow' + (p.claimed ? ' claimed' : (p.done ? ' on' : ''));
      const btnTxt = p.claimed ? '수령 완료' : (p.done ? '보상 수령' : '진행 중');
      const pct = Math.round(p.cur / p.target * 100);
      return '<li class="'+cls+'" data-sm="'+m.id+'">'
        +   '<span class="ms-bs"><span>'+m.cat+'</span></span>'
        +   '<span class="ms-tx"><strong>'+m.name+'</strong><small>'+m.desc+'</small>'
        +     '<span class="ms-sprog"><i style="width:'+pct+'%"></i></span>'
        +     '<small class="ms-srw">보상 '+Season.rewardText(m.reward)+'</small></span>'
        +   '<span class="ms-sright">'
        +     '<span class="ms-scnt">'+p.cur.toLocaleString()+' / '+p.target.toLocaleString()+'</span>'
        +     '<button type="button" class="ms-btn" '+((p.done && !p.claimed) ? '' : 'disabled')
        +       ' onclick="claimSeasonMission(\''+m.id+'\')">'+btnTxt+'</button>'
        +   '</span>'
        + '</li>';
    }).join('');
    return '<div class="ms-cat">'+cat+'</div><ul class="ms-list">'+rows+'</ul>';
  }).join('');
  const dd = Season.ddayText(cur);
  return '<div class="ms-season" data-season="'+(cur?cur.id:'')+'">'
    + '<div class="ms-head"><h4>'+(cur?cur.name:'시즌')+'</h4><span>'+claimed+' / '+total+'</span></div>'
    + '<div class="ms-ssub"><span>'+(cur?(seasonFmtDate(cur.start)+' ~ '+seasonFmtDate(cur.end)):'')+'</span>'
    +   '<b class="ms-sdday'+(cur&&cur.status!=='active'?' off':'')+'">'+dd+'</b></div>'
    + '<div class="ms-bar"><i style="width:'+(claimed/total*100)+'%"></i></div>'
    + groups
    + '<p class="ms-note">시즌 미션은 시즌 종료일 다음 날 새벽 '+RESET_HOUR+'시에 마감되며, 다음 시즌이 열리면 진행도가 초기화됩니다. '
    +   '받지 않은 보상은 다음 시즌 시작 전까지 수령할 수 있습니다.</p>'
    + '</div>';
}

/* ── 시즌 미션 보상 수령 — 판정·지급은 Api.claimSeason(LocalBackend) 가 한다 ── */
function claimSeasonMission(id){
  const m = Season.missionById(id);
  if(!m){ gameToast('시즌 미션', '알 수 없는 미션입니다.', '#ff6b6b'); return Promise.resolve(null); }
  const row = document.querySelector('#s-mission .ms-srow[data-sm="'+id+'"]');
  const btn = row ? row.querySelector('.ms-btn') : null;
  if(btn) btn.disabled = true;
  return Api.claimSeason(id).then(r=>{
    if(!r.ok){
      if(r.code==='ALREADY_CLAIMED'){
        // 이미 받은 보상 — 버튼을 되살리면 '수령 완료' 가 다시 눌리는 상태가 된다(v217 QA S3).
        // 로컬 claimed 에 없으면(원격 서버가 거절한 경우) 서버 판정을 받아 적고, 상태대로 다시 그린다.
        const st = Season.state();
        if(st.claimed.indexOf(id) < 0){ st.claimed.push(id); if(typeof markSave==='function') markSave(); }
        if(document.getElementById('ms-body')) renderMissionScreen();
        gameToast('시즌 미션', r.message, '#7a90b0');
        return r;
      }
      if(btn) btn.disabled = false;
      if(r.code!=='IN_FLIGHT') gameToast('시즌 미션', r.message, '#ff6b6b');
      return r;
    }
    saveGame();
    const got = r.data || {};
    return playClaimFx(row).then(()=>{   // v220: 롤백(v218 연출)
      const rows = [];
      if(got.points)  rows.push({label:'포인트', value:'+ '+(got.points|0).toLocaleString()+' P'});
      if(got.tickets) rows.push({label:'대전권', value:'+ '+got.tickets});
      if(got.cardId){ const c = (typeof findCard==='function') ? findCard(got.cardId) : null; rows.push({label:'카드', value:c ? c.name : got.cardId}); }
      openRewardModal('시즌 미션 보상', 'assets/icon-reward.png', rows, m.name + ' 달성');
      if(document.getElementById('ms-body')) renderMissionScreen();
      if(typeof updateLobby==='function') updateLobby();
      return r;
    });
  }).catch(e=>{ if(btn) btn.disabled = false; console.warn('[season] claim 실패', e); return null; });
}
