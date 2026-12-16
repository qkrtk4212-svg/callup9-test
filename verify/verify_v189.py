# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v189.py — 중계창 = 전술창 + 3줄 규칙 · 타자/투수 중심 줌인

[지적]
 ① 기본 상태에서 타자/투수 중심 줌인이 이뤄지지 않는다
 ② 중계창이 '전술창 + 3줄' 규칙보다 크다

[v192 이관]
  공격/수비 natural 높이를 즉시 따라가면 같은 mini 단계에서도 이닝 경계마다 필드가 흔들린다.
  따라서 mini/full 별 최대 필요 높이를 예약하고, 같은 단계의 내용 교체는 래퍼/필드를 고정한다.
  기본 camZoom 은 숫자로 못 박지 않는다 — 제품의 idleZoom() 과 비교한다.
  (v227 [감사] 여기 적혀 있던 'v194 현재 기본 camZoom 계약은 2.20' 은 낡았다. v197/v198 이후
   기본 배율은 폰 1.50 · PC 1.40 이다(src/06-render.js CAM_IDLE_ZOOM·idleZoom). 단정은 이미 idleZoom() 기준.)

[v227 감사 — pc 뷰 제외]
  1920×1080 은 wide-game 이라 엔진이 setColH(fw,wrap,gh,gh)·_fieldH=gh 로 **강제**하고 본문을
  gh-110-head 로 자른다(src/04-engine.js layoutGameColumn wide 분기). 컬럼 합·필드 하한·③ 재현이
  구조상 상수라 아무것도 못 잡는다. pc 의 기본 상태·이닝 후 래퍼 규칙은 verify_v190 pc ④/⑧
  (wide 에선 핸들이 숨어 드래그가 무효 → 기본 상태 그대로)과 verify_v192 pc ② 가 잰다.
  수동 진단용으로는 V189_ONLY=pc 로 여전히 돌릴 수 있다(게이트 기본 목록에서만 뺐다).

[부수 결함]
  · 앵커 갱신 조건이 `_lastGameH` 를 갱신한 **뒤에** 비교해 항상 거짓 → 앵커가 첫 값에 굳음
  · fenceFitFieldH()는 v192부터 제품 클램프가 아니라 과거 진단값으로만 유지
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _game_harness import serve, enter_game, wait_panel, settle_layout

#  ⚠ v191 에서 높이 변화가 보간(0.42s)된다. 전이 정착 대기(1.1s) 없이 재면
#    수렴 전 값이 잡혀 규칙 위반으로 오판한다.

#  v227 [감사] pc(1920×1080, wide-game)는 기본 목록에서 뺐다 — 위 docstring '[v227 감사 — pc 뷰 제외]'.
#    뷰 하나에 경기 진입 + 이닝 스킵 2회라 약 25초가 들었고, 그 뷰의 단정은 전부 상수이거나
#    verify_v190 pc ④/⑧ · verify_v192 pc ② 와 겹쳤다. m360/mobile 의 단계별 '래퍼 = 전술창 + 3줄'
#    (기본 상태, 이닝 교체 후) 은 여기에만 있으므로 그대로 둔다.
ALL_VIEWS = [("m360",360,730), ("mobile",430,932), ("pc",1920,1080)]
VIEWS = [v for v in ALL_VIEWS if v[0] != "pc"]
if os.environ.get('V189_ONLY'):
    VIEWS=[v for v in ALL_VIEWS if v[0]==os.environ['V189_ONLY']]

PORT = 9831

