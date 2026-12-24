/* ══════════════════════════════════════════════════════════════
   07-main.js — 결과 화면, 경기 레이아웃, 초기화 진입점
   원본 game.js 6901~7002행에서 분할 (v95).
   ※ 클래식 스크립트다. 파일 간 전역 스코프를 공유하므로 로드 순서가
     곧 의존 순서다. game.html 의 <script> 순서를 바꾸지 말 것.
     (인라인 onclick 60곳이 전역 함수를 참조해 ES module 로 못 바꾼다)
   ══════════════════════════════════════════════════════════════ */

// ════════════════════════════════ RESULT ════════════════════════════════
function showResult(){
  if(!gamePlaying || !window.C9Interrupted.complete()) return;
  gamePlaying=false;
  if(typeof cancelMatchFx==='function') cancelMatchFx();   // v266: 결과 화면 뒤에 판정 연출이 남지 않게
  showGameHud(false);
  G.morale={s1:0,s2:0};
  const _mb=document.getElementById('morale-badge');if(_mb)_mb.style.display='none';
  hideMoraleTip();
  const r=G.battle.result;
  const won=r.score1>r.score2;
  const draw=r.score1===r.score2;
  /* v239: 등락폭은 **경기 시작 시 실제 승점 구간**으로 정한다(src/01-rank.js rankDelta) — 승 +25 · 무 0 · 패 −10/−15/−20/−25. 최저 0점.
     보호 구간(진입점 − 25 까지)에서도 실제 승점은 그대로 깎는다. ratingDelta 는 실제로 바뀐 양이다(0점 바닥에서는 덜 깎인다). */
  const rpBefore=rankInt(G.player.points2);
  const rpStart=(G.battle && typeof G.battle.rankStart==='number') ? G.battle.rankStart : rpBefore;
  if(won) G.player.wins++; else if(!draw) G.player.losses++;   // v120: 컨페티는 종료 연출 안에서 터뜨린다
  G.player.points2=rankApplyDelta(rpBefore, rankDelta(rpStart, won?'win':(draw?'draw':'lose'), G.battle && G.battle.match ? G.battle.match.level : null));
  const ratingDelta=G.player.points2-rpBefore;
  // v114: 티어 보상 배율 적용(TIER_TABLE.bonus). v113 까지는 고정값이었다.
  const pointsReward=applyTierBonus(won?250:(draw?100:50), G.player.tier);
  G.player.points+=pointsReward;
  // v169: 주간 리더보드 집계(월요일 04시 리셋). 승점 증감과 홈런을 함께 쌓는다.
  try{ lbAddWeekly(ratingDelta, won?'w':(draw?'d':'l'),
        (G.battle && G.battle.box && G.battle.box.player)
          ? G.battle.box.player.batters.reduce((a,b)=>a+(b.hr|0),0) : 0); }catch(e){}
  const oldTier=G.player.tier;
  updateTier();
  try{ rankOnGame(ratingDelta!==0); }catch(e){ console.warn('[rank] 집계 실패', e); }   // v239: 시즌 정상 완료 경기 수 · 최근 경기 시각(챌린저 자격)
  const savedRecord=saveGameRecord();
  try{ accumulateCareer(savedRecord); }catch(e){ console.warn('[career] 누적 실패', e); }   // v110
  try{ if(window.Season) Season.onGame(savedRecord, won, draw); }catch(e){ console.warn('[season] 집계 실패', e); }   // v217 시즌 미션
  saveGame();                       // v86: 승패·승점·티어·포인트 확정 후 저장
  renderPostGameResult(savedRecord,pointsReward,ratingDelta,oldTier);

  // v105: 마지막 아웃 뒤 곧바로 결과 화면으로 넘어가 마무리가 없었다.
  //   경기 종료 배너를 한 박자 넣고, 티어가 올랐으면 승급 연출까지 이어 붙인다.
  //   v121: 강등도 같은 연출 구조로 알려 준다(톤만 절제).
  const rankNow = tierRank2(G.player.tier), rankOld = tierRank2(oldTier);
  const changed = rankNow !== rankOld;
  /* v239: 최초 티어 달성 보상(시즌 · 티어별 1회 · 재승급 때는 없음) — 판정 · 지급은 Api.claimTierReward 가 한다. 알림은 결과 화면에 들어간 뒤. */
  const firstReward = (rankNow > rankOld) ? rankClaimFirstReward() : Promise.resolve(null);
  playGameEndFx(won ? 'win' : (draw ? 'draw' : 'lose'), r.score1, r.score2)
    .then(()=> changed ? playTierChangeFx(oldTier, G.player.tier, rankNow > rankOld) : null)
    .then(()=>{ goScreen('result'); gamePlaying=false; gameSkipped=false; refreshRematchBtn(); return firstReward; })
    .then(rw=>{ if(rw) rankRewardToast(rw); });
}

