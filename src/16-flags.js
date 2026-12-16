// ════════════════════════════════ v234 — 깃발 장면 전환(게임 시작 → 덮기 → 광고 → 걷히며 대전 준비) ════════════════════════════════
/* [v234 · 25차 · 2026-10-21] (첨부 callup-nine-flag-motion-11.zip) "첨부파일은 게임시작을 눌렀을 때 요소들이 화면을 뒤덮거나 전환하는 효과를 내며 장면전환을 하고
      광고가 나온 뒤 해당 요소들이 해제되거나 퇴장하며 선수단 대치 화면이 나오도록 하는 계획의 구성요소. 깃발이 현재는 캡쳐처럼 PC 모바일에서 깃발의 문구가 잘려 인지가 안 됨.
      문구 혹은 엠블럼을 인지할 수 있는 수준으로 깃발 사이즈와 배율을 조정해볼 것. 단, 화면을 가득 채우고 빈 틈이 없는 건 항상 대전제임."
      + "광고 화면의 경우 첨부한 이미지처럼 좀 더 유려하도록 바꿔볼 것."
   · 흐름: 로비 '게임 시작' → startMatching → FlagWipe.runMatch — 청 · 적 깃발이 양쪽에서 들어와 화면을 덮고(1.4초) → 광고 카드('플레이볼 전, 잠시 타임!' · 300×250 자리 ·
     '입장하기' — 3초 상대 찾기 뒤 눌러 들어가거나 2초 뒤 저절로) → 덮인 채 대전 준비 화면(showFaceoff) → 깃발이 걷히며(1.35초) 선수단 입장. 자동 검사(로비 → 대전 준비 ≤ 7초)도 그대로 지나간다.
   · 깃발: 팩의 2D 메시 펄럭임(WebGL)을 그대로 쓰되 배치를 다시 풀었다. 데모는 깃발을 화면 대각선 × 1.1 로 키워 문구가 화면 모서리 밖에 있었다.
     여기서는 두 깃발을 이음선(사선)으로 잘라 제 반쪽에만 그리고, 화면마다 깃발 크기 · 자리를 풀어(flagSolveLayout) 문구 상자(CALLUP · NINE)가 가장 많이 보이게 한다 —
     굳은 조건은 '제 반쪽을 펄럭임 여유까지 빈틈없이 덮는다'(두 깃발 크기 비 ≤ 1.2). 각도는 모드마다 고정(폰 −30° · 세로 PC −24° · 가로 PC −30°).
     실측(scratch flag_solve6 · 설치 전): 문구 상자 보이는 몫 폰 0.85~0.92 · 세로 PC 0.97 · 가로 PC 0.87~0.93(상자는 글자 테두리까지 넉넉히 — 글자는 다 읽힌다).
   · 그림: 깃발 폴더(flags)의 design-N-blue · red(팩의 PNG 를 무손실 WebP 로 — 픽셀 그대로) 다섯 벌 — 경기마다 무작위(직전과 다른 것). 주석에는 에셋 경로를 쓰지 않는다(merge.py 가 인라인하려 든다).
   · 줄인 동작: 움직임 없이 덮인 화면 → 광고 → 바로 대전 준비. WebGL 이 없으면 2D 캔버스(펄럭임 없이).
   검출기 verify/verify_v234.py. */
const FLAG_DESIGNS = [
  ['assets/flags/design-0-blue.webp', 'assets/flags/design-0-red.webp'],
  ['assets/flags/design-1-blue.webp', 'assets/flags/design-1-red.webp'],
  ['assets/flags/design-2-blue.webp', 'assets/flags/design-2-red.webp'],
  ['assets/flags/design-3-blue.webp', 'assets/flags/design-3-red.webp'],
  ['assets/flags/design-4-blue.webp', 'assets/flags/design-4-red.webp'],
];
const FLAG_ASPECT = 1.5;                                                   // 그림 1536 × 1024
const FLAG_TEXT = { blue: [.16, .35, .85, .64], red: [.23, .35, .77, .64] };  // 다섯 디자인을 덮는 문구 상자(그림 u0 v0 u1 v1)
const FLAG_ANGLE = { phone: -30, pcp: -24, pcw: -30 };                       // 이음선 = 깃발 각(도 · 화면 y 아래)
const FLAG_T = { enter: 1.4, exit: 1.35, adCount: 3, adGrace: 3.5 };         // 초 · v235: 자동 입장 2 → 3.5초(26차 시안에서 사용자가 보낸 값)
const FLAG_HOLD_STRENGTH = .014;                                             // 맞물림 대기 펄럭임(팩 값)

function flagMode(W, H){ return (W >= 600 && W / H >= 1) ? 'pcw' : (W >= 600 && W / H >= .8) ? 'pcp' : 'phone'; }

