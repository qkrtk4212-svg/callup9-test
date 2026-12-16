# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v181.py — 키 기반 목록 갱신(FLIP) · 세트 행 추가/제거 연출 · 리더보드 속도

핵심은 **바뀐 것만 움직이는가** 다.
innerHTML 을 갈아치우면 변화 없는 항목까지 새로 등장한다(v180 까지의 문제).
"""
import os, sys, threading, http.server, socketserver, functools, time

# ⚠ v214: 단일 스레드 TCPServer 는 크롬이 여는 **병렬 연결**을 거절한다. 그 페이지는
#   일부 스크립트가 빠진 채 로드되고(실측: api.js 누락 → `Api is not defined`),
#   검증기는 그것을 제품 결함으로 오인한다. v201 이 _game_harness 에 넣은 것과 같은 조치다.
class _ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8921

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

SETUP = """()=>{
  const seen={}; ALL_CARDS.filter(c=>c.type!=='userchar').forEach(c=>{
    seen[c.type]=(seen[c.type]||0)+1; if(seen[c.type]<=25) G.collection.push({cardId:c.id,count:1});});
  const P=ALL_CARDS.filter(c=>c.type==='pitcher'), B=ALL_CARDS.filter(c=>c.type==='batter');
  const byTeam={}; B.forEach(c=>{(byTeam[c.team]=byTeam[c.team]||[]).push(c);});
  window.__T=Object.keys(byTeam).filter(t=>byTeam[t].length>=3); window.__BT=byTeam;
  const d=getActiveDeck();
  d.pitcher=(P.find(c=>c.team && c.team!==__T[0] && c.team!==__T[1])||P[0]).id;
  d.bullpen=[];
  d.batters=[__BT[__T[0]][0].id, __BT[__T[0]][1].id, __BT[__T[1]][0].id, null];
  G.player.adCards=[__T[1]]; G.player.adActive=__T[1];
  G.player.stadium='school';
  G.player.settings=G.player.settings||{}; G.player.settings.deckFxAll=true;}"""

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
        for vname, vw, vh, dsr in [("mobile",430,932,2), ("pc",1920,1080,1)]:
            ctx = br.new_context(viewport={"width":vw,"height":vh}, device_scale_factor=dsr)
            pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(2400)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};}")
            pg.evaluate(SETUP)
            pg.evaluate("()=>goScreen('deck')"); pg.wait_for_timeout(1600)
            def ck(n, c, d=""): (notes if c else fails).append(f"[{vname}] {n}" + (f" — {d}" if d and not c else ""))

            # ⓪ 키가 심어져 있는가
            base = pg.evaluate("""()=>{const p=document.getElementById('team-set-panel');
                return {chips:[...p.querySelectorAll('.fx-chips > *')].map(e=>e.dataset.klKey),
                        groups:[...p.querySelectorAll('.fx-groups > *')].map(e=>e.dataset.klKey),
                        sets:[...p.querySelectorAll('.fx-sets > *')].map(e=>e.dataset.klKey)};}""")
            ck("⓪ 칩에 키 부여", all(base["chips"]) and 'park' in base["chips"] and 'ad' in base["chips"], str(base["chips"]))
            ck("⓪ 수치줄 그룹에 키 부여", all(base["groups"]), str(base["groups"]))
            ck("⓪ 세트 행에 키 부여", all(base["sets"]), str(base["sets"]))

            # ① 추가 — 새 항목만 등장, 나머지는 재등장하지 않는다
            pg.evaluate("()=>{const d=getActiveDeck(); d.batters[3]=__BT[__T[2]][0].id; updateDeckSlots();}")
            pg.wait_for_timeout(70)
            add = pg.evaluate("""()=>{const p=document.getElementById('team-set-panel');
                const ch=[...p.querySelectorAll('.fx-chips > *')];
                return {total:ch.length,
                        entering:ch.filter(e=>e.classList.contains('kl-in')).map(e=>e.dataset.klKey),
                        setIn:[...p.querySelectorAll('.fx-sets > .kl-row-in')].map(e=>e.dataset.klKey),
                        setTotal:p.querySelectorAll('.fx-sets > *').length};}""")
            ck("① 새 칩 1개만 등장", len(add["entering"])==1, str(add["entering"]))
            ck("① 기존 칩은 재등장 안 함", len(add["entering"]) < add["total"], f'{len(add["entering"])}/{add["total"]}')
            ck("① 새 세트 행 1개만 등장", len(add["setIn"])==1 and add["setTotal"]>=2, str(add))
            pg.wait_for_timeout(800)

            # ② 제거 — 해당 항목만 퇴장, 새로 등장하는 것 없음
            pg.evaluate("()=>{const d=getActiveDeck(); d.batters[3]=null; updateDeckSlots();}")
            pg.wait_for_timeout(70)
            rm = pg.evaluate("""()=>{const p=document.getElementById('team-set-panel');
                return {chipOut:[...p.querySelectorAll('.fx-chips > .kl-out')].map(e=>e.dataset.klKey),
                        setOut:[...p.querySelectorAll('.fx-sets > .kl-row-out')].map(e=>e.dataset.klKey),
                        chipIn:p.querySelectorAll('.fx-chips > .kl-in').length,
                        outAnim:(()=>{const e=p.querySelector('.fx-chips > .kl-out');
                          return e?getComputedStyle(e).animationName:'';})(),
                        rowAnim:(()=>{const e=p.querySelector('.fx-sets > .kl-row-out');
                          return e?getComputedStyle(e).animationName:'';})()};}""")
            ck("② 사라진 칩만 퇴장", len(rm["chipOut"])==1, str(rm["chipOut"]))
            ck("② 퇴장 연출 적용", rm["outAnim"]=='v181ItemOut', rm["outAnim"])
            ck("② 세트 행도 퇴장 연출", len(rm["setOut"])==1 and rm["rowAnim"]=='v181RowOut', str(rm))
            ck("② 제거 시 재등장 없음", rm["chipIn"]==0, str(rm["chipIn"]))
            pg.wait_for_timeout(900)
            fin = pg.evaluate("""()=>{const p=document.getElementById('team-set-panel');
                return {ghosts:p.querySelectorAll('[data-kl-out]').length,
                        chips:[...p.querySelectorAll('.fx-chips > *')].map(e=>e.dataset.klKey),
                        sets:p.querySelectorAll('.fx-sets > *').length};}""")
            ck("② 퇴장 후 잔여 요소 없음", fin["ghosts"]==0, str(fin["ghosts"]))
            ck("② 최종 목록 정합", len(fin["chips"])==3 and fin["sets"]==1, str(fin))

            # ③ 이동(FLIP) — 앞 항목이 빠지면 뒤 항목이 옆으로 밀린다
            pg.evaluate("()=>{const d=getActiveDeck(); d.batters[3]=__BT[__T[2]][0].id; updateDeckSlots();}")
            pg.wait_for_timeout(800)
            pos0 = pg.evaluate("""()=>{const o={};
                document.querySelectorAll('#team-set-panel .fx-chips > *').forEach(e=>{
                  o[e.dataset.klKey]=Math.round(e.getBoundingClientRect().left);});
                return o;}""")
            pg.evaluate("()=>{const d=getActiveDeck(); d.batters[3]=null; updateDeckSlots();}")
            pg.wait_for_timeout(60)
            flip = pg.evaluate("""()=>{const o={};
                document.querySelectorAll('#team-set-panel .fx-chips > *').forEach(e=>{
                  if(e.dataset.klOut==='1') return;
                  const an=e.getAnimations?e.getAnimations():[];
                  o[e.dataset.klKey]={tr:e.style.transform||'', anims:an.length,
                                      tf:an.filter(a=>a.transitionProperty==='transform').length};});
                return o;}""")
            moved = [k for k,v in flip.items() if v["tr"] and v["tr"] != 'none']
            #  v227 [감사] 예전 조건은 `len(moved)>0 or all(anims>=0 …)` 였다 — getAnimations().length 는 음수가 될 수 없고
            #    all([]) 도 참이라 FLIP 을 통째로 지워도 깨지지 않았다(늘 참). 또 syncKeyedList 의 rAF(03-ui.js:4025-4027)가
            #    60ms 시점에는 이미 인라인 transform 을 비우므로 moved 는 보통 비어 있다 → FLIP 은 사실상 검사된 적이 없다.
            #    실제 조건: 퇴장 칩이 목록 끝으로 밀리면서(03-ui.js:4009-4010) 뒤의 유지 칩이 옆으로 이동하고, 그 칩들은
            #    `transition: transform .28s` 를 돈다 → 60ms 표본은 그 안에 든다. 그래서 '유지 칩 중 하나 이상이
            #    transform 전이를 돌고 있다(또는 아직 Invert 인라인 transform 이 남아 있다)' 를 요구한다.
            #    transform 전이만 센다 — 칩에 다른 연출(.just 팝 등)이 걸려도 FLIP 없이 통과하지 않도록.
            #    유지 칩이 0개면 표본 0 → 실패.
            #  ⚠ [확률적 QA 규칙] 60ms 창에 기대는 타이밍 민감 검사다. **A/B 음성 대조 없이 믿지 말 것** —
            #    FLIP 블록(03-ui.js:4017-4032)을 끈 상태(예: 이 컨텍스트만 reduced_motion='reduce' 로 열면 syncKeyedList 가
            #    FLIP 전에 return 한다 — 단 ①② 의 등장/퇴장 연출도 함께 꺼진다)에서 반복 실행해 이 검사가 **매번** 깨지는지,
            #    정상 상태에서 반복 실행해 **매번** 통과하는지 확인한 뒤에 신뢰한다. 이 파일엔 _negctrl 장치가 없어 모드는 두지 않았다.
            if not flip:
                fails.append(f"[{vname}] ③ 유지 칩이 없어 FLIP 판정 불가(표본 0)")
            else:
                ck("③ 유지 항목이 FLIP 으로 이동", len(moved)>0 or any(v["tf"]>0 for v in flip.values()), str(flip))
            pg.wait_for_timeout(800)
            pos1 = pg.evaluate("""()=>{const o={};
                document.querySelectorAll('#team-set-panel .fx-chips > *').forEach(e=>{
                  o[e.dataset.klKey]=Math.round(e.getBoundingClientRect().left);});
                return o;}""")
            ck("③ 이동 후 transform 정리",
               pg.evaluate("""()=>[...document.querySelectorAll('#team-set-panel .fx-chips > *')]
                   .every(e=>!e.style.transform)"""))

            # ④ 수치줄 그룹도 같은 규칙
            pg.evaluate("()=>{const d=getActiveDeck(); d.batters[3]=__BT[__T[0]][2].id; updateDeckSlots();}")
            pg.wait_for_timeout(70)
            gr = pg.evaluate("""()=>{const p=document.getElementById('team-set-panel');
                const gs=[...p.querySelectorAll('.fx-groups > *')];
                return {n:gs.length, keys:gs.map(e=>e.dataset.klKey),
                        entering:gs.filter(e=>e.classList.contains('kl-in')).map(e=>e.dataset.klKey),
                        anim:(()=>{const e=p.querySelector('.fx-groups > .kl-in');
                          return e?getComputedStyle(e).animationName:'';})()};}""")
            ck("④ 수치줄에 새 그룹만 등장", len(gr["entering"])<=1, str(gr))
            if gr["entering"]:
                #  v183: 등장 방향을 '아래 → 위'로 통일하며 이름이 v183ItemUp 으로 바뀌었다.
                #  어느 쪽이든 '등장 연출이 걸려 있다'를 본다(방향 검증은 verify_v183 ⑧).
                ck("④ 수치줄 등장 연출", gr["anim"] in ('v181ItemIn','v183ItemUp'), gr["anim"])
            pg.wait_for_timeout(800)

            # ⑤ 리더보드 속도
            pg.evaluate("()=>goScreen('leaderboard')"); pg.wait_for_timeout(1200)
            lb = pg.evaluate("""()=>{const b=document.getElementById('lb-body');
                const r=b.querySelector('.lbd-row');
                const cs=r?getComputedStyle(r):null;
                const num=v=>parseFloat(String(v))||0;
                return {dur:num(cs&&cs.animationDuration), delay:num(cs&&cs.animationDelay),
                        enter:b.classList.contains('lbd-enter')};}""")
            ck("⑤ 리더보드 행 연출 유지", lb["enter"])
            ck("⑤ 길이 단축(≤0.28s)", lb["dur"]<=0.281, f'{lb["dur"]}s')
            ck("⑤ 지연 단축(1행 ≤0.06s)", lb["delay"]<=0.061, f'{lb["delay"]}s')

            ck("JS 오류 0", len(errs)==0, str(errs[:2]))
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
