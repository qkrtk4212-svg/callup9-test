#!/usr/bin/env python3
"""sprite_registration.py — 승인 원화의 **시트 등록(registration) 오차**를 직접 잰다.

[왜 필요한가 — 2026-09-23 영상검토 ①]
  사용자 보고: "포수가 앉은 채로 미묘하게 움직임".
  실측 결과 포수의 **월드 좌표는 전혀 움직이지 않는다**(100초 중 5887/6002 프레임이 정확히
  FHOME). 그런데 승인 팩의 포수 클립 10개가 전부 pivot [64,112] 를 선언하는데,
  **원화의 몸이 시트마다 어긋나 있다.** animatePackPitch 가 투구마다
  catcher.anchor ↔ catcher.catch_back 을 오가므로, 앉은 자세 그대로 몸만 좌우로 튀었다.

[왜 런타임 검출기로는 못 잡는가]
  ⓐ 클립군이 바뀌면 자세가 바뀌는 것이 정상이다 — 투수가 투구를 마치고 서는 것(3.0 px),
     타자가 입장 자세에서 타격 자세로 바뀌는 것(9.5 px)과 구분할 수 없다.
  ⓑ 런타임이 가진 값은 **잉크 박스**뿐인데, 그것은 뻗은 미트·배트를 포함해 몸 중심과
     최대 4 px 어긋난다(v209 에서 '잉크 박스는 크기 판정에 쓸 수 없다' 고 적은 것과 같은 이유).
  → 원화를 직접 재는 것이 맞다. 알파 가중 중심은 '눈이 보는 몸의 위치' 에 가장 가깝다.

[계약]
  **같은 자세를 그린 클립 쌍**은, 렌더러의 등록 보정(PACK_REG_X)을 적용한 뒤
  전환이 일어나는 셀에서 몸 중심이 TOL_PX 안에 맞아야 한다.
  다른 자세를 그린 클립은 대상이 아니다 — 그건 애니메이션이지 오차가 아니다.

표준 라이브러리 + Pillow 만 쓴다. 네트워크 접근이 없다. 브라우저를 띄우지 않는다.
"""
from __future__ import annotations

import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

import io, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _negctrl import Control  # noqa: E402

# ══ 음성 대조 (QA 규칙 11) ═══════════════════════════════════════════════
#  이 검출기가 잡으려는 결함은 **원화가 시트 안에서 어긋나 있는 것**이다
#  (v211 영상검토 ①: 포수 클립 10개가 전부 pivot [64,112] 를 선언하는데 몸이 시트마다
#   다른 위치에 그려져, 투구마다 앉은 자세 그대로 좌우로 튀었다).
#  런타임 변조로는 만들 수 없다 — 이 검증기는 브라우저를 띄우지 않고 **PNG 를 직접** 잰다.
#  그래서 결함을 원본 그대로 재현한다: 비교 대상 셀의 잘라내는 창을 몇 px 옮겨
#  '몸이 시트 안에서 밀려 그려진' 상태를 만든다. 그러면 전환 시 몸 이동이 TOL_PX 를 넘어야 한다.
NEG = Control("SPRITE", {"1": "비교 셀의 시트 잘라내기 창을 3 px 옮긴다 — "
                              "원화가 시트 안에서 어긋나 그려진 상태 그대로다"})
NEG_SHIFT_PX = 3            # TOL_PX(1.2) 의 2.5배 — 경계에 걸리지 않게 확실히 넘긴다

try:
    from PIL import Image
except ImportError:                      # pragma: no cover
    print("SKIP sprite_registration: Pillow 가 없다")
    raise SystemExit(0)

ROOT = Path(__file__).resolve().parent.parent
PACK = (ROOT / "src/06-character-pack.js").read_text(encoding="utf-8")
RENDER = (ROOT / "src/06-render.js").read_text(encoding="utf-8")

TOL_PX = 1.2        # 원화 프레임 픽셀. 몸 폭이 약 70 px 이므로 1.7%
ALPHA_MIN = 24      # 이보다 옅은 픽셀은 안티에일리어싱 가장자리로 본다

# ── 같은 자세를 그린 클립 쌍(전환이 실제로 일어나는 셀) ────────────────────
#   from_frame 이 화면에 있다가 to_frame 으로 바뀌는(또는 그 반대) 순간을 잰다.
SAME_POSE_PAIRS = [
    {
        "why": "투구마다 포수가 오가는 두 클립. 둘 다 '홈을 보고 앉은 포구 자세' 를 그린다.",
        "clip_a": "catcher.anchor.UP",   "frame_a": "catcher_anchor.UP.00",
        "clip_b": "catcher.catch_back.BACK",
        # 진입은 00, 복귀 직전은 05 — 이 두 셀이 전환 프레임이다
        "frames_b": ["catcher_catch_back.BACK.00", "catcher_catch_back.BACK.05"],
    },
]


def frame_rec(name: str) -> dict:
    i = PACK.index('"%s":{' % name)
    j = PACK.index("}", i)
    return json.loads("{" + PACK[i:j + 1] + "}")[name]


_imgs: dict[str, Image.Image] = {}


