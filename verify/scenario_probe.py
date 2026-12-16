#!/usr/bin/env python3
"""v211 시나리오 프로브 — 자연 플레이에서 거의 안 나오는 경로를 **강제로** 돌려 본다.

자동 경기 180초에서는 실책 3종·악송구·번트가 표본 0~1건이라, 검출기가 SKIP 으로 조용히
지나간다. v210 에서 확인한 규칙: **표본 0 인 검출기는 눈이 먼 것이다.**
여기서는 MASTER 무장으로 그 경로들을 반복 발생시켜 표본을 만든다.

v227 [감사]: 240 초는 이제 **상한**이다. 실책 분포 판정에 필요한 표본이 모이면 일찍 멈춘다
(아래 '조기 종료' 주석). 표본 0 인 하위 검사는 PASS 가 아니라 SKIP 으로 찍고 통과로 세지 않는다.
"""
from __future__ import annotations
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
import json, math, os, shutil, sys, time
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "verify"))
from _game_harness import serve, enter_game
from _negctrl import Control
from playwright.sync_api import sync_playwright

# ══ 음성 대조 (QA 규칙 11) ═══════════════════════════════════════════════
#  이 프로브는 '자연 플레이에서 표본 0 이 되는 경로' 를 강제로 도는 곳이다. 그래서 대조도
#  그 경로의 판정 두 개를 겨눈다 — 둘 다 제품이 실제로 밟았던 결함이다.
#   ⓐ 판정 텍스트 겹침: 같은 통로에 두 줄이 겹쳐 올라가 읽을 수 없었다. 고침은
#      floatText 첫머리의 **같은 통로 걷어내기**다(06-render.js). 그 걷어내기를 되돌리면
#      결함이 그대로 돌아온다.
#   ⓑ 실책 3종 분포: 연출 분기 하나가 도달 불가가 되는 것(예: muff 분기가 죽는 것).
#      errorType 을 다른 종류로 바꿔 그 분기를 도달 불가로 만든다.
#  둘 다 렌더 루프가 되돌리지 않는다 — floatText·animateError 는 함수 선언이라
#  window 프로퍼티이고 호출부가 전역 이름으로 찾는다.
NEG = Control("SCENARIO", {
    "1": "floatText 의 '같은 통로 걷어내기' 를 걷어내고 같은 자리에 한 줄 더 띄운다 — "
         "판정 텍스트가 겹쳐 올라가던 상태 그대로",
    "2": "실책 종류 muff 를 weak 으로 바꿔 muff 연출을 도달 불가로 만든다 — "
         "연출 분기 하나가 죽은 상태 그대로",
})
NEG_JS = r"""(mode)=>{
  if(mode==='1'){
    /* v211 이전의 floatText — 같은 통로를 걷어내지 않는다. 그리고 겹침이 판마다
       반드시 생기도록 같은 자리에 한 줄을 더 띄운다(통로 폭 FLOAT_LANE_U 안). */
    window.floatText=function(x, y, text, color){
      const push=(xx,tt)=>floats.push({x:xx, y:y, text:tt, color:color,
        t0:performance.now(), dur:Math.max(500, 800/gameSpeed), _lift:computePlateLift(xx,y)});
      push(x, text); push(x+2, String(text)+'·');
    };
    return;
  }
  /* mode 2: 이 프로브의 표본 훅(SAMPLER)보다 **먼저** 돌아 ev 를 바꿔야 기록에 반영된다.
     그래서 SAMPLER 설치 뒤에 덮어쓴다 — 여기서 바꾼 값이 곧 프로브가 보는 값이다. */
  const oe=window.animateError;
  if(oe) window.animateError=function(ev){
    if(ev && ev.errorType==='muff') ev.errorType='weak';
    return oe.apply(this,arguments); };}"""

