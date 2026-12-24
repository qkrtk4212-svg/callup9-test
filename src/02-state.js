/* ══════════════════════════════════════════════════════════════
   02-state.js — 전역 상태 G, 유틸, 세이브/복원, 대전권 회복, 카드 훈련 상태
   원본 game.js 338~691행에서 분할 (v95).
   ※ 클래식 스크립트다. 파일 간 전역 스코프를 공유하므로 로드 순서가
     곧 의존 순서다. game.html 의 <script> 순서를 바꾸지 말 것.
     (인라인 onclick 60곳이 전역 함수를 참조해 ES module 로 못 바꾼다)
   ══════════════════════════════════════════════════════════════ */

/* ── 한국어 조사 ───────────────────────────────────────────────────────────
   카드 이름 뒤에 '을/이' 를 **하드코딩**해 두어 받침 없는 이름에서 문장이 틀렸다.
     실측(플레이 영상): "은행나무 원수을 삼진 처리!"  → 원수**를**
   받침 유무로 골라 준다. 숫자로 끝나는 이름('별점 5.0', '각서 12장')도 흔하므로
   읽는 소리 기준으로 받침을 판정한다(0 영·1 일·3 삼·6 육·7 칠·8 팔 = 받침 있음). */
const _JOSA_DIGIT_JONG = [true,true,false,true,false,false,true,true,true,false];  // 0~9
function josa(word, withJong, noJong){
  const s = String(word == null ? '' : word).trim();
  if(!s) return withJong;
  const last = s[s.length-1];
  const code = last.charCodeAt(0);
  if(code >= 0xAC00 && code <= 0xD7A3) return ((code-0xAC00) % 28) ? withJong : noJong;
  if(last >= '0' && last <= '9') return _JOSA_DIGIT_JONG[+last] ? withJong : noJong;
  return withJong;          // 영문·기호로 끝나면 받침 있는 쪽(한국어 표기 관용)
}

// ════════════════════════════════ STATE ════════════════════════════════
const SAVE_KEY = 'callupNine.save.v86';
const TICKET_REGEN_MS = 2*60*60*1000;      // v86: 대전권 1장 자동 회복 주기 = 2시간

const G = {
  daily:null,
  weekly:null,            // v167: 주간 보상 {date, day, cycle}
  lbWeek:null,            // v169: 주간 리더보드 집계 {key, rp, w, l, d, hr}
  rank:null,              // v239: 랭크 운영 상태 {scale, seasonId, seasonGames, lastGameAt, reachedAt, achieved, chalDay, last}  (01-rank.js 가 소유)
  season:null,            // v217: 시즌 미션 진행 {id, stats:{...}, claimed:[], startedAt}  (13-season.js 가 소유)
  mail:null,              // v217: 우편함 상태 {read:[], claimed:[], deleted:[], seenAt}      (14-mailbox.js 가 소유)
  ticketAt:null,          // v86: 대전권 회복 기준 시각(ms). 만수위면 항상 now 로 리셋.
  player:{name:'User',points:20000,tickets:3,tier:'아이언',wins:0,losses:0,points2:0,adGachaCount:0,
    gachaTotal:0,                      // v167: 누적 뽑기 수(마일스톤 산정 기준)
    title:'none', avatar:'initial',    // v167: 장착 칭호 / 프로필 이미지
    club:null,                         // v169: 리더보드 응원 구단
    adCards:[],adActive:null,          // v112: 구단 AD카드 보유 목록 / 장착 중인 구단
    stadium:'empty', ownedStadiums:['empty'],   // v2.7: 굿즈샵 — 보유/장착 구장
    // v2.4: 유저 캐릭터 — 게임 시작 시 부여, 무제한 콜업 가능
    userChar:{
      id:'uc', name:'User', type:'userchar', tier:'캐치볼러',
      def:20, atk:20, spd:20,
      // 등급 구간 안에서 각 스탯이 다음 1 상승까지의 누적 진행도
      expDef:0, expAtk:0, expSpd:0,
      em:'⭐', pos:'유저캐'
    }
  },
  collection:[],
  deck:{pitcher:null,bullpen:[null,null],batters:[null,null,null,null]},
  decks:[],
  activeDeckId:'deck1',
  editingDeckId:'deck1',
  activePool:'pitcher',
  colFilter:'all',
  colTeam:'all',           // v112: 도감 구단별 보기 필터
  colTab:'all',            // v115: 도감 탭 상태 (all|pitcher|batter|teams|items)
  autoTactic:false,        // 작전 자동/수동 토글 (자동 시 강공·정공법 고정)
  battle:null,
  history:[]
};

// 신규: 게임 속도/스킵
let gameSpeed = 1;     // 1, 2, 3
let gameSkipped = false;
let inningSkip = false;   // 이닝 스킵: 현재 하프이닝 끝까지 즉시 진행

// 경기장 좌표/베이스는 Canvas 엔진(하단)에서 정의

// ════════════════════════════════ UTILS ════════════════════════════════
const $ = id => document.getElementById(id);
const sleep = ms => {
  if(gameSkipped || inningSkip) return Promise.resolve();
  return new Promise(r=>setTimeout(r, ms/gameSpeed));
};
const rand = (n=100) => Math.floor(Math.random()*n)+1;
const choice = arr => arr[Math.floor(Math.random()*arr.length)];


// v101: lobby 추가 — 로비 자체 하단바를 없애고 전역 하단바 하나로 통일한다.
// v169: 미션 화면에도 하단바를 노출한다. 로비에서만 들어올 수 있는 화면이라
//   하단바가 없으면 뒤로가기 버튼 외에는 다른 메뉴로 갈 길이 없었다.
//   미션은 하단바의 탭이 아니므로 활성 표시는 홈(lobby)에 준다.
const COMMON_NAV_SCREENS = ['lobby','gacha','gres','deck','col','records','shop','result','mission','leaderboard'];
const COMMON_NAV_MAP = {gres:'gacha', result:'records', mission:'lobby', leaderboard:'records'};
function commonNavMarkup(){
  return `<nav class="app-bottom-nav" aria-label="주 메뉴">
    <button data-nav="lobby" onclick="goScreen('lobby')"><span class="lb-i lb-i-home"></span><span>홈</span></button>
    <button data-nav="deck" onclick="goScreen('deck')"><span class="lb-i lb-i-deck"></span><span>덱</span></button>
    <button data-nav="col" onclick="goScreen('col')"><span class="lb-i lb-i-col"></span><span>도감</span></button>
    <button data-nav="records" onclick="goScreen('records')"><span class="lb-i lb-i-records"></span><span>기록실</span></button>
    <button data-nav="shop" onclick="goScreen('shop')"><span class="lb-i lb-i-shop"></span><span>굿즈샵</span></button>
  </nav>`;
}
// v101: 하단바를 화면마다 하나씩 심던 것을 body 직속 단일 요소로 바꿨다.
//   기존 구조에서는 화면 전환 때 옛 하단바가 사라지고 새 하단바가 나타나면서
//   화면 진입 애니메이션까지 같이 타 '깜빡임'이 생겼고, 화면별 CSS 차이로
//   크기·위치가 미세하게 달라질 수 있었다.
//   이제 하나뿐이므로 어떤 메뉴에서도 정확히 같은 크기·위치이고, 전환 애니메이션과 무관하다.
function ensureCommonNavs(){
  const g = document.getElementById('global-nav');
  if(g && !g.children.length){
    const tmp = document.createElement('div');
    tmp.innerHTML = commonNavMarkup();
    const inner = tmp.firstElementChild;
    g.innerHTML = inner ? inner.innerHTML : tmp.innerHTML;
  }
  // 화면 안에 남아 있는 구버전 하단바는 제거한다(중복 id/버튼 방지)
  document.querySelectorAll('.scr > .app-bottom-nav').forEach(n => n.remove());
}
// 현재 화면이 하단바를 쓰는 화면인지
function navVisibleFor(screen){ return COMMON_NAV_SCREENS.indexOf(screen) >= 0; }
function syncCommonNav(screen){
  const active = COMMON_NAV_MAP[screen] || screen;
  const g = document.getElementById('global-nav');
  if(g){
    g.classList.toggle('on', navVisibleFor(screen));
    g.querySelectorAll('button[data-nav]').forEach(b => b.classList.toggle('on', b.dataset.nav === active));
  }
}

