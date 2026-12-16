import os
"""
shot_compare.py — 뷰포트 × 화면 스크린샷 캡처 및 픽셀 비교
사용: python3 shot_compare.py <출력디렉터리> [포트]
     python3 shot_compare.py --diff <A디렉터리> <B디렉터리>
"""
import asyncio, json, os, sys, threading, functools, http.server, socketserver
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = (__import__("os").environ.get("CHROME_BIN") or __import__("shutil").which("chromium") or __import__("shutil").which("google-chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")

VIEWPORTS = [("pc1280", 1280, 720), ("tab768", 768, 1024),
             ("mob390", 390, 844), ("mob360", 360, 640)]
SCREENS = ["lobby", "gacha", "deck", "col", "records", "shop"]


async def capture(outdir, port):
    os.makedirs(outdir, exist_ok=True)
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", port), functools.partial(Q, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%d/game.html" % port
    errs = []
    async with async_playwright() as p:
        br = await p.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
        for vn, w, h in VIEWPORTS:
            ctx = await br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            pg = await ctx.new_page()
            pg.on("pageerror", lambda e: errs.append(str(e)[:110]))
            await pg.goto(url, wait_until="load")
            await pg.wait_for_timeout(2300)
            # 애니메이션 정지 — 프레임 타이밍 차이로 인한 오탐 제거
            await pg.add_style_tag(content="*,*::before,*::after{animation:none!important;transition:none!important}")
            await pg.evaluate("startGame()")
            await pg.wait_for_timeout(1200)
            await pg.evaluate("G.player.tickets=3; G.ticketAt=Api.now()-45*60*1000; LB.render();")
            await pg.wait_for_timeout(400)
            for s in SCREENS:
                await pg.evaluate("goScreen('%s')" % s)
                await pg.wait_for_timeout(650)
                await pg.screenshot(path="%s/%s_%s.png" % (outdir, vn, s))
            await ctx.close()
        await br.close()
    srv.shutdown()
    print(json.dumps({"captured": len(VIEWPORTS) * len(SCREENS), "dir": outdir,
                      "pageErrors": errs[:5]}, ensure_ascii=False))


def diff(a, b):
    from PIL import Image, ImageChops
    rows = []
    for f in sorted(os.listdir(a)):
        pa, pb = os.path.join(a, f), os.path.join(b, f)
        if not os.path.exists(pb):
            rows.append((f, "B없음", None)); continue
        ia, ib = Image.open(pa).convert("RGB"), Image.open(pb).convert("RGB")
        if ia.size != ib.size:
            rows.append((f, "크기다름 %s vs %s" % (ia.size, ib.size), None)); continue
        d = ImageChops.difference(ia, ib)
        bbox = d.getbbox()
        if bbox is None:
            rows.append((f, "동일", 0)); continue
        px = sum(1 for p in d.getdata() if p != (0, 0, 0))
        tot = ia.size[0] * ia.size[1]
        rows.append((f, "차이 %d px (%.4f%%) bbox=%s" % (px, px / tot * 100, bbox), px))
    same = sum(1 for r in rows if r[2] == 0)
    print("== 스크린샷 대조 %d장 ==" % len(rows))
    print("완전 동일: %d / 차이 있음: %d" % (same, len(rows) - same))
    for f, msg, px in rows:
        mark = "OK " if px == 0 else "DIFF"
        print("  %s %-22s %s" % (mark, f, msg))


if __name__ == "__main__":
    if sys.argv[1] == "--diff":
        diff(sys.argv[2], sys.argv[3])
    else:
        asyncio.run(capture(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 9101))
