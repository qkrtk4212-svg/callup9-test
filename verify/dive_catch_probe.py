#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dive_catch_probe.py — v228 [사용자 지시 19차] "뜬공 다이빙 포구 이슈 해결할 것" 의 계약을 **결정적으로** 잰다.

[결함 — v227 까지] 다이빙·슬라이딩 뜬공 아웃은 매번 포구 순간 공과 야수가 3.7~4.8 m 떨어져 있었고(6분 자동 경기 3/3),
  holdBall 의 이음새가 그 거리를 0.1초에 끌어 붙였다(공이 혼자 날아와 꽂힌다 — play_feel F22 가 드물게 잡았다: 연속 3회 조건 때문).
  땅볼 · 번트의 투수 슬라이딩도 같은 원인(지연 0 · 바라보는 방향 2.9 m)으로 공과 떨어져 끝났다.
[계약]
  C1 뜬공 다이빙·슬라이딩 포구 간격 — 포구(holdBall) 순간 공과 야수 ≤ 1.5 m(holdBall 의 이음새 문턱 — 그 안이면 이음새가 돌지 않는다). 보통 포구도 같은 문턱.
  C2 다이빙이 실제로 나온다 — 다이빙·슬라이딩을 뽑은 판(kindR < 0.45) 가운데 실제로 몸을 던진 판이 절반 이상(고침이 몸 던지기를 조용히 없애지 않았다).
  C3 런지는 공 위에서 끝난다 — 미끄러짐이 끝난 순간 야수와 낙구점 ≤ 1.5 m.
  C4 땅볼 · 번트 슬라이딩 — 그 야수가 송구(throwFrom)를 시작하는 순간 공과 ≤ 1.5 m(송구의 이음새가 공을 끌어 오지 않는다), 슬라이딩 표본 ≥ 4.
  C5 자바스크립트 오류 0.
[방법] 경기에 들어가 전술을 수동으로 두면 경기 루프가 전술창에서 멈춘다 — 그 사이 animateFlyOut · animateGroundOut 을 **직접** 부른다.
  Math.random 을 대기열로 바꿔 낙구점(lane · depth)과 포구 종류(kindR)를 고정한다(gameSfx 도 난수를 쓰므로 소리는 끈다).
  구장 4곳(공터 · 프로 · 돔 · 동네) × 뜬공 12 = 48판, 땅볼 투수 슬라이딩 4 · 번트 슬라이딩 4.
[음성 대조] DIVE_NEGCTRL=1 — lungeIntoDive 를 v227 몸통(겨냥점 무시, 바라보는 방향 2.9 m)으로 → C1 · C3 이 울어야 한다.
            DIVE_NEGCTRL=2 — lungeGameMs 를 0 으로(몸 던지기가 전부 보통 포구로 바뀐 회귀) → C2 가 울어야 한다.
