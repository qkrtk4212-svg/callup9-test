# -*- coding: utf-8 -*-
"""v266 미니게임 검사기 — 인계 §3 벤치클리어링 · 도루 저지를 실제 경기에서 일으켜 잰다.

  python verify/verify_v266_minigames.py --size 390x844 --profile full --shots DIR --out JSON
  python verify/verify_v266_minigames.py --size 820x1180,1440x900,710x800 --profile short --shots DIR

  python verify/verify_v266_minigames.py --size 375x667 --profile panels      (auto: 390 = full,v2 · 375 = panels · 그 밖 = short)
  · 마스터 패널(MASTER.armed)로 사구 → 벤치클리어링, 안타 → 도루를 강제한다. 판정은 실제 입력(터치 · 마우스 · Space)으로 낸다.
  · 시험 훅: 미니게임 동안만 수동(G.autoTactic=false) — 작전 · 투구 선택 창은 띄우지 않는다. 재개 뒤 자동이 아니면 자동으로 돌린다.
    단, M(실제 수동 경기)은 훅을 끄고 반이닝 내내 수동이다 — 투구 · 작전 선택창을 실제로 누르며 미니게임 앞뒤 _pendingSkipResolve 인계를 본다.
  · 추가(v266 보완): 유저 수비 반이닝 벤치 · 맞은 타자 쪽 헬멧 · 펼친 문자중계/이력 위 미니게임(누름 5점 + 실제 누름) ·
    동작 줄이기(html.c9-rm) · 자동 훑기 · 복귀 때 경기 표시 복귀 · A급 장면이 끝난 뒤 열림 · 풀카운트 컷인 걷기.
  · 포트는 8970-8979 만 쓴다. 다른 세션이 같은 포트를 쥐었는지 서빙 표식(C9MG)으로 확인한다.
"""
import argparse, json, os, sys, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from _game_harness import serve
from _chrome import find_chrome
from playwright.sync_api import sync_playwright

SIZES = {'390x844': (390, 844, 'touch'), '820x1180': (820, 1180, 'touch'),
         '1440x900': (1440, 900, 'mouse'), '710x800': (710, 800, 'mouse'), '375x667': (375, 667, 'touch')}
BOOT = "async()=>{ TapGate.disable(); await startGame(); }"
START = """async()=>{ G.autoTactic=true; G.player.tickets=Math.max(G.player.tickets|0,5); try{C9Interrupted.reset()}catch(e){}
  await Api.consumeTicket(); showFaceoff({deferPlay:true,keepBgm:true}); startGamePlay(); return true; }"""

# 페이지 훅 — 판정 · 반영 횟수, 옛 연출, 자막 구간, 미니게임 단계 전환(프레임 단위)을 센다
HOOK = r"""()=>{
 if(window.__mgv) return 'again';
 const V=window.__mgv={manual:true,apply:[],banner:0,anim:0,cap:{},steals:[],sargs:[],played:[],post:[],old:0,roll:0,trans:[]};
 const $=id=>document.getElementById(id);
 V.hud=()=>{ const on=id=>{const e=$(id);return !!e&&e.getAttribute('fill')==='#ffd700'};
   return {b:[on('hud-base1'),on('hud-base2'),on('hud-base3')],
     o:[0,1,2].filter(i=>{const e=$('hud-out'+i);return !!e&&e.classList.contains('on')}).length,
     r1:parseInt(($('hud-r1')||{}).textContent)||0, r2:parseInt(($('hud-r2')||{}).textContent)||0,
     inn:(($('hud-inn')||{}).textContent||'').trim()}; };
 V.st=()=>{ const lb=window._liveBases, box=$('c9-return-box'), scr=document.querySelector('.scr.on'), mb=$('morale-badge');
   return {hud:V.hud(), eb:lb?lb.map(x=>!!x):null, eo:window._liveOuts, playing:!!gamePlaying, def:G._userDefenseHalf===true,
     skip:!!(inningSkip||gameSkipped), root:!!$('c9-mg'), active:!!(window.C9MG&&C9MG.active()), cls:document.body.classList.contains('c9-mg-on'),
     pending:!!_pendingSkipResolve, mor:(G.morale&&G.morale.s1)||0, badge:mb?(mb.textContent||'').replace(/\s/g,''):'',
     badgeOn:!!mb&&getComputedStyle(mb).display!=='none', armed:MASTER.armed?MASTER.armed.id:null, auto:!!G.autoTactic,
     scr:scr?scr.id:'', dlg:box&&box.open?box.dataset.view:'', speed:gameSpeed, apply:V.apply.length, banner:V.banner, anim:V.anim, old:V.old,
     steals:V.steals.length, played:V.played.length, roll:V.roll, err:(typeof DevTools!=='undefined'&&DevTools.count)?DevTools.count():0,
     errbox:(($('dev-errbox')||{}).textContent||'').slice(0,200), now:performance.now()}; };
 V.dbg=()=>{ const d=window.C9MG&&C9MG.debug(); if(!d) return null; const f=k=>{const a=SC.fielders&&SC.fielders[k];return a?[a.x,a.y]:null};
   const root=$('c9-mg'), sg=$('s-game'), mb=$('morale-badge');
   return {...d, cam:camZoom, cap:camLegacy(1.9), f2:f('2b'), fs:f('ss'), auto_t:!!G.autoTactic,
     rcalm:!!root&&root.classList.contains('calm'), rm:document.documentElement.classList.contains('c9-rm'), pe:root?getComputedStyle(root).pointerEvents:'',
     bodyOn:document.body.classList.contains('c9-mg-on'), hostOn:!!sg&&sg.classList.contains('c9-mg-on'),
     badgeVis:!!mb&&getComputedStyle(mb).display!=='none'&&getComputedStyle(mb).visibility!=='hidden'}; };
 // 누름 5점(가운데 + 안쪽 네 모서리) — 그 단추가 맨 위인가
 V.hit5=(sel)=>{ const e=document.querySelector(sel); if(!e) return null; const r=e.getBoundingClientRect(); if(r.width<1||r.height<1) return null;
   const pts=[[.5,.5],[.12,.2],[.88,.2],[.12,.8],[.88,.8]].map(([u,v])=>{ const x=r.x+r.width*u, y=r.y+r.height*v, h=document.elementFromPoint(x,y);
     return {x:Math.round(x),y:Math.round(y),ok:!!h&&(h===e||e.contains(h)),top:h?(h.id||(typeof h.className==='string'?h.className:'')||h.tagName):null}; });
   return {rect:[Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],all:pts.every(p=>p.ok),pts}; };
 // 작전 · 투구 · 노림 선택창 — 보이고 열려 있으면 맨 위로 눌리는 단추 하나
 V.panel=()=>{ const p=$('tactic-panel'); if(!p||p.classList.contains('hidden')||p.classList.contains('locked')) return null;
   const t=(($('tactic-title')||{}).textContent||''), kind=/투구 선택/.test(t)?'pitch':/노림/.test(t)?'guess':/작전/.test(t)?'tactic':'other';
   const pref=kind==='pitch'?'.ptc':kind==='guess'?'.pg':'.tactic-btn';
   for(const b of [...p.querySelectorAll('#tactic-btns '+pref)]){ const r=b.getBoundingClientRect(); if(r.width<4||r.height<4) continue;
     const x=r.x+r.width/2, y=r.y+r.height/2, h=document.elementFromPoint(x,y); if(h&&(h===b||b.contains(h))) return {kind,x,y,label:b.textContent.trim().slice(0,12),pending:!!_pendingSkipResolve}; }
   return {kind,x:null,pending:!!_pendingSkipResolve}; };
 // A급 장면 주입(한 번) — 미니게임 직전에 장면을 띄워 '끝난 뒤 열림'(C9Major.idle) · '컷인 걷기'(curFullCount=null)를 본다
 V.inject=()=>{ const k=V.fxBefore; if(!k) return; V.fxBefore=null;   // C9Major 는 얼려 있어 idle 을 바꿀 수 없다 — 풀카운트 걷기는 아래 열기 직전 주입(fcAtOpen)
   let inst=null; try{ inst=majorFx(k,{}); }catch(e){ V.fxErr=String(e); } V.fx={key:k,t:performance.now(),ok:!!inst,cur:!!(k==='fullcount'?curFullCount:curFx)};
   if(inst){ const tick=()=>{ const on=k==='fullcount'?curFullCount===inst:curFx===inst; if(on){ V.fx.last=performance.now(); requestAnimationFrame(tick); } else V.fx.gone=performance.now(); }; requestAnimationFrame(tick); } };
 // 미니게임이 열리는 순간(엔진이 C9MG 를 부른 순간) — 경기 화면 클래스 · 남은 A급 장면
 V.openAt=[];
 for(const k of ['bench','steal']){ const o=C9MG[k]; C9MG[k]=function(){ const sg=$('s-game');
   if(V.fcAtOpen){ V.fcAtOpen=false; let inst=null; try{ inst=majorFx('fullcount',{}); }catch(e){ V.fxErr=String(e); } V.fx={key:'fullcount',t:performance.now(),ok:!!inst&&curFullCount===inst}; }
   const e={k,t:performance.now(),cls:sg?[...sg.classList].filter(c=>/^c9-(commentary|history)-open$/.test(c)):[],fx:!!curFx,fc:!!curFullCount};
   V.openAt.push(e); const r=o.apply(this,arguments); e.fc2=!!curFullCount; e.cls2=sg?[...sg.classList].filter(c=>/^c9-(commentary|history)-open$/.test(c)):[];
   const lb=document.querySelector('#c9-live-label button'), hm=$('c9-history-more');
   e.aria=[lb?lb.getAttribute('aria-expanded'):null, lb?lb.textContent:null, hm?hm.getAttribute('aria-expanded'):null]; return r; }; }
 // 패널 캔버스 — 프레임마다 맞은 타자 쪽 헬멧 그림(runner_run) 수를 파랑 · 빨강으로 센다(벤치 연타 중 선두 자세)
 V.pf=[]; let pcv=null;
 const RK='atlases/runner_run.png';
 const pmon=()=>{ try{ const cv=document.querySelector('#c9-mg .game canvas');
   if(cv&&cv!==pcv){ pcv=cv; const c=cv.getContext('2d',{alpha:false}), di=c.drawImage.bind(c); let f=null, blue=[], red=null;
     c.drawImage=function(im){ try{
       if(arguments.length===5&&arguments[3]===984){ const d=C9MG.debug()||{}; f={n:d.n,st:d.state,act:d.act,b:0,r:0}; V.pf.push(f); if(V.pf.length>900) V.pf.splice(0,450);
         blue=[CHARACTER_IMAGES[RK]]; try{ const w=C9Wear.tex(RK); if(w) blue.push(w); }catch(e){} red=CHARACTER_IMAGES_RED[RK]; }
       else if(f&&arguments.length===9){ if(im===red) f.r++; else if(blue.includes(im)) f.b++; } }catch(e){} return di.apply(null,arguments); }; }
 }catch(e){} requestAnimationFrame(pmon); }; requestAnimationFrame(pmon);
 const oh=handleSteal; window.handleSteal=async function(...a){
   V.inject();
   const man=V.manual&&a[3]&&a[2]; if(man) G.autoTactic=false;
   const idx=({'1루도루':0,'2루도루':1,'홈스틸':2})[a[1]], rn=a[0][idx];
   V.sargs.push({fb:idx+1,spd:rn?rn.spd:null,battery:a[5],man:!!man,t:performance.now()});
   let r; try{ r=await oh.apply(this,a); } finally { if(man) G.autoTactic=true; }
   const e=r&&r.event; V.steals.push({fb:idx+1,outed:!!(r&&r.outed),runs:r?r.runs:null,mg:e&&e.mgResult||null,isMg:!!(e&&e._mg),nul:!r,t:performance.now()});
   return r; };
 const op=playStealEvent; window.playStealEvent=async function(){ try{ return await op.apply(this,arguments); }
   finally { V.played.push(performance.now()); setTimeout(()=>V.post.push({t:performance.now(),...V.hud(),eo:window._liveOuts}),0); } };
 // 반이닝이 바뀌면 지난 반이닝의 주자 배열을 지운다(첫 턴이 새로 건다) — 일정이 지난 반이닝 상태로 강제하지 않게
 const ohl=playHalfLive; window.playHalfLive=async function(){ window._liveBases=null; window._liveOuts=undefined; return ohl.apply(this,arguments); };
 const of=benchClearFight; window.benchClearFight=async function(){ V.inject(); const man=V.manual; if(man) G.autoTactic=false;
   try{ return await of.apply(this,arguments); } finally { if(man) G.autoTactic=true; } };
 const oa=benchClearApply; window.benchClearApply=function(w){ const m0=(G.morale&&G.morale.s1)||0; const r=oa.apply(this,arguments);
   V.apply.push({win:!!w,m0,m1:(G.morale&&G.morale.s1)||0,t:performance.now()}); return r; };
 const ob=benchBanner; window.benchBanner=async function(){ V.banner++; return ob.apply(this,arguments); };
 const ow=benchAutoWin; window.benchAutoWin=function(){ V.roll++; return V.forceRoll===undefined?ow.apply(this,arguments):V.forceRoll; };
 for(const k of ['animateSteal','animateStealCaught']){ const o=window[k]; if(typeof o==='function') window[k]=async function(){ V.anim++; return o.apply(this,arguments); }; }
 // 자막은 매 프레임 진행도(t)와 함께 그린다 — 같은 글의 진행도가 처음으로 되돌아가면 새 출력(= 중복). 촬영으로 프레임이 비어도 갈리지 않는다
 const oc=CallupEvent.call; CallupEvent.call=function(c,o){ const s=o&&o.text||'', t=performance.now(), p=+(o&&o.t)||0, L=V.cap[s]||(V.cap[s]=[]);
   const z=L[L.length-1]; if(z&&t-z[1]<1500&&p>=z[2]-.05){ z[1]=t; z[2]=p; } else L.push([t,t,p]); return oc.apply(this,arguments); };
 new MutationObserver(ms=>{ for(const m of ms) for(const n of m.addedNodes){ if(n.nodeType!==1) continue;
   if(['pickoff-mg','bench-mg','bc-warn'].includes(n.id)||(n.querySelector&&n.querySelector('#pickoff-mg,#bench-mg,#bc-warn'))) V.old++; } })
   .observe(document.body,{childList:true,subtree:true});
 let lastK=''; V.autoOn={}; const mon=()=>{ try{ const d=window.C9MG&&C9MG.debug(); const k=d?d.act+'/'+d.state:'';
   if(d&&d.auto&&!V.autoOn[d.n]) V.autoOn[d.n]=performance.now();   // 자동 훑기로 넘어간 순간(판마다)
   if(k!==lastK){ V.trans.push({k,t:performance.now(),liveAt:d?d.liveAt:null,ts:d?d.ts:null}); lastK=k; if(V.trans.length>600) V.trans.splice(0,300); } }catch(e){}
   requestAnimationFrame(mon); }; requestAnimationFrame(mon);
 V.capSince=(t0)=>{ const o={}; for(const [s,L] of Object.entries(V.cap)){ const n=L.filter(z=>z[1]>=t0).length; if(n) o[s]=n; } return o; };
 return CallupEvent.call!==oc?'ok':'cap-hook-failed';
}"""
HIDE = """()=>{ Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});
  Object.defineProperty(document,'visibilityState',{configurable:true,get:()=>'hidden'});
  document.dispatchEvent(new Event('visibilitychange')); window.dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true})); }"""