function blankBatter(c){return{name:c?.name||'선수',pos:c?.pos||((c?.type==='pitcher')?'투':'타'),pa:0,ab:0,r:0,h:0,rbi:0,bb:0,so:0,hr:0,sb:0,d2:0,d3:0,avg:0};}
function blankPitcher(c){return{name:c?.name||'투수',result:'',outs:0,h:0,hr:0,sb:0,bb:0,so:0,r:0,er:0,era:0};}
function initLiveBox(d1,d2){return{player:{name:G.player.name,batters:d1.batters.map(blankBatter),pitchers:[d1.pitcher,...(d1.bullpen||[])].filter(Boolean).map(blankPitcher),h:0,e:0,bb:0},ai:{name:'AI 상대',batters:d2.batters.map(blankBatter),pitchers:[d2.pitcher,...(d2.bullpen||[])].filter(Boolean).map(blankPitcher),h:0,e:0,bb:0},events:[]};}
function boxFindBatter(team,name){let b=team.batters.find(x=>x.name===name);if(!b){b=blankBatter({name});team.batters.push(b);}return b;}
function boxFindPitcher(team,name){let p=team.pitchers.find(x=>x.name===name);if(!p){p=blankPitcher({name});team.pitchers.push(p);}return p;}
function recordLiveSteal(sideTag,runner,pitcher,success){if(!success||!runner)return;const box=G.battle&&G.battle.box;if(!box)return;const offense=sideTag==='player'?box.player:box.ai,defense=sideTag==='player'?box.ai:box.player;const b=boxFindBatter(offense,runner.name||runner),p=boxFindPitcher(defense,pitcher?.name||pitcher||'투수');b.sb=(b.sb||0)+1;p.sb=(p.sb||0)+1;}
function recordLiveAtBat(sideTag,batter,pitcher,res,inning){
  const box=G.battle&&G.battle.box;if(!box||!res||!res.event)return;
  /* 타구·포구·주루 사운드는 src/06-render.js 의 실제 애니메이션 프레임에서 재생한다.
     다만 **연출 프레임이 없는 국면**(볼넷·다득점)은 여기서 낸다.
     v147 에서 오디오 엔진을 교체하며 이 블록이 통째로 사라져 있었다 — v156 에서 복구. */
  try{
    if(typeof SFX!=='undefined' && !gameSkipped && !inningSkip){
      const _oc = res.event.outcome;
      if(_oc==='볼넷') SFX.play('walk', {gain:0.9});
      if((res.runs||0) >= 2) SFX.play('lead_change', {gain:0.8});
      else if((res.runs||0) === 1) SFX.play('run_score', {gain:0.85});
    }
  }catch(e){}
  const offense=sideTag==='player'?box.player:box.ai, defense=sideTag==='player'?box.ai:box.player;
  const b=boxFindBatter(offense,batter.name), p=boxFindPitcher(defense,pitcher.name), ev=res.event, oc=ev.outcome;
  b.pa++;const walk=oc==='볼넷', hit=['1루타','2루타','3루타','홈런'].includes(oc), strike=(oc==='삼진'||ev.outType==='삼진');
  if(walk){b.bb++;offense.bb++;p.bb++;}else b.ab++;
  if(hit){b.h++;offense.h++;p.h++;if(oc==='2루타')b.d2++;if(oc==='3루타')b.d3++;if(oc==='홈런'){b.hr++;p.hr++;}}
  if(strike){b.so++;p.so++;}
  const outs=(res.isOut?1:0)+(ev.extraOut?1:0);p.outs+=outs;
  const runs=res.runs||0;b.r+=runs;
  b.rbi+=Math.max(0, runs-((ev.noRbi)||0));   // v165: 병살타 득점은 타점 불인정(KBO 규칙 9.04(b))
  p.r+=runs;p.er+=runs;
  if(oc==='실책'){defense.e++;}
  if(ev.errSong){defense.e++;}   // v87: 악송구 진루 = 수비 실책(E) 기록
  if(ev.steal&&ev.steal.attempted&&ev.steal.success)recordLiveSteal(sideTag,ev.steal.runner,pitcher,true);
  b.avg=b.ab?b.h/b.ab:0;p.era=p.outs?(p.er*27/p.outs):0;
  box.events.push({inning:inning+1,side:sideTag,batter:b.name,pitcher:p.name,outcome:oc,outType:ev.outType||'',runs});
}
function fmtIP(outs){return Math.floor((outs||0)/3)+'.'+((outs||0)%3);}
function safeClone(o){return JSON.parse(JSON.stringify(o));}
// v113: 시범 기록의 선수 이름을 현재 카드 마스터에서 가져온다.
//   기존엔 '민준·도윤·시우·하준' 같은 가공 이름이 박혀 있어 카드 데이터와 어긋났다.
function sampleNames(type, n, offset){
  const pool = ALL_CARDS.filter(c=>c.type===type);
  const out=[];
  for(let k=0;k<n;k++){ const c=pool[(offset+k*7)%pool.length]; out.push(c?c.name:'선수'+(k+1)); }
  return out;
}
// 구 카드(27종) 이름 → 신 카드 이름. 투수/타자는 박스스코어에서 배열이 다르므로 따로 푼다.
//  주의: CARD_MIGRATE_V111 은 이 파일 아래쪽에서 const 로 선언된다. 모듈 로드 시점에
//  참조하면 TDZ ReferenceError 로 파일 실행이 통째로 중단되므로(typeof 가드도 안 통한다)
//  최초 사용 시점에 1회 계산하는 지연 초기화로 둔다.
let _recNameMap = null;
function recordNameMap(){
  if(_recNameMap) return _recNameMap;
  const OLD_P = {p1:'이백수',p2:'박취미',p3:'김초보',p4:'김동네',p5:'박주말',p6:'이용호',
                 p7:'김리거',p8:'박정식',p9:'김체대',p10:'이군필',p11:'박재능',p12:'이신인'};
  const OLD_B = {b1:'김아마',b2:'박취미',b3:'이백수',b4:'김동네',b5:'박여가',b6:'이주말',b7:'정평일',
                 b8:'김리거',b9:'박정식',b10:'정사회',b11:'김체대',b12:'박유망',b13:'이군필',
                 b14:'박재능',b15:'이신인'};
  const nameOf = id => { const c=ALL_CARDS.find(x=>x.id===id); return c?c.name:null; };
  const build = tbl => { const m={};
    for(const oid in tbl){ const nid=CARD_MIGRATE_V111[oid]; const nn=nid?nameOf(nid):null; if(nn) m[tbl[oid]]=nn; }
    return m; };
  _recNameMap = { pitcher: build(OLD_P), batter: build(OLD_B) };
  return _recNameMap;
}
function migrateRecordNames(list){
  const MAP=recordNameMap();
  let n=0;
  (list||[]).forEach(g=>{
    if(!g || !g.box) return;
    ['player','ai'].forEach(side=>{
      const sd=g.box[side]; if(!sd) return;
      (sd.batters||[]).forEach(b=>{ const raw=String(b.name||'').replace(/^AI /,'');
        const nn=MAP.batter[raw];
        if(nn){ b.name = b.name.indexOf('AI ')===0 ? 'AI '+nn : nn; n++; } });
      (sd.pitchers||[]).forEach(p=>{ const raw=String(p.name||'').replace(/^AI /,'');
        const nn=MAP.pitcher[raw];
        if(nn){ p.name = p.name.indexOf('AI ')===0 ? 'AI '+nn : nn; n++; } });
    });
    (g.box.events||[]).forEach(ev=>{
      const bn=MAP.batter[String(ev.batter||'').replace(/^AI /,'')];
      if(bn) ev.batter = String(ev.batter).indexOf('AI ')===0 ? 'AI '+bn : bn;
      const pn=MAP.pitcher[String(ev.pitcher||'').replace(/^AI /,'')];
      if(pn) ev.pitcher = String(ev.pitcher).indexOf('AI ')===0 ? 'AI '+pn : pn;
    });
  });
  return n;
}

