# -*- coding: utf-8 -*-
"""verify_v227.py — v227 [사용자 지시 18차] 경기 화면 두 가지 (390×844 · DPR 3 = 아이폰 크기)

  ① "마이너한 실수 폰트 크기도 그냥 키우는 게 낫겠다. 아예 안 보임."
     실책 문구(errorFloat)를 등급별로 하나씩 띄우고 **실제로 그려진 글꼴 크기**(fillText 를 가로채 ctx.font 를 읽는다)를 일반 알림과 견준다:
     C(실책성 플레이) ≥ 일반 알림 · A > B > C · C 가 화면 7 CSS px 이상(예전 4.4px).
  ② "타자를 2px만 바깥으로 이동"
     타석에 선 타자(SC.batter)의 x 가 예전 자리(홈플레이트에서 3루 쪽 BOX_X_M) 보다 바깥(−x)이고, 그 차이가 기본 타석 시점의 화면에서
     1.6 ~ 2.6 CSS px(지시 2px). 화면 환산은 TX(장치 px) ÷ (캔버스 폭 / CSS 폭).

  ③ "게임 진행 시 안쪽이 아닌 바깥쪽으로 송구하는 오류" — ⓐ '높은 송구' 목표(실제 함수 · 7개 구장 × 300 무작위 자리) ⓑ 송구 실책의 야수 후보 ·
     약송구 자리 ⓒ 병살의 1루 송구 목표 = 1루수가 달려가는 자리(실린 코드). 자세한 조건은 THROWS 위 주석.
     ⓔ (v237 · play_feel F21) 채우기 박자는 주자가 아직 밟을 베이스 둘레에 공을 들이지 않는다 — '높은 송구'가 3루 커버에게 가서
        공이 타자주자보다 먼저 3루 옆에 놓이던 것(강제 3루타 58판 중 8판)의 결정적 검사.

  음성 대조: V227_NEGCTRL=small → ① · box → ② · overold → ③ⓐ · pool1b → ③ⓑ · dpoff → ③ⓒ · keepoff → ③ⓔ 가 FAIL. 42 = 발화 · 43 = 침묵.
"""
from __future__ import annotations
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _game_harness import serve, enter_game                       # noqa: E402
#  v235: 경기 캔버스는 id 로 고른다(#field-canvas) — 대전 준비 화면(문서상 경기 화면보다 앞)에 연출 캔버스 둘(.fo3-fxb · .fo3-fxf)이 생겨
#  '문서의 첫 canvas' 가 숨은 그 캔버스를 잡아 배율 0 을 읽었다(① 실책 문구 크기 · ② 타자 2px 바깥이 측정 0 으로 실패).
from _chrome import find_chrome                                    # noqa: E402
from _negctrl import Control                                       # noqa: E402
from playwright.sync_api import sync_playwright                    # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8984
NEG = Control("V227", {"small": "실책 C 등급 글자를 예전 0.62 배로 — ① 이 깨져야 한다",
                       "box": "타석 자리를 예전 식(홈에서 BOX_X_M 만)으로 — ② 가 깨져야 한다",
                       "overold": "'높은 송구'를 예전 식(가장 가까운 동료 · 방향 제한 없음)으로 — ③ⓐ 가 깨져야 한다",
                       "pool1b": "송구 실책 후보에 1루수를 되살린다 — ③ⓑ 가 깨져야 한다",
                       "cutold": "귀구 중계맨을 예전 식(중간점에서 가장 가까운 야수)으로 — ③ⓓ 가 깨져야 한다",
                       "dpoff": "병살 때 1루수가 베이스 바깥(x+6)에 선다(예전) — ③ⓒ 가 깨져야 한다",
                       "keepoff": "'높은 송구'가 채우기 금지 구역을 무시한다(v235 그대로 — 3루 커버가 받고 공이 3루 옆에 떨어진다) — ③ⓔ 가 깨져야 한다"})
