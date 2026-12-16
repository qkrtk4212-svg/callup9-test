#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v236.py — v236 [사용자 지시 27차] 대전 준비 첫 실행 끊김 — 빛줄기 띠를 미리(src/17-faceoff-fx.js).

  27차(2026-10-22): "플레이볼 등장씬에 슬로우가 걸림. 최초 실행 시 로딩 지연으로 게임 퀄리티 저하. 사전에 로딩하여 지연이 없도록 할 것"
  원인(실제 GPU · 새 프로필 실측 — scratch perf236): 첫 판에서만 VS → PLAY BALL 모으기(charge) 첫 프레임이 95~147ms 멈췄다. 빛줄기 그림을 그때 처음 써서
  그림 전체(2000×667)를 읽어 줄기 띠를 찾았다(픽셀 읽기 + 디코드 24ms + GC — 크롬 추적의 RunMicrotasks 147ms). 둘째 판부터는 캐시라 없었다.
  v236: 띠를 미리 적어 두고(같은 셈) 자르기는 createImageBitmap(주 스레드 밖) — 로비 미리 받기와 깃발이 덮은 동안(준비 문) 끝낸다.

검사(이 검증기의 표 — 제품의 FO_STREAM_BAND 를 기대값으로 쓰지 않는다: 아래 BAND 가 그림을 읽어 셈한 값 · PIL 로 따로 확인):
  U1 띠 표 = 실제 그림 — 페이지에서 두 빛줄기 그림을 읽어(예전 cropTex 의 셈 그대로 — 8열마다 알파 합 > 폭/8 × 6 인 행 · 위아래 6px) 나온 띠가
     이 검증기의 BAND 와 같고, 제품 표(FaceoffFX._band.table)와 같다(그림이 바뀌면 표가 낡는다 — 그때 이 검사가 운다) · 그림 크기 = 표 크기(표 경로를 탄다).
  U2 그림은 그대로 — 제품의 자르기(createImageBitmap) 결과와 예전 방식(캔버스에 띠를 1:1 로 옮겨 그림)의 픽셀이 같다(두 쪽 · 차 최대 ≤ 1 — 미리곱 알파 반올림).
  U3 모으기 전에 준비 — 새 페이지에서 대전 → 등장(entrance)이 시작되는 순간 두 빛줄기 텍스처가 이미 준비(ImageBitmap) · 모으기(charge) 첫 표본에서도.
     ① 로비 미리 받기 경로(폰 390×844) ② 로비 미리 받기를 끈 경로(가로 PC 1280×800 — 깃발이 덮은 동안 preload 가 준비).
  U4 등장 뒤 무거운 일 0 — 같은 흐름에서 제품의 빛줄기 자르기(cropTex)가 부른 createImageBitmap 은 모두 등장 전(상태 '' · pre)이고,
     빛줄기 띠를 찾는 픽셀 읽기(getImageData — scanBand · cropTex 에서)는 한 번도 없다(표 경로).
  U5 자바스크립트 오류 0(pageerror + 17-faceoff-fx 의 console.error).
  U6 GPU 미리 쓰기 — 같은 흐름에서 깃발이 덮은 동안(pre) 두 캔버스 불투명도가 .001 이 되었다가(보이지 않게) 등장 전에 '' 로 돌아오고,
     그 사이 뒤 캔버스에 실제로 그림이 있었다(1/4 로 읽어 알파 > 0 인 픽셀 ≥ 50 — 빈 캔버스로 통과하지 않게) · 등장 시작 때 불투명도 ''.
     (실측: 띠를 미리 자른 뒤에도 첫 판 모으기 첫 프레임 58~66ms(스크립트 없음 — GPU 첫 사용) → 미리 쓰기 뒤 첫 판 등장 구간 최대 16.9~17ms)
  (빛줄기가 흐르는지 · 얼굴 보호 · 섬광 · PLAY BALL 은 verify_v235 V5 · V6 · V7 · V4 가 본다 — 이 판은 그 그림을 바꾸지 않았다)
음성 대조 V236_NEGCTRL: cropshift(제품 표의 청 띠를 2px 내린다 — U1 · U2) · lazytex(미리 자르기를 뺀 예전 흐름 — 소스에서 preload · warm 의 prepStreams 를 잘라낸다 — U3 · U4)
  · bandmiss(제품 표의 청 크기를 틀리게 — 띠를 다시 읽는다 — U4) · nowarmgpu(소스의 preload 에서 warmGPU() 호출을 잘라낸다 — U6).
