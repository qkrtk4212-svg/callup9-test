#!/usr/bin/env python3
"""Browser smoke test for manifest loading, decoding, buses, and BGM/SFX playback."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
from pathlib import Path

from playwright.async_api import async_playwright
from local_server import serve_directory

ROOT = Path(__file__).resolve().parents[1]
# v166: 다른 13개 검증 스크립트와 동일한 폴백을 붙인다.
#   이 스크립트만 폴백이 없어 CHROME_BIN 미설정 환경에서 종료코드 1로 즉시 실패했고,
#   npm 회귀 체인이 오디오 단계에서 끊기는 원인 중 하나였다.
CHROME = (os.environ.get("CHROME_BIN") or shutil.which("chromium") or shutil.which("google-chrome")
          or (__import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"))
if not os.path.exists(CHROME):
    CHROME = None


async def main() -> None:
    if not CHROME:
        raise SystemExit("Chromium not found; set CHROME_BIN")
    errors: list[str] = []
    with serve_directory(ROOT) as base_url:
      async with async_playwright() as pw:
          browser = await pw.chromium.launch(
              executable_path=CHROME,
              args=["--no-sandbox", "--disable-dev-shm-usage", "--allow-file-access-from-files",
                    "--autoplay-policy=no-user-gesture-required"],
          )
          page = await browser.new_page(viewport={"width": 390, "height": 844})
          page.on("pageerror", lambda err: errors.append(str(err)))
          await page.goto(base_url+"/game.html", wait_until="load", timeout=90000)
          result = await page.evaluate("""async()=>{
            const f=document.querySelector('.opening-frame'); if(f) f.remove();
            try{ TapGate.disable(); }catch(e){}
            /* v166: v147 에서 파일 음원(AudioCore.loadManifest / loadEntry / 디코딩 버퍼)이
               폐기되고 전량 합성으로 바뀌었는데도 이 검증기는 구 API 를 계속 호출해
               ReferenceError 로 항상 실패했다. 현행 합성 API 기준으로 재작성한다. */
            await SFX.unlock();                    // 반환값 없는 함수 — 상태는 isUnlocked() 로 본다
            const warm = SFX._warm();
            const unlocked = SFX.isUnlocked();
            await BGM.start('game');
            SFX.play('bat_hit'); SFX.play('mitt',{delay:.08}); SFX.play('out');
            await new Promise(r=>setTimeout(r,600));
            const ctx = SFX.ctx();
            return {unlocked, warm,
                    ctxState: ctx?ctx.state:null,
                    sfxKeys: SFX._keys().length,
                    bgm: BGM.state(),
                    tracks: BGM.tracks(),
                    trackInfo: BGM.trackInfo('game'),
                    cueOpening: BGM.cueInfo('opening')};
          }""")
          await browser.close()
    tracks = result.get("tracks") or []
    ok = (
        not errors
        and result.get("unlocked")
        and result.get("ctxState") == "running"
        and result.get("sfxKeys", 0) >= 20            # 효과음 뱅크(v164 기준 26종 이상)
        and result.get("bgm", {}).get("key") == "game"
        and result.get("bgm", {}).get("playing")
        and len(tracks) == 10                          # 트랙 8 + 큐 스코어 2(opening/gachaPre)
        and (result.get("trackInfo") or {}).get("bpm")
        and (result.get("cueOpening") or {}).get("events", 0) > 0
    )
    print(json.dumps({"ok": ok, "result": result, "pageErrors": errors[:5]}, ensure_ascii=False, indent=2))
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
