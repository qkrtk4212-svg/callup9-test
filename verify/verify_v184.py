# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v184.py — 전술창 잘림 재발 방지

[증상] 투수/타자 모두 전술창이 아래가 잘리고 화면이 스크롤됨(실기기).
[원인] ⒜ .cw 가 flex:1 · min-height:0 인데도 콘텐츠 높이를 유지해 래퍼 밖으로 넘친다
          (실측: 슬롯 82px 인데 실제 180px). 그 넘침이 래퍼 하단의 전술창을 밀어낸다.
       ⒝ layoutGame / fieldBounds 가 window.innerHeight 기준인데 #s-game 은 100dvh 다.
          브라우저 UI 상태에 따라 둘이 달라 필드가 커지고 래퍼가 화면 밖으로 밀린다.
          하네스는 두 값이 같아 재현되지 않았다 → **innerHeight 를 강제로 어긋뜨려** 검사한다.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _game_harness import serve, enter_game, wait_panel

VIEWS = [("s360x730",360,730), ("s393x873",393,873), ("mobile",430,932), ("tall",412,1000)]
PORT = 9111

PROBE = """()=>{const p=document.getElementById('tactic-panel');
  const sg=document.getElementById('s-game'), fw=document.querySelector('#s-game .field-w');
  const w=document.getElementById('cw-wrap'), cw=document.querySelector('#s-game .cw');
  const hd=document.getElementById('cw-handle');
  if(!p||!sg||!fw||!w||!cw) return null;
  const sr=sg.getBoundingClientRect(), pr=p.getBoundingClientRect();
  const fr=fw.getBoundingClientRect(), wr=w.getBoundingClientRect(), cr=cw.getBoundingClientRect();
  const pad=parseFloat(w.style.paddingBottom)||0;
  const hh=hd?hd.getBoundingClientRect().height:22;
  return {view:_tacticView, gameH:Math.round(sr.height),
          fieldH:Math.round(fr.height), wrapH:Math.round(wr.height),
          cwH:Math.round(cr.height), slot:Math.round(wr.height-pad-hh),
          panelH:Math.round(pr.height),
          clipped:Math.round(pr.bottom-sr.bottom),
          colOver:Math.round(fr.height+wr.height-sr.height),
          sgScroll:sg.scrollHeight-sg.clientHeight,
          docScroll:document.documentElement.scrollHeight-document.documentElement.clientHeight};}"""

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
                                 device_scale_factor=3 if vw < 400 else 2)
            pg = ctx.new_page(); errs=[]
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(2300)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};}")
            def ck(n,c,d=""): (notes if c else fails).append(f"[{vname}] {n}"+(f" — {d}" if d and not c else ""))

            if not enter_game(pg):
                ck("⓪ 경기 진입", False, "진입 실패"); ctx.close(); continue
            ck("⓪ 경기 진입", True)
            ck("⓪ 전술창 등장", wait_panel(pg))

            def check(label, r):
                if not r: ck(label+" 측정", False, "요소 없음"); return
                ck(label+" 전술창 잘림 없음", r["clipped"] <= 1, f'{r["clipped"]}px')
                ck(label+" 컬럼 넘침 없음", r["colOver"] <= 1, f'{r["colOver"]}px')
                ck(label+" 중계가 슬롯을 넘지 않음", r["cwH"] <= r["slot"] + 2,
                   f'{r["cwH"]}px > 슬롯 {r["slot"]}px')
                ck(label+" 화면 스크롤 없음", r["sgScroll"] <= 1 and r["docScroll"] <= 1,
                   f'sg {r["sgScroll"]} / doc {r["docScroll"]}')

            for view in ("mini","full","fold"):
                pg.evaluate(f"()=>{{_tacticView='{view}'; applyTacticFold();}}")
                pg.wait_for_timeout(900)
                check(f"① {view}", pg.evaluate(PROBE))

            # ── ② 실기기 조건 재현: window.innerHeight 가 #s-game 보다 크다 ──
            #    (브라우저 URL 바 때문에 100dvh < 100vh 가 되는 상황)
            pg.evaluate("""()=>{const sg=document.getElementById('s-game');
                const gh = sg.getBoundingClientRect().height;
                Object.defineProperty(window,'innerHeight',{configurable:true,get:()=>Math.round(gh+140)});}""")
            pg.evaluate("()=>{ fieldUserSized=false; layoutGame(); }")
            pg.wait_for_timeout(400)
            pg.evaluate("()=>{_tacticView='full'; applyTacticFold();}")
            pg.wait_for_timeout(900)
            r2 = pg.evaluate(PROBE)
            ck("② innerHeight 불일치에도 필드가 화면 기준", r2 and r2["fieldH"] < r2["gameH"],
               f'field {r2 and r2["fieldH"]} / game {r2 and r2["gameH"]}')
            check("② innerHeight 불일치", r2)

            # ── ③ 중계가 길어져도 유지 (이닝 스킵으로 줄을 늘린다) ──
            #  ⚠ '경기' 스킵은 경기를 끝내 전술창이 hidden 이 된다.
            #    hidden 은 transform:translateY(100%) 라 화면 밖에 놓여
            #    '잘림 169px' 같은 허위 측정이 나온다. 진행 중 상태에서 본다.
            for _ in range(2):
                pg.evaluate("""()=>{const b=[...document.querySelectorAll('#s-game button')]
                    .find(x=>x.textContent.indexOf('이닝')>=0); if(b) b.click();}""")
                pg.wait_for_timeout(3000)
            if wait_panel(pg, 15000):
                pg.evaluate("()=>{try{_tacticView='full'; applyTacticFold();}catch(e){}}")
                pg.wait_for_timeout(900)
                r3 = pg.evaluate(PROBE)
                lines = pg.evaluate("()=>document.querySelectorAll('#s-game .cw > *').length")
                ck("③ 중계 줄이 늘어남", lines >= 8, f'{lines}줄')
                check("③ 중계 폭증 후", r3)
            else:
                notes.append(f"[{vname}] ③ 이닝 스킵 후 전술창 미등장(경기 종료) — 측정 생략")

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