사용: python verify/verify_v236.py [port]"""
import sys, json
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "verify"))
from _chrome import find_chrome
from _game_harness import serve, SETUP
from _negctrl import Control
from playwright.sync_api import sync_playwright

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8986
LAUNCH = ["--no-sandbox", "--ignore-gpu-blocklist", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
# ── 이 검증기의 표: 빛줄기 그림(2000×667)의 줄기 띠 [y0, y1) — 예전 cropTex 셈 · PIL 알파로 따로 셈해 같음(2026-10-22) ──
BAND = {"blue": (2000, 667, 219, 430), "red": (2000, 667, 229, 432)}
CROP_DIFF_MAX = 1

NEG = Control("V236", {
    "cropshift": "제품 표의 청 띠를 2px 내린다(FaceoffFX._band.table.blue.y0/y1 += 2) — U1 · U2 가 울어야 한다",
    "lazytex": "v235 흐름(소스의 preload · warm 에서 prepStreams 와 warmGPU 를 잘라낸다 — 모으기 첫 프레임에 자른다) — U3 · U4 가 울어야 한다",
    "bandmiss": "제품 표의 청 크기를 틀리게(w = 1999 — 띠를 픽셀로 다시 읽는다) — U4 가 울어야 한다",
    "nowarmgpu": "GPU 미리 쓰기를 뺀다(소스의 preload 에서 warmGPU() 호출을 잘라낸다) — U6 이 울어야 한다",
})
WANT = {"cropshift": ("U1", "U2"), "lazytex": ("U3", "U4"), "bandmiss": ("U4",), "nowarmgpu": ("U6",)}
if NEG.on and NEG.m in WANT: NEG.expects(*WANT[NEG.m])
PRE_JS = {
    "cropshift": "(()=>{ const t = FaceoffFX._band.table.blue; t.y0 += 2; t.y1 += 2; })()",
    "bandmiss": "(()=>{ FaceoffFX._band.table.blue.w = 1999; })()",
}
# lazytex = v235 흐름 그대로(미리 자르기도 · GPU 미리 쓰기도 없다 — 미리 쓰기의 drawStream 이 덮인 동안 자르기를 걸어 버리므로 같이 뺀다)
LAZY_CUTS = ["...stageUrls().map(loadImg), prepStreams()])", "Promise.all(L.map(loadImg)).then(prepStreams);", "if(SCR && state === 'pre' && running) warmGPU();"]
LAZY_REPL = ["...stageUrls().map(loadImg)])", "Promise.all(L.map(loadImg));", "if(SCR && state === 'pre' && running) void 0;"]
WARM_CUTS, WARM_REPL = ["if(SCR && state === 'pre' && running) warmGPU();"], ["if(SCR && state === 'pre' && running) void 0;"]

# 문서보다 먼저(init) — 제품의 빛줄기 자르기 · 띠 읽기 호출을 그때의 대전 준비 상태와 함께 적는다(함수 이름으로 — 합본에서도)
SPY_JS = r"""(()=>{ const L = window.__v236 = { cib: [], gid: [] };
  const st = () => { const s = document.getElementById('s-faceoff'); return s ? (s.dataset.fx || '') : '-'; };
  const oc = window.createImageBitmap; if(oc) window.createImageBitmap = function(...a){ const k = String(new Error().stack || ''); if(/cropTex/.test(k)) L.cib.push([Math.round(performance.now()), st()]); return oc.apply(this, a); };
  const og = CanvasRenderingContext2D.prototype.getImageData;
  CanvasRenderingContext2D.prototype.getImageData = function(...a){ const k = String(new Error().stack || ''); if(/scanBand|cropTex/.test(k)) L.gid.push([Math.round(performance.now()), st()]); return og.apply(this, a); };
})()"""

results = []
def ck(key, name, ok, det=""):
    results.append((key, name, bool(ok), det)); print(f"  {'✅' if ok else '❌'} {key} {name}" + (f" — {det}" if det else ""))

def open_page(br, vw, vh, dsf, pre=None, lazy=False, nowarm=False):
    ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf)
    ctx.add_init_script(SPY_JS)
    pg = ctx.new_page(); errs = []
    if lazy or nowarm:
        def _rw(route):
            r = route.fetch(); body = r.text()
            for a, b in (zip(LAZY_CUTS, LAZY_REPL) if lazy else zip(WARM_CUTS, WARM_REPL)):
                if a in body: body = body.replace(a, b)
                else: NEG.stale.append("잘라낼 계약 문자열이 소스에 없다: " + a[:60])
            route.fulfill(response=r, body=body)
        pg.route("**/src/17-faceoff-fx.js", _rw)
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append("console.error: " + m.text[:160]) if (m.type == "error" and "17-faceoff-fx" in str((m.location or {}).get("url", ""))) else None)
    pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(1200)
    pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){} G._openingStarted=true;}")
    if NEG.on and NEG.m in PRE_JS: pg.evaluate("()=>" + PRE_JS[NEG.m])
    for js in (pre or []): pg.evaluate("()=>" + js)
    return ctx, pg, errs

# 대전 한 판 — 20ms 마다 상태가 바뀐 순간과 그때의 텍스처 상태
FLOW_JS = r"""()=>new Promise(res=>{ const sc = document.getElementById('s-faceoff'), log = []; let last = ''; const W = window.__warm = { ev: [], lit: -1, entOp: null };
  const sm = document.createElement('canvas'), sx = sm.getContext('2d', { willReadFrequently: true });
  new MutationObserver(ms => { for(const m of ms){ const t = m.target; if(!t.classList || !t.classList.contains('fo3-fxb')) continue; const op = t.style.opacity;
      W.ev.push([op, sc.dataset.fx || '']);
      if(op !== '' && parseFloat(op) <= .001) requestAnimationFrame(() => { if(!t.width) return; sm.width = Math.max(1, t.width >> 2); sm.height = Math.max(1, t.height >> 2); sx.clearRect(0, 0, sm.width, sm.height); sx.drawImage(t, 0, 0, sm.width, sm.height);
        const d = sx.getImageData(0, 0, sm.width, sm.height).data; let n = 0; for(let i = 3; i < d.length; i += 4) if(d[i] > 0) n++; W.lit = Math.max(W.lit, n); }); } })
    .observe(document.body, { subtree: true, attributes: true, attributeFilter: ['style'] });
  const iv = setInterval(()=>{ const fx = sc.dataset.fx || ''; if(fx !== last){ log.push([fx, JSON.stringify(FaceoffFX._tex())]); last = fx;
      if(fx === 'entrance'){ const c = sc.querySelector('.fo3-fxb'); W.entOp = c ? c.style.opacity : null; } }
    if(fx === 'idle'){ clearInterval(iv); setTimeout(()=>res(log), 400); } }, 20);
  setTimeout(()=>{ clearInterval(iv); res(log); }, 40000);
  startBattle();
  const ad = setInterval(()=>{ const b = document.querySelector('#flag-wipe .c9-ad-btn'); if(b && !b.disabled){ clearInterval(ad); b.click(); } }, 50); })"""

def ready(t): return isinstance(t, list) and len(t) == 3 and t[2] == 'ImageBitmap'

def run_flow(br, vw, vh, dsf, warm, label):
    pre = [] if warm else ["(()=>{ window.faceoffWarm = function(){}; })()"]
    ctx, pg, errs = open_page(br, vw, vh, dsf, pre=pre, lazy=NEG.is_('lazytex'), nowarm=NEG.is_('nowarmgpu'))
    pg.evaluate("()=>goScreen('lobby')"); pg.wait_for_timeout(200); pg.evaluate(SETUP)
    pg.evaluate("()=>{ G.player.tickets = 9; goScreen('lobby'); }")
    if warm:
        try: pg.wait_for_function("()=>FlagWipe.ready.length === FlagWipe.designs.length", timeout=25000)
        except Exception: pass
        pg.wait_for_timeout(500)
    else: pg.wait_for_timeout(400)
    tex_lobby = pg.evaluate("()=>FaceoffFX._tex()")
    log = pg.evaluate(FLOW_JS)
    spy = pg.evaluate("()=>window.__v236"); wm = pg.evaluate("()=>window.__warm")
    st = {fx: json.loads(t) for fx, t in log}
    ent, chg = st.get('entrance'), st.get('charge')
    ok3 = bool(ent) and bool(chg) and ready(ent.get('blue')) and ready(ent.get('red')) and ready(chg.get('blue')) and ready(chg.get('red')) and 'idle' in st
    ck("U3", f"모으기 전에 준비 — {label}: 등장 시작 · 모으기 첫 표본에 두 빛줄기 텍스처가 ImageBitmap", ok3,
       json.dumps(dict(lobby=tex_lobby, entrance=ent, charge=chg, states=[fx for fx, _ in log]), ensure_ascii=False))
    late = [c for c in spy['cib'] if c[1] not in ('', '-', 'pre')]
    ok4 = bool(spy['cib']) and not late and not spy['gid']
    ck("U4", f"등장 뒤 무거운 일 0 — {label}: 빛줄기 자르기(createImageBitmap {len(spy['cib'])}회)는 모두 등장 전 · 띠 픽셀 읽기 0", ok4,
       json.dumps(dict(cib=spy['cib'][:6], late=late[:4], gid=spy['gid'][:4]), ensure_ascii=False))
    ev = wm['ev']; i_on = next((i for i, e in enumerate(ev) if e[0] not in ('', None) and float(e[0]) <= .001), None)
    on_pre = i_on is not None and ev[i_on][1] == 'pre'
    off_pre = i_on is not None and any(e[0] == '' and e[1] == 'pre' for e in ev[i_on + 1:])
    ok6 = on_pre and off_pre and wm['lit'] >= 50 and wm['entOp'] == ''
    ck("U6", f"GPU 미리 쓰기 — {label}: 덮인 동안 불투명도 .001 → 등장 전 '' · 그 사이 뒤 캔버스에 그림(알파>0 ≥ 50) · 등장 시작 때 ''", ok6,
       json.dumps(dict(ev=ev[:8], lit=wm['lit'], entOp=wm['entOp']), ensure_ascii=False))
    ctx.close(); return errs

BAND_JS = r"""async ()=>{ const out = {};
  for(const side of ['blue', 'red']){ const im = new Image(); im.src = FO_STREAM[side]; await im.decode();
    const w = im.naturalWidth, h = im.naturalHeight, c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0);
    const d = x.getImageData(0, 0, w, h).data; let y0 = h, y1 = 0;
    for(let y = 0; y < h; y++){ let s = 0; for(let i = 0; i < w; i += 8) s += d[(y * w + i) * 4 + 3]; if(s > w / 8 * 6){ y0 = Math.min(y0, y); y1 = Math.max(y1, y); } }
    y0 = Math.max(0, y0 - 6); y1 = Math.min(h, y1 + 6);
    const t = FaceoffFX._band.table[side];
    /* U2 — 제품 자르기 vs 예전 방식(캔버스 1:1) */
    const prod = await FaceoffFX._band.crop(im, side), hh = Math.max(8, Math.round(y1 - y0));
    const ref = document.createElement('canvas'); ref.width = w; ref.height = hh; const rx = ref.getContext('2d', { willReadFrequently: true }); rx.drawImage(im, 0, y0, w, hh, 0, 0, w, hh);
    const rd = rx.getImageData(0, 0, w, hh).data;
    const pc = document.createElement('canvas'); pc.width = prod.width; pc.height = prod.height; const px = pc.getContext('2d', { willReadFrequently: true }); px.drawImage(prod, 0, 0);
    let diff = -1, lit = 0;
    if(prod.width === w && prod.height === hh){ const pd = px.getImageData(0, 0, w, hh).data; diff = 0; for(let i = 0; i < pd.length; i++){ const q = Math.abs(pd[i] - rd[i]); if(q > diff) diff = q; } for(let i = 3; i < rd.length; i += 4) if(rd[i] > 40) lit++; }
    out[side] = { w, h, scan: [y0, y1], table: [t.w, t.h, t.y0, t.y1], prod: [prod.width, prod.height, prod.constructor.name], diff, lit };
  }
  return out; }"""

def main():
    srv = serve(str(ROOT), PORT)
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=find_chrome(), args=LAUNCH)
        allerrs = []
        if not NEG.on or NEG.m == 'cropshift':
            ctx, pg, errs = open_page(br, 390, 844, 2)
            b = pg.evaluate(BAND_JS)
            for side in ('blue', 'red'):
                r = b[side]; W, H, Y0, Y1 = BAND[side]
                ck("U1", f"띠 표 = 실제 그림 — {side}: 그림을 읽은 띠 = 이 검증기 표 = 제품 표 · 그림 크기 = 표 크기",
                   r['w'] == W and r['h'] == H and r['scan'] == [Y0, Y1] and r['table'] == [W, H, Y0, Y1], json.dumps(r, ensure_ascii=False))
                ck("U2", f"그림은 그대로 — {side}: 제품 자르기(ImageBitmap) = 예전 캔버스 자르기(차 최대 ≤ {CROP_DIFF_MAX} · 빛 있는 픽셀 ≥ 10000)",
                   r['prod'][2] == 'ImageBitmap' and 0 <= r['diff'] <= CROP_DIFF_MAX and r['lit'] >= 10000, json.dumps(r, ensure_ascii=False))
            allerrs += errs; ctx.close()
        if not NEG.on or NEG.m in ('lazytex', 'bandmiss', 'nowarmgpu'):
            allerrs += run_flow(br, 390, 844, 2, True, "① 로비 미리 받기 · 폰 390×844")
            if not (NEG.is_('bandmiss') or NEG.is_('nowarmgpu')): allerrs += run_flow(br, 1280, 800, 1, False, "② 미리 받기 끔(덮인 동안 preload) · 가로 PC 1280×800")
        if not NEG.on:
            ck("U5", "자바스크립트 오류 0", not allerrs, str(allerrs[:3]))
        br.close()
    srv.shutdown()
    failed = [f"{k} {n}" for k, n, ok, _ in results if not ok]
    if NEG.on: raise SystemExit(NEG.verdict(failed))
    n_ok = sum(1 for r in results if r[2])
    print(f"\n{'═══ 전부 통과' if not failed else '═══ 실패 있음'} ({n_ok}/{len(results)}) ═══")
    if not results: print("표본 0 — FAIL"); raise SystemExit(1)
    raise SystemExit(0 if not failed else 1)

if __name__ == "__main__": main()
