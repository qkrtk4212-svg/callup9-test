# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v192.py — 경기 화면/수동입력 회귀

v192 회귀 대상(※ v193~v194 요구 변경 이관 포함):
  ① v194 이관: 기본 카메라 = 제품 기본 배율(idleZoom), 같은 중심 유지
     (v227 [감사] 여기 적혀 있던 '220%'·'2.20' 은 v194 당시 숫자다. v197/v198 이후 폰 1.50 · PC 1.40,
      src/06-render.js CAM_IDLE_ZOOM·idleZoom. 단정은 v215 부터 이미 idleZoom() 기준.)
  ② 전술창+중계 3줄 이상(v201: 3줄은 최소). v193부터 패널은 자연 높이이며 렌더 캔버스/카메라만 이닝 간 고정
  ③ 중계창 최대 올림: 구 펜스 하한을 넘어 더 올릴 수 있음
  ④ v194 이관: 합성풍경/레터박스 없이 현재 visible field를 원본 맵이 cover하는 동적 줌 하한
     (기본 구장 'empty' 1000×1000 맵에서 cover 를 재는 곳은 여기뿐이다 — v194 는 'pro', v195 는 'dome')
  ⑤ 외야 타구 카메라 줌아웃 후 기본 배율 복귀
  ⑥ 라이브 삼진 결과 연출이 결정구를 다시 던지지 않음
  ⑦ 히트앤런에서도 수동 타격 입력 경로 유지, live 상태를 매 구 재평가
  ⑧ 캔버스 선할당 직후 동기 repaint되어 투명/빈 프레임을 남기지 않음
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _game_harness import serve, enter_game, wait_panel, settle_layout

VIEWS=[('m360',360,730,3),('mobile',430,932,2),('pc',1920,1080,1)]
if os.environ.get('V192_ONLY'):
    VIEWS=[v for v in VIEWS if v[0]==os.environ['V192_ONLY']]
PORT=9992

MET="""()=>{const sg=document.getElementById('s-game'),f=document.querySelector('#s-game .field-w'),w=document.getElementById('cw-wrap'),cw=document.querySelector('#s-game .cw'),h=document.getElementById('cw-handle'),p=document.getElementById('tactic-panel'); const cs=getComputedStyle(cw),gap=parseFloat(cs.rowGap||cs.gap)||0,pad=(parseFloat(cs.paddingTop)||0)+(parseFloat(cs.paddingBottom)||0),lh=cwLineHeight(cw),cmin=Math.round(lh*3+gap*2+pad); const b=p.querySelector('.tactic-body'),eff=effectiveViewZoom(); return {gh:Math.round(sg.getBoundingClientRect().height),field:Math.round(f.getBoundingClientRect().height),wrap:Math.round(w.getBoundingClientRect().height),cw:Math.round(cw.getBoundingClientRect().height),cwMin:cmin,hh:Math.round(h.getBoundingClientRect().height),panel:Math.round(p.getBoundingClientRect().height),body:Math.round(b.getBoundingClientRect().height),nat:tacBodyNat(b),cam:+camZoom.toFixed(3),idle:idleZoom(),zmin:_zoomMinDyn,viewMin:_viewZoomMin,eff,uz:+userZoom.toFixed(3),ui:document.getElementById('zoom-lv').textContent,idleUi:Math.round(idleZoom()*100)+'%',cvW,cvH,bg:bgScale,bgX,bgY,vis:_visibleFieldH,cover:_coverFieldH,wide:!!document.getElementById('s-game').classList.contains('wide-game'),mapW:((typeof _mapW!=='undefined')?_mapW:BG_W)*bgScale*eff,mapH:((typeof _mapH!=='undefined')?_mapH:BG_H)*bgScale*eff,fenceMin:(typeof fenceMinFieldH==='function'?fenceMinFieldH():0),fieldMin:fieldMinPx(sg.getBoundingClientRect().height)};}"""

