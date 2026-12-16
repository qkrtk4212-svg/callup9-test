# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v183.py — 경기 화면 레이아웃 안정화 · 덱 효과 패널 간격/방향

■ 이번에 잡은 것
  1) 전술창 자리 예약을 .cw → .cw-wrap 으로 이관.
     .cw 에 패딩을 주면 고정 높이 컬럼 안에서 **바깥 크기가 커져** 경기장을 밀어냈다.
  2) 내가 넣은 상한 CSS 가 특이도로 접기 규칙을 이겨 **접기가 무력화**됐다
     (실측: fold 242px > mini 149px). :not(.folded) 로 분리하고 접힘을 재명시.
  3) 필드가 화면의 ~72% 를 쓰므로 풀 단계 패널(약 400px)이 중계를 통째로 덮었다.
     → 패널 본문에 **동적 상한**을 걸어 자기 몫 안에서 스크롤하게 했다.
  4) 핸들 드래그 경계를 window.innerHeight → #s-game 실제 높이 기준으로.

■ 실제 경기에 진입해 검사한다(합성 화면으로는 재현되지 않는 문제였다).
"""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _game_harness import serve, enter_game, wait_panel

VIEWS = [("m360",360,780), ("mobile",430,932), ("tablet",768,1024), ("pc",1920,1080)]
PORT = 9031

PROBE = """()=>{const p=document.getElementById('tactic-panel');
  const fw=document.querySelector('#s-game .field-w'), sg=document.getElementById('s-game');
  const cw=document.querySelector('#s-game .cw'), w=document.getElementById('cw-wrap');
  if(!p||!fw||!sg||!cw||!w) return null;
  const sr=sg.getBoundingClientRect(), fr=fw.getBoundingClientRect();
  const pr=p.getBoundingClientRect(), cr=cw.getBoundingClientRect();
  const lines=[...cw.children]; const last=lines[lines.length-1];
  const lr=last?last.getBoundingClientRect():null;
  return {view:_tacticView,
          panelH:Math.round(pr.height), fieldH:Math.round(fr.height),
          gameH:Math.round(sr.height), cwH:Math.round(cr.height),
          wrapPad:Math.round(parseFloat(w.style.paddingBottom)||0),
          cwPad:cw.style.paddingBottom||'',
          fieldOff: fr.top < sr.top-1,
          overflowBelow: Math.round(pr.bottom - sr.bottom),
          belowGap: Math.round(sr.bottom - Math.max(pr.bottom, cr.bottom)),
          /*  v185/v186: .cw 가 명시 높이 + overflow-y:auto 로 바뀌었다.
              넘친 줄은 **패널 위로 보이는 게 아니라 .cw 에서 잘린다.**
              따라서 '패널 top 을 넘는가'가 아니라 '중계 상자 안에 보이는가'로 봐야 한다.
              (실측: 마지막 줄 바닥이 패널보다 5px 위인데도 옛 식은 가림으로 판정) */
          lastHidden: lr ? (lr.bottom > cr.bottom + 2) : None_,
          lines: lines.length,
          sgScroll: sg.scrollHeight - sg.clientHeight};}""".replace("None_","null")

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

        # ── 경기 화면: 4해상도 × (접기 → 이닝스킵 → 펴기) + 드래그 극단값 ──
        for vname, vw, vh in VIEWS:
            ctx = br.new_context(viewport={"width":vw,"height":vh},
                                 device_scale_factor=2 if vw<1000 else 1)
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
                ck(label+" 패널이 화면 아래로 안 넘침", r["overflowBelow"] <= 1, f'{r["overflowBelow"]}px')
                ck(label+" 경기장이 밀려나지 않음", not r["fieldOff"], str(r["fieldH"]))
                ck(label+" 하단 공백 없음", r["belowGap"] <= 2, f'{r["belowGap"]}px')
                ck(label+" 중계 영역 유지(≥30px)", r["cwH"] >= 30, f'{r["cwH"]}px')
                ck(label+" 화면 자체는 스크롤 안 됨", r["sgScroll"] <= 1, f'{r["sgScroll"]}px')
                if r["lines"]:
                    ck(label+" 마지막 중계줄 가림 없음", r["lastHidden"] is False, str(r["lastHidden"]))

            check("① 초기", pg.evaluate(PROBE))
            # 접기
            pg.evaluate("()=>{_tacticView='fold'; applyTacticFold();}"); pg.wait_for_timeout(700)
            rf = pg.evaluate(PROBE)
            ck("② 접기 반영", rf and rf["view"]=='fold', str(rf and rf["view"]))
            ck("② 접으면 패널이 작아짐(헤더만)", rf and rf["panelH"] <= 70, f'{rf and rf["panelH"]}px')
            check("② 접기", rf)
            # 이닝 스킵
            pg.evaluate("""()=>{const b=[...document.querySelectorAll('#s-game button')]
                .find(x=>x.textContent.indexOf('이닝')>=0); if(b) b.click();}""")
            pg.wait_for_timeout(3500); wait_panel(pg, 15000)
            check("③ 이닝스킵 후", pg.evaluate(PROBE))
            # 다시 펴기 — 사용자가 보고한 경로
            pg.evaluate("()=>{_tacticView='full'; applyTacticFold();}"); pg.wait_for_timeout(900)
            rp = pg.evaluate(PROBE)
            ck("④ 펴기 반영", rp and rp["view"]=='full', str(rp and rp["view"]))
            ck("④ 예약은 .cw 가 아니라 .cw-wrap", rp and rp["cwPad"]=='' and rp["wrapPad"]>0, str(rp))
            check("④ 접기→이닝스킵→펴기", rp)

            # 핸들 드래그 극단값
            hb = pg.evaluate("""()=>{const el=document.getElementById('cw-handle');
                const r=el.getBoundingClientRect();
                return {x:Math.round(r.left+r.width/2), y:Math.round(r.top+r.height/2)};}""")
            for label, dy in (("⑤ 중계 최대", -vh), ("⑥ 필드 최대", vh)):
                pg.mouse.move(hb["x"], hb["y"]); pg.mouse.down()
                for st in range(1,9):
                    pg.mouse.move(hb["x"], hb["y"]+int(dy*st/8)); pg.wait_for_timeout(25)
                pg.mouse.up(); pg.wait_for_timeout(800)
                check(label, pg.evaluate(PROBE))
                hb = pg.evaluate("""()=>{const el=document.getElementById('cw-handle');
                    const r=el.getBoundingClientRect();
                    return {x:Math.round(r.left+r.width/2), y:Math.round(r.top+r.height/2)};}""")

            ck("JS 오류 0", len(errs)==0, str(errs[:2]))
            ctx.close()

        # ── 덱 효과 패널: 간격 · 칩 등장 방향 ──
        DECK = """()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};
          const seen={}; ALL_CARDS.filter(c=>c.type!=='userchar').forEach(c=>{
            seen[c.type]=(seen[c.type]||0)+1; if(seen[c.type]<=25) G.collection.push({cardId:c.id,count:1});});
          const P=ALL_CARDS.filter(c=>c.type==='pitcher'), B=ALL_CARDS.filter(c=>c.type==='batter');
          const byTeam={}; B.forEach(c=>{(byTeam[c.team]=byTeam[c.team]||[]).push(c);});
          const T=Object.keys(byTeam).filter(t=>byTeam[t].length>=3);
          const d=getActiveDeck(); d.pitcher=P[0].id; d.bullpen=[];
          d.batters=[byTeam[T[0]][0].id,byTeam[T[0]][1].id,byTeam[T[0]][2].id,byTeam[T[1]][0].id];
          G.player.stadium='school';
          G.player.settings=G.player.settings||{}; G.player.settings.deckFxAll=false;
          goScreen('deck');}"""
        for vname, vw, vh in [("mobile",430,932), ("pc",1920,1080)]:
            ctx = br.new_context(viewport={"width":vw,"height":vh},
                                 device_scale_factor=2 if vw<1000 else 1)
            pg = ctx.new_page(); errs=[]
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(2300)
            pg.evaluate(DECK); pg.wait_for_timeout(1500)
            def ck2(n,c,d=""): (notes if c else fails).append(f"[deck/{vname}] {n}"+(f" — {d}" if d and not c else ""))

            pg.evaluate("()=>toggleFxAll()"); pg.wait_for_timeout(800)
            gap = pg.evaluate("""()=>{const p=document.getElementById('team-set-panel');
                const top=p.querySelector('.fx-top'), line=p.querySelector('.fx-line'),
                      wrap=p.querySelector('.fx-wrap');
                const tr=top.getBoundingClientRect(), lr=line.getBoundingClientRect(),
                      wr=wrap.getBoundingClientRect();
                return {topToLine:Math.round(lr.top-tr.bottom),
                        lineToWrap:Math.round(wr.top-lr.bottom)};}""")
            ck2("⑦ 수치줄↔칩줄 = 칩줄↔전체목록 간격",
                abs(gap["topToLine"]-gap["lineToWrap"]) <= 2, str(gap))

            pg.evaluate("()=>toggleFxAll()"); pg.wait_for_timeout(130)
            dirn = pg.evaluate("""()=>{const c=document.querySelector('#s-deck .fx-chips');
                const a=getComputedStyle(c).animationName;
                let kf=[];
                [...document.styleSheets].forEach(s=>{ try{
                  [...s.cssRules].forEach(r=>{ if(r.type===7 && r.name===a)
                    kf=[...r.cssRules].map(k=>k.keyText+'|'+(k.style.transform||'')); });
                }catch(e){} });
                return {anim:a, kf};}""")
            start = next((k for k in dirn["kf"] if k.startswith('0%')), '')
            ck2("⑧ 칩이 아래에서 위로 등장",
                dirn["anim"]=='v183ChipsUp' and 'translateY(10px)' in start, str(dirn))
            ck2("JS 오류 0", len(errs)==0, str(errs[:2]))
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
