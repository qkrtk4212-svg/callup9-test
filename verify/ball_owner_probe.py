#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ball_owner_probe.py — 공을 '가져간' 연출이 그 공을 혼자 쓰는가 (v237 · d98)

[무엇을 잡나] 공 좌표를 쓰는 흐름이 둘이면 공이 한 프레임에 튄다. 이 저장소에서 실제로 두 번 났다.
  ⓐ v234 visual_qa [17] — 삼진 연출(animateStrikeout)이 공을 숨겼다가 미트에 놓는 사이, 옛 경기 고리의 귀구 호가
     같은 공을 마운드 쪽으로 되끌었다(57 유닛). v235 의 경기 세대(_playGen)가 옛 고리를 끊었다.
  ⓑ v235 까지 — 도루 연출(placeBallAtPlate)이 날고 있는 귀구(startBallHome — 비차단)를 기다리지 않았다. 안타 · 실책 직후 도루면
     도루가 숨긴 공을 귀구의 throwFrom 이 다시 보이게 하고, 홈에 놓은 공을 귀구 호가 송구 경로로 되끌었다(79 유닛). v237 고침.
  자연 플레이에서 ⓑ 의 여유는 15 ms 까지 붙었지만(귀구 최장 1.12초 · 도루까지 1.1초 고정) 드물어 visual_qa 는 못 본다 —
  visual_qa 는 케이스 사이에 1초 넘게 쉬어 '안타 직후 도루' 순서 자체가 생기지 않는다.

[어떻게] MASTER 강제를 **같은 타석 경계에서** 이어 붙인다(앞 케이스가 소비되면 곧바로 다음 케이스).
  · B1 — 안타→도루 · 실책→도루를 귀구 0.3초 지연(스트레스: 긴 중계 귀구)으로 돌린다. 도루가 공을 가져갈 때 귀구가 날고 있던 표본이 있어야 한다.
  · B2 — 삼진 · 히트앤런을 투구 앞 빈 await 한 칸(visual_qa [17] 재현 조건)과 함께 돌린다.
  판정(B1 · B2): 소유자(placeBallAtPlate · animateStrikeout)가 공을 처음 쓴 뒤(숨김 · 대입) 끝나고 0.4초까지, 소유자 흐름이 아닌 곳에서
  공 x · y · vis 를 쓴 것이 없어야 한다 — ⓘ 소유자보다 먼저 만든 공 호 ⓘⓘ 다른 흐름이 만든 공 호 ⓘⓘⓘ 다른 흐름의 대입 ⓘⓥ followHeldBall.
  흐름은 쓰기마다 잡은 스택(비동기 포함)으로 가른다. B3 — 반이닝 고리 동시 실행 ≤ 1.

[음성 대조] BALLOWN_NEGCTRL=1 — placeBallAtPlate 의 귀구 대기를 지운다(v235 상태) → B1 이 울어야 한다.
            BALLOWN_NEGCTRL=2 — 삼진 연출 직전에 마운드로 가는 공 호를 띄워 둔다(옛 고리의 귀구 — v234 [17]) → B2 가 울어야 한다.