FONTS = r"""async ()=>{
  const seen = {}; const P = CanvasRenderingContext2D.prototype, F = P.fillText;
  P.fillText = function(t, x, y){ if(['볼넷테스트','바운드 처리 미스','송구 실책','실점 실책'].includes(t)) seen[t] = this.font; return F.apply(this, arguments); };
  floatText(PLATE.x, PLATE.y-200, '볼넷테스트', '#fff');
  errorFloat(PLATE.x, PLATE.y-140, '바운드 처리 미스', 'C');
  errorFloat(PLATE.x, PLATE.y-80, '송구 실책', 'B');
  errorFloat(PLATE.x, PLATE.y-20, '실점 실책', 'A');
  await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>setTimeout(r, 60))));
  P.fillText = F;
  const c = document.getElementById('field-canvas'); const k = c.width / c.getBoundingClientRect().width;
  const px = s => { const m = /([\d.]+)px/.exec(s || ''); return m ? +(parseFloat(m[1]) / k).toFixed(2) : null; };
  return { normal: px(seen['볼넷테스트']), C: px(seen['바운드 처리 미스']), B: px(seen['송구 실책']), A: px(seen['실점 실책']), raw: seen };
}"""
#  ③ 송구는 안쪽으로(18차 "게임 진행 시 안쪽이 아닌 바깥쪽으로 송구하는 오류" · v215 ⑥ "반드시 송구는 바깥쪽에서 안쪽으로")
#    ⓐ '높은 송구'(overThrowTarget — 실제 함수)를 7개 구장 × 300개 무작위 던지는 자리(페어 지역 · 홈에서 15~90 m)로 부른다:
#       받는 동료는 던지는 사람보다 홈에 3 m 이상 가깝고, 넘어간 공은 페어 지역(두 파울선 사이 — 베이스 좌표에서 직접 계산) 안이며
#       던지는 사람보다 0.5 m 이상 홈에 가깝고, 동료에게서 2 m 이상 넘어간다. 건너뛰기(null)는 40% 이하.
#    ⓑ 송구 실책(과송구 · 약송구)을 저지를 수 있는 야수(errorFielderPool)에 1루수가 없고, 그 후보 전부의 약송구 자리가 7개 구장 모두에서
#       던지는 사람과 1루 사이(뒤로 던지지 않는다).
#    ⓒ 병살에서 1루로 가는 송구의 목표 = 1루수가 달려가는 자리(공이 닿은 뒤 바깥으로 끌려가지 않는다) — 실린 코드로 본다(아래 주석).
#    ⓔ v237 [play_feel F21] 채우기 박자의 금지 구역 — 3루타에서 '높은 송구'가 3루 커버(3루수)에게 가면 페어 지역으로 접힌 공이
#       3루 0.8~1.9 m 에 떨어져 타자주자보다 먼저 3루에 놓였다(강제 3루타 58판 중 8판 · v235 게이트 자연 1건, 849 ms).
#       ① fillKeepFor(실제 함수)가 진루 규칙(타자 1..adv · 주자 i+1..i+adv, 4 이상이면 홈)대로 베이스를 고른다(여섯 상황 표).
#       ② overThrowTarget(f, keep)(실제 함수)를 ⓐ 와 같은 7개 구장 × 300 무작위 자리로 부른다 — keep = 3루타 · 1루 주자(1·2·3·홈) · 커버 3루수:
#          받는 동료는 3루수가 아니고 · 넘어간 공은 네 베이스 모두에서 FILL_KEEP_OUT_M 이상 · ⓐ 의 조건도 그대로 · 쓰인 표본 ≥ 10%(검사가 비지 않게).
#       ③ FILL_KEEP_OUT_M ≥ 6.2 m(F20·F21 의 '베이스 위' 4.0 m + 더듬음이 공을 옆으로 띄우는 2.2 m — 그래서 더듬음은 따로 막지 않는다).
#       ④ (실린 코드) 놓침·바운드 처리 미스가 목적지를 금지 구역으로 거르고 · '높은 송구'가 keep 을 넘기고 · 장타·1루타 분기가 채우기 직전에
#          keep 을 정하고 · fillUntilRunners 가 끝에서 지운다. 박자의 몸통(공 이동 · 연출)은 확률적이라 결정적으로 돌릴 수 없어 코드로 본다.
THROWS = r"""()=>{
  const out = {per:{}, bad:[], n:0, nul:0, pools:{}, weakBad:[], cut:{}, cutBad:[], keep:{}, keepBad:[], keepTable:[], keepM:null, keepSrc:{}};
  const save = G.player.stadium, keep = {};
  for(const id of FIELDER_IDS){ const a=SC.fielders[id]; if(a) keep[id]={x:a.x,y:a.y}; }
  const m=(ax,ay,bx,by)=>metresBetween(ax,ay,bx,by);
  for(const k of ['muff','overthrow','weak']) out.pools[k]=errorFielderPool(k,false).slice();
  for(const st of STADIUM_ORDER){
    applyStadiumConfig(st); refitField();
    for(const id of FIELDER_IDS){ const a=SC.fielders[id], h=FHOME[id]; if(a&&h){ a.x=h.x; a.y=h.y; } }
    const d1=Math.atan2(BASEPT[1].y-PLATE.y, BASEPT[1].x-PLATE.x), d3=Math.atan2(BASEPT[3].y-PLATE.y, BASEPT[3].x-PLATE.x);
    const lo=Math.min(d1,d3), hi=Math.max(d1,d3);
    let n=0, nul=0, bad=0;
    for(let i=0;i<300;i++){
      const ang=lo+0.02+Math.random()*(hi-lo-0.04), R=15+Math.random()*75, ux=Math.cos(ang), uy=Math.sin(ang);
      const r=R/m(PLATE.x,PLATE.y,PLATE.x+ux,PLATE.y+uy), f={x:PLATE.x+ux*r, y:PLATE.y+uy*r, id:'__t'};
      const t=overThrowTarget(f); n++;
      if(!t){ nul++; continue; }
      const rf=m(PLATE.x,PLATE.y,f.x,f.y), rm=m(PLATE.x,PLATE.y,t.mate.x,t.mate.y), ro=m(PLATE.x,PLATE.y,t.over.x,t.over.y);
      const ao=Math.atan2(t.over.y-PLATE.y, t.over.x-PLATE.x), past=m(t.mate.x,t.mate.y,t.over.x,t.over.y);
      if(!(rm <= rf-3+1e-6 && ro <= rf-0.5 && ao >= lo-1e-6 && ao <= hi+1e-6 && past >= 2-1e-6)){
        bad++; if(out.bad.length<6) out.bad.push({st, rf:+rf.toFixed(1), rm:+rm.toFixed(1), ro:+ro.toFixed(1), ao:+(ao*180/Math.PI).toFixed(1), lo:+(lo*180/Math.PI).toFixed(1), hi:+(hi*180/Math.PI).toFixed(1), past:+past.toFixed(1)}); }
    }
    out.per[st]={n,nul,bad}; out.n+=n; out.nul+=nul;
    //  ⓔ② 채우기 금지 구역을 준 '높은 송구'(3루타 · 1루 주자 → 1·2·3·홈 · 커버 3루수)
    const KP = fillKeepFor({bases:[{name:'r1'},null,null]}, '3루타', {actor:SC.fielders['3b']});
    let kn=0, kuse=0, kbad=0;
    for(let i=0;i<300;i++){
      const ang=lo+0.02+Math.random()*(hi-lo-0.04), R=15+Math.random()*75, ux=Math.cos(ang), uy=Math.sin(ang);
      const r=R/m(PLATE.x,PLATE.y,PLATE.x+ux,PLATE.y+uy), f={x:PLATE.x+ux*r, y:PLATE.y+uy*r, id:'__t'};
      const t=overThrowTarget(f, KP); kn++;
      if(!t) continue; kuse++;
      let near=1e9; for(const p of KP.pts) near=Math.min(near, m(t.over.x,t.over.y,p.x,p.y));
      const rf=m(PLATE.x,PLATE.y,f.x,f.y), rm=m(PLATE.x,PLATE.y,t.mate.x,t.mate.y), ro=m(PLATE.x,PLATE.y,t.over.x,t.over.y);
      const ao=Math.atan2(t.over.y-PLATE.y, t.over.x-PLATE.x), past=m(t.mate.x,t.mate.y,t.over.x,t.over.y);
      if(t.mate===SC.fielders['3b'] || !(near >= FILL_KEEP_OUT_M-1e-6)
         || !(rm <= rf-3+1e-6 && ro <= rf-0.5 && ao >= lo-1e-6 && ao <= hi+1e-6 && past >= 2-1e-6)){
        kbad++; if(out.keepBad.length<6) out.keepBad.push({st, mate:t.mateId, near:+near.toFixed(1), rf:+rf.toFixed(1), ro:+ro.toFixed(1)}); }
    }
    out.keep[st]={n:kn, used:kuse, bad:kbad, pts:KP.pts.length};
    //  ⓓ 귀구 중계맨(relayCutId — 실제 함수): 무작위 자리(홈에서 15~90 m)에서 투수에게 돌려보낼 때 고른 중계맨은 던지는 사람보다 깊지 않다(0.5 m 여유)
    const P=SC.fielders.pitcher; let cn=0, cb=0, cuse=0;
    for(let i=0;i<300;i++){
      const ang=lo+0.02+Math.random()*(hi-lo-0.04), R=15+Math.random()*75, ux=Math.cos(ang), uy=Math.sin(ang);
      const r=R/m(PLATE.x,PLATE.y,PLATE.x+ux,PLATE.y+uy), f={x:PLATE.x+ux*r, y:PLATE.y+uy*r};
      const id=relayCutId(f, P, '__t'); cn++;
      if(!id) continue; cuse++;
      const c=SC.fielders[id]; if(m(PLATE.x,PLATE.y,c.x,c.y) > m(PLATE.x,PLATE.y,f.x,f.y) + 0.5 + 1e-6){ cb++; if(out.cutBad.length<4) out.cutBad.push({st, id, rf:+m(PLATE.x,PLATE.y,f.x,f.y).toFixed(1), rc:+m(PLATE.x,PLATE.y,c.x,c.y).toFixed(1)}); }
    }
    out.cut[st]={n:cn, used:cuse, bad:cb};
    for(const id of errorFielderPool('weak',false)){ const h=FHOME[id]; const f={x:h.x, y:h.y+4};
      for(const D of [5,6.5,8]){ const p=beyondM(f.x,f.y,BASEPT[1].x,BASEPT[1].y,-D); const vx=BASEPT[1].x-f.x, vy=BASEPT[1].y-f.y, wx=p.x-f.x, wy=p.y-f.y;
        if(!(vx*wx+vy*wy > 0 && Math.hypot(wx,wy) < Math.hypot(vx,vy))) out.weakBad.push([st,id,D]); } }
  }
  applyStadiumConfig(save); refitField();
  for(const id in keep){ const a=SC.fielders[id]; if(a){ a.x=keep[id].x; a.y=keep[id].y; } }
  //  ⓔ① 진루 규칙 표 — 고른 자리를 베이스 이름으로 되돌려 견준다
  const nameOf=(p)=>{ for(const k of [1,2,3]) if(p.x===BASEPT[k].x && p.y===BASEPT[k].y) return String(k); return (p.x===BASEPT.home.x && p.y===BASEPT.home.y) ? 'H' : '?'; };
  const R1={name:'r'};
  const CASES=[['3루타',[null,null,null],'123'], ['3루타',[R1,null,null],'123H'], ['2루타',[null,R1,null],'123H'],
               ['2루타',[null,null,null],'12'], ['1루타',[R1,null,null],'12'], ['1루타',[null,null,R1],'1H']];
  for(const [ty, b, want] of CASES){
    const k=fillKeepFor({bases:b}, ty, {actor:SC.fielders['3b']});
    const got=k.pts.map(nameOf).sort().join('');
    out.keepTable.push({ty, b:b.map(x=>x?1:0).join(''), want, got, notOk:(k.not.length===1 && k.not[0]===SC.fielders['3b'])});
  }
  out.keepNull = fillKeepFor({bases:[]}, '3루타', null).not.length === 0;
  out.keepM = (typeof FILL_KEEP_OUT_M==='number') ? FILL_KEEP_OUT_M : null;
  //  ⓔ④ 실린 코드
  const _hit=String(animateHit), _at=(a,b)=>{ const i=_hit.indexOf(a), j=_hit.indexOf(b); return i>0 && j>i; };
  out.keepSrc = { fumble: String(fumbleBeat).includes('if(inFillKeepOut(away.x, away.y, _fillKeep)) return false;'),
                  hop: String(shortHopBeat).includes('if(inFillKeepOut(away.x, away.y, _fillKeep)) return false;'),
                  over: String(overThrowBeat).includes('overThrowTarget(f, _fillKeep)') && String(overThrowBeat).includes('if(!_t) return false;'),
                  xbh: _at('_fillKeep = fillKeepFor(event, type, cvX);', 'await fillUntilRunners(runJob, cutoff);'),
                  single: _at('_fillKeep = fillKeepFor(event, type, null);', 'await fillUntilRunners(runJob, _F);'),
                  clear: String(fillUntilRunners).includes('_fillKeep = null;') && String(fillUntilRunners).includes('if(nx !== false) break;') };
  return out; }"""
