#!/usr/bin/env python3
"""play_feel.py — **플레이어가 부자연스럽다고 느끼는 상태**를 직접 검출한다.

수치 범위 검사(motion_contract.py)만으로는 잡히지 않는 결함이 있다. 실제 제보 예시:

  · 타자가 아웃되면 갑자기 크기가 변한다
  · 볼넷으로 걸어 나가는데 다리 모션 없이 미끄러진다
  · 공은 이미 잡혀 플라이 아웃인데 주자가 한참 더 라인을 달린다

셋 다 "속도는 범위 안"이지만 **화면이 말하는 것과 경기 상태가 어긋나 있다.**
이 검증기는 그 어긋남을 불변식으로 적어 두고 실제 경기에서 위반을 찾는다.

── 불변식 ──────────────────────────────────────────────────────────────
 F1 같은 선수의 **표시 배율**은 한 프레임에 갑자기 변하지 않는다.
 F2 **움직이면 이동 모션**이 재생된다(달리기/슬라이딩). 서 있는 자세로 미끄러지지 않는다.
 F3 **이동 모션이 재생되면 실제로 움직인다.** 제자리에서 다리만 젓지 않는다.
 F4 플레이 결과(아웃/득점)가 선언된 뒤에는 **주자가 계속 달리지 않는다.**
 F5 선수는 **순간이동하지 않는다**(사람이 낼 수 없는 한 프레임 이동량).
 F6 **한 선수가 같은 팀 안에서 동시에 두 곳**에 있지 않는다(출루 중인데 타석에 서 있음).
 F7 스프라이트는 **화면 밖으로 잘리지 않는다**.
 F8 자동 진행 중 **카메라는 기본 시점으로 돌아온다**(투구가 비정상 배율에서 시작하지 않는다).
 F17 **판정 텍스트는 한 자리에 하나다.** 두 개가 겹쳐 올라가지 않는다.
 F18 포수는 **정지 자세로 오래 미끄러지지 않는다**(달리기 원화가 없다 — 짧게 끝나야 한다).
 F19 **포수가 홈에 있어야** 다음 투구가 시작된다.
 F20 베이스로 간 송구에는 **받을 야수가 있다**(빈 베이스에 공이 떨어지지 않는다).
 F21 엔진이 **세이프로 판정한 주자**보다 송구가 먼저 베이스에 닿지 않는다.
 F22 **공은 스스로 야수에게 오지 않는다** — 던진 사람이 있거나, 주우러 간 사람이 있어야 한다.
 F23 타석에서 대기하는 타자는 **정지 화상이 아니다**(약한 아이들링).
 (시트 등록 오차는 원화를 직접 재는 verify/sprite_registration.py 가 본다 — 런타임 값으로는
  자세 변화와 구분할 수 없다.)

네트워크를 쓰지 않는다. 설치된 Playwright 와 크로미움만 사용한다.
"""
from __future__ import annotations

# v201: Windows 콘솔은 cp949 라 ✅ 같은 문자에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다.
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

import json, math, os, shutil, sys
from collections import defaultdict
from statistics import median
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "verify"))
from _game_harness import serve, enter_game  # noqa: E402
from _negctrl import Control  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

# ══ 음성 대조 (QA 규칙 11) ═══════════════════════════════════════════════
#  F22 는 v215 감사에서 **산술적으로 성립 불가능한 위반 조건**을 갖고 있었다(holder 를
#  BALL_HAND_M=3.0 안에서 고르는데 위반에는 came > 5.0 을 요구했다) — 즉 영원히 통과했다.
#  그래서 이 파일의 검출기들은 하나씩 '고치기 전 코드에서 우는지' 를 확인해 둔다.
#  아래 모드는 전부 **결함 재현**이다(런타임 변조가 렌더 루프에 되돌려지지 않는 것을 확인했다).
#  ⚠ 아직 대조가 붙지 않은 F 항목이 있다 — verify/_retired/README.md 에 목록을 적어 둔다.
NEG = Control("FEEL", {
    "1": "집어 들 수 없는 거리의 '이음새' 공 이동을 주입 — holdBall/throwFrom 이 먼 거리에서 "
         "이음새를 돌 때의 그림 그대로 (F22)",
    "2": "floatText 의 '같은 통로 걷어내기' 를 걷어내고 같은 자리에 한 줄 더 띄운다 — "
         "판정 텍스트가 겹쳐 올라가던 상태 그대로 (F17)",
    "3": "타석 대기 중 타자의 셀을 한 장으로 굳힌다 — batter.ready 가 셀 한 장짜리 루프였던 "
         "v213 이전 그대로 (F23)",
    "4": "투구 전 포수 복귀 보증(awaitCatcherHome)을 걷어내고 포수를 정위치 밖에 세운다 — "
         "'포수가 없는데도 다음 투구가 진행됨'(v211 영상검토 ⑩) 그대로 (F19)",
    "5": "득점 주자가 홈을 밟은 뒤 사라지지 않고 1루 쪽으로 7 m 걸어 나간 뒤 사라진다 — v210 지시 이전 그대로 (F15, v227 에 붙임)",
    "6": "1루 아웃 뒤에도 마무리 송구를 언제나 포수에게 보낸다 — v210 지시('포수에게 송구할 필요도 없음') "
         "이전 그대로 (F14, v234 에 붙임)",
    "7": "보이는 공을 멈춰 세웠다가 한 프레임에 8 m 옆으로 대입한다 — 숨김 프레임 없는 좌표 대입 그대로 "
         "(F12, v234 연속 비행 면제를 넣으며 붙임)",
    "8": "채우기 박자의 금지 구역(fillKeepFor)을 걷어내고 3루타 · 홈런을 번갈아 강제하며(누가 빈 3루타) 중계맨의 박자를 '높은 송구'로 — 그 공이 3루 커버에게 가서 "
         "공이 타자주자보다 먼저 3루 옆에 놓이던 v235 그대로 (F21, v237 에 붙임)",
})
NEG_JS = r"""(mode)=>{
  if(mode==='2'){
    /* v211 이전의 floatText — 같은 통로를 걷어내지 않는다. 겹침이 판마다 반드시 생기도록
       같은 통로(FLOAT_LANE_U 안)에 한 줄 더 띄운다. */
    window.floatText=function(x, y, text, color){
      const push=(xx,tt)=>floats.push({x:xx, y:y, text:tt, color:color,
        t0:performance.now(), dur:Math.max(500, 800/gameSpeed), _lift:computePlateLift(xx,y)});
      push(x, text); push(x+2, String(text)+'·');
    };
    return;
  }
  if(mode==='3'){
    /* 타석 대기 자세를 **처음 고른 셀로 굳힌다** — 아이들링이 없던 시절 그대로.
       (렌더러가 매 프레임 이 함수로 셀을 고르므로 되돌려지지 않는다.) */
    const orig=window.actorPackPose; let frozen=null;
    window.actorPackPose=function(a, role, now){
      const p=orig.apply(this, arguments);
      if(a && a===SC.batter && a._atBat && !a._walkUp && !a.run){
        if(!frozen && p) frozen=p;
        if(frozen) return frozen;
      }
      return p; };
    return;
  }
  if(mode==='4'){
    /* ⓐ v211 이 넣은 '포수가 홈에 없으면 던지지 않는다' 보증을 없앤다(그때의 코드다).
       ⓑ 그리고 포수를 정위치에서 4 m 밖에 세워 둔다 — 제품이 타석 경계에서 하는 것과 같은
          좌표 대입이다. ⓐ 만으로는 포수가 우연히 정위치에 있는 판이 생겨 대조가 죽는다. */
    window.awaitCatcherHome=async function(){};
    setInterval(()=>{ try{
      const c=SC.fielders&&SC.fielders.catcher; if(!c||gameSkipped||inningSkip) return;
      c.x=FHOME.catcher.x + 4*FIELD_UX; c.y=FHOME.catcher.y;
    }catch(e){} }, 120);
    return;
  }
  if(mode==='5'){
    /* v227: F15 의 대조 — 득점 주자가 홈을 밟은 뒤 곧바로 사라지지 않고 1루 쪽으로 7 m 걸어 나간 뒤에야 사라진다(v210 지시 이전 그림). */
    const SH=window.scoreAtHome;
    window.scoreAtHome=async function(actor){
      try{ if(actor && !gameSkipped && !inningSkip){ const b1=BASEPT[1]; const dx=b1.x-actor.x, dy=b1.y-actor.y; const m=metresBetween(actor.x, actor.y, b1.x, b1.y)||1;
        await runActor(actor, actor.x+dx*7/m, actor.y+dy*7/m, {minMs:500}); } }catch(e){}
      return SH.apply(this, arguments);
    };
    return;
  }
  if(mode==='6'){
    /* v234: F14 의 대조 — 귀구 목적지를 언제나 포수로 둔다(v204~v209 의 '항상 포수까지' 그림).
       returnBallToPitcher 가 매번 ballHomeTargetId() 를 전역 이름으로 부르므로 되돌려지지 않는다. */
    window.ballHomeTargetId=function(){ return 'catcher'; };
    return;
  }
  if(mode==='7'){
    /* v234: F12 의 대조 — 보이는 공을 4프레임 멈춰 세운 뒤 **한 프레임에 8 m** 옆으로 대입하고 4프레임 그 자리에 둔다.
       직전이 멈춤이라 연속 비행 면제에 걸리지 않아야 한다. 6초마다, 공이 보일 때만. */
    const frame=()=>new Promise(r=>requestAnimationFrame(r));
    setInterval(async ()=>{
      if(window.__neg7busy) return;
      try{
        if(gameSkipped||inningSkip||!SC.ball.vis) return;
        window.__neg7busy=1;
        try{ stopTweens(SC.ball); }catch(e){}
        releaseBall();
        const x0=SC.ball.x, y0=SC.ball.y, x1=x0+8*FIELD_UX;
        for(let i=0;i<4;i++){ await frame(); SC.ball.x=x0; SC.ball.y=y0; SC.ball.vis=true; }
        for(let i=0;i<4;i++){ SC.ball.x=x1; SC.ball.y=y0; SC.ball.vis=true; await frame(); }
      }catch(e){} finally{ window.__neg7busy=0; }
    }, 6000);
    return;
  }
  if(mode==='8'){
    /* v237: F21 의 대조 — 채우기 박자의 금지 구역을 걷어낸다(fillKeepFor 가 아무것도 돌려주지 않는다 = v235 의 채우기 그대로).
       그러면 '높은 송구'가 다시 3루 커버(3루수)에게 가고, 접힌 공이 3루 0.8~1.9 m 에 떨어져 3루수가 베이스에서 주자를 기다린다.
       자연 경기의 3루타는 120초에 0~1번이고 그중 '높은 송구'는 일부라(강제 3루타 58판 중 8판), 그대로는 대조가 판마다 울지 않는다.
       ⓐ 매 타석 3루타를 강제하고(MASTER — 소비되면 다시 무장) ⓑ 중계맨(유격수 · 2루수 — 채우기의 첫 주인)이 공을 쥐고 있으면
       어느 박자든 '높은 송구'를, 그 뒤 주인은 제자리 박자(setFeetBeat)를 하게 한다 — 공이 3루 커버의 손에서 주자를 기다리게.
       (첫 판은 세 박자를 그냥 '높은 송구'로 바꿨는데, 3루수가 받은 공을 다시 넘겨 3루를 떠나는 판이 많아 120초에 1건이었다.)
       ⓒ 3루타와 홈런을 번갈아 강제한다 — 결함은 **누가 빈** 3루타에서만 난다. 앞 주자가 있으면 중계 목표가 홈이 되어 유격수가
       홈 쪽으로 서고, 3루수가 '홈에 3 m 더 가까운 동료' 가 아니게 된다(3루타만 이어 강제한 두 판 모두 첫 3루타에서만 1건씩 울었다).
       박자 함수는 fillUntilRunners 가 부를 때마다 전역 이름으로 다시 읽으므로 되돌려지지 않는다. */
    window.fillKeepFor=function(){ return null; };
    const _ot=window.overThrowBeat, _sf=window.setFeetBeat;
    const _first=function(f){ return (f && (f.id==='ss' || f.id==='2b')) ? _ot(f) : _sf(f); };
    window.fumbleBeat=_first; window.shortHopBeat=_first; window.juggleBeat=_first; window.overThrowBeat=_first;
    let _nx='triple';
    setInterval(()=>{ try{ if(!MASTER.armed){
      MASTER.armed = (_nx==='triple') ? {id:'triple', label:'3루타', kind:'ab'} : {id:'hr', label:'홈런', kind:'ab'};
      _nx = (_nx==='triple') ? 'hr' : 'triple'; } }catch(e){} }, 300);
    return;
  }}"""