/* ════════════════════════ v167: 한 판 더 ════════════════════════
   결과 화면 우측 상단에서 라인업 확인 없이 곧바로 재대전한다.
   · 대전권 아이콘을 라벨 앞에 붙여 소모 사실을 명시한다.
   · 대전권이 없으면 광고 시청 선택지를 띄운다.
   목적은 '마찰 제거' 하나뿐이므로 중간 확인 단계를 넣지 않는다.
   ═══════════════════════════════════════════════════════════════ */
function refreshRematchBtn(){
  const b = document.getElementById('post-rematch');
  if(!b) return;
  if(typeof ticketTick==='function') ticketTick();
  const n = G.player.tickets|0;
  const cnt = b.querySelector('.rm-n');
  if(cnt) cnt.textContent = n;
  b.classList.toggle('empty', n <= 0);
  const t = b.querySelector('.rm-t');
  if(t) t.textContent = '한 판 더';
  const sub = document.getElementById('post-rematch-sub');
  if(sub){
    sub.textContent = (n > 0) ? '' : (typeof ticketRemainText==='function' ? ticketRemainText() : '');
    sub.hidden = (n > 0);
  }
}

function rematchNow(){
  if((G.player.tickets|0) > 0){ startBattle(); return; }
  // 대전권 부족 — 광고로 충전하거나 로비로 돌아간다.
  gameConfirm('대전권 부족',
    '대전권이 없습니다.\n광고를 시청하고 대전권 1장을 받으시겠습니까?\n\n'
      + (typeof ticketRemainText==='function' ? ('자동 회복: ' + ticketRemainText()) : ''),
    ()=>{
      showAd('ticket',(adToken)=>{ Api.claimAdReward('ticket', adToken||null).then(r=>{
        if(!r.ok){ gameToast('지급 실패', r.message, '#ff6b6b'); goScreen('result'); return; }
        saveGame();
        gameToast('대전권 지급 완료','대전권 1장을 획득했습니다.','#22c55e');
        startBattle();
      });});
    },'▶ 광고 보고 받기');
}

// 티어 순번 — LB_TIER_STEP 배열 순서를 그대로 쓴다
function tierRank2(name){
  const i = LB_TIER_STEP.findIndex(t=>t[0]===name);
  return i < 0 ? 0 : i;
}

