import os
"""
scenario_matrix.py — MASTER(상황 강제)로 라이브 경로 타석 결과를 강제하고
실제 야구 규칙과 대조한다 (v87).
· rules_oracle.py 가 순수 함수(advanceRunnersOnOut)를 72케이스 검증하는 것과 별개로,
  이 스크립트는 '애니메이션·박스스코어·점수 반영을 포함한 전체 라이브 경로'를 검증한다.
· 시드 고정 → 결정론. 각 케이스는 조건(주자/아웃)이 갖춰질 때까지 대기 후 소비된다.
사용: python3 verify/scenario_matrix.py [seed]
"""
import asyncio, json, sys, time
from playwright.async_api import async_playwright
from local_server import serve_directory

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = (__import__("os").environ.get("CHROME_BIN") or __import__("shutil").which("chromium") or __import__("shutil").which("google-chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")

SEED_JS = """(seed)=>{let a=seed>>>0;Math.random=function(){a|=0;a=(a+0x6D2B79F5)|0;
let t=Math.imul(a^(a>>>15),1|a);t=(t+Math.imul(t^(t>>>7),61|t))^t;
return((t^(t>>>14))>>>0)/4294967296;};return true;}"""

HOOK = """()=>{
  window.__ab = [];
  const o = window.recordLiveAtBat;
  window.recordLiveAtBat = function(sideTag,batter,pitcher,res,inning){
    const ev=res.event||{};
    window.__ab.push({side:sideTag, inning:inning+1,
      outcome:ev.outcome, outType:ev.outType||null, dp:!!ev.doublePlay,
      extraOut:!!ev.extraOut, isOut:!!res.isOut, runs:res.runs||0,
      before:(ev.bases||[]).map(b=>b?1:0),
      after:(ev.finalBases||ev.basesAfterHit||[]).map(b=>b?1:0),
      forced:ev._masterForced||null, sacFly:!!ev.sacFly, error:ev.outcome==='실책',
      voided:ev._walkoffVoided||0});
    return o.apply(this,arguments);
  };
  const mt = window.masterTake;
  window.masterTake = function(kind,bases,outs){
    const r = mt.apply(this,arguments);
    if(r) window.__lastForced = {id:r.id, bases:(bases||[]).map(b=>b?1:0), outs:outs||0};
    return r;
  };
  window.sleep = (ms)=>new Promise(r=>setTimeout(r, Math.min(ms,40)));
  return true;
}"""

# 케이스: (id, MASTER id, 조건필터(before,outs)->bool, 검증 함수)
def V(**kw): return kw

CASES = [
    ("HR-무주자",   "hr",     lambda b,o: sum(b)==0, V(outcome='홈런', runs=1, after=[0,0,0])),
    ("HR-주자",     "hr",     lambda b,o: sum(b)>=1, V(outcome='홈런', runs='1+before', after=[0,0,0])),
    ("만루홈런",    "grandslam", lambda b,o: b==[1,1,1], V(outcome='홈런', runs=4, after=[0,0,0])),
    ("1루타-R3",    "single", lambda b,o: b[2]==1,   V(outcome='1루타', runsMin=1, after0=1)),
    ("1루타-무주자","single", lambda b,o: sum(b)==0, V(outcome='1루타', runs=0, after=[1,0,0])),
    ("2루타",       "double", lambda b,o: True,      V(outcome='2루타', after1=1, after0=0)),
    ("3루타",       "triple", lambda b,o: True,      V(outcome='3루타', runs='before합', after=[0,0,1])),
    ("삼진",        "so",     lambda b,o: True,      V(outcome='out', outType='삼진', runs=0, basesSame=True, isOut=True)),
    ("땅볼-2아웃R3","ground", lambda b,o: o==2 and b[2]==1, V(outcome='out', runs=0, isOut=True)),
    ("땅볼-0/1아웃R3","ground", lambda b,o: o<2 and b[2]==1 and b[0]==0, V(outcome='out', runsIn=(1,1), isOut=True)),
    ("플라이-2아웃","fly",    lambda b,o: o==2,      V(outcome='out', runs=0, basesSame=True, isOut=True)),
    ("플라이-R3",   "fly",    lambda b,o: o<2 and b[2]==1, V(outcome='out', runsIn=(0,1), isOut=True)),
    ("병살-R1",     "dp",     lambda b,o: b==[1,0,0] and o<2, V(outcome='out', dp=True, extraOut=True, runs=0, after0=0)),
    ("병살-무사R13", "dp",    lambda b,o: b[0]==1 and b[2]==1 and o==0, V(outcome='out', dp=True, extraOut=True, runs=1, after0=0)),   # v165: 무사 병살 → 3루주자 득점(타점 없음)
    ("병살-1사주자", "dp",    lambda b,o: b[0]==1 and (b[1]==1 or b[2]==1) and o==1, V(outcome='out', dp=True, extraOut=True, runs=0)),  # v165: 1사 병살 = 이닝 종료, 득점 무효
    ("볼넷-밀어내기","walk",  lambda b,o: b==[1,1,1], V(outcome='볼넷', runs=1, after=[1,1,1])),
    ("볼넷-무주자", "walk",   lambda b,o: sum(b)==0, V(outcome='볼넷', runs=0, after=[1,0,0])),
    ("사구",        "hbp",    lambda b,o: True,      V(outcome='볼넷', after0=1)),
    ("실책출루",    "error",  lambda b,o: True,      V(outcome='실책', after0=1)),
    ("악송구+1",    "wild",   lambda b,o: sum(b)==0, V(outcome='1루타')),
]


def check(row, exp):
    errs = []
    b, o = row["before"], None
    if 'outcome' in exp and row["outcome"] != exp['outcome']:
        errs.append(f"outcome {row['outcome']}≠{exp['outcome']}")
    if 'outType' in exp and row["outType"] != exp['outType']:
        errs.append(f"outType {row['outType']}≠{exp['outType']}")
    if 'runs' in exp:
        want = exp['runs']
        if want == '1+before': want = 1 + sum(b)
        elif want == 'before합': want = sum(b)
        if row["runs"] != want: errs.append(f"runs {row['runs']}≠{want}")
    if 'runsMin' in exp and row["runs"] < exp['runsMin']:
        errs.append(f"runs {row['runs']}<{exp['runsMin']}")
    if 'runsIn' in exp and not (exp['runsIn'][0] <= row["runs"] <= exp['runsIn'][1]):
        errs.append(f"runs {row['runs']}∉{exp['runsIn']}")
    if exp.get('after') is not None and 'after' in exp and row["after"] != exp['after']:
        errs.append(f"after {row['after']}≠{exp['after']}")
    if 'after0' in exp and row["after"][0] != exp['after0']:
        errs.append(f"1루 {row['after'][0]}≠{exp['after0']}")
    if 'after1' in exp and row["after"][1] != exp['after1']:
        errs.append(f"2루 {row['after'][1]}≠{exp['after1']}")
    if exp.get('basesSame') and row["after"] != row["before"]:
        errs.append(f"베이스변동 {row['before']}→{row['after']}")
    if exp.get('isOut') and not row["isOut"]:
        errs.append("isOut 아님")
    if exp.get('dp') and not row["dp"]:
        errs.append("병살 미발생")
    if exp.get('extraOut') and not row["extraOut"]:
        errs.append("extraOut 없음")
    return errs


async def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 42
    results, errs = [], []
    with serve_directory(ROOT) as base_url:
        async with async_playwright() as p:
            br = await p.chromium.launch(executable_path=CHROME, args=["--no-sandbox", "--disable-dev-shm-usage"])
            ctx = await br.new_context(viewport={"width": 390, "height": 844})
            pg = await ctx.new_page()
            pg.on("pageerror", lambda e: errs.append(str(e)[:100]))
            await pg.goto(base_url+"/game.html", wait_until="load", timeout=90000); await pg.wait_for_timeout(1800)
            await pg.evaluate("startGame()"); await pg.wait_for_timeout(300)
            await pg.evaluate(SEED_JS, seed)
            await pg.evaluate("G.player.tickets=5; startBattle()")
            for _ in range(30):
                await pg.wait_for_timeout(300)
                if "s-faceoff" in await pg.evaluate("[...document.querySelectorAll('.scr.on')].map(e=>e.id)"):
                    break
            await pg.evaluate("startGamePlay()"); await pg.wait_for_timeout(400)
            await pg.evaluate(HOOK)
            await pg.evaluate("G.autoTactic=true; setSpeed(3)")

            queue = list(CASES)
            t0 = time.time()
            seen_ab = 0
            while queue and time.time() - t0 < 240:
                st = await pg.evaluate("""()=>({b:(window._liveBases||[null,null,null]).map(x=>x?1:0),
                    o:window._liveOuts||0, armed:!!(MASTER&&MASTER.armed),
                    inGame:document.getElementById('s-game').classList.contains('on'),
                    abN:window.__ab.length})""")
                if not st["inGame"]:
                    # 경기 종료 → 새 경기
                    await pg.evaluate("goScreen('lobby'); G.player.tickets=5; startBattle()")
                    for _ in range(30):
                        await pg.wait_for_timeout(250)
                        if "s-faceoff" in await pg.evaluate("[...document.querySelectorAll('.scr.on')].map(e=>e.id)"):
                            break
                    await pg.evaluate("startGamePlay()"); await pg.wait_for_timeout(300)
                    await pg.evaluate(HOOK)
                    await pg.evaluate("G.autoTactic=true; setSpeed(3)")
                    seen_ab = 0
                    continue
                if not st["armed"]:
                    # 조건이 맞는 첫 케이스 무장
                    for i, (cid, mid, cond, exp) in enumerate(queue):
                        if cond(st["b"], st["o"]):
                            await pg.evaluate(
                                "(id)=>{const c=MASTER_CASES.find(x=>x.id===id);"
                                "MASTER.armed={id:c.id,label:c.label,kind:c.kind};}", mid)
                            queue.insert(0, queue.pop(i))
                            break
                # 새 타석 소비 확인
                rows = await pg.evaluate("window.__ab.slice(%d)" % seen_ab)
                forced = await pg.evaluate("window.__lastForced||null")
                for row in rows:
                    seen_ab += 1
                    if forced and queue and queue[0][1] == forced["id"] and row["side"] == ("player" if row["side"] == "player" else row["side"]):
                        cid, mid, cond, exp = queue[0]
                        if cond(forced["bases"], forced["outs"]):
                            e = check({**row, "before": forced["bases"]}, exp)
                            results.append({"case": cid, "master": mid,
                                            "before": forced["bases"], "outs": forced["outs"],
                                            "row": {k: row[k] for k in ("outcome", "outType", "runs", "after", "dp", "extraOut", "isOut")},
                                            "pass": not e, "errs": e})
                            queue.pop(0)
                            await pg.evaluate("window.__lastForced=null")
                            forced = None
                await pg.wait_for_timeout(200)
            await ctx.close(); await br.close()
    passed = sum(1 for r in results if r["pass"])
    print(json.dumps({"seed": seed, "cases": len(CASES), "executed": len(results),
                      "passed": passed, "failed": [r for r in results if not r["pass"]],
                      "unreached": [c[0] for c in queue],
                      "rows": results, "pageErrors": errs[:5]}, ensure_ascii=False, indent=1))

asyncio.run(main())
