# -*- coding: utf-8 -*-
"""verify_v239.py — 티어 · 승점 · 시즌 운영 (v239 · 사용자 지시 30차 2026-12-07)

기대값은 **지시문의 표**를 이 파일에 따로 적어 둔 것이다(게임 상수를 읽어 다시 비교하지 않는다).

규칙(순수 함수 · 페이지 안에서 부른다)
  R1 티어 표 — 진입점 0/100/250/450/700/1,000 · 챌린저 1,400 · 강등선 75/225/425/675/975 · TIER_TABLE · LB_TIER_STEP 이 같은 숫자
  R2 등락폭 — 승 +25 · 무 0 · 패 −10/−15/−20/−25/−25/−25(경기 시작 시 실제 승점 구간) · 최저 0점
  R3 승급 · 강등 — 진입점 도달 즉시 승급(초과 승점 유지) · 진입점 − 25 까지 유지 · 재승급은 원래 진입점 · 지시문의 예시(700 → 675 유지 → 650 골드)
  R4 시즌 초기화 — floor(승점 × 80 ÷ 100) · 지시문 표(450→360 … 2,000→1,600) · 정수
  R5 상대 수준 보정 — 기본은 꺼짐 · 켜면 +35/−15 · +25/−25 · +15/−35 로 대체(합산 아님)
  R6 챌린저 — 정원(첫 시즌 30 · 1% · 최소 1 · 최대 100) · 자격(1,400 · 30경기 · 14일 · 제재/테스트 제외) · 동점은 먼저 도달한 계정 · 공석 유지
  R7 매칭 — 후보 조건 여섯 가지 · ±100(20명 이상이면 멈춤) → ±150 → ±200 · 0명이면 시작 불가
  R8 옛 눈금 → 새 눈금(v238 까지의 세이브) — 같은 티어 · 구간 경계 유지
  R9 분기 시즌 — S1 = 2026년 4분기 · 경계는 분기 첫날 04:00 · 날짜(윤년 포함)
흐름(실제 화면)
  F1 v238 세이브를 읽으면 승점 · 티어가 새 눈금으로 한 번만 옮겨진다(저장 → 다시 읽어도 그대로)
  F2 실제 경기 한 판(매칭 → 대전 준비 → 경기 → 건너뛰기 → 결과) — 매칭 상대가 범위 안 · 플래티넘 700 패배 → 675 유지 · 결과 화면의 등락 표시
  F3 결과 처리 반복 — 675 패배 → 650 골드 강등 · 승리 675 골드 그대로 · 승리 700 재승급 · 실버(230점 = 브론즈 구간) 패배 → −15 · 0점 바닥
  F4 최초 티어 달성 보상 — 처음 닿은 티어에 한 번 · 강등 뒤 재승급에는 없음
  F5 분기가 바뀌면 80% 이월 · 기록실 시즌 마감 · 두 번 부르면 한 번만 · 두 분기 뒤면 두 번 적용
  F6 챌린저 — 자격을 채우면 다음 04시 심사에서 승급 · 그날은 져도 유지 · 경기 수 미달/14일 미접속이면 다이아몬드로(점수 그대로)
  F7 매칭 후보 0명 — 랭크 경기 시작 불가 알림 · 대전권 그대로 · 로비에 머문다
  F8 화면 — 티어 상세 창(등락폭 · 강등선 · 넘침 없음 390 폭) · 로비 진행 막대 · 더미 순위표의 티어가 승점과 맞다
  E  자바스크립트 오류 0

음성 대조 V239_NEGCTRL: nobuffer · keep50 · tierdelta · nomatchgate · noself · rewardtwice · chalnogames · nomigrate · noquarter
"""
import sys, json, time, os
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "verify"))
from _chrome import find_chrome
from _game_harness import serve, SETUP, FACEOFF_START_WORDS, CLICK_FACEOFF_START_JS
from _negctrl import Control
from playwright.sync_api import sync_playwright

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8993
LAUNCH = ["--no-sandbox", "--ignore-gpu-blocklist", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required"]
SHOTS = ROOT / "verify" / "v239-shots"

NEG = Control("V239", {
    "nobuffer": "강등 보호 구간을 0 으로(진입점 아래로 내려가면 바로 강등) — R3 · F2 가 울어야 한다",
    "keep50": "시즌 보전율을 50% 로 — R4 · F5 가 울어야 한다",
    "tierdelta": "등락폭을 '시작 승점 구간' 이 아니라 '지금 티어' 로 정한다 — F3 이 울어야 한다",
    "nomatchgate": "후보 0명이어도 경기를 시작한다 — F7 이 울어야 한다",
    "noself": "매칭 후보에서 본인 계정을 빼지 않는다 — R7 이 울어야 한다",
    "rewardtwice": "최초 달성 장부를 보지 않고 매번 준다 — F4 가 울어야 한다",
    "chalnogames": "챌린저 자격에서 시즌 30경기 조건을 뺀다 — R6 · F6 이 울어야 한다",
    "nomigrate": "옛 눈금 승점을 옮기지 않는다 — F1 이 울어야 한다",
    "noquarter": "시즌 번호가 늘 1(분기가 바뀌지 않는다) — R9 · F5 가 울어야 한다",
})
WANT = {"nobuffer": ["R3", "F2"], "keep50": ["R4", "F5"], "tierdelta": ["F3"], "nomatchgate": ["F7"], "noself": ["R7"],
        "rewardtwice": ["F4"], "chalnogames": ["R6", "F6"], "nomigrate": ["F1"], "noquarter": ["R9", "F5"]}
if NEG.on and NEG.m in WANT: NEG.expects(*WANT[NEG.m])
REWRITE = {
    "nobuffer": [("src/01-rank.js", "const RANK_DEMOTE_BUFFER = 25;", "const RANK_DEMOTE_BUFFER = 0;")],
    "keep50": [("src/01-rank.js", "const RANK_SEASON_KEEP_PCT = 80;", "const RANK_SEASON_KEEP_PCT = 50;")],
    "tierdelta": [("src/07-main.js", "rankApplyDelta(rpBefore, rankDelta(rpStart,", "rankApplyDelta(rpBefore, rankDelta(rankEntry(G.player.tier),")],
    "nomatchgate": [("src/03-ui.js", "    if(!m.ok){\n      gameToast('랭크 경기 시작 불가'", "    if(false){\n      gameToast('랭크 경기 시작 불가'")],
    "noself": [("src/01-rank.js", "if(!d || d.uid === myUid) return false;", "if(!d) return false;")],
    "rewardtwice": [("src/01-rank.js", "    if(list.indexOf(n) < 0){ list.push(n); out.push(n); }\n  }\n  return out;\n}\n\n/* 내 계정을", "    list.push(n); out.push(n);\n  }\n  return out;\n}\n\n/* 내 계정을")],
    "chalnogames": [("src/01-rank.js", "  if(rankInt(a.seasonGames) < RANK_CHAL.minGames) return false;", "")],
    "nomigrate": [("src/01-rank.js", "    p.points2 = rankMigrateLegacy(before);", "    p.points2 = before;")],
    "noquarter": [("src/13-season.js", "  return d.getFullYear() * 4 + Math.floor(d.getMonth() / 3) - (SEASON_FIRST.year * 4 + (SEASON_FIRST.quarter - 1)) + 1;", "  return 1;")],
}
#  대조마다 필요한 흐름만 돈다(경기를 치르는 흐름은 길다).
FLOWS = {"nobuffer": "RG", "keep50": "RS", "tierdelta": "G", "nomatchgate": "M", "noself": "R", "rewardtwice": "G",
         "chalnogames": "RC", "nomigrate": "L", "noquarter": "RS"}
RUN = FLOWS.get(NEG.m, "") if NEG.on else "RLGSCMU"

results = []
def ck(key, name, ok, detail=""):
    results.append((key, name, bool(ok), detail))
    print(("  PASS  " if ok else "  FAIL  ") + f"{key} {name}" + (("  — " + str(detail)[:400]) if (detail and not ok) else ""))

def open_page(br, vw=1280, vh=800, dsf=1):
    ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    if NEG.on and NEG.m in REWRITE:
        by = {}
        for f, a, b in REWRITE[NEG.m]: by.setdefault(f, []).append((a, b))
        def make_rw(pairs):
            def _rw(route):
                r = route.fetch(); body = r.text().replace("\r\n", "\n")
                for a, b in pairs:
                    if a in body: body = body.replace(a, b)
                    else: NEG.stale.append("잘라낼 계약 문자열이 소스에 없다: " + a[:60])
                hd = {k: v for k, v in r.headers.items() if k.lower() not in ("content-length", "content-encoding")}
                route.fulfill(status=r.status, headers=hd, body=body)
            return _rw
        for f, pairs in by.items(): pg.route("**/" + f, make_rw(pairs))
    pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(1500)
    pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){} G._openingStarted=true; goScreen('lobby');}"); pg.wait_for_timeout(200)
    pg.evaluate(SETUP); pg.evaluate("()=>goScreen('lobby')"); pg.wait_for_timeout(300)
    return ctx, pg, errs