// ── 경기 종료 연출 (v120) ──
//  구성: ① 딤 + 라인 전개 → ② 스코어 카운트업 → ③ 결과 스탬프 + 결과별 이펙트
//  v119 까지의 문제 두 가지를 함께 고친다.
//   (1) 스킵으로 경기를 끝내면 연출이 통째로 생략돼 "바로 결과창"이 됐다.
//       스킵은 '중계를 건너뛰는' 조작이지 '결과를 건너뛰는' 조작이 아니므로,
//       스킵일 때도 축약본(약 1.1초)을 보여준다. 화면을 누르면 언제든 즉시 종료된다.
//   (2) 승리 컨페티가 showResult() 초입에서 터져 딤(z-index 9550) 뒤에 가려졌다.
//       스탬프 시점에 연출 안에서 터뜨리고 컨페티 레이어를 딤 위로 올린다.
function playGameEndFx(kind, s1, s2){
  return new Promise(resolve=>{
    const reduce = c9Reduced();
    // v258: 연출 효과 끔 = 콘페티도 없다(설정 설명 '콘페티·승패 연출·캐릭터 움직임'). 예전 동작 줄이기 분기는 여기서 콘페티를
    //  터뜨렸는데 애니메이션이 꺼져 있어 노란 섬광 두 덩이와 조각 한 줄이 멈춘 채 5.2초 남았다(v258 검토).
    if(reduce){ resolve(); return; }

    const fast = !!gameSkipped;                       // 스킵 시 축약본
    const T = fast ? {line:200, count:340, stamp:240, hold:300}
                   : {line:420, count:640, stamp:420, hold:740};
    const label = kind==='win' ? 'WIN' : kind==='lose' ? 'LOSE' : 'DRAW';
    const ko    = kind==='win' ? '승리' : kind==='lose' ? '패배' : '무승부';

    try{ if(typeof SFX!=='undefined') SFX.play(kind==='win'?'win':(kind==='lose'?'lose':'draw')); }catch(e){}
    const el = document.createElement('div');
    el.id = 'game-end-fx';
    el.className = 'ge-' + kind + (fast ? ' ge-fast' : '');
    el.style.setProperty('--geLine', T.line + 'ms');
    // v124: 방사형(스포크) 배경은 특정 국가의 깃발을 연상시킬 수 있어 전면 교체한다.
    //   대신 ① 숨쉬듯 밝기가 변하는 원형 글로우 ② 천천히 떠다니는 입자 ③ 대각선 광띠
    //   세 레이어를 무한 루프로 겹친다. 탭을 기다리며 멈춰 있어도 화면이 살아 있게 만든다.
    const motes = Array.from({length:16},(_,i)=>
        '<span class="ge-mote" style="--mx:'+(4+Math.random()*92).toFixed(1)+'vw;'
      + '--my:'+(12+Math.random()*76).toFixed(1)+'vh;--ms:'+(3+Math.random()*4).toFixed(1)+'px;'
      + '--md:'+(Math.random()*5).toFixed(2)+'s;--mt:'+(5.5+Math.random()*4).toFixed(1)+'s"></span>').join('');
    el.innerHTML =
        '<div class="ge-aura"></div>'
      + '<div class="ge-sweep"></div>'
      + '<div class="ge-motes">' + motes + '</div>'
      + '<div class="ge-vig"></div>'
      + '<div class="ge-line"></div>'
      + '<div class="ge-box">'
      +   '<div class="ge-kicker">GAME SET</div>'
      +   '<div class="ge-teams"><span>우리</span><span>상대</span></div>'
      +   '<div class="ge-score"><b class="ge-s1">0</b><small>:</small><b class="ge-s2">0</b></div>'
      +   '<div class="ge-label">' + label + '<span>' + ko + '</span></div>'
      + '</div>'
      + '<div class="ge-line ge-line2"></div>'
      + '<div class="ge-skip">화면을 누르면 건너뜁니다</div>'
      + '<div class="ge-next">탭하여 결과 보기</div>';
    document.body.appendChild(el);

    const n1 = el.querySelector('.ge-s1'), n2 = el.querySelector('.ge-s2');
    let done = false, raf = 0, confettiFired = false;
    const timers = [];
    const at = (ms, fn) => timers.push(setTimeout(fn, ms));

    // v123: 자동으로 결과창까지 넘어가던 것을 2단 탭으로 바꾼다.
    //   ① 연출 진행 중 탭 → 남은 연출을 즉시 완료 상태로 만든다(건너뛰기)
    //   ② 연출이 끝난 상태에서 탭 → 결과창으로 진행
    //   "승리 연출이 순식간에 지나간다"는 문제를 타이머가 아니라 사용자 입력으로 끊는다.
    let settled = false;
    const settle = ()=>{                       // 연출을 최종 상태로 고정
      if(settled) return; settled = true;
      cancelAnimationFrame(raf);
      timers.forEach(clearTimeout);
      n1.textContent = s1; n2.textContent = s2;
      el.classList.add('ge-counting','ge-counted','ge-stamped','ge-settled');
      if(s1 !== s2){
        (s1 > s2 ? n1 : n2).classList.add('ge-hi');
        (s1 > s2 ? n2 : n1).classList.add('ge-lo');
      }
      if(kind === 'win' && !confettiFired){ confettiFired = true; try{ confettiBurst(); }catch(e){} }
    };
    const finish = ()=>{
      if(done) return; done = true;
      cancelAnimationFrame(raf);
      timers.forEach(clearTimeout);
      el.removeEventListener('pointerdown', onTap);
      window.removeEventListener('keydown', onTap);
      if(el.parentNode) el.remove();
      resolve();
    };
    const onTap = ()=>{ if(!settled) settle(); else finish(); };
    el.addEventListener('pointerdown', onTap, {passive:true});
    window.addEventListener('keydown', onTap);

    // ② 스코어 카운트업 — 최종값에서 멈추며 임팩트 펄스
    at(T.line, ()=>{
      el.classList.add('ge-counting');
      const t0 = performance.now(), dur = T.count;
      const ease = t => 1 - Math.pow(1 - t, 3);
      const step = now => {
        const k = Math.min(1, (now - t0) / dur), e = ease(k);
        n1.textContent = Math.round(s1 * e);
        n2.textContent = Math.round(s2 * e);
        if(k < 1){ raf = requestAnimationFrame(step); }
        else{
          n1.textContent = s1; n2.textContent = s2;
          el.classList.add('ge-counted');
          if(s1 !== s2) (s1 > s2 ? n1 : n2).classList.add('ge-hi'),
                        (s1 > s2 ? n2 : n1).classList.add('ge-lo');
        }
      };
      raf = requestAnimationFrame(step);
    });

    // ③ 결과 스탬프 + 결과별 이펙트
    at(T.line + T.count, ()=>{
      el.classList.add('ge-stamped');
      if(kind === 'win' && !confettiFired){ confettiFired = true; try{ confettiBurst(); }catch(e){} }
    });
    // 연출이 다 끝나면 '탭하여 결과 보기'를 띄우고 입력을 기다린다(자동 진행 없음).
    at(T.line + T.count + T.stamp + T.hold, ()=>{ settled = true; el.classList.add('ge-settled'); });
    // 안전장치: 화면을 방치해도 멈춰 있지 않도록 20초 뒤 자동 진행(정상 흐름은 탭)
    at(T.line + T.count + T.stamp + T.hold + 20000, finish);
  });
}

