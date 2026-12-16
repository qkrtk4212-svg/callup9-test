#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v234_callup.py — v234 [사용자 지시 25차] 콜업 연출(건너뛰기 · 시중 게임식 공개) · 훈련 등급 선택의 게임 안 선택창
(src/03-ui.js playCallupFx · userCharCallupCutscene · doCardTraining · openOptionSheet · 훈련 모달 #train-tier-trigger · styles/47-v234-callup.css).

  25차(2026-10-21): "훈련 콜업 시 훈련에서 등급 설정 때 브라우저 선택창이 아니라 게임 내 선택창으로 변경"
                    "콜업 이펙트 스킵 불가 버그 있음. 변경. 추가로 콜업 이펙트를 좀 더 시중게임에 맞도록 바꿔볼 것."
  옛 결함(v233 까지): 유저캐 콜업 컷신이 6.15초 동안 await wait() 만 이어져 입력을 받지 않았고(맨 끝 '[탭하여 닫기]' 글자만 닫았다) 등급 반영을 연출 한가운데서 하고
    저장하지 않았다(연출 중 새로고침 → 콜업 사라짐). 일반 카드 콜업은 토스트 한 줄. 훈련 모달의 등급 필터는 브라우저 <select>.

뷰: 폰 390×844(DPR 2 · 터치 — 오버레이 탭은 touchscreen.tap) · PC 1280×800(DPR 1 · 마우스). 이 검증기의 기대값은 머리의 표(TIERS 순서 · BANDS · FINAL_WIN · DECOR)로 —
  제품의 CALLUP_FX_TL · callupFxBand 를 기대값으로 쓰지 않는다. 단계 시각은 페이지 안 MutationObserver 가 #callup-fx 의 추가 · data-stage 변경 · 제거를 잰다
  (클릭 · 키 시각은 window 캡처 단계 기록기 — 대조의 차단기보다 먼저 건다).

검사(뷰마다):
  D1 훈련 모달에 브라우저 select 없음 — #train-modal 안 <select> 0 · 등급 단추 #train-tier-trigger 가 보인다(offsetParent) · 첫 글자 '전체 등급'.
  D2 시트 목록 — 단추를 누르면 #opt-sheet 가 body 의 직계로 뜬다(모달 밖 — 모달은 다시 그려진다) · role=dialog · aria-modal · 단추 aria-expanded=true
     · 칸 글자 = ['전체 등급'] + 재료에 있는 등급(이 검증기의 TIERS 순서로 높은 등급 먼저 — 옛 <option> 과 같은 목록) · 지금 값의 칸에 초점.
  D3 키보드로 고르기 — ↓ 한 번이면 둘째 칸에 초점 · Enter 로 고르면 시트가 닫히고 행 = 그 등급의 재료 전부(옛 필터 뜻 — 행의 카드 id 집합 = 컬렉션에서 그 등급인 재료의 id 집합)
     · 단추 글자 = 고른 등급 · 초점이 (다시 그려진) 새 단추에 있다.
  D4 마우스로 고르면 걸러진다 — 시트를 열고 마지막 칸(가장 낮은 등급)을 누르면 행 = 그 등급의 재료 · 단추 글자.
  D5 Esc — 시트가 닫히고 모달 · 필터는 그대로 · 초점은 단추.
  D6 바깥 누름 — 뜬 뒤 450ms 에 어두운 바깥(10,10)을 누르면 시트만 닫힌다(모달 · 필터 그대로).
  D7 모달을 다시 그려도 산다 — 시트가 떠 있는 동안 재료 행 하나를 담아(_trainRowTap → 모달 통째로 다시 그림) 시트가 그대로 body 에 있고, '전체 등급' 을 고르면
     행 = 재료 전부 · 담은 재료(_trainQty)가 남아 있다 · 초점은 새 단추.
  Z1 z 상한 — #opt-sheet · #callup-fx 의 계산된 z-index ≤ 9560.
  E1 단계 순서 — 세기마다(lo 캐치볼러→동네야구 · mid 사회인리거→선출 · top 육성선수→퓨처스) 그대로 두면 in → charge → burst → banner → stats → final 이 한 번씩 차례로.
  E2 세기 — 최종 도달 시각이 FINAL_WIN 안(lo 1.9~2.6초 · mid 2.6~3.4 · top 3.7~4.6) · top − lo ≥ 1.2초 · 터짐 시각 lo < mid < top.
  E3 꾸밈 — 링 · 불꽃 · 오라 · 광선 · 섬광(계산된 animation-name)이 DECOR 표대로(lo 없음 · mid 링 2 · 불꽃 ≥ 10 · 섬광 · top 링 3 · 불꽃 ≥ 18 · 오라 · 광선 · 섬광).
  E4 소리 — 뒤집기 SFX reveal(lo) / rare(mid · top) · 띠 SFX tierup · BGM 이 켜져 있으면 BGM.cue('gachaPre') 한 번(터짐 − 1040ms ± 150).
  E5 실제 카드 — 옛 면 .card[data-ctier=from] · 새 면 .card[data-ctier=to] · 새 면의 포트레이트 img 가 로드됐다(이모지가 아니다).
  E6 최종 그림 — 시간이 다 된 최종: 띠 · 능력치 보임(불투명도 ≥ .99) · 새 면 ≥ .99 · 옛 면 ≤ .01 · 능력치 숫자 = 최종값 · 그 뒤 두 번째 탭(380ms 뒤)이 닫고 약속이 풀린다.
  A3 SKIP — 단계(in · charge · burst · banner · stats)마다: 그 단계에서 SKIP(맨 위 요소 — elementFromPoint)을 누르면 250ms 안에 최종 · 380ms 뒤 한 번 더 누르면 닫힘 · 약속 풀림.
  A4 키 — Escape · Space · Enter 각각: 연출 중(0.3초) 누르면 250ms 안에 최종 · 380ms 뒤 한 번 더 → 닫힘.
  A5 던져도 판이 안 남는다 — cardHTML 이 던지게 해 두고 연출을 부르면 500ms 안에 약속이 풀리고 #callup-fx 가 없다.
  A6 안전 닫힘(첫 뷰 · 대조 모드가 아닐 때만 — 21초) — 손대지 않으면 19.5~21초에 닫힌다.
  B1 일반 카드 저장 먼저 — 도감 카드 훈련(doCardTraining — 진짜 단추 '+' · '훈련 실행')으로 콜업하면 같은 연출이 뜨고(새 면 data-cid · data-ctier) 연출이 뜬 0.3초 뒤
     저장소의 그 카드 up = 1 · '⚡ 콜업!' 토스트 없음.
  B2 일반 카드 탭 → 최종 ≤ 250ms · B3 두 번째 탭 → 닫힘 · 약속 풀림 · findCard 등급 = 다음 등급.
  C1 동작 줄이기 — prefers-reduced-motion: reduce 에서 부른 즉시(같은 틱) data-stage=final · cux-settled · 최종 그림 · 오버레이 아래 애니메이션 0(getAnimations subtree) · 380ms 뒤 탭 → 닫힘.
  A1 저장 먼저 — 유저캐 훈련(진짜 단추: 모두 선택 · 훈련 시작 · 결과 '확인')으로 콜업 연출이 뜬 0.4초 뒤(아직 연출 중) 저장소의 userChar.tier = 다음 등급 · 메모리도.
  A2 연출 중 탭 → 최종 — 0.4초에 화면 가운데를 탭하면(그때 단계 ≠ final) 250ms 안에 최종 그림.
  A7 두 번째 탭 → 닫힘 — 380ms 뒤 다시 탭 → 300ms 안에 #callup-fx 제거 · doTraining 약속이 600ms 안에 풀림.
  A8 새로고침 뒤 등급 유지 — page.reload() → await startGame() → G.player.userChar.tier = 다음 등급 · exp 0.
  A9 결과 창에서 이미 저장 — '훈련 완료!' 결과 창이 떠 있는 동안(아직 '확인' 전) 저장소 · 메모리 등급 = 다음 등급(그 창에서 새로고침해도 콜업이 남는다 — 25차 검토).
  A10 상한 갇힘 복구 — 세 능력치가 상한인데 등급이 그대로인 유저캐(예전 빌드에서 결과 창 · 연출 중 새로고침된 저장)의 카드 상세에서 '⚡ 훈련'(진짜 단추)을 누르면
     1.5초 안에 콜업 연출 · 저장소 · 메모리 등급 = 다음 등급 · 연출 중 훈련 창 없음 · 옛 등급을 보여 주는 카드 상세 없음.
  A12 복구 뒤 새 등급 훈련 창 — 그 연출이 닫히면 1.5초 안에 훈련 창이 열린다(사용자가 누른 것은 '훈련').
  A11 결과 '확인' 두 번 눌러도 연출이 남는다 — '확인' 을 더블클릭(터치는 두 번 탭)한 직후 연출이 떠 있고 최종 전(cux-settled 아님 — 둘째 클릭이 연출을 통째로 건너뛰지 않는다).
     (제품은 뜬 뒤 0.5초 안의 detail ≥ 2 클릭만 무시한다 — 한 번 누름은 A3 'in' · 'charge' 처럼 곧바로 건너뛴다)
  A0 JS 오류 0 — pageerror · '[callup-fx]' 콘솔 오류(A5 의 의도한 것 제외) 없음.
  표본 0(연출이 안 뜸 · 단계를 못 잡음 · 재료 없음)은 PASS 가 아니라 건너뜀(⏭) = 실패로 센다. 건너뜀 라벨에는 검사 토큰(A1 · D4 …)을 쓰지 않는다(대조 expects 가 부분 문자열).

음성 대조 V234CU_NEGCTRL(종료코드 42 = 발화 · 43 = 낡음/침묵 · 절대 0 아님 — verify/_negctrl.py):
  noskip       — 최종 상태 전에는 #callup-fx 로 가는 click · keydown 을 window 캡처에서 삼킨다(옛 컷신의 '입력 없는 기다림') → A2 연출 중 탭 → 최종 이 운다.
  latecommit   — doTraining 이 끝날 때(연출이 닫힌 뒤)까지 saveGame 을 미룬다(옛 순서 — 결과 창 · 연출 중에는 저장소가 옛 등급) → A1 저장 먼저 · A9 결과 창에서 이미 저장 이 운다.
  noheal       — 상한 갇힘 복구(_ucHealStuckCallup)를 늘 '할 일 없음' 으로 → A10 상한 갇힘 복구 가 운다.
  dblskip      — 판이 뜬 직후 클릭 가드(CALLUP_FX_OPEN_GUARD_MS)를 0 으로 → A11 결과 '확인' 두 번 눌러도 연출이 남는다 가 운다.
  nativeselect — _renderTrainingModal 뒤에 브라우저 <select> 를 모달에 다시 넣는다 → D1 훈련 모달에 브라우저 select 없음 이 운다.
  sheetdead    — 시트 칸(.osh-opt) 클릭을 캡처에서 삼킨다(눌러도 아무 일 없음) → D4 마우스로 고르면 걸러진다 가 운다.
사용: python verify/verify_v234_callup.py [port]   (V234CU_VIEWS=phone 처럼 뷰 거르기 — 부분 실행은 끝에 FAIL 하나를 더해 게이트가 되지 않는다)"""
import sys, os, json, time
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "verify"))
from _chrome import find_chrome
from _game_harness import serve, SETUP
from _negctrl import Control
from playwright.sync_api import sync_playwright

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8986
VIEWS = [("phone", 390, 844, 2, True), ("pc", 1280, 800, 1, False)]
# 이 검증기의 등급 순서(01-data.js TIERS 를 따로 적었다 — 제품 표를 기대값으로 쓰지 않는다)
TIERS = ['캐치볼러', '동네야구', '사회인리거', '선출', '육성선수', '퓨처스', '1군', '올스타', '레전드']
SAVE_KEY = 'callupNine.save.v86'
BANDS = {"lo": ("캐치볼러", "동네야구"), "mid": ("사회인리거", "선출"), "top": ("육성선수", "퓨처스")}
FINAL_WIN = {"lo": (1.9, 2.6), "mid": (2.6, 3.4), "top": (3.7, 4.6)}          # 초 — 그대로 두면 최종에 닿는 시각
DECOR = {"lo":  {"rings": (0, 0), "sparks": (0, 0),   "aura": False, "beams": False, "flash": False},
         "mid": {"rings": (2, 2), "sparks": (10, 40), "aura": False, "beams": False, "flash": True},
         "top": {"rings": (3, 3), "sparks": (18, 60), "aura": True,  "beams": True,  "flash": True}}
FLIP_SFX = {"lo": "reveal", "mid": "rare", "top": "rare"}
STAGES = ["in", "charge", "burst", "banner", "stats", "final"]
SKIP_MS = 250            # 입력 → 최종 상한
GUARD_WAIT = 380         # 최종 뒤 두 번째 입력까지 기다림(제품의 300ms 닫기 가드보다 길게)
CUE_LEAD = 1040          # BGM.cue('gachaPre') 는 터짐 1040ms 전(큐의 980ms 터짐 + t0 60ms)
Z_MAX = 9560

NEG = Control("V234CU", {
    "noskip": "최종 상태 전에는 #callup-fx 로 가는 click · keydown 을 삼킨다(옛 컷신의 입력 없는 기다림) — A2 가 울어야 한다",
    "latecommit": "저장을 doTraining 이 끝날 때(연출이 닫힌 뒤)로 미룬다(옛 순서) — A1 · A9 가 울어야 한다",
    "noheal": "상한 갇힘 복구를 끈다 — A10 이 울어야 한다",
    "dblskip": "판이 뜬 직후 클릭 가드를 0 으로 — A11 이 울어야 한다",
    "nativeselect": "훈련 모달에 브라우저 <select> 를 다시 넣는다 — D1 이 울어야 한다",
    "sheetdead": "시트 칸 클릭을 캡처에서 삼킨다 — D4 가 울어야 한다",
})
if NEG.is_("noskip"): NEG.expects("A2 연출 중 탭 → 최종")
if NEG.is_("latecommit"): NEG.expects("A1 저장 먼저", "A9 결과 창에서 이미 저장")
if NEG.is_("noheal"): NEG.expects("A10 상한 갇힘 복구")
if NEG.is_("dblskip"): NEG.expects("A11 결과 '확인' 두 번 눌러도 연출이 남는다")
if NEG.is_("nativeselect"): NEG.expects("D1 훈련 모달에 브라우저 select 없음")
if NEG.is_("sheetdead"): NEG.expects("D4 마우스로 고르면 걸러진다")

# ── 페이지 안 기록기: #callup-fx 추가 · data-stage · 제거 시각 / click · keydown 시각 / SFX · BGM.cue 호출 ──
LOGGER = r"""()=>{
  if(window.__cux) return true;
  const L = window.__cux = {t0:null, stages:[], removed:null, clicks:[], keys:[], sfx:[], cue:[], n:0};
  new MutationObserver(ms=>{ const now = performance.now();
    for(const m of ms){
      m.addedNodes.forEach(n=>{ if(n.id === 'callup-fx'){ L.n++; L.t0 = now; L.removed = null; L.band = n.dataset.band; L.stages = [{s:n.dataset.stage || '?', t:now}]; } });
      m.removedNodes.forEach(n=>{ if(n.nodeType === 1 && n.classList && (n.classList.contains('cux-lo') || n.classList.contains('cux-mid') || n.classList.contains('cux-top'))) L.removed = now; });
    } }).observe(document.body, {childList:true});
  new MutationObserver(ms=>{ const now = performance.now();
    for(const m of ms){ if(m.target.id !== 'callup-fx') continue;
      const s = m.target.dataset.stage, last = L.stages[L.stages.length - 1];
      if(!last || last.s !== s) L.stages.push({s, t:now}); } }).observe(document.body, {subtree:true, attributes:true, attributeFilter:['data-stage']});
  window.addEventListener('click', e=>{ const fx = document.getElementById('callup-fx');
    L.clicks.push({t:performance.now(), stage:fx ? fx.dataset.stage : null, inFx:!!(fx && fx.contains(e.target)),
                   skip:!!(e.target && e.target.closest && e.target.closest('.cux-skip'))}); }, true);
  window.addEventListener('keydown', e=>{ const fx = document.getElementById('callup-fx');
    L.keys.push({t:performance.now(), k:e.key, stage:fx ? fx.dataset.stage : null}); }, true);
  try{ const o = SFX.play; SFX.play = function(k){ L.sfx.push({k, t:performance.now()}); return o.apply(this, arguments); }; }catch(e){}
  try{ const o = BGM.cue; BGM.cue = function(k){ L.cue.push({k, t:performance.now(), on:(typeof BGM.isOn === 'function' ? BGM.isOn() : null)}); return o.apply(this, arguments); }; }catch(e){}
  window.__cuxErr = [];
  return true; }"""

# ── 대조 주입 ──
INJ = {
    "noskip": r"""()=>{ const blk = e=>{ const fx = document.getElementById('callup-fx');
        if(fx && fx.dataset.stage !== 'final' && (e.type === 'keydown' || fx.contains(e.target))) e.stopImmediatePropagation(); };
      window.addEventListener('click', blk, true); window.addEventListener('keydown', blk, true); return true; }""",
    "latecommit": r"""()=>{ if(typeof doTraining !== 'function' || typeof saveGame !== 'function') return false;
      const od = window.doTraining, os = window.saveGame; let hold = false;
      window.saveGame = function(){ if(hold) return; return os.apply(this, arguments); };
      window.doTraining = async function(){ hold = true; try{ return await od.apply(this, arguments); } finally{ hold = false; os(); } };
      return true; }""",
    "noheal": r"""()=>{ if(typeof _ucHealStuckCallup !== 'function') return false; window._ucHealStuckCallup = function(){ return false; }; return true; }""",
    "dblskip": r"""()=>{ if(typeof CALLUP_FX_OPEN_GUARD_MS !== 'number') return false; CALLUP_FX_OPEN_GUARD_MS = 0; return true; }""",
    "nativeselect": r"""()=>{ if(typeof _renderTrainingModal !== 'function') return false; const o = _renderTrainingModal;
      window._renderTrainingModal = function(){ const r = o.apply(this, arguments); const m = document.getElementById('train-modal');
        if(m){ const s = document.createElement('select'); s.innerHTML = '<option value="all">전체 등급</option>'; s.setAttribute('onchange', '_setTrainFilter(this.value)');
          const host = m.querySelector('#train-tier-trigger') ? m.querySelector('#train-tier-trigger').parentElement : m.firstElementChild; host.appendChild(s); }
        return r; }; return true; }""",
    "sheetdead": r"""()=>{ document.addEventListener('click', e=>{ if(e.target && e.target.closest && e.target.closest('.osh-opt')){ e.stopImmediatePropagation(); e.preventDefault(); } }, true); return true; }""",
}

FX_STATE = r"""()=>{ const e = document.getElementById('callup-fx'); if(!e) return null;
  const op = s=>{ const x = e.querySelector(s); if(!x) return null; const cs = getComputedStyle(x); return {o:+cs.opacity, v:cs.visibility, d:cs.display}; };
  const an = s=>{ const x = e.querySelector(s); return x ? getComputedStyle(x).animationName : null; };
  const bn = s=>{ const x = e.querySelector('.cux-beams'); return x ? getComputedStyle(x, s).animationName : null; };
  const img = e.querySelector('.cux-new .card .em img');
  return {stage:e.dataset.stage, band:e.dataset.band, settled:e.classList.contains('cux-settled'), z:getComputedStyle(e).zIndex,
    banner:op('.cux-banner'), stats:op('.cux-stats'), nw:op('.cux-new'), old:op('.cux-old'),
    vs:[...e.querySelectorAll('.cux-v')].map(v=>({t:v.textContent.trim(), to:v.dataset.to})),
    oldTier:(e.querySelector('.cux-old .card') || {dataset:{}}).dataset.ctier || null, newTier:(e.querySelector('.cux-new .card') || {dataset:{}}).dataset.ctier || null,
    newCid:(e.querySelector('.cux-new .card') || {dataset:{}}).dataset.cid || null,
    img:img ? {ok:img.complete && img.naturalWidth > 0, src:img.getAttribute('src')} : null,
    rings:e.querySelectorAll('.cux-ring').length, sparks:e.querySelectorAll('.cux-sp').length,
    aura:!!e.querySelector('.cux-aura'), beams:!!e.querySelector('.cux-beams'), flashAn:an('.cux-flash'), beamAn:bn('::before'),
    skipTxt:(e.querySelector('.cux-skip') || {}).textContent || null,
    anims:(e.getAnimations ? e.getAnimations({subtree:true}).length : -1)}; }"""

START_FX = r"""([f, t, cid])=>{ window.__cuxDone = 0; window.__cuxRes = null;
  try{ playCallupFx({cardId:cid || 'uc', name:'검사 선수', fromTier:f, toTier:t,
         stats:[{label:'능력치 상한', from:29, to:39, cap:true}, {label:'방어력', from:24, to:29}, {label:'공격력', from:27, to:29}, {label:'주력', from:29, to:29}]})
       .then(()=>{ window.__cuxDone = performance.now(); }); }catch(e){ window.__cuxErr.push(String(e)); }
  const fx = document.getElementById('callup-fx'); return fx ? fx.dataset.stage : null; }"""

FORCE_CLOSE = r"""()=>{ try{ if(typeof _callupFxEnd === 'function') _callupFxEnd(); }catch(e){} const f = document.getElementById('callup-fx'); if(f) f.remove(); return true; }"""
LOG = r"""()=>JSON.parse(JSON.stringify(window.__cux))"""


def final_ok(f):
    return bool(f) and f["stage"] == "final" and f["banner"] and f["banner"]["o"] >= .99 and f["banner"]["v"] == "visible" \
        and f["stats"] and f["stats"]["v"] == "visible" and f["nw"] and f["nw"]["o"] >= .99 and f["old"] and f["old"]["o"] <= .01 \
        and all(v["t"] == v["to"] for v in f["vs"])


def short(f):
    if not f: return str(f)
    return {k: f[k] for k in ("stage", "band", "settled", "banner", "nw", "old") if k in f} | {"vs": [v["t"] + "/" + v["to"] for v in f.get("vs", [])]}


def main():
    fails, notes, skips = [], [], []
    def ck(name, good, detail=""):
        (notes if good else fails).append(name + ("" if good else f" — {detail}"))
    def skip(name, why):
        skips.append(name + f" — 표본 0: {why}"); fails.append(name + f" — 건너뜀(표본 0: {why})")
    vf = [x.strip() for x in (os.environ.get("V234CU_VIEWS") or "").split(",") if x.strip()]
    views = [v for v in VIEWS if not vf or v[0] in vf]
    if vf: fails.append(f"부분 실행(V234CU_VIEWS={','.join(vf)}) — 게이트가 아니다")
    srv = serve(str(ROOT), PORT)
    t_all = time.time()
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=find_chrome(), args=["--no-sandbox", "--disable-gpu", "--autoplay-policy=no-user-gesture-required"])
            for vi, (vname, vw, vh, dpr, touch) in enumerate(views):
                ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dpr, has_touch=touch, is_mobile=touch)
                pg = ctx.new_page(); errs = []; cerrs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.on("console", lambda m: cerrs.append(m.text) if (m.type == "error" and "[callup-fx]" in m.text) else None)
                V = f"[{vname} {vw}×{vh}]"

                def boot():
                    pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(2400)
                    pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
                    pg.evaluate(LOGGER)
                    if NEG.on and NEG.m in INJ:
                        okj = pg.evaluate(INJ[NEG.m])
                        if not okj: NEG.stale.append(f"주입 지점이 없다({NEG.m})")

                def tap_center():
                    x, y = vw / 2, vh / 2
                    if touch: pg.touchscreen.tap(x, y)
                    else: pg.mouse.click(x, y)

                def click_at(x, y):
                    if touch: pg.touchscreen.tap(x, y)
                    else: pg.mouse.click(x, y)

                def wait_fn(expr, timeout, arg=None):
                    try:
                        pg.wait_for_function(expr, arg=arg, timeout=timeout, polling="raf"); return True
                    except Exception:
                        return False

                def stage_t(log, s):
                    for x in log["stages"]:
                        if x["s"] == s: return x["t"]
                    return None

                def gone_and_done(timeout=800):
                    return wait_fn("()=>!document.getElementById('callup-fx') && window.__cuxDone > 0", timeout)

                boot()
                pg.evaluate(SETUP)
                pg.evaluate("()=>goScreen('col')"); pg.wait_for_timeout(500)

                # ═════════ D — 훈련 모달의 등급 선택(게임 안 시트) ═════════
                MATS = r"""()=>{ const m = {}; G.collection.forEach(e=>{ const c = findCard(e.cardId); if(!c || c.type === 'userchar' || c.id === 'uc') return; (m[c.tier] = m[c.tier] || []).push(c.id); }); return m; }"""
                ROWS = r"""()=>[...document.querySelectorAll('#train-mat-list [onclick^="_trainRowTap"]')].map(e=>(e.getAttribute('onclick').match(/'([^']+)'/) || [])[1])"""
                TRIG = r"""()=>{ const t = document.getElementById('train-tier-trigger'); if(!t) return null; return {txt:t.textContent.trim(), vis:t.offsetParent !== null, exp:t.getAttribute('aria-expanded'), focus:document.activeElement === t}; }"""
                SHEET = r"""()=>{ const s = document.getElementById('opt-sheet'); if(!s) return null; const d = s.querySelector('[role=dialog]');
                    return {parentBody:s.parentElement === document.body, dialog:!!d, modal:d ? d.getAttribute('aria-modal') : null,
                            labels:[...s.querySelectorAll('.osh-opt .osh-lbl')].map(x=>x.textContent.trim()),
                            focusI:[...s.querySelectorAll('.osh-opt')].indexOf(document.activeElement), onI:[...s.querySelectorAll('.osh-opt')].findIndex(x=>x.classList.contains('on')),
                            z:+getComputedStyle(s).zIndex}; }"""
                pg.evaluate("()=>openTrainingForUC()"); pg.wait_for_timeout(350)
                mats = pg.evaluate(MATS)
                present = [t for t in reversed(TIERS) if t in mats]
                want_labels = ["전체 등급"] + present
                all_ids = sorted(i for v in mats.values() for i in v)
                if not present:
                    skip(f"{V} 훈련 시트 검사", "재료 카드 없음")
                else:
                    nsel = pg.evaluate("()=>{const m=document.getElementById('train-modal'); return m ? m.querySelectorAll('select').length : -1}")
                    tr = pg.evaluate(TRIG)
                    ck(f"{V} D1 훈련 모달에 브라우저 select 없음 — 등급 단추가 보인다", nsel == 0 and bool(tr) and tr["vis"] and tr["txt"].startswith("전체 등급"),
                       f"select {nsel} · 단추 {tr}")
                    # D2 — 시트 목록
                    pg.click("#train-tier-trigger"); pg.wait_for_timeout(320)
                    sh = pg.evaluate(SHEET); tr = pg.evaluate(TRIG)
                    ck(f"{V} D2 시트 목록 = 전체 등급 + 재료에 있는 등급(높은 등급 먼저) · body 직계 · 지금 값에 초점",
                       bool(sh) and sh["parentBody"] and sh["dialog"] and sh["modal"] == "true" and sh["labels"] == want_labels
                       and sh["focusI"] == 0 and sh["onI"] == 0 and bool(tr) and tr["exp"] == "true",
                       f"시트 {sh} · 기대 {want_labels} · 단추 {tr}")
                    if sh: ck(f"{V} Z1 z 상한 — #opt-sheet z ≤ {Z_MAX}", sh["z"] <= Z_MAX, f"z {sh['z']}")
                    # D3 — 키보드(↓ · Enter)
                    pg.keyboard.press("ArrowDown"); pg.wait_for_timeout(60)
                    sh2 = pg.evaluate(SHEET)
                    pg.keyboard.press("Enter"); pg.wait_for_timeout(420)
                    t1 = want_labels[1] if len(want_labels) > 1 else None
                    rows = pg.evaluate(ROWS); tr = pg.evaluate(TRIG); gone = pg.evaluate("()=>!document.getElementById('opt-sheet')")
                    ck(f"{V} D3 키보드로 고르기 — ↓ · Enter → 시트 닫힘 · 행 = 그 등급의 재료 · 단추 글자 · 초점은 새 단추",
                       bool(sh2) and sh2["focusI"] == 1 and gone and t1 is not None and sorted(rows) == sorted(mats.get(t1, [])) and bool(tr) and tr["txt"].startswith(t1) and tr["focus"],
                       f"초점 {sh2 and sh2['focusI']} · 닫힘 {gone} · 행 {sorted(rows)} / 기대({t1}) {sorted(mats.get(t1, []))} · 단추 {tr}")
                    # D4 — 마우스로 마지막 칸(가장 낮은 등급)
                    pg.click("#train-tier-trigger"); pg.wait_for_timeout(380)
                    tl = want_labels[-1]
                    opt = pg.locator("#opt-sheet .osh-opt").nth(len(want_labels) - 1)
                    opt.click(); pg.wait_for_timeout(420)
                    rows = pg.evaluate(ROWS); tr = pg.evaluate(TRIG)
                    ck(f"{V} D4 마우스로 고르면 걸러진다 — 행 = '{tl}' 재료 전부(옛 필터 뜻) · 단추 글자",
                       sorted(rows) == sorted(mats.get(tl, [])) and bool(tr) and tr["txt"].startswith(tl),
                       f"행 {sorted(rows)} / 기대 {sorted(mats.get(tl, []))} · 단추 {tr}")
                    pg.evaluate(FORCE_CLOSE)
                    cur = pg.evaluate("()=>_trainTierFilter")
                    # D5 — Esc
                    pg.evaluate("()=>closeOptionSheet(false)"); pg.wait_for_timeout(350)
                    pg.click("#train-tier-trigger"); pg.wait_for_timeout(380)
                    opened = pg.evaluate("()=>!!document.getElementById('opt-sheet')")
                    pg.keyboard.press("Escape"); pg.wait_for_timeout(360)
                    st = pg.evaluate("()=>({sheet:!!document.getElementById('opt-sheet'), modal:!!document.getElementById('train-modal'), f:_trainTierFilter})"); tr = pg.evaluate(TRIG)
                    ck(f"{V} D5 Esc — 시트만 닫힘 · 모달 · 필터 그대로 · 초점은 단추", opened and not st["sheet"] and st["modal"] and st["f"] == cur and bool(tr) and tr["focus"],
                       f"열림 {opened} · {st} · 전 필터 {cur} · 단추 {tr}")
                    # D6 — 바깥 누름(뜬 뒤 450ms)
                    pg.click("#train-tier-trigger"); pg.wait_for_timeout(450)
                    opened = pg.evaluate("()=>!!document.getElementById('opt-sheet')")
                    pg.mouse.click(10, 10); pg.wait_for_timeout(360)
                    st = pg.evaluate("()=>({sheet:!!document.getElementById('opt-sheet'), modal:!!document.getElementById('train-modal'), f:_trainTierFilter})")
                    ck(f"{V} D6 바깥 누름 — 시트만 닫힘 · 모달 · 필터 그대로", opened and not st["sheet"] and st["modal"] and st["f"] == cur, f"열림 {opened} · {st}")
                    # D7 — 시트가 떠 있는 동안 모달을 다시 그린다(_trainRowTap)
                    pg.click("#train-tier-trigger"); pg.wait_for_timeout(380)
                    rid = (pg.evaluate(ROWS) or [None])[0]
                    if not rid:
                        skip(f"{V} 모달 다시 그리기 검사", "보이는 재료 행 없음")
                    else:
                        before_trig = pg.evaluate("()=>{const t=document.getElementById('train-tier-trigger'); window.__oldTrig=t; return !!t}")
                        pg.evaluate("(id)=>_trainRowTap(id)", rid); pg.wait_for_timeout(120)
                        mid = pg.evaluate("()=>({sheet:!!document.getElementById('opt-sheet'), onBody:!!(document.getElementById('opt-sheet') && document.getElementById('opt-sheet').parentElement===document.body), rebuilt:window.__oldTrig && !window.__oldTrig.isConnected})")
                        pg.locator("#opt-sheet .osh-opt").nth(0).click(); pg.wait_for_timeout(420)
                        rows = pg.evaluate(ROWS); tr = pg.evaluate(TRIG); q = pg.evaluate("(id)=>(_trainQty[id]||0)", rid)
                        ck(f"{V} D7 모달을 다시 그려도 시트가 산다 — '전체 등급' → 행 = 재료 전부 · 담은 재료 유지 · 초점은 새 단추",
                           before_trig and mid["sheet"] and mid["onBody"] and mid["rebuilt"] and sorted(rows) == all_ids and q >= 1 and bool(tr) and tr["txt"].startswith("전체 등급") and tr["focus"],
                           f"중간 {mid} · 행 {len(rows)}/{len(all_ids)} · 담김 {q} · 단추 {tr}")
                pg.evaluate("()=>{closeOptionSheet(false); closeTrainingModal();}"); pg.wait_for_timeout(350)

                # ═════════ E — 세기별 단계 시각 · 꾸밈 · 소리 · 실제 카드 · 최종 그림 ═════════
                fin = {}; burst = {}
                for band, (ft, tt) in BANDS.items():
                    pg.evaluate("()=>{window.__cux.sfx=[]; window.__cux.cue=[];}")
                    s0 = pg.evaluate(START_FX, [ft, tt, None])
                    if s0 is None:
                        skip(f"{V} 세기 {band} 연출", "#callup-fx 가 뜨지 않음"); pg.evaluate(FORCE_CLOSE); continue
                    pg.wait_for_timeout(400)
                    deco = pg.evaluate(FX_STATE)
                    okf = wait_fn("()=>{const e=document.getElementById('callup-fx'); return e && e.dataset.stage==='final'}", 7000)
                    pg.wait_for_timeout(60)
                    f = pg.evaluate(FX_STATE); log = pg.evaluate(LOG)
                    if not okf or not log["t0"]:
                        skip(f"{V} 세기 {band} 단계", f"최종에 닿지 않음 {log['stages']}"); pg.evaluate(FORCE_CLOSE); continue
                    seq = [x["s"] for x in log["stages"]]
                    ts = [x["t"] for x in log["stages"]]
                    ck(f"{V} E1 단계 순서({band}) — in → charge → burst → banner → stats → final", seq == STAGES and ts == sorted(ts), f"{seq}")
                    fin[band] = (stage_t(log, "final") - log["t0"]) / 1000.0
                    bt = stage_t(log, "burst"); burst[band] = (bt - log["t0"]) if bt else None
                    lo_, hi_ = FINAL_WIN[band]
                    ck(f"{V} E2 세기({band}) — 최종 {lo_}~{hi_}초", lo_ <= fin[band] <= hi_, f"{fin[band]:.2f}초")
                    dc = DECOR[band]; f2 = deco or {}
                    deco_ok = bool(deco) and dc["rings"][0] <= f2["rings"] <= dc["rings"][1] and dc["sparks"][0] <= f2["sparks"] <= dc["sparks"][1] \
                        and f2["aura"] == dc["aura"] and f2["beams"] == dc["beams"] and ((f["flashAn"] == "cuxFlash") == dc["flash"]) \
                        and ((not dc["beams"]) or (f2["beamAn"] not in (None, "none")))
                    ck(f"{V} E3 꾸밈({band}) — 링 · 불꽃 · 오라 · 광선 · 섬광", deco_ok,
                       f"링 {f2.get('rings')} · 불꽃 {f2.get('sparks')} · 오라 {f2.get('aura')} · 광선 {f2.get('beams')}/{f2.get('beamAn')} · 섬광 {f.get('flashAn')}")
                    sk = [x["k"] for x in log["sfx"]]; cues = [x for x in log["cue"] if x["k"] == "gachaPre"]
                    cue_on = pg.evaluate("()=>{try{return BGM.isOn()}catch(e){return null}}")
                    cue_ok = (len(cues) == 1 and bt is not None and abs((bt - cues[0]["t"]) - CUE_LEAD) <= 150) if cue_on else (len(cues) == 0)
                    ck(f"{V} E4 소리({band}) — 뒤집기 {FLIP_SFX[band]} · 띠 tierup · 큐 gachaPre(터짐 − {CUE_LEAD}ms)",
                       FLIP_SFX[band] in sk and "tierup" in sk and cue_ok,
                       f"SFX {sk} · 큐 {[(round(bt - c['t']) if bt else None) for c in cues]} · BGM {cue_on}")
                    ck(f"{V} E5 실제 카드({band}) — 옛 면 {ft} · 새 면 {tt} · 포트레이트 로드",
                       bool(f) and f["oldTier"] == ft and f["newTier"] == tt and bool(f["img"]) and f["img"]["ok"], f"{f and (f['oldTier'], f['newTier'], f['img'])}")
                    ck(f"{V} E6 최종 그림({band}) — 띠 · 능력치 · 새 면 · 숫자 최종값", final_ok(f) and not f["settled"], str(short(f)))
                    if f: ck(f"{V} Z1 z 상한 — #callup-fx z ≤ {Z_MAX}", int(f["z"]) <= Z_MAX, f"z {f['z']}")
                    pg.wait_for_timeout(GUARD_WAIT); tap_center()
                    ck(f"{V} E6 최종 뒤 탭 → 닫힘 · 약속 풀림({band})", gone_and_done(), str(pg.evaluate(LOG)["stages"][-2:]))
                    pg.evaluate(FORCE_CLOSE); pg.wait_for_timeout(150)
                if all(b in fin for b in BANDS) and all(burst.get(b) for b in BANDS):
                    ck(f"{V} E2 세기 순서 — top − lo ≥ 1.2초 · 터짐 lo < mid < top", fin["top"] - fin["lo"] >= 1.2 and burst["lo"] < burst["mid"] < burst["top"],
                       f"최종 {fin} · 터짐 {burst}")
                else:
                    skip(f"{V} 세기 비교", f"세기 표본 부족 {list(fin)}")

                # ═════════ A3 — SKIP 을 단계마다 ═════════
                ft, tt = BANDS["top"]
                for s in ["in", "charge", "burst", "banner", "stats"]:
                    hit = None
                    for attempt in range(2):
                        if s == "in":
                            st0 = pg.evaluate(r"""([f,t])=>{ window.__cuxDone = 0; playCallupFx({cardId:'uc', name:'검사', fromTier:f, toTier:t}).then(()=>{window.__cuxDone=performance.now();});
                                const fx = document.getElementById('callup-fx'); const s = fx ? fx.dataset.stage : null; if(fx) fx.querySelector('.cux-skip').click(); return s; }""", [ft, tt])
                            hit = st0
                        else:
                            pg.evaluate(START_FX, [ft, tt, None])
                            if not wait_fn("(s)=>{const e=document.getElementById('callup-fx'); return e && e.dataset.stage===s}", 6000, s):
                                pg.evaluate(FORCE_CLOSE); continue
                            bb = pg.evaluate("()=>{const b=document.querySelector('#callup-fx .cux-skip'); if(!b) return null; const r=b.getBoundingClientRect(); const x=r.left+r.width/2, y=r.top+r.height/2; const t=document.elementFromPoint(x,y); return {x, y, top:!!(t && t.closest && t.closest('.cux-skip'))}}")
                            if not bb: pg.evaluate(FORCE_CLOSE); continue
                            n0 = pg.evaluate("()=>window.__cux.clicks.length")
                            click_at(bb["x"], bb["y"])
                            wait_fn("(n)=>window.__cux.clicks.length > n", 800, n0)
                            lg = pg.evaluate(LOG); c = [x for x in lg["clicks"] if x["skip"]]
                            hit = c[-1]["stage"] if c else None
                            if not bb["top"]: hit = "가려짐"
                        if hit == s: break
                        pg.evaluate(FORCE_CLOSE); pg.wait_for_timeout(100)
                    if hit != s:
                        skip(f"{V} SKIP 단계 표본({s})", f"그 단계에서 누르지 못함({hit})"); pg.evaluate(FORCE_CLOSE); continue
                    okf = wait_fn("()=>{const e=document.getElementById('callup-fx'); return e && e.dataset.stage==='final'}", 1200)
                    lg = pg.evaluate(LOG); c = [x for x in lg["clicks"] if x["skip"]] if s != "in" else [{"t": lg["stages"][0]["t"]}]
                    tf = stage_t(lg, "final"); dt = (tf - c[-1]["t"]) if (okf and tf and c) else None
                    f = pg.evaluate(FX_STATE)
                    pg.wait_for_timeout(GUARD_WAIT)
                    bb = pg.evaluate("()=>{const b=document.querySelector('#callup-fx .cux-skip'); if(!b) return null; const r=b.getBoundingClientRect(); return {x:r.left+r.width/2, y:r.top+r.height/2}}")
                    if bb: click_at(bb["x"], bb["y"])
                    closed = gone_and_done()
                    ck(f"{V} A3 SKIP — '{s}' 에서 누르면 {SKIP_MS}ms 안에 최종 · 한 번 더 누르면 닫힘",
                       dt is not None and dt <= SKIP_MS and final_ok(f) and f["skipTxt"] == "닫기" and closed,
                       f"Δ {dt and round(dt)}ms · {short(f)} · 닫힘 {closed}")
                    pg.evaluate(FORCE_CLOSE); pg.wait_for_timeout(600)   # 다음 단계의 SKIP 누름이 방금 닫기 누름과 연속 클릭(detail 2 — 같은 자리 · 더블클릭 간격 안)으로 묶이지 않게

                # ═════════ A4 — 키(Escape · Space · Enter) ═════════
                ft, tt = BANDS["lo"]
                for key in ["Escape", "Space", "Enter"]:
                    pg.evaluate(START_FX, [ft, tt, None]); pg.wait_for_timeout(300)
                    pg.keyboard.press(key)
                    okf = wait_fn("()=>{const e=document.getElementById('callup-fx'); return e && e.dataset.stage==='final'}", 1200)
                    lg = pg.evaluate(LOG); kk = [x for x in lg["keys"] if x["k"] in (" ", key)]
                    tf = stage_t(lg, "final"); dt = (tf - kk[-1]["t"]) if (okf and tf and kk) else None
                    st_at = kk[-1]["stage"] if kk else None
                    f = pg.evaluate(FX_STATE)
                    pg.wait_for_timeout(GUARD_WAIT); pg.keyboard.press(key)
                    closed = gone_and_done()
                    ck(f"{V} A4 키 {key} — 연출 중 → {SKIP_MS}ms 안에 최종 · 한 번 더 → 닫힘",
                       st_at not in (None, "final") and dt is not None and dt <= SKIP_MS and final_ok(f) and closed,
                       f"누른 단계 {st_at} · Δ {dt and round(dt)}ms · {short(f)} · 닫힘 {closed}")
                    pg.evaluate(FORCE_CLOSE); pg.wait_for_timeout(120)

                # ═════════ A5 — 던져도 판이 안 남는다 ═════════
                r5 = pg.evaluate(r"""async ()=>{ const o = window.cardHTML; window.cardHTML = ()=>{ throw new Error('v234 probe'); };
                    let done = false; const t0 = performance.now();
                    try{ playCallupFx({cardId:'uc', fromTier:'캐치볼러', toTier:'동네야구'}).then(()=>{ done = performance.now() - t0; }); }catch(e){ window.cardHTML = o; return {threw:String(e)}; }
                    await new Promise(r=>setTimeout(r, 500)); window.cardHTML = o;
                    return {done, left:!!document.getElementById('callup-fx')}; }""")
                pg.wait_for_timeout(80)
                ck(f"{V} A5 던져도 판이 안 남는다 — 500ms 안에 약속 풀림 · #callup-fx 없음", r5.get("done") not in (False, None) and not r5.get("left") and "threw" not in r5, str(r5))
                cerr_expected = len(cerrs)

                # ═════════ A6 — 20초 안전 닫힘(첫 뷰 · 대조가 아닐 때) ═════════
                if vi == 0 and not NEG.on:
                    ft, tt = BANDS["lo"]
                    pg.evaluate(START_FX, [ft, tt, None])
                    okc = wait_fn("()=>!document.getElementById('callup-fx')", 23000)
                    lg = pg.evaluate(LOG)
                    life = ((lg["removed"] - lg["t0"]) / 1000.0) if (okc and lg["removed"] and lg["t0"]) else None
                    ck(f"{V} A6 안전 닫힘 — 손대지 않으면 19.5~21초에 닫힘 · 약속 풀림", life is not None and 19.5 <= life <= 21.0 and pg.evaluate("()=>window.__cuxDone>0"), f"{life}")
                    pg.evaluate(FORCE_CLOSE)

                # ═════════ B — 일반 카드 콜업(doCardTraining) ═════════
                pick = pg.evaluate(r"""()=>{ const ent = G.collection.map(e=>({e, c:findCard(e.cardId)})).filter(x=>x.c && x.c.type !== 'userchar' && callupRemaining(x.c.id) > 0 && !callupLocked(x.c.id));
                    if(!ent.length) return null; const T = ent[0]; const M = G.collection.find(e=>e.cardId !== T.c.id && e.count > 0); if(!M) return null;
                    const st = cardState(T.c.id); const hi = TIER_RANGE[T.c.tier][1]; cardStatKeys(T.c).forEach(k=>{ st.st[k] = hi; st.ex[k] = 0; });
                    return {T:T.c.id, M:M.cardId, from:T.c.tier, name:T.c.name}; }""")
                if not pick:
                    skip(f"{V} 일반 카드 콜업 표본", "콜업 가능한 카드 · 재료 없음")
                else:
                    to_tier = TIERS[TIERS.index(pick["from"]) + 1]
                    pg.evaluate(r"""()=>{ const o = window.doCardTraining; window.__cuxCardDone = 0; window.doCardTraining = function(){ const p = o.apply(this, arguments); Promise.resolve(p).then(()=>{ window.__cuxCardDone = performance.now(); }); return p; }; }""")
                    pg.evaluate("(id)=>openTrainingFor(id)", pick["T"]); pg.wait_for_timeout(350)
                    plus = pg.locator(f"#card-train-modal button[onclick=\"_cuStep('{pick['M']}',1)\"]")
                    run = pg.locator("#card-train-modal button[onclick=\"doCardTraining()\"]")
                    if plus.count() == 0 or run.count() == 0:
                        skip(f"{V} 일반 카드 콜업 단추", f"'+' {plus.count()} · 실행 {run.count()}")
                    else:
                        plus.first.click(); pg.wait_for_timeout(200)
                        run = pg.locator("#card-train-modal button[onclick=\"doCardTraining()\"]")
                        run.first.click()
                        up = wait_fn("()=>!!document.getElementById('callup-fx')", 3000)
                        if not up:
                            skip(f"{V} 일반 카드 콜업 연출", "#callup-fx 가 뜨지 않음")
                        else:
                            pg.wait_for_timeout(300)
                            sv = pg.evaluate(r"""([k, id])=>{ try{ const d = JSON.parse(localStorage.getItem(k)); const e = (d.collection || []).find(x=>x.cardId === id); return e ? (e.up || 0) : null; }catch(e){ return 'err:' + e; } }""", [SAVE_KEY, pick["T"]])
                            f0 = pg.evaluate(FX_STATE)
                            toast = pg.evaluate("()=>[...document.querySelectorAll('.gdlg-wrap')].some(w=>/콜업/.test(w.textContent))")
                            ck(f"{V} B1 일반 카드 저장 먼저 — 같은 연출(새 면 {pick['T']} · {to_tier}) · 0.3초에 저장소 up = 1 · 토스트 없음",
                               sv == 1 and bool(f0) and f0["stage"] != "final" and f0["newCid"] == pick["T"] and f0["newTier"] == to_tier and f0["oldTier"] == pick["from"] and not toast,
                               f"저장 up {sv} · {f0 and (f0['stage'], f0['newCid'], f0['oldTier'], f0['newTier'])} · 토스트 {toast}")
                            tap_center()
                            okf = wait_fn("()=>{const e=document.getElementById('callup-fx'); return e && e.dataset.stage==='final'}", 1200)
                            lg = pg.evaluate(LOG); c = [x for x in lg["clicks"] if x["inFx"]]
                            tf = stage_t(lg, "final"); dt = (tf - c[-1]["t"]) if (okf and tf and c) else None
                            f = pg.evaluate(FX_STATE)
                            ck(f"{V} B2 일반 카드 탭 → {SKIP_MS}ms 안에 최종", bool(c) and c[-1]["stage"] not in (None, "final") and dt is not None and dt <= SKIP_MS and final_ok(f),
                               f"누른 단계 {c and c[-1]['stage']} · Δ {dt and round(dt)}ms · {short(f)}")
                            pg.wait_for_timeout(GUARD_WAIT); tap_center()
                            closed = wait_fn("()=>!document.getElementById('callup-fx') && window.__cuxCardDone > 0", 900)
                            tier_now = pg.evaluate("(id)=>findCard(id).tier", pick["T"])
                            ck(f"{V} B3 일반 카드 두 번째 탭 → 닫힘 · 약속 풀림 · 등급 {to_tier}", closed and tier_now == to_tier, f"닫힘 {closed} · 등급 {tier_now}")
                    pg.evaluate(FORCE_CLOSE); pg.evaluate("()=>{try{closeCardTrainModal()}catch(e){}}"); pg.wait_for_timeout(150)

                # ═════════ C — 동작 줄이기 ═════════
                pg.emulate_media(reduced_motion="reduce"); pg.wait_for_timeout(100)
                r = pg.evaluate(r"""([f,t])=>{ window.__cuxDone = 0; playCallupFx({cardId:'uc', name:'검사', fromTier:f, toTier:t, stats:[{label:'능력치 상한', from:29, to:39, cap:true}]}).then(()=>{window.__cuxDone=performance.now();});
                    const e = document.getElementById('callup-fx'); return e ? {stage:e.dataset.stage, settled:e.classList.contains('cux-settled')} : null; }""", list(BANDS["top"]))
                pg.wait_for_timeout(80)
                f = pg.evaluate(FX_STATE)
                pg.wait_for_timeout(GUARD_WAIT); tap_center()
                closed = gone_and_done()
                ck(f"{V} C1 동작 줄이기 — 부른 즉시 최종 · 움직임 0 · 탭 → 닫힘",
                   bool(r) and r["stage"] == "final" and r["settled"] and final_ok(f) and f["anims"] == 0 and closed,
                   f"즉시 {r} · 애니메이션 {f and f['anims']} · {short(f)} · 닫힘 {closed}")
                pg.evaluate(FORCE_CLOSE)
                pg.emulate_media(reduced_motion="no-preference"); pg.wait_for_timeout(100)

                # ═════════ A10 — 상한 갇힘 복구(예전 빌드의 저장) — 카드 상세의 '⚡ 훈련' 진짜 단추 ═════════
                pg.evaluate(r"""()=>{ const uc = G.player.userChar; const hi = TIER_RANGE['동네야구'][1];
                    uc.tier = '동네야구'; uc.def = hi; uc.atk = hi; uc.spd = hi; uc.expDef = 0; uc.expAtk = 0; uc.expSpd = 0; saveGame(); openCardDetail('uc'); return true; }""")
                pg.wait_for_timeout(450)
                tb = pg.locator("#card-detail-modal .cdm-train.uc")
                if tb.count() == 0:
                    skip(f"{V} 상한 갇힘 표본", "카드 상세에 '⚡ 훈련' 단추 없음")
                else:
                    tb.first.click()
                    hup = wait_fn("()=>!!document.getElementById('callup-fx')", 1500)
                    pg.wait_for_timeout(300)
                    hsv = pg.evaluate(r"""(k)=>{ try{ const d = JSON.parse(localStorage.getItem(k)); return d.player.userChar.tier; }catch(e){ return 'err:' + e; } }""", SAVE_KEY)
                    hst = pg.evaluate("()=>({ tier: G.player.userChar.tier, train: !!document.getElementById('train-modal'), detail: !!document.getElementById('card-detail-modal'), fx: !!document.getElementById('callup-fx') })")
                    ck(f"{V} A10 상한 갇힘 복구 — 상한에 갇힌 유저캐(동네야구 · 세 능력치 = 상한)의 '⚡ 훈련' → 1.5초 안에 콜업 연출 · 저장소 · 메모리 = 사회인리거 · 연출 중 훈련 창 · 옛 카드 상세 없음",
                       hup and hsv == "사회인리거" and hst["tier"] == "사회인리거" and hst["fx"] and not hst["train"] and not hst["detail"], f"연출 {hup} · 저장 {hsv} · {hst}")
                    if hup:
                        pg.evaluate(FORCE_CLOSE)
                        topen = wait_fn("()=>!!document.getElementById('train-modal')", 1500)
                        ck(f"{V} A12 복구 뒤 새 등급 훈련 창 — 연출이 닫히면 1.5초 안에 훈련 창", topen, f"훈련 창 {topen}")
                pg.evaluate(FORCE_CLOSE); pg.evaluate("()=>{try{closeTrainingModal()}catch(e){} try{closeCardDetail()}catch(e){}}"); pg.wait_for_timeout(300)

                # ═════════ A — 유저캐 콜업(진짜 단추) · 저장 먼저 · 탭 · 새로고침 ═════════
                prep = pg.evaluate(r"""()=>{ const uc = G.player.userChar; uc.tier = '캐치볼러'; uc.def = 28; uc.atk = 28; uc.spd = 28; uc.expDef = 0; uc.expAtk = 0; uc.expSpd = 0;
                    const o = window.doTraining; window.__cuxTrainDone = 0; window.doTraining = function(){ const p = o.apply(this, arguments); Promise.resolve(p).then(()=>{ window.__cuxTrainDone = performance.now(); }); return p; };
                    openTrainingForUC(); return true; }""")
                pg.wait_for_timeout(350)
                pg.locator("#train-modal button[onclick=\"_trainSelectAll()\"]").first.click(); pg.wait_for_timeout(300)
                pj = pg.evaluate("()=>{const p=_trainProjected(); return {d:p.def, a:p.atk, s:p.spd, hi:p.hi}}")
                if not (pj["d"] >= pj["hi"] and pj["a"] >= pj["hi"] and pj["s"] >= pj["hi"]):
                    skip(f"{V} 유저캐 콜업 표본", f"모두 선택으로 상한에 못 닿음 {pj}")
                else:
                    pg.locator("#train-modal button[onclick=\"doTraining()\"]").first.click(); pg.wait_for_timeout(300)
                    okb = pg.evaluate(r"""()=>{ const b = [...document.querySelectorAll('button')].find(x=>(x.getAttribute('onclick') || '').indexOf('_trainOk') >= 0); if(!b) return null; const r = b.getBoundingClientRect(); return {x:r.left + r.width/2, y:r.top + r.height/2}; }""")
                    if not okb:
                        skip(f"{V} 유저캐 훈련 결과 창", "'확인' 단추 없음")
                    else:
                        sv9 = pg.evaluate(r"""(k)=>{ try{ const d = JSON.parse(localStorage.getItem(k)); return d.player.userChar.tier; }catch(e){ return 'err:' + e; } }""", SAVE_KEY)
                        mem9 = pg.evaluate("()=>({tier:G.player.userChar.tier, fx:!!document.getElementById('callup-fx')})")
                        ck(f"{V} A9 결과 창에서 이미 저장 — '훈련 완료!' 창이 떠 있는 동안('확인' 전) 저장소 · 메모리 등급 = 동네야구",
                           sv9 == "동네야구" and mem9["tier"] == "동네야구" and not mem9["fx"], f"저장 {sv9} · {mem9}")
                        # A11 — '확인' 더블클릭(터치는 두 번 탭): 둘째 클릭이 막 뜬 연출을 건너뛰면 안 된다
                        t11 = pg.evaluate("()=>performance.now()")
                        if touch:
                            pg.touchscreen.tap(okb["x"], okb["y"]); pg.touchscreen.tap(okb["x"], okb["y"])
                        else:
                            pg.mouse.dblclick(okb["x"], okb["y"])
                        pg.wait_for_timeout(60)
                        f11 = pg.evaluate("()=>{ const e = document.getElementById('callup-fx'); return e ? {stage:e.dataset.stage, settled:e.classList.contains('cux-settled')} : null; }")
                        lg11 = pg.evaluate(LOG); c11 = [x for x in lg11["clicks"] if x["inFx"] and x["t"] > t11]   # 둘째 클릭이 실제로 연출 위에 떨어졌다(가드를 시험했다)
                        ck(f"{V} A11 결과 '확인' 두 번 눌러도 연출이 남는다 — 둘째 클릭이 연출에 떨어져도 최종 전(건너뛰지 않음)",
                           bool(f11) and f11["stage"] != "final" and not f11["settled"] and len(c11) >= 1,
                           f"연출 {f11} · 연출 위 클릭 {len(c11)}")
                        up = wait_fn("()=>!!document.getElementById('callup-fx')", 3000)
                        if not up:
                            skip(f"{V} 유저캐 콜업 연출", "#callup-fx 가 뜨지 않음")
                        else:
                            wait_fn("()=>window.__cux.t0 && performance.now() - window.__cux.t0 >= 400", 2000)
                            sv = pg.evaluate(r"""(k)=>{ try{ const d = JSON.parse(localStorage.getItem(k)); return d.player.userChar.tier; }catch(e){ return 'err:' + e; } }""", SAVE_KEY)
                            mem = pg.evaluate("()=>({tier:G.player.userChar.tier, stage:(document.getElementById('callup-fx')||{dataset:{}}).dataset.stage})")
                            ck(f"{V} A1 저장 먼저 — 연출 0.4초(아직 연출 중)에 저장소 · 메모리 등급 = 동네야구",
                               sv == "동네야구" and mem["tier"] == "동네야구" and mem["stage"] not in (None, "final"), f"저장 {sv} · {mem}")
                            tap_center()
                            okf = wait_fn("()=>{const e=document.getElementById('callup-fx'); return e && e.dataset.stage==='final'}", 1200)
                            lg = pg.evaluate(LOG); c = [x for x in lg["clicks"] if x["inFx"]]
                            tf = stage_t(lg, "final"); dt = (tf - c[-1]["t"]) if (okf and tf and c) else None
                            f = pg.evaluate(FX_STATE)
                            ck(f"{V} A2 연출 중 탭 → 최종 — {SKIP_MS}ms 안에 최종 그림(띠 · 새 면 · 능력치)",
                               bool(c) and c[-1]["stage"] not in (None, "final") and dt is not None and dt <= SKIP_MS and final_ok(f),
                               f"누른 단계 {c and c[-1]['stage']} · Δ {dt and round(dt)}ms · {short(f)}")
                            if not okf:   # 대조(noskip) 등 — 최종에 닿을 때까지 기다린 뒤 이어 간다
                                wait_fn("()=>{const e=document.getElementById('callup-fx'); return !e || e.dataset.stage==='final'}", 6000)
                            pg.wait_for_timeout(GUARD_WAIT); tap_center()
                            closed = wait_fn("()=>!document.getElementById('callup-fx')", 300 + 200)
                            done = wait_fn("()=>window.__cuxTrainDone > 0", 600)
                            ck(f"{V} A7 두 번째 탭 → 닫힘 · doTraining 약속 풀림", closed and done, f"닫힘 {closed} · 약속 {done}")
                            pg.evaluate(FORCE_CLOSE); wait_fn("()=>window.__cuxTrainDone > 0", 1500)
                            # A8 — 새로고침
                            pg.wait_for_timeout(400)
                            pg.reload(wait_until="load"); pg.wait_for_timeout(2400)
                            pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
                            got = pg.evaluate("async ()=>{ await startGame(); const u = G.player.userChar; return {tier:u.tier, ex:[u.expDef, u.expAtk, u.expSpd]}; }")
                            ck(f"{V} A8 새로고침 뒤 등급 유지 — 동네야구 · exp 0", got["tier"] == "동네야구" and got["ex"] == [0, 0, 0], str(got))
                cer = [x for x in cerrs[cerr_expected:]]
                ck(f"{V} A0 JS 오류 0", not errs and not cer, f"{errs[:2]} {cer[:2]}")
                ctx.close()
            br.close()
    finally:
        srv.shutdown()
    print("\n".join("  ✅ " + n for n in notes))
    if skips: print("\n".join("  ⏭ " + s for s in skips))
    if fails: print("\n".join("  ❌ " + f for f in fails))
    print(f"\n(실행 {time.time() - t_all:.0f}초)")
    if NEG.on:
        raise SystemExit(NEG.verdict([f.split(" — ")[0] for f in fails]))
    if fails:
        print(f"\n═══ verify_v234_callup: 통과 {len(notes)} / 실패 {len(fails)} ═══"); return 1
    print(f"\n═══ verify_v234_callup: 전부 통과 ({len(notes)}항목) ═══"); return 0


if __name__ == "__main__":
    sys.exit(main())
