#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
visual_qa.py — 인게임 연출 완성도 검증 하니스 (v165)

  · MASTER 강제 + 타석 경계(masterTake('tactic')) 주입 게이트로 '모든 타석 상황'을
    실제 속도(1배속)로 결정론적으로 재현한다.
  · rAF 프레임마다 액터(타자/주자/임시주자/야수/공) 좌표·가시성·모션 기록.
  · 이펙트/효과음/플로팅텍스트/스코어 훅 타임스탬프 기록.
  · 분석기 탐지 항목:
      teleport / ghost_respawn / frozen / vanish_at / endpoint_* /
      ball_path / batter_path / fx_missing
  · (v235) 경기 고리 겹침 — playHalfLive 동시 실행 최대 ≤ 1(클리닝 타임 광고 중 재시작한 옛 경기가 6회를 이어 가면 2) · 대조 VQA_NEGCTRL=2
사용:  python3 verify/visual_qa.py [--out verify/vqa_report.json] [--seed 42]
       [--cases 이름,이름]  [--budget 1500]
"""
import asyncio, json, math, os, sys, time, argparse
# v215: Windows 콘솔은 cp949 라 '❌'·'—' 출력에서 UnicodeEncodeError 로 죽는다.
#   검증이 끝까지 돌고도 마지막 print 에서 죽어 게이트가 끊겼다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 파일에는 없었다).
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
from playwright.async_api import async_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from local_server import serve_directory
from _negctrl import Control

# ══ 음성 대조 (QA 규칙 11) ═══════════════════════════════════════════════
#  이 하니스가 잡으려는 것은 '케이스별로 연출이 빠지거나 어긋나는 것' 이다.
#  런타임 변조로 그대로 재현된다 — floatText 는 함수 선언이라 window 프로퍼티이고,
#  이 하니스의 HOOK 자신이 그 성질을 이용해 신호를 가로챈다. HOOK **뒤에** 덮어쓰면
#  제품의 호출이 기록에 닿지 않으므로, '그 연출이 아예 없었다' 와 같은 상태가 된다.
#  (렌더 루프가 되돌리는 값이 아니다 — 판정 텍스트는 호출 시점에 한 번 만들어진다.)
NEG = Control("VQA", {
    "1": "아웃 판정 텍스트('아웃')를 화면에 띄우지 않는다 — 아웃 콜이 빠진 상태 그대로",
    "2": "playGame 의 세대 확인(_stale)을 지운다 — 클리닝 타임 광고를 기다리던 옛 경기 고리가 재시작 뒤에도 6회를 이어 가는 v234 이전 상태 그대로",
})
#  v235 — 경기 고리 겹침(loops): 클리닝 타임 광고(4초) 중에는 s-game 이 .on 이 아니어서 이 하니스가 재시작(RESTART)한다. 옛 경기 고리가 취소되지 않으면
#  광고가 풀린 뒤 6회를 이어 가며 새 경기 연출에 끼어든다(시드 42 [17] — 타자 순간이동 · 1루 주자 사라짐). playHalfLive 를 감싸 동시에 도는 반이닝 고리 수를 세고, 2 이상이면 실패.
#  대조 2: playGame 소스에서 세대 확인 호출(_stale())을 false 로 바꿔 전역에서 다시 정의한다(startGamePlay 는 전역 이름으로 부른다).
NEG2_JS = r"""()=>{ const src = playGame.toString(); const s2 = src.replace(/_stale\(\)/g, 'false'); if(s2 === src) return false; window.playGame = (0, eval)('(' + s2 + ')'); return true; }"""
LOOPS_JS = r"""()=>{ const L = window.__loops = { cur: 0, max: 0, at: null }; const ph = window.playHalfLive;
  window.playHalfLive = async function(){ L.cur++; if(L.cur > L.max){ L.max = L.cur; if(L.cur > 1) L.at = Math.round(performance.now()); }
    try{ return await ph.apply(this, arguments); } finally { L.cur--; } }; return true; }"""
NEG_JS = """()=>{const of=window.floatText;
  window.floatText=function(x,y,t,c){
    if(String(t).indexOf('아웃')>=0) return;      /* 아웃 콜만 지운다 */
    return of.apply(this,arguments); };}"""

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = os.environ.get("CHROME_BIN") or (__import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")

SEED_JS = """(seed)=>{let a=seed>>>0;Math.random=function(){a|=0;a=(a+0x6D2B79F5)|0;
let t=Math.imul(a^(a>>>15),1|a);t=(t+Math.imul(t^(t>>>7),61|t))^t;
return((t^(t>>>14))>>>0)/4294967296;};return true;}"""

HOOK = r"""()=>{
  if(window.__vqa) return 'already';
  const V = window.__vqa = { frames:[], sig:[], seg:[], open:null, applied:null, nextCase:null };
  const rd=(v)=>Math.round(v*10)/10;
  const snapAct=(a)=>[rd(a.x),rd(a.y),a.vis?1:0,a.run?1:0,a.act?a.act.kind:0];
  (function tick(){
    try{
      const S=(typeof SC!=='undefined')?SC:null;
      if(S){
        const f={t:Math.round(performance.now()),
          bat:snapAct(S.batter),
          run:S.runners.map(snapAct),
          tmp:S.tempRunners.map(snapAct),
          ball:[rd(S.ball.x),rd(S.ball.y),S.ball.vis?1:0,rd(S.ball.z||0)],
          fld:{}};
        for(const id in S.fielders){const a=S.fielders[id];f.fld[id]=snapAct(a);}
        V.frames.push(f);
        if(V.frames.length>40000) V.frames.splice(0,8000);
      }
    }catch(e){}
    requestAnimationFrame(tick);
  })();
  const sig=(k,d)=>{ V.sig.push({t:Math.round(performance.now()),k,d}); if(V.sig.length>6000) V.sig.splice(0,1200); };
  /* v266: A급은 majorFx(C9Major · v12 장면)로 뜬다 — 옛 triggerFx 는 없다. 실제로 시작된 장면만 기록한다(대표 연출 하나 규칙에 막히면 기록 없음).
     삼중살은 둘째 아웃의 앞부분(lead) 한 장면이 셋째 아웃에서 트리플 플레이로 넘어간다(majorFxDecide → fx_release) — 따로 doublePlay 장면은 없다. */
  const _mf=window.majorFx; if(_mf) window.majorFx=function(k,o){ const i=_mf.apply(this,arguments); if(i) sig('fx',{key:k,lead:!!(o&&o.lead)}); return i; };
  const _md=window.majorFxDecide; if(_md) window.majorFxDecide=function(k,o){ const lead=!!(curFx&&curFx.key===k&&curFx.lead&&!curFx.released); const i=_md.apply(this,arguments); if(i) sig('fx_release',{key:k,lead}); return i; };
  const _bn=window.triggerBanner; window.triggerBanner=function(t){ sig('banner',{t:String(t).slice(0,40)}); return _bn.apply(this,arguments); };
  const _fl=window.floatText; window.floatText=function(x,y,t){ sig('float',{x:rd(x),y:rd(y),t:String(t).slice(0,30)}); return _fl.apply(this,arguments); };
  const _gs=window.gameSfx; window.gameSfx=function(k){ sig('sfx',{key:k}); return _gs.apply(this,arguments); };
  try{ const _sp=SFX.play.bind(SFX); SFX.play=function(k,o){ sig('sfx2',{key:k}); return _sp(k,o); }; }catch(e){}
  const _sf=window.scoreFlash; if(_sf) window.scoreFlash=function(sc,isBot,runs){ sig('score',{runs,isBot:!!isBot}); return _sf.apply(this,arguments); };
  const _fc=window.triggerFullCount; if(_fc) window.triggerFullCount=function(){ sig('fullcount',{}); return _fc.apply(this,arguments); };
  const _bc=window.benchClearRoll; if(_bc) window.benchClearRoll=function(){ return false; };
  const cs=(c)=>c?{name:c.name}:null;
  const evSnap=(ev)=>({
    outcome:ev.outcome, outType:ev.outType||null,
    bases:(ev.bases||[]).map(cs), finalBases:(ev.finalBases||[]).map(cs),
    basesAfterHit:(ev.basesAfterHit||[]).map(cs),
    advances:(ev.advances||[]).map(a=>({name:a.runner&&a.runner.name, from:a.from, to:a.to})),
    runsScored:(ev.runsScored||[]).map(cs),
    dp:!!ev.doublePlay, tp:!!ev.triplePlay, sacFly:!!ev.sacFly, tagUp2:!!ev.tagUp2,
    rbiGroundout:!!ev.rbiGroundout, errSong:!!ev.errSong, special:ev.special||null,
    steal: ev.steal?{att:!!ev.steal.attempted,ok:!!ev.steal.success,from:ev.steal.fromBase,home:!!ev.steal.isHomeSteal,name:ev.steal.runner&&ev.steal.runner.name}:null,
    caughtStealing:!!ev.caughtStealing, extraOut:!!ev.extraOut, extraOut2:!!ev.extraOut2,
    batter:ev.batter&&ev.batter.name, finalB:ev._finalB, finalS:ev._finalS,
    iw:!!ev.intentionalWalk, bench:!!ev._benchClear, isOut:!!ev.isOut, liveB:!!ev._liveBuildup
  });
  const _pe=window.playEvent;
  window.playEvent=async function(event){
    const s={kind:'ab', side:arguments[2], t0:Math.round(performance.now()),
             outsBefore:(typeof window._liveOuts==='number')?window._liveOuts:null,
             applied:V.applied, ev:evSnap(event)};
    V.open=s;
    try{ return await _pe.apply(this,arguments); }
    finally{ s.t1=Math.round(performance.now()); s.ev2=evSnap(event); V.seg.push(s); V.open=null;
             if(V.applied && V.applied.consumedBy==null) V.applied.consumedBy=V.seg.length-1; }
  };
  const _ps=window.playStealEvent;
  if(_ps) window.playStealEvent=async function(ev){
    const s={kind:'steal', side:arguments[1], t0:Math.round(performance.now()),
             outsBefore:(typeof window._liveOuts==='number')?window._liveOuts:null,
             applied:V.applied,
             ev:{outcome:'steal', steal:{att:true,ok:!!ev.success,from:ev.fromBase,home:!!ev.isHomeSteal,
                 name:ev.runner&&ev.runner.name,picked:!!ev.pickedOff}}};
    V.open=s;
    try{ return await _ps.apply(this,arguments); }
    finally{ s.t1=Math.round(performance.now());
             s.ev2={outcome:'steal',
                    finalBases:((window._liveBases)||[null,null,null]).map(b=>b?{name:b.name||''}:null),
                    steal:s.ev.steal, isOut:!ev.success};
             V.seg.push(s); V.open=null;
             if(V.applied && V.applied.consumedBy==null) V.applied.consumedBy=V.seg.length-1; }
  };
  // ── 타석 경계 주입 게이트 ──
  //   playHalfLive 는 매 타석 상단에서 masterTake('tactic', bases, outs)를 호출한다.
  //   이 시점의 bases 배열은 라이브 상태 그 자체다. 여기서 원하는 베이스로 직접 조작하고
  //   MASTER 를 무장하면 경합 없이 '이번 타석'에 정확히 적용된다.
  const pool=(()=>{ const P=[]; try{
      [G.battle.result.deck1,G.battle.result.deck2].forEach(d=>d.batters.forEach(b=>P.push(b)));
    }catch(e){} return P; })();
  const pickAvoid=(i,used)=>{
    if(!pool.length) return {name:'주자'+(i+1)};
    for(let k=0;k<pool.length;k++){
      const cand=pool[(i*5+2+k)%pool.length];
      if(!used.has(cand&&cand.name)) return cand;
    }
    return pool[(i*5+2)%pool.length];
  };
  V.injects=[];
  const _mtk=window.masterTake;
  window.masterTake=function(kind,bases,outs){
    if(kind==='tactic' && V.nextCase && bases){
      const nx=V.nextCase;
      if(nx.outs==null || nx.outs===outs){
        // 이름 중복 회피: 현재 타순의 앞뒤 타자 + 이번에 고른 카드들
        const used=new Set();
        try{ [G.battle.result.deck1,G.battle.result.deck2].forEach(d=>{
          const cur=d&&d.__curBatterName; if(cur) used.add(cur); }); }catch(e){}
        try{ const el=document.getElementById('hud-batter'); if(el&&el.textContent) used.add(el.textContent.trim()); }catch(e){}
        for(let i=0;i<3;i++){
          if(nx.bases[i]){ if(!bases[i]){ const c0=pickAvoid(i+ (nx.salt|0), used); used.add(c0&&c0.name); bases[i]=c0; } else used.add(bases[i]&&bases[i].name); }
          else bases[i]=null;
        }
        const c=MASTER_CASES.find(x=>x.id===nx.master);
        if(c){ MASTER.armed={id:c.id,label:c.label,kind:c.kind};
               V.applied={name:nx.name,master:nx.master,t:Math.round(performance.now()),
                          bases:bases.map(b=>b?(b.name||1):0),outs,consumedBy:null};
               V.injects.push(Math.round(performance.now()));
               V.nextCase=null;
               if(c.kind!=='tactic'){
                 _mtk.call(this,kind,bases,outs);
                 /* ab-kind: 자동전술(번트/도루/히트앤런)이 이번 타석을 덮지 못하게
                    가짜 tactic 케이스를 반환한다. playHalfLive 의 map 에 없는 id 라서
                    tactic=undefined(=강공과 동일 경로)로 확정되고 aiTactic 분기를 건너뛴다.
                    (null 반환은 else 분기로 떨어져 autoTactic 이 그대로 실행되는 함정) */
                 return {id:'__vqa_plain', label:'강공 고정(도구)'};
               }
               return _mtk.apply(this,arguments); }
      } else if(!MASTER.armed && !V.applied){
        const cso=MASTER_CASES.find(x=>x.id==='so');
        MASTER.armed={id:cso.id,label:cso.label,kind:cso.kind};   // 아웃 수 조정 필러
      }
    }
    return _mtk.apply(this,arguments);
  };
  V.geo=()=>({PLATE:{...PLATE}, MOUND:{...MOUND},
    B:{1:{...BASEPT[1]},2:{...BASEPT[2]},3:{...BASEPT[3]},home:{...BASEPT.home}},
    FENCE_RC:FENCE_RC, SHIFT:0});
  return 'ok';
}"""

PULL = """(args)=>{
  const V=window.__vqa; const [a,b]=args;
  return {frames:V.frames.filter(f=>f.t>=a&&f.t<=b),
          sig:V.sig.filter(s=>s.t>=a&&s.t<=b)};
}"""

STATE = """()=>({
  inGame:!!(document.getElementById('s-game')&&document.getElementById('s-game').classList.contains('on')),
  nseg:window.__vqa?window.__vqa.seg.length:0,
  open:!!(window.__vqa&&window.__vqa.open),
  pending:!!(window.__vqa&&window.__vqa.nextCase),
  applied:window.__vqa?window.__vqa.applied:null,
  outs:(typeof window._liveOuts==='number')?window._liveOuts:0,
  dev:(typeof DevTools!=='undefined')?DevTools.count():0
})"""

def dist(a,b): return math.hypot(a[0]-b[0], a[1]-b[1])

class Analyzer:
    def __init__(self, geo):
        self.B={1:(geo["B"]["1"]["x"],geo["B"]["1"]["y"]),
                2:(geo["B"]["2"]["x"],geo["B"]["2"]["y"]),
                3:(geo["B"]["3"]["x"],geo["B"]["3"]["y"]),
                4:(geo["B"]["home"]["x"],geo["B"]["home"]["y"])}
        self.PLATE=(geo["PLATE"]["x"],geo["PLATE"]["y"])
        self.FENCE=geo["FENCE_RC"]

    def slots(self):
        return [("batter","bat",None)]+[(f"runner{i+1}","run",i) for i in range(3)]+[(f"temp{i}","tmp",i) for i in range(3)]

    def teleports(self, frames, seg):
        errs=[]
        SNAP_WINDOW_MS = 100   # v215: 구간 첫머리의 경계 스냅 구간(위 주석 참조)
        for name,key,idx in self.slots():
            prev=None
            for f in frames:
                a=f[key] if idx is None else f[key][idx]
                if prev and prev[1][2]==1 and a[2]==1:
                    d=dist(prev[1],a); dt=max(1,f["t"]-prev[0])
                    if d>18 and d/dt>0.55:   # 속도 기준(실제 최고 주루 피크 ≈0.41u/ms)
                        errs.append({"type":"teleport","who":name,"t":f["t"]-seg["t0"],
                                     "from":[prev[1][0],prev[1][1]],"to":[a[0],a[1]],"d":round(d,1)})
                prev=(f["t"],a)
        prev=None
        for f in frames:
            a=f["ball"]
            if prev and prev[1][2]==1 and a[2]==1:
                d=dist(prev[1],a); dt=max(1,f["t"]-prev[0])
                if d>48 and dt<70:
                    errs.append({"type":"teleport","who":"ball","t":f["t"]-seg["t0"],
                                 "from":[prev[1][0],prev[1][1]],"to":[a[0],a[1]],"d":round(d,1)})
            prev=(f["t"],a)
        fids=list(frames[0]["fld"].keys()) if frames else []
        for fid in fids:
            prev=None
            for f in frames:
                a=f["fld"][fid]
                if prev and prev[1][2]==1 and a[2]==1:
                    d=dist(prev[1],a); dt=max(1,f["t"]-prev[0])
                    # ⚠ v215: 구간 **첫머리**의 변위는 이동이 아니라 좌표 대입이다 —
                    #   타석 경계의 snapFieldersHome()/applyFielderRunnerShift(instant) 가
                    #   코너 야수(1b·3b)를 한 프레임에 제자리로 돌린다(v61·v212 계약).
                    #   실측: 이 검출기가 찍은 16건이 **전부 t=0~6 ms, 전부 1b/3b** 였다.
                    #   같은 결함을 play_feel F2b(v212)·catcher_probe(v214)·motion_contract(v213)
                    #   에서 이미 세 번 고쳤다 — 파일마다 복사한 술어는 이렇게 어긋난다(규칙 13).
                    if (f["t"]-seg["t0"]) < SNAP_WINDOW_MS:
                        prev=(f["t"],a); continue
                    if d>20 and d/dt>0.55:
                        errs.append({"type":"teleport","who":"fld:"+fid,"t":f["t"]-seg["t0"],
                                     "from":[prev[1][0],prev[1][1]],"to":[a[0],a[1]],"d":round(d,1)})
                prev=(f["t"],a)
        return errs

    def ghost_respawn(self, frames, seg):
        # 임시 주자의 '재출현'만 실탐으로 본다:
        #   같은 세그먼트에서 이미 한 번 가시 상태로 쓰였던 temp 슬롯이
        #   다시 원(시작) 베이스 좌표에서 vis 0→1 로 태어나면 이중 연출 신호.
        # (안타·번트 등에서 타격 시점(≥420ms)에 처음 태어나는 정상 스폰은 제외 — v164 오탐)
        ev=seg.get("ev") or {}
        before=ev.get("bases") or []
        errs=[]
        origin=[(i+1,self.B[i+1]) for i in range(3) if i<len(before) and before[i]]
        st=(ev.get("steal") or {})
        if st.get("att") and st.get("from") in [b for b,_ in origin]:
            origin=[(b,pt) for b,pt in origin if b!=st.get("from")]   # 안타 후 도루 출발 베이스 제외
        if not origin: return errs
        for i in range(3):
            prev=0; had_episode=False; moved_away=False
            for f in frames:
                a=f["tmp"][i]
                if a[2]==1:
                    if any(dist(a,pt)>=12 for _,pt in origin) and all(dist(a,pt)>=12 for _,pt in origin):
                        moved_away=True
                if prev==0 and a[2]==1 and had_episode and moved_away:
                    for bn,pt in origin:
                        if dist(a,pt)<9:
                            errs.append({"type":"ghost_respawn","who":f"temp{i}","t":f["t"]-seg["t0"],"base":bn})
                if prev==1 and a[2]==0: had_episode=True
                prev=a[2]
        return errs

    def frozen(self, frames, seg):
        ev=seg.get("ev") or {}
        before=ev.get("bases") or []
        fb=(seg.get("ev2") or ev).get("finalBases") or []
        nb={(before[i] or {}).get("name"): i+1 for i in range(min(3,len(before))) if before[i]}
        na={(fb[i] or {}).get("name"): i+1 for i in range(min(3,len(fb))) if fb[i]}
        errs=[]
        for nm,frombn in nb.items():
            tobn=na.get(nm)
            if tobn==frombn: continue
            pt=self.B[frombn]
            # (a) 도착 베이스 접근 여부 — 스테이션 진루에선 비운 베이스를 후속 주자가
            #     즉시 재점유하므로 FROM 상주율만으로는 오탐한다(실측: 후속 temp가 2루 재점유).
            #     '누군가 TO 베이스 13u 안에 든 프레임'이 있으면 이동이 연출된 것.
            reached=False
            if tobn in (1,2,3):
                tp=self.B[tobn]
                for f in frames:
                    if f["t"]-seg["t0"]<300: continue
                    for _,key,idx in self.slots():
                        a=f[key] if idx is None else f[key][idx]
                        if a[2]==1 and dist(a,tp)<13: reached=True; break
                    if reached: break
            elif tobn is None:   # 홈인 — 홈 반경 접근 확인
                tp=self.B[4]
                for f in frames:
                    for _,key,idx in self.slots():
                        a=f[key] if idx is None else f[key][idx]
                        if a[2]==1 and dist(a,tp)<15: reached=True; break
                    if reached: break
            if reached: continue
            vis=[]
            for f in frames:
                near=False
                for _,key,idx in self.slots():
                    a=f[key] if idx is None else f[key][idx]
                    if a[2]==1 and dist(a,pt)<9: near=True; break
                vis.append(near)
            if vis and sum(vis)>=len(vis)*0.90:
                errs.append({"type":"frozen","runner":nm,"base":frombn,"to":tobn})
        return errs

    def vanish(self, frames, seg):
        errs=[]
        pts=[self.B[1],self.B[2],self.B[3],self.B[4],self.PLATE,
             (self.PLATE[0]+30,self.PLATE[1]+22),(self.PLATE[0]+15,self.PLATE[1]+4)]
        for name,key,idx in self.slots():
            seq=[(f["t"], f[key] if idx is None else f[key][idx]) for f in frames]
            for j in range(1,len(seq)):
                t0,a0=seq[j-1]; t1,a1=seq[j]
                if a0[2]==1 and a1[2]==0:
                    reappear=any(s[1][2]==1 for s in seq[j:j+16] if s[0]-t1<360)
                    if reappear: continue
                    # 점멸 제거(blinkOutActor): 직전 600ms 안에 vis 토글이 2회 이상이면
                    # '아웃 점멸 후 소멸'이므로 위치와 무관하게 정상이다.
                    toggles=0
                    for k in range(j-1,0,-1):
                        if t1-seq[k][0]>600: break
                        if seq[k][1][2]!=seq[k-1][1][2]: toggles+=1
                    if toggles>=2: continue
                    nearpt=min(dist(a0,p) for p in pts)
                    if nearpt>14:
                        errs.append({"type":"vanish_at","who":name,"t":t1-seg["t0"],
                                     "at":[a0[0],a0[1]],"near":round(nearpt,1)})
        return errs

    def endpoint(self, frames, seg, settle_from):
        ev=seg.get("ev2") or seg.get("ev") or {}
        fb=ev.get("finalBases") or []
        want={i+1 for i in range(3) if i<len(fb) and fb[i]}
        tail=[f for f in frames if f["t"]>=settle_from]
        if not tail: return [{"type":"endpoint_nodata"}]
        f=tail[0]   # settle 직후 '첫' 프레임 — 다음 타석 시작·주입으로 인한 오염 차단
        have=set(); extras=[]; seen=[]
        for key,idx,nm in [("run",0,"runner1"),("run",1,"runner2"),("run",2,"runner3"),
                           ("tmp",0,"temp0"),("tmp",1,"temp1"),("tmp",2,"temp2")]:
            a=f[key][idx]
            if a[2]!=1: continue
            hit=None
            for bn in (1,2,3):
                if dist(a,self.B[bn])<11: hit=bn; break
            if hit: have.add(hit); seen.append((nm,hit))
            else:
                if dist(a,self.B[4])<30: continue
                extras.append({"type":"endpoint_ghost","who":nm,"at":[a[0],a[1]]})
        errs=list(extras)
        if want-have: errs.append({"type":"endpoint_missing","bases":sorted(want-have)})
        if have-want: errs.append({"type":"endpoint_extra","bases":sorted(have-want)})
        cnt={}
        for nm,bn in seen: cnt.setdefault(bn,[]).append(nm)
        for bn,ls in cnt.items():
            if len(ls)>1: errs.append({"type":"endpoint_dup","base":bn,"who":ls})
        return errs

    def ball_checks(self, frames, seg):
        ev=seg.get("ev2") or seg.get("ev") or {}
        oc=ev.get("outcome"); ot=ev.get("outType"); errs=[]
        balls=[(f["t"],f["ball"]) for f in frames]
        if oc=="홈런":
            mx=max((dist(b,self.PLATE) for _,b in balls if b[2]==1), default=0)
            if mx<self.FENCE-8:
                errs.append({"type":"ball_path","what":"HR_no_fence","max_r":round(mx,1)})
        if oc=="out" and ot=="내야땅볼":
            def visits(bn,r=16):
                return any(b[2]==1 and dist(b,self.B[bn])<r for _,b in balls)
            if ev.get("tp"):
                for bn in (3,2,1):
                    if not visits(bn): errs.append({"type":"ball_path","what":f"TP_no_base{bn}"})
            elif ev.get("dp"):
                for bn in (2,1):
                    if not visits(bn): errs.append({"type":"ball_path","what":f"DP_no_base{bn}"})
            else:
                if not visits(1): errs.append({"type":"ball_path","what":"GO_no_first"})
        if oc=="out" and ot=="플라이볼":
            mz=max((b[3] for _,b in balls if b[2]==1), default=0)
            if mz<40: errs.append({"type":"ball_path","what":"FLY_low_arc","max_z":round(mz,1)})
        return errs

    def fx_checks(self, sig, seg):
        ev=seg.get("ev2") or seg.get("ev") or {}
        oc=ev.get("outcome"); errs=[]
        fx=[s for s in sig if s["k"]=="fx"]
        rel=[s for s in sig if s["k"]=="fx_release"]
        sfx=[s["d"]["key"] for s in sig if s["k"] in ("sfx","sfx2")]
        floats=[s["d"]["t"] for s in sig if s["k"]=="float"]
        banners=[s["d"]["t"] for s in sig if s["k"]=="banner"]
        def has_fx(k): return any(s["d"]["key"]==k for s in fx)
        sp=ev.get("special")
        if oc=="홈런":
            if sp and sp in ("homerun","grandslam","cycle","walkoff") and not has_fx(sp):
                errs.append({"type":"fx_missing","fx":sp})
        # v266: 대표 연출은 플레이당 하나(끝내기 > 만루 홈런 > 사이클 > 홈런 > 역전 > 동점 > 삼자범퇴 > 삼중살 > 병살).
        #       병살 · 삼중살보다 위 대표 연출이면 그 연출이 떠야 하고 병살 · 삼중살 장면은 없어야 한다.
        if (ev.get("tp") or ev.get("dp")) and sp and sp not in ("doublePlay","triplePlay"):
            if sp in ("walkoff","grandslam","cycle","homerun","reverse") and not has_fx(sp):
                errs.append({"type":"fx_missing","fx":sp+"(병살보다 위)"})
            if sp=="tie" and "동점" not in banners: errs.append({"type":"fx_missing","fx":"동점 배너(병살보다 위)"})
            if has_fx("doublePlay") or has_fx("triplePlay"): errs.append({"type":"fx_dup","fx":"병살 장면(대표 연출 "+sp+")"})
        elif ev.get("tp"):
            # 삼중살 = 둘째 아웃의 앞부분(lead) 한 장면 + 셋째 아웃의 전환(release). doublePlay 장면이 따로 뜨면 중복이다.
            if not any(s["d"]["key"]=="triplePlay" and s["d"].get("lead") for s in fx): errs.append({"type":"fx_missing","fx":"triplePlay(앞부분)"})
            if not any(s["d"]["key"]=="triplePlay" and s["d"].get("lead") for s in rel): errs.append({"type":"fx_missing","fx":"triplePlay(전환)"})
            if has_fx("doublePlay"): errs.append({"type":"fx_dup","fx":"doublePlay(삼중살 안의 중복)"})
        elif ev.get("dp"):
            if not has_fx("doublePlay"): errs.append({"type":"fx_missing","fx":"doublePlay"})
        if oc=="out":
            if not any("아웃" in t for t in floats): errs.append({"type":"fx_missing","fx":"아웃 콜(float)"})
            ok_keys=("out","strikeout")
            if not any(k in ok_keys for k in sfx): errs.append({"type":"fx_missing","fx":"out sfx"})
        runs=len(ev.get("runsScored") or [])
        if runs>0:
            if not any(k in ("run_score","lead_change") for k in sfx):
                errs.append({"type":"fx_missing","fx":"득점 사운드"})
            if not any(s["k"]=="score" for s in sig):
                errs.append({"type":"fx_missing","fx":"scoreFlash"})
        if ev.get("finalB")==3 and ev.get("finalS")==2 and not ev.get("iw") and not ev.get("liveB"):
            # 라이브 투구(liveB) 타석은 풀카운트가 playAtBatLive(세그먼트 밖)에서 발화 →
            # playEvent 창의 sig 로는 관측 불가. 발화 자체는 별도 프로브로 실측 확인(80초 3회).
            if not any(s["k"]=="fullcount" for s in sig):
                errs.append({"type":"fx_missing","fx":"fullcount"})
        return errs

    def batter_checks(self, frames, seg):
        ev=seg.get("ev2") or seg.get("ev") or {}
        oc=ev.get("outcome"); ot=ev.get("outType"); errs=[]
        vis=[(f["t"],f["bat"]) for f in frames if f["bat"][2]==1]
        if not vis: return errs
        maxd=max(dist(a,self.PLATE) for _,a in vis)
        if oc in ("1루타","2루타","3루타","볼넷","실책"):
            need={"1루타":1,"볼넷":1,"실책":1,"2루타":2,"3루타":3}[oc]
            if ev.get("errSong"): need=min(3,need)   # 악송구 업그레이드: 원 안타 기준 이상만 요구
            if not any(dist(a,self.B[need])<13 for _,a in vis):
                errs.append({"type":"batter_path","what":f"{oc}_{need}루_미도달"})
        elif oc=="홈런":
            for bn in (1,2,3):
                if not any(dist(a,self.B[bn])<15 for _,a in vis):
                    errs.append({"type":"batter_path","what":f"HR_{bn}루_미경유"}); break
        elif oc=="out" and ot=="내야땅볼":
            # ⚠ v215: 예전에는 **1루 도달**(17 유닛 이내)을 요구했다. 그런데 v210 사용자 지시가
            #   그 동작을 뒤집었다 — "이미 루수에게 송구되어 1루로 출루하던 주자가 아웃됐다면
            #   주자는 출루를 완료하지 말고 그대로 아웃처리할 것". 제품은 아웃을 **주자가 있는
            #   자리에서** 선언하고(verify_v210 이 그 계약을 강제한다), 그래서 타자는 베이스에
            #   닿지 않는다. 실측 오탐: maxd 47.8 — 타자는 47.8 유닛을 **실제로 달렸는데**
            #   '주루 없음' 으로 찍혔다.
            #   계약을 '도달' 에서 '진행' 으로 옮긴다: 1루 쪽으로 의미 있게 달렸는가.
            if maxd < 20:
                errs.append({"type":"batter_path","what":"땅볼인데_1루로_달리지_않음",
                             "maxd":round(maxd,1)})
        elif oc=="out" and ot=="삼진":
            if maxd>26: errs.append({"type":"batter_path","what":"삼진인데_주루","maxd":round(maxd,1)})
        return errs

    def analyze(self, frames, sig, seg, settle_from):
        errs=[]
        if not frames: return [{"type":"no_frames"}]
        ev=seg.get("ev2") or seg.get("ev") or {}
        outs_after=(seg.get("outsBefore") or 0)+(1 if ev.get("isOut") else 0)\
                   +(1 if ev.get("extraOut") else 0)+(1 if ev.get("extraOut2") else 0)
        ends_inning = outs_after>=3
        mfr=[f for f in frames if f["t"]<=seg["t1"]+140]   # 모션 검출은 세그먼트 구간만
        errs+=self.teleports(mfr,seg)
        errs+=self.ghost_respawn(mfr,seg)
        if not ends_inning: errs+=self.frozen(mfr,seg)
        errs+=self.vanish(mfr,seg)
        if not ends_inning: errs+=self.endpoint(frames,seg,settle_from)
        errs+=self.ball_checks(mfr,seg)
        errs+=self.fx_checks(sig,seg)
        errs+=self.batter_checks(mfr,seg)
        return errs

def C(name, master, bases, outs=None):
    return {"name":name,"master":master,"bases":bases,"outs":outs,"salt":0}

CASES = [
    C("안타_무주자","single",[0,0,0]),
    C("안타_1루","single",[1,0,0]),
    C("안타_3루","single",[0,0,1]),
    C("안타_만루","single",[1,1,1]),
    C("2루타_무주자","double",[0,0,0]),
    C("2루타_1루","double",[1,0,0]),
    C("2루타_만루","double",[1,1,1]),
    C("3루타_12루","triple",[1,1,0]),
    C("홈런_무주자","hr",[0,0,0]),
    C("홈런_1루","hr",[1,0,0]),
    C("만루홈런","grandslam",[1,1,1]),
    C("삼진_무주자","so",[0,0,0]),
    C("삼진_1루","so",[1,0,0]),
    C("땅볼_무주자","ground",[0,0,0]),
    C("땅볼_1루_0아웃","ground",[1,0,0],0),
    C("땅볼_3루_1아웃","ground",[0,0,1],1),
    C("땅볼_13루_1아웃","ground",[1,0,1],1),
    C("땅볼_12루_2아웃","ground",[1,1,0],2),
    C("플라이_무주자","fly",[0,0,0]),
    C("플라이_3루_1아웃","fly",[0,0,1],1),
    C("플라이_2루_0아웃","fly",[0,1,0],0),
    C("플라이_23루_0아웃","fly",[0,1,1],0),
    C("플라이_3루_2아웃","fly",[0,0,1],2),
    C("병살_1루_0아웃","dp",[1,0,0],0),
    C("병살_13루_0아웃","dp",[1,0,1],0),
    C("병살_1루_1아웃","dp",[1,0,0],1),
    C("병살_만루_1아웃","dp",[1,1,1],1),
    C("삼중살_12루","tp",[1,1,0],0),
    C("삼중살_만루","tp",[1,1,1],0),
    C("볼넷_무주자","walk",[0,0,0]),
    C("볼넷_1루","walk",[1,0,0]),
    C("볼넷_만루","walk",[1,1,1]),
    C("사구_1루","hbp",[1,0,0]),
    C("실책_무주자","error",[0,0,0]),
    C("실책_12루","error",[1,1,0]),
    C("악송구_무주자","wild",[0,0,0]),
    C("악송구_2루","wild",[0,1,0]),
    C("도루_1루_A","steal2",[1,0,0]),
    C("도루_1루_B","steal2",[1,0,0]),
    C("도루_2루","steal3",[0,1,0]),
    C("홈스틸_A","homesteal",[0,0,1]),
    C("홈스틸_B","homesteal",[0,0,1]),
    C("번트_1루_0아웃","bunt",[1,0,0],0),
    C("번트_23루_0아웃","bunt",[0,1,1],0),
    C("히트앤런_1루_A","hitrun",[1,0,0],0),
    C("히트앤런_1루_B","hitrun",[1,0,0],0),
    C("고의사구_2루","ibb",[0,1,0]),
]
for k,c in enumerate(CASES): c["salt"]=k

# ── 프로파일 ──────────────────────────────────────────────────────────────
#   core : 매 업데이트 게이트용. 서로 다른 '연출 함수'를 최소 1회씩 전부 통과시킨다.
#          (animateHit / animateBatterAdvance / animateGroundOut / animateFlyOut /
#           animateDoublePlay(병살·삼중살) / animateWalk / animateError /
#           animateWildThrow+advanceRunnersStep / animateSteal / animateStealCaught /
#           animateStrikeThrowOut / exitToDugout 홈인 경로)
#          v165에서 실제로 결함이 나왔던 케이스를 우선 포함한다 — 회귀 재발 감시.
PROFILES = {
 "core": ["안타_1루","만루홈런","삼진_1루",
          "땅볼_1루_0아웃","땅볼_13루_1아웃",      # 이중 주루 회귀 감시 + 홈인 퇴장
          "플라이_2루_0아웃","플라이_3루_1아웃",      # 태그업 이중 연출 감시
          "병살_1루_0아웃","병살_13루_0아웃","병살_1루_1아웃",   # 무사 득점 / 이닝종료 정지
          "삼중살_12루",
          "볼넷_만루","실책_12루","악송구_무주자",     # 밀어내기 홈인 / 악송구 오주행 감시
          "도루_1루_A","홈스틸_A","히트앤런_1루_B"],   # 홈스틸 퇴장 / 도루자 아웃 연출
}


BOOT = """async ()=>{
  startGame();
  await new Promise(r=>setTimeout(r,250));
  G.player.tickets=9; startBattle();
  for(let i=0;i<40;i++){
    await new Promise(r=>setTimeout(r,250));
    const on=[...document.querySelectorAll('.scr.on')].map(e=>e.id);
    if(on.includes('s-faceoff')) break;
  }
  startGamePlay();
  await new Promise(r=>setTimeout(r,350));
  G.autoTactic=true; setSpeed(1);
  return true;
}"""

RESTART = """async ()=>{
  try{ goScreen('lobby'); }catch(e){}
  await new Promise(r=>setTimeout(r,200));
  G.player.tickets=9; startBattle();
  for(let i=0;i<40;i++){ await new Promise(r=>setTimeout(r,250));
    const on=[...document.querySelectorAll('.scr.on')].map(e=>e.id);
    if(on.includes('s-faceoff')) break; }
  startGamePlay();
  await new Promise(r=>setTimeout(r,350));
  G.autoTactic=true; setSpeed(1);
  return true; }"""

async def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",default="verify/vqa_report.json")
    ap.add_argument("--seed",type=int,default=42)
    ap.add_argument("--cases",default="all")
    ap.add_argument("--profile",default=None,choices=sorted(PROFILES.keys()),
                    help="사전 정의 케이스 묶음(core=게이트용 17케이스)")
    ap.add_argument("--budget",type=float,default=1500.0)
    args=ap.parse_args()

    if args.profile:
        sel=set(PROFILES[args.profile]); want=[c for c in CASES if c["name"] in sel]
        miss=sel-{c["name"] for c in want}
        if miss: print("프로파일 정의 오류(존재하지 않는 케이스):",sorted(miss)); sys.exit(2)
    else:
        want = CASES if args.cases=="all" else [c for c in CASES if c["name"] in set(args.cases.split(","))]
    page_errs=[]; reports=[]; passive=[]
    with serve_directory(ROOT) as base:
        async with async_playwright() as p:
            br=await p.chromium.launch(executable_path=CHROME,
                args=["--no-sandbox","--disable-dev-shm-usage","--autoplay-policy=no-user-gesture-required"])
            ctx=await br.new_context(viewport={"width":430,"height":932},device_scale_factor=2)
            pg=await ctx.new_page()
            pg.on("pageerror",lambda e:page_errs.append(str(e)[:180]))
            await pg.goto(base+"/game.html",wait_until="load",timeout=90000)
            await pg.wait_for_timeout(1600)
            # v235 — 경기 고리 계수기 · 대조 2 는 첫 경기 시작(BOOT) 전에(옛 고리가 첫 경기다)
            if NEG.is_("2"):
                NEG.expects("loops:경기 고리 겹침")
                if not await pg.evaluate(NEG2_JS): NEG.stale.append("playGame 에 세대 확인(_stale()) 이 없다 — 대조가 겨누는 코드가 사라졌다")
            await pg.evaluate(LOOPS_JS)
            await pg.evaluate(SEED_JS,args.seed)
            await pg.evaluate(BOOT)
            await pg.evaluate(HOOK)
            if NEG.is_("1"):
                NEG.expects("fx_missing:아웃 콜(float)")
                await pg.evaluate(NEG_JS)

            geo=await pg.evaluate("window.__vqa.geo()")
            an=Analyzer(geo)

            queue=list(want)
            done_seg=0
            t_start=time.time()
            case_set_t=0
            while queue and time.time()-t_start<args.budget:
                st=await pg.evaluate(STATE)
                if not st["inGame"]:
                    await pg.evaluate(RESTART)
                    done_seg=await pg.evaluate("window.__vqa.seg.length")
                    await pg.evaluate("window.__vqa.nextCase=null; window.__vqa.applied=null")
                    case_set_t=0
                    continue
                if st["nseg"]>done_seg:
                    idx=done_seg
                    seg=await pg.evaluate(f"window.__vqa.seg[{idx}]")
                    done_seg+=1
                    await pg.wait_for_timeout(750)     # settle 확보
                    data=await pg.evaluate(PULL,[seg["t0"]-120,seg["t1"]+720])
                    errs=an.analyze(data["frames"],data["sig"],seg,seg["t1"]+430)
                    injects=await pg.evaluate("window.__vqa.injects||[]")
                    if any(seg["t1"]-100 <= it <= seg["t1"]+520 for it in injects):
                        errs=[e for e in errs if not str(e.get("type","")).startswith(("endpoint_","frozen"))]
                    ap_info=seg.get("applied")
                    matched = ap_info and ap_info.get("consumedBy")==idx
                    entry={"kind":seg["kind"],"side":seg.get("side"),
                           "outsBefore":seg.get("outsBefore"),
                           "ev":seg.get("ev2") or seg.get("ev"),
                           "dur":seg["t1"]-seg["t0"],"errs":errs}
                    if matched:
                        entry["case"]=ap_info["name"]
                        entry["appliedBases"]=ap_info["bases"]; entry["appliedOuts"]=ap_info["outs"]
                        reports.append(entry)
                        for c in list(queue):
                            if c["name"]==ap_info["name"]: queue.remove(c)
                        tag="".join(f"[{e['type']}]" for e in errs)
                        print(f"[{len(reports):02d}] {ap_info['name']:16s} errs={len(errs)} {tag}",flush=True)
                        await pg.evaluate("window.__vqa.applied=null")
                        case_set_t=0
                    else:
                        passive.append(entry)
                        if errs:
                            ev=entry["ev"]
                            print(f"      (수동){ev.get('outcome')}/{ev.get('outType')} "+
                                  "".join(f"[{e['type']}]" for e in errs),flush=True)
                    continue
                if not st["pending"] and not st["applied"] and queue:
                    c=queue[0]
                    await pg.evaluate("(c)=>{window.__vqa.nextCase=c;}",c)
                    case_set_t=time.time()
                if case_set_t and time.time()-case_set_t>110:
                    print(f"[--] {queue[0]['name']} 시간초과 — 건너뜀",flush=True)
                    queue.pop(0)
                    await pg.evaluate("window.__vqa.nextCase=null; window.__vqa.applied=null")
                    case_set_t=0
                await pg.wait_for_timeout(220)

            out={"seed":args.seed,"geo":geo,"targeted":reports,
                 "passive_flagged":[p for p in passive if p["errs"]],
                 "passive_total":len(passive),
                 "unreached":[c["name"] for c in queue],
                 "pageErrors":page_errs[:10],
                 "elapsed":round(time.time()-t_start,1),
                 "loops":await pg.evaluate("()=>window.__loops ? { max: window.__loops.max, at: window.__loops.at } : null")}
            with open(os.path.join(ROOT,args.out),"w",encoding="utf-8") as f:
                json.dump(out,f,ensure_ascii=False,indent=1)
            n_err=sum(1 for r in reports if r["errs"])
            print(f"\n표적 {len(reports)}/{len(want)} (이상 {n_err})  수동 이상 {len(out['passive_flagged'])}/{len(passive)}  경과 {out['elapsed']}s")
            if out["unreached"]: print("미도달:",out["unreached"])
            if page_errs: print("JS오류:",page_errs[:3])
            lp = out.get("loops") or {}
            print(f"경기 고리 동시 실행 최대 {lp.get('max')}" + (f" — 겹침 시각 {lp.get('at')}ms" if (lp.get('max') or 0) > 1 else ""))
            await ctx.close(); await br.close()

    # ── 게이트 종료코드 ──────────────────────────────────────────────
    #   0 = 통과 / 1 = 연출 이상 검출 / 3 = 미도달·JS오류(검증 자체가 불완전)
    #   npm run test:vqa 가 CI·수동 회귀에서 실패로 잡히게 하려면 반드시 필요하다.
    if NEG.on:
        #  표적·수동 두 쪽에서 검출된 이상을 '유형:무엇' 으로 펴서 대조 판정에 넘긴다.
        _labels=[]
        if ((out.get("loops") or {}).get("max") or 0) > 1: _labels.append("loops:경기 고리 겹침")
        for _r in reports + passive:
            for _e in _r["errs"]:
                _labels.append(str(_e.get("type")) + ":" +
                               str(_e.get("fx") or _e.get("what") or _e.get("who") or ""))
        print("  검출된 이상 유형: " + (", ".join(sorted(set(_labels))) or "(없음)"))
        return NEG.verdict(_labels)
    if ((out.get("loops") or {}).get("max") or 0) > 1:
        print(f"❌ 경기 고리 겹침 — 반이닝 고리가 동시에 {out['loops']['max']}개(옛 경기가 취소되지 않았다)")
        return 1
    if (out.get("loops") or {}).get("max") is None:
        print("⚠ 경기 고리 계수기 표본 0 — 검증이 불완전하다"); return 3
    if n_err or out["passive_flagged"]:
        print(f"❌ 연출 이상 {n_err}건(표적) + {len(out['passive_flagged'])}건(수동) — 상세: {args.out}")
        return 1
    if out["unreached"] or page_errs:
        print("⚠ 미도달 케이스 또는 JS 오류로 검증이 불완전하다")
        return 3
    print("✅ 연출 이상 0건")
    return 0

if __name__ == "__main__":
    sys.exit(asyncio.run(main()) or 0)
