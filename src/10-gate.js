/* ══════════════════════════════════════════════════════════════
   10-gate.js — 시작 게이트 (v138)

   왜 필요한가
     브라우저 자동재생 정책상 **사용자 제스처 전에는 소리를 낼 수 없다.**
     그런데 오프닝은 srcdoc iframe 안에서 로드 즉시 자동 재생된다.
     사용자가 오프닝을 보는 동안 부모 문서에는 입력이 없으므로 오디오가 잠긴 채로
     오프닝이 끝나 버리고, 오프닝 BGM 은 한 번도 울리지 못한다(v137 에서 확인).

   해결
     오프닝 iframe 의 **로드 자체를 탭 전까지 막아 둔다.**
     `srcdoc` 을 떼어 보관했다가, 탭하는 순간
       ① 오디오 잠금 해제·오프닝 큐 선로딩 → ② srcdoc 복원
     순서로 진행한다. iframe의 play()가 부모로 opening-start 신호를 보내므로
     화면 타임라인과 음원 재생 시작점이 같은 이벤트에 묶인다.

   TAP_GATE = false 로 두면 게이트 없이 기존 동작으로 돌아간다(운영 빌드 전환용).
   ══════════════════════════════════════════════════════════════ */

const TAP_GATE = true;      // 테스터 빌드: 시작 게이트 사용
const reducedMotion = ()=>{ try{ return matchMedia('(prefers-reduced-motion: reduce)').matches; }catch(e){ return false; } };
/* v237: 오프닝 문서(srcdoc 문자열)에서 그림 주소를 읽어 0순위로 받는다 — 이 화면 방향의 배경만(오프닝 layout 과 같은 규칙: 가로/세로 < 1.05 → tall) ·
   첫 장면 그림 먼저 · 로고(4.73초에 쓴다) 나중. 합본은 그림이 srcdoc 안에 data: 로 들어 있어 받을 것이 없다(출발 전 decode 만). */
function openingQueue(doc){
  try{
    if(typeof C9Load === 'undefined' || !doc) return;
    const tall = (innerWidth / Math.max(1, innerHeight)) < 1.05;
    const s = new Set(), re = /assets\/[A-Za-z0-9_.\-\/]+\.(?:webp|png|jpe?g)/g; let m;
    while((m = re.exec(doc))) s.add(m[0]);
    const L = [...s].filter(u => !(tall ? /-wide-/ : /-tall-/).test(u)).sort((a, b) => (/logo/.test(a) ? 1 : 0) - (/logo/.test(b) ? 1 : 0));
    C9Load.many(L, 0, true);
  }catch(e){}
}