function makeSampleRecord(i,win,score1,score2){
  const today=new Date();today.setDate(today.getDate()-i);
  const inns1=[0,1,0,0,2,0,0,1,score1>=5?score1-4:0], inns2=[0,0,1,0,0,1,0,0,Math.max(0,score2-2)];
  const names=sampleNames('batter',4,i*3);
  const pName=sampleNames('pitcher',1,i*5)[0], aPName=sampleNames('pitcher',1,i*5+3)[0];
  const bat=names.map((n,j)=>({name:n,pos:['중','유','1','포'][j],pa:4,ab:4,r:j<score1?1:0,h:j<3?1:0,rbi:j<2?1:0,bb:0,so:j%2,hr:j===1&&score1>4?1:0,sb:j===0?1:0,d2:j===2?1:0,d3:0,avg:[.286,.313,.267,.241][j]}));
  const ai=names.map((n,j)=>({name:'AI '+n,pos:['중','유','1','포'][j],pa:4,ab:4,r:j<score2?1:0,h:j<2?1:0,rbi:j<1?1:0,bb:0,so:(j+1)%2,hr:0,sb:j===1?1:0,d2:0,d3:0,avg:[.250,.278,.232,.219][j]}));
  return{id:'sample-'+i,date:today.toISOString(),opponent:'AI 상대',stadium:'공터',result:win?'승':'패',score1,score2,innings1:inns1,innings2:inns2,box:{player:{name:G.player.name,batters:bat,pitchers:[{name:pName,result:win?'승':'패',outs:21,h:5,hr:0,sb:1,bb:2,so:6,r:score2,er:Math.max(0,score2-1),era:Math.max(0,score2-1)*27/21}],h:bat.reduce((a,b)=>a+b.h,0),e:1,bb:1},ai:{name:'AI 상대',batters:ai,pitchers:[{name:'AI '+aPName,result:win?'패':'승',outs:18,h:7,hr:win?1:0,sb:1,bb:1,so:4,r:score1,er:score1,era:score1*27/18}],h:ai.reduce((a,b)=>a+b.h,0),e:0,bb:2},events:[{inning:5,side:'player',batter:'도윤',outcome:'홈런',runs:2}]}};
}
// ══════════════════════ v86: 진행 상황 영속화 ══════════════════════
//  v85 까지는 경기 기록(history)만 localStorage 에 저장돼, 새로고침 시
//  포인트·대전권·컬렉션·덱·티어가 전부 초기화됐다(엠팍 webview 는 페이지 이동이 잦다).
//  아래에서 플레이어 진행 상황 전체를 직렬화한다. history 는 기존 키를 그대로 유지.
// ══════════════════════ v111: 카드 마스터 교체 마이그레이션 ══════════════════════
//  구 27종(p1~p12·b1~b15) → 신 80종. 같은 등급·같은 타입 안에서 스탯이 가장 가까운
//  카드로 1:1 대응시킨다. 컬렉션·덱·통산 성적의 카드 id 를 모두 갱신한다.
//  (구 카드는 삭제됐으므로 미변환 id 가 남으면 카드가 조회되지 않는다)
const CARD_MIGRATE_V111 = {"p1": "p108", "p2": "p105", "p3": "p123", "p4": "p116", "p5": "p106", "p6": "p124", "p7": "p121", "p8": "p110", "p9": "p118", "p10": "p114", "p11": "p132", "p12": "p131", "b1": "b155", "b2": "b139", "b3": "b107", "b4": "b115", "b5": "b134", "b6": "b103", "b7": "b149", "b8": "b123", "b9": "b117", "b10": "b104", "b11": "b151", "b12": "b112", "b13": "b119", "b14": "b138", "b15": "b152"};
function migId(id){ return (id && CARD_MIGRATE_V111[id]) || id; }
// v113: 어떤 경로로 들어온 세이브든(구 버전 변환 누락·데모 픽스처 잔재 등) 존재하지 않는
//   카드 id 가 남으면 findCard() 가 undefined 를 돌려주고 도감엔 'undefined' 카드가,
//   덱 화면엔 편성 불가가 발생한다. 로드 직후 참조 무결성을 강제한다.
//   순서: ① 구→신 매핑 시도 ② 그래도 없으면 제거.
function knownCardId(id){ return !!(id && ALL_CARDS.some(c=>c.id===id)); }
function sanitizeCardRefs(){
  const fix = id => { if(!id) return null; if(knownCardId(id)) return id;
                      const m=migId(id); return knownCardId(m)?m:null; };
  let dropped=0, remapped=0;
  if(Array.isArray(G.collection)){
    const merged={};
    G.collection.forEach(e=>{
      if(!e) return;
      const nid=fix(e.cardId);
      if(!nid){ dropped++; return; }
      if(nid!==e.cardId) remapped++;
      if(merged[nid]) merged[nid].count += (e.count||1);          // 매핑 충돌 시 수량 합산
      else merged[nid]=Object.assign({}, e, {cardId:nid});
    });
    G.collection = Object.values(merged);
  }
  const fixDeck = dk => { if(!dk) return;
    dk.pitcher = fix(dk.pitcher);
    if(Array.isArray(dk.bullpen)) dk.bullpen = dk.bullpen.map(fix);
    if(Array.isArray(dk.batters)) dk.batters = dk.batters.map(fix);
  };
  fixDeck(G.deck);
  if(Array.isArray(G.decks)) G.decks.forEach(fixDeck);
  if(G.career && G.career.players){
    const np={};
    for(const k in G.career.players){ const nk=fix(k); if(nk) np[nk]=G.career.players[k]; }
    G.career.players = np;
  }
  if(dropped||remapped) markSave();
  return {dropped, remapped};
}
function migrateProfileToV111(d){
  try{
    if(Array.isArray(d.collection)) d.collection.forEach(e=>{ if(e && e.cardId) e.cardId = migId(e.cardId); });
    const fixDeck = dk => { if(!dk) return;
      if(typeof dk.pitcher==='string') dk.pitcher = migId(dk.pitcher);
      if(Array.isArray(dk.bullpen)) dk.bullpen = dk.bullpen.map(x=> typeof x==='string' ? migId(x) : x);
      if(Array.isArray(dk.batters)) dk.batters = dk.batters.map(x=> typeof x==='string' ? migId(x) : x);
    };
    fixDeck(d.deck);
    if(Array.isArray(d.decks)) d.decks.forEach(fixDeck);
    if(d.career && d.career.players){
      const np={};
      for(const k in d.career.players) np[migId(k)] = d.career.players[k];
      d.career.players = np;
    }
    d.v = 111;
    return true;
  }catch(e){ return false; }
}
let _saveTimer = null;
function saveGame(c9Quiet=false){
  if(window.C9Interrupted?.stale()) return null;
  /* v226 [검토]: 덱 화면 저장 버튼의 '저장됨' 기준은 **쓰기가 끝난 뒤**에, 부를 때의 구성으로 잡는다(쓰기 실패 — 용량 초과·저장소 차단·서버 오류 — 면 '저장' 그대로) */
  const deckSigs = (typeof deckSnapSigs === 'function') ? deckSnapSigs() : null;
  let wrote = null;
  try{
    wrote = Api.saveProfile({
      v:111,
      player:G.player,
      collection:G.collection,
      deck:G.deck,
      decks:G.decks,
      activeDeckId:G.activeDeckId,
      daily:G.daily,
      weekly:G.weekly,                 // v167
      lbWeek:G.lbWeek,                 // v169 주간 리더보드 집계
      season:G.season || null,         // v217 시즌 미션
      rank:G.rank || null,             // v239 랭크 운영(시즌 이월 · 챌린저 자격 · 최초 달성 보상 장부)
      mail:G.mail || null,             // v217 우편함
      ticketAt:G.ticketAt,
      openingStarted:!!G._openingStarted,
      demoSetup:!!G._demoSetup,
      career:G.career || null          // v110
    });
  }catch(e){ /* 세이브 쓰기 실패(사생활 보호 모드·용량 초과 등)는 무시한다. 진행은 메모리로 계속된다. */ }
  if(c9Quiet===true) return wrote;
  if(typeof usPulse === 'function') usPulse();   // v223: 메뉴 상단의 유저 스테이터스 — 재화·이름이 바뀌는 길은 전부 저장으로 끝난다
  if(typeof deckMarkSaved === 'function'){   // v225: 덱 화면의 저장 버튼 — 저장된 구성과 같으면 '저장됨'
    if(wrote && typeof wrote.then === 'function') wrote.then(r=>{ if(!r || r.ok !== false) deckMarkSaved(deckSigs); }, ()=>{});
    else if(wrote !== null) deckMarkSaved(deckSigs);
  }
  return wrote;
}
// 같은 프레임에 여러 번 호출돼도 1회만 기록(가챠 10연차 등)
function markSave(){ if(_saveTimer) return; _saveTimer=setTimeout(()=>{_saveTimer=null;saveGame();},250); }
function applyProfile(d){
  try{
    if(!d) return false;
    if(d.v === 86) migrateProfileToV111(d);                  // v111: 구 카드 id 를 신 카드로 변환
    if(d.v !== 111) return false;                            // 그 외 버전 불일치 세이브는 무시
    if(d.player && typeof d.player==='object'){
      const uc = G.player.userChar;
      Object.assign(G.player, d.player);
      window.C9Themes.restore(d.player);
      G.player.userChar = Object.assign({}, uc, d.player.userChar||{});
      if(!Array.isArray(G.player.ownedStadiums)||!G.player.ownedStadiums.length) G.player.ownedStadiums=['empty'];
      if(!Array.isArray(G.player.adCards)) G.player.adCards=[];                 // v112
      if(G.player.adActive && !G.player.adCards.includes(G.player.adActive)) G.player.adActive=null;
      // v167: 구 세이브 호환 — 신규 필드가 없으면 기본값을 채운다.
      if(typeof G.player.gachaTotal!=='number') G.player.gachaTotal = 0;
      if(typeof G.player.title!=='string')  G.player.title  = 'none';
      if(typeof G.player.avatar!=='string') G.player.avatar = 'initial';
      if(G.player.club && !teamById(G.player.club)) G.player.club = null;   // v169
    }
    if(Array.isArray(d.collection)) G.collection = d.collection;
    if(d.deck && typeof d.deck==='object') G.deck = d.deck;
    if(Array.isArray(d.decks)) G.decks = d.decks;
    if(d.activeDeckId) G.activeDeckId = G.editingDeckId = d.activeDeckId;
    if(d.daily && typeof d.daily==='object') G.daily = d.daily;
    if(d.weekly && typeof d.weekly==='object') G.weekly = d.weekly;   // v167
    if(d.lbWeek && typeof d.lbWeek==='object') G.lbWeek = d.lbWeek;   // v169
    if(d.season && typeof d.season==='object') G.season = d.season;   // v217
    if(d.mail && typeof d.mail==='object') G.mail = d.mail;           // v217
    G.ticketAt = (typeof d.ticketAt==='number') ? d.ticketAt : Date.now();
    G._openingStarted = !!d.openingStarted;
    G._demoSetup = !!d.demoSetup;
    if(d.career) G.career = d.career;   // v110
    G.rank = (d.rank && typeof d.rank==='object') ? d.rank : null;   // v239 — 없으면(v238 까지의 세이브) rankInit 이 옛 눈금 승점을 새 눈금으로 옮긴다
    try{ rankInit(); }catch(e){ console.warn('[rank] 초기화 실패', e); }
    try{ sanitizeCardRefs(); }catch(e){}   // v113: 카드 참조 무결성 강제
    G._restored = true;
    try{ C9Motion.sync(); }catch(e){}   // v258: 세이브의 연출 효과 설정을 첫 화면 값(localStorage)과 맞춘다
    return true;
  }catch(e){ return false; }
}
// 하위호환 래퍼 — 동기 경로에서 세이브를 직접 읽던 호출을 위해 남긴다.
function loadGame(){
  try{ const raw=localStorage.getItem(SAVE_KEY); return raw ? applyProfile(JSON.parse(raw)) : false; }
  catch(e){ return false; }
}
function resetSave(){ window.C9Interrupted.reset(); try{ C9Motion.forget(); }catch(e){} Api.resetProfile(); }   // v258: 연출 효과도 기본(켬)으로

// ── 대전권(스태미나) 시간 회복: 2시간당 1장, 상한 LB_TICKET_MAX ──
function ticketTick(){
  if(typeof G.player.tickets!=='number') G.player.tickets=0;
  if(G.player.tickets >= LB_TICKET_MAX){ G.ticketAt = Api.now(); return false; }
  if(!G.ticketAt) G.ticketAt = Api.now();
  const gain = Math.floor((Api.now()-G.ticketAt)/TICKET_REGEN_MS);
  if(gain <= 0) return false;
  const before = G.player.tickets;
  G.player.tickets = Math.min(LB_TICKET_MAX, G.player.tickets+gain);
  G.ticketAt = (G.player.tickets>=LB_TICKET_MAX) ? Api.now() : G.ticketAt + gain*TICKET_REGEN_MS;
  markSave();
  return G.player.tickets !== before;
}
function ticketRemainMs(){
  if(G.player.tickets >= LB_TICKET_MAX) return 0;
  if(!G.ticketAt) G.ticketAt = Api.now();
  return Math.max(0, TICKET_REGEN_MS - ((Api.now()-G.ticketAt) % TICKET_REGEN_MS));
}
// v90: "N시간 M분 후 +1" 서술형 → HH:MM 카운트다운.
//   0 분에서 멈춰 보이지 않도록 올림(ceil) 처리한다(마지막 1분은 00:01 로 표시).
function ticketRemainText(){
  const ms = ticketRemainMs();
  if(!ms) return '';
  const m = Math.ceil(ms/60000);
  const hh = String(Math.floor(m/60)).padStart(2,'0');
  const mm = String(m%60).padStart(2,'0');
  return `${hh}:${mm}`;
}
let _tixTimer = null;
function startTicketTimer(){
  if(_tixTimer) return;
  _tixTimer = setInterval(()=>{
    const el = document.getElementById('lb-tix-t');
    if(!el) return;
    const changed = ticketTick();
    if(changed){ if(typeof LB!=='undefined'&&LB.render) LB.render(); }
    el.textContent = ticketRemainText();
  }, 1000);
}