CLEAR_TOAST = "()=>{ const n = document.querySelectorAll('.gdlg-wrap').length; document.querySelectorAll('.gdlg-wrap').forEach(e=>e.remove()); return n; }"
TOASTS = "()=>[...document.querySelectorAll('.gdlg-wrap')].map(e=>(e.querySelector('.gdlg-t')||{}).textContent + '|' + (e.querySelector('.gdlg-m')||{}).textContent)"

# ══════════════════════════ R: 규칙 ══════════════════════════
def flow_rules(br):
    ctx, pg, errs = open_page(br)
    # R1 — 지시문의 티어 표
    SPEC = [("아이언", 0, None), ("브론즈", 100, 75), ("실버", 250, 225), ("골드", 450, 425), ("플래티넘", 700, 675), ("다이아몬드", 1000, 975)]
    got = pg.evaluate("()=>({ t: RANK_TIERS.map(x=>[x.name, x.lo, rankDemoteLine(x.name)]), chal: [rankEntry('챌린저'), rankDemoteLine('챌린저')],"
                      " tt: TIER_TABLE.map(x=>[x.name, x.lo, x.hi]), step: LB_TIER_STEP })")
    want_tt = [["아이언", 0, 100], ["브론즈", 100, 250], ["실버", 250, 450], ["골드", 450, 700], ["플래티넘", 700, 1000], ["다이아몬드", 1000, 1400], ["챌린저", 1400, None]]
    want_step = [[n, lo, (hi if hi is not None else lo)] for n, lo, hi in want_tt]
    ck("R1", "티어 표(진입점 · 강등선 · 챌린저 1,400 · TIER_TABLE · LB_TIER_STEP)",
       got["t"] == [list(x) for x in SPEC] and got["chal"] == [1400, None] and got["tt"] == want_tt and got["step"] == want_step, json.dumps(got, ensure_ascii=False))
    # R2 — 등락폭(시작 승점 구간)
    cases = [(0, 25, 0, -10), (99, 25, 0, -10), (100, 25, 0, -15), (249, 25, 0, -15), (250, 25, 0, -20), (449, 25, 0, -20), (450, 25, 0, -25), (699, 25, 0, -25),
             (700, 25, 0, -25), (999, 25, 0, -25), (1000, 25, 0, -25), (1399, 25, 0, -25), (1400, 25, 0, -25), (5000, 25, 0, -25)]
    g = pg.evaluate("(ps)=>ps.map(p=>[p, rankDelta(p,'win'), rankDelta(p,'draw'), rankDelta(p,'lose')])", [c[0] for c in cases])
    floor = pg.evaluate("()=>[rankApplyDelta(5,-10), rankApplyDelta(0,-10), rankApplyDelta(10,-10), rankApplyDelta(90,25)]")
    ck("R2", "등락폭 승 +25 · 무 0 · 패 −10/−15/−20/−25 (구간 경계 14점) · 최저 0점", g == [list(c) for c in cases] and floor == [0, 0, 0, 115], json.dumps([g, floor]))
    # R3 — 승급 · 강등
    seq = pg.evaluate("""()=>{ const out = {};
      out.ex = (()=>{ let t = '플래티넘', p = 700; const s = [];
        p = rankApplyDelta(p, rankDelta(p,'lose')); t = rankResolveTier(t, p); s.push([p, t]);
        p = rankApplyDelta(p, rankDelta(p,'lose')); t = rankResolveTier(t, p); s.push([p, t]);
        p = rankApplyDelta(p, rankDelta(p,'win'));  t = rankResolveTier(t, p); s.push([p, t]);
        p = rankApplyDelta(p, rankDelta(p,'win'));  t = rankResolveTier(t, p); s.push([p, t]); return s; })();
      out.keep = [['브론즈',75],['브론즈',74],['실버',225],['실버',224],['골드',425],['골드',424],['플래티넘',675],['플래티넘',674],['다이아몬드',975],['다이아몬드',974],['아이언',0]]
                 .map(([t,p])=>rankResolveTier(t,p));
      out.up = [['아이언',99],['아이언',100],['아이언',120],['브론즈',249],['브론즈',250],['골드',699],['골드',700],['플래티넘',1000],['다이아몬드',1400],['다이아몬드',9999],['아이언',460]]
                 .map(([t,p])=>rankResolveTier(t,p));
      out.chal = [rankResolveTier('챌린저', 0), rankResolveTier('챌린저', 2000)];
      return out; }""")
    ok = (seq["ex"] == [[675, "플래티넘"], [650, "골드"], [675, "골드"], [700, "플래티넘"]]
          and seq["keep"] == ["브론즈", "아이언", "실버", "브론즈", "골드", "실버", "플래티넘", "골드", "다이아몬드", "플래티넘", "아이언"]
          and seq["up"] == ["아이언", "브론즈", "브론즈", "브론즈", "실버", "골드", "플래티넘", "다이아몬드", "다이아몬드", "다이아몬드", "골드"]
          and seq["chal"] == ["챌린저", "챌린저"])
    ck("R3", "승급 즉시(초과 유지) · 진입점−25 까지 유지 · 그 미만 강등 · 재승급은 원래 진입점 · 예시 700→675→650", ok, json.dumps(seq, ensure_ascii=False))
    # R4 — 시즌 초기화 80%
    table = {450: 360, 700: 560, 1000: 800, 1400: 1120, 2000: 1600, 0: 0, 1: 0, 4: 3, 5: 4, 99: 79, 999: 799, 1234567: 987653, 2147483647: 1717986917}
    g = pg.evaluate("(ps)=>ps.map(p=>[p, rankSeasonCarry(p), Number.isInteger(rankSeasonCarry(p))])", list(table.keys()))
    ck("R4", "시즌 초기화 floor(승점×80÷100) — 지시문 표 5행 + 정수 경계", all(v == table[p] and i for p, v, i in g), json.dumps(g))
    # R5 — 상대 수준 보정
    g = pg.evaluate("""()=>{ const off = [rankDelta(50,'win','strong'), rankDelta(50,'lose','weak'), RANK_OPP_ADJUST_ENABLED];
      RANK_OPP_ADJUST_ENABLED = true;
      const on = ['strong','even','weak'].map(l=>[rankDelta(50,'win',l), rankDelta(50,'lose',l), rankDelta(800,'win',l), rankDelta(800,'lose',l), rankDelta(800,'draw',l)]);
      const none = [rankDelta(50,'win',null), rankDelta(50,'lose',null)];
      RANK_OPP_ADJUST_ENABLED = false; return { off, on, none }; }""")
    ck("R5", "상대 수준 보정 — 기본 꺼짐 · 켜면 +35/−15 · +25/−25 · +15/−35 로 대체(합산 아님)",
       g["off"] == [25, -10, False] and g["on"] == [[35, -15, 35, -15, 0], [25, -25, 25, -25, 0], [15, -35, 15, -35, 0]] and g["none"] == [25, -10], json.dumps(g))
    # R6 — 챌린저
    g = pg.evaluate("""()=>{ const D = 86400000, now = 2e12; const out = {};
      out.quota = [rankChallengerQuota(0,true), rankChallengerQuota(99999,true), rankChallengerQuota(0,false), rankChallengerQuota(99,false), rankChallengerQuota(250,false),
                   rankChallengerQuota(3000,false), rankChallengerQuota(10000,false), rankChallengerQuota(20000,false)];
      const base = { points:1400, seasonGames:30, lastGameAt: now - 14*D, sanctioned:false, test:false };
      const v = (o)=>rankChallengerEligible(Object.assign({}, base, o), now);
      out.elig = [v({}), v({points:1399}), v({seasonGames:29}), v({lastGameAt: now - 14*D - 1}), v({lastGameAt:0}), v({sanctioned:true}), v({test:true})];
      out.active = [rankIsActiveAccount({prevSeasonGames:30}), rankIsActiveAccount({prevSeasonGames:29}), rankIsActiveAccount({prevSeasonGames:90, sanctioned:true}), rankIsActiveAccount({prevSeasonGames:90, test:true})];
      const A = (uid, points, reachedAt, o)=>Object.assign({ uid, points, reachedAt, seasonGames:40, lastGameAt: now - D }, o||{});
      const list = [A('a',1500,300), A('b',1600,900), A('c',1500,100), A('d',1500,200), A('e',2000,1,{seasonGames:10}), A('f',1399,1), A('g',1450,5)];
      out.set3 = rankChallengerSet(list, 3, now); out.set30 = rankChallengerSet(list, 30, now); out.set0 = rankChallengerSet(list, 0, now);
      return out; }""")
    ok = (g["quota"] == [30, 30, 1, 1, 2, 30, 100, 100] and g["elig"] == [True, False, False, False, False, False, False] and g["active"] == [True, False, False, False]
          and g["set3"] == ["b", "c", "d"] and g["set30"] == ["b", "c", "d", "a", "g"] and g["set0"] == [])
    ck("R6", "챌린저 — 정원(30 · 1% · 1~100) · 자격 조건 · 동점은 먼저 도달 · 자격자 부족이면 공석", ok, json.dumps(g))
    # R7 — 매칭
    g = pg.evaluate("""()=>{ const out = {};
      const D = (uid, points, o)=>Object.assign({ uid, points, rulesVersion: RANK_RULES_VERSION, starters:1, batters:4, bullpen:2, verified:true, sanctioned:false, test:false, latest:true }, o||{});
      const e = (o, uid)=>rankMatchEligible(D(uid||'x', 500, o), 'me');
      out.elig = [e({}), e({}, 'me'), e({rulesVersion: RANK_RULES_VERSION - 1}), e({starters:0}), e({starters:2}), e({batters:3}), e({batters:5}), e({bullpen:0}), e({bullpen:1}), e({bullpen:3}),
                  e({verified:false}), e({sanctioned:true}), e({test:true}), e({latest:false})];
      const many = (n, pts, tag)=>Array.from({length:n}, (_, i)=>D(tag + i, pts));
      const run = (decks)=>{ const r = rankMatchSearch(500, 'me', decks); return [r.stage, r.range, r.candidates.length, r.ok]; };
      out.s1 = run(many(20, 600, 'a').concat(many(50, 650, 'b')));                       // 1차에 20명 → 거기서 멈춤(±150 의 50명은 보지 않는다)
      out.s1edge = run(many(10, 400, 'a').concat(many(10, 600, 'b'), many(5, 601, 'c')));   // 경계 ±100 포함 · 101 은 제외
      out.s2 = run(many(19, 600, 'a').concat(many(1, 350, 'b'), many(9, 700, 'c')));     // 1차 19명 → 2차(±150) 20명에서 멈춤
      out.s3 = run(many(5, 550, 'a').concat(many(3, 300, 'b'), many(2, 701, 'c')));      // 2차도 부족 → 3차(±200) 유지: 8명(701 은 범위 밖)
      out.s3one = run(many(1, 700, 'a').concat(many(40, 705, 'b')));                     // 3차에 1명 → 선정
      out.none = run(many(40, 701, 'a').concat([D('me', 500), D('s', 500, {sanctioned:true}), D('o', 500, {latest:false})]));   // 0명 → 시작 불가
      return out; }""")
    ok = (g["elig"] == [True, False, False, False, False, False, False, True, True, False, False, False, False, False]
          and g["s1"] == [1, 100, 20, True] and g["s1edge"] == [1, 100, 20, True] and g["s2"] == [2, 150, 20, True]
          and g["s3"] == [3, 200, 8, True] and g["s3one"] == [3, 200, 1, True] and g["none"] == [3, 200, 0, False])
    ck("R7", "매칭 — 후보 조건 · ±100(20명) → ±150 → ±200 · 1명 이상이면 선정 · 0명이면 불가", ok, json.dumps(g))
    # R8 — 옛 눈금
    mig = {0: 0, 5: 50, 9: 90, 10: 100, 20: 175, 29: 242, 30: 250, 45: 350, 59: 443, 60: 450, 80: 575, 99: 693, 100: 700, 125: 850, 149: 994, 150: 1000, 175: 1200, 199: 1392, 200: 1400, 260: 1550}
    g = pg.evaluate("(ps)=>ps.map(p=>[p, rankMigrateLegacy(p), rankTierByPoints(rankMigrateLegacy(p))])", list(mig.keys()))
    old_tier = lambda p: "아이언" if p < 10 else "브론즈" if p < 30 else "실버" if p < 60 else "골드" if p < 100 else "플래티넘" if p < 150 else "다이아몬드"
    ck("R8", "옛 눈금 → 새 눈금 — 같은 티어(옛 챌린저는 다이아몬드 구간 1,400+) · 경계 유지", all(v == mig[p] and t == old_tier(p) for p, v, t in g), json.dumps(g, ensure_ascii=False))
    # R9 — 분기 시즌
    g = pg.evaluate("""()=>{ const at = (y,m,d,h,mi)=>new Date(y, m-1, d, h||0, mi||0).getTime(); const real = Api.now; const out = {};
      out.no = [at(2026,10,1,4), at(2026,12,7,12), at(2026,12,31,23,59), at(2027,1,1,3,59), at(2027,1,1,4), at(2027,3,31,23), at(2027,4,1,3,59), at(2027,4,1,4), at(2027,7,1,4), at(2027,10,1,4), at(2028,1,1,4)].map(seasonNoAt);
      out.defs = [1,2,3,4,5,6,10].map(n=>{ const d = seasonDefByNo(n); return [d.id, d.start, d.end, d.name]; });
      const cur = (t)=>{ Api.now = ()=>t; const c = Season.current(); return [c.id, c.status]; };
      out.cur = [cur(at(2026,9,30,12)), cur(at(2026,12,7,12)), cur(at(2027,1,1,3,59)), cur(at(2027,1,1,4)), cur(at(2027,5,15,12)), cur(at(2028,2,29,12))];
      Api.now = real; return out; }""")
    ok = (g["no"] == [1, 1, 1, 1, 2, 2, 2, 3, 4, 5, 6]
          and g["defs"] == [["S1", "2026-10-01", "2026-12-31", "베타 시즌 1"], ["S2", "2027-01-01", "2027-03-31", "2027 1분기 시즌"], ["S3", "2027-04-01", "2027-06-30", "2027 2분기 시즌"],
                            ["S4", "2027-07-01", "2027-09-30", "2027 3분기 시즌"], ["S5", "2027-10-01", "2027-12-31", "2027 4분기 시즌"], ["S6", "2028-01-01", "2028-03-31", "2028 1분기 시즌"],
                            ["S10", "2029-01-01", "2029-03-31", "2029 1분기 시즌"]]
          and g["cur"] == [["S1", "upcoming"], ["S1", "active"], ["S1", "active"], ["S2", "active"], ["S3", "active"], ["S6", "active"]])
    ck("R9", "분기 시즌 — S1 = 2026 4분기 · 경계는 분기 첫날 04:00 · 번호에서 날짜", ok, json.dumps(g, ensure_ascii=False))
    ctx.close(); return errs