/* ── 배치 풀이(브라우저에서 화면마다) — scratch flag_solve6.py 와 같은 셈 ──
   좌표: 화면 가운데 원점 · t = 깃발 긴 축(cosφ, sinφ) · n = 법선(−sinφ, cosφ). 블루 = n ≤ s 쪽 · 레드 = n ≥ s 쪽(θ = φ).
   깃발마다: 제 반쪽 다각형을 (t, n) 에 놓고 덮는 가장 작은 크기(펄럭임 여유 fm = .016fh + .006fw + 2)부터 · 두 크기 비 ≤ 1.2 · 공통 배율 g 를 키워 가며
   덮을 수 있는 중심 범위 안 격자에서 문구 상자의 '화면 안 ∩ 제 반쪽(이음선에서 gap 떨어짐)' 몫이 가장 큰 자리. 이음선 s 도 격자. 점수 = min(두 몫), 같으면 작은 g. */
function _flagClip(poly, a, b, c){
  const out = [], n = poly.length;
  for(let i = 0; i < n; i++){
    const p = poly[i], q = poly[(i + 1) % n], fp = a * p[0] + b * p[1] - c, fq = a * q[0] + b * q[1] - c;
    if(fp <= 0) out.push(p);
    if((fp < 0 && fq > 0) || (fq < 0 && fp > 0)){ const k = fp / (fp - fq); out.push([p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k]); }
  }
  return out;
}
function _flagArea(P){ if(P.length < 3) return 0; let s = 0; for(let i = 0; i < P.length; i++){ const p = P[i], q = P[(i + 1) % P.length]; s += p[0] * q[1] - q[0] * p[1]; } return Math.abs(s) / 2; }
function flagSolveLayout(W, H){
  const mode = flagMode(W, H), ang = FLAG_ANGLE[mode] * Math.PI / 180;
  const t = [Math.cos(ang), Math.sin(ang)], n = [-Math.sin(ang), Math.cos(ang)];
  const rect = [[-W / 2, -H / 2], [W / 2, -H / 2], [W / 2, H / 2], [-W / 2, H / 2]];
  const tn = p => [p[0] * t[0] + p[1] * t[1], p[0] * n[0] + p[1] * n[1]];
  const N = rect.map(p => tn(p)[1]), Nmin = Math.min(...N), Nmax = Math.max(...N);
  const gap = .012 * Math.hypot(W, H), tm = .012 * Math.min(W, H);
  const fmOf = (fw) => .016 * (fw / FLAG_ASPECT) + .006 * fw + 2;
  const vis = (tc, nc, fw, box, clip) => {
    const fh = fw / FLAG_ASPECT, P = [[box[0], box[1]], [box[2], box[1]], [box[2], box[3]], [box[0], box[3]]].map(([u, v]) => {
      const a = tc + (u - .5) * fw, b = nc + (v - .5) * fh; return [a * t[0] + b * n[0], a * t[1] + b * n[1]]; });
    const A = _flagArea(P); let Q = P;
    for(const [a, b, c] of [[-1, 0, W / 2 - tm], [1, 0, W / 2 - tm], [0, -1, H / 2 - tm], [0, 1, H / 2 - tm], clip]){ Q = _flagClip(Q, a, b, c); if(Q.length < 3) return 0; }
    return _flagArea(Q) / A;
  };
  const NS = 21, NG = 7, NP = 9;
  let best = null;
  for(let si = 0; si < NS; si++){
    const s = Nmin + (Nmax - Nmin) * (.25 + .5 * si / (NS - 1));
    const halves = { blue: _flagClip(rect, n[0], n[1], s + 3).map(tn), red: _flagClip(rect, -n[0], -n[1], -(s - 3)).map(tn) };
    const mins = {};
    for(const side of ['blue', 'red']){
      const V = halves[side]; const te = Math.max(...V.map(v => v[0])) - Math.min(...V.map(v => v[0])), ne = Math.max(...V.map(v => v[1])) - Math.min(...V.map(v => v[1]));
      let fw = Math.max(te, ne * FLAG_ASPECT) * 1.02 + 8;
      for(let k = 0; k < 3; k++){ const fm = fmOf(fw); fw = Math.max(fw, te + 2 * fm, (ne + 2 * fm) * FLAG_ASPECT); }
      mins[side] = fw;
    }
    const base = Math.max(mins.blue, mins.red) / 1.2;
    for(let gi = 0; gi < NG; gi++){
      const g = 1 + .04 * gi, res = {};
      let ok = true;
      for(const side of ['blue', 'red']){
        const V = halves[side], fw = Math.max(mins[side], base) * g, fh = fw / FLAG_ASPECT, fm = fmOf(fw);
        const tl = Math.max(...V.map(v => v[0])) - fw / 2 + fm, th = Math.min(...V.map(v => v[0])) + fw / 2 - fm;
        const nl = Math.max(...V.map(v => v[1])) - fh / 2 + fm, nh = Math.min(...V.map(v => v[1])) + fh / 2 - fm;
        if(tl > th || nl > nh){ ok = false; break; }
        const clip = side === 'blue' ? [n[0], n[1], s - gap] : [-n[0], -n[1], -(s + gap)];
        let b = null;
        for(let i = 0; i < NP; i++) for(let j = 0; j < NP; j++){
          const tc = tl + (th - tl) * j / (NP - 1), nc = nl + (nh - nl) * i / (NP - 1), f = vis(tc, nc, fw, FLAG_TEXT[side], clip);
          if(!b || f > b.vis + 1e-9) b = { vis: f, fw, t: tc, n: nc };
        }
        res[side] = b;
      }
      if(!ok) continue;
      const sc = Math.min(res.blue.vis, res.red.vis);
      if(!best || sc > best.score + 1e-6) best = { score: sc, mode, angle: FLAG_ANGLE[mode], s, W, H, blue: res.blue, red: res.red, gap };
    }
  }
  return best;
}

