# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v169.py — v169 실측 검증
 ① 파크 팩터가 실제 판정에 반영되는가 (구장별 방향성 · 경기 중 고정)
 ② 상점·도감 파크 팩터 표기 · 상세 패널
 ③ 도감 보유 아이템 구장 클릭 → 정보 모달 (v168까지 죽어 있던 버그)
 ④ 덱 효과란에 장착 아이템 효과 표시
 ⑤ 미션·리더보드 화면 하단바 노출
 ⑥ 대전권 광고/포인트 구매
 ⑦ 홈인 보상 글로우 부정형 파동 · 파티클 확대
 ⑧ 리더보드 6축 · 본인 하이라이트 · 내 주변 · 구단 선택
"""
import os, sys, threading, http.server, socketserver, functools, time

# ⚠ v214: 단일 스레드 TCPServer 는 크롬이 여는 **병렬 연결**을 거절한다. 그 페이지는
#   일부 스크립트가 빠진 채 로드되고(실측: api.js 누락 → `Api is not defined`),
#   검증기는 그것을 제품 결함으로 오인한다. v201 이 _game_harness 에 넣은 것과 같은 조치다.
class _ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8451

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
            pg = ctx.new_page(); errs=[]
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(1400)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};goScreen('lobby')}")
            pg.wait_for_timeout(800)
            def ck(n, c, d=""): (notes if c else fails).append(f"[{vname}] {n}" + (f" — {d}" if d and not c else ""))

            # ── ⑤ 하단바 ──
            for scr in ('mission','leaderboard'):
                pg.evaluate(f"()=>goScreen('{scr}')"); pg.wait_for_timeout(600)
                nv = pg.evaluate("""()=>{const g=document.getElementById('global-nav');
                    if(!g) return null; const r=g.getBoundingClientRect();
                    return {on:g.classList.contains('on'), vis:getComputedStyle(g).display!=='none',
                            h:Math.round(r.height), inView:r.bottom<=window.innerHeight+2,
                            btns:g.querySelectorAll('button[data-nav]').length,
                            active:[...g.querySelectorAll('button.on')].map(b=>b.dataset.nav)};}""")
                ck(f"⑤ {scr} 하단바 노출", nv and nv["on"] and nv["vis"] and nv["h"]>0, str(nv))
                ck(f"⑤ {scr} 하단바 5버튼·화면 내", nv and nv["btns"]==5 and nv["inView"], str(nv))

            # ── ⑧ 리더보드 ──
            pg.evaluate("()=>goScreen('leaderboard')"); pg.wait_for_timeout(900)
            segs = pg.evaluate("()=>[...document.querySelectorAll('#lb-seg-b button')].map(b=>b.textContent.replace(/[^가-힣]/g,''))")
            #  v173: 누적 부문(안타·탈삼진)이 추가되어 6축 → 8축.
            #  여기서는 '기존 6축이 모두 살아 있는지'만 본다(순서·개수는 v173 검증기 담당).
            ck("⑧ 기존 6축 유지", set(['리그','주간','홈런','타율','평균자책','구단'])<=set(segs), str(segs))
            ovf = pg.evaluate("()=>{const s=document.getElementById('lb-seg-b');return s.scrollWidth<=s.clientWidth+1}")
            if vw>=700: ck("⑧ 태블릿/PC 세그먼트 넘침 없음", ovf, "가로 넘침")
            else: notes.append(f"[{vname}] ⑧ 모바일 세그먼트는 가로 스크롤(설계)")
            me = pg.evaluate("""()=>{const r=document.querySelector('#lb-body .lbd-row.me');
                const rows=document.querySelectorAll('#lb-body .lbd-row').length;
                return {rows, hasMe:!!r, stub:!!document.querySelector('.lbd-foot b'),
                        head:!!document.querySelector('.lbd-me')};}""")
            ck("⑧ 순위 행 렌더", me["rows"]>=5, str(me))
            ck("⑧ 내 순위 요약 표시", me["head"])
            ck("⑧ 예시 데이터 명시", me["stub"])
            # 내 주변 모드
            pg.evaluate("()=>toggleLbNear()"); pg.wait_for_timeout(600)
            nr = pg.evaluate("""()=>{const rows=[...document.querySelectorAll('#lb-body .lbd-row')];
                const i=rows.findIndex(r=>r.classList.contains('me'));
                return {n:rows.length, meIdx:i};}""")
            ck("⑧ 내 주변 모드에 본인 포함", nr["meIdx"]>=0, str(nr))
            pg.evaluate("()=>toggleLbNear()"); pg.wait_for_timeout(500)
            # 구단 탭
            pg.evaluate("()=>switchLbBoard('club')"); pg.wait_for_timeout(700)
            cl = pg.evaluate("""()=>({picks:document.querySelectorAll('.lbd-pick').length,
                rows:document.querySelectorAll('#lb-body .lbd-row.club').length})""")
            ck("⑧ 구단 선택 8개", cl["picks"]==8, str(cl))
            ck("⑧ 구단 순위 8행", cl["rows"]==8, str(cl))
            pg.evaluate("()=>lbSetClub(TEAMS[2].team_id)"); pg.wait_for_timeout(800)
            sel = pg.evaluate("()=>({club:G.player.club, on:document.querySelectorAll('.lbd-pick.on').length})")
            ck("⑧ 응원 구단 지정", sel["club"]==pg.evaluate("()=>TEAMS[2].team_id") and sel["on"]==1, str(sel))
            # 평균자책은 낮을수록 상위
            pg.evaluate("()=>switchLbBoard('era')"); pg.wait_for_timeout(700)
            era = pg.evaluate("""()=>[...document.querySelectorAll('#lb-body .lbd-v')].slice(0,5)
                .map(e=>parseFloat(e.textContent))""")
            ck("⑧ ERA 오름차순 정렬", era==sorted(era), str(era))
            pg.evaluate("()=>switchLbBoard('tier')"); pg.wait_for_timeout(500)

            if vname == "mobile":
                # ── ① 파크 팩터 반영 ──
                sim = pg.evaluate("""()=>{const bat={atk:60,name:'b'}, pit={def:60,name:'p'};
                    const run=k=>{G.battle={park:PARK_FACTORS[k]}; let hr=0,on=0;
                      for(let i=0;i<40000;i++){const r=simulateAtBat(bat,pit);
                        if(r.outcome!=='out'){on++; if(r.outcome==='홈런') hr++;}}
                      G.battle=null; return {on,hr};};
                    return {para:run('paradise'), empty:run('empty'), dome:run('dome')};}""")
                ck("① 홈런 파라다이스>공터>돔",
                   sim["para"]["hr"]>sim["empty"]["hr"]>sim["dome"]["hr"], str(sim))
                ck("① 출루 파라다이스>돔", sim["para"]["on"]>sim["dome"]["on"], str(sim))
                lock = pg.evaluate("""()=>{G.player.stadium='empty';
                    G.battle={park:PARK_FACTORS.dome}; const a=parkFactor().name;
                    G.battle=null; const b=parkFactor().name; return [a,b];}""")
                ck("① 경기 중 파크 고정", lock==['투수 친화','중립'], str(lock))

                # ── ② 상점 파크 팩터 표기 ──
                pg.evaluate("()=>{G.player.points=999999; goScreen('shop'); shopCat('stadium');}")
                pg.wait_for_timeout(900)
                sh = pg.evaluate("""()=>({tags:document.querySelectorAll('#shop-body .park-tag').length,
                    sums:document.querySelectorAll('#shop-body .park-sum').length,
                    cards:document.querySelectorAll('#shop-body .shop-card').length,
                    note:(document.querySelector('#shop-body .shop-note')||{}).textContent||'',
                    tones:[...new Set([...document.querySelectorAll('#shop-body .park-tag')]
                             .map(e=>e.className.replace('park-tag','').trim()))]})""")
                ck("② 상점 전 구장에 파크 배지", sh["tags"]==sh["cards"] and sh["cards"]>=7, str(sh))
                ck("② 상점 파크 요약 문구", sh["sums"]==sh["cards"], str(sh))
                ck("② 상점 파크 설명문", '파크 팩터' in sh["note"], sh["note"][:40])
                ck("② 성향 3종 색 구분", set(sh["tones"])>= {'neutral','hitter','pitcher'}, str(sh["tones"]))
                # 구장 전경 모달 상세
                pg.evaluate("()=>openStadiumPreview('dome')"); pg.wait_for_timeout(600)
                pk = pg.evaluate("""()=>{const p=document.querySelector('#stadium-preview .pk-panel');
                    if(!p) return null;
                    return {rows:p.querySelectorAll('.pk-row').length,
                            vals:[...p.querySelectorAll('.pk-v')].map(e=>e.textContent),
                            neg:p.querySelectorAll('.pk-bar i.neg').length,
                            desc:(p.querySelector('.pk-d')||{}).textContent||''};}""")
                ck("② 구장 모달 파크 상세 3항목", pk and pk["rows"]==3, str(pk))
                ck("② 돔은 전부 음수(투수 친화)", pk and pk["neg"]==3, str(pk))
                pg.evaluate("()=>closeStadiumPreview()"); pg.wait_for_timeout(300)

                # ── ③ 도감 보유 아이템 구장 클릭 ──
                pg.evaluate("""()=>{G.player.ownedStadiums=['empty','dome','town'];
                    goScreen('col');}""")
                pg.wait_for_timeout(500)
                pg.evaluate("""()=>{const b=[...document.querySelectorAll('#s-col .col-tabs .pt-btn')]
                    .find(x=>x.textContent.indexOf('아이템')>=0);
                    if(b) b.click(); else filterCol('items');}""")
                pg.wait_for_timeout(900)
                it = pg.evaluate("""()=>({cards:document.querySelectorAll('#col-items .shop-card').length,
                    thumbs:[...document.querySelectorAll('#col-items .stad-thumb')].map(e=>e.getAttribute('onclick')),
                    tags:document.querySelectorAll('#col-items .park-tag').length})""")
                ck("③ 도감 보유 구장 카드", it["cards"]==3, str(it["cards"]))
                ck("③ 썸네일 onclick 에 key 전달(undefined 아님)",
                   all(o and 'undefined' not in o for o in it["thumbs"]), str(it["thumbs"]))
                ck("③ 도감에도 파크 배지", it["tags"]==3, str(it["tags"]))
                pg.evaluate("""()=>{const t=document.querySelector('#col-items .stad-thumb');
                    if(t) t.click();}""")
                pg.wait_for_timeout(700)
                op = pg.evaluate("""()=>{const m=document.getElementById('stadium-preview');
                    if(!m) return null;
                    return {name:(m.querySelector('.sp-name')||{}).textContent||'',
                            park:!!m.querySelector('.pk-panel')};}""")
                ck("③ 구장 정보 모달 열림", op is not None, "모달 없음")
                if op:
                    ck("③ 모달에 구장명", len(op["name"])>0, op["name"])
                    ck("③ 모달에 파크 상세", op["park"])
                pg.evaluate("()=>closeStadiumPreview()"); pg.wait_for_timeout(300)

                # ── ④ 덱 효과란 ──
                pg.evaluate("()=>{G.player.stadium='dome'; goScreen('deck'); updateTeamSetPanel();}")
                pg.wait_for_timeout(800)
                #  ⚠ v178 에서 효과란이 '수치줄 + 칩줄' 요약으로 바뀌었다.
                #    전량(2개 절 · 아이템 2종)은 [전체] 를 눌러야 나온다.
                #    회귀 감시 의도(구장 정보가 덱 화면에서 확인되는가)는 그대로 유지한다.
                sm = pg.evaluate("""()=>{const p=document.getElementById('team-set-panel');
                    return {strip:!!p.querySelector('.fx-strip'),
                            parkChip:!!p.querySelector('.fx-chip.park'),
                            chipTxt:(p.querySelector('.fx-chip.park')||{}).textContent||''};}""")
                ck("④ 요약에 구장 칩 노출", sm["strip"] and sm["parkChip"] and '돔' in sm["chipTxt"],
                   str(sm))
                pg.evaluate("()=>toggleFxAll()"); pg.wait_for_timeout(700)
                dk = pg.evaluate("""()=>{const w=document.querySelector('#s-deck .fx-wrap');
                    return {secs:[...w.querySelectorAll('.tset-sec')].map(e=>e.textContent),
                            items:w.querySelectorAll('.tset-i').length,
                            txt:w.textContent, pitcher:w.querySelectorAll('.tset-i.pitcher').length};}""")
                ck("④ 펼침 시 2개 절", dk["secs"]==['팀 세트 효과','적용 중인 효과'], str(dk["secs"]))
                ck("④ 펼침 시 아이템 2종(구장·AD카드)", dk["items"]==2, str(dk["items"]))
                ck("④ 구장 파크 요약 노출", '출루' in dk["txt"] and '돔' in dk["txt"], dk["txt"][:60])
                ck("④ 투수 친화 톤 반영", dk["pitcher"]==1, str(dk["pitcher"]))
                pg.evaluate("()=>toggleFxAll()"); pg.wait_for_timeout(500)

                # ── ⑥ 대전권 구매 ──
                pg.evaluate("()=>{G.player.tickets=1; G.player.points=5000; goScreen('lobby'); lobbyAdTicket();}")
                pg.wait_for_timeout(700)
                tb = pg.evaluate("""()=>{const m=document.getElementById('ticket-buy');
                    if(!m) return null; const pt=m.querySelector('.tb-opt.pt');
                    return {opts:m.querySelectorAll('.tb-opt').length,
                            ad:!!m.querySelector('.tb-opt.ad'),
                            ptOff:pt.classList.contains('off'),
                            h:Math.round(m.querySelector('.tb-opt').getBoundingClientRect().height),
                            txt:m.textContent};}""")
                ck("⑥ 충전 선택 2종", tb and tb["opts"]==2 and tb["ad"], str(tb))
                ck("⑥ 포인트 옵션 활성(5000P)", tb and not tb["ptOff"], str(tb))
                ck("⑥ 100P 표기", tb and '100' in tb["txt"], "")
                ck("⑥ 터치 타깃 ≥44px", tb and tb["h"]>=44, f'{tb and tb["h"]}px')
                before = pg.evaluate("()=>({t:G.player.tickets, p:G.player.points})")
                pg.evaluate("()=>ticketBuyPoints()"); pg.wait_for_timeout(700)
                after = pg.evaluate("()=>({t:G.player.tickets, p:G.player.points, modal:!!document.getElementById('ticket-buy')})")
                ck("⑥ 포인트 구매 반영", after["t"]==before["t"]+1 and after["p"]==before["p"]-100, f'{before}→{after}')
                ck("⑥ 구매 후 모달 종료", not after["modal"])
                # 포인트 부족
                pg.evaluate("()=>{G.player.points=30; G.player.tickets=1; lobbyAdTicket();}")
                pg.wait_for_timeout(600)
                po = pg.evaluate("""()=>{const p=document.querySelector('#ticket-buy .tb-opt.pt');
                    return {off:p.classList.contains('off'), dis:p.disabled, txt:p.textContent};}""")
                ck("⑥ 포인트 부족 시 비활성", po["off"] and po["dis"], str(po))
                ck("⑥ 부족분 안내", '부족' in po["txt"], po["txt"][:40])
                pg.evaluate("()=>closeTicketBuy()"); pg.wait_for_timeout(300)
                # 상한
                pg.evaluate("()=>{G.player.tickets=LB_TICKET_MAX; lobbyAdTicket();}")
                pg.wait_for_timeout(500)
                ck("⑥ 상한 도달 시 모달 미표시",
                   not pg.evaluate("()=>!!document.getElementById('ticket-buy')"))

                # ── ⑦ 홈인 보상 글로우 ──
                pg.evaluate("()=>openRewardModal('t','assets/icon-reward.png',[{label:'a',value:'b'}],'n')")
                pg.wait_for_timeout(700)
                gl = pg.evaluate("""()=>{const gs=[...document.querySelectorAll('#reward-modal .rwm-glow')];
                    const sp=[...document.querySelectorAll('#reward-modal .rwm-sp')];
                    const br=gs.map(g=>getComputedStyle(g).borderRadius);
                    const an=[...new Set(gs.map(g=>getComputedStyle(g).animationName))];
                    const du=[...new Set(gs.map(g=>getComputedStyle(g).animationDuration))];
                    const dist=sp.map(s=>parseFloat(getComputedStyle(s).getPropertyValue('--d')));
                    return {glows:gs.length, sparks:sp.length, anims:an, durs:du,
                            circle:br.filter(b=>b==='50%').length,
                            maxD:Math.max.apply(null,dist), minD:Math.min.apply(null,dist),
                            hasDr:sp.every(s=>getComputedStyle(s).getPropertyValue('--dr')!==''),
                            ovf:getComputedStyle(document.querySelector('#reward-modal .rwm-box')).overflow};}""")
                ck("⑦ 글로우 3겹", gl["glows"]==3, str(gl["glows"]))
                ck("⑦ 완전한 원 아님(부정형)", gl["circle"]==0, f'원형 {gl["circle"]}개')
                ck("⑦ 파동 애니메이션", set(gl["anims"])<={'v169Wave','v169Wave2'} and len(gl["anims"])>=2, str(gl["anims"]))
                ck("⑦ 주기 서로 다름(반복 인지 방지)", len(gl["durs"])>=3, str(gl["durs"]))
                ck("⑦ 파티클 30개", gl["sparks"]==30, str(gl["sparks"]))
                ck("⑦ 방사 거리 확대(≥70px)", gl["minD"]>=70 and gl["maxD"]>=140, f'{gl["minD"]}~{gl["maxD"]}px')
                ck("⑦ 곡선 궤적 변수", gl["hasDr"])
                ck("⑦ 파티클 잘림 방지", gl["ovf"]=="visible", gl["ovf"])
                pg.evaluate("()=>closeRewardModal()"); pg.wait_for_timeout(400)

            ck("JS 오류 0", len(errs)==0, str(errs[:2]))
            ctx.close()
        br.close()
    httpd.shutdown()
    print("\n".join("  ✅ "+n for n in notes))
    if fails:
        print("\n".join("  ❌ "+f for f in fails))
        print(f"\n═══ 통과 {len(notes)} / 실패 {len(fails)} ═══"); return 1
    print(f"\n═══ 전부 통과 ({len(notes)}항목) ═══"); return 0

if __name__ == "__main__":
    sys.exit(main())
