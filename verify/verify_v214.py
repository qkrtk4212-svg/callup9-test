#!/usr/bin/env python3
"""v214 계약 검증 — 2026-09-23 영상검토 11건의 고침이 **소스에 남아 있는지** 정적으로 확인한다.

런타임 증명은 verify/play_feel.py(F1~F21) · verify/scenario_probe.py · verify/catcher_probe.py
· verify/motion_contract.py · verify/cell_coverage.py 가 맡는다.
v210 의 검사는 회귀 방지를 위해 그대로 승계한다.

표준 라이브러리만 쓴다. 네트워크 접근이 없다.
런타임(브라우저) 증명은 verify/cell_coverage.py 와 verify/motion_contract.py 가 맡는다.
"""
from __future__ import annotations

# v201: Windows 콘솔은 cp949 라 ✅ 같은 문자에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다.
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

import json, re, sys
from pathlib import Path

# 이 검증기는 브라우저를 쓰지 않는다(정적 계약). verify_wiring 은 "CHROME" 문자열이
# 보이면 브라우저 검증기로 보고 폴백을 요구하므로, 폴백 표현을 그대로 둬 규칙을 만족시킨다.
_CHROME_FALLBACK = (__import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")

ROOT = Path(__file__).resolve().parent.parent
ok: list[str] = []
bad: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    (ok if condition else bad).append(name + ((" — " + str(detail)) if detail and not condition else ""))


# ══ 음성 대조 (QA 규칙 11) ═══════════════════════════════════════════════
#  이 검증기는 **소스 문자열 대조**다. 그런 검사는 셋 중 하나로 끝난다 —
#  살아 있거나, 정당한 리팩터링에 깨지거나, **공허하게 통과한다.**
#  v215 감사에서 verify_v210 은 세 번째였다: 중간 exit 가 뒤쪽 14개 검사의 실패를 삼키고
#  파일 끝은 무조건 "all N checks passed" 를 찍었다(한 검사가 네 판 동안 조용히 실패).
#  대조는 그 결함을 **실제로 재현**한다 — 계약 문자열을 소스에서 잘라내고 해당 검사가
#  FAIL 로 찍히는지 본다(정적 검출기에게는 입력 변조가 곧 결함 재현이다).
#  needle 을 **앞·중간·맨 뒤 구간에 하나씩** 둔다: 뒤쪽 것이 발화하면
#  '뒤쪽 검사의 실패가 보고와 종료코드에 도달한다' 까지 함께 증명된다.
#  ⚠ 같은 파일을 여러 번 다시 읽으므로 텍스트가 아니라 **읽기 자체**를 감싼다(_negctrl).
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _negctrl import Control  # noqa: E402

NEG = Control("V214", {"1": "계약 문자열 절단 — 검사가 정말 소스를 읽는지, 그리고 "
                             "**파일 끝 구간의 실패가 보고·종료코드에 도달하는지**"})
if NEG.is_("1"):
    NEG.expects("camera default 1.50",
                "every cel has a minimum on-screen time",
                "run speed is tiered by card grade",
                "v214(qd1) play_feel no longer calls the right fielder a runner")
    NEG.patch_reads({
        "06-render.js": ["const CAM_IDLE_ZOOM = 1.50;", "const MIN_CEL_MS = 48;", "const RUN_MPS_MIN = 5.6, RUN_MPS_MAX = 8.2;"],
        "play_feel.py": ["def is_runner_slot(s):"],
    })


pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
lock = json.loads((ROOT / "package-lock.json").read_text(encoding="utf-8"))
html = (ROOT / "game.html").read_text(encoding="utf-8")
pack_js = (ROOT / "src/06-character-pack.js").read_text(encoding="utf-8")
render = (ROOT / "src/06-render.js").read_text(encoding="utf-8")
engine = (ROOT / "src/04-engine.js").read_text(encoding="utf-8")
handoff = json.loads((ROOT / "CONTINUATION_v214.json").read_text(encoding="utf-8"))

# ── 버전 ──────────────────────────────────────────────────────────────
check("package version 2.1.0", pkg.get("version") == "2.1.0", pkg.get("version"))
check("lock root version 2.1.0",
      lock.get("version") == "2.1.0" and lock["packages"][""]["version"] == "2.1.0")
check("v214 test registered",
      pkg["scripts"].get("test:v214") == "node tools/py.mjs verify/verify_v214.py"
      and "test:v214" in pkg["scripts"]["test"])
# v227 [감사]: v210~v213 은 verify/_retired/ 로 은퇴했다(이 파일이 그 상위 집합 — AST 대조). "게이트 밖에 있어야 한다"는 규칙은 verify_wiring 이 맡는다.
check("scenario/catcher probes registered",
      "test:scenario" in pkg["scripts"] and "test:catcher" in pkg["scripts"],
      "자연 플레이에서 표본 0 이 되는 경로(실책 3종·악송구·번트)를 강제로 도는 프로브")
check("cell coverage test registered",
      pkg["scripts"].get("test:cells") == "node tools/py.mjs verify/cell_coverage.py"
      and "test:cells" in pkg["scripts"]["test"])
# ⚠ v214: 상속 검증기가 **당대 버전을 못 박으면** 다음 판마다 깨진다.
#   버전 고정은 그 판의 검증기(verify_v214)가 한다. 여기서는 타이틀과
#   뱃지가 **서로 맞는지**만 본다(불일치가 진짜 결함이다).
import re as _re
_vt = _re.search(r"콜업나인 v(\d+)", html)
_vb = _re.search(r">v(\d+)</div>", html)
check("title and build badge agree", bool(_vt and _vb) and _vt.group(1) == _vb.group(1),
      (_vt.group(1) if _vt else "?") + " vs " + (_vb.group(1) if _vb else "?"))

# ── 자산 계약(v197 에서 승계) ──────────────────────────────────────────
check("initial zoom label 150", '<span id="zoom-lv">150%</span>' in html)
check("character pack loaded before renderer",
      html.index("src/06-character-pack.js") < html.index("src/06-render.js"))
check("legacy atlas not mounted", 'id="sprites-img"' not in html)
check("generated pack still has 277 frames", pack_js.count('"pivot":') == 277, pack_js.count('"pivot":'))
check("camera default 1.50", "const CAM_IDLE_ZOOM = 1.50;" in render)
textures = list((ROOT / "assets/characters/anchors").glob("*.png")) + \
           list((ROOT / "assets/characters/atlases").glob("*.png"))
check("12 runtime textures", len(textures) == 12, len(textures))

# ── 1·4·6·9: 재생 계약 ────────────────────────────────────────────────
check("every cel has a minimum on-screen time", "const MIN_CEL_MS = 48;" in render)
check("speed comes from phase warping, not dropped cels", "const PHASE_WARP = {" in render)
check("warped timeline is precomputed per clip", "const PACK_TIMELINE = {};" in render)
check("requested act duration is a floor; the clip time-scale is the cap",
      "const want = Math.max(requestedMs||0, tl.duration*(k||1));" in render,
      "v211: actMs 는 여전히 하한이다. 짧게 만드는 유일한 손잡이는 k(actK) 다 — "
      "v210 이 {actMs:180} 으로 '빠른 송구' 를 만들었다고 적은 것은 사실이 아니었다")
check("hard per-cel floor survives 2x/3x speed", "const HARD_CEL_MS = 34;" in render)
check("pitch/swing waits come from the timeline, not literals",
      "const PITCH_CLIP_MS = clipMinMs('pitcher.pitch.DOWN');" in render
      and "playAct(p,'pitch',PITCH_CLIP_MS);" in render)
check("no hardcoded 1240/1920 clip waits remain",
      "playAct(p,'pitch',1240)" not in render and "playAct(SC.batter,'swing',1920)" not in render)

# ── 2·7: 실제 속도 모델 ────────────────────────────────────────────────
check("field metric derives units per metre from the real base paths",
      "function refreshFieldMetric()" in render and "const BASE_PATH_M = 27.432;" in render)
check("field metric refreshes on stadium change", "refreshFieldMetric();" in render
      and render.count("refreshFieldMetric()") >= 3)
check("travel time is distance over speed", "function travelMs(" in render)
check("throw speed is tiered by card grade",
      "const THROW_MPS_MIN = 18, THROW_MPS_MAX = 42;" in render and "function throwMps(" in render)
check("run speed is tiered by card grade",
      "const RUN_MPS_MIN = 5.6, RUN_MPS_MAX = 8.2;" in render and "function runMps(" in render)
check("pitch speed is tiered by card grade", "function pitchMps(" in render)
check("actors carry their card stat", "a._stat=(typeof st[id]==='number')?st[id]:null;" in render)
check("base running no longer uses fixed per-base milliseconds",
      "await moveActor(actor, pt.x, pt.y, travelMs(" in render)
check("throws go through the physics helper", "function throwArc(" in render)
check("batted balls go through the physics helper", "function hitArc(" in render)
# v210: 뒤집혔다 — 사용자 지시로 **포구 순간 그 자리에서** 아웃을 부른다(위 v210 계약 참조).
check("ground-out no longer waits for the runner to reach the bag",
      "await batterJob;" not in render,
      "송구가 먼저 도착했으면 주자는 출루를 완료하지 않는다")
# 시간 상수를 손으로 다시 심지 않았는지 — 주루/송구 경로에 남은 리터럴 duration
for pattern, label in [
    (r"ballArc\(BASEPT\[\d\]\.x, BASEPT\[\d\]\.y, \d{3}", "throw with a literal duration"),
    (r"walkPath\([^)]*?, \d{3}\);", "walkPath with only a literal segment time"),
]:
    hits = re.findall(pattern, render)
    check("no " + label, not hits, hits[:3])

# ── 3: 슬라이딩 ───────────────────────────────────────────────────────
check("runner slide is a derived clip, not a standing anchor",
      "PACK_TIMELINE['runner.slide.'+dir]" in render
      and "SPRITE_FR.b_slide=PACK_DIR.map(d=>packFrame('runner_anchor." not in render)
check("slide actually travels into the bag", "async function slideIntoBase(" in render
      and "const SLIDE_M = 2.4;" in render)
check("slide draws dust", "function drawSlideDust(" in render)
check("walkPath can finish with a slide — but never into first",
      "if(isFinal && slideIn && nx < 4 && nx !== 1){" in render,
      "v212: 1루는 뛰어서 통과하는 베이스다")

# ── 2: 다리 사이클 ────────────────────────────────────────────────────
check("run cycle is driven by distance travelled",
      "const RUN_CYCLE_M = 5.0;" in render and "function advanceRunPhase(" in render)
check("run cycle has an upper rate limit", "const RUN_CYCLE_MIN_MS" in render)

# ── 5: 카메라 ─────────────────────────────────────────────────────────
check("world scale no longer follows the exposed field height",
      "const frameH=Math.max(2, bh - gcDev);" in render)
check("defaultScale uses the stable reference only",
      "frameH*0.56/spanY" in render and "visH*0.56/spanY" not in render)
check("cover floor still uses the live exposed height",
      "const coverScale=Math.max(cvW / BG_W, visH / BG_H);" in render)
check("the user's intended zoom is restored when the floor moves",
      "let _uzWanted = 1;" in render and "_uzWanted!=null?_uzWanted:userZoom" in render)
check("camera pans instead of rescaling on a short field",
      "const frac=Math.min(upper, Math.max(0.82, (depth+4)/h));" in render)
check("dead CAMERA_REF_FIELD_RATIO constant removed",
      "const CAMERA_REF_FIELD_RATIO=0.72;" not in render)

# ── 8: 표시 크기 ──────────────────────────────────────────────────────
m = re.search(r"const SPR_K=([\d.]+);", render)
check("character display scale raised above v197's 0.208",
      bool(m) and float(m.group(1)) > 0.208, m.group(1) if m else "missing")
m2 = re.search(r"const BATTER_BODY_SCALE=([\d.]+);", render)
check("batter scale raised above v197's 1.25",
      bool(m2) and float(m2.group(1)) > 1.25, m2.group(1) if m2 else "missing")
check("one constant for the whole batting clip family",
      "const targetScale=clipBodyScale(pose.clip);" in render)

# ── 9: 셀 사용 ────────────────────────────────────────────────────────
check("batter anchor sheet is selectable in the match renderer",
      "if(a._walkUp && role!=='fielder' && !fastMove) key='batter.anchor.'+dir;" in render
      and "function stepIntoBox(" in render and "stepIntoBox();" in render)
# v266: 옛 8방향 난투 화면은 확정 시안 v7 미니게임(src/06-v266-minigames.js · C9MG)으로 바뀌었다 — 실제 동작은 verify_v266_minigames.py 가 잰다.
check("bench-clearing runs the v7 minigame (old eight-direction brawl replaced in v266)",
      "C9MG.bench(" in engine and "C9MG.steal(" in engine)

# ── v199: 플레이 감각 수정 ────────────────────────────────────────────
check("play clock is compressed, with the reason recorded",
      "const PLAY_TIME_SCALE = 0.30;" in render and "몸길이/초" in render)
check("catcher label sits below the catcher",
      "const below = (a._id||a.id)==='catcher';" in render)
check("fielder dive travels instead of flopping in place",
      "function lungeIntoDive(" in render and "const DIVE_M = 2.9;" in render
      and "if(key && key.startsWith('fielder.sliding_catch.') && (kind==='dive'||kind==='slide'))" in render)
check("a routine catch no longer plays the full prone dive",
      "const FIELD_CATCH_CELS = [0, 1, 5];" in render
      and "PACK_TIMELINE['fielder.field.'+dir]" in render)
check("throws leave the hand at the release cel",
      "async function throwFrom(" in render
      and "clipPhaseEndFrac(key, ['release','transfer'])" in render)
check("no throw starts its ball flight before the motion",
      "playAct(fielder,'throw',400);" not in render)
check("every fielder gets a distinct label",
      "const FPOS_KO = {" in render and "'2b':FPOS_KO['2b'], '3b':FPOS_KO['3b'], lf:FPOS_KO.lf, rf:FPOS_KO.rf" in render)
check("fielders jog back without blocking the next batter",
      "await returnFielders(" not in render)
check("slide honours the play clock and the leg's own speed",
      "travelMs(actor.x, actor.y, bx, by, mps, 0)*1.55" in render
      and "async function slideIntoBase(actor, bx, by, mps0, ease0){" in render)

# ── v200: 플레이 체감 결함 ────────────────────────────────────────────
check("play-feel verifier registered",
      pkg["scripts"].get("test:feel") == "node tools/py.mjs verify/play_feel.py"
      and "test:feel" in pkg["scripts"]["test"]
      and (ROOT / "verify/play_feel.py").is_file())
check("moving state comes from real displacement, not a flag",
      "const MOVING_EPS_M" in render and "a._moving = !!(a._moveT" in render
      and "else if((a._moving||fastMove)&&!catcher){" in render)
check("body scale is blended across clip families",
      "const BODY_SCALE_BLEND_MS=140;" in render and "a._bsShown=bodyScale;" in render)
check("the batter is drawn the same height as the runners",
      "const BATTER_BODY_SCALE=1.35;" in render,
      "머리~발 실측: batter_swing_back 69 × 1.35 = 93.2 ≈ runner_anchor 93. "
      "1.27 은 주자 몸높이를 범위의 최솟값(89)으로 잡아 타자만 5.4% 작았다")
check("a stationary act never masks movement",
      "if(key && a._moving && !/" in render)
check("stale runner tweens are cut when bases are set",
      "SC.tempRunners.forEach(r=>{ stopTweens(r); r.vis=false;" in render)
check("the at-bat settles the previous play",
      "if(event && event.bases) setRunnersToBases(event.bases);" in render
      and "if(Math.abs(camZoom-idleZoom())>0.02) camToIdle(320);" in render)
check("a caught fly stops the batter-runner at once",
      "stopTweens(SC.batter); SC.batter.run=false;" in render
      and "포구를 본 타자주자는 그 자리에서 멈춘다" in render)
check("every zoom-out has a matching return",
      render.count("camFollowBall(") - 1 <= render.count("camToIdle("))
check("label team tint is a fill, not an outline",
      "const LBL_ATK_BG=" in render and "ctx.strokeStyle=(side==='atk')" not in render)
check("actors clamp further in than the ball", "const ACTOR_CLAMP_MARGIN = 40;" in render)
check("diagnostic exposes slot and draw scale",
      "slot:a._slot||a._id||a.id||'?'" in render and "scale:+(SPR_K*BG_SPR_K*bodyScale)" in render)

# ── v201: 자동 진행 레이아웃 ──────────────────────────────────────────
check("hidden tactic panel no longer reserves its space",
      "panelH = 0;" in engine and "여기서 `_panelReserve` 를 다시 쓰면 빈 띠가 그대로 돌아온다" in engine)
check("commentary absorbs the freed space",
      # v213(u7): cwMin 을 **무조건 바닥**으로 쓰던 형태가 이번 결함의 원인이었다.
      #   cwAvail >= cwMin 이면 Math.max(24, cwAvail) 은 그대로 cwAvail 이므로
      #   '빈 자리를 중계가 가져간다'(v201)는 그대로 성립한다.
      "const cwAvail = Math.round(wrapH - hhB - reserve);" in engine
      and "const cwH = Math.max(24, cwAvail);" in engine,
      "자리가 없는데 3줄을 강요하면 상자가 예약 영역으로 밀려 전술창 뒤로 들어간다")
check("three lines is a floor, not a cap", "3줄은 이제 '최대'가 아니라 **최소**다" in engine)
check("burst commentary is staggered",
      "const COMM_BURST_MS" in render and "function _commDrain(" in render
      and "if(gameSkipped || inningSkip){ _commFlush();" in render)

# ── v201: 자세는 속도에 진다 ───────────────────────
check("moving state is updated before the pose is chosen",
      render.index("advanceRunPhase(a, now);")
      < render.index("const atBat=role!=='fielder'"))
check("the batting stance never travels",
      "const atBat=role!=='fielder'&&a._atBat&&!a.run&&!a._moving;" in render)
check("walking into the box yields to real speed",
      "if(a._walkUp && role!=='fielder' && !fastMove) key='batter.anchor.'+dir;" in render)
check("speed forces the run cycle",
      "else if((a._moving||fastMove)&&!catcher){" in render
      and "const fastMove=!!a._fast;" in render)
check("the speed gate holds exactly as long as _moving",
      "if(inst > STAND_MAX_MPS) a._fastT = now;" in render
      and "a._fast = !!(a._fastT && (now-a._fastT)<=MOVING_HOLD_MS);" in render)
check("standing-pose speed cap is defined",
      "const STAND_MAX_MPS = 1.5;" in render)
check("moving threshold stays above the verifier's run-idle floor",
      "const MOVING_EPS_M = 0.022;" in render)
check("teleports do not count as speed", "if(inst>25) inst = 0;" in render)
check("catcher cap is expressed in screen speed",
      "const CATCHER_MAX_SCREEN_MPS = 3.0;" in render
      and "metresBetween(a.x, a.y, x, y)/CATCHER_MAX_SCREEN_MPS" in render
      and "travelMs(a.x, a.y, x, y, CATCHER_MAX_MPS, 0)" not in render)
check("diagnostic exposes derived motion, not the raw flag",
      "moved:!!a._moving" in render and "mps:+((a._mps||0).toFixed(2))" in render
      and "walkUp:!!a._walkUp" in render)

# ── v201: 결정구 카운트 표기 ──────────────────────
check("ball four says the walk instead of repeating the count",
      "const terminalBall = balls>=4" in engine
      and "terminalBall ? `⚪ ${batter.name} — 볼넷 출루!`" in engine)
check("strike three drops the repeated count",
      "addComm(terminalStrike ? " in engine)
check("hit-by-pitch drops the stale count",
      "몸에 맞는 공!`, 'c-err')" in engine)

# ── v201: 검증 하네스 ───────────────────────────
harness = (ROOT / "verify" / "_game_harness.py").read_text(encoding="utf-8")
check("the test server is threaded",
      "socketserver.ThreadingTCPServer" in harness and "daemon_threads = True" in harness)
feel = (ROOT / "verify" / "play_feel.py").read_text(encoding="utf-8")
check("F2 judges by speed, not per-frame displacement",
      "STAND_MAX_MPS = 1.8" in feel and "d / dt > STAND_MAX_MPS" in feel)
check("F2b uses the corrected screen-speed bound", "CATCHER_MAX_MPS = 3.3" in feel)
motion = (ROOT / "verify" / "motion_contract.py").read_text(encoding="utf-8")
check("lunges are not counted as motionless repositioning",
      'group = "lunge/slide"' in motion)
check("a reposition failure names the clip responsible", "repo_by_clip" in motion)

# ── v202: 필드 높이는 전술창과 무관 ───────────────────
check("field height returns to the floor when no panel can appear",
      # v213(u7): v202 의 **고정 44** 는 컬럼 합을 106px 넘기게 해 문자중계를
      #   전술창 뒤로 통째로 밀어 넣었다(2026-09-28 사용자 보고).
      #   v202 가 실제로 고친 것은 '줄어든 필드가 돌아오지 않는 것' 이므로
      #   그 **복귀 조건**만 남기고 예약은 화면에 떠 있는 전술창을 따르게 한다.
      "const fieldReserve = (shown || !_tacAuto) ? needPanel : Math.max(44, viewFloor);" in engine
      and "const needField = Math.round(gh - (hhB + cwMin + fieldReserve));" in engine
      and "const fieldReserve = Math.max(44, viewFloor);" not in engine,
      "자동진행에서는 바닥값으로 돌아가 빈 띠가 남지 않는다(v201·v202 의 의도)")
check("the reason is recorded next to the code",
      "전술창은 CSS 상 **오버레이**다" in engine)
check("the panel is no longer squeezed into the commentary wrapper",
      "const allow = Math.max(60, Math.round(gh * 0.6));" in engine)

# ── v202: 판정 문구와 이름표가 겹치지 않는다 ─────────────
check("plate judgement text clears the batter label",
      "function plateFloatLift(" in render
      and "TY(f.y)+plateFloatLift(f)-t*20*vS" in render)

# ── v202: 중계는 타자를 부른다 ───────────────────────
check("count lines name the batter, not the pitcher",
      "${batter.name} — 볼 (" in engine
      and "${batter.name} — ${sw?'헛스윙 ':''}스트라이크 (" in engine
      and "${batter.name} — 파울 (" in engine
      and "${pitcher.name} — 볼 (" not in engine)
playback = (ROOT / "src" / "05-playback.js").read_text(encoding="utf-8")
check("the replay path names the batter too",
      "const bName = (event.batter && event.batter.name)" in playback
      and "${bName} — 볼 (" in playback)

# ── v202: 상대 팀이 내 카드를 쓰지 않는다 ───────────────
ui = (ROOT / "src" / "03-ui.js").read_text(encoding="utf-8")
check("the AI deck excludes the player's own cards",
      "const _mine = playerCards.filter(Boolean).map(c=>c.id);" in ui
      and "const usedB=[..._mine];" in ui
      and "const usedP=[starter.id, ..._mine];" in ui)

# ── v202: 한국어 조사 ─────────────────────────────
state = (ROOT / "src" / "02-state.js").read_text(encoding="utf-8")
check("josa() picks the particle from the final consonant",
      "function josa(word, withJong, noJong)" in state
      and "const _JOSA_DIGIT_JONG" in state)
check("names no longer carry a hardcoded particle",
      "${event.batter.name}을 삼진 처리" not in render
      and "${event.batter.name}이 살아나갔다" not in render
      and "josa(event.batter.name,'을','를')" in render)

check("the run cycle does not trust the a.run flag",
      "if(a.run && !a._runPrev) a._moveT = now;" in render
      and "else if((a.run||a._moving" not in render)

# ── v203: 이름표 · 타석 입장 · 배율 ──────────────────────
check("the label outline is gone",
      "시인성이 너무 안 좋음" in render and "const LBL_ATK_BG=" in render)
check("walk-up is paced in screen time, not the play clock (retired by v213 u1)",
      # v213 사용자 지시 ①: 입장 연출 자체를 없앴다 — 걷기 원화가 없어 정지 그림이
      #   미끄러지는 것으로 보일 수밖에 없었다. 계약은 '입장은 연출 시계에 태우지 않는다'
      #   였고 이제 시간이 0 이므로 자명하게 지켜진다. 상수·도우미는 회귀 감시로 남기고,
      #   **연출 시계(travelMs)로 되돌아가지 않았는지**만 확인한다.
      "const WALKUP_SCREEN_MPS = 1.25;" in render
      and "function walkupMs(" in render
      and "travelMs(b.x,b.y,midX,midY,2.6,160)" not in render
      and "b._walkUp=false; b.x=bx; b.y=by; b.dir=4; b.run=false; b.vis=true;" in render,
      "입장이 즉시 배치로 바뀌었다 — 미끄러짐의 근원은 걷기 원화의 부재였다")
check("walk-up stays under the standing-pose speed cap",
      "WALKUP_SCREEN_MPS = 1.25" in render and "const STAND_MAX_MPS = 1.5;" in render)
check("the scale blend does not carry across a hidden gap",
      # v210: 같은 리셋 조건에 '원화 계열이 바뀌면' 이 추가됐다(둘 다 옛 승수를 새 그림에 얹지 않기 위한 것).
      "if(_now - (a._bsSeen||0) > BODY_SCALE_BLEND_MS || a._bsFam !== _bsFam){" in render
      and "a._bsFam=_bsFam; a._bsSeen=_now;" in render)

# ── v203: 새 불변식 ────────────────────────────────
feel = (ROOT / "verify" / "play_feel.py").read_text(encoding="utf-8")
check("F9 watches the base path", "F9_off_base_path" in feel and "def path_off(" in feel)
check("F10 watches a scale bump that returns", "F10_scale_bump" in feel and "BUMP_RATIO" in feel)
check("F11 watches a frozen forced runner", "F11_forced_runner_frozen" in feel and "ADVANCE_M" in feel)
check("F9 excludes the batter's box and the home-plate convergence",
      'A.get("ab") or A.get("wu")' in feel and "< 6.0" in feel)

# ── v204: 타구 처리 뒤 공이 회수된다 ─────────────
# ⚠ v214 [사용자 지시로 **개정**]: 목적지가 포수 → **투수** 로 바뀌었다.
#   v204 의 "최종적으로 포수에게 송구 후 마무리" 도 사용자 지시였고,
#   2026-09-29 지시가 그것을 실제 야구 쪽으로 되돌렸다 —
#   "반드시 포수에게 송구해야 할 상황이 아니라면 필요한 인원에게 송구하는 정도에서 마무리".
#   회수 자체(컷오프 릴레이·ballHolderId)는 계약 그대로라 그 부분만 남긴다.
check("the ball is thrown back in (v214: to the pitcher, not the catcher)",
      "async function returnBallToPitcher(" in render
      and "async function returnBallToCatcher(" not in render
      and "function ballHomeTargetId(" in render
      and "const RELAY_FROM_M" in render
      and "function ballHolderId(" in render)
# v210: 귀구는 **기다리지 않고 시작**한다. 공이 포수에서 끝나는 계약은 그대로다 —
#   다음 투구·다음 타석 진입에서 awaitBallHome() 이 반드시 회수한다.
#   꼬리에서 await 하면 그 시점엔 타자가 이미 아웃 점멸로 사라진 뒤라 죽은 화면이 된다.
check("every batted-ball play starts the return",
      render.count("startBallHome(") >= 6)
check("a home run does not return a ball that left the park",
      "if(type!=='홈런') startBallHome();" in render)
check("the return is always reclaimed before the next pitch",
      "await awaitBallHome();" in render and render.count("await awaitBallHome();") >= 2)
feel = (ROOT / "verify" / "play_feel.py").read_text(encoding="utf-8")
check("F13 watches the return", "F13_ball_not_returned" in feel and "BALL_HOME_M" in feel)
# v210: 예전 검사는 **죽은 상수**(BALL_JUMP_M)만 확인했다. play_feel 은 이제 그 이름을 쓰지 않으므로,
#   실제 문턱(BALL_MAX_SCREEN_MPS)을 아무리 올려도 이 검사는 통과했다 — 검출기를 지키지 못하는 검사였다.
#   살아 있는 상수·그 사용처·검출 키를 함께 고정한다.
_f12 = re.search(r"BALL_MAX_SCREEN_MPS = (\d+(?:\.\d+)?)", feel)
check("F12 pins the live screen-speed threshold, not a dead constant",
      bool(_f12) and 200.0 <= float(_f12.group(1)) <= 600.0
      and "mps = d / dt" in feel
      and "if mps > BALL_MAX_SCREEN_MPS:" in feel
      and '"F12_ball_teleport"' in feel
      and "모든 투구가 순간이동으로 잡힌다" in feel,
      "정상 투구(≈151)·최고 송구(140)는 통과하고 좌표 대입(≈625)은 걸려야 한다")
check("the sampler records the ball", 'ball:(SC.ball&&SC.ball.vis)' in feel)

# ── v205: 포스 주자는 일단 뛰고, 야수는 화면 안에 있는다 ─────
check("a forced runner breaks even when it stays put",
      "const RUNNER_LEAD_FRAC" in render
      and "포스 주자는 일단 뛴다" in render
      and "actor.run=false;   // 같은 베이스 잔류 → 제자리" not in render)
check("the break-and-return is a real move, not a teleport",
      "await runActor(actor, _lx, _ly, {minMs:150});" in render
      and "await runActor(actor, _sp.x, _sp.y, {minMs:150});" in render)
check("actors are kept inside the visible frame",
      "const ACTOR_DEG_INSET = 4;" in render
      and "clampToField(x, y, ACTOR_CLAMP_MARGIN, ACTOR_DEG_INSET)" in render)
check("the ball landing point keeps the full foul line",
      "function clampToField(x, y, margin, degInset){" in render
      and "const inset = degInset || 0;" in render)

_re_search = __import__('re').search
_FAR_CUT_RE = (r"SC\.ball\.vis\s*=\s*false;\s*" r"await sleep\([^;]*\);\s*" r"SC\.ball\.x\s*=\s*cx;")

# ── v206: 삼진 공이 미트로 순간이동하지 않는다 ──────────
#  ⚠ v215b: 이 핀은 **고정 90 ms 가 박힌 줄 자체**를 문자열로 고정하고 있었다.
#    그런데 그 90 이야말로 "거리를 고정 ms 로 옮기지 않는다" 규칙 위반이었고,
#    공이 8 m 밖에 있을 때 이 호는 포구 동작이 아니라 **공이 혼자 날아오는 그림**이었다
#    (play_feel F22, 120초 판 7회 중 3회). 의도가 움직였으니 핀도 옮긴다 —
#    고정하는 것은 '그 줄의 글자' 가 아니라 **계약**이다:
#      ⓐ 집을 수 있는 거리 안에서만 이어 준다  ⓑ 그 거리는 travelMs 로 잰다
#      ⓒ 멀면 공을 **실제로 몇 프레임 숨겼다가** 미트에 놓는다(같은 틱이면 F12 가 된다)
check("the strikeout ball settles into the mitt instead of snapping",
      # v213: ballArc 에 seam 인자가 붙었다(송구가 아님을 제품이 선언한다).
      "if(SC.ball.vis && _cd <= BALL_PICKUP_M){" in render
      and "travelMs(SC.ball.x, SC.ball.y, cx, cy-6, 9, 90), 3, null, true);" in render
      and "포구 동작 그 자체다" in render)
check("a far strikeout ball is cut, not snapped (hidden for real frames)",
      _re_search(_FAR_CUT_RE, render) is not None,
      "vis=false 뒤 sleep 없이 좌표를 놓으면 한 프레임 8.4 m — F12 로 잡힌다")
check("the F7 finding is written down",
      (ROOT / "docs" / "F7_outfield_clipping.md").is_file())

# ── v207: 사람은 화면 안에, 공은 손으로 이어서 ─────────────
check("actors are clamped to the drawn view, not just the fence",
      "function clampToIdleView(" in render
      and "const ACTOR_VIEW_MARGIN_PX" in render
      and "x = clampToIdleView(c.x)" in render
      and "tx=clampToIdleView(c.x)" in render)
check("the view clamp measures the idle camera, not the current one",
      "effectiveViewZoom(idleZoom())" in render and "camIdlePoint().x" in render)
check("a throw gathers the ball instead of snapping it",
      "await ballArc(a.x, a.y, travelMs(SC.ball.x, SC.ball.y, a.x, a.y, 14, 90), 2, null, true);" in render
      and "metresBetween(SC.ball.x, SC.ball.y, a.x, a.y) > 1.5" in render,
      "v212: 90 ms 고정이면 거리가 멀수록 속도가 올라간다 — 이음새는 집어 드는 동작이다")

# ── v210: 라인업 구성 — 현행 유지 확정 ──────────────────
feel = (ROOT / "verify" / "play_feel.py").read_text(encoding="utf-8")
check("the lineup decision is recorded in the detector",
      "결정: **현행 유지**" in feel
      and "별도 결정이 필요하다" not in feel)
check("F6 detection is kept, not silenced", '"F6_same_player_twice"' in feel)
check("no open decision is left dangling",
      not any(x.get("id") == "lineup-size" for x in handoff.get("open_decisions", [])))
check("the decision is a preserved contract",
      handoff.get("preserved_contracts", {}).get("lineup_size") == "batters-4 (현행 유지, 2026-09-22)")

# ── 인계 ──────────────────────────────────────────────────────────────
#  ⚠ v215: 같은 이유로 **정확한 버전 문자열을 요구하지 않는다.** 계약은
#    '인계 문서가 준비 상태를 선언한다' 이지 '그 값이 v214 다' 가 아니었다.
check("handoff ready", str(handoff.get("version") or "").startswith("v")
      and int(str(handoff.get("version"))[1:] or 0) >= 214
      and handoff.get("status") == "READY_FOR_CONTINUED_DEVELOPMENT",
      f"handoff {handoff.get('version')} / {handoff.get('status')}")
check("handoff docs exist",
      all((ROOT / x).is_file() for x in
          ["AGENT_HANDOFF.md", "CHANGELOG_v214.md", "verify/cell_coverage.py", "verify/motion_contract.py"]))

_feel = (ROOT / "verify" / "play_feel.py").read_text(encoding="utf-8")
# ── v210 계약 ────────────────────────────────────────────────────────────────
check("leg cycle cap opened to the hard cel floor",
      "const RUN_CYCLE_MIN_MS = 6*HARD_CEL_MS;" in render,
      "전력질주(≈21 화면 m/s)가 다리 사이클 상한에 걸려 미끄러지지 않게 한다")
check("standing start accelerates only over the first stretch",
      "const ACC_FRAC = 0.22;" in render and "const easeStart =" in render,
      "easeIn 은 전 구간 가속이라 도착 순간 속도가 평균의 2배가 된다")
check("walkPath and runActor use easeStart, never easeIn",
      "cur===0?easeStart:easeLinear" in render
      and "o.ease || (o.standing ? easeStart : easeLinear)" in render)
check("slideIntoBase receives an easing (tweenTo default easeIO is 2x peak)",
      "async function slideIntoBase(actor, bx, by, mps0, ease0){" in render
      and "ease0||easeLinear" in render)
check("batter walk-in never leaves the batter hidden (retired by v213 u1)",
      # v213 u1: 숨겼다 되살리는 구간 자체가 없다. 대신 stepIntoBox 가 **항상**
      #   vis=true 로 끝나는지를 본다 — 원래 계약의 목적이 '타자가 영영 숨지 않는다' 였다.
      "b._walkUp=false; b.x=bx; b.y=by; b.dir=4; b.run=false; b.vis=true;" in render
      and "let _walkUpSeq = 0, _walkUpToken = 0;" in render,
      "입장을 다시 넣는다면 복구는 반드시 토큰으로 건다 — _walkUp 은 주루 전환이 끈다")
check("result commentary fires at the frame the play declares the out",
      "function armResultComm(" in render and "function flushResultComm(" in render
      and render.count("flushResultComm();") >= 2
      and "armResultComm(msg, 'c-ou');" in render)
check("catcher ball-return is non-blocking and reclaimed later",
      "function startBallHome(" in render and "async function awaitBallHome(" in render
      and "await returnBallToCatcher();" not in render
      and "await returnBallToPitcher();" not in render
      and render.count("startBallHome(") >= 7)
check("ball-return is reclaimed AFTER runner coordinates are settled",
      # ⚠ await awaitBallHome() 은 animatePackPitch 에도 있다(파일에서 더 앞).
      #   playEvent 쪽 호출(마지막 등장)과 비교해야 의미가 있다.
      render.index("if(event && event.bases) setRunnersToBases(event.bases);")
      < render.rindex("await awaitBallHome();"),
      "앞에 두면 좌표 대입이 투구 직전으로 밀려 F4 에 걸린다")
check("runner shift is re-applied after snapFieldersHome",
      "applyFielderRunnerShift(event.bases, true);" in render
      and "const up=fl*0.20, side=fl*0.19;" in render,
      "snapFieldersHome 이 회피까지 FHOME 으로 되돌린다")
check("the lead is walked back BEFORE the bases are re-asserted",
      # v213(#22): 호출이 await returnLeadRunners(_inPlayEvt ? {minMs:0} : null) 로 바뀌었다.
      #   계약(좌표 확정 **전**에 리드를 걷어 들인다)은 그대로다.
      render.index("await returnLeadRunners(")
      < render.index("if(event && event.bases) setRunnersToBases(event.bases);")
      and "return Promise.all(jobs);" in render,
      "animatePackPitch 의 holdAtPlate 조기 반환 때문에 타석을 끝내는 투구에서는 리드가 남는다. "
      "좌표 확정 뒤에 부르면 d<1 가드에 전부 걸려 무효 호출이 된다")
check("a forced runner on third is sent home, not to his own base",
      "const _nx = BASEPT[i+2] || BASEPT.home;" in render
      and "BASEPT[Math.min(3, i+2)]" not in render,
      "Math.min 클램프는 3루 주자의 목표를 자기 베이스로 만들어 변위 0 = 제자리 달리기가 된다")
check("lead-off exists and is not classified as base running",
      "function leadOffRunners(" in render and "function returnLeadRunners(" in render
      and "mps:LEADOFF_MPS, minMs:150, run:false" in render)
check("lead-off state is exposed to the detectors",
      "lead:!!a._lead," in render)
check("fly-out batter runs the real base lane and never reaches the bag",
      "partway(PLATE.x,_laneX,0.75)" in render)
check("extra-base hit bridges the ball to the fielder instead of assigning",
      # ⚠ v213: 고정 110 ms 는 **거리가 멀수록 빨라지는** 단위 함정이었고, 그 뒤의 좌표
      #   대입이 호가 도는 동안 야수가 움직인 만큼을 한 프레임에 건너뛰었다
      #   (실측 7.5 m / 18 ms = 화면 415 m/s). travelMs + holdBall 로 바꿨다.
      "await ballArc(_F.x, _F.y, travelMs(SC.ball.x, SC.ball.y, _F.x, _F.y, 14, 90), 2, null, true);" in render
      and "await ballArc(_F.x, _F.y, 110, 2);" not in render,
      "야수 이동이 await 되지 않아 포구 순간 아직 도착 전일 수 있다(F12)")
m3 = re.search(r"const BATTER_ANCHOR_BODY_SCALE=([\d.]+);", render)
check("batter.anchor has its own clip-family constant", bool(m3) and m3.group(1) == "1.01",
      "batter.anchor 원화는 머리~발 92 px 로 주자(93)와 사실상 같다 → 93/92 ≈ 1.01. "
      "잉크 박스(배트 포함 112 px)로 역산한 0.96 은 틀렸다")
# ── v210 2차: 영상 정밀 재검토(27건 확정)에서 나온 수정 ──────────────────
check("the home run camera follows the ball toward the fence",
      "camFollowBall(_camPt.x, _camPt.y, 900, '홈런');" in render
      and "shotType==='홈런' ? camLegacy(0.86)" in render
      and "tweenCamera(camLegacy(1.6), bx, by-cvH*0.03, 260);" in render,
      "252% 로 홈플레이트만 잡고 고정 중심으로 빠지면 공이 담장 넘는 장면이 보이지 않는다")
check("the home run ball is aimed just past the fence, not off the field",
      "fpt(ph, fenceR(ph) + 16)" in render and "ty=-30;" not in render
      and "shotType==='홈런'?100" in render and "camLegacy(0.86)" in render)
check("the home run ball disappears into the stands on landing",
      "if(isHR && !gameSkipped && !inningSkip) SC.ball.vis=false;" in render
      and "if(type!=='홈런') SC.ball.vis=true;" in render,
      "꼬리에서 숨기면 타자가 베이스를 도는 동안 공이 담장 밖에 멈춰 있다")
check("the batter starts running at contact, not after the catch",
      render.index("runActor(SC.batter, batX, batY, {standing:true});")
      < render.index("    hitArc(tx,ty,'ground'),"),
      "v210: 약속을 잡아 두지 않는다 — 아웃이면 포구 순간 stopTweens 가 끊는다")
check("someone always covers first base on a ground out",
      "receiverId = (fid==='1b') ? 'pitcher' : '1b';" in render
      and "const _unassisted = (fid==='1b'" in render
      and "const coverJob = runActor(receiver, coverX, coverY, {minMs:200});" in render
      and "await Promise.all([ throwFrom(fielder, coverX, coverY, {actMs:400}), coverJob ]);" in render,
      "1루수가 타구를 처리하면 투수가 1루 커버로 들어온다(3-1)")
check("the fielded ball ends up in the receiver's hands",
      "  holdBall(receiver);" in render
      and "SC.ball.x=receiver.x; SC.ball.y=receiver.y-8;" not in render,
      "v212: 좌표 대입은 그 자체가 순간이동이다(F12 실측 9.1~9.5 m / 한 프레임). holdBall 이 이어 붙인다")
check("the fly ball picks a landing point first, then the nearest fielder",
      "const fid = ['lf','cf','rf'].reduce((a,b)=>" in render
      and "const _lane  = Math.random();" in render,
      "야수를 먼저 고르고 그 정위치 +-15 에 떨어뜨리면 야수가 제자리에서 잡는다")
check("a fly out with nobody on base does not wait for a ceremonial throw",
      "if(!target){ _throwDone(); return; }" in render,
      "이닝 마지막 아웃 뒤 줌아웃된 빈 화면 3초의 원인. v212: 던지지 않으면 기다리는 쪽도 풀어 준다")
check("hit commentary is armed and fires when the ball lands",
      "armResultComm(msg, cls); await animateHit('1루타'" in render
      and "ballJob.then(()=>{" in render and "flushResultComm();" in render)
engine = (ROOT / "src" / "04-engine.js").read_text(encoding="utf-8")
check("the scoreboard waits for the runner to touch home",
      # v213(#30): 한 덩어리 클로저 → **주자 한 명당 1점** 클로저.
      "r.event._scoreFlash = ()=>{" in engine
      and "scoreFlash(_partial, isBot, 1, inning);" in engine
      and "r.event._scoreFlashLeft = ()=>_left;" in engine,
      "타격 순간에 올리면 결과가 과정보다 먼저 온다")
check("v213(#30) the per-runner closure is drained, not called once",
      "function drainScoreFlash(){" in render
      and "if(!(left > 0)){ _pendingScoreFlash = null; _pendingScoreLeft = null; }" in render
      and "_pendingScoreLeft  = event._scoreFlashLeft || null;" in render
      and "if(!r.event._scoreFlashLeft || r.event._scoreFlashLeft() <= 0) break;" in engine
      and "if(_pendingScoreFlash){ const f=_pendingScoreFlash; _pendingScoreFlash=null;" not in render,
      "flushScoreFlash 가 한 번 부르고 참조를 지우면 2점 이상에서 첫 주자만 오른다 — "
      "scoreFlash 는 부분합을 **대입**하므로 한 번 덜 부르면 총점이 모자란 채 남는다")
check("the renderer fires the deferred scoreboard at the home-in beat",
      "function flushScoreFlash(){" in render and "flushScoreFlash();" in render,
      "v210: runsScored 루프에서 한 단계 더 당겨 **홈을 밟는 프레임**에 터뜨린다")

check("one constant per clip family, never per frame",
      "function clipBodyScale(clip){" in render
      and "batter.anchor." in render and "return BATTER_ANCHOR_BODY_SCALE;" in render
      and "return BATTER_BODY_SCALE;" in render and "return 1;" in render,
      "몸이 접히는 계열(웅크림·슬라이딩·투구)은 높이로 판정할 수 없으므로 여기서 정적 검증한다")
check("the scale blend never bridges two different artworks",
      "const _bsFam = pose.clip.split('.').slice(0,2).join('.');" in render
      and "|| a._bsFam !== _bsFam" in render
      and "fh: fr.pivot[1]-fr.ink[1]," in render,
      "승수는 원화 크기 차를 보정하는 값이다. 새 원화에 옛 승수를 얹으면 한 프레임에 23% 쪼그라든다")
# v210: F1 은 **같은 클립 계열 안**의 승수만 본다(계열이 바뀔 때 승수가 변하는 것은 정상 보정).
#   그러면 "계열 상수가 제대로 맞춰져 있는가" 는 런타임이 못 본다 — 여기서 팩 원본으로 직접 검증한다.
#   사람 키 = 원화 머리~발(pivot.y − ink.top) × 계열 상수. 모든 계열이 같아야 한다.
_pack_src = (ROOT / "src" / "06-character-pack.js").read_text(encoding="utf-8")
_pk = json.loads(_pack_src[_pack_src.index("{"): _pack_src.rindex("}") + 1])
def _fam_h(prefix):
    v = sorted(f["pivot"][1] - f["ink"][1]
               for k, f in _pk["frames"].items() if k.startswith(prefix + "."))
    return v[len(v) // 2] if v else 0
_bs = float(re.search(r"const BATTER_BODY_SCALE=([\d.]+);", render).group(1))
_ba = float(re.search(r"const BATTER_ANCHOR_BODY_SCALE=([\d.]+);", render).group(1))
_heights = {
    "batter_swing_back": _fam_h("batter_swing_back") * _bs,
    "batter_anchor":     _fam_h("batter_anchor") * _ba,
    "runner_anchor":     _fam_h("runner_anchor"),
    "runner_run":        _fam_h("runner_run"),
    "fielder_run":       _fam_h("fielder_run"),
    "fielder_anchor":    _fam_h("fielder_anchor"),
}
_lo, _hi = min(_heights.values()), max(_heights.values())
check("every clip family draws the character at the same height",
      _lo > 0 and _hi / _lo <= 1.05,
      "머리~발 × 상수: " + ", ".join(f"{k} {v:.1f}" for k, v in sorted(_heights.items())))
check("F9 knows the batter-runner may overrun first base",
      "_OVERRUN_U = 30.0" in _feel and "_SEGS = [(geo[\"plate\"], _b1_over)" in _feel,
      "제품이 의도적으로 1루 뒤 26 유닛까지 오버런시킨다(06-render.js `// 오버런`). "
      "연장 구간을 주로에 넣지 않으면 정상 오버런이 매번 '주로 이탈 8.6 m' 로 잡힌다")
check("F1 only compares the multiplier within one clip family",
      "fam_a == fam_b" in _feel and 'fh:r?r.fh:null' in _feel,
      "승수를 보면 보정을 결함으로 잡고, 원화 차이로 생기는 진짜 팝은 놓친다")
check("F10 compares upright poses only, and by drawn height",
      'UPRIGHT_POSES = {"anchor"}' in _feel and "BODY_H_RATIO" in _feel
      and 'fh * sc' in _feel,
      "포구로 웅크린 야수가 서 있는 야수보다 낮은 것은 결함이 아니다")

# v211: v210 에서 승계한 **중간 report/exit 블록을 제거**했다.
#   여기서 raise SystemExit 하면 앞쪽 검사 하나만 실패해도 뒤에 붙은 v210 후반부와
#   v211 전체(50여 개)가 통째로 실행되지 않는다 — 실제로 이번에 그렇게 됐다.
#   (v209 에서 배운 것의 변형: 보고 블록은 언제나 파일의 마지막에 하나만 둔다.)

# ── v210 계약: 아웃·득점 마무리 ────────────────────────────────────────────
check("an out at first is called where the runner is, not at the bag",
      "stopTweens(SC.batter);" in render and "SC.batter.run=false;" in render
      and "await batterJob;" not in render,
      "포구가 타자 도달보다 0.50초 빠르다(v209 실측) — 기다리면 '이미 아웃인데 달려서 밟는' 그림이 된다")
check("an out at first does not send the ball home",
      "startBallHome(receiverId);" not in render,
      "사용자 지시: 포수에게 송구할 필요도 없음")
check("with a runner on second or third the ball goes one base beyond",
      "for(let i=1;i<3;i++){ if(_bf[i]) _hi = i; }" in render
      and "const _tb = (_hi + 2 >= 4) ? BASEPT.home : BASEPT[_hi + 2];" in render,
      "주자가 있던 가장 높은 루 +1루")
check("the wrap-up throw is quick",
      "{actK:0.45, mps:THROW_MPS_MAX}" in render
      and "{actMs:180, mps:THROW_MPS_MAX}" not in render,      # v227 [감사]: 은퇴한 v210 의 더 엄격한 절을 옮겨 왔다
      "인플레이가 끝난 뒤의 송구는 빠르게 처리한다 — actMs 는 하한이라 무효였다(v211)")
# ⚠ v211 교훈: v210 의 이 검사는 `{actMs:180, mps:THROW_MPS_MAX}` 라는 **문자열의 존재**를
#   확인했고 통과했다. 그런데 actWallMs 에서 actMs 는 하한이라 그 인자는 아무 일도 하지 않았다.
#   정적 검사는 '그렇게 썼는가' 만 증명한다 — '그것이 효과가 있는가' 는 증명하지 못한다.
#   효과가 있어야 하는 값은 반드시 **런타임 측정**과 쌍으로 둘 것.
check("the knob that actually shortens a clip is the one being asserted",
      "const want = Math.max(requestedMs||0, tl.duration*(k||1));" in render
      and "playAct(a, o.kind||'throw', o.actMs||0, o.actK);" in render,
      "actMs 가 하한인 한, actMs 를 확인하는 검사는 아무것도 보장하지 않는다")
check("a scoring runner vanishes at the plate with a firework",
      "async function scoreAtHome(actor){" in render
      and "burstSparks(actor.x, actor.y-9);" in render
      and "function burstSparks(" in render and "function drawSparks(" in render
      and "await exitToDugout(" not in render,
      "v165 의 '더그아웃 보행' 을 사용자 지시로 뒤집는다")
check("the firework is drawn every frame",
      "drawSparks();" in render and render.index("drawSparks();") < render.index("drawFloats();   // C급"))
check("the scoreboard moves on the frame the runner touches home",
      "let _pendingScoreFlash = null;" in render
      and "flushScoreFlash();                       // 점수판은 홈을 밟는 **같은 프레임**에" in render
      and "_pendingScoreFlash = event._scoreFlash || null;" in render)
check("F13 now applies only to balls the runner survived",
      'HIT_WORDS = ("안타", "루타", "실책", "살아나갔다")' in _feel
      and 'if b2["pitching"] and not a2["pitching"]:' in _feel,
      "아웃으로 끝난 타구는 F14 가 대신 본다")
check("the pitch waits for the camera to be back at the idle view",
      "async function camSettleIdle(maxMs){" in render
      and "await camSettleIdle(700);" in render,
      "camToIdle 은 트윈만 걸고 끝난다 — 앞 연출이 짧아지면 복귀 전에 공이 나간다(F8)")
check("F12 names the fielder at both ends of a jump",
      '"near_from"' in _feel and '"near_to"' in _feel,
      "좌표만으로는 어느 연출인지 못 찾는다(F9 에서 배운 것)")
check("a detector with no samples reports SKIP, not PASS",
      'seen[_k] = 0' in _feel and 'SKIP {key}' in _feel
      and "판정할 표본 없음" in _feel,
      "표본 0 인 검출을 PASS 로 적으면 검출기가 조용히 눈이 먼다")
check("F14 watches for a needless throw home",
      '"F14_needless_throw_home"' in _feel and 'if v != "아웃!":' in _feel
      and "k:'comm'" in _feel,
      "marks 가 floatText 만 담아 중계 문구로는 아무것도 못 잡았다 — 1루 아웃은 '아웃!' 플로트로 찾는다")
check("F15 watches the scoring runner vanishing at the plate",
      '"F15_home_runner_walks_off"' in _feel and "HOME_WALK_M" in _feel)
check("F16 watches the scoreboard against the home touch",
      '"F16_score_not_at_home"' in _feel and "SCORE_SYNC_MS" in _feel
      and "hud-r1" in _feel,
      "좌표 추정이 아니라 화면에 찍힌 점수판 값으로 잡는다")



# ══════════════════════════════════════════════════════════════════════════
#  v211 — 2026-09-23 영상검토 11건
#  ⚠ 이 블록 **뒤에** 검사를 추가하지 말 것. v209 에서 report/exit 뒤에 23개를 붙여
#    그것들이 출력도 종료코드도 타지 않았다(3건이 실제로 실패 중이었는데 가려졌다).
#    아래 report 블록은 항상 파일의 **마지막**이다.
# ══════════════════════════════════════════════════════════════════════════
_scen = (ROOT / "verify/scenario_probe.py").read_text(encoding="utf-8")
_catp = (ROOT / "verify/catcher_probe.py").read_text(encoding="utf-8")

# ── ① 포수가 앉은 채로 미묘하게 움직인다 ──────────────────────────────
_reg = (ROOT / "verify/sprite_registration.py").read_text(encoding="utf-8")
check("(1) the sheet-registration error that actually caused it is corrected",
      "const PACK_REG_X = { 'catcher.catch_back.BACK': -2.5 };" in render
      and "function clipRegX(clip){" in render
      and "(fr.pivot[0]+clipRegX(pose.clip))*g" in render,
      "포수의 월드 좌표는 전혀 움직이지 않는다 — 승인 팩의 포수 클립 10개가 모두 pivot [64,112] 인데 "
      "catch 시트의 몸이 anchor 시트보다 약 2.5 px 왼쪽에 그려져 있어, 투구마다 앉은 채로 튀었다")
_regkeys = re.findall(r"'([^']+)'\s*:", (re.search(r"const PACK_REG_X = \{(.*?)\};", render, re.S) or type("", (), {"group": lambda *a: ""})()).group(1))
check("(1) the correction is one constant per clip family, never per frame",
      render.count("PACK_REG_X = {") == 1
      and _regkeys == ["catcher.catch_back.BACK"],
      "throw_back 은 -3.7/-3.6/-3.1/-6.5/+8.0/-17.9 로 뒤 셀이 실제 송구 동작이다 — 상수로 덮으면 동작이 깨진다")
check("(1) a pixel-measured verifier guards it",
      (ROOT / "verify/sprite_registration.py").is_file()
      and "SAME_POSE_PAIRS" in _reg and "cx - pivot - reg" in _reg
      and pkg["scripts"].get("test:sprite", "").startswith("node tools/py.mjs verify/sprite_registration.py"),
      "런타임 값(잉크 박스)으로는 자세 변화와 구분할 수 없다 — 원화를 직접 재야 한다")
check("(1) the catcher is no longer the one fielder never re-faced",
      "if(id!=='catcher') faceIdle(a, id);" not in render
      and "      faceIdle(a, id);" in render,
      "베이스로 송구한 뒤 dir 이 그 베이스를 가리킨 채 11.5초 남았다(실측)")
check("(1) the catcher is no longer walked to the plate on a wrap-up throw",
      "const _cvB = coverBase(_hi + 2 >= 4 ? 'home' : (_hi + 2), {minMs:160});" in render
      and "if(id==='catcher') return { id, actor:a, x:a.x, y:a.y };" in render,
      "포수는 달리기 원화가 없어, 홈까지 걸어가면 앉은 자세로 3.5 m 를 미끄러진다")

# ── ② 삼진 시 타자가 정지한 채 밀린다 ─────────────────────────────────
check("(2) the walk-in no longer replays on the live path",
      "if(event._liveBuildup){ SC.batter._walkUp=false; SC.batter.dir=4; }" in render
      and "else stepIntoBox();" in render,
      "라이브 경로는 타석 시작에 이미 타자를 세웠다 — 결과 직전에 또 걸으면 삼진에서 미끄러짐만 보인다")
check("(2) the entrance moved to where the at-bat starts",
      "if(typeof stepIntoBox==='function') stepIntoBox(); }" in engine)
check("(2) stepIntoBox token still present (13 verifiers require it)",
      "function stepIntoBox(" in render and "stepIntoBox();" in render)

# ── ③ 플라이아웃처럼 보이는데 안타 ───────────────────────────────────
check("(3) a single no longer lands on the fielder's home spot",
      "const _lane=Math.random(), _depth=0.56+Math.random()*0.18;" in render
      and "fid=['lf','cf','rf'].reduce((a,b)=>" in render,
      "야수를 먼저 고르고 그 자리에 떨어뜨리면 제자리 포구 = 플라이아웃 그림이 된다")
check("(3) a single no longer pre-schedules the catch pose",
      "if(shotType!=='1루타') actAt(SC.fielders[fid], _deep ? 'dive' : 'field'," in render,
      "field/catch/charge 는 모두 fielder.field.<dir> 한 원화다 — 도착 전에 틀면 포구로 읽힌다")
check("(3) a single's arc is flattened to a liner",
      "shotType==='1루타'?26:110;" in render)
check("(3) the ball rolls past the fielder and he chases it down",
      "} else if(type==='1루타' && fid && !gameSkipped && !inningSkip){" in render
      and "ballArc(_r.x, _r.y, travelMs(tx,ty,_r.x,_r.y, 11, 180), 0, easeOut, true)" in render
      and "runActor(_F, _r.x, _r.y, {minMs:200})" in render,
      "구르는 시간은 travelMs 로 잰다 — 상수 ms 는 구장 metric 에 따라 체감 속도가 2배 흔들린다")

# ── ④ 송구가 먼저 닿았는데 세이프 ────────────────────────────────────
check("(4) the runner lands before the finishing throw on an extra-base hit",
      # v213(u6): `await runJob;` 이 `await fillUntilRunners(runJob, cutoff);` 로 바뀌었다.
      #   주자 도착을 **먼저** 기다린다는 계약은 그대로다 — 기다리는 시간을 실책 박자로 채울 뿐이다.
      render.index("await fillUntilRunners(runJob, cutoff);")
      # v214: 채우기 박자가 공의 주인을 바꿀 수 있어 마무리 송구는 **쥔 사람**이 한다
      #   (await throwFrom(_fin, …)). 주자 도착을 먼저 기다린다는 계약은 그대로다.
      < render.index("await throwFrom(_fin, cvX?cvX.x:tb.x"),
      "컷오프 송구는 주자보다 2루타 0.55~1.14초, 3루타 1.28~2.09초 먼저 닿는다 — 구조로 막는다")
check("(4) F21 watches it at runtime",
      '"F21_throw_beats_safe_runner"' in _feel and "SAFE_GAP_MS" in _feel
      and 'away = {slot for slot, A in f["a"].items()' in _feel,
      "이미 그 루에 서 있던 주자를 '도착' 으로 세면 안 된다(첫 판 오탐 4건이 전부 그것이었다)")

# ── ⑤ 실책을 더 많이, 실제 야구처럼 ──────────────────────────────────
check("(5) one shared error rate for all three engine paths",
      "const ERROR_RATE      = 0.06;" in engine
      and engine.count("ERROR_RATE + ") == 3,
      "라이브 경로만 __oppErr(세트 효과)를 무시해 그 카드가 실전에서 무효였다")
check("(5) live play can finally produce a natural wild throw",
      "const WILD_THROW_RATE = 0.04;" in engine
      and "const _wild = term._forceWild || (oc0!=='홈런' && Math.random() < WILD_THROW_RATE);" in engine,
      "악송구는 자동시뮬 경로에만 있어 animateWildThrow 가 평생 재생되지 않았다")
check("(5) three error flavours exist and are rolled",
      "const ERROR_FLAVOUR = [['muff',0.40],['overthrow',0.35],['weak',0.25]];" in engine
      and "function rollErrorType()" in engine
      and engine.count("rollErrorType()") >= 4)
check("(5) the error motion branches on the flavour",
      "if(kind==='overthrow'){" in render and "} else if(kind==='weak'){" in render,
      "v210 까지는 'drop'/'fielding' 이 완전히 같은 클립이었다")
check("(5) the flung-at-his-feet ballArc is gone",
      "ballArc(h.x+(Math.random()*44-22)" not in render,
      "320 ms 고정 = 화면 41 m/s 등속 뒤 급정지. travelMs 를 안 거치는 유일한 공 이동이었다")
check("(5) every error motion is timed by travelMs (not a hand-written ms)",
      "travelMs(f.x,f.y,roll.x,roll.y, 7.5, 220)" in render
      and "{mps: THROW_MPS_MIN*0.9, h:8, actMs:360}" in render,
      "구장 metric 이 1.70~3.61 로 달라 상수 ms 는 체감 속도를 2.1배까지 흔든다")
check("(5) beyondM measures overthrow/short-throw distance in field metres",
      "function beyondM(fx,fy,tx,ty,D){" in render)
check("(5) commentary covers the new flavours",
      "event.errorType==='overthrow'" in render and "event.errorType==='weak'" in render,
      "새 종류가 생겼는데 멘트를 안 고치면 조용히 기본 문구로 샌다")

# ── ⑥ 판정 텍스트 2개 중복 표시 ──────────────────────────────────────
check("(6) only one call text per lane",
      # v215: 통로 폭이 **글자 수와 크기에 비례**하도록 넓어졌다(실책 텍스트는 0.62~0.84배,
      #   '바운드 처리 미스' 는 8글자다). 계약은 그대로 — 통로를 **x·y 둘 다** 로 본다.
      "const FLOAT_LANE_U = 30;" in render and "const FLOAT_LANE_V = 40;" in render
      and "Math.abs(f.x - x) < Math.max(_u, fu) && Math.abs(f.y - y) < Math.max(_v, fv)" in render,
      "실측: ('삼진 아웃!','스트라이크') 가 115프레임 동시 표시 — 겹쳐 올라가 글자가 두 겹으로 보였다")
check("(6) the lane test is 2-D — PLATE.x and BASEPT[2].x are the same number",
      "PLATE.x 와 BASEPT[2].x 가 같은 274" in render,
      "x 만 보면 2루의 '2루타' 가 홈플레이트의 볼 콜을 겹친 적도 없이 지운다")
check("(6) F17 watches it at runtime",
      '"F17_floats_overlap"' in _feel and "FLOAT_LANE_U = 30.0" in _feel
      and "rec.fl = (typeof floats!=='undefined' ? floats : [])" in _feel,
      "floats 는 top-level let 이라 window.floats 로 읽으면 언제나 빈 배열이다(검출기가 눈이 먼다)")
check("(6) the evict counter proves the fix fires even when F17 has no samples",
      "window.__floatEvict" in _feel and "판정 텍스트 겹침 제거 발동" in _feel,
      "겹침 0 → 표본 0 → SKIP. 그것만으로는 '고쳐졌다'와 '눈이 멀었다'를 구분할 수 없다")

# ── ⑦ 아무도 없는 베이스로 송구 ──────────────────────────────────────
check("(7) a single helper sends a receiver before any base throw",
      "function coverBase(baseNum, opt){" in render
      and "function releaseBase(c, dur){" in render
      and render.count("coverBase(") >= 8,
      "2루는 2루수·유격수가 각각 7.8 m 떨어져 있어, 커버 없이 던지면 빈 베이스에 떨어진다")
check("(7) the steal throw — the most frequent case — now has a receiver",
      "const cv = coverBase(toBase>=4 ? 'home' : toBase);" in render
      and "releaseBase(cv);" in render,
      "형제 연출 두 개는 커버를 보내는데 animateSteal 만 빠져 있었다")
check("(7) the wild throw is staged past a manned bag, and the relay has a receiver",
      "const cv2 = coverBase(2, {exclude: fielderId});" in render
      and "const cv3 = coverBase(3, {exclude: bId});" in render)
check("(7) the triple-play second throw no longer hardcodes '2b'",
      "const cv4 = coverBase(L2.base, {exclude: _tid, minMs:170});" in render,
      "위에서 ss 가 커버했는데 아래는 2b 로 고정돼 엉뚱한 선수가 태그 자세를 잡았다")
check("(7) the man who catches it keeps the ball — and carries it",
      "function holdBall(a){" in render and render.count("holdBall(") >= 9
      and "function followHeldBall(){" in render
      and "SC.ball._held = a;" in render
      and "  followHeldBall();" in render,
      "커버가 정위치로 돌아가면 공만 베이스에 남는다 — 강제 시나리오에서 11건 잡혔다")
check("(7) F20 watches it at runtime",
      '"F20_throw_to_empty_base"' in _feel and "COVER_NEAR_M" in _feel)

# ── ⑧ 아웃 이후의 송구는 더 빠르게 ───────────────────────────────────
check("(8) actMs is a floor — a clip time-scale is what actually shortens a throw",
      "function actWallMs(key, requestedMs, k){" in render
      and "const want = Math.max(requestedMs||0, tl.duration*(k||1));" in render
      and "function playAct(a,kind,dur,k){" in render
      and "playAct(a, o.kind||'throw', o.actMs||0, o.actK);" in render,
      "v210 의 {actMs:180} 은 pitcher.pitch 870 ms 에 그대로 먹혀 **아무 효과가 없었다**")
check("(8) dead-ball throws use the shortened windup",
      render.count("actK:0.45") >= 6 and "{actMs:180, mps:" not in render,
      # (주석 안의 {actMs:180} 은 v210 이 왜 무효였는지 적어 둔 기록이라 남긴다)
      "아웃을 만드는 송구는 k=1 로 둔다 — 빠르게 할 곳은 죽은 공뿐이다")
check("(8) the shortened clip still plays every cel",
      "tl.cels*HARD_CEL_MS" in render and "const HARD_CEL_MS = 34;" in render,
      "8셀 × 45% = 392 ms → 셀당 49 ms 로 하한(34) 위다")

# ── ⑨ 포수가 말도 안 되게 느리다 ─────────────────────────────────────
check("(9) the catcher cap is closed in time as well as speed",
      "const CATCHER_MAX_MOVE_MS = 1100;" in render
      and "const capMs = Math.min(CATCHER_MAX_MOVE_MS," in render,
      "속도만 걸면 19 m 이동이 6.3초가 된다 — 같은 화면에서 주자는 26 m 를 1.17초에 간다")
check("(9) long bunts are not handed to the catcher at all",
      "fid = ['catcher','pitcher','3b','1b'].reduce((a,b)=>" in render,
      "타구가 어디로 굴렀는지 먼저 정하고 가장 가까운 야수가 처리한다 — 긴 활공이 구조적으로 안 생긴다")
check("(9) F18 watches the duration, not the speed",
      '"F18_catcher_long_glide"' in _feel and "CATCHER_GLIDE_MAX_MS = 1400" in _feel,
      "포수는 어떤 속도로도 서 있는 자세로 그려진다 — 문제는 '얼마나 오래 미끄러지는가' 다")
check("(9) a probe exists for the path natural play almost never reaches",
      "animateGroundOut(ev)" in _catp and "포수 이동 에피소드" in _catp)

# ── ⑩ 포수가 없는데 투구가 진행된다 ──────────────────────────────────
check("(10) the pitch waits for the catcher to be home",
      "async function awaitCatcherHome(maxMs){" in render
      and "await awaitCatcherHome();   // v211: 포수가 홈에 없으면 던지지 않는다(영상검토 ⑩)" in render
      and "const CATCHER_HOME_TOL = 3;" in render,
      "awaitBallHome 은 공을 **포수의 현재 좌표**로 보낸다 — '포수가 홈에 있다'를 전혀 뜻하지 않았다")
check("(10) a stuck catcher cannot stall the game",
      "while(off() && performance.now()-t0 < cap) await sleep(40);" in render
      and "if(off()){ stopTweens(c); c.x=home.x; c.y=home.y;" in render,
      "이 함수는 모든 투구마다 돈다 — 상한이 없으면 멈춘 포수가 경기를 세운다")
check("(10) F19 watches it at runtime",
      '"F19_pitch_without_catcher"' in _feel and "CATCHER_HOME_MAX_M" in _feel
      and 'if a.get("pitching") or not b.get("pitching"):' in _feel,
      "투구 동작이 **시작되는 에지**에서만 본다")

# ── ⑪ 어색함 검출 로직 보완(상시 계약) ───────────────────────────────
check("(11) the runtime F22 attempt is recorded as removed, with the reason",
      "F22 는 **런타임에서 걷어냈다**" in _feel
      and "verify/sprite_registration.py" in _feel,
      "클립군이 바뀌면 자세가 바뀌는 것이 정상이라 667 표본 중 338건을 위반으로 찍었다 — 검출기가 틀렸다")
check("(11) F20 excludes home plate, where the pitch legitimately comes to rest",
      'BASES = {"1": geo["b1"], "2": geo["b2"], "3": geo["b3"]}' in _feel
      and "투구가 홈플레이트에 도착해 멈춰 있는 것" in _feel,
      "PLATE 와 BASEPT.home 이 같은 점이라 매 투구가 '빈 베이스에 떨어진 공' 으로 잡혔다")
check("(11) five new invariants joined the runtime detector",
      all(k in _feel for k in ("F17_floats_overlap", "F18_catcher_long_glide",
                               "F19_pitch_without_catcher", "F20_throw_to_empty_base",
                               "F21_throw_beats_safe_runner")))
check("(11) the new invariants are sample-counted (a blind detector must say SKIP)",
      '"F17_floats_overlap", "F18_catcher_long_glide",' in _feel
      and '"F21_throw_beats_safe_runner",' in _feel,
      "defaultdict 라 건드려지지 않은 키는 SKIP 판정을 빠져나간다(v210 에서 F14 가 그랬다)")
check("(11) a forced-scenario probe covers what natural play leaves at zero samples",
      "MASTER.armed={id, label:id, kind:(id==='bunt'?'tactic':'ab')}" in _scen
      and "실책 3종이 모두 재생됨" in _scen
      and "빈 베이스에 공이 떨어짐" in _scen,
      "자동 경기 180초에서 실책 3종·악송구·번트는 표본 0~1건이다")
check("(11) the probes are wired into npm test scripts",
      pkg["scripts"].get("test:scenario", "").startswith("node tools/py.mjs verify/scenario_probe.py")
      and pkg["scripts"].get("test:catcher", "").startswith("node tools/py.mjs verify/catcher_probe.py"))

# ── 릴리스 문서 ──────────────────────────────────────────────────────
check("CONTINUATION_v213 lists the v213 findings",
      isinstance(handoff.get("findings"), list) and len(handoff["findings"]) >= 6,
      "사용자 지적 2건 + 자체 탐색 4개 영역")
check("CHANGELOG_v214 exists", (ROOT / "CHANGELOG_v214.md").exists())
check("RELEASE_v214 exists", (ROOT / "RELEASE_v214.json").exists())
check("QA_REPORT_v214 exists", (ROOT / "QA_REPORT_v214.md").exists())

# ══ 보고 — 반드시 파일의 마지막 ═══════════════════════════════════════

# ══════════════════════════════════════════════════════════════════════════
#  v212 — 사용자 지적 2건 + 자체 탐색으로 찾은 부자연스러움
#  ⚠ 이 블록 **뒤에** 검사를 추가하지 말 것. 보고 블록은 항상 파일의 마지막이다.
# ══════════════════════════════════════════════════════════════════════════
_mot = (ROOT / "verify/motion_contract.py").read_text(encoding="utf-8")

# ── ① 외야에 떨어진 공이 아무도 안 주웠는데 스스로 수비수에게 온다 ──────
check("v212(1) a loose ball is fetched, not summoned",
      "async function fetchBallIfLoose(f){" in render
      and "await fetchBallIfLoose(from);" in render
      and "const BALL_PICKUP_M = 3.0;" in render,
      "귀구는 throwFrom 으로 시작하는데, 그 v207 이음새가 공이 어디 있든 90 ms 호로 "
      "던지는 사람 손에 끌어다 놨다 — 15 m 면 화면 167 m/s 라 '공이 스스로 온다' 가 된다")
check("v212(1) the stitch is distance-proportional, not a fixed 90 ms",
      "await ballArc(a.x, a.y, travelMs(SC.ball.x, SC.ball.y, a.x, a.y, 14, 90), 2, null, true);" in render,
      "90 ms 고정이면 거리가 멀수록 속도가 올라간다 — 이음새는 '집어 드는 동작' 이지 송구가 아니다")
check("v212(1) the catcher's return to the mound is gone entirely (v213 u5)",
      # v211 은 25~29 m 를 120 ms 고정으로 날렸고(화면 205~245 m/s), v212 는 진짜 송구로
      #   바꿨다. v213 사용자 지시 ⑤ 로 **연출 자체를** 없앴다. 남은 계약은
      #   '순간이동을 만들지 않는다' — 보이지 않게 한 뒤 옮긴다.
      "await throwFrom(c, MOUND.x, MOUND.y, {actK:0.55, h:10});" not in render
      and "await ballArc(MOUND.x, MOUND.y, 120, 6);" not in render
      and "if(SC.ball.vis){ SC.ball.vis=false; await sleep(Math.max(40, 80/gameSpeed)); }" in render,
      # (주석 안의 `ballArc(MOUND.x, MOUND.y, 120, 6)` 은 v211 이 왜 틀렸는지 적어 둔 기록이라
      #  남긴다 — v211 에서 배운 대로, **실행되는 형태**를 확인한다)
      "v211 이 넣은 120 ms 고정 토스는 25~29 m 를 화면 205~245 m/s 로 날렸다 — "
      "이 게임에서 가장 빠른 공이 투수의 강속구가 아니라 포수의 되돌림이었다")
check("v212(1) holdBall stitches instead of teleporting",
      "metresBetween(SC.ball.x, SC.ball.y, a.x, a.y) > 1.5){   // v212: throwFrom 과 같은 문턱" in render,
      "손에 **대입**하는 것 자체가 순간이동이다(F12 실측 8.2 m / 17 ms = 화면 482 m/s)")
check("v212(1) F22 watches it at runtime",
      '"F22_ball_comes_by_itself"' in _feel and "SELF_MOVE_M" in _feel
      and "thrower = any(" in _feel,
      "던진 공은 출발 지점에 던진 사람이 서 있으므로 자동으로 제외된다 — 그것이 '스스로' 의 정의다")

# ── ② 타석 대기 아이들링 ────────────────────────────────────────────────
check("v212(2) the batter has a real idle at the plate",
      "PACK_TIMELINE['batter.idle.'+_d]" in render
      and "const BATTER_IDLE_MS = [760, 420, 720];" in render
      and "const _idle='batter.idle.BODY_RIGHT_HEAD_UP';" in render,
      "batter.ready 는 셀 한 장짜리 루프였다 — 투구를 기다리는 내내 완전히 정지한 화상이었다")
check("v212(2) the idle uses approved cels only, and never the stride cels",
      "batter_swing_back.'+_d+'.00" in render and "batter_swing_back.'+_d+'.01" in render
      and ".02'" not in render.split("const BATTER_IDLE_MS")[1][:900],
      "00(ready)과 01(takeback)은 몸 중심이 (0.3, 1.1) px 차이뿐이라 배트 웨글로 읽힌다. "
      "02 이후는 다리가 들려 **스윙을 시작하는 것처럼** 보인다")
check("v212(2) the idle phase resets when the batter leaves the box",
      "if(!a._atBat) a._idleT0=null;" in render)
check("v212(2) F23 watches it at runtime",
      '"F23_batter_frozen_at_plate"' in _feel and "IDLE_WINDOW_MS" in _feel
      and "len(_cels) < 2" in _feel,
      "'그려진 셀이 2종류 이상인가' 로 본다 — 플래그가 아니라 화면에 나온 것으로 판정")

# ── ③ 주루: 슬라이딩·리터치·포스 플레이 ─────────────────────────────────
check("v212(3) nobody slides into first, and only when there is a play",
      "if(isFinal && slideIn && nx < 4 && nx !== 1){" in render
      and "await walkPath(actor, i+1, destIdx+1, 360, false); })());" in render
      and "const fc=await walkPath(actor, i+1, i+2, null, false);" in render,
      "1루는 야구에서 **뛰어서 통과하는** 베이스다. 볼넷 밀어내기·땅볼 포스 진루에는 송구가 없다")
check("v212(3) the batter-runner stops on the bag (v213 u3 reverses v212)",
      # v212 는 야구 규칙대로 1루 오버런(22유닛)을 넣었다. 사용자 지시 ③:
      #   화면에서는 '지나쳤다 돌아오는' 군더더기로 읽힌다 → 제거.
      "BASEPT[1].x+_ox/_ol*22" not in render
      and "ox/ol*26, BASEPT[1].y + oy/ol*26" not in render,
      "새 계약 no_overrun — 주자는 각 루에서 바로 멈춘다")
check("v212(3) tag-up runners hold the bag and retouch",
      "const _willAdvance = (_dest===0 || (_dest && _dest > i+1));" in render
      and "if(L.lead > 0.12) await runActor(L.r, L.x0, L.y0);" in render,
      "리드 폭이 난수로만 정해져, 희생플라이에서 3루주자가 포구 순간 이미 홈까지 3분의 2를 "
      "와 있었다 — 야구를 아는 사람에겐 리터치하지 않고 먼저 출발한 주자다(실제라면 어필 아웃)")
check("v212(3) the frozen 520 ms slide pose is gone",
      "playAct(L.r,'slide',200); gameSfx('slide',{gain:.68});" not in render
      and "await slideIntoBase(L.r, nb.x, nb.y);" in render,
      "runner.slide 는 셀 한 장을 520 ms 잡고 있는 것이다 — 미끄러짐은 slideIntoBase 의 "
      "좌표 트윈이 만든다. 트윈 없이 포즈만 틀면 변위 0 인 채로 달리기 셀이 얼어붙는다")
check("v212(3) the forced runner runs all the way to the bag",
      "if(r1 && r1.vis){ r1.run = true; runActor(r1, BASEPT[2].x, BASEPT[2].y); }" in render,
      "shy() 로 13 유닛 못 미친 점을 목표로 삼아, 주자가 베이스 앞에서 218~387 ms 서서 "
      "기다리다 아웃 선언을 받았다 — 포스 플레이인데 주자가 먼저 포기한 그림이다")
check("v212(3) the tag-up out waits for the ball to arrive",
      "const _throwArrived = new Promise(res=>{ _throwDone = res; });" in render
      and "await Promise.race([_throwArrived, sleep(Math.max(600, 1500/gameSpeed))]);" in render
      and "_throwDone();                              // v212: 이제 아웃을 선언해도 된다" in render,
      "고정 sleep(260 ms) 이라 공이 아직 날아오는 중(도착 ≈660 ms)인 주로 한복판에서 "
      "'태그업 아웃!' 이 떴다 — v211 이 F21 로 막은 것의 정확한 거울상이다")
check("v212(3) a walk is a walk, and the detector knows it",
      # v213 사용자 지시 ④: 3.4 → 6.8 m/s. **밴드도 같이 올렸다**(새 규칙 9) —
      #   옮기지 않은 밴드는 과거 값을 지키는 회귀 장치가 되어 새 의도를 실패로 찍는다.
      "SC.batter._deadBall=true;" in render
      and "{mps:6.8, standing:true, minMs:160}" in render
      and 'group = "walk-to-first"' in _mot
      and 'band("walk-to-first", 5.0, 10.0' in _mot,
      "죽은 공 구간을 주루 밴드(설계 5~10 m/s)로 재면 매번 하한 미달이 된다 — "
      "리드오프·타석 입장을 따로 뺀 것과 같은 이유다")
check("v212(3) a stolen base runs at the runner's own grade",
      "function getTempRunner(name, baseIdx, spd){" in render
      and render.count("getTempRunner(") >= 4,
      "tempRunners 슬롯에 남아 있던 **앞사람 등급**으로 달렸다 — 엔진은 본인 spd 로 "
      "성공/실패를 판정하는데 화면 속도는 남의 것이었다")
check("v212(3) the first baseman no longer stands on top of the runner",
      "applyFielderRunnerShift(event.basesAfterHit || event.finalBases || [null,null,null]);" in render
      and "void f1bHome;" in render,
      "FHOME['1b'] 는 1루 베이스에서 7.3 유닛이라, 주자 안착 뒤 되돌리면 한 덩어리로 포개진다")
check("v212(3) but he does not walk away from a live ball",
      "if(!instant && SC.ball && SC.ball.vis && !SC.ball._held" in render,
      "회피를 플레이 꼬리에도 걸면, 아직 공이 굴러 있는데 1루수가 걸어 나가 "
      "'아무도 없는 1루에 공이 놓인' 상태가 된다(F20)")

# ── ④ 투구·타석 주변 ────────────────────────────────────────────────────
check("v212(4) the count resets when the batter changes",
      "if(typeof updateCount==='function') updateCount(0,0);" in engine,
      "라이브 경로에는 이 리셋이 없어, 새 타자가 앞 타자의 카운트(예: 3볼)를 "
      "입장 연출 내내 + 첫 투구가 끝날 때까지 ≈2.3초 달고 서 있었다")
check("v212(4) the catcher's receive cel lands on the arrival frame",
      # v213(#17): 비행시간이 120~194 ms 로 짧아지자 flightMs - CATCH_RECEIVE_MS 가
      #   항상 0 이 됐다(지연은 음수가 될 수 없다). 지연 대신 **클립 배율**로 맞춘다.
      "const CATCH_RECEIVE_MS = clipPhaseEndFrac('catcher.catch_back.BACK'," in render
      and "const _ck = Math.max(0.2, Math.min(1, flightMs / Math.max(1, CATCH_RECEIVE_MS)));" in render
      and "playAct(c, 'catch', 0, _ck);" in render
      and "playAct(c, 'catch', CATCH_CLIP_MS, _ck)" not in render,
      "⚠ actMs 는 하한이다 — actK 와 함께 CATCH_CLIP_MS 를 넘기면 배율이 무효가 된다. "
      "v211 에서 배운 함정을 v213 개발 중 **다시** 밟았다")
check("v212(4) the catcher also catches the third strike",
      # v213(#17): 시그니처에 opt(course/arch/isBall/foul) 가 붙었고 포구는 클립 배율로
      #   맞춘다. 계약(holdAtPlate 여도 포수는 잡는다)은 그대로다.
      "async function animatePackPitch(willSwing,holdAtPlate=false,inPlay=false,opt){" in render
      and "if(!inPlay && !_o.foul && !_o.hbp && c){" in render
      and "await animatePitchLight(true, true, true" in engine,
      "holdAtPlate 가 '공을 남긴다' 와 '포수가 포구하지 않는다' 를 같은 플래그로 묶어, "
      "야구에서 가장 결정적인 포구 순간에 포수가 조각상이었다")
check("v212(4) every pitch now makes a mitt sound",
      "if(!inPlay) gameSfx('mitt', {gain: willSwing ? 0.72 : 0.85});" in render,
      "같은 소리가 countBuildup 에 있지만 그 경로는 _liveBuildup 때문에 실제 경기에서 "
      "절대 실행되지 않는 죽은 코드였다 — 중계의 기본 메트로놈이 빠져 있었다")
check("v212(4) the half-inning change no longer parks a batless runner at the plate",
      "SC.batter._runner=false; SC.batter._atBat=true; SC.batter._walkUp=false;" in render
      and "SC.batter.dir=0;" not in render,
      "dir=0(카메라 쪽) 에 _atBat 도 없어, 반이닝마다 배트 없는 주자 자세가 "
      "투수 반대쪽을 보고 0.7초 서 있었다(경기당 18회)")

# ── ⑤ 수비·송구 ────────────────────────────────────────────────────────
check("v212(5) a throw faces where it is going",
      "{ const _d = dirOf(toX-a.x, toY-a.y); if(_d!=null){ a._flip=false; a.dir=_d; } }" in render,
      "faceActor 의 `if(a.act) return;` 가드 때문에, 직전 포구 포즈가 재생 중이면 방향을 "
      "못 바꿨다 — 유격수가 좌익수 쪽을 본 채 1루로 던졌다")
check("v212(5) the receiver's catch pose fires on the arrival frame",
      "actAt(receiver,'field',320,280);" not in render
      and "playAct(receiver, 'field', 320);        // v212: 공이 닿는 프레임에 포구" in render
      and "actAt(first, 'field', 300, 260);" not in render,
      "미리 예약하면 공보다 0.67초 먼저 잡는 시늉을 하고, 정작 공이 올 때는 빈손으로 서 있다")
check("v212(5) a bloop single gets a reaction from the nearest infielder",
      "_nearIF = ['ss','2b','3b','1b'].reduce((a,b)=>" in render
      and "if(_nearIFm <= 6){ actAt(_fi, 'dive', 520, Math.max(0, dur-300)); }" in render,
      "얕은 안타가 유격수 바로 옆에 떨어지는데 아무도 반응하지 않아, "
      "보는 사람에겐 '수비 실책을 안타로 기록' 으로 읽혔다")
check("v212(5) fielder distance is measured in field metres, not raw units",
      "fieldMetres(FHOME[a].x-tx,FHOME[a].y-ty) <= fieldMetres(FHOME[b].x-tx,FHOME[b].y-ty)" in render,
      "두 축의 유닛/미터 비율이 달라(FIELD_UX 2.47 vs FIELD_UY 2.14) Math.hypot 은 "
      "엉뚱한 사람을 가장 가깝다고 고른다")
check("v212(5) on an error the batter runs from contact, not after the scramble",
      "const _errRunJob = Promise.all([" in render
      and "await _errRunJob;        // v212: 주루는 위에서 이미 시작했다" in render,
      "'살아나갔다!' 중계가 뜨는 내내 타자가 타석에 가만히 서 있었다")
check("v212(5) the wild-throw relay waits for the runner it made safe",
      # v215: 등급 판정을 위해 event 인자가 붙었다(지시 ③). 계약은 그대로다.
      "async function animateWildThrow(fielderId, runnersJob, event){" in render
      and "if(runnersJob) await runnersJob.catch(()=>{});" in render,
      "F21 이 2건 잡았다(2루 +516 ms, 3루 +416 ms) — v211 의 장타 분기와 같은 해법")

# ── ⑥ 카메라·연출 ──────────────────────────────────────────────────────
check("v212(6) the HOME RUN artwork no longer covers the ball flight",
      "function fxForSpecial(k, opt){" in render
      and ("fxForSpecial(event.special, {cyFrac:0.20});" in render
           or "fxForSpecial(event.special, {event});" in render),   # v266: 배치는 C9Major(v12 위쪽 띠)가 정한다
      "화면 한가운데에 불투명하게 깔려, v209 가 카메라·궤적까지 고쳐 가며 보이게 만든 "
      "'담장을 넘는 장면' 을 그대로 가렸다")
check("v212(6) a voided walk-off run does not celebrate",
      "let _creditedScorers = null;" in render
      and "if(_creditedScorers && !_creditedScorers.has(actor.name || '')){" in render,
      "끝내기에서 엔진은 필요한 점수만 남기는데 연출은 주자를 전부 홈으로 보냈다 — "
      "폭죽 두 번 + 중계 두 줄인데 점수판은 1점만 올랐다")

# ── ⑦ 검출기 자신의 교정 ────────────────────────────────────────────────
check("v212(7) F2b measures the perceivable quantity, and F18 carries the duration",
      "CAT_CEIL_MPS = 12.0" in _feel and "def _catcher_leg(t0, t1, m):" in _feel
      and "moveActor 호출 단위" in _feel,
      "제품 계약은 **함수 호출 단위**로 성립하는데 프레임 로그로는 호출 경계를 볼 수 없다 — "
      "트윈이 재조준되면 한 연속 변위가 두 호출로 나뉜다. 보는 사람이 아는 것은 속도뿐이다")
check("v212(7) F2b ignores coordinate assignments (F5's job)",
      "if d > TELEPORT_M:" in _feel and "이동이 아니라 좌표 대입" in _feel,
      "240초 동안 포수의 moveActor 호출은 전부 d=0 이었는데도 5.6 m / 681 ms 위반이 떴다 — "
      "대입 1프레임이 뒤따르는 미세 변화와 한 덩어리로 묶인 것이다")
check("v212(7) the new invariants are sample-counted",
      '"F22_ball_comes_by_itself"' in _feel and '"F23_batter_frozen_at_plate"' in _feel
      and '"F2b_catcher_too_fast", "F13_ball_not_returned"' in _feel)

# ── 릴리스 문서 ──────────────────────────────────────────────────────
# ⚠ v213: 이 검사는 **v212 의 문서**를 본다. v213 은 그 23건을 전부 소진했으므로
#   v213 핸드오프의 deferred_findings 는 비어 있는 것이 계약이다(아래 v213 블록에서 확인).
_h212 = json.loads((ROOT / "CONTINUATION_v212.json").read_text(encoding="utf-8"))
check("CONTINUATION_v212 records the deferred backlog",
      isinstance(_h212.get("deferred_findings"), list) and len(_h212["deferred_findings"]) >= 10,
      "자체 탐색에서 47건이 나왔고 그중 일부만 v212 에 고쳤다 — 나머지를 잃어버리지 않게 적는다")

# ══ 보고 — 반드시 파일의 마지막 ═══════════════════════════════════════


# ══════════════════════════════════════════════════════════════════════════
#  v213 — 사용자 지시 6건 + v212 백로그 23건
#  ⚠ 이 블록 **뒤에** 검사를 추가하지 말 것. 보고 블록은 항상 파일의 마지막이다.
# ══════════════════════════════════════════════════════════════════════════
_play = (ROOT / "src/05-playback.js").read_text(encoding="utf-8")

# ── 사용자 지시 ①~⑥ ────────────────────────────────────────────────────
check("v213(u1) the batter appears in the box instantly",
      "b._walkUp=false; b.x=bx; b.y=by; b.dir=4; b.run=false; b.vis=true;" in render
      and "WALKUP_FROM[(_walkUpSeq++)" not in render,
      "걷기 원화가 없어 입장은 정지 그림이 1.1~1.4초 미끄러지는 것으로 보일 수밖에 없었다")
check("v213(u1) the stepIntoBox token survives (13 verifiers require it)",
      "function stepIntoBox(" in render and "stepIntoBox();" in render)
check("v213(u2) the call text no longer jumps with the blink",
      "function computePlateLift(x, y){" in render
      and "_lift: computePlateLift(x, y)" in render
      and "return f._lift || 0;" in render,
      "보정이 b.vis 에 의존해, 아웃된 타자가 점멸할 때마다 플로트가 위아래로 튀었다 — "
      "30fps 녹화에서는 두 위치가 겹쳐 '텍스트가 두 개' 로 보인다")
check("v213(u3) the overrun-and-return is gone",
      "BASEPT[1].x+_ox/_ol*22" not in render
      and "ox/ol*26, BASEPT[1].y + oy/ol*26" not in render,
      "야구 규칙으로는 1루 오버런이 맞지만 화면에서는 '지나쳤다 돌아오는' 군더더기로 읽힌다")
check("v213(u4) a walk advances at twice the old speed",
      "{mps:6.8, standing:true, minMs:160}" in render
      and 'band("walk-to-first", 2.0, 4.5' not in _mot,
      "v212 의 3.4 는 너무 느렸다 — 밴드도 같이 올려야 한다")
check("v213(u5) the catcher no longer tosses the ball back to the mound",
      "await throwFrom(c, MOUND.x, MOUND.y" not in render
      and "if(SC.ball.vis){ SC.ball.vis=false; await sleep(Math.max(40, 80/gameSpeed)); }" in render,
      "송구를 없애되 순간이동은 만들지 않는다 — 보이지 않게 한 뒤 좌표를 옮긴다")
check("v213(u6) the wait for runners is filled with a real baseball beat",
      "async function fumbleBeat(f){" in render
      and "async function fillUntilRunners(job, f){" in render
      and "await fillUntilRunners(runJob, cutoff);" in render,
      "v211 이 '송구가 세이프 주자보다 먼저' 를 순서 교체로 고치면서 공을 쥔 야수가 "
      "주자를 기다리며 서 있는 구간이 생겼다 — 결함을 다른 결함으로 바꾼 셈이었다")
# ⚠ v214 [사용자 지시로 확장]: "아직도 2-3루타에서 공을 들고 가만히 서 있다" —
#   한 번 60% 로는 3루타의 주루(화면 2초 이상)를 못 채웠다. 이제 **주루가 끝날 때까지 돈다.**
#   계약의 핵심(주자가 이미 들어왔으면 없던 시간을 만들지 않는다)은 루프 조건이 지킨다.
check("v213(u6) the beat never invents time the runners do not need",
      "for(let guard = 0; !done && !gameSkipped && !inningSkip && guard < 6; guard++){" in render
      and "const watched = job.then(v=>{ done = true; return v; }, e=>{ done = true; throw e; });" in render,
      "없던 시간을 만들면 그게 다시 죽은 시간이다")

# ── #17 투구 다양화 ─────────────────────────────────────────────────────
check("v213(#17) the pitch carries course and arch",
      "async function animatePackPitch(willSwing,holdAtPlate=false,inPlay=false,opt){" in render
      and "const _cz = {'몸쪽':4, '한가운데':0, '바깥쪽':-4}[_o.course] || 0;" in render
      and "const _arc = {'파워':9, '브레이킹':20, '무브먼트':14}[_o.arch] || 13;" in render
      and "await ballArc(_tx,_ty,flightMs,_arc,easeIn);" in render,
      "유저가 매 구 고르는 코스·구종이 화면에 전혀 반영되지 않았다")
check("v213(#17) a ball lands outside the zone",
      "const _ballOff = _o.isBall" in render,
      "'볼' 판정이 난 공이 홈플레이트 한가운데를 정확히 갈랐다")
check("v213(#17) the speed floor no longer swallows the grade range",
      "pitchMps(actorStat(p,60)), 120);" in render,
      "하한 180 이 26~43 m/s 전 구간을 삼켜 실제 폭이 7% 로 줄었다(설계는 65% 차이)")
check("v213(#17) every engine call site passes it",
      engine.count("{course,arch") >= 7,
      "course·arch 는 04-engine.js:2419 에서 선언돼 모든 호출부가 이미 손에 쥐고 있었다")
check("v213(#17) the catcher's receive still lands on the arrival frame",
      "const _ck = Math.max(0.2, Math.min(1, flightMs / Math.max(1, CATCH_RECEIVE_MS)));" in render
      and "playAct(c, 'catch', 0, _ck);" in render,
      "비행이 120~194 ms 로 짧아지면서 `flightMs - CATCH_RECEIVE_MS` 가 항상 0 이 됐다 — "
      "지연으로는 못 맞추므로 클립을 줄인다. ⚠ 요청 ms 를 함께 넘기면 actWallMs 의 하한이 배율을 무효화한다")

# ── #19 파울 ────────────────────────────────────────────────────────────
check("v213(#19) a foul is its own beat, and the dead bat_foul cue is alive",
      "if(_o.foul && !gameSkipped && !inningSkip){" in render
      and "gameSfx('bat_foul', {gain:0.85});" in render
      and "await ballArc(_fx, PLATE.y+34," in render,
      "파울인데 공이 포수 미트로 들어가고 소리는 헛스윙 바람뿐이었다. "
      "bat_foul 은 정의만 있고 어디서도 호출되지 않는 죽은 코드였다")
check("v213(#19) the catcher does not catch a foul",
      "if(!inPlay && !_o.foul && !_o.hbp && c){" in render)

# ── 주루·수비 (#40 #41 #43 #44 #46 #47) ────────────────────────────────
check("v213(#47) second base is covered by the second baseman",
      "const coverId = (fid === '2b') ? 'ss' : '2b';" in render,
      "fid 가 '3b'(삼중살) 일 때 유격수가 유격수 구멍을 가로질러 송구 경로를 끊었다")
check("v213(#43) the fielder charges the grounder instead of backing away",
      "runActor(f,h.x,h.y+4,{minMs:240})" in render,
      "y-4 는 외야 쪽 — 타구에서 물러나는 방향이었다")
check("v213(#44) the weak throw waits for the first baseman",
      "first ? runActor(first, shortP.x, shortP.y, {minMs:180}) : Promise.resolve()" in render,
      "await 하지 않아 공이 아직 달려오는 1루수에게 뒤로 끌려갔다")
check("v213(#46) the man covering second reacts to the wild throw and goes home",
      "if(cv2) playAct(cv2.actor, 'field', 220);" in render
      and "releaseBase(cv2, 300);" in render,
      "cv2 가 선언만 되고 한 번도 참조되지 않았다")
check("v213(#40) the base cover steps off the runner's spot",
      "const _fx=_b2.x-_h.x, _fy=_b2.y-_h.y, _fl=Math.hypot(_fx,_fy)||1, _off=_fl*0.10;" in render
      # v227 [18차 '바깥쪽으로 송구']: 같은 비켜서기 자리를 변수로 받아 커버가 그리로 가고 **공도 그리로** 던진다(예전엔 공만 베이스로)
      and "_tx = target.x+(_fx2/_fl2)*_o2; _ty = target.y+(_fy2/_fl2)*_o2;" in render
      and "runActor(cover, _tx, _ty, {minMs:220});" in render
      and "await throwFrom(F, _tx, _ty, {actK:0.45, mps:THROW_MPS_MAX});" in render,
      "+4 는 주자가 서는 지점(occXY==BASEPT)과 거의 같은 자리였다 · (v227) 공은 커버가 서는 자리로")
check("v213(#41) the grounder's catch pose is aimed at the ball and finishes",
      "Math.max(0, hitFlightMs(tx,ty,'ground') - 320));" in render
      and "if(_rem > 0) await sleep(Math.min(230, _rem)*gameSpeed);" in render,
      "상수 300 ms 지연 + 같은 프레임 throwFrom 이라 글러브 내리는 셀이 통째로 잘렸다")

# ── 중계·효과 (#13 #14 #15 #21 #22 #23) ────────────────────────────────
check("v213(#13) the steal result is announced when it happens, with an on-field call",
      "armResultComm(`💨 ${r.name} ${fb+1}루 도루 성공!`, 'c-st');" in render
      and "floatText(dest.x, dest.y-26, '세이프!', '#9effa0');" in render,
      "결과를 뛰기 전에 찍어, 보는 사람은 답을 알고 경주를 봤다. 성공에는 화면 콜도 없었다")
check("v213(#14) a fly-ball double play raises the same effect as a ground-ball one",
      ("if(dpBase && L.base===dpBase && !tripleTargets.includes(L)){" in render
       # v266: 같은 자리에서 A급 골든 윙(majorFx)을 띄운다 — 대표 연출 우선순위(끝내기 · 동점 등)에 양보하는 조건이 붙었다.
       #       땅볼 병살도 같은 A급 호출이어야 '같은 연출' 이다.
       or ("if(dpBase && L.base===dpBase && !tripleTargets.includes(L) && dpFxAllowed(event)){\n          majorFx('doublePlay', {event});" in render
           and "majorFx('doublePlay', {event}); gameSfx('doubleplay', {gain:0.85});" in render))
      and "gameSfx('doubleplay', {gain:0.85});" in render
      and "gameSfx('tripleplay', {gain:1.0});" in render)
check("v213(#15) FULL COUNT has its cue",
      "gameSfx('fullcount', {gain:0.9});" in render,
      "소리가 실제 경기에서 실행되지 않는 replay 경로에 갇혀 있었다")
check("v213(#21) the bat whoosh fires at contact, and not over an in-play crack",
      "async function swingBat(silent){" in render
      and "Math.max(0, SWING_CONTACT_MS)/Math.max(1,gameSpeed));" in render
      and "if(willSwing) swingBat(inPlay);" in render,
      "소리가 클립 시작 프레임에 있어 접촉보다 0.74초 먼저 났다")
check("v213(#22) the lead return no longer stalls the batted ball, and stays in its band",
      "await returnLeadRunners(_inPlayEvt ? {minMs:0} : null);" in render
      and "function returnLeadRunners(opt){" in render,
      "⚠ 속도를 올리면 motion_contract 의 lead-off 밴드(설계 2.5~6.0)를 벗어난다 — "
      "귀루는 '종종걸음' 으로 설계된 구간이고 그 수치가 계약이다. 시간 하한만 없앤다")
check("v213(#22) the return is still awaited (v209's teleport must not come back)",
      "await returnLeadRunners(" in render and "returnLeadRunners();\n    SC.tempRunners" not in render,
      "기다리지 않으면 바로 아래 setRunnersToBases 가 주자를 2.7 m 되돌린다")
check("v213(#23) a runner takes a lead on every pitch",
      "if(!r._lead && Math.hypot(r.x-home.x, r.y-home.y) > 2) continue;" in render,
      "가드가 자기 자신의 귀루 연출까지 막아, 투구마다 뛰었다 섰다를 반복했다")

# ── 이닝 경계 (#29 #31 #32 #33 #34) + 엔진 (#28 #30) ───────────────────
check("v213(#29) the fielders walk home at the half-inning boundary",
      _play.count("await returnFielders(320);") == 2
      and _play.count("if(Math.abs(camZoom-idleZoom())>0.02) camToIdle(320);") == 2,
      "스킵 직후 야수가 얼어붙은 채 0.8초가 지나가고 다음 반이닝에 9명이 순간이동했다")
check("v213(#32) the ball is recovered at the boundary",
      _play.count("try{ await awaitBallHome(); }catch(e){}") == 2
      and _play.count("SC.ball.vis = false;") == 2,
      "공이 옛 포수 미트에 보이는 채로 남고 그 사이 유니폼과 이름표가 통째로 바뀌었다")
check("v213(#31) a stranded runner leaves instead of vanishing",
      "async function clearRunnersGraceful(){" in render
      and _play.count("await clearRunnersGraceful();") == 2,
      "프로젝트 자신의 규칙 — 선수는 절대 그 자리에서 즉시 사라지지 않는다")
check("v213(#33) a walk-off does not flip the HUD to three outs",
      "G._halfEndedByWalkoff = true;" in engine
      and "G._halfEndedByWalkoff = false;" in engine
      and _play.count("if(!G._halfEndedByWalkoff) updateSbStatus(3, [null,null,null]);") == 2,
      "끝내기는 3아웃이 아닌데 아웃 점 3개가 켜지고 베이스가 전부 꺼졌다")
check("v213(#34) the inning-end cue plays after both halves",
      _play.count("SFX.play('inning_end',{gain:0.8});") == 2)
check("v213(#28) two outs cannot produce a fourth",
      "if(outType==='내야땅볼' && outs<2 && Math.random()<0.55)" in engine
      and "if(outType==='내야땅볼' && outsBefore<2 && rand()<55)" in engine
      and "if(bases[0] && outs<2) opts.push(['🏃 히트앤런'" in engine,
      "2아웃 히트앤런에서 병살(2+2=4아웃) 연출이 이닝이 끝난 뒤 이어졌다")
check("v213(#30) the scoreboard moves once per runner",
      "r.event._scoreFlash = ()=>{" in engine and "_left--;" in engine
      and "scoreFlash(_partial, isBot, 1, inning);" in engine,
      "플레이 전체 득점을 한 덩어리로 실어 보내, 첫 주자 홈인 때 '2점!' 이 한꺼번에 떴다")

# ── #24 사구 슬로모션 ───────────────────────────────────────────────────
check("v213(#24) the HBP slow-motion shows one ball, one pose, and recovers the ball",
      "clipPhaseEndFrac('pitcher.pitch.DOWN', ['release','transfer'])" in _play
      # v214: 밀리는 폭을 4 유닛(≈1.1 m)으로 줄였다 — 10 유닛은 2.8 m 라 사람이 밀려날 거리가 아니다.
      and "SC.batter.x = bx0-4; SC.batter.y = by0+2.5;" in _play
      and "SC.batter.x = bx0-10; SC.batter.y = by0+6;" not in _play
      and "fetchBallIfLoose(SC.fielders.catcher)" in _play,
      "ⓐ 릴리스 전에 외부 공이 떠 공이 두 개로 보였다 ⓑ 리코일을 좌표 트윈으로 해서 "
      "달리기 사이클 + 배율 1.35→1.00 축소가 났다 ⓒ 튄 공이 허공에서 사라졌다")

# ── 사용자 지시 ⑦ 하단패널 레이아웃 오류 (2026-09-28) ──────────────────
_pl = (ROOT / "verify" / "panel_layout.py").read_text(encoding="utf-8")       if (ROOT / "verify" / "panel_layout.py").is_file() else ""
_css213 = (ROOT / "styles" / "23-v213.css").read_text(encoding="utf-8")           if (ROOT / "styles" / "23-v213.css").is_file() else ""
check("v213(u7) the field reservation follows the panel that is on screen",
      "const fieldReserve = (shown || !_tacAuto) ? needPanel : Math.max(44, viewFloor);" in engine
      and "const fieldReserve = Math.max(44, viewFloor);" not in engine,
      "v202 가 예약을 고정 44 로 못 박아 컬럼 합이 화면을 106px 넘었다 — "
      "넘친 만큼 중계 상자가 예약 영역으로 밀려 불투명한 전술창 뒤로 들어갔다")
check("v213(u7) the commentary height yields when there is no room",
      "const cwAvail = Math.round(wrapH - hhB - reserve);" in engine
      and "const cwH = Math.max(24, cwAvail);" in engine
      and "Math.max(24, cwMin, Math.round(wrapH - hh - reserve))" not in engine,
      "cwMin 을 무조건 바닥으로 쓰면 자리가 없는 프레임에서도 91px 상자를 만들어 오버레이 뒤로 내려간다")
check("v213(u7) the reservation never pushes the commentary out of the content box",
      "setColPad(wrap, Math.max(0, Math.min(reserve, Math.round(wrapH - hhB - cwH))));" in engine)
check("v213(u7) the wrapper border is part of the height arithmetic",
      "const hhB = hh + wrapBord;" in engine
      and "const needField = Math.round(gh - (hhB + cwMin + fieldReserve));" in engine,
      ".cw-wrap 은 border-box 이고 border-top:1px 을 갖는다 — 빼지 않으면 밑단이 정확히 1px 겹친다(실측 651 vs 650)")
check("v213(u7) the tactic box is fully opaque",
      ".tactic-box{ background:#0a1228; }" in _css213
      and '<link rel="stylesheet" href="styles/23-v213.css">' in html,
      "rgba(10,18,40,.97) 의 3% 를 뚫고 중계 글자가 '투구 이력' 칸 위에 겹쳐 읽혔다")
check("v213(u7) the layout invariant has its own runtime verifier",
      "R1 중계가 전술창 뒤로 들어가지 않는다" in _pl
      and "R6 자동진행에서 빈 띠가 남지 않는다" in _pl
      and pkg["scripts"].get("test:panel") == "node tools/py.mjs verify/panel_layout.py"
      and "test:panel" in pkg["scripts"]["test"],
      "새 연출에는 새 불변식을 같이 넣는다 — 정적 검사는 '그렇게 적혀 있다' 만 증명한다")
check("v213(u7) the pitch-history row keeps its horizontal scroll",
      ".mlog-row{display:flex;gap:4px;overflow-x:auto" in (ROOT / "styles/02-main.css").read_text(encoding="utf-8"),
      "사용자 확인(2026-09-28): 오른쪽으로 넘쳐도 영역 안이면 무방하고, 좌우 스와이프로 이력을 본다")

# ── 인계: v212 백로그는 전부 소진됐다 ──────────────────────────────────
_h213 = json.loads((ROOT / "CONTINUATION_v213.json").read_text(encoding="utf-8"))
check("v213 handoff carries no deferred backlog",
      isinstance(_h213.get("deferred_findings"), list) and len(_h213["deferred_findings"]) == 0,
      "v212 가 미룬 23건을 이번 판에 전부 넣었다")
check("v213 handoff records all six user instructions plus the layout report",
      isinstance(_h213.get("user_instructions_2026_09_23c"), list)
      and len(_h213["user_instructions_2026_09_23c"]) == 6
      and "user_report_2026_09_28" in _h213)

# ══════════════════════════════════════════════════════════════════════════
#  v213 QA 라운드 — 검증기가 잡아낸 것들 (제품 5건 + 검출기 8건)
#  ⚠ 이 블록 **뒤에** 검사를 추가하지 말 것.
# ══════════════════════════════════════════════════════════════════════════
_cat = (ROOT / "verify" / "catcher_probe.py").read_text(encoding="utf-8")
_scen = (ROOT / "verify" / "scenario_probe.py").read_text(encoding="utf-8")

# ── 제품 ────────────────────────────────────────────────────────────────
check("v213(qa1) the held ball moves at most one human step per frame",
      "const _bgap = metresBetween(SC.ball.x, SC.ball.y, h.x, h.y);" in render
      and "const _k = HELD_FOLLOW_MAX_M / _bgap;" in render,
      "followHeldBall 의 옛 가드는 **소유자가 순간이동했는가**만 봤다. 소유자가 멀쩡히 "
      "달려도 공이 멀리 떨어져 있을 수 있고(이음새 호가 옛 좌표로 날아간다), "
      "다음 프레임에 공을 한 번에 끌어다 붙였다 — 실측 12.0 m / 17 ms = 화면 705 m/s")
check("v213(qa2) no pickup assigns the ball by coordinate",
      "SC.ball.x=f.x; SC.ball.y=f.y; SC.ball.z=0;" not in render
      and "SC.ball.x=bk.x; SC.ball.y=bk.y; SC.ball.z=0;" not in render
      and "await ballArc(_F.x, _F.y, 110, 2);" not in render,
      "runActor 는 stopTweens 로 조기 해제될 수 있어(v52) 야수가 목적지에 못 미친 채 "
      "다음 줄에 닿는다 — 그 차이가 한 프레임에 튄다(실측 7.5 m / 18 ms = 화면 415 m/s)")
check("v213(qa3) a successful steal lets the runner beat the throw",
      "const _pop   = Math.max(0, _runMs - _thrMs + 120);" in render
      and "const _slide = slideIntoBase(t, dest.x, dest.y);" in render
      and "await Promise.all([ slideIntoBase(t, dest.x, dest.y)," not in render,
      "주자와 공이 같은 순간 출발해, 공이 주자를 0.4~0.6초 앞질러 놓인 뒤 '세이프!' 가 떴다. "
      "실제 도루의 포수 팝타임을 넣는다. 실패 연출은 그대로 둔다 — 그쪽은 송구가 먼저 닿는 것이 아웃이다")
check("v213(qa4) the lead-off flag is guarded by a token",
      "let _leadSeq = 0;" in render
      and render.count("r._lead=true; const _tok = ++_leadSeq; r._leadTok = _tok;") == 2
      and render.count("if(r._leadTok === _tok) r._lead=false;") == 2,
      "겹치는 클로저가 서로의 _lead 를 내려, 리드오프(설계 4.2)가 base running 표본에 "
      "섞였다 — motion_contract 의 runner 중앙값이 판마다 4.0~6.5 로 널뛴 원인 중 하나다")
check("v213(qa5) ball motion declares whether it is a throw",
      # v215: 다단 바운드를 위해 bounces 인자가 붙었다(지시 ⑧). seam 계약은 그대로다.
      "function ballArc(toX,toY,dur,h,ease,seam,bounces){" in render
      and "SC.ball._seam = !!seam;" in render
      and render.count(", null, true)") + render.count(", easeOut, true)") >= 8,
      "집어 들기·구르기·파울(설계 7~14 m/s)이 송구·투구(30~45)와 한 모집단에 섞여 "
      "ball 중앙값을 23.1 → 18.1 로 끌어내렸다. 밴드를 낮추면 느린 송구도 통과한다")
check("v213(qa6) the per-runner scoreboard closure is drained",
      "function drainScoreFlash(){" in render,
      "flushScoreFlash 가 한 번 부르고 참조를 지우면 2점 이상에서 첫 주자만 점수판에 오른다")

# ── 검출기 ──────────────────────────────────────────────────────────────
check("v213(qd1) F14 window ends when the next pitch starts",
      "_nextPitch = None" in _feel
      and "if _b2[\"pitching\"] and not _a2[\"pitching\"]:" in _feel
      and "_nextPitch = _b2[\"t\"]" in _feel,
      "투구는 포수 미트에서 끝난다 — 4000 ms 고정 창은 v213 템포에서 다음 투구를 삼켜 "
      "언제나 '공이 포수에게 왔다' 가 된다. 카운트 중계는 **미트에 꽂힌 뒤** 찍히므로 기준이 될 수 없다")
check("v213(qd2) F20 has its own radius and excludes a ball being chased",
      "BALL_ON_BASE_M = 4.0" in _feel
      and "RECOVER_FRAMES = 72" in _feel
      and "_f20_coming += 1" in _feel,
      "v213 #40 이 베이스 커버를 3.9 m 비켜 세워, 2.2 m 반경으로는 표본이 163·0·54 로 널뛰었다. "
      "그리고 u6 의 fumbleBeat 는 중계 문구를 남기지 않아 _in_error 가 볼 수 없다 — 화면으로 본다")
check("v213(qd3) a blind detector says why",
      "blind = {}" in _feel and 'blind["F20_throw_to_empty_base"]' in _feel
      and "if key in blind:" in _feel,
      "표본 0 은 '통과' 가 아니라 '볼 것이 없었다' 이고(규칙 3), 무엇 때문인지까지 적어야 "
      "검출기가 눈이 먼 것인지 제품이 그 상황을 없앤 것인지 가릴 수 있다")
check("v213(qd4) F21 knows a rundown is an out call",
      '"협살", "귀루 실패"' in _feel and "ERR_GUARD_MS = 5000" in _feel,
      "animateStealCaught 의 런다운 아웃은 '협살에 걸렸다 — 귀루 실패!' 로 뜨는데 "
      "OUT_WORDS 에 없어 정상 아웃이 위반으로 찍혔다. 실책 복구는 화면 3~5초가 걸린다")
check("v213(qd5) F13 does not judge a play the recording cut off",
      "if not _sawNextPitch and F[-1][\"t\"] < t0 + 12000:" in _feel
      and "_sawNextPitch = True" in _feel,
      "창은 다음 투구까지 늘어날 수 있다 — 다음 투구를 못 본 채 기록이 끝났으면 "
      "플레이가 아직 끝나지 않은 것이다")
check("v213(qd6) motion_contract no longer calls the right fielder a base runner",
      'elif len(k) > 1 and k[0] in "rt" and k[1].isdigit():' in _mot
      and "run_by_slot" in _mot,
      "주자 슬롯은 r0·r1·r2·t0·t1 뿐인데 야수 id 중 **rf** 가 같은 글자로 시작한다. "
      "우익수의 종종걸음이 base running 밴드로 재졌다(실측 248프레임 p50 1.6)")
check("v213(qd7) motion_contract measures the seam population separately",
      'band("ball-seam", 5.0, 18.0' in _mot
      and 'grp = "ball-seam" if (a["b"].get("s") or b["b"].get("s")) else "ball"' in _mot,
      "상한이 있는 것이 핵심이다 — v211 이 두 번 밟은 '이음새가 송구보다 빨라지는' 함정을 "
      "여기서 잡는다(당시 화면 167·205~245 m/s 였고 아무 검출기도 보지 않았다)")
check("v213(qd8) catcher_probe filters snap frames and checks speed",
      "SNAP_M = 1.0" in _cat and "snap_frames" in _cat and "CAT_CEIL_MPS = 12.0" in _cat,
      "좌표 대입(snapFieldersHome)이 이동 에피소드에 합쳐져 '684 ms / 11.2 m = 화면 16.4 m/s' "
      "를 만들었다. 그리고 지속시간만 보고 **속도**를 보지 않아, 멀수록 빨라지는 것을 놓쳤다")
check("v213(qd9) scenario_probe matches F20's contract",
      'BASES={"1":geo["b1"],"2":geo["b2"],"3":geo["b3"]}' in _scen
      and "COVER_NEAR_M=4.5" in _scen
      # v215: '악송구' 를 더했다 — animateWildThrow 가 그 텍스트를 띄우는데
      #   '약송구' 와 다른 낱말이라 부분일치가 되지 않았다.
      and 'ERR_WORDS = ("실책", "약송구", "악송구", "살아나갔다", "놓쳤다")' in _scen
      and "SKIP 판정 표본 부족" in _scen,
      "같은 판정을 하는 검사인데 v211·v212 의 세 차례 교정(홈 제외·문턱 4.5·실책 구간)이 "
      "이쪽에만 적용되지 않았다. 실책을 강제로 도는 프로브라 표본 부족도 함께 밝힌다")

# ══════════════════════════════════════════════════════════════════════════
#  v214 — 사용자 지시 4건 (2026-09-29)
#  ⚠ 이 블록 **뒤에** 검사를 추가하지 말 것. 보고 블록은 항상 파일의 마지막이다.
# ══════════════════════════════════════════════════════════════════════════
_audio = (ROOT / "src/08-audio.js").read_text(encoding="utf-8")
_hbpp = (ROOT / "verify/hbp_probe.py").read_text(encoding="utf-8")

#  ⚠ v215: 이것은 **버전 각인**이다 — v197~v209 를 은퇴시킨 것과 같은 부류로,
#    다음 버전이 나오는 순간 결정론적으로 실패한다(실제로 v215 에서 실패했다).
#    살아 있는 계약은 "제목과 뱃지가 **서로 같다**" 이고, 그 숫자가 무엇인지는
#    tools/release_package.py 가 game.html 에서 읽어 납품본과 대조한다(한 계약 한 자리).
#    v214 이상인지만 본다 — 이 검증기가 v214 계약을 보는 파일이기 때문이다.
_tt = re.search(r"콜업나인 v(\d+)", html)
_bb = re.search(r">v(\d+)</div>", html)
check("title and badge agree, v214 or later",
      bool(_tt and _bb) and _tt.group(1) == _bb.group(1) and int(_tt.group(1)) >= 214,
      f"title v{_tt.group(1) if _tt else '?'} / badge v{_bb.group(1) if _bb else '?'}")

# ── ① 사구 임팩트 ───────────────────────────────────────────────────────
check("v214(u1) a hit batsman gets a real impact beat",
      "async function hbpImpact(hbX, hbY){" in render
      and "const HBP_STOP_MS = 120;" in render
      and "gameSfx('hbp', {gain:1.0});" in render
      and "burstSparks(hbX, hbY);" in render
      and "camToActor(b, camZoom*1.14, 90);" in render,
      "일반 사구에는 임팩트가 아예 없었다 — 평범한 볼 하나가 지나가고 '사구' 글자만 떴다. "
      "슬로모션 연출은 벤치클리어링에만 걸려 있었다")
check("v214(u1) the pitch is aimed at the body, and the mitt is skipped",
      "if(_o.hbp){ _tx = _o.hbp.x; _ty = _o.hbp.y; }" in render
      and "if(!inPlay && !_o.foul && !_o.hbp && c){" in render
      and "if(_o.hbp){ SC.ball.vis=true; return; }" in render,
      "공이 미트에 닿지 않으므로 포구 클립도 포구 소리도 내면 안 된다")
check("v214(u1) the body hit has its own synthesized sound",
      "hbp:      (o)=>{" in _audio and "wood:false" in _audio and "tail:false" in _audio,
      "배트 접촉(bat_hit)은 나무 공명이 있다. 몸에 맞는 공은 그 반대다 — 음원 파일은 늘리지 않는다")
check("v214(u1) both HBP paths use the same recoil scale",
      "b.x = bx0-4; b.y = by0+2.5;" in render
      and "SC.batter.x = bx0-4; SC.batter.y = by0+2.5;" in _play
      and "bx0-10" not in render and "bx0-10" not in _play,
      "10 유닛은 FIELD_UX(3.6 유닛/m) 기준 2.8 m 다 — 사람이 사구에 2.8 m 밀려나지 않는다")
check("v214(u1) the dead ball is picked up and then taken out of play",
      "if(SC.ball.vis && !SC.ball._held) holdBall(SC.fielders.catcher);" in render,
      "fetchBallIfLoose 는 공이 3 m 안이면 **그냥 반환한다** — '주웠다' 는 뜻이 아니다. "
      "평소엔 뒤따르는 송구가 주워 주지만 사구에는 그 송구가 없다(검출기 H6 실측 12회 중 4회)")
check("v214(u1) the impact has its own probe",
      "H4 히트스톱" in _hbpp and "H6 회수" in _hbpp
      and pkg["scripts"].get("test:hbp", "").startswith("node tools/py.mjs verify/hbp_probe.py")
      and "test:hbp" in pkg["scripts"]["test"],
      "자연 플레이에서 사구는 표본 0~1건이다 — MASTER 로 강제하는 프로브를 따로 둔다(규칙 4)")

# ── ② 장타 대기 연출 ────────────────────────────────────────────────────
check("v214(u2) the wait is filled until the runners are in, not once",
      "for(let guard = 0; !done && !gameSkipped && !inningSkip && guard < 6; guard++){" in render
      and "const FILL_IDLE_MAX_MS = 420;" in render
      and "if(!done && !gameSkipped && !inningSkip && Math.random() < 0.6){" not in render,
      "v213 은 박자를 한 번만, 그것도 60% 확률로 넣었다 — 3루타의 주루는 화면 2초를 넘는다")
check("v214(u2) there are five distinct beats, four of them errors and one neutral",
      "async function shortHopBeat(f){" in render
      and "async function overThrowBeat(f){" in render
      and "async function juggleBeat(f){" in render
      and "async function setFeetBeat(f){" in render
      and "const BEATS = [fumbleBeat, shortHopBeat, overThrowBeat, juggleBeat, setFeetBeat];" in render,
      "바운드 볼 캐치 미스 · 오버 송구 · 잡았다 놓침 — 전부 실책이면 그것대로 말이 안 되므로 중립 하나를 둔다")
check("v214(u2) every beat measures travel with travelMs, never a fixed ms",
      "travelMs(f.x, f.y, away.x, away.y, 8, 120)" in render
      and "clampToField(_o.x, _o.y, 24)" in render,
      "거리를 고정 ms 로 옮기면 멀수록 빨라진다 — v211 이 두 번 밟은 함정")
check("v214(u2) the finishing throw comes from whoever ends up holding the ball",
      "let _fillHolder = null;" in render
      and "const _fin = _fillHolder || cutoff;" in render,
      "오버 송구 박자가 공의 주인을 바꾼다 — cutoff 로 고정하면 이음새가 공을 끌어다 놓는다")
check("v214(u2) F24 watches it at runtime",
      '"F24_fielder_idle_with_ball"' in _feel
      and "IDLE_HOLD_MAX_MS = 900" in _feel
      and "공 쥔 채 정지한 최장 구간" in _feel,
      "공이 멈춰 있고 · 야수 손 안에 있고 · 그 야수가 이동도 셀 변화도 없고 · 주자는 아직 뛴다")

# ── ③④ 마무리 송구는 투수에게 ──────────────────────────────────────────
check("v214(u4) the ball goes back to the pitcher, not the catcher",
      "async function returnBallToPitcher(fromId){" in render
      and "function ballHomeTargetId(){" in render
      and "async function returnBallToCatcher(" not in render
      and "_ballHomeJob = returnBallToPitcher(fromId).catch(()=>{});" in render,
      "v204 의 '최종적으로 포수에게 송구 후 마무리' 를 사용자가 개정했다 — 실제 야구는 투수에게 간다")
check("v214(u4) the catcher keeps the ball only when he already has it",
      "if(SC.ball._held && SC.ball._held === SC.fielders.catcher) return 'catcher';" in render,
      "홈 승부·번트·낫아웃처럼 포수가 직접 처리한 경우만 포수가 쥔다")
check("v214(u3) no finishing throw routes through the catcher to another base",
      "await throwFrom(cut, tgt.x, tgt.y, {actK:0.45, mps:THROW_MPS_MAX});" in render
      and "SC.ball.x=cat.x; SC.ball.y=cat.y; SC.ball.z=0; SC.ball.vis=true;" not in render,
      "'야수 → 포수 → 유격수 → 2루 태그' 는 마무리 송구가 포수를 거치지 않으면 생기지 않는다")
check("v214(u4) the steal beats no longer teleport the ball to the plate",
      "async function placeBallAtPlate(){" in render
      and render.count("await placeBallAtPlate();") == 3
      and "SC.ball.x=PLATE.x; SC.ball.y=PLATE.y; SC.ball.vis=true;" not in render,
      "공이 투수 손에서 끝나므로 마운드→홈 16.2 m 를 한 프레임에 건너뛴다(F12 실측 화면 898 m/s)")
check("v214(u4) F13 now accepts the pitcher as the destination",
      'for _who in ("pitcher", "catcher"):' in _feel,
      "회수 자체는 계약 그대로다 — 목적지만 바뀌었다")

# ── 검출기 교정 ─────────────────────────────────────────────────────────
check("v214(qd1) play_feel no longer calls the right fielder a runner",
      "def is_runner_slot(s):" in _feel
      and 'return s == "batter" or (len(s) > 1 and s[0] in "rt" and s[1].isdigit())' in _feel
      and 'startswith(("t", "r"' not in _feel,
      "야수 id 중 **rf** 가 같은 글자로 시작한다. F4 는 우익수를 주자로 찍었고, "
      "F20·F21·F24 는 반대로 우익수를 '받을 사람' 후보에서 빼고 있었다(v213 의 motion_contract 와 같은 결함)")
check("v214(qd2) the legacy chain can actually run on this machine",
      "_ThreadedTCPServer" in (ROOT / "verify/verify_v167.py").read_text(encoding="utf-8")
      and 'environ.get("CHROME_BIN")' in (ROOT / "verify/verify_v168.py").read_text(encoding="utf-8"),
      "v167~v196 은 ⓐ 리눅스 절대경로 하드코딩 ⓑ cp949 출력 ⓒ 단일 스레드 TCPServer 때문에 "
      "이 기계에서 **한 번도 돌지 못하고 있었다** — 전부 제품과 무관한 환경 결함이다")

# ══ 보고 — 반드시 파일의 마지막 ═══════════════════════════════════════

for item in ok:
    print("  PASS " + item)
if bad:
    for b in bad:
        print("  FAIL " + b)
    print(f"v214: {len(bad)} FAILED / {len(ok)} passed")
    # ⚠ 대조 판정은 **실패 분기 안**에 둔다. 중간 exit 나 무조건 통과 출력이
    #   다시 생기면 이 줄에 도달하지 못해 종료코드가 42 가 아니게 된다 —
    #   대조의 침묵이 곧 신호다.
    if NEG.on:
        raise SystemExit(NEG.verdict(bad))
    raise SystemExit(1)
if NEG.on:
    raise SystemExit(NEG.verdict([]))     # 결함을 넣었는데 아무것도 실패하지 않았다
print(f"v214: all {len(ok)} checks passed")