function persistHistory(){try{localStorage.setItem('callupNine.history.v75',JSON.stringify(G.history||[]));}catch(e){ /* 저장 실패해도 경기 진행에는 영향 없음 */ }}
function loadHistory(){
  try{const raw=localStorage.getItem('callupNine.history.v75');if(raw){const list=JSON.parse(raw);if(Array.isArray(list))G.history=list;}}
  catch(e){ /* 손상된 기록은 버리고 빈 상태로 시작 */ }
  if(!Array.isArray(G.history))G.history=[];
  // v113: 구 카드(27종) 이름이 박힌 지난 기록을 현재 카드 이름으로 맞춘다.
  //   메모리 플래그로 1회만 돌리면 '기록이 비어 있을 때 먼저 호출' 되는 순서에서
  //   실제 기록을 놓친다. 치환은 멱등(신 이름은 구 이름 표에 없다)이라 매 로드마다 돌린다.
  const before = G.history.length;
  G.history = G.history.filter(g => !(g && g.demo && !recordNamesKnown(g)));   // 구 시범 기록만 폐기
  const changed = migrateRecordNames(G.history);
  if(changed || G.history.length !== before) persistHistory();
}
// 기록에 등장하는 선수 이름이 전부 현재 카드 마스터에 있는지
function recordNamesKnown(g){
  try{
    const names=[];
    ['player','ai'].forEach(side=>{ const sd=g.box&&g.box[side]; if(!sd) return;
      (sd.batters||[]).forEach(b=>names.push(String(b.name||'').replace(/^AI /,'')));
      (sd.pitchers||[]).forEach(p=>names.push(String(p.name||'').replace(/^AI /,'')));
    });
    return names.length>0 && names.every(n=>ALL_CARDS.some(c=>c.name===n));
  }catch(e){ return false; }
}
function seedHistory(){loadHistory();if(!G.history.length){G.history=[makeSampleRecord(1,true,5,2),makeSampleRecord(3,false,2,4),makeSampleRecord(5,true,4,3)];G.history.forEach(x=>x.demo=true);}}
function saveGameRecord(){
  const r=G.battle?.result;if(!r)return;seedHistory();const won=r.score1>r.score2,draw=r.score1===r.score2;
  const record={id:'game-'+Date.now(),date:new Date().toISOString(),opponent:'AI 상대',stadium:(typeof STADIUMS!=='undefined'&&STADIUMS[G.battle.parkKey||G.player.stadium]?.name)||'공터',result:draw?'무':won?'승':'패',score1:r.score1,score2:r.score2,innings1:r.innings.map(x=>x.top.runs),innings2:r.innings.map(x=>x.bot.runs),box:safeClone(G.battle.box||initLiveBox(r.deck1,r.deck2))};
  const p=record.box.player.pitchers[0],a=record.box.ai.pitchers[0];if(p)p.result=won?'승':draw?'':'패';if(a)a.result=won?'패':draw?'':'승';
  G.history.unshift(record);G.history=G.history.slice(0,20);persistHistory();
  return record;
}
function recordDate(d){const x=new Date(d);return `${x.getFullYear()}.${String(x.getMonth()+1).padStart(2,'0')}.${String(x.getDate()).padStart(2,'0')}`;}
function openRecords(){seedHistory();closeRecordDetail();const wins=G.player.wins||0,losses=G.player.losses||0,games=wins+losses,rate=games?Math.round(wins/games*100):0;const set=(id,v)=>{const e=$(id);if(e)e.textContent=v;};const actual=G.history.filter(x=>!x.demo), aw=actual.filter(x=>x.result==='승').length, al=actual.filter(x=>x.result==='패').length, ag=aw+al, ar=ag?Math.round(aw/ag*100):0;set('records-name',(G.player.name||'유저')+' 구단주');set('records-tier',G.player.tier||'아이언'); applyTierClass(document.getElementById('records-tier'), G.player.tier);/* v107 */ renderRecordsTierBadge();/* v114 */ renderCareerSections();/* v110 */set('records-wins',aw);set('records-losses',al);set('records-rate',ar+'%');set('records-points',G.player.points2||0);set('records-game-count',G.history.length+'경기');renderRecordList();}
// v114: 기록실 히어로 엠블럼 — 티어 아이콘 적용 + 탭하면 티어 상세가 열린다.
function renderRecordsTierBadge(){
  const box=document.querySelector('#s-records .records-emblem'); if(!box) return;
  const ico=box.querySelector('.re-ico');
  if(ico){
    const src=tierIcon(G.player.tier||'아이언');
    if(ico.tagName==='IMG'){ ico.src=src; }
    else{ const img=document.createElement('img'); img.className='re-ico'; img.src=src; img.alt=''; ico.replaceWith(img); }
  }
  box.classList.add('tappable');
  box.setAttribute('role','button');
  box.setAttribute('tabindex','0');
  box.setAttribute('aria-label','티어 상세 보기');
  box.onclick = ()=>{ try{ openTierInfo(); }catch(e){} };
  box.onkeydown = e=>{ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); box.onclick(); } };
}
function renderRecordList(){const root=$('records-game-list');if(!root)return;root.innerHTML=G.history.map(g=>`<button class="record-game ${g.result==='승'?'win':g.result==='패'?'loss':'draw'}" onclick="openRecordDetail('${g.id}',this)"><span class="record-result">${g.result}</span><span class="record-main"><strong>${g.opponent}</strong><span>${recordDate(g.date)} · ${g.stadium||'공터'}${g.demo?' · 시범 기록':''}</span></span><span class="record-score"><b>${g.forfeit==='몰수패'?'몰수패':g.forfeit?'기권패':g.score1+' : '+g.score2}</b><small>${g.forfeit?'중단 시 '+g.score1+' : '+g.score2:(g.box.player.h||0)+'안타 · '+(g.box.player.e||0)+'실책'}</small></span></button>`).join('')||emptyState('📋','아직 경기 기록이 없습니다','대전을 진행하면 여기에 기록이 쌓입니다.');}
function closeRecordDetail(){const h=$('records-home-view'),d=$('records-detail-view');if(h)h.hidden=false;if(d)d.hidden=true;}
// v101: 경기 기록이 펼쳐지는 애니메이션.
//   목록 카드에 프레스 반응을 주고, 상세 화면은 블록별로 순차 등장시킨다.
function recordPressFx(el){
  if(!el) return;
  const reduce = c9Reduced();
  if(reduce) return;
  el.classList.remove('pressed'); void el.offsetWidth; el.classList.add('pressed');
  setTimeout(()=>el.classList.remove('pressed'), 440);
}
function openRecordDetail(id, el){
  const stopped=G.history.find(x=>x.id===id && x.forfeit);
  if(stopped){
    recordPressFx(el);
    const label=stopped.forfeit==='몰수패'?'몰수패':'기권패';
    gameToast(label, '중단 시점 · '+stopped.phase+' · '+stopped.score1+' : '+stopped.score2, '#ffc658');
    return;
  }
  recordPressFx(el);
  const g=G.history.find(x=>x.id===id);if(!g)return;const h=$('records-home-view'),d=$('records-detail-view');if(h)h.hidden=true;if(d)d.hidden=false;
  if(d){ d.classList.remove('opening'); void d.offsetWidth; d.classList.add('opening');
         setTimeout(()=>d.classList.remove('opening'), 800); }const set=(id,v)=>{const e=$(id);if(e)e.textContent=v;};set('box-date',recordDate(g.date));set('box-user-name',g.box.player.name||G.player.name);set('box-ai-name',g.box.ai.name||g.opponent);set('box-final-score',`${g.score1} : ${g.score2}`);set('box-result-label',g.result==='승'?'승리':g.result==='패'?'패배':'무승부');set('box-game-info',`${g.stadium||'공터'} · 9이닝`);renderLineScore(g);renderBoxSummary(g);renderBatterTables(g);renderPitcherTables(g);switchBoxTab('summary',document.querySelector('[data-box-tab="summary"]'), false);}   // v105
function renderLineScore(g){const inn=[1,2,3,4,5,6,7,8,9];const head=`<thead><tr><th class="team-cell">팀</th>${inn.map(i=>`<th>${i}</th>`).join('')}<th>R</th><th>H</th><th>E</th><th>BB</th></tr></thead>`;const row=(t,arr,score)=>`<tr><td class="team-cell">${t.name}</td>${inn.map((_,i)=>`<td>${arr[i]??'-'}</td>`).join('')}<td class="total">${score}</td><td class="rh">${t.h||0}</td><td>${t.e||0}</td><td>${t.bb||0}</td></tr>`;$('box-line-score').innerHTML=head+`<tbody>${row(g.box.player,g.innings1,g.score1)}${row(g.box.ai,g.innings2,g.score2)}</tbody>`;const notes=[['2루타',sumStat(g,'d2')],['3루타',sumStat(g,'d3')],['홈런',sumStat(g,'hr')],['삼진',sumStat(g,'so')]];$('box-note-grid').innerHTML=notes.map(n=>`<div class="box-note"><strong>${n[0]}</strong> ${n[1]||'없음'}</div>`).join('');}
// v86: 동일 선수가 두 번 나열되던 문제 수정 + 양 팀 기록을 팀별로 분리 표기.
//   (v85: 두 팀 타자 배열을 그대로 이어붙여 같은 이름이 중복 출력되고 소속 구분이 없었다)
function sumStat(g,key){
  const line = team => {
    const m = new Map();
    (team.batters||[]).forEach(x=>{ const v = x[key]||0; if(v) m.set(x.name, (m.get(x.name)||0)+v); });
    return [...m.entries()].map(([n,v])=>`${n} ${v}`).join(', ');
  };
  const a = line(g.box.player), b = line(g.box.ai);
  const out = [];
  if(a) out.push(`${g.box.player.name} ${a}`);
  if(b) out.push(`${g.box.ai.name} ${b}`);
  return out.join(' · ');
}
// v109: 기록실 상세도 결과 화면과 동일한 요약(MVP + 내용 기반 총평)을 쓴다.
//   기존에는 renderBoxSummary 가 buildSummaryHTML 과 별개로 같은 마크업을 중복
//   생성하고 있어, 한쪽만 고치면 다른 쪽이 옛 내용으로 남았다.
function renderBoxSummary(g){ $('box-tab-summary').innerHTML = buildSummaryHTML(g); }

