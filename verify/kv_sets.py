# -*- coding: utf-8 -*-
"""kv_sets.py — 로비 키비주얼 세트 전부(KV_SETS)를 다섯 뷰에서 같은 계약으로 잰다 (v219).

  [사용자 지시 2026-10-07] "메인비주얼 추가 옵션 첨부함" → 세트 6종. menu_layout 은 classic(평시)을 전 항목으로, blue(--kvset)는 세트에 따라 달라지는 검사만(v227 감사) 재고,
  여기서는 **모든 세트**를 키비주얼 계약만으로 빠르게 잰다(세트 × 뷰 = 30 부팅, ≈2분).

  계약(세트마다, 뷰마다):
    KV0  data-kvset == 요청 세트, 타자·배경 이미지가 그 세트의 것(naturalWidth > 0)
    C1   합본 프레임이 로비를 통째로 덮는다(좌·우·위 끝, 아래는 하단 네비 top 까지)
    C2   헬멧 꼭대기가 HUD 아래(−4px), 턱이 '게임 시작' 상자 위(+6px)
    C3   퀵아이콘 열과 타자가 **같은 높이에서** 겹치지 않는다 — 스프라이트를 세로 네 띠로 나눠(spBandR) 아이콘과 세로로 겹치는 띠의
         잉크 오른끝만 본다(다리가 아이콘 열 아래를 지나가는 건 허용). 아이콘이 가로 한 줄(320×568)이면 아이콘 아래쪽 띠는 보지 않는다.
    C4   세로 넘침 0 · JS 오류 0
  설정(한 뷰): 썸네일 그리드가 세트 수만큼이고 누르면 바로 바뀐다(S1).

  음성 대조: KVSETS_NEGCTRL=cover → 프레임을 3px 오른쪽으로(C1 깨짐) · =band → 타자 폭 130%(C3 깨짐). 종료코드 42 = 발화.
"""
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from _chrome import find_chrome
from _game_harness import serve, SETUP
from _negctrl import Control
from playwright.sync_api import sync_playwright
import json as _json
try:
    import numpy as _np
    from PIL import Image as _Image
except Exception:
    _np = None

def sprite_bands(path):
    """스프라이트 알파에서 띠별(잉크 높이 1/4 씩) 잉크 오른끝을 직접 잰다 — 검출기가 제품 표(spBandR)를 오라클로 삼지 않게(검토)."""
    if _np is None: return None
    a = _np.asarray(_Image.open(path).convert('RGBA').split()[-1]); ink = a > 16
    SW = a.shape[1]; rows = _np.where(ink.sum(1) >= 8)[0]
    if not len(rows): return None
    t, b = int(rows.min()), int(rows.max()); h = b - t
    out = []
    for k in range(4):
        sub = ink[t + int(h*k/4): t + int(h*(k+1)/4)]
        c = _np.where(sub.sum(0) >= 3)[0]; out.append(round((int(c.max()) if len(c) else 0)/SW, 4))
    return out

ROOT = Path(__file__).resolve().parent.parent
PORT = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8948
NEG = Control("KVSETS", {"cover": "프레임을 오른쪽 3px 로 민다 — 왼쪽 끝 3px 이 빈다. C1 이 깨져야 한다",
                         "face": "프레임을 왼쪽으로 900px 민다 — 얼굴이 화면 밖으로 나간다. C3 가 깨져야 한다",
                         "shift": "스프라이트 left(--pl-l)를 0% 로 고정한다 — 투수 세트의 레이아웃별 이동이 사라진다. K7 이 깨져야 한다",
                         "render": "변수는 두고 .lb-hero-pl 의 left 만 0% 로 덮어쓴다 — K7 의 렌더 절(offsetLeft)만 울어야 한다(검토: 렌더 절 독립 발화 증명)"})
# v221 [사용자 지시] --pl-l 기준 — 투수 와인드업 모바일 +3(5.11→8.11, PC 그대로) · 투수 투구 모바일 16.08 / PC 19.08. 모바일 = 호스트 600 미만, PC = 600 이상(710 엠팍 틀 포함).
PLL_DIRECTIVE = {"pitchA": {"m": 8.11, "p": 5.11}, "pitchB": {"m": 16.08, "p": 19.08}}
VIEWS = [("phone", 430, 932, 2), ("legacy320", 320, 568, 2), ("embed800", 710, 800, 1), ("pc", 1248, 841, 1), ("pcwide", 1874, 845, 1)]

