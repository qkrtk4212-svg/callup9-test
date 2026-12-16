#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""map_compare_v238.py — 신규맵 통합 전후 비교 캡처(게이트 아님 · 보고용 측정)

에셋팩 통합 지침 9절 C: "같은 경기 상태·카메라·배율에서 FHD1920×1080 / QHD2560×1440 각 5시점을 비교한다."
  · 왼쪽 = 납품본 v237(옛 그림) · 오른쪽 = 이번 합본(신규맵) — 둘 다 UI 200%(표시 배율 2), 같은 팬.
  · 5시점은 에셋팩 검수와 같은 목표(옛 그림 안의 정규화 좌표를 화면 가운데로): 기본 · 내야[.5,.61] · 좌석 왼쪽[.16,.55] · 좌석 오른쪽[.84,.55] · 외야[.5,.27].
    v237 은 옛 그림 끝에서 팬이 멈춘다 — 그 멈춘 자리를 그대로 새 빌드에 넣어 같은 카메라로 찍는다.
  · 덧붙여 새 빌드만: 최대 축소(월드 전체) · 네 모서리 팬(외곽 탐색) · 폰 390×844 기본/최대 축소.
  · 두 빌드의 화면 위 옛 그림 자리(왼쪽 · 위 · 축척)와 표시 배율 차이를 숫자로 같이 적는다(compare.json).
