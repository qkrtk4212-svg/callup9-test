/* ═══════════════════════════════════════════════════════════
   00-preload.js — 첫 실행 로딩(v237 · 28차 사용자 지시 "최초 실행 시 로딩 지연으로 게임 퀄리티 저하 … 사전에 로딩하여 지연이 없도록")

   실측(2026-10-22 · 새 프로필 · 폰 390×844 · 10 Mbps · CPU 4배 — scratch fr237):
     부팅 직후 구장 7장(13.3 MB — 장착은 1장)이 24초 동안 회선을 차지해 오프닝 로고 10.6초 · 로비 배너 진입 뒤 11~12초 ·
     덱 · 도감 카드 5초 빈 칸. 오프닝은 그림을 기다리지 않고 두 번 시작(되감기). PC 합본은 빈 칸 0 · 화면 첫 진입 멈춤은 레이아웃 계산(그림과 무관).

   여기서 하는 일
     ① 우선순위 큐 — 그림을 '필요한 순서대로' 받는다(동시 MAX 개). 순위: 0 오프닝 · 1 지금 화면/준비 문 · 2 로비 · 3 메뉴(세이브 직후) ·
        4 경기(장착 구장 · 캐릭터 · 공) · 5 경기 연출 · 메뉴(로비 대기) · 7 상점 구장 썸네일.
        종류(kind): 'game' 은 로비에 들어올 때까지 잠근다(held) · 'menu' 는 대전 중 쉰다(paused). 1 이하는 잠그지 않는다(준비 문이 기다리는 것).
        0순위(오프닝 — 로고 1.7 MB 는 출발 4.73초에 쓴다)를 받는 동안에는 2 이상을 시작하지 않는다(회선을 나누면 로고가 늦었다 — 실측 출발 + 6.2초).
     ② decode — '받음' 이 아니라 '그릴 수 있게 풀어 둠' 을 준비로 본다(dec · 상한 3초). 폰(굵은 포인터)은 메뉴 카드를 받기만 한다(메모리).
     ③ 다시 받기 — 실패하면 **같은 Image** 에 같은 주소를 다시 건다(0.5 · 1초 뒤 · 기다리는 동안 칸을 비운다). 끝내 실패하면 'fail' 로 남겨 두고
        다음에 누가 부르면 같은 Image 로 처음부터 다시(그 Image 를 쥔 경기 그리기 · 캐릭터 · 공 · 연출이 함께 회복된다). 받는 중 상한(1 이하 12초 · 나머지 25초).
        DOM <img> 도 같은 규칙(포착 단계 error · 이 스크립트보다 먼저 실패한 것까지).
     ④ 주소는 DOM · 계산된 스타일 · 스타일 규칙에서 읽는다(urlsIn · cssUrls). 합본은 코드의 '…/파일' 문자열마다 data: 사본을 만들므로
        이 파일에는 그림 주소를 적지 않는다. 합본의 data: 주소는 Map 키로 지문(길이 + 앞뒤)만 쓴다.
   ═══════════════════════════════════════════════════════════ */
