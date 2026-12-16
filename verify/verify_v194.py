# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v194.py — 기본 배율 복귀 · 축소 여백 0 · 전술창 빠른 접힘/펼침

v194 계약 (v227 [감사] 숫자 표기 정정 — 아래 '기본 배율' 은 제품의 idleZoom() 이다)
  v194 당시 기본 시점은 220%(camZoom 2.20)였고 v197/v198 이 150% 로 바꿨다(PC 는 140%,
  src/06-render.js CAM_IDLE_ZOOM·idleZoom). 단정은 v215 부터 이미 idleZoom() 기준이다 —
  계약의 뜻은 '기본 시점으로 돌아온다' 이지 '그 값이 2.20 이다' 가 아니었다.
  ① 기본 시점 = 제품 기본 배율(idleZoom). 자연 전술창 높이 · 중계 3줄 이상(v201: 3줄은 최소) · 기본에서 + 도 산다.
  ② 줌아웃 하한은 원본 전체 contain이 아니라 사용자가 실제로 보는 경기영역을 원본 맵이 빈틈없이 cover하는 지점이다.
     v195부터 하단 전폭 불투명 gctrl 뒤는 비가시 영역이므로 cover 판정에서 제외한다. 합성 풍경/노출 레터박스는 허용하지 않는다.
  ③ 외야 타구 카메라는 기본 배율 기준 상대 줌아웃(×1.06/1.25) 후 기본 배율로 복귀한다.
  ④ 전술창 본문 접힘/펼침 전이는 약 0.30초이며 0.45초 안에 목표 높이에 정착한다.
  (⑤ 이닝 전환 후 기본 배율·중계 3줄 유지 — v227 [감사] 에서 뺐다. 같은 3뷰에서 verify_v192 ②
   (skipInning 전후 카메라 고정 + 이닝 후 3줄)와 verify_v195 ③④(이닝 두 번 뒤 3줄 + 카메라=idle + UI)
   가 같은 것을 잰다. 뷰마다 skipInning 1회(약 4.5초 + 패널 대기 + 정착)를 아낀다.)

