# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v176.py — 덱 화면 순서 · 하단 잘림 · 칩 레일 양끝 페이드"""
import os, sys, threading, http.server, socketserver, functools, time

# ⚠ v214: 단일 스레드 TCPServer 는 크롬이 여는 **병렬 연결**을 거절한다. 그 페이지는
#   일부 스크립트가 빠진 채 로드되고(실측: api.js 누락 → `Api is not defined`),
#   검증기는 그것을 제품 결함으로 오인한다. v201 이 _game_harness 에 넣은 것과 같은 조치다.
class _ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8801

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

FILL = """()=>{const seen={};
  ALL_CARDS.filter(c=>c.type!=='userchar').forEach(c=>{
    seen[c.type]=(seen[c.type]||0)+1; if(seen[c.type]<=25) G.collection.push({cardId:c.id,count:1});});
  const P=ALL_CARDS.filter(c=>c.type==='pitcher'), B=ALL_CARDS.filter(c=>c.type==='batter');
  const d=getActiveDeck(); d.pitcher=P[0].id; d.bullpen=[P[1].id,P[2].id];
  d.batters=[B[0].id,B[1].id,B[2].id,B[3].id];}"""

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
        for vname, vw, vh, dsr in [("m360",360,780,2), ("mobile",430,932,2),
                                   ("tablet",768,1024,2), ("pc",1920,1080,1)]:
            ctx = br.new_context(viewport={"width":vw,"height":vh}, device_scale_factor=dsr)
            pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(2400)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};}")
            pg.evaluate(FILL)
            pg.evaluate("()=>goScreen('deck')"); pg.wait_for_timeout(1600)
            def ck(n, c, d=""): (notes if c else fails).append(f"[{vname}] {n}" + (f" — {d}" if d and not c else ""))

            # ① 순서: 덱 목록 → 효과 → 슬롯 → 보유카드
            #  v228 [사용자 지시 19차] "… 선수목록이 전체가 스크롤되는 게 아니라 보유카드 하단만 스크롤되어 스크롤 가능영역이 지나치게 작음" —
            #    세트 효과 + 보유 카드를 한 상자(.deck-side)로 감쌌다(두 열에서 그 상자가 통째로 스크롤 · 폰에서는 display:contents 라 상자가 없다).
            #    화면에 보이는 배치 순서는 그대로이므로 그 상자는 펼쳐서(자식으로 바꿔) 센다. 상자가 그 둘만 감싸는지는 아래 별도 조항이 본다.
            dom = pg.evaluate("""()=>{const m=document.querySelector('#s-deck .deck-m'), side=m.querySelector(':scope > .deck-side');
                const nm=c=>c.className.split(' ')[0];
                return {order:[...m.children].flatMap(c=>c===side?[...c.children]:[c]).map(nm).filter(Boolean),
                        side: side?[...side.children].map(nm):null, sideDisp: side?getComputedStyle(side).display:null};}""")
            order = dom["order"]
            want = ['mh','deck-selector-bar','deck-field','team-set-panel','deck-pool','deck-bottom-spacer']   # v225 [사용자 지시] "라인업보드 텍스트 제거, 저장버튼은 필드 내부로 이동" — 보드 머리 줄(df-head) 없음.   # v224 [사용자 지시] "세트효과가 라인업보드 밑으로" — 보드 아래 · 보유 카드 위
            ck("① 덱 화면 배치 순서", order == want, str(order))
            # 효과 패널이 실제로 보이는가(높이 > 0, 화면 안)
            sp = pg.evaluate("""()=>{const p=document.getElementById('team-set-panel');
                const r=p.getBoundingClientRect(), m=document.querySelector('#s-deck .deck-m').getBoundingClientRect();
                const f=document.querySelector('#s-deck .deck-field').getBoundingClientRect(), pl=document.querySelector('#s-deck .deck-pool').getBoundingClientRect();
                return {h:Math.round(r.height), inView:r.top<m.bottom && r.bottom>m.top, gapBoard:Math.round(r.top-f.bottom), gapPool:Math.round(pl.top-r.bottom),
                        two:getComputedStyle(document.querySelector('#s-deck .deck-m')).display==='grid', setX:Math.round(r.left-f.right), setTop:Math.round(r.top-f.top),
                        secs:[...p.querySelectorAll('.tset-sec')].map(e=>e.textContent),
                        items:p.querySelectorAll('.tset-i').length,
                        scrollTop:document.querySelector('#s-deck .deck-m').scrollTop};}""")
            #  v224 [사용자 지시] "덱구성에서 세트효과가 라인업보드 밑으로 가도록 변경." — '진입 즉시 보임'(v176)은 이 지시가 대체한다.
            #    패널은 보드 **바로 아래**(0~24px), 보유 카드 **바로 위**(0~24px)에 있고 높이가 있다. 스크롤 도달은 verify_v175 ③ 이 본다.
            #  v225 [사용자 지시] 두 열(상자 폭 600 이상): 효과 패널은 보드 **오른쪽**(가로 틈 0~24px · 위 끝이 같다), 보유 카드 바로 위에서 한 묶음(틈 0). 한 열은 종전대로.
            ck("① 효과 패널이 라인업 보드 바로 아래 · 보유 카드 바로 위(각 0~24px) — 두 열에서는 보드 오른쪽 · 보유 카드와 한 묶음",
               sp["h"]>0 and sp["scrollTop"]==0 and ((0 <= sp["setX"] <= 24 and abs(sp["setTop"]) <= 2 and abs(sp["gapPool"]) <= 1) if sp["two"] else (0 <= sp["gapBoard"] <= 24 and 0 <= sp["gapPool"] <= 24)), str(sp))
            #  v228: 오른쪽 묶음 상자(.deck-side)는 세트 효과와 보유 카드 **둘만** 감싼다(다른 것이 들어가면 함께 스크롤된다 — 보드는 움직이지 않아야 한다, 16차).
            #    폰(한 열)에서는 상자가 없어야 한다(display:contents — 배치·페이지 스크롤이 v227 그대로). 두 열에서는 실제 상자다(스크롤 계약은 verify_v175 ③).
            ck("① 오른쪽 묶음 상자(.deck-side)는 세트 효과 + 보유 카드 둘만 감싼다(폰에서는 상자 없음 display:contents)",
               dom["side"] == ['team-set-panel','deck-pool'] and ((dom["sideDisp"] not in (None, "contents", "none")) if sp["two"] else dom["sideDisp"] == "contents"), str(dom))
            #  ⚠ v178 에서 패널이 '수치줄 + 칩줄' 요약으로 바뀌었다.
            #    전량(2개 절 · 아이템 2종)은 [전체] 를 눌러야 나온다.
            #    여기서는 요약이 항상 보이는지 + 펼치면 전량이 나오는지를 본다.
            sm = pg.evaluate("""()=>{const p=document.getElementById('team-set-panel');
                return {strip:!!p.querySelector('.fx-strip'),
                        chips:p.querySelectorAll('.fx-chip').length,
                        all:!!p.querySelector('.fx-all')};}""")
            ck("① 요약(수치줄+칩줄) 상시 노출",
               sm["strip"] and sm["chips"]>=2 and sm["all"], str(sm))
            pg.evaluate("()=>toggleFxAll()"); pg.wait_for_timeout(700)
            fu = pg.evaluate("""()=>{const w=document.querySelector('#s-deck .fx-wrap');
                return {secs:[...w.querySelectorAll('.tset-sec')].map(e=>e.textContent),
                        items:w.querySelectorAll('.tset-i').length};}""")
            ck("① 전체 펼침 시 2개 절", fu["secs"]==['팀 세트 효과','적용 중인 효과'], str(fu["secs"]))
            ck("① 전체 펼침 시 적용 아이템 2종", fu["items"]==2, str(fu["items"]))
            pg.evaluate("()=>toggleFxAll()"); pg.wait_for_timeout(500)

            # ② 목록 마지막이 하단바에 가리지 않음
            #  v226 [사용자 지시 16차] "PC덱구성에서 보유카드 스크롤 시 전체페이지가 스크롤되는 오류 발생. 보유카드 안에서만 스크롤 될 수 있도록." —
            #    두 열에서는 페이지가 아니라 보유 카드 그리드가 끝까지 내려간다. 마지막 카드는 그리드 상자 안, 그리드는 하단바 위(≥ 8px). 하단 스페이서는 두 열에서 감춘다(넘칠 것이 없다).
            #  v228 [사용자 지시 19차] 두 열에서는 격자가 아니라 오른쪽 묶음(.deck-side)이 통째로 스크롤한다 — 그 상자를 끝까지 내린다
            #    (격자는 제 스크롤이 없다 · 페이지 .deck-m 은 넘칠 것이 없어 scrollTop 대입이 효과가 없다). 폰은 종전대로 페이지(.deck-m)를 끝까지.
            pg.evaluate("""()=>{const m=document.querySelector('#s-deck .deck-m'); m.scrollTop=m.scrollHeight;
                const side=m.querySelector(':scope > .deck-side'); if(getComputedStyle(m).display==='grid' && side) side.scrollTop=side.scrollHeight;}""")
            pg.wait_for_timeout(600)
            bot = pg.evaluate("""()=>{const cards=[...document.querySelectorAll('#pool-grid .card')];
                const last=cards[cards.length-1], nav=document.getElementById('global-nav');
                const lr=last.getBoundingClientRect(), nr=nav.getBoundingClientRect();
                const side=document.querySelector('#s-deck .deck-m > .deck-side'), sr=side?side.getBoundingClientRect():null;
                const sp=document.querySelector('#s-deck .deck-bottom-spacer');
                return {clipped: lr.bottom > nr.top, margin: Math.round(nr.top - lr.bottom),
                        inSide: !!sr && lr.top >= sr.top - 1 && lr.bottom <= sr.bottom + 1,
                        sideGap: sr ? +(nr.top - sr.bottom).toFixed(1) : null,
                        sideEnd: !!side && side.scrollTop >= side.scrollHeight - side.clientHeight - 1,
                        sideTop: side ? Math.round(side.scrollTop) : null, sideRange: side ? Math.round(side.scrollHeight - side.clientHeight) : null,
                        spacerH: sp?Math.round(sp.getBoundingClientRect().height):-1, spacerDisp: sp?getComputedStyle(sp).display:null,
                        cards:cards.length};}""")
            ck("② 마지막 카드가 하단바에 안 가림", not bot["clipped"], f'{-bot["margin"]}px 잠김')
            if sp["two"]:
                #  v228: 상자 아래 끝은 설계상 하단바 8px 위(--dk-avail 의 −8px)지만 --df-top 반올림·내비 실측 높이에 따라 1px 안팎 흔들린다 —
                #    상자는 '하단바에 안 잠김(≥ 0)', 마지막 카드는 하단바와 8px 이상 띄운다(종전 조항의 카드 여유 그대로).
                ck("② (두 열) 오른쪽 묶음을 끝까지 내리면 마지막 카드가 묶음 상자 안 · 묶음 아래가 하단바에 안 잠김 · 카드 아래 여유 ≥ 8px",
                   bot["sideEnd"] and bot["inSide"] and bot["sideGap"] is not None and bot["sideGap"] >= 0 and bot["margin"] >= 8, str(bot))
                ck("② (두 열) 하단 스페이서 없음(페이지가 스크롤하지 않는다)", bot["spacerDisp"] == "none", str(bot))
            else:
                ck("② 하단 여유 확보(≥16px)", bot["margin"]>=16, f'{bot["margin"]}px')
                ck("② 스페이서 높이 반영", bot["spacerH"]>=70, f'{bot["spacerH"]}px')
            # 풀이 내용만큼 자라는가(넘침 없음)
            #  v228: 높이 비교(풀 ≥ 격자)는 두 열에서 보유 카드 상자가 flex 1 0 auto(남는 높이를 채운다)라 격자가 밖으로 비어져 나와도 참일 수 있다 —
            #    풀 상자가 격자 상자를 **실제로 품는지**(네 변 모두 안쪽, 1px 여유)로 본다. 같은 스크롤 상자 안이라 스크롤 위치와 무관하다.
            pool = pg.evaluate("""()=>{const p=document.querySelector('#s-deck .deck-pool');
                const g=document.getElementById('pool-grid');
                const pr=p.getBoundingClientRect(), gr=g.getBoundingClientRect();
                return {disp:getComputedStyle(p).display,
                        poolH:Math.round(pr.height),
                        gridH:Math.round(gr.height),
                        edge:[Math.round(gr.top-pr.top), Math.round(pr.bottom-gr.bottom), Math.round(gr.left-pr.left), Math.round(pr.right-gr.right)],
                        contains: gr.height > 0 && gr.top >= pr.top - 1 && gr.bottom <= pr.bottom + 1 && gr.left >= pr.left - 1 && gr.right <= pr.right + 1};}""")
            ck("② 풀이 그리드를 품음(넘침 없음)", pool["contains"], str(pool))

            # ③ 칩 레일 — v178 에서 양끝 그라데이션을 **제거**했다.
            #    (어두운 배경 위 반투명 덮개가 끝쪽 칩 글자를 가렸다)
            #    v176 의 '위치별 페이드 on/off' 검사는 수명을 다했다.
            #    대신 '그라데이션이 남아 있지 않은가' 를 회귀 감시로 남긴다.
            gr = pg.evaluate("""()=>{const out={};
                ['deck-teams'].forEach(id=>{const el=document.getElementById(id); if(!el) return;
                  const a=getComputedStyle(el,'::after'), b=getComputedStyle(el,'::before');
                  out[id]={aD:a.display, bD:b.display, aC:a.content, bC:b.content};});
                return out;}""")
            g = gr.get('deck-teams')
            ck("③ 칩 레일 그라데이션 없음",
               g and (g["aD"]=='none' or g["aC"] in ('none','normal'))
                 and (g["bD"]=='none' or g["bC"] in ('none','normal')), str(g))
            # 스크롤 자체는 계속 되어야 한다
            sc = pg.evaluate("""()=>{const el=document.getElementById('deck-teams');
                const max=el.scrollWidth-el.clientWidth;
                el.scrollLeft=999999;
                return {max, sl:Math.round(el.scrollLeft),
                        reached: max<=1 || el.scrollLeft>=max-1};}""")
            ck("③ 칩 레일 가로 스크롤 정상", sc["reached"], str(sc))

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
