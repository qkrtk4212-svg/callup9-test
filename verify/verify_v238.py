#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v238.py — 신규맵 통합(에셋팩 CALLUP9_Map_AssetPack v1.0.0 → 게임) (v238)

[사용자 지시] "콜업나인 신규맵 통합. v237 기준 … START_HERE_AGENT.txt 부터 읽고, 상세 통합 지침과 웹 로딩 권장안을 참고하여 현재 최신 게임 버전에 맵을 통합할 것."

무엇을 보는가(에셋팩 통합 지침 9절 A~J 에 맞춘 것)
  M  파일 · 등록 정보(브라우저 불필요)
     M1 승인 해시 — manifest 의 원본 해시가 APPROVAL.json 의 20개와 같다 · 파생 파일이 manifest 의 sha256 그대로 디스크에 있다 · 맵마다 512 타일 36 + 전체보기 2 + 내부 층
     M2 등록 정보 = 레지스트리 — src/06-maps-reg.js 의 변환 · 층 sourceRect/worldRect 가 에셋팩 map_registry.json 과 한 자리도 다르지 않다
        (에셋팩이 이 기계에 없으면 지침 6절의 특례 수치로 대조) · 조각은 그림 전체를 겹침 없이 덮는다
     M3 합본 — 지금 소스로 만든 합본이다 · 기본 그림 7장이 문서 안에 있다 · 옛 구장 그림 참조 0 · 맵 폴더 주소는 상대 경로
  D  그리기(개발본 · 1280×800) — 7맵 × 3배율(기본 · UI 200% · 최대 축소)
     D1 층 순서 · 개수 — 월드 판(3072²) → 중앙 원본 → 상세층(청춘은 월드 → 중앙 원본 둘뿐 · 중복 상세 없음) · 기본 그림은 같이 그리지 않는다
     D2 배치식 — 각 층의 목적지 = bg + (translate + scale × worldRect) × bgScale(레지스트리 값 · 돔은 중앙 타일 밖 양옆까지 · 파라다이스는 3:2)
     D3 샘플링 — 원본 1픽셀이 CSS 1픽셀 미만일 때만 보간(가로 기준) · 두 갈래가 모두 표본에 있다
  A  v237 대조(납품본 callup-nine-v237.html 을 같이 띄운다) — 4 화면 × 7맵 × 3배율(기본 · UI 200% · v237 의 최대 축소)
     A1 경기 좌표 — bgX · bgY · bgScale · vX · vY · vSx · vSy · 캔버스 크기가 같다
     A2 화면 — 표시 배율과 옛 그림 자리(화면 위 왼쪽 · 위 · 축척)가 같다(선수 발 위치 = 이 둘의 함수)
  W  월드 판 = 원본 월드 — 남은 타일을 모두 받은 뒤 3072² 판의 픽셀 해시가 승인 PNG(없으면 무손실 타일을 푼 것)와 같다(중앙 원본이 덮는 구멍 제외)
  C  카메라(폰 · 태블릿 · PC · 1920) — 최대 축소가 월드 cover 까지 내려가고(옛 하한보다 넓다) · 네 모서리 팬이 월드 끝에 닿고 · 어느 때도 빈 곳 0(상태 + 캔버스 가장자리 픽셀) · 크기 변경 뒤에도
  H  로딩
     H1 지금 맵만 — 장착 맵 폴더만 요청 · 첫 경기 몫 = 전체보기 + 내부 층 + core 타일 · 그 밖의 타일은 화면에 들어온 것만
     H2 한 번에 전환 — 받는 동안(10 Mbps) 기본 그림 한 장만 그리고, 넓은 경계(wide)는 준비가 끝난 뒤에만 켜진다
     H3 빠른 전환 — 세 맵을 연달아 불러도 마지막 맵만 남고 앞 맵의 기다리던 요청은 끊긴다
     H4 실패 → 기본 그림 → 다시 — 상세층을 막으면 준비되지 않고(반만 바뀐 구장 없음) 기본 그림으로 경기 · 풀고 다시 부르면 준비
     H5 맵 폴더 없음 — /maps/ 가 전부 404 여도 경기가 기본 그림으로 돌고 오류 0 · 줌 하한은 v237 과 같다
     H6 상점 · 저장 — 썸네일 · 미리보기 = 기본 그림 · 상점에서 장착만으로는 맵을 받지 않는다 · 로비에서 받는다 · 새로 고친 뒤에도 장착이 남고 그 맵을 받는다
  P  합본(HTTP) — 합본으로 경기 진입 · 맵 준비 · 오류 0 · 맵을 막으면 문서 안 기본 그림으로
  E  자바스크립트 오류 0

음성 대조(V238_NEGCTRL):
  nolayer(내부 층을 안 그린다 → D1) · domeclip(돔 상세를 중앙 타일로 자른다 → D2) · smooth(항상 보간 → D3) · floor(자동 카메라 바닥을 월드로 내린다 → A2) ·
  oldbounds(월드 경계를 안 쓴다 → C) · eager(로비에서 일곱 맵을 다 받는다 → H1) · nodrop(놓기를 끈다 → H3) · partial(층 없이 준비됨 → H4) · nofallback(기본 그림 갈래를 끈다 → H5) · eagerequip(상점 장착이 곧바로 받는다 → H6)
