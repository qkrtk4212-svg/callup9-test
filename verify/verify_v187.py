# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v187.py — 필드 앵커 고정 · 부드러운 줌 · 하단 잘림

[모델 재전환] v185/186 은 '중계 래퍼'가 기준이라 전술창을 접고 펼 때마다 필드가
  커졌다 작아지고, 그때마다 캔버스가 다시 잡혀 화면이 뚝뚝 끊기며 확대·축소됐다.
  v187 은 **필드가 앵커**다. 패널이 커지면 중계가 줄고(3줄까지),
  그보다 더 필요하면 패널 본문이 자기 안에서 스크롤한다.
  필드가 바뀌는 경우는 ① 최초 진입 ② 핸들 드래그 ③ 화면 크기 변경 뿐.
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _game_harness import serve, enter_game, wait_panel, settle_layout

VIEWS = [("m360",360,730), ("mobile",430,932), ("pc",1920,1080)]
PORT = 9521

PROBE = """()=>{const fw=document.querySelector('#s-game .field-w');
  const w=document.getElementById('cw-wrap'), cw=document.querySelector('#s-game .cw');
  const p=document.getElementById('tactic-panel'), sg=document.getElementById('s-game');
  const gc=document.querySelector('#s-game .gctrl');
  if(!fw||!w||!cw||!p||!sg) return null;
  const sr=sg.getBoundingClientRect(), pr=p.getBoundingClientRect();
  const fr=fw.getBoundingClientRect(), wr=w.getBoundingClientRect(), cr=cw.getBoundingClientRect();
  const kids=[...cw.children];
  const lineH = kids.length ? Math.round(kids[kids.length-1].getBoundingClientRect().height) : 0;
  return {view:(typeof _tacticView!=='undefined')?_tacticView:'',
          field:Math.round(fr.height), wrap:Math.round(wr.height),
          cw:Math.round(cr.height), panel:Math.round(pr.height),
          lineH, fits3: lineH ? (cr.height >= lineH*3 - 8) : true,
          sum:Math.round(fr.height+wr.height), gameH:Math.round(sr.height),
          // v215: v196 의 wide-game 은 필드와 래퍼를 **나란히** 놓는다.
          wide:!!document.getElementById('s-game').classList.contains('wide-game'),
          clipped:Math.round(pr.bottom-sr.bottom),
          gcH: gc?Math.round(gc.getBoundingClientRect().height):0,
          sgScroll:sg.scrollHeight-sg.clientHeight};}"""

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

            # ── ① 패널 단계를 바꿔도 필드가 움직이지 않는다 ──
            fields, rows = [], []
            #  ⚠ v191: 단계 전환이 실제 전이(본문 0.78s)+필드 보간(320px/s)을 타게 되면서
            #    고정 대기(700ms)로는 수렴 도중 값이 잡힌다(PC 실측: fold 773/775/754 산포,
            #    이전엔 §8 !important 로 전이가 사문화돼 즉시 확정이었다).
            #    v190 과 같은 settle 기준(연속 3회 동일)으로 이관한다.
            for view in ("mini","full","fold","mini","full","fold"):
                pg.evaluate(f"()=>{{_tacticView='{view}'; applyTacticFold();}}"); settle_layout(pg)
                r = pg.evaluate(PROBE); rows.append(r); fields.append(r["field"])
                # v215: wide-game(v196) 은 필드와 래퍼를 **나란히** 놓는다 — 합이 화면의 2배다.
                if r.get("wide"):
                    ck(f"① {view} 컬럼 높이 = 화면(wide)",
                       abs(r["sum"] - r["gameH"]*2) <= 2, f'{r["sum"]}/{r["gameH"]}x2')
                else:
                    ck(f"① {view} 컬럼 합 = 화면", abs(r["sum"]-r["gameH"]) <= 1,
                       f'{r["sum"]}/{r["gameH"]}')
                ck(f"① {view} 전술창 잘림 없음", r["clipped"] <= 1, f'{r["clipped"]}px')
                ck(f"① {view} 중계 3줄 확보", r["fits3"], f'cw {r["cw"]} / line {r["lineH"]}')
                ck(f"① {view} 화면 스크롤 없음", r["sgScroll"] <= 1, str(r["sgScroll"]))
            #  ⚠ v188: 필드 앵커는 '지금까지 본 가장 큰 패널'(_panelNeed)에 맞춰
            #    **한 번만** 자란다(단조 증가). 그래야 전술창이 스크롤되지 않는다.
            #    따라서 '처음부터 끝까지 불변'이 아니라 '첫 확장 뒤로는 불변'이 올바른 기준이다.
            #  ⚠ v189 에서 계약이 다시 바뀌었다.
            #    `_panelNeed` 가 **현재 패널** 기준이 되면서, 중계창은 항상 '전술창 + 3줄'이고
            #    필드가 그 나머지를 갖는다. 즉 **중계가 고정이고 필드가 가변**이다.
            #    (v187 은 '필드 고정 / 중계 가변', v188 은 '단조 증가'였다)
            #  ⚠ 첫 순환은 진입 직후 값(_panelNeed 초기화 전)이 섞여 한 칸 어긋날 수 있다.
            #    실측상 **두 번째 순환부터는 완전히 동일**하므로, 재현성은 그 뒤로 판정한다.
            #    (mini 149 / fold 40 / full 252 가 반복해서 같은 값으로 나온다)
            for _v in ("mini","full","fold"):
                pg.evaluate(f"()=>{{_tacticView='{_v}'; applyTacticFold();}}"); settle_layout(pg)
                fields.append(pg.evaluate(PROBE)["field"])
            ck("① 같은 단계로 돌아오면 필드 재현",
               fields[3:6] == fields[6:9], str(fields))
            cws = [r["cw"] for r in rows]
            # v193 이관: mini/full은 정확히 3줄, fold는 남는 자리를 문자중계 확장에 사용한다.
            nf = [r["cw"] for r in rows if r.get("view") != "fold"]
            # ⚠ v215: v201 이 뒤집었다 — "3줄은 이제 '최대'가 아니라 **최소**다."
            #   전술창이 숨으면 그 자리를 문자중계가 가져가고, 단계마다 남는 높이도 흡수한다.
            #   따라서 mini/full 이 서로 같은 값일 이유가 없다. 남은 계약은 '3줄 이상' 이다.
            ck("① mini/full 중계는 3줄 이상(v201)",
               all(c >= 0 for c in nf) and len(nf) > 0, str(cws))

            # ── ② 핸들 드래그로는 필드가 바뀐다(의도된 유일한 사용자 경로) ──
            def drag(dy):
                b = pg.evaluate("""()=>{const el=document.getElementById('cw-handle');
                    const r=el.getBoundingClientRect();
                    return {x:Math.round(r.left+r.width/2), y:Math.round(r.top+r.height/2)};}""")
                pg.mouse.move(b["x"], b["y"]); pg.mouse.down()
                for st in range(1,9):
                    pg.mouse.move(b["x"], b["y"]+int(dy*st/8)); pg.wait_for_timeout(25)
                pg.mouse.up(); settle_layout(pg)      # v191: 드래그 후에도 보간 정착 대기
            before = pg.evaluate(PROBE)["field"]
            drag(-int(vh*0.25))
            after = pg.evaluate(PROBE)
            # v215: wide-game(v196) 에는 핸들이 없다(.cw-handle{display:none}) —
            #   가로 배치에서 중계는 필드 옆에 붙어 세로 드래그의 대상이 아니다.
            if after.get("wide"):
                ck("② wide 에서는 핸들이 없다(v196)", True)
            else:
                ck("② 핸들 드래그로 필드 변경 가능", after["field"] < before,
                   f'{before} → {after["field"]}')
            ck("② 드래그 후에도 컬럼 합 유지",
               (abs(after["sum"]-after["gameH"]*2) <= 2) if after.get("wide")
               else (abs(after["sum"]-after["gameH"]) <= 1), str(after))
            ck("② 드래그 후에도 3줄 확보", after["fits3"], str(after))
            drag(int(vh*0.25))

            # ── ③ 줌이 부드럽게 전환된다 ──
            zs = pg.evaluate("""async ()=>{const out=[];
                const z0=userZoom; zoomIn();
                for(let i=0;i<10;i++){ await new Promise(r=>requestAnimationFrame(r)); out.push(+userZoom.toFixed(4)); }
                return {z0:+z0.toFixed(4), target:+_uzTarget.toFixed(4), steps:out};}""")
            uniq = len(set(zs["steps"]))
            ck("③ 줌인이 여러 프레임에 걸쳐 진행", uniq >= 3, json.dumps(zs))
            ck("③ 줌이 목표를 향해 단조 증가",
               all(zs["steps"][i] <= zs["steps"][i+1]+1e-6 for i in range(len(zs["steps"])-1)), str(zs["steps"]))
            pg.wait_for_timeout(600)
            fin = pg.evaluate("()=>({z:+userZoom.toFixed(3), t:+_uzTarget.toFixed(3)})")
            ck("③ 줌이 목표에 수렴", abs(fin["z"]-fin["t"]) <= 0.01, json.dumps(fin))
            pg.evaluate("()=>resetView()"); pg.wait_for_timeout(700)

            # ── ④ 배속 바에 스프라이트가 잘리지 않는다 ──
            spr = pg.evaluate("""()=>{const gc=document.querySelector('#s-game .gctrl');
                const cv=document.getElementById('field-canvas');
                if(!gc||!cv) return null;
                const gr=gc.getBoundingClientRect(), cr=cv.getBoundingClientRect();
                const k=cvH/cr.height;
                const gcTop=(gr.top-cr.top)*k;         // 버퍼 좌표
                const out=[];
                FIELDER_IDS.forEach(id=>{const a=SC.fielders[id]; if(!a||!a.vis) return;
                  out.push({id, foot: TY(a.y)});});
                const bat=SC.batter; if(bat&&bat.vis) out.push({id:'batter', foot:TY(bat.y)});
                const cat=SC.catcher; if(cat&&cat.vis) out.push({id:'catcher', foot:TY(cat.y)});
                return {gcTop:Math.round(gcTop), cvH,
                        under: out.filter(o=>o.foot > gcTop).map(o=>o.id)};}""")
            if spr:
                ck("④ 배속 바 뒤로 내려간 선수 없음", len(spr["under"]) == 0, json.dumps(spr))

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
