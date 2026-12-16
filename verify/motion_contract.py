#!/usr/bin/env python3
"""motion_contract.py — 실제 경기를 돌려 **화면에서 측정한** 이동 속도가
실제 야구의 범위 안에 있는지 확인한다.

v197 실측(같은 방법, 100초): 주자 중앙값 18.7 m/s · 타자 41.4 m/s · 공 59.4 m/s.
각각 실제의 3~6배였고, 그래서 주자는 다리 모션 없이 미끄러지고 송구는 공만 휙 지나갔다.

여기서 확인하는 것:
  · 주자·타자·야수의 지면 이동 속도 (실제 6~9 m/s)
  · 공 속도 (내야 송구 30~38 · 외야 38~42 · 투구 33~45 m/s)
  · 셀 유지 시간 — 렌더 프레임 1장도 못 받고 지나가는 셀이 없는지
논리좌표 ↔ 미터 환산은 제품 코드와 같은 방식(네 변의 |dx|·|dy| 평균)으로 한다.

네트워크를 쓰지 않는다. 설치된 Playwright 와 크로미움만 사용한다.
"""
from __future__ import annotations

# v201: Windows 콘솔은 cp949 라 ✅ 같은 문자에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다.
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

import json, math, os, shutil, statistics as st, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "verify"))
from _game_harness import serve, enter_game  # noqa: E402
from _negctrl import Control  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

# ══ 음성 대조 (QA 규칙 11) ═══════════════════════════════════════════════
#  이 검증기가 잡으려는 결함은 v197 실측 그대로다 — 주자 중앙값 18.7 m/s(실제의 3배).
#  그래서 주자는 다리 모션 없이 미끄러지고 송구는 공만 휙 지나갔다.
#  런타임 변조로 그대로 재현된다: runActor 는 함수 선언이라 window 프로퍼티이고,
#  모든 주루·수비 이동이 이 함수를 지난다. 렌더 루프가 되돌리는 값이 아니다
#  (되돌려지는 값은 카메라·배경 쪽이다 — verify_v186 주석 참조).
NEG = Control("MOTION", {
    "1": "주루 속도 모델(runMps)이 등급과 무관하게 3.0 m/s 를 내게 만든다 — v201·v213 제보"
         "('느릿하게 미끄러진다', '볼넷 출루가 너무 느리다') 그대로. 밴드 하한(4.0·5.0)을 깬다",
    #  ⚠ v215: 이 대조는 **아직 울리지 않는다.** 세 가지를 시도했고 전부 분포를 바꾸지 못했다 —
    #    ⓐ 지연 복귀에서 포즈를 안 기다리기 ⓑ 즉시 복귀로 되돌리기 ⓒ actWallMs → 1 ms.
    #    셋 다 1프레임 셀 수가 82 → 91 수준으로 사실상 그대로였다(n≈980).
    #    그래서 이 검사의 발화는 **증명되지 않았다**. 지우지 않고 남기는 이유는
    #    다음 사람이 같은 세 길을 다시 걷지 않게 하기 위해서다.
    #    남은 단서: dwell 은 `마지막관측 − 첫관측 + 16` 이라 **한 번만 관측된 셀 = 16 ms** 다.
    #    즉 8~9% 는 '한 프레임만 그려졌다' 가 아니라 '샘플러가 한 번만 봤다' 일 수도 있다
    #    — 샘플러(rAF)와 렌더(rAF)가 같은 주기라 위상차로 한 번씩 놓친다. 그쪽부터 확인할 것.
    "2": "모든 동작 클립을 한 프레임 길이로 만든다(actWallMs → 1 ms). ⚠ 울리지 않는다 — 위 주석 참조",
    #  v216: reposition 검사의 '고립 걸음 = 좌표 대입' 교정(아래 pair 루프)이 **지속되는 활공**까지
    #    삼키지 않는다는 증명. v201 의 결함(포수가 서 있는 자세로 17.5~20.5 m/s 끌려감)을 전 야수로 —
    #    복귀 이동(run=false 의 moveActor)을 3배 빠르게 하면 설계 6.5 → 19.5 m/s, 프레임당 약 1.1 m
    #    (TELEPORT_M 1.4 아래)로 **여러 프레임** 이어진다. 'non-running repositioning' 이 깨져야 한다.
    "3": "복귀 이동(run=false 의 moveActor)을 3배 빠르게 — v201 '서 있는 자세로 끌려간다' 를 전 야수로. "
         "reposition p99 가 깨져야 한다",
})
NEG3_JS = r"""()=>{
  const _m = window.moveActor;
  window.moveActor = function(a, x, y, dur, run, ease){
    /* 포수는 moveActor 안의 capMs 가 dur 를 도로 올리므로 빨라지지 않는다 — 나머지 야수·주자만 */
    if(!run && a && (a._id||a.id)!=='catcher' && a!==SC.batter) dur = (dur||340)/3;
    return _m.call(this, a, x, y, dur, run, ease);
  };}"""