(function(){
  if(!TAP_GATE){
    // 게이트를 끈 빌드에서는 data-srcdoc 을 즉시 srcdoc 으로 되돌려 기존 동작을 유지한다.
    // v237: 오프닝 그림은 0순위로 받고(경기 몫은 로비가 연다) · 오프닝에서 넘어오면 로비 그림을 기다린다.
    const restore = ()=>{ try{
      const f=document.querySelector('.opening-frame');
      if(f && !f.getAttribute('srcdoc')){
        const d=f.getAttribute('data-srcdoc');
        if(d){ openingQueue(d); f.setAttribute('srcdoc', d); }
      }
      if(typeof G !== 'undefined') G._viaOpening = true;
    }catch(e){} };
    if(document.readyState==='loading') document.addEventListener('DOMContentLoaded', restore);
    else restore();
    return;
  }

  let held = null, frame = null, done = false;

  // ① v139: 오프닝 로드를 **HTML 단계에서** 막는다.
  //    v138 은 JS 가 실행된 뒤 srcdoc 을 떼어냈다. 그 사이 iframe 이 이미 렌더링돼
  //    "오프닝 첫 장면이 깜빡 보였다가 게이트가 뜨는" 현상이 있었다.
  //    → game.html 의 속성을 `srcdoc` → `data-srcdoc` 으로 바꿔 브라우저가 아예 로드하지 않게 했다.
  //    여기서는 보관된 값을 읽기만 한다.
  function hold(){
    try{
      frame = document.querySelector('.opening-frame');
      if(!frame) return false;
      if(!held){
        const d = frame.getAttribute('data-srcdoc');
        const s2 = frame.getAttribute('srcdoc');
        if(d && d.length > 40){ held = d; }
        else if(s2 && s2.length > 40){ held = s2; frame.removeAttribute('srcdoc'); }
      }
      return true;
    }catch(e){ return false; }
  }

  function buildGate(){
    if(document.getElementById('tap-gate')) return;
    const g = document.createElement('div');
    g.id = 'tap-gate';
    g.setAttribute('role','button');
    g.setAttribute('aria-label','탭하여 시작');
    g.innerHTML =
        '<div class="tg-inner">'
      +   '<div class="tg-logo">엠팍 콜업나인</div>'
      +   '<div class="tg-sub">MPARK CALL-UP 9</div>'
      +   '<div class="tg-tap">TAP TO START</div>'
      +   '<div class="tg-note">화면을 누르면 소리와 함께 시작합니다</div>'
      + '</div>';
    document.body.appendChild(g);
    const go = (e)=>{ if(e) e.preventDefault(); release(); };
    g.addEventListener('pointerdown', go, {passive:false});
    g.addEventListener('click', go);
    window.addEventListener('keydown', function onk(e){
      if(done) { window.removeEventListener('keydown', onk); return; }
      if(e.key===' '||e.key==='Enter'){ e.preventDefault(); release(); }
    });
  }

  // iframe 타임라인이 보내는 오디오 동기 신호. BGM 시작을 임의 지연값으로 추정하지 않는다.
  window.addEventListener('message',e=>{
    try{
      if(!e||!e.data||e.data.type!=='CALLUP9_AUDIO') return;
      if(frame&&e.source!==frame.contentWindow) return;
      // 이미 오프닝이 돌고 있으면 재시작하지 않는다(끊김·중복 방지)
      if(e.data.action==='opening-start'){
        const st = BGM.state ? BGM.state() : null;
        if(!st || st.key!=='opening') { BGM.stop(); BGM.cue('opening'); }
      }
      else if(e.data.action==='opening-skip'){ BGM.stop(); BGM.start('title'); }
    }catch(err){}
  });

  // ② 탭 → 오디오 해제·큐 준비 → 오프닝 시작
  async function release(){
    if(done) return; done = true;
    /* v150 [수정] 오프닝 BGM 이 나오지 않던 문제.
       ① `BGM.prepare()` 는 정의되지 않은 메서드였다(엔진 교체 과정에서 사라짐).
          호출이 예외를 던지고 조용히 삼켜졌다.
       ② 오프닝 시작 신호를 iframe 의 postMessage 에만 의존했는데,
          srcdoc 복원 직후에는 `frame.contentWindow` 가 아직 새 문서로 바뀌지 않아
          출처 검사(`e.source!==frame.contentWindow`)에 걸려 무시될 수 있었다.
       ③ 그 사이 `SFX.unlock()` → `BGM.onUnlock()` 이 기본값인 **로비**를 켰다.
       → 해제 순간 오프닝을 **직접 예약**한다. 메시지는 보조 동기화로만 쓴다. */
    /* v155: iframe 로드가 메인 스레드를 막는 동안 BGM 을 시작하면 오디오가 끊긴다.
       오디오 컨텍스트만 먼저 깨워 두고, **iframe 로드가 끝난 뒤** 오프닝을 건다. */
    /* v157: unlock() 은 내부적으로 BGM.onUnlock() 을 부르고, 그게 기본값 로비를 켠다.
       잠금을 먼저 걸어야 '다른 멜로디가 잠깐 들리는' 현상이 없다. */
    try{ if(typeof BGM!=='undefined'){ BGM.hold(true); BGM.stop(); } }catch(e){}
    try{ if(typeof SFX!=='undefined') SFX.unlock(); }catch(e){}

    /* v237: 게이트는 오프닝이 **출발할 때** 걷는다(예전에는 탭 즉시 걷어, 그림을 받는 동안 오프닝이 빈 칸으로 돌다가 되감겼다 —
       실측 10 Mbps: 첫 출발 뒤 2.7초에 처음부터 다시 · 로고 10.6초). 0.3초 안에 못 떠나면 '불러오는 중'. */
    const g = document.getElementById('tap-gate');
    const hideGate = ()=>{ if(g){ g.classList.add('tg-out'); g.style.pointerEvents = 'auto'; setTimeout(()=>{ try{ g.remove(); }catch(e){} }, 340); } };   // 걷히는 0.34초에도 탭을 받는다 — '불러오는 중' 연타가 오프닝 스킵으로 새던 것
    setTimeout(()=>{ try{ if(!started && g){ const t = g.querySelector('.tg-tap'); if(t) t.textContent = '불러오는 중…'; g.classList.add('tg-wait'); } }catch(e){} }, 300);

    try{
      if(!frame) hold();
      if(frame){
        frame.style.visibility = '';
        frame.dataset.drive = '1';      // v237: 오프닝 문서가 스스로 play() 하지 않는다 — 부모가 그림을 푼 뒤 한 번만 부른다(되감기 없음)
        try{ frame.inert = true; }catch(e){}   // 출발 전에는 키보드(Tab → Enter)로 오프닝에 들어가 enterGame 하지 못하게
        if(held){ frame.setAttribute('srcdoc', held); held = null; }
      }
    }catch(e){}
    /* v158: 화면과 소리를 **같은 시점에** 출발시킨다.
       기존에는 iframe `load` 또는 700ms 폴백으로 BGM 을 걸었는데,
       애니메이션은 iframe 안에서 `play()` 가 불릴 때 시작되므로 둘이 어긋났다.
       실측: BGM 719ms vs iframe load 1458ms — **739ms 차이**.
       조명 4개(3380~3980ms)와 우퍼음이 미세하게 안 맞던 원인이다.

       → 부모가 iframe 의 `__op.play()` 를 **직접 호출**하고, 그 직전에 BGM 을 건다.
         큐는 `ctx.currentTime + 60ms` 부터 예약되므로 애니메이션도 60ms 늦춰 맞춘다. */
    let started = false, going = false;
    const AUDIO_LEAD = 60;          // startCue 의 스케줄 여유와 같은 값
    /* v237: 출발 전에 오프닝 문서의 그림을 decode 한다(상한 1.2초) — 받은 뒤에도 1672×941 다섯 장을 크로스페이드 도중에 처음 풀던 멈춤을 없앤다.
       그다음 게이트를 걷고 · 곡을 걸고 · play() 한 번. 로비 그림을 받아 풀기 시작한다(2 — 오프닝 6초 동안). */
    const playOnce = (op)=>{
      try{ frame.inert = false; }catch(e){}
      try{
        op.play();
        /* iframe 이 자체적으로 다시 play() 를 부르면 애니메이션만 처음부터 돌아
           우리가 맞춰 둔 소리와 어긋난다. 한 번 시작했으면 잠근다. */
        try{ op.play = function(){}; }catch(e){}
      }catch(e){}
    };
    const go = (viaOp)=>{
      if(started || going) return true;
      going = true;
      let ims = [];
      try{ const d = frame && frame.contentDocument; if(d) ims = [...d.images].filter(im => reducedMotion() || !im.closest('.logoIn')); }catch(e){}   // 로고는 4.73초에 쓴다 — 기다리지 않는다(동작 줄이기는 곧바로 최종 그림이라 로고까지)
      const dec = Promise.all(ims.map(im => { try{ return (im.decode ? im.decode() : Promise.resolve()).catch(()=>{}); }catch(e){ return null; } }));
      Promise.race([dec, new Promise(r => setTimeout(r, 1200))]).then(()=>{
        try{
          if(typeof BGM!=='undefined'){
            BGM.hold(false);
            BGM.stop(); BGM.cue('opening');
          }
        }catch(e){}
        /* 곡을 건 바로 다음에 play 를 예약한다(v158 — 곡은 cue 시각 + 60ms 에 고정 · 사이에 무거운 동기 일을 두지 않는다) */
        if(viaOp) setTimeout(()=>playOnce(viaOp), AUDIO_LEAD);
        else watchLate();
        started = true;
        hideGate();
        try{ if(typeof G !== 'undefined') G._viaOpening = true; }catch(e){}
        try{ if(typeof C9Load !== 'undefined') C9Load.opening(); }catch(e){}
        /* 로비 그림만 받기 시작한다(2) — 경기 몫은 로비에 들어온 뒤(C9Load.lobbyIdle)에 연다. 오프닝 동안 같이 받으면 회선을 나눠 로비 배너가 늦었다(10 Mbps 실측).
           주소 계산(숨은 로비의 계산된 스타일)은 play 뒤로 미룬다. */
        setTimeout(()=>{ try{ if(typeof C9Load !== 'undefined') C9Load.many(C9Load.urlsIn('s-lobby'), 2, true); }catch(e){} }, AUDIO_LEAD + 150);
      });
      return true;
    };
    /* 소리만 먼저 시작한 경우(go(null) — 오프닝 문서를 늦게 잡음) — 잡히는 대로 곡을 다시 맞추고 한 번 출발(10초까지) */
    const watchLate = ()=>{
      let n = 0;
      const iv = setInterval(()=>{
        try{
          const op = frame && frame.contentWindow && frame.contentWindow.__op;
          if(op && typeof op.play === 'function'){
            clearInterval(iv);
            try{ if(typeof BGM!=='undefined'){ BGM.stop(); BGM.cue('opening'); } }catch(e){}
            setTimeout(()=>playOnce(op), AUDIO_LEAD);
            return;
          }
        }catch(e){}
        if(++n > 100) clearInterval(iv);
      }, 100);
    };
    /* ★ 반드시 **새 문서가 로드된 뒤** 폴링해야 한다.
       srcdoc 복원 직후에는 contentWindow 가 아직 이전 문서를 가리켜,
       그쪽 __op.play() 를 불러 버린다(실측: 70ms 에 잡혔으나 실제 로드는 626ms). */
    let tries = 0;
    const poll = ()=>{
      if(started) return;
      try{
        const w = frame && frame.contentWindow;
        const op = w && w.__op;
        if(op && typeof op.play === 'function'){ go(op); return; }
      }catch(e){ /* 교차 출처면 접근 불가 */ }
      if(++tries < 120) requestAnimationFrame(poll);
      else go(null);                // 2초 안에 못 잡으면 소리만이라도 시작
    };
    const startPoll = ()=>{ tries = 0; requestAnimationFrame(poll); };
    /* v237: 오프닝 첫 4.7초에 쓰는 그림(클로즈업 · 구장 · 카드 뒷면)을 다 받으면 load 를 기다리지 않고 출발한다 — 로고(1.7 MB)는 그동안 마저 받는다.
       실측(10 Mbps · 게이트 0.5초 만에 탭): 로고까지 기다리면 탭 뒤 3.6초 '불러오는 중'. */
    let docSeen = null;
    const firstReady = ()=>{
      try{
        const w = frame && frame.contentWindow, d = frame && frame.contentDocument;
        if(!w || !d || !w.__op) return false;
        if(docSeen !== d && typeof C9Load !== 'undefined'){   // 새 오프닝 문서 — 그림이 실패하면 다시 받는다(부모의 포착 리스너는 iframe 을 못 본다)
          docSeen = d; d.addEventListener('error', ev => C9Load.retryImg(ev.target), true); C9Load.sweepFailed(d);
        }
        const ims = [...d.images].filter(im => reducedMotion() || !im.closest('.logoIn'));
        return ims.length > 0 && ims.every(im => im.complete && im.naturalWidth > 0);
      }catch(e){ return false; }
    };
    const readyPoll = ()=>{ if(started || going) return; if(firstReady()){ go(frame.contentWindow.__op); return; } setTimeout(readyPoll, 100); };
    setTimeout(readyPoll, 100);
    try{
      if(frame) frame.addEventListener('load', startPoll, {once:true});
    }catch(e){}
    setTimeout(()=>{ if(!started && !going) startPoll(); }, 5000);   // load(= 오프닝 그림을 다 받음)가 늦거나 오지 않는 환경 대비 — v237: 2.5 → 5초(그림을 기다리는 상한)


  }

  /* v237: 게이트가 떠 있는 동안 오프닝 그림을 먼저 받아 풀어 둔다(C9Load 0순위). 경기 그림(3 이상)은 오프닝이 출발할 때까지 잠근다.
     합본은 그림이 srcdoc 안에 data: 로 들어 있어 받을 것이 없다(오프닝 출발 전 decode 만). */
  function preloadOpening(){
    try{
      if(typeof C9Load === 'undefined') return;
      C9Load.hold();
      if(held) openingQueue(held);
    }catch(e){}
  }
  function boot(){
    if(!hold()){                 // 프레임이 아직 없으면 잠깐 재시도
      let n=0; const iv=setInterval(()=>{ if(hold()||++n>40){ clearInterval(iv); preloadOpening(); } }, 50);
    }
    preloadOpening();
    buildGate();
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();

  // 외부에서 상태를 확인·제어할 수 있게 열어 둔다(검증·운영용)
  window.TapGate = {
    isOpen: ()=>!done,
    release,
    disable(){ done = true; const g=document.getElementById('tap-gate'); if(g) g.remove();
               try{ if(typeof C9Load !== 'undefined') C9Load.open(); }catch(e){}   // v237: 게이트를 끄면 경기 몫 그림 받기를 곧바로 연다
               try{ if(!frame) hold();
                    if(frame && held){ frame.setAttribute('srcdoc', held); held=null; frame.style.visibility=''; } }catch(e){} }
  };
})();
