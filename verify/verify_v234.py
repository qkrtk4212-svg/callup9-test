#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v234.py — v234 [사용자 지시 25차] 깃발 장면 전환 · 광고 카드 · 광고 화면 계약(src/16-flags.js · styles/46-v234.css · 03-ui.js startMatching · 15-faceoff.js · 05-playback.js).

  25차(2026-10-21, 첨부 callup-nine-flag-motion-11.zip): "첨부파일은 게임시작을 눌렀을 때 요소들이 화면을 뒤덮거나 전환하는 효과를 내며 장면전환을 하고 광고가 나온 뒤
   해당 요소들이 해제되거나 퇴장하며 선수단 대치 화면이 나오도록 하는 계획의 구성요소. 깃발이 현재는 캡쳐처럼 PC 모바일에서 깃발의 문구가 잘려 인지가 안 됨.
   문구 혹은 엠블럼을 인지할 수 있는 수준으로 깃발 사이즈와 배율을 조정해볼 것. 단, 화면을 가득 채우고 빈 틈이 없는 건 항상 대전제임.
   진입이 완료된 상태를 캡쳐하여 진단 후 미달 시 수정 반복. 추가로 광고 화면의 경우 첨부한 이미지처럼 좀 더 유려하도록 바꿔볼 것."

검사(이 검증기의 표 — 제품의 FLAG_TEXT · FLAG_T 를 기대값으로 쓰지 않는다):
  W1 흐름 — 로비 startBattle() → #flag-wipe ≤ 1.5초(대전권 소모 응답 포함) · renderer webgl · 맞물림(state hold) ≤ 2.2초 · 그 뒤 0.5초 안에 광고 카드(.c9-adcard.on) · 버튼은 기다림(disabled · 남은 초가 정확히 3 → 2 → 1)
     · 3.6초 안에 버튼 '입장하기'(enabled) · (자동) 대전 준비 화면 ≤ 맞물림 + 5.8초 · 깃발 걷힘 끝 ≤ 그 뒤 1.9초 · 로비 → 깃발 사라짐 ≤ 9.5초
     · (누름) 버튼을 누르면 0.9초 안에 대전 준비(카드가 사라지는 0.22초 포함) · 덮인 동안 화면은 로비 · 걷히는 동안 faceoffStart() 는 경기를 시작하지 않는다 · 걷힌 뒤에는 시작한다.
     v235(26차) 갱신: 깃발이 다 덮으면 대전 준비를 덮인 채 띄운다(그림을 미리 받아 깜빡임을 없앤다 — 선수는 숨김 fofx-pre) → 맞물림 때 화면 'faceoff' · 선수 숨김.
       '대전 준비' 시점 = 깃발이 걷히기 시작(state exit). 자동 입장 2 → 3.5초(사용자가 보낸 값): (자동) 걷힘 시작 ≤ 맞물림 + 7.3초 · 로비 → 깃발 사라짐 ≤ 11.5초.
       걷힘 끝 ≤ 그 뒤 2.3초(1.9 → 2.3 — 걷힘 마지막 0.85초가 대전 준비 등장과 겹쳐 소프트웨어 렌더 1280×800 실측 1.80~1.90 · 깃발 시계 상한 .05 → .1 뒤).
  W1R 다시 누름(25차 검토) — 로비에서 같은 틱에 startBattle() 두 번(빠른 연타 · 키 반복): 대전권은 한 장만 · 새 알림 창 없음('처리 중' · '대전권 부족') · 깃발 하나.
     · 깃발이 떠 있는 동안(남은 초가 끝난 뒤 · 아직 맞물림) startBattle() 을 또 불러도(덮인 로비 단추의 Enter · Space) 대전권이 그대로 · 같은 전환이 이어진다.
  W2 빈틈 — renderer webgl(조용히 2D 로 떨어지면 FAIL — 2D 는 W9) · 맞물림 상태에서 겹 바탕을 자홍(#f0f)으로 · 카드를 숨기고 펄럭임 시각 6개(FlagWipe.inspect(1, t))마다
     화면 캡처의 자홍 픽셀 0 · 여섯 장 중 첫 장과 다른 장이 하나 이상(펄럭임이 실제로 돈다).
  W3 문구 — FlagWipe.layout() 의 배치로 이 검증기가 따로 셈: 문구 상자(블루 CALLUP u .16~.85 · v .35~.64 · 레드 NINE u .23~.77 · v .35~.64)가 화면 안 ∩ 제 반쪽에 든 몫 ≥ TEXT_MIN.
  W4 그림 자리 — 같은 배치 · 디자인으로 이 검증기가 그린 참조(PIL — 펄럭임 없이)와 화면 캡처를 1/16 로 줄여 비교한 평균 차 ≤ DRAW_TOL(배치를 보고만 하고 다른 데 그리면 운다).
  W5 광고 카드 — 화면 안(여백 ≥ 6px) · 300×250 자리(가로세로비 ±2% · 폭 ≤ 301px) · 제목 '플레이볼 전, 잠시 타임!'(CallupDisplay) · 'ADVERTISEMENT' · 버튼 양끝 야구공
     · 카드가 깃발 위(쌓임 — 깃발 캔버스를 잠시 눌림 대상으로 만들고 제목 · 자리 · 버튼 가운데의 elementFromPoint 가 카드 안).
  W6 광고 화면 — showAd('ticket') → 화면 'ad' · 카드(.ad-box.c9-adcard · 300×250 자리 · ADVERTISEMENT) · 남은 초 · 3.6초 안에 콜백.
  W7 정리 — 깃발이 걷히는 중(대전 준비 화면이 이미 떴을 때 — 자동 검사 visual_qa 처럼) startGamePlay() → 겹이 바로 사라지고 경기 화면 · FlagWipe.active 거짓.
  W8 줄인 동작 — prefers-reduced-motion: 움직임 없이 맞물림(≤ 0.5초) · 카드 · 입장 → 겹이 바로 사라지고 대전 준비.
  W9 2D 대체 — WebGL 이 없을 때(getContext('webgl') → null) renderer '2d' · 맞물림 빈틈 0 · 흐름 끝까지.
  W10 디자인 — 다섯 벌(assets/flags/design-0~4-blue|red.webp) 모두 읽혀 맞물림까지 · 이어 두 번 고르면 다르다.
  W11 자바스크립트 오류 0(pageerror + 16-flags.js 가 잡아 console.error 로 남긴 것).
  W13 텍스처 거부(교차 출처 그림 — 25차 게이트 verify_v196 ③: set_content 로 연 쪽은 출처가 달라 texImage2D 가 SecurityError 를 던졌고 겹이 화면을 덮은 채 멈췄다)
     — 그림 요소의 texImage2D 가 던지게 해 두면 renderer '2d' 로 내려가 맞물림 · 빈틈 0 · 대전 준비까지 · 오류 0.
  W12 두 별 맨 앞(25차 "블루팀 선발은 외야보다 상위 레이어로 배치" · "지명타자와 선발투수의 얼굴은 가려지면 안 된다") — 대전 준비 화면(폰 390×844 · 세로 PC 710×800 ·
     가로 PC 1280×800)에서 두 팀 모두 선발 · 지명타자 칸의 계산된 z 가 다른 모든 팀원보다 크다 · 별이 아닌 칸끼리 · 두 별끼리는 높이 순서(아래가 앞 — 같으면 역할 순)
     · 두 팀 모두 두 별이 화면에 있고 별이 아닌 칸이 하나 이상(없으면 표본 0 = FAIL).
     v235(26차 "블루팀 진영 제일 아랫쪽의 불펜투수는 지명타자보다 상위 레이어로 설정"): 블루(홈)에서 발끝(y + 1.25w)이 가장 아래인 불펜은 지명타자 바로 위 겹
       — 이 검증기가 따로 셈한 겹 순서(높이 순 → 두 별 뒤로 → 블루 그 불펜을 지명타자 바로 다음)와 계산된 z 의 순서가 정확히 같다 · 블루에 불펜이 있다(표본).
음성 대조 V234_NEGCTRL: shrink(깃발 12% 작게 — W2) · textshift(블루 깃발을 긴 축으로 깃발 폭 25% 밀기 — W3) · misdraw(보고하는 배치만 옮김 — W4) · noauto(자동 입장 60초 — W1)
  · startwhile(걷히는 중 시작 막기를 뺀 faceoffStart — W1) · nocancel(FlagWipe.cancel 무력화 — W7) · oldad(광고 화면 카드 표시를 벗김 — W6) · cardout(카드를 화면 밖으로 — W5)
  · zplain(faceoffZOrder 를 높이 정렬만으로 — W12) · repress(FlagWipe.active 를 늘 거짓으로 — 떠 있는 동안 다시 시작이 대전권을 또 쓴다 — W1)
  · gl2d(WebGL 을 없앤 채 W2 — 조용한 2D 대체를 잡는다) · cardunder(깃발 캔버스를 카드 위로 — W5 쌓임)
  · stuck2d(텍스처 거부 + 2D drawImage 도 던짐 — W13 이 울어야 한다) · nozbp(v235 — faceoffZOrder 를 v234 규칙으로: 두 별 맨 앞만 · 블루 불펜 예외 없음 — W12)
  · repress(startBattle 안에서만 FlagWipe.active 를 거짓으로 — 떠 있는 동안 다시 시작이 대전권을 또 쓴다 — W1R) · nostart(소비 응답 대기 중 막기 _battleStarting 을 풀어 둔다 — W1R).
사용: python verify/verify_v234.py [port]"""
import sys, json, os, math, time
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "verify"))
from _chrome import find_chrome
from _game_harness import serve, SETUP
from _negctrl import Control
from playwright.sync_api import sync_playwright
import numpy as np
from PIL import Image

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8986
VIEWS = [(390, 844, 2), (360, 640, 2), (430, 932, 2), (768, 1024, 1), (710, 800, 1), (990, 1000, 1), (1280, 800, 1), (1366, 660, 1), (1920, 1080, 1), (2560, 1080, 1)]
FLOW_VIEWS = [(390, 844, 2), (1280, 800, 1)]
LAUNCH = ["--no-sandbox", "--ignore-gpu-blocklist", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
TEXT = {'blue': (.16, .35, .85, .64), 'red': (.23, .35, .77, .64)}
TEXT_MIN = 0.85          # 실측(2026-10-21 · 15 화면): 0.888 ~ 1.0
DRAW_TOL = 16.0          # 1/16 축소 평균 차(0~255) — 실측(2026-10-21 · 10 화면) 최대 12.5(2560×1080)
TIMES = (0.3, 1.1, 2.4, 3.7, 5.2, 7.9)

NEG = Control("V234", {
    "shrink": "깃발 크기를 12% 줄인다(배치 풀이 결과를 감싸서) — W2 빈틈이 울어야 한다",
    "textshift": "블루 깃발을 긴 축으로 깃발 폭의 25% 민다 — W3 문구가 울어야 한다",
    "misdraw": "FlagWipe.layout() 이 보고하는 블루 자리만 옮긴다(그림은 그대로) — W4 그림 자리가 울어야 한다",
    "noauto": "광고 뒤 자동 입장을 60초로 — W1 흐름이 울어야 한다",
    "startwhile": "걷히는 중 시작 막기를 뺀 faceoffStart — W1 흐름이 울어야 한다",
    "nocancel": "FlagWipe.cancel 을 무력화 — W7 정리가 울어야 한다",
    "oldad": "광고 화면 카드 표시(c9-adcard · 300×250 자리)를 벗긴다 — W6 광고 화면이 울어야 한다",
    "cardout": "광고 카드를 화면 밖으로 민다 — W5 광고 카드가 울어야 한다",
    "zplain": "faceoffZOrder 를 높이 정렬만으로 바꾼다(두 별 맨 앞 없음) — W12 두 별 맨 앞이 울어야 한다",
    "repress": "startBattle 안에서만 FlagWipe.active 를 거짓으로(떠 있는 동안 다시 시작 막기 없음 · faceoffStart 막기는 그대로) — W1R 다시 누름이 울어야 한다",
    "nostart": "startBattle 뒤마다 _battleStarting 을 풀어 둔다(소비 응답 대기 중 다시 누름 막기 없음) — W1R 다시 누름이 울어야 한다",
    "gl2d": "WebGL 을 없앤다(조용히 2D 로) — W2 빈틈(renderer webgl)이 울어야 한다",
    "cardunder": "깃발 캔버스를 광고 카드 위로 올린다 — W5 광고 카드(쌓임)가 울어야 한다",
    "stuck2d": "텍스처 거부에 더해 2D drawImage 도 던지게 한다(2D 대체가 그리지 못한다) — W13 텍스처 거부가 울어야 한다",
    "nozbp": "faceoffZOrder 를 v234 규칙(두 별 맨 앞만 — 블루 가장 아래 불펜 > 지명타자 없음)으로 — W12 가 울어야 한다",
})
WANT = {"shrink": "W2", "textshift": "W3", "misdraw": "W4", "noauto": "W1", "startwhile": "W1", "nocancel": "W7", "oldad": "W6", "cardout": "W5", "zplain": "W12", "repress": "W1R", "nostart": "W1R", "gl2d": "W2", "cardunder": "W5", "stuck2d": "W13", "nozbp": "W12"}
if NEG.on and NEG.m in WANT: NEG.expects(WANT[NEG.m])

INIT_JS = {
    "shrink": "(()=>{ const f = window.flagSolveLayout; window.flagSolveLayout = function(W,H){ const L = f(W,H); if(L){ L.blue.fw *= .88; L.red.fw *= .88; } return L; }; })()",
    "textshift": "(()=>{ const f = window.flagSolveLayout; window.flagSolveLayout = function(W,H){ const L = f(W,H); if(L) L.blue.t += L.blue.fw * .25; return L; }; })()",
    "misdraw": "(()=>{ const ly = FlagWipe.layout.bind(FlagWipe); Object.defineProperty(FlagWipe, 'layout', { value: function(){ const L = ly(); if(L) L.blue.t += L.blue.fw * .2; return L; } }); })()",
    "noauto": "(()=>{ FLAG_T.adGrace = 60; })()",
    "startwhile": "(()=>{ window.faceoffStart = function(){ if(currentScreen() !== 'faceoff' || !G.battle || !G.battle.playerDeck) return; startGamePlay(); }; })()",
    "nocancel": "(()=>{ FlagWipe.cancel = function(){}; })()",
    "oldad": "(()=>{ const b = document.querySelector('#s-ad .ad-box'); if(b){ b.classList.remove('c9-adcard'); b.querySelectorAll('.c9-ad-slot,.c9-ad-label').forEach(e=>e.remove()); } })()",
    "cardout": "(()=>{ const st = document.createElement('style'); st.textContent = '#flag-wipe .c9-adcard{ margin-left:120vw !important; }'; document.head.appendChild(st); })()",
    "repress": "(()=>{ const d = Object.getOwnPropertyDescriptor(FlagWipe, 'active'), sb = window.startBattle; let k = 0; Object.defineProperty(FlagWipe, 'active', { get(){ return k ? false : d.get.call(this); }, configurable: true }); window.startBattle = function(){ k++; try{ return sb.apply(this, arguments); } finally { k--; } }; })()",
    "nostart": "(()=>{ const sb = window.startBattle; window.startBattle = function(){ const r = sb.apply(this, arguments); _battleStarting = false; return r; }; })()",
    "cardunder": "(()=>{ const st = document.createElement('style'); st.textContent = '#flag-wipe canvas{ z-index:2 !important; } #flag-wipe .fw-card-host{ z-index:1 !important; }'; document.head.appendChild(st); })()",
    "nozbp": "(()=>{ window.faceoffZOrder = function(side, rows, T){ const o = rows.slice().sort((a, b)=> (T[a.r.role][1] - T[b.r.role][1]) || (FO_ROLE_ORDER.indexOf(a.r.role) - FO_ROLE_ORDER.indexOf(b.r.role))); return o.filter(x => !FO_Z_TOP.includes(x.r.role)).concat(o.filter(x => FO_Z_TOP.includes(x.r.role))); }; })()",
    "zplain": "(()=>{ window.faceoffZOrder = function(side, rows, T){ return rows.slice().sort((a, b)=> (T[a.r.role][1] - T[b.r.role][1]) || (FO_ROLE_ORDER.indexOf(a.r.role) - FO_ROLE_ORDER.indexOf(b.r.role))); }; })()",
}
TEX_DENY = "(()=>{ const o = WebGLRenderingContext.prototype.texImage2D; WebGLRenderingContext.prototype.texImage2D = function(...a){ if(a.some(x => x instanceof HTMLImageElement)) throw new DOMException('cross-origin image (verify W13)', 'SecurityError'); return o.apply(this, a); }; })()"
DRAW_DENY = "(()=>{ CanvasRenderingContext2D.prototype.drawImage = function(){ throw new Error('drawImage denied (verify stuck2d)'); }; })()"
NO_WEBGL = "(()=>{ const o = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function(t, ...a){ if(/webgl/i.test(String(t))) return null; return o.call(this, t, ...a); }; })()"

EXITING = "()=>currentScreen()==='faceoff' && FlagWipe.state==='exit'"   # v235: '대전 준비' 시점 = 깃발이 걷히기 시작(대전 준비는 덮인 동안 이미 떠 있다)

results = []
def ck(key, name, ok, det=""):
    results.append((key, name, bool(ok), det)); print(("  ✅ " if ok else "  ❌ ") + f"{key} {name}" + ("" if ok else f" — {det}"), flush=True)

# ── 기하(이 검증기의 셈) ──
def clip(poly, a, b, c):
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]; fp = a * p[0] + b * p[1] - c; fq = a * q[0] + b * q[1] - c
        if fp <= 0: out.append(p)
        if (fp < 0 < fq) or (fq < 0 < fp): k = fp / (fp - fq); out.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
    return out
def area(P): return abs(sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))) / 2 if len(P) >= 3 else 0.0
def text_vis(L, side):
    W, H = L['W'], L['H']; a = math.radians(L['angle']); t = (math.cos(a), math.sin(a)); n = (-math.sin(a), math.cos(a)); f = L[side]; fw = f['fw']; fh = fw / 1.5
    u0, v0, u1, v1 = TEXT[side]
    P = [(W / 2 + (f['t'] + (u - .5) * fw) * t[0] + (f['n'] + (v - .5) * fh) * n[0], H / 2 + (f['t'] + (u - .5) * fw) * t[1] + (f['n'] + (v - .5) * fh) * n[1]) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
    A = area(P); Q = P
    for a_, b_, c_ in ((-1, 0, 0), (1, 0, W), (0, -1, 0), (0, 1, H)): Q = clip(Q, a_, b_, c_)
    c0 = L['s'] + n[0] * W / 2 + n[1] * H / 2
    Q = clip(Q, n[0], n[1], c0) if side == 'blue' else clip(Q, -n[0], -n[1], -c0)
    return area(Q) / A if A else 0.0
_IMG = {}
def reference(L, design, W, H):
    """배치대로 그린 참조(펄럭임 · 이음선 띠 없이) — RGB 배열"""
    can = Image.new('RGB', (W, H), (255, 0, 255)); a = math.radians(L['angle']); t = (math.cos(a), math.sin(a)); n = (-math.sin(a), math.cos(a))
    yy, xx = np.mgrid[0:H, 0:W]; nn = (xx + .5 - W / 2) * n[0] + (yy + .5 - H / 2) * n[1]
    out = np.asarray(can).copy()
    for side in ('red', 'blue'):
        key = (design, side)
        if key not in _IMG: _IMG[key] = Image.open(ROOT / f"assets/flags/design-{design}-{side}.webp").convert('RGBA')
        f = L[side]; fw, fh = f['fw'], f['fw'] / 1.5
        im = _IMG[key].resize((max(1, int(round(fw))), max(1, int(round(fh)))), Image.NEAREST).rotate(-L['angle'], expand=True, resample=Image.BICUBIC)
        cx = W / 2 + f['t'] * t[0] + f['n'] * n[0]; cy = H / 2 + f['t'] * t[1] + f['n'] * n[1]
        big = Image.new('RGBA', (W + im.width * 2, H + im.height * 2)); big.alpha_composite(im, (int(round(cx - im.width / 2)) + im.width, int(round(cy - im.height / 2)) + im.height))
        layer = np.asarray(big.crop((im.width, im.height, im.width + W, im.height + H)))
        m = (layer[..., 3] > 128) & ((nn <= L['s']) if side == 'blue' else (nn >= L['s']))
        out[m] = layer[..., :3][m]
    return out
def shrink16(a):
    h, w = a.shape[0] // 16 * 16, a.shape[1] // 16 * 16
    return a[:h, :w].reshape(h // 16, 16, w // 16, 16, 3).mean(axis=(1, 3))

def open_page(br, vw, vh, dsf, reduced=False, init=None):
    ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf, reduced_motion="reduce" if reduced else "no-preference")
    for js in (init or []): ctx.add_init_script(js)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append("console.error@16-flags: " + m.text) if (m.type == "error" and "16-flags" in str((m.location or {}).get("url", ""))) else None)
    pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(1500)
    pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){} G._openingStarted=true; goScreen('lobby');}"); pg.wait_for_timeout(200)
    pg.evaluate(SETUP); pg.evaluate("()=>goScreen('lobby')"); pg.wait_for_timeout(300)
    if NEG.on and NEG.m in INIT_JS: pg.evaluate("()=>" + INIT_JS[NEG.m])
    return ctx, pg, errs

def wait_state(pg, want, timeout):
    t0 = time.time()
    while time.time() - t0 < timeout:
        s = pg.evaluate("()=>typeof FlagWipe!=='undefined' ? FlagWipe.state : 'none'")
        if s == want: return time.time() - t0
        pg.wait_for_timeout(50)
    return None

def to_hold(pg, design=None):
    if design is not None:
        pg.evaluate("()=>FlagWipe.warm(true)")   # v235: 로비 미리 받기가 끝난 뒤(고른 디자인이 아직이면 받아 둔 다른 디자인으로 바꾼다 — 강제한 디자인이 그대로 나오게)
        pg.evaluate(f"()=>{{ const r = Math.random; let k = 0; Math.random = ()=> (k++ === 0 ? {design} / 5 + .01 : r()); }}")
    pg.evaluate("()=>startBattle()")
    return wait_state(pg, 'hold', 6)

def w13(br):
    ctx, pg, errs = open_page(br, 390, 844, 2, init=[TEX_DENY] + ([DRAW_DENY] if NEG.is_('stuck2d') else []))
    th = to_hold(pg); rend = pg.evaluate("()=>document.getElementById('flag-wipe') ? document.getElementById('flag-wipe').dataset.renderer : null")
    pg.add_style_tag(content="#flag-wipe{ background:#ff00ff !important; } #flag-wipe .fw-card-host{ display:none !important; }")
    pg.wait_for_timeout(100); a = np.asarray(Image.open(__import__('io').BytesIO(pg.screenshot())).convert('RGB')).astype(int)
    gap = int(((a[..., 0] > 235) & (a[..., 1] < 25) & (a[..., 2] > 235)).sum()) if th is not None else None
    try: pg.wait_for_function("()=>!document.getElementById('flag-wipe') && currentScreen()==='faceoff'", timeout=14000); scr = 'faceoff'
    except Exception: scr = pg.evaluate("()=>currentScreen() + (document.getElementById('flag-wipe') ? ' (깃발 남음 ' + FlagWipe.state + ')' : '')")
    ck("W13", "텍스처 거부(교차 출처 그림) — renderer 2d · 맞물림 · 빈틈 0 · 대전 준비 · 오류 0", th is not None and rend == '2d' and gap == 0 and scr == 'faceoff' and not errs,
       json.dumps(dict(th=th, rend=rend, gap=gap, scr=scr, errs=errs[:2]), ensure_ascii=False))
    ctx.close()

def main():
    srv = serve(str(ROOT), PORT)
    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=find_chrome(), args=LAUNCH)
        allerrs = []
        # ── W1 흐름 · W7 정리 ──
        for (vw, vh, dsf) in FLOW_VIEWS:
            for mode in ('auto', 'click'):
                if NEG.on and NEG.m not in ('noauto', 'startwhile', 'repress', 'nostart'): break
                T = f"[{vw}×{vh} {mode}]"
                ctx, pg, errs = open_page(br, vw, vh, dsf)
                t0 = time.time(); st0 = pg.evaluate("()=>{ const t = G.player.tickets, n = document.querySelectorAll('.gdlg-wrap').length; startBattle(); startBattle(); return { t, n }; }")   # 같은 틱에 두 번 — 대전권 한 장
                t_el = None
                while time.time() - t0 < 3:
                    if pg.evaluate("()=>!!document.getElementById('flag-wipe')"): t_el = time.time() - t0; break
                    pg.wait_for_timeout(40)
                t_hold = wait_state(pg, 'hold', 6)
                try: pg.wait_for_function("()=>!!document.querySelector('#flag-wipe .c9-adcard.on')", timeout=500)   # 맞물림 → 카드 .on 은 같은 틱이 아닐 수 있다(결과 상태를 기다린다)
                except Exception: pass
                info = pg.evaluate("()=>{ const w = document.getElementById('flag-wipe'), c = document.querySelector('#flag-wipe .c9-adcard'), b = c && c.querySelector('.c9-ad-btn'); return { scr: currentScreen(), pre: document.getElementById('s-faceoff').classList.contains('fofx-pre'), rend: w ? w.dataset.renderer : null, card: !!c, on: !!(c && c.classList.contains('on')), dis: !!(b && b.disabled), txt: b ? b.textContent.trim() : '' }; }")
                dbl = pg.evaluate("()=>({ tickets: G.player.tickets, dlg: [...document.querySelectorAll('.gdlg-wrap')].map(w => w.textContent.replace(/\\s+/g, ' ').trim().slice(0, 40)), n: document.querySelectorAll('#flag-wipe').length })")
                ok_dbl = dbl['tickets'] == st0['t'] - 1 and len(dbl['dlg']) == st0['n'] and dbl['n'] == 1
                counts = []; t_ready = None; tr0 = time.time()
                while time.time() - tr0 < 4.2:
                    b = pg.evaluate("()=>{ const b = document.querySelector('#flag-wipe .c9-ad-btn'); return b ? [b.disabled, b.textContent.trim()] : null; }")
                    if b and b[0]: counts.append(b[1][-1:])
                    if b and not b[0]: t_ready = time.time() - tr0; break
                    pg.wait_for_timeout(100)
                ready_txt = pg.evaluate("()=>{ const b = document.querySelector('#flag-wipe .c9-ad-btn'); return b ? b.textContent.trim() : ''; }")
                # 깃발이 떠 있는 동안 다시 시작(덮인 로비 단추의 Enter · Space) — 대전권이 그대로 · 같은 전환(남은 초 표본이 끝난 뒤 · 자동 입장 2초 전)
                tk0 = pg.evaluate("()=>G.player.tickets"); el0 = pg.evaluate("()=>{ const w = document.getElementById('flag-wipe'); if(w) w.dataset.probe = '1'; return !!w; }")
                pg.evaluate("()=>{ startBattle(); startBattle(); }"); pg.wait_for_timeout(120)
                re_ = pg.evaluate("()=>{ const w = document.getElementById('flag-wipe'); return { tickets: G.player.tickets, same: !!(w && w.dataset.probe === '1'), n: document.querySelectorAll('#flag-wipe').length, st: FlagWipe.state }; }")
                ok_re = el0 and re_['tickets'] == tk0 and re_['same'] and re_['n'] == 1 and re_['st'] == 'hold'
                if mode == 'click' and t_ready is not None:
                    tc = time.time(); pg.click("#flag-wipe .c9-ad-btn"); t_fo = None
                    while time.time() - tc < 2:
                        if pg.evaluate(EXITING): t_fo = time.time() - tc; break
                        pg.wait_for_timeout(40)
                    ok_click = t_fo is not None and t_fo <= .9
                else:
                    t_fo = None; tc = time.time()
                    while time.time() - tc < 9:
                        if pg.evaluate(EXITING): t_fo = time.time() - tc; break
                        pg.wait_for_timeout(50)
                    ok_click = True
                # 걷히는 중 시작 막기
                blocked = None
                if pg.evaluate("()=>!!document.getElementById('flag-wipe')"):
                    pg.evaluate("()=>faceoffStart()"); pg.wait_for_timeout(250)
                    blocked = pg.evaluate("()=>currentScreen()") == 'faceoff'
                t_gone = None; tg = time.time()
                while time.time() - tg < 3:
                    if not pg.evaluate("()=>!!document.getElementById('flag-wipe')"): t_gone = time.time() - tg; break
                    pg.wait_for_timeout(40)
                total = time.time() - t0
                started = None
                if t_gone is not None:
                    pg.wait_for_timeout(500); pg.evaluate("()=>faceoffStart()"); pg.wait_for_timeout(500); started = pg.evaluate("()=>currentScreen()") == 'game'
                cnt = [c for c in counts if c.isdigit()]
                seq = [c for i, c in enumerate(cnt) if i == 0 or c != cnt[i - 1]]      # 이어진 같은 숫자를 하나로 — 정확히 3 → 2 → 1
                ok = (t_el is not None and t_el <= 1.5 and t_hold is not None and t_hold <= 2.2 and info['rend'] == 'webgl' and info['card'] and info['on'] and info['dis'] and info['scr'] == 'faceoff' and info['pre']
                      and seq == ['3', '2', '1'] and t_ready is not None and t_ready <= 3.6 and '입장하기' in ready_txt and t_fo is not None and (t_fo <= 7.3 - (t_ready or 0) + .3 if mode == 'auto' else ok_click)
                      and blocked is True and t_gone is not None and t_gone <= 2.3 and (mode == 'click' or total <= 11.5) and started is True)
                ck("W1R", f"다시 누름 {T} — 같은 틱 두 번 = 대전권 한 장 · 새 알림 없음 · 깃발 하나 / 떠 있는 동안 다시 = 대전권 그대로 · 같은 전환", ok_dbl and ok_re,
                   json.dumps(dict(start=st0, dbl=dbl, re=dict(re_, tickets0=tk0, el0=el0)), ensure_ascii=False))
                ck("W1", f"흐름 {T}", ok, json.dumps(dict(t_el=t_el, t_hold=t_hold, info=info, seq=seq, t_ready=t_ready, ready=ready_txt, t_fo=t_fo, blocked=blocked, t_gone=t_gone, total=round(total, 2), started=started), ensure_ascii=False))
                allerrs += errs; ctx.close()
        if not NEG.on or NEG.m == 'nocancel':
            ctx, pg, errs = open_page(br, 390, 844, 2)
            th = to_hold(pg)
            pg.wait_for_function("()=>{ const b = document.querySelector('#flag-wipe .c9-ad-btn'); return b && !b.disabled; }", timeout=6000)
            pg.click("#flag-wipe .c9-ad-btn"); pg.wait_for_function(EXITING, timeout=3000)   # v235: 대전 준비는 덮인 동안 이미 떠 있다 — 깃발이 걷히기 시작할 때
            ex = pg.evaluate("()=>({ el: !!document.getElementById('flag-wipe'), st: FlagWipe.state })")
            pg.evaluate("()=>startGamePlay()"); pg.wait_for_timeout(150)
            r = pg.evaluate("()=>({ el: !!document.getElementById('flag-wipe'), act: FlagWipe.active, scr: currentScreen() })")
            ck("W7", "정리 — 깃발이 걷히는 중 startGamePlay() 면 겹이 바로 사라지고 경기 화면", th is not None and ex['el'] and ex['st'] == 'exit' and not r['el'] and not r['act'] and r['scr'] == 'game',
               json.dumps(dict(th=th, during=ex, **r), ensure_ascii=False))
            allerrs += errs; ctx.close()
        # ── W2 빈틈 · W3 문구 · W4 그림 자리 · W5 카드 ──
        draw_diffs = []
        for (vw, vh, dsf) in VIEWS:
            if NEG.on and NEG.m not in ('shrink', 'textshift', 'misdraw', 'cardout', 'gl2d', 'cardunder'): break
            T = f"[{vw}×{vh}]"
            ctx, pg, errs = open_page(br, vw, vh, dsf, init=[NO_WEBGL] if NEG.is_('gl2d') else None)
            th = to_hold(pg); pg.wait_for_timeout(450)
            meta = pg.evaluate("()=>({ L: FlagWipe.layout(), r: document.getElementById('flag-wipe').dataset.renderer, d: +document.getElementById('flag-wipe').dataset.design })")
            card = pg.evaluate("""()=>{ const c = document.querySelector('#flag-wipe .c9-adcard'); if(!c) return null; const r = c.getBoundingClientRect(), s = c.querySelector('.c9-ad-slot').getBoundingClientRect();
              const tt = c.querySelector('.c9-ad-title'); const cv = document.querySelector('#flag-wipe .fw-seam');
              return { r:[r.left, r.top, r.right, r.bottom], slot:[s.width, s.height], title: tt.textContent.replace(/\\s+/g,' ').trim(), ff: getComputedStyle(tt).fontFamily, lab: (c.querySelector('.c9-ad-label')||{}).textContent,
                       balls: c.querySelectorAll('.c9-ad-btn .c9-ad-bi').length }; }""")
            if card:   # 쌓임 증인 — 깃발 캔버스는 pointer-events:none 이라 그대로는 눌림 판정에서 빠진다: 잠시 대상으로 만들고 카드 세 곳의 맨 위 요소를 본다
                card['above'] = pg.evaluate("""()=>{ const st = document.createElement('style'); st.textContent = '#flag-wipe canvas{ pointer-events:auto !important; }'; document.head.appendChild(st);
                  const c = document.querySelector('#flag-wipe .c9-adcard'); const hits = [];
                  for(const sel of ['.c9-ad-title', '.c9-ad-slot', '.c9-ad-btn']){ const e = c.querySelector(sel); if(!e){ hits.push(sel + ':없음'); continue; } const r = e.getBoundingClientRect();
                    const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); hits.push(t && c.contains(t) ? 'ok' : sel + ':' + (t ? (t.className || t.tagName) : 'null')); }
                  st.remove(); return hits.every(h => h === 'ok') ? true : hits; }""")
            okc = bool(card) and card['r'][0] >= 6 and card['r'][1] >= 6 and card['r'][2] <= vw - 6 and card['r'][3] <= vh - 6 and card['slot'][0] <= 301 \
                  and abs(card['slot'][0] / max(1, card['slot'][1]) - 1.2) <= .024 and '플레이볼 전' in card['title'] and '잠시 타임' in card['title'] \
                  and card['ff'].split(',')[0].strip().strip('"\'') in ('CallupDisplay',) and (card['lab'] or '').strip() == 'ADVERTISEMENT' and card['balls'] == 2 and card.get('above') is True
            ck("W5", f"광고 카드 {T}", okc, json.dumps(card, ensure_ascii=False))
            pg.add_style_tag(content="#flag-wipe{ background:#ff00ff !important; } #flag-wipe .fw-card-host{ display:none !important; }")
            gaps = []; shots = []
            for k, tt in enumerate(TIMES):
                pg.evaluate(f"()=>FlagWipe.inspect(1, {tt})"); pg.wait_for_timeout(50)
                buf = pg.screenshot(); a = np.asarray(Image.open(__import__('io').BytesIO(buf)).convert('RGB')).astype(int)
                gaps.append(int(((a[..., 0] > 235) & (a[..., 1] < 25) & (a[..., 2] > 235)).sum())); shots.append(a)
            moved = sum(1 for k in range(1, len(shots)) if np.abs(shots[k] - shots[0]).max() > 0)    # 펄럭임이 실제로 돈다(여섯 장이 다 같으면 안 된다)
            ck("W2", f"빈틈 {T} — renderer webgl · 맞물림 펄럭임 6 시각 자홍 픽셀 0 · 펄럭임이 돈다", th is not None and meta['r'] == 'webgl' and len(gaps) == 6 and max(gaps) == 0 and moved >= 1,
               f"자홍 {gaps} · 맞물림 {th} · renderer {meta['r']} · 첫 장과 다른 장 {moved}")
            L = meta['L']
            if L:
                vb, vr = text_vis(L, 'blue'), text_vis(L, 'red')
                ck("W3", f"문구 {T} — 보이는 몫 ≥ {TEXT_MIN}", min(vb, vr) >= TEXT_MIN, f"블루 {vb:.3f} · 레드 {vr:.3f} · 모드 {L['mode']} · 각 {L['angle']}")
                ref = reference(L, meta['d'], vw, vh)
                cap = np.asarray(Image.fromarray(shots[0].astype(np.uint8)).resize((vw, vh), Image.BILINEAR)).astype(float)
                d = float(np.abs(shrink16(cap) - shrink16(ref.astype(float))).mean()); draw_diffs.append((d, T))
                ck("W4", f"그림 자리 {T} — renderer webgl · 참조와 1/16 평균 차 ≤ {DRAW_TOL}", meta['r'] == 'webgl' and d <= DRAW_TOL, f"평균 차 {d:.1f} · renderer {meta['r']} · design {meta['d']}")
            else:
                ck("W3", f"문구 {T}", False, "layout 없음"); ck("W4", f"그림 자리 {T}", False, "layout 없음")
            allerrs += errs; ctx.close()
        # ── W6 광고 화면 ──
        for (vw, vh, dsf) in FLOW_VIEWS:
            if NEG.on and NEG.m != 'oldad': break
            ctx, pg, errs = open_page(br, vw, vh, dsf)
            pg.evaluate("()=>{ window.__adDone = 0; showAd('ticket', ()=>{ window.__adDone = performance.now(); }); window.__adT0 = performance.now(); }")
            pg.wait_for_timeout(350)
            r = pg.evaluate("""()=>{ const b = document.querySelector('#s-ad .ad-box'); const s = b && b.querySelector('.c9-ad-slot'); const sr = s ? s.getBoundingClientRect() : null;
              return { scr: currentScreen(), card: !!(b && b.classList.contains('c9-adcard')), slot: sr ? [sr.width, sr.height] : null, lab: !!(b && b.querySelector('.c9-ad-label')), t: (document.getElementById('ad-timer')||{}).textContent }; }""")
            pg.wait_for_timeout(3400)
            done = pg.evaluate("()=>window.__adDone ? (window.__adDone - window.__adT0) / 1000 : null")
            ok = r['scr'] == 'ad' and r['card'] and r['slot'] and abs(r['slot'][0] / max(1, r['slot'][1]) - 1.2) <= .024 and r['lab'] and str(r['t']).strip() in ('3', '2') and done is not None and done <= 3.6
            ck("W6", f"광고 화면 [{vw}×{vh}]", ok, json.dumps(dict(done=done, **r), ensure_ascii=False))
            allerrs += errs; ctx.close()
        # ── W12 두 별 맨 앞 ──
        for (vw, vh, dsf) in [(390, 844, 2), (710, 800, 1), (1280, 800, 1)]:
            if NEG.on and NEG.m not in ('zplain', 'nozbp'): break
            ctx, pg, errs = open_page(br, vw, vh, dsf)
            pg.evaluate("()=>{ showFaceoff(); }"); pg.wait_for_timeout(700)
            r = pg.evaluate("""()=>{ const mode = getComputedStyle(document.getElementById('fo3-stage')).getPropertyValue('--fo-mode').trim(); const out = { mode, bad: [], z: {} };
              for(const [host, side] of [['fo-c1', 'home'], ['fo-c2', 'away']]){ const T = FO_SLOTS[mode] && FO_SLOTS[mode][side]; const z = {};
                [...document.querySelectorAll('#' + host + ' .fo3-p')].forEach(p => { z[p.dataset.role] = +getComputedStyle(p).zIndex || 0; }); out.z[side] = z;
                const R = ['선발','지명타자','포수','내야수','외야수','불펜1','불펜2'].filter(r => r in z), star = r => r === '선발' || r === '지명타자';
                const plain = R.slice().sort((a, b) => (T[a][1] - T[b][1]) || (R.indexOf(a) - R.indexOf(b)));
                let want = plain.filter(r => !star(r)).concat(plain.filter(star));
                if(side === 'home'){ const bps = want.filter(r => /^불펜/.test(r)); if(bps.length && want.includes('지명타자')){ const foot = r => T[r][1] + 1.25 * T[r][2];
                    const b = bps.reduce((m, r) => (foot(r) > foot(m) || (foot(r) === foot(m) && R.indexOf(r) > R.indexOf(m))) ? r : m); want = want.filter(r => r !== b); want.splice(want.indexOf('지명타자') + 1, 0, b); out.zbp = b; } }
                const got = R.slice().sort((a, b) => z[a] - z[b]); out.want = out.want || {}; out.want[side] = want.join('<');
                if(got.join('<') !== want.join('<') || new Set(R.map(r => z[r])).size !== R.length) out.bad.push(side + ': ' + got.join('<') + ' ≠ ' + want.join('<')); }
              return out; }""")
            ok = (not r['bad'] and all(r['z'].get(sd) for sd in ('home', 'away'))
                  and all('선발' in r['z'][sd] and '지명타자' in r['z'][sd] and any(k not in ('선발', '지명타자') for k in r['z'][sd]) for sd in ('home', 'away'))
                  and bool(r.get('zbp')))
            ck("W12", f"겹 순서 [{vw}×{vh} {r['mode']}] — 두 별 맨 앞 · 블루 가장 아래 불펜 > 지명타자(v235)", ok, json.dumps(r, ensure_ascii=False))
            allerrs += errs; ctx.close()
        if NEG.is_('stuck2d'): w13(br)
        if not NEG.on:
            # ── W8 줄인 동작 ──
            ctx, pg, errs = open_page(br, 390, 844, 2, reduced=True)
            t0 = time.time(); pg.evaluate("()=>startBattle()"); th = wait_state(pg, 'hold', 3)
            pg.wait_for_function("()=>{ const b = document.querySelector('#flag-wipe .c9-ad-btn'); return b && !b.disabled; }", timeout=6000)
            pg.click("#flag-wipe .c9-ad-btn"); pg.wait_for_timeout(300)
            r = pg.evaluate("()=>({ el: !!document.getElementById('flag-wipe'), scr: currentScreen() })")
            ck("W8", "줄인 동작 — 바로 맞물림 · 입장하면 겹이 곧 사라지고 대전 준비", th is not None and th <= .5 and not r['el'] and r['scr'] == 'faceoff', json.dumps(dict(th=th, **r), ensure_ascii=False))
            allerrs += errs; ctx.close()
            # ── W9 2D 대체 ──
            for (vw, vh, dsf) in FLOW_VIEWS:
                ctx, pg, errs = open_page(br, vw, vh, dsf, init=[NO_WEBGL])
                th = to_hold(pg); rend = pg.evaluate("()=>document.getElementById('flag-wipe') ? document.getElementById('flag-wipe').dataset.renderer : null")
                pg.add_style_tag(content="#flag-wipe{ background:#ff00ff !important; } #flag-wipe .fw-card-host{ display:none !important; }")
                pg.wait_for_timeout(100); a = np.asarray(Image.open(__import__('io').BytesIO(pg.screenshot())).convert('RGB')).astype(int)
                gap = int(((a[..., 0] > 235) & (a[..., 1] < 25) & (a[..., 2] > 235)).sum())
                pg.evaluate("()=>{ const s = document.querySelector('style:last-of-type'); }")
                pg.wait_for_function("()=>!document.getElementById('flag-wipe')", timeout=12000)
                scr = pg.evaluate("()=>currentScreen()")
                ck("W9", f"2D 대체 [{vw}×{vh}]", th is not None and rend == '2d' and gap == 0 and scr == 'faceoff', json.dumps(dict(th=th, rend=rend, gap=gap, scr=scr), ensure_ascii=False))
                allerrs += errs; ctx.close()
            # ── W13 텍스처 거부(교차 출처) ──
            w13(br)
            # ── W10 디자인 ──
            seen = []; okd = True; det = []
            ctx, pg, errs = open_page(br, 390, 844, 2)
            for dz in range(5):
                th = to_hold(pg, dz); d = pg.evaluate("()=>+document.getElementById('flag-wipe').dataset.design")
                det.append((dz, d, th)); okd = okd and th is not None and d == dz
                pg.evaluate("()=>{ FlagWipe.cancel(); goScreen('lobby'); G.player.tickets = 5; }"); pg.wait_for_timeout(200)
            picks = []
            for _ in range(4):
                pg.evaluate("()=>startBattle()"); pg.wait_for_timeout(300); picks.append(pg.evaluate("()=>document.getElementById('flag-wipe') ? +document.getElementById('flag-wipe').dataset.design : -1"))
                pg.evaluate("()=>{ FlagWipe.cancel(); goScreen('lobby'); G.player.tickets = 5; }"); pg.wait_for_timeout(150)
            files = [ROOT / f"assets/flags/design-{i}-{s}.webp" for i in range(5) for s in ('blue', 'red')]
            okd = okd and all(f.is_file() for f in files) and all(picks[i] != picks[i + 1] for i in range(len(picks) - 1)) and -1 not in picks
            ck("W10", "디자인 다섯 벌 · 이어 고르면 다르다", okd, json.dumps(dict(det=det, picks=picks), ensure_ascii=False))
            allerrs += errs; ctx.close()
            ck("W11", "자바스크립트 오류 0", not allerrs, str(allerrs[:3]))
            if draw_diffs: print("  참고 — W4 평균 차 최대:", " | ".join(f"{d:.1f} {t}" for d, t in sorted(draw_diffs, reverse=True)[:4]))
        br.close()
    srv.shutdown()
    failed = [f"{k} {n}" for k, n, ok, _ in results if not ok]
    if NEG.on: raise SystemExit(NEG.verdict(failed))
    n_ok = sum(1 for r in results if r[2])
    print(f"\n{'═══ 전부 통과' if not failed else '═══ 실패 있음'} ({n_ok}/{len(results)}) ═══")
    if not results: print("표본 0 — FAIL"); raise SystemExit(1)
    raise SystemExit(0 if not failed else 1)

if __name__ == "__main__": main()
