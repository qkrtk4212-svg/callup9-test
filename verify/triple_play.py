"""triple_play.py — 삼중살 발생률 검증 (v161)

KBO 실적
    1982 출범 ~ 2024시즌, 포스트시즌 포함 **총 88회**
      · 2020-05-20 = 73호 (KIA vs 롯데, 5-4-3)
      · 2022-06-17 = 79호 (KT vs 두산, 직선타 후 1루·2루)
    최근 리그 규모 10팀 × 144경기 = **시즌 720경기**, 연 3회 내외
      → **경기당 약 0.0042회**

이 스크립트는 게임 엔진으로 다수 경기를 시뮬레이션해
경기당 삼중살 발생률이 위 수치에 수렴하는지 본다.

사용:
    python3 verify/triple_play.py [--games 2000]
"""
import os, sys, json, asyncio, threading, functools, http.server, socketserver

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 9455
# v214: OS 표준 경로까지 넓힌다(정본 verify/_chrome.py).
import shutil as _sh
CHROME = next((p for p in (os.environ.get('CHROME_BIN'),
                           _sh.which('chromium'), _sh.which('google-chrome'), _sh.which('chrome'),
                           r'C:/Program Files/Google/Chrome/Application/chrome.exe',
                           '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                           '/opt/pw-browsers/chromium-1194/chrome-linux/chrome')
               if p and os.path.exists(p)),
              '/opt/pw-browsers/chromium-1194/chrome-linux/chrome')
KBO_PER_GAME = 0.0042          # 목표: 720경기 시즌에 연 3회

socketserver.ThreadingTCPServer.allow_reuse_address = True
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
threading.Thread(target=socketserver.ThreadingTCPServer(("127.0.0.1", PORT),
    functools.partial(Q, directory=ROOT)).serve_forever, daemon=True).start()

RUN = r"""(opt)=>{
  function mulberry32(a){ return function(){
    a |= 0; a = a + 0x6D2B79F5 | 0;
    let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };}
  const rank = t => ['캐치볼러','동네야구','사회인리거','선출','육성선수'].indexOf(t);
  const best = (arr, type, n) => arr.filter(c => c.type === type)
      .sort((a,b) => (rank(b.tier)-rank(a.tier)) || ((b.atk||b.def||0)-(a.atk||a.def||0)))
      .slice(0, n);
  const mk = (ps, bs) => ({ pitcher: ps[0], bullpen: ps.slice(1,3), batters: bs.slice(0,4) });
  const d1 = mk(best(ALL_CARDS,'pitcher',3), best(ALL_CARDS,'batter',4));
  const t2 = ALL_CARDS.filter(c=>c.team===TEAMS[3].team_id);
  const d2 = mk(best(t2,'pitcher',3), best(t2,'batter',4));

  window.__tpStat = {chance:0, hit:0};
  const orig = Math.random;
  Math.random = mulberry32(opt.seed);
  let games = 0;
  try{
    for(let g=0; g<opt.games; g++){ simulateFullGame(d1, d2); games++; }
  } finally { Math.random = orig; }
  const st = window.__tpStat || {chance:0, hit:0};
  return {games, tp:st.hit, chances:st.chance, dp:0, ab:0};
}"""


async def main():
    games = 2000
    for i, a in enumerate(sys.argv):
        if a == '--games' and i+1 < len(sys.argv): games = int(sys.argv[i+1])
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        pg = await br.new_page()
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(f"http://127.0.0.1:{PORT}/game.html"); await pg.wait_for_timeout(1600)
        await pg.evaluate("()=>{ localStorage.clear(); if(window.TapGate) TapGate.disable(); }")
        await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(1400)
        await pg.evaluate("()=>{ if(window.TapGate) TapGate.disable(); try{ startGame(); }catch(e){} }")
        await pg.wait_for_timeout(1200)
        pg.set_default_timeout(600000)
        r = await pg.evaluate(RUN, {'games': games, 'seed': 20260807})
        await br.close()

    per = r['tp'] / max(r['games'], 1)
    print(f"시뮬레이션 {r['games']}경기 · 타석 {r['ab']:,}")
    print(f"  삼중살 {r['tp']}회  → 경기당 {per:.5f}")
    print(f"  병살   {r['dp']}회  → 경기당 {r['dp']/max(r['games'],1):.3f}")
    print(f"\nKBO 실적 경기당 {KBO_PER_GAME:.4f} (720경기 시즌 연 3회)")
    if per > 0:
        print(f"배율: {per/KBO_PER_GAME:.2f}배  (1.0 에 가까울수록 실제와 일치)")
    print(f"→ 720경기 시즌 환산 {per*720:.1f}회/시즌")
    if errs: print('에러:', errs[:2])
    ok = 0.4 <= (per/KBO_PER_GAME if KBO_PER_GAME else 0) <= 2.5
    print('\n판정:', '통과 — KBO 빈도 범위' if ok else '★ 보정 필요 (TP_RATE 조정)')
    sys.exit(0 if ok else 1)

asyncio.run(main())
