# v214: Windows 콘솔은 cp949 라 '✅'·'—' 에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다(v201 이 _game_harness 에
#   넣은 것과 같은 조치 — 이 옛 파일들에는 없었다).
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
import os,sys,threading,http.server,socketserver,functools,time
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PORT=8641
from playwright.sync_api import sync_playwright

# ⚠ v214: 단일 스레드 TCPServer 는 크롬이 여는 **병렬 연결**을 거절한다. 그 페이지는
#   일부 스크립트가 빠진 채 로드되고(실측: api.js 누락 → `Api is not defined`),
#   검증기는 그것을 제품 결함으로 오인한다. v201 이 _game_harness 에 넣은 것과 같은 조치다.
class _ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
h=functools.partial(Q,directory=ROOT)

httpd=_ThreadedTCPServer(("127.0.0.1",PORT),h)
threading.Thread(target=httpd.serve_forever,daemon=True).start(); time.sleep(0.4)
fails,notes=[],[]
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path=(__import__("os").environ.get("CHROME_BIN") or __import__("shutil").which("chromium") or __import__("shutil").which("google-chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"),args=["--no-sandbox"])
    for vname,vw,vh,dsr in [("mobile",430,932,2),("tablet",768,1024,2),("pc",1920,1080,1)]:
        ctx=br.new_context(viewport={"width":vw,"height":vh},device_scale_factor=dsr)
        pg=ctx.new_page(); errs=[]
        pg.on("pageerror",lambda e:errs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{PORT}/game.html",wait_until="load"); pg.wait_for_timeout(2400)
        pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){};goScreen('leaderboard')}")
        pg.wait_for_timeout(1100)
        def ck(n,c,d=""): (notes if c else fails).append(f"[{vname}] {n}"+(f" — {d}" if d and not c else ""))

        # ① 축 구성 — 누적 3종이 비율 2종보다 앞
        segs=pg.evaluate("()=>[...document.querySelectorAll('#lb-seg-b button')].map(b=>({n:b.textContent.replace(/[^가-힣]/g,''),c:b.dataset.cum}))")
        names=[x['n'] for x in segs]
        ck("① 8개 축", len(segs)==8, str(names))
        ck("① 누적 3종 신설(홈런·안타·탈삼진)", set(['홈런','안타','탈삼진'])<=set(names), str(names))
        ck("① 누적이 비율보다 앞", max(names.index('홈런'),names.index('안타'),names.index('탈삼진'))
                                  < min(names.index('타율'),names.index('평균자책')), str(names))
        ck("① 누적 부문 표식", sum(1 for x in segs if x['c']=='1')==3, str([x['c'] for x in segs]))

        # ② 규정 기준 상향
        q=pg.evaluate("""()=>{const c=ensureCareer(); c.team.g=30;
            return {pa:lbQualifyPA(), outs:lbQualifyOuts(), inn:lbQualifyInn(),
                    pa0:(function(){c.team.g=0;const v=lbQualifyPA();c.team.g=30;return v;})(),
                    outs0:(function(){c.team.g=0;const v=lbQualifyOuts();c.team.g=30;return v;})()};}""")
        ck("② 하한 75타석 (기존 10)", q["pa0"]==75, str(q))
        ck("② 하한 189아웃=63이닝 (기존 9)", q["outs0"]==189, str(q))
        ck("② 30경기 기준 225타석", q["pa"]==225, str(q))
        ck("② 30경기 기준 570아웃(190이닝)", q["outs"]==570 and q["inn"]==190, str(q))

        # ③ 조정 지표 — 평균 회귀
        adj=pg.evaluate("""()=>({
            small:+lbAdjAvg(5,10).toFixed(3),      // 10타수 5안타 = 실제 .500
            mid:+lbAdjAvg(60,200).toFixed(3),      // 200타수 .300
            big:+lbAdjAvg(140,400).toFixed(3),     // 400타수 .350
            eraSmall:+lbAdjEra(0,9).toFixed(2),    // 3이닝 무실점 = 실제 0.00
            eraBig:+lbAdjEra(50,570).toFixed(2),
            lg:LB_LEAGUE_AVG, lgEra:LB_LEAGUE_ERA});""")
        ck("③ 소표본 .500 → 리그평균 쪽으로 축소", 0.30 < adj["small"] < 0.345, str(adj))
        ck("③ 대표본은 실제값에 근접", abs(adj["big"]-0.350) < 0.03, str(adj))
        ck("③ 3이닝 무실점이 ERA 0.00 이 아님", adj["eraSmall"] > 3.0, str(adj))
        ck("③ 리그 평균 실측값 반영", abs(adj["lg"]-0.324)<0.001 and abs(adj["lgEra"]-5.04)<0.01, str(adj))

        # ④ 규정 충족자 중 최고 기록
        best=pg.evaluate("""()=>{const c=ensureCareer(); c.team.g=30; c.players={};
            const B=ALL_CARDS.filter(x=>x.type==='batter');
            // 규정 미달(고타율) vs 규정 충족(중간타율)
            c.players[B[0].id]={bat:{pa:40, ab:40, h:24}, pit:null};      // .600 이지만 미달
            c.players[B[1].id]={bat:{pa:300, ab:300, h:108}, pit:null};   // .360 충족
            c.players[B[2].id]={bat:{pa:300, ab:300, h:90}, pit:null};    // .300 충족
            const b=lbBestQualified('avg');
            return {picked:b?findCard(b.id).name:null, val:b?+b.value.toFixed(3):null,
                    raw:b?+b.raw.toFixed(3):null, isB1:b?b.id===B[1].id:false,
                    my:lbMyValue('avg')};}""")
        ck("④ 규정 미달자는 제외", best["isB1"], str(best))
        ck("④ 충족자 중 최고를 대표값으로", best["raw"]>0.35, str(best))
        ck("④ 조정값이 실제보다 낮음(평균 회귀)", best["val"] < best["raw"], str(best))

        # ⑤ 구단 선택 버튼 — 구단명 잘림 없음 · 높이 균일
        pg.evaluate("()=>switchLbBoard('club')"); pg.wait_for_timeout(1000)
        pk=pg.evaluate("""()=>{const bs=[...document.querySelectorAll('.lbd-pick')];
            const hs=[...new Set(bs.map(b=>Math.round(b.getBoundingClientRect().height)))];
            const clip=bs.filter(b=>{const e=b.querySelector('em');
                return e.scrollHeight>e.clientHeight+1 || e.scrollWidth>e.clientWidth+1;}).length;
            const names=bs.map(b=>b.querySelector('em').textContent);
            const long=bs.filter(b=>b.querySelector('em').textContent.length>=8);
            return {n:bs.length, heights:hs, clipped:clip, names,
                    longN:long.length,
                    longLines:long.map(b=>{const e=b.querySelector('em');
                        return Math.round(e.getBoundingClientRect().height/parseFloat(getComputedStyle(e).lineHeight));})};}""")
        ck("⑤ 구단 8개", pk["n"]==8, str(pk["n"]))
        ck("⑤ 버튼 높이 균일", len(pk["heights"])==1, str(pk["heights"]))
        ck("⑤ 구단명 잘림 0", pk["clipped"]==0, f'{pk["clipped"]}개 잘림')
        ck("⑤ 긴 이름은 2줄 이내", all(l<=2 for l in pk["longLines"]), str(pk["longLines"]))

        # ⑥ 구단 리스트 — 배지 대신 로고
        lg=pg.evaluate("""()=>{const rows=[...document.querySelectorAll('#lb-body .lbd-row.club')];
            const ems=[...document.querySelectorAll('#lb-body .lbd-row.club .lbd-em img')];
            const badges=document.querySelectorAll('#lb-body .lbd-row.club .lbd-cl').length;
            const hs=[...new Set(rows.map(r=>Math.round(r.getBoundingClientRect().height)))];
            return {rows:rows.length, logos:ems.length, badges,
                    loaded:ems.filter(i=>i.complete&&i.naturalWidth>0).length,
                    heights:hs, srcOk:ems.every(i=>/emblem|data:/.test(i.getAttribute('src')||''))};}""")
        ck("⑥ 리스트 8행", lg["rows"]==8, str(lg["rows"]))
        ck("⑥ 배지 대신 로고", lg["logos"]==8 and lg["badges"]==0, str(lg))
        ck("⑥ 로고 실제 로드", lg["loaded"]==8, f'{lg["loaded"]}/8')
        ck("⑥ 항목 높이 상향(≥50px)·균일", len(lg["heights"])==1 and lg["heights"][0]>=50, str(lg["heights"]))

        ck("JS 오류 0", len(errs)==0, str(errs[:2]))
        ctx.close()
    br.close()
httpd.shutdown()
print("\n".join("  ✅ "+n for n in notes))
if fails:
    print("\n".join("  ❌ "+f for f in fails)); print(f"\n═══ 통과 {len(notes)} / 실패 {len(fails)} ═══")
else: print(f"\n═══ 전부 통과 ({len(notes)}항목) ═══")
#  v222 [검토]: 이 파일은 실패를 찍기만 하고 종료코드 0 으로 끝났다 — `npm test` 의 && 체인이 실패를 못 봤다(v168·v170·v172·v173·v175 공통).
import sys as _sys_exit
_sys_exit.exit(1 if fails else 0)
