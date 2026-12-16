# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v186.py — 카메라 끊김 · 중계창 최대 시 잘림/빈영역

[① 끊김] v185 에서 field-w = 화면 − cw-wrap 으로 바꾸며, 전술창이 숨겨지면 필드가 커지고
   다시 뜨면 줄었다(실측 832 ↔ 683px, 149px 요동). 그때마다 카메라·버퍼가 다시 잡혀
   이닝 전환·경기 시작·장타 연출이 끊긴다.
   → 숨김 동안 직전 예약 높이를 유지하고, 24px 미만 변동은 무시한다.

[② 빈 영역] 중계창을 끝까지 올려 캔버스가 1366 → 560 으로 줄면
   · 여백(HUD 높이 등 절대값)이 캔버스의 58% 를 먹어 맞춤이 무너지고
   · 연출 카메라 초점 camFY 가 1052(캔버스 밖)에 남아, camZoom 1.45 가 그 점 기준으로
     확대하며 **버퍼 바깥**을 화면에 잡아 아래에 빈 띠가 생겼다.
   → 여백 비례 상한 + 캔버스 크기 변화 시 camFX/camFY 추종 + 화면 좌표계 바탕 채움.
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _game_harness import serve, enter_game, wait_panel

VIEWS = [("m360",360,730), ("mobile",430,932), ("pc",1920,1080)]
PORT = 9471

CAM = """()=>{const cv=document.getElementById('field-canvas');
  const fw=document.querySelector('#s-game .field-w');
  if(!cv||!fw) return null;
  return {bh:cvH, bw:cvW, bgY:Math.round(bgY), bgScale:+bgScale.toFixed(4),
          camZoom:+camZoom.toFixed(3), camFX:Math.round(camFX), camFY:Math.round(camFY),
          fieldH:Math.round(fw.getBoundingClientRect().height),
          /* v215: v195 부터 캔버스는 **접혔을 때의 최대 필드**만큼 미리 잡아 두므로
             버퍼(cvH)가 보이는 영역보다 크다. 판정 기준은 보이는 높이다. */
          visPx:Math.max(2,Math.round(fw.getBoundingClientRect().height*(cv.height/Math.max(1,cv.getBoundingClientRect().height)))),
          imgTop:Math.round(bgY), imgBot:Math.round(bgY+BG_H*bgScale),
          bufH: (typeof fieldBuf!=='undefined' && fieldBuf) ? fieldBuf.height : -1,
          bufW: (typeof fieldBuf!=='undefined' && fieldBuf) ? fieldBuf.width : -1};}"""

#  ⚠ v215: 이 빈-띠 검사는 **런타임 변조로 음성 대조를 만들 수 없다** —
#    camFY·bgY·bgScale·camZoom 을 밖에서 밀어도 렌더 루프(syncSize/camIdlePoint)가
#    다음 프레임에 전부 되돌린다(실측: 네 변조 모두 상단 단색 비율 3~22%로 무해).
#    그래서 '제품이 빈 띠를 만드는 상황'을 흉내 내는 대신, **측정이 살아 있는지**를
#    매 실행마다 자기점검한다 — 같은 행을 단색으로 칠한 뒤 100% 로 보고되는지 본다.
#    (측정이 죽으면 자기점검이 먼저 실패한다. 0 샘플 통과를 막는 것과 같은 취지다.)
BAND = """(a)=>{const frac=(a&&a.frac!==undefined)?a.frac:a, paint=!!(a&&a.paint);
  const cv=document.getElementById('field-canvas');
  const fw=document.querySelector('#s-game .field-w'), c=cv.getContext('2d');
  const dpr=cv.height/Math.max(1,cv.getBoundingClientRect().height);
  const visPx=Math.max(2,Math.round(fw.getBoundingClientRect().height*dpr));
  const y=Math.max(0,Math.min(cv.height-1,Math.floor(visPx*frac)));
  if(paint){ c.save(); c.fillStyle='#08101c'; c.fillRect(0,y,cv.width,1); c.restore(); }
  const d=c.getImageData(0,y,cv.width,1).data;
  let same=0; const r0=d[0],g0=d[1],b0=d[2];
  for(let i=0;i<cv.width;i++){const o=i*4;
    if(Math.abs(d[o]-r0)<6&&Math.abs(d[o+1]-g0)<6&&Math.abs(d[o+2]-b0)<6) same++;}
  //  띠 두께도 같이 잰다 — 1px 경계 아티팩트와 진짜 빈 띠를 구분해야 판단이 된다.
  const solidRow=(yy)=>{const q=c.getImageData(0,yy,cv.width,1).data;let k=0;
    for(let i=0;i<cv.width;i++){const o=i*4;
      if(Math.abs(q[o]-8)<6&&Math.abs(q[o+1]-16)<6&&Math.abs(q[o+2]-28)<6) k++;}
    return k/cv.width>0.95;};
  let dTop=0; while(dTop<visPx && solidRow(dTop)) dTop++;
  let dBot=0; while(dBot<visPx && solidRow(visPx-1-dBot)) dBot++;
  return {y, visPx, ratio:same/cv.width, rgb:[r0,g0,b0], dpr:+dpr.toFixed(3),
          topPx:dTop, botPx:dBot, topCss:+(dTop/dpr).toFixed(1), botCss:+(dBot/dpr).toFixed(1)};}"""

