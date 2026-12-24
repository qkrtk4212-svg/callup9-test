"""v266 A급 이벤트(v12) 실제 경기 검증 — 홈런 · 역전 · 더블/트리플 플레이 · 풀카운트 · 만루 홈런 · 끝내기 · 사이클링 히트.

  python -I verify/verify_v266_majorfx.py [--url http://127.0.0.1:8962/game.html] [--port 8962]
         [--size 390x844,820x1180,1440x900,710x800,844x390,667x375,568x320] [--full 390x844] [--shots <폴더>] [--out <json>]

  네 화면(v12 표) : A급 8종을 실제 경기에서 마스터 강제(풀카운트는 투구 판정 대본)로 일으켜
              · 한 번만 발동(역전 홈런은 홈런 하나 · 병살 안의 삼중살 전환도 한 장면)
              · 크기 = DOM 에서 잰 보이는 캔버스 폭 × 검사기 표(390×844 모바일 70/80 · 820×1180 태블릿 50/70 · 1440×900 PC 35/50 · 710×800 50/60)
              · HUD · 메뉴 · 전술 조작부 · 맞대결 카드와 겹치지 않음 · 페이지 오류 없음 · 핵심 장면 캡처
              · 점수 색(우리 공격 · 상대 공격) · 상대 공격 풀카운트(우리 투수 얼굴 · 파울 재발동 없음 · 1배속 순서)
              · 수동 작전(G.autoTactic=false) 홈런 · 풀카운트 · 삼중살 앞부분이 셋째 아웃 어림에 맞춰 흐름(멈춤 ≤ 150 ms)
  표 밖 화면(가로 폰 844×390 · 667×375 · 568×320) : 홈런 · 만루 홈런 · 풀카운트 · 병살을 자동 · 수동으로 — 폭 ≤ 표 · 모든 프레임 띠 안 · 겹침 없음
  --faces 크기(기본 390×844 · 1440×900) : 히어로 컷인 얼굴 — 카드 포트레이트는 시안 그대로, 유저캐 원화(타자형 · 투수형)는 칸과 같은 비율로 잘라 그림(비율 차 < 0.5%)
  --full 크기 : 위에 더해 B급(동점 · 삼자범퇴 · 병살 B 배너 없음) · C급(사구! 위치) · 픽셀 스파크(우리/상대) ·
              풀카운트 3배속 순서 · 동점 병살(동점 배너 · A급 없음) · 3-2 벤치클리어링 사구의 투구 순서 · 투구 대기 중 고리 세대 변경(옛 고리 투구 없음) ·
              수동 풀카운트(선택창 즉시 · 타이머 투구 없음) ·
              정리(이닝 스킵 · 경기 기권 · 백그라운드 pagehide) 와 끝내기 → 결과 화면
  포트는 8960~8969 만 쓴다(병렬 세션 규칙). 서빙한 문서가 이 작업 트리인지 표식을 확인한다.
"""
import argparse, json, sys, time, traceback, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from _game_harness import serve   # noqa: E402
from _chrome import find_chrome    # noqa: E402
from playwright.sync_api import sync_playwright   # noqa: E402

PCT = {'mobile': (70, 80), 'tablet': (50, 70), 'pc': (35, 50), 'custom': (50, 60)}
# v12 표의 네 화면 — 크기마다 기대 구분 · 폭(%)을 검사기가 따로 들고 있다(모듈이 고른 구분을 믿지 않는다)
SPEC = {'390x844': ('mobile', 70, 80), '820x1180': ('tablet', 50, 70), '1440x900': ('pc', 35, 50), '710x800': ('custom', 50, 60)}
TINT = {'user': '#5eeaff', 'ai': '#ff6858'}
HERO = {'fullcount', 'grandslam', 'cycle'}


def view_class(w, h):
    """시안(pace/ui.js:9)의 화면 구분 규칙 — 보이는 캔버스 크기에 검사기가 직접 적용한다."""
    return 'mobile' if w <= 650 else 'tablet' if (760 <= w <= 1024 and h > w) else 'pc' if w >= 1050 else 'custom'
LEN = {'homerun': 1.72, 'reverse': 1.80, 'doublePlay': 1.58, 'triplePlay': 1.82, 'fullcount': 1.36,
       'grandslam': 2.00, 'walkoff': 1.93, 'cycle': 1.90}

BOOT = r"""async ()=>{
  TapGate.disable(); await startGame();
  const seen={}; ALL_CARDS.filter(c=>c.type!=='userchar').forEach(c=>{seen[c.type]=(seen[c.type]||0)+1; if(seen[c.type]<=10) G.collection.push({cardId:c.id,count:1});});
  const P=ALL_CARDS.filter(c=>c.type==='pitcher'), B=ALL_CARDS.filter(c=>c.type==='batter');
  const d=getActiveDeck(); d.pitcher=P[0].id; d.bullpen=[P[1].id,P[2].id]; d.batters=[B[0].id,B[1].id,B[2].id,B[3].id];
  G.player.tickets=9; G.player.firstTeam=G.activeDeck; saveGame();
  G.autoTactic=true; showFaceoff({deferPlay:true,keepBgm:true}); startGamePlay();
  return !!G.battle;
}"""

