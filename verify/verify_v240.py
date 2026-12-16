#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v240.py — 구장 원본 비율 · 축소 범위 · 구장 썸네일 · 우편함 배지 (v240)

[사용자 지시 31차]
  ① "상점에서 구장별 썸네일이 너무 우글거린다. 이미지가 깨지지 않는 구장용 썸네일을 따로 만들어서 해결할 것."
  ② "우편함의 새 메시지 숫자와 동그라미 정렬이 맞지 않음."
  ③ "맵들은 전체적으로 제공된 맵의 풀데이터를 사용할 것. 경기 중 축소해도 구장 주변 조금 밖에 안 보임."
  ④ "공터 맵은 왜 … 상하가 눌린 형태의 맵이 나오는가? 원본대로 고화질 대화면으로 나올 것."

무엇을 보는가
  S  파일 · 등록 정보(브라우저 불필요)
     S1 원본 비율 — 일곱 맵의 변환 t 가 균등 배율(scaleX = scaleY) · packT = 에셋팩 등록값 그대로 · t = '세로만 틀 가운데 기준으로 편 것'(검사기가 따로 계산) · fy = scaleX ÷ scaleY
     S2 기본 그림 = 원본 비율 — 문서 안 기본 그림(assets/stadium-base-*)의 바깥 고리가 월드 전체보기를 **t 로** 옮긴 것과 같다 ·
        같은 자리를 packT(눌린 변환)로 옮기면 크게 다르다(측정기 자기점검 — 눌린 그림과 편 그림을 가른다)
     S3 썸네일 파일 — 맵마다 84×64 의 1 · 2 · 3배 · manifest 의 sha256 그대로 · 내용 = 기본 그림 가운데(84:64)를 LANCZOS 로 줄인 것
     S4 합본 — v240 · 썸네일 21장이 문서 안 · 썸네일 자리에 기본 그림을 넣는 옛 식이 소스에 없다
  G  경기 화면의 기하(개발본 · 폰 390×844@3 · PC 1280×800 · 7맵)
     G1 그림이 눌리지 않는다 — 월드 판을 화면에 가로 · 세로 같은 배율로 그린다(정사각 → 정사각) · 내부 층은 등록된 월드 사각형의 비율 그대로
     G2 선수는 그림 위 같은 자리 — 홈 · 1 · 2 · 3루 · 마운드 · 야수 9명의 **월드 좌표**가 'v237 보정 표 + 에셋팩 등록값'으로 계산한 자리와 같다
        (그림을 편 만큼 경기 좌표가 따라갔다 — 베이스 위에 선다)
     G3 선수 크기 — 선수 · 공 크기의 기준 배율(vS ÷ bgScale)이 표의 √(sclX·sclY) 그대로다(그림을 폈다고 선수가 커지지 않는다)
     G4 맵 폴더 없이(기본 그림) — 같은 G1 · G2 가 기본 그림 한 장으로도 성립한다
     F1 기본 시점에 수비 대형이 다 들어온다 — 야수 9명 · 타석의 발이 보이는 경기 영역 안 · 깊이(홈 − 중견수) ≤ 기준 높이의 56% ·
        우익수 머리가 HUD 아래(세로로 길어진 맵 포함 · 폰 · PC · 1920)
  Z  축소 범위(폰 · PC · 1920 · 7맵)
     Z1 최대 축소 = 월드 끝까지 — 화면에서 월드가 정사각이고, 한 축은 월드 전체가 · 다른 축은 화면 비율만큼(빈 곳 금지 계약에서 가능한 최대) 보인다
  T  구장 썸네일(상점 · 화면 밀도 1 · 1.5 · 2 · 3)
     T1 전용 썸네일 — 일곱 칸의 배경이 등록된 썸네일이고(기본 그림 아님) · 원본 픽셀 ÷ 화면 픽셀이 1 ~ 1.5배(예전 12 ~ 30배)
     T2 다시 줄이지 않는다 — 화면에 찍힌 픽셀이 썸네일 파일의 픽셀과 같다(밀도 1 · 3)
  B  우편함 배지(로비 · 밀도 1 · 2 · 3 · 숫자 1 · 3 · 7 · 12 · 99+)
     B1 숫자가 동그라미 한가운데 — 글꼴이 바로 서 있고(기울임 아님) · 숫자 외곽 상자의 중심이 배지 중심에서 max(0.5 CSS px, 물리 1px) 안 · hidden 이면 안 보인다
  P  합본(HTTP) — 합본으로 공터 경기: G1 · G2 성립 · 맵 준비 · 오류 0
  E  자바스크립트 오류 0

음성 대조(V240_NEGCTRL):
  packt(공터의 변환을 에셋팩 등록값으로 되돌린다 → Z1) · nofy(경기 좌표의 세로 보정을 끈다 → G2) · bigspr(선수 크기 기준에 세로 보정을 태운다 → G3) ·
  squashdraw(월드 판을 세로 0.66배로 그린다 → G1) · nofith(기본 배율이 세로 보정 전의 깊이로 계산된다 → F1) · oldthumb(썸네일 자리에 기본 그림 → T1) ·
  thumbcover(썸네일을 상자에 맞춰 다시 줄인다 → T2) · italic(배지 글꼴을 세우지 않는다 → B1)
