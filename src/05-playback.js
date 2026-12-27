/* ══════════════════════════════════════════════════════════════
   05-playback.js — 경기 재생(이벤트 → 연출) 제어
   원본 game.js 4255~4591행에서 분할 (v95).
   ※ 클래식 스크립트다. 파일 간 전역 스코프를 공유하므로 로드 순서가
     곧 의존 순서다. game.html 의 <script> 순서를 바꾸지 말 것.
     (인라인 onclick 60곳이 전역 함수를 참조해 ES module 로 못 바꾼다)
   ══════════════════════════════════════════════════════════════ */

// ════════════════════════════════ GAME PLAYBACK ════════════════════════════════
let gamePlaying = false;

function startGamePlay(c9resume=null){
  if(!window.C9Interrupted.begin(c9resume)) return;
  _c9SaveSelection=null;
  try{ if(typeof FlagWipe !== 'undefined') FlagWipe.cancel(); }catch(e){}   // v234: 남은 깃발 전환이 경기 화면을 덮지 않게
  try{ if(typeof FaceoffFX !== 'undefined') FaceoffFX.stop(); }catch(e){}   // v235: 대전 준비 연출(빛줄기 · 입자 고리 · 등장 타이머)을 멈춘다
  if(typeof cancelMatchFx==='function') cancelMatchFx();   // v266: 앞 경기의 A · B · C급 판정 연출을 남기지 않는다
  // 실시간 진행: 최종 결과는 playGame이 타석별로 누적 생성한다.
  // v63: 카드 딥카피. findCard()는 ALL_CARDS 싱글턴(또는 G.player.userChar)을 그대로 반환하므로,
  //   카드 풀 27장뿐인 현 상태에선 플레이어·AI 덱이 같은 객체를 공유한다(실측 미러매치 충돌 99.5%).
  //   경기 중 stamina/hitTypes/recent 가 두 팀에 동시 반영되어:
  //     · 우리 투수가 던지면 AI 투수 체력도 깎임
  //     · AI 타자가 홈런 1개만 쳐도 우리 타자의 hitTypes 로 사이클 오판정 → 홈런 FX 대신 사이클 FX
  //   deck 구성 시 각 카드를 독립 객체로 복제해 상태 오염을 끊는다.
  if(!c9resume){
  const cloneCard = c => {
    if(!c) return c;
    const o = { ...c };
    if(c.hitTypes instanceof Set) o.hitTypes = new Set(c.hitTypes);   // 참조 공유 방지(경기 중 재초기화되지만 안전)
    if(Array.isArray(c.recent))   o.recent   = c.recent.slice();
    if(Array.isArray(c.pitches))  o.pitches  = c.pitches.map(p => ({ ...p }));   // 투수 구종 배열도 독립화
    return o;
  };
  const toB = d => ({
    pitcher: cloneCard(typeof d.pitcher==='string' ? findCard(d.pitcher) : d.pitcher),
    bullpen: (d.bullpen||[]).filter(Boolean).map(b=> cloneCard(typeof b==='string' ? findCard(b) : b)),
    batters: d.batters.map(b=> cloneCard(typeof b==='string' ? findCard(b) : b))
  });
  G.battle.result = {innings:[], score1:0, score2:0, deck1:toB(G.battle.playerDeck), deck2:toB(G.battle.aiDeck)};
  // v111: 팀 세트 효과 — 편성 7장을 스캔해 카드·덱 보정을 일괄 적용(경기 시작 1회, 이후 불변)
  const _m1 = applySetToDeck(G.battle.result.deck1);
  const _m2 = applySetToDeck(G.battle.result.deck2);
  G.battle.sets = { p:(_m1&&_m1.sets)||[], a:(_m2&&_m2.sets)||[] };
  G.battle.box = initLiveBox(G.battle.result.deck1, G.battle.result.deck2);
  G._pitcherLog = {}; G._batterLog = {}; G._curPitcherName = ''; G._curBatterName = '';   // 맞대결 기록 초기화(이전 경기 데이터 제거)
  // v111: 사기 세트(왕조건설 5세트)는 경기 시작 사기를 올린 상태로 출발시킨다.
  G.morale = {s1:(_m1&&_m1.moraleStart)||0, s2:(_m2&&_m2.moraleStart)||0};   // 사기 초기화(벤치클리어링 버프/디버프)
  if(typeof updateMoraleHUD==='function') updateMoraleHUD();
  [G.battle.result.deck1, G.battle.result.deck2].forEach(d=>{ [d.pitcher, ...(d.bullpen||[])].forEach(p=>{ if(p){ p.recent=[]; ensureRepertoire(p); } }); });
  }else{
    RUNNER_SEQ = Math.max(RUNNER_SEQ, c9resume.runnerSeq||0);
    G._curPitcherName = ''; G._curBatterName = '';
    updateMoraleHUD();
    if(typeof C9Load!=='undefined') C9Load.pause(true);
  }
  gamePlaying = true;
  gameSkipped = false;
  inningSkip = false;
  userZoom=1;_uzTarget=1;_uzWanted=1;userPanX=0;userPanY=0;   // v198: 의도 배율도 함께 초기화
  resetCamera();
  _camNeedsInit = true;   // v67: 첫 프레임에서 기본 시점(줌인)으로 즉시 스냅
  gameSpeed = 1;
  // 배속 버튼 초기화
  // v52: 기존엔 '.spd-btn' 전체를 훑어 act를 벗겼는데, #auto-tactic-btn 도 같은 클래스라
  //   경기 시작 시 자동/수동 버튼의 금색이 함께 벗겨졌다(상태·텍스트는 '자동' 그대로 → 색만 미반영).
  //   배속 3개만 대상으로 한정한다.
  ['spd-1','spd-2','spd-3'].forEach(id=>{ const b=$(id); if(b) b.classList.remove('act'); });
  $('spd-1').classList.add('act');
  if(c9resume && [2,3].includes(c9resume.speed)) setSpeed(c9resume.speed);
  // 자동/수동 버튼은 현재 G.autoTactic 상태로 색·텍스트를 재동기화한다.
  const _at=$('auto-tactic-btn');
  if(_at){ _at.textContent = G.autoTactic ? '🎯 자동' : '🎯 수동'; _at.classList.toggle('act', !!G.autoTactic); }
  // 스킵 버튼 초기화 (이전 게임에서 비활성화됐을 수 있음)
  const skbtn=document.getElementById('skip-game-btn');
  if(skbtn){skbtn.textContent='⏭ 경기';skbtn.disabled=false;}
  const inbtn=document.getElementById('skip-inn-btn');
  if(inbtn){inbtn.disabled=false;}
  
  $('sb-n1').textContent = G.player.name;
  $('sb-n2').textContent = 'AI 상대';
  // 경기 중: 우상단 HUD 사용, 하단 스코어보드는 숨김(종료 후 결과에서 표시)
  updateHudNames(G.player.name, 'AI 상대');
  updateHudScore(0, 0, '1회초', 'player');
  updateHudStatus(0, [null,null,null]);
  updateHudCount(0, 0);
  showGameHud(true); resetView();
  _tacticView='mini'; applyTacticFold();   // v54: 기본 축약
  for(let i=1;i<=9;i++){
    $('s1-'+i).textContent='';
    $('s2-'+i).textContent='';
    $('ih'+i).className='';
  }
  $('t1-tot').textContent='0';
  $('t2-tot').textContent='0';
  $('commentary').innerHTML='';
  window.C9Interrupted.restoreComm();
  updateSbStatus(0, [null,null,null]);
  // 수비/주자/공/타자 초기화
  resetFieldVisual();
  const c9Park=c9resume?.stadium||G.battle.parkKey||G.player.stadium||'empty';
  applyStadiumConfig(c9Park);   // v2.7: 활성 구장 배경/좌표 적용
  try{ if(typeof C9Maps !== 'undefined') C9Maps.want(c9Park, 2); }catch(e){}   // v238: 장착 맵의 고해상도 층(준비되면 한 번에 바뀐다 · 그 전에는 기본 그림)
  goScreen('game');
  /* v195: 화면을 보이게 한 같은 JS 작업 안에서 캔버스 크기와 첫 장면을 확정한다.
     기존에는 다음 rAF까지 .field-w fallback이 먼저 페인트될 수 있어 게임 시작 직전
     녹색 영역처럼 보였다. 구장 이미지가 이미 preload된 정상 경로에서는 첫 compositor
     frame부터 실제 구장을 넘긴다(로드가 늦어도 fallback은 중립색). */
  try{ if(typeof layoutGameColumn==='function') layoutGameColumn(); }catch(e){}
  try{ if(typeof syncSize==='function') syncSize(); if(typeof drawScene==='function') drawScene(false); }catch(e){}
  playGame(c9resume);
}

