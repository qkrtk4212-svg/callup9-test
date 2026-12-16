#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""merged_smoke.py — **납품본**(callup-nine-merged.html)을 직접 검증한다 (v214)

[왜 생겼나] v214 파이프라인 점검에서 드러난 것 —
  **모든 브라우저 검증기가 `game.html` 만 연다.** 33개 goto 가 전부 그렇다.
  그런데 사용자에게 나가는 것은 `merge.py` 가 만든 `callup-nine-merged.html` 이다.
  즉 **우리가 납품하는 파일은 한 번도 실행돼 본 적이 없었다.**
  merge.py 가 스크립트 하나를 빠뜨리거나, 순서를 뒤집거나, 에셋 경로를 놓쳐도
  QA 전체가 초록으로 통과한다 — 검사 대상이 다른 파일이기 때문이다.

[무엇을 재나] 납품본이 **실제로 굴러가는가**를 화면과 네트워크로 본다.
  M1 예외 없음      — 로드·진입·플레이 동안 자바스크립트 예외 0
  M2 자급자족       — 문서 자체 말고 **네트워크 요청이 0** 이다(전부 인라인됐다는 뜻)
  M3 자산 동일      — 셀 277 · 런타임 텍스처 12 (game.html 과 같다)
  M4 버전 일치      — 납품본의 타이틀·뱃지가 game.html 과 같다
  M5 실제 진행      — 경기에 들어가 프레임이 돌고 투구·타격이 일어난다
  M6 캔버스 그림    — 필드 캔버스가 비어 있지 않다(픽셀이 실제로 칠해진다)
  M7 카드 키트·메뉴 (v222) — 납품본 안에서 **실제로 디코드**해 본다(game.html 검증기는 dev 서버 경로만 본다 — 검토):
     M7a 구단×등급 72조합의 카드를 그려 .cd-bg 배경이 400×500 · .cd-frame 이 800×1000 · .cd-club 아이콘이 디코드된다(전부 data:)
     M7b 메뉴 상단 배경 5장(2000×667 ×4 · 기록실 1672×941) · 덱 구장 1122×1402 · 유저캐 전용 배경·포트레이트 2장(1122×1402)이 디코드된다 (v223)
     M7c (v228 → v229 → v232) 대전 준비 그림 — v232(23차 "이 테마로 바꿔보자") assets/faceoff3 9장(fo4-* — 구장 세로/가로 · 청/적 효과 뒤/앞 · 청/적 대치선 · VS,
         전부 보드 층 요소의 CSS 배경)이 **게임이 띄운 대전 준비 화면에서** 제 요소에 놓여 디코드되고, 원본 파일과 같은 크기 · 같은 data URI 다.
         가로 화면용 구장(fo4-stadium-pc)은 PC 뷰(1280×800)로 잠깐 바꿔 재고 360×800 으로 되돌린다(세로 화면에선 그 층이 mobile 그림을 그린다).
         v228 의 assets/faceoff · .fo2-* 는 v229 에서, v229~v231 의 assets/faceoff2 · .fo3-bg/.fo3-lines/.fo3-fx 는 v232 에서 사라졌다.
     M7d (v232) 대전 준비 글꼴 — CallupDisplay(Black Han Sans · OFL — assets/BlackHanSans-Regular.ttf)의 @font-face src 가 원본과 같은 data:font/ttf 이고
         대전 준비 화면에서 document.fonts 에 'loaded' 로 실리며, 캔버스 폭이 대체 글꼴과 다르다(실제로 그 글꼴로 그린다).
     M7e (v235) PLAY BALL · 빛줄기 그림 — 26차 새 그림 3장(assets/pb/p2.webp — PLAY BALL 버튼 · assets/fx/stream-blue|red.webp — 사선 빛줄기, 전부 JS 문자열 → data:)이
         게임이 띄운 대전 준비 화면에서 버튼 그림(.fo3-pb img)의 src · FO_STREAM 의 두 값으로 원본과 같은 data URI 이고 디코드 크기가 원본과 같다(폴더 파일 목록 = 자리 표).
  M8 고화질 포트레이트 (v228) — "에셋팩은 기존의 고화질본을 우선할 것."
     M8a PORTRAITS_HQ 의 값 전부(assets/portraits-hq 의 파일 전부)가 data: 로 들어 있고 디코드된다(폭 1000 이상 · 원본과 같은 크기)
     M8b 대전 준비 화면이 그 고화질본을 실제로 그린다 — 고화질본이 있는 7명으로 짠 덱의 홈 팀 7칸(v229: #fo-c1 .fo3-p > img.fo3-por)이 전부 PORTRAITS_HQ 원본
  M2c (v228) 대전 진입(대전권 → 광고 → 대전 준비 측정 끝) 동안 data: 아닌 요청이 0 이다 — M2b(세션 전체)의 그 화면 구간

음성 대조: MERGED_NEGCTRL=1 → M2a·M2b · 2 → M1·M5a · 3 → M7a · 4·5 → M7b · (v228) 6 → M7c(v232: faceoff3/fo4-vs.webp) · 7 → M8a · 8 → M8b · 9 → M2c(+M2b)
  · (v232) 10 → M7d(글꼴 TTF) · (v235) 11 → M7e(PLAY BALL 그림 p2.webp).
  42 = 발화 · 43 = 침묵(부순 사본은 ROOT 에 만들고 끝나면 지운다).

⚠ 이 검증기는 **게임 로직을 다시 보지 않는다.** 그건 play_feel 등이 game.html 로 한다.
  여기서 묻는 것은 오직 "빌드가 그 결과물을 온전히 만들었는가" 다.

사용:  python verify/merged_smoke.py [port] [seconds]
"""
from __future__ import annotations
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

import os, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "verify"))
from _game_harness import serve, SETUP, FACEOFF_START_WORDS, CLICK_FACEOFF_START_JS
from _negctrl import Control
from playwright.sync_api import sync_playwright

# ══ 음성 대조 (QA 규칙 11) ═══════════════════════════════════════════════
#  이 검출기가 잡으려는 결함은 **빌드가 납품본을 온전히 만들지 못한 것**이다 —
#  merge.py 가 스크립트를 빠뜨리거나, 순서를 뒤집거나, 에셋을 인라인하지 못한 경우.
#  런타임 변조로는 만들 수 없다(빌드 산출물 자체가 검사 대상이다). 그래서 결함을
#  그대로 재현한다 — **일부러 부순 납품본 사본**을 만들어 그것을 검사하게 한다.
#  (이 파일은 처음부터 argv[3] 로 다른 파일을 지정할 수 있게 열어 뒀지만,
#   '실제로 울린다' 를 증명한 적은 없었다. 그 증명을 환경변수 한 줄로 못 박는다.)
NEG = Control("MERGED", {
    "1": "인라인되지 않은 외부 <script src> 를 납품본 사본에 주입 — merge.py 가 "
         "에셋·스크립트를 인라인하지 못한 상태 그대로다",
    "2": "src 파일 하나의 본문을 납품본 사본에서 제거 — merge.py 가 "
         "src 파일 하나를 빠뜨린 상태 그대로다",
    "3": "카드 키트 프레임 한 장(frame-trainee.png)의 data URI 를 1×1 GIF 로 바꾼 사본 — "
         "merge.py 가 키트 에셋을 잘못 인라인한 상태. M7a 가 깨져야 한다",
    "4": "메뉴 상단 비주얼 한 장(hero-col.webp)의 data URI 를 1×1 GIF 로 바꾼 사본. M7b 가 깨져야 한다",
    "5": "유저캐 투수 포트레이트(uc-pitcher.webp)의 data URI 를 1×1 GIF 로 바꾼 사본. M7b(유저캐 절)가 깨져야 한다",
    # v228 — 새 에셋 묶음(대전 준비 그림 · 고화질 포트레이트)마다 대조 하나씩. 6·7 은 3~5 와 같은 '잘못 인라인한 그림'이다.
    # v229 — 대전 준비 그림이 assets/faceoff2 3장으로 바뀌어 6 의 과녁을 fo3-fx.webp(.fo3-fx 의 CSS 배경 — VS 선 · VS, 알파 있는 위 그림)로 옮겼다.
    # v232 — 테마가 assets/faceoff3 9장(fo4-*)으로 바뀌어 과녁을 fo4-vs.webp(.fo4-vs 의 CSS 배경 — 선수 위 VS)로 옮겼다.
    "6": "대전 준비 VS 그림(faceoff3/fo4-vs.webp — .fo4-vs 의 CSS 배경)의 data URI 를 1×1 GIF 로 바꾼 사본. M7c 가 깨져야 한다",
    "7": "고화질 포트레이트 한 장(portraits-hq/b153.webp — 이 검증기의 덱 밖)의 data URI 를 1×1 GIF 로 바꾼 사본. "
         "M8a 만 깨져야 한다(M8b 의 홈 7명에는 없다)",
    "8": "faceoffPortraitSrc 에서 PORTRAITS_HQ 우선을 잘라낸 사본(고화질본이 실려 있어도 224px 포트레이트를 그린다) — "
         "M8b 가 깨져야 한다(M8a 는 그대로 — 표는 멀쩡히 디코드된다)",
    "9": "renderFaceoff 첫머리에 인라인되지 않은 그림 요청 하나를 심은 사본(대전 준비 화면에서만 나가는 요청) — "
         "M2c 가 깨져야 한다. M2b(세션 전체)는 그 구간을 품으므로 같이 깨진다",
    # v232 — 새 에셋(글꼴 TTF)마다 대조 하나: 잘못 인라인한 글꼴(1×1 GIF)은 FontFace 가 'error' 로 끝난다
    "10": "대전 준비 글꼴(BlackHanSans-Regular.ttf)의 data URI 를 1×1 GIF 로 바꾼 사본. M7d 가 깨져야 한다",
    # v235 — 새 에셋(PLAY BALL · 빛줄기)마다 대조 하나: 버튼 그림을 잘못 인라인한 사본
    "11": "PLAY BALL 그림(assets/pb/p2.webp — FO_PB.src 의 JS 문자열)의 data URI 를 1×1 GIF 로 바꾼 사본. M7e 가 깨져야 한다",
})
NEG_GIF = "data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw=="
#  모드 → (1×1 GIF 로 바꿀 에셋, 깨져야 하는 검사)
NEG_GIF_MODES = {
    "3": ("assets/cards/kit/frame-trainee.png", "M7a"),
    "4": ("assets/menu/hero-col.webp", "M7b"),
    "5": ("assets/userchar/uc-pitcher.webp", "M7b"),
    "6": ("assets/faceoff3/fo4-vs.webp", "M7c"),
    "7": ("assets/portraits-hq/b153.webp", "M8a"),
    "10": ("assets/BlackHanSans-Regular.ttf", "M7d"),
    "11": ("assets/pb/p2.webp", "M7e"),
}
#  모드 8 — src/15-faceoff.js faceoffPortraitSrc 의 고화질 우선(에셋 경로가 없는 줄이라 납품본에도 원문 그대로 들어간다)
NEG_HQ_PREF = "(Object.prototype.hasOwnProperty.call(PORTRAITS_HQ, c.id) ? PORTRAITS_HQ[c.id] : null) || portraitSrc(c.id)"
#  모드 9 — 대전 준비 화면을 그릴 때만 나가는 요청(서버에 없는 파일 — 404 여도 '요청이 나갔다' 는 같다)
NEG_FO_HOOK = "function renderFaceoff(o){"
NEG_FO_LEAK = " try{ (new Image()).src = 'negctrl-faceoff-leak.webp?' + Date.now(); }catch(_e){}"


def _data_uri(rel: str) -> str:
    """merge.py data_uri 와 같은 꼴(mime;base64)."""
    import base64
    p = ROOT / rel
    mime = {".png": "image/png", ".webp": "image/webp", ".ttf": "font/ttf"}[p.suffix.lower()]
    return "data:%s;base64,%s" % (mime, base64.b64encode(p.read_bytes()).decode("ascii"))
NEG_EXTERNAL = '<script src="styles/negctrl-not-inlined.js"></script>\n'
#  merge.py 는 src/*.js 를 파일명 순서대로 `\n;\n` 로 이어 붙여 **인라인 스크립트 하나**로
#  만든다(구분 표식이 없다). 그래서 '파일 하나가 빠졌다' 는 그 파일의 본문이 결과물에서
#  없어진 모양이다 — 그대로 재현한다.
#  ⚠ 02-state.js 를 고른 이유: 에셋 경로 치환을 받지 않아 **원문 그대로** 들어가 있고
#    (다른 파일 절반은 data URI 치환 때문에 원문과 다르다), G·saveGame 을 정의하므로
#    빠지면 보나 마나 부팅이 깨진다 — 무해하게 빠지는 파일로는 대조가 서지 않는다
#    (첫 시도에서 DEMO_USER_FIXTURE 스크립트를 지웠더니 게임이 멀쩡히 돌아 대조가 죽었다).
NEG_DROP_SRC = "src/02-state.js"

CHROME = (os.environ.get("CHROME_BIN") or shutil.which("chromium")
          or shutil.which("google-chrome")
          or r"C:/Program Files/Google/Chrome/Application/chrome.exe"
          or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 9080
SECONDS = float(sys.argv[2]) if len(sys.argv) > 2 else 30
# 3번째 인자로 다른 파일을 지정할 수 있다 — **음성 대조**(일부러 부순 사본)에 쓴다.
#   검출기는 고치기 전/부순 상태에서 실제로 울려 봐야 계약이 된다(rule 11).
MERGED = sys.argv[3] if len(sys.argv) > 3 else "callup-nine-merged.html"

fails: list[str] = []


def chk(cond, label, detail=""):
    if cond:
        print(f"  PASS  {label}")
    else:
        print(f"  FAIL  {label}  {detail}")
        fails.append(f"{label} {detail}")


# ══ v228 → v229 — 대전 준비 화면 · 고화질 포트레이트 (M7c · M8a · M8b · M2c) ═══════════════════════
#  [사용자 지시 19차] "게임시작의 경우 첨부한 이미지처럼 만들기 위하여 에셋팩을 전달하니 재구성할 것." · "에셋팩은 기존의 고화질본을 우선할 것."
#  → 새 에셋 묶음 둘(v228: assets/faceoff 7장 · assets/portraits-hq 14장). 규칙(v222): 새 에셋 묶음을 넣으면 **납품본 안에서 실제로 디코드**해 본다
#    — 다른 브라우저 검증기(verify_v228 · verify_v229 포함)는 game.html(dev 서버 경로)만 열어, merge.py 가 이 묶음을 놓쳐도 초록이다.
#  [사용자 지시 20차 · v229] "게임 시작 전은 전달한 것을 토대로 화면 새로 구성." — 배경 레이어 팩을 합성한 assets/faceoff2 3장(1080×1920)으로 갈아 끼웠다:
#    fo3-stadium(#s-faceoff 배경 cover) · fo3-bg(.fo3-bg — 선수 아래) · fo3-lines(빛줄기 — 선수 뒤) · fo3-fx(.fo3-fx — VS, 알파 — 선수 위). 전부 CSS 배경(v229 styles/41-v229.css ① → v230 styles/42-v230.css ① — 이름표 층은 v230 에서 없어졌다).
#    assets/faceoff 와 .fo2-* 는 지워졌고(styles/40-v228.css ② 도), 버튼 글자는 '경기 시작' → '게임 시작'(참고 그림). 포트레이트 표(PORTRAITS_HQ 14장)는 그대로.
#  기대값은 **원본 파일에서** 만든다(제품의 표 PORTRAITS_HQ · CSS 로 만들면 눈이 먼다 — v222 kv_sets C3 교훈):
#    크기는 WebP 머리에서, '그 파일이 맞다' 는 merge.py 와 같은 꼴의 data URI 의 길이 + 끝 48자(지문)로.
#  ⚠ 지문 · data URI 를 검사 detail 에 찍지 않는다 — base64 안의 'M1' 같은 조각이 음성 대조의 expects(부분 문자열)에 맞아
#    죽은 대조를 '발화' 로 보이게 만든다. detail 에는 이름 · 크기 · 참/거짓만.

def _webp_size(p: Path) -> tuple[int, int]:
    """WebP 머리(VP8L 무손실 · VP8X 확장 · VP8 손실)에서 가로×세로."""
    b = p.read_bytes()[:30]
    if len(b) < 30 or b[:4] != b"RIFF" or b[8:12] != b"WEBP":
        return (0, 0)
    cc = b[12:16]
    if cc == b"VP8L":
        bits = int.from_bytes(b[21:25], "little")
        return ((bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1)
    if cc == b"VP8X":
        return (int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1)
    if cc == b"VP8 ":
        return (int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF)
    return (0, 0)


def _expect(rel: str) -> dict:
    """원본 파일 → {w, h, len, tail} — 납품본 안의 data URI 가 '이 파일' 인지 가리는 지문."""
    w, h = _webp_size(ROOT / rel)
    uri = _data_uri(rel)
    return {"w": w, "h": h, "len": len(uri), "tail": uri[-48:]}


#  대전 준비 그림 9장의 자리(v232 — styles/44-v232.css ①: 전부 #fo3-board 층 요소의 CSS 배경). <img> 자리는 지금 없다(종류 'img' 는 다음 그림을 위해 남긴다).
#  넷째 칸 = 잴 뷰: 'phone' 은 이 검증기의 360×800 그대로 · 'pc' 는 1280×800 으로 잠깐 바꿔서(가로 화면 구장은 pcw 에서만 그 층에 놓인다 — 컨테이너 쿼리).
#  assets/faceoff3 의 파일 목록과 이 표의 이름이 다르면 M7c 가 실패한다(새 그림이 생기면 자리를 적어 넣어야 검사가 그 그림을 본다 —
#  '모르는 그림은 건너뛴다' 로 두면 그 그림은 영원히 무검사다). 크기는 원본 WebP 머리에서 읽는다(_expect) — 효과 · 대치선 · VS 는 알파가 있는 그림인데,
#  '같은 파일' 은 data URI 길이 + 끝 48자 지문으로 가리므로 알파까지 한 번에 묶인다(지문이 다르면 불투명 사본이어도 FAIL).
FO_PLACES = [
    ["fo4-stadium-mobile", "bg", "#s-faceoff .fo4-stadium", "phone"],      # 구장(z 0) — 세로 화면 · 세로 PC
    ["fo4-stadium-pc", "bg", "#s-faceoff .fo4-stadium", "pc"],             # 구장(z 0) — 가로 PC(1280×800 에서 잰다)
    ["fo4-blue-behind", "bg", "#s-faceoff .fo4-behind.fo4-blue", "phone"],  # 청 효과 — 선수 뒤(z 10)
    ["fo4-red-behind", "bg", "#s-faceoff .fo4-behind.fo4-red", "phone"],
    ["fo4-blue-front", "bg", "#s-faceoff .fo4-front.fo4-blue", "phone"],    # 청 효과 — 선수 앞(z 30)
    ["fo4-red-front", "bg", "#s-faceoff .fo4-front.fo4-red", "phone"],
    ["fo4-blue-line", "bg", "#s-faceoff .fo4-line.fo4-blue", "phone"],      # 대치선(z 40 — 회전) · v231 까지의 '.fo3-lines i:nth-child(3)' 자리
    ["fo4-red-line", "bg", "#s-faceoff .fo4-line.fo4-red", "phone"],
    ["fo4-vs", "bg", "#s-faceoff .fo4-vs", "phone"],                        # VS(z 45)
]
PC_VIEW = {"width": 1280, "height": 800}
#  M7d(v232) — 대전 준비 글꼴: CallupDisplay @font-face 의 src(data URI 지문은 파이썬이 준 기대값과 견준다) · document.fonts 상태 · 캔버스 폭(대체 글꼴과 다르면 실제로 그 글꼴)
FONT_JS = r"""async (E)=>{
  try{ await Promise.race([document.fonts.ready, new Promise((_, j)=> setTimeout(()=> j(new Error('t')), 8000))]); }catch(e){}
  const srcs = []; const walk = rs => { for(const r of rs){ if(r.cssRules) walk(r.cssRules); else if(r.constructor && r.constructor.name === 'CSSFontFaceRule'
      && r.style.getPropertyValue('font-family').replace(/["']/g, '').trim() === 'CallupDisplay') srcs.push(r.style.getPropertyValue('src')); } };
  for(const ss of document.styleSheets){ try{ walk(ss.cssRules); }catch(e){} }
  const url = s => { const m = /url\(["']?(.*?)["']?\)/.exec(s || ''); return m ? m[1] : ''; };
  const us = srcs.map(url), same = us.some(u => !!E && u.length === E.len && u.endsWith(E.tail)), data = us.length > 0 && us.every(u => u.startsWith('data:font/ttf'));
  const faces = [...document.fonts].filter(f => String(f.family).replace(/["']/g, '').trim() === 'CallupDisplay').map(f => f.status);
  const cx = document.createElement('canvas').getContext('2d'), T = 'AI 상대 게임 시작 User 0123';
  cx.font = '40px CallupDisplay, monospace'; const w1 = cx.measureText(T).width; cx.font = '40px monospace'; const w2 = cx.measureText(T).width;
  const tnm = document.querySelector('#s-faceoff .fo3-tnm');
  return {n:srcs.length, data, same, faces, w1, w2, fam:tnm ? getComputedStyle(tnm).fontFamily.slice(0, 40) : ''}; }"""


def _hq_deck(stems: list[str]) -> dict | None:
    """고화질본이 있는 카드로만 짠 덱(선발 1 · 불펜 2 · 타자 4) — 파일 이름(p = 투수, b = 타자)에서 고른다.
    M8b 가 '대전 준비 화면이 고화질본을 그린다' 를 7칸 전부로 볼 수 있게. 모자라면 None(→ M8b 실패, 표본 부족)."""
    ps = sorted(s for s in stems if s.startswith("p"))
    bs = sorted(s for s in stems if s.startswith("b"))
    if len(ps) < 3 or len(bs) < 4:
        return None
    return {"pitcher": ps[0], "bullpen": ps[1:3], "batters": bs[:4]}


#  덱을 고화질 7명으로 — SETUP(_game_harness) 뒤, startBattle 앞. 카드가 실제로 있고 종류가 맞는지까지 돌려준다.
HQ_DECK_JS = r"""(H)=>{
  const ids=[H.pitcher, ...H.bullpen, ...H.batters];
  const typeOf=id=>{ const c=ALL_CARDS.find(x=>x.id===id); return c?c.type:null; };
  if(typeOf(H.pitcher)!=='pitcher' || !H.bullpen.every(id=>typeOf(id)==='pitcher') || !H.batters.every(id=>typeOf(id)==='batter')) return false;
  const d=getActiveDeck(); d.pitcher=H.pitcher; d.bullpen=H.bullpen.slice(); d.batters=H.batters.slice();
  ids.forEach(id=>{ if(!G.collection.some(e=>e.cardId===id)) G.collection.push({cardId:id,count:1}); });
  saveGame(); return deckIsComplete(d); }"""

#  M8a — 부팅 직후, 화면과 무관하게: 표가 있고 값 전부가 data: 이며 디코드되는가(지문 · 크기는 파이썬이 원본과 견준다)
HQ_TABLE_JS = r"""async (X)=>{
  if(typeof PORTRAITS_HQ==='undefined') return {defined:false};
  const each={};
  for(const k of Object.keys(PORTRAITS_HQ)){
    const u=String(PORTRAITS_HQ[k]||''); const e=X[k]; const i=new Image(); i.src=u; let w=0, h=0;
    try{ await i.decode(); w=i.naturalWidth; h=i.naturalHeight; }catch(err){}
    each[k]={data:u.startsWith('data:image/webp'), same:!!e && u.length===e.len && u.endsWith(e.tail), w, h};
  }
  return {defined:true, keys:Object.keys(PORTRAITS_HQ).sort(), each}; }"""

#  M7c · M8b — 게임이 띄운 대전 준비 화면에서('게임 시작' 을 누르기 전). 배경은 계산된 background-image, <img> 는 src 를
#  새 Image 로 다시 디코드하고(<img> 는 제 naturalWidth 도), 요소가 화면에 놓였는지(상자 > 0)까지 본다.
#  v229: 홈 선수는 #fo-c1 > .fo3-p[data-role] > img.fo3-por (src/15-faceoff.js faceoffTeamHTML). 거울(.fo3-flip)은 CSS 변환이라 src · naturalWidth 는 원본 그대로다.
FACEOFF_JS = r"""async (X)=>{
  const url=s=>{ const m=/url\(["']?(.*?)["']?\)/.exec(s||''); return m?m[1]:''; };
  const settle=im=>im.complete ? Promise.resolve() : new Promise(r=>{ im.addEventListener('load',r,{once:true}); im.addEventListener('error',r,{once:true}); setTimeout(r,8000); });
  const dec=async u=>{ if(!u) return [0,0]; const i=new Image(); i.src=u; try{ await i.decode(); }catch(e){ return [0,0]; } return [i.naturalWidth,i.naturalHeight]; };
  const vis=el=>{ const r=el.getBoundingClientRect(); return r.width>0 && r.height>0; };
  const same=(u,e)=>!!e && u.length===e.len && u.endsWith(e.tail);
  const screen0=currentScreen();
  const fo={};
  for(const [name,kind,sel] of X.places){
    const el=document.querySelector(sel);
    if(!el){ fo[name]={found:false}; continue; }
    let u='', elW=-1;
    if(kind==='img'){ await settle(el); u=el.getAttribute('src')||''; elW=el.naturalWidth; }
    else u=url(getComputedStyle(el).backgroundImage);
    const wh=await dec(u);
    fo[name]={found:true, shown:vis(el), data:u.startsWith('data:image/webp'), same:same(u,X.exp[name]), w:wh[0], h:wh[1], elW};
  }
  const home=[];
  for(const p of document.querySelectorAll('#fo-c1 .fo3-p')){
    const im=p.querySelector('img.fo3-por'); let u='', nw=0;
    if(im){ await settle(im); u=im.getAttribute('src')||''; nw=im.naturalWidth; }
    const hit=Object.keys(X.hq).find(k=>same(u,X.hq[k]))||null;
    home.push({role:p.dataset.role||'', img:!!im, hit, nw, shown:vis(p)});
  }
  return {screen:screen0, fo, home}; }"""

#  M7e(v235) — PLAY BALL 버튼 그림(.fo3-pb img — FaceoffFX.prepare 가 만든다)과 빛줄기 두 장(FO_STREAM — 캔버스가 그린다)을 다시 디코드해 원본 지문 · 크기와 견준다
PB_JS = r"""async (E)=>{
  const im = document.querySelector('#s-faceoff .fo3-pb img'), out = {};
  const src = { 'pb/p2': im ? (im.getAttribute('src') || '') : '', 'fx/stream-blue': (typeof FO_STREAM !== 'undefined') ? FO_STREAM.blue : '', 'fx/stream-red': (typeof FO_STREAM !== 'undefined') ? FO_STREAM.red : '' };
  for(const k of Object.keys(src)){ const u = String(src[k] || ''), e = E[k], i = new Image(); i.src = u; let w = 0, h = 0;
    if(u){ try{ await i.decode(); w = i.naturalWidth; h = i.naturalHeight; }catch(err){} }
    out[k] = { data: u.startsWith('data:image/webp'), same: !!e && u.length === e.len && u.endsWith(e.tail), w, h }; }
  return { btn: !!im, out }; }"""

#  v229: 버튼 글자 '경기 시작' → '게임 시작'. 누르는 JS 와 받는 글자는 _game_harness 의 것을 그대로 쓴다(둘 다 받는다 — 한 곳만 고치면 된다).
CLICK_START_JS = CLICK_FACEOFF_START_JS


def enter_game_via_faceoff(pg, before_start, at_faceoff, timeout_ms=30000):
    """_game_harness.enter_game 과 **같은 길**(SETUP → startBattle → 대전권 · 광고 → 대전 준비 → '게임 시작')로 경기에 들어간다.
    다른 점 둘: SETUP 뒤 startBattle 앞에 before_start(pg)(덱을 고화질 7명으로), 대전 준비 화면이 처음 뜬 순간
    ('게임 시작' 을 누르기 **전**) at_faceoff(pg) 를 한 번.
    ⚠ enter_game 을 그대로 못 쓰는 이유: 그 함수는 대전 준비 화면을 보자마자(≤ 400ms) '게임 시작' 을 누르고, 부르는 쪽에 끼어들 자리가 없다.
      showFaceoff() 를 로비에서 따로 부르는 길은 SETUP 을 두 번 돌리거나(컬렉션 중복) 대전권 · 광고 경로를 건너뛴다 —
      M5a 가 지금껏 보던 '실제 진입 경로' 를 바꾸지 않으려고 같은 고리를 여기 옮겨 적었다(enter_game 이 바뀌면 같이 고친다)."""
    pg.evaluate(SETUP)
    before_start(pg)
    pg.evaluate("()=>startBattle()")
    t = 0
    seen = False
    while t < timeout_ms:
        scr = pg.evaluate("()=>currentScreen()")
        if scr == 'faceoff' and pg.evaluate("()=>!!(G.battle && G.battle.playerDeck)"):
            if not seen:
                seen = True
                at_faceoff(pg)
            pg.evaluate(CLICK_START_JS, list(FACEOFF_START_WORDS))
        if scr == 'game':
            return True
        pg.wait_for_timeout(400); t += 400
    return False


def neg_prepare():
    """음성 대조: 납품본을 **일부러 부순 사본**을 ROOT 에 만들고 그 이름을 돌려준다.

    사본은 ROOT 에 둬야 한다 — 이 검증기의 정적 서버가 ROOT 를 서비스하므로
    브라우저가 열 수 있는 자리는 거기뿐이다. 끝나면 지운다(finally)."""
    src = (ROOT / "callup-nine-merged.html").read_text(encoding="utf-8", errors="replace")
    name = f"callup-nine-merged.NEGCTRL{NEG.m}.html"
    if NEG.is_("1"):
        NEG.expects("M2a", "M2b")
        if "</body>" not in src:
            NEG.stale.append("</body> 를 찾지 못해 외부 참조를 주입할 자리가 없다")
        out = src.replace("</body>", NEG_EXTERNAL + "</body>", 1)
    elif NEG.m in NEG_GIF_MODES:
        rel, lab = NEG_GIF_MODES[NEG.m]
        NEG.expects(lab)
        uri = _data_uri(rel) if (ROOT / rel).is_file() else None
        if uri is None:
            NEG.stale.append(f"{rel} 파일이 없다 — 대조가 겨누는 에셋이 사라졌다")
            out = src
        elif uri not in src:
            NEG.stale.append(f"{rel} 의 data URI 가 납품본에 없다 — 인라인 형식이 바뀌었거나 에셋이 빠졌다")
            out = src
        else:
            NEG.note(f"{rel} 의 data URI {src.count(uri)}곳을 1×1 GIF 로 바꾼다")
            out = src.replace(uri, NEG_GIF)
    elif NEG.is_("8") or NEG.is_("9"):
        needle, repl, lab = ((NEG_HQ_PREF, "portraitSrc(c.id)", "M8b") if NEG.is_("8")
                             else (NEG_FO_HOOK, NEG_FO_HOOK + NEG_FO_LEAK, "M2c"))
        NEG.expects(lab)
        if NEG.is_("9"):
            NEG.expects("M2b")                    # 세션 전체가 그 구간을 품는다 — 같이 울어야 정상
        if src.count(needle) != 1:
            NEG.stale.append(f"주입 자리 '{needle[:48]}' 가 납품본에 {src.count(needle)}곳 — 정확히 1곳이어야 한다"
                             "(src/15-faceoff.js 가 바뀌었다)")
            out = src
        else:
            NEG.note(f"'{needle[:48]}…' 를 바꾼다")
            out = src.replace(needle, repl, 1)
    else:
        NEG.expects("M1", "M5a")
        body = (ROOT / NEG_DROP_SRC).read_text(encoding="utf-8")
        body = body.replace("</script>", "<\\/script>")      # merge.py 와 같은 이스케이프
        if body not in src:
            NEG.stale.append(f"{NEG_DROP_SRC} 의 본문이 납품본에 원문 그대로 없다 "
                             "— 다른 파일을 골라야 한다(에셋 치환을 받은 파일은 원문과 다르다)")
            out = src
        else:
            NEG.note(f"{NEG_DROP_SRC} 본문 {len(body)} 바이트를 납품본 사본에서 제거한다")
            out = src.replace(body, "\n/*NEGCTRL: merge.py 가 이 파일을 빠뜨렸다 */\n", 1)
    (ROOT / name).write_text(out, encoding="utf-8")
    return name


def main():
    global MERGED
    if NEG.on:
        MERGED = neg_prepare()
        print(f"[{NEG.env}={NEG.m}] 검사 대상을 부순 사본으로 바꾼다: {MERGED}")
    merged = ROOT / MERGED
    if not merged.is_file():
        print(f"  FAIL  {MERGED} 이 없다 — merge.py 를 먼저 돌린다")
        sys.exit(1)

    # ── 정적: 납품본과 개발본의 버전이 같은가 ────────────────────────────
    dev = (ROOT / "game.html").read_text(encoding="utf-8", errors="replace")
    mg = merged.read_text(encoding="utf-8", errors="replace")
    dv = re.search(r"콜업나인 v(\d+)", dev)
    mv = re.search(r"콜업나인 v(\d+)", mg)
    db = re.search(r">v(\d+)</div>", dev)
    mb = re.search(r">v(\d+)</div>", mg)
    chk(bool(dv and mv and db and mb)
        and dv.group(1) == mv.group(1) == db.group(1) == mb.group(1),
        "M4 납품본 버전이 개발본과 같다",
        f"dev {dv.group(1) if dv else '?'}/{db.group(1) if db else '?'} vs "
        f"merged {mv.group(1) if mv else '?'}/{mb.group(1) if mb else '?'}")

    # 남아 있는 외부 참조 — 인라인되지 않은 것이 있으면 여기서 이미 드러난다
    leftover = re.findall(r'<script[^>]+src="([^"]+)"', mg) + \
               re.findall(r'<link[^>]+href="(styles/[^"]+)"', mg)
    chk(not leftover, "M2a 납품본에 외부 스크립트/스타일 참조가 없다", str(leftover[:4]))

    # ── v228 → v232 기대값 — 원본 파일에서(크기 · 지문). 파일 목록이 곧 표본이다(v232: assets/faceoff3 — 폴더가 없거나 비면 M7c 는 표본 0 으로 FAIL) ──
    fo_files = sorted(p.stem for p in (ROOT / "assets/faceoff3").glob("*.webp"))
    hq_files = sorted(p.stem for p in (ROOT / "assets/portraits-hq").glob("*.webp"))
    fo_exp = {s: _expect(f"assets/faceoff3/{s}.webp") for s in fo_files}
    font_rel = "assets/BlackHanSans-Regular.ttf"                     # v232 M7d — 글꼴 지문(길이 + 끝 48자 — detail 에는 찍지 않는다)
    font_uri = _data_uri(font_rel) if (ROOT / font_rel).is_file() else None
    font_exp = {"len": len(font_uri), "tail": font_uri[-48:]} if font_uri else None
    hq_exp = {s: _expect(f"assets/portraits-hq/{s}.webp") for s in hq_files}
    hq_deck = _hq_deck(hq_files)
    hq_deck_ids = ([hq_deck["pitcher"]] + hq_deck["bullpen"] + hq_deck["batters"]) if hq_deck else []
    # 대전 준비 구간의 관측 — i0: startBattle 직전 요청 수 · i1: 측정 끝(+300ms) 요청 수 · m: FACEOFF_JS 결과
    fo_obs: dict = {"deck_ok": None, "i0": None, "i1": None, "m": None, "font": None, "pb": None}
    # v235 M7e — 새 그림 폴더 둘(assets/pb · assets/fx)의 파일 목록이 곧 표본(자리 표 PB_PLACES 와 같아야 한다)
    PB_PLACES = ["fx/stream-blue", "fx/stream-red", "pb/p2"]
    pb_files = sorted(f"{d}/{q.stem}" for d in ("pb", "fx") for q in (ROOT / "assets" / d).glob("*.webp"))
    pb_exp = {k: _expect(f"assets/{k}.webp") for k in pb_files}

    srv = serve(str(ROOT), PORT)
    jserr: list[str] = []
    reqs: list[str] = []
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
            ctx = br.new_context(viewport={"width": 360, "height": 800},
                                 device_scale_factor=2)
            pg = ctx.new_page()
            pg.on("pageerror", lambda e: jserr.append(str(e)))
            pg.on("request", lambda r: reqs.append(r.url))
            pg.goto(f"http://127.0.0.1:{PORT}/{MERGED}", wait_until="load", timeout=120000)
            pg.wait_for_timeout(3000)
            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")

            # ── M7 (v222) 카드 키트·메뉴 에셋이 납품본 안에서 실제로 디코드되는가 ──
            #    카드 72장(구단 8 × 등급 9)을 화면 밖 임시 상자에 cardHTML 로 그려 계산된 배경 URL 을 Image 로 다시 읽는다.
            try:
                m7 = pg.evaluate("""async ()=>{
                  const load=u=>new Promise(r=>{ if(!u){ r([0,0]); return; } const i=new Image(); i.onload=()=>r([i.naturalWidth,i.naturalHeight]); i.onerror=()=>r([0,0]); i.src=u; });
                  const url=s=>{ const m=/url\\(["']?(.*?)["']?\\)/.exec(s||''); return m?m[1]:''; };
                  const teams=[...new Set(ALL_CARDS.filter(c=>c.team&&c.type!=='userchar').map(c=>c.team))];
                  const tiers=Object.keys(TIER_ASSET);
                  const host=document.createElement('div'); host.style.cssText='position:fixed;left:-4000px;top:0;width:200px'; document.body.appendChild(host);
                  const base={}; ALL_CARDS.forEach(c=>{ if(c.team && c.type!=='userchar' && !base[c.team]) base[c.team]=c; });
                  host.innerHTML=teams.map(t=>tiers.map(tr=>cardHTML(Object.assign({},base[t],{tier:tr}))).join('')).join('');
                  const cards=[...host.querySelectorAll('.card')]; const seen={bg:new Map(), fr:new Map(), lg:new Map()}; let notData=0;
                  for(const c of cards){
                    const b=url(getComputedStyle(c.querySelector('.cd-bg')).backgroundImage), f=url(getComputedStyle(c.querySelector('.cd-frame')).backgroundImage), l=url(getComputedStyle(c.querySelector('.cd-club')).backgroundImage);
                    for(const u of [b,f,l]) if(!u.startsWith('data:')) notData++;
                    if(!seen.bg.has(b)) seen.bg.set(b, await load(b)); if(!seen.fr.has(f)) seen.fr.set(f, await load(f)); if(!seen.lg.has(l)) seen.lg.set(l, await load(l));
                  }
                  host.remove();
                  const sz=m=>[...m.values()].map(v=>v.join('x'));
                  const heroes=await Promise.all([...document.querySelectorAll('.mh .mh-img')].map(i=>load(i.getAttribute('src'))));
                  const fld=document.querySelector('#s-deck .df-pitch'); const fu=fld?url(getComputedStyle(fld).backgroundImage):'';
                  /* v223 유저캐: 투수 우위·타자 우위로 한 장씩 그려 포트레이트와 전용 배경을 디코드한다 */
                  const ucs=[]; const keep=Object.assign({}, G.player.userChar); const h2=document.createElement('div'); h2.style.cssText='position:fixed;left:-4000px;top:0;width:200px'; document.body.appendChild(h2);
                  for(const st of [{def:40,atk:20,spd:20},{def:20,atk:30,spd:30}]){ Object.assign(G.player.userChar, st); h2.innerHTML=cardHTML(G.player.userChar);
                    const im=h2.querySelector('.em img'); const bgu=url(getComputedStyle(h2.querySelector('.cd-bg')).backgroundImage);
                    ucs.push({role:im?im.dataset.ucrole:null, por:(await load(im?im.getAttribute('src'):'')).join('x'), bg:(await load(bgu)).join('x'), data:!!(im&&im.getAttribute('src').startsWith('data:'))&&bgu.startsWith('data:')}); }
                  h2.remove(); Object.assign(G.player.userChar, keep);
                  return {cards:cards.length, teams:teams.length, tiers:tiers.length, notData, bg:sz(seen.bg), fr:sz(seen.fr), lg:sz(seen.lg),
                          heroes:heroes.map(v=>v.join('x')), field:(await load(fu)).join('x'), fieldData:fu.startsWith('data:'), ucs};}""")
            except Exception as e:                            # noqa: BLE001
                m7 = None
                jserr.append("M7 측정 중 페이지가 깨졌다: " + str(e).splitlines()[0][:160])
            if m7:
                chk(m7["cards"] == 72 and m7["notData"] == 0 and len(m7["bg"]) == 72 and all(v == "400x500" for v in m7["bg"])
                    and len(m7["fr"]) == 9 and all(v == "800x1000" for v in m7["fr"]) and len(m7["lg"]) == 8 and all(not v.startswith("0x") and v != "1x1" for v in m7["lg"]),
                    "M7a 카드 키트 72조합이 납품본에서 디코드된다(배경 400×500 ×72 · 프레임 800×1000 ×9 · 아이콘 ×8, 전부 data:)",
                    f"cards {m7['cards']} notData {m7['notData']} bg {len(m7['bg'])}종 {sorted(set(m7['bg']))[:3]} fr {len(m7['fr'])}종 {sorted(set(m7['fr']))[:3]} lg {m7['lg']}")
                uc_ok = len(m7["ucs"]) == 2 and [u["role"] for u in m7["ucs"]] == ["pitcher", "batter"] and all(u["por"] == "1122x1402" and u["bg"] == "1122x1402" and u["data"] for u in m7["ucs"])
                chk(sorted(m7["heroes"]) == ["1672x941", "2000x667", "2000x667", "2000x667", "2000x667"] and m7["field"] == "1122x1402" and m7["fieldData"] and uc_ok,
                    "M7b 메뉴 상단 배경 5장·덱 구장(1122×1402)·유저캐 배경·포트레이트가 납품본에서 디코드된다",
                    f"heroes {m7['heroes']} field {m7['field']} data={m7['fieldData']} uc {m7['ucs']}")
            else:
                # v229: 이 예비 이름이 본 이름의 앞부분과 같았다(부분 문자열 금지 규칙) — 다른 이름으로
                chk(False, "M7a 카드 키트 72조합 디코드(측정 실패)", "측정 실패")
                chk(False, "M7b 메뉴 상단 배경·덱 구장·유저캐가 납품본에서 디코드된다", "측정 실패")

            # ── M8a (v228) 고화질 포트레이트 표 — 부팅 직후, 화면과 무관하게(진입이 깨져도 이 결과는 따로 남는다) ──
            lab8a = (f"M8a v228 고화질 포트레이트(PORTRAITS_HQ) {len(hq_files)}장이 납품본에서 디코드된다"
                     "(폭 1000 이상 · 원본과 같은 크기 · 전부 data:)")
            try:
                m8 = pg.evaluate(HQ_TABLE_JS, hq_exp)
            except Exception as e:                            # noqa: BLE001
                m8 = None
                # ⚠ 이 문구는 M1 의 detail 로 간다 — 검사 토큰('M8a')을 넣으면 대조 7 이 M1 줄로 '발화' 할 수 있다
                jserr.append("고화질 포트레이트 표 측정 중 페이지가 깨졌다: " + str(e).splitlines()[0][:160])
            if m8 and m8.get("defined"):
                bad8 = [f"{k} {v['w']}x{v['h']} data={v['data']} same={v['same']}" for k, v in sorted(m8["each"].items())
                        if not (v["data"] and v["same"] and k in hq_exp and v["w"] == hq_exp[k]["w"]
                                and v["h"] == hq_exp[k]["h"] and v["w"] >= 1000)]
                keys_ok = m8["keys"] == hq_files
                chk(bool(hq_files) and keys_ok and not bad8, lab8a,
                    f"파일 {len(hq_files)}장 · 표 {len(m8['keys'])}개"
                    + ("" if keys_ok else f" · 표에만 {sorted(set(m8['keys']) - set(hq_files))} · 파일에만 {sorted(set(hq_files) - set(m8['keys']))}")
                    + (f" · 불량 {bad8[:4]}" if bad8 else ""))
            else:
                chk(False, lab8a, "측정 실패" if m8 is None else "PORTRAITS_HQ 가 납품본에 없다(typeof === 'undefined')")

            # ⚠ v215 [음성 대조에서 드러남]: 납품본이 **심하게** 깨지면(merge.py 가 src 파일을
            #   빠뜨려 G 가 없으면) enter_game 의 evaluate 가 파이썬 예외로 터져 검증기가
            #   통째로 죽었다 — 종료코드는 1 이라 게이트는 잡지만, 보고에는 M5a 도 M1 도
            #   찍히지 않고 playwright 트레이스백만 남는다. 납품본이 깨진 것을 **검사 결과로**
            #   적어야 다음 사람이 원인을 찾는다.
            # v228: 같은 진입 경로를 걷되 대전 준비 화면에서 한 번 멈춰 잰다(enter_game_via_faceoff 주석).
            def _before_start(p):
                fo_obs["deck_ok"] = bool(hq_deck) and bool(p.evaluate(HQ_DECK_JS, hq_deck))
                fo_obs["i0"] = len(reqs)

            def _at_faceoff(p):
                try:
                    m_ = p.evaluate(FACEOFF_JS, {"places": [x[:3] for x in FO_PLACES if x[3] == "phone"], "exp": fo_exp, "hq": hq_exp})
                    fo_obs["font"] = p.evaluate(FONT_JS, font_exp)
                    fo_obs["pb"] = p.evaluate(PB_JS, pb_exp)
                    # v232 — 가로 화면용 구장은 PC 뷰에서만 그 층에 놓인다: 잠깐 1280×800 으로 바꿔 재고 되돌린다('게임 시작' 은 되돌린 뒤에 누른다)
                    pc_places = [x[:3] for x in FO_PLACES if x[3] == "pc"]
                    if pc_places:
                        vp0 = p.viewport_size or {"width": 360, "height": 800}
                        p.set_viewport_size(PC_VIEW); p.wait_for_timeout(600)
                        try:
                            m_pc = p.evaluate(FACEOFF_JS, {"places": pc_places, "exp": fo_exp, "hq": hq_exp})
                            m_["fo"].update(m_pc["fo"])
                            if m_pc["screen"] != "faceoff": m_["screen"] = m_pc["screen"]
                        finally:
                            p.set_viewport_size(vp0); p.wait_for_timeout(600)
                    fo_obs["m"] = m_
                except Exception as e:                        # noqa: BLE001
                    jserr.append("대전 준비 측정 중 페이지가 깨졌다: " + str(e).splitlines()[0][:160])
                p.wait_for_timeout(300)                       # 측정 중에 나간 요청의 이벤트가 파이썬에 닿을 틈
                fo_obs["i1"] = len(reqs)

            try:
                entered = enter_game_via_faceoff(pg, _before_start, _at_faceoff)
            except Exception as e:                            # noqa: BLE001
                entered = False
                jserr.append("경기 진입 중 페이지가 깨졌다: " + str(e).splitlines()[0][:160])
            chk(entered, "M5a 납품본으로 경기에 진입한다")

            # ── M7c · M8b (v228 → v229) 대전 준비 화면 — 게임이 띄운 그 화면에서 잰 값 ──
            lab7c = (f"M7c v232 대전 준비 그림 {len(fo_files)}장이 납품본에서 디코드된다"
                     "(assets/faceoff3 · 제 요소에 놓임 · 원본과 같은 크기 · 전부 data: — 가로 구장은 1280×800 에서)")
            lab7d = ("M7d v232 대전 준비 글꼴(CallupDisplay — BlackHanSans-Regular.ttf)이 납품본에서 실린다"
                     "(@font-face src = 원본과 같은 data:font/ttf · document.fonts 'loaded' · 캔버스 폭이 대체 글꼴과 다르다)")
            lab8b = ("M8b v229 대전 준비 화면이 고화질 포트레이트를 그린다"
                     f"(고화질본 {len(hq_deck_ids)}명 덱의 홈 칸 .fo3-por 전부 = PORTRAITS_HQ 원본 · 디코드 폭 = 원본)")
            fm = fo_obs["m"]
            if fm:
                place_names = sorted(x[0] for x in FO_PLACES)
                bad7 = []
                for n, k, _s, _v in FO_PLACES:
                    v, e = fm["fo"].get(n) or {}, fo_exp.get(n)
                    good = (bool(e) and bool(v.get("found")) and bool(v.get("shown")) and bool(v.get("data")) and bool(v.get("same"))
                            and v.get("w") == e["w"] and v.get("h") == e["h"] and (k != "img" or v.get("elW") == e["w"]))
                    if not good:
                        bad7.append(f"{n}: " + ("원본 파일 없음" if not e else "요소 없음" if not v.get("found") else
                                    f"{v.get('w')}x{v.get('h')}(원본 {e['w']}x{e['h']}) img폭 {v.get('elW')} "
                                    f"보임={v.get('shown')} data={v.get('data')} same={v.get('same')}"))
                names_ok = place_names == fo_files
                chk(fm["screen"] == "faceoff" and bool(fo_files) and names_ok and not bad7, lab7c,
                    f"화면 {fm['screen']}"
                    + ("" if names_ok else f" · 자리 표 {place_names} ≠ 파일 {fo_files}")
                    + (f" · 불량 {bad7[:4]}" if bad7 else ""))
                home = fm["home"]
                hits = sorted(h["hit"] or "-" for h in home)
                good8 = (bool(fo_obs["deck_ok"]) and len(hq_deck_ids) > 0 and len(home) == len(hq_deck_ids)
                         and hits == sorted(hq_deck_ids)
                         and all(h["img"] and h["shown"] and h["hit"] and h["nw"] == hq_exp[h["hit"]]["w"] for h in home))
                chk(good8, lab8b,
                    f"덱 {hq_deck_ids} 편성={fo_obs['deck_ok']} · 홈 칸 {[(h['role'], h['hit'], h['nw'], h['shown']) for h in home]}")
            else:
                chk(False, lab7c, "대전 준비 화면에 닿지 못했거나 측정이 깨졌다(표본 0)")
                chk(False, lab8b, f"대전 준비 화면에 닿지 못했거나 측정이 깨졌다(표본 0) · 편성={fo_obs['deck_ok']}")
            # ── M7e (v235) PLAY BALL · 빛줄기 그림 ──
            lab7e = ("M7e v235 PLAY BALL · 빛줄기 그림 3장이 납품본에서 디코드된다"
                     "(assets/pb · assets/fx — 버튼 그림 src · FO_STREAM = 원본과 같은 data URI · 디코드 크기 = 원본)")
            pbo = fo_obs["pb"]
            if pbo:
                bad7e = [f"{k}: {v.get('w')}x{v.get('h')}(원본 {pb_exp.get(k, {}).get('w')}x{pb_exp.get(k, {}).get('h')}) data={v.get('data')} same={v.get('same')}"
                         for k, v in sorted(pbo["out"].items()) if not (k in pb_exp and v.get("data") and v.get("same") and v.get("w") == pb_exp[k]["w"] and v.get("h") == pb_exp[k]["h"])]
                chk(pbo["btn"] and pb_files == PB_PLACES and not bad7e, lab7e,
                    f"버튼 {pbo['btn']} · 파일 {pb_files}" + ("" if pb_files == PB_PLACES else f" ≠ 자리 표 {PB_PLACES}") + (f" · 불량 {bad7e[:3]}" if bad7e else ""))
            else:
                chk(False, lab7e, "대전 준비 화면에 닿지 못했거나 측정이 깨졌다(표본 0)")
            ff = fo_obs["font"]
            if ff:
                good7d = (bool(font_exp) and ff["n"] >= 1 and ff["data"] and ff["same"] and "loaded" in (ff["faces"] or [])
                          and abs((ff["w1"] or 0) - (ff["w2"] or 0)) > .5)
                chk(good7d, lab7d, f"@font-face {ff['n']}개 · data:font/ttf {ff['data']} · 원본과 같음 {ff['same']} · 글꼴 상태 {ff['faces']}"
                                   f" · 캔버스 폭 {ff['w1']:.1f}/{ff['w2']:.1f} · 닉네임 글꼴 '{ff['fam']}'")
            else:
                chk(False, lab7d, "대전 준비 화면에 닿지 못했거나 측정이 깨졌다(표본 0)")

            if entered:
                pg.evaluate("()=>{G.autoTactic=true;}")
                before = pg.evaluate("""()=>({
                    pitches: (typeof SC!=='undefined' && SC.fielders.pitcher) ? 1 : 0,
                    score: ((document.getElementById('hud-r1')||{}).textContent||'')+'-'+
                           ((document.getElementById('hud-r2')||{}).textContent||''),
                })""")
                # 프레임이 실제로 도는지 세어 본다
                pg.evaluate("""()=>{ window.__fr=0; const t=()=>{ window.__fr++;
                    requestAnimationFrame(t); }; requestAnimationFrame(t); }""")
                pg.wait_for_timeout(int(SECONDS * 1000))
                after = pg.evaluate("""()=>({
                    frames: window.__fr||0,
                    cels: (typeof CHARACTER_PACK!=='undefined') ? Object.keys(CHARACTER_PACK.frames).length : -1,
                    clips: (typeof PACK_TIMELINE!=='undefined') ? Object.keys(PACK_TIMELINE).length : -1,
                    tex: (typeof CHARACTER_PACK!=='undefined') ? Object.keys(CHARACTER_PACK.textures).length : -1,
                    marks: (typeof document!=='undefined' &&
                            document.querySelectorAll('#commentary .cl').length) || 0,
                    inning: (document.getElementById('hud-inn')||{}).textContent || '',
                })""")
                chk(after["frames"] > SECONDS * 20,
                    "M5b 프레임이 실제로 돈다",
                    f"{after['frames']} frames in {SECONDS:.0f}s")
                chk(after["marks"] >= 2, "M5c 중계가 쌓인다(경기가 진행됐다)",
                    f"{after['marks']} 줄")
                print(f"        셀 {after['cels']} · 클립 {after['clips']} · 텍스처 {after['tex']} · "
                      f"중계 {after['marks']}줄 · 프레임 {after['frames']}")
                chk(after["cels"] == 277, "M3a 셀 277장", str(after["cels"]))
                chk(after["tex"] == 12, "M3b 런타임 텍스처 12장", str(after["tex"]))

                # 캔버스가 실제로 칠해졌는가 — 전부 같은 색이면 빈 화면이다
                painted = pg.evaluate("""()=>{
                  const c=document.getElementById('field-canvas'); if(!c) return -1;
                  const g=c.getContext('2d'); if(!g) return -2;
                  const w=Math.min(64, c.width), h=Math.min(64, c.height);
                  const d=g.getImageData(0,0,w,h).data; const seen=new Set();
                  for(let i=0;i<d.length;i+=4) seen.add(d[i]+','+d[i+1]+','+d[i+2]);
                  return seen.size; }""")
                chk(painted > 8, "M6 필드 캔버스가 실제로 그려진다",
                    f"서로 다른 색 {painted}종")
            br.close()
    finally:
        srv.shutdown()

    chk(not jserr, "M1 자바스크립트 예외 없음", "; ".join(sorted(set(jserr))[:3]))

    # ── M2 자급자족 — 문서 자체 말고 요청이 없어야 한다 ──────────────────
    doc = f"http://127.0.0.1:{PORT}/{MERGED}"
    # v238 [신규맵]: 맵 그림(원본 278 MB)은 문서에 넣지 않는다 — 같은 폴더의 maps/<버전>/<구장>/ 을 상대 주소로 읽는다(의도된 외부 요청).
    #   그 밖의 요청은 여전히 0 이어야 한다. 맵 요청은 장착 구장 한 폴더 · 첫 경기 몫 수준(≤ 60 파일)이어야 한다 — 일곱 구장을 다 받으면 운다.
    MAPS_PREFIX = f"http://127.0.0.1:{PORT}/maps/"
    is_map = lambda u: u.startswith(MAPS_PREFIX) and u.split("?")[0].endswith(".webp")
    extra = [u for u in reqs if u != doc and not u.startswith("data:") and not is_map(u)]
    chk(not extra, "M2b 네트워크 요청이 문서와 맵 폴더(maps/)뿐이다(나머지는 전부 인라인됐다)",
        f"{len(extra)}건 — {extra[:4]}")
    map_reqs = sorted(set(u for u in reqs if is_map(u)))
    map_dirs = sorted(set("/".join(u[len(MAPS_PREFIX):].split("/")[:2]) for u in map_reqs))
    chk(len(map_dirs) <= 1 and len(map_reqs) <= 60, "M2d (v238) 맵 요청은 장착 구장 한 폴더뿐이다",
        f"폴더 {map_dirs} · {len(map_reqs)}건")
    # ── M2c (v228) 그중 대전 진입 구간 — 대전 준비 화면은 실행 중에 그림을 꽂는다(포트레이트 innerHTML · 구장 썸네일 style).
    #    그 경로가 data: 가 아닌 주소를 내면 이 구간에 요청이 찍힌다. 구간이 없으면(화면에 못 닿음) 통과가 아니라 실패 — 표본 0.
    lab2c = "M2c v228 대전 진입(대전권 → 광고 → 대전 준비 측정 끝) 동안 네트워크 요청이 없다(data: 뿐)"
    if fo_obs["m"] is not None and fo_obs["i0"] is not None and fo_obs["i1"] is not None:
        extra_fo = [u for u in reqs[fo_obs["i0"]:fo_obs["i1"]] if u != doc and not u.startswith("data:") and not is_map(u)]
        chk(not extra_fo, lab2c, f"{len(extra_fo)}건 — {extra_fo[:4]}")
    else:
        chk(False, lab2c, "대전 준비 화면을 재지 못했다 — 관측 구간이 없다(표본 0)")

    print("\n" + "=" * 58)
    if NEG.on:
        sys.exit(NEG.verdict(fails))
    if fails:
        print(f"merged_smoke: {len(fails)} FAIL")
        for f in fails:
            print("   - " + f)
        sys.exit(1)
    print("merged_smoke: ALL PASS — 납품본이 그대로 굴러간다")


if __name__ == "__main__":
    try:
        main()
    finally:
        # 부순 사본은 반드시 치운다 — ROOT 에 남으면 다음 판의 검사 대상처럼 보인다.
        if NEG.on:
            for _p in ROOT.glob("callup-nine-merged.NEGCTRL*.html"):
                try:
                    _p.unlink()
                    print(f"[{NEG.env}] 부순 사본 삭제: {_p.name}")
                except OSError as _e:
                    print(f"[{NEG.env}] 사본 삭제 실패: {_p.name} — {_e}")