# ══════════════════════════ F1: 옛 세이브 ══════════════════════════
def flow_legacy(br):
    ctx, pg, errs = open_page(br)
    g = pg.evaluate("""()=>{ const out = {};
      const snap = (pts, tier)=>{ G.rank = null; applyProfile({ v:111, player:{ points2:pts, tier } }); return [G.player.points2, G.player.tier, G.rank && G.rank.scale]; };
      out.a = snap(120, '플래티넘'); out.b = snap(8, '아이언'); out.c = snap(230, '챌린저'); out.d = snap(60, '골드');
      out.keep = (()=>{ G.rank = null; applyProfile({ v:111, player:{ points2:120, tier:'플래티넘' } }); const r = JSON.parse(JSON.stringify(G.rank));
                        applyProfile({ v:111, player:{ points2:G.player.points2, tier:G.player.tier }, rank:r }); return [G.player.points2, G.player.tier]; })();
      saveGame(); return out; }""")
    pg.wait_for_timeout(400)
    pg.reload(wait_until="load"); pg.wait_for_timeout(1500)
    #  새 문서에서 세이브를 읽는다(startGame 과 같은 길: Api.loadProfile → applyProfile)
    after = pg.evaluate("()=>Api.loadProfile().then(r=>{ if(r.data.source === 'save') applyProfile(r.data.profile); return [G.player.points2, G.player.tier, G.rank && G.rank.scale, !!(G.rank && G.rank.migrated), r.data.source]; })")
    ok = (g["a"] == [820, "플래티넘", 2] and g["b"] == [80, "아이언", 2] and g["c"] == [1475, "다이아몬드", 2] and g["d"] == [450, "골드", 2]
          and g["keep"] == [820, "플래티넘"] and after == [820, "플래티넘", 2, True, "save"])
    ck("F1", "v238 세이브 — 승점이 새 눈금으로 한 번만 옮겨진다(120→820 플래티넘 · 옛 챌린저는 다이아몬드부터) · 저장 뒤 다시 읽어도 그대로", ok, json.dumps([g, after], ensure_ascii=False))
    ctx.close(); return errs

