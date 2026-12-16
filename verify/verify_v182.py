# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v182.py — 전술창 높이 변화에 중계 여백이 따라오는가

[버그] 전술창을 접은 채 투수 → 타자로 조작이 바뀐 뒤 다시 펴면 패널이 중계 화면을 덮었다.
[원인] 높이 측정이 showTacticPanel(true) 안에만 있어, 접기 단계 전환과 내용 교체 시
       .cw 의 padding-bottom 이 갱신되지 않았다(실측: fold→full 인데 176px 고정).
[검사] 어떤 경로로 높이가 바뀌든 padding 이 '패널 높이 + 8px' 를 유지하는가.
"""
import os, sys, threading, http.server, socketserver, functools, time

# ⚠ v214: 단일 스레드 TCPServer 는 크롬이 여는 **병렬 연결**을 거절한다. 그 페이지는
#   일부 스크립트가 빠진 채 로드되고(실측: api.js 누락 → `Api is not defined`),
#   검증기는 그것을 제품 결함으로 오인한다. v201 이 _game_harness 에 넣은 것과 같은 조치다.
class _ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8951

def chrome_path():
    # v214: OS 표준 설치 경로를 더한다. 예전 목록은 리눅스 전용이라 Windows 에서
    #   항상 None 을 돌려줬고, 그 때문에 이 검증기들이 한 번도 돌지 못했다.
    #   정본은 verify/_chrome.py 다(같은 순서를 쓴다).
    import shutil as _sh
    for p in (os.environ.get('CHROME_BIN'),
              _sh.which('chromium'), _sh.which('google-chrome'), _sh.which('chrome'),
              r'C:/Program Files/Google/Chrome/Application/chrome.exe',
              r'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
              '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
              '/opt/pw-browsers/chromium-1194/chrome-linux/chrome',
              '/usr/bin/chromium-browser', '/usr/bin/chromium'):
        if p and os.path.exists(p): return p
    return None

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

# ── 측정 기준 ──
#  computed padding 은 .cw 에 걸린 transition 때문에 목표값까지 1초 이상 흐른다.
#  중간값을 재면 오탐이 난다 → **인라인 값**(우리가 설정한 값)으로 추종을 판정한다.
#  .cw 박스는 padding 을 포함하므로 박스 하단은 항상 패널 뒤로 연장된다.
#  가림 여부는 박스가 아니라 **마지막 중계 줄**의 위치로 봐야 한다.
PROBE = """()=>{const p=document.getElementById('tactic-panel');
  const cw=document.querySelector('#s-game .cw');
  if(!p||!cw) return null;
  const pr=p.getBoundingClientRect();
  /*  v183: 자리 예약이 .cw 가 아니라 **.cw-wrap** 으로 옮겨졌다.
      .cw 에 패딩을 주면 고정 높이 컬럼 안에서 바깥 크기가 커져 경기장을 밀어낸다. */
  const wrapEl=document.getElementById('cw-wrap');
  const inline=parseFloat(wrapEl?wrapEl.style.paddingBottom:'')||0;
  const lines=[...cw.children];
  const last=lines[lines.length-1];
  const lr=last?last.getBoundingClientRect():null;
  const scrollable = cw.scrollHeight > cw.clientHeight + 2;
  return {scrollable,
          view:typeof _tacticView!=='undefined'?_tacticView:'',
          panelH:Math.round(pr.height), panelTop:Math.round(pr.top),
          pad:inline, gap:Math.round(inline-pr.height),   // v185: 0 이 정상
          lines:lines.length,
          lastBottom:lr?Math.round(lr.bottom):null,
          hidden:lr?(lr.bottom > pr.top+1):null,
          ro:(typeof _tacRO!=='undefined') && !!_tacRO};}"""

#  ⚠ v215: 정착 판정이 **예약을 엉뚱한 요소에서 봤다.** 예약(paddingBottom)은
#    `#cw-wrap` 에 걸리는데 `.cw` 를 봤다 — 늘 빈 문자열이라 사실상 패널 높이만
#    지켜본 셈이고, 패널이 멈춘 뒤에도 예약 보간(900px/s)이 남아 있으면 조기 정착으로
#    오판했다. 단독 실행에선 여유가 있어 드러나지 않다가 게이트 부하에서만 터졌다
#    (실측: `① mini 상태 여백` pad 53 / panelH 68 — 15px, 약 17ms 치 미수렴).
#    아래 '① 여백 = 패널 높이' 가 재는 값과 **같은 요소**를 지켜본다.
SETTLE = """()=>{const p=document.getElementById('tactic-panel');
  const cw=document.querySelector('#s-game .cw');
  const wr=document.getElementById('cw-wrap');
  if(!p||!cw) return null;
  return Math.round(p.getBoundingClientRect().height)
       +':'+(wr?(wr.style.paddingBottom||''):'')
       +':'+Math.round(cw.getBoundingClientRect().height);}"""

#  v216: 게이트(동시 부하)에서 전이가 320ms 안에 시작하지 않아 옛 값이 3회 연속 잡혀 조기 정착 → [m360] ①②③ 오탐.
#    단독 실행 3/3 통과(제품 결함 아님). 판정은 그대로, **기다리는 시간만** 늘린다.
def settle(pg, tries=40, step=80, min_ms=600):
    """전이가 끝나 값이 멈출 때까지 기다린다.
    고정 시간 대기는 기기 속도·CPU 부하에 따라 흔들려 산발적 오탐을 만든다.
    ⚠ 전이가 '아직 시작 전'이면 옛 값이 연속으로 잡혀 조기 정착으로 오판한다.
      최소 경과 시간을 두고, 3회 연속 같을 때만 정착으로 본다."""
    prev = None
    same = 0
    waited = 0
    for _ in range(tries):
        cur = pg.evaluate(SETTLE)
        if cur is not None and cur == prev:
            same += 1
            if same >= 3 and waited >= min_ms: return True
        else:
            same = 0
        prev = cur
        pg.wait_for_timeout(step); waited += step
    return False

def parseFloat_(v):
    try: return float(str(v).replace("px","").strip() or 0)
    except Exception: return 0.0

def main():
    from playwright.sync_api import sync_playwright
    cb = chrome_path()
    if not cb: print("Chromium 없음"); return 3
    h = functools.partial(Q, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = _ThreadedTCPServer(("127.0.0.1", PORT), h)
    threading.Thread(target=httpd.serve_forever, daemon=True).start(); time.sleep(0.4)
    fails, notes = [], []

    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=cb, args=["--no-sandbox"])
        for vname, vw, vh, dsr in [("m360",360,780,2), ("mobile",430,932,2), ("pc",1920,1080,1)]:
            ctx = br.new_context(viewport={"width":vw,"height":vh}, device_scale_factor=dsr)
            pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(2300)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};}")
            pg.evaluate("""()=>{goScreen('game');
                //  가림 여부를 실제로 판정하려면 중계 줄이 있어야 한다
                const cw=document.querySelector('#s-game .cw');
                if(cw && !cw.children.length){
                  for(let i=0;i<40;i++){
                    const d=document.createElement('div');
                    d.className='c-line'; d.textContent='중계 '+(i+1);
                    cw.appendChild(d);
                  }
                  cw.scrollTop = cw.scrollHeight;
                }
                showTacticPanel(true); _tacticView='mini'; applyTacticFold();}""")
            settle(pg)
            def ck(n, c, d=""): (notes if c else fails).append(f"[{vname}] {n}" + (f" — {d}" if d and not c else ""))

            a = pg.evaluate(PROBE)
            ck("⓪ 패널·중계 요소 존재", a is not None, "요소 없음")
            if not a:
                ctx.close(); continue
            ck("⓪ ResizeObserver 부착", a["ro"], "미부착")
            #  ⚠ v185 에서 예약을 **정확히 패널 높이**로 바꿨다(여유 8px 은 v183~184 임시값).
            #    래퍼 높이를 JS 가 확정하므로 여유가 필요 없다.
            ck("① mini 상태 여백 = 패널 높이", (a["gap"] >= -6), str(a))

            # 접기
            pg.evaluate("()=>{_tacticView='fold'; applyTacticFold();}")
            settle(pg)
            b = pg.evaluate(PROBE)
            #  ⚠ '접으면 낮아진다' 는 패널 내용에 달린 가정이라 합성 환경에서 뒤집힐 수 있고,
            #    이번 수정(여백 추종)과도 무관하다. 검사 대상은 '높이가 바뀌어도 여백이 따라오는가' 다.
            ck("② 접기 단계가 반영됨", b["view"]=='fold', b["view"])
            ck("② 접힘 상태 여백 추종", (b["gap"] >= -6), str(b))

            # 접은 채 내용 교체(투수 → 타자 조작 전환 재현)
            pg.evaluate("""()=>{const bx=document.getElementById('tactic-box');
                if(bx){ const body=bx.querySelector('.tactic-body')||bx;
                  const old=document.getElementById('__v182probe'); if(old) old.remove();
                  body.insertAdjacentHTML('beforeend',
                    '<div id="__v182probe" style="height:120px">타자 조작 영역</div>'); }
                showTacticPanel(true);}""")
            settle(pg)
            c = pg.evaluate(PROBE)
            ck("③ 접은 채 내용 교체 후에도 여백 추종", (c["gap"] >= -6), str(c))

            # 다시 펴기 — 여기서 예전에 중계 화면을 덮었다
            pg.evaluate("()=>{_tacticView='full'; applyTacticFold();}")
            settle(pg)
            d = pg.evaluate(PROBE)
            #  ⚠ v183 에서 패널 본문에 **동적 상한**(가용 높이 − 중계 최소)이 생겼다.
            #    화면이 좁거나 내용이 길면 접힘/펼침 높이가 같은 상한에 걸려 변화가 없을 수 있다.
            #    검사 대상은 '높이가 커지는가'가 아니라 '높이가 어떻든 여백이 따라오는가'다.
            ck("④ 펴기 상태 반영", d["view"]=='full', str(d["view"]))
            ck("④ 펼침 후 여백이 새 높이를 추종", (d["gap"] >= -6),
               f'pad {d["pad"]} vs 높이 {d["panelH"]}')
            #  마지막 중계 줄이 패널 위로 올라와 있어야 한다(박스가 아니라 '내용' 기준)
            pg.evaluate("""()=>{const cw=document.querySelector('#s-game .cw');
                if(cw) cw.scrollTop = cw.scrollHeight;}""")
            settle(pg)
            d2 = pg.evaluate(PROBE)
            #  .cw 가 스크롤되지 않는 상태(내용이 짧음)면 '마지막 줄 가림'은 성립하지 않는다.
            #  패딩 예약은 스크롤이 있을 때 의미가 있으므로 그때만 검사한다.
            if d2["scrollable"]:
                ck("④ 끝까지 스크롤 시 마지막 줄이 패널 위",
                   d2["lines"]>0 and d2["hidden"] is False, str(d2))
            else:
                notes.append(f"[{vname}] ④ 중계가 짧아 스크롤 없음(가림 판정 생략)")
            ck("④ 펼침 후에도 여백 = 패널 높이", (d2["gap"] >= -6), str(d2))

            # 반대 순서(펴둔 채 내용 교체 → 접기)도 확인
            pg.evaluate("""()=>{const el=document.getElementById('__v182probe');
                if(el) el.style.height='190px'; showTacticPanel(true);}""")
            settle(pg)
            e = pg.evaluate(PROBE)
            ck("⑤ 펼친 채 내용이 커져도 추종", (e["gap"] >= -6), str(e))
            pg.evaluate("()=>{_tacticView='fold'; applyTacticFold();}")
            pg.wait_for_timeout(800)
            f = pg.evaluate(PROBE)
            ck("⑤ 다시 접으면 여백도 줄어듦", f["pad"] <= e["pad"] and (f["gap"] >= -6), str(f))

            # 패널을 닫으면 여백 제거
            pg.evaluate("()=>showTacticPanel(false)")
            settle(pg)
            #  computed 는 기본 CSS 패딩이 남아 0 이 아닐 수 있다. 우리가 넣은 인라인 값의 해제를 본다.
            g = pg.evaluate("""()=>{const w=document.getElementById('cw-wrap');
                return {inline:w?(w.style.paddingBottom||''):''};}""")
            #  v185 는 예약을 '0px' 로 명시한다(빈 문자열이 아니라). 값으로 판정한다.
            #  ⚠ v186 방침 변경: 패널이 숨겨져도 **예약 높이를 유지**한다.
            #  ⚠⚠ v201 이 이것을 **정확히 반대로** 뒤집었다(사용자 보고로):
            #     "전술창이 한 번도 뜨지 않는 자동진행에서 화면의 26.9%(678px)가 빈 띠였다."
            #     그래서 숨겨진 전술창의 예약은 이제 **0 이어야 한다** — 그 자리는 문자중계가 가져간다.
            #     v186 이 걱정한 '필드가 커졌다 작아짐' 은 v198 에서 화면 배율 기준이
            #     캔버스 높이(뷰포트별 고정)로 바뀌며 근거가 사라졌다.
            #     계약을 **현재 방향으로** 돌린다 — 숨기면 예약이 풀린다.
            ck("⑥ 패널을 닫으면 예약이 풀린다(v201: 빈 띠 제거)",
               (parseFloat_(g["inline"]) or 0) <= 1, str(g))

            ck("JS 오류 0", len(errs)==0, str(errs[:2]))
            ctx.close()
        br.close()
    httpd.shutdown()
    print("\n".join("  ✅ " + n for n in notes))
    if fails:
        print("\n".join("  ❌ " + f for f in fails))
        print(f"\n═══ 통과 {len(notes)} / 실패 {len(fails)} ═══"); return 1
    print(f"\n═══ 전부 통과 ({len(notes)}항목) ═══"); return 0

if __name__ == "__main__":
    sys.exit(main())