def band(pg, frac, paint=False):
    """빈 띠를 잰다. **한 프레임이 비어 보이는 것은 빈 띠가 아니다** —
    드래그 직후에는 다시 그리는 중간 프레임이 잡힐 수 있다(실측: 같은 상태에서
    한 번은 100% 단색, 다시 재면 0%). 비어 보이면 한 프레임 뒤 다시 재고,
    **두 번 다 비어 있을 때만** 빈 띠로 본다."""
    r = pg.evaluate(BAND, {"frac": frac, "paint": paint})
    if paint or r["ratio"] < 0.95:
        return r
    pg.wait_for_timeout(140)
    return pg.evaluate(BAND, {"frac": frac})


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

            # ── ① 전술창 숨김/표시로 필드 높이가 흔들리지 않는가 ──
            pg.wait_for_timeout(400)
            hs = []
            for _ in range(4):
                pg.evaluate("()=>showTacticPanel(false)"); pg.wait_for_timeout(420)
                hs.append(pg.evaluate("()=>Math.round(document.querySelector('#s-game .field-w').getBoundingClientRect().height)"))
                pg.evaluate("()=>showTacticPanel(true)"); pg.wait_for_timeout(420)
                hs.append(pg.evaluate("()=>Math.round(document.querySelector('#s-game .field-w').getBoundingClientRect().height)"))
            spread = max(hs) - min(hs)
            ck("① 패널 토글로 필드 높이 불변(≤24px)", spread <= 24, f'{spread}px 요동 {hs}')

            # ── ② 프레임 타임 (이닝 전환 구간) ──
            pg.evaluate("""()=>{window.__ft=[]; let last=0;
                const step=(t)=>{ if(last) window.__ft.push(t-last); last=t; requestAnimationFrame(step); };
                requestAnimationFrame(step);}""")
            pg.wait_for_timeout(1800)
            base = pg.evaluate("""()=>{const s=(window.__ft||[]).slice(-200).sort((a,b)=>a-b);
                return {n:s.length, med:Math.round(s[Math.floor(s.length/2)]||0),
                        p95:Math.round(s[Math.floor(s.length*0.95)]||0)};}""")
            ck("② 정지 상태 기준선 측정", base["n"] > 30, json.dumps(base))
            pg.evaluate("()=>{window.__ft=[];}")
            pg.evaluate("""()=>{const b=[...document.querySelectorAll('#s-game button')]
                .find(x=>x.textContent.indexOf('이닝')>=0); if(b) b.click();}""")
            pg.wait_for_timeout(3500); wait_panel(pg, 12000); pg.wait_for_timeout(600)
            ft = pg.evaluate("""()=>{const s=(window.__ft||[]).slice(-400).sort((a,b)=>a-b);
                return {n:s.length, med:Math.round(s[Math.floor(s.length/2)]||0),
                        p95:Math.round(s[Math.floor(s.length*0.95)]||0),
                        over100:(window.__ft||[]).filter(x=>x>100).length};}""")
            #  ⚠ 절대 임계는 쓸 수 없다. PC(1920×1080·dpr1)는 캔버스가 3840×1662 = 6.4M 픽셀로
            #    모바일(860×1366 = 1.2M)의 5.4배라, **정지 상태에서도** 33ms 가 나온다(헤드리스 부하).
            #    검사 대상은 '절대 속도'가 아니라 '전환 구간이 정지 상태보다 크게 나빠지는가'다.
            #    → 같은 화면의 정지 상태를 먼저 재고, 그 대비로 판정한다.
            ck("② 전환 구간이 정지 대비 2배 이내",
               ft["n"]>50 and ft["p95"] <= max(40, base["p95"]*2), f'{json.dumps(ft)} / 정지 {json.dumps(base)}')
            ck("② 극단 지연(정지의 4배 초과) 없음",
               ft["over100"] == 0 or ft["p95"] <= base["p95"]*4, f'{json.dumps(ft)} / 정지 {json.dumps(base)}')

            # ── ③ 중계창 최대 — 카메라·배경이 캔버스를 덮는가 ──
            def drag(dy):
                b = pg.evaluate("""()=>{const el=document.getElementById('cw-handle');
                    const r=el.getBoundingClientRect();
                    return {x:Math.round(r.left+r.width/2), y:Math.round(r.top+r.height/2)};}""")
                pg.mouse.move(b["x"], b["y"]); pg.mouse.down()
                for st in range(1,9):
                    pg.mouse.move(b["x"], b["y"]+int(dy*st/8)); pg.wait_for_timeout(25)
                pg.mouse.up(); pg.wait_for_timeout(900)

            drag(-vh)
            cam = pg.evaluate(CAM)
