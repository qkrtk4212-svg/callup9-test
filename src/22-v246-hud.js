/* v246 [사용자 지시 38차 · 12/11] — 18 · 20 · 21 뒤에 얹는 연출 · 배치 층(54 CSS 와 짝). 엔진 · 18 의 상태 처리는 그대로 두고 감싸기만 한다.
   §0 효과 도우미(모션 최소화 · 스킵 · 경기 화면 꺼짐 · 숨은 탭이면 효과 없음) · §1 이력 펼침/접힘 · §2 문자중계 최신이 맨 위 · §3 메뉴 글자 굴림 · 선택 팝
   §4 카운트 · 베이스 효과 · §5 작전창 확정 · 잔상 · 작전 선택창 글자 나누기 · 타격 ⓘ · 구종 ON/OFF · §6 사기 판
   규칙: 상태(클래스 · 글자 · aria · 목록)는 즉시 — 모양만 뒤따른다(상태 지연 금지). 효과 시간은 UI 장식용 고정 ms(배속과 묶지 않는다). */
(function(){
  'use strict';
  const sg = document.getElementById('s-game');
  if(!sg) return;
  const $ = id => document.getElementById(id);
  const RM = { get matches(){ return c9Reduced(); } };   // v258: 기기 '동작 줄이기' 대신 연출 효과 설정(C9Motion)을 본다

  /* ── §0 효과 도우미 ── */
  function fxOk(){
    if(RM && RM.matches) return false;
    if(document.hidden) return false;
    if(!sg.classList.contains('on')) return false;
    try{ if((typeof gameSkipped !== 'undefined' && gameSkipped) || (typeof inningSkip !== 'undefined' && inningSkip)) return false; }catch(e){}
    return true;
  }
  let fxCount = 0;
  function fx(el, id, frames, opts){
    if(!el || typeof el.animate !== 'function' || !fxOk()) return null;
    try{
      el.getAnimations().forEach(a => { if(a.id === id) a.cancel(); });
      const a = el.animate(frames, Object.assign({ duration: 240, easing: 'cubic-bezier(.2,.8,.2,1)' }, opts || {}));
      a.id = id; fxCount++;
      return a;
    }catch(e){ return null; }
  }
  const mk = (tag, cls, txt) => { const e = document.createElement(tag); if(cls) e.className = cls; if(txt != null) e.textContent = txt; return e; };

  /* ── §1 이력 펼침 · 접힘 — 18 의 단추 처리기를 감싼다(상태는 원래 처리기가 즉시 바꾼다).
     펼침: #c9-history 의 clip-path 를 접힌 크기 → 펼친 크기로(왼쪽 아래 기준, 220ms). 접힘: 장식 판 #c9-hg 가 펼친 자리에서 접힌 크기로 줄며 사라진다(180ms).
     레이아웃 전이(max-height · width)는 쓰지 않는다 — 20 · 21 의 ResizeObserver 와 검사기 측정이 첫 프레임부터 최종값을 본다. */
  const hist = $('c9-history'), more = $('c9-history-more');
  let hg = null, histAnim = null, hgAnim = null, slideT = 0, openPrev = sg.classList.contains('c9-history-open');
  function ghost(){ if(!hg){ hg = mk('div'); hg.id = 'c9-hg'; hg.setAttribute('aria-hidden', 'true'); sg.appendChild(hg); } return hg; }
  function cancelHist(){
    try{ if(histAnim) histAnim.cancel(); }catch(e){} histAnim = null;
    try{ if(hgAnim) hgAnim.cancel(); }catch(e){} hgAnim = null;
    if(hg) hg.style.display = 'none';
    clearTimeout(slideT); sg.classList.remove('c9-hist-anim');
  }
  if(hist && more && typeof more.onclick === 'function'){
    const click0 = more.onclick;
    more.onclick = function(){
      const B = hist.getBoundingClientRect(), wasOpen = sg.classList.contains('c9-history-open');
      cancelHist();
      const out = click0.apply(this, arguments);
      const opened = sg.classList.contains('c9-history-open');
      openPrev = opened;
      try{
        const A = hist.getBoundingClientRect();
        if(opened !== wasOpen && B.height > 0 && A.height > 0 && fxOk()){
          // 펼친 상자(X)와 접힌 상자(N)는 왼쪽 · 아래가 같다 — 차이만큼 위 · 오른쪽을 잘라 접힌 크기를 만든다
          const X = opened ? A : B, N = opened ? B : A;
          const dt = Math.max(0, X.height - N.height).toFixed(1), dr = Math.max(0, X.width - N.width).toFixed(1);
          const folded = `inset(${dt}px ${dr}px 0px 0px round 8px)`, full = 'inset(0px 0px 0px 0px round 8px)';
          sg.classList.add('c9-hist-anim'); slideT = setTimeout(() => sg.classList.remove('c9-hist-anim'), 320);
          if(opened){
            histAnim = fx(hist, 'c9-hist', [{ clipPath: folded }, { clipPath: full }], { duration: 220 });
            if(histAnim) histAnim.onfinish = () => { histAnim = null; };
            const chips = hist.querySelectorAll('.c9-history-item');
            for(let i = 0; i < Math.min(10, chips.length); i++) fx(chips[i], 'c9-chip', [{ opacity: 0, transform: 'translateY(4px)' }, { opacity: 1, transform: 'none' }], { duration: 170, delay: 40 + i * 16, fill: 'backwards', easing: 'ease-out' });
          } else {
            const g = ghost();
            g.style.cssText = `display:block;left:${X.left.toFixed(1)}px;top:${X.top.toFixed(1)}px;width:${X.width.toFixed(1)}px;height:${X.height.toFixed(1)}px`;
            hgAnim = fx(g, 'c9-hg', [{ clipPath: full, opacity: 1 }, { clipPath: folded, opacity: 0 }], { duration: 180, easing: 'cubic-bezier(.4,0,.6,1)' });
            if(hgAnim) hgAnim.onfinish = () => { g.style.display = 'none'; hgAnim = null; };
            else g.style.display = 'none';
            fx(hist, 'c9-hist', [{ opacity: 0 }, { opacity: 1 }], { duration: 140, delay: 40, fill: 'backwards', easing: 'ease-out' });
          }
        }
      }catch(e){ cancelHist(); }
      return out;
    };
    // 공수 교대 자동 접힘(18 F07) · 경기 시작 초기화(18 F21)는 애니메이션 없이 즉시 — 진행 중인 것을 끊는다
    new MutationObserver(() => {
      const o = sg.classList.contains('c9-history-open');
      if(o !== openPrev){ openPrev = o; cancelHist(); }
    }).observe(sg, { attributes: true, attributeFilter: ['class'] });
  }

  /* ── §2 문자중계 — 최신이 맨 위: 엔진 _commAppend 를 감싸 방금 붙은 줄을 맨 앞으로 옮긴다(06 은 그대로).
     접힌 중계는 맨 위(0), 펼쳐서 읽던 중이면 새 줄 높이만큼 내려 읽던 자리를 지킨다. 18 의 syncCommentary 도 맨 위(0)로 맞췄다.
     새 줄 등장은 fx 로(검토 반영: CSS 애니메이션은 스킵 중에도 돌고 광고에서 돌아오면 모든 줄이 다시 돈다) */
  if(typeof _commAppend === 'function'){
    const append0 = _commAppend;
    _commAppend = function(){
      const comm = $('commentary'), open = sg.classList.contains('c9-commentary-open'), st = comm ? comm.scrollTop : 0;
      const out = append0.apply(this, arguments);
      try{
        if(comm){
          const div = comm.lastElementChild;
          if(div && div !== comm.firstElementChild) comm.insertBefore(div, comm.firstElementChild);
          comm.scrollTop = (!open || st <= 1) ? 0 : st + (div ? div.offsetHeight : 0);
          if(div) fx(div, 'c9-cl', [{ opacity: 0, transform: 'translateY(-5px)' }, { opacity: 1, transform: 'none' }], { duration: 260, easing: 'ease-out' });
        }
      }catch(e){}
      return out;
    };
  }

  /* ── §3 메뉴 — 단추 글자(배속 · 자동/수동 · 스킵)가 바뀐 쪽만 아래에서 굴러 들어온다(글자는 18 이 즉시 쓴다).
     배속 · 자동/수동을 고르면 새 선택은 튀고 옛 선택은 잠깐 어두워진다(메뉴 판이 열려 있을 때만). 배율(− / +) 단추는 누르면 튄다.
     넘기기(⏭)는 누르는 순간 엔진이 스킵을 켜 '스킵 중 효과 없음' 규칙에 걸린다 — 튐 대상에서 빼고 누름은 54 의 :active 로만 */
  const menu = $('c9-menu-toggle');
  if(menu){
    new MutationObserver(recs => {
      try{
        const prev = {};
        recs.forEach(r => r.removedNodes.forEach(n => { if(n.nodeType === 1 && n.className) prev[n.className] = n.textContent; }));
        if(!Object.keys(prev).length) return;
        menu.querySelectorAll('.c9-menu-speed,.c9-menu-mode').forEach(n => {
          if(prev[n.className] !== undefined && prev[n.className] !== n.textContent)
            fx(n, 'c9-roll', [{ transform: 'translateY(60%)', opacity: 0.1 }, { transform: 'none', opacity: 1 }], { duration: 220 });
        });
      }catch(e){}
    }).observe(menu, { childList: true });
  }
  const POP = [{ transform: 'scale(.9)' }, { transform: 'scale(1.07)', offset: 0.55 }, { transform: 'none' }];
  const menuOpen = () => sg.classList.contains('c9-menu-open');
  if(typeof setSpeed === 'function'){
    const sp0 = setSpeed;
    setSpeed = function(){
      const before = document.querySelector('#spd-1.act,#spd-2.act,#spd-3.act');
      const out = sp0.apply(this, arguments);
      try{
        const now = document.querySelector('#spd-1.act,#spd-2.act,#spd-3.act');
        if(menuOpen() && now && now !== before){
          fx(now, 'c9-pop', POP, { duration: 260, easing: 'cubic-bezier(.2,.9,.3,1.3)' });
          if(before) fx(before, 'c9-dim', [{ filter: 'brightness(.6)' }, { filter: 'none' }], { duration: 200 });
        }
      }catch(e){}
      return out;
    };
  }
  if(typeof toggleAutoTactic === 'function'){
    const at0 = toggleAutoTactic;
    toggleAutoTactic = function(){
      const out = at0.apply(this, arguments);
      try{ if(menuOpen()) fx($('auto-tactic-btn'), 'c9-pop', POP, { duration: 260, easing: 'cubic-bezier(.2,.9,.3,1.3)' }); }catch(e){}
      return out;
    };
  }
  const tools = $('c9-tools');
  if(tools) tools.addEventListener('click', ev => {
    const b = ev.target && ev.target.closest ? ev.target.closest('button') : null;
    if(!b || !tools.contains(b) || b.classList.contains('spd-btn') || b.classList.contains('skip-btn') || b.id === 'auto-tactic-btn' || /^spd-\d$/.test(b.id)) return;
    fx(b, 'c9-pop', POP, { duration: 240, easing: 'cubic-bezier(.2,.9,.3,1.3)' });
  });

  /* ── §4 점수판 — B · S · O 숫자(21 이 바뀔 때만 쓴다)와 베이스 마름모(엔진 updateHudStatus).
     숫자: 늘면 튀며 그 줄 색으로 빛남(O 는 더 세게), 줄면(새 타석 · 새 반이닝) 위에서 내려앉음.
     베이스: 들어온 루 = 노랑 착지 고리, 빠진 루 = 흰 고리 퍼짐, 3아웃 정리 = 짧게 흐려짐. rect 는 손대지 않고 덧붙인 polygon 에만 */
  const cntBox = sg.querySelector('#game-hud .hud-cnt');
  const CNT_COL = ['#4ade80', '#facc15', '#f87171'];
  if(cntBox){
    new MutationObserver(recs => {
      try{
        const ch = new Map();
        for(const r of recs){
          const t = r.target;
          if(r.type !== 'childList' || !t.classList || !t.classList.contains('c9-cnt-n')) continue;
          let old = null; r.removedNodes.forEach(n => { if(n.nodeType === 3) old = n.textContent; });
          if(old === null || ch.has(t)) continue;
          ch.set(t, old);
        }
        if(!ch.size) return;
        const rows = Array.from(cntBox.querySelectorAll('.hud-cnt-row'));
        ch.forEach((old, n) => {
          const o = +old, v = +n.textContent, k = rows.indexOf(n.parentElement), col = CNT_COL[k] || '#fff';
          if(!(o >= 0) || !(v >= 0) || o === v) return;
          if(v > o){
            const out = k === 2;
            fx(n, 'c9-cnt', [{ transform: `scale(${out ? 1.9 : 1.7})`, textShadow: `0 0 9px ${col}` }, { transform: 'none', textShadow: `0 0 0 ${col}` }], { duration: out ? 320 : 240, easing: 'cubic-bezier(.2,.9,.3,1.3)' });
            if(out) fx(n.parentElement.querySelector('.hud-lbl'), 'c9-cntl', [{ textShadow: `0 0 10px ${col}` }, { textShadow: '0 0 0 transparent' }], { duration: 360 });
          } else {
            fx(n, 'c9-cnt', [{ transform: 'translateY(-45%)', opacity: 0.25 }, { transform: 'none', opacity: 1 }], { duration: 200 });
          }
        });
      }catch(e){}
    }).observe(cntBox, { subtree: true, childList: true });
  }
  const svgB = sg.querySelector('#game-hud svg.hud-bases');
  const BC = { 1: [29, 18], 2: [18, 7], 3: [7, 18] }, bfx = {};
  if(svgB){
    for(const k of [1, 2, 3]){
      const p = document.createElementNS('http://www.w3.org/2000/svg', 'polygon'), x = BC[k][0], y = BC[k][1], r = 7.07;
      p.setAttribute('points', `${x},${y - r} ${x + r},${y} ${x},${y + r} ${x - r},${y}`);
      p.setAttribute('class', 'c9-bfx'); p.setAttribute('data-b', String(k)); p.setAttribute('aria-hidden', 'true');
      svgB.appendChild(p); bfx[k] = p;
    }
  }
  const occ = k => { const e = $('hud-base' + k); return !!e && e.getAttribute('fill') === '#ffd700'; };
  if(svgB && typeof updateHudStatus === 'function'){
    const uhs0 = updateHudStatus;
    updateHudStatus = function(outs){
      const before = [occ(1), occ(2), occ(3)];
      const out = uhs0.apply(this, arguments);
      try{
        const after = [occ(1), occ(2), occ(3)];
        [1, 2, 3].forEach((k, i) => {
          if(before[i] === after[i]) return;
          const p = bfx[k];
          if(outs >= 3){ p.style.stroke = 'none'; p.style.fill = '#ffd23c'; fx(p, 'c9-bfx', [{ opacity: 0.75 }, { opacity: 0 }], { duration: 160 }); }
          else if(after[i]){ p.style.fill = 'rgba(255,226,122,.35)'; p.style.stroke = '#ffe27a'; fx(p, 'c9-bfx', [{ opacity: 0.95, transform: 'scale(1.9)' }, { opacity: 0, transform: 'scale(1)' }], { duration: 300, easing: 'cubic-bezier(.2,.8,.3,1)' }); }
          else { p.style.fill = 'none'; p.style.stroke = '#ffffff'; fx(p, 'c9-bfx', [{ opacity: 0.9, transform: 'scale(1)' }, { opacity: 0, transform: 'scale(1.9)' }], { duration: 220, easing: 'ease-out' }); }
        });
      }catch(e){}
      return out;
    };
  }

  /* ── §5 작전창 ── */
  const btns = $('tactic-btns');
  // 확정: 누르는 순간(엔진 onclick 보다 먼저 — 잡기 단계, 전파는 막지 않는다) 고른 조각에 c9-picked. 작전 선택창은 엔진이 바로 닫으므로 그 자리에 잔상
  function tacticGhost(b){
    if(!fxOk()) return;
    const r = b.getBoundingClientRect(); if(!r.width || !b.offsetWidth) return;
    const k = r.width / b.offsetWidth, g = mk('div', 'c9-tgh');
    g.setAttribute('aria-hidden', 'true');
    for(const n of b.children){ const c = n.cloneNode(true); c.removeAttribute('id'); g.appendChild(c); }
    g.style.cssText = `left:${r.left.toFixed(1)}px;top:${r.top.toFixed(1)}px;width:${b.offsetWidth}px;height:${b.offsetHeight}px;transform-origin:0 0;transform:scale(${k.toFixed(4)})`;
    sg.appendChild(g);
    const a = g.animate([{ opacity: 1, scale: '1' }, { opacity: 1, scale: '1.04', offset: 0.35 }, { opacity: 0, scale: '.97' }], { duration: 260, easing: 'ease-out' });
    const rm = () => { if(g.parentNode) g.remove(); };
    a.onfinish = rm; a.oncancel = rm; setTimeout(rm, 700);
  }
  if(btns) btns.addEventListener('click', ev => {
    const b = ev.target && ev.target.closest ? ev.target.closest('button') : null;
    if(!b || !btns.contains(b) || b.disabled) return;
    const tp = $('tactic-panel'); if(tp && tp.classList.contains('locked')) return;   // 엔진 잠금은 클래스뿐 — 키보드 Enter 는 여전히 click 을 낸다
    if(btns.querySelector('.c9-picked')) return;
    if(b.classList.contains('pg') || b.classList.contains('ptc') || b.classList.contains('ptibb')) b.classList.add('c9-picked');
    else if(b.classList.contains('tactic-btn-desc') && sg.dataset.c9Mode === 'tactic') tacticGhost(b);
  }, true);

  // 작전 선택창 단추 이름 나누기: [이모지 .c9-ic][이름 .c9-t][성공률 .c9-rate(괄호는 .c9-paren — 숨김)] — 글자(textContent) · 노드 · data-v · onclick 그대로
  function splitTactic(){
    btns.querySelectorAll('.tactic-btn-desc .tb-label').forEach(l => {
      if(l.dataset.c9Split) return;
      const t = l.textContent; l.dataset.c9Split = '1';
      const m = t.match(/^(\S+\s+)([\s\S]*?)(\s*)\(([^()]*)\)\s*$/) || t.match(/^(\S+\s+)([\s\S]*)$/);
      if(!m || /[\p{L}\p{N}]/u.test(m[1])) return;
      const parts = [mk('span', 'c9-ic', m[1]), mk('span', 'c9-t', m[2] + (m[3] || ''))];
      if(m[4] != null && m.length > 4){
        const rate = mk('span', 'c9-rate');
        rate.append(mk('span', 'c9-paren', '('), document.createTextNode(m[4]), mk('span', 'c9-paren', ')'));
        parts.push(rate);
      }
      if(parts.map(n => n.textContent).join('') !== t) return;   // 글자가 하나라도 달라지면 나누지 않는다
      l.replaceChildren(...parts);
    });
  }
  // 타격 ⓘ — 부채꼴 감싸개(손자 단계)에 하나. 엔진이 선택창을 다시 그리면 사라지고 다시 꽂힌다(18 · 21 의 감시는 손자 단계를 보지 않는다)
  function fanInfo(){
    const pgs = btns.querySelectorAll('.pg'); if(pgs.length !== 4) return;
    const wrap = pgs[0].parentElement; if(!wrap || wrap === btns || wrap.querySelector('.c9-fan-info')) return;
    const i = mk('span', 'mlog-info c9-fan-info', 'ⓘ');
    i.title = '구종·코스 효과'; i.setAttribute('role', 'button'); i.tabIndex = 0; i.setAttribute('aria-label', '구종 · 코스 효과 보기');
    const open = ev => {
      try{
        const t0 = $('mlog-tip');
        if(t0 && t0.dataset.c9From === 'fan'){ closeMlogTip(); return; }   // 다시 누르면 닫는다
        showMlogTip('pitch', ev);
        const t = $('mlog-tip'); if(t) t.dataset.c9From = 'fan';
      }catch(e){}
    };
    i.addEventListener('click', open);
    i.addEventListener('keydown', ev => { if(ev.key === 'Enter' || ev.key === ' '){ ev.preventDefault(); open(ev); } });
    wrap.appendChild(i);
  }
  // 구종 ON/OFF — 같은 투구 선택창(choosePitch 한 번) 안에서 선택이 바뀐 때만. 첫 그리기 · 전력투구 토글 · 매 투구 결정구 되돌림은 효과 없음
  let pkSess = 0, pkSeen = { sess: -1, pt: null };
  if(typeof choosePitch === 'function'){
    const cp0 = choosePitch;
    choosePitch = function(){ pkSess++; return cp0.apply(this, arguments); };
  }
  function pillFx(){
    const sel = btns.querySelector('.ptk[style*="2px solid"]');
    if(!sel) return;
    const pt = sel.dataset.pt;
    if(pkSeen.sess === pkSess && pkSeen.pt != null && pkSeen.pt !== pt && fxOk()){
      const old = Array.from(btns.querySelectorAll('.ptk')).find(b => b.dataset.pt === pkSeen.pt);
      sel.classList.add('c9-pk-on'); if(old) old.classList.add('c9-pk-off');
      fxCount++;
      setTimeout(() => { sel.classList.remove('c9-pk-on'); if(old) old.classList.remove('c9-pk-off'); }, 460);
    }
    pkSeen = { sess: pkSess, pt };
  }
  const fanTipClose = () => { try{ const t = $('mlog-tip'); if(t && t.dataset.c9From === 'fan'){ closeMlogTip(); return true; } }catch(e){} return false; };
  // 작전창이 숨으면(자동 작전 · 스킵 · 이닝 끝) 타격 ⓘ 툴팁도 닫는다 — 툴팁은 body 에 붙은 fixed 라 창과 같이 숨지 않는다
  if(typeof showTacticPanel === 'function'){
    const stp0 = showTacticPanel;
    showTacticPanel = function(on){ if(!on) fanTipClose(); return stp0.apply(this, arguments); };
  }
  document.addEventListener('keydown', ev => {
    if(ev.key !== 'Escape' || !fanTipClose()) return;
    const i = btns && btns.querySelector('.c9-fan-info'); if(i) try{ i.focus(); }catch(e){}
  });
  if(btns) new MutationObserver(() => {
    fanTipClose();   // 선택창이 바뀌면(다음 투구 · 공수 교대) 타격 ⓘ 로 연 툴팁은 닫는다
    try{ splitTactic(); }catch(e){}
    try{ fanInfo(); }catch(e){}
    try{ pillFx(); }catch(e){}
  }).observe(btns, { childList: true });

  /* ── §6 사기 판 — 엔진 updateMoraleHUD 를 감싸 배지 안을 [상태 글자][값][단계 점 2][i] 로 다시 나눈다(엔진이 매번 글자를 덮어 쓴다).
     값이 바뀌면 효과(등장 · 오름 · 내림), 같은 값이면 없음. 경기 시작 사기(세트 '우승 DNA' 등)가 배지에 안 나오던 결함도 여기서 — 엔진이
     gamePlaying 을 켜기 직전에 부르므로(05-playback) 켜진 뒤 한 번 더 부른다. 배지 자체의 display 는 엔진 몫 */
  let morPrev = null, morWired = false;
  function decorateMorale(){
    const el = $('morale-badge'); if(!el) return;
    const s = (typeof G !== 'undefined' && G.morale && G.morale.s1) || 0;
    const shown = el.style.display !== 'none' && s !== 0 && typeof gamePlaying !== 'undefined' && gamePlaying;
    if(!shown){ morPrev = null; return; }
    const up = s > 0, n = Math.min(2, Math.abs(s));
    el.dataset.c9Mor = up ? 'up' : 'down';
    el.setAttribute('role', 'button'); el.tabIndex = 0;
    el.setAttribute('aria-label', (up ? '사기충천 +' : '사기저하 ') + s + '단계 — 효과 보기');
    if(!morWired){
      morWired = true;
      el.addEventListener('keydown', ev => { if(ev.key === 'Enter' || ev.key === ' '){ ev.preventDefault(); el.click(); } });
      // 엔진 click(툴팁 열기) 다음에 — 툴팁을 같은 판 말투로(머리 이모지만 뺀다)
      el.addEventListener('click', () => {
        const t = $('morale-tip'); if(!t) return;
        t.dataset.c9Mor = el.dataset.c9Mor || 'up';
        const h = t.firstElementChild; if(h) h.textContent = h.textContent.replace(/^[\u{1F525}\u{1F4A7}]\s*/u, '');
      });
    }
    const w = mk('span', 'c9-mor');
    const dots = mk('span', 'c9-mor-d'); for(let i = 0; i < 2; i++) dots.appendChild(mk('i', i < n ? 'on' : ''));
    w.append(mk('b', 'c9-mor-t', up ? '사기충천' : '사기저하'), mk('span', 'c9-mor-v', (up ? '+' : '') + s), dots, mk('span', 'c9-mor-i', 'i'));
    el.replaceChildren(w);
    if(morPrev === null){
      fx(el, 'c9-mor', [{ translate: '-10px 0', opacity: 0 }, { translate: '0 0', opacity: 1 }], { duration: 240 });
      fx(w, 'c9-morw', [{ clipPath: 'inset(0 100% 0 0)' }, { clipPath: 'inset(0 0 0 0)' }], { duration: 320, delay: 60, fill: 'backwards' });
    } else if(morPrev !== s){
      const rise = s > morPrev, v = w.querySelector('.c9-mor-v');
      fx(v, 'c9-morv', [{ transform: `translateY(${rise ? 70 : -70}%)`, opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 260 });
      const dot = dots.children[Math.max(0, Math.min(1, Math.abs(s) - 1))];
      if(Math.abs(s) > Math.abs(morPrev)) fx(dot, 'c9-mord', [{ transform: 'scale(0)' }, { transform: 'scale(1.4)', offset: 0.6 }, { transform: 'none' }], { duration: 280 });
      fx(el, 'c9-morf', [{ filter: 'drop-shadow(0 3px 5px rgba(0,0,0,.5)) brightness(1.6)' }, { filter: 'drop-shadow(0 3px 5px rgba(0,0,0,.5)) brightness(1)' }], { duration: 600 });
    }
    morPrev = s;
  }
  if(typeof updateMoraleHUD === 'function'){
    const um0 = updateMoraleHUD;
    updateMoraleHUD = function(){
      const out = um0.apply(this, arguments);
      try{ decorateMorale(); }catch(e){}
      try{
        if(typeof gamePlaying !== 'undefined' && !gamePlaying && typeof G !== 'undefined' && G.morale && G.morale.s1)
          setTimeout(() => { try{ if(gamePlaying && morPrev !== ((G.morale && G.morale.s1) || 0)) updateMoraleHUD(); }catch(e){} }, 0);
      }catch(e){}
      return out;
    };
  }

  let sgOn = sg.classList.contains('on');
  new MutationObserver(() => {
    const on = sg.classList.contains('on');
    if(on === sgOn) return;
    sgOn = on;
    if(!on){ morPrev = null; fanTipClose(); return; }   // 숨은 동안 decorateMorale 이 안 불린다 — 돌아오면 등장부터. 경기 화면을 떠나면 타격 ⓘ 툴팁도 닫는다
    try{ if(typeof updateMoraleHUD === 'function' && typeof gamePlaying !== 'undefined' && gamePlaying && typeof G !== 'undefined' && G.morale && G.morale.s1) updateMoraleHUD(); }catch(e){}
  }).observe(sg, { attributes: true, attributeFilter: ['class'] });

  window.__c9V246 = { fxOk, fxCount: () => fxCount, cancelHist, decorateMorale, splitTactic, fanInfo, pkState: () => ({ sess: pkSess, seen: pkSeen }) };
})();