# ══════════════════════════ F2~F4: 경기 결과 ══════════════════════════
FORCE = """(o)=>{ window.__force = o; if(!window.__sr){ window.__sr = window.showResult;
  window.showResult = function(){ const f = window.__force, r = G.battle && G.battle.result;
    if(f && r){ if(f === 'win'){ r.score1 = 5; r.score2 = 1; } else if(f === 'lose'){ r.score1 = 1; r.score2 = 5; } else { r.score1 = 2; r.score2 = 2; } }
    return window.__sr.apply(this, arguments); }; } }"""
#  결과 처리만 다시 — 경기를 또 치르지 않고 showResult 를 같은 경기 자료로 다시 부른다(등락 · 티어 · 보상 · 결과 화면까지 실제 경로).
REPLAY = """(a)=>{ document.querySelectorAll('.gdlg-wrap').forEach(e=>e.remove());
  if(a.tier != null) G.player.tier = a.tier; if(a.points != null) G.player.points2 = a.points;
  G.battle.rankStart = (a.start != null) ? a.start : G.player.points2;
  window.__force = a.outcome; window.__p0 = G.player.points; goScreen('game'); gamePlaying = true; gameSkipped = true; showResult(); }"""
STATE = """()=>({ points2: G.player.points2, tier: G.player.tier, scr: currentScreen(), dP: G.player.points - (window.__p0||0),
  shown: (document.getElementById('post-rating-reward')||{}).textContent, tierShown: (()=>{ const w = document.getElementById('post-tier-change-wrap'); return (w && !w.hidden) ? document.getElementById('post-tier-change').textContent : null; })(),
  games: G.rank.seasonGames, ach: (G.rank.achieved[G.rank.seasonId]||[]).slice(),
  toasts: [...document.querySelectorAll('.gdlg-wrap')].map(e=>(e.querySelector('.gdlg-t')||{}).textContent + '|' + (e.querySelector('.gdlg-m')||{}).textContent) })"""

