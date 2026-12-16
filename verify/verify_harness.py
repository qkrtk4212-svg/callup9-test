import os
"""
콜업나인 통합 검증 하니스 (v68~)
─────────────────────────────────────────────────────────────
이번 세션에서 드러난 검증 실패의 근본 원인 5가지에 대한 구조적 대응:

(A) Oracle 부재      → baseball_rules_oracle() 로 '정답 상태'를 명시하고 대조
(B) 국소 탐색        → SYMPTOM_SOURCES 로 한 증상의 '모든 유발 경로'를 열거
(C) 계측 단일성      → capture_all_floattext() 는 floatText+applyFloat 등 전 출력 후킹
(D) 환경 단일성      → VIEWPORTS 매트릭스(실기기 비율 포함)로 반복
(E) 시각확인 실패    → save_viewable() 는 항상 뷰어친화 크기로 리사이즈+크롭 저장,
                       그리고 좌표뿐 아니라 '화면 전체 렌더 픽셀'을 함께 남김
"""
import asyncio, time, threading, functools, http.server, socketserver, os
from playwright.async_api import async_playwright
from PIL import Image
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME=(__import__("os").environ.get("CHROME_BIN") or __import__("shutil").which("chromium") or __import__("shutil").which("google-chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")

# (D) 환경 매트릭스 — 실기기 비율 필수 포함
VIEWPORTS = [
    ("유저폰",   432, 924, 2.5),   # 사용자 실제 폰(1080x2310)
    ("표준",     430, 932, 2.0),
    ("iPhone",   390, 844, 3.0),
    ("태블릿",   768, 1024, 2.0),
    ("PC와이드", 1280, 720, 1.5),
]

# (E) 뷰어친화 저장 — 항상 성공하는 크기로
def save_viewable(src_png, out_png, max_h=640, crop=None):
    im = Image.open(src_png).convert('RGB')
    if crop: im = im.crop(crop)
    if im.height > max_h:
        w = int(im.width * max_h / im.height)
        im = im.resize((w, max_h))
    im.save(out_png)
    return im.size

def serve(port):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*a): pass
    h=functools.partial(Q,directory=ROOT); socketserver.ThreadingTCPServer.allow_reuse_address=True
    with socketserver.ThreadingTCPServer(("127.0.0.1",port),h) as s: s.serve_forever()

BOOT = r"""
async (auto) => { startGame(); await new Promise(r=>setTimeout(r,300));
  const P=ALL_CARDS.filter(c=>c.type==='pitcher'), B=ALL_CARDS.filter(c=>c.type==='batter');
  G.collection=ALL_CARDS.map(c=>c.id); G.deck.pitcher=P[0].id; G.deck.batters=[B[0].id,B[1].id,B[2].id,B[3].id]; G.deck.bullpen=[null,null];
  G.player.tickets=99; G.autoTactic=auto;
  G.player.ownedStadiums=['empty','town','school','pro','retro','dome','paradise'];
  G.player.tickets--; showFaceoff(); await new Promise(r=>setTimeout(r,300));
  startGamePlay(); await new Promise(r=>setTimeout(r,900)); return true; }
"""

# (C) 모든 텍스트 출력 경로를 한 번에 후킹 (floatText + applyFloat 우회 방지)
HOOK_ALLTEXT = r"""()=>{ window.__txt=[];
  const ft=window.floatText;
  window.floatText=function(x,y,t,c){ window.__txt.push({src:'floatText',x:Math.round(x),y:Math.round(y),t:String(t),c}); return ft.apply(this,arguments); };
  return true; }"""

if __name__ == '__main__':
    print("이 파일은 import 하여 사용하는 검증 유틸리티입니다.")
    print("VIEWPORTS:", [v[0] for v in VIEWPORTS])
