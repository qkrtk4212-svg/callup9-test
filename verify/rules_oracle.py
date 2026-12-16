# v201: Windows 콘솔은 cp949 라 ✅ 같은 문자에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다.
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

import os
"""
야구 룰 Oracle — 아웃 상황별 '정답 주자 상태'를 명시하고 sim 을 전수 대조.
근본원인(A) 해결: '버그 없음'이 아니라 '실제 야구 룰과 일치'를 확인한다.

각 (초기베이스, 아웃수, 아웃종류)에 대해 허용되는 최종상태 집합을 정의.
확률 요소(희생플라이 70% 등)는 다회 반복해 '발생/미발생 둘 다 룰상 허용'인지 검증.
"""
import asyncio, time, sys
from playwright.async_api import async_playwright
from local_server import serve_directory
from _negctrl import Control

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# v227 [감사] 이 검증기는 룰 위반·페이지 오류를 **세어 찍기만** 하고 종료코드는 늘 0 이었다
#   (asyncio.run(main()) 이 None 을 돌려줬다). 게이트의 && 사슬은 종료코드만 보므로 위반이 나도 초록이었다 —
#   v222 g45 가 다른 옛 검증기 5개의 종료코드를 고칠 때 이 파일만 빠졌다. 이제 위반·페이지 오류·
#   케이스 수 부족 중 하나라도 있으면 1 로 끝난다.
#   음성 대조(QA 규칙 11, verify/_negctrl.py):  RULES_NEGCTRL=1 python verify/rules_oracle.py
#     → 제품의 advanceRunnersOnOut 을 런타임에서 감싸 '삼진인데 1루 주자가 2루로 간다' 를 주입한다.
#       삼진 진루 0 은 오라클이 정답으로 못 박은 규칙이므로 [삼진] 초기=A-- 케이스가 반드시 FAIL 이어야 한다.
#       종료코드 42 = 발화(검출기 살아 있음) / 43 = 침묵(검출기 또는 대조가 죽었다).
NEG = Control("RULES", {"1": "advanceRunnersOnOut 변조 — 삼진에도 1루 주자가 빈 2루로 진루"})
NEG_INJECT = r"""()=>{
  const orig = window.advanceRunnersOnOut;
  if(typeof orig !== 'function') return false;
  window.advanceRunnersOnOut = function(b, outType, outs, ev){
    const r = orig.apply(this, arguments);
    if(outType === '삼진' && b && b[0] && !b[1]){ b[1] = b[0]; b[0] = null; }   // 일부러 넣은 룰 위반
    return r;
  };
  window.advanceRunnersOnOut.__negctrl = true;
  // 평가 코드가 부르는 전역 이름이 실제로 바뀌었는지(고전 스크립트의 function 선언은 window 속성이다)
  return advanceRunnersOnOut.__negctrl === true;
}"""
CHROME=(__import__("os").environ.get("CHROME_BIN") or __import__("shutil").which("chromium") or __import__("shutil").which("google-chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")

# 베이스 표기: 'ABC' = 1루A,2루B,3루C / '-' = 빈루
# 정답 명세: (초기, 아웃, 종류) → 허용되는 (최종상태set, 득점범위)
# 최종상태는 진루 주자 이름으로 표기 (타자 제외, 병살/득점 반영)

def oracle_ground(init, outs):
    """내야땅볼(비병살): 타자 1루 아웃. 2아웃이면 진루없음, 아니면 포스진루+3루홈인."""
    r1,r2,r3 = init
    if outs>=2:
        return {(r1 or '-', r2 or '-', r3 or '-')}, (0,0)   # 진루 없음
    # 2아웃 미만: 1→2, 2→3, 3→홈
    f1 = None
    f2 = r1
    f3 = r2
    runs = 1 if r3 else 0
    return {(f1 or '-', f2 or '-', f3 or '-')}, (runs, runs)

def oracle_fly(init, outs):
    """플라이: 타자 아웃. 2아웃이면 진루없음. 아니면 3루 희생플라이(0 or 1점), 2루 태그업(선택)."""
    r1,r2,r3 = init
    if outs>=2:
        return {(r1 or '-', r2 or '-', r3 or '-')}, (0,0)
    allowed=set(); runmin=99; runmax=0
    # 3루 주자: 홈인 or 잔류 / 2루 주자: 3루진루(3루 비었을때) or 잔류
    for sac in ([True,False] if r3 else [False]):
        for tag in ([True,False] if r2 else [False]):
            f1,f2,f3 = r1, r2, r3
            runs=0
            if sac and r3: f3=None; runs+=1
            if tag and r2 and not f3: f3=r2; f2=None
            allowed.add((f1 or '-', f2 or '-', f3 or '-'))
            runmin=min(runmin,runs); runmax=max(runmax,runs)
    return allowed, (runmin,runmax)

def oracle_so(init, outs):
    """삼진: 진루 없음."""
    r1,r2,r3=init
    return {(r1 or '-', r2 or '-', r3 or '-')}, (0,0)

CASES=[]
for init in [('A',None,None),(None,'B',None),(None,None,'C'),('A','B',None),
             ('A',None,'C'),(None,'B','C'),('A','B','C'),(None,None,None)]:
    for outs in [0,1,2]:
        CASES.append((init,outs))

async def main():
    with serve_directory(ROOT) as base_url:
      async with async_playwright() as p:
          br=await p.chromium.launch(executable_path=CHROME,args=["--no-sandbox","--disable-dev-shm-usage","--allow-file-access-from-files","--disable-gpu"])
          ctx=await br.new_context(); pg=await ctx.new_page(); errs=[]
          pg.on("pageerror", lambda e: errs.append(str(e)[:120]))
          if os.environ.get("RULES_INLINE") == "1":
              html=open(os.path.join(ROOT,"callup-nine-merged.html"),encoding="utf-8").read()
              await pg.set_content(html,wait_until="domcontentloaded",timeout=120000)
          else:
              await pg.goto(base_url+"/game.html", wait_until="load", timeout=90000)
          await pg.wait_for_timeout(1500)
          await pg.evaluate("()=>{ startGame(); }"); await pg.wait_for_timeout(300)
          if NEG.is_("1"):
              NEG.expects("[삼진] 초기=A-- 0아웃")
              if not await pg.evaluate(NEG_INJECT):
                  NEG.stale.append("advanceRunnersOnOut 를 전역에서 바꿔 끼우지 못했다(선언 방식이 바뀌었나?)")
          fails=0; total=0; failed=[]
          for init,outs in CASES:
              for outType,oracle in [('내야땅볼',oracle_ground),('플라이볼',oracle_fly),('삼진',oracle_so)]:
                  allowed, (rmin,rmax) = oracle(init, outs)
                  # advanceRunnersOnOut 를 N회 호출해 결과 수집 (비병살 경로)
                  res=await pg.evaluate("""(args)=>{
                    const [init,outType,outs,N]=args;
                    const R=n=>n?({name:n}):null;
                    const seen={}; let rmin=99,rmax=0;
                    for(let i=0;i<N;i++){
                      const b=[R(init[0]),R(init[1]),R(init[2])];
                      const ev={};
                      const r=advanceRunnersOnOut(b, outType, outs, ev);
                      const key=[b[0]?b[0].name:'-',b[1]?b[1].name:'-',b[2]?b[2].name:'-'].join(',');
                      seen[key]=(seen[key]||0)+1;
                      rmin=Math.min(rmin,r.runs); rmax=Math.max(rmax,r.runs);
                    }
                    return {states:Object.keys(seen), rmin,rmax};
                  }""", [list(init), outType, outs, 100])
                  total+=1
                  got_states=set(tuple(s.split(',')) for s in res['states'])
                  allowed_str=set(tuple(str(x) for x in a) for a in allowed)
                  ok_states = got_states.issubset(allowed_str)
                  ok_runs = (res['rmin']>=rmin and res['rmax']<=rmax)
                  if not (ok_states and ok_runs):
                      fails+=1
                      inits=''.join(x or '-' for x in init)
                      failed.append(f"[{outType}] 초기={inits} {outs}아웃")
                      print(f"❌ [{outType}] 초기={inits} {outs}아웃")
                      print(f"   허용상태={sorted(allowed_str)} 득점[{rmin},{rmax}]")
                      print(f"   실제상태={sorted(got_states)} 득점[{res['rmin']},{res['rmax']}]")
          await ctx.close(); await br.close()
    expect_total = len(CASES) * 3
    print(f"\n═══ Oracle 대조: 총 {total}케이스 중 {fails}건 룰 위반 ═══")
    if fails:
        print(f"❌ {fails}건 수정 필요")
    print("errors:", errs[:2])
    #  v227 [감사] 페이지 오류와 케이스 수 부족도 실패다(예전엔 찍기만 했다).
    if errs:
        failed.append(f"페이지 오류 {len(errs)}건")
        print(f"❌ 페이지 오류 {len(errs)}건 — {errs[:3]}")
    if total != expect_total:
        failed.append(f"케이스 수 {total}/{expect_total}")
        print(f"❌ 케이스 수 {total}/{expect_total} — 대조가 끝까지 돌지 않았다(표본 부족은 통과가 아니다)")
    print("✅ 전부 통과" if not failed else f"❌ 실패 {len(failed)}건 — 종료코드 1")
    return failed

if __name__ == "__main__":
    _failed = asyncio.run(main())
    if NEG.on:
        raise SystemExit(NEG.verdict(_failed))
    sys.exit(1 if _failed else 0)