/* ── 그리기(WebGL 메시 — 팩의 셰이더 + 이음선 자르기) ── */
const _FLAG_VS = `attribute vec2 a;uniform vec2 viewport;uniform vec2 size;uniform vec2 center;uniform float angle;uniform float time;uniform float strength;uniform float phase;uniform float leading;
varying vec2 uv;varying float light;
void main(){uv=vec2(a.x,1.-a.y);float u=a.x,v=a.y;float distance=leading>0.?1.-u:u;float freeEdge=pow(distance,1.15);
float wave=sin(u*12.-time*7.+phase+v*2.);float wave2=sin(u*21.+time*4.8+v*5.+phase);float flutter=(wave*.72+wave2*.28)*freeEdge;
vec2 p=(a-.5)*size;p.y+=flutter*size.y*strength;p.x+=sin(v*5.+time*2.2+phase)*freeEdge*size.x*strength*.34;
float c=cos(angle),s=sin(angle);p=vec2(c*p.x-s*p.y,s*p.x+c*p.y)+center;gl_Position=vec4(p.x/viewport.x*2.-1.,1.-p.y/viewport.y*2.,0.,1.);
light=1.+(cos(u*12.-time*5.+phase+v*2.)*.13+cos(u*21.+time*3.2+v*5.+phase)*.035)*freeEdge*(min(1.,strength/.04));}`;
const _FLAG_FS = `#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
uniform sampler2D image;uniform vec2 fview;uniform float dpr;uniform vec3 clipLine;varying vec2 uv;varying float light;
void main(){vec2 q=vec2(gl_FragCoord.x/dpr,fview.y-gl_FragCoord.y/dpr);if(dot(clipLine.xy,q-.5*fview)>clipLine.z)discard;
vec4 c=texture2D(image,uv);gl_FragColor=vec4(c.rgb*clamp(light,.70,1.19),c.a);}`;