def body_centre_x(name: str, shift: int = 0) -> float:
    """알파 가중 몸 중심의 x (프레임 좌표, 0..w).

    `shift` 는 **음성 대조 전용**이다 — 시트에서 잘라내는 창을 옮겨
    '원화가 셀 안에서 밀려 그려진' 상태를 만든다(평소에는 0)."""
    r = frame_rec(name)
    p = str(ROOT / "assets/characters" / r["texture"])
    if p not in _imgs:
        _imgs[p] = Image.open(p).convert("RGBA")
    im = _imgs[p].crop((r["x"] + shift, r["y"], r["x"] + r["w"] + shift, r["y"] + r["h"]))
    px = im.split()[3].load()
    w, h = im.size
    tot = sx = 0.0
    for y in range(h):
        for x in range(w):
            v = px[x, y]
            if v > ALPHA_MIN:
                tot += v
                sx += v * x
    if tot <= 0:
        raise ValueError("빈 셀: " + name)
    return sx / tot


def reg_table() -> dict[str, float]:
    """렌더러의 PACK_REG_X 를 읽는다 — 검증기가 제품과 같은 값을 쓰도록."""
    m = re.search(r"const PACK_REG_X = \{(.*?)\};", RENDER, re.S)
    if not m:
        return {}
    out = {}
    for k, v in re.findall(r"'([^']+)'\s*:\s*(-?[\d.]+)", m.group(1)):
        out[k] = float(v)
    return out


def main() -> int:
    if NEG.is_("1"):
        #  두 전환 셀 모두 창을 옮기므로 둘 다 FAIL 이어야 한다. 하나만 울면
        #  '전환 프레임 중 한쪽만 보고 있다' 는 뜻이고, 그건 검출기가 절반 눈이 먼 것이다.
        for _p in SAME_POSE_PAIRS:
            NEG.expects(*["등록 오차 " + f for f in _p["frames_b"]])
    reg = reg_table()
    print("sprite registration — 승인 원화의 시트 등록 오차")
    print(f"  렌더러 보정표 PACK_REG_X: {reg or '(비어 있음)'}")
    bad = 0
    checked = 0
    # ⚠ 렌더러와 **똑같은 식**을 쓴다. drawSprite:
    #     dx = TX(a.x) - (pivot.x + reg)*g  →  몸 중심의 화면 위치 = TX(a.x) + (cx - pivot - reg)*g
    #   즉 액터 기준점 대비 몸의 실효 오프셋은 `cx - pivot - reg` 다 — 보정을 **더하는 게 아니라 뺀다**.
    #   1차 구현에서 `cx + reg` 로 써서 보정을 거꾸로 넣었고, 올바른 값(-2.5)을 FAIL 로 찍었다.
    #   (이번 라운드에서 검출기 자체가 틀린 네 번째 사례다.)
    #  ⚠ 음성 대조: 비교 클립(clip_b)의 셀만 창을 옮긴다. 기준 셀(clip_a)은 그대로 둬야
    #    '같은 자세를 그린 두 클립 사이의 어긋남' 이라는 결함 모양이 그대로 재현된다.
    neg_clips = {q["clip_b"] for q in SAME_POSE_PAIRS} if NEG.is_("1") else set()
    neg_failed: list[str] = []

    def eff(frame, clip):
        r = frame_rec(frame)
        return (body_centre_x(frame, NEG_SHIFT_PX if clip in neg_clips else 0)
                - r["pivot"][0] - reg.get(clip, 0.0))

    for pair in SAME_POSE_PAIRS:
        a_cx = eff(pair["frame_a"], pair["clip_a"])
        print("")
        print("  %s  <-> %s" % (pair["clip_a"], pair["clip_b"]))
        print("    - %s" % pair["why"])
        print("    기준 %s: 기준점 대비 몸 %+.2f px (보정 %+.1f)"
              % (pair["frame_a"], a_cx, reg.get(pair["clip_a"], 0.0)))
        for fb in pair["frames_b"]:
            raw = body_centre_x(fb)
            b_cx = eff(fb, pair["clip_b"])
            d = b_cx - a_cx
            checked += 1
            ok = abs(d) <= TOL_PX
            if not ok:
                bad += 1
                neg_failed.append("등록 오차 " + fb)
            print("    %s %s: 원본중심 %.2f  보정 %+.1f  기준점 대비 %+.2f  전환 시 몸 이동 %+.2f px (허용 +-%.1f)"
                  % ("PASS" if ok else "FAIL", fb, raw, reg.get(pair["clip_b"], 0.0), b_cx, d, TOL_PX))
    if checked == 0:
        # ⚠ v215: 예전에는 SKIP + 종료코드 0 이었다. 표본 0 은 '통과' 가 아니라
        #   '볼 것이 없었다' 다(규칙 3) — SAME_POSE_PAIRS 가 비면 이 검출기는 눈이 먼 것이고,
        #   그 상태로 초록을 찍으면 hbp_probe 가 v215 까지 그랬던 것과 같은 실패 양식이 된다.
        print("")
        print("FAIL: 판정할 쌍이 없다 — SAME_POSE_PAIRS 가 비었다(표본 0 은 통과가 아니다)")
        if NEG.on:
            raise SystemExit(NEG.verdict([]))
        return 1
    print(f"\nsprite registration: {checked - bad} PASS / {bad} FAIL  (허용 ±{TOL_PX} px)")
    if NEG.on:
        raise SystemExit(NEG.verdict(neg_failed))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
