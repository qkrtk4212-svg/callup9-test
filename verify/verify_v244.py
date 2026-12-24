#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v244.py — 번트 자동 진행 · 2루→1루 귀루 뒷걸음(v244)

[사용자 지시 36차 · 12/10]
  "번트 시 자동진행되는 오류 발견 / 2루로 출루한 주자가 1루로 복귀할 때 up left 방향으로 뒷걸음 치며 오는 오류 발견"

원인(원인 조사 워크플로 · 두 검증자 동의)
  번트  04 playAtBatLive 가 번트 타석을 투구 루프 없이 simulateOneAB 로 바로 넘겼다 → 수동 수비에서 AI 가 번트를 대면
        투구 선택창이 한 번도 안 떴다. 그리고 05 decideFinalCount 가 번트에도 무작위 0~1볼 · 0~1스트라이크를 주어
        countBuildup 이 묻지 않고(chooser 없음) 0~2구(평균 1구)를 먼저 던졌다 — 공격 번트도 마찬가지.
  귀루  06 animateStealCaught: 슬라이드(playAct 'slide' 520ms)가 끝나기 전에 귀루 runActor 가 불린다.
        faceActor 는 a.act 가 있으면 방향을 안 바꾼다 → 2루 쪽(dir 5 = UP-LEFT)을 본 채 1루로 뒷걸음.

고침
  05 decideFinalCount — 번트 · 번트실패는 0-0(그 한 구로 끝난다).
  04 playAtBatLive    — 번트: 수동 수비(유저 수비 · 수동 · 스킵 아님)면 타석 시작 정리 뒤 choosePitch 로 그 한 구를 고른다
                        (거르기를 고르면 고의사구). 결과 판정은 예전 그대로(simulateOneAB — 성공률 75%).
  06 animateStealCaught — 귀루 직전에 남은 슬라이드 act 를 지운다.

무엇을 보는가
  B1 (페이지) decideFinalCount — 번트 · 번트실패 400번 모두 0-0 · 다른 아웃은 0 아닌 카운트가 나온다(측정기 살아 있음)
  B2 (페이지 · 대역) playAtBatLive 번트 — 수동 수비만 선택창 1번 · 고른 코스가 결과에 실림 · 자동 / 유저 공격 / AI끼리는 0번 ·
     거르기를 고르면 고의사구 · String(playAtBatLive) 에 liveNow() 그대로(verify_v192 · v193 ⑦ 계약)
  B3 (실제 경기 · 폰) 유저 수비에서 AI 번트(마스터 강제 — 작전 경로는 aiTactic 과 같다) — 그 타석 첫 공보다 먼저 투구 선택창이 뜬다 ·
     선택창이 실제로 보이고 눌린다(elementFromPoint + 실제 마우스) · 타자가 타석에 서 있고 카운트 0-0 ·
     그 타석의 미리 던지는 공(animatePitchLight) 0 · 결정구(animatePitch) 1 · 고른 코스가 결과 · 투수 이력에 실린다
  B4 (실제 경기 · 폰) 유저 공격에서 작전창의 '번트' 를 실제로 눌렀을 때 — 미리 던지는 공 0 · 결정구 1 · 투구 선택창 0
  R1 (실제 경기 · 폰) 도루 실패 귀루 — fromBase 1 · 2 × 주자 속도 30 · 60 · 90 × 배속 1 · 3(12칸):
     귀루 runActor 직후 dir = 가는 방향(dirOf) · act 없음 · 귀루 동안 프레임마다 이동 방향과 보는 방향이 반대(cos < −0.5)인
     프레임이 3개 이상 · 합 50ms 이상이면 뒷걸음(이동은 fieldMetres 0.022~3 m 만 — 순간이동 · 정지 제외)
  R2 (실제 경기 · 폰 · 검토 runner-1 · 3 · 4 · 5) 같은 원인의 다른 복귀 — 도루 성공(커버 복귀) · 도루 실패(협살 귀루 커버) · 히트앤런 도루자 ·
     채우기 박자(놓침 · 바운드 미스, 중계 동작이 남은 채 공 쫓기) 11장면: 야수 · 임시 주자 전부, 프레임마다 그린 클립 방향과 이동 방향이
     반대(cos < −0.5)인 프레임이 한 선수에 3개 이상 · 합 50ms 이상이면 뒷걸음 — 06 moveActor 의 faceMove(남은 제자리 동작이 있어도 이동 방향)
     + 검토 4차: 볼넷 귀루(결정구 뒤 귀루 두 번 겹침) · 장타 컷오프(중계 지점까지) · 번트(희생 · 실패 — 연출 뒤 결과 주자로 바꿔 세우는 순간까지 · 이름으로 본 주자 자리가
     1 m 넘게 · 경기 속도 30 m/s 넘게(이전 프레임 시작 → 지금으로 나눔) 건너뛰거나, 임시 주자를 세울 때 같은 이름 실제 주자와 1 m 넘게
     떨어지면 순간이동) · 동작 남은 이동(이동 뒤 0.9초 안에 옛 방향 셀이 보였다 돌아오면 되돌이) · 1배속 커버 복귀는 끝난 뒤 최소 0.4초 재고
     그 프레임 수를 표본으로 센다(20장면)
  R3 (페이지 · 검토 runner-2 · 4차 · v266) 도루 저지 미니게임(06-v266-minigames 패널) 리드 · 귀루 — 리드 중 셀이 1루 반대(리드 쪽)를 보는가 ·
     견제 아웃 때 1루로 돌아오는 동안 그린 셀이 가는 방향(프레임마다 cos < −0.5 면 뒷걸음). 위치는 패널 필드 좌표(필드 그림 변환의 역)
  B2 · B3 + (검토 bunt-1 · 4차) 고른 코스 · 구종이 결정구 궤적에도 실린다 — B3 은 궤적을 정하는 animatePackPitch 의 인자를 본다
  E1 자바스크립트 오류 0

음성 대조(V244_NEGCTRL=<모드>, QA 규칙 11)
  buntcnt  05 의 번트 0-0 을 뺀다 — B1 이 울어야 한다
  buntsel  04 의 번트 투구 선택을 뺀다 — B2 · B3 이 울어야 한다
  slideact 06 의 귀루 전 act 지우기를 뺀다 — R1 이 울어야 한다
  buntopt  06 결정구에 고른 코스 · 구종을 안 넘긴다 — B3 이 울어야 한다
  facemove 06 faceMove 의 방향 바로잡기를 뺀다(종전 faceActor 가드) — R2 가 울어야 한다
  pickdir  06-v266 도루 저지 패널의 귀루(견제 아웃) 셀을 왼쪽(L)으로 — R3 이 울어야 한다
  leaddir  06-v266 도루 저지 패널의 리드 셀을 오른쪽(R, 1루 쪽)으로 — R3 이 울어야 한다
  buntfwd  06 animatePitch 가 opt 를 안 넘긴다 — B3 이 울어야 한다
  actkey   06 faceMove 가 남은 동작을 새 방향으로 안 굳힌다 — R2(actmove) 가 울어야 한다
  walkface 06 귀루 마무리를 토큰 · 도착 없이 — R2(walk) 가 울어야 한다
  cutface  06 장타 컷오프가 출발하자마자 목표 베이스를 본다 — R2(hit2) 가 울어야 한다
  buntlead 06 번트 연출이 임시 주자를 베이스에 세운다 — R2(bunt) 가 울어야 한다
  buntret  06 번트 실패 · 비포스 주자의 리드 지점 → 베이스 귀루를 뺀다 — R2(buntf: 결과 주자로 바꿔 세울 때 순간이동) 가 울어야 한다
  (R2 사유는 '뒷걸음[장면]' · '순간이동[장면]' · '되돌이[장면]' 꼬리표 — 대조 토큰이 다른 장면 사유에 묻어 오발화하지 않게.
   R2 · R1 은 시간에 민감하다 — 대조도 단독 실행(다른 브라우저 검사와 같이 돌리면 프레임이 수백 ms 로 늘어 표본이 모자란다))
  (사유 토큰은 검사 이름에 없는 낱말만 — 검토 verifier-neg-token-in-name)
