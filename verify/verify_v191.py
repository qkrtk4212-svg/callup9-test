# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v191.py — 전환이 부드러운가 (프레임 단위 실측)

코드 리뷰가 아니라 **매 rAF 마다 값을 기록해** 프레임 간 변화량을 본다.
급변(한 프레임에 크게 뜀)이 곧 '뚝뚝 끊김'이다.

[수정 전 실측]
  전술창 mini→full  필드 104px 점프
  전술창 full→fold  필드 123px / 패널 202px 점프
  이닝 스킵         필드 148px / 예약 144px 점프

[원인]
  ⒜ 필드·래퍼·예약 높이를 **즉시 대입** — 패널만 CSS 전이라 필드가 툭 끊겼다
  ⒝ `max-height: none ↔ 0px` 는 **보간되지 않아** 접기 전이가 통째로 사라졌다
  ⒞ 예약(padding)에 보간기를 우회하는 직접 대입 경로가 남아 있었다
  ⒟ 프레임 기반 상한은 저프레임 환경에서 무의미 → **시간 기준(px/s)** 으로 전환
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _game_harness import serve, enter_game, wait_panel

VIEWS = [("m360",360,730,3), ("mobile",430,932,2), ("pc",1920,1080,1)]
if os.environ.get('V191_ONLY'):
    VIEWS=[v for v in VIEWS if v[0]==os.environ['V191_ONLY']]

PORT = 9981

REC = """()=>{window.__f=[]; window.__rec=true;
  const step=()=>{ if(!window.__rec) return;
    const fw=document.querySelector('#s-game .field-w');
    const w=document.getElementById('cw-wrap');
    const cw=document.querySelector('#s-game .cw');
    const p=document.getElementById('tactic-panel');
    window.__f.push({t:performance.now(),
      f:fw?fw.getBoundingClientRect().height:0,
      w:w?w.getBoundingClientRect().height:0,
      c:cw?cw.getBoundingClientRect().height:0,
      p:p?p.getBoundingClientRect().height:0,
      hid:(p && p.classList.contains('hidden'))?1:0,
      pd:w?(parseFloat(w.style.paddingBottom)||0):0,
      mh:(()=>{const b=p?p.querySelector('.tactic-body'):null; return b?(parseFloat(b.style.maxHeight)||0):0;})(),
      nat:(()=>{const b=p?p.querySelector('.tactic-body'):null; return b?b.scrollHeight:0;})(),
      td:(()=>{const b=p?p.querySelector('.tactic-body'):null; if(!b) return 0;
        const d=getComputedStyle(b).transitionDuration||'0s';
        return Math.max(...d.split(',').map(x=>parseFloat(x)*(x.indexOf('ms')>=0?0.001:1)||0));})(),
      z:camZoom, s:(typeof bgScale!=='undefined'?bgScale*((typeof layoutScaleCompNow==='function')?layoutScaleCompNow():1):0)});
    requestAnimationFrame(step); };
  requestAnimationFrame(step);}"""

WIN_MS = 30.0   # 평활 창 — 아래 설명 참조

