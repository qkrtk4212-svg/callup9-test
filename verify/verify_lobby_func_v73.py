# -*- coding: utf-8 -*-
"""v73 로비 기능 통합 검증 — 미션 카운트/보상/내비/타 화면 무영향"""
import pathlib, sys
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
URL=(ROOT/"callup-nine-merged.html").as_uri()
CHROME=(__import__("os").environ.get("CHROME_BIN") or __import__("shutil").which("chromium") or __import__("shutil").which("google-chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")

def main():
    fails=[]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=CHROME,args=["--no-sandbox"])
        pg=b.new_page(viewport={"width":412,"height":915},device_scale_factor=2)
        errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(URL); pg.wait_for_timeout(1200)

        # 1) 자연 진입 경로 (타이틀 → 게임 시작)
        pg.evaluate("()=>{ G._openingStarted=true; startGame(); }")
        pg.wait_for_timeout(900)
        cur=pg.evaluate("()=>[...document.querySelectorAll('.scr')].filter(e=>e.classList.contains('on')).map(e=>e.id)")
        print('1) 자연 진입 →', cur)
        if cur!=['s-lobby']: fails.append('자연진입')

        # 2) 초기 미션 상태 (출석만 달성)
        st=pg.evaluate("()=>({done:document.getElementById('lb-dm-done').textContent, att:G.daily.att, b:G.daily.battles, t:G.daily.trains})")
        print('2) 초기 미션', st)
        if st['done']!='1' or not st['att']: fails.append('출석체크')

        # 3) 대전 카운트 훅 (실제 startBattle 대신 카운터만 확인 후 렌더)
        pg.evaluate("()=>{ G.daily.battles=1; LB.render(); }")
        d3=pg.evaluate("""()=>({done:document.getElementById('lb-dm-done').textContent,
            n2:document.querySelector('.lb-node[data-i=\\"1\\"]').classList.contains('on'),
            seg2:document.getElementById('lb-seg2').classList.contains('on'),
            now:document.getElementById('lb-now-t').textContent})""")
        print('3) 대전 1회 반영', d3)
        if d3['done']!='2' or not d3['n2'] or not d3['seg2'] or d3['now']!='카드 강화': fails.append('대전카운트')

        # 4) 강화 + 대전3회 → 4/4, 보상 수령
        pg.evaluate("()=>{ G.daily.trains=1; G.daily.battles=3; LB.render(); }")
        d4=pg.evaluate("""()=>({done:document.getElementById('lb-dm-done').textContent,
            btn:document.getElementById('lb-rw-b').textContent,
            dot:!document.getElementById('lb-nav-dot').hidden})""")
        print('4) 4/4 달성', d4)
        if d4['done']!='4' or d4['btn']!='보상 수령' or not d4['dot']: fails.append('4/4달성')

        before=pg.evaluate("()=>({p:G.player.points,t:G.player.tickets})")
        pg.evaluate("()=>lobbyClaimDaily()"); pg.wait_for_timeout(400)
        after=pg.evaluate("()=>({p:G.player.points,t:G.player.tickets,claimed:G.daily.claimed,btn:document.getElementById('lb-rw-b').textContent})")
        print('5) 보상 수령', before, '→', after)
        if after['p']-before['p']!=500 or not after['claimed'] or after['btn']!='수령 완료': fails.append('보상수령')

        # 6) 하단 탭 / 그리드 내비게이션
        nav_ok=True
        for fn,expect in [("goScreen('gacha')",'s-gacha'),("goScreen('deck')",'s-deck'),
                          ("goScreen('col')",'s-col'),("goScreen('shop')",'s-shop'),("goScreen('lobby')",'s-lobby')]:
            pg.evaluate(f"()=>{fn}"); pg.wait_for_timeout(320)
            on=pg.evaluate("()=>[...document.querySelectorAll('.scr')].filter(e=>e.classList.contains('on')).map(e=>e.id)")
            if on!=[expect]: nav_ok=False; print('   내비 실패', fn, on)
        print('6) 내비게이션', 'OK' if nav_ok else 'NG')
        if not nav_ok: fails.append('내비')

        # 7) 타 화면 CSS 무영향 (로비 클래스가 타 화면에 새지 않는지)
        bleed=pg.evaluate("""()=>{
          const out=[];
          ['s-gacha','s-deck','s-col','s-shop','s-result'].forEach(id=>{
            const s=document.getElementById(id);
            s.classList.add('on');
            const st=getComputedStyle(s);
            if(st.display!=='flex') out.push(id+':display='+st.display);
            if(s.querySelectorAll('.lb-nav,.lb-top:not(.us-top),.lb-ms').length) out.push(id+':로비요소혼입');   // v223: 메뉴 상단의 유저 스테이터스(.lb-top.us-top)는 지시로 넣은 것
            s.classList.remove('on');
          });
          document.getElementById('s-lobby').classList.add('on');
          return out;
        }""")
        print('7) 타 화면 영향', bleed if bleed else '없음')
        if bleed: fails.append('CSS누수')

        # 8) 미션 포커스 / 기록실 토스트
        pg.evaluate("()=>lobbyFocusMission()"); pg.wait_for_timeout(200)
        flash=pg.evaluate("()=>document.getElementById('lb-ms').classList.contains('flash')")
        pg.evaluate("()=>lobbyRecords()"); pg.wait_for_timeout(300)
        print('8) 미션 포커스', flash, '/ 기록실 토스트 호출 OK')
        if not flash: fails.append('미션포커스')

        print('\nJS 오류:', errs if errs else '없음')
        if errs: fails.append('JS오류')
        pg.close(); b.close()
    print('결과:', '전체 통과' if not fails else f'실패 {fails}')
    return 0 if not fails else 1

if __name__=="__main__": sys.exit(main())