// ── 티어 변경 연출 (v123) ──
//  v121 은 총 2.3초에 아이콘 교체가 몰려 있어 "지나가 버린다"는 지적을 받았다.
//  전체 길이를 약 3배(6.6초)로 늘리고 4단계로 쪼갠다. 각 단계는 클래스로 CSS 를 깨운다.
//    s1 0.0~0.9s  등장 — 딤·킥커·옛 아이콘 제시
//    s2 0.9~1.9s  옛 아이콘 퇴장
//    s3 1.9~3.3s  새 아이콘 낙하 + 링 확산 + 임팩트
//    s4 3.3~4.6s  티어명 전환(from 감광 → to 강조)
//       4.6~6.6s  유지
//  자동 진행이 아니라 '탭하여 계속'으로 끊는다(종료 연출과 동일한 2단 탭 규칙).
function playTierChangeFx(fromTier, toTier, up){
  return new Promise(resolve=>{
    const reduce = c9Reduced();
    if(reduce){ resolve(); return; }
    try{ if(typeof SFX!=='undefined') SFX.play(up?'tierup':'tierdown'); }catch(e){}
    const el = document.createElement('div');
    el.id = 'tier-up-fx';
    el.className = (up ? 'tu-up' : 'tu-down') + ' tu-s0';
    const tuMotes = Array.from({length:14},(_,i)=>
        '<span class="ge-mote" style="--mx:'+(4+Math.random()*92).toFixed(1)+'vw;'
      + '--my:'+(12+Math.random()*76).toFixed(1)+'vh;--ms:'+(3+Math.random()*4).toFixed(1)+'px;'
      + '--md:'+(Math.random()*5).toFixed(2)+'s;--mt:'+(5.5+Math.random()*4).toFixed(1)+'s"></span>').join('');
    el.innerHTML =
        '<div class="ge-sweep"></div>'
      + '<div class="ge-motes">' + tuMotes + '</div>'
      + '<div class="tu-glow"></div>'
      + '<div class="tu-box">'
      +   '<div class="tu-kicker">' + (up ? 'TIER UP' : 'TIER DOWN') + '</div>'
      +   '<div class="tu-icons">'
      +     '<img class="tu-ic tu-old" src="' + tierIcon(fromTier) + '" alt="">'
      +     '<img class="tu-ic tu-new" src="' + tierIcon(toTier)   + '" alt="">'
      +     '<span class="tu-ring"></span><span class="tu-ring tu-ring2"></span>'
      +   '</div>'
      +   '<div class="tu-flow"><span class="tu-from">' + fromTier + '</span>'
      +     '<span class="tu-arrow">▸</span>'
      +     '<span class="tu-to">' + toTier + '</span></div>'
      +   '<div class="tu-sub">' + (up ? '티어가 올랐습니다' : '티어가 내려갔습니다') + '</div>'
      + '</div>'
      + (up ? Array.from({length:20},(_,i)=>
          '<span class="tu-sp" style="--a:'+(i*18)+'deg;--d:'+(i%5*90)+'ms"></span>').join('') : '')
      + '<div class="tu-next">탭하여 계속</div>';
    document.body.appendChild(el);

    let done=false, settled=false;
    const timers=[];
    const at=(ms,fn)=>timers.push(setTimeout(fn,ms));
    const stage=(n)=>{ el.classList.remove('tu-s0','tu-s1','tu-s2','tu-s3','tu-s4');
                       el.classList.add('tu-s'+n); };
    const settle=()=>{                      // 남은 단계를 즉시 최종 상태로
      if(settled) return; settled=true;
      timers.forEach(clearTimeout);
      el.classList.add('tu-swap');
      stage(4); el.classList.add('tu-settled');
    };
    const finish=()=>{ if(done) return; done=true;
      timers.forEach(clearTimeout);
      el.removeEventListener('pointerdown', onTap);
      window.removeEventListener('keydown', onTap);
      if(el.parentNode) el.remove();
      resolve(); };
    const onTap=()=>{ if(!settled) settle(); else finish(); };
    el.addEventListener('pointerdown', onTap, {passive:true});
    window.addEventListener('keydown', onTap);

    at(60,   ()=>stage(1));
    at(900,  ()=>stage(2));
    at(1900, ()=>{ el.classList.add('tu-swap'); stage(3); });
    at(3300, ()=>stage(4));
    at(4600, ()=>{ settled=true; el.classList.add('tu-settled'); });
    at(24600, finish);   // 안전장치: 방치 시 자동 진행
  });
}
// 이전 이름 호환 — 다른 곳에서 부를 수 있어 남겨 둔다.
function playTierUpFx(fromTier, toTier){ return playTierChangeFx(fromTier, toTier, true); }