SHOW = """()=>{ delete document.hidden; delete document.visibilityState;
  document.dispatchEvent(new Event('visibilitychange')); window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true})); }"""


def sub_for(m0, win):
    n = max(-2, min(2, m0 + (1 if win else -1)))
    d = n - m0
    if d > 0: return n, '사기 +1    공격 +5    수비 +3'
    if d < 0: return n, '사기 −1    공격 −5    수비 −3'
    return n, ('사기 최대 +2 유지' if win else '사기 최저 −2 유지')


class Run:
    def __init__(s, pg, size, inp, shots):
        s.pg, s.size, s.inp, s.shots = pg, size, inp, shots
        s.checks, s.cases, s.notes = [], [], []
        s.on_offense = None; s.over = False
        s.t0 = time.time()

    # ── 기본 ──
    def ev(s, js, arg=None):
        return s.pg.evaluate(js, arg) if arg is not None else s.pg.evaluate(js)
    def st(s): return s.ev("()=>__mgv.st()")
    def dbg(s): return s.ev("()=>__mgv.dbg()")
    def wait(s, ms): s.pg.wait_for_timeout(ms)
    def ok(s, name, cond, detail=None):
        s.checks.append({'name': name, 'ok': bool(cond), 'detail': detail})
        if not cond: print('  FAIL', name, json.dumps(detail, ensure_ascii=False)[:400], flush=True)
        return bool(cond)
    def shot(s, name):
        if not s.shots: return
        os.makedirs(s.shots, exist_ok=True)
        try: s.pg.screenshot(path=os.path.join(s.shots, f"{s.size}_{name}.png"))
        except Exception as e: s.notes.append(f'shot {name}: {e}')
    def until(s, js, timeout=30.0, step=60):
        t = time.time()
        while time.time() - t < timeout:
            try:
                v = s.ev(js)
                if v: return v
            except Exception: pass
            s.wait(step)
        return None
    def center(s, sel):
        return s.ev("""(sel)=>{ const e=document.querySelector(sel); if(!e) return null; const r=e.getBoundingClientRect();
          if(r.width<1||r.height<1) return null; const x=r.x+r.width/2, y=r.y+r.height/2, h=document.elementFromPoint(x,y);
          return {x,y,hit:!!h&&(h===e||e.contains(h)), top:h?(h.id||h.className||h.tagName):''}; }""", sel)
    def press(s, x, y, how=None):
        how = how or s.inp
        if how == 'touch': s.pg.touchscreen.tap(x, y)
        else: s.pg.mouse.click(x, y)
    def click(s, sel, name=None):
        c = s.center(sel)
        if name: s.ok(name, c and c['hit'], c)
        if not c: return False
        s.press(c['x'], c['y']); return True
    def arm(s, mid, kind):
        s.ev("([i,k])=>{ MASTER.armed={id:i,label:i,kind:k}; }", [mid, kind])
    def set_speed(s, n): s.ev(f"()=>setSpeed({n})")
    def ensure_auto(s):
        s.ev("()=>{ if(!G.autoTactic) toggleAutoTactic(); }")

    # ── 반이닝 맞추기: want_def=True 면 유저 수비(말), False 면 유저 공격(초) ──
    def ensure_half(s, want_def, timeout=150):
        t = time.time(); last_skip = 0
        while time.time() - t < timeout:
            x = s.st()
            if x['scr'] == 's-result' or s.over:
                s.over = True; s.ok('game_still_running', False, {'inn': x['hud']['inn'], 'score': [x['hud']['r1'], x['hud']['r2']]}); return False
            if x['scr'] != 's-game' and not x['playing']:
                s.wait(300); continue
            if x['active']:
                s.extra(); continue
            inn = x['hud']['inn']
            here_def = inn.endswith('말')
            if x['playing'] and not x['skip'] and not x['active'] and x['def'] == here_def and x['eb'] is not None and (x['eo'] or 0) < 3:
                if here_def == want_def: return True
                if s.on_offense and not here_def:
                    fn, s.on_offense = s.on_offense, None
                    fn(); t = time.time(); continue
                if time.time() - last_skip > 2.0:
                    s.ev("()=>skipInning()"); last_skip = time.time()
            s.wait(250)
        s.ok('ensure_half', False, {'want_def': want_def, 'st': s.st()})
        return False

    def extra(s):
        # 계획에 없던 세션(자연 도루 · 사구) — 시간 초과로 흘려보내고 기록만 남긴다
        d = s.dbg()
        if not d: return
        rec = s.session(d['kind'], {'tap': None, 'react': 300, 'open_to': 1})
        s.notes.append(f"계획 밖 세션 {d['kind']} base={d.get('base')} dec={rec.get('dec')}")

    # ── 한 미니게임 세션 ──
    def session(s, kind, plan):
        """plan: tap(bench: 'win'|'loss'|int, steal: perfect|good|miss|timeout), how(입력), shots(bool),
           ret(경기 복귀 누름), react(결과 대기 ms), intr=(동작, 'act/state' 접두어), open_to(초)"""
        rec = {'kind': kind, 'plan': {k: v for k, v in plan.items() if k != 'cb'}, 'phases': [], 'opened': False}
        how = plan.get('how') or s.inp
        d = None; t_open = time.time()
        while time.time() - t_open < plan.get('open_to', 45):
            d = s.dbg()
            if d: break
            s.wait(40)
        if not d:
            rec['why'] = 'not-opened'; rec['st'] = s.st(); return rec
        rec['opened'] = True; rec['base'] = d.get('base'); rec['adv'] = d.get('adv'); rec['arm'] = d.get('arm'); rec['spd'] = d.get('spd')
        rec['real_kind'] = d['kind']; rec['n'] = d.get('n')
        rec['batDir'] = d.get('batDir'); rec['calm'] = d.get('calm'); rec['rcalm'] = d.get('rcalm'); rec['rm'] = d.get('rm')
        rec['open_info'] = s.ev("()=>__mgv.openAt.slice(-1)[0]||null")
        rec['t_page'] = d['now']; rec['before'] = s.st()
        if kind == 'bench': rec['adv_engine'] = s.ev("()=>benchAdvantage()")
        last = None; tapped = 0; intr_done = False; zmax = 0; f2 = []; fs = []; shots = set()
        live_sent = 0; t_mark = time.time(); closed_by_intr = False
        while time.time() - t_open < 80:
            d = s.dbg()
            if not d or d.get('n') != rec['n']: break
            zmax = max(zmax, d['cam'] or 0); rec['cap'] = d['cap']
            key = f"{d['act']}/{d['state']}"
            if key != last:
                rec['phases'].append([round(time.time() - t_open, 2), key]); last = key
            if d['act'] in ('result', 'return'):
                f2.append(d['f2']); fs.append(d['fs'])
            if d['act'] == 'return' and 'ret_state' not in rec:
                rec['ret_state'] = {k: d.get(k) for k in ('bodyOn', 'hostOn', 'pe', 'badgeVis')}
            if d['act'] == 'mini' and d['state'] == 'live' and isinstance(d.get('pos'), (int, float)):
                pr = rec.setdefault('pos_rng', [d['pos'], d['pos']]); pr[0] = min(pr[0], d['pos']); pr[1] = max(pr[1], d['pos'])
            if d['act'] in ('event', 'film', 'mini', 'result'): rec.setdefault('auto_seen', set()).add(bool(d.get('auto_t')))
            if d.get('decision') and 'dec' not in rec:
                rec['dec'] = d['decision']; rec['g'] = {k: d.get(k) for k in ('win', 'perfect', 'timeout', 'delta', 'taps', 'sub', 'zone', 'rate', 'ts', 'auto', 'duration', 'pos', 'autoRes', 'plan', 'batDir', 'calm')}
                if plan.get('cb'): plan['cb'](rec)   # 판정 순간 — 다음 강제 상황을 미리 건다
            # 끼어들기
            it = plan.get('intr')
            if it and not intr_done and key.startswith(it[1]):
                intr_done = True; rec['intr_at'] = key
                if plan.get('intr_wait'): s.wait(plan['intr_wait'])
                rec['intr_t'] = s.ev("()=>performance.now()")
                closed_by_intr = s.interrupt(it[0], rec)
                if closed_by_intr: break
                continue
            # 촬영
            if plan.get('shots'):
                tag = {'event/idle': 'event', 'film/idle': 'film', 'mini/intro': 'intro'}.get(key)
                if tag and tag not in shots:
                    shots.add(tag); s.wait(380 if tag != 'intro' else 120); s.shot(f'{kind}_{tag}')
                    if tag == 'event': s.wait(500); s.shot(f'{kind}_event2')
                    continue
            # 입력
            if d['act'] == 'mini' and d['state'] == 'live':
                if plan.get('hit5') and 'hit_live' not in rec:
                    rec['hit_live'] = s.ev("()=>__mgv.hit5('#c9-mg .action')")
                tp = plan.get('tap')
                if kind == 'bench':
                    if plan.get('shots') and 'live' not in shots and tapped >= 6:
                        shots.add('live'); s.shot('bench_live')
                    want = tp == 'win' or (isinstance(tp, int) and tapped < tp)
                    if want and time.time() - t_mark >= (0.085 if tp == 'win' else 0.14):
                        s.input(how); tapped += 1; t_mark = time.time(); live_sent = tapped
                    s.wait(15); continue
                else:
                    if plan.get('shots') and 'live' not in shots:
                        shots.add('live'); s.shot('steal_live')
                    if tp in ('perfect', 'good', 'miss') and not tapped:
                        z = d['zone']; tgt = {'perfect': .5, 'good': .5 - z * .33, 'miss': .08}[tp]
                        try: hit = s.pg.wait_for_function("""([tgt])=>{ const d=C9MG.debug(); if(!d||d.state!=='live') return 'gone';
                            const ph=((performance.now()-d.liveAt)/1000*d.rate)%2, lead=d.rate*.022;
                            return (ph>=tgt-lead && ph<tgt-lead+.03)?'go':false; }""", arg=[tgt], polling='raf', timeout=6000).json_value()
                        except Exception: hit = 'late'
                        if hit == 'go':
                            s.input(how); tapped = 1
                            if plan.get('double'):   # 한 번 누름 = 한 번: 곧바로 한 번 더 눌러도 판정이 바뀌면 안 된다
                                s.wait(90); s.input(how)
                        continue
            if d['act'] == 'result' and not d.get('closing') and not d.get('autoClose'):
                if plan.get('shots') and 'result' not in shots:
                    shots.add('result'); s.wait(150); s.shot(f'{kind}_result'); s.wait(1150); s.shot(f'{kind}_react')
                else:
                    s.wait(plan.get('react', 700))
                if plan.get('ret', True):
                    if plan.get('hit5') and 'hit_ret' not in rec:
                        s.wait(300); rec['hit_ret'] = s.ev("()=>__mgv.hit5('#c9-mg .action')")
                    c = s.center('#c9-mg .action')
                    if c: s.ok(f'{kind}.return_button_hit', c['hit'], c); s.press(c['x'], c['y'], how if how in ('touch', 'mouse') else s.inp)
                    s.wait(230)
                    if plan.get('shots') and 'return' not in shots: shots.add('return'); s.shot(f'{kind}_return')
                continue
            s.wait(30)
        rec['at_close'] = s.ev("(n)=>{ const d=window.C9MG&&C9MG.debug(); const same=!!d&&d.n===n;"
                               " return {root:same, active:same, cls:same&&document.body.classList.contains('c9-mg-on'), nextOpen:!!d&&d.n!==n}; }", rec['n'])
        rec['tapped'] = tapped; rec['zmax'] = zmax
        rec['f2'] = f2; rec['fs'] = fs; rec['closed_by_intr'] = closed_by_intr
        if 'auto_seen' in rec: rec['auto_seen'] = sorted(rec['auto_seen'])
        s.wait(700)
        rec['after'] = s.st()
        rec['trans'] = s.ev("(t0)=>__mgv.trans.filter(x=>x.t>=t0-5)", rec['t_page'])
        rec['caps'] = s.ev("(t0)=>__mgv.capSince(t0)", rec['t_page'])
        return rec

    def input(s, how):
        if how in ('touch', 'mouse'):
            c = s.center('#c9-mg .action')
            if c: s.press(c['x'], c['y'], how)
        elif how == 'space':
            s.pg.keyboard.press('Space')
        elif how == 'spacehold':   # 누른 채 자동 반복(repeat) — 한 번으로 센다
            s.pg.keyboard.down('Space'); s.pg.keyboard.down('Space'); s.pg.keyboard.down('Space'); s.pg.keyboard.up('Space')

    def interrupt(s, what, rec):
        """True 면 세션이 이 동작으로 끝났다(경기 경로가 바뀜)"""
        if what == 'skipInning': s.ev("()=>skipInning()"); return False
        if what == 'skipGame': s.ev("()=>skipGame()"); return False
        if what == 'skipbtn':
            t = time.time(); s.click('#c9-mg .mg-skip', 'skipbtn.hit')
            ok = s.until("()=>{const d=C9MG.debug();return d&&d.act==='mini'}", 2.0, 20)
            rec['skipbtn_s'] = round(time.time() - t, 2); s.ok('skipbtn.enters_mini', ok, rec.get('skipbtn_s')); return False
        if what == 'auto':
            s.click('#c9-menu-toggle', 'menu.toggle_hit_during_mg'); s.wait(300)
            s.click('#auto-tactic-btn', 'menu.auto_hit_during_mg'); s.wait(200)
            if s.ev("()=>document.getElementById('s-game').classList.contains('c9-menu-open')"): s.click('#c9-menu-toggle')
            return False
        if what == 'forfeit':
            s.ev("()=>{G.autoTactic=true}")   # 시험 훅의 임시 수동이 재개 상태에 남지 않게
            s.click('#c9-menu-toggle', 'menu.toggle_hit_during_mg'); s.wait(300)
            s.click('#c9-give-up', 'menu.forfeit_hit_during_mg')
            dl = s.until("()=>{const b=document.getElementById('c9-return-box');return b&&b.open&&b.dataset.view==='quit'}", 4)
            s.ok('forfeit.quit_dialog', dl); rec['at_dialog'] = s.st()
            s.ok('forfeit.mg_closed_under_dialog', not rec['at_dialog']['root'] and not rec['at_dialog']['cls'], rec['at_dialog'])
            s.shot(f"{rec['kind']}_forfeit_dialog") if rec['plan'].get('shots_intr') else None
            s.wait(400); s.click('#c9-return-box [data-action=cancel]', 'forfeit.cancel_hit')
            okp = s.until("()=>gamePlaying&&!document.getElementById('c9-return-box')?.open", 10)
            s.ok('forfeit.resumed', okp); s.ensure_auto(); return True
        if what == 'bg':
            s.ev("()=>{G.autoTactic=true}")
            s.ev(HIDE); s.wait(900); rec['at_hidden'] = s.st()
            s.ok('bg.mg_closed_on_hide', not rec['at_hidden']['root'] and not rec['at_hidden']['pending'], rec['at_hidden'])
            s.ev(SHOW)
            dl = s.until("()=>{const b=document.getElementById('c9-return-box');return b&&b.open&&b.dataset.view==='offer'}", 6)
            s.ok('bg.offer_dialog', dl)
            s.wait(300); s.click('#c9-return-box [data-action=resume]', 'bg.resume_hit')
            okp = s.until("()=>gamePlaying&&!document.getElementById('c9-return-box')?.open", 10)
            s.ok('bg.resumed', okp); s.ensure_auto(); return True
        return False

    # ── 공통 판정 ──
    def common(s, rec, name):
        a = rec.get('after') or {}; z = rec.get('at_close') or {}
        # 닫힘은 세션이 끝난 순간에 본다(다음 강제 도루가 곧바로 새 세션을 열 수 있다)
        s.ok(f'{name}.closed', z and not z.get('root') and not z.get('active') and not z.get('cls'), z)
        if rec.get('zmax'): s.ok(f'{name}.zoom_cap', rec['zmax'] <= rec['cap'] + 1e-3, [rec['zmax'], rec['cap']])
        s.ok(f'{name}.no_old_overlay', a.get('old', 0) == 0, a.get('old'))
        dup = {k: v for k, v in (rec.get('caps') or {}).items() if v > 1 and k}
        s.ok(f'{name}.no_duplicate_caption', not dup, dup)
        # 복귀 연출이 시작되면 경기 화면 표시(c9-mg-on)가 돌아오고 루트는 누름을 통과시킨다
        rs = rec.get('ret_state')
        if rs is not None:
            s.ok(f'{name}.hud_back_in_return', not rs.get('bodyOn') and not rs.get('hostOn') and rs.get('pe') == 'none', rs)

    def check_panels(s, rec, name, want, taps=None):
        """펼친 문자중계 · 이력 — 열 때 접혔고(단추 글자 · aria 도), 연타/송구 단추와 '경기 복귀' 가 누름 5점 모두 맨 위"""
        oi = rec.get('open_info') or {}
        need = {'commentary': ['c9-commentary-open'], 'history': ['c9-history-open'], 'both': ['c9-commentary-open', 'c9-history-open']}[want]
        s.ok(f'{name}.panels_open_before', all(c in (oi.get('cls') or []) for c in need), oi.get('cls'))
        s.ok(f'{name}.panels_collapsed_on_open', not oi.get('cls2'), oi.get('cls2'))
        s.ok(f'{name}.panel_buttons_state', (oi.get('aria') or [None])[0] == 'false' and (oi.get('aria') or [0, 0])[1] == '전체 보기 ↗'
             and (oi.get('aria') or [0, 0, 0])[2] == 'false', oi.get('aria'))
        hl = rec.get('hit_live'); hr = rec.get('hit_ret')
        s.ok(f'{name}.action_hit5', bool(hl) and hl.get('all'), hl)
        s.ok(f'{name}.return_hit5', bool(hr) and hr.get('all'), hr)
        if taps is not None:
            got = (rec.get('g') or {}).get('taps')
            s.ok(f'{name}.real_taps_registered', got == taps, [taps, got])

    def check_fx(s, rec, name, mode):
        """mode 'wait': 앞 A급 장면이 끝난 뒤(상한 2초) 열린다 · 'clear': 컷신 시작에 풀카운트 컷인을 걷는다"""
        oi = rec.get('open_info') or {}; fx = s.ev("()=>__mgv.fx||null") or {}
        s.ok(f'{name}.fx_injected', fx.get('ok'), fx)
        if mode == 'wait':
            # 장면이 끝난 뒤 열림 — 또는 상한(2초)에서 열림. 상한보다 오래 붙잡지도 않는다
            gap = (oi.get('t') or 0) - (fx.get('t') or 0)
            done_first = fx.get('gone') is not None and (oi.get('t') or 0) >= fx['gone'] - 60 and not oi.get('fx') and not oi.get('fc')
            capped = 1950 <= gap <= 2700
            s.ok(f'{name}.opens_after_major_fx', fx.get('ok') and (done_first or capped) and gap <= 2700,
                 {'gap_ms': round(gap), 'scene_ms': round(fx['gone'] - fx['t']) if fx.get('gone') else None, 'open': oi, 'fx': fx})
        else:
            s.ok(f'{name}.fullcount_on_at_call', oi.get('fc') is True, oi)
            s.ok(f'{name}.fullcount_cleared_at_cutscene', oi.get('fc2') is False, oi)

    def check_helmet(s, rec, name, half_def):
        """맞은 타자 쪽 헬멧 — batDir(수비 반이닝 −1 · 공격 반이닝 1), 연타 중 그 쪽 선두가 헬멧 타자(runner_run 2장 · 반대쪽 1장)"""
        # 기준 = 열린 순간의 실제 반이닝(강제 사구가 반이닝을 넘겨 소비되면 요청한 반이닝과 다를 수 있다)
        act_def = (rec.get('before') or {}).get('def')
        want = -1 if (act_def if act_def is not None else half_def) else 1
        if act_def is not None and act_def != half_def: s.notes.append(f'{name}: 사구가 다음 반이닝에서 소비됨(def={act_def})')
        s.ok(f'{name}.bat_side', rec.get('batDir') == want, [rec.get('batDir'), want, act_def])
        if not any(p[1] == 'mini/live' for p in rec.get('phases') or []): return   # 연타 전에 끝난 판(스킵 · 중단) — 그릴 연타 프레임이 없다
        fr = s.ev("(n)=>__mgv.pf.filter(f=>f.n===n&&f.act==='mini'&&f.st==='live').map(f=>[f.b,f.r])", rec.get('n')) or []
        exp = [2, 1] if want == 1 else [1, 2]
        good = sum(1 for f in fr if list(f) == exp)
        s.ok(f'{name}.helmet_leader_side', len(fr) >= 5 and good >= .8 * len(fr), {'frames': len(fr), 'match': good, 'want_blue_red': exp, 'sample': fr[:4]})

    def check_auto(s, rec, name, switched=False):
        """자동 진행 훑기 — 연타 구간이 실제로 흐르고(게이지가 움직이고) 판정 = 자동 판정(autoRes) · 게이지 쪽과 결과가 맞다"""
        g = rec.get('g') or {}; dec = rec.get('dec') or {}
        w = s.live_wall(rec)
        s.ok(f'{name}.auto_live_ran', w is not None and w >= (0.08 if switched else 0.25), [w, rec.get('phases')])
        pr = rec.get('pos_rng') or [0, 0]
        s.ok(f'{name}.auto_gauge_moved', (pr[1] - pr[0]) > 0.04 or (g.get('taps') or 0) > 0, [pr, g.get('taps')])
        s.ok(f'{name}.auto_result_kept', g.get('autoRes') is not None and dec.get('win') == g.get('autoRes'), [g.get('autoRes'), dec])
        pos = g.get('pos')
        s.ok(f'{name}.auto_gauge_matches_result', isinstance(pos, (int, float)) and ((pos >= 0) == bool(dec.get('win'))), [pos, dec.get('win')])
        if switched:
            # 판정 중 자동 전환 — 그 순간부터 훑기가 흐른다(곧바로 결과로 건너뛰지 않는다)
            fin = next((x['t'] for x in (rec.get('trans') or []) if x['k'] == 'mini/finish'), None)
            on = s.ev("(n)=>__mgv.autoOn[n]||null", rec.get('n'))
            s.ok(f'{name}.auto_switch_sweeps', fin is not None and on is not None and fin - on >= 150, {'sweep_ms': round(fin - on) if fin and on else None})

    def live_wall(s, rec):
        tr = rec.get('trans') or []
        la = None
        for i, x in enumerate(tr):
            if x['k'] == 'mini/live': la = x.get('liveAt')
            if la and x['k'] == 'mini/finish': return (x['t'] - la) / 1000
        return None

    # ── 벤치클리어링 ──
    def open_panels(s, which):
        """펼친 문자중계 · 투구 이력 — 실제 누름(맨 위가 아니면 단추 click() 로 — 처리기는 같다). 이력 먼저: 펼친 중계가 이력 단추를 덮는다"""
        out = {}
        todo = (['history'] if which in ('history', 'both') else []) + (['commentary'] if which in ('commentary', 'both') else [])
        for w in todo:
            if s.ev("()=>!!(window.C9MG&&C9MG.active())"): out[w] = {'how': 'mg-already-open', 'open': False}; break   # 미니게임 위로 억지로 펼치지 않는다
            sel, cls = {'history': ('#c9-history-more', 'c9-history-open'), 'commentary': ('#c9-live-label button', 'c9-commentary-open')}[w]
            c = s.center(sel)
            if c and c['hit']: s.press(c['x'], c['y']); how = 'tap'
            else: s.ev("(sel)=>{ const b=document.querySelector(sel); if(b) b.click(); }", sel); how = 'click'
            s.wait(260)
            out[w] = {'how': how, 'open': s.ev(f"()=>document.getElementById('s-game').classList.contains('{cls}')")}
        if not all(v['open'] for v in out.values()): s.notes.append(f'open_panels {which}: {out}')
        return out

    def bench(s, name, tap, preset=None, manual=True, how=None, shots=False, intr=None, intr_wait=0, expect_apply=1, ret=True,
              half_def=False, panels=None, rm=False, fx=None):
        if not s.ensure_half(half_def): s.ok(f'{name}.half', False); return None
        s.ev(f"()=>{{ __mgv.manual={'true' if manual else 'false'}; }}")
        if preset is not None: s.ev(f"()=>{{ G.morale.s1={preset}; updateMoraleHUD(); }}")
        if fx: s.ev("()=>{ __mgv.fx=null; __mgv.fcAtOpen=true; }" if fx[1] == 'clear' else f"()=>{{ __mgv.fx=null; __mgv.fxBefore='{fx[0]}'; }}")
        pan = s.open_panels(panels) if panels else None
        if rm: s.ev("()=>C9Motion.set(false)")
        b0 = s.st(); m0 = b0['mor']
        s.arm('hbp_bench', 'ab')
        rec = s.session('bench', {'tap': tap, 'how': how, 'shots': shots, 'intr': intr, 'intr_wait': intr_wait, 'ret': ret, 'hit5': bool(panels)})
        rec['name'] = name; rec['m0'] = m0; rec['b0'] = b0; rec['panels'] = pan
        s.ev("()=>{ __mgv.manual=true; __mgv.fxBefore=null; __mgv.fcAtOpen=false; }")
        if rm: s.ev("()=>C9Motion.set(true)")
        if not s.ok(f'{name}.opened', rec['opened'], rec.get('why')): s.cases.append(rec); return rec
        s.ok(f'{name}.kind', rec['real_kind'] == 'bench')
        s.ok(f'{name}.adv_is_team_power', abs((rec['adv'] or 0) - (rec['adv_engine'] or 0)) < 1e-6, [rec['adv'], rec['adv_engine']])
        s.check_helmet(rec, name, half_def)
        if panels: s.check_panels(rec, name, panels, taps=tap if isinstance(tap, int) else None)
        if rm: s.ok(f'{name}.reduced_motion', rec.get('rm') and rec.get('calm') and rec.get('rcalm'), [rec.get('rm'), rec.get('calm'), rec.get('rcalm')])
        if fx: s.check_fx(rec, name, fx[1])
        if not manual and not intr: s.check_auto(rec, name)
        if intr and intr[0] == 'auto': s.check_auto(rec, name, switched=True)
        if not rec.get('closed_by_intr'):
            # 판정 뒤 반영은 한 번 · 배너 없음
            s.wait(500); a = s.st(); rec['after2'] = a
            s.ok(f'{name}.apply_once', a['apply'] - b0['apply'] == expect_apply, a['apply'] - b0['apply'])
            s.ok(f'{name}.no_banner', a['banner'] == b0['banner'], a['banner'] - b0['banner'])
            dec = rec.get('dec') or {}
            if expect_apply == 1 and 'win' in dec:
                n, sub = sub_for(m0, dec['win'])
                s.ok(f'{name}.morale_step', a['mor'] == n, [m0, dec['win'], a['mor']])
                if dec.get('shown'): s.ok(f'{name}.sub_copy', (rec['g'] or {}).get('sub') == sub, [(rec['g'] or {}).get('sub'), sub])
                want_badge = '' if n == 0 else (f'+{n}' if n > 0 else f'-{-n}')
                s.ok(f'{name}.hud_badge', (not a['badgeOn']) if n == 0 else (a['badgeOn'] and want_badge in a['badge']), [n, a['badge'], a['badgeOn']])
                if dec.get('shown') and ret:
                    s.ok(f'{name}.return_caption_once', (rec.get('caps') or {}).get('1루 출루', 0) == 1, rec.get('caps'))
            if tap == 'win' and not intr: s.ok(f'{name}.won_by_taps', dec.get('win') is True, dec)
            if tap == 'loss' and not intr: s.ok(f'{name}.lost_without_taps', dec.get('win') is False, dec)
            if isinstance(tap, int) and not intr:
                got = (rec['g'] or {}).get('taps')
                s.ok(f'{name}.one_press_one_count', got == tap, [how or s.inp, tap, got])
        s.common(rec, name)
        s.ok(f'{name}.no_errors', rec['after']['err'] == 0 and not rec['after']['errbox'], [rec['after']['err'], rec['after']['errbox']])
        s.cases.append(rec)
        print(f"  {name}: phases={[p[1] for p in rec['phases']]} dec={rec.get('dec')} m0={m0}->{s.st()['mor']} {round(time.time()-s.t0,1)}s", flush=True)
        return rec

    # ── 도루 저지 일정 ──
    def steal_plan(s, cases, speed_of=lambda c: 2, shots_first=False, budget=600):
        """cases: [(fb, mode, extra)] — extra: {'intr':(동작, 단계), 'manual':False, 'double':True, 'name':...}
           판정 순간 다음 강제 상황(도루 또는 안타)을 미리 건다 — 다음 턴이 자연 타석으로 흐르지 않게."""
        rem = [dict(fb=fb, mode=m, extra=(e or {}), tries=0) for fb, m, e in cases]
        st8 = {'first': True, 'pending': None}
        STEAL = {1: 'steal2', 2: 'steal3', 3: 'homesteal'}; HIT = {1: 'single', 2: 'double', 3: 'triple'}

        def pick(bb, outs, pool):
            f = [c for c in pool if bb[c['fb'] - 1] and (c['fb'] == 3 or not bb[c['fb']])]
            if outs == 2: f = [c for c in f if c['mode'] in ('perfect', 'good')] or f
            return f[0] if f else None

        def plan_next(bb, outs, pool):
            # 다음 강제 상황 — ('steal', c) · ('hit', c, 안타) · ('hr', None)
            if not pool: return None
            c = pick(bb, outs, pool)
            if c: return ('steal', c)
            if any(bb): return ('hr', None)
            need = {1: 0, 2: 0, 3: 0}
            for q in pool: need[q['fb']] += 1
            fb = max(need, key=lambda k: (need[k], -k))
            return ('hit', pick([fb == 1, fb == 2, fb == 3], outs, pool), HIT[fb])

        def arm_plan(pl):
            if not pl: return
            if pl[0] == 'steal':
                s.set_speed(speed_of(pl[1])); s.arm(STEAL[pl[1]['fb']], 'tactic')
            elif pl[0] == 'hit':
                s.set_speed(speed_of(pl[1])); s.arm(pl[2], 'ab')
            else: s.arm('hr', 'ab')
            st8['pending'] = pl

        def on_decide(rec, c):
            # 판정 직후: 엔진의 루는 이미 바뀌었다. 3아웃이면 걸지 않는다
            dec = rec.get('dec') or {}; x = s.st()
            outs = (x['eo'] or 0) + (1 if dec.get('win') else 0)
            if outs >= 3 or not x['eb']: return
            exp = {'perfect': (True, True, False), 'good': (True, False, False), 'miss': (False, False, False), 'timeout': (False, False, True)}[c['mode']]
            done = (dec.get('win'), bool(dec.get('perfect')), bool(dec.get('timeout'))) == exp or c['tries'] + 1 >= 3
            pool = [q for q in rem if not (q is c and done) and q['extra'].get('manual', True) and not q['extra'].get('intr')]
            if len(pool) != len([q for q in rem if not (q is c and done)]): return   # 특수 사례가 남으면 미리 걸지 않는다
            arm_plan(plan_next(x['eb'], outs, pool))

        def run_case(c, armed):
            ex = c['extra']; man = ex.get('manual', True)
            name = ex.get('name') or f"steal{c['fb']}_{c['mode']}"
            s.ev(f"()=>{{ __mgv.manual={'true' if man else 'false'}; }}")
            if ex.get('rm'): s.ev("()=>C9Motion.set(false)")
            if ex.get('fx'): s.ev("()=>{ __mgv.fx=null; __mgv.fcAtOpen=true; }" if ex['fx'][1] == 'clear' else f"()=>{{ __mgv.fx=null; __mgv.fxBefore='{ex['fx'][0]}'; }}")
            if ex.get('panels'): s.open_panels(ex['panels'])
            b0 = s.st()
            if not armed:
                s.set_speed(speed_of(c)); s.arm(STEAL[c['fb']], 'tactic')
            if not man:
                ok = s.until(f"()=>__mgv.steals.length>{b0['steals']}", 40)
                s.wait(400); a = s.st()
                opened = s.ev(f"()=>__mgv.trans.some(x=>x.t>{b0['now']}&&x.k.startsWith('event'))")
                s.ok(f'{name}.auto_no_minigame', ok and not opened and a['anim'] == b0['anim'] + 1,
                     {'anim': a['anim'] - b0['anim'], 'opened': opened, 'steal': s.ev("()=>__mgv.steals.slice(-1)[0]")})
                s.ev("()=>{ __mgv.manual=true; }")
                rem.remove(c); return
            plan = {'tap': c['mode'] if c['mode'] != 'timeout' else None, 'shots': shots_first and st8['first'], 'intr': ex.get('intr'),
                    'intr_wait': ex.get('intr_wait', 0), 'double': ex.get('double'), 'react': ex.get('react', 600), 'open_to': 30,
                    'cb': (lambda rec: on_decide(rec, c)) if not (ex.get('intr') or ex.get('solo')) else None, 'hit5': bool(ex.get('panels'))}
            s.ev("()=>{ __mgv.lbRef=window._liveBases; }")
            rec = s.session('steal', plan)
            rec['name'] = name; rec['case'] = [c['fb'], c['mode']]
            s.ev("()=>{ __mgv.manual=true; __mgv.fxBefore=null; __mgv.fcAtOpen=false; }")
            if ex.get('rm'): s.ev("()=>C9Motion.set(true)")
            raced = False
            if rec['opened'] and rec['base'] == c['fb']:
                if ex.get('panels'):
                    need = {'commentary': ['c9-commentary-open'], 'history': ['c9-history-open'], 'both': ['c9-commentary-open', 'c9-history-open']}[ex['panels']]
                    if all(cl in ((rec.get('open_info') or {}).get('cls') or []) for cl in need) or c['tries'] >= 2:
                        s.check_panels(rec, name, ex['panels'])
                        s.ok(f'{name}.real_tap_registered', (rec.get('dec') or {}).get('timeout') is False, rec.get('dec'))
                    else:   # 다 펼치기 전에 자연 도루로 열렸다 — 이 판은 패널 판정에 쓰지 않고 다시
                        raced = True; s.notes.append(f"{name}: 패널을 다 펼치기 전에 도루 저지가 열림 {(rec.get('open_info') or {}).get('cls')} — 다시")
                if ex.get('rm'): s.ok(f'{name}.reduced_motion', rec.get('rm') and rec.get('calm') and rec.get('rcalm'), [rec.get('rm'), rec.get('calm'), rec.get('rcalm')])
                if ex.get('fx'): s.check_fx(rec, name, ex['fx'][1])
            c['tries'] += 1
            if rec['opened']: st8['first'] = False
            if not rec['opened']:
                s.ok(f'{name}.opened', False, rec.get('why')); s.cases.append(rec)
                if c['tries'] >= 2: rem.remove(c)
                s.ev("()=>{MASTER.armed=null}"); st8['pending'] = None
                return
            if rec['base'] != c['fb']:
                s.notes.append(f"{name}: 다른 루 세션(base={rec['base']}) — 자연 도루로 보고 다시"); s.cases.append(rec); return
            good = s.check_steal(rec, c)
            s.cases.append(rec)
            if (good or c['tries'] >= 3 or ex.get('intr')) and c in rem and not raced: rem.remove(c)

        t = time.time()
        while rem and time.time() - t < budget:
            pl = st8['pending']
            if pl and pl[0] == 'steal' and pl[1] in rem:
                st8['pending'] = None; run_case(pl[1], True); continue
            if pl and pl[0] in ('hit', 'hr'):
                if not s.until("()=>!MASTER.armed||(window.C9MG&&C9MG.active())", 40) or s.st()['active']:
                    if s.st()['active']: s.extra()
                    else: s.ev("()=>{MASTER.armed=null}"); st8['pending'] = None
                    continue
                st8['pending'] = None
                if pl[0] == 'hr':
                    s.until("()=>{const b=window._liveBases;return b&&!b[0]&&!b[1]&&!b[2]}", 30); s.wait(300); continue
                if pl[1] in rem: run_case(pl[1], False)   # 안타가 소비됐다 — 바로 도루를 건다(다음 턴이 집어 간다)
                continue
            st8['pending'] = None
            if not s.ensure_half(True): break
            x = s.st()
            if x['armed']:
                if not s.until("()=>!MASTER.armed", 30): s.ev("()=>{MASTER.armed=null}")
                continue
            nx = plan_next(x['eb'], x['eo'] or 0, rem)
            if nx and nx[0] == 'steal': run_case(nx[1], False)
            else: arm_plan(nx)
        if rem: s.ok('steal_plan.all_cases_ran', False, [[c['fb'], c['mode']] for c in rem])

    def check_steal(s, rec, c):
        name = rec['name']; fb = c['fb']; mode = c['mode']; b0 = rec['before']
        dec = rec.get('dec') or {}; it = (rec['plan'].get('intr') or [None])[0]
        s.ok(f'{name}.kind', rec['real_kind'] == 'steal')
        sa = s.ev("()=>__mgv.sargs.slice(-1)[0]")
        s.ok(f'{name}.real_data', sa and abs((rec['arm'] or 0) - (sa['battery'] if isinstance(sa['battery'], (int, float)) else 60)) < 1e-6
             and abs((rec['spd'] or 0) - (sa['spd'] if isinstance(sa['spd'], (int, float)) else 55)) < 1e-6, [rec['arm'], rec['spd'], sa])
        if it in ('forfeit', 'bg') and 'dec' not in rec:
            # 판정 전 중단 — 도루는 반영되지 않는다. 재개된 경기의 첫 턴 상태가 열 때와 같아야 한다
            s.until("()=>window._liveBases&&window._liveBases!==__mgv.lbRef&&gamePlaying", 15); a = s.st()
            s.ok(f'{name}.no_commit_before_judgement', a['eb'] == b0['eb'] and (a['eo'] or 0) == (b0['eo'] or 0) and a['hud']['r2'] == b0['hud']['r2'],
                 {'before': [b0['eb'], b0['eo'], b0['hud']['r2']], 'after': [a['eb'], a['eo'], a['hud']['r2']]})
            s.common(rec, name); return True
        if it == 'auto':
            st_ = s.ev("()=>__mgv.steals.slice(-1)[0]")
            s.ok(f'{name}.auto_switch_resolves', st_ and not st_['isMg'] and st_['runs'] is not None, st_)
            a = s.st()
            s.ok(f'{name}.auto_switch_old_anim_once', a['anim'] - b0['anim'] == 1, a['anim'] - b0['anim'])
            s.common(rec, name); return True
        if it == 'skipGame':
            okr = s.until("()=>!gamePlaying", 30)
            a = s.st(); s.ok(f'{name}.skipgame_ends', okr and not a['root'] and not a['pending'], a)
            s.common(rec, name); return True
        win = dec.get('win')
        if it in ('forfeit', 'bg'):
            # 판정 뒤 중단 — 반영은 판정 순간 저장됐다. 재개 상태 = 판정 반영 뒤(한 번)
            st_ = s.ev("()=>__mgv.steals.slice(-1)[0]"); runs_exp = 1 if (fb == 3 and win is False) else 0
            s.ok(f'{name}.engine_follows_judgement', st_ and st_['isMg'] and st_['outed'] == bool(win) and st_['runs'] == runs_exp, [dec, st_])
            ok_ = s.until("()=>window._liveBases&&window._liveBases!==__mgv.lbRef&&gamePlaying", 15); x = s.st()
            o0 = b0['eo'] or 0; eb = list(b0['eb']); eb[fb - 1] = False
            if not win and fb < 3: eb[fb] = True
            ended = bool(win) and o0 == 2
            s.ok(f'{name}.resume_keeps_judgement', bool(ok_) and (ended or (x['eb'] == eb and (x['eo'] or 0) == o0 + (1 if win else 0))) and x['hud']['r2'] - b0['hud']['r2'] == runs_exp,
                 {'want': [eb, o0 + (1 if win else 0), runs_exp], 'got': [x['eb'], x['eo'], x['hud']['r2'] - b0['hud']['r2']]})
            s.common(rec, name); return True
        expect = {'perfect': (True, True, False), 'good': (True, False, False), 'miss': (False, False, False), 'timeout': (False, False, True)}[mode]
        timing_ok = (win, bool(dec.get('perfect')), bool(dec.get('timeout'))) == expect
        if not timing_ok:
            s.notes.append(f"{name}: 입력 시점이 목표 구간을 벗어남 dec={dec} — 다시 시도")
        # 엔진 반영(판정대로, 한 번)
        st_ = s.ev("()=>__mgv.steals.slice(-1)[0]")
        runs_exp = 1 if (fb == 3 and win is False) else 0
        res = 'timeout' if dec.get('timeout') else 'perfect' if dec.get('perfect') else 'good' if win else 'miss'
        s.ok(f'{name}.engine_follows_judgement', st_ and st_['isMg'] and st_['outed'] == bool(win) and st_['runs'] == runs_exp and st_['mg'] == res, [dec, st_])
        a = rec.get('after') or {}
        post = s.ev(f"()=>__mgv.post.filter(p=>p.t>{rec['t_page']}).slice(-1)[0]")
        o0 = b0['eo'] or 0
        ended = bool(win) and o0 == 2
        if ended:
            s.ok(f'{name}.third_out_ends_half', post and (post['o'] == 3 or post['inn'] != b0['hud']['inn'] or a['hud']['inn'] != b0['hud']['inn']), [post, a.get('hud')])
        else:
            eb = list(b0['eb']); eb[fb - 1] = False
            if not win and fb < 3: eb[fb] = True
            s.ok(f'{name}.bases_outs_once', post and post['b'] == eb and post['o'] == o0 + (1 if win else 0), {'want': [eb, o0 + (1 if win else 0)], 'post': post})
        s.ok(f'{name}.runs_once', post and post['r2'] - b0['hud']['r2'] == runs_exp, [b0['hud']['r2'], post and post['r2'], runs_exp])
        s.ok(f'{name}.no_field_replay', a.get('anim') == b0['anim'], [b0['anim'], a.get('anim')])
        cap = '견제 아웃!' if win else ('홈스틸!' if fb == 3 else f'{fb + 1}루 도루!')
        s.ok(f'{name}.return_caption_once', (rec.get('caps') or {}).get(cap, 0) == 1, [cap, rec.get('caps')])
        # 세이프 직후 2루수 · 유격수 연속성
        for nm, L in (('2b', rec['f2']), ('ss', rec['fs'])):
            pts = [p for p in L if p]
            if len(pts) >= 2:
                stepmax = max(((pts[i][0] - pts[i - 1][0]) ** 2 + (pts[i][1] - pts[i - 1][1]) ** 2) ** .5 for i in range(1, len(pts)))
                span = max(((p[0] - pts[0][0]) ** 2 + (p[1] - pts[0][1]) ** 2) ** .5 for p in pts)
                s.ok(f'{name}.{nm}_continuity', stepmax <= 2.5 and span <= 6.0, [round(stepmax, 2), round(span, 2), len(pts)])
        sp = b0['speed']
        s.ok(f'{name}.timeline_rate', abs(((rec['g'] or {}).get('ts') or 0) - min(max(sp, 1), 2)) < 1e-6, [sp, (rec['g'] or {}).get('ts')])
        if dec.get('timeout'):
            w = s.live_wall(rec)
            s.ok(f'{name}.input_window_wallclock', w is not None and 3.70 <= w <= 3.98, [w, sp])
        if rec['plan'].get('double'):
            s.ok(f'{name}.second_press_ignored', st_ and st_['mg'] == res, [dec, st_])
        s.common(rec, name)
        s.ok(f'{name}.no_errors', a.get('err', 0) == 0 and not a.get('errbox'), [a.get('err'), a.get('errbox')])
        print(f"  {name}: dec={dec} post={post and [post['b'], post['o'], post['r2']]} {round(time.time()-s.t0,1)}s", flush=True)
        return timing_ok


