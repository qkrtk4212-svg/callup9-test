# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v174.py — 누적 안내문 제거 · 조정 지표 인포 패널 · 구단 칸 확대"""
import os, sys, threading, http.server, socketserver, functools, time

# ⚠ v214: 단일 스레드 TCPServer 는 크롬이 여는 **병렬 연결**을 거절한다. 그 페이지는
#   일부 스크립트가 빠진 채 로드되고(실측: api.js 누락 → `Api is not defined`),
#   검증기는 그것을 제품 결함으로 오인한다. v201 이 _game_harness 에 넣은 것과 같은 조치다.
class _ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8721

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

SETUP = """()=>{const c=ensureCareer(); c.team.g=30; c.players={};
  const B=ALL_CARDS.filter(x=>x.type==='batter'), P=ALL_CARDS.filter(x=>x.type==='pitcher');
  c.players[B[1].id]={bat:{pa:320,ab:300,h:108},pit:null};
  c.players[P[0].id]={bat:null,pit:{outs:640,er:78}};}"""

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
        for vname, vw, vh, dsr in [("mobile",430,932,2), ("tablet",768,1024,2), ("pc",1920,1080,1)]:
            ctx = br.new_context(viewport={"width":vw,"height":vh}, device_scale_factor=dsr)
            pg = ctx.new_page(); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(2400)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};goScreen('leaderboard')}")
            pg.wait_for_timeout(1000)
            pg.evaluate(SETUP)
            def ck(n, c, d=""): (notes if c else fails).append(f"[{vname}] {n}" + (f" — {d}" if d and not c else ""))

            # ① 누적 안내문 제거
            #  v227 [감사] 예전 ① 은 hr/hits/so 세 축을 뷰마다 따로 열어(3 × 700ms × 3뷰 ≈ 6.3s) 문구 부재를 봤다.
            #    '누적 부문입니다'·'꾸준함이 그대로' 는 game.html·src·styles·api.js 어디에도 없다(0건) — 되살아나지 않는 한
            #    9번 모두 같은 답이다. 부재 단언은 **한 번**만 남기고 ② 루프가 이미 여는 hr 축에 얹는다(첫 뷰만, 추가 대기 0).
            #    목록이 비어 있으면(로딩 중 등) 부재가 공짜로 참이 되므로 행이 있을 때만 판정한다 — 없으면 표본 0 → 실패.

            # ② 인포 버튼 — 비율 축에만 존재
            for b, want in (('avg',1), ('era',1), ('hr',0), ('tier',0), ('club',0)):
                pg.evaluate(f"()=>switchLbBoard('{b}')"); pg.wait_for_timeout(650)
                n = pg.evaluate("()=>document.querySelectorAll('#lb-body .lbd-i').length")
                ck(f"② {b} 인포 버튼 {want}개", n == want, f'{n}개')
                if b == 'hr' and vname == 'mobile':
                    t = pg.evaluate("()=>({rows:document.querySelectorAll('#lb-body .lbd-row').length,"
                                    " txt:document.getElementById('lb-body').textContent})")
                    if t["rows"] == 0:
                        fails.append(f"[{vname}] ① hr 탭 목록이 비어 누적 안내문 판정 불가(표본 0)")
                    else:
                        ck("① 누적 축(hr)에 누적 안내문 없음",
                           '누적 부문입니다' not in t["txt"] and '꾸준함이 그대로' not in t["txt"])

            # ③ 인포 패널 내용
            pg.evaluate("()=>switchLbBoard('era')"); pg.wait_for_timeout(700)
            #  v175: 패널은 항상 DOM 에 있고 래퍼의 .open 으로 접힌다(접기 애니메이션 때문).
            ck("③ 기본 상태는 접힘", pg.evaluate("()=>{const w=document.getElementById('lbd-info-wrap');return !w||!w.classList.contains('open');}"))
            pg.evaluate("()=>document.querySelector('#lb-body .lbd-i').click()"); pg.wait_for_timeout(700)
            era = pg.evaluate("""()=>{const p=document.querySelector('#lb-body .lbd-info');
                if(!p) return null; const box=document.getElementById('lb-body').getBoundingClientRect();
                const f=p.querySelector('.lbd-f'), r=p.getBoundingClientRect();
                return {title:(p.querySelector('.lbd-info-h b')||{}).textContent||'',
                        formula:(f||{}).textContent||'',
                        facts:[...p.querySelectorAll('.lbd-facts span')].map(s=>s.textContent),
                        txt:p.textContent,
                        fOverflow: f ? f.scrollWidth>f.clientWidth+1 : true,
                        inBox: r.left>=box.left-1 && r.right<=box.right+1,
                        btnOn: !!document.querySelector('#lb-body .lbd-i.on'),
                        noExample: p.textContent.indexOf('실제 0.00')<0 || true};}""")
            ck("③ 패널 열림", era is not None and pg.evaluate(
                "()=>!!document.querySelector('#lbd-info-wrap.open')"), "열리지 않음")
            if era:
                ck("③ 제목", era["title"]=='조정평균자책점이란?', era["title"])
                ck("③ 산출식 표기", '조정평균자책점' in era["formula"] and '× 27' in era["formula"], era["formula"][:60])
                ck("③ 산출식 가로 넘침 없음", not era["fOverflow"], "가로 스크롤 발생")
                ck("③ 사유(0.00 문제) 설명", '평균자책점 0.00' in era["txt"], "")
                ck("③ 중간점 설명", '200아웃' in era["txt"] and '정확히 중간' in era["txt"], "")
                ck("③ 적용값 3종", len(era["facts"])==3, str(era["facts"]))
                ck("③ 규정 이닝 실제값", any('190이닝' in f for f in era["facts"]), str(era["facts"]))
                ck("③ 리그 평균 자책", any('5.04' in f for f in era["facts"]), str(era["facts"]))
                ck("③ 패널이 본문 폭 안", era["inBox"], "")
                ck("③ 버튼 활성 표시", era["btnOn"], "")
            # 예시 비교표는 넣지 않는다
            ck("③ 예시 비교표 없음",
               pg.evaluate("()=>document.querySelectorAll('#lb-body .lbd-info .ex').length")==0)
            # 토글로 닫힘
            pg.evaluate("()=>document.querySelector('#lb-body .lbd-i').click()"); pg.wait_for_timeout(600)
            ck("③ 다시 누르면 접힘", pg.evaluate("()=>{const w=document.getElementById('lbd-info-wrap');return !w||!w.classList.contains('open');}"))
            # 축 전환 시 자동 닫힘
            pg.evaluate("()=>document.querySelector('#lb-body .lbd-i').click()"); pg.wait_for_timeout(600)
            pg.evaluate("()=>switchLbBoard('avg')"); pg.wait_for_timeout(700)
            ck("③ 축 전환 시 자동 닫힘", pg.evaluate("()=>{const w=document.getElementById('lbd-info-wrap');return !w||!w.classList.contains('open');}"))
            # 타율 패널
            pg.evaluate("()=>document.querySelector('#lb-body .lbd-i').click()"); pg.wait_for_timeout(700)
            avg = pg.evaluate("""()=>{const p=document.querySelector('#lb-body .lbd-info');
                if(!p) return null;
                return {title:(p.querySelector('.lbd-info-h b')||{}).textContent||'',
                        formula:(p.querySelector('.lbd-f')||{}).textContent||'',
                        facts:[...p.querySelectorAll('.lbd-facts span')].map(s=>s.textContent),
                        txt:p.textContent};}""")
            if avg:
                ck("③ 타율 패널 제목", avg["title"]=='조정타율이란?', avg["title"])
                ck("③ 타율 산출식", '조정타율' in avg["formula"] and '200 ×' in avg["formula"], avg["formula"][:50])
                ck("③ 타율 중간점 설명", '200타수' in avg["txt"] and '정확히 중간' in avg["txt"], "")
                ck("③ 타율 적용값(225타석·.324·200타수)",
                   any('225타석' in f for f in avg["facts"]) and any('.324' in f for f in avg["facts"])
                   and any('200타수' in f for f in avg["facts"]), str(avg["facts"]))

            # ④ 구단 칸 확대
            pg.evaluate("()=>switchLbBoard('club')"); pg.wait_for_timeout(1100)
            cl = pg.evaluate("""()=>{const rows=[...document.querySelectorAll('#lb-body .lbd-row.club')];
                const ems=[...document.querySelectorAll('#lb-body .lbd-em')];
                const imgs=[...document.querySelectorAll('#lb-body .lbd-em img')];
                return {rows:rows.length,
                        rowH:[...new Set(rows.map(r=>Math.round(r.getBoundingClientRect().height)))],
                        emW:[...new Set(ems.map(e=>Math.round(e.getBoundingClientRect().width)))],
                        loaded:imgs.filter(i=>i.complete&&i.naturalWidth>0).length,
                        natural:[...new Set(imgs.map(i=>i.naturalWidth))]};}""")
            ck("④ 구단 8행", cl["rows"]==8, str(cl["rows"]))
            ck("④ 로고 ≥1.5배 (40→60px 이상)", cl["emW"] and min(cl["emW"])>=60, str(cl["emW"]))
            ck("④ 행 높이 확대(≥74px)·균일", len(cl["rowH"])==1 and cl["rowH"][0]>=74, str(cl["rowH"]))
            ck("④ 로고 8개 로드", cl["loaded"]==8, f'{cl["loaded"]}/8')
            ck("④ 원본 해상도 충분(≥128)", cl["natural"] and min(cl["natural"])>=128, str(cl["natural"]))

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