// ══════════════════════ v86: 경기 중 라인스코어 오버레이 ══════════════════════
//  v85 까지 #sb-board 는 경기 중 hide-in-game(display:none)이라 이닝별 점수를 볼 수 없었다.
//  경기 레이아웃(캔버스 높이)을 건드리지 않도록 별도 오버레이로 제공한다.
//  진입점: 경기 화면 우상단 HUD 스코어 박스 탭.
function openLiveScoreboard(){
  if(document.getElementById('live-sb')) return;
  const g = (typeof G!=='undefined') && G.battle && G.battle.result;
  const n1 = (document.getElementById('sb-n1')||{}).textContent || '유저';
  const n2 = (document.getElementById('sb-n2')||{}).textContent || '상대';
  const cell = (t,i)=>{ const e=document.getElementById('s'+t+'-'+i); const v=e?e.textContent.trim():''; return v===''?'-':v; };
  const curInn = (document.getElementById('hud-inn')||{}).textContent || '';
  const nowNo = parseInt(curInn,10) || 0;
  const row = (name,t,tot)=>`<tr><td>${name}</td>`+
    [1,2,3,4,5,6,7,8,9].map(i=>`<td class="${i===nowNo?'cur':''}">${cell(t,i)}</td>`).join('')+
    `<td class="tot">${tot}</td></tr>`;
  const t1=(document.getElementById('t1-tot')||{}).textContent||'0';
  const t2=(document.getElementById('t2-tot')||{}).textContent||'0';
  const wrap=document.createElement('div');
  wrap.id='live-sb';
  wrap.innerHTML=`<div class="lsb" role="dialog" aria-label="이닝별 점수판">
    <h4>SCORE BOARD — ${curInn}</h4>
    <table><thead><tr><th>팀</th>${[1,2,3,4,5,6,7,8,9].map(i=>`<th>${i}</th>`).join('')}<th>R</th></tr></thead>
    <tbody>${row(n1,1,t1)}${row(n2,2,t2)}</tbody></table>
    <button class="lsb-x" type="button">닫기</button></div>`;
  const close=()=>wrap.remove();
  wrap.addEventListener('click', e=>{ if(e.target===wrap) close(); });
  wrap.querySelector('.lsb-x').addEventListener('click', close);
  document.body.appendChild(wrap);
}
function bindLiveScoreboard(){
  const box=document.querySelector('#game-hud .hud-score');
  if(box && !box.dataset.lsbBound){
    box.dataset.lsbBound='1';
    box.setAttribute('role','button');
    box.setAttribute('title','이닝별 점수판 보기');
    box.addEventListener('click', openLiveScoreboard);
  }
}