// 신규: 배속 설정
function setSpeed(s){
  gameSpeed = s;
  ['spd-1','spd-2','spd-3'].forEach(id=>{ const b=$(id); if(b) b.classList.remove('act'); });
  $('spd-'+s).classList.add('act');
}

// 작전 자동/수동 토글 (자동 시 작전 팝업 없이 강공·정공법 고정)
function toggleAutoTactic(){
  G.autoTactic = !G.autoTactic;
  const b = $('auto-tactic-btn');
  if(b){ b.textContent = G.autoTactic ? '🎯 자동' : '🎯 수동'; b.classList.toggle('act', G.autoTactic); }
  /* v196: 수동 선택 Promise가 열린 상태에서 자동으로 바꾸면 기존 구현은
     G.autoTactic만 바꾸고 Promise를 그대로 두어 경기가 그 전술창에서 멈췄다.
     또 직전 선택 뒤 locked 패널이 화면에 남아 접기/펼치기와 내부 버튼을 가로막았다.
     자동 진입 순간 현재 선택을 기본값으로 종료하고 stale 패널을 숨긴다.
     수동 복귀 시에는 다음 투구/타석이 최신 내용으로 다시 showTacticPanel(true)한다. */
  if(G.autoTactic){
    if(_pendingSkipResolve){ const f=_pendingSkipResolve; _pendingSkipResolve=null; try{ f(); }catch(e){} }
    const p=document.getElementById('tactic-panel');
    if(p) p.classList.remove('locked');
    if(typeof showTacticPanel==='function') showTacticPanel(false);
  }
}

