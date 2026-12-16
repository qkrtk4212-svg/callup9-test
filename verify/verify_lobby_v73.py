# -*- coding: utf-8 -*-
"""v73 로비 이식 검증 — 기존 하네스 규약(환경 매트릭스 + 렌더 계측) 준수"""
import pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL  = (ROOT/"callup-nine-merged.html").as_uri()
CHROME = (__import__("os").environ.get("CHROME_BIN") or __import__("shutil").which("chromium") or __import__("shutil").which("google-chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")

VIEWPORTS = [
    ("유저폰",   432, 924), ("표준",   430, 932), ("iPhone",  390, 844),
    ("작은폰",   360, 640), ("짧은폰", 412, 740), ("태블릿",  768, 1024),
    ("PC와이드", 1280, 720), ("PC",     1024, 768),
]

def run():
    fails=[]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        for name,w,h in VIEWPORTS:
            pg=b.new_page(viewport={"width":w,"height":h}, device_scale_factor=2)
            errs=[]; pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(URL); pg.wait_for_timeout(1200)
            pg.evaluate("()=>{ goScreen('lobby'); }")
            pg.wait_for_timeout(900)
            d=pg.evaluate("""()=>{
              const R=s=>{const e=document.querySelector(s);if(!e)return null;const b=e.getBoundingClientRect();
                return {t:Math.round(b.top),b:Math.round(b.bottom),l:Math.round(b.left),r:Math.round(b.right),
                        w:Math.round(b.width),h:Math.round(b.height)};};
              const vis=s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!=='none';};
              const lb=document.getElementById('s-lobby');
              const imgs=[...lb.querySelectorAll('img')];
              const nodes=[...lb.querySelectorAll('.lb-node')].map(n=>{const b=n.getBoundingClientRect();
                return {l:Math.round(b.left),r:Math.round(b.right),t:Math.round(b.top),b:Math.round(b.bottom)};});
              const st=R('#lb-stage'), rt=R('#lb-route');
              return {
                on: lb.classList.contains('on'),
                broken: imgs.filter(i=>!(i.complete&&i.naturalWidth>0)).length,
                imgCount: imgs.length,
                scrollY: Math.max(0, document.documentElement.scrollHeight-window.innerHeight),
                lbScroll: Math.max(0,(document.querySelector('#s-lobby .lb-main').scrollHeight)-(document.querySelector('#s-lobby .lb-main').clientHeight)),
                nav:R('.lb-nav'), ms:R('#lb-ms'), stage:st, route:rt, nodes,
                chips: vis('#lb-chips'), rw: vis('.lb-rw'), dm: vis('#lb-route'),
                pts: document.getElementById('lb-pts').textContent,
                tix: document.getElementById('lb-tix').textContent,
                tier: document.getElementById('lb-tier').textContent,
                done: document.getElementById('lb-dm-done').textContent,
                nowOv: (()=>{const e=document.getElementById('lb-now');return e.scrollHeight-e.clientHeight;})(),
                rwOv: (()=>{const e=document.getElementById('lb-rw');
                  return getComputedStyle(e).display==='none'?0:e.scrollHeight-e.clientHeight;})()
              };
            }""")
            # 판정
            sq = (not d['dm']) or abs(d['stage']['w']-d['stage']['h'])<=2
            inside = (not d['dm']) or all(n['l']>=d['route']['l']-1 and n['r']<=d['route']['r']+1
                                          and n['t']>=d['route']['t']-1 and n['b']<=d['route']['b']+1 for n in d['nodes'])
            ovl=False
            if d['dm']:
                N=d['nodes']
                ovl=any(not (N[i]['r']<=N[j]['l'] or N[j]['r']<=N[i]['l'] or N[i]['b']<=N[j]['t'] or N[j]['b']<=N[i]['t'])
                        for i in range(4) for j in range(i+1,4))
            gap = d['nav']['t']-d['ms']['b']
            ok = (d['on'] and d['broken']==0 and not errs and d['scrollY']<=0 and d['lbScroll']<=1
                  and sq and inside and not ovl and gap>=4 and d['nowOv']<=1 and d['rwOv']<=1)
            if not ok: fails.append(name)
            print(f"{'OK ' if ok else 'NG '}{name:8s}({w}x{h}) 깨짐{d['broken']}/{d['imgCount']} JS{len(errs)} "
                  f"스크롤{d['scrollY']}/{d['lbScroll']} 마름모{str(sq)[0]}({d['stage']['w']}) 노드내부{str(inside)[0]} 겹침{str(ovl)[0]} "
                  f"칩{str(d['chips'])[0]} 보상{str(d['rw'])[0]} 패널-탭{gap} 초과{d['nowOv']}/{d['rwOv']} | P{d['pts']} T{d['tix']} {d['tier']} {d['done']}/4")
            if errs: print('    JS 오류:', errs[:2])
            pg.close()
        b.close()
    print('\n결과:', '전체 통과' if not fails else f'실패 {fails}')
    return 0 if not fails else 1

if __name__ == "__main__":
    sys.exit(run())
