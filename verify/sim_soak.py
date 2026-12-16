import os
"""
sim_soak.py — 콜업나인 자동 경기 소크 테스트 (v87)
─────────────────────────────────────────────────────────
· mulberry32 시드 주입으로 Math.random 결정론화 (테스트 전용, 게임 코드 무변경)
· 같은 페이지에서 경기를 연속 실행 → 재시작 오염(상태/타이머/리스너) 동시 검사
· 매 100ms 상태 폴링으로 불변식 검사:
    - outs ∈ [0,3], 베이스 슬롯 동일 객체 중복 없음, NaN 좌표 없음
    - 점수 단조 증가, 초에는 s1만·말에는 s2만 증가
    - 9회말 s2>s1 이후 해당 하프에서 추가 타석 없음 (끝내기 종료)
    - s2>s1 상태로 9회말 하프가 시작되지 않음 (9회말 생략)
    - 3아웃 이후 같은 하프에서 득점 없음
    - 90초(가속 기준) 무변화 → 교착 판정
· 경기 종료 후: 라인스코어 합 == 총점, 리스너/타이머/메모리 표본 기록
사용: python3 verify/sim_soak.py <시드시작> <경기수> [--fast]
"""
import asyncio, json, sys, time, threading, functools, http.server, socketserver
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8931
CHROME = (__import__("os").environ.get("CHROME_BIN") or __import__("shutil").which("chromium") or __import__("shutil").which("google-chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")

socketserver.ThreadingTCPServer.allow_reuse_address = True
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), functools.partial(Q, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{PORT}/game.html"

SEED_JS = """(seed)=>{
  // mulberry32 — 테스트 전용 결정론 PRNG. 게임 코드는 Math.random 만 쓰므로 여기만 바꾸면 전체가 결정론.
  let a = seed>>>0;
  Math.random = function(){
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  return true;
}"""

HOOK_JS = """()=>{
  const L = window.__inv = {viol:[], timeline:[], atbats:0, walkoffHalfPA:0,
                            bottom9StartedWithLead:false, scoreAfter3Outs:0};
  // 리스너/타이머 계측 (테스트 전용 래핑)
  window.__cnt = {addL:0, remL:0, setT:0, clrT:0, setI:0, clrI:0, activeI:new Set()};
  const aE=EventTarget.prototype.addEventListener, rE=EventTarget.prototype.removeEventListener;
  EventTarget.prototype.addEventListener=function(...a){window.__cnt.addL++;return aE.apply(this,a);};
  EventTarget.prototype.removeEventListener=function(...a){window.__cnt.remL++;return rE.apply(this,a);};
  const sI=window.setInterval, cI=window.clearInterval, sT=window.setTimeout, cT=window.clearTimeout;
  window.setInterval=function(...a){const id=sI.apply(window,a);window.__cnt.setI++;window.__cnt.activeI.add(id);return id;};
  window.clearInterval=function(id){window.__cnt.clrI++;window.__cnt.activeI.delete(id);return cI.call(window,id);};
  window.setTimeout=function(...a){window.__cnt.setT++;return sT.apply(window,a);};
  window.clearTimeout=function(id){window.__cnt.clrT++;return cT.call(window,id);};
  // 타석 수 계측
  const orig = window.recordLiveAtBat;
  window.recordLiveAtBat = function(sideTag, batter, pitcher, res, inning){
    L.atbats++;
    const s1=+((document.getElementById('t1-tot')||{}).textContent||0);
    const s2=+((document.getElementById('t2-tot')||{}).textContent||0);
    // 끝내기 이후 추가 타석 검출: 9회말이고 이미 s2>s1 인 상태에서 '새' 타석이 기록되면 위반
    if(sideTag==='ai' && inning>=8 && s2>s1) L.walkoffHalfPA++;
    return orig.apply(this, arguments);
  };
  // 100ms 폴링 불변식
  let prev=null, lastChange=Date.now();
  window.__poll = setInterval(()=>{
    try{
      const g=document.getElementById('s-game');
      if(!g || !g.classList.contains('on')) { prev=null; return; }
      const outs = (typeof window._liveOuts==='number')?window._liveOuts:0;
      const bases = window._liveBases||[null,null,null];
      const s1=+((document.getElementById('t1-tot')||{}).textContent||0);
      const s2=+((document.getElementById('t2-tot')||{}).textContent||0);
      const inn=(document.getElementById('hud-inn')||{}).textContent||'';
      const st={outs,s1,s2,inn,b:bases.map(x=>!!x)};
      if(outs<0||outs>3) L.viol.push({t:'outs범위',v:outs,inn});
      if(bases.length===3){
        if(bases[0]&&bases[0]===bases[1]) L.viol.push({t:'슬롯중복(1=2루)',inn});
        if(bases[1]&&bases[1]===bases[2]) L.viol.push({t:'슬롯중복(2=3루)',inn});
        if(bases[0]&&bases[0]===bases[2]) L.viol.push({t:'슬롯중복(1=3루)',inn});
        const rids=bases.filter(b=>b&&b._rid).map(b=>b._rid);
        if(new Set(rids).size!==rids.length) L.viol.push({t:'주자ID중복',inn,rids});
        if(bases.some(b=>b&&!b._rid)) L.viol.push({t:'래퍼누락(카드직접점유)',inn});
      }
      if(typeof SC!=='undefined'&&SC){
        const bad=n=>n&&(!isFinite(n.x)||!isFinite(n.y));
        if(bad(SC.batter)) L.viol.push({t:'NaN좌표(타자)',inn});
        (SC.runners||[]).forEach((r,i)=>{ if(r&&r.vis&&bad(r)) L.viol.push({t:'NaN좌표(주자'+i+')',inn}); });
      }
      if(prev){
        if(s1<prev.s1||s2<prev.s2) L.viol.push({t:'점수감소',from:[prev.s1,prev.s2],to:[s1,s2],inn});
        const isBot=/말/.test(inn);
        if(s1>prev.s1 && isBot && prev.inn===inn) L.viol.push({t:'말공격중 초점수증가',inn});
        if(s2>prev.s2 && !isBot && prev.inn===inn) L.viol.push({t:'초공격중 말점수증가',inn});
        if(prev.outs>=3 && prev.inn===inn && (s1>prev.s1||s2>prev.s2))
          L.viol.push({t:'3아웃후득점',inn});
        // 9회말 시작 검출: inn 이 9회말로 '전환'되는 프레임에 이미 s2>s1 이면 위반.
        //   단 skipGame 모드에서는 HUD 이닝 텍스트가 중간 이닝을 건너뛰어(실측: 1회초→9회말 단 2회 전환)
        //   끝내기 득점 '이후' 프레임이 전환 프레임으로 잡히는 오탐이 난다(시드 3003, 5:5→2점 끝내기).
        //   스킵 중에는 walkoffHalfPA(리드 후 추가 타석) 검사가 실위반을 대신 잡는다.
        const _skipping = (typeof gameSkipped!=='undefined' && gameSkipped);
        if(inn==='9회말' && prev.inn!=='9회말' && s2>s1 && !_skipping) L.bottom9StartedWithLead=true;
        if(JSON.stringify(st)!==JSON.stringify(prev)) lastChange=Date.now();
      } else lastChange=Date.now();
      if(Date.now()-lastChange>90000) { L.viol.push({t:'교착(90s무변화)',inn}); lastChange=Date.now(); }
      prev=st;
      if(L.timeline.length<4000) L.timeline.push(st);
    }catch(e){ L.viol.push({t:'폴링예외',e:String(e).slice(0,80)}); }
  }, 100);
  return true;
}"""

FAST_JS = """()=>{
  // --fast: sleep 상한 60ms (가속 스트레스 겸용). 판정은 rand 기반이라 결과 분포는 동일해야 한다.
  if(window.__origSleep) return true;
  window.__origSleep = window.sleep;
  window.sleep = ms => window.__origSleep(Math.min(ms, 60));
  return true;
}"""

GAME_END_JS = """()=>{
  const inv=window.__inv||{viol:[],atbats:0,walkoffHalfPA:0,bottom9StartedWithLead:false};
  const cells=t=>{let a=[];for(let i=1;i<=9;i++){const e=document.getElementById('s'+t+'-'+i);
      a.push(e?e.textContent.trim():'');}return a;};
  const l1=cells(1), l2=cells(2);
  const sum=a=>a.reduce((x,y)=>x+(y===''||y==='X'?0:+y),0);
  const s1=+((document.getElementById('t1-tot')||{}).textContent||0);
  const s2=+((document.getElementById('t2-tot')||{}).textContent||0);
  const final=(document.getElementById('post-final-score')||{}).textContent||'';
  const r=(typeof G!=='undefined'&&G.battle&&G.battle.result)||{};
  return {line1:l1, line2:l2, sum1:sum(l1), sum2:sum(l2), t1:s1, t2:s2, final,
          rScore:[r.score1,r.score2], innCount:(r.innings||[]).length,
          bot9X: l2[8]==='X',
          viol:inv.viol.slice(0,20), violN:inv.viol.length,
          atbats:inv.atbats, walkoffHalfPA:inv.walkoffHalfPA,
          bottom9StartedWithLead:inv.bottom9StartedWithLead,
          activeIntervals:window.__cnt?window.__cnt.activeI.size:-1,
          addL:window.__cnt?window.__cnt.addL-window.__cnt.remL:-1,
          mem:(performance.memory? Math.round(performance.memory.usedJSHeapSize/1048576):-1),
          lastBot9:(()=>{const evs=(typeof G!=='undefined'&&G.battle&&G.battle.box&&G.battle.box.events)||[];
            const b9=evs.filter(e=>e.side==='ai'&&e.inning===9);
            const l=b9[b9.length-1]||null; return l?{outcome:l.outcome,runs:l.runs}:null;})()};
}"""


async def run_one_game(pg, seed, fast):
    await pg.evaluate(SEED_JS, seed)
    await pg.evaluate("()=>{ if(window.__inv){window.__inv.viol=[];window.__inv.atbats=0;window.__inv.walkoffHalfPA=0;window.__inv.bottom9StartedWithLead=false;window.__inv.timeline=[];} }")
    await pg.evaluate("G.player.tickets=5; startBattle()")
    await pg.wait_for_timeout(300)
    await pg.evaluate("gameSkipped=false")
    # 광고 3초 대기 → faceoff
    for _ in range(30):
        await pg.wait_for_timeout(300)
        cur = await pg.evaluate("[...document.querySelectorAll('.scr.on')].map(e=>e.id)")
        if "s-faceoff" in cur:
            break
    await pg.evaluate("startGamePlay()")
    await pg.wait_for_timeout(400)
    if fast:
        await pg.evaluate(FAST_JS)
    await pg.evaluate("setSpeed(3); skipGame()")
    t0 = time.time()
    while time.time() - t0 < 150:
        await pg.wait_for_timeout(700)
        cur = await pg.evaluate("[...document.querySelectorAll('.scr.on')].map(e=>e.id)")
        if "s-result" in cur:
            break
    else:
        return {"seed": seed, "timeout": True}
    await pg.wait_for_timeout(600)
    res = await pg.evaluate(GAME_END_JS)
    res["seed"] = seed
    res["dur"] = round(time.time() - t0, 1)
    await pg.evaluate("goScreen('lobby')")
    await pg.wait_for_timeout(300)
    return res


async def worker(seeds, fast, out, errs):
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path=CHROME,
                                     args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = await br.new_context(viewport={"width": 390, "height": 844})
        pg = await ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(f"pageerror: {str(e)[:120]}"))
        pg.on("console", lambda m: errs.append("console: " + m.text[:120])
              if m.type == "error" and "404" not in m.text else None)
        await pg.goto(URL, wait_until="load")
        await pg.wait_for_timeout(1800)
        await pg.evaluate("startGame()")
        await pg.wait_for_timeout(1200)          # v89: startGame 이 async(Api.loadProfile) 라 여유를 둔다
        await pg.evaluate(HOOK_JS)
        for sd in seeds:
            try:
                out.append(await run_one_game(pg, sd, fast))
            except Exception as e:
                errs.append(f"seed {sd}: {type(e).__name__}: {str(e)[:160]}")
                out.append({"seed": sd, "timeout": True})
        await br.close()