#  이 검증기는 화면 속도에 PLAY_TIME_SCALE 을 되곱해 **설계된 실제 속도**를 보고한다.
#  그래서 runMps 가 내는 값이 곧 보고값이다 — 3.0 은 주루 밴드(5~10)·타자 밴드(4~10) 아래다.
#  ⚠ runActor 만 바꿔서는 대조가 죽는다(실측): 주자 진루는 walkPath 가
#    moveActor(…travelMs(…runMps(...))) 로 직접 돌리므로 runActor 를 지나지 않는다.
#    속도 모델 자체(runMps)가 주루·타자주자·복귀를 모두 지나는 **한 자리**다.
#
#  ⚠ 처음에는 **빠른 쪽**(v197 실측 보고 18.7 m/s = 화면 49)으로 만들었는데 대조가 죽었다.
#    이유가 이 검증기 자신의 두 장치였다 —
#      ① TELEPORT_M(1.4 m): 한 프레임 변위가 이를 넘으면 '좌표 강제 대입' 으로 보고 표본에서
#         뺀다. 헤드리스 PC 는 프레임 간격이 33 ms 까지 벌어지므로 화면 42 m/s 부터 걸린다.
#      ② band(..., need=400): 표본 400프레임 미만이면 판정하지 않는다(거짓 실패 방지).
#         (v227: runner 밴드는 이제 캡처를 늘려 표본을 채우고, 그래도 모자라면 FAIL 이다 — RUNNER_NEED 주석.)
#         빠르게 만들면 주루가 몇 프레임 만에 끝나 표본이 되레 **줄어든다**(실측 n=4).
#    즉 '너무 빠른 주루' 는 이 검증기의 구조상 밴드 검사로 잡을 수 없고, 상한은
#    p99 검사('running motion never outruns a sprinter')가 맡는다. 밴드가 살아 있는지는
#    **느린 쪽**으로 증명한다 — 느리게 하면 표본이 늘어 두 장치 어느 쪽도 걸리지 않는다.
NEG_DESIGN_MPS = 3.0
NEG_JS = """(mps)=>{
  /* 등급별 속도 모델을 상수로 납작하게 만든다 — 달리기 클립은 그대로 재생되므로
     이 검증기의 running 판정(clip 에 '.run.')도 그대로다. 바뀌는 것은 속도뿐이다. */
  window.runMps=function(){ return mps; };}"""

