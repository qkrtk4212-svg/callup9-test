/* v243 2차 [사용자 지시 35차 · 12/10] — 18 · 19 · 20 뒤에 얹는다(게임 상태 · 판정 · 기록은 건드리지 않는다. 모양 · 카메라 목표 · 그리는 자리만).
   ① 점수판 로고: 유저 = 프사(01-data avatarById · 로비와 같은 그림) · AI 상대 = 공 모양(유저 프사가 '야구공'이면 글자 'AI').
   ② 이력 칩: 코스 글자를 data-c 로 적어 CSS 가 v241 코스 색을 입힌다. 접힌 칩이 2줄을 넘어 가려지면 '전체 이력 ›' 을 보인다.
   ⑤ 투구 반원: 전력투구 · 거르기 · 투수 교체 단추 글자를 [아이콘][글자][상태] 조각으로 나눈다(textContent 는 그대로 —
      엔진이 단 onclick 과 검사기의 글자 찾기가 그대로 산다). 엔진이 구종 · 전력을 누를 때마다 innerHTML 을 새로 그리므로 매번 다시 나눈다.
   ⑥ 기본 배율 — '현행 표시(배율 숫자) 기준 모바일 190% · 710 · 800 · PC 250%'.
      PC = 00-layout-width 의 폭 토큰(경기 폭 ≥ 600 — 710×800 · 800 폭 포함)이면서 높이 > 540. 짧은 가로 폰(19 · 20 의 넓은 카메라)은
      그 맞춤을 그대로 쓰고, 그 밖의 가로 폰(높이 ≤ 540)은 모바일 190%.
      [함정] CAM_IDLE_ZOOM(1.50)은 화폐단위라 손대지 않는다 — 아이들 목표(idleZoom)만 바꾼다(06-render v216 주석).
   ⑦ PC 카메라 — '250% 상태에서 약간 화면을 올릴 것'. 06 camIdlePoint 는 중견수 머리까지 담으려고 홈을 노출 높이의 아래 끝(0.93~0.97)까지
      내리는데, 250% 에서는 어차피 외야가 다 안 담겨 타자 · 포수만 아래 UI 쪽에 붙었다. PC 에서는 홈을 노출 높이 0.88 아래로 내리지 않는다.
   ⑧ PC 이름표 — 구장 캔버스는 PC 에서도 버퍼를 2배로 그려 image-rendering:pixelated 로 줄여 보인다(06 syncSize · 02-main.css 245).
      이름표 글자가 그 안에서 카메라 배율과 함께 커지고 작아지고, 최근접 축소로 획이 깨졌다. PC 에서는 이름표만
      구장 위 겹 캔버스(실제 devicePixelRatio · 부드러운 보간)에 화면 고정 크기(12px)로 그린다. 붙는 자리(머리 위 · 포수는 발 아래)와
      위 HUD 피하기는 06 drawLabel 과 같은 규칙이다. 폰(DPR ≥ 2)은 원래대로 구장 캔버스에 그린다.
   [2차 검토 고침 — 같은 날]
   R2-01 경기 창: 06 clampToIdleView(사람 · 낙구점을 '기본 시점 창' 안으로)는 아이들 배율로 창을 잡는다. 190% · 250% 로 올리자
         좌 · 우익수 제자리가 창 밖이 되어 플레이마다 안쪽으로 미끄러졌다가 제자리로 순간이동했다 → 창만 1차 배율(19 · 20 사슬)로 잰다.
   R2-02 · R2-07 '전체 이력' 단추: 펼친 동안 늘 보이고(접기), 칸 폭이 바뀌어 넘침이 생기거나 없어지면 다시 정한다.
   R2-03 PC 이름표 층은 구장 캔버스 위라 연출(A급 그림 · 배너 · 풀카운트) 위에 올라간다 → 연출이 떠 있는 동안 비운다.
   R2-08 리사이즈 재맞춤은 아이들에서 쉬는 카메라만(연출 트윈 중이면 끝난 뒤 camToIdle 이 새 아이들로 데려간다).
   D1 · D7 190% · 250% 에서 몸이 점수판 · 메뉴 밑이거나 화면 밖인 선수의 이름표(몸 없는 칩 · 글자 조각)는 그리지 않는다.
   [v244 — 2차 고침 재검토]
   · 점수판은 칩을 자르지 않고 아래로 밀어낸다(06 drawLabel v188 · v216 클램프) — 밀어낸 뒤 자리로 '글자 조각' 을 판정한다(몸이 보이는 선수 이름표가 지워지던 회귀).
   · 리사이즈가 아이들로 가는 트윈 도중이면 트윈의 끝점을 새 아이들로 바꾼다(옛 화면 크기의 아이들에 남던 문제).
   · PC 겹 캔버스: 떠오르는 글자(C급 · 구장 좌표)와 겹치는 이름표 칩은 그 글자가 사는 동안 비운다(폰은 06 이 글자를 이름표 위에 그린다).
   · 이력 띠 오른끝 흐림은 끝까지 밀면 끈다.
   [v245 — 37차] ② 머리줄 'N구 전체 이력 ›' 이 곧 단추라 늘 보인다(넘침 · 개수로 숨기던 규칙을 뗐다 — 흐림 · 맨 앞 되돌리기는 그대로).
   ⑤ 구종 알약 숙련도: 엔진 .btn-sub '유형 등급'(04-engine choosePitch — 예 '브레이킹 A')을 [유형][등급] 조각으로 나눈다(textContent 그대로).
      CSS 가 유형을 숨기고 '숙련도' + 등급 배지(카드 상세의 등급 색)를 보인다. */
