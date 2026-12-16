# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v190.py — 경기 화면 UI 원칙 통합 검증

세션 동안 요청된 원칙을 한자리에 모아 검사한다.

  ① 중계창 = 핸들 + 중계 3줄 + 전술창 (기본)
  ② 중계는 **항상 3줄**로 고정된다(여유가 생겨도 중계가 먹지 않는다)
  ③ 수동 드래그 가능. v192부터 펜스 가시 범위는 제한이 아니다.
       하한 = 조작성/HUD를 보장하는 fieldMinPx, 상한 = 전술창+중계 3줄을 남기는 실제 제품 산식
       주변 풍경은 렌더러가 채우므로 펜스 밖 노출은 정상 동작이다.
  ④ 전술창은 잘리지 않고 본문도 스크롤되지 않는다
  ⑤ 경기장이 잘리거나 아래에 빈 공간이 생기지 않는다
  ⑥ 기본 줌인(타자/투수 중심)이 유지된다
  ⑦ 같은 상태로 돌아오면 같은 값이 재현된다
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _game_harness import serve, enter_game, wait_panel, settle_layout

#  ⚠ v191 에서 높이 변화가 보간(0.42s)된다. 전이 정착 대기(1.1s) 없이 재면
#    수렴 전 값이 잡혀 규칙 위반으로 오판한다.

VIEWS = [("m360",360,730), ("mobile",430,932), ("tablet",768,1024), ("pc",1920,1080)]
if os.environ.get('V190_ONLY'):
    VIEWS=[v for v in VIEWS if v[0]==os.environ['V190_ONLY']]

PORT = 9911

PROBE = """()=>{const p=document.getElementById('tactic-panel');
  const w=document.getElementById('cw-wrap'), cw=document.querySelector('#s-game .cw');
  const fw=document.querySelector('#s-game .field-w'), hd=document.getElementById('cw-handle');
  const sg=document.getElementById('s-game'), cv=document.getElementById('field-canvas');
  const body=p?p.querySelector('.tactic-body'):null;
  const box=document.getElementById('tactic-box');
  if(!p||!w||!cw||!fw||!sg||!cv) return null;
  const cs=getComputedStyle(cw);
  const gap=parseFloat(cs.rowGap||cs.gap)||0;
  const cwPad=(parseFloat(cs.paddingTop)||0)+(parseFloat(cs.paddingBottom)||0);
  const lineH=(typeof cwLineHeight==='function')?cwLineHeight(cw):0;
  const hh=hd?hd.getBoundingClientRect().height:0;
  const cwMin=Math.round(lineH*3+gap*2+cwPad);
  const sr=sg.getBoundingClientRect(), pr=p.getBoundingClientRect(), fr=fw.getBoundingClientRect();
  const folded=!!(box&&box.classList.contains('folded'));
  // 스프라이트가 캔버스 위/아래로 잘리는가
  let topMost=1e9, botMost=-1e9;
  try{ FIELDER_IDS.forEach(id=>{const a=SC.fielders[id]; if(!a||!a.vis) return;
    const _fh=a._fh||100; const sh=_fh*vS*SPR_K*BG_SPR_K;
    const t=TY(a.y)-sh, b=TY(a.y); if(t<topMost) topMost=t; if(b>botMost) botMost=b;}); }catch(e){}
  return {view:(typeof _tacticView!=='undefined')?_tacticView:'', folded,
          panel:Math.round(pr.height), wrap:Math.round(w.getBoundingClientRect().height),
          cw:Math.round(cw.getBoundingClientRect().height), cwMin,
          field:Math.round(fr.height), gameH:Math.round(sr.height),
          expectWrap:Math.round(hh+cwMin+pr.height),
          hh:Math.round(hh),
          need:(typeof _panelNeed!=='undefined')?Math.max(_panelNeed,44):0,
          viewFloor:(typeof TACTIC_VIEW_PANEL_FLOOR!=='undefined' && TACTIC_VIEW_PANEL_FLOOR[(box&&box.classList.contains('folded'))?'fold':((typeof _tacticView!=='undefined'&&_tacticView==='full')?'full':'mini')])||44,
          fieldMin:(typeof fieldMinPx==='function')?fieldMinPx(sr.height):0,
          zoomMin:(typeof _zoomMinDyn!=='undefined')?_zoomMinDyn:-1,
          zoomWant:(typeof _autoZoomFloor!=='undefined')?Math.max(ZOOM_MIN, Math.min(1, _viewZoomMin/Math.max(_autoZoomFloor, idleZoom()))):-2,
          sum:Math.round(fr.height+w.getBoundingClientRect().height),
          // v215: v196 의 wide-game 은 필드와 래퍼를 **나란히** 놓는다.
          wide:!!document.getElementById('s-game').classList.contains('wide-game'),
          clipped:Math.round(pr.bottom-sr.bottom),
          fieldTop:Math.round(fr.top-sr.top),
          gapBelow:Math.round(sr.bottom-Math.max(pr.bottom, w.getBoundingClientRect().bottom)),
          bodyScrolls:(body&&!folded)?(body.scrollHeight>body.clientHeight+2):false,
          fenceMin:(typeof fenceMinFieldH==='function')?fenceMinFieldH():-1,
          fenceFit:(typeof fenceFitFieldH==='function')?fenceFitFieldH():-1,
          camZoom:+camZoom.toFixed(3), CAM_IDLE:idleZoom(),
          spriteTop:Math.round(topMost), spriteBot:Math.round(botMost), cvH,
          sgScroll:sg.scrollHeight-sg.clientHeight};}"""