PROBE = """()=>{const p=document.getElementById('tactic-panel');
  const w=document.getElementById('cw-wrap'), cw=document.querySelector('#s-game .cw');
  const fw=document.querySelector('#s-game .field-w'), hd=document.getElementById('cw-handle');
  const sg=document.getElementById('s-game'); const box=document.getElementById('tactic-box');
  if(!p||!w||!cw||!fw||!sg) return null;
  const cs=getComputedStyle(cw);
  const gap=parseFloat(cs.rowGap||cs.gap)||0;
  const cwPad=(parseFloat(cs.paddingTop)||0)+(parseFloat(cs.paddingBottom)||0);
  const lineH=(typeof cwLineHeight==='function')?cwLineHeight(cw):0;
  const hh=hd?hd.getBoundingClientRect().height:0;
  const panelH=p.getBoundingClientRect().height;
  const cwMin=Math.round(lineH*3+gap*2+cwPad);
  return {view:_tacticView, folded:!!(box&&box.classList.contains('folded')),
          panel:Math.round(panelH), wrap:Math.round(w.getBoundingClientRect().height),
          cw:Math.round(cw.getBoundingClientRect().height),
          field:Math.round(fw.getBoundingClientRect().height),
          gameH:Math.round(sg.getBoundingClientRect().height),
          hh:Math.round(hh), lineH, cwMin,
          expectWrap: Math.round(hh + cwMin + panelH),
          camZoom:+camZoom.toFixed(3), CAM_IDLE:idleZoom(),
          camFX:+camFX.toFixed(2), camFY:+camFY.toFixed(2), cvW, cvH,
          bgScale:+bgScale.toFixed(6), bgX, bgY,
          userZoom:+userZoom.toFixed(3),
          baseScale:(typeof _baseScale!=='undefined')?+_baseScale.toFixed(4):-1,
          fenceFit:(typeof fenceFitFieldH==='function')?fenceFitFieldH():-1,
          fieldMin:(typeof fieldMinPx==='function')?fieldMinPx(sg.getBoundingClientRect().height):0,
          sum:Math.round(fw.getBoundingClientRect().height+w.getBoundingClientRect().height),
          // v215: v196 의 wide-game 은 필드와 래퍼를 **나란히** 놓는다.
          wide:!!document.getElementById('s-game').classList.contains('wide-game'),
          sgScroll:sg.scrollHeight-sg.clientHeight,
          clipped:Math.round(p.getBoundingClientRect().bottom-sg.getBoundingClientRect().bottom)};}"""