사용:  python verify/map_compare_v238.py [출력 폴더] [port]      (기본 verify/v238-compare)
"""
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
import json, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "verify"))
from _chrome import find_chrome
from _game_harness import serve, enter_game
from playwright.sync_api import sync_playwright

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "verify" / "v238-compare"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8946
V237 = ROOT.parent / "release" / "callup-nine-v237.html"
KEYS = ["empty", "town", "school", "pro", "retro", "dome", "paradise"]
NAMES = {"empty": "공터", "town": "동네 야구장", "school": "학교 야구장", "pro": "프로 경기장", "retro": "복고풍 경기장(청춘)", "dome": "돔 구장", "paradise": "베이스볼 파라다이스"}
VIEWS = [("default", None), ("infield", (0.5, 0.61)), ("left_stands", (0.16, 0.55)), ("right_stands", (0.84, 0.55)), ("outfield", (0.5, 0.27))]
VIEW_KO = {"default": "기본", "infield": "내야", "left_stands": "좌석 왼쪽", "right_stands": "좌석 오른쪽", "outfield": "외야"}
SIZES = [("fhd", 1920, 1080, 1), ("qhd", 2560, 1440, 1)]
LAUNCH = ["--no-sandbox", "--ignore-gpu-blocklist", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required"]

SWITCH = r"""async (k)=>{ G.player.stadium = k; if(!G.player.ownedStadiums.includes(k)) G.player.ownedStadiums.push(k);
  applyStadiumConfig(k); refitField();
  if(typeof C9Maps !== 'undefined'){ const ok = await C9Maps.want(k, 1); if(ok && C9Maps._fill) await C9Maps._fill(); return ok; }
  const t0 = performance.now(); while(!(STADIUM && STADIUM.complete && STADIUM.naturalWidth) && performance.now() - t0 < 20000) await new Promise(r => setTimeout(r, 50)); return true; }"""
ZOOM = r"""async (u)=>{ if(u === 'ui200') u = 2 / idleZoom(); if(u === 'min') u = 0.01;
  _uzSmooth = false; userPanX = 0; userPanY = 0; _uzWanted = u; _uzTarget = u; applyUserZoom(u); resetCamera();
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(r))));
  _uzTarget = Math.max(_zoomMinDyn, Math.min(ZOOM_MAX, u)); applyUserZoom(u);
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); return userZoom; }"""
GEO = r"""()=>{ window.__viewDiag = true; const vs = window.__viewState || {}; return { view: vs.view, cv: [cvW, vs.visH], bg: [BG_W, BG_H],
  L: (vs.bgL != null) ? vs.bgL : vs.mapL, T: (vs.bgT != null) ? vs.bgT : vs.mapT, K: (vs.bgK != null) ? vs.bgK : (vs.mapR - vs.mapL) / BG_W, wide: !!vs.wide }; }"""
NUDGE = r"""async (d)=>{ userPanX += d[0]; userPanY += d[1]; await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(r)))); return [userPanX, userPanY]; }"""
PANTO = r"""async (dir)=>{ const lim = panLimits(); userPanX = dir[0] * lim.x; userPanY = dir[1] * lim.y; await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); return true; }"""

def geo(pg):
    pg.evaluate("()=>{ window.__viewDiag = true; }"); g = None
    for _ in range(300):                     # 경기 화면이 처음 그려지기 전에는 자리 값이 없다 — 나올 때까지(최대 15초)
        pg.wait_for_timeout(50); g = pg.evaluate(GEO)
        if g.get("L") is not None and g.get("T") is not None and g.get("K") is not None: break
    return g
def aim(pg, target):
    """옛 그림 안의 정규화 좌표를 화면 가운데로(빌드가 허용하는 데까지)."""
    for _ in range(3):
        g = geo(pg)
        dx = g["cv"][0] / 2 - (g["L"] + target[0] * g["bg"][0] * g["K"]); dy = g["cv"][1] / 2 - (g["T"] + target[1] * g["bg"][1] * g["K"])
        pg.evaluate(NUDGE, [dx, dy]); pg.wait_for_timeout(80)
    return geo(pg)
def match(pg, want):
    """다른 빌드가 멈춘 자리(옛 그림의 화면 위 왼쪽 · 위)에 맞춘다."""
    for _ in range(3):
        g = geo(pg); pg.evaluate(NUDGE, [want["L"] - g["L"], want["T"] - g["T"]]); pg.wait_for_timeout(80)
    return geo(pg)
def shot(pg, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    h = pg.evaluate_handle("()=>ctx.canvas"); h.as_element().screenshot(path=str(path), type="jpeg", quality=92)
def open_game(br, port, page, vw, vh, dsf):
    ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf); pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto(f"http://127.0.0.1:{port}/{page}", wait_until="load", timeout=240000); pg.wait_for_timeout(1200)
    pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){} G._openingStarted=true;}")
    ok = enter_game(pg, 90000); pg.wait_for_timeout(1500)
    return ctx, pg, errs, ok

def main():
    t0 = time.time(); OUT.mkdir(parents=True, exist_ok=True)
    srv = serve(str(ROOT), PORT); srv2 = serve(str(V237.parent), PORT + 1)
    rec = []; allerrs = []
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=find_chrome(), args=LAUNCH)
        for tag, vw, vh, dsf in SIZES:
            pos = {}
            ctx, pg, errs, ok = open_game(br, PORT + 1, V237.name, vw, vh, dsf)
            for k in KEYS:
                pg.evaluate(SWITCH, k)
                for v, tgt in VIEWS:
                    pg.evaluate(ZOOM, "ui200"); pg.wait_for_timeout(120)
                    g = aim(pg, tgt) if tgt else geo(pg)
                    pos[(k, v)] = g; shot(pg, OUT / k / tag / f"{v}_v237.jpg")
            allerrs += errs; ctx.close()
            ctx, pg, errs, ok = open_game(br, PORT, "callup-nine-merged.html", vw, vh, dsf)
            for k in KEYS:
                ready = pg.evaluate(SWITCH, k)
                for v, tgt in VIEWS:
                    pg.evaluate(ZOOM, "ui200"); pg.wait_for_timeout(120)
                    a = pos[(k, v)]; g = match(pg, a) if tgt else geo(pg)
                    shot(pg, OUT / k / tag / f"{v}_v238.jpg")
                    rec.append(dict(map=k, size=tag, view=v, ready=bool(ready), wide=g["wide"], view237=a["view"], view238=g["view"], dL=round(g["L"] - a["L"], 3), dT=round(g["T"] - a["T"], 3), dK=g["K"] - a["K"]))
                # 새 빌드만 — 외곽 탐색
                pg.evaluate(ZOOM, "min"); pg.wait_for_timeout(200); shot(pg, OUT / k / tag / "whole_v238.jpg")
                pg.evaluate(ZOOM, 1)
                for nm, d in (("corner_lt", (1, 1)), ("corner_rt", (-1, 1)), ("corner_lb", (1, -1)), ("corner_rb", (-1, -1))):
                    pg.evaluate(PANTO, list(d)); pg.wait_for_timeout(350); shot(pg, OUT / k / tag / f"{nm}_v238.jpg")
                pg.evaluate(ZOOM, 1)
            allerrs += errs; ctx.close()
            print(f"  {tag} 끝 — {time.time() - t0:.0f}s", flush=True)
        # 폰
        ctx, pg, errs, ok = open_game(br, PORT, "callup-nine-merged.html", 390, 844, 3)
        for k in KEYS:
            pg.evaluate(SWITCH, k); pg.evaluate(ZOOM, 1); pg.wait_for_timeout(200)
            pg.screenshot(path=str(OUT / k / "phone_default_v238.jpg"), type="jpeg", quality=90)
            pg.evaluate(ZOOM, "min"); pg.wait_for_timeout(200)
            pg.screenshot(path=str(OUT / k / "phone_whole_v238.jpg"), type="jpeg", quality=90)
        allerrs += errs; ctx.close(); br.close()
    srv.shutdown(); srv2.shutdown()
    worst = dict(dL=max(abs(r["dL"]) for r in rec), dT=max(abs(r["dT"]) for r in rec), dK=max(abs(r["dK"]) for r in rec), dView=max(abs(r["view237"] - r["view238"]) for r in rec))
    (OUT / "compare.json").write_text(json.dumps(dict(pairs=len(rec), worst=worst, errors=allerrs, rows=rec), ensure_ascii=False, indent=1), encoding="utf-8")
    # 한 장으로 보는 목록
    H = ["<!doctype html><meta charset=utf-8><title>콜업나인 v238 신규맵 전후 비교</title>",
         "<style>body{font:14px/1.5 system-ui,sans-serif;background:#111;color:#eee;margin:16px}h2{margin:28px 0 6px}h3{margin:14px 0 4px;font-weight:600;color:#bbb}.p{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:10px}.q{display:grid;grid-template-columns:repeat(5,1fr);gap:6px}img{width:100%;display:block;background:#000}small{color:#999}</style>",
         f"<h1>콜업나인 v238 — 신규맵 전후 비교</h1><p>왼쪽 v237(옛 그림) · 오른쪽 v238(신규맵) · UI 200% · 같은 카메라. 쌍 {len(rec)} · 화면 위 옛 그림 자리 차이 최대 {worst['dL']:.2f} / {worst['dT']:.2f} px(백버퍼) · 표시 배율 차이 최대 {worst['dView']:.6f}</p>"]
    for k in KEYS:
        H.append(f"<h2>{NAMES[k]} <small>{k}</small></h2>")
        for tag, vw, vh, _ in SIZES:
            for v, _t in VIEWS:
                H.append(f"<h3>{tag.upper()} {vw}×{vh} · {VIEW_KO[v]}</h3><div class=p><img loading=lazy src='{k}/{tag}/{v}_v237.jpg'><img loading=lazy src='{k}/{tag}/{v}_v238.jpg'></div>")
            H.append(f"<h3>{tag.upper()} · v238 만 — 최대 축소(월드 전체) · 네 모서리</h3><div class=q>" + "".join(f"<img loading=lazy src='{k}/{tag}/{n}_v238.jpg'>" for n in ("whole", "corner_lt", "corner_rt", "corner_lb", "corner_rb")) + "</div>")
        H.append(f"<h3>폰 390×844 — 기본 · 최대 축소</h3><div class=q><img loading=lazy src='{k}/phone_default_v238.jpg'><img loading=lazy src='{k}/phone_whole_v238.jpg'></div>")
    (OUT / "index.html").write_text("\n".join(H), encoding="utf-8")
    print(f"쌍 {len(rec)} · 최악 {worst} · 오류 {len(allerrs)} · {time.time() - t0:.0f}s → {OUT}")
    raise SystemExit(0 if (len(rec) == 70 and not allerrs) else 1)

if __name__ == "__main__": main()