# 기록기 — 판정 글자(floats) · B급 배너 · A급 장면 매 프레임 배치 · 공 화면 위치 · 투구 동작 시각
INSTALL = r"""()=>{
  if(window.__vq) return true;
  const Q={floats:[],banners:[],frames:[],acts:[],vis:[],starts:[],t0:performance.now()};
  const seen=new WeakSet(); let lastBanner=null, ball=null, prevVis=false;
  const box=(s,vis)=>{const e=document.querySelector(s); if(!e) return null; if(vis){const cs=getComputedStyle(e); if(cs.display==='none'||cs.visibility==='hidden'||+cs.opacity===0) return null;}
    const b=e.getBoundingClientRect(); return b.width>2&&b.height>2?b:null;};
  /* 검사기 쪽 실측(모듈과 따로): 보이는 캔버스 크기 · 띠 위 = 점수판 · 메뉴 단추 아래 · 띠 아래 = 본체 가로 범위(vp)에 걸치는 보이는 하단 조작부 윗변(없으면 화면 아래) */
  const dom=vp=>{ const r=cv.getBoundingClientRect(), x0=Math.max(r.left,0), x1=Math.min(r.right,innerWidth), y0=Math.max(r.top,0), y1=Math.min(r.bottom,innerHeight);
    let top=y0; for(const s of ['#game-hud','#c9-menu-toggle']){ const b=box(s,true); if(b && b.bottom>top && b.bottom<(y0+y1)/2) top=b.bottom; }
    let bottom=y1; for(const s of ['#c9-matchup','#c9-history','#tactic-panel','#tactic-btns','#cw-wrap']){ const b=box(s,true);
      if(s==='#tactic-panel'){ const e=document.getElementById('tactic-panel'); if(e && e.classList.contains('hidden')) continue; }
      if(b && b.top>top && b.top<bottom && (!vp || (b.left<vp.r-1 && b.right>vp.l+1))) bottom=b.top; }
    return {vw:x1-x0, vh:y1-y0, top, bottom}; };
  // A급 시작 기록 — 실제로 뜬 장면의 얼굴 · 점수 · 팀 색 · 누구 기준인지
  const mf0=majorFx;
  majorFx=function(k,o){ const i=mf0.apply(this,arguments);
    try{ if(i){ const w=o&&o.who; Q.starts.push({key:k, at:performance.now(), lead:!!(o&&o.lead), faceId:i.faceId, tall:i.tall||'', src:String((i.im&&i.im.src)||'').slice(-48), score:i.score,
      who:w?{userBats:!!w.userBats, batter:w.batter&&w.batter.id, pitcher:w.pitcher&&w.pitcher.id}:null, batter:o&&o.event&&o.event.batter?o.event.batter.id:null}); } }catch(e){}
    return i; };
  const db0=drawBall;
  drawBall=function(){ ball=null; try{ const b=SC.ball; if(b.vis && !(b._held&&b.z<.5)){ const m=ctx.getTransform(), x=TX(b.x), y=TY(b.y)-b.z*vS, k=cv.clientWidth/cvW, r=cv.getBoundingClientRect();
      ball={x:r.left+(m.a*x+m.c*y+m.e)*k, y:r.top+(m.b*x+m.d*y+m.f)*k}; } }catch(e){} return db0.apply(this,arguments); };
  const pa0=playAct;
  playAct=function(a,kind){ try{ if(kind==='pitch' && a && a===SC.fielders.pitcher) Q.acts.push(performance.now()); }catch(e){} return pa0.apply(this,arguments); };
  const tick=()=>{
    const now=performance.now();
    try{
      for(const f of floats){ if(seen.has(f)) continue; seen.add(f);
        Q.floats.push({text:f.text,color:f.color,style:f.style,x:f.x,y:f.y,t:now,bx:SC.batter?SC.batter.x:null,by:SC.batter?SC.batter.y:null}); }
      if(curBanner && curBanner!==lastBanner) Q.banners.push({text:curBanner.text,t:now}); lastBanner=curBanner;
      const vis=!!ball; if(vis && !prevVis) Q.vis.push(now); prevVis=vis;
      const inst=curFx||curFullCount, L=C9Major.last;
      if(inst && L && L.key===inst.key){
        const vp=L.vp, hits=[];
        const hit=(s,vis)=>{const b=box(s,vis); if(!b) return; const ix=Math.min(vp.r,b.right)-Math.max(vp.l,b.left), iy=Math.min(vp.b,b.bottom)-Math.max(vp.t,b.top); if(ix>1&&iy>1) hits.push(s);};
        hit('#game-hud'); hit('#c9-menu-toggle'); hit('#c9-matchup',true); hit('#c9-history',true); hit('#tactic-btns',true); hit('#cw-wrap',true);
        const tp=document.getElementById('tactic-panel'); if(tp && !tp.classList.contains('hidden')) hit('#tactic-panel',true);
        const ia=ball && ball.x>vp.l && ball.x<vp.r && ball.y>vp.t && ball.y<vp.b;
        const D=dom(vp), inBand=vp.t>=D.top-0.5 && vp.b<=D.bottom+0.5;
        Q.frames.push({t:now,key:inst.key,s:L.s,tt:L.t,cls:L.cls,w:L.w,width:L.width,vp,hits,ball:!!ball,ballIn:!!ia,lead:L.lead,face:L.face,bo:inst._ballOver||0,
          dom:D, inBand, panel:!!(tp && !tp.classList.contains('hidden'))});
      }
    }catch(e){}
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
  window.__ppr0=ppResolvePitch;
  Q.reset=()=>{ Q.floats.length=0; Q.banners.length=0; Q.frames.length=0; Q.acts.length=0; Q.vis.length=0; Q.starts.length=0; };
  window.__vq=Q;
  return true;
}"""

# 한 장면 — 앞 경기를 멈추고(중단 모듈 reset) 같은 대전의 지정 상황에서 재개 경로로 출발한다(G.battle 유지)
CASE = r"""(c)=>{
  C9Interrupted.reset(); cancelMatchFx();
  ppResolvePitch=window.__ppr0;
  const r=G.battle.result, d1=r.deck1, d2=r.deck2;
  for(const b of [...d1.batters,...d2.batters]) if(b) b.hitTypes=new Set(c.cycle?['1루타','2루타','3루타']:[]);
  const bot=c.half==='bot', off=bot?d2:d1;
  const bases=(c.bases||[0,0,0]).map((v,i)=> v ? toRunner(off.batters[(i+1)%off.batters.length]) : null);
  G.autoTactic = c.auto!==false; setSpeed(c.speed||1);
  if(c.script){ const q=c.script.slice(); ppResolvePitch=function(){ return q.length ? {kind:q.shift(),weak:false} : window.__ppr0.apply(this,arguments); }; }
  MASTER.armed = c.arm ? {id:c.arm,label:c.arm,kind:'ab'} : null;
  window.__vq.reset();
  const n0=C9Major.log.length;
  startGamePlay({inning:c.inning||0,isBot:bot,score:{s1:c.s1||0,s2:c.s2||0},ptr1:0,ptr2:0,topRuns:0,bases,outs:c.outs||0,
    nbat:c.nbat||0,halfRuns:0,reachedBase:!!c.reached,stealTurns:0,walkoff:false,balls:0,strikes:0,runnerSeq:RUNNER_SEQ,opening:false,speed:c.speed||1});
  if(c.flyPlay){ /* 뜬공 병살 · 삼중살 — 라이브 엔진은 내야 땅볼로만 만든다(합성: 판정 뒤 타구 종류만 뜬공으로) */
    const pe0=playEvent; playEvent=function(ev){ if(ev && (ev.triplePlay||ev.doublePlay) && !ev._vqFly){ ev._vqFly=1; ev.outType='플라이볼'; playEvent=pe0; } return pe0.apply(this,arguments); }; }
  return {n0, live:gamePlaying};
}"""

STATE = r"""(n0)=>{
  const Q=window.__vq, log=C9Major.log.slice(n0).map(x=>({key:x.key,at:x.at,lead:x.lead,released:x.released||null,frames:x.frames,maxS:x.maxS,still:x.still,gs:x.gs,score:x.score,
    held:x.held==null?null:x.held, sRel:x.sRel==null?null:x.sRel, pace:x.pace||null, faceFit:x.faceFit||null,
    geo:x.geo?{cls:x.geo.cls,w:x.geo.w,width:x.geo.width,height:x.geo.height,x:x.geo.x,y:x.geo.y,vp:x.geo.vp,face:x.geo.face,top:x.geo.top,bottom:x.geo.bottom,spec:x.geo.spec,table:x.geo.table,faceFit:x.geo.faceFit||null}:null}));
  const fr=Q.frames, lastDom=(fr[fr.length-1]||{}).dom||null;
  return {now:performance.now(), log, cur:curFx?curFx.key:null, fc:curFullCount?curFullCount.key:null, banner:curBanner?curBanner.text:null,
    floats:Q.floats.slice(), banners:Q.banners.slice(), acts:Q.acts.slice(), vis:Q.vis.slice(), starts:Q.starts.slice(),
    dom:lastDom, outBand:fr.filter(f=>!f.inBand).length, outBandEx:(fr.find(f=>!f.inBand)||null), panelFrames:fr.filter(f=>f.panel).length,
    frames:Q.frames.length, hits:[...new Set(Q.frames.flatMap(f=>f.hits))], ballFrames:Q.frames.filter(f=>f.key==='homerun'&&f.ball).length,
    ballCover:(()=>{let n=0,prev=0; for(const f of Q.frames){ if(f.key!=='homerun') continue; if(f.ballIn && f.bo>prev) n++; prev=f.bo; } return n;})(),
    ballIn:Q.frames.filter(f=>f.key==='homerun'&&f.ballIn&&f.tt>.08&&f.tt<.74).length, ballInAll:Q.frames.filter(f=>f.key==='homerun'&&f.ballIn).length, ballInT:Q.frames.filter(f=>f.key==='homerun'&&f.ballIn).map(f=>+f.tt.toFixed(3)),
    fcLast:(Q.frames.filter(f=>f.key==='fullcount').pop()||{}).t||null,
    nFloats:floats.length, playing:gamePlaying, skipped:gameSkipped, screen:(document.querySelector('.scr.on')||{}).id||null,
    errbox:(document.getElementById('dev-errbox')||{}).innerText||''};
}"""


