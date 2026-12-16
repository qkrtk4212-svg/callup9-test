/* v243 [사용자 지시 33차] 인계 패키지 HUD(18-v243-hud.js) 위에 얹는 보정 — 배치 변수만 준다.
   세로 화면에서는 투구 상자(수비) → 이력 → 대결 선수 상자를 아래에서 차례로 쌓아야 서로 겹치지 않는다.
   투구 상자 높이는 거르기·투수 교체 버튼 유무로, 이력 높이는 칸 수로, 대결 선수 상자는 성적 줄로 바뀌어
   고정값으로는 못 맞춘다(390×844 실측: 이력이 투구 상자를 17px · 대결 상자가 이력 제목을 12px 덮었다).
   그래서 #s-game 에 아래 변수를 주고, styles/51-v243-hud-fix.css 가 쓴다.
     --c9-tp-top   투구 상자 윗변(화면 아래에서 잰 거리)  --c9-hist-top  이력 윗변(같은 기준)  --c9-hist-h  이력 높이
   사기 배지(엔진이 body 에 fixed 로 단다)를 HUD 아래에 두도록 <html> 에 --c9-hud-bottom · --c9-hud-left 도 준다.
   게임 상태·입력·표시 글자는 건드리지 않는다. 투구 상자가 숨은 동안(타석 사이)에는 마지막 값을 유지한다.
   F19 패키지가 #zoom-ctrl 을 메뉴(#c9-tools · fixed top 85px)로 옮겼는데, 원본 visibleTopOverlays(06-render.js)는
       여전히 '#zoom-ctrl' 을 캔버스 위 HUD 로 잰다 → 메뉴를 연 채 재맞춤(공수 교대 · 회전)하면 위 HUD 가 약 250px 로 잡혀 구장이 줄었다.
       → 같은 본문에서 #zoom-ctrl 만 뺀 함수로 바꾼다(메뉴 안의 줌 버튼은 캔버스 위 오버레이가 아니다).
   F20 19-v243-camera.js(패키지 그대로)의 짧은 가로 화면 고정점 (z·x − tx)/(z − 1) 은 z 가 1 에 가까우면 화면 밖 수~수십 배로 간다
       (844×390 실측 z 0.963 · 구장에 따라 0.99~1.02). 카메라 트윈은 배율과 고정점을 따로 보간하므로 타구 연출 뒤 아이들로
       돌아오는 동안 구장이 옆으로 크게 미끄러진다. 원본 엔진(06-render.js camToActor)도 |z − 1| ≤ 0.06 에서는 고정점을 안 쓴다.
       → 넓은 카메라가 켜진 동안 아이들 배율이 0.92~1.08 이면 0.92(조금 더 넓게 — 진형 전부가 계속 담긴다)로 두고,
         고정점도 그 배율로 푼다(같은 식 · 같은 목표 자리).
   F22 세로 화면에서 대결 선수 상자(성적 줄 포함)를 이력 위에 쌓으면, 화면이 짧을수록(360×780 · 375×667 실측) 3루 베이스를 덮었다
       — 명세 7절 '홈플레이트와 타자, 투수, 점유된 베이스가 가려지지 않아야'. 쌓았을 때의 자리(예상 자리)가 보호 지점
       (홈플레이트 · 1~3루 베이스와 그 위 16px · 투수 · 포수 · 타자와 그 위 20px)을 덮으면 #s-game 에 c9-ctx-dock 을 달아
       51 CSS 가 상자를 메뉴 버튼 아래(오른쪽 위 — 외야 쪽)로 옮긴다. 판단은 늘 '쌓았을 때의 자리'로 한다(옮긴 뒤 자리로 판단하면
       왔다 갔다 한다). 모드가 바뀐 직후에는 카메라가 아직 돌아오는 중일 수 있어 0.7초 뒤에 한 번 더 잰다.
   F23 짧은 가로 폰 수비: 패키지 카메라는 진형 가운데를 화면 폭 62% 에 두는데, 투구 상자(51 CSS ① — 오른쪽 12px · 폭 258px)의
       왼끝(844×390 실측 574px)이 1루 베이스(약 580px)를 덮었다(명세 7절). 구장마다 베이스 자리가 다르므로 고정값으로 옮기지 않고,
       아이들 시점에서 1루 베이스가 투구 상자 왼끝보다 10px 왼쪽에 오도록 그 몫만큼 진형을 왼쪽으로 민다(배율은 그대로 ·
       좌익수 쪽 여백이 22px 아래로 줄지 않는 만큼까지). 공수 모드와 무관한 한 자리다(F17 과 같은 원칙). */