MEAS = r"""(BANDS)=>{ const q=s=>document.querySelector(s);
  const R=e=>{ if(!e) return null; const r=e.getBoundingClientRect(); return {l:Math.round(r.left),t:Math.round(r.top),w:Math.round(r.width),h:Math.round(r.height),b:Math.round(r.bottom),r:Math.round(r.right)}; };
  const KI=LB.kvInfo(); const kv=q('#lb-kv'), fr=q('#lb-kv-frame'), pl=q('#s-lobby .lb-hero-pl'), bg=q('#lb-kv .lb-kv-bg');
  const fR=fr.getBoundingClientRect();
  const sl=fR.left+pl.offsetLeft, st=fR.top+pl.offsetTop, sw=pl.offsetWidth, sh=pl.offsetHeight;
  const nav=q('#global-nav'); const main=q('#s-lobby .lb-main');
  const bandR = (BANDS && BANDS.length===4) ? BANDS : (KI.spBandR||[KI.spInkR,KI.spInkR,KI.spInkR,KI.spInkR]);
  const bands=bandR.map((r,k)=>({
      t:Math.round(st+sh*(KI.spInkT+(KI.spInkB-KI.spInkT)*k/4)), b:Math.round(st+sh*(KI.spInkT+(KI.spInkB-KI.spInkT)*(k+1)/4)), r:Math.round(sl+sw*r)}));
  return { set:KI.key, attr:kv.getAttribute('data-kvset'), plNat:pl.naturalWidth, bgNat:bg.naturalWidth, plSrcOk:(pl.getAttribute('src')||'')===KI.pl || (pl.getAttribute('src')||'').startsWith('data:'),
           frame:R(fr), lobby:R(q('#s-lobby')), hud:R(q('#s-lobby .lb-top')), cta:R(q('#s-lobby .lb-cta')),
           navT:(nav&&getComputedStyle(nav).display!=='none')?Math.round(nav.getBoundingClientRect().top):null,
           helm:Math.round(st+sh*KI.spHelm), chin:Math.round(st+sh*KI.spChin), bands,
           faceL:Math.round(sl+sw*(KI.spFaceL||0)), faceR:Math.round(sl+sw*(KI.spFaceR||1)), hero:R(q('#s-lobby .lb-hero')),
           quick:[...document.querySelectorAll('#s-lobby .lb-qk')].map(R), quickRow:q('#s-lobby .lb-quick').classList.contains('lb-quick-row'),
           ovf: main ? (main.scrollHeight-main.clientHeight) : null, kvsets:Object.keys(KV_SETS), wideFit:(KI.wideFit===false)?false:true,
           helmTol:(KI.helmTol|0)||4, tableBands:KI.spBandR||null, plPath:KI.pl,
           plL:parseFloat(getComputedStyle(kv).getPropertyValue('--pl-l')), plBase:KI.plL, shM:KI.plShiftM||0, shP:KI.plShiftP||0, pc:!!(window.LayoutW&&LayoutW.is(600)),
           plPx:pl.offsetLeft, frW:fr.offsetWidth }; }"""   # plPx = 렌더된 스프라이트 left(px) — 변수만 보면 뒤 CSS 의 left 덮어쓰기에 눈먼다(검토). offsetLeft 는 정수라 px 로 비교

