import os
"""verify_v111.py — 팀 세트 시스템 검증 (Playwright headless Chromium)
1) 세트 미발동/3세트/5세트 덱의 실제 스탯·보정값 적용 확인
2) 구 세이브(v86) 마이그레이션 후 카드 조회 성공 확인
3) 덱 화면 세트 패널 렌더 + 3해상도(모바일/태블릿/PC) 오버플로 픽셀 측정
"""
import asyncio, json, sys, threading, functools, http.server, socketserver
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8944
CHROME = (__import__("os").environ.get("CHROME_BIN") or __import__("shutil").which("chromium") or __import__("shutil").which("google-chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")
socketserver.ThreadingTCPServer.allow_reuse_address = True
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{PORT}/game.html"

SET_TEST = """()=>{
  const out={};
  const mk=(ids)=>({pitcher:ids[0],bullpen:ids.slice(1,3),batters:ids.slice(3,7)});
  const build=(ids)=>{
    const d={pitcher:findCard(ids[0]),bullpen:ids.slice(1,3).map(findCard),batters:ids.slice(3,7).map(x=>Object.assign({},findCard(x)))};
    d.pitcher=Object.assign({},d.pitcher); d.bullpen=d.bullpen.map(x=>Object.assign({},x));
    const m=applySetToDeck(d); return {d,m};
  };
  // 거포제철 5장(3+5 중첩): atk+3 & slug+1.5
  const geopo=['p131','p116','p117','b131','b130','b128','b129'];
  const g=build(geopo);
  out.geopo={sets:g.m.sets.map(s=>({t:s.name,n:s.count,tiers:s.tiers})),
             atkBefore:ALL_CARDS.find(c=>c.id==='b131').atk, atkAfter:g.d.batters[0].atk,
             slug:g.d.batters[0].__sl||0, oppErr:g.m.oppError, dp:g.m.ownDP};
  // 제구정밀 3장만: def+3, 5세트 미발동
  const jegu=['p115','b125','b124','b122','b123','b131','b130'];
  const j=build(jegu);
  out.jegu={sets:j.m.sets.map(s=>({t:s.name,n:s.count,tiers:s.tiers})),
            defBefore:ALL_CARDS.find(c=>c.id==='p115').def, defAfter:j.d.pitcher.def,
            oppOnbase:j.m.oppOnbase};
  // 무세트(8팀 혼성)
  const mixed=['p115','p111','p128','b105','b112','b138','b145'];
  const x=build(mixed);
  out.mixed={sets:x.m.sets.length, defAfter:x.d.pitcher.def, defBefore:ALL_CARDS.find(c=>c.id==='p115').def};
  // 보약(도루)·왕조(사기)·전무(체력)
  const boyak=['p128','p126','p127','b152','b151','b150','b148'];
  const b=build(boyak);
  out.boyak={steal:b.d.batters[0].__st, spd:b.d.batters[0].spd, spdBase:ALL_CARDS.find(c=>c.id==='b152').spd};
  const wangjo=['p129','p102','p103','b105','b153','b104','b102'];
  const w=build(wangjo);
  out.wangjo={morale:w.m.moraleStart, atk:w.d.batters[0].atk, atkBase:ALL_CARDS.find(c=>c.id==='b105').atk};
  const jm=['p111','p108','p109','b118','b119','b117','b115'];
  const jmr=build(jm);
  out.jeonmu={stamina:jmr.d.pitcher.__sp, spd:jmr.d.batters[0].spd, spdBase:ALL_CARDS.find(c=>c.id==='b118').spd};
  // 카드 총수/팀 수
  out.counts={cards:ALL_CARDS.length, pitchers:PITCHERS.length, batters:BATTERS.length, teams:TEAMS.length};
  return out;
}"""

MIGRATE_TEST = """()=>{
  const old={v:86, player:{name:'구세이브',points:1234,tickets:2,adGachaCount:0},
    collection:[{cardId:'p12',count:2},{cardId:'b15',count:1},{cardId:'b3',count:3}],
    deck:{pitcher:'p12',bullpen:['p9',null],batters:['b15','b12','b8','b3']},
    decks:[{id:'deck1',name:'덱 1',unlocked:true,pitcher:'p12',bullpen:['p9',null],batters:['b15','b12','b8','b3']}],
    activeDeckId:'deck1', daily:{}, ticketAt:Date.now(),
    career:{players:{'p12':{g:5},'b15':{g:5}}}};
  const ok=applyProfile(JSON.parse(JSON.stringify(old)));
  const ids=[G.deck.pitcher, ...G.deck.batters].filter(Boolean);
  return {ok, applied:G.deck, resolved:ids.map(i=>{const c=findCard(i);return c?c.name+'/'+c.tier:'MISSING:'+i;}),
          collection:G.collection.map(e=>{const c=findCard(e.cardId);return c?c.name:'MISSING:'+e.cardId;}),
          career:Object.keys(G.career.players||{})};
}"""

async def main():
    res={}
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        pg = await br.new_page(viewport={'width':390,'height':844})
        errs=[]
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append('console.'+m.type+': '+m.text) if m.type=='error' else None)
        await pg.goto(URL); await pg.wait_for_timeout(1800)
        res['sets'] = await pg.evaluate(SET_TEST)
        res['migrate'] = await pg.evaluate(MIGRATE_TEST)
        # 덱 화면: 거포제철 5장 편성 후 패널 측정
        await pg.evaluate("""()=>{
          G.collection=ALL_CARDS.filter(c=>c.type!=='userchar').map(c=>({cardId:c.id,count:1}));
          ensureDeckSystem();
          const d=G.decks[0];
          d.pitcher='p131'; d.bullpen=['p116','p117']; d.batters=['b131','b130','b128','b129'];
          G.deck=d; goScreen('deck'); updateDeckSlots();
        }""")
        await pg.wait_for_timeout(600)
        shots={}
        for w,h,label in [(360,780,'mobile-360'),(768,1024,'tablet-768'),(1280,900,'pc-1280')]:
            await pg.set_viewport_size({'width':w,'height':h}); await pg.wait_for_timeout(350)
            m = await pg.evaluate("""()=>{
              const p=document.getElementById('team-set-panel'); if(!p) return {missing:true};
              const r=p.getBoundingClientRect();
              const rows=[...p.querySelectorAll('.tset')].map(el=>{
                const n=el.querySelector('.tset-n'), b=el.getBoundingClientRect();
                return {team:n?n.textContent:'', w:+b.width.toFixed(1), h:+b.height.toFixed(1),
                        overflowX: el.scrollWidth-el.clientWidth, nameW:+n.getBoundingClientRect().width.toFixed(1)};
              });
              const slots=[...document.querySelectorAll('#s-deck .dslot.filled .dslot-n')].map(el=>({
                t:el.textContent, ovf: el.scrollWidth-el.clientWidth}));
              return {panelW:+r.width.toFixed(1), panelH:+r.height.toFixed(1), rows, slots,
                      docOverflow: document.documentElement.scrollWidth - document.documentElement.clientWidth};
            }""")
            shots[label]=m
            await pg.screenshot(path=f'/home/claude/empark_work/v113_{label}.png')
        res['ui']=shots
        # 카드 상세(긴 이름·긴 팀명) 모달 측정
        await pg.set_viewport_size({'width':360,'height':780}); await pg.wait_for_timeout(250)
        await pg.evaluate("openCardDetail('b152')"); await pg.wait_for_timeout(400)
        res['detail'] = await pg.evaluate("""()=>{
          const m=document.getElementById('card-detail-modal'); if(!m) return {missing:true};
          const box=m.firstElementChild.getBoundingClientRect();
          const bio=[...m.querySelectorAll('div')].find(d=>d.textContent.indexOf('별점')>=0 && d.style.borderLeft);
          return {boxW:+box.width.toFixed(1), boxH:+box.height.toFixed(1),
                  bioH: bio?+bio.getBoundingClientRect().height.toFixed(1):null,
                  ovf: document.documentElement.scrollWidth-document.documentElement.clientWidth};
        }""")
        await pg.screenshot(path='/home/claude/empark_work/v113_detail.png')
        res['errors']=errs[:10]
        await br.close()
    print(json.dumps(res, ensure_ascii=False, indent=1))
asyncio.run(main())
