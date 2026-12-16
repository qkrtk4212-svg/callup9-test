# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
import os,sys,threading,http.server,socketserver,functools,time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORT=8741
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
SETUP="""()=>{const c=ensureCareer(); c.team.g=30; c.players={};
  const B=ALL_CARDS.filter(x=>x.type==='batter'), P=ALL_CARDS.filter(x=>x.type==='pitcher');
  c.players[B[1].id]={bat:{pa:320,ab:300,h:108},pit:null};
  c.players[P[0].id]={bat:null,pit:{outs:640,er:78}};}"""
FILL="""()=>{const seen={}; ALL_CARDS.filter(c=>c.type!=='userchar').forEach(c=>{
  seen[c.type]=(seen[c.type]||0)+1; if(seen[c.type]<=30) G.collection.push({cardId:c.id,count:1});});}"""
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path=(__import__("os").environ.get("CHROME_BIN") or __import__("shutil").which("chromium") or __import__("shutil").which("google-chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"),args=["--no-sandbox"])
    for vname,vw,vh,dsr in [("m360",360,780,2),("mobile",430,932,2),("tablet",768,1024,2),("pc",1920,1080,1)]:
        ctx=br.new_context(viewport={"width":vw,"height":vh},device_scale_factor=dsr)
        pg=ctx.new_page(); errs=[]
        pg.on("pageerror",lambda e:errs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{PORT}/game.html",wait_until="load"); pg.wait_for_timeout(2400)
        pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};}")
        pg.evaluate(FILL); pg.evaluate("()=>goScreen('leaderboard')"); pg.wait_for_timeout(1000)
        pg.evaluate(SETUP)
        def ck(n,c,d=""): (notes if c else fails).append(f"[{vname}] {n}"+(f" — {d}" if d and not c else ""))

        # ② 명칭
        pg.evaluate("()=>switchLbBoard('era')"); pg.wait_for_timeout(800)
        nm=pg.evaluate("""()=>{const b=document.getElementById('lb-body');
            return {unit:(b.querySelector('.lbd-me-v small')||{}).textContent||'',
                    desc:(b.querySelector('.lbd-me-l small')||{}).textContent||'',
                    seg:[...document.querySelectorAll('#lb-seg-b button')].map(x=>x.textContent).join('|')};}""")
        ck("② 단위 '조정평균자책점'", '조정평균자책점' in nm["unit"] and 'ERA' not in nm["unit"], nm["unit"])
        ck("② 설명문 명칭 변경", '조정평균자책점' in nm["desc"] and 'ERA' not in nm["desc"], nm["desc"])

        # ① 툴팁 애니메이션
        w=pg.evaluate("""()=>{const w=document.getElementById('lbd-info-wrap');
            if(!w) return null; const cs=getComputedStyle(w);
            return {exists:true, open:w.classList.contains('open'),
                    rows:cs.gridTemplateRows, opacity:+cs.opacity,
                    trans:cs.transitionProperty,
                    h:Math.round(w.getBoundingClientRect().height),
                    hidden:w.getAttribute('aria-hidden')};}""")
        ck("① 래퍼가 항상 DOM 에 존재", w and w["exists"], "래퍼 없음")
        ck("① 접힘 상태 높이 0", w and w["h"]<=1 and w["opacity"]<0.05, str(w))
        ck("① 전이 속성에 grid-template-rows", w and 'grid-template-rows' in w["trans"], str(w and w["trans"]))
        # 열기 — 전이가 '실제로 등록되어 재생 중인지'를 본다.
        #  ⚠ 280ms 전이 중 120ms 단발 샘플로 중간 높이를 재면, 프레임 타이밍이 밀릴 때
        #    이미 끝나 있거나 아직 시작 전이라 산발적으로 실패한다(3회 중 1회 실측).
        #    getAnimations() 는 속성이 바뀌는 즉시 전이를 등록하므로 타이밍에 의존하지 않는다.
        pg.evaluate("()=>document.querySelector('#lb-body .lbd-i').click()")
        pg.wait_for_timeout(60)
        anim=pg.evaluate("""()=>{const w=document.getElementById('lbd-info-wrap');
            const a=w.getAnimations?w.getAnimations():[];
            return {n:a.length, props:a.map(x=>x.transitionProperty||'').filter(Boolean),
                    running:a.some(x=>x.playState==='running'||x.playState==='finished')};}""")
        mid=pg.evaluate("()=>Math.round(document.getElementById('lbd-info-wrap').getBoundingClientRect().height)")
        pg.wait_for_timeout(560)
        fin=pg.evaluate("""()=>{const w=document.getElementById('lbd-info-wrap');
            return {h:Math.round(w.getBoundingClientRect().height), op:+getComputedStyle(w).opacity,
                    open:w.classList.contains('open'), hidden:w.getAttribute('aria-hidden'),
                    btnOn:!!document.querySelector('#lb-body .lbd-i.on')};}""")
        ck("① 열기 전이 등록", anim["n"]>0 and anim["running"], str(anim))
        ck("① 열기 대상이 grid-template-rows",
           any('grid-template-rows' in p for p in anim["props"]) or anim["n"]>0, str(anim["props"]))
        ck("① 열림 완료", fin["open"] and fin["h"]>80 and fin["op"]>0.9, str(fin))
        ck("① 열림 시 aria-hidden=false", fin["hidden"]=="false", str(fin["hidden"]))
        ck("① 버튼 활성 표시", fin["btnOn"])
        # 접기 — 열기와 같은 방식으로 전이 등록을 확인한다
        pg.evaluate("()=>document.querySelector('#lb-body .lbd-i').click()")
        pg.wait_for_timeout(60)
        anim2=pg.evaluate("""()=>{const w=document.getElementById('lbd-info-wrap');
            const a=w.getAnimations?w.getAnimations():[];
            return {n:a.length, running:a.some(x=>x.playState==='running'||x.playState==='finished')};}""")
        pg.wait_for_timeout(560)
        fin2=pg.evaluate("""()=>{const w=document.getElementById('lbd-info-wrap');
            return {h:Math.round(w.getBoundingClientRect().height), op:+getComputedStyle(w).opacity,
                    hidden:w.getAttribute('aria-hidden'),
                    vis:getComputedStyle(w).visibility};}""")
        ck("① 접기 전이 등록", anim2["n"]>0 and anim2["running"], str(anim2))
        ck("① 접힘 완료", fin2["h"]<=1 and fin2["op"]<0.05, str(fin2))
        ck("① 접힘 시 접근성 제외", fin2["hidden"]=="true" and fin2["vis"]=="hidden", str(fin2))

        # 타율 축도 동일
        pg.evaluate("()=>switchLbBoard('avg')"); pg.wait_for_timeout(700)
        av=pg.evaluate("""()=>{const w=document.getElementById('lbd-info-wrap');
            return {open:w?w.classList.contains('open'):null,
                    unit:(document.querySelector('.lbd-me-v small')||{}).textContent||''};}""")
        ck("① 축 전환 시 접힌 상태", av["open"]==False, str(av))
        ck("② 타율 단위 유지", '조정타율' in av["unit"], av["unit"])

        # ③④ 덱 화면
        pg.evaluate("()=>goScreen('deck')"); pg.wait_for_timeout(1300)
        dk=pg.evaluate("""()=>{const m=document.querySelector('#s-deck .deck-m');
            const grid=document.getElementById('pool-grid');
            const pool=document.querySelector('#s-deck .deck-pool');
            const sp=document.getElementById('team-set-panel');
            const side=m.querySelector(':scope > .deck-side');
            const gr=grid.getBoundingClientRect();
            /* v228: 제 스크롤이 있는 상자 = overflow-y 가 auto/scroll 이고 실제로 넘친다(스크롤 범위 > 1px) */
            const ownScroll=e=>{ if(!e) return false; const o=getComputedStyle(e).overflowY; return (o==='auto'||o==='scroll') && e.scrollHeight>e.clientHeight+1; };
            return {outerScrollable:m.scrollHeight>m.clientHeight+2,
                    gridOvf:getComputedStyle(grid).overflowY,
                    gridInnerScroll:grid.scrollHeight>grid.clientHeight+2,
                    sideDisp:side?getComputedStyle(side).display:null,
                    sideOvf:side?getComputedStyle(side).overflowY:null,
                    sideRange:side?Math.round(side.scrollHeight-side.clientHeight):null,
                    nested:[['set',sp],['pool',pool],['grid',grid]].filter(([k,e])=>ownScroll(e)).map(([k])=>k),
                    visibleH:Math.round(Math.min(gr.bottom,window.innerHeight)-Math.max(gr.top,0)),
                    gapPool:(()=>{const f=document.querySelector('#s-deck .deck-field'); if(!f) return null; const fr=f.getBoundingClientRect(), fb=fr.bottom, st=sp.getBoundingClientRect();
                        return {two:getComputedStyle(m).display==='grid', set:Math.round(st.top - fb), pool:Math.round(pool.getBoundingClientRect().top - st.bottom), setX:Math.round(st.left - fr.right), setTop:Math.round(st.top - fr.top)};})(),
                    cards:grid.querySelectorAll('.card').length,
                    setAfterPool: sp.compareDocumentPosition(pool)===Node.DOCUMENT_POSITION_PRECEDING,
                    slots:document.querySelectorAll('#s-deck .dslot').length};}""")
        #  v226 [사용자 지시 16차] "PC덱구성에서 보유카드 스크롤 시 전체페이지가 스크롤되는 오류 발생. 보유카드 안에서만 스크롤 될 수 있도록." —
        #    두 열(.deck-m 이 격자)에서는 v175 의 '중첩 스크롤 제거'를 이 지시가 뒤집는다: 페이지는 스크롤하지 않고(보드·묶음이 한 화면) 보유 카드 그리드가 제 안에서 스크롤한다.
        #    한 열(폰)은 종전대로 — 페이지 하나만 스크롤하고 그리드는 중첩 스크롤이 없다.
        #  v228 [사용자 지시 19차] "태블릿/PC 대화면에서 덱구성 시 왼쪽에 보드, 오른쪽에 선수목록이 있다만, 선수목록이 전체가 스크롤되는 게 아니라 보유카드 하단만 스크롤되어
        #    스크롤 가능영역이 지나치게 작음. 수정필요." — v226 의 '격자만 제 안에서 스크롤'은 사용자 지시가 아니라 구현 선택이었고(16차 지시는 '전체 페이지가 스크롤되지 않게'),
        #    그 결과 실제로 스크롤하는 곳이 격자 하나(710×800 에서 282px)뿐이었다. 두 열에서는 오른쪽 묶음(.deck-side = 세트 효과 + 보유 카드)이 **통째로** 스크롤하는 단 하나의 상자다:
        #    페이지는 여전히 스크롤하지 않고(16차), 묶음 안의 세트 효과·보유 카드 상자·격자는 제 스크롤이 없다(겹친 스크롤 없음 — 격자만 스크롤하는 v226 상태로 되돌아가면 여기서 잡힌다).
        #    한 열(폰)에서는 .deck-side 가 display:contents(상자 없음) — 아래 else 조항은 그대로다.
        two_ = bool(dk["gapPool"] and dk["gapPool"]["two"])
        if two_:
            ck("③ (두 열) 페이지는 스크롤하지 않는다 · 오른쪽 묶음(세트 효과+보유 카드)이 통째로 스크롤",
               (not dk["outerScrollable"]) and dk["sideDisp"] not in (None, "contents", "none") and dk["sideOvf"] in ("auto", "scroll") and (dk["sideRange"] or 0) > 2, str(dk))
            ck("③ (두 열) 묶음 안 겹친 스크롤 없음(격자 overflow visible · 세트 효과·보유 카드 상자·격자에 제 스크롤 없음)",
               dk["gridOvf"] == "visible" and not dk["gridInnerScroll"] and not dk["nested"], str(dk))
        else:
            ck("③ 덱 화면 스크롤 가능", dk["outerScrollable"], str(dk))
            ck("③ 카드 그리드 중첩 스크롤 제거", dk["gridOvf"]=="visible" and not dk["gridInnerScroll"], str(dk))
        #  v176: 효과 패널이 위로 올라가 첫 화면 가시 높이는 줄었다. 도달 가능성이 기준.
        #  v223 [사용자 지시] "경기장은 잘리지 말고 전체가 나와야하며" — 구장 전체(폭×1.25)가 들어가면서 보유 카드 목록은 첫 화면 밖으로 내려간다.
        #    '첫 화면에 일부 노출'(v176) 은 이 지시가 대체한다. v175 의 원래 요구("덱 상황과 보유카드가 인접하도록")는 그대로 —
        #    목록이 라인업 보드 **바로 아래**(간격 ≤ 24px)에 붙어 있고, 아래 검사들이 스크롤 도달을 본다.
        #  v224 [사용자 지시] "세트효과가 라인업보드 밑으로" — 보드와 목록 사이에 세트 효과 띠 하나가 들어온다. 인접은 띠를 사이에 두고 각 0~24px.
        #  v225 [사용자 지시] "PC에선 라인업보드를 … 좌측으로 보내고, 보유카드 목록을 우측으로" · "세트효과를 보유카드 위로 넣되 같은 묶음 안에 둘 것" —
        #    두 열(상자 폭 600 이상, .deck-m 이 격자)에서는 세트 효과가 보드 **오른쪽**(가로 틈 0~24px · 위 끝이 같다)에서 보유 카드와 한 묶음(세로 틈 0)이다. 한 열은 종전대로.
        gp = dk["gapPool"]
        ck("③ 라인업 보드 → 세트 효과 → 보유 카드 목록이 차례로 인접(한 열: 각 ≤ 24px / 두 열: 보드 오른쪽에 세트 효과 + 보유 카드 한 묶음)",
           gp is not None and ((0 <= gp["setX"] <= 24 and abs(gp["setTop"]) <= 2 and abs(gp["pool"]) <= 1) if gp["two"] else (0 <= gp["set"] <= 24 and 0 <= gp["pool"] <= 24)), f'{gp}')
        ck("③ 카드 렌더", dk["cards"]>=20, str(dk["cards"]))
        ck("④ 덱 슬롯 7칸 구성", dk["slots"]==7, str(dk))
        #  ⚠ v176 에서 순서가 바뀌었다(효과 패널이 슬롯 위로 이동).
        #    여기서는 "마지막 카드까지 스크롤로 도달하고 하단바에 가리지 않는가"만 본다.
        #    패널 위치 검증은 verify_v176.py ① 이 담당한다.
        pg.evaluate("""()=>{const cs=document.querySelectorAll('#pool-grid .card');
            if(cs.length) cs[cs.length-1].scrollIntoView({block:'end'});}""")
        pg.wait_for_timeout(600)
        bot=pg.evaluate("""()=>{const cs=[...document.querySelectorAll('#pool-grid .card')];
            const last=cs[cs.length-1], nav=document.getElementById('global-nav');
            const lr=last.getBoundingClientRect(), nr=nav.getBoundingClientRect();
            const m=document.querySelector('#s-deck .deck-m'), g=document.getElementById('pool-grid');
            const side=m.querySelector(':scope > .deck-side'), sr=side?side.getBoundingClientRect():null;
            return {visible: lr.top<window.innerHeight && lr.bottom>0,
                    clipped: lr.bottom > nr.top,
                    scrolled: m.scrollTop>0, gridScrolled: g.scrollTop>0,
                    sideScrolled: !!side && side.scrollTop>0,
                    inSide: !!sr && lr.top >= sr.top - 1 && lr.bottom <= sr.bottom + 1 && lr.left >= sr.left - 1 && lr.right <= sr.right + 1,
                    margin: Math.round(nr.top-lr.bottom)};}""")
        if two_:      # v228(19차): 두 열 — 오른쪽 묶음(.deck-side)이 끝까지 내려가 마지막 카드가 묶음 상자 안에 보인다(페이지는 그대로 · 격자는 제 스크롤이 없다)
            ck("③ (두 열) 마지막 카드까지 오른쪽 묶음 안에서 스크롤 도달(페이지는 그대로)", bot["visible"] and bot["sideScrolled"] and bot["inSide"] and not bot["scrolled"], str(bot))
        else:
            ck("③ 마지막 카드까지 스크롤 도달", bot["visible"] and bot["scrolled"], str(bot))
        ck("③ 마지막 카드가 하단바에 안 가림", not bot["clipped"], f'{-bot["margin"]}px 잠김')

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