CHROME = (os.environ.get("CHROME_BIN") or shutil.which("chromium")
          or shutil.which("google-chrome") or (__import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8940
SECONDS = float(sys.argv[2]) if len(sys.argv) > 2 else 120
OUT = ROOT / "verify" / "character-camera-results" / "play-feel.json"

# ── 임계값 ────────────────────────────────────────────────────────────
SCALE_JUMP = 0.06      # 그려지는 크기가 한 프레임에 6% 넘게 변하면 '크기가 갑자기 변한다'
MOVE_EPS_M = 0.12      # 한 프레임에 이만큼 넘게 움직이면 '이동 중'
# v201: F2 를 '한 프레임 이동량'이 아니라 **속도**로 판정한다.
#   구판은 0.12 m/프레임(≈화면 7.2 m/s) 이상만 잡았다. 사용자가 지적한 것은
#   "볼넷 출루 시 **느릿하게** 모션 없이 미끄러진다"였고, 그 구간은 문턱 아래라
#   검출되지 않았다(v201 실측: batter.ready 자세로 화면 7.1 m/s — 문턱 바로 아래).
#   기준: 서 있는 자세로 허용되는 최대 속도. 걸음 원화가 없어 타석 입장·잔여 보정은
#   선 자세로 그릴 수밖에 없다(known_asset_gaps). 그 상한을 숫자로 박아 감시한다.
STAND_MAX_MPS = 1.8    # 화면 m/s. 제품의 MOVING_EPS_M(0.022 m/프레임 ≈ 1.32 m/s) 보다 높다
TELEPORT_M = 1.6       # 한 프레임에 이만큼 넘게 움직이면 사람이 아니다(순간이동)
RUN_IDLE_M = 0.02      # 달리기 모션 중 이만큼도 못 가면 '제자리 달리기'
AFTER_OUT_MS = 900     # 결과 선언 뒤 이만큼 지나서도 주자가 달리면 위반
MIN_STREAK = 3         # 연속 프레임 수(단발 오탐 제거)
# v201: 제품 상한을 **화면 속도**로 다시 정의했다(CATCHER_MAX_SCREEN_MPS=3.0).
#   이전 4.4 는 '실제 속도 4.0 + 여유'라고 적었지만, travelMs 가 PLAY_TIME_SCALE 로
#   압축하므로 실제 화면 상한은 10.5 m/s 였다 — 검증기가 느슨했던 구간이다.
CATCHER_MAX_MPS = 3.3   # 화면 m/s. 제품 상한 3.0 + 트윈 가감속 여유 10%
# v203: 사용자가 직접 지적한 세 가지(주로 밖 주루 / 밀려나야 할 주자가 멈춤 /
#   일시적으로 선수가 커짐)를 불변식으로 적는다.
PATH_OFF_M = 4.0       # 주루 중 주로(베이스↔베이스 선)에서 이만큼 벗어나면 주로 밖이다
PATH_STREAK = 12       # 약 200 ms. 스캐터·오버런 같은 짧은 이퀈은 걸러낸다
BUMP_RATIO = 1.06
BODY_H_RATIO = 1.15   # 같은 선수의 직립 계열 간 '그려진 높이' 허용 편차(15%)
# 높이로 배율을 판정할 수 있는 것은 **정지 직립** 자세뿐이다.
#   · field(웅크림)·slide(누움)·pitch·swing·dive 는 몸이 접혀 원화 높이가 원래 다르다.
#   · run 도 못 쓴다 — 달리기 사이클이 다리를 폈다 모으며 높이를 ±23% 흔든다
#     (실측: runner.run 낱장 편차 ±28 px / 120 px). 계열 중앙값도 표본에 따라 18~27% 움직인다.
#   같은 사람이 **가만히 서 있는데** 클립에 따라 크기가 다르면 그건 배율이 틀린 것이다.
#   실제로 v209 의 진짜 결함(batter.anchor 112.1 vs runner.anchor 84.4 = 1.33배)이 여기서 잡혔다.
UPRIGHT_POSES = {"anchor"}
BUMP_WINDOW_MS = 1500  # 그 왕복이 이 안에 끝나면 사람 눈에 '부풀었다가 줄었다'로 보인다
# v204: 공은 **송구로만** 움직인다. 보이는 채로 한 프레임에 이만큼 건너뛰면
#   던진 것이 아니라 좌표를 대입한 것이다(실측: 우익수 옆 → 마운드로 순간이동 ≈ 30 m).
#   ⚠ 투구는 연출 압축(PLAY_TIME_SCALE) 때문에 화면에서 **정상적으로** 매우 빠르다 —
#     마운드~홈 18.3 m 를 154 ms 에 지나가 한 프레임 약 2 m(화면 119 m/s)다.
#     문턱을 그 아래로 내리면 **모든 투구가 순간이동으로 잡힌다**(v204 실측).
BALL_JUMP_M = 6.0      # (구) 한 프레임 거리 기준 — v209 에서 속도 기준으로 대체
BALL_MAX_SCREEN_MPS = 360.0   # 화면 360 m/s. 투구(≈151)·최고 송구(140)의 2.4배라 오탐이 없다
# 타구 플레이는 공이 포수에게 돌아오며 끝난다(사용자 규칙).
BALL_HOME_M  = 3.0     # 포수와 이만큼 안이면 '포수가 쥐었다'
BALL_HOME_MS = 4000    # 타구 결과가 나온 뒤 이 안에 돌아와야 한다
ADVANCE_M = 8.0        # 타자가 1루 쪽으로 이만큼 줄였으면 '실제로 출루 중'이다
RUN_IDLE_STREAK = 14   # 달리기 모션이 '지속적으로' 제자리인 프레임 수(약 230 ms).
                       #   멈춘 직후의 관성 구간(MOVING_HOLD_MS)은 의도된 것이라 제외한다.

SAMPLER = r"""
()=>{
 window.__F=[]; window.__on=true; window.__marks=[];
 window.__characterDiag=true;
 const of=window.floatText;
 window.__floatEvict=0;
 window.floatText=function(x,y,t,c){
   /* v211: 제품이 같은 통로의 기존 판정 텍스트를 걷어내는지 **호출 전후 개수**로 센다.
      F17 은 겹침이 0 일 때 표본도 0 이라 SKIP 이 된다 — 그것만으로는 '고쳐졌다' 와
      '검출기가 눈이 멀었다' 를 구분할 수 없다. 이 카운터가 그 구분을 만든다. */
   const before=(typeof floats!=='undefined')?floats.length:0;
   const r=of.apply(this,arguments);
   const after=(typeof floats!=='undefined')?floats.length:0;
   if(after <= before) window.__floatEvict++;      // 새로 넣었는데 늘지 않았다 = 걷어냈다
   window.__marks.push({t:Math.round(performance.now()),v:String(t),k:'float'});
   return r; };
 /* v210: 중계 로그도 담는다. marks 가 floatText 만 기록해서 "내야 땅볼로 처리!" 같은
    **중계 문구로만 알 수 있는 상황**을 검출기가 전혀 볼 수 없었다(F14 가 표본 0 이었던 원인). */
 const oc=window.addComm;
 if(oc) window.addComm=function(t,c){ window.__marks.push({t:Math.round(performance.now()),v:String(t),k:'comm'}); return oc.apply(this,arguments); };
 const grab=()=>{ if(!window.__on) return;
   const R=window.__characterRects||[];
   const byslot={}; for(const r of R) byslot[r.slot]=r;
   const rec={t:Math.round(performance.now()), a:{},
     ball:(SC.ball&&SC.ball.vis)?{x:+SC.ball.x.toFixed(2), y:+SC.ball.y.toFixed(2),
                                  s:SC.ball._seam?1:0}:null,
     zoom:(document.getElementById('zoom-lv')||{}).textContent,
     score:((document.getElementById('hud-r1')||{}).textContent||'')+'-'+
           ((document.getElementById('hud-r2')||{}).textContent||''),
     camIdle:(Math.abs(camZoom-idleZoom())<0.01 && Math.abs(userPanX)<0.5 && Math.abs(userPanY)<0.5),
     idleUi:Math.round(idleZoom()*100)+'%',   /* v216: 아이들 라벨은 제품이 정한다(PC 140% / 폰 150%) */
     pitching:!!(SC.fielders.pitcher&&SC.fielders.pitcher.act&&SC.fielders.pitcher.act.kind==='pitch'),
     cvW, cover:_coverFieldH};
   const add=(slot,o)=>{ if(!o||!o.vis) return; const r=byslot[slot];
     rec.a[slot]={x:+o.x.toFixed(3), y:+o.y.toFixed(3), run:o.run?1:0, name:o.name||'',
                  ab:o._atBat?1:0, wu:o._walkUp?1:0, lead:o._lead?1:0,
                  side:(o._role==='fielder'||o.id)?'def':'atk',
                  clip:r?r.clip:null, frame:r?r.frame:null, sc:r?r.scale:null, fh:r?r.fh:null,
                  ix:r?r.ix:null,
                  L:r?Math.round(r.L):null, T:r?Math.round(r.T):null, R:r?Math.round(r.R):null, B:r?Math.round(r.B):null}; };
   /* v211: 화면에 **동시에 떠 있는 판정 텍스트**를 프레임마다 담는다(F17).
      ⚠ floats 는 classic script 의 top-level let 이라 window 의 프로퍼티가 아니다.
        window.floats 로 읽으면 언제나 빈 배열이 나와 검출기가 조용히 눈이 먼다(v211 실측). */
   /* v215: 크기(scale)도 싣는다 — 실책 텍스트는 등급별로 0.62~0.84 배라
      통로 폭이 다르다. 없으면 검출기가 3글자·1.0배를 전제로 재게 된다. */
   rec.fl = (typeof floats!=='undefined' ? floats : []).map(f=>({v:f.text, x:+f.x.toFixed(1), y:+f.y.toFixed(1), sc:+(f.scale||1)}));
   for(const id of FIELDER_IDS) add(id, SC.fielders[id]);
   add('batter', SC.batter);
   SC.runners.forEach((r,i)=>add('r'+i, r));
   SC.tempRunners.forEach((r,i)=>add('t'+i, r));
   window.__F.push(rec); requestAnimationFrame(grab); };
 requestAnimationFrame(grab);
 window.__click=setInterval(()=>{const p=document.getElementById('tactic-panel');
   if(!p||p.classList.contains('hidden'))return;
   const b=p.querySelector('.tactic-btn.ptc')||p.querySelector('.tactic-btn[data-v]'); if(b)b.click();},700);
}"""

def is_runner_slot(s):
    """주자 슬롯인가.

    ⚠ 주자는 r0·r1·r2(실제) / t0·t1…(임시) / batter 뿐이다. 첫 글자만 보면
      야수 id 중 **rf**(우익수)가 함께 걸린다 — v213 에서 motion_contract 가,
      v214 에서 play_feel 의 F4·F20·F21·F24 가 같은 결함을 갖고 있었다.
      한 곳으로 모아 두 방향(주자로 오인 / 야수 후보에서 누락) 모두 막는다."""
    return s == "batter" or (len(s) > 1 and s[0] in "rt" and s[1].isdigit())


LOCOMOTION = ("run", "slide", "sliding_catch")   # 이동을 표현하는 클립(다이빙 캐치 포함)

# 검출은 하되 **게임 모델 결정이 필요해** 아직 못 고치는 항목.
#   조용히 넘기지 않고 매번 건수를 찍어, 악화되면 바로 보이게 한다.
KNOWN = {
 "F6_same_player_twice":
   "덱이 타자 4장이라 4타석마다 같은 카드가 다시 타석에 선다. 앞 타석의 주자가 아직 루상이면 "
   "한 선수가 출루 중인데 동시에 타석에 서 있는 상태가 된다(야구에서 불가능). "
   "★ 2026-09-22 결정: **현행 유지**. 4장 덱이라는 게임의 추상화를 그대로 두고, "
   "이름표 순번 표식(②)으로 화면에서만 구분한다(v200). 라인업 9명 확장·대타 인스턴스 안은 채택하지 않았다. "
   "검출은 계속 유지한다 — 건수가 늘면 추상화가 더 눈에 띄게 됐다는 신호다.",
}
RESULT_WORDS = ("아웃", "삼진", "병살", "삼중살", "득점", "홈인")


def main() -> int:
    srv = serve(str(ROOT), PORT)
    errors: list[str] = []
    try:
        with sync_playwright() as pw:
            br = (pw.chromium.launch(executable_path=CHROME)
                  if Path(CHROME).is_file() else pw.chromium.launch())
            ctx = br.new_context(viewport={"width": 360, "height": 800}, device_scale_factor=3)
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load")
            pg.wait_for_timeout(2400)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
            if not enter_game(pg):
                print("FAIL: could not reach the game screen")
                return 1
            pg.evaluate("()=>{G.autoTactic=true;G.player.stadium='pro';applyStadiumConfig('pro');refitField();}")
            pg.wait_for_timeout(1200)
            #  ⚠ v215 음성 대조(QA 규칙 11): FEEL_NEGCTRL=lane 이면 쓰리피트 레인을 끄고
            #    타석 위치를 v214 값(PLATE.x−15, PLATE.y+4)으로 되돌린다 — 고치기 **전** 그림이다.
            #    이때 F25 가 반드시 실패해야 그 검사가 살아 있는 것이다.
            #  ⚠ v215 음성 대조(QA 규칙 11): FEEL_NEGCTRL=zoom 이면 camSettleIdle 을
            #    무력화한다 — 투구 전 기본 시점 복귀를 보장하는 유일한 관문이다.
            #    그러면 앞 연출의 배율이 남은 채 투구가 시작되고, F8 이 반드시 실패해야 한다.
            #    (함수 선언이라 전역 객체에 있다. const 였다면 덮이지 않는다 — LANE_M 사례 참조.)
            if os.environ.get("FEEL_NEGCTRL") == "zoom":
                #  camSettleIdle 만 막으면 부족하다 — camToIdle 이 7곳에서 따로 돌아
                #  투구 사이 간격에 어차피 기본 시점으로 돌아온다(실측: 대조가 통과했다).
                #  기본 시점 복귀 경로를 **둘 다** 막아야 앞 연출의 배율이 남는다.
                pg.evaluate("""()=>{ window.camSettleIdle = async function(){ return; };
                                    window.camToIdle = function(){ return; }; }""")
            if os.environ.get("FEEL_NEGCTRL") == "lane":
                #  ⚠ LANE_M 은 top-level `const` 라 전역 객체에 없다 — window 에 대입해도
                #    제품은 그 값을 읽지 않는다. 함수 선언(laneOffsetToFoul·boxXY)은
                #    전역 객체에 있으므로 그쪽을 덮어야 실제로 꺼진다.
                pg.evaluate("""()=>{
                    window.laneOffsetToFoul = function(){ return {x:0, y:0}; };
                    window.boxXY = function(){ return {x: PLATE.x-15, y: PLATE.y+4}; }; }""")
            pg.evaluate(SAMPLER)
            #  ⚠ v215 음성 대조(QA 규칙 11) — 모드별 결함 주입.
            if NEG.is_("1"):
                NEG.expects("F22_ball_comes_by_itself")
            if NEG.is_("2"):
                NEG.expects("F17_floats_overlap")
            if NEG.is_("3"):
                NEG.expects("F23_batter_frozen_at_plate")
            if NEG.is_("4"):
                NEG.expects("F19_pitch_without_catcher")
            if NEG.is_("5"):
                NEG.expects("F15_home_runner_walks_off")
            if NEG.is_("6"):
                NEG.expects("F14_needless_throw_home")
            if NEG.is_("7"):
                NEG.expects("F12_ball_teleport")
            if NEG.is_("8"):
                NEG.expects("F21_throw_beats_safe_runner")
            if NEG.on and not NEG.is_("1"):
                pg.evaluate(NEG_JS, NEG.m)
            #  모드 1 은 **집어 들 수 없는 거리**를 이음새로 선언한 공 이동을 주입한다.
            #  holdBall/throwFrom 이 먼 거리에서 이음새를 돌 때 생기는 그림 그대로다
            #  (제품 주석: "먼 거리에서 이 분기가 도는 것 자체가 결함이다").
            #
            #  ⚠⚠ v215 2차: **이 대조는 처음 판이 죽어 있었다.** 6초마다 이음새 호를 하나
            #    주입했는데, F22 는 hit() 으로 보고하고 hit 은 MIN_STREAK=3 —
            #    **연속 세 사건**이 모두 위반이어야 기록된다. 주입 사이에 정상 사건이
            #    한 번이라도 끼면 streak 이 0 으로 돌아가 영원히 3 에 닿지 않는다.
            #    실측: 50초 판에서 주입 8회 · F22 위반 0건. 120초 판에서 1건이 찍혔지만
            #    그것은 주입이 아니라 **제품에서 자연히 난 위반**이었다(대조를 끈 120초 판에서도
            #    같은 1건이 났고, 도착지가 catcher 였다 — 주입은 3b 로 보낸다).
            #    고침: 한 번에 **연속 네 사건**을 만든다. 사건 사이에는 공을 한 프레임에
            #    25 m 넘게 옮긴다 — F22 가 그것을 '좌표 대입' 으로 보고 사건을 **닫지 않고
            #    버리므로**(F12 소관) streak 을 건드리지 않고 초기화된다. 그 다음 이음새 호로
            #    위반 사건을 만든다. 한 프레임짜리 큰 변위는 F12 도 잡지 않는다(F12 역시
            #    연속 세 프레임을 요구한다).
            if NEG.is_("1"):
                #  ⚠ 3차: ballArc 에 맡기는 것도 안 됐다(실측 60초 판 F22 표본 9건 · 위반 0건).
                #    진행 중인 플레이가 공 트윈을 덮어쓰면 await 이 풀리지 않아 주입이
                #    한 번 만에 멈춘다. 그래서 **프레임마다 좌표를 직접 놓아** 궤적을 만들고,
                #    그 구간을 제품과 같은 방식으로 '이음새'(SC.ball._seam)로 선언한다.
                #    받는 야수(3b)는 사건 동안 좌표를 고정한다 — F22 의 '주우러 가지 않았다'
                #    조건(moved < 1.0 m)을 판마다 확실히 만족시켜야 streak 이 끊기지 않는다.
                pg.evaluate("""()=>{
                  const frame=()=>new Promise(r=>requestAnimationFrame(r));
                  window.__negN=0; window.__negTry=0;
                  window.__negBurst=async ()=>{
                    const f=SC.fielders&&SC.fielders['3b'];
                    if(!f||gameSkipped||inningSkip) return;
                    /* 아무도 서 있지 않은 먼 곳 — 2루 방향으로 홈에서 1.9배 지점(외야 뒤) */
                    const far={x:PLATE.x+(BASEPT[2].x-PLATE.x)*1.9,
                               y:PLATE.y+(BASEPT[2].y-PLATE.y)*1.9};
                    for(let k=0;k<5;k++){
                      if(gameSkipped||inningSkip) return;
                      window.__negTry++;
                      const fx=f.x, fy=f.y;                    /* 사건 동안 받는 야수를 고정 */
                      try{ stopTweens(SC.ball); }catch(e){}
                      releaseBall();
                      SC.ball.vis=true; SC.ball.z=0; SC.ball._seam=false;
                      SC.ball.x=far.x; SC.ball.y=far.y;        /* >25 m 한 프레임 = 사건 초기화 */
                      await frame(); await frame();
                      SC.ball._seam=true;                      /* 제품이 '집어 드는 동작' 이라 선언하는 표식 */
                      for(let i=1;i<=36;i++){
                        await frame();
                        const t=i/36;
                        f.x=fx; f.y=fy;
                        SC.ball.x=far.x+(fx-far.x)*t;
                        SC.ball.y=far.y+(fy-far.y)*t;
                        SC.ball.z=0; SC.ball.vis=true;
                      }
                      SC.ball._seam=false;
                      for(let i=0;i<14;i++){ await frame(); f.x=fx; f.y=fy;
                        SC.ball.x=fx; SC.ball.y=fy; }          /* 멈춤 — 사건을 닫는다 */
                      window.__negN++;
                    }
                  };
                  window.__neg=setInterval(()=>{ try{
                    if(window.__negBusy) return;
                    window.__negBusy=1;
                    window.__negBurst().catch(()=>{}).then(()=>{window.__negBusy=0;});
                  }catch(e){ window.__negBusy=0; } }, 7000);}""")
            pg.wait_for_timeout(int(SECONDS * 1000))
            geo = pg.evaluate("""()=>({ux:FIELD_UX, uy:FIELD_UY,
                plate:{x:PLATE.x,y:PLATE.y}, b1:{x:BASEPT[1].x,y:BASEPT[1].y},
                b2:{x:BASEPT[2].x,y:BASEPT[2].y}, b3:{x:BASEPT[3].x,y:BASEPT[3].y},
                home:{x:BASEPT.home.x,y:BASEPT.home.y},
                fhc:{x:FHOME.catcher.x,y:FHOME.catcher.y}})""")
            if NEG.is_("1"):
                NEG.note("주입 사건 %s회 완료 / 시도 %s회"
                         % (pg.evaluate("()=>window.__negN|0"),
                            pg.evaluate("()=>window.__negTry|0")))
            F = pg.evaluate("()=>{window.__on=false;clearInterval(window.__click);return window.__F;}")
            marks = pg.evaluate("()=>window.__marks")
            evict = pg.evaluate("()=>window.__floatEvict|0")
            ctx.close(); br.close()
    finally:
        srv.shutdown()

    ux, uy = geo["ux"], geo["uy"]

    def metres(dx: float, dy: float) -> float:
        return math.hypot(dx / ux, dy / uy)

    def fam(clip):
        return (clip or "").split(".")[1] if clip and "." in clip else ""

    # v203: 주로(베이스↔베이스 선)까지의 거리. 좌표는 논리 단위라 metres() 로 환산한다.
    PLATE_Y = geo["plate"]["y"]
    #  v215 [①]: 홈→1루 선에서 **페어 쪽으로** 얼마나 들어갔는가(파울 쪽이면 0).
    #    미터 공간에서 외적 부호로 방향을 가른다 — 유닛 공간은 비등방이라 각도가 틀어진다.
    def seg_dist(x, y, a, b):
        """점 (x,y) 에서 선분 a-b 까지의 거리(미터). 비등방 환산 후 계산한다."""
        ax, ay = a["x"], a["y"]
        ux = (b["x"]-ax)/geo["ux"]; uy = (b["y"]-ay)/geo["uy"]
        px = (x-ax)/geo["ux"];      py = (y-ay)/geo["uy"]
        ul2 = (ux*ux + uy*uy) or 1.0
        t = max(0.0, min(1.0, (px*ux + py*uy)/ul2))
        return math.hypot(px - ux*t, py - uy*t)
    #  ⚠ v215 [임계 재산출] 2.2 는 **너무 느슨해 검출기가 죽었다**(음성 대조가 통과했다).
    #    pro 구장 기하로 직접 계산한 값:
    #      · v214 타석(PLATE.x−15, PLATE.y+4) 은 홈→1루 선에서 **페어쪽 3.30 m**,
    #        1루로 직선 주행하며 0 으로 수렴한다.
    #      · v215 타석(−1.55 m, +1.05 m) 은 **페어쪽 0.47 m** 이고, 레인 경유점부터는
    #        파울쪽이라 0 이다.
    #    둘을 가르는 자리는 그 사이다. 1.2 는 v215 최댓값의 2.5배이고 v214 의 1/2.7 이다.
    FAIR_CUT_M = 1.2
    _fc_p, _fc_1, _fc_2 = geo["plate"], geo["b1"], geo["b2"]
    def fair_cut(x, y):
        """홈→1루 **구간 안에 있을 때만** 페어쪽 침범을 잰다.

        ⚠ 구간을 한정하지 않으면 1→2루를 달리는 타자주자가 홈→1루 선에서 멀다는
          이유로 전부 위반이 된다(실측 오탐 1~4건). 이 검사는 **타석→1루** 전용이다.
          진행률 t 가 0.15~0.95 밖이면 판정하지 않는다(None)."""
        ux = (_fc_1["x"] - _fc_p["x"]) / geo["ux"]
        uy = (_fc_1["y"] - _fc_p["y"]) / geo["uy"]
        ul2 = (ux*ux + uy*uy) or 1.0
        ul = math.sqrt(ul2)
        px = (x - _fc_p["x"]) / geo["ux"]
        py = (y - _fc_p["y"]) / geo["uy"]
        t = (px*ux + py*uy) / ul2                 # 홈→1루 진행률
        if t < 0.15 or t > 0.95:
            return None
        #  ⚠ 진행률만으로는 부족하다. 2루로 달리는 주자도 홈→1루 선에 투영하면
        #    t=0.80 이 나온다(실측 오탐: (263.8,257.3), 선에서 27.0 m, from_plate 35.2 m).
        #    **홈→1루 다리가 1루→2루 다리보다 가까울 때만** 이 검사의 대상이다.
        d01 = seg_dist(x, y, _fc_p, _fc_1)
        d12 = seg_dist(x, y, _fc_1, _fc_2)
        if d01 > d12:
            return None
        cross = (ux * py - uy * px) / ul          # 부호 = 선의 어느 쪽인가
        fx = (_fc_2["x"] - _fc_p["x"]) / geo["ux"]
        fy = (_fc_2["y"] - _fc_p["y"]) / geo["uy"]
        fair_sign = 1.0 if (ux * fy - uy * fx) > 0 else -1.0   # 2루가 있는 쪽 = 페어
        return max(0.0, cross * fair_sign)
    # v209: 타자주자는 **1루를 지나쳐 달린다** — 야구 규칙이 허용하는 유일한 오버런이고,
    #   제품도 의도적으로 그렇게 그린다(06-render.js `// 오버런`, 베이스 뒤 26 유닛).
    #   홈→1루 선을 그만큼 **연장한 구간**을 주로에 포함하지 않으면, 정상 오버런이 매번
    #   "주로 이탈 8.6 m" 로 잡힌다(실측: (336.6,274.6), 홈에서 36.9 m).
    #   ⚠ 연장은 **1루 쪽만**이다. 2·3루를 지나쳐 달리는 것은 실제로 결함이다.
    _p, _b1 = geo["plate"], geo["b1"]
    _OVERRUN_U = 30.0                      # 제품의 26 유닛 + 감속 여유
    _ox, _oy = _b1["x"] - _p["x"], _b1["y"] - _p["y"]
    _ol = math.hypot(_ox, _oy) or 1.0
    _b1_over = {"x": _b1["x"] + _ox / _ol * _OVERRUN_U,
                "y": _b1["y"] + _oy / _ol * _OVERRUN_U}
    _SEGS = [(geo["plate"], _b1_over), (geo["b1"], geo["b2"]),
             (geo["b2"], geo["b3"]), (geo["b3"], geo["plate"])]

    def path_off(px, py):
        best = 1e9
        for A0, B0 in _SEGS:
            vx, vy = B0["x"] - A0["x"], B0["y"] - A0["y"]
            L2 = vx * vx + vy * vy
            t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - A0["x"]) * vx + (py - A0["y"]) * vy) / L2))
            best = min(best, metres(px - (A0["x"] + t * vx), py - (A0["y"] + t * vy)))
        return best

    V = defaultdict(list)          # 불변식 -> 위반 목록
    streak = defaultdict(int)
    # v210: **판정한 표본 수**. 0 이면 '통과' 가 아니라 '볼 것이 없었다' 이다 —
    #   그 둘을 구분하지 못하면 검출기가 조용히 눈이 먼다(사용자 요구: 어색함을 잡는 로직 보완).
    seen = defaultdict(int)
    for _k in ("F2b_catcher_too_fast", "F13_ball_not_returned", "F14_needless_throw_home",
               "F15_home_runner_walks_off", "F16_score_not_at_home",
               "F17_floats_overlap", "F18_catcher_long_glide",
               "F19_pitch_without_catcher", "F20_throw_to_empty_base",
               "F21_throw_beats_safe_runner", "F22_ball_comes_by_itself",
               "F25_runner_cuts_fair",
               "F23_batter_frozen_at_plate", "F24_fielder_idle_with_ball"):
        seen[_k] = 0        # 건드려지지 않으면 'PASS' 가 아니라 'SKIP' 으로 찍히게 한다
    # v213: 표본 0 일 때 **왜** 볼 것이 없었는지. 검출기가 눈이 먼 것과
    #   제품이 그 상황을 없앤 것을 다음 사람이 가릴 수 있어야 한다.
    blind = {}

    def hit(key, detail, slot):
        k = (key, slot)
        streak[k] += 1
        if streak[k] == MIN_STREAK:
            V[key].append(detail)

    def miss(key, slot):
        streak[(key, slot)] = 0

    result_ts = [m["t"] for m in marks if any(w in m["v"] for w in RESULT_WORDS)]

    _pitch_prev = False          # v215 [F8]: 투구 시작(상승 에지) 판정용
    for a, b in zip(F, F[1:]):
        dt = (b["t"] - a["t"]) / 1000.0
        if dt <= 0 or dt > 0.1:
            continue
        for slot, A in a["a"].items():
            B = b["a"].get(slot)
            if not B:
                continue
            d = metres(B["x"] - A["x"], B["y"] - A["y"])

            # F5 순간이동
            if d > TELEPORT_M:
                hit("F5_teleport", {"t": a["t"], "slot": slot, "m": round(d, 2),
                                    "from": [A["x"], A["y"]], "to": [B["x"], B["y"]]}, slot)
            else:
                miss("F5_teleport", slot)

            # F1 같은 사람이 한 프레임에 다른 크기로 그려진다 (같은 슬롯 = 같은 사람)
            #   ⚠ v209: 예전엔 **배율 승수(sc)** 를 봤다. 그 값은 클립 계열마다 다른 원화 몸높이를
            #     *보정하려고* 다르게 주는 값이다(batter.ready 원화 71 px ×1.27 ↔ 주자 원화 89 px ×1.00
            #     → 그려지는 크기는 같다). 승수를 보면 **보정을 결함으로 잡고**, 반대로 원화 차이로
            #     생기는 진짜 팝은 놓친다(F10 이 같은 이유로 틀렸었다).
            #   → 실제 그려지는 크기 = (B−T)/srcH 로 판정한다. 포즈(팔·다리 뻗음)로 잉크 박스가
            #     흔들려도 원화 잉크 높이로 나누면 사라진다.
            #   ⚠ v209 최종: 두 번 틀렸다. ① `(B−T)/srcH` 는 원화 크기를 나눠 없애 결국 승수와
            #     같은 값이 된다(보정을 상쇄). ② `fh × sc` 는 **클립 계열 사이**에서는 맞지만
            #     **같은 클립 안**에서는 못 쓴다 — 투구·스윙은 몸을 굽혀 머리~발이 실제로 변한다
            #     (팩 실측: pitcher_pitch 79~102, batter_swing_back 61~79, 반면 runner_run 은 91~93).
            #   → 역할을 나눈다:
            #     · **런타임 F1** = 같은 클립 계열 안에서 **승수(sc)가 튀지 않는다**.
            #       계열이 바뀔 때 승수가 변하는 것은 원화 크기 차를 **보정하는** 정상 동작이다.
            #     · **정적 verify_v209** = 계열 상수 × 그 계열의 머리~발 = 모든 계열이 같은 키.
            #     · **런타임 F10** = 정지 직립(anchor) 계열끼리 `fh × sc` 비교(그 계열은 fh 가 안정적).
            fam_a = (A.get("clip") or "").split(".")[:2]
            fam_b = (B.get("clip") or "").split(".")[:2]
            if A.get("sc") and B.get("sc") and fam_a and fam_a == fam_b:
                ha, hb = A["sc"], B["sc"]
                if ha > 0 and abs(hb / ha - 1) > SCALE_JUMP:
                    V["F1_scale_jump"].append({"t": a["t"], "slot": slot, "name": A.get("name"),
                                               "from": ha, "to": hb,
                                               "ratio": round(hb / ha, 3),
                                               "clip": [A.get("clip"), B.get("clip")]})

            # F2 움직이는데 이동 모션이 아니다
            #   ⚠ 포수만 예외다 — 전용 달리기 원화가 승인 팩에 없어 제품이 구조적으로
            #     서 있는 자세로 그린다(known_asset_gaps). 대신 **걸음 속도 상한**을 건다.
            if slot == "catcher":
                # v212: 프레임 속도만 보던 검사는 **v211 의 제품 계약과 어긋난다.**
                #   v201 의 계약은 '포수는 걸음 속도(3.0 화면 m/s)를 넘지 않는다' 였는데,
                #   그러면 19 m 이동이 6.3초가 되어 그 자체가 결함이 됐다(영상검토 ⑨).
                #   v211 이 상한을 **속도 + 시간**(min(1100 ms, 거리/3.0))으로 바꿨으므로,
                #   먼 이동은 정당하게 3.0 을 넘는다(실측 최대 10.6 m/s).
                #   → 판정은 아래 F2b 전용 블록에서 **이동 단위**로 한다(계약과 같은 식).
                pass
            elif d <= TELEPORT_M:
                f = fam(A.get("clip"))
                if (f and not any(f.startswith(x) for x in LOCOMOTION)
                        and d / dt > STAND_MAX_MPS):
                    hit("F2_slide_no_motion", {"t": a["t"], "slot": slot, "clip": A.get("clip"),
                                               "mps": round(d / dt, 1)}, slot)
                else:
                    miss("F2_slide_no_motion", slot)
            else:
                miss("F2_slide_no_motion", slot)

            # F3 달리기 모션인데 제자리 (짧은 관성 구간은 제외)
            if fam(A.get("clip")).startswith("run") and d < RUN_IDLE_M:
                k3 = ("F3_run_in_place", slot)
                streak[k3] += 1
                if streak[k3] == RUN_IDLE_STREAK:
                    V["F3_run_in_place"].append({"t": a["t"], "slot": slot,
                                                 "clip": A.get("clip")})
            else:
                miss("F3_run_in_place", slot)

            # F9 주자가 주로 밖에서 달린다 (사용자 보고)
            #   주루는 베이스와 베이스를 잇는 선 위에서 일어난다. 그 선에서 크게 벗어난 채
            #   계속 달리면 "주로 밖에서 달린다"로 보인다.
            #   ⚠ 홈플레이트 **뒤**(더그아웃 퇴장)는 의도된 연출이므로 제외한다.
            if slot == "batter" or (len(slot) == 2 and slot[0] in "rt" and slot[1].isdigit()):
                # ⚠ 타석에 서 있거나 들어서는 중인 타자는 제외한다. 타자석은 원래
                #   홈→1루 선에서 6~7 m 떨어져 있으므로(정상 기하) 넣으면 상시 오탐이다.
                # ⚠ 홈 근처는 제외한다. 타자석은 홈→1루 선에서 6~7 m 옆이므로
                #   출발 직후 몇 걸음은 **원래** 선 밖이고, 달리면서 선으로 합류한다
                #   (실측: 6.8 m → 0.2 m). 그 수렴 구간까지 잡으면 상시 오탐이다.
                if (A.get("ab") or A.get("wu")
                        or metres(A["x"] - geo["plate"]["x"], A["y"] - geo["plate"]["y"]) < 6.0):
                    streak[("F9_off_base_path", slot)] = 0
                elif d > MOVE_EPS_M and A["y"] <= PLATE_Y + 4:
                    k9 = ("F9_off_base_path", slot)
                    if path_off(A["x"], A["y"]) > PATH_OFF_M:
                        streak[k9] += 1
                        if streak[k9] == PATH_STREAK:
                            V["F9_off_base_path"].append(
                                {"t": a["t"], "slot": slot, "name": A.get("name"),
                                 "off_m": round(path_off(A["x"], A["y"]), 1),
                                 # v209: 어디서 벗어났는지 좌표 없이는 원인을 못 찾는다.
                                 "xy": [round(A["x"], 1), round(A["y"], 1)],
                                 "from_plate_m": round(metres(A["x"] - geo["plate"]["x"],
                                                              A["y"] - geo["plate"]["y"]), 1),
                                 "clip": A.get("clip")})
                    else:
                        streak[k9] = 0
                else:
                    streak[("F9_off_base_path", slot)] = 0

            #  ══ F25 [v215 / 사용자 지시 ①] 타자주자는 **쓰리피트 레인**으로 달린다 ══
            #    [지시] "뛸 때 쓰리피트라인으로 뛸 것."
            #    [무엇이 문제였나] F9 는 선에서의 **절대 거리**만 본다. 그래서 페어(내야) 쪽으로
            #      3~5 m 잘라 들어가도 4.0 m 미만이면 조용히 통과했다 — 그래서 사용자가
            #      눈으로 발견했다. 방향을 보지 않는 검사는 이 지시를 지킬 수 없다.
            #    [무엇을 보나] 홈→1루 구간에서 타자주자가 그 선의 **페어 쪽**(2루 쪽)으로
            #      FAIR_CUT_M 넘게 들어가 달리는가. 파울 쪽은 규칙이 허용하는 자리다.
            #    ⚠ 타석·워크업, 그리고 홈 근처 수렴 구간은 F9 와 같은 이유로 제외한다.
            if slot == "batter" and not (A.get("ab") or A.get("wu")):
                k25 = ("F25_runner_cuts_fair", slot)
                near = metres(A["x"] - geo["plate"]["x"], A["y"] - geo["plate"]["y"])
                to1b = metres(A["x"] - geo["b1"]["x"], A["y"] - geo["b1"]["y"])
                _fc = fair_cut(A["x"], A["y"]) if d > MOVE_EPS_M else None
                if _fc is not None and near >= 4.0 and to1b >= 2.0:
                    if _fc > FAIR_CUT_M:
                        streak[k25] += 1
                        if streak[k25] == PATH_STREAK:
                            V["F25_runner_cuts_fair"].append(
                                {"t": a["t"], "name": A.get("name"),
                                 "fair_m": round(_fc, 1),
                                 "xy": [round(A["x"], 1), round(A["y"], 1)],
                                 "from_plate_m": round(near, 1)})
                    else:
                        streak[k25] = 0
                        seen["F25_runner_cuts_fair"] += 1
                else:
                    streak[k25] = 0

            # F4 투구가 시작되는 순간, 이전 플레이의 주자가 아직 이동 중
            #   "공은 이미 잡혔는데 주자가 아직 라인을 달린다"를 모호함 없이 잡는 정의다.
            #   v209: 리드오프(lead)는 **투구에 맞춰 일부러 움직이는** 동작이라 이 결함이 아니다.
            #     실제 야구도 투수가 모션에 들어가면 주자가 리드를 잡는다.
            #     F9(주로 이탈)의 ab/wu 예외와 같은 방식으로 의도된 상태를 구분한다.
            if (is_runner_slot(slot)
                    and b["pitching"] and not a["pitching"] and d > MOVE_EPS_M
                    and not A.get("lead") and not B.get("lead")):
                V["F4_running_at_next_pitch"].append(
                    {"t": a["t"], "slot": slot, "mps": round(d / dt, 1), "clip": A.get("clip")})

        # F6 같은 이름 동시 표시
        #   같은 팀에서 같은 이름이 둘 = 한 사람이 동시에 두 곳에 있다는 뜻(야구에서 불가능).
        #   다른 팀끼리는 동명이인이 있을 수 있으므로 이름표 팀 색으로 구분되면 결함이 아니다.
        names = defaultdict(list)
        for slot, A in a["a"].items():
            if A.get("name"):
                names[(A["name"], A.get("side"))].append(slot)
        for (nm, side), slots in names.items():
            if len(slots) > 1:
                V["F6_same_player_twice"].append({"t": a["t"], "name": nm, "side": side,
                                                  "slots": sorted(slots)})

        # F10 표시 배율이 커졌다가 되돌아온다 (사용자 보고: "일시적으로 선수 크기가 커짐")
        #   F1 은 **한 프레임** 급변만 본다. 배율이 여러 프레임에 걸쳐 부풀었다가 돌아오면
        #   F1 은 통과하는데 사람 눈에는 "갑자기 커졌다 작아졌다"로 보인다.
        #   (v203 실측: 타석 입장이 달리기 자세로 그려져 1.00 → 1.27 로 +27% 부풀었다.)

        # F7 화면 밖 잘림
        #   홈런 클로즈업처럼 **의도된 연출 구도**에서는 화면을 꽉 채우는 것이 정상이다.
        #   기본 시점일 때만 판정한다 — 평상시 화면에서 잘리면 결함이다.
        #   ⚠ v205: 줌 표시(zoom-lv)는 **사용자 줌**이라 camFollowBall 로 카메라가
        #     타구를 쫓는 동안에도 계속 "150%" 다. 그 구도에서는 외야수가 화면 밖으로
        #     나가는 것이 정상인데 결함으로 잡혔다(실측: 한 표본 5건이 전부 추적 구간).
        #     실제 카메라 상태(camZoom·팬)로 판정해야 한다.
        for slot, A in (a["a"].items() if (a["zoom"] == a.get("idleUi","150%") and a.get("camIdle")) else []):
            if A.get("L") is None:
                continue
            tolX = a["cvW"] * 0.02   # 캔버스 폭의 2%(1080px 기준 21px = CSS 7px)까지는 허용
            tolY = a["cover"] * 0.02
            if A["L"] < -tolX or A["T"] < -tolY or A["R"] > a["cvW"] + tolX or A["B"] > a["cover"] + tolY:
                hit("F7_clipped", {"t": a["t"], "slot": slot,
                                   "box": [A["L"], A["T"], A["R"], A["B"]],
                                   "view": [a["cvW"], a["cover"]]}, slot)
            else:
                miss("F7_clipped", slot)

        # F8 비정상 배율에서 투구
        #  ⚠ v215 [검출기 교정] 계약은 이름 그대로 "투구가 비정상 배율에서 **시작**하지
        #    않는다" 인데, 구현은 투구 클립이 재생되는 **모든 프레임**을 봤다.
        #    사구에서는 공이 몸에 닿은 뒤 카메라 펀치(hbpImpact 의 camToActor(b, camZoom*1.14, 90))가
        #    들어가는데, 그때 투수의 **팔로스루 클립이 38~104 ms 남아 있다**
        #    (투구 클립 870 ms · 릴리스 646 ms · 비행 120~186 ms).
        #    그 겹침 동안 camZoom 이 1.50 → 1.71 로 트윈되며 160~166% 를 지나간다 —
        #    실측 163% 가 그 밴드 정중앙이다. 투구는 이미 끝났고 펀치는 v214 가 일부러
        #    넣은 연출이므로, 결함이 아니라 판정 범위의 문제다.
        #    투구가 **시작되는 프레임**(상승 에지)에서만 본다.
        _pitch_now = bool(a["pitching"])
        if _pitch_now and not _pitch_prev:
            if a["zoom"] not in (a.get("idleUi","150%"),):
                hit("F8_pitch_offzoom", {"t": a["t"], "zoom": a["zoom"]}, "cam")
            else:
                miss("F8_pitch_offzoom", "cam")
        _pitch_prev = _pitch_now

    # ── F12 공이 송구 없이 순간이동한다 ──────────────────────────────────
    #   사용자 지적: "안타된 공은 … 일단 송구하여 최종적으로 포수에게 송구 후 마무리".
    #   보이는 상태로 한 프레임에 크게 건너뛰면 그건 송구가 아니라 좌표 대입이다.
    #  ⚠ v234 [검출기 교정 — 문턱이 정상 비행의 끝속도 위에 앉아 있었다]: 투구는 easeIn(가속)으로 날아
    #    마지막 프레임 속도가 평균의 약 2배다. 자연 경기 14판(투구 프레임 9,821개)의 판별 최대는 296~319 m/s 였는데,
    #    한 번은 트윈 시계와 샘플러 시계가 3 ms 어긋나(샘플 간격 16 ms 에 트윈 19 ms 어치 진행) 마지막 프레임이
    #    370 m/s 로 읽혀 이 검사가 울었다(300초 판 4회째: (272.6,315.4)→(274,328), 앞 프레임들 22→62→…→245 m/s).
    #    '투구(≈151)의 2.4배' 라는 아래 문턱의 근거는 **평균** 속도만 셌다.
    #    좌표 대입과 비행을 가르는 것은 속도가 아니라 **지속**이다(motion_contract v216 과 같은 교훈):
    #    문턱을 넘은 프레임이라도 직전 프레임에 **같은 방향(cos ≥ 0.98)으로 이미 그 속도의 절반 이상**으로
    #    날고 있었으면 가속 중인 비행의 연속이다. 실제로 잡았던 대입들(정지한 미트 → 마운드 29.7 m,
    #    송구 도착 뒤 9.1~9.5 m 대입, 소유자 쪽 12 m 끌어오기)은 직전이 멈춰 있었거나 방향이 달라 그대로 잡힌다.
    #    대조 FEEL_NEGCTRL=7(보이는 공을 한 프레임에 8 m 대입)이 그 판정에서 운다.
    F12_FLIGHT_RATIO = 0.5
    F12_FLIGHT_COS = 0.98
    _f12_prev = None            # 직전 정상 간격 쌍의 (속도, 방향) — 연속 비행 판정용
    _f12_flight_max = 0.0       # 연속 비행으로 면제된 최고 속도(보고용)
    _f12_flight_n = 0
    for a, b in zip(F, F[1:]):
        dt = (b["t"] - a["t"]) / 1000.0
        # v212: **아래 한계도 필요하다.** 샘플러는 rAF 에 실려 있고 브라우저가 가끔
        #   두 프레임을 4~8 ms 간격으로 몰아 준다. 그 짧은 dt 로 나누면 정상 송구
        #   (화면 138 m/s: 2.3 m / 16.7 ms)가 585 m/s 로 뻥튀기돼 13건씩 걸렸다.
        #   같은 이동은 바로 이웃한 정상 간격 쌍에서 다시 판정되므로 잃는 것이 없다.
        if dt <= 0.008 or dt > 0.1:
            _f12_prev = None
            continue
        BA, BB = a.get("ball"), b.get("ball")
        if not BA or not BB:
            _f12_prev = None
            continue
        _dxm, _dym = (BB["x"] - BA["x"]) / ux, (BB["y"] - BA["y"]) / uy
        d = metres(BB["x"] - BA["x"], BB["y"] - BA["y"])
        # v209: 거리 고정값(6 m)은 **프레임 간격이 1/60초일 때만** 360 m/s 를 뜻한다.
        #   이 루프는 dt 를 0.1초까지 허용하므로, 프레임이 하나만 드롭돼도 실효 기준이
        #   60 화면 m/s 로 떨어진다 — 정상 투구(≈151 m/s)조차 걸린다.
        #   주석이 원래 말하던 대로 **속도**로 판정한다. (AGENT_HANDOFF 의 '단위 함정' 항목)
        mps = d / dt
        _prev, _f12_prev = _f12_prev, ((mps, _dxm / d, _dym / d) if d > 1e-9 else None)
        if (mps > BALL_MAX_SCREEN_MPS and _prev is not None
                and _prev[0] >= mps * F12_FLIGHT_RATIO
                and (_prev[1] * _dxm / d + _prev[2] * _dym / d) >= F12_FLIGHT_COS):
            _f12_flight_max = max(_f12_flight_max, mps)
            _f12_flight_n += 1
            continue
        if mps > BALL_MAX_SCREEN_MPS:
            # v210: 좌표만으로는 어느 연출인지 못 찾는다(F9 에서 배운 것). 양 끝에서
            #   가장 가까운 야수를 함께 적어 코드 경로를 바로 지목하게 한다.
            def _near(f, x, y):
                best, bd = None, 1e9
                for sl, AA in f["a"].items():
                    if is_runner_slot(sl):
                        continue
                    dd = metres(AA["x"] - x, AA["y"] - y)
                    if dd < bd:
                        best, bd = sl, dd
                return f"{best}({bd:.1f}m)" if best else "?"
            V["F12_ball_teleport"].append({"t": a["t"], "m": round(d, 1),
                                           "mps": round(mps), "dt_ms": round(dt * 1000),
                                           "from": [BA["x"], BA["y"]], "to": [BB["x"], BB["y"]],
                                           "near_from": _near(a, BA["x"], BA["y"]),
                                           "near_to": _near(b, BB["x"], BB["y"])})

    # ── F13 타구 플레이가 공이 포수에게 돌아오며 끝나는가 ──────────────────
    #   사용자 규칙(v204): "안타된 공은 주자들이 진루에 성공해도 일단 송구하여
    #   최종적으로 포수에게 송구 후 마무리". v204 이전에는 공이 처리된 자리에서
    #   사라지고 다음 투구 때 마운드에 나타났다(11개 플레이 중 0개가 포수에 도달).
    #   ⚠ v210 로 **범위가 좁아졌다.** 사용자 지시: "(1루 아웃이면) 포수에게 송구할 필요도 없음."
    #     이 규칙은 **주자가 살아 나간 타구**(안타·장타·실책)에만 적용한다.
    #     아웃으로 끝난 타구는 F14 가 '불필요한 송구가 없는가' 를 대신 본다.
    HIT_WORDS = ("안타", "루타", "실책", "살아나갔다")
    for mk in marks:
        v = mk.get("v") or ""
        if not any(w in v for w in HIT_WORDS):
            continue
        if "삼진" in v or "볼넷" in v:
            continue
        seen["F13_ball_not_returned"] += 1
        t0 = mk["t"]
        # ⚠ 표본 끝에 걸친 플레이는 판정하지 않는다. 송구가 돌아오기 전에 기록이
        #   끝나면 '돌아오지 않았다'로 잡힌다(실측: 표본 마지막 안타 1건).
        if not F or t0 + BALL_HOME_MS > F[-1]["t"]:
            continue
        # v210: 창의 끝은 **다음 투구가 시작되는 순간**이다 — 그것이 "플레이가 끝났다" 의 정의다.
        #   고정 4초를 쓰면 표식이 언제 찍히느냐에 따라 판정이 달라진다. 실제로 v209 가
        #   중계를 '낙구 시점' 으로 당기자, 장타의 중계-컷오프-베이스 송구가 4초를 넘겨
        #   정상 플레이 2건이 결함으로 잡혔다(2루타·3루타).
        t1 = t0 + BALL_HOME_MS
        _sawNextPitch = False
        for a2, b2 in zip(F, F[1:]):
            if a2["t"] < t0:
                continue
            if b2["pitching"] and not a2["pitching"]:
                t1 = max(t1, min(b2["t"], t0 + 12000))
                _sawNextPitch = True
                break
        # ⚠ v213: 위의 '표본 끝' 가드는 t0+4000 만 본다. 창은 **다음 투구까지** 늘어날 수
        #   있으므로, 다음 투구를 못 본 채 기록이 끝났으면 플레이가 아직 끝나지 않은 것이다
        #   (실측: 300초 기록의 마지막 안타 1건 — 귀구 도중 기록이 끊겼다).
        if not _sawNextPitch and F[-1]["t"] < t0 + 12000:
            continue
        reached = False
        for f in F:
            if not (t0 <= f["t"] <= t1):
                continue
            # ⚠ v214 [사용자 지시로 개정]: 마무리 송구의 목적지가 포수 → **투수** 로 바뀌었다.
            #   "반드시 포수에게 송구해야 할 상황이 아니라면 필요한 인원에게 송구하는 정도에서
            #    마무리 할 것"(2026-09-29). 실제 야구도 플레이가 끝나면 공은 투수에게 간다.
            #   포수도 받을 수 있다 — 홈 승부·번트·낫아웃처럼 포수가 직접 처리한 경우다
            #   (ballHomeTargetId 가 그 둘을 가른다). 둘 중 하나면 '회수됐다' 로 본다.
            b = f.get("ball")
            for _who in ("pitcher", "catcher"):
                _a = f["a"].get(_who)
                if b and _a and metres(b["x"] - _a["x"], b["y"] - _a["y"]) < BALL_HOME_M:
                    reached = True
                    break
            if reached:
                break
        if not reached:
            V["F13_ball_not_returned"].append({"t": t0, "play": v[:40]})

    # ── F10 같은 선수가 클립에 따라 다른 크기로 보인다 ─────────────────────
    #   v209: 예전엔 **배율 승수(sc)** 를 봤는데, 그 값은 원화 몸높이 차를 **보정하려고**
    #     계열마다 다르게 주는 값이다(BATTER_BODY_SCALE 1.27 = 70 px 원화를 89 px 로).
    #     즉 sc 가 27% 달라도 화면에 그려진 사람 크기는 같다 — 오탐이 난다.
    #     반대로 `batter.anchor` 처럼 **같은 sc 인데 원화가 커서 33% 크게 그려지는** 진짜 결함은
    #     전혀 잡지 못했다(실측: batter.anchor 112.1 px vs 나머지 81.6~85.5 px).
    #   → 사용자가 보는 것, 즉 **그려지는 사람 키(원화 머리~발 × 승수)** 로 판정한다.
    #   ⚠ 스프라이트 잉크 박스로 재면 안 된다 — 타석 자세는 배트가 머리 위로 나와 박스가 부푼다
    #     (batter.anchor 잉크 112 px vs 머리~발 92 px). 그러면 정상인 것을 결함으로 잡는다.
    #     낱장 바운딩박스는 포즈(팔·다리 뻗음)에 따라 흔들리므로 **클립 계열별 중앙값**을 쓴다.
    #   ⚠ 자세가 바뀌면 원화 높이도 **당연히** 바뀐다 — 포구로 웅크린 야수(fielder.field 110 px)가
    #     서 있는 야수(fielder.anchor 131 px)보다 낮은 것은 결함이 아니라 그림이 맞는 것이다.
    #     그래서 **직립 자세 계열끼리만** 비교한다(anchor·run). 웅크림·슬라이딩·투구·스윙처럼
    #     몸이 접히는 계열은 높이로 배율을 판정할 수 없으므로 제외한다.
    #     (배율 상수 자체는 verify_v209.py 가 clipBodyScale 로 정적 검증한다.)
    #  ⚠ v227 [감사] 이 검사는 v213 이후 **판정할 대상이 없다.** 비교는 '한 슬롯 안의 직립(anchor)
    #    계열 둘 이상' 끼리인데, 야수 슬롯은 늘 한 계열(pitcher/catcher/fielder.anchor)만 그리고,
    #    타자·주자 슬롯의 두 번째 계열이던 batter.anchor 는 a._walkUp 일 때만 고른다(06-render.js
    #    actorPackPose). v213 u1 이 타석 입장을 '즉시 배치'로 바꾼 뒤 src 어디에서도 _walkUp 을
    #    true 로 켜지 않는다(대입은 전부 false). 그래서 비교가 한 번도 성립하지 않았는데, 표본을
    #    세지 않아 매 게이트 'PASS (표본 미계수)' 로 찍혔다 — 판정 0 건의 PASS 였다.
    #  → **비교가 성립한 슬롯 수**를 표본으로 센다. 0 이면 SKIP 이고 그 이유(blind)를 적는다.
    #    코드는 지우지 않는다: 슬롯 안에 두 번째 직립 계열이 돌아오면(입장 연출 복귀 등) 그대로
    #    다시 판정한다. 'F10_scale_bump'·BUMP_RATIO·UPRIGHT_POSES·BODY_H_RATIO 는 verify_v210~v214 가 고정한다.
    seen["F10_scale_bump"] = 0
    fam_h = defaultdict(lambda: defaultdict(list))   # slot -> family -> [height]
    for f in F:
        for slot, A in f["a"].items():
            clip, fh, sc = A.get("clip"), A.get("fh"), A.get("sc")
            if not clip or not fh or not sc:
                continue
            h = fh * sc          # 화면에 그려지는 사람 키(머리~발)
            if h <= 0:
                continue
            parts = clip.split(".")
            fam = ".".join(parts[:2]) if len(parts) >= 2 else clip
            if len(parts) < 2 or parts[1] not in UPRIGHT_POSES:
                continue
            fam_h[slot][fam].append(h)
    for slot, fams in fam_h.items():
        meds = {k: median(v) for k, v in fams.items() if len(v) >= 40}
        if len(meds) < 2:
            continue
        seen["F10_scale_bump"] += 1      # v227: 비교가 실제로 성립한 슬롯
        lo_k = min(meds, key=meds.get); hi_k = max(meds, key=meds.get)
        if meds[lo_k] <= 0:
            continue
        ratio = meds[hi_k] / meds[lo_k]
        if ratio > BODY_H_RATIO:
            V["F10_scale_bump"].append(
                {"slot": slot, "ratio": round(ratio, 3),
                 "pct": round((ratio - 1) * 100),
                 "big": [hi_k, round(meds[hi_k], 1)],
                 "small": [lo_k, round(meds[lo_k], 1)],
                 "all": {k: round(v, 1) for k, v in sorted(meds.items(), key=lambda kv: -kv[1])}})
    if seen["F10_scale_bump"] == 0:
        _f10_fams = sorted({k for _fs in fam_h.values() for k in _fs})
        blind["F10_scale_bump"] = (
            "한 슬롯 안에서 직립(anchor) 계열이 둘 이상(각 40프레임 이상) 나온 적이 없다 — "
            "batter.anchor 는 _walkUp 일 때만 고르는데 v213 이후 _walkUp 은 늘 false 다. "
            "관측된 직립 계열: " + (", ".join(_f10_fams) or "없음"))

    # ── F11 밀려나야 할 주자가 1루에 멈춰 있다 ────────────────────────────
    #   타자가 실제로 홈→1루로 나아가는 동안(ADVANCE_M 이상 좁힘) 1루에 서 있는 주자는
    #   포스 상태다. 그 주자가 내내 제자리면 "타자만 뛰고 1루 주자는 멈춰 있다"가 된다.
    B1 = geo["b1"]
    adv, prev = [], None
    for f in F:
        A = f["a"].get("batter")
        if not A:
            prev = None
            continue
        d1 = metres(A["x"] - B1["x"], A["y"] - B1["y"])
        if prev is not None and d1 < prev[1] - 0.05:
            if adv and f["t"] - adv[-1][1] < 500:
                adv[-1][1] = f["t"]; adv[-1][3] = d1
            else:
                adv.append([f["t"], f["t"], prev[1], d1])
        prev = (f["t"], d1)
    for t0, t1, d_from, d_to in adv:
        if d_from - d_to < ADVANCE_M:
            continue
        # ⚠ 포스는 **타자가 주자가 됐을 때**만 성립한다. 뜬공이 잡히면 타자는 아웃이므로
        #   1루 주자는 그대로 있는 것이 맞다(태그업 대기). 실제로 1루에 닿은 경우만 본다.
        #   (실측: 이 조건이 없으면 포구된 뜬공에서 정상 대기를 결함으로 잡는다.)
        if d_to > 3.0:
            continue
        window = [f for f in F if t0 <= f["t"] <= t1]
        slots = {k for f in window for k in f["a"]
                 if len(k) == 2 and k[0] in "rt" and k[1].isdigit()}
        for k in slots:
            pts = [f["a"][k] for f in window if k in f["a"]]
            if len(pts) < 12:
                continue
            on1 = [q for q in pts if metres(q["x"] - B1["x"], q["y"] - B1["y"]) < 2.0]
            if len(on1) > len(pts) * 0.9:
                V["F11_forced_runner_frozen"].append(
                    {"t": t0, "ms": t1 - t0, "slot": k, "name": pts[0].get("name"),
                     "batter_to_1b_m": round(d_to, 1)})

    # ── F14 1루 아웃 뒤 불필요한 송구가 없는가 ────────────────────────────
    #   사용자 지시(v210): "이미 루수에게 송구되어 1루로 출루하던 주자가 아웃됐다면 …
    #   포수에게 송구할 필요도 없음. 다만 2, 3루에 주자가 있을 경우에는 주자가 있던
    #   가장 높은 루 +1루까지 송구."
    #   → 2·3루가 비어 있던 땅볼 아웃 뒤에는 공이 포수 근처로 가지 않아야 한다.
    #   ⚠ marks 는 floatText 를 기록한다(v210 부터 중계 로그도). 1루에서의 아웃 선언은
    #     연출이 띄우는 **정확히 '아웃!'** 이다 — 뜬공은 '플라이 아웃!', 삼진은 '삼진 아웃!',
    #     태그업은 '태그업 아웃!' 로 구분된다. 중계 문구("내야 땅볼로 처리!")로 찾으면
    #     안 된다 — v210 초안이 그렇게 썼다가 표본 0 으로 조용히 통과했다.
    for mk in marks:
        v = (mk.get("v") or "").strip()
        if mk.get("k") not in (None, "float"):
            continue
        if v != "아웃!":
            continue
        t0 = mk["t"]
        if not F or t0 + BALL_HOME_MS > F[-1]["t"]:
            continue
        # 그 시점에 2·3루에 주자가 있었는지 — 있으면 마무리 송구가 정상이다
        had_23 = False
        for f in F:
            if f["t"] > t0:
                break
            if f["t"] < t0 - 2500:
                continue
            if f["a"].get("r1") or f["a"].get("r2"):
                had_23 = True
        if had_23:
            continue
        # ⚠ v213: 아웃 선언 순간에 공이 **이미** 포수 손에 있었으면 판정 대상이 아니다.
        #   번트 파울플라이·포수 앞 번트처럼 포수가 직접 처리한 아웃이 그렇다.
        #   이 검사는 '아웃 뒤에 공을 포수까지 **돌렸는가**' 를 묻는다 — 아무것도
        #   이동하지 않았다면 '돌렸다' 가 성립하지 않는다(실측 오탐 1건, ctx '번트 실패!').
        _at0 = None
        for f in F:
            if f["t"] >= t0:
                _at0 = f
                break
        if _at0:
            _b0, _c0 = _at0.get("ball"), _at0["a"].get("catcher")
            if _b0 and _c0 and metres(_b0["x"] - _c0["x"], _b0["y"] - _c0["y"]) < BALL_HOME_M:
                continue
        # ⚠ v213: 창을 **다음 투구 전까지**로 자른다. 투구는 포수 미트에서 끝나므로,
        #   4000 ms 고정 창은 v213 템포에서 다음 투구를 삼켜 언제나 '공이 포수에게 왔다'
        #   가 된다(실측: '번트 실패!' 뒤 1루 아웃에서 300초 2회 연속 재현).
        #   이 검사가 묻는 것은 '아웃 뒤 의례적인 귀구를 했는가' 이지
        #   '다음 투구가 있었는가' 가 아니다.
        # ⚠ v213 2차: 카운트 중계는 투구가 **미트에 꽂힌 뒤** 찍힌다. 그 시각으로 자르면
        #   다음 투구 전체가 여전히 창 안에 들어온다. 프레임 로그의 pitching 전이
        #   (false→true)를 쓴다 — F13 이 같은 이유로 쓰는 기준이다.
        _nextPitch = None
        for _a2, _b2 in zip(F, F[1:]):
            if _a2["t"] < t0 + 200:
                continue
            if _b2["pitching"] and not _a2["pitching"]:
                _nextPitch = _b2["t"]
                break
        _end = t0 + BALL_HOME_MS
        _cut = "4s"
        if _nextPitch is not None and _nextPitch < _end:
            _end = _nextPitch
            _cut = "pitch"
        # ⚠ v234 [검출기 교정 — 다음 플레이가 창에 들어와 주어가 바뀐다] 다음 플레이는 투구로만 시작하지 않는다.
        #   **도루 차례**(04-engine handleSteal)는 투구 없이 시작해, 연출이 공을 홈플레이트에 놓고
        #   포수가 집어 던진다(06-render animateSteal → placeBallAtPlate → throwFrom 의 이음새가 공을 포수 손으로).
        #   번트·땅볼 아웃으로 주자가 2루에 남으면 다음 차례가 곧바로 3루 도루일 수 있고, 그 포수 동작이
        #   이 창(4초) 안에 들어와 '아웃 뒤 포수 귀구' 로 찍혔다. 그때 아웃의 귀구는 이미 +1.0초에 **투수** 손에서
        #   끝나 있었다(지시 그대로). 강제 재현(1루타 → 희생번트 → 3루 도루) 4/4 — 공 (274,337~338) ·
        #   포수 (274,343.4) · 아웃 뒤 3.4~3.6초 · 창 4000 — v233 첫 게이트 뒤 재실행 1회의 실패와 같은 서명이다.
        #   → 창은 '다음 플레이가 시작될 때까지' 다: 다음 투구 또는 도루 사인 중계 중 이른 것.
        #   (중계 문구가 바뀌면 이 절단만 사라져 예전처럼 **더 많이** 운다 — 눈이 멀지는 않는다.)
        for _mk in marks:
            if (_mk.get("k") == "comm" and t0 + 200 <= _mk["t"] < _end
                    and "도루 사인" in (_mk.get("v") or "")):
                _end = _mk["t"]
                _cut = "steal"
                break
        if _end <= t0:
            continue
        seen["F14_needless_throw_home"] += 1
        for f in F:
            if not (t0 <= f["t"] <= _end):
                continue
            b, c = f.get("ball"), f["a"].get("catcher")
            if b and c and metres(b["x"] - c["x"], b["y"] - c["y"]) < BALL_HOME_M:
                _c14 = [m["v"][:26] for m in marks if 0 <= t0 - m["t"] <= 4000][-3:]
                # v214: 좌표 없이는 어느 경로인지 못 찾는다 — 공/포수 자리와 창 길이를 함께 적는다.
                V["F14_needless_throw_home"].append(
                    {"t": t0, "play": v[:40], "ctx": _c14,
                     "at": round(f["t"] - t0), "win": round(_end - t0), "cut": _cut,
                     "ball": [round(b["x"], 1), round(b["y"], 1)],
                     "cat": [round(c["x"], 1), round(c["y"], 1)],
                     "near": {s2: round(metres(A2["x"] - b["x"], A2["y"] - b["y"]), 1)
                              for s2, A2 in f["a"].items() if not is_runner_slot(s2)}})
                break

    # ── F15 득점 주자가 홈을 밟고 곧바로 사라지는가 ────────────────────────
    #   사용자 지시(v210): "홈을 밟은 주자는 경기장 끝까지 달리지 말고 홈을 밟자마자
    #   작은 폭죽효과와 함께 그대로 사라질 것."
    #   → 주자 슬롯이 홈을 밟은(HOME_TOUCH_M 이내) 뒤 그 자리에서 멀어지면 안 된다.
    HOME_TOUCH_M = 2.2
    HOME_WALK_M = 4.5          # 이보다 더 멀어지면 '걸어 나간 것'
    LEFT_PLATE_M = 6.0         # v227: 이만큼 떠났다 돌아와야 '홈을 밟은 것'(타석의 흔들림은 아니다)
    _home = geo["plate"]
    for slot in set(k for f in F for k in f["a"]):
        if not is_runner_slot(slot):
            continue
        touched_at = None
        touched_name = None
        _f15_prev = None          # 직전 프레임의 홈 거리 — 안으로 들어왔는지 판정용
        _f15_left = False         # v227: 이 슬롯의 이 사람이 홈에서 LEFT_PLATE_M 넘게 떠난 적이 있는가
        _f15_name = None
        for f in F:
            A = f["a"].get(slot)
            if not A:
                # 사라졌다 = 홈에서 소멸한 것(정상). 무장을 푼다.
                touched_at = None; _f15_prev = None; _f15_left = False
                continue
            if A.get("name") != _f15_name:
                _f15_name = A.get("name"); _f15_left = False
            # v211 [검출기 자체 결함 교정] 슬롯은 **재사용된다.** 득점한 주자가 사라진 뒤
            #   같은 r2 슬롯에 3루의 다른 주자가 들어오면, 무장된 touched_at 이 그 주자를
            #   '홈을 밟고 28.3 m 를 걸어 나갔다' 로 읽었다(실측 1건이 정확히 그 모양이었다).
            #   ⓐ 슬롯이 화면에서 사라지면 = 제대로 소멸한 것이므로 무장을 푼다.
            #   ⓑ 이름이 바뀌면 다른 사람이다.
            if touched_at is not None and A.get("name") != touched_name:
                touched_at = None
            d = metres(A["x"] - _home["x"], A["y"] - _home["y"])
            _prev_d, _f15_prev = _f15_prev, d
            if d > LEFT_PLATE_M: _f15_left = True
            if touched_at is None:
                #  ⚠ v215 [검출기 교정] **타석에 선 타자는 홈을 밟은 주자가 아니다.**
                #    v215 가 지시 ① 로 타자를 포수 쪽으로 당기면서(BOX_X_M 1.55 m ·
                #    BOX_Y_M 1.05 m) 타석이 홈에서 1.87 m 가 됐다 — HOME_TOUCH_M(2.2) 안이다.
                #    그래서 타석에 서 있는 것만으로 '홈을 밟았다' 로 무장되고, 1루로 달리면
                #    '밟고 걸어 나갔다' 가 된다(실측 10~12건, 표본이 5 → 64 로 뛰었다).
                #    F9 와 같은 방식으로 타석·워크업 상태를 제외한다.
                #  ⚠ v215 [검출기 2차 교정] ab/wu 제외만으로는 부족했다 — 제품은 타자가
                #    달리기 시작하는 프레임에 `_atBat=false` 로 내린다(06-render:3827).
                #    그 순간 타자는 아직 타석(홈에서 1.87 m)에 있어 곧바로 무장된다
                #    (실측 14건, 전부 slot="batter" · ms_after_touch≈450 · from_home 4.6~4.9).
                #    '홈을 밟았다' 는 **바깥에서 안으로 들어온 것**이다. 안에서 출발해
                #    밖으로 나가는 것(타석 → 1루)은 밟은 것이 아니다.
                #  ⚠ v227 [검출기 3차 교정] 18차 지시("타자를 2px만 바깥으로")로 타석이 홈에서 1.87 → 2.22 m 가 되어 HOME_TOUCH_M(2.2) **바로 밖**에
                #    놓였다. 타석 자세의 미세한 흔들림이 2.2 m 선을 안으로 넘나들어 '바깥에서 안으로' 조건이 성립하고, 1루로 달리면 '밟고 걸어 나갔다' 가
                #    됐다(실측 12건, 전부 slot="batter" · ms_after_touch≈350 · from_home 4.6~4.8). 홈을 밟는 것은 **베이스를 돌고 돌아온 사람**이다 —
                #    이 슬롯의 이 사람이 홈에서 LEFT_PLATE_M(6 m) 넘게 떠난 적이 있을 때만 접촉으로 센다. 대조 FEEL_NEGCTRL=5 가 진짜 '걸어 나감'에서 운다.
                if d < HOME_TOUCH_M and _prev_d is not None and _prev_d >= HOME_TOUCH_M and _f15_left:
                    touched_at = (f["t"], A["x"], A["y"])
                    touched_name = A.get("name")
                    seen["F15_home_runner_walks_off"] += 1
            else:
                if f["t"] - touched_at[0] > 1600:
                    touched_at = None
                    continue
                if d > HOME_WALK_M:
                    V["F15_home_runner_walks_off"].append(
                        {"t": touched_at[0], "slot": slot, "name": A.get("name"),
                         "ms_after_touch": f["t"] - touched_at[0],
                         "from_home_m": round(d, 1)})
                    touched_at = None

    # ── F16 점수판이 홈 접촉과 같은 순간에 올라가는가 ─────────────────────
    #   사용자 지시(v210): "점수 카운트 표시는 주자가 홈을 밟음과 동시에 나올 것."
    #   → 점수판 숫자가 바뀐 프레임 기준 ±SCORE_SYNC_MS 안에, 홈을 밟은 주자가 있어야 한다.
    SCORE_SYNC_MS = 700
    #  ⚠ v234 [진단만 — 판정은 그대로]: v233 첫 게이트가 이 검사 1건(`{"t": 62282}`)으로 멈췄는데 상세가 시각뿐이라
    #    어느 득점 경로인지 알 수 없었다. 120초 판 14회(득점 39건) · 강제 득점 시퀀스 3회(85건)에서 재현되지 않았다.
    #    그래서 다음에 울리면 **기록만 보고** 경로를 찾을 수 있게 상세를 남긴다: 점수 전후 · ±2.5초 안 가장 가까운
    #    주자(슬롯 · 거리 · 시각) · 홈 위 주자 프레임까지의 시간 차 · 직전 중계. 통과 표본의 최대 시간 차도 찍는다
    #    — 지금 알려진 최대는 홈스틸(점수판을 scoreAtHome 이 아니라 도루 처리 뒤 엔진이 올린다, 약 390 ms)이다.
    _F16_LOOK_MS = 2500
    _score_changes = []
    for a, b in zip(F, F[1:]):
        if a.get("score") and b.get("score") and a["score"] != b["score"]:
            _score_changes.append((b["t"], a["score"], b["score"]))
    seen["F16_score_not_at_home"] = len(_score_changes)
    _f16_gap_max = 0
    for t0, _s_from, _s_to in _score_changes:
        _touch_dt = None                  # 홈 위(HOME_TOUCH_M 안) 주자 프레임 중 점수판 변화에 가장 가까운 것의 시간 차
        _nearest = (1e9, None, None)      # (거리 m, 슬롯, 시간 차) — 위반 상세용
        for f in F:
            _dt = f["t"] - t0
            if abs(_dt) > _F16_LOOK_MS:
                continue
            for slot, A in f["a"].items():
                if not is_runner_slot(slot):
                    continue
                _dm = metres(A["x"] - _home["x"], A["y"] - _home["y"])
                if _dm < _nearest[0]:
                    _nearest = (_dm, slot, _dt)
                if _dm < HOME_TOUCH_M and (_touch_dt is None or abs(_dt) < abs(_touch_dt)):
                    _touch_dt = _dt
        near = _touch_dt is not None and abs(_touch_dt) <= SCORE_SYNC_MS   # 예전 판정과 같은 뜻(±700 안 한 프레임)
        if near:
            _f16_gap_max = max(_f16_gap_max, abs(_touch_dt))
        else:
            V["F16_score_not_at_home"].append(
                {"t": t0, "score": [_s_from, _s_to],
                 "touch_dt_ms": _touch_dt,
                 "nearest": {"slot": _nearest[1], "m": round(_nearest[0], 1) if _nearest[1] else None,
                             "dt_ms": _nearest[2]},
                 "ctx": [m["v"][:30] for m in marks if -3000 <= m["t"] - t0 <= 300][-4:]})

    # ══ v211: 2026-09-23 영상검토에서 나온 어색함을 불변식으로 적는다 ═══════════
    #   원칙(v209~v210에서 반복 확인): **화면에 나타나는 것**으로 판정한다.
    #   좌표·플래그·배율이 아니라, 보는 사람이 실제로 보게 되는 상태를 잰다.

    # ── F17 판정 텍스트는 한 자리에 하나다 ────────────────────────────────
    #   [영상검토 ⑥] "플라이아웃이 2개 중복표시되는 문제".
    #   실측(v211 probe): ('삼진 아웃!','스트라이크') 가 115프레임 동시 표시. 같은 텍스트가
    #   두 번 뜬 게 아니라 **서로 다른 판정 텍스트 두 개가 같은 통로에서 겹쳐** 올라갔다.
    #   drawFloats 는 중앙정렬이라 x 가 가까우면 글자가 반드시 겹친다.
    #  ⚠ v215 [검출기 교정] 이 검사는 **x 만** 봤다. 제품의 겹침 회피는 x·y 를 **둘 다**
    #    본다(FLOAT_LANE_U 30 · FLOAT_LANE_V 40). 그래서 세로로 한참 떨어진 두 글자도
    #    x 만 가까우면 '겹쳤다' 가 됐다 — v215 가 실책 텍스트를 야수 위(필드 전역)에
    #    띄우면서 그 오탐이 실제로 드러났다.
    #    그리고 통로 폭은 **글자 수와 크기에 비례**한다. '아웃!'(3글자)과
    #    '바운드 처리 미스'(8글자·0.62배)의 폭이 같을 수 없다 — 제품과 같은 식을 쓴다.
    FLOAT_LANE_U = 30.0        # 제품의 FLOAT_LANE_U 와 같은 값
    FLOAT_LANE_V = 40.0        # 제품의 FLOAT_LANE_V 와 같은 값
    def _lane_u(o):
        return FLOAT_LANE_U * max(1.0, len(o.get("v") or "")/3.0) * (o.get("sc") or 1.0)
    def _lane_v(o):
        return FLOAT_LANE_V * (o.get("sc") or 1.0)
    for f in F:
        fl = f.get("fl") or []
        # 표본은 '**겹칠 수 있었던** 프레임' = 판정 텍스트가 둘 이상 떠 있던 프레임이다.
        # 1개짜리 프레임을 표본에 넣으면 표본 수가 부풀어, 검출기가 눈이 멀어도 티가 안 난다.
        if len(fl) >= 2:
            seen["F17_floats_overlap"] += 1
        for i in range(len(fl)):
            for j in range(i + 1, len(fl)):
                if (abs(fl[i]["x"] - fl[j]["x"]) < max(_lane_u(fl[i]), _lane_u(fl[j]))
                        and abs(fl[i].get("y", 0) - fl[j].get("y", 0))
                            < max(_lane_v(fl[i]), _lane_v(fl[j]))):
                    hit("F17_floats_overlap",
                        {"t": f["t"], "a": fl[i]["v"][:14], "b": fl[j]["v"][:14],
                         "dx": round(abs(fl[i]["x"] - fl[j]["x"]), 1)},
                        "float")
                    break
            else:
                continue
            break
        else:
            miss("F17_floats_overlap", "float")

    # ── F18 포수가 정지 자세로 오래 미끄러지지 않는다 ─────────────────────
    #   [영상검토 ⑨] "포수가 공을 주우러 가는데 말이 안 되게 느리게 부자연스러운 모션으로 감"
    #   [영상검토 ①] "포수가 앉은 채로 미묘하게 움직임"
    #   포수는 달리기 원화가 없어 **어떤 속도로도 서 있는/앉은 자세로 그려진다**(known_asset_gaps).
    #   그래서 문제는 '얼마나 빠른가' 가 아니라 **'얼마나 오래 미끄러지는가'** 다.
    #   F2b 가 속도를 보고, F18 이 지속시간을 본다 — 둘은 쌍이다.
    CATCHER_GLIDE_MAX_MS = 1400      # 제품 상한 CATCHER_MAX_MOVE_MS + 연속 이동 여유
    #  ⚠ v234: 위 주석은 상한이 900 일 때 적혔다 — v211 부터 1100 이라 여유는 300 ms 다. 문턱은 그대로 둔다:
    #    v226·v227·v233 게이트를 세운 서명 {1416~1433 ms · 9.2 m · 6.5 m/s} 은 전부 **희생플라이 홈 송구**에서
    #    포수를 홈 앞 비켜선 자리로 9.2 m 내보냈다가 되돌린 제품 경로였다(06-render animateFlyOut, v234 에서 고침).
    #    문턱을 올렸다면 그 결함을 덮었을 것이다.
    CATCHER_GLIDE_EPS_M = 0.01       # 프레임당 이 이상이면 '움직이는 중'
    _gl_t0 = None
    _gl_m = 0.0
    for a, b in zip(F, F[1:]):
        A, B = a["a"].get("catcher"), b["a"].get("catcher")
        if not A or not B:
            _gl_t0 = None
            continue
        d = metres(B["x"] - A["x"], B["y"] - A["y"])
        if d > CATCHER_GLIDE_EPS_M:
            if _gl_t0 is None:
                _gl_t0 = a["t"]
                _gl_m = 0.0
                seen["F18_catcher_long_glide"] += 1
            _gl_m += d
        elif _gl_t0 is not None:
            dur = a["t"] - _gl_t0
            if dur > CATCHER_GLIDE_MAX_MS:
                V["F18_catcher_long_glide"].append(
                    {"t": _gl_t0, "ms": dur, "m": round(_gl_m, 1),
                     "mps": round(_gl_m / max(dur / 1000.0, 1e-6), 1)})
            _gl_t0 = None

    # ── F19 포수 없이 투구가 시작되지 않는다 ──────────────────────────────
    #   [영상검토 ⑩] "심지어 포수가 없는데도 다음 투구가 진행됨".
    #   투구 동작이 **시작되는 프레임**에서 포수가 정위치에서 얼마나 떨어져 있는지 본다.
    CATCHER_HOME_MAX_M = 2.0
    _fhc = geo["fhc"]
    for a, b in zip(F, F[1:]):
        if a.get("pitching") or not b.get("pitching"):
            continue                       # 투구 시작 에지만 본다
        C = b["a"].get("catcher")
        seen["F19_pitch_without_catcher"] += 1
        if not C:
            V["F19_pitch_without_catcher"].append({"t": b["t"], "why": "포수가 화면에 없음"})
            continue
        off = metres(C["x"] - _fhc["x"], C["y"] - _fhc["y"])
        if off > CATCHER_HOME_MAX_M:
            V["F19_pitch_without_catcher"].append(
                {"t": b["t"], "off_home_m": round(off, 1)})

    # ── F20 베이스로 간 송구에는 받을 사람이 있다 ─────────────────────────
    #   [영상검토 ⑦] "수비수가 아무도 없는 2루에 공을 송구함".
    #   공이 베이스 위(±BASE_NEAR_M)에 **멈춰 있는** 프레임에서, 그 베이스를 맡을 만한
    #   야수가 근처에 없으면 빈 베이스에 떨어진 것이다.
    # ── 실책 구간은 F20·F21 의 전제가 성립하지 않는다 ─────────────────────
    #   실책이란 곧 **공이 베이스에 갔는데 아무도 처리하지 못했다** 는 뜻이다.
    #   · F20('받을 야수가 없다')은 실책의 정의 그 자체를 위반으로 찍는다.
    #   · F21('세이프 주자보다 송구가 먼저')도 마찬가지다 — 송구는 먼저 닿았고,
    #     잡지 못해서 주자가 산 것이다. 그것이 실책이다.
    #   두 검사 모두 아웃 선언을 이미 예외로 두고 있다. 실책도 같은 이유로 예외다.
    ERR_WORDS = ("실책", "약송구", "살아나갔다", "놓쳤다")
    # ⚠ v213: 3000 ms 는 v213 의 실책 복구 길이를 못 덮는다. 악송구는
    #   '공이 빠짐 → 누군가 달려가 주움 → 중계 송구 → 커버 도착' 까지 이어져
    #   화면 3~5초가 걸린다(u6 의 fumbleBeat 가 붙으면 더 길다).
    #   실측: 악송구 중계로부터 3.0~4.0초 뒤 프레임이 F21 위반으로 찍혔다.
    #   실책 구간에서는 '송구가 먼저 닿았는데 세이프' 가 곧 실책의 정의다(v212 규칙).
    ERR_GUARD_MS = 5000
    _err_ts = [m["t"] for m in marks if any(w in m["v"] for w in ERR_WORDS)]
    def _in_error(t):
        return any(abs(t - e) < ERR_GUARD_MS for e in _err_ts)

    BASE_NEAR_M = 2.2        # 공이 '베이스 위' 인 반경
    # v212: 4.0 은 **게임 자체의 기하 안쪽**이었다. 1·3루수의 정위치는 자기 베이스에서
    #   3.4 m 이므로, 공이 베이스 중심에서 조금만 벗어나도 '정위치를 지키는 코너 야수'가
    #   위반으로 찍힌다(실측 4.1 m). 사용자가 지적한 것은 2루 — 2루수·유격수가 각각
    #   7.8 m 떨어져 **아무도 없는** 경우다. 4.5 는 그 둘을 확실히 가르면서
    #   코너의 정상 스탠스를 오탐하지 않는다.
    COVER_NEAR_M = 4.5       # 이 안에 야수가 있으면 '받았다'
    # v213: '공이 베이스 위' 반경은 F21 의 BASE_NEAR_M(2.2)과 **다른 값**이어야 한다.
    #   v213 #40 이 베이스 커버를 홈→2루 축으로 _fl*0.10 = 3.9 m 비켜 세웠고,
    #   공은 잡은 사람 손에 있으므로(holdBall) 송구를 받아 든 공이 베이스에서
    #   2.4~3.9 m 에 선다. 2.2 로 두면 판정 대상이 될지 말지가 난수에 달린다
    #   (300초 3회 실측 표본: 163 · 0 · 54).
    #   위반 조건은 여전히 '공에서 4.5 m 안에 야수가 없다' 이므로, 공을 쥔 야수(0 m)도
    #   코너 야수의 정위치(자기 베이스에서 3.4 m)도 오탐이 되지 않는다.
    BALL_ON_BASE_M = 4.0

    # v211 [검출기 교정] 홈은 뺀다. PLATE 와 BASEPT.home 이 같은 점이라,
    #   **투구가 홈플레이트에 도착해 멈춰 있는 것**이 매번 '빈 베이스에 떨어진 공' 으로 잡혔다
    #   (포수 정위치는 홈에서 5.3 m 뒤다 — 제자리를 지켜도 '받을 사람 없음' 이 된다).
    #   포수가 홈에 있는지는 F19 가 정위치 기준으로 따로 본다.
    BASES = {"1": geo["b1"], "2": geo["b2"], "3": geo["b3"]}
    _f20_why = {"공 없음": 0, "아직 이동 중": 0, "베이스에서 멂": 0, "실책 구간": 0}
    _f20_closest = 1e9
    _f20_coming = 0
    # v213: 1.2초 안에 야수가 공에 닿으면 '주우러 오는 중' 이다. 60 fps 기준 72 프레임.
    RECOVER_FRAMES = 72
    for _i, (a, b) in enumerate(zip(F, F[1:])):
        bb = b.get("ball")
        if not bb:
            miss("F20_throw_to_empty_base", "ball")
            _f20_why["공 없음"] += 1
            continue
        pa = a.get("ball")
        if pa and metres(bb["x"] - pa["x"], bb["y"] - pa["y"]) > 0.05:
            miss("F20_throw_to_empty_base", "ball")     # 아직 날아가는 중
            _f20_why["아직 이동 중"] += 1
            continue
        on = None
        for nm, bp in BASES.items():
            _d = metres(bb["x"] - bp["x"], bb["y"] - bp["y"])
            if _d < _f20_closest:
                _f20_closest = _d
            if _d < BALL_ON_BASE_M:
                on = nm
                break
        if on is None:
            miss("F20_throw_to_empty_base", "ball")
            _f20_why["베이스에서 멂"] += 1
            continue
        if _in_error(b["t"]):
            miss("F20_throw_to_empty_base", "ball")
            _f20_why["실책 구간"] += 1
            continue
        seen["F20_throw_to_empty_base"] += 1
        best, bd = None, 1e9
        for slot, A in b["a"].items():
            if is_runner_slot(slot):
                continue                      # 주자는 '받는 사람' 이 아니다
            dd = metres(A["x"] - bb["x"], A["y"] - bb["y"])
            if dd < bd:
                bd, best = dd, slot
        if bd < COVER_NEAR_M:
            miss("F20_throw_to_empty_base", "ball")
            continue
        # ⚠ v213: 누군가 **주우러 오고 있으면** 그 공은 처리되는 중이다.
        #   u6 의 fumbleBeat(공이 손에서 튀어 구르고 야수가 달려가 줍는다)는 중계 문구를
        #   남기지 않아 _in_error 가 볼 수 없다. 플래그를 새로 만들지 말고 **화면으로** 본다.
        _coming = False
        for c in F[_i + 1: _i + 1 + RECOVER_FRAMES]:
            cb = c.get("ball")
            if not cb:
                break
            for slot, A in c["a"].items():
                if is_runner_slot(slot):
                    continue
                if metres(A["x"] - cb["x"], A["y"] - cb["y"]) < COVER_NEAR_M:
                    _coming = True
                    break
            if _coming:
                break
        if _coming:
            miss("F20_throw_to_empty_base", "ball")
            _f20_coming += 1
            continue
        hit("F20_throw_to_empty_base",
            {"t": b["t"], "base": on, "nearest": best, "nearest_m": round(bd, 1)}, "ball")

    if seen["F20_throw_to_empty_base"] == 0:
        blind["F20_throw_to_empty_base"] = (
            "정지한 공이 베이스 문턱 %.1f m 안에 들어온 프레임이 없었다"
            "(가장 가까웠던 거리 %.1f m). 제외 내역 — %s"
            % (BALL_ON_BASE_M, _f20_closest if _f20_closest < 1e8 else -1,
               " · ".join("%s %d" % (k, v) for k, v in _f20_why.items() if v)))

    # ── F21 세이프로 판정된 주자보다 송구가 먼저 베이스에 닿지 않는다 ─────
    #   [영상검토 ④] "루수가 공을 잡고 베이스에 있는데도 주자가 루 끝까지 달려 안타처리".
    #   공이 베이스에 자리 잡은 뒤 SAFE_GAP_MS 넘게 지나서야 주자가 그 베이스에 도착했고,
    #   그 사이 아웃 선언이 없었다면 — 화면은 아웃인데 결과는 세이프다.
    SAFE_GAP_MS = 400
    # ⚠ v237: 3루타의 채우기 박자 '높은 송구'가 3루 커버에게 넘어가 공이 타자주자보다 먼저 3루 옆에 놓이던 것을 이 검사가 잡았다
    #   (강제 3루타 58판 중 8판 · v235 게이트 자연 1건 849 ms). 제품은 fillKeepFor 금지 구역으로 막고(결정적 검사 verify_v227 ③ⓔ),
    #   대조 FEEL_NEGCTRL=8 이 그 그림을 되살려 이 검사가 우는지 본다.
    # ⚠ v213: '협살 / 귀루 실패' 가 빠져 있었다. animateStealCaught 의 런다운 아웃은
    #   `협살에 걸렸다 — 귀루 실패!` 로 뜬다 — 아웃 선언인데 목록에 없어,
    #   정상적인 아웃 장면이 '세이프인데 송구가 먼저' 로 잡혔다(실측 1건).
    OUT_WORDS = ("아웃", "병살", "삼중살", "도루 실패", "협살", "귀루 실패")
    _out_ts = [m["t"] for m in marks if any(w in m["v"] for w in OUT_WORDS)]
    #   ⚠ v211 [검출기 자체 결함 교정] 첫 판에서는 '베이스 근처에 주자가 있다' 로만 봐서,
    #     **이미 그 루에 서 있던 주자**(2루주자 r1 등)를 매번 '도착했다' 로 셌다.
    #     4건 전부가 그 오탐이었다(전부 ball_first_by_ms=417 로 같은 값). 도착은
    #     '공이 놓였을 때는 멀리 있었는데, 그 뒤 들어왔다' 여야 한다.
    for nm, bp in (("1", geo["b1"]), ("2", geo["b2"]), ("3", geo["b3"])):
        ball_at = None
        away = set()          # 공이 놓인 시점에 베이스에서 떨어져 있던 슬롯
        done = set()          # 이미 보고한 슬롯(한 에피소드당 1건)
        for f in F:
            bb = f.get("ball")
            # ⚠ v215: 이 반경이 **게임 자체의 기하 안쪽**이었다(QA 규칙 7).
            #   v213 #40 이 베이스 커버를 홈→2루 축으로 _fl*0.10 = 3.879 m 비켜 세웠고,
            #   공은 잡은 사람 손에 있으므로(holdBall) 송구를 받아 든 공은 베이스에서
            #   2.4~3.9 m 에 선다. BASE_NEAR_M(2.2)로는 **그 장면이 아예 무장되지 않는다** —
            #   F21 을 만든 동기가 바로 "루수가 공을 잡고 베이스에 있는데 세이프"(v211 영상검토 ④)인데,
            #   정작 그 상황을 놓치고 있었다. F20 은 v213 에서 같은 이유로 4.0 으로 옮겼다.
            on_base = bool(bb) and metres(bb["x"] - bp["x"], bb["y"] - bp["y"]) < BALL_ON_BASE_M
            if on_base and ball_at is None:
                ball_at = f["t"]
                done = set()
                away = {slot for slot, A in f["a"].items()
                        if is_runner_slot(slot)
                        and metres(A["x"] - bp["x"], A["y"] - bp["y"]) >= BASE_NEAR_M * 2}
                seen["F21_throw_beats_safe_runner"] += 1
            elif ball_at is not None and (not on_base or f["t"] - ball_at > 4000):
                ball_at = None
                away = set()
            if ball_at is None or f["t"] - ball_at <= SAFE_GAP_MS:
                continue
            for slot in list(away):
                A = f["a"].get(slot)
                if not A or slot in done:
                    continue
                if metres(A["x"] - bp["x"], A["y"] - bp["y"]) >= BASE_NEAR_M:
                    continue
                # 이 도착 전후 1.2초 안에 아웃이 선언됐으면 정상(아웃 장면)이다
                if any(abs(o - f["t"]) < 1200 for o in _out_ts):
                    done.add(slot)
                    continue
                if _in_error(f["t"]):      # 실책: 송구는 먼저 닿았고 잡지 못한 것이다
                    done.add(slot)
                    continue
                done.add(slot)
                # v213: 어느 연출인지 바로 지목할 수 있게 직전 중계/플로트를 함께 적는다.
                _ctx = [m["v"][:26] for m in marks if 0 <= f["t"] - m["t"] <= 4000][-3:]
                _near = None
                _bd = 1e9
                for _sl, _A in f["a"].items():
                    if is_runner_slot(_sl):
                        continue
                    _dd = metres(_A["x"] - bp["x"], _A["y"] - bp["y"])
                    if _dd < _bd:
                        _bd, _near = _dd, _sl
                V["F21_throw_beats_safe_runner"].append(
                    {"t": f["t"], "base": nm, "slot": slot,
                     "ball_first_by_ms": f["t"] - ball_at,
                     "cover": f"{_near}({_bd:.1f}m)" if _near else "?",
                     "ctx": _ctx})

    # ── F22 는 **런타임에서 걷어냈다** ───────────────────────────────────
    #   1차 구현은 '클립군이 바뀌는데 그려진 몸이 튄다' 를 잡으려 했으나 두 가지가 틀렸다.
    #     ⓐ 클립군이 바뀌면 **자세가 바뀌는 것이 정상**이다 — 투수가 투구를 마치고 서고(3.0 px),
    #        타자가 입장 자세에서 타격 자세로 바뀌는 것(9.5 px)까지 전부 잡아 667 표본 중 338건을
    #        위반으로 찍었다. 그건 결함이 아니라 애니메이션이다.
    #     ⓑ 쓸 수 있는 런타임 값(잉크 박스 중심)이 **보정 기준(몸 알파 중심)과 다른 양**이다.
    #        잉크 박스는 뻗은 미트·배트를 포함해 몸 중심과 최대 4 px 어긋난다(v209 에서
    #        크기 판정에 잉크 박스를 쓸 수 없다고 적은 것과 같은 이유).
    #   → 시트 등록 오차는 **원화를 직접 재는** 것이 맞다: verify/sprite_registration.py
    #     (PIL 로 알파 가중 중심을 재고, 같은 자세를 그린 클립 쌍이 1 px 안에 맞는지 본다)

    # ── F22 공은 스스로 야수에게 오지 않는다 ──────────────────────────────
    #   [사용자 지적 2026-09-23] "외야에 떨어진 공이 아무도 안 주웠는데 스스로 수비수에게 오는 오류".
    #   판정: 공이 크게 이동해 어떤 야수의 손에 들어갔는데,
    #     ⓐ 출발 지점에는 아무도 없었고(= 던진 사람이 없다) — 이것이 '스스로' 의 정의다
    #     ⓑ 도착한 야수는 그 사이 움직이지 않았다(= 주우러 간 것도 아니다)
    #   던진 공은 출발 지점에 던진 사람이 서 있으므로 ⓐ 에서 자동으로 제외된다.
    #   타구도 마찬가지로 출발점(홈플레이트)에 타자가 있다.
    BALL_HAND_M = 3.0        # 제품의 BALL_PICKUP_M 과 같은 값
    SELF_MOVE_M = 5.0        # 이보다 멀리서 손에 들어오면 '스스로 왔다'
    FIELDER_STILL_M = 1.0    # 그 사이 이 정도도 안 움직였으면 가만히 있은 것
    _defs = [k for k in set(k for f in F for k in f["a"]) if not is_runner_slot(k)]
    STILL_STEP_M = 0.05      # 한 프레임에 이보다 덜 움직이면 멈춰 있는 것
    #  ⚠ v215 [검출기 결함 교정] 예전 판정은 **산술적으로 성립할 수 없었다.**
    #    holder 를 '도착 프레임에서 공과 3 m 이내' 로 고른 뒤
    #    `came(= |공 − holder 옛자리|) > 5.0` 과 `moved < 1.0` 을 동시에 요구했는데,
    #    came ≤ 3.0 + moved < 4.0 이라 5.0 을 넘을 수 없다.
    #    표본은 판마다 220~250건 쌓였지만 **보고는 한 번도 가능하지 않았다** —
    #    v212·v213·v214 의 QA 리포트가 그 PASS 를 증거로 적었다.
    #    공이 멀리서 오는 것은 **여러 프레임에 걸친 사건**이다. 사건 단위로 본다:
    #      공이 멈춰 있다 → 움직인다 → 어느 야수 손에서 멈춘다.
    _ep0 = None          # 움직이기 직전 마지막 정지 프레임
    _epSeam = False      # 그 사건이 '집어 드는 동작' 으로 표시됐는가
    #  ⚠ v215 [2차 교정] 이음새 거리는 **이음새 프레임 구간에서만** 재야 한다.
    #    throwFrom 은 `이음새 arc → 곧바로 송구 arc` 를 이어 붙인다(06-render.js:2387).
    #    그 사이에 공이 멈추지 않으므로 **한 사건**이고, 사건 전체 거리를 이음새로 청구하면
    #    정상 송구가 매번 걸린다 — 실측 오탐: 36.3 m / 439 ms = 화면 82.7 m/s(이음새 설계
    #    속도는 7~14 m/s 다), 5.6 m / 123 ms = 45.5 m/s. 둘 다 송구였다.
    _seamP0 = None       # 이음새가 시작된 지점
    _seamP1 = None       # 이음새가 끝난 지점
    _seamF0 = None       # 그 프레임들 — 이음새가 **누구에게** 공을 데려다 놓았는지 보려면 필요하다
    _seamF1 = None
    for a, b in zip(F, F[1:]):
        ba, bb = a.get("ball"), b.get("ball")
        if not ba or not bb:
            _ep0 = None; _seamP0 = _seamP1 = None; _seamF0 = _seamF1 = None
            continue
        step = metres(bb["x"] - ba["x"], bb["y"] - ba["y"])
        if step > 25:                      # 좌표 대입 — F12 소관
            _ep0 = None; _seamP0 = _seamP1 = None; _seamF0 = _seamF1 = None
            continue
        if step >= STILL_STEP_M:           # 이동 중
            if _ep0 is None:
                _ep0 = a                   # 여기서부터 날아가기 시작했다
                _epSeam = False
                _seamP0 = _seamP1 = None; _seamF0 = _seamF1 = None
            #  ⚠ v215: 제품이 '이것은 송구가 아니라 **집어 드는 동작**' 이라고 스스로
            #    선언하는 구간이 있다(ballArc 의 seam — v213 에서 motion_contract 를 위해 넣었다).
            #    그 구간은 누군가 공을 거두는 중이므로 '스스로 왔다' 가 아니다.
            #    ⓐ 이음새가 **너무 빠른 것**(v212 의 15 m / 90 ms = 화면 167 m/s)은
            #      motion_contract 의 ball-seam 밴드(설계 5~18 m/s)가 상한으로 잡는다.
            #    ⓑ 여기서는 '아무도 손대지 않았는데 왔는가' 만 본다. 역할을 나눈다.
            if (bb.get("s") or ba.get("s")):
                _epSeam = True
                if _seamP0 is None:
                    _seamP0 = ba; _seamF0 = a
                _seamP1 = bb; _seamF1 = b
            continue
        # ── 여기부터 공이 멈췄다. 사건이 열려 있었으면 닫는다 ──────────────
        if _ep0 is None:
            continue
        start, end = _ep0, b
        _ep0 = None
        p0, p1 = start["ball"], end["ball"]
        holder = None
        for slot in _defs:
            A = end["a"].get(slot)
            if A and metres(A["x"] - p1["x"], A["y"] - p1["y"]) <= BALL_HAND_M:
                holder = slot
                break
        if not holder:
            continue                       # 손에 들어가지 않았으면 이 검사의 대상이 아니다
        seen["F22_ball_comes_by_itself"] += 1
        travelled = metres(p1["x"] - p0["x"], p1["y"] - p0["y"])
        # 던진 사람 — 출발점에 누군가 서 있었는가(주자 포함: 주자가 건드릴 수도 있다)
        thrower = any(start["a"].get(s) and
                      metres(start["a"][s]["x"] - p0["x"], start["a"][s]["y"] - p0["y"]) <= BALL_HAND_M
                      for s in set(start["a"]))
        # 주우러 간 사람 — holder 가 그 사이 실제로 움직였는가
        H0, H1 = start["a"].get(holder), end["a"].get(holder)
        moved = metres(H1["x"] - H0["x"], H1["y"] - H0["y"]) if (H0 and H1) else 99.0
        #  ⚠ v215: '집어 드는 동작'(seam)은 그 자체로 면죄부가 아니다 —
        #    v212 의 결함이 바로 **seam 이었다**(throwFrom 이음새가 15 m 를 90 ms 에 끌어왔다).
        #    제품 자신이 그 자리에 이렇게 적어 두었다:
        #      "먼 거리에서 이 분기가 도는 것 자체가 결함이다(fetchBallIfLoose 가 본래 해답)".
        #    그 계약을 그대로 검사로 만든다 — 이음새는 **집어 들 수 있는 거리**(3 m) 안이어야 한다.
        #    그보다 멀면 아무도 주우러 가지 않았다는 뜻이다.
        if _epSeam:
            #  ⚠ v215 [3차 교정] 물음은 '이음새가 얼마나 길었나' 가 아니라
            #    **'공이 손이 닿지 않는 곳에서 출발했는데, 아무도 가지러 가지 않았나'** 다.
            #    거리만 보면 v214 의 bobble/숏홉 비트가 걸린다 — 공이 야수 **글러브에서
            #    튕겨 나가** 3~4 m 밖에 멎는 연출이라 출발점은 이미 그의 손이었다
            #    (실측 오탐: rf, 이음새 3.2 m, 출발 거리 ≈ 0).
            #
            #  ⚠⚠ v215b [4차 교정 — 주어가 틀렸다] 3차는 `holder`(= **사건이 끝난 자리**의
            #    야수)를 놓고 "그가 움직였나" 를 물었다. 그런데 제품의 throwFrom 은
            #    `이음새 호 → 송구 호` 를 **끊지 않고** 이어 붙인다(06-render.js:2387).
            #    공이 중간에 멈추지 않으니 둘은 **한 사건**이고, 그 사건의 끝은 송구를
            #    **받는 사람**(대개 포수)이다. 포수는 홈에 서서 받는 것이 정상인데
            #    d0(= 포수와 이음새 출발점의 거리)는 당연히 멀고 moved 는 0 이다 —
            #    즉 **이음새가 붙은 모든 송구가 위반으로 찍힌다.**
            #    실측 오탐(120초 판에서 재현): to=catcher · start_gap 8~10.9 m ·
            #    fielder_moved 0.0 · episode 26.9 m / 267 ms(= 정상 송구 속도).
            #    물어야 할 사람은 **이음새가 공을 데려다 놓은 야수**다 — 그가 멀리 서서
            #    가만히 있었다면 공이 스스로 그에게 온 것이고, 그가 뛰어갔다면 정상이다.
            seam_m = (metres(_seamP1["x"] - _seamP0["x"], _seamP1["y"] - _seamP0["y"])
                      if (_seamP0 and _seamP1) else 0.0)
            recv = None
            if _seamP1 and _seamF1:
                for slot in _defs:
                    A = _seamF1["a"].get(slot)
                    if A and metres(A["x"] - _seamP1["x"], A["y"] - _seamP1["y"]) <= BALL_HAND_M:
                        recv = slot
                        break
            if recv is None or not _seamF0:
                #  이음새 끝에 아무도 없다 = 손에 들어간 것이 아니다. 이 규칙의 대상이 아니다.
                miss("F22_ball_comes_by_itself", "ball")
                continue
            R0 = _seamF0["a"].get(recv)
            R1 = _seamF1["a"].get(recv)
            d0 = (metres(R0["x"] - _seamP0["x"], R0["y"] - _seamP0["y"]) if R0 else 99.0)
            rmoved = (metres(R1["x"] - R0["x"], R1["y"] - R0["y"]) if (R0 and R1) else 99.0)
            if d0 > BALL_HAND_M and rmoved < FIELDER_STILL_M:
                hit("F22_ball_comes_by_itself",
                    {"t": end["t"], "to": recv, "end_at": holder,
                     "ms": _seamF1["t"] - _seamF0["t"],
                     "start_gap_m": round(d0, 1), "fielder_moved_m": round(rmoved, 2),
                     "seam_travelled_m": round(seam_m, 1),
                     "episode_m": round(travelled, 1), "seam": True,
                     "why": "이음새가 손이 닿지 않는 곳의 공을 데려왔는데 그 야수는 가만히 있었다"},
                    "ball")
            else:
                miss("F22_ball_comes_by_itself", "ball")
            continue
        if travelled > SELF_MOVE_M and not thrower and moved < FIELDER_STILL_M:
            hit("F22_ball_comes_by_itself",
                {"t": end["t"], "to": holder, "ms": end["t"] - start["t"],
                 "ball_travelled_m": round(travelled, 1),
                 "fielder_moved_m": round(moved, 2)}, "ball")
        else:
            miss("F22_ball_comes_by_itself", "ball")

    # ── F23 타석의 타자는 정지 화상이 아니다 ──────────────────────────────
    #   [사용자 지시 2026-09-23] "타자 타석에서 대기 시 약한 아이들링 모션을 줄 것".
    #   batter.ready 는 셀 한 장짜리 루프였다 — 투구를 기다리는 내내 완전히 정지했다.
    #   판정: 타석 대기(atBat)가 IDLE_WINDOW_MS 넘게 이어지는 구간에서 **그려진 셀이 바뀌어야** 한다.
    IDLE_WINDOW_MS = 2600     # 아이들 한 주기(1900 ms) + 여유
    _run0 = None
    _cels = set()
    for f in F:
        A = f["a"].get("batter")
        at_bat = bool(A) and A.get("ab") and not A.get("wu") and not A.get("run")
        if at_bat:
            if _run0 is None:
                _run0 = f["t"]
                _cels = set()
            _cels.add(A.get("frame"))
        elif _run0 is not None:
            if f["t"] - _run0 >= IDLE_WINDOW_MS:
                seen["F23_batter_frozen_at_plate"] += 1
                if len(_cels) < 2:
                    V["F23_batter_frozen_at_plate"].append(
                        {"t": _run0, "ms": f["t"] - _run0, "cels": sorted(x for x in _cels if x)[:3]})
            _run0 = None

    # ── F24 주자가 뛰는데 공을 쥔 야수가 멀뚱히 서 있지 않는가 ─────────────
    #   [사용자 지시 2026-09-29] "아직도 2-3루타 발생 시 공을 들고 가만히 서 있는 모습이
    #     관찰됨. 바운드 볼 캐치 미스, 오버 송구, 잡았다가 놓침 등 여러 상황을 만들고
    #     멀뚱히 서있지 말 것."
    #   [무엇으로 판정하나] 화면에 나타나는 것으로 본다(규칙 1).
    #     ⓐ 공이 멈춰 있고  ⓑ 그 공이 어느 야수의 손 안(HOLD_M)에 있고
    #     ⓒ 그 야수가 **이동도 하지 않고 그려진 셀도 바뀌지 않으며**
    #     ⓓ 그 사이 주자 중 누군가는 아직 뛰고 있다
    #   네 조건이 동시에 이어지는 구간이 '멀뚱히 서 있음' 이다.
    #   ⚠ playAct 가 도는 동안에는 셀이 바뀌므로 여기 걸리지 않는다 — 걸리는 것은
    #     클립이 끝나고 마지막 셀로 굳은 구간뿐이고, 그것이 정확히 사용자가 본 그림이다.
    HOLD_M = 2.0            # 이 안이면 그 야수가 쥔 것으로 본다
    STILL_M = 0.05          # 한 프레임 이동이 이보다 작으면 정지
    RUNNING_M = 0.12        # 주자가 이 이상 움직이면 '아직 뛰는 중'
    IDLE_HOLD_MAX_MS = 900  # 제품 예산(FILL_IDLE_MAX_MS 420) + 여유. 넘으면 정지 화면이다
    _idle0 = None
    _idleWho = None
    _f24_max = 0
    for a, b in zip(F, F[1:]):
        ba, bb = a.get("ball"), b.get("ball")
        ok = False
        who = None
        if ba and bb and metres(bb["x"] - ba["x"], bb["y"] - ba["y"]) < STILL_M:
            best, bd = None, 1e9
            for slot, A in b["a"].items():
                if is_runner_slot(slot):
                    continue
                dd = metres(A["x"] - bb["x"], A["y"] - bb["y"])
                if dd < bd:
                    bd, best = dd, slot
            if best is not None and bd < HOLD_M:
                A0, A1 = a["a"].get(best), b["a"].get(best)
                if A0 and A1 \
                   and metres(A1["x"] - A0["x"], A1["y"] - A0["y"]) < STILL_M \
                   and A0.get("clip") == A1.get("clip") and A0.get("frame") == A1.get("frame"):
                    # 주자가 아직 뛰고 있는가
                    for slot, R1 in b["a"].items():
                        if not is_runner_slot(slot):
                            continue
                        R0 = a["a"].get(slot)
                        if R0 and metres(R1["x"] - R0["x"], R1["y"] - R0["y"]) > RUNNING_M:
                            ok = True
                            who = best
                            break
        if ok:
            if _idle0 is None:
                _idle0 = a["t"]
                _idleWho = who
        elif _idle0 is not None:
            seen["F24_fielder_idle_with_ball"] += 1
            _dur = a["t"] - _idle0
            _f24_max = max(_f24_max, _dur)
            if _dur > IDLE_HOLD_MAX_MS:
                _c14 = [m["v"][:26] for m in marks if 0 <= _idle0 - m["t"] <= 4000][-2:]
                # v214: 어느 클립이 끝난 채 굳었는지 적는다 — 그것이 곧 코드 경로다.
                _AA = a["a"].get(_idleWho) or {}
                V["F24_fielder_idle_with_ball"].append(
                    {"t": _idle0, "ms": _dur, "who": _idleWho, "ctx": _c14,
                     "clip": _AA.get("clip"), "frame": _AA.get("frame")})
            _idle0 = None
            _idleWho = None

    # ── F2b 포수 이동은 제품 계약(속도 + 시간)을 지킨다 ───────────────────
    #   제품: moveActor 가 dur >= min(CATCHER_MAX_MOVE_MS, 거리/CATCHER_MAX_SCREEN_MPS*1000) 을 건다.
    #   즉 **한 번의 이동**에 대해  소요시간 >= min(1.1초, 거리/3.0초)  이어야 한다.
    #   프레임 속도로 보면 먼 이동이 정당하게 3.0 을 넘어 오탐이 된다(v212에서 교정).
    #   ⚠ 방향이 뒤집히면 다른 이동이다(번트 대시 + 복귀를 한 덩어리로 세면 2.2초짜리 위반이 된다).
    # ⚠ v212 [검출기 2차 교정] 처음엔 제품의 **지속시간 계약**
    #   (소요시간 >= min(1100 ms, 거리/3.0)) 을 그대로 재려 했다. 그런데 그 계약은
    #   **moveActor 호출 단위**로 성립하고, 프레임 로그로는 호출 경계를 볼 수 없다.
    #   awaitCatcherHome 이 복귀 트윈을 중간에 재조준하면(tweenTo 가 이전 트윈을 취소한다)
    #   한 번의 연속 변위가 두 번의 호출로 나뉘고, 각 호출은 **남은 거리**로 자기 상한을
    #   다시 계산한다 — 합쳐 보면 3.4 m / 665 ms 처럼 계약을 어긴 것처럼 보인다.
    #   보는 사람은 호출 경계를 모른다. 보이는 것은 **속도**뿐이므로 속도로 판정한다.
    #   '얼마나 오래 미끄러지는가' 는 F18 이 따로 본다 — 둘이 한 쌍이다.
    CAT_CEIL_MPS = 12.0        # 제품 최악 사례: 가장 먼 번트(≈12 m) ÷ 시간 상한 1.1초
    _ct0 = None; _cm = 0.0; _cvx = _cvy = 0.0
    def _catcher_leg(t0, t1, m):
        if m < 0.4:
            return
        seen["F2b_catcher_too_fast"] += 1
        got = t1 - t0
        mps = m / max(got / 1000.0, 1e-6)
        if mps > CAT_CEIL_MPS:
            V["F2b_catcher_too_fast"].append(
                {"t": t0, "m": round(m, 1), "ms": got, "mps": round(mps, 1),
                 "ceil": CAT_CEIL_MPS})
    for a, b in zip(F, F[1:]):
        A, B = a["a"].get("catcher"), b["a"].get("catcher")
        if not A or not B:
            _ct0 = None
            continue
        dx, dy = B["x"] - A["x"], B["y"] - A["y"]
        d = metres(dx, dy)
        # v212: 한 프레임에 TELEPORT_M 를 넘는 변화는 **이동이 아니라 좌표 대입**이다
        #   (snapFieldersHome·returnFielders 의 마무리 스냅 — v61 계약이 의도한 것이다).
        #   실측으로 확인: 240초 동안 포수의 moveActor 호출은 전부 d=0 이었는데도
        #   5.6 m / 681 ms 위반이 떴다 — 대입 1프레임이 뒤따르는 미세 변화와 한 덩어리로 묶인 것이다.
        #   대입은 F5 의 소관이고, 여기서는 구간을 끊는다.
        if d > TELEPORT_M:
            if _ct0 is not None:
                _catcher_leg(_ct0, a["t"], _cm)
            _ct0 = None; _cvx = _cvy = 0.0
            continue
        if d > 0.01:
            rev = (_cvx or _cvy) and (dx * _cvx + dy * _cvy) < 0
            if _ct0 is None or rev:
                if _ct0 is not None:
                    _catcher_leg(_ct0, a["t"], _cm)
                _ct0 = a["t"]; _cm = 0.0
            _cm += d; _cvx, _cvy = dx, dy
        elif _ct0 is not None:
            _catcher_leg(_ct0, a["t"], _cm)
            _ct0 = None; _cvx = _cvy = 0.0
    if _ct0 is not None:
        _catcher_leg(_ct0, F[-1]["t"], _cm)

    def dedupe(rows, key):
        seen, out = set(), []
        for r in rows:
            k = key(r)
            if k in seen:
                continue
            seen.add(k); out.append(r)
        return out

    V["F1_scale_jump"] = dedupe(V["F1_scale_jump"], lambda r: (r["slot"], r["ratio"], tuple(r["clip"])))
    V["F6_same_player_twice"] = dedupe(V["F6_same_player_twice"], lambda r: (r["name"], tuple(r["slots"])))

    LABEL = {
        "F1_scale_jump": "같은 선수의 표시 배율이 한 프레임에 급변",
        "F2_slide_no_motion": "이동 중인데 이동 모션이 아님(미끄러짐)",
        "F2b_catcher_too_fast": "포수가 사람이 낼 수 없는 화면 속도로 이동(지속시간은 F18)",
        "F3_run_in_place": "달리기 모션인데 제자리",
        "F4_running_at_next_pitch": "다음 투구가 시작되는데 이전 플레이 주자가 아직 이동 중",
        "F5_teleport": "선수 순간이동",
        "F6_same_player_twice": "같은 팀에서 한 선수가 동시에 두 곳에(=출루 중인데 타석에)",
        "F7_clipped": "스프라이트가 화면 밖으로 잘림",
        "F8_pitch_offzoom": "기본 시점이 아닌 배율에서 투구 시작",
        "F25_runner_cuts_fair": "타자주자가 홈→1루 선의 페어(내야) 쪽을 깊이 자른다",
        "F9_off_base_path": "주자가 주로(베이스 사이 선) 밖에서 달림",
        "F10_scale_bump": "같은 선수가 클립에 따라 다른 크기로 그려짐",
        "F11_forced_runner_frozen": "타자는 1루로 뛰는데 밀려나야 할 1루 주자가 멈춰 있음",
        "F12_ball_teleport": "공이 송구 없이 순간이동(좌표 대입)",
        "F13_ball_not_returned": "살아 나간 타구인데 공이 배터리(투수/포수)에게 돌아오지 않음",
        "F14_needless_throw_home": "1루 아웃으로 끝났는데(2·3루 비었음) 공을 포수까지 돌림",
        "F15_home_runner_walks_off": "홈을 밟은 주자가 그 자리에서 사라지지 않고 걸어 나감",
        "F16_score_not_at_home": "점수판이 올라가는 순간 홈을 밟는 주자가 화면에 없음",
        "F17_floats_overlap": "판정 텍스트 두 개가 같은 자리에 겹쳐 표시",
        "F18_catcher_long_glide": "포수가 정지 자세로 오래 미끄러짐",
        "F19_pitch_without_catcher": "포수가 홈에 없는데 투구가 시작됨",
        "F20_throw_to_empty_base": "공이 베이스에 떨어졌는데 받을 야수가 없음",
        "F21_throw_beats_safe_runner": "세이프로 판정된 주자보다 송구가 먼저 베이스에 닿음",
        "F22_ball_comes_by_itself": "아무도 줍지 않았는데 공이 스스로 야수에게 옴",
        "F23_batter_frozen_at_plate": "타석에서 대기하는 타자가 완전히 정지한 화상",
        "F24_fielder_idle_with_ball": "주자가 뛰는데 공을 쥔 야수가 멀뚱히 서 있음",
    }
    report = {"seconds": SECONDS, "frames": len(F), "javascript_errors": errors,
              "violations": {k: v for k, v in V.items() if v},
              "counts": {k: len(v) for k, v in V.items() if v}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")

    failed = 0
    skipped = 0
    print(f"play feel: {len(F)} frames over {SECONDS:.0f}s")
    for key, label in LABEL.items():
        rows = V.get(key) or []
        if not rows:
            # v210: 표본이 0 인 검출은 '통과' 가 아니다. 그렇게 적어야 다음 사람이 속지 않는다.
            if key in seen and seen[key] == 0:
                print(f"  SKIP {key}  {label} — 판정할 표본 없음")
                if key in blind:
                    print(f"        ↳ {blind[key]}")
                skipped += 1
            else:
                # ⚠ v215 [파이프라인 점검]: 표본을 세지 않는 검출기(F1~F12)는 그렇다고 **적는다.**
                #   그러지 않으면 '재서 깨끗했다' 와 '판정할 상황이 한 번도 없었다' 를
                #   다음 사람이 구분할 수 없다 — F7(화면 밖 잘림)·F10(배율 팝)·F11(포스 주자 정지)은
                #   전제가 성립해야만 판정되는데, 리포트에는 똑같이 PASS 로만 찍혔다.
                #   (v227 [감사]: F10 은 이제 표본을 센다 — v213 이후 0 이라 위의 SKIP 으로 간다.)
                n_seen = (f"  (표본 {seen[key]}건)" if key in seen
                          else "  (표본 미계수 — 전제가 성립한 프레임만 판정한다)")
                print(f"  PASS {key}  {label}{n_seen}")
            continue
        if key in KNOWN:
            print(f"  KNOWN {key}  {label} — {len(rows)}건")
            print(f"        ↳ {KNOWN[key]}")
            for r in rows[:2]:
                print("        " + json.dumps(r, ensure_ascii=False))
            continue
        failed += 1
        print(f"  FAIL {key}  {label} — {len(rows)}건")
        for r in rows[:4]:
            print("        " + json.dumps(r, ensure_ascii=False))
    if errors:
        failed += 1
        print("  FAIL javascript errors: " + "; ".join(errors[:3]))
    tail = f" / {skipped} SKIP(표본 없음)" if skipped else ""
    print(f"play feel: {len(LABEL)-failed-skipped} PASS / {failed} FAIL{tail}")
    if seen:
        print("  표본: " + " · ".join(f"{k.split('_')[0]} {v}" for k, v in sorted(seen.items())))
    # v211: F17 이 SKIP(표본 0) 일 때, 그것이 '겹침이 실제로 없어서' 인지 확인할 근거.
    print(f"  판정 텍스트 겹침 제거 발동: {evict}회")
    # v214: F24 는 '얼마나 오래 굳어 있었나' 가 핵심이다. 최장 구간을 항상 적어
    #   상한(900 ms)까지 여유가 얼마나 남았는지 보이게 한다.
    print(f"  공 쥔 채 정지한 최장 구간: {_f24_max} ms (상한 {IDLE_HOLD_MAX_MS})")
    # v234: F16 도 여유를 적는다 — 통과 표본 가운데 점수판 변화와 홈 위 주자 프레임 사이의 최대 시간 차.
    print(f"  점수판 ↔ 홈 위 주자 최대 간격: {_f16_gap_max} ms (상한 {SCORE_SYNC_MS})")
    # v234: F12 의 연속 비행 면제가 얼마나 쓰였는지 — 면제가 늘면 투구·송구가 빨라졌다는 신호다.
    print(f"  공 연속 비행 면제(F12): {_f12_flight_n}건 · 최고 {_f12_flight_max:.0f} m/s (문턱 {BALL_MAX_SCREEN_MPS:.0f})")
    if NEG.on:
        #  FAIL 로 찍힌 항목만 넘긴다 — KNOWN(고치지 않기로 한 것)·SKIP(표본 0)은 발화가 아니다.
        raise SystemExit(NEG.verdict([k for k in LABEL
                                      if (V.get(k) or []) and k not in KNOWN]))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
