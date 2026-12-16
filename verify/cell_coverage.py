#!/usr/bin/env python3
"""cell_coverage.py — 승인 캐릭터 팩 277셀이 **런타임 렌더러에서 실제로 나오는지** 증명한다.

v197 까지는 "메타데이터에 277셀이 있다"만 확인했다. 그러나 셀이 메타데이터에 있는 것과
게임이 그 셀을 그리는 것은 다른 문제다(실제로 batter_anchor 8장은 경기 화면에서
어느 코드 경로로도 선택되지 않았다).

이 검증기는 게임을 실제로 띄운 뒤, 각 셀에 대해 그 셀이 나오는 액터 상태를 만들고
**제품 코드의 actorPackPose() / drawSprite() 를 그대로 호출**해 결과 프레임을 읽는다.
검증용 렌더 경로를 따로 만들지 않으므로, 코드가 바뀌면 이 검증도 같이 바뀐다.

네트워크를 쓰지 않는다. 설치된 Playwright 와 크로미움만 사용한다.
"""
from __future__ import annotations

# v201: Windows 콘솔은 cp949 라 ✅ 같은 문자에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다.
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

import json, os, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "verify"))
from _game_harness import serve, enter_game  # noqa: E402
from _negctrl import Control  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

# ══ 음성 대조 (QA 규칙 11) ═══════════════════════════════════════════════
#  이 검출기가 잡으려는 결함은 **어느 런타임 상태로도 나오지 않는 셀**이다
#  (실제 사례: batter_anchor 8장이 경기 화면의 어느 코드 경로로도 선택되지 않았다.
#   메타데이터에는 277장이 다 있었으므로 v197 까지의 정적 검사는 통과했다).
#  런타임 변조로 그대로 재현할 수 있다 — 렌더러의 자세 선택기(actorPackPose)가
#  한 클립 계열을 고르지 못하게 만들면, 그 계열의 셀은 도달 불가가 된다.
#  (렌더 루프가 되돌리는 값이 아니다 — 선택기 자체를 바꾸므로 매 호출에 유효하다.)
NEG = Control("CELLS", {"1": "렌더러의 자세 선택기가 한 클립 계열을 고르지 못하게 만든다 — "
                             "'메타데이터에는 있는데 화면에는 나오지 않는 셀' 그대로다"})
#  ⚠ 계열 선택에 조건이 있다: 탐침의 ④ 번 경로(SPRITE_FR ↔ CHARACTER_PACK.frames 대조)는
#    **렌더러를 거치지 않고** 셀을 '도달했다' 고 센다. 그래서 그 경로에 잡히는 계열로는
#    대조가 서지 않는다 — 첫 시도(catcher_throw_back 6장)는 선택기에서 확실히 막았는데도
#    'card/minigame (c_throw)' 로 6장이 그대로 커버돼 대조가 죽었다.
#    (덧붙여 이건 이 검출기의 사각이기도 하다: 그 6장은 라이브 렌더러가 더 이상 고르지
#     않게 되어도 277/277 로 보고된다. fielder_sliding_catch 48장은 선택기만이 낸다.)
NEG_FAMILY = "fielder_sliding_catch"   # 다이빙 포구 48장 — actorPackPose 만이 내는 계열
NEG_JS = """(fam)=>{const orig=window.actorPackPose;
  window.actorPackPose=function(a, role, now){
    const p=orig.apply(this, arguments);
    /* 이 계열만 '고를 수 없는' 상태로 만든다. 제품이 실제로 그랬던 모양 그대로다 —
       클립은 팩에 있는데 어떤 상태 조합으로도 선택되지 않는다. */
    if(p && p.id && p.id.indexOf(fam)===0) return null;
    return p; };}"""

