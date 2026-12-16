#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hbp_probe.py — 사구 임팩트 계약 (v214)

[왜 생겼나] 2026-09-29 사용자 지시 "사구 시 선수 몸에 맞는 타격 같은 느낌이 있었으면 좋겠음".
  실측(v213): **일반 사구에는 임팩트가 아예 없었다** — 04-engine 이
  animatePitchLight(…{isBall:true}) 로 평범한 볼 하나를 던지고 '사구' 글자만 띄웠다.
  공은 타자 몸을 스치지도 않고 포수 미트로 들어갔다. 슬로모션 연출(animateHBPPitch)은
  **벤치클리어링에만** 걸려 있었다.

[무엇을 재나] 화면에 나타나는 것으로 판정한다(규칙 1).
  H1 접촉      — 공이 타자 몸(IMPACT_M) 안까지 온다
  H2 소리      — 전용 `hbp` 키가 울린다(배트 소리 bat_* 가 아니다)
  H3 리코일    — 타자가 밀렸다가 제자리로 돌아온다
  H4 히트스톱  — 접촉 순간 공도 타자도 멈춘 구간이 있다(타격감의 핵심)
  H5 카메라    — 짧게 들어갔다 기본 시점으로 돌아온다
  H6 회수      — 튄 공이 허공에 남지 않는다

자연 플레이에서 사구는 표본이 0~1건이라 MASTER 로 **강제**한다(규칙 4).