def d1_offense(r):
    """D1: 스킵 중 사구 → 벤치클리어링이 '패배'로 고정되지 않고 자동 판정 식을 탄다(식을 참으로 고정해 확인)"""
    b0 = r.st()
    r.ev("()=>{ __mgv.forceRoll=true; }")
    # 스킵한 반이닝에 자연 사구 벤치클리어링이 더 날 수 있다(12/24 한 번 — 사기 반영 2건 · 40ms 간격) → 벤치 '사건' 수와 반영 수를 맞춰 본다
    r.ev("()=>{ if(!window.__d1n){ const o=window.benchClearRoll; window.benchClearRoll=function(){ const v=o.apply(this,arguments); if(v) window.__d1n.n++; return v; }; window.__d1n={n:0}; } window.__d1n.n=0; }")
    r.arm('hbp_bench', 'ab'); r.ev("()=>skipInning()")
    ok = r.until("()=>!MASTER.armed && !inningSkip", 90)
    r.wait(300)
    ap = r.ev(f"()=>__mgv.apply.slice({b0['apply']})")
    r.ev("()=>{ delete __mgv.forceRoll; }")
    nb = r.ev("()=>window.__d1n.n")
    r.ok('D1.skip_hbp_uses_auto_formula', ok and len(ap) >= 1 and len(ap) == nb and all(a['win'] is True for a in ap), {'apply': ap, 'bench_events': nb})