def main():
    from playwright.sync_api import sync_playwright
    # v214: 리눅스 경로 하나만 보던 것을 OS 표준 경로까지 넓힌다(정본 verify/_chrome.py).
    import shutil as _sh
    cb = next((p for p in (os.environ.get('CHROME_BIN'),
                           _sh.which('chromium'), _sh.which('google-chrome'), _sh.which('chrome'),
                           r'C:/Program Files/Google/Chrome/Application/chrome.exe',
                           r'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
                           '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                           '/opt/pw-browsers/chromium-1194/chrome-linux/chrome')
               if p and os.path.exists(p)),
              '/opt/pw-browsers/chromium-1194/chrome-linux/chrome')
    if not os.path.exists(cb): print("Chromium 없음"); return 3
    #  v227 [감사] 뷰가 0개면(V189_ONLY 오타 등) 검사 0건으로 '전부 통과 (0항목)' 이 찍혔다 — 표본 0 은 통과가 아니다.
    if not VIEWS:
        print(f"  ❌ 잴 뷰가 없다 — V189_ONLY={os.environ.get('V189_ONLY')!r} (아는 뷰: "
              + ", ".join(v[0] for v in ALL_VIEWS) + ")")
        return 1
    srv = serve(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), PORT)
    #  v227 [감사] ③ 생략(전술창 미등장)은 notes(✅)에 들어가 통과 수에 셌다. 따로 모아 ⏭ 로 찍고 세지 않는다.
    fails, notes, skips = [], [], []
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=cb, args=["--no-sandbox"])
        for vname, vw, vh in VIEWS:
            ctx = br.new_context(viewport={"width":vw,"height":vh},
                                 device_scale_factor=2 if vw < 1000 else 1)
            pg = ctx.new_page(); errs=[]
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(2300)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};}")
            def ck(n,c,d=""): (notes if c else fails).append(f"[{vname}] {n}"+(f" — {d}" if d and not c else ""))

            if not enter_game(pg):
                ck("⓪ 경기 진입", False, "진입 실패"); ctx.close(); continue
            ck("⓪ 경기 진입", True); ck("⓪ 전술창 등장", wait_panel(pg))

            def rule(label, r):
                if not r: ck(label+" 측정", False, "요소 없음"); return
                #  ② 중계창 = 핸들 + 3줄 + 전술창  (접힘은 헤더만이라 규칙 적용 대상)
                # v192: 펜스는 제품 클램프가 아니다. 시각 안전 하한에서만 여유가 전술창으로 간다.
                clamped = (r["field"] <= r.get("fieldMin", 0) + 1)
                # ⚠ v215: wide-game(v196) 에서는 래퍼가 필드 **옆에** 붙어 화면 높이를 통째로 쓴다
                #   (styles/22-character-camera.css: `#s-game.wide-game #cw-wrap{height:100%}`).
                #   '래퍼 = 전술창 + 3줄' 은 세로로 쌓였을 때의 식이라 가로 배치에는 적용되지 않는다.
                #   살아 있는 계약은 '전술창과 3줄이 들어갈 만큼은 된다' 이다.
                #   (v227 [감사] 게이트 기본 뷰 m360/mobile 은 wide 가 아니다 — 이 분기는 V189_ONLY=pc 수동 실행에서만 돈다.)
                if r.get("wide"):
                    ck(label+" 래퍼 ≥ 전술창 + 3줄(wide)", r["wrap"] >= r["expectWrap"] - 6,
                       f'wrap {r["wrap"]} / 최소 {r["expectWrap"]}')
                elif clamped or r["folded"]:
                    ck(label+" 래퍼 ≥ 전술창 + 3줄", r["wrap"] >= r["expectWrap"] - 6,
                       f'wrap {r["wrap"]} / 최소 {r["expectWrap"]}')
                else:
                    ck(label+" 래퍼 = 전술창 + 3줄", abs(r["wrap"]-r["expectWrap"]) <= 6,
                       f'wrap {r["wrap"]} vs 기대 {r["expectWrap"]}')
                if r["folded"]:
                    ck(label+" 접힘 중계 3줄 이상", r["cw"] >= r["cwMin"]-3,
                       f'cw {r["cw"]} / 최소 {r["cwMin"]}')
                else:
                    # v215: v201 이 뒤집었다 — "3줄은 이제 최대가 아니라 **최소**다".
                    #   전술창이 숨으면 그 자리를 문자중계가 가져간다.
                    ck(label+" 중계가 3줄 이상분", r["cw"] >= r["cwMin"] - 6, f'cw {r["cw"]} vs 3줄 {r["cwMin"]}')
                # v215: wide-game(v196) 은 세로로 쌓지 않는다 — 각 열이 화면 높이다.
                if r.get("wide"):
                    ck(label+" 컬럼 합 = 화면(wide)", abs(r["sum"] - r["gameH"]*2) <= 2, f'{r["sum"]}/{r["gameH"]}')
                else:
                    ck(label+" 컬럼 합 = 화면", abs(r["sum"]-r["gameH"]) <= 1, f'{r["sum"]}/{r["gameH"]}')
                ck(label+" 전술창 잘림 없음", r["clipped"] <= 1, f'{r["clipped"]}px')
                ck(label+" 화면 스크롤 없음", r["sgScroll"] <= 1, str(r["sgScroll"]))
                #  ① 기본 줌인이 살아 있는가
                ck(label+" 기본 줌인 유지", abs(r["camZoom"]-r["CAM_IDLE"]) <= 0.02,
                   f'camZoom {r["camZoom"]} / 기준 {r["CAM_IDLE"]}')
                ck(label+" 필드 시각 안전 하한",
                   r["field"] >= r.get("fieldMin",0) - 2,
                   f'field {r["field"]} / min {r.get("fieldMin",0)}')

            base = pg.evaluate(PROBE)
            rule("① 타자창", base)
            fieldA = base["field"]

            # v192: 같은 mini 단계에서 공격↔수비 내용이 바뀌어도 래퍼/필드가 흔들리면 안 된다.
            pg.evaluate("""()=>{const b=[...document.querySelectorAll('#s-game button')]
                .find(x=>x.textContent.indexOf('이닝')>=0); if(b) b.click();}""")
            pg.wait_for_timeout(3400); wait_panel(pg, 15000); pg.wait_for_timeout(900)
            pit = pg.evaluate(PROBE)
            rule("② 투수창", pit)
            # v193 이관: 패널은 자연 높이이므로 필드/래퍼는 콘텐츠에 따라 달라질 수 있다.
            # 대신 렌더 캔버스·맵 기준·카메라가 고정되어 '시점'은 변하지 않아야 한다.
            ck("② 이닝 전환 렌더 캔버스 고정", pit and pit["cvW"]==base["cvW"] and pit["cvH"]==base["cvH"],
               f'{base["cvW"]}x{base["cvH"]} → {pit and (str(pit["cvW"])+"x"+str(pit["cvH"]))}')
            ck("② 이닝 전환 맵/카메라 기준 고정", pit and abs(pit["bgScale"]-base["bgScale"])<1e-4
               and abs(pit["bgX"]-base["bgX"])<=1 and abs(pit["bgY"]-base["bgY"])<=1
               and abs(pit["camZoom"]-base["camZoom"])<=.02,
               f'field {fieldA}→{pit and pit["field"]}, cam {base["camZoom"]}→{pit and pit["camZoom"]}')

            # 다시 타자창 → 예약 높이는 그대로이며 초기 기하로 정확히 복귀해야 한다.
            pg.evaluate("""()=>{const b=[...document.querySelectorAll('#s-game button')]
                .find(x=>x.textContent.indexOf('이닝')>=0); if(b) b.click();}""")
            pg.wait_for_timeout(3400)
            if wait_panel(pg, 15000):
                pg.wait_for_timeout(900)
                back = pg.evaluate(PROBE)
                rule("③ 타자창 복귀", back)
                ck("③ mini 래퍼 재현", back and abs(back["wrap"]-base["wrap"]) <= 2,
                   f'{base["wrap"]} → {back and back["wrap"]}')
                ck("③ 필드도 원래대로 회복", back and abs(back["field"]-fieldA) <= 2,
                   f'{fieldA} → {back and back["field"]}')
            else:
                skips.append(f"[{vname}] ③ 전술창 미등장(경기 종료) — 표본 0, 생략")

            # 단계 전환에서도 규칙이 유지되는가
            for view in ("full","fold","mini"):
                pg.evaluate(f"()=>{{_tacticView='{view}'; applyTacticFold();}}"); settle_layout(pg)
                rule(f"④ {view}", pg.evaluate(PROBE))

            ck("JS 오류 0", len(errs)==0, str(errs[:2]))
            ctx.close()
        br.close()
    srv.shutdown()
    print("\n".join("  ✅ " + n for n in notes))
    if skips:
        print("\n".join("  ⏭ SKIP " + s for s in skips))
    if fails:
        print("\n".join("  ❌ " + f for f in fails))
        print(f"\n═══ 통과 {len(notes)} / 실패 {len(fails)}"
              + (f" / SKIP {len(skips)}" if skips else "") + " ═══"); return 1
    print(f"\n═══ 전부 통과 ({len(notes)}항목"
          + (f" · SKIP {len(skips)}" if skips else "") + ") ═══"); return 0

if __name__ == "__main__":
    sys.exit(main())