def wait_result(pg, timeout=40):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pg.evaluate("()=>currentScreen()==='result' && !gamePlaying && !document.getElementById('tier-up-fx')"): pg.wait_for_timeout(500); return True
        #  티어 변경 연출은 눌러야 넘어간다(한 번 = 끝 상태로 · 또 한 번 = 닫기 · 그냥 두면 24.6초)
        #  경기 종료 연출도 같다(끝 상태가 된 뒤 누르면 닫힌다 · 그냥 두면 20초)
        pg.evaluate("()=>{ const e = document.getElementById('tier-up-fx') || document.querySelector('#game-end-fx.ge-settled'); if(e) e.dispatchEvent(new PointerEvent('pointerdown', { bubbles:true })); }")
        pg.wait_for_timeout(200)
    return False

def replay(pg, **a):
    t0 = time.time(); pg.evaluate(REPLAY, a)
    ok = wait_result(pg, 25); pg.wait_for_timeout(400)
    st = pg.evaluate(STATE); st["reached"] = ok; st["sec"] = round(time.time() - t0, 1)
    print(f"        (결과 처리 {a.get('outcome')} {st['sec']}s → {st['points2']} {st['tier']})")
    return st

def flow_games(br):
    ctx, pg, errs = open_page(br)
    do_f2 = (not NEG.on) or NEG.m == "nobuffer"
    do_f3 = (not NEG.on) or NEG.m == "tierdelta"
    do_f4 = (not NEG.on) or NEG.m == "rewardtwice"
    # ── F2: 실제 한 판 — 플래티넘 700 에서 시작해 진다 ──
    pg.evaluate("()=>{ G.player.tier='플래티넘'; G.player.points2=700; rankState().achieved[rankSeasonIdNow()] = ['아이언','브론즈','실버','골드','플래티넘']; G.player.tickets=5; saveGame(); }")
    pg.evaluate(FORCE, "lose")
    t0 = pg.evaluate("()=>G.player.tickets")
    pg.evaluate("()=>startBattle()")
    entered = False; t = 0; match = None
    while t < 40000:
        scr = pg.evaluate("()=>currentScreen()")
        if scr == 'faceoff' and pg.evaluate("()=>!!(G.battle && G.battle.playerDeck)"):
            if match is None: match = pg.evaluate("()=>({ m: G.battle.match, start: G.battle.rankStart, tix: G.player.tickets })")
            pg.evaluate(CLICK_FACEOFF_START_JS, list(FACEOFF_START_WORDS))
        if scr == 'game': entered = True; break
        pg.wait_for_timeout(400); t += 400
    pg.wait_for_timeout(1500)
    pg.evaluate("()=>{ window.__p0 = G.player.points; skipGame(); }")
    t_skip = time.time(); reached = wait_result(pg, 60); pg.wait_for_timeout(500)
    print(f"        (실제 한 판: 진입 {t/1000:.1f}s · 건너뛰기 → 결과 {time.time() - t_skip:.1f}s)")
    st = pg.evaluate(STATE)
    m = (match or {}).get("m") or {}
    mok = bool(m) and m.get("uid") not in (None, "me") and abs(m.get("points", -9999) - 700) <= m.get("range", 0) and m.get("range") in (100, 150, 200) and (match or {}).get("start") == 700 and (match or {}).get("tix") == t0 - 1
    if do_f2:
        ck("F2", "실제 한 판 — 매칭 상대가 승점 범위 안 · 대전권 1장 · 플래티넘 700 패배 → 675 · 티어 유지 · 결과 화면 −25",
           entered and reached and mok and st["points2"] == 675 and st["tier"] == "플래티넘" and st["shown"] == "-25" and st["tierShown"] is None and st["games"] >= 1,
           json.dumps(dict(entered=entered, reached=reached, match=match, st=st), ensure_ascii=False))
    if not (entered and reached):
        if do_f3: ck("F3", "결과 처리 반복", False, "첫 경기가 결과 화면에 닿지 못했다")
        if do_f4: ck("F4", "최초 티어 달성 보상", False, "첫 경기가 결과 화면에 닿지 못했다")
        ctx.close(); return errs
    # ── F3: 결과 처리 반복 ──
    if do_f3:
        a = replay(pg, outcome="lose", tier="플래티넘", points=675)                    # → 650 골드 강등
        b = replay(pg, outcome="win")                                                   # 650 → 675 골드 그대로(재승급은 700)
        c = replay(pg, outcome="win")                                                   # 675 → 700 플래티넘 재승급
        d = replay(pg, outcome="lose", tier="실버", points=230)                         # 보호 중(브론즈 구간) → −15 → 215 → 브론즈
        e = replay(pg, outcome="lose", tier="아이언", points=5)                         # 0점 바닥 — 실제로 바뀐 양 −5
        f = replay(pg, outcome="draw", tier="골드", points=500)                         # 무 0
        g = replay(pg, outcome="win", tier="실버", points=440)                          # 440 → 465 골드 · 초과 15 유지
        h = replay(pg, outcome="lose", tier="브론즈", points=110, start=260)            # 시작 승점 260(실버 구간)으로 잡힌 경기 → −20
        ok = (a["points2"] == 650 and a["tier"] == "골드" and a["tierShown"] == "플래티넘 → 골드" and a["shown"] == "-25"
              and b["points2"] == 675 and b["tier"] == "골드" and b["shown"] == "+25"
              and c["points2"] == 700 and c["tier"] == "플래티넘"
              and d["points2"] == 215 and d["tier"] == "브론즈" and d["shown"] == "-15"
              and e["points2"] == 0 and e["tier"] == "아이언" and e["shown"] == "-5"
              and f["points2"] == 500 and f["shown"] == "0"
              and g["points2"] == 465 and g["tier"] == "골드"
              and h["points2"] == 90 and h["shown"] == "-20"
              and all(x["reached"] for x in (a, b, c, d, e, f, g, h)))
        ck("F3", "결과 처리 — 675 패 → 650 골드 · 승 675 골드 · 승 700 재승급 · 실버 230 패 −15 → 브론즈 · 0점 바닥 · 무 0 · 초과 유지 · 시작 승점 구간",
           ok, json.dumps([[x["points2"], x["tier"], x["shown"], x["tierShown"], x["reached"]] for x in (a, b, c, d, e, f, g, h)], ensure_ascii=False))
    # ── F4: 최초 달성 보상 ──
    if do_f4:
        pg.evaluate("()=>{ G.player.tier='아이언'; G.player.points2=75; rankState().achieved[rankSeasonIdNow()] = ['아이언']; }")
        a = replay(pg, outcome="win")                                                   # 100 브론즈 — 처음 → 보상
        base_win = pg.evaluate("()=>applyTierBonus(250,'아이언')")
        first = pg.evaluate("()=>RANK_FIRST_REWARD['브론즈'].points")
        replay(pg, outcome="lose"); replay(pg, outcome="lose"); b2 = replay(pg, outcome="lose")   # 100 → 85 → 75(유지) → 65 아이언 강등
        replay(pg, outcome="win"); c2 = replay(pg, outcome="win")                       # 90 → 115 브론즈 재승급 — 보상 없음
        win_iron = pg.evaluate("()=>applyTierBonus(250,'아이언')")
        again = pg.evaluate("()=>Api.claimTierReward().then(r=>[r.ok, r.data.tiers.length, r.data.points])")
        ok = (a["tier"] == "브론즈" and a["dP"] == base_win + first and "브론즈" in a["ach"] and any("최초 티어 달성 보상" in x for x in a["toasts"])
              and b2["tier"] == "아이언" and b2["points2"] == 65
              and c2["tier"] == "브론즈" and c2["points2"] == 115 and c2["dP"] == win_iron and not any("최초 티어 달성 보상" in x for x in c2["toasts"])
              and again == [True, 0, 0])
        ck("F4", "최초 티어 달성 보상 — 처음 닿은 브론즈에 한 번 · 강등 뒤 재승급에는 없음 · 다시 청구해도 0",
           ok, json.dumps(dict(a=[a["tier"], a["dP"], a["ach"], a["toasts"]], b2=[b2["tier"], b2["points2"]], c2=[c2["tier"], c2["points2"], c2["dP"], c2["toasts"]], again=again, base=base_win, first=first), ensure_ascii=False))
    ctx.close(); return errs

