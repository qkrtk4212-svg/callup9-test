# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
import os,sys,threading,http.server,socketserver,functools,time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORT=8471
from playwright.sync_api import sync_playwright

# ⚠ v214: 단일 스레드 TCPServer 는 크롬이 여는 **병렬 연결**을 거절한다. 그 페이지는
#   일부 스크립트가 빠진 채 로드되고(실측: api.js 누락 → `Api is not defined`),
#   검증기는 그것을 제품 결함으로 오인한다. v201 이 _game_harness 에 넣은 것과 같은 조치다.
class _ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
h=functools.partial(Q,directory=ROOT)

httpd=_ThreadedTCPServer(("127.0.0.1",PORT),h)
threading.Thread(target=httpd.serve_forever,daemon=True).start(); time.sleep(0.4)
fails,notes=[],[]
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path=(__import__("os").environ.get("CHROME_BIN") or __import__("shutil").which("chromium") or __import__("shutil").which("google-chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"),args=["--no-sandbox"])
    for vname,vw,vh,dsr in [("mobile",430,932,2),("tablet",768,1024,2),("pc",1920,1080,1)]:
        ctx=br.new_context(viewport={"width":vw,"height":vh},device_scale_factor=dsr)
        pg=ctx.new_page(); errs=[]
        pg.on("pageerror",lambda e:errs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{PORT}/game.html",wait_until="load"); pg.wait_for_timeout(1400)
        pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};goScreen('lobby')}")
        pg.wait_for_timeout(800)
        def ck(n,c,d=""): (notes if c else fails).append(f"[{vname}] {n}"+(f" — {d}" if d and not c else ""))

        # ③ 로비 주간 트랙 — 현재 계약
        #  v227 [감사] 예전 ③(모바일 전용)은 로비 축약 트랙(#lb-wk-f/#lb-wk-dots)의 애니메이션 이름 4종과 구분점 좌표를 쟀다.
        #    그 트랙은 v226 에서 어느 폭에서도 그려지지 않는다 — <820 은 .lb-rw display:none !important
        #    (25-v216-keyvisual.css:189-191), ≥820 은 placeWeekly 가 display:none 으로 끈다(03-ui.js:776).
        #    그래서 좌표는 0 크기 사각형끼리 비교해 늘 통과했고, 애니메이션 이름은 숨은 노드에 CSS 규칙이 남아 있다는 것만
        #    증명했다 → 삭제(그 900ms 대기도 함께). 대신 현재 계약을 **세 폭 모두**에서 한 번 단언한다 — 로비가 막 뜬
        #    이 자리(위 800ms 대기)에서 읽으므로 추가 대기 0. 로비 미션 패널이 안 보이면 표본 0 → 실패.
        lw=pg.evaluate("""()=>{const ms=document.getElementById('lb-ms'), w=document.getElementById('lb-wk');
            return {scr:currentScreen(), msVis:!!(ms&&ms.offsetParent!==null&&ms.getBoundingClientRect().height>0),
                    wkDrawn:!!(w&&w.offsetParent!==null&&w.getBoundingClientRect().width>0)};}""")
        if lw["scr"]!="lobby" or not lw["msVis"]:
            fails.append(f"[{vname}] ③ 로비 미션 패널이 안 보여 주간 트랙 판정 불가(표본 0) — {lw}")
        else:
            ck("③ 주간 트랙은 로비에 그려지지 않는다 — v216 설계", not lw["wkDrawn"], str(lw))

        # ② 리더보드 헤더 정렬
        pg.evaluate("()=>goScreen('leaderboard')"); pg.wait_for_timeout(700)
        hd=pg.evaluate("""()=>{const h=document.querySelector('#s-leaderboard .hd');
            const u=h.querySelector('.uname'), sp=h.querySelector('.hd-spacer');
            const hr=h.getBoundingClientRect(), ur=u.getBoundingClientRect();
            const cH=hr.left+hr.width/2, cU=ur.left+ur.width/2;
            return {off:Math.round(Math.abs(cH-cU)), spacer:!!sp, w:Math.round(hr.width)};}""")
        ck("② 제목 가운데 정렬(오차 ≤20px)", hd["spacer"] and hd["off"]<=20, str(hd))

        # ⑤ 내 티어 스코프
        tools=pg.evaluate("()=>[...document.querySelectorAll('.lbd-tools button')].map(b=>b.textContent)")
        ck("⑤ 스코프 버튼 라벨 '내 티어'", any('내 티어' in t for t in tools) and not any('내 주변' in t for t in tools), str(tools))
        pg.evaluate("()=>setLbScope('tier')"); pg.wait_for_timeout(1000)
        tv=pg.evaluate("""()=>{const box=document.getElementById('lbd-scroll');
            if(!box) return null; const rows=[...box.querySelectorAll('.lbd-row')];
            const me=box.querySelector('.lbd-row.me');
            const tiers=[...new Set(rows.map(r=>r.dataset.t||''))];
            return {n:rows.length, hasMe:!!me, scrollable:box.scrollHeight>box.clientHeight+2,
                    scrollTop:Math.round(box.scrollTop),
                    meVisible: me ? (()=>{const b=box.getBoundingClientRect(),m=me.getBoundingClientRect();
                        return m.top>=b.top-1 && m.bottom<=b.bottom+1;})() : false,
                    clamped: (box.scrollTop<=1 || box.scrollTop>=box.scrollHeight-box.clientHeight-1),
                    centerOff: me ? (()=>{const b=box.getBoundingClientRect(),m=me.getBoundingClientRect();
                        return Math.round(Math.abs((m.top+m.height/2)-(b.top+b.height/2)));})() : -1,
                    hint:!!document.querySelector('.lbd-hint')};}""")
        ck("⑤ 내 티어 스크롤 박스", tv and tv["n"]>=10, str(tv))
        ck("⑤ 본인 포함", tv and tv["hasMe"], str(tv))
        ck("⑤ 스크롤 가능(티어 전원)", tv and tv["scrollable"], str(tv))
        #  본인이 티어 최상/최하위면 중앙 정렬이 물리적으로 불가능하다(스크롤 클램프).
        #  '보이는가'를 필수로, '중앙인가'는 클램프가 아닐 때만 요구한다.
        ck("⑤ 본인 행이 화면 안에 보임", tv and tv["meVisible"], str(tv))
        ck("⑤ 여유가 있으면 중앙 정렬",
           tv and (tv["clamped"] or tv["centerOff"]<=60), str(tv))
        ck("⑤ 스크롤 안내 문구", tv and tv["hint"])
        # 티어 중간에 위치시켜 중앙 정렬이 실제로 되는지 확인
        pg.evaluate("""async ()=>{
            const r=await Api.fetchLeaderboard('tier',{scope:'tier'});
            const rows=r.data.rows.filter(e=>!e.me).map(e=>e.value).sort((a,b)=>a-b);
            const mid=rows[Math.floor(rows.length/2)];
            G.player.points2=mid; updateTier();}""")
        pg.wait_for_timeout(300)
        pg.evaluate("()=>setLbScope('top')"); pg.wait_for_timeout(700)
        pg.evaluate("()=>setLbScope('tier')"); pg.wait_for_timeout(1100)
        mid=pg.evaluate("""()=>{const box=document.getElementById('lbd-scroll');
            const me=box&&box.querySelector('.lbd-row.me'); if(!box||!me) return null;
            const b=box.getBoundingClientRect(), m=me.getBoundingClientRect();
            return {off:Math.round(Math.abs((m.top+m.height/2)-(b.top+b.height/2))),
                    clamped:(box.scrollTop<=1||box.scrollTop>=box.scrollHeight-box.clientHeight-1),
                    vis:(m.top>=b.top-1&&m.bottom<=b.bottom+1)};}""")
        ck("⑤ 중간 순위일 때 중앙 정렬",
           mid and mid["vis"] and (mid["clamped"] or mid["off"]<=60), str(mid))

        same=pg.evaluate("""()=>document.querySelectorAll('#lbd-scroll .lbd-row').length""")
        tierOnly=pg.evaluate("""async ()=>{const r=await Api.fetchLeaderboard('tier',{scope:'tier'});
            return {all:r.data.rows.every(e=>e.tier===G.player.tier), n:r.data.rows.length,
                    tot:r.data.tierTotal};}""")
        ck("⑤ 전원이 내 티어", tierOnly["all"], str(tierOnly))
        ck("⑤ 목록 = 티어 총원", same==tierOnly["n"]==tierOnly["tot"], f'{same}/{tierOnly}')

        # ① 행 클릭 → 1군 덱
        pg.evaluate("()=>setLbScope('top')"); pg.wait_for_timeout(800)
        pg.evaluate("()=>document.querySelectorAll('#lb-body .lbd-row')[2].click()")
        pg.wait_for_timeout(900)
        ud=pg.evaluate("""()=>{const m=document.getElementById('user-deck'); if(!m) return null;
            return {name:(m.querySelector('.ud-h b')||{}).textContent||'',
                    cards:m.querySelectorAll('.ud-c').length,
                    filled:m.querySelectorAll('.ud-c:not(.empty)').length,
                    stats:m.querySelectorAll('.ud-st b').length,
                    secs:[...m.querySelectorAll('.ud-sec')].map(e=>e.textContent),
                    items:m.querySelectorAll('.ud-item').length,
                    park:!!m.querySelector('.park-tag'),
                    ovf:(()=>{const b=m.querySelector('.ud-box').getBoundingClientRect();
                          return b.width<=window.innerWidth&&b.height<=window.innerHeight;})()};}""")
        ck("① 유저 덱 모달 열림", ud is not None, "모달 없음")
        if ud:
            ck("① 카드 7슬롯(선발+불펜2+타자4)", ud["cards"]==7, str(ud["cards"]))
            ck("① 카드가 채워짐", ud["filled"]>=6, str(ud["filled"]))
            ck("① 스탯 표시", ud["stats"]>=7, str(ud["stats"]))
            #  v172 에서 모달이 확장됐다(적용 요소 2종 → 3종, 절 이름 변경,
            #  팀 세트 효과가 2장부터 표시). 여기서는 '핵심 골격이 있는가'까지만 본다.
            #  구성 완전성의 세부 검증은 verify_v172.py ② 항목이 담당한다.
            ck("① 적용 요소 2종 이상", ud["items"]>=2, str(ud["items"]))
            ck("① 구장 파크 배지", ud["park"])
            ck("① 절 구성(투수·타자 포함)", '투수' in ud["secs"] and '타자' in ud["secs"], str(ud["secs"]))
            ck("① 모달 화면 내 수용", ud["ovf"])
        pg.evaluate("()=>closeUserDeck()"); pg.wait_for_timeout(400)

        stv=False
        if vname=="pc":
            # ④ 주루상황도 애니메이션
            #  v227 [감사] 예전엔 모바일(430)에서만 돌았다. 그런데 단일 열(<820)에서는 #lb-route/#lb-stage 가
            #    display:none !important(25-v216-keyvisual.css:189-191, CHANGELOG_v216 '미션은 단일 열에서 한 줄 압축 카드')라
            #    아무도 보지 않는 숨은 마름모를 쟀다. 마름모가 실제로 보이는 2열(pc)로 옮긴다 — 검사 8종·대기는 그대로.
            #    .lb-flow 는 이 파일만 검사한다(검토: 삭제 금지·이동). 마름모가 안 보이면 표본 0 → 실패.
            pg.evaluate("()=>{goScreen('lobby');const d=lbDaily();d.att=true;d.battles=1;d.trains=0;d.claimed=false;LB.render();}")
            pg.wait_for_timeout(900)
            stv=pg.evaluate("()=>{const s=document.getElementById('lb-stage');const r=s?s.getBoundingClientRect():null;return !!(s&&s.offsetParent!==null&&r.width>0&&r.height>0);}")
            if not stv:
                fails.append(f"[{vname}] ④ 주루상황도(#lb-stage)가 2열에서 안 보여 검사 불가(표본 0)")
        if stv:
            da=pg.evaluate("""()=>{const on=[1,2,3,4].filter(i=>document.getElementById('lb-seg'+i).classList.contains('on'));
                const flows=[...document.querySelectorAll('#lb-stage .lb-flow')];
                const bs=document.querySelector('#s-lobby .lb-bs.on rect');
                const nb=document.querySelector('#s-lobby .lb-node.on b');
                return {segOn:on, flows:flows.length,
                        flowIds:flows.map(f=>f.id),
                        flowAnim:flows[0]?getComputedStyle(flows[0]).animationName:'none',
                        dSame:flows[0]?flows[0].getAttribute('d')===document.getElementById('lb-seg'+on[0]).getAttribute('d'):false,
                        baseAnim:bs?getComputedStyle(bs).animationName:'none',
                        tagAnim:nb?getComputedStyle(nb).animationName:'none',
                        allOn:document.getElementById('lb-stage').classList.contains('all-on')};}""")
            ck("④ 켜진 선분 수 = 흐름 오버레이 수", len(da["segOn"])==da["flows"] and da["flows"]>=1, str(da))
            ck("④ 흐름 애니메이션", da["flowAnim"]=="v170Flow", str(da))
            ck("④ 오버레이 경로가 원본과 동일", da["dSame"], str(da))
            ck("④ 완료 베이스 지속 발광", da["baseAnim"]=="v170BaseGlow", str(da))
            ck("④ 완료 뱃지 맥동", da["tagAnim"]=="v170DoneTag", str(da))
            # 전부 달성 → 4변 + all-on
            pg.evaluate("()=>{const d=lbDaily();d.att=true;d.battles=3;d.trains=1;LB.render();}")
            pg.wait_for_timeout(900)
            da2=pg.evaluate("""()=>({flows:document.querySelectorAll('#lb-stage .lb-flow').length,
                allOn:document.getElementById('lb-stage').classList.contains('all-on'),
                dur:(()=>{const f=document.querySelector('#lb-stage .lb-flow');
                     return f?getComputedStyle(f).animationDuration:'0s';})()})""")
            ck("④ 전부 달성 시 4변 흐름", da2["flows"]==4, str(da2))
            ck("④ 완주 시 흐름 가속", da2["allOn"] and da2["dur"]=="1.1s", str(da2))
            # 미달성으로 되돌리면 오버레이 제거
            pg.evaluate("()=>{const d=lbDaily();d.att=false;d.battles=0;d.trains=0;LB.render();}")
            pg.wait_for_timeout(800)
            ck("④ 해제 시 오버레이 제거",
               pg.evaluate("()=>document.querySelectorAll('#lb-stage .lb-flow').length")==0)

        if vname=="mobile":
            # ⑥ 게이트웨이
            #  v227 [감사] 예전엔 앞선 ③④ 가 로비를 띄워 둔 상태에서 시작했다. ③④ 가 빠지고(③ 은 위로, ④ 는 pc 로)
            #    여기 오기 직전 화면은 리더보드다 — 같은 시작 상태가 되도록 로비를 직접 띄운다(아래 1200ms 대기 그대로).
            #  ※ '로비 퀵아이콘 내 순위'·'직결' 은 menu_hero A9 와 겹친다(감사) — 같은 evaluate 라 시간 이득이 없어 남긴다.
            pg.evaluate("()=>{goScreen('lobby'); G.player.title='none'; G.player.points2=820; updateTier(); LB.render();}")
            pg.wait_for_timeout(1200)
            #  v217: 메뉴 타일(.lb-c4)은 없어졌다 — 리더보드 직결 입구는 비주얼 우상단 퀵아이콘(.lb-qk[data-go=leaderboard]).
            gw=pg.evaluate("""()=>{const tile=document.querySelector('#s-lobby .lb-qk[data-go="leaderboard"]');
                const tr=document.getElementById('lb-tier'), rk=document.getElementById('lb-tier-rk');
                const nav=[...document.querySelectorAll('#global-nav button[data-nav]')].map(b=>b.dataset.nav);
                return {tileName:tile?((tile.querySelector('span')||{}).textContent||''):'',
                        tileGo:tile?tile.getAttribute('onclick'):null,
                        navHasRecords:nav.indexOf('records')>=0,
                        rkText:rk?rk.textContent:'', rkShown:rk?!rk.hidden:false,
                        clickable:tr.classList.contains('clickable')};}""")
            ck("⑥ 로비 퀵아이콘 '내 순위'", gw["tileName"]=='내 순위', gw["tileName"])   # v225 [사용자 지시] "메인의 리더보드 아이콘명도 내 순위로 변경"
            ck("⑥ 퀵아이콘이 리더보드로 직결", "leaderboard" in (gw["tileGo"] or ""), str(gw["tileGo"]))
            ck("⑥ 하단바 기록실 유지", gw["navHasRecords"])
            ck("⑥ 티어 옆 순위 배지", gw["rkShown"] and gw["rkText"].endswith('위'), str(gw))
            ck("⑥ 티어 캡슐 클릭 가능", gw["clickable"])
            pg.evaluate("()=>document.getElementById('lb-tier').click()"); pg.wait_for_timeout(1100)
            jump=pg.evaluate("""()=>({scr:currentScreen(),
                scope:(typeof _lbScope!=='undefined')?_lbScope:null,
                me:!!document.querySelector('#lbd-scroll .lbd-row.me')})""")
            ck("⑥ 클릭 시 리더보드 내 티어로 이동",
               jump["scr"]=="leaderboard" and jump["scope"]=="tier" and jump["me"], str(jump))
            # 칭호 장착 시에는 배지·클릭 없음
            pg.evaluate("()=>{G.player.wins=60; G.player.title='win50'; goScreen('lobby'); LB.render();}")
            pg.wait_for_timeout(900)
            tt=pg.evaluate("""()=>{const tr=document.getElementById('lb-tier');
                return {txt:tr.textContent.trim(), clickable:tr.classList.contains('clickable'),
                        rk:!!document.getElementById('lb-tier-rk')};}""")
            ck("⑥ 칭호 장착 시 칭호 표시", tt["txt"]=='에이스', str(tt))
            ck("⑥ 칭호 장착 시 순위 배지 없음", not tt["rk"] and not tt["clickable"], str(tt))

        ck("JS 오류 0", len(errs)==0, str(errs[:2]))
        ctx.close()
    br.close()
httpd.shutdown()
print("\n".join("  ✅ "+n for n in notes))
if fails:
    print("\n".join("  ❌ "+f for f in fails)); print(f"\n═══ 통과 {len(notes)} / 실패 {len(fails)} ═══")
else: print(f"\n═══ 전부 통과 ({len(notes)}항목) ═══")
#  v222 [검토]: 이 파일은 실패를 찍기만 하고 종료코드 0 으로 끝났다 — `npm test` 의 && 체인이 실패를 못 봤다(v168·v170·v172·v173·v175 공통).
import sys as _sys_exit
_sys_exit.exit(1 if fails else 0)