async def main():
    seed0 = int(sys.argv[1]); n = int(sys.argv[2])
    fast = "--fast" in sys.argv
    if "--replay" in sys.argv:
        out, errs = [], []
        await worker([seed0, seed0], fast, out, errs)
        a, b = out[0], out[1]
        same = (a.get("line1")==b.get("line1") and a.get("line2")==b.get("line2")
                and a.get("atbats")==b.get("atbats") and a.get("t1")==b.get("t1") and a.get("t2")==b.get("t2"))
        print(json.dumps({"replaySeed":seed0,"deterministic":same,
            "run1":{"score":f'{a["t1"]}:{a["t2"]}',"ab":a["atbats"],"l1":a["line1"],"l2":a["line2"]},
            "run2":{"score":f'{b["t1"]}:{b["t2"]}',"ab":b["atbats"],"l1":b["line1"],"l2":b["line2"]},
            "pageErrors":errs[:5]}, ensure_ascii=False, indent=1))
        return
    workers = min(2, max(1, n // 6))   # v89: 컨테이너에서 4병렬 시 Chromium 자원 경합 → 2로 제한
    chunks = [list(range(seed0 + i, seed0 + n, workers)) for i in range(workers)]
    out, errs = [], []
    await asyncio.gather(*[worker(c, fast, out, errs) for c in chunks if c])
    ok = [r for r in out if not r.get("timeout")]
    print(json.dumps({
        "games": len(out), "completed": len(ok),
        "timeouts": [r["seed"] for r in out if r.get("timeout")],
        "totalAtBats": sum(r.get("atbats", 0) for r in ok),
        "invariantViolations": sum(r.get("violN", 0) for r in ok),
        "violSamples": [v for r in ok for v in r.get("viol", [])][:15],
        "lineSumMismatch": [r["seed"] for r in ok
                            if r["sum1"] != r["t1"] or (not r["bot9X"] and r["sum2"] != r["t2"])
                            or (r["bot9X"] and r["sum2"] != r["t2"])],
        "walkoffPAviol": [r["seed"] for r in ok if r.get("walkoffHalfPA", 0) > 0],
        "bottom9LeadViol": [r["seed"] for r in ok if r.get("bottom9StartedWithLead")],
        "bot9Skipped": sum(1 for r in ok if r.get("bot9X")),
        "walkoffMarginViol": [
            {"seed": r["seed"], "margin": r["t2"]-r["t1"], "last": r.get("lastBot9")}
            for r in ok
            if not r.get("bot9X") and r["t2"] > r["t1"]
            and sum(v for v in [0 if x in ("","X") else int(x) for x in r["line2"][:8]]) <= r["t1"]
            and not (
                (r.get("lastBot9") or {}).get("outcome") == "홈런" and 1 <= r["t2"]-r["t1"] <= 4
                or r["t2"]-r["t1"] == 1)],
        "walkoffFinishes": sum(1 for r in ok
            if not r.get("bot9X") and r["t2"] > r["t1"]
            and sum(v for v in [0 if x in ("","X") else int(x) for x in r["line2"][:8]]) <= r["t1"]),
        "results": [{"seed": r["seed"], "score": f'{r["t1"]}:{r["t2"]}', "ab": r["atbats"],
                     "innPushed": r["innCount"], "bot9X": r["bot9X"], "dur": r["dur"],
                     "activeI": r["activeIntervals"], "netL": r["addL"], "memMB": r["mem"]}
                    for r in ok],
        "pageErrors": errs[:10],
    }, ensure_ascii=False, indent=1))

asyncio.run(main())
