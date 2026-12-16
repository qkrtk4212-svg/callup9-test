# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v196.py — 소형 기기 결과 스크롤 · 자동/스킵 stale 전술창 · 가챠 중복 상단 배너 제거"""
import os,sys,mimetypes
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _game_harness import enter_game, wait_panel, settle_layout
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent.parent
HTML=(ROOT/'game.html').read_text(encoding='utf-8').replace('<head>','<head><base href="http://callup.local/">',1)
VIEWS=[('legacy320',320,568,1),('legacy360',360,640,1),('mobile',430,932,2)]
ONLY=os.environ.get('V196_ONLY','').strip()
if ONLY:
    VIEWS=[v for v in VIEWS if v[0]==ONLY]

def main():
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
    ok=[]; bad=[]
    def ck(v,n,c,d=''): (ok if c else bad).append(f'[{v}] {n}'+(f' — {d}' if d and not c else ''))
    def route_local(route):
        rel=route.request.url.split('http://callup.local/',1)[-1].split('?',1)[0]
        f=(ROOT/rel).resolve()
        if ROOT not in f.parents and f!=ROOT: return route.abort()
        if not f.exists() or not f.is_file(): return route.fulfill(status=404,body='')
        return route.fulfill(status=200,body=f.read_bytes(),content_type=mimetypes.guess_type(str(f))[0] or 'application/octet-stream')

    with sync_playwright() as pw:
      br=pw.chromium.launch(executable_path=cb,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
      for vn,vw,vh,ds in VIEWS:
        ctx=br.new_context(viewport={'width':vw,'height':vh},device_scale_factor=ds,has_touch=True)
        pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e)))
        pg.route('http://callup.local/**',route_local); pg.set_content(HTML,wait_until='load',timeout=30000); pg.wait_for_timeout(500)
        pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")

        # ① 가챠: 소형 기기에서 잘리던 최상단 앱 헤더 바 제거. 보라색 제목 배너는 유지한다.
        pg.evaluate("()=>goScreen('gacha')"); pg.wait_for_timeout(250)
        ga=pg.evaluate("""()=>{const s=$('s-gacha'),h=s.querySelector(':scope > .hd'),bn=s.querySelector('.gacha-banner'),r=s.querySelector('.gacha-rates'),m=s.querySelector('.gacha-m'),pts=$('ga-pts');return {header:!!h,banner:!!bn,bT:bn&&bn.getBoundingClientRect().top,bB:bn&&bn.getBoundingClientRect().bottom,rT:r.getBoundingClientRect().top,mT:m.getBoundingClientRect().top,pts:!!pts,ptsHidden:pts&&pts.hidden,scroll:m.scrollHeight,client:m.clientHeight}}""")
        ck(vn,'① 가챠 최상단 앱 헤더 바 제거',not ga['header'] and ga['banner'],str(ga))
        ck(vn,'① 포인트 갱신 호환 노드 유지',ga['pts'] and ga['ptsHidden'],str(ga))
        # v216 [사용자 질문 '18200']: 결과창을 거쳐 돌아와도 호환 노드가 **보이지 않는다**.
        #   hidden 속성만 보던 위 핀은 .num-pulse 가 display 를 덮어쓰는 결함을 못 잡았다 — 화면으로 본다.
        #   발화 증명(규칙 11): .num-pulse 를 일부러 붙여도 display 가 none 이어야 한다(CSS 보호).
        pg.evaluate("()=>{ const cs=ALL_CARDS.slice(0,10).map(c=>Object.assign({},c,{_isNew:false})); showGachaResult(cs); }"); pg.wait_for_timeout(700)
        pg.evaluate("()=>goScreen('gacha')"); pg.wait_for_timeout(350)
        g2=pg.evaluate("""()=>{const p=$('ga-pts'),m=$('s-gacha').querySelector('.gacha-m');
            const a={disp:getComputedStyle(p).display, top:Math.round(m.getBoundingClientRect().top)};
            p.classList.add('num-pulse'); const b={disp:getComputedStyle(p).display}; p.classList.remove('num-pulse');
            return {after:a, pulsed:b};}""")
        ck(vn,'① 결과창→뒤로 뒤에도 호환 노드가 보이지 않는다(18200)',g2['after']['disp']=='none' and g2['after']['top']<=1,str(g2))
        ck(vn,'① .num-pulse 를 붙여도 숨김이 이긴다(CSS 보호 발화 증명)',g2['pulsed']['disp']=='none',str(g2))
        ck(vn,'① 보라색 제목 배너→확률 영역 정상 배치',ga['bT']>=ga['mT']-1 and ga['rT']>=ga['bB']-1,str(ga))

        # ② 경기 결과: 작은 화면에서도 내부 shell 자체가 확정된 세로 스크롤포트다.
        pg.evaluate("""()=>{goScreen('result');const t=$('post-tab-summary');t.innerHTML=Array.from({length:42},(_,i)=>'<div style="height:34px;border-bottom:1px solid #234">row '+i+'</div>').join('');const sh=document.querySelector('.post-result-shell');sh.scrollTop=0;}""")
        pg.wait_for_timeout(250)
        rs=pg.evaluate("""()=>{const sh=document.querySelector('.post-result-shell'),s=$('s-result'),cs=getComputedStyle(sh);return {client:sh.clientHeight,scroll:sh.scrollHeight,top:sh.scrollTop,ov:cs.overflowY,ta:cs.touchAction,screen:s.clientHeight,sScroll:s.scrollHeight}}""")
        ck(vn,'② 결과 shell 스크롤 범위 존재',rs['scroll']>rs['client']+100,str(rs))
        ck(vn,'② 결과 shell이 화면 안에서 flex 수축',rs['client']<=rs['screen']+1 and rs['sScroll']<=rs['screen']+2,str(rs))
        ck(vn,'② 세로 터치 스크롤 허용',rs['ov'] in ('auto','scroll') and rs['ta'] in ('pan-y','auto'),str(rs))
        pg.evaluate("()=>{document.querySelector('.post-result-shell').scrollTop=260}"); pg.wait_for_timeout(60)
        sc=pg.evaluate("()=>document.querySelector('.post-result-shell').scrollTop")
        ck(vn,'② 결과 shell 실제 scrollTop 이동',sc>200,str(sc))

        # ③ 실제 경기에서 자동 전환: 열린 수동 Promise를 끝내고 stale 패널을 치운다.
        pg.evaluate("()=>goScreen('lobby')"); pg.wait_for_timeout(100)
        if not enter_game(pg,22000): ck(vn,'③ 경기 진입',False); ctx.close(); continue
        ck(vn,'③ 경기 진입',True); shown=wait_panel(pg,14000); ck(vn,'③ 수동 전술창 등장',shown)
        if shown:
          settle_layout(pg,tries=25,step=50)
          before=pg.evaluate("()=>({pending:!!_pendingSkipResolve,hidden:$('tactic-panel').classList.contains('hidden'),locked:$('tactic-panel').classList.contains('locked'),view:_tacticView,ph:$('tactic-panel').getBoundingClientRect().height})")
          pg.evaluate("()=>{if(!G.autoTactic)toggleAutoTactic()}"); pg.wait_for_timeout(180)
          a=pg.evaluate("()=>({auto:G.autoTactic,pending:!!_pendingSkipResolve,hidden:$('tactic-panel').classList.contains('hidden'),locked:$('tactic-panel').classList.contains('locked'),pe:getComputedStyle($('tactic-panel')).pointerEvents})")
          ck(vn,'③ 자동 전환이 열린 선택 Promise 종료',before['pending'] and not a['pending'],f'{before} -> {a}')
          ck(vn,'③ 자동 진행 중 stale 전술창 제거',a['auto'] and a['hidden'] and not a['locked'],str(a))

          # 잠금 상태에서도 헤더 접기/펼치기는 죽지 않아야 한다(본문만 입력 잠금).
          pg.evaluate("()=>{showTacticPanel(true);$('tactic-panel').classList.add('locked');_tacticView='mini';applyTacticFold()}"); pg.wait_for_timeout(360)
          h=pg.evaluate("()=>({pe:getComputedStyle($('tactic-panel')).pointerEvents,bpe:getComputedStyle($('tactic-body')).pointerEvents,view:_tacticView})")
          try:
            pg.locator('#tactic-head').click(timeout=1800); pg.wait_for_timeout(360)
            hv=pg.evaluate("()=>_tacticView")
          except Exception:
            hv='click-failed'
          ck(vn,'③ locked 상태도 헤더 조작 가능',h['pe']!='none' and h['bpe']=='none' and hv=='fold',f'{h}, after={hv}')

          # 자동→수동 복귀 뒤 다시 펼쳤을 때 stale 예약/lock이 없어야 한다.
          pg.evaluate("()=>{if(G.autoTactic)toggleAutoTactic();$('tactic-panel').classList.remove('locked');showTacticPanel(true);_tacticView='mini';applyTacticFold()}"); pg.wait_for_timeout(420)
          settle_layout(pg,tries=20,step=45)
          rr=pg.evaluate("""()=>{const p=$('tactic-panel'),b=p.querySelector('.tactic-body'),cw=document.querySelector('#s-game .cw'),cs=getComputedStyle(b),cc=getComputedStyle(cw),gap=parseFloat(cc.rowGap||cc.gap)||0,pad=(parseFloat(cc.paddingTop)||0)+(parseFloat(cc.paddingBottom)||0),cwMin=Math.round(cwLineHeight(cw)*3+gap*2+pad);return {auto:G.autoTactic,hidden:p.classList.contains('hidden'),locked:p.classList.contains('locked'),ph:p.getBoundingClientRect().height,bh:b.getBoundingClientRect().height,nat:tacBodyNat(b),bpe:cs.pointerEvents,cw:cw.getBoundingClientRect().height,cwMin}}""")
          ck(vn,'③ 자동→수동 후 stale 잠금 해제/본문 입력 가능',not rr['auto'] and not rr['locked'] and rr['bpe']!='none',str(rr))
          ck(vn,'③ 자동→수동 후 mini 본문 natural 높이',abs(rr['bh']-rr['nat'])<=3 and rr['ph']<rr['nat']+90,str(rr))
          ck(vn,'③ 자동→수동 후 중계 3줄 유지',abs(rr['cw']-rr['cwMin'])<=2,str(rr))

          # 경기 전체 자동 집계는 stale 패널을 남기지 않는다.
          pg.evaluate("()=>{showTacticPanel(true);$('tactic-panel').classList.add('locked');skipGame()}"); pg.wait_for_timeout(120)
          sk=pg.evaluate("()=>({skip:gameSkipped,hidden:$('tactic-panel').classList.contains('hidden'),locked:$('tactic-panel').classList.contains('locked'),pending:!!_pendingSkipResolve})")
          ck(vn,'③ 경기 자동 집계 시 패널 숨김/잠금 해제',sk['skip'] and sk['hidden'] and not sk['locked'] and not sk['pending'],str(sk))
        ck(vn,'JS 오류 0',not errs,str(errs[:3]))
        ctx.close()
      br.close()
    for x in ok: print('  ✅ '+x)
    if bad:
      for x in bad: print('  ❌ '+x)
      print(f'\n═══ 통과 {len(ok)} / 실패 {len(bad)} ═══'); return 1
    print(f'\n═══ 전부 통과 ({len(ok)}항목) ═══'); return 0

if __name__=='__main__': raise SystemExit(main())