CHROME = (os.environ.get("CHROME_BIN") or shutil.which("chromium")
          or shutil.which("google-chrome") or (__import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8933
SECONDS = float(sys.argv[2]) if len(sys.argv) > 2 else 90
OUT = ROOT / "verify" / "character-camera-results" / "motion-contract.json"

# 한 프레임(≈16 ms)에 이만큼 넘게 움직였으면 좌표 강제 대입(리셋·슬롯 재사용)이다.
# 연출된 이동이 아니므로 속도 통계에서 뺀다.
TELEPORT_M = 1.4

# ══ v227 [감사] 주루 밴드는 SKIP 으로 빠지지 않는다 ══════════════════════════════
#  이 검증기의 핵심 판정은 v197 결함(주자 중앙값 18.7 m/s) 그대로인 runner 밴드다. 그런데 표본 400 미만이면
#  '[SKIP: n frames]' 을 **PASS 로** 찍었고, v225 게이트가 실제로 n=63 으로 그렇게 지나갔다(최근 5회 n:
#  476/769/1804/63/466). 무작위 한 판 90 초는 주루 표본을 보장하지 않는다.
#  → 근사 계수(window.__runN)가 모자라면 캡처를 EXTEND_STEP_S 씩 최대 EXTEND_MAX_S 까지 늘린다.
#    늘린 뒤에도 모자라면 SKIP 이 아니라 **FAIL** 이다(표본 0 의 PASS 금지). 맨 FAIL 만 두면 주루가
#    적은 판마다 게이트가 확률적으로 멈추므로, 먼저 표본을 채운다. 기준(400)·밴드(5~10)는 그대로다.
RUNNER_NEED = 400                       # runner 밴드 판정 최소 표본(v201: 얇은 표본의 중앙값은 정지 출발 가속에 끌린다)
RUN_TARGET = int(RUNNER_NEED * 1.15)    # 근사 계수 여유 15% — 파이썬이 고립 걸음·순간이동을 더 뺀다
EXTEND_STEP_S = 5.0
EXTEND_MAX_S = SECONDS                  # 최대 한 판 더(기본 90 → 총 180 초). 표본이 차면 바로 멈춘다

START = r"""
() => {
  window.__S = []; window.__on = true;
  /* v227 [감사] 주루(runner) 표본의 **근사** 계수. 90 초 한 판이 주루 장면을 충분히 주지 않으면
     (v225 게이트 n=63, 기준 400) 핵심 판정이 SKIP 으로 빠졌다. 이 수가 모자라면 캡처를 늘린다.
     판정 자체는 그대로 아래 파이썬이 같은 표본으로 한다(파이썬은 고립 걸음·순간이동을 더 뺀다). */
  window.__runN = 0;
  const isRunSlot = k => k.length > 1 && (k[0] === 'r' || k[0] === 't') && k[1] >= '0' && k[1] <= '9';
  const grab = () => {
    if (!window.__on) return;
    const rec = { t: +performance.now().toFixed(1), a: {} };
    /* v227 [감사] w(_walkUp) 를 뺐다 — v213 이후 src 어디에서도 true 가 되지 않는다. */
    const put = (k, a) => { if (a && a.vis) rec.a[k] = { f: a._packFrame, x: +a.x.toFixed(2), y: +a.y.toFixed(2),
      r: (a.run || a._moving) ? 1 : 0, l: a._lead ? 1 : 0,
      d: a._deadBall ? 1 : 0, c: a._packClip || '' }; };
    for (const id of FIELDER_IDS) put(id, SC.fielders[id]);
    put('batter', SC.batter);
    SC.runners.forEach((r, i) => put('r' + i, r));
    SC.tempRunners.forEach((r, i) => put('t' + i, r));
    if (SC.ball.vis) rec.b = { x: +SC.ball.x.toFixed(2), y: +SC.ball.y.toFixed(2),
                               s: SC.ball._seam ? 1 : 0 };
    const prev = window.__S.length ? window.__S[window.__S.length - 1] : null;
    if (prev && rec.t - prev.t <= 100) {
      for (const k in rec.a) {
        if (!isRunSlot(k)) continue;
        const A = prev.a[k], B = rec.a[k];
        if (A && !A.l && A.c.indexOf('.run.') >= 0 && (A.x !== B.x || A.y !== B.y)) window.__runN++;
      }
    }
    window.__S.push(rec); requestAnimationFrame(grab);
  };
  requestAnimationFrame(grab);
  // 수동 전술창이 뜨면 자동으로 눌러 경기를 계속 진행시킨다.
  window.__click = setInterval(() => {
    const p = document.getElementById('tactic-panel');
    if (!p || p.classList.contains('hidden')) return;
    const b = p.querySelector('.tactic-btn.ptc') || p.querySelector('.tactic-btn[data-v]');
    if (b) b.click();
  }, 700);
}
"""


def main() -> int:
    srv = serve(str(ROOT), PORT)
    errors: list[str] = []
    try:
        with sync_playwright() as pw:
            br = (pw.chromium.launch(executable_path=CHROME)
                  if Path(CHROME).is_file() else pw.chromium.launch())
            ctx = br.new_context(viewport={"width": 430, "height": 932}, device_scale_factor=2)
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load")
            pg.wait_for_timeout(2400)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
            if not enter_game(pg):
                print("FAIL: could not reach the game screen")
                return 1
            pg.evaluate("()=>{G.autoTactic=true;}")
            pg.wait_for_timeout(800)
            if NEG.is_("1"):
                NEG.expects("batter median speed within")
                pg.evaluate(NEG_JS, NEG_DESIGN_MPS)
            if NEG.is_("2"):
                NEG.expects("action cels stay on screen")
                #  모든 동작 클립을 **한 프레임**으로 만든다. actWallMs 는 함수 선언이라
                #  전역 객체에 있다. 이러면 한 프레임 셀 비율이 기준선(8~9%)에서 치솟는다.
                #  ⚠ 처음에는 '지연 복귀에서 포즈를 안 기다린다' 를 주입했는데 **분포가
                #    전혀 바뀌지 않았다**(1프레임 셀 82 → 91). 그 가설이 틀렸다는 뜻이다.
                pg.evaluate("()=>{ window.actWallMs = function(){ return 1; }; }")
            if NEG.is_("3"):
                NEG.expects("non-running repositioning")
                pg.evaluate(NEG3_JS)
            pg.evaluate(START)
            pg.wait_for_timeout(int(SECONDS * 1000))
            # v227 [감사] 주루 표본이 모자라면 캡처를 늘린다(위 RUNNER_NEED 주석). 대부분의 판은
            #   여기서 바로 지나간다(최근 5회 중 4회가 기준 이상).
            extra = 0.0
            run_n = int(pg.evaluate("()=>window.__runN|0"))
            while run_n < RUN_TARGET and extra < EXTEND_MAX_S:
                pg.wait_for_timeout(int(EXTEND_STEP_S * 1000))
                extra += EXTEND_STEP_S
                run_n = int(pg.evaluate("()=>window.__runN|0"))
            captured = SECONDS + extra
            geo = pg.evaluate("""()=>({stadium:G.player.stadium, scale:PLAY_TIME_SCALE,
                legs:[[BASEPT[1].x-PLATE.x,BASEPT[1].y-PLATE.y],
                      [BASEPT[2].x-BASEPT[1].x,BASEPT[2].y-BASEPT[1].y],
                      [BASEPT[3].x-BASEPT[2].x,BASEPT[3].y-BASEPT[2].y],
                      [PLATE.x-BASEPT[3].x,PLATE.y-BASEPT[3].y]]})""")
            samples = pg.evaluate("()=>{window.__on=false;clearInterval(window.__click);return window.__S;}")
            ctx.close(); br.close()
    finally:
        srv.shutdown()

    half = 27.432 / math.sqrt(2)
    ux = st.mean(abs(l[0]) for l in geo["legs"]) / half
    uy = st.mean(abs(l[1]) for l in geo["legs"]) / half

    def metres(dx: float, dy: float) -> float:
        return math.hypot(dx / ux, dy / uy)

    # 연출 압축(PLAY_TIME_SCALE)을 되돌려 '설계된 실제 속도'로 환산해서 판정한다.
    # 화면에서 재는 값은 압축된 속도이므로 그대로는 실제 야구 범위와 비교할 수 없다.
    scale = float(geo.get("scale") or 1.0)

    speeds: dict[str, list[float]] = defaultdict(list)
    # v201: reposition 은 '달리기 클립이 아닌 모든 이동'이라 쉽게 뛱뛱봈어진다.
    #   터지면 어느 클립이 범인인지 바로 보여준다(추측하지 않게).
    repo_by_clip: dict[str, list[float]] = defaultdict(list)
    run_by_slot: dict[str, list[float]] = defaultdict(list)
    # ══ v216 [검출기 교정] 고립된 한 프레임 이동은 이동이 아니라 **좌표 대입**이다 ═══════════════
    #  [게이트 실측] v216i 'non-running repositioning' FAIL — batter.idle 17.3 m/s. 범인은 사구 연출
    #    hbpImpact 의 세 좌표 대입(휘청 1.61 m → 웅크림 0.63 m → 타석 복귀 0.99 m). 각각 **한 프레임**에
    #    일어나고 앞뒤 ≥120 ms 는 정지다(hbp_steps_probe 실측, 사구 3/3 동일). 0.99 m 를 17.2 ms 로
    #    나누면 설계 17.2, 17.9 ms 면 16.5 — 상한 16 을 rAF 지터가 가른다(규칙: 임계가 양자화 가장자리).
    #    같은 코드가 v215 게이트 7회에서 조용했던 것은 사구가 90초에 0~1건이라 표본에 없었기 때문이고,
    #    v216d/g/h 는 max 16.7~17.7 이 n≥106 의 p99 뒤에 숨었다가 v216i(n=70 → p99=max)에서 드러났다.
    #  [왜 거리·속도로는 못 가른다] TELEPORT_M(거리)은 1.61 m 대입은 버리고 0.99 m 대입은 '17 m/s 활공'
    #    으로 센다 — 더 큰 대입이 더 관대한 셈이다. 속도로도 안 된다: 제품(actor 속도 inst>25 → 대입)의
    #    기준을 그대로 쓰면 v201 의 진짜 결함(서 있는 자세로 17.5~20.5 m/s = 화면 58~68 끌려감)까지
    #    대입으로 버리게 된다. 둘을 가르는 것은 **지속**뿐이다 — 활공은 여러 프레임, 대입은 한 프레임.
    #  [규칙] 앞뒤 구간이 모두 정지인 한 프레임 이동 = 좌표 대입 → 속도 표본에서 뺀다(모든 배우·그룹).
    #    두 프레임 이상 이어지면 그대로 센다. 대조 3(복귀 3배속 활공)이 이 검사가 살아 있음을 증명한다.
    #  [남긴 것] 사구의 타석 복귀가 1 m 를 한 프레임에 '툭' 옮기는 것 자체는 제품 관찰로 적어 둔다
    #    (CONTINUATION d12). 사용자는 v213 에서 타석 입장에 대해 '미끄러짐'보다 '즉시 배치'를 택했다.
    mv: list[dict[str, bool]] = []
    for a, b in zip(samples, samples[1:]):
        row: dict[str, bool] = {}
        for k, A in a["a"].items():
            B = b["a"].get(k)
            if B:
                row[k] = metres(B["x"] - A["x"], B["y"] - A["y"]) >= 1e-6
        mv.append(row)
    placements: dict[str, int] = defaultdict(int)
    for i, (a, b) in enumerate(zip(samples, samples[1:])):
        dt = (b["t"] - a["t"]) / 1000.0
        if dt <= 0 or dt > 0.1:
            continue
        for k, A in a["a"].items():
            B = b["a"].get(k)
            if not B:
                continue
            dm = metres(B["x"] - A["x"], B["y"] - A["y"])
            if dm < 1e-6 or dm > TELEPORT_M:
                continue
            if not (i > 0 and mv[i - 1].get(k)) and not (i + 1 < len(mv) and mv[i + 1].get(k)):
                placements[A.get("c") or "?"] += 1      # 고립 걸음 = 대입. 집계만 하고 속도에서는 뺀다
                continue
            # ⚠ 핵심 계약: **달리기 모션이 재생되는 동안의 속도**가 실제와 맞아야 한다.
            #   사용자가 본 결함이 정확히 "달리기 모션 없이 미끄러져 빠르게 지나간다"였다.
            #   v200: 판정 기준은 **실제로 달리기 클립이 재생 중인가**다. a.run 플래그는
            #   연출 코드가 손으로 켜고 끄는 값이라 기준이 될 수 없다(같은 이유로 제품도 바꿨다).
            clip = A.get("c") or ""
            running = ".run." in clip
            # v201: 슬라이딩·몸 던지는 포구는 **이동이 연출의 일부**다.
            #   달리기 클립이 아니라는 이유로 reposition 에 섮여 들어가면,
            #   의도된 런지가 '모션 없는 미끄러짐'으로 오판된다
            #   (v201 실측: p99 19.0 m/s 가 간헐적으로 터졌다).
            #   reposition 은 본래 묻는 것—서 있는 자세로 끌려가는가—만 남긴다.
            lunge = (".slide." in clip) or (".sliding_catch." in clip)
            if k == "batter":
                # v212: 볼넷으로 **걸어 나가는** 구간은 주루가 아니다. 죽은 공이라
                #   제품이 의도적으로 걷는 속도(설계 3.4 m/s)로 보내는데, base running
                #   밴드(설계 5~10)로 재면 매번 하한 미달이 된다.
                #   리드오프·타석 입장을 따로 뺀 것과 같은 이유다.
                # v227 [감사] 'batter walk-in' 버킷을 걷어냈다 — a._walkUp 이 v213 u1(타석 입장 = 즉시 배치)
                #   이후 src 어디에서도 true 가 되지 않아 게이트 5/5 회 0 프레임이었고, 그 밴드는
                #   '[SKIP: 0 frames]' 를 PASS 로 찍고 있었다. 어떤 정적 검증기도 그 밴드를 고정하지 않는다.
                if A.get("d"):
                    group = "walk-to-first"
                else:
                    group = "batter" if running else "reposition"
            # ⚠ v213 [검출기 결함]: `k[0] in "rt"` 는 **우익수(rf)** 까지 주자로 넣었다.
            #   주자 슬롯은 r0·r1·r2(실제)와 t0·t1(임시)뿐인데, 야수 id 중 rf 하나가
            #   같은 글자로 시작한다. 그래서 우익수의 달리기가 base running 밴드로 재졌고,
            #   우익수는 대부분 짧게 종종걸음이라 중앙값을 끌어내렸다
            #   (실측: rf 248프레임 p50 1.6, 5.0 미만 163프레임 — runner 중앙값이
            #    판마다 4.0~6.5 로 널뛴 원인이 이것이다. 동시에 fielder 표본에서는 빠져 있었다).
            elif len(k) > 1 and k[0] in "rt" and k[1].isdigit():
                # v209: 리드오프는 **주루가 아니다.** 투구마다 3 m 를 종종걸음으로 나갔다
                #   돌아오는 동작이라 4.2 m/s 로 설계돼 있고, 이것이 'runner' 표본에 섞이면
                #   base running 밴드(5~10)의 중앙값을 끌어내린다(실측 p50 4.3 → FAIL).
                #   타석 입장(batter walk-in — v227 에 대상이 사라져 걷어냄)을 따로 뺐던 것과 같은 이유다.
                if A.get("l"):
                    group = "lead-off"
                else:
                    group = "runner" if running else "reposition"
            else:
                group = "fielder" if running else "reposition"
            if lunge and not running:
                group = "lunge/slide"
            mps = dm / dt * scale
            # v227 [감사] v203 의 '타석 입장은 화면 속도로 잰다' 예외를 걷어냈다 — 그 버킷이 사라졌다(위 주석).
            speeds[group].append(mps)
            if group == "reposition":
                repo_by_clip[(A.get("c") or "?")].append(mps)
            # v213: runner 중앙값이 판마다 4.0~6.5 로 널뛴다. 어느 슬롯이 느린지
            #   말하지 않으면 매번 추측하게 된다 — 느린 프레임을 슬롯별로 센다.
            if group == "runner":
                run_by_slot[k].append(mps)
        if "b" in a and "b" in b:
            dm = metres(b["b"]["x"] - a["b"]["x"], b["b"]["y"] - a["b"]["y"])
            if 1e-6 < dm <= 2.5:   # 한 프레임 2.5 m 초과 = 공 위치 강제 대입
                # ⚠ v213: 집어 들기·구르기(ballArc seam)는 **송구가 아니다.**
                #   설계 7~14 m/s 라 송구·투구와 섞으면 중앙값이 밴드 밖으로 끌려간다
                #   (실측 23.1 → 18.1/18.4/18.8). 제품이 SC.ball._seam 으로 스스로 구분한다.
                #   v212 가 볼넷 걸어나가기를 walk-to-first 로 뺀 것과 같은 조치다.
                grp = "ball-seam" if (a["b"].get("s") or b["b"].get("s")) else "ball"
                speeds[grp].append(dm / dt * scale)

    # 셀 유지 시간
    dwell: dict[str, list[float]] = defaultdict(list)
    runs: dict[str, list] = {}
    for rec in samples:
        for k, A in rec["a"].items():
            f = A.get("f")
            if not f:
                continue
            prev = runs.get(k)
            if prev and prev[0] == f:
                prev[2] = rec["t"]
            else:
                if prev:
                    dwell[prev[0]].append(prev[2] - prev[1] + 16)
                runs[k] = [f, rec["t"], rec["t"]]
    for prev in runs.values():
        dwell[prev[0]].append(prev[2] - prev[1] + 16)

    # 연출 중 가장 많이 보이는 동작 클립(투구·송구·포구)은 셀이 확실히 보여야 한다.
    action = [g for g in ("pitcher_pitch", "catcher_catch_back", "catcher_throw_back",
                          "fielder_sliding_catch", "batter_swing_back")]
    action_dwell: list[float] = []
    for f, v in dwell.items():
        if f.split(".")[0] in action:
            action_dwell.extend(v)

    def pct(v: list[float], q: float) -> float:
        v = sorted(v)
        return v[min(len(v) - 1, int(len(v) * q))] if v else 0.0

    report = {
        # v227: 실제 캡처 길이(주루 표본 연장 포함)를 적는다 — 기본 길이와 다를 수 있다.
        "stadium": geo["stadium"], "seconds": captured, "base_seconds": SECONDS,
        "runner_count_in_page": run_n, "frames": len(samples),
        "play_time_scale": scale,
        "note": "speeds_mps are screen speeds multiplied back by play_time_scale, i.e. the designed real-world speeds",
        "units_per_metre": {"x": round(ux, 3), "y": round(uy, 3)},
        "speeds_mps": {k: {"n": len(v), "p50": round(pct(v, .5), 1), "p90": round(pct(v, .9), 1),
                           "max": round(max(v), 1)} for k, v in speeds.items() if v},
        #  v215: 실패해도 p10·min 만으로는 원인을 알 수 없었다(정상·결함 분포가 같았다).
        #    프레임 몇 장짜리 셀이 몇 개인지 히스토그램으로 남긴다.
        "action_cel_dwell_ms": {"n": len(action_dwell), "p10": round(pct(action_dwell, .1)),
                                "min": round(min(action_dwell)) if action_dwell else 0,
                                "hist": {str(k): sum(1 for d in action_dwell
                                                     if k*16.67 <= d < (k+1)*16.67)
                                         for k in range(1, 7)},
                                "under2f": sum(1 for d in action_dwell if d < 31.0)},
        "javascript_errors": errors,
    }

    checks: list[tuple[str, bool, str]] = []
    # v227 [감사] 표본이 모자라 판정하지 못한 검사. 예전에는 '[SKIP: n frames]' 이름을 단 채 **PASS 로**
    #   checks 에 들어가 'N PASS' 에 함께 세였다(게이트 로그: 'PASS batter walk-in … [SKIP: 0 frames]').
    #   판정하지 않은 것은 통과가 아니다 — 따로 모아 SKIP 으로 찍고 PASS 수에서 뺀다.
    skips: list[tuple[str, str]] = []

    def band(group: str, lo: float, hi: float, note: str, need: int = 100,
             required: bool = False) -> None:
        v = speeds.get(group) or []
        p50 = pct(v, .5)
        name = f"{group} median speed within {lo}–{hi} m/s ({note})"
        if len(v) < need:    # 이 표본 구간에 해당 장면이 없었으면 판정하지 않는다
            if required and len(v) >= 50:
                #  v227 [감사 · 실측]: 연장 캡처(180 s)로도 400 을 못 채우는 판이 있다(340 · v225 게이트 63). 얇은 표본의 중앙값은 정지 출발 가속에 끌려
                #    **아래로만** 치우친다(v201) — 그래서 위쪽 한계만 판정한다. 이 밴드가 지키는 v197 결함(주자 중앙값 18.7 m/s)은 위쪽이다.
                #    예전에는 이 경우 통째로 SKIP(통과로 집계)였으니 그보다 엄격하다.
                checks.append((name + " — 얇은 표본: 위쪽만", p50 <= hi,
                               f"measured {p50:.1f} m/s from {len(v)} frames(< {need}) — 위쪽 {hi} 만 판정"))
            elif required:   # v227: 표본을 채우려 캡처를 늘렸는데도 거의 없으면 눈이 먼 것이다 → FAIL
                checks.append((name, False,
                               f"표본 부족 {len(v)} < 50 frames — {captured:.0f}s 캡처(연장 포함)로도 "
                               f"주루 장면이 거의 없었다(근사 계수 {run_n})"))
            else:
                skips.append((name, f"{len(v)} < {need} frames"))
            return
        checks.append((name, lo <= p50 <= hi, f"measured {p50:.1f} m/s from {len(v)} frames"))

    # v201: 주루 표본은 회차마다 크게 흔들린다(실측 n=193 ~ 1511).
    #   얇은 표본에서는 중앙값이 '정지 출발 가속 구간'에 지배당해 2.5 m/s 까지 내려간다
    #   (같은 빌드로 네 번 돌려 한 번). 그건 결함이 아니라 표본이 모자란 것이므로
    #   400프레임(≈6.7초) 미만이면 판정하지 않는다 — 거짓 실패를 만들지 않는다.
    #   ⚠ v227 [감사]: 이 밴드만은 SKIP 으로 빠지지 않는다 — 캡처를 늘려 표본을 채우고(RUNNER_NEED 주석),
    #     그래도 모자라면 FAIL 이다. 이 검증기의 핵심 판정(v197 결함)이기 때문이다.
    band("runner", 5.0, 10.0, "real base running is 6–9 m/s", need=RUNNER_NEED, required=True)
    band("lead-off", 2.5, 6.0, "a lead is a jog off the bag, not base running", need=120)
    band("batter", 4.0, 10.0, "home to first averages about 6.4 m/s")
    # v227 [감사] band("batter walk-in", 0.8, 1.6, …) 를 걷어냈다 — a._walkUp 이 v213 이후 true 가 되지 않아
    #   게이트 5/5 회 0 프레임이었다(위 그룹 분류의 주석).
    # v213 [사용자 지시]: "볼넷 출루 시 주자가 너무 느리게 나아감. 2배는 빠르게 바꿀 것."
    #   설계 3.4 → 6.8 m/s. 이제 주루와 같은 속도대이므로 밴드도 주루 범위로 올린다.
    #   버킷 자체는 남긴다 — 볼넷 구간이 몇 표본이나 잡히는지 따로 보이는 편이 낫다.
    band("walk-to-first", 5.0, 10.0, "볼넷 진루(v213: 주루와 같은 속도대)")
    # v200: 이동 판정이 실제 변위 기반으로 바뀌면서, 예전에 run=false 로 빠져 있던
    #   "비켜서기(3.4 m/s)·베이스 커버" 같은 **걷는 이동**도 이제 제대로 다리 모션이 재생된다.
    #   그래서 야수 중앙값은 걷기 쪽으로 내려간다. 야수는 걷기와 전력질주를 모두 하므로
    #   중앙값 밴드를 넓게 두고, 의미 있는 상한은 아래 p99 검사가 맡는다.
    band("fielder", 2.5, 12.0, "fielders both shuffle and sprint")
    band("ball", 20.0, 48.0, "infield throws 30–38, pitches 33–45 m/s")
    # v213: 이음새/구르기 전용 밴드. 상한이 있는 것이 핵심이다 —
    #   v211 이 두 번 밟은 '거리를 고정 ms 로 옮겨 이음새가 송구보다 빨라지는' 함정을
    #   여기서 잡는다(당시 화면 167·205~245 m/s 였고 아무 검출기도 보지 않았다).
    band("ball-seam", 5.0, 18.0, "집어 들기·구르기·튀기기·파울 — 송구도 투구도 아니다(설계 7~14 m/s)")
    # 달리기 모션이 재생되는 동안에는 사람의 최고속도를 넘지 않는다.
    for g in ("runner", "fielder", "batter"):
        v = speeds.get(g) or []
        if len(v) < 30:
            # v227: 예전에는 아무 줄도 없이 사라졌다 — 판정하지 않았다는 사실을 SKIP 으로 남긴다.
            skips.append((f"{g}: running motion never outruns a sprinter", f"{len(v)} < 30 frames"))
            continue
        checks.append((f"{g}: running motion never outruns a sprinter",
                       pct(v, .99) <= 16, f"p99 {pct(v, .99):.1f} m/s, max {max(v):.1f}"))
    # 달리기로 그리지 않는 이동(플레이 사이 정위치 복귀)도 순간이동처럼 보이지 않아야 한다.
    rp = speeds.get("reposition") or []
    if rp:
        worst = sorted(((max(v), k, len(v)) for k, v in repo_by_clip.items()), reverse=True)[:4]
        blame = " | ".join(f"{k} max {m:.1f} n{n}" for m, k, n in worst)
        checks.append(("non-running repositioning stays below 16 m/s at p99",
                       pct(rp, .99) <= 16,
                       f"p99 {pct(rp, .99):.1f} m/s, max {max(rp):.1f}  — {blame}"))
    else:
        skips.append(("non-running repositioning stays below 16 m/s at p99", "0 frames"))
    #  ⚠ v215 [임계 교정] 33 은 **60 Hz 의 두 프레임(33.33 ms)에 정확히 걸터앉은 숫자**다.
    #    rAF 간격은 16.4~17.2 ms 로 흔들리므로 진짜 2프레임짜리 셀도 32.8~34.4 ms 로 측정된다
    #    — p10 이 경계 양쪽을 오간다(실측: 같은 코드에서 PASS/FAIL 이 번갈아 나왔고,
    #    v215 변경 전후 모두 같았다. 즉 제품이 아니라 임계의 문제다).
    #    계약은 "**두 렌더 프레임**" 이므로 임계도 **실측 프레임 간격**에서 뽑는다.
    _ivs = sorted(b["t"] - a["t"] for a, b in zip(samples, samples[1:])
                  if 4 <= (b["t"] - a["t"]) <= 40)
    _frame = _ivs[len(_ivs)//2] if _ivs else 16.67
    _two = 2 * _frame * 0.97                      # 측정 흔들림 3%
    #  ⚠ v215 [임계 교정] 예전 판정 `p10 >= 33` 은 **동전 던지기였다.**
    #    33 은 60 Hz 두 프레임(33.33 ms)에 정확히 걸터앉은 숫자이고, 이 게임은 어떤 상태에서도
    #    한 프레임짜리 셀이 8~9% 나온다 — 그래서 p10 이 늘 33 근처에 놓이고, rAF 지터가
    #    그 샘플을 32.9 로 만드느냐 33.4 로 만드느냐로 PASS/FAIL 이 갈렸다.
    #    실측(정상 vs 결함 주입): p10 33/33 · min 16/16 · 1프레임 셀 82/91 — **구분되지 않는다.**
    #    한 표본이 아니라 **분포**로 본다. 한 프레임짜리 셀의 비율을 보고,
    #    임계는 오래된 기준선(8~9%) 위에 둔다 — 회귀로 이 비율이 치솟으면 잡힌다.
    #  ⚠ 남은 사실 하나: 8~9% 라는 기준선 자체가 제품이 선언한 HARD_CEL_MS 와 어긋난다.
    #    v215 는 그 원인을 밝히지 못했다(지연 복귀는 원인이 아니었다 — 주입해도 분포가 같다).
    _1f = [d for d in action_dwell if d < _frame * 1.55]
    _r1 = (len(_1f) / len(action_dwell)) if action_dwell else 0.0
    checks.append(("action cels stay on screen for at least two render frames",
                   bool(action_dwell) and _r1 <= 0.14,
                   f"한 프레임 셀 {len(_1f)}/{len(action_dwell)} = {_r1*100:.1f}% (상한 14%) "
                   f"· 프레임 {_frame:.2f} ms · p10 {pct(action_dwell, .10):.1f} ms"))
    checks.append(("no javascript errors during play", not errors, "; ".join(errors[:3])))

    report["one_frame_placements"] = dict(placements)   # v216: 고립 걸음(대입) 집계 — 어디서 왔는지 보이게
    report["skipped"] = [f"{n} [{why}]" for n, why in skips]   # v227: 판정하지 않은 검사
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")

    print(f"motion capture: {captured:.0f}s (기본 {SECONDS:.0f}s + 주루 표본 연장 {extra:.0f}s · "
          f"근사 주루 표본 {run_n}, 목표 {RUN_TARGET}) — {len(samples)} frames")
    failed = 0
    for name, good, detail in checks:
        print(("  PASS " if good else "  FAIL ") + name + ("" if good else " — " + detail))
        if good:
            continue
        failed += 1
    for name, why in skips:   # v227: 표본 부족 — 통과로 세지 않는다
        print(f"  SKIP {name} — 판정할 표본 부족({why})")
    # v201: reposition 은 '달리기 클립이 아닌 모든 이동'이라 수가 확 늘면
    #   어디서 온 건지 보이지 않으면 판단할 수 없다. 항상 찍는다.
    top = sorted(((len(v), k, max(v)) for k, v in repo_by_clip.items()), reverse=True)[:6]
    print("  reposition by clip: " + " | ".join(f"{k} n{n} max{m:.1f}" for n, k, m in top))
    if placements:   # v216: 속도에서 뺀 고립 걸음(좌표 대입) — 사구 리코일 등. 늘면 제품이 '툭' 옮기는 곳이 는 것이다
        _pl = sorted(placements.items(), key=lambda kv: -kv[1])[:6]
        print("  one-frame placements (excluded): " + " | ".join(f"{k} n{n}" for k, n in _pl))
    rr = sorted(speeds.get("runner") or [])
    if rr:
        print("  runner percentiles: " + " ".join(
            f"p{int(q*100)}={pct(rr, q):.1f}" for q in (.10, .25, .50, .75, .90)))
    # v213: runner 중앙값이 판마다 4.0~6.5 로 널뛴다. 어느 슬롯이 느린지 말하지 않으면
    #   매번 추측하게 된다 — 슬롯별 표본 수 / 중앙값 / 5.0 미만 프레임 수를 찍는다.
    if run_by_slot:
        _rs = sorted(((k, len(v), round(sorted(v)[len(v)//2], 1),
                       sum(1 for x in v if x < 5.0)) for k, v in run_by_slot.items()),
                     key=lambda r: -r[1])
        print("  runner by slot (n/p50/<5.0): " + " | ".join(
            f"{k} {n}/{p}/{s}" for k, n, p, s in _rs))
    print(json.dumps(report["speeds_mps"], ensure_ascii=False))
    _skip_tail = f" / {len(skips)} SKIP(표본 부족)" if skips else ""
    print(f"motion contract: {len(checks)-failed} PASS / {failed} FAIL{_skip_tail}")
    if NEG.on:
        raise SystemExit(NEG.verdict([n for n, good, _d in checks if not good]))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