# ══════════════════════════ F5: 분기 이월 ══════════════════════════
def flow_season(br):
    ctx, pg, errs = open_page(br)
    g = pg.evaluate("""()=>{ const at = (y,m,d,h)=>new Date(y, m-1, d, h||12).getTime(); const real = Api.now; const out = {};
      const clear = ()=>document.querySelectorAll('.gdlg-wrap').forEach(e=>e.remove());
      const toasts = ()=>[...document.querySelectorAll('.gdlg-wrap')].map(e=>(e.querySelector('.gdlg-t')||{}).textContent + '|' + (e.querySelector('.gdlg-m')||{}).textContent);
      Api.now = ()=>at(2026,12,7); rankTick(); clear();
      G.player.points2 = 1010; G.player.tier = '다이아몬드'; const r = rankState(); r.seasonGames = 12; r.achieved[r.seasonId] = ['아이언','브론즈','실버','골드','플래티넘','다이아몬드'];
      ensureCareer().seasonGames = 3; const c0 = ensureCareer().season, n0 = ensureCareer().seasons.length;
      out.same = rankTick() === null && G.player.points2 === 1010;                                     // 같은 분기 — 그대로
      Api.now = ()=>at(2026,12,31,23); out.dec31 = rankTick() === null && G.player.points2 === 1010;   // 12/31 밤 — 아직 S1
      Api.now = ()=>at(2027,1,1,3); out.jan1_3 = rankTick() === null && G.player.points2 === 1010;     // 1/1 03시 — 아직 S1
      Api.now = ()=>at(2027,1,1,5); const c = rankTick();
      out.carry = c && [c.from, c.to, c.tierFrom, c.tierTo, c.seasons, c.season];
      out.after = [G.player.points2, G.player.tier, r.seasonId, r.seasonGames, (r.achieved[r.seasonId]||[]).slice()];
      out.career = [ensureCareer().season - c0, ensureCareer().seasons.length - n0, ensureCareer().seasonGames, (ensureCareer().seasons[0]||{}).rpBefore, (ensureCareer().seasons[0]||{}).rpAfter];
      out.toast = toasts(); clear();
      out.again = rankTick() === null && G.player.points2 === out.after[0];                            // 같은 시즌에 다시 — 한 번만
      G.player.points2 = 2000; G.player.tier = '챌린저';
      Api.now = ()=>at(2027,7,2,12); const c2 = rankTick();                                            // S2 → S4 : 두 분기 = 80% 두 번
      out.two = c2 && [c2.from, c2.to, c2.seasons, G.player.points2, G.player.tier, r.seasonId];
      out.idle = [ensureCareer().season - c0, ensureCareer().seasons.length - n0];                     // 경기 없이 지난 분기는 기록실 시즌으로 남기지 않는다
      clear(); Api.now = real; return out; }""")
    ok = (g["same"] and g["dec31"] and g["jan1_3"] and g["carry"] == [1010, 808, "다이아몬드", "플래티넘", 1, "S2"]
          and g["after"] == [808, "플래티넘", "S2", 0, ["아이언", "브론즈", "실버", "골드", "플래티넘"]]
          and g["career"][0] == 1 and g["career"][1] == 1 and g["career"][2] == 0 and g["career"][3] == 1010 and g["career"][4] == 808
          and any("시즌 종료" in x and "1,010" in x and "808" in x and "80%" in x for x in g["toast"]) and g["again"]
          and g["two"] == [2000, 1280, 2, 1280, "다이아몬드", "S4"] and g["idle"] == [1, 1])
    ck("F5", "분기가 바뀌면 80% 이월(1,010 → 808 플래티넘) · 1/1 04시 경계 · 기록실 시즌 마감 · 알림 · 한 번만 · 두 분기면 두 번(2,000 → 1,280)", ok, json.dumps(g, ensure_ascii=False))
    ctx.close(); return errs