(function installHudFix(){
  'use strict';
  if(window.__c9HudFix) return;
  const sg = document.getElementById('s-game'), tp = document.getElementById('tactic-panel'), hist = document.getElementById('c9-history');
  const hud = document.getElementById('game-hud'), ctx = document.getElementById('c9-context');
  if(!sg || !tp || !hist || !window.__c9ActualHUD || !window.ResizeObserver) return;
  const root = document.documentElement;
  let raf = 0, undockedLeft = null;
  const WIDE = window.matchMedia('(min-width:700px) and (min-aspect-ratio:6/5)');
  function guardPoints(){
    if(typeof TX !== 'function' || typeof TY !== 'function' || typeof BASEPT === 'undefined' || typeof PLATE === 'undefined') return [];
    const c = document.getElementById('field-canvas'); if(!c || !c.width || !c.height) return [];
    const cr = c.getBoundingClientRect(), kx = cr.width / c.width, ky = cr.height / c.height;
    const V = (typeof _lblView !== 'undefined' && _lblView) || { z: 1, fx: 0, fy: 0, px: 0, py: 0 };
    const P = a => [cr.left + (V.fx + V.z * (TX(a.x) - V.fx) + V.px) * kx, cr.top + (V.fy + V.z * (TY(a.y) - V.fy) + V.py) * ky];
    const pts = [P(PLATE)];
    for(const k of [1, 2, 3]){ if(!BASEPT[k]) continue; const p = P(BASEPT[k]); pts.push(p, [p[0], p[1] - 16]); }
    const actors = [typeof FHOME !== 'undefined' && FHOME.pitcher, typeof FHOME !== 'undefined' && FHOME.catcher, typeof SC !== 'undefined' && SC.batter];
    for(const a of actors){ if(!a || typeof a.x !== 'number') continue; const p = P(a); pts.push(p, [p[0], p[1] - 20]); }
    return pts;
  }
  function dockCheck(h){
    if(!ctx) return;
    if(WIDE.matches){ sg.classList.remove('c9-ctx-dock'); return; }
    const ch = ctx.offsetHeight, cw = ctx.offsetWidth;
    if(!ch || !cw || !h.height) return;                       // 대결 선수가 없으면 지금 상태 유지
    const docked = sg.classList.contains('c9-ctx-dock');
    if(!docked) undockedLeft = ctx.getBoundingClientRect().left;
    const gap = sg.dataset.c9Mode === 'pitch' ? 4 : 6;
    const box = { x: undockedLeft == null ? 10 : undockedLeft, y: h.top - gap - ch, w: cw, h: ch };
    const hit = guardPoints().some(p => p[0] >= box.x && p[0] <= box.x + box.w && p[1] >= box.y && p[1] <= box.y + box.h);
    if(hit !== docked) sg.classList.toggle('c9-ctx-dock', hit);
  }
  /* v246(38차 2차 검토): 펼친 이력 위로 쌓인 대결 카드가 점수판(그 아래 왼쪽에 사기 판이 있으면 사기 판) + 4 보다 올라가면 펼친 동안 숨긴다
     (낮은 가로 568×320 · 667×331 실측 — 카드가 점수판을 덮었다). 판단은 늘 '쌓았을 때의 자리'(이력 윗끝 − 6 − 카드 높이)로 한다 — 숨김(visibility)은
     배치를 안 바꿔 왔다 갔다 하지 않는다. 접으면 카드가 제자리로 내려온 뒤(54 의 bottom 전이 .2s) 보인다 */
  let overT = 0;
  function overCheck(h){
    if(!ctx || !hud) return;
    let over = false;
    if(h.height > 0 && sg.classList.contains('c9-history-open') && !sg.classList.contains('c9-ctx-dock')){
      const ch = ctx.offsetHeight;
      if(ch){
        let lim = hud.getBoundingClientRect().bottom;
        const mb = document.getElementById('morale-badge');
        if(mb && mb.style.display !== 'none'){ const q = mb.getBoundingClientRect(); if(q.height && q.left < (undockedLeft == null ? 10 : undockedLeft) + ctx.offsetWidth && q.bottom > lim) lim = q.bottom; }
        over = h.top - 6 - ch < lim + 4;
      }
    }
    const was = sg.classList.contains('c9-ctx-over');
    clearTimeout(overT);
    if(over && !was) sg.classList.add('c9-ctx-over');
    else if(!over && was) overT = setTimeout(() => sg.classList.remove('c9-ctx-over'), 240);
  }
  function setVar(el, name, v){ if(el.style.getPropertyValue(name) !== v) el.style.setProperty(name, v); }
  function measure(){
    raf = 0;
    const s = sg.getBoundingClientRect();
    if(!s.height) return;
    if(!tp.classList.contains('hidden')){
      const t = tp.getBoundingClientRect();
      if(t.height > 0) setVar(sg, '--c9-tp-top', Math.round(s.bottom - t.top) + 'px');
    }
    // 위에서 바꾼 변수로 이력이 움직였을 수 있다 — getBoundingClientRect 가 배치를 다시 계산한 값을 준다.
    const h = hist.getBoundingClientRect();
    if(h.height > 0){
      setVar(sg, '--c9-hist-h', Math.round(h.height) + 'px');
      setVar(sg, '--c9-hist-top', Math.round(s.bottom - h.top) + 'px');
      dockCheck(h);
    }
    if(hud){
      const r = hud.getBoundingClientRect();
      if(r.height > 0){ setVar(root, '--c9-hud-bottom', Math.round(r.bottom) + 'px'); setVar(root, '--c9-hud-left', Math.round(r.left) + 'px');
        setVar(root, '--c9-hud-top', Math.round(r.top) + 'px'); setVar(root, '--c9-hud-right', Math.round(r.right) + 'px'); }   // v246: 낮은 가로의 사기 판은 점수판 오른쪽 옆(54 §11)
    }
    overCheck(h);
  }
  function queue(){ if(!raf) raf = requestAnimationFrame(measure); }
  const ro = new ResizeObserver(queue);
  ro.observe(tp); ro.observe(hist); ro.observe(sg); if(hud) ro.observe(hud); if(ctx) ro.observe(ctx);
  let lastMode = null;
  new MutationObserver(() => {
    queue();
    if(sg.dataset.c9Mode !== lastMode){ lastMode = sg.dataset.c9Mode; setTimeout(queue, 700); }
  }).observe(sg, { attributes: true, attributeFilter: ['data-c9-mode', 'class'] });
  new MutationObserver(queue).observe(tp, { attributes: true, attributeFilter: ['class'] });
  window.addEventListener('resize', queue);
  /* F19 — 원본 06-render.js visibleTopOverlays 본문 그대로, 목록에서 '#zoom-ctrl' 만 뺀다 */
  if (typeof visibleTopOverlays === 'function') {
    visibleTopOverlays = function () {
      const out = [];
      const cvEl = document.getElementById('field-canvas');
      if (!cvEl) return out;
      const cr = cvEl.getBoundingClientRect();
      if (cr.height < 1 || cr.width < 1) return out;
      for (const sel of ['#game-hud', '.sb']) {
        const e = document.querySelector(sel);
        if (!e) continue;
        const st = getComputedStyle(e);
        if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity || '1') < 0.05) continue;
        const r = e.getBoundingClientRect();
        if (r.height < 1) continue;
        if (r.bottom <= cr.top || r.top >= cr.top + cr.height * 0.5) continue;
        out.push({ bottomCss: r.bottom - cr.top, leftCss: r.left - cr.left, rightCss: r.right - cr.left, crW: cr.width, crH: cr.height });
      }
      return out;
    };
  }
  /* F20 — 넓은 카메라의 아이들 배율이 1 근처면 0.92 로, 고정점은 같은 식으로 */
  const W = window.__c9WideCamera;
  if (W && typeof idleZoom === 'function' && typeof camIdlePoint === 'function') {
    const idle19 = idleZoom, point19 = camIdlePoint;
    // v244(검토 ui-4): 52 CSS(2차)의 가로 폰 반원 상자 — 오른쪽 18 · 폭 210(51 ① 의 12 · 258 을 52 가 이긴다). 옛 값은 1루를 42px 더 왼쪽에 세워 진형을 필요 이상 밀었다
    // v246(38차): 작전창 자리는 54 의 변수(--c9-tp-r · --c9-tp-k, 오른끝 = 메뉴 단추 오른끝)에서 읽는다 — 화면 크기가 바뀔 때만 다시 읽는다
    const PANEL_GAP = 10; let geoKey = '', geo = { r: 12, w: 210 };
    const panelGeo = () => {
      const key = innerWidth + 'x' + innerHeight;
      if (key !== geoKey) { geoKey = key; const cs = getComputedStyle(sg); const r = parseFloat(cs.getPropertyValue('--c9-tp-r')), k = parseFloat(cs.getPropertyValue('--c9-tp-k')); geo = { r: isFinite(r) ? r : 12, w: 210 * (isFinite(k) && k > 0 ? k : 1) }; }
      return geo;
    };
    window.__c9F23 = { get r() { return panelGeo().r; }, get w() { return panelGeo().w; }, gap: PANEL_GAP };   // 검사기가 실제 상자 자리와 맞춰 본다
    const shiftTx = (f, z) => {
      if (typeof BASEPT === 'undefined' || !BASEPT[1] || typeof TX !== 'function' || !cv || !cv.clientWidth) return f.tx;
      const dpr = cvW / Math.max(1, cv.clientWidth);
      const g = panelGeo(), limit = (cv.clientWidth - g.r - g.w - PANEL_GAP) * dpr;
      const b1 = f.tx + z * (TX(BASEPT[1].x) - f.x);          // 아이들 시점의 1루 베이스 화면 x(버퍼)
      if (b1 <= limit) return f.tx;
      const pts = [FHOME.lf, FHOME.cf, FHOME.rf, FHOME.catcher, PLATE];
      const head = 110 * vS * SPR_K * BG_SPR_K;
      const left = Math.min(...pts.map(p => TX(p.x))) - head * 0.46;   // 19 fit() 과 같은 왼끝
      const room = (f.tx + z * (left - f.x)) - 22 * dpr;               // 왼쪽 여백 22px 까지만
      return f.tx - Math.max(0, Math.min(b1 - limit, room));
    };
    const safe = () => {
      const f = W.active() && W.fit();
      if (!f) return null;
      let z = f.z;
      if (z > 0.92 && z < 1.08) z = 0.92;
      return { f, z, tx: shiftTx(f, z) };
    };
    idleZoom = function () { const s = safe(); return s ? s.z : idle19(); };
    camIdlePoint = function () {
      const s = safe();
      if (!s) return point19();
      return { x: (s.z * s.f.x - s.tx) / (s.z - 1), y: (s.z * s.f.y - s.f.ty) / (s.z - 1) };
    };
  }
  window.__c9HudFix = { measure, queue, guardPoints };
  queue();
})();