사용:  python verify/hbp_probe.py [port] [count]
"""
from __future__ import annotations
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

import json, math, os, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "verify"))
from _game_harness import serve, enter_game
from _negctrl import Control
from playwright.sync_api import sync_playwright

# ══ 음성 대조 (QA 규칙 11) ═══════════════════════════════════════════════
#  이 프로브는 v215 감사에서 **죽어 있던 세 검출기 중 하나**다 — 표본 0 에서 "ALL PASS" 를
#  찍었다. 즉 사구 임팩트가 화면에서 통째로 사라져도 초록으로 지나갔다.
#  그래서 대조도 그 지점을 정면으로 겨눈다.
#  런타임 변조로 둘 다 그대로 재현된다 — animateHBPBeat·hbpImpact 는 함수 선언이라
#  window 프로퍼티이고, 호출부(04-engine.js)가 전역 이름으로 찾으므로 바꿔치기가 유효하다.
NEG = Control("HBP", {
    "1": "사구 임팩트를 통째로 걷어낸다(평범한 볼 하나 + '사구' 글자) — v213 이전 그대로. "
         "표본 0 을 통과로 적던 예전 코드라면 여기서 초록이 나온다",
    "2": "투구는 포수 미트로 들여보내고 임팩트는 몸에서 먼 곳에서 일으킨다 — "
         "'공이 몸을 스치지도 않는다'(v213 실측) 그대로",
})
NEG_JS = r"""(mode)=>{
  if(mode==='1'){
    /* v213 이전: 04-engine 이 animatePitchLight(…{isBall:true}) 로 평범한 볼 하나를 던지고
       '사구' 글자만 띠웠다. 임팩트(hbpImpact)는 벤치클리어링에만 걸려 있었다. */
    window.animateHBPBeat=async function(opt){
      if(gameSkipped||inningSkip) return;
      await animatePackPitch(false,false,false,Object.assign({},opt||{},{isBall:true}));
    };
    return;
  }
  /* mode 2: hbp 좌표를 주지 않으면 공은 타자를 지나 **미트로** 들어간다.
     임팩트는 그대로 일으키되(소리·리코일·히트스톱·카메라는 살아 있다) 몸에서 먼 자리에서
     일으켜, H1(접촉)만 어긋나게 한다 — 한 번에 한 계약씩 확인한다. */
  window.animateHBPBeat=async function(opt){
    if(gameSkipped||inningSkip) return;
    const b=SC.batter;
    const hbX=(b?b.x:PLATE.x)+8, hbY=(b?b.y:PLATE.y)-6;
    await animatePackPitch(false,false,false,Object.assign({},opt||{},{isBall:true}));
    await hbpImpact(hbX-160, hbY);
  };}"""

CHROME = (os.environ.get("CHROME_BIN") or shutil.which("chromium")
          or shutil.which("google-chrome")
          or r"C:/Program Files/Google/Chrome/Application/chrome.exe"
          or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8996
N = int(sys.argv[2]) if len(sys.argv) > 2 else 8

SAMPLER = r"""
()=>{
 window.__on=true; window.__F=[]; window.__sfx=[]; window.__hbp=0;
 window.__characterDiag=true;
 const og=window.gameSfx;
 if(og) window.gameSfx=function(k,o){ window.__sfx.push({t:Math.round(performance.now()), k:String(k)});
                                      return og.apply(this,arguments); };
 const oi=window.hbpImpact;
 if(oi) window.hbpImpact=function(x,y){ window.__hbp++; return oi.apply(this,arguments); };
 const grab=()=>{ if(!window.__on) return;
   const R=window.__characterRects||[]; const by={}; for(const r of R) by[r.slot]=r;
   const b=SC.batter; const r=by['batter'];
   /* ⚠ '몸에 맞았다' 는 **화면에서** 판정한다. 논리 유닛으로 재면 접촉점(+8,-6 유닛)이
      3.6 m 로 나와 '몸에서 멀다' 는 엉뚱한 결론이 된다 — 스프라이트는 앵커 위로 그려지므로
      화면에서는 가슴 높이다. 그려진 사각형(L/T/R/B)과 공의 화면 좌표를 직접 비교한다. */
   window.__F.push({t:Math.round(performance.now()),
     ball:(SC.ball&&SC.ball.vis)?{x:+SC.ball.x.toFixed(2), y:+SC.ball.y.toFixed(2)}:null,
     sx:(SC.ball&&SC.ball.vis)?+TX(SC.ball.x).toFixed(1):null,
     sy:(SC.ball&&SC.ball.vis)?+(TY(SC.ball.y)-(SC.ball.z||0)).toFixed(1):null,
     held:!!(SC.ball&&SC.ball._held),
     skip:!!(gameSkipped||inningSkip),
     pitching:!!(SC.fielders.pitcher&&SC.fielders.pitcher.act&&SC.fielders.pitcher.act.kind==='pitch'),
     bx:b?+b.x.toFixed(3):null, by:b?+b.y.toFixed(3):null,
     rect:r?{L:+r.L.toFixed(1),T:+r.T.toFixed(1),R:+r.R.toFixed(1),B:+r.B.toFixed(1)}:null,
     bclip:r?r.clip:null, bframe:r?r.frame:null,
     zoom:+camZoom.toFixed(4), idleZoom:+idleZoom().toFixed(4),
     sparks:(typeof sparks!=='undefined'?sparks.length:0)});
   requestAnimationFrame(grab); };
 requestAnimationFrame(grab);
 let n=0;
 window.__arm=setInterval(()=>{ try{
   if(!MASTER.armed){ MASTER.armed={id:'hbp', label:'사구', kind:'ab'}; n++; }
 }catch(e){} }, 400);
 window.__armCount=()=>n;
}"""

fails, notes = [], []


def chk(cond, label, detail=""):
    if cond:
        print(f"  PASS  {label}")
    else:
        print(f"  FAIL  {label}  {detail}")
        fails.append(f"{label} {detail}")


def main():
    srv = serve(str(ROOT), PORT)
    jserr = []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
            ctx = br.new_context(viewport={"width": 360, "height": 800}, device_scale_factor=2)
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: jserr.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load")
            pg.wait_for_timeout(2400)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
            if not enter_game(pg):
                print("  FAIL  경기 진입 실패")
                sys.exit(1)
            pg.evaluate("()=>{G.autoTactic=true;G.player.stadium='pro';applyStadiumConfig('pro');refitField();}")
            pg.wait_for_timeout(1000)
            if NEG.on:
                NEG.expects("사구 표본 0" if NEG.is_("1") else "H1")
                pg.evaluate(NEG_JS, NEG.m)
            pg.evaluate(SAMPLER)
            # 사구 N 회가 나올 때까지 돈다(상한 있음)
            waited = 0
            # 대조 1 은 사구 임팩트를 걷어내므로 카운터가 영원히 차지 않는다 — 짧게 끊는다.
            _cap = 45000 if NEG.is_("1") else 180000
            while waited < _cap:
                got = pg.evaluate("()=>window.__hbp||0")
                if got >= N:
                    break
                pg.wait_for_timeout(1000); waited += 1000
            pg.wait_for_timeout(1500)
            pg.evaluate("()=>{window.__on=false; clearInterval(window.__arm);}")
            F = pg.evaluate("()=>window.__F")
            SFX = pg.evaluate("()=>window.__sfx")
            HBP = pg.evaluate("()=>window.__hbp||0")
            geo = pg.evaluate("()=>({ux:FIELD_UX, uy:FIELD_UY, plate:{x:PLATE.x,y:PLATE.y}})")
            ctx.close(); br.close()
    finally:
        srv.shutdown()

    ux, uy = geo["ux"], geo["uy"]
    m = lambda dx, dy: math.hypot(dx / ux, dy / uy)

    print(f"\n사구 연출 {HBP}회 — {len(F)} 프레임")
    chk(not jserr, "자바스크립트 예외 없음", "; ".join(sorted(set(jserr))[:3]))
    if HBP == 0:
        # ⚠ v215 [음성 대조에서 드러남]: 이 분기는 SKIP + 종료코드 0 이었다. 바로 아래
        #   `n <= 0` 은 v215 에서 FAIL 로 고쳤는데 **이 위쪽 분기가 그대로 남아**,
        #   사구 임팩트를 통째로 걷어내면(HBP_NEGCTRL=1) 여전히 "ALL PASS" 가 나왔다.
        #   즉 이 프로브가 잡으라고 만들어진 결함 그 자체에 여전히 눈이 멀어 있었다.
        #   표본 0 은 통과가 아니라 '볼 것이 없었다' 다(규칙 3).
        print("  FAIL  사구가 한 번도 발생하지 않음 — 표본 0 은 통과가 아니다"
              " (MASTER 무장이 소비되지 않았거나 임팩트가 사라졌다)")
        fails.append("사구 표본 0")
        _report()
        return

    # ── H2 소리 ──────────────────────────────────────────────────────────
    hbp_sfx = [s for s in SFX if s["k"] == "hbp"]
    chk(len(hbp_sfx) >= HBP, "H2 사구마다 전용 타격음(hbp)이 울린다",
        f"hbp {len(hbp_sfx)}회 / 사구 {HBP}회")
    chk(not [s for s in SFX if s["k"] in ("bat_hit", "bat_extra", "bat_homer")
             and any(abs(s["t"] - h["t"]) < 400 for h in hbp_sfx)],
        "H2b 배트 접촉음이 섞이지 않는다", "사구는 배트에 맞은 것이 아니다")

    # ── 접촉 시각마다 창을 잡아 나머지를 잰다 ────────────────────────────
    TOUCH_PX = 8.0          # 그려진 몸에서 이만큼 안쪽/바깥이면 '맞았다'
    RECOIL_M = 0.6          # 이만큼은 휘청여야 맞은 것으로 읽힌다(4 유닛 ≈ 1.1 m 설계)
    STILL_M = 0.05
    ok_contact = ok_recoil = ok_stop = ok_cam = ok_recover = 0
    worst_stop = 0
    worst_recoil = 0.0
    best_touch = 1e9
    miss_detail = []
    skipped_win = 0
    truncated = 0
    for h in hbp_sfx:
        t0 = h["t"]
        win = [f for f in F if -900 <= f["t"] - t0 <= 2600]
        if not win:
            continue
        # ⚠ 스킵(이닝/경기 건너뛰기) 구간에서는 연출이 의도적으로 잘린다 —
        #   그 창을 판정하면 제품이 설계대로 동작한 것을 결함으로 찍는다.
        if any(f.get("skip") for f in win):
            skipped_win += 1
            continue
        # ── H1 접촉 — **그려진 몸**과 공의 화면 거리 ─────────────────────
        touch = 1e9
        for f in win:
            if abs(f["t"] - t0) > 200 or not f.get("rect") or f.get("sx") is None:
                continue
            r = f["rect"]
            dx = max(r["L"] - f["sx"], 0, f["sx"] - r["R"])
            dy = max(r["T"] - f["sy"], 0, f["sy"] - r["B"])
            touch = min(touch, math.hypot(dx, dy))
        best_touch = min(best_touch, touch)
        if touch <= TOUCH_PX:
            ok_contact += 1
        else:
            miss_detail.append({"t": t0, "what": "H1", "touch_px": round(touch, 1)})
        # ── H3 리코일 — 밀렸다가 **어느 시점엔가** 제자리로 돌아온다 ─────
        #   ⚠ 창 끝으로 재면 안 된다. 사구 뒤에는 곧바로 animateWalk 가 타자를
        #     1루로 보내므로, 창 끝의 타자는 이미 주루 중이다(v214 첫 판 오탐 5/8).
        base = [f for f in win if f["t"] < t0 and f["bx"] is not None]
        # ⚠ 리코일 창은 임팩트 박자(약 0.9초)까지다. 그 뒤에는 animateWalk 가 타자를
        #   1루로 보내므로, 창을 넓히면 주루가 '리코일' 로 섞여 들어온다.
        #  ⚠ v215 [검출기 교정] 바로 위 주석은 "리코일 창은 임팩트 박자(약 0.9초)까지" 라고
        #    적어 두었는데 **구현에는 시간 제한이 없었다.** 3.0 m 차단선만 있었다.
        #    v214 까지는 포수가 떨어진 공까지 10 m 를 걸어가느라 주루가 창(2600 ms) 밖으로
        #    밀려나 우연히 맞았다. v215 가 그 걸음을 없애자(지시 ⑨) 주루가 창 안으로 들어와
        #    **주루의 첫 2.8 m 가 '리코일' 로** 잡혔다(실측: push 2.81 m · came_back false ·
        #    min_after_peak 99 = 최댓값이 창의 마지막 프레임).
        #    주석이 말한 대로 시간으로 닫는다 — 임팩트 박자가 끝나면 그 뒤는 주루다.
        RECOIL_WIN_MS = 1400
        aft = []
        for f in win:
            if f["t"] < t0 or f["t"] > t0 + RECOIL_WIN_MS or f["bx"] is None:
                continue
            bb0 = base[-1] if base else None
            if bb0 and m(f["bx"] - bb0["bx"], f["by"] - bb0["by"]) > 3.0:
                break          # 여기부터는 리코일이 아니라 1루로 걸어 나가는 것이다
            aft.append(f)
        if base and aft:
            b0 = base[-1]
            push, pushed_at = 0.0, None
            for f in aft:
                d = m(f["bx"] - b0["bx"], f["by"] - b0["by"])
                if d > push:
                    push, pushed_at = d, f["t"]
            worst_recoil = max(worst_recoil, push)
            came_back = any(m(f["bx"] - b0["bx"], f["by"] - b0["by"]) < RECOIL_M * 0.5
                            for f in aft if pushed_at is not None and f["t"] > pushed_at)
            if push >= RECOIL_M and came_back:
                ok_recoil += 1
            else:
                #  ⚠ v215: 실패해도 아무것도 남지 않아 원인을 알 수 없었다.
                #    무엇이 모자랐는지(밀림인가 복귀인가) 숫자로 남긴다.
                miss_detail.append({"t": t0, "what": "H3",
                                    "push_m": round(push, 2),
                                    "came_back": bool(came_back),
                                    "aft_n": len(aft),
                                    "aft_ms": round(aft[-1]["t"] - t0) if aft else 0,
                                    "min_after_peak": round(min(
                                        [m(f["bx"]-b0["bx"], f["by"]-b0["by"])
                                         for f in aft if pushed_at is not None and f["t"] > pushed_at]
                                        or [99]), 2)})
        # ── H4 히트스톱 — 공도 타자도 멈춘 구간 ──────────────────────────
        stop = 0
        run0 = None
        for p, q in zip(win, win[1:]):
            if q["t"] < t0:
                continue
            still = (p["ball"] and q["ball"]
                     and m(q["ball"]["x"] - p["ball"]["x"], q["ball"]["y"] - p["ball"]["y"]) < STILL_M
                     and p["bx"] is not None and q["bx"] is not None
                     and m(q["bx"] - p["bx"], q["by"] - p["by"]) < STILL_M)
            if still:
                if run0 is None:
                    run0 = p["t"]
            elif run0 is not None:
                stop = max(stop, p["t"] - run0); run0 = None
        if run0 is not None:
            stop = max(stop, win[-1]["t"] - run0)
        worst_stop = max(worst_stop, stop)
        if stop >= 60:
            ok_stop += 1
        # ── H5 카메라 — 들어갔다가 **어느 시점엔가** 기본 시점으로 ────────
        # ⚠ '기본 시점으로 돌아오는가' 는 여기서 묻지 않는다 — play_feel F8 이
        #   '기본 시점이 아닌 배율에서 투구 시작' 으로 이미 보장한다(중복 계약 금지).
        #   여기서는 **임팩트의 일부인 펀치 인**만 본다: 접촉 직후 배율이 확 들어간다.
        aftc = [f for f in win if f["t"] >= t0]
        pre = [f for f in win if f["t"] < t0]
        z0 = pre[-1]["zoom"] if pre else (aftc[0]["zoom"] if aftc else 0)
        zin = max((f["zoom"] for f in aftc if f["t"] <= t0 + 500), default=0)
        if zin > z0 * 1.05:
            ok_cam += 1
        else:
            miss_detail.append({"t": t0, "what": "H5", "z0": round(z0, 3), "zin": round(zin, 3)})
        # ── H6 회수 — **어느 시점엔가** 공이 손에 들어가거나 사라진다 ─────
        #   ⚠ 창이 다른 항목보다 길어야 한다. 벤치클리어링 사구는 슬로모션(gameSpeed=1)이라
        #     포수가 공을 주우러 가는 데만 2.6초를 넘길 수 있다 — 회수는 '즉시' 가 아니라
        #     '결국' 의 계약이다(실측: 짧은 창에서 9회 중 1회가 오탐).
        #   ⚠ v215: 고정 6초로는 12회 중 1회를 놓쳤다. 죽은 공이 언제 치워지는지는
        #     포수가 얼마나 멀리서 주워 오는가에 달려 있어 고정 창과 맞지 않는다.
        #     창의 자연스러운 끝은 **다음 투구가 시작되는 순간**이다 —
        #     그때까지 공이 손에 들어가거나 사라졌으면 경기에서 빠진 것이다
        #     (play_feel F14 가 같은 이유로 pitching 전이를 쓴다).
        _next = None
        for _a2, _b2 in zip(F, F[1:]):
            if _b2["t"] <= t0 + 200:
                continue
            if _b2.get("pitching") and not _a2.get("pitching"):
                _next = _b2["t"]; break
        _end = min(t0 + 12000, _next if _next is not None else t0 + 12000)
        # ⚠ v215: **기록이 끊긴 사건은 판정하지 않는다.** 이 프로브는 사구 N 회를 채우면
        #   샘플링을 멈추므로, 마지막 사구의 회수(포수가 주우러 가는 1~2초)가 기록 밖에서
        #   일어난다. 실측 오탐: win 12000 · next_pitch false · 공이 굴절 지점에 남은 채 기록 끝.
        #   v213 이 F13 에 넣은 것과 같은 가드다 — 창이 기록을 넘으면 '아직 안 끝난 것' 이다.
        if F and F[-1]["t"] - t0 < 3000:
            truncated += 1
            continue
        recov = [f for f in F if t0 <= f["t"] <= _end]
        if any((not f["ball"]) or f["held"] for f in recov):
            ok_recover += 1
        else:
            _last = recov[-1] if recov else None
            miss_detail.append({"t": t0, "what": "H6", "win": round(_end - t0),
                                "next_pitch": _next is not None,
                                "ball_at_end": (_last or {}).get("ball"),
                                "held": (_last or {}).get("held")})

    n = len(hbp_sfx) - skipped_win
    # ⚠ v215 [파이프라인 점검]: 표본이 0 이면 아래 H1·H3·H4·H5·H6 가 `0 >= 0` 으로
    #   전부 공허하게 통과하고 "ALL PASS"·exit 0 이 찍힌다. 즉 사구 임팩트가 화면에서
    #   통째로 사라져도(animateHBPBeat 호출이 빠지거나 liveNow() 게이트가 닫히면)
    #   이 프로브가 초록으로 지나간다. 표본 0 은 '통과' 가 아니라 '볼 것이 없었다' 다(규칙 3).
    if n <= 0:
        print("  FAIL  판정할 사구가 없다 — 표본 0 은 통과가 아니다"
              f" (사구 {HBP}회 중 스킵 구간 {skipped_win}회 제외)")
        fails.append("사구 표본 0")
        _report()
        return
    if truncated:
        print(f"        기록 절단 {truncated}회 제외 — 회수가 기록 밖에서 끝난다")
    if skipped_win:
        print(f"        스킵 구간 {skipped_win}회 제외 — 연출이 의도적으로 잘린다")
    print(f"        접촉 {ok_contact}/{n}(최소 {best_touch:.1f} px) · "
          f"리코일 {ok_recoil}/{n}(최대 {worst_recoil:.2f} m) · "
          f"히트스톱 {ok_stop}/{n}(최장 {worst_stop} ms) · 카메라 {ok_cam}/{n} · 회수 {ok_recover}/{n}")
    chk(ok_contact >= n, "H1 공이 타자 몸에 닿는다", f"{ok_contact}/{n} (문턱 {TOUCH_PX} px)")
    chk(ok_recoil >= n * 0.8, "H3 타자가 밀렸다가 제자리로 돌아온다", f"{ok_recoil}/{n}")
    chk(ok_stop >= n * 0.8, "H4 접촉 순간 히트스톱이 있다", f"{ok_stop}/{n} (최장 {worst_stop} ms)")
    chk(ok_cam >= n * 0.8, "H5 접촉 순간 카메라가 펀치 인 한다", f"{ok_cam}/{n} (복귀는 F8 이 본다)")
    chk(ok_recover >= n - truncated, "H6 튄 공이 허공에 남지 않는다",
        f"{ok_recover}/{n - truncated}")
    for d in miss_detail[:6]:
        print("        miss " + json.dumps(d, ensure_ascii=False))
    _report()


def _report():
    print("\n" + "=" * 58)
    for x in notes:
        print("  NOTE  " + x)
    if NEG.on:
        sys.exit(NEG.verdict(fails))
    if fails:
        print(f"hbp_probe: {len(fails)} FAIL")
        for f in fails:
            print("   - " + f)
        sys.exit(1)
    print("hbp_probe: ALL PASS")


if __name__ == "__main__":
    main()
