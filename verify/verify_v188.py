# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v188.py — 전술창 스크롤 · 드래그 한계 · 펼침 가능성 (상황 조합 점검)

[지적 3건]
 ① 전술창이 스크롤된다(내용 잘림)
 ② [v192 이관] 펜스 전체 노출은 더 이상 축소 한계가 아니다.
    중계창은 시각 안전 하한까지 더 올라갈 수 있고 주변 풍경 노출이 정상이다.
 ③ 중계창을 끝까지 내린 뒤 전술창을 펼치면 **펼쳐지지 않는다**
    (실측: 래퍼 144px 인데 패널이 399px 필요)

[v192 이관] 현재 계약은 전술 단계 예약 높이 + 중계 3줄을 남기고,
필드는 fieldMinPx() 시각 안전 하한까지만 제한한다. fenceFitFieldH는 진단용 과거 값이다.
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _game_harness import serve, enter_game, wait_panel, settle_layout

#  ⚠ v191 에서 높이 변화가 보간(0.42s)된다. 전이 정착 대기(1.1s) 없이 재면
#    수렴 전 값이 잡혀 규칙 위반으로 오판한다.

VIEWS = [("m360",360,730), ("mobile",430,932), ("pc",1920,1080)]
if os.environ.get('V188_ONLY'):
    VIEWS=[v for v in VIEWS if v[0]==os.environ['V188_ONLY']]

PORT = 9621

