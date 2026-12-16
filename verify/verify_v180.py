# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v180.py — 전체 버튼 재배치 · 안내문 삭제 · AD 칸 조건부+전이 · 세트 완성 강조 · 속도"""
import os, sys, threading, http.server, socketserver, functools, time

# ⚠ v214: 단일 스레드 TCPServer 는 크롬이 여는 **병렬 연결**을 거절한다. 그 페이지는
#   일부 스크립트가 빠진 채 로드되고(실측: api.js 누락 → `Api is not defined`),
#   검증기는 그것을 제품 결함으로 오인한다. v201 이 _game_harness 에 넣은 것과 같은 조치다.
class _ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8901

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
  G.player.settings=G.player.settings||{}; G.player.settings.deckFxAll=false;}"""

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
        for vname, vw, vh, dsr in [("m360",360,780,2), ("mobile",430,932,2), ("pc",1920,1080,1)]:
            ctx = br.new_context(viewport={"width":vw,"height":vh}, device_scale_factor=dsr)
            pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(2400)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};}")
            pg.evaluate(SETUP)
            pg.evaluate("()=>goScreen('deck')"); pg.wait_for_timeout(1500)
            def ck(n, c, d=""): (notes if c else fails).append(f"[{vname}] {n}" + (f" — {d}" if d and not c else ""))

            # ① [전체] 버튼이 수치줄과 같은 행
            pos = pg.evaluate("""()=>{const p=document.getElementById('team-set-panel');
                const top=p.querySelector('.fx-top'), all=p.querySelector('.fx-all'),
                      strip=p.querySelector('.fx-strip'), line=p.querySelector('.fx-line');
                const ar=all.getBoundingClientRect(), sr=strip.getBoundingClientRect();
                return {inTop: !!top && !!top.querySelector(':scope > .fx-all'),
                        sameRow: Math.abs(ar.top - sr.top) < 12,
                        inLine: !!line.querySelector('.fx-all'),
                        panelH:Math.round(p.getBoundingClientRect().height)};}""")
            ck("① 전체 버튼이 수치줄과 같은 행", pos["inTop"] and pos["sameRow"], str(pos))
            ck("① 칩줄에서 분리", not pos["inLine"])

            # 전체 펼침 시 버튼이 별도 행을 차지하지 않는가
            pg.evaluate("()=>toggleFxAll()"); pg.wait_for_timeout(600)
            op = pg.evaluate("""()=>{const p=document.getElementById('team-set-panel');
                const line=p.querySelector('.fx-line');
                return {lineH:Math.round(line.getBoundingClientRect().height),
                        allVisible:!!p.querySelector('.fx-all'),
                        scope:p.querySelectorAll('.tset-scope').length,
                        hasApply:p.textContent.indexOf('적용됩니다')>=0};}""")
            ck("① 펼침 시 칩줄 자리 0", op["lineH"]<=1, f'{op["lineH"]}px')
            ck("① 펼침 중에도 전체 버튼 유지", op["allVisible"])

            # ④⑤ 안내 문구 삭제
            ck("④ '이 보정은~적용됩니다' 삭제", op["scope"]==0 and not op["hasApply"], str(op))

            # ⑥ 유저캐 없으면 AD 칸 미표시
            ad0 = pg.evaluate("""()=>{const w=document.querySelector('#team-set-panel .fx-adw');
                return {exists:!!w, on:w?w.classList.contains('on'):null,
                        h:w?Math.round(w.getBoundingClientRect().height):-1};}""")
            ck("⑥ 유저캐 없으면 AD 칸 숨김", ad0["exists"] and not ad0["on"] and ad0["h"]<=1, str(ad0))

            # ⑦ 유저캐 투입 → 등장 전이
            pg.evaluate("()=>{const d=getActiveDeck(); d.batters[3]='uc'; updateDeckSlots();}")
            pg.wait_for_timeout(110)
            mid = pg.evaluate("""()=>{const w=document.querySelector('#team-set-panel .fx-adw');
                return {anims:w&&w.getAnimations?w.getAnimations().length:0};}""")
            ck("⑦ AD 칸 등장 전이 등록", mid["anims"]>0, str(mid))
            pg.wait_for_timeout(600)
            ad1 = pg.evaluate("""()=>{const w=document.querySelector('#team-set-panel .fx-adw');
                const t=teamById(G.player.adActive);
                return {on:w.classList.contains('on'), h:Math.round(w.getBoundingClientRect().height),
                        txt:(w.querySelector('.tset-e')||{}).textContent||'',
                        shop:t?t.set_bonus_3.text:''};}""")
            ck("⑦ AD 칸 등장", ad1["on"] and ad1["h"]>20, str(ad1))
            # ⑧ 상점 스탯 문구만
            ck("⑧ AD 설명 = 상점 스탯 문구", ad1["txt"].strip()==ad1["shop"], f'{ad1["txt"]} / {ad1["shop"]}')
            ck("⑧ 부가 설명 없음", '세트 달성' not in ad1["txt"] and '계산' not in ad1["txt"], ad1["txt"])

            # 유저캐 제거 → 퇴장 전이
            pg.evaluate("()=>{const d=getActiveDeck(); d.batters[3]=null; updateDeckSlots();}")
            pg.wait_for_timeout(110)
            mid2 = pg.evaluate("""()=>{const w=document.querySelector('#team-set-panel .fx-adw');
                return {anims:w&&w.getAnimations?w.getAnimations().length:0};}""")
            ck("⑦ AD 칸 퇴장 전이 등록", mid2["anims"]>0, str(mid2))
            pg.wait_for_timeout(600)
            ck("⑦ AD 칸 퇴장 완료",
               pg.evaluate("()=>{const w=document.querySelector('#team-set-panel .fx-adw');return !w.classList.contains('on') && w.getBoundingClientRect().height<=1;}"))

            # ② 세트 완성 강조
            if vname == "mobile":
                pg.evaluate("()=>{const d=getActiveDeck(); d.batters[3]=__BT[__T[0]][2].id; updateDeckSlots();}")
                pg.wait_for_timeout(120)
                fl = pg.evaluate("""()=>{const p=document.getElementById('team-set-panel');
                    const c=p.querySelector('.fx-chip.just'), r=p.querySelector('.tset.just'),
                          l=p.querySelector('.tset-e3.just');
                    return {chip:!!c, chipAnim:c?getComputedStyle(c).animationName:'',
                            row:!!r, rowAnim:r?getComputedStyle(r).animationName:'',
                            line:!!l, lineAnim:l?getComputedStyle(l).animationName:''};}""")
                ck("② 세트 완성 시 칩 강조", fl["chip"] and fl["chipAnim"]=='v179ChipPop', str(fl))
                ck("② 세트 완성 시 설명 행 강조", fl["row"] and fl["rowAnim"]=='v179RowGlow', str(fl))
                ck("② 완성된 세트 줄 강조", fl["line"] and fl["lineAnim"]=='v179LineOn', str(fl))
                pg.wait_for_timeout(900)
                pg.evaluate("()=>updateTeamSetPanel()"); pg.wait_for_timeout(140)
                ck("② 상태 그대로면 재강조 없음",
                   pg.evaluate("()=>document.querySelectorAll('#team-set-panel .just').length")==0)
                # 화면 재진입 시 전부 번쩍이지 않아야 한다
                pg.evaluate("()=>{goScreen('lobby');}"); pg.wait_for_timeout(400)
                pg.evaluate("()=>{_fxPrevSets=null; goScreen('deck');}"); pg.wait_for_timeout(700)
                ck("② 최초 렌더에서는 강조 없음",
                   pg.evaluate("()=>document.querySelectorAll('#team-set-panel .just').length")==0)

            # ③ 속도 — 지연 ≤.06s, 길이 ≤.22s
            pg.evaluate("()=>{G.player.settings.deckFxAll=false; _fxOpen=null; updateTeamSetPanel();}")
            pg.wait_for_timeout(400)
            sp = pg.evaluate("""()=>{const w=document.querySelector('#s-deck .fx-chips-w');
                const p=document.querySelector('#s-deck .fx-wrap');
                const num=v=>Math.max.apply(null,String(v).split(',').map(x=>parseFloat(x)||0));
                return {cd:num(getComputedStyle(w).transitionDelay),
                        cu:num(getComputedStyle(w).transitionDuration),
                        wd:num(getComputedStyle(p).transitionDelay),
                        wu:num(getComputedStyle(p).transitionDuration)};}""")
            ck("③ 전이 지연 ≤0.06s", sp["cd"]<=0.061 and sp["wd"]<=0.061, str(sp))
            ck("③ 전이 길이 ≤0.22s", sp["cu"]<=0.221 and sp["wu"]<=0.221, str(sp))
            # 칩 재등장 스태거
            pg.evaluate("()=>toggleFxAll()"); pg.wait_for_timeout(500)
            pg.evaluate("()=>toggleFxAll()"); pg.wait_for_timeout(120)
            #  ⚠ v181 에서 '칩마다 스태거'를 **줄 단위 연출**로 바꿨다.
            #    개별 칩에 등장 연출을 걸면 키 대조로 새로 생긴 칩(kl-in)과 규칙이 충돌하고,
            #    클래스가 벗겨질 때 재생이 반복된다. 개별 등장은 '새 항목만'(verify_v181 ①)이 담당.
            stg = pg.evaluate("""()=>{const row=document.querySelector('#s-deck .fx-chips');
                const cs=[...document.querySelectorAll('#s-deck .fx-chips > .fx-chip')];
                return {n:cs.length, rowAnim:row?getComputedStyle(row).animationName:'',
                        chipAnims:[...new Set(cs.map(c=>getComputedStyle(c).animationName))]};}""")
            #  v183: 재등장 방향을 '아래 → 위'로 바꾸며 이름이 v183ChipsUp 이 됐다.
            #  방향 검증은 verify_v183 ⑧ 이 담당한다. 여기서는 '줄 단위 연출이 있는가'만 본다.
            ck("③ 칩줄 재등장 연출", stg["n"]>0 and stg["rowAnim"] in ('v181ChipsIn','v183ChipsUp'), str(stg))
            ck("③ 개별 칩 재등장 없음", stg["chipAnims"]==['none'], str(stg["chipAnims"]))
            pg.wait_for_timeout(500)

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