CHROME = (os.environ.get("CHROME_BIN") or shutil.which("chromium")
          or shutil.which("google-chrome")
          or (__import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8970
SECONDS = float(sys.argv[2]) if len(sys.argv) > 2 else 240
CASES = (sys.argv[3] if len(sys.argv) > 3 else "error,wild").split(",")

# ══ v227 [감사] 조기 종료 ════════════════════════════════════════════════════
#  [사용자 지시] "작업에 지나치게 오랜 시간이 소요되는데 … 검증기의 항목들이 현재 버전에 맞는 것인지
#    체크하고 보완." 이 프로브가 게이트에서 가장 비쌌다(240 초 고정 + 약 14,400 프레임 전송).
#  [게이트 실측 5회: gate_v222·v223_run2·v224·v225·226b] 240 초 동안 실제로 판정을 낸 것은 둘뿐이었다 —
#    JS 예외 없음, 실책 3종 분포(240 초에 20~22건, 종류별 최소 3~4건). 겹침·포수 활공·빈 베이스는
#    5/5 회 표본 0 이었다(각 검사의 주석).
#  → 실책 분포를 판정할 표본(총 ERR_MIN_TOTAL 건 이상 + ERR_KINDS 각 1건 이상 — 아래 판정과 같은 조건)이
#    모이면 멈춘다. 실책은 약 11 초에 한 번이라 보통 70~120 초에 끝난다. 한 종류라도 안 나오면
#    SECONDS 상한까지 그대로 돌고 FAIL 을 낸다 — 판정은 그대로이고 대조 2(muff 제거)도 그대로 운다.
#    조건이 찬 뒤 ERR_TAIL_MS 만큼 더 돌린다 — 마지막 실책 연출이 끝나야 그 연출의 JS 예외까지 본다.
#  'wild' 는 인자에서 빼지 않는다: 주자 있는 악송구(animateWildThrow)를 반복해서 도는 곳은 여기뿐이고,
#    그 경로는 animateError 를 거치지 않아 __err 에 세지 않는다.
ERR_MIN_TOTAL = 6                          # 종류 분포를 판정하는 최소 실책 수(아래 판정이 같은 값을 쓴다)
ERR_KINDS = ("muff", "overthrow", "weak")  # 연출 분기 세 개 — 각각 최소 1건
POLL_MS = 2000
ERR_TAIL_MS = 3000
ERR_STATE = """()=>{const k={}; const E=window.__err||[];
  for(const e of E) k[e.k]=(k[e.k]||0)+1; return {n:E.length, k};}"""

SAMPLER = r"""
(cases)=>{
 window.__on=true; window.__F=[]; window.__err=[]; window.__ev=0; window.__cases=cases;
 window.__characterDiag=true;
 const of=window.floatText;
 window.floatText=function(x,y,t,c){
   const b=(typeof floats!=='undefined')?floats.length:0;
   const r=of.apply(this,arguments);
   const a=(typeof floats!=='undefined')?floats.length:0;
   if(a<=b) window.__ev++;
   return r; };
 // 실책 종류를 기록한다(연출 분기가 실제로 다 도는지)
 const oe=window.animateError;
 if(oe) window.animateError=function(ev){ window.__err.push({t:Math.round(performance.now()),
    k:(ev&&ev.errorType)||'?'}); return oe.apply(this,arguments); };
 const grab=()=>{ if(!window.__on) return;
   const rec={t:Math.round(performance.now()), a:{},
     ball:(SC.ball&&SC.ball.vis)?{x:+SC.ball.x.toFixed(2), y:+SC.ball.y.toFixed(2)}:null,
     /* v227 [감사]: y·크기(sc)도 싣는다 — 겹침 판정을 제품 floatText 와 같은 x·y·글자수·크기 식으로 맞췄다. */
     fl:(typeof floats!=='undefined'?floats:[]).map(f=>({v:String(f.text==null?'':f.text),
        x:+f.x.toFixed(1), y:+f.y.toFixed(1), sc:+(f.scale||1)}))};
   const add=(s,o)=>{ if(!o||!o.vis) return;
     rec.a[s]={x:+o.x.toFixed(3), y:+o.y.toFixed(3)}; };
   for(const id of FIELDER_IDS) add(id, SC.fielders[id]);
   add('batter', SC.batter);
   SC.runners.forEach((r,i)=>add('r'+i,r));
   SC.tempRunners.forEach((r,i)=>add('t'+i,r));
   window.__F.push(rec); requestAnimationFrame(grab); };
 requestAnimationFrame(grab);
 // 계속 무장한다 — 소비되면 곧바로 다음 것을 건다
 let n=0;
 window.__arm=setInterval(()=>{ try{
   if(!MASTER.armed){ const id=window.__cases[n++%window.__cases.length];
     MASTER.armed={id, label:id, kind:(id==='bunt'?'tactic':'ab')}; }
 }catch(e){} }, 400);
 window.__click=setInterval(()=>{const p=document.getElementById('tactic-panel');
   if(!p||p.classList.contains('hidden'))return;
   const b=p.querySelector('.tactic-btn.ptc')||p.querySelector('.tactic-btn[data-v]'); if(b)b.click();},700);
}"""

def is_runner_slot(s):
    """주자 슬롯인가.

    ⚠ v215: 주자는 r0·r1·r2 / t0·t1… / batter 뿐인데, 첫 글자만 보면 야수 id 중
      **rf**(우익수)가 함께 걸린다. play_feel(v214)·motion_contract(v213)이 이미
      고친 결함이 이 파일에만 남아 있었다 — 우익수가 커버한 베이스의 공이
      '아무도 없는 베이스' 로 잡혀 납품 QA 를 막을 수 있었다.
      같은 술어를 파일마다 복사하면 이렇게 어긋난다(QA 규칙 13)."""
    return s == "batter" or (len(s) > 1 and s[0] in "rt" and s[1].isdigit())


def main() -> int:
    srv = serve(str(ROOT), PORT)
    try:
        with sync_playwright() as pw:
            br = (pw.chromium.launch(executable_path=CHROME) if CHROME and Path(CHROME).is_file()
                  else pw.chromium.launch())
            ctx = br.new_context(viewport={"width":360,"height":800}, device_scale_factor=3)
            pg = ctx.new_page()
            jserr=[]; pg.on("pageerror", lambda e: jserr.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load")
            pg.wait_for_timeout(2400)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
            if not enter_game(pg):
                print("FAIL: could not reach the game screen"); return 1
            pg.evaluate("()=>{G.autoTactic=true;G.player.stadium='pro';applyStadiumConfig('pro');refitField();}")
            pg.wait_for_timeout(1200)
            pg.evaluate(SAMPLER, CASES)
            if NEG.on:
                NEG.expects("판정 텍스트가 겹쳐" if NEG.is_("1") else "실책 종류 미발생")
                pg.evaluate(NEG_JS, NEG.m)
            # v227 [감사] 조기 종료(위 ERR_MIN_TOTAL 주석). 'error' 를 돌리지 않으면 판정할 분포가 없으니
            #   상한까지 그대로 돈다.
            t_cap = time.monotonic(); deadline = t_cap + SECONDS; early = False
            if "error" in CASES:
                while True:
                    left = deadline - time.monotonic()
                    if left <= 0: break
                    pg.wait_for_timeout(int(min(POLL_MS / 1000.0, left) * 1000))
                    st = pg.evaluate(ERR_STATE)
                    if (st["n"] >= ERR_MIN_TOTAL
                            and all(st["k"].get(k, 0) >= 1 for k in ERR_KINDS)):
                        _tail = max(0.0, min(ERR_TAIL_MS / 1000.0, deadline - time.monotonic()))
                        pg.wait_for_timeout(int(_tail * 1000))
                        early = True; break
            else:
                pg.wait_for_timeout(int(SECONDS*1000))
            cap_s = time.monotonic() - t_cap
            geo = pg.evaluate("""()=>({ux:FIELD_UX,uy:FIELD_UY,
                b1:{x:BASEPT[1].x,y:BASEPT[1].y}, b2:{x:BASEPT[2].x,y:BASEPT[2].y},
                b3:{x:BASEPT[3].x,y:BASEPT[3].y}, home:{x:BASEPT.home.x,y:BASEPT.home.y},
                fhc:{x:FHOME.catcher.x,y:FHOME.catcher.y}})""")
            F = pg.evaluate("()=>{window.__on=false;clearInterval(window.__click);clearInterval(window.__arm);return window.__F;}")
            errs = pg.evaluate("()=>window.__err"); ev = pg.evaluate("()=>window.__ev|0")
            ctx.close(); br.close()
    finally:
        srv.shutdown()

    ux,uy = geo["ux"], geo["uy"]
    m = lambda dx,dy: math.hypot(dx/ux, dy/uy)
    fail = 0
    npass = 0; nskip = 0  # v227 [감사]: 표본 0 인 검사는 SKIP 으로 따로 센다 — 통과로 세지 않는다
    neg_failed = []       # 음성 대조 판정용 — FAIL 로 찍힌 검사 이름
    print(f"\n시나리오 {CASES} — {len(F)} 프레임 / 캡처 {cap_s:.0f}초 (상한 {SECONDS:.0f}초"
          f"{' · 실책 표본이 차서 조기 종료' if early else ''})")
    if jserr:
        fail += 1
        neg_failed.append("자바스크립트 예외")
        print("  FAIL 자바스크립트 예외:", "; ".join(sorted(set(jserr))[:4]))
    else:
        npass += 1
        print("  PASS 자바스크립트 예외 없음")

    kinds = defaultdict(int)
    for e in errs: kinds[e["k"]] += 1
    print(f"  실책 연출 {len(errs)}회 — 종류별 {dict(kinds)}")
    if 'error' in CASES:
        missing = set(ERR_KINDS) - set(kinds)
        if len(errs) >= ERR_MIN_TOTAL and missing:
            fail += 1; neg_failed.append(f"실책 종류 미발생 {sorted(missing)}")
            print(f"  FAIL 실책 종류 미발생: {sorted(missing)}")
        elif len(errs) < ERR_MIN_TOTAL:
            nskip += 1
            print(f"  SKIP 실책 표본 부족({len(errs)}건) — 종류 분포를 판정하지 않음")
        else:
            npass += 1
            print("  PASS 실책 3종이 모두 재생됨")

    # 겹친 판정 텍스트
    # ⚠ v227 [감사] 두 가지를 고쳤다.
    #   ⓐ 판정식이 v215 이전 것(x 만 · 통로 30 고정)이었다. 제품 floatText(06-render.js)와 play_feel F17 은
    #      v215 부터 x·y **둘 다**, 글자 수·크기에 비례한 통로로 본다 — 같은 식으로 맞춘다.
    #   ⓑ 2개 이상 떠 있던 프레임이 0 이면 판정한 것이 없는데 PASS 를 찍었다(게이트 5/5 회가 그랬다).
    #      표본 0 은 SKIP 이다. 자연 플레이의 겹침은 play_feel F17 이 같은 식으로 본다.
    #   지우지 않는 이유: 대조 1(같은 y · x+2 에 한 줄 더)의 표적이 이 검사다. 그 쌍은 새 식에서도 겹친다.
    FLOAT_LANE_U = 30.0; FLOAT_LANE_V = 40.0     # 제품의 FLOAT_LANE_U · FLOAT_LANE_V 와 같은 값
    def _lane_u(o): return FLOAT_LANE_U * max(1.0, len(str(o.get("v") or ""))/3.0) * (o.get("sc") or 1.0)
    def _lane_v(o): return FLOAT_LANE_V * (o.get("sc") or 1.0)
    def _overlap(p, q):
        return (abs(p["x"]-q["x"]) < max(_lane_u(p), _lane_u(q))
                and abs(p.get("y", 0)-q.get("y", 0)) < max(_lane_v(p), _lane_v(q)))
    ov = 0; op = 0
    for f in F:
        fl = f.get("fl") or []
        if len(fl) >= 2:
            op += 1
            if any(_overlap(fl[i], fl[j])
                   for i in range(len(fl)) for j in range(i+1,len(fl))): ov += 1
    print(f"  판정 텍스트 겹침 {ov}프레임 (2개 이상 떠 있던 프레임 {op}, 겹침 제거 발동 {ev}회)")
    if ov:
        fail += 1; neg_failed.append("판정 텍스트가 겹쳐 표시됨")
        print("  FAIL 판정 텍스트가 겹쳐 표시됨")
    elif op == 0:
        nskip += 1
        print("  SKIP 판정 텍스트가 2개 이상 함께 뜬 프레임이 없음 — 판정 표본 없음(자연 플레이는 play_feel F17)")
    else:
        npass += 1
        print("  PASS 판정 텍스트 겹침 없음")

    # 포수 활공
    # v227 [감사] 게이트 5/5 회 에피소드 0 이었다(강제 실책·악송구 경로에서 포수는 거의 움직이지 않는다).
    #   같은 1.4 초 상한은 catcher_probe(강제 번트)와 play_feel F18 이 표본을 갖고 본다.
    #   런타임 비용이 0 이라 남기되, 표본 0 은 SKIP 으로 세고 통과로 세지 않는다.
    gl0=None; gm=0.0; worst=(0,0.0)
    eps=0.01; episodes=0
    for a,b in zip(F,F[1:]):
        A,B = a["a"].get("catcher"), b["a"].get("catcher")
        if not A or not B: gl0=None; continue
        d = m(B["x"]-A["x"], B["y"]-A["y"])
        if d>eps:
            if gl0 is None: gl0=a["t"]; gm=0.0; episodes+=1
            gm+=d
        elif gl0 is not None:
            dur=a["t"]-gl0
            if dur>worst[0]: worst=(dur, round(gm,1))
            gl0=None
    print(f"  포수 이동 에피소드 {episodes}회 — 최장 {worst[0]}ms / {worst[1]}m")
    if worst[0] > 1400:
        fail += 1; neg_failed.append("포수 활공 상한 초과")
        print("  FAIL 포수가 정지 자세로 1.4초 넘게 미끄러짐")
    elif episodes == 0:
        nskip += 1; print("  SKIP 포수가 한 번도 움직이지 않음 — 판정 표본 없음")
    else:
        npass += 1; print("  PASS 포수 활공이 상한 안")

    # 빈 베이스에 떨어진 공
    # ⚠ v213: play_feel 의 F20 과 **같은 계약**으로 맞춘다. F20 은 v211·v212 에서
    #   세 번 고쳐졌는데 여기만 옛 판정을 그대로 쓰고 있었다.
    #     ⓐ 홈 제외 — PLATE 와 BASEPT.home 이 같은 점이라 '투구가 홈에 멈춰 있는 것' 이
    #        매번 잡힌다(포수 정위치는 홈에서 5.3 m 뒤다). 포수 유무는 F19 가 본다.
    #     ⓑ 문턱 4.0 → 4.5 — 4.0 은 게임 자체의 기하 안쪽이다(코너 야수 정위치 3.4 m,
    #        v212 실측 오탐 4.1 m). 사용자가 지적한 것은 2루 — 2루수·유격수가 각각
    #        7.8 m 떨어져 **아무도 없는** 경우다.
    #     ⓒ 실책 구간 제외 — 실책이란 곧 '공이 베이스에 갔는데 아무도 처리하지 못했다'
    #        는 뜻이다. 이 프로브는 실책을 **강제로** 돌리는 곳이라, 이 제외가 없으면
    #        자기가 만든 상황을 자기가 실패로 찍는다.
    BASES={"1":geo["b1"],"2":geo["b2"],"3":geo["b3"]}
    COVER_NEAR_M=4.5; ERR_GUARD_MS=5000; BALL_ON_BASE_M=4.0   # v215: F20 과 같은 값
    # ⚠ v213: 실책 구간을 animateError **호출**로만 잡으면 악송구(animateWildThrow)가
    #   빠진다 — 그 경로는 animateError 를 거치지 않는다. 화면에 뜨는 판정 텍스트까지
    #   근거로 삼는다(play_feel 의 ERR_WORDS 와 같은 계약).
    #   실측: base 2 / ss 8.2 m 위반의 ctx 가 정확히 ["실책!"] 이었다.
    #  ⚠ v215: "악송구" 가 빠져 있었다 — '약송구'(weak) 와 다른 낱말이라 부분일치가 안 된다.
    #    animateWildThrow 는 v215 부터 '악송구' 텍스트를 띄우므로 여기서 인식해야
    #    그 구간이 실책 구간으로 제외된다(이 검사의 본래 취지).
    #    채우기 박자의 C등급 낱말(놓침·더듬음 등)은 **일부러 넣지 않는다** —
    #    그것들은 '공이 베이스에 방치됐다' 는 상황이 아니다. 넣으면 검출기가 더 눈이 먼다.
    ERR_WORDS = ("실책", "약송구", "악송구", "살아나갔다", "놓쳤다")
    _err_ts=[e["t"] for e in errs]
    for _f in F:
        for _x in (_f.get("fl") or []):
            if any(w in (_x.get("v") or "") for w in ERR_WORDS):
                _err_ts.append(_f["t"]); break
    def _in_error(t): return any(abs(t-e)<ERR_GUARD_MS for e in _err_ts)
    empty=[]; samples=0; streak=0; skipped_err=0; nearest_all=[]
    for a,b in zip(F,F[1:]):
        bb=b.get("ball"); pa=a.get("ball")
        if not bb or not pa or m(bb["x"]-pa["x"], bb["y"]-pa["y"])>0.05: streak=0; continue
        on=None
        for nm,bp in BASES.items():
            # ⚠ v215: F20 은 v213 에서 이 반경을 **4.0** 으로 옮겼다(#40 이 베이스 커버를
            #   홈→2루 축으로 3.9 m 비켜 세웠고, 공은 잡은 사람 손에 있으므로 받아 든 공이
            #   베이스에서 2.4~3.9 m 에 선다). 이 파일만 2.2 로 남아 있어, 정작 판정해야 할
            #   구간을 통째로 버리고 있었다 — "F20 과 같은 계약" 이라고 적어 놓고도 그랬다.
            if m(bb["x"]-bp["x"], bb["y"]-bp["y"])<BALL_ON_BASE_M: on=nm; break
        if on is None: streak=0; continue
        if _in_error(b["t"]): streak=0; skipped_err+=1; continue
        samples+=1
        cand=[(m(A["x"]-bb["x"], A["y"]-bb["y"]), s) for s,A in b["a"].items()
              if not is_runner_slot(s)]
        bd,who = min(cand, default=(99,"?"))
        nearest_all.append(bd)
        if bd>=COVER_NEAR_M:
            streak+=1
            if streak==3:
                # v213: 어느 연출인지 바로 지목할 수 있게 직전 4초의 판정 텍스트와
                #   그 순간 야수 배치를 함께 적는다(F21 이 ctx 로 배운 것).
                _ctx=[]
                for _f in F:
                    if 0 <= b["t"]-_f["t"] <= 4000:
                        for _x in (_f.get("fl") or []):
                            if _x["v"] not in _ctx: _ctx.append(_x["v"])
                _pos={s:round(m(A["x"]-bb["x"], A["y"]-bb["y"]),1)
                      for s,A in b["a"].items() if not is_runner_slot(s)}
                empty.append({"t":b["t"],"base":on,"m":round(bd,1),"nearest":who,
                              "ctx":_ctx[-4:], "dist":_pos})
        else: streak=0
    _far = round(max(nearest_all), 1) if nearest_all else -1
    print(f"  베이스 위 정지 공 {samples}프레임(실책 구간 {skipped_err}프레임 제외) — "
          f"받을 야수 없음 {len(empty)}건 / 최원거리 {_far} m (문턱 {COVER_NEAR_M})")
    for e in empty[:4]: print("     ", json.dumps(e, ensure_ascii=False))
    if empty:
        fail += 1; neg_failed.append("빈 베이스에 공이 떨어짐")
        print("  FAIL 빈 베이스에 공이 떨어짐")
    elif samples < 30:
        # ⚠ v213: 이 프로브는 실책을 **강제로** 돌린다. 그래서 프레임 대부분이
        #   실책 구간(위반이 성립하지 않는 구간)이 되어 판정할 표본이 거의 남지 않는다.
        #   표본 0~29 로 PASS 를 찍으면 눈이 먼 채 통과하는 것이다(규칙 3).
        #   자연 플레이의 표본은 play_feel F20 이 판마다 500~1200건으로 확보한다.
        #   v227 [감사]: 게이트 5/5 회 표본 0 이었다. 런타임 비용이 0 이고 verify_v213/v214 가 이 판정의
        #   계약 문자열을 고정하므로 남긴다 — SKIP 으로 세고 통과로 세지 않는다.
        nskip += 1
        print(f"  SKIP 판정 표본 부족({samples}프레임) — 강제 실책 시나리오에서는 "
              f"대부분이 실책 구간이다. 자연 플레이는 play_feel F20 이 본다")
    else:
        npass += 1; print("  PASS 베이스 송구에 항상 받을 야수가 있었음")
    # v227 [감사]: SKIP 을 PASS 와 따로 적는다 — 판정하지 않은 검사는 통과가 아니다.
    print(f"\n시나리오 결과: {'FAIL' if fail else 'PASS'} ({npass} PASS / {fail} 실패 / "
          f"{nskip} SKIP(표본 없음) · 캡처 {cap_s:.0f}초)")
    if NEG.on:
        return NEG.verdict(neg_failed)
    return 1 if fail else 0

sys.exit(main())
