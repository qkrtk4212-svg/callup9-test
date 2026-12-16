#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v235.py — v235 [사용자 지시 26차] 대전 준비 등장 · VS → PLAY BALL 연출 계약(src/17-faceoff-fx.js · src/16-flags.js 미리 받기 · 준비 문 · 03-ui.js startMatching · styles/48-v235.css).

  26차(2026-10-22): "깃발이 퇴장하고, 선수들이 등장 후 화면이 한 번 깜빡인다. 해결필요. 그리고 선수 등장 모션은 선수들이 슥 제시되는 것이 아닌, 선수들이 빡! 하고 들어와
   대치구도가 되는 느낌으로. 선수 등장이 끝난 후, 게임시작 버튼의 경우 가운데 vs가 무언가 힘찬 이펙트와 함께 플레이볼 버튼으로 변경되었으면 좋겠음. 이펙트가 화살처럼
   주기적으로 가는 것보다, 계속해서 빛줄기와 파티클 등이 흐르는 게 나아보임. 플레이볼 버튼은 지금보다 2배 키워야하며 …" · "메인화면에서 게임시작 클릭 후 지연이 있다가
   깃발로 넘어가는데 이 지연을 없애달라." · "진행 / 착지섬광겹침 해결필요" — 시안(https://claude.ai/artifact/FB5kVBKpYcFMEZdkuUebtN)에서 사용자가 보낸 값으로.

검사(이 검증기의 표 — 제품의 FO_FX 를 기대값으로 쓰지 않는다: 아래 상수가 사용자가 보낸 값):
  V1 미리 받기 — 로비에서 깃발 다섯 벌을 받아 둔 뒤 회선 4 Mbps 로 묶고 '게임 시작'(startBattle) → 누른 뒤 깃발 그림 요청 0 · 깃발이 움직이기 시작(state enter)까지 ≤ CLICK_MAX(1.0)초
     · 대체 — 한 벌만 받아 둔 채 난수가 아직 안 받은 디자인을 고르게 해도 받아 둔 디자인으로 곧바로(≤ CLICK_MAX) · 그 사이 Math.random 호출은 1번(v234 와 같은 난수 흐름)
       (v237: 배경음악 · 효과음(09-bgm · 08-audio)이 부르는 Math.random 은 세지 않는다 — 박수 · 군중 소리가 같은 난수를 써서 BGM 타이머가 이 창에 끼면 10번이 됐다(d104 · 스택으로 확인))
       · 다음 판(검토 반영) — 같은 페이지에서 다시 대전하며 첫 난수가 지난 판에 '고른'(덮은 것 아님) 디자인을 다시 고르게 하면 v234 규칙대로 Math.random 2번(대체가 기록을 덮으면 1번).
     · 가로 PC 미리 받기(검토 반영) — 1280×800 로비에서 미리 받은 구장 그림이 가로 PC 것(fo4-stadium-pc)이고 세로용(mobile)은 받지 않는다(숨은 화면의 계산 스타일은 컨테이너 질의를 못 탄다).
  V2 준비 문(깜빡임) — 대전 준비 그림을 미리 받지 않은 채(로비 미리 받기는 깃발만) 회선 FLICKER_MBPS 로 묶고 대전 → 깃발이 걷히기 시작하는(state exit) 순간에 진행 중인
     그림 요청 0 · 그 뒤 4초 동안 새 그림 요청 0(깃발이 걷힌 뒤 그림이 늦게 들어와 화면이 깜빡이던 원인) · 덮인 동안 '불러오는 중' 을 보였다(이 회선은 광고 시간보다 오래 받도록 고른 것 — 검토 반영).
  V3 등장('빡!') — 맞물림 때 대전 준비가 덮인 채 떠 있고 선수는 숨김(fofx-pre) → 깃발이 걷히기 시작하고 ENTRY_START(±0.2)초 뒤 등장 → 충격파 → 모으기 → PLAY BALL 순서(data-fx
     pre → entrance → clash → charge → idle · idle ≤ 등장 + 2.8초) · 선수마다 등장 애니메이션 하나: 첫 키프레임 scale(2.4)(화면 앞에서 날아든다) · 투명 0 · 착지 키프레임에
     찌그러짐 scale(1 + SQUASH, 1 − SQUASH) · 같은 팀에서 두 별(선발 · 지명타자)이 먼저(별 지연 최대 < 별 아닌 지연 최소) · 레드는 블루보다 TEAM_LAG 늦게(같은 차례끼리 ±0.005)
     · 끝나면 선수 불투명도 1 · 변환 없음.
  V4 PLAY BALL — idle 에서 버튼(.fo3-pbw.on · 보임 · 불투명도 1 · 그림 assets/pb/p2.webp 디코드) · 레이아웃 크기 = VS 폭 × 1.8 × PB_SCALE(시안 크기 1 × 사용자 2배 — 화면 폭 94% ·
     높이 50% 를 넘으면 그 비로 줄인다 ±1px) · 가운데 = VS 가운데(±1.5px) · VS 숨김 · '게임 시작' 알약은 화면에서 숨김(display none)이지만 DOM 에 글자가 남는다(자동 검사 enter_game).
     · VS 폭발(검토 반영) — PLAY BALL 로 바뀌는 순간(data-fx idle 첫 20ms) VS 는 아직 보이며(visibility visible) 폭발 애니메이션(배율 1.16 → 1.9)이 도는 중(배율 ≥ 1.15).
  V5 흐르는 빛줄기 — idle 에서 0.1초마다 12번 뒤 캔버스(.fo3-fxb)를 1/4 로 읽어 사선 위 표본 점(가운데에서 화면 끝까지 25 ~ 85% · 블루 · 레드 각 10점)의 알파:
     매번 두 쪽 모두 빛 있음(알파 > 40 인 점 ≥ 50% — 화살처럼 주기적으로 끊기지 않는다) · 이웃한 두 번 사이 평균 변화 > 1.5(흐른다).
  V6 얼굴 보호 — idle 에서 0.15초마다 5번 뒤 캔버스(원본 해상도)를 모든 선수의 얼굴 상자 점(블루 u .28~.82 · 레드 u .18~.72 · v .36~.70 · 7 × 6 — 그린 원화 사각형)에서 읽어
     알파 ≤ 12(빛줄기 · 광채 · 입자가 얼굴을 덮지 않는다 — 뒤 캔버스는 선수 위 z 42).
  V7 착지 섬광 겹침("착지섬광겹침 해결필요") — ① 실제 흐름: 등장 ~ 충격파 매 프레임 살아 있는 착지 섬광 밝기 합(FaceoffFX._flashSum)의 최대가 0.3 이상(섬광이 실제로 생긴다 —
     사라진 대상 방지) · FLASH_CAP + .01 이하. ② 픽셀(결정적): idle 에서 같은 자리(화면 좌상 — 빛줄기 끝 반짝임과 떨어진 곳)에 착지 섬광 6개를 한꺼번에(FaceoffFX._flashTest)
     → 두 프레임 뒤 앞 캔버스(.fo3-fxf) 그 둘레 최대 알파 ≤ FLASH_CAP × 255 + 8(섬광 하나의 중심 밝기 — 묶음이 없으면 더해져 255 로 포화한다).
     (실시간 픽셀 표본은 이 환경의 소프트웨어 렌더에서 0.5초 착지 구간에 3~6프레임뿐이라 섬광을 놓친다 — 26차 실측)
  V8 누름 — 등장 중(entrance)에는 버튼 자리의 맨 위 요소가 버튼이 아니다(아직 못 누른다) · idle 에서 버튼 가운데를 진짜 클릭 → startGamePlay 1회 · 경기 화면.
     · 누른 뒤 그림 유지(검토 반영 — 세로 · 가로 PC) — 누르고 두 프레임 뒤 대전 준비가 떠나는 중(.leaving)이고 앞 캔버스에 누름 섬광 · 뒤 캔버스에 빛줄기가 그대로 있다(예전에는 곧바로 비워 뚝 끊겼다).
  V9 정리 — idle 에서 경기 시작 → FaceoffFX 상태 off · 그리기 고리 멈춤 / 등장 중 경기 시작 → 2.5초 뒤에도 상태 off · 버튼 꺼짐(남은 타이머가 숨은 화면을 바꾸지 않는다)
     / 로비로 돌아가 다시 대전 → 두 번째 판도 idle.
  V10 동작 줄이기 — prefers-reduced-motion: 깃발 → 입장 → 곧바로 최종 그림(idle · 버튼 보임 · 선수 애니메이션 0 · 무대 변환 없음 · 뒤 캔버스 0.4초 두 시점의 픽셀 차 최대 ≤ 2 — 멈춘 광채 · 그라데이션 반올림 ±1 은 같다)
     · 그 광채가 실제로 그려져 있다(알파 > 0 인 픽셀 ≥ 200 — 빈 캔버스끼리 같아 통과하지 않게 · 검토 반영).
  V11 BGM — 덮인 동안(맞물림)에는 대전 준비 곡으로 바꾸지 않는다(BGM.forScreen('faceoff') 는 입장한 뒤 — 광고 카드가 나가고(.out) 깃발이 걷힐 때만 · 표본 ≥ 1).
  V12 자바스크립트 오류 0(pageerror + 16-flags · 17-faceoff-fx 의 console.error).
  V13 실패한 그림 다시 받기(검토 반영) — 로비 미리 받기에서 청 빛줄기 그림(assets/fx/stream-blue.webp)의 첫 요청이 끊겨도 대전에서 다시 받아 idle 에서 청 빛줄기가 흐른다
     (사선 표본 ≥ 50% 가 빛 있음 · 3번) — 예전에는 실패를 영구 캐시해 세션 내내 빛줄기가 없었다.
  (블루 가장 아래 불펜 > 지명타자 겹 순서는 verify_v234 W12 · PLAY BALL 이 얼굴을 덮지 않음 · 자리 · 크기는 verify_v233 F6 · F16 이 본다)
