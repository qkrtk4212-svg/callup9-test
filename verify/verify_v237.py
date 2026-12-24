#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v237.py — v237 [사용자 지시 28차] 첫 실행 로딩(src/00-preload.js C9Load · 10-gate.js · 오프닝 srcdoc · 06-render.js 구장/경기 그림 · 03-ui.js startGame · 17-faceoff-fx.js gameReady).

  28차(2026-10-22~26): "최초 실행 시 로딩 지연으로 게임 퀄리티 저하 여전함.(오프닝씬부터 게임 요소 구석구석. 로딩이 덜 된 요소는 빈 칸이나 에러, 지연으로 발생.)
   사전에 로딩하여 지연이 없도록 하는 방법이 유효하겠는가?" → "진행".
  실측(고치기 전 · 새 프로필 · 폰 · 10 Mbps · CPU 4배): 부팅 직후 구장 7장(13.3 MB)이 24초 동안 회선을 차지 · 오프닝은 탭 즉시 그림 없이 출발했다가 2.7초 뒤 되감기 ·
   로고 10.6초 · 로비 배너 진입 뒤 11~12초 · 덱 초상 7/10 · 도감 6/9 가 1초 넘게 빈 칸.

검사(첫 실행 — 새 문맥 · 시작 게이트를 끄지 않고 사람처럼: 게이트 → 탭 → 오프닝 → 탭 → 로비 → 덱 · 도감) · 회선 MBPS(10) Mbps:
  L1 부팅 순서 — 탭 전에는 경기 그림(구장 · 캐릭터 아틀라스 · 경기 연출 fx · 공) 요청 0, 그 뒤에도 첫 경기 그림 요청은 오프닝 첫 장면 그림(로고 밖)을
     다 받은 뒤(오프닝이 출발할 때 연다 — 오프닝 그림을 먼저 받는다).
  L2 오프닝 한 번 출발 — 오프닝 문서의 암전(#dim) 애니메이션이 사용자가 다시 탭하기 전까지 1번(예전: 자체 play() + 부모 play() = 되감기 2번).
  L3 첫 장면 그림 준비 — 오프닝 첫 애니메이션 순간 로고 밖의 모든 그림(클로즈업 · 구장 · 카드 뒷면)이 받아져 있다 · 로고(ui-logo)는 쓰는 시각(출발 + 4.73초) 전에 받았다.
  L4 로비 — 로비가 켜지는 순간 보이는 그림 빈 칸 0 · 배경 그림(배너) 미완료 0.
  L5 메뉴 — 로비 3초 뒤 덱 · 도감에 들어가 0.4초: 보이는 그림 빈 칸 0 · 배경 그림 미완료 0.
  L6 경기 그림은 덮개 아래에서 — 장착 구장(retro) 요청을 HOLD_L6(6초) 동안 붙잡고 로비에서 곧바로 대전: 깃발의 준비 문(광고 카드 버튼)은 그동안 열리지 않고
     (경기 그림은 덮은 때부터 상한 6초까지 기다린다 — 덮개를 구장 받는 시간만큼 무한정 늘이지 않게), 열리는 순간 장착 구장 · 캐릭터 아틀라스가 다 받아져 있다.
  L7 다시 받기 — 첫 요청을 끊어도 C9Load 그림(경기 공 game-ball — v266 에서 옛 fx-*.webp 가 빠져 같은 큐 · 같은 'game' 몫의 공으로 본다)과
     DOM <img>(로비 티켓 아이콘)가 다시 받아져 완성된다.
  L8 자바스크립트 오류 0.
  L9 합본(파일로 열기) — 지금 소스로 만든 합본(callup-nine-merged.html — npm run build 뒤)에서 게이트 → 탭 → 오프닝 한 번 출발 · 오류 0.
음성 대조 V237_NEGCTRL: nohold(경기 그림 잠금을 끈다 — L1) · selfplay(오프닝이 스스로 출발 — L2) · nogate(첫 장면 준비를 기다리지 않고 미리 받기도 끈다 — L3)
  · nolobbywait(로비 미리 받기 · 진입 대기를 뺀다 — L4) · nomenus(메뉴 미리 받기를 뺀다 — L5) · nogameready(덮개 아래 경기 그림 준비를 뺀다 — L6) · noretry(다시 받기를 끈다 — L7).
사용: python verify/verify_v237.py [port]"""
import sys, json, time, re
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "verify"))
from _chrome import find_chrome
from _game_harness import serve, SETUP
from _negctrl import Control
from playwright.sync_api import sync_playwright

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8988
LAUNCH = ["--no-sandbox", "--ignore-gpu-blocklist", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required"]
MBPS = 10                 # 첫 실행 회선(아이폰 셀룰러 정도)
HOLD_L6 = 6000            # L6 — 장착 구장 요청을 붙잡아 두는 시간(ms · 대전 시작부터) — 광고 카드가 열리는 시각(덮개 1.4 + 3초 ≈ 4.4초)보다 길고 준비 문의 경기 그림 상한(덮개 + GAME_WAIT_MS 6초 ≈ 7.4초)보다 짧게
LOGO_USE_MS = 4730        # 오프닝 로고 낙하 시작(game.html srcdoc logoSeq — BANK[3]+980)
GAME_RE = re.compile(r"/(stadium-[^/]+\.(?:png|jpe?g|webp)|maps/[^?]+\.webp|characters/[^?]+\.png|fx-[a-z]+\.png|game-ball\.png|pickoff-bg\.jpg)(?:\?|$)")

NEG = Control("V237", {
    "nohold": "경기 그림 잠금을 끈다(C9Load held 기본값 false — 부팅 때 곧바로 받는다) — L1 이 울어야 한다",
    "selfplay": "오프닝 문서가 스스로 출발(게이트가 data-drive 를 달지 않는다 — 예전 되감기) — L2 가 울어야 한다",
    "nogate": "오프닝 첫 장면 그림을 기다리지 않고(곧바로 출발) 게이트 동안 미리 받기도 끈다 — L3 이 울어야 한다",
    "nolobbywait": "오프닝 동안 로비 그림 미리 받기와 로비 진입 대기를 뺀다 — L4 가 울어야 한다",
    "nomenus": "메뉴(덱 · 도감) 미리 받기를 뺀다 — L5 가 울어야 한다",
    "nogameready": "덮개 아래 경기 그림 준비(FaceoffFX gameReady)를 뺀다 — L6 이 울어야 한다",
    "noretry": "다시 받기를 끈다(C9Load · DOM <img>) — L7 이 울어야 한다",
})
WANT = {"nohold": "L1", "selfplay": "L2", "nogate": "L3", "nolobbywait": "L4", "nomenus": "L5", "nogameready": "L6", "noretry": "L7"}
if NEG.on and NEG.m in WANT: NEG.expects(WANT[NEG.m])
REWRITE = {
    "nohold": [("src/00-preload.js", "let seq = 0, held = true, paused = false, pumpT = 0;", "let seq = 0, held = false, paused = false, pumpT = 0;"),
               ("src/00-preload.js", "    hold(){ held = true; },", "    hold(){},")],
    "selfplay": [("src/10-gate.js", "frame.dataset.drive = '1';", "void 0;")],
    "nogate": [("src/10-gate.js", "return ims.length > 0 && ims.every(im => im.complete && im.naturalWidth > 0);", "return true;"),
               ("src/10-gate.js", "Promise.race([dec, new Promise(r => setTimeout(r, 1200))])", "Promise.race([dec, new Promise(r => setTimeout(r, 0))])"),
               ("src/10-gate.js", "    C9Load.many(L, 0, true);", "    void L;")],
    "nolobbywait": [("src/03-ui.js", "G._lobbyReady = await C9Load.ready(", "G._lobbyReady = null && await C9Load.ready("),
                    ("src/03-ui.js", "    try{ C9Load.prefetchMenus(3); }catch(e){}", "    void 0;"),
                    ("src/10-gate.js", "try{ if(typeof C9Load !== 'undefined') C9Load.many(C9Load.urlsIn('s-lobby'), 2, true); }catch(e){}", "void 0;")],
    "nomenus": [("src/00-preload.js", "  function prefetchMenus(prio){", "  function prefetchMenus(prio){ return;")],
    "nogameready": [("src/17-faceoff-fx.js", "const game = Promise.race([gameReady(), new Promise(r => setTimeout(r, GAME_WAIT_MS))]);", "const game = null;")],
    "noretry": [("src/00-preload.js", "if(e.tries < 2 && !isData(e.url))", "if(false)"),
                ("src/00-preload.js", "const n = (+t.dataset.c9retry || 0) + 1; if(n > 2) return;", "const n = (+t.dataset.c9retry || 0) + 1; if(n > 0) return;")],
}

# 모든 문서(오프닝 iframe 포함)에 — 애니메이션 기록 · 오프닝 첫 애니메이션 순간의 그림 준비 상태
INIT = r"""(()=>{ if(window.__v237) return; const L = window.__v237 = { anim: [], first: null };
  const oa = Element.prototype.animate; Element.prototype.animate = function(){
    try{ L.anim.push([Math.round(performance.now()), this.id || '']);
      if(!L.first && window.__op){ const ims = [...document.images]; L.first = { t: Math.round(performance.now()), to: performance.timeOrigin,
        imgs: ims.filter(im => !im.closest('.logoIn')).map(im => [(im.getAttribute('src') || '').split('/').pop().slice(0, 40), im.complete && im.naturalWidth > 0 ? 1 : 0]),
        logo: ims.filter(im => im.closest('.logoIn')).map(im => im.complete && im.naturalWidth > 0 ? 1 : 0) }; } }catch(e){}
    return oa.apply(this, arguments); };
})()"""
SAMPLE = r"""(id)=>{ const s = document.getElementById(id); if(!s) return null; const out = { n: 0, blank: [], err: [], bgPending: [], bgN: 0, t: Math.round(performance.now()) };
  const nm = src => src.startsWith('data:') ? 'data:' : src.split('/').pop().split('?')[0].slice(0, 40);
  const vis = el => { const r = el.getBoundingClientRect(); if(r.width < 2 || r.height < 2 || r.bottom < 0 || r.top > innerHeight || r.right < 0 || r.left > innerWidth) return false; const cs = getComputedStyle(el); return cs.visibility !== 'hidden' && cs.display !== 'none' && +cs.opacity > 0.02; };
  for(const im of s.querySelectorAll('img')){ if(!vis(im)) continue; const src = im.currentSrc || im.getAttribute('src') || ''; if(!src) continue; out.n++;
    if(im.complete && !im.naturalWidth) out.err.push(nm(src)); else if(!im.complete) out.blank.push(nm(src)); }
  const res = new Map(performance.getEntriesByType('resource').map(e => [e.name, e]));
  for(const el of s.querySelectorAll('*')){ if(!vis(el)) continue; for(const pe of [null, '::before', '::after']){ const bg = getComputedStyle(el, pe).backgroundImage; if(!bg || bg.indexOf('url(') < 0) continue;
    for(const m of bg.matchAll(/url\("?([^")]+)"?\)/g)){ const u = m[1]; if(u.startsWith('data:')) continue; out.bgN++; const e = res.get(new URL(u, document.baseURI).href); if(!e || !(e.responseEnd > 0)) out.bgPending.push(nm(u)); } } }
  return out; }"""

results = []
def ck(key, name, ok, det=""):
    results.append((key, name, bool(ok), det)); print(f"  {'✅' if ok else '❌'} {key} {name}" + (f" — {det}" if det else ""))

T0_EPOCH = [0]
def open_page(br, vw, vh, dsf, mbps=None, route_extra=None):
    ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf)
    ctx.add_init_script(INIT)
    pg = ctx.new_page(); errs = []; reqs = []
    t0 = time.time(); T0_EPOCH[0] = t0 * 1000
    pg.on("request", lambda r: reqs.append((round((time.time() - t0) * 1000), r.url)))
    pg.on("requestfinished", lambda r: reqs.append((round((time.time() - t0) * 1000), "DONE " + r.url)))
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("console", lambda m: errs.append("console.error: " + m.text[:160]) if (m.type == "error" and any(k in str((m.location or {}).get("url", "")) for k in ("00-preload", "10-gate", "17-faceoff-fx"))) else None)
    if NEG.on and NEG.m in REWRITE:
        by = {}
        for f, a, b in REWRITE[NEG.m]: by.setdefault(f, []).append((a, b))
        def make_rw(pairs):      # 처리기는 인자 하나만 — 둘이면 Playwright 가 두 번째에 request 를 넣는다
            def _rw(route):
                r = route.fetch(); body = r.text()
                for a, b in pairs:
                    if a in body: body = body.replace(a, b)
                    else: NEG.stale.append("잘라낼 계약 문자열이 소스에 없다: " + a[:60])
                hd = {k: v for k, v in r.headers.items() if k.lower() not in ("content-length", "content-encoding")}   # 길이가 바뀌었다 — 옛 길이를 남기면 회선 제한 아래에서 멈춘다
                route.fulfill(status=r.status, headers=hd, body=body)
            return _rw
        for f, pairs in by.items(): pg.route("**/" + f, make_rw(pairs))
    if route_extra: pg.route(route_extra[0], route_extra[1])
    if mbps:
        cdp = ctx.new_cdp_session(pg); cdp.send("Network.enable")
        cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 60, "downloadThroughput": mbps * 1e6 / 8, "uploadThroughput": 2e6 / 8})
    return ctx, pg, errs, reqs, t0

def opening_frame(pg):
    for f in pg.frames:
        if f != pg.main_frame and "srcdoc" in (f.url or ""): return f
    return None

def flow_first_run(br):
    ctx, pg, errs, reqs, t0 = open_page(br, 390, 844, 2, MBPS)
    pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="commit", timeout=120000)
    pg.wait_for_selector("#tap-gate", state="visible", timeout=120000)
    pg.wait_for_timeout(600)
    t_tap = round((time.time() - t0) * 1000)
    pg.mouse.click(195, 422)
    # 오프닝 출발(오프닝 문서의 첫 애니메이션)까지
    first = None; op = None
    for _ in range(160):
        pg.wait_for_timeout(100)
        op = op or opening_frame(pg)
        if op is None: continue
        try: first = op.evaluate("()=>window.__v237 && window.__v237.first")
        except Exception: first = None
        if first: break
    t_start = round((time.time() - t0) * 1000)
    # 오프닝이 끝날 때까지(약 6.2초) 기다렸다가 L2 · L3
    pg.wait_for_timeout(7000)
    od = None
    try: od = op.evaluate("()=>({ anim: window.__v237.anim, first: window.__v237.first, res: performance.getEntriesByType('resource').map(e => [e.name.split('/').pop(), Math.round(e.responseEnd)]) })")
    except Exception as e: od = {"err": str(e)[:120]}
    game_req = [(t, u.split('/')[-1]) for t, u in reqs if not u.startswith("DONE ") and GAME_RE.search(u)]
    game_before_tap = [x for x in game_req if x[0] <= t_tap]
    used = {n for n, _ in ((od or {}).get("first") or {}).get("imgs") or []}   # 오프닝 문서가 실제로 쓰는 그림(로고 밖 · 이 화면 방향)
    op_done = [t for t, u in reqs if u.startswith("DONE ") and u.split('/')[-1].split('?')[0] in used]
    t_op_done = max(op_done) if op_done else None
    first_game = min((t for t, _ in game_req), default=None)
    ok1 = bool(first) and not game_before_tap and t_op_done is not None and (first_game is None or first_game >= t_op_done - 30)
    ck("L1", "부팅 순서 — 탭 전 경기 그림(구장 · 캐릭터 · fx · 공) 요청 0 · 첫 경기 그림 요청은 오프닝 첫 장면 그림을 다 받은 뒤", ok1,
       json.dumps(dict(tap_ms=t_tap, opening_scene_done_ms=t_op_done, first_game_req_ms=first_game, before_tap=game_before_tap[:5], n_opening=len(op_done)), ensure_ascii=False))
    dims = [t for t, k in (od.get("anim") or []) if k == "dim"] if isinstance(od, dict) else []
    src_ok = {f: ("dataset.drive" in (ROOT / f).read_text(encoding="utf-8", errors="replace")) for f in ("game.html", "opening.html", "build_opening.py")}
    ck("L2", "오프닝 한 번 출발 — 다시 탭하기 전 암전(#dim) 애니메이션 1번(되감기 없음) · 오프닝 원본 세 곳에 같은 출발 조건(data-drive)", len(dims) == 1 and all(src_ok.values()),
       json.dumps(dict(dim_starts=dims[:5], drive_guard=src_ok), ensure_ascii=False))
    f0 = (od or {}).get("first") or {}
    imgs = f0.get("imgs") or []
    logo_done = [t for t, u in reqs if u.startswith("DONE ") and "/ui-logo" in u]
    t_first_wall = (f0["to"] + f0["t"]) - T0_EPOCH[0] if (f0.get("t") is not None and f0.get("to")) else None   # 오프닝 첫 애니메이션(벽시계 · 검사기 t0 기준 ms)
    logo_rel = (min(logo_done) - t_first_wall) if (logo_done and t_first_wall is not None) else None
    ok3 = bool(imgs) and all(v == 1 for _, v in imgs) and (logo_rel is not None and logo_rel <= LOGO_USE_MS)
    ck("L3", f"첫 장면 그림 준비 — 출발 순간 로고 밖 그림 모두 받음 · 로고는 출발 + {LOGO_USE_MS}ms 전에", ok3,
       json.dumps(dict(not_ready=[n for n, v in imgs if v != 1][:6], n=len(imgs), logo_after_start_ms=logo_rel), ensure_ascii=False))
    # 다시 탭 → 로비
    pg.mouse.click(195, 422)
    lob = None; t_lob = None
    for _ in range(150):
        try:
            if pg.evaluate("()=>typeof currentScreen==='function' && currentScreen()==='lobby'"):
                t_lob = round((time.time() - t0) * 1000); lob = pg.evaluate(SAMPLE, "s-lobby"); break
        except Exception: pass
        pg.wait_for_timeout(20)
    ban = [(t, u.split('/')[-1][:24]) for t, u in reqs if "banner-" in u]
    ban_early = bool(ban) and t_lob is not None and all(t < t_lob - 500 for t, _ in ban)   # 배너는 로비가 켜지기 전에(오프닝 동안) 요청됐다
    ck("L4", "로비 — 켜지는 순간 보이는 그림 빈 칸 0 · 배경 그림(배너) 미완료 0 · 배너 요청은 로비가 켜지기 0.5초 전보다 먼저", bool(lob) and lob["n"] > 0 and not lob["blank"] and not lob["err"] and not lob["bgPending"] and ban_early,
       json.dumps(dict(n=(lob or {}).get("n"), blank=(lob or {}).get("blank", [])[:5], err=(lob or {}).get("err", [])[:3], bgPending=(lob or {}).get("bgPending", [])[:5], lobby_ms=t_lob, banner_reqs=ban[:6]), ensure_ascii=False))
    pg.wait_for_timeout(3000)
    for scr in ("deck", "col"):
        pg.evaluate(f"()=>goScreen('{scr}')"); pg.wait_for_timeout(400)
        o = pg.evaluate(SAMPLE, "s-" + scr)
        ck("L5", f"메뉴 {scr} — 들어가 0.4초: 보이는 그림 빈 칸 0 · 배경 그림 미완료 0", bool(o) and o["n"] > 0 and not o["blank"] and not o["err"] and not o["bgPending"],
           json.dumps(dict(n=o.get("n"), blank=o.get("blank", [])[:6], err=o.get("err", [])[:3], bgPending=o.get("bgPending", [])[:6]), ensure_ascii=False))
    ctx.close(); return errs

def flow_game_ready(br):
    held = []
    ctx, pg, errs, reqs, t0 = open_page(br, 390, 844, 2, None, (re.compile(r"/assets/stadium-base-retro\.webp"), lambda route: held.append(route)))
    pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load", timeout=120000); pg.wait_for_timeout(800)
    pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){} G._openingStarted=true;}")
    pg.evaluate(SETUP)
    pg.evaluate("()=>{ G.player.stadium = 'retro'; if(!G.player.ownedStadiums.includes('retro')) G.player.ownedStadiums.push('retro'); G.player.tickets = 9; goScreen('lobby'); startBattle(); return true; }")
    AD = "()=>{ const b = document.querySelector('#flag-wipe .c9-ad-btn'); return !!(b && !b.disabled); }"
    SNAP = "()=>{ const s = STADIUM_IMGS.retro; const ch = Object.values(CHARACTER_IMAGES); return { key: G.player.stadium, stadium: !!(s && s.complete && s.naturalWidth), chars: ch.length, charsOk: ch.filter(im => im.complete && im.naturalWidth).length, t: Math.round(performance.now()) }; }"   # STADIUM 은 경기를 시작할 때 바뀐다 — 장착 구장 그림을 직접 본다(검토 반영)
    t_end = time.time() + HOLD_L6 / 1000; early = None
    while time.time() < t_end:
        if pg.evaluate(AD): early = pg.evaluate(SNAP); break
        pg.wait_for_timeout(100)
    n_held = len(held)
    for r in held:
        try: r.continue_()
        except Exception: pass
    r = early
    if r is None:
        try: pg.wait_for_function(AD, timeout=40000); r = pg.evaluate(SNAP)
        except Exception as e: r = {"err": str(e)[:160]}
    ok = early is None and n_held >= 1 and bool(r.get("stadium")) and r.get("chars", 0) > 0 and r.get("charsOk") == r.get("chars")
    ck("L6", f"경기 그림은 덮개 아래에서 — 구장 요청을 {HOLD_L6}ms 붙잡는 동안 준비 문이 닫혀 있고 · 열리는 순간 장착 구장 · 캐릭터 아틀라스 완성", ok,
       json.dumps(dict(opened_while_held=early is not None, held_requests=n_held, **(r or {})), ensure_ascii=False))
    try:
        pg.click('#flag-wipe .c9-ad-btn'); pg.wait_for_timeout(500)
    except Exception: pass
    ctx.close(); return errs

def flow_retry(br):
    hit = {"fx": 0, "icon": 0}
    def _ab(route):
        u = route.request.url
        k = "fx" if "game-ball.png" in u else "icon"   # v266: fx-homerun 은 더 받지 않는다 — initCanvas 의 같은 C9Load 큐(_q)로 받는 공
        hit[k] += 1
        if hit[k] == 1: route.abort()
        else: route.continue_()
    ctx, pg, errs, reqs, t0 = open_page(br, 390, 844, 2, None, (re.compile(r"/assets/(game-ball\.png|icon-ticket\.png)"), _ab))
    pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load", timeout=120000); pg.wait_for_timeout(800)
    pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){} G._openingStarted=true; goScreen('lobby');}")
    pg.evaluate(SETUP); pg.evaluate("()=>goScreen('lobby')"); pg.wait_for_timeout(4500)
    r = pg.evaluate("""()=>{ const u = new URL(BALL_IMG.src, document.baseURI).href; const ic = [...document.querySelectorAll('#s-lobby img')].find(im => (im.getAttribute('src') || '').indexOf('icon-ticket') >= 0);
      return { fxState: C9Load.state(u), fxOk: !!BALL_IMG_OK && BALL_IMG.complete && BALL_IMG.naturalWidth > 0, icon: ic ? { ok: ic.complete && ic.naturalWidth > 0, retry: ic.dataset.c9retry || null } : null }; }""")
    ok = hit["fx"] >= 2 and hit["icon"] >= 2 and r.get("fxState") == "ok" and r.get("fxOk") and r.get("icon") and r["icon"]["ok"]
    ck("L7", "다시 받기 — 첫 요청을 끊어도 C9Load 그림(경기 공) · DOM <img>(티켓 아이콘)가 다시 받아져 완성", ok, json.dumps(dict(hits=hit, **r), ensure_ascii=False))
    ctx.close(); return errs

def flow_merged(br):
    m = ROOT / "callup-nine-merged.html"
    if not m.exists():
        ck("L9", "합본(파일로 열기) — 합본이 있다", False, "callup-nine-merged.html 없음 — npm run build 뒤에 다시"); return []
    txt = m.read_text(encoding="utf-8", errors="replace")
    fresh = all(k in txt for k in ("function zeroBusy", "function cssUrls", "dataset.drive", "GAME_WAIT_MS"))
    ctx = br.new_context(viewport={"width": 1280, "height": 800}); ctx.add_init_script(INIT)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto(m.as_uri(), wait_until="commit", timeout=180000)
    pg.wait_for_selector("#tap-gate", state="visible", timeout=180000); pg.wait_for_timeout(400)
    pg.mouse.click(640, 400)
    op = None; first = None
    for _ in range(200):
        pg.wait_for_timeout(100)
        op = op or opening_frame(pg)
        if op is None: continue
        try: first = op.evaluate("()=>window.__v237 && window.__v237.first")
        except Exception: first = None
        if first: break
    pg.wait_for_timeout(5000)
    dims = []
    try: dims = [t for t, k in op.evaluate("()=>window.__v237.anim") if k == "dim"]
    except Exception: pass
    ok = fresh and bool(first) and len(dims) == 1 and not errs
    ck("L9", "합본(파일로 열기 · 1280×800) — 지금 소스로 만든 합본 · 게이트 → 탭 → 오프닝 한 번 출발 · 오류 0", ok, json.dumps(dict(fresh=fresh, started=bool(first), dim_starts=dims[:4], errs=errs[:2]), ensure_ascii=False))
    ctx.close(); return errs

def main():
    srv = serve(str(ROOT), PORT)
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=find_chrome(), args=LAUNCH)
        allerrs = []
        if not NEG.on or NEG.m in ("nohold", "selfplay", "nogate", "nolobbywait", "nomenus"): allerrs += flow_first_run(br)
        if not NEG.on or NEG.m == "nogameready": allerrs += flow_game_ready(br)
        if not NEG.on or NEG.m == "noretry": allerrs += flow_retry(br)
        if not NEG.on: allerrs += flow_merged(br)
        if not NEG.on: ck("L8", "자바스크립트 오류 0", not allerrs, str(allerrs[:3]))
        br.close()
    srv.shutdown()
    failed = [f"{k} {n}" for k, n, ok, _ in results if not ok]
    if NEG.on: raise SystemExit(NEG.verdict(failed))
    n_ok = sum(1 for r in results if r[2])
    print(f"\n{'═══ 전부 통과' if not failed else '═══ 실패 있음'} ({n_ok}/{len(results)}) ═══")
    if not results: print("표본 0 — FAIL"); raise SystemExit(1)
    raise SystemExit(0 if not failed else 1)

if __name__ == "__main__": main()
