/* ═══════════════════════════════════════════════════════════
   06-maps.js — 승인 맵(에셋팩 v1.0.0) 층 공급 · 그리기 (v238 — 사용자 지시 "콜업나인 신규맵 통합")

   에셋팩의 통합 지침 · 웹 로딩 권장안을 그대로 옮긴 것이다.
     그리는 순서   월드(3072²) → 중앙 원본의 지정 구간 → 내부 고해상도 상세층. 배치는 레지스트리의 worldToOriginalImage 로
                   **옛 구장 그림 좌표**에 놓는다 — 경기 좌표계(TX · TY · bgScale · BASEPT)는 손대지 않는다.
     무엇을 받나   지금 장착한 맵 하나만. ① 전체보기(768²)를 먼저 받아 월드 판 전체에 깔고 ② 중앙 원본 · 상세층 ③ 옛 그림 범위가
                   걸치는 512 타일(core)까지 풀리면 **한 번에** 전환한다(그 전에는 합본에 든 기본 그림이 그대로 보인다 — 반만 바뀐 구장 없음).
                   그 밖의 외곽 타일은 화면에 들어올 때 받는다(가운데부터 · 반 타일 앞서). 화면 밀도가 낮으면(폰 전체 축소)
                   타일 36장 대신 중간 단계(1536²) 한 장으로 채운다.
     월드 판       타일을 한 장씩 그리면 분수 배율에서 이음매가 생긴다 — 3072² 캔버스 한 판에 정수 좌표로 1:1 붙여 두고
                   경기 프레임은 그 판을 한 번 그린다(원본 월드와 픽셀이 같다 · 검사 map_probe).
     맵 전환       요청 세대(gen)로 가른다 — 늦게 온 이전 맵의 결과는 버리고, 기다리던 요청은 큐에서 뺀다(C9Load.drop). 쥐는 맵은 하나.
     실패          전체보기 · 내부 층을 끝내 못 받으면 기본 그림으로 남고(maps 폴더 없이 HTML 만 연 때도), 다음에 부르면 처음부터 다시.
                   타일 하나의 실패는 전환을 막지 않는다(그 칸은 전체보기 · 잠시 뒤 다시).
   ⚠ 그리기 루프(draw) 안에서는 받기 · 풀기를 하지 않는다 — 보이는 타일 '요청' 만 150 ms 에 한 번 낸다.
   ⚠ 주소는 문서 기준 상대 경로(maps/…)다. 다른 곳에 올릴 때는 이 스크립트보다 먼저 window.C9_MAPS_BASE 에 맵 폴더 주소를 둔다.
   ═══════════════════════════════════════════════════════════ */