# ⚠ v215: 기준을 **캔버스 버퍼 → 보이는 필드**로 옮긴다.
            #   v195 부터 캔버스는 전술창이 접혔을 때 커질 자리를 미리 확보하므로
            #   (src/04-engine.js:1530) 버퍼 하단은 **화면에 나오지 않는 예약 구역**이다.
            #   실측(m360, 중계 최대): 버퍼 1719px 중 보이는 483px 안의 모든 행이
            #   흙·잔디 텍스처(단색 7~19%)였고, 단색 [8,16,28] 은 y=1513 — 예약 구역뿐이었다.
            #   버퍼로 재면 보이지도 않는 띠를 '빈 영역'이라 부르게 된다.
            #   초점 위치는 '빈 띠가 없다'의 **대리 지표**였을 뿐이고, 그 본체는 바로 아래
            #   '③ 배경이 캔버스 세로를 덮음'·'③ 하단이 단색 빈 영역이 아님'이 직접 잰다.
            #   v198 은 노출 높이가 짧아지면 카메라를 일부러 내린다(camIdlePoint) — 초점이
            #   버퍼 밖으로 나가도 보이는 영역만 덮이면 된다(한 계약 한 자리).
            ck("③ 카메라 초점이 유한한 값", cam and isinstance(cam["camFY"], (int, float)),
               f'camFY {cam and cam["camFY"]}')
            ck("③ 필드 버퍼가 캔버스와 동일", cam and cam["bufH"] == cam["bh"] and cam["bufW"] == cam["bw"],
               json.dumps(cam))
            #  ⚠ v215: imgTop/imgBot 은 **줌 변환 전** 맵 좌표다(bgY, bgY+BG_H*bgScale).
            #    화면에 실제로 찍히는 위치는 (camFX,camFY)를 고정점으로 camZoom 이 곱해진 뒤다 —
            #    m360 실측 imgTop 35 는 화면상 933+(35-933)*1.5 = -414, 즉 넉넉히 덮고 있었다.
            #    기하 대리지표는 렌더 파이프라인이 바뀔 때마다 어긋난다. 하단과 똑같이
            #    **픽셀을 직접 재서** '보이는 필드 위·아래에 빈 띠가 없다'만 묻는다.
            selftest = band(pg, 0.01, paint=True)
            ck("③ 빈-띠 측정기 자기점검", selftest["ratio"] >= 0.95,
               f'칠한 행이 {round(selftest["ratio"]*100)}% 로만 측정됨')
            top = band(pg, 0.01)
            ck("③ 상단이 단색 빈 영역이 아님", top["ratio"] < 0.95,
               f'{round(top["ratio"]*100)}% 단색 {top["rgb"]} @y{top["y"]}/{top["visPx"]} '
               f'· 빈 띠 상 {top["topCss"]}css({top["topPx"]}px) 하 {top["botCss"]}css({top["botPx"]}px)')
            # 실제 픽셀로 빈 영역 확인 — 캔버스 하단 띠가 단색 배경색인지
            empty = band(pg, 0.88)
            ck("③ 하단이 단색 빈 영역이 아님", empty["ratio"] < 0.95,
               f'{round(empty["ratio"]*100)}% 단색 {empty["rgb"]}')

            # 원위치로 되돌려도 정상인가
            drag(vh)
            cam2 = pg.evaluate(CAM)
            ck("③ 원위치 후 카메라 초점 정상", cam2 and isinstance(cam2["camFY"], (int, float)),
               f'camFY {cam2 and cam2["camFY"]}')
            t2 = band(pg, 0.01); b2 = band(pg, 0.88)
            ck("③ 원위치 후 상·하단에 빈 띠 없음", t2["ratio"] < 0.95 and b2["ratio"] < 0.95,
               f'상 {round(t2["ratio"]*100)}% {t2["rgb"]} / 하 {round(b2["ratio"]*100)}% {b2["rgb"]}')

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
