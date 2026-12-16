# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
import os,sys,threading,http.server,socketserver,functools,time
from playwright.sync_api import sync_playwright

# ⚠ v214: 단일 스레드 TCPServer 는 크롬이 여는 **병렬 연결**을 거절한다. 그 페이지는
#   일부 스크립트가 빠진 채 로드되고(실측: api.js 누락 → `Api is not defined`),
#   검증기는 그것을 제품 결함으로 오인한다. v201 이 _game_harness 에 넣은 것과 같은 조치다.
class _ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
h=functools.partial(Q,directory=ROOT)

httpd=_ThreadedTCPServer(("127.0.0.1",8411),h)
threading.Thread(target=httpd.serve_forever,daemon=True).start(); time.sleep(0.4)
fails,notes=[],[]
def ck(n,c,d=""): (notes if c else fails).append(n+(f" — {d}" if d and not c else ""))
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path=(__import__("os").environ.get("CHROME_BIN") or __import__("shutil").which("chromium") or __import__("shutil").which("google-chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"),args=["--no-sandbox"])
    ctx=br.new_context(viewport={"width":430,"height":932},device_scale_factor=2)
    pg=ctx.new_page(); errs=[]
    pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.goto("http://127.0.0.1:8411/game.html",wait_until="load"); pg.wait_for_timeout(1400)
    pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};goScreen('lobby')}"); pg.wait_for_timeout(800)

    # ── ① 주간 진행 표시 ──
    #  v227 [감사] 예전 ① 은 로비 패널 안 축약 트랙(#lb-wk-track/#lb-wk-dots)의 **좌표**를 쟀다. 그 트랙은 v226 에서
    #    어느 폭에서도 그려지지 않는다 — <820 은 .lb-rw display:none !important(25-v216-keyvisual.css:189-191),
    #    ≥820 은 placeWeekly 가 display:none 으로 끄고 #lb-wk-host 에 전체 UI 를 그린다(03-ui.js:776).
    #    그래서 '구분점 좌표 오차'(×5)·'채움 정렬'·'채움 100%' 는 0 크기 사각형끼리 비교해 늘 통과했고, '채움 숨김' 도
    #    숨은 노드의 속성이었다 → 삭제(그 대기 5×900 + 700ms 도 함께).
    #    대신 (a) 현재 계약 '주간 트랙은 로비에 그려지지 않는다' 를 직접 단언하고,
    #    (b) 진행·상태 **논리**(weeklyProgress/weeklyCellState — 보이는 그리드도 같은 함수로 그린다, 03-ui.js:1654)는
    #        실제로 보이는 미션 화면 주간 그리드(#ms-wk-grid)로 재조준한다. renderMissionScreen 은 동기라 대기가 없다.
    lw=pg.evaluate("""()=>{const ms=document.getElementById('lb-ms'), w=document.getElementById('lb-wk');
        return {scr:currentScreen(), msVis:!!(ms&&ms.offsetParent!==null&&ms.getBoundingClientRect().height>0),
                wkDrawn:!!(w&&w.offsetParent!==null&&w.getBoundingClientRect().width>0)};}""")
    if lw["scr"]!="lobby" or not lw["msVis"]:
        fails.append(f"① 로비 미션 패널이 안 보여 주간 트랙 판정 불가(표본 0) — {lw}")
    else:
        ck("① 주간 트랙은 로비에 그려지지 않는다 — v216 설계", not lw["wkDrawn"], str(lw))
    pg.evaluate("()=>{goScreen('mission');switchMissionTab('weekly');}")
    WK=("""([day,today])=>{G.weekly={date:today?lbToday():null,day:day,cycle:1}; renderMissionScreen();
          const cs=[...document.querySelectorAll('#ms-wk-grid .wk-cell')], hd=document.querySelector('#ms-body .ms-head span');
          return {n:cs.length, vis:cs.length>0&&cs[0].offsetParent!==null,
                  states:cs.map(c=>['done','next','wait','lock'].find(s=>c.classList.contains(s))||'?'),
                  prog:hd?hd.textContent.trim():null};}""")
    def wk(day,today=False):
        r=pg.evaluate(WK,[day,today])
        if not (r["n"]==7 and r["vis"]):
            fails.append(f"① day={day} 미션 화면 주간 그리드가 안 보여 판정 불가(표본 0) — {r}")
            return None
        return r
    #  day=7 은 '오늘 7칸째를 받은 직후'를 재현해야 한다(date=오늘 → 오늘은 더 못 받음)
    r=wk(0)
    if r:
        ck("① day=0 진행 0/7", r["prog"]=="0 / 7", r["prog"])
        ck("① day=0 첫 칸이 next", r["states"][0]=="next", str(r["states"]))
    r=wk(3)
    if r:
        ck("① day=3 상태", r["states"]==["done"]*3+["next"]+["lock"]*3, str(r["states"]))
    r=wk(7,True)
    if r:
        ck("① day=7 진행 7/7", r["prog"]=="7 / 7", r["prog"])
        ck("① day=7 전 칸 완료(모순 해소)", r["states"]==["done"]*7, str(r["states"]))
    # 날이 바뀌면 새 주기로
    nc=wk(7)
    if nc:
        ck("① 완주+수령가능 → 새 주기 0/7", nc["prog"]=="0 / 7" and nc["states"][0]=="next", str(nc))
    pg.evaluate("()=>goScreen('lobby')")    # ②③ 은 로비 미션 패널을 본다

    # ── ② 붉은 점 좌측 ──
    pg.evaluate("()=>{const d=lbDaily();d.att=true;d.battles=3;d.trains=1;d.claimed=false;LB.render();}")
    pg.wait_for_timeout(500)
    d2=pg.evaluate("""()=>{const g=document.querySelector('.lb-ms-go'), dot=document.getElementById('lb-ms-dot');
      if(!dot||dot.hidden) return null; const gr=g.getBoundingClientRect(), dr=dot.getBoundingClientRect();
      const txt=g.childNodes[g.childNodes.length-1];
      const rng=document.createRange(); rng.selectNodeContents(g);
      return {dotLeft:+(dr.left-gr.left).toFixed(1), dotRight:+dr.right.toFixed(1),
              gLeft:+gr.left.toFixed(1), first:g.firstElementChild? g.firstElementChild.id : null};}""")
    ck("② 알림 점이 '전체 보기' 왼편", d2 and d2["first"]=="lb-ms-dot" and d2["dotLeft"]<=2, str(d2))

    # ── ③ 데일리 초록선: 인접 둘 다 완료 ──
    def segs(): return pg.evaluate("()=>[1,2,3,4].map(i=>document.getElementById('lb-seg'+i).classList.contains('on'))")
    # 스크린샷 상황 재현: 출석체크(i0)·카드강화(i2) 완료, 대전1회(i1)·대전3회(i3) 미달성
    pg.evaluate("()=>{const d=lbDaily();d.att=true;d.trains=1;d.battles=0;d.claimed=false;LB.render();}")
    pg.wait_for_timeout(600)
    s1=segs()
    ck("③ 비인접 완료 시 초록선 없음", s1==[False]*4, f'seg={s1}')
    # 전부 완료 → 4변 모두
    pg.evaluate("()=>{const d=lbDaily();d.att=true;d.trains=1;d.battles=3;LB.render();}")
    pg.wait_for_timeout(700)
    s2=segs()
    ck("③ 전부 완료 시 4변 연결", s2==[True]*4, f'seg={s2}')
    # 출석체크(i0)+대전1회(i1)만 → seg2 만
    pg.evaluate("()=>{const d=lbDaily();d.att=true;d.battles=1;d.trains=0;LB.render();}")
    pg.wait_for_timeout(700)
    s3=segs()
    ck("③ 인접 2개 완료 시 그 변만 연결", s3==[False,True,False,False], f'seg={s3}')

    # ── ④ 주간 광고 후 복귀 ──
    pg.evaluate("()=>{G.weekly={date:null,day:0,cycle:1};goScreen('mission');switchMissionTab('weekly');}")
    pg.wait_for_timeout(700)
    ck("④ 미션 화면 진입", pg.evaluate("()=>currentScreen()")=="mission")
    pg.evaluate("()=>document.getElementById('ms-wk-btn').click()")
    pg.wait_for_timeout(600)
    ck("④ 광고 화면 전환됨", pg.evaluate("()=>currentScreen()")=="ad", pg.evaluate("()=>currentScreen()"))
    pg.wait_for_timeout(4200)   # 광고 3초 + 연출
    after=pg.evaluate("()=>({scr:currentScreen(), modal:!!document.getElementById('reward-modal'), day:G.weekly.day})")
    ck("④ 광고 후 미션 화면 복귀", after["scr"]=="mission", str(after))
    ck("④ 보상 모달 표시", after["modal"], str(after))
    ck("④ 주간 진행 +1", after["day"]==1, str(after))
    pg.evaluate("()=>closeRewardModal()"); pg.wait_for_timeout(400)

    # ── ⑤ 덱 세트효과 위치 ──
    pg.evaluate("()=>goScreen('deck')"); pg.wait_for_timeout(800)
    d5=pg.evaluate("""()=>{const sp=document.getElementById('team-set-panel'),
        bats=document.querySelector('.deck-slots-b'), pool=document.querySelector('.deck-pool');
      if(!sp||!bats||!pool) return null;
      return {afterBatters: sp.compareDocumentPosition(bats)===Node.DOCUMENT_POSITION_PRECEDING,
              beforePool: sp.compareDocumentPosition(pool)===Node.DOCUMENT_POSITION_FOLLOWING,
              parentSame: sp.parentElement===pool.parentElement};}""")
    #  ⚠ v176 에서 순서가 '덱 목록 → 효과 → 슬롯 → 보유카드' 로 바뀌었다.
    #    효과 패널은 이제 슬롯보다 **앞**에 온다. 위치 검증은 verify_v176.py ① 담당.
    ck("⑤ 세트효과가 보유카드 목록보다 앞", d5 and d5["beforePool"], str(d5))
    #  ⚠ v175 에서 요구사항이 바뀌었다. 세트/아이템 효과는 보유 카드 목록 **아래**로 이동했다
    #    ("덱 상황과 보유카드가 인접하도록"). 위치 검증은 verify_v175.py ④ 가 담당한다.
    #    여기서는 '덱 슬롯과 같은 컨테이너 안에 있는가'만 남긴다.
    ck("⑤ 세트효과가 덱 화면 본문 안", d5 and d5["parentSame"], str(d5))

    # ── ⑥ 도감 구단 캡슐 ──
    pg.evaluate("""()=>{ // 신규 프로필은 보유 카드 0장 → 도감에 타일이 없다. 구단별로 채운다.
        //  G.collection 은 {cardId,count} 형태다(전체 카드 객체가 아니다).
        const seen={};
        ALL_CARDS.filter(c=>c.team && c.type!=='userchar').forEach(c=>{
          seen[c.team]=(seen[c.team]||0)+1;
          if(seen[c.team]<=3 && !G.collection.some(x=>x.cardId===c.id))
            G.collection.push({cardId:c.id, count:1});
        });
        goScreen('col'); }""")
    pg.wait_for_timeout(1200)
    #  v222 [사용자 지시] 구단 캡슐(글자) → 키트 구단 아이콘(.cd-club, 우하단). 위치·크기·등급 배지 없음·구단 구분은
    #  **gres_cards K2/K3/K5 가 대조(GRES_NEGCTRL=10/11/13/8)와 함께 소유**한다 — 여기에 대조 없는 사본을 두지 않는다(검토).
    #  이 절에는 v168 의 원래 계약 두 개만 남긴다: 구단 표식이 그려진다 · 옛 4px 띠지가 없다.
    d6=pg.evaluate("""()=>{const caps=[...document.querySelectorAll('#s-col .card[data-cteam]:not([data-cteam=""]) .cd-club')];
      const strips=[...document.querySelectorAll('#s-col .card > div[style*="height:4px"]')];
      return {n:caps.length, strips:strips.length, img:caps.length ? /url\\(/.test(getComputedStyle(caps[0]).backgroundImage) : false};}""")
    ck("⑥ 구단 아이콘 렌더", d6.get("n",0)>0 and d6.get("img"), str(d6))
    ck("⑥ 기존 4px 띠지 제거", d6.get("strips",1)==0, str(d6.get("strips")))

    ck("JS 오류 0", len(errs)==0, str(errs[:2]))
    ctx.close(); br.close()
httpd.shutdown()
print("\n".join("  ✅ "+n for n in notes))
if fails:
    print("\n".join("  ❌ "+f for f in fails)); print(f"\n═══ 통과 {len(notes)} / 실패 {len(fails)} ═══")
else: print(f"\n═══ 전부 통과 ({len(notes)}항목) ═══")
#  v222 [검토]: 이 파일은 실패를 찍기만 하고 종료코드 0 으로 끝났다 — `npm test` 의 && 체인이 실패를 못 봤다(v168·v170·v172·v173·v175 공통).
import sys as _sys_exit
_sys_exit.exit(1 if fails else 0)
