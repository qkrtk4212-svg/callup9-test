/* ═══ v235 [사용자 지시 26차] 대전 준비 등장 · PLAY BALL 연출 — FaceoffFX ═══════════════════════════════════════════
   (10/22) "깃발이 퇴장하고, 선수들이 등장 후 화면이 한 번 깜빡인다. 해결필요. 그리고 선수 등장 모션은 선수들이 슥 제시되는 것이 아닌,
    선수들이 빡! 하고 들어와 대치구도가 되는 느낌으로. 선수 등장이 끝난 후, 게임시작 버튼의 경우 가운데 vs가 무언가 힘찬 이펙트와 함께
    플레이볼 버튼으로 변경되었으면 좋겠음. 이펙트가 화살처럼 주기적으로 가는 것보다, 계속해서 빛줄기와 파티클 등이 흐르는 게 나아보임.
    플레이볼 버튼은 지금보다 2배 키워야하며 …" → 시안(https://claude.ai/artifact/FB5kVBKpYcFMEZdkuUebtN)에서 사용자가 고른 값을 그대로(FO_FX) · "진행 · 착지섬광겹침 해결필요".
   · 등장: 선수마다 화면 앞으로 튀어나오며(zoom) 착지 — 찌그러짐 · 튕김 · 섬광 · 먼지 · 흔들림, 두 별 먼저 · 레드가 0.08초 늦게. 두 팀이 다 들어오면 사선 충격파 + VS 내리꽂기.
   · VS → PLAY BALL: VS 가 힘을 모았다가(빛줄기가 화면 끝에서 자라 들어온다) 폭발하며 PLAY BALL 버튼(첨부 제시안 2 · 바이트 그대로)으로. 아래 '게임 시작' 알약은 숨긴다
     (DOM 에는 남긴다 — 자동 검사 enter_game 이 글자로 찾아 누른다). PLAY BALL 을 누르면 faceoffStart().
   · 그 뒤로 사선을 따라 청 · 적 빛줄기(첨부 그림 25 · 26 을 축 방향으로 이어 붙여 흘린다 — 그림은 그대로) · 흐르는 입자 · 버튼 뒤 광채 · 둘레 반짝임이 계속 흐른다.
     얼굴 보호: 빛줄기 · 광채 · 입자를 모든 선수의 얼굴 상자(검출기의 별 얼굴 상자 — 블루 u .28~.82 · 레드 u .18~.72 · v .36~.70)에서 지운다.
   · 착지 섬광 겹침(26차 "착지섬광겹침 해결필요"): 여러 선수가 거의 동시에 착지하면 섬광이 더해져(가산 합성) 화면이 하얗게 떴다(가로 PC 실측) →
     살아 있는 섬광 밝기의 합을 한 번의 섬광(FO_FX.flash)으로 묶는다(새 섬광은 남은 몫만큼만) · 보조 선수 섬광은 작게.
   · 깜빡임: 원인은 깃발이 걷힌 뒤 대전 준비 그림을 받기 시작하던 것(10 Mbps 실측) — 16-flags.js 가 덮인 동안 이 모듈의 preload() 가 끝나야 '입장하기' 를 연다.
     등장 중 레이어 오르내림도 없앤다(화면 전환 scrIn2 끔 · will-change 유지 — styles/48-v235.css).
   · 연출의 무작위(먼지 · 파편 · 입자)는 게임 난수(Math.random)를 쓰지 않는다(시드로 도는 검사기의 경기 흐름을 바꾸지 않게 — v234 교훈) — fxRand.
   · 동작 줄이기: 움직임 없이 최종 그림(선수 · PLAY BALL · 정지된 광채).
   그리는 층: 뒤 캔버스 z 42(빛줄기 · 광채 · 입자 — 대치선 40 위 · VS 45 · 버튼 46 아래) · 앞 캔버스 z 50(섬광 · 충격파 · 먼지 · 파편). 검출기 verify/verify_v235.py. */
const FO_FX = {
  entryStyle: 'zoom', entryStart: .5, entryDur: .25, entryGap: .03, entryOrder: 'starsFirst', teamLag: .08, entryDist: .2,
  squash: .07, rebound: .05, shake: 3, flash: .6, dust: 16, speedLines: true, clash: .25, vsSlam: true,
  pbDelay: .35, pbCharge: .5, pbBurst: 1.05, pbPulse: .5, pbScale: 2,
  streams: true, faceGuard: true, streamSpeed: 1, streamThick: .5, streamCore: .45, streamAlpha: .85, streamLayers: 3,
  particles: 110, particleSize: 1, glow: .65, lineOpacity: .6,
};
const FO_PB = { src: 'assets/pb/p2.webp', shape: 'wide', ar: 2000 / 650 };   // 사용자 제시안 2(청적 쐐기) · 크기 1 = VS 폭 × 1.8(이전 시안) → × pbScale
const FO_STREAM = { blue: 'assets/fx/stream-blue.webp', red: 'assets/fx/stream-red.webp' };

const fxRand = (() => { let a = (Math.floor(performance.now() * 1000) ^ 0x9e3779b9) >>> 0;   // mulberry32 — 게임 난수와 따로
  return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; })();