샌드박스에서 localhost/file navigation이 차단되는 경우를 피하기 위해 game.html은 set_content로,
상대 asset/script 요청은 Playwright route.fulfill로 로컬 파일에 직접 연결한다.
"""
import os, sys, re, mimetypes
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _game_harness import enter_game, wait_panel, settle_layout

VIEWS=[('m360',360,730,3),('mobile',430,932,2),('pc',1920,1080,1)]
if os.environ.get('V194_ONLY'):
    VIEWS=[v for v in VIEWS if v[0]==os.environ['V194_ONLY']]

ROOT=Path(__file__).resolve().parent.parent
HTML=(ROOT/'game.html').read_text(encoding='utf-8').replace('<head>','<head><base href="http://callup.local/">',1)

PROBE="""()=>{const sg=document.getElementById('s-game'),fw=document.querySelector('#s-game .field-w'),cw=document.querySelector('#s-game .cw'),p=document.getElementById('tactic-panel'),body=p&&p.querySelector('.tactic-body'),box=document.getElementById('tactic-box');const cs=getComputedStyle(cw),gap=parseFloat(cs.rowGap||cs.gap)||0,pad=(parseFloat(cs.paddingTop)||0)+(parseFloat(cs.paddingBottom)||0),lh=cwLineHeight(cw),cwMin=Math.round(lh*3+gap*2+pad);return {gh:Math.round(sg.getBoundingClientRect().height),field:Math.round(fw.getBoundingClientRect().height),cw:Math.round(cw.getBoundingClientRect().height),cwMin,body:body?+body.getBoundingClientRect().height.toFixed(2):0,nat:body?tacBodyNat(body):0,folded:!!(box&&box.classList.contains('folded')),cam:+camZoom.toFixed(4),idle:idleZoom(),ui:document.getElementById('zoom-lv').textContent,idleUi:Math.round(idleZoom()*100)+'%',uz:+userZoom.toFixed(4),target:+_uzTarget.toFixed(4),zmin:+_zoomMinDyn.toFixed(4),viewMin:+_viewZoomMin.toFixed(4),eff:+effectiveViewZoom().toFixed(4),bg:+bgScale.toFixed(6),cvW,cvH,vis:_visibleFieldH,viewState:window.__viewState||null,trans:body?getComputedStyle(body).transitionDuration:''};}"""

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
    #  v227 [감사] 뷰가 0개면(V194_ONLY 오타 등) '전부 통과 (0항목)' 이 찍혔다 — 표본 0 은 통과가 아니다.
    if not VIEWS: print(f"  ❌ 잴 뷰가 없다 — V194_ONLY={os.environ.get('V194_ONLY')!r}"); return 1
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
        pg.set_content(HTML,wait_until='load',timeout=30000); pg.wait_for_timeout(850)
        pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
        if not enter_game(pg,22000): ck(vn,'⓪ 경기 진입',False); ctx.close(); continue
        ck(vn,'⓪ 경기 진입',True); ck(vn,'⓪ 전술창 등장',wait_panel(pg,14000))
        settle_layout(pg,tries=55,step=60)
        pg.evaluate("()=>{setStadium('pro');refitField();camToIdle(1);resetView();window.__viewDiag=true;}")
        pg.wait_for_timeout(650); settle_layout(pg,tries=35,step=60); pg.wait_for_timeout(120)
        a=pg.evaluate(PROBE)
        # v227 [감사] 검사 이름 정정만 — '220%'·'정확히 3줄' 은 낡은 숫자였고 단정은 이미 idleZoom()·'≥ cwMin' 이었다.
        ck(vn,'① 기본 카메라 = idleZoom',abs(a['cam']-a['idle'])<=.02 and a['ui']==a.get('idleUi', a['ui']),str(a))
        ck(vn,'① 전술본문 자연 높이',abs(a['body']-a['nat'])<=4,str(a))
        ck(vn,'① 중계 3줄 이상(v201)',a['cw']>=a['cwMin']-6,str(a))

        # 기본에서 +도 죽지 않는다: 기본 배율에서 한 단계 더 확대된다
        pg.evaluate("()=>zoomIn()"); pg.wait_for_timeout(850); zi=pg.evaluate(PROBE)
        # ⚠ v215: 275% 는 idle 2.20 × 1.25 였다. idle 이 1.50 이 된 지금 그 숫자는 뜻이 없다.
        #   주석이 적어 둔 살아 있는 계약은 '기본에서 + 도 죽지 않는다' 이다.
        ck(vn,'① 기본에서 + 가 죽지 않는다',
           zi['eff']>zi['idle']+.01 and abs(int(re.sub(r'\D','',zi['ui']) or 0)-round(zi['eff']*100))<=1,str(zi))
        pg.evaluate("()=>resetView()"); pg.wait_for_timeout(850)

        # 충분히 축소하여 동적 cover 하한에 닿게 한다.
        pg.evaluate("()=>{for(let i=0;i<12;i++)zoomOut();}"); pg.wait_for_timeout(1500)
        z=pg.evaluate(PROBE); st=z.get('viewState') or {}
        ck(vn,'② 동적 cover 하한 도달',abs(z['uz']-z['zmin'])<=.012 and abs(z['eff']-z['viewMin'])<=.015,str(z))
        ck(vn,'② 실제 렌더 좌우 여백 0',st and st.get('mapL',1)<=1 and st.get('mapR',-1)>=z['cvW']-1,str(st))
        # v195 이관: gctrl이 하단 전폭 불투명 UI가 되어 그 뒤는 사용자가 볼 수 없다.
        # 제품이 진단하는 실제 cover 높이(viewState.visH)를 기준으로 판정한다.
        cover_h = st.get('visH', z['vis']) if st else z['vis']
        ck(vn,'② 실제 노출영역 상하여백 0',st and st.get('mapT',1)<=1 and st.get('mapB',-1)>=cover_h-1,str(st))
        ck(vn,'② 합성 풍경 없음',pg.evaluate("()=>typeof sceneryBuf==='undefined'"))

        # reset은 즉시 목표를 기본 배율(idleZoom)로 되돌리고 부드럽게 수렴
        pg.evaluate("()=>resetView()"); pg.wait_for_timeout(900); r=pg.evaluate(PROBE)
        ck(vn,'② 리셋 후 기본 배율 복귀',abs(r['cam']-r['idle'])<=.02 and abs(r['uz']-1)<=.01 and r['ui']==r.get('idleUi', r['ui']),str(r))

        # 2루타 줌아웃: v193 1.06/1.25 의 상대비를 기본 배율에 곱한다
        #   (v194 당시 2.20×0.848 = 1.8656 → '약 187%'. 지금은 폰 1.50 → 약 127%, PC 1.40 → 약 119%.)
        pg.evaluate("()=>camFollowBall(FHOME.cf.x,FHOME.cf.y,700,'2루타')"); pg.wait_for_timeout(390)
        mid=pg.evaluate(PROBE)
        ck(vn,'③ 2루타 줌아웃 진행',
           mid['idle']*.855<mid['cam']<mid['idle']*.991
           and int(re.sub(r'\D','',mid['ui']) or 999)<int(re.sub(r'\D','',mid['idleUi']) or 999),str(mid))
        pg.wait_for_timeout(430); out=pg.evaluate(PROBE)
        ck(vn,'③ 2루타 목표 ≈ 기본×1.06/1.25',abs(out['cam']-(out['idle']*(1.06/1.25)))<=.05,str(out))
        pg.evaluate("()=>camToIdle(360)"); pg.wait_for_timeout(500); back=pg.evaluate(PROBE)
        ck(vn,'③ 타구 후 기본 배율 복귀',abs(back['cam']-back['idle'])<=.03 and back['ui']==back.get('idleUi', back['ui']),str(back))

        # 전술창 속도: CSS transition 자체와 실제 높이 정착을 같이 본다.
        durs=[float(x.rstrip('s')) for x in back['trans'].split(',') if x.strip().endswith('s')]
        ck(vn,'④ 본문 전이 최대 0.30초대',bool(durs) and max(durs)<=.32,back['trans'])
        pg.evaluate("()=>{_tacticView='fold';applyTacticFold();}"); pg.wait_for_timeout(420); f=pg.evaluate(PROBE)
        ck(vn,'④ 접기 0.42초 내 정착',f['body']<=1.5,str(f))
        pg.evaluate("()=>{_tacticView='mini';applyTacticFold();}"); pg.wait_for_timeout(420); o=pg.evaluate(PROBE)
        ck(vn,'④ 펼치기 0.42초 내 정착',abs(o['body']-o['nat'])<=3,str(o))
        ck(vn,'④ 펼친 뒤 중계 3줄',o['cw']>=o['cwMin']-6,str(o))

        # v227 [감사] ⑤ '이닝 전환 후 220% 유지 / 이닝 후 중계 3줄' 을 뺐다(중복).
        #   같은 m360/mobile/pc 에서 verify_v192 ② 가 skipInning 전후 cam·bg·bgX/bgY 고정과 이닝 후 3줄을,
        #   verify_v195 ③④ 가 이닝 두 번 뒤 3줄·cam=idle·UI 라벨을 잰다. 이 블록은 뷰마다 skipInning
        #   한 번(4.5초 고정 대기 + 패널 대기 + 정착)을 들여 같은 단정을 반복했다.
        ck(vn,'JS 오류 0',not errs,str(errs[:3]))
        ctx.close()
      br.close()

    for x in okn: print('  ✅ '+x)
    if fails:
      for x in fails: print('  ❌ '+x)
      print(f'\n═══ 통과 {len(okn)} / 실패 {len(fails)} ═══'); return 1
    print(f'\n═══ 전부 통과 ({len(okn)}항목) ═══'); return 0

if __name__=='__main__': raise SystemExit(main())