# ══════════════════════════ F6: 챌린저 ══════════════════════════
def flow_challenger(br):
    ctx, pg, errs = open_page(br)
    g = pg.evaluate("""async ()=>{ const D = 86400000, T0 = new Date(2026,11,7,12).getTime(); const real = Api.now; const out = {}; let now = T0; Api.now = ()=>now;
      const clear = ()=>document.querySelectorAll('.gdlg-wrap').forEach(e=>e.remove());
      const wait = (ms)=>new Promise(r=>setTimeout(r, ms));
      const tick = async ()=>{ rankTick(); await wait(120); const t = [...document.querySelectorAll('.gdlg-wrap')].map(e=>(e.querySelector('.gdlg-t')||{}).textContent); clear(); return t; };
      rankTick(); await wait(60); clear();
      const r = rankState(); r.achieved[r.seasonId] = ['아이언','브론즈','실버','골드','플래티넘','다이아몬드'];
      // ① 승점만 채움(경기 수 미달) → 다음 04시 심사에서도 다이아몬드
      G.player.points2 = 2700; G.player.tier = '다이아몬드'; r.seasonGames = 29; r.lastGameAt = now; r.reachedAt = now; r.chalDay = null;
      out.t1 = await tick(); out.s1 = [G.player.tier, G.player.points2];
      // ② 같은 날 30경기를 채워도 심사는 하루 한 번(04시) — 그날은 그대로
      r.seasonGames = 30; out.t2 = await tick(); out.s2 = G.player.tier;
      // ③ 다음 날 04시가 지나면 승급 + 최초 달성 보상
      const p0 = G.player.points; now = T0 + D; out.t3 = await tick(); await wait(120); clear(); out.s3 = [G.player.tier, G.player.points - p0, (r.achieved[r.seasonId]||[]).indexOf('챌린저') >= 0];
      const st = await Api.fetchChallenger(); out.st = [st.data.challenger, st.data.rank, st.data.quota, st.data.filled <= st.data.quota];
      // ④ 그날 져서 점수가 내려가도 챌린저는 유지(재심사는 다음 04시)
      G.player.points2 = 1300; updateTier(); out.s4 = G.player.tier; G.player.points2 = 2700;
      // ⑤ 15일 동안 경기 없음 → 재심사에서 다이아몬드로 · 점수 그대로 · 보상 다시 없음
      now = T0 + D + 15 * D; out.t5 = await tick(); out.s5 = [G.player.tier, G.player.points2];
      // ⑥ 다시 경기 → 다음 날 재승급 · 최초 보상은 다시 주지 않는다
      r.lastGameAt = now; const p1 = G.player.points; now += D; out.t6 = await tick(); await wait(120); clear(); out.s6 = [G.player.tier, G.player.points - p1];
      // ⑦ 정원 밖(1,400점 · 자격은 채움) — 순위가 정원 안일 때만 챌린저
      G.player.tier = '다이아몬드'; G.player.points2 = 1400; r.reachedAt = now; r.lastGameAt = now; now += D; await tick();
      const s7 = await Api.fetchChallenger(); out.s7 = [G.player.tier === '챌린저', s7.data.challenger, s7.data.eligible, s7.data.rank, s7.data.quota, s7.data.filled];
      Api.now = real; return out; }""")
    reward = pg.evaluate("()=>RANK_FIRST_REWARD['챌린저'].points")
    ok = (g["s1"] == ["다이아몬드", 2700] and g["s2"] == "다이아몬드"
          and g["s3"] == ["챌린저", reward, True] and "챌린저 승급" in g["t3"] and g["st"] == [True, 1, 30, True]
          and g["s4"] == "챌린저" and g["s5"] == ["다이아몬드", 2700] and "챌린저 자격 재심사" in g["t5"]
          and g["s6"] == ["챌린저", 0]
          and g["s7"][0] == g["s7"][1] and g["s7"][2] is True and (g["s7"][1] == (g["s7"][3] is not None)) and g["s7"][4] == 30 and g["s7"][5] <= 30)
    ck("F6", "챌린저 — 30경기 미달이면 다이아몬드 · 심사는 하루 한 번(04시) · 통과하면 승급 + 보상 1회 · 그날은 유지 · 14일 미접속이면 다이아몬드(점수 그대로) · 정원 30", ok, json.dumps(g, ensure_ascii=False))
    ctx.close(); return errs

# ══════════════════════════ F7: 후보 0명 ══════════════════════════
def flow_nomatch(br):
    ctx, pg, errs = open_page(br)
    pg.evaluate("()=>{ G.player.points2 = 9000; G.player.tier = '다이아몬드'; G.player.tickets = 5; rankState().chalDay = lbToday(); goScreen('lobby'); }")
    pg.evaluate(CLEAR_TOAST)
    pg.evaluate("()=>startBattle()"); pg.wait_for_timeout(2500)
    g = pg.evaluate("()=>({ tix: G.player.tickets, scr: currentScreen(), wipe: !!document.getElementById('flag-wipe') && !!document.getElementById('flag-wipe').dataset.state, starting: _battleStarting, toasts: " + TOASTS[4:] + " })")
    ck("F7", "후보 0명(승점 9,000) — '랭크 경기 시작 불가' 알림 · 대전권 그대로 · 로비 · 깃발 전환 없음 · 다시 누를 수 있다",
       g["tix"] == 5 and g["scr"] == "lobby" and not g["wipe"] and g["starting"] is False and any("랭크 경기 시작 불가" in x for x in g["toasts"]), json.dumps(g, ensure_ascii=False))
    ctx.close(); return errs