function batterTable(team,title){const rows=team.batters.map((b,i)=>`<tr><td>${i+1}</td><td class="player-cell">${b.name}</td><td>${b.ab||0}</td><td>${b.r||0}</td><td class="hi">${b.h||0}</td><td>${b.rbi||0}</td><td>${b.bb||0}</td><td>${b.so||0}</td><td>${b.hr||0}</td><td>${b.sb||0}</td><td>${Number(b.avg||0).toFixed(3).replace(/^0/,'')}</td></tr>`).join('');return `<section class="stat-block"><h4>${title} 타자 기록</h4><div class="box-table-scroll"><table class="stat-table"><thead><tr><th>타순</th><th class="player-cell">선수</th><th>타수</th><th>득점</th><th>안타</th><th>타점</th><th>볼넷</th><th>삼진</th><th>홈런</th><th>도루</th><th>타율</th></tr></thead><tbody>${rows}</tbody></table></div></section>`;}
function renderBatterTables(g){$('box-tab-batters').innerHTML=batterTable(g.box.player,g.box.player.name)+batterTable(g.box.ai,g.box.ai.name);}
function pitcherTable(team,title){const rows=team.pitchers.map(p=>`<tr><td class="player-cell">${p.name}</td><td>${p.result||'-'}</td><td class="hi">${fmtIP(p.outs)}</td><td>${p.h||0}</td><td>${p.hr||0}</td><td>${p.sb||0}</td><td>${p.bb||0}</td><td>${p.so||0}</td><td>${p.r||0}</td><td>${p.er||0}</td><td>${Number(p.era||0).toFixed(2)}</td></tr>`).join('');return `<section class="stat-block"><h4>${title} 투수 기록</h4><div class="box-table-scroll"><table class="stat-table"><thead><tr><th class="player-cell">선수</th><th>결과</th><th>이닝</th><th>피안타</th><th>피홈런</th><th>도루허용</th><th>볼넷</th><th>삼진</th><th>실점</th><th>자책</th><th>ERA</th></tr></thead><tbody>${rows}</tbody></table></div></section>`;}
function renderPitcherTables(g){$('box-tab-pitchers').innerHTML=pitcherTable(g.box.player,g.box.player.name)+pitcherTable(g.box.ai,g.box.ai.name);}
// v101: 탭 내용이 펼쳐지는 애니메이션.
// v105: replay 인자 추가 — 기록실 상세를 '열 때'는 애니메이션을 끈다.
//   상세 진입 시 #records-detail-view.opening 이 블록들을 순차 등장시키는데,
//   여기서 탭 패널까지 자기 애니메이션을 돌리면 맨 아랫단이 두 번 등장한다.
//   (사용자가 보고한 '요소가 다 나온 뒤 맨 아랫단이 다시 나오는' 증상)
function switchBoxTab(tab,btn,replay){
  if(replay === undefined) replay = true;
  document.querySelectorAll('.box-tabs button').forEach(b=>b.classList.toggle('on',b.dataset.boxTab===tab));
  document.querySelectorAll('.box-tab-panel').forEach(p=>{
    const on = (p.id === 'box-tab-'+tab);
    if(!on){ p.classList.remove('on','instant'); return; }
    if(replay){ p.classList.remove('instant','on'); void p.offsetWidth; p.classList.add('on'); }
    else { p.classList.add('instant','on'); }   // instant 해제는 사용자가 탭을 누를 때만
  });
}

function buildLineScoreHTML(g){
  const inn=[1,2,3,4,5,6,7,8,9];
  const head=`<thead><tr><th class="team-cell">팀</th>${inn.map(i=>`<th>${i}</th>`).join('')}<th>R</th><th>H</th><th>E</th><th>BB</th></tr></thead>`;
  const row=(t,arr,score)=>`<tr><td class="team-cell">${t.name}</td>${inn.map((_,i)=>`<td>${arr[i]??'-'}</td>`).join('')}<td class="total">${score}</td><td class="rh">${t.h||0}</td><td>${t.e||0}</td><td>${t.bb||0}</td></tr>`;
  return head+`<tbody>${row(g.box.player,g.innings1,g.score1)}${row(g.box.ai,g.innings2,g.score2)}</tbody>`;
}
function buildNoteGridHTML(g){
  const notes=[['2루타',sumStat(g,'d2')],['3루타',sumStat(g,'d3')],['홈런',sumStat(g,'hr')],['도루',sumStat(g,'sb')]];
  return notes.map(n=>`<div class="box-note"><strong>${n[0]}</strong> ${n[1]||'없음'}</div>`).join('');
}

// ══════════════════════ v110: 통산 · 시즌 성적 집계 ══════════════════════
//  G.history(최근 20경기)만으로는 통산 성적이 안 나온다. 경기가 끝날 때마다
//  선수별·팀별 누적을 별도로 쌓는다. 세이브 스키마에 포함된다.
//
//  v239 [사용자 지시 30차] 시즌 = **분기**(1 · 2 · 3 · 4분기 각각). 30경기마다 끊던 것을 없앴다 —
//  기록실의 시즌도 분기 시즌(src/13-season.js)이 바뀔 때 함께 마감한다(rankTick → closeSeason).

function ensureCareer(){
  if(!G.career) G.career = {
    players:{},        // cardId → 누적 스탯
    team:{ g:0, w:0, l:0, d:0, r:0, ra:0, h:0, hr:0, e:0, so:0 },
    best:{},           // 개인 최고 기록
    season:1,
    seasonGames:0,
    seasons:[]         // 마감된 시즌 기록
  };
  const c = G.career;
  if(!c.players) c.players = {};
  // v113: 일부 필드만 담긴 세이브(수동 편집·구 버전 부분 이관 등)에서 team 이 비면
  //   기록실 진입 시 careerTeamHTML 이 undefined 를 읽어 화면 전체가 죽었다.
  if(!c.team) c.team = { g:0, w:0, l:0, d:0, r:0, ra:0, h:0, hr:0, e:0, so:0 };
  if(!c.best) c.best = {};
  if(!c.seasons) c.seasons = [];
  if(typeof c.season !== 'number') c.season = 1;
  if(typeof c.seasonGames !== 'number') c.seasonGames = 0;
  return c;
}
// ⚠ 이름 충돌 주의: 박스스코어용 blankBatter/blankPitcher 가 이미 있다.
//   같은 이름으로 정의하면 나중 선언이 덮어써 박스스코어에 name 이 사라진다(v110 에서 실제 발생).
//   통산 집계용은 career 접두사를 붙인다.
function careerBlankBat(){ return {g:0,pa:0,ab:0,h:0,d2:0,d3:0,hr:0,rbi:0,r:0,bb:0,so:0,sb:0}; }
function careerBlankPit(){ return {g:0,outs:0,h:0,er:0,r:0,bb:0,so:0,hr:0,w:0,l:0}; }

// 카드 이름 → cardId. 박스스코어는 이름만 갖고 있어 역매핑이 필요하다.
function cardIdByName(name){
  const c = ALL_CARDS.find(x=>x.name===name);
  if(c) return c.id;
  if(G.player.userChar && G.player.userChar.name===name) return 'uc';
  return null;
}
function careerEntry(cardId){
  const c = ensureCareer();
  if(!c.players[cardId]) c.players[cardId] = {bat:careerBlankBat(), pit:careerBlankPit(), season:{}};
  const e = c.players[cardId];
  if(!e.season) e.season = {};
  if(!e.season[c.season]) e.season[c.season] = {bat:careerBlankBat(), pit:careerBlankPit()};
  return e;
}

// 경기 1건을 통산·시즌에 반영한다. showResult 에서 1회만 호출된다.
function accumulateCareer(g){
  if(!g || g.demo) return;              // v110: 데모(샘플) 기록은 누적하지 않는다
  const c = ensureCareer();
  const me = g.box.player;
  const add = (dst,src,keys)=>keys.forEach(k=>{ dst[k]=(dst[k]||0)+(src[k]||0); });
  const BK = ['pa','ab','h','d2','d3','hr','rbi','r','bb','so','sb'];
  const PK = ['outs','h','er','r','bb','so','hr'];

  (me.batters||[]).forEach(b=>{
    const id = cardIdByName(b.name); if(!id) return;
    const e = careerEntry(id);
    e.bat.g++; e.season[c.season].bat.g++;
    add(e.bat, b, BK); add(e.season[c.season].bat, b, BK);
  });
  (me.pitchers||[]).forEach(p=>{
    const id = cardIdByName(p.name); if(!id) return;
    const e = careerEntry(id);
    e.pit.g++; e.season[c.season].pit.g++;
    add(e.pit, p, PK); add(e.season[c.season].pit, p, PK);
    // 승패는 선발에게만 (간이 규칙 — 구원 승 개념은 아직 없다)
    if((me.pitchers||[])[0] === p){
      if(g.result==='승'){ e.pit.w++; e.season[c.season].pit.w++; }
      else if(g.result==='패'){ e.pit.l++; e.season[c.season].pit.l++; }
    }
  });

  // 팀 누적
  const t = c.team;
  t.g++; t.r+=(g.score1|0); t.ra+=(g.score2|0);
  t.h+=(me.h||0); t.e+=(me.e||0);
  t.hr += (me.batters||[]).reduce((a,b)=>a+(b.hr||0),0);
  t.so += (me.pitchers||[]).reduce((a,p)=>a+(p.so||0),0);
  if(g.result==='승') t.w++; else if(g.result==='패') t.l++; else t.d++;

  updateBestRecords(g);

  // 시즌 진행 — 마감은 분기가 바뀔 때(rankTick)
  c.seasonGames++;
}

// 개인 최고 기록 — 갱신될 때만 덮어쓴다.
function updateBestRecords(g){
  const c = ensureCareer(), b = c.best, me = g.box.player;
  const put = (key, val, label)=>{
    if(val > ((b[key]&&b[key].v)||0)) b[key] = {v:val, label:label, date:g.date};
  };
  (me.batters||[]).forEach(x=>{
    put('hits',  x.h||0,   `${x.name} ${x.h}안타`);
    put('rbi',   x.rbi||0, `${x.name} ${x.rbi}타점`);
    put('hr',    x.hr||0,  `${x.name} ${x.hr}홈런`);
  });
  (me.pitchers||[]).forEach(x=>{
    put('so',    x.so||0,  `${x.name} ${x.so}탈삼진`);
  });
  put('runs', g.score1|0, `한 경기 ${g.score1}득점`);
  put('margin', Math.max(0,(g.score1|0)-(g.score2|0)), `${g.score1}-${g.score2} 승리`);
  // 연승
  const streak = currentStreak();
  if(streak > 0) put('streak', streak, `${streak}연승`);
}
// 최근 경기부터 거슬러 올라가며 연승 수를 센다.
function currentStreak(){
  const h = (G.history||[]).filter(x=>!x.demo);
  let n=0;
  for(let i=0;i<h.length;i++){ if(h[i].result==='승') n++; else break; }
  return n;
}