def manual_seq(r):
    """M(390): 반이닝 내내 수동 — 훅은 자동/수동을 건드리지 않는다(__mgv.manual=false). 수동 전환은 메뉴 실제 누름.
       선택창(투구 · 작전 · 노림)을 실제 누름으로 쓰고, 그 사이 벤치클리어링 · 도루 저지를 열어
       _pendingSkipResolve 인계(미니게임이 쥐었다가 놓고 → 다음 선택창이 쥔다)와 경기 진행을 본다."""
    r.set_speed(1)
    def mode(manual):
        if r.ev("()=>!G.autoTactic") == manual: return True
        r.click('#c9-menu-toggle'); r.wait(320); r.click('#auto-tactic-btn'); r.wait(220)
        if r.ev("()=>document.getElementById('s-game').classList.contains('c9-menu-open')"): r.click('#c9-menu-toggle'); r.wait(260)
        return r.ev("()=>!G.autoTactic") == manual

    def panels(n=0, until_mg=False, to=70):
        """선택창 실제 누름 n 번(until_mg 면 미니게임이 열릴 때까지). 눌림 = _pendingSkipResolve 가 바뀜"""
        got = []; t = time.time()
        while time.time() - t < to and (until_mg or len(got) < n):
            if r.dbg(): return got, True
            x = r.st()
            if x['scr'] != 's-game': return got, False
            p = r.ev("()=>{ const q=__mgv.panel(); if(q&&q.x!=null) __mgv.pp=_pendingSkipResolve; return q; }")
            if p and p.get('x') is None and not got: r.notes.append(f"M: 선택창이 보이나 맨 위 단추가 없다 {p} {x['hud']['inn']}")
            if p and p.get('x') is not None:
                r.press(p['x'], p['y'])
                ok = r.until("()=>_pendingSkipResolve!==__mgv.pp", 3.0, 30)
                got.append({'kind': p['kind'], 'pending': p['pending'], 'ok': bool(ok), 'label': p.get('label'), 'inn': x['hud']['inn']})
                r.wait(120); continue
            r.wait(80)
        return got, bool(r.dbg())

    def mg(kind, tap, tag):
        """열린 미니게임 한 판(실제 누름) — 열 때 쥔 resolver 를 기억했다가 닫힌 뒤 놓았는지 본다"""
        r.ev("()=>{ __mgv.pmg=_pendingSkipResolve; }")
        held = r.ev("()=>{ const p=document.getElementById('tactic-panel'); return {pend:!!_pendingSkipResolve,"
                    " panel:!!p&&!p.classList.contains('hidden')&&!p.classList.contains('locked')}; }")
        d = r.dbg() or {}
        if d.get('kind') != kind: r.notes.append(f"M.{tag}: 먼저 열린 세션 {d.get('kind')} — 그대로 진행")
        rec = r.session(d.get('kind') or kind, {'tap': tap, 'react': 600})
        rec['name'] = f'M_{tag}'; r.cases.append(rec)
        r.ok(f'M.{tag}.held_by_minigame', held['pend'] and not held['panel'], held)
        r.ok(f'M.{tag}.released_after', r.ev("()=>_pendingSkipResolve!==__mgv.pmg||!_pendingSkipResolve"), None)
        r.ok(f'M.{tag}.stayed_manual', r.ev("()=>!G.autoTactic") and rec.get('auto_seen') == [False], rec.get('auto_seen'))
        r.common(rec, f'M.{tag}')
        return rec

    def after(tag, n=2):
        got, opened = panels(n)
        extra = 0
        while opened and extra < 2:   # 사이에 저절로 열린 도루 저지(주자 있음) — 한 판 치르고 이어 누른다
            extra += 1; mg((r.dbg() or {}).get('kind'), 'perfect', f'{tag}_extra{extra}')
            g2, opened = panels(n - len(got)); got += g2
        r.ok(f'M.{tag}.panels_real_taps', len(got) >= n and all(g['ok'] and g['pending'] for g in got), got)
        return got

    r.ev("()=>{ __mgv.manual=false; }")
    try:
        # ── 유저 수비 반이닝: 투구 선택 ──
        if not r.ensure_half(True): return
        r.ok('M.def.manual_by_menu', mode(True))
        after('def_pre', 1)
        for k in range(2):   # 사구는 이번 수비 반이닝 안에서 — 반이닝이 끝났으면 다음 수비 반이닝에서 건다
            x = r.st()
            if x['hud']['inn'].endswith('말') and x['def'] and not x['skip'] and (x['eo'] or 0) < 3: break
            r.notes.append(f"M.def: 사구 전에 반이닝이 바뀜 {x['hud']['inn']} — 다시 맞춤")
            if not r.ensure_half(True): break
        r.arm('hbp_bench', 'ab')
        got, opened = panels(until_mg=True)
        r.ok('M.def.bench_opened_from_pitch', opened and (r.dbg() or {}).get('kind') == 'bench', [got[-3:], r.dbg()])
        if opened:
            rec = mg('bench', 'win', 'def_bench')
            r.check_helmet(rec, 'M.def_bench', True)   # 맞은 타자 쪽 = 열린 순간의 실제 반이닝
            r.ok('M.def_bench.won_by_real_taps', (rec.get('dec') or {}).get('win') is True, rec.get('dec'))
        after('def_after_bench', 1)
        def runner_ready():
            x = r.st(); bb = x['eb'] or [False] * 3
            return x['hud']['inn'].endswith('말') and x['def'] and not x['skip'] and (x['eo'] or 0) < 3 and any(bb), bb
        ok_, bb = runner_ready()
        for k in range(2):   # 그사이 반이닝이 끝났으면 다음 수비 반이닝에서 안타로 주자를 세운다(선택창은 계속 실제 누름)
            if ok_: break
            r.notes.append(f"M.def: 도루 전에 반이닝/주자가 바뀜 {bb} {r.st()['hud']['inn']} — 다시 세움")
            if not r.ensure_half(True): break
            r.arm('single', 'ab')
            for j in range(10):
                g2, op = panels(1, to=25)
                if op: mg((r.dbg() or {}).get('kind'), 'perfect', f'def_setup_extra{k}{j}')
                ok_, bb = runner_ready()
                if ok_: break
        sid = 'steal2' if bb[0] and not bb[1] else 'steal3' if bb[1] and not bb[2] else 'homesteal' if bb[2] else None
        if sid:
            r.arm(sid, 'tactic')
            got, opened = panels(until_mg=True, to=40)
            r.ok('M.def.steal_opened', opened and (r.dbg() or {}).get('kind') == 'steal', [sid, got[-3:]])
            if opened:
                rec = mg('steal', 'perfect', 'def_steal')
                st_ = r.ev("()=>__mgv.steals.slice(-1)[0]")
                r.ok('M.def_steal.engine_applied', st_ and st_['isMg'] and st_['outed'] == bool((rec.get('dec') or {}).get('win')), [rec.get('dec'), st_])
        else:
            r.ok('M.def.steal_opened', False, {'bases': bb, 'why': '주자 없음'})
        after('def_after_steal')
        # 선택창이 열린 채 이닝 스킵 — 미니게임 뒤에도 스킵이 그 선택창을 기본값으로 닫고 반이닝이 넘어간다
        inn0 = r.st()['hud']['inn']
        p = r.until("()=>{ const q=__mgv.panel(); return q&&q.x!=null }", 20)
        if p:
            r.ev("()=>{ __mgv.pp=_pendingSkipResolve; skipInning(); }")
            okp = r.until("()=>_pendingSkipResolve!==__mgv.pp", 5)
            oki = r.until(f"()=>{{ const h=document.getElementById('hud-inn'); return h&&h.textContent.trim()!=={json.dumps(inn0)} }}", 40)
            r.ok('M.def.skip_resolves_panel', bool(okp) and bool(oki), [inn0, r.st()['hud']['inn']])
        # ── 유저 공격 반이닝: 작전 · 노림 ──
        reached = None
        for k in range(3):   # 공격 반이닝의 첫 선택창(작전 · 노림)을 확인하고 시작한다 — 투구 선택창이면 수비 반이닝이다
            if not r.ensure_half(False): return
            q = r.until("()=>{ const q=__mgv.panel(); return q&&q.x!=null?q.kind:null }", 40)
            if q in ('tactic', 'guess'): reached = r.st()['hud']['inn']; break
            r.notes.append(f"M.off: 공격 반이닝 선택창 대신 {q} ({r.st()['hud']['inn']}) — 다시 맞춤")
        r.ok('M.off.reached_offense_panel', reached is not None, reached)
        r.ok('M.off.still_manual', r.ev("()=>!G.autoTactic"))
        after('off_pre')
        r.arm('hbp_bench', 'ab')
        got, opened = panels(until_mg=True)
        r.ok('M.off.bench_opened_from_panel', opened and (r.dbg() or {}).get('kind') == 'bench', [got[-3:], r.dbg()])
        if opened:
            rec = mg('bench', 'win', 'off_bench')
            r.check_helmet(rec, 'M.off_bench', False)
        got = after('off_after_bench')
        r.ok('M.off.kinds_seen', any(g['kind'] in ('tactic', 'guess') for g in got), [g['kind'] for g in got])
    finally:
        mode(False)
        r.ev("()=>{ __mgv.manual=true; if(!G.autoTactic) toggleAutoTactic(); }")
        r.ok('M.no_errors', r.st()['err'] == 0 and not r.st()['errbox'], [r.st()['err'], r.st()['errbox']])