"""
import sys, os, json, time
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "verify"))
from _chrome import find_chrome
from _game_harness import serve, enter_game
from _negctrl import Control
from playwright.sync_api import sync_playwright

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8960
LAUNCH = ["--no-sandbox", "--ignore-gpu-blocklist", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required"]
ONLY = set(x.strip().upper() for x in os.environ.get("V244_ONLY", "").split(",") if x.strip())
OUT = os.environ.get("V244_OUT", "")
MEAS = {}

NEG = Control("V244", {
    "buntcnt": "05 decideFinalCount 의 번트 0-0 을 뺀다 — B1 이 울어야 한다",
    "buntsel": "04 playAtBatLive 의 번트 투구 선택(choosePitch)을 뺀다 — B2 · B3 이 울어야 한다",
    "slideact": "06 animateStealCaught 의 귀루 전 act 지우기를 뺀다 — R1 이 울어야 한다",
    "buntopt": "06 결정구에 고른 코스 · 구종을 안 넘긴다 — B3 이 울어야 한다",
    "facemove": "06 faceMove 의 방향 바로잡기를 뺀다 — R2 가 울어야 한다",
    "pickdir": "06-v266 도루 저지 패널의 귀루 셀을 왼쪽(L)으로 — R3 이 울어야 한다",
    "leaddir": "06-v266 도루 저지 패널의 리드 셀을 오른쪽(R)으로 — R3 이 울어야 한다",
    "buntfwd": "06 animatePitch 가 opt 를 animatePackPitch 로 안 넘긴다 — B3 이 울어야 한다",
    "actkey": "06 faceMove 가 남은 동작을 새 방향으로 안 굳힌다 — R2(actmove) 가 울어야 한다",
    "walkface": "06 returnLeadRunners 의 마무리를 토큰 · 도착 없이 — R2(walk) 가 울어야 한다",
    "cutface": "06 장타 컷오프가 출발하자마자 목표 베이스를 본다 — R2(hit2) 가 울어야 한다",
    "buntlead": "06 animateGroundOut 이 임시 주자를 베이스에 세운다 — R2(bunt) 가 울어야 한다",
    "buntret": "06 animateGroundOut 의 비포스 주자 귀루(리드 지점 → 베이스)를 뺀다 — R2(buntf) 가 울어야 한다",
})
FLOW_OF = {"buntcnt": "B", "buntsel": "B", "slideact": "R", "buntopt": "B", "facemove": "R", "pickdir": "R",
           "leaddir": "R", "buntfwd": "B", "actkey": "R", "walkface": "R", "cutface": "R", "buntlead": "R", "buntret": "R"}
if NEG.is_("buntcnt"): NEG.expects("B1&&번트 카운트 남음")
if NEG.is_("buntsel"): NEG.expects("B2&&선택창", "B3&&선택창")
if NEG.is_("slideact"): NEG.expects("R1&&뒷걸음")
if NEG.is_("buntopt"): NEG.expects("B3&&결정구 궤적")
if NEG.is_("facemove"): NEG.expects("R2&&뒷걸음[")
if NEG.is_("pickdir"): NEG.expects("R3&&귀루 뒷걸음")
if NEG.is_("leaddir"): NEG.expects("R3&&리드 뒷걸음")
if NEG.is_("buntfwd"): NEG.expects("B3&&결정구 궤적")
if NEG.is_("actkey"): NEG.expects("R2&&되돌이[actmove]")
if NEG.is_("walkface"): NEG.expects("R2&&뒷걸음[walk]")
if NEG.is_("cutface"): NEG.expects("R2&&뒷걸음[hit2]")
if NEG.is_("buntlead"): NEG.expects("R2&&순간이동[bunt]")
if NEG.is_("buntret"): NEG.expects("R2&&순간이동[buntf]")
REWRITE = {
    "buntcnt": [("src/05-playback.js", "else if(oc==='out' && (ot==='번트'||ot==='번트실패')){ finalB=0; finalS=0; }", "")],
    "buntsel": [("src/04-engine.js", "sel = await choosePitch(pitcher, batter, bases, outs, true);", "sel = null;")],
    "slideact": [("src/06-render.js", "t.act=null; t._slideT0=null;", "")],
    "buntopt": [("src/06-render.js", "else await animatePitch(event.outcome!=='볼넷', event._finalPitchOpt);", "else await animatePitch(event.outcome!=='볼넷');")],
    "facemove": [("src/06-render.js", "if(a.act && a!==SC.batter && (a._id||a.id)!=='catcher'", "if(false && a.act && a!==SC.batter && (a._id||a.id)!=='catcher'")],
    "pickdir": [("src/06-v266-minigames.js", "player(c,'runner_run_red',3,Math.floor(s*31)%12,x,451,1.7);", "player(c,'runner_run_red',6,Math.floor(s*31)%12,x,451,1.7);"),
                ("src/06-v266-minigames.js", "player(c,'runner_slide_red',2,cell,x,451,1.8);", "player(c,'runner_slide_red',6,cell,x,451,1.8);")],
    "leaddir": [("src/06-v266-minigames.js", "player(c,crouch?'runner_run_red':'runner_idle_red',5,", "player(c,crouch?'runner_run_red':'runner_idle_red',2,")],
    "buntfwd": [("src/06-render.js", "return animatePackPitch(willSwing,true,false,opt);}", "return animatePackPitch(willSwing,true);}")],
    "actkey": [("src/06-render.js", "if(d!=null){ a.dir=d; a.act.dir=d; a.act.key=actClipKey(a,a.act.kind,d)||null; }", "if(d!=null) a.dir=d;")],
    "walkface": [("src/06-render.js", "if(r._leadTok === _tok && Math.hypot(r.x-home.x, r.y-home.y) < 1){ r.run=false; faceActor(r, MOUND.x, MOUND.y); }", "r.run=false; faceActor(r, MOUND.x, MOUND.y);")],
    "cutface": [("src/06-render.js", "runActor(cut, cc.x, cc.y, {minMs:240}).then(()=>{", "runActor(cut, cc.x, cc.y, {minMs:240}); faceActor(cut, tp.x, tp.y); Promise.resolve().then(()=>{ return;")],
    "buntlead": [("src/06-render.js", "const _from = (_rr && _rr.vis && Math.hypot(_rr.x-_sp.x, _rr.y-_sp.y) <= 22) ? {x:_rr.x, y:_rr.y} : _sp;", "const _from = _sp;")],
    "buntret": [("src/06-render.js", "runnerJobs.push((async()=>{ await runActor(actor, _sp.x, _sp.y, {mps:LEADOFF_MPS, minMs:150, run:false}); actor.run=false; faceActor(actor, MOUND.x, MOUND.y); })());", "void 0;")],
}

results = []
def ck(key, name, ok, det=""):
    results.append((key, name, bool(ok), det)); print(f"  {'✅' if ok else '❌'} {key} {name}" + (f" — {det}" if det else ""), flush=True)
def want_flow(f):
    if NEG.on: return FLOW_OF.get(NEG.m) == f
    return not ONLY or f in ONLY

def open_page(br, vw=390, vh=844, dsf=3, mobile=True):
    ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf, has_touch=mobile, is_mobile=mobile)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    if NEG.on and NEG.m in REWRITE:
        per = {}
        for f, a, b in REWRITE[NEG.m]: per.setdefault(f, []).append((a, b))
        for f, pairs in per.items():
            def _rw(route, request=None, *, pairs=pairs):
                r = route.fetch(); body = r.text()
                for a, b in pairs:
                    if a in body: body = body.replace(a, b)
                    else: NEG.stale.append("잘라낼 계약 문자열이 소스에 없다: " + a[:60])
                hd = {k: v for k, v in r.headers.items() if k.lower() not in ("content-length", "content-encoding")}
                route.fulfill(status=r.status, headers=hd, body=body)
            pg.route("**/" + f, _rw)
    pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load", timeout=300000); pg.wait_for_timeout(1200)
    pg.evaluate("()=>{try{TapGate.disable();}catch(e){} G._openingStarted=true; goScreen('lobby');}"); pg.wait_for_timeout(300)
    return ctx, pg, errs

def into_game(pg):
    pg.evaluate("()=>{ G.player.tickets = 9; }")
    ok = enter_game(pg, 120000)
    if ok:
        pg.wait_for_function("()=>document.getElementById('s-game').classList.contains('c9-ui')", timeout=20000)
        pg.evaluate("()=>{ if(G.autoTactic) toggleAutoTactic(); setSpeed(1); }")
    return ok

def errbox(pg):
    try:
        return pg.evaluate("()=>{ const b = document.getElementById('dev-errbox'); return b ? b.innerText.replace(/\\s+/g, ' ').slice(0, 240) : null; }")
    except Exception:
        return None

# ───────────────────────── B1 · B2 (페이지) ─────────────────────────
B1_JS = r"""()=>{ const out = { bunt: {}, other: 0, n: 0 };
  for(const ot of ['번트', '번트실패']){ let nz = 0; for(let i = 0; i < 400; i++){ const r = decideFinalCount({ outcome: 'out', outType: ot }); if(r.finalB || r.finalS) nz++; } out.bunt[ot] = nz; }
  for(let i = 0; i < 400; i++){ const r = decideFinalCount({ outcome: 'out', outType: '땅볼' }); if(r.finalB || r.finalS) out.other++; }
  return out; }"""
B2_JS = r"""async ()=>{
  const cp0 = choosePitch, sim0 = simulateOneAB, stp0 = showTacticPanel, sib0 = (typeof stepIntoBox === 'function') ? stepIntoBox : null;
  const g0 = { auto: G.autoTactic, gs: gameSkipped, is: inningSkip }; const out = {};
  let c = 0, simT = [], nextSel = null;
  choosePitch = async function(){ c++; return nextSel; };
  simulateOneAB = function(b, p, bases, tactic){ simT.push(tactic); return { event: { outcome: tactic === '고의사구' ? '볼넷' : 'out', outType: tactic === '번트' ? '번트' : null, intentionalWalk: tactic === '고의사구' }, runs: 0, isOut: tactic !== '고의사구' }; };
  showTacticPanel = function(){}; if(sib0) stepIntoBox = function(){};
  const B = { name: '대역타자' }, P = { name: '대역투수', pitches: [{ type: '직구' }, { type: '슬라이더', arch: '브레이킹', ace: true }] };
  const run = async o => { c = 0; simT = []; const r = await playAtBatLive(B, P, [{ name: '주자' }, null, null], Object.assign({ tactic: '번트', outs: 0 }, o));
    return { c, simT: simT.slice(), course: r && r.event ? r.event.pitchCourse || null : null, type: r && r.event ? r.event.pitchName || null : null, iw: !!(r && r.event && r.event.intentionalWalk),
      opt: r && r.event ? r.event._finalPitchOpt || null : null }; };
  try{
    G.autoTactic = false; gameSkipped = false; inningSkip = false;
    nextSel = { course: '바깥쪽', pitchType: '슬라이더', manual: true, power: false };
    out.manualDef = await run({ isBot: true, userTurn: true });
    G.autoTactic = true; out.auto = await run({ isBot: true, userTurn: true }); G.autoTactic = false;
    out.userOff = await run({ isBot: false, userTurn: true });
    out.aiVsAi = await run({ isBot: true, userTurn: false });
    gameSkipped = true; out.skipped = await run({ isBot: true, userTurn: true }); gameSkipped = false;
    nextSel = '고의사구'; out.ibb = await run({ isBot: true, userTurn: true });
  } catch(e){ out.err = String(e && e.stack || e).slice(0, 300); }
  finally { choosePitch = cp0; simulateOneAB = sim0; showTacticPanel = stp0; if(sib0) stepIntoBox = sib0; G.autoTactic = g0.auto; gameSkipped = g0.gs; inningSkip = g0.is; }
  out.liveNow = String(playAtBatLive).includes('liveNow()');
  return out; }"""

def flow_unit(br):
    print("\n[B] 번트 — 단위(페이지)")
    ctx, pg, errs = open_page(br)
    try:
        b1 = pg.evaluate(B1_JS); MEAS["B1"] = b1
        b1bad = ([f"번트 카운트 남음 {b1['bunt']}"] if any(v for v in b1["bunt"].values()) else []) + ([f"측정기 땅볼 {b1['other']}"] if b1["other"] <= 100 else [])
        ck("B1", f"decideFinalCount — 번트 · 번트실패 400번 중 0 아닌 카운트 {b1['bunt']} · 땅볼 {b1['other']}/400(측정기)", not b1bad, "; ".join(b1bad))
        b2 = pg.evaluate(B2_JS); MEAS["B2"] = b2; bad = []
        if b2.get("err"): bad.append("오류 " + b2["err"])
        m = b2.get("manualDef") or {}
        if m.get("c") != 1: bad.append(f"수동 수비 선택창 {m.get('c')}번(1이어야)")
        if m.get("simT") != ["번트"] or m.get("course") != "바깥쪽" or m.get("type") != "슬라이더": bad.append(f"수동 수비 결과 {m}")
        if not (m.get("opt") and m["opt"].get("course") == "바깥쪽" and m["opt"].get("arch") == "브레이킹"): bad.append(f"결정구 궤적 값 {m.get('opt')}")
        for k in ("auto", "userOff", "aiVsAi", "skipped"):
            v = b2.get(k) or {}
            if v.get("c") != 0 or v.get("simT") != ["번트"]: bad.append(f"{k} 선택창 {v.get('c')} · {v.get('simT')}")
        ib = b2.get("ibb") or {}
        if not (ib.get("c") == 1 and ib.get("simT") == ["고의사구"] and ib.get("iw")): bad.append(f"거르기 {ib}")
        if not b2.get("liveNow"): bad.append("liveNow() 계약 깨짐")
        ck("B2", "playAtBatLive 번트(대역) — 수동 수비만 투구 고르기 1번 · 고른 코스 · 구종이 결과 · 결정구 궤적에 · 자동 · 유저 공격 · AI끼리 · 스킵은 0번 · 거르기 = 고의사구 · liveNow() 그대로",
           not bad, ("선택창 — " if any("선택창" in x for x in bad) else "") + "; ".join(bad))
    finally:
        db = errbox(pg)
        if db: errs.append("개발용 오류 상자: " + db)
        ctx.close()
    return errs

# ───────────────────────── B3 · B4 (실제 경기) ─────────────────────────
PROBE = r"""()=>{ if(window.__b) return 'again';
  const B = window.__b = { seq: 0, ab: [], cp: [], light: [], fin: [], fo: [] }; const S = () => ++B.seq;
  const pabl0 = playAtBatLive;
  playAtBatLive = async function(batter, pitcher, bases, opts){
    const e = { seq: S(), tactic: opts && opts.tactic, isBot: !!(opts && opts.isBot), userTurn: !!(opts && opts.userTurn), batter: batter && batter.name, pn: G._curPitcherName };
    B.ab.push(e); const r = await pabl0.apply(this, arguments);
    e.end = S(); const ev = r && r.event; if(ev){ e.outType = ev.outType || ev.outcome; e.course = ev.pitchCourse || null; e.ptype = ev.pitchName || null; e.iw = !!ev.intentionalWalk; }
    return r; };
  const cp0 = choosePitch;
  choosePitch = function(){ const e = { seq: S() }; B.cp.push(e); const p = cp0.apply(this, arguments);
    Promise.resolve(p).then(v => { e.res = (v && typeof v === 'object') ? { course: v.course, type: v.pitchType, manual: !!v.manual } : v; e.end = S(); }); return p; };
  const apl0 = animatePitchLight; animatePitchLight = function(){ B.light.push(S()); return apl0.apply(this, arguments); };
  // 검토 4차: 결정구가 실제로 궤적을 정하는 animatePackPitch 의 4번째 인자를 본다(바깥 animatePitch 의 인자만 보면 06 의 전달이 끊겨도 통과했다).
  //   animatePitch 는 async — 본문의 animatePackPitch 호출은 첫 await 전에 동기로 일어나므로 그동안만 표시를 켠다(animatePitchLight 와 구분).
  const ap0 = animatePitch; animatePitch = function(){ B.fin.push(S()); B._inFin = true; let p; try{ p = ap0.apply(this, arguments); } finally { B._inFin = false; } return p; };
  const app0 = animatePackPitch; animatePackPitch = function(w, h, ip, o){ if(B._inFin) B.fo.push({ seq: B.seq, course: (o && o.course) || null, arch: (o && o.arch) || null }); return app0.apply(this, arguments); };
  return 'ok'; }"""
STATE = r"""()=>{ const sg = document.getElementById('s-game'), p = document.getElementById('tactic-panel'), B = window.__b || { ab: [], cp: [], light: [], fin: [] };
  const lb = window._liveBases || [];
  return { mode: sg.dataset.c9Mode || '', vis: !!(p && !p.classList.contains('hidden') && !p.classList.contains('locked')), bases: [0, 1, 2].map(i => !!lb[i]),
    armed: MASTER.armed ? MASTER.armed.id : null, nab: B.ab.length, last: B.ab[B.ab.length - 1] || null, cpOpen: B.cp.length && !B.cp[B.cp.length - 1].end ? B.cp[B.cp.length - 1].seq : 0,
    scr: currentScreen() }; }"""
ARM = r"""(id)=>{ const c = MASTER_CASES.find(x => x.id === id); MASTER.armed = { id: c.id, label: c.label, kind: c.kind }; try{ renderMasterPanel(); }catch(e){} return MASTER.armed.id; }"""
JSCLICK = r"""(want)=>{ const q = want === 'pitch' ? '#tactic-btns .ptc[data-c="한가운데"]' : want === 'fan' ? '#tactic-btns .pg[data-i="3"]' : '#tactic-btns .tactic-btn[data-v="강공"]';
  const e = document.querySelector(q) || (want === 'tactic' ? document.querySelector('#tactic-btns .tactic-btn[data-v]') : null); if(!e) return false; e.click(); return true; }"""
AT_BUNT = r"""(seq)=>{ const B = window.__b; const ab = B.ab.find(a => a.seq === seq);
  const p = document.getElementById('tactic-panel'), pr = p.getBoundingClientRect();
  const c = document.querySelector('#tactic-btns .ptc[data-c="바깥쪽"]'); const r = c ? c.getBoundingClientRect() : null;
  // 바깥쪽 조각의 글자 자리(52 CSS clip-path 안 — 반원 210 기준 176,137)
  const wrap = document.querySelector('#tactic-btns > div'); const wr = wrap ? wrap.getBoundingClientRect() : null; const sc = wr ? wr.width / 210 : 1;
  const pt = wr ? [wr.left + 176 * sc, wr.top + 137 * sc] : null; const hit = pt ? document.elementFromPoint(pt[0], pt[1]) : null;
  const rows = [...document.querySelectorAll('#game-hud .hud-cnt-row')].map(rw => [((rw.querySelector('.hud-lbl') || {}).textContent || '').trim(), rw.querySelectorAll('.hud-dot.on').length]);
  return { light: B.light.filter(s => s > seq).length, fin: B.fin.filter(s => s > seq).length, cp: B.cp.filter(e => e.seq > seq).length,
    vis: !p.classList.contains('hidden') && pr.height > 20 && pr.bottom <= innerHeight + 1, mode: document.getElementById('s-game').dataset.c9Mode,
    hit: hit && hit.closest('.ptc') ? hit.closest('.ptc').dataset.c : (hit ? (hit.id || hit.className || hit.tagName) : null), pt,
    batter: { name: SC.batter.name, vis: !!SC.batter.vis, atBat: !!SC.batter._atBat }, abBatter: ab && ab.batter, cnt: rows }; }"""
AFTER = r"""(seq)=>{ const B = window.__b; const i = B.ab.findIndex(a => a.seq === seq); const ab = B.ab[i], nx = B.ab[i + 1];
  const hi = nx ? nx.seq : Infinity; const cp = B.cp.filter(e => e.seq > seq && e.seq < hi);
  const log = (G._pitcherLog && ab && G._pitcherLog[ab.pn]) || []; const lastLog = log[log.length - 1] || null;
  return { ab, next: !!nx, light: B.light.filter(s => s > seq && s < hi).length, fin: B.fin.filter(s => s > seq && s < hi).length, cp: cp.map(e => e.res), lastLog,
    fo: (B.fo || []).filter(f => f.seq > seq && f.seq < hi) }; }"""
TACTIC_BUNT = r"""()=>{ const b = document.querySelector('#tactic-btns .tactic-btn[data-v="번트"]'); if(!b) return null; const r = b.getBoundingClientRect();
  const pt = [r.left + r.width / 2, r.top + r.height / 2]; const e = document.elementFromPoint(pt[0], pt[1]); return { pt, hit: !!(e && e.closest('.tactic-btn') === b), opts: [...document.querySelectorAll('#tactic-btns .tactic-btn[data-v]')].map(x => x.dataset.v) }; }"""

def drive(pg, until, timeout, on_prompt):
    """경기를 진행시키며 until(state) 이 참이 될 때까지. 사람 입력 차례에서는 on_prompt(state) 가 처리(참을 돌려주면 처리했다)."""
    t1 = time.time(); st = None
    while time.time() - t1 < timeout:
        st = pg.evaluate(STATE)
        if until(st): return st
        if st["vis"] and st["mode"] in ("pitch", "fan", "tactic"):
            if not on_prompt(st): pg.evaluate(JSCLICK, st["mode"])
            pg.wait_for_timeout(250)
        else:
            pg.wait_for_timeout(150)
    return None

def flow_game(br):
    errs = []
    print("\n[B] 번트 — 실제 경기(폰 390×844@3)")
    ctx, pg, e = open_page(br); errs += e
    try:
        if not into_game(pg): ck("Bx", "경기 진입", False); return errs
        print("    probe", pg.evaluate(PROBE))
        pg.evaluate("()=>setSpeed(3)")
        # ── B3 유저 수비 · AI 번트 ──
        S = {"phase": "runner", "bunt": None}
        def on_def(st):
            if st["mode"] != "pitch": return False                      # 공격 차례는 기본 진행
            last = st["last"]
            if last and last.get("tactic") == "번트" and last.get("isBot") and not last.get("end") and st["cpOpen"] > last["seq"]:
                S["bunt"] = last["seq"]; return True
            if S["phase"] == "runner":
                if any(st["bases"]): pg.evaluate(ARM, "bunt"); S["phase"] = "armed"
                elif st["armed"] is None: pg.evaluate(ARM, "single")
            return False
        def until_def(st):
            if S["bunt"]: return True
            # 반이닝이 바뀌어 유저 공격이면 무장을 풀고(공격에서 소비되지 않게) 다시 주자부터
            if st["mode"] in ("fan", "tactic") and st["armed"] == "bunt": pg.evaluate("()=>{ MASTER.armed = null; }"); S["phase"] = "runner"
            return False
        st = drive(pg, until_def, 300, on_def)
        if not S["bunt"]:
            ck("B3", "유저 수비 AI 번트 — 번트 타석 투구 고르기", False, f"선택창 미도달 · 마지막 상태 {pg.evaluate(STATE)}")
        else:
            pg.evaluate("()=>setSpeed(1)"); pg.wait_for_timeout(900)
            at = pg.evaluate(AT_BUNT, S["bunt"]); MEAS["B3_prompt"] = at
            if Path(os.environ.get("V244_SHOTS", "")).name and not NEG.on:
                Path(os.environ["V244_SHOTS"]).mkdir(parents=True, exist_ok=True); pg.screenshot(path=str(Path(os.environ["V244_SHOTS"]) / "bunt_defense_prompt.png"))
            clicked = False
            if at["pt"] and at["hit"] == "바깥쪽":
                pg.mouse.click(at["pt"][0], at["pt"][1]); clicked = True
            t1 = time.time(); af = None
            while time.time() - t1 < 40:
                af = pg.evaluate(AFTER, S["bunt"])
                if af["next"] or (af["ab"] and af["ab"].get("end") and af["fin"] >= 1 and time.time() - t1 > 8): break
                pg.wait_for_timeout(250)
            MEAS["B3_after"] = af; bad = []
            if at["light"] or at["fin"]: bad.append(f"선택창보다 먼저 던짐 — 미리 {at['light']} · 결정구 {at['fin']}")
            if at["cp"] != 1 or not at["vis"] or at["mode"] != "pitch": bad.append(f"선택창 안 보임 — 열린 선택 {at['cp']} · 보임 {at['vis']} · 모드 {at['mode']}")
            if at["hit"] != "바깥쪽": bad.append(f"선택창을 못 누름 — 바깥쪽 자리 → {at['hit']}")
            if not (at["batter"]["vis"] and at["batter"]["atBat"] and at["batter"]["name"] == at["abBatter"]): bad.append(f"타석 정리 — 타자 {at['batter']} · 번트 타자 {at['abBatter']}")
            if any(n for lbl, n in at["cnt"] if lbl in ("B", "S")): bad.append(f"카운트 0-0 아님 {at['cnt']}")
            if af:
                if af["light"] != 0: bad.append(f"번트 타석 미리 던진 공 {af['light']}")
                if af["fin"] != 1: bad.append(f"결정구 {af['fin']}")
                if not (af["ab"] and af["ab"].get("course") == "바깥쪽"): bad.append(f"고른 코스가 결과에 없음 {af['ab']}")
                if not (af["lastLog"] and af["lastLog"].get("course") == "바깥쪽" and af["lastLog"].get("type")): bad.append(f"투수 이력 {af['lastLog']}")
                if not (af.get("fo") and af["fo"][-1].get("course") == "바깥쪽"): bad.append(f"결정구 궤적 코스 {af.get('fo')}")   # 검토 bunt-1
            else: bad.append("번트 타석이 안 끝남")
            ck("B3", f"유저 수비 AI 번트(마스터) — 첫 공 전에 투구 고르기 · 실제로 눌림 {clicked} · 미리 던진 공 {af and af['light']} · 결정구 {af and af['fin']} · 코스 {af and af['ab'] and af['ab'].get('course')}",
               not bad, ("선택창 — " if any(("선택창" in x) for x in bad) else "") + "; ".join(bad))
        pg.evaluate("()=>{ MASTER.armed = null; setSpeed(3); }")
        # ── B4 유저 공격 · 작전창 '번트' 실제 누름 ──
        S4 = {"phase": "runner", "ab": None, "tb": None}
        def on_off(st):
            if st["mode"] == "tactic" and any(st["bases"]) and S4["phase"] in ("runner", "ready"):
                tb = pg.evaluate(TACTIC_BUNT)
                if tb and tb["hit"]:
                    S4["tb"] = tb; n0 = st["nab"]; pg.mouse.click(tb["pt"][0], tb["pt"][1]); S4["phase"] = "clicked"; S4["n0"] = n0; return True
            if st["mode"] == "fan" and S4["phase"] == "runner" and not any(st["bases"]) and st["armed"] is None: pg.evaluate(ARM, "single")
            return False
        def until_off(st):
            if S4["phase"] == "clicked" and st["nab"] > S4.get("n0", 10**9):
                last = st["last"]
                if last and last.get("tactic") == "번트" and not last.get("isBot"): S4["ab"] = last["seq"]; return True
                S4["phase"] = "runner"
            if st["mode"] == "pitch" and st["armed"] == "single": pg.evaluate("()=>{ MASTER.armed = null; }")
            return False
        drive(pg, until_off, 300, on_off)
        if not S4["ab"]:
            ck("B4", "유저 공격 '번트' — 번트 타석", False, f"번트 타석 미도달 · {S4} · {pg.evaluate(STATE)}")
        else:
            pg.evaluate("()=>setSpeed(1)")
            t1 = time.time(); af = None
            while time.time() - t1 < 40:
                af = pg.evaluate(AFTER, S4["ab"])
                if af["next"] or (af["ab"] and af["ab"].get("end") and af["fin"] >= 1 and time.time() - t1 > 8): break
                pg.wait_for_timeout(250)
            MEAS["B4"] = {"tb": S4["tb"], "after": af}; bad = []
            if not af: bad.append("안 끝남")
            else:
                if af["light"] != 0: bad.append(f"미리 던진 공 {af['light']}")
                if af["fin"] != 1: bad.append(f"결정구 {af['fin']}")
                if af["cp"]: bad.append(f"공격인데 투구 선택창 {af['cp']}")
                if not (af["ab"] and af["ab"].get("outType") in ("번트", "번트실패")): bad.append(f"결과 {af['ab']}")
            ck("B4", f"유저 공격 작전창 '번트' 실제 누름 — 미리 던진 공 {af and af['light']} · 결정구 {af and af['fin']} · 결과 {af and af['ab'] and af['ab'].get('outType')}", not bad, "; ".join(bad))
    except Exception as ex:
        ck("Bx", "B 흐름이 끝까지 돌았다", False, repr(ex)[:300])
    finally:
        db = errbox(pg)
        if db: errs.append("개발용 오류 상자: " + db)
        ctx.close()
    return errs

# ───────────────────────── R1 귀루 방향 ─────────────────────────
R1_JS = r"""async (cells)=>{
  const tick = () => new Promise(r => requestAnimationFrame(r));
  const vec = d => { const th = Math.PI / 2 - d * Math.PI / 4; return [Math.cos(th), Math.sin(th)]; };
  const run0 = runActor, sp0 = gameSpeed, out = [];
  const rvis = (SC.runners || []).map(r => r && r.vis); const bvis = SC.ball.vis;
  let cur = null;
  runActor = function(a, x, y, opt){
    const want = dirOf(x - a.x, y - a.y); const p = run0.apply(this, arguments);
    if(cur && a === cur.t && cur.origin && Math.abs(x - (cur.origin.x + 8)) < 0.5 && Math.abs(y - cur.origin.y) < 0.5){
      cur.call = { want, dirAfter: a.dir, act: a.act || null, slideT0: a._slideT0 || null };
      cur.phase = 'retreat'; Promise.resolve(p).then(() => { if(cur) cur.phase = 'done'; });
    }
    return p; };
  try{
    for(const c of cells){
      setSpeed(c.gs); await tick();
      const name = '귀루시험' + c.fb + '_' + c.spd + '_' + c.gs;
      const origin = occXY(c.fb);
      cur = { t: null, origin, phase: 'pre', frames: [], call: null };
      const tr0 = getTempRunner; let tSeen = null;
      getTempRunner = function(){ const t = tr0.apply(this, arguments); tSeen = t; if(cur) cur.t = t; return t; };
      const ev = { steal: { runner: { name, spd: c.spd } } };
      let alive = true; const t0 = performance.now();
      const sampler = (async () => { let prev = null;
        while(alive){ await tick(); const t = cur.t; if(!t || cur.phase !== 'retreat') { prev = null; continue; }
          const now = performance.now(); const f = { x: t.x, y: t.y, dir: t.dir, act: t.act || null, clip: t._packClip || null, ms: now };
          if(prev){ const dx = f.x - prev.x, dy = f.y - prev.y, m = fieldMetres(dx, dy);
            if(m >= 0.022 && m <= 3){ const L = Math.hypot(dx, dy), v = vec(f.dir); f.cos = +((dx * v[0] + dy * v[1]) / L).toFixed(3); f.dt = now - prev.ms; } }
          cur.frames.push(f); prev = f; } })();
      try{ await animateStealCaught(c.fb, c.fb + 1, ev); }
      finally { alive = false; getTempRunner = tr0; await sampler; }
      const back = cur.frames.filter(f => f.cos != null && f.cos < -0.5);
      const moving = cur.frames.filter(f => f.cos != null);
      out.push({ fb: c.fb, spd: c.spd, gs: c.gs, call: cur.call, frames: cur.frames.length, moving: moving.length, back: back.length,
        backMs: Math.round(back.reduce((s, f) => s + (f.dt || 0), 0)), dirs: [...new Set(moving.map(f => f.dir))], clips: [...new Set(cur.frames.map(f => f.clip))].slice(0, 4), ms: Math.round(performance.now() - t0) });
      cur = null;
      await new Promise(r => setTimeout(r, 700));
    }
  } finally { runActor = run0; setSpeed(sp0 >= 3 ? 3 : 1); (SC.runners || []).forEach((r, i) => { if(r) r.vis = rvis[i]; }); SC.ball.vis = bvis; }
  return out; }"""

# 검토 runner-1 · 3 · 4 · 5: 같은 원인(남은 제자리 동작이 방향을 막음)의 다른 복귀 경로 — 야수 · 임시 주자 전부를 프레임마다 본다
R2_JS = r"""async (cells)=>{
  const tick = () => new Promise(r => requestAnimationFrame(r)), wait = ms => new Promise(r => setTimeout(r, ms));
  const dname = clip => { if(!clip) return null; let n = null; for(const p of String(clip).split('.')) if(PACK_DIRECTIONS.indexOf(p) >= 0) n = p; return n; };
  const dvec = n => { if(n == null) return null; const th = PACK_DIRECTIONS.indexOf(n) * Math.PI / 4; return [Math.sin(th), -Math.cos(th)]; };
  const sp0 = gameSpeed, out = [];
  const rb0 = (SC.runners || []).map(r => r && r.vis ? { name: r.name, spd: r._stat } : null);
  const bat = SC.batter, bt0 = bat ? { x: bat.x, y: bat.y, vis: bat.vis, dir: bat.dir } : null, bvis = SC.ball.vis;
  const putBatter = () => { if(!bat || !bt0) return; stopTweens(bat); bat.x = bt0.x; bat.y = bt0.y; bat.vis = bt0.vis; bat.dir = bt0.dir; bat.act = null; bat.run = false; };
  const snapHome = () => { for(const id of FIELDER_IDS){ const f = SC.fielders[id]; if(!f || !FHOME[id]) continue; stopTweens(f); f.x = FHOME[id].x; f.y = FHOME[id].y; f.act = null; f.run = false; } };
  const actors = () => { const o = []; for(const id of FIELDER_IDS){ const a = SC.fielders[id]; if(a && id !== 'catcher') o.push(['f:' + id, a]); }
    (SC.tempRunners || []).forEach((a, i) => o.push(['t' + i, a])); (SC.runners || []).forEach((a, i) => o.push(['r' + i, a])); return o; };
  try{
    for(const c of cells){
      setSpeed(c.gs); snapHome(); setRunnersToBases([null, null, null]); putBatter(); await tick(); await tick();
      const name = '복귀시험' + c.kind + c.gs, names = new Set([name, name + '2']), st = {}, ds = {};
      let alive = true, lastMove = performance.now(), after = false, post = 0, skipped = false, err = null; const jumps = [], flips = [];
      const sampler = (async () => { const prev = {}, nprev = {};
        while(alive){ const ts = await tick(), now = performance.now();
          // 이름으로 본 주자 자리 — 경기 속도 30 m/s 넘게(1 m 넘게) 건너뛰면 순간이동. 프레임 간격 · 배속으로 나눈다(소프트웨어 렌더의 130 ms 프레임 × 3배속 = 정상 주루도 3.5 m).
          //   실제 주자 → 임시 주자로 바꿔 세우는 순간은 아래 vis 갈고리가 그 자리에서 바로 잰다(바뀐 뒤 같은 프레임 안에 달려 나간 거리와 섞이지 않게)
          const npos = {};
          (SC.runners || []).forEach((a, i) => { if(a && a.vis && names.has(a.name)) npos[a.name] = [a.x, a.y, 'r' + i]; });
          (SC.tempRunners || []).forEach((a, i) => { if(a && a.vis && names.has(a.name)) npos[a.name] = [a.x, a.y, 't' + i]; });
          for(const nm of names){ const p = nprev[nm], q = npos[nm];
            // 두 자리 갱신 사이 시간의 위 한계 = 이전 프레임 시작 → 지금. 이것으로 나눠도 30 m/s 를 넘으면 순간이동이다(부하로 프레임이 길면 덜 잡는다 — 게이트는 단독 실행)
            if(p && q){ const m = fieldMetres(q[0] - p[0], q[1] - p[1]), swap = p[2] !== q[2], v = m / Math.max(0.001, (now - p[3]) / 1000) / Math.max(1, gameSpeed);
              if(m > 1 && v > 30) jumps.push((nm === name ? '' : '2:') + m.toFixed(1) + 'm' + (swap ? ' ' + p[2] + '→' + q[2] : ' ' + Math.round(v) + 'm/s')); }
            nprev[nm] = q ? [q[0], q[1], q[2], ts] : null; }
          for(const [k, a] of actors()){
            if(!a || a.vis === false){ delete prev[k]; delete ds[k]; continue; }
            const p = prev[k]; prev[k] = { x: a.x, y: a.y, t: now }; if(!p) continue;
            const dx = a.x - p.x, dy = a.y - p.y, m = fieldMetres(dx, dy), dn = dname(a._packClip), D = ds[k] || (ds[k] = { mv: null, mt: 0, pend: null });
            if(m < 0.022){
              // 서 있다 — 이동 직후 0.9초 안에 다른 방향 셀이 보였다가 이동 방향으로 돌아오면 되돌이(제자리에서 두 번 뒤집힘)
              if(D.mv && dn && !a._flip && now - D.mt < 900){
                if(dn !== D.mv && !D.pend) D.pend = dn;
                else if(dn === D.mv && D.pend){ flips.push(k + ' ' + D.mv + '→' + D.pend + '→' + dn); D.pend = null; D.mv = null; }
              }
              continue;
            }
            if(m > 3) continue;
            lastMove = now; if(after && k.startsWith('f:')) post++;
            D.pend = null; if(a._flip) continue;
            const v = dvec(dn); if(!v) continue;
            D.mv = dn; D.mt = now;
            const cs = (dx * v[0] + dy * v[1]) / Math.hypot(dx, dy);
            const s = st[k] || (st[k] = { mv: 0, back: 0, backMs: 0, clips: new Set() });
            s.mv++; if(cs < -0.5){ s.back++; s.backMs += now - p.t; s.clips.add(a._packClip); }
          } } })();
      // 임시 주자가 보이게 되는 순간(같은 동기 구간 — 실제 주자는 숨겨졌을 뿐 자리 그대로) 같은 이름의 실제 주자 자리와 바로 잰다
      const hooks = (SC.tempRunners || []).map(t => { let val = t.vis;
        Object.defineProperty(t, 'vis', { configurable: true, enumerable: true, get(){ return val; }, set(v){
          if(v && !val && names.has(t.name)){ const r = (SC.runners || []).find(q => q && q.name === t.name);
            if(r){ const m = fieldMetres(t.x - r.x, t.y - r.y); if(m > 1) jumps.push((t.name === name ? '' : '2:') + m.toFixed(1) + 'm 바꿔 세움'); } }
          val = v; } });
        return () => { delete t.vis; t.vis = val; }; });
      const t0 = performance.now();
      try{
        const ev = { steal: { runner: { name, spd: 60 } } };
        if(c.kind === 'steal') await animateSteal(c.fb, c.fb + 1, ev);
        else if(c.kind === 'caught') await animateStealCaught(c.fb, c.fb + 1, ev);
        else if(c.kind === 'sto') await animateStrikeThrowOut({ bases: [{ name, spd: 60 }, null, null] });
        else if(c.kind === 'walk'){   // 볼넷 결정구(04 와 같은 호출 — 끝에 비차단 귀루) 뒤 곧바로 playEvent 의 귀루: 두 귀루가 같은 프레임에 겹친다
          setRunnersToBases([{ name, spd: 60 }, { name: name + '2', spd: 60 }, null]); await tick();
          await animatePitchLight(false, false, false, { isBall: true }); await returnLeadRunners(null); }
        else if(c.kind === 'hit2'){   // 주자 없는 2루타 — 컷오프가 중계 지점까지 가는 동안
          const bs = [null, { name, spd: 60 }, null];
          await animateHit('2루타', { name }, { outcome: '2루타', bases: [null, null, null], basesAfterHit: bs, finalBases: bs, batter: { name } }); }
        else if(c.kind === 'bunt' || c.kind === 'buntf'){   // 옛 누적 경로: 결정구가 리드만 하고(귀루 없이) 번트 연출로 — 희생번트(1루 → 2루) · 번트 실패(2루 잔류)
          const r1 = { name, spd: 60 }, before = c.kind === 'bunt' ? [r1, null, null] : [null, r1, null], afterB = [null, r1, null];
          setRunnersToBases(before); await tick(); leadOffRunners(); await wait(800 / c.gs);
          await animateGroundOut({ outcome: 'out', outType: c.kind === 'bunt' ? '번트' : '번트실패', bases: before, finalBases: afterB, batter: { name: '번트타자' } });
          setRunnersToBases(afterB); await tick(); await tick(); }   // 검토 5차: 연출 뒤 결과 주자로 바꿔 세움 — 리드 지점에 남은 임시 주자면 여기서 건너뛴다
        else if(c.kind === 'actmove'){   // 제자리 동작이 이동보다 오래 남는 꼴(1배속 삼중살의 3루수): 왼쪽 아래를 보고 포구 동작(0.75초) → 오른쪽 위로 2 m
          const f = SC.fielders['3b']; f.act = null; f._flip = false; f.dir = dirOf(-6, 6); playAct(f, 'field', 750);
          await runActor(f, f.x + 1.4 * FIELD_UX, f.y - 1.4 * FIELD_UY, { minMs: 180 });
          // 남은 동작이 끝나 기준 자세로 돌아오는 순간까지 본다(이동 뒤 0.4초만 재면 그 전에 끝났다)
          const tA = performance.now(); while((f.act || performance.now() - tA < 300) && performance.now() - tA < 2000) await tick(); await wait(150); }
        else { const f = SC.fielders.ss; f.dir = 0; f._flip = false; playAct(f, 'relay', 280);   // 3루를 보던 중계 동작이 남은 채
          const r = c.kind === 'fumble' ? await fumbleBeat(f) : await shortHopBeat(f); if(r === false) skipped = true; }
        // 기다리지 않는 복귀(runActor … run:false)까지 — 끝난 뒤 최소 0.4초, 움직임이 0.4초 멈출 때까지(최대 4초). 검토 4차: 끝나기 전 마지막 이동 시각을 쓰면 1배속에서 곧장 빠졌다
        const tEnd = performance.now(); lastMove = tEnd; after = true;
        while(performance.now() - tEnd < 4000 && performance.now() - lastMove < 400) await tick();
      } catch(e){ err = String((e && e.message) || e).slice(0, 160); }
      finally { alive = false; await sampler; hooks.forEach(h => h()); }
      const per = Object.entries(st).map(([k, s]) => ({ k, mv: s.mv, back: s.back, backMs: Math.round(s.backMs), clips: [...s.clips].slice(0, 3) }));
      out.push({ kind: c.kind, fb: c.fb || null, gs: c.gs, skipped, err, post, jumps: jumps.slice(0, 6), flips: flips.slice(0, 6),
        mv: per.reduce((a, s) => a + s.mv, 0), mv3b: (st['f:3b'] || { mv: 0 }).mv, per: per.filter(s => s.back), ms: Math.round(performance.now() - t0) });
      SC.ball.vis = false; (SC.tempRunners || []).forEach(t => { stopTweens(t); t.vis = false; });
      await wait(/^(hit2|bunt)/.test(c.kind) ? 700 : 300);
    }
  } finally { setSpeed(sp0 >= 3 ? 3 : 1); snapHome(); setRunnersToBases(rb0); putBatter(); SC.ball.vis = bvis; }
  return out; }"""
# 검토 runner-2 → v266: 견제 미니게임(04 #pickoff-mg)은 v7 도루 저지 패널(06-v266-minigames, C9MG.steal)로 바뀌었다.
#  같은 뜻을 새 패널에서 잰다 — 패널 캔버스의 drawImage 를 걸어 빨강 주자 시트(runner_run · runner_slide · runner_idle)의 행(= 8방향)과
#  필드 좌표(필드 그림 변환의 역)를 프레임마다 모은다. 리드(intro · live) = 1루(774,436) → 주자 벡터와 반평면, 귀루(견제 아웃 finish) = 프레임 이동과 cos.
#  견제 아웃이 나야 귀루가 있으니 판정 구간 가운데(ph≈0.5)에서 누른다. 경기 엔진은 사람 입력 차례(선택창)에서 기다리는 중이다.
R3_JS = r"""async ()=>{
  const W = ms => new Promise(r => setTimeout(r, ms)), RAF = () => new Promise(r => requestAnimationFrame(r));
  const psr = _pendingSkipResolve; let res = null, err = null, dec = null; const fr = [];
  const IM = { R: CHARACTER_IMAGES_RED['atlases/runner_run.png'], S: CHARACTER_IMAGES_RED['atlases/runner_slide.png'], I: CHARACTER_IMAGES_RED['anchors/05_runner_anchor_8way.png'] };
  // 팩 행 순서 UP · UR · R · DR · DOWN · DL · L · UL(화면 좌표, y 아래로)
  const DV = [[0, -1], [.7071, -.7071], [1, 0], [.7071, .7071], [0, 1], [-.7071, .7071], [-1, 0], [-.7071, -.7071]];
  let cv = null, alive = true, Minv = null, RUN = 0;
  const hook = () => { const c2 = document.querySelector('#c9-mg .game canvas'); if(!c2 || c2 === cv) return; cv = c2;
    const c = cv.getContext('2d'); if(c.__r3) return; c.__r3 = 1; const di = c.drawImage;
    c.drawImage = function(im){ try{
      if(arguments.length === 5 && arguments[3] === 984) Minv = c.getTransform().inverse();
      else if(arguments.length === 9 && Minv){ const k = im === IM.R ? 'R' : im === IM.S ? 'S' : im === IM.I ? 'I' : null;
        if(k){ const T = c.getTransform(), p = Minv.transformPoint(new DOMPoint(T.e, T.f)), d = C9MG.debug() || {};
          fr.push({ k, row: Math.round(arguments[2] / 128), x: p.x, y: p.y, act: d.act, st: d.state, run: RUN }); } } }catch(e){}
      return di.apply(c, arguments); }; };
  const press = () => { const b = document.querySelector('#c9-mg .action'); if(b) b.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, cancelable: true, button: 0, isPrimary: true, pointerType: 'mouse' })); };
  (async () => { while(alive){ hook(); await RAF(); } })();
  const won = new Set();   // 견제 아웃이 난 판 — 귀루는 이 판들의 finish 만
  const moved = () => { let m = 0; const F = fr.filter(f => f.act === 'mini' && f.st === 'finish' && won.has(f.run));
    for(let i = 1; i < F.length; i++) if(F[i].run === F[i - 1].run && Math.hypot(F[i].x - F[i - 1].x, F[i].y - F[i - 1].y) >= 0.05) m++; return m; };
  let runs = 0;
  try{
    // 귀루는 약 0.5초(판 시간) — 프레임이 드문 환경(폰 DPR 3)에서는 표본이 모자라 판을 되풀이해 모은다(최대 4판). 귀루가 긴 '좋음' 구간을 노린다
    while(runs < 4 && (moved() < 8 || fr.filter(f => f.act === 'mini' && f.st !== 'finish').length < 5)){
      runs++; cv = null; Minv = null;
      const p = pickoffMinigame({ name: '견제시험', spd: 55 }, 1, 60);
      let t0 = performance.now(), pressed = false; dec = null; RUN = runs;
      while(performance.now() - t0 < 12000){ const d = C9MG.debug(); if(!d) break;
        if(d.act === 'event' || d.act === 'film'){ await W(60); continue; }
        if(d.act === 'mini' && d.state === 'live' && !pressed){
          // 판정은 마지막으로 그린 프레임의 표지(mark)로 난다 — 그 표지가 판정 구간 안일 때 곧바로 누른다(프레임이 드물어도 어긋나지 않게).
          //  귀루가 긴 '좋음'(가운데 밖) 띠를 먼저 노리고, 1.5초가 지나면 구간 안 어디든
          const off = Math.abs((d.mark || 0) - .5), z = d.zone || 0, late = performance.now() - d.liveAt > 1500;
          if(off <= z * .45 && (late || off > z * .17)){ press(); pressed = true; }
          await RAF(); continue; }
        if(d.act === 'result'){ dec = d.decision; await W(700); press(); break; }
        await RAF(); }
      res = await Promise.race([p, W(8000).then(() => 'timeout')]);
      if(dec && dec.win) won.add(runs);
      if(res === 'timeout') break;
      await W(300);
    }
  } catch(e){ err = String(e).slice(0, 200); }
  finally { alive = false; try{ if(C9MG.active()) C9MG.kill(); }catch(e){} _pendingSkipResolve = psr; }
  const M = fr.filter(f => f.act === 'mini');
  // 리드 — 1루 → 주자 벡터(리드 쪽)와 그린 셀 방향이 반대 반평면(< 0)이면 뒷걸음. 리드 중 '살짝 뒤로'(caution) 는 몸 방향을 안 바꾸는 시안 동작
  const L = M.filter(f => (f.st === 'intro' || f.st === 'live') && (f.k === 'I' || f.k === 'R')); let lback = 0; const lidx = new Set();
  for(const f of L){ const v = DV[f.row] || [0, 0], lx = f.x - 774, ly = f.y - 436, n = Math.hypot(lx, ly) || 1; lidx.add(f.row); if((v[0] * lx + v[1] * ly) / n < 0) lback++; }
  // 귀루 — 견제 아웃(finish) 동안 프레임 이동과 그린 셀 방향
  const S = M.filter(f => f.st === 'finish' && won.has(f.run)); let back = 0, moving = 0; const idx = new Set();
  for(let i = 1; i < S.length; i++){ if(S[i].run !== S[i - 1].run) continue; const dx = S[i].x - S[i - 1].x, dy = S[i].y - S[i - 1].y, n = Math.hypot(dx, dy); if(n < 0.05) continue;
    const v = DV[S[i].row] || [0, 0]; idx.add(S[i].row); moving++; if((v[0] * dx + v[1] * dy) / n < -0.5) back++; }
  return { res, err, runs, won: won.size, dec: dec && { win: dec.win, perfect: dec.perfect, timeout: dec.timeout }, n: fr.length, s: S.length, moving, back, idx: [...idx], r: L.length, lback, lidx: [...lidx] }; }"""

def flow_runner(br):
    errs = []
    print("\n[R] 도루 실패 귀루 방향(폰 390×844@3)")
    ctx, pg, e = open_page(br); errs += e
    try:
        if not into_game(pg): ck("Rx", "경기 진입", False); return errs
        # 사람 입력 차례(선택창이 열린 채 엔진이 기다리는 동안)에 연출만 직접 돌린다
        st = drive(pg, lambda s: s["vis"] and s["mode"] in ("pitch", "fan"), 120, lambda s: True)
        if not st: ck("R1", "귀루 — 입력 대기 상태 미도달", False); return errs
        cells = [{"fb": fb, "spd": spd, "gs": gs} for fb in (1, 2) for spd in (30, 60, 90) for gs in (1, 3)]
        t0 = time.time(); r = pg.evaluate(R1_JS, cells); MEAS["R1"] = r
        bad = []
        for c in r:
            k = f"{c['fb']}루 spd{c['spd']} ×{c['gs']}"
            cl = c.get("call")
            if not cl: bad.append(f"{k} 귀루 호출 못 잡음"); continue
            if cl["want"] is None or cl["dirAfter"] != cl["want"] or cl["act"]: bad.append(f"{k} 뒷걸음 — 가는 방향 {cl['want']} · 보는 방향 {cl['dirAfter']} · act {cl['act']}")
            if c["back"] >= 3 and c["backMs"] >= 50: bad.append(f"{k} 뒷걸음 프레임 {c['back']}개 {c['backMs']}ms(방향 {c['dirs']})")
            if c["gs"] == 1 and c["moving"] < 3: bad.append(f"{k} 표본 — 움직인 프레임 {c['moving']}")   # 3배속 귀루는 2~3프레임(소프트웨어 렌더) — 방향은 위 호출 직후 dir 로 본다
        ck("R1", f"도루 실패 귀루 — 12칸(1 · 2루 × 속도 30 · 60 · 90 × 배속 1 · 3) 가는 방향을 본다 · 반대 방향 프레임 최대 {max([c['back'] for c in r] or [0])} · {time.time() - t0:.0f}s",
           not bad, "; ".join(bad)[:600])
        # R2 — 같은 원인의 다른 복귀(검토 runner-1 · 3 · 4 · 5): 야수 · 임시 주자 전부, 프레임마다 그린 클립 방향 ↔ 이동 방향
        cells2 = [{"kind": "steal", "fb": 1, "gs": 1}, {"kind": "steal", "fb": 1, "gs": 3}, {"kind": "steal", "fb": 2, "gs": 1},
                  {"kind": "caught", "fb": 2, "gs": 2}, {"kind": "caught", "fb": 2, "gs": 3}, {"kind": "caught", "fb": 1, "gs": 3},
                  {"kind": "sto", "gs": 1}, {"kind": "sto", "gs": 3}, {"kind": "sto", "gs": 3}, {"kind": "fumble", "gs": 1}, {"kind": "shorthop", "gs": 1},
                  {"kind": "walk", "gs": 1}, {"kind": "walk", "gs": 3}, {"kind": "hit2", "gs": 1}, {"kind": "hit2", "gs": 1}, {"kind": "hit2", "gs": 3},
                  {"kind": "bunt", "gs": 1}, {"kind": "buntf", "gs": 1}, {"kind": "bunt", "gs": 3}, {"kind": "actmove", "gs": 1}]
        t0 = time.time(); r2 = pg.evaluate(R2_JS, cells2); MEAS["R2"] = r2; bad = []
        for c in r2:
            k = f"{c['kind']}{c['fb'] or ''} ×{c['gs']}"
            if c.get("err"): bad.append(f"{k} 표본 — 연출 오류 {c['err']}"); continue
            if c["skipped"]: bad.append(f"{k} 표본 — 채우기 박자가 안 돎"); continue
            if c["mv"] < 3: bad.append(f"{k} 표본 — 움직인 프레임 {c['mv']}")
            if c["kind"] in ("steal", "sto") and c["gs"] == 1 and c["post"] < 3: bad.append(f"{k} 표본 — 끝난 뒤 야수 복귀 프레임 {c['post']}")   # 검토 4차: 1배속 커버 복귀를 실제로 쟀다(3배속은 2~3프레임에 끝남)
            if c["kind"] == "actmove" and c["mv3b"] < 3: bad.append(f"{k} 표본 — 3루수 이동 프레임 {c['mv3b']}")
            for s in c["per"]:
                if s["back"] >= 3 and s["backMs"] >= 50: bad.append(f"{k} {s['k']} 뒷걸음[{c['kind']}] {s['back']}프레임 {s['backMs']}ms {s['clips']}")
            if c["jumps"]: bad.append(f"{k} 주자 순간이동[{c['kind']}] {c['jumps']}")
            if c["kind"] == "actmove" and c["flips"]: bad.append(f"{k} 동작 되돌이[{c['kind']}] {c['flips']}")
        mx = max([s["back"] for c in r2 for s in c["per"]] or [0]); fl = [f for c in r2 for f in c["flips"]]
        ck("R2", f"도루 성공 · 도루 실패 · 히트앤런 도루자 · 채우기 박자 · 볼넷 귀루 · 장타 컷오프 · 번트 · 동작 남은 이동 {len(r2)}장면 — 야수 · 주자가 가는 방향을 본다"
                 f"(반대 방향 프레임 최대 {mx}) · 이름으로 본 주자 자리가 이어진다 · 제자리 방향 뒤집힘(참고) {len(fl)} · {time.time() - t0:.0f}s",
           not bad, "; ".join(bad)[:700])
        # R3 — 견제 미니게임 귀루(검토 runner-2 → v266 도루 저지 패널)
        r3 = pg.evaluate(R3_JS); MEAS["R3"] = r3; bad = []
        if not r3 or r3.get("err") or r3.get("res") == "timeout": bad.append(f"미니게임 못 돌림 {r3}")
        elif not r3.get("won"): bad.append(f"표본 — 견제 아웃이 안 났다(귀루 없음) {r3.get('dec')}")
        else:
            if r3["moving"] < 5: bad.append(f"표본 — 귀루 움직임 {r3['moving']}")
            if r3["back"]: bad.append(f"귀루 뒷걸음 {r3['back']}/{r3['moving']} · 셀 방향 {r3['idx']}")
            if r3.get("r", 0) < 5: bad.append(f"표본 — 리드 프레임 {r3.get('r')}")
            if r3.get("lback"): bad.append(f"리드 뒷걸음 {r3['lback']}/{r3['r']} · 셀 방향 {r3.get('lidx')}")
        ck("R3", f"견제 미니게임(v266 도루 저지 패널) 리드 · 귀루 — 셀 방향 리드 {r3 and r3.get('lidx')} · 귀루 {r3 and r3.get('idx')} · 프레임 {r3 and r3.get('r')}/{r3 and r3.get('moving')} · {r3 and r3.get('runs')}판", not bad, "; ".join(bad))
    except Exception as ex:
        ck("Rx", "R 흐름이 끝까지 돌았다", False, repr(ex)[:300])
    finally:
        db = errbox(pg)
        if db: errs.append("개발용 오류 상자: " + db)
        ctx.close()
    return errs

def main():
    t_all = time.time(); allerrs = []
    import socketserver
    socketserver.TCPServer.request_queue_size = 128
    srv = serve(str(ROOT), PORT)
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=find_chrome(), args=LAUNCH)
        for f, fn in (("B", flow_unit), ("B", flow_game), ("R", flow_runner)):
            if not want_flow(f): continue
            if NEG.on and NEG.m == "buntcnt" and fn is flow_game: continue   # B1 만 기대(실제 경기는 확률 — 대조 판정에 안 쓴다)
            t0 = time.time()
            try: allerrs += fn(br)
            except Exception as e: ck(f + "x", f"{f} 흐름이 끝까지 돌았다", False, repr(e)[:300])
            print(f"    [{fn.__name__}] {time.time() - t0:.0f}s", flush=True)
        br.close()
    srv.shutdown()
    if not NEG.on: ck("E1", "자바스크립트 오류 0", not allerrs, str(allerrs[:3]))
    if OUT:
        try: Path(OUT).write_text(json.dumps(MEAS, ensure_ascii=False, indent=1), encoding="utf-8")
        except Exception as e: print("측정 저장 실패:", e)
    failed = [f"{k} {n} — {d}" for k, n, ok, d in results if not ok]
    if NEG.on: raise SystemExit(NEG.verdict(failed))
    n_ok = sum(1 for r in results if r[2])
    print(f"\n{'═══ 전부 통과' if not failed else '═══ 실패 있음'} ({n_ok}/{len(results)}) ═══  {time.time() - t_all:.0f}s")
    if not results: print("표본 0 — FAIL"); raise SystemExit(1)
    raise SystemExit(0 if not failed else 1)

if __name__ == "__main__": main()
