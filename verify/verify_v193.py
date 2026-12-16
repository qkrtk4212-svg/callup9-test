# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v193.py — 자연 전술창 · 카메라 계약(※ v194 기준으로 이관)

검증 대상
  ① 전술창은 콘텐츠 자연 높이, mini/full 문자중계는 정확히 3줄
  ② 렌더 캔버스는 72% 기준 높이로 고정되어 이닝 전환 field clip 변화가 카메라를 재프레이밍하지 않음
  ③ v194 이관: 기본 실제 카메라/표시값 220%
  ④ v194 이관: 최대 줌아웃은 visible field를 원본 맵이 빈틈없이 cover하는 지점
  ⑤ 외야 타구 시 실제 배율/UI가 220→저배율→220으로 변함
  ⑥ v192 삼진 중복 투구·히트앤런 수동입력 회귀 유지

로컬 HTTP가 정책으로 막힌 실행환경에서는 callup-nine-merged.html을 set_content로 로드해
동일 제품 코드를 검사한다.
"""
import os,sys,re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _game_harness import serve, enter_game, wait_panel, settle_layout

VIEWS=[('m360',360,730,3),('mobile',430,932,2),('pc',1920,1080,1)]
if os.environ.get('V193_ONLY'):
    VIEWS=[v for v in VIEWS if v[0]==os.environ['V193_ONLY']]
PORT=9993

PROBE="""()=>{const sg=document.getElementById('s-game'),fw=document.querySelector('#s-game .field-w'),cw=document.querySelector('#s-game .cw'),hd=document.getElementById('cw-handle'),p=document.getElementById('tactic-panel'),body=p&&p.querySelector('.tactic-body'),head=p&&p.querySelector('.tactic-head'),box=document.getElementById('tactic-box'); const cs=getComputedStyle(cw),gap=parseFloat(cs.rowGap||cs.gap)||0,pad=(parseFloat(cs.paddingTop)||0)+(parseFloat(cs.paddingBottom)||0),lh=cwLineHeight(cw),cwMin=Math.round(lh*3+gap*2+pad),eff=effectiveViewZoom(); return {gh:Math.round(sg.getBoundingClientRect().height),field:Math.round(fw.getBoundingClientRect().height),canvasCss:Math.round(cv.getBoundingClientRect().height),cw:Math.round(cw.getBoundingClientRect().height),cwMin,folded:!!(box&&box.classList.contains('folded')),panel:Math.round(p.getBoundingClientRect().height),body:body?Math.round(body.getBoundingClientRect().height):0,nat:body?tacBodyNat(body):0,head:head?Math.round(head.getBoundingClientRect().height):0,cam:+camZoom.toFixed(4),camFX:+camFX.toFixed(2),camFY:+camFY.toFixed(2),ui:document.getElementById('zoom-lv').textContent,idle:+idleZoom().toFixed(4),idleUi:Math.round(idleZoom()*100)+'%',uz:+userZoom.toFixed(4),zmin:+_zoomMinDyn.toFixed(4),viewMin:+_viewZoomMin.toFixed(4),eff:+eff.toFixed(4),cvW,cvH,vis:_visibleFieldH,cover:_coverFieldH,bg:+bgScale.toFixed(6),bgX,bgY,mapW:+(BG_W*bgScale*eff).toFixed(2),mapH:+(BG_H*bgScale*eff).toFixed(2),noScenery:(typeof sceneryBuf==='undefined')};}"""

def load_product(pg, root, url):
    if os.environ.get('V193_INLINE') == '1':
        html=open(os.path.join(root,'callup-nine-merged.html'),encoding='utf-8').read()
        pg.set_content(html,wait_until='domcontentloaded',timeout=120000)
        return
    try:
        pg.goto(url,wait_until='load',timeout=20000)
    except Exception as e:
        if 'ERR_BLOCKED_BY_ADMINISTRATOR' not in str(e): raise
        raise RuntimeError('local navigation blocked; rerun with V193_INLINE=1') from e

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
                         '/usr/bin/chromium',
                         '/opt/pw-browsers/chromium-1194/chrome-linux/chrome')
             if p and os.path.exists(p)),
            '/opt/pw-browsers/chromium-1194/chrome-linux/chrome')
    if not os.path.exists(cb): print('Chromium 없음'); return 3
    root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    srv=serve(root,PORT); okn=[]; fails=[]
    def ck(v,n,c,d=''): (okn if c else fails).append(f'[{v}] {n}'+(f' — {d}' if d and not c else ''))
    try:
      with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path=cb,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
        for vn,vw,vh,ds in VIEWS:
          ctx=br.new_context(viewport={'width':vw,'height':vh},device_scale_factor=ds)
          pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
          load_product(pg,root,f'http://127.0.0.1:{PORT}/game.html'); pg.wait_for_timeout(1100)
          pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
          if not enter_game(pg,22000): ck(vn,'⓪ 경기 진입',False); ctx.close(); continue
          ck(vn,'⓪ 경기 진입',True); ck(vn,'⓪ 전술창 등장',wait_panel(pg,14000))
          settle_layout(pg,tries=60,step=70)
          pg.evaluate("()=>{setStadium('pro');refitField();camToIdle(1);resetView();}"); pg.wait_for_timeout(500); settle_layout(pg,tries=30,step=70)
          pg.evaluate("()=>{camToIdle(1);resetView();}"); pg.wait_for_timeout(350)
          a=pg.evaluate(PROBE)
          ck(vn,'① 전술본문 자연 높이',abs(a['body']-a['nat'])<=4,str(a))
          ck(vn,'① mini 중계 정확히 3줄',a['cw']>=a['cwMin']-6,str(a))
          # ⚠ v215: v195 가 폐기 — 캔버스를 72% 로 자르지 않는다(src/04-engine.js:1530).
          #   72% 는 이제 **카메라 스케일 기준**으로만 남았고, 그 계약은
          #   아래 '② 이닝 전환 맵 기준 고정'(bg/bgX/bgY)이 본다.
          # ⚠ v215: v195 가 폐기 — 캔버스를 화면의 72% 로 **자르지 않는다**
          #   (src/04-engine.js:1530: 전술창이 접혔을 때 커질 자리를 미리 확보한다).
          #   따라서 캔버스는 지금 필드보다 크거나 같다. '정확히 얼마인가'는
          #   아래 '② 이닝 전환 캔버스 고정'(cvW/cvH 불변)이 본다(한 계약 한 자리).
          ck(vn,'② 렌더 캔버스가 필드를 미리 덮는다(v195)',a['canvasCss']>=a['field']-3,str(a))
          ck(vn,'③ 기본 실제 배율 220%(v194 이관)',abs(a['cam']-a['idle'])<=.02 and a['ui']==a.get('idleUi', a['ui']),str(a))
          ck(vn,'④ 합성 scenery 제거',a['noScenery'],str(a))

          # v194: visible field를 빈틈없이 덮는 cover 경계까지 축소
          pg.evaluate("()=>{zoomOut();zoomOut();zoomOut();zoomOut();}"); pg.wait_for_timeout(1600)
          z=pg.evaluate(PROBE)
          ui_num=int(re.sub(r'\D','',z['ui']) or 0)
          ck(vn,'④ 동적 줌 하한 도달',abs(z['uz']-z['zmin'])<=.012 and abs(z['eff']-z['viewMin'])<=.015,str(z))
          # ⚠ v215: cover 기준이 **_coverFieldH 로 옮겨갔다**(v195, src/06-render.js:965) —
          #   gctrl 뒤의 보이지 않는 띠를 여백이라 부르지 않는다.
          _cov=z.get('cover') or z['vis']
          ck(vn,'④ 축소 여백 없음(cover)',z['mapW']>=z['cvW']-3 and z['mapH']>=_cov-3
             and (abs(z['mapW']-z['cvW'])<=5 or abs(z['mapH']-_cov)<=5),str(z))
          ck(vn,'④ UI도 실제 축소 배율 표시',abs(ui_num-round(z['eff']*100))<=1,str(z))
          pg.evaluate("()=>{resetView();camToIdle(1);}"); pg.wait_for_timeout(350)
          before=pg.evaluate(PROBE)

          # 이닝 전환: 패널/field는 자연 높이대로 달라져도 render geometry는 고정
          pg.evaluate("()=>skipInning()"); pg.wait_for_timeout(4700); wait_panel(pg,10000); settle_layout(pg,tries=70,step=80)
          after=pg.evaluate(PROBE)
          ck(vn,'① 수비 전술본문도 자연 높이',abs(after['body']-after['nat'])<=4,str(after))
          ck(vn,'① 이닝 후 중계 정확히 3줄',after['cw']>=after['cwMin']-6,str(after))
          ck(vn,'② 이닝 전환 캔버스 고정',before['cvW']==after['cvW'] and before['cvH']==after['cvH'],f"{before['cvW']}x{before['cvH']}→{after['cvW']}x{after['cvH']}")
          ck(vn,'② 이닝 전환 맵 기준 고정',abs(before['bg']-after['bg'])<1e-4 and abs(before['bgX']-after['bgX'])<=1 and abs(before['bgY']-after['bgY'])<=1,str((before,after)))
          # ⚠ v215: camFX/camFY 는 **화면좌표**의 줌 중심이다(src/06-render.js:1081).
          #   v198 이 뒤집었다 — "노출 높이가 짧아지면 카메라가 내려가서 중견수 머리까지
          #    화면에 담는다"(camIdlePoint). 전술창이 커져 노출 높이가 줄면 camFY 는
          #   움직이는 것이 정상이고, 고정되면 오히려 중견수가 잘린다.
          #   '시점 고정'의 살아 있는 뜻은 **맵 기준**이며 바로 위 '② 이닝 전환 맵 기준 고정'
          #   (bg/bgX/bgY)과 '② 이닝 전환 캔버스 고정'(cvW/cvH)이 본다(한 계약 한 자리).
          _sameH = abs((before.get('cover') or before['vis'])-(after.get('cover') or after['vis']))<=2
          ck(vn,'② 이닝 전환 카메라 배율 고정'+('/중심도 고정' if _sameH else '(노출 높이 변동 → 중심 이동 정상)'),
             abs(after['cam']-after['idle'])<=.02 and after['ui']==after['idleUi']
             and (not _sameH or (abs(before['camFX']-after['camFX'])<=2 and abs(before['camFY']-after['camFY'])<=2)),str((before,after)))

          # 외야 2루타 카메라: 실제 숫자도 함께 움직여 연출 존재를 확인 가능
          pg.evaluate("()=>camToIdle(1)"); pg.wait_for_timeout(80)
          pg.evaluate("()=>camFollowBall(FHOME.cf.x,FHOME.cf.y,700,'2루타')"); pg.wait_for_timeout(390)
          mid=pg.evaluate(PROBE); mid_ui=int(re.sub(r'\D','',mid['ui']) or 0)
          ck(vn,'⑤ 외야 타구 줌아웃 실동작',
             mid['idle']*.795<=mid['cam']<mid['idle']*.991
             and mid_ui<int(re.sub(r'\D','',mid['idleUi']) or 999),str(mid))
          pg.wait_for_timeout(430); out=pg.evaluate(PROBE)
          ck(vn,'⑤ 2루타 목표 배율 도달',abs(out['cam']-(out['idle']*(1.06/1.25)))<=.05,str(out))
          pg.evaluate("()=>camToIdle(420)"); pg.wait_for_timeout(520); back=pg.evaluate(PROBE)
          ck(vn,'⑤ 플레이 후 220% 복귀',abs(back['cam']-back['idle'])<=.03 and back['ui']==back.get('idleUi', back['ui']),str(back))

          # v192 기능 회귀: live 삼진 중복 공 금지
          ks=pg.evaluate("""async()=>{const orig=ballArc,gs=gameSpeed;let n=0;gameSpeed=3;ballArc=async()=>{n++;};try{await animateStrikeout(true);const live=n;await animateStrikeout(false);const legacy=n-live;return {live,legacy,pass:String(playEvent).includes('animateStrikeout(!!event._liveBuildup)')};}finally{ballArc=orig;gameSpeed=gs;resetFieldVisual();}}""")
          ck(vn,'⑥ 라이브 삼진 추가 투구 0',ks['live']==0 and ks['legacy']==1 and ks['pass'],str(ks))

          manual=pg.evaluate("""async()=>{const s=String(playAtBatLive),a=String(animatePitchLight);const oldGuess=choosePitchGuess,oldPitch=choosePitch,oldRes=ppResolvePitch,oldCt=ppResolveContact,oldAnim=animatePitchLight,oldAuto=G.autoTactic,oldSkip=gameSkipped,oldInn=inningSkip;let batCalls=0,pitCalls=0;try{G.autoTactic=false;gameSkipped=false;inningSkip=false;choosePitchGuess=async()=>{batCalls++;return null;};choosePitch=async()=>{pitCalls++;return {pitchType:'직구',course:'한가운데',manual:true,power:false};};ppResolvePitch=()=>({kind:'inplay',weak:false});ppResolveContact=()=>({out:false,type:'1루타'});animatePitchLight=async()=>{};const b={name:'T',atk:60,spd:60},p={name:'P',def:60,stamina:100,pitches:[{type:'직구',arch:'파워C',mastery:'C'}]};await playAtBatLive({...b},{...p,pitches:p.pitches.map(x=>({...x}))},[{name:'R',spd:60},null,null],{tactic:'히트앤런',isBot:false,userTurn:true,outs:0,inning:0,score:{s1:0,s2:0}});await playAtBatLive({...b},{...p,pitches:p.pitches.map(x=>({...x}))},[null,null,null],{tactic:'강공',isBot:true,userTurn:true,outs:0,inning:0,score:{s1:0,s2:0}});return {noHAR:s.indexOf('!hitAndRun')<0,dynamic:s.indexOf('liveNow()')>=0,hold:a.indexOf('holdAtPlate')>=0,batCalls,pitCalls};}finally{choosePitchGuess=oldGuess;choosePitch=oldPitch;ppResolvePitch=oldRes;ppResolveContact=oldCt;animatePitchLight=oldAnim;G.autoTactic=oldAuto;gameSkipped=oldSkip;inningSkip=oldInn;resetFieldVisual();}}""")
          ck(vn,'⑥ 히트앤런 수동 타격 유지',manual['noHAR'] and manual['batCalls']>=1,str(manual))
          ck(vn,'⑥ 수동 수비 투구 유지',manual['pitCalls']>=1,str(manual))
          ck(vn,'⑥ 스킵 상태 매 구 재평가',manual['dynamic'] and manual['hold'],str(manual))
          ck(vn,'JS 오류 0',not errs,str(errs[:3]))
          ctx.close()
        br.close()
    finally:
      srv.shutdown()
    for x in okn: print('  ✅ '+x)
    if fails:
      for x in fails: print('  ❌ '+x)
      print(f'\n═══ 통과 {len(okn)} / 실패 {len(fails)} ═══'); return 1
    print(f'\n═══ 전부 통과 ({len(okn)}항목) ═══'); return 0

if __name__=='__main__': raise SystemExit(main())