(function installV243R2(){
  'use strict';
  if(window.__c9R2) return;
  const sg = document.getElementById('s-game');
  if(!sg || !window.__c9ActualHUD) return;
  const $ = id => document.getElementById(id);

  /* ── ① 점수판 로고 ── */
  function avatarNode(el, src, initial){
    if(!el) return;
    el.textContent = '';
    if(src){
      const im = new Image(); im.alt = ''; im.decoding = 'async';
      im.onerror = () => { el.textContent = initial; };
      im.src = src; el.appendChild(im);
    } else el.textContent = initial;
  }
  function ensureLogos(){
    sg.querySelectorAll('#game-hud .hud-row').forEach((r, i) => {
      if(r.querySelector('.c9-av')) return;
      const a = document.createElement('i'); a.className = 'c9-av'; a.id = 'c9-av' + (i + 1); a.setAttribute('aria-hidden', 'true');
      r.insertBefore(a, r.querySelector('.hud-tn'));
    });
  }
  function syncLogos(){
    ensureLogos();
    if(typeof G === 'undefined') return;
    const nick = (G.player && G.player.name) || '';
    const a = (typeof avatarById === 'function') ? avatarById(G.player && G.player.avatar) : null;
    const ini = (String(nick).trim().charAt(0) || '9').toUpperCase();
    avatarNode($('c9-av1'), a && a.src, ini);
    const av2 = $('c9-av2'), sameBall = !!(a && a.id === 'ball');
    avatarNode(av2, null, sameBall ? 'AI' : '');
    if(av2) av2.classList.toggle('ball', !sameBall);
  }
  if(typeof updateHudNames === 'function'){
    const updateHudNames0 = updateHudNames;
    updateHudNames = function(){ const out = updateHudNames0.apply(this, arguments); try{ syncLogos(); }catch(e){} return out; };
  }
  try{ syncLogos(); }catch(e){}

  /* ── ① 점수판 B · S · O 숫자 — 엔진이 켜는 점(updateHudCount · updateHudStatus 가 .on 을 단다)을 세어 쓴다 ── */
  function syncCount(){
    sg.querySelectorAll('#game-hud .hud-cnt-row').forEach(rw => {
      let n = rw.querySelector('.c9-cnt-n');
      if(!n){ n = document.createElement('b'); n.className = 'c9-cnt-n'; rw.appendChild(n); }
      const v = String(rw.querySelectorAll('.hud-dot.on').length);
      if(n.textContent !== v) n.textContent = v;
    });
  }
  const cntBox = sg.querySelector('#game-hud .hud-cnt');
  if(cntBox) new MutationObserver(syncCount).observe(cntBox, { subtree: true, attributes: true, attributeFilter: ['class'] });
  syncCount();

  /* ── ② 이력 칩 ── */
  const list = $('c9-history-list'), more = $('c9-history-more');
  function chipify(fromList){
    if(!list) return;
    list.querySelectorAll('.c9-history-item').forEach(it => {
      const c = it.querySelector('.c9-history-course');
      const v = c ? c.textContent.trim() : '';
      if(it.dataset.c !== v) it.dataset.c = v;
    });
    // v245: 단추(머리줄)는 늘 보인다 — 여기서는 넘침 흐림과 맨 앞 되돌리기만 정한다
    const open = sg.classList.contains('c9-history-open');
    // v244(검토 ui-1): 목록을 새로 그리면(새 공) 맨 앞(왼쪽 = 가장 최근 칩)으로 — 끝까지 밀어 둔 자리가 남아 새 칩이 왼쪽 밖에 숨었다
    if(fromList === true && !open && list.scrollLeft) list.scrollLeft = 0;
    const over = !!list.querySelector('.c9-history-item') && (list.scrollWidth > list.clientWidth + 1 || list.scrollHeight > list.clientHeight + 1);
    // 오른끝 흐림 = '더 있다' 표시 — 끝까지 밀었으면 끈다(마스크는 상자 기준이라 마지막 칩 끝을 계속 흐리게 했다)
    list.classList.toggle('c9-ovf', over && !open && list.scrollLeft + list.clientWidth < list.scrollWidth - 1);
    if(more && more.hidden) more.hidden = false;
  }
  if(list){
    new MutationObserver(() => chipify(true)).observe(list, { childList: true });
    // 다음 프레임에 — 감시 콜백 안에서 단추를 바꾸면 이력 상자 높이가 바뀌어 20 의 감시(이력 상자)가 'ResizeObserver loop' 오류를 낸다
    let roQ = 0;
    if(typeof ResizeObserver === 'function') new ResizeObserver(() => { if(!roQ) roQ = requestAnimationFrame(() => { roQ = 0; chipify(false); }); }).observe(list);
    list.addEventListener('scroll', () => chipify(false), { passive: true });
  }

  /* ── ⑤ 투구 반원 단추 글자 나누기 ── */
  function split(btn, withState){
    if(!btn || btn.dataset.c9Split) return;
    const t = btn.textContent, i = t.indexOf(' ');
    if(i < 1) return;
    btn.dataset.c9Split = '1';
    const ic = document.createElement('span'); ic.className = 'c9-ic'; ic.textContent = t.slice(0, i + 1);
    const rest = t.slice(i + 1), parts = [ic];
    const j = withState ? rest.lastIndexOf(' ') : -1;
    if(j > 0){
      const a = document.createElement('span'); a.className = 'c9-t'; a.textContent = rest.slice(0, j + 1);
      const b = document.createElement('span'); b.className = 'c9-s'; b.textContent = rest.slice(j + 1);
      parts.push(a, b);
    } else { const a = document.createElement('span'); a.className = 'c9-t'; a.textContent = rest; parts.push(a); }
    btn.replaceChildren(...parts);
  }
  /* v245 ⑤ 숙련도 조각 — '유형 등급' 의 마지막 낱말이 S~D 일 때만 */
  function mastery(btn){
    const sub = btn && btn.querySelector('.btn-sub');
    if(!sub || sub.dataset.c9M) return;
    const t = sub.textContent, j = t.lastIndexOf(' '), m = j > 0 ? t.slice(j + 1).trim() : '';
    if(!/^[SABCD]$/.test(m)) return;
    sub.dataset.c9M = m; btn.dataset.m = m;
    const a = document.createElement('span'); a.className = 'c9-arch'; a.textContent = t.slice(0, j + 1);
    const g = document.createElement('b'); g.className = 'c9-pm'; g.dataset.m = m; g.textContent = t.slice(j + 1);
    sub.replaceChildren(a, g);
  }
  const btns = $('tactic-btns');
  function decoratePitch(){
    if(!btns) return;
    btns.querySelectorAll('.ptpow').forEach(b => split(b, true));
    btns.querySelectorAll('.ptibb').forEach(b => split(b, false));
    btns.querySelectorAll('.ptk').forEach(mastery);
  }
  if(btns) new MutationObserver(decoratePitch).observe(btns, { childList: true });
  split($('tactic-sub-btn'), false);

  /* ── ⑥ · ⑦ 기본 배율 · PC 시점 ── */
  const MOBILE_IDLE = 2.10, PC_IDLE = 3.00, PC_HOME_FRAC = 0.88;   // v249 [사용자 지시] 710×800 300% · 모바일 210%
  const W = window.__c9WideCamera;
  // PC = 폭 토큰 ≥ 600 이면서 높이도 넉넉한 화면(> 540 — 19 의 '짧은 화면' 기준과 같은 값). 가로로 눕힌 폰(높이 ≤ 430)은 모바일로 친다.
  const pcLike = () => !!(window.LayoutW && typeof LayoutW.is === 'function' && LayoutW.is(600)) &&
    !!(typeof cv !== 'undefined' && cv && cv.clientHeight > 540);
  const shortLand = () => !!(W && W.active());
  if(typeof idleZoom === 'function' && typeof camIdlePoint === 'function'){
    const idle20 = idleZoom, point20 = camIdlePoint;
    idleZoom = function(){ if(shortLand()) return idle20(); return pcLike() ? PC_IDLE : MOBILE_IDLE; };
    camIdlePoint = function(){
      if(shortLand()) return point20();
      { /* v249 [사용자 지시] "투수 마운드가 화면 가운데에 있을 것" — 모바일 · PC 모두 마운드가 캔버스 한가운데 */
        const z = idleZoom(); return { x: (z * TX(MOUND.x) - cvW * 0.5) / (z - 1), y: (z * TY(MOUND.y) - cvH * 0.5) / (z - 1) }; }
      // 06-render camIdlePoint 와 같은 식 — 홈의 세로 자리(frac)만 0.88 에서 멈춘다.
      const h = Math.max(2, _coverFieldH || _visibleFieldH || cvH), z = idleZoom();
      const headPx = 110 * vS * SPR_K * BG_SPR_K * z;
      const depth = (TY(PLATE.y) - TY(FHOME.cf.y)) * z + headPx;
      const behind = Math.max(0, (TY(FHOME.catcher.y) - TY(PLATE.y)) * z) + 4;
      const upper = Math.max(0.6, Math.min(0.97, 1 - behind / h));
      const frac = Math.min(upper, PC_HOME_FRAC, Math.max(0.82, (depth + 4) / h));
      return { x: (z * TX(PLATE.x) - cvW * 0.5) / (z - 1), y: (z * TY(PLATE.y) - h * frac) / (z - 1) };
    };
    // R2-01: 경기 창(사람 · 낙구점 가두기)은 1차 배율로 — 보이는 배율만 190% · 250%. 게임 좌표가 배율 지시에 끌려가지 않는다.
    /* v266: v249 가 06 idleZoom(= 이 1차 배율)까지 모바일 210% · PC 300% 로 올려 창이 다시 좁아졌다 — 430 폭 retro 에서 창 218.6~329.4 ·
       좌 · 우익수 제자리 197.6 · 350.4 → 복귀가 창 끝에서 멈췄다가 _returnOneNow 의 정위치 확정에 20.5 유닛 순간이동(visual_qa core).
       창은 v248 의 1차 배율(모바일 CAM_IDLE_ZOOM 1.50 · PC 2.00)을 넘지 않는다. 짧은 가로 폰(19 · 20 맞춤)은 그대로. 보이는 배율은 그대로. */
    const WIN_MOBILE = CAM_IDLE_ZOOM, WIN_PC = 2.00;
    const idleWin = function(){ const z = idle20(); if(shortLand()) return z;
      return Math.min(z, (window.LayoutW && typeof LayoutW.is === 'function' && LayoutW.is(600)) ? WIN_PC : WIN_MOBILE); };
    if(typeof clampToIdleView === 'function'){
      const clamp0 = clampToIdleView;
      clampToIdleView = function(){
        const iz = idleZoom, ip = camIdlePoint;
        idleZoom = idleWin; camIdlePoint = point20;
        try{ return clamp0.apply(this, arguments); }
        finally{ idleZoom = iz; camIdlePoint = ip; }
      };
    }
  }
  // 지금 트윈이 camToIdle 이 건 것인가 — 다른 트윈이 걸리면 지운다
  let idleTw = false, twN = 0;
  if(typeof tweenCamera === 'function' && typeof camToIdle === 'function'){
    const tween0 = tweenCamera, toIdle0 = camToIdle;
    tweenCamera = function(){ idleTw = false; twN++; return tween0.apply(this, arguments); };
    camToIdle = function(){ const n0 = twN, out = toIdle0.apply(this, arguments); if(twN !== n0 && _cdur > 0) idleTw = true; return out; };
    // v244(검토 ui-3): 06 syncSize 는 캔버스 폭이 바뀌면 camFX · camFY 만 비율로 옮긴다 — 트윈 중이면 시작점 · 끝점이 옛 크기 좌표로 남아
    //   다음 프레임 updateCamera 가 고정점을 옛 자리 쪽으로 튀게 했다(끝은 맞게 끝남). 같은 비율로 함께 옮긴다.
    if(typeof syncSize === 'function'){
      const sync0 = syncSize;
      syncSize = function(){ const w0 = (typeof cvW === 'number') ? cvW : 0, out = sync0.apply(this, arguments);
        if(w0 > 0 && cvW > 0 && cvW !== w0 && _cdur > 0){ const r = cvW / w0; _cfx0 *= r; _cfy0 *= r; _cfx1 *= r; _cfy1 *= r; _camTgtX *= r; _camTgtY *= r; }
        return out; };
    }
  }
  function refitIdle(){
    try{
      if(typeof cv === 'undefined' || !cv || !cv.clientWidth) return;
      _forceResync = true; syncSize();
      if(typeof refreshViewZoomBounds === 'function') refreshViewZoomBounds();
      if(_camIdleOn && !(_cdur > 0)){ const p = camIdlePoint(); camFX = p.x; camFY = p.y; camZoom = idleZoom(); _camTgtX = camFX; _camTgtY = camFY; _camTgtZ = camZoom; _cdur = 0; }
      // v244: camToIdle 이 건 트윈 도중이면 끝점만 새 아이들로 — 연출 트윈(확대 · 따라가기)은 그대로 두고 끝난 뒤 camToIdle 이 데려간다.
      //   _camIdleOn 은 확대 트윈 중에도 참으로 남으므로(06 tweenCamera 는 손대지 않는다) 따로 표시한다(idleTw).
      else if(idleTw && _cdur > 0){ const p = camIdlePoint(), z = idleZoom(); _cz1 = z; _cfx1 = p.x; _cfy1 = p.y; _camTgtX = p.x; _camTgtY = p.y; _camTgtZ = z; }
      drawScene(false); updateZoomUI();
    }catch(e){ console.warn('v243 r2 refit', e); }
  }

  /* ── ⑧ PC 이름표 겹 캔버스 ── */
  const LBL_FS = 12;
  const lblOn = () => pcLike();
  const queue = [];
  let lc = null, lctx = null, lblShown = false;
  function overlay(){
    if(lc && lc.isConnected) return lc;
    const fw = sg.querySelector('.field-w'), base = $('field-canvas');
    if(!fw || !base) return null;
    lc = document.createElement('canvas'); lc.id = 'c9-lbl-canvas'; lc.setAttribute('aria-hidden', 'true');
    base.insertAdjacentElement('afterend', lc); lctx = lc.getContext('2d');
    return lc;
  }
  /* D1 · D7: 이 프레임의 가림막(점수판 · 메뉴 — 구장 캔버스 기준 CSS px). drawScene 감싸기가 프레임마다 한 번 잰다. */
  let frameObs = null;
  function measureObs(){
    frameObs = null;
    if(typeof cv === 'undefined' || !cv || !cv.clientWidth) return;
    const cr = cv.getBoundingClientRect(), obs = [];
    // v246(38차): 사기 판(엔진이 body 에 붙인 fixed 배지)도 점수판 아래 가림막 — 보일 때만(display · visibility 로 거른다)
    for(const id of ['game-hud', 'c9-menu-toggle', 'morale-badge']){
      const e = $(id); if(!e || (id !== 'morale-badge' && !sg.contains(e))) continue;
      const r = e.getBoundingClientRect(); if(r.width < 1 || r.height < 1) continue;
      const st = getComputedStyle(e); if(st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity || '1') < 0.05) continue;
      obs.push({ l: r.left - cr.left, r: r.right - cr.left, t: r.top - cr.top, b: r.bottom - cr.top });
    }
    // 06 drawLabel 이 칩을 밀어내는 위 오버레이(점수판 등) — 이것들은 칩을 자르지 않는다(밀어낸 뒤 자리로 판정)
    const clamp = (typeof visibleTopOverlays === 'function' ? visibleTopOverlays() : []).map(o => ({ l: o.leftCss, r: o.rightCss, b: o.bottomCss }));
    frameObs = { cw: cr.width, obs, clamp, cut: obs.filter(o => !clamp.some(c => Math.abs(c.l - o.l) < 1 && Math.abs(c.r - o.r) < 1 && Math.abs(c.b - o.b) < 1)) };
  }
  // 칩(CSS px: 가운데 cx · 반폭 hw · 위 top · 아래 bot) · 몸(머리~발 가운데 midY)이 가려졌으면 true — 그리지 않는다.
  function hiddenLabel(cx, hw, top, bot, midY, above){
    const F = frameObs; if(!F) return false;
    const L = cx - hw, R = cx + hw;
    // v244(검토 ui-2): 칩 전체가 화면 위로 나갔으면 그리지 않는다 — 아래 클램프가 칩만 점수판 밑으로 끌어내려 몸 없는 이름표가 된다(PC flushLabels 의 py + padB < 0 과 같은 규칙)
    if(bot <= 0) return true;
    // 몸 가운데가 점수판 · 메뉴 밑(가로로 몸 자리 ± 6)이면 — 06 클램프가 칩만 가림막 아래로 끌어내려 몸 없는 이름표가 된다
    if(above) for(const o of F.obs) if(cx >= o.l - 6 && cx <= o.r + 6 && midY < o.b) return true;
    // 06 클램프를 먼저 따라 한다 — 위 오버레이와 가로로 겹치고 위끝이 그 아래끝보다 위면 칩을 그 아래로(+3)
    for(const o of (F.clamp || [])){ if(R <= o.l || L >= o.r || top >= o.b) continue; const d = o.b - top + 3; top += d; bot += d; }
    // 칩의 보이는 가로 길이(화면 안 · 메뉴처럼 칩을 자르는 가림막 밖)가 절반이 안 되면 글자 조각만 남는다
    let segs = [[Math.max(0, L), Math.min(F.cw, R)]];
    for(const o of (F.cut || F.obs)){
      if(bot <= o.t || top >= o.b) continue;
      const nx = [];
      for(const [a, b] of segs){ if(o.r <= a || o.l >= b){ nx.push([a, b]); continue; } if(o.l > a) nx.push([a, o.l]); if(o.r < b) nx.push([o.r, b]); }
      segs = nx;
    }
    const vis = segs.reduce((s, [a, b]) => s + Math.max(0, b - a), 0);
    return vis < (R - L) * 0.5;
  }
  if(typeof drawLabel === 'function'){
    const drawLabel0 = drawLabel;
    drawLabel = function(text, x, y, screenDy, side){
      if(typeof ctx === 'undefined' || !ctx || typeof cv === 'undefined' || !cv || !cvW) return drawLabel0.apply(this, arguments);
      const m = ctx.getTransform(), lx = TX(x), ly = TY(y) + (screenDy || 0), fy = TY(y);
      const bx = m.a * lx + m.c * ly + m.e, by = m.b * lx + m.d * ly + m.f, bfy = m.b * lx + m.d * fy + m.f;
      const k = cv.clientWidth / cvW, ov = lblOn();
      try{
        let hw, top, bot;
        if(ov){
          if(lctx || overlay()){ lctx.font = `800 ${LBL_FS}px "Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",system-ui,sans-serif`; hw = lctx.measureText(String(text)).width / 2 + 4; }
          else hw = String(text).length * LBL_FS * 0.5 + 4;
          top = by * k - (LBL_FS + 2); bot = by * k + 3;
        } else {
          const fs = Math.max(6, Math.round(6.5 * vS)), padX = Math.max(2, fs * 0.30), padY = Math.max(1.5, fs * 0.18);
          ctx.save(); ctx.font = `800 ${fs}px "Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",system-ui,sans-serif`;
          const tw = ctx.measureText(String(text)).width; ctx.restore();
          const sc = Math.hypot(m.a, m.b) * k;
          hw = (tw / 2 + padX) * sc; top = by * k - (fs + padY * 0.4) * sc; bot = top + (fs + padY * 1.4) * sc;
        }
        if(hiddenLabel(bx * k, hw, top, bot, (by + bfy) * 0.5 * k, (screenDy || 0) < 0)) return;
      }catch(e){}
      if(!ov) return drawLabel0.apply(this, arguments);
      queue.push({ text: String(text), bx, by, side });
    };
  }
  /* v244: 떠오르는 글자(06 drawFloats · 구장 좌표 C급)의 화면 사각형 — PC 겹 캔버스 칩이 그 위를 덮지 않게 */
  let floatM = null;
  if(typeof drawFloats === 'function'){
    const drawFloats0 = drawFloats;
    drawFloats = function(){ try{ floatM = (typeof floats !== 'undefined' && floats.length && ctx) ? ctx.getTransform() : null; }catch(e){ floatM = null; } return drawFloats0.apply(this, arguments); };
  }
  function floatRects(k){
    if(!floatM || typeof floats === 'undefined' || !floats.length || !lctx) return [];
    const m = floatM, now = performance.now(), sc = Math.hypot(m.a, m.b) * k, out = [];
    for(const f of floats){
      const t = (now - f.t0) / f.dur; if(!(t < 1)) continue;
      // 배지의 외곽선과 퇴장 시 상승 폭까지 예약하여 이름표 깜박임을 막습니다.
      const { x: lx, y: ly, hw, hh, rise, label } = c9CallBounds(f, lctx);
      const cx = (m.a * lx + m.c * ly + m.e) * k, cy = (m.b * lx + m.d * ly + m.f) * k;
      out.push({ l: cx - hw*sc, r: cx + hw*sc, t: cy - (hh+rise)*sc, b: cy + hh*sc, text: label });
    }
    return out;
  }
  function flushLabels(){
    const on = lblOn();
    if(!on && !lblShown){ queue.length = 0; return; }
    const c = overlay(); if(!c || typeof cv === 'undefined' || !cv) { queue.length = 0; return; }
    const cw = cv.clientWidth, ch = cv.clientHeight, dpr = window.devicePixelRatio || 1;
    const W2 = Math.max(1, Math.round(cw * dpr)), H2 = Math.max(1, Math.round(ch * dpr));
    if(c.width !== W2 || c.height !== H2){ c.width = W2; c.height = H2; }
    const g = lctx; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W2, H2);
    lblShown = on;
    if(!on || !queue.length || !cvW){ queue.length = 0; return; }
    // R2-03: 구장 캔버스의 연출(A급 그림 · 밀려나는 그림 · B급 배너 · 풀카운트 점멸)은 이름표보다 위에 그려진다 — 이 층이 그 위를 덮지 않게 비운다
    const fxOn = (typeof curFx !== 'undefined' && curFx) || (typeof pushedFx !== 'undefined' && pushedFx) ||
                 (typeof curBanner !== 'undefined' && curBanner) || (typeof curFullCount !== 'undefined' && curFullCount);
    if(fxOn){ window.__c9LblLast = { n: queue.length, drawn: 0, fx: true, fs: LBL_FS, dpr, k: cw / cvW, items: [] }; queue.length = 0; return; }
    const k = cw / cvW;                           // 버퍼 px → CSS px
    const ovs = typeof visibleTopOverlays === 'function' ? visibleTopOverlays() : [];
    const fls = floatRects(k);
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.font = `800 ${LBL_FS}px "Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",system-ui,sans-serif`;
    g.textAlign = 'center'; g.textBaseline = 'alphabetic';
    const padX = 4, padT = LBL_FS + 2, padB = 3;
    const snap = v => Math.round(v * dpr) / dpr;
    let drawn = 0, flt = 0;
    for(const q of queue){
      const tw = g.measureText(q.text).width;
      const px = snap(q.bx * k); let py = snap(q.by * k);
      // 칩 전체가 화면 위로 나간 선수(250% 에서 외야수)는 그리지 않는다 — 아래 HUD 클램프가 몸 없는 이름표를 점수판 밑으로 끌어내린다
      if(py + padB < 0) continue;
      // 06 drawLabel v188 · v216 규칙: 칩이 위 HUD 와 가로로 겹치고 위끝이 HUD 아래끝보다 위면 HUD 바로 아래로
      for(const o of ovs){
        const L = px - tw / 2 - padX, R = px + tw / 2 + padX, T = py - padT;
        if(R <= o.leftCss || L >= o.rightCss) continue;
        if(T >= o.bottomCss) continue;
        py = snap(py + (o.bottomCss - T) + 3);
      }
      const rx = px - tw / 2 - padX, ry = py - padT, rw = tw + padX * 2, rh = padT + padB, rr = Math.min(rh / 2, 6);
      if(fls.some(o => rx < o.r && rx + rw > o.l && ry < o.b && ry + rh > o.t)){ flt++; continue; }
      g.beginPath();
      g.moveTo(rx + rr, ry); g.arcTo(rx + rw, ry, rx + rw, ry + rh, rr); g.arcTo(rx + rw, ry + rh, rx, ry + rh, rr);
      g.arcTo(rx, ry + rh, rx, ry, rr); g.arcTo(rx, ry, rx + rw, ry, rr); g.closePath();
      g.fillStyle = 'rgba(8,12,22,0.72)'; g.fill();
      if(q.side){ g.fillStyle = q.side === 'atk' ? LBL_ATK_BG : LBL_DEF_BG; g.fill(); }
      g.fillStyle = '#fff'; g.fillText(q.text, px, py); drawn++;
    }
    window.__c9LblLast = { n: queue.length, drawn, flt, fs: LBL_FS, dpr, k, items: queue.slice(0, 24).map(q => ({ t: q.text, x: Math.round(q.bx * k), y: Math.round(q.by * k) })) };
    queue.length = 0;
  }
  if(typeof drawScene === 'function'){
    const drawScene0 = drawScene;
    drawScene = function(){
      queue.length = 0;
      try{ measureObs(); }catch(e){ frameObs = null; }
      try{ return drawScene0.apply(this, arguments); }
      finally{ try{ flushLabels(); }catch(e){ queue.length = 0; } }
    };
  }

  window.addEventListener('resize', () => requestAnimationFrame(refitIdle));
  requestAnimationFrame(refitIdle);
  window.__c9R2 = { syncLogos, syncCount, chipify, decoratePitch, refitIdle, flushLabels, hiddenLabel, measureObs, frame: () => frameObs, idleTw: () => idleTw, consts: { MOBILE_IDLE, PC_IDLE, PC_HOME_FRAC, LBL_FS } };
})();
