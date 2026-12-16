#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""import_card_kit.py — 카드 키트(callup-nine-card-kit) 를 작업 트리에 반입한다 (v222)

  python tools/import_card_kit.py <키트 zip 또는 풀어 둔 폴더> [--bg-width 400] [--logo-long 224]

[무엇을 만드나]
  assets/cards/kit/frame-<tier>.png        9종 — 키트 PNG **바이트 그대로**(sha256 대조)
  assets/cards/kit/logo-<team>.webp        8종 — 긴 변 --logo-long px 무손실 WebP (원본 1254² 0.7~1.4MB → 인라인 불가라 파생본)
  assets/cards/kit/bg-<team>-<tier>.webp  72종 — 폭 --bg-width(4:5) WebP q80 (원본 1122×1402 2MB × 72 = 150MB → 파생본)
  styles/34-v222-kitmap.css                — 생성 파일. 등급 → --cd-frame · 구단 → --cd-logo + **그림 영역 보정 계수** · 구단×등급 → --cd-bg

[구단 아이콘의 그림 영역] manifest.json 의 logos[].visible_bounds = [x0,y0,x1,y1](원본 px). PNG 는 투명 여백을 품고 있어 상자째로
  오른쪽·아래에 붙이면 눈에 보이는 여백이 구단마다 다르다. 키트 docs/card-layout.css 와 같은 계수를 낸다:
    long = max(x1-x0, y1-y0)
    --lg-w = (x1-x0)/long   --lg-h = (y1-y0)/long          (요소 상자 = 그림 영역, × --logo-size)
    --lg-bw = W/long        --lg-bh = H/long               (background-size)
    --lg-x = -x0/long       --lg-y = -y0/long              (background-position)
  → 33-v222-cards.css 의 .cd-club 이 요소 상자를 그림 영역에 맞추고 오른쪽·아래 여백을 같은 px(--card-inset)로 둔다.
  이 스크립트는 visible_bounds 가 실제 알파 경계와 맞는지(±3px) 확인하고, 다르면 멈춘다.

원본은 키트 zip 에만 둔다(작업 트리·납품 zip 에 150MB 를 넣지 않는다). 승인 에셋 무변경 원칙의 **명시적 예외**: 구단 아이콘·배경은 축소 파생본.
"""
from __future__ import annotations
import argparse, hashlib, io, json, shutil, sys, tempfile, zipfile
from pathlib import Path
from PIL import Image

for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "cards" / "kit"
CSS = ROOT / "styles" / "34-v222-kitmap.css"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def find_kit(src: Path) -> Path:
    for cand in (src, src / "callup-nine-card-kit"):
        if (cand / "manifest.json").is_file(): return cand
    hits = list(src.rglob("manifest.json"))
    if not hits: sys.exit(f"manifest.json 을 찾지 못했다: {src}")
    return hits[0].parent


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("kit"); ap.add_argument("--bg-width", type=int, default=400); ap.add_argument("--logo-long", type=int, default=224)
    a = ap.parse_args()
    src = Path(a.kit); tmp = None
    if src.is_file():
        tmp = tempfile.mkdtemp(prefix="c9kit_")
        with zipfile.ZipFile(src) as z: z.extractall(tmp)
        src = Path(tmp)
    kit = find_kit(src)
    man = json.loads((kit / "manifest.json").read_text(encoding="utf-8"))
    tiers = [f["tier"] for f in man["frames"]]; teams = [l["team"] for l in man["logos"]]
    print(f"키트 {man.get('kit_version')} — 등급 {len(tiers)} · 구단 {len(teams)} · 배경 {len(man['backgrounds'])}")
    if OUT.exists():
        for p in OUT.iterdir(): p.unlink()
    OUT.mkdir(parents=True, exist_ok=True)
    tot = {"frame": 0, "logo": 0, "bg": 0}
    # 프레임: 바이트 복사
    for f in man["frames"]:
        s = kit / f["png"]; d = OUT / f"frame-{f['tier']}.png"
        shutil.copyfile(s, d); assert sha(s) == sha(d); tot["frame"] += d.stat().st_size
    # 구단 아이콘: 축소 무손실 WebP + 그림 영역 계수
    coef = {}
    for l in man["logos"]:
        im = Image.open(kit / l["png"]).convert("RGBA"); W, H = im.size
        vb = l.get("visible_bounds")
        bb = im.split()[-1].point(lambda v: 255 if v > 8 else 0).getbbox()
        if not vb:
            vb = list(bb); print(f"  ⚠ {l['team']}: manifest 에 visible_bounds 없음 → 알파 경계 {vb}")
        elif any(abs(vb[i] - bb[i]) > 3 for i in range(4)):
            sys.exit(f"{l['team']}: visible_bounds {vb} 가 실제 알파 경계 {list(bb)} 와 다르다(±3px 초과)")
        x0, y0, x1, y1 = vb; vw, vh = x1 - x0, y1 - y0; lg = max(vw, vh)
        coef[l["team"]] = dict(w=vw / lg, h=vh / lg, bw=W / lg, bh=H / lg, x=-x0 / lg, y=-y0 / lg)
        k = a.logo_long / max(W, H)
        out = im.resize((max(1, round(W * k)), max(1, round(H * k))), Image.LANCZOS)
        d = OUT / f"logo-{l['team']}.webp"; out.save(d, "WEBP", lossless=True, method=6); tot["logo"] += d.stat().st_size
    # 배경: 4:5 축소 WebP
    bw = a.bg_width; bh = round(bw * 5 / 4)
    for b in man["backgrounds"]:
        im = Image.open(kit / b["path"]).convert("RGB")
        if abs(im.width / im.height - 0.8) > 0.01: sys.exit(f"{b['path']}: 4:5 가 아니다 {im.size}")
        d = OUT / f"bg-{b['team']}-{b['tier']}.webp"
        im.resize((bw, bh), Image.LANCZOS).save(d, "WEBP", quality=80, method=6); tot["bg"] += d.stat().st_size
    # 매핑 CSS
    L = ["/* 34-v222-kitmap.css — 생성 파일(tools/import_card_kit.py). 카드 키트 매핑: 등급 프레임 9 · 구단 아이콘 8(+그림 영역 계수) · 구단×등급 배경 72.",
         f"   키트 {man.get('kit_version')}. 손으로 고치지 말 것 — 키트를 다시 반입하면 스크립트가 다시 쓴다. 레이어 규칙은 33-v222-cards.css. */"]
    for t in tiers:
        L.append('.card[data-cskin="%s"]{ --cd-frame:url("../assets/cards/kit/frame-%s.png"); }' % (t, t))
    for tm in teams:
        c = coef[tm]
        L.append('.card[data-cteam="%s"]{ --cd-logo:url("../assets/cards/kit/logo-%s.webp"); --lg-w:%.6f; --lg-h:%.6f; --lg-bw:%.6f; --lg-bh:%.6f; --lg-x:%.6f; --lg-y:%.6f; }'
                 % (tm, tm, c["w"], c["h"], c["bw"], c["bh"], c["x"], c["y"]))
    for b in man["backgrounds"]:
        L.append('.card[data-cteam="%s"][data-cskin="%s"]{ --cd-bg:url("../assets/cards/kit/bg-%s-%s.webp"); }' % (b["team"], b["tier"], b["team"], b["tier"]))
    CSS.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(f"프레임 {tot['frame']:,} B(바이트 그대로) · 아이콘 {tot['logo']:,} B(긴 변 {a.logo_long}px 무손실) · 배경 {tot['bg']:,} B({bw}×{bh} q80) · 규칙 {len(L) - 2}개 → {CSS.name}")
    if tmp: shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