/* v239: 승급 · 강등 판정은 src/01-rank.js 의 rankResolveTier — 진입점에 닿으면 즉시 승급, 진입점 − 25 미만이면 강등.
   챌린저는 여기서 바뀌지 않는다(매일 04시 자격 심사 — rankTick). */
function updateTier(){
  G.player.tier = rankResolveTier(G.player.tier || RANK_TIERS[0].name, G.player.points2);
}

/* ── v239: 랭크 운영의 화면 쪽 ─────────────────────────────────────────
   rankTick — 로비를 그릴 때 · 경기를 시작할 때 부른다. ① 분기가 바뀌었으면 승점 이월(80%) + 기록실 시즌 마감
   ② 하루 한 번(04시 경계 · lbToday) 챌린저 자격을 서버(Api.fetchChallenger)에 묻는다. */
function rankTick(){
  const r = rankInit();
  const carry = rankSeasonCheck();
  if(carry){
    let rec = null;
    try{ if(ensureCareer().seasonGames > 0) rec = closeSeason(carry); }catch(e){ console.warn('[rank] 시즌 마감 실패', e); }   // 한 경기도 안 치른 분기는 기록실 시즌으로 남기지 않는다
    const cur = (typeof Season!=='undefined') ? Season.current() : null;
    gameToast('시즌 종료', (rec ? `지난 시즌 성적 ${rec.w}승 ${rec.l}패${rec.d?' '+rec.d+'무':''}\n` : '')
      + `승점 ${carry.from.toLocaleString()} → ${carry.to.toLocaleString()} (종료 승점의 ${RANK_SEASON_KEEP_PCT}% 보전${carry.seasons>1?' × '+carry.seasons+'시즌':''})\n`
      + `${carry.tierFrom}${carry.tierFrom!==carry.tierTo?' → '+carry.tierTo:''} · ${cur?cur.name:'새 시즌'} 시작`, '#ffd65e');
    try{ saveGame(); }catch(e){}
  }
  const day = (typeof lbToday==='function') ? lbToday() : new Date().toDateString();
  if(r.chalDay !== day && rankSeasonIdNow()){
    r.chalDay = day;
    if(G.player.tier === RANK_CHALLENGER || rankInt(G.player.points2) >= RANK_CHAL.minPoints){
      Api.fetchChallenger().then(res=>{ if(res && res.ok) rankApplyChallenger(res.data); else r.chalDay = null; }).catch(()=>{ r.chalDay = null; });
    }
  }
  return carry;
}
/* 자격 심사 결과 반영 — 자격 미달이면 다이아몬드로(점수는 깎지 않는다 · 그 점수가 다이아몬드 강등선 아래면 보통 규칙대로 더 내려간다). */
function rankApplyChallenger(d){
  const was = G.player.tier === RANK_CHALLENGER, now = !!(d && d.challenger);
  if(was === now) return false;
  if(now){
    G.player.tier = RANK_CHALLENGER;
    gameToast('챌린저 승급', `자격 심사를 통과했습니다 — ${d.rank}위 / 정원 ${d.quota}명`, '#ffd65e');
    rankClaimFirstReward().then(rw=>{ if(rw) rankRewardToast(rw); });
  } else {
    G.player.tier = RANK_TIERS[RANK_TIERS.length-1].name;
    updateTier();
    gameToast('챌린저 자격 재심사', `자격을 채우지 못해 ${G.player.tier}(으)로 전환됩니다. 승점은 그대로입니다.`, '#7a90b0');
  }
  try{ saveGame(); if(typeof LB!=='undefined' && LB.render) LB.render(); }catch(e){}
  return true;
}
function rankClaimFirstReward(){
  return Api.claimTierReward().then(res=>{
    if(!res || !res.ok || !res.data || !res.data.tiers || !res.data.tiers.length) return null;
    try{ saveGame(); }catch(e){}
    return res.data;
  }).catch(()=>null);
}
function rankRewardToast(rw){
  gameToast('최초 티어 달성 보상', rw.tiers.join(' · ') + ' 달성\n+' + (rw.points|0).toLocaleString() + ' P', '#22c55e');
  try{ if(typeof LB!=='undefined' && LB.renderHud) LB.renderHud(); }catch(e){}
}

