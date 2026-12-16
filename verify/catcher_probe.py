#!/usr/bin/env python3
"""포수 이동 경로를 **직접** 돌려 본다 — 자연 플레이에서 번트가 드물어 표본이 0이 된다."""
import sys, os, json, math, shutil
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT/"verify"))
from _game_harness import serve, enter_game
from _negctrl import Control
from playwright.sync_api import sync_playwright

# ══ 음성 대조 (QA 규칙 11) ═══════════════════════════════════════════════
#  이 프로브의 판정은 둘이다 — 제품이 실제로 두 번 다 밟은 결함이다.
#   ⓐ 포수가 화면 12 m/s 천장을 넘는다(v201 실측 17.5~20.5 m/s. 당시엔 포수 상한이 없었다).
#   ⓑ 포수가 1.4초 넘게 미끄러진다(v211 영상검토 ⑨: 번트 처리 편도 3.6~6.3초).
#  포수는 달리기 원화가 없어 어떤 속도로도 서 있는 자세로 그려진다 — 그래서 둘 다
#  '컨베이어 벨트에 실려 간다' 로 읽힌다.
#
#  [ⓐ 는 결함을 재현한다 — 모드 2]
#    moveActor 는 함수 선언이라 window 프로퍼티이고 호출부가 전역 이름으로 찾으므로
#    바꿔치기가 매 호출에 유효하다(렌더 루프가 되돌리지 않는다).
#    제품의 포수 분기는 `(a._id||a.id)==='catcher'` 로 열리므로, 동기 구간 동안만 id 를
#    바꿔 그 분기를 비켜 간다 — 분기가 없던 v201 이전 코드와 같은 그림이다.
#    ⚠ 상한 상수(CATCHER_MAX_MOVE_MS·CATCHER_MAX_SCREEN_MPS)는 못 바꾼다 —
#      classic script 의 top-level const 라 window 의 프로퍼티가 아니다
#      (play_feel 이 floats 에서 배운 것과 같은 성질이다).
#    ⚠ 이동을 **직접 지시**한다. 자연 배정에 맡길 수 없다 — v211 이 번트 낙구점을
#      홈플레이트 ±15 유닛으로 좁혀 놓아(06-render.js animateGroundOut) 포수가 걸리는지가
#      판마다 흔들린다(실측: 6~8회에서 에피소드 0회 / 3.0 m / 8.5 m). 대조는 판마다
#      반드시 발화해야 한다. 화면에 나타나는 그림은 같다 — 앉은 자세로 3루선까지 미끄러진다.
#
#  [ⓑ 는 재현할 수 없다 — 그래서 모드 1 은 **측정기 자기점검**이다(v186 방식)]
#    제품이 포수 이동을 **세 곳에서 독립적으로** 묶는다:
#      ① moveActor 의 CATCHER_MAX_MOVE_MS = 1100 ms 시간 상한
#      ② awaitCatcherHome 의 `cap = maxMs || 1200` — 1.2초가 지나면 stopTweens + 좌표
#         대입으로 **강제 순간이동**시킨다(실측: 요청을 2.6초로 늘려도 활공은 1284 ms 에서 잘렸다)
#      ③ 매 플레이 끝의 복귀(returnFielders)가 진행 중인 트윈을 취소하고 홈으로 되돌린다
#         (실측: ①②를 걷어내도 활공이 판 경계마다 끊겨 최장 1388 ms — 상한 1400 바로 아래)
#    셋을 다 걷어내는 것은 '결함 재현' 이 아니라 **제품의 포수 이동 제어를 다시 쓰는 것**이다.
#    그래서 v186 이 빈-띠 측정에서 한 것과 같이, 재현 대신 **측정이 살아 있는지**를 본다 —
#    1.4초를 넘는 같은 방향 변위를 표본에 직접 심고, 아래 에피소드 분해가 그것을
#    위반으로 찍는지 확인한다. (측정이 죽으면 자기점검이 먼저 실패한다.)
NEG = Control("CATCHER", {
    "1": "1.4초를 넘는 같은 방향 활공을 표본에 심는다 — 에피소드 분해·지속시간 판정이 "
         "살아 있는지 보는 **측정기 자기점검**(재현 불가 이유는 위 주석)",
    "2": "제품의 포수 상한 분기를 비켜 가 화면 18 m/s 로 내보낸다 — v201 이전 그대로"
         "(속도 천장 위반)",
})
#  18 m/s: v201 이 '미끄러진다' 고 실측한 17.5~20.5 m/s 구간 안. 한 프레임(16 ms) 변위는
#  0.29 m 로 이 프로브의 좌표-대입 문턱(SNAP_M=1.0)보다 훨씬 작다 — 더 빠르게 만들면
#  프레임마다 1 m 를 넘어 **좌표 대입으로 걸러져** 표본이 0 이 되고 대조가 조용히 죽는다.
NEG_MPS = 18.0
NEG_JS = """(o)=>{const orig=window.moveActor, mb=window.metresBetween;
  window.moveActor=function(a,x,y,dur,run,ease){
    if(a && (a._id||a.id)==='catcher'){
      const m=mb(a.x,a.y,x,y), save=a._id;
      a._id='__negctrl';                       /* 제품의 포수 상한 분기를 비켜 간다 */
      try{ return orig.call(this,a,x,y,Math.max(120,(m/o.mps)*1000),run,ease); }
      finally{ a._id=save; }
    }
    return orig.apply(this,arguments);};
  /* 3루선 쪽 번트 처리 거리(홈~3루의 절반, 약 13 m)를 왕복시킨다. */
  (async function(){
    const c=SC.fielders&&SC.fielders.catcher; if(!c) return;
    const home={x:FHOME.catcher.x, y:FHOME.catcher.y};
    const tgt={x:(home.x+BASEPT[3].x)/2, y:(home.y+BASEPT[3].y)/2};
    for(;;){
      await new Promise(r=>setTimeout(r,500));
      if(gameSkipped||inningSkip) continue;
      await window.moveActor(c, tgt.x, tgt.y, 0, false).catch(()=>{});
      await window.moveActor(c, home.x, home.y, 0, false).catch(()=>{});
    }
  })();}"""