def profile_panels(r):
    """375x667 · 390x844 — 펼친 문자중계 · 이력 위로 미니게임"""
    r.set_speed(1)
    r.bench('P1_commentary_open', 6, preset=0, panels='commentary')
    r.bench('P2_both_open', 6, preset=0, panels='both', half_def=True)
    r.steal_plan([(1, 'perfect', {'panels': 'both', 'solo': True, 'name': 'P3_steal_both_open'})], speed_of=lambda c: 1)


def profile_v2(r):
    """390 둘째 경기 — v266 보완 사례(수비 반이닝 벤치 · 펼친 패널 · 동작 줄이기 · A급 장면 뒤 · 풀카운트 컷인 · 실제 수동 경기)"""
    r.set_speed(1)
    r.bench('B6_defense_half', 'win', preset=0, half_def=True)
    r.bench('B7_panels_both', 6, preset=0, panels='both')
    r.bench('B8_reduced_motion', 'win', preset=0, rm=True)
    r.bench('B9_after_major_fx', 'win', preset=0, fx=('homerun', 'wait'))
    r.bench('B10_fullcount_cleared', 'loss', preset=0, fx=('fullcount', 'clear'))
    r.steal_plan([(1, 'perfect', {'panels': 'both', 'solo': True, 'name': 'S9_panels_both'})], speed_of=lambda c: 1)
    r.steal_plan([(1, 'miss', {'rm': True, 'solo': True, 'name': 'S10_reduced_motion'})], speed_of=lambda c: 1)
    r.steal_plan([(1, 'miss', {'fx': ('homerun', 'wait'), 'solo': True, 'name': 'S11_after_major_fx'})], speed_of=lambda c: 1)
    manual_seq(r)