def worst(rows, key, skip_hidden=False, win_ms=WIN_MS):
    """프레임 간 변화량의 최댓값과, **최소 win_ms 창으로 평활한** 속도의 최댓값.

    ⚠ v215: 한 프레임만으로 속도를 재면 **기록 rAF 와 보간 rAF 가 서로 다른 시계**라
      어긋난 순간이 급변으로 잡힌다. 실측(pc 헤드리스 mini→full): 예약이 29px/13.8ms
      = 2101px/s 로 보고됐지만, 보간기는 `dt` 를 0.05s 로 물린 `900*dt` 로 한 걸음을
      제한하므로(04-engine.js setColPad/setColH) 한 걸음 최대 45px 안이다 — 굶은
      프레임을 따라잡은 정상 동작이었다.
      상한 1400px/s 자체가 제품이 선언한 SPEED=900px/s 에서 나온 값이므로
      (900 × 1.55), 그 예산을 평가하는 창도 한 프레임보다 길어야 한다.
      창을 두면 진짜 점프는 그대로 잡힌다 — 150px 점프는 30ms 창에서도 5000px/s 다."""
    mx, mv = 0.0, 0.0
    n = len(rows)
    for i in range(1, n):
        #  ⚠ 전술창이 `hidden` 인 동안에는 translateY(100%) 로 **화면 밖**에 있다.
        #    그 사이 높이가 바뀌어도 사람 눈에는 보이지 않으므로 급변이 아니다.
        #    숨김 구간과 숨김↔표시 경계는 판정에서 제외한다.
        if skip_hidden and (rows[i].get('hid') or rows[i-1].get('hid')):
            continue
        d = abs(rows[i][key] - rows[i-1][key])
        if d > mx: mx = d
    for i in range(1, n):
        j = i - 1
        while j > 0 and (rows[i]['t'] - rows[j]['t']) < win_ms:
            j -= 1
        if skip_hidden and any(rows[q].get('hid') for q in range(j, i + 1)):
            continue
        #  ⚠ v216e: i 가 작으면 while 이 j==0 에서 멈춰 창이 WIN_MS 보다 **짧아진다** — 게이트 실측
        #    '28px / 1405.2px/s' 는 정확히 19.93ms 창(= 한 프레임)이었다. 바로 위 주석이 경고한
        #    '한 프레임으로 재면 두 rAF 시계 차이가 급변으로 둔갑' 이 첫 구간에서 재현된 것.
        #    창이 모자라면 건너뛴다 — 진짜 점프(150px)는 다음 창(≥30ms)에서 5000px/s 로 그대로 잡힌다.
        if (rows[i]['t'] - rows[j]['t']) < win_ms - 0.5:
            continue
        dt = (rows[i]['t'] - rows[j]['t']) / 1000.0
        if dt <= 0: continue
        v = abs(rows[i][key] - rows[j][key]) / dt
        if v > mv: mv = v
    return round(mx, 3), round(mv, 1)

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
        br = pw.chromium.launch(executable_path=cb, args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu"])
        for vname, vw, vh, ds in VIEWS:
            ctx = br.new_context(viewport={"width":vw,"height":vh}, device_scale_factor=ds)
            pg = ctx.new_page(); errs=[]
            pg.on("pageerror", lambda e: errs.append(str(e)))
            if os.environ.get("V191_INLINE") == "1":
                html=open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"callup-nine-merged.html"),encoding="utf-8").read()
                pg.set_content(html,wait_until="domcontentloaded",timeout=120000)
            else:
                pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load")
            pg.wait_for_timeout(2300)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};}")
            def ck(n,c,d=""): (notes if c else fails).append(f"[{vname}] {n}"+(f" — {d}" if d and not c else ""))

            if not enter_game(pg):
                ck("⓪ 경기 진입", False, "진입 실패"); ctx.close(); continue
            ck("⓪ 경기 진입", True); ck("⓪ 전술창 등장", wait_panel(pg))
            #  ⚠ 경기 진입 직후에는 레이아웃·보간이 아직 정착 중이라 첫 전환에 초기값이 섞인다.
            #    한 차례 예열 전환을 돌리고 충분히 기다린 뒤 측정을 시작한다.
            #  ⚠ 예열은 '측정할 전환'과 같은 경로를 한 번 지나가게 해 캐시·상한을 정착시킨다.
            #    대기가 짧으면 예열의 잔여 전이가 첫 측정에 섞인다(상한 축소 금지 구간 320ms 포함).
            for _w in ('full','fold','mini'):
                pg.evaluate(f"()=>{{_tacticView='{_w}'; applyTacticFold();}}"); pg.wait_for_timeout(1400)
            #  ⚠ v215 음성 대조(QA 규칙 11): V191_NEGCTRL=1 이면 전술본문의 CSS 전이를 지운다.
            #    '패널이 선언된 전이를 탄다' 가 이때 반드시 실패해야 그 검사가 살아 있는 것이다.
            #  ⚠ v215 음성 대조 2: V191_NEGCTRL=2 면 예약 보간기를 **즉시 대입**으로 되돌린다
            #    — v215 이전 wide 분기가 하던 그대로다. 평활 창(WIN_MS)을 둔 뒤에도
            #    '예약/중계 급변 없음' 이 반드시 실패해야 그 검사가 살아 있는 것이다.
            if os.environ.get('V191_NEGCTRL') == '2':
                pg.evaluate("""()=>{ window.setColPad = function(wrap, target){
                    if(wrap) wrap.style.paddingBottom = Math.round(target) + 'px';
                    if(typeof syncCwHeight === 'function') syncCwHeight(); }; }""")
            if os.environ.get('V191_NEGCTRL') == '1':
                #  (스타일 태그 주입은 이 페이지에서 먹지 않았다 — 인라인 !important 로 건다.)
                pg.evaluate("""()=>{const b=document.querySelector('#tactic-panel .tactic-body');
                    if(b) b.style.setProperty('transition','none','important');}""")
            pg.wait_for_timeout(600)
            pg.evaluate(REC)

            def scene(label, js, ms=1600):
                #  ⚠ 직전 씬의 전이(본문 0.78s + 보간(320px/s))가 끝나기 전에 다음 씬을 시작하면
                #    남은 전이가 새 씬의 급변으로 잡힌다(실측: 단독 실행 시 급변 0건).
                #    씬 사이에 정착 시간을 둔다.
                pg.wait_for_timeout(900)
                pg.evaluate("()=>{window.__f=[];}")
                #  ⚠ 기록을 비운 직후 곧바로 전환하면 **전환 전 기준 프레임이 없어**
                #    첫 기록 프레임이 이미 변한 값이 되고, 그 차이가 급변으로 잡힌다.
                #    몇 프레임 정지 상태를 먼저 담은 뒤 전환한다.
                pg.wait_for_timeout(120)
                pg.evaluate(js); pg.wait_for_timeout(ms)
                rows = pg.evaluate("()=>window.__f||[]")
                if len(rows) < 8:
                    notes.append(f"[{vname}] {label} 프레임 부족({len(rows)}) — 생략"); return
                #  ⚠ 속도(px/s)로 판정한다. 프레임률이 낮으면 프레임당 값은 커지지만
                #    속도가 일정하면 사람 눈에는 부드럽다. 급변은 속도가 치솟는다.
                if os.environ.get('V191_DUMP'):
                    bad=[(rows[i-1],rows[i]) for i in range(1,len(rows))
                         if (abs(rows[i]['p']-rows[i-1]['p'])>25 or abs(rows[i]['f']-rows[i-1]['f'])>5
                             or abs(rows[i]['w']-rows[i-1]['w'])>5 or abs(rows[i]['pd']-rows[i-1]['pd'])>5)
                         and not (rows[i].get('hid') or rows[i-1].get('hid'))]
                    if bad:
                        print(f"    [DUMP {vname} {label}]",
                              json.dumps([[{k:round(v,2) if isinstance(v,float) else v for k,v in a.items()},
                                           {k:round(v,2) if isinstance(v,float) else v for k,v in b.items()}]
                                          for a,b in bad[:4]], ensure_ascii=False))
                #  ⚠ JS 가 움직이는 값들은 제품이 선언한 예산(SPEED=900px/s)을 지켜야 한다.
                #    평가 창은 worst() 가 WIN_MS 로 맞춘다 — 한 프레임으로 재면
                #    기록 rAF 와 보간 rAF 의 시계 차이가 급변으로 둔갑한다.
                for key, name, vmax in (('f','필드',1400), ('w','래퍼',1400),
                                        ('pd','예약',1400), ('c','중계',1400)):
                    mx, mv = worst(rows, key, skip_hidden=True)
                    ck(f"{label} · {name} 급변 없음", mv <= vmax,
                       f'최대 {mx}px / {mv}px/s (상한 {vmax} = 선언 SPEED 900 × 1.55)')
                #  ⚠ 패널은 브라우저가 보간하므로 '속도'로는 끊김을 판정할 수 없다.
                #    살아 있는 물음은 **전이가 선언되어 있고 그 시간에 걸쳐 움직이는가** 이다.
                #    (음성 대조로 확인: transitionDuration 을 0s 로 지우면 이동이 한 프레임에
                #     끝나 span 이 td 의 60% 에 못 미쳐 실패한다.)
                td = max((r.get('td') or 0) for r in rows)
                ps = [r['p'] for r in rows if not r.get('hid')]
                trav = (max(ps)-min(ps)) if ps else 0
                if trav < 12:
                    notes.append(f"[{vname}] {label} · 패널 이동 없음({round(trav,1)}px) — 생략")
                else:
                    moving = [r['t'] for i, r in enumerate(rows)
                              if i and not (r.get('hid') or rows[i-1].get('hid'))
                              and abs(r['p']-rows[i-1]['p']) > 0.5]
                    span = (max(moving)-min(moving))/1000.0 if len(moving) > 1 else 0.0
                    ck(f"{label} · 패널이 선언된 전이를 탄다",
                       td > 0 and span >= td*0.6,
                       f'전이 {td}s / 이동 {round(span,3)}s / {round(trav,1)}px')
                #  ⚠ 배경스케일은 캔버스가 재할당될 때(필드 높이 변화) 한 번에 재계산된다.
                #    필드 자체가 부드럽게 움직이면 스케일도 그에 비례해 따라가므로,
                #    저프레임 환경(PC 헤드리스)에서는 초당 값이 커 보인다.
                #    실제 체감은 '필드가 부드러운가'로 결정되므로 상한을 넉넉히 둔다.
                for key, name, vmax in (('z','카메라줌',6.0), ('s','배경스케일',16.0)):
                    mx, mv = worst(rows, key, skip_hidden=True)
                    ck(f"{label} · {name} 급변 없음", mv <= vmax, f'최대 {mx} / {mv}/s')

            scene("① mini→full", "()=>{_tacticView='full'; applyTacticFold();}")
            scene("② full→fold", "()=>{_tacticView='fold'; applyTacticFold();}")
            scene("③ fold→mini", "()=>{_tacticView='mini'; applyTacticFold();}")
            scene("④ 줌인", "()=>zoomIn()")
            scene("⑤ 줌아웃", "()=>zoomOut()")
            scene("⑥ 이닝 스킵", """()=>{const b=[...document.querySelectorAll('#s-game button')]
                .find(x=>x.textContent.indexOf('이닝')>=0); if(b) b.click();}""", 4200)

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