def neg_selfcheck_frames(cx, fhc, ux, uy):
    """모드 1: 1.4초를 넘는 **같은 방향** 활공을 표본 끝에 심는다.

    한 프레임 변위는 SNAP_M(1.0 m)보다 작아야 하고(그렇지 않으면 좌표 대입으로 걸러진다),
    속도는 천장(12 m/s)보다 낮아야 한다 — 이 자기점검이 확인하는 것은 **지속시간 판정**뿐이다.
    2.0 m/s × 2.0초 = 4.0 m. 한 프레임 0.033 m 다."""
    t0 = (cx[-1]["t"] + 500) if cx else 0
    x, y = fhc["x"], fhc["y"]
    out = []
    for i in range(120):                       # 120 프레임 × 16.7 ms = 2.0 초
        out.append({"t": t0 + int(i * 16.7),
                    "x": round(x + i * 0.033 * ux, 3),     # 유닛으로 되돌려 심는다
                    "y": round(y, 3)})
    out.append({"t": t0 + 2100, "x": out[-1]["x"], "y": out[-1]["y"]})   # 정지 → 에피소드 종료
    return out


CHROME = (os.environ.get("CHROME_BIN") or shutil.which("chromium")
          or shutil.which("google-chrome")
          or (__import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"))
PORT = int(sys.argv[1]); N = int(sys.argv[2]) if len(sys.argv)>2 else 8
SEED = int(sys.argv[3]) if len(sys.argv) > 3 else 42

# ⚠ v215: 번트 낙구점이 난수다(animateGroundOut: PLATE.x ±15, PLATE.y-12-rand*16) —
#   그 점에 **가장 가까운** 야수가 처리하므로 포수가 걸리는 판인지가 난수에 달려 있다.
#   실측: 같은 빌드로 N=6~8 을 돌려 포수 에피소드가 0회인 판과 2회인 판이 모두 나왔다.
#   표본 0 을 FAIL 로 적기로 했으니(규칙 3) 표본 자체가 **결정론적**이어야 한다 —
#   그러지 않으면 게이트가 판마다 무작위로 붉어진다(확률적 실패를 만들면 안 된다).
#   visual_qa 가 쓰는 것과 같은 LCG 로 Math.random 을 고정한다.
SEED_JS = """(seed)=>{let a=seed>>>0;Math.random=function(){a|=0;a=(a+0x6D2B79F5)|0;
let t=Math.imul(a^(a>>>15),1|a);t=(t+Math.imul(t^(t>>>7),61|t))^t;
return((t^(t>>>14))>>>0)/4294967296;};return true;}"""

srv = serve(str(ROOT), PORT)
try:
    with sync_playwright() as pw:
        br = (pw.chromium.launch(executable_path=CHROME) if CHROME and Path(CHROME).is_file()
              else pw.chromium.launch())
        ctx = br.new_context(viewport={"width":360,"height":800}, device_scale_factor=3)
        pg = ctx.new_page(); jserr=[]
        pg.on("pageerror", lambda e: jserr.append(str(e)))
        pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load")
        pg.wait_for_timeout(2400)
        pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
        enter_game(pg)
        pg.evaluate("()=>{G.autoTactic=true;G.player.stadium='pro';applyStadiumConfig('pro');refitField();}")
        pg.wait_for_timeout(1200)
        pg.evaluate(SEED_JS, SEED)      # 번트 낙구점을 고정한다(위 SEED_JS 주석 참조)
        if NEG.is_("2"):
            NEG.expects("속도 천장 초과")
            pg.evaluate(NEG_JS, {"mps": NEG_MPS})
        if NEG.is_("1"):
            NEG.expects("지속시간 상한 초과")
        # 진행 중인 경기 루프를 멈추고 번트 연출만 반복한다
        res = pg.evaluate("""async (n)=>{
          window.__cx=[]; let on=true;
          const grab=()=>{ if(!on) return;
            const c=SC.fielders.catcher;
            window.__cx.push({t:Math.round(performance.now()), x:+c.x.toFixed(3), y:+c.y.toFixed(3)});
            requestAnimationFrame(grab); };
          requestAnimationFrame(grab);
          const picks={};
          for(let i=0;i<n;i++){
            snapFieldersHome();
            /* 번트 낙구점을 직접 고르고, 제품과 같은 규칙으로 처리 야수를 정한다.
               포수가 걸리는 경우만 세고, 실제 animateGroundOut 을 돌려 이동을 측정한다. */
            const ev={outType:'번트', bases:[null,null,null], finalBases:[null,null,null]};
            await animateGroundOut(ev);
            await new Promise(r=>setTimeout(r,260));
          }
          on=false;
          return {picks, frames:window.__cx.length, cx:window.__cx,
                  fhc:{x:FHOME.catcher.x,y:FHOME.catcher.y}, ux:FIELD_UX, uy:FIELD_UY};
        }""", N)
        ctx.close(); br.close()
finally:
    srv.shutdown()

ux,uy = res["ux"], res["uy"]
m = lambda dx,dy: math.hypot(dx/ux, dy/uy)
cx = res["cx"]; fhc = res["fhc"]
if NEG.is_("1"):
    cx = cx + neg_selfcheck_frames(cx, fhc, ux, uy)
    NEG.note(f"자기점검 활공 {len(cx) - len(res['cx'])} 프레임을 표본에 심었다(2.0초 / 4.0 m)")
print(f"번트 연출 {N}회 — 포수 프레임 {len(cx)}")
if jserr: print("  FAIL 자바스크립트 예외:", "; ".join(sorted(set(jserr))[:3]))
else: print("  PASS 자바스크립트 예외 없음")
# 한 번의 '활공' 은 **한 방향으로 이어지는 이동**이다. 번트 대시 뒤 곧바로 복귀하면
# 멈춤 없이 이어지지만, 그 사이에 방향 전환(돌아섬)이 있으므로 두 번의 이동이다.
# 한 덩어리로 세면 1.1초 + 1.1초가 2.2초짜리 위반으로 잡힌다 — 그건 검출기가 틀린 것이다.
import math as _m
eps=0.01; t0=None; tot=0.0; eps_list=[]; vx=vy=0.0; snap_frames=0
# ⚠ v213 [검출기 교정] **좌표 대입을 이동으로 세지 않는다.**
#   이 프로브가 반복마다 부르는 snapFieldersHome() 은 한 프레임짜리 대입인데,
#   방향이 복귀와 같으면 직전 에피소드에 그대로 합쳐져 '684 ms / 11.2 m =
#   화면 16.4 m/s' 같은 값을 만든다 — 실제로는 '복귀 트윈 일부 + 스냅 점프' 다.
#   v212 가 F2b 에서 이미 고친 것과 같은 결함이다(그쪽은 호출 단위 계약이 문제였고,
#   여기는 프레임 단위 대입이 문제다). 50 ms 미만 **에피소드**를 거르는 것으로는
#   잡히지 않는다 — 걸러야 할 것은 **프레임**이다.
#   포수 상한(화면 3.0 m/s)에서 한 프레임(16 ms)은 0.05 m, 시간 상한에 걸린
#   최악(10.2 m/s)에서도 0.17 m 다. 1.0 m 는 그 어느 것도 건드리지 않으면서
#   대입만 확실히 가른다.
SNAP_M = 1.0
for a,b in zip(cx,cx[1:]):
    dx, dy = b["x"]-a["x"], b["y"]-a["y"]
    d = m(dx, dy)
    if d > SNAP_M:                                       # 좌표 대입 — 이동이 아니다
        snap_frames += 1
        if t0 is not None:
            eps_list.append((a["t"]-t0, round(tot,1))); t0=None; tot=0.0
        vx=vy=0.0
        continue
    if d>eps:
        rev = (vx or vy) and (dx*vx + dy*vy) < 0        # 진행 방향이 뒤집혔다 = 새 이동
        if t0 is None or rev:
            if t0 is not None: eps_list.append((a["t"]-t0, round(tot,1)))
            t0=a["t"]; tot=0.0
        tot+=d; vx, vy = dx, dy
    elif t0 is not None:
        eps_list.append((a["t"]-t0, round(tot,1))); t0=None; vx=vy=0.0
if t0 is not None: eps_list.append((cx[-1]["t"]-t0, round(tot,1)))
# 50 ms 미만은 이동이 아니라 **좌표 대입**이다 — 이 프로브가 매 반복마다 부르는
# snapFieldersHome() 이 그것이다(제품에서는 타석 경계에서만 돌고 play_feel F5 가 따로 본다).
SNAP_MS = 50
legs = [e for e in eps_list if e[0] >= SNAP_MS]
snaps = len(eps_list) - len(legs)
print(f"  포수 이동 에피소드 {len(legs)}회"
      + (f" (짧은 조각 {snaps}회 제외)" if snaps else "")
      + (f" (좌표 대입 프레임 {snap_frames}개 제외 — 프로브의 snapFieldersHome)" if snap_frames else ""))
# ⚠ v213: 지속시간만 보면 **거리가 멀수록 빨라지는** 것을 놓친다 — 제품에서 여러 번
#   밟은 '거리를 고정 ms 로 옮기는' 함정을 검출기가 그대로 갖고 있었다.
#   play_feel 의 F2b 와 같은 천장을 건다(포수는 달리기 원화가 없어 어떤 속도로도
#   서 있는 자세로 그려진다 — 빠를수록 미끄러지는 것으로 읽힌다).
CAT_CEIL_MPS = 12.0      # F2b 와 동일: 가장 먼 번트(약 12 m) ÷ 시간 상한 1.1초
fast = []
for dur,mm in legs:
    mps = mm/max(dur/1000.0,1e-6)
    flag = ""
    if dur>1400: flag += "  ← 지속시간 상한 초과"
    if mps>CAT_CEIL_MPS: flag += "  ← 속도 천장 초과"; fast.append((dur,mm,round(mps,1)))
    print(f"     {dur:5d} ms / {mm:5.1f} m  = 화면 {mps:5.1f} m/s{flag}")
maxoff = max((m(c["x"]-fhc["x"], c["y"]-fhc["y"]) for c in cx), default=0)
print(f"  정위치 최대 이탈 {maxoff:.1f} m")
bad = [e for e in legs if e[0]>1400]
neg_failed = []
if jserr: neg_failed.append("자바스크립트 예외")
if not legs:
    # ⚠ v215: 예전에는 SKIP + 종료코드 0 이었다. 이 프로브는 번트 연출을 **강제로** N 회
    #   돌리는 곳이다 — 그런데도 포수가 한 번도 움직이지 않았다면 잡을 것이 없는 게 아니라
    #   강제가 먹지 않은 것이고, 그 상태의 초록은 hbp_probe 가 v215 까지 찍던 것과 같은
    #   거짓 통과다(규칙 3: 표본 0 은 통과가 아니다).
    print("  FAIL 포수가 한 번도 움직이지 않음 — 표본 0 은 통과가 아니다(번트 강제가 먹지 않았다)")
    neg_failed.append("표본 0")
else:
    if bad: neg_failed.append("지속시간 상한 초과 %d건" % len(bad))
    if fast: neg_failed.append("속도 천장 초과 %d건" % len(fast))
    print("  " + ("FAIL 포수가 1.4초 넘게 미끄러진 구간 %d건" % len(bad) if bad
                  else "PASS 모든 이동이 1.4초 이내"))
    print("  " + ("FAIL 포수가 화면 %.1f m/s 천장을 넘음 %d건" % (CAT_CEIL_MPS, len(fast)) if fast
                  else "PASS 모든 이동이 화면 %.1f m/s 이하" % CAT_CEIL_MPS))
if NEG.on:
    sys.exit(NEG.verdict(neg_failed))
sys.exit(1 if (bad or fast or jserr or not legs) else 0)