환경변수: V240_ONLY=S,G,Z,T,B,P (쉼표 — 일부만) · V240_OUT=<측정 JSON 경로> · C9_MAP_PACK=<에셋팩 폴더>
사용:  python verify/verify_v240.py [port]
"""
import io, math, sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
import hashlib, json, os, re, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "verify"))
from _chrome import find_chrome
from _game_harness import serve, enter_game
from _negctrl import Control
from playwright.sync_api import sync_playwright

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8940
LAUNCH = ["--no-sandbox", "--ignore-gpu-blocklist", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required"]
KEYS = ["empty", "town", "school", "pro", "retro", "dome", "paradise"]
PACK = Path(os.environ.get("C9_MAP_PACK", r"C:\CALLUP9_CHARACTER\deliverables\CALLUP9_Map_AssetPack_v1.0.0"))
ONLY = set(x.strip().upper() for x in os.environ.get("V240_ONLY", "").split(",") if x.strip())
OUT = os.environ.get("V240_OUT", "")
MEAS = {}
WORLD = 3072
THUMB = (84, 64)

# v237 의 구장 보정 표(src/06-render.js STADIUMS — 이 표는 v240 에서도 고치지 않는다). 검사기가 따로 들고 있어야 표가 바뀐 것도 잡는다.
#   key: (W, H, plateX, plateY, sclX, sclY)
TABLE237 = {
    "empty": (1000, 1000, 500, 605, 1.56, 1.41), "town": (1000, 1000, 501, 724, 2.958, 3.145), "school": (1000, 1000, 500, 685, 2.052, 2.349),
    "pro": (1254, 1254, 626, 826, 2.795, 2.795), "retro": (2508, 2508, 1250, 1515, 4.30, 3.98), "dome": (2508, 2508, 1264, 1817, 6.365, 5.277),
    "paradise": (2508, 2508, 1255, 1458, 3.12, 3.08),
}
# 에셋팩 map_registry.json 의 worldToOriginalImage(에셋팩이 이 기계에 없을 때의 대조 값) — [scaleX, scaleY, translateX, translateY]
PACKT = {
    "empty": [0.7063365346162793, 0.4660423568356808, -584.2734235522803, -199.29851968137643],
    "town": [1.092274571007913, 1.202036360250439, -1176.5725539379823, -1398.828272445529],
    "school": [0.78125, 0.78125, -700.0, -700.0], "pro": [1.029296875, 1.029296875, -954.0, -954.0],
    "retro": [1.7128630705394192, 1.6599999999999997, -1380.957676348548, -1300.3599999999997],
    "dome": [1.7578125, 1.7578125, -1450.0, -1500.0],
    "paradise": [1.8524822803577394, 1.6447136784165015, -1590.2236935291012, -1245.2584534871676],
}

NEG = Control("V240", {
    "packt": "공터의 변환을 에셋팩 등록값(세로 0.66배)으로 되돌린다 — Z1 이 울어야 한다",
    "nofy": "경기 좌표의 세로 보정(fy)을 끈다(그림만 펴고 선수는 옛 자리) — G2 가 울어야 한다",
    "bigspr": "선수 크기 기준에 세로 보정을 태운다 — G3 이 울어야 한다",
    "squashdraw": "월드 판을 세로 0.66배로 그린다 — G1 이 울어야 한다",
    "nofith": "기본 배율이 세로 보정 전의 깊이로 계산된다(그림은 폈는데 틀은 눌린 대형 기준) — F1 이 울어야 한다",
    "oldthumb": "썸네일 자리에 구장 기본 그림을 넣는다(v239) — T1 이 울어야 한다",
    "thumbcover": "썸네일을 상자 안쪽에 맞춰 다시 줄인다 — T2 가 울어야 한다",
    "italic": "배지 글꼴을 세우지 않는다(<i> 의 기울임 그대로) — B1 이 울어야 한다",
})
WANT = {"packt": "Z1", "nofy": "G2", "bigspr": "G3", "squashdraw": "G1", "nofith": "F1", "oldthumb": "T1", "thumbcover": "T2", "italic": "B1"}
FLOW_OF = {"packt": "Z", "nofy": "G", "bigspr": "G", "squashdraw": "G", "nofith": "G", "oldthumb": "T", "thumbcover": "T", "italic": "B"}
if NEG.on and NEG.m in WANT: NEG.expects(WANT[NEG.m])
_E = PACKT["empty"]
REWRITE = {
    "packt": [("src/06-maps-reg.js", "empty: { t: [0.7063365346162793, 0.7063365346162793, -584.2734235522803, -559.8609457041111], fy: 1.5156058762815898,",
               "empty: { t: [%r, %r, %r, %r], fy: 1," % tuple(_E))],
    "nofy": [("src/06-render.js", "return (m && m.fy > 0) ? m.fy : 1;", "return 1;")],
    "bigspr": [("src/06-render.js", "BG_SPR_REF=Math.sqrt(s.sclX*s.sclY);", "BG_SPR_REF=Math.sqrt(s.sclX*s.sclY*fy);")],
    "squashdraw": [("src/06-maps.js", "ctx.drawImage(W, 0, 0, W.width, W.height, v.bgX + tx * g, v.bgY + ty * g, dw, dh);", "ctx.drawImage(W, 0, 0, W.width, W.height, v.bgX + tx * g, v.bgY + ty * g, dw, dh * 0.66);")],
    "nofith": [("src/06-render.js", "const spanY=(PLATE.y-FHOME.cf.y)*BG_IMG_SCALE_Y;", "const spanY=(PLATE.y-FHOME.cf.y)*BG_IMG_SCALE_Y/stadiumFy(STADIUM_KEY);"),
               ("src/06-render.js", "const rightDepth=(PLATE.y-FHOME.rf.y)*BG_IMG_SCALE_Y+projectedHead;", "const rightDepth=(PLATE.y-FHOME.rf.y)*BG_IMG_SCALE_Y/stadiumFy(STADIUM_KEY)+projectedHead;")],
    "oldthumb": [("src/03-ui.js", "style=\"background-image:url('${stadThumbSrc(key)}')\"", "style=\"background-image:url('${s.src}')\"")],
    "thumbcover": [("styles/49-v240.css", "background-origin:border-box; background-size:100% 100%; background-position:0 0;", "background-size:92% 92%; background-position:50% 50%;")],
    "italic": [("styles/49-v240.css", "font-style:normal;", "")],
}

results = []
def ck(key, name, ok, det=""):
    results.append((key, name, bool(ok), det)); print(f"  {'✅' if ok else '❌'} {key} {name}" + (f" — {det}" if det else ""), flush=True)
def want_flow(f):
    if NEG.on: return FLOW_OF.get(NEG.m) == f
    return not ONLY or f in ONLY
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()
J = lambda o: json.dumps(o, ensure_ascii=False)
def close(a, b, tol): return abs(a - b) <= tol

def parse_reg_js():
    """생성된 등록 파일을 JSON 으로 읽는다(키에 따옴표를 붙이고 주석 · 선언을 걷어낸다)."""
    t = (ROOT / "src" / "06-maps-reg.js").read_text(encoding="utf-8")
    t = re.sub(r"/\*.*?\*/", "", t, flags=re.S)
    t = t[t.index("{"): t.rindex("}") + 1]
    t = re.sub(r"([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:", r'\1"\2":', t).replace("'", '"')
    t = re.sub(r",(\s*[}\]])", r"\1", t)
    return json.loads(t)

def pack_t(k):
    """에셋팩 등록값 — 에셋팩이 있으면 그 파일에서, 없으면 검사기에 적어 둔 값."""
    p = PACK / "integration" / "map_registry.json"
    if p.is_file():
        T = json.loads(p.read_text(encoding="utf-8"))["maps"][k]["worldToOriginalImage"]
        return [T["scaleX"], T["scaleY"], T["translateX"], T["translateY"]], "에셋팩 map_registry.json"
    return list(PACKT[k]), "검사기 사본"

def uniform(pt, H):
    """검사기가 따로 계산하는 원본 비율 변환 — 가로 그대로 · 세로는 같은 배율 · 틀의 가운데(H/2)가 가리키던 월드 자리 그대로."""
    sx, sy, tx, ty = pt
    if sx == sy: return [sx, sy, tx, ty], 1.0
    fy = sx / sy
    return [sx, sx, tx, H / 2 + (ty - H / 2) * fy], fy

# ───────────────────────── S · 파일 · 등록 정보 ─────────────────────────
def flow_static():
    from PIL import Image
    import numpy as np
    Image.MAX_IMAGE_PIXELS = None
    reg = parse_reg_js(); bad = []; src = ""
    for k in KEYS:
        m = reg["maps"].get(k)
        if not m: bad.append((k, "등록 없음")); continue
        pt, src = pack_t(k); H = TABLE237[k][1]
        if m["orig"] != [TABLE237[k][0], H]: bad.append((k, "틀 크기", m["orig"]))
        if [float(v) for v in m.get("packT", [])] != [float(v) for v in pt]: bad.append((k, "packT ≠ 에셋팩", m.get("packT")))
        if list(pt) != list(PACKT[k]): bad.append((k, "에셋팩 등록값이 검사기 사본과 다르다", pt))
        exp, fy = uniform(pt, H)
        if m["t"][0] != m["t"][1]: bad.append((k, "균등 배율 아님", m["t"][:2]))
        if not all(close(a, b, 1e-9 * max(1.0, abs(b))) for a, b in zip(m["t"], exp)): bad.append((k, "t", m["t"], exp))
        if not close(m.get("fy", 0), fy, 1e-12): bad.append((k, "fy", m.get("fy"), fy))
    fys = {k: round(reg["maps"][k].get("fy", 0), 4) for k in KEYS if k in reg["maps"]}
    MEAS["fy"] = fys
    ck("S1", f"원본 비율 — 일곱 맵의 변환이 균등 배율 · packT = 등록값({src}) · t = 세로만 틀 가운데 기준으로 편 것 · fy {J(fys)}", not bad and sum(1 for v in fys.values() if abs(v - 1) > 1e-6) == 4, J(bad[:4]))

    # S2 기본 그림의 바깥 고리 = 월드 전체보기를 t 로 옮긴 것(packT 로 옮기면 달라야 한다)
    bad = []; rows = {}
    for k in KEYS:
        m = reg["maps"][k]; OW, OH = m["orig"]
        base = np.asarray(Image.open(ROOT / "assets" / f"stadium-base-{k}.webp").convert("RGB")).astype(np.float32)
        lod = np.asarray(Image.open(ROOT / "maps" / reg["ver"] / k / "lod1536.webp").convert("RGB")).astype(np.float32)
        if base.shape[:2] != (OH, OW): bad.append((k, "기본 그림 크기", base.shape[:2])); continue
        N = 96; xs = (np.arange(N) + 0.5) * OW / N; ys = (np.arange(N) + 0.5) * OH / N; X, Y = np.meshgrid(xs, ys)
        bx = np.clip(X.astype(int), 0, OW - 1); by = np.clip(Y.astype(int), 0, OH - 1)
        # 표본 점 둘레를 평균해(틀 픽셀 ↔ 전체보기 픽셀의 크기 차를 줄인다) 견준다
        def blur(a, r):
            from PIL import ImageFilter
            return np.asarray(Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.BoxBlur(r))).astype(np.float32)
        bb = blur(base, max(2, OW // 250)); ll = blur(lod, 3)
        def mae(T):
            wx = (X - T[2]) / T[0]; wy = (Y - T[3]) / T[1]
            ring = (wx >= 4) & (wx <= WORLD - 4) & (wy >= 4) & (wy <= WORLD - 4) & ~((wx > 1000) & (wx < 2072) & (wy > 1000) & (wy < 2072))
            if k == "dome": ring &= ~((wx > 880) & (wx < 2190) & (wy > 1000) & (wy < 2072))      # 돔 상세층은 중앙 타일 밖 양옆까지 덮는다
            lx = np.clip((wx / 2).astype(int), 0, 1535); ly = np.clip((wy / 2).astype(int), 0, 1535)
            d = np.abs(bb[by, bx] - ll[ly, lx]).mean(axis=2)
            return (float(d[ring].mean()) if ring.sum() else None), int(ring.sum())
        a, na = mae(m["t"]); p, npk = mae(m["packT"])
        rows[k] = dict(t=None if a is None else round(a, 1), packT=None if p is None else round(p, 1), n=na)
        if na < 300: continue                                # 틀이 중앙 타일 안에 다 들어가는 맵(동네) — 고리 표본이 모자라 견주지 않는다
        if a is None or a > 9: bad.append((k, "기본 그림이 t 와 안 맞는다", rows[k]))
        if abs(m["fy"] - 1) > 0.05 and not (p is not None and p > a * 1.6 + 2): bad.append((k, "측정기가 눌린 변환을 못 가른다", rows[k]))
    MEAS["base_ring"] = rows
    n_cmp = sum(1 for r in rows.values() if r["n"] >= 300)
    ck("S2", f"기본 그림 = 원본 비율 — 바깥 고리가 월드 전체보기를 t 로 옮긴 것과 같다(평균 차 · 표본 수 {J(rows)}) · packT 로 옮기면 다르다(자기점검)", not bad and n_cmp >= 5 and rows["empty"]["n"] >= 300, J(bad[:3]))

    # S3 썸네일 파일
    man = json.loads((ROOT / "maps" / reg["ver"] / "manifest.json").read_text(encoding="utf-8")); bad = []; n = 0; tb = 0
    for k in KEYS:
        m = reg["maps"][k]; e = man["maps"][k]; ths = m.get("thumb") or []
        if len(ths) != 3 or [t["file"] for t in e.get("thumbs", [])] != ths: bad.append((k, "썸네일 등록", ths)); continue
        OW, OH = m["orig"]; base = Image.open(ROOT / "assets" / f"stadium-base-{k}.webp").convert("RGB")
        ch = OW * THUMB[1] / THUMB[0]; box = (0.0, (OH - ch) / 2, float(OW), (OH + ch) / 2)
        for i, f in enumerate(ths):
            p = ROOT / f; kx = i + 1; n += 1
            if not p.is_file() or sha(p) != e["thumbs"][i]["sha256"]: bad.append((k, f, "디스크와 manifest 불일치")); continue
            tb += p.stat().st_size
            im = Image.open(p).convert("RGB")
            if im.size != (THUMB[0] * kx, THUMB[1] * kx): bad.append((k, f, im.size)); continue
            ref = base.resize(im.size, Image.LANCZOS, box=box)
            d = float(np.abs(np.asarray(im).astype(np.float32) - np.asarray(ref).astype(np.float32)).mean())
            near = base.resize(im.size, Image.NEAREST, box=box)      # 우글거리는 축소(점 뽑기)와는 달라야 한다
            dn = float(np.abs(np.asarray(im).astype(np.float32) - np.asarray(near).astype(np.float32)).mean())
            if d > 3.0 or dn < d * 3: bad.append((k, f, round(d, 2), round(dn, 2)))      # 기준 그림은 손실 압축된 기본 그림에서 다시 만든 것이라 0 은 아니다
    MEAS["thumb_bytes"] = tb
    ck("S3", f"썸네일 파일 — 맵마다 84×64 의 1 · 2 · 3배({n}장 · {tb / 1e3:.0f} KB) · manifest 그대로 · 기본 그림 가운데를 LANCZOS 로 줄인 것(점 뽑기 축소와 다르다)", not bad and n == 21, J(bad[:4]))

    mg = ROOT / "callup-nine-merged.html"
    if not mg.is_file():
        ck("S4", "합본이 있다", False, "npm run build 뒤에 다시"); return
    txt = mg.read_text(encoding="utf-8", errors="replace")
    fresh = all(s in txt for s in ("<title>콜업나인 v240</title>", "function stadiumFy(", "function stadThumbSrc(", "BG_SPR_REF", "fy: 1.5156058762815898"))
    n_th = len(re.findall(r"thumb: \['data:image/webp;base64,[A-Za-z0-9+/=]+', 'data:image/webp;base64,[A-Za-z0-9+/=]+', 'data:image/webp;base64,[A-Za-z0-9+/=]+'\]", txt))
    ui = (ROOT / "src" / "03-ui.js").read_text(encoding="utf-8")
    old = "background-image:url('${s.src}')" in ui
    MEAS["merged_bytes"] = mg.stat().st_size
    ck("S4", f"합본 — v240 · 지금 소스 · 썸네일 3장 × {n_th}맵이 문서 안 · 썸네일 자리에 기본 그림을 넣는 옛 식 없음({mg.stat().st_size / 1e6:.1f} MB)", fresh and n_th == 7 and not old, J(dict(fresh=fresh, thumbs=n_th, old=old)))

# ───────────────────────── 브라우저 공용 ─────────────────────────
HOOK = r"""()=>{ if(window.__v240) return; const L = window.__v240 = { rec: null };
  window.__viewDiag = true;
  const o = ctx.drawImage;
  ctx.drawImage = function(img){ try{ const a = arguments;
      if(L.rec && a.length === 9){ const lv = (typeof C9Maps !== 'undefined' && C9Maps._level) ? C9Maps._level(img) : null;
        const base = (typeof STADIUM !== 'undefined' && img === STADIUM), world = !!(lv && lv.world), layer = (lv && lv.layer >= 0) ? lv.layer : -1;
        if(base || world || layer >= 0) L.rec.push({ base, world, layer, s: [a[1], a[2], a[3], a[4]], d: [a[5], a[6], a[7], a[8]], iw: img.naturalWidth || img.width, ih: img.naturalHeight || img.height }); } }catch(e){}
    return o.apply(this, arguments); };
}"""
FRAME = r"""async ()=>{ const L = window.__v240; await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  L.rec = []; await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); const rec = L.rec; L.rec = null;
  const n = rec.findIndex((c, i) => i > 0 && (c.world || c.base));
  const pts = { home: PLATE, b1: BASEPT[1], b2: BASEPT[2], b3: BASEPT[3], mound: MOUND }; for(const k in FHOME) pts['f_' + k] = FHOME[k];
  const P = {}; for(const k in pts) P[k] = [pts[k].x, pts[k].y];
  return { calls: n > 0 ? rec.slice(0, n) : rec, g: [bgX, bgY, bgScale, vX, vY, vSx, vSy, vS], cv: [cvW, cvH], vs: window.__viewState, key: STADIUM_KEY, pts: P,
           t: C9_MAP_REG.maps[STADIUM_KEY].t, wide: _mapWide, BG: [BG_W, BG_H], st: (typeof C9Maps !== 'undefined') ? C9Maps._state() : null }; }"""
SWITCH = r"""async (k)=>{ G.player.stadium = k; if(!G.player.ownedStadiums.includes(k)) G.player.ownedStadiums.push(k);
  applyStadiumConfig(k); refitField();
  let ok = null; if(typeof C9Maps !== 'undefined'){ ok = await C9Maps.want(k, 1); }
  return ok; }"""
ZOOM = r"""async (u)=>{ if(u === 'min') u = 0.01;
  _uzSmooth = false; userPanX = 0; userPanY = 0; _uzWanted = u; _uzTarget = u; applyUserZoom(u); resetCamera();
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(r))));
  _uzTarget = Math.max(_zoomMinDyn, Math.min(ZOOM_MAX, u)); applyUserZoom(u);
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); return userZoom; }"""

def open_page(br, vw, vh, dsf, page="game.html", routes=None):
    ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    if NEG.on and NEG.m in REWRITE and page == "game.html":
        by = {}
        for f, a, b in REWRITE[NEG.m]: by.setdefault(f, []).append((a, b))
        def make_rw(pairs):
            def _rw(route):
                r = route.fetch(); body = r.text()
                for a, b in pairs:
                    if a in body: body = body.replace(a, b)
                    else: NEG.stale.append("잘라낼 계약 문자열이 소스에 없다: " + a[:60])
                hd = {k: v for k, v in r.headers.items() if k.lower() not in ("content-length", "content-encoding")}
                route.fulfill(status=r.status, headers=hd, body=body)
            return _rw
        for f, pairs in by.items(): pg.route("**/" + f, make_rw(pairs))
    for pat, fn in (routes or []): pg.route(pat, fn)
    pg.goto(f"http://127.0.0.1:{PORT}/{page}", wait_until="load", timeout=240000); pg.wait_for_timeout(1200)
    pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){} G._openingStarted=true;}")
    return ctx, pg, errs

def into_game(pg, key):
    pg.evaluate("(k)=>{ G.player.stadium = k; if(!G.player.ownedStadiums.includes(k)) G.player.ownedStadiums.push(k); }", key)
    ok = enter_game(pg, 90000)
    if ok: pg.wait_for_timeout(1500); pg.evaluate(HOOK)
    return ok

def geom_checks(f, k, tag, bad1, bad2, bad3):
    """한 프레임 기록에서 G1(그림 비율) · G2(선수의 월드 자리) · G3(선수 크기 기준)을 본다. 돌려주는 값: 본 호출 수 · 본 점 수."""
    C = f["calls"]; g = f["g"]; t = f["t"]; nc = 0; npt = 0
    for c in C:
        d = c["d"]
        if c["base"]: want = f["BG"][0] / f["BG"][1]
        elif c["world"]: want = 1.0
        else:
            w = REG["maps"][k]["layers"][c["layer"]]["w"]; want = w[2] / w[3]
        nc += 1
        if not d[3] or abs(d[2] / d[3] / want - 1) > 1e-6: bad1.append((tag, k, "world" if c["world"] else "base" if c["base"] else "layer", round(d[2], 2), round(d[3], 2), round(want, 4)))
    W, H, plateX, plateY, sclX, sclY = TABLE237[k]; pt, _ = pack_t(k)
    bgX, bgY, bgScale, vX, vY, vSx, vSy, vS = g
    tol = 1.0 / (bgScale * t[0]) + 0.02                      # vX · bgX 가 반올림된다(버퍼 0.5px 씩)
    for name, (x, y) in f["pts"].items():
        ex = ((plateX + (x - 274) * sclX) - pt[2]) / pt[0]; ey = ((plateY + (y - 332) * sclY) - pt[3]) / pt[1]
        wx = ((vX + x * vSx - bgX) / bgScale - t[2]) / t[0]; wy = ((vY + y * vSy - bgY) / bgScale - t[3]) / t[1]; npt += 1
        if abs(wx - ex) > tol or abs(wy - ey) > tol: bad2.append((tag, k, name, [round(wx, 1), round(wy, 1)], [round(ex, 1), round(ey, 1)]))
    if not close(vS / bgScale, math.sqrt(sclX * sclY), 1e-9): bad3.append((tag, k, round(vS / bgScale, 5), round(math.sqrt(sclX * sclY), 5)))
    return nc, npt

FEET = r"""async ()=>{ /* 아이들 카메라에서 잰다 — 투구 · 타구 연출이 카메라를 당겨 둔 프레임은 버리고 다시(최대 30번) */
  let vs = null, idle = false;
  for(let i = 0; i < 30 && !idle; i++){ resetCamera(); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); vs = window.__viewState;
    idle = !!vs && Math.abs(vs.view - manualViewZoom()) < 1e-6 && Math.abs(userZoom - 1) < 1e-6; if(!idle) await new Promise(r => setTimeout(r, 120)); }
  const out = []; const pts = Object.assign({ plate: PLATE }, FHOME);
  for(const k in pts){ const fx = (vX + pts[k].x * vSx - bgX) / bgScale, fy = (vY + pts[k].y * vSy - bgY) / bgScale; out.push([k, vs.bgL + fx * vs.bgK, vs.bgT + fy * vs.bgK]); }
  /* 틀 계약에 쓰는 값 — 코드(syncSize)와 같은 출처를 **화면에서 다시** 읽는다: 버퍼 배율 · HUD 아래 끝 · 하단 바 높이 · 선수 키(화면 픽셀) */
  const dpr = Math.min(Math.max(window.devicePixelRatio || 1, 2), 3), gc = document.querySelector('#s-game .gctrl');
  return { feet: out, cv: [cvW, cvH], visH: vs.visH, view: vs.view, uz: userZoom, idle, dpr, hud: topOverlayHCss() * dpr, gc: gc ? Math.ceil(gc.getBoundingClientRect().height * dpr) : 0,
    head: 100 * SPR_K * BG_SPR_K * BG_SPR_REF * vs.bgK }; }"""

# ───────────────────────── G · 경기 화면의 기하 ─────────────────────────
def flow_geom(br):
    allerrs = []; bad1 = []; bad2 = []; bad3 = []; badf = []; nc = npt = nf = nfit = 0; fits = {}
    views = [("폰", 390, 844, 3), ("PC", 1280, 800, 1), ("1920", 1920, 1080, 1)]
    for tag, vw, vh, dsf in views:
        ctx, pg, errs = open_page(br, vw, vh, dsf)
        if not into_game(pg, "empty"):
            bad1.append((tag, "경기 진입 실패")); ctx.close(); continue
        for k in KEYS:
            ok = pg.evaluate(SWITCH, k)
            if not ok: bad1.append((tag, k, "맵 준비 안 됨")); continue
            pg.evaluate(ZOOM, 1); pg.wait_for_timeout(150)
            f = pg.evaluate(FRAME)
            if not f["wide"] or not f["calls"] or not f["calls"][0]["world"]: bad1.append((tag, k, "월드 판을 안 그림")); continue
            a, b = geom_checks(f, k, tag, bad1, bad2, bad3); nc += a; npt += b
            # F1 — 기본 시점(사용자 배율 100% · 카메라 아이들)에서 발이 보이는 영역 안
            ft = pg.evaluate(FEET)
            if not ft["idle"]: badf.append((tag, k, "아이들 카메라 표본을 못 잡았다")); continue
            nf += len(ft["feet"])
            for name, sx, sy in ft["feet"]:
                if sx < 0 or sx > ft["cv"][0] or sy < 0 or sy > (ft["visH"] or ft["cv"][1]): badf.append((tag, k, name, round(sx), round(sy), ft["cv"][0], round(ft["visH"] or 0)))
            # 틀 계약 — '발이 화면 안' 만으로는 약하다(세로 제약을 다 빼도 발은 화면 안에 남았다 · 음성 대조가 침묵했다).
            #   ① 대형의 깊이(홈 − 중견수)가 기준 높이(캔버스 − 하단 바)의 56% 이하
            #   ② 우익수의 머리(발 − 선수 키)가 HUD 아래: 홈 − 우익수 + 키 ≤ max(기준 높이의 25%, 82% − HUD − 8dpr)
            #   세로로 길어진 맵(fy > 1)에서 틀이 '펴기 전 깊이' 로 계산되면 ①이 fy 배만큼 넘친다.
            P = {n: (x, y) for n, x, y in ft["feet"]}; frameH = ft["cv"][1] - ft["gc"]
            depth = P["plate"][1] - P["cf"][1]; rdepth = P["plate"][1] - P["rf"][1] + ft["head"]
            room = max(frameH * 0.25, frameH * 0.82 - ft["hud"] - 8 * ft["dpr"])
            nfit += 1; fits[f"{tag}:{k}"] = [round(depth / frameH, 3), round(rdepth / room, 3)]
            if depth > frameH * 0.56 + 1.5: badf.append((tag, k, "깊이", round(depth), round(frameH * 0.56)))
            if rdepth > room + 1.5: badf.append((tag, k, "우익수 머리", round(rdepth), round(room)))
        allerrs += errs; ctx.close()
    ck("G1", f"그림이 눌리지 않는다 — 월드 판은 가로 · 세로 같은 배율 · 내부 층은 등록된 사각형 비율 그대로(3 화면 × 7맵 · 호출 {nc})", not bad1 and nc >= 3 * 7 * 2, J(bad1[:4]))
    ck("G2", f"선수는 그림 위 같은 자리 — 홈 · 베이스 · 마운드 · 야수 9명의 월드 좌표 = v237 보정 표 + 에셋팩 등록값({npt}점)", not bad2 and npt >= 3 * 7 * 14, J(bad2[:4]))
    ck("G3", "선수 크기 — 기준 배율(vS ÷ bgScale) = 표의 √(sclX·sclY)(세로 보정을 타지 않는다)", not bad3 and npt > 0, J(bad3[:4]))
    MEAS["frame_fit"] = fits
    tight = max((v[0] / 0.56 for v in fits.values()), default=0)
    ck("F1", f"기본 시점에 수비 대형이 다 들어온다 — 야수 9명 · 타석의 발이 보이는 경기 영역 안({nf}점) · 깊이(홈 − 중견수) ≤ 기준 높이의 56% · 우익수 머리가 HUD 아래({nfit}판 · 깊이 한도 대비 최대 {tight:.3f})",
       not badf and nf >= 3 * 7 * 10 and nfit == 21 and tight > 0.9, J(badf[:5]))
    if NEG.on: return allerrs
    # G4 맵 폴더 없이
    ctx, pg, errs = open_page(br, 390, 844, 3, routes=[(re.compile(r"/maps/"), lambda route: route.fulfill(status=404, body="not found"))])
    b1 = []; b2 = []; b3 = []; n4 = 0
    if into_game(pg, "empty"):
        for k in ("empty", "paradise", "town"):
            pg.evaluate(SWITCH, k)
            t0 = time.time()
            while time.time() - t0 < 20 and not pg.evaluate("()=>!!(STADIUM && STADIUM.complete && STADIUM.naturalWidth)"): pg.wait_for_timeout(100)
            pg.evaluate(ZOOM, 1); pg.wait_for_timeout(150); f = pg.evaluate(FRAME)
            if f["wide"] or len(f["calls"]) != 1 or not f["calls"][0]["base"]: b1.append((k, "기본 그림 한 장이 아니다", len(f["calls"]), f["wide"])); continue
            a, b = geom_checks(f, k, "404", b1, b2, b3); n4 += b
    else: b1.append("경기 진입 실패")
    ck("G4", f"맵 폴더 없이(기본 그림 한 장) — 그림 비율 · 선수의 월드 자리가 같다(공터 · 파라다이스 · 동네 · {n4}점)", not b1 and not b2 and not b3 and n4 >= 3 * 14 and not errs, J((b1 + b2 + b3)[:4] + errs[:2]))
    allerrs += errs; ctx.close()
    return allerrs

# ───────────────────────── Z · 축소 범위 ─────────────────────────
def flow_zoom(br):
    allerrs = []; bad = []; n = 0; rows = {}
    for tag, vw, vh, dsf in (("폰", 390, 844, 3), ("PC", 1280, 800, 1), ("1920", 1920, 1080, 1)):
        ctx, pg, errs = open_page(br, vw, vh, dsf)
        if not into_game(pg, "empty"):
            bad.append((tag, "경기 진입 실패")); ctx.close(); continue
        for k in KEYS:
            ok = pg.evaluate(SWITCH, k)
            if not ok: bad.append((tag, k, "맵 준비 안 됨")); continue
            pg.evaluate(ZOOM, "min"); pg.wait_for_timeout(200)
            f = pg.evaluate(FRAME); vs = f["vs"]; n += 1
            mw, mh = vs["mapR"] - vs["mapL"], vs["mapB"] - vs["mapT"]; cw, chh = f["cv"][0], vs["visH"]
            fx, fy = min(1.0, cw / mw), min(1.0, chh / mh); asp = min(cw / chh, chh / cw)
            rows[f"{tag}/{k}"] = dict(x=round(fx, 3), y=round(fy, 3), view=round(vs["view"], 3))
            sq = abs(mw / mh - 1) < 1e-6
            if not (f["wide"] and sq and max(fx, fy) > 0.995 and abs(min(fx, fy) - asp) < 0.01): bad.append((tag, k, dict(square=round(mw / mh, 4), x=round(fx, 3), y=round(fy, 3), want=round(asp, 3))))
        allerrs += errs; ctx.close()
    MEAS["zoom_min"] = rows
    ck("Z1", f"최대 축소 = 월드 끝까지 — 화면에서 월드가 정사각 · 한 축은 월드 전체 · 다른 축은 화면 비율만큼(3 화면 × 7맵 = {n}) · 공터(폰) 가로 {rows.get('폰/empty', {}).get('x')} × 세로 {rows.get('폰/empty', {}).get('y')}",
       not bad and n == 21, J(bad[:4]))
    return allerrs

# ───────────────────────── T · 구장 썸네일 ─────────────────────────
THUMBS = r"""async ()=>{ goScreen('shop'); await new Promise(r => setTimeout(r, 400));
  const tab = [...document.querySelectorAll('#s-shop button, #s-shop [role=tab], #s-shop .tab')].find(b => /경기장|구장/.test(b.textContent)); if(tab) tab.click();
  await new Promise(r => setTimeout(r, 500));
  const reg = STADIUM_ORDER.map(k => C9_MAP_REG.maps[k].thumb || []), out = [];
  for(const e of [...document.querySelectorAll('#s-shop .stad-thumb')]){ const r = e.getBoundingClientRect(), cs = getComputedStyle(e); const m = /url\("?(.*?)"?\)/.exec(cs.backgroundImage);
    const u = m ? m[1] : ''; const im = new Image(); im.src = u; try{ await im.decode(); }catch(_){ }
    let which = [-1, -1]; reg.forEach((ts, i) => ts.forEach((t, j) => { if(u === t || u.endsWith('/' + t)) which = [i, j]; }));
    const isBase = STADIUM_ORDER.some(k => u === STADIUMS[k].src || u.endsWith('/' + STADIUMS[k].src));
    out.push({ w: r.width, h: r.height, x: r.left, y: r.top, nat: [im.naturalWidth, im.naturalHeight], which, isBase }); }
  return { th: out, dpr: devicePixelRatio }; }"""
def flow_thumbs(br):
    from PIL import Image
    import numpy as np
    allerrs = []; bad1 = []; bad2 = []; n1 = n2 = 0; ratios = {}
    for dsf in (1, 1.5, 2, 3):
        ctx, pg, errs = open_page(br, 391, 800, dsf)
        r = pg.evaluate(THUMBS); th = r["th"]; mx = 0
        if len(th) != 7: bad1.append((dsf, "썸네일 칸 수", len(th)))
        for i, t in enumerate(th):
            n1 += 1; q = t["nat"][0] / (t["w"] * dsf) if t["w"] else 99; mx = max(mx, q)
            if t["isBase"] or t["which"][0] != i or (t["w"], t["h"]) != THUMB or not (0.999 <= q <= 1.5) or abs(t["nat"][0] / max(1, t["nat"][1]) - THUMB[0] / THUMB[1]) > 0.01:
                bad1.append((dsf, i, dict(base=t["isBase"], which=t["which"], box=[t["w"], t["h"]], nat=t["nat"], ratio=round(q, 2))))
        ratios[str(dsf)] = round(mx, 2)
        if dsf in (1, 3):
            for i, t in enumerate(th):
                el = pg.locator("#s-shop .stad-thumb").nth(i); el.evaluate("e => e.scrollIntoView({ block: 'center' })"); pg.wait_for_timeout(120)
                # 화면 전환(투명도 · 이동)이 끝난 뒤에 뜬다 — 전환 중의 캡처는 흐리게 섞인다
                pg.wait_for_function("()=>{ const s = document.getElementById('s-shop'), c = getComputedStyle(s); const b = getComputedStyle(s.querySelector('.shop-body') || s); return +c.opacity > 0.999 && +b.opacity > 0.999 && (c.transform === 'none' || c.transform === 'matrix(1, 0, 0, 1, 0, 0)') && (b.transform === 'none' || b.transform === 'matrix(1, 0, 0, 1, 0, 0)'); }", timeout=8000)
                bb = el.bounding_box(); kx = int(dsf)
                # 캡처는 CSS 정수 자리에서 넉넉히 뜨고, 그 안에서 **기기 픽셀** 자리를 ±1 CSS 픽셀 안에서 찾아 견준다. 스크롤 뒤 칸은 CSS 소수 자리
                # (예: y 367.56)에 놓이고 브라우저는 그것을 기기 픽셀 정수 자리로 맞춰 그린다 — 어느 쪽으로 맞추는지는 합성기 몫이라 자리를 찾는다.
                # 다시 줄인 그림은 어느 정수 자리에서도 파일과 같아지지 않는다(음성 대조 thumbcover).
                # 테두리 1px · 오른쪽 아래 ⤢ 칩 · 둥근 모서리를 피해 왼쪽 위에서 6px 들어간 56×34(CSS)
                cx, cy = math.floor(bb["x"]) - 1, math.floor(bb["y"]) - 1
                big = np.asarray(Image.open(io.BytesIO(pg.screenshot(clip={"x": cx, "y": cy, "width": 88, "height": 68}))).convert("RGB")).astype(np.float32)
                f = REG["maps"][KEYS[i]]["thumb"][kx - 1]
                ref = np.asarray(Image.open(ROOT / f).convert("RGB")).astype(np.float32)[6 * kx:(6 + 34) * kx, 6 * kx:(6 + 56) * kx]
                d = None
                for oy in range(6 * kx, 9 * kx + 1):
                    for ox in range(6 * kx, 9 * kx + 1):
                        shot = big[oy:oy + 34 * kx, ox:ox + 56 * kx]
                        if shot.shape != ref.shape: continue
                        e = float(np.abs(shot - ref).mean())
                        if d is None or e < d: d = e
                if d is None: bad2.append((dsf, i, "자리 없음")); continue
                n2 += 1
                if d > 2.0: bad2.append((dsf, KEYS[i], round(d, 2)))
        allerrs += errs; ctx.close()
    MEAS["thumb_ratio"] = ratios
    ck("T1", f"전용 썸네일 — 일곱 칸이 등록된 썸네일(기본 그림 아님) · 상자 84×64 · 원본 ÷ 화면 픽셀 {J(ratios)}(밀도별 최대 · 1 ~ 1.5 이내)", not bad1 and n1 == 28, J(bad1[:3]))
    ck("T2", f"다시 줄이지 않는다 — 화면에 찍힌 픽셀 = 썸네일 파일의 픽셀(밀도 1 · 3 · {n2}칸 · 평균 차 2 이하)", not bad2 and n2 == 14, J(bad2[:4]))
    return allerrs

# ───────────────────────── B · 우편함 배지 ─────────────────────────
BADGE = r"""(t)=>{ const e = document.getElementById('lb-qk-mail-dot'); if(t === null){ e.hidden = true; const r = e.getBoundingClientRect(); return { w: r.width, h: r.height, disp: getComputedStyle(e).display }; }
  e.hidden = false; e.textContent = t; document.querySelectorAll('#s-lobby *').forEach(x => { x.style.animationPlayState = 'paused'; });
  const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return { x: r.left, y: r.top, w: r.width, h: r.height, fs: cs.fontStyle, bg: cs.backgroundColor, on: (document.querySelector('.scr.on') || {}).id }; }"""
def flow_badge(br):
    from PIL import Image
    import numpy as np
    allerrs = []; bad = []; n = 0; worst = {}
    for dsf in (1, 2, 3):
        ctx, pg, errs = open_page(br, 390 if dsf > 1 else 1280, 844 if dsf > 1 else 800, dsf)
        pg.evaluate("()=>{ goScreen('lobby'); }"); pg.wait_for_timeout(1200); pg.evaluate("()=>document.fonts.ready"); pg.wait_for_timeout(300)
        tol = max(0.5, 1.0 / dsf) + 0.01; wx = wy = 0
        for txt in ("1", "3", "7", "12", "99+"):
            b = pg.evaluate(BADGE, txt); pg.wait_for_timeout(100); n += 1
            if b["fs"] != "normal" or b["on"] != "s-lobby" or b["h"] != 18 or b["w"] < 18: bad.append((dsf, txt, b["fs"], b["on"], b["w"], b["h"])); continue
            pad = 2
            a = np.asarray(Image.open(io.BytesIO(pg.screenshot(clip={"x": b["x"] - pad, "y": b["y"] - pad, "width": b["w"] + 2 * pad, "height": b["h"] + 2 * pad}))).convert("RGB")).astype(int)
            x0, y0 = int(round(pad * dsf)), int(round(pad * dsf)); x1, y1 = int(round((pad + b["w"]) * dsf)), int(round((pad + b["h"]) * dsf))
            ink = ((a[..., 0] > 225) & (a[..., 1] > 190) & (a[..., 2] > 190))[y0:y1, x0:x1]; iy, ix = np.nonzero(ink)
            if not len(ix): bad.append((dsf, txt, "숫자가 안 보인다")); continue
            dx = ((ix.min() + ix.max() + 1) / 2 - (x1 - x0) / 2) / dsf; dy = ((iy.min() + iy.max() + 1) / 2 - (y1 - y0) / 2) / dsf
            wx, wy = max(wx, abs(dx)), max(wy, abs(dy))
            if abs(dx) > tol or abs(dy) > tol: bad.append((dsf, txt, round(dx, 2), round(dy, 2), round(tol, 2)))
        h = pg.evaluate(BADGE, None)
        if h["disp"] != "none" or h["w"]: bad.append((dsf, "hidden 인데 보인다", h))
        worst[str(dsf)] = [round(wx, 2), round(wy, 2)]
        allerrs += errs; ctx.close()
    MEAS["badge"] = worst
    ck("B1", f"우편함 배지 — 글꼴이 바로 서 있고 숫자 상자의 중심이 배지 중심에서 max(0.5 CSS px, 물리 1px) 안(밀도별 최대 [가로, 세로] {J(worst)} · {n}표본) · hidden 이면 안 보인다", not bad and n == 15, J(bad[:4]))
    return allerrs

# ───────────────────────── P · 합본 ─────────────────────────
def flow_merged(br):
    if not (ROOT / "callup-nine-merged.html").is_file():
        ck("P1", "합본이 있다", False); return []
    ctx, pg, errs = open_page(br, 390, 844, 3, page="callup-nine-merged.html")
    b1 = []; b2 = []; b3 = []; npt = 0; st = None
    okg = into_game(pg, "empty")
    if okg:
        ok = pg.evaluate(SWITCH, "empty"); pg.evaluate(ZOOM, 1); pg.wait_for_timeout(200); f = pg.evaluate(FRAME); st = f["st"]
        if not ok or not f["wide"]: b1.append("맵 준비 안 됨")
        else: _, npt = geom_checks(f, "empty", "합본", b1, b2, b3)
    ver = pg.evaluate("()=>document.title")
    ck("P1", f"합본(폰 390×844@3 · 공터) — {ver} · 맵 준비 · 그림 비율 · 선수의 월드 자리({npt}점) · 오류 0", okg and "v240" in ver and not (b1 or b2 or b3) and npt >= 14 and not errs, J((b1 + b2 + b3)[:3] + errs[:2]))
    ctx.close(); return errs

REG = None
def main():
    global REG
    t_all = time.time(); REG = parse_reg_js()
    if want_flow("S"): flow_static()
    allerrs = []
    if any(want_flow(f) for f in "GZTBP"):
        srv = serve(str(ROOT), PORT)
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=find_chrome(), args=LAUNCH)
            for f, fn in (("G", flow_geom), ("Z", flow_zoom), ("T", flow_thumbs), ("B", flow_badge), ("P", flow_merged)):
                if not want_flow(f): continue
                t0 = time.time()
                try: allerrs += fn(br)
                except Exception as e:
                    ck(f + "x", f"{f} 흐름이 끝까지 돌았다", False, repr(e)[:300])
                print(f"    [{f}] {time.time() - t0:.0f}s", flush=True)
            br.close()
        srv.shutdown()
        if not NEG.on: ck("E1", "자바스크립트 오류 0", not allerrs, str(allerrs[:3]))
    if OUT and not NEG.on:
        try: Path(OUT).write_text(json.dumps(MEAS, ensure_ascii=False, indent=1), encoding="utf-8")
        except Exception as e: print("측정 저장 실패:", e)
    failed = [f"{k} {n}" for k, n, ok, _ in results if not ok]
    if NEG.on: raise SystemExit(NEG.verdict(failed))
    n_ok = sum(1 for r in results if r[2])
    print(f"\n{'═══ 전부 통과' if not failed else '═══ 실패 있음'} ({n_ok}/{len(results)}) ═══  {time.time() - t_all:.0f}s")
    if not results: print("표본 0 — FAIL"); raise SystemExit(1)
    raise SystemExit(0 if not failed else 1)

if __name__ == "__main__": main()
