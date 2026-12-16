/* v248 — ① 전술 선택창을 '투타·n구 단' 오른쪽 끝과 화면 오른쪽 끝 사이 가운데로 · ② 중계창 펼침 애니메이션 · ③ 투수 교체 닫힘 애니메이션.
   스타일은 styles/55-v248.css. 상태(열림 · 모드)는 원래 코드가 정하고 여기서는 위치 · 연출만 얹는다. */
(function(){
  'use strict';
  const $ = id => document.getElementById(id);
  const reduced = () => window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ── ① 전술창 가운데 놓기 — 왼쪽 단(타자 · 투수 카드 #c9-context, n구 이력 #c9-history)의 오른쪽 끝 L 과 화면 오른쪽 끝 사이 가운데.
     패널의 오른쪽 여백만 바꾼다(가로 화면의 scale 은 오른쪽 아래 기준이라 보이는 폭 그대로 계산된다). 자리가 모자라면 원래 CSS 그대로. */
  let lastRight = null;
  function vis(el){ if(!el) return null; const r = el.getBoundingClientRect(); if(r.width < 2 || r.height < 2) return null;
    const cs = getComputedStyle(el); return (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) ? null : r; }
  function placeTactic(){
    const sg = $('s-game'), tp = $('tactic-panel');
    if(!sg || !tp || !sg.classList.contains('c9-ui') || !sg.offsetParent) return;
    if(tp.style.display === 'none' || !vis(tp)){ return; }
    const S = sg.getBoundingClientRect();
    let L = S.left;
    for(const id of ['c9-context', 'c9-history']){ const r = vis($(id)); if(r && r.left < S.left + S.width/2) L = Math.max(L, r.right); }
    if(lastRight != null) tp.style.removeProperty('right');
    const P = tp.getBoundingClientRect(), base = S.right - P.right;   // CSS 가 준 원래 여백
    const gap = S.right - L, right = (gap - P.width) / 2;
    if(L <= S.left || right < base){ lastRight = null; return; }   // 원래 여백보다 화면 끝에 붙이지는 않는다
    if(Math.abs(right - base) < .5){ lastRight = null; return; }
    tp.style.setProperty('right', right.toFixed(1) + 'px', 'important'); tp.style.setProperty('left', 'auto', 'important');
    lastRight = right;
  }
  (function loop(){ try{ placeTactic(); }catch(e){} requestAnimationFrame(loop); })();

  /* ── ② 중계창 펼침 — 18 의 단추 처리기(#c9-live-label button)가 클래스를 바꾸기 전 · 후의 #cw-wrap 상자를 재서
     clip-path 로 접힌 크기 → 펼친 크기로 연다(260ms). 새로 보이는 줄은 아래에서 차례로 떠오른다. */
  let before = null;
  document.addEventListener('click', e => {
    const b = e.target && e.target.closest && e.target.closest('#c9-live-label button');
    before = b && $('cw-wrap') ? $('cw-wrap').getBoundingClientRect() : null;
  }, true);
  document.addEventListener('click', e => {
    const b = e.target && e.target.closest && e.target.closest('#c9-live-label button');
    const w = $('cw-wrap'), sg = $('s-game');
    if(!b || !before || !w || !sg || reduced() || !w.animate) return;
    if(!sg.classList.contains('c9-commentary-open')) return;     // 펼칠 때만
    const A = w.getBoundingClientRect();
    const t = Math.max(0, before.top - A.top), bt = Math.max(0, A.bottom - before.bottom);
    const r = Math.max(0, A.right - before.right), l = Math.max(0, before.left - A.left);
    w.animate([{clipPath:`inset(${t}px ${r}px ${bt}px ${l}px)`}, {clipPath:'inset(0px 0px 0px 0px)'}],
              {duration:260, easing:'cubic-bezier(.2,.85,.25,1)'});
    const lines = [...(($('commentary')||{}).children||[])].slice(0, 8);
    lines.forEach((el, i) => el.animate && el.animate([{opacity:0, transform:'translateY(8px)'}, {opacity:1, transform:'none'}],
              {duration:220, delay:40 + i*28, easing:'ease-out', fill:'backwards'}));
    before = null;
  });

  /* ── ③ 투수 교체 — 여는 연출은 CSS(55). 닫을 때 짧게 내려가며 사라진 뒤 원래 closeSubMenu 를 부른다. */
  if(typeof closeSubMenu === 'function'){
    const orig = closeSubMenu;
    closeSubMenu = function(){
      const p = $('sub-panel');
      if(!p || p.style.display === 'none' || reduced()){ return orig.apply(this, arguments); }
      p.classList.add('c9-sub-out');
      setTimeout(() => { p.classList.remove('c9-sub-out'); orig(); }, 160);
    };
  }
  if(typeof openSubMenu === 'function'){
    const origOpen = openSubMenu;
    openSubMenu = function(){ const p = $('sub-panel'); if(p) p.classList.remove('c9-sub-out'); return origOpen.apply(this, arguments); };
  }
})();