// 신규: 스킵
function skipGame(){
  if(gameSkipped) return;
  if(!gamePlaying) return;
  gameSkipped = true; resetCamera();
  curFullCount=null; _fcShownThisAB=false;   // 진행 중 풀카운트 오버레이 즉시 제거
  if(typeof cancelMatchFx==='function') cancelMatchFx();   // v266: 떠 있던 A급 장면도 즉시 걷는다
  if(_pendingSkipResolve){ const f=_pendingSkipResolve; _pendingSkipResolve=null; f(); }   // 열린 작전/미니게임 즉시 종료
  /* v196: 경기 자동 집계 중에는 더 이상 유효한 전술 입력이 없다.
     직전 패널을 locked 상태로 남겨 두면 소형 화면에서 stale 높이와 입력 차단이 함께 남는다. */
  { const p=document.getElementById('tactic-panel'); if(p) p.classList.remove('locked'); }
  if(typeof showTacticPanel==='function') showTacticPanel(false);
  gameSpeed = 99; // 잔여 애니메이션 초고속 처리
  // 광고 중이면 광고도 즉시 종료
  if(adInterval){clearInterval(adInterval);adInterval=null;}
  if(adCallback){const cb=adCallback;adCallback=null;cb();}
  // 버튼 즉시 피드백
  const btn=document.getElementById('skip-game-btn');
  if(btn){btn.textContent='⏭ 집계 중…';btn.disabled=true;}
  const ibtn=document.getElementById('skip-inn-btn');
  if(ibtn){ibtn.disabled=true;}
}

function skipInning(){
  if(!gamePlaying || gameSkipped || inningSkip) return;
  // v106: resetCamera() 제거 — 이닝만 건너뛰는데 사용자가 맞춰 둔 줌·시점까지 되돌아갔다.
  inningSkip = true;
  curFullCount=null; _fcShownThisAB=false;   // 진행 중 풀카운트 오버레이 즉시 제거
  if(typeof cancelMatchFx==='function') cancelMatchFx();   // v266: 떠 있던 A급 장면도 즉시 걷는다
  if(_pendingSkipResolve){ const f=_pendingSkipResolve; _pendingSkipResolve=null; f(); }
  /* v196: 건너뛰는 반이닝의 직전 전술창은 입력 대상이 아니므로 즉시 치운다.
     _tacticView 자체는 보존해 다음 반이닝에서 사용자가 택한 fold/mini/full 단계를 유지한다. */
  { const p=document.getElementById('tactic-panel'); if(p) p.classList.remove('locked'); }
  if(typeof showTacticPanel==='function') showTacticPanel(false);
  const b=document.getElementById('skip-inn-btn');
  if(b){ b.disabled=true; setTimeout(()=>{ if(!gameSkipped && gamePlaying) b.disabled=false; }, 900); }
}

// 스코어보드 아웃카운트 + 베이스 상황 업데이트
function updateSbStatus(outs, bases){
  updateHudStatus(outs, bases);   // 경기 중 HUD(우상단) 동기화
  // outs: 0~3, bases: [1루,2루,3루] (truthy = 점유)
  for(let i=0;i<3;i++){
    const d=$('sb-out'+i);
    if(d){ d.className='sb-out-dot'+(i<outs?' on':''); }
  }
  const FILL_ON='#ffd700'; const FILL_OFF='#222c3a';
  const STR_ON='#b8860b'; const STR_OFF='#2a3a5a';
  const b1=$('sb-base1'), b2=$('sb-base2'), b3=$('sb-base3');
  if(b1){ b1.setAttribute('fill', bases&&bases[0]?FILL_ON:FILL_OFF); b1.setAttribute('stroke', bases&&bases[0]?STR_ON:STR_OFF); }
  if(b2){ b2.setAttribute('fill', bases&&bases[1]?FILL_ON:FILL_OFF); b2.setAttribute('stroke', bases&&bases[1]?STR_ON:STR_OFF); }
  if(b3){ b3.setAttribute('fill', bases&&bases[2]?FILL_ON:FILL_OFF); b3.setAttribute('stroke', bases&&bases[2]?STR_ON:STR_OFF); }
}