# ══════════════════════════ F8: 화면 ══════════════════════════
def flow_ui(br):
    SHOTS.mkdir(exist_ok=True)
    allerrs = []
    for vw, vh, dsf, tag in ((390, 844, 2, "phone"), (1280, 800, 1, "pc")):
        ctx, pg, errs = open_page(br, vw, vh, dsf)
        rows = []
        for tier, pts, want in (("아이언", 40, ["승 +25", "패 −10", "승급까지", "60"]),
                                ("플래티넘", 680, ["패 −25", "보호 구간", "강등선", "675", "재승급은 700"]),
                                ("다이아몬드", 1250, ["1,250", "패 −25", "강등선", "975", "시즌 30경기", "1,400"]),
                                ("챌린저", 1800, ["1,800", "최고 티어", "오전 4시"])):
            pg.evaluate("([t,p])=>{ G.player.tier = t; G.player.points2 = p; rankState().chalDay = lbToday(); goScreen('lobby'); LB.render(); openTierInfo(); }", [tier, pts])
            pg.wait_for_timeout(350)
            m = pg.evaluate("""()=>{ const b = document.querySelector('#tier-info-modal .ti2-box'); if(!b) return null; const r = b.getBoundingClientRect();
              const over = [...b.querySelectorAll('.tl-row, .ti2-eff, .ti2-pts, .ti2-up, .ti2-dn, .ti2-mark')].filter(e=>e.scrollWidth > e.clientWidth + 1).map(e=>e.className + ':' + e.textContent.slice(0, 30));
              const rowsOut = [...b.querySelectorAll('.tl-row > *')].filter(e=>{ const q = e.getBoundingClientRect(), p = e.parentElement.getBoundingClientRect(); return q.right > p.right + 0.5 || q.left < p.left - 0.5; }).map(e=>e.textContent);
              const wrap = [...b.querySelectorAll('.tl-row')].map(e=>Math.round(e.getBoundingClientRect().height));
              return { text: b.innerText, in: r.left >= 0 && r.right <= innerWidth + 0.5, over, rowsOut, wrap, list: [...b.querySelectorAll('.tl-r')].map(e=>e.textContent) }; }""")
            pg.screenshot(path=str(SHOTS / f"tier-{tag}-{tier}.png"))
            pg.evaluate("()=>closeTierInfo()")
            lob = pg.evaluate("()=>{ const e = document.getElementById('lb-tier'); return e ? e.textContent : null; }")
            rows.append(dict(tier=tier, ok=bool(m) and all(w in m["text"] for w in want) and m["in"] and not m["over"] and not m["rowsOut"] and len(set(m["wrap"])) == 1,
                             miss=[w for w in want if not (m and w in m["text"])], m=m, lob=lob))
        lst = rows[0]["m"]["list"] if rows[0]["m"] else None
        ck("F8", f"티어 상세 창({tag} {vw}×{vh}) — 등락폭 · 강등선 · 챌린저 자격 글 · 줄 넘침/줄바꿈 없음 · 구간 표",
           all(r["ok"] for r in rows) and lst == ["0–99", "100–249", "250–449", "450–699", "700–999", "1,000–1,399", "1,400+ · 자격"],
           json.dumps([dict(tier=r["tier"], miss=r["miss"], over=r["m"] and r["m"]["over"], out=r["m"] and r["m"]["rowsOut"], wrap=r["m"] and r["m"]["wrap"], inside=r["m"] and r["m"]["in"]) for r in rows] + [lst], ensure_ascii=False))
        if tag == "pc":
            b = pg.evaluate("""async ()=>{ G.player.tier = '골드'; G.player.points2 = 520; const r = await Api.fetchLeaderboard('tier', { scope:'top', limit:500 }); const all = await Api.fetchLeaderboard('tier', { scope:'tier' });
              const pool = r.data.rows; const bad = pool.filter(e=>!e.me && e.tier !== '챌린저' && e.tier !== rankTierByPoints(e.rp)).length;
              const chal = pool.filter(e=>e.tier === '챌린저'); return { n: pool.length, bad, chal: chal.length, chalMin: Math.min.apply(null, chal.map(e=>e.rp).concat([99999])), mine: all.data.rows.every(e=>e.tier === '골드') && all.data.rows.length > 0 }; }""")
            ck("F8", "더미 순위표 — 티어가 승점 구간과 맞다 · 챌린저는 정원(30) 안 · 1,400점 이상만 · '내 티어' 는 같은 티어만",
               b["bad"] == 0 and b["chal"] <= 30 and (b["chal"] == 0 or b["chalMin"] >= 1400) and b["mine"], json.dumps(b))
        pg.evaluate("()=>{ G.player.tier = '다이아몬드'; G.player.points2 = 1250; goScreen('lobby'); LB.render(); }"); pg.wait_for_timeout(500)
        pg.screenshot(path=str(SHOTS / f"lobby-{tag}.png"))
        allerrs += errs; ctx.close()
    return allerrs

def main():
    srv = serve(str(ROOT), PORT)
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=find_chrome(), args=LAUNCH)
        allerrs = []
        if "R" in RUN: allerrs += flow_rules(br)
        if "L" in RUN: allerrs += flow_legacy(br)
        if "G" in RUN: allerrs += flow_games(br)
        if "S" in RUN: allerrs += flow_season(br)
        if "C" in RUN: allerrs += flow_challenger(br)
        if "M" in RUN: allerrs += flow_nomatch(br)
        if "U" in RUN: allerrs += flow_ui(br)
        if not NEG.on: ck("E", "자바스크립트 오류 0", not allerrs, str(allerrs[:3]))
        br.close()
    srv.shutdown()
    failed = [f"{k} {n}" for k, n, ok, _ in results if not ok]
    if NEG.on: raise SystemExit(NEG.verdict(failed))
    n_ok = sum(1 for r in results if r[2])
    print(f"\n{'═══ 전부 통과' if not failed else '═══ 실패 있음'} ({n_ok}/{len(results)}) ═══")
    if not results: print("표본 0 — FAIL"); raise SystemExit(1)
    raise SystemExit(0 if not failed else 1)

if __name__ == "__main__": main()