def profile_full(r):
    r.set_speed(1)
    r.bench('B1_win_touchcount', 'win', preset=0, shots=True)
    r.bench('B2_cap_plus2', 'win', preset=2)
    r.bench('B3_cap_minus2', 'loss', preset=-2)
    r.bench('B4_count8', 8, preset=0)
    r.bench('B5_auto_mode', None, preset=0, manual=False)
    r.bench('I1_skip_button', 'win', preset=0, intr=('skipbtn', 'event'))
    r.bench('I1b_auto_toggle_live', 'win', preset=0, intr=('auto', 'mini/live'), intr_wait=900)
    rec = r.bench('I2_forfeit_cancel_after_judgement', None, preset=0, intr=('forfeit', 'result'), intr_wait=400)
    if rec and rec.get('opened'):
        r.wait(1200); x = r.st(); b0 = rec['b0']; dec = rec.get('dec') or {}
        r.ok('I2.judgement_kept_after_resume', 'win' in dec and x['mor'] == sub_for(b0['mor'], dec['win'])[0], [b0['mor'], dec, x['mor']])
        r.ok('I2.apply_once_total', x['apply'] - b0['apply'] == 1, x['apply'] - b0['apply'])
    rec = r.bench('I3_background_before_judgement', 3, preset=0, intr=('bg', 'mini/live'), intr_wait=400)
    if rec and rec.get('opened'):
        r.wait(1500); x = r.st(); b0 = rec['b0']
        r.ok('I3.no_decision_before_bg', 'dec' not in rec, rec.get('dec'))
        r.ok('I3.resume_applies_once', x['apply'] - b0['apply'] == 1 and abs(x['mor'] - b0['mor']) == 1, [x['apply'] - b0['apply'], b0['mor'], x['mor']])
    rec = r.bench('I4_skipinning_in_cutscene', None, preset=0, intr=('skipInning', 'event'), intr_wait=300)
    if rec and rec.get('opened'):
        x = r.st(); b0 = rec['b0']
        r.ok('I4.apply_once_no_banner', x['apply'] - b0['apply'] == 1 and x['banner'] == b0['banner'], [x['apply'] - b0['apply'], x['banner'] - b0['banner']])
    # 도루 저지 3루 × 4판정 — 2배속(1루 완벽은 1배속 · 촬영, 시간 초과는 3배속 = 타임라인 2배 · 입력 창은 실제 3.8초)
    r.on_offense = lambda: d1_offense(r)
    cases = [(1, 'perfect', {}), (1, 'miss', {}), (2, 'timeout', {}), (3, 'good', {}), (3, 'perfect', {}),
             (1, 'good', {'double': True}), (1, 'timeout', {}), (2, 'miss', {}), (3, 'timeout', {}), (2, 'perfect', {}), (3, 'miss', {}), (2, 'good', {})]
    r.steal_plan(cases, speed_of=lambda c: 3 if c['mode'] == 'timeout' else (1 if c['fb'] == 1 and c['mode'] == 'perfect' else 2), shots_first=True)
    if r.on_offense: r.ok('D1.ran', False, '공격 반이닝을 만나지 못했다')
    r.set_speed(1)
    r.steal_plan([(1, 'perfect', {'manual': False, 'name': 'S_auto_mode'})])
    r.steal_plan([(1, 'timeout', {'intr': ('auto', 'mini/intro'), 'name': 'I5_auto_toggle_before_judgement'})])
    r.steal_plan([(1, 'timeout', {'intr': ('forfeit', 'mini/live'), 'intr_wait': 500, 'name': 'I6_forfeit_cancel_before_judgement'})])
    r.steal_plan([(1, 'perfect', {'intr': ('bg', 'result'), 'intr_wait': 300, 'name': 'I7_background_after_judgement'})])
    r.steal_plan([(1, 'timeout', {'intr': ('skipGame', 'film'), 'intr_wait': 300, 'name': 'I8_skipgame_in_film'})])