/* v239: 분기 시즌이 바뀔 때 rankTick 이 부른다. carry = 승점 이월 기록({from,to,tierFrom,tierTo}) — 승점은 여기서 건드리지 않는다. */
function closeSeason(carry){
  const c = ensureCareer();
  const rec = {no:c.season, g:c.seasonGames, date:new Date().toISOString().slice(0,10),
               w:0, l:0, d:0, r:0, ra:0, hr:0, so:0, players:{}};
  // 이번 시즌 팀 성적은 마지막 30경기 기록에서 계산
  const h = (G.history||[]).filter(x=>!x.demo).slice(0, c.seasonGames);
  h.forEach(g=>{
    if(g.result==='승') rec.w++; else if(g.result==='패') rec.l++; else rec.d++;
    rec.r += (g.score1|0); rec.ra += (g.score2|0);
  });
  Object.keys(c.players).forEach(id=>{
    const sp = c.players[id].season[c.season];
    if(sp && (sp.bat.g || sp.pit.g)) rec.players[id] = JSON.parse(JSON.stringify(sp));
  });
  rec.hr = Object.values(rec.players).reduce((a,p)=>a+(p.bat.hr||0),0);
  rec.so = Object.values(rec.players).reduce((a,p)=>a+(p.pit.so||0),0);
  c.seasons.unshift(rec);
  if(c.seasons.length > 10) c.seasons.length = 10;
  c.season++; c.seasonGames = 0;

  if(carry){ rec.rpBefore = carry.from; rec.rpAfter = carry.to; rec.tierBefore = carry.tierFrom; rec.tierAfter = carry.tierTo; rec.seasonId = carry.prevSeason || null; }
  return rec;
}

// ── 표시용 계산 ──
function avg(b){ return b.ab ? (b.h/b.ab) : 0; }
function era(p){ return p.outs ? (p.er*27/p.outs) : 0; }
function fmtAvg(v){ return v.toFixed(3).replace(/^0/,''); }
function fmtIP(outs){ return Math.floor(outs/3) + (outs%3 ? ' ' + (outs%3) + '/3' : ''); }


// ══════════════════════ v110: 기록실 통산/시즌/최고기록 ══════════════════════
let _recSeasonTab = 'cur';    // 'cur' | 시즌 번호

function renderCareerSections(){
  const c = ensureCareer();
  const host = document.getElementById('records-career');
  if(!host) return;
  host.innerHTML =
      careerTeamHTML(c)
    + seasonBlockHTML(c)
    + bestBlockHTML(c)
    + careerLeadersHTML(c);
}

// ── 통산 스탯 ──
function careerTeamHTML(c){
  const t = c.team, g = t.g||0;
  const rate = (t.w+t.l) ? Math.round(t.w/(t.w+t.l)*100) : 0;
  const cell = (label, val, sub)=>
    `<div class="cs-cell"><span class="cs-l">${label}</span><b class="cs-v">${val}</b>`
    + (sub?`<small class="cs-s">${sub}</small>`:'') + '</div>';
  return `<section class="records-section career-box">
    <div class="records-section-head"><h3>통산 스탯</h3>
      <span class="cs-badge">${g}경기</span></div>
    <div class="cs-grid">
      ${cell('승 · 패', `${t.w||0} · ${t.l||0}`, (t.d?`${t.d}무`:'')+` 승률 ${rate}%`)}
      ${cell('총 득점', t.r||0, g?`경기당 ${(t.r/g).toFixed(1)}`:'')}
      ${cell('총 실점', t.ra||0, g?`경기당 ${(t.ra/g).toFixed(1)}`:'')}
      ${cell('총 홈런', t.hr||0, '')}
      ${cell('총 안타', t.h||0, '')}
      ${cell('탈삼진', t.so||0, '')}
    </div></section>`;
}

// ── 이번 시즌 + 지난 시즌 탭 ──
function seasonBlockHTML(c){
  const tabs = [`<button class="sb-tab${_recSeasonTab==='cur'?' on':''}" onclick="switchSeasonTab('cur')">시즌 ${c.season}</button>`]
    .concat(c.seasons.map(sn=>
      `<button class="sb-tab${String(_recSeasonTab)===String(sn.no)?' on':''}" onclick="switchSeasonTab(${sn.no})">시즌 ${sn.no}</button>`));
  let body;
  if(_recSeasonTab === 'cur'){
    const h = (G.history||[]).filter(x=>!x.demo).slice(0, c.seasonGames);
    let w=0,l=0,d=0,r=0,ra=0;
    h.forEach(g=>{ if(g.result==='승')w++; else if(g.result==='패')l++; else d++;
                   r+=(g.score1|0); ra+=(g.score2|0); });
    const hr = Object.values(c.players).reduce((a,p)=>a+(((p.season||{})[c.season]||{bat:{}}).bat.hr||0),0);
    const so = Object.values(c.players).reduce((a,p)=>a+(((p.season||{})[c.season]||{pit:{}}).pit.so||0),0);
    /* v239: 시즌은 분기다 — 막대는 분기가 지난 만큼, 글은 '치른 경기 · 남은 날'. */
    const sc = (typeof Season!=='undefined') ? Season.current() : null;
    const nowMs = (typeof Api!=='undefined' && Api.now) ? Api.now() : Date.now();
    const pct = (sc && sc.endMs > sc.startMs) ? Math.max(0, Math.min(100, Math.round((nowMs - sc.startMs)/(sc.endMs - sc.startMs)*100))) : 0;
    body = `<div class="sb-prog"><div class="sb-bar"><i style="width:${pct}%"></i></div>
              <span>${c.seasonGames}경기${sc ? ' · ' + sc.name + ' ' + Season.ddayText(sc) : ''}</span></div>
            ${seasonStatRow({w,l,d,r,ra,hr,so})}`;
  } else {
    const sn = c.seasons.find(x=>String(x.no)===String(_recSeasonTab));
    body = sn ? `<div class="sb-prog"><span>${sn.date} 종료 · ${sn.g}경기</span></div>${seasonStatRow(sn)}`
              : '<div class="cs-empty">기록이 없습니다.</div>';
  }
  return `<section class="records-section season-box">
    <div class="records-section-head"><h3>시즌 스탯</h3></div>
    <div class="sb-tabs">${tabs.join('')}</div>
    ${body}</section>`;
}
function seasonStatRow(o){
  const rate = (o.w+o.l) ? Math.round(o.w/(o.w+o.l)*100) : 0;
  const cell = (label,val)=>`<div class="cs-cell"><span class="cs-l">${label}</span><b class="cs-v">${val}</b></div>`;
  return `<div class="cs-grid sb-grid">
    ${cell('승 · 패', `${o.w||0} · ${o.l||0}`)}
    ${cell('승률', rate+'%')}
    ${cell('득점', o.r||0)}
    ${cell('실점', o.ra||0)}
    ${cell('홈런', o.hr||0)}
    ${cell('탈삼진', o.so||0)}
  </div>`;
}
function switchSeasonTab(v){ _recSeasonTab = v; renderCareerSections(); }

// ── 개인 최고 기록 ──
function bestBlockHTML(c){
  const B = c.best||{};
  const items = [
    ['streak','최다 연승','🔥'], ['runs','한 경기 최다 득점','💥'],
    ['margin','최다 점수차 승리','📈'], ['hits','한 경기 최다 안타','🏏'],
    ['rbi','한 경기 최다 타점','🎯'], ['hr','한 경기 최다 홈런','🚀'],
    ['so','한 경기 최다 탈삼진','⚡'],
  ].filter(([k])=>B[k] && B[k].v);
  if(!items.length)
    return `<section class="records-section"><div class="records-section-head"><h3>개인 최고 기록</h3></div>
            <div class="cs-empty">경기를 치르면 기록이 쌓입니다.</div></section>`;
  return `<section class="records-section best-box">
    <div class="records-section-head"><h3>개인 최고 기록</h3></div>
    <ul class="best-list">${items.map(([k,label,ico])=>
      `<li><span class="bl-ico">${ico}</span><span class="bl-l">${label}</span>
        <b class="bl-v">${B[k].v}</b><small class="bl-d">${B[k].label}</small></li>`).join('')}</ul>
  </section>`;
}

// ── 통산 리더보드(팀 내) ──
function careerLeadersHTML(c){
  const bats = Object.keys(c.players).map(id=>({id, p:c.players[id]}))
    .filter(x=>x.p.bat && x.p.bat.ab >= 5);
  const pits = Object.keys(c.players).map(id=>({id, p:c.players[id]}))
    .filter(x=>x.p.pit && x.p.pit.outs >= 9);
  if(!bats.length && !pits.length) return '';
  const nameOf = id => { const cd = findCard(id); return cd ? cd.name : id; };
  const top = (arr, fn, fmt, n)=> arr.slice().sort((a,b)=>fn(b.p)-fn(a.p)).slice(0,n)
    .map((x,i)=>`<li><span class="lb-rk">${i+1}</span><span class="lb-nm2">${nameOf(x.id)}</span>
      <b>${fmt(x.p)}</b></li>`).join('');
  const cards = [];
  if(bats.length){
    cards.push(`<div class="lead-card"><h4>타율</h4><ol>${top(bats,p=>avg(p.bat),p=>fmtAvg(avg(p.bat)),3)}</ol></div>`);
    cards.push(`<div class="lead-card"><h4>홈런</h4><ol>${top(bats,p=>p.bat.hr||0,p=>(p.bat.hr||0),3)}</ol></div>`);
    cards.push(`<div class="lead-card"><h4>타점</h4><ol>${top(bats,p=>p.bat.rbi||0,p=>(p.bat.rbi||0),3)}</ol></div>`);
  }
  if(pits.length){
    cards.push(`<div class="lead-card"><h4>평균자책</h4><ol>${
      pits.slice().sort((a,b)=>era(a.p.pit)-era(b.p.pit)).slice(0,3)
        .map((x,i)=>`<li><span class="lb-rk">${i+1}</span><span class="lb-nm2">${nameOf(x.id)}</span>
          <b>${era(x.p.pit).toFixed(2)}</b></li>`).join('')}</ol></div>`);
  }
  return `<section class="records-section"><div class="records-section-head"><h3>통산 리더</h3></div>
    <div class="lead-grid">${cards.join('')}</div></section>`;
}