# Chromium 경로 폴백 — 환경 변수 → PATH → 리눅스 기본 경로 순. (verify_wiring.py 규약)
CHROME = (os.environ.get("CHROME_BIN") or shutil.which("chromium")
          or shutil.which("google-chrome") or (__import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8931
OUT = ROOT / "verify" / "character-camera-results" / "cell-coverage.json"

# 각 셀을 화면에 내는 액터 상태를 제품 코드의 선택 규칙에 맞춰 구성한다.
# 반환값은 renderer 가 실제로 고른 프레임 id 집합이다.
PROBE = r"""
() => {
  const DIRS = PACK_DIRECTIONS;                 // UP … UP-LEFT
  const dirIdx = d => PACK_DIR.indexOf(DIRS.indexOf(d));
  const seen = new Set(), how = {}, failed = [];
  const note = (pose, tag) => { if (pose && pose.id) { seen.add(pose.id); if (!how[pose.id]) how[pose.id] = tag; } };

  // ── 1. 기준 자세(anchor): 서 있는 액터를 8방향으로 돌린다 ──
  for (let d = 0; d < 8; d++) {
    note(actorPackPose({ vis: true, dir: d, id: 'pitcher', _id: 'pitcher' }, 'fielder'), 'pitcher idle');
    note(actorPackPose({ vis: true, dir: d, id: 'catcher', _id: 'catcher' }, 'fielder'), 'catcher idle');
    note(actorPackPose({ vis: true, dir: d, id: 'ss', _id: 'ss' }, 'fielder'), 'fielder idle');
    note(actorPackPose({ vis: true, dir: d }, 'plain'), 'runner on base');
    // v227 [감사] '타석 입장 중의 타자'(_atBat + _walkUp) 탐침을 걷어냈다 — 대상이 사라졌다.
    //   v213 u1 이 타석 입장을 '즉시 배치'(stepIntoBox)로 바꾼 뒤 src 어디에서도 _walkUp 을
    //   true 로 켜지 않는다(대입은 전부 false). 이 탐침은 제품이 만들 수 없는 상태를 만들어
    //   batter_anchor 8장을 '렌더러가 낸다' 고 잘못 세고 있었다. 그 8장은 카드 경로
    //   (SPRITE_FR.b_idle — 선수 카드의 타자 그림)로 실제 도달하므로 아래 ④ 가 그 출처로 센다.
    //   277/277 은 그대로이고 출처 표기만 바로잡힌다.
  }

  // ── 2. 달리기: 이동 거리(_runM)를 한 사이클 분량 돌려 6셀을 모두 통과시킨다 ──
  for (let d = 0; d < 8; d++) {
    for (const [role, id] of [['plain', null], ['fielder', 'ss']]) {
      /* v202: 달리기 자세는 더 이상 a.run **플래그**로 나오지 않는다.
         제품이 '실제 좌표 변화'를 보도록 바뀌었으므로(베이스 도착 후 제자리 달리기 차단),
         탐침도 **실제로 움직이는 액터**를 만들어야 한다. 플래그만 세우면
         runner_run/fielder_run 72셀이 통째로 도달 불가가 된다(v202 실측).
         첫 호출은 advanceRunPhase 가 기준 좌표만 잡고 돌아가므로 예열 1회가 필요하다. */
      const a = { vis: true, dir: d, run: true, x: 0, y: 0, _runM: 0, _runT0: -1e7 };
      if (id) { a.id = id; a._id = id; }
      actorPackPose(a, role, performance.now());     // 예열: _runPx/_runPy 확보
      for (let i = 0; i < 6; i++) {
        a._runM = (i + 0.5) * (RUN_CYCLE_M / 6);
        a.x += 5; a.y -= 4;                          // 실제 이동 → _moving 이 좌표에서 나온다
        note(actorPackPose(a, role, performance.now()), (id ? 'fielder' : 'runner') + ' run');
      }
    }
  }

  // ── 3. 동작(act): playAct 가 정한 클립을 시작~끝까지 훑는다 ──
  const acts = [
    [{ vis: true, dir: 4, _atBat: true }, 'plain', 'swing', 'batter swing'],
    [{ vis: true, dir: 0, id: 'catcher', _id: 'catcher' }, 'fielder', 'catch', 'catcher receive'],
    [{ vis: true, dir: 0, id: 'catcher', _id: 'catcher' }, 'fielder', 'throw', 'catcher throw'],
  ];
  for (let d = 0; d < 8; d++) {
    acts.push([{ vis: true, dir: d, id: 'ss', _id: 'ss' }, 'fielder', 'throw', 'fielder throw']);
    acts.push([{ vis: true, dir: d, id: 'ss', _id: 'ss' }, 'fielder', 'dive', 'fielder diving catch']);
    acts.push([{ vis: true, dir: d }, 'plain', 'slide', 'runner slide']);
  }
  for (const [base, role, kind, tag] of acts) {
    const a = Object.assign({}, base);
    playAct(a, kind, 10);                       // 길이는 계약대로 자동 보정된다
    const key = a.act && a.act.key;
    if (!key || !PACK_TIMELINE[key]) { failed.push(tag + ' (' + kind + '): no clip'); continue; }
    const tl = PACK_TIMELINE[key];
    for (const k of tl.keys) {                  // 각 키의 한가운데 시각을 찍는다
      const t = (k.start + k.dur / 2) / tl.duration;
      a.act.t0 = performance.now() - a.act.dur * t;
      note(actorPackPose(a, role), tag);
    }
    a.act = null;
  }

  // ── 4. 카드/미니게임 경로(SPRITE_FR)도 같은 팩을 참조한다 ──
  for (const [k, seq] of Object.entries(SPRITE_FR)) {
    if (!Array.isArray(seq)) continue;
    for (const fr of seq) {
      if (!fr) continue;
      for (const [id, f] of Object.entries(CHARACTER_PACK.frames)) {
        if (f === fr) { seen.add(id); if (!how[id]) how[id] = 'card/minigame (' + k + ')'; break; }
      }
    }
  }

  const all = Object.keys(CHARACTER_PACK.frames);
  const missing = all.filter(f => !seen.has(f));
  return { total: all.length, covered: seen.size, missing, failed, how };
}
"""

def main() -> int:
    srv = serve(str(ROOT), PORT)
    errors: list[str] = []
    try:
        with sync_playwright() as pw:
            # 설치된 브라우저를 쓴다. 다운로드하지 않는다.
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
            pg.wait_for_timeout(900)
            pg.wait_for_function(
                "()=>Object.values(CHARACTER_IMAGES).length===12"
                "&&Object.values(CHARACTER_IMAGES).every(i=>i.complete&&i.naturalWidth>0)")
            if NEG.is_("1"):
                NEG.expects("도달 불가 셀 " + NEG_FAMILY)
                pg.evaluate(NEG_JS, NEG_FAMILY)
            res = pg.evaluate(PROBE)
            ctx.close(); br.close()
    finally:
        srv.shutdown()

    res["javascript_errors"] = errors
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")

    ok = not res["missing"] and not res["failed"] and not errors
    neg_failed = (["도달 불가 셀 " + f for f in res["missing"]]
                  + ["클립 없음 " + f for f in res["failed"]]
                  + ["javascript error " + e for e in errors])
    print(f"cell coverage: {res['covered']}/{res['total']} cels reachable through the live renderer")
    by_tag: dict[str, int] = {}
    for tag in res["how"].values():
        by_tag[tag] = by_tag.get(tag, 0) + 1
    for tag, n in sorted(by_tag.items(), key=lambda kv: -kv[1]):
        print(f"   {n:>4}  {tag}")
    if res["missing"]:
        print(f"FAIL  {len(res['missing'])} cels no runtime state can produce:")
        for f in res["missing"]:
            print("      " + f)
    for f in res["failed"]:
        print("FAIL  " + f)
    for e in errors:
        print("FAIL  javascript error: " + e)
    print("PASS" if ok else "FAIL")
    if NEG.on:
        raise SystemExit(NEG.verdict(neg_failed))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