const FaceoffFX = (() => {
  const S = FO_FX;
  const rnd = (a, b) => a + fxRand() * (b - a);
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const reduced = () => { try{ return c9Reduced(); }catch(e){ return false; } };
  const el = id => document.getElementById(id);
  let SCR, STAGE, BOARD, VS, cvB, cvF, cxB, cxF, PBW, PBB, PBI;
  let token = 0, running = false, state = 'off';

  /* ── 그림 미리 받기(디코드까지) — URL 마다 한 번 ── */
  const _img = new Map();
  function loadImg(u){
    if(!u) return Promise.resolve(null);
    if(_img.has(u)) return _img.get(u);
    const p = new Promise(res => { const im = new Image(); im.onload = () => (im.decode ? im.decode() : Promise.resolve()).catch(() => {}).then(() => res(im)); im.onerror = () => { _img.delete(u); res(null); }; im.src = u; });
    _img.set(u, p); return p;   // 실패는 남기지 않는다(다음 판 · 다음 미리 받기에서 다시 받는다 — 검토 반영)
  }
  const cssUrl = e => { if(!e) return null; const m = /url\(["']?(.*?)["']?\)/.exec(getComputedStyle(e).backgroundImage || ''); return m ? m[1] : null; };
  /* 무대 층(CSS 배경 — 단일 HTML 에서는 이미 data: · 같은 그림을 두 번 싣지 않으려 계산된 스타일에서 읽는다) + 버튼 · 빛줄기 */
  function stageUrls(forWarm){
    const scr = el('s-faceoff'); if(!scr) return [];
    const sel = forWarm ? '.fo4-fx, .fo4-line, .fo4-vs' : '.fo4-stadium, .fo4-fx, .fo4-line, .fo4-vs';
    return [...scr.querySelectorAll(sel)].map(cssUrl).concat(forWarm ? [stadiumForScreen()] : []).concat([FO_PB.src, FO_STREAM.blue, FO_STREAM.red]).filter(Boolean);
  }
  /* 로비에서는 대전 준비가 숨어 있어(display none) 컨테이너 질의(가로 PC 구장 — 44-v232.css)를 못 탄다 — 규칙에서 지금 창의 모드에 맞는 구장 그림을 고른다(가로 PC = 폭 ≥ 600 · 가로 ≥ 세로) */
  function stadiumForScreen(){
    const pcw = innerWidth >= 600 && innerWidth / Math.max(1, innerHeight) >= 1; let base = null, pc = null;
    const url = (r, href) => { const m = /url\(["']?(.*?)["']?\)/.exec((r.style && r.style.backgroundImage) || ''); if(!m) return null;
      try{ return /^data:/.test(m[1]) ? m[1] : new URL(m[1], href || location.href).href; }catch(e){ return m[1]; } };   // 규칙의 상대 경로는 그 시트 기준
    const walk = (rules, cont, href) => { for(const r of rules){ try{
      if(typeof CSSContainerRule !== 'undefined' && r instanceof CSSContainerRule) walk(r.cssRules, true, href);
      else if(r.selectorText){ if(/\.fo4-stadium\b/.test(r.selectorText)){ const u = url(r, href); if(u){ if(cont) pc = u; else base = u; } } }
      else if(r.cssRules) walk(r.cssRules, cont, href);
    }catch(e){} } };
    for(const ss of document.styleSheets){ try{ walk(ss.cssRules, false, ss.href); }catch(e){} }
    return pcw ? (pc || base) : base;
  }
  /* 대전 준비가 그려진 뒤(덮인 동안): 무대 층 + 원화(DOM img 를 바로 디코드) + 글꼴 */
  /* v237: 덮인 동안 경기 첫 장면의 그림까지 — 장착 구장(2508² 를 경기 첫 프레임에 처음 풀던 멈춤) · 선수 · 공. C9Load 1순위(지금 화면 몫) + decode.
     준비 문의 상한(15초)이 그대로 지킨다 — 못 받으면 경기는 예전처럼 다 받는 대로 그린다. */
  const GAME_WAIT_MS = 6000;   // 깃발이 덮은 때부터 — 광고 카드(3초 + 입장)보다 길게 · 느린 회선에서 덮개를 무한정 늘이지 않게
  function gameReady(){
    try{
      if(typeof C9Load === 'undefined') return Promise.resolve();
      const L = [];
      try{ if(typeof stadiumImg === 'function' && typeof G !== 'undefined' && G.player){ const im = stadiumImg(G.player.stadium || 'empty', 1, true); if(im) L.push(C9Load.img(STADIUMS[G.player.stadium || 'empty'].src, 1, true)); } }catch(e){}
      try{ if(typeof C9Maps !== 'undefined' && typeof G !== 'undefined' && G.player) L.push(C9Maps.want(G.player.stadium || 'empty', 1)); }catch(e){}   // v238: 새 맵의 고해상도 층(전체보기 · 중앙 원본 · 상세층 · 가운데 타일) — 같은 상한(GAME_WAIT_MS) 안에서
      try{ if(typeof DOT9 !== 'undefined' && DOT9.wanted) L.push(DOT9.ready()); }catch(e){}   // v267: 새 도트 — 몸 · 이번 경기 선수들의 얼굴
      try{ if(typeof CHARACTER_PACK !== 'undefined') for(const u of Object.values(CHARACTER_PACK.textures || {})) L.push(C9Load.img(u, 1, true)); }catch(e){}
      return Promise.all(L);
    }catch(e){ return Promise.resolve(); }
  }
  function preload(){
    const scr = el('s-faceoff'); if(!scr) return Promise.resolve();
    const imgs = [...scr.querySelectorAll('img')].map(im => (im.decode ? im.decode() : Promise.resolve()).catch(() => {}));
    const f = (document.fonts && document.fonts.load) ? document.fonts.load('400 20px CallupDisplay', 'AI 상대 게임 시작').catch(() => {}) : Promise.resolve();
    const game = Promise.race([gameReady(), new Promise(r => setTimeout(r, GAME_WAIT_MS))]);   // 경기 그림은 상한까지만 기다린다 — 그 뒤에는 PLAY BALL 까지 마저 받는다(덮개를 구장 받는 시간만큼 늘이지 않게)
    return Promise.all([f, ...imgs, ...stageUrls().map(loadImg), prepStreams(), game])   // 빛줄기 띠 자르기까지(v236 — 충전 첫 프레임에서 하지 않게) · 경기 첫 장면 그림(v237)
      .then(r => { if(SCR && state === 'pre' && running) warmGPU(); return r; });     // 그리고 덮인 동안 GPU 첫 사용을 미리(v236)
  }
  /* 로비에서(대전 시작 전): 깃발 다섯 벌 → 무대 층 · 버튼 · 빛줄기 · 내 덱 원화. 누르는 순간에는 새로 받기 시작하지 않는다(10 Mbps 실측: 누름 → 깃발 9.0초 → 0.07초). */
  let warmP = null;
  function warm(){
    if(warmP) return warmP;
    const FW = (typeof FlagWipe !== 'undefined' && FlagWipe.warm) ? FlagWipe : null;
    warmP = (FW ? FW.warm(false) : Promise.resolve()).then(() => {          // ① 깃발 한 벌(누르면 곧바로 덮을 것)
      const L = stageUrls(true);                                            // ② 대전 준비 무대 층(구장은 이 화면 모드의 것) · 버튼 · 빛줄기 · 내 덱 원화
      try{ const d = getActiveDeck(); [d.pitcher, ...(d.batters || []), ...(d.bullpen || [])].filter(Boolean).forEach(id => { const c = findCard(id); const u = c && faceoffPortraitSrc(c); if(u) L.push(u); }); }catch(e){}
      return Promise.all(L.map(loadImg)).then(prepStreams);                    // 빛줄기 띠까지 잘라 둔다(v236)
    }).then(() => FW ? FW.warm(true) : null)                                // ③ 나머지 깃발
      .catch(() => {}).then(() => { warmP = null; });
    return warmP;
  }

  /* ── 층 만들기 · 기하 ── */
  function ensure(){
    SCR = el('s-faceoff'); STAGE = el('fo3-stage'); BOARD = el('fo3-board'); VS = BOARD && BOARD.querySelector('.fo4-vs');
    if(!BOARD) return false;
    if(!cvB || !cvB.isConnected){
      cvB = document.createElement('canvas'); cvB.className = 'fo3-fxb';
      cvF = document.createElement('canvas'); cvF.className = 'fo3-fxf';
      PBW = document.createElement('div'); PBW.className = 'fo3-pbw';
      PBW.innerHTML = '<button class="fo3-pb" type="button" aria-label="PLAY BALL — 경기 시작"><img alt="PLAY BALL" draggable="false"></button>';
      BOARD.append(cvB, cvF, PBW); cxB = cvB.getContext('2d'); cxF = cvF.getContext('2d');
      PBB = PBW.firstElementChild; PBI = PBB.firstElementChild; PBI.src = FO_PB.src;
      PBB.addEventListener('click', () => { if(state !== 'idle') return; pbPress(); if(typeof faceoffStart === 'function') faceoffStart(); });
    }
    return true;
  }
  const GEO = { W: 1, H: 1, cx: 0, cy: 0, ang: 0, unit: 1, vsw: 90, vsh: 100, pbw: 200, pbh: 60 };
  /* VS 는 연출 중 크기 · 투명도가 바뀐다 — 화면상 상자가 아니라 레이아웃 값(offset)으로 잰다(translate(-50%,-50%) 라 offsetLeft/Top = 가운데) */
  function measure(){
    if(!VS || !STAGE) return;
    GEO.W = STAGE.clientWidth || 1; GEO.H = STAGE.clientHeight || 1;
    GEO.cx = VS.offsetLeft; GEO.cy = VS.offsetTop; const vcs = getComputedStyle(VS); GEO.vsw = parseFloat(vcs.width) || VS.offsetWidth || 90; GEO.vsh = parseFloat(vcs.height) || VS.offsetHeight || 100;   // 소수 폭(offset 은 정수로 반올림 — 320 폭에서 버튼이 1.6px 작았다) GEO.unit = GEO.vsh / 100;
    GEO.ang = parseFloat(getComputedStyle(STAGE).getPropertyValue('--ang')) * Math.PI / 180 || 0;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    for(const [cv, cx] of [[cvB, cxB], [cvF, cxF]]){ const w = Math.round(GEO.W * dpr), h = Math.round(GEO.H * dpr); if(cv.width !== w || cv.height !== h){ cv.width = w; cv.height = h; } cx.setTransform(dpr, 0, 0, dpr, 0, 0); }
    let w = GEO.vsw * 1.8 * S.pbScale, h = w / FO_PB.ar;
    const k = Math.min(1, GEO.W * .94 / w, GEO.H * .5 / h); w *= k; h *= k;
    GEO.pbw = w; GEO.pbh = h;
    BOARD.style.setProperty('--pbw', w.toFixed(1) + 'px'); BOARD.style.setProperty('--pbh', h.toFixed(1) + 'px');
  }

  /* ── 진행 ── */
  const at = (ms, fn) => { const t = token; setTimeout(() => { if(t === token) fn(); }, ms); };
  const players = () => [...document.querySelectorAll('#fo-c1 .fo3-p, #fo-c2 .fo3-p')];
  function cancelAnims(){ for(const e of [...players(), VS, PBW, STAGE]) if(e && e.getAnimations) e.getAnimations().forEach(a => { try{ a.cancel(); }catch(_){} }); }
  function setState(s){ state = s; if(SCR) SCR.dataset.fx = s; }
  /* showFaceoff(03-ui.js)가 화면을 띄운 뒤 부른다 — 선수는 숨긴 채(등장 전), VS 도 숨김(내리꽂기 전) */
  function prepare(){
    if(!ensure()) return;
    token++; cancelAnims(); FX.clear(); FX.mode = 'off'; FX.shake = 0; STAGE.style.transform = ''; unwarm();
    if(cxB){ cxB.clearRect(0, 0, GEO.W, GEO.H); cxF.clearRect(0, 0, GEO.W, GEO.H); }
    for(const k of ['blue', 'red']) if(TEX[k] === 'fail') TEX[k] = null;                       // 빛줄기 그림을 못 받았으면 이번 판에 다시
    if(PBI && PBI.complete && !PBI.naturalWidth){ PBI.removeAttribute('src'); PBI.src = FO_PB.src; }   // 버튼 그림도
    SCR.classList.add('fofx', 'fofx-pre', 'fofx-prevs'); SCR.classList.remove('fofx-vsoff');
    PBW.classList.remove('on'); BOARD.style.setProperty('--fx-line', 1);
    setState('pre'); measure(); loop(true);
  }
  /* 등장 시작(초 뒤) — 깃발 경로는 깃발이 걷히기 시작할 때 FO_FX.entryStart, 그 밖(광고 화면 대체 · 검사기의 showFaceoff)은 0 */
  function play(delay){
    if(!ensure()) return;
    if(reduced()){ finish(); return; }
    at(Math.max(0, delay || 0) * 1000, entrance);
  }
  /* 곧바로 최종 그림(동작 줄이기 · 검사) */
  function finish(){
    if(!ensure()) return;
    token++; cancelAnims(); FX.clear(); FX.shake = 0; STAGE.style.transform = ''; unwarm(); measure();
    SCR.classList.remove('fofx-pre', 'fofx-prevs'); SCR.classList.add('fofx', 'fofx-vsoff');
    PBW.classList.add('on'); BOARD.style.setProperty('--fx-line', S.lineOpacity);
    FX.mode = reduced() ? 'still' : 'idle'; setState('idle'); loop(true);
    if(!reduced()) breathe();
  }
  /* 대전 준비를 떠날 때(startGamePlay · goScreen) — 남은 타이머(등장 · 모으기 · 폭발)를 끊고 상태를 off 로. 그리기 고리는 떠나는 화면(.leaving — 0.2초 겹침)이
     사라질 때까지 마지막 그림(PLAY BALL 누름 섬광 · 흐르던 빛줄기)을 이어 그리고 스스로 멈춘다(frame → halt). 캔버스 · 효과 목록은 그때 · 다음 prepare 가 비운다
     (검토 반영 — 예전에는 누르는 순간 캔버스를 비워 누름 연출이 한 프레임도 안 보이고 빛줄기가 뚝 끊겼다). */
  function stop(){
    token++;
    if(!SCR) return;
    if(state !== 'off') setState('off');
    if(!(SCR.classList.contains('on') || SCR.classList.contains('leaving'))) halt();
  }
  function halt(){
    running = false; FX.clear(); FX.shake = 0; unwarm(); if(STAGE) STAGE.style.transform = '';
    if(cxB){ cxB.clearRect(0, 0, GEO.W, GEO.H); cxF.clearRect(0, 0, GEO.W, GEO.H); }
  }

  /* ── 선수 등장 ── */
  const isStar = e => e.dataset.role === '선발' || e.dataset.role === '지명타자';
  function entrance(){
    measure(); setState('entrance');
    if(!S.vsSlam) SCR.classList.remove('fofx-prevs');
    const sr = STAGE.getBoundingClientRect(); let last = 0;
    for(const [side, sel] of [['home', '#fo-c1 .fo3-p'], ['away', '#fo-c2 .fo3-p']]){
      const z = e => +getComputedStyle(e).zIndex || 0;
      let order = [...document.querySelectorAll(sel)].sort((a, b) => z(a) - z(b));             // 뒤 → 앞
      if(S.entryOrder === 'starsFirst') order = order.filter(isStar).concat(order.filter(e => !isStar(e)));
      const base = side === 'away' ? S.teamLag : 0;
      order.forEach((e, k) => { last = Math.max(last, slam(e, side, base + (S.entryOrder === 'together' ? 0 : k * S.entryGap), sr)); });
    }
    SCR.classList.remove('fofx-pre');
    at(last * 1000 + 30, clash);
    at((last + .05 + (S.vsSlam ? .28 : 0) + S.pbDelay) * 1000, transformPB);
  }
  function slam(e, side, delay, sr){
    const r = e.getBoundingClientRect(), px = r.left - sr.left + r.width / 2, py = r.top - sr.top + r.height / 2;
    const star = isStar(e), dur = S.entryDur * (star ? 1.15 : 1), W = GEO.W, H = GEO.H;
    let dx, dy, sc0 = 1.16, rot = 0, op0 = 1;
    if(S.entryStyle === 'drop'){ dx = (side === 'home' ? -1 : 1) * W * .03; dy = -(py + r.height * .6) - H * .08; rot = side === 'home' ? -5 : 5; sc0 = 1.08; }
    else if(S.entryStyle === 'zoom'){ dx = (px - GEO.cx) * .18; dy = (py - GEO.cy) * .18; sc0 = 2.4; op0 = 0; }
    else { let vx = px - GEO.cx, vy = py - GEO.cy; const n = Math.hypot(vx, vy) || 1; vx /= n; vy /= n;
      const bx = side === 'home' ? -.72 : .72, by = side === 'home' ? -.7 : .7; vx = vx * .55 + bx * .45; vy = vy * .55 + by * .45; const m = Math.hypot(vx, vy) || 1; vx /= m; vy /= m;
      const dist = S.entryDist * Math.max(W, H); dx = vx * dist; dy = vy * dist; rot = (side === 'home' ? -1 : 1) * 9; }
    const sq = S.squash, rb = S.rebound, hop = r.height * rb * .35;
    e.animate([
      { transform: `translate(${dx.toFixed(1)}px,${dy.toFixed(1)}px) rotate(${rot}deg) scale(${sc0})`, opacity: op0, offset: 0, easing: 'cubic-bezier(.62,.02,.96,.42)' },
      { transform: `translate(0px,0px) rotate(0deg) scale(${(1 + sq).toFixed(3)},${(1 - sq).toFixed(3)})`, opacity: 1, offset: .6, easing: 'cubic-bezier(.2,.75,.35,1)' },
      { transform: `translate(${(-dx * rb * .05).toFixed(1)}px,${(-dy * rb * .05 - hop).toFixed(1)}px) scale(${(1 - sq * .35).toFixed(3)},${(1 + sq * .35).toFixed(3)})`, opacity: 1, offset: .82, easing: 'ease-in' },
      { transform: 'none', opacity: 1, offset: 1 },
    ], { duration: dur * 1000, delay: delay * 1000, fill: 'both' });
    const land = delay + dur * .6;
    if(S.speedLines && S.entryStyle !== 'zoom') FX.add(speedLines(e, delay, dur * .6, dx, dy));
    at(land * 1000, () => impact(e, star));
    return land + dur * .4;
  }
  function impact(e, star){
    const sr = STAGE.getBoundingClientRect(), r = e.getBoundingClientRect();
    const x = r.left - sr.left + r.width / 2, y = r.top - sr.top + r.height * .55, fy = r.top - sr.top + r.height * .97;
    if(S.flash > 0) addFlash(x, y, r.width * (star ? .75 : .5), S.flash * (star ? 1 : .55), star ? .14 : .1);
    for(let i = 0; i < Math.round(S.dust * (star ? 1.3 : .7)); i++) FX.add(dust(x + rnd(-.35, .35) * r.width, fy, r.width));
    kick(S.shake * (star ? 1 : .45));
  }
  function clash(){
    const k = S.clash; setState('clash');
    if(k > 0){
      FX.add(sweep(k)); FX.add(ring(GEO.cx, GEO.cy, GEO.vsh * .4, Math.max(GEO.W, GEO.H) * .55 * k, .45, 5 * GEO.unit * k, true));
      FX.add(screenFlash(.22 * k, .16)); kick(S.shake * 1.25 * k);
    }
    if(S.vsSlam){
      SCR.classList.remove('fofx-prevs');
      VS.animate([
        { transform: 'translate(-50%,-50%) scale(3)', opacity: 0, filter: 'brightness(2.4)' },
        { transform: 'translate(-50%,-50%) scale(.88)', opacity: 1, filter: 'brightness(1.6)', offset: .62 },
        { transform: 'translate(-50%,-50%) scale(1)', opacity: 1, filter: 'brightness(1)' },
      ], { duration: 280, easing: 'cubic-bezier(.3,.9,.3,1)' });
      at(170, () => { addFlash(GEO.cx, GEO.cy, GEO.vsh * 1.2, .7, .16); kick(S.shake * .8); });
    }
  }

  /* ── VS → PLAY BALL ── */
  function transformPB(){
    measure(); setState('charge');
    VS.getAnimations().forEach(a => a.cancel());
    VS.animate([{ transform: 'translate(-50%,-50%) scale(1)', filter: 'brightness(1)' }, { transform: 'translate(-50%,-50%) scale(1.16)', filter: 'brightness(1.9) drop-shadow(0 0 10px #fff)' }],
      { duration: S.pbCharge * 1000, fill: 'forwards', easing: 'cubic-bezier(.5,0,.9,.55)' });
    FX.mode = 'charge'; FX.chargeT = 0; FX.chargeDur = Math.max(.05, S.pbCharge);
    at(S.pbCharge * 1000, burst);
  }
  function burst(){
    const b = S.pbBurst;
    VS.getAnimations().forEach(a => a.cancel());
    const v = VS.animate([{ transform: 'translate(-50%,-50%) scale(1.16)', opacity: 1, filter: 'brightness(2)' }, { transform: 'translate(-50%,-50%) scale(1.9)', opacity: 0, filter: 'brightness(3)' }], { duration: 170, fill: 'forwards' });
    v.onfinish = v.oncancel = () => SCR.classList.add('fofx-vsoff');   // 폭발(170ms)이 보인 뒤 숨김 — 바로 숨기면 visibility 가 애니메이션을 가렸다(검토 반영)
    if(b > 0){
      FX.add(screenFlash(.5 * b, .22)); addFlash(GEO.cx, GEO.cy, Math.max(GEO.pbw, GEO.pbh) * 1.1, 1, .3, true);
      FX.add(ring(GEO.cx, GEO.cy, GEO.pbh * .3, Math.max(GEO.W, GEO.H) * .7 * b, .55, 7 * GEO.unit * b, true));
      FX.add(ring(GEO.cx, GEO.cy, GEO.pbh * .2, Math.max(GEO.W, GEO.H) * .4 * b, .4, 3 * GEO.unit * b, false));
      FX.add(rays(GEO.cx, GEO.cy, b));
      for(let i = 0; i < Math.round(46 * b); i++) FX.add(shard(GEO.cx, GEO.cy, b));
      kick(S.shake * 1.1 * b);
    }
    PBW.getAnimations().forEach(a => a.cancel());
    PBW.classList.add('on');
    const a = PBW.animate([
      { transform: 'scale(.25)', opacity: 0, filter: 'brightness(3)' },
      { transform: 'scale(1.14)', opacity: 1, filter: 'brightness(1.6)', offset: .55 },
      { transform: 'scale(.97)', opacity: 1, filter: 'brightness(1)', offset: .8 },
      { transform: 'scale(1)', opacity: 1, filter: 'brightness(1)' },
    ], { duration: 440, easing: 'cubic-bezier(.2,.9,.3,1)' });
    BOARD.style.setProperty('--fx-line', S.lineOpacity);
    FX.mode = 'idle'; setState('idle');
    const t = token; a.onfinish = () => { if(t === token) breathe(); };   // 떠난 뒤(stop)에는 숨쉬기를 새로 걸지 않는다
  }
  function breathe(){
    PBW.getAnimations().forEach(a => a.cancel());
    if(!(S.pbPulse > 0) || reduced()) return;
    PBW.animate([{ transform: 'scale(1)', filter: 'brightness(1)' }, { transform: `scale(${1 + .035 * S.pbPulse})`, filter: `brightness(${1 + .14 * S.pbPulse})` }],
      { duration: 1500, direction: 'alternate', iterations: Infinity, easing: 'ease-in-out' });
  }
  function pbPress(){ addFlash(GEO.cx, GEO.cy, Math.max(GEO.pbw, GEO.pbh) * .8, .9, .18, true); kick(S.shake * .5); for(let i = 0; i < 24; i++) FX.add(shard(GEO.cx, GEO.cy, .6)); }
  function kick(a){ if(!reduced() && a > FX.shake) FX.shake = a; }

  /* ═══ 캔버스 효과 ═══ */
  const TEX = { blue: null, red: null }, TEXP = { blue: null, red: null }, BUF = { blue: document.createElement('canvas'), red: document.createElement('canvas') };
  /* 빛줄기 띠 — 그림에서 줄기가 있는 가로 띠(위아래 6px 여유 포함 · 그림은 그대로 · 잘라 그릴 뿐).
     v235 는 충전 첫 프레임에 그림 전체(2000×667)를 읽어 띠를 찾았다 — 첫 판에서만 그 한 프레임이 95~147ms 멈췄다(실제 GPU 추적: 픽셀 읽기 + 디코드 + GC · 27차 "플레이볼 등장씬에 슬로우").
     v236: 띠를 미리 적어 두고(같은 셈 — 그림 크기가 다르면 예전처럼 읽어서 찾는다 · verify_v236 이 이 값과 실제 그림을 읽은 값이 같은지 본다),
     자르기는 createImageBitmap(디코드 · 자르기를 주 스레드 밖에서) — 로비 미리 받기(warm)와 깃발이 덮은 동안(preload)에 끝내 둔다. */
  const FO_STREAM_BAND = { blue: { w: 2000, h: 667, y0: 219, y1: 430 }, red: { w: 2000, h: 667, y0: 229, y1: 432 } };
  function scanBand(im){
    const w = im.naturalWidth, h = im.naturalHeight, c = document.createElement('canvas'); c.width = w; c.height = h;
    const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0);
    let y0 = h, y1 = 0;
    try{ const d = x.getImageData(0, 0, w, h).data; for(let y = 0; y < h; y++){ let s = 0; for(let i = 0; i < w; i += 8) s += d[(y * w + i) * 4 + 3]; if(s > w / 8 * 6){ y0 = Math.min(y0, y); y1 = Math.max(y1, y); } } }
    catch(e){ y0 = h * .3; y1 = h * .7; }   // 다른 출처 그림(픽셀을 못 읽음) — 가운데 띠로
    if(y1 <= y0){ y0 = h * .3; y1 = h * .7; }
    return [Math.max(0, Math.round(y0 - 6)), Math.min(h, Math.round(y1 + 6))];
  }
  function bandOf(side, im){ const b = FO_STREAM_BAND[side]; return (b && b.w === im.naturalWidth && b.h === im.naturalHeight) ? [b.y0, b.y1] : scanBand(im); }
  function cropTex(im, side){
    const [y0, y1] = bandOf(side, im), w = im.naturalWidth, hh = Math.max(8, y1 - y0);
    const viaCanvas = () => { const o = document.createElement('canvas'); o.width = w; o.height = hh; o.getContext('2d').drawImage(im, 0, y0, w, hh, 0, 0, w, hh); return o; };
    return (typeof createImageBitmap === 'function') ? createImageBitmap(im, 0, y0, w, hh).catch(viaCanvas) : Promise.resolve().then(viaCanvas);
  }
  /* 빛줄기 한 쪽 준비(받기 → 띠 자르기) — 프레임 안에서는 기다리지 않는다(준비 전이면 그 프레임은 빛줄기 없이) */
  function prepTex(side){
    if(TEXP[side]) return TEXP[side];
    const t = TEX[side]; if(t && t !== 'fail' && t !== 'loading') return Promise.resolve();
    TEX[side] = 'loading';
    return (TEXP[side] = loadImg(FO_STREAM[side]).then(im => im ? cropTex(im, side) : null).catch(() => null)
      .then(r => { TEX[side] = r || 'fail'; TEXP[side] = null; }));
  }
  const prepStreams = () => Promise.all(['blue', 'red'].map(prepTex));
  function texOf(side){ if(!TEX[side]) prepTex(side); const t = TEX[side]; return (t === 'loading' || t === 'fail') ? null : t; }
  const COL = { blue: ['#ffffff', '#c8f6ff', '#7ae4ff', '#3fa9ff'], red: ['#ffffff', '#ffd2c6', '#ff837c', '#ff4a3a'] };
  const LAYERS = [{ s: 1, v: 1, a: 1, o: 0 }, { s: .68, v: 1.5, a: .75, o: 3.2 }, { s: 1.3, v: .66, a: .5, o: -3.4 }, { s: .52, v: 2, a: .6, o: 6 }];
  const FX = { items: [], parts: [], motes: [], mode: 'off', t: 0, last: 0, shake: 0, chargeT: 0, chargeDur: .5, warm: 0,
    clear(){ this.items.length = 0; this.parts.length = 0; this.motes.length = 0; this.chargeT = 0; }, add(it){ if(it) this.items.push(it); } };
  function axis(side){ const a = GEO.ang + (side === 'blue' ? Math.PI : 0); return { a, ux: Math.cos(a), uy: Math.sin(a), nx: -Math.sin(a), ny: Math.cos(a) }; }
  function spanOf(ax){
    const tx = ax.ux > 0 ? (GEO.W - GEO.cx) / ax.ux : ax.ux < 0 ? -GEO.cx / ax.ux : 1e9, ty = ax.uy > 0 ? (GEO.H - GEO.cy) / ax.uy : ax.uy < 0 ? -GEO.cy / ax.uy : 1e9;
    return Math.min(tx, ty) + 24;
  }
  function gapOf(ax){ const on = PBW && PBW.classList.contains('on'), w = on ? GEO.pbw : GEO.vsw, h = on ? GEO.pbh : GEO.vsh;
    return Math.min(w / 2 / Math.max(1e-3, Math.abs(ax.ux)), h / 2 / Math.max(1e-3, Math.abs(ax.uy))) * .82; }
  function drawStream(cx, side, reach){
    const tex = texOf(side); if(!tex) return;
    const ax = axis(side), span = spanOf(ax), gap = gapOf(ax), len = Math.max(10, span - gap);
    const th = 30 * GEO.unit * S.streamThick, hh = Math.ceil(th * 2.2), buf = BUF[side];
    if(buf.width !== Math.ceil(len) || buf.height !== hh){ buf.width = Math.ceil(len); buf.height = hh; }
    const b = buf.getContext('2d'); b.clearRect(0, 0, buf.width, buf.height); b.globalCompositeOperation = 'lighter';
    if(S.streamCore > 0){
      const vg = b.createLinearGradient(0, hh / 2 - th * .55, 0, hh / 2 + th * .55), c = side === 'blue' ? '90,190,255' : '255,96,80', k = S.streamCore * (.8 + .2 * Math.sin(FX.t * 2.1 + (side === 'blue' ? 0 : 1.7)));
      vg.addColorStop(0, `rgba(${c},0)`); vg.addColorStop(.35, `rgba(${c},${(.35 * k).toFixed(3)})`); vg.addColorStop(.5, `rgba(255,255,255,${(.55 * k).toFixed(3)})`); vg.addColorStop(.65, `rgba(${c},${(.35 * k).toFixed(3)})`); vg.addColorStop(1, `rgba(${c},0)`);
      b.globalAlpha = 1; b.fillStyle = vg; b.fillRect(0, hh / 2 - th * .55, len, th * 1.1);
    }
    const n = clamp(Math.round(S.streamLayers), 1, 4);
    for(let i = 0; i < n; i++){
      const L = LAYERS[i], t2 = th * L.s, tw = t2 * tex.width / tex.height, v = 260 * GEO.unit * S.streamSpeed * L.v;
      const off = ((FX.t * v) % tw + tw) % tw, yy = hh / 2 + (L.o + Math.sin(FX.t * 1.7 + i * 1.9) * 1.6) * GEO.unit - t2 / 2;
      b.globalAlpha = L.a; for(let x = -off; x < len; x += tw) b.drawImage(tex, x, yy, tw, t2);
    }
    b.globalCompositeOperation = 'destination-in'; b.globalAlpha = 1;
    const g = b.createLinearGradient(0, 0, len, 0), cut = clamp(1 - reach, 0, 1);
    if(cut <= 0){ g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(.05, 'rgba(0,0,0,1)'); g.addColorStop(.88, 'rgba(0,0,0,1)'); g.addColorStop(1, 'rgba(0,0,0,.35)'); }
    else { g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(clamp(cut - .02, 0, 1), 'rgba(0,0,0,0)'); g.addColorStop(clamp(cut + .06, 0, 1), 'rgba(0,0,0,1)'); g.addColorStop(1, 'rgba(0,0,0,.35)'); }
    b.fillStyle = g; b.fillRect(0, 0, len, hh);
    cx.save(); cx.translate(GEO.cx, GEO.cy); cx.rotate(ax.a); cx.translate(gap, 2.5 * GEO.unit);
    cx.globalCompositeOperation = 'lighter'; cx.globalAlpha = S.streamAlpha; cx.drawImage(buf, 0, -hh / 2);
    if(cut > 0 && cut < 1){ const hx = len * cut, rg = cx.createRadialGradient(hx, 0, 0, hx, 0, th * 1.4);
      rg.addColorStop(0, 'rgba(255,255,255,.95)'); rg.addColorStop(.35, side === 'blue' ? 'rgba(122,228,255,.6)' : 'rgba(255,131,124,.6)'); rg.addColorStop(1, 'rgba(0,0,0,0)');
      cx.fillStyle = rg; cx.fillRect(hx - th * 1.5, -th * 1.5, th * 3, th * 3); }
    cx.restore();
  }
  function drawGlow(cx, k){
    if(!(S.glow > 0) || k <= 0) return;
    const R = Math.max(GEO.pbw, GEO.pbh) * .62 * (1 + (FX.mode === 'still' ? 0 : .07 * Math.sin(FX.t * 2.3))), a = GEO.ang;
    for(const side of ['blue', 'red']){
      cx.save(); cx.beginPath();
      const big = Math.max(GEO.W, GEO.H) * 2, sgn = side === 'blue' ? -1 : 1;
      const p = (s, t) => [GEO.cx + Math.cos(a) * s - Math.sin(a) * t, GEO.cy + Math.sin(a) * s + Math.cos(a) * t];
      const q = [p(-big, 0), p(big, 0), p(big, sgn * big), p(-big, sgn * big)];
      cx.moveTo(...q[0]); for(let i = 1; i < 4; i++) cx.lineTo(...q[i]); cx.closePath(); cx.clip();
      const g = cx.createRadialGradient(GEO.cx, GEO.cy, R * .1, GEO.cx, GEO.cy, R), c = side === 'blue' ? '70,160,255' : '255,80,64';
      g.addColorStop(0, `rgba(${c},${(.62 * S.glow * k).toFixed(3)})`); g.addColorStop(.55, `rgba(${c},${(.22 * S.glow * k).toFixed(3)})`); g.addColorStop(1, `rgba(${c},0)`);
      cx.globalCompositeOperation = 'lighter'; cx.fillStyle = g; cx.fillRect(GEO.cx - R, GEO.cy - R, R * 2, R * 2); cx.restore();
    }
  }
  function newPart(side, anywhere){ const ax = axis(side), span = spanOf(ax), gap = gapOf(ax);
    return { side, s: anywhere ? rnd(gap, span) : span * rnd(.85, 1.02), v: rnd(170, 420) * GEO.unit, lat: (2.5 + rnd(-1, 1) * 9) * GEO.unit, w: rnd(1, 2.6), c: COL[side][Math.floor(fxRand() * 4)], life: 0, ph: rnd(0, 6.28) }; }
  function updParts(dt, k){
    const want = Math.round(S.particles * k);
    while(FX.parts.length < want) FX.parts.push(newPart(FX.parts.length % 2 ? 'red' : 'blue', true));
    if(FX.parts.length > want) FX.parts.length = want;
    const fast = FX.mode === 'charge' ? 1.9 : 1;
    for(const p of FX.parts){ p.s -= p.v * S.streamSpeed * fast * dt; p.life += dt; const ax = axis(p.side), gap = gapOf(ax);
      if(p.s < gap){ if(fxRand() < .35) FX.add(spark(GEO.cx + ax.ux * gap + ax.nx * p.lat, GEO.cy + ax.uy * gap + ax.ny * p.lat, p.side)); Object.assign(p, newPart(p.side, false)); } }
  }
  function drawParts(cx){ cx.save(); cx.globalCompositeOperation = 'lighter';
    for(const p of FX.parts){ const ax = axis(p.side), wob = Math.sin(FX.t * 3 + p.ph) * 1.4 * GEO.unit, x = GEO.cx + ax.ux * p.s + ax.nx * (p.lat + wob), y = GEO.cy + ax.uy * p.s + ax.ny * (p.lat + wob);
      const sz = Math.max(1, p.w * S.particleSize * GEO.unit * 1.1); cx.globalAlpha = clamp(p.life * 4, 0, 1) * (.55 + .45 * Math.sin(FX.t * 9 + p.ph * 3)); cx.fillStyle = p.c;
      cx.fillRect(Math.round(x - sz), Math.round(y - sz / 2), Math.round(sz * 2), Math.round(sz)); }
    cx.restore(); }
  function newMote(anywhere){ const R = Math.max(GEO.pbw, GEO.pbh) * .7, a = rnd(0, 6.28), r = R * Math.sqrt(fxRand());
    return { x: GEO.cx + Math.cos(a) * r, y: GEO.cy + Math.sin(a) * r * .6, v: rnd(8, 26) * GEO.unit, life: anywhere ? rnd(0, 2) : 0, max: rnd(1.2, 2.6), ph: rnd(0, 6.28),
      c: ['#fff0b8', '#ffffff', '#e2bd62', '#c8f6ff', '#ffd2c6'][Math.floor(fxRand() * 5)], s: rnd(1, 2.2) }; }
  function updMotes(dt){ const want = Math.round(S.particles * .3); while(FX.motes.length < want) FX.motes.push(newMote(true)); if(FX.motes.length > want) FX.motes.length = want;
    for(const m of FX.motes){ m.y -= m.v * dt; m.x += Math.sin(FX.t * 1.3 + m.ph) * 6 * GEO.unit * dt; m.life += dt; if(m.life > m.max) Object.assign(m, newMote(false)); } }
  function drawMotes(cx){ cx.save(); cx.globalCompositeOperation = 'lighter';
    for(const m of FX.motes){ const k = Math.sin(Math.PI * m.life / m.max), sz = Math.max(1, m.s * S.particleSize * GEO.unit);
      cx.globalAlpha = clamp(k, 0, 1) * (.6 + .4 * Math.sin(FX.t * 7 + m.ph)); cx.fillStyle = m.c;
      cx.fillRect(Math.round(m.x - sz / 2), Math.round(m.y - sz * 1.5), Math.round(sz), Math.round(sz * 3)); cx.fillRect(Math.round(m.x - sz * 1.5), Math.round(m.y - sz / 2), Math.round(sz * 3), Math.round(sz)); }
    cx.restore(); }
  function drawnRect(e){
    const im = e.querySelector('img'), r = (im || e).getBoundingClientRect();
    if(!im || !im.naturalWidth) return r;
    const s = Math.min(r.width / im.naturalWidth, r.height / im.naturalHeight), w = im.naturalWidth * s, h = im.naturalHeight * s;
    return { left: r.left + (r.width - w) / 2, top: r.bottom - h, width: w, height: h };
  }
  /* 얼굴 보호 — 뒤 캔버스에서 모든 선수의 얼굴 상자를 지운다 */
  function faceGuard(cx){
    if(!S.faceGuard) return;
    const sr = STAGE.getBoundingClientRect();
    cx.save(); cx.globalCompositeOperation = 'destination-out';
    for(const [sel, u0, u1] of [['#fo-c1 .fo3-p', .28, .82], ['#fo-c2 .fo3-p', .18, .72]]){
      for(const e of document.querySelectorAll(sel)){
        const r = drawnRect(e); if(!r || r.width < 2) continue;   // 그린 원화 사각형(contain · 아래 가운데 — 칸과 비율이 다른 원화가 있다)
        const x0 = r.left - sr.left + r.width * u0, x1 = r.left - sr.left + r.width * u1, y0 = r.top - sr.top + r.height * .36, y1 = r.top - sr.top + r.height * .70;
        /* 상자 네 모서리까지 완전히 지우고(정규화 반경 .8 — 모서리는 √2 × .55 = .78) 바깥 1.0 까지 부드럽게 — 빛 구멍이 얼굴 상자를 다 덮는다 */
        cx.save(); cx.translate((x0 + x1) / 2, (y0 + y1) / 2); cx.scale((x1 - x0) / 2 / .55, (y1 - y0) / 2 / .55);
        const g = cx.createRadialGradient(0, 0, .8, 0, 0, 1); g.addColorStop(0, 'rgba(0,0,0,1)'); g.addColorStop(1, 'rgba(0,0,0,0)');
        cx.fillStyle = 'rgba(0,0,0,1)'; cx.beginPath(); cx.arc(0, 0, .8, 0, Math.PI * 2); cx.fill();
        cx.fillStyle = g; cx.beginPath(); cx.arc(0, 0, 1, 0, Math.PI * 2); cx.fill(); cx.restore();
      }
    }
    cx.restore();
  }
  /* 착지 섬광 — 살아 있는 섬광 밝기의 합을 한 번의 섬광(FO_FX.flash)으로 묶는다(26차 "착지섬광겹침 해결필요").
     big = 폭발 · 버튼 누름(따로 센다 — 한 번뿐인 큰 순간) */
  let FLASH_CAP = null;   // 검사용(verify_v235 음성 대조 — 묶음을 풀어 예전처럼 겹치게)
  function flashSum(){ let s = 0; for(const it of FX.items) if(it.fl) s += it.cur(); return s; }
  function addFlash(x, y, r, a, life, big){
    if(!big){ const room = (FLASH_CAP != null ? FLASH_CAP : S.flash) - flashSum(); if(room <= .02) return; a = Math.min(a, room); }
    let t = 0;
    FX.add({ fl: !big, cur(){ return a * Math.max(0, 1 - t / life); }, u(dt){ t += dt; return t < life; }, d(cx){
      const k = 1 - t / life, g = cx.createRadialGradient(x, y, 0, x, y, r * (1 + .4 * (1 - k)));
      g.addColorStop(0, `rgba(255,255,255,${(a * k).toFixed(3)})`); g.addColorStop(.4, `rgba(255,248,214,${(a * k * .55).toFixed(3)})`); g.addColorStop(1, 'rgba(255,255,255,0)');
      cx.globalCompositeOperation = 'lighter'; cx.fillStyle = g; cx.fillRect(x - r * 1.5, y - r * 1.5, r * 3, r * 3); } });
  }
  function screenFlash(a, life){ let t = 0; return { u(dt){ t += dt; return t < life; }, d(cx){ cx.globalCompositeOperation = 'lighter'; cx.fillStyle = `rgba(255,255,255,${(a * (1 - t / life)).toFixed(3)})`; cx.fillRect(0, 0, GEO.W, GEO.H); } }; }
  function dust(x, y, w){ let t = 0; const life = rnd(.35, .6), s = rnd(2, 4.5) * GEO.unit, c = ['#f6ead0', '#d8cdb4', '#ffffff', '#b9c4d6'][Math.floor(fxRand() * 4)];
    let px = x, py = y, ux = rnd(-1, 1) * w * 1.6, uy = -rnd(.3, 1.1) * w * 1.1;
    return { u(dt){ t += dt; px += ux * dt; py += uy * dt; uy += w * 3.2 * dt; ux *= Math.pow(.2, dt); return t < life; },
      d(cx){ cx.globalCompositeOperation = 'source-over'; cx.globalAlpha = .85 * (1 - t / life); cx.fillStyle = c; const z = Math.round(s); cx.fillRect(Math.round(px - z / 2), Math.round(py - z / 2), z, z); cx.globalAlpha = 1; } }; }
  function ring(x, y, r0, r1, life, lw, split){ let t = 0; return { u(dt){ t += dt; return t < life; }, d(cx){
    const k = t / life, e = 1 - Math.pow(1 - k, 3), r = r0 + (r1 - r0) * e, a = 1 - k;
    cx.globalCompositeOperation = 'lighter'; cx.lineWidth = Math.max(1, lw * (1 - k * .7));
    if(split){ const g = GEO.ang;
      cx.strokeStyle = `rgba(110,200,255,${a.toFixed(3)})`; cx.beginPath(); cx.arc(x, y, r, g + Math.PI, g + Math.PI * 2, false); cx.stroke();
      cx.strokeStyle = `rgba(255,110,96,${a.toFixed(3)})`; cx.beginPath(); cx.arc(x, y, r, g, g + Math.PI, false); cx.stroke(); }
    else { cx.strokeStyle = `rgba(255,246,207,${a.toFixed(3)})`; cx.beginPath(); cx.arc(x, y, r, 0, Math.PI * 2); cx.stroke(); } } }; }
  function sweep(k){ let t = 0; const life = .3; return { u(dt){ t += dt; return t < life; }, d(cx){
    const p = clamp(t / .14, 0, 1), fade = t < .14 ? 1 : 1 - (t - .14) / (life - .14);
    for(const side of ['blue', 'red']){ const ax = axis(side), span = spanOf(ax), h = span * (1 - p);
      const x0 = GEO.cx + ax.ux * span, y0 = GEO.cy + ax.uy * span, x1 = GEO.cx + ax.ux * h, y1 = GEO.cy + ax.uy * h;
      cx.globalCompositeOperation = 'lighter';
      cx.strokeStyle = side === 'blue' ? `rgba(122,228,255,${(.7 * fade * k).toFixed(3)})` : `rgba(255,131,124,${(.7 * fade * k).toFixed(3)})`; cx.lineWidth = 9 * GEO.unit;
      cx.beginPath(); cx.moveTo(x0, y0); cx.lineTo(x1, y1); cx.stroke();
      cx.strokeStyle = `rgba(255,255,255,${(.9 * fade * k).toFixed(3)})`; cx.lineWidth = 2.5 * GEO.unit; cx.beginPath(); cx.moveTo(x0, y0); cx.lineTo(x1, y1); cx.stroke(); } } }; }
  function rays(x, y, b){ let t = 0; const life = .55, n = 12, rot = rnd(0, 6.28); return { u(dt){ t += dt; return t < life; }, d(cx){
    const k = t / life, R = Math.max(GEO.W, GEO.H) * .6 * (.4 + .6 * k), a = (1 - k) * .55 * b;
    cx.save(); cx.translate(x, y); cx.rotate(rot + k * .5); cx.globalCompositeOperation = 'lighter';
    for(let i = 0; i < n; i++){ cx.rotate(Math.PI * 2 / n); const g = cx.createLinearGradient(0, 0, R, 0);
      g.addColorStop(0, `rgba(255,250,225,${a.toFixed(3)})`); g.addColorStop(1, 'rgba(255,250,225,0)'); cx.fillStyle = g;
      cx.beginPath(); cx.moveTo(0, 0); cx.lineTo(R, -R * .035); cx.lineTo(R, R * .035); cx.closePath(); cx.fill(); }
    cx.restore(); } }; }
  function shard(x, y, b){ let t = 0; const life = rnd(.4, .85), a = rnd(0, 6.28), v = rnd(260, 720) * GEO.unit * (.5 + .5 * b), s = rnd(2, 5) * GEO.unit;
    const c = ['#ffffff', '#fff0b8', '#7ae4ff', '#ff837c', '#e2bd62'][Math.floor(fxRand() * 5)]; let px = x, py = y, vx = Math.cos(a) * v, vy = Math.sin(a) * v;
    return { u(dt){ t += dt; px += vx * dt; py += vy * dt; vx *= Math.pow(.15, dt); vy = vy * Math.pow(.15, dt) + 120 * GEO.unit * dt; return t < life; },
      d(cx){ cx.globalCompositeOperation = 'lighter'; cx.globalAlpha = 1 - t / life; cx.fillStyle = c; const z = Math.round(s); cx.fillRect(Math.round(px), Math.round(py), z, z); cx.globalAlpha = 1; } }; }
  function spark(x, y, side){ let t = 0; const life = .22; return { u(dt){ t += dt; return t < life; }, d(cx){ const k = 1 - t / life, r = (2 + 6 * (1 - k)) * GEO.unit, w = Math.max(1, Math.round(1.2 * GEO.unit));
    cx.globalCompositeOperation = 'lighter'; cx.globalAlpha = k; cx.fillStyle = side === 'blue' ? '#c8f6ff' : '#ffd2c6';
    cx.fillRect(Math.round(x - r), Math.round(y - .6 * GEO.unit), Math.round(r * 2), w); cx.fillRect(Math.round(x - .6 * GEO.unit), Math.round(y - r), w, Math.round(r * 2)); cx.globalAlpha = 1; } }; }
  function speedLines(e, delay, travel, dx, dy){
    let t = -delay; const n = 5, m = Math.hypot(dx, dy) || 1, ux = dx / m, uy = dy / m, off = [...Array(n)].map(() => rnd(-.42, .42));
    return { u(dt){ t += dt; return t < travel + .06; }, d(cx){ if(t < 0) return; const sr = STAGE.getBoundingClientRect(), r = e.getBoundingClientRect();
      const x = r.left - sr.left + r.width / 2, y = r.top - sr.top + r.height / 2, len = r.height * 1.1, a = t > travel ? 1 - (t - travel) / .06 : 1;
      cx.globalCompositeOperation = 'lighter'; cx.strokeStyle = `rgba(255,255,255,${(.55 * a).toFixed(3)})`; cx.lineWidth = Math.max(1, 2 * GEO.unit);
      for(let i = 0; i < n; i++){ const ox = -uy * off[i] * r.width, oy = ux * off[i] * r.width;
        cx.beginPath(); cx.moveTo(x + ox + ux * r.height * .2, y + oy + uy * r.height * .2); cx.lineTo(x + ox + ux * (len + r.height * .2), y + oy + uy * (len + r.height * .2)); cx.stroke(); } } };
  }

  /* ── GPU 미리 쓰기(v236) — 깃발이 덮은 동안(pre) 두 프레임, 모으기 · 폭발에서 처음 쓰던 그리기를 한 번씩 실제 캔버스에 돌린다:
     빛줄기 텍스처 올리기 · 띠 버퍼(BUF) 만들기 · 'lighter' · 'destination-in/out' 합성 · 선형/원형 그라데이션 · 호 · 선.
     실측(실제 GPU · 새 프로필): 빛줄기 띠를 미리 자른 뒤에도 첫 판에서만 모으기 첫 프레임이 58~66ms(스크립트 없음 — GPU 첫 사용)였다.
     그동안 두 캔버스의 불투명도는 .001(8비트 합성에서 0 — 보이지 않는다 · 깃발 아래) — 그다음 프레임이 비우고 되돌린다. 효과 목록 · 섬광 합에는 넣지 않는다. */
  function warmGPU(){ if(!cvB || reduced()) return; FX.warm = 2; cvB.style.opacity = cvF.style.opacity = '.001'; }
  function unwarm(){ FX.warm = 0; if(cvB){ cvB.style.opacity = ''; cvF.style.opacity = ''; } }
  function prerollDraw(){
    const m = FX.mode; FX.mode = 'charge';
    drawGlow(cxB, .6);
    for(const side of ['blue', 'red']){ drawStream(cxB, side, .5); drawStream(cxB, side, 1); }   // 머리 섬광(cut 0~1) · 다 뻗은 줄기 두 갈래
    const p = [newPart('blue', true), newPart('red', true)]; p.forEach(q => q.life = 1); const keep = FX.parts; FX.parts = p; drawParts(cxB); FX.parts = keep;
    const km = FX.motes; FX.motes = [newMote(true)]; drawMotes(cxB); FX.motes = km;
    faceGuard(cxB);
    const n0 = FX.items.length; addFlash(GEO.cx, GEO.cy, GEO.vsh, .5, .2, true);
    const its = FX.items.splice(n0).concat([screenFlash(.2, .2), ring(GEO.cx, GEO.cy, 4, 40, .4, 3, true), ring(GEO.cx, GEO.cy, 4, 40, .4, 3, false), rays(GEO.cx, GEO.cy, 1), sweep(1),
      shard(GEO.cx, GEO.cy, 1), spark(GEO.cx, GEO.cy, 'blue'), dust(GEO.cx, GEO.cy, 20)]);
    for(const it of its){ it.u(.03); cxF.save(); it.d(cxF); cxF.restore(); }
    FX.mode = m;
  }

  /* ── 매 프레임(대전 준비가 떠 있는 동안만) ── */
  function loop(start){ if(start){ if(running) return; running = true; FX.last = 0; requestAnimationFrame(frame); } }
  function frame(now){
    if(!running) return;
    if(!SCR || !(SCR.classList.contains('on') || SCR.classList.contains('leaving'))){ halt(); return; }
    requestAnimationFrame(frame);
    try{ frameBody(now); }catch(e){ running = false; try{ console.error('[faceoff-fx]', e); }catch(_){} }   // 연출이 깨져도 화면 · PLAY BALL 은 남는다(그리기만 멈춤)
  }
  function frameBody(now){
    const dt = FX.last ? Math.min(.05, (now - FX.last) / 1000) : 0; FX.last = now; FX.t += dt;
    if(FX.shake > .3){ const a = FX.shake; STAGE.style.transform = `translate(${rnd(-a, a).toFixed(1)}px,${rnd(-a, a).toFixed(1)}px)`; FX.shake *= Math.pow(.02, dt); }
    else if(FX.shake){ FX.shake = 0; STAGE.style.transform = ''; }
    cxB.clearRect(0, 0, GEO.W, GEO.H);
    let reach = 0, k = 0;
    if(FX.mode === 'charge'){ FX.chargeT += dt; reach = clamp(FX.chargeT / FX.chargeDur, 0, 1); k = reach; }
    else if(FX.mode === 'idle'){ reach = 1; k = 1; }
    else if(FX.mode === 'still'){ drawGlow(cxB, 1); faceGuard(cxB); }
    if(k > 0){
      drawGlow(cxB, FX.mode === 'idle' ? 1 : reach * .6);
      if(S.streams){ drawStream(cxB, 'blue', reach); drawStream(cxB, 'red', reach); }
      updParts(dt, k); drawParts(cxB);
      if(FX.mode === 'idle'){ updMotes(dt); drawMotes(cxB); }
      faceGuard(cxB);
    }
    cxF.clearRect(0, 0, GEO.W, GEO.H);
    FX.items = FX.items.filter(it => it.u(dt));
    for(const it of FX.items){ cxF.save(); it.d(cxF); cxF.restore(); }
    if(FX.warm > 0){ FX.warm--; if(state === 'pre') prerollDraw(); }                 // GPU 미리 쓰기(덮인 동안 · 보이지 않게)
    else if(cvB.style.opacity) unwarm();                                             // 다 그린 다음 프레임 — 위에서 비웠다
  }
  window.addEventListener('resize', () => { if(SCR && SCR.classList.contains('on') && state !== 'off') measure(); });

  return {
    prepare, play, finish, stop, preload, warm,
    get state(){ return state; },
    get geo(){ return Object.assign({}, GEO); },
    _flashSum: flashSum,   // 검사용(착지 섬광 합 상한)
    _flashCap(v){ FLASH_CAP = v; },
    _halt: () => halt(),   // 검사용(verify_v235 음성 대조 — 떠날 때 곧바로 비우던 예전 동작)
    _flashTest(x, y, r, n){ for(let i = 0; i < n; i++) addFlash(x, y, r, S.flash, .14); },   // 검사용 — 같은 자리 착지 섬광 n 개(묶음이 겹침을 막는지 픽셀로)
    get _running(){ return running; },
    _tex: () => ({ blue: TEX.blue && TEX.blue.width ? [TEX.blue.width, TEX.blue.height, TEX.blue.constructor.name] : TEX.blue, red: TEX.red && TEX.red.width ? [TEX.red.width, TEX.red.height, TEX.red.constructor.name] : TEX.red }),   // 검사용(verify_v236 — 충전 전에 준비됐는지)
    get _warm(){ return { left: FX.warm, opacity: cvB ? cvB.style.opacity : null }; },   // 검사용(verify_v236 — GPU 미리 쓰기)
    _band: { table: FO_STREAM_BAND, scan: im => scanBand(im), crop: (im, side) => cropTex(im, side) },   // 검사용(verify_v236 — 적어 둔 띠 = 실제 그림을 읽은 띠)
  };
})();
/* 로비에 들어올 때(02-state.js goScreen) — 깃발 다섯 벌 · 대전 준비 그림을 미리(누르는 순간 받기 시작하지 않게) */
function faceoffWarm(){ try{ return FaceoffFX.warm(); }catch(e){ return Promise.resolve(); } }   // v237: 끝나는 약속을 돌려준다(C9Load.lobbyIdle 이 그 뒤에 구장 · 메뉴를 받는다)
