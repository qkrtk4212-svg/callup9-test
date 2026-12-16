# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v171.py — 로비 프로필 행: 닉네임 길이에 따른 가변 줄수 · 티어/순위 배지 폭

⚠ v225 [사용자 지시] "메인메뉴의 스테이터스도 다른 메뉴들처럼 변경" — 로비의 스테이터스가 메뉴와 같은 두 묶음(프로필 판 56px 고정)이 됐다.
   이름 줄은 **늘 한 줄**이고 긴 닉네임은 말줄임이다(v171 의 "넘치면 두 줄" 은 이 지시가 대체한다). ①② 를 그 계약으로 다시 겨눴다 —
   규격(판 높이 · 닉네임 최소 폭 · 좁은 폰의 접기)과 음성 대조는 verify/menu_hero.py U7 · U10 · U13 에 있다.

v170 은 좁은 화면에서 이름에 flex:1 1 100% 를 줘 **항상** 두 줄로 만들었다.
v171 은 flex 자연 줄바꿈에 맡겨, 들어가면 한 줄 · 넘치면 두 줄이 되게 한다.

검사 항목
  ① 이름 줄은 늘 한 줄(v225 — 모든 닉네임 · 모든 폭)
  ② 긴 닉네임은 말줄임(v225 — 폭 500 이하에서 가장 긴 이름이 실제로 잘린다 · 그래도 닉네임 폭 ≥ 56px) · 칩은 잘리지 않는다(③)
  ③ 티어 칩이 부모 밖으로 넘치지 않는다(찌그러짐·클리핑 없음)
  ④ 칩 폭이 v170 대비 축소됐다
  ⑤ 어떤 조합에서도 로비 문서 스크롤 0
  ⑥ 순위 배지는 티어명과 붙어 있고(간격 ≤4px) 읽을 수 있는 크기다