def main():
    from playwright.sync_api import sync_playwright
    # v214: 리눅스 경로 하나만 보던 것을 OS 표준 경로까지 넓힌다(정본 verify/_chrome.py).
    import shutil as _sh
    cb = next((p for p in (os.environ.get('CHROME_BIN'),
                           _sh.which('chromium'), _sh.which('google-chrome'), _sh.which('chrome'),
                           r'C:/Program Files/Google/Chrome/Application/chrome.exe',
                           r'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
                           '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                           '/opt/pw-browsers/chromium-1194/chrome-linux/chrome')
               if p and os.path.exists(p)),
              '/opt/pw-browsers/chromium-1194/chrome-linux/chrome')
    if not os.path.exists(cb): print("Chromium 없음"); return 3
    srv = serve(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), PORT)
    fails, notes = [], []
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=cb, args=["--no-sandbox"])
        for vname, vw, vh in VIEWS:
            ctx = br.new_context(viewport={"width":vw,"height":vh},
                                 device_scale_factor=2 if vw < 1000 else 1)
            pg = ctx.new_page(); errs=[]
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(2300)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};}")
            def ck(n,c,d=""): (notes if c else fails).append(f"[{vname}] {n}"+(f" — {d}" if d and not c else ""))

            if not enter_game(pg):
                ck("⓪ 경기 진입", False, "진입 실패"); ctx.close(); continue
            ck("⓪ 경기 진입", True); ck("⓪ 전술창 등장", wait_panel(pg))

            def common(label, r):
                if not r: ck(label+" 측정", False, "요소 없음"); return
                if r["folded"]:
                    ck(label+" ② 접힘 중계 3줄 이상", r["cw"] >= r["cwMin"]-3,
                       f'cw {r["cw"]} vs 최소 {r["cwMin"]}')
                else:
                    # v215: v201 이 뒤집었다 — "3줄은 이제 최대가 아니라 **최소**다".
                    #   전술창이 숨으면 그 자리를 문자중계가 가져간다.
                    ck(label+" ② 중계가 3줄 이상", r["cw"] >= r["cwMin"] - 6, f'cw {r["cw"]} vs 3줄 {r["cwMin"]}')
                # v215: wide-game(v196) 은 세로로 쌓지 않는다 — 각 열이 화면 높이다.
                if r.get("wide"):
                    ck(label+" ⑤ 컬럼 합 = 화면(wide)", abs(r["sum"] - r["gameH"]*2) <= 2, f'{r["sum"]}/{r["gameH"]}')
                else:
                    ck(label+" ⑤ 컬럼 합 = 화면", abs(r["sum"]-r["gameH"]) <= 1, f'{r["sum"]}/{r["gameH"]}')
                ck(label+" ⑤ 경기장 잘림 없음", r["fieldTop"] >= -1, f'{r["fieldTop"]}px')
                ck(label+" ⑤ 하단 빈 공간 없음", abs(r["gapBelow"]) <= 2, f'{r["gapBelow"]}px')
                ck(label+" ⑤ 화면 스크롤 없음", r["sgScroll"] <= 1, str(r["sgScroll"]))
                ck(label+" ④ 전술창 잘림 없음", r["clipped"] <= 1, f'{r["clipped"]}px')
                if not r["folded"]:
                    ck(label+" ④ 전술창 본문 스크롤 없음", r["bodyScrolls"] is False, str(r["bodyScrolls"]))
                # v192: 펜스 전체 노출은 더 이상 제품 제한이 아니다.
                # 주변 풍경 버퍼가 구장 바깥을 채우므로 필드는 시각 안전 하한만 지키면 된다.
                ck(label+" ③ 필드 시각 안전 하한", r["field"] >= r["fieldMin"] - 2,
                   f'field {r["field"]} / min {r["fieldMin"]}')
                # v194 이관: 0.6 고정/contain 하한을 폐기. visible field를 빈틈없이 덮는 cover 하한을 동적으로 쓴다.
                # v238 [신규맵]: 그림이 3072 월드로 넓어져 cover 하한이 내려갔다(옛 그림 기준 0.45~1.0 → 월드 기준 0.12~1.0).
                #   범위만으로는 헐거우므로 식도 같이 본다 — 하한 = 그림(월드)이 화면을 덮는 배율 ÷ 사용자 100% 때의 기본 시점 배율.
                ck(label+" ③ 줌아웃 하한은 동적 cover 경계", 0.12 <= r["zoomMin"] <= 1.0 and abs(r["zoomMin"] - r["zoomWant"]) < 1e-6,
                   f'{r["zoomMin"]}')
                ck(label+" ③ 선수가 화면 위로 안 잘림", r["spriteTop"] >= -2, f'{r["spriteTop"]}')
                ck(label+" ③ 선수가 화면 아래로 안 잘림", r["spriteBot"] <= r["cvH"] + 2,
                   f'{r["spriteBot"]} / {r["cvH"]}')
                ck(label+" ⑥ 기본 줌인 유지", abs(r["camZoom"]-r["CAM_IDLE"]) <= 0.02,
                   f'{r["camZoom"]} / {r["CAM_IDLE"]}')

            def drag(dy):
                b = pg.evaluate("""()=>{const el=document.getElementById('cw-handle');
                    const r=el.getBoundingClientRect();
                    return {x:Math.round(r.left+r.width/2), y:Math.round(r.top+r.height/2)};}""")
                pg.mouse.move(b["x"], b["y"]); pg.mouse.down()
                for st in range(1,9):
                    pg.mouse.move(b["x"], b["y"]+int(dy*st/8)); pg.wait_for_timeout(25)
                pg.mouse.up(); settle_layout(pg)

            base = pg.evaluate(PROBE)
            common("① 기본", base)
            # ⚠ v215: 이 합산식은 **세로 적층**을 전제한다. wide-game(v196) 은 필드와
            #   중계를 나란히 놓고 전술창을 절대배치하므로, 래퍼가 핸들+3줄+전술창이 될
            #   이유가 없다(핸들 자체가 없다). v185 ⑥ · v192 ③ 와 같은 근거다.
            if base.get("wide"):
                ck("① wide 는 세로 합산 대상이 아니다(v196)", True)
            else:
                ck("① 래퍼 = 핸들+3줄+전술창", abs(base["wrap"]-base["expectWrap"]) <= 6,
                   f'wrap {base["wrap"]} vs 기대 {base["expectWrap"]}')

            # ③ 드래그 한계 — 위로 끝까지 / 아래로 끝까지
            drag(-vh); up = pg.evaluate(PROBE)
            common("③ 최대 올림", up)
            _lo = up["fieldMin"] if up else 0
            ck("③ 올림 한계가 시각 안전 하한", up and up["field"] >= _lo - 2,
               f'field {up and up["field"]} / 하한 {_lo}')
            # v192: 최대 내림은 펜스가 아니라 '핸들+3줄+현재 단계 예약 전술창'을 남기는 값이다.
            drag(vh); dn = pg.evaluate(PROBE)
            common("③ 최대 내림", dn)
            _need = max(dn["need"], dn["viewFloor"]) if dn else 0
            _hi = dn["gameH"] - (dn["hh"] + dn["cwMin"] + _need) if dn else 0
            if dn and dn.get("wide"):
                # wide 에는 드래그 핸들이 없어 '내림 한계' 라는 상태가 없다.
                ck("③ wide 는 드래그 한계가 없다(v196)", True)
            else:
                ck("③ 내림 한계가 전술+3줄 상한", dn and dn["field"] <= _hi + 2,
                   f'field {dn and dn["field"]} / 상한 {_hi}')

            # ⑦ 단계 순환 재현성
            fields = []
            for view in ("full","fold","mini","full","fold","mini"):
                pg.evaluate(f"()=>{{_tacticView='{view}'; applyTacticFold();}}"); settle_layout(pg)
                r = pg.evaluate(PROBE); fields.append(r["field"])
                common(f"④ {view}", r)
            #  ⚠ v191 에서 높이 전환이 보간되면서, 측정 시점이 수렴 직전이면 1px 차가 난다.
            #    재현성의 요지는 '같은 값으로 돌아오는가'이므로 1px 허용한다.
            _same = all(abs(a-b) <= 1 for a,b in zip(fields[:3], fields[3:]))
            ck("⑦ 같은 단계로 돌아오면 재현(±1px)", _same, str(fields))

            # 이닝 전환 후에도 규칙 유지
            pg.evaluate("()=>{_tacticView='mini'; applyTacticFold();}"); settle_layout(pg)
            pg.evaluate("""()=>{const b=[...document.querySelectorAll('#s-game button')]
                .find(x=>x.textContent.indexOf('이닝')>=0); if(b) b.click();}""")
            pg.wait_for_timeout(3400)
            if wait_panel(pg, 15000):
                pg.wait_for_timeout(800)
                after = pg.evaluate(PROBE)
                common("⑧ 이닝 전환 후", after)
                ck("⑧ 이닝 후에도 래퍼 규칙", after["wrap"] >= after["expectWrap"] - 6,
                   f'wrap {after["wrap"]} / 최소 {after["expectWrap"]}')
            else:
                notes.append(f"[{vname}] ⑧ 전술창 미등장(경기 종료) — 생략")

            ck("JS 오류 0", len(errs)==0, str(errs[:2]))
            ctx.close()
        br.close()
    srv.shutdown()
    print("\n".join("  ✅ " + n for n in notes))
    if fails:
        print("\n".join("  ❌ " + f for f in fails))
        print(f"\n═══ 통과 {len(notes)} / 실패 {len(fails)} ═══"); return 1
    print(f"\n═══ 전부 통과 ({len(notes)}항목) ═══"); return 0

if __name__ == "__main__":
    sys.exit(main())