종료코드 0 통과 · 1 실패 · 대조 모드 42/43.
"""
import sys, os, json, time, asyncio
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import visual_qa as vq                       # HOOK(타석 경계 주입) · BOOT · RESTART · SEED_JS · LOOPS_JS 를 그대로 쓴다
from local_server import serve_directory
from _chrome import find_chrome
from _negctrl import Control
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEG = Control("BALLOWN", {
    "1": "placeBallAtPlate 의 귀구 대기(v237)를 지운다 — 도루가 날고 있는 귀구를 기다리지 않던 v235 상태 그대로",
    "2": "삼진 연출 직전에 마운드로 가는 공 호를 하나 띄워 둔다 — 옛 경기 고리의 귀구가 같은 공을 쓰던 v234 [17] 상태",
})
SEED = 42
SLOW_RETURN_MS = 300          # B1 스트레스: 귀구 앞 지연(긴 중계 귀구 흉내)
TAIL_MS = 400                 # 소유자가 끝난 뒤에도 '가져간 공' 으로 보는 구간(다음 프레임 덮어쓰기 포착)
OWNERS = ("animateStrikeout", "placeBallAtPlate")
GUARD = "if(_ballHomeJob && !gameSkipped && !inningSkip) await awaitBallHome();"

BLOCKS_B1 = ["single,steal2", "error,steal2"]
BLOCKS_B2 = ["so", "hitrun"]
REPS_B1, REPS_B2 = 4, 5
MIN_STEAL, MIN_STEAL_INFLIGHT, MIN_SO = 6, 2, 5

def queue():
    q, k = [], 0
    base = {"single": [0,0,0], "error": [0,0,0], "steal2": [1,0,0], "so": [1,0,0], "hitrun": [1,0,0]}
    for reps, blocks in ((REPS_B1, BLOCKS_B1), (REPS_B2, BLOCKS_B2)):
        for r in range(reps):
            for blk in blocks:
                for m in blk.split(","):
                    q.append({"name": f"{k}:{m}", "master": m, "bases": list(base[m]), "outs": None, "salt": k}); k += 1
    return q

# ── 페이지 쪽 ─────────────────────────────────────────────────────────
# 투구 앞 빈 await 한 칸 — visual_qa [17] 재현 조건(v234). 소스를 다시 정의한다(함수 선언은 window 프로퍼티라 호출부가 전역 이름으로 찾는다).
AWAIT_JS = r"""()=>{ const src = animatePackPitch.toString(), n = 'leadOffRunners();', i = src.indexOf(n);
  if(i < 0 || src.indexOf(n, i+1) >= 0) return false;
  window.animatePackPitch = (0, eval)('(' + src.slice(0,i) + 'await Promise.resolve(); ' + src.slice(i) + ')'); return true; }"""
NEG1_JS = r"""(guard)=>{ const src = placeBallAtPlate.toString(); if(src.indexOf(guard) < 0) return false;
  window.placeBallAtPlate = (0, eval)('(' + src.replace(guard, '') + ')'); return true; }"""
SLOW_JS = r"""(ms)=>{ const f = window.returnBallToPitcher;
  window.returnBallToPitcher = async function(){ await sleep(ms); return f.apply(this, arguments); }; return true; }"""
# 기록: SC.ball.x/y/vis 접근자 + ballArc 감싸기 + 소유자 · 귀구 진입점 표시. ⚠ 감싸기는 전부 **같은 약속을 그대로** 돌려준다(async 래퍼는 순서를 바꾼다).
REC_JS = r"""()=>{
  if(window.__bo) return false;
  Error.stackTraceLimit = 40;
  const L = window.__bo = { ev:[], arcs:{}, seq:0, cur:null, own:0, until:0 };
  const r1 = v => (typeof v==='number') ? Math.round(v*10)/10 : v;
  const now = () => Math.round(performance.now()*10)/10;
  const stk = () => (new Error()).stack.split('\n').slice(3,24).map(l=>l.trim().replace(/^at /,'').replace(/^async /,'')
      .replace(/\s*\(.*$/,'').replace(/\s+@.*$/,'').replace(/^(?:https?:)?\S*\/[^/\s]+:\d+:\d+$/,''))
      .filter(n => n && !n.startsWith('window.'));   /* 감싸기 층(이 검사 · visual_qa · 대조의 window.* 래퍼)은 흐름이 아니다 */
  const B = SC.ball;
  for(const k of ['x','y','vis']){
    let v = B[k];
    Object.defineProperty(B, k, { configurable:true, enumerable:true, get(){ return v; },
      set(n){ if(n!==v){ const o = { t:now(), k, v:r1(n) };
                if(L.cur) o.arc = L.cur; else if(L.own > 0 || performance.now() < L.until) o.s = stk();
                L.ev.push(o); }
              v = n; } });
  }
  const oa = window.ballArc;
  window.ballArc = function(){
    const id = ++L.seq; L.arcs[id] = { t:now(), s:stk() };
    const n0 = _tweens.length, p = oa.apply(this, arguments);
    if(_tweens.length > n0){ const tw = _tweens[_tweens.length-1], s0 = tw.step;
      tw.step = function(t){ const pv = L.cur; L.cur = id; try{ return s0.call(this, t); } finally { L.cur = pv; } }; }
    return p;
  };
  for(const nm of ['animateStrikeout','placeBallAtPlate','returnBallToPitcher']){
    const f = window[nm], own = (nm !== 'returnBallToPitcher');
    window[nm] = function(){
      L.ev.push({ t:now(), k:'call', v:nm, s:stk() }); if(own) L.own++;
      const r = f.apply(this, arguments);
      const done = () => { L.ev.push({ t:now(), k:'ret', v:nm }); if(own){ L.own--; L.until = performance.now() + 450; } };
      if(r && typeof r.then==='function') r.then(done, done); else done();
      return r; };
  }
  return true; }"""
NEG2_JS = r"""()=>{ const f = window.animateStrikeout;
  window.animateStrikeout = function(){
    try{ if(!gameSkipped && !inningSkip){ SC.ball.vis = true; ballArc(MOUND.x, MOUND.y + 4, 700, 12, null); } }catch(e){}
    return f.apply(this, arguments); }; return true; }"""
QUEUE_JS = r"""(q)=>{ window.__boq = q; const V = window.__vqa, mt = window.masterTake;
  window.masterTake = function(kind, bases, outs){
    if(kind==='tactic' && !V.nextCase && window.__boq.length){ V.nextCase = window.__boq.shift(); V.applied = null; }
    return mt.apply(this, arguments); };
  return true; }"""

# ── 판정 ───────────────────────────────────────────────────────────────
def analyse(ev, arcs):
    stacks = {nm: [] for nm in OWNERS}; wins = []
    for o in ev:
        if o["k"] == "call" and o["v"] in OWNERS: stacks[o["v"]].append(o)
        elif o["k"] == "ret" and o["v"] in OWNERS and stacks[o["v"]]:
            c = stacks[o["v"]].pop(0); wins.append((c["t"], o["t"], o["v"], c))
    wins.sort(key=lambda w: w[0])
    # 귀구가 날고 있었나(도루 표본의 스트레스 성립 여부)
    rb_open, inflight = 0, {}
    for o in ev:
        if o["v"] == "returnBallToPitcher": rb_open += 1 if o["k"] == "call" else (-1 if o["k"] == "ret" else 0)
        if o["k"] == "call" and o["v"] == "placeBallAtPlate": inflight[o["t"]] = rb_open > 0
    out = []
    for (t0, t1, nm, c) in wins:
        caller = (c.get("s") or [None])[0]
        chain = {nm, caller}
        own_w = [o["t"] for o in ev if t0 < o["t"] <= t1 + 1 and o["k"] in ("x","y","vis") and nm in (o.get("s") or [])]
        tw = min(own_w) if own_w else t1
        bad = []
        for o in ev:
            if o["t"] < tw or o["t"] > t1 + TAIL_MS or o["k"] not in ("x","y","vis"): continue
            if "arc" in o:
                a = arcs.get(str(o["arc"])) or {}
                if a.get("t", 1e18) < tw: bad.append(("앞서 만든 호", o, a))
                elif not (chain & set(a.get("s") or [])): bad.append(("남의 호", o, a))
            elif "s" in o:
                if o["t"] == tw and nm in o["s"]: continue
                if "followHeldBall" in o["s"]: bad.append(("followHeldBall", o, None))
                elif not (chain & set(o["s"])): bad.append(("남의 대입", o, None))
        out.append({"nm": nm, "caller": caller, "t0": t0, "t1": t1, "bad": bad, "inflight": inflight.get(t0, False)})
    return out

async def run():
    q = queue()
    t_start = time.time()
    with serve_directory(ROOT) as base:
        async with async_playwright() as p:
            br = await p.chromium.launch(executable_path=find_chrome(),
                args=["--no-sandbox","--disable-dev-shm-usage","--autoplay-policy=no-user-gesture-required"])
            ctx = await br.new_context(viewport={"width":430,"height":932}, device_scale_factor=2)
            pg = await ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            await pg.goto(base + "/game.html", wait_until="load", timeout=90000)
            await pg.wait_for_timeout(1600)
            await pg.evaluate(vq.LOOPS_JS)
            await pg.evaluate(vq.SEED_JS, SEED)
            await pg.evaluate(vq.BOOT)
            await pg.evaluate(vq.HOOK)
            if not await pg.evaluate(AWAIT_JS): NEG.stale.append("animatePackPitch 에 leadOffRunners(); 가 하나가 아니다 — 재현 조건을 못 넣었다"); print("⚠ 빈 await 주입 실패")
            if NEG.is_("1"):
                NEG.expects("B1")
                if not await pg.evaluate(NEG1_JS, GUARD): NEG.stale.append("placeBallAtPlate 에 귀구 대기가 없다 — 대조가 겨누는 코드가 사라졌다")
            await pg.evaluate(SLOW_JS, SLOW_RETURN_MS)
            await pg.evaluate(REC_JS)
            if NEG.is_("2"):
                NEG.expects("B2"); await pg.evaluate(NEG2_JS)
            await pg.evaluate(QUEUE_JS, q)
            while time.time() - t_start < 420:
                st = await pg.evaluate("()=>({on:!!(document.getElementById('s-game')&&document.getElementById('s-game').classList.contains('on')), left:window.__boq.length, nx:!!window.__vqa.nextCase, open:!!window.__vqa.open})")
                if st["left"] == 0 and not st["nx"] and not st["open"]:
                    await pg.wait_for_timeout(2500); break
                if not st["on"]:
                    await pg.evaluate(vq.RESTART); continue
                await pg.wait_for_timeout(400)
            d = await pg.evaluate("()=>({ev:window.__bo.ev, arcs:window.__bo.arcs, left:window.__boq.length, loops:window.__loops})")
            await ctx.close(); await br.close()
    d["errs"] = errs; d["elapsed"] = round(time.time() - t_start, 1)
    return d

def main():
    d = asyncio.run(run())
    res = analyse(d["ev"], d["arcs"])
    steals = [r for r in res if r["nm"] == "placeBallAtPlate" and r["caller"] in ("animateSteal", "animateStealCaught")]
    others = [r for r in res if r["nm"] == "placeBallAtPlate" and r not in steals]
    sos = [r for r in res if r["nm"] == "animateStrikeout"]
    fails = []
    def report(tag, title, rows, need, extra_ok=True, extra_msg=""):
        badrows = [r for r in rows if r["bad"]]
        ok = (len(rows) >= need) and not badrows and extra_ok
        print(f"  {'✅' if ok else '❌'} {tag} {title} — 표본 {len(rows)}(≥{need}) · 경합 {len(badrows)}{extra_msg}")
        for r in badrows[:4]:
            kinds = {}
            for b in r["bad"]: kinds[b[0]] = kinds.get(b[0], 0) + 1
            first = r["bad"][0]
            src = (first[2] or {}).get("s") if first[2] else first[1].get("s")
            print(f"       {r['nm']} ← {r['caller']} @{r['t0']:.0f} {kinds} · 첫 남의 쓰기 +{first[1]['t']-r['t0']:.0f} ms {first[1]['k']}={first[1]['v']} · 쓴 흐름: {' < '.join((src or [])[:5])}")
        if not ok: fails.append(tag)
    print(f"ball_owner_probe — 시드 {SEED} · 귀구 지연 {SLOW_RETURN_MS} ms · 투구 앞 빈 await · 남은 큐 {d['left']} · {d['elapsed']}s")
    inflight = sum(1 for r in steals if r["inflight"])
    report("B1", "도루가 공을 가져간 뒤 날고 있던 귀구가 공을 쓰지 않는다(안타 · 실책 직후 도루, 귀구 0.3초 지연)", steals, MIN_STEAL,
           inflight >= MIN_STEAL_INFLIGHT, f" · 가져갈 때 귀구가 날고 있던 표본 {inflight}(≥{MIN_STEAL_INFLIGHT} — 스트레스 성립)")
    report("B2", "삼진 연출이 공을 가진 동안 다른 흐름이 공을 쓰지 않는다(투구 앞 빈 await — visual_qa [17] 조건)", sos, MIN_SO)
    if others:
        report("B1b", "삼진 뒤 도루자 송구(animateStrikeThrowOut)의 공도 혼자 쓴다", others, 0)
    lp = d.get("loops") or {}
    ok3 = lp.get("max") == 1
    print(f"  {'✅' if ok3 else '❌'} B3 반이닝 고리 동시 실행 ≤ 1 — 최대 {lp.get('max')}")
    if not ok3: fails.append("B3")
    if d["left"] or d["errs"]:
        print(f"  ❌ B0 강제 큐를 다 돌았다 · JS 오류 0 — 남은 큐 {d['left']} · 오류 {d['errs'][:2]}"); fails.append("B0")
    if NEG.on:
        raise SystemExit(NEG.verdict(fails))
    print("ball_owner_probe: " + ("ALL PASS" if not fails else "FAIL " + ", ".join(fails)))
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