// 볼-스트라이크 카운트 표시 (B 0~3 / S 0~2)
function updateCount(balls, strikes){
  updateHudCount(balls, strikes);   // 경기 중 HUD(우상단) 동기화
  for(let i=0;i<3;i++){ const d=$('sb-ball'+i); if(d) d.className='sb-ball-dot'+(i<balls?' on':''); }
  for(let i=0;i<2;i++){ const d=$('sb-strike'+i); if(d) d.className='sb-strike-dot'+(i<strikes?' on':''); }
}
// 타석 결과에 맞춰 볼-스트라이크 빌드업 (표시용). 야구 규칙과 정합되게 최종 카운트를 결정.
// 투구 애니메이션(약 0.6초)과 병렬로 진행되며, 마지막 카운트는 다음 타석까지 유지.
// 이 타석의 최종 카운트(finalB, finalS)를 결과에 맞게 확정.
function decideFinalCount(event){
  const oc=event.outcome, ot=event.outType, mistake=event.mistake;
  // 결정구 전 '볼' 개수 분포. 기존 균등 0~3(평균 1.5)은 전체 볼 비중을 ~45%로 부풀려
  //   실제 야구(MLB/KBO 약 38% 볼)보다 높았다. 낮은 볼카운트 가중 [0:38%,1:30%,2:20%,3:12%]
  //   (평균 ~1.06)으로 보정 → 전체 볼 비중 ~38~40%. (결과는 simulateOneAB가 별도 결정 → 밸런스 불변)
  const lowBalls=()=>{ const r=Math.random(); return r<0.38?0 : r<0.68?1 : r<0.88?2 : 3; };
  let finalB, finalS;
  if(oc==='볼넷' && mistake==='사구'){ finalB=Math.floor(Math.random()*3); finalS=Math.floor(Math.random()*3); }
  else if(oc==='볼넷'){ finalB=3; finalS=Math.floor(Math.random()*3); }
  else if(oc==='out' && ot==='삼진'){ finalS=2; finalB=lowBalls(); }
  else if(oc==='out' && (ot==='번트'||ot==='번트실패')){ finalB=0; finalS=0; }   // v244 [사용자 지시 36차 '번트 시 자동진행'] 번트는 그 한 구로 끝난다 — 예전엔 무작위 0~2구(볼 · 스트라이크)를 묻지 않고 먼저 던졌다
  else { finalS=Math.floor(Math.random()*3); finalB=lowBalls(); }
  return {finalB, finalS};
}
// 결과 카운트(finalB-finalS)에 도달하는 투구 순서(B/S 배열)를 만든다.
// 마지막 공은 결과를 결정하는 '결정구' — 삼진이면 S, 볼넷이면 B로 끝나고,
// 인플레이/아웃은 마지막에 타격(스트라이크존 컨택)으로 끝나므로 결정구는 시퀀스에 포함하지 않는다.
function buildPitchSeq(event, finalB, finalS){
  const oc=event.outcome, ot=event.outType;
  const isK = (oc==='out' && ot==='삼진');
  const isWalk = (oc==='볼넷' && event.mistake!=='사구');
  // 결정구 전까지의 볼/스트라이크
  let preB=finalB, preS=finalS;
  if(isK) preS=finalS-1;        // 마지막 S는 결정구(삼진)로 분리
  else if(isWalk) preB=finalB-1; // 마지막 B는 결정구(볼넷)로 분리
  preB=Math.max(0,preB); preS=Math.max(0,preS);
  const seq=[];
  for(let i=0;i<preB;i++) seq.push('B');
  for(let i=0;i<preS;i++) seq.push('S');
  // 순서 섞기(자연스러운 볼·스트라이크 혼합)
  for(let i=seq.length-1;i>0;i--){ const j=Math.floor(Math.random()*(i+1)); [seq[i],seq[j]]=[seq[j],seq[i]]; }
  return { seq, isK, isWalk };
}
// 가벼운 단일 투구 연출(결정구 전의 볼/헛스윙/파울용): 공이 마운드→홈으로 한 번 오간다.
async function animatePitchLight(swing,holdAtPlate,inPlay,opt){
  // v213: opt = {course, arch, isBall, foul} — 엔진이 이미 손에 쥔 값을 그대로 흘려보낸다.
  return animatePackPitch(swing,!!holdAtPlate,!!inPlay,opt);
}
// v63: 벤치클리어링 사구 전용 — 공이 날아가는 순간부터 '슬로모션'으로 그린 뒤 몸에 맞음(타자 리코일).
//   슬로모션은 배속과 무관하게 항상 느리다(고정 duration으로 ballArc/sleep 직접 구동).
//   ballArc/sleep 이 gameSpeed 로 나누므로, 여기서만 gameSpeed 를 1로 임시 고정해 '실시간 슬로'를 만든다.
//   (전 구간 await 순차 → 저장·복원 레이스 없음)
async function animateHBPPitch(){
  if(gameSkipped || inningSkip){ return; }
  /* v266: 3-2 풀카운트 컷인(1.36초) 중이면 animatePackPitch 와 같이 투구 동작만 판정 0.91초(연출 시계)까지 기다린다 —
     컷인이 걷힌 뒤 공이 손을 떠난다. 기다리는 동안은 원래 배속, 중단(_playGen 변경)이면 던지지 않는다. */
  const _gen = _playGen;
  if(curFullCount && !curFullCount.gated && typeof C9Major!=='undefined'){
    curFullCount.gated = true;
    const _w = C9Major.untilWindup(curFullCount);
    if(_w>0){ await sleep(_w); if(gameSkipped || inningSkip || _gen!==_playGen) return; }
  }
  const _gsPrev = gameSpeed;
  gameSpeed = 1;                                  // 슬로모션 동안 배속 무효화(항상 느리게)
  try{
    SC.ball.x=MOUND.x; SC.ball.y=MOUND.y; SC.ball.z=0; SC.ball.vis=false;
    if(SC.fielders.pitcher) SC.fielders.pitcher.dir=0;
    try{ if(typeof SFX!=='undefined' && !gameSkipped && !inningSkip) SFX.play('pitch'); }catch(e){}
    playAct(SC.fielders.pitcher,'pitch',1240);
    /* v213 [#24-a]: 700 ms 는 릴리스보다 **이르다.** 손에 공이 그려진 셀 위로 별도의 공이
       먼저 떠올라 0.22초 동안 공이 두 개로 보였다. 슬로모션이라 정면으로 보인다.
       클립에서 릴리스가 끝나는 지점을 직접 뽑아 그 뒤부터 외부 공을 띄운다. */
    await sleep(1240 * clipPhaseEndFrac('pitcher.pitch.DOWN', ['release','transfer']));
    SC.ball.x=MOUND.x-6;SC.ball.y=MOUND.y-14;SC.ball.vis=true;
    // 타자 몸쪽으로 느리게 날아오는 공 — 타자 위치보다 약간 몸쪽(오른쪽)으로
    const _h9 = DOT9.on;   // v267: 새 타자 그림의 기준점은 두 발 한가운데 — 맞는 자리(옆구리)를 그만큼 옮긴다
    const hbX = SC.batter.x + (_h9?5:8), hbY = SC.batter.y - (_h9?10:6);
    await ballArc(hbX, hbY, 1350, 16, easeIn);    // 1.35초 슬로 (배속 무관)
    // ── 몸에 맞음: 타자 리코일(뒤로 밀림) + 짧은 점멸 + 공 튕김 ──
    stopTweens(SC.batter);
    const bx0=SC.batter.x, by0=SC.batter.y;
    SC.batter.act=null; SC.batter.run=false;
    /* v213 [#24-b]: 뒤로 밀리는 것을 **좌표 트윈**으로 하면 actorPackPose 가 _moving 을 켜서
       타격 자세가 아니라 **달리기 사이클**로 바뀌고, 배율도 batter(1.35)에서 runner(1.00)로
       뚝 떨어졌다가 되돌아온다 — 슬로모션이라 그 축소가 그대로 보인다.
       리코일은 좌표를 **직접 옮겨** 트윈을 만들지 않는다(한 프레임 이동 = _moving 이 켜지지 않는다). */
    /* ⚠ v214: 밀리는 폭은 **미터로** 따진다 — 10 유닛은 FIELD_UX(3.6 유닛/m) 기준 2.8 m 이고,
       사람이 사구에 2.8 m 밀려나지 않는다. 일반 사구(hbpImpact)와 같은 4 유닛(≈1.1 m)으로 맞춘다.
       ⓐ 전용 타격음 ⓑ 섬광 — 벤치클리어링 쪽에도 같은 임팩트를 준다(지시 ①). */
    try{ gameSfx('hbp', {gain:1.0}); }catch(e){}
    try{ burstSparks(hbX, hbY); }catch(e){}
    /* v214: 카메라 펀치도 일반 사구(hbpImpact)와 같게 준다 — 임팩트 문법을 하나로 맞춘다. */
    try{ camToActor(SC.batter, camZoom*1.14, 90); }catch(e){}
    SC.batter.x = bx0-4; SC.batter.y = by0+2.5;
    await sleep(240);
    // 공이 몸에 맞고 굴절
    SC.ball.x=hbX; SC.ball.y=hbY;
    /* v215 [사용자 지시 ⑨]: 일반 사구(hbpImpact)와 같은 규칙 — 공은 **포수 발 앞 1.8 m**
       에 떨어진다. 예전 착지 `(hbX-18, hbY+14)` 는 포수에게서 10.1 m(pro) 라
       아래 fetchBallIfLoose 가 항상 포수를 걷게 했다(영상 실측 25 유닛).
       ⚠ beyondM 금지 — clampToField 가 홈플레이트 뒤(방위 +90°)를 엉뚱하게 투영한다. */
    {
      const _cc = SC.fielders.catcher;
      const _ccx = _cc ? _cc.x : PLATE.x, _ccy = _cc ? _cc.y : PLATE.y + 8;
      const _vx = hbX - _ccx, _vy = hbY - _ccy;
      const _vm = Math.hypot(_vx/FIELD_UX, _vy/FIELD_UY) || 1;
      const _k  = Math.min(1, 1.8 / _vm);
      await ballArc(_ccx + _vx*_k, _ccy + _vy*_k, 220, 8, easeOut);
    }
    /* v213 [#24-c]: 튄 공이 타자 옆 허공에서 그냥 없어졌다(아무도 줍지 않는다).
       포수가 회수한다 — 죽은 공을 사람이 회수하는 것이 이 프로젝트의 계약이다.
       v215: 이제 공이 발 앞이라 fetchBallIfLoose 는 **움직이지 않고** 즉시 반환한다. */
    try{ if(typeof fetchBallIfLoose==='function') await fetchBallIfLoose(SC.fielders.catcher); }catch(e){}
    try{ if(SC.ball.vis && !SC.ball._held && typeof holdBall==='function') holdBall(SC.fielders.catcher); }catch(e){}
    SC.ball.vis=false; SC.ball.x=MOUND.x; SC.ball.y=MOUND.y; SC.ball.z=0;
    if(typeof releaseBall==='function') releaseBall();
    try{ camToIdle(280); }catch(e){}          // v214: 펀치 아웃
    // 원위치 복귀(타석)
    SC.batter.x = bx0; SC.batter.y = by0;
    await sleep(140);
  } finally {
    gameSpeed = _gsPrev;                           // 배속 복원 → 이후 경고이펙트/미니게임은 정상 속도
  }
}
// 투구 단위 카운트 진행: 결정구 전까지 공 하나에 카운트 하나씩 누적. 마지막 결정구는 호출부가 처리.
async function countBuildup(event){
  if(gameSkipped || inningSkip){ updateCount(event._finalB||0, event._finalS||0); return; }
  const seq = event._pitchSeq || [];
  const chooser = event._pitchChooser;
  const pName = event._pitcherName || '투수';
  // v202: 카운트 줄은 타자 이름으로 적는다(04-engine 의 라이브 경로와 같은 규칙).
  const bName = (event.batter && event.batter.name) || '타자';
  // 투수 투구 이력 누적 대상(현재 등판 투수). simulateOneAB에서 실어 보낸 이름.
  const logName = event._logPitcherName;
  const defaultType = event.pitchName || '';
  const pushPitch = (course, type)=>{
    if(!course || !logName) return;
    if(!G._pitcherLog) G._pitcherLog = {};
    if(!G._pitcherLog[logName]) G._pitcherLog[logName] = [];
    G._pitcherLog[logName].push({course, type: type || defaultType});
  };
  let b=0, s=0;
  for(const p of seq){
    if(gameSkipped || inningSkip) break;
    // 매 투구 전 전술 선택 (수동 수비 시) — 한 타석 내내가 아니라 공마다 선택
    let sel=null;
    if(chooser){ sel = await chooser(); if(sel) event._lastPitchSel = sel; }
    // 이 공의 실제 코스를 투수 이력에 기록(수동=유저 선택 코스, 자동=결정구 코스).
    pushPitch((sel && sel.course) || event.pitchCourse, (sel && sel.pitchType) || event.pitchName);
    // 볼=스윙 안 함, 스트라이크=헛스윙 또는 파울(스윙 연출)
    const swing = (p==='S') && (Math.random()<0.6);
    await animatePitchLight(swing);
    if(p==='B') b++; else s++;
    updateCount(b,s);
    // 매 피칭 결과를 C급 이벤트(플로팅 텍스트 + 중계)로 출력
    // v148: 투구 결과별 효과음. 헛스윙은 바람만, 잡히면 미트, 볼이면 조용한 포구.
    try{
      if(typeof SFX!=='undefined' && !gameSkipped && !inningSkip){
        if(p==='B') SFX.play('catch', {gain:0.42});
        else if(swing) SFX.play('mitt', {gain:0.72});
        else SFX.play('mitt', {gain:0.85});
      }
    }catch(e){}
    if(p==='B'){ floatText(PLATE.x, PLATE.y-30, '볼', '#22c55e'); addComm(`⚪ ${bName} — 볼 (${b}-${s})`, 'c-info'); }
    else { const lbl = swing?'헛스윙 스트라이크':'스트라이크'; floatText(PLATE.x, PLATE.y-30, '스트라이크', '#ffca3a'); addComm(`🟡 ${bName} — ${lbl} (${b}-${s})`, 'c-info'); }
    if(b===3 && s===2 && !gameSkipped && !inningSkip){
      try{ if(typeof SFX!=='undefined') SFX.play('fullcount',{gain:0.9}); }catch(e){}   // v154
      triggerFullCount();
    }   // 투구 도중 풀카운트 도달
    await sleep(Math.max(80,200/gameSpeed));
  }
  event._preB=b; event._preS=s;
}

