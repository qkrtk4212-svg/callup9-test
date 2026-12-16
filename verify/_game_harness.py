# v201: Windows 콘솔은 cp949 라 ✅ 같은 문자에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다.
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

import threading,http.server,socketserver,functools,time,json
from playwright.sync_api import sync_playwright

def serve(root, port):
    """검증용 정적 서버.

    ⚠ ThreadingTCPServer 여야 한다. 단일 스레드 TCPServer 로 두면 크롬이 여는
      병렬 연결이 ERR_CONNECTION_REFUSED 로 튀기고, 그 페이지는 일부 스크립트가
      빠진 채 로드된다(v201 실측: api.js 가 누락돼 `Api is not defined`).
      검증기가 게임 결함으로 오인하는 가짜 실패의 원인이다."""
    class Q(http.server.SimpleHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def log_message(self,*a): pass
    h=functools.partial(Q,directory=root)
    class S(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True
    s=S(("127.0.0.1",port),h)
    threading.Thread(target=s.serve_forever,daemon=True).start(); time.sleep(0.4)
    return s

SETUP = """()=>{const seen={};
  ALL_CARDS.filter(c=>c.type!=='userchar').forEach(c=>{
    seen[c.type]=(seen[c.type]||0)+1; if(seen[c.type]<=10) G.collection.push({cardId:c.id,count:1});});
  const P=ALL_CARDS.filter(c=>c.type==='pitcher'), B=ALL_CARDS.filter(c=>c.type==='batter');
  const d=getActiveDeck(); d.pitcher=P[0].id; d.bullpen=[P[1].id,P[2].id];
  d.batters=[B[0].id,B[1].id,B[2].id,B[3].id];
  G.player.tickets=5; G.player.firstTeam=G.activeDeck; saveGame();}"""

#  v229 [사용자 지시 20차] "게임 시작 전은 전달한 것을 토대로 화면 새로 구성." — 참고 그림대로 대전 준비 화면의 버튼 글자가
#    '경기 시작'(v228) → '게임 시작'(v229, game.html #s-faceoff button.fo3-start .fo3-lbl) 으로 바뀌었다.
#    이 고리를 쓰는 검증기가 20개 남짓이라 글자 둘을 다 받는다 — 옛 납품본을 서빙하는 A/B(v227 F22 규칙)도 같은 고리로 지난다.
#    ⚠ 버튼을 못 찾으면 누르지 않고 지나가므로(아래 while 이 시간 초과로 False) 글자가 또 바뀌면 여기와 merged_smoke · character_release 를 같이 고친다.
FACEOFF_START_WORDS = ('게임 시작', '경기 시작')
CLICK_FACEOFF_START_JS = """(words)=>{const b=[...document.querySelectorAll('#s-faceoff button')]
    .find(x=>words.some(w=>x.textContent.indexOf(w)>=0)); if(b) b.click(); return !!b;}"""

def enter_game(pg, timeout_ms=30000):
    """실제 경기 화면까지 진입한다(광고 → 대진 → 경기).
    대전 준비 화면(#s-faceoff)이 뜨면 '게임 시작'(v229) 또는 '경기 시작'(v228) 글자가 든 버튼을 눌러 경기로 넘어간다."""
    pg.evaluate(SETUP)
    pg.evaluate("()=>startBattle()")
    t=0
    while t < timeout_ms:
        scr = pg.evaluate("()=>currentScreen()")
        if scr == 'faceoff' and pg.evaluate("()=>!!(G.battle && G.battle.playerDeck)"):
            pg.evaluate(CLICK_FACEOFF_START_JS, list(FACEOFF_START_WORDS))
        if scr == 'game':
            return True
        pg.wait_for_timeout(400); t += 400
    return False

def wait_panel(pg, timeout_ms=25000):
    """전술창이 뜨고 **슬라이드 인이 끝날 때까지** 기다린다.
    ⚠ 높이만 보면 등장 애니메이션(translateY 100%→0) 중에 통과해
      '패널이 화면 아래로 25px 넘침' 같은 허위 측정이 나온다(v183 실측)."""
    t=0
    prev=None; same=0
    while t < timeout_ms:
        st = pg.evaluate("""()=>{const p=document.getElementById('tactic-panel');
            if(!p || p.classList.contains('hidden')) return null;
            const r=p.getBoundingClientRect();
            if(r.height<=10) return null;
            const an=(p.getAnimations?p.getAnimations():[]).filter(a=>a.playState==='running').length;
            return Math.round(r.height)+':'+Math.round(r.bottom)+':'+an;}""")
        if st and st.endswith(':0'):
            if st == prev:
                same += 1
                if same >= 2: return True
            else: same = 0
            prev = st
        pg.wait_for_timeout(200); t += 200
    return False

if __name__ == "__main__":  # pragma: no cover
    srv = serve("/home/claude/work/callup-nine-v183", 8981)
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path=(__import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"),args=["--no-sandbox"])
        ctx=br.new_context(viewport={"width":430,"height":932},device_scale_factor=2)
        pg=ctx.new_page(); pg.goto("http://127.0.0.1:8981/game.html",wait_until="load"); pg.wait_for_timeout(2400)
        pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};}")
        ok = enter_game(pg)
        print("경기 진입:", ok, pg.evaluate("()=>currentScreen()"))
        if ok:
            print("전술창 등장:", wait_panel(pg))
            print(json.dumps(pg.evaluate("""()=>{const p=document.getElementById('tactic-panel');
                const w=document.getElementById('cw-wrap'), cw=document.querySelector('#s-game .cw');
                const fw=document.querySelector('#s-game .field-w'), sg=document.getElementById('s-game');
                return {panelH:Math.round(p.getBoundingClientRect().height),
                        wrapPad:w.style.paddingBottom, cwPad:cw.style.paddingBottom,
                        fieldH:Math.round(fw.getBoundingClientRect().height),
                        gameH:Math.round(sg.getBoundingClientRect().height),
                        sgScroll:sg.scrollHeight-sg.clientHeight};}"""),ensure_ascii=False))
        ctx.close(); br.close()
    srv.shutdown()


def settle_layout(pg, tries=40, step=60, need=3):
    """레이아웃 보간이 멈출 때까지 기다린다.
    ⚠ v191 에서 필드·래퍼·예약 높이가 시간 기준으로 보간된다(약 0.45초).
      고정 시간 대기로는 저프레임 환경(PC 헤드리스)에서 수렴 전 값이 잡혀
      '규칙 위반'으로 오판한다. 값이 연속 `need` 회 같을 때만 통과시킨다."""
    prev, same = None, 0
    for _ in range(tries):
        cur = pg.evaluate("""()=>{const fw=document.querySelector('#s-game .field-w');
            const w=document.getElementById('cw-wrap');
            const p=document.getElementById('tactic-panel');
            if(!fw||!w) return null;
            return Math.round(fw.getBoundingClientRect().height)+':'
                 + Math.round(w.getBoundingClientRect().height)+':'
                 + (p?Math.round(p.getBoundingClientRect().height):0);}""")
        if cur is not None and cur == prev:
            same += 1
            if same >= need: return True
        else:
            same = 0
        prev = cur
        pg.wait_for_timeout(step)
    return False
