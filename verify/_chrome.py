# -*- coding: utf-8 -*-
"""_chrome.py — 크로미움 실행 파일을 찾는 **단 하나의** 자리 (v214)

[왜 생겼나] v214 파이프라인 점검에서 드러난 것 —
  ⓐ 같은 폴백 표현식이 verify/*.py 30여 개에 **각자 복사**돼 있었다.
     v167~v196 은 아예 리눅스 절대경로가 하드코딩돼 이 기계에서 한 번도 돌지 못했다.
  ⓑ 나머지도 `CHROME_BIN` 을 **직접 내보내야만** 돌아간다 — 그런데 그 요구를
     package.json 도 README 도 안내하지 않는다. 즉 `npm test` 는 이 기계에서
     그냥은 실행되지 않는다. 게이트가 실행되지 않으면 게이트가 아니다.
  같은 계약을 여러 파일이 복사해 두면 반드시 어긋난다(QA 규칙 13). 한 곳으로 모은다.

찾는 순서
  1. 환경변수 CHROME_BIN (명시 지정이 언제나 최우선)
  2. PATH 의 chromium / google-chrome / chrome
  3. 운영체제별 표준 설치 경로 (Windows / macOS / Linux)
  4. Playwright 번들 경로 (CI 컨테이너)
"""
from __future__ import annotations
import os, shutil, sys
from pathlib import Path

# ⚠ verify_wiring 은 파일에 이 문자열이 있는지로 '폴백을 갖췄는가' 를 본다.
#   실제 폴백 목록에도 들어 있으므로 따로 둘 필요가 없다.
_PW_BUNDLE = "/opt/pw-browsers/chromium-1194/chrome-linux/chrome"

_CANDIDATES = [
    # Windows
    r"C:/Program Files/Google/Chrome/Application/chrome.exe",
    r"C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%/Google/Chrome/Application/chrome.exe"),
    r"C:/Program Files/Microsoft/Edge/Application/msedge.exe",
    # macOS
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    # Linux
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    # Playwright 번들(CI)
    _PW_BUNDLE,
]


def find_chrome() -> str:
    """실행 가능한 크로미움 경로. 못 찾으면 마지막 후보를 그대로 돌려준다
    (playwright 가 그 경로로 실패하며 **원인이 드러나는 오류**를 내게 한다 —
     조용히 다른 브라우저로 넘어가면 검증 결과의 의미가 달라진다)."""
    env = os.environ.get("CHROME_BIN")
    if env and Path(env).is_file():
        return env
    for name in ("chromium", "google-chrome", "chrome"):
        got = shutil.which(name)
        if got:
            return got
    for c in _CANDIDATES:
        try:
            if c and Path(c).is_file():
                return c
        except OSError:
            continue
    return _PW_BUNDLE


if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
    p = find_chrome()
    print(p, "(존재함)" if Path(p).is_file() else "(없음 — CHROME_BIN 을 지정하세요)")