// 스킵 시 스코어보드를 최종 상태로 일괄 표시
function fillFinalScoreboard(result){
  let t1=0,t2=0;
  for(let i=0;i<9;i++){
    const tr=result.innings[i].top.runs, br=result.innings[i].bot.runs;
    t1+=tr; t2+=br;
    $('s1-'+(i+1)).textContent=tr;
    $('s1-'+(i+1)).style.color = tr>0?'#22c55e':'#ffb300';
    $('s2-'+(i+1)).textContent=br;
    $('s2-'+(i+1)).style.color = br>0?'#22c55e':'#ffb300';
  }
  $('t1-tot').textContent=t1;
  $('t2-tot').textContent=t2;
}

/* v235: 경기 세대 — 새 경기(startGamePlay → playGame)가 시작되면 옛 경기 고리는 다음 대기 지점(반이닝 경계 · 클리닝 타임 광고가 풀린 직후 · 결과 화면 전)에서 끝난다.
   이전부터(v234 이전) 클리닝 타임 광고(4초)를 기다리던 옛 고리는 취소되지 않아, 그 사이 새 경기가 시작되면(자동 검사 visual_qa 의 재시작) 광고가 풀린 뒤 6회를 이어 가며
   새 경기 연출에 끼어들었다 — 타석 준비(타자를 타석으로 · 주자 재배치)가 새 경기 병살 연출 0.55초 지점에 떨어져 타자 순간이동 · 1루 주자 사라짐(visual_qa 시드 42 [17] — v235 에서 재시작이 빨라져 드러남). */
