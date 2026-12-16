# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
import os,sys,threading,http.server,socketserver,functools,time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT=8561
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
        pg.goto(f"http://127.0.0.1:{PORT}/game.html",wait_until="load"); pg.wait_for_timeout(2200)
        pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};goScreen('leaderboard')}")
        pg.wait_for_timeout(1000)
        def ck(n,c,d=""): (notes if c else fails).append(f"[{vname}] {n}"+(f" — {d}" if d and not c else ""))

        # ① 순위 칸 1줄
        r=pg.evaluate("""()=>{const rows=[...document.querySelectorAll('#lb-body .lbd-row')];
            if(!rows.length) return null; const s=getComputedStyle(rows[0]);
            const hs=rows.slice(0,8).map(x=>Math.round(x.getBoundingClientRect().height));
            return {cols:s.gridTemplateColumns.split(' ').length,
                    rowsDef:s.gridTemplateRows.split(' ').length,
                    kids:rows[0].children.length,
                    heights:[...new Set(hs)], maxH:Math.max.apply(null,hs)};}""")
        ck("① 순위 칸 그리드 컬럼 = 자식 수", r and r["cols"]==r["kids"], str(r))
        ck("① 순위 칸 1행", r and r["rowsDef"]==1, str(r))
        ck("① 행 높이 단일·2줄 아님(≤52px)", r and len(r["heights"])==1 and r["maxH"]<=52, str(r))

        # 클럽 탭도 동일 검사
        pg.evaluate("()=>switchLbBoard('club')"); pg.wait_for_timeout(900)
        rc=pg.evaluate("""()=>{const rows=[...document.querySelectorAll('#lb-body .lbd-row.club')];
            if(!rows.length) return null; const s=getComputedStyle(rows[0]);
            return {cols:s.gridTemplateColumns.split(' ').length, rowsDef:s.gridTemplateRows.split(' ').length,
                    kids:rows[0].children.length,
                    maxH:Math.max.apply(null,rows.map(x=>Math.round(x.getBoundingClientRect().height)))};}""")
        ck("① 구단 칸도 1행", rc and rc["rowsDef"]==1 and rc["cols"]==rc["kids"], str(rc))
        pg.evaluate("()=>switchLbBoard('tier')"); pg.wait_for_timeout(800)

        if vname=="mobile":
            # ② 선수별 아이템 슬롯 스키마
            sc=pg.evaluate("""async ()=>{const r=await Api.fetchUserDeck('u5'); const d=r.data;
                const all=[d.pitcher,...(d.bullpen||[]),...(d.batters||[])].filter(Boolean);
                return {n:all.length, hasItems:all.every(c=>Array.isArray(c.items)),
                        keys:Object.keys(d)};}""")
            ck("② 모든 카드에 items[] 존재", sc["hasItems"], str(sc))
            ck("② 덱 페이로드 확장 필드", 'adOwned' in sc["keys"] and 'userCharIn' in sc["keys"], str(sc["keys"]))
            # items 를 채우면 실제로 렌더되는가
            pg.evaluate("()=>openUserDeck('u5')"); pg.wait_for_timeout(1000)
            ck("② 아이템 없으면 슬롯 줄 미표시",
               pg.evaluate("()=>document.querySelectorAll('#user-deck .ud-eq').length")==0)
            pg.evaluate("()=>closeUserDeck()"); pg.wait_for_timeout(400)
            eq=pg.evaluate("""async ()=>{
                const _o=Api.fetchUserDeck;
                Api.fetchUserDeck=async(u)=>{const r=await _o(u);
                  r.data.pitcher.items=[{icon:'🧢',name:'행운의 모자',desc:'테스트'},
                                        {icon:'🥎',name:'특수 그립',desc:'테스트'}];
                  return r;};
                openUserDeck('u5');
                await new Promise(r=>setTimeout(r,900));
                const n=document.querySelectorAll('#user-deck .ud-eqi').length;
                Api.fetchUserDeck=_o; return n;}""")
            ck("② items 채우면 그대로 렌더", eq==2, f'{eq}개')
            pg.evaluate("()=>closeUserDeck()"); pg.wait_for_timeout(400)

            # ③ 세트 효과 — 2장부터 표시 · 덱 소유자 AD카드 반영
            tc=pg.evaluate("""()=>{
                const T=TEAMS[0].team_id, U=TEAMS[1].team_id;
                const mk=(team)=>({type:'batter',team:team,name:'x',tier:'선출',atk:1,spd:1});
                return {two:Object.keys(udTeamCounts([mk(T),mk(T)],null)).length,
                        cnt2:udTeamCounts([mk(T),mk(T)],null)[T],
                        adMine:udTeamCounts([mk(T),{type:'userchar',name:'uc'}], U)[U],
                        adNull:udTeamCounts([mk(T),{type:'userchar',name:'uc'}], null)[U]};}""")
            ck("③ 팀 카운트 정상", tc["cnt2"]==2, str(tc))
            ck("③ 덱 소유자 AD카드가 유저캐를 대체", tc["adMine"]==1 and tc["adNull"]==undefined if False else (tc["adMine"]==1 and not tc["adNull"]), str(tc))
            # 2장 팀도 목록에 뜨는가
            two=pg.evaluate("""async ()=>{
                const _o=Api.fetchUserDeck;
                Api.fetchUserDeck=async(u)=>{const r=await _o(u);
                  const T=TEAMS[0].team_id;
                  const mk=n=>({type:'batter',team:T,name:n,tier:'선출',atk:40,spd:40,items:[]});
                  r.data.batters=[mk('a'),mk('b'),
                     {type:'batter',team:TEAMS[2].team_id,name:'c',tier:'선출',atk:40,spd:40,items:[]},
                     {type:'batter',team:TEAMS[3].team_id,name:'d',tier:'선출',atk:40,spd:40,items:[]}];
                  r.data.pitcher={type:'pitcher',team:TEAMS[4].team_id,name:'p',tier:'선출',def:40,items:[]};
                  r.data.bullpen=[]; return r;};
                openUserDeck('u7');
                await new Promise(r=>setTimeout(r,1000));
                const rows=[...document.querySelectorAll('#user-deck .ud-set')];
                const txt=document.getElementById('user-deck').textContent;
                Api.fetchUserDeck=_o;
                return {rows:rows.length, has2:txt.indexOf('2/7')>=0||txt.indexOf('2장')>=0,
                        needs:txt.indexOf('장 더')>=0, txt:txt.slice(0,0)};}""")
            ck("③ 2장 팀도 세트 목록에 표시", two["rows"]>=1, str(two))
            ck("③ 남은 장수 안내", two["needs"], str(two))
            pg.evaluate("()=>closeUserDeck()"); pg.wait_for_timeout(400)

            # ③-b 내 덱은 강화 스탯 반영
            mine=pg.evaluate("""async ()=>{
                const c=ALL_CARDS.find(x=>x.type==='batter');
                if(!G.collection.some(e=>e.cardId===c.id)) G.collection.push({cardId:c.id,count:1});
                const st=cardState(c.id); st.st.atk=(c.atk||30)+9;
                const d=getActiveDeck(); d.batters[0]=c.id;
                const r=await Api.fetchUserDeck('me');
                const b=r.data.batters.find(x=>x&&x.id===c.id);
                return {base:c.atk, shown:b?b.atk:null, stat:b&&b.stat?b.stat.atk:null,
                        baseKept:b&&b.stat?b.stat.atkBase:null};}""")
            ck("③-b 내 덱이 강화 스탯 반영", mine["shown"]==mine["base"]+9, str(mine))
            ck("③-b 기본값도 함께 보존", mine["baseKept"]==mine["base"], str(mine))
            pg.evaluate("()=>openUserDeck('me')"); pg.wait_for_timeout(1000)
            up=pg.evaluate("""()=>({up:document.querySelectorAll('#user-deck .ud-up').length,
                txt:(document.querySelector('#user-deck .ud-up')||{}).textContent||''})""")
            ck("③-b 강화분 배지 표시", up["up"]>=1 and up["txt"].startswith('+'), str(up))
            pg.evaluate("()=>closeUserDeck()"); pg.wait_for_timeout(400)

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