// ══════════════════════ v110: 도감 — 선수별 통산 성적 ══════════════════════
function playerCareerHTML(cardId){
  const c = ensureCareer();
  const e = c.players[cardId];
  const card = findCard(cardId);
  if(!card) return '';
  const isP = card.type === 'pitcher';
  if(!e || (!e.bat.g && !e.pit.g))
    return `<div class="pc-box"><h4>통산 성적</h4>
      <div class="cs-empty">아직 출전 기록이 없습니다.</div></div>`;
  const row = (l,v)=>`<div class="pc-cell"><span>${l}</span><b>${v}</b></div>`;
  let body;
  if(isP){
    const p = e.pit;
    body = row('경기', p.g) + row('이닝', fmtIP(p.outs)) + row('승·패', `${p.w||0}·${p.l||0}`)
         + row('평균자책', era(p).toFixed(2)) + row('탈삼진', p.so||0) + row('피안타', p.h||0);
  } else {
    const b = e.bat;
    body = row('경기', b.g) + row('타율', fmtAvg(avg(b))) + row('안타', b.h||0)
         + row('홈런', b.hr||0) + row('타점', b.rbi||0) + row('득점', b.r||0);
  }
  // 시즌별
  const seasons = Object.keys(e.season||{}).map(Number).sort((a,b)=>b-a).slice(0,4);
  const srows = seasons.map(n=>{
    const sv = e.season[n]; if(!sv) return '';
    const cur = (n === c.season);
    if(isP){ const p=sv.pit; if(!p.g) return '';
      return `<tr><td>${n}${cur?' *':''}</td><td>${p.g}</td><td>${fmtIP(p.outs)}</td>
              <td>${era(p).toFixed(2)}</td><td>${p.so||0}</td></tr>`; }
    const b=sv.bat; if(!b.g) return '';
    return `<tr><td>${n}${cur?' *':''}</td><td>${b.g}</td><td>${fmtAvg(avg(b))}</td>
            <td>${b.hr||0}</td><td>${b.rbi||0}</td></tr>`;
  }).filter(Boolean).join('');
  const head = isP ? '<tr><th>시즌</th><th>G</th><th>IP</th><th>ERA</th><th>K</th></tr>'
                   : '<tr><th>시즌</th><th>G</th><th>AVG</th><th>HR</th><th>RBI</th></tr>';
  return `<div class="pc-box"><h4>통산 성적</h4>
    <div class="pc-grid">${body}</div>
    ${srows ? `<table class="pc-table">${head}${srows}</table>
               <div class="pc-note">* 진행 중인 시즌</div>` : ''}</div>`;
}

// ══════════════ v109: MVP 선정 ══════════════
//  실제 야구의 수훈선수 선정 관행을 따른다.
//   · 이긴 팀에서 뽑는다(무승부면 양 팀 통합 최고점).
//   · 타자는 '득점에 얼마나 기여했나', 투수는 '실점을 얼마나 억제했나'로 본다.
//   · 홈런·타점에 가중을 크게 준다. 실제 수훈선수도 결승타·홈런이 기준이 된다.
//   · 동점이면 타점 → 홈런 → 안타 순으로 가린다.
function mvpBatterScore(b){
  return (b.h||0)*1.0 + (b.d2||0)*0.5 + (b.d3||0)*1.0 + (b.hr||0)*2.5
       + (b.rbi||0)*1.2 + (b.r||0)*0.8 + (b.bb||0)*0.3 + (b.sb||0)*0.5
       - (b.so||0)*0.2;
}
function mvpPitcherScore(p){
  const ip = (p.outs||0)/3;
  let sc = ip*0.9 + (p.so||0)*0.45 - (p.er||0)*1.6 - (p.h||0)*0.15 - (p.bb||0)*0.25;
  if(ip >= 5 && (p.er||0) === 0) sc += 2.0;      // 5이닝 이상 무자책 보너스
  if(ip >= 9 && (p.r||0) === 0)  sc += 2.5;      // 완봉 보너스
  return sc;
}
function pickMVP(g){
  const teams = [];
  const win = g.result === '승' ? 'player' : g.result === '패' ? 'ai' : null;
  if(win) teams.push([win, g.box[win]]);
  else { teams.push(['player', g.box.player], ['ai', g.box.ai]); }
  let best = null;
  teams.forEach(([side, t])=>{
    (t.batters||[]).forEach(b=>{
      if(!b.pa) return;
      const sc = mvpBatterScore(b);
      const key = [sc, b.rbi||0, b.hr||0, b.h||0];
      if(!best || cmpKey(key, best.key) > 0)
        best = {key, sc, side, team:t.name, name:b.name, type:'타자',
                line:`${b.h||0}안타 ${b.rbi||0}타점${(b.hr||0)?` ${b.hr}홈런`:''}${(b.r||0)?` ${b.r}득점`:''}`};
    });
    (t.pitchers||[]).forEach(p=>{
      if(!p.outs) return;
      const sc = mvpPitcherScore(p);
      const key = [sc, 0, 0, 0];
      if(!best || cmpKey(key, best.key) > 0)
        best = {key, sc, side, team:t.name, name:p.name, type:'투수',
                line:`${(p.outs/3).toFixed(1)}이닝 ${p.er||0}자책 ${p.so||0}탈삼진`};
    });
  });
  return best;
}
function cmpKey(a,b){ for(let i=0;i<a.length;i++){ if(a[i]!==b[i]) return a[i]-b[i]; } return 0; }

// 경기 내용에 근거한 총평. 승패만 보고 고정 문구를 내던 것을 실제 지표 기반으로 바꾼다.
function buildVerdict(g){
  const me = g.box.player, op = g.box.ai;
  const myR = g.score1|0, opR = g.score2|0, diff = myR - opR;
  const myHR = (me.batters||[]).reduce((a,b)=>a+(b.hr||0),0);
  const myK  = (me.pitchers||[]).reduce((a,p)=>a+(p.so||0),0);
  const out = [];
  if(g.result === '승'){
    if(opR === 0) out.push('완봉승 — 상대 타선을 완전히 봉쇄했다');
    else if(diff >= 7) out.push('대승 — 타선이 초반부터 상대를 압도했다');
    else if(diff === 1) out.push('1점 차 신승 — 마지막까지 손에 땀을 쥔 경기');
    else if(myHR >= 2) out.push(`홈런 ${myHR}방으로 승부를 갈랐다`);
    else out.push('타선 집중력과 마운드 운영으로 승리');
  } else if(g.result === '패'){
    if(myR === 0) out.push('완봉패 — 타선이 끝내 활로를 찾지 못했다');
    else if(diff <= -7) out.push('대패 — 마운드가 일찍 무너졌다');
    else if(diff === -1) out.push('1점 차 석패 — 한 방이 아쉬웠다');
    else out.push('상대의 집중력을 넘지 못한 경기');
  } else {
    out.push(myR >= 8 ? '난타전 끝에 승부를 가리지 못했다' : '끝까지 균형을 이룬 경기');
  }
  if(myK >= 10) out.push(`마운드가 ${myK}개의 삼진을 잡아냈다`);
  if((me.e||0) >= 2) out.push(`수비 실책 ${me.e}개가 발목을 잡았다`);
  return out;
}

function buildSummaryHTML(g){
  const events=(g.box.events||[]).filter(x=>x.runs||x.outcome==='홈런').slice(0,8);
  const mvp=pickMVP(g);
  const verdicts=buildVerdict(g);
  const mvpCard = mvp ? `<div class="box-summary-card mvp-card"><h4>⭐ MVP</h4>
      <div class="mvp-body"><div class="mvp-name">${mvp.name}<span class="mvp-pos">${mvp.type}</span></div>
      <div class="mvp-team">${mvp.team}</div>
      <div class="mvp-line">${mvp.line}</div></div></div>` : '';
  return `<div class="box-summary-grid">${mvpCard}<div class="box-summary-card"><h4>득점 장면</h4><ul>${events.length?events.map(e=>`<li>${e.inning}회 ${e.batter} ${e.outcome}${e.runs?` · ${e.runs}점`:''}</li>`).join(''):'<li>주요 득점 기록 없음</li>'}</ul></div><div class="box-summary-card"><h4>경기 총평</h4><ul><li>${g.box.player.h||0}안타 ${g.box.player.bb||0}볼넷 ${g.box.player.e||0}실책</li><li>${g.box.player.pitchers.reduce((a,p)=>a+(p.so||0),0)}탈삼진</li>${verdicts.map(v=>`<li>${v}</li>`).join('')}</ul></div></div>`;
}
// v101: 경기요약 / 타자기록 / 투수기록 탭 — 내용이 아래에서 펼쳐지며 행이 순차 등장.
// v103: replay 인자 추가.
//   최초 렌더에서 강제 재생을 하면, 화면이 아직 display:none 인 상태에서 애니메이션이 걸렸다가
//   goScreen('result') 로 보이는 순간 패널만 뒤늦게 다시 등장한다.
//   ("요소가 다 나온 뒤 맨 아랫단이 다시 나오는" 증상)
//   최초 렌더는 replay=false 로 클래스만 붙이고, 화면 진입 애니메이션에 자연히 묻히게 한다.
//   사용자가 탭을 누를 때만 replay=true 로 재생한다.
function switchPostGameTab(tab,btn,replay){
  if(replay === undefined) replay = true;
  document.querySelectorAll('.post-box-tabs button').forEach(b=>b.classList.toggle('on',b.dataset.postTab===tab));
  document.querySelectorAll('.post-box-panel').forEach(p=>{
    const on = (p.id === 'post-tab-'+tab);
    if(!on){ p.classList.remove('on','instant'); return; }
    if(replay){
      p.classList.remove('instant','on'); void p.offsetWidth; p.classList.add('on');   // instant 해제는 여기서만
    } else {
      // v104: 최초 렌더는 애니메이션을 끈 채로 '계속' 둔다.
      //   v103 은 420ms 뒤 instant 를 뗐는데, animation:none 을 해제하는 순간
      //   CSS 애니메이션이 그 시점부터 새로 시작돼 오히려 맨 아랫단이 다시 등장했다.
      //   → 타이머로 떼지 않는다. 사용자가 탭을 누를 때(replay=true) 비로소 해제된다.
      p.classList.add('instant','on');
    }
  });
}
function renderPostGameResult(g,pointsReward,ratingDelta,oldTier){
  if(!g)return;
  const set=(id,v)=>{const e=$(id);if(e)e.textContent=v;};
  set('post-user-name',g.box.player.name||G.player.name);
  set('post-ai-name',g.box.ai.name||g.opponent);
  set('post-final-score',`${g.score1} : ${g.score2}`);
  set('post-result-label',g.result==='승'?'승리':g.result==='패'?'패배':'무승부');
  set('post-game-info',`${recordDate(g.date)} · ${g.stadium||'공터'} · 9이닝`);
  set('post-points-reward',`+${pointsReward} P`);
  set('post-rating-reward',ratingDelta>0?`+${ratingDelta}`:String(ratingDelta));
  const tierWrap=$('post-tier-change-wrap');
  if(tierWrap){const changed=G.player.tier!==oldTier;tierWrap.hidden=!changed;if(changed)set('post-tier-change',`${oldTier} → ${G.player.tier}`);}
  $('post-line-score').innerHTML=buildLineScoreHTML(g);
  $('post-note-grid').innerHTML=buildNoteGridHTML(g);
  $('post-tab-summary').innerHTML=buildSummaryHTML(g);
  $('post-tab-batters').innerHTML=batterTable(g.box.player,g.box.player.name)+batterTable(g.box.ai,g.box.ai.name);
  $('post-tab-pitchers').innerHTML=pitcherTable(g.box.player,g.box.player.name)+pitcherTable(g.box.ai,g.box.ai.name);
  switchPostGameTab('summary',document.querySelector('[data-post-tab="summary"]'), false);   // v103
  const shell=document.querySelector('.post-result-shell');if(shell)shell.scrollTop=0;
}