let _playGen = 0;
async function playGame(c9resume=null){
  const _gen = ++_playGen, _stale = () => _gen !== _playGen;
  const r = G.battle.result;
  const playerName = G.player.name;
  const aiName = 'AI 상대';
  const d1 = r.deck1, d2 = r.deck2;
  const score = c9resume ? {...c9resume.score} : {s1:0,s2:0};
  const ptr1 = {v:c9resume?.ptr1||0}, ptr2 = {v:c9resume?.ptr2||0};
  if(!c9resume){
  [...d1.batters, ...d2.batters].forEach(b=>{ if(b) b.hitTypes = new Set(); });  // 사이클 추적 초기화
  d1.pitcher.stamina = 100; d2.pitcher.stamina = 100;   // 투수 스태미나 초기화
  d1.usedPitchers = [d1.pitcher.id]; d2.usedPitchers = [d2.pitcher.id];   // 등판 투수 기록(재등판 불가)
  window.C9Interrupted.checkpoint({inning:0,isBot:false,score:{...score},ptr1:0,ptr2:0,
    topRuns:0,bases:[null,null,null],outs:0,nbat:0,halfRuns:0,reachedBase:false,
    stealTurns:0,walkoff:false,balls:0,strikes:0,runnerSeq:RUNNER_SEQ,opening:true});
  addComm(`⚾ ${playerName} vs ${aiName} 경기 시작!`,'c-inn');
  await sleep(800);
  } else {
    const put=(side,n,runs)=>{
      const cell=$('s'+side+'-'+n);
      if(!cell) return;
      cell.textContent=runs;
      cell.style.color=runs==='X'?'#7a90b0':runs>0?'#22c55e':'#ffb300';
    };
    r.innings.forEach(row=>{put(1,row.inning,row.top.runs);put(2,row.inning,row.bot.runs);});
    if(c9resume.isBot) put(1,c9resume.inning+1,c9resume.topRuns);
    $('t1-tot').textContent=score.s1;
    $('t2-tot').textContent=score.s2;
    const turn=(c9resume.inning+1)+(c9resume.isBot?'회말':'회초');
    updateHudScore(score.s1,score.s2,turn,c9resume.isBot?'ai':'player');
    updateSbStatus(c9resume.outs,c9resume.bases); updateCount(c9resume.balls||0,c9resume.strikes||0);
    addComm('경기 재개 · '+turn+' · '+score.s1+' : '+score.s2,'c-inn');
  }
  for(let i=c9resume?.inning||0; i<9; i++){
    if(_stale()) return;
    const saved = c9resume && i===c9resume.inning ? c9resume : null;
    let topRuns = saved?.topRuns || 0;
    if(!saved || saved.opening){
    // 이닝마다 등판 투수 체력 회복 (정공법은 소모와 균형 → 완투 가능)
    d1.pitcher.stamina = Math.min(100, (d1.pitcher.stamina||100) + 12);
    d2.pitcher.stamina = Math.min(100, (d2.pitcher.stamina||100) + 12);
    }
    for(let j=1;j<=9;j++) $('ih'+j).className = (j === i+1 ? 'cur' : '');
    if(!saved?.isBot){
    // ── TOP: 유저 공격 (공격 작전) ──
    $('game-info').textContent = `${i+1}회 초 — ${playerName} 공격`;
    updateHudScore(score.s1, score.s2, `${i+1}회초`, 'player');
    addComm(`━━━━ ${i+1}회 초 | ${playerName} 공격 ━━━━`,'c-inn');
    topRuns = await playHalfLive(d1,d2,ptr1,false,i,score,'red','blue','player',true,
        {saved,ptr1,ptr2,topRuns:0});
    if(_stale()) return;
    inningSkip = false;
    /* ══ v213 [#29][#32][#33] 반이닝 경계 정리 ═══════════════════════════════════
       [#29] 스킵 직후 야수가 엉뚱한 자리에 얼어붙은 채 이닝 자막과 0.8초가 지나가고,
             다음 반이닝이 시작되는 순간 9명이 **순간이동**했다(정위치 확정이 그때뿐이었다).
             inningSkip 을 끈 뒤이므로 returnFielders 는 실제로 걸어서 복귀하고,
             그 시간은 아래 sleep(800) 이 어차피 쓰던 시간에 흡수된다(순증 0).
       [#32] 귀구가 회수되지 않아 공이 옛 포수 미트에 **보이는 채로** 남고, 그 사이
             유니폼과 이름표가 통째로 바뀌었다.
       [#33] 끝내기는 3아웃이 아니다 — 덮어쓰지 않는다. */
    try{ await awaitBallHome(); }catch(e){}
    if(_stale()) return;
    SC.ball.vis = false;
    await returnFielders(320);
    if(_stale()) return;
    if(Math.abs(camZoom-idleZoom())>0.02) camToIdle(320);
    if(!G._halfEndedByWalkoff) updateSbStatus(3, [null,null,null]);
    $('s1-'+(i+1)).textContent = topRuns;
    $('s1-'+(i+1)).style.color = topRuns > 0 ? '#22c55e' : '#ffb300';
    $('t1-tot').textContent = score.s1;
    updateHudScore(score.s1, score.s2, `${i+1}회초`, 'player');
    try{ if(typeof SFX!=='undefined' && !gameSkipped && !inningSkip) SFX.play('inning_end',{gain:0.8}); }catch(e){}
    addComm(`📊 ${i+1}회 초 종료 — ${playerName} ${topRuns}점 (누계 ${score.s1})`,'c-inn');
    await clearRunnersGraceful();
    if(_stale()) return;
    // v87: 9회초가 끝났을 때 홈팀(말 공격 = AI)이 이미 리드 중이면
    //   9회말은 치르지 않는다(KBO 규칙 — 홈팀 승리 확정). 점수판은 'X' 표기.
    if(i === 8 && score.s2 > score.s1){
      $('s2-9').textContent = 'X';
      $('s2-9').style.color = '#7a90b0';
      addComm(`🏁 홈팀 리드 — 9회말은 진행하지 않습니다 (경기 종료)`,'c-inn');
      r.innings.push({inning:9, top:{runs:topRuns}, bot:{runs:'X'}});
      break;
    }
    }
    // ── BOT: AI 공격 / 유저 수비 (수비 작전) ──
    if(_stale()) return;
    $('game-info').textContent = `${i+1}회 말 — ${aiName} 공격`;
    updateHudScore(score.s1, score.s2, `${i+1}회말`, 'ai');
    addComm(`━━━━ ${i+1}회 말 | ${aiName} 공격 ━━━━`,'c-inn');
    const botRuns = await playHalfLive(d2,d1,ptr2,true,i,score,'blue','red','ai',true,
        {saved:saved?.isBot?saved:null,ptr1,ptr2,topRuns});
    if(_stale()) return;
    inningSkip = false;
    // v213 [#29][#32][#33]: 초 공격과 같은 경계 정리.
    try{ await awaitBallHome(); }catch(e){}
    if(_stale()) return;
    SC.ball.vis = false;
    await returnFielders(320);
    if(_stale()) return;
    if(Math.abs(camZoom-idleZoom())>0.02) camToIdle(320);
    if(!G._halfEndedByWalkoff) updateSbStatus(3, [null,null,null]);
    $('s2-'+(i+1)).textContent = botRuns;
    $('s2-'+(i+1)).style.color = botRuns > 0 ? '#22c55e' : '#ffb300';
    $('t2-tot').textContent = score.s2;
    updateHudScore(score.s1, score.s2, `${i+1}회말`, 'ai');
    // v213 [#34]: 초 공격 뒤에만 나던 이닝 종료음 — 말 공격 뒤에도 울린다.
    try{ if(typeof SFX!=='undefined' && !gameSkipped && !inningSkip) SFX.play('inning_end',{gain:0.8}); }catch(e){}
    addComm(`📊 ${i+1}회 말 종료 — ${aiName} ${botRuns}점 (누계 ${score.s2})`,'c-inn');
    await clearRunnersGraceful();
    if(_stale()) return;
    r.innings.push({inning:i+1, top:{runs:topRuns}, bot:{runs:botRuns}});
    // 클리닝 타임 (스킵 모드에서는 광고 건너뜀)
    if(i === 4 && !gameSkipped){
      addComm(`🏟️ 클리닝 타임 — 잠시 후 6회가 시작됩니다`,'c-inn');
      await sleep(800);
      if(_stale()) return;
      if(typeof C9Major!=='undefined'){ await C9Major.idle(2200); if(_stale()) return; }   // v266: 5회 마지막 플레이의 A급(삼중살 등)을 광고가 덮지 않게
      await new Promise(resolve=>{showAd('cleaning', resolve);});
      if(_stale()) return;   // 광고 동안 새 경기가 시작됐다 — 이 경기는 여기서 끝(화면도 건드리지 않는다)
      goScreen('game');
    }
  }
  if(_stale()) return;
  r.score1 = score.s1; r.score2 = score.s2;
  if(gameSkipped){ for(let j=1;j<=9;j++) $('ih'+j).className=''; }
  if(!gameSkipped && typeof C9Major!=='undefined'){ await C9Major.idle(2200); if(_stale()) return; }   // v266: 끝내기 등 A급 연출(1.93초)이 결과 화면에 잘리지 않게
  addComm(`━━━━━━━ 경기 종료! ━━━━━━━`,'c-inn');
  await sleep(800);
  if(_stale()) return;
  showResult();
}