function confettiBurst(){
  // v126: 대각 상향 발사 + 확산 대폭 확대.
  //   v125 는 포구를 화면 중단(58vh)에 두고 상승 높이를 이동 거리의 13% 정도만 줬다.
  //   → 발사 직후 궤적이 거의 수평이고, 곧바로 수직 낙하만 남아 "수직으로 쏜다"는 인상이 됐다.
  //   이번엔 실제 파티 포퍼처럼 **화면 하단 양 모서리에서 안쪽 위로** 쏜다.
  //     ① 발사각 θ 를 32~72° 로 뽑고, 뷰포트 종횡비를 반영해 상승량을 역산한다
  //        (vw·vh 단위가 다르므로 tanθ 에 W/H 를 곱해야 화면상 각도가 맞는다)
  //     ② 착지 x 를 화면 밖(-10~110vw)까지 넓혀 확산 범위를 키운다
  //     ③ 상승 구간을 전체의 30% 로 늘려 대각선 상승이 눈에 보이게 한다
  const c = $('confetti');
  if(!c) return;
  if(c.parentNode !== document.body) document.body.appendChild(c);
  c.innerHTML = '';
  const colors = ['#ffd700','#ff5252','#42a5f5','#4caf50','#ab47bc','#ff9800','#00bcd4','#fff1a8','#ff4fa3'];
  const N = 44;                                   // 포당 입자 수 (레이어가 5단이라 과밀 방지)
  const AR = (window.innerWidth || 390) / (window.innerHeight || 844);   // vh↔vw 보정
  const frag = document.createDocumentFragment();
  [-1, 1].forEach(dir=>{
    const originVw = dir < 0 ? -2 : 102;
    const fl = document.createElement('span');
    fl.className = 'cflash ' + (dir>0 ? 'cflash-r' : 'cflash-l');
    frag.appendChild(fl);
    for(let i=0;i<N;i++){
      // 착지 x 를 화면 밖까지 균등 배분 → 확산 폭 확대
      const slot = (i + Math.random()) / N;
      const targetVw = -10 + slot * 120;
      const travel = targetVw - originVw;
      const dist = Math.abs(travel);
      const deg  = 32 + Math.random()*40;                       // 발사각 32~72°
      const rise = Math.min(88, Math.max(10, dist * Math.tan(deg*Math.PI/180) * AR));
      const xd   = 0.34 + (dist / 120) * 0.40;                  // 멀리 갈수록 오래 = 더 빠르게
      const fall = rise + 24 + Math.random()*26;                // 정점에서 화면 아래까지
      const dur  = 2.4 + Math.random()*1.8;
      const delay= Math.random()*0.10;
      const sway = (8 + Math.random()*18).toFixed(1);
      const cx = document.createElement('span');
      cx.className = 'cx';
      cx.style.cssText = `left:${originVw}vw;--x:${travel.toFixed(1)}vw;`
        + `--xd:${xd.toFixed(2)}s;--delay:${delay.toFixed(2)}s`;
      // 상승과 낙하를 별도 레이어로 분리한다.
      //   한 키프레임에 넣으면 상승 정점 시점(%)이 전체 체공 시간에 묶여
      //   가로 폭발(0.3~0.7s)보다 한참 뒤에 정점이 와서 발사각이 얕아 보였다.
      //   상승 시간을 폭발 시간(xd)과 같게 두면 화면상 발사각이 설계각(θ)과 일치한다.
      const cy = document.createElement('span');
      cy.className = 'cy';
      cy.style.cssText = `--rise:${rise.toFixed(1)}vh;--rd:${xd.toFixed(2)}s;--delay:${delay.toFixed(2)}s`;
      const cf = document.createElement('span');
      cf.className = 'cf';
      cf.style.cssText = `--fall:${fall.toFixed(1)}vh;--dur:${dur.toFixed(2)}s;`
        + `--fdelay:${(delay + xd).toFixed(2)}s`;
      const cw = document.createElement('span');
      cw.className = 'cw';
      cw.style.cssText = `--sway:${sway}px;--sd:${(0.7+Math.random()*0.9).toFixed(2)}s;--delay:${delay.toFixed(2)}s`;
      const cb = document.createElement('i');
      cb.className = 'cb';
      const ribbon = Math.random() < 0.26;
      cb.style.cssText = `background:${choice(colors)};--rot:${Math.round(Math.random()*1000-500)}deg;`
        + `--dur:${dur.toFixed(2)}s;--delay:${delay.toFixed(2)}s;`
        + (ribbon
            ? `width:${(Math.random()*2+3).toFixed(1)}px;height:${(Math.random()*10+16).toFixed(1)}px;`
            : `width:${(Math.random()*4+6).toFixed(1)}px;height:${(Math.random()*7+8).toFixed(1)}px;`)
        + (Math.random()<0.24 ? 'border-radius:50%;' : '');
      cw.appendChild(cb); cf.appendChild(cw); cy.appendChild(cf); cx.appendChild(cy); frag.appendChild(cx);
    }
  });
  c.appendChild(frag);
  clearTimeout(c._clr);
  c._clr = setTimeout(()=>{ c.innerHTML=''; }, 5200);
}

// ════════════════════════════════ INIT ════════════════════════════════
window.addEventListener('message', e=>{
  if(e && e.data === 'CALLUP9_START') startGame();
});
ensureCommonNavs();
seedHistory();
syncCommonNav('title');
initCanvas();