const FlagWipe = (()=>{
  let S = null;           // 진행 중인 전환
  let lastDesign = -1;    // pickDesign 의 기록 — 난수 규칙(직전과 같으면 한 번 더) 전용 · v234 그대로
  let lastShown = -1;     // v235: 실제로 덮은 디자인 — 미리 받기 순서 · 대체의 '직전과 다른 것'(대체가 lastDesign 을 덮으면 다음 판 난수 소비가 v234 와 달라진다 — 검토 반영)
  const reduced = () => { try{ return matchMedia('(prefers-reduced-motion: reduce)').matches; }catch(e){ return false; } };
  const ease = x => x * x * x * (x * (x * 6 - 15) + 10);
  function pickDesign(){ let d = Math.floor(Math.random() * FLAG_DESIGNS.length); if(d === lastDesign) d = (d + 1 + Math.floor(Math.random() * (FLAG_DESIGNS.length - 1))) % FLAG_DESIGNS.length; lastDesign = d; return d; }
  function loadImg(src){ return new Promise((res, rej) => { const im = new Image(); im.decoding = 'async'; im.onload = () => (im.decode ? im.decode().catch(() => {}) : Promise.resolve()).then(() => res(im)); im.onerror = () => rej(new Error('flag image ' + src)); im.src = src; }); }
  /* v235 [26차 "게임시작 클릭 후 지연이 있다가 깃발로 넘어가는데 이 지연을 없애달라"] 깃발 그림을 누를 때 받던 것 —
     10 Mbps 실측 누름 → 깃발 9.0초(첫 판 · 대전 준비 그림과 회선을 나눔) · 1.8초(다음 판). 로비에서 미리 받아 디코드해 두고(warm — FaceoffFX.warm 이 부른다)
     누르면 받아 둔 디자인으로 곧바로 덮는다(시안 실측 0.06~0.08초). 고르기는 v234 그대로 Math.random(시드로 도는 검사기의 경기 흐름이 같게) —
     고른 디자인이 아직이면 받아 둔 다른 디자인(직전과 다른 것 먼저). 미리 받기는 난수를 쓰지 않는다(직전이 아닌 디자인부터 차례로). */
  const _cache = {}, _ready = new Set();
  function flagImgs(d){
    if(!_cache[d]) _cache[d] = Promise.all(FLAG_DESIGNS[d].map(loadImg)).then(v => { _ready.add(d); return v; }, e => { delete _cache[d]; throw e; });
    return _cache[d];
  }
  let _warmAll = null; const _idleWait = [];
  const whenIdle = () => S ? new Promise(r => _idleWait.push(r)) : Promise.resolve();   // 나머지 깃발은 깃발이 떠 있는 동안(덮인 동안 대전 준비 그림을 받는다) 쉬었다가 잇는다
  function warm(all){
    const order = [...FLAG_DESIGNS.keys()].filter(d => d !== lastShown).concat(lastShown >= 0 ? [lastShown] : []);
    const first = flagImgs(order[0]).catch(() => {});
    if(!all) return first;
    if(!_warmAll) _warmAll = first.then(() => order.slice(1).reduce((q, d) => q.then(whenIdle).then(() => flagImgs(d).catch(() => {})), Promise.resolve())).then(() => { _warmAll = null; });
    return _warmAll;
  }
  function chooseDesign(){
    const prev = lastShown; let d = pickDesign();
    if(!_ready.has(d)){   // 고른 그림이 아직 — 받아 둔 디자인, 없으면 받는 중인 디자인(직전과 다른 것 먼저 · 새로 받기 시작하지 않는다)
      const ready = [..._ready], busy = Object.keys(_cache).map(Number).filter(x => !_ready.has(x));
      const first = L => L.filter(x => x !== prev).concat(L)[0];
      const alt = ready.length ? first(ready) : busy.length ? first(busy) : null;
      if(alt != null) d = alt;
    }
    lastShown = d; return d;
  }

  function buildDOM(){
    const el = document.createElement('div'); el.id = 'flag-wipe'; el.setAttribute('aria-hidden', 'false');
    el.innerHTML = '<canvas class="fw-poles"></canvas><canvas class="fw-cloth" aria-label="청적 깃발 전환"></canvas><canvas class="fw-seam"></canvas><div class="fw-card-host"></div>';
    document.body.appendChild(el);
    /* 덮인 로비 · 결과 화면의 버튼(게임 시작 · 재대결)이 키보드 포커스를 쥔 채 남으면 Enter · Space 로 다시 눌려 대전권이 또 나간다 — 포커스를 내려놓는다. */
    try{ const a = document.activeElement; if(a && a !== document.body && a.blur) a.blur(); }catch(e){}
    return el;
  }
  function initGL(cv){
    let gl = null; try{ gl = cv.getContext('webgl', { alpha:true, antialias:true, premultipliedAlpha:false }); }catch(e){ gl = null; }
    if(!gl) return null;
    const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if(!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
    const pr = gl.createProgram();
    try{ gl.attachShader(pr, sh(gl.VERTEX_SHADER, _FLAG_VS)); gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, _FLAG_FS)); gl.linkProgram(pr); if(!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(pr)); }
    catch(e){ return null; }
    gl.useProgram(pr);
    const loc = {}; for(const k of ['viewport', 'fview', 'size', 'center', 'angle', 'time', 'strength', 'phase', 'leading', 'dpr', 'clipLine']) loc[k] = gl.getUniformLocation(pr, k);
    const NX = 72, NY = 36, verts = [];
    for(let y = 0; y < NY; y++) for(let x = 0; x < NX; x++){ const x0 = x / NX, x1 = (x + 1) / NX, y0 = y / NY, y1 = (y + 1) / NY; verts.push(x0, y0, x1, y0, x0, y1, x0, y1, x1, y0, x1, y1); }
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(verts), gl.STATIC_DRAW);
    const al = gl.getAttribLocation(pr, 'a'); gl.enableVertexAttribArray(al); gl.vertexAttribPointer(al, 2, gl.FLOAT, false, 0, 0);
    gl.disable(gl.DEPTH_TEST); gl.clearColor(0, 0, 0, 0);
    return { gl, loc, count: verts.length / 2, pr };
  }
  function texOf(G, im){
    const gl = G.gl, tx = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tx); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return tx;
  }
  function resize(){
    if(!S) return;
    const W = innerWidth, H = innerHeight, d = Math.min(devicePixelRatio || 1, 2);
    S.W = W; S.H = H; S.dpr = d; S.L = flagSolveLayout(W, H);
    for(const cv of [S.poles, S.cloth, S.seam]){ cv.width = Math.round(W * d); cv.height = Math.round(H * d); }
    S.pc.setTransform(d, 0, 0, d, 0, 0); S.sc.setTransform(d, 0, 0, d, 0, 0);
    if(S.G) S.G.gl.viewport(0, 0, S.cloth.width, S.cloth.height); else if(S.c2) S.c2.setTransform(d, 0, 0, d, 0, 0);
    if(S.fitCard) S.fitCard();
    draw();
  }
  /* 한 깃발의 화면 자리 — 진입/퇴장은 긴 축을 따라 미끄러진다(블루 +t · 레드 −t — 깃대가 앞) */
  function flagPose(side, p, travelMode){
    const L = S.L, f = L[side], a = L.angle * Math.PI / 180, t = [Math.cos(a), Math.sin(a)], n = [-Math.sin(a), Math.cos(a)];
    const dir = side === 'blue' ? 1 : -1, diag = Math.hypot(S.W, S.H);
    const travel = travelMode === 'hold' ? 0 : travelMode === 'exit' ? p : -(1 - p);
    const k = travel * (diag + f.fw) * dir;
    return { fw: f.fw, fh: f.fw / FLAG_ASPECT, a, cx: S.W / 2 + (f.t + k) * t[0] + f.n * n[0], cy: S.H / 2 + (f.t + k) * t[1] + f.n * n[1], dir, n };
  }
  function clipPath(ctx, side){
    const L = S.L, a = L.angle * Math.PI / 180, n = [-Math.sin(a), Math.cos(a)], t = [Math.cos(a), Math.sin(a)], big = Math.hypot(S.W, S.H) * 2;
    const ox = S.W / 2 + n[0] * L.s, oy = S.H / 2 + n[1] * L.s, sg = side === 'blue' ? -1 : 1;
    ctx.beginPath(); ctx.moveTo(ox - t[0] * big, oy - t[1] * big); ctx.lineTo(ox + t[0] * big, oy + t[1] * big);
    ctx.lineTo(ox + t[0] * big + n[0] * big * sg, oy + t[1] * big + n[1] * big * sg); ctx.lineTo(ox - t[0] * big + n[0] * big * sg, oy - t[1] * big + n[1] * big * sg); ctx.closePath(); ctx.clip();
  }
  function drawPole(side, P){
    const pc = S.pc; pc.save(); clipPath(pc, side); pc.translate(P.cx, P.cy); pc.rotate(P.a);
    const fw = P.fw, fh = P.fh, x = (side === 'blue' ? 1 : -1) * fw * .5, w = Math.max(5, fw * .012);
    pc.fillStyle = '#091526'; pc.fillRect(x - w / 2 - 2, -fh * .57, w + 4, fh * 1.23);
    pc.fillStyle = '#8e9eaf'; pc.fillRect(x - w / 2, -fh * .56, w, fh * 1.21);
    pc.fillStyle = '#e9f3fa'; pc.fillRect(x - w / 2, -fh * .56, w * .35, fh * 1.21);
    pc.fillStyle = side === 'blue' ? '#2187ff' : '#ef3348'; for(const y of [-.46, .46]) pc.fillRect(x - w, -fh * y, w * 2, w);
    pc.fillStyle = '#f5d16e'; pc.fillRect(x - w * .8, -fh * .59, w * 1.6, w * 1.6);
    pc.restore();
  }
  function drawSeam(alpha){
    const sc = S.sc; sc.clearRect(0, 0, S.W, S.H); if(alpha <= 0) return;
    const L = S.L, a = L.angle * Math.PI / 180, t = [Math.cos(a), Math.sin(a)], n = [-Math.sin(a), Math.cos(a)], big = Math.hypot(S.W, S.H);
    const ox = S.W / 2 + n[0] * L.s, oy = S.H / 2 + n[1] * L.s, w = Math.max(3, Math.min(S.W, S.H) * .009);
    sc.save(); sc.globalAlpha = alpha; sc.lineCap = 'butt';
    const line = (off, width, color) => { sc.beginPath(); sc.moveTo(ox - t[0] * big + n[0] * off, oy - t[1] * big + n[1] * off); sc.lineTo(ox + t[0] * big + n[0] * off, oy + t[1] * big + n[1] * off); sc.lineWidth = width; sc.strokeStyle = color; sc.stroke(); };
    line(0, w * 2.6, 'rgba(6,14,30,.55)'); line(-w * .55, w * .7, '#5fb4ff'); line(w * .55, w * .7, '#ff5a6c'); line(0, w * .9, '#fff7e0');
    sc.restore();
  }
  function draw(){
    if(!S || !S.L || !S.img) return;
    const now = S.clock, el = now - S.start, st = S.state;
    let q = st === 'enter' ? Math.min(1, el / FLAG_T.enter) : st === 'exit' ? Math.min(1, el / FLAG_T.exit) : st === 'hold' ? 1 : 0;
    if(S.freeze != null) q = S.freeze;
    const p = ease(q), active = st === 'enter' || st === 'exit';
    let strength = S.reduced ? 0 : FLAG_HOLD_STRENGTH;
    if(!S.reduced && st === 'enter'){ const settle = ease(Math.min(1, Math.max(0, (el - .75) / .65))); strength = FLAG_HOLD_STRENGTH + (.038 + .024 * Math.sin(Math.PI * p)) * (1 - settle); }
    else if(!S.reduced && st === 'exit') strength = FLAG_HOLD_STRENGTH + (.038 + .024 * Math.sin(Math.PI * p)) * ease(Math.min(1, el / .4));
    S.pc.clearRect(0, 0, S.W, S.H);
    const L = S.L, a = L.angle * Math.PI / 180, nv = [-Math.sin(a), Math.cos(a)];
    if(S.G){ const gl = S.G.gl; gl.clear(gl.COLOR_BUFFER_BIT); } else if(S.c2) S.c2.clearRect(0, 0, S.W, S.H);
    const mode = st === 'hold' ? 'hold' : st === 'exit' ? 'exit' : 'enter';
    ['red', 'blue'].forEach((side, k) => {
      const P = flagPose(side, p, mode), wob = active ? Math.sin(p * Math.PI) * P.dir * .035 : 0;
      drawPole(side, P);
      if(S.G){
        const gl = S.G.gl, U = S.G.loc;
        gl.bindTexture(gl.TEXTURE_2D, S.tex[side]);
        gl.uniform2f(U.viewport, S.W, S.H); gl.uniform2f(U.fview, S.W, S.H); gl.uniform2f(U.size, P.fw, P.fh); gl.uniform2f(U.center, P.cx, P.cy);   /* fview = 조각 셰이더용 화면 크기(정점 셰이더와 정밀도가 달라 따로) */
        gl.uniform1f(U.angle, P.a + wob); gl.uniform1f(U.time, now); gl.uniform1f(U.strength, strength); gl.uniform1f(U.phase, (side === 'red' ? 1 : 0) * 2.7);
        gl.uniform1f(U.leading, P.dir); gl.uniform1f(U.dpr, S.dpr);
        const sg = side === 'blue' ? 1 : -1; gl.uniform3f(U.clipLine, nv[0] * sg, nv[1] * sg, L.s * sg);   // 블루: n ≤ s 만 · 레드: n ≥ s 만
        gl.drawArrays(gl.TRIANGLES, 0, S.G.count);
      } else if(S.c2){
        const c = S.c2; c.save(); clipPath(c, side); c.translate(P.cx, P.cy); c.rotate(P.a + wob); c.drawImage(S.img[side], -P.fw / 2, -P.fh / 2, P.fw, P.fh); c.restore();
      }
    });
    drawSeam(st === 'hold' ? 1 : st === 'enter' ? Math.max(0, (q - .82) / .18) : st === 'exit' ? Math.max(0, 1 - q / .25) : 0);
  }
  /* 안전망 — 전환 도중 무엇이 던지든(텍스처 · 그리기 · 상태) 겹을 걷는다. 아직 대전 준비를 띄우기 전이면 예전 광고 화면 → 대전 준비로 잇는다(게임이 잠기지 않게). */
  function failSafe(e){
    try{ console.error('[flags]', e); }catch(_){}
    if(!S) return;
    const s = S, revealed = s.revealed, onEnter = s.onEnter;
    s.onEnter = null; teardown();
    if(!revealed){
      if(typeof showAd === 'function') showAd('match', () => { if(onEnter) onEnter(); });
      else if(onEnter) onEnter();
    }
  }
  function to2D(){   // WebGL 을 버리고 새 캔버스의 2D 로(텍스처를 못 올린 캔버스는 2d 를 못 준다)
    if(!S) return;
    try{ const lose = S.G && S.G.gl.getExtension('WEBGL_lose_context'); if(lose) lose.loseContext(); }catch(_){}
    S.G = null; S.tex = null;
    const c = S.cloth.cloneNode(false); S.cloth.replaceWith(c); S.cloth = c; S.c2 = c.getContext('2d');
    S.el.dataset.renderer = '2d'; resize();
  }
  function tick(now){
    if(!S) return;
    try{ tickBody(now); }catch(e){ failSafe(e); }
  }
  function tickBody(now){
    if(S.last && !S.paused) S.clock += Math.min(.1, (now - S.last) / 1000);   // v235: .05 → .1 — 깃발이 걷히는 동안 대전 준비 등장이 같이 돌아 프레임이 느려도(10 fps 까지) 퇴장 시간이 늘어지지 않게
    S.last = now; draw();
    if(S.freeze == null){
      const el = S.clock - S.start;
      if(S.state === 'enter' && el >= FLAG_T.enter) setState('hold');
      else if(S.state === 'exit' && el >= FLAG_T.exit){ teardown(); return; }
    }
    S.raf = requestAnimationFrame(tick);
  }
  function setState(s){
    if(!S) return; S.state = s; S.start = S.clock; S.freeze = null;
    S.el.dataset.state = s;
    if(s === 'hold' && S.onCovered){ const f = S.onCovered; S.onCovered = null; try{ f(); }catch(e){ console.error(e); } }
  }
  function teardown(){
    if(!S) return;
    const s = S; S = null;
    cancelAnimationFrame(s.raf); s.timers.forEach(clearTimeout); removeEventListener('resize', resize);
    try{ const lose = s.G && s.G.gl.getExtension('WEBGL_lose_context'); if(lose) lose.loseContext(); }catch(e){}
    s.el.remove();
    if(s.done){ const f = s.done; s.done = null; f(); }
    _idleWait.splice(0).forEach(f => { try{ f(); }catch(e){} });
  }
  /* ── 광고 카드(25차 시안 — '플레이볼 전, 잠시 타임!' · 300×250 · ADVERTISEMENT · 입장하기) ── */
  function adCardHTML(o){
    return `<div class="c9-adcard${o.cls ? ' ' + o.cls : ''}" role="dialog" aria-modal="true" aria-label="광고">`
      + `<i class="c9-ad-corner tl"></i><i class="c9-ad-corner tr"></i><i class="c9-ad-corner bl"></i><i class="c9-ad-corner br"></i>`
      + `<div class="c9-ad-crest"><i class="c9-ad-ball"></i></div>`
      + `<h2 class="c9-ad-title">${o.title}</h2>`
      + `<div class="c9-ad-slot" aria-label="광고 영역 300 × 250"><span class="c9-ad-size">300 × 250</span></div>`
      + `<div class="c9-ad-label">ADVERTISEMENT</div>`
      + `<button class="c9-ad-btn" type="button" disabled><i class="c9-ad-bi l"></i><span class="c9-ad-bt">${o.wait}</span><span class="c9-ad-bn"></span><i class="c9-ad-bi r"></i></button>`
      + `</div>`;
  }
  function showCard(){
    const host = S.el.querySelector('.fw-card-host');
    host.innerHTML = adCardHTML({ title: '플레이볼 전,<br>잠시 타임!', wait: '상대 찾는 중' });
    const card = host.firstElementChild, btn = card.querySelector('.c9-ad-btn'), bt = card.querySelector('.c9-ad-bt'), bn = card.querySelector('.c9-ad-bn');
    const fit = () => { if(!S) return; const w = card.offsetWidth, h = card.offsetHeight; const k = Math.min(1, (S.W - 24) / Math.max(1, w), (S.H - 24) / Math.max(1, h)); card.style.setProperty('--fit', k.toFixed(3)); };
    fit(); S.fitCard = fit;   // 낮은 화면(1280×540 등)에서 카드를 통째로 줄인다
    requestAnimationFrame(() => card.classList.add('on'));
    let left = FLAG_T.adCount;
    const fast = () => (typeof gameSkipped !== 'undefined' && gameSkipped);
    bn.textContent = String(left);
    const step = () => {
      if(!S) return;
      left--;
      if(left > 0 && !fast()){ bn.textContent = String(left); S.timers.push(setTimeout(step, 1000)); return; }
      open();
    };
    /* v235 [26차 "깃발이 퇴장하고, 선수들이 등장 후 화면이 한 번 깜빡인다"] — 원인은 대전 준비 그림(무대 층 · 원화)을 깃발이 걷힌 뒤에야 받던 것
       (10 Mbps 실측: 빈 남색 → 1.5 · 3 · 3.8 · 4~4.8초에 층 · 선수가 차례로). 덮인 동안(onCovered) 받아 디코드하고, 다 받을 때까지 '입장하기' 를 열지 않는다(상한 15초). */
    const open = () => {
      if(!S) return;
      if(!S.readyDone){ bt.textContent = '불러오는 중'; bn.textContent = ''; card.classList.add('loading'); S.timers.push(setTimeout(open, 120)); return; }
      card.classList.remove('loading');
      btn.disabled = false; card.classList.add('ready'); bt.textContent = '입장하기'; bn.textContent = '';
      try{ btn.focus({ preventScroll:true }); }catch(e){}
      S.timers.push(setTimeout(go, fast() ? 0 : FLAG_T.adGrace * 1000));
    };
    const go = () => {
      if(!S || S.entered) return; S.entered = true; btn.disabled = true;
      card.classList.remove('on'); card.classList.add('out');
      const reveal = () => {
        if(!S) return;
        S.revealed = true;
        try{ if(S.onEnter) S.onEnter(); }catch(e){ console.error(e); }
        if(S.reduced){ teardown(); return; }
        if(typeof FaceoffFX === 'undefined'){   // (v234) 선수단 입장은 깃발이 걷힐 때 — v235 부터는 onEnter 의 FaceoffFX.play 가 맡는다
          const stg = document.getElementById('fo3-stage');
          if(stg){ stg.classList.remove('fo3-in'); void stg.offsetWidth; stg.classList.add('fo3-in'); }
        }
        setState('exit');
      };
      S.timers.push(setTimeout(reveal, S.reduced ? 0 : 220));
    };
    btn.addEventListener('click', go);
    S.timers.push(setTimeout(step, fast() ? 0 : 1000));
  }
  /* 로비 '게임 시작' → 깃발 덮기 → 광고 → onEnter(대전 준비 화면을 덮인 채 띄움) → 깃발 걷힘 */
  /* opts(v235): ready — 대전 준비 그림을 다 받으면 풀리는 약속('입장하기' 문) · onCovered — 깃발이 다 덮었을 때(대전 준비를 덮인 채 띄운다) */
  async function runMatch(onEnter, opts){
    if(S) teardown();
    const design = chooseDesign();
    const el = buildDOM();
    S = { el, poles: el.querySelector('.fw-poles'), cloth: el.querySelector('.fw-cloth'), seam: el.querySelector('.fw-seam'), timers: [], state: 'idle', start: 0, clock: 0, last: 0,
          paused: false, freeze: null, reduced: reduced(), design, onEnter, onCovered: null, done: null, raf: 0, img: null, tex: null, G: null, c2: null, entered: false };
    S.pc = S.poles.getContext('2d'); S.sc = S.seam.getContext('2d');
    const me = S;
    S.opts = opts || {}; S.readyDone = !S.opts.ready;
    if(S.opts.ready){ const ok = () => { if(S === me) S.readyDone = true; }; S.opts.ready.then(ok, ok); S.timers.push(setTimeout(ok, 15000)); }   // 받기 상한 15초
    S.G = initGL(S.cloth);
    if(!S.G){                                             // WebGL 이 반쯤 만들어지다 실패한 캔버스는 2d 를 못 준다 — 새 캔버스로 바꿔 2D 로
      const c = S.cloth.cloneNode(false); S.cloth.replaceWith(c); S.cloth = c; S.c2 = c.getContext('2d');
    }
    el.dataset.renderer = S.G ? 'webgl' : '2d'; el.dataset.design = String(design);
    addEventListener('resize', resize); resize();
    let imgs = null;
    try{ imgs = await flagImgs(design); }catch(e){ imgs = null; }
    if(S !== me) return;                                  // 그사이 취소됨
    if(!imgs){                                            // 그림을 못 읽으면 예전 광고 화면 → 대전 준비
      S.onEnter = null; teardown();
      if(typeof showAd === 'function') showAd('match', () => { if(onEnter) onEnter(); }); else if(onEnter) onEnter();
      return;
    }
    try{
      S.img = { blue: imgs[0], red: imgs[1] };
      /* 다른 출처 그림(교차 출처 · CORS 없음)은 WebGL 텍스처로 못 올린다(texImage2D SecurityError) — 2D 로 내려간다(2D 는 그린다).
         예전에는 이 예외가 async 의 처리되지 않은 거부가 돼 겹이 화면을 덮은 채 멈췄다(verify_v196 ③ — set_content 로 연 쪽은 출처가 다르다). */
      if(S.G){ try{ S.tex = { blue: texOf(S.G, imgs[0]), red: texOf(S.G, imgs[1]) }; }catch(e){ to2D(); } }
      S.onCovered = () => { try{ if(S.opts.onCovered) S.opts.onCovered(); }catch(e){ console.error(e); } if(S) showCard(); };
      if(S.reduced){ setState('hold'); draw(); return; }
      setState('enter'); S.raf = requestAnimationFrame(tick);
    }catch(e){ failSafe(e); }
  }
  return {
    runMatch, warm,
    get ready(){ return [..._ready]; },
    cancel(){ teardown(); },
    get active(){ return !!S; },
    get state(){ return S ? S.state : 'idle'; },
    layout(){ return S && S.L ? JSON.parse(JSON.stringify(S.L)) : null; },
    /* 검사용 — 진입 몫 p(0~1)와 시계 t(초)로 멈춘 그림(1 = 맞물림 대기) */
    inspect(p, t){ if(!S) return false; S.freeze = p; S.clock = t == null ? S.clock : t; S.state = p >= 1 ? 'hold' : 'enter'; S.paused = true; draw(); return true; },
    resume(){ if(!S) return; S.freeze = null; S.paused = false; },
    designs: FLAG_DESIGNS,
    _dbg(){ return S; },
  };
})();