def profile_short(r):
    r.set_speed(1)
    how = {'touch': 'touch', 'mouse': 'mouse'}[r.inp]
    r.bench('B1_win', 'win', preset=0, shots=True)
    r.bench('B_count10', 10, preset=0, how=how)
    r.bench('B_def_half', 'win', preset=0, half_def=True)
    if r.size == '1440x900':
        r.bench('B_count_space', 7, preset=0, how='space')
        r.bench('B_count_spacehold', 4, preset=0, how='spacehold')
    r.steal_plan([(1, 'perfect', {}), (1, 'miss', {}), (2, 'miss', {}), (3, 'miss', {})],
                 speed_of=lambda c: 1 if c['mode'] == 'perfect' else 2, shots_first=True)


def run_size(size, profile, url, shots, port):
    W, H, inp = SIZES[size]
    out = {'size': size, 'profile': profile}
    t0 = time.time()
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=find_chrome(), args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
        mob = inp == 'touch'
        ctx = br.new_context(viewport={'width': W, 'height': H}, device_scale_factor=2 if mob else 1, is_mobile=mob, has_touch=mob)
        pg = ctx.new_page(); errs = []; cons = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: cons.append(m.text) if m.type == 'error' else None)
        pg.goto(url, wait_until='load')
        r = Run(pg, size, inp, os.path.join(shots, size) if shots else None)
        try:
            if not r.ev("()=>typeof C9MG!=='undefined'&&typeof C9MG.debug==='function'"):
                raise RuntimeError('서빙된 판에 C9MG 가 없다 — 다른 판이 포트를 쥐었다')
            r.ev(BOOT); r.wait(800)
            r.ev(START); r.wait(2500)
            r.ok('hook', r.ev(HOOK) == 'ok')
            {'full': profile_full, 'short': profile_short, 'v2': profile_v2, 'panels': profile_panels, 'manual': manual_seq}[profile](r)
        except Exception as e:
            r.ok('exception', False, traceback.format_exc()[-1500:])
        r.ok('page_errors', not errs, errs[:6])
        bad = [c for c in cons if 'favicon' not in c]
        r.ok('console_errors', not bad, bad[:6])
        br.close()
    out['checks'] = r.checks; out['notes'] = r.notes
    out['cases'] = [{k: v for k, v in c.items() if k not in ('trans', 'f2', 'fs', 'before', 'after', 'b0', 'after2')} for c in r.cases]
    out['fail'] = [c for c in r.checks if not c['ok']]
    out['secs'] = round(time.time() - t0, 1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--url'); ap.add_argument('--port', type=int, default=8973)
    ap.add_argument('--size', default='390x844'); ap.add_argument('--profile', default='auto')
    ap.add_argument('--shots'); ap.add_argument('--out')
    a = ap.parse_args()
    assert 8970 <= a.port <= 8979, '포트는 8970-8979 만'
    srv = None
    url = a.url
    if not url:
        srv = serve(ROOT, a.port); url = f'http://127.0.0.1:{a.port}/game.html'
    res = []
    AUTO = {'390x844': 'full,v2', '375x667': 'panels'}
    for size in a.size.split(','):
        profs = a.profile if a.profile != 'auto' else AUTO.get(size, 'short')
        for prof in profs.split(','):   # 판마다 새 브라우저 · 새 경기
            print(f'== {size} ({prof})', flush=True)
            o = run_size(size, prof, url, a.shots, a.port)
            n = len(o['checks']); f = len(o['fail'])
            print(f"== {size} ({prof}): {n - f}/{n} 통과 · {o['secs']}s", flush=True)
            for c in o['fail']: print('   FAIL', c['name'], json.dumps(c['detail'], ensure_ascii=False)[:300])
            res.append(o)
    if srv: srv.shutdown()
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as fh: json.dump(res, fh, ensure_ascii=False, indent=1)
    sys.exit(0 if all(not o['fail'] for o in res) else 1)


if __name__ == '__main__':
    main()