# ⚠ v215: '기본 220%' 는 v197/v198 이 **150% 로 바꿨다**(src/06-render.js: const CAM_IDLE_ZOOM = 1.50).
#   숫자를 다시 못 박지 않고 제품이 선언한 CAM_IDLE_ZOOM 과 비교한다 —
#   계약의 뜻은 '기본 시점으로 돌아온다' 이지 '그 값이 2.20 이다' 가 아니었다.
def main():
    from playwright.sync_api import sync_playwright
    # v214: OS 표준 경로까지 넓힌다(정본 verify/_chrome.py).
    import shutil as _sh
    cb=next((p for p in (os.environ.get('CHROME_BIN'),
                         _sh.which('chromium'), _sh.which('google-chrome'), _sh.which('chrome'),
                         r'C:/Program Files/Google/Chrome/Application/chrome.exe',
                         r'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
                         '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                         '/opt/pw-browsers/chromium-1194/chrome-linux/chrome')
             if p and os.path.exists(p)),
            '/opt/pw-browsers/chromium-1194/chrome-linux/chrome')
    if not os.path.exists(cb): print('Chromium 없음'); return 3
    root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    #  v227 [감사] 뷰가 0개면(V192_ONLY 오타 등) 검사 0건으로 '통과 0 / 실패 0' 종료코드 0 이었다 — 표본 0 은 통과가 아니다.
    if not VIEWS:
        print(f"  ❌ 잴 뷰가 없다 — V192_ONLY={os.environ.get('V192_ONLY')!r}"); return 1
    srv=serve(root,PORT); okn=[]; fails=[]
    #  v227 [감사] 표본 0 / 대상 없음은 ✅ 로 세지 않고 ⏭ SKIP 으로 따로 찍는다.
    skips=[]
    def ck(view,name,cond,detail=''):
        (okn if cond else fails).append(f'[{view}] {name}'+(f' — {detail}' if detail and not cond else ''))
    try:
      with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path=cb,args=['--no-sandbox','--disable-dev-shm-usage'])
        for vn,vw,vh,ds in VIEWS:
          ctx=br.new_context(viewport={'width':vw,'height':vh},device_scale_factor=ds)
          pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
          pg.goto(f'http://127.0.0.1:{PORT}/game.html',wait_until='load'); pg.wait_for_timeout(1300)
          pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
          if not enter_game(pg,20000): ck(vn,'⓪ 경기 진입',False); ctx.close(); continue
          ck(vn,'⓪ 경기 진입',True); ck(vn,'⓪ 전술창 등장',wait_panel(pg,12000))
          settle_layout(pg,tries=50,step=80)
          m0=pg.evaluate(MET)
          # v227 [감사] 검사 이름 정정만 — '2.20'·'정확히 3줄' 은 낡은 숫자였고 단정은 이미 idleZoom()·'≥ cwMin' 이었다.
          ck(vn,'① 기본 카메라 = idleZoom(v194 이관)',abs(m0['cam']-m0['idle'])<=.02 and m0['ui']==m0.get('idleUi', m0['ui']),str(m0))
          ck(vn,'② 전술본문 자연 높이(v193 이관)',abs(m0['body']-m0['nat'])<=4,str(m0))
          ck(vn,'② 중계 3줄 이상(v201)',m0['cw']>=m0['cwMin']-6,str(m0))
          ck(vn,'② 전술창+3줄 래퍼',abs(m0['wrap']-(m0['hh']+m0['cw']+m0['panel']))<=6,str(m0))

          # inning transition: mini reserve must prevent field/camera reframe
          before=pg.evaluate(MET)
          pg.evaluate("()=>skipInning()")
          pg.wait_for_timeout(4600); wait_panel(pg,10000); settle_layout(pg,tries=60,step=90)
          after=pg.evaluate(MET)
          # v193: 필드는 패널 자연 높이에 맞춰 달라져도 렌더 캔버스/맵/카메라는 고정된다.
          ck(vn,'② 이닝 전환 렌더 캔버스 고정',after['cvW']==before['cvW'] and after['cvH']==before['cvH'],str((before,after)))
          ck(vn,'② 이닝 전환 맵/카메라 고정',abs(after['cam']-before['cam'])<=.02 and abs(after['bg']-before['bg'])<1e-4 and abs(after['bgX']-before['bgX'])<=1 and abs(after['bgY']-before['bgY'])<=1,str((before,after)))
          ck(vn,'② 이닝 후 중계 3줄',after['cw']>=after['cwMin']-6,str(after))
          ck(vn,'② 이닝 후 전술본문 자연 높이',abs(after['body']-after['nat'])<=4,str(after))

          # drag farther than legacy fence bound
          pg.evaluate("()=>{const sg=document.getElementById('s-game'); cwSetUserHeight(sg.getBoundingClientRect().height*0.78);}")
          pg.wait_for_timeout(250)
          up=pg.evaluate(MET)
          ck(vn,'③ 최대 올림 시각 하한 준수',up['field']>=up['fieldMin']-2,str(up))
          # ⚠ v215: wide-game(v196) 에는 **핸들이 없다**
          #   (styles/22-character-camera.css: `#s-game.wide-game .cw-handle{display:none}`).
          #   가로 배치에서 중계는 필드 옆에 붙어 세로 드래그의 대상이 아니므로,
          #   '중계를 끝까지 올리면 필드가 옛 펜스 하한 아래로 내려간다'는 물음 자체가 성립하지 않는다.
          #   (v185 ⑥ 과 같은 근거다.)
          #   v227 [감사] 예전엔 여기서 ck(…, True) 로 '통과' 1건을 찍었다 — 아무것도 재지 않은 자리 표시였다.
          #   이제 ⏭ SKIP 으로만 찍고 통과 수에 넣지 않는다.
          if up.get('wide'):
              skips.append(f'[{vn}] ③ 구 펜스 하한보다 더 올림 — wide-game(v196)은 중계 드래그가 없다(표본 0)')
          elif up['fenceMin']>up['fieldMin']+10:
              ck(vn,'③ 구 펜스 하한보다 더 올림',up['field']<up['fenceMin']-4,str(up))
          else:
              # v227 [감사] 이 갈래는 아무것도 안 찍고 조용히 지나갔다 — 구 펜스 하한이 시각 하한과 붙어 있으면 물음이 없다.
              skips.append(f"[{vn}] ③ 구 펜스 하한보다 더 올림 — 펜스 하한 {up['fenceMin']} ≤ 시각 하한 {up['fieldMin']}+10(표본 0)")
          pg.evaluate("()=>{_fieldUser=false;_fieldH=0;layoutGameColumn();}"); pg.wait_for_timeout(900); settle_layout(pg)

          # v194 이관: 최대 축소는 원본 전체 contain이 아니라 visible field를 빈틈없이 덮는 cover 하한
          # v238 [신규맵]: 월드(3072)로 넓어져 하한까지 네 번으로는 닿지 않는다(한 번에 ÷1.25) — 닿을 때까지 누른다(넉넉히 14번).
          pg.evaluate("()=>{resetView(); for(let i=0;i<14;i++) zoomOut();}"); pg.wait_for_timeout(1800)
          zm=pg.evaluate(MET)
          ck(vn,'④ 동적 cover 줌 하한 도달',abs(zm['uz']-zm['zmin'])<=.012 and abs(zm['eff']-zm['viewMin'])<=.015,str(zm))
          # ⚠ v215: cover 기준이 **_coverFieldH 로 옮겨갔다**(v195, src/06-render.js:965).
          #   ".gctrl 은 화면 하단을 가로 전체로 덮는 불투명 UI이므로 그 뒤의 맵까지
          #    억지로 채우느라 줌아웃을 조기에 막지 않는다."
          #   _visibleFieldH 로 재면 gctrl 뒤의 보이지도 않는 띠를 여백이라 부르게 된다.
          _cov=zm.get('cover') or zm['vis']
          ck(vn,'④ 축소 여백 없음(cover)',zm['mapW']>=zm['cvW']-3 and zm['mapH']>=_cov-3 and (abs(zm['mapW']-zm['cvW'])<=5 or abs(zm['mapH']-_cov)<=5),str(zm))
          ck(vn,'④ 합성 풍경 제거',pg.evaluate("()=>typeof sceneryBuf==='undefined'"),str(zm))
          pg.evaluate("()=>resetView()"); pg.wait_for_timeout(700)

          # outfield camera track
          pg.evaluate("()=>{camToIdle(1);}"); pg.wait_for_timeout(80)
          pg.evaluate("()=>camFollowBall(FHOME.cf.x,FHOME.cf.y,180,'플라이볼')"); pg.wait_for_timeout(300)
          zz=pg.evaluate("()=>({z:camZoom,ui:document.getElementById('zoom-lv').textContent,"
                     "idle:+idleZoom().toFixed(4),idleUi:Math.round(idleZoom()*100)+'%'})")
          z_out=zz['z']
          ck(vn,'⑤ 외야 타구 줌아웃',z_out < zz['idle']*0.977 and zz['ui']!=zz['idleUi'],str(zz))
          pg.evaluate("()=>camToIdle(180)"); pg.wait_for_timeout(320)
          z_back=pg.evaluate("()=>camZoom")
          ck(vn,'⑤ 외야 타구 후 기본 배율 복귀',abs(z_back-zz['idle'])<=.03,f"{z_back:.3f} vs {zz['idle']}")

          # strikeout no duplicate ballArc in live result path
          ks=pg.evaluate("""async()=>{const orig=ballArc,gs=gameSpeed;let n=0;gameSpeed=3;ballArc=async()=>{n++;};try{await animateStrikeout(true);const live=n;await animateStrikeout(false);const legacy=n-live;return {live,legacy,pass:String(playEvent).includes('animateStrikeout(!!event._liveBuildup)')};}finally{ballArc=orig;gameSpeed=gs;resetFieldVisual();}}""")
          ck(vn,'⑥ 라이브 삼진 추가 투구 0',ks['live']==0 and ks['legacy']==1 and ks['pass'],str(ks))

          # manual flow: source contract + actual playAtBatLive runtime hooks.
          manual=pg.evaluate("""async()=>{
            const s=String(playAtBatLive),a=String(animatePitchLight);
            const oldGuess=choosePitchGuess,oldPitch=choosePitch,oldRes=ppResolvePitch,oldCt=ppResolveContact,oldAnim=animatePitchLight;
            const oldAuto=G.autoTactic,oldSkip=gameSkipped,oldInn=inningSkip;
            let batCalls=0,pitCalls=0;
            try{
              G.autoTactic=false;gameSkipped=false;inningSkip=false;
              choosePitchGuess=async()=>{batCalls++;return null;};
              choosePitch=async()=>{pitCalls++;return {pitchType:'직구',course:'한가운데',manual:true,power:false};};
              ppResolvePitch=()=>({kind:'inplay',weak:false});
              ppResolveContact=()=>({out:false,type:'1루타'});
              animatePitchLight=async()=>{};
              const b={name:'T',atk:60,spd:60},p={name:'P',def:60,stamina:100,pitches:[{type:'직구',arch:'파워C',mastery:'C'}]};
              await playAtBatLive({...b},{...p,pitches:p.pitches.map(x=>({...x}))},[{name:'R',spd:60},null,null],{tactic:'히트앤런',isBot:false,userTurn:true,outs:0,inning:0,score:{s1:0,s2:0}});
              await playAtBatLive({...b},{...p,pitches:p.pitches.map(x=>({...x}))},[null,null,null],{tactic:'강공',isBot:true,userTurn:true,outs:0,inning:0,score:{s1:0,s2:0}});
              return {noHAR:s.indexOf('!hitAndRun')<0,dynamic:s.indexOf('liveNow()')>=0,hold:a.indexOf('holdAtPlate')>=0,batCalls,pitCalls};
            }finally{choosePitchGuess=oldGuess;choosePitch=oldPitch;ppResolvePitch=oldRes;ppResolveContact=oldCt;animatePitchLight=oldAnim;G.autoTactic=oldAuto;gameSkipped=oldSkip;inningSkip=oldInn;resetFieldVisual();}
          }""")
          ck(vn,'⑦ 히트앤런 수동 타격 실제 호출',manual['noHAR'] and manual['batCalls']>=1,str(manual))
          ck(vn,'⑦ 수동 수비 투구 실제 호출',manual['pitCalls']>=1,str(manual))
          ck(vn,'⑦ 스킵/자동 상태 매 구 재평가',manual['dynamic'],str(manual))
          ck(vn,'⑥ 결정구 홈 근처 유지',manual['hold'],str(manual))

          # prealloc must repaint synchronously: canvas alpha must be opaque immediately after return
          paint=pg.evaluate("""()=>{const h=document.querySelector('#s-game .field-w').getBoundingClientRect().height;fieldBufPrealloc(Math.max(120,h-18));const x=Math.max(0,Math.min(cvW-1,(cvW/2)|0)),y=Math.max(0,Math.min(cvH-1,(cvH/2)|0));const a=ctx.getImageData(x,y,1,1).data[3];_bufLockUntil=0;_forceResync=true;syncSize();drawScene(false);return {alpha:a,w:cvW,h:cvH};}""")
          ck(vn,'⑧ 선할당 직후 빈 캔버스 없음',paint['alpha']==255,str(paint))
          ck(vn,'JS 오류 0',not errs,str(errs[:3]))
          ctx.close()
        br.close()
    finally: srv.shutdown()
    for x in okn: print('  ✅ '+x)
    for x in skips: print('  ⏭ SKIP '+x)
    for x in fails: print('  ❌ '+x)
    print(f'\n═══ 통과 {len(okn)} / 실패 {len(fails)}'+(f' / SKIP {len(skips)}' if skips else '')+' ═══')
    return 1 if fails else 0

if __name__=='__main__': raise SystemExit(main())
