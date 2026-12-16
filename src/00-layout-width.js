/* ══ v215d 레이아웃 폭 판정 — 한 계약 한 자리 ══════════════════════════════════
   [사용자 지시 2026-10-01] "컨테이너 기준으로 전환".

   [왜] 지금까지 '넓은 화면' 판정이 **두 곳**에 있었다 —
     · CSS 의 `@media (min-width:820px)`
     · 03-ui.js 의 `window.matchMedia('(min-width:820px)')`
     둘 다 보는 것은 **뷰포트**다.

   [문제] 엠팍은 게임을 `<div class="left_cont">`(main_pc.css:225, width:710px) 안에 넣는다.
     · iframe 으로 넣으면 그 안의 뷰포트가 710 이라 미디어쿼리가 맞는다(실측 확인).
     · 그러나 **마크업을 그대로 심으면** 미디어쿼리는 바깥 뷰포트(1920)를 본다 —
       710px 상자 안에 2단 레이아웃이 들어가 깨진다.
     게임의 `.scr` 들은 <body> 직계라, 인라인으로 심으면 `.left_cont` 가 그 부모가 된다.

   [고침] 판정의 입력을 **게임이 들어앉은 상자의 폭**으로 바꾼다.
     여기 한 자리에서 재서 호스트 요소에 `data-bp="720 820 …"` 토큰을 찍고,
     CSS 와 JS 가 **그 하나만** 본다(규칙 13 — 한 계약 한 자리).

   ⚠ 이 모듈이 다루는 것은 **폭**뿐이다. 마크업을 그대로 심는 인라인 삽입에서는 #s-lobby 의 100dvh 와 #global-nav 의
     position:fixed 가 상자가 아니라 뷰포트를 본다(검토 실측). 호스트 상자(.left_cont)는 높이가 없어 '상자 높이를 변수로'
     는 순환이다 — 엠팍 임베드는 **iframe 전용**으로 못 박는다(embed/mlbpark-preview.html 도 iframe 이다).
   ⚠ 710 보다 작은 중단점(560·600·680·700)은 710 에서 뷰포트와 결과가 같으므로
     미디어쿼리로 남겨 두었다. 바꿀 이유가 없는 것은 바꾸지 않는다. */
(function () {
  'use strict';

  /*  변환한 중단점만 토큰으로 낸다. 1040·1101 은 max-width 짝을 표현하기 위한 것 —
      `(max-width:1039px)` 는 "1040 이상이 아님" 으로 쓴다. */
  /*  v216: 600 은 **경기 카메라의 'PC' 판정**이다(06-render.js idleZoom). 폰 360~430 은
      절대 못 넘고 710 임베드는 넘는다. 카메라도 같은 자리의 토큰을 보게 해 판정을 한 곳에 둔다. */
  var BP = [600, 720, 820, 900, 1040, 1101];
  var WIDE = 820;

  function host() {
    var s = document.getElementById('s-lobby') || document.querySelector('.scr');
    return (s && s.parentElement) || document.body || null;
  }

  function widthOf(el) {
    var w = el ? el.clientWidth : 0;
    /*  레이아웃 전이라 0 으로 나오는 순간에는 뷰포트로 대신한다. */
    return w > 0 ? w : (window.innerWidth || 0);
  }

  var _w = 0, _host = null;

  /*  폭이 실제로 달라졌을 때만 true 를 돌려준다 —
      ResizeObserver 가 이 함수를 부르므로 **변화 없음을 변화로 보고하면 고리가 생긴다**. */
  function apply() {
    var h = host();
    if (!h) return false;
    var w = widthOf(h);
    if (h === _host && w === _w) return false;
    /*  ⚠ 호스트가 바뀌면 **이전 호스트의 토큰을 지운다.** 남겨 두면 그것도 조상이라
        `:where([data-bp~="820"]) …` 가 계속 맞는다 — 실측: 게임을 710px 상자로 옮겼는데
        body 에 남은 토큰 때문에 2단 레이아웃이 그대로 적용됐다(히어로 694×839).
        토큰은 **언제나 한 요소에만** 있어야 한다. */
    if (_host && _host !== h) {
      _host.removeAttribute('data-bp');
      _host.removeAttribute('data-w');
    }
    _host = h; _w = w;
    var on = [];
    for (var i = 0; i < BP.length; i++) if (w >= BP[i]) on.push(String(BP[i]));
    var tok = on.join(' ');
    if (h.getAttribute('data-bp') !== tok) h.setAttribute('data-bp', tok);
    var mode = w >= WIDE ? 'wide' : 'narrow';
    if (h.getAttribute('data-w') !== mode) h.setAttribute('data-w', mode);
    return true;
  }

  window.LayoutW = {
    px: function () { apply(); return _w; },
    is: function (bp) { apply(); return _w >= bp; },
    wide: function () { apply(); return _w >= WIDE; },
    host: host,
    sync: apply
  };

  function kick() {
    if (!apply()) return;
    /*  v218 [검증기 결함을 쫓다 발견] `const LB`(03-ui.js) 는 window 속성이 아니라 window.LB 는 늘 undefined 였다 —
        이 즉시 재렌더는 한 번도 실행된 적이 없고, 로비 재배치는 03-ui.js 의 resize/ResizeObserver(40ms 디바운스)가 맡아 왔다.
        의도대로 고친다(호스트 폭이 창 크기와 따로 바뀌는 임베드에서 의미가 있다). render 는 멱등이라 두 번 불려도 무해. */
    if (typeof LB !== 'undefined' && LB && typeof LB.render === 'function') { try { LB.render(); } catch (e) { } }
  }

  /*  스크립트가 .scr 들 **뒤**에서 실행되므로 여기서 바로 한 번 찍는다 —
      첫 페인트 전에 올바른 레이아웃이 되도록. */
  apply();

  function boot() {
    apply();
    var h = host();
    try { if (h && window.ResizeObserver) new ResizeObserver(kick).observe(h); } catch (e) { }
    window.addEventListener('resize', kick);
    window.addEventListener('orientationchange', kick);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