const C9Load = (() => {
  const MAX = 4, BULK_LOW = 2;   // v238: 큰 묶음(bulk — 맵 층 · 타일)은 2순위 이하에서 동시에 둘까지 · 1순위에서도 한 자리는 남긴다
  const C = new Map();            // 키 → 항목 { url, key, im, p, res, prio, kind, dec, state, tries, seq, t0, retryAt, wd }
  const Q = [];                   // 기다리는 항목(처음 · 다시 받기 대기)
  const ACT = new Set();          // 받는 중
  let seq = 0, held = true, paused = false, pumpT = 0;
  const LOG = [];                 // 검사용: [시각(ms), 주소 꼬리, 우선순위, 사건]
  const isData = u => /^data:/i.test(String(u || ''));
  const tail = u => isData(u) ? 'data:' + String(u).length : String(u).split('?')[0].split('/').pop();
  const note = (e, ev) => { if(LOG.length < 4000) LOG.push([Math.round(performance.now()), tail(e.url), e.prio, ev]); };
  const coarse = (() => { try{ return matchMedia('(pointer:coarse)').matches; }catch(_){ return false; } })();
  const now = () => performance.now();
  /* 같은 그림을 상대 · 절대 주소로 두 번 받지 않게(DOM 의 img.src 는 절대 주소) · data: 는 지문 키(수 MB 문자열을 키로 또 쥐지 않게) */
  function abs(u){ if(isData(u)) return u; try{ return new URL(u, document.baseURI).href; }catch(_){ return u; } }
  function keyOf(u){ return isData(u) ? 'data:' + u.length + ':' + u.slice(5, 69) + ':' + u.slice(-64) : abs(u); }

  function zeroBusy(){ const t = now(); for(const e of ACT) if(e.prio <= 0 && t - e.t0 < 8000) return true; return false; }   // 8초 넘게 걸리는 0순위는 막지 않는다
  function blocked(e){
    if(e.retryAt && e.retryAt > now()) return true;
    if(e.prio <= 1) return false;
    if(e.bulk){ let n = 0; for(const a of ACT) if(a.bulk) n++; if(n >= (e.prio >= 2 ? BULK_LOW : MAX - 1)) return true; }   // v238: 맵 층(수 MB)이 자리를 다 쓰지 않게
    return (held && e.kind === 'game') || (paused && e.kind === 'menu') || (e.prio >= 2 && zeroBusy());
  }
  function pump(){
    clearTimeout(pumpT); pumpT = 0;
    while(ACT.size < MAX && Q.length){
      let bi = -1;
      for(let i = 0; i < Q.length; i++){ const e = Q[i]; if(blocked(e)) continue; if(bi < 0 || e.prio < Q[bi].prio || (e.prio === Q[bi].prio && e.seq < Q[bi].seq)) bi = i; }
      if(bi < 0) break;
      start(Q.splice(bi, 1)[0]);
    }
    /* 다시 받기 대기 · 오래 걸린 0순위 — 시간이 지나면 다시 본다 */
    if(Q.length && !pumpT){ let soon = Infinity; const t = now(); for(const e of Q) if(e.retryAt && e.retryAt > t) soon = Math.min(soon, e.retryAt - t); if(zeroBusy()) soon = Math.min(soon, 1000); if(soon < Infinity) pumpT = setTimeout(pump, Math.max(30, soon)); }
  }
  function start(e){
    ACT.add(e); e.state = 'loading'; e.t0 = now(); e.retryAt = 0; note(e, e.tries ? 'retry' : 'start');
    const im = e.im, fp = e.prio <= 1 ? 'high' : (e.prio >= 4 ? 'low' : 'auto');
    if(!e.blob){ try{ im.fetchPriority = fp; }catch(_){} }
    clearTimeout(e.wd); e.wd = setTimeout(() => { if(e.state === 'loading'){ note(e, 'timeout'); fail(e); } }, e.bulk ? 120000 : (e.prio <= 1 ? 12000 : 25000));   // v238: 큰 파일은 상한을 길게(10 Mbps 에서 9 MB = 7초 · 넷이 나눠 쓰면 더 — 12초에 끊으면 처음부터 다시 받는다)
    if(e.blob){ startBlob(e, fp); return; }
    if(e.tries) im.removeAttribute('src');
    im.src = e.url;
  }
  /* v238: 큰 맵 그림은 Blob 으로 받아 createImageBitmap 으로 푼다 — 풀기가 주 스레드 밖에서 끝난다.
     (<img> 를 createImageBitmap 에 넘기거나 캔버스에 처음 그리면 크롬은 주 스레드에서 동기로 푼다 — 2304² 한 장 103 ms · 실측 실제 GPU.)
     결과(e.im)는 ImageBitmap — 쓴 쪽이 close 한다. 세대 표(tok)로 끊긴 · 다시 받은 요청의 늦은 결과를 버린다. */
  function startBlob(e, fp){
    const tok = e.tok = (e.tok || 0) + 1; let ac = null;
    try{ ac = e.ac = new AbortController(); }catch(_){ e.ac = null; }
    const late = () => e.tok !== tok || e.state !== 'loading';
    let o = { signal: ac ? ac.signal : undefined }; try{ o.priority = fp; }catch(_){}
    fetch(e.url, o).then(r => { if(!r.ok) throw new Error('http ' + r.status); return r.blob(); })
      .then(b => createImageBitmap(b))
      .then(bm => { if(late()){ try{ bm.close(); }catch(_){} return; } e.im = bm; finish(e, true); },
            () => { if(!late()) fail(e); });
  }
  function abortBlob(e){ if(e.ac){ try{ e.ac.abort(); }catch(_){} e.ac = null; } }
  /* 받기 끝 · 실패 — 리스너로 단다(부르는 쪽이 같은 Image 에 자기 리스너를 더 달 수 있게 onload 를 쓰지 않는다) */
  function onLoad(e){
    if(e.state !== 'loading'){ if(e.state === 'fail' && e.im.naturalWidth){ e.state = 'ok'; note(e, 'late-ok'); } return; }   // 상한 뒤에 늦게 도착
    const im = e.im, fin = () => finish(e, true);
    if(e.dec && im.decode) Promise.race([im.decode().catch(() => {}), new Promise(r => setTimeout(r, 3000))]).then(fin); else fin();
  }
  function onErr(e){ if(e.state === 'loading') fail(e); }
  function fail(e){
    clearTimeout(e.wd); ACT.delete(e); if(e.blob) abortBlob(e);
    if(e.tries < 2 && !isData(e.url)){ e.tries++; e.state = 'queued'; e.retryAt = now() + 500 * e.tries; Q.push(e); pump(); return; }   // 기다리는 동안 칸을 비운다
    finish(e, false, true);
  }
  function finish(e, ok, released){
    if(!released){ if(e.state !== 'loading') return; clearTimeout(e.wd); ACT.delete(e); }
    e.state = ok ? 'ok' : 'fail'; e.ms = Math.round(now() - e.t0); note(e, ok ? 'ok' : 'fail');
    e.res(ok ? e.im : null);
    pump();
  }
  function requeue(e, prio, kind){
    e.state = 'queued'; e.tries = 0; e.retryAt = 0; if(prio != null) e.prio = Math.min(e.prio, prio); if(kind) e.kind = kind;
    e.p = new Promise(r => { e.res = r; }); Q.push(e); note(e, 'requeue');
  }
  /* 항목 하나 — { im, p }. im 은 곧바로 돌려준다(경기 그리기가 쥐고 있다가 다 받으면 그린다 · 그 전에는 drawImage 가 아무것도 안 그린다). */
  function entry(url, prio, dec, kind, bulk, blob){
    if(!url) return null;
    url = abs(url); const key = keyOf(url);
    prio = (prio == null) ? 5 : prio;
    let e = C.get(key);
    if(e){
      if(e.state === 'fail'){ requeue(e, prio, kind); e.prio = prio; pump(); }   // 끝내 실패했던 것 — 같은 Image 로 처음부터 다시
      else if(prio < e.prio){ e.prio = prio; if(kind) e.kind = kind; if(e.state === 'queued') pump(); }
      if(dec && !e.dec && !e.blob){
        e.dec = true;
        if(e.state === 'ok'){ const im = e.im; e.p = Promise.race([(im.decode ? im.decode().catch(() => {}) : Promise.resolve()), new Promise(r => setTimeout(r, 3000))]).then(() => im); }
      }
      return e;
    }
    /* blob 갈래는 http(s) 에서만(파일로 연 문서는 fetch 가 막힌다 — 그때는 <img> 로 받는다) */
    blob = !!blob && typeof fetch === 'function' && typeof createImageBitmap === 'function' && /^https?:/i.test(url);
    const im = blob ? null : new Image(); if(im){ try{ im.decoding = 'async'; }catch(_){} }
    e = { url, key, im, prio, kind: kind || '', dec: !!dec && !blob, bulk: !!bulk, blob, state: 'queued', tries: 0, seq: seq++, t0: 0, retryAt: 0, wd: 0 };
    e.p = new Promise(r => { e.res = r; });
    const ee = e; if(im){ im.addEventListener('load', () => onLoad(ee)); im.addEventListener('error', () => onErr(ee)); }
    C.set(key, e); Q.push(e); note(e, 'queue'); pump();
    return e;
  }
  const img = (url, prio, dec, kind, bulk, blob) => { const e = entry(url, prio, dec, kind, bulk, blob); return e ? e.p : Promise.resolve(null); };
  const many = (urls, prio, dec, kind) => Promise.all(uniq(urls).map(u => img(u, prio, dec, kind)));
  /* 준비 문 — 다 풀리거나 상한(ms)이 지나면 열린다. 결과 { ok, ms, late:[아직인 주소 꼬리] } */
  function ready(urls, cap, prio){
    const L = uniq(urls), t0 = now();
    if(!L.length) return Promise.resolve({ ok: true, ms: 0, late: [] });
    const all = many(L, prio == null ? 1 : prio, true).then(() => true);
    const to = new Promise(r => setTimeout(() => r(false), cap || 1500));
    return Promise.race([all, to]).then(ok => ({ ok, ms: Math.round(now() - t0), late: ok ? [] : L.filter(u => { const e = C.get(keyOf(u)); return !e || e.state !== 'ok'; }).map(tail) }));
  }
  /* v238: 항목을 놓는다 — 다 쓴 맵 타일(월드 판에 붙인 뒤) · 맵을 바꿔 필요 없어진 요청. 기다리던 것은 큐에서 빼고, 받는 중이면 끊는다(자리를 비운다).
     ⚠ 다른 곳이 같은 Image 를 쥐고 있는 주소에는 쓰지 않는다(맵 파일은 06-maps 만 쓴다). */
  function drop(u, hold){
    const k = keyOf(abs(u)), e = C.get(k); if(!e) return false;
    C.delete(k);
    if(e.state === 'queued'){ const i = Q.indexOf(e); if(i >= 0) Q.splice(i, 1); e.state = 'fail'; note(e, 'drop'); e.res(null); }
    else if(e.state === 'loading'){ clearTimeout(e.wd); ACT.delete(e); e.state = 'fail'; note(e, 'abort'); if(e.blob) abortBlob(e); else { try{ e.im.removeAttribute('src'); e.im.src = ''; }catch(_){} } e.res(null); if(!hold) pump(); }
    else if(e.blob && e.state === 'ok' && e.im && e.im.close){ try{ e.im.close(); }catch(_){} e.im = null; }   // 받아 두고 안 쓴 비트맵(쓴 쪽이 이미 닫았으면 아무 일도 없다)
    return true;
  }
  /* 여럿을 한꺼번에 — 다 뺀 뒤에 한 번만 다음 것을 시작한다. 하나씩 놓으면 받던 것을 끊을 때마다 같은 묶음의 기다리던 것이 시작됐다가
     바로 끊긴다(맵 하나를 놓는데 그 맵의 파일 20개가 전부 요청됐다가 취소됐다 — fetch 는 시작하는 즉시 요청이 나간다 · 검사 H3). */
  function dropAll(us){ let n = 0; for(const u of [...(us || [])]) if(drop(u, true)) n++; pump(); return n; }
  function uniq(a){ const s = new Map(); for(const u of a || []) if(u && typeof u === 'string' && !/^(about:|javascript:)/i.test(u)){ const x = abs(u); s.set(keyOf(x), x); } return [...s.values()]; }

  /* 화면이 쓰는 그림 주소 — <img> 와 배경(::before · ::after 포함). 숨은 화면(display:none)도 계산된 스타일은 풀린다.
     skipCards: 카드(.card) 안은 건너뛴다 — 카드 그림은 cardUrls 가 따로 구한다(도감 · 덱을 한 번 열면 카드 수백 장이 DOM 에 남는다). */
  const URL_RE = /url\(\s*(?:"([^"]*)"|'([^']*)'|([^)]*?))\s*\)/g;
  function bgUrls(v, out){ if(!v || v === 'none' || v.indexOf('url(') < 0) return; URL_RE.lastIndex = 0; let m; while((m = URL_RE.exec(v))) out.push(m[1] || m[2] || m[3]); }
  function urlsIn(root, skipCards){
    if(typeof root === 'string') root = document.getElementById(root);
    if(!root) return [];
    const out = [];
    const els = [root, ...root.querySelectorAll('*')];
    for(const el of els){
      if(skipCards && el.closest && el.closest('.card')) continue;
      if(el.tagName === 'IMG'){ const s = el.getAttribute('src'); if(s) out.push(el.src || s); }
      try{
        const cs = getComputedStyle(el); bgUrls(cs.backgroundImage, out);
        bgUrls(getComputedStyle(el, '::before').backgroundImage, out); bgUrls(getComputedStyle(el, '::after').backgroundImage, out);
      }catch(_){}
    }
    return uniq(out);
  }
  /* 스타일 규칙에서 — 화면을 열 때 만들어지는 요소(덱 슬롯 아이콘 등)의 배경은 화면 마크업에 없다. 선택자가 re 에 맞는 규칙의 url() 을 읽는다
     (상대 주소는 그 스타일시트 기준 · 합본의 <style> 은 data:). */
  function cssUrls(re){
    const out = [];
    const walk = (rules, base) => { for(const r of rules){ try{
      if(r.cssRules && !r.selectorText){ walk(r.cssRules, base); continue; }
      if(!r.selectorText || !re.test(r.selectorText)) continue;
      const t = r.style && r.style.cssText; if(!t || t.indexOf('url(') < 0) continue;
      URL_RE.lastIndex = 0; let m;
      while((m = URL_RE.exec(t))){ const u = m[1] || m[2] || m[3]; if(u) out.push(isData(u) ? u : new URL(u, base).href); }
    }catch(_){} } };
    for(const ss of document.styleSheets){ try{ walk(ss.cssRules, ss.href || document.baseURI); }catch(_){} }
    return uniq(out);
  }

  /* DOM <img> 실패 → 같은 주소로 다시(최대 2번 · 0.7초 · 1.4초 뒤). data: 는 다시 받아도 같으니 뺀다. 오프닝 문서(iframe)의 그림도 같이 쓴다(10-gate). */
  function retryImg(t){
    if(!t || t.tagName !== 'IMG' || !t.isConnected) return;
    const u = t.getAttribute('src') || '';
    if(!u || isData(u)) return;
    const n = (+t.dataset.c9retry || 0) + 1; if(n > 2) return;
    t.dataset.c9retry = n;
    setTimeout(() => { if(t.getAttribute('src') !== u) return; t.removeAttribute('src'); t.setAttribute('src', u); }, 700 * n);
  }
  addEventListener('error', ev => retryImg(ev.target), true);
  /* 이 스크립트가 돌기 전에(문서를 읽는 동안) 이미 실패한 <img> 도 — 본문 끝 스크립트보다 먼저 실패할 수 있다 */
  const sweepFailed = (doc) => { try{ for(const im of (doc || document).images) if(im.complete && !im.naturalWidth && !im.dataset.c9retry) retryImg(im); }catch(_){} };
  sweepFailed();
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => sweepFailed());

  /* ── 로비에 들어올 때(02-state goScreen('lobby') · 대전 준비 미리 받기 다음) ──
     ① 대전 중 쉬던 메뉴를 다시 ② 대전 준비 미리 받기(깃발 · 무대 · 내 덱 원화 — warm)를 먼저(상한 2.5초), 그다음 경기 몫을 연다 · 장착 구장(4)
     ③ 끝내 실패했던 경기 그림을 다시 ④ 1.5초 뒤에도 로비면 메뉴(5) · 상점 구장 썸네일(7). */
  let idleT = 0, idleN = 0;
  function lobbyIdle(warm){
    paused = false; pump();
    const my = ++idleN;
    try{ if(typeof stadiumImg === 'function' && typeof G !== 'undefined' && G.player){ stadiumImg(G.player.stadium || 'empty', 4); if(typeof C9Maps !== 'undefined') C9Maps.want(G.player.stadium || 'empty', 4); } }catch(_){}   // v238: 장착 맵의 고해상도 층도(경기 몫 · 로비가 연다)
    Promise.race([Promise.resolve(warm).catch(() => {}), new Promise(r => setTimeout(r, 2500))]).then(() => {
      if(my !== idleN) return;
      held = false; try{ DOT9.boot(); }catch(_){}   // v267: 새 도트 자료도 경기 몫과 같은 때에
      for(const e of C.values()) if(e.state === 'fail' && e.kind === 'game') requeue(e);
      pump();
      clearTimeout(idleT); idleT = setTimeout(prefetchMenus, 1500);
    });
  }
  /* 메뉴(덱 · 도감) 그림 — startGame(세이브를 읽은 직후 · 로비 그림 다음)에 3 으로, 로비에서 한 번 더(5 · 보유 카드가 바뀌었을 때만). 대전 중에는 쉰다(kind 'menu'). */
  let staticDone = false, lastSig = '';
  function prefetchMenus(prio){
    if(prio == null){ try{ if(typeof currentScreen === 'function' && currentScreen() !== 'lobby') return; }catch(_){} }
    const dec = !coarse, L = [], P = prio == null ? 5 : prio;
    if(!staticDone){
      staticDone = true;
      try{ L.push(...urlsIn('s-deck', true), ...urlsIn('s-col', true)); }catch(_){}
      try{ L.push(...cssUrls(/#s-deck|#s-col|\.deck-|\.df-|\.col-/)); }catch(_){}   // 열 때 만들어지는 요소(덱 슬롯 아이콘 · 덱 판)
    }
    try{ const sig = cardSig(); if(sig !== lastSig){ lastSig = sig; L.push(...cardUrls()); } }catch(_){}
    many(L, P, dec, 'menu');
    /* 상점 구장 썸네일(원본을 그대로 쓴다 — 예전에는 부팅 때 7장을 받아 둬서 바로 떴다) — 맨 뒤 · 대전 중 쉼 */
    if(prio == null){ try{ if(typeof STADIUM_ORDER !== 'undefined' && typeof stadiumImg === 'function') STADIUM_ORDER.forEach(k => stadiumImg(k, 7, false, 'menu')); }catch(_){} }
  }
  function cardIds(){
    const ids = new Set((typeof G !== 'undefined' && Array.isArray(G.collection)) ? G.collection.map(e => e && e.cardId).filter(Boolean) : []);
    try{ const d = (typeof getActiveDeck === 'function') ? getActiveDeck() : null; if(d) [d.pitcher, ...(d.batters || []), ...(d.bullpen || [])].forEach(v => { const id = v && typeof v === 'object' ? v.id : v; if(id) ids.add(id); }); }catch(_){}
    return ids;
  }
  function cardSig(){ return [...cardIds()].sort().join(','); }
  /* 보유 카드(+ 덱)의 키트 그림(배경 · 등급 프레임 · 구단 심볼)과 초상 — cardHTML 은 부르지 않는다(구종 생성이 게임 난수를 쓴다).
     키트 주소는 CSS 가 data-cteam × data-cskin 으로 정하므로, 같은 속성의 빈 카드 껍데기를 잠깐 붙여 계산된 배경을 읽는다. */
  function cardUrls(){
    if(typeof findCard !== 'function') return [];
    const out = [], combos = new Set();
    let n = 0;
    for(const id of cardIds()){
      if(++n > 120) break;
      const c = findCard(id); if(!c) continue;
      try{ const ps = (typeof portraitSrc === 'function') ? portraitSrc(c.id) : null; if(ps) out.push(ps); }catch(_){}
      const sk = (typeof tierAssetKey === 'function') ? tierAssetKey(c.tier) : ''; if(c.team || sk) combos.add((c.team || '') + '|' + sk);
    }
    /* 유저캐 카드 — 초상 두 장 · 전용 배경(CSS data-ctype="userchar") */
    try{ if(typeof UC_PORTRAITS !== 'undefined') out.push(...Object.values(UC_PORTRAITS)); }catch(_){}
    combos.add('|catchballer|userchar');
    const box = document.createElement('div');
    box.setAttribute('aria-hidden', 'true');
    box.style.cssText = 'position:absolute;left:-10000px;top:0;width:120px;height:1px;overflow:hidden;visibility:hidden;pointer-events:none';
    box.innerHTML = [...combos].map(k => { const [t, sk, ty] = k.split('|'); return `<div class="card" data-cteam="${t}" data-cskin="${sk}"${ty ? ` data-ctype="${ty}"` : ''}><i class="cd-bg"></i><i class="cd-frame"></i><i class="cd-club"></i></div>`; }).join('');
    document.body.appendChild(box);
    try{ out.push(...urlsIn(box)); }finally{ box.remove(); }
    return out;
  }
  /* 오프닝이 끝나면(startGame) 0순위 항목을 놓는다 — 오프닝 문서가 사라진 뒤에도 그림을 쥐지 않게 */
  function dropOpening(){ for(const [k, e] of C) if(e.prio <= 0 && e.state === 'ok') C.delete(k); }

  /* 안전판 — 게이트가 사라졌는데(탭 · 끄기) 12초가 지나도록 로비가 경기 몫을 열지 않으면 연다. 게이트가 떠 있거나 오프닝이 막 출발했으면 더 기다린다. */
  let goAt = 0;
  setTimeout(function tick(){
    if(!held) return;
    if(document.getElementById('tap-gate') || (goAt && now() - goAt < 9000)){ setTimeout(tick, 1000); return; }
    held = false; pump();
  }, 12000);

  return {
    img, many, ready, urlsIn, cssUrls, entry, drop, dropAll, lobbyIdle, prefetchMenus, retryImg, sweepFailed, dropOpening,
    /* 시작 게이트가 오프닝을 준비하는 동안 경기 몫을 잠근다 / 연다(게이트가 꺼지면 곧바로 연다) */
    hold(){ held = true; }, open(){ try{ DOT9.boot(); }catch(_){} if(held){ held = false; pump(); } },
    /* 대전 중에는 메뉴를 쉰다 */
    pause(v){ paused = !!v; if(!paused) pump(); },
    opening(){ goAt = now(); },
    get coarse(){ return coarse; },
    state(u){ const e = C.get(keyOf(abs(u))); return e ? e.state : null; },
    _log: () => LOG.slice(), _stats: () => ({ active: ACT.size, queued: Q.length, held, paused, entries: C.size }),
  };
})();