// v168: 현재 화면 식별자. 전역 상태 변수가 없고 .scr.on 클래스가 유일한 근거였다.
//   (claimWeekly 가 G.screen 을 읽고 있었는데 그런 필드는 존재하지 않았다 — 항상 undefined)
function currentScreen(){
  const e = document.querySelector('.scr.on');
  return e ? e.id.replace(/^s-/, '') : null;
}

/* v225 [사용자 지시] "리더보드에서 뒤로가기 누를 시 이전 메뉴로 돌아갈 것. 지금은 무조건 메인으로 감."
   리더보드에 들어올 때 떠나온 화면을 적어 두고(goScreen), ◀ 가 그리로 돌아간다. 메뉴 화면만 — 그 밖(경기·결과·뽑기 결과 …)에서 왔으면 로비. */
const LBD_BACK_OK = ['lobby','records','col','shop','deck','gacha','mission','mail'];
let _lbdFrom = 'lobby';
function lbdBack(){ const to = LBD_BACK_OK.includes(_lbdFrom) ? _lbdFrom : 'lobby'; _lbdFrom = 'lobby'; goScreen(to); }
function goScreen(s, opts){
  if(s==='game') window.C9Themes.sync();
  if(!(opts && opts.keepBgm)){ try{ if(typeof BGM!=='undefined') BGM.forScreen(s); }catch(e){} }   // v133: 화면별 BGM 전환(v235: 깃발이 덮은 동안 띄우는 대전 준비는 곡을 그대로)
  if(s !== 'faceoff' && typeof FaceoffFX !== 'undefined') FaceoffFX.stop();   // v235: 대전 준비를 떠나면 연출 고리 · 타이머를 멈춘다
  const _lsb=document.getElementById('live-sb'); if(_lsb) _lsb.remove();   // v86
  // v101: 크로스페이드 — 나가는 화면을 잠깐 겹쳐 두고 페이드아웃시킨다.
  //   기존에는 즉시 display:none 이라 새 화면만 페이드인해 '툭' 끊기는 느낌이 있었다.
  const _reduce = c9Reduced();
  const _prev = document.querySelector('.scr.on');
  if(s === 'leaderboard'){ const from = _prev ? _prev.id.replace(/^s-/, '') : ''; if(from !== 'leaderboard') _lbdFrom = LBD_BACK_OK.includes(from) ? from : 'lobby'; }   // v225: 뒤로가기의 목적지
  document.querySelectorAll('.scr.leaving').forEach(e=>e.classList.remove('leaving'));
  if(_prev && _prev.id !== 's-'+s && !_reduce && _prev.id !== 's-game'){
    _prev.classList.add('leaving');
    setTimeout(()=>_prev.classList.remove('leaving'), 220);
  }
  document.querySelectorAll('.scr').forEach(e=>e.classList.remove('on'));
  $('s-'+s).classList.add('on');
  ensureCommonNavs();
  syncCommonNav(s);
  // 경기 화면 밖에서는 사기 배지·툴팁이 남지 않도록 정리
  if(s!=='game'){ const _mb=document.getElementById('morale-badge'); if(_mb) _mb.style.display='none'; if(typeof hideMoraleTip==='function') hideMoraleTip(); }
  if(s==='lobby'){ensureDeckSystem();G.deck=getActiveDeck();updateLobby(); const _w = (typeof faceoffWarm==='function') ? faceoffWarm() : null; if(typeof C9Load!=='undefined') C9Load.lobbyIdle(_w);}   // v235: 깃발 · 대전 준비 그림 미리 받기(누름 → 깃발 지연 없앰)
  if(s==='gacha'){ $('ga-pts').textContent=(G.player.points|0).toLocaleString(); renderGachaRates(); }   // v216: '18200'/'18,200' 형식 통일
  if(s==='deck') openDeck();
  if(s==='col') openCol();
  if(s==='shop') openShop();
  if(s==='records') openRecords();
  if(s==='mission') openMission();                                        // v167
  if(s==='leaderboard') openLeaderboard();                                // v169
  if(s==='result' && typeof refreshRematchBtn==='function') refreshRematchBtn();   // v167
  if(s==='game'){ layoutGame(); bindLiveScoreboard(); }
  // v217: 패럴랙스(requestHeroTilt) 제거 — "화면 움직임에 따른 히어로/게임시작버튼 이동 제거".
  if(s==='mail' && typeof openMailbox==='function') openMailbox();   // v217 우편함
  if(typeof usEnter === 'function') usEnter(s);                      // v223: 메뉴 상단의 유저 스테이터스(로비의 것과 같은 값)
  // v216: 키비주얼 콘페티 — 로비에서만 산다(진입 시 1회 생성, 이탈 시 제거).
  if(typeof startHeroAmbient === 'function'){
    if(s === 'lobby') startHeroAmbient(); else if(typeof stopHeroAmbient === 'function') stopHeroAmbient();
  }
  // v216c: 이벤트/공지 캐러셀 — 로비에서만 자동으로 넘어간다.
  if(typeof startLobbyEvents === 'function'){
    if(s === 'lobby') startLobbyEvents(); else if(typeof stopLobbyEvents === 'function') stopLobbyEvents();
  }
  // v104b: 결과 화면은 진입 애니메이션(scrIn2)이 끝난 뒤에야 내부 개별 애니메이션을 허용한다.
  //   진입 도중에 패널·행 애니메이션이 걸리면 '요소가 다 나온 뒤 다시 나오는' 것처럼 보인다.
  {
    const _res = document.getElementById('s-result');
    if(_res){
      _res.classList.remove('settled');
      if(s === 'result') setTimeout(()=>_res.classList.add('settled'), 380);
    }
  }
}

// ════════════ v91: 일반 카드 콜업 ════════════
//  규칙
//   · 유저캐 : 한도 없음 (기존 훈련/콜업 그대로)
//   · 일반   : 기본 등급 기준 최대 +2등급
//   · 이 버전의 최고 등급(육성선수)으로는 콜업할 수 없다 — 차후 업데이트에서 해금
const CALLUP_MAX_UP   = 2;
const CALLUP_LOCK_TIER = '육성선수';                 // 버전 내 최고 등급 = 잠금
const CALLUP_TIER_CAP  = TIER_RANK[CALLUP_LOCK_TIER] - 1;   // 도달 가능한 최고 = 선출

// 이 카드가 도달할 수 있는 최고 등급 rank (기본 등급 기준)
function callupCapRank(baseTier){
  return Math.min(tierRank(baseTier) + CALLUP_MAX_UP, CALLUP_TIER_CAP);
}
function colEntry(cardId){ return G.collection.find(e=>e.cardId===cardId) || null; }
function cardUpSteps(cardId){ const e=colEntry(cardId); return (e && e.up) || 0; }
// 남은 콜업 가능 횟수 (0이면 더 못 올림)
function callupRemaining(cardId){
  const base = ALL_CARDS.find(c=>c.id===cardId);
  if(!base) return 0;
  return Math.max(0, callupCapRank(base.tier) - (tierRank(base.tier) + cardUpSteps(cardId)));
}
// 콜업 자체가 불가능한 카드인가 (기본 등급이 이미 상한 이상)
function callupLocked(cardId){
  const base = ALL_CARDS.find(c=>c.id===cardId);
  return !base || tierRank(base.tier) >= CALLUP_TIER_CAP;
}

// ── 카드별 훈련 상태 ──
//  컬렉션 항목에 st(현재 스탯) / ex(다음 1 상승까지의 누적) / up(콜업 단계)을 둔다.
//  등급 구간(TIER_RANGE)이 20-29 / 30-39 … 로 연속이므로 스탯은 20~99 연속값이고,
//  등급은 '현재 상한'만 정한다. 유저캐와 완전히 같은 모델이다.
function cardState(cardId){
  const e = colEntry(cardId);
  const base = ALL_CARDS.find(c=>c.id===cardId);
  if(!e || !base) return null;
  if(!e.st){
    e.st = { def:(typeof base.def==='number'?base.def:null),
             atk:(typeof base.atk==='number'?base.atk:null),
             spd:(typeof base.spd==='number'?base.spd:null) };
    e.ex = { def:0, atk:0, spd:0 };
    e.up = e.up || 0;
    delete e.exp;                       // v91 게이지 방식 잔여값 정리
  }
  if(!e.ex) e.ex = { def:0, atk:0, spd:0 };
  return e;
}
// 이 카드가 훈련으로 올릴 스탯 키 (투수=def / 타자=atk,spd)
function cardStatKeys(card){ return card.type==='pitcher' ? ['def'] : ['atk','spd']; }
// 현재 등급의 스탯 상한에 모두 도달했는가 → 콜업 가능
function cardStatCapped(cardId){
  const e = cardState(cardId); if(!e) return false;
  const c = findCard(cardId);
  const [, hi] = TIER_RANGE[c.tier] || [20,29];
  return cardStatKeys(c).every(k => (e.st[k]||0) >= hi);
}
function cardCanCallup(cardId){
  return cardStatCapped(cardId) && callupRemaining(cardId) > 0;
}

function findCard(id){
  if(id === 'uc' || id === G.player.userChar.id) return G.player.userChar;
  const base = ALL_CARDS.find(c=>c.id===id);
  if(!base) return base;
  const e = colEntry(id);
  if(!e || (!e.up && !e.st)) return base;
  const up = e.up || 0;
  const tier = TIERS[Math.min(tierRank(base.tier)+up, callupCapRank(base.tier))] || base.tier;
  const out = Object.assign({}, base, { tier, _up:up, _baseTier:base.tier });
  if(e.st){
    if(typeof e.st.def==='number') out.def = e.st.def;
    if(typeof e.st.atk==='number') out.atk = e.st.atk;
    if(typeof e.st.spd==='number') out.spd = e.st.spd;
  }
  return out;
}