음성 대조 V235_NEGCTRL: nowarm(로비 미리 받기를 끈다 — V1) · nogate(준비 문을 연다 — V2) · slide(등장 연출을 끄고 예전 '슥' 으로 — V3) · pbsmall(버튼 크기 1배 — V4)
  · nostream(빛줄기 · 입자 · 광채를 끈다 — V5) · noguard(얼굴 보호를 끈다 — V6) · stackflash(착지 섬광 묶음을 푼다 — V7) · pbdead(버튼을 못 누르게 — V8)
  · nostop(FaceoffFX.stop 을 무력화 — V9) · rmanim(동작 줄이기를 무시 — V10) · bgmearly(덮인 동안 곡을 바꾼다 — V11)
  · rngdrift(깃발 시작 때 난수를 한 번 더 쓴다 — V1 대체 · 다음 판) · warmphone(로비 미리 받기 때 창 폭을 폰으로 속인다 — V1 가로 PC 구장) · vshide(idle 이 되는 순간 VS 를 숨긴다 — V4 폭발)
  · nolinger(떠날 때 곧바로 비운다 — V8 누른 뒤 그림) · streamfail(청 빛줄기 그림 요청을 늘 끊는다 — V13).
사용: python verify/verify_v235.py [port]"""
import sys, json, os, time, math
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "verify"))
from _chrome import find_chrome
from _game_harness import serve, SETUP
from _negctrl import Control
from playwright.sync_api import sync_playwright

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8987
LAUNCH = ["--no-sandbox", "--ignore-gpu-blocklist", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
# v238: C9_REAL_GPU=1 이면 실제 GPU 로 돈다(소프트웨어 렌더러는 경기 첫 프레임이 0.2~1초라 V3 · V8 · V9 의 박자 표본이 흔들린다 — 제품 박자는 실제 GPU 로 본다).
if os.environ.get("C9_REAL_GPU"): LAUNCH = ["--no-sandbox", "--ignore-gpu-blocklist", "--enable-gpu", "--use-angle=d3d11", "--headless=new"]
# ── 이 검증기의 표(사용자가 시안에서 보낸 값 — db fxsettings 10/22 10:33) ──
ENTRY_START, TEAM_LAG, SQUASH, PB_SCALE, FLASH_CAP = .5, .08, .07, 2, .6
CLICK_MAX = 1.0           # 누름 → 깃발이 움직이기 시작(초) — 미리 받은 뒤 실측 0.07~0.34(대전권 처리 · 소프트웨어 렌더의 WebGL 셰이더 · 1536×1024 텍스처 올리기 — 그림 받기와 무관)
                          #   미리 받지 않으면 4 Mbps 에서 깃발 한 벌(약 2 MB)에 4초+ — 핵심 결과는 '누른 뒤 깃발 그림 요청 0'
FLICKER_MBPS = 9          # V2 회선 — 덮인 동안 대전 준비 그림(무대 층 · 원화 · 버튼 · 빛줄기)을 받는 데 광고 시간(3 + 3.5초)보다 오래 · 준비 문 상한(15초)보다 짧게
FLASH_PX_MAX = round(FLASH_CAP * 255 + 8)   # V7 ② — 섬광 하나의 중심 알파(153) + 여유 · 묶음이 없으면 255
VIEWS = [(390, 844, 2), (710, 800, 1), (1280, 800, 1)]
STAR_U = {"home": (.28, .82), "away": (.18, .72)}; STAR_V = (.36, .70)

NEG = Control("V235", {
    "nowarm": "로비 미리 받기(faceoffWarm · FlagWipe.warm)를 끈다 — V1 미리 받기가 울어야 한다",
    "nogate": "깃발의 준비 문(opts.ready)을 연다 — V2 준비 문이 울어야 한다",
    "slide": "등장 연출(FaceoffFX.play)을 끄고 예전 '슥' 등장으로 — V3 등장이 울어야 한다",
    "pbsmall": "PLAY BALL 크기를 1배로(FO_FX.pbScale = 1) — V4 PLAY BALL 이 울어야 한다",
    "nostream": "빛줄기 · 입자 · 광채를 끈다 — V5 흐르는 빛줄기가 울어야 한다",
    "noguard": "얼굴 보호(FO_FX.faceGuard)를 끈다 — V6 얼굴 보호가 울어야 한다",
    "stackflash": "착지 섬광 묶음을 푼다(FaceoffFX._flashCap(99) — 예전처럼 더해진다) — V7 착지 섬광 겹침이 울어야 한다",
    "pbdead": "PLAY BALL 을 못 누르게(pointer-events none) — V8 누름이 울어야 한다",
    "nostop": "FaceoffFX.stop 을 무력화 — V9 정리가 울어야 한다",
    "rmanim": "동작 줄이기 질의를 거짓으로(matchMedia 감싸기) — V10 동작 줄이기가 울어야 한다",
    "bgmearly": "goScreen 의 keepBgm 을 버린다(덮인 동안 대전 준비 곡으로) — V11 BGM 이 울어야 한다",
    "rngdrift": "깃발 시작(runMatch) 때 Math.random 을 한 번 더 쓴다 — V1 대체 · 다음 판(난수 소비 수)이 울어야 한다",
    "warmphone": "로비 미리 받기 때 창 폭(innerWidth)을 390 으로 속인다(세로용 구장을 받는다) — V1 가로 PC 구장이 울어야 한다",
    "vshide": "idle 이 되는 순간 VS 를 숨긴다(CSS — 예전처럼 폭발이 안 보인다) — V4 VS 폭발이 울어야 한다",
    "nolinger": "FaceoffFX.stop 뒤 곧바로 캔버스를 비운다(_halt — 예전 동작) — V8 누른 뒤 그림이 울어야 한다",
    "streamfail": "청 빛줄기 그림(assets/fx/stream-blue.webp) 요청을 늘 끊는다 — V13 다시 받기가 울어야 한다",
})
WANT = {"nowarm": "V1", "nogate": "V2", "slide": "V3", "pbsmall": "V4", "nostream": "V5", "noguard": "V6", "stackflash": "V7", "pbdead": "V8", "nostop": "V9", "rmanim": "V10", "bgmearly": "V11",
        "rngdrift": "V1", "warmphone": "V1", "vshide": "V4", "nolinger": "V8", "streamfail": "V13"}
if NEG.on and NEG.m in WANT: NEG.expects(WANT[NEG.m])
# 로비에 들어가기 전에(미리 받기가 시작되기 전에) 거는 대조
PRE_JS = {
    "nowarm": "(()=>{ window.faceoffWarm = function(){}; FlagWipe.warm = function(){ return Promise.resolve(); }; })()",
    "nogate": "(()=>{ const o = FlagWipe.runMatch; FlagWipe.runMatch = function(e, opts){ return o.call(this, e, Object.assign({}, opts || {}, { ready: null })); }; })()",
    "slide": "(()=>{ FaceoffFX.play = function(){ const s = document.getElementById('s-faceoff'); s.classList.remove('fofx', 'fofx-pre', 'fofx-prevs'); const st = document.getElementById('fo3-stage'); st.classList.remove('fo3-in'); void st.offsetWidth; st.classList.add('fo3-in'); }; })()",
    "pbsmall": "(()=>{ FO_FX.pbScale = 1; })()",
    "nostream": "(()=>{ FO_FX.streams = false; FO_FX.particles = 0; FO_FX.glow = 0; })()",
    "noguard": "(()=>{ FO_FX.faceGuard = false; })()",
    "stackflash": "(()=>{ FaceoffFX._flashCap(99); })()",
    "pbdead": "(()=>{ const st = document.createElement('style'); st.textContent = '#s-faceoff .fo3-pbw, #s-faceoff .fo3-pb{ pointer-events:none !important; }'; document.head.appendChild(st); })()",
    "nostop": "(()=>{ FaceoffFX.stop = function(){}; })()",
    "bgmearly": "(()=>{ const g = window.goScreen; window.goScreen = function(s){ return g.call(this, s); }; })()",
    "rngdrift": "(()=>{ const o = FlagWipe.runMatch; FlagWipe.runMatch = function(){ Math.random(); return o.apply(this, arguments); }; })()",
    "vshide": "(()=>{ const st = document.createElement('style'); st.textContent = '#s-faceoff[data-fx=\"idle\"] .fo4-vs{ visibility:hidden !important; }'; document.head.appendChild(st); })()",
    "nolinger": "(()=>{ const o = FaceoffFX.stop; FaceoffFX.stop = function(){ o.apply(this, arguments); FaceoffFX._halt(); }; })()",
}
WARMPHONE_JS = "(()=>{ Object.defineProperty(window, 'innerWidth', { get(){ return 390; }, configurable: true }); Object.defineProperty(window, 'innerHeight', { get(){ return 844; }, configurable: true }); })()"
RM_FAKE = "(()=>{ const mm = window.matchMedia; window.matchMedia = function(q){ if(/reduced-motion/.test(String(q))) return { matches:false, media:q, onchange:null, addListener(){}, removeListener(){}, addEventListener(){}, removeEventListener(){}, dispatchEvent(){ return false; } }; return mm.call(window, q); }; })()"

results = []
def ck(key, name, ok, det=""):
    results.append((key, name, bool(ok), det)); print(f"  {'✅' if ok else '❌'} {key} {name}" + (f" — {det}" if det else ""))

def open_page(br, vw, vh, dsf, reduced=False, init=None, lobby=True, pre=None, route=None):
    ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf, reduced_motion="reduce" if reduced else "no-preference")
    for js in (init or []): ctx.add_init_script(js)
    pg = ctx.new_page(); errs = []
    if route: pg.route(route[0], route[1])
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append("console.error: " + m.text[:160]) if (m.type == "error" and any(k in str((m.location or {}).get("url", "")) for k in ("16-flags", "17-faceoff-fx"))) else None)
    pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(1500)
    pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){} G._openingStarted=true;}")
    if NEG.on and NEG.m in PRE_JS: pg.evaluate("()=>" + PRE_JS[NEG.m])
    for js in (pre or []): pg.evaluate("()=>" + js)
    if lobby:
        pg.evaluate("()=>goScreen('lobby')"); pg.wait_for_timeout(200)
        pg.evaluate(SETUP); pg.evaluate("()=>goScreen('lobby')"); pg.wait_for_timeout(300)
    return ctx, pg, errs

def net(ctx, pg, mbps):
    cdp = ctx.new_cdp_session(pg); cdp.send("Network.enable")
    cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 40, "downloadThroughput": mbps * 1e6 / 8, "uploadThroughput": 2e6 / 8})
    return cdp

IMG_EXT = (".webp", ".png", ".jpg", ".jpeg", ".gif")
def is_img(url): u = url.split("?")[0].lower(); return u.endswith(IMG_EXT) and not u.startswith("data:")

# 상태 기록기 — 20ms 마다 깃발 상태 · 연출 상태가 바뀐 시각(performance.now) · 등장이 시작될 때 선수 애니메이션 · 매 프레임 착지 섬광 합 · 4프레임마다 앞 캔버스 흰 넓이
REC_JS = r"""()=>{ const sc = document.getElementById('s-faceoff'); const R = window.__rec = { log: [], anims: null, flashMax: 0, whiteMax: 0, whiteAt: null, meanMax: 0, frames: 0, pbHitDuringEntrance: null };
  let last = '';
  const sm = document.createElement('canvas'), sx = sm.getContext('2d', { willReadFrequently: true });
  R.iv = setInterval(()=>{ const fw = document.getElementById('flag-wipe'); const k = (fw ? fw.dataset.state : '-') + '|' + (sc.dataset.fx || '') + '|' + currentScreen();
    if(k !== last){ R.log.push([performance.now(), k]); last = k; }
    if(sc.dataset.fx === 'idle' && !R.vsBurst){ const vs = sc.querySelector('.fo4-vs'), cs = getComputedStyle(vs), m = /matrix\(([^,]+),([^,]+)/.exec(cs.transform);
      R.vsBurst = { vis: cs.visibility, anims: vs.getAnimations().filter(a => a.playState === 'running').length, scale: m ? Math.hypot(+m[1], +m[2]) : 1 }; }
    if(sc.dataset.fx === 'entrance' && !R.anims){
      R.anims = [...document.querySelectorAll('#fo-c1 .fo3-p, #fo-c2 .fo3-p')].map(e => ({ side: e.closest('#fo-c1') ? 'home' : 'away', role: e.dataset.role,
        a: e.getAnimations().map(a => { const kf = a.effect.getKeyframes(); return { delay: a.effect.getTiming().delay, dur: a.effect.getTiming().duration, k0: kf[0] && kf[0].transform, o0: kf[0] && kf[0].opacity, k1: kf[1] && kf[1].transform }; }) }));
      const pw = sc.querySelector('.fo3-pbw'); if(pw){ const r = pw.getBoundingClientRect(), el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); R.pbHitDuringEntrance = !!(el && pw.contains(el)); }
    } }, 20);
  const fr = () => { if(!window.__rec || window.__rec !== R) return; R.frames++;
    const st = sc.dataset.fx;
    if(st === 'entrance' || st === 'clash') try{ R.flashMax = Math.max(R.flashMax, FaceoffFX._flashSum()); }catch(e){}
    if(st === 'entrance'){ R.nw = (R.nw || 0) + 1;   /* 착지 구간만(충돌의 화면 섬광 · VS 섬광은 뺀다) — 매 프레임 앞 캔버스를 1/4 로 */
      const cv = sc.querySelector('.fo3-fxf'); if(cv && cv.width){ if(sm.width !== Math.max(1, cv.width >> 2)){ sm.width = Math.max(1, cv.width >> 2); sm.height = Math.max(1, cv.height >> 2); }
        sx.clearRect(0, 0, sm.width, sm.height); sx.drawImage(cv, 0, 0, sm.width, sm.height);
        const d = sx.getImageData(0, 0, sm.width, sm.height).data; let n = 0, sa = 0; for(let i = 3; i < d.length; i += 4){ sa += d[i]; if(d[i] >= 230) n++; } const f = n / (d.length / 4), mean = sa / (d.length / 4);
        if(f > R.whiteMax){ R.whiteMax = f; R.whiteAt = R.nw; } if(mean > R.meanMax) R.meanMax = mean; } }
    requestAnimationFrame(fr); };
  requestAnimationFrame(fr); return true; }"""

def scale_of(tf):
    """변환 글에서 scale(a[, b]) → (a, b) · 없으면 None"""
    import re
    m = re.search(r"scale\(\s*([-\d.]+)\s*(?:,\s*([-\d.]+)\s*)?\)", str(tf or ""))
    if not m: return None
    a = float(m.group(1)); return (a, float(m.group(2)) if m.group(2) else a)

def wait_fx(pg, want, timeout):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pg.evaluate("()=>(document.getElementById('s-faceoff').dataset.fx || '')") == want: return time.time() - t0
        pg.wait_for_timeout(50)
    return None

def wait_state(pg, want, timeout):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pg.evaluate("()=>FlagWipe.state") == want: return time.time() - t0
        pg.wait_for_timeout(40)
    return None

# 그린 원화 사각형(contain · 아래 가운데) 위 얼굴 상자 점 — 화면 px
FACE_JS = r"""()=>{ const out = [];
  for(const [host, side] of [['fo-c1', 'home'], ['fo-c2', 'away']]) for(const p of document.querySelectorAll('#' + host + ' .fo3-p')){ const im = p.querySelector('img'); if(!im || !im.naturalWidth) continue;
    const r = im.getBoundingClientRect(), s = Math.min(r.width / im.naturalWidth, r.height / im.naturalHeight), w = im.naturalWidth * s, h = im.naturalHeight * s, l = r.left + (r.width - w) / 2, t = r.bottom - h;
    out.push({ side, role: p.dataset.role, l, t, w, h }); }
  return out; }"""

def main():
    srv = serve(str(ROOT), PORT)
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=find_chrome(), args=LAUNCH)
        allerrs = []
        # ── V1 미리 받기 ──
        if not NEG.on or NEG.m in ('nowarm', 'rngdrift', 'warmphone'):
            ctx, pg, errs = open_page(br, 390, 844, 2)
            try: pg.wait_for_function("()=>FlagWipe.ready.length === FlagWipe.designs.length", timeout=20000); warmed = True
            except Exception: warmed = False
            pg.wait_for_timeout(300)
            net(ctx, pg, 4); reqs = []
            pg.on("request", lambda r: reqs.append(r.url) if is_img(r.url) else None)
            t = pg.evaluate("""()=>new Promise(res=>{ const t0 = performance.now(); startBattle(); const iv = setInterval(()=>{ const w = document.getElementById('flag-wipe'); if(w && w.dataset.state === 'enter'){ clearInterval(iv); res((performance.now() - t0) / 1000); } }, 5); setTimeout(()=>{ clearInterval(iv); res(-1); }, 15000); })""")
            fl = [u for u in reqs if "/assets/flags/" in u]
            ck("V1", "미리 받기 — 다섯 벌을 받아 둔 뒤 4 Mbps 로 누름 → 깃발 움직임 ≤ %.2f초 · 누른 뒤 깃발 그림 요청 0" % CLICK_MAX, warmed and 0 <= t <= CLICK_MAX and not fl,
               json.dumps(dict(warmed=warmed, t=t, flag_reqs=[u[-30:] for u in fl][:4]), ensure_ascii=False))
            allerrs += errs; ctx.close()
            # 대체 — 한 벌만 받아 두고(미리 받기를 끄고 손으로 한 벌) 난수가 아직 안 받은 디자인을 고르게
            ctx, pg, errs = open_page(br, 390, 844, 2, pre=["(()=>{ window.faceoffWarm = function(){}; })()"])
            if NEG.is_('nowarm'): ready0 = []
            else:
                pg.evaluate("()=>FlagWipe.warm(false)"); ready0 = pg.evaluate("()=>FlagWipe.ready")
            pick = next((d for d in range(5) if d not in ready0), 2)
            net(ctx, pg, 4)
            r = pg.evaluate("""(pick)=>new Promise(res=>{ const mr = Math.random; let n = 0, k = 0; Math.random = ()=>{ if(/09-bgm|08-audio/.test(String(new Error().stack))) return mr(); n++; return k++ === 0 ? pick / 5 + .01 : mr(); };
                const t0 = performance.now(); startBattle(); const iv = setInterval(()=>{ const w = document.getElementById('flag-wipe'); if(w && w.dataset.state === 'enter'){ clearInterval(iv); Math.random = mr; res({ t: (performance.now() - t0) / 1000, d: +w.dataset.design, n }); } }, 5);
                setTimeout(()=>{ clearInterval(iv); Math.random = mr; const w = document.getElementById('flag-wipe'); res({ t: -1, d: w ? +w.dataset.design : null, n }); }, 15000); })""", pick)
            ok = bool(ready0) and 0 <= r["t"] <= CLICK_MAX and r["d"] in ready0 and r["n"] == 1
            ck("V1", "미리 받기 대체 — 한 벌만 받아 둔 채 안 받은 디자인을 골라도 받아 둔 디자인으로 곧바로 · 난수 1번", ok, json.dumps(dict(ready=ready0, pick=pick, **r), ensure_ascii=False))
            # 다음 판 — 같은 페이지 · 첫 난수가 지난 판에 '고른' 디자인(pick)을 다시 고르게 → v234 규칙대로 2번(직전과 같으면 한 번 더)
            pg.evaluate("()=>{ FlagWipe.cancel(); G.player.tickets = 5; goScreen('lobby'); }"); pg.wait_for_timeout(300)
            r2 = pg.evaluate("""(pick)=>new Promise(res=>{ const mr = Math.random; let n = 0, k = 0; Math.random = ()=>{ if(/09-bgm|08-audio/.test(String(new Error().stack))) return mr(); n++; return k++ === 0 ? pick / 5 + .01 : mr(); };
                startBattle(); const t0 = performance.now(); const iv = setInterval(()=>{ const w = document.getElementById('flag-wipe'); if(w && w.dataset.state){ clearInterval(iv); Math.random = mr; res({ n, d: +w.dataset.design }); } }, 5);
                setTimeout(()=>{ clearInterval(iv); Math.random = mr; res({ n, d: null }); }, 8000); })""", pick)
            ck("V1", "미리 받기 다음 판 — 지난 판에 고른 디자인을 다시 고르면 난수 2번(v234 규칙 · 대체가 기록을 덮지 않는다)", bool(ready0) and r2["n"] == 2, json.dumps(dict(pick=pick, **r2), ensure_ascii=False))
            allerrs += errs; ctx.close()
            # 가로 PC — 로비 미리 받기의 구장 그림이 그 화면 모드의 것
            ctx, pg, errs = open_page(br, 1280, 800, 1, pre=[WARMPHONE_JS] if NEG.is_('warmphone') else None)
            try: pg.wait_for_function("()=>FlagWipe.ready.length === FlagWipe.designs.length", timeout=20000)
            except Exception: pass
            pg.wait_for_timeout(1500)
            names = pg.evaluate("()=>performance.getEntriesByType('resource').map(e => e.name).filter(n => /fo4-stadium/.test(n)).map(n => n.split('/').pop())")
            ck("V1", "미리 받기 가로 PC — 1280×800 로비에서 받은 구장 그림 = 가로 PC 것(fo4-stadium-pc) · 세로용 없음", 'fo4-stadium-pc.webp' in names and 'fo4-stadium-mobile.webp' not in names, json.dumps(names, ensure_ascii=False))
            allerrs += errs; ctx.close()
        # ── V2 준비 문(깜빡임) ──
        if not NEG.on or NEG.m == 'nogate':
            ctx, pg, errs = open_page(br, 390, 844, 2, pre=["(()=>{ window.faceoffWarm = function(){ FlagWipe.warm(true); }; })()"])
            try: pg.wait_for_function("()=>FlagWipe.ready.length === FlagWipe.designs.length", timeout=20000)
            except Exception: pass
            net(ctx, pg, FLICKER_MBPS); ev = {}
            def _rq(r):
                if is_img(r.url) and "/assets/flags/" not in r.url: ev.setdefault(r.url, [time.time(), None])
            def _rd(r):
                if r.url in ev and ev[r.url][1] is None: ev[r.url][1] = time.time()
            pg.on("request", _rq); pg.on("requestfinished", _rd); pg.on("requestfailed", _rd)
            pg.evaluate("()=>{ window.__loading = false; const iv = setInterval(()=>{ if(document.querySelector('#flag-wipe .c9-adcard.loading')) window.__loading = true; }, 30); startBattle(); }")
            t_ex = None; t0 = time.time()
            while time.time() - t0 < 40:
                if pg.evaluate("()=>FlagWipe.state") == 'exit': t_ex = time.time(); break
                pg.wait_for_timeout(30)
            inflight = [u for u, (a, b) in ev.items() if t_ex and a <= t_ex and (b is None or b > t_ex)]
            pg.wait_for_timeout(4000)
            late = [u for u, (a, b) in ev.items() if t_ex and a > t_ex]
            loading = pg.evaluate("()=>window.__loading")
            ck("V2", f"준비 문 — {FLICKER_MBPS} Mbps · 걷히기 시작할 때 진행 중 그림 요청 0 · 그 뒤 4초 새 그림 요청 0 · '불러오는 중' 을 보였다", t_ex is not None and not inflight and not late and len(ev) > 0 and loading is True,
               json.dumps(dict(exit=t_ex is not None, wait=round((t_ex or t0) - t0, 2), reqs=len(ev), loading=loading, inflight=[u[-34:] for u in inflight][:4], late=[u[-34:] for u in late][:4]), ensure_ascii=False))
            allerrs += errs; ctx.close()
        # ── V3 ~ V8 — 화면마다 실제 흐름(로비 → 깃발 → 광고 → 걷힘 → 등장 → PLAY BALL) ──
        flow_views = [] if (NEG.on and NEG.m not in ('slide', 'pbsmall', 'nostream', 'noguard', 'stackflash', 'pbdead', 'vshide', 'nolinger')) else VIEWS
        if NEG.on and NEG.m == 'pbdead': flow_views = [VIEWS[0]]
        if NEG.on and NEG.m == 'nolinger': flow_views = [VIEWS[1]]
        for (vw, vh, dsf) in flow_views:
            T = f"[{vw}×{vh}]"
            ctx, pg, errs = open_page(br, vw, vh, dsf)
            pg.wait_for_timeout(800)
            pg.evaluate(REC_JS); pg.evaluate("()=>startBattle()")
            th = wait_state(pg, 'hold', 6)
            hold = pg.evaluate("()=>({ scr: currentScreen(), fx: document.getElementById('s-faceoff').dataset.fx || '', pre: document.getElementById('s-faceoff').classList.contains('fofx-pre'), op: [...document.querySelectorAll('#s-faceoff .fo3-p')].map(e => +getComputedStyle(e).opacity) })")
            try: pg.wait_for_function("()=>{ const b = document.querySelector('#flag-wipe .c9-ad-btn'); return b && !b.disabled; }", timeout=20000); pg.click("#flag-wipe .c9-ad-btn")
            except Exception: pass
            t_idle = wait_fx(pg, 'idle', 9)
            pg.wait_for_timeout(900)
            rec = pg.evaluate("()=>{ const R = window.__rec; return { log: R.log, anims: R.anims, flashMax: R.flashMax, whiteMax: R.whiteMax, whiteAt: R.whiteAt, meanMax: R.meanMax, frames: R.frames, nw: R.nw || 0, pbHit: R.pbHitDuringEntrance, vsBurst: R.vsBurst || null }; }")
            # V3
            tl = {}
            for t, k in rec["log"]:
                fw, fx, scr = k.split("|")
                if fw == 'exit' and 'exit' not in tl: tl['exit'] = t
                if fx and fx not in tl: tl[fx] = t
            seq = [fx for fx in ('pre', 'entrance', 'clash', 'charge', 'idle') if fx in tl]
            order_ok = seq == ['pre', 'entrance', 'clash', 'charge', 'idle'] and all(tl[a] <= tl[b] for a, b in zip(seq, seq[1:]))
            lag = (tl.get('entrance', 0) - tl.get('exit', 0)) / 1000 if 'exit' in tl and 'entrance' in tl else None
            dur = (tl['idle'] - tl['entrance']) / 1000 if 'idle' in tl and 'entrance' in tl else None
            an = rec["anims"] or []; bad3 = []
            for p in an:
                if len(p["a"]) != 1: bad3.append(f"{p['side']}/{p['role']} 애니메이션 {len(p['a'])}"); continue
                a = p["a"][0]
                s0, s1 = scale_of(a["k0"]), scale_of(a["k1"])
                if not (s0 and abs(s0[0] - 2.4) <= .01 and abs(s0[1] - 2.4) <= .01 and a["o0"] in (0, "0")): bad3.append(f"{p['side']}/{p['role']} 첫 키프레임 {a['k0']} 투명 {a['o0']}")
                if not (s1 and abs(s1[0] - (1 + SQUASH)) <= .002 and abs(s1[1] - (1 - SQUASH)) <= .002): bad3.append(f"{p['side']}/{p['role']} 착지 {a['k1']}(기대 scale({1 + SQUASH:g}, {1 - SQUASH:g}))")
            star = lambda r: r in ('선발', '지명타자')
            for sd in ('home', 'away'):
                ds = [p["a"][0]["delay"] for p in an if p["side"] == sd and p["a"] and star(p["role"])]; dn = [p["a"][0]["delay"] for p in an if p["side"] == sd and p["a"] and not star(p["role"])]
                if not ds or not dn or not (max(ds) < min(dn)): bad3.append(f"{sd} 별 먼저 아님 — 별 {ds} · 나머지 {dn}")
            dh = sorted(p["a"][0]["delay"] for p in an if p["side"] == 'home' and p["a"]); da = sorted(p["a"][0]["delay"] for p in an if p["side"] == 'away' and p["a"])
            lag_ok = bool(dh) and bool(da) and all(abs((b - a) / 1000 - TEAM_LAG) <= .005 for a, b in zip(dh, da))
            fin = pg.evaluate("()=>[...document.querySelectorAll('#s-faceoff .fo3-p')].map(e => [+getComputedStyle(e).opacity, getComputedStyle(e).transform])")
            fin_ok = bool(fin) and all(o == 1 and tf in ('none', 'matrix(1, 0, 0, 1, 0, 0)') for o, tf in fin)
            ok3 = (th is not None and hold["scr"] == 'faceoff' and hold["pre"] and hold["fx"] == 'pre' and all(o == 0 for o in hold["op"]) and order_ok and lag is not None and abs(lag - ENTRY_START) <= .2
                   and dur is not None and dur <= 2.8 and len(an) >= 10 and not bad3 and lag_ok and fin_ok)
            ck("V3", f"등장 {T} — 덮인 채 숨김 → 걷힘 +{ENTRY_START}초 등장 → 충격파 → 모으기 → PLAY BALL · 날아드는 zoom · 찌그러짐 · 별 먼저 · 레드 {TEAM_LAG}초 늦게", ok3,
               json.dumps(dict(hold=dict(hold, op=sorted(set(hold["op"]))), seq=seq, lag=lag and round(lag, 3), dur=dur and round(dur, 2), n=len(an), bad=bad3[:4], lag_ok=lag_ok, dh=dh[:3], da=da[:3], fin_ok=fin_ok), ensure_ascii=False))
            # V4
            pb = pg.evaluate("""()=>{ const sc = document.getElementById('s-faceoff'), pw = sc.querySelector('.fo3-pbw'), vs = sc.querySelector('.fo4-vs'), pill = sc.querySelector('.fo3-start'), im = pw && pw.querySelector('img');
              const R = e => { const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
              return pw ? { on: pw.classList.contains('on'), vis: getComputedStyle(pw).visibility, op: +getComputedStyle(pw).opacity, lw: pw.offsetWidth, lh: pw.offsetHeight, c: R(pw), vc: R(vs), vsw: parseFloat(getComputedStyle(vs).width),
                vsVis: getComputedStyle(vs).visibility, src: im.getAttribute('src'), nw: im.naturalWidth, nh: im.naturalHeight, pill: pill ? getComputedStyle(pill).display : null, pillTxt: pill ? pill.textContent : '', W: innerWidth, H: innerHeight } : null; }""")
            ok4 = False; exp = None
            if pb:
                w_ = pb["vsw"] * 1.8 * PB_SCALE; h_ = w_ / (2000 / 650); k = min(1, pb["W"] * .94 / w_, pb["H"] * .5 / h_); exp = (round(w_ * k, 1), round(h_ * k, 1))
                ok4 = (pb["on"] and pb["vis"] == 'visible' and pb["op"] == 1 and str(pb["src"]).endswith("assets/pb/p2.webp") and pb["nw"] == 2000 and abs(pb["lw"] - exp[0]) <= 1 and abs(pb["lh"] - exp[1]) <= 1
                       and math.hypot(pb["c"][0] - pb["vc"][0], pb["c"][1] - pb["vc"][1]) <= 1.5 and pb["vsVis"] == 'hidden' and pb["pill"] == 'none' and '게임 시작' in (pb["pillTxt"] or ''))
            vb = rec.get("vsBurst") or {}
            ok4b = vb.get("vis") == 'visible' and vb.get("anims", 0) >= 1 and vb.get("scale", 0) >= 1.15   # 폭발 애니메이션(1.16 → 1.9)이 보이며 도는 중
            ck("V4", f"PLAY BALL {T} — 보임 · p2 · 크기 VS 폭 × 1.8 × {PB_SCALE} · VS 자리 · VS 숨김 · 알약 숨김(글자 남음) · 바뀌는 순간 VS 폭발이 보인다", ok4 and ok4b, json.dumps(dict(pb=pb, exp=exp, vsBurst=vb), ensure_ascii=False))
            # V5 흐르는 빛줄기
            st = pg.evaluate("""async ()=>{ const sc = document.getElementById('s-faceoff'), cv = sc.querySelector('.fo3-fxb'), vs = sc.querySelector('.fo4-vs'), stg = document.getElementById('fo3-stage');
              const sr = stg.getBoundingClientRect(), vr = vs.getBoundingClientRect(), cx = vr.left + vr.width / 2 - sr.left, cy = vr.top + vr.height / 2 - sr.top, W = sr.width, H = sr.height;
              const M = { phone: [.5, .76, .32, 100], pcp: [.9, .76, .32, 90], pcw: [1.6, .94, .16, 160] }, mode = getComputedStyle(stg).getPropertyValue('--fo-mode').trim(), m = M[mode];
              const hb = Math.min(H, W / m[0]), bw = hb * m[0], ang = Math.atan2((m[2] - m[1]) * hb, bw);
              const pts = { blue: [], red: [] };
              for(const side of ['blue', 'red']){ const a = ang + (side === 'blue' ? Math.PI : 0), ux = Math.cos(a), uy = Math.sin(a);
                const tx = ux > 0 ? (W - cx) / ux : ux < 0 ? -cx / ux : 1e9, ty = uy > 0 ? (H - cy) / uy : uy < 0 ? -cy / uy : 1e9, span = Math.min(tx, ty);
                for(let i = 0; i < 10; i++){ const f = .25 + .6 * i / 9; pts[side].push([cx + ux * span * f, cy + uy * span * f]); } }
              const sm = document.createElement('canvas'), x = sm.getContext('2d', { willReadFrequently: true }); sm.width = cv.width >> 2; sm.height = cv.height >> 2; const k = sm.width / W;
              const snaps = [];
              for(let n = 0; n < 12; n++){ x.clearRect(0, 0, sm.width, sm.height); x.drawImage(cv, 0, 0, sm.width, sm.height); const d = x.getImageData(0, 0, sm.width, sm.height).data;
                const A = {}; for(const side of ['blue', 'red']) A[side] = pts[side].map(([px, py]) => { let mx = 0; for(let j = -2; j <= 2; j++) for(let i = -2; i <= 2; i++){ const X = Math.round(px * k) + i, Y = Math.round(py * k) + j; if(X < 0 || Y < 0 || X >= sm.width || Y >= sm.height) continue; mx = Math.max(mx, d[(Y * sm.width + X) * 4 + 3]); } return mx; });
                snaps.push(A); await new Promise(r => setTimeout(r, 100)); }
              return { snaps, mode }; }""")
            lit = [min(sum(1 for v in s[sd] if v > 40) / len(s[sd]) for sd in ('blue', 'red')) for s in st["snaps"]]
            chg = [sum(abs(a - b) for sd in ('blue', 'red') for a, b in zip(s1[sd], s2[sd])) / 20 for s1, s2 in zip(st["snaps"], st["snaps"][1:])]
            ok5 = len(lit) == 12 and min(lit) >= .5 and len(chg) == 11 and min(chg) > 1.5
            ck("V5", f"흐르는 빛줄기 {T} — 1.2초 내내 두 쪽 빛 있음(≥ 50% 점) · 매 0.1초 변한다", ok5, json.dumps(dict(lit_min=round(min(lit), 2) if lit else None, chg_min=round(min(chg), 2) if chg else None, mode=st["mode"]), ensure_ascii=False))
            # V6 얼굴 보호
            fc = pg.evaluate(FACE_JS); worst = []; n_pts = 0
            for rep in range(5):
                vals = pg.evaluate("""(o)=>{ const cv = document.querySelector('#s-faceoff .fo3-fxb'), sr = document.getElementById('fo3-stage').getBoundingClientRect(), k = cv.width / sr.width;
                  const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data, out = [];
                  for(const f of o.faces){ const U = o.U[f.side]; let mx = 0, n = 0; for(let i = 0; i < 7; i++) for(let j = 0; j < 6; j++){ const u = U[0] + (U[1] - U[0]) * i / 6, v = o.V[0] + (o.V[1] - o.V[0]) * j / 5;
                      const X = Math.round((f.l + f.w * u - sr.left) * k), Y = Math.round((f.t + f.h * v - sr.top) * k); if(X < 0 || Y < 0 || X >= cv.width || Y >= cv.height) continue; n++; mx = Math.max(mx, d[(Y * cv.width + X) * 4 + 3]); }
                    out.push([f.side, f.role, mx, n]); } return out; }""", {"faces": fc, "U": STAR_U, "V": STAR_V})
                n_pts = sum(v[3] for v in vals)
                worst.append(max(vals, key=lambda v: v[2]) if vals else None)
                pg.wait_for_timeout(150)
            wmax = max((w[2] for w in worst if w), default=None)
            ck("V6", f"얼굴 보호 {T} — 모든 선수 얼굴 상자 점에서 뒤 캔버스 알파 ≤ 12(0.15초마다 5번)", bool(fc) and n_pts >= len(fc) * 30 and wmax is not None and wmax <= 12,
               json.dumps(dict(faces=len(fc), pts=n_pts, worst=max((w for w in worst if w), key=lambda w: w[2], default=None)), ensure_ascii=False))
            # V7 착지 섬광 겹침
            px = pg.evaluate("""async ()=>{ const sc = document.getElementById('s-faceoff'), cv = sc.querySelector('.fo3-fxf'), sr = document.getElementById('fo3-stage').getBoundingClientRect();
              const x = sr.width * .22, y = sr.height * .18, r = Math.min(sr.width, sr.height) * .12, k = cv.width / sr.width;
              FaceoffFX._flashTest(x, y, r, 6); await new Promise(res => requestAnimationFrame(() => requestAnimationFrame(res)));
              const x0 = Math.max(0, Math.round((x - r * .6) * k)), y0 = Math.max(0, Math.round((y - r * .6) * k)), w = Math.round(r * 1.2 * k), h = Math.round(r * 1.2 * k);
              const d = cv.getContext('2d').getImageData(x0, y0, w, h).data; let mx = 0; for(let i = 3; i < d.length; i += 4) if(d[i] > mx) mx = d[i];
              return { mx, st: FaceoffFX.state }; }""")
            ok7 = rec["flashMax"] >= .3 and rec["flashMax"] <= FLASH_CAP + .01 and px["st"] == 'idle' and 0 < px["mx"] <= FLASH_PX_MAX
            ck("V7", f"착지 섬광 겹침 {T} — 실제 흐름 살아 있는 섬광 합 .3 ~ {FLASH_CAP} · 같은 자리 섬광 6개 → 앞 캔버스 최대 알파 ≤ {FLASH_PX_MAX}", ok7,
               json.dumps(dict(flashMax=round(rec["flashMax"], 3), px=px, nw=rec["nw"]), ensure_ascii=False))
            # V8 누름
            if vw == 390:
                pg.evaluate("()=>{ window.__sgp = 0; const o = window.startGamePlay; window.startGamePlay = function(){ window.__sgp++; return o.apply(this, arguments); }; }")
                c = pg.evaluate("()=>{ const r = document.querySelector('#s-faceoff .fo3-pb').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
                pg.mouse.click(c[0], c[1]); pg.wait_for_timeout(700)
                n8, scr8 = pg.evaluate("()=>window.__sgp"), pg.evaluate("()=>currentScreen()")
                ck("V8", f"누름 {T} — 등장 중에는 못 누른다 · idle 에서 진짜 클릭 → startGamePlay 1회 · 경기 화면", rec["pbHit"] is False and n8 == 1 and scr8 == 'game',
                   json.dumps(dict(pbHitDuringEntrance=rec["pbHit"], calls=n8, scr=scr8), ensure_ascii=False))
            else:
                lg = pg.evaluate("""async ()=>{ const sc = document.getElementById('s-faceoff'), pb = sc.querySelector('.fo3-pb'), cf = sc.querySelector('.fo3-fxf'), cb = sc.querySelector('.fo3-fxb');
                  const amax = cv => { const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data; let mx = 0, n = 0; for(let i = 3; i < d.length; i += 16){ if(d[i] > mx) mx = d[i]; if(d[i] > 20) n++; } return [mx, n]; };
                  pb.click(); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
                  return { leaving: sc.classList.contains('leaving'), scr: currentScreen(), front: amax(cf), back: amax(cb), st: FaceoffFX.state }; }""")
                ok8 = lg["leaving"] and lg["scr"] == 'game' and lg["front"][0] >= 100 and lg["back"][1] >= 200 and lg["st"] == 'off'
                ck("V8", f"누른 뒤 그림 유지 {T} — 떠나는 중(.leaving) · 누름 섬광(앞 캔버스 알파 ≥ 100) · 빛줄기(뒤 캔버스) 그대로", ok8, json.dumps(lg, ensure_ascii=False))
            pg.evaluate("()=>{ clearInterval(window.__rec.iv); window.__rec = null; }") if pg.evaluate("()=>!!window.__rec") else None
            allerrs += errs; ctx.close()
        # ── V9 정리 ──
        if not NEG.on or NEG.m == 'nostop':
            ctx, pg, errs = open_page(br, 390, 844, 2)
            pg.evaluate("()=>startBattle()"); wait_state(pg, 'hold', 6)
            pg.wait_for_function("()=>{ const b = document.querySelector('#flag-wipe .c9-ad-btn'); return b && !b.disabled; }", timeout=20000); pg.click("#flag-wipe .c9-ad-btn")
            wait_fx(pg, 'idle', 9); pg.wait_for_timeout(300)
            pg.evaluate("()=>startGamePlay()"); pg.wait_for_timeout(400)
            a = pg.evaluate("()=>({ st: FaceoffFX.state, run: FaceoffFX._running, scr: currentScreen() })")
            # 등장 중 경기 시작
            pg.evaluate("()=>{ G.player.tickets = 5; goScreen('lobby'); }"); pg.wait_for_timeout(400)
            pg.evaluate("()=>startBattle()"); wait_state(pg, 'hold', 6)
            pg.wait_for_function("()=>{ const b = document.querySelector('#flag-wipe .c9-ad-btn'); return b && !b.disabled; }", timeout=20000); pg.click("#flag-wipe .c9-ad-btn")
            te = wait_fx(pg, 'entrance', 6)
            pg.evaluate("()=>startGamePlay()"); pg.wait_for_timeout(2500)
            b = pg.evaluate("()=>({ st: FaceoffFX.state, pb: !!document.querySelector('#s-faceoff .fo3-pbw.on'), scr: currentScreen() })")
            # 두 번째 판
            pg.evaluate("()=>{ G.player.tickets = 5; goScreen('lobby'); }"); pg.wait_for_timeout(400)
            pg.evaluate("()=>startBattle()"); wait_state(pg, 'hold', 6)
            pg.wait_for_function("()=>{ const b = document.querySelector('#flag-wipe .c9-ad-btn'); return b && !b.disabled; }", timeout=20000); pg.click("#flag-wipe .c9-ad-btn")
            t2 = wait_fx(pg, 'idle', 9)
            c2 = pg.evaluate("()=>!!document.querySelector('#s-faceoff .fo3-pbw.on')")
            ok9 = a["st"] == 'off' and a["run"] is False and a["scr"] == 'game' and te is not None and b["st"] == 'off' and not b["pb"] and b["scr"] == 'game' and t2 is not None and c2
            ck("V9", "정리 — idle 에서 시작 → off · 고리 멈춤 / 등장 중 시작 → 2.5초 뒤에도 off · 버튼 꺼짐 / 두 번째 판 idle", ok9, json.dumps(dict(idle_start=a, entrance=te is not None, mid=b, second=t2 is not None and c2), ensure_ascii=False))
            allerrs += errs; ctx.close()
        # ── V10 동작 줄이기 ──
        if not NEG.on or NEG.m == 'rmanim':
            ctx, pg, errs = open_page(br, 390, 844, 2, reduced=True, pre=[RM_FAKE] if NEG.is_('rmanim') else None)
            pg.evaluate("()=>startBattle()"); wait_state(pg, 'hold', 6)
            pg.wait_for_function("()=>{ const b = document.querySelector('#flag-wipe .c9-ad-btn'); return b && !b.disabled; }", timeout=20000); pg.click("#flag-wipe .c9-ad-btn")
            try: pg.wait_for_function("()=>!document.getElementById('flag-wipe')", timeout=5000)
            except Exception: pass
            pg.wait_for_timeout(300)
            r = pg.evaluate("""async ()=>{ const sc = document.getElementById('s-faceoff'), cv = sc.querySelector('.fo3-fxb'), snap = () => cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data.slice();
              const a = snap(); await new Promise(r => setTimeout(r, 400)); const b = snap(); let mx = 0, lit = 0; for(let i = 0; i < a.length; i++){ const d = Math.abs(a[i] - b[i]); if(d > mx) mx = d; if((i & 3) === 3 && a[i] > 0) lit++; }
              return { st: FaceoffFX.state, pb: !!sc.querySelector('.fo3-pbw.on'), anims: [...sc.querySelectorAll('.fo3-p')].reduce((n, e) => n + e.getAnimations().length, 0), stg: document.getElementById('fo3-stage').style.transform, diff: mx, same: mx <= 2, lit, pre: sc.classList.contains('fofx-pre') }; }""")
            ck("V10", "동작 줄이기 — 곧바로 최종 그림(idle · 버튼 · 애니메이션 0 · 무대 변환 없음 · 광채가 있고 멈춤)", r["st"] == 'idle' and r["pb"] and r["anims"] == 0 and not r["stg"] and r["same"] and r["lit"] >= 200 and not r["pre"], json.dumps(r, ensure_ascii=False))
            allerrs += errs; ctx.close()
        # ── V11 BGM ──
        if not NEG.on or NEG.m == 'bgmearly':
            ctx, pg, errs = open_page(br, 390, 844, 2)
            pg.evaluate("()=>{ window.__bgm = []; const f = BGM.forScreen; BGM.forScreen = function(id){ window.__bgm.push([id, FlagWipe.state, !!document.querySelector('#flag-wipe .c9-adcard.out')]); return f.apply(this, arguments); }; startBattle(); }")
            wait_state(pg, 'hold', 6); pg.wait_for_timeout(300)
            pg.wait_for_function("()=>{ const b = document.querySelector('#flag-wipe .c9-ad-btn'); return b && !b.disabled; }", timeout=20000); pg.click("#flag-wipe .c9-ad-btn")
            wait_fx(pg, 'entrance', 6); pg.wait_for_timeout(300)
            log = pg.evaluate("()=>window.__bgm")
            fo = [(s, out) for i, s, out in log if i == 'faceoff']
            ck("V11", "BGM — 덮인 동안 대전 준비 곡으로 안 바꾼다(입장한 뒤 — 카드가 나가고 깃발이 걷힐 때만 · 표본 ≥ 1)", bool(fo) and all(out for s, out in fo), json.dumps(log, ensure_ascii=False))
            allerrs += errs; ctx.close()
        # ── V13 실패한 그림 다시 받기 ──
        if not NEG.on or NEG.m == 'streamfail':
            hit = {"n": 0}
            def _flaky(route):
                hit["n"] += 1
                if hit["n"] == 1 or NEG.is_('streamfail'): route.abort()
                else: route.continue_()
            ctx, pg, errs = open_page(br, 390, 844, 2, route=("**/assets/fx/stream-blue.webp", _flaky))
            try: pg.wait_for_function("()=>FlagWipe.ready.length === FlagWipe.designs.length", timeout=20000)
            except Exception: pass
            pg.wait_for_timeout(800)
            n_warm = hit["n"]
            pg.evaluate("()=>startBattle()"); wait_state(pg, 'hold', 6)
            pg.wait_for_function("()=>{ const b = document.querySelector('#flag-wipe .c9-ad-btn'); return b && !b.disabled; }", timeout=20000); pg.click("#flag-wipe .c9-ad-btn")
            wait_fx(pg, 'idle', 9); pg.wait_for_timeout(900)
            lit = pg.evaluate("""async ()=>{ const sc = document.getElementById('s-faceoff'), cv = sc.querySelector('.fo3-fxb'), vs = sc.querySelector('.fo4-vs'), stg = document.getElementById('fo3-stage');
              const sr = stg.getBoundingClientRect(), vr = vs.getBoundingClientRect(), cx = vr.left + vr.width / 2 - sr.left, cy = vr.top + vr.height / 2 - sr.top, W = sr.width, H = sr.height;
              const hb = Math.min(H, W / .5), ang = Math.atan2((.32 - .76) * hb, .5 * hb) + Math.PI, ux = Math.cos(ang), uy = Math.sin(ang);
              const tx = ux > 0 ? (W - cx) / ux : ux < 0 ? -cx / ux : 1e9, ty = uy > 0 ? (H - cy) / uy : uy < 0 ? -cy / uy : 1e9, span = Math.min(tx, ty), k = cv.width / W, out = [];
              for(let n = 0; n < 3; n++){ const d = cv.getContext('2d').getImageData(0, 0, cv.width, cv.height).data; let on = 0;
                for(let i = 0; i < 10; i++){ const f = .8 + .18 * i / 9, X = Math.round((cx + ux * span * f) * k), Y = Math.round((cy + uy * span * f) * k); let mx = 0;
                  for(let j = -6; j <= 6; j += 2) for(let q = -6; q <= 6; q += 2){ const x = X + q, y = Y + j; if(x >= 0 && y >= 0 && x < cv.width && y < cv.height) mx = Math.max(mx, d[(y * cv.width + x) * 4 + 3]); }
                  if(mx > 40) on++; }
                out.push(on / 10); await new Promise(r => setTimeout(r, 150)); }
              return out; }""")
            ck("V13", "실패한 그림 다시 받기 — 로비에서 청 빛줄기 그림 첫 요청이 끊겨도 대전에서 다시 받아 청 빛줄기가 흐른다(사선 표본 ≥ 50% · 3번)", n_warm >= 1 and hit["n"] >= 2 and min(lit) >= .5,
               json.dumps(dict(req_warm=n_warm, req_total=hit["n"], lit=lit), ensure_ascii=False))
            allerrs += errs; ctx.close()
        if not NEG.on:
            ck("V12", "자바스크립트 오류 0", not allerrs, str(allerrs[:3]))
        br.close()
    srv.shutdown()
    failed = [f"{k} {n}" for k, n, ok, _ in results if not ok]
    if NEG.on: raise SystemExit(NEG.verdict(failed))
    n_ok = sum(1 for r in results if r[2])
    print(f"\n{'═══ 전부 통과' if not failed else '═══ 실패 있음'} ({n_ok}/{len(results)}) ═══")
    if not results: print("표본 0 — FAIL"); raise SystemExit(1)
    raise SystemExit(0 if not failed else 1)

if __name__ == "__main__": main()
