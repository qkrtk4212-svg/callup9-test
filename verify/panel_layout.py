# -*- coding: utf-8 -*-
"""panel_layout.py — 하단 전술창 / 문자중계 레이아웃 불변식 (v213)

[왜 생겼나] 2026-09-28 사용자 보고 "하단패널 레이아웃 오류".
  실측(m360×800): 문자중계(.cw)가 top 666 / bot 757 로 통째로 전술창(top 650) **뒤에**
  깔려 한 줄도 보이지 않았다. .tactic-box 의 배경이 rgba(10,18,40,.97) 이라
  3% 가 통과해 '투구 이력' 칸 위에 깨진 글씨로만 흔적이 남았다.
  원인은 v202 가 필드 예약을 고정 44 로 못 박은 것 — 컬럼 합이 화면을 106px 넘었다.

[무엇을 재나] 화면에 무엇이 보이는가로 판정한다(검증 원칙).
  R1 겹침     — 전술창이 떠 있을 때 .cw 의 밑단이 전술창 윗단을 넘지 않는다
  R2 가시성   — .cw 높이가 24px 이상이고, 자리가 있으면 3줄(cwMin) 이상이다
  R3 컬럼 합  — field-w + cw-wrap 이 #s-game 높이를 넘지 않는다
  R4 불투명   — .tactic-box 배경의 알파가 1 이다(뒤가 비치면 안 된다)
  R5 밀려남   — .cw 상자가 래퍼의 content-box 안에 있다(예약 영역으로 내려가지 않았다)
  R6 복귀     — 자동진행(전술창 없음)에서 빈 띠가 남지 않는다(래퍼를 중계가 채운다)

[v227 감사] 세 구멍을 막았다.
  ① 표본 0 이 통과였다 — 수동 모드에서 전술창이 끝내 안 뜨면 NOTE·SKIP 만 남기고 R1·R2·R5 를 건너뛴 채
     'ALL PASS' 로 끝났고, MEASURE 가 null 이면 R3·R4·R6 이 소리 없이 빠졌다. 이제 셋 다 FAIL 이다
     (hbp_probe 가 표본 0 을 FAIL 로 치는 것과 같다). 단 R2b 'n/a'(3줄 들어갈 자리 자체가 없음)는 정당한
     판정 보류라 그대로 둔다.
  ② 음성 대조가 없었다(verify/_retired/README.md '아직 대조가 없는 것'). PANEL_NEGCTRL=1 은 2026-09-28
     보고 당시의 배경 rgba(10,18,40,.97) 를 #tactic-box 에 되돌려 넣는다 → R4 가 반드시 FAIL 이어야 한다
     (종료코드 42 발화 / 43 침묵, verify/_negctrl.py).
  ③ 페이지 오류를 듣지 않았다 — 뷰마다 pageerror 를 모아 'JS 오류 0' 으로 판정한다.

사용:  python verify/panel_layout.py
       PANEL_NEGCTRL=1 python verify/panel_layout.py   (음성 대조 — 게이트 밖)
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _game_harness import serve, enter_game, wait_panel
from _negctrl import Control
from playwright.sync_api import sync_playwright

NEG = Control("PANEL", {"1": "#tactic-box 배경을 rgba(10,18,40,.97) 로 되돌림(2026-09-28 보고 원상) — R4 가 울어야 한다"})
# 23-v213.css 의 `.tactic-box{ background:#0a1228; }` 보다 확실히 이기도록 id 두 개 + !important.
NEG_CSS = "#tactic-panel #tactic-box{ background:rgba(10,18,40,.97) !important; }"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 9383
import shutil
CHROME = (os.environ.get("CHROME_BIN") or shutil.which("chromium")
          or shutil.which("google-chrome")
          or r"C:/Program Files/Google/Chrome/Application/chrome.exe"
          or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")

VIEWPORTS = [(360, 800, "m360"), (390, 844, "m390"), (412, 915, "m412"),
             (360, 640, "m360s"), (768, 1024, "t768")]

MEASURE = r"""()=>{
  const id=s=>document.getElementById(s), q=s=>document.querySelector(s);
  const sg=id('s-game'), fw=q('#s-game .field-w'), wrap=id('cw-wrap');
  const cw=q('#s-game .cw'), hd=id('cw-handle'), p=id('tactic-panel'), box=id('tactic-box');
  if(!sg||!wrap||!cw) return null;
  const R=e=>{const r=e.getBoundingClientRect();return {t:r.top,b:r.bottom,h:r.height};};
  const shown = !!(p && !p.classList.contains('hidden') && p.getBoundingClientRect().height>10);
  const ws=getComputedStyle(wrap);
  const bordT=parseFloat(ws.borderTopWidth)||0, bordB=parseFloat(ws.borderBottomWidth)||0;
  const pad=parseFloat(ws.paddingBottom)||0;
  const wr=wrap.getBoundingClientRect();
  const cs=getComputedStyle(cw);
  const gap=parseFloat(cs.rowGap||cs.gap)||0;
  const cwPad=(parseFloat(cs.paddingTop)||0)+(parseFloat(cs.paddingBottom)||0);
  // 중계 한 줄 높이(제품과 같은 방식)
  let lineH=0; const kids=cw.children;
  for(let i=kids.length-1;i>=0&&i>=kids.length-4;i--){
    const h=kids[i].getBoundingClientRect().height; if(h>8&&h<60){lineH=h;break;}}
  if(!lineH) lineH=Math.round((parseFloat(cs.fontSize)||14)*1.6);
  const cwMin=Math.round(lineH*3+gap*2+cwPad);
  const bb=box?getComputedStyle(box).backgroundColor:'';
  const m=bb.match(/rgba?\(([^)]+)\)/);
  const alpha=m?(m[1].split(',').length>3?parseFloat(m[1].split(',')[3]):1):1;
  return {
    gh:sg.getBoundingClientRect().height, shown,
    field:fw?R(fw):null, wrap:R(wrap), cw:R(cw), hd:hd?R(hd):null,
    panel:p?R(p):null,
    contentBottom: wr.bottom - bordB - pad,   // 래퍼 content-box 밑단
    pad, bordT, bordB, cwMin, boxBg:bb, boxAlpha:alpha,
    handleHidden: hd ? getComputedStyle(hd).display==='none' : true
  };
}"""

fails, notes = [], []


def chk(cond, label, detail=""):
    if cond:
        print(f"  PASS  {label}")
    else:
        print(f"  FAIL  {label}  {detail}")
        fails.append(f"{label} {detail}")


def main():
    srv = serve(ROOT, PORT)
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=CHROME, args=["--no-sandbox"])
            for w, h, name in VIEWPORTS:
                ctx = br.new_context(viewport={"width": w, "height": h},
                                     device_scale_factor=2)
                pg = ctx.new_page()
                # v227 [감사] ③ 페이지 오류 수집(예전엔 리스너가 없었다). 뷰마다 새 목록 — 기본 인자로 묶는다.
                errs = []
                pg.on("pageerror", lambda e, _errs=errs: _errs.append(str(e)[:160]))
                pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load")
                if NEG.is_("1"):
                    NEG.expects("R4 전술창 배경이 완전 불투명")
                    pg.add_style_tag(content=NEG_CSS)
                pg.wait_for_timeout(2200)
                pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
                if not enter_game(pg):
                    fails.append(f"{name}: 경기 진입 실패")
                    ctx.close()
                    continue

                # ── 수동(전술창 있음) ─────────────────────────────────────
                pg.evaluate("()=>{try{G.autoTactic=false;}catch(e){}}")
                got = wait_panel(pg)
                pg.wait_for_timeout(700)
                d = pg.evaluate(MEASURE)
                print(f"\n[{name} {w}x{h}] 전술창 {'있음' if got else '없음'}")
                if not got or not d or not d["shown"]:
                    # v227 [감사] ① 예전엔 NOTE·SKIP 만 남기고 ALL PASS 로 끝났다(R1·R2·R5 표본 0).
                    #   수동 모드에서 전술창은 반드시 뜬다(게이트 로그 5뷰 전부 '전술창 있음') — 안 뜨면 결함이다.
                    chk(False, "R0 수동 모드 전술창 표시(R1·R2·R5 표본)",
                        f"[{name}] wait_panel={got} measure={'있음' if d else 'null'}"
                        f" shown={bool(d and d.get('shown'))} — 표본 0 은 통과가 아니다")
                else:
                    print(f"        field {d['field']['h']:.0f} / wrap {d['wrap']['h']:.0f}"
                          f" / cw {d['cw']['h']:.0f} / panel {d['panel']['h']:.0f}"
                          f" / cwMin {d['cwMin']}")
                    chk(d["cw"]["b"] <= d["panel"]["t"] + 1.0,
                        "R1 중계가 전술창 뒤로 들어가지 않는다",
                        f"cw.bot={d['cw']['b']:.1f} panel.top={d['panel']['t']:.1f}")
                    chk(d["cw"]["h"] >= 24,
                        "R2a 중계 높이 ≥ 24px", f"h={d['cw']['h']:.1f}")
                    room = d["gh"] - (d["hd"]["h"] if d["hd"] and not d["handleHidden"] else 0) \
                           - d["bordT"] - d["bordB"] - d["panel"]["h"]
                    if room >= d["cwMin"] + 24:
                        chk(d["cw"]["h"] >= d["cwMin"] - 1,
                            "R2b 자리가 있으면 3줄 이상", f"h={d['cw']['h']:.1f} cwMin={d['cwMin']}")
                    else:
                        print(f"  n/a   R2b 3줄이 들어갈 자리가 없다(room={room:.0f})")
                    chk(d["cw"]["b"] <= d["contentBottom"] + 1.0,
                        "R5 중계 상자가 래퍼 content-box 안에 있다",
                        f"cw.bot={d['cw']['b']:.1f} content.bot={d['contentBottom']:.1f}")

                if d:
                    total = (d["field"]["h"] if d["field"] else 0) + d["wrap"]["h"]
                    chk(total <= d["gh"] + 2.0,
                        "R3 컬럼 합이 화면을 넘지 않는다",
                        f"field+wrap={total:.1f} gh={d['gh']:.1f}")
                    chk(abs(d["boxAlpha"] - 1.0) < 1e-6,
                        "R4 전술창 배경이 완전 불투명",
                        f"bg={d['boxBg']}")
                else:
                    # v227 [감사] ① MEASURE null 이면 R3·R4 가 소리 없이 빠졌다.
                    chk(False, "R3·R4 측정 불가(MEASURE null)",
                        f"[{name}] #s-game / #cw-wrap / #s-game .cw 중 없는 것이 있다")

                # ── 자동진행(전술창 없음) ────────────────────────────────
                pg.evaluate("()=>{try{G.autoTactic=true;}catch(e){}}")
                pg.evaluate("""()=>{const p=document.getElementById('tactic-panel');
                    if(p) p.classList.add('hidden');
                    try{ layoutGameColumn(); }catch(e){}}""")
                pg.wait_for_timeout(1400)
                a = pg.evaluate(MEASURE)
                if a:
                    band = a["wrap"]["h"] - (a["hd"]["h"] if a["hd"] and not a["handleHidden"] else 0) \
                           - a["bordT"] - a["bordB"] - a["cw"]["h"] - a["pad"]
                    print(f"        [자동] wrap {a['wrap']['h']:.0f} / cw {a['cw']['h']:.0f}"
                          f" / pad {a['pad']:.0f} → 빈 띠 {band:.0f}")
                    chk(band <= 8.0, "R6 자동진행에서 빈 띠가 남지 않는다",
                        f"band={band:.1f}px")
                else:
                    # v227 [감사] ① MEASURE null 이면 R6 이 소리 없이 빠졌다.
                    chk(False, "R6 측정 불가(MEASURE null)",
                        f"[{name}] #s-game / #cw-wrap / #s-game .cw 중 없는 것이 있다")
                # v227 [감사] ③
                chk(not errs, "JS 오류 0", f"[{name}] {len(errs)}건 {errs[:2]}")
                ctx.close()
            br.close()
    finally:
        srv.shutdown()

    print("\n" + "=" * 62)
    for n in notes:
        print("  NOTE  " + n)
    if NEG.on:
        for f in fails:
            print("   - " + f)
        raise SystemExit(NEG.verdict(fails))
    if fails:
        print(f"panel_layout: {len(fails)} FAIL")
        for f in fails:
            print("   - " + f)
        sys.exit(1)
    print("panel_layout: ALL PASS")


if __name__ == "__main__":
    main()