BOX = r"""()=>{ const c=document.getElementById('field-canvas'); const k=c.width/c.getBoundingClientRect().width;
  const old = PLATE.x - BOX_X_M*FIELD_UX; const per = (TX(PLATE.x+10)-TX(PLATE.x))/10/k;
  return { batterX:SC.batter.x, boxX:boxXY().x, old, cssPerUnit:+per.toFixed(3), shiftCss:+((old - SC.batter.x)*per).toFixed(2), atBat:!!SC.batter.vis }; }"""

def main() -> int:
    fails, notes = [], []
    def ck(name, ok, detail=""):
        (notes if ok else fails).append(name + ("" if ok else f" — {detail}"))
        print(("  ✅ " if ok else "  ❌ ") + name + ("" if ok else f" — {detail}"))
    srv = serve(str(ROOT), PORT)
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=find_chrome(), args=["--no-sandbox", "--disable-gpu"])
            ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3); pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(2400)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){} try{G._openingStarted=true;}catch(e){} }")
            if not enter_game(pg):
                ck("경기 화면 진입", False, "faceoff → game 실패"); return 1
            if NEG.is_("small"): NEG.expects("① 실책 문구 크기"); pg.evaluate("()=>{ FLOAT_SCALE.C = 0.62; }")
            if NEG.is_("box"):   NEG.expects("② 타자 2px 바깥"); pg.evaluate("()=>{ window.boxXY = ()=>({x: PLATE.x - BOX_X_M*FIELD_UX, y: PLATE.y + BOX_Y_M*FIELD_UY}); }")
            #  타석에 선 상태: 첫 타자가 서고 기본 시점일 때(진입 뒤 몇 초) — 대조 'box' 는 다음 타자가 설 때 반영되므로 타자를 다시 세운다
            pg.wait_for_timeout(3500)
            pg.evaluate("()=>{ const b=boxXY(); stopTweens(SC.batter); SC.batter.x=b.x; SC.batter.y=b.y; }")
            pg.wait_for_timeout(150)
            f = pg.evaluate(FONTS)
            ok1 = all(f.get(k) for k in ("normal", "A", "B", "C")) and f["C"] >= f["normal"] - 0.01 and f["A"] > f["B"] > f["C"] and f["C"] >= 7.0
            ck("① 실책 문구 크기(18차) — C(실책성 플레이) ≥ 일반 알림 · A > B > C · C ≥ 7 CSS px(390 폰, 예전 4.4px)", ok1, f"{f}")
            b = pg.evaluate(BOX)
            ok2 = b["atBat"] and abs(b["batterX"] - b["boxX"]) < 0.01 and b["batterX"] < b["old"] and 1.6 <= b["shiftCss"] <= 2.6
            ck("② 타자 2px 바깥(18차) — 타석의 타자가 예전 자리보다 3루 쪽(바깥)으로 화면 1.6~2.6 CSS px", ok2, f"{b}")
            #  ③ 송구는 안쪽으로
            if NEG.is_("overold"):
                NEG.expects("③ⓐ 높은 송구는 안쪽으로")
                pg.evaluate("""()=>{ window.overThrowTarget = function(f){ const id=nearestFielder(f.x, f.y, f.id||f._id); const mate=SC.fielders[id]; if(!mate||mate===f) return null;
                    const _o=beyondM(f.x, f.y, mate.x, mate.y, 4+Math.random()*4); return {mateId:id, mate, over:clampToField(_o.x, _o.y, 24)}; }; }""")
            if NEG.is_("cutold"):
                NEG.expects("③ⓓ 귀구 중계맨은 안쪽")
                pg.evaluate("()=>{ window.relayCutId = (from, tgt, fromId)=> nearestFielder((from.x+tgt.x)/2, (from.y+tgt.y)/2, fromId); }")
            if NEG.is_("pool1b"):
                NEG.expects("③ⓑ 송구 실책의 야수")
                pg.evaluate("()=>{ window.errorFielderPool = (k, fly)=> fly ? ['lf','cf','rf'] : ['ss','2b','3b','1b']; }")
            if NEG.is_("keepoff"):
                NEG.expects("③ⓔ 채우기 금지 구역")
                #  v235 의 '높은 송구' 그대로 — keep 을 받지 않는다(3루 커버를 받는 동료로 고를 수 있고, 공이 베이스 옆에 떨어져도 건너뛰지 않는다).
                pg.evaluate("()=>{ const o=overThrowTarget; window.overThrowTarget=function(f){ return o.call(this, f); }; }")
            th = pg.evaluate(THROWS)
            okA = th["n"] >= 2000 and th["nul"] <= 0.4 * th["n"] and all(v["bad"] == 0 for v in th["per"].values())
            ck("③ⓐ 높은 송구는 안쪽으로 — 7개 구장 × 300 무작위 자리: 받는 동료는 던지는 사람보다 홈에 3 m 이상 가깝고 · 넘어간 공은 페어 지역 · 던진 사람보다 홈에 가깝고 · 동료를 2 m 이상 넘는다 · 건너뛰기 ≤ 40%",
               okA, f"{th['per']} 예 {th['bad'][:3]} · 건너뛰기 {th['nul']}/{th['n']}")
            okB = "1b" not in th["pools"]["overthrow"] and "1b" not in th["pools"]["weak"] and "1b" in th["pools"]["muff"] and not th["weakBad"]
            ck("③ⓑ 송구 실책의 야수 — 과송구·약송구 후보에 1루수 없음(포구 실책은 넷) · 후보 전부의 약송구 자리가 7개 구장에서 던지는 사람과 1루 사이",
               okB, f"{th['pools']} · 뒤로 던짐 {th['weakBad'][:4]}")
            okD = all(v["bad"] == 0 for v in th["cut"].values()) and sum(v["used"] for v in th["cut"].values()) >= 300
            ck("③ⓓ 귀구 중계맨은 안쪽 — 7개 구장 × 300 무작위 자리에서 투수에게 돌려보낼 때 고른 중계맨이 던지는 사람보다 깊지 않다(0.5 m 여유)",
               okD, f"{th['cut']} 예 {th['cutBad'][:3]}")
            kp = th["keep"]; kn = sum(v["n"] for v in kp.values()); ku = sum(v["used"] for v in kp.values())
            okT = all(r["want"] == r["got"] and r["notOk"] for r in th["keepTable"]) and th.get("keepNull")
            okE = (okT and kn >= 2000 and ku >= 0.10 * kn and all(v["bad"] == 0 and v["pts"] == 4 for v in kp.values())
                   and th["keepM"] is not None and th["keepM"] >= 6.2 and all(th["keepSrc"].values()))
            ck("③ⓔ 채우기 금지 구역(v237 · F21) — 진루 규칙 표 6건 · 7개 구장 × 300 무작위 자리의 '높은 송구'가 3루 커버를 고르지 않고 "
               "넘어간 공이 1·2·3·홈 모두에서 FILL_KEEP_OUT_M 이상(ⓐ 조건 유지 · 쓰인 표본 ≥ 10%) · 반경 ≥ 6.2 m · 놓침/바운드/높은 송구/호출부/정리가 실린 코드에 있다",
               okE, f"표 {th['keepTable']} · {kp} 예 {th['keepBad'][:3]} · 반경 {th['keepM']} · 코드 {th['keepSrc']} · 쓰임 {ku}/{kn}")
            if NEG.is_("dpoff"):
                NEG.expects("③ⓒ 병살의 1루 송구")
                pg.evaluate("()=>{ const src = animateDoublePlay.toString().replace('runActor(first, _dpX, _dpY', 'runActor(first, BASEPT[1].x+6, BASEPT[1].y'); window.animateDoublePlay = { toString: ()=>src }; }")
            #  ⓒ 실제 병살 재생은 확률적이라(MASTER 강제도 라이브 타석의 무장 소비와 주자 상태가 어긋난다 — 150초에 0번) 게이트에서 표본을 보장할 수 없다.
            #    그래서 **지금 페이지에 실린** animateDoublePlay 의 코드에서 1루 송구의 목표와 1루수의 목적지가 같은 변수인지 본다(약한 형태 — 보고에 적었다).
            dsrc = pg.evaluate("()=>String(animateDoublePlay)")
            okC = ("runActor(first, _dpX, _dpY" in dsrc and "throwFrom(cover, _dpX, _dpY" in dsrc and "BASEPT[1].x+6" not in dsrc
                   and "_dpX = _b1.x + _ix/_il*8" in dsrc)
            ck("③ⓒ 병살의 1루 송구 — (실린 코드) 1루수가 달려가는 자리 = 1루로 던지는 목표(베이스 안쪽 8 유닛) · 예전의 바깥 자리(x+6) 없음", okC,
               f"runActor={'runActor(first, _dpX, _dpY' in dsrc} throw={'throwFrom(cover, _dpX, _dpY' in dsrc} old={'BASEPT[1].x+6' in dsrc}")
            ck("JS 오류 0", not errs, str(errs[:2]))
            ctx.close(); br.close()
    finally:
        srv.shutdown()
    print(f"\n═══ {'전부 통과' if not fails else '실패 ' + str(len(fails))} ({len(notes) + len(fails)}항목) ═══")
    if NEG.on:
        raise SystemExit(NEG.verdict([x.split(" — ")[0] for x in fails]))
    return 1 if fails else 0

if __name__ == "__main__":
    raise SystemExit(main())