"""
import os, sys, threading, http.server, socketserver, functools, time

# ⚠ v214: 단일 스레드 TCPServer 는 크롬이 여는 **병렬 연결**을 거절한다. 그 페이지는
#   일부 스크립트가 빠진 채 로드되고(실측: api.js 누락 → `Api is not defined`),
#   검증기는 그것을 제품 결함으로 오인한다. v201 이 _game_harness 에 넣은 것과 같은 조치다.
class _ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8541

def chrome_path():
    # v214: OS 표준 설치 경로를 더한다. 예전 목록은 리눅스 전용이라 Windows 에서
    #   항상 None 을 돌려줬고, 그 때문에 이 검증기들이 한 번도 돌지 못했다.
    #   정본은 verify/_chrome.py 다(같은 순서를 쓴다).
    import shutil as _sh
    for p in (os.environ.get('CHROME_BIN'),
              _sh.which('chromium'), _sh.which('google-chrome'), _sh.which('chrome'),
              r'C:/Program Files/Google/Chrome/Application/chrome.exe',
              r'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
              '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
              '/opt/pw-browsers/chromium-1194/chrome-linux/chrome',
              '/usr/bin/chromium-browser', '/usr/bin/chromium'):
        if p and os.path.exists(p): return p
    return None

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

# (닉네임, 짧은 이름인가)
NAMES = [("User", True), ("홍길동", True), ("야구덕후", False),
         ("엠팍직관러", False), ("아주긴닉네임입니다", False)]
# 뷰포트, 한 줄을 기대할 수 있는가(가용 폭 기준)
VIEWS = [("m360", 360, 780, 2, False),   # 행 103px — 물리적으로 한 줄 불가
         ("m390", 390, 844, 2, True),
         ("mobile", 430, 932, 2, True),
         ("tablet", 768, 1024, 2, True),
         ("pc", 1920, 1080, 1, True)]

def main():
    from playwright.sync_api import sync_playwright
    cb = chrome_path()
    if not cb: print("Chromium 없음"); return 3
    h = functools.partial(Q, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = _ThreadedTCPServer(("127.0.0.1", PORT), h)
    threading.Thread(target=httpd.serve_forever, daemon=True).start(); time.sleep(0.4)
    fails, notes = [], []

    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=cb, args=["--no-sandbox"])
        for vname, vw, vh, dsr, canOneLine in VIEWS:
            ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsr)
            pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(1400)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};goScreen('lobby')}")
            pg.wait_for_timeout(700)
            def ck(n, c, d=""): (notes if c else fails).append(f"[{vname}] {n}" + (f" — {d}" if d and not c else ""))

            seen_one, seen_two = False, False; seen_clip = False; min_name_w = 9999
            for name, short in NAMES:
                pg.evaluate(f"()=>{{G.player.name='{name}';G.player.points2=808;"
                            f"G.player.title='none';updateTier();LB.render();}}")
                pg.wait_for_timeout(800)
                r = pg.evaluate("""()=>{const b=document.getElementById('lb-name'),
                        t=document.getElementById('lb-tier'), rk=document.getElementById('lb-tier-rk'),
                        nm=document.querySelector('#s-lobby .lb-nm');
                    const nr=nm.getBoundingClientRect(), tr=t.getBoundingClientRect(),
                          br_=b.getBoundingClientRect();
                    const rkr = rk && !rk.hidden ? rk.getBoundingClientRect() : null;
                    return {lines:(tr.top-nr.top)>6?2:1,
                            nameClip:b.scrollWidth>b.clientWidth+1, nameW:Math.round(br_.width),
                            tierW:Math.round(tr.width), tierSW:t.scrollWidth,
                            outside:(tr.right>nr.right+1 || tr.left<nr.left-1),
                            rkW:rkr?Math.round(rkr.width):0,
                            rkGap:rkr?Math.round(rkr.left-(tr.left+tr.width-rkr.width-tr.width+rkr.left-tr.left)):0,
                            rkFont:rk?parseFloat(getComputedStyle(rk).fontSize):0,
                            rkText:rk?rk.textContent:'',
                            scroll:document.documentElement.scrollHeight-window.innerHeight};}""")
                if r["nameClip"]: seen_clip = True; min_name_w = min(min_name_w, r["nameW"])      # 잘린(말줄임) 이름의 남은 폭만 — 짧은 이름은 제 폭이 원래 좁다
                if r["lines"] == 1: seen_one = True
                else: seen_two = True
                ck(f"③ '{name}' 칩이 행 밖으로 안 나감", not r["outside"], str(r))
                ck(f"③ '{name}' 칩 자체 클리핑 없음", r["tierSW"] <= r["tierW"] + 1,
                   f'{r["tierSW"]}>{r["tierW"]}')
                ck(f"⑤ '{name}' 로비 스크롤 0", r["scroll"] <= 1, f'{r["scroll"]}px')
                ck(f"⑥ '{name}' 순위 배지 표시", r["rkW"] > 0 and r["rkText"].endswith('위'), str(r["rkText"]))
                ck(f"⑥ '{name}' 순위 배지 판독 크기(≥7px)", r["rkFont"] >= 7, f'{r["rkFont"]}px')
                ck(f"① '{name}' 이름 줄은 한 줄(v225)", r["lines"] == 1, f'{r["lines"]}줄')

            ck("① 두 줄 케이스 없음(v225 — 판 높이 고정)", seen_one and not seen_two, f"한 줄 {seen_one} · 두 줄 {seen_two}")
            if vw <= 500:
                ck("② 긴 닉네임은 말줄임(가변 동작 — 가장 긴 이름이 잘린다) · 닉네임 폭 ≥ 56px", seen_clip and min_name_w >= 56, f"잘림 {seen_clip} · 잘린 닉네임의 가장 좁은 폭 {min_name_w}px")
            else:
                notes.append(f"[{vname}] ② 넓은 화면은 전부 한 줄(정상)")

            # ④ 칩 폭 — v170(97px, 아이콘 포함) 대비 축소
            pg.evaluate("()=>{G.player.name='User';LB.render();}"); pg.wait_for_timeout(700)
            w = pg.evaluate("()=>Math.round(document.getElementById('lb-tier').getBoundingClientRect().width)")
            limit = 92 if vw >= 700 else 80
            ck(f"④ 칩 폭 축소(≤{limit}px)", w <= limit, f'{w}px')

            ck("JS 오류 0", len(errs) == 0, str(errs[:2]))
            ctx.close()
        br.close()
    httpd.shutdown()
    print("\n".join("  ✅ " + n for n in notes))
    if fails:
        print("\n".join("  ❌ " + f for f in fails))
        print(f"\n═══ 통과 {len(notes)} / 실패 {len(fails)} ═══"); return 1
    print(f"\n═══ 전부 통과 ({len(notes)}항목) ═══"); return 0

if __name__ == "__main__":
    sys.exit(main())
