# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v179.py — 효과 패널 교차 전환 · 세트 발동 강조 · 리더보드 전환 연출

⚠ 애니메이션은 '특정 시점의 중간값'으로 재지 않는다(v175 에서 3회 중 1회 오탐).
  getAnimations() 로 등록 여부를, 클래스/최종 상태로 결과를 본다.
"""
import os, sys, threading, http.server, socketserver, functools, time

# ⚠ v214: 단일 스레드 TCPServer 는 크롬이 여는 **병렬 연결**을 거절한다. 그 페이지는
#   일부 스크립트가 빠진 채 로드되고(실측: api.js 누락 → `Api is not defined`),
#   검증기는 그것을 제품 결함으로 오인한다. v201 이 _game_harness 에 넣은 것과 같은 조치다.
class _ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8881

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
  /* ⚠ 투수까지 __T[0] 팀이면 시작부터 3장이 되어 '발동 순간'을 만들 수 없다.
     투수는 다른 팀에서 고르고, 타자로 __T[0] 을 정확히 2장만 넣는다. */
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
        for vname, vw, vh, dsr in [("mobile",430,932,2), ("tablet",768,1024,2), ("pc",1920,1080,1)]:
            ctx = br.new_context(viewport={"width":vw,"height":vh}, device_scale_factor=dsr)
            pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(2400)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};}")
            pg.evaluate(SETUP)
            pg.evaluate("()=>goScreen('deck')"); pg.wait_for_timeout(1500)
            def ck(n, c, d=""): (notes if c else fails).append(f"[{vname}] {n}" + (f" — {d}" if d and not c else ""))

            # ── ① 칩줄 ↔ 전체 교차 전환 ──
            base = pg.evaluate("""()=>{const l=document.querySelector('#s-deck .fx-line');
                const w=document.querySelector('#s-deck .fx-chips-w');
                const t=document.querySelector('#s-deck .fx-top');
                return {line:!!l,
                        allInTop: !!(t && t.querySelector(':scope > .fx-all')),
                        chipsH:Math.round(w.getBoundingClientRect().height),
                        allOpen:l.classList.contains('all'),
                        btnVisible: !!document.querySelector('#s-deck .fx-all')};}""")
            #  ⚠ v180 에서 [전체] 버튼이 칩줄 → 수치줄 행(.fx-top)으로 이동했다.
            #    (칩줄이 접히면 버튼만 남아 한 행을 통째로 먹었다) 위치 검증은 verify_v180 ①.
            ck("① 칩줄·전체버튼 구조", base["line"] and base["allInTop"] and base["btnVisible"], str(base))
            ck("① 기본: 칩줄 펼침", base["chipsH"]>10 and not base["allOpen"], str(base))

            pg.evaluate("()=>toggleFxAll()"); pg.wait_for_timeout(80)
            anim = pg.evaluate("""()=>{const w=document.querySelector('#s-deck .fx-chips-w');
                const p=document.querySelector('#s-deck .fx-wrap');
                const A=e=>e&&e.getAnimations?e.getAnimations().length:0;
                return {chips:A(w), wrap:A(p)};}""")
            ck("① 전환 시 칩·상세 전이 등록", anim["chips"]>0 or anim["wrap"]>0, str(anim))
            pg.wait_for_timeout(700)
            opened = pg.evaluate("""()=>{const l=document.querySelector('#s-deck .fx-line');
                const w=document.querySelector('#s-deck .fx-chips-w');
                const p=document.querySelector('#s-deck .fx-wrap');
                return {allCls:l.classList.contains('all'),
                        chipsH:Math.round(w.getBoundingClientRect().height),
                        chipsOp:+getComputedStyle(w).opacity,
                        wrapOpen:p.classList.contains('open'),
                        wrapH:Math.round(p.getBoundingClientRect().height),
                        btn:!!document.querySelector('#s-deck .fx-all.on')};}""")
            ck("① 전체 펼침: 칩줄 사라짐", opened["chipsH"]<=1 and opened["chipsOp"]<0.05, str(opened))
            ck("① 전체 펼침: 상세 나타남", opened["wrapOpen"] and opened["wrapH"]>80, str(opened))
            ck("① 전체 버튼은 계속 보임", opened["btn"], "버튼 사라짐")
            # 지연 순서 — 열 때 칩이 먼저(지연 0), 상세가 나중(지연 있음)
            dly = pg.evaluate("""()=>{const w=document.querySelector('#s-deck .fx-chips-w');
                const p=document.querySelector('#s-deck .fx-wrap');
                return {chips:getComputedStyle(w).transitionDelay, wrap:getComputedStyle(p).transitionDelay};}""")
            #  ⚠ 지연 '값' 을 박아 두면 속도를 조정할 때마다 깨진다(v180 에서 .14s → .05s).
            #    순서(어느 쪽이 먼저 시작하는가)만 본다.
            _d = lambda v: max([float(x.replace('s','').strip() or 0) for x in str(v).split(',')])
            ck("① 열 때 순서(칩 먼저 → 상세 나중)",
               _d(dly["chips"]) == 0 and _d(dly["wrap"]) > 0, str(dly))
            pg.evaluate("()=>toggleFxAll()"); pg.wait_for_timeout(750)
            closed = pg.evaluate("""()=>{const w=document.querySelector('#s-deck .fx-chips-w');
                const p=document.querySelector('#s-deck .fx-wrap');
                return {chipsH:Math.round(w.getBoundingClientRect().height),
                        wrapH:Math.round(p.getBoundingClientRect().height),
                        dChips:getComputedStyle(w).transitionDelay,
                        dWrap:getComputedStyle(p).transitionDelay};}""")
            ck("① 닫으면 칩줄 복귀·상세 접힘", closed["chipsH"]>10 and closed["wrapH"]<=1, str(closed))
            ck("① 닫을 때 역순(상세 먼저 → 칩 나중)",
               _d(closed["dWrap"]) == 0 and _d(closed["dChips"]) > 0, str(closed))

            # ── ② 세트 발동 순간 강조 ──
            if vname == "mobile":
                pg.evaluate("""()=>{const d=getActiveDeck();
                    d.batters[3]=__BT[__T[0]][2].id;      // 같은 팀 3장째 → 3세트 발동
                    updateTeamSetPanel();}""")
                pg.wait_for_timeout(120)
                just = pg.evaluate("""()=>{const c=document.querySelector('#s-deck .fx-chip.just');
                    return {chip:!!c, anims:c&&c.getAnimations?c.getAnimations().length:0,
                            names:c?getComputedStyle(c).animationName:''};}""")
                #  ⚠ v180 에서 칩 재등장 스태거(v180ChipIn)가 추가돼 두 애니메이션이 겹칠 수 있다.
                #    이름 하나로 단정하지 말고 '강조가 포함돼 있는가' 로 본다.
                ck("② 발동 순간 칩 강조",
                   just["chip"] and ('v179ChipPop' in just["names"] or just["anims"] > 0), str(just))
                # 같은 상태로 다시 그리면 강조가 반복되지 않아야 한다
                pg.wait_for_timeout(900)
                pg.evaluate("()=>updateTeamSetPanel()"); pg.wait_for_timeout(150)
                ck("② 상태 그대로면 재강조 없음",
                   pg.evaluate("()=>document.querySelectorAll('#s-deck .fx-chip.just').length")==0)
                # 상세에서도 해당 줄만 강조
                #  ⚠ '전체 모드 전환'과 '세트 완성'을 같은 틱에 하면 상세 행이 **신규 삽입**으로
                #    잡혀 등장 연출(kl-row-in)이 걸린다. 실제 상황은 '이미 열려 있는 상세에서
                #    세트가 완성되는' 쪽이므로 단계를 나눠 안정시킨 뒤 측정한다.
                pg.evaluate("""()=>{const d=getActiveDeck(); d.batters[3]=null; updateTeamSetPanel();
                    G.player.settings.deckFxAll=true; _fxOpen='all'; updateTeamSetPanel();}""")
                pg.wait_for_timeout(700)
                pg.evaluate("()=>{const d=getActiveDeck(); d.batters[3]=__BT[__T[0]][2].id; updateTeamSetPanel();}")
                pg.wait_for_timeout(150)
                row = pg.evaluate("""()=>{const r=document.querySelector('#s-deck .tset.just');
                    const l3=document.querySelector('#s-deck .tset-e3.just');
                    return {row:!!r, line3:!!l3,
                            rowAnim:r?getComputedStyle(r).animationName:'',
                            lineAnim:l3?getComputedStyle(l3).animationName:''};}""")
                ck("② 상세 행 강조", row["row"] and row["rowAnim"]=='v179RowGlow', str(row))
                ck("② 발동한 세트 줄 강조", row["line3"] and row["lineAnim"]=='v179LineOn', str(row))
                pg.evaluate("()=>{G.player.settings.deckFxAll=false; _fxOpen=null; updateTeamSetPanel();}")

            # ── ③ 리더보드 전환 연출 ──
            pg.evaluate("()=>goScreen('leaderboard')"); pg.wait_for_timeout(1200)
            ent = pg.evaluate("""()=>{const w=document.querySelector('#s-leaderboard .lbd-wrap');
                const b=document.getElementById('lb-body');
                const rows=[...b.querySelectorAll('.lbd-row')];
                return {wrapIn:w.classList.contains('lbd-in'),
                        bodyEnter:b.classList.contains('lbd-enter'),
                        rows:rows.length,
                        idx:rows.slice(0,5).map(r=>r.style.getPropertyValue('--i')),
                        capped: rows.length>13 ? rows[rows.length-1].style.getPropertyValue('--i')==='12' : true};}""")
            ck("③ 화면 진입 연출", ent["wrapIn"], str(ent["wrapIn"]))
            ck("③ 목록 펼침 연출", ent["bodyEnter"] and ent["rows"]>=5, str(ent))
            ck("③ 행별 지연 인덱스", ent["idx"]==['0','1','2','3','4'], str(ent["idx"]))
            ck("③ 지연 상한(12행)", ent["capped"], "상한 미적용")
            # 축 전환 — 새 내용에 애니메이션이 걸려야 한다
            pg.evaluate("()=>switchLbBoard('hr')"); pg.wait_for_timeout(1100)
            sw = pg.evaluate("""()=>{const b=document.getElementById('lb-body');
                const r=b.querySelector('.lbd-row');
                return {enter:b.classList.contains('lbd-enter'),
                        anim:r?getComputedStyle(r).animationName:'',
                        board:(document.querySelector('#lb-seg-b button.on')||{}).textContent||''};}""")
            ck("③ 축 전환 시 목록 재연출", sw["enter"] and sw["anim"]=='v179RowIn', str(sw))
            ck("③ 축이 실제로 바뀜", '홈런' in sw["board"], sw["board"])
            # 스코프 전환에서도
            pg.evaluate("()=>setLbScope('tier')"); pg.wait_for_timeout(1200)
            sc = pg.evaluate("""()=>{const b=document.getElementById('lb-body');
                const box=document.getElementById('lbd-scroll');
                const me=box&&box.querySelector('.lbd-row.me');
                return {enter:b.classList.contains('lbd-enter'),
                        scrolled: box? box.scrollTop>=0 : false,
                        meVisible: me? (()=>{const a=box.getBoundingClientRect(),m=me.getBoundingClientRect();
                            return m.top>=a.top-1 && m.bottom<=a.bottom+1;})() : false};}""")
            ck("③ 스코프 전환 시 재연출", sc["enter"], str(sc))
            ck("③ 연출이 스크롤 위치를 깨지 않음", sc["meVisible"], str(sc))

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