환경변수: V238_ONLY=M,D,A,W,C,H,P (쉼표 — 일부만) · V238_OUT=<측정 JSON 경로> · C9_MAP_PACK=<에셋팩 폴더>
사용:  python verify/verify_v238.py [port]
"""
import math, sys as _sys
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

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8938
LAUNCH = ["--no-sandbox", "--ignore-gpu-blocklist", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required"]
KEYS = ["empty", "town", "school", "pro", "retro", "dome", "paradise"]
PACK = Path(os.environ.get("C9_MAP_PACK", r"C:\CALLUP9_CHARACTER\deliverables\CALLUP9_Map_AssetPack_v1.0.0"))
V237 = ROOT.parent / "release" / "callup-nine-v237.html"
ONLY = set(x.strip().upper() for x in os.environ.get("V238_ONLY", "").split(",") if x.strip())
OUT = os.environ.get("V238_OUT", "")
MEAS = {}

# APPROVAL.json(2026-12-03 사용자 확인)의 채택 해시 — 에셋팩이 없어도 대조할 수 있게 여기 적는다
APPROVED = {
    "retro": ("2ff92f3aa78c1f3f032629a5bb3f28c01a880edf9f635b2bbd57997b46636053", "7716bb85d9bed455910113d2bd7301bf847f506c868a99b5f60bef82453f6c25", "7716bb85d9bed455910113d2bd7301bf847f506c868a99b5f60bef82453f6c25"),
    "empty": ("06e9152b411d8ee676f088e71fe18a58e720f95ca7bd6557b65412b4c6be3c7a", "8203e8bba6665ba25fbeb68bcb7a3bfe46291221bfd4a9b0484ff3d9baaba43e", "c6e7528f32992a2b5d9b08bbe47df5aade2d8d945731c60e7c875fe5e354863f"),
    "town": ("f03cd395fbcf0a778d6c6aa1c65c1426507c5a34f1eb71acf20442f41f3f1d91", "f3c23e8d62b2a507bd09edbcc75fea411ce5d2f90a887f117e49535339cc259b", "7a2e679aeaf5e5b79b4ecf1eadceffaac5ce3ff048ab599b881004c08d0a665d"),
    "school": ("f2de31184644d9890df351576b8603b0b768a6c1189ff7b4b20ed5b8fff4ff1d", "bc901aff3a70619ab2a73c8cc91370abafcc5ee8c0adb0b30551553bba6476ab", "e62722e16dd9d965cadb28f3dce6f705725e8e110bef24666b8ad5ecfcf48bd1"),
    "pro": ("8b5ec1ec850eab069a63f3084a69b20afb686fc0a02399f86a2cf44c928c6156", "c38511f42bdde80808e3f5db767c1603d695d4915cd54c485a7795e12463999f", "861487e9423885a7be3a62e09a79bb639382f48878e13b1dda63558c17a58f39"),
    "dome": ("08f07f5973a266427e3fa098a6f6ed8047141a32cd750de4ede3a0c3dfcfd740", "be29fdcf0472491223ff4b05ced9795aee9c846a09c5caeb33a57237a375493d", "cd4689d3d98e46a62f67d3bc84d46358584a2942a11a002b6d9b0c25c81e9b23"),
    "paradise": ("87cd0e26717c6ed0140f88eb7a45c90e851d7b91e19ceac3232f3b5896645b90", "b3267a4965104d1bb728f066ca814856bef524045374f1a0c3861fefb1b06f38", "d685e091b171f49841297be47e9f54e808634c5c42196542b34b6354debdec99"),
}
# 통합 지침 6절의 특례(에셋팩이 없을 때의 대조 값) — [x, y, w, h]
SPECIAL = {
    "center6": ([78.375, 78.375, 1097.25, 1097.25], [1088, 1088, 896, 896]),
    "retro_center": ([0, 0, 3072, 3072], [1024, 1024, 1024, 1024]),
    "dome_detail": ([0, 0, 2816, 2304], [910.2222222222222, 1024.0, 1251.5555555555557, 1024.0]),
    "paradise_detail": ([0, 0, 3456, 2304], [1081.1610845295056, 1121.9904306220096, 906.4114832535885, 604.274322169059]),
}

NEG = Control("V238", {
    "nolayer": "내부 층(중앙 원본 · 상세층)을 그리지 않는다 — D1 이 울어야 한다",
    "domeclip": "돔 상세층을 중앙 타일 범위로 자른다(등록 정보) — D2 가 울어야 한다",
    "smooth": "층을 항상 보간해 그린다 — D3 이 울어야 한다",
    "floor": "자동 카메라의 바닥(옛 그림 cover)을 없앤다(v237 의 최대 축소 화면이 달라진다) — A2 가 울어야 한다",
    "oldbounds": "카메라 경계를 옛 그림 범위로 둔다(월드 준비를 무시) — C1 이 울어야 한다",
    "eager": "로비에서 일곱 맵을 모두 받는다 — H1 이 울어야 한다",
    "nodrop": "C9Load.drop 을 끈다(앞 맵의 요청이 남는다) — H3 이 울어야 한다",
    "partial": "내부 층을 못 받아도 준비된 것으로 친다 — H4 가 울어야 한다",
    "nofallback": "기본 그림 갈래를 끈다 — H5 가 울어야 한다",
    "eagerequip": "구장을 적용하는 즉시(상점 장착) 맵을 받는다 — H6 이 울어야 한다",
    "nolevel": "축소 단계를 고르지 않는다(늘 원본 판) — D4 가 울어야 한다",
    "stalelv": "타일을 붙여도 월드 판의 단계를 다시 만들지 않는다 — W2 가 울어야 한다",
})
WANT = {"nolayer": "D1", "domeclip": "D2", "smooth": "D3", "floor": "A2", "oldbounds": "C1", "eager": "H1", "nodrop": "H3", "partial": "H4", "nofallback": "H5", "eagerequip": "H6", "nolevel": "D4", "stalelv": "W2"}
FLOW_OF = {"nolayer": "D", "domeclip": "D", "smooth": "D", "floor": "A", "oldbounds": "C", "eager": "H", "nodrop": "H", "partial": "H", "nofallback": "H", "eagerequip": "H", "nolevel": "D", "stalelv": "W"}
if NEG.on and NEG.m in WANT: NEG.expects(WANT[NEG.m])
REWRITE = {
    "nolayer": [("src/06-maps.js", "for(let i = 0; i < S.layers.length; i++){", "for(let i = 0; i < 0; i++){")],
    "domeclip": [("src/06-maps-reg.js", "w: [910.2222222222222, 1024, 1251.5555555555557, 1024]", "w: [1024, 1024, 1024, 1024]")],
    "smooth": [("src/06-maps.js", "ctx.imageSmoothingEnabled = Math.abs(dw / s[2]) * k < 1;", "ctx.imageSmoothingEnabled = true;")],
    "floor": [("src/06-render.js", "_autoZoomFloor=Math.max(_viewZoomMin, coverScale / bgScale);", "_autoZoomFloor=_viewZoomMin;")],
    "oldbounds": [("src/06-render.js", "if(b){ _mapX0=b[0];", "if(false){ _mapX0=b[0];")],
    "eager": [("src/00-preload.js", "if(typeof C9Maps !== 'undefined') C9Maps.want(G.player.stadium || 'empty', 4); } }catch(_){}", "if(typeof C9Maps !== 'undefined'){ ['retro','dome','town','school','pro','paradise'].forEach(k => C9Load.img(C9_MAP_REG.dir + k + '/lod768.webp', 4, true, 'game', true)); C9Maps.want(G.player.stadium || 'empty', 4); } } }catch(_){}")],
    "nodrop": [("src/00-preload.js", "const k = keyOf(abs(u)), e = C.get(k); if(!e) return false;", "return false;")],
    "partial": [("src/06-maps.js", "if(layers.some(ims => ims.some(im => !im))){ note(S, 'layer-fail'); return false; }", "void 0;")],
    "nofallback": [("src/06-render.js", "} else if(STADIUM && STADIUM.complete && STADIUM.naturalWidth>0){", "} else if(false){")],
    "eagerequip": [("src/06-render.js", "  STADIUM_KEY = s.key;", "  STADIUM_KEY = s.key; try{ C9Maps.want(s.key, 4); }catch(e){}")],
    "nolevel": [("src/06-maps.js", "function level(r, max){ let n = 0; while(r <= 0.5 && n < max){ r *= 2; n++; } return n; }", "function level(r, max){ return 0; }")],
    "stalelv": [("src/06-maps.js", "S.cell[i] = 3; S.wver++;", "S.cell[i] = 3;")],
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

# ───────────────────────── M · 파일 · 등록 정보 ─────────────────────────
def parse_reg_js():
    """생성된 등록 파일을 JSON 으로 읽는다(키에 따옴표를 붙이고 주석 · 선언을 걷어낸다)."""
    t = (ROOT / "src" / "06-maps-reg.js").read_text(encoding="utf-8")
    t = re.sub(r"/\*.*?\*/", "", t, flags=re.S)
    t = t[t.index("{"): t.rindex("}") + 1]
    t = re.sub(r"([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:", r'\1"\2":', t).replace("'", '"')
    t = re.sub(r",(\s*[}\]])", r"\1", t)
    return json.loads(t)

def flow_static():
    man_p = ROOT / "maps" / "1.0.0" / "manifest.json"
    if not man_p.is_file():
        ck("M1", "manifest 가 있다", False, str(man_p)); return
    man = json.loads(man_p.read_text(encoding="utf-8"))
    bad = []; nfiles = 0; total = 0
    for k in KEYS:
        e = man["maps"].get(k)
        if not e: bad.append((k, "manifest 에 없음")); continue
        sh = e["sourceHashes"]
        if (sh["world"], sh["center"], sh["detail"]) != APPROVED[k]: bad.append((k, "승인 해시와 다름"))
        if not all(e["checks"].values()): bad.append((k, "무손실 대조 실패 기록", e["checks"]))
        names = set(e["files"])
        tiles = [n for n in names if re.fullmatch(r"t\d\d\.webp", n)]
        if len(tiles) != 36 or not {"lod768.webp", "lod1536.webp"} <= names: bad.append((k, "타일/전체보기 개수", len(tiles)))
        for l in e["layers"]:
            for p in l["parts"]:
                if p[0] not in names: bad.append((k, "층 조각 없음", p[0]))
        for n, f in e["files"].items():
            p = ROOT / "maps" / "1.0.0" / k / n; nfiles += 1; total += f["bytes"]
            if not p.is_file() or p.stat().st_size != f["bytes"] or sha(p) != f["sha256"]: bad.append((k, n, "디스크와 manifest 불일치"))
        extra = [p.name for p in (ROOT / "maps" / "1.0.0" / k).glob("*") if p.name not in names]
        if extra: bad.append((k, "manifest 에 없는 파일", extra[:3]))
        bp = ROOT / e["base"]["file"]
        if not bp.is_file() or sha(bp) != e["base"]["sha256"]: bad.append((k, "기본 그림 불일치"))
    MEAS["bytes"] = {k: man["maps"][k]["bytes"] for k in KEYS if k in man["maps"]}
    MEAS["base_bytes"] = {k: man["maps"][k]["base"]["bytes"] for k in KEYS if k in man["maps"]}
    ck("M1", f"승인 해시 20개 · 파생 파일 {nfiles}개가 manifest 그대로({total / 1e6:.1f} MB) · 맵마다 타일 36 + 전체보기 2 + 내부 층 · 무손실 대조 기록", not bad and nfiles > 0, J(bad[:4]))

    reg = parse_reg_js(); bad = []; src = "지침 6절 특례"
    pack_reg = None
    if (PACK / "integration" / "map_registry.json").is_file():
        pack_reg = json.loads((PACK / "integration" / "map_registry.json").read_text(encoding="utf-8")); src = "에셋팩 map_registry.json"
    for k in KEYS:
        m = reg["maps"].get(k)
        if not m: bad.append((k, "등록 없음")); continue
        kinds = [l["k"] for l in m["layers"]]
        if kinds != (["center"] if k == "retro" else ["center", "detail"]): bad.append((k, "층 구성", kinds))
        for l in m["layers"]:      # 조각이 그림 전체를 겹침 없이 덮는가
            W, H = l["size"]; area = sum(p[3] * p[4] for p in l["p"])
            xs = sorted(set(p[1] for p in l["p"]) | {W}); ys = sorted(set(p[2] for p in l["p"]) | {H})
            if area != W * H or xs[0] != 0 or ys[0] != 0 or any(p[1] + p[3] > W or p[2] + p[4] > H for p in l["p"]): bad.append((k, l["k"], "조각이 전체를 덮지 않음"))
        if pack_reg:
            pm = pack_reg["maps"][k]; T = pm["worldToOriginalImage"]
            # v240: 등록값은 packT 로 그대로 남고, 그리는 변환 t 는 그것을 원본 비율로 편 것이다(가로 배율 = 세로 배율 · 틀 가운데의 월드 점은 그대로).
            PT = [T["scaleX"], T["scaleY"], T["translateX"], T["translateY"]]
            if m.get("packT") != PT: bad.append((k, "등록 변환(packT)", m.get("packT")))
            fy = PT[0] / PT[1]; OH = pm["originalImagePixelSize"][1]
            UT = PT if PT[0] == PT[1] else [PT[0], PT[0], PT[2], OH / 2 + (PT[3] - OH / 2) * fy]
            if not all(abs(a - b) <= 1e-9 * max(1.0, abs(b)) for a, b in zip(m["t"], UT)) or abs(m.get("fy", 0) - (1.0 if PT[0] == PT[1] else fy)) > 1e-12: bad.append((k, "변환(원본 비율)", m["t"], m.get("fy")))
            if m["orig"] != pm["originalImagePixelSize"]: bad.append((k, "옛 그림 크기"))
            pl = [l for l in pm["layers"] if l["kind"] != "world"]
            for a, b in zip(m["layers"], pl):
                if [float(v) for v in a["s"]] != [float(v) for v in b["sourceRect"]] or [float(v) for v in a["w"]] != [float(v) for v in b["worldRect"]]: bad.append((k, a["k"], a["s"], a["w"]))
            if len(m["layers"]) != len(pl): bad.append((k, "층 수", len(m["layers"]), len(pl)))
        else:
            c = m["layers"][0]; exp = SPECIAL["retro_center"] if k == "retro" else SPECIAL["center6"]
            if [float(v) for v in c["s"]] != [float(v) for v in exp[0]] or [float(v) for v in c["w"]] != [float(v) for v in exp[1]]: bad.append((k, "center", c["s"], c["w"]))
            if k in ("dome", "paradise"):
                d = m["layers"][1]; exp = SPECIAL[k + "_detail"]
                if [float(v) for v in d["s"]] != [float(v) for v in exp[0]] or [float(v) for v in d["w"]] != [float(v) for v in exp[1]]: bad.append((k, "detail", d["s"], d["w"]))
    dome = reg["maps"]["dome"]["layers"][1]["w"]; par = reg["maps"]["paradise"]["layers"][1]
    spec = dome[0] < 1024 and dome[0] + dome[2] > 2048 and abs(par["w"][2] / par["w"][3] - 1.5) < 1e-9 and par["size"] == [3456, 2304]
    ck("M2", f"등록 정보 = 레지스트리({src}) — 등록 변환(packT) · 그리는 변환 = 그것을 원본 비율로 편 것(v240) · 층 사각형 그대로 · 청춘 2층 · 돔 상세는 중앙 타일 밖 양옆까지 · 파라다이스 3:2 · 조각이 전체를 덮는다", not bad and spec, J(bad[:4]))

    mg = ROOT / "callup-nine-merged.html"
    if not mg.is_file():
        ck("M3", "합본이 있다", False, "npm run build 뒤에 다시"); return
    txt = mg.read_text(encoding="utf-8", errors="replace")
    fresh = all(s in txt for s in ("const C9Maps = (", "function refreshMapBounds(", "function panLimits(", "const C9_MAP_REG = {", "_layers: () =>", "_level(img){"))
    _v = re.search(r"<title>콜업나인 v(\d+)</title>", txt)      # v238 로 못박혀 있었다 — 뒤 회차(v239 · v240)의 합본에서 늘 틀렸다
    fresh = fresh and bool(_v) and int(_v.group(1)) >= 238
    n_base = len(re.findall(r"src:'data:image/webp;base64,", txt))
    old = re.findall(r"stadium-[1-7]-[a-z]+\.(?:png|jpe?g)['\"]", txt)
    rel = "dir: 'maps/1.0.0/'" in txt
    MEAS["merged_bytes"] = mg.stat().st_size
    ck("M3", f"합본 — 지금 소스 · 기본 그림 7장이 문서 안 · 옛 구장 그림 참조 0 · 맵 주소는 상대 경로({mg.stat().st_size / 1e6:.1f} MB)", fresh and n_base == 7 and not old and rel, J(dict(fresh=fresh, base=n_base, old=old[:2], rel=rel)))

# ───────────────────────── 브라우저 공용 ─────────────────────────
HOOK = r"""()=>{ if(window.__v238) return; const L = window.__v238 = { rec: null };
  window.__viewDiag = true;
  const o = ctx.drawImage;
  ctx.drawImage = function(img){ try{ const a = arguments;
      if(L.rec && a.length === 9){ const w = img.naturalWidth || img.width || 0, h = img.naturalHeight || img.height || 0;
        /* v238 축소 단계: 판은 원본(단계 0)이거나 그 절반 사본들이다 — 어느 판의 몇 번째 단계인지 묻고, sourceRect 는 원본 좌표로 되돌려 적는다 */
        const lv = (typeof C9Maps !== 'undefined' && C9Maps._level) ? C9Maps._level(img) : null;
        const base = (typeof STADIUM !== 'undefined' && img === STADIUM), world = !!(lv && lv.world), layer = !!(lv && lv.layer >= 0);
        const fx = lv ? lv.f[0] : 1, fy = lv ? lv.f[1] : 1, LS = lv ? C9Maps._levels() : null;
        /* 구장 그림(기본 · 월드 판 · 내부 층)이거나, 원본에서 900픽셀 넘게 떠 그리는 큰 그림(선수 아틀라스의 128칸은 아니다) */
        if(base || world || layer || (w >= 900 && a[3] >= 900)) L.rec.push({ tag: img.tagName, w: lv ? lv.full[0] : w, h: lv ? lv.full[1] : h, s: [a[1] / fx, a[2] / fy, a[3] / fx, a[4] / fy], d: [a[5], a[6], a[7], a[8]],
          sm: this.imageSmoothingEnabled, q: this.imageSmoothingQuality, base, world, layer, n: lv ? lv.n : 0, nmax: lv ? (lv.world ? LS.world[1] : LS.layers[lv.layer].length - 1) : 0 }); } }catch(e){}
    return o.apply(this, arguments); };
}"""
FRAME = r"""async ()=>{ const L = window.__v238; await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  L.rec = []; await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); const rec = L.rec; L.rec = null;
  const n = rec.findIndex((c, i) => i > 0 && (c.world || c.base));      // 한 프레임 몫만(다음 프레임의 첫 배경 호출 앞까지)
  return { calls: n > 0 ? rec.slice(0, n) : rec, g: [bgX, bgY, bgScale], css: (typeof _cvCssRatio !== 'undefined') ? _cvCssRatio : null, vs: window.__viewState, cv: [cvW, cvH],
           st: (typeof C9Maps !== 'undefined') ? C9Maps._state() : null }; }"""
SWITCH = r"""async (k)=>{ G.player.stadium = k; if(!G.player.ownedStadiums.includes(k)) G.player.ownedStadiums.push(k);
  applyStadiumConfig(k); refitField();
  let ok = null; if(typeof C9Maps !== 'undefined'){ ok = await C9Maps.want(k, 1); }
  else { const t0 = performance.now(); while(!(STADIUM && STADIUM.complete && STADIUM.naturalWidth) && performance.now() - t0 < 20000) await new Promise(r => setTimeout(r, 50)); }
  return ok; }"""
ZOOM = r"""async (u)=>{ if(u === 'ui200') u = 2 / idleZoom(); if(u === 'min') u = 0.01;
  _uzSmooth = false; userPanX = 0; userPanY = 0; _uzWanted = u; _uzTarget = u; applyUserZoom(u); resetCamera();
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => requestAnimationFrame(r))));
  _uzTarget = Math.max(_zoomMinDyn, Math.min(ZOOM_MAX, u)); applyUserZoom(u);
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); return userZoom; }"""

def open_game(br, vw, vh, dsf, port=None, page="game.html", routes=None, rewrite=True):
    ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf)
    pg = ctx.new_page(); errs = []; reqs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.on("request", lambda r: reqs.append(r.url) if "/maps/" in r.url else None)
    if rewrite and NEG.on and NEG.m in REWRITE:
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
    pg.goto(f"http://127.0.0.1:{port or PORT}/{page}", wait_until="load", timeout=240000); pg.wait_for_timeout(1200)
    pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){} G._openingStarted=true;}")
    return ctx, pg, errs, reqs

def into_game(pg, key):
    pg.evaluate("(k)=>{ G.player.stadium = k; if(!G.player.ownedStadiums.includes(k)) G.player.ownedStadiums.push(k); }", key)
    ok = enter_game(pg, 90000)
    if ok: pg.wait_for_timeout(1500); pg.evaluate(HOOK)
    return ok

# ───────────────────────── D · 그리기 ─────────────────────────
def flow_draw(br):
    reg = parse_reg_js()
    ctx, pg, errs, reqs = open_game(br, 1280, 800, 1)
    if not into_game(pg, "empty"):
        ck("D1", "경기 진입", False); ctx.close(); return errs
    bad1 = []; bad2 = []; bad3 = []; bad4 = []; n_calls = 0; sm_seen = {True: 0, False: 0}; lv_seen = {"world0": 0, "world+": 0, "layer0": 0, "layer+": 0}
    for k in KEYS:
        ok = pg.evaluate(SWITCH, k)
        if not ok: bad1.append((k, "준비 안 됨")); continue
        m = reg["maps"][k]; sx, sy, tx, ty = m["t"]
        exp = [("world", 3072, 3072, [0, 0, 3072, 3072], [0, 0, 3072, 3072])] + [(l["k"], l["size"][0], l["size"][1], l["s"], l["w"]) for l in m["layers"]]
        for z in (1, "ui200", "min"):
            pg.evaluate(ZOOM, z); pg.wait_for_timeout(120)
            f = pg.evaluate(FRAME); C = f["calls"]; g = f["g"]; n_calls += len(C)
            if any(c["base"] for c in C): bad1.append((k, z, "기본 그림을 같이 그림"))
            if len(C) != len(exp) or not C or not C[0]["world"]:
                bad1.append((k, z, [(c["tag"], c["w"], c["h"]) for c in C])); continue
            kz = f["vs"]["draw"] * f["css"]
            for c, e in zip(C, exp):
                if (c["w"], c["h"]) != (e[1], e[2]): bad1.append((k, z, e[0], c["w"], c["h"])); continue
                s, w = e[3], e[4]
                d = [g[0] + (tx + sx * w[0]) * g[2], g[1] + (ty + sy * w[1]) * g[2], sx * w[2] * g[2], sy * w[3] * g[2]]
                if not all(close(a, b, 1e-6 * max(1.0, abs(b))) for a, b in zip(c["s"], s)) or not all(close(a, b, 1e-4) for a, b in zip(c["d"], d)):
                    bad2.append((k, z, e[0], [round(v, 3) for v in c["d"]], [round(v, 3) for v in d]))
                want_sm = abs(d[2] / s[2]) * kz < 1
                sm_seen[want_sm] += 1
                if bool(c["sm"]) != want_sm: bad3.append((k, z, e[0], c["sm"], round(abs(d[2] / s[2]) * kz, 3)))
                # D4 축소 단계 — r = 백버퍼 픽셀 / 원본 픽셀(두 축의 기하평균). 보간할 때 r 이 0.5 이하면 절반 단계로(단계마다 두 배 · 마지막 단계까지).
                r = math.sqrt(abs(d[2] * d[3] / (s[2] * s[3]))) * f["vs"]["draw"]; want_n = 0
                if c["sm"]:
                    rr = r
                    while rr <= 0.5 and want_n < c["nmax"]: rr *= 2; want_n += 1
                lv_seen[("world" if c["world"] else "layer") + ("+" if want_n else "0")] += 1
                near = c["sm"] and any(abs(r * 2 ** i - 0.5) < 1e-6 for i in range(4))      # 문턱에 꼭 걸린 표본은 어느 쪽이어도 된다
                if (c["n"] != want_n and not near) or c["q"] != "low": bad4.append((k, z, e[0], c["n"], want_n, round(r, 4), c["q"]))
    ck("D1", f"층 순서 · 개수 — 월드 판 → 중앙 원본 → 상세층(청춘은 둘) · 기본 그림 겹침 0 · 7맵 × 3배율 · 호출 {n_calls}", not bad1 and n_calls >= 7 * 3 * 2, J(bad1[:4]))
    ck("D2", "배치식 — 각 층의 sourceRect · 목적지가 레지스트리 식 그대로(돔 양옆 확장 · 파라다이스 3:2 포함)", not bad2 and n_calls >= 7 * 3 * 2, J(bad2[:3]))
    ck("D3", f"샘플링 — 원본 1픽셀 < CSS 1픽셀일 때만 보간(보간 {sm_seen[True]} · 선명 {sm_seen[False]})", not bad3 and sm_seen[True] > 0 and sm_seen[False] > 0, J(bad3[:4]))
    ck("D4", f"축소 단계 — 줄여 그릴 때 '단계 픽셀 ↔ 백버퍼 픽셀' 이 0.5 ~ 1배인 단계를 고른다 · 품질 low(밉맵 없음) · 표본 {J(lv_seen)}",
       not bad4 and all(v > 0 for v in lv_seen.values()), J(bad4[:4]))
    ctx.close(); return errs

# ───────────────────────── A · v237 대조 ─────────────────────────
GEO = r"""()=>{ const vs = window.__viewState || {}; return { g: [bgX, bgY, bgScale, vX, vY, vSx, vSy, cvW, cvH], view: vs.view,
  L: (vs.bgL != null) ? vs.bgL : vs.mapL, T: (vs.bgT != null) ? vs.bgT : vs.mapT, K: (vs.bgK != null) ? vs.bgK : (vs.mapR - vs.mapL) / BG_W, wide: !!vs.wide, uz: userZoom, visH: vs.visH }; }"""
VIEWS = [(390, 844, 3), (768, 1024, 2), (1280, 800, 1), (1920, 1080, 1)]
ZS = (1, "ui200", "min237")      # 기본 · UI 200% · v237 의 최대 축소(옛 그림이 화면에 꼭 맞는 배율)
def flow_ab(br):
    # v240: 눌려 있던 네 맵(empty · town · retro · paradise)은 그림을 원본 비율로 펴면서 경기 좌표의 세로가 같이 움직였다 — v237 과 숫자가 같을 수 없다.
    #   그 맵들의 계약(선수가 같은 그림 점에 선다 · 크기 기준은 표 그대로)은 verify_v240 G2 · G3 · F1 이 본다. 여기서는 비율이 그대로인 맵만 견준다.
    _reg = parse_reg_js()
    AB = [k for k in KEYS if abs(_reg["maps"][k].get("fy", 1) - 1) < 1e-9]
    if not V237.is_file():
        ck("A1", "v237 납품본이 있다(없으면 대조 불가 — 표본 0 은 통과가 아니다)", False, str(V237)); return []
    srv2 = serve(str(V237.parent), PORT + 1)
    allerrs = []; bad1 = []; bad2 = []; n = 0; n2 = 0; skipped = []
    try:
        for vw, vh, dsf in (VIEWS if not NEG.on else VIEWS[2:]):
            data = {}; zmin = {}      # zmin: v237 이 허용하던 최대 축소(사용자 배율 하한) — 새 빌드에 같은 값을 넣는다
            for tag, port, page in (("old", PORT + 1, V237.name), ("new", PORT, "game.html")):
                ctx, pg, errs, _ = open_game(br, vw, vh, dsf, port=port, page=page, rewrite=(tag == "new"))
                if not into_game(pg, "empty"):
                    bad1.append((vw, tag, "경기 진입 실패")); ctx.close(); continue
                for k in AB:
                    pg.evaluate(SWITCH, k)
                    for z in ZS:
                        if z == "min237":
                            if tag == "old": zmin[k] = pg.evaluate("()=>_zoomMinDyn")
                            if k not in zmin: continue
                            pg.evaluate(ZOOM, zmin[k])
                        else: pg.evaluate(ZOOM, z)
                        pg.wait_for_timeout(100)
                        data[(tag, k, z)] = pg.evaluate(GEO)
                allerrs += errs; ctx.close()
            for k in AB:
                for z in ZS:
                    a, b = data.get(("old", k, z)), data.get(("new", k, z))
                    if not a or not b: bad1.append((vw, k, z, "표본 없음")); continue
                    n += 1
                    if not all(close(x, y, 1e-6) for x, y in zip(a["g"], b["g"])): bad1.append((vw, k, z, a["g"], b["g"]))
                    # 보이는 필드 높이(전술창 상태)가 다르면 같은 상태가 아니다 — 견줄 수 없는 표본으로 따로 센다(빌드 차이가 아니다)
                    if abs((a.get("visH") or 0) - (b.get("visH") or 0)) > 0.5:
                        skipped.append((vw, k, z, a.get("visH"), b.get("visH"))); continue
                    n2 += 1
                    dv, dl, dt, dk = abs(a["view"] - b["view"]), abs(a["L"] - b["L"]), abs(a["T"] - b["T"]), abs(a["K"] - b["K"])
                    if dv > 1e-6 or dk > 1e-6 or dl > 0.51 or dt > 0.51:
                        bad2.append((vw, k, z, dict(view=(a["view"], b["view"]), L=(a["L"], b["L"]), T=(a["T"], b["T"]), K=(a["K"], b["K"]))))
    finally:
        srv2.shutdown()
    MEAS["ab"] = dict(samples=n, compared=n2, state_mismatch=skipped)
    ck("A1", f"v237 대조 · 경기 좌표 — bgX · bgY · bgScale · vX · vY · vSx · vSy · 캔버스가 같다(비율이 그대로인 맵 {J(AB)} · {n} 표본)", not bad1 and len(AB) == 3 and n >= (len(AB) * len(ZS) * (4 if not NEG.on else 2)), J(bad1[:3]))
    ck("A2", f"v237 대조 · 화면 — 표시 배율 · 옛 그림 자리(왼쪽 · 위 · 축척)가 같다({n2} 표본 · 전술창 상태가 달라 견주지 못한 것 {len(skipped)})", not bad2 and n2 >= 0.85 * n and n > 0, J(bad2[:3]))
    return allerrs

# ───────────────────────── W · 월드 판 = 원본 월드 ─────────────────────────
HASH = r"""async (hole)=>{ const ok = await C9Maps._fill(); const wc = C9Maps._world(); const x = wc.getContext('2d');
  if(hole){ x.fillStyle = '#000'; x.fillRect(hole[0], hole[1], hole[2], hole[3]); }
  const d = x.getImageData(0, 0, wc.width, wc.height).data; const h = await crypto.subtle.digest('SHA-256', d.buffer);
  return { ok, w: wc.width, hex: [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, '0')).join(''), st: C9Maps._state() }; }"""
# 축소 단계의 신선도 — 타일이 덜 붙은 때 단계를 한 번 만들어 두고(낡을 사본), 남은 타일을 다 붙인 뒤 다시 달라고 해 원본의 2×2 · 4×4 평균과 견준다.
LVCHK = r"""async ()=>{ const st0 = C9Maps._state().cells.slice(); C9Maps._worldLevel(2);
  const ok = await C9Maps._fill(); const wc = C9Maps._world(), l1 = C9Maps._worldLevel(1), l2 = C9Maps._worldLevel(2);
  const px = c => c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
  const cmp = (full, fw, lv, lw, lh, k, step) => { let mx = 0, n = 0; for(let y = 3; y < lh - 3; y += step) for(let x = 3; x < lw - 3; x += step){ n++;
      for(let ch = 0; ch < 3; ch++){ let s = 0; for(let j = 0; j < k; j++) for(let i = 0; i < k; i++) s += full[((y * k + j) * fw + x * k + i) * 4 + ch];
        const d = Math.abs(s / (k * k) - lv[(y * lw + x) * 4 + ch]); if(d > mx) mx = d; } } return [mx, n]; };
  const F = px(wc), out = { ok, st0, w1: cmp(F, wc.width, px(l1), l1.width, l1.height, 2, 7), w2: cmp(F, wc.width, px(l2), l2.width, l2.height, 4, 5), sizes: [l1.width, l2.width], layers: [] };
  return out; }"""
LVLAYER = r"""()=>{ const out = []; const px = c => c.getContext('2d').getImageData(0, 0, c.width, c.height).data; const sizes = C9Maps._levels().layers;
  for(let l = 0; l < sizes.length; l++){ const c = C9Maps._layerLevel(l, 1), full = C9Maps._layers()[l]; if(!c) continue; const lv = { layer: l };
    if(full.width % 2 || full.height % 2) continue; const F = px(full), Lp = px(c); let mx = 0, n = 0;
    for(let y = 3; y < c.height - 3; y += 9) for(let x = 3; x < c.width - 3; x += 9){ n++;
      /* 투명도가 있는 층 — 캔버스는 알파를 곱한 값으로 평균한다: 색은 Σ(색 × 알파) / Σ알파, 알파는 평균. 거의 투명한 점의 색은 견주지 않는다(되돌린 값의 정밀도가 없다) */
      let sa = 0; const o = [0, 0, 0];
      for(let j = 0; j < 2; j++) for(let i = 0; i < 2; i++){ const q = ((y * 2 + j) * full.width + x * 2 + i) * 4, al = F[q + 3]; sa += al; o[0] += F[q] * al; o[1] += F[q + 1] * al; o[2] += F[q + 2] * al; }
      const q = (y * c.width + x) * 4; let d = Math.abs(sa / 4 - Lp[q + 3]); if(d > mx) mx = d;
      if(sa / 4 >= 96) for(let ch = 0; ch < 3; ch++){ d = Math.abs(o[ch] / sa - Lp[q + ch]); if(d > mx) mx = d; } }
    out.push([lv.layer, mx, n]); }
  return { out, sizes }; }"""
def world_ref(key, hole):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    p = PACK / "assets" / key / "world_3072.png"
    if p.is_file():
        im = Image.open(p).convert("RGB"); src = "승인 PNG"
    else:
        im = Image.new("RGB", (3072, 3072)); src = "무손실 타일"
        for r in range(6):
            for c in range(6):
                t = Image.open(ROOT / "maps" / "1.0.0" / key / f"t{r}{c}.webp").convert("RGB"); im.paste(t, (c * 512, r * 512))
    im = im.convert("RGBA")
    if hole: im.paste((0, 0, 0, 255), (hole[0], hole[1], hole[0] + hole[2], hole[1] + hole[3]))
    return hashlib.sha256(im.tobytes()).hexdigest(), src
def flow_world(br):
    reg = parse_reg_js()
    ctx, pg, errs, reqs = open_game(br, 1280, 800, 1)
    if not into_game(pg, "empty"):
        ck("W1", "경기 진입", False); ctx.close(); return errs
    bad = []; src = ""; n = 0; bad_lv = []; n_lv = 0; mx_lv = 0.0; stale_able = 0
    for k in KEYS:
        if not pg.evaluate(SWITCH, k): bad.append((k, "준비 안 됨")); continue
        hole = reg["maps"][k]["hole"]
        # W2 — 구멍을 검게 칠하기 전에(HASH 가 판을 고친다)
        ly = pg.evaluate(LVLAYER); lv = pg.evaluate(LVCHK); n_lv += 1
        if lv["st0"][3] < 36: stale_able += 1
        worst = max([lv["w1"][0], lv["w2"][0]] + [o[1] for o in ly["out"]]); mx_lv = max(mx_lv, worst)
        if not lv["ok"] or lv["w1"][0] > 2.5 or lv["w2"][0] > 3.5 or any(o[1] > 2.5 for o in ly["out"]) or lv["w1"][1] < 20000 or not ly["out"]:
            bad_lv.append((k, lv["ok"], lv["w1"], lv["w2"], ly["out"]))
        r = pg.evaluate(HASH, hole); ref, src = world_ref(k, hole); n += 1
        if not r["ok"] or r["hex"] != ref or r["st"]["cells"][3] != 36: bad.append((k, r["ok"], r["hex"][:12], ref[:12], r["st"]["cells"]))
    ck("W1", f"월드 판 = 원본 월드 — 타일 36장을 붙인 3072² 판의 픽셀 해시가 {src}와 같다(구멍 제외 · {n}맵)", not bad and n == 7, J(bad[:3]))
    ck("W2", f"축소 단계 = 원본의 평균 — 타일을 마저 붙인 뒤의 월드 1/2 · 1/4 단계와 층의 1/2 단계가 원본 2×2 · 4×4 평균과 같다(최대 차 {mx_lv:.2f} / 255 · {n_lv}맵 · 낡을 수 있던 맵 {stale_able})",
       not bad_lv and n_lv == 7 and stale_able >= 5, J(bad_lv[:2]))
    MEAS["levels"] = dict(max_diff=round(mx_lv, 2), maps=n_lv)
    ctx.close(); return errs

# ───────────────────────── C · 카메라 ─────────────────────────
EDGE = r"""()=>{ const vs = window.__viewState, W = cvW, H = Math.round(vs.visH);
  const frac = d => { let n = 0; for(let i = 0; i < d.length; i += 4) if(d[i] === 8 && d[i + 1] === 16 && d[i + 2] === 28) n++; return n / (d.length / 4); };
  const mz = manualViewZoom();
  return { vs, cv: [W, H], zmin: _zoomMinDyn, uz: userZoom, manual: mz, fitM: Math.min(Math.abs(_mapW * bgScale * mz - cvW), Math.abs(_mapH * bgScale * mz - vs.visH)), px: [frac(ctx.getImageData(0, 1, W, 1).data), frac(ctx.getImageData(0, H - 2, W, 1).data), frac(ctx.getImageData(1, 0, 1, H).data), frac(ctx.getImageData(W - 2, 0, 1, H).data)] }; }"""
PAN = r"""async (dir)=>{ const lim = panLimits(); userPanX = dir[0] * lim.x; userPanY = dir[1] * lim.y;
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); return true; }"""
def flow_camera(br):
    allerrs = []; bad = []; n = 0; gain = []
    plans = [((390, 844, 3), KEYS), ((768, 1024, 2), ["school", "dome"]), ((1280, 800, 1), ["empty", "paradise"]), ((1920, 1080, 1), ["town", "retro"])]
    if NEG.on: plans = plans[2:3]
    for (vw, vh, dsf), keys in plans:
        ctx, pg, errs, _ = open_game(br, vw, vh, dsf)
        if not into_game(pg, keys[0]):
            bad.append((vw, "경기 진입 실패")); ctx.close(); continue
        def cover(tag, k):
            nonlocal n
            e = pg.evaluate(EDGE); vs = e["vs"]; n += 1
            okc = vs["mapL"] <= 0.75 and vs["mapR"] >= e["cv"][0] - 0.75 and vs["mapT"] <= 0.75 and vs["mapB"] >= e["cv"][1] - 0.75 and max(e["px"]) < 0.02
            if not okc: bad.append((vw, k, tag, [round(vs[x], 1) for x in ("mapL", "mapR", "mapT", "mapB")], e["cv"], [round(x, 3) for x in e["px"]]))
            return e
        for k in keys:
            if not pg.evaluate(SWITCH, k): bad.append((vw, k, "준비 안 됨")); continue
            # 최대 축소 — 전술창이 움직이는 동안에는 하한이 따라 움직이고 사용자 줌이 부드럽게 쫓아간다(v198). 가라앉을 때까지 다시 댄다.
            for _try in range(6):
                pg.evaluate(ZOOM, "min"); pg.wait_for_timeout(150)
                if pg.evaluate("()=>Math.abs(manualViewZoom() - _viewZoomMin) < 1e-6"): break
                pg.wait_for_timeout(400)
            e = cover("최대 축소", k); vs = e["vs"]
            # 월드 cover 까지 내려갔는가 — 한 축은 화면에 꼭 맞고, 옛 하한(floor)보다 넓다
            # (경기 중 자동 카메라가 당겨 있을 수 있으므로 '대기 카메라의 표시 배율'로 잰다 — 실제 표시 배율은 그 이상이면 된다)
            fit = e["fitM"]
            if not (vs["wide"] and fit <= 1.5 and e["manual"] < vs["floor"] - 1e-3 and close(e["manual"], vs["min"], 1e-6) and vs["view"] >= vs["min"] - 1e-9 and vs["view"] < vs["floor"]): bad.append((vw, k, "월드 cover 아님", round(fit, 2), e["manual"], vs["view"], vs["min"], vs["floor"]))
            gain.append((vw, k, round(vs["floor"] / vs["min"], 2)))
            for z in (1, "ui200"):
                pg.evaluate(ZOOM, z)
                for dx, dy, want in ((1, 1, ("mapL", "mapT")), (-1, 1, ("mapR", "mapT")), (1, -1, ("mapL", "mapB")), (-1, -1, ("mapR", "mapB"))):
                    pg.evaluate(PAN, [dx, dy]); e = cover(f"{z} 모서리 {dx},{dy}", k); vs = e["vs"]
                    tgt = {"mapL": 0, "mapT": 0, "mapR": e["cv"][0], "mapB": e["cv"][1]}
                    if any(abs(vs[w] - tgt[w]) > 1.0 for w in want): bad.append((vw, k, z, "모서리에 닿지 않음", (dx, dy), [round(vs[w], 1) for w in want]))
            pg.evaluate(ZOOM, 1)
        # 크기 변경 뒤에도
        pg.set_viewport_size({"width": max(360, int(vw * 0.72)), "height": vh}); pg.wait_for_timeout(900)
        pg.evaluate(ZOOM, "min"); pg.wait_for_timeout(150); cover("크기 변경 뒤 최대 축소", keys[-1])
        pg.evaluate(ZOOM, 1); pg.wait_for_timeout(100); cover("크기 변경 뒤 기본", keys[-1])
        # 전술창을 접고 펼 때(보이는 필드 높이가 바뀐다)
        for step in ("toggleTacticFold", "tacticExpand", "tacticExpand"):
            pg.evaluate("(f)=>{ try{ if(typeof window[f] === 'function') window[f](); }catch(e){} }", step); pg.wait_for_timeout(700)
            pg.evaluate(ZOOM, "min"); pg.wait_for_timeout(150); cover(f"전술창 {step} 뒤 최대 축소", keys[-1])
            pg.evaluate(ZOOM, 1); pg.wait_for_timeout(100); cover(f"전술창 {step} 뒤 기본", keys[-1])
        allerrs += errs; ctx.close()
    MEAS["zoom_gain"] = gain
    ck("C1", f"카메라 — 최대 축소가 월드 cover(옛 하한의 {min(g[2] for g in gain) if gain else 0}~{max(g[2] for g in gain) if gain else 0}배 넓게) · 네 모서리 팬이 월드 끝에 닿음 · 빈 곳 0(상태 · 가장자리 픽셀) · 크기 변경 뒤에도 — {n} 표본", not bad and n >= (20 if NEG.on else 100), J(bad[:3]))
    return allerrs

# ───────────────────────── H · 로딩 ─────────────────────────
def first_play_files(reg, k):
    m = reg["maps"][k]; r0, c0, r1, c1 = m["core"]
    return {"lod768.webp"} | {p[0] for l in m["layers"] for p in l["p"]} | {f"t{r}{c}.webp" for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)}
def flow_load(br):
    reg = parse_reg_js(); man = json.loads((ROOT / "maps" / "1.0.0" / "manifest.json").read_text(encoding="utf-8"))
    allerrs = []
    mode = NEG.m if NEG.on else ""
    # ── H1 · H2: 새 문맥 · 10 Mbps — 로비 → 대전 → 경기
    if mode in ("", "eager"):
        ctx, pg, errs, reqs = open_game(br, 390, 844, 3)
        key = "school"
        pg.evaluate("(k)=>{ G.player.stadium = k; if(!G.player.ownedStadiums.includes(k)) G.player.ownedStadiums.push(k); }", key)
        from _game_harness import SETUP
        pg.evaluate(SETUP)
        cdp = ctx.new_cdp_session(pg); cdp.send("Network.enable")
        pg.evaluate("()=>{ C9Maps._release(); }"); del reqs[:]
        cdp.send("Network.clearBrowserCache")
        cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 40, "downloadThroughput": 10e6 / 8, "uploadThroughput": 2e6 / 8})
        pg.evaluate(r"""()=>{ window.__h2 = { bad: [], n: 0, tReady: null, tGame: null, t0: performance.now(), baseFrames: 0 };
          window.__viewDiag = true;
          const tick = () => { const H = window.__h2, st = C9Maps._state(), vs = window.__viewState, scr = currentScreen(); H.n++;
            if(scr === 'game' && H.tGame == null) H.tGame = Math.round(performance.now() - H.t0);
            if(st && st.state === 'ready' && H.tReady == null) H.tReady = Math.round(performance.now() - H.t0);
            if(scr === 'game' && vs){ if(vs.wide && !(st && st.state === 'ready' && st.layers.length === C9_MAP_REG.maps[st.key].layers.length && st.cells[0] === 0)) H.bad.push([Math.round(performance.now() - H.t0), st && st.state]);
              if(!vs.wide) H.baseFrames++; }
            if(!H.stop) requestAnimationFrame(tick); };
          requestAnimationFrame(tick); goScreen('lobby'); }""")
        pg.wait_for_timeout(600)
        t0 = time.time(); pg.evaluate("()=>{ window.__h2.t0 = performance.now(); startBattle(); }")
        from _game_harness import CLICK_FACEOFF_START_JS, FACEOFF_START_WORDS
        t_game = None
        while time.time() - t0 < 90:
            scr = pg.evaluate("()=>currentScreen()")
            if scr == "faceoff" and pg.evaluate("()=>!!(G.battle && G.battle.playerDeck)"): pg.evaluate(CLICK_FACEOFF_START_JS, list(FACEOFF_START_WORDS))
            st = pg.evaluate("()=>C9Maps._state()")
            if scr == "game" and st and st["state"] in ("ready", "fail"): break
            pg.wait_for_timeout(300)
        pg.wait_for_timeout(2500)
        h = pg.evaluate("()=>{ window.__h2.stop = true; return window.__h2; }"); st = pg.evaluate("()=>C9Maps._state()")
        got = [u.split("/maps/1.0.0/")[1] for u in reqs if "/maps/1.0.0/" in u]
        folders = sorted(set(g.split("/")[0] for g in got)); names = set(g.split("/")[1] for g in got if g.startswith(key + "/"))
        fp = first_play_files(reg, key); extra = sorted(names - fp)
        fbytes = sum(man["maps"][key]["files"][n]["bytes"] for n in names if n in man["maps"][key]["files"])
        MEAS["first_play_10mbps"] = dict(map=key, view="390x844@3", ready_ms=h["tReady"], game_ms=h["tGame"], frames_on_base=h["baseFrames"], requested=len(names), bytes=fbytes, first_play_bytes=man["maps"][key]["bytes"]["firstPlay"], extra_tiles=extra)
        ok1 = folders == [key] and fp <= names and all(re.fullmatch(r"t\d\d\.webp|lod1536\.webp", n) for n in extra) and len(extra) <= 12 and st and st["state"] == "ready"
        ck("H1", f"지금 맵만 — 요청 폴더 {folders} · 첫 경기 몫 {len(fp)}개 전부 · 그 밖은 화면에 든 타일 {len(extra)}개뿐 · {fbytes / 1e6:.1f} MB(10 Mbps 에서 준비 {h['tReady']} ms · 경기 화면 {h['tGame']} ms)", ok1, J(dict(folders=folders, missing=sorted(fp - names)[:4], extra=extra[:6], st=st and st["state"])))
        if mode == "":
            ck("H2", f"한 번에 전환 — 받는 동안 넓은 경계가 켜진 프레임 0(위반 {len(h['bad'])}) · 준비 전 경기 프레임은 기본 그림({h['baseFrames']} 프레임) · 표본 {h['n']} 프레임", not h["bad"] and h["n"] > 30 and h["tReady"] is not None, J(h["bad"][:3]))
        allerrs += errs; ctx.close()
    # ── H3: 빠른 전환
    if mode in ("", "nodrop"):
        ctx, pg, errs, reqs = open_game(br, 1280, 800, 1)
        cdp = ctx.new_cdp_session(pg); cdp.send("Network.enable")
        pg.evaluate("()=>{ C9Maps._release(); C9Load.open(); }"); del reqs[:]
        cdp.send("Network.clearBrowserCache")
        cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 20, "downloadThroughput": 40e6 / 8, "uploadThroughput": 5e6 / 8})
        r = pg.evaluate(r"""async ()=>{ const a = C9Maps.want('retro', 2); await new Promise(r => setTimeout(r, 350)); const b = C9Maps.want('dome', 2); await new Promise(r => setTimeout(r, 350));
          const s0 = C9Load._stats(); const c = C9Maps.want('paradise', 2);
          const mid = C9Load._log().filter(e => /^(drop|abort)$/.test(e[3])).length;
          const res = await Promise.all([a, b, c]); const st = C9Maps._state();
          const left = ['retro', 'dome'].map(k => C9_MAP_REG.maps[k].layers.map(l => l.p.map(p => C9Load.state(C9_MAP_REG.dir + k + '/' + p[0]))).flat()).flat().filter(x => x != null);
          return { res, st, left, mid, stats: C9Load._stats() }; }""")
        pg.wait_for_timeout(500)
        late = [u for u in reqs if "/maps/1.0.0/retro/" in u or "/maps/1.0.0/dome/" in u]
        nfull = sum(len(first_play_files(reg, k)) for k in ("retro", "dome"))
        ok3 = r["res"] == [False, False, True] and r["st"]["key"] == "paradise" and r["st"]["state"] == "ready" and not r["left"] and r["mid"] > 0 and len(late) <= 12      # 실제로 나간 요청은 그때 받던 몇 개뿐이어야 한다(놓을 때 기다리던 것을 하나씩 시작했다 끊으면 40/40 이 된다)
        ck("H3", f"빠른 전환 — 청춘 → 돔 → 파라다이스: 마지막 맵만 준비 · 앞 두 맵은 false 로 끝나고 캐시에 남은 것 0 · 끊은 요청 {r['mid']}건 · 앞 두 맵이 실제로 낸 요청 {len(late)}/{nfull}", ok3, J(dict(res=r["res"], key=r["st"]["key"], state=r["st"]["state"], left=len(r["left"]), late=len(late))))
        allerrs += errs; ctx.close()
    # ── H4: 실패 → 기본 그림 → 다시
    if mode in ("", "partial"):
        blocked = {"on": True}
        def gate(route):
            if blocked["on"]: route.abort()
            else: route.continue_()
        ctx, pg, errs, reqs = open_game(br, 1280, 800, 1, routes=[(re.compile(r"/maps/1\.0\.0/pro/detail.*\.webp"), gate)])
        okg = into_game(pg, "pro"); pg.wait_for_timeout(2500)
        f = pg.evaluate(FRAME) if okg else {"calls": [], "vs": {}, "st": None}
        st = f["st"]; C = f["calls"]
        fell = okg and st and st["state"] == "fail" and len(C) == 1 and C[0]["base"] and not f["vs"].get("wide") and not errs
        blocked["on"] = False
        r2 = pg.evaluate("async ()=>{ C9Maps._retryNow('pro'); const ok = await C9Maps.want('pro', 1); await new Promise(r => setTimeout(r, 300)); return ok; }") if okg else False
        f2 = pg.evaluate(FRAME) if okg else {"calls": [], "vs": {}}
        back = bool(r2) and len(f2["calls"]) == 3 and f2["calls"][0]["world"] and f2["vs"].get("wide")
        ck("H4", "실패 → 기본 그림 → 다시 — 상세층을 막으면 준비 안 됨 · 기본 그림 한 장으로 경기(반만 바뀐 구장 없음 · 오류 0) · 풀고 다시 부르면 세 층으로", fell and back,
           J(dict(game=okg, state=st and st["state"], calls=[(c["tag"], c["w"], c["base"]) for c in C][:4], wide=f["vs"].get("wide"), errs=errs[:2], retry=r2, calls2=len(f2["calls"]))))
        allerrs += errs; ctx.close()
    # ── H5: 맵 폴더 없음
    if mode in ("", "nofallback"):
        ctx, pg, errs, reqs = open_game(br, 1280, 800, 1, routes=[(re.compile(r"/maps/"), lambda route: route.fulfill(status=404, body="not found"))])
        okg = into_game(pg, "dome"); pg.wait_for_timeout(2500)
        f = pg.evaluate(FRAME) if okg else {"calls": [], "vs": {}, "st": None}
        e = pg.evaluate(EDGE) if okg else {"vs": {}, "px": [1]}
        vs = e["vs"]; C = f["calls"]
        ok5 = okg and len(C) == 1 and C[0]["base"] and (C[0]["w"], C[0]["h"]) == (2508, 2508) and not vs.get("wide") and close(vs.get("min", 0), vs.get("floor", 1), 1e-9) and max(e["px"]) < 0.02 and not errs
        ck("H5", "맵 폴더 없음(/maps/ 404) — 경기는 기본 그림 한 장(2508²)으로 · 줌 하한은 옛 그림 cover(v237 과 같다) · 빈 곳 0 · 오류 0", ok5,
           J(dict(game=okg, calls=[(c["tag"], c["w"], c["base"]) for c in C][:3], wide=vs.get("wide"), min=vs.get("min"), floor=vs.get("floor"), px=e["px"], errs=errs[:2], st=f["st"] and f["st"]["state"])))
        allerrs += errs; ctx.close()
    # ── H6: 상점 · 저장
    if mode in ("", "eagerequip"):
        ctx, pg, errs, reqs = open_game(br, 390, 844, 3)
        from _game_harness import SETUP
        pg.evaluate(SETUP)
        pg.evaluate("()=>{ goScreen('lobby'); }"); pg.wait_for_timeout(6000)       # 로비가 장착 맵(공터)을 받는다
        st0 = pg.evaluate("()=>C9Maps._state()")
        th = pg.evaluate(r"""async ()=>{ const out = { thumbs: [], prev: null };
          for(const k of STADIUM_ORDER){ const h = _stadThumb(STADIUMS[k], k); const m = /url\('([^']+)'\)/.exec(h); const reg = (C9_MAP_REG.maps[k] || {}).thumb || []; out.thumbs.push(m ? (m[1] === stadThumbSrc(k) && reg.includes(m[1]) && m[1] !== STADIUMS[k].src && /stadium-thumb-|^data:image\/webp/.test(m[1])) : false); }
          openStadiumPreview('dome'); const im = document.querySelector('#stadium-preview .sp-img'); if(im){ try{ await im.decode(); }catch(e){} out.prev = [im.naturalWidth, im.naturalHeight]; } closeStadiumPreview(); return out; }""")
        del reqs[:]
        pg.evaluate("()=>{ goScreen('shop'); ['town','retro'].forEach(k => { if(!G.player.ownedStadiums.includes(k)) G.player.ownedStadiums.push(k); }); equipStadiumFromShop('town'); equipStadiumFromShop('retro'); equipStadiumFromShop('town'); }")
        pg.wait_for_timeout(1500)
        in_shop = [u.split("/maps/1.0.0/")[1] for u in reqs if "/maps/1.0.0/" in u]
        st1 = pg.evaluate("()=>({ key: G.player.stadium, applied: STADIUM_KEY, maps: C9Maps._state() })")
        pg.evaluate("()=>{ goScreen('lobby'); }")
        t0 = time.time(); st2 = None
        while time.time() - t0 < 25:
            st2 = pg.evaluate("()=>C9Maps._state()")
            if st2 and st2["key"] == "town" and st2["state"] == "ready": break
            pg.wait_for_timeout(300)
        pg.reload(wait_until="load", timeout=240000); pg.wait_for_timeout(1200)
        pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
        del reqs[:]
        pg.evaluate("async ()=>{ await startGame(); }")      # 세이브를 읽는 정식 길(탭 → 오프닝 뒤에 불리는 함수) — 로비까지 간다
        key_after = pg.evaluate("()=>G.player.stadium")
        t0 = time.time(); st3 = None
        while time.time() - t0 < 25:
            st3 = pg.evaluate("()=>C9Maps._state()")
            if st3 and st3["key"] == "town" and st3["state"] == "ready": break
            pg.wait_for_timeout(300)
        folders3 = sorted(set(u.split("/maps/1.0.0/")[1].split("/")[0] for u in reqs if "/maps/1.0.0/" in u))
        ok6 = (all(th["thumbs"]) and len(th["thumbs"]) == 7 and th["prev"] == [2508, 2508] and st0 and st0["key"] == "empty" and not in_shop and st1["key"] == "town" and st1["applied"] == "town"
               and st2 and st2["key"] == "town" and st2["state"] == "ready" and key_after == "town" and st3 and st3["state"] == "ready" and folders3 == ["town"])
        ck("H6", "상점 · 저장 — 썸네일 7(전용 썸네일 · v240) · 미리보기 = 기본 그림 · 상점에서 장착을 세 번 바꿔도 맵 요청 0 · 로비로 나오면 그 맵 준비 · 새로 고친 뒤에도 장착 유지 · 그 맵만 받음", ok6,
           J(dict(thumbs=th["thumbs"], prev=th["prev"], lobby0=st0 and (st0["key"], st0["state"]), in_shop=in_shop[:4], after=st2 and (st2["key"], st2["state"]), reload_key=key_after, reload=st3 and (st3["key"], st3["state"]), folders=folders3)))
        allerrs += errs; ctx.close()
    return allerrs

# ───────────────────────── P · 합본 ─────────────────────────
def flow_merged(br):
    if not (ROOT / "callup-nine-merged.html").is_file():
        ck("P1", "합본이 있다", False); return []
    allerrs = []
    ctx, pg, errs, reqs = open_game(br, 1280, 800, 1, page="callup-nine-merged.html", rewrite=False)
    okg = into_game(pg, "retro"); st = None
    for _ in range(60):
        st = pg.evaluate("()=>C9Maps._state()")
        if st and st["state"] in ("ready", "fail"): break
        pg.wait_for_timeout(300)
    pg.wait_for_timeout(600)
    f = pg.evaluate(FRAME) if okg else {"calls": [], "vs": {}}
    ok = okg and st and st["state"] == "ready" and "center:판" in st["layers"] and len(f["calls"]) == 2 and f["calls"][0]["world"] and f["vs"].get("wide") and not errs
    ck("P1", "합본(HTTP) — 청춘으로 경기 진입 · 월드 판 + 중앙 원본(네 조각을 붙인 판) 두 층 · 오류 0", ok, J(dict(game=okg, st=st and (st["state"], st["layers"]), calls=len(f["calls"]), errs=errs[:2])))
    allerrs += errs; ctx.close()
    ctx, pg, errs, reqs = open_game(br, 390, 844, 3, page="callup-nine-merged.html", rewrite=False, routes=[(re.compile(r"/maps/"), lambda route: route.abort())])
    okg = into_game(pg, "paradise"); pg.wait_for_timeout(2500)
    f = pg.evaluate(FRAME) if okg else {"calls": [], "vs": {}}
    C = f["calls"]
    ok = okg and len(C) == 1 and C[0]["base"] and C[0]["w"] == 2508 and not f["vs"].get("wide") and not errs
    ck("P2", "합본 · 맵 폴더 없이(폰 390×844) — 문서 안 기본 그림(2508²)으로 경기 · 오류 0", ok, J(dict(game=okg, calls=[(c["tag"], c["w"], c["base"]) for c in C][:3], errs=errs[:2])))
    allerrs += errs; ctx.close()
    return allerrs

def main():
    t_all = time.time()
    if want_flow("M"): flow_static()
    need_browser = any(want_flow(f) for f in "DAWCHP")
    allerrs = []
    if need_browser:
        srv = serve(str(ROOT), PORT)
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=find_chrome(), args=LAUNCH)
            for f, fn in (("D", flow_draw), ("A", flow_ab), ("W", flow_world), ("C", flow_camera), ("H", flow_load), ("P", flow_merged)):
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