def main():
    failed = []; total = 0
    def ck(label, ok, detail=""):
        nonlocal total
        total += 1
        if ok: print("  ✅ " + label)
        else:
            failed.append(label); print("  ❌ " + label + ((" — " + detail) if detail else ""))
    srv = serve(str(ROOT), PORT)
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=find_chrome(), args=["--no-sandbox", "--disable-gpu"])   # 다른 검증기와 같은 크롬 탐색(CHROME_BIN → 폴백)
            sets = None; bands_px = {}
            for (vname, vw, vh, dsf) in VIEWS:
                ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf)
                pg = ctx.new_page(); errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(2200)
                pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
                pg.evaluate(SETUP)
                if NEG.is_("cover"):
                    NEG.expects("C1")
                    pg.evaluate("""()=>{const st=document.createElement('style'); st.textContent='#lb-kv{--kv-l:3px!important}'; document.head.appendChild(st);}""")
                if NEG.is_("face"):
                    NEG.expects("C3")
                    pg.evaluate("""()=>{const st=document.createElement('style'); st.textContent='#lb-kv{--kv-l:-900px!important}'; document.head.appendChild(st);}""")
                if NEG.is_("shift"):
                    NEG.expects("K7")
                    pg.evaluate("""()=>{const st=document.createElement('style'); st.textContent='#lb-kv{--pl-l:0%!important}'; document.head.appendChild(st);}""")
                if NEG.is_("render"):
                    NEG.expects("K7")
                    pg.evaluate("""()=>{const st=document.createElement('style'); st.textContent='#s-lobby .lb-hero-pl{left:0%!important}'; document.head.appendChild(st);}""")
                pg.evaluate("()=>goScreen('lobby')"); pg.wait_for_timeout(800)
                if sets is None:
                    sets = pg.evaluate("()=>Object.keys(KV_SETS)")
                    ck("K7t 지시값 표(PLL_DIRECTIVE)의 세트가 KV_SETS 에 있다 — 없으면 독립 오라클이 조용히 사라진다(검토)",
                       all(k in sets for k in PLL_DIRECTIVE), f"표 {sorted(PLL_DIRECTIVE)} / 세트 {sets}")
                for key in sets:
                    pg.evaluate("(k)=>setKeyVisual(k)", key); pg.wait_for_timeout(450)
                    if key not in bands_px:
                        rel = pg.evaluate("(k)=>KV_SETS[k].pl", key)
                        bands_px[key] = sprite_bands(str(ROOT / rel)) if (rel and not rel.startswith('data:')) else None
                    m = pg.evaluate(MEAS, bands_px.get(key))
                    tag = f"[{vname}/{key}]"
                    ck(f"{tag} KV0 세트 전환(data-kvset·이미지 로드)", m["attr"] == key and m["set"] == key and m["plNat"] > 0 and m["bgNat"] > 0 and m["plSrcOk"],
                       f"attr {m['attr']} set {m['set']} pl {m['plNat']} bg {m['bgNat']}")
                    if vname == VIEWS[0][0]:
                        bp = bands_px.get(key); tb = m.get("tableBands")
                        ck(f"{tag} K0 제품 표 spBandR 가 스프라이트 실측과 맞다(±0.02)",
                           bool(bp) and bool(tb) and len(tb) == 4 and all(abs(float(tb[i]) - bp[i]) <= 0.02 for i in range(4)),
                           f"표 {tb} / 픽셀 {bp}")
                    #  v221 K7: 스프라이트 left(--pl-l) = 기준 plL + 레이아웃별 이동. 투수 두 세트는 지시값 표(PLL_DIRECTIVE)로 직접 본다.
                    pc = vw >= 600
                    want = PLL_DIRECTIVE[key]["p" if pc else "m"] if key in PLL_DIRECTIVE else round(m["plBase"] + (m["shP"] if pc else m["shM"]), 2)
                    ck(f"{tag} K7 스프라이트 left(--pl-l·렌더) = {want}% ({'PC' if pc else '모바일'})", m["pc"] == pc and abs(m["plL"] - want) <= 0.011 and abs(m["plPx"] - want/100*m["frW"]) <= 1.0,
                       f"--pl-l {m['plL']} / 렌더 {m['plPx']}px(기대 {want/100*m['frW']:.1f}) / 기준 {m['plBase']} +{m['shP'] if pc else m['shM']} / LayoutW.is(600)={m['pc']}")
                    f, lob = m["frame"], m["lobby"]
                    ck(f"{tag} C1 프레임이 로비를 통째로 덮는다", m["navT"] is not None and f["l"] <= lob["l"] and f["r"] >= lob["r"] and f["t"] <= lob["t"] and f["b"] >= m["navT"],
                       f"프레임 {f} / 로비 {lob} / 네비 top {m['navT']}")
                    #  헬멧 허용은 세트별(KV_SETS helmTol, 기본 4): 320×568 의 투수 와인드업만 16 — 얼굴 띠가 HUD~버튼 간격과 같아 cover 를 지키면 모자 꼭대기 14px 이 HUD 밑(실측).
                    ck(f"{tag} C2 헬멧 ≥ HUD 아래(−{m['helmTol']}) · 턱 ≤ '게임 시작' 위(+6)", m["helm"] >= m["hud"]["b"] - m["helmTol"] and m["chin"] <= m["cta"]["t"] + 6,
                       f"헬멧 {m['helm']} / HUD b {m['hud']['b']} / 턱 {m['chin']} / CTA t {m['cta']['t']}")
                    #  v220 [사용자 지시] 캐릭터를 가운데 쪽으로 — 몸통이 아이콘 열에 걸치는 건 허용, **얼굴**(spFaceL~R × 헬멧~턱)은 화면 안에 보이고 아이콘 뒤에 숨지 않는다.
                    fl, fr_ = m["faceL"], m["faceR"]; lob = m["lobby"]
                    on_screen = fl >= lob["l"] + 4 and fr_ <= lob["r"] - 4
                    #  y 띠는 눈~턱(헬멧 꼭대기 제외: 320×568 의 가로 아이콘 줄은 모자 위에 얹힌다 — 얼굴은 그 아래)
                    face_t = m["helm"] + (m["chin"] - m["helm"]) * 0.45
                    bad = [qk for qk in m["quick"] if qk["b"] >= face_t and qk["t"] <= m["chin"] and not (fr_ <= qk["l"] + 4 or fl >= qk["r"] - 4)]
                    #  가로 아이콘 줄(320×568)에서는 '아이콘 줄 아래 ~ 버튼 위' 가 얼굴 높이보다 작으면 어떤 배치도 못 지킨다(투수 와인드업 83px vs 80px) → 경고로 적고 넘긴다.
                    row_b = max((qk["b"] for qk in m["quick"]), default=0)
                    infeasible_row = bool(m.get("quickRow")) and (m["chin"] - face_t) + 6 > (m["cta"]["t"] - 6 - row_b)   # 6px 여유(양자화 가장자리 회피)
                    if (m.get("wideFit") is False and vw >= 1400) or infeasible_row:
                        print(f"  ⚠ {tag} C3 생략 — " + ("가운데 구도 세트는 1400px 넘는 창에서 얼굴을 아이콘 왼쪽으로 못 보낸다(KV_SETS wideFit:false, d30)" if vw >= 1400 else f"가로 아이콘 줄 아래 {m['cta']['t']-6-row_b}px 에 얼굴 {round(m['chin']-face_t)}px 가 안 들어간다") + (' · 겹침 ' + str(bad[:1]) if bad else ''))
                    else:
                        ck(f"{tag} C3 얼굴이 화면 안에 보이고 퀵아이콘 뒤에 숨지 않는다", on_screen and not bad, f"얼굴 x {fl}~{fr_} / 로비 {lob['l']}~{lob['r']} / 겹친 아이콘 {bad[:2]}")
                    ck(f"{tag} C4 세로 넘침 0", (m["ovf"] or 0) <= 1, f"넘침 {m['ovf']}")
                if vname == "pc" and "pitchB" in sets:
                    #  v221 K7r [검토]: 같은 문맥에서 600 경계를 리사이즈로 넘으면 placeKeyVisual 이 --pl-l 를 다시 쓴다(19.08 → 16.08 → 19.08)
                    pg.evaluate("(k)=>setKeyVisual(k)", "pitchB"); pg.wait_for_timeout(300)
                    RD = "()=>({plL:parseFloat(getComputedStyle(document.getElementById('lb-kv')).getPropertyValue('--pl-l')), w:document.getElementById('s-lobby').offsetWidth})"
                    pg.set_viewport_size({"width": 430, "height": 932}); pg.wait_for_timeout(800); r1 = pg.evaluate(RD)
                    pg.set_viewport_size({"width": vw, "height": vh}); pg.wait_for_timeout(800); r2 = pg.evaluate(RD)
                    want_m, want_p = PLL_DIRECTIVE["pitchB"]["m"], PLL_DIRECTIVE["pitchB"]["p"]
                    ck(f"[pc→430→pc/pitchB] K7r 리사이즈로 600 경계를 넘으면 --pl-l {want_p} → {want_m} → {want_p}",
                       abs(r1["plL"] - want_m) <= 0.011 and abs(r2["plL"] - want_p) <= 0.011, f"430: {r1} / 복귀: {r2}")
                if vname == "phone":
                    pg.evaluate("()=>openProfile('settings')"); pg.wait_for_timeout(1500)   # 썸네일(새 세트 4종)이 처음 로드되는 시간
                    s1 = pg.evaluate("""()=>{ const grid=document.querySelector('#pf-body .st-kv[data-set=kv]');
                        const n=grid?grid.querySelectorAll('.kv-opt').length:0; const first=grid?grid.querySelector('.kv-opt[data-kv=classic]'):null; if(first) first.click();
                        const r={n, on:(grid&&grid.querySelector('.kv-opt.on'))?grid.querySelector('.kv-opt.on').getAttribute('data-kv'):null, attr:document.getElementById('lb-kv').getAttribute('data-kvset'),
                                 thumbs:grid?[...grid.querySelectorAll('.kvt-bg')].filter(i=>i.naturalWidth>0).length:0}; closeProfile(); return r; }""")
                    ck(f"[{vname}] S1 설정 썸네일 그리드 = 세트 수, 누르면 바로 바뀐다", s1["n"] == len(sets) and s1["on"] == "classic" and s1["attr"] == "classic" and s1["thumbs"] == len(sets), str(s1))
                ck(f"[{vname}] JS 오류 0", not errs, str(errs[:2]))
                ctx.close()
            br.close()
    finally:
        srv.shutdown()
    fails = len(failed)
    if fails == 0: print(f"═══ 전부 통과 ({total}항목) ═══")
    else: print(f"═══ 통과 {total - fails} / 실패 {fails} ═══")
    if NEG.on: raise SystemExit(NEG.verdict(failed))
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