PROBE = """()=>{const p=document.getElementById('tactic-panel');
  const body=p?p.querySelector('.tactic-body'):null;
  const box=document.getElementById('tactic-box');
  const fw=document.querySelector('#s-game .field-w'), w=document.getElementById('cw-wrap');
  const cw=document.querySelector('#s-game .cw'), sg=document.getElementById('s-game');
  if(!p||!fw||!w||!cw||!sg) return null;
  const sr=sg.getBoundingClientRect();
  const folded = !!(box && box.classList.contains('folded'));
  const kids=[...cw.children];
  const lineH = kids.length ? Math.round(kids[kids.length-1].getBoundingClientRect().height) : 0;
  return {view:_tacticView, folded,
          field:Math.round(fw.getBoundingClientRect().height),
          wrap:Math.round(w.getBoundingClientRect().height),
          cw:Math.round(cw.getBoundingClientRect().height),
          panel:Math.round(p.getBoundingClientRect().height),
          lineH, fits3: lineH ? (cw.getBoundingClientRect().height >= lineH*3 - 8) : true,
          // 접힘 상태의 본문은 max-height:0 이라 스크롤 판정이 무의미하다
          bodyScrolls: (body && !folded) ? (body.scrollHeight > body.clientHeight+2) : False_,
          clipped:Math.round(p.getBoundingClientRect().bottom-sr.bottom),
          sum:Math.round(fw.getBoundingClientRect().height+w.getBoundingClientRect().height),
          // v215: v196 의 wide-game 은 필드와 래퍼를 **나란히** 놓는다.
          wide:!!document.getElementById('s-game').classList.contains('wide-game'),
          gameH:Math.round(sr.height),
          fenceFit: (typeof fenceFitFieldH==='function') ? fenceFitFieldH() : 0,
          fieldMin: (typeof fieldMinPx==='function') ? fieldMinPx(sr.height) : 0,
          sgScroll:sg.scrollHeight-sg.clientHeight};}""".replace("False_","false")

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
    srv = serve(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), PORT)
    fails, notes = [], []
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

            def drag(dy):
                b = pg.evaluate("""()=>{const el=document.getElementById('cw-handle');
                    const r=el.getBoundingClientRect();
                    return {x:Math.round(r.left+r.width/2), y:Math.round(r.top+r.height/2)};}""")
                pg.mouse.move(b["x"], b["y"]); pg.mouse.down()
                for st in range(1,9):
                    pg.mouse.move(b["x"], b["y"]+int(dy*st/8)); pg.wait_for_timeout(25)
                pg.mouse.up(); settle_layout(pg)

            def base(label, r):
                if not r: ck(label+" 측정", False, "요소 없음"); return
                # v215: wide-game(v196) 은 세로로 쌓지 않는다 — 각 열이 화면 높이다.
                if r.get("wide"):
                    ck(label+" 컬럼 합 = 화면(wide)", abs(r["sum"] - r["gameH"]*2) <= 2, f'{r["sum"]}/{r["gameH"]}')
                else:
                    ck(label+" 컬럼 합 = 화면", abs(r["sum"]-r["gameH"]) <= 1, f'{r["sum"]}/{r["gameH"]}')
                ck(label+" 전술창 잘림 없음", r["clipped"] <= 1, f'{r["clipped"]}px')
                ck(label+" 중계 3줄 확보", r["fits3"], f'cw {r["cw"]} / line {r["lineH"]}')
                ck(label+" 화면 스크롤 없음", r["sgScroll"] <= 1, str(r["sgScroll"]))
                ck(label+" 필드 시각 안전 하한",
                   r["field"] >= r["fieldMin"] - 2,
                   f'field {r["field"]} / min {r["fieldMin"]}')
                if not r["folded"]:
                    ck(label+" 전술창 본문 스크롤 없음", r["bodyScrolls"] is False, str(r))

            # 이닝을 넘겨 **가장 큰 패널**(투수창)까지 겪게 한다
            pg.evaluate("""()=>{const b=[...document.querySelectorAll('#s-game button')]
                .find(x=>x.textContent.indexOf('이닝')>=0); if(b) b.click();}""")
            pg.wait_for_timeout(3400); wait_panel(pg, 15000); pg.wait_for_timeout(500)
            pg.evaluate("()=>{_tacticView='full'; applyTacticFold();}"); settle_layout(pg)
            base("① 투수창 full", pg.evaluate(PROBE))

            # ── 단계 순환: 필드가 더는 움직이지 않아야 한다 ──
            fields = []
            for view in ("fold","mini","full","fold","mini","full"):
                pg.evaluate(f"()=>{{_tacticView='{view}'; applyTacticFold();}}"); settle_layout(pg)
                r = pg.evaluate(PROBE); fields.append(r["field"])
                base(f"② {view}", r)
            #  ⚠ v189 에서 계약이 바뀌었다. `_panelNeed` 가 **현재 패널** 기준이 되면서
            #    중계창이 항상 '전술창 + 3줄'을 지키도록 필드가 따라 움직인다.
            #    (v188 의 '불변'은 단조 증가 시절의 기준이었다)
            #    이제 볼 것은 '같은 단계로 돌아오면 같은 값인가' 다.
            ck("② 같은 단계로 돌아오면 필드 재현", fields[:3] == fields[3:], f'{fields}')

            # ── ③ 끝까지 내린 뒤 펼치기 (보고된 버그) ──
            pg.evaluate("()=>{_tacticView='fold'; applyTacticFold();}"); settle_layout(pg)
            drag(vh)
            down = pg.evaluate(PROBE)
            base("③ 끝까지 내림", down)
            pg.evaluate("()=>{_tacticView='full'; applyTacticFold();}"); settle_layout(pg)
            up = pg.evaluate(PROBE)
            ck("③ 끝까지 내린 뒤에도 전술창이 펼쳐짐",
               up and up["panel"] > down["panel"] + 40, f'{down and down["panel"]} → {up and up["panel"]}')
            base("③ 내린 뒤 펼침", up)

            # ── ④ 끝까지 올린 뒤 단계 전환 ──
            drag(-vh)
            base("④ 끝까지 올림", pg.evaluate(PROBE))
            for view in ("fold","full","mini"):
                pg.evaluate(f"()=>{{_tacticView='{view}'; applyTacticFold();}}"); settle_layout(pg)
                base(f"④ 올린 뒤 {view}", pg.evaluate(PROBE))

            # ── ⑤ 최소화 후 이닝 전환 후 펼치기 ──
            pg.evaluate("()=>{_tacticView='fold'; applyTacticFold();}"); settle_layout(pg)
            pg.evaluate("""()=>{const b=[...document.querySelectorAll('#s-game button')]
                .find(x=>x.textContent.indexOf('이닝')>=0); if(b) b.click();}""")
            pg.wait_for_timeout(3400)
            if wait_panel(pg, 15000):
                base("⑤ 최소화→이닝전환 직후", pg.evaluate(PROBE))
                pg.evaluate("()=>{_tacticView='full'; applyTacticFold();}"); settle_layout(pg)
                r5 = pg.evaluate(PROBE)
                ck("⑤ 이닝 전환 후에도 펼쳐짐", r5 and r5["panel"] > 100, str(r5 and r5["panel"]))
                base("⑤ 이닝전환 후 펼침", r5)
            else:
                notes.append(f"[{vname}] ⑤ 이닝 후 전술창 미등장(경기 종료) — 생략")

            ck("JS 오류 0", len(errs)==0, str(errs[:2]))
            ctx.close()
        br.close()
    srv.shutdown()
    print("\n".join("  ✅ " + n for n in notes))
    if fails:
        print("\n".join("  ❌ " + f for f in fails))
        print(f"\n═══ 통과 {len(notes)} / 실패 {len(fails)} ═══"); return 1
    print(f"\n═══ 전부 통과 ({len(notes)}항목) ═══"); return 0

if __name__ == "__main__":
    sys.exit(main())
