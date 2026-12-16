# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify_v167.py — v167 신규 기능 실측 검증
  1) 로비 미션 패널 개편(헤더 텍스트·n/4 삭제·배지·클릭 진입)
  2) 홈인 보상 오버레이 + 수령 연출 + 결과 모달
  3) 주간 보상 7칸 순차 지급 · 대전권 오버플로 · 광고 폴백
  4) 미션 화면 탭 전환
  5) 프로필 메뉴 4탭 · 칭호 장착 → 로비 반영
  6) 결과 화면 '한 판 더' (대전권 유/무)
  7) 가챠 마일스톤 확률 계단
  8) 파크 팩터 반영
  9) 04시 리셋 경계
 10) 시즌 소프트 강등
반응형: 모바일 430x932 / 태블릿 768x1024 / PC 1920x1080 전부에서 레이아웃 확인
"""
import json, os, subprocess, sys, threading, http.server, socketserver, functools, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _negctrl import Control

# ⚠ v214: 단일 스레드 TCPServer 는 크롬이 여는 **병렬 연결**을 거절한다. 그 페이지는
#   일부 스크립트가 빠진 채 로드되고(실측: api.js 누락 → `Api is not defined`),
#   검증기는 그것을 제품 결함으로 오인한다. v201 이 _game_harness 에 넣은 것과 같은 조치다.
class _ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8199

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
        if p and os.path.exists(p):
            return p
    return None

def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = _ThreadedTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd

def main():
    from playwright.sync_api import sync_playwright
    cb = chrome_path()
    if not cb:
        print("Chromium 없음"); return 3
    httpd = serve(); time.sleep(0.4)
    fails, notes = [], []
    skips = []   # v227 [감사] 설계상 표본 0 인 항목 — ✅ 로 세지 않고 ⏭ 로만 찍는다
    def _ov_solid(ov):
        """v217e [사용자 지시] '그라데이션/블러 백드롭 일체 없는 메인' — 오버레이는 단색 반투명(알파 ≥ .6)."""
        import re as _re167
        _m = _re167.search(r"rgba?\(([^)]+)\)", ov.get("bg") or "")
        _p = [float(x) for x in _m.group(1).split(",")] if _m else []
        _a = (_p[3] if len(_p) >= 4 else 1.0) if _p else 0.0
        #  v227 [감사 뒤 실측]: PC 에서는 backdrop-filter 가 'blur(0px)' 로 계산된다(그리는 것 없음) — 반경이 0 보다 클 때만 블러로 본다
        _b = [float(x) for x in _re167.findall(r"blur\(\s*([\d.]+)px", ov.get("blur") or "")]
        return (_a >= 0.6 and not any(r > 0 for r in _b)
                and "gradient" not in (ov.get("bgi") or ""))
    #  v219 [검토] 수령 연출 대조 4종을 _negctrl.Control 로 — expects/verdict 없이 env 만 읽던 1차안은 대조가 죽어도 초록(종료 0)이었다.
    NEG = Control("V167", {"burst": "spawnClaimBurst 를 비운다 — '수령 터짐'·'후광·광선·별' 이 깨져야 한다",   # v220: 도장·코인·색종이 대조는 연출 롤백과 함께 제거
                           "box": "claimFxBox 가 늘 대상 자체를 돌려준다 — [pc] '박스 = 홈인 보상 아이콘' 이 깨져야 한다",      # v221
                           "ring": "spawnClaimBurst 뒤에 .cb-ring 을 하나 끼워 넣는다 — '도넛 링 0' 이 깨져야 한다"})          # v221

    WK_DAYS = 7
    VIEWPORTS = [("mobile", 430, 932, 2), ("tablet", 768, 1024, 2), ("pc", 1920, 1080, 1)]

    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=cb, args=["--no-sandbox"])
        for vname, vw, vh, dsr in VIEWPORTS:
            ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsr)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load")
            pg.wait_for_timeout(1200)
            # 게이트 통과 → 로비 직행
            #  ※ 기존 skipGate() 는 존재하지 않는 함수였다(오버레이가 화면을 덮은 채로
            #    측정돼 스크린샷 검수에서 드러났다). 실제 API 는 window.TapGate.disable().
            pg.evaluate("()=>{ try{ if(window.TapGate) TapGate.disable(); }catch(e){} "
                        "try{ G._openingStarted=true; }catch(e){} goScreen('lobby'); }")
            pg.wait_for_timeout(500)

            def check(name, cond, detail=""):
                (notes if cond else fails).append(f"[{vname}] {name}" + (f" — {detail}" if detail and not cond else ""))

            # ── 1. 로비 미션 패널 ──
            h3 = pg.evaluate("()=>{const e=document.querySelector('#lb-ms .lb-ms-h h3');return e?e.textContent.trim():null}")
            check("헤더 '미션 현황'", h3 == "미션 현황", f"실제='{h3}'")
            #  v227 [감사] 예전 검사는 '.lb-ms-c 의 computed display' 를 읽되 요소가 없으면 'none' 을 돌려줘 통과했다.
            #    .lb-ms-c 는 game.html·src 어디에도 없다(CSS 잔재뿐 — 02-main.css:1106 · 11-v167.css:33) → 3개 뷰 모두 공회전.
            #    v167 계약('n/4 카운터 삭제')을 **요소 부재**로 직접 단언한다 — 카운터가 다시 생기면(숨김 CSS 가 덮어도) 깨진다.
            cnum = pg.evaluate("()=>document.querySelectorAll('#s-lobby .lb-ms-c').length")
            check("n/4 카운터(.lb-ms-c) 요소 없음 — v167 삭제", cnum == 0, f"{cnum}개")
            bx = pg.evaluate("""()=>{const st=document.getElementById('lb-stage'),b=document.querySelector('.lb-dm-badge'),
                    p=document.querySelector('#lb-now .lb-pill');
                if(!st||!b) return null; const s=st.getBoundingClientRect(),r=b.getBoundingClientRect();
                const cs=getComputedStyle(b), ps=p?getComputedStyle(p):null;
                const hit=[...document.querySelectorAll('.lb-node')].filter(n=>{
                    const q=n.getBoundingClientRect();
                    return !(q.right<r.left||q.left>r.right||q.bottom<r.top||q.top>r.bottom);}).length;
                //  배지는 2루 노드 라벨을 피해 마름모 위쪽 카드 여백으로 올라가 있다.
                //  따라서 포함 관계는 스테이지가 아니라 .lb-route 카드 기준으로 본다.
                const card=document.getElementById('lb-route').getBoundingClientRect();
                /*  v216e: 단일 열 압축 카드는 배지의 **조상**(.lb-route)을 숨긴다 — 자신의 display 만 보면 '보인다' 로
                    오판해 좌표 0 으로 '4개 겹침' 오탐(폰·태블릿). 조상까지 보는 판정은 offsetParent 다(주간 트랙과 같은 교정). */
                return {vis:(b.offsetParent!==null && getComputedStyle(b).display!=='none'),
                        left:Math.round(r.left-s.left), top:Math.round(r.top-s.top),
                        cardLeft:Math.round(r.left-card.left), cardTop:Math.round(r.top-card.top),
                        inside:(r.left>=card.left-1 && r.top>=card.top-1
                                && r.right<=card.right+1 && r.bottom<=card.bottom+1),
                        pad:cs.padding, radius:cs.borderRadius, fs:cs.fontSize, fw:cs.fontWeight,
                        pPad:ps&&ps.padding, pRadius:ps&&ps.borderRadius, pFs:ps&&ps.fontSize, pFw:ps&&ps.fontWeight,
                        overlap:hit};}""")
            if bx and bx["vis"]:
                #  좌측 상단 판정: 카드 좌측 여백 안쪽(≤12px) + 마름모 상단보다 위(top<0)
                check("데일리 미션 배지 좌측 상단",
                      bx["inside"] and bx["cardLeft"] <= 12 and bx["cardTop"] <= 20 and bx["top"] < 0, str(bx))
                check("배지 규격이 .lb-pill 과 동일",
                      bx["pad"]==bx["pPad"] and bx["radius"]==bx["pRadius"]
                      and bx["fs"]==bx["pFs"] and bx["fw"]==bx["pFw"],
                      f'{bx["pad"]}/{bx["radius"]}/{bx["fs"]}/{bx["fw"]} vs {bx["pPad"]}/{bx["pRadius"]}/{bx["pFs"]}/{bx["pFw"]}')
                check("배지가 미션 노드와 겹치지 않음", bx["overlap"]==0, f'{bx["overlap"]}개 겹침')
            elif vw >= 820:
                #  v227 [감사] 2열(≥820)에서는 마름모가 **반드시** 보인다 — 여기서 안 보이면 배지 검사 3종이 표본 0 이다.
                fails.append(f"[{vname}] 배지 — 2열인데 데일리 미션 배지가 안 보여 검사 불가(표본 0) — {bx}")
            else:
                #  v227 [감사] 예전 메모는 '이 높이 단계에서는 마름모 축약(정상)' 이라며 ✅ 로 셌다(표본 0 인데 통과 계수).
                #    까닭도 틀렸다 — v216 부터 마름모(.lb-route)는 높이가 아니라 **폭**(단일 열 <820)으로 숨는다
                #    (25-v216-keyvisual.css:189-191). 통과로 세지 않고 SKIP 으로 찍는다.
                skips.append(f"[{vname}] 배지 — 단일 열(<820)은 마름모(.lb-route)를 그리지 않는 설계(v216), 표본 0")

            # v167b: 로비 주간 보상 — 일자형 트랙 + 요일 구분점
            pg.evaluate("()=>{ G.weekly={date:null, day:3, cycle:1}; LB.render(); }")
            pg.wait_for_timeout(700)      # 채움 바 transition .35s 완료 대기
            #  ⚠ v215b: 넓은 화면에서는 주간 보상이 패널 **밖**(#lb-wk-host)으로 나가고
            #    패널 안 축약판(#lb-wk)은 숨는다. 그때 조상이 display:none 이라
            #    트랙 자신의 computed display 는 여전히 'block' 이다 — 아래 가드가
            #    그걸 놓쳐 폭 0px 을 '붕괴' 로 오탐했다(실측 1920×1080).
            #    조상까지 보는 판정은 offsetParent 다.
            wk = pg.evaluate("""()=>{const tr=document.getElementById('lb-wk-track');
                if(!tr||tr.offsetParent===null||getComputedStyle(tr).display==='none') return null;
                const f=document.getElementById('lb-wk-f');
                const ns=[...document.querySelectorAll('#lb-wk-nodes .wk-n, #lb-wk-dots .wk-n')];
                const t=tr.getBoundingClientRect();
                const mid=e=>{const r=e.getBoundingClientRect();return r.left+r.width/2;};
                return {n:ns.length, w:Math.round(t.width),
                        lefts:ns.map(x=>parseFloat(x.style.left)),
                        states:ns.map(x=>x.className.replace('wk-n','').trim().split(' ')[0]),
                        fillEnd:f.getBoundingClientRect().right, node3:ns[2]?mid(ns[2]):-1,
                        oldDots:document.querySelectorAll('.wk-d').length,
                        readable:(()=>{const s=document.getElementById('lb-wk-s');
                          return s?getComputedStyle(s).color:null;})()};}""")
            if wk:
                check("주간 트랙 폭 붕괴 없음", wk["w"] >= 60, f'{wk["w"]}px')
                check("요일 구분점 7개", wk["n"]==WK_DAYS, str(wk["n"]))
                check("구분점 등간격 0~100%",
                      all(abs(a-b)<0.05 for a,b in zip(wk["lefts"], [i/(WK_DAYS-1)*100 for i in range(WK_DAYS)])),
                      str(wk["lefts"]))
                check("달성 3칸 상태 반영",
                      wk["states"]==["done","done","done","next","lock","lock","lock"], str(wk["states"]))
                check("채움 끝이 3번째 점과 정렬", abs(wk["fillEnd"]-wk["node3"])<=2,
                      f'fill={wk["fillEnd"]:.1f} node3={wk["node3"]:.1f}')
                check("구형 도트 제거", wk["oldDots"]==0, str(wk["oldDots"]))
            else:
                #  트랙이 안 보이는 까닭은 둘이다 — ⑴ 높이가 모자라 축약, ⑵ v215b 에서
                #  패널 밖 전체 UI 로 교체. ⑵ 는 '표본 0' 이 아니라 **다른 UI 가 떠 있는
                #  상태**이므로, 사라지지 않았다는 것을 여기서 따로 못 박는다.
                host = pg.evaluate("""()=>{const h=document.getElementById('lb-wk-host');
                    if(!h||h.offsetParent===null) return null;
                    return {cells:h.querySelectorAll('.wk-cell').length,
                            btn:!!h.querySelector('#lbwk-wk-btn'),
                            w:Math.round(h.getBoundingClientRect().width)};}""")
                #  ⚠ 넓은 화면(≥820)에서는 host 가 **반드시** 있어야 한다. 없으면
                #    주간 보상이 통째로 사라진 것이다 — 조용히 넘기면 안 된다.
                if vw >= 820 or host:
                    check("주간 보상이 패널 밖 전체 UI 로 교체(7칸·수령 버튼)",
                          bool(host) and host["cells"] == WK_DAYS
                          and host["btn"] and host["w"] >= 240,
                          (f'{host["cells"]}칸 btn={host["btn"]} {host["w"]}px'
                           if host else '#lb-wk-host 가 보이지 않는다'))
                else:
                    #  v227 [감사] 예전엔 '주간 트랙 — 축약 단계' 를 ✅ 로 셌다(표본 0). 단일 열(<820)에서 로비 주간 트랙은
                    #    그리지 않는 설계다(v216 — .lb-rw display:none !important). 그 칸의 진행·상태 논리는
                    #    아래 '주간 보상 7칸'(미션 화면 #ms-wk-grid)과 verify_v168 ① 이 본다. 통과로 세지 않는다.
                    skips.append(f"[{vname}] 주간 트랙 — 단일 열(<820)은 로비에 그리지 않는 설계(v216), 표본 0")
                #  ※ 위 `if wk:` 가지는 v226 에서 도달하지 않는다(트랙이 어느 폭에서도 안 그려짐 — 03-ui.js placeWeekly).
                #    트랙이 다시 그려지면 그 기하를 재도록 남겨 둔다(그 자체가 v216 계약 위반 — verify_v170 ③ 이 잡는다).

            # 패널 클릭 → 미션 화면
            pg.evaluate("()=>document.getElementById('lb-ms').click()")
            pg.wait_for_timeout(420)
            on = pg.evaluate("()=>{const e=document.getElementById('s-mission');return !!(e&&e.classList.contains('on'))}")
            check("미션 영역 클릭 → 미션 화면", on)

            # ── 4. 미션 화면 탭 ──
            rows = pg.evaluate("()=>document.querySelectorAll('#ms-body .ms-row').length")
            check("일일 미션 4행", rows == 4, f"{rows}행")
            pg.evaluate("()=>document.querySelector('#s-mission .ms-seg button[data-ms-tab=\"weekly\"]').click()")
            pg.wait_for_timeout(320)
            cells = pg.evaluate("()=>document.querySelectorAll('#ms-wk-grid .wk-cell').length")
            check("주간 보상 7칸", cells == 7, f"{cells}칸")
            cols = pg.evaluate("()=>getComputedStyle(document.getElementById('ms-wk-grid')).gridTemplateColumns.split(' ').length")
            want = 4 if vw < 600 else 7
            check(f"주간 그리드 {want}열", cols == want, f"{cols}열")
            ovf = pg.evaluate("""()=>{let n=0;document.querySelectorAll('#ms-wk-grid .wk-cell').forEach(c=>{
                if(c.scrollWidth>c.clientWidth+1||c.scrollHeight>c.clientHeight+1) n++;});return n}""")
            check("주간 칸 내용 넘침 0", ovf == 0, f"{ovf}칸")
            # v167b: 안내 문구 2건 제거
            tx = pg.evaluate("""()=>{const b=document.getElementById('ms-body');
                return {lead:b.querySelectorAll('.ms-lead').length, note:b.querySelectorAll('.ms-note').length,
                        ad:b.textContent.indexOf('광고를 시청하면')>=0,
                        cyc:b.textContent.indexOf('새 주기가 시작')>=0,
                        btn:!!document.getElementById('ms-wk-btn')};}""")
            check("주간 탭 안내문 제거", (not tx["ad"]) and (not tx["cyc"]) and tx["lead"]==0 and tx["note"]==0, str(tx))
            check("주간 수령 버튼 유지", tx["btn"])

            if vname == "pc":
                #  v221 [검토] '박스 팝' 검사는 모바일(단일 열, #lb-stage 숨음)에서는 박스 = #lb-ms 패널이라 동어반복이었다.
                #  2열 로비(pc)에서 박스가 **홈인 보상 아이콘(.lb-home-ic)** 이고 터짐 크기(--bs)가 아이콘 크기인지 본다. 대조 V167_NEGCTRL=box / =ring.
                pg.evaluate("()=>{ goScreen('lobby'); const d=lbDaily(); d.att=true; d.battles=3; d.trains=1; d.claimed=false; LB.render(); }")
                pg.wait_for_timeout(400)
                icv = pg.evaluate("()=>{const i=document.querySelector('#lb-home-ov:not([hidden]) .lb-home-ic'); return !!(i && i.offsetParent!==null && i.getBoundingClientRect().width>0);}")
                if not icv:
                    fails.append("[pc] 박스 팝 — 홈인 아이콘이 안 보여 검사 불가(표본 0)")
                else:
                    #  v227 [감사] 홈인 오버레이 **기하** 3종(전면 덮음 · 아이콘 4배 · 마름모 내 수용)은 원래 모바일 블록에 있었다.
                    #    430(단일 열)에서는 #lb-route 가 display:none !important(25-v216-keyvisual.css:189-191)라
                    #    '전면 덮음' 은 0×0 대 0×0 비교로 공회전했고, 아이콘 두 검사는 ic=null 로 로그 한 줄 없이 빠졌다.
                    #    오버레이가 실제로 보이는 2열(여기, 위 icv 로 가시성 확인됨)로 옮긴다. 단색 반투명(v217e) 검사도
                    #    보이는 대상에서 한 번 더 본다(모바일 사본은 유지 — 검토 must_keep).
                    #    ⚠ pc 에서 처음 재는 값이다 — 첫 실행에서 깨지면 느슨하게 고치기 전에 스크린샷으로 실제 겹침부터 볼 것.
                    #    아이콘은 레이아웃 상자(offset*)로 잰다 — v218HomeBob(scale 1.09 · -6px) 위상에 따라 변형 사각형이
                    #    출렁여 표본 시점마다 판정이 갈리지 않게(확률적 QA). 아이콘의 offsetParent 는 절대배치 오버레이다.
                    ovp = pg.evaluate("""()=>{const o=document.getElementById('lb-home-ov'), s=document.getElementById('lb-stage').getBoundingClientRect();
                        const i=o.querySelector('.lb-home-ic'), a=o.getBoundingClientRect(), cs=getComputedStyle(o);
                        const L=a.left+i.offsetLeft, T=a.top+i.offsetTop, R=L+i.offsetWidth, B=T+i.offsetHeight;
                        return {ov:[Math.round(a.width),Math.round(a.height)], st:[Math.round(s.width),Math.round(s.height)],
                                cover:a.width>0 && a.height>0 && Math.abs(a.width-s.width)<2 && Math.abs(a.height-s.height)<2,
                                bg:cs.backgroundColor, bgi:cs.backgroundImage, blur:cs.backdropFilter||cs.webkitBackdropFilter||'',
                                icW:i.offsetWidth, icOP:i.offsetParent===o,
                                ic:[Math.round(L-s.left),Math.round(T-s.top),Math.round(R-s.left),Math.round(B-s.top)],
                                inside:(i.offsetParent===o && L>=s.left-1&&R<=s.right+1&&T>=s.top-1&&B<=s.bottom+1)};}""")
                    check("홈인 오버레이 주루도 전면 덮음", ovp["cover"], str(ovp))
                    check("오버레이가 주루 그림을 가린다(단색 반투명 ≥ .6 — 블러·그러데이션 없음)", _ov_solid(ovp),
                          f"bg={ovp.get('bg')} bgi={(ovp.get('bgi') or '')[:40]} backdrop={ovp['blur']}")
                    # v167b: 기존 상한 44px → 4배(176px). 하한 112px 로 판정한다.
                    check("홈인 아이콘 4배 확대", ovp["icW"] >= 112, f'{ovp["icW"]}px')
                    check("홈인 아이콘 마름모 내 수용", ovp["inside"], str(ovp))
                    if NEG.is_('box'):  NEG.expects("박스 = 홈인 보상 아이콘");  pg.evaluate("()=>{ window.claimFxBox = (el)=>el; }")
                    if NEG.is_('ring'): NEG.expects("도넛 링(.cb-ring) 0");     pg.evaluate("()=>{ const o=window.spawnClaimBurst; window.spawnClaimBurst=(t,b)=>{ o(t,b); const h=document.querySelector('.claim-burst'); if(h) h.insertAdjacentHTML('beforeend','<i class=\"cb-ring\"></i>'); }; }")
                    pg.evaluate("()=>document.getElementById('lb-home-b').click()"); pg.wait_for_timeout(360)
                    bx = pg.evaluate("""()=>{const b=document.querySelector('.claim-box'); const h=document.querySelector('.claim-burst'); const i=document.querySelector('.lb-home-ic');
                        return {box:b?b.className:null, isIcon:!!(b&&b.classList.contains('lb-home-ic')), pop:b?b.style.getPropertyValue('--pop'):null,
                                bs:h?parseFloat(h.style.getPropertyValue('--bs')):null, icW:i?Math.max(i.offsetWidth,i.offsetHeight):0, ring:document.querySelectorAll('.cb-ring').length};}""")
                    check("박스 = 홈인 보상 아이콘(.lb-home-ic) · --pop 1.3", bx["isIcon"] and bx["pop"] == "1.3", str(bx))
                    check("터짐 크기 --bs = 아이콘 크기(112~220)", bx["bs"] is not None and 112 <= bx["bs"] <= 220 and abs(bx["bs"] - bx["icW"]) <= 2, str(bx))
                    check("도넛 링(.cb-ring) 0 — v221 삭제", bx["ring"] == 0, str(bx["ring"]))
                    pg.wait_for_timeout(1000)
                    pg.evaluate("()=>{ try{closeRewardModal();}catch(e){} }"); pg.wait_for_timeout(300)
            if vname == "mobile":
                # ── 3. 주간 보상 순차 지급 · 오버플로 ──
                seq = pg.evaluate("""async ()=>{
                    const log=[];
                    G.weekly={date:null,day:0,cycle:1};
                    G.player.points=0; G.player.tickets=0;
                    for(let i=0;i<7;i++){
                      G.weekly.date=null;                     // 하루 경과 시뮬레이션
                      const r=await Api.claimWeekly(i,'tok');
                      log.push({i, ok:r.ok, pts:G.player.points, tix:G.player.tickets, day:G.weekly.day});
                    }
                    const dup=await Api.claimWeekly(0,'tok');  // 같은 날 재수령 시도
                    G.weekly.date=null;
                    const next=await Api.claimWeekly(0,'tok'); // 완주 후 새 주기
                    return {log, dupOk:dup.ok, dupCode:dup.code, cycle:G.weekly.cycle, nextOk:next.ok};
                }""")
                got_pts = seq["log"][-1]["pts"]; got_tix = seq["log"][-1]["tix"]
                check("주간 7칸 포인트 합 3,000", got_pts == 3000, f"{got_pts}P")
                check("주간 7칸 대전권 합 14(오버플로 허용)", got_tix == 14, f"{got_tix}장")
                check("같은 날 재수령 차단", (not seq["dupOk"]) and seq["dupCode"] == "ALREADY_CLAIMED", seq["dupCode"])
                check("완주 후 새 주기 진입", seq["nextOk"] and seq["cycle"] == 2, f"cycle={seq['cycle']}")

                # 광고 폴백 (adToken 없이 지급)
                fb = pg.evaluate("""async ()=>{ G.weekly={date:null,day:0,cycle:1}; G.player.points=0;
                    const r=await Api.claimWeekly(0,null);
                    return {ok:r.ok, fb:r.data&&r.data.adFallback, pts:G.player.points}; }""")
                check("광고 실패 폴백 지급", fb["ok"] and fb["fb"] and fb["pts"] == 100, str(fb))

                # ── 7. 가챠 마일스톤 계단 ──
                ms = pg.evaluate("()=>[0,99,100,199,200,300,400,500,900].map(n=>[n,gachaMilestoneRate(n)])")
                exp = [[0,0],[99,0],[100,0.01],[199,0.01],[200,0.02],[300,0.03],[400,0.04],[500,0.05],[900,0.05]]
                check("마일스톤 확률 계단", ms == exp, str(ms))

                # ── 8. 파크 팩터 ──
                pk = pg.evaluate("""()=>{const out={};
                    ['empty','town','dome','paradise'].forEach(k=>{
                      G.player.stadium=k; G.battle=null;
                      const f=parkFactor(); out[k]=[f.onBase,f.power,f.hr];});
                    G.player.stadium='empty';
                    // 경기 중에는 G.battle.park 가 고정값을 이긴다
                    G.battle={park:PARK_FACTORS.dome};
                    out.locked=parkFactor().name; G.battle=null;
                    return out;}""")
                check("파크 팩터 구장별 상이", pk["empty"] != pk["dome"] and pk["town"] != pk["dome"], str(pk))
                check("경기 중 파크 고정", pk["locked"] == "투수 친화", pk["locked"])

                # 파크 팩터의 실제 판정 반영 — 동일 시드 없이 대량 표본으로 방향성만 확인
                sim = pg.evaluate("""()=>{
                    const bat={atk:60,name:'b'}, pit={def:60,name:'p'};
                    const run=(key)=>{ G.battle={park:PARK_FACTORS[key]}; let hr=0,on=0;
                      for(let i=0;i<40000;i++){const r=simulateAtBat(bat,pit);
                        if(r.outcome!=='out'){on++; if(r.outcome==='홈런') hr++;}}
                      G.battle=null; return {on, hr};};
                    return {para:run('paradise'), dome:run('dome'), empty:run('empty')};}""")
                check("파라다이스 > 공터 > 돔 (홈런)",
                      sim["para"]["hr"] > sim["empty"]["hr"] > sim["dome"]["hr"], str(sim))
                check("파라다이스 > 돔 (출루)", sim["para"]["on"] > sim["dome"]["on"], str(sim))

                # ── 9. 04시 리셋 경계 ──
                rs = pg.evaluate("""()=>{const real=Api.now; const out={};
                    const at=(h)=>{const d=new Date(2026,7,12,h,30,0); Api.now=()=>d.getTime(); return lbToday();};
                    out.h03=at(3); out.h05=at(5); out.h23=at(23);
                    Api.now=real; return out;}""")
                check("03:30 은 전날로 집계", rs["h03"] != rs["h05"], str(rs))
                check("05:30 과 23:30 은 같은 날", rs["h05"] == rs["h23"], str(rs))

                # ── 10. 시즌 초기화 ── v239 [사용자 지시 30차]: '절반 이월 · 최소 10점'(seasonSoftReset) → 종료 승점의 80% 보전(rankSeasonCarry · 하한 없음)
                sr = pg.evaluate("()=>[0,4,10,40,120,260].map(v=>[v,rankSeasonCarry(v)])")
                check("시즌 초기화 80% 보전(내림)",
                      sr == [[0,0],[4,3],[10,8],[40,32],[120,96],[260,208]], str(sr))

                # ── 5. 프로필 메뉴 · 칭호 ──
                pg.evaluate("()=>{ G.player.wins=60; G.player.losses=10; openProfile('profile'); }")
                pg.wait_for_timeout(300)
                tabs = pg.evaluate("()=>[...document.querySelectorAll('#pf-seg button')].map(b=>b.textContent)")
                check("프로필 탭 4종", tabs == ["프로필","칭호","설정","마스터"], str(tabs))
                pg.evaluate("()=>switchProfileTab('title')"); pg.wait_for_timeout(220)
                nlock = pg.evaluate("()=>document.querySelectorAll('#pf-body .pf-trow:not(.lock)').length")
                check("칭호 해금 반영(60승)", nlock >= 5, f"{nlock}개 해금")
                pg.evaluate("()=>setTitle('win50')"); pg.wait_for_timeout(260)
                cap = pg.evaluate("()=>{const e=document.getElementById('lb-tier');"
                                  "return {txt:e.textContent.trim(), cls:e.classList.contains('lb-title')}}")
                check("칭호가 로비 티어 캡슐 대체", cap["cls"] and cap["txt"] == "에이스", str(cap))
                pg.evaluate("()=>switchProfileTab('settings')"); pg.wait_for_timeout(260)
                sw = pg.evaluate("()=>document.querySelectorAll('#pf-body .st-sw, #pf-body .st-na').length")
                check("설정 탭 토글 3종 이관", sw == 3, f"{sw}개")
                # v167b: .st-* 스타일이 #settings-modal 스코프라 프로필 탭에서 평문으로 깨졌던 회귀
                stx = pg.evaluate("""()=>{const b=document.querySelector('#pf-body .st-sw');
                    if(!b) return null; const r=b.getBoundingClientRect(), c=getComputedStyle(b);
                    const row=document.querySelector('#pf-body .st-row');
                    return {w:Math.round(r.width), h:Math.round(r.height), radius:c.borderRadius,
                            knobPos:getComputedStyle(b.querySelector('span')).position,
                            rowBg:getComputedStyle(row).backgroundColor,
                            danger:document.querySelectorAll('#pf-body .st-danger').length,
                            info:document.querySelectorAll('#pf-body .st-info').length,
                            build:(document.querySelector('#pf-body .st-info b')||{}).textContent};}""")
                if stx:
                    check("설정 토글 스위치 렌더(48x28)", stx["w"]==48 and stx["h"]==28, str(stx))
                    check("설정 행 배경 적용", stx["rowBg"]!="rgba(0, 0, 0, 0)", str(stx["rowBg"]))
                    check("노브 절대배치", stx["knobPos"]=="absolute", str(stx["knobPos"]))
                    check("초기화 버튼·정보 3행", stx["danger"]==1 and stx["info"]==3, str(stx))
                    #  버전이 오를 때마다 깨지지 않도록 형식만 검사한다(v164 방치 재발 방지가 목적).
                    import re as _re
                    check("빌드 표기 형식(v###)", bool(_re.fullmatch(r"v\d{2,4}[a-z]?", stx["build"] or "")), str(stx["build"]))
                # 토글 실동작 — transition .18s 가 끝난 뒤 읽어야 한다
                rd = lambda: pg.evaluate("""()=>{const b=document.getElementById('set-sound');
                    if(!b) return null;
                    return {on:b.classList.contains('on'),
                            knob:getComputedStyle(b.querySelector('span')).transform,
                            bgImg:getComputedStyle(b).backgroundImage.slice(0,15),
                            bgCol:getComputedStyle(b).backgroundColor};}""")
                t0 = rd()
                pg.evaluate("()=>document.getElementById('set-sound').click()"); pg.wait_for_timeout(420)
                t1 = rd()
                pg.evaluate("()=>document.getElementById('set-sound').click()"); pg.wait_for_timeout(420)
                t2 = rd()
                if t0 and t1 and t2:
                    check("설정 토글 상태 전환", t1["on"]!=t0["on"] and t2["on"]==t0["on"], f'{t0["on"]}→{t1["on"]}→{t2["on"]}')
                    _on  = t0 if t0["on"] else t1
                    _off = t1 if t0["on"] else t0
                    check("ON 노브 우측 이동", _on["knob"]!="none", str(_on["knob"]))
                    #  ⚠ transition(.18s) 이 끝나도 계산값에 서브픽셀 잔여가 남을 수 있다
                    #    (실측: matrix(1,0,0,1,0.0609196,0) → 'none' 비교가 산발적으로 실패).
                    #    v171 에서 3회 중 1회 109/1 로 떨어지던 오탐의 정체가 이것이다.
                    #    이동량이 1px 미만이면 원위치로 본다.
                    def _tx(m):
                        if not m or m == "none": return 0.0
                        try: return abs(float(m.strip("matrix() ").split(",")[4]))
                        except Exception: return 99.0
                    check("OFF 노브 원위치", _tx(_off["knob"]) < 1.0, str(_off["knob"]))
                    check("ON/OFF 배경 구분",
                          _on["bgImg"].startswith("linear-gradient") and _off["bgCol"]!="rgba(0, 0, 0, 0)",
                          f'on={_on["bgImg"]} off={_off["bgCol"]}')
                pg.evaluate("()=>document.getElementById('set-bgm').click()"); pg.wait_for_timeout(380)
                bg = pg.evaluate("""()=>{const b=document.getElementById('set-bgm');
                    return {cls:b.classList.contains('on'), eng:(typeof BGM!=='undefined')?BGM.isOn():null};}""")
                check("BGM 토글이 엔진에 반영", bg["eng"] is None or bg["cls"]==bg["eng"], str(bg))
                # v167b: ⚙ 버튼 제거 — 프로필로 통합
                check("⚙ 설정 버튼 제거", pg.evaluate("()=>document.querySelectorAll('.lb-set').length")==0)
                pg.evaluate("()=>switchProfileTab('master')"); pg.wait_for_timeout(240)
                mh = pg.evaluate("()=>{const e=document.querySelector('#pf-master-host .um-embed');"
                                 "return e? e.querySelectorAll('button').length : 0}")
                check("마스터 탭 이관", mh > 20, f"버튼 {mh}개")
                pg.evaluate("()=>closeProfile()"); pg.wait_for_timeout(240)

                # ── 2. 홈인 보상 오버레이 → 수령 → 모달 ──
                pg.evaluate("()=>{ goScreen('lobby'); const d=lbDaily(); d.att=true; d.battles=3; d.trains=1; d.claimed=false; LB.render(); }")
                pg.wait_for_timeout(320)
                ov = pg.evaluate("""()=>{const o=document.getElementById('lb-home-ov');
                    if(!o||o.hidden) return null;
                    return {blur:getComputedStyle(o).backdropFilter||getComputedStyle(o).webkitBackdropFilter,
                            bg:getComputedStyle(o).backgroundColor, bgi:getComputedStyle(o).backgroundImage,
                            btn:!!document.getElementById('lb-home-b')};}""")
                if ov:
                    #  v227 [감사] '전면 덮음'·'아이콘 4배'·'마름모 내 수용' 은 위 pc 블록으로 옮겼다 — 여기(단일 열)서는
                    #    #lb-stage 가 숨어 0×0 비교로 공회전하거나(덮음) 로그 없이 빠졌다(아이콘 2종).
                    #  v217e [사용자 지시] "그라데이션/블러 백드롭 등이 일체 없는 메인" — 오버레이의 의도(주루 그림을 가리고 수령 버튼을 띄운다)는
                    #  그대로, 수단만 방사형 그러데이션 + blur(3px) → **단색 반투명**(알파 ≥ .6)으로 바뀌었다.
                    #  (계산 스타일 검사라 숨은 단계에서도 CSS 규칙을 본다 — 검토 must_keep 으로 모바일 사본 유지)
                    check("오버레이가 주루 그림을 가린다(단색 반투명 ≥ .6 — 블러·그러데이션 없음)", _ov_solid(ov),
                          f"bg={ov.get('bg')} bgi={(ov.get('bgi') or '')[:40]} backdrop={ov['blur']}")
                    check("수령 버튼 존재", ov["btn"])
                    #  v218: 단일 열(모바일)에서는 #lb-stage 가 display:none 이라 연출이 **보이는 조상**(#lb-ms)에 걸린다 — closest 로 본다.
                    #    수령 순간의 터짐(.claim-burst 조각 ≥ 20)도 센다. V167_NEGCTRL=burst → spawnClaimBurst 를 비워 이 검사가 깨지는지 증명.
                    #  v220: 연출 롤백(v218 수준) — 발광·터짐·플래시·모달만 본다. V167_NEGCTRL=burst 로 터짐 검사의 발화를 증명.
                    #  v221 [사용자 지시] 도넛 링(.cb-ring) 삭제 → 박스 팝(.claim-box) + 후광 2·광선 12·별 8·조각 26. 대조 burst 는 후광·광선·별 검사도 같이 깨뜨린다.
                    if NEG.is_('burst'):    NEG.expects("수령 터짐", "수령 후광·광선·별");   pg.evaluate("()=>{ window.spawnClaimBurst = ()=>{}; }")
                    pg.evaluate("()=>document.getElementById('lb-home-b').click()")
                    pg.wait_for_timeout(360)
                    fx = pg.evaluate("()=>{const s=document.getElementById('lb-stage'); const t=s.closest('.claim-fx');"
                                     "return {fx:!!t, on:t?(t.id||t.className.split(' ')[0]):null, visible:t?t.offsetParent!==null:null,"
                                     " flash:!!document.querySelector('.claim-flash'), burst:document.querySelectorAll('.claim-burst .cb-sp').length,"
                                     " halo:document.querySelectorAll('.claim-burst .cb-halo').length, ray:document.querySelectorAll('.claim-burst .cb-ray').length,"
                                     " star:document.querySelectorAll('.claim-burst .cb-star').length, ring:document.querySelectorAll('.cb-ring').length,"
                                     " box:(document.querySelector('.claim-box')||{}).className||null,"
                                     " v219:document.querySelectorAll('.rw-stamp,.rw-confetti,.rw-coin').length}}")
                    check("수령 연출(금빛+플래시) 재생 — 보이는 대상", fx["fx"] and fx["visible"] and fx["flash"], str(fx))
                    check("수령 터짐(.claim-burst 조각 ≥ 20)", fx["burst"] >= 20, str(fx["burst"]))
                    check("v219 연출(도장·색종이·코인) 없음 — 롤백 확인", fx["v219"] == 0, str(fx["v219"]))
                    check("수령 후광·광선·별(.cb-halo ≥ 2 · .cb-ray ≥ 8 · .cb-star ≥ 4)", fx["halo"] >= 2 and fx["ray"] >= 8 and fx["star"] >= 4, str(fx))
                    check("도넛 링(.cb-ring) 0 — v221 삭제", fx["ring"] == 0, str(fx["ring"]))
                    check("박스 팝(.claim-box) 재생", bool(fx["box"]), str(fx["box"]))
                    pg.wait_for_timeout(900)
                    md = pg.evaluate("""()=>{const m=document.getElementById('reward-modal'); if(!m) return null;
                        return {rows:[...m.querySelectorAll('.rwm-row b')].map(b=>b.textContent.trim()),
                                ok:!!m.querySelector('.rwm-ok')};}""")
                    check("보상 모달 표시", md is not None and md["ok"], str(md))
                    if md: check("모달 보상 내용", md["rows"] == ["+ 500 P", "+ 1"], str(md["rows"]))
                    # v167b: 아이콘 1.5배(60→90px) · 회전광선 제거 · 글로우2겹 + 파티클
                    fx2 = pg.evaluate("""()=>{const i=document.querySelector('#reward-modal .rwm-ico img');
                        if(!i) return null; const c=getComputedStyle(i);
                        const gl=document.querySelector('#reward-modal .rwm-glow');
                        const sp=document.querySelector('#reward-modal .rwm-sp');
                        return {w:c.width, h:c.height,
                                ray:document.querySelectorAll('#reward-modal .rwm-ray').length,
                                glow:document.querySelectorAll('#reward-modal .rwm-glow').length,
                                glowAnim:gl?getComputedStyle(gl).animationName:null,
                                sp:document.querySelectorAll('#reward-modal .rwm-sp').length,
                                spAnim:sp?getComputedStyle(sp).animationName:null};}""")
                    if fx2:
                        check("보상 아이콘 1.5배(90px)", fx2["w"]=="90px" and fx2["h"]=="90px", str(fx2))
                        check("회전 광선 제거", fx2["ray"]==0, str(fx2["ray"]))
                        #  v169: 글로우가 2겹 원형 맥박 → 3겹 부정형 파동으로 바뀌었다.
                        #  여기서는 '회전 광선이 아닌 글로우가 여러 겹 존재한다'까지만 본다.
                        #  파동 형태의 세부 검증은 verify_v169.py ⑦ 항목이 담당한다.
                        check("글로우 다중 레이어", fx2["glow"]>=2, str(fx2))
                        check("빛 파티클 방사", fx2["sp"]>=10 and fx2["spAnim"]=="v167Spark", str(fx2))
                    pg.evaluate("()=>closeRewardModal()"); pg.wait_for_timeout(300)
                    hid = pg.evaluate("()=>document.getElementById('lb-home-ov').hidden")
                    check("수령 후 오버레이 종료", hid)
                else:
                    fails.append(f"[{vname}] 홈인 오버레이가 안 떠서 수령 연출 검사 불가(표본 0) — 430×932 에서는 떠야 한다")   # v221 [검토] '정상' 메모로 삼키지 않는다

                # ── 6. 한 판 더 ──
                pg.evaluate("()=>{ G.player.tickets=3; goScreen('result'); }")
                pg.wait_for_timeout(320)
                rb = pg.evaluate("""()=>{const b=document.getElementById('post-rematch');
                    const line=document.querySelector('#s-result .post-result-topline');
                    if(!b||!line) return null; const r=b.getBoundingClientRect(), l=line.getBoundingClientRect();
                    const ic=b.querySelector('.rm-ic'), t=b.querySelector('.rm-t');
                    return {n:b.querySelector('.rm-n').textContent, empty:b.classList.contains('empty'),
                            iconBeforeText: ic.getBoundingClientRect().left < t.getBoundingClientRect().left,
                            rightAligned: (l.right - r.right) < 24, w:Math.round(r.width), h:Math.round(r.height)};}""")
                check("한 판 더 버튼 존재", rb is not None)
                if rb:
                    check("대전권 잔량 표시", rb["n"] == "3", rb["n"])
                    check("아이콘이 텍스트 앞", rb["iconBeforeText"])
                    check("결과창 우측 상단 배치", rb["rightAligned"], f"우측여백 {rb}")
                    check("터치 타깃 ≥36px", rb["h"] >= 36, f"{rb['h']}px")
                pg.evaluate("()=>{ G.player.tickets=0; refreshRematchBtn(); }")
                pg.wait_for_timeout(220)
                rb0 = pg.evaluate("""()=>{const b=document.getElementById('post-rematch');
                    const s=document.getElementById('post-rematch-sub');
                    return {empty:b.classList.contains('empty'), sub:s.hidden?'':s.textContent.trim()};}""")
                check("대전권 0 → 비활성 스타일", rb0["empty"], str(rb0))
                check("대전권 0 → 회복 타이머 안내", len(rb0["sub"]) > 0, rb0["sub"])
                pg.evaluate("()=>document.getElementById('post-rematch').click()")
                pg.wait_for_timeout(360)
                cf = pg.evaluate("""()=>{const t=[...document.querySelectorAll('button')].map(b=>b.textContent);
                    return t.some(x=>x.indexOf('광고 보고 받기')>=0);}""")
                check("대전권 0 → 광고 선택지 노출", cf)
                pg.keyboard.press("Escape"); pg.wait_for_timeout(200)

            # 문서 스크롤 / JS 오류
            #  ※ 앞선 시나리오에서 띄운 모달·확인창을 먼저 걷어낸다. 남아 있으면
            #    테스트 아티팩트가 제품 결함으로 오판된다.
            pg.evaluate("""()=>{['reward-modal','profile-modal','settings-modal','user-master-panel']
                .forEach(id=>{const e=document.getElementById(id); if(e) e.remove();});
                document.querySelectorAll('.gconfirm,.gconfirm-wrap,#game-confirm,.modal-dim').forEach(e=>e.remove());
                goScreen('lobby');}""")
            #  화면 진입 애니메이션(scrIn: translateY 8px → 0)이 도는 동안에는
            #  문서 높이가 일시적으로 4~8px 커진다. v166 에도 있는 기존 동작이므로
            #  '정착한 뒤' 측정해야 한다. 값이 두 번 연속 같아지면 정착으로 본다.
            sc, prev = None, object()
            for _ in range(14):               # 최대 약 2.8초
                pg.wait_for_timeout(200)
                sc = pg.evaluate("()=>document.documentElement.scrollHeight-window.innerHeight")
                if sc == prev and sc <= 1:
                    break
                prev = sc
            check("로비 문서 스크롤 0", sc <= 1, f"{sc}px")
            check("JS 오류 0", len(errs) == 0, str(errs[:2]))
            ctx.close()
        br.close()
    httpd.shutdown()

    print("\n".join("  ✅ " + n for n in notes))
    if skips:
        print("\n".join("  ⏭ SKIP " + s for s in skips))
    if fails:
        print("\n".join("  ❌ " + f for f in fails))
        print(f"\n═══ 통과 {len(notes)} / 실패 {len(fails)} ═══")
    else:
        print(f"\n═══ 전부 통과 ({len(notes)}항목) ═══")
    if NEG.on:
        return NEG.verdict([f.split(" — ")[0] for f in fails])
    return 1 if fails else 0

if __name__ == "__main__":
    sys.exit(main())
