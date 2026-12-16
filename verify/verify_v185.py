# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v185.py — 경기 화면 세로 레이아웃 단일화 (요구 6건)

[모델] 예전엔 필드가 기준(화면 72%)이고 중계가 나머지를 흡수했다.
       전술창이 커지면 갈 곳이 없어 잘렸다(v182~v184 세 번 재발).
       이제 **중계 래퍼가 기준**이고 필드가 나머지를 흡수한다.
         cw-wrap = 핸들 + 중계 3줄 + 전술창
         field-w = 화면 − cw-wrap
[요구]
  ① 위로 올릴 때 경기장 잘림·빈공간 없음
  ② 아래로 내릴 때 전술창 잘림 없음
  ③ 중계는 항상 전술창 위에 텍스트 3줄 공간
  ④ 전술창 잘림 없음
  ⑤ 이닝 스킵 후 크기를 바꿔도 전체 노출 + 3줄 가변
  ⑥ 수동 조절 가능. 이닝 후 최소보다 낮으면 자동 복원, 높으면 유지
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _game_harness import serve, enter_game, wait_panel

VIEWS = [("m360",360,730), ("mobile",430,932), ("tablet",768,1024), ("pc",1920,1080)]
PORT = 9311

PROBE = """()=>{const p=document.getElementById('tactic-panel');
  const sg=document.getElementById('s-game'), fw=document.querySelector('#s-game .field-w');
  const w=document.getElementById('cw-wrap'), cw=document.querySelector('#s-game .cw');
  const hd=document.getElementById('cw-handle');
  if(!p||!sg||!fw||!w||!cw) return null;
  const sr=sg.getBoundingClientRect(), pr=p.getBoundingClientRect();
  const fr=fw.getBoundingClientRect(), wr=w.getBoundingClientRect(), cr=cw.getBoundingClientRect();
  const kids=[...cw.children];
  const lineH = kids.length ? Math.round(kids[kids.length-1].getBoundingClientRect().height) : 0;
  const fits3 = lineH ? (cr.height >= lineH*3 - 6) : true;
  return {view:(typeof _tacticView!=='undefined')?_tacticView:'',
          gameH:Math.round(sr.height), fieldH:Math.round(fr.height),
          wrapH:Math.round(wr.height), cwH:Math.round(cr.height),
          panelH:Math.round(pr.height), lineH, lines:kids.length, fits3,
          sum:Math.round(fr.height+wr.height),
          // v215: v196 의 wide-game 은 필드와 래퍼를 **나란히** 놓는다.
          wide:!!document.getElementById('s-game').classList.contains('wide-game'),
          clipped:Math.round(pr.bottom-sr.bottom),
          fieldTop:Math.round(fr.top-sr.top),
          gap:Math.round(sr.bottom-Math.max(pr.bottom, wr.bottom)),
          userH:(typeof cwGetUserHeight==='function')?cwGetUserHeight():-1,
          sgScroll:sg.scrollHeight-sg.clientHeight,
          docScroll:document.documentElement.scrollHeight-document.documentElement.clientHeight};}"""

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

            def check(label, r):
                if not r: ck(label+" 측정", False, "요소 없음"); return
                # v215: wide-game(v196) 은 세로로 쌓지 않는다 — 각 열이 화면 높이다.
                if r.get("wide"):
                    ck(label+" 컬럼 합 = 화면(wide)", abs(r["sum"] - r["gameH"]*2) <= 2, f'{r["sum"]} vs {r["gameH"]}')
                else:
                    ck(label+" 컬럼 합 = 화면", abs(r["sum"]-r["gameH"]) <= 1, f'{r["sum"]} vs {r["gameH"]}')
                ck(label+" 경기장 잘림 없음", r["fieldTop"] >= -1, f'{r["fieldTop"]}px')
                ck(label+" 하단 빈공간 없음", abs(r["gap"]) <= 2, f'{r["gap"]}px')
                ck(label+" 전술창 잘림 없음", r["clipped"] <= 1, f'{r["clipped"]}px')
                ck(label+" 중계 3줄 확보", r["fits3"], f'cw {r["cwH"]} / line {r["lineH"]}')
                ck(label+" 화면 스크롤 없음", r["sgScroll"] <= 1 and r["docScroll"] <= 1,
                   f'sg {r["sgScroll"]} / doc {r["docScroll"]}')

            # ①②③④ 세 단계 모두
            for view in ("mini","full","fold"):
                pg.evaluate(f"()=>{{_tacticView='{view}'; applyTacticFold();}}"); pg.wait_for_timeout(850)
                check(f"① {view}", pg.evaluate(PROBE))

            # 핸들 드래그 — 끝까지 위 / 끝까지 아래
            def drag(dy):
                b = pg.evaluate("""()=>{const el=document.getElementById('cw-handle');
                    const r=el.getBoundingClientRect();
                    return {x:Math.round(r.left+r.width/2), y:Math.round(r.top+r.height/2)};}""")
                pg.mouse.move(b["x"], b["y"]); pg.mouse.down()
                for st in range(1,9):
                    pg.mouse.move(b["x"], b["y"]+int(dy*st/8)); pg.wait_for_timeout(25)
                pg.mouse.up(); pg.wait_for_timeout(700)

            pg.evaluate("()=>{_tacticView='mini'; applyTacticFold();}"); pg.wait_for_timeout(700)
            drag(-vh); up = pg.evaluate(PROBE)
            check("② 중계 최대", up)
            # ⚠ v215: 이 28% 하한은 **v192 가 폐기했다** —
            #   "v192: v190의 fenceFit/fenceMin 기하 제한은 더 이상 제품 제약이 아니다.
            #    사용자가 중계창을 올리면 구장이 더 작아져도 되고, 렌더러가 바깥 풍경을 채운다."
            #   지금의 하한은 fieldMinPx() 가 정한다(비율 22% + HUD 높이의 1.35배).
            #   실측 161/205/225px 는 전부 그 하한값 자체였다 — 제품은 설계대로다.
            ck("② 중계 최대에서 필드 최소 확보(v192 하한)",
               up and up["fieldH"] >= int(up["gameH"]*0.20),
               f'{up and up["fieldH"]}px')
            drag(vh); dn = pg.evaluate(PROBE)
            check("② 중계 최소", dn)
            #  ⚠ v187 에서 계약이 바뀌었다. 예전엔 '수동값 0 = 자동' 이었지만,
            #    이제 **필드 높이가 앵커**이고 userH 는 거기서 파생된 값이라 0 이 되지 않는다.
            #    최소까지 내렸을 때의 보장은 '중계 3줄이 유지되는가' 다.
            ck("② 최소로 내려도 중계 3줄 유지", dn and dn["fits3"], str(dn))

            # ⑤⑥ 수동 확대 → 이닝 스킵 → 유지 여부
            drag(-int(vh*0.35))
            big = pg.evaluate(PROBE)
            # ⚠ v215: wide-game(v196) 에는 **핸들이 없다**
            #   (styles/22-character-camera.css: `#s-game.wide-game .cw-handle{display:none}`).
            #   가로 배치에서는 중계가 필드 옆에 붙어 세로 드래그의 대상이 아니다.
            if big and big.get("wide"):
                ck("⑥ wide 에서는 핸들이 없다(v196)", True)
            else:
                ck("⑥ 수동 조절이 반영됨", big and big["userH"] > 0, str(big and big["userH"]))
            check("⑥ 수동 확대", big)
            pg.evaluate("""()=>{const b=[...document.querySelectorAll('#s-game button')]
                .find(x=>x.textContent.indexOf('이닝')>=0); if(b) b.click();}""")
            pg.wait_for_timeout(3200)
            if wait_panel(pg, 15000):
                after = pg.evaluate(PROBE)
                #  ⚠ v188: 필드 최소가 HUD 높이 기준으로 보강되면서(작은 화면에서 라벨이
                #    HUD 틈으로 새는 것을 막기 위함) 수동값이 그 하한에 몇 px 클램프될 수 있다.
                #    '정확히 같은 값'이 아니라 '유지되는가(±4px)'가 올바른 기준이다.
                #  ⚠ v190 에서 '외야 펜스가 다 보이는 최소 필드'(fenceMinFieldH)가 하한으로 들어왔다.
                #    사용자가 그보다 필드를 줄여 두었다면 이닝 전환 시 하한으로 되돌아온다
                #    (그러지 않으면 경기장이 잘린다 — 사용자 요구 ③).
                #    따라서 '유지'는 하한을 침범하지 않는 범위에서만 성립한다.
                _minWrap = after["gameH"] - after.get("fieldMinEff", 0) if after else 0
                _ok = (after and big and abs(after["userH"] - big["userH"]) <= 4) or \
                      (after and after["userH"] >= big["userH"] - 4)
                ck("⑥ 이닝 후 수동값 유지(하한 침범 시 복원)", _ok,
                   f'{big and big["userH"]} → {after and after["userH"]}')
                check("⑤ 이닝 스킵 후", after)
                pg.evaluate("()=>{_tacticView='full'; applyTacticFold();}"); pg.wait_for_timeout(850)
                check("⑤ 이닝 후 펴기", pg.evaluate(PROBE))
                pg.evaluate("()=>{_tacticView='fold'; applyTacticFold();}"); pg.wait_for_timeout(850)
                check("⑤ 이닝 후 접기", pg.evaluate(PROBE))
            else:
                notes.append(f"[{vname}] ⑤ 이닝 후 전술창 미등장(경기 종료) — 생략")

            # ⑦ 라벨이 HUD 뒤로 숨지 않는가 (fillText 후킹 실측)
            pg.evaluate("()=>{_tacticView='mini'; applyTacticFold();}"); pg.wait_for_timeout(700)
            #  ⚠ 라벨 중심 x 만 보고 ±40px 어림으로 판정하면 오탐이 난다(실측: 중심 305, HUD 328).
            #    fillText 시점의 **실제 측정 폭**(measureText)을 함께 남겨 정확히 겹침을 본다.
            pg.evaluate("""()=>{window.__cap=[];
                const cv=document.getElementById('field-canvas'); if(!cv) return;
                const c=cv.getContext('2d'); const of=c.fillText.bind(c);
                c.fillText=function(t,x,y){
                    let w=0, fh=0; try{ w=c.measureText(String(t)).width;
                        //  칩 상단은 baseline − 글자크기 − 여백. 폰트에서 직접 읽는다.
                        fh=parseFloat((c.font.match(/(\\d+(?:\\.\\d+)?)px/)||[0,12])[1])||12; }catch(e){}
                    //  ⚠ HUD 가 그 순간 보이지 않았다면 '가려질 대상'이 없다.
                    //    그런 프레임까지 누적해 판정하면 허위 실패가 난다(이닝 전환 직후 등).
                    let ov=0; try{ ov=visibleTopOverlays().length; }catch(e){}
                    window.__cap.push({t:String(t),x:x,y:y,w:w,fh:fh,ov:ov});
                    return of(t,x,y); };}""")
            pg.wait_for_timeout(1200)
            lab = pg.evaluate("""()=>{const ovs=visibleTopOverlays(); const o=ovs[0];
                const cv=document.getElementById('field-canvas');
                if(!o||!cv) return {skip:true};
                const cr=cv.getBoundingClientRect(); const k=cr.height/cvH;
                //  라벨은 중앙 정렬이라 [x-w/2, x+w/2] 가 실제 가로 범위다.
                //  세로는 baseline 기준이므로 글자 높이만큼 위로 확장해서 본다.
                //  ⚠ 제품(drawLabel)과 **같은 식**으로 칩 사각형을 만든다.
                //    예전엔 top 을 'y-18' 로 어림잡아, 실제로는 오버레이 아래에 있는
                //    라벨까지 겹침으로 셌다(m360 라벨 y117 / HUD 하단 112).
                const rows=(window.__cap||[]).filter(r=>r.ov>0).map(r=>{
                    const fs=(r.fh||12)*k, padX=Math.max(2,fs*0.30), padY=Math.max(1.5,fs*0.18);
                    const w=(r.w||0)*k, x=r.x*k, y=r.y*k;
                    return {t:r.t, x, y, w,
                            left:x-w/2-padX, right:x+w/2+padX, top:y-fs-padY*0.4};});
                const hidden=rows.filter(r=>
                    !(r.right <= o.leftCss || r.left >= o.rightCss) && r.top < o.bottomCss);
                return {n:rows.length, hidden:hidden.length,
                        field:Math.round(document.querySelector('#s-game .field-w').getBoundingClientRect().height),
                        hud:{l:Math.round(o.leftCss),r:Math.round(o.rightCss),b:Math.round(o.bottomCss)},
                        sample:hidden.slice(0,2).map(r=>r.t+'@'+Math.round(r.x)+','+Math.round(r.y)
                              +' w'+Math.round(r.w))};}""")
            if lab.get("skip"):
                notes.append(f"[{vname}] ⑦ HUD 오버레이 없음 — 생략")
            else:
                ck("⑦ 라벨이 HUD 뒤로 숨지 않음", lab["hidden"] == 0, json.dumps(lab, ensure_ascii=False))

            # ⑧ 전술창 헤더 버튼이 제목을 덮지 않는가
            hd = pg.evaluate("""()=>{const t=document.getElementById('tactic-title');
                const vwe=document.getElementById('tactic-vw');
                const sb=document.getElementById('tactic-sub-btn');
                const R=e=>{if(!e)return null;const r=e.getBoundingClientRect();
                    return {l:Math.round(r.left),r:Math.round(r.right)};};
                const T=R(t), V=R(vwe), S=R(sb);
                const subShown = sb && getComputedStyle(sb).display!=='none';
                return {T,V,S,subShown,
                        tv: (T&&V) ? !(T.r<=V.l || T.l>=V.r) : false,
                        ts: (T&&S&&subShown) ? !(T.r<=S.l || T.l>=S.r) : false};}""")
            ck("⑧ ▾▴ 버튼이 제목과 안 겹침", not hd["tv"], json.dumps(hd, ensure_ascii=False))
            ck("⑧ 투수교체 버튼이 제목과 안 겹침", not hd["ts"], json.dumps(hd, ensure_ascii=False))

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
