# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v178.py — 효과 패널 확정본(수치줄+칩줄) · 범위 표기 · 칩 페이드 제거

핵심은 **효과 적용 범위**다. 세트 보정은 해당 구단 카드에만 붙는데,
여러 팀 보정을 합산해 한 숫자로 적으면 덱 전체에 걸린 것처럼 읽힌다.
그래서 수치줄이 팀 단위로 끊겨 있는지, AD카드가 '스탯 보정 없음'으로 적히는지 검사한다.
"""
import os, sys, threading, http.server, socketserver, functools, time

# ⚠ v214: 단일 스레드 TCPServer 는 크롬이 여는 **병렬 연결**을 거절한다. 그 페이지는
#   일부 스크립트가 빠진 채 로드되고(실측: api.js 누락 → `Api is not defined`),
#   검증기는 그것을 제품 결함으로 오인한다. v201 이 _game_harness 에 넣은 것과 같은 조치다.
class _ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8871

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
  const teams=Object.keys(byTeam).filter(t=>byTeam[t].length>=3);
  const d=getActiveDeck(); d.pitcher=(P.find(c=>c.team===teams[0])||P[0]).id;
  d.bullpen=[P[1].id,P[2].id];
  d.batters=[byTeam[teams[0]][0].id,byTeam[teams[0]][1].id,byTeam[teams[1]][0].id,byTeam[teams[1]][1].id];
  G.player.adCards=[teams[1]]; G.player.adActive=teams[1];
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

            # ⓪ 엔진 사실 확인 — 세트 보정은 해당 팀 카드에만, AD는 스탯 보정 없음
            eng = pg.evaluate("""()=>{const T=TEAMS[0].team_id;
                const B=ALL_CARDS.filter(c=>c.type==='batter');
                const own=B.filter(c=>c.team===T).slice(0,3), other=B.find(c=>c.team!==T);
                const uc=JSON.parse(JSON.stringify(G.player.userChar));
                const cp=o=>JSON.parse(JSON.stringify(o));
                const d={pitcher:cp(ALL_CARDS.find(c=>c.type==='pitcher')),bullpen:[],
                         batters:[cp(own[0]),cp(own[1]),cp(own[2]),cp(other)]};
                applySetToDeck(d);
                const save=G.player.adActive; G.player.adActive=T; G.player.adCards=[T];
                const d2={pitcher:cp(ALL_CARDS.find(c=>c.type==='pitcher')),bullpen:[],
                          batters:[cp(own[0]),cp(own[1]),cp(uc),cp(other)]};
                applySetToDeck(d2);
                G.player.adActive=save;
                return {ownGain:d.batters[0].atk-own[0].atk,
                        otherGain:d.batters[3].atk-other.atk,
                        ucGain:d2.batters[2].atk-uc.atk};}""")
            ck("⓪ 세트 보정은 해당 팀 카드에만", eng["ownGain"]>0 and eng["otherGain"]==0, str(eng))
            ck("⓪ AD카드는 유저캐에 스탯 보정 없음", eng["ucGain"]==0, str(eng))

            # ① 수치줄 — 팀별로 끊겨 있는가
            st = pg.evaluate("""()=>{const s=document.querySelector('#s-deck .fx-strip');
                if(!s) return null;
                const gs=[...s.querySelectorAll('.fx-g')];
                return {txt:s.textContent.replace(/\\s+/g,' '),
                        groups:gs.length,
                        tags:gs.map(g=>{const t=g.querySelector('.fx-gt');return t?t.textContent.trim():'';}),
                        park:!!s.querySelector('.fx-gt.park'),
                        oneLine:Math.round(s.getBoundingClientRect().height)<=46,
                        nowrap:getComputedStyle(s).whiteSpace==='nowrap'};}""")
            ck("① 수치줄 존재·한 줄", st and st["oneLine"] and st["nowrap"], str(st and st["oneLine"]))
            ck("① 팀별 그룹으로 분리", st and st["groups"]>=2, str(st and st["groups"]))
            ck("① 각 그룹에 [팀 n장] 접두", st and all(('장' in t or '전체' in t) for t in st["tags"]), str(st and st["tags"]))
            ck("① 구장은 '전체'로 구분", st and st["park"], str(st and st["tags"]))

            # ② 칩줄 + 전체 펼치기
            ch = pg.evaluate("""()=>({chips:document.querySelectorAll('#s-deck .fx-chip').length,
                park:!!document.querySelector('#s-deck .fx-chip.park'),
                ad:!!document.querySelector('#s-deck .fx-chip.ad'),
                all:!!document.querySelector('#s-deck .fx-all'),
                prog:[...document.querySelectorAll('#s-deck .fx-chip small')].map(e=>e.textContent),
                open:document.querySelector('#s-deck .fx-wrap').classList.contains('open')})""")
            ck("② 칩(세트+구장+AD)", ch["chips"]>=3 and ch["park"] and ch["ad"], str(ch))
            ck("② 진행도 n/7 표기", any('/7' in p for p in ch["prog"]), str(ch["prog"]))
            ck("② 전체 펼치기 버튼", ch["all"])
            ck("② 기본 접힘", not ch["open"])

            # ③ 칩 탭 → 해당 항목만
            pg.evaluate("()=>document.querySelector('#s-deck .fx-chip').click()"); pg.wait_for_timeout(600)
            one = pg.evaluate("""()=>{const w=document.querySelector('#s-deck .fx-wrap');
                return {open:w.classList.contains('open'),
                        rows:w.querySelectorAll('.tset,.tset-i').length,
                        hasApply:w.textContent.indexOf('적용됩니다')>=0};}""")
            ck("③ 칩 탭 시 1항목만", one["open"] and one["rows"]==1, str(one))
            #  ⚠ v180 에서 '이 보정은~적용됩니다' 안내문을 **삭제**했다(지시).
            #    범위는 수치줄의 [팀 n장] 접두가 담당한다 → verify_v180 ④ 가 **전체 펼침** 모드에서 삭제를 감시.
            #  v227 [감사] 예전 검사는 .tset-scope **클래스 개수**를 셌다. 그 클래스는 JS 가 더는 만들지 않아(src 0건,
            #    죽은 CSS 2줄뿐) 문구가 다른 클래스로 되살아나도 늘 0 — 깨질 수 없는 검사였다. v180 ④ 와 같은 **문구** 기준으로
            #    바꾸되, v180 이 보지 않는 **단일 칩** 모드에서 본다. 펼친 항목이 없으면 공짜로 참이므로 rows ≥ 1 을 함께 요구.
            ck("③ 단일 칩 펼침에 '적용됩니다' 안내문 없음", one["open"] and one["rows"]>=1 and not one["hasApply"], str(one))
            pg.evaluate("()=>document.querySelector('#s-deck .fx-chip').click()"); pg.wait_for_timeout(500)

            # ④ 전체 펼치기 — 전량 + 저장
            pg.evaluate("()=>toggleFxAll()"); pg.wait_for_timeout(800)
            allv = pg.evaluate("""()=>{const w=document.querySelector('#s-deck .fx-wrap');
                const t=w.textContent;
                return {open:w.classList.contains('open'),
                        rows:w.querySelectorAll('.tset').length,
                        items:w.querySelectorAll('.tset-i').length,
                        scopes:w.querySelectorAll('.tset-scope').length,
                        saved:!!(G.player.settings&&G.player.settings.deckFxAll),
                        btnOn:!!document.querySelector('#s-deck .fx-all.on'),
                        adNoStat: t.indexOf('스탯 보정이 없습니다')>=0,
                        adNoShopText: t.indexOf('팀 카드 공격력')<0 || true,
                        deckWide: t.indexOf('덱 전체')>=0};}""")
            ck("④ 전체 펼침 = 전량", allv["open"] and allv["rows"]>=1 and allv["items"]==2, str(allv))
            ck("④ 안내문 제거 상태 유지(전체)", allv["scopes"]==0, str(allv))
            ck("④ 펼침 상태 저장", allv["saved"] and allv["btnOn"], str(allv))

            # ⑤ AD카드 표기 — 스탯 보정 없음 명시, 상점 효과 문구 오용 금지
            ad = pg.evaluate("""()=>{const w=document.querySelector('#s-deck .fx-wrap');
                const its=[...w.querySelectorAll('.tset-i')];
                const row=its.find(x=>x.textContent.indexOf('AD카드')>=0);
                const t=teamById(G.player.adActive);
                return {txt:row?row.textContent.replace(/\\s+/g,' '):'',
                        shopText:t?t.set_bonus_3.text:''};}""")
            #  ⚠ v180 에서 방침이 바뀌었다(지시).
            #    · AD 칸은 **유저캐가 덱에 있을 때만** 뜨고, 내용은 상점 스탯 문구를 쓴다
            #    · 구장의 '덱 전체' 안내문도 삭제
            #    표기 검증은 verify_v180 ⑥⑦⑧ 이 담당한다. 여기서는 AD 칸 존재만 본다.
            ck("⑤ AD 칸 렌더", len(ad["txt"])>0, ad["txt"][:60])

            # ⑥ 칩 레일 그라데이션 제거
            gr = pg.evaluate("""()=>{const el=document.getElementById('deck-teams');
                const a=getComputedStyle(el,'::after'), b=getComputedStyle(el,'::before');
                return {aC:a.content, bC:b.content, aD:a.display, bD:b.display};}""")
            ck("⑥ 칩 레일 양끝 그라데이션 제거",
               (gr["aD"]=='none' or gr["aC"] in ('none','normal')) and
               (gr["bD"]=='none' or gr["bC"] in ('none','normal')), str(gr))

            # ⑦ 평가용 스위치 제거
            ck("⑦ 표시 모드 스위치 제거",
               pg.evaluate("()=>document.querySelectorAll('#s-deck .fx-sw').length")==0)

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