사용: python verify/dive_catch_probe.py [port]"""
import sys, json
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "verify"))
from _chrome import find_chrome
from _game_harness import serve, enter_game, wait_panel
from _negctrl import Control
from playwright.sync_api import sync_playwright

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8977
import os
SRV_DIR = os.environ.get("DIVE_SRV_DIR") or str(ROOT)          # 고치기 전 납품본에서 울려 보는 데 쓴다(release 폴더 · callup-nine-v227.html)
PAGE = os.environ.get("DIVE_PAGE") or "game.html"
NEG = Control("DIVE", {
    "1": "lungeIntoDive 가 겨냥점을 무시하고 홈 쪽으로 2.9 m 미끄러진다(v212 가정 — 원인 ③ 공을 보지 않는 런지) — C1 · C3 이 울어야 한다",
    "2": "lungeGameMs 를 0 으로 — 몸 던지기가 전부 보통 포구로 바뀐 회귀 — C2 가 울어야 한다",
})
NEG1_JS = r"""()=>{ window.lungeIntoDive = function(a, key, durMs){
  if(!a || gameSkipped || inningSkip) return; a._diveAim = null;
  const _d = dirOf(PLATE.x - a.x, PLATE.y - a.y); const v = DIRV[((_d == null ? a.dir : _d)|0)&7];   /* v212 의 가정 — 외야수는 홈 쪽에서 공으로 온다 → 홈 쪽으로 미끄러진다(원인 ③: 공을 보지 않는 런지) */
  let tx = a.x + v[0]*DIVE_M*FIELD_UX, ty = a.y + v[1]*DIVE_M*FIELD_UY;
  if(a.id==='lf'||a.id==='cf'||a.id==='rf'){ const c=clampToField(tx,ty,ACTOR_CLAMP_MARGIN,ACTOR_DEG_INSET); tx=clampToIdleView(c.x); ty=c.y; }
  a._slideT0 = performance.now(); a._slideDur = durMs*DIVE_TRAVEL_FRAC; a.run = false;
  a._lungeP = tweenTo(a, {x:tx, y:ty}, durMs*DIVE_TRAVEL_FRAC*gameSpeed, easeOut); }; return true; }"""
NEG2_JS = "()=>{ window.lungeGameMs = ()=>0; return true; }"
CASES_FLY = [(0.5, 0.5, 0.10), (0.5, 1.0, 0.40), (0.0, 0.5, 0.10), (1.0, 0.5, 0.40), (0.25, 0.25, 0.10), (0.75, 0.75, 0.40),
             (0.5, 0.125, 0.10), (0.4, 0.9, 0.40), (0.6, 0.3, 0.10), (0.15, 0.6, 0.40), (0.85, 0.4, 0.10), (0.5, 0.7, 0.80)]
RUN = r"""async (o)=>{
  window.gameSfx = function(){};
  const realRandom = Math.random;
  const out = {fly:[], ground:[]};
  const save = G.player.stadium;
  /* 기록 — playAct(런지 시작) · holdBall(포구) · throwFrom(땅볼 송구 시작) · 런지 끝 */
  const PA = window.playAct, HB = window.holdBall, TF = window.throwFrom;
  let cur = null;
  /* 몸을 던졌는가 = 그 야수의 동작 클립이 sliding_catch 로 정해졌다(옛 코드 · 새 코드 공통). 미끄러짐이 끝나는 시각 = lungeIntoDive 가 적는 _slideDur 뒤 */
  window.playAct = function(a, kind){ const r = PA.apply(this, arguments);
    const c = cur;
    if(c && a && a.id === c.fid && (kind==='dive'||kind==='slide') && a.act && a.act.key && a.act.key.startsWith('fielder.sliding_catch.')){
      c.lunged = kind; const d = a._slideDur || 0; setTimeout(()=>{ if(!c.lungeEnd) c.lungeEnd = {x:a.x, y:a.y}; }, d + 30); }
    return r; };
  window.holdBall = function(a){ if(cur && a && cur.mode==='fly' && a.id === cur.fid && cur.gap == null) cur.gap = metresBetween(SC.ball.x, SC.ball.y, a.x, a.y);
    return HB.apply(this, arguments); };
  window.throwFrom = function(a){ if(cur && a && cur.mode==='ground' && a.id === cur.fid && cur.gap == null) cur.gap = metresBetween(SC.ball.x, SC.ball.y, a.x, a.y);
    return TF.apply(this, arguments); };
  const HA = window.hitArc;
  window.hitArc = function(x, y, kind){ if(cur && cur.land == null) cur.land = {x, y}; return HA.apply(this, arguments); };
  const queue = (arr)=>{ let i = 0; Math.random = ()=> (i < arr.length ? arr[i++] : 0.5); };
  try{
    await awaitBallHome();                       /* 진행 중이던 타석의 꼬리가 남아 있으면 먼저 끝낸다 */
    for(const st of o.stadiums){
      applyStadiumConfig(st); refitField();
      for(const [lane, depthR, kindR] of o.fly){
        snapFieldersHome(); await new Promise(r=>setTimeout(r, 30));
        queue([lane, depthR, kindR]);
        /* 담당 야수 — 제품과 같은 공식(낙구점에 가장 가까운 외야수) */
        const _A=FHOME.lf,_B=FHOME.cf,_C=FHOME.rf; const [_p,_q,_u]=lane<0.5?[_A,_B,lane*2]:[_B,_C,(lane-0.5)*2];
        const _px=_p.x+(_q.x-_p.x)*_u, _py=_p.y+(_q.y-_p.y)*_u, _d=0.80+depthR*0.40;
        const _lp=clampToField(PLATE.x+(_px-PLATE.x)*_d, PLATE.y+(_py-PLATE.y)*_d, ACTOR_CLAMP_MARGIN, ACTOR_DEG_INSET);
        const tx=clampToIdleView(_lp.x), ty=_lp.y;
        const fid=['lf','cf','rf'].reduce((a,b)=>fieldMetres(FHOME[a].x-tx,FHOME[a].y-ty)<=fieldMetres(FHOME[b].x-tx,FHOME[b].y-ty)?a:b);
        cur = {mode:'fly', st, lane, depthR, kindR, fid, gap:null, lunged:null, lungeEnd:null, land:null};
        try{ await animateFlyOut({bases:[null,null,null], finalBases:[null,null,null]}); }catch(e){ cur.err = String(e); }
        Math.random = realRandom;
        await new Promise(r=>setTimeout(r, 120));
        const _c = cur; cur = null; await awaitBallHome(); cur = _c;   /* 공 돌려보내기(기다리지 않는 꼬리)가 다음 판과 섞이지 않게 — 그 동안은 기록하지 않는다 */
        if(cur.lungeEnd && cur.land) cur.lungeEndGap = metresBetween(cur.lungeEnd.x, cur.lungeEnd.y, cur.land.x, cur.land.y);
        delete cur.lungeEnd; delete cur.land;
        out.fly.push(cur); cur = null;
      }
    }
    applyStadiumConfig('pro'); refitField();
    /* 땅볼 투수 슬라이딩: [0.05 → 투수, txR, tyR, 0.10 → 슬라이딩] · 번트: [txR, tyR, 0.10 → 몸 던지기] — 처리 야수는 제품이 고른다(가장 가까운 사람) */
    const G1 = [[0.05,0.5,0.5,0.10],[0.05,0.1,0.9,0.10],[0.05,0.9,0.2,0.10],[0.05,0.3,0.6,0.10]];
    const B1 = [[0.5,1.0,0.10],[0.2,1.0,0.10],[0.8,1.0,0.10],[0.5,0.85,0.10],[0.35,0.95,0.10],[0.65,0.95,0.10]];
    for(const [isBunt, list] of [[false, G1], [true, B1]]){
      for(const q of list){
        snapFieldersHome(); await new Promise(r=>setTimeout(r, 30));
        /* 처리 야수를 미리 안다 — 땅볼은 투수, 번트는 제품과 같은 '가장 가까운' 공식 */
        let fid = 'pitcher';
        if(isBunt){ const tx = PLATE.x + (q[0]*30-15), ty = PLATE.y - 12 - q[1]*16;
          fid = ['catcher','pitcher','3b','1b'].reduce((a,b)=> Math.hypot(FHOME[a].x-tx, FHOME[a].y-ty) <= Math.hypot(FHOME[b].x-tx, FHOME[b].y-ty) ? a : b); }
        queue(q);
        cur = {mode:'ground', bunt:isBunt, q, fid, gap:null, lunged:null, lungeEnd:null, land:null};
        try{ await animateGroundOut({outType: isBunt ? '번트' : '땅볼', bases:[null,null,null], finalBases:[null,null,null]}); }catch(e){ cur.err = String(e); }
        Math.random = realRandom;
        await new Promise(r=>setTimeout(r, 120));
        const _c = cur; cur = null; await awaitBallHome(); cur = _c;
        if(cur.lungeEnd && cur.land) cur.lungeEndGap = metresBetween(cur.lungeEnd.x, cur.lungeEnd.y, cur.land.x, cur.land.y);
        delete cur.lungeEnd; delete cur.land;
        out.ground.push(cur); cur = null;
      }
    }
  } finally {
    Math.random = realRandom; window.playAct = PA; window.holdBall = HB; window.throwFrom = TF; window.hitArc = HA;
    applyStadiumConfig(save); refitField(); snapFieldersHome();
  }
  return out; }"""

def main():
    fails, notes = [], []
    def ck(label, ok, detail=""):
        print(("  PASS " if ok else "  FAIL ") + label + ("" if ok else f" — {detail}"))
        (notes if ok else fails).append(label)
    srv = serve(SRV_DIR, PORT)
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=find_chrome(), args=["--no-sandbox", "--disable-gpu"])
            ctx = br.new_context(viewport={"width": 360, "height": 800}, device_scale_factor=3); pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/{PAGE}", wait_until="load"); pg.wait_for_timeout(3500)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){} try{G._openingStarted=true;}catch(e){} }")
            if not enter_game(pg):
                print("  FAIL 경기 진입 실패"); return 1
            pg.evaluate("()=>{ G.autoTactic = false; }")      # 다음 타석의 전술창에서 경기 루프가 멈춘다
            if not wait_panel(pg, 40000):
                print("  FAIL 전술창이 뜨지 않았다 — 경기 루프를 멈추지 못했다(강제 연출이 진행 중인 타석과 섞인다)"); return 1
            pg.wait_for_timeout(1500)                          # 야수 복귀 등 남은 트윈이 끝나게
            if NEG.is_("1"): NEG.expects("C1 뜬공 다이빙", "C3 런지는 공 위에서 끝난다"); pg.evaluate(NEG1_JS)
            if NEG.is_("2"): NEG.expects("C2 다이빙이 실제로 나온다"); pg.evaluate(NEG2_JS)
            res = pg.evaluate(RUN, {"stadiums": ["empty", "pro", "dome", "town"], "fly": CASES_FLY})
            fly, gr = res["fly"], res["ground"]
            dive_pick = [r for r in fly if r["kindR"] < 0.45]
            dived = [r for r in dive_pick if r["lunged"]]
            gaps = [r["gap"] for r in fly if r["gap"] is not None]
            bad1 = [r for r in fly if r["gap"] is None or r["gap"] > 1.5]
            print(f"뜬공 {len(fly)}판 — 다이빙·슬라이딩을 뽑은 판 {len(dive_pick)} · 실제로 몸을 던진 판 {len(dived)} · 포구 간격 최대 {(max(gaps) if gaps else float('nan')):.2f} m")
            ck("C1 뜬공 다이빙·슬라이딩 포구 간격 — 포구 순간 공과 야수 ≤ 1.5 m(48판 전부)", not bad1 and len(gaps) == len(fly),
               json.dumps([{k: r[k] for k in ('st', 'lane', 'depthR', 'kindR', 'fid', 'gap', 'lunged')} for r in bad1[:5]], ensure_ascii=False))
            ck("C2 다이빙이 실제로 나온다 — 다이빙·슬라이딩을 뽑은 판의 절반 이상이 몸을 던졌다", len(dive_pick) >= 20 and len(dived) * 2 >= len(dive_pick),
               f"{len(dived)}/{len(dive_pick)}")
            le = [r["lungeEndGap"] for r in fly if r.get("lungeEndGap") is not None]
            ck("C3 런지는 공 위에서 끝난다 — 미끄러짐이 끝난 순간 야수와 낙구점 ≤ 1.5 m", bool(le) and max(le) <= 1.5,
               f"표본 {len(le)} · 최대 {max(le) if le else None}")
            gl = [r for r in gr if r["lunged"]]
            badg = [r for r in gl if r["gap"] is None or r["gap"] > 1.5]
            print(f"땅볼·번트 {len(gr)}판 — 슬라이딩 {len(gl)} · 송구 시작 간격 {[round(r['gap'], 2) if r['gap'] is not None else None for r in gl]}")
            ck("C4 땅볼 · 번트 슬라이딩 — 송구를 시작하는 순간 공과 야수 ≤ 1.5 m · 슬라이딩 표본 ≥ 4", len(gl) >= 4 and not badg,
               json.dumps([{k: r[k] for k in ('bunt', 'q', 'fid', 'gap', 'lunged')} for r in (badg or gr)[:5]], ensure_ascii=False))
            errs2 = [r.get("err") for r in fly + gr if r.get("err")]
            ck("C5 자바스크립트 오류 0", not errs and not errs2, str((errs + errs2)[:2]))
            ctx.close(); br.close()
    finally:
        srv.shutdown()
    print(f"\n═══ {'전부 통과' if not fails else '실패 ' + str(len(fails))} ({len(notes) + len(fails)}항목) ═══")
    if NEG.on:
        raise SystemExit(NEG.verdict([x.split(" — ")[0] for x in fails]))
    return 1 if fails else 0

if __name__ == "__main__":
    raise SystemExit(main())
