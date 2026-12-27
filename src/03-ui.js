/* ══════════════════════════════════════════════════════════════
   03-ui.js — 화면 전환·로비·도감·훈련·굿즈샵·가챠·덱·광고·대전 시작
   원본 game.js 692~2391행에서 분할 (v95).
   ※ 클래식 스크립트다. 파일 간 전역 스코프를 공유하므로 로드 순서가
     곧 의존 순서다. game.html 의 <script> 순서를 바꾸지 말 것.
     (인라인 onclick 60곳이 전역 함수를 참조해 ES module 로 못 바꾼다)
   ══════════════════════════════════════════════════════════════ */

// ════════════════════════════════ TITLE ════════════════════════════════
// v89: 데모 픽스처 적용 — data/demo-user.json 의 demo 블록을 1회 반영한다.
//   실서비스 전환: 픽스처의 demo.enabled 를 false 로 두면 이 함수는 아무것도 하지 않는다.
function applyDemoFixture(){
  if(G._demoSetup) return;
  const demo = G._fixture && G._fixture.profile && G._fixture.profile.demo;
  if(!demo || demo.enabled === false) return;
  G._demoSetup = true;
  (demo.cards||[]).forEach(id=>addToCollection(id));
  if(demo.deck){
    if(demo.deck.pitcher) G.deck.pitcher = demo.deck.pitcher;
    if(demo.deck.batters) G.deck.batters = demo.deck.batters.slice();
    if(demo.deck.bullpen) G.deck.bullpen = demo.deck.bullpen.slice();
  }
  (demo.stadiums||[]).forEach(k=>{ if(!G.player.ownedStadiums.includes(k)) G.player.ownedStadiums.push(k); });
  if(demo.equippedStadium) G.player.stadium = demo.equippedStadium;
}

async function startGame(){
  // v89: 프로필·픽스처를 Api 경유로 읽는다(로컬/서버 동일 흐름).
  try{
    const r = await Api.loadProfile();
    if(r && r.ok && r.data && r.data.profile){
      if(r.data.source === 'save') applyProfile(r.data.profile);
      else G._fixture = r.data.profile;
    }
  }catch(e){ /* 픽스처 없으면 코드 기본값으로 진행 */ }
  const restored = !!G._restored;
  G.player.name = G.player.name || 'User';
  // v2.4: 유저캐 닉네임을 플레이어 이름과 동기화
  G.player.userChar.name = G.player.name;
  if(!G._openingStarted){
    const fx = (G._fixture && G._fixture.profile) || {};
    (fx.newUserCards || ['p1','p4','b1','b4','b7']).forEach(id=>addToCollection(id));
    if(typeof fx.startingPoints === 'number' && !G._restored) G.player.points  = fx.startingPoints;
    if(typeof fx.startingTickets=== 'number' && !G._restored) G.player.tickets = fx.startingTickets;
    G._openingStarted = true;
  }
  // v89: 데모 초기값은 data/demo-user.json 픽스처에서 온다(게임 코드에 하드코딩 없음).
  //   Api.loadProfile() 이 세이브 → 없으면 픽스처 순으로 읽어 G._fixture 에 실어 준다.
  //   실서비스에서는 픽스처의 demo.enabled 를 false 로 두거나 파일을 빼면 그대로 꺼진다.
  applyDemoFixture();
  // ══════════════════════════════════════════════════════════════════
  ensureDeckSystem();G.editingDeckId=G.activeDeckId;G.deck=getActiveDeck();
  if(!G.ticketAt) G.ticketAt = Api.now();
  ticketTick();                 // 오프라인 동안 쌓인 대전권 정산
  startTicketTimer();
  saveGame();
  /* v237: 오프닝에서 넘어올 때(암전 아래)는 로비 그림이 다 풀릴 때까지 기다린다(상한 1.5초) — 오프닝 동안 받기 시작한 것 + 세이브로 정해지는
     키비주얼 세트. 실측(10 Mbps): 예전에는 로비 배너가 진입 뒤 11~12초에 떴다. 오프닝 없이 부르는 경로(검사기 등)는 기다리지 않는다. */
  if(G._viaOpening && typeof C9Load !== 'undefined'){
    G._viaOpening = false;
    try{ C9Load.dropOpening(); }catch(e){}   // 오프닝 그림은 이제 놓는다
    try{ if(typeof stadiumImg === 'function') stadiumImg(G.player.stadium || 'empty', 4); if(typeof C9Maps !== 'undefined') C9Maps.want(G.player.stadium || 'empty', 4); }catch(e){}   // 장착 구장 — 세이브를 읽은 지금 안다(경기 몫 · 로비가 연다)
    try{ const S = KV_SETS[kvSetKey()]; G._lobbyReady = await C9Load.ready(C9Load.urlsIn('s-lobby').concat(S ? [S.bg, S.pl] : []), 1500, 1); }catch(e){}
    try{ C9Load.prefetchMenus(3); }catch(e){}   // 덱 · 도감 카드(보유 카드는 세이브를 읽은 지금 안다) — 로비 그림 다음
  }
  goScreen('lobby');
  window.C9Interrupted.enter();
}

// ════════════════════════════════ LOBBY ════════════════════════════════
// v90: 게임 시작 버튼 클릭 반응 — 애니메이션을 보여준 뒤 대전 진입.
//   중복 클릭은 무시한다(연타로 startBattle 이 두 번 호출되면 대전권이 두 장 빠진다).
let _heroBusy = false;
// v96: 로비 타일 클릭 반응 — 팝 + 아이콘 흔들림 + 광원, 그 뒤 화면 전환.
//   :active 만으로는 탭에서 거의 보이지 않아 클래스 재생 방식으로 처리한다.
let _tileBusy = false;
function lbTilePress(el, screen){
  if(_tileBusy) return;
  _tileBusy = true;
  const reduce = c9Reduced();
  if(el && !reduce){
    el.classList.remove('pressed');
    void el.offsetWidth;                 // 연타에도 재시작되도록 리플로우 강제
    el.classList.add('pressed');
    setTimeout(()=>el.classList.remove('pressed'), 450);
  }
  setTimeout(()=>{ _tileBusy = false; goScreen(screen); }, reduce ? 0 : 165);
}
/* v217: 비주얼 우상단 퀵아이콘(카드뽑기·우편함·리더보드) — 박스 없이 아이콘+글자. 누르면 아이콘이 튀고 화면 전환.
   ⚠ 'mail' 은 우편함 모듈(14-mailbox.js)이 goScreen 에서 연다. 화면이 없으면 조용히 로비에 남는다. */
function lbQuick(el, screen){
  if(_tileBusy) return;
  _tileBusy = true;
  const reduce = c9Reduced();
  if(el && !reduce){
    el.classList.remove('pressed'); void el.offsetWidth; el.classList.add('pressed');
    setTimeout(()=>el.classList.remove('pressed'), 400);
  }
  setTimeout(()=>{ _tileBusy = false;
    if(screen==='mail' && !document.getElementById('s-mail')) return;
    goScreen(screen); }, reduce ? 0 : 120);
}
/* v217: 하단 공통 네비 — 누른 버튼의 아이콘이 튄다(nav 버튼은 onclick 으로 바로 goScreen 을 부르므로 위임으로 붙인다). */
document.addEventListener('pointerdown', e=>{
  const b = e.target && e.target.closest && e.target.closest('#global-nav button');
  if(!b || b.disabled) return;
  const reduce = c9Reduced();
  if(reduce) return;
  b.classList.remove('pressed'); void b.offsetWidth; b.classList.add('pressed');
  setTimeout(()=>b.classList.remove('pressed'), 340);
}, {passive:true});

/* ══ v217 [사용자 지시] "화면 움직임에 따른 히어로/게임시작버튼 이동 제거" ══════════════
   v98~v216 의 TILT 패럴랙스(기울기·포인터 → --tltPX/--tltPY)는 통째로 걷어냈다.
   타자의 살아 있는 움직임은 CSS 아이들 키프레임(lbIdlePlayer: 숨쉬기 + 미세 회전)만 남는다.
   변수 소비자(02-main.css lbIdlePlayer)는 기본값 0px 라 그대로 둬도 정지 상태가 된다.
   버튼의 반응은 마우스 오버/누름 피드백(27-v217-motion.css)으로 옮겼다. */

/* ══ v216 키비주얼 생동감 — 콘페티 ═══════════════════════════════════════════
   [사용자 지시] "메인 키비주얼에 햇살이 일렁이고 콘페티가 흩날리는 모션 등 생동감을 줄 것."
   햇살은 CSS 만으로 돈다(.lb-hero-sun). 콘페티는 조각마다 다른 위치·속도·색이 필요하니
   DOM 을 **한 번만** 만들고 나머지는 CSS 변수 + 키프레임에 맡긴다(매 프레임 JS 없음).
   ⚠ 모션 최소화 설정이면 DOM 자체를 만들지 않는다 — 이 저장소의 관례(updateSegFlow 와 같다).
   ⚠ 로비가 display:none 이면 CSS 애니메이션이 멈추므로 화면 이탈 시 따로 끌 필요가 없다. */
/* ══ v217 [사용자 지시] "콘페티는 상단에서 그냥 내리는 게 아니라, 키비주얼의 배경을 고려해
   알맞는 크기와 흩날리는 방향과 속도, 떨어지는 모양을 정할 것" ═══════════════════════════
   [배경 읽기] 새 키비주얼(1672×941)은 야구장 — 왼쪽 조명탑의 깃발이 **오른쪽**으로 날리고
     햇살은 우상단에서 들어온다. 그래서 종이조각은 위에서 **왼쪽→오른쪽**으로 바람을 타고
     비스듬히 내려온다(--drift > 0). 크기는 프레임 폭의 0.42~1.1%(폰에서 4~9px) — 관중석
     테이프 크기. 모양은 긴 띠(1:2.4)와 네모(1:1) 두 가지, 색은 구장 깃발·전광판 팔레트.
   [깊이] 두 층: far(타자 뒤, 작고 느리고 옅음) · near(타자 앞, 크고 빠르고 진함).
   [움직임] 좌우로 흔들리며(--sway) 떨어지고 rotateX 로 뒤집혀 **종이가 팔랑이는** 모양.
     v217h: 위치·이동은 **보이는 영역**(--cf-w/--cf-h) 기준, 크기는 px — 프레임이 로비를 덮게 커진 뒤로 프레임 기준이면
     조각 대부분이 화면 밖에서 돌았다(폰에서 30개 중 7개만 보임).
   ⚠ DOM 은 한 번만 만들고 CSS 변수 + 키프레임에 맡긴다(매 프레임 JS 없음).
   ⚠ 모션 최소화 설정이면 DOM 자체를 만들지 않는다. */
const HERO_CF_COLORS = ['#ff8a3d','#3f9bff','#ffd23c','#ffffff','#ff5d5d','#7fd8ff','#ffb347'];
const HERO_CF_LAYERS = [
  { host:'lb-hero-cf-far', n:14, px:[4,7],  dur:[12,17], op:[0.55,0.75] },
  { host:'lb-hero-cf',     n:16, px:[6,11], dur:[9,14],  op:[0.85,1.0]  }
];
function startHeroAmbient(){
  const reduce = c9Reduced();
  if(reduce) return;
  const rnd = (a,b)=> a + Math.random()*(b-a);
  const lob = document.getElementById('s-lobby');
  const k = Math.max(0.85, Math.min(1.35, ((lob && lob.offsetWidth) || 430) / 700));   // 넓은 화면은 조금 크게(4~15px)
  for(const L of HERO_CF_LAYERS){
    const host = document.getElementById(L.host);
    if(!host || host.childElementCount) continue;
    const frag = document.createDocumentFragment();
    for(let i=0;i<L.n;i++){
      const el = document.createElement('i');
      const strip = Math.random() < 0.7;                      // 띠 70% · 네모 30%
      el.style.setProperty('--x',     rnd(-14, 90).toFixed(1) + '%');   // 보이는 영역 폭의 % — 왼쪽 밖에서도 시작(바람을 타고 들어온다)
      el.style.setProperty('--w',     (rnd(L.px[0], L.px[1]) * k).toFixed(1) + 'px');
      el.style.setProperty('--ar',    strip ? '1 / 2.4' : '1 / 1');
      el.style.setProperty('--c',     HERO_CF_COLORS[(i*3 + (L.n%7)) % HERO_CF_COLORS.length]);
      el.style.setProperty('--r0',    Math.round(Math.random()*360) + 'deg');
      el.style.setProperty('--drift', rnd(14, 38).toFixed(1));          // 보이는 영역 폭의 % — 오른쪽으로
      el.style.setProperty('--sway',  rnd(3, 8).toFixed(2));            // 좌우 흔들림(보이는 영역 폭의 %)
      el.style.setProperty('--dur',   rnd(L.dur[0], L.dur[1]).toFixed(2) + 's');
      el.style.setProperty('--delay', (-Math.random()*L.dur[1]).toFixed(2) + 's');   // 음수: 처음부터 흩어져 있게
      el.style.setProperty('--op',    rnd(L.op[0], L.op[1]).toFixed(2));
      frag.appendChild(el);
    }
    host.appendChild(frag);
  }
}
/* ══ v216c 이벤트/공지 캐러셀 ═══════════════════════════════════════════════
   [사용자 지시] "시중 게임에서 좌우로 넘기며 이벤트나 공지를 확인하기 위한 이미지."
   포인터 드래그(마우스·터치 공통)로 넘기고, 가만두면 자동으로 넘어간다. 모션 최소화면 자동 넘김 없음.
   슬라이드 위치는 CSS 변수 --lb-ev-i 하나로 — 트랙 transform 이 그것만 읽는다(한 자리). */
const LB_EV = { i:0, n:0, timer:0, bound:false, drag:null };
function lbEvGo(i, user){
  const ev=document.getElementById('lb-ev'), dots=document.getElementById('lb-ev-dots');
  if(!ev || !LB_EV.n) return;
  LB_EV.i = ((i % LB_EV.n) + LB_EV.n) % LB_EV.n;
  ev.style.setProperty('--lb-ev-i', String(LB_EV.i));
  if(dots) [...dots.children].forEach((d,k)=>d.classList.toggle('on', k===LB_EV.i));
  /* v216d [검토] 화면 밖 슬라이드는 탭 순서에서 빼고 보조기기에서도 숨긴다 */
  const track=document.getElementById('lb-ev-track');
  if(track) [...track.children].forEach((sl,k)=>{ const on=(k===LB_EV.i);
    sl.tabIndex = on ? 0 : -1; sl.setAttribute('aria-hidden', on ? 'false' : 'true'); });
  if(user) lbEvArm();                 // 손으로 넘기면 자동 타이머를 다시 센다
}
function lbEvArm(){
  clearInterval(LB_EV.timer); LB_EV.timer = 0;
  if(document.getElementById('lb-notice')) return;      // v224: 공지 팝업이 떠 있는 동안은 넘기지 않는다(오버레이가 덮으면 pointerleave 가 다시 켜려 든다)
  const reduce = c9Reduced();
  if(reduce || LB_EV.n < 2) return;
  LB_EV.timer = setInterval(()=>{ if(document.hidden) return; lbEvGo(LB_EV.i + 1, false); }, 5200);
}
function startLobbyEvents(){
  const ev=document.getElementById('lb-ev'), track=document.getElementById('lb-ev-track');
  if(!ev || !track) return;
  LB_EV.n = track.children.length;
  if(!LB_EV.bound){
    LB_EV.bound = true;
    let sx=0, sy=0, dx=0, moved=false, far=false, pid=null;
    ev.addEventListener('pointerdown', e=>{
      pid=e.pointerId; sx=e.clientX; sy=e.clientY; dx=0; moved=false; far=false;
      ev.classList.add('dragging'); try{ ev.setPointerCapture(pid); }catch(_){ }
    });
    ev.addEventListener('pointermove', e=>{
      if(pid===null) return;
      dx=e.clientX-sx; const dy=e.clientY-sy;
      if(Math.abs(dx)>6 && Math.abs(dx)>Math.abs(dy)) moved=true;
      if(Math.abs(dx)>10 || Math.abs(dy)>10) far=true;                    // v224: 누른 채 10px 넘게 벗어났으면 클릭(공지 팝업)이 아니다 — 포인터를 잡고 있어 어디서 떼든 click 이 여기로 온다 [검토]
      if(moved){ ev.classList.add('swiping'); ev.style.setProperty('--lb-ev-drag', dx.toFixed(1)+'px'); }   // v216e: 슬라이드가 각자 읽는 손 오프셋 · v224: 넘기는 동안은 눌린 크기를 푼다(.swiping)
    }, {passive:true});
    const end = e=>{
      if(pid===null) return;
      pid=null; ev.classList.remove('dragging', 'swiping'); ev.style.removeProperty('--lb-ev-drag');
      const w=ev.clientWidth||1;
      if(moved && Math.abs(dx) > w*0.18) lbEvGo(LB_EV.i + (dx<0?1:-1), true);
      else lbEvGo(LB_EV.i, true);
      if(moved || far){ LB_EV.drag = performance.now(); }
    };
    ev.addEventListener('pointerup', end); ev.addEventListener('pointercancel', end);
    /* v216d [검토] 손을 올리거나 누르고 있는 동안은 자동 넘김을 멈춘다 */
    ev.addEventListener('pointerenter', ()=>{ clearInterval(LB_EV.timer); LB_EV.timer=0; });
    ev.addEventListener('pointerleave', ()=>{ if(pid===null) lbEvArm(); });
    /* v224 [사용자 지시] "배너 클릭 시 공지 팝업 나오도록 추가." — 슬라이드 탭 = 그 배너의 공지 팝업(드래그가 아닌 클릭). 넘기기는 좌우 버튼·스와이프·자동. */
    /* v218 [사용자 지시] "공지배너 좌우 버튼 클릭으로 이동" — 트랙 밖 둥근 버튼 둘. pointerdown 은 트랙 드래그 시작을 막고(버블 차단),
       click 은 한 장만 넘긴다(트랙의 '탭 = 다음 장' 과 겹치지 않게 전파도 막는다). */
    ev.querySelectorAll('.lb-ev-nav').forEach(b=>{
      b.addEventListener('pointerdown', e=>{ e.stopPropagation(); });
      b.addEventListener('click', e=>{ e.stopPropagation(); e.preventDefault(); lbEvGo(LB_EV.i + (b.classList.contains('next') ? 1 : -1), true); });
    });
    /* ⚠ click 은 트랙이 아니라 .lb-ev 에서 받는다 — pointerdown 에서 .lb-ev 가 포인터를 잡으면(setPointerCapture) click 의 대상이 슬라이드가 아니라 .lb-ev 가 된다.
       트랙에 건 리스너는 마우스/터치 클릭에서 불리지 않았다(키보드 Enter 만 닿았다). 좌우 버튼의 click 은 전파를 막으므로 여기 오지 않는다. */
    ev.addEventListener('click', e=>{ if(LB_EV.drag && performance.now()-LB_EV.drag < 350) return; if(e.target.closest && e.target.closest('.lb-ev-nav')) return; lbEvTap(track.children[LB_EV.i]); });
    /* 드래그 끝의 click 은 삼킨다 — 넘기려다 배너를 '눌러' 버리지 않게 */
    ev.addEventListener('click', e=>{ if(LB_EV.drag && performance.now()-LB_EV.drag < 350){ e.stopPropagation(); e.preventDefault(); } }, true);
    ev.addEventListener('keydown', e=>{
      if(e.key==='ArrowRight'){ e.preventDefault(); lbEvGo(LB_EV.i+1, true); }
      if(e.key==='ArrowLeft'){ e.preventDefault(); lbEvGo(LB_EV.i-1, true); }
    });
  }
  lbEvGo(LB_EV.i, false); lbEvArm();
}
function stopLobbyEvents(){ clearInterval(LB_EV.timer); LB_EV.timer = 0; }
/* ══ v224 공지 팝업 ═══════════════════════════════════════════════════════════
   [사용자 지시] "배너 클릭 시 공지 팝업 나오도록 추가. 팝업 나오고 닫히고 배너 클릭 마우스오버 모두 모션이 있어야 함. 팝업은 팝업외 영역 클릭시에도 닫혀야함."
   · 제목·말머리·그림은 **배너 자신에서** 읽는다(슬라이드의 .lb-ev-tag · .lb-ev-title · background-image) — 배너와 팝업이 어긋나지 않는다.
   · 본문은 **지어내지 않는다** — 우편함 피드(src/14-mailbox.js MAIL_FEED)의 같은 공지 글을 읽는다(LB_NOTICE_MAIL: 배너 제목 → 우편 id).
     읽기만 한다(우편의 읽음·수령 상태는 건드리지 않는다). '[받기] 버튼' 줄은 뺀다(팝업에는 그 버튼이 없다). 그 밖의 말은 덧붙이지 않는다 —
     '우편함에서 받을 수 있습니다' 를 붙였더니 이미 받은 사람에게도 나왔다 [검토]. 짝이 없는 배너는 기본 한 줄.
   · 누름: 슬라이드에 .tapped(짧게 들어갔다 나옴, 37-v224.css ⑤) → 110ms 뒤 팝업. 뜰 때 lnBgIn · lnIn, 닫힐 때 closeModalFx(mdBgOut · mdOut).
   · 닫기: 확인 · × · 팝업 바깥(어두운 곳) · Esc. 떠 있는 동안 자동 넘김은 멈춘다.
   · 가드 [검토]: 뜬 지 350ms 안의 클릭은 닫지 않는다(더블클릭의 둘째) · 닫힌 지 400ms 안의 배너 클릭은 다시 열지 않는다 ·
     바깥 클릭은 누르기 시작한 곳도 바깥일 때만(팝업 안에서 글자를 끌다 바깥에서 뗀 것은 아니다). */
const LB_NOTICE_MAIL = { '콜업나인 오픈!':'m-2026-10-open-gift', '베타 시즌 안내':'m-2026-10-season-notice' };
function lbNoticeBody(title){
  let mail = null;
  try{ if(typeof MAIL_FEED !== 'undefined') mail = MAIL_FEED.find(m=>m.id === LB_NOTICE_MAIL[title]) || MAIL_FEED.find(m=>m.title === title) || null; }catch(e){}
  if(!mail) return ['자세한 내용은 추후 안내드리겠습니다.'];
  const lines = String(mail.body || '').split('\n').map(s=>s.trim()).filter(Boolean).filter(s=>s.indexOf('[받기]') < 0);
  return lines.length ? lines : ['자세한 내용은 추후 안내드리겠습니다.'];
}
function lbEvTap(slide){
  if(!slide || document.querySelector('.ln-wrap')) return;                       // 떠 있거나 닫히는 중(closeModalFx 가 id 를 먼저 뗀다 → 클래스로 본다)
  if(LB_EV.noticeAt && performance.now() - LB_EV.noticeAt < 400) return;          // 닫힌 직후의 클릭(더블클릭의 둘째)이 다시 열지 않게 [검토]
  const k = [...slide.parentElement.children].indexOf(slide);
  if(k !== LB_EV.i) return;                         // 화면 밖 슬라이드의 클릭은 무시
  const reduce = c9Reduced();
  slide.classList.remove('tapped'); void slide.offsetWidth; slide.classList.add('tapped');
  setTimeout(()=>slide.classList.remove('tapped'), 300);
  setTimeout(()=>openLbNotice(k), reduce ? 0 : 110);
}
function openLbNotice(k){
  const track = document.getElementById('lb-ev-track');
  const slide = track ? track.children[k] : null;
  if(!slide || document.getElementById('lb-notice')) return;
  const tagEl = slide.querySelector('.lb-ev-tag'), titleEl = slide.querySelector('.lb-ev-title');
  const title = (titleEl ? titleEl.textContent : slide.getAttribute('aria-label') || '공지').trim();
  const tag = tagEl ? tagEl.textContent.trim() : '공지';
  const body = lbNoticeBody(title);
  const m = document.createElement('div');
  m.id = 'lb-notice'; m.className = 'ln-wrap'; m.setAttribute('role', 'dialog'); m.setAttribute('aria-modal', 'true'); m.setAttribute('aria-label', title);
  m.innerHTML = '<div class="ln-box">'
    + '<div class="ln-img" aria-hidden="true"></div>'
    + '<div class="ln-body"><span class="ln-tag' + (tagEl && tagEl.classList.contains('notice') ? ' notice' : '') + '"></span><h3 class="ln-title"></h3>'
    +   body.map(()=>'<p></p>').join('') + '</div>'
    + '<button type="button" class="ln-ok">확인</button>'
    + '<button type="button" class="ln-x" aria-label="닫기">×</button>'
    + '</div>';
  m.querySelector('.ln-tag').textContent = tag;
  m.querySelector('.ln-title').textContent = title;
  [...m.querySelectorAll('.ln-body p')].forEach((p, i)=>{ p.textContent = body[i]; });
  const img = m.querySelector('.ln-img');            // 그림은 배너의 것을 그대로(새 에셋 경로를 만들지 않는다 — 병합본에 한 번만 실린다)
  img.style.backgroundImage = slide.style.backgroundImage || getComputedStyle(slide).backgroundImage;
  img.style.backgroundPosition = slide.style.getPropertyValue('--pos') || '50% 45%';
  const openedAt = performance.now();
  m.addEventListener('pointerdown', e=>{ m._downOn = e.target; });
  m.addEventListener('click', e=>{
    if(performance.now() - openedAt < 350) return;                                          // 뜨는 동안의 클릭(더블클릭의 둘째)이 방금 뜬 팝업을 닫지 않게 [검토]
    if(e.target.closest && e.target.closest('.ln-ok, .ln-x')){ closeLbNotice(); return; }   // 확인 · ×
    if(e.target === m && (m._downOn === m || m._downOn == null)) closeLbNotice();            // 바깥(어두운 곳) — 안에서 누르기 시작해 바깥에서 뗀 것(글자 끌기)은 아니다
  });
  m._key = e=>{ if(e.key === 'Escape'){ e.preventDefault(); closeLbNotice(); } };
  document.addEventListener('keydown', m._key);
  m._from = slide;
  clearInterval(LB_EV.timer); LB_EV.timer = 0;       // 떠 있는 동안 자동 넘김 멈춤
  document.body.appendChild(m);
  try{ m.querySelector('.ln-ok').focus({ preventScroll:true }); }catch(e){}
}
function closeLbNotice(){
  const m = document.getElementById('lb-notice'); if(!m) return;
  if(m._key) document.removeEventListener('keydown', m._key);
  const from = m._from;
  LB_EV.noticeAt = performance.now();
  closeModalFx(m, ()=>{ try{ if(from && from.focus) from.focus({ preventScroll:true }); }catch(e){} if(typeof currentScreen === 'function' && currentScreen() === 'lobby') lbEvArm(); });
}

function stopHeroAmbient(){
  for(const id of ['lb-hero-cf','lb-hero-cf-far']){ const host=document.getElementById(id); if(host) host.innerHTML=''; }
}
/* v258: 연출 효과를 바꾸면(설정 창은 로비 위에 뜬다) 로비의 움직임을 바로 맞춘다 — 콘페티 만들기/걷기 · 배너 자동 넘김 · 주루 '흐르는 빛'.
   CSS 로 도는 것(타자 숨쉬기 등)은 html.c9-rm 하나로 바로 바뀐다. 치어리더 로비 캐릭터는 06-v255-cheer.js 가 따로 듣는다. */
window.addEventListener('c9motion', ()=>{
  try{
    const sw = document.getElementById('set-motion');   // 저장 데이터 초기화로 바뀐 때도 스위치가 지금 값을 보이게
    if(sw){ sw.classList.toggle('on', C9Motion.on()); sw.setAttribute('aria-checked', String(C9Motion.on())); }
    const lob = document.getElementById('s-lobby'); if(!lob || !lob.classList.contains('on')) return;
    if(c9Reduced()) stopHeroAmbient(); else startHeroAmbient();
    lbEvArm();
    if(typeof LB!=='undefined' && LB.render) LB.render();
  }catch(e){}
});

/* v217: 패럴랙스 start/stop/request/status 함수 제거 — 위 ① 참조. */

function lbHeroPress(el){
  if(_heroBusy) return;
  _heroBusy = true;
  if(el){
    el.classList.remove('pressed');
    void el.offsetWidth;              // 리플로우 강제 — 연속 클릭 시에도 애니메이션 재시작
    el.classList.add('pressed');
    setTimeout(()=>el.classList.remove('pressed'), 460);
  }
  const reduce = c9Reduced();
  setTimeout(()=>{ _heroBusy = false; startBattle(); }, reduce ? 0 : 200);
}


// ════════════ v93: 완성도 유틸 ════════════
// 숫자 롤업 — 재화가 즉시 튀지 않고 굴러 오르내린다.
function animateNumber(el, to, ms){
  if(!el) return;
  /*  ⚠ v216 [사용자 질문: 카드뽑기 좌상단 '18200' 의 정체]
      숨은 노드(hidden)에 펄스를 걸면 `.num-pulse{display:inline-block}` 이 UA 의
      `[hidden]{display:none}` 을 이겨 **숨김이 풀린다** — #ga-pts(v196 호환용 비표시 노드)가
      뽑기 뒤 '18200' 으로 떠서 .gacha-m 을 24px 밀어냈다(실측 710·430 동일, 폭 무관).
      보이지 않는 노드는 값만 쓰고 끝낸다. */
  if(el.hidden){ el.textContent = (to|0).toLocaleString(); return; }
  const from = parseInt(String(el.textContent).replace(/[^0-9-]/g,''), 10) || 0;
  to = to|0;
  if(from === to){ el.textContent = to.toLocaleString(); return; }
  const reduce = c9Reduced();
  if(reduce){ el.textContent = to.toLocaleString(); return; }
  const dur = ms || Math.min(900, 260 + Math.abs(to-from) * 0.35);
  const t0 = performance.now();
  el.classList.remove('num-pulse'); void el.offsetWidth; el.classList.add('num-pulse');
  const step = now => {
    const p = Math.min(1, (now - t0) / dur);
    const e = 1 - Math.pow(1 - p, 3);                 // easeOutCubic
    el.textContent = Math.round(from + (to - from) * e).toLocaleString();
    if(p < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}
// 재화 증감 플로팅 텍스트 — 기준 요소 위에 +N / -N 이 떠오른다.
function coinFloat(anchorEl, delta, suffix){
  try{ if(typeof SFX!=='undefined' && delta>0) SFX.play('coin'); }catch(e){}
  if(!delta || !anchorEl) return;
  const reduce = c9Reduced();
  if(reduce) return;
  const r = anchorEl.getBoundingClientRect();
  if(!r.width && !r.height) return;                 // v223: 기준 칸이 화면에 없다(숨은 화면) — 왼쪽 위 구석(0,-6)에 띄우지 않는다
  const s = document.createElement('div');
  s.className = 'coin-float ' + (delta > 0 ? 'plus' : 'minus');
  s.textContent = (delta > 0 ? '+' : '') + delta.toLocaleString() + (suffix || '');
  s.style.left = Math.round(r.left + r.width / 2) + 'px';
  s.style.top  = Math.max(8, Math.round(r.top - 6)) + 'px';   // v223: 메뉴의 스테이터스는 상단 배경과 함께 스크롤돼 나간다 — 그때는 화면 맨 위에 띄운다 [검토]
  document.body.appendChild(s);
  setTimeout(() => s.remove(), 1100);
}
// 포인트/대전권 변화를 한 번에 반영 (롤업 + 플로팅)
let _lastPts = null, _lastTix = null;
function refreshWallet(){
  const pe = document.getElementById('lb-pts'), te = document.getElementById('lb-tix');
  if(pe){
    const cur = G.player.points|0;
    if(_lastPts !== null && _lastPts !== cur) coinFloat(usVisibleEl(pe), cur - _lastPts, ' P');   // v223: 로비가 안 보이면 지금 화면의 스테이터스 위에 띄운다
    animateNumber(pe, cur);
    _lastPts = cur;
  }
  if(te){
    const cur = Math.min(G.player.tickets, LB_TICKET_MAX);
    if(_lastTix !== null && _lastTix !== cur) coinFloat(usVisibleEl(te), cur - _lastTix, '');
    te.textContent = cur + ' / ' + LB_TICKET_MAX;
    _lastTix = cur;
  }
}
function gvFlash(){
  const f = document.getElementById('gv-flash'); if(!f) return;
  f.classList.remove('on'); void f.offsetWidth; f.classList.add('on');
  setTimeout(()=>f.classList.remove('on'), 600);
}
// 빈 상태 마크업
function emptyState(icon, title, desc){
  return '<div class="empty-state"><div class="es-ico">'+icon+'</div>'
    + '<div class="es-t">'+title+'</div><div class="es-d">'+desc+'</div></div>';
}

/* ═══ v223 [사용자 지시] "메뉴들 상단에 메인 상단부에 있는 유저 스테이터스를 넣을 것." ═══
   메뉴 5화면의 상단 배경(.mh) 안에 <header class="lb-top us-top" data-us> 가 한 자리씩 있다(game.html).
   · **원본은 로비의 header.lb-top 하나**다. 값을 쓰는 코드는 예전 그대로 로비 것(#lb-name · #lb-pts …)만 고치고,
     메뉴의 것은 그 DOM 을 그대로 비춘다(usSync) — 갱신 경로를 둘로 만들지 않는다. 로비 것이 바뀌면 MutationObserver 가 다시 비춘다.
   · id 는 문서에 하나여야 하므로 비춘 쪽은 id → data-us-id. 모양은 같은 클래스 + styles/36-v223-userstatus.css(로비 규칙을 옮겨 적은 것).
   · 구조가 같으면 **값만** 고친다(usMorph) — 통째로 갈아 끼우면 대전권 카운트다운(1초)마다 버튼이 갈려 누르는 중인 클릭이 사라진다.
   · 로비가 안 보이는 동안 재화·이름이 바뀌면(구매·뽑기·훈련·우편 …) 저장(saveGame)에 걸어 둔 usPulse 가 LB.renderHud() 를 부른다. */
let _usObs = null, _usInited = false, _usRaf = 0, _usPulseRaf = 0, _usSnap = '', _usRepulse = new Set();
function usSrc(){ return document.querySelector('#s-lobby header.lb-top'); }
function usHosts(){ return document.querySelectorAll('.mh > .lb-top.us-top[data-us]'); }
function usCloneNode(n){
  const c = n.cloneNode(true);
  if(c.nodeType === 1){ [c, ...c.querySelectorAll('[id]')].forEach(e=>{ if(e.id){ e.setAttribute('data-us-id', e.id); e.removeAttribute('id'); } }); }
  return c;
}
function usMorphAttrs(dst, src){
  for(const a of [...dst.attributes]){ if(a.name === 'data-us-id') continue; if(!src.hasAttribute(a.name)) dst.removeAttribute(a.name); }
  for(const a of src.attributes){
    if(a.name === 'id'){ if(dst.getAttribute('data-us-id') !== a.value) dst.setAttribute('data-us-id', a.value); continue; }
    if(dst.getAttribute(a.name) !== a.value) dst.setAttribute(a.name, a.value);
  }
  if(!src.id && dst.hasAttribute('data-us-id')) dst.removeAttribute('data-us-id');
}
function usMorphKids(dst, src){
  const sc = src.childNodes, dc = dst.childNodes;
  let same = sc.length === dc.length;
  for(let i = 0; same && i < sc.length; i++){ if(sc[i].nodeType !== dc[i].nodeType || sc[i].nodeName !== dc[i].nodeName) same = false; }
  if(!same){ dst.replaceChildren(...[...sc].map(usCloneNode)); return; }
  for(let i = 0; i < sc.length; i++){
    if(sc[i].nodeType === 1){ usMorphAttrs(dc[i], sc[i]); usMorphKids(dc[i], sc[i]); }
    else if(dc[i].nodeValue !== sc[i].nodeValue) dc[i].nodeValue = sc[i].nodeValue;
  }
}
function usSync(){
  _usRaf = 0;
  const src = usSrc(); if(!src) return;
  const hosts = usHosts();
  hosts.forEach(h=>usMorphKids(h, src));
  // 숫자 맥동: animateNumber 는 같은 클래스를 뗐다 붙여 애니메이션을 **다시 시작**한다 — 끝난 뒤의 클래스 값은 그대로라 위의 비교로는 안 보인다 [검토]
  if(_usRepulse.size){
    _usRepulse.forEach(id=>hosts.forEach(h=>{ const e = h.querySelector('[data-us-id="' + id + '"]'); if(e && e.classList.contains('num-pulse')){ e.classList.remove('num-pulse'); void e.offsetWidth; e.classList.add('num-pulse'); } }));
    _usRepulse.clear();
  }
}
function usQueue(recs){
  if(recs && recs.forEach) recs.forEach(r=>{ if(r.type === 'attributes' && r.attributeName === 'class' && r.target.id && r.target.classList.contains('num-pulse')) _usRepulse.add(r.target.id); });
  if(!_usRaf) _usRaf = requestAnimationFrame(usSync);
}
function usInit(){
  const src = usSrc(); if(!src || _usInited) return;
  _usInited = true;
  try{ _usObs = new MutationObserver(usQueue); _usObs.observe(src, { subtree:true, childList:true, characterData:true, attributes:true }); }catch(e){ _usObs = null; }
  // 티어 캡슐의 클릭(리더보드의 내 위치)은 속성이 아니라 프로퍼티로 걸려 있어 복제에 안 실린다 → 원본의 핸들러를 부른다
  usHosts().forEach(h=>{
    h.addEventListener('click', e=>{ const t = e.target.closest && e.target.closest('[data-us-id="lb-tier"]'); const o = t && document.getElementById('lb-tier'); if(o && typeof o.onclick === 'function') o.onclick(e); });
    h.addEventListener('keydown', e=>{ const t = e.target.closest && e.target.closest('[data-us-id="lb-tier"]'); const o = t && document.getElementById('lb-tier'); if(o && typeof o.onkeydown === 'function') o.onkeydown(e); });
  });
}
function usSnapNow(){ const p = G.player || {}; return [p.points|0, p.tickets|0, p.name, p.title, p.tier, p.avatar, p.points2|0].join('|'); }
/* 화면 진입(goScreen) — 이 화면에 스테이터스 자리가 있으면 원본을 새로 그리고 바로 비춘다(첫 프레임부터 맞는 값) */
function usEnter(scr){
  if(!document.querySelector('#s-' + scr + ' .mh > .lb-top.us-top[data-us]')) return;
  usInit();
  usSync();   // 먼저 비춘다 — 세션의 첫 메뉴 진입에서는 자리가 아직 비어 있어, 아래 renderHud 의 증감 플로팅이 기준 칸을 못 찾고 숨은 로비 칸(0,-6)에 떴다 [검토]
  try{ if(typeof LB !== 'undefined' && LB.renderHud) LB.renderHud(); }catch(e){}
  _usSnap = usSnapNow();
  usSync();
}
/* 저장(saveGame) 뒤 — 메뉴의 스테이터스가 보이는 중이고 값이 달라졌으면 원본을 다시 그린다(롤업·증감 플로팅 포함). 한 프레임에 한 번. */
function usPulse(){
  if(_usPulseRaf) return;
  _usPulseRaf = requestAnimationFrame(()=>{
    _usPulseRaf = 0;
    if(!document.querySelector('.scr.on .mh > .lb-top.us-top[data-us]')) return;
    const now = usSnapNow(); if(now === _usSnap) return;
    _usSnap = now;
    try{ if(typeof LB !== 'undefined' && LB.renderHud) LB.renderHud(); }catch(e){}
  });
}
/* 로비의 칸(el)이 **켜진 화면**의 것이 아니면 지금 화면의 스테이터스에서 같은 칸을 준다 — 증감 플로팅(coinFloat)의 기준 자리.
   offsetParent 로 보면 안 된다: 나가는 화면은 220ms 동안 display:flex(.leaving)라 '보이는' 것으로 잡힌다 [검토]. */
function usVisibleEl(el){
  if(!el || !el.id) return el;
  const scr = el.closest && el.closest('.scr');
  if(scr && scr.classList.contains('on')) return el;
  return document.querySelector('.scr.on .mh > .lb-top.us-top [data-us-id="' + el.id + '"]') || el;
}

function updateLobby(){
  // v2.4: 유저캐 닉네임은 항상 플레이어 닉네임을 따라간다
  G.player.userChar.name = G.player.name;
  LB.render();
}

// ════════════════════════════════ v73 LOBBY ════════════════════════════════
/* v239: 구간 숫자는 src/01-rank.js(RANK_TIERS)가 채운 TIER_TABLE 에서 만든다 — [이름, 진입점, 다음 진입점](챌린저는 둘이 같다 = MAX). */
const LB_TIER_STEP = TIER_TABLE.map(t=>[t.name, t.lo, t.hi==null ? t.lo : t.hi]);
const LB_TICKET_MAX = 5;
// v107: 티어별 색상 클래스. 로비 캡슐과 기록실 엠블럼이 같은 표를 쓴다.
const TIER_CLASS = {'아이언':'tier-iron','브론즈':'tier-bronze','실버':'tier-silver',
  '골드':'tier-gold','플래티넘':'tier-plat','다이아몬드':'tier-dia','챌린저':'tier-chal'};
const TIER_CLASS_ALL = Object.values(TIER_CLASS);
function applyTierClass(el, tier){
  if(!el) return;
  el.classList.remove(...TIER_CLASS_ALL);
  const c = TIER_CLASS[tier]; if(c) el.classList.add(c);
}
const LB_MISSIONS = [
  {key:'att',  name:'출석 체크', desc:'로비 접속으로 자동 달성'},
  {key:'b1',   name:'대전 1회',  desc:'대전을 1회 진행하세요'},
  {key:'tr',   name:'카드 강화', desc:'훈련으로 카드를 강화하세요'},
  {key:'b3',   name:'대전 3회',  desc:'대전을 3회 진행하세요'}
];

// v167: 리셋 기준을 자정 → 04:00 으로 옮긴다. 경기 종료 후 심야 접속층의 하루가
//   자정에 끊기지 않도록 하기 위함이며, 일일 미션·주간 보상이 같은 기준을 공유한다.
//   시각은 Api.now() 로만 읽는다(서버 전환 시 서버 시각이 그대로 기준이 된다).
/* v170: 주루 선분 위 '흐르는 빛' 오버레이 생성/제거.
   SVG 안에 원본과 같은 d 를 가진 path 를 하나 더 두고 dasharray 로 흘린다.
   prefers-reduced-motion 이면 만들지 않는다(CSS 로도 끄지만 DOM 자체를 안 만드는 편이 가볍다). */
function updateSegFlow(n, on){
  const seg = document.getElementById('lb-seg'+n);
  if(!seg || !seg.parentNode) return;
  const id = 'lb-flow'+n;
  let flow = document.getElementById(id);
  const reduce = c9Reduced();
  if(!on){ if(flow) flow.remove(); return; }
  if(reduce){ if(flow) flow.remove(); return; }
  if(!flow){
    flow = document.createElementNS('http://www.w3.org/2000/svg','path');
    flow.setAttribute('id', id);
    flow.setAttribute('class','lb-flow');
    flow.setAttribute('d', seg.getAttribute('d'));
    // 베이스(마름모 꼭짓점)보다 아래, 선분보다 위에 놓는다
    seg.parentNode.insertBefore(flow, seg.nextSibling);
  }
}

function lbToday(){
  const now = (typeof Api!=='undefined' && Api.now) ? Api.now() : Date.now();
  const d = new Date(now - RESET_HOUR*3600*1000);
  return d.getFullYear()+'-'+(d.getMonth()+1)+'-'+d.getDate();
}
// 다음 리셋까지 남은 시간 텍스트 (미션 화면 헤더에 표시)
function lbResetRemainText(){
  const now = (typeof Api!=='undefined' && Api.now) ? Api.now() : Date.now();
  const d = new Date(now);
  const next = new Date(d.getFullYear(), d.getMonth(), d.getDate(), RESET_HOUR, 0, 0, 0);
  if(next.getTime() <= now) next.setDate(next.getDate()+1);
  let ms = next.getTime() - now;
  const h = Math.floor(ms/3600000); ms -= h*3600000;
  const m = Math.floor(ms/60000);
  return h+'시간 '+m+'분 후 초기화';
}

function lbDaily(){
  if(!G.daily || G.daily.date !== lbToday()){
    G.daily = {date:lbToday(), battles:0, trains:0, att:false, claimed:false};
  }
  return G.daily;
}

/* ════════════════════════ v167: 주간 보상 ════════════════════════
   설계 요지
    · 데일리 미션의 '출석 체크'(접속 자동 달성)와 개념이 겹치지 않도록 이름을
      '주간 보상'으로 분리했다. 조건은 **광고 시청**이다.
    · 결번 없음. 하루 1칸씩 순차 진행하며, 하루 빠져도 다음 접속일에
      '가장 최근 칸'부터 그대로 잇는다. 스트릭 압박을 주지 않는다.
    · 7칸을 모두 받으면 다음 수령부터 새 주기(cycle)가 시작된다.
   상태 {date:마지막 수령일, day:0~7 수령 완료 칸 수, cycle:주기 번호}
   ═══════════════════════════════════════════════════════════════ */
function lbWeekly(){
  if(!G.weekly || typeof G.weekly!=='object'){
    G.weekly = {date:null, day:0, cycle:1};
  }
  if(typeof G.weekly.day!=='number')   G.weekly.day = 0;
  if(typeof G.weekly.cycle!=='number') G.weekly.cycle = 1;
  return G.weekly;
}
// 오늘 아직 수령하지 않았는가
function weeklyCanClaim(){ return lbWeekly().date !== lbToday(); }
// 다음에 받을 칸의 인덱스(0-base). 7칸을 다 받았으면 새 주기의 0번.
function weeklyNextIndex(){
  const w = lbWeekly();
  return (w.day >= WEEKLY_DAYS) ? 0 : w.day;
}
function weeklyNextReward(){ return WEEKLY_REWARDS[weeklyNextIndex()]; }
/* v168: 완주(7/7) 상태의 표시 정합.
   기존에는 progress 는 7 을 반환하면서 cellState 는 곧바로 새 주기(전부 lock)로
   되돌려, 채움 바만 100% 이고 구분점은 전부 비는 모순이 생겼다(실측 확인).
   규칙을 하나로 정리한다.
     · 7칸을 다 받았고 '오늘은 더 못 받는' 상태  → 7/7 · 전 칸 완료로 보여 준다
     · 날이 바뀌어 수령 가능해지면              → 0/7 · 새 주기로 되돌린다        */
function weeklyIsFull(){ return lbWeekly().day >= WEEKLY_DAYS; }
function weeklyProgress(){
  if(weeklyIsFull()) return weeklyCanClaim() ? 0 : WEEKLY_DAYS;
  return Math.min(WEEKLY_DAYS, lbWeekly().day);
}
// 칸 상태: 'done' 수령완료 | 'next' 오늘 받을 칸 | 'wait' 오늘 수령 완료 | 'lock' 아직
function weeklyCellState(i){
  const w = lbWeekly();
  if(weeklyIsFull() && !weeklyCanClaim()) return 'done';   // 오늘 7칸째를 받은 직후
  const day = weeklyIsFull() ? 0 : w.day;
  if(i < day) return 'done';
  if(i === day) return weeklyCanClaim() ? 'next' : 'wait';
  return 'lock';
}
function lbDone(i){
  const d=lbDaily();
  switch(i){ case 0: return !!d.att; case 1: return d.battles>=1; case 2: return d.trains>=1; case 3: return d.battles>=3; }
  return false;
}
function lbDoneCount(){ let n=0; for(let i=0;i<4;i++) if(lbDone(i)) n++; return n; }

/* ══ v218 [사용자 지시] "메인비주얼을 첨부한 파일로 추가 적용하고, 기존과 추가버전 중 설정에서 선택할 수 있도록" ═══
   키비주얼 세트 2종. 좌표·기준점은 전부 **실측**이다(추측 금지 — 메모리 callup9-lobby-keyvisual).
     classic  v217 합본(1672×941) + 타자(1122×1402): 템플릿 매칭 배율 .590 → left 3.04% top 10.42% width 39.59%.
     blue     첨부 2026-10-07 합본(1254×1254 정사각) + 타자(1254×1254 RGBA) + 배경(1254×1254):
              합본은 스프라이트를 그대로 얹은 그림이 아니라 별도 렌더(비율이 다르다) — 전체 매칭은 무의미.
              헬멧+얼굴 크롭을 배율 .55~.95 로 매칭 → .725, 스프라이트 상자 left −8.75% top 17.57% width 72.50%(합본 기준).
   프레임 비율(AR)·기준점(프레임 높이/폭 비율): HELM 헬멧 꼭대기 · CHIN 턱 · BAT_L 잉크 왼끝 · KEEP_R 퀵아이콘에 가리면 안 되는 오른끝
     (classic 은 챙 끝이 잉크 오른끝, blue 는 뒤팔꿈치가 챙보다 3.4%W 더 나와 그것을 쓴다).
   sp* = 스프라이트 자체 비율(검증기 menu_layout 이 LB.kvInfo() 로 읽는다). */
const KV_SETS = {
  /* v220 [사용자 지시 2026-10-12] 배치는 **얼굴 목표점**으로: tgtP(PC)/tgtM(모바일) = 얼굴 중심이 와야 할 비주얼 영역 안 위치(폭·높이 비율).
       "캐릭터가 가운데에서 왼쪽에 있는 방향(게임시작 버튼에 가리므로), 가급적 왼쪽 상단" · "기존·블루: PC 유지, 모바일은 더 가운데로"
       · "오렌지 B: 선수 기준 더 줌인(zoom)" · "블루 B 삭제" · "투수 와인드업: PC 약간만 왼쪽" · "투수 투구: PC 살짝 왼쪽, 모바일은 가운데".
     spFaceL/R = 스프라이트 폭 비율의 얼굴 x 범위(눈금 스프라이트 실측). 얼굴 중심 x(프레임 비율) = plL + (spFaceL+spFaceR)/2·plW.
     plShiftM/plShiftP = v221 [사용자 지시] 스프라이트만 오른쪽으로 미는 양(프레임 폭 %). 모바일(호스트 600 미만)/PC(600 이상·710 엠팍 틀 포함).
       "투수와인드업 모바일 캐릭터 살짝만 더 오른쪽으로 이동. --pl-l 기준 +3%" → pitchA 5.11 → 8.11(모바일만)
       "투수 투구는 캐릭터 오른쪽으로 이동. --pl-l 기준 모바일은 16.08%, PC는 기준 19.08%" → pitchB 12.08 → 16.08 / 19.08
       프레임(배경) 배치 placeKeyVisual 은 기준 plL 로 얼굴 목표를 잡는다 — 배경은 그대로, 선수만 움직인다(kvPlLeft). */
  classic: { label:'기존(오렌지)', bg:'assets/lobby-kv-bg.webp',  pl:'assets/lobby-kv-batter.webp',   /* spBandR: 띠별 잉크 오른끝(위→아래 1/4 씩) */
             AR:1672/941, HELM:0.256,  CHIN:0.452,  BAT_L:0.037, KEEP_R:0.416,  plL:3.04,  plT:10.42, plW:39.59,
             spFaceL:0.758, spFaceR:0.891, tgtP:{x:0.58, y:0.48}, tgtM:{x:0.64, y:0.42},
             spInkL:0.017, spInkR:0.974, spInkT:0.031, spInkB:0.973, spHelm:0.1726, spChin:0.3951, spBandR:[0.9652,0.9715,0.861,0.9733] },   /* [검토] 손으로 적었던 0.52 는 틀렸다 — PIL 실측 */
  blue:    { label:'블루 타자',   bg:'assets/lobby-kv2-bg.webp', pl:'assets/lobby-kv2-batter.webp',
             AR:1,        HELM:0.3104, CHIN:0.5261, BAT_L:0.038, KEEP_R:0.4976, plL:-8.75, plT:17.57, plW:72.50,
             spFaceL:0.558, spFaceR:0.694, tgtP:{x:0.53, y:0.45}, tgtM:{x:0.58, y:0.42},
             spInkL:0.173, spInkR:0.807, spInkT:0.006, spInkB:0.994, spHelm:0.1858, spChin:0.4833, spBandR:[0.705,0.768,0.699,0.807] },
  /* v219 [사용자 지시] "메인비주얼 추가 옵션 첨부함" — 4종(각 스프라이트 RGBA + 배경 + 합본 참고, 전부 1254² 정사각).
     배치·배율은 모자+얼굴 크롭 템플릿 매칭(kv_match_set.py, 미리보기로 합본과 대조), 헬멧 꼭대기·턱은 눈금 스프라이트에서 직접 읽음(kvsets/grid4.png).
     KEEP_R = 스프라이트 위 60% 의 잉크 오른끝(머리·몸통·팔) — 다리는 아이콘 열 아래를 지나가도 된다(kv_sets.py 가 띠별로 잰다, spBandR). */
  orange2: { label:'오렌지 타자 B', bg:'assets/lobby-kv-orange2-bg.webp', pl:'assets/lobby-kv-orange2-pl.webp', zoom:1.8,
             AR:1,        HELM:0.6310, CHIN:0.6994, BAT_L:0.3686, KEEP_R:0.5435, plL:19.71, plT:35.81, plW:53.50,
             spFaceL:0.449, spFaceR:0.630, tgtP:{x:0.42, y:0.40}, tgtM:{x:0.50, y:0.42},
             spInkL:0.3206, spInkR:0.6475, spInkT:0.4115, spInkB:0.9649, spHelm:0.510, spChin:0.638, spBandR:[0.614,0.6475,0.6196,0.681] },
  pitchA:  { label:'투수 와인드업', bg:'assets/lobby-kv-pitchA-bg.webp',  pl:'assets/lobby-kv-pitchA-pl.webp', helmTol:16, plShiftM:3,   /* 320×568: 얼굴 띠 == HUD~버튼 간격이라 모자 꼭대기 14px 이 HUD 밑(실측) */
             AR:1,        HELM:0.0833, CHIN:0.2476, BAT_L:0.3111, KEEP_R:0.6209, plL:5.11, plT:4.09, plW:86.50,
             spFaceL:0.558, spFaceR:0.623, tgtP:{x:0.58, y:0.42}, tgtM:{x:0.57, y:0.45},
             spInkL:0.3006, spInkR:0.6587, spInkT:0.0478, spInkB:0.9697, spHelm:0.049, spChin:0.239, spBandR:[0.6587,0.6539,0.6244,0.5821] },
  pitchB:  { label:'투수 투구',     bg:'assets/lobby-kv-pitchB-bg.webp',  pl:'assets/lobby-kv-pitchB-pl.webp', wideFit:false, plShiftM:4, plShiftP:7,   /* 1400px 넘는 창에서는 얼굴이 퀵아이콘 뒤(d30) */
             AR:1,        HELM:0.2437, CHIN:0.4298, BAT_L:0.1726, KEEP_R:0.7420, plL:12.08, plT:17.36, plW:73.00,
             spFaceL:0.672, spFaceR:0.737, tgtP:{x:0.50, y:0.42}, tgtM:{x:0.50, y:0.42},
             spInkL:0.0710, spInkR:0.8509, spInkT:0.0774, spInkB:0.9721, spHelm:0.096, spChin:0.351, spBandR:[0.7967,0.8509,0.8094,0.9753] }
};
function kvSetKey(){
  const k = (typeof G!=='undefined' && G && G.player && G.player.settings && G.player.settings.keyVisual) || 'classic';
  return KV_SETS[k] ? k : 'classic';
}

const LB = (function(){
  const $$ = s => document.querySelector(s);
  const AR = 1;                    // 정사각 마름모
  let clOn=true, rwOn=true, dmOn=true;
  // v90: 미션 달성 연출용 — 직전에 '사용자에게 실제로 보여준' 상태.
  //   null 이면 첫 렌더(연출 없이 그대로 그린다). 이후 false→true 로 바뀐 항목만 애니메이션.
  // v91: 로비가 화면에 없을 때의 렌더(티켓 타이머 등)는 lastSeen 을 갱신하지 않는다.
  //   갱신해 버리면 '경기 중에 달성 → 로비 복귀' 경로에서 변화가 이미 흡수돼 연출이 사라진다.
  let lastSeen = null;
  const lobbyVisible = () => {
    const el = document.getElementById('s-lobby');
    // v234: 깃발 전환 · 광고 카드가 덮고 있는 동안의 로비는 .on 이어도 안 보인다(그때 미션 연출을 쓰면 복귀 후 연출이 사라진다)
    return !!(el && el.classList.contains('on')) && !(typeof FlagWipe !== 'undefined' && FlagWipe.active);
  };
  // 화면 전환이 끝난 뒤 터지도록 약간 늦추고, 미션 순서대로 스태거를 준다.
  const ANIM_DELAY = 280, ANIM_STAGGER = 150;
  function playOnce(el, cls, ms){
    if(!el) return;
    el.classList.remove(cls);
    void el.getBoundingClientRect();   // 리플로우 강제
    el.classList.add(cls);
    setTimeout(()=>el.classList.remove(cls), ms);
  }

  function tierProgress(){
    const p = G.player.points2||0;
    for(const [name,lo,hi] of LB_TIER_STEP){
      if(name === G.player.tier){
        if(hi<=lo) return {pct:100, txt:'MAX'};
        return {pct: Math.max(0, Math.min(100, (p-lo)/(hi-lo)*100)), txt:`${p} / ${hi}`};
      }
    }
    return {pct:0, txt:String(p)};
  }

  /* ══ v215 [사용자 지시] "미션현황 아랫칸에 주간보상 추가" (모바일 외) ══════════
     주간 보상(#lb-wk)은 미션 패널 안 .lb-side 에 끼어 있다. 그래서 좁고,
     decide() 의 rwOn(inner>=190) 조건에 따라 사라지기도 한다.
     넓은 화면에서는 패널 **밖 아래 칸**(.lb-wk-host)으로 옮겨 넓게 쓴다.
     ⚠ render() 는 ResizeObserver 로도 불린다 — **이미 제자리면 아무것도 하지 않는다.**
       그러지 않으면 옮김 → 리사이즈 → 옮김 의 고리가 생긴다.
     ⚠ 폰에서는 옮기지 않는다. 단일 열이라 꺼낼 '아랫칸' 이 없다. */
  /*  주간 보상이 패널 **밖**(.lb-wk-host)에 있는지. decide() 가 이걸 봐야 한다 —
      밖에 있는데도 패널 안 자리(.lb-side 의 둘째 행)를 비워 두면 그 빈 행이
      `1fr 1fr` 로 늘어나 현재 미션 칸이 두 배가 되고, 그만큼 주루 그림이 눌린다
      (실측 1920×1080: .lb-side 229px → 주루 칸 140px, 다이아몬드 120px).
      한 술어는 한 자리(규칙 13) — 자리 판단은 placeWeekly 가, 반영은 decide 가 한다. */
  let wkOut = false;

  /*  부모의 자식을 **순서까지** 맞춘다. 이미 맞으면 DOM 을 전혀 건드리지 않는다.
      ⚠ render() 는 #lb-ms 의 ResizeObserver 로도 불린다 — "이미 제자리면 안 건드린다" 가
        계약이다. 무조건 appendChild 하면 옮김 → 리사이즈 → 옮김 고리가 생긴다.
      ⚠ 요소 기준으로만 훑는다(firstElementChild/nextElementSibling). 마크업의 공백
        텍스트 노드까지 세면 첫 호출에서 쓸데없이 한 번 더 움직인다. */
  function orderKids(parent, kids){
    if(!parent) return;
    let ref = parent.firstElementChild;
    for(const k of kids){
      if(!k) continue;
      if(ref === k){ ref = k.nextElementSibling; continue; }
      parent.insertBefore(k, ref);          // ref 가 null 이면 append 와 같다
    }
  }

  function placeWeekly(){
    const wk   = document.getElementById('lb-wk');
    const main = document.querySelector('#s-lobby .lb-main');
    const side = document.querySelector('#s-lobby .lb-side');
    if(!wk || !main || !side) return;
    /*  ⚠ v215d: **뷰포트가 아니라 게임이 들어앉은 상자**의 폭으로 판정한다.
        판정은 00-layout-width.js 한 자리에만 있다(규칙 13). CSS 도 같은 토큰을 본다. */
    const wide = (window.LayoutW && LayoutW.wide())
              || (!window.LayoutW && window.matchMedia('(min-width:820px)').matches);
    let host = document.getElementById('lb-wk-host');
    const hero   = document.querySelector('#s-lobby .lb-hero');
    const ms     = document.getElementById('lb-ms');
    const cta    = document.querySelector('#s-lobby .lb-cta');   // v216b: 히어로 아래 별도 '게임 시작' 버튼
    const ev     = document.getElementById('lb-ev');               // v216c: 이벤트/공지 캐러셀
    if(wide){
      /* 오른쪽 열은 **한 묶음**(.lb-side-col)이다 — 미션 패널과 주간 보상이 그 안에 쌓인다.
         그래야 왼쪽 열(히어로 + 메뉴 카드)이 오른쪽 높이에 끌려 벌어지지 않는다.
         왼쪽도 같은 이유로 한 묶음(.lb-left-col)으로 둔다.

         ══ v215c [사용자 보고: 주간 보상이 미션 현황 **위**에 뜬다] ════════════════
         [원인] 예전 코드는 `부모가 다르면 appendChild` 라는 **상대 연산**만 썼다.
           col 이 비어 있을 때(최초 와이드)는 ms → host 순으로 들어가 맞지만,
           좁은 화면을 한 번 거치면 좁은 가지가 ms 만 빼내고 **host 와 래퍼는 그대로 둔다.**
           그래서 다시 넓어지면 col = [host] 이고 appendChild(ms) 가 host **뒤**에 붙는다.
         [실측] 1900 → 430 → 1900 한 번 왕복으로 [lb-wk-host, lb-ms] 로 역전되고,
           이후 화면 전환·추가 왕복·창 확대 **어느 것으로도 회복되지 않는다**(흡수 상태).
           새로고침만이 탈출구였다.
         [고침] 생성과 배치를 분리하고 **순서를 명시**한다(orderKids). 상대 연산을 쓰지 않으니
           이전 상태가 무엇이든 한 번에 올바른 순서가 된다. */
      let left = document.getElementById('lb-left-col');
      if(!left){
        left = document.createElement('div');
        left.id = 'lb-left-col'; left.className = 'lb-left-col';
      }
      let col = document.getElementById('lb-side-col');
      if(!col){
        col = document.createElement('div');
        col.id = 'lb-side-col'; col.className = 'lb-side-col';
      }
      if(!host){
        host = document.createElement('div');
        host.id = 'lb-wk-host'; host.className = 'lb-wk-host';
      }
      /* v217b [사용자 지시] "PC에서 공지/메뉴 배너는 화면 가운데로" — 로비가 충분히 높으면(≥700) 배너를
         두 열 **아래 한 줄**(.lb-main 그리드 "ev ev", 가운데)로 뺀다. 짧은 창은 세로 예산이 없어 왼쪽 열 안에 둔다. */
      const lobbyEl = document.getElementById('s-lobby');
      const evRow = !!(ev && lobbyEl && lobbyEl.clientHeight >= 700);
      if(ev) ev.classList.toggle('lb-ev-row', evRow);
      if(evRow){ orderKids(main, [left, col, ev]); orderKids(left, [hero, cta]); }
      else     { orderKids(main, [left, col]);     orderKids(left, [hero, cta, ev]); }
      orderKids(col,  [ms, host]);          // 미션 현황 → 주간 보상 (지시: "미션현황 아랫칸")
      /* v215 [사용자 지시]: 아랫칸에는 **전체 주간 보상 UI**(7차전 칸 + 수령 줄)를 그린다.
         패널 안의 축약판(#lb-wk)은 숨긴다 — 같은 정보가 두 번 보이면 안 된다.
         ⚠ 내용이 바뀔 때만 다시 그린다. render() 는 ResizeObserver 로도 불리므로
           매번 innerHTML 을 갈아끼우면 리플로우 → 리사이즈 → 다시 그리기 고리가 생긴다. */
      wk.style.display = 'none';
      const html = (typeof missionWeeklyHTML === 'function') ? missionWeeklyHTML('lbwk') : '';
      if(host.getAttribute('data-h') !== html){
        host.innerHTML = html;
        host.setAttribute('data-h', html);
      }
      host.classList.add('on');
      wkOut = true;
    }else{
      wkOut = false;
      if(wk.parentElement !== side) side.appendChild(wk);
      wk.style.display = '';
      if(host){ host.classList.remove('on'); host.innerHTML=''; host.removeAttribute('data-h'); }
      /* 좁은 화면으로 돌아오면 원래 순서(히어로 → 메뉴 → 미션)로 되돌린다. */
      if(ev) ev.classList.remove('lb-ev-row');
      orderKids(main, [hero, cta, ev, ms]);          // v217: 메뉴 4버튼 제거
      /* ══ v215c [2차 결함] 와이드 전용 래퍼를 **철거**한다 ══════════════════════
         [원인] 예전 가지는 래퍼를 비우기만 하고 떼지 않았다. 그러면 폰에서
           .lb-main 자식이 [빈 left, host만 든 side, 히어로, 메뉴, 미션] 이 되는데,
           .lb-main 은 `display:flex; flex-direction:column; gap:8px` 라
           **빈 래퍼 둘이 8px 갭을 두 번 만든다.**
         [실측 430×932] 히어로 y 109 → 125, 미션 패널 313 → 297,
           decide() 가 보는 inner **289 → 273**. 임계가 그 위에 얹혀 있다
           (dmOn≥160 · rwOn≥190 · clOn≥300) — 390×668 에서는 칩 4칸이 통째로 사라졌다.
         ⚠ host 를 떼어도 잃는 것이 없다: 내용은 매번 missionWeeklyHTML() 로 다시 그리고
           수령 버튼은 인라인 onclick 이라 붙은 리스너가 없다. */
      if(host && host.parentElement) host.parentElement.removeChild(host);
      for(const id of ['lb-left-col','lb-side-col']){
        const e = document.getElementById(id);
        if(e && !e.children.length && e.parentElement) e.parentElement.removeChild(e);
      }
    }
  }

  /* ══ v217 합본 키비주얼 배치 ══════════════════════════════════════════════════
     [사용자 지시] "배경과 캐릭터를 합쳐 합본의 형태가 되어야 하며, 캐릭터에는 라이브 애니메이션 효과를 적용."
     [사용자 지시 ③] "그라데이션/블러 백드롭 등이 일체 없는 메인을 원한다."
     배경(lobby-kv-bg 1672×941)과 타자(lobby-kv-batter)는 **한 프레임**(#lb-kv-frame) 안에 고정 비율로 놓여
     같이 확대·크롭된다. 합본 안 타자 위치는 템플릿 매칭 실측(오차 134/255, 1px 탐색):
       전체 스프라이트 박스 = left 3.04% · top 10.42% · width 39.59% · height 87.90% (CSS 에 고정)
       타자 잉크 = 배트 끝 (x 0.037W, y 0.132H) · 헬멧 챙 끝 x 0.416W · 헬멧 꼭대기 y 0.256H · 턱 y 0.452H · 발 밑창 y 0.960H.
     [배치 규칙 — cover] 채움용 레이어가 없으므로 프레임이 로비를 **통째로** 덮어야 한다.
       · 세로: 위 끝(0)부터 하단 네비 뒤 10px 까지(needH). 네비는 화면 폭 전체의 불투명 바(#global-nav::before)라
         그 뒤까지 그릴 필요가 없다 — 그만큼(네비 높이 70~76px) 그림이 덜 확대된다.
       · 가로: 로비 폭 전체. H = max(needH, 로비 폭 / 비율) — 세로로 긴 화면은 좌우를, 가로로 긴 화면은 위아래를 잘라낸다.
       · x: 타자(배트 끝~챙 끝)가 '비주얼 영역 − 우상단 퀵아이콘 열'에 다 들어가면 그 가운데, 안 들어가면(세로 폰)
            **챙 끝을 퀵아이콘 열 왼쪽에 맞추고** 배트 쪽을 잘라낸다 — 얼굴이 아이콘에 가리지 않는 쪽이 우선이다.
       · y: 얼굴(헬멧~턱)이 비주얼 영역 45% 높이에 가운데로(위아래가 남는 가로 화면에서만 움직인다).
       어느 쪽이든 cover 범위 밖으로는 나가지 않게 clamp.
     [측정] offsetWidth/offsetTop — **변환과 무관한 레이아웃 값**이다. 로비 진입 애니메이션(scrIn2, scale .996→1) 중에
       getBoundingClientRect 로 재면 0.4% 작게 나와 cover 가 2~7px 모자랐다(v217b 실측). render() 는 340ms 뒤 한 번 더 부른다.
     [왜 JS] 프레임은 .lb-hero 의 실측 박스를 알아야 한다(HUD·버튼 높이에 따라 바뀜). 레이아웃에는 영향 0(absolute). */
  /* v217g: 퀵아이콘 열(3칸)을 비주얼 영역 높이에 맞춘다 — 한 칸 = 아이콘 + 라벨·여백 ≈ 아이콘 + 21px.
     영역이 낮으면 아이콘을 44px 까지 줄인다. 넉넉하면 72px(토큰) 그대로.
     ⚠ placeKeyVisual 이 열 폭(offsetWidth)을 읽으므로 그보다 **먼저** 불러야 한다. */
  function fitQuick(){
    const hero=$$('#s-lobby .lb-hero'), qk=$$('#s-lobby .lb-quick');
    if(!hero||!qk) return;
    const n = qk.children.length || 3, hh = hero.offsetHeight;
    if(!hh) return;
    /* 44px 로 줄여도 세 칸(3×65)이 안 들어가면(320×568: 영역 160px) 세로 열을 포기하고 **가로 한 줄**로 눕힌다 —
       그대로 두면 셋째 아이콘이 '게임 시작' 버튼 상자와 겹쳐 눌러도 경기가 시작됐다(실측). placeKeyVisual 은 열 폭을 읽어 타자를 그 왼쪽에 둔다. */
    /* v217h [검토] 예산은 '게임 시작' **상자 위까지**다 — 버튼 상자는 영역 아래 14px 에 걸쳐 있고(z 가 더 높다) 그 안에 든 라벨은
       눌러도 경기가 시작된다. (hh+14 로 잡았던 1차안은 360×640·375×667 에서 셋째 라벨이 버튼 상자에 들어갔다.) */
    const free = hh - 14;
    const row = free < n*(44 + 21);
    qk.classList.toggle('lb-quick-row', row);
    const ic = row ? 44 : Math.max(44, Math.min(72, Math.floor(free/n - 21)));
    const v = (ic >= 72) ? '' : (ic + 'px');
    if(qk.style.getPropertyValue('--qk') !== v){ if(v) qk.style.setProperty('--qk', v); else qk.style.removeProperty('--qk'); }
  }
  /* v217h [검토] 0.132H 는 머리가 아니라 **배트 끝**(스프라이트 잉크 맨 위)이다. PIL 실측(1122×1402):
       배트 끝 y 44 → 프레임 0.132H · 헬멧 꼭대기 y 242 → 0.256H · 턱 y 554 → 0.452H · 챙 끝 x 0.416W · 배트 끝 x 0.037W.
     v218: 상수는 KV_SETS(파일 위)로 — 세트별. */
  const KV_NAV_OVL = 10;
  function kvSet(){ return KV_SETS[kvSetKey()]; }
  function kvInfo(){ const k = kvSetKey(); return Object.assign({key:k}, KV_SETS[k]); }
  /* 세트 적용 — data-kvset · img src · 프레임 비율 · 타자 좌표. 같은 세트면 아무것도 안 한다(render 마다 불린다). */
  function applyKeyVisualSet(){
    const kv=$$('#lb-kv'); if(!kv) return;
    const key=kvSetKey(), S=KV_SETS[key];
    if(kv.getAttribute('data-kvset')===key) return;
    kv.setAttribute('data-kvset', key);
    const bg=kv.querySelector('.lb-kv-bg'), pl=kv.querySelector('.lb-hero-pl');
    if(bg && bg.getAttribute('src')!==S.bg) bg.setAttribute('src', S.bg);
    if(pl && pl.getAttribute('src')!==S.pl) pl.setAttribute('src', S.pl);
    kv.style.setProperty('--kv-ar', String(S.AR));
    kv.style.setProperty('--pl-l', kvPlLeft(S)+'%'); kv.style.setProperty('--pl-t', S.plT+'%'); kv.style.setProperty('--pl-w', S.plW+'%');
  }
  /* v221: 스프라이트 left(%) = 기준 plL + 레이아웃별 이동(plShiftM 600 미만 / plShiftP 600 이상). 리사이즈마다 placeKeyVisual 이 다시 쓴다. */
  function kvPlLeft(S, pc){
    if(pc===undefined) pc = !!(window.LayoutW && LayoutW.is(600));
    const sh = pc ? (S.plShiftP||0) : (S.plShiftM||0);
    return +(S.plL + sh).toFixed(2);
  }
  function kvBox(el, root){
    let x=0, y=0, e=el;
    while(e && e!==root){ x+=e.offsetLeft; y+=e.offsetTop; e=e.offsetParent; }
    if(e!==root){ const a=el.getBoundingClientRect(), b=root.getBoundingClientRect(); x=a.left-b.left; y=a.top-b.top; }
    return {x, y, w:el.offsetWidth, h:el.offsetHeight};
  }
  function placeKeyVisual(){
    const kv=$$('#lb-kv'), hero=$$('#s-lobby .lb-hero'), lobby=$$('#s-lobby');
    if(!kv||!hero||!lobby) return;
    const Lw=lobby.offsetWidth, Lh=lobby.offsetHeight;
    if(!Lw||!Lh) return;
    const hb=kvBox(hero, lobby);
    if(!hb.h) return;
    const KV = kvSet();
    const wide = !!(window.LayoutW && LayoutW.wide());
    kv.style.setProperty('--pl-l', kvPlLeft(KV, !!(window.LayoutW && LayoutW.is(600)))+'%');   // v221: 레이아웃별 스프라이트 이동
    const nav=document.getElementById('global-nav');
    const navH = Math.min(Lh*0.3, (nav && nav.offsetHeight) || 70);
    const needH = Lh - navH + KV_NAV_OVL;                       // 프레임 바닥 = 하단 네비 뒤 10px
    const mobile = !wide;
    /* v220 [사용자 지시] 얼굴 목표점 — 세트별 PC/모바일(KV_SETS.tgtP/tgtM, 기본 왼쪽 상단 .42/.40). */
    const tgt = (mobile ? KV.tgtM : KV.tgtP) || {x:0.42, y:0.40};
    const faceX = KV.plL/100 + ((KV.spFaceL + KV.spFaceR)/2) * KV.plW/100;   // 얼굴 중심 x(프레임 폭 비율)
    const faceY = (KV.HELM + KV.CHIN)/2;                                      // 얼굴 중심 y(프레임 높이 비율)
    let H = Math.max(needH, (Lw + 2)/KV.AR);                    // cover
    if(KV.zoom && KV.zoom > 1) H *= KV.zoom;                     // v220: 선수 기준 줌(오렌지 B 1.8 — "선수와 배경 더 줌인")
    /* 얼굴 띠의 경계 — HUD 바닥과 '게임 시작' 상자 위(로비 기준 px) */
    const hud=$$('#s-lobby .lb-top'), cta=$$('#s-lobby .lb-cta');
    const hudB = hud ? (kvBox(hud, lobby).y + hud.offsetHeight) : 0;
    const ctaTop = cta ? kvBox(cta, lobby).y : (hb.y + hb.h - 14);
    /* v218: 세로 화면(H == needH 라 위아래 여유 0)에서 턱이 버튼 밑으로 들어가면 — 바닥을 네비에 붙인 채 H 를 키워 얼굴을 끌어올린다. 상한 1.8배. */
    const needForChin = (needH - (ctaTop - 6)) / (1 - KV.CHIN);
    const chinGrew = needForChin > H;
    if(chinGrew) H = Math.min(needForChin, H*1.8);
    /* v219: 머리가 그림 위쪽에 있는 세트(투수 와인드업)는 위를 고정한 채 H 를 키워 헬멧을 HUD 아래로 내린다. */
    const hudBEst = hudB + 4;
    const needForHelm = hudBEst / Math.max(0.02, KV.HELM);
    if(needForHelm > H && !chinGrew) H = Math.min(needForHelm, needH*2.4);
    /* v225: 가로 아이콘 줄(320×568 — fitQuick 의 .lb-quick-row)에서는 얼굴(눈~턱)이 그 줄 **아래**에 와야 한다. 로비 스테이터스가 낮아지며(82 → 56px) 아이콘 줄이 26px 올라가
       줄 아래에 얼굴이 들어갈 자리가 생겼다(예전엔 자리가 모자라 어떤 배치도 못 지켰다 — kv_sets C3 가 그 경우를 건너뛰었다). 머리가 그림 위쪽에 있는 세트(투수 와인드업)는
       위를 고정한 채 H 를 조금 더 키워 눈높이(헬멧~턱의 45%)를 줄 아래 4px 로 내린다 — 턱이 '게임 시작' 위에 남을 때만. 아래의 y 맞춤도 같은 선을 지킨다(eyeMin). */
    const qkRow = $$('#s-lobby .lb-quick.lb-quick-row');
    const KV_EYE = KV.HELM + (KV.CHIN - KV.HELM) * 0.45;
    const rowB = qkRow ? (kvBox(qkRow, lobby).y + qkRow.offsetHeight) : 0;
    if(qkRow && !chinGrew){
      const needForEyes = (rowB + 4) / Math.max(0.02, KV_EYE);
      if(needForEyes > H && needForEyes * KV.CHIN <= ctaTop - 6) H = Math.min(needForEyes, needH*2.4);
    }
    /* v220: 얼굴을 목표 x 에 두려면 프레임을 그만큼 밀 수 있어야 한다 — 폭이 모자라면(와이드·정사각 세트) H 를 키운다(상한 1.8배).
       left = tx − faceX·W 가 [Lw−W, 0] 안에 들려면 W ≥ (Lw−tx)/(1−faceX) 이고 W ≥ tx/faceX. 투수 세트는 PC 에서 1.3~1.7배 확대(다리 잘림, d30). */
    const tx = hb.x + hb.w*tgt.x;
    let W = H*KV.AR;
    const needWx = Math.max((Lw - tx) / Math.max(0.05, 1 - faceX), tx / Math.max(0.05, faceX));
    if(needWx > W){ H = Math.min(needWx/KV.AR, H*1.8); W = H*KV.AR; }
    /* 얼굴 띠(헬멧~턱)가 HUD 바닥과 '게임 시작' 사이에 들어가는 상한 — 위 규칙들이 키운 H 가 이를 넘으면 얼굴이 어느 쪽이든 잘린다.
       cover 에 필요한 H 보다 작게는 내려가지 않는다(채움 우선). */
    const bandCap = ((ctaTop - 6) - hudBEst) / Math.max(0.05, KV.CHIN - KV.HELM);
    const coverH = Math.max(needH, (Lw + 2)/KV.AR);
    if(H > bandCap) { H = Math.max(coverH, bandCap); W = H*KV.AR; }
    let left = tx - faceX*W;
    left = Math.min(0, Math.max(Lw - W, left));
    /* y: 얼굴 중심을 목표 y 에 — 경계 두 개(턱 ≤ 버튼 위 6px · 헬멧 ≥ HUD 아래 4px), 둘 다 못 지키면 중간. 세로 화면은 cover 로 0 고정. */
    let top = hb.y + hb.h*tgt.y - H*faceY;
    const topMax = (ctaTop - 6) - H*KV.CHIN, topMin = Math.max((hudB + 4) - H*KV.HELM, qkRow ? (rowB + 4) - H*KV_EYE : -1e9);   // v225: 가로 아이콘 줄이면 눈높이가 줄 아래(eyeMin)
    top = (topMin <= topMax) ? Math.max(topMin, Math.min(topMax, top)) : (topMin + topMax)/2;
    top = Math.min(0, Math.max(needH - H, top));
    const st = kv.style;
    st.setProperty('--kv-w', W.toFixed(1)+'px'); st.setProperty('--kv-h', H.toFixed(1)+'px');
    st.setProperty('--kv-l', left.toFixed(1)+'px'); st.setProperty('--kv-t', top.toFixed(1)+'px');
    /* 콘페티 호스트 = 프레임 안에서 로비가 보이는 상자 */
    st.setProperty('--cf-l', (-left).toFixed(1)+'px'); st.setProperty('--cf-t', (-top).toFixed(1)+'px');
    st.setProperty('--cf-w', Lw+'px'); st.setProperty('--cf-h', needH.toFixed(1)+'px');
    kv.setAttribute('data-kv', (wide?'wide':'narrow') + ' ' + Math.round(W) + 'x' + Math.round(H));
  }
  let _kvT = 0;

  function decide(){
    const panel=$$('#lb-ms'); if(!panel) return;
    const cs=getComputedStyle(panel);
    const inner=panel.clientHeight-parseFloat(cs.paddingTop)-parseFloat(cs.paddingBottom);
    dmOn = inner >= 160;
    if(dmOn){
      /* v219: 칩 1열 종대 = 머리 + 현재 미션(실측 상자: 폭이 좁으면 설명이 줄바꿈돼 더 높다) + 칩 4×34 + 간격 3×6 + 행 간격 2×9 */
      const hd=$$('#lb-ms .lb-ms-h'), nw=$$('#lb-now');
      const need = ((hd && hd.offsetHeight) || 25) + ((nw && nw.offsetHeight) || 107) + 154 + 18;
      clOn = inner >= need; rwOn = !wkOut && inner >= 190;
    }
    else    { clOn = false; rwOn = false; }   // [검토] 와이드 no-dm(안쪽 110~159)은 칩 4줄(154)이 들어갈 수 없다 — 단일 열은 CSS 가 이미 숨긴다
    panel.classList.toggle('no-dm', !dmOn);
    const chips=$$('#lb-chips'); if(chips) chips.style.display = clOn ? '' : 'none';
    const side=$$('.lb-side');   if(side) side.classList.toggle('no-rw', !rwOn);
  }

  function fitStage(){
    const card=$$('#lb-route'), st=$$('#lb-stage');
    if(!card||!st) return;
    if(getComputedStyle(card).display==='none'){ st.style.width='0px'; st.style.height='0px'; return; }
    const cs=getComputedStyle(card);
    const px=parseFloat(cs.paddingLeft)+parseFloat(cs.paddingRight);
    const py=parseFloat(cs.paddingTop)+parseFloat(cs.paddingBottom);
    const cw=card.clientWidth-px-2, ch=card.clientHeight-py-2;
    if(cw<=0||ch<=0) return;
    let w=cw, h=w/AR;
    if(h>ch){ h=ch; w=h*AR; }
    st.style.width=Math.floor(w)+'px';
    st.style.height=Math.floor(h)+'px';
    st.classList.toggle('sm', w<172);
    st.classList.toggle('xs', w<128);
    // v167b: 배지가 .lb-route 좌표계로 옮겨져 카드에도 같은 단계 클래스를 미러링한다.
    card.classList.toggle('sm', w<172);
    card.classList.toggle('xs', w<128);
  }

  function tighten(el, cls){
    if(!el) return;
    cls.forEach(c=>el.classList.remove(c));
    if(getComputedStyle(el).display==='none') return;
    for(const c of cls){
      if(el.scrollHeight<=el.clientHeight+1) break;
      el.classList.add(c);
    }
  }

  /* v223: 유저 스테이터스(header.lb-top)만 갱신 — render() 에서 떼어 냈다(내용은 그대로).
     메뉴 화면 상단의 스테이터스는 이 로비 것을 **원본**으로 비춘다(usSync). 메뉴에서 재화가 바뀌면 미션·키비주얼까지 다시 그릴 필요 없이 이것만 부른다. */
  function renderHud(){
    // 프로필 / 재화
    const nm=$$('#lb-name'); if(nm) nm.textContent = G.player.name || '유저';
    // v167: 칭호를 장착했으면 티어 캡슐 자리를 칭호가 대체한다.
    //   '(칭호 없음)' 이면 기존 티어 표시를 그대로 유지해 정보 공백을 만들지 않는다.
    const tr=$$('#lb-tier');
    if(tr){
      const tt = titleById(G.player.title);
      if(tt && tt.id !== 'none'){
        tr.classList.remove('clickable');
        tr.removeAttribute('role'); tr.removeAttribute('tabindex');
        tr.onclick = null; tr.onkeydown = null; tr.title = '';
        tr.innerHTML = tt.name;
        tr.classList.remove(...TIER_CLASS_ALL);
        tr.classList.add('lb-title');
        tr.style.setProperty('--tc', tt.color);
      } else {
        tr.classList.remove('lb-title');
        tr.style.removeProperty('--tc');
        // v170: 티어 옆에 '티어 내 순위'를 붙이고, 누르면 리더보드의 내 위치로 간다.
        //   순위는 비동기로 채운다(없는 동안에도 티어 표시는 그대로 보인다).
        tr.innerHTML = '<img class="lb-tier-ic" src="'+tierIcon(G.player.tier)+'" alt="">'+G.player.tier
                     + '<span class="lb-tier-rk" id="lb-tier-rk" hidden></span>';
        applyTierClass(tr, G.player.tier);
        tr.classList.add('clickable');
        tr.setAttribute('role','button');
        tr.setAttribute('tabindex','0');
        tr.title = '리더보드에서 내 티어 순위 보기';
        tr.onclick = ()=>openLeaderboardAtMe('tier');
        tr.onkeydown = e=>{ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); openLeaderboardAtMe('tier'); } };
        refreshTierRankBadge();
      }
    }   // v107 / v114 아이콘
    const av=$$('#lb-avtx');
    if(av){
      const a = avatarById(G.player.avatar);
      if(a.src) av.innerHTML = '<img src="'+a.src+'" alt="">';
      else      av.textContent = (G.player.name||'U').trim().charAt(0).toUpperCase() || '9';
    }
    const tp = tierProgress();
    const xf=$$('#lb-xpf'); if(xf) xf.style.width = tp.pct+'%';
    const xt=$$('#lb-xpt'); if(xt) xt.textContent = tp.txt;
    const pt=$$('#lb-pts'); if(pt){ if(_lastPts===null){ pt.textContent=(G.player.points||0).toLocaleString(); _lastPts=G.player.points|0; } }
    ticketTick();
    const tx=$$('#lb-tix'); if(tx && _lastTix===null){ tx.textContent = Math.min(G.player.tickets, LB_TICKET_MAX) + ' / ' + LB_TICKET_MAX; _lastTix = Math.min(G.player.tickets, LB_TICKET_MAX); }
    refreshWallet();                       // v93: 롤업 + 증감 플로팅
    const tt=$$('#lb-tix-t'); if(tt) tt.textContent = ticketRemainText();
    // v105: 대전권이 바닥나면 칩이 붉게 맥동하고, 처음 0이 된 순간 한 번 흔들린다.
    const _chip = tx ? tx.closest('.lb-chip') : null;
    if(_chip){
      const _empty = (G.player.tickets|0) <= 0;
      const _was = _chip.classList.contains('tix-empty');
      _chip.classList.toggle('tix-empty', _empty);
      if(_empty && !_was){
        _chip.classList.remove('tix-alarm'); void _chip.offsetWidth; _chip.classList.add('tix-alarm');
        setTimeout(()=>_chip.classList.remove('tix-alarm'), 700);
      }
    }
  }

  function render(){
    const d = lbDaily();
    if(!d.att){ d.att = true; if(typeof markSave==='function') markSave(); }   // v217: 출석(+시즌 login)은 그날 첫 렌더에 바로 저장한다
    if(window.Season) Season.track('login');   // v217 시즌 미션 — 출석일(lbToday) 하루 1회만 누적
    try{ if(typeof rankTick==='function') rankTick(); }catch(e){ console.warn('[rank] 점검 실패', e); }   // v239: 분기 시즌 이월 · 챌린저 자격(매일 04시)

    renderHud();   // 프로필 / 재화 — v223: 메뉴 화면의 스테이터스도 같은 함수로 갱신한다(LB.renderHud)

    // 덱 미완성 알림
    const dd=$$('#lb-deck-dot'); if(dd) dd.hidden = deckIsComplete();

    // 미션 상태
    const cnt = lbDoneCount();
    const dn=$$('#lb-dm-done'); if(dn) dn.textContent = cnt;
    const states = [lbDone(0), lbDone(1), lbDone(2), lbDone(3)];
    const visible = lobbyVisible();
    const reduceMo0 = c9Reduced();
    // v91: 로비가 실제로 보이는 렌더에서만 연출한다.
    // v168: 선분 i(=lb-seg{i+1}) 의 양 끝 미션 인덱스
    const SEG_ENDS = [[3,0],[0,1],[1,2],[2,3]];
    const newly = states.map((on,i)=> !!(on && visible && !reduceMo0 && lastSeen && !lastSeen.states[i]));
    let animSlot = 0;   // 동시에 여러 개 달성돼도 순서대로 터지도록
    for(let i=0;i<4;i++){
      const on = states[i], fresh = newly[i];
      const delay = fresh ? ANIM_DELAY + (animSlot++) * ANIM_STAGGER : 0;
      const chip = document.querySelector('#lb-chips li[data-i="'+i+'"]');
      if(chip){ chip.classList.toggle('on', on); const n=chip.querySelector('.lb-mn'); if(n) n.textContent = LB_MISSIONS[i].name;
                if(fresh) setTimeout(()=>playOnce(chip,'just-on',480), delay); }
      const node = document.querySelector('.lb-node[data-i="'+i+'"]');
      if(node){
        node.classList.toggle('on', on);
        const s=node.querySelector('strong'); if(s) s.textContent = clOn ? ['1루','2루','3루','홈'][i] : LB_MISSIONS[i].name;
        const b=node.querySelector('b'); if(b) b.textContent = on ? '완료' : '미달성';
        if(fresh) setTimeout(()=>playOnce(node,'just-on',560), delay);
      }
      /* v168: 선분은 '양 끝 미션이 둘 다 완료'일 때만 잇는다.
         기존에는 seg(i+1) 을 states[i] 하나로 켜서, 미달성 노드로 초록선이
         뻗어 나가는 그림이 나왔다(카드강화·출석체크만 완료인데 대전1회·대전3회
         쪽으로 선이 이어짐).
         SVG 좌표 기준 각 선분의 양 끝 노드 인덱스:
           seg1 (120,206)→(206,120) 하단↔우측 = i3 ↔ i0
           seg2 (206,120)→(120,34)  우측↔상단 = i0 ↔ i1
           seg3 (120,34) →(34,120)  상단↔좌측 = i1 ↔ i2
           seg4 (34,120) →(120,206) 좌측↔하단 = i2 ↔ i3                        */
      const segOn = states[SEG_ENDS[i][0]] && states[SEG_ENDS[i][1]];
      const segFresh = fresh && segOn;
      const seg = document.getElementById('lb-seg'+(i+1));
      /* v170: 켜진 선분 위에 '흐르는 빛' 오버레이를 얹는다.
         원본 stroke 는 그라데이션을 유지해야 하므로 dasharray 를 직접 걸 수 없다.
         같은 d 를 가진 복제 path 를 한 겹 덮고 그쪽만 dashoffset 을 돌린다. */
      updateSegFlow(i+1, segOn);
      if(seg){ seg.classList.toggle('on', segOn);
               if(segFresh) setTimeout(()=>{
                          const L=(seg.getTotalLength&&seg.getTotalLength())||120;
                          seg.style.strokeDasharray=L; seg.style.setProperty('--seg-len',L);
                          playOnce(seg,'just-on',580);
                          setTimeout(()=>{ seg.style.strokeDasharray=''; }, 600); }, delay); }
      const bs  = document.getElementById('lb-base'+(i+1));
      if(bs){ bs.classList.toggle('on', on); if(fresh) setTimeout(()=>playOnce(bs,'just-on',540), delay); }
    }

    // 현재 미션
    let curIdx = -1;
    for(let i=0;i<4;i++){ if(!lbDone(i)){ curIdx=i; break; } }
    const nt=$$('#lb-now-t'), nd=$$('#lb-now-d');
    const nowBox = $$('#lb-now');
    const setNow = ()=>{
      if(nt) nt.textContent = curIdx>=0 ? LB_MISSIONS[curIdx].name : '오늘의 미션 완료';
      if(nd) nd.textContent = curIdx>=0 ? LB_MISSIONS[curIdx].desc : '홈인 보상을 받을 수 있습니다';
    };
    // v90: 현재 미션이 바뀌었으면 나가기 → 내용 교체 → 들어오기 순으로 연출
    const curChanged = visible && !reduceMo0 && lastSeen && lastSeen.curIdx !== curIdx;
    if(curChanged && nowBox){
      const swapAt = ANIM_DELAY + Math.max(0, animSlot-1) * ANIM_STAGGER + 180;  // 루 연출이 끝난 뒤
      setTimeout(()=>{
        nowBox.classList.remove('swap-in');
        playOnce(nowBox,'swap-out',200);
        setTimeout(()=>{ setNow(); nowBox.classList.remove('swap-out'); playOnce(nowBox,'swap-in',340); }, 180);
      }, swapAt);
    } else setNow();
    const pf=$$('#lb-pg-f'); if(pf) pf.style.width = (cnt/4*100)+'%';
    const ptx=$$('#lb-pg-t'); if(ptx) ptx.textContent = cnt+' / 4 달성';

    // v167: 홈인 보상은 주루상황도 위 오버레이로 옮겼다.
    //   4/4 이면서 미수령일 때만 블러 레이어 + 수령 버튼이 뜬다.
    const ready = (cnt >= 4 && !d.claimed);
    const ov = $$('#lb-home-ov');
    if(ov){
      ov.hidden = !ready;
      ov.classList.toggle('on', ready);
    }
    // 배지는 마름모 위쪽(오버레이 바깥)에 있어 오버레이로 가려지지 않는다.
    //   보상 수령 상태에서는 시선을 분산시키므로 스테이지 클래스로 함께 숨긴다.
    const rt = $$('#lb-route'); if(rt) rt.classList.toggle('hm-on', ready);
    // v170: 4변이 모두 이어지면 흐름 속도를 올린다(완주 상태의 보상감)
    const stAll = $$('#lb-stage');
    if(stAll) stAll.classList.toggle('all-on', states.every(Boolean));
    // v167: 기존 홈인 보상 칸은 주간 보상 진행 표시로 전환
    renderWeeklyMini();

    const navDot=$$('#lb-nav-dot'); if(navDot) navDot.hidden = !(ready || weeklyCanClaim());
    // 미션 패널 자체의 알림 점 — 수령 가능한 것이 있으면 켠다
    const msDot=$$('#lb-ms-dot');
    if(msDot) msDot.hidden = !(ready || weeklyCanClaim());

    if(visible) lastSeen = {states, curIdx};   // v91: 보이는 렌더에서만 '봤다'고 기록
    // 적응형 배치
    placeWeekly();            // v215: 넓은 화면에서는 주간 보상을 패널 밖 아랫칸으로
    /* v217: 퀵아이콘(카드뽑기·우편함·리더보드) — 우편함에 안 읽은/안 받은 우편 수 배지. 미션 알림은 패널 #lb-ms-dot 가 맡는다. */
    try{
      const qm=document.getElementById('lb-qk-mail-dot');
      if(qm){
        const n = (window.Mailbox && typeof Mailbox.badgeCount==='function') ? (Mailbox.badgeCount()|0) : 0;
        qm.hidden = !(n > 0); qm.textContent = n > 99 ? '99+' : String(n);
      }
    }catch(e){}
    applyKeyVisualSet();      // v218: 설정의 키비주얼 세트(같으면 no-op)
    fitQuick();               // v217g: 퀵아이콘 크기를 비주얼 영역 높이에 맞춘다(placeKeyVisual 보다 먼저)
    placeKeyVisual();         // v217: 합본 키비주얼 프레임을 비주얼 영역 실측에 맞춘다
    clearTimeout(_kvT); _kvT = setTimeout(()=>{ if(lobbyVisible()){ applyKeyVisualSet(); fitQuick(); placeKeyVisual(); } }, 340);   // v217b: 진입 애니메이션(.30s) 뒤 한 번 더
    decide(); fitStage();
    tighten($$('#lb-now'), ['t1','t2','t3']);
    tighten($$('#lb-rw'),  ['t1','t2']);
    requestAnimationFrame(()=>{ decide(); fitStage(); });
  }

  function bind(){
    let t=null;
    const kick=()=>{ clearTimeout(t); t=setTimeout(()=>{ if(document.getElementById('s-lobby').classList.contains('on')) render(); }, 40); };
    window.addEventListener('resize', kick);
    /* v217h [검토] 채움 레이어가 없어 프레임 바닥은 네비 뒤 10px 뿐이다 — 창 높이만 바뀌는 드래그에서 40ms 디바운스를 기다리면
       그 사이 단색 띠가 비친다. 값싼 배치(변수 4개)는 리사이즈마다 **즉시** 한다. 무거운 render() 만 디바운스. */
    window.addEventListener('resize', ()=>{ const l=document.getElementById('s-lobby');
      if(l && l.classList.contains('on')){ fitQuick(); placeKeyVisual(); } });
    if(window.ResizeObserver){
      const p=document.getElementById('lb-ms');
      if(p) new ResizeObserver(kick).observe(p);
      const h=document.querySelector('#s-lobby .lb-hero');   // v217: 비주얼 영역 → 키비주얼 프레임 재배치
      if(h) new ResizeObserver(kick).observe(h);
    }
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded', bind);
  else bind();

  return {render, renderHud, fit:fitStage, placeKeyVisual, applyKeyVisual:applyKeyVisualSet, kvInfo};   // v217: placeKeyVisual 공개(검증기·리사이즈) · v218: 세트
})();

/* v218: 설정 → 화면 → 메인 비주얼. 저장 뒤 로비가 떠 있으면 바로 다시 그린다(프레임·타자·콘페티 전부 재배치). */
/* v219: 설정 썸네일 — 4:3 상자 안에 세트 프레임을 cover 로 넣고 얼굴(헬멧~턱, 배트 끝~오른끝 가운데)을 가운데에.
   배경·타자 이미지는 KV_SETS 의 같은 문자열을 참조한다(병합본에서 data URI 가 늘지 않는다). */
function kvThumbStyle(S){
  const bw = 4, bh = 3; let w, h;
  if(S.AR >= bw/bh){ h = bh; w = bh*S.AR; } else { w = bw; h = bw/S.AR; }
  const fx = (S.BAT_L + S.KEEP_R)/2, fy = (S.HELM + S.CHIN)/2;
  let l = bw/2 - fx*w, t = bh/2 - fy*h;
  l = Math.min(0, Math.max(bw - w, l)); t = Math.min(0, Math.max(bh - h, t));
  return 'left:' + (l/bw*100).toFixed(2) + '%;top:' + (t/bh*100).toFixed(2) + '%;width:' + (w/bw*100).toFixed(2) + '%;height:' + (h/bh*100).toFixed(2) + '%';
}
function kvOptionHTML(k){
  const S = KV_SETS[k], on = (kvSetKey() === k);
  return '<button type="button" class="kv-opt' + (on ? ' on' : '') + '" role="radio" aria-checked="' + (on ? 'true' : 'false') + '" data-kv="' + k + '" onclick="setKeyVisual(' + "'" + k + "'" + ')">'
    + '<i class="kvt"><span class="kvt-fr" style="' + kvThumbStyle(S) + '"><img class="kvt-bg" src="' + S.bg + '" alt=""><img class="kvt-pl" src="' + S.pl + '" alt="" style="left:' + S.plL + '%;top:' + S.plT + '%;width:' + S.plW + '%"></span></i>'
    + '<span class="kv-lb">' + S.label + '</span></button>';
}
function setKeyVisual(key){
  if(!KV_SETS[key]) key = 'classic';
  const s = (G.player.settings = G.player.settings || {});
  if(s.keyVisual !== key){
    s.keyVisual = key;
    try{ saveGame(); }catch(e){}
  }
  try{
    LB.applyKeyVisual();
    const lob = document.getElementById('s-lobby');
    if(lob && lob.classList.contains('on')) LB.render();
  }catch(e){}
  document.querySelectorAll('#pf-body .st-kv[data-set="kv"] .kv-opt').forEach(b=>{
    const on = b.getAttribute('data-kv')===key; b.classList.toggle('on', on); b.setAttribute('aria-checked', on?'true':'false');
  });
}

/* v169: 대전권 충전 경로를 둘로 연다 — 광고(무료) / 포인트(100P).
   100P 는 가챠 1회와 같은 값이라 '뽑기 한 번 대신 한 판 더' 로 교환비가 읽힌다. */
/* v170: 티어 내 순위 배지.
   승점이 바뀔 때마다 서버를 때리면 낭비이므로 값이 바뀐 경우에만 갱신한다. */
let _tierRankKey = null;
function refreshTierRankBadge(force){
  const el = document.getElementById('lb-tier-rk');
  if(!el) return;
  const key = G.player.tier + ':' + (G.player.points2|0);
  if(!force && key === _tierRankKey && el.textContent){ el.hidden = false; return; }
  _tierRankKey = key;
  Api.fetchMyTierRank('tier').then(r=>{
    const e2 = document.getElementById('lb-tier-rk');
    if(!e2) return;
    if(!r.ok || !r.data || !r.data.rank){ e2.hidden = true; return; }
    e2.textContent = r.data.rank.toLocaleString() + '위';
    e2.hidden = false;
  }).catch(()=>{});
}

function lobbyAdTicket(){
  if(G.player.tickets>=LB_TICKET_MAX){gameToast('대전권 가득',`이미 최대치(${LB_TICKET_MAX})입니다.`,'#ffd700');return;}
  openTicketBuy();
}

function openTicketBuy(){
  closeTicketBuy();
  const pts = G.player.points|0, price = TICKET_POINT_PRICE, canPay = pts >= price;
  const m = document.createElement('div');
  m.id = 'ticket-buy';
  m.innerHTML = '<div class="tb-box">'
    + '<div class="tb-h"><img src="assets/icon-ticket.png" alt=""><b>대전권 충전</b>'
    +   '<span class="tb-cur">'+G.player.tickets+' / '+LB_TICKET_MAX+'</span></div>'
    + '<button class="tb-opt ad" onclick="ticketBuyAd()">'
    +   '<span class="tb-i">▶</span><div><strong>광고 보고 받기</strong><small>무료 · 대전권 1장</small></div>'
    +   '<span class="tb-go">›</span></button>'
    + '<button class="tb-opt pt'+(canPay?'':' off')+'"'+(canPay?' onclick="ticketBuyPoints()"':' disabled')+'>'
    +   '<span class="tb-i"><img src="assets/icon-points.png" alt=""></span>'
    +   '<div><strong>'+price.toLocaleString()+' 포인트로 구매</strong>'
    +   '<small>'+(canPay ? '보유 '+pts.toLocaleString()+'P · 대전권 1장'
                          : '포인트가 '+(price-pts).toLocaleString()+'P 부족합니다')+'</small></div>'
    +   '<span class="tb-go">'+(canPay?'›':'')+'</span></button>'
    + '<button class="tb-x" onclick="closeTicketBuy()">닫기</button>'
    + '</div>';
  m.addEventListener('click', e=>{ if(e.target===m) closeTicketBuy(); });
  document.body.appendChild(m);
}
function closeTicketBuy(){
  const e=document.getElementById('ticket-buy'); if(!e) return;
  if(typeof closeModalFx==='function') closeModalFx(e); else e.remove();
}
function ticketBuyAd(){
  closeTicketBuy();
  const backTo = currentScreen() || 'lobby';
  // v89: 광고 보상은 Api 경유. 서버 전환 시 광고 네트워크 S2S 콜백 검증 후 지급된다.
  showAd('ticket',(adToken)=>{ Api.claimAdReward('ticket', adToken||null).then(r=>{
    if(currentScreen()==='ad') goScreen(backTo==='ad' ? 'lobby' : backTo);
    if(!r.ok){ gameToast('지급 실패', r.message, '#ff6b6b'); return; }
    saveGame(); LB.render(); updateLobby();
    gameToast('대전권 지급 완료','광고 시청 보상으로 대전권 1장을 획득했습니다.','#22c55e');
  });});
}
function ticketBuyPoints(){
  Api.buyTicket().then(r=>{
    if(!r.ok){ gameToast('구매 실패', r.message, '#ff6b6b'); return; }
    closeTicketBuy(); saveGame(); LB.render(); updateLobby();
    gameToast('대전권 구매 완료',
      TICKET_POINT_PRICE.toLocaleString()+'P 를 사용해 대전권 1장을 구매했습니다.', '#22c55e');
  });
}

function lobbyRecords(){
  gameToast('기록실', '총 전적: '+G.player.wins+'승 '+G.player.losses+'패\n티어: '+G.player.tier+'\n승점: '+G.player.points2, '#ffd700');
}

function lobbyFocusMission(){
  // v167: 미션 패널을 플래시로 강조하던 임시 동작을 전용 화면 진입으로 교체.
  goScreen('mission');
}

// ── 로비: 주간 보상 미니 진행 표시 (기존 홈인 보상 칸 자리) ──
function renderWeeklyMini(){
  const w = lbWeekly();
  const done = weeklyProgress();
  const nx   = weeklyNextReward();
  const can  = weeklyCanClaim();
  const box  = document.getElementById('lb-wk');
  if(!box) return;
  box.classList.toggle('ready', can);
  box.classList.toggle('full', done >= WEEKLY_DAYS);   // v170: 완주 시 트랙 강조
  const t = document.getElementById('lb-wk-t');
  if(t) t.textContent = '주간 보상';
  const p = document.getElementById('lb-wk-p');
  if(p) p.textContent = done + ' / ' + WEEKLY_DAYS;
  const f = document.getElementById('lb-wk-f');
  //  구분점이 0%~100% 등간격이므로 채움도 (done-1)/(N-1) 로 맞춰야 점과 정확히 겹친다.
  //  ※ 퍼센트를 그대로 쓰면 안 된다. 절대배치 요소의 width:% 는 트랙의 '패딩 박스'(W)에
  //    대해 풀리는데, 구분점은 좌우 5px 인셋 영역(W-10) 기준이라 3.3px 어긋난다.
  //    --wkp 로 숫자만 넘기고 CSS 가 calc((100% - 10px) * --wkp / 100) 으로 맞춘다.
  if(f){
    const pct = (done <= 0) ? 0 : Math.min(100, (done-1)/Math.max(1,WEEKLY_DAYS-1)*100);
    f.style.setProperty('--wkp', pct.toFixed(4));
    f.hidden = (done <= 0);          // 0칸일 때는 채움을 그리지 않는다
  }
  const s2 = document.getElementById('lb-wk-s');
  if(s2) s2.textContent = can ? (nx.label + ' · ' + weeklyRewardText(nx)) : '내일 다시 받을 수 있습니다';
  // v167b: 도트 나열 → 일자형 트랙 위 요일 구분점.
  //   구분점을 트랙 위에 등간격으로 절대배치하고, 채움 바가 그 아래를 지나간다.
  const dots = document.getElementById('lb-wk-dots');
  if(dots){
    const N = WEEKLY_DAYS;
    dots.innerHTML = WEEKLY_REWARDS.map((r,i)=>{
      const st = weeklyCellState(i);
      const pos = (N === 1) ? 50 : (i/(N-1)*100);
      return '<i class="wk-n '+st+(r.big?' big':'')+'" style="left:'+pos.toFixed(2)+'%"'
           + ' title="'+r.label+' · '+weeklyRewardText(r)+'"></i>';
    }).join('');
  }
}

/* ── 데일리 홈인 보상 수령 ────────────────────────────────────────────────
   v167 연출: 주루상황도가 금빛으로 물들며 발광 → 화면 플래시 → 결과 모달.
   보상 자체는 Api.claimDaily() 가 확정한 뒤에만 연출한다(연출 선행 금지). */
function lobbyClaimDaily(){
  const d=lbDaily(), cnt=lbDoneCount();
  if(d.claimed){ gameToast('데일리 미션', '오늘 보상은 이미 수령했습니다.', '#7a90b0'); return; }
  if(cnt < 4){
    const rest = LB_MISSIONS.filter((m,i)=>!lbDone(i)).map(m=>'· '+m.name).join('\n');
    gameToast('데일리 미션', `남은 미션 ${4-cnt}개\n${rest}`, '#1787ff');
    return;
  }
  const btn = document.getElementById('lb-home-b');
  if(btn) btn.disabled = true;
  Api.claimDaily().then(r=>{
    if(!r.ok){ if(btn) btn.disabled=false; gameToast('데일리 미션', r.message, '#ff6b6b'); return; }
    saveGame();
    const got = r.data || {points:500, tickets:1};
    /* v219 [검토] 이 함수는 미션 화면의 '보상 수령' 버튼도 부른다 — 그때 #lb-stage 는 숨은 로비 안이라 연출이 (0,0)에 찍혔다.
       보이는 대상(.ms-reward)을 고르고, 끝나면 미션 화면도 다시 그린다. 마름모 한 바퀴는 홈인 전용(baseRun). */
    const msBox = document.querySelector('#s-mission.on .ms-reward');
    playClaimFx(msBox || document.getElementById('lb-stage')).then(()=>{   // v220: 롤백(v218 연출)
      LB.render();
      if(btn) btn.disabled = false;   // [검토] 04:00 리셋을 넘긴 세션에서 다음 4/4 버튼이 죽어 있지 않게
      if(document.getElementById('ms-body') && typeof renderMissionScreen==='function') renderMissionScreen();
      openRewardModal('홈인 보상', 'assets/icon-reward.png',
        [ {label:'포인트', value:'+ ' + (got.points||500).toLocaleString() + ' P'},
          {label:'대전권', value:'+ ' + (got.tickets||1)} ],
        '오늘의 미션 4개를 모두 달성했습니다.');
    });
  }).catch(()=>{ if(btn) btn.disabled=false; });
}

/* ── 주간 보상 수령 (광고 시청 조건) ──────────────────────────────────────
   광고 로드 실패 시에도 출석은 부여한다. 광고는 수익 수단이지 진행의 볼모가
   아니며, fill rate 가 100%가 아닌 이상 실패 시 미지급은 곧바로 CS 로 돌아온다. */
function claimWeekly(){
  if(!weeklyCanClaim()){
    gameToast('주간 보상', '오늘 보상은 이미 받았습니다.\n' + lbResetRemainText(), '#7a90b0');
    return;
  }
  const idx = weeklyNextIndex();
  const rw  = WEEKLY_REWARDS[idx];
  /* v215: 주간 보상 UI 가 미션 화면과 로비 아랫칸 두 곳에 있을 수 있다.
     어느 쪽이 떠 있든 동작하도록 둘 다 집는다. */
  const btns = [...document.querySelectorAll('#ms-wk-btn, #lbwk-wk-btn')];
  const btn = btns[0] || null;
  btns.forEach(b=>b.disabled = true);

  // v168: showAd() 는 goScreen('ad') 로 화면을 바꾼다. ticket·gacha 는 콜백에서
  //   다른 화면으로 이동하지만 weekly 는 지급만 하고 끝나 광고 화면에 갇혔다.
  //   진입 직전 화면을 기억해 두었다가 지급 시점에 반드시 되돌린다.
  const backTo = currentScreen() || 'mission';
  const restore = ()=>{
    try{ if(currentScreen() === 'ad') goScreen(backTo === 'ad' ? 'mission' : backTo); }
    catch(e){ try{ goScreen('mission'); }catch(e2){} }
  };

  const grant = (adOk)=>{
    restore();
    Api.claimWeekly(idx, adOk ? 'local-demo' : null).then(r=>{
      btns.forEach(b=>b.disabled = false);
      if(!r.ok){ restore(); gameToast('주간 보상', r.message, '#ff6b6b'); return; }
      saveGame();
      const cell = document.querySelector('#ms-wk-grid .wk-cell[data-i="'+idx+'"]')
                || document.querySelector('#lbwk-wk-grid .wk-cell[data-i="'+idx+'"]');
      playClaimFx(cell).then(()=>{
        if(document.getElementById('ms-body')) renderMissionScreen();
        LB.render();
        const rows = [];
        if(rw.points)  rows.push({label:'포인트', value:'+ ' + rw.points.toLocaleString() + ' P'});
        if(rw.tickets) rows.push({label:'대전권', value:'+ ' + rw.tickets});
        openRewardModal(rw.label + ' 보상', 'assets/icon-reward.png', rows,
          (r.data && r.data.adFallback)
            ? '광고를 불러오지 못했지만 보상은 정상 지급되었습니다.'
            : (idx+1 >= WEEKLY_DAYS ? '7차전까지 완주했습니다. 내일 새 주기가 시작됩니다.'
                                    : '내일 ' + WEEKLY_REWARDS[idx+1].label + ' 보상을 받을 수 있습니다.'));
      });
    }).catch(()=>{ if(btn) btn.disabled=false; restore(); });
  };

  // 광고 표시 → 실패해도 지급(폴백). showAd 는 콜백 기반이라 타임아웃으로 실패를 감지한다.
  let settled = false;
  const fallback = setTimeout(()=>{
    if(settled) return; settled = true;
    gameToast('광고를 불러오지 못했습니다', '오늘 주간 보상은 자동으로 지급됩니다.', '#ffbf3d');
    grant(false);
  }, 8000);
  try{
    showAd('weekly', ()=>{ if(settled) return; settled = true; clearTimeout(fallback); grant(true); });
  }catch(e){
    if(!settled){ settled = true; clearTimeout(fallback); grant(false); }
  }
}

/* ── 공통: 보상 수령 연출 ────────────────────────────────────────────────
   대상 엘리먼트가 흰색→금빛으로 물들며 빛을 뿜다가 한 번 번쩍인다.
   prefers-reduced-motion 이면 즉시 resolve 한다. */
/* v218 [사용자 지시] "보상 수령 시 이펙트가 이전에 비해 지나치게 소박한데 잘못나오고 있는 것 같다. 재점검할 것."
   [실측] 연출 자체(.claim-fx 금빛 발광 → 화면 플래시 → 모달 글로우·파티클)는 v197 과 같은 코드가 그대로 돈다. 문제는 **대상**:
     폰(단일 열)의 홈인 보상은 #lb-stage(주루 마름모)에 연출을 거는데, v215 부터 단일 열에서는 .lb-route 가 display:none 이라
     **보이지 않는 요소가 빛나고** 화면 플래시만 남았다 — '소박'의 정체. 주간·시즌·우편은 행(.wk-cell/.ms-srow/.ml-row)이라 보였지만
     작은 칸 하나가 밝아지는 정도였다.
   [조치] ① 대상이 안 보이면 보이는 조상(미션 카드 #lb-ms)으로 올린다 ② 대상 중심에서 터지는 링 2겹 + 조각 26개(.claim-burst, body 직속
     fixed, 1.5초 뒤 제거)를 모든 수령에 더한다 ③ 플래시·모달은 그대로. 모션 최소화면 전부 없음(전과 같다). */
function claimFxTarget(el){
  let e = el;
  while(e && e !== document.body && e.offsetParent === null && getComputedStyle(e).position !== 'fixed') e = e.parentElement;
  return (e && e !== document.body) ? e : el;
}
/* v221 [사용자 지시] "보상 수령 이펙트에서 도넛형 레이어가 너무 완성도가 떨어져보임. 기존에 보상박스가 빛나며 터지는 연출을
   복원가능하면 복원하고, 아니라면 다른 프로덕션 레벨의 연출로 변경할 것." — 링 2겹(.cb-ring)을 없애고 **박스가 빛나며 터지는** 구성으로:
   박스(보상 아이콘: 홈인 오버레이 .lb-home-ic · 미션 .ms-reward img · 우편 .ml-ico, 없으면 대상 자체)가 눌렸다가(.9) 부풀며(1.3) 2.6배 밝기로 번쩍이고(.claim-box),
   그 중심에서 후광 2겹(채운 방사형 발광) → 광선 12줄(원뿔) + 별 조각 8 + 둥근 조각 26 이 퍼진다. 크기는 박스 크기(--bs, 56~220px)에 비례. CSS 32-v221.css ⑤ */
function claimFxBox(el){
  const cands = el.querySelectorAll('#lb-home-ov:not([hidden]) .lb-home-ic, .ms-reward img, img.ml-ico');   // [검토] 첫 후보가 숨어 있으면 다음 후보
  for(const b of cands){ if(b.offsetParent !== null && b.getBoundingClientRect().width > 0) return b; }
  return el;
}
function spawnClaimBurst(target, box){
  const src = box || target;
  const r = src.getBoundingClientRect();
  if(!r.width || !r.height) return;
  const host = document.createElement('div');
  host.className = 'claim-burst';
  /* 박스가 아이콘이면 긴 변(112~176px 아이콘 → 그 크기), 대상 자체(행·패널)면 짧은 변(행 높이) 기준 ≤140 — 가로로 긴 행에서 220 짜리 후광이 되지 않게 [검토] */
  const bs = box && box !== target ? Math.max(56, Math.min(220, Math.max(r.width, r.height)))
                                   : Math.max(56, Math.min(140, Math.min(r.width, r.height)));
  host.style.left = (r.left + r.width/2).toFixed(1) + 'px';
  host.style.top  = (r.top + r.height/2).toFixed(1) + 'px';
  host.style.setProperty('--bs', bs.toFixed(0) + 'px');
  const COLS = ['#ffd24a','#fff3c4','#ff9f1c','#ffffff','#7fd8ff','#ff6b6b'];
  let h = '<i class="cb-halo"></i><i class="cb-halo h2"></i>';
  const nr = 12;
  for(let i=0;i<nr;i++){
    const a  = (i*360/nr + (Math.random()-.5)*8).toFixed(1);
    const l  = (1.4 + Math.random()*1.1).toFixed(2);
    const dl = (Math.random()*.06).toFixed(2);
    h += '<i class="cb-ray" style="--a:' + a + 'deg;--l:' + l + ';--dl:' + dl + 's"></i>';
  }
  const ns = 8;
  for(let i=0;i<ns;i++){
    const a  = (i*360/ns + 22 + (Math.random()-.5)*20).toFixed(1);
    const d  = (1.1 + Math.random()*1.0).toFixed(2);
    const sz = (10 + Math.random()*10).toFixed(0);
    const dl = (.04 + Math.random()*.1).toFixed(2);
    h += '<i class="cb-star" style="--a:' + a + 'deg;--d:' + d + ';--s:' + sz + 'px;--dl:' + dl + 's"></i>';
  }
  const n = 26;
  for(let i=0;i<n;i++){
    const a  = (i*360/n + (Math.random()-.5)*10).toFixed(1);
    const d  = (bs*(0.9 + Math.random()*1.3)).toFixed(0);
    const sz = (5 + Math.random()*7).toFixed(1);
    const du = (.75 + Math.random()*.55).toFixed(2);
    const dl = (.05 + Math.random()*.12).toFixed(2);
    h += '<i class="cb-sp' + (Math.random() < .5 ? ' strip' : '') + '" style="--a:' + a + 'deg;--d:' + d + 'px;--s:' + sz + 'px;--du:' + du + 's;--dl:' + dl + 's;--c:' + COLS[i % COLS.length] + '"></i>';
  }
  host.innerHTML = h;
  document.body.appendChild(host);
  setTimeout(()=>{ if(host.parentNode) host.remove(); }, 1500);
}
/* v220 [사용자 지시] "보상 이펙트 너무 촌스러움. 롤백할 것." — v219 의 한 벌(도장·색종이·코인 비행·마름모 한 바퀴)을 걷어내고
   v218 수준(대상 금빛 발광 + 터짐 링·조각 + 화면 플래시 → 모달)으로 되돌린다. 검토에서 고친 것(보이는 대상 선택·미션 화면 재그림·버튼 재활성)은 유지. */
function playClaimFx(target){
  return new Promise(resolve=>{
    const reduce = c9Reduced();
    if(reduce || !target){ resolve(); return; }
    try{ if(typeof SFX!=='undefined') SFX.play('reward'); }catch(e){}
    const el = claimFxTarget(target);
    const box = claimFxBox(el);                                  // v221: 빛나며 터지는 '박스'(보상 아이콘). 없으면 대상 자체를 약하게(--pop 1.06)
    el.classList.remove('claim-fx'); box.classList.remove('claim-box');
    void el.offsetWidth;
    box.style.setProperty('--pop', box === el ? '1.06' : '1.3');
    el.classList.add('claim-fx'); box.classList.add('claim-box');
    try{ spawnClaimBurst(el, box); }catch(e){}
    // 화면 전체 플래시
    const fl = document.createElement('div');
    fl.className = 'claim-flash';
    document.body.appendChild(fl);
    setTimeout(()=>{ if(fl.parentNode) fl.remove(); }, 620);
    setTimeout(()=>{ el.classList.remove('claim-fx'); box.classList.remove('claim-box'); box.style.removeProperty('--pop'); resolve(); }, 900);
  });
}

/* ── 보상 모달 빛 파티클 ──────────────────────────────────────────────────
   아이콘 중심에서 바깥으로 방사되는 입자. 각도를 균등 분할하되 지름·크기·
   지연을 조금씩 흩어 기계적으로 보이지 않게 한다. */
function rewardSparkHTML(n){
  n = n || 30;
  let out = '';
  for(let i=0;i<n;i++){
    // 각도는 균등 분할하되 절반 칸만큼 흩어 '줄 맞춘' 느낌을 없앤다.
    const step = 360/n;
    const a  = (i*step + (Math.random()-0.5)*step*0.9).toFixed(1);
    const d  = (70 + Math.random()*95).toFixed(0);       // v169: 방사 거리 46~80 → 70~165px
    const sz = (1.6 + Math.random()*3.2).toFixed(1);     // 입자 크기(px)
    const dl = (Math.random()*2.8).toFixed(2);           // 시작 지연(s)
    const du = (2.0 + Math.random()*2.2).toFixed(2);     // 주기(s)
    const dr = (Math.random()*36-18).toFixed(1);         // 진행 중 각도 이탈(deg) — 곡선 궤적
    out += '<span class="rwm-sp" style="--a:'+a+'deg;--d:'+d+'px;--s:'+sz+'px;'
         + '--dl:'+dl+'s;--du:'+du+'s;--dr:'+dr+'deg"></span>';
  }
  return out;
}

/* ── 공통: 보상 결과 모달 ─────────────────────────────────────────────── */
function openRewardModal(title, icon, rows, note){
  const old = document.getElementById('reward-modal'); if(old) old.remove();
  const m = document.createElement('div');
  m.id = 'reward-modal';
  m.innerHTML =
      '<div class="rwm-box">'
    +   '<div class="rwm-ico">'
    +     '<span class="rwm-glow"></span><span class="rwm-glow g2"></span><span class="rwm-glow g3"></span>'
    +     rewardSparkHTML(30)
    +     '<img src="'+icon+'" alt="">'
    +   '</div>'
    +   '<div class="rwm-t">'+title+'</div>'
    +   '<div class="rwm-rows">'
    +     (rows||[]).map(r=>'<div class="rwm-row"><span>'+r.label+'</span><b>'+r.value+'</b></div>').join('')
    +   '</div>'
    +   (note ? '<div class="rwm-note">'+note+'</div>' : '')
    +   '<button class="rwm-ok" onclick="closeRewardModal()">확인</button>'
    + '</div>';
  m.addEventListener('click', e=>{ if(e.target===m) closeRewardModal(); });
  document.body.appendChild(m);
}
function closeRewardModal(){
  const e = document.getElementById('reward-modal');
  if(!e) return;
  if(typeof closeModalFx==='function') closeModalFx(e); else e.remove();
}

/* ════════════════════════ v167: 미션 화면 ════════════════════════
   하단 탭을 늘리지 않고, 로비 미션 패널을 눌러 진입하는 전용 화면으로 만든다.
   상단 세그먼트 [일일][주간] — [시즌] 은 다음 마일스톤에서 활성화한다.
   ═══════════════════════════════════════════════════════════════ */
let _msTab = 'daily';
function openMission(tab){
  if(tab) _msTab = tab;
  renderMissionScreen();
}
function switchMissionTab(tab, btn){
  _msTab = tab;
  document.querySelectorAll('#s-mission .ms-seg button').forEach(b=>b.classList.remove('on'));
  if(btn) btn.classList.add('on');
  renderMissionScreen();
  const panel = document.getElementById('ms-body');
  if(panel && typeof playTabFx==='function') playTabFx(panel);
}

function renderMissionScreen(){
  const host = document.getElementById('ms-body');
  if(!host) return;
  const rs = document.getElementById('ms-reset');
  if(rs) rs.textContent = lbResetRemainText();
  document.querySelectorAll('#s-mission .ms-seg button').forEach(b=>{
    b.classList.toggle('on', b.dataset.msTab === _msTab);
  });
  const dDot = document.querySelector('#s-mission .ms-seg button[data-ms-tab="daily"] .ms-dot');
  if(dDot) dDot.hidden = !(lbDoneCount()>=4 && !lbDaily().claimed);
  const wDot = document.querySelector('#s-mission .ms-seg button[data-ms-tab="weekly"] .ms-dot');
  if(wDot) wDot.hidden = !weeklyCanClaim();
  // v217 시즌 탭 — 받을 수 있는 시즌 보상이 하나라도 있으면 점을 켠다(13-season.js)
  const sDot = document.querySelector('#s-mission .ms-seg button[data-ms-tab="season"] .ms-dot');
  if(sDot){ let n = 0; try{ n = (window.Season && Season.claimableCount) ? Season.claimableCount() : 0; }catch(e){ n = 0; } sDot.hidden = !(n > 0); }

  host.innerHTML = (_msTab === 'weekly') ? missionWeeklyHTML()
                 : (_msTab === 'season' && typeof missionSeasonHTML === 'function') ? missionSeasonHTML()   // v217
                 : missionDailyHTML();
}

function missionDailyHTML(){
  const d = lbDaily(), cnt = lbDoneCount();
  const ready = (cnt>=4 && !d.claimed);
  const rows = LB_MISSIONS.map((m,i)=>{
    const on = lbDone(i);
    const base = ['1루','2루','3루','홈'][i];
    return '<li class="ms-row'+(on?' on':'')+'">'
      +   '<span class="ms-bs">'+base+'</span>'
      +   '<span class="ms-tx"><strong>'+m.name+'</strong><small>'+m.desc+'</small></span>'
      +   '<span class="ms-st">'+(on?'달성':'진행 중')+'</span>'
      + '</li>';
  }).join('');
  return ''
    + '<div class="ms-head"><h4>일일 미션</h4><span>'+cnt+' / 4</span></div>'
    + '<div class="ms-bar"><i style="width:'+(cnt/4*100)+'%"></i></div>'
    + '<ul class="ms-list">'+rows+'</ul>'
    + '<div class="ms-reward'+(ready?' ready':'')+'">'
    +   '<img src="assets/icon-reward.png" alt="">'
    +   '<div><strong>홈인 보상</strong><small>P 500 + 대전권 1</small></div>'
    +   '<button class="ms-btn" '+(ready?'':'disabled')+' onclick="lobbyClaimDaily()">'
    +     (d.claimed ? '수령 완료' : (ready ? '보상 수령' : '4개 달성 필요')) + '</button>'
    + '</div>'
    + '<p class="ms-note">일일 미션은 매일 새벽 '+RESET_HOUR+'시에 초기화됩니다.</p>';
}

/* v215: 로비 아랫칸에서도 같은 UI 를 쓴다. id 가 겹치면 claimWeekly 의
   getElementById('ms-wk-btn') 가 엉뚱한 쪽을 집으므로 접두어를 받는다. */
function missionWeeklyHTML(pfx){
  pfx = pfx || 'ms';
  const w = lbWeekly();
  const done = weeklyProgress();
  const can  = weeklyCanClaim();
  const nx   = weeklyNextReward();
  const cells = WEEKLY_REWARDS.map((r,i)=>{
    const st = weeklyCellState(i);
    const body = (r.points?('<b>'+r.points.toLocaleString()+'</b><small>포인트</small>'):'')
               + (r.tickets?('<b>'+r.tickets+'</b><small>대전권</small>'):'');
    return '<div class="wk-cell '+st+(r.big?' big':'')+'" data-i="'+i+'">'
      +   '<span class="wk-lb">'+r.label+'</span>'
      +   '<span class="wk-rw">'+body+'</span>'
      +   (st==='done' ? '<span class="wk-stamp">완료</span>' : '')
      +   (st==='next' ? '<span class="wk-now">오늘</span>' : '')
      + '</div>';
  }).join('');
  return ''
    + '<div class="ms-head"><h4>주간 보상</h4><span>'+done+' / '+WEEKLY_DAYS+'</span></div>'
    + '<div class="wk-grid" id="'+pfx+'-wk-grid">'+cells+'</div>'
    + '<div class="ms-reward'+(can?' ready':'')+'">'
    +   '<img src="assets/icon-reward.png" alt="">'
    +   '<div><strong>'+(can?nx.label+' 보상':'오늘 수령 완료')+'</strong>'
    +     '<small>'+(can?weeklyRewardText(nx):lbResetRemainText())+'</small></div>'
    +   '<button class="ms-btn ad" id="'+pfx+'-wk-btn" '+(can?'':'disabled')+' onclick="claimWeekly()">'
    +     (can ? '▶ 광고 보고 받기' : '수령 완료') + '</button>'
    + '</div>';
}

// ════════════════════════════════ COLLECTION ════════════════════════════════
function addToCollection(cardId){
  if(typeof knownCardId==='function' && !knownCardId(cardId)) return;   // v113: 존재하지 않는 카드 id 는 지급하지 않는다
  const existing = G.collection.find(c=>c.cardId===cardId);
  if(existing) existing.count++;
  else G.collection.push({cardId,count:1});
  markSave();                       // v86
}

function openCol(){
  if($('col-total')) $('col-total').textContent=G.collection.length;   // v223: 칩이 없어도 화면 진입이 죽지 않게(대조에서 드러남)
  if($('col-max')) $('col-max').textContent = ALL_CARDS.filter(c=>c.type!=='userchar').length;   // v223: 상단 배경의 '수집 현황 n / 전체' 칩
  restoreColTab();      // v115: 마지막으로 보던 탭 복원(구단 탭 위에 칩 레일이 겹쳐 뜨던 문제)
}
// v119: 탭 내용 전환 시 등장 애니메이션을 다시 재생시킨다.
//  (기록실 박스스코어 탭에만 걸려 있던 tabPanel 을 도감·상점에도 적용)
function playTabFx(el){
  if(!el) return;
  try{ if(c9Reduced()) return; }catch(e){}
  el.style.animation='none';
  void el.offsetWidth;                      // 리플로우 강제 — 같은 애니메이션 재시작에 필요
  el.style.animation='tabPanel .28s cubic-bezier(.22,.9,.3,1) both';
}

// v115: 도감 탭 상태(G.colTab)를 한 곳에서 관리한다. all|pitcher|batter|teams|items
function colTabButtons(){ return [...document.querySelectorAll('#s-col .col-tabs .pt-btn')]; }
function colTabByKey(key){
  const idx = {all:0, pitcher:1, batter:2, teams:3, items:4}[key];
  const btns = colTabButtons();
  return (typeof idx==='number' && btns[idx]) ? btns[idx] : btns[0];
}
function restoreColTab(){
  const key = G.colTab || 'all';
  const btn = colTabByKey(key);
  if(key==='teams')      showColTeamsTab(btn);
  else if(key==='items') showColItems(btn);
  else                   filterCol(key, btn);
}

// ════════════ v2.4: 훈련·콜업 시스템 ════════════

// 카드 상세 모달 — 도감에서 카드 클릭 시
// v131: opts.overTeam — 구단 상세에서 소속 선수를 눌러 들어온 경우.
//   구단 모달을 닫지 않고 그 위에 겹쳐 띄운다. 닫으면 자연히 구단 상세로 돌아간다.
//   (v130 까지는 구단 모달을 먼저 닫아서, 카드 상세를 닫으면 구단 리스트까지 튕겨 나갔다)
function openCardDetail(cardId, opts){
  const c = findCard(cardId);
  if(!c) return;
  const overTeam = !!(opts && opts.overTeam) && !!document.getElementById('team-info-modal');
  // 카드 상세 → 구단 소개 → 소속 선수 로 파고들면 카드 상세가 두 겹으로 쌓여
  // 뒤에 잔여 DOM 이 남았다. 열기 전에 기존 것을 정리해 항상 한 겹만 유지한다.
  document.querySelectorAll('#card-detail-modal').forEach(el=>el.remove());
  const isUC = c.type==='userchar';

  // 다음 콜업까지의 진행 (유저캐 전용)
  let progressHtml = '';
  if(isUC){
    const [lo, hi] = TIER_RANGE[c.tier];
    const remaining = (hi - c.def) + (hi - c.atk) + (hi - c.spd);
    const totalRange = (hi - lo + 1) * 3;
    const filled = totalRange - remaining;
    const pct = Math.max(0, Math.min(100, filled / totalRange * 100));
    const next = nextTier(c.tier) || '(최고 등급)';
    const canCallup = (c.def >= hi && c.atk >= hi && c.spd >= hi) && nextTier(c.tier);
    progressHtml = `
      <div style="margin-top:14px;background:rgba(0,0,0,.4);padding:10px 14px;border-radius:8px">
        <div style="font-size:.78em;color:#9ab;margin-bottom:4px">콜업까지 (다음: ${next})</div>
        <div style="background:#1a1f2e;height:10px;border-radius:5px;overflow:hidden">
          <div style="height:100%;width:${pct.toFixed(1)}%;background:linear-gradient(90deg,#ffd700,#ff8800);transition:width 250ms"></div>
        </div>
        <div style="font-size:.72em;color:#ffd700;margin-top:4px;font-family:monospace">현재 ${c.def}/${c.atk}/${c.spd} · 상한 ${hi}/${hi}/${hi}</div>
        ${canCallup ? '<div style="margin-top:8px;color:#22c55e;font-weight:900">⚡ 콜업 가능!</div>' : ''}
      </div>`;
  }

  // v91: 일반 카드 콜업 진행도 / 한도 안내
  if(!isUC){
    const ent    = colEntry(c.id);
    const base   = ALL_CARDS.find(x=>x.id===c.id);
    const locked = callupLocked(c.id);
    const remain = callupRemaining(c.id);
    const need   = CALLUP_GAUGE[c.tier] || 0;
    const have   = (ent && ent.exp) || 0;
    const pct    = need ? Math.max(0, Math.min(100, have/need*100)) : 0;
    const capT   = base ? TIERS[callupCapRank(base.tier)] : c.tier;
    const box    = 'margin-top:14px;background:rgba(0,0,0,.4);padding:10px 14px;border-radius:8px';
    if(locked){
      progressHtml = '<div style="'+box+'">'
        + '<div style="font-size:.78em;color:#9ab">훈련</div>'
        + '<div style="font-size:.8em;color:#ffb4b4;margin-top:6px;line-height:1.5"><b>'
        + CALLUP_LOCK_TIER + '</b> 등급은 이번 버전에서 훈련·콜업할 수 없습니다.<br>'
        + '<span style="color:#9ab">차후 업데이트에서 해금됩니다.</span></div></div>';
    } else {
      const e = cardState(c.id) || {st:{},ex:{}};
      const [lo,hi] = TIER_RANGE[c.tier] || [20,29];
      const keys = cardStatKeys(c);
      const LBL = {def:'방어력', atk:'공격력', spd:'주력'};
      const bars = keys.map(k=>{
        const v = (e.st && typeof e.st[k]==='number') ? e.st[k] : (c[k]||lo);
        const pc = Math.max(0, Math.min(100, (v-lo)/Math.max(1,hi-lo)*100));
        return '<div style="margin-top:6px">'
          + '<div style="display:flex;justify-content:space-between;font-size:.72em;color:#9ab">'
          + '<span>'+LBL[k]+'</span><span style="color:#ffd700;font-family:monospace">'+v+' / '+hi+'</span></div>'
          + '<div style="background:#1a1f2e;height:8px;border-radius:4px;overflow:hidden;margin-top:2px">'
          + '<div style="height:100%;width:'+pc.toFixed(1)+'%;background:linear-gradient(90deg,#38a7ff,#7be0ff)"></div></div></div>';
      }).join('');
      const capped = cardStatCapped(c.id);
      const capT = base ? TIERS[callupCapRank(base.tier)] : c.tier;
      progressHtml = '<div style="'+box+'">'
        + '<div style="font-size:.78em;color:#9ab">훈련 진행 <span style="color:#7be0ff">'+c.tier+'</span> 구간</div>'
        + bars
        + (remain <= 0
            ? '<div style="font-size:.74em;color:#ffd700;margin-top:8px">콜업 한도 도달 (최대 '+capT+')</div>'
            : (capped
                ? '<div style="margin-top:8px;color:#22c55e;font-weight:900;font-size:.8em">⚡ 콜업 가능! (다음: '+nextTier(c.tier)+')</div>'
                : '<div style="font-size:.72em;color:#9ab;margin-top:8px">모든 능력치가 상한에 닿으면 콜업됩니다</div>'))
        + '<div style="font-size:.7em;color:#7d8ca5;margin-top:5px">기본 '+(base?base.tier:'-')+' · 최대 '+capT+' (남은 콜업 '+remain+'회)</div>'
        + '</div>';
    }
  }

  // v110: 카드 상세에 통산 성적을 붙인다(도감·덱 어디서 열든 동일).
  let careerHtml = '';
  try{ careerHtml = isUC ? playerCareerHTML('uc') : playerCareerHTML(c.id); }catch(e){}
  progressHtml = progressHtml + careerHtml;

  /* v218 [사용자 지시] "도감에서 카드를 클릭했을 때 나오는 상세팝업의 디자인을 이번에 적용한 선수카드UI를 넣어 고도화"
     — 모노스페이스 텍스트 상자 대신 **실제 스킨 카드**(cardHTML, 150px)를 머리에 두고, 등급·이름·포지션·보유 수·능력치를 옆(좁으면 아래)에.
     구단 칩(.cd-team)·소개문(.cd-bio)·구종·훈련 진행·통산 성적·버튼은 기능 그대로(30-v218.css ⑤). */
  const owned = isUC ? 0 : (((typeof colEntry==='function') && colEntry(c.id)) || {}).count || 0;
  const bigCard = cardHTML(c, owned, {}).replace('class="card ', 'class="card large cdm-card ');
  const statRows = c.type==='pitcher' ? [['방어력', c.def]]
                 : isUC ? [['방어력', c.def], ['공격력', c.atk], ['주력', c.spd]]
                 : [['공격력', c.atk], ['주력', c.spd]];
  const statHtml = statRows.map(([l,v])=>'<div class="cdm-stat"><span>'+l+'</span><b>'+v+'</b></div>').join('');
  let pitchHtml = '';
  if(c.type==='pitcher'){
    ensureRepertoire(c);
    pitchHtml = '<div class="cdm-sec"><div class="cdm-h">⚾ 구종 레퍼토리</div>'
      + c.pitches.map(p=>'<div class="cdm-pitch"><span>'+(p.ace?'⭐ ':'')+p.type+'<small>'+p.arch+'</small></span><b class="pm pm-'+p.mastery+'">'+p.mastery+'</b></div>').join('')
      + '</div>';
  }
  const trainBtn = isUC
    ? '<button type="button" class="cdm-train uc" onclick="openTrainingForUC()">⚡ 훈련</button>'
    : ((callupLocked(c.id) || callupRemaining(c.id) <= 0)
        ? '<button type="button" class="cdm-train" disabled>⛔ 훈련 불가</button>'
        : '<button type="button" class="cdm-train" onclick="openTrainingFor(' + "'" + c.id + "'" + ')">⚡ 훈련</button>');
  const modal = document.createElement('div');
  modal.id = 'card-detail-modal';
  modal.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,.85);z-index:'
    + (overTeam ? '9300' : '9000')            // 구단 모달(9200) 위로 올린다
    + ';display:flex;align-items:center;justify-content:center;padding:20px';
  if(overTeam) modal.classList.add('cd-over-team');
  modal.innerHTML = '<div class="cdm-box" data-cskin="'+tierAssetKey(c.tier)+'" style="'+cardBodyStyle(c.tier)+'">'
    + '<div class="cdm-hero">' + bigCard
    +   '<div class="cdm-id">'
    +     '<div class="cdm-tier" style="'+tierTextStyle(c.tier)+'">'+c.tier+(isUC?' <small>· 유저 캐릭터</small>':'')+'</div>'
    +     '<div class="cdm-name">'+c.name+'</div>'
    +     '<div class="cdm-pos">'+(isUC?'유저캐릭터':(c.type==='pitcher'?'투수':c.pos))+(owned>1?' · 보유 '+owned+'장':'')+'</div>'
    +     '<div class="cdm-stats">'+statHtml+'</div>'
    +   '</div>'
    + '</div>'
    + (c.team ? '<button type="button" class="cd-team" onclick="'+(overTeam?'closeCardDetail()':("openTeamInfo('"+c.team+"')"))+'" style="--tc:'+teamColor(c.team)+';--tct:'+teamTextColor(c.team)+'"><span class="cd-team-bar"></span><span class="cd-team-n">'+teamName(c.team)+'</span><span class="cd-team-go">'+(overTeam?'‹ 구단으로':'구단 소개 ›')+'</span></button>' : '')
    + (c.bio ? '<div class="cd-bio" style="border-left-color:'+teamColor(c.team)+'">'+c.bio+'</div>' : '')
    + pitchHtml
    + progressHtml
    + '<div class="cdm-actions">' + trainBtn + '<button type="button" class="cdm-close" onclick="closeCardDetail()">닫기</button></div>'
    + '</div>';
  /* v223 [사용자 지시] "카드 상세보기 상태에서 카드 밖 아무곳을 클릭하면 카드 상세보기 상태를 닫을 것." —
     카드 그림(.cdm-card)과 조작 요소(버튼·onclick)를 뺀 어디든(어두운 바깥·설명 글·능력치 칸) 누르면 닫는다.
     글자를 끌어 선택한 직후의 클릭은 닫지 않는다. */
  const openedAt = (window.performance && performance.now) ? performance.now() : Date.now();
  modal.addEventListener('click', e=>{
    const t = e.target;
    if(!t || !t.closest) return;
    /* 열린 직후 300ms 의 클릭은 무시 — 카드를 두 번 연달아 누르면 둘째 클릭이 방금 뜬 팝업의 '카드 밖'에 떨어져 열리자마자 닫혔다 [검토] */
    if(((window.performance && performance.now) ? performance.now() : Date.now()) - openedAt < 300) return;
    if(t.closest('.cdm-card')) return;
    const ctl = t.closest('button, a, input, select, textarea, [onclick]');
    if(ctl && ctl !== modal && modal.contains(ctl)) return;   // 팝업 **안**의 조작 요소만 — 바깥 조상(body 등)의 onclick 은 세지 않는다
    try{ const sel = window.getSelection && window.getSelection(); if(sel && String(sel).length > 0) return; }catch(_e){}
    closeCardDetail();
  });
  document.body.appendChild(modal);
}


// ════════════ v132: 설정 ════════════
//  사운드를 넣으면 끌 수단이 반드시 있어야 한다. 게임에 설정 화면 자체가 없었다.
//  로비 아바타 옆 톱니로 진입한다.
// v167: 설정은 프로필 메뉴의 한 탭으로 이관됐다. 기존 진입점·호출부 호환을 위해 래퍼로 남긴다.
function openSettings(){ openProfile('settings'); }
function openSettingsLegacy(){
  closeSettings();
  const s = (G.player.settings = G.player.settings || {});
  if(typeof s.sound  !== 'boolean') s.sound  = true;
  if(typeof s.haptic !== 'boolean') s.haptic = true;
  const row = (id,label,desc,on,disabled,note)=>
      '<div class="st-row'+(disabled?' off':'')+'">'
    +   '<div class="st-t"><div class="st-n">'+label+'</div><div class="st-d">'+desc+'</div></div>'
    +   (disabled ? '<span class="st-na">'+(note||'미지원')+'</span>'
                  : '<button type="button" class="st-sw'+(on?' on':'')+'" id="'+id+'" onclick="toggleSetting(\''+id+'\')"><span></span></button>')
    + '</div>';
  const m=document.createElement('div');
  m.id='settings-modal';
  m.style.cssText='position:fixed;inset:0;background:rgba(0,0,0,.88);z-index:9200;display:flex;align-items:center;justify-content:center;padding:18px';
  m.innerHTML =
      '<div class="st-box">'
    +   '<div class="st-hd">설정</div>'
    +   '<div class="st-sec">소리</div>'
    +   row('set-bgm','배경음악','상황별 9곡 (오프닝·타이틀·로비·뽑기·경기 전·경기·승/무/패)',
        (typeof BGM!=='undefined'?BGM.isOn():false),!SFX.supported(),'브라우저 미지원')
  +   row('set-sound','효과음','타격·환호·버튼 소리',s.sound,!SFX.supported(),'브라우저 미지원')
    +   row('set-haptic','진동','타격·결과 시 짧은 진동',s.haptic,!SFX.hapticSupported(),'기기 미지원')
    +   '<div class="st-sec">데이터</div>'
    +   '<div class="st-row"><div class="st-t"><div class="st-n">저장 데이터 초기화</div>'
    +     '<div class="st-d">카드·덱·기록·포인트가 모두 사라집니다</div></div>'
    +     '<button type="button" class="st-danger" onclick="confirmResetSave()">초기화</button></div>'
    +   '<div class="st-sec">정보</div>'
    +   '<div class="st-info"><span>빌드</span><b>'+((document.getElementById('build-ver')||{}).textContent||'-')+'</b></div>'
    +   '<div class="st-info"><span>보유 카드</span><b>'+(G.collection?G.collection.length:0)+' / '+ALL_CARDS.filter(c=>c.type!=='userchar').length+'종</b></div>'
    +   '<div class="st-info"><span>통산 전적</span><b>'+(G.player.wins||0)+'승 '+(G.player.losses||0)+'패</b></div>'
    +   '<button class="st-close" onclick="closeSettings()">닫기</button>'
    + '</div>';
  m.addEventListener('click', e=>{ if(e.target===m) closeSettings(); });
  document.body.appendChild(m);
}
function closeSettings(){ const e=document.getElementById('settings-modal'); if(e) closeModalFx(e); }
function toggleSetting(id){
  const btn=document.getElementById(id); if(!btn) return;
  const on=!btn.classList.contains('on');
  btn.classList.toggle('on', on);
  btn.setAttribute('aria-checked', on ? 'true' : 'false');
  // v258 [사용자 지시] 켬/끔 애니메이션 — 손잡이가 탄력 있게 미끄러지고 켤 때는 빛이 번진다(57-v258-motion.css). 연출 효과 설정과 무관하게 돈다.
  btn.classList.remove('st-flip-on', 'st-flip-off'); void btn.offsetWidth; btn.classList.add(on ? 'st-flip-on' : 'st-flip-off');
  clearTimeout(btn._flipT); btn._flipT = setTimeout(()=>btn.classList.remove('st-flip-on', 'st-flip-off'), 700);
  if(id==='set-motion' && typeof C9Motion!=='undefined') C9Motion.set(on);
  if(id==='set-bgm'){ try{ SFX.unlock(); BGM.setOn(on); }catch(e){} }
  if(id==='set-sound')  SFX.setSound(on);
  if(id==='set-haptic') SFX.setHaptic(on);
  try{ saveGame(); }catch(e){}
}
function confirmResetSave(){
  gameConfirm('저장 데이터 초기화',
    '보유 카드·덱·경기 기록·포인트가 모두 사라집니다.\n이 작업은 되돌릴 수 없습니다.',
    ()=>{ try{ resetSave(); }catch(e){ try{ localStorage.clear(); location.reload(); }catch(e2){} } },
    '초기화');
}

/* ════════════════════════ v167: 프로필 메뉴 ════════════════════════
   로비 아바타를 누르면 열린다. 탭 4종.
     프로필  — 닉네임·전적·프로필 이미지 선택
     칭호    — 보유 칭호 목록 / 장착 (로비 티어 캡슐을 대체하고 대진 화면에도 표시)
     설정    — 기존 openSettings() 내용을 그대로 이관
     마스터  — 개발/QA 패널(MASTER_USER.enabled 일 때만 탭이 보인다)
   기존 톱니(⚙) 버튼은 이 메뉴의 '설정' 탭을 직접 연다.
   ═════════════════════════════════════════════════════════════════ */
let _pfTab = 'profile';
function openProfile(tab){
  closeProfile();
  _pfTab = tab || 'profile';
  const m = document.createElement('div');
  m.id = 'profile-modal';
  m.innerHTML = '<div class="pf-box">'
    + '<div class="pf-hd"><b>내 프로필</b><span class="pf-x" onclick="closeProfile()">✕</span></div>'
    + '<div class="pf-seg" id="pf-seg"></div>'
    + '<div class="pf-body" id="pf-body"></div>'
    + '</div>';
  m.addEventListener('click', e=>{ if(e.target===m) closeProfile(); });
  document.body.appendChild(m);
  renderProfileModal();
}
function closeProfile(){
  const e=document.getElementById('profile-modal');
  if(!e) return;
  if(typeof closeModalFx==='function') closeModalFx(e); else e.remove();
}
function switchProfileTab(tab){ _pfTab = tab; renderProfileModal(); }

function renderProfileModal(){
  const seg = document.getElementById('pf-seg');
  const body = document.getElementById('pf-body');
  if(!seg || !body) return;
  const tabs = [['profile','프로필'],['title','칭호'],['settings','설정']];
  if(typeof MASTER_USER!=='undefined' && MASTER_USER.enabled) tabs.push(['master','마스터']);
  seg.innerHTML = tabs.map(([k,n])=>
    '<button class="'+(_pfTab===k?'on':'')+'" onclick="switchProfileTab(\''+k+'\')">'+n+'</button>').join('');
  if(_pfTab==='title')         body.innerHTML = profileTitleHTML();
  else if(_pfTab==='settings') body.innerHTML = profileSettingsHTML();
  else if(_pfTab==='master')   body.innerHTML = profileMasterHTML();
  else                         body.innerHTML = profileMainHTML();
  if(_pfTab==='master'){ try{ renderUserMasterInto(document.getElementById('pf-master-host')); }catch(e){} }
  if(typeof playTabFx==='function') playTabFx(body);
}

function avatarNodeHTML(id, cls){
  const a = avatarById(id);
  const ini = ((G.player.name||'U').trim().charAt(0)||'9').toUpperCase();
  return a.src ? '<span class="'+cls+'"><img src="'+a.src+'" alt=""></span>'
               : '<span class="'+cls+'">'+ini+'</span>';
}

function profileMainHTML(){
  const g = G.player;
  const t = titleById(g.title);
  const total = (g.wins|0)+(g.losses|0);
  const rate  = total ? Math.round((g.wins|0)/total*100) : 0;
  const avs = AVATARS.map(a=>
    '<button class="pf-av'+(g.avatar===a.id?' on':'')+'" onclick="setAvatar(\''+a.id+'\')" title="'+a.name+'">'
    + (a.src ? '<img src="'+a.src+'" alt="'+a.name+'">'
             : '<span>'+((g.name||'U').trim().charAt(0)||'9').toUpperCase()+'</span>')
    + '</button>').join('');
  return ''
    + '<div class="pf-card">'
    +   avatarNodeHTML(g.avatar,'pf-big')
    +   '<div class="pf-meta">'
    +     '<div class="pf-nm">'+(g.name||'유저')+'</div>'
    +     '<div class="pf-badges">'
    +       '<span class="pf-title" style="--tc:'+t.color+'">'+t.name+'</span>'
    +       '<span class="pf-tier"><img src="'+tierIcon(g.tier)+'" alt="">'+g.tier+'</span>'
    +     '</div>'
    +   '</div>'
    + '</div>'
    + '<div class="pf-stats">'
    +   '<div><small>전적</small><b>'+(g.wins|0)+'승 '+(g.losses|0)+'패</b></div>'
    +   '<div><small>승률</small><b>'+rate+'%</b></div>'
    +   '<div><small>승점</small><b>'+(g.points2|0)+'</b></div>'
    +   '<div><small>보유 카드</small><b>'+((G.collection||[]).length)+'종</b></div>'
    + '</div>'
    + '<div class="pf-sec">프로필 이미지</div>'
    + '<div class="pf-avs">'+avs+'</div>'
    + '<p class="pf-note">이미지 에셋이 없는 항목은 닉네임 이니셜로 표시됩니다.</p>';
}

function setAvatar(id){
  G.player.avatar = id;
  try{ saveGame(); }catch(e){}
  renderProfileModal();
  if(typeof LB!=='undefined' && LB.render) LB.render();
}

function profileTitleHTML(){
  const cur = G.player.title || 'none';
  const owned = ownedTitles().map(t=>t.id);
  const rows = TITLES.map(t=>{
    const has = owned.indexOf(t.id) >= 0;
    return '<button class="pf-trow'+(cur===t.id?' on':'')+(has?'':' lock')+'" '
      + (has ? 'onclick="setTitle(\''+t.id+'\')"' : 'disabled')+'>'
      + '<span class="pf-tn" style="--tc:'+t.color+'">'+t.name+'</span>'
      + '<span class="pf-td">'+t.desc+'</span>'
      + '<span class="pf-tk">'+(cur===t.id?'장착 중':(has?'장착':'미획득'))+'</span></button>';
  }).join('');
  return '<p class="pf-lead">장착한 칭호는 로비의 티어 표시를 대체하고, 대전 대치 화면에서 닉네임 옆에 함께 표시됩니다.</p>'
    + '<div class="pf-titles">'+rows+'</div>';
}
function setTitle(id){
  const t = titleById(id);
  if(!ownedTitles().some(x=>x.id===id)) return;
  G.player.title = id;
  try{ saveGame(); }catch(e){}
  renderProfileModal();
  if(typeof LB!=='undefined' && LB.render) LB.render();
  gameToast('칭호 변경', id==='none' ? '칭호를 표시하지 않습니다.' : '「'+t.name+'」 칭호를 장착했습니다.', t.color);
}

/* v267: 설정 → 화면 → 선수 그림. 새 도트(src/05-v267b-dots.js) 와 v266 그림을 새로고침 없이 바꾼다 — 경기 중에 바꿔도 다음 장면부터 그대로 이어진다.
   고른 값은 이 기기에만 남는다(localStorage 'c9_dots' · 저장 파일은 바뀌지 않는다). */
function dotStyleRowHTML(){
  const one = (v,label)=>'<button type="button" class="'+(DOT9.wanted===v?'on':'')+'" role="radio" aria-checked="'+(DOT9.wanted===v?'true':'false')+'" data-dots="'+(v?1:0)+'" style="border-radius:9px;min-width:66px;padding:9px 6px" onclick="setDotStyle('+v+')">'+label+'</button>';
  return '<div class="st-row"><div class="st-t"><div class="st-n">선수 그림</div><div class="st-d">경기와 미니게임에 나오는 선수의 그림체</div></div>'
    + '<div class="pf-seg" id="set-dots" role="radiogroup" aria-label="선수 그림" style="padding:0;flex:0 0 auto;flex-wrap:nowrap">'+one(true,'새 도트')+one(false,'이전 그림')+'</div></div>';
}
function setDotStyle(v){
  const mark = ()=>document.querySelectorAll('#set-dots button').forEach(b=>{ const on=(b.dataset.dots==='1')===DOT9.wanted; b.classList.toggle('on',on); b.setAttribute('aria-checked',on?'true':'false'); });
  DOT9.use(v).then(ok=>{
    if(v && !ok && DOT9.wanted) gameToast('선수 그림', '새 도트 자료를 받지 못해 이전 그림으로 보여 드립니다.\n연결을 확인하고 다시 골라 주세요.', '#ffb350');
  });
  mark();
}

function profileSettingsHTML(){
  const s = (G.player.settings = G.player.settings || {});
  if(typeof s.sound  !== 'boolean') s.sound  = true;
  if(typeof s.haptic !== 'boolean') s.haptic = true;
  const row = (id,label,desc,on,disabled,note)=>
      '<div class="st-row'+(disabled?' off':'')+'">'
    +   '<div class="st-t"><div class="st-n">'+label+'</div><div class="st-d">'+desc+'</div></div>'
    +   (disabled ? '<span class="st-na">'+(note||'미지원')+'</span>'
                  : '<button type="button" class="st-sw'+(on?' on':'')+'" id="'+id+'" role="switch" aria-checked="'+(on?'true':'false')+'" aria-label="'+label+'" onclick="toggleSetting(\''+id+'\')"><span></span></button>')
    + '</div>';
  return ''
    + '<div class="st-sec">메인 캐릭터</div>'+Hero9.options()

    + '<div class="st-sec">소리</div>'
    + row('set-bgm','배경음악','상황별 9곡 (오프닝·타이틀·로비·뽑기·경기 전·경기·승/무/패)',
        (typeof BGM!=='undefined'?BGM.isOn():false), !SFX.supported(), '브라우저 미지원')
    + row('set-sound','효과음','타격·환호·버튼 소리', s.sound, !SFX.supported(), '브라우저 미지원')
    + row('set-haptic','진동','타격·결과 시 짧은 진동', s.haptic, !SFX.hapticSupported(), '기기 미지원')
    + '<div class="st-sec">화면</div>'
    // v258 [사용자 지시] 연출 효과 켬/끔 — 기기 '동작 줄이기' 대신 이 스위치가 정한다(src/00-motion.js). 문구는 사용자 확인(12/18)
    + row('set-motion','연출 효과','콘페티·승패 연출·캐릭터 움직임', (typeof C9Motion!=='undefined' ? C9Motion.on() : true), false)
    + dotStyleRowHTML()   // v267
    + '<div class="st-row st-col"><div class="st-t"><div class="st-n">메인 비주얼</div>'
    +   '<div class="st-d">홈 화면 키비주얼 '+Object.keys(KV_SETS).length+'종 — 고르면 바로 바뀝니다</div></div>'
    +   '<div class="st-kv" data-set="kv" role="radiogroup" aria-label="메인 비주얼">'
    +     Object.keys(KV_SETS).map(k=>kvOptionHTML(k)).join('')
    +   '</div></div>'
    + window.C9Themes.settingsHTML()
    + '<div class="st-sec">데이터</div>'
    + '<div class="st-row"><div class="st-t"><div class="st-n">저장 데이터 초기화</div>'
    +   '<div class="st-d">카드·덱·기록·포인트가 모두 사라집니다</div></div>'
    +   '<button type="button" class="st-danger" onclick="confirmResetSave()">초기화</button></div>'
    + '<div class="st-sec">정보</div>'
    + '<div class="st-info"><span>빌드</span><b>'+((document.getElementById('build-ver')||{}).textContent||'-')+'</b></div>'
    + '<div class="st-info"><span>보유 카드</span><b>'+(G.collection?G.collection.length:0)+' / '+ALL_CARDS.filter(c=>c.type!=='userchar').length+'종</b></div>'
    + '<div class="st-info"><span>통산 전적</span><b>'+(G.player.wins||0)+'승 '+(G.player.losses||0)+'패</b></div>';
}

function profileMasterHTML(){
  return '<div id="pf-master-host"></div>';
}

// ════════════ v114: 랭크 티어 상세 ════════════
//  기록실 엠블럼을 누르면 열린다. 현재 티어의 혜택·승점·승급/강등 경계를 한 화면에 보여준다.
function openTierInfo(){
  closeTierInfo();
  const cur = G.player.tier || '아이언';
  const p   = G.player.points2 || 0;
  const i   = TIER_TABLE.findIndex(t=>t.name===cur);
  const t   = TIER_TABLE[Math.max(0,i)];
  const next= TIER_TABLE[i+1] || null;
  const prev= TIER_TABLE[i-1] || null;
  const span= (t.hi==null) ? 0 : (t.hi - t.lo);
  const pct = span ? Math.max(0, Math.min(100, (p - t.lo)/span*100)) : 100;
  /* v239: 등락폭 · 강등선 · 챌린저 자격은 src/01-rank.js 의 표에서 읽는다. */
  const isChal = cur===RANK_CHALLENGER;
  const band   = rankBand(p);                                  // 등락폭은 '실제 승점 구간' 기준이다
  const dLine  = rankDemoteLine(cur);                          // 이 점수 미만이면 강등(아이언 · 챌린저는 없음)
  const toUp   = (next && !isChal) ? Math.max(0, t.hi - p) : 0;
  const toDown = (dLine==null) ? null : Math.max(0, p - dLine);          // 0 이면 다음 패배에 강등
  const guard  = (dLine!=null && p < t.lo);                    // 진입점 아래 = 보호 구간
  const nextIsChal = !!next && next.name===RANK_CHALLENGER;
  const rs = rankState();
  const fmtN = n=>Number(n).toLocaleString();
  const rows = TIER_TABLE.map(x=>{
    const on = x.name===cur;
    const range = (x.hi==null) ? (fmtN(x.lo)+'+ · 자격') : (fmtN(x.lo)+'–'+fmtN(x.hi-1));
    return '<div class="tl-row'+(on?' on':'')+'">'
      + '<img class="tl-ic" src="'+x.icon+'" alt="">'
      + '<span class="tl-n">'+x.name+'</span>'
      + '<span class="tl-r">'+range+'</span>'
      + '<span class="tl-b">보상 ×'+x.bonus.toFixed(2)+'</span></div>';
  }).join('');
  const m=document.createElement('div');
  m.id='tier-info-modal';
  m.style.cssText='position:fixed;inset:0;background:rgba(0,0,0,.88);z-index:9200;display:flex;align-items:center;justify-content:center;padding:18px';
  m.innerHTML = '<div class="ti2-box">'
    + '<div class="ti2-hd"><img class="ti2-ic" src="'+t.icon+'" alt="">'
    +   '<div><div class="ti2-n '+t.cls+'">'+t.name+'</div>'
    +   '<div class="ti2-s">랭크 '+(i+1)+' / '+TIER_TABLE.length+'</div></div></div>'
    + '<div class="ti2-sec">현재 티어 혜택</div>'
    + '<div class="ti2-eff"><span>경기 보상 포인트</span><strong>×'+t.bonus.toFixed(2)+'</strong></div>'
    + '<div class="ti2-eff"><span>승리 시 획득</span><strong>'+applyTierBonus(250,t.name).toLocaleString()+'P</strong></div>'
    + '<div class="ti2-eff"><span>무승부 / 패배</span><strong>'+applyTierBonus(100,t.name)+'P / '+applyTierBonus(50,t.name)+'P</strong></div>'
    + '<div class="ti2-sec">내 승점</div>'
    + '<div class="ti2-pts"><b>'+fmtN(p)+'</b><span>승점 (승 +'+band.win+' · 무 '+band.draw+' · 패 −'+band.loss+')</span></div>'
    + '<div class="ti2-bar"><div class="ti2-fill" style="width:'+pct.toFixed(1)+'%"></div></div>'
    + '<div class="ti2-mark"><span>'+fmtN(t.lo)+'</span><span>'+(t.hi==null?'MAX':fmtN(t.hi))+'</span></div>'
    + (isChal
        ? '<div class="ti2-up">최고 티어입니다. 자격은 매일 오전 '+RANK_CHAL.refreshHour+'시에 다시 심사합니다.</div>'
        : nextIsChal
          ? '<div class="ti2-up">다음 <span class="'+next.cls+'">'+next.name+'</span> — 승점 '+fmtN(RANK_CHAL.minPoints)+' 이상'
            + (toUp>0 ? ' (앞으로 <b>'+fmtN(toUp)+'</b>)' : ' <b>충족</b>')
            + ' · 시즌 '+RANK_CHAL.minGames+'경기 (<b>'+Math.min(rs.seasonGames,RANK_CHAL.minGames)+'</b>/'+RANK_CHAL.minGames+')'
            + ' · 최근 '+RANK_CHAL.activeDays+'일 안 경기 · 정원 안 순위. 매일 오전 '+RANK_CHAL.refreshHour+'시 심사</div>'
          : '<div class="ti2-up">승급까지 <b>'+fmtN(toUp)+'</b> 승점 — 다음 <span class="'+next.cls+'">'+next.name+'</span> (승리 '+Math.ceil(toUp/band.win)+'회)</div>')
    + (toDown!=null
        ? '<div class="ti2-dn">'+(guard ? '보호 구간 — ' : '')+'강등선 <b>'+fmtN(dLine)+'</b> 미만이면 강등 · 여유 <b>'+fmtN(toDown)+'</b> 승점'
          + (guard ? ' · 재승급은 '+fmtN(t.lo)+'점부터' : '')+'</div>'
        : '')
    + '<div class="ti2-sec">티어 표</div><div class="tl-list">'+rows+'</div>'
    + '<div class="ti2-note">다음 티어 진입점에 닿으면 바로 승급합니다(승급전 없음). 진입점보다 '+RANK_DEMOTE_BUFFER+'점 낮은 점수까지는 티어를 유지하고, 그 아래로 내려가면 강등됩니다. '
    +   '등락폭은 경기를 시작할 때의 승점 구간으로 정해집니다. 시즌은 분기마다 바뀌며 새 시즌은 종료 승점의 '+RANK_SEASON_KEEP_PCT+'%로 시작합니다.</div>'
    + '<button class="ti-close" onclick="closeTierInfo()">닫기</button></div>';
  m.addEventListener('click', e=>{ if(e.target===m) closeTierInfo(); });
  document.body.appendChild(m);
}
function closeTierInfo(){ closeModalFx(document.getElementById('tier-info-modal')); }

// ════════════ v112: 구단 소개 모달 ════════════
//  카드 상세의 구단 칩을 누르면 열린다. 카드 상세 위에 겹쳐 뜨므로 z-index 를 한 단계 올린다.
function openTeamInfo(teamId){
  const t = teamById(teamId); if(!t) return;
  closeTeamInfo();
  const roster = ALL_CARDS.filter(c=>c.team===teamId);
  const ownedIds = new Set(G.collection.map(e=>e.cardId));
  const own = roster.filter(c=>ownedIds.has(c.id)).length;
  const hasAd = (G.player.adCards||[]).includes(teamId);
  const adOn  = G.player.adActive===teamId;
  const eff = (b,n)=>`<div class="ti-eff"><span class="ti-eff-n">${n}세트</span><span class="ti-eff-t">${b.text}</span></div>`;
  // v114: 소속 선수 보유 현황 — 등급 높은 순, 미보유는 흐리게 + 이름만
  const TORDER = ['육성선수','선출','사회인리거','동네야구','캐치볼러'];
  const sorted = roster.slice().sort((a,b)=>{
    const d = tierRank(b.tier)-tierRank(a.tier); if(d) return d;
    if(a.type!==b.type) return a.type==='pitcher'?-1:1;
    return String(a.name).localeCompare(String(b.name),'ko');
  });
  const rosterHTML = sorted.map(c=>{
    const has = ownedIds.has(c.id);
    const stat = c.type==='pitcher' ? ('방 '+c.def) : ('공 '+c.atk+' · 주 '+c.spd);
    return '<button type="button" class="tr-card'+(has?'':' off')+'"'
      + (has?(' onclick="openCardDetail(\''+c.id+'\',{overTeam:true})"'):' disabled')
      + '><span class="tr-t" style="'+tierTextStyle(c.tier)+'">'+c.tier+'</span>'
      + '<span class="tr-n">'+c.name+'</span>'
      + '<span class="tr-s">'+(has?stat:'미보유')+'</span></button>';
  }).join('');
  const ownPct = roster.length ? Math.round(own/roster.length*100) : 0;
  const m = document.createElement('div');
  m.id='team-info-modal';
  m.style.cssText='position:fixed;inset:0;background:rgba(0,0,0,.88);z-index:9200;display:flex;align-items:center;justify-content:center;padding:18px';
  m.innerHTML = `
    <div class="ti-box" style="--tc:${t.color_primary};--tct:${teamTextColor(teamId)}">
      <div class="ti-hd">
        <div class="ti-crest">${teamEmblemHTML(teamId,161)}</div>
        <div class="ti-hd-t"><div class="ti-name">${t.name}</div><div class="ti-tag">${t.tagline}</div></div>
      </div>
      <div class="ti-desc">${t.description}</div>
      <div class="ti-sec">팀 세트 효과 <span class="ti-sec-s">같은 구단 3장 / 5장 편성 시 (중첩 발동)</span></div>
      ${eff(t.set_bonus_3,3)}${eff(t.set_bonus_5,5)}
      <div class="ti-sec">소속 선수 <span class="ti-sec-s">${own} / ${roster.length}장 · ${ownPct}%</span></div>
      <div class="ti-bar"><div class="ti-fill" style="width:${ownPct}%;background:${teamTextColor(teamId)}"></div></div>
      <div class="tr-grid">${rosterHTML}</div>
      <div class="ti-own"><span>구단 AD카드</span><strong style="color:${hasAd?(adOn?'#22c55e':'#ffd24a'):'#7d8ca5'}">${hasAd?(adOn?'장착 중':'보유'):'미보유'}</strong></div>
      <div class="ti-btns">
        <button class="ti-go" onclick="closeTeamInfo();goColTeam('${teamId}')">도감에서 이 구단만 보기</button>
        <button class="ti-close" onclick="closeTeamInfo()">닫기</button>
      </div>
    </div>`;
  m.addEventListener('click', e=>{ if(e.target===m) closeTeamInfo(); });
  document.body.appendChild(m);
}
function closeTeamInfo(){ closeModalFx(document.getElementById('team-info-modal')); }

// ════════════ v92: 일반 카드 훈련 (유저캐와 동일 절차) ════════════
//  재료 카드를 소모해 EXP → 등급 구간 안에서 스탯 1씩 상승 → 모든 스탯이
//  상한에 닿으면 콜업(등급 +1). 콜업 한도(+2, 육성선수 잠금)는 그대로 적용된다.
let _cuTarget = null;
let _cuQty    = {};

function openTrainingFor(cardId){
  if(callupLocked(cardId)) return;
  closeCardDetail();
  _cuTarget = cardId; _cuQty = {};
  cardState(cardId);
  _renderCardTrainModal();
}
function closeCardTrainModal(){ const m=document.getElementById('card-train-modal'); if(m) m.remove(); }

function _cuGainExp(){
  let e = 0;
  for(const id in _cuQty){
    const q = _cuQty[id]; if(!q) continue;
    const m = ALL_CARDS.find(c=>c.id===id); if(!m) continue;
    e += (TRAIN_EXP[m.tier] || 5) * q * (id === _cuTarget ? 2 : 1);
  }
  return e;
}
// 선택한 재료로 도달하는 스탯/콜업 여부를 미리 계산
function _cuProject(){
  const e = cardState(_cuTarget);
  const c = findCard(_cuTarget);
  const [lo,hi] = TIER_RANGE[c.tier] || [20,29];
  const cost = STAT_COST[c.tier] || 5;
  const keys = cardStatKeys(c);
  const share = _cuGainExp() / keys.length;
  const st = {}, wasted = [];
  keys.forEach(k=>{
    const cur = (typeof e.st[k]==='number') ? e.st[k] : lo;
    const r = _simulateStatGain(cur, e.ex[k]||0, share, cost, hi);
    st[k] = r.newStat;
  });
  const capped = keys.every(k=>st[k] >= hi);
  return { lo, hi, cost, keys, st, capped, canCallup: capped && callupRemaining(_cuTarget)>0 };
}

function _renderCardTrainModal(){
  closeCardTrainModal();
  const c = findCard(_cuTarget);
  const base = ALL_CARDS.find(x=>x.id===_cuTarget);
  const e = cardState(_cuTarget);
  if(!c || !base || !e) return;
  const pj = _cuProject();
  const LBL = {def:'방어력', atk:'공격력', spd:'주력'};
  const remain = callupRemaining(_cuTarget);

  const bars = pj.keys.map(k=>{
    const cur = (typeof e.st[k]==='number') ? e.st[k] : pj.lo;
    const nxt = pj.st[k];
    const pc  = Math.max(0, Math.min(100, (nxt-pj.lo)/Math.max(1,pj.hi-pj.lo)*100));
    return '<div style="margin-top:7px">'
      + '<div style="display:flex;justify-content:space-between;font-size:.74em;color:#9ab">'
      + '<span>'+LBL[k]+'</span><span style="font-family:monospace">'
      + '<b style="color:#fff">'+cur+'</b>'
      + (nxt>cur ? ' <b style="color:#22c55e">→ '+nxt+'</b>' : '')
      + ' <span style="color:#7d8ca5">/ '+pj.hi+'</span></span></div>'
      + '<div style="background:#121826;height:9px;border-radius:5px;overflow:hidden;margin-top:3px">'
      + '<div style="height:100%;width:'+pc.toFixed(1)+'%;background:linear-gradient(90deg,#38a7ff,#7be0ff)"></div></div></div>';
  }).join('');

  const mats = G.collection
    .map(x=>({ c:ALL_CARDS.find(y=>y.id===x.cardId), count:x.count }))
    .filter(m=>m.c && m.c.type!=='userchar')
    .sort((a,b)=> tierRank(a.c.tier)-tierRank(b.c.tier) || a.c.name.localeCompare(b.c.name));

  const rows = mats.map(m=>{
    const avail = m.count - (m.c.id===_cuTarget ? 1 : 0);
    if(avail <= 0) return '';
    const q = _cuQty[m.c.id] || 0;
    return '<div style="display:flex;align-items:center;gap:7px;padding:6px 4px;border-bottom:1px solid #223046">'
      + '<span style="' + tierTextStyle(m.c.tier) + ';font-size:.7em;min-width:60px">' + m.c.tier + '</span>'
      + '<span style="flex:1;font-size:.8em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">'
      +   m.c.name + (m.c.id===_cuTarget ? ' <b style="color:#7be0ff">×2</b>' : '') + '</span>'
      + '<span style="font-size:.7em;color:#9ab">' + avail + '</span>'
      + '<button onclick="_cuStep(\'' + m.c.id + '\',-1)" style="width:25px;height:25px;border:0;border-radius:6px;background:#2a3346;color:#fff;font-weight:900;cursor:pointer">-</button>'
      + '<b style="min-width:20px;text-align:center;color:#ffd700">' + q + '</b>'
      + '<button onclick="_cuStep(\'' + m.c.id + '\',1)" ' + (q>=avail?'disabled':'')
      +   ' style="width:25px;height:25px;border:0;border-radius:6px;background:' + (q>=avail?'#20283a':'#1675ff') + ';color:#fff;font-weight:900;cursor:pointer">+</button>'
      + '</div>';
  }).join('');

  const hasSel = _cuGainExp() > 0;
  const m = document.createElement('div');
  m.id = 'card-train-modal';
  m.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,.85);z-index:9100;display:flex;align-items:center;justify-content:center;padding:16px';
  m.innerHTML =
    '<div style="background:#1a1f2e;border:2px solid #38a7ff;border-radius:12px;padding:18px;width:420px;max-width:94vw;max-height:92vh;overflow-y:auto;font-family:monospace;color:#fff">'
    + '<div style="font-size:1.05em;font-weight:900;margin-bottom:3px">⚡ 훈련 — ' + c.name + '</div>'
    + '<div style="font-size:.72em;color:#9ab;margin-bottom:10px"><span style="'+tierTextStyle(c.tier)+'">'+c.tier+'</span>'
    +   ' · 기본 ' + base.tier + ' · 최대 ' + TIERS[callupCapRank(base.tier)]
    +   ' (남은 콜업 ' + remain + '회)</div>'
    + '<div style="background:rgba(0,0,0,.4);padding:10px 12px;border-radius:8px;margin-bottom:12px">' + bars
    +   (pj.canCallup
          ? '<div style="margin-top:9px;color:#22c55e;font-weight:900;font-size:.8em">⚡ 훈련 후 콜업 → ' + nextTier(c.tier) + '</div>'
          : (pj.capped && remain<=0
              ? '<div style="margin-top:9px;color:#ffd700;font-size:.78em">콜업 한도 도달 — 더 이상 등급이 오르지 않습니다</div>'
              : ''))
    + '</div>'
    + '<div style="font-size:.74em;color:#9ab;margin-bottom:4px">재료 카드 (같은 카드는 EXP ×2)</div>'
    + '<div style="max-height:32vh;overflow-y:auto;background:rgba(0,0,0,.25);border-radius:8px;padding:4px 8px">'
    +   (rows || '<div style="padding:14px;color:#9ab;font-size:.8em;text-align:center">사용할 수 있는 재료 카드가 없습니다.</div>')
    + '</div>'
    + '<div style="display:flex;gap:8px;margin-top:14px">'
    +   '<button onclick="doCardTraining()" ' + (hasSel?'':'disabled')
    +     ' style="flex:1;padding:12px;border:0;border-radius:8px;font-weight:900;cursor:' + (hasSel?'pointer':'not-allowed')
    +     ';background:' + (hasSel?'linear-gradient(135deg,#38a7ff,#1675ff)':'#2a3346')
    +     ';color:' + (hasSel?'#fff':'#6d7d95') + '">훈련 실행</button>'
    +   '<button onclick="closeCardTrainModal()" style="flex:1;padding:12px;background:#444;border:0;border-radius:8px;color:#fff;font-weight:700;cursor:pointer">닫기</button>'
    + '</div></div>';
  document.body.appendChild(m);
}

function _cuStep(id, d){
  const ent = colEntry(id); if(!ent) return;
  const avail = ent.count - (id===_cuTarget ? 1 : 0);
  _cuQty[id] = Math.max(0, Math.min(avail, (_cuQty[id]||0) + d));
  _renderCardTrainModal();
}

async function doCardTraining(){
  const e = cardState(_cuTarget); if(!e) return;
  const c = findCard(_cuTarget);
  const [lo,hi] = TIER_RANGE[c.tier] || [20,29];
  const cost = STAT_COST[c.tier] || 5;
  const keys = cardStatKeys(c);
  const gain = _cuGainExp();
  if(gain <= 0) return;

  const before = {}; keys.forEach(k=> before[k] = (typeof e.st[k]==='number') ? e.st[k] : lo);
  const share = gain / keys.length;
  keys.forEach(k=>{
    const r = _simulateStatGain(before[k], e.ex[k]||0, share, cost, hi);
    e.st[k] = r.newStat; e.ex[k] = r.newExp;
  });

  // 재료 소모
  for(const id in _cuQty){
    const q = _cuQty[id]; if(!q) continue;
    const t = colEntry(id); if(!t) continue;
    t.count -= q;
    if(t.count <= 0) G.collection = G.collection.filter(x=>x !== t);
  }
  if(!colEntry(_cuTarget)) G.collection.push({cardId:_cuTarget, count:1, st:e.st, ex:e.ex, up:e.up});

  lbDaily().trains++;
  if(window.Season) Season.track('trains');   // v217 시즌 미션 — 카드 강화 횟수
  closeCardTrainModal();

  const diff = keys.map(k=>{
    const L={def:'방어력',atk:'공격력',spd:'주력'}[k];
    return L+' +' + ((e.st[k]||0) - before[k]);
  }).join(' / ');

  // 모든 스탯 상한 도달 → 콜업
  //   v234(25차) [사용자 지시] 콜업 연출 — 토스트 한 줄('⚡ 콜업!') 대신 유저캐와 같은 연출(playCallupFx). 등급(ent.up) 반영 · 저장 · 화면 갱신을 **먼저** 끝내고 연출을 띄운다.
  let calledUp = false;
  if(cardCanCallup(_cuTarget)){
    const id = _cuTarget;
    const ent = colEntry(id);
    const prevTier = findCard(id).tier;
    ent.up = (ent.up||0) + 1;
    calledUp = true;
    saveGame();
    const after = findCard(id);
    if(typeof renderCol === 'function') renderCol();
    if(typeof updateLobby === 'function') updateLobby();
    const LBL = {def:'방어력', atk:'공격력', spd:'주력'};
    await playCallupFx({ cardId:id, name:after.name, fromTier:prevTier, toTier:after.tier,
      stats:[{ label:'능력치 상한', from:(TIER_RANGE[prevTier] || [0, 0])[1], to:(TIER_RANGE[after.tier] || [0, 0])[1], cap:true }]
        .concat(keys.map(k=>({ label:LBL[k], from:before[k], to:(e.st[k] || 0) }))),
      note: callupRemaining(id) > 0 ? '' : '콜업 한도 도달 — 더 이상 등급이 오르지 않습니다' });
    return;
  } else {
    saveGame();
    gameToast('훈련 완료', c.name + '\n' + diff, '#38a7ff');
  }
  if(typeof renderCol === 'function') renderCol();
  if(typeof updateLobby === 'function') updateLobby();
}

// v119: 모달 퇴장 애니메이션 공통 처리.
//  기존에는 열 때만 mdIn 이 걸리고 닫을 땐 remove() 로 즉시 사라져 등장/퇴장이 비대칭이었다.
//  id 를 먼저 떼어내 재오픈 시 중복 조회를 막고, 애니메이션이 끝난 뒤 DOM 에서 제거한다.
function closeModalFx(el, done){
  if(!el || el.dataset.closing) return;
  el.dataset.closing='1';
  if(el.id) el.removeAttribute('id');
  el.style.pointerEvents='none';
  const box=el.firstElementChild;
  let reduce=false; try{ reduce=c9Reduced(); }catch(e){}
  if(reduce){ el.remove(); if(done) done(); return; }
  el.style.animation='mdBgOut .17s ease forwards';
  if(box) box.style.animation='mdOut .2s cubic-bezier(.4,0,.9,1) forwards';
  setTimeout(()=>{ el.remove(); if(done) done(); }, 205);
}
function closeCardDetail(){
  closeModalFx(document.getElementById('card-detail-modal'));
}

// 훈련 화면 (유저캐 전용) — 재료 카드 선택 + 실행
let _trainQty = {};            // 선택된 재료 카드 수량 { cardId: qty }
let _trainTierFilter = 'all';  // 등급별 모아보기 필터
let _trainTierOpts = [];       // v234(25차): 게임 안 선택창(openOptionSheet)에 넘길 등급 목록 — _renderTrainingModal 이 그릴 때마다 채운다(전체 등급 + 지금 있는 등급만)

/* v234 [검토]: 예전 빌드(등급 반영이 결과 모달 · 연출 뒤)에서 그 사이 새로고침된 저장은 능력치만 상한 · 등급은 그대로 남았다 —
   상한이라 재료를 더 담을 수 없어 다시 훈련해 콜업할 길도 없다. 훈련 창을 열 때 그런 유저캐를 찾아 콜업을 마저 반영 · 저장하고 연출을 보여 준다. */
function _ucHealStuckCallup(){
  const uc = G.player && G.player.userChar; if(!uc || !TIER_RANGE[uc.tier]) return false;
  const hi = TIER_RANGE[uc.tier][1], to = nextTier(uc.tier);
  if(!to || !(uc.def >= hi && uc.atk >= hi && uc.spd >= hi)) return false;
  const from = uc.tier;
  uc.tier = to; uc.expDef = 0; uc.expAtk = 0; uc.expSpd = 0; saveGame();
  const st = { def: uc.def, atk: uc.atk, spd: uc.spd };
  // 연출이 끝나면 새 등급의 훈련 창을 연다 — 사용자는 '⚡ 훈련' 을 눌렀다(새 등급은 상한 아래라 복구가 다시 걸리지 않는다)
  userCharCallupCutscene(st, from).then(()=>{ try{ renderCol(); if(typeof updateLobby === 'function') updateLobby(); openTrainingForUC(); }catch(e){} });
  return true;
}
function openTrainingForUC(){
  closeCardDetail();                       // 복구 연출 뒤 옛 등급을 보여 주는 카드 상세가 남지 않게 먼저 닫는다(2차 검토)
  if(_ucHealStuckCallup()) return;
  _trainQty = {};
  _trainTierFilter = 'all';
  _renderTrainingModal();
}

// 현재 선택 수량 기준 투영 스탯 + 콜업 한계 도달 여부 (한계 초과 exp는 버려지므로 추가 차단용)
function _trainProjected(){
  const uc = G.player.userChar;
  const [lo, hi] = TIER_RANGE[uc.tier];
  const cost = STAT_COST[uc.tier] || 5;
  let gd=0, ga=0, gs=0;
  for(const id in _trainQty){
    const q=_trainQty[id]; if(!q) continue;
    const m=findCard(id); if(!m) continue;
    const e=(TRAIN_EXP[m.tier]||5)*q;
    if(m.type==='pitcher') gd+=e; else { ga+=e/2; gs+=e/2; }
  }
  const d=_simulateStatGain(uc.def,uc.expDef,gd,cost,hi).newStat;
  const a=_simulateStatGain(uc.atk,uc.expAtk,ga,cost,hi).newStat;
  const s=_simulateStatGain(uc.spd,uc.expSpd,gs,cost,hi).newStat;
  // 투수 재료=def, 타자 재료=atk·spd. 해당 스탯이 모두 상한이면 그 타입은 더 담아도 무의미
  return { hi, def:d, atk:a, spd:s, pitcherCapped:d>=hi, batterCapped:(a>=hi && s>=hi) };
}
// 한 장 더 추가 가능 여부 (콜업 한계 도달 시 차단)
function _trainCanAdd(type){
  const p = _trainProjected();
  return type==='pitcher' ? !p.pitcherCapped : !p.batterCapped;
}
// 소모 대상 카드 모두 선택 (콜업 한계까지만 — 한계 초과분은 낭비라 담지 않음)
function _trainSelectAll(){
  _trainQty = {};
  const mats = G.collection.map(e=>({...findCard(e.cardId), count:e.count}))
    .filter(c=>c && c.type!=='userchar' && c.id!=='uc')
    .sort((a,b)=> tierRank(a.tier)-tierRank(b.tier));  // 낮은 등급부터 채워 낭비 최소화
  let added = true, guard = 0;
  while(added && guard++ < 8000){
    added = false;
    const p = _trainProjected();
    if(p.pitcherCapped && p.batterCapped) break;
    for(const m of mats){
      const cur = _trainQty[m.id]||0;
      if(cur >= m.count) continue;
      const useful = (m.type==='pitcher') ? !p.pitcherCapped : !p.batterCapped;
      if(!useful) continue;
      _trainQty[m.id] = cur+1;
      added = true;
      break;  // 한 장 추가 후 투영 재계산
    }
  }
  _renderTrainingModal();
}

function _renderTrainingModal(){
  const old = document.getElementById('train-modal');
  if(old) old.remove();
  const uc = G.player.userChar;
  const [lo, hi] = TIER_RANGE[uc.tier];

  // 재료 후보 — 보유 카드 (유저캐릭터는 소모 불가이므로 제외)
  const materials = G.collection.map(e=>{
    const c = findCard(e.cardId);
    return {...c, count: e.count, _entry: e};
  }).filter(c=>c && c.type!=='userchar' && c.id!=='uc');

  // 선택된 재료의 환산 exp 계산 (유저캐는 동일 카드 없음 → 보너스 없음)
  // 투수 재료 → def에, 타자 재료 → atk·spd 절반씩
  let gainDef = 0, gainAtk = 0, gainSpd = 0;
  for(const id in _trainQty){
    const q = _trainQty[id]; if(!q) continue;
    const m = materials.find(c=>c.id===id);
    if(!m) continue;
    const exp = (TRAIN_EXP[m.tier] || 5) * q;
    if(m.type==='pitcher') gainDef += exp;
    else { gainAtk += exp/2; gainSpd += exp/2; }
  }
  // 등급 정렬 + 등급별 모아보기 필터
  materials.sort((a,b)=> tierRank(b.tier)-tierRank(a.tier) || String(a.name).localeCompare(String(b.name)));
  const tiersPresent = [...new Set(materials.map(m=>m.tier))].sort((a,b)=>tierRank(b)-tierRank(a));
  if(_trainTierFilter!=='all' && !tiersPresent.includes(_trainTierFilter)) _trainTierFilter='all';
  const shownMats = (_trainTierFilter==='all') ? materials : materials.filter(m=>m.tier===_trainTierFilter);
  const selCount = Object.values(_trainQty).reduce((s,n)=>s+(n||0),0);

  // 예상 스탯 상승 (현재 등급 구간의 STAT_COST 기준)
  const cost = STAT_COST[uc.tier] || 5;
  const simD = _simulateStatGain(uc.def, uc.expDef, gainDef, cost, hi);
  const simA = _simulateStatGain(uc.atk, uc.expAtk, gainAtk, cost, hi);
  const simS = _simulateStatGain(uc.spd, uc.expSpd, gainSpd, cost, hi);

  const capPitcher = simD.newStat >= hi;                       // def 상한 도달 → 투수 재료 추가 무의미
  const capBatter  = (simA.newStat >= hi && simS.newStat >= hi); // atk·spd 모두 상한 → 타자 재료 추가 무의미
  const stepBtn = (id,delta,dis,sym)=>`<button onclick="_trainQtyAdj('${id}',${delta})" ${dis?'disabled':''} style="width:27px;height:27px;border:none;border-radius:6px;background:${dis?'#252b36':'#33446a'};color:${dis?'#5a6675':'#fff'};font-size:1.05em;font-weight:900;line-height:1;cursor:${dis?'default':'pointer'};flex-shrink:0;font-family:inherit">${sym}</button>`;
  const materialsHtml = shownMats.length === 0
    ? '<div style="text-align:center;color:#9ab;padding:30px;font-size:.85em">해당 등급의 재료 카드가 없습니다</div>'
    : shownMats.map(m=>{
        const qty = _trainQty[m.id] || 0;
        const sel = qty > 0;
        const exp = TRAIN_EXP[m.tier] || 5;
        const tCls = m.type==='pitcher' ? '투수→def' : '타자→atk/spd';
        const typeCapped = (m.type==='pitcher') ? capPitcher : capBatter;
        const plusDis = qty>=m.count || typeCapped;   // 콜업 한계 도달 시 추가 차단
        return `<div style="display:flex;align-items:center;gap:8px;padding:8px 10px;border-radius:6px;border:2px solid ${sel?'#ffd700':'#333'};background:${sel?'rgba(255,215,0,.13)':'rgba(0,0,0,.3)'};margin-bottom:6px;${typeCapped&&!sel?'opacity:.6':''}">
          <div onclick="_trainRowTap('${m.id}')" style="flex:1;min-width:0;cursor:pointer">
            <div style="font-weight:700;font-size:.85em">${m.name} <span style="color:#9ab;font-size:.85em">보유 ×${m.count}</span></div>
            <div style="font-size:.72em;color:#9ab"><span style="${tierTextStyle(m.tier)}">${m.tier}</span> · ${tCls} · +${exp} exp${qty>1?` ×${qty}=+${exp*qty}`:''}${typeCapped?' <span style="color:#ff8888">· 한계도달</span>':''}</div>
          </div>
          <div style="display:flex;align-items:center;gap:5px;flex-shrink:0">
            ${stepBtn(m.id,-1,qty<=0,'−')}
            <span style="min-width:1.4em;text-align:center;font-weight:900;color:${sel?'#ffd700':'#9fb0c4'}">${qty}</span>
            ${stepBtn(m.id,1,plusDis,'+')}
          </div>
        </div>`;
      }).join('');
  /* v234(25차) [사용자 지시] "훈련에서 등급 설정 때 브라우저 선택창이 아니라 게임 내 선택창으로 변경" — <select>(OS 선택창) → 등급색 칩이 붙은 단추 + 게임 안 시트(openOptionSheet).
     목록은 옛 <option> 그대로(전체 등급 + 재료에 있는 등급, 높은 등급 먼저) · 고르면 옛 onchange 와 같은 _setTrainFilter(v). 칸마다 그 등급의 재료 종 수를 붙인다. */
  _trainTierOpts = [{ value:'all', label:'전체 등급', count:materials.length }]
    .concat(tiersPresent.map(t=>({ value:t, label:t, color:tierRawBg(t), count:materials.filter(m=>m.tier===t).length })));
  const tfAll = _trainTierFilter==='all';
  const tfLabel = tfAll ? '전체 등급' : _trainTierFilter;
  const tierTrigger = `<button type="button" id="train-tier-trigger" class="osh-trigger" aria-haspopup="listbox" aria-expanded="false" aria-label="등급별 모아보기: ${tfLabel}" onclick="_openTrainTierSheet(this)"${tfAll?'':` style="--osh-c:${tierRawBg(_trainTierFilter)}"`}>`
    + `<i class="osh-chip${tfAll?' osh-chip-all':''}" aria-hidden="true"></i><span class="osh-tv">${tfLabel}</span><i class="osh-caret" aria-hidden="true"></i></button>`;

  const canTrain = selCount > 0;
  const modal = document.createElement('div');
  modal.id = 'train-modal';
  modal.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,.9);z-index:9100;display:flex;align-items:center;justify-content:center;padding:20px';
  modal.innerHTML = `
    <div style="background:#1a1f2e;border:2px solid #ffd700;border-radius:12px;padding:18px;max-width:95vw;width:440px;max-height:92vh;display:flex;flex-direction:column;font-family:monospace;color:#fff">
      <div style="font-size:1.1em;font-weight:900;color:#ffd700;margin-bottom:4px;text-align:center">⚡ 유저캐 훈련</div>
      <div style="text-align:center;font-size:.78em;color:#9ab;margin-bottom:14px">${uc.name} · <span style="${tierTextStyle(uc.tier)}">${uc.tier}</span> · ${uc.def}/${uc.atk}/${uc.spd}</div>

      <div style="background:rgba(0,0,0,.4);padding:10px 14px;border-radius:8px;margin-bottom:12px;font-size:.78em">
        <div style="color:#9ab;margin-bottom:4px">예상 스탯 변화 (현재 등급 비용 ${cost}/스탯)</div>
        <div style="font-family:monospace;color:#ffd700">
          def: ${uc.def} → <span style="color:#22c55e">${simD.newStat}</span> (잔여 exp ${simD.newExp})<br>
          atk: ${uc.atk} → <span style="color:#22c55e">${simA.newStat}</span> (잔여 exp ${simA.newExp})<br>
          spd: ${uc.spd} → <span style="color:#22c55e">${simS.newStat}</span> (잔여 exp ${simS.newExp})
        </div>
      </div>

      <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:6px">
        <span style="font-size:.78em;color:#9ab">재료 카드 선택 (${selCount}개)</span>
        <div style="display:flex;align-items:center;gap:6px;flex-shrink:0">
          <button onclick="_trainSelectAll()" style="background:#33446a;color:#fff;border:none;border-radius:6px;padding:4px 9px;font-size:.72em;font-weight:700;font-family:inherit;cursor:pointer">모두 선택</button>
          ${tierTrigger}
        </div>
      </div>
      <div id="train-mat-list" style="flex:1;overflow-y:auto;min-height:0;max-height:40vh;border:1px solid #333;border-radius:6px;padding:6px;background:rgba(0,0,0,.2)">
        ${materialsHtml}
      </div>

      <div style="display:flex;gap:8px;margin-top:14px">
        <button onclick="closeTrainingModal()" style="flex:1;padding:11px;background:#444;border:none;border-radius:8px;color:#fff;font-weight:700;cursor:pointer">취소</button>
        <button onclick="doTraining()" ${canTrain?'':'disabled'} style="flex:2;padding:11px;background:${canTrain?'linear-gradient(135deg,#ffd700,#ff8800)':'#333'};border:none;border-radius:8px;color:${canTrain?'#000':'#666'};font-weight:900;cursor:${canTrain?'pointer':'not-allowed'};font-size:.95em">훈련 시작</button>
      </div>
    </div>`;
  document.body.appendChild(modal);
}

// 재료 리스트 재렌더(스크롤 위치 보존)
function _rerenderTrainMats(){
  const prev = document.getElementById('train-mat-list');
  const sc = prev ? prev.scrollTop : 0;
  _renderTrainingModal();
  const next = document.getElementById('train-mat-list');
  if(next) next.scrollTop = sc;
}
// 재료 행 탭: 0 ↔ 1 토글 (콜업 한계 도달 타입은 추가 불가)
function _trainRowTap(id){
  if((_trainQty[id]||0) > 0){ delete _trainQty[id]; }
  else {
    const m = findCard(id);
    if(m && !_trainCanAdd(m.type)) return;  // 한계 도달 → 추가 차단
    _trainQty[id] = 1;
  }
  _rerenderTrainMats();
}
// 수량 가감 ( − / + ) — 보유 수량까지, 콜업 한계 초과 추가 차단
function _trainQtyAdj(id, delta){
  const entry = G.collection.find(e=>e.cardId===id);
  const max = entry ? entry.count : 0;
  if(delta > 0){
    const m = findCard(id);
    if(m && !_trainCanAdd(m.type)) return;  // 한계 도달 → 추가 차단
  }
  let q = (_trainQty[id]||0) + delta;
  if(q < 0) q = 0;
  if(q > max) q = max;
  if(q === 0) delete _trainQty[id]; else _trainQty[id] = q;
  _rerenderTrainMats();
}
// 등급별 모아보기 필터
function _setTrainFilter(v){
  _trainTierFilter = v;
  _renderTrainingModal();
}
// v234(25차): 등급 단추 → 게임 안 선택창. 고르면 모달이 통째로 다시 그려지므로 초점은 **새** 단추로 돌린다(refocus).
function _openTrainTierSheet(btn){
  if(btn) btn.setAttribute('aria-expanded', 'true');
  openOptionSheet({
    title:'등급별 모아보기', options:_trainTierOpts, current:_trainTierFilter, trigger:btn,
    onPick:v=>_setTrainFilter(v),
    refocus:()=>document.getElementById('train-tier-trigger')
  });
}

/* ═══ v234(25차) [사용자 지시] "훈련 콜업 시 훈련에서 등급 설정 때 브라우저 선택창이 아니라 게임 내 선택창으로 변경" — 게임 안 선택창 ═══
   openOptionSheet({title, options:[{value,label,color?,count?}], current, onPick(value, option), trigger?, refocus?}) → 시트 요소
   · 덱 정렬 시트(openDeckSortMenu)와 같은 꼴(아래에서 올라오는 판)이지만 **document.body** 에 붙는다 — 훈련 모달은 바뀔 때마다 통째로 다시 그려져
     (_renderTrainingModal) 모달 안에 두면 같이 지워진다. 덕분에 시트가 떠 있는 동안 모달이 다시 그려져도 시트는 그대로다.
   · 키보드: 열리면 지금 값의 칸에 초점 · ↑↓ · Home · End 로 옮기고 Enter · Space 로 고른다 · Esc 는 닫기 · Tab 은 시트 안에서만 돈다(aria-modal).
   · 어두운 바깥을 누르면 닫힌다 · 닫히면 초점은 부른 단추로(다시 그려졌으면 o.refocus() 가 주는 새 단추로).
   · 더블클릭 가드(v223 · v224 교훈 — 더블클릭은 두 번의 클릭이다): 뜬 직후 350ms 의 바깥 누름은 무시 · 닫힌 뒤 300ms 동안은 투명한 판이 남아 둘째 클릭을 삼킨다
     (고른 칸 바로 밑에 다시 그려진 재료 행이 눌려 재료가 담기지 않게). '떠 있는가' 는 id(#opt-sheet)로 — 닫히는 판은 id 를 먼저 뗀다(closeModalFx 와 같은 규칙).
   · 덱 화면의 #deck-tray-sort · #deck-tray-team(브라우저 select)은 손대지 않았다(검출기가 기대는 고리). 모양은 styles/47-v234-callup.css ②. */
function closeOptionSheet(refocus){
  const ov = document.getElementById('opt-sheet');
  if(!ov) return false;
  if(typeof ov._oshClose === 'function') ov._oshClose(refocus !== false); else ov.remove();
  return true;
}
function openOptionSheet(o){
  o = o || {};
  document.querySelectorAll('.osh-overlay').forEach(x=>{ if(typeof x._oshKill === 'function') x._oshKill(); else x.remove(); });
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[ch]));
  const opts = (Array.isArray(o.options) ? o.options : []).filter(Boolean);
  const title = esc(o.title || '선택');
  const curI = Math.max(0, opts.findIndex(op=>op.value === o.current));
  const ov = document.createElement('div');
  ov.id = 'opt-sheet'; ov.className = 'osh-overlay';
  ov.innerHTML = `<div class="osh-sheet" role="dialog" aria-modal="true" aria-label="${title}">`
    + `<div class="osh-head"><strong>${title}</strong><button type="button" class="osh-close" aria-label="닫기">×</button></div>`
    + `<div class="osh-list" role="listbox" aria-label="${title}">`
    + opts.map((op,i)=>{
        const on = op.value === o.current;
        return `<button type="button" role="option" class="osh-opt${on?' on':''}" data-i="${i}" data-value="${esc(op.value)}" aria-selected="${on}" tabindex="${i===curI?0:-1}"${op.color?` style="--osh-c:${esc(op.color)}"`:''}>`
          + `<i class="osh-chip${op.color?'':' osh-chip-all'}" aria-hidden="true"></i><span class="osh-lbl">${esc(op.label)}</span>`
          + (op.count != null ? `<span class="osh-cnt">${esc(op.count)}종</span>` : '') + `</button>`;
      }).join('')
    + `</div></div>`;
  document.body.appendChild(ov);
  const t0 = performance.now();
  const trig = o.trigger || null;
  let closed = false;
  const list = ()=>[...ov.querySelectorAll('.osh-opt')];
  const refocus = ()=>{
    let t = null;
    try{ t = (typeof o.refocus === 'function') ? o.refocus() : null; }catch(e){}
    if(!t && trig && trig.isConnected) t = trig;
    if(t && typeof t.focus === 'function'){ try{ t.focus({preventScroll:true}); }catch(e){ t.focus(); } }
  };
  const close = (back)=>{
    if(closed) return; closed = true;
    document.removeEventListener('keydown', onKey, true);
    ov.removeAttribute('id'); ov.classList.add('osh-closing');
    if(trig) trig.setAttribute('aria-expanded', 'false');
    setTimeout(()=>{ if(ov.parentNode) ov.remove(); }, 300);
    if(back) refocus();
  };
  const pick = (i)=>{
    const op = opts[i]; if(!op || closed) return;
    close(false);
    try{ if(typeof o.onPick === 'function') o.onPick(op.value, op); }
    finally{ refocus(); }
  };
  const onKey = (e)=>{
    if(closed) return;
    const bs = list(), cur = bs.indexOf(document.activeElement);
    let to = -1;
    switch(e.key){
      case 'Escape': case 'Esc':
        e.preventDefault(); e.stopPropagation(); close(true); return;
      case 'ArrowDown': to = cur < 0 ? 0 : (cur + 1) % bs.length; break;
      case 'ArrowUp':   to = cur < 0 ? bs.length - 1 : (cur - 1 + bs.length) % bs.length; break;
      case 'Home': to = 0; break;
      case 'End':  to = bs.length - 1; break;
      case 'Enter': case ' ': case 'Spacebar':
        if(cur >= 0){ e.preventDefault(); e.stopPropagation(); pick(+bs[cur].dataset.i); }
        return;
      case 'Tab': {
        const f = [...ov.querySelectorAll('button')].filter(b=>b.tabIndex >= 0);
        if(!f.length) return;
        const k = f.indexOf(document.activeElement);
        e.preventDefault(); e.stopPropagation();
        const n = f[(k < 0 ? 0 : (k + (e.shiftKey ? -1 : 1) + f.length) % f.length)];
        n.focus({preventScroll:true});
        return;
      }
      default: return;
    }
    if(to >= 0 && bs[to]){
      e.preventDefault(); e.stopPropagation();
      bs.forEach((b,i)=>{ b.tabIndex = (i === to) ? 0 : -1; });
      bs[to].focus({preventScroll:true});
      try{ bs[to].scrollIntoView({block:'nearest'}); }catch(err){}
    }
  };
  ov.addEventListener('click', e=>{
    if(closed){ e.preventDefault(); e.stopPropagation(); return; }   // 닫히는 판 — 둘째 클릭을 삼킨다
    const b = e.target.closest ? e.target.closest('.osh-opt') : null;
    if(b && ov.contains(b)){ pick(+b.dataset.i); return; }
    if(e.target.closest && e.target.closest('.osh-close')){ close(true); return; }
    if(e.target === ov && (ov._downOn === ov || ov._downOn == null) && performance.now() - t0 > 350) close(true);   // 판 안에서 눌러 배경에서 뗀 끌기는 닫지 않는다
  });
  ov.addEventListener('pointerdown', e=>{ ov._downOn = e.target; });
  document.addEventListener('keydown', onKey, true);
  ov._oshClose = close;
  ov._oshKill = ()=>{ closed = true; document.removeEventListener('keydown', onKey, true); if(ov.parentNode) ov.remove(); };
  const first = list()[curI];
  if(first){ try{ first.focus({preventScroll:true}); }catch(e){ first.focus(); } try{ first.scrollIntoView({block:'nearest'}); }catch(e){} }
  return ov;
}

function closeTrainingModal(){
  closeOptionSheet(false);   // v234(25차): 등급 시트가 떠 있으면 같이 닫는다(시트는 body 에 붙어 모달과 따로 산다)
  const m = document.getElementById('train-modal');
  if(m) m.remove();
  _trainQty = {};
  _trainTierFilter = 'all';
}

// 한 스탯의 exp 누적 → 등급 상한까지 스탯 +1 반복 적용 (등급 상한 초과는 잉여 exp로 보존)
function _simulateStatGain(curStat, curExp, gainExp, cost, statMax){
  let stat = curStat, exp = curExp + gainExp;
  while(stat < statMax && exp >= cost){
    exp -= cost;
    stat++;
  }
  // 상한 초과 시 exp 누적 잠금 (콜업 후 적용)
  if(stat >= statMax) exp = 0;
  return {newStat: stat, newExp: Math.round(exp)};
}

// 훈련 실행
async function doTraining(){
  const uc = G.player.userChar;
  lbDaily().trains++;saveGame();           // v73: 데일리 미션 카운트
  if(window.Season) Season.track('trains');   // v217 시즌 미션 — 유저캐 훈련도 강화 1회로 센다
  if(typeof markSave==='function') markSave();   // v217b [검토] 위 saveGame() 뒤에 집계·스탯·재료 소모가 이어진다 — 250ms 뒤 한 번 더 저장
  // v89 TODO: 카드 강화 포인트 차감을 Api.spendPoints() 로 이관 (SERVER_CONTRACT.md §4)
  const _selEntries = Object.entries(_trainQty).filter(([id,q])=>q>0);
  if(_selEntries.length === 0) return;

  // 강화된 카드(콜업 이력 있는 카드)는 v2.4에서 일반 카드 콜업이 미구현이라 경고만 표시 후 통과
  // 향후 일반 카드 콜업 구현 시 여기서 calledUp 체크

  const [lo, hi] = TIER_RANGE[uc.tier];
  const cost = STAT_COST[uc.tier] || 5;
  let gainDef = 0, gainAtk = 0, gainSpd = 0;
  _selEntries.forEach(([id,q])=>{
    const m = findCard(id);
    if(!m) return;
    const exp = (TRAIN_EXP[m.tier] || 5) * q;
    if(m.type==='pitcher') gainDef += exp;
    else { gainAtk += exp/2; gainSpd += exp/2; }
  });

  // 누적 exp + 스탯 상승 적용
  const beforeStats = {def: uc.def, atk: uc.atk, spd: uc.spd};
  const resD = _simulateStatGain(uc.def, uc.expDef, gainDef, cost, hi);
  const resA = _simulateStatGain(uc.atk, uc.expAtk, gainAtk, cost, hi);
  const resS = _simulateStatGain(uc.spd, uc.expSpd, gainSpd, cost, hi);
  uc.def = resD.newStat; uc.expDef = resD.newExp;
  uc.atk = resA.newStat; uc.expAtk = resA.newExp;
  uc.spd = resS.newStat; uc.expSpd = resS.newExp;

  // 재료 카드 소비 (선택 수량만큼)
  _selEntries.forEach(([id,q])=>{
    const entry = G.collection.find(e=>e.cardId===id);
    if(entry){
      entry.count -= q;
      if(entry.count <= 0) G.collection = G.collection.filter(e=>e !== entry);
    }
  });

  closeTrainingModal();

  // 모든 스탯이 등급 상한 도달 → 콜업
  //   v234(25차): 등급 반영 · 저장을 **결과 모달 · 연출보다 먼저** 끝낸다 — '훈련 완료!' 모달이나 연출이 떠 있는 동안 새로고침해도 콜업이 남는다
  //   (예전처럼 모달 뒤에 반영하면 능력치만 상한으로 저장되고 등급은 그대로 — 상한이라 재료를 더 못 담아 다시 훈련할 수도 없었다).
  const fromTier = uc.tier;
  const callup = (uc.def >= hi && uc.atk >= hi && uc.spd >= hi) ? nextTier(fromTier) : null;
  if(callup){ uc.tier = callup; uc.expDef = 0; uc.expAtk = 0; uc.expSpd = 0; }
  saveGame();

  // 훈련 결과 알림
  const gained = `def +${uc.def-beforeStats.def} / atk +${uc.atk-beforeStats.atk} / spd +${uc.spd-beforeStats.spd}`;
  await _showTrainResult(uc, gained, beforeStats);

  if(callup) await userCharCallupCutscene(beforeStats, fromTier);

  renderCol();
  if(typeof updateLobby === 'function') updateLobby();
}

// 훈련 결과 표시 (짧은 모달)
function _showTrainResult(uc, gained, before){
  return new Promise(resolve=>{
    const modal = document.createElement('div');
    modal.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,.85);z-index:9200;display:flex;align-items:center;justify-content:center;padding:20px';
    modal.innerHTML = `
      <div style="background:#1a1f2e;border:2px solid #22c55e;border-radius:12px;padding:24px;max-width:90vw;width:340px;font-family:monospace;color:#fff;text-align:center">
        <div style="font-size:1.5em;margin-bottom:6px">⚡</div>
        <div style="font-size:1.0em;font-weight:900;color:#22c55e;margin-bottom:14px">훈련 완료!</div>
        <div style="background:rgba(0,0,0,.4);padding:12px 14px;border-radius:8px;font-size:.85em;color:#ffd700;line-height:1.7">
          ${gained}
        </div>
        <div style="font-size:.78em;color:#9ab;margin-top:10px;font-family:monospace">${before.def}/${before.atk}/${before.spd} → ${uc.def}/${uc.atk}/${uc.spd}</div>
        <button onclick="this.closest('div').parentElement.remove();(window._trainOk||(()=>{}))()" style="margin-top:16px;padding:10px 30px;background:#22c55e;border:none;border-radius:6px;color:#000;font-weight:900;cursor:pointer">확인</button>
      </div>`;
    window._trainOk = ()=>{ window._trainOk = null; resolve(); };
    document.body.appendChild(modal);
  });
}

/* ═══ v234(25차) [사용자 지시] "콜업 이펙트 스킵 불가 버그 있음. 변경. 추가로 콜업 이펙트를 좀 더 시중게임에 맞도록 바꿔볼 것." — 콜업 연출 playCallupFx ═══
   옛 userCharCallupCutscene(v2.x 7단계 컷신)의 결함: ① 6.15초 동안 await wait() 만 이어져 어떤 입력도 받지 않았다(맨 끝의 작은 '[탭하여 닫기]' 글자만 닫았다)
     ② 8초 자동 닫힘 ③ 등급 반영(uc.tier = toTier)을 연출 한가운데서 하고 저장하지 않았다 — 연출 중 새로고침하면 콜업이 사라질 수 있었다 ④ new Promise(async …) · 전역
     window._callupResolve ⑤ z 9999 로 .mtip 과 겹쳤다. 일반 카드 콜업(doCardTraining)은 '⚡ 콜업!' 토스트 한 줄뿐이었다.
   → 연출 하나(playCallupFx)를 유저캐(doTraining → userCharCallupCutscene) · 일반 카드(doCardTraining) 둘 다 쓴다. 상태 반영 · saveGame 은 부르는 쪽이 **연출 전에** 끝낸다 —
     연출은 순수 그림이라 건너뛰든 창을 닫든 콜업은 남는다(검출기 verify/verify_v234_callup.py C1 · 대조 latecommit).
   [연출 — 시중 카드 게임의 강화 · 승급 공개 관례] 어두운 판 → 지금 카드가 옛 등급색 빛을 모으며 떨린다(충전 · 빛이 새 등급색으로 바뀐다) → 새 등급색으로 터짐
     → 카드가 뒤집히며 새 등급 면(실제 cardHTML — 유저캐는 전용 포트레이트 · 배경) → 'CALL UP' 킥커 + 이름 + 'from ▸ to' 띠 → 능력치 카운트업(능력치 상한 · 이번 훈련으로 오른 값)
     → '탭하여 계속'(숨 쉬듯 깜빡임). 우상단 SKIP.
   [세기 — 새 등급 기준 callupFxBand] lo(동네야구 · 사회인리거) ≈ 2.2초: 충전 → 부드러운 빛 터짐 → 뒤집기. mid(선출 · 육성선수 — 뽑기 GV_HI_TIERS 의 아래쪽) ≈ 3초: + 링 2 · 불꽃 14 · 섬광.
     top(퓨처스 이상 — TIER_CARD 에 glow 가 있는 등급) ≈ 4.1초: 충전이 길고 + 위에서 내려오는 광선 · 링 3 · 불꽃 22 · 섬광 · 흔들림 · 카드 위 빛 쓸기 · 끝까지 남는 오라(떠오르는 빛 알갱이).
   [소리] 큐 스코어 BGM.cue('gachaPre')(980ms 에 터진다)를 '터짐 − 1040ms' 에 건다(lo 는 처음부터 — 큐 t0 은 60ms 늦게 시작한다) · 뒤집기 SFX reveal(lo) / rare(mid · top) · 띠 SFX tierup.
     큐를 걸었으면 건너뛸 때 · 닫힐 때 지금 화면의 곡으로 되돌린다(BGM.forScreen — 뽑기 스킵 playGachaPreFx 의 BGM.start('lobby') 와 같은 자리) · BGM 을 끈 사람에게는 큐를 걸지 않는다.
   [건너뛰기] 연출 중 아무 데나 탭 · Space · Enter · Esc · 우상단 SKIP → 남은 단계를 건너뛰고 곧바로 최종 상태(띠 · 최종 능력치 · 새 등급 면). 최종 상태에서 한 번 더 → 닫힘(SKIP 은 '닫기' 로 바뀐다).
     기다림은 전부 지울 수 있는 타이머(await 없음) · 최종 상태가 된 뒤 300ms 는 닫기 입력을 받지 않는다(빠른 두 번 탭이 결과를 못 보고 닫지 않게 — v223 '더블클릭은 두 번의 클릭' 교훈)
     · 20초 안전 닫힘(연 때부터) · 무엇이 던지든 판은 지워지고 약속은 풀린다(try/catch → finish) · 새 연출이 열리면 앞 연출을 정상 종료한다(약속이 매달리지 않게).
     닫기를 pointerdown 이 아니라 click 으로 받는다 — pointerdown 에 판을 지우면 같은 탭의 click 이 밑의 도감 카드에 떨어진다.
   동작 줄이기(prefers-reduced-motion): 처음부터 최종 상태 · 움직임 없음(47-v234-callup.css 의 reduce 절이 애니메이션을 전부 끈다).
   [표시] #callup-fx[data-stage=in|charge|burst|banner|stats|final][data-band=lo|mid|top] — 단계는 클래스 cux-on-<단계>로 쌓인다(최종 = 전부). 검출기가 단계 시각을 잰다.
     모양은 styles/47-v234-callup.css ① · z 9540(≤ 9560 — #tier-up-fx · .conf 9560 아래 · 옛 컷신의 9999 는 .mtip 과 같았다). */
const CALLUP_FX_TL = {
  //  충전 시작 · 터짐(=뒤집기) · 띠 · 능력치 · 최종 · 큐(터짐 − 1040) · 링 · 불꽃 · 카운트업 길이(ms)
  lo:  { charge:80, burst:1040, banner:1480, stats:1700, final:2200, cue:0,    rings:0, sparks:0,  count:420 },
  mid: { charge:80, burst:1640, banner:2150, stats:2420, final:2950, cue:600,  rings:2, sparks:14, count:460 },
  top: { charge:80, burst:2440, banner:3000, stats:3320, final:4100, cue:1400, rings:3, sparks:22, count:560 }
};
const CALLUP_FX_STAGES = ['in','charge','burst','banner','stats','final'];
const CALLUP_FX_SAFETY_MS = 20000;        // 안전 닫힘(연 때부터)
const CALLUP_FX_CLOSE_GUARD_MS = 300;     // 최종 상태 직후 닫기 입력을 받지 않는 시간
let CALLUP_FX_OPEN_GUARD_MS = 500;        // 판이 뜬 뒤 이 시간 안의 '연속 클릭의 둘째'(detail ≥ 2 — 판을 연 더블클릭 · 두 번 탭)는 건너뛰기로 받지 않는다(한 번 누름 · 키보드는 그대로)
let _callupFxEnd = null;                  // 떠 있는 연출의 finish — 새 연출이 열리면 앞의 것을 정상 종료한다
// 새 등급으로 세기를 고른다 — top: 퓨처스 이상 · mid: 그 밖의 GV_HI_TIERS(선출 · 육성선수) · lo: 나머지(동네야구 · 사회인리거)
function callupFxBand(toTier){
  if(tierRank(toTier) >= tierRank('퓨처스')) return 'top';
  return GV_HI_TIERS.includes(toTier) ? 'mid' : 'lo';
}
function _cuxRgb(hex){
  const m = /^#?([0-9a-f]{6})$/i.exec(String(hex || '').trim());
  const n = m ? parseInt(m[1], 16) : 0xffd65e;
  return ((n >> 16) & 255) + ',' + ((n >> 8) & 255) + ',' + (n & 255);
}
function _cuxEsc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[ch])); }

// playCallupFx({cardId | userChar, name, fromTier, toTier, stats?:[{label, from, to, cap?}], note?}) → 닫히면 풀리는 Promise(절대 reject 하지 않는다)
function playCallupFx(o){
  o = o || {};
  if(typeof _callupFxEnd === 'function'){ try{ _callupFxEnd(); }catch(e){} }
  return new Promise(resolve=>{
    let el = null, done = false, settled = false, cued = false, raf = 0, settledAt = 0, safety = 0;
    const timers = [];
    const clearSeq = ()=>{ timers.forEach(clearTimeout); timers.length = 0; if(raf){ cancelAnimationFrame(raf); raf = 0; } };
    const sfx = k=>{ try{ if(typeof SFX !== 'undefined') SFX.play(k); }catch(e){} };
    const bgmBack = ()=>{
      if(!cued) return; cued = false;
      // 큐가 아직 울 때(건너뛰기 · 새 연출이 앞 연출을 닫을 때)만 멈춘다 — 큐의 남은 타이머가 로비 곡을 한 번 더 처음부터 틀지 않게.
      //   큐가 이미 화면 곡으로 넘겨준 뒤(자연 종료 · 안전 닫힘)에는 멈추지 않는다(멈추면 돌아온 로비 곡이 다시 처음부터 — 2차 검토).
      try{ if(typeof BGM !== 'undefined'){
        const live = (typeof BGM.key === 'function') ? BGM.key() === 'gachaPre' : true;
        if(live && typeof BGM.stop === 'function') BGM.stop();
        if(typeof currentScreen === 'function') BGM.forScreen(currentScreen()); else BGM.start('lobby');
      } }catch(e){}
    };
    const stage = s=>{ if(!el) return; el.dataset.stage = s; el.classList.add('cux-on-' + s); };
    const vEls = ()=> el ? [...el.querySelectorAll('.cux-v')] : [];
    const statsFinal = ()=>{ vEls().forEach(v=>{ v.textContent = v.dataset.to; }); };
    const countUp = dur=>{
      const vs = vEls(); if(!vs.length) return;
      const t0 = performance.now();
      const step = now=>{
        raf = 0; if(done || settled) return;
        const k = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - k, 3);
        vs.forEach(v=>{ const f = +v.dataset.from, t = +v.dataset.to; v.textContent = Math.round(f + (t - f) * e); });
        if(k < 1) raf = requestAnimationFrame(step);
      };
      raf = requestAnimationFrame(step);
    };
    const finish = ()=>{
      if(done) return; done = true;
      clearSeq(); clearTimeout(safety);
      if(_callupFxEnd === finish) _callupFxEnd = null;
      try{ window.removeEventListener('keydown', onKey, true); }catch(e){}
      try{ if(el && el.parentNode) el.remove(); }catch(e){}
      bgmBack();
      resolve();
    };
    // 최종 상태로 — natural: 시간이 다 돼서(연출 그대로) / 아니면 건너뛰기(남은 애니메이션을 끊고 최종 그림으로 고정 · cux-settled)
    const settle = natural=>{
      if(settled || done || !el) return;
      settled = true; settledAt = performance.now();
      clearSeq();
      if(!natural){
        if(!el.classList.contains('cux-on-banner')) sfx('tierup');   // 건너뛰어도 결과 소리는 한 번
        bgmBack();                                                   // 아직 도는 큐의 터짐 소리가 결과 위에 늦게 나지 않게
        el.classList.add('cux-settled');
      }
      CALLUP_FX_STAGES.forEach(s=>el.classList.add('cux-on-' + s));
      el.dataset.stage = 'final';
      statsFinal();
      const sk = el.querySelector('.cux-skip');
      if(sk){ sk.textContent = '닫기'; sk.setAttribute('aria-label', '닫기'); }
    };
    const advance = ()=>{
      if(done) return;
      if(!settled){ settle(false); return; }
      if(performance.now() - settledAt >= CALLUP_FX_CLOSE_GUARD_MS) finish();
    };
    let openedAt = Infinity;   // 판이 뜬 시각 — 그 뒤 CALLUP_FX_OPEN_GUARD_MS 안의 '연속 클릭의 둘째'(e.detail ≥ 2)는 판을 연 더블클릭('확인' · '훈련 실행')의 꼬리라 받지 않는다
    const echo = e=> !!(e && e.detail >= 2) && performance.now() - openedAt < CALLUP_FX_OPEN_GUARD_MS;   // 한 번 누름(detail 1)은 뜬 직후라도 곧바로 건너뛴다
    const onClick = e=>{ if(e.target && e.target.closest && e.target.closest('.cux-skip')) return; if(echo(e)) return; advance(); };   // SKIP 은 제 click 이 맡는다
    const onSkip = e=>{ e.stopPropagation(); if(echo(e)) return; advance(); };
    const onKey = e=>{
      const k = e.key;
      if(k !== ' ' && k !== 'Spacebar' && k !== 'Enter' && k !== 'Escape' && k !== 'Esc') return;
      e.preventDefault(); e.stopPropagation();   // 초점이 SKIP 에 있어도 Enter · Space 가 단추를 한 번 더 누르지 않게(한 입력 = 한 걸음)
      if(e.repeat) return;
      advance();
    };
    try{
      const reduce = !!(c9Reduced());
      const toTier = o.toTier || nextTier(o.fromTier);
      const id = o.cardId || (o.userChar ? 'uc' : null);
      const base = (id && findCard(id)) || { name:o.name || '', type:'userchar', tier:toTier };
      const fromTier = o.fromTier || base.tier;
      const band = callupFxBand(toTier);
      const TL = CALLUP_FX_TL[band];
      const newC = Object.assign({}, base, { tier:toTier });
      const oldC = Object.assign({}, base, { tier:fromTier });
      const name = o.name || base.name || '';
      const stats = (Array.isArray(o.stats) ? o.stats : []).filter(s=>s && isFinite(+s.to));
      const row = s=>{
        const t = Math.round(+s.to), f = isFinite(+s.from) && s.from !== null ? Math.round(+s.from) : t, d = t - f;
        return `<div class="cux-row${s.cap ? ' cux-cap' : ''}"><span class="cux-k">${_cuxEsc(s.label)}</span>`
          + `<b class="cux-v" data-from="${f}" data-to="${t}">${f}</b>` + (d > 0 ? `<small class="cux-d">+${d}</small>` : '') + `</div>`;
      };
      const rings  = Array.from({length:TL.rings},  (_,i)=>`<i class="cux-ring r${i + 1}"></i>`).join('');
      const sparks = Array.from({length:TL.sparks}, (_,i)=>`<i class="cux-sp" style="--a:${(i * 360 / TL.sparks).toFixed(1)}deg;--d:${(i % 5) * 45}ms;--r:${150 + (i % 3) * 34}px"></i>`).join('');
      const motes  = band === 'top'
        ? Array.from({length:12}, (_,i)=>`<i class="cux-mote" style="--mx:${6 + (i * 83) % 88}%;--md:${((i * 0.37) % 2.6).toFixed(2)}s;--mt:${(2.6 + (i % 4) * 0.5).toFixed(1)}s"></i>`).join('')
        : '';
      el = document.createElement('div');
      el.id = 'callup-fx';
      el.className = 'cux-' + band;
      el.dataset.band = band;
      el.setAttribute('role', 'dialog');
      el.setAttribute('aria-modal', 'true');
      el.setAttribute('aria-label', `콜업 — ${name} ${fromTier} ▸ ${toTier}`);
      el.tabIndex = -1;
      el.style.setProperty('--cu-from', _cuxRgb(tierGlow(fromTier)));
      el.style.setProperty('--cu-to', _cuxRgb(tierGlow(toTier)));
      el.style.setProperty('--cu-to-bg', tierRawBg(toTier));
      el.style.setProperty('--cux-charge', (TL.burst - TL.charge) + 'ms');
      el.innerHTML =
          `<i class="cux-flash" aria-hidden="true"></i>`
        + (band === 'top' ? `<div class="cux-beams" aria-hidden="true"></div>` : '')
        + `<button type="button" class="cux-skip" aria-label="연출 건너뛰기">SKIP</button>`
        + `<div class="cux-stage" aria-hidden="true">`
        +   (band === 'top' ? `<div class="cux-aura">${motes}</div>` : '')
        +   `<i class="cux-glow cux-glow-from"></i><i class="cux-glow cux-glow-to"></i><i class="cux-burst"></i>${rings}`
        +   `<div class="cux-card"><div class="cux-face cux-old">${cardHTML(oldC)}</div>`
        +     `<div class="cux-face cux-new">${cardHTML(newC)}<i class="cux-sweep"></i></div></div>`
        +   sparks
        + `</div>`
        + `<div class="cux-banner">`
        +   `<div class="cux-kicker">CALL UP</div>`
        +   `<div class="cux-name">${_cuxEsc(name)}</div>`
        +   `<div class="cux-flow"><span class="cux-from">${_cuxEsc(fromTier)}</span><span class="cux-arrow" aria-hidden="true">▸</span><span class="cux-to">${_cuxEsc(toTier)}</span></div>`
        +   (o.note ? `<div class="cux-note">${_cuxEsc(o.note)}</div>` : '')
        + `</div>`
        + `<div class="cux-stats">${stats.map(row).join('')}</div>`
        + `<div class="cux-next" aria-hidden="true">탭하여 계속</div>`;
      document.body.appendChild(el);
      openedAt = performance.now();
      _callupFxEnd = finish;
      el.addEventListener('click', onClick);
      const sk = el.querySelector('.cux-skip'); if(sk) sk.addEventListener('click', onSkip);
      window.addEventListener('keydown', onKey, true);
      safety = setTimeout(finish, CALLUP_FX_SAFETY_MS);
      try{ el.focus({preventScroll:true}); }catch(e){}
      stage('in');
      if(reduce){ settle(true); el.classList.add('cux-settled'); sfx('tierup'); return; }
      const at = (ms, fn)=>{ timers.push(setTimeout(()=>{ if(done) return; try{ fn(); }catch(err){ try{ settle(false); }catch(_){ finish(); } } }, ms)); };
      at(TL.cue, ()=>{ try{ if(typeof BGM !== 'undefined' && (typeof BGM.isOn !== 'function' || BGM.isOn()) && BGM.cue('gachaPre')) cued = true; }catch(e){} });
      at(TL.charge, ()=>stage('charge'));
      at(TL.burst,  ()=>{ stage('burst'); sfx(band === 'lo' ? 'reveal' : 'rare'); });
      at(TL.banner, ()=>{ stage('banner'); sfx('tierup'); });
      at(TL.stats,  ()=>{ stage('stats'); countUp(TL.count); });
      at(TL.final,  ()=>settle(true));
    }catch(err){
      try{ console.error('[callup-fx]', err); }catch(e){}
      finish();
    }
  });
}

// 유저캐 콜업 — v234(25차): 등급 반영 · 저장을 **먼저** 끝내고 연출(playCallupFx)은 그 뒤 순수 그림으로 돈다.
//   옛 7단계 컷신은 연출 한가운데(5단계)에서 uc.tier 를 바꾸고 저장하지 않았다 — 연출 중 새로고침하면 콜업이 사라질 수 있었다.
//   before = 훈련 전 능력치(doTraining 의 beforeStats) — 연출의 능력치 카운트업이 '이번 훈련으로 오른 값' 을 보여 준다.
//   fromTier 를 넘기면 등급은 이미 반영 · 저장된 것으로 보고 연출만 한다(doTraining · 상한 갇힘 복구 _ucHealStuckCallup). 안 넘기면 여기서 반영 · 저장한 뒤 연출.
async function userCharCallupCutscene(before, fromTierDone){
  const uc = G.player.userChar;
  let fromTier, toTier;
  if(fromTierDone){ fromTier = fromTierDone; toTier = uc.tier; }
  else {
    fromTier = uc.tier; toTier = nextTier(uc.tier);
    if(!toTier) return;
    uc.tier = toTier;
    uc.expDef = 0; uc.expAtk = 0; uc.expSpd = 0;
    saveGame();
  }
  const oldHi = (TIER_RANGE[fromTier] || [0, 0])[1], newHi = (TIER_RANGE[toTier] || [0, 0])[1];
  try{ if(typeof renderCol === 'function') renderCol(); if(typeof updateLobby === 'function') updateLobby(); }catch(e){}
  const b = before || {};
  const was = k=>(typeof b[k] === 'number') ? b[k] : uc[k];
  await playCallupFx({ userChar:true, cardId:'uc', name:uc.name || G.player.name, fromTier, toTier, stats:[
    { label:'능력치 상한', from:oldHi, to:newHi, cap:true },
    { label:'방어력', from:was('def'), to:uc.def },
    { label:'공격력', from:was('atk'), to:uc.atk },
    { label:'주력',   from:was('spd'), to:uc.spd } ] });
}

// ════════════════════════════════ COLLECTION ════════════════════════════════
function filterCol(f,btn){
  G.colFilter=f; G.colTab=f;
  document.querySelectorAll('#s-col .col-tabs .pt-btn').forEach(b=>b.classList.remove('act'));
  if(btn) btn.classList.add('act');
  const g=$('col-grid'), it=$('col-items'), tr=$('col-teams'), tv=$('col-teams-view');
  if(g) g.style.display=''; if(it) it.style.display='none';
  if(tr) tr.style.display='';
  if(tv) tv.style.display='none';
  renderCol();
  playTabFx(g);
}
// v114: 구단 탭 — 8구단 카드 목록. 엠블럼·세트 효과·보유 현황을 한눈에 본다.
function showColTeamsTab(btn){
  G.colTab='teams';
  document.querySelectorAll('#s-col .col-tabs .pt-btn').forEach(b=>b.classList.remove('act'));
  if(btn) btn.classList.add('act');
  const g=$('col-grid'), it=$('col-items'), tr=$('col-teams'), tv=$('col-teams-view');
  if(g) g.style.display='none';
  if(it) it.style.display='none';
  if(tr) tr.style.display='none';
  if(tv){ tv.style.display=''; renderColTeamsTab(); playTabFx(tv); }
}
function renderColTeamsTab(){
  const el=$('col-teams-view'); if(!el) return;
  const ownedIds = new Set(G.collection.map(e=>e.cardId));
  el.innerHTML = TEAMS.map(t=>{
    const roster = ALL_CARDS.filter(c=>c.team===t.team_id);
    const own = roster.filter(c=>ownedIds.has(c.id)).length;
    const pct = roster.length? Math.round(own/roster.length*100):0;
    const adOn = G.player.adActive===t.team_id;
    const adHas = (G.player.adCards||[]).includes(t.team_id);
    return '<button type="button" class="tcard" style="--tc:'+t.color_primary+';--tct:'+teamTextColor(t.team_id)+'" onclick="openTeamInfo(\''+t.team_id+'\')">'
      + '<span class="tcard-em">'+teamEmblemHTML(t.team_id,133)+'</span>'
      + '<span class="tcard-b">'
      +   '<span class="tcard-h"><span class="tcard-n">'+t.name+'</span>'
      +     (adHas?'<span class="tcard-ad'+(adOn?' on':'')+'">AD</span>':'')+'</span>'
      +   '<span class="tcard-tag">'+t.tagline+'</span>'
      +   '<span class="tcard-eff">3세트 '+t.set_bonus_3.text.split(':')[0]+' · 5세트 '+t.set_bonus_5.text.split(':')[0]+'</span>'
      +   '<span class="tcard-bar"><span class="tcard-fill" style="width:'+pct+'%"></span></span>'
      +   '<span class="tcard-c">보유 '+own+' / '+roster.length+'장</span>'
      + '</span><span class="tcard-go">›</span></button>';
  }).join('');
}
// 구단 상세 → 도감의 해당 구단 필터로 이동
function goColTeam(teamId){
  G.colFilter='all'; G.colTeam=teamId; G.colTab='all';
  goScreen('col');
  filterCol('all', colTabByKey('all'));
}

// v112: 구단별 보기 — 전체/투수/타자 어느 탭에서도 함께 걸린다(교차 필터).
function filterColTeam(tid){
  G.colTeam = tid;
  renderCol();
  scrollChipIntoView('col-teams');
}
function renderColTeams(){
  const el=$('col-teams'); if(!el) return;
  if(!G.colTeam) G.colTeam='all';
  const typeOk = c => G.colFilter==='all' ? true : (G.colFilter==='pitcher' ? c.type==='pitcher' : c.type==='batter');
  const ownedIds = new Set(G.collection.map(e=>e.cardId));
  const chip = (tid,label,color)=>{
    const roster = ALL_CARDS.filter(c=> (tid==='all' || c.team===tid) && typeOk(c));
    const own = roster.filter(c=>ownedIds.has(c.id)).length;
    const on = G.colTeam===tid;
    return `<button type="button" class="tchip${on?' on':''}" onclick="filterColTeam('${tid}')" style="--tc:${color};--tct:${tid==='all'?color:teamTextColor(tid)}">`
         + `<span class="tchip-d"></span><span class="tchip-n">${label}</span>`
         + `<span class="tchip-c">${own}/${roster.length}</span></button>`;
  };
  el.innerHTML = chip('all','전체 구단','#8fb2d8') + TEAMS.map(t=>chip(t.team_id,t.name,t.color_primary)).join('');
}

// ════════════════════════════════ 굿즈샵 (v2.7) ════════════════════════════════
let _shopCat = 'stadium';   // stadium | costume | equip | misc
const SHOP_CATS = [ {key:'stadium',label:'경기장'}, {key:'uiTheme',label:'경기 UI'}, {key:'adcard',label:'AD카드'}, {key:'cheer',label:'치어리더'}, {key:'costume',label:'코스튬'}, {key:'equip',label:'장비'}, {key:'misc',label:'기타'} ];   // v255: 치어리더 · 의상 168종
// v112: 구단 AD카드 — 구매한 구단의 '단원증'. 덱에 유저캐릭터를 넣으면 그 구단 카드 1장으로
//   세트 카운트에 잡힌다(장착 1개만 유효). 소속·스탯이 바뀌는 것은 아니다.
const AD_CARD_PRICE = 15000;   // [추정] 덱 슬롯(5,000P)의 3배. 지표 확인 후 조정 대상.
/* v255: 준비 중이던 얼굴 · 헤어 · 야구공 칸은 상품이 없어 뺐다. 탭 = shop02 슬롯. */
const SHOP_SUBCATS = { costume:[['full','전신'],['hair','헤어스타일'],['cap','모자'],['face','안경'],['classic','반팔 유니폼'],['jacket','재킷']], equip:[['helmet','타격 헬멧'],['bat','배트'],['glove','글러브'],['catcher','포수 장비']] };
let _shopSub = { costume:'full', equip:'helmet' }, _shopClub = '';
const CHEER_PRICE = 8000;   // [추정] 치어리더 1명 = 같은 값. 경기 승리 250P 기준 30여 판 · 구장 4~5단계 사이. 지표 확인 후 조정 대상.
let _shopCache = new Map();
let _shopRevision = 0;
function ownsStadium(key){ return (G.player.ownedStadiums||[]).includes(key); }
// v129: 썸네일이 84×64 라 경기장 전경을 알아보기 어렵다. 탭하면 원본 비율로 크게 본다.
/* v240 [사용자 지시 31차] "썸네일이 너무 우글거린다 — 구장용 썸네일을 따로": 기본 그림(1000~2508 px)을 브라우저가 84 px 로 줄이던 것을
   전용 썸네일(84×64 의 1 · 2 · 3배 · tools/build_maps.py)로 바꿨다. 화면 밀도(확대 포함)에 맞는 장을 고른다 — 모자라게 고르지 않는다(올림). */
function stadThumbSrc(key){
  const m = (typeof C9_MAP_REG !== 'undefined' && C9_MAP_REG.maps) ? C9_MAP_REG.maps[key] : null;
  const t = m && m.thumb, d = Math.min(3, Math.max(1, Math.ceil((window.devicePixelRatio || 1) - 0.01)));
  return (t && t[d - 1]) || (STADIUMS[key] ? STADIUMS[key].src : '');
}
function _stadThumb(s,key){ return `<div class="shop-thumb stad-thumb" role="button" tabindex="0"`
  + ` onclick="event.stopPropagation();openStadiumPreview('${key}')"`
  + ` style="background-image:url('${stadThumbSrc(key)}')"><span class="stad-zoom">⤢</span></div>`; }

// 경기장 전경 확대 보기
function openStadiumPreview(key){
  const s = STADIUMS[key]; if(!s) return;
  closeStadiumPreview();
  const owned = ownsStadium(key), active = (G.player.stadium===key);
  const state = active ? '<span class="sp-state on">✓ 장착 중</span>'
              : owned  ? '<span class="sp-state">보유</span>'
                       : `<span class="sp-state buy">${s.price.toLocaleString()}P</span>`;
  const m=document.createElement('div');
  m.id='stadium-preview';
  m.innerHTML =
      '<div class="sp-box">'
    +   '<img class="sp-img" src="'+s.src+'" alt="">'
    +   '<div class="sp-meta"><div class="sp-name">'+s.step+'단계 · '+s.name+'</div>'+state+'</div>'
    +   parkPanelHTML(key)
    +   '<button class="sp-close" onclick="closeStadiumPreview()">닫기</button>'
    + '</div>';
  m.addEventListener('click', e=>{ if(e.target===m) closeStadiumPreview(); });
  document.body.appendChild(m);
}
/* v169: 파크 팩터 상세 패널.
   막대는 -2.5~+2.5 범위를 중앙 기준 좌우로 그린다(음수=투수 친화, 양수=타자 친화).
   숫자만 나열하면 의미가 안 읽히므로 항목명·부호·설명을 함께 붙인다. */
function parkPanelHTML(key){
  const pk = parkFactorOf(key);
  const MAX = 2.5;
  const bars = parkRows(pk).map(r=>{
    const w = Math.min(100, Math.abs(r.val)/MAX*50);          // 중앙에서 한쪽 최대 50%
    const side = r.val >= 0 ? 'pos' : 'neg';
    return '<div class="pk-row"><span class="pk-l">'+r.label+'</span>'
         + '<span class="pk-bar"><i class="'+side+'" style="width:'+w.toFixed(1)+'%"></i></span>'
         + '<span class="pk-v '+(r.val>0?'up':(r.val<0?'dn':''))+'">'
         + (r.val>0?'+':'')+r.val.toFixed(1)+'</span></div>';
  }).join('');
  return '<div class="pk-panel">'
    + '<div class="pk-h">파크 팩터 '+parkBadgeHTML(key)+'</div>'
    + '<div class="pk-bars">'+bars+'</div>'
    + '<p class="pk-d">'+(pk.desc||'기준이 되는 중립 구장입니다.')+'</p>'
    + '<p class="pk-n">양수는 타자에게, 음수는 투수에게 유리합니다. '
    +   '총 효과는 득점 기준 ±8% 안쪽으로 제한됩니다.</p>'
    + '</div>';
}

function closeStadiumPreview(){ const e=document.getElementById('stadium-preview'); if(e) e.remove(); }

function shopStateKey(cat){if(cat==='uiTheme') return window.C9Themes.shopKey();return `${cat}:${_shopSub[cat]||''}:${_shopClub}:${(G.player.cheer||[]).join(',')}:${(G.player.wearOwned||[]).length}:${JSON.stringify(G.player.wear||{})}:${_shopRevision}:${G.player.stadium}:${(G.player.ownedStadiums||[]).join(',')}:${Array.isArray(G.decks)?G.decks.length:0}:${(G.player.adCards||[]).join(',')}:${G.player.adActive||''}`;}
function openShop(){
  renderShopCats();
  const body=$('shop-body'), key=shopStateKey(_shopCat);
  if(!body || body.dataset.shopKey!==key) renderShopBody();
}
function renderShopCats(){
  const el=$('shop-cats'); if(!el) return;
  el.innerHTML = SHOP_CATS.map(c=>`<button class="pt-btn${c.key===_shopCat?' act':''}" onclick="shopCat('${c.key}',this)">${c.label}</button>`).join(''); if(window.TrialShop) TrialShop.mount();
}
function shopCat(key,btn){
  _shopCat=key;
  document.querySelectorAll('#shop-cats .pt-btn').forEach(b=>b.classList.remove('act'));
  if(btn) btn.classList.add('act');
  renderShopBody();
  playTabFx($('shop-body'));      // v119: 카테고리 전환 등장 효과
}
function buildShopBodyHTML(cat){
  if(cat==='uiTheme') return window.C9Themes.shopHTML();
  if(cat==='stadium'){
    // v169: 파크 팩터가 v167 부터 실제 판정에 반영되는데 어디에도 설명이 없었다.
    const head = `<div class="shop-note">경기장마다 <b>파크 팩터</b>가 다릅니다. 장착한 구장이 경기 판정에
      반영되어 <b>출루·장타·홈런</b> 확률이 조금씩 달라집니다. 승패를 좌우하지 않도록 총 효과는
      득점 기준 ±8% 안쪽으로 제한돼 있습니다. 썸네일을 누르면 전경과 상세 수치를 볼 수 있습니다.</div>`;
    return head + STADIUM_ORDER.map(k=>{
      const s=STADIUMS[k], owned=ownsStadium(k), active=(G.player.stadium===k);
      let btn;
      if(owned) btn = active ? `<span class="shop-own">✓ 장착중</span>`
                             : `<button class="shop-buy eq" onclick="equipStadiumFromShop('${k}')">장착</button>`;
      else      btn = `<button class="shop-buy" onclick="buyStadium('${k}')">${s.price.toLocaleString()}P</button>`;
      return `<div class="shop-card">${_stadThumb(s,k)}
        <div class="shop-info"><div class="shop-name">${s.step}단계 · ${s.name}</div>
        <div class="shop-sub">${s.price===0?'기본 제공':s.price.toLocaleString()+' 포인트'}</div>
        <div class="park-line">${parkBadgeHTML(k)}<span class="park-sum">${parkSummary(parkFactorOf(k))}</span></div>
        </div>${btn}</div>`;
    }).join('');
  }
  if(cat==='adcard'){
    const owned=G.player.adCards||[], act=G.player.adActive||null;
    const head = `<div class="shop-note">구단 AD카드를 장착하면 덱에 편성한 <b>유저캐릭터</b>가 해당 구단 카드 1장으로 계산됩니다. 세트 3장·5장 달성에 쓸 수 있고, 장착은 한 번에 하나만 유효합니다.</div>`;
    return head + TEAMS.map(t=>{
      const has=owned.includes(t.team_id), on=(act===t.team_id);
      let btn;
      if(!has)     btn=`<button class="shop-buy" onclick="buyAdCard('${t.team_id}')">${AD_CARD_PRICE.toLocaleString()}P</button>`;
      else if(on)  btn=`<button class="shop-buy off" onclick="toggleAdCard('${t.team_id}')">해제</button>`;
      else         btn=`<button class="shop-buy eq" onclick="toggleAdCard('${t.team_id}')">장착</button>`;
      return `<div class="shop-card"><div class="ad-thumb" style="--tc:${t.color_primary}"></div>
        <div class="shop-info"><div class="shop-name">${t.name} AD카드</div>
        <div class="shop-sub">${on?'✓ 장착 중 · ':(has?'보유 · ':'')}${t.set_bonus_3.text}</div></div>${btn}</div>`;
    }).join('');
  }
  if(cat==='misc'){
    ensureDeckSystem();
    const owned=G.decks.length, full=owned>=3, next=owned+1;
    const btn=full?`<button class="shop-buy done" disabled>보유 완료</button>`:`<button class="shop-buy" onclick="buyDeckSlot()">5,000P</button>`;
    return `<div class="shop-card"><div class="deck-slot-thumb"></div>
      <div class="shop-info"><div class="shop-name">덱 슬롯 추가</div>
      <div class="shop-sub">새로운 선수 조합을 저장할 수 있는 덱 ${next>3?'':next} 슬롯 · 현재 ${owned}/3개</div></div>${btn}</div>`;
  }
  if(cat==='cheer'){
    const own=(typeof c9CheerOwned==='function')?c9CheerOwned():[];
    const head=`<div class="shop-note">치어리더는 <b>경기장 응원석</b>에 서고, 프로필에서 <b>메인 캐릭터</b>로 고를 수 있습니다. 산 순서대로 뒷열 가운데 → 앞열 2명 → 뒷열 양끝에 섭니다.</div>`;
    const traits=['열혈 주장','장난꾸러기','차분한 전략가'];
    const cards=[0,1,2].map(k=>{
      const has=own.includes(k), main=has&&typeof Hero9!=='undefined'&&Hero9.current()===k;
      const btn=!has?`<button class="shop-buy" onclick="buyCheer(${k})">${CHEER_PRICE.toLocaleString()}P</button>`
               :main?`<span class="shop-own">✓ 메인</span>`:`<button class="shop-buy eq" onclick="cheerToMain(${k})">메인에 세우기</button>`;
      return `<div class="shop-card"><canvas class="cheer-thumb" width="88" height="88" data-cheer="${k}"></canvas>
        <div class="shop-info"><div class="shop-name">치어리더 ${CHEER_NAMES[k]}</div>
        <div class="shop-sub">${has?`보유 · 응원석 ${own.indexOf(k)+1}번째`:traits[k]}</div></div>${btn}</div>`;
    }).join('');
    return head+`<div class="shop-grid">${cards}</div>`;
  }
  const subs=SHOP_SUBCATS[cat]||[], sub=_shopSub[cat]||subs[0][0];
  const eq=wearEquipped(), clubs=[...new Map(WEAR_PRODUCTS.map(p=>[p[1],p[2]])).entries()];
  const list=WEAR_PRODUCTS.filter(p=>p[6]===sub&&(!_shopClub||p[1]===_shopClub)).map(r=>wearProduct(r[0]));
  const note=cat==='costume'
    ? `<div class="shop-note">반팔 유니폼과 재킷은 <b>팀 전체</b>에 적용됩니다. 모자는 따로 바꿀 수 있습니다. 전신 코스튬을 입은 선수는 코스튬이 우선합니다.</div>`
    : `<div class="shop-note">구단 장비는 <b>상의 착용 시</b> 적용됩니다. 배트·글러브·포수 장비의 전체 탭에서는 상의 없이도 포지션 장비를 무료로 써 볼 수 있습니다.${eq.top?'':' <b>지금은 상의가 없습니다.</b>'}</div>`;
  const tabs=`<div class="shop-subtabs">${subs.map(([k,l])=>`<button type="button" class="shop-subtab${k===sub?' act':''}" onclick="shopSub('${cat}','${k}')">${l}</button>`).join('')}</div>
    `;
  if(cat==='costume' && ['full','hair','face'].includes(sub))return TrialShop.costumes(tabs,sub);
  const withClubs=tabs+`<div class="shop-clubs"><button type="button" class="shop-club${_shopClub?'':' act'}" onclick="shopClub('')">전체</button>${clubs.map(([id,n])=>`<button type="button" class="shop-club${_shopClub===id?' act':''}" onclick="shopClub('${id}')">${n}</button>`).join('')}</div>`;
  const cards=list.map(p=>{
    const has=wearOwned(p.id), on=eq[p.eq]===p.id, price=wearPrice(p.id);
    const btn=!has?`<button class="shop-buy" onclick="buyWear('${p.id}')">${price.toLocaleString()}P</button>`
             :on?`<button class="shop-buy off" onclick="equipWear('${p.id}',false)">해제</button>`
             :`<button class="shop-buy eq" onclick="equipWear('${p.id}',true)">장착</button>`;
    return `<div class="shop-card wear-card" data-product="${p.id}"><img class="wear-ic" alt="" src="${WEAR_ICONS[p.id]}" width="64" height="64">
      <div class="shop-info"><div class="shop-name">${p.name}</div>
      <div class="shop-sub">${on?'✓ 장착 중 · ':(has?'보유 · ':'')}${p.clubName} · ${p.edition}</div></div>${btn}</div>`;
  }).join('');
  return (sub==='cap'?TrialShop.capNote():note)+withClubs+TrialShop.equipment(cat,sub,_shopClub)+`<div class="shop-grid">${cards}</div>`;
}
function shopSub(cat,k){_shopSub[cat]=k;renderShopBody();}
function shopClub(id){_shopClub=id;renderShopBody();}
function buyCheer(k){
  if(!Array.isArray(G.player.cheer)) G.player.cheer=[];
  if(G.player.cheer.includes(k)) return;
  const name=CHEER_NAMES[k];
  if(G.player.points < CHEER_PRICE){ gameToast('포인트 부족', `필요 ${CHEER_PRICE.toLocaleString()}P\n보유 ${G.player.points.toLocaleString()}P`, '#ff6b6b'); return; }
  gameConfirm('치어리더 영입', `${name}\n${CHEER_PRICE.toLocaleString()}P에 영입하시겠습니까?`, ()=>{
    Api.purchase('cheer:'+k, CHEER_PRICE).then(r=>{
      if(!r.ok){ gameToast('구매 실패', r.message, '#ff6b6b'); return; }
      if(!G.player.cheer.includes(k)) G.player.cheer.push(k);
      saveGame(); invalidateShopCache(); renderShopBody(true);
      if(typeof updateLobby==='function') updateLobby();
      gameToast('영입 완료', `${name}${typeof josa==='function'?josa(name,'이','가'):'이(가)'} 응원석에 섭니다.\n'메인에 세우기'로 로비에도 세울 수 있습니다.`);
    });
  }, '영입');
}
function cheerToMain(k){ if(typeof Hero9==='undefined'||!c9CheerOwned().includes(k)) return; Hero9.select(k); invalidateShopCache(); renderShopBody(true); }
function buyWear(id){
  const p=wearProduct(id); if(!p||wearOwned(id)) return;
  const price=wearPrice(id);
  if(G.player.points < price){ gameToast('포인트 부족', `필요 ${price.toLocaleString()}P\n보유 ${G.player.points.toLocaleString()}P`, '#ff6b6b'); return; }
  gameConfirm('의상 구매', `${p.name}\n${price.toLocaleString()}P에 구매하시겠습니까?`, ()=>{
    Api.purchase('wear:'+id, price).then(r=>{
      if(!r.ok){ gameToast('구매 실패', r.message, '#ff6b6b'); return; }
      if(!Array.isArray(G.player.wearOwned)) G.player.wearOwned=[];
      if(!G.player.wearOwned.includes(id)) G.player.wearOwned.push(id);
      saveGame(); invalidateShopCache(); renderShopBody(true);
      if(typeof updateLobby==='function') updateLobby();
      gameToast('구매 완료', `${p.name}\n'장착'을 누르면 경기에서 입습니다.`);
    });
  }, '구매');
}
function equipWear(id,on){
  const p=wearProduct(id); if(!p||!wearOwned(id)) return;
  G.player.wear=Object.assign({}, G.player.wear||{});
  if(on) G.player.wear[p.eq]=id; else if(G.player.wear[p.eq]===id) delete G.player.wear[p.eq];
  saveGame(); invalidateShopCache(); renderShopBody(true);
  C9Wear.refresh();
}
function renderShopBody(force=false){
  const el=$('shop-body'); if(!el) return;
  const key=shopStateKey(_shopCat);
  let markup=!force?_shopCache.get(key):null;
  if(!markup){markup=buildShopBodyHTML(_shopCat);_shopCache.set(key,markup);}
  el.innerHTML=markup;
  if(typeof Hero9!=='undefined') el.querySelectorAll('canvas[data-cheer]').forEach(c=>Hero9.thumb(c,+c.dataset.cheer));   // v255
  el.dataset.shopCat=_shopCat;
  el.dataset.shopKey=key; if(window.TrialShop) TrialShop.mount();
}
function invalidateShopCache(){_shopRevision++;_shopCache.clear();}
// v112: AD카드 구매 / 장착 토글
function buyAdCard(teamId){
  const t=teamById(teamId); if(!t) return;
  if((G.player.adCards||[]).includes(teamId)){ toggleAdCard(teamId); return; }
  if(G.player.points<AD_CARD_PRICE){
    gameToast('포인트 부족',`필요 ${AD_CARD_PRICE.toLocaleString()}P\n보유 ${G.player.points.toLocaleString()}P`,'#ff6b6b'); return;
  }
  gameConfirm(t.name+' AD카드',`${AD_CARD_PRICE.toLocaleString()}P에 구매하시겠습니까?\n\n덱에 편성한 유저캐릭터가 ${t.name} 카드 1장으로 계산됩니다.`,()=>{
    Api.purchase('adcard:'+teamId, AD_CARD_PRICE).then(r=>{
      if(!r.ok){ gameToast('구매 실패', r.message, '#ff6b6b'); return; }
      if(!Array.isArray(G.player.adCards)) G.player.adCards=[];
      G.player.adCards.push(teamId);
      G.player.adActive=teamId;                 // 첫 구매는 바로 장착
      saveGame(); invalidateShopCache();
      renderShopBody(true);
      gameToast('구매 완료',`${t.name} AD카드를 장착했습니다.`,'#22c55e');
    });
  },'구매');
}
function toggleAdCard(teamId){
  if(!(G.player.adCards||[]).includes(teamId)) return;
  G.player.adActive = (G.player.adActive===teamId) ? null : teamId;
  saveGame(); invalidateShopCache(); renderShopBody(true);
  if(typeof updateTeamSetPanel==='function'){ try{ updateTeamSetPanel(); }catch(e){} }
  const t=teamById(teamId);
  gameToast(G.player.adActive?'장착 완료':'해제 완료',
    G.player.adActive?`${t.name} AD카드를 장착했습니다.`:`${t.name} AD카드를 해제했습니다.`, '#7a90b0');
}

function buyDeckSlot(){
  ensureDeckSystem();
  if(G.decks.length>=3){gameToast('보유 완료','현재 사용할 수 있는 덱 슬롯을 모두 보유하고 있습니다.','#7a90b0');return;}
  const price=5000;
  if(G.player.points<price){gameToast('포인트 부족',`필요 ${price.toLocaleString()}P\n보유 ${G.player.points.toLocaleString()}P`,'#ff6b6b');return;}
  const slotNo=G.decks.length+1;
  gameConfirm('덱 슬롯 구매',`덱 ${slotNo} 슬롯을 ${price.toLocaleString()}P에 구매하시겠습니까?`,()=>{
    Api.purchase('deckslot:'+slotNo, price).then(r=>{
    if(!r.ok){ gameToast('구매 실패', r.message, '#ff6b6b'); return; }
    G.decks.push(Object.assign({id:'deck'+slotNo,name:'덱 '+slotNo,unlocked:true},cloneDeckShape()));
    saveGame();
    invalidateShopCache();
    if(typeof updateLobby==='function')updateLobby();
    renderShopBody(true);
    gameToast('구매 완료',`덱 ${slotNo} 슬롯이 추가되었습니다.\n덱 설정에서 새로운 조합을 편성할 수 있습니다.`,'#22c55e');
    });
  },'구매');
}

function prewarmShop(){
  try{const key=shopStateKey('stadium');if(!_shopCache.has(key))_shopCache.set(key,buildShopBodyHTML('stadium'));}catch(e){ /* 사전 캐시는 최적화일 뿐 — 실패해도 렌더 시점에 다시 만든다 */ }
}
if('requestIdleCallback' in window)requestIdleCallback(prewarmShop,{timeout:1200});else setTimeout(prewarmShop,300);

// 커스텀 확인/알림 모달 (웹뷰에서 네이티브 confirm/alert 이 차단되는 환경 대응)
// v119: 확인 다이얼로그 톤 통일.
//  기존엔 골드 테두리 + 골드/주황 버튼(구버전 톤)이라 로비·덱·상점의 파란 카드 UI 와 겉돌았다.
//  카드 그라디언트 배경 + 파란 primary 버튼 + 고스트 취소 버튼으로 맞춘다.
function gameConfirm(title, msg, onYes, yesLabel){
  const m=document.createElement('div');
  m.className='gdlg-wrap';
  m.innerHTML=`<div class="gdlg">
    <div class="gdlg-t">${title}</div>
    <div class="gdlg-m">${msg}</div>
    <div class="gdlg-row">
      <button id="gc-no" class="gdlg-btn ghost">취소</button>
      <button id="gc-yes" class="gdlg-btn primary">${yesLabel||'확인'}</button>
    </div></div>`;
  document.body.appendChild(m);
  m.querySelector('#gc-no').onclick=()=>closeModalFx(m);
  m.querySelector('#gc-yes').onclick=()=>{ closeModalFx(m); if(onYes) onYes(); };
}
// v119: 토스트도 같은 톤으로. 상태색(성공 초록 / 실패 빨강)은 정보 전달 기능이라
//  테두리 대신 상단 액센트 바와 제목 색으로 남긴다.
function gameToast(title, msg, color){
  const c=color||'#22c55e';
  const m=document.createElement('div');
  m.className='gdlg-wrap';
  m.innerHTML=`<div class="gdlg" style="--acc:${c}">
    <div class="gdlg-acc"></div>
    <div class="gdlg-t" style="color:${c}">${title}</div>
    <div class="gdlg-m">${msg||''}</div>
    <div class="gdlg-row"><button class="gdlg-btn primary">확인</button></div>
  </div>`;
  document.body.appendChild(m);
  m.querySelector('button').onclick=()=>closeModalFx(m);
}
function buyStadium(key){
  const s=STADIUMS[key]; if(!s||ownsStadium(key)) return;
  if(G.player.points < s.price){ gameToast('포인트 부족', `필요 ${s.price.toLocaleString()}P\n보유 ${G.player.points.toLocaleString()}P`, '#ff6b6b'); return; }
  gameConfirm('경기장 구매', `${s.name}\n${s.price.toLocaleString()}P에 구매하시겠습니까?`, ()=>{
    Api.purchase('stadium:'+key, s.price).then(r=>{
    if(!r.ok){ gameToast('구매 실패', r.message, '#ff6b6b'); return; }
    G.player.ownedStadiums.push(key);
    saveGame();
    invalidateShopCache();
    if(typeof updateLobby==='function') updateLobby();
    renderShopBody();
    gameToast('구매 완료', `${s.name}\n도감 > 보유 아이템에서 장착하세요.`);
    });
  }, '구매');
}
function equipStadiumFromShop(key){ setStadium(key); saveGame(); invalidateShopCache(); renderShopBody(true); }

// ── 도감 '보유 아이템' 탭 ──
function showColItems(btn){
  G.colTab='items';
  document.querySelectorAll('#s-col .col-tabs .pt-btn').forEach(b=>b.classList.remove('act'));
  if(btn) btn.classList.add('act');
  const g=$('col-grid'), it=$('col-items'), tr=$('col-teams'), tv=$('col-teams-view');
  if(g) g.style.display='none';
  if(tr) tr.style.display='none';
  if(tv) tv.style.display='none';
  playTabFx(it);
  if(it){ it.style.display=''; renderColItems(); }
}
function renderColItems(){
  const it=$('col-items'); if(!it) return;
  const owned=(G.player.ownedStadiums||[]);
  const stads = STADIUM_ORDER.filter(k=>owned.includes(k)).map(k=>{
    const s=STADIUMS[k], active=(G.player.stadium===k);
    let btn;
    if(active) btn = (k==='empty') ? `<span class="shop-own">✓ 장착중</span>`
                                   : `<button class="shop-buy off" onclick="toggleEquipStadium('${k}')">해제</button>`;
    else       btn = `<button class="shop-buy eq" onclick="toggleEquipStadium('${k}')">장착</button>`;
    // v169: _stadThumb(s) 로 key 를 빠뜨려 openStadiumPreview('undefined') 가 즉시 return 했다.
    //   → 도감 보유 아이템에서 구장을 눌러도 아무것도 뜨지 않던 버그.
    return `<div class="shop-card">${_stadThumb(s,k)}
      <div class="shop-info"><div class="shop-name">${s.step}단계 · ${s.name}</div>
      <div class="shop-sub">${active?'현재 경기장':'보유'}</div>
      <div class="park-line">${parkBadgeHTML(k)}<span class="park-sum">${parkSummary(parkFactorOf(k))}</span></div>
      </div>${btn}</div>`;
  }).join('');
  it.innerHTML = `<div class="item-sec">🏟️ 경기장</div>${stads}
    <div class="item-soon">코스튬 · 장비는 추후 추가됩니다</div>`;
}
function toggleEquipStadium(key){
  if(G.player.stadium===key) setStadium('empty');   // 해제 → 기본(공터)
  else setStadium(key);
  renderColItems();
}

function renderCol(){
  /* v223: 상단 배경의 '수집 현황 n / 전체' 칩 — 화면이 열려 있는 동안 보유 수가 바뀌어도(훈련 재료 소모 등) 그릴 때마다 맞춘다 [검토] */
  if($('col-total')) $('col-total').textContent = G.collection.length;
  if($('col-max')) $('col-max').textContent = ALL_CARDS.filter(c=>c.type!=='userchar').length;
  const grid=$('col-grid');
  const _tr=$('col-teams');                       // v112: 화면 진입·필터 변경 어느 경로로 와도 칩을 갱신
  if(_tr){ _tr.style.display=''; renderColTeams(); }
  let cards = G.collection.map(c=>{ const b=findCard(c.cardId); return b?{...b,count:c.count}:null; }).filter(Boolean);   // v113: 미상 id 는 'undefined' 카드로 그려졌다
  if(G.colFilter!=='all'){
    cards = cards.filter(c=> G.colFilter==='pitcher' ? c.type==='pitcher' : c.type==='batter');
  }
  if(G.colTeam && G.colTeam!=='all'){          // v112: 구단별 보기(전체/투수/타자와 교차 적용)
    cards = cards.filter(c=> c.team===G.colTeam);
  }
  cards.sort((a,b)=>{
    // v2.4: 등급(높은 등급 우선) + 능력치(높은 능력치 우선)
    const tDiff = tierRank(b.tier) - tierRank(a.tier);
    if(tDiff !== 0) return tDiff;
    const aStat = a.type==='pitcher' ? a.def : (a.atk + a.spd);
    const bStat = b.type==='pitcher' ? b.def : (b.atk + b.spd);
    return bStat - aStat;
  });
  // v2.4: 유저캐를 상단 고정 슬롯으로
  // 유저캐는 무소속이라 구단 필터가 걸리면 숨긴다(AD카드는 세트 카운트용이지 소속 변경이 아니다)
  const ucHtml = (G.colFilter==='all' && (!G.colTeam || G.colTeam==='all')) ? cardHTML(G.player.userChar, 1, {onclick:"openCardDetail('uc')"}) : '';
  if(cards.length===0 && !ucHtml){
    grid.innerHTML=emptyState('🃏','보유한 카드가 없습니다','카드 뽑기에서 선수를 영입해 보세요.');
    return;
  }
  // 도감에서는 카드 클릭 시 상세 모달 (훈련 진입 가능)
  const cardsHtml = cards.map(c=> cardHTML(c, c.count, {onclick:`openCardDetail('${c.id}')`})).join('');
  grid.innerHTML = ucHtml + cardsHtml;
}

// 포지션별 도트 스프라이트(카드 일러스트용) — 경기 아틀라스에서 idle 프레임을 잘라 dataURL 캐시
const POS_SPRITE = {};
function buildPosSprites(){
  setupSprites();
  const map = {'투수':'p_idle','타자':'b_idle'};
  for(const pos in map){
    const seq = SPRITE_FR[map[pos]];
    if(!seq || !seq.length) continue;
    const fr = DOT9.on ? packFrame(pos==='투수'?'pitcher_anchor.DOWN.00':'batter_anchor.DOWN.00') : seq[0], img=packTexture(fr);   // v267
    if(!img?.complete||!img.naturalWidth)return false;
    const cv = document.createElement('canvas');
    cv.width = fr.w; cv.height = fr.h;
    const cx = cv.getContext('2d');
    cx.imageSmoothingEnabled = false;
    cx.drawImage(img, fr.x, fr.y, fr.w, fr.h, 0, 0, fr.w, fr.h);
    try{ POS_SPRITE[pos] = cv.toDataURL(); }catch(e){ return false; }
  }
  POS_SPRITE._ready = true;
  return true;
}
// 카드 일러스트 스프라이트 (카드용: .cspr 클래스)
function cardSprite(c){
  if(c.type==='userchar' && typeof ucPortraitSrc==='function')   // v223: 유저캐 전용 포트레이트 — 투수/타자 중 능력이 높은 쪽(01-portraits.js ucRole)
    return `<img src="${ucPortraitSrc(c)}" class="cspr por uc" data-ucrole="${ucRole(c)}" alt="">`;
  const por = (c.type!=='userchar' && typeof portraitSrc==='function') ? portraitSrc(c.id) : null;   // v221: 선수별 포트레이트(01-portraits.js)
  if(por) return `<img src="${por}" class="cspr por" alt="">`;
  if(!POS_SPRITE._ready) buildPosSprites();
  const isP=c.type==='pitcher', isUC=c.type==='userchar';
  const posKey = isP?'투수':(isUC?'타자':c.pos);
  const spr = POS_SPRITE[posKey];
  return spr ? `<img src="${spr}" class="cspr" alt="">` : '';   // v222 [사용자 지시 4] 카드에 별 없음 — 스프라이트를 못 만들면 비워 둔다(옛 폴백은 '⭐')
}
// 상세/모달용 큰 스프라이트
function cardSpriteImg(c, h){
  const por = (c.type!=='userchar' && typeof portraitSrc==='function') ? portraitSrc(c.id) : null;   // v221
  if(por) return `<img src="${por}" class="cspr por" alt="" style="height:${h||54}px;width:auto;margin:0;object-fit:contain;image-rendering:auto;display:inline-block;filter:drop-shadow(2px 2px 0 rgba(0,0,0,.45))">`;
  if(!POS_SPRITE._ready) buildPosSprites();
  const isP=c.type==='pitcher', isUC=c.type==='userchar';
  const posKey = isP?'투수':(isUC?'타자':c.pos);
  const spr = POS_SPRITE[posKey];
  if(spr) return `<img src="${spr}" alt="" style="height:${h||54}px;width:auto;image-rendering:pixelated;display:inline-block;filter:drop-shadow(2px 2px 0 rgba(0,0,0,.45))">`;
  return `<span style="font-size:${Math.round((h||54)*0.8)}px;line-height:1">${c.em||'⭐'}</span>`;
}

function cardHTML(c,count,opts){
  opts = opts || {};
  const isP = c.type==='pitcher';
  const isUC = c.type==='userchar';
  if(isP) ensureRepertoire(c);   // 구종 데이터는 상세 팝업·경기가 쓴다(v222: 카드 면에는 안 그린다)
  const emInner = cardSprite(c);
  // v217: 보유 수 배지 — 위치·모양은 CSS(.cd-count)가 맡는다(v222: 좌상단 링 안쪽).
  const countBadge = count && count>1 ? `<div class="cd-count">×${count}</div>` : '';
  const cardClass = isP?'p':(isUC?'uc':'b');
  const posLabel = isP?'투수':(isUC?'유저캐릭터':c.pos);
  const dimCls = opts.dim ? ' dim' : '';
  const clickAttr = opts.onclick ? ` onclick="${opts.onclick}"` : '';
  const curStyle = opts.onclick ? ';cursor:pointer' : '';
  /* v222 [사용자 지시] 카드 키트(첨부) — 레이어: 구단×등급 배경(.cd-bg) → 포트레이트(.em>img) → 하단 가독성 셰이드(.cd-shade)
       → 등급 프레임(.cd-frame) → 이름(좌하단 .nm) · 구단 심볼(우하단 .cd-club). 경로는 34-v222-kitmap.css(data-cteam × data-cskin).
     "카드 이미지에 표시되는 것은 좌하단에 이름, 우하단에 구단아이콘, 등급은 테두리가 표시해주니 제거." —
       등급 배지(.tier-b)·포지션(.pos)·능력치 행(.stats)·구종 칩은 카드 면에서 뺐다(상세 팝업 .cdm-* 가 보여 준다). 별 표시 없음(지시 4).
     유저캐릭터(구단 없음): 29-v217 의 등급 배경 폴백 + 심볼 없음 + 도트 스프라이트. data-cpos/title 은 접근성·검출기용. */
  const tm = c.team ? (typeof teamById==='function' ? teamById(c.team) : null) : null;
  const clubMark = c.team ? `<i class="cd-club" role="img" aria-label="${tm ? tm.name : c.team}" style="--club:${teamColor(c.team)}"></i>` : '';
  /* 이름 글자 크기 맞춤: 가장 긴 낱말의 글자 폭 합(한글 1 · 그 밖 .6) — CSS 가 57cqw ÷ --nw 로 한 줄에 넣는다(33-v222-cards.css ②). */
  const nmW = Math.max(1, ...String(c.name||'').split(/\s+/).map(w=>[...w].reduce((a,ch)=>a + (/[\u3131-\uD79D\u4E00-\u9FFF]/.test(ch) ? 1 : 0.6), 0)));
  const nmC = Math.max(1, String(c.name||'').trim().split(/\s+/).filter(Boolean).length);   // v225: 낱말 수 — 덱 필드의 카드가 이름을 키울 때 줄 수의 상한으로 쓴다(38-v225.css ④)
  return `<div class="card ${cardClass}${dimCls}" data-cid="${c.id||''}" data-ctype="${c.type||''}" data-cteam="${c.team||''}" data-ctier="${c.tier||''}" data-cskin="${tierAssetKey(c.tier)}" data-cpos="${posLabel}" title="${c.name} · ${posLabel} · ${c.tier||''}"${clickAttr} style="${cardBodyStyle(c.tier)}${curStyle}">
    <i class="cd-bg" aria-hidden="true"></i>
    <div class="em">${emInner}</div>
    <i class="cd-shade" aria-hidden="true"></i>
    <i class="cd-frame" aria-hidden="true"></i>
    <div class="nm" style="--nw:${nmW.toFixed(1)};--nc:${nmC}">${c.name}</div>
    ${clubMark}
    ${countBadge}
  </div>`;
}

// ════════════════════════════════ GACHA ════════════════════════════════
let lastGachaUseAd=false;
let lastGachaCount=1;
// 기획서 기준 가챠 확률표 (GACHA_PROB) — 등급명·등급색으로 표시
function renderGachaRates(){
  const el = document.getElementById('gacha-rate-rows');
  if(!el) return;
  const tiers = Object.keys(GACHA_PROB).sort((a,b)=> tierRank(a)-tierRank(b));
  let html = tiers.map(t=>`<div class="gr-row"><span style="${tierTextStyle(t)}">${t}</span><strong style="${tierTextStyle(t)}">${GACHA_PROB[t]}%</strong></div>`).join('');
  // v167: 누적 마일스톤 진행 — 해금 전에는 목표를, 해금 후에는 현재 확률을 공시한다.
  const total = (G.player && G.player.gachaTotal) || 0;
  const rate  = gachaMilestoneRate(total);
  const remain= gachaMilestoneRemain(total);
  if(rate > 0){
    html += `<div class="gr-row gr-ms"><span style="${tierTextStyle(GACHA_MILESTONE.tier)}">${GACHA_MILESTONE.tier} <small>해금</small></span>`
          + `<strong style="${tierTextStyle(GACHA_MILESTONE.tier)}">${rate}%</strong></div>`;
  }
  html += `<div class="gr-note">누적 뽑기 <b>${total.toLocaleString()}</b>회`
        + (remain > 0
            ? ` · ${remain}회 더 뽑으면 ${GACHA_MILESTONE.tier} 확률 ${rate>0?'상승':'해금'}`
            : ` · ${GACHA_MILESTONE.tier} 확률 상한(${GACHA_MILESTONE.cap}%) 도달`)
        + `</div>`;
  el.innerHTML = html;
}

// 공시표(GACHA_PROB)를 그대로 누적확률로 사용해 등급을 추첨한다.
function rollGachaTier(){
  // v167: 누적 개봉 마일스톤. 100회마다 퓨처스 등급이 아주 낮은 확률로 섞인다.
  //   공시표(GACHA_PROB)는 건드리지 않고, 마일스톤 확률만 위에 얹는다.
  //   ⚠ 실서비스에서는 이 추첨이 서버에서 이뤄져야 한다(확률 공시 의무 + 조작 방지).
  const bonus = gachaMilestoneRate((G.player && G.player.gachaTotal) || 0);
  if(bonus > 0 && Math.random()*100 < bonus){
    const pool = ALL_CARDS.filter(c=>c.tier===GACHA_MILESTONE.tier && c.type!=='userchar');
    if(pool.length) return GACHA_MILESTONE.tier;   // 해당 등급 카드가 실제로 존재할 때만
  }
  const keys = Object.keys(GACHA_PROB);
  const total = keys.reduce((a,k)=>a+GACHA_PROB[k],0) || 100;
  let r = Math.random()*total;
  for(const k of keys){ r -= GACHA_PROB[k]; if(r < 0) return k; }
  return keys[0];
}

// v89: 카드 1장 추첨 — Api(LocalBackend)가 호출한다. 서버 전환 시 이 함수는 서버로 옮겨진다.
function rollGachaCard(){
  const tier = rollGachaTier();
  const isPitcher = Math.random()<0.35;
  let pool = (isPitcher ? PITCHERS : BATTERS).filter(c=>c.tier===tier);
  if(!pool.length) pool = (isPitcher ? PITCHERS : BATTERS).filter(c=>c.tier==='캐치볼러');
  const card = choice(pool);
  return card ? card.id : null;
}

// v104: 뽑기 대기 문구. 좋은 선수가 오길 바라는 팬들의 실제 말투를 빌렸다.
const GACHA_HYPE = [
  '제발 이번엔 하나만 걸려라…',
  '우리 팀 프런트 일 좀 하자',
  '옆집은 1픽인데 우리는…',
  '이번 지명은 대박이라던데',
  '캐치볼러는 그만… 제발…',
  '스카우트팀 이번엔 믿는다',
  '어차피 우승은 우리 팀',
  '이번엔 진짜 물건이래요',
  '영입 안 하면 나 탈퇴함',
  '기대 안 함… 안 한다고…'
];

// v101: 카드가 나오기 전 재생되는 연출.
//   카드팩이 흔들리다 빛이 터지고, 그 뒤에 결과 화면으로 넘어간다.
//   결과 자체는 이미 서버(또는 LocalBackend)에서 확정된 뒤라 연출은 순수 시각 효과다.
function playGachaPreFx(count){
  return new Promise(resolve=>{
    const reduce = c9Reduced();
    if(reduce){ resolve(); return; }
    const old = document.getElementById('gacha-pre'); if(old) old.remove();
    const el = document.createElement('div');
    el.id = 'gacha-pre';
    // v103: 기대감을 주는 다단 연출.
    //   ① 어두워지며 회전 광선이 돌기 시작 → ② 카드 3장이 뒤에서 모여들며 겹침
    //   → ③ 흔들림·발광이 점점 강해짐 → ④ 링 3겹 + 파티클 + 화면 플래시로 폭발
    // v104: 트레이드·드래프트 때 팬들이 쓰는 유머러스한 기대 문구 5종 랜덤
    const line = GACHA_HYPE[Math.floor(Math.random()*GACHA_HYPE.length)];
    const spark = Array.from({length:14}, (_,i)=>
      '<span class="gp-sp" style="--a:' + (i*(360/14)) + 'deg;--d:' + (i%5*90) + 'ms"></span>').join('');
    el.innerHTML =
        '<div class="gp-beams"></div><div class="gp-pulse"></div>'
      + '<div class="gp-txt">' + (count === 10 ? '10연속 스카우트' : '스카우트') + '</div>'
      + '<div class="gp-stage">'
      +   '<img class="gp-back gp-b3" src="assets/opening-card-back.webp" alt="">'
      +   '<img class="gp-back gp-b2" src="assets/opening-card-back.webp" alt="">'
      +   '<div class="gp-pack"><img class="gp-back gp-b1" src="assets/opening-card-back.webp" alt="">'
      +     '<span class="gp-glow"></span><span class="gp-burst"></span></div>'
      +   '<span class="gp-ring r1"></span><span class="gp-ring r2"></span><span class="gp-ring r3"></span>'
      +   spark
      + '</div>'
      + '<div class="gp-sub">' + line + '</div>'
      + '<div class="gp-skip">화면을 누르면 건너뜁니다</div>';
    document.body.appendChild(el);
    // v140: 프리FX 연출과 타이밍이 맞는 큐 스코어를 건다(0/980/1460·1540·1620/2150ms).
    try{ if(typeof BGM!=='undefined') BGM.cue('gachaPre'); }catch(e){}
    // v113: 연출 스킵 — 화면 아무 곳이나 누르면 즉시 결과로 넘어간다(반복 뽑기 피로 완화).
    let done=false;
    const finish=()=>{
      if(done) return; done=true;
      clearTimeout(tid);
      try{ if(typeof BGM!=='undefined') BGM.start('lobby'); }catch(e){}   // v140: 스킵 시 루프로 복귀
      el.removeEventListener('pointerdown', finish);
      window.removeEventListener('keydown', finish);
      if(el.parentNode) el.remove();
      resolve();
    };
    const tid=setTimeout(finish, 2150);   // v103: 연출 길이 확장
    el.addEventListener('pointerdown', finish, {passive:true});
    window.addEventListener('keydown', finish);
  });
}

function doGacha(useAd, count){
  const drawCount = count===10 ? 10 : 1;
  lastGachaUseAd = !!useAd; lastGachaCount = useAd ? 1 : drawCount;
  // v89: 차감·추첨을 Api 트랜잭션 하나로 묶는다.
  //   로컬 백엔드는 클라에서 뽑지만, 서버 전환 시 POST /gacha/draw 로 바뀌어
  //   포인트 차감·확률 추첨·카드 지급이 전부 서버에서 원자적으로 처리된다.
  const run = (adToken)=> Api.drawGacha(useAd?1:drawCount, !!useAd, adToken||null).then(r=>{
    if(!r.ok){
      const t = r.code==='AD_LIMIT' ? '광고 뽑기 한도' : '뽑기 실패';
      gameToast(t, r.message, '#ff6b6b'); return;
    }
    playGachaPreFx(useAd ? 1 : drawCount).then(()=> applyGachaResult(r.data.cards||[]));
  });
  if(useAd) showAd('gacha', (adToken)=>run(adToken||'local-demo'));
  else run(null);
}
function repeatGacha(){doGacha(lastGachaUseAd,lastGachaCount);}

// v89: 서버(또는 LocalBackend)가 뽑아 준 카드 ID 목록을 지급·연출한다.
//   추첨 로직은 rollGachaCard() 로 분리돼 Api 안에서만 호출된다.
function applyGachaResult(cardIds){
  const results = [];
  (cardIds||[]).forEach(id=>{
    const card = findCard(id);
    if(!card) return;
    // v105: 지급 '전에' 보유 여부를 확인해야 신규 판정이 가능하다.
    const isNew = !colEntry(card.id);
    addToCollection(card.id);
    results.push(Object.assign({}, card, {_isNew:isNew}));
  });
  if(window.Season){ Season.track('gacha', (cardIds||[]).length); Season.track('newCards', results.filter(c=>c._isNew).length); }   // v217 시즌 미션 — 뽑기 수·새 카드 종수
  // v103: 결과 정렬을 일정하게. 투수 → 타자, 각 그룹 안에서는 높은 등급 먼저.
  //   뽑을 때마다 순서가 뒤죽박죽이면 어떤 카드를 얻었는지 한눈에 안 들어온다.
  results.sort((a,b)=>{
    const ta = (a.type === 'pitcher') ? 0 : 1, tb = (b.type === 'pitcher') ? 0 : 1;
    if(ta !== tb) return ta - tb;
    const ra = tierRank(a.tier), rb = tierRank(b.tier);
    if(ra !== rb) return rb - ra;
    return String(a.name).localeCompare(String(b.name));
  });
  saveGame();
  if(typeof updateLobby==='function') updateLobby();
  showGachaResult(results);
}

// v93: 카드가 한 장씩 뒤집히며 등장한다. 고등급(선출 이상)은 광선·버스트·화면 플래시.
const GV_HI_TIERS = ['선출','육성선수','퓨처스','1군','올스타','레전드'];
function showGachaResult(cards){
  const wrap = $('gres-card-wrap');
  $('gres-title').textContent = cards.length===1 ? '✨ 카드 획득!' : `✨ ${cards.length}장 카드 획득!`;
  if(cards.length===1){
    wrap.innerHTML = cardHTML(cards[0]);
    wrap.firstElementChild.classList.add('large');
  } else {
    wrap.innerHTML = `<div class="gres-grid">${cards.map(c=>cardHTML(c)).join('')}</div>`;
  }
  // v105: 처음 얻은 카드에 NEW 배지. 중복은 조용히 둔다.
  [...wrap.querySelectorAll('.card')].forEach((el,i)=>{
    if(cards[i] && cards[i]._isNew){
      el.classList.add('is-new');
      const b=document.createElement('span'); b.className='new-badge'; b.textContent='n';   // v106
      el.appendChild(b);
    }
  });
  const newCount = cards.filter(c=>c && c._isNew).length;
  const t=$('gres-title');
  if(t && newCount) t.innerHTML = t.textContent + ` <span class="gres-new">n ${newCount}</span>`;
  animateNumber($('ga-pts'), G.player.points|0);   // hidden 이라 값만 갱신된다(animateNumber 가 거른다)
  const redraw=$('gres-redraw-btn');if(redraw)redraw.textContent='다시 뽑기';
  goScreen('gres');

  const reduce = c9Reduced();
  const els = [...wrap.querySelectorAll('.card')];
  if(!reduce && els.length){
    const gap = els.length > 1 ? 110 : 0;
    const flashTimers=[];
    els.forEach((el,i)=>{
      const hi = GV_HI_TIERS.includes(cards[i] && cards[i].tier);
      el.style.animationDelay = (i*gap) + 'ms';
      el.classList.add('gv'); if(hi) el.classList.add('gv-hi');
      flashTimers.push(setTimeout(()=>{ try{ if(typeof SFX!=='undefined') SFX.play(hi?'rare':'reveal'); }catch(e){} }, i*gap + 60));
      if(hi) flashTimers.push(setTimeout(gvFlash, i*gap + 120));
    });
    // v121: 연출이 끝나면 gv/gv-hi 를 떼어낸다.
    //   .gv-hi::after(흰색 스윕)는 fill:both 라 종료 위치(카드 오른쪽 바깥)에 그대로 멈춘다.
    //   게다가 #s-gres .card.is-new{overflow:visible!important} 가 카드의 overflow:hidden 을 덮어
    //   'n' 배지가 있는 카드에서는 스윕이 카드 밖으로 새어 나와 흰 띠가 영구히 남았다.
    flashTimers.push(setTimeout(()=>{
      els.forEach(el=>{ el.classList.remove('gv','gv-hi'); el.style.animationDelay=''; });
    }, (els.length-1)*gap + 1000));
    // v113: 공개 연출 스킵 — 카드 영역을 누르면 남은 카드를 즉시 전부 공개한다.
    const scr=$('s-gres');
    if(scr){
      let skipped=false;
      const skip=(e)=>{
        if(skipped) return;
        if(e && e.target && e.target.closest && e.target.closest('button')) return;   // 버튼 클릭은 원래 동작 유지
        skipped=true;
        flashTimers.forEach(clearTimeout);
        els.forEach(el=>{ el.style.animationDelay=''; el.classList.remove('gv','gv-hi'); });
        scr.removeEventListener('pointerdown', skip);
      };
      scr.addEventListener('pointerdown', skip, {passive:true});
      setTimeout(()=>{ if(scr) scr.removeEventListener('pointerdown', skip); }, (els.length*gap)+700);
    }
    // v105: '모두 공개' 버튼 제거 — 스태거가 짧아 실효가 없고 화면만 어지럽혔다.
  }
  requestAnimationFrame(()=>{const sc=$('gres-card-wrap');if(sc)sc.scrollTop=0;});
}

// ════════════════════════════════ DECK ════════════════════════════════
let deckPoolSort='tier';
let deckPoolTeam='all';   // v130: 덱 구성 카드 풀의 구단별 모아보기
const DECK_SORT_LABELS={tier:'등급순',def:'방어력순',atk:'공격력순',spd:'주력 순'};
function changeDeckSort(value){deckPoolSort=['tier','def','atk','spd'].includes(value)?value:'tier';const t=$('pool-sort-text');if(t)t.textContent=DECK_SORT_LABELS[deckPoolSort];setActivePool(G.activePool);}
function closeDeckSortMenu(){const e=document.querySelector('.deck-sort-overlay');if(e)e.remove();}
function openDeckSortMenu(){
  closeDeckSortMenu();
  const overlay=document.createElement('div');overlay.className='deck-sort-overlay';
  overlay.innerHTML=`<div class="deck-sort-sheet" role="dialog" aria-modal="true" aria-label="보유 카드 정렬"><div class="deck-sort-head"><strong>보유 카드 정렬</strong><button class="deck-sort-close" type="button" aria-label="닫기">×</button></div><div class="deck-sort-list">${Object.entries(DECK_SORT_LABELS).map(([key,label])=>`<button type="button" class="deck-sort-option ${key===deckPoolSort?'on':''}" data-sort="${key}">${label}</button>`).join('')}</div></div>`;
  document.body.appendChild(overlay);
  overlay.querySelector('.deck-sort-close').onclick=closeDeckSortMenu;
  overlay.addEventListener('click',e=>{if(e.target===overlay)closeDeckSortMenu();const b=e.target.closest('[data-sort]');if(b){changeDeckSort(b.dataset.sort);closeDeckSortMenu();}});
}
function cloneDeckShape(src){const d=src||{};return{pitcher:d.pitcher||null,bullpen:[...(d.bullpen||[null,null])].slice(0,2),batters:[...(d.batters||[null,null,null,null])].slice(0,4)};}
function ensureDeckSystem(){if(!Array.isArray(G.decks)||!G.decks.length){G.decks=[Object.assign({id:'deck1',name:'덱 1',unlocked:true},cloneDeckShape(G.deck))];}if(!G.activeDeckId||!G.decks.some(d=>d.id===G.activeDeckId))G.activeDeckId=G.decks[0].id;if(!G.editingDeckId||!G.decks.some(d=>d.id===G.editingDeckId))G.editingDeckId=G.activeDeckId;const edit=G.decks.find(d=>d.id===G.editingDeckId)||G.decks[0];G.deck=edit;return edit;}
function getActiveDeck(){ensureDeckSystem();return G.decks.find(d=>d.id===G.activeDeckId)||G.decks[0];}
function renderDeckSelector(){ensureDeckSystem();const root=$('deck-selector-list');if(!root)return;const slots=[];for(let i=0;i<3;i++){const d=G.decks[i];if(d){slots.push(`<button type="button" class="deck-tab ${d.id===G.editingDeckId?'editing':''} ${d.id===G.activeDeckId?'first':''}" onclick="selectDeckForEdit('${d.id}')"><strong>${d.name}</strong></button>`);}else{slots.push(`<button type="button" class="deck-tab locked" onclick="openDeckSlotShop()"><i class="deck-tab-ic"></i><strong>덱 ${i+1}</strong></button>`);}}root.innerHTML=slots.join('');const btn=$('first-team-btn'),selected=G.decks.find(d=>d.id===G.editingDeckId);if(btn){const active=selected&&selected.id===G.activeDeckId;btn.disabled=!!active;btn.textContent=active?'1군 지정됨':'1군 지정';}}
function openDeckSlotShop(){_shopCat='misc';goScreen('shop');}
function selectDeckForEdit(id){
  deckPoolTeam='all';   // v130: 덱을 바꾸면 구단 필터는 초기화한다
  ensureDeckSystem();const d=G.decks.find(x=>x.id===id);if(!d){gameToast('덱 잠김','해당 덱은 아직 사용할 수 없습니다.','#7a90b0');return;}G.editingDeckId=id;G.deck=d;G.activePool='pitcher';renderDeckSelector();
  deckFxClear();   // v225 [검토]: 빼는 연출(.dfx-out)이 걸린 채 탭을 바꾸면 새 덱의 그 칸 카드가 '사라지는' 연출을 물려받아 0.4초쯤 안 보였다
  {const armed=_deckFxArmed;_deckFxArmed=false;updateDeckSlots();_deckFxArmed=armed;}   // v224: 덱 탭 전환은 연출 없이 — 카드가 다른 칸이 전부 한꺼번에 튄다 [검토]
  setActivePool('pitcher'); deckTraySync();}   // v229(20차): 빈 덱 탭으로 바꾸면 고른 칸(선발)이 비어 있다 — 가로 목록을 바로 연다
function setFirstTeamDeck(){ensureDeckSystem();const d=G.decks.find(x=>x.id===G.editingDeckId);if(!d)return;if(!deckIsComplete(d)){gameToast('1군 지정 불가','선발 투수와 타자 4명을 먼저 편성해주세요.','#ff6b6b');return;}G.activeDeckId=d.id;saveGame();renderDeckSelector();gameToast('1군 지정 완료',`${d.name}${josa(d.name,'이','가')} 출전 덱으로 지정되었습니다.
이 덱으로 경기하고 다른 유저의 매칭 상대가 됩니다.`,'#22c55e');}
function openDeck(){_deckFxArmed=false;deckFxClear();_deckOutLast=null;_trayOpen=false;ensureDeckSystem();if(_deckSaved===null)_deckSaved=deckSnapSigs();const t=$('pool-sort-text');if(t)t.textContent=DECK_SORT_LABELS[deckPoolSort];renderDeckSelector();updateDeckSlots();setActivePool(G.activePool);deckTraySync();deckFitBoard();requestAnimationFrame(()=>{adjustDeckPoolHeight();deckFitBoard();});_deckFxArmed=true;}   // v229: 고른 칸이 비었으면 가로 목록을 연다(20차)
function adjustDeckPoolHeight(){
  const screen=$('s-deck'), pool=screen&&screen.querySelector('.deck-pool'), grid=$('pool-grid'), nav=screen&&screen.querySelector('.app-bottom-nav');
  if(!screen||!pool||!grid||!screen.classList.contains('on'))return;
  const navTop=nav?nav.getBoundingClientRect().top:window.innerHeight;
  const poolTop=pool.getBoundingClientRect().top;
  const available=Math.max(116,Math.floor(navTop-poolTop-10));
  pool.style.height=available+'px';
}
window.addEventListener('resize',()=>{if($('s-deck')&&$('s-deck').classList.contains('on'))requestAnimationFrame(()=>{adjustDeckPoolHeight();deckFitBoard();deckTrayRender();});});
/* v225 [사용자 제안] "PC에선 라인업보드를 소폭 축소해서 좌측으로 보내고, 보유카드 목록을 우측으로 … 요점은 라인업보드+세트효과가 한 화면에 담기는 것"
   2단 배치 자체는 CSS 다(styles/38-v225.css ⑧ — DOM 을 옮기지 않는다). 여기서는 CSS 가 알 수 없는 값 하나만 잰다:
   **보드 위에 쌓인 높이**(상단 배경 + 덱 탭 줄 + 간격) → .deck-m 의 --df-top. CSS 가 그 값으로 보드 폭을 정해, 들어온 화면(스크롤 0)에서 보드의 맨 아래 칸까지 하단 내비 위에 들어오게 한다(13차부터 세트 효과는 오른쪽 묶음의 맨 위).
   · 보드는 PC 에서 sticky 라 제 위치로는 못 잰다(붙으면 좌표가 달라진다) → 붙지 않는 덱 탭 줄의 아래 끝으로 잰다.
   · 이 값은 보드 크기에 좌우되지 않는다(위에 있는 것들만 잰다) — 되먹임이 없다. 값이 그대로면 건드리지 않는다.
   · 상단 배경의 높이가 바뀌면(스테이터스가 늦게 채워지는 때) 다시 잰다(ResizeObserver — 한 번만 건다). */
function deckFitBoard(){
  const m = document.querySelector('#s-deck .deck-m'), bar = m && m.querySelector(':scope > .deck-selector-bar'), mh = m && m.querySelector(':scope > .mh');
  if(!m || !bar) return;
  if(mh && !m._dfRO && typeof ResizeObserver === 'function'){ m._dfRO = new ResizeObserver(()=>deckFitBoard()); m._dfRO.observe(mh); }
  if(!m._wheelBound){ m._wheelBound = true; m.addEventListener('wheel', e=>deckBundleWheel(e), {passive:false}); }   // v226 [검토]: PC 묶음 위의 휠은 페이지로 가지 않는다
  const br = bar.getBoundingClientRect();
  if(!br.height) return;                                  // 화면이 아직 안 떴다
  /* (v225~v227 은 여기서 세트 효과의 높이(--fx-h)를 재 목록 상자의 높이를 정했다. v228(19차)부터 오른쪽 묶음(.deck-side)이 통째로 스크롤해 그 값이 필요 없다 — 38-v225.css ⑧) */
  /* v226 [검토] 화면이 뜨는 연출(.scr.on 의 scrIn2 — scale .996) 중에 재면 화면의 거리가 줄어 --df-top 이 1px 모자랐다(710×800 에서 페이지가 1px 스크롤) → 배율로 나눈다 */
  const mr = m.getBoundingClientRect(), k = (m.offsetHeight > 0 && mr.height > 0) ? mr.height / m.offsetHeight : 1;
  const cs = getComputedStyle(m), cb = getComputedStyle(bar);
  const top = Math.round((br.bottom - mr.top) / k + m.scrollTop + (parseFloat(cb.marginBottom) || 0) + (parseFloat(cs.rowGap) || 0));
  if(top > 0 && m._dfTop !== top){ m._dfTop = top; m.style.setProperty('--df-top', top + 'px'); }
}

// 슬롯 키: 'pitcher'(선발), 'bp0'/'bp1'(불펜), 0~3(타자)
function isPitcherSlot(key){ return key==='pitcher' || key==='bp0' || key==='bp1'; }
function slotDomId(key){ return key==='pitcher'?'ds-pitcher' : (typeof key==='string'?'ds-'+key : 'ds-b'+key); }
function deckCardId(key){
  if(key==='pitcher') return G.deck.pitcher;
  if(key==='bp0') return G.deck.bullpen[0];
  if(key==='bp1') return G.deck.bullpen[1];
  return G.deck.batters[key];
}
function setSlotCard(key, id){
  if(key==='pitcher') G.deck.pitcher=id;
  else if(key==='bp0') G.deck.bullpen[0]=id;
  else if(key==='bp1') G.deck.bullpen[1]=id;
  else G.deck.batters[key]=id;
}
function deckUsedIds(deck=G.deck){return[deck.pitcher,...(deck.bullpen||[]),...(deck.batters||[])].filter(Boolean);}
function deckIsComplete(deck=G.deck){return!!(deck&&deck.pitcher&&(deck.batters||[]).length===4&&deck.batters.every(Boolean));}  // 불펜은 선택

function deckSlotList(){ return [   // [키, 긴 이름, 보드 칩(짧은 이름), 선택 칸?]
  ['pitcher','선발 투수','선발',false],
  ['bp0','불펜 1<br><span class=\"dslot-sub\">(선택)</span>','불펜 1',true],
  ['bp1','불펜 2<br><span class=\"dslot-sub\">(선택)</span>','불펜 2',true],
  [0,'타자 1<br><span class=\"dslot-sub\">포수</span>','포수',false],
  [1,'타자 2<br><span class=\"dslot-sub\">내야수</span>','내야수',false],
  [2,'타자 3<br><span class=\"dslot-sub\">외야수</span>','외야수',false],
  [3,'타자 4<br><span class=\"dslot-sub\">지명타자</span>','지명타자',false]
]; }

function updateDeckSlots(){
  try{ updateTeamSetPanel(); }catch(e){}
  /* v223 [사용자 지시] "경기장은 잘리지 말고 전체가 나와야하며, 그 위 실제 선수 위치에 선수 카드 아이콘이 나오는 식." —
     칸은 구장(.df-pitch) 위 좌표에 놓인다(37-v224.css ①). 채워진 칸 = 키트 카드(cardHTML)를 정방형으로(이름은 카드 안), 빈 칸 = 점선 상자 '＋'.
     역할 칩(선발·불펜·포수·내야수·외야수·지명타자)은 카드 왼쪽 위. 등급 글자는 뺐다(테두리가 등급). */
  deckSlotList().forEach(([key,label,chip,optional])=>{
    const slot = $(slotDomId(key));
    if(!slot) return;
    const cardId = deckCardId(key);
    const card = cardId ? findCard(cardId) : null;
    if(cardId && !card) setSlotCard(key, null);        // v113: 사라진 카드가 슬롯에 남아 있으면 비운다
    const prevCid = slot.dataset.cid || '', nowCid = card ? String(card.id) : '';   // v224: 칸의 카드가 바뀌었는가(연출용)
    slot.dataset.cid = nowCid;
    slot.setAttribute('data-role', chip);
    if(card){
      slot.classList.add('filled');
      slot.innerHTML = `<span class="dslot-l">${chip}</span>${cardHTML(card)}`;   // v224(정정): 이름은 카드 안(키트의 .nm) — 카드 아래에 따로 두지 않는다
      /* v225(16차): 폰에서는 뺀 칸의 가로 목록을 연다. v226 [검토]: 뺀 칸을 **먼저** 고른다 — removeFromDeck 은 고르는 칸을 146ms 뒤(다시 그릴 때) 정하므로,
         그대로 열면 가로 목록이 그동안 앞 칸의 목록(예: '선발 투수')을 보였고 그 사이 누른 카드가 앞 칸에 들어갔다. 다시 그릴 때도 이 칸이 남는다(G.activePool ≠ 뺄 때의 칸). */
      slot.onclick = ()=>{ removeFromDeck(key); if(deckTrayMode()){ setActivePool(key); deckTrayOpen(); } };
    } else {
      slot.classList.remove('filled');
      slot.innerHTML = `<span class="dslot-l">${chip}</span><div class="dslot-empty">＋</div>` + (optional ? '<div class="dslot-n dslot-hint">선택</div>' : '');
      slot.onclick = ()=>{ setActivePool(key); if(deckTrayMode()) deckTrayOpen(); else deckRevealPool(); };   // 빈 칸을 누르면 — 폰: 보드 아래 가로 목록(v225) / PC: 보유 카드 목록이 보이는 데까지
    }
    if(_deckFxArmed && prevCid !== nowCid) deckSlotFx(slot, nowCid ? 'dfx-in' : 'dfx-empty');
  });
  deckSaveState();   // v225: 저장 버튼 — 저장된 구성과 다르면 '저장'
}
/* v224 [사용자 지시] "덱구성에서 카드 넣고 빼고 할 때 이펙트와 모션을 줄 것."
   넣기: 칸에 .dfx-in(카드가 튀어 들어오고 고리가 퍼진다) + 목록의 그 카드에 .pfx-used · 미트 소리
   빼기: (확인 창이 걷히는 170ms 뒤) 칸에 .dfx-out(190ms 줄어들며 사라짐) → 다시 그린 뒤 .dfx-empty(빈 칸이 들어선다) + 목록의 그 카드에 .pfx-back
   ⚠ 클래스 이름은 dfx-* / pfx-* — 세트 패널의 안쪽 상자와 같은 이름을 쓰면 17-v177:73 이 칸에 overflow:hidden 을 건다 [검토].
   화면에 들어올 때의 첫 그리기는 연출하지 않는다(_deckFxArmed — openDeck 이 끝에서 켠다). 모양은 styles/37-v224.css ②. */
let _deckFxArmed = false;
function deckFxReduce(){ try{ return c9Reduced(); }catch(e){ return false; } }
function deckSlotFx(slot, cls){
  if(!slot) return;
  clearTimeout(slot._fxT);
  slot.classList.remove('dfx-in', 'dfx-out', 'dfx-empty');
  if(deckFxReduce()) return;
  void slot.offsetWidth;                      // 리플로우 — 같은 칸에 연달아 넣어도 애니메이션이 다시 시작된다
  slot.classList.add(cls);
  slot._fxT = setTimeout(()=>slot.classList.remove(cls), 560);
}
/* ── v225 [사용자 지시 16차] 저장 버튼의 상태 · 폰의 가로 목록(트레이) ───────────────────────────────────────────
   [저장 상태] "모바일에서 필드 내 저장버튼이 너무 안 어울림. 재디자인 진행." — 버튼이 늘 똑같은 금색 알약이라 눌러야 하는지 알 수 없었다.
     마지막으로 저장한(saveGame — 덱만이 아니라 프로필 전체를 쓴다) 덱 구성과 지금이 다르면 '저장'(빛난다), 같으면 '저장됨'.
     기준은 처음 덱 화면을 열 때(덱은 덱 화면에서만 바뀐다)와 saveGame 이 끝날 때마다 다시 잡는다. 모양은 styles/38-v225.css ⑪. */
/* v226 [검토] 기준은 **덱마다** — 버튼은 지금 고치는 덱(G.editingDeckId)만 본다(saveDeck 도 그 덱만 검사하고 그 덱의 이름을 댄다. 덱 전체로 비교하면
     덱 1 을 바꾼 채 덱 2 탭으로 가도 '저장'이 빛나는데, 눌러 보면 '덱 2 를 채워 주세요'라 지울 수 없었다).
   기준은 **쓰기가 끝난 뒤**에 잡는다(saveGame — Api.saveProfile 의 결과가 실패가 아닐 때, 부를 때의 구성으로). 쓰기가 실패하면 '저장' 그대로. */
let _deckSaved = null;            // {덱 id: 구성 서명} — 마지막으로 저장이 끝난 때
function deckSig(d){ const x = d || (G.decks || []).find(y=>y && y.id === G.editingDeckId) || G.deck; try{ return x ? JSON.stringify([x.pitcher || null, x.bullpen || [], x.batters || []]) : ''; }catch(e){ return ''; } }
function deckSnapSigs(){ const m = {}; (G.decks || []).forEach(d=>{ if(d && d.id) m[d.id] = deckSig(d); }); return m; }
function deckMarkSaved(sigs){ _deckSaved = sigs || deckSnapSigs(); deckSaveState(); }
function deckSaveState(){
  const id = G.editingDeckId;
  const dirty = !!_deckSaved && Object.prototype.hasOwnProperty.call(_deckSaved, id) && deckSig() !== _deckSaved[id];
  document.querySelectorAll('#s-deck .df-save').forEach(b=>{
    b.classList.toggle('is-dirty', dirty);
    const t = b.querySelector('.df-save-tx'), want = dirty ? '저장' : '저장됨';
    if(t && t.textContent !== want) t.textContent = want;
  });
}
/* [트레이] "모바일에서 라인업보드의 포지션 선택 시 라인업보드 최하단에 가로 스크롤로 해당 포지션의 선수들 목록이 나오고 그 중에 터치 혹은 드래그해서 교체하는 방식"
     폰(한 열)에서 칸을 누르면(빈 칸 = 고르기 · 채워진 칸 = 빼고 고르기) 보드 바로 아래(.df-tray — .deck-field 안)에 그 칸에 넣을 수 있는 보유 카드가 가로 한 줄로 뜬다.
     · 카드 = 아래 보유 카드 목록(#pool-grid)에서 넣을 수 있는 것, 같은 순서(정렬·구단 필터 그대로). 목록이 다시 그려질 때마다(setActivePool) 따라 그린다.
     · 누르면 고른 칸에 넣는다(selectFromPool — 다음 빈 칸으로 넘어가고 목록도 따라간다).
     · 위로 끌어 보드의 칸에 놓으면 그 칸에 넣는다 — 차 있으면 바꾼다. 끄는 동안 넣을 수 있는 칸(투수/타자 · 유저캐는 어디든)이 빛난다.
     · 옆으로 끌면 목록이 넘어간다(가로 스크롤) — 세로로 먼저 움직여야 집는다(카드에 touch-action:pan-x · 10px 문턱).
     · ✕ 로 닫는다. 덱 화면에 다시 들어오면 닫힌 채. PC(두 열)에는 띄우지 않는다 — 보유 카드 목록이 보드 옆에 있다.
     · v226 [17차] 머리 줄에 정렬·구단 선택 상자(deckTrayControls) · 이름은 카드 아래 한 줄(--nt).
   검출기 verify/menu_hero.py B22. */
let _trayOpen = false;
function deckTrayMode(){ return !(window.LayoutW && LayoutW.is(600)); }
function deckTrayOpen(){ _trayOpen = true; deckTrayRender(); deckRevealTray(); }
/* v229 [사용자 지시 20차] "덱에 아무 카드도 없을 때, 포지션은 선택되어 있지만 가로 스크롤리스트가 없음."
   덱 화면에 들어오거나(openDeck) 덱 탭을 바꾸면(selectDeckForEdit) 고른 칸(G.activePool)은 표시되는데 가로 목록은 늘 닫혀 있었다 —
   목록은 칸을 **눌러야만** 열렸다(v225). 새 저장 · 비운 덱 · 빈 덱 2/3 탭에서 재현. 고른 칸이 비어 있으면 폰에서는 목록을 바로 연다(칸을 누른 것과 같은 동작). */
function deckSlotCardId(key){ const d = G.deck || {}; return key === 'pitcher' ? d.pitcher : key === 'bp0' ? (d.bullpen || [])[0] : key === 'bp1' ? (d.bullpen || [])[1] : (d.batters || [])[key]; }
function deckTraySync(){ if(!deckTrayMode() || _trayOpen) return; if(!deckSlotCardId(G.activePool)) deckTrayOpen(); }
function deckTrayClose(){ _trayOpen = false; deckTrayRender(); }
function deckTrayCards(){ return [...document.querySelectorAll('#s-deck #pool-grid > .card[onclick]')].map(e=>e.getAttribute('data-cid')).filter(Boolean); }
function deckTrayRender(){
  const tray = $('deck-tray'), list = $('deck-tray-list');
  if(!tray || !list) return;
  if(!_trayOpen || !deckTrayMode()){ if(!tray.hidden) tray.hidden = true; if(list.innerHTML) list.innerHTML = ''; delete list.dataset.key; return; }
  const key = G.activePool, ids = deckTrayCards();
  const t = $('deck-tray-t'); if(t) t.textContent = (key === 'pitcher') ? '선발 투수' : deckSlotChip(key);
  const n = $('deck-tray-n'); if(n) n.textContent = ids.length + '장';
  deckTrayControls(key);
  const sig = String(key) + '|' + deckPoolSort + '|' + deckPoolTeam;
  const keepX = (list.dataset.key === sig) ? list.scrollLeft : 0;      // 같은 칸·같은 정렬·같은 구단이면 넘겨 둔 가로 위치를 지킨다
  list.innerHTML = ids.length ? ids.map(id=>{ const c = findCard(id); return c ? cardHTML(c) : ''; }).join('')
                              : '<div class="df-tray-empty">해당 조건의 카드가 없습니다</div>';
  list.querySelectorAll(':scope > .card').forEach(c=>{
    c.tabIndex = 0; c.setAttribute('role', 'option');
    /* v226 [17차] "선수 이름은 세로쓰기가 아니라 가로로 표시." — 64px 카드 면에서는 낱말마다 줄이 바뀌어 글자가 세로로 쌓였다.
       이름을 카드 바로 아래 한 줄로 — 글자 = 칸 폭 ÷ 이름 전체의 글자 폭(--nt: 한글 1 · 그 밖 .6 · 띄어쓰기 .35, 38-v225.css ⑫). */
    const nm = c.querySelector(':scope > .nm');
    if(nm) nm.style.setProperty('--nt', Math.max(1, [...nm.textContent.trim()].reduce((a, ch)=>a + (/\s/.test(ch) ? 0.35 : /[ㄱ-힝一-鿿]/.test(ch) ? 1 : 0.6), 0)).toFixed(2));
  });
  list.dataset.key = sig; list.scrollLeft = keepX;
  tray.hidden = false;
}
/* v226 [17차] 머리 줄의 정렬·구단 선택 상자 — 아래 보유 카드 목록의 정렬(deckPoolSort)·구단 필터(deckPoolTeam)와 같은 값을 쓴다(바꾸면 둘 다 다시 그린다).
   구단 이름은 세트 칩과 같은 짧은 이름 + 이 칸 종류(투수/타자)의 보유 수. */
function deckTrayControls(key){
  const so = $('deck-tray-sort'), tm = $('deck-tray-team');
  if(so){
    if(!so.options.length) so.innerHTML = Object.entries(DECK_SORT_LABELS).map(([k, l])=>`<option value="${k}">${l}</option>`).join('');
    if(so.value !== deckPoolSort) so.value = deckPoolSort;
  }
  if(tm){
    const isP = isPitcherSlot(key);
    const mine = G.collection.map(c=>findCard(c.cardId)).filter(Boolean).filter(c=> isP ? c.type === 'pitcher' : c.type === 'batter');
    const html = '<option value="all">전체 구단</option>' + TEAMS.map(t=>`<option value="${t.team_id}">${t.short || t.name} ${mine.filter(c=>c.team === t.team_id).length}</option>`).join('');
    if(tm.dataset.sig !== html){ tm.innerHTML = html; tm.dataset.sig = html; }
    const want = deckPoolTeam || 'all'; if(tm.value !== want) tm.value = want;
  }
}
/* 트레이가 하단 내비 밑이면 보이는 데까지만 내린다(보드는 그만큼만 올라간다) */
function deckRevealTray(){
  const m = document.querySelector('#s-deck .deck-m'), tray = $('deck-tray');
  if(!m || !tray || tray.hidden) return;
  const nav = document.getElementById('global-nav');
  const navTop = (nav && getComputedStyle(nav).display !== 'none') ? nav.getBoundingClientRect().top : innerHeight;
  const d = tray.getBoundingClientRect().bottom + 8 - navTop;
  if(d <= 4) return;
  let reduce = false; try{ reduce = c9Reduced(); }catch(e){}
  try{ m.scrollBy({ top:d, behavior: reduce ? 'auto' : 'smooth' }); }catch(e){ m.scrollTop += d; }
}
function deckTrayTap(id){ selectFromPool(id); }                                   // 고른 칸에 넣는다
function deckTrayDrop(id, key){ setActivePool(key); selectFromPool(id); }        // 놓은 칸에 넣는다(차 있으면 바꾼다)
function deckSlotKey(s){ const id = String((s && s.id) || '').replace(/^ds-/, ''); return (id === 'pitcher' || id === 'bp0' || id === 'bp1') ? id : Number(id.replace(/^b/, '')); }
function deckCardFits(card, key){ if(!card) return false; if(card.type === 'userchar') return true; return isPitcherSlot(key) ? card.type === 'pitcher' : card.type === 'batter'; }
/* v226 [검토] 끄는 동안 손가락이 보이는 영역 맨 위 56px 안에 있으면 보드를 조금씩 내린다(위로 스크롤) — 낮은 폰에서 가로 목록을 띄우면 외야수 칸이 화면 위로 나가 있어
   그 칸에는 끌어 놓을 수 없었다(가로 목록 위에서는 세로 스크롤이 막혀 있다). 한 프레임에 최대 14px. 움직였으면 true(놓을 칸을 다시 찾는다). 아래쪽은 하지 않는다 — 카드를 집는 자리가 내비 바로 위다. */
function deckTrayEdgeScroll(y){
  const m = document.querySelector('#s-deck .deck-m'); if(!m) return false;
  const top = Math.max(m.getBoundingClientRect().top, 0), Z = 56;
  if(!(y < top + Z)) return false;
  const before = m.scrollTop; m.scrollTop = before - Math.min(14, Math.ceil((top + Z - y) / 4));
  return m.scrollTop !== before;
}
(function deckTrayInput(){
  /* v226 [검토] 넣기는 **진짜 click** 에서만 — 넘어가던 목록을 손가락으로 멈추는 누름은 브라우저가 click 을 내지 않는다(pointerdown/up 만 온다).
     pointerup 에서 '10px 안에 뗐다'로 넣으면 목록을 멈추려던 손가락 밑의 카드가 들어갔다. 끌기·옆으로 넘기기·목록이 막 움직이던 누름은 click 이 와도 넣지 않는다. */
  let st = null;            // {id, x0, y0, x, y, pid, el, drag, side, ghost, over, card, sx, flung}
  let lastUp = null;        // 가장 최근 누름의 끝 — 이어지는 click 이 '진짜 누름'인지 가린다
  let raf = 0;
  const scr = ()=>document.getElementById('s-deck');
  const list = ()=>document.getElementById('deck-tray-list');
  function slotAt(x, y){ const e = document.elementFromPoint(x, y); return (e && e.closest) ? e.closest('#s-deck .df-pitch .dslot') : null; }
  function cleanup(s){
    if(raf){ cancelAnimationFrame(raf); raf = 0; }
    if(s.ghost) s.ghost.remove();
    if(s.el) s.el.classList.remove('is-lifted');
    document.querySelectorAll('#s-deck .df-pitch .dslot.drop-ok, #s-deck .df-pitch .dslot.drop-over').forEach(x=>x.classList.remove('drop-ok', 'drop-over'));
    const sc = scr(); if(sc) sc.classList.remove('tray-dragging');
  }
  function place(){
    const g = st.ghost; g.style.left = (st.x - 36) + 'px'; g.style.top = (st.y - 48) + 'px';
    const sl = slotAt(st.x, st.y), ok = (sl && sl.classList.contains('drop-ok')) ? sl : null;
    if(st.over !== ok){ if(st.over) st.over.classList.remove('drop-over'); if(ok) ok.classList.add('drop-over'); st.over = ok; }
  }
  function edge(){ raf = 0; if(!st || !st.drag) return; if(deckTrayEdgeScroll(st.y)) place(); raf = requestAnimationFrame(edge); }
  function start(){
    st.drag = true; st.card = findCard(st.id);
    const g = document.createElement('div'); g.className = 'pool-grid df-ghost'; g.setAttribute('aria-hidden', 'true');
    g.appendChild(st.el.cloneNode(true)); (scr() || document.body).appendChild(g); st.ghost = g;
    document.querySelectorAll('#s-deck .df-pitch .dslot').forEach(x=>x.classList.toggle('drop-ok', deckCardFits(st.card, deckSlotKey(x))));
    const sc = scr(); if(sc) sc.classList.add('tray-dragging');
    st.el.classList.add('is-lifted');
    try{ st.el.setPointerCapture(st.pid); }catch(_){}
    place(); raf = requestAnimationFrame(edge);
  }
  document.addEventListener('scroll', e=>{ const l = list(); if(l && e.target === l) l._scrollT = performance.now(); }, true);   // 목록이 언제 마지막으로 움직였나(스크롤은 거품이 없다 — 붙잡기 단계)
  document.addEventListener('pointerdown', e=>{
    if(e.button !== 0 || !_trayOpen || !deckTrayMode()) return;
    const el = (e.target && e.target.closest) ? e.target.closest('#deck-tray-list > .card') : null;
    if(!el) return;
    if(st) cleanup(st);
    const l = list(), now = performance.now();
    st = {id:el.getAttribute('data-cid'), x0:e.clientX, y0:e.clientY, x:e.clientX, y:e.clientY, pid:e.pointerId, el, drag:false, side:false, ghost:null, over:null,
          sx: l ? l.scrollLeft : 0, flung: !!(l && l._scrollT && now - l._scrollT < 160)};
  });
  document.addEventListener('pointermove', e=>{
    if(!st || e.pointerId !== st.pid) return;
    st.x = e.clientX; st.y = e.clientY;
    if(st.drag){ e.preventDefault(); place(); return; }
    if(st.side) return;
    const dx = e.clientX - st.x0, dy = e.clientY - st.y0;
    if(Math.abs(dy) > 10 && Math.abs(dy) > Math.abs(dx) * 1.2) start();          // 세로로 먼저 → 집는다
    else if(Math.abs(dx) > 10) st.side = true;                                   // 옆으로 먼저 → 목록 넘기기(가로 스크롤) — 집지도 넣지도 않는다
  }, {passive:false});
  document.addEventListener('pointerup', e=>{
    if(!st || e.pointerId !== st.pid) return;
    const s = st; st = null;
    lastUp = {el:s.el, drag:s.drag, sx:s.sx, flung:s.flung, moved: s.side || Math.abs(e.clientX - s.x0) >= 10 || Math.abs(e.clientY - s.y0) >= 10};
    if(s.drag){ const target = s.over; cleanup(s); if(target) deckTrayDrop(s.id, deckSlotKey(target)); }
  });
  document.addEventListener('pointercancel', e=>{ if(st && e.pointerId === st.pid){ cleanup(st); lastUp = {el:st.el, drag:true}; st = null; } });
  document.addEventListener('click', e=>{
    const el = (e.target && e.target.closest) ? e.target.closest('#deck-tray-list > .card') : null;
    if(!el) return;
    const u = lastUp, l = list(); lastUp = null;
    if(u && (u.el !== el || u.drag || u.moved || u.flung || (l && Math.abs(l.scrollLeft - (u.sx || 0)) > 2))) return;
    deckTrayTap(el.getAttribute('data-cid'));
  });
  document.addEventListener('dragstart', e=>{ if(e.target && e.target.closest && e.target.closest('#deck-tray-list')) e.preventDefault(); });   // 그림 끌기(브라우저 기본)가 포인터를 빼앗지 않게
  document.addEventListener('contextmenu', e=>{ if(e.target && e.target.closest && e.target.closest('#deck-tray-list')) e.preventDefault(); });   // [검토] 길게 누르면 뜨는 그림 메뉴가 끌기를 취소한다
  document.addEventListener('keydown', e=>{
    if(e.key !== 'Enter' && e.key !== ' ') return;
    const el = (e.target && e.target.closest) ? e.target.closest('#deck-tray-list > .card') : null;
    if(!el) return; e.preventDefault();
    const l = list(), i = l ? [...l.children].indexOf(el) : -1;
    deckTrayTap(el.getAttribute('data-cid'));
    /* [검토] 넣으면 목록을 다시 그려 초점이 사라졌다 → 같은 자리(없으면 마지막) 카드로, 카드가 없으면 닫기 버튼으로 */
    const cs = l ? l.querySelectorAll(':scope > .card') : [];
    const nx = cs.length ? cs[Math.max(0, Math.min(i, cs.length - 1))] : document.querySelector('#deck-tray .df-tray-x');
    if(nx && $('deck-tray') && !$('deck-tray').hidden) try{ nx.focus({preventScroll:true}); }catch(_){ nx.focus(); }
  });
})();
/* v226 [검토] PC 두 열: 보유 카드 묶음 위의 휠은 페이지로 가지 않는다(1366×660 처럼 보드 하한 때문에 페이지에 넘침이 조금 있는 창에서 묶음째 움직였다).
   v228(19차): 묶음 전체(.deck-side)가 한 스크롤 상자다 — 그 안의 휠은 어디서 굴리든 상자가 받는다(브라우저의 부드러운 스크롤 그대로).
   끝에 닿았거나 넘칠 것이 없을 때만 막는다(overscroll-behavior 는 넘칠 것이 없는 상자에는 걸리지 않는다). */
function deckBundleWheel(e){
  if(!e || e.ctrlKey || !(window.LayoutW && LayoutW.is(600))) return;
  const side = (e.target && e.target.closest) ? e.target.closest('#s-deck .deck-m > .deck-side') : null;
  const dy = e.deltaY;
  if(!side || !dy) return;
  const can = dy > 0 ? side.scrollTop + side.clientHeight < side.scrollHeight - 1 : side.scrollTop > 0;
  if(!can) e.preventDefault();
}

/* v225 [검토]: 칸에 남은 연출 클래스와 그 타이머를 치운다 — 연출 없이 다시 그리는 길(덱 탭 전환 · 화면 진입)에서 부른다.
   연출 클래스는 칸(.dslot)에 붙고 칸의 내용만 새로 그려지므로, 치우지 않으면 새 카드가 앞 카드의 연출(특히 dslotOut — 사라진 채로 끝난다)을 처음부터 다시 돈다. */
function deckFxClear(){
  document.querySelectorAll('#s-deck .dslot').forEach(s=>{ clearTimeout(s._fxT); s.classList.remove('dfx-in', 'dfx-out', 'dfx-empty'); });
}
function deckPoolFx(cardId, cls){
  if(!cardId || deckFxReduce()) return;
  const el = [...document.querySelectorAll('#s-deck #pool-grid > .card')].find(e=>e.getAttribute('data-cid') === String(cardId));
  if(!el) return;
  el.classList.remove('pfx-used', 'pfx-back'); void el.offsetWidth; el.classList.add(cls);
  setTimeout(()=>el.classList.remove(cls), 520);
}

// v111: 편성 7장 기준 팀 세트 현황. 3장=1단계, 5장=2단계(중첩 발동).
//  2장 보유 팀은 "1장 더" 안내로 표시해 수집 동기를 준다.
/* ════════════════════ v178: 효과 패널 — 수치줄(C) + 칩줄(B) ════════════════════
   A/B/C 비교 끝에 **B+C 합본**으로 확정했다. 평가용 스위치와 미채택 모드는 제거.
     1줄  적용 중인 수치 — 팀별로 묶어 표기(범위 오해 방지)
     2줄  칩 요약 — 세트 진행도 · 구장 · AD카드, 끝에 [전체] 펼치기
     펼침 칩을 누르면 그 항목만, [전체]를 누르면 전량. 전체는 상태가 저장된다.

   ★ 범위 표기가 핵심이다(v178 실측).
       세트 '팀 카드 공격력 +2' 는 **그 구단 카드에만** 붙는다.
         왕조 카드 26 → 28 / 다른 팀 카드 25 → 25 (변화 없음)
       따라서 여러 팀의 보정을 하나로 합산해 '공격력 +3' 처럼 적으면
       덱 전체에 걸린 것처럼 읽혀 **명백한 오해를 부른다.**
       → 수치줄은 반드시 [팀 n장] 접두를 달고 팀별로 끊어 적는다.
         구장(파크 팩터)만 덱 전체 적용이라 별도 묶음으로 둔다. */
let _fxOpen = null;                     // null | 'all' | 항목 키
let _fxPrevSets = null;                 // v179: 세트 발동 순간 감지용 직전 상태(null=최초)
let _fxPrevAdIn = null;                 // v180: AD 칸 등장/퇴장 전이용
function fxAllOpen(){
  const st = (G.player.settings = G.player.settings || {});
  return !!st.deckFxAll;
}
/* ⚠ 토글에서 updateTeamSetPanel() 을 부르면 innerHTML 이 통째로 새로 그려진다.
   **새로 삽입된 요소는 전이(transition)가 걸리지 않는다** — 시작 상태가 없기 때문이다.
   (v179 초판에서 칩줄이 애니메이션 없이 즉시 사라졌다: getAnimations() 0개로 실측)
   → 열고 닫을 때는 **기존 DOM 을 그대로 두고 클래스와 상세 내용만** 바꾼다. */
function fxApplyOpen(){
  const el = $('team-set-panel'); if(!el) return false;
  const line = el.querySelector('.fx-line');
  const wrap = el.querySelector('.fx-wrap');
  const inner = el.querySelector('.fx-in');
  if(!line || !wrap || !inner) return false;
  const d = deckFxData();
  const allOpen = fxAllOpen();
  inner.innerHTML = fxDetailHTML(d);
  line.classList.toggle('all', allOpen);
  wrap.classList.toggle('open', !!_fxOpen);
  const btn = el.querySelector('.fx-all');
  if(btn){ btn.classList.toggle('on', allOpen); btn.setAttribute('aria-expanded', allOpen?'true':'false'); }
  el.querySelectorAll('.fx-chip').forEach(c=>{
    c.classList.toggle('sel', c.dataset.k === _fxOpen);
  });
  return true;
}
function toggleFxAll(){
  const st = (G.player.settings = G.player.settings || {});
  st.deckFxAll = !st.deckFxAll;
  _fxOpen = st.deckFxAll ? 'all' : null;
  try{ saveGame(); }catch(e){}
  if(!fxApplyOpen()) updateTeamSetPanel();
}
function toggleFxItem(key){
  if(fxAllOpen()) return;               // 전체 펼침 중에는 개별 토글이 의미 없다
  _fxOpen = (_fxOpen===key) ? null : key;
  if(!fxApplyOpen()) updateTeamSetPanel();
}
// 현재 펼침 상태에 해당하는 상세 HTML
function fxDetailHTML(d){
  if(_fxOpen === 'all')  return fxFullHTML(d);
  if(_fxOpen === 'park') return fxParkRowHTML(d.park);
  if(_fxOpen === 'ad')   return fxAdRowHTML(d.ad);
  if(_fxOpen){
    const s = d.sets.find(x=>x.key===_fxOpen);
    if(s) return fxSetRowHTML(s);
  }
  return '';
}

/* 덱에 걸린 효과를 한 벌의 데이터로 모은다. */
function deckFxData(){
  const ids = deckSlotList().map(([k])=>deckCardId(k)).filter(Boolean);
  const cards = ids.map(findCard).filter(Boolean);
  const counts = teamCounts(cards);
  const sets = Object.keys(counts).sort((a,b)=>counts[b]-counts[a]).map(tid=>{
    const t = teamById(tid); if(!t || counts[tid] < 2) return null;
    const n = counts[tid];
    return { key:'set:'+tid, tid, name:t.name, short:t.short, color:t.color_primary, n,
             on3:n>=3, on5:n>=5, need: n>=5 ? 0 : (n<3 ? 3-n : 5-n),
             b3:t.set_bonus_3, b5:t.set_bonus_5 };
  }).filter(Boolean);

  const pkKey = G.player.stadium || 'empty';
  const pk = parkFactorOf(pkKey);
  const park = { key:'park', name:(typeof STADIUMS!=='undefined' && STADIUMS[pkKey]) ? STADIUMS[pkKey].name : '공터',
                 pkKey, pk, neutral:parkIsNeutral(pk), tone:parkTone(pk), summary:parkSummary(pk) };

  const act = G.player.adActive;
  const at = act ? teamById(act) : null;
  const ucIn = cards.some(c=>c && c.type==='userchar');
  const adSet = at ? sets.find(x=>x.tid===act) : null;
  return { sets, park,
           ad:{ key:'ad', has:!!at, team:at, name: at ? at.name : 'AD카드',
                short: at ? at.short : '없음', color: at ? at.color_primary : '#7d8ca5',
                ucIn, count: adSet ? adSet.n : (at ? (counts[act]||0) : 0) } };
}

/* 팀별 스탯 보정을 모은다 — 합산하지 않고 **팀 단위로 끊어** 반환한다. */
function deckFxStatGroups(d){
  const out = [];
  d.sets.forEach(s=>{
    const acc = {atk:0, def:0, spd:0}; const etc = [];
    [s.on3 ? s.b3 : null, s.on5 ? s.b5 : null].forEach(b=>{
      if(!b) return;
      const e = b.effect;
      if(e && e.kind === 'stat' && e.value){
        ['atk','def','spd'].forEach(k=>{ if(typeof e.value[k]==='number') acc[k] += e.value[k]; });
      } else if(b.text){ etc.push(b.text.split(':')[0]); }
    });
    const parts = [];
    if(acc.atk) parts.push(['공격', acc.atk]);
    if(acc.def) parts.push(['방어', acc.def]);
    if(acc.spd) parts.push(['주력', acc.spd]);
    if(parts.length || etc.length) out.push({ name:s.short, full:s.name, color:s.color, n:s.n, parts, etc });
  });
  return out;
}

// ── 전량 표기(펼침 내용) ──
/* v181: 키 대조 갱신을 위해 '겉껍데기'와 '내용'을 분리한다.
   겉껍데기(.tset[data-k])는 syncKeyedList 가 만들고, 내용만 여기서 만든다. */
function fxSetInnerHTML(s){
  const need = s.need ? ' <span class="tset-c">('+s.need+'장 더)</span>' : '';
  return '<span class="tset-dot" style="background:'+s.color+'"></span>'
    + '<div class="tset-b"><div class="tset-h"><span class="tset-n">'+s.name+'</span>'
    + '<span class="tset-c">'+s.n+'/7</span>'+need+'</div>'
    + '<div class="tset-e tset-e3'+(s.on3?'':' off')+'">3세트 · '+s.b3.text+'</div>'
    + '<div class="tset-e tset-e5'+(s.on5?'':' off')+'">5세트 · '+s.b5.text+'</div>'
    + '</div>';
}
function fxSetRowHTML(s){
  return '<div class="tset'+(s.on3?' on':'')+'" data-k="'+s.key+'">'+fxSetInnerHTML(s)+'</div>';
}
function fxParkRowHTML(p){
  return '<div class="tset-i '+p.tone+'"><span class="tset-ic">🏟️</span>'
    + '<div class="tset-b"><div class="tset-h"><span class="tset-n">'+p.name+'</span>'
    +   parkBadgeHTML(p.pkKey)+'</div>'
    + '<div class="tset-e'+(p.neutral?' off':'')+'">'+p.summary+'</div></div></div>';
}
/* v180: AD카드 칸은 **유저캐릭터가 덱에 있을 때만** 나온다.
   유저캐가 없으면 AD카드가 아무것도 하지 않으므로 칸 자체가 정보 가치가 없다.
   내용은 상점과 같은 스탯 문구를 쓴다(지시).
   ⚠ 정확히는 AD카드가 그 스탯을 직접 주는 게 아니라, 유저캐를 그 구단 카드 1장으로
     세어 **세트 달성을 채우는** 역할이다(v178 실측). 칸이 '유저캐가 편성된 상태'에서만
     뜨므로 맥락상 오해 소지가 줄지만, 실제 보정 주체는 팀 세트다.
   ⚠ 래퍼(.fx-adw)는 유저캐가 없을 때도 DOM 에 남긴다 —
     빼 버리면 등장/퇴장 전이를 걸 수 없다(v179 에서 확인한 원칙). */
function fxAdInnerHTML(a){
  const body = (a.has && a.team && a.team.set_bonus_3)
    ? '<div class="tset-e">'+a.team.set_bonus_3.text+'</div>'
    : '<div class="tset-e off">장착 중인 구단 AD카드가 없습니다</div>';
  return '<div class="tset-i"><span class="tset-ic" style="color:'+a.color+'">🎫</span>'
    + '<div class="tset-b"><div class="tset-h"><span class="tset-n">'
    +   (a.has ? a.name+' AD카드' : 'AD카드')+'</span></div>'
    + body + '</div></div>';
}
function fxAdRowHTML(a){
  return '<div class="fx-adw'+((a.has && a.ucIn)?' on':'')+'"><div class="fx-adi">'
    + fxAdInnerHTML(a) + '</div></div>';
}
function fxFullHTML(d){
  return '<div class="tset-sec">팀 세트 효과</div>'
    + (d.sets.length ? d.sets.map(fxSetRowHTML).join('')
       : '<div class="tset-none">같은 구단 카드를 2장 이상 편성하면 세트 현황이 표시됩니다.</div>')
    + '<div class="tset-sec">적용 중인 효과</div>'
    + fxParkRowHTML(d.park) + fxAdRowHTML(d.ad);
}

/* ════════════════════ v181: 키 기반 목록 갱신 + FLIP ════════════════════
   [문제] `innerHTML` 을 통째로 갈아치우면 **바뀌지 않은 항목까지 새 요소**가 되어
     등장 연출이 전부 다시 재생된다(실측: 세트 하나가 바뀌면 칩 전체가 다시 떠오름).
     사라지는 항목도 즉시 제거돼 툭 끊긴다.
   [해결] 키로 대조해 유지/추가/제거를 나눈다.
     · 유지 → **FLIP**(First-Last-Invert-Play)으로 옆으로 밀리는 이동만
     · 추가 → 등장 연출
     · 제거 → 퇴장 연출 후 삭제
   items: [{key, tag, cls, attrs, html}] */
function syncKeyedList(host, items, opt){
  if(!host) return;
  const o = opt || {};
  const enterCls = o.enter || 'kl-in';
  const exitCls  = o.exit  || 'kl-out';
  const reduce = c9Reduced();

  // 현재 살아 있는(퇴장 중이 아닌) 항목
  const prev = new Map();
  Array.prototype.forEach.call(host.children, el=>{
    if(el.dataset.klOut === '1') return;
    if(el.dataset.klKey) prev.set(el.dataset.klKey, el);
  });

  // First — 이동 전 위치
  const first = new Map();
  if(!reduce) prev.forEach((el,k)=> first.set(k, el.getBoundingClientRect()));

  const nextKeys = new Set(items.map(x=>x.key));

  // 제거 → 퇴장 연출 뒤 삭제
  prev.forEach((el,k)=>{
    if(nextKeys.has(k)) return;
    el.dataset.klOut = '1';
    el.classList.remove(enterCls);
    if(reduce){ el.remove(); return; }
    el.classList.add(exitCls);
    let done = false;
    const kill = ()=>{ if(done) return; done = true; el.remove(); };
    el.addEventListener('animationend', kill, {once:true});
    setTimeout(kill, 500);                 // 연출이 걸리지 않는 경우 대비
  });

  // 추가·갱신·순서 정렬
  const entered = [];
  let anchor = null;
  items.forEach(it=>{
    let el = prev.get(it.key);
    if(el){
      if(it.cls !== undefined && el.className !== it.cls) el.className = it.cls;
      if(el.innerHTML !== it.html) el.innerHTML = it.html;
      if(it.attrs) for(const a in it.attrs) el.setAttribute(a, it.attrs[a]);
    } else {
      el = document.createElement(it.tag || o.tag || 'div');
      el.dataset.klKey = it.key;
      if(it.cls) el.className = it.cls;
      if(it.attrs) for(const a in it.attrs) el.setAttribute(a, it.attrs[a]);
      el.innerHTML = it.html;
      entered.push(el);
    }
    const at = anchor ? anchor.nextSibling : host.firstChild;
    if(el !== at) host.insertBefore(el, at);
    anchor = el;
  });

  if(reduce) return;

  // Last → Invert → Play (유지 항목만)
  prev.forEach((el,k)=>{
    if(!nextKeys.has(k)) return;
    const f = first.get(k); if(!f) return;
    const l = el.getBoundingClientRect();
    const dx = f.left - l.left, dy = f.top - l.top;
    if(Math.abs(dx) < 1 && Math.abs(dy) < 1) return;
    el.style.transition = 'none';
    el.style.transform = 'translate(' + dx + 'px,' + dy + 'px)';
    requestAnimationFrame(()=>{
      el.style.transition = 'transform .28s cubic-bezier(.22,.9,.3,1)';
      el.style.transform = '';
      const clr = ()=>{ el.style.transition = ''; el.style.transform = ''; };
      el.addEventListener('transitionend', clr, {once:true});
      setTimeout(clr, 500);
    });
  });
  // 새 항목만 등장
  entered.forEach(el=>{
    el.classList.add(enterCls);
    el.addEventListener('animationend', ()=>el.classList.remove(enterCls), {once:true});
  });
}

/* 패널 뼈대를 한 번만 만든다. 이후 갱신은 뼈대 안의 목록만 키 대조로 바꾼다. */
function fxEnsureSkeleton(el){
  if(el.querySelector('.fx-top')) return;
  el.innerHTML =
      '<div class="fx-top">'
    +   '<div class="fx-strip"><span class="fx-strip-t">적용 중</span>'
    +     '<span class="fx-groups"></span><span class="fx-none none" hidden>걸린 보정이 없습니다</span></div>'
    +   '<button class="fx-all" onclick="toggleFxAll()" aria-expanded="false">전체<i>▾</i></button>'
    + '</div>'
    + '<div class="fx-line"><div class="fx-chips-w"><div class="fx-chips"></div></div></div>'
    + '<div class="fx-wrap"><div class="fx-in"></div></div>';
}
/* 전체 펼침용 내부 뼈대 */
function fxEnsureDetailSkeleton(inner){
  if(inner.querySelector('.fx-sets')) return;
  inner.innerHTML =
      '<div class="tset-sec">팀 세트 효과</div>'
    + '<div class="fx-sets"></div>'
    + '<div class="fx-setnone tset-none" hidden>같은 구단 카드를 2장 이상 편성하면 세트 현황이 표시됩니다.</div>'
    + '<div class="tset-sec">적용 중인 효과</div>'
    + '<div class="fx-park"></div>'
    + '<div class="fx-adhost"></div>';
}

function updateTeamSetPanel(){
  const el = $('team-set-panel'); if(!el) return;
  const d = deckFxData();
  const allOpen = fxAllOpen();
  if(allOpen) _fxOpen = 'all';
  fxEnsureSkeleton(el);

  /* ── 1줄: 적용 중인 수치 — 그룹 단위로 키 대조 ── */
  const groups = deckFxStatGroups(d);
  const segItems = groups.map(g=>{
    const nums = g.parts.map(([l,v])=>l+' <b>'+(v>0?'+':'')+v+'</b>').join(' ');
    return { key:'g:'+g.name, tag:'span', cls:'fx-g',
             html:'<i class="fx-gt" style="--tc:'+g.color+'" title="'+g.full+' 소속 카드에만 적용">'
                  + g.name+' '+g.n+'장</i>'+(nums||'')
                  + (g.etc.length?'<em>'+g.etc.join(', ')+'</em>':'') };
  });
  if(!d.park.neutral){
    const p = d.park.pk, nums = [];
    if(p.onBase) nums.push('출루 <b>'+(p.onBase>0?'+':'')+p.onBase.toFixed(1)+'</b>');
    if(p.power)  nums.push('장타 <b>'+(p.power>0?'+':'')+p.power.toFixed(1)+'</b>');
    if(p.hr)     nums.push('홈런 <b>'+(p.hr>0?'+':'')+p.hr.toFixed(1)+'</b>');
    segItems.push({ key:'g:park', tag:'span', cls:'fx-g',
                    html:'<i class="fx-gt park" title="덱 전체 적용">🏟️ 전체</i>'+nums.join(' ') });
  }
  syncKeyedList(el.querySelector('.fx-groups'), segItems, {enter:'kl-in', exit:'kl-out'});
  const noneEl = el.querySelector('.fx-none');
  if(noneEl) noneEl.hidden = segItems.length > 0;

  /* ── 2줄: 칩 — 키 대조 ── */
  const chipItems = d.sets.map(s=>({
    key:s.key, tag:'button',
    cls:'fx-chip'+(s.on3?' on':'')+(_fxOpen===s.key?' sel':''),
    attrs:{ 'data-k':s.key, style:'--tc:'+s.color, onclick:"toggleFxItem('"+s.key+"')" },
    html:s.short+'<small>'+s.n+'/7</small>'
  }));
  chipItems.push({ key:'park', tag:'button',
    cls:'fx-chip park'+(d.park.neutral?'':' on')+(_fxOpen==='park'?' sel':''),
    attrs:{ 'data-k':'park', onclick:"toggleFxItem('park')" },
    html:'🏟️ '+d.park.name });
  chipItems.push({ key:'ad', tag:'button',
    cls:'fx-chip ad'+(d.ad.has?' on':'')+(_fxOpen==='ad'?' sel':''),
    attrs:{ 'data-k':'ad', onclick:"toggleFxItem('ad')" },
    html:'🎫 '+d.ad.short });
  syncKeyedList(el.querySelector('.fx-chips'), chipItems, {enter:'kl-in', exit:'kl-out'});

  /* ── 상태 반영 ── */
  el.querySelector('.fx-line').classList.toggle('all', allOpen);
  const wrap = el.querySelector('.fx-wrap');
  wrap.classList.toggle('open', !!_fxOpen);
  const allBtn = el.querySelector('.fx-all');
  if(allBtn){ allBtn.classList.toggle('on', allOpen); allBtn.setAttribute('aria-expanded', allOpen?'true':'false'); }

  /* ── 펼침 내용 ── */
  const inner = el.querySelector('.fx-in');
  if(_fxOpen === 'all'){
    fxEnsureDetailSkeleton(inner);
    const setItems = d.sets.map(s=>({ key:s.key, tag:'div',
      cls:'tset'+(s.on3?' on':''), attrs:{'data-k':s.key},
      html:fxSetInnerHTML(s) }));
    syncKeyedList(inner.querySelector('.fx-sets'), setItems, {enter:'kl-row-in', exit:'kl-row-out'});
    const sn = inner.querySelector('.fx-setnone'); if(sn) sn.hidden = setItems.length>0;
    inner.querySelector('.fx-park').innerHTML = fxParkRowHTML(d.park);
    const adHost = inner.querySelector('.fx-adhost');
    if(!adHost.querySelector('.fx-adw')) adHost.innerHTML = fxAdRowHTML(d.ad);
    else {
      const body = adHost.querySelector('.fx-adi');
      if(body) body.innerHTML = fxAdInnerHTML(d.ad);
    }
  } else {
    inner.innerHTML = fxDetailHTML(d);
  }

  /* ── AD 칸 등장/퇴장 전이 (v180) ── */
  const adIn = !!(d.ad.has && d.ad.ucIn);
  const adw = el.querySelector('.fx-adw');
  if(adw){
    if(_fxPrevAdIn === null || _fxPrevAdIn === adIn){
      adw.classList.toggle('on', adIn);
    } else {
      adw.classList.toggle('on', !adIn);
      requestAnimationFrame(()=>requestAnimationFrame(()=>{
        const cur = document.querySelector('#team-set-panel .fx-adw');
        if(cur) cur.classList.toggle('on', adIn);
      }));
    }
  }
  _fxPrevAdIn = adIn;

  /* ── 세트 발동 순간 강조 (v179/v180) ── */
  const now = {};
  d.sets.forEach(s=>{ now[s.tid] = {on3:s.on3, on5:s.on5}; });
  const firstRun = (_fxPrevSets === null);
  d.sets.forEach(s=>{
    if(firstRun) return;
    const was = _fxPrevSets[s.tid];
    const new3 = s.on3 && !(was && was.on3);
    const new5 = s.on5 && !(was && was.on5);
    if(!new3 && !new5) return;
    const chip = el.querySelector('.fx-chip[data-k="'+s.key+'"]');
    if(chip){ chip.classList.remove('just'); void chip.offsetWidth; chip.classList.add('just'); }
    const row = el.querySelector('.tset[data-k="'+s.key+'"]');
    if(row){
      const line = row.querySelector(new5 ? '.tset-e5' : '.tset-e3');
      if(line){ line.classList.remove('just'); void line.offsetWidth; line.classList.add('just'); }
      row.classList.remove('just'); void row.offsetWidth; row.classList.add('just');
    }
  });
  _fxPrevSets = now;
}

/* v223 [검토] 구장 전체가 들어가면서 보유 카드 목록이 첫 화면 밖으로 내려갔다 — 빈 칸을 눌러도 바뀐 목록이 안 보였다.
   두 조건 중 **더 많이** 내려야 하는 쪽까지 내린다:
     ① 보드 머리(.df-head, sticky)가 화면 맨 위에 붙는 데 — 구장 전체가 머리 아래에 들어온다(35-v223 ② 의 --df-w 가 높이로도 보드를 줄여 둔다)
     ② 목록 첫 줄 카드가 반쯤(55%, 최대 110px) 하단 내비 위로 올라오는 데 — 낮은 화면에서는 ① 만으로 목록이 여전히 내비 밑이다 [검토: 1366×660 · 710×800]
   머리는 sticky 라 ② 로 더 내려가도 저장 버튼은 남는다. 이미 그만큼(또는 더) 내려와 있으면 건드리지 않는다. */
function deckRevealPool(){
  /* v225: 보드 머리 줄(.df-head)을 없앴다("라인업보드 텍스트 제거, 저장버튼은 필드 내부로 이동") — ① 은 없고 ② 만 남는다:
     목록 첫 줄 카드가 반쯤(55%, 최대 110px) 하단 내비 위로 올라오는 데까지만 내린다(구장은 그만큼만 올라간다). */
  const m = document.querySelector('#s-deck .deck-m');
  if(!m) return;
  /* v228(19차): PC 두 열은 오른쪽 묶음(.deck-side)이 통째로 스크롤한다 — 목록을 내려 둔 채 보드의 다른 칸을 누르면 새 목록의 중간이 보였다.
     목록 머리(보유 카드 — 포지션 · 정렬)가 묶음 위로 올라가 있으면 머리가 묶음 맨 위에 오게 되돌린다(아래로는 움직이지 않는다). */
  const side = m.querySelector(':scope > .deck-side');
  if(side && window.LayoutW && LayoutW.is(600)){
    const head = side.querySelector('.pool-toolbar');
    if(head){
      const d = head.getBoundingClientRect().top - side.getBoundingClientRect().top;
      if(d < -1){ let reduce = false; try{ reduce = c9Reduced(); }catch(e){}
        try{ side.scrollBy({ top:d, behavior: reduce ? 'auto' : 'smooth' }); }catch(e){ side.scrollTop += d; } }
    }
    return;
  }
  const nav = document.getElementById('global-nav');
  const navTop = (nav && getComputedStyle(nav).display !== 'none') ? nav.getBoundingClientRect().top : innerHeight;
  const card = document.querySelector('#s-deck #pool-grid .card'), pool = document.querySelector('#s-deck .deck-pool');
  const r = card ? card.getBoundingClientRect() : (pool ? pool.getBoundingClientRect() : null);
  if(!r) return;
  const d = r.top + (card ? Math.min(r.height * .55, 110) : 96) - navTop;
  if(d <= 4) return;
  let reduce = false; try{ reduce = c9Reduced(); }catch(e){}
  try{ m.scrollBy({ top:d, behavior: reduce ? 'auto' : 'smooth' }); }catch(e){ m.scrollTop += d; }
}
/* (v225: deckHeadWatch — sticky 보드 머리의 판을 지켜보던 함수 — 는 머리 줄과 함께 없앴다.) */
/* v223: 보드의 역할 칩(선발·불펜 1·포수…)과 같은 이름을 확인 창·보유 카드 제목에도 쓴다 — '타자 N' 은 보드 어디에도 없다 [검토] */
function deckSlotChip(key){ const row = deckSlotList().find(r=>r[0]===key); return row ? row[2] : String(key); }
/* v225 [사용자 지시] "이미 카드가 있는 포지션 선택 시 확인창 없이 바로 제거." · "포지션에서 선수 카드 제거 애니메이션 재생속도 30% 상향"
   채워진 칸을 누르면 그 자리에서 뺀다(확인 창 '선수 제외' 없음). 카드가 줄어들며 사라지고(dslotOut — 38-v225.css ③ 의 .146s) 그 길이 뒤에 빈 칸을 그린다.
   뺀 칸은 곧바로 '선택한 포지션'이 된다 — 빈 칸의 외곽선이 금색으로 점멸하고(38-v225.css ②) 목록에서 누르는 카드가 그 자리에 들어간다. */
const DECK_OUT_MS = 146;      // 줄어드는 연출의 길이 = 190ms ÷ 1.3. 38-v225.css ③ 의 animation-duration(.146s)과 같이 고친다
let _deckOutLast = null;      // 가장 나중의 빼기 {key, act(그때 고르고 있던 칸), deck} — 다시 그릴 때 '고르는 칸'을 이걸로 정한다(연속 빼기)
function removeFromDeck(key){
  const slot = $(slotDomId(key)), gone = deckCardId(key), deckRef = G.deck;
  if(!gone) return;
  /* **상태는 곧바로** 비운다 — 늦추는 것은 그림뿐이다(v224 [검토]: 연출 뒤로 상태를 미뤘더니 그 사이 덱 탭을 바꾸거나 카드를 넣으면 엉뚱한 칸이 지워졌다). */
  setSlotCard(key, null);
  /* 뺀 칸이 '지금 고르는 칸'이 된다. 연출이 도는 사이 사용자가 다른 칸을 골랐으면 그 선택을 따른다.
     [검토] 146ms 안에 두 칸을 잇달아 빼면(두 엄지로 판을 비울 때) 먼저 뺀 칸의 다시 그리기가 일곱 칸을 한꺼번에 그려 버려 나중 칸의 다시 그리기는 건너뛴다 —
     '어느 칸이 고르는 칸인가'를 제 클로저의 key 로 정하면 **먼저** 누른 칸이 남는다 → 가장 나중의 빼기(_deckOutLast)를 따른다. */
  const mine = _deckOutLast = { key, act: G.activePool, deck: deckRef };      // act = 이 칸을 뺄 때 고르고 있던 칸 — 그 뒤로 사용자가 다른 칸을 골랐는지 가린다
  const paint = ()=>{
    const o = _deckOutLast; const last = (o && o.deck === G.deck && !deckCardId(o.key)) ? o : mine;      // 가장 나중에 뺀 칸(아직 비어 있을 때만)
    updateDeckSlots(); setActivePool(G.activePool === last.act ? last.key : G.activePool); renderDeckSelector(); deckPoolFx(gone, 'pfx-back');
  };
  if(!slot || deckFxReduce()){ paint(); return; }
  //  그 칸이 아직 '빠진 카드'를 그리고 있을 때만 다시 그린다 — 그 사이 덱을 바꾸거나 다른 카드를 넣었으면(이미 다시 그려졌다) 손대지 않는다
  const fresh = ()=> G.deck === deckRef && !deckCardId(key) && slot.dataset.cid === String(gone) && currentScreen() === 'deck';
  slot.onclick = null;                      // 사라지는 중인 카드를 또 눌러도 아무 일도 없다(다시 그릴 때 updateDeckSlots 가 새로 단다)
  deckSlotFx(slot, 'dfx-out');
  setTimeout(()=>{ if(fresh()) paint(); }, DECK_OUT_MS);
}

function setActivePool(key){
  G.activePool = key; if(window.Try6) Try6.refresh();
  const isP = isPitcherSlot(key);
  document.querySelectorAll('#s-deck .dslot').forEach(s=>s.classList.toggle('active', s.id===slotDomId(key)));
  const lbl = key==='pitcher'?'선발 투수':deckSlotChip(key);   // v223: 보드 칩과 같은 이름(포수·내야수·외야수·지명타자)
  $('pool-label').textContent = lbl;
  // v113: 미상 id 는 findCard() 가 undefined 를 준다 → filter 에서 c.type 접근 시 예외로
  //   풀 렌더 자체가 죽어 '덱에 선수 추가 불가' 로 보였다. Boolean 선필터.
  let cards = G.collection.map(c=>findCard(c.cardId)).filter(Boolean).filter(c=> isP ? c.type==='pitcher' : c.type==='batter');
  const totalOfType = cards.length;                       // 칩 카운트는 필터 전 기준
  // v130: 구단별 모아보기 — 세트 효과를 노리고 같은 구단을 모을 때 카드를 찾기 쉽도록.
  if(deckPoolTeam && deckPoolTeam!=='all') cards = cards.filter(c=> c.team===deckPoolTeam);
  renderDeckTeamChips(isP);
  // v2.4: 유저캐는 어느 슬롯에도 배치 가능 — 모든 풀의 상단에 추가
  //   구단 필터가 걸리면 무소속이라 기본적으로 숨기되,
  //   AD카드를 장착해 그 구단으로 계산되는 경우에는 함께 보여준다(세트 계산과 화면이 어긋나지 않도록).
  const uc = G.player.userChar;
  const ucVisible = (!deckPoolTeam || deckPoolTeam==='all')
                 || (G.player.adActive===deckPoolTeam && (G.player.adCards||[]).includes(deckPoolTeam));
  const poolCards = ucVisible ? [uc, ...cards] : cards;
  $('pool-count').textContent = (deckPoolTeam && deckPoolTeam!=='all')
    ? `${cards.length}장 / 전체 ${totalOfType}장`
    : `${cards.length}장 (+유저캐릭터)`;
  if(poolCards.length===0){
    $('pool-grid').innerHTML='<div style="grid-column:1/-1">'+emptyState('⚾','해당 조건의 카드가 없습니다','다른 탭을 보거나 카드 뽑기에서 획득하세요.')+'</div>';
    deckTrayRender();
    return;
  }
  cards.sort((a,b)=>{
    if(deckPoolSort==='def') return (Number(b.def)||0)-(Number(a.def)||0) || tierRank(b.tier)-tierRank(a.tier) || String(a.name).localeCompare(String(b.name),'ko');
    if(deckPoolSort==='atk') return (Number(b.atk)||0)-(Number(a.atk)||0) || tierRank(b.tier)-tierRank(a.tier) || String(a.name).localeCompare(String(b.name),'ko');
    if(deckPoolSort==='spd') return (Number(b.spd)||0)-(Number(a.spd)||0) || tierRank(b.tier)-tierRank(a.tier) || String(a.name).localeCompare(String(b.name),'ko');
    return tierRank(b.tier)-tierRank(a.tier) || ((Number(b.atk)||0)+(Number(b.def)||0)+(Number(b.spd)||0))-((Number(a.atk)||0)+(Number(a.def)||0)+(Number(a.spd)||0)) || String(a.name).localeCompare(String(b.name),'ko');
  });
  const usedIds = deckUsedIds();
  // v2.4: 유저캐를 풀 상단에 고정 + 일반 카드들 정렬 결과
  const finalPool = ucVisible ? [uc, ...cards] : cards;
  $('pool-grid').innerHTML = finalPool.map(c=>{
    const isUsed = usedIds.includes(c.id);
    if(isUsed) return cardHTML(c, undefined, {dim:true});
    return cardHTML(c, undefined, {onclick:`selectFromPool('${c.id}')`});
  }).join('');
  deckTrayRender();   // v225: 폰의 가로 목록 = 이 목록에서 넣을 수 있는 카드(정렬·구단 필터 그대로)
}

// v130: 덱 구성 구단 칩 — 현재 슬롯 타입(투수/타자) 기준으로 보유 수를 센다.
//  덱에 이미 편성한 수(n/7)를 함께 보여 세트 달성 진행을 바로 알 수 있게 했다.
/* v176: 가로 스크롤 칩 줄의 우측 그라데이션은 '더 볼 게 있다'는 신호다.
   끝까지 밀었는데도 남아 있으면 잘못된 신호가 된다(실측: scrollLeft 최대에서도 잔존).
   스크롤 위치에 따라 .at-start / .at-end 를 토글해 양끝 그라데이션을 각각 끈다.
   ⚠ 칩 목록은 다시 그릴 때마다 새 DOM 이 되므로, 리스너 중복 등록을 막기 위해
     dataset 플래그로 1회만 붙인다. */
function bindChipEdgeFade(el){
  if(!el || el.dataset.edgeBound === '1') return;
  el.dataset.edgeBound = '1';
  const upd = ()=>{
    const max = el.scrollWidth - el.clientWidth;
    el.classList.toggle('at-start', el.scrollLeft <= 1);
    el.classList.toggle('at-end',   max <= 1 || el.scrollLeft >= max - 1);
  };
  el.addEventListener('scroll', upd, {passive:true});
  if(window.ResizeObserver){ try{ new ResizeObserver(upd).observe(el); }catch(e){} }
  el._edgeUpd = upd;
  upd();
}
function updateChipEdgeFade(el){
  if(!el) return;
  bindChipEdgeFade(el);
  if(el._edgeUpd) el._edgeUpd();
}

function renderDeckTeamChips(isP){
  const el = $('deck-teams'); if(!el) return;
  if(!deckPoolTeam) deckPoolTeam='all';
  const mine = G.collection.map(c=>findCard(c.cardId)).filter(Boolean)
                 .filter(c=> isP ? c.type==='pitcher' : c.type==='batter');
  const inDeck = teamCounts(deckCardList(G.deck));       // 편성 7장 기준 구단별 수
  const chip = (tid,label,color,cnt,deckCnt)=>{
    const on = deckPoolTeam===tid;
    const badge = (tid!=='all' && deckCnt) ? `<span class="tchip-s">덱 ${deckCnt}</span>` : '';
    return `<button type="button" class="tchip${on?' on':''}" onclick="filterDeckPoolTeam('${tid}')" style="--tc:${color};--tct:${tid==='all'?color:teamTextColor(tid)}">`
         + `<span class="tchip-d"></span><span class="tchip-n">${label}</span>`
         + `<span class="tchip-c">${cnt}</span>${badge}</button>`;
  };
  el.innerHTML = chip('all','전체 구단','#8fb2d8',mine.length,0)
    + TEAMS.map(t=>chip(t.team_id,t.name,t.color_primary,
        mine.filter(c=>c.team===t.team_id).length, inDeck[t.team_id]||0)).join('');
  updateChipEdgeFade(el);              // v176
}
// v130: 선택한 칩이 레일 밖에 있으면 '전체'가 선택된 것처럼 보인다. 가운데로 끌어온다.
function scrollChipIntoView(railId){
  const rail=$(railId); if(!rail) return;
  updateChipEdgeFade(rail);            // v176: 렌더/스크롤 후 양끝 페이드 갱신
  const on=rail.querySelector('.tchip.on'); if(!on) return;
  const target=on.offsetLeft - (rail.clientWidth - on.offsetWidth)/2;
  try{ rail.scrollTo({left:Math.max(0,target), behavior:'smooth'}); }
  catch(e){ rail.scrollLeft=Math.max(0,target); }
}
function filterDeckPoolTeam(tid){
  deckPoolTeam = tid;
  setActivePool(G.activePool);
  scrollChipIntoView('deck-teams');
}

function selectFromPool(cardId){
  const card = findCard(cardId);
  const key = G.activePool;
  if(deckUsedIds().includes(cardId)) return;  // 중복 방지
  // v2.4: 유저캐는 어느 슬롯에도 배치 가능 — 투수/타자 타입 검사를 통과시킨다
  const isUC = card.type==='userchar';
  if(isPitcherSlot(key)){ if(!isUC && card.type!=='pitcher') return; }
  else { if(!isUC && card.type!=='batter') return; }
  setSlotCard(key, cardId);
  updateDeckSlots();renderDeckSelector();
  try{ if(typeof SFX !== 'undefined' && !deckFxReduce()) SFX.play('mitt', {gain:0.5}); }catch(e){}   // v224: 미트에 꽂히는 소리
  // 다음 빈 슬롯 자동 이동 (선발→불펜→타자, 불펜은 선택이라 비워도 됨)
  const order=['pitcher','bp0','bp1',0,1,2,3];
  const idx=order.indexOf(key);
  let next;
  for(let i=idx+1;i<order.length;i++){ if(!deckCardId(order[i])){ next=order[i]; break; } }
  if(next===undefined) next=order.find(k=>!deckCardId(k));
  setActivePool(next!==undefined ? next : key);
  deckPoolFx(cardId, 'pfx-used');   // 목록이 같은 종류(투수/타자)로 남아 있으면 그 카드가 눌렸다 가라앉는다
}

function saveDeck(){
  ensureDeckSystem();
  if(!deckIsComplete()){gameToast('덱 저장 불가','선발 투수와 타자 4명을 채워주세요.\n불펜은 선택 사항입니다.','#ff6b6b');return;}
  renderDeckSelector();const d=G.decks.find(x=>x.id===G.editingDeckId);
  saveGame();   // v89: Api.saveProfile 경유(원격 시 PUT /profile/deck)
  gameToast('덱 저장 완료',`${d?d.name:'선택 덱'} 구성이 저장되었습니다.
덱 설정 화면에서 계속 편집할 수 있습니다.`,'#22c55e');
}

// ════════════════════════════════ AD ════════════════════════════════
let adCallback = null;
let adInterval = null;
function showAd(type, callback){
  if(type==='ticket'||type==='gacha')gameSkipped=false;
  adCallback = callback;
  const ads = {
    gacha:{icon:'🎴',title:'스폰서 - 카드 모집',desc:'무료 카드 뽑기 기회를 드립니다',dur:3},
    ticket:{icon:'🎟️',title:'스폰서 - 대전권',desc:'무료 대전권 1장을 드립니다',dur:3},
    match:{icon:'⚾',title:'경기 시작 전 광고',desc:'잠시 후 경기가 시작됩니다',dur:3},
    cleaning:{icon:'🏟️',title:'클리닝 타임',desc:'5회말 종료. 잠시 후 6회가 시작됩니다',dur:4},
    weekly:{icon:'🎁',title:'스폰서 - 주간 보상',desc:'오늘의 주간 보상이 지급됩니다',dur:3}   // v167
  };
  const ad = ads[type] || ads.ticket;
  $('ad-icon').textContent=ad.icon;
  $('ad-title').textContent=ad.title;
  $('ad-desc').textContent=ad.desc;
  // match 타입: 광고와 매칭 안내를 같은 화면에 동시 표시
  $('ad-match-info').style.display = (type==='match') ? 'block' : 'none';
  goScreen('ad');
  let t = ad.dur;
  $('ad-timer').textContent=t;
  if(adInterval) clearInterval(adInterval);
  adInterval = setInterval(()=>{
    t--;
    $('ad-timer').textContent=t;
    if(type==='match' && t<=0){ $('ad-match-msg').innerHTML='<span style="color:#10b981">✅ 상대를 찾았습니다!</span>'; }
    if(t<=0 || gameSkipped){
      clearInterval(adInterval);
      adInterval = null;
      if(adCallback){const cb=adCallback;adCallback=null;cb();}
    }
  },1000);
}

// ════════════════════════════════ BATTLE START ════════════════════════════════
let _battleStarting = false;   // v234: 대전권 소비 ~ 깃발 전환 시작 사이의 다시 누름 막기
function startBattle(){
  if(window.C9Interrupted.intercept()) return;
  /* v234: 깃발 전환 · 광고 카드가 떠 있는 동안 아래에 덮인 로비 · 결과 화면의 버튼이 키보드로 다시 눌려도 대전권을 또 쓰지 않는다. */
  if(_battleStarting || (typeof FlagWipe !== 'undefined' && FlagWipe.active)) return;
  const battleDeck=getActiveDeck();
  if(!deckIsComplete(battleDeck)){gameToast('1군 덱 미완성','1군으로 지정된 덱의 선발 투수와 타자 4명을 편성해주세요.','#ff6b6b');goScreen('deck');return;}
  // v167: 광고 보상 지급을 Api 경유로 통일한다(기존에는 tickets 를 직접 대입해
  //   Api 설계 원칙 1을 위반했고, 서버 전환 시 이 경로만 검증을 빠져나갔다).
  if(G.player.tickets<=0){
    gameConfirm('대전권 부족','광고를 시청하고 대전권 1장을 받으시겠습니까?',()=>{
      showAd('ticket',(adToken)=>{ Api.claimAdReward('ticket', adToken||null).then(r=>{
        if(!r.ok){ gameToast('지급 실패', r.message, '#ff6b6b'); return; }
        saveGame(); LB.render(); startBattle();
      });});
    },'광고 보기');
    return;
  }
  // v89: 대전권 소비는 Api 트랜잭션. 서버 전환 시 여기만 원격으로 바뀐다.
  /* v239: 랭크 매칭 — 대전권을 쓰기 **전에** 상대 후보를 찾는다(±100 → ±150 → ±200 · 기다리지 않는다).
     후보가 0명이면 랭크 경기를 시작하지 않고 대전권도 쓰지 않는다. 찾은 상대는 G._rankMatch 에 두었다가 대전 준비에서 G.battle.match 로 옮긴다. */
  _battleStarting = true;
  try{ if(typeof rankTick==='function') rankTick(); }catch(e){}
  Api.findRankMatch().then(m=>{
    if(!m.ok){
      gameToast('랭크 경기 시작 불가', m.code==='NO_CANDIDATE' ? '지금 승점대(±'+RANK_MATCH.stages[RANK_MATCH.stages.length-1]+'점)에 맞는 상대 덱이 없습니다.\n잠시 뒤 다시 시도해 주세요.' : m.message, '#ff6b6b');
      return null;
    }
    G._rankMatch = m.data;
    return Api.consumeTicket();
  }).then(r=>{
    if(!r) return;
    if(!r.ok){ gameToast('대전권 부족', r.message, '#ff6b6b'); return; }
    // v91: 여기서 LB.render() 를 부르면 안 된다.
    //   battles++ 직후 로비가 아직 화면에 떠 있는 상태로 렌더되어,
    //   미션 달성 연출이 '로비를 떠나는 프레임'에 소진돼 버린다.
    //   (경기 후 로비로 돌아오면 이미 반영 완료 상태라 연출이 안 보였다)
    //   대전권 표시는 로비로 돌아올 때 goScreen('lobby') → updateLobby() 가 갱신한다.
    lbDaily().battles++;
    c9PrepareBattle();
    if(window.C9Interrupted.ready()) startMatching();
  }).finally(()=>{ _battleStarting = false; });
}

function startMatching(){
  try{ if(typeof C9Load !== 'undefined') C9Load.pause(true); }catch(e){}   // v237: 대전 중에는 메뉴 카드 미리 받기를 쉰다(대전 준비 그림과 회선을 다투지 않게 · 로비로 오면 다시) — 대전권을 쓴 뒤에만
  /* v234(25차): 깃발이 화면을 덮고 → 광고 카드(상대 찾기 3초 · 입장하기) → 덮인 채 대전 준비 화면 → 깃발이 걷힌다(src/16-flags.js).
     깃발 모듈이 없거나 그림을 못 읽으면 예전처럼 광고 화면 → 대전 준비. */
  if(typeof FlagWipe !== 'undefined'){
    /* v235 [26차] 깃발이 다 덮으면 대전 준비를 덮인 채 띄우고(선수는 숨김 · BGM 은 그대로) 그림을 받아 디코드한다 — 다 받아야 '입장하기'(깜빡임 고침).
       깃발이 걷히기 시작하면(onEnter) 경기 곡 · 선수 등장(FaceoffFX.play). 그림을 못 읽은 대체 경로(광고 화면)는 onEnter 만 온다 → 예전처럼 띄우며 등장. */
    let shown = false, ready = null;
    const gate = new Promise(r => { ready = r; });
    FlagWipe.runMatch(()=>{
      if(!shown){ shown = true; showFaceoff(); return; }
      try{ if(typeof BGM !== 'undefined') BGM.forScreen('faceoff'); }catch(e){}
      if(typeof FaceoffFX !== 'undefined') FaceoffFX.play(FO_FX.entryStart);
    }, {
      ready: gate,
      onCovered: ()=>{
        shown = true;
        try{ showFaceoff({ deferPlay:true, keepBgm:true }); }catch(e){ console.error(e); ready(); return; }
        if(typeof FaceoffFX !== 'undefined') FaceoffFX.preload().then(ready, ready); else ready();
      },
    });
    return;
  }
  // 광고와 매칭 안내를 같은 화면에서 동시 진행 (별도 매칭 화면 없음)
  showAd('match', ()=>{
    showFaceoff();
  });
}

/* opts(v235): deferPlay — 선수 등장을 미루고 숨긴 채 띄운다(깃발 경로 — 깃발이 걷힐 때 FaceoffFX.play) · keepBgm — 덮인 동안은 로비 곡 그대로.
   인자 없이 부르면(광고 화면 대체 · 검사기) 예전처럼 곧바로 띄우며 등장한다. */
function c9PrepareBattle(){
  const activeDeck=getActiveDeck();const playerDeck=cloneDeckShape(activeDeck);
  const aiDeck=generateAIDeck(activeDeck);
  // v167: 파크 팩터를 경기 시작 시점에 고정한다.
  //   경기 도중 굿즈샵에서 구장을 바꿔도 진행 중인 경기의 판정은 흔들리지 않는다.
  const parkKey = G.player.stadium || 'empty';
  G.battle={playerDeck,aiDeck, parkKey, park:(PARK_FACTORS[parkKey]||PARK_NEUTRAL)};
  /* v239: 등락폭은 **경기 시작 시 실제 승점 구간**으로 정한다 — 여기서 잡아 둔다. match = 매칭이 고른 상대(없으면 null — 검사기가 대전 준비를 직접 띄운 경우). */
  G.battle.rankStart = rankInt(G.player.points2);
  G.battle.match = G._rankMatch || null; G._rankMatch = null;
}

function showFaceoff(opts){
  opts = opts || {};
  if(!window.C9Interrupted.prepared()) c9PrepareBattle();
  const {playerDeck,aiDeck,parkKey}=G.battle;

  /* v228 [사용자 지시 19차] 대전 준비 화면을 시안 + 에셋팩으로 다시 짰다 — 그리는 쪽은 src/15-faceoff.js(renderFaceoff).
     넘기는 것은 예전과 같다: 닉네임 + 칭호(v167 — 서버 연동 후에는 상대의 칭호도), 구장 이름 · 파크 팩터(성향 · 설명), 양 팀 덱(이제 불펜까지 — 덱에 있는 만큼).
     예전의 '🔵/🔴' 머리표와 카드 아래 '투수/타자/유저캐릭터' 줄은 시안에 없어 뺐다. */
  renderFaceoff({
    playerDeck, aiDeck,
    playerName: G.player.name || '유저',
    title: titleById(G.player.title),
    park: G.battle.park,
    stadium: (typeof STADIUMS !== 'undefined' && STADIUMS[parkKey]) ? STADIUMS[parkKey] : { name:'공터' },
  });
  goScreen('faceoff', { keepBgm: !!opts.keepBgm });
  if(typeof FaceoffFX !== 'undefined'){ FaceoffFX.prepare(); if(!opts.deferPlay) FaceoffFX.play(0); }
}

function generateAIDeck(sourceDeck){
  const d=sourceDeck||getActiveDeck();
  const playerCards=[d.pitcher,...(d.batters||[])].map(findCard);
  // v2.4: 플레이어 덱 평균 등급(rank 평균)으로 AI 분포 조정 — "비슷한 덱 우선 매칭" 원칙
  const avgRank = playerCards.reduce((s,c)=>s+tierRank(c.tier),0) / playerCards.length;
  const pickTier = () => {
    // 평균 등급의 ±1 범위에서 가중치 분포, 더 멀어질수록 희박
    const r = Math.random();
    // 후보 등급: avgRank 인근에서 출시 5등급 범위(0~4)로 클램프
    const lo = Math.max(0, Math.floor(avgRank-1));
    const hi = Math.min(4, Math.ceil(avgRank+1));  // 출시 시 최대 육성선수(rank 4)
    const candidates = [];
    for(let i=lo;i<=hi;i++){
      // 가중치: |i - avgRank|에 반비례
      const w = Math.max(0.1, 1 - Math.abs(i-avgRank)*0.6);
      candidates.push({rank:i, w});
    }
    const tot = candidates.reduce((s,c)=>s+c.w, 0);
    let acc = r*tot;
    for(const c of candidates){ acc -= c.w; if(acc <= 0) return TIERS[c.rank]; }
    return TIERS[lo];
  };
  const pickFrom = (pool) => {
    const tier = pickTier();
    let avail = pool.filter(c=>c.tier===tier);
    if(avail.length===0) avail = pool.filter(c=>c.tier==='캐치볼러');
    return choice(avail);
  };
  /* ══ v202: 상대 팀이 **내 카드와 같은 선수**를 내보내지 않게 한다 ═════════════
     [문제] 같은 카드 풀에서 뽑으므로 상대 1루수와 내 타자가 같은 사람일 수 있다.
       영상 실측: '각서 12장' 이 수비 1루수이면서 동시에 타석에 섰고,
       '야덕리 전설' 이 상대 중견수이면서 내 타자였다.
       v200 의 팀 색 테두리(공격 금색 / 수비 청색)로 구분은 되지만,
       한 경기에 같은 선수가 두 명 있는 그림은 야구에서 성립하지 않는다.
     [조치] 플레이어가 쓰는 카드를 '이미 쓴 카드'로 미리 채워 뽑기에서 배제한다.
       해당 등급 풀이 모자라면 기존 동작(20회 재시도 후 허용)으로 떨어지므로
       덱 생성이 실패하지 않는다. */
  const _mine = playerCards.filter(Boolean).map(c=>c.id);
  const usedB=[..._mine];
  const pickB=()=>{ let c,t=0; do{ c=pickFrom(BATTERS); t++; }while(usedB.includes(c.id)&&t<20); usedB.push(c.id); return c; };
  let starter=pickFrom(PITCHERS);
  for(let t=0; t<20 && _mine.includes(starter.id); t++) starter=pickFrom(PITCHERS);
  const usedP=[starter.id, ..._mine];
  const pickP=()=>{ let c,t=0; do{ c=pickFrom(PITCHERS); t++; }while(usedP.includes(c.id)&&t<20); usedP.push(c.id); return c; };
  const bullpen=[];                          // AI 불펜 0~2명
  if(Math.random()<0.6) bullpen.push(pickP());
  if(bullpen.length && Math.random()<0.5) bullpen.push(pickP());
  return { pitcher: starter, bullpen, batters: [pickB(),pickB(),pickB(),pickB()] };
}

