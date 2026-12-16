#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_maps.py — 승인 맵 에셋팩(CALLUP9_Map_AssetPack) → 웹 실행용 파생본 (v238)

[왜] 에셋팩의 실행용 PNG 는 맵 하나에 37~44 MB(7맵 278 MB)다. 단일 HTML 에 넣을 수 없고(base64 370 MB),
     웹 게임이 그대로 내려받기에도 크다. 에셋팩의 웹 로딩 권장안(외부 파일 · 현재 맵만 · 전체보기 LOD ·
     내부 고해상도 유지 · 외곽 512 타일 지연 로딩 · 무손실 WebP 먼저)을 그대로 따른 파생본을 만든다.
     **승인 PNG 는 건드리지 않는다** — 읽기만 하고, 읽기 전에 레지스트리의 sha256 과 대조한다.

[만드는 것]  maps/<에셋 버전>/<맵>/
     lod768.webp   월드 전체보기(768² · 손실 q90) — 맨 먼저 받아 월드 판 전체를 깐다(빈 화면 방지)
     lod1536.webp  월드 중간 단계(1536² · 손실 q92) — 화면 밀도가 낮을 때(폰 전체 축소) 타일 36장 대신
     tRC.webp      월드 512 타일 6×6(무손실). 중앙 원본이 **불투명하게 덮는** 안쪽은 투명으로 비운다(HOLE_INSET 안쪽 —
                   그 픽셀은 화면에 나오지 않는다 · 비운 자리는 실행 때 전체보기가 깔려 있다)
     center*.webp  중앙 원본(무손실 · 원본 픽셀 그대로)
     detail*.webp  내부 고해상도 상세층(무손실 · 알파 유지)
                   한 파일이 SPLIT_BYTES 를 넘으면 2×2 조각으로 나눈다(실행 때 한 판으로 다시 붙인다 — 이음매 없음)
     manifest.json 파일 · 바이트 · sha256 · 검증 결과
   assets/stadium-base-<맵>.webp
     옛 구장 그림과 **같은 크기 · 같은 자리**에 새 그림(월드 → 중앙 원본 → 상세층)을 합성한 한 장(손실 q90).
     합본 HTML 에 들어가 ① 썸네일 · 미리보기 ② 고해상도 층이 준비되기 전의 화면 ③ maps 폴더 없이 HTML 만 열었을 때의 구장이 된다.
   assets/stadium-thumb-<맵>-{1,2,3}x.webp   (v240)
     상점 · 도감 목록의 구장 썸네일(84×64 CSS px 의 1 · 2 · 3배 · 무손실). 기본 그림을 LANCZOS 로 한 번에 줄인다 —
     브라우저가 1000~2508 px 그림을 84 px 로 줄이면 도트가 우글거린다(12~30배 축소).
   src/06-maps-reg.js
     실행용 등록 정보(층 배치는 레지스트리 그대로 · 변환은 아래 '원본 비율' — JSON fetch 는 file:// 에서 막힌다).

[원본 비율 — v240 · 사용자 지시 31차 "공터 맵이 상하로 눌린다 · 원본대로"]
     레지스트리의 worldToOriginalImage 는 가로 · 세로 배율이 다른 맵이 있다(공터 0.706 × 0.466 — 새 그림을 세로로 0.66배 눌러
     옛 선수 좌표에 맞춘 것). v240 부터 **그림은 균등 배율(= scaleX)** 로 그리고, 눌려 있던 만큼(fy = scaleX ÷ scaleY)은
     경기 좌표 쪽이 세로로 옮겨 간다(06-render.js applyStadiumConfig — 선수가 서는 **그림 위 자리**는 그대로다).
     세로 옮김의 기준은 옛 그림 틀의 가운데(H/2)다: y' = H/2 + (y − H/2) × fy.

사용:  python tools/build_maps.py [--pack <에셋팩 폴더>] [--only key,key] [--jobs N] [--light]
       --light = 타일 · 층 파일은 다시 만들지 않는다(manifest 의 sha256 과 대조만) — 변환 · 기본 그림 · 썸네일 · 등록 정보만 새로.

"""
from __future__ import annotations
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

import argparse, hashlib, io, json, math, os, shutil, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PACK = r"C:\CALLUP9_CHARACTER\deliverables\CALLUP9_Map_AssetPack_v1.0.0"
GAME_ORDER = ["empty", "town", "school", "pro", "retro", "dome", "paradise"]
TILE = 512
HOLE_INSET = 8            # 중앙 원본 가장자리에서 이만큼 안쪽부터 비운다(축소 보간 · 가장자리 번짐 여유)
SPLIT_BYTES = 12_000_000  # 이보다 큰 층은 2×2 로 나눈다(호스팅 한도 15 MB · 동시 받기)
LOSSLESS = dict(lossless=True, quality=90, method=6, exact=False)
THUMB = (84, 64)          # 상점 썸네일 상자(CSS px — styles/02-main.css .shop-thumb)
THUMB_K = (1, 2, 3)       # 화면 밀도별


def uniform_t(T, OH):
    """원본 비율 변환. 가로는 레지스트리 그대로, 세로는 같은 배율로 — 옛 그림 틀의 가운데(OH/2)가 가리키던 월드 자리는 그대로 둔다.
    돌려주는 값: ({scaleX, scaleY, translateX, translateY}, fy) · fy = 세로로 펴지는 배율(= scaleX ÷ scaleY)."""
    if T["scaleX"] == T["scaleY"]:
        return dict(T), 1.0
    fy = T["scaleX"] / T["scaleY"]
    return {"scaleX": T["scaleX"], "scaleY": T["scaleX"], "translateX": T["translateX"],
            "translateY": OH / 2 + (T["translateY"] - OH / 2) * fy}, fy


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def save_webp(im, path: Path, **kw) -> int:
    buf = io.BytesIO()
    im.save(buf, "WEBP", **kw)
    data = buf.getvalue()
    path.write_bytes(data)
    return len(data)


def same_pixels(a, b) -> bool:
    """무손실 대조 — RGB 는 전 픽셀, RGBA 는 알파 전부 + 알파>0 인 곳의 색."""
    import numpy as np
    if a.size != b.size:
        return False
    if "A" in a.getbands() or "A" in b.getbands():
        x = np.asarray(a.convert("RGBA")); y = np.asarray(b.convert("RGBA"))
        if not np.array_equal(x[..., 3], y[..., 3]):
            return False
        m = x[..., 3] > 0
        return bool(np.array_equal(x[..., :3][m], y[..., :3][m]))
    return bool(np.array_equal(np.asarray(a.convert("RGB")), np.asarray(b.convert("RGB"))))


def build_map(args):
    key, pack, out_root, ver, light, old = args
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    t0 = time.time()
    pack = Path(pack)
    reg = json.loads((pack / "integration" / "map_registry.json").read_text(encoding="utf-8"))
    m = reg["maps"][key]
    PT = m["worldToOriginalImage"]                 # 에셋팩 등록값(기록용)
    T, FY = uniform_t(PT, m["originalImagePixelSize"][1])
    out = Path(out_root) / key
    out.mkdir(parents=True, exist_ok=True)
    if light:
        if not old:
            raise SystemExit(f"[{key}] --light: manifest 에 이 맵이 없다 — 한 번은 전체로 만든다")
    else:
        for stale in out.glob("*.webp"):
            stale.unlink()
    files = {}      # 이름 → {bytes, sha256}
    checks = {}

    def put(name, im, **kw):
        n = save_webp(im, out / name, **kw)
        files[name] = {"bytes": n, "sha256": sha256_file(out / name)}
        return n

    # ── 승인 PNG 해시 대조(읽기 전에) ──
    src = {}
    for layer in m["layers"]:
        p = pack / layer["image"]
        want = {"world": m["sourceHashes"]["world"], "native_center": m["sourceHashes"]["center"],
                "detail_rgba": m["sourceHashes"]["detail"]}[layer["kind"]]
        got = sha256_file(p)
        if got != want:
            raise SystemExit(f"[{key}] 승인 해시 불일치: {layer['image']} {got} != {want}")
        src[layer["kind"]] = p
    checks["sourceHashes"] = True

    world = Image.open(src["world"]); world.load()
    if world.size != (3072, 3072):
        raise SystemExit(f"[{key}] 월드 크기 {world.size}")
    if world.mode != "RGB":
        world = world.convert("RGB")

    # ── 전체보기 LOD ──
    if not light:
        put("lod768.webp", world.resize((768, 768), Image.LANCZOS), quality=90, method=6)
        put("lod1536.webp", world.resize((1536, 1536), Image.LANCZOS), quality=92, method=6)

    # ── 중앙 원본이 불투명하게 덮는 구멍 ──
    hole = None
    layer_imgs = {}
    for layer in m["layers"]:
        if layer["kind"] == "world":
            continue
        im = Image.open(src[layer["kind"]]); im.load()
        layer_imgs[layer["kind"]] = im
    cl = next(l for l in m["layers"] if l["kind"] == "native_center")
    cim = layer_imgs["native_center"]
    opaque = "A" not in cim.getbands() or cim.getchannel("A").getextrema()[0] == 255
    if opaque:
        x, y, w, h = cl["worldRect"]
        hx0, hy0 = math.ceil(x + HOLE_INSET), math.ceil(y + HOLE_INSET)
        hx1, hy1 = math.floor(x + w - HOLE_INSET), math.floor(y + h - HOLE_INSET)
        if hx1 - hx0 > 64 and hy1 - hy0 > 64:
            hole = [hx0, hy0, hx1 - hx0, hy1 - hy0]

    n_t = 3072 // TILE
    if light:
        # 파일은 그대로 둔다 — manifest 의 sha256 과 대조만 한다(하나라도 다르면 멈춘다)
        files = dict(old["files"]); hole_old = old["hole"]; layers_out = old["layers"]
        if hole_old != hole:
            raise SystemExit(f"[{key}] --light: 구멍이 다르다 {hole_old} != {hole}")
        for name, f in files.items():
            fp = out / name
            if not fp.is_file() or sha256_file(fp) != f["sha256"]:
                raise SystemExit(f"[{key}] --light: {name} 이 manifest 와 다르다 — 전체로 다시 만든다")
        checks["tilesLossless"] = old["checks"]["tilesLossless"]; checks["layersLossless"] = old["checks"]["layersLossless"]
        checks["filesIntact"] = True
        tile_bytes = [[files[f"t{r}{c}.webp"]["bytes"] for c in range(n_t)] for r in range(n_t)]
        for kind in list(layer_imgs):
            im = layer_imgs[kind]
            if im.mode not in ("RGB", "RGBA"):
                layer_imgs[kind] = im.convert("RGBA" if "A" in im.getbands() else "RGB")
    else:
        # ── 월드 512 타일(무손실) ──
        tile_ok = True
        tile_bytes = []
        for r in range(n_t):
            row = []
            for c in range(n_t):
                x0, y0 = c * TILE, r * TILE
                t = world.crop((x0, y0, x0 + TILE, y0 + TILE))
                ref = t
                if hole:
                    ix0, iy0 = max(x0, hole[0]), max(y0, hole[1])
                    ix1, iy1 = min(x0 + TILE, hole[0] + hole[2]), min(y0 + TILE, hole[1] + hole[3])
                    if ix1 > ix0 and iy1 > iy0:
                        t = t.convert("RGBA")
                        t.paste((0, 0, 0, 0), (ix0 - x0, iy0 - y0, ix1 - x0, iy1 - y0))
                        ref = t
                name = f"t{r}{c}.webp"
                row.append(put(name, t, **LOSSLESS))
                back = Image.open(out / name); back.load()
                if not same_pixels(ref, back):
                    tile_ok = False
            tile_bytes.append(row)
        checks["tilesLossless"] = tile_ok

        # ── 중앙 원본 · 상세층(무손실 · 크면 2×2) ──
        layers_out = []
        layer_ok = True
        for layer in m["layers"]:
            if layer["kind"] == "world":
                continue
            im = layer_imgs[layer["kind"]]
            short = "center" if layer["kind"] == "native_center" else "detail"
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGBA" if "A" in im.getbands() else "RGB")
                layer_imgs[layer["kind"]] = im
            W, H = im.size
            name = short + ".webp"
            n = put(name, im, **LOSSLESS)
            parts = [[name, 0, 0, W, H]]
            back = Image.open(out / name); back.load()
            if not same_pixels(im, back):
                layer_ok = False
            if n > SPLIT_BYTES:
                (out / name).unlink(); del files[name]
                parts = []
                hw, hh = W // 2, H // 2
                for j, (py, ph) in enumerate(((0, hh), (hh, H - hh))):
                    for i, (px, pw) in enumerate(((0, hw), (hw, W - hw))):
                        pn = f"{short}_{j}{i}.webp"
                        piece = im.crop((px, py, px + pw, py + ph))
                        put(pn, piece, **LOSSLESS)
                        back = Image.open(out / pn); back.load()
                        if not same_pixels(piece, back):
                            layer_ok = False
                        parts.append([pn, px, py, pw, ph])
            layers_out.append({"k": short, "size": [W, H], "alpha": im.mode == "RGBA",
                               "s": layer["sourceRect"], "w": layer["worldRect"], "parts": parts})
        checks["layersLossless"] = layer_ok

    # ── 합본 내장용 기본 그림: 옛 그림과 같은 크기의 틀 · 원본 비율(v240 — T 는 균등 배율) ──
    OW, OH = m["originalImagePixelSize"]
    base = Image.new("RGBA", (OW, OH), (8, 16, 28, 255))
    for layer in m["layers"]:
        im = world if layer["kind"] == "world" else layer_imgs[layer["kind"]]
        sx0, sy0, sw, sh = layer["sourceRect"]
        wx, wy, ww, wh = layer["worldRect"]
        dx0 = T["translateX"] + T["scaleX"] * wx; dx1 = dx0 + T["scaleX"] * ww
        dy0 = T["translateY"] + T["scaleY"] * wy; dy1 = dy0 + T["scaleY"] * wh
        X0, X1 = max(0, math.ceil(dx0 - 1e-6)), min(OW, math.floor(dx1 + 1e-6))
        Y0, Y1 = max(0, math.ceil(dy0 - 1e-6)), min(OH, math.floor(dy1 + 1e-6))
        if X1 <= X0 or Y1 <= Y0:
            continue
        fx, fy = sw / (dx1 - dx0), sh / (dy1 - dy0)
        box = (sx0 + (X0 - dx0) * fx, sy0 + (Y0 - dy0) * fy, sx0 + (X1 - dx0) * fx, sy0 + (Y1 - dy0) * fy)
        box = (max(0.0, box[0]), max(0.0, box[1]), min(float(im.size[0]), box[2]), min(float(im.size[1]), box[3]))
        srcim = im.convert("RGBa") if im.mode == "RGBA" else im
        piece = srcim.resize((X1 - X0, Y1 - Y0), Image.LANCZOS, box=box)
        piece = piece.convert("RGBA")
        base.alpha_composite(piece, (X0, Y0))
    base_name = f"stadium-base-{key}.webp"
    base_path = ROOT / "assets" / base_name
    base_bytes = save_webp(base.convert("RGB"), base_path, quality=90, method=6)

    # ── 상점 · 도감 썸네일(v240): 틀의 가운데를 84:64 로 잘라 한 번에 줄인다 ──
    thumbs = []
    ch = OW * THUMB[1] / THUMB[0]
    tbox = (0.0, (OH - ch) / 2, float(OW), (OH + ch) / 2)
    rgb = base.convert("RGB")
    for k in THUMB_K:
        tn = f"stadium-thumb-{key}-{k}x.webp"
        tp = ROOT / "assets" / tn
        tb = save_webp(rgb.resize((THUMB[0] * k, THUMB[1] * k), Image.LANCZOS, box=tbox), tp, **LOSSLESS)   # 무손실 — 작은 도트 그림은 손실 압축의 색 번짐(4:2:0)이 눈에 띈다
        thumbs.append({"file": "assets/" + tn, "k": k, "size": [THUMB[0] * k, THUMB[1] * k], "bytes": tb, "sha256": sha256_file(tp)})

    # ── 맵 폴더가 없을 때의 월드 전체보기(v241): lod1536 을 그대로(바이트 복사) 자산 폴더에 둔다 — 합본 문서 안에 들어간다 ──
    wn = f"stadium-world-{key}.webp"
    shutil.copyfile(out / "lod1536.webp", ROOT / "assets" / wn)
    world_inline = {"file": "assets/" + wn, "bytes": (ROOT / "assets" / wn).stat().st_size, "sha256": sha256_file(ROOT / "assets" / wn)}

    # 옛 그림 범위가 걸치는 타일(경기 시작 전에 준비할 몫)
    vx0 = (0 - T["translateX"]) / T["scaleX"]; vx1 = (OW - T["translateX"]) / T["scaleX"]
    vy0 = (0 - T["translateY"]) / T["scaleY"]; vy1 = (OH - T["translateY"]) / T["scaleY"]
    c0, c1 = max(0, int(vx0 // TILE)), min(n_t - 1, int((vx1 - 1e-6) // TILE))
    r0, r1 = max(0, int(vy0 // TILE)), min(n_t - 1, int((vy1 - 1e-6) // TILE))
    core = [f"t{r}{c}.webp" for r in range(r0, r1 + 1) for c in range(c0, c1 + 1)]
    need = ["lod768.webp"] + [p[0] for l in layers_out for p in l["parts"]] + core
    entry = {
        "key": key,
        "t": [T["scaleX"], T["scaleY"], T["translateX"], T["translateY"]],
        "fy": FY,
        "packT": [PT["scaleX"], PT["scaleY"], PT["translateX"], PT["translateY"]],
        "orig": [OW, OH],
        "hole": hole,
        "core": [r0, c0, r1, c1],
        "layers": layers_out,
        "files": files,
        "base": {"file": "assets/" + base_name, "bytes": base_bytes, "sha256": sha256_file(base_path)},
        "thumbs": thumbs,
        "worldInline": world_inline,
        "bytes": {
            "all": sum(f["bytes"] for f in files.values()),
            "firstPlay": sum(files[n]["bytes"] for n in need),
            "tiles": sum(sum(r) for r in tile_bytes),
            "sourcePng": sum(Path(src[k]).stat().st_size for k in src),
        },
        "sourceHashes": m["sourceHashes"],
        "checks": checks,
        "seconds": round(time.time() - t0, 1),
    }
    return entry


def js_num(v):
    if isinstance(v, float) and v == int(v):
        return str(int(v))
    return repr(v)


def write_reg_js(entries, ver, path: Path):
    """실행용 등록 정보. 층의 sourceRect · worldRect 는 레지스트리 값 그대로다(반올림 없음) · 변환 t 는 원본 비율(uniform_t)."""
    lines = []
    lines.append("/* ═══════════════════════════════════════════════════════════")
    lines.append("   06-maps-reg.js — 생성 파일(tools/build_maps.py). 손으로 고치지 않는다.")
    lines.append("   출처: CALLUP9_Map_AssetPack v%s · integration/map_registry.json" % ver)
    lines.append("   t = 월드 → 경기 그림 틀 [scaleX, scaleY, translateX, translateY] — v240: **원본 비율**(scaleX = scaleY) · 사각형은 [x, y, w, h]")
    lines.append("   fy = 에셋팩 등록값(packT)이 세로로 눌러 두었던 것을 편 배율(scaleX ÷ scaleY). 경기 좌표가 이만큼 세로로 옮겨 간다(06-render.js)")
    lines.append("   thumb = 상점 썸네일 [1x, 2x, 3x](84×64 CSS px)")
    lines.append("   whole = 월드 전체보기(1536² · 문서 안) — 맵 폴더를 못 받으면 이것으로 월드를 깐다(v241 · 06-maps.js lite)")
    lines.append("   layers[].s = 그림 안 sourceRect · .w = 월드 worldRect · .p = 조각 [파일, x, y, w, h]")
    lines.append("   core = 옛 그림 범위가 걸치는 512 타일 [r0, c0, r1, c1] — 경기 시작 전에 준비하는 몫")
    lines.append("   hole = 중앙 원본이 불투명하게 덮어 타일에서 비운 월드 사각형")
    lines.append("   ═══════════════════════════════════════════════════════════ */")
    lines.append("const C9_MAP_REG = {")
    lines.append("  ver: '%s', dir: 'maps/%s/', world: 3072, tile: %d, lod: ['lod768.webp', 768], mid: ['lod1536.webp', 1536]," % (ver, ver, TILE))
    lines.append("  maps: {")
    for e in entries:
        ls = []
        for l in e["layers"]:
            ps = ", ".join("['%s', %d, %d, %d, %d]" % tuple(p) for p in l["parts"])
            ls.append("{ k: '%s', size: [%d, %d], s: [%s], w: [%s], p: [%s] }" % (
                l["k"], l["size"][0], l["size"][1],
                ", ".join(js_num(v) for v in l["s"]), ", ".join(js_num(v) for v in l["w"]), ps))
        lines.append("    %s: { t: [%s], fy: %s, packT: [%s], orig: [%d, %d], core: [%s], hole: %s," % (
            e["key"], ", ".join(js_num(v) for v in e["t"]), js_num(e["fy"]), ", ".join(js_num(v) for v in e["packT"]),
            e["orig"][0], e["orig"][1], ", ".join(str(v) for v in e["core"]), json.dumps(e["hole"])))
        lines.append("      thumb: [%s]," % ", ".join("'%s'" % t["file"] for t in e["thumbs"]))
        lines.append("      whole: '%s'," % e["worldInline"]["file"])
        lines.append("      layers: [" + ",\n               ".join(ls) + "] },")
    lines.append("  },")
    lines.append("};")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", default=os.environ.get("C9_MAP_PACK", DEFAULT_PACK))
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=min(7, max(1, (os.cpu_count() or 4) - 2)))
    ap.add_argument("--light", action="store_true", help="타일 · 층 파일은 그대로(해시 대조만) — 변환 · 기본 그림 · 썸네일 · 등록 정보만")
    a = ap.parse_args()
    pack = Path(a.pack)
    reg = json.loads((pack / "integration" / "map_registry.json").read_text(encoding="utf-8"))
    ver = reg["version"]
    keys = [k for k in GAME_ORDER if k in reg["maps"]]
    if a.only:
        keys = [k for k in keys if k in a.only.split(",")]
    out_root = ROOT / "maps" / ver
    out_root.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    man_old = {}
    if (out_root / "manifest.json").is_file():
        man_old = json.loads((out_root / "manifest.json").read_text(encoding="utf-8")).get("maps", {})
    jobs = [(k, str(pack), str(out_root), ver, a.light, man_old.get(k)) for k in keys]
    if a.jobs > 1 and len(jobs) > 1:
        from multiprocessing import Pool
        with Pool(min(a.jobs, len(jobs))) as pool:
            entries = pool.map(build_map, jobs)
    else:
        entries = [build_map(j) for j in jobs]

    man_path = out_root / "manifest.json"
    man = {"package": reg["package"], "version": ver, "sourceGameSha256": reg["sourceGameSha256"], "maps": {}}
    if a.only and man_path.is_file():
        man = json.loads(man_path.read_text(encoding="utf-8"))
    for e in entries:
        man["maps"][e["key"]] = e
    man["generated"] = time.strftime("%Y-%m-%d %H:%M:%S")
    man["tool"] = "tools/build_maps.py"
    man_path.write_text(json.dumps(man, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    full = [man["maps"][k] for k in GAME_ORDER if k in man["maps"]]
    write_reg_js(full, ver, ROOT / "src" / "06-maps-reg.js")

    bad = []
    print("%-9s %9s %9s %9s %9s  %s" % ("맵", "원본PNG", "파생전체", "첫경기몫", "내장그림", "검증"))
    for e in entries:
        b = e["bytes"]
        ok = all(e["checks"].values())
        if not ok:
            bad.append(e["key"])
        print("%-9s %8.2fM %8.2fM %8.2fM %8.2fM  %s  (%ss)" % (
            e["key"], b["sourcePng"] / 1e6, b["all"] / 1e6, b["firstPlay"] / 1e6, e["base"]["bytes"] / 1e6,
            "무손실 일치" if ok else "불일치 " + json.dumps(e["checks"]), e["seconds"]))
    print("build_maps: %d개 맵 · %.0f초" % (len(entries), time.time() - t0))
    if bad:
        print("FAIL: 무손실 대조 불일치 — " + ", ".join(bad), file=sys.stderr)
        _sys.exit(1)


if __name__ == "__main__":
    import sys
    main()
