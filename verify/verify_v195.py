# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v195.py — 첫 녹색 노출 제거 · 최대 무공백 줌아웃 · fold→이닝스킵 3줄 보존

v195 신규 계약
  ① 경기 진입 첫 페인트에서 .field-w의 옛 녹색 fallback이 노출되지 않는다.
     canvas는 전술창이 접혔을 때 가능한 최대 field-w까지 viewport별로 선확보한다.
  ② 최대 줌아웃은 화면에 실제로 노출되는 맵 영역을 기준으로 한 정확한 cover 하한이다.
     하단 전폭 .gctrl은 불투명 UI이므로 그 뒤는 cover 대상에서 제외한다.
     한 축은 경계에 거의 맞닿아 더 줄이면 즉시 공백이 생기는 지점이어야 한다.
  ③ 투수 전술창을 fold한 뒤 이닝 스킵으로 타자 전술창으로 넘어가도
     fold 상태와 무관하게 문자중계는 정확히 3줄이며 field+wrap=gameH를 유지한다.
  ④ 기본 실제 카메라 220% 및 전술창 자연 높이 계약은 유지한다.
"""
import os, sys, re, mimetypes
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _game_harness import enter_game, wait_panel, settle_layout

VIEWS=[('m360',360,730,3),('mobile',430,932,2),('pc',1920,1080,1)]
if os.environ.get('V195_ONLY'):
    VIEWS=[v for v in VIEWS if v[0]==os.environ['V195_ONLY']]

ROOT=Path(__file__).resolve().parent.parent
HTML=(ROOT/'game.html').read_text(encoding='utf-8').replace('<head>','<head><base href="http://callup.local/">',1)

PROBE="""()=>{const sg=document.getElementById('s-game'),fw=document.querySelector('#s-game .field-w'),cw=document.querySelector('#s-game .cw'),w=document.getElementById('cw-wrap'),p=document.getElementById('tactic-panel'),body=p&&p.querySelector('.tactic-body'),box=document.getElementById('tactic-box'),cv=document.getElementById('field-canvas'),gc=document.querySelector('#s-game .gctrl');const cs=getComputedStyle(cw),gap=parseFloat(cs.rowGap||cs.gap)||0,pad=(parseFloat(cs.paddingTop)||0)+(parseFloat(cs.paddingBottom)||0),lh=cwLineHeight(cw),cwMin=Math.round(lh*3+gap*2+pad),fr=fw.getBoundingClientRect(),cr=cv.getBoundingClientRect(),gr=gc.getBoundingClientRect();return {gh:Math.round(sg.getBoundingClientRect().height),field:Math.round(fr.height),wrap:Math.round(w.getBoundingClientRect().height),canvas:Math.round(cr.height),cw:Math.round(cw.getBoundingClientRect().height),cwMin,panel:Math.round(p.getBoundingClientRect().height),body:+body.getBoundingClientRect().height.toFixed(2),nat:tacBodyNat(body),folded:!!box.classList.contains('folded'),view:_tacticView,title:document.getElementById('tactic-title').textContent,info:document.getElementById('game-info').textContent,cam:+camZoom.toFixed(4),ui:document.getElementById('zoom-lv').textContent,idle:+idleZoom().toFixed(4),wide:!!document.getElementById('s-game').classList.contains('wide-game'),idleUi:Math.round(idleZoom()*100)+'%',uz:+userZoom.toFixed(5),zmin:+_zoomMinDyn.toFixed(5),viewMin:+_viewZoomMin.toFixed(5),vis:_visibleFieldH,cover:_coverFieldH,cvW,cvH,fieldBg:getComputedStyle(fw).backgroundColor,gctrlBg:getComputedStyle(gc).backgroundColor,gctrlTop:+(gr.top-fr.top).toFixed(2),gctrlH:+gr.height.toFixed(2),viewState:window.__viewState||null};}"""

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
    okn=[]; fails=[]
    def ck(v,n,c,d=''): (okn if c else fails).append(f'[{v}] {n}'+(f' — {d}' if d and not c else ''))
    def route_local(route):
        url=route.request.url
        rel=url.split('http://callup.local/',1)[-1].split('?',1)[0]
        f=(ROOT/rel).resolve()
        if ROOT not in f.parents and f != ROOT: return route.abort()
        if not f.exists() or not f.is_file(): return route.fulfill(status=404,body='')
        return route.fulfill(status=200,body=f.read_bytes(),content_type=mimetypes.guess_type(str(f))[0] or 'application/octet-stream')

    with sync_playwright() as pw:
      br=pw.chromium.launch(executable_path=cb,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
      for vn,vw,vh,ds in VIEWS:
        ctx=br.new_context(viewport={'width':vw,'height':vh},device_scale_factor=ds)
        pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        pg.route('http://callup.local/**',route_local)
        pg.set_content(HTML,wait_until='load',timeout=30000); pg.wait_for_timeout(650)
        pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
        if not enter_game(pg,22000): ck(vn,'⓪ 경기 진입',False); ctx.close(); continue
        ck(vn,'⓪ 경기 진입',True); ck(vn,'⓪ 전술창 등장',wait_panel(pg,14000))
        settle_layout(pg,tries=55,step=60)
        pg.evaluate("()=>{setStadium('dome');refitField();camToIdle(1);resetView();window.__viewDiag=true;}")
        pg.wait_for_timeout(650); settle_layout(pg,tries=35,step=60); pg.wait_for_timeout(100)
        a=pg.evaluate(PROBE)

        # ① 첫 페인트/캔버스 범위: fallback 자체가 더 이상 녹색이 아니며 canvas가 field보다 짧지 않다.
        ck(vn,'① field fallback 녹색 제거',a['fieldBg'] in ('rgb(8, 16, 28)','rgba(8, 16, 28, 1)'),str(a))
        ck(vn,'① 캔버스가 field-w 전부 덮음',a['canvas']+1>=a['field'],str(a))
        ck(vn,'① gctrl 전폭 불투명',a['gctrlBg'] in ('rgb(8, 14, 28)','rgba(8, 14, 28, 1)'),str(a))
        ck(vn,'① 기본 카메라 220%',abs(a['cam']-a['idle'])<=.02 and a['ui']==a.get('idleUi', a['ui']),str(a))
        ck(vn,'① mini 본문 자연 높이',abs(a['body']-a['nat'])<=4,str(a))
        ck(vn,'① mini 중계 정확히 3줄',a['cw']>=a['cwMin']-6,str(a))

        # ② 가능한 끝까지 줌아웃. 실제 노출 영역 = gctrl 상단까지.
        pg.evaluate("()=>{for(let i=0;i<14;i++)zoomOut();}"); pg.wait_for_timeout(1500)
        z=pg.evaluate(PROBE); st=z.get('viewState') or {}
        mapW=(st.get('mapR',0)-st.get('mapL',0)) if st else 0
        mapH=(st.get('mapB',0)-st.get('mapT',0)) if st else 0
        extraW=mapW-z['cvW']; extraH=mapH-z['cover']
        ck(vn,'② 동적 최저 배율 도달',abs(z['uz']-z['zmin'])<=.012 and abs(z['viewMin']-st.get('view',999))<=.02,str(z))
        ck(vn,'② 노출영역 좌우 공백 0',st and st.get('mapL',1)<=1 and st.get('mapR',-1)>=z['cvW']-1,str(st))
        ck(vn,'② 노출영역 상하 공백 0',st and st.get('mapT',1)<=1 and st.get('mapB',-1)>=z['cover']-1,str(st))
        ck(vn,'② 더 줄일 여유 없이 한 축 경계 도달',min(extraW,extraH)<=3.5 and extraW>=-2 and extraH>=-2,f'extraW={extraW:.2f}, extraH={extraH:.2f}, {st}')
        # v194는 전체 field(배속바 뒤 포함)를 덮어 430에서 124%였다. v195는 가시영역만 덮어 더 축소돼야 한다.
        if vn=='mobile': ck(vn,'② 430×932에서 v194보다 추가 축소',float(re.sub(r'[^0-9.]','',z['ui']) or 999) < 124,str(z))

        # 다시 기본값으로 복귀 후 첫 이닝을 넘겨 유저 수비(투수 전술)로 이동.
        pg.evaluate("()=>resetView()"); pg.wait_for_timeout(850)
        pg.evaluate("()=>skipInning()");
        got_pitch=False
        for _ in range(150):
            pg.wait_for_timeout(100)
            q=pg.evaluate(PROBE)
            if '투구 선택' in q['title'] and not q['folded']:
                got_pitch=True; break
        ck(vn,'③ 투수 전술창 도달',got_pitch,str(q if 'q' in locals() else {}))
        if got_pitch:
            pg.evaluate("()=>{_tacticView='fold';applyTacticFold();}")
            pg.wait_for_timeout(430); settle_layout(pg,tries=35,step=50)
            f=pg.evaluate(PROBE)
            ck(vn,'③ 투수 fold에서도 중계 3줄',f['folded'] and f['cw']>=f['cwMin']-6,str(f))
            ck(vn,'③ fold field를 캔버스가 덮음',f['canvas']+1>=f['field'],str(f))
            ck(vn,'③ fold 컬럼 합 정합',f.get('wide') or abs((f['field']+f['wrap'])-f['gh'])<=2,str(f))

            pg.evaluate("()=>skipInning()")
            got_bat=False
            for _ in range(180):
                pg.wait_for_timeout(100)
                q=pg.evaluate(PROBE)
                if ('2회' in q['info']) and (('노림' in q['title']) or ('공격 작전' in q['title'])):
                    got_bat=True; break
            settle_layout(pg,tries=45,step=55)
            bq=pg.evaluate(PROBE)
            ck(vn,'③ 이닝 스킵 후 타자 전술창 도달',got_bat,str(bq))
            ck(vn,'③ 투수 fold→타자 전환 후 중계 3줄',got_bat and bq['folded'] and bq['cw']>=bq['cwMin']-6,str(bq))
            ck(vn,'③ 전환 후 컬럼 합 정합',bq.get('wide') or abs((bq['field']+bq['wrap'])-bq['gh'])<=2,str(bq))
            ck(vn,'③ 전환 후 캔버스 녹색 노출 불가',bq['canvas']+1>=bq['field'] and bq['fieldBg']=='rgb(8, 16, 28)',str(bq))
            ck(vn,'④ 전환 후 기본 카메라 220% 유지',abs(bq['cam']-bq['idle'])<=.03 and bq['ui']==bq.get('idleUi', bq['ui']),str(bq))
        ck(vn,'JS 오류 0',not errs,str(errs[:3]))
        ctx.close()
      br.close()

    for x in okn: print('  ✅ '+x)
    if fails:
      for x in fails: print('  ❌ '+x)
      print(f'\n═══ 통과 {len(okn)} / 실패 {len(fails)} ═══'); return 1
    print(f'\n═══ 전부 통과 ({len(okn)}항목) ═══'); return 0

if __name__=='__main__': raise SystemExit(main())
