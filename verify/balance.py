"""balance.py — 덱 밸런스 회귀 (v145)

세트 효과·카드 수치를 바꿀 때마다 돌린다.

배경
    v113 이전의 STEP4 QA(12덱 × 400경기)는 **마스터 카드 오염 결함이 있던 상태**에서
    나온 수치다(`simulateFullGame` 이 ALL_CARDS 싱글턴을 복제하지 않아 세트 스탯이
    영구 누적됐다). v113 에서 고쳤지만 재측정을 하지 않았다. 이 스크립트가 그 공백을 메운다.

측정
    · 팀 풀세트 8덱 + 혼성덱 4종을 라운드로빈으로 붙인다
    · mulberry32 로 시드를 고정해 결정론적으로 재현된다
    · 승률 스프레드(최고−최저)가 목표 범위 안인지 본다

판정 기준
    · 팀덱 승률 스프레드 ≤ 20%p  (한 구단이 지배하지 않는다)
    · 혼성덱이 팀덱을 압도하지 않는다 (세트 효과가 유의미하다)
    · 어떤 덱도 승률 25% 미만 / 75% 초과가 아니다

사용:
    python3 verify/balance.py [--games 120] [--seed 20250806] [--json]
"""
import os, sys, json, asyncio, threading, functools, http.server, socketserver

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 9450
CHROME = (__import__("os").environ.get("CHROME_BIN") or __import__("shutil").which("chromium") or __import__("shutil").which("google-chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")

socketserver.ThreadingTCPServer.allow_reuse_address = True
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
threading.Thread(target=socketserver.ThreadingTCPServer(("127.0.0.1", PORT),
    functools.partial(Q, directory=ROOT)).serve_forever, daemon=True).start()

RUN = r"""(opt)=>{
  // ── mulberry32: 시드 고정 PRNG. 같은 시드면 같은 결과가 나온다 ──
  function mulberry32(a){ return function(){
    a |= 0; a = a + 0x6D2B79F5 | 0;
    let t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };}

  const byTeam = {};
  TEAMS.forEach(t => byTeam[t.team_id] = ALL_CARDS.filter(c => c.team === t.team_id));
  const rank = t => ['캐치볼러','동네야구','사회인리거','선출','육성선수'].indexOf(t);
  const best = (arr, type, n) => arr.filter(c => c.type === type)
      .sort((a,b) => (rank(b.tier)-rank(a.tier)) || ((b.atk||b.def||0)-(a.atk||a.def||0)))
      .slice(0, n);

  // 덱 = 선발 1 + 불펜 2 + 타자 4
  const mk = (ps, bs) => ({ pitcher: ps[0], bullpen: ps.slice(1,3), batters: bs.slice(0,4) });

  const decks = [];
  // ① 팀 풀세트 8덱 (같은 구단으로만 7장 → 5세트 발동)
  TEAMS.forEach(t => {
    const pool = byTeam[t.team_id];
    decks.push({ name: t.name, kind: 'team', deck: mk(best(pool,'pitcher',3), best(pool,'batter',4)) });
  });
  // ② 혼성덱 — 구단 무시하고 등급만 높게 (세트 효과 없음)
  const allP = best(ALL_CARDS, 'pitcher', 3), allB = best(ALL_CARDS, 'batter', 4);
  decks.push({ name: 'MIX(최고등급)', kind: 'mix', deck: mk(allP, allB) });
  // ③ DUAL — 두 구단 3+4 (3세트 두 개)
  const t1 = byTeam[TEAMS[4].team_id], t2 = byTeam[TEAMS[3].team_id];   // 거포제철 + 제구정밀
  decks.push({ name: 'DUAL(거포+제구)', kind: 'mix',
               deck: mk(best(t2,'pitcher',3), best(t1,'batter',4)) });
  // ④ MIX3 — 3구단 혼합
  decks.push({ name: 'MIX3', kind: 'mix',
               deck: mk([best(byTeam[TEAMS[3].team_id],'pitcher',1)[0],
                         best(byTeam[TEAMS[0].team_id],'pitcher',1)[0],
                         best(byTeam[TEAMS[6].team_id],'pitcher',1)[0]],
                        best(byTeam[TEAMS[4].team_id],'batter',4)) });
  // ⑤ LOW — 선출 이하만 (하한 확인용)
  const lowP = ALL_CARDS.filter(c=>c.type==='pitcher' && rank(c.tier)<=3);
  const lowB = ALL_CARDS.filter(c=>c.type==='batter'  && rank(c.tier)<=3);
  decks.push({ name: 'LOW(선출이하)', kind: 'low',
               deck: mk(best(lowP,'pitcher',3), best(lowB,'batter',4)) });

  const N = decks.length;
  const win = new Array(N).fill(0), lose = new Array(N).fill(0), draw = new Array(N).fill(0);
  const games = opt.games;
  const rnd = mulberry32(opt.seed);
  const origRandom = Math.random;
  Math.random = rnd;                       // 엔진 내부 난수를 시드로 고정

  let played = 0;
  try{
    for(let i=0;i<N;i++) for(let j=0;j<N;j++){
      if(i===j) continue;
      for(let g=0; g<games; g++){
        const r = simulateFullGame(decks[i].deck, decks[j].deck);
        played++;
        if(r.score1 > r.score2){ win[i]++; lose[j]++; }
        else if(r.score1 < r.score2){ lose[i]++; win[j]++; }
        else { draw[i]++; draw[j]++; }
      }
    }
  } finally { Math.random = origRandom; }

  const rows = decks.map((d,i)=>{
    const tot = win[i]+lose[i]+draw[i];
    return { name: d.name, kind: d.kind, w: win[i], l: lose[i], d: draw[i],
             rate: tot ? +(win[i]/tot*100).toFixed(1) : 0 };
  }).sort((a,b)=>b.rate-a.rate);

  // 마스터 오염 검사: 시뮬 후 카드 원본 스탯이 변했는가
  const sample = ALL_CARDS.filter(c=>c.team==='team_geopo' && c.type==='batter').slice(0,3)
                   .map(c=>({id:c.id, atk:c.atk, spd:c.spd}));

  return { rows, played, sample };
}"""

async def main():
    games = 120; seed = 20250806; as_json = '--json' in sys.argv
    for i, a in enumerate(sys.argv):
        if a == '--games' and i+1 < len(sys.argv): games = int(sys.argv[i+1])
        if a == '--seed'  and i+1 < len(sys.argv): seed  = int(sys.argv[i+1])

    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        pg = await br.new_page()
        errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(f"http://127.0.0.1:{PORT}/game.html"); await pg.wait_for_timeout(1500)
        await pg.evaluate("()=>{ localStorage.clear(); if(window.TapGate) TapGate.disable(); }")
        await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(1300)
        await pg.evaluate("()=>{ if(window.TapGate) TapGate.disable(); try{ startGame(); }catch(e){} }")
        await pg.wait_for_timeout(1200)
        # 시뮬레이션은 무겁다 — 타임아웃을 넉넉히
        pg.set_default_timeout(600000)
        res = await pg.evaluate(RUN, {'games': games, 'seed': seed})
        await br.close()

    rows = res['rows']
    team = [r for r in rows if r['kind'] == 'team']
    mix  = [r for r in rows if r['kind'] == 'mix']
    low  = [r for r in rows if r['kind'] == 'low']
    spread = round(max(r['rate'] for r in team) - min(r['rate'] for r in team), 1) if team else 0

    if as_json:
        print(json.dumps({'rows': rows, 'spread': spread, 'played': res['played'],
                          'sample': res['sample'], 'errors': errs[:3]}, ensure_ascii=False, indent=1))
        return

    print(f"덱 {len(rows)}개 · 카드당 {games}경기 · 총 {res['played']}경기 · 시드 {seed}\n")
    print(f"{'덱':<22}{'구분':<6}{'승':>6}{'무':>5}{'패':>6}{'승률':>8}")
    for r in rows:
        print(f"{r['name'][:20]:<22}{r['kind']:<6}{r['w']:>6}{r['d']:>5}{r['l']:>6}{r['rate']:>7}%")

    print(f"\n팀덱 승률 스프레드: {spread}%p")
    if mix: print(f"혼성덱 최고: {mix[0]['name']} {mix[0]['rate']}%")
    if low: print(f"LOW 덱: {low[0]['rate']}%")

    print("\n마스터 카드 오염 검사(시뮬 후 원본 스탯):")
    for s in res['sample']:
        print(f"   {s['id']}  atk {s['atk']}  spd {s['spd']}")

    fails = []
    if spread > 20: fails.append(f"팀덱 스프레드 {spread}%p > 20%p")
    if mix and team and mix[0]['rate'] > max(r['rate'] for r in team) + 10:
        fails.append(f"혼성덱이 팀덱을 {mix[0]['rate'] - max(r['rate'] for r in team):.1f}%p 압도")
    out = [r for r in rows if r['rate'] < 25 or r['rate'] > 75]
    for r in out: fails.append(f"{r['name']} 승률 {r['rate']}% (25~75% 밖)")
    if errs: fails.append(f"페이지 에러 {len(errs)}건")

    print()
    if fails:
        print("★ 판정 미달")
        for f in fails: print("   -", f)
        sys.exit(1)
    print("판정 통과 — 지배 전략 없음, 스프레드 허용 범위")

asyncio.run(main())