class Run:
    def __init__(self, page, size, shots, rec):
        self.p, self.size, self.shots, self.R = page, size, shots, rec
        self.cls = None
        self.drive = False   # 수동 작전(G.autoTactic=false) — 기다리는 동안 열린 작전 · 노림 창을 눌러 경기를 잇는다

    # 수동 진행 — 잠기지 않은 작전창의 첫 버튼(노림 창이면 '지켜보기')을 누른다. 판정은 대본 · 마스터가 정한다.
    DRIVE = r"""()=>{ const p=document.getElementById('tactic-panel'); if(!p || p.classList.contains('hidden') || p.classList.contains('locked')) return 0;
      const b=p.querySelector('.pg[data-i="3"]') || p.querySelector('.tactic-btn'); if(!b) return 0; b.click(); return 1; }"""

    def check(self, name, ok, info=None):
        self.R['checks'].append({'size': self.size, 'name': name, 'ok': bool(ok), 'info': info})
        print(('  PASS ' if ok else '  FAIL ') + f'[{self.size}] {name}' + ('' if ok else f'  {json.dumps(info, ensure_ascii=False)[:400]}'), flush=True)
        return ok

    def st(self, n0):
        return self.p.evaluate(STATE, n0)

    def start(self, c):
        return self.p.evaluate(CASE, c)['n0']

    def wait(self, n0, pred, timeout=40.0, step=0.12):
        t = time.time()
        while time.time() - t < timeout:
            s = self.st(n0)
            if pred(s):
                return s
            if self.drive:
                self.p.evaluate(self.DRIVE)
            time.sleep(step)
        return self.st(n0)

    # 보이는 캔버스 크기(DOM 실측 — 모듈이 잰 값이 아니다)
    def dom_view(self):
        return self.p.evaluate("()=>{const r=cv.getBoundingClientRect(); return {vw:Math.min(r.right,innerWidth)-Math.max(r.left,0), vh:Math.min(r.bottom,innerHeight)-Math.max(r.top,0)};}")

    def shot(self, name):
        if self.shots:
            self.p.screenshot(path=str(Path(self.shots) / f'{self.size}_{name}.png'))

    # A급 한 장면 — 시작 대기 → 장면 중 캡처 → 끝 대기 → 판정
    def major(self, cid, c, key, extra=None, snap_t=0.5, shot=True):
        n0 = self.start(c)
        s = self.wait(n0, lambda s: any(x['key'] == key for x in s['log']) or s['screen'] != 's-game', 45)
        if not any(x['key'] == key for x in s['log']):
            return self.check(f'{cid}: {key} 발동', False, {'log': s['log'], 'floats': [f['text'] for f in s['floats']][-8:], 'screen': s['screen']}), s, n0
        # 장면 가운데쯤 캡처(풀카운트 · 리드 삼중살은 시계가 다르니 진행도로 기다린다)
        shot_t = None
        if shot and self.shots:
            try:
                self.p.wait_for_function("(a)=>{const L=C9Major.last; return !!L && L.key===a[0] && !L.lead && L.t>=a[1];}", arg=[key, snap_t], timeout=8000, polling=30)
                t0 = self.p.evaluate("()=>performance.now()")
                self.shot(cid)
                shot_t = (t0, self.p.evaluate("()=>performance.now()"))
            except Exception:
                pass
        s = self.wait(n0, lambda s: not s['cur'] and not s['fc'], 12)
        time.sleep(0.45)
        s = self.st(n0)
        mine = [x for x in s['log'] if x['key'] == key]
        others = [x['key'] for x in s['log'] if x['key'] != key and x['key'] in LEN]
        self.check(f'{cid}: {key} 한 번만(다른 A급 없음)', len(mine) == 1 and not others, {'log': [x['key'] for x in s['log']]})
        m = mine[0]
        g = m['geo'] or {}
        cls = g.get('cls')
        self.cls = cls
        # 폭 — 분모는 DOM 에서 잰 보이는 캔버스 폭, 기대 구분 · 비율은 검사기 표(네 화면) 또는 검사기가 직접 적용한 구분 규칙(그 밖의 화면)
        dv = self.dom_view()
        vpw = (g['vp']['r'] - g['vp']['l']) if g else 0
        ratio = 100 * vpw / max(1, dv['vw'])
        spec = SPEC.get(self.size)
        if spec:
            ecls, pb, ph = spec
            pct = ph if key in HERO else pb
            self.check(f'{cid}: 폭 {ratio:.1f}% = {ecls} 표 {pct}% (DOM 캔버스 폭 {dv["vw"]:.0f}px · 본체 {vpw:.1f}px)',
                       abs(ratio - pct) < 0.6 and cls == ecls and g.get('spec') is True, {'geo': g, 'dom': dv})
        else:
            ecls = view_class(dv['vw'], dv['vh'])
            pct = PCT[ecls][1 if key in HERO else 0]
            self.check(f'{cid}: 표 밖 화면 — 폭 {ratio:.1f}% ≤ {ecls} 표 {pct}% · 본체가 모든 프레임에서 띠 안(밖 {s["outBand"]}/{s["frames"]} 프레임)',
                       ratio <= pct + 0.6 and cls == ecls and g.get('spec') is False and s['outBand'] == 0 and s['frames'] > 0,
                       {'geo': g, 'dom': dv, 'band': s['dom'], 'outEx': s['outBandEx']})
        self.R.setdefault('geo', {}).setdefault(self.size, {})[cid] = {'cls': cls, 'ratio': round(ratio, 2), 'width': round(vpw, 1), 'height': g.get('height'),
                                                                         'vp': g.get('vp'), 'band': s['dom'], 'panelFrames': s['panelFrames'], 'auto': not self.drive}
        self.check(f'{cid}: HUD · 메뉴 · 조작부 · 맞대결 카드와 안 겹침' + (' (수동 — 작전창 표시 프레임 %d)' % s['panelFrames'] if self.drive else ''), not s['hits'], s['hits'])
        # 캡처하는 동안 브라우저가 프레임을 멈춘다(820×1180 실측 ≈ 0.7초) — 그 정지가 장면 끝을 넘었으면 시계로 판정한다
        stalled = bool(shot_t) and shot_t[1] - shot_t[0] > 250 and (shot_t[1] - (m['released'] or m['at'])) / 1000 >= (LEN[key] - m['maxS']) * 0.9
        self.check(f'{cid}: 끝까지 재생(최대 진행 {m["maxS"]:.2f} / {LEN[key]}' + (' · 캡처 정지 포함' if stalled and m['maxS'] < LEN[key] * 0.9 else '') + ')',
                   m['maxS'] >= LEN[key] * 0.9 or stalled, {'m': m, 'shot': shot_t})
        if key in HERO:
            self.check(f'{cid}: 히어로 얼굴 로드', g.get('face'), g)
        if extra:
            extra(s, m)
        return True, s, n0

    def a_events(self):
        p = self.p
        # 홈런 — 실제 점수 0 → 1 · 타구가 보이는지
        def hr_extra(s, m):
            self.check(f'homerun: 실제 점수 {m["score"]} = [0, 1, 0]', m['score'] == [0, 1, 0], m['score'])
            self.tint_check('homerun', s, 'user')
            self.check('homerun: 타구가 보이는 프레임 있음', s['ballFrames'] > 0, s['ballFrames'])
            self.R['timing'].setdefault(self.size, {})['hr_ball_in_board_frames'] = [s['ballInAll'], s['ballFrames'], s['ballInT']]
            self.check(f"homerun: 보드 뒤를 지나는 공을 보드 위에 덧그림({s['ballCover']}/{s['ballInAll']} 프레임)", s['ballCover'] >= s['ballInAll'] - 1, s['ballInT'])
        self.major('homerun', {'half': 'top', 'arm': 'hr'}, 'homerun', hr_extra)
        # 역전 — 1:2 에서 2·3루 2루타 → 3:2 (홈런 아님)
        self.major('reverse', {'half': 'top', 's1': 1, 's2': 2, 'bases': [0, 1, 1], 'arm': 'double'}, 'reverse',
                   lambda s, m: self.check(f'reverse: 실제 점수 {m["score"]} = [1, 3, 2]', m['score'] == [1, 3, 2], m['score']))
        # 역전 홈런 — 홈런 하나만(보드가 0 → 2 역전 점수를 굴린다)
        self.major('reverseHR', {'half': 'top', 's1': 0, 's2': 1, 'bases': [1, 0, 0], 'arm': 'hr'}, 'homerun',
                   lambda s, m: self.check(f'reverseHR: 실제 점수 {m["score"]} = [0, 2, 1]', m['score'] == [0, 2, 1], m['score']))
        # 병살 — 마지막 아웃 순간(병살 완성!)에 골든 윙
        def dp_extra(s, m):
            f = [x for x in s['floats'] if x['text'].startswith('병살 완성')]
            dt = (m['at'] - f[0]['t']) if f else None
            self.check(f'doublePlay: 마지막 아웃 순간과 동기(Δ {dt if dt is None else round(dt)} ms)', f and abs(dt) < 160, {'at': m['at'], 'floats': [(x['text'], round(x['t'])) for x in s['floats']]})
            self.check('doublePlay: B급 병살 배너 없음', not s['banners'], s['banners'])
        self.major('doublePlay', {'half': 'top', 'bases': [1, 0, 0], 'arm': 'dp'}, 'doublePlay', dp_extra)
        # 삼중살 — 둘째 아웃에 더블 플레이 날개 → 셋째 아웃에 같은 장면이 트리플 플레이로(한 번)
        def tp_extra(s, m):
            f3 = [x for x in s['floats'] if x['text'].startswith('삼중살 완성')]
            # 둘째 아웃 = 삼중살 완성 직전의 마지막 '포스 아웃!'(첫째는 3루 포스)
            f2 = [x for x in s['floats'] if x['text'].startswith('포스 아웃') and (not f3 or x['t'] < f3[0]['t'])][-1:]
            d2 = (m['at'] - f2[0]['t']) if f2 else None
            d3 = (m['released'] - f3[0]['t']) if (f3 and m['released']) else None
            self.check(f'triplePlay: 둘째 아웃에 앞부분(Δ {d2 if d2 is None else round(d2)} ms) · 리드', m['lead'] and f2 and abs(d2) < 160, {'m': m, 'f': [(x['text'], round(x['t'])) for x in s['floats']]})
            self.check(f'triplePlay: 셋째 아웃에 전환 한 번(Δ {d3 if d3 is None else round(d3)} ms)', d3 is not None and abs(d3) < 160, {'m': m})
            # v266 고침: 앞부분(더블 플레이 날개)은 셋째 아웃 어림에 맞춰 흐른다 — 전환 직전에 멈춰 기다린 시간 · 전환 순간 시계
            gap = (f3[0]['t'] - f2[0]['t']) if (f3 and f2) else None
            self.R['timing'].setdefault(self.size, {})['tp_lead'] = {'gap_2nd_3rd_ms': gap and round(gap), 'pace': m.get('pace'), 'held_ms': m.get('held'), 's_at_release': m.get('sRel')}
            self.check(f'triplePlay: 앞부분 시계가 셋째 아웃 어림에 맞춤(어림 {m.get("pace")} · 실제 둘째→셋째 {gap and round(gap)} ms · 멈춤 {m.get("held")} ms · 전환 순간 s={m.get("sRel")})',
                       bool(m.get('pace')) and m.get('held') is not None and m['held'] <= 150 and m.get('sRel') is not None and abs(m['sRel'] + 0.035) <= 0.1,
                       {'m': m, 'gap': gap})
        self.major('triplePlay', {'half': 'top', 'bases': [1, 1, 0], 'arm': 'tp'}, 'triplePlay', tp_extra)
        self.major('grandslam', {'half': 'top', 'bases': [1, 1, 1], 'arm': 'grandslam'}, 'grandslam')
        self.major('cycle', {'half': 'top', 'cycle': True, 'arm': 'hr'}, 'cycle')
        # 풀카운트 — 볼 3 · 스트라이크 2 → 파울 2개(다시 뜨지 않음) → 루킹 삼진
        def fc_extra(s, m):
            n = len([x for x in s['log'] if x['key'] == 'fullcount'])
            self.check('fullcount: 3-2 파울 뒤 다시 안 뜸', n == 1, n)
            acts = [a - m['at'] for a in s['acts'] if a > m['at']]
            vis = [v - m['at'] for v in s['vis'] if acts and v > m['at'] + acts[0]]
            end = (s['fcLast'] - m['at']) if s['fcLast'] else None
            w = acts[0] if acts else None
            rel = vis[0] if vis else None
            self.R['timing'].setdefault(self.size, {})['fullcount_1x_ms'] = {'windup': w, 'cutin_end': end, 'release': rel}
            self.check(f'fullcount: 투구 동작 {w and round(w)} ms(0.91초) · 컷인 끝 {end and round(end)} ms(1.36초) · 릴리스 {rel and round(rel)} ms(1.53초)',
                       w and end and rel and 860 <= w <= 1010 and 1290 <= end <= 1420 and end < rel and 1440 <= rel <= 1700, {'acts': acts[:3], 'vis': vis[:3], 'end': end})
        self.major('fullcount', {'half': 'top', 'script': ['ball', 'ball', 'ball', 'called', 'called', 'foul', 'foul', 'called']}, 'fullcount', fc_extra, shot=False)
        self.major('fullcount_shot', {'half': 'top', 'script': ['ball', 'ball', 'ball', 'called', 'called', 'called']}, 'fullcount', None, snap_t=0.45)
        self.ai_batting(fc_extra)
        self.manual_mode()

    # 팀 색 — 왼쪽(공격팀) 숫자 = 공격팀 색, 오른쪽 = 상대 색(우리 하늘색 · 상대 빨강)
    def tint_check(self, cid, s, bats):
        st = [x for x in s['starts'] if x['key'] in ('homerun', 'reverse')]
        sc = (st[0].get('score') or {}) if st else {}
        want = (TINT['user'], TINT['ai']) if bats == 'user' else (TINT['ai'], TINT['user'])
        self.check(f'{cid}: 점수 색 공격팀 {sc.get("batTint")} · 상대 {sc.get("oppTint")} = {"우리" if bats == "user" else "상대"} 공격',
                   (sc.get('batTint'), sc.get('oppTint')) == want, sc)

    # 상대 공격(우리 수비) — 점수 색 · 풀카운트 얼굴(우리 투수) · 3-2 뒤 파울 재발동 없음 · 1배속 순서
    def ai_batting(self, fc_extra):
        def hr_ai(s, m):
            self.check(f'homerunAI: 실제 점수 {m["score"]} = [0, 1, 0](상대 0 → 1 · 우리 0)', m['score'] == [0, 1, 0], m['score'])
            self.tint_check('homerunAI', s, 'ai')
        self.major('homerunAI', {'half': 'bot', 'arm': 'hr'}, 'homerun', hr_ai, shot=False)

        def fc_ai(s, m):
            up = self.p.evaluate("()=>{const p=G.battle.result.deck1.pitcher; return typeof p==='string'?p:p.id;}")
            st = [x for x in s['starts'] if x['key'] == 'fullcount']
            w = (st[0].get('who') or {}) if st else {}
            self.check(f'fullcountAI: 얼굴 = 우리 투수({up}) · 기준 우리 수비', bool(st) and st[0].get('faceId') == up and w.get('userBats') is False and w.get('pitcher') == up, st[:1])
            fc_extra(s, m)
        self.major('fullcountAI', {'half': 'bot', 'script': ['ball', 'ball', 'ball', 'called', 'called', 'foul', 'called']}, 'fullcount', fc_ai, shot=False)

    # 수동 작전(G.autoTactic=false) — 작전창이 떠 있는 띠에서 홈런 · 풀카운트(열린 창을 눌러 진행)
    def manual_mode(self):
        self.drive = True
        try:
            self.major('homerun_manual', {'half': 'top', 'arm': 'hr', 'auto': False}, 'homerun', None, shot=False)
            self.major('fullcount_manualmode', {'half': 'top', 'auto': False, 'script': ['ball', 'ball', 'ball', 'called', 'called', 'called']}, 'fullcount', None, snap_t=0.45)
        finally:
            self.drive = False
            self.p.evaluate("()=>{G.autoTactic=true; if(typeof showTacticPanel==='function') showTacticPanel(false); return true;}")

    # 히어로 컷인 얼굴(③) — 카드 포트레이트는 시안 그대로 칸에 맞추고, 유저캐 원화(1122×1402 상반신)는 칸과 같은 비율로 잘라 그린다(가로 · 세로 같은 배율)
    SETUC = r"""(m)=>{ const d1=G.battle.result.deck1, uc=G.player.userChar;
      if(!window.__ucsave) window.__ucsave={b0:d1.batters[0], p:d1.pitcher};
      const S=window.__ucsave, half=((+uc.atk||0)+(+uc.spd||0))/2;
      d1.batters[0]=S.b0; d1.pitcher=S.p;
      const as=(base,def)=>Object.assign({},base,{id:uc.id,type:'userchar',name:uc.name,atk:uc.atk,spd:uc.spd,def});
      if(m==='ucb') d1.batters[0]=as(S.b0, Math.min(+uc.def||0, half));      // 타자형 원화(uc-batter)
      if(m==='ucpb') d1.batters[0]=as(S.b0, half+40);                        // 투수형 원화(uc-pitcher)로 타석
      if(m==='ucp') d1.pitcher=as(S.p, half+40);                             // 우리 투수 = 유저캐(투수형)
      return {uc:String(uc.id), b0:String(d1.batters[0].id), p:String(d1.pitcher.id)}; }"""

    def hero_faces(self):
        cases = [  # (이름, 덱 설정, A급, 사례, 기대 원화, 캡처 시점)
            ('face_card_grandslam', 'card', 'grandslam', {'half': 'top', 'bases': [1, 1, 1], 'arm': 'grandslam'}, '', 0.3),
            ('face_card_fullcount', 'card', 'fullcount', {'half': 'top', 'script': ['ball', 'ball', 'ball', 'called', 'called', 'called']}, '', 0.45),
            ('face_ucb_grandslam', 'ucb', 'grandslam', {'half': 'top', 'bases': [1, 1, 1], 'arm': 'grandslam'}, 'uc-batter', 0.3),
            ('face_ucb_fullcount', 'ucb', 'fullcount', {'half': 'top', 'script': ['ball', 'ball', 'ball', 'called', 'called', 'called']}, 'uc-batter', 0.45),
            ('face_ucp_fullcount', 'ucp', 'fullcount', {'half': 'bot', 'script': ['ball', 'ball', 'ball', 'called', 'called', 'called']}, 'uc-pitcher', 0.45),
            ('face_ucp_grandslam', 'ucpb', 'grandslam', {'half': 'top', 'bases': [1, 1, 1], 'arm': 'grandslam'}, 'uc-pitcher', 0.3),
        ]
        try:
            for cid, mode, key, c, tall, snap in cases:
                ids = self.p.evaluate(self.SETUC, mode)

                def fx(s, m, cid=cid, tall=tall, ids=ids, mode=mode):
                    st = [x for x in s['starts'] if x['key'] == m['key']]
                    f = m.get('faceFit') or {}
                    who = ids['uc'] if mode != 'card' else (ids['b0'] if m['key'] == 'grandslam' or c.get('half') == 'top' else ids['p'])
                    got = st[0] if st else {}
                    ar_box = f.get('w', 0) / max(1e-9, f.get('h', 1))
                    ar_src = f.get('cw', 0) / max(1e-9, f.get('ch', 1))
                    if tall:
                        self.check(f'{cid}: 얼굴 = 유저캐({who}) · 원화 {tall} · 칸 {f.get("w")}×{f.get("h")} ← 원본 {f.get("sw")}×{f.get("sh")} 의 {f.get("cw")}×{f.get("ch")} @({f.get("sx")},{f.get("sy")}) · 비율 차 {abs(ar_src / max(1e-9, ar_box) - 1) * 100:.2f}%',
                                   got.get('faceId') == who and got.get('tall') == tall and f.get('v12') is False and f.get('name') == tall
                                   and f.get('sh', 0) > 1000 and abs(ar_src / max(1e-9, ar_box) - 1) < 0.005
                                   and 0 <= f.get('sx', -1) and f.get('sx', 0) + f.get('cw', 0) <= f.get('sw', 0) + 0.5 and 0 <= f.get('sy', -1) and f.get('sy', 0) + f.get('ch', 0) <= f.get('sh', 0) + 0.5,
                                   {'start': got, 'fit': f})
                    else:
                        self.check(f'{cid}: 얼굴 = 카드 포트레이트({got.get("faceId")}) · 시안 그대로 칸에 맞춤(원본 {f.get("sw")}×{f.get("sh")} → {f.get("w")}×{f.get("h")})',
                                   got.get('faceId') == who and not got.get('tall') and f.get('v12') is True and f.get('sh', 999) <= 300, {'start': got, 'fit': f})
                self.major(cid, c, key, fx, snap_t=snap)
        finally:
            self.p.evaluate("()=>{ const S=window.__ucsave; if(S){ const d1=G.battle.result.deck1; d1.batters[0]=S.b0; d1.pitcher=S.p; } return true; }")

    # 표 밖 화면(가로 폰 등) — 띠에 맞춰 줄인 본체가 HUD · 맞대결 카드 · 이력 · 작전 조작부와 안 겹치는지(자동 · 수동)
    def landscape(self):
        self.major('homerun', {'half': 'top', 'arm': 'hr'}, 'homerun')
        self.major('grandslam', {'half': 'top', 'bases': [1, 1, 1], 'arm': 'grandslam'}, 'grandslam')
        self.major('fullcount', {'half': 'top', 'script': ['ball', 'ball', 'ball', 'called', 'called', 'called']}, 'fullcount', None, snap_t=0.45)
        self.major('doublePlay', {'half': 'top', 'bases': [1, 0, 0], 'arm': 'dp'}, 'doublePlay')
        self.drive = True
        try:
            self.major('homerun_manual', {'half': 'top', 'arm': 'hr', 'auto': False}, 'homerun')
            self.major('grandslam_manual', {'half': 'top', 'bases': [1, 1, 1], 'arm': 'grandslam', 'auto': False}, 'grandslam', None, shot=False)
            self.major('fullcount_manual', {'half': 'top', 'auto': False, 'script': ['ball', 'ball', 'ball', 'called', 'called', 'called']}, 'fullcount', None, snap_t=0.45)
            self.major('doublePlay_manual', {'half': 'top', 'bases': [1, 0, 0], 'arm': 'dp', 'auto': False}, 'doublePlay', None, shot=False)
        finally:
            self.drive = False
            self.p.evaluate("()=>{G.autoTactic=true; if(typeof showTacticPanel==='function') showTacticPanel(false); return true;}")

    def full_extra(self):
        p = self.p
        # 동점 B급 + 우리 안타 픽셀 스파크
        n0 = self.start({'half': 'top', 's1': 0, 's2': 1, 'bases': [0, 0, 1], 'arm': 'single'})
        s = self.wait(n0, lambda s: any(b['text'] == '동점' for b in s['banners']), 40)
        self.check('B 동점 배너', any(b['text'] == '동점' for b in s['banners']), s['banners'])
        self.shot('tie')
        hit = [f for f in s['floats'] if f['text'].startswith('안타') or f['text'] in ('1루타!', '1루타')]
        self.check('픽셀 스파크: 우리 팀 안타', hit and all(f['style'] == 2 for f in hit), [(f['text'], f['style']) for f in s['floats']])
        self.check('동점: A급 없음', not [x for x in s['log'] if x['key'] in LEN], [x['key'] for x in s['log']])
        # 삼자범퇴 B급 + 우리 삼진 = C급
        n0 = self.start({'half': 'top', 'outs': 2, 'nbat': 2, 'arm': 'so'})
        s = self.wait(n0, lambda s: any(b['text'] == '삼자범퇴' for b in s['banners']), 40)
        self.check('B 삼자범퇴 배너', any(b['text'] == '삼자범퇴' for b in s['banners']), s['banners'])
        k = [f for f in s['floats'] if f['text'].startswith('삼진')]
        self.check('우리 삼진 = C급(스파크 아님)', k and all(f['style'] == 0 for f in k), [(f['text'], f['style']) for f in s['floats']])
        # 상대 삼진 = 우리 성공 스파크
        n0 = self.start({'half': 'bot', 'arm': 'so'})
        s = self.wait(n0, lambda s: any(f['text'].startswith('삼진') for f in s['floats']), 40)
        k = [f for f in s['floats'] if f['text'].startswith('삼진')]
        self.check('픽셀 스파크: 상대 타자 삼진', k and all(f['style'] == 2 for f in k), [(f['text'], f['style']) for f in s['floats']])
        # 상대 안타 = C급
        n0 = self.start({'half': 'bot', 'arm': 'single'})
        s = self.wait(n0, lambda s: any(f['text'].startswith('안타') for f in s['floats']), 40)
        k = [f for f in s['floats'] if f['text'].startswith('안타')]
        self.check('상대 안타 = C급(스파크 아님)', k and all(f['style'] == 0 for f in k), [(f['text'], f['style']) for f in s['floats']])
        # 사구 — 맞은 타자 머리 위 빨간 '사구!'
        for _ in range(3):
            n0 = self.start({'half': 'top', 'arm': 'hbp'})
            s = self.wait(n0, lambda s: any(f['text'] == '사구!' for f in s['floats']) or p.evaluate("()=>!!(window.benchClearActive||document.querySelector('.bc-wrap,#bench-clear'))"), 40)
            h = [f for f in s['floats'] if f['text'] == '사구!']
            if h:
                break
        if h:
            f = h[0]
            self.check(f"C 사구!: 타자 머리 위(타자 {f['bx']:.1f},{f['by']:.1f} → 글자 {f['x']:.1f},{f['y']:.1f}) · 빨강",
                       abs(f['x'] - f['bx']) < 0.6 and abs((f['by'] - f['y']) - 26) < 0.6 and f['color'].lower() == '#ff8c8c', f)
            self.check('사구: 옛 "사구" 글자 없음', not [x for x in s['floats'] if x['text'] == '사구'], [x['text'] for x in s['floats']])
            self.shot('hbp')
        else:
            self.check('C 사구! 발생', False, [x['text'] for x in s['floats']])
        # 풀카운트 3배속 — 릴리스가 컷인 끝보다 늦다
        n0 = self.start({'half': 'top', 'speed': 3, 'script': ['ball', 'ball', 'ball', 'called', 'called', 'called']})
        s = self.wait(n0, lambda s: any(x['key'] == 'fullcount' for x in s['log']), 40)
        s = self.wait(n0, lambda s: not s['fc'] and len(s['vis']) > 0 and s['fcLast'] and any(v > s['fcLast'] - 400 for v in s['vis']), 8)
        time.sleep(0.4)
        s = self.st(n0)
        m = [x for x in s['log'] if x['key'] == 'fullcount']
        if m:
            m = m[0]
            acts = [a - m['at'] for a in s['acts'] if a > m['at']]
            vis = [v - m['at'] for v in s['vis'] if acts and v > m['at'] + acts[0]]
            end = (s['fcLast'] - m['at']) if s['fcLast'] else None
            self.R['timing'].setdefault(self.size, {})['fullcount_3x_ms'] = {'windup': acts[:1], 'cutin_end': end, 'release': vis[:1]}
            self.check(f'fullcount 3배속: 컷인 끝 {end and round(end)} ms < 릴리스 {vis and round(vis[0])} ms · 하한 0.75초',
                       end and vis and end < vis[0] and 700 <= end <= 820, {'acts': acts[:2], 'vis': vis[:2], 'end': end})
        else:
            self.check('fullcount 3배속 발동', False, s['log'])
        p.evaluate("()=>{setSpeed(1);return gameSpeed}")
        self.tie_dp()
        self.hbp_fullcount()
        self.stale_gen()
        self.manual_fullcount()
        self.cleanup()

    # 대표 연출 하나(우선순위 동점 > 병살) — 무사 1 · 3루 0:1 에서 병살, 3루 주자 홈인으로 1:1 → 동점 B급 배너 · 골든 윙 없음
    def tie_dp(self):
        n0 = self.start({'half': 'top', 's1': 0, 's2': 1, 'bases': [1, 0, 1], 'arm': 'dp'})
        s = self.wait(n0, lambda s: any(f['text'].startswith('병살 완성') for f in s['floats']) and (any(b['text'] == '동점' for b in s['banners']) or not s['playing']), 40)
        s = self.wait(n0, lambda s: any(b['text'] == '동점' for b in s['banners']), 6)
        time.sleep(0.6)
        s = self.st(n0)
        dp = any(f['text'].startswith('병살 완성') for f in s['floats'])
        self.check('동점 병살: 병살 완성 → 동점 B급 배너(대표 연출 하나 · 병살보다 동점)', dp and any(b['text'] == '동점' for b in s['banners']),
                   {'banners': s['banners'], 'floats': [f['text'] for f in s['floats']][-8:]})
        self.check('동점 병살: A급(골든 윙 등) 없음', not [x for x in s['log'] if x['key'] in LEN], [x['key'] for x in s['log']])
        self.shot('tie_doubleplay')

    # 중단 세대(_playGen) — 풀카운트 투구 동작 대기(0.91초) 중에 경기 고리 세대가 바뀌면(stopLoop · 새 경기) 옛 고리는 던지지 않는다.
    #   bump=False 는 대조(같은 창에서 투구 동작이 실제로 잡히는지).
    def stale_gen(self, bump=True):
        n0 = self.start({'half': 'top', 'script': ['ball', 'ball', 'ball', 'called', 'called', 'called']})
        s = self.wait(n0, lambda s: any(x['key'] == 'fullcount' for x in s['log']), 40)
        m = [x for x in s['log'] if x['key'] == 'fullcount']
        if not m:
            return self.check('중단 세대: 풀카운트 발동', False, s['log'])
        at = m[0]['at']
        self.p.evaluate("(a)=>new Promise(r=>{ const f=()=>{ if(performance.now()-a[0]>=300){ if(a[1]) _playGen++; r(true); } else requestAnimationFrame(f); }; f(); })", [at, bump])
        time.sleep(2.2)
        s = self.st(n0)
        acts = [round(x - at) for x in s['acts'] if x > at]
        if bump:
            self.check(f'중단 세대: 투구 동작 대기 중 고리가 바뀌면 옛 고리는 던지지 않음(판정 뒤 투구 동작 {acts})', not acts, acts)
        else:
            self.check(f'중단 세대 대조: 바꾸지 않으면 0.91초 무렵 투구 동작({acts})', bool(acts) and 860 <= acts[0] <= 1010, acts)
        return acts

    # 3-2 에서 벤치클리어링 사구(슬로모션 투구 animateHBPPitch) — 투구 동작이 0.91초(연출 시계)까지 기다려 컷인이 걷힌 뒤 공이 손을 떠난다
    def hbp_fullcount(self):
        p = self.p
        p.evaluate("()=>{ window.__bcr0=window.__bcr0||benchClearRoll; benchClearRoll=function(){ return true; }; return true; }")
        try:
            n0 = self.start({'half': 'top', 'script': ['ball', 'ball', 'ball', 'called', 'called', 'hbp']})
            s = self.wait(n0, lambda s: any(x['key'] == 'fullcount' for x in s['log']), 40)
            s = self.wait(n0, lambda s: not s['fc'] and s['fcLast'] and len(s['vis']) > 0 and any(v > s['fcLast'] - 600 for v in s['vis']), 10)
            time.sleep(0.3)
            s = self.st(n0)
            m = [x for x in s['log'] if x['key'] == 'fullcount']
            if m:
                m = m[0]
                acts = [a - m['at'] for a in s['acts'] if a > m['at']]
                vis = [v - m['at'] for v in s['vis'] if acts and v > m['at'] + acts[0]]
                end = (s['fcLast'] - m['at']) if s['fcLast'] else None
                w = acts[0] if acts else None
                rel = vis[0] if vis else None
                self.R['timing'].setdefault(self.size, {})['fullcount_hbp_bench_1x_ms'] = {'windup': w, 'cutin_end': end, 'release': rel}
                self.check(f'풀카운트 → 벤치클리어링 사구: 투구 동작 {w and round(w)} ms(0.91초) · 컷인 끝 {end and round(end)} ms < 릴리스 {rel and round(rel)} ms',
                           w and end and rel and 860 <= w <= 1010 and 1290 <= end <= 1420 and end < rel, {'acts': acts[:3], 'vis': vis[:3], 'end': end})
            else:
                self.check('풀카운트 → 벤치클리어링 사구: 풀카운트 발동', False, s['log'])
            # 벤치클리어링(자동 진행 — 경고 컷신 · 자동 판정)이 끝나 경기로 돌아올 때까지
            t = time.time()
            while time.time() - t < 25:
                if not p.evaluate("()=>!!(window.C9MG && C9MG.active && C9MG.active())"):
                    break
                time.sleep(0.25)
        finally:
            p.evaluate("()=>{ if(window.__bcr0) benchClearRoll=window.__bcr0; return true; }")

    def manual_fullcount(self):
        p = self.p
        n0 = self.start({'half': 'top', 'auto': False, 'script': ['ball', 'ball', 'ball', 'called', 'called', 'foul', 'called']})
        pg = '#tactic-panel:not(.hidden):not(.locked) .pg'
        clicks, fc_at, panel_at, waited = 0, None, None, False
        t = time.time()
        while time.time() - t < 45:
            s = self.st(n0)
            m = [x for x in s['log'] if x['key'] == 'fullcount']
            if m and fc_at is None:
                fc_at = m[0]['at']
            vis = p.evaluate("(s)=>{const b=document.querySelector(s); if(!b) return false; const r=b.getBoundingClientRect(); const e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2); return !!(e && b.contains(e));}", pg + '[data-i="3"]')
            if vis:
                if fc_at is not None and panel_at is None:
                    panel_at = s['now'] - fc_at
                    acts0 = len(s['acts'])
                    alive = s['fc'] is not None
                    self.check(f'수동 풀카운트: 선택창이 컷인 중에 열림({round(panel_at)} ms · 컷인 {"표시 중" if alive else "끝"})', panel_at < 1360 and alive, {'panel_at': panel_at})
                    self.shot('fullcount_manual')
                    time.sleep(2.2)   # 1.53초를 넘겨도 저절로 던지지 않는다
                    s2 = self.st(n0)
                    self.check('수동 풀카운트: 타이머로 던지지 않음(2.2초 대기)', len(s2['acts']) == acts0, {'acts': len(s2['acts']), 'before': acts0})
                    waited = True
                tc = p.evaluate("()=>performance.now()")
                p.locator(pg + '[data-i="3"]').click()
                clicks += 1
                time.sleep(0.4)
                if waited:
                    s3 = self.st(n0)
                    late = [a - tc for a in s3['acts'] if a > tc]
                    self.check(f'수동 풀카운트: 컷인 뒤 고르면 바로 투구({late and round(late[0])} ms)', late and late[0] < 400, late)
                    waited = None
            if waited is None and len(s['acts']) >= 7:
                break
            time.sleep(0.1)
        s = self.st(n0)
        self.check('수동 풀카운트: 한 번 발동 · 파울 뒤 재발동 없음', len([x for x in s['log'] if x['key'] == 'fullcount']) == 1, [x['key'] for x in s['log']])
        self.check(f'수동 풀카운트: 대본 7구 모두 투구(클릭 {clicks})', len(s['acts']) >= 7, {'clicks': clicks, 'acts': len(s['acts']), 'floats': [f['text'] for f in s['floats']][-6:]})
        p.evaluate("()=>{G.autoTactic=true; if(typeof showTacticPanel==='function') showTacticPanel(false)}")

    def cleanup(self):
        p = self.p
        # 이닝 스킵
        n0 = self.start({'half': 'top', 'arm': 'hr'})
        self.wait(n0, lambda s: s['cur'] == 'homerun', 40)
        p.evaluate("()=>skipInning()")
        time.sleep(0.15)
        s = self.st(n0)
        f0 = s['frames']
        time.sleep(0.4)
        s = self.st(n0)
        self.check('정리: 이닝 스킵 → A급 · B급 · C급 즉시 걷힘', not s['cur'] and not s['fc'] and not s['banner'] and s['frames'] == f0, {'cur': s['cur'], 'frames': [f0, s['frames']], 'floats': s['nFloats']})
        # 경기 기권 버튼(재확인 창) → 걷힘 → 취소하면 재개, 같은 홈런이 다시 뜨는지 기록
        n0 = self.start({'half': 'top', 'arm': 'hr'})
        self.wait(n0, lambda s: s['cur'] == 'homerun', 40)
        p.locator('#c9-menu-toggle').click()
        time.sleep(0.35)
        p.locator('#c9-give-up').click()
        time.sleep(0.3)
        s = self.st(n0)
        quit_open = p.evaluate("()=>{const b=document.getElementById('c9-return-box'); return !!(b&&b.open)}")
        self.check('정리: 경기 기권 확인 창 → A급 걷힘 · 경기 정지', quit_open and not s['cur'] and not s['playing'] and s['nFloats'] == 0, {'open': quit_open, 'cur': s['cur'], 'playing': s['playing']})
        self.shot('forfeit_dialog')
        time.sleep(0.4)
        p.locator('#c9-return-box [data-action=cancel]').click()
        s = self.wait(n0, lambda s: s['playing'], 8)
        time.sleep(3.5)
        s = self.st(n0)
        n = len([x for x in s['log'] if x['key'] == 'homerun'])
        self.R['timing'].setdefault(self.size, {})['forfeit_cancel_resume_homerun_count'] = n
        self.check(f'정리: 기권 취소 → 재개(홈런 장면 {n}회 · 오류 없음)', s['playing'] and n <= 1 and not s['errbox'], {'n': n})
        # 백그라운드(pagehide) → 걷힘 → pageshow 재개 창 → 재개
        n0 = self.start({'half': 'top', 'arm': 'hr'})
        self.wait(n0, lambda s: s['cur'] == 'homerun', 40)
        p.evaluate("()=>{window.dispatchEvent(new Event('pagehide'))}")
        time.sleep(0.2)
        s = self.st(n0)
        self.check('정리: 백그라운드(pagehide) → A급 걷힘 · 경기 정지', not s['cur'] and not s['playing'], {'cur': s['cur'], 'playing': s['playing']})
        p.evaluate("()=>{window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))}")
        time.sleep(0.5)
        offer = p.evaluate("()=>{const b=document.getElementById('c9-return-box'); return !!(b&&b.open&&b.querySelector('[data-action=resume]'))}")
        if offer:
            time.sleep(0.4)
            p.locator('#c9-return-box [data-action=resume]').click()
        s = self.wait(n0, lambda s: s['playing'], 8)
        time.sleep(2.5)
        s = self.st(n0)
        self.check('정리: 복귀 → 재개 창 → 재개 · 오류 없음', offer and s['playing'] and not s['errbox'], {'offer': offer, 'playing': s['playing']})

    def walkoff(self):
        # 9회말 2:2 상대 홈런 → 끝내기(골든 윙) 끝까지 → 결과 화면 · 장면 정리
        ok, s, n0 = self.major('walkoff', {'half': 'bot', 'inning': 8, 's1': 2, 's2': 2, 'arm': 'hr'}, 'walkoff')
        s = self.wait(n0, lambda s: not s['playing'], 25)
        time.sleep(0.6)
        s = self.st(n0)
        m = [x for x in s['log'] if x['key'] == 'walkoff']
        self.check(f'walkoff: 결과 화면 전에 끝까지(최대 진행 {m and m[0]["maxS"]})', m and m[0]['maxS'] >= LEN['walkoff'] * 0.95, {'screen': s['screen']})
        self.check('walkoff: 경기 종료(종료 연출 → 결과) · 장면 정리', not s['playing'] and not s['cur'] and not s['fc'] and s['nFloats'] == 0, {'cur': s['cur'], 'n': s['nFloats'], 'screen': s['screen']})
        self.shot('result')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--url')
    ap.add_argument('--port', type=int, default=8962)
    ap.add_argument('--size', default='390x844,820x1180,1440x900,710x800,844x390,667x375,568x320')
    ap.add_argument('--full', default='390x844')
    ap.add_argument('--faces', default='390x844,1440x900')   # 히어로 얼굴(카드 · 유저캐 타자형 · 투수형) 사례를 돌릴 크기
    ap.add_argument('--shots', default=r'C:\Users\<user>\AppData\Local\Temp\claude\s\190213246551\scratchpad\v266\shots_A')
    ap.add_argument('--out')
    a = ap.parse_args()
    if not (8960 <= a.port <= 8969):
        sys.exit('포트는 8960~8969')
    Path(a.shots).mkdir(parents=True, exist_ok=True)
    srv = None
    url = a.url
    if not url:
        srv = serve(str(ROOT), a.port)
        url = f'http://127.0.0.1:{a.port}/game.html'
    html = urllib.request.urlopen(url, timeout=20).read().decode('utf-8', 'replace')
    if 'C9Major' not in html and '06-v266-major-fx.js' not in html:
        sys.exit('서빙된 문서에 v266 A급 모듈 표식이 없다 — 다른 판을 보고 있다: ' + url)
    R = {'url': url, 'checks': [], 'errors': [], 'timing': {}, 'durations': {}}
    T0 = time.time()
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=find_chrome(), args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
            for size in [x for x in a.size.split(',') if x]:
                t1 = time.time()
                w, h = map(int, size.split('x'))
                phone_land = size not in SPEC and w > h and h < 500   # 가로 폰 — 모바일 문맥(터치 · 기기 배율 2)
                ctx = br.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2 if w < 1000 else 1,
                                     has_touch=w < 1000, is_mobile=phone_land)
                pg = ctx.new_page()
                errs = []
                pg.on('pageerror', lambda e, errs=errs: errs.append(str(e)))
                pg.goto(url, wait_until='load')
                pg.wait_for_function("()=>typeof startGame==='function' && window.C9Major", timeout=60000)
                pg.wait_for_timeout(1200)
                pg.evaluate(BOOT)
                pg.wait_for_function("()=>gamePlaying", timeout=20000)
                pg.evaluate(INSTALL)
                run = Run(pg, size, a.shots, R)
                try:
                    if size in SPEC:
                        run.a_events()
                        if size in a.faces.split(','):
                            run.hero_faces()
                        if size == a.full:
                            run.full_extra()
                        run.walkoff()
                    else:
                        run.landscape()   # 표 밖 화면 — 띠에 맞춘 축소 · 겹침(자동 · 수동)
                except Exception:
                    R['errors'].append({'size': size, 'trace': traceback.format_exc()})
                    print(traceback.format_exc(), flush=True)
                eb = pg.evaluate("()=>(document.getElementById('dev-errbox')||{}).innerText||''")
                run.check('페이지 오류 없음', not errs and not eb, {'pageerror': errs[:5], 'errbox': eb[:400]})
                R['durations'][size] = round(time.time() - t1, 1)
                print(f'[{size}] {R["durations"][size]} s', flush=True)
                ctx.close()
            br.close()
    finally:
        if srv:
            srv.shutdown()
    R['durations']['total'] = round(time.time() - T0, 1)
    fails = [c for c in R['checks'] if not c['ok']]
    R['summary'] = {'checks': len(R['checks']), 'fail': len(fails), 'errors': len(R['errors'])}
    print(json.dumps({'summary': R['summary'], 'timing': R['timing'], 'durations': R['durations']}, ensure_ascii=False, indent=1))
    if a.out:
        Path(a.out).write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding='utf-8')
    sys.exit(1 if fails or R['errors'] else 0)


if __name__ == '__main__':
    main()