const C9Maps = (() => {
  const REG = (typeof C9_MAP_REG !== 'undefined') ? C9_MAP_REG : null;
  const WORLD = REG ? REG.world : 3072, TILE = REG ? REG.tile : 512, NT = Math.round(WORLD / TILE);
  const now = () => performance.now();
  const base = () => { try{ return (window.C9_MAPS_BASE || (REG && REG.dir) || '').replace(/\/?$/, '/'); }catch(_){ return REG ? REG.dir : ''; } };
  /* 밀도 문턱(백버퍼 픽셀 / 월드 픽셀) — 이보다 촘촘하면 원본 타일, 성기면 중간 단계로 충분. 사이는 여유 구간(미세 줌마다 오가지 않게) */
  const FINE_ON = 0.74, FINE_OFF = 0.62;
  const TILE_PENDING_MAX = 8;
  let cur = null, gen = 0;
  const failN = {};   // 맵별 연속 실패 횟수 — 다시 부르는 간격을 늘린다(maps 폴더 없이 HTML 만 연 때 매번 두드리지 않게): 4초 → 16초 → 64초 → 120초
  const LOG = [];   // 검사용 [시각, 맵, 사건, 값]
  const note = (S, ev, v) => { if(LOG.length < 2000) LOG.push([Math.round(now()), S ? S.key : '', ev, v == null ? '' : v]); };

  const url = (S, f) => S.base + S.key + '/' + f + (S.m && S.m.rev ? '?r=' + S.m.rev : '');   // v253: 같은 이름 새 그림(공터 R7)이 옛 캐시와 섞이지 않게
  const tileName = i => 't' + Math.floor(i / NT) + (i % NT) + '.webp';
  const dead = S => !S || S !== cur || S.dead;
  /* 받기 · 풀기 — C9Load 의 blob 갈래(fetch → Blob → createImageBitmap): 풀기가 주 스레드 밖에서 끝나고 ImageBitmap 이 온다.
     ⚠ <img> 를 createImageBitmap 에 넘기면 크롬은 주 스레드에서 동기로 푼다(2304² 상세층 103 ms — 느린 회선에서 경기 중 맵이 바뀌는 순간 150 ms 멈춤으로 잡혔다).
     파일로 연 문서(fetch 불가) · createImageBitmap 이 없는 브라우저에서는 C9Load 가 <img> 로 받아 decode() 까지 해 준다(그때는 아래 bitmap 이 한 번 더 바꾼다). */
  const HAS_BMP = (typeof createImageBitmap === 'function'), IS_BMP = x => (typeof ImageBitmap !== 'undefined' && x instanceof ImageBitmap);
  function get(S, f, prio){ const u = url(S, f); S.urls.add(u); return C9Load.img(u, prio, true, 'game', true, true); }
  function drop(S, f){ const u = url(S, f); S.urls.delete(u); try{ C9Load.drop(u); }catch(_){} }
  /* 받은 것 → 풀린 비트맵(이미 ImageBitmap 이면 그대로). 판에 붙이고 곧 닫는다(done). 못 만들면 그림 그대로 쓴다(그때는 붙일 때 푼다). */
  function bitmap(im){ if(!im || !HAS_BMP || IS_BMP(im)) return Promise.resolve(im); return createImageBitmap(im).catch(() => im); }
  function done(b){ try{ if(b && b.close) b.close(); }catch(_){} }
  /* 판 굽기 — 캔버스에 그린 것은 그 판을 처음 '쓸 때'까지 기록으로만 남는다. 그대로 두면 풀기 · GPU 올리기가 경기 첫 프레임에 몰린다
     (실측 · 실제 GPU 1280×800: 경기 첫 프레임 255 ms, 맵 없이 99 ms). 받은 자리(로비 · 덮개 아래)에서 작은 캔버스로 한 번 옮겨 그려 그 값을 미리 치른다.
     작은 캔버스는 곧 비운다(판의 스냅숏을 쥐고 있으면 다음 타일을 붙일 때 판 전체가 복사된다). */
  let warmCv = null, warmX = null;
  function settle(cv){
    if(!cv || !cv.width) return;
    try{
      if(!warmCv){ warmCv = document.createElement('canvas'); warmCv.width = warmCv.height = 2; warmX = warmCv.getContext('2d'); }
      warmX.imageSmoothingEnabled = true; warmX.imageSmoothingQuality = 'low';
      warmX.drawImage(cv, 0, 0, cv.width, cv.height, 0, 0, 2, 2);
      warmCv.width = 2;
    }catch(_){}
  }
  /* 축소 단계 — 판을 절반씩 줄인 사본(1/2 · 1/4 · 1/8)을 미리 만들어 두고, 줄여 그릴 때는 '단계 픽셀 ↔ 백버퍼 픽셀' 이 0.5 ~ 1 배가 되는
     단계를 골라 두 점 보간(품질 low)으로 그린다. 브라우저의 고품질 축소(high)에 맡기면 판마다 밉맵 사본을 GPU 가 만들고 버리기를 되풀이한다
     (실측 · 실제 GPU 1280×800 · 경기 시작 2.5초: high = 35 ms 넘는 프레임 5개 · p95 27 ms / low = 첫 프레임 하나 · p95 17 ms).
     상세층은 월드보다 2.3 ~ 3.8배 촘촘해 평소에도 0.5배 아래로 줄어든다 — 그냥 low 로만 그리면 자글거린다. 그래서 단계를 직접 쥔다.
     정확히 절반으로 줄이는 두 점 보간은 2×2 평균과 같다(단계 = 상자 필터). */
  const LV_LAYER = 3, LV_WORLD = 2, LV_MIN = 256;
  function halve(src, dst){
    const x = dst.getContext('2d');
    x.globalCompositeOperation = 'copy'; x.imageSmoothingEnabled = true; x.imageSmoothingQuality = 'low';
    x.drawImage(src, 0, 0, src.width, src.height, 0, 0, dst.width, dst.height);
  }
  function mkHalf(S, src, opaque){
    const cv = document.createElement('canvas'); cv.width = Math.max(1, Math.round(src.width / 2)); cv.height = Math.max(1, Math.round(src.height / 2));
    cv.getContext('2d', opaque ? { alpha: false } : undefined); watch(S, cv);
    return cv;
  }
  /* r = 백버퍼 픽셀 / 원본 픽셀(두 축의 기하평균) → 쓸 단계 번호 */
  function level(r, max){ let n = 0; while(r <= 0.5 && n < max){ r *= 2; n++; } return n; }
  /* 월드 판의 단계 — 타일이 붙을 때마다 바뀌므로(wver) 쓸 때 낡았으면 다시 줄인다(GPU 복사 한두 번 · 받기 · 풀기 없음).
     타일은 밀도 0.62 위에서만 받으므로(FINE_OFF) 이 단계를 쓰는 동안(0.5 아래) 월드 판은 거의 바뀌지 않는다. */
  function worldLevel(S, n){
    for(let i = 1; i <= n; i++){
      if(!S.wl[i]){ S.wl[i] = mkHalf(S, S.wl[i - 1], true); S.wlv[i] = -1; }
      if(S.wlv[i] !== S.wver){ halve(S.wl[i - 1], S.wl[i]); S.wlv[i] = S.wver; }      // 1 → 2 순서로 — 앞 단계는 방금 맞췄다
    }
    return S.wl[n];
  }
  function freeLevels(S){
    for(const L of S.layers){ for(const c of (L.lv || [])){ c.width = c.height = 0; } L.src = null; }
    S.layers = [];
    for(const c of (S.wl || [])){ if(c) c.width = c.height = 0; }
    S.wl = []; S.wlv = []; S.wc = S.wx = null;
  }
  /* GPU 문맥을 잃으면(폰에서 탭을 오래 떠나 있을 때 등) 가속 캔버스의 내용이 사라진다 — 판을 놓고 기본 그림으로 돌아간 뒤 다시 받는다(받은 파일은 브라우저 캐시에 있다). */
  function watch(S, cv){ try{ cv.addEventListener('contextlost', () => lost(S)); }catch(_){} }
  function lost(S){
    if(dead(S)) return;
    note(S, 'context-lost'); const key = S.key;
    release(S); cur = null;
    setTimeout(() => { try{ if(!cur) want(key, 2); }catch(_){} }, 600);
  }

  function makeSet(key){
    return { key, m: REG.maps[key], gen: ++gen, base: base(), state: 'idle', prio: 9, p: null, dead: false,
             wc: null, wx: null, cell: new Uint8Array(NT * NT), req: new Uint8Array(NT * NT), pending: 0, retryAt: 0,
             wl: [], wlv: [], wver: 0,
             layers: [], urls: new Set(), fine: null, mid: 0, tTick: 0, t0: 0, ms: 0 };
  }
  function release(S){
    if(!S) return;
    S.dead = true; note(S, 'release');
    try{ C9Load.dropAll(S.urls); }catch(_){}
    S.urls.clear();
    freeLevels(S);
  }

  /* ── 월드 판 ── cell: 0 빈 칸 · 1 전체보기 · 2 중간 단계 · 3 원본 타일 */
  function ensureWorld(S){
    if(S.wc) return;
    S.wc = document.createElement('canvas'); S.wc.width = S.wc.height = WORLD;
    S.wx = S.wc.getContext('2d', { alpha: false });
    S.wl = [S.wc]; S.wlv = [0];
    watch(S, S.wc);
  }
  function paintBase(S, im, level){
    if(!S.wx || !im) return;
    const k = (im.naturalWidth || im.width) / WORLD, x = S.wx;
    x.imageSmoothingEnabled = true; x.imageSmoothingQuality = 'high';
    for(let i = 0; i < NT * NT; i++){
      if(S.cell[i] >= level) continue;
      const cx = (i % NT) * TILE, cy = Math.floor(i / NT) * TILE;
      x.drawImage(im, cx * k, cy * k, TILE * k, TILE * k, cx, cy, TILE, TILE);
      S.cell[i] = level;
    }
    S.wver++;
  }
  function paintTile(S, i, im){
    if(!S.wx || !im) return;
    const x = S.wx; x.imageSmoothingEnabled = false;
    x.drawImage(im, (i % NT) * TILE, Math.floor(i / NT) * TILE);   // 비운 자리(hole)는 투명 — 깔려 있던 전체보기가 남는다(그 위는 중앙 원본이 덮는다)
    S.cell[i] = 3; S.wver++;
  }
  function loadTile(S, i, prio){
    S.req[i] = 1; S.pending++;
    return get(S, tileName(i), prio).then(im => {
      if(dead(S)) return false;
      if(!im){ S.pending--; S.req[i] = 0; S.retryAt = now() + 5000; note(S, 'tile-fail', i); return false; }
      return bitmap(im).then(b => {
        if(dead(S)){ done(b); return false; }
        S.pending--;
        paintTile(S, i, b); done(b); drop(S, tileName(i));
        return true;
      });
    });
  }
  /* 내부 층 — 층마다 한 판(캔버스)에 붙여 굽는다(조각이 여럿이면 제자리에 이어 붙인다). 그림 객체는 붙인 뒤 놓는다. */
  async function buildLayer(S, l, ims){
    const cv = document.createElement('canvas'); cv.width = l.size[0]; cv.height = l.size[1];
    const x = cv.getContext('2d'); x.imageSmoothingEnabled = false;
    watch(S, cv);
    for(let n = 0; n < l.p.length; n++){
      const p = l.p[n], b = await bitmap(ims[n]);
      if(dead(S)){ done(b); cv.width = cv.height = 0; return null; }
      if(b) x.drawImage(b, p[1], p[2]);
      done(b); drop(S, p[0]);
    }
    settle(cv);
    const lv = [cv];
    while(lv.length <= LV_LAYER && Math.min(lv[lv.length - 1].width, lv[lv.length - 1].height) >= LV_MIN * 2){
      const a = lv[lv.length - 1], b = mkHalf(S, a, false);
      halve(a, b); settle(b); lv.push(b);
    }
    return { k: l.k, src: cv, cv, lv, s: l.s, w: l.w };
  }
  function coreTiles(m){
    const [r0, c0, r1, c1] = m.core, L = [], mid = (NT - 1) / 2;
    for(let r = r0; r <= r1; r++) for(let c = c0; c <= c1; c++) L.push(r * NT + c);
    return L.sort((a, b) => Math.hypot(Math.floor(a / NT) - mid, a % NT - mid) - Math.hypot(Math.floor(b / NT) - mid, b % NT - mid));
  }
  async function load(S){
    const m = S.m, P = S.prio;
    const lodP = get(S, REG.lod[0], P);
    const layerP = m.layers.map(l => Promise.all(l.p.map(p => get(S, p[0], P))));
    const core = coreTiles(m);
    const lod = await lodP;
    if(dead(S)) return false;
    if(!lod){ note(S, 'lod-fail'); return false; }
    ensureWorld(S);
    { const b = await bitmap(lod); if(dead(S)){ done(b); return false; } paintBase(S, b, 1); done(b); drop(S, REG.lod[0]); }
    const tileP = core.map(i => loadTile(S, i, P));
    const layers = await Promise.all(layerP);
    if(dead(S)) return false;
    if(layers.some(ims => ims.some(im => !im))){ note(S, 'layer-fail'); return false; }
    const built = [], free = () => { for(const L of built){ for(const c of (L && L.lv || [])) c.width = c.height = 0; } };
    for(let n = 0; n < m.layers.length; n++){
      const L = await buildLayer(S, m.layers[n], layers[n]);
      if(!L || dead(S)){ free(); return false; }
      built.push(L);
    }
    await Promise.all(tileP);
    if(dead(S)){ free(); return false; }
    settle(S.wc);                 // 월드 판(전체보기 + core 타일)도 지금 굽는다
    S.layers = built;
    return true;
  }
  /* v241 [사용자 지시 32차] "맵은 중앙부 1타일이 아닌 주변부를 포함한 9타일 모두를 볼 수 있도록"
     맵 폴더(maps/<버전>)를 못 받으면(HTML 만 옮겼을 때 등) 예전에는 기본 그림 한 장(옛 틀 = 가운데 한 칸)만 남아 축소 · 끌기가 그 안에 갇혔다.
     이제 문서 안의 월드 전체보기(1536² — REG.maps[k].whole)로 월드 판을 깔고 준비됨으로 친다(lite). 가운데는 drawScene 이 기본 그림(더 선명)을 위에 덮는다.
     lite 판은 타일을 청하지 않는다(없는 폴더를 5초마다 두드리지 않게). */
  function lite(S){
    const src = S.m && S.m.whole;
    if(!src || dead(S)) return Promise.resolve(false);
    try{ C9Load.dropAll(S.urls); }catch(_){} S.urls.clear();
    freeLevels(S); S.cell.fill(0); S.req.fill(0); S.pending = 0; S.mid = 2;
    return new Promise(res => { const im = new Image(); im.onload = () => res(im); im.onerror = () => res(null); im.src = src; }).then(im => {
      if(!im || dead(S)) return false;
      return bitmap(im).then(b => {
        if(dead(S)){ done(b); return false; }
        ensureWorld(S); paintBase(S, b, 1); done(b); settle(S.wc);
        S.layers = []; S.lite = true; note(S, 'lite');
        return true;
      });
    });
  }
  /* 이 맵을 준비한다(지금 쥔 맵이 다르면 놓는다). 돌려주는 약속은 준비되면 true · 못 받으면 false. prio 는 C9Load 순위(1 = 준비 문). */
  function want(key, prio){
    if(!REG || !REG.maps[key] || typeof C9Load === 'undefined' || !C9Load.drop) return Promise.resolve(false);
    prio = prio == null ? 4 : prio;
    if(cur && cur.key !== key){ release(cur); cur = null; }
    if(!cur) cur = makeSet(key);
    const S = cur;
    if(S.state === 'ready') return Promise.resolve(true);
    if(S.state === 'loading'){
      if(prio < S.prio){ S.prio = prio; for(const u of S.urls){ try{ C9Load.entry(u, prio, true, 'game', true, true); }catch(_){} } }   // 순위만 올린다(같은 항목)
      return S.p;
    }
    if(S.state === 'fail' && now() < S.retryAt) return Promise.resolve(false);
    S.state = 'loading'; S.prio = prio; S.t0 = now(); note(S, 'want', prio);
    S.p = load(S).catch(e => { note(S, 'error', String(e && e.message || e)); return false; })
      .then(ok => (ok || dead(S)) ? ok : lite(S).catch(() => false))      // v241: 못 받으면 문서 안 전체보기로
      .then(ok => {
      if(dead(S)) return false;
      S.ms = Math.round(now() - S.t0);
      if(ok){ failN[key] = 0; S.state = 'ready'; note(S, 'ready', S.ms); try{ if(api.onready) api.onready(key); }catch(_){} }
      else{ const n = failN[key] = (failN[key] || 0) + 1;
            S.state = 'fail'; S.retryAt = now() + Math.min(120000, 4000 * Math.pow(4, n - 1)); note(S, 'fail', S.ms);
            /* 반쯤 받은 것은 놓는다(다음에 처음부터 — 받은 파일은 브라우저 캐시에 있다) · 아직 받는 중 · 기다리는 요청도 끊는다 */
            try{ C9Load.dropAll(S.urls); }catch(_){} S.urls.clear();
            freeLevels(S); S.cell.fill(0); S.req.fill(0); S.pending = 0; S.mid = 0; }
      return ok;
    });
    return S.p;
  }
  const ready = key => !!(cur && cur.key === key && cur.state === 'ready');
  /* 그림이 덮는 범위 — 옛 그림 좌표 [x, y, w, h]. 준비 전에는 null(카메라는 옛 그림 범위를 쓴다). */
  function bounds(key){
    if(!ready(key)) return null;
    const t = cur.m.t;
    return [t[2], t[3], WORLD * t[0], WORLD * t[1]];
  }

  /* ── 그리기 — drawScene 의 배경 자리에서 부른다(카메라 변환은 이미 걸려 있다). 그렸으면 true.
     v: { bgX, bgY, bgScale, drawZoom, cssRatio(= 캔버스 CSS 폭 / 백버퍼 폭), fx, fy, px, py, cvW, cvH }
     보간: 원본 1픽셀이 CSS 1픽셀보다 작게 그려질 때만 켠다(가로 기준) — 에셋팩 검수와 같은 규칙.
           켠 때는 축소 단계를 골라(위 level) 두 점 보간으로 그린다 — 단계의 sourceRect 는 원본 것에 단계 배율을 곱한 것. */
  function draw(ctx, key, v){
    const S = cur;
    if(!S || S.key !== key || S.state !== 'ready' || !S.wc) return false;
    const t = S.m.t, sx = t[0], sy = t[1], tx = t[2], ty = t[3], g = v.bgScale, k = v.drawZoom * v.cssRatio;
    ctx.save();
    try{
      ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over'; ctx.imageSmoothingQuality = 'low';
      const z = v.drawZoom;
      let dw = sx * WORLD * g, dh = sy * WORLD * g;
      ctx.imageSmoothingEnabled = Math.abs(dw / WORLD) * k < 1;
      const wn = ctx.imageSmoothingEnabled ? level(Math.sqrt(Math.abs(dw * dh)) / WORLD * z, LV_WORLD) : 0, W = wn ? worldLevel(S, wn) : S.wc;
      ctx.drawImage(W, 0, 0, W.width, W.height, v.bgX + tx * g, v.bgY + ty * g, dw, dh);
      for(let i = 0; i < S.layers.length; i++){
        const L = S.layers[i], s = L.s, w = L.w;
        dw = sx * w[2] * g; dh = sy * w[3] * g;
        ctx.imageSmoothingEnabled = Math.abs(dw / s[2]) * k < 1;
        const n = ctx.imageSmoothingEnabled ? level(Math.sqrt(Math.abs(dw * dh / (s[2] * s[3]))) * z, L.lv.length - 1) : 0;
        const im = L.lv[n], fx = im.width / L.cv.width, fy = im.height / L.cv.height;
        ctx.drawImage(im, s[0] * fx, s[1] * fy, s[2] * fx, s[3] * fy, v.bgX + (tx + sx * w[0]) * g, v.bgY + (ty + sy * w[1]) * g, dw, dh);
      }
    }finally{ ctx.restore(); }
    const n = now();
    if(n - S.tTick >= 150){ S.tTick = n; try{ tick(S, v, n); }catch(_){} }
    return true;
  }
  /* 보이는 외곽을 채운다 — 요청만 낸다(받기 · 풀기는 C9Load, 붙이기는 도착했을 때) */
  function tick(S, v, n){
    if(S.lite) return;                  // v241: 문서 안 전체보기 판 — 폴더가 없다
    const t = S.m.t, z = v.drawZoom, g = v.bgScale;
    const d = Math.max(t[0], t[1]) * g * z;
    if(S.fine == null) S.fine = d >= (FINE_ON + FINE_OFF) / 2;
    else if(S.fine){ if(d < FINE_OFF) S.fine = false; }
    else if(d > FINE_ON) S.fine = true;
    /* 화면(백버퍼) → 월드 */
    const wx = X => ((v.fx + (X - v.px - v.fx) / z - v.bgX) / g - t[2]) / t[0];
    const wy = Y => ((v.fy + (Y - v.py - v.fy) / z - v.bgY) / g - t[3]) / t[1];
    const x0 = wx(0), x1 = wx(v.cvW), y0 = wy(0), y1 = wy(v.cvH);
    S.view = [x0, y0, x1, y1, d];
    if(!S.fine){
      if(!S.mid && S.cell.some(c => c < 2)){
        S.mid = 1;
        get(S, REG.mid[0], 3).then(im => { if(dead(S)) return; if(!im){ S.mid = 0; S.retryAt = now() + 5000; return; }
          return bitmap(im).then(b => { if(dead(S)){ done(b); return; } paintBase(S, b, 2); done(b); drop(S, REG.mid[0]); S.mid = 2; note(S, 'mid'); }); });
      }
      return;
    }
    if(S.pending >= TILE_PENDING_MAX || n < S.retryAt) return;
    const M = TILE / 2, cxw = (x0 + x1) / 2, cyw = (y0 + y1) / 2, L = [];
    const c0 = Math.max(0, Math.floor((x0 - M) / TILE)), c1 = Math.min(NT - 1, Math.floor((x1 + M) / TILE));
    const r0 = Math.max(0, Math.floor((y0 - M) / TILE)), r1 = Math.min(NT - 1, Math.floor((y1 + M) / TILE));
    for(let r = r0; r <= r1; r++) for(let c = c0; c <= c1; c++){
      const i = r * NT + c; if(S.req[i] || S.cell[i] === 3) continue;
      const inView = (c + 1) * TILE > x0 && c * TILE < x1 && (r + 1) * TILE > y0 && r * TILE < y1;
      L.push([i, inView ? 0 : 1, Math.hypot((c + 0.5) * TILE - cxw, (r + 0.5) * TILE - cyw)]);
    }
    L.sort((a, b) => a[1] - b[1] || a[2] - b[2]);
    for(const e of L){ if(S.pending >= TILE_PENDING_MAX) break; loadTile(S, e[0], e[1] ? 5 : 3); }
  }

  const api = {
    want, ready, bounds, draw, onready: null,
    lite: key => !!(cur && cur.key === key && cur.state === 'ready' && cur.lite),
    get enabled(){ return !!REG; },
    /* 검사 · 운영용 */
    _state(){ const S = cur; if(!S) return null; const c = [0, 0, 0, 0]; for(const v of S.cell) c[v]++;
      return { key: S.key, state: S.state, lite: !!S.lite, prio: S.prio, ms: S.ms, cells: c, pending: S.pending, fine: S.fine, mid: S.mid, view: S.view || null, layers: S.layers.map(L => L.k + (L.cv ? ':판' : '')), urls: S.urls.size, gen: S.gen }; },
    _log: () => LOG.slice(),
    _world: () => (cur && cur.wc) || null,
    _layers: () => (cur ? cur.layers.map(L => L.src) : []),
    /* 이 그림이 어느 판의 몇 번째 단계인가 — { world, layer, n, full: [원본 폭, 높이], f: [단계 배율 x, y] } · 맵의 판이 아니면 null */
    _level(img){ const S = cur; if(!S || !img) return null;
      let i = S.wl.indexOf(img);
      if(i >= 0) return { world: true, layer: -1, n: i, full: [WORLD, WORLD], f: [img.width / WORLD, img.height / WORLD] };
      for(let l = 0; l < S.layers.length; l++){ const L = S.layers[l]; i = L.lv.indexOf(img);
        if(i >= 0) return { world: false, layer: l, n: i, full: [L.cv.width, L.cv.height], f: [img.width / L.cv.width, img.height / L.cv.height] }; }
      return null; },
    _levels: () => (cur ? { world: [cur.wc ? 1 : 0, LV_WORLD], layers: cur.layers.map(L => L.lv.map(c => [c.width, c.height])) } : null),
    _layerLevel: (l, n) => ((cur && cur.layers[l] && cur.layers[l].lv[n]) || null),
    _worldLevel(n){ const S = cur; return (S && S.wc && n >= 1 && n <= LV_WORLD) ? worldLevel(S, n) : null; },
    _release(){ if(cur){ release(cur); cur = null; } },
    _retryNow(key){ failN[key] = 0; if(cur && cur.key === key && cur.state === 'fail') cur.retryAt = 0; },
    /* 검사용 — 남은 타일을 모두 받는다(월드 판 = 원본 월드 대조) */
    async _fill(){ const S = cur; if(!S || S.state !== 'ready') return false;
      for(let n = 0; n < 240; n++){      // 화면이 먼저 청한 타일(받는 중)도 끝까지 기다린다 · 못 받은 칸은 다시 청한다(최대 12초)
        const L = []; for(let i = 0; i < NT * NT; i++) if(!S.req[i] && S.cell[i] !== 3) L.push(loadTile(S, i, 2));
        await Promise.all(L); if(dead(S)) return false;
        if(S.cell.every(c => c === 3)) return true;
        await new Promise(r => setTimeout(r, 50)); }
      return false; },
  };
  return api;
})();
