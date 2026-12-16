#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""menu_layout.py — 메뉴 화면이 넓은 기기에서 늘어나지 않는가 (v215)

[왜 생겼나] 사용자 보고: "PC와 태블릿에서 실행 시 UI 오류".
  레이아웃은 폰 세로 기준으로 짜였고 **넓은 화면에서 그대로 늘어났다.**
  실측(수정 전):
    · 로비 `.lb` 폭 — 폰 430 / 태블릿 1024 / PC 1874 (상한 없음)
    · 히어로 종횡비 — 1.75 → 4.08 ('게임 시작' 글자 위가 잘렸다)
    · 레벨 바 폭 — 142 → 1589
    · 미션 route 칸 — 194×242 → 207×1034, 내용이 칸의 **2%** 만 채움
    · 기록실 본문 — 1874 (상한 없음)

[무엇을 재나] 화면에 보이는 것으로 판정한다(규칙 1).
  M1 폭    — 어떤 뷰포트에서도 콘텐츠 폭이 상한을 넘지 않는다
  M2 비율  — 히어로가 원화 비율(16/9)에서 크게 벗어나지 않는다(잘림)
  M3 여백  — 카드가 내용 대비 과하게 비어 있지 않다
  M4 정합  — 헤더와 본문의 폭이 같다(헤더만 화면을 가로지르지 않는다) — v223: 미션·리더보드만. 덱·도감·굿즈샵·기록실은 상단 바가 없다
             → '.hd 없음' 은 menu_hero H3, 폭은 menu_hero H1 (v227 [감사]: 여기 있던 M4n 은 H3 과 같은 검사라 걷었다)
  M5 폰 불변 — 폰 레이아웃이 v214 와 같다(와이드 수정이 폰을 건드리지 않았다)

⚠ 경기 화면(wide-game)은 이 검증기의 대상이 아니다 — v185·v190·v191 이 본다.

사용:  python verify/menu_layout.py [port]                 평시(classic) — 전 항목
       python verify/menu_layout.py 8947 --kvset=blue     두 번째 키비주얼 세트 — **세트에 따라 달라지는 항목만**(v227 [감사])
         뷰마다 KV0·L5a·L5b·L5c·L6·K3(키비주얼 레이어 몫) + 작은 폰 L1s·L1q·L5s. #lb-kv 는 position:absolute; inset:0;
         pointer-events:none 이라 세트가 .lb-main 레이아웃·클릭 도달을 바꿀 수 없다 — 화면 순회(M4)·E2·리사이즈(R1~R3)·
         짧은 와이드(L1n·L1w·R4)·710 임베드(C1·C2)·그 밖의 MEAS 검사는 평시 실행이 맡는다(v226 게이트 로그에서 KV0 외 243 라벨이 같았다).
"""
from __future__ import annotations
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

import os, sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "verify"))
from _game_harness import serve, SETUP            # noqa: E402
from _chrome import find_chrome                    # noqa: E402
from _negctrl import Control                       # noqa: E402
from playwright.sync_api import sync_playwright    # noqa: E402

NEG = Control("MENU", {
    "1": "앱 셸의 최대 폭을 없앤다(--app-max-w 를 100000px 로). "
         "넓은 화면에서 콘텐츠가 그대로 늘어나던 v214 상태 — M1 이 깨져야 한다",
    #  "2" 는 v216 에서 폐기 — 옛 M2(16/9)를 겨냥했고, 새 M2(전폭+높이 밴드)에서는 울리지 않는다(실측).
    #     새 M2 는 "12"(히어로 60%+16/9)가 겨냥한다. 죽은 대조를 남겨 두면 초록 거짓말이 된다(규칙 11).
    "3": "미션 패널을 2열로 되돌린다(v215 1차안) — 옆 열이 또 반으로 갈려 "
         "칩 한 칸이 62px 가 된다. M6 가 깨져야 한다",
    "5": "주간 보상 숫자를 20px 로 키운다 — 37px 칸을 넘는다. M7 이 깨져야 한다",
    "6": "오른쪽 열을 column-reverse 로 뒤집는다 — 주간 보상이 미션 현황 위로 간다. "
         "R1 이 깨져야 한다",
    "7": "좁은 화면에서 .lb-main 앞에 빈 div 두 개를 남긴다(고아 래퍼 재현) — "
         "gap:8px 가 두 번 생겨 미션 패널 inner 가 16px 줄어든다. R2 가 깨져야 한다",
    "8": "와이드에서 패널 안 축약판(#lb-wk)도 같이 보이게 한다 — 같은 정보가 두 벌. "
         "R3 이 깨져야 한다",
    "9": "오른쪽 열을 v215b 처럼 align-self:start + 고정 높이로 되돌린다 — "
         "짧은 창에서 수령 버튼이 본문 밖으로 잘린다. R4 가 깨져야 한다",
    "11": "배너를 60% 폭으로 좁힌다 — 전폭 히어로와 폭·좌표가 어긋난다. M8 이 깨져야 한다 (v217: 메뉴 줄 → 배너로 재조준)",
    "12": "히어로를 v215 모양(폭 60% + 16/9)으로 되돌린다 — 전폭이 아니라 밑(미션 패널)과 폭이 다르다. "
          "M2 가 깨져야 한다",
    "13": "비주얼 영역 하한을 640px 로 — 세로 예산을 넘겨 .lb-main 이 넘친다(네비 뒤로 잘림). "
          "L1 이 깨져야 한다",
    "14": "퀵아이콘 열을 가로로 눕힌다 — 세 아이콘이 한 열(세로)이 아니다. L3 가 깨져야 한다 (v217: 메뉴 4버튼 → 퀵아이콘 3종)",
    "15": "'경기 시작' 버튼을 숨긴다 — 눌러서 닿을 수 없다. L2 가 깨져야 한다",
    "16": "배너의 반투명 검정 그러데이션(::before)을 없앤다 — 글자가 그림 위에 맨살로 얹힌다. E3 가 깨져야 한다",
    "17": "캐러셀 슬라이드의 transform 을 고정한다 — 넘겨도 안 움직인다. E2 가 깨져야 한다",
    "18": "합본 프레임을 400px 위로 밀어 올린다 — 헬멧이 HUD 위로 사라진다(프레임 바닥도 네비 위에서 끝난다). L5b 가 깨져야 한다 (v217: 배경 cover → 프레임 변수로 재조준)",
    "30": "합본 프레임을 오른쪽으로 3px 민다 — 왼쪽 끝에 3px 띠가 빈다(머리·턱은 그대로). L5a 만 깨져야 한다 — cover 절의 감도 증명",
    "31": "'게임 시작' 버튼을 220px 끌어올린다 — 버튼이 얼굴을 덮는다. L5c 가 깨져야 한다",
    "32": "하단 네비 바탕(::before)에 v216 의 부드러운 위쪽 그림자(26px)를 되살린다 — 그림 위에 어두운 띠. K3 가 깨져야 한다",
    "33": "HUD 를 v216 의 반투명 세로 그러데이션으로 되돌린다 — K3 가 깨져야 한다",
    "34": "와이드의 비주얼 영역 하한 280px·버튼 640px 고정으로 되돌린다 — 짧은 와이드 창에서 배너가 네비 뒤로 밀린다. L1w 가 깨져야 한다",
    "26": "키비주얼 레이어 아래쪽에 반투명 검정 그러데이션을 되살린다(v217 1차안의 셰이드) — '그라데이션/블러 백드롭 일체 없음' 위반. K3 가 깨져야 한다",
    "27": "HUD 에 backdrop-filter:blur 를 되살린다 — 뒤 그림을 흐리는 블러 백드롭. K3 가 깨져야 한다",
    "28": "비주얼 영역 하한을 v216 의 200px 고정으로 되돌린다 — 320×568 에서 로비가 세로로 넘친다. L1s 가 깨져야 한다",
    "29": "퀵아이콘을 72px 세로 열 고정으로 되돌린다(영역 맞춤 끔) — 320×568 에서 열이 '게임 시작'·배너 위로 흘러내린다. L1q 가 깨져야 한다",
    "35": "와이드 미션 패널을 v217 의 \"route side\" / \"chips chips\"(칩 2열 전폭 아래)로 되돌린다 — 칩이 오른쪽 1열이 아니다. K6 가 깨져야 한다",
    "36": "짧은 와이드 창(no-dm)에서 칩을 강제로 켠다 — 1열 4줄(154px)이 패널을 넘쳐 현재 미션을 밀어낸다. L1n 이 깨져야 한다",
    "19": "타자를 프레임 안에서 오른쪽으로 9%W 민다 — 얼굴이 우측 퀵아이콘 열 밑에 들어간다. L6 가 깨져야 한다 (v217 폭 70% → v220 얼굴 기준으로 재조준)",
    "20": "'게임 시작' 버튼을 v216 폭(320px)으로 되돌린다 — 2배가 아니다. K1 이 깨져야 한다",
    "21": "v216 의 햇살 레이어(mix-blend-mode:screen 사각형)를 비주얼 영역에 되살린다 — 키비주얼 위에 반투명 레이어가 생긴다. K3 가 깨져야 한다",
    "22": "현재 미션 배지를 위로, 진행 바를 아래로 벌린다(v216 정렬) — 한 줄 가운데 정렬이 깨진다. K5 가 깨져야 한다",
    "23": "와이드 미션 패널을 v215 ⑬ 1열(h/side/chips/route)로 되돌린다 — 현재 미션과 출루상황이 좌우가 아니다. K6 가 깨져야 한다",
    "24": "콘페티 애니메이션을 끈다 — 조각이 떨어지지 않는다. K4 가 깨져야 한다",
    "25": "배너를 v216 높이(66px)로 되돌린다 — 100px 이 아니다. E4 가 깨져야 한다",
    "10": "710px 상자로 옮긴 뒤에도 body 에 data-bp 토큰을 남겨 둔다 — "
          "조상이 둘이라 와이드 규칙이 계속 먹는다(v215d 개발 중 실제로 밟은 결함). "
          "C1·C2 가 깨져야 한다",
    "4": "주루 다이아몬드를 10px 로 줄인다 — 칸은 그대로인데 내용만 사라진 상태. "
         "M3 가 깨져야 한다(대상을 배지→.lb-stage 로 바꾼 뒤 발화 확인용)",
})

PORT = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8945
#  v218: --kvset=blue 로 두 번째 키비주얼 세트(정사각)를 같은 검출기로 잰다. boot() 가 setKeyVisual() 로 바꾸고 KV0 가 바뀌었는지 센다.
KVSET = next((a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--kvset=')), '')
#  v227 [감사] --kvset 모드는 세트에 따라 달라지는 검사만 돈다(위 docstring). 그 모드에서도 표적 검사가 도는 대조만 여기 둔다 —
#    21·26(K3 키비주얼 레이어 몫) · 30(L5a) · 18(L5b) · 31(L5c) · 19(L6) · 28(L1s) · 29(L1q).
#    나머지(1·3~17·20·22~25·27·32~36)는 평시 실행에서만 울린다 — --kvset 와 같이 켜면 표적이 안 돌아 '침묵(43)' 으로 잘못 읽히므로 먼저 막는다.
KVSET_CONTROLS = {"18", "19", "21", "26", "28", "29", "30", "31"}
#  ⚠ "pc" 는 **엠팍 임베드 실폭**이다 — main_pc.css:225 `.left_cont{width:710px}`.
#    사용자 지시: "PC의 경우 좌우 700px 환경에서 작동할 환경이 높음 … PC는 오히려
#    그보다 작은 뷰포트에서 진행될 공산이 크다." 와이드 2단은 폴더블·패드 쪽이다.
VIEWS = [("phone", 430, 932, 2), ("phone-s", 360, 780, 2), ("embed", 710, 900, 1), ("embed800", 710, 800, 1),
         ("tablet", 1024, 1366, 2),
         ("pc", 1874, 845, 1), ("pcbig", 1920, 1080, 1)]

MAX_W = 1100          # --app-max-w
#  ⚠ v216: 히어로는 **전폭**이고 종횡비를 고정하지 않는다(키비주얼은 크롭 전제). 옛 16/9 핀(M2)은
#    '폭을 높이에서 역산해 가운데 띄우던' v215 모양을 고정하던 것이라 의도가 바뀌면 같이 옮긴다.
#    새 계약: 폭 == 부모(.lb-main / .lb-left-col) 폭, 높이 ∈ [HERO_H_MIN, HERO_H_MAX] (25-v216-keyvisual.css 의 clamp).
#  v216c: .lb-hero 는 상자가 아니라 flex:1 비주얼 **영역**이다(배경은 화면). 폰 932 에서 ≈470, 710×800 에서 ≈300.
HERO_H_MIN, HERO_H_MAX = 200, 560
HERO_AR = 16/9        # (v216 이후 M2 에서는 쓰지 않는다 — C1 의 비율 검사도 폭 기준으로 바꿨다)
AR_TOL = 0.18
FILL_MIN = 0.06       # 카드 안 내용이 최소한 이만큼은 채워야 한다
#  ⚠ 폰 기준값은 **v214 실측**이다. 와이드 수정이 폰을 건드리면 여기서 걸린다.
#  v216: route_w(194) 는 패널이 접히는 설계에서 기준이 못 된다 → 'inner ≥ 160(주루 그림 생존)' 으로.
#  v216c: 단일 열 미션은 **압축 카드**가 설계다(주루 그림·칩·주간보상은 미션 화면). 카드가 보이고 폭이 전폭이면 된다.
PHONE_REF = {"lb": 430, "hero_w": 414, "ms_w": 414, "ms_h_min": 56}
#  짧은 와이드 창 — 수령 버튼이 잘리던 조합(실측 v215b)
SHORT_WIDE = [(820, 600), (1366, 660), (1280, 540)]

MEAS = """()=>{
  const q=s=>document.querySelector(s);
  const B=e=>{ if(!e) return null; const r=e.getBoundingClientRect();
    return {w:Math.round(r.width), h:Math.round(r.height),
            ar:+(r.width/Math.max(1,r.height)).toFixed(2)}; };
  const chips=[...document.querySelectorAll('#s-lobby .lb-chips li')]
    .filter(li=>li.offsetParent!==null)
    .map(li=>{ const n=li.querySelector('.lb-mn'); if(!n) return null;
      return {t:n.textContent.trim(), sw:n.scrollWidth, cw:n.clientWidth}; })
    .filter(Boolean);
  //  주간 보상 칸 — 7칸으로 나뉘는 좁은 열에서 숫자가 칸을 넘지 않는가.
  const wk=[...document.querySelectorAll('#lb-wk-host .wk-cell')]
    .filter(c=>c.offsetParent!==null)
    .map(c=>{ const b=c.querySelector('.wk-rw b'); if(!b) return null;
      return {t:b.textContent.trim(), sw:b.scrollWidth, cw:c.clientWidth}; })
    .filter(Boolean);
  /* v227 [감사] 죽은 측정 삭제 — grid/gridL/gridTop(.lb-grid: v217 메뉴 4버튼 제거, 26-v217-lobby.css 가 display:none)·
     cardTops/nCards(.lb-card: game.html·src 에 없음 → 늘 빈 배열)·bgSizes/bgPos(#s-lobby 배경 크기/위치: v216 배경 크롭 L5 의 잔재)는
     어느 검사도 읽지 않았다. (.lb-hero-sun 수와 .lb-kv-blur/.lb-kv-shade 는 '되살아나면 운다' 가드라 K3 에 남긴다) */
  const heroEl=q('#s-lobby .lb-hero');
  const RR=e=>{ if(!e) return null; const r=e.getBoundingClientRect();
    return {l:Math.round(r.left),t:Math.round(r.top),w:Math.round(r.width),h:Math.round(r.height),r:Math.round(r.right),b:Math.round(r.bottom)}; };
  /* v217 합본 키비주얼 프레임(#lb-kv-frame) — 배경·타자·콘페티가 한 프레임. 로비 폭을 가로로 덮어야 한다. */
  const kvFrame=RR(q('#lb-kv-frame')), lobbyR=RR(q('#s-lobby')), heroR=RR(heroEl), ctaR=RR(q('#s-lobby .lb-cta'));
  const evR=RR(q('#lb-ev')), mainR=RR(q('#s-lobby .lb-main'));
  /* v217e: 하단 네비(고정, 화면 폭 전체 불투명 바) — 프레임은 그 위 끝까지 덮어야 한다 */
  const navEl=q('#global-nav'); const navR=(navEl && getComputedStyle(navEl).display!=='none') ? RR(navEl) : null;
  /* v217e [사용자 지시] "그라데이션/블러 백드롭 등이 일체 없는 메인" — 키비주얼 레이어·로비 바탕·HUD 에서 그러데이션/블러/채움 요소를 센다 */
  const kvEl=q('#lb-kv'); const kvFx=[];
  let kvLayerN=0;   /* v227 [감사] kvFx 앞쪽 kvLayerN 개 = 키비주얼 레이어 몫(#s-lobby/#lb-kv/#lb-kv-frame·그 자손). --kvset 모드의 K3 는 이것만 본다 */
  { const bgi=(e,p)=>(getComputedStyle(e,p||null).backgroundImage||'');
    const cont=(e,p)=>{ const c=getComputedStyle(e,p).content; return c && c!=='none' && c!=='normal'; };
    for(const [e,nm] of [[q('#s-lobby'),'#s-lobby'],[kvEl,'#lb-kv'],[q('#lb-kv-frame'),'#lb-kv-frame']]){
      if(!e) continue;
      if(/gradient/.test(bgi(e))) kvFx.push('gradient:'+nm);
      for(const p of ['::before','::after']) if(cont(e,p) && /gradient/.test(bgi(e,p))) kvFx.push('gradient:'+nm+p);
    }
    if(kvEl){
      for(const e of kvEl.querySelectorAll('*')){ const cs=getComputedStyle(e); if(cs.display==='none') continue;
        const nm=(e.className&&e.className.toString())||e.tagName;
        if(/blur/.test(cs.filter||'') || /blur/.test(cs.backdropFilter||'')) kvFx.push('blur:'+nm);
        if(/gradient/.test(cs.backgroundImage||'')) kvFx.push('gradient:'+nm); }
      if(kvEl.querySelector('.lb-kv-blur,.lb-kv-shade')) kvFx.push('backdrop-element');
    }
    kvLayerN=kvFx.length;
    /* v217h [검토] 그림 **위에 얹힌 판**이 그림으로 번지는 것도 센다 — 부드러운 box-shadow(번짐 > 0), filter 의 blur/부드러운 drop-shadow,
       backdrop-filter, 판 바탕의 그러데이션·반투명. 버튼·알약·진행 바 스킨과 배너 안 ::before(사용자 지시)는 대상이 아니다. */
    const splitTop=s_=>(s_||'').split(/,(?![^(]*[)])/).map(x=>x.trim()).filter(Boolean);
    const pxs=s_=>(s_.match(/-?[0-9.]+px/g)||[]).map(parseFloat);
    const softShadow=bs=>!!bs && bs!=='none' && splitTop(bs).some(p=>!/inset/.test(p) && (pxs(p)[2]||0) > 0.5);
    const softFilter=f=>{ if(!f || f==='none') return false; if(/blur[(]/.test(f)) return true;
      return (f.match(/drop-shadow[(](?:[^()]|[(][^()]*[)])*[)]/g)||[]).some(d=>(pxs(d)[2]||0) > 0.5); };
    const alphaOf=c=>{ const m_=/rgba?[(]([^)]+)[)]/.exec(c||''); if(!m_) return 1; const p_=m_[1].split(',').map(parseFloat); return p_.length>=4 ? p_[3] : 1; };
    for(const [sel,nm,panel] of [['#s-lobby .lb-top','hud',1],['#lb-ev','banner',0],['#lb-ms','mission',1],['#lb-wk-host','weekly',1],['#s-lobby .lb-cta','cta',0],['#global-nav','nav',1]]){
      const e=q(sel); if(!e) continue; const cs=getComputedStyle(e);
      if(cs.display==='none' || (cs.position!=='fixed' && e.offsetParent===null)) continue;
      if(/blur/.test(cs.backdropFilter||'')) kvFx.push('backdrop-blur:'+nm);
      /* v227 [사용자 지시 18차] "상단의 유저 스탯창, 공지, 미션현황 등에 그림자효과가 지나치게 뚜렷하고 좁으며 그라데이션도 없어 어색함. 자연스럽고 은은하게" —
         스테이터스·공지 배너·미션·주간 패널은 이제 **은은하게 번지는 그림자**가 계약이다(menu_hero U13 · A10 이 본다). 여기서는 금지를 걷는다.
         하단 네비·게임 시작(cta)의 번진 그림자 금지와 백드롭 블러·판 그러데이션·반투명 판 금지는 그대로. */
      const _softOk = (nm==='hud' || nm==='banner' || nm==='mission' || nm==='weekly');
      if(!_softOk && softShadow(cs.boxShadow)) kvFx.push('soft-shadow:'+nm);
      if(!_softOk && softFilter(cs.filter)) kvFx.push('soft-filter:'+nm);
      if(panel){ if(/gradient/.test(cs.backgroundImage||'')) kvFx.push('gradient:'+nm);
        const a_=alphaOf(cs.backgroundColor); if(a_>0 && a_<1) kvFx.push('translucent:'+nm+'@'+a_); }
    }
    if(navEl && getComputedStyle(navEl).display!=='none'){ const b_=getComputedStyle(navEl,'::before');
      if(softShadow(b_.boxShadow)) kvFx.push('soft-shadow:nav::before');
      const a_=alphaOf(b_.backgroundColor); if(a_>0 && a_<1) kvFx.push('translucent:nav::before@'+a_); }
    /* (v227 18차: 퀵아이콘 그림의 은은한 drop-shadow 도 계약이 됐다 — 'soft-filter:quick-icon' 금지를 걷었다. 그림을 흐리는 blur() 만 금지) */
    for(const im of document.querySelectorAll('#s-lobby .lb-qk img')){ if(/blur[(]/.test(getComputedStyle(im).filter||'')){ kvFx.push('blur:quick-icon'); break; } }
    for(const sp_ of document.querySelectorAll('#s-lobby .lb-qk > span')){ const a_=alphaOf(getComputedStyle(sp_).backgroundColor);
      if(a_>0 && a_<1){ kvFx.push('translucent:quick-label@'+a_); break; } }
  }
  const hudR=RR(q('#s-lobby .lb-top'));
  const evRow=!!(q('#lb-ev') && q('#lb-ev').parentElement===q('#s-lobby .lb-main') && q('#lb-ev').classList.contains('lb-ev-row'));
  /* v217: 키비주얼 위에 반투명 레이어가 없어야 한다 — mix-blend 요소·햇살 레이어 수 */
  const blend=[...document.querySelectorAll('#s-lobby *')].filter(e=>{ const cs=getComputedStyle(e); return cs.mixBlendMode!=='normal' && cs.display!=='none'; }).length;
  const sunN=document.querySelectorAll('#s-lobby .lb-hero-sun').length;
  /* v217 콘페티: 조각 수와 실제로 도는 애니메이션 이름 */
  const cfAll=[...document.querySelectorAll('#s-lobby .lb-hero-cf i')];
  const cf={ n:cfAll.length, anim:cfAll.filter(i=>/lbCfDrift/.test(getComputedStyle(i).animationName||'')).length };
  /* v217 현재 미션 한 줄 정렬(단일 열) / 와이드 좌·우 배치 */
  const nowAlign={ pill:RR(q('#lb-now .lb-pill')), t:RR(q('#lb-now-t')), pgw:RR(q('#lb-now .lb-pgw')) };
  const wideMs={ now:RR(q('#lb-now')), route:RR(q('#lb-route')), chips:RR(q('#lb-chips')), ms:RR(q('#lb-ms')), stage:RR(q('#lb-stage')),
                 lis:[...document.querySelectorAll('#lb-chips li')].map(RR) };
  const heroParentW = heroEl&&heroEl.parentElement ? Math.round(heroEl.parentElement.getBoundingClientRect().width) : null;
  const heroParentH = heroEl&&heroEl.parentElement ? Math.round(heroEl.parentElement.getBoundingClientRect().height) : null;
  const mainEl=q('#s-lobby .lb-main');
  const cta=q('#s-lobby .lb-cta');
  let ctaReach=null; if(cta){ const r=cta.getBoundingClientRect();
    const el=document.elementFromPoint(r.left+r.width/2, r.top+r.height/2);
    ctaReach=!!(el&&(el===cta||cta.contains(el)||el.closest('.lb-cta'))); }
  const msEl=q('#s-lobby .lb-ms'); const msCs=msEl?getComputedStyle(msEl):null;
  const plEl=q('#s-lobby .lb-hero-pl'); const plR=plEl?plEl.getBoundingClientRect():null;
  /* v217 스프라이트(lobby-kv-batter.webp 1122×1402) 불투명 영역: x 19~1093(1.7%~97.4%), y 44~1364(3.1%~97.3%) — PIL 실측 */
  /* v217e: 아이들 애니메이션(rotate ±.5°)이 외접 상자를 ±7px 흔든다 — 스프라이트는 **레이아웃 상자**(offset*, 변환 무관)를 프레임 기준으로 잰다.
     얼굴 아랫단(턱) = 스프라이트 높이의 40%(PIL 실측 y≈560/1402). */
  const frEl=q('#lb-kv-frame'); const frR=frEl?frEl.getBoundingClientRect():null;
  const sb = (plEl && frR && plEl.offsetParent===frEl) ? {l:frR.left+plEl.offsetLeft, t:frR.top+plEl.offsetTop, w:plEl.offsetWidth, h:plEl.offsetHeight}
           : (plR ? {l:plR.left, t:plR.top, w:plR.width, h:plR.height} : null);
  /* v218: 스프라이트 비율은 세트별 — LB.kvInfo()(KV_SETS) 에서 읽는다. classic = 잉크 x 1.7~97.4% y 3.1~97.3%, 헬멧 17.26%, 턱 39.51%. */
  const KI=(typeof LB!=='undefined'&&LB.kvInfo)?LB.kvInfo():{key:'classic',spInkL:0.017,spInkR:0.974,spInkT:0.031,spInkB:0.973,spHelm:0.1726,spChin:0.3951};
  const sprite = sb ? {l:Math.round(sb.l+sb.w*KI.spInkL), r:Math.round(sb.l+sb.w*KI.spInkR), inkR:Math.round(sb.l+sb.w*KI.spInkR),
                        inkT:Math.round(sb.t+sb.h*KI.spInkT), inkB:Math.round(sb.t+sb.h*KI.spInkB),
                        helmT:Math.round(sb.t+sb.h*KI.spHelm), faceB:Math.round(sb.t+sb.h*KI.spChin),   /* 헬멧 꼭대기·턱 — inkT 는 배트 끝이다 */
                        faceL:Math.round(sb.l+sb.w*(KI.spFaceL||0)), faceR:Math.round(sb.l+sb.w*(KI.spFaceR||1)),   /* v220: 얼굴 x 범위 */
                        sole:Math.round(sb.t+sb.h*KI.spInkB), w:Math.round(sb.w), h:Math.round(sb.h), set:KI.key} : null;
  const quickRects=[...document.querySelectorAll('#s-lobby .lb-qk')].map(b=>{const r=b.getBoundingClientRect(); const im=b.querySelector('img');
    return {l:Math.round(r.left),t:Math.round(r.top),b:Math.round(r.bottom),r:Math.round(r.right), img:im?Math.round(im.getBoundingClientRect().width):null, go:b.getAttribute('data-go')||''};});
  const evEl=q('#lb-ev'), evTrack=q('#lb-ev-track');
  const slides=[...document.querySelectorAll('#lb-ev .lb-ev-slide')];
  const evInfo = evEl ? {
    n: slides.length,
    titles: slides.map(x=>(x.querySelector('.lb-ev-title')||{}).textContent||''),
    grad: slides.map(x=>/gradient/.test(getComputedStyle(x,'::before').backgroundImage||'')),
    bgImg: slides.map(x=>/banner-(open|beta)[.]png|data:image/.test(getComputedStyle(x).backgroundImage||'')),
    h: Math.round(evEl.getBoundingClientRect().height),
    w: Math.round(evEl.getBoundingClientRect().width),
    cw: evEl.clientWidth,   /* 테두리 1px 제외 — 슬라이드는 콘텐츠 박스를 채운다 */
    slideW: slides[0]?Math.round(slides[0].getBoundingClientRect().width):null,
    dotOn: [...document.querySelectorAll('#lb-ev-dots li')].findIndex(d=>d.classList.contains('on')),
    tx0: slides[0]?Math.round(slides[0].getBoundingClientRect().left):null,
    l: Math.round(evEl.getBoundingClientRect().left),
  } : null;
  const quick=[...document.querySelectorAll('#s-lobby .lb-qk')].map(b=>{const r=b.getBoundingClientRect();
    const el=document.elementFromPoint(r.left+r.width/2, r.top+r.height/2);
    return {w:Math.round(r.width),h:Math.round(r.height),reach:!!(el&&(el===b||b.contains(el)))};});
  const route=q('#s-lobby .lb-route');
  /*  ⚠ `.lb-route > *` 의 첫 자식은 **.lb-dm-badge**(absolute)다. 좁은 칸에서는
      `.lb-route.xs` 가 그걸 display:none 으로 감춘다 — 그러면 높이 0 이라
      "내용이 0%" 라는 오탐이 뜬다(실측 1874×845). 반대로 배지가 보이면
      배지 23px 만으로 하한 6% 를 넘겨 **다이아몬드가 사라져도 통과**한다.
      재는 것은 주루 그림(.lb-stage) 이어야 한다. */
  const dia=q('#s-lobby .lb-route .lb-stage');
  return { vw:innerWidth, vh:innerHeight, chips, wk,
    heroParentW, heroParentH, ctaReach, ev:evInfo, quick,
    sprite, quickRects, kvset:(q('#lb-kv')?q('#lb-kv').getAttribute('data-kvset'):null),
    kvFrame, lobbyR, heroR, ctaR, blend, sunN, cf, nowAlign, wideMs, evR, mainR, evRow, navR, kvFx, kvLayerFx:kvFx.slice(0,kvLayerN), hudR,
    mainOverflow: mainEl? (mainEl.scrollHeight-mainEl.clientHeight) : null,
    noDm: msEl? msEl.classList.contains('no-dm') : null,
    msInner: msEl? Math.round(msEl.clientHeight-parseFloat(msCs.paddingTop)-parseFloat(msCs.paddingBottom)) : null,
    heroL: (()=>{const e=q('#s-lobby .lb-hero');
                 return e?Math.round(e.getBoundingClientRect().left):null;})(),
    lb:B(q('#s-lobby .lb')), hero:B(q('#s-lobby .lb-hero')),
    ms:B(q('#s-lobby .lb-ms')), route:B(route), side:B(q('#s-lobby .lb-side')),
    xp:B(q('#s-lobby .lb-xpw')),
    routeFill: (route&&dia) ? +(dia.getBoundingClientRect().height /
                 Math.max(1,route.getBoundingClientRect().height)).toFixed(3) : null }; }"""

SCREEN_W = """()=>{ const el=document.querySelector('.scr.on');
  if(!el) return null;
  const k=[...el.children].filter(c=>c.offsetParent!==null)
    .map(c=>({cls:(c.className||'').slice(0,30), w:Math.round(c.getBoundingClientRect().width)}));
  return {id:el.id, kids:k}; }"""


#  ⚠ 위 VIEWS 루프는 뷰포트마다 **새 컨텍스트**를 연다 — 리사이즈 경로를 한 번도 밟지 않는다.
#    사용자가 본 결함(주간 보상이 미션 현황 **위**)은 '와이드 → 좁게 → 다시 와이드' 에서만
#    났고, 한 번 그렇게 되면 **새로고침 전까지 회복되지 않는 흡수 상태**였다.
#    그래서 M1~M7 이 전부 통과하는데 납품본은 뒤집혀 있었다. 왕복을 재는 구간을 따로 둔다.
RMEAS = """()=>{
  const q=s=>document.querySelector(s);
  const col=document.getElementById('lb-side-col');
  const main=q('#s-lobby .lb-main');
  const ms=document.getElementById('lb-ms');
  const host=document.getElementById('lb-wk-host');
  const wk=document.getElementById('lb-wk');
  const btn=document.querySelector('#lbwk-wk-btn');
  const hero=q('#s-lobby .lb-hero');
  const R=e=>e?{t:Math.round(e.getBoundingClientRect().top),
                b:Math.round(e.getBoundingClientRect().bottom)}:null;
  const vis=e=>!!(e&&e.offsetParent!==null);
  const cs=ms?getComputedStyle(ms):null;
  let reach=null;
  if(btn){ const r=btn.getBoundingClientRect();
    const el=document.elementFromPoint(r.left+r.width/2, r.top+r.height/2);
    reach = !!(el && (el===btn || btn.contains(el) || el.closest('#lbwk-wk-btn'))); }
  return {
    side: col?[...col.children].map(c=>c.id||('.'+c.className.split(' ')[0])):null,
    main: main?[...main.children].map(c=>c.id||('.'+c.className.split(' ')[0])):null,
    ms:R(ms), host:R(host), hero:R(hero), btn:R(btn), btnReach:reach,
    mainB: main?Math.round(main.getBoundingClientRect().bottom):null,
    wkVis:vis(wk), hostVis:vis(host),
    inner: ms? Math.round(ms.clientHeight-parseFloat(cs.paddingTop)-parseFloat(cs.paddingBottom)):null};}"""


#  ⚠ v215d: 엠팍은 게임을 `<div class="left_cont">`(710px) 안에 넣는다. iframe 이면
#    그 안의 뷰포트가 710 이라 미디어쿼리가 맞지만, **마크업을 그대로 심으면**
#    뷰포트는 1920 이다. 그래서 판정을 컨테이너 폭으로 바꿨다(src/00-layout-width.js).
#    여기서 그 인라인 임베드를 흉내 내어 레이아웃이 실제 710 뷰포트와 같은지 본다.
WRAP710 = """()=>{
  const box=document.createElement('div');
  box.className='left_cont';
  box.style.cssText='width:710px;margin:0 auto;position:relative';
  document.body.appendChild(box);
  [...document.querySelectorAll('.scr, #global-nav')].forEach(e=>box.appendChild(e));
  if(window.LayoutW) LayoutW.sync();
  if(typeof LB!=='undefined' && LB.render) LB.render();   /* v218: `const LB` 는 window 속성이 아니다 — window.LB 는 늘 undefined 였다 */
  return true;}"""

CMEAS = """()=>{
  const host=document.querySelector('.left_cont')||document.body;
  const hero=document.querySelector('#s-lobby .lb-hero');
  const hr=hero?hero.getBoundingClientRect():null;
  return {hostW:host.clientWidth, bp:host.getAttribute('data-bp'),
          dw:host.getAttribute('data-w'),
          tokenEls:[...document.querySelectorAll('[data-bp]')]
            .map(e=>e.id||('.'+(e.className||'').toString().split(' ')[0])||e.tagName),
          twoCol:!!document.getElementById('lb-side-col'),
          heroAr: hr?+(hr.width/Math.max(1,hr.height)).toFixed(2):null,
          heroW: hr?Math.round(hr.width):null,
          lbW: (()=>{const e=document.querySelector('#s-lobby .lb');
                     return e?Math.round(e.getBoundingClientRect().width):null;})()};}"""


def main():
    fails, notes = [], []
    #  v227 [감사] 표본 0 으로 건너뛴 검사(M3 no-dm · M6 칩 비표시 · M7 주간 보상 비표시)는 notes(✅)에 넣어 통과 수에 셌다 —
    #    좁은 4뷰에서 매번 12건이 '통과' 로 찍혔다. 이제 따로 모아 ⏭ 로 찍고 통과 수에 넣지 않는다(규칙 "0 samples = SKIP").
    #    건너뜀 라벨에는 검사 토큰(M3/M6/M7)을 쓰지 않는다 — expects 는 부분 문자열이라 토큰이 섞이면 대조 판정이 흐려진다(v222 대조 라벨 규칙).
    skips = []

    if NEG.on and KVSET and NEG.m not in KVSET_CONTROLS:
        print(f"[MENU_NEGCTRL={NEG.m}] 이 대조의 표적 검사는 --kvset 모드에서 돌지 않는다(v227 [감사] — 세트 무관 항목은 평시 실행만). "
              f"평시로 돌려라: python verify/menu_layout.py  (--kvset 에서 도는 대조: {', '.join(sorted(KVSET_CONTROLS, key=int))})")
        return 2

    def ck(name, good, detail=""):
        (notes if good else fails).append(name + ("" if good else f" — {detail}"))

    srv = serve(str(ROOT), PORT)
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=find_chrome(),
                                    args=["--no-sandbox", "--disable-gpu"])
            for vname, vw, vh, dsf in VIEWS:
                ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf)
                pg = ctx.new_page()
                errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load")
                pg.wait_for_timeout(2500)
                pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
                pg.evaluate(SETUP)
                if KVSET:   # v218: 두 번째 키비주얼 세트 — 저장만 해 두면 로비 render 가 적용한다(KV0 가 확인)
                    pg.evaluate("(k)=>{ if(typeof setKeyVisual==='function') setKeyVisual(k); }", KVSET)
                if NEG.is_("1"):
                    NEG.expects("M1")
                    pg.evaluate("()=>document.documentElement.style.setProperty('--app-max-w','100000px')")
                if NEG.is_("12"):
                    NEG.expects("M2")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-hero{width:60%!important;height:auto!important;aspect-ratio:16/9!important;margin:0 auto!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("13"):
                    NEG.expects("L1 로비가")   # v217h [검토] "L1" 은 "L1s"·"L1q"·"L1w" 의 부분문자열이다 — 엉뚱한 실패로 '발화' 가 찍힐 수 있었다
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-hero{min-height:640px!important}';   /* v216c: 영역 하한을 키워 세로 예산을 넘긴다 */
                        document.head.appendChild(st);}""")
                if NEG.is_("14"):
                    NEG.expects("L3")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-quick{flex-direction:row!important}';   /* v217: 퀵아이콘 열을 가로로 */
                        document.head.appendChild(st);}""")
                if NEG.is_("20"):
                    NEG.expects("K1")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-cta{width:320px!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("21"):
                    NEG.expects("K3")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-hero-sun{display:block;position:absolute;inset:0;background:radial-gradient(circle at 90% 0,rgba(255,240,190,.6),rgba(255,240,190,0) 60%);mix-blend-mode:screen;pointer-events:none}';
                        document.head.appendChild(st);
                        const sp=document.createElement('span'); sp.className='lb-hero-sun'; document.querySelector('#s-lobby .lb-hero').appendChild(sp);}""")
                if NEG.is_("26"):
                    NEG.expects("K3")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-kv::after{content:"";position:absolute;left:0;right:0;bottom:0;height:45%;background:linear-gradient(180deg,rgba(3,10,28,0),rgba(3,10,28,.9))}';
                        document.head.appendChild(st);}""")
                if NEG.is_("27"):
                    NEG.expects("K3")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-top{backdrop-filter:blur(6px)!important;-webkit-backdrop-filter:blur(6px)!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("22"):
                    NEG.expects("K5")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#lb-now .lb-pill{align-self:flex-start!important;margin-bottom:24px!important} #lb-now .lb-pgw{margin-top:18px!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("23"):
                    NEG.expects("K6")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='@media (min-width:820px){#s-lobby .lb-ms{grid-template-columns:minmax(0,1fr)!important;grid-template-areas:"h" "side" "chips" "route"!important;grid-template-rows:auto auto auto minmax(0,1fr)!important}}';
                        document.head.appendChild(st);}""")
                if NEG.is_("24"):
                    NEG.expects("K4")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-hero-cf i{animation:none!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("25"):
                    NEG.expects("E4")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-ev{height:66px!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("15"):
                    NEG.expects("L2")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-cta{visibility:hidden!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("30"):
                    NEG.expects("L5a")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#lb-kv{--kv-l:3px!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("31"):
                    NEG.expects("L5c")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-cta{transform:translateY(-220px)!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("32"):
                    NEG.expects("K3")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#global-nav::before{box-shadow:0 -12px 26px rgba(0,11,30,.22)!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("33"):
                    NEG.expects("K3")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-top{background:linear-gradient(180deg, rgba(10,30,70,.78), rgba(6,20,48,.70))!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("35"):
                    NEG.expects("K6 와이드")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='@media (min-width:820px){#s-lobby .lb-ms{grid-template-areas:"h h" "route side" "chips chips"!important;grid-template-rows:auto minmax(0,1fr) auto!important} #s-lobby .lb-ms .lb-chips{grid-template-columns:repeat(2,minmax(0,1fr))!important}}';
                        document.head.appendChild(st);}""")
                if NEG.is_("18"):
                    NEG.expects("L5b")
                    #  v217: 프레임 위치는 JS 가 인라인 변수(--kv-t)로 쓴다 — 스타일시트의 !important 가 인라인을 이긴다.
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#lb-kv{--kv-t:-400px!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("19"):
                    NEG.expects("L6")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-hero-pl{left:12%!important}';   /* v220: 타자를 프레임 안에서 오른쪽으로 9%W 밀어 얼굴을 퀵아이콘 열 밑에 둔다(v217 의 폭 70% 는 얼굴 기준 L6 에 안 걸린다) */
                        document.head.appendChild(st);}""")
                if NEG.is_("16"):
                    NEG.expects("E3")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-ev-slide::before{background:none!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("17"):
                    NEG.expects("E2")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-ev-slide{transform:none!important}';   /* v216e: 슬라이드가 각자 움직인다 — 트랙 고정은 낡은 대조 */
                        document.head.appendChild(st);}""")
                if NEG.is_("11"):
                    NEG.expects("M8")
                    #  v216: 히어로·메뉴가 둘 다 전폭이 되자 '폭 제한 제거' 주입은 아무것도 바꾸지 않았다(죽은 대조).
                    #  메뉴만 60% 로 좁혀 히어로와 어긋나게 한다.
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-ev{width:60%!important;margin:0 auto!important}';   /* v217: 메뉴 줄 → 배너 */
                        document.head.appendChild(st);}""")
                if NEG.is_("5"):
                    NEG.expects("M7")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#lb-wk-host .wk-rw b{font-size:20px!important;letter-spacing:.1em!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("4"):
                    NEG.expects("M3")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-route .lb-stage{width:10px!important;height:10px!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("3"):
                    NEG.expects("M6")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='@media (min-width:820px){#s-lobby .lb-ms{'
                          +'grid-template-columns:minmax(0,1fr) minmax(0,1fr)!important;'
                          +'grid-template-areas:"h h" "route side" "route chips"!important}}';
                        document.head.appendChild(st);}""")
                pg.evaluate("()=>goScreen('lobby')")
                pg.wait_for_timeout(1100)
                m = pg.evaluate(MEAS)

                # ══ 세트에 따라 달라지는 검사(평시·--kvset 공통): KV0 · L5a · L5b · L5c · L6 (+ --kvset 에서는 K3 키비주얼 몫) ══
                #  v227 [감사] --kvset 모드가 평시와 같은 로비를 한 번 더 재며 화면 순회·리사이즈·임베드 대기(~60 s)를 되풀이했다.
                #    세트가 바꾸는 것은 #lb-kv(absolute·inset:0·pointer-events:none) 안의 그림뿐이라 그 몫만 여기서 먼저 재고,
                #    --kvset 이면 아래 '평시 전용' 으로 내려가지 않는다(continue).
                # ── L5 합본 키비주얼이 로비를 통째로 덮는다 ────────────────
                #  [이력] v216: 배경 125% 크롭 + 발이 지면선 위 → v217: 합본 프레임 위치(머리·발) → v217b: 블러 백드롭 + 이음새.
                #  v217 [사용자 지시] "배경과 캐릭터를 합쳐 합본의 형태" — 배경·타자가 한 프레임(#lb-kv-frame)에 있어 지면 정합은 자동이다.
                #  v217e [사용자 지시 ③] 채움용 레이어가 없으므로 **프레임이 로비를 통째로 덮어야** 한다:
                #    ⓐ 좌·우·위는 로비 끝까지, 아래는 하단 네비(화면 폭 전체 불투명 바) 위 끝까지 — 1px 도 비지 않는다.
                #    ⓑ 타자 머리는 비주얼 영역 상단 25% 안(HUD 뒤로 숨지 않는다)
                #    ⓒ 얼굴 아랫단(턱)은 '게임 시작' 버튼 위 — 얼굴이 버튼에 가리지 않는다. (다리는 버튼·배너 뒤로 들어가는 것이 설계다.)
                kvf = m.get("kvFrame") or {}; lob = m.get("lobbyR") or {}; her = m.get("heroR") or {}; ctr = m.get("ctaR") or {}
                nvr = m.get("navR") or {}; hdr = m.get("hudR") or {}
                sp = m.get("sprite") or {}
                helm = sp.get("helmT"); face_b = sp.get("faceB")
                nav_top = nvr.get("t") if nvr else lob.get("b")
                #  v217h [검토] 한 ck 에 cover∧머리∧턱을 묶으면 대조 18(−400px)이 머리 절만으로도 울려 **cover 절이 죽어도 초록**이 된다.
                #  셋으로 나누고 대조도 따로 둔다: 30(가로 3px) → L5a · 18(−400px) → L5b · 31(버튼 끌어올림) → L5c.
                cover = (bool(kvf) and bool(lob) and nav_top is not None
                         and kvf["l"] <= lob["l"] and kvf["r"] >= lob["r"] and kvf["t"] <= lob["t"] and kvf["b"] >= nav_top)
                ck(f"[{vname}] KV0 키비주얼 세트 = {KVSET or 'classic'}(data-kvset)", m.get("kvset") == (KVSET or 'classic'),
                   f"data-kvset {m.get('kvset')!r} / 스프라이트 세트 {sp.get('set')!r}")
                ck(f"[{vname}] L5a 합본 키비주얼이 로비를 통째로 덮는다(좌·우·위 끝, 아래는 네비 위까지)", cover,
                   f"프레임 {kvf} / 로비 {lob} / 네비 top {nav_top}")
                #  헬멧 꼭대기(스프라이트 높이의 17.3%) — 0.031 은 배트 끝이라 '머리' 가 아니었다(검토).
                helm_ok = (helm is not None and bool(her) and bool(hdr)
                           and helm >= hdr["b"] - 4 and helm <= her["t"] + her["h"] * 0.5)
                ck(f"[{vname}] L5b 헬멧이 HUD 아래·비주얼 영역 위쪽 절반에 있다", helm_ok,
                   f"헬멧 꼭대기 y {helm} / HUD bottom {hdr.get('b')} / 영역 {her.get('t')}+{her.get('h')}")
                face_ok = face_b is not None and bool(ctr) and face_b <= ctr["t"] + 6
                ck(f"[{vname}] L5c 얼굴(턱)이 '게임 시작' 버튼 위에 있다", face_ok,
                   f"턱 y {face_b} / CTA top {ctr.get('t')}")
                if vw < 820:
                    # ── L6 타자가 퀵아이콘 열을 관통하지 않는다(세로로 겹치는 아이콘만 본다) ──
                    #  v216 은 x 만 봤다 — 아이콘이 타자보다 훨씬 위·아래면 겹침이 아니다. 잉크 상자와 세로로 겹치는 아이콘만 잰다.
                    #  v220 [사용자 지시] "모바일은 더 가운데로" — 몸통(배트·챙 끝)이 아이콘 열에 걸치는 건 허용, **얼굴**만 아이콘 뒤에 숨지 않으면 된다.
                    _ft = (sp.get("helmT") or 0) + ((sp.get("faceB") or 0) - (sp.get("helmT") or 0)) * 0.45   # 눈~턱
                    qr = [q for q in (m.get("quickRects") or []) if sp.get("helmT") is not None and q["b"] >= _ft and q["t"] <= sp["faceB"]]
                    ck(f"[{vname}] L6 타자의 얼굴이 퀵아이콘 뒤에 숨지 않는다",
                       sp.get("faceR") is not None and all(sp["faceR"] <= q["l"] + 4 or sp["faceL"] >= q["r"] - 4 for q in qr),
                       f"얼굴 x {sp.get('faceL')}~{sp.get('faceR')} / 겹치는 퀵 좌단 {[q['l'] for q in qr]}")
                if KVSET:
                    # ── K3(키비주얼 레이어 몫) ── 아래 평시 K3 의 앞 절만: mix-blend 0 · 햇살 0 · #s-lobby/#lb-kv/#lb-kv-frame(+자손)의
                    #    그러데이션·블러·채움 요소 0. 판(HUD·배너·미션·주간·네비·CTA)의 그림자·바탕 절은 세트와 무관해 평시 실행이 본다(대조 27·32·33).
                    ck(f"[{vname}] K3 키비주얼 레이어에 그러데이션·블러·반투명 레이어 없음(mix-blend 0 · 햇살 0 · #lb-kv 효과 0)",
                       m.get("blend") == 0 and m.get("sunN") == 0 and not (m.get("kvLayerFx") or []),
                       f"mix-blend 요소 {m.get('blend')} / .lb-hero-sun {m.get('sunN')} / 효과 {m.get('kvLayerFx')}")
                    ck(f"[{vname}] JS 오류 0", not errs, str(errs[:2]))
                    ctx.close()
                    continue

                # ══ 이하 평시 전용(세트와 무관) ══════════════════════════════
                # ── M1 폭 ───────────────────────────────────────────────
                lbw = (m.get("lb") or {}).get("w", 0)
                ck(f"[{vname}] M1 로비 폭이 상한 안", lbw <= min(vw, MAX_W) + 2,
                   f"{lbw} (뷰포트 {vw}, 상한 {MAX_W})")

                # ── M2 히어로 비율 ──────────────────────────────────────
                hw_ = (m.get("hero") or {}).get("w", 0); hh_ = (m.get("hero") or {}).get("h", 0)
                #  v216: 전폭(부모 폭과 같다) + 높이 밴드. 사용자 보고 "히어로가 밑이랑 좌우폭이 달라" 가 이 핀이다.
                #  v216c: 비주얼은 flex:1 **영역**이라 상한은 숫자가 아니라 부모(.lb-main) 높이다(1024×1366 에서 914px 가 설계).
                ck(f"[{vname}] M2 히어로가 전폭이고 높이가 예산 안",
                   m.get("heroParentW") and abs(hw_ - m["heroParentW"]) <= 2
                   and HERO_H_MIN - 2 <= hh_ <= (m.get("heroParentH") or 0) + 2,
                   f"히어로 {hw_}x{hh_} / 부모 {m.get('heroParentW')}x{m.get('heroParentH')} / 하한 {HERO_H_MIN}")

                # ── M3 카드 여백 ────────────────────────────────────────
                fill = m.get("routeFill")
                if m.get("noDm"):
                    skips.append(f"[{vname}] 주루 카드 여백 — 미션 패널 압축(no-dm), 주루 그림 비표시")
                    fill = None
                elif fill is None:
                    #  v227 [감사] 압축 카드가 아닌데 주루 그림을 못 쟀으면 예전에는 아무것도 안 찍고 지나갔다(검사가 조용히 사라짐) — 건너뜀으로 드러낸다.
                    skips.append(f"[{vname}] 주루 카드 여백 — .lb-route/.lb-stage 측정 불가(no-dm 아님)")
                if fill is not None:
                    ck(f"[{vname}] M3 주루 카드가 과하게 비지 않는다", fill >= FILL_MIN,
                       f"내용이 칸의 {fill*100:.1f}% (하한 {FILL_MIN*100:.0f}%)")

                # ── M4 헤더·본문 폭 정합 ────────────────────────────────
                #  v223 [사용자 지시] "메뉴 상단 배경 위에 별도 GNB를 두지 말 것." — 덱·도감·굿즈샵·기록실은 상단 바(.hd)가 없어졌다.
                #    그 화면들의 '위쪽 폭'은 menu_hero H1(상단 배경이 본문 기둥의 끝에서 끝)이 맡는다. M4 는 상단 바가 남은 두 화면만 본다.
                #  v227 [감사] 그 네 화면의 '.hd 없음'(옛 M4n, 뷰 7 × 화면 4 × 350 ms ≈ 10 s)은 걷었다 — menu_hero H3 이 같은 것을
                #    (.hd 0 · 컨테이너가 화면 맨 위 · 상단 배경이 첫 자식) col/shop/records/deck/gacha × phone-s/embed/pc 에서 보고 대조 'gnb' 로 발화를 증명한다.
                #    .hd 는 정적 마크업(s-mission/s-mail/s-leaderboard 에만 있고 src 가 만들지 않는다)이라 뷰포트에 따라 달라질 수 없다.
                for s in ("mission", "leaderboard"):
                    pg.evaluate("(s)=>goScreen(s)", s)
                    pg.wait_for_timeout(500)
                    d = pg.evaluate(SCREEN_W)
                    ws = [k["w"] for k in (d or {}).get("kids", [])]
                    if len(ws) >= 2:
                        ck(f"[{vname}] M4 {s} 헤더·본문 폭 정합",
                           abs(ws[0] - ws[1]) <= 2 and ws[0] <= min(vw, MAX_W) + 2,
                           f"{ws} (뷰포트 {vw}, 상한 {MAX_W})")
                    else:
                        ck(f"[{vname}] M4 {s} 헤더·본문 폭 정합", False, f"자식 {len(ws)}개 — 헤더나 본문이 없다(표본 0)")

                # ── M6 칩 라벨이 잘리지 않는다 ──────────────────────────
                #  칩은 패널 inner>=300 일 때만 뜬다(03-ui.js decide()).
                #  안 뜨는 폭에서는 **표본 0 → SKIP**, PASS 가 아니다(규칙 "0 samples = SKIP").
                chips = m.get("chips") or []
                if chips:
                    cut = [c for c in chips if c["sw"] > c["cw"] + 1]
                    ck(f"[{vname}] M6 미션 칩 라벨이 잘리지 않는다", not cut,
                       "잘림 " + ", ".join(f"{c['t']}({c['cw']}<{c['sw']})" for c in cut[:4]))
                else:
                    skips.append(f"[{vname}] 미션 칩 라벨 — 칩 비표시")

                # ── M8 히어로와 메뉴 2열의 폭·좌표가 같다 ───────────────
                #  [사용자 지시] "히어로 폭만큼 버튼 2열을 합친 폭을 맞출 것".
                #  ⚠ 폭 식을 두 곳에 적으면 한쪽만 고쳐져 어긋난다 — 화면으로 확인한다.
                #  v217: 메뉴 줄은 없어졌다 — 히어로 아래 가로 줄은 **배너**다. 같은 의도(전폭·같은 x)를 배너로 잰다.
                hw = (m.get("hero") or {}).get("w")
                evr = m.get("ev") or {}
                gw = evr.get("w"); gl = evr.get("l")
                if vw < 820 or not m.get("evRow"):
                    ck(f"[{vname}] M8 히어로와 배너의 폭·좌표가 같다",
                       hw is not None and gw is not None and abs(hw - gw) <= 1
                       and gl is not None and abs(m.get("heroL") - gl) <= 1,
                       f"히어로 x={m.get('heroL')} w={hw} / 배너 x={gl} w={gw}")
                else:
                    #  v217b [사용자 지시] "PC에서 공지/메뉴 배너는 화면 가운데로" — 두 열 아래 한 줄, 로비 본문 가운데.
                    evr = m.get("evR") or {}; mr = m.get("mainR") or {}
                    ck(f"[{vname}] E5 와이드 배너가 두 열 아래 화면 가운데",
                       bool(evr) and bool(mr) and abs((evr["l"] + evr["r"]) / 2 - (mr["l"] + mr["r"]) / 2) <= 2
                       and evr["t"] >= mr["t"] + 100,
                       f"배너 {evr} / 본문 {mr}")

                # ── L1 세로 예산: .lb-main 이 넘치지 않는다(네비 뒤로 잘리지 않는다) ──
                #  v216 의 핵심 제약. 1안 비율(56%)은 어느 뷰포트에서도 미션 패널과 양립하지 못했다.
                ck(f"[{vname}] L1 로비가 세로로 넘치지 않는다",
                   m.get("mainOverflow") is not None and m["mainOverflow"] <= 1,
                   f".lb-main scrollHeight−clientHeight = {m.get('mainOverflow')}")
                # ── L2 '경기 시작' 버튼에 닿는다 ────────────────────────
                ck(f"[{vname}] L2 '경기 시작' 버튼에 닿는다", bool(m.get("ctaReach")),
                   f"elementFromPoint → {m.get('ctaReach')}")
                # ── L3 메뉴 네 버튼이 한 줄 ────────────────────────────
                #  v217 [사용자 지시] "상단 구석의 미션과 보상 버튼을 카드뽑기와 우편함, 리더보드로 대체 … 아이콘 크기를 좌우 60px".
                qr3 = m.get("quickRects") or []
                ck(f"[{vname}] L3 퀵아이콘 3개(카드뽑기·우편함·리더보드)가 한 열, 아이콘 60px 이상",
                   len(qr3) == 3 and [q["go"] for q in qr3] == ["gacha", "mail", "leaderboard"]
                   and len(set(q["l"] for q in qr3)) == 1 and all(q["t"] > qr3[i-1]["b"] - 2 for i, q in enumerate(qr3) if i)
                   and all(q["img"] is not None and q["img"] >= 60 for q in qr3),   # v217b: 상자 78px(잉크 ≈60)
                   f"{[(q['go'], q['l'], q['t'], q['img']) for q in qr3]}")
                # ── K1 '게임 시작' 버튼이 2배(폭 상한 640, 폰은 전폭) ──
                #  [사용자 지시] "게임시작 버튼 크기를 가로 세로 2배 키울 것" — v216 상한 320 → 640. 높이는 비율 고정이라 같이 2배.
                ctaR = m.get("ctaR") or {}
                ck(f"[{vname}] K1 '게임 시작' 버튼이 2배(폭 ≥ min(열 폭, 640))",
                   ctaR.get("w") is not None and ctaR["w"] >= min(m.get("heroParentW") or 0, 640) - 2,
                   f"CTA {ctaR.get('w')}x{ctaR.get('h')} / 열 폭 {m.get('heroParentW')}")
                # ── K3 키비주얼 위에 반투명 레이어가 없다 ─────────────
                #  [사용자 지시] "배경에 반투명 레이어가 보이며 여기에 미션과 보상 버튼이 잘림. 레이어를 없앨 것."
                #  v216 의 범인은 mix-blend-mode:screen 햇살 사각형(.lb-hero-sun). 로비 안에 blend 요소·햇살 레이어가 0 이어야 한다.
                #  v217e [사용자 지시] "그라데이션/블러 백드롭 등이 일체 없는 메인을 원한다." — 키비주얼 레이어·로비 바탕의 그러데이션,
                #  블러(filter/backdrop-filter), 채움용 요소(.lb-kv-blur/.lb-kv-shade), HUD 의 backdrop blur 도 0 이어야 한다.
                ck(f"[{vname}] K3 키비주얼에 그러데이션·블러·반투명 레이어 없음(mix-blend 0 · 햇살 0 · 그러데이션/블러 0)",
                   m.get("blend") == 0 and m.get("sunN") == 0 and not (m.get("kvFx") or []),
                   f"mix-blend 요소 {m.get('blend')} / .lb-hero-sun {m.get('sunN')} / 효과 {m.get('kvFx')}")
                # ── K4 콘페티가 프레임 안에서 돈다 ─────────────────────
                cfm = m.get("cf") or {}
                ck(f"[{vname}] K4 콘페티 조각이 프레임 안에서 흩날린다(≥24개, 전부 애니메이션)",
                   (cfm.get("n") or 0) >= 24 and cfm.get("anim") == cfm.get("n"),
                   f"조각 {cfm.get('n')} / 도는 것 {cfm.get('anim')}")
                # ── L4 (단일 열) 히어로 폭 == 미션 패널 폭 — 사용자 보고 그 자체 ──
                if vw < 820:
                    ck(f"[{vname}] L4 히어로 폭 == 미션 패널 폭",
                       (m.get("hero") or {}).get("w") == (m.get("ms") or {}).get("w"),
                       f"히어로 {(m.get('hero') or {}).get('w')} / 미션 {(m.get('ms') or {}).get('w')}")

                #  (KV0·L5a·L5b·L5c·L6 는 v227 [감사] 에서 MEAS 바로 뒤 '세트에 따라 달라지는 검사' 로 올렸다 — 같은 측정값 m, 대기 0)
                if vw < 820:
                    # ── K5 현재 미션 한 줄 정렬(배지·이름·진행 바의 세로 중심 일치) ──
                    #  [사용자 보고] "칸 안에 현재미션 배지가 너무 위에 있고, 1/4달성과 진행 바는 너무 아래에 있는 등"
                    na = m.get("nowAlign") or {}
                    def cy(r): return (r["t"] + r["b"]) / 2 if r else None
                    cyp, cyt, cyg = cy(na.get("pill")), cy(na.get("t")), cy(na.get("pgw"))
                    ck(f"[{vname}] K5 현재 미션 배지·이름·진행 바가 한 줄 가운데(세로 중심 ±3px)",
                       None not in (cyp, cyt, cyg) and abs(cyp - cyt) <= 3 and abs(cyg - cyt) <= 3,
                       f"배지 {cyp} / 이름 {cyt} / 진행 {cyg}")
                else:
                    # ── K6 와이드: 왼쪽 현재 미션 · 오른쪽 출루상황 · 아래 칩 전폭 ──
                    #  [사용자 지시] "PC에서는 좌측에 현재미션, 우측에는 출루상황을 띄울 것"
                    wm = m.get("wideMs") or {}
                    now, rt, ch, msr = wm.get("now"), wm.get("route"), wm.get("chips"), wm.get("ms")
                    #  v217b [사용자 지시] "데일리미션과 현재미션 위치 바꾸고" — 출루상황(좌)·현재 미션(우). 현재 미션은 내용 높이(마름모보다 낮다).
                    #  v219 [사용자 지시] "2x2 미션 목록은 우측으로 옮기고 1열 종대로 … 출루상황표를 키워 세로를 늘려도 됨 … 전체 칸 크기는 유지"
                    #    → 출루상황(좌, 두 줄에 걸침) · 현재 미션(우 위) · 칩 4개 1열 종대(우 아래). 칩이 보일 때만(clOn) 칩 절을 본다.
                    lis = [x for x in (wm.get("lis") or []) if x and x["w"] > 0]
                    chips_on = bool(ch) and ch["w"] > 0 and len(lis) == 4
                    one_col = chips_on and all(abs(x["l"] - lis[0]["l"]) <= 1 and x["w"] >= ch["w"] - 2 for x in lis) \
                              and all(lis[i+1]["t"] >= lis[i]["b"] - 1 for i in range(3))
                    ck(f"[{vname}] K6 와이드 미션 패널: 출루상황(좌)·현재 미션(우 위)·칩 1열 종대(우 아래), 마름모가 두 줄에 걸친다, 패널 ≤360px",
                       all((now, rt, msr)) and now["l"] >= rt["r"] - 1 and now["t"] >= rt["t"] - 2 and msr["h"] <= 361
                       and (not chips_on or (one_col and ch["l"] >= rt["r"] - 1 and ch["t"] >= now["b"] - 2 and rt["b"] >= ch["b"] - 2)),
                       f"현재 {now} / 출루 {rt} / 칩 {ch} / 칸들 {[(x['l'],x['t'],x['w'],x['h']) for x in lis]} / 패널 {msr}")
                    stg = wm.get("stage")
                    #  v218 기준 146(1248+)·133(1024) → 커졌는지: 1100 미만은 145, 그 위는 160(실측 152 / 167).
                    _k6b = 145 if vw < 1100 else 160
                    ck(f"[{vname}] K6b 마름모가 오른쪽 열 높이를 쓴다(stage ≥ {_k6b}px, v218 146/133)",
                       bool(stg) and stg["w"] >= _k6b and stg["h"] >= _k6b, f"stage {stg}")

                # ── E1~E3 이벤트/공지 캐러셀 ────────────────────────────
                #  [사용자 지시] 배너 2장, 텍스트 '콜업나인 오픈!' / '베타 시즌 안내', 좌우 스와이프, 반투명 검정 그러데이션.
                ev = m.get("ev")
                ck(f"[{vname}] E1 배너 두 장과 지시한 문구",
                   bool(ev) and ev["n"] == 2 and ev["titles"] == ["콜업나인 오픈!", "베타 시즌 안내"]
                   and all(ev["bgImg"]),
                   f"{ev and ev.get('titles')} / 배경 {ev and ev.get('bgImg')}")
                ck(f"[{vname}] E3 글자 아래 반투명 검정 그러데이션",
                   bool(ev) and all(ev["grad"]), f"{ev and ev.get('grad')}")
                ck(f"[{vname}] E4 배너가 전폭이고 슬라이드가 폭을 꽉 채운다",
                   bool(ev) and ev["w"] >= (m.get("heroParentW") or 0) - 2 and abs(ev["slideW"] - ev["cw"]) <= 1
                   and 98 <= ev["h"] <= 102,   # v217 [사용자 지시] "공지 배너는 세로높이를 100px"
                   f"배너 {ev and ev.get('w')}x{ev and ev.get('h')} 슬라이드 {ev and ev.get('slideW')}")
                #  E2 — 넘기면 실제로 움직인다(화면 좌표). 두 번째로 보냈다가 되돌린다.
                if ev:
                    #  ⚠ 앞의 M4 루프가 미션·리더보드 두 화면을 돌고 **리더보드에 머문다**(v227 [감사]: M4n 4화면을 걷어 6 → 2) —
                    #    로비가 display:none 이면 좌표가 전부 0 이라 '0 → 0' 오탐이 난다(실측). 로비로 돌아가 그린 뒤 잰다.
                    pg.evaluate("()=>goScreen('lobby')"); pg.wait_for_timeout(700)
                    mv = pg.evaluate("""()=>{ const s0=document.querySelector('#lb-ev .lb-ev-slide');
                        const a=Math.round(s0.getBoundingClientRect().left);
                        lbEvGo(1,false); const t0=performance.now();
                        return new Promise(r=>setTimeout(()=>{ const b=Math.round(s0.getBoundingClientRect().left);
                          const on=[...document.querySelectorAll('#lb-ev-dots li')].findIndex(d=>d.classList.contains('on'));
                          lbEvGo(0,false); r({a,b,on}); }, 650)); }""")
                    ck(f"[{vname}] E2 넘기면 슬라이드가 실제로 움직인다",
                       mv["a"] - mv["b"] >= ev["w"] - 2 and mv["on"] == 1,
                       f"left {mv['a']} → {mv['b']} (폭 {ev['w']}), 점 {mv['on']}")
                # ── Q1 퀵아이콘 — 28px 이상, 눌러서 닿는다 ─────────────
                qk = m.get("quick") or []
                ck(f"[{vname}] Q1 퀵아이콘 3개가 44px 이상이고 눌러서 닿는다",
                   len(qk) == 3 and all(q["w"] >= 44 and q["h"] >= 44 and q["reach"] for q in qk),
                   f"{qk}")

                # ── M7 주간 보상 숫자가 칸을 넘지 않는다 ────────────────
                #  패널 밖 주간 보상은 와이드에서만 뜬다 — 폰·임베드는 표본 0 → SKIP.
                wkc = m.get("wk") or []
                if wkc:
                    ov = [c for c in wkc if c["sw"] > c["cw"] + 1]
                    ck(f"[{vname}] M7 주간 보상 숫자가 칸 안에 든다", not ov,
                       "넘침 " + ", ".join(f"{c['t']}({c['cw']}<{c['sw']})" for c in ov[:4]))
                else:
                    skips.append(f"[{vname}] 주간 보상 숫자 — 패널 밖 주간 보상 비표시")

                # ── M5 폰 불변 ──────────────────────────────────────────
                if vname == "phone":
                    ck("[phone] M5 폰 기준 레이아웃(전폭 + 주루 그림 생존)",
                       lbw == PHONE_REF["lb"]
                       and (m.get("hero") or {}).get("w") == PHONE_REF["hero_w"]
                       and (m.get("ms") or {}).get("w") == PHONE_REF["ms_w"]
                       and ((m.get("ms") or {}).get("h") or 0) >= PHONE_REF["ms_h_min"],
                       f"lb {lbw} / hero {(m.get('hero') or {}).get('w')} / "
                       f"ms {(m.get('ms') or {}).get('w')}x{(m.get('ms') or {}).get('h')} "
                       f"vs {PHONE_REF}")

                ck(f"[{vname}] JS 오류 0", not errs, str(errs[:2]))
                ctx.close()

            # ══ R1~R4 리사이즈 왕복 ════════════════════════════════════════
            def boot(w, h):
                c = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
                p_ = c.new_page()
                er = []
                p_.on("pageerror", lambda e: er.append(str(e)))
                p_.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load")
                p_.wait_for_timeout(2400)
                p_.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
                p_.evaluate(SETUP)
                if KVSET:
                    p_.evaluate("(k)=>{ if(typeof setKeyVisual==='function') setKeyVisual(k); }", KVSET)
                    p_.wait_for_timeout(300)
                if NEG.is_("6"):
                    NEG.expects("R1")
                    p_.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='@media (min-width:820px){#s-lobby .lb-side-col{flex-direction:column-reverse!important}}';
                        document.head.appendChild(st);}""")
                if NEG.is_("8"):
                    NEG.expects("R3")
                    p_.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='@media (min-width:820px){#s-lobby #lb-wk{display:block!important}}';
                        document.head.appendChild(st);}""")
                if NEG.is_("36"):
                    NEG.expects("L1n")
                    p_.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-ms.no-dm #lb-chips{display:grid!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("34"):
                    NEG.expects("L1w")
                    p_.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='@media (min-width:820px){#s-lobby .lb-left-col > .lb-hero{min-height:280px!important} #s-lobby .lb-cta{width:640px!important}}';
                        document.head.appendChild(st);}""")
                if NEG.is_("29"):
                    NEG.expects("L1q")
                    p_.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-quick{--qk:72px!important;flex-direction:column!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("28"):
                    NEG.expects("L1s")
                    p_.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-lobby .lb-main{--lb-hero-min:200px!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("9"):
                    NEG.expects("R4")
                    p_.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='@media (min-width:820px){#s-lobby .lb-side-col{align-self:start!important;overflow:visible!important}'
                          +'#s-lobby .lb-ms{min-height:400px!important;max-height:none!important}}';
                        document.head.appendChild(st);}""")
                p_.evaluate("()=>goScreen('lobby')")
                p_.wait_for_timeout(1100)
                return c, p_, er

            # ── L1s·L1q 작은 폰(320×568 · 360×640 · 375×667) ──────────────────────
            #  [검토] VIEWS 의 최소는 360×780 이라 그보다 낮은 폰의 세로 예산·퀵아이콘·머리 위치는 아무도 재지 않았다.
            #    320×568: 로비 60px 넘침 → 하한 조정 뒤에는 퀵아이콘 열이 '게임 시작'·배너 위로 흘러내림(셋째 아이콘 클릭이 경기 시작).
            for sw_, sh_, sname in [(320, 568, "legacy320"), (360, 640, "s360x640"), (375, 667, "s375x667")]:
                cs_, ps_, es_ = boot(sw_, sh_)
                sm = ps_.evaluate("""()=>{ const q=s=>document.querySelector(s); const m=q('#s-lobby .lb-main');
                    const R=e=>{const r=e.getBoundingClientRect();return {l:Math.round(r.left),t:Math.round(r.top),r:Math.round(r.right),b:Math.round(r.bottom)};};
                    const cta=q('#s-lobby .lb-cta'); const cr=cta.getBoundingClientRect();
                    const el=document.elementFromPoint(cr.left+cr.width/2, cr.top+cr.height/2);
                    const nav=q('#global-nav');
                    const hit=(b,fx,fy)=>{ const r=b.getBoundingClientRect(); const e2=document.elementFromPoint(r.left+r.width*fx, r.top+r.height*fy); return !!(e2&&(e2===b||b.contains(e2))); };
                    const qk=[...document.querySelectorAll('#s-lobby .lb-qk')].map(b=>{ const r=b.getBoundingClientRect();
                        return {t:Math.round(r.top), b:Math.round(r.bottom), w:Math.round(r.width), reach:hit(b,.5,.35) && hit(b,.5,.86)}; });
                    const KI=(typeof LB!=='undefined'&&LB.kvInfo)?LB.kvInfo():{spHelm:0.1726,spChin:0.3951};
                    const fr=q('#lb-kv-frame'), pl=q('#s-lobby .lb-hero-pl'); const fR=fr.getBoundingClientRect();
                    const st=(pl && pl.offsetParent===fr) ? fR.top+pl.offsetTop : pl.getBoundingClientRect().top; const sh=pl.offsetHeight;
                    return { ovf:m.scrollHeight-m.clientHeight, hero:R(q('#s-lobby .lb-hero')), ms:R(q('#lb-ms')), frame:R(fr), lobby:R(q('#s-lobby')),
                             qk, ev:R(q('#lb-ev')), hud:R(q('#s-lobby .lb-top')), cta:R(cta),
                             helm:Math.round(st+sh*KI.spHelm), chin:Math.round(st+sh*KI.spChin),
                             navT:(nav&&getComputedStyle(nav).display!=='none')?Math.round(nav.getBoundingClientRect().top):null,
                             ctaReach:!!(el&&(el===cta||cta.contains(el))) }; }""")
                ck(f"[{sname}] L1s {sw_}×{sh_} 에서도 로비가 세로로 넘치지 않고 미션 카드가 네비 위에 있다(키비주얼 cover)",
                   sm["ovf"] <= 1 and sm["navT"] is not None and sm["ms"]["b"] <= sm["navT"] + 1 and sm["ctaReach"]
                   and sm["frame"]["l"] <= sm["lobby"]["l"] and sm["frame"]["r"] >= sm["lobby"]["r"] and sm["frame"]["t"] <= sm["lobby"]["t"] and sm["frame"]["b"] >= sm["navT"],
                   f"넘침 {sm['ovf']} / 미션 bottom {sm['ms']['b']} / 네비 top {sm['navT']} / 프레임 {sm['frame']} / 영역 {sm['hero']}")
                sq = sm.get("qk") or []
                ck(f"[{sname}] L1q 퀵아이콘 3개가 HUD 아래·'게임 시작' 상자 위에 있고 아이콘·라벨 어디를 눌러도 닿는다(44px 이상)",
                   len(sq) == 3 and all(q_["reach"] and q_["w"] >= 44 for q_ in sq)
                   and sq[0]["t"] >= sm["hud"]["b"] - 2 and max(q_["b"] for q_ in sq) <= sm["cta"]["t"] + 1,
                   f"아이콘 {sq} / HUD bottom {sm['hud']['b']} / CTA top {sm['cta']['t']}")
                ck(f"[{sname}] L5s 헬멧은 HUD 아래, 턱은 '게임 시작' 위(작은 폰)",
                   sm["helm"] >= sm["hud"]["b"] - 4 and sm["chin"] <= sm["cta"]["t"] + 6,
                   f"헬멧 y {sm['helm']} / HUD bottom {sm['hud']['b']} / 턱 y {sm['chin']} / CTA top {sm['cta']['t']}")
                ck(f"[{sname}] JS 오류 0", not es_, str(es_[:2]))
                cs_.close()

            # ══ 이하 평시 전용 — 리사이즈 왕복(R1·R3·R2) · 짧은 와이드(L1n·L1w·R4) · 710 임베드(C1·C2) ══
            #  v227 [감사] --kvset 모드에서는 건너뛴다(boot 6회 ≈ 30 s). 세트는 #lb-kv(absolute·inset:0·pointer-events:none) 안의 그림만 바꾸므로
            #    열 순서·주간 보상 한 벌·멱등·짧은 창 세로 예산·컨테이너 판정·버튼 도달 어느 것도 세트에 따라 달라질 수 없다(03-ui.js applyKeyVisualSet·placeKeyVisual 은 #lb-kv 에만 쓴다).
            if not KVSET:
                ctx, pg, errs = boot(1900, 1000)
                if NEG.is_("7"):
                    NEG.expects("R2")
                    #  고아 래퍼 재현 — 좁아질 때마다 .lb-main 앞에 빈 div 두 개를 남긴다.
                    pg.evaluate("""()=>{
                        const main=document.querySelector('#s-lobby .lb-main');
                        const add=()=>{ if(innerWidth>=820) return;
                          if(main.querySelector(':scope > .negorphan')) return;
                          for(let i=0;i<2;i++){const d=document.createElement('div');
                            d.className='negorphan'; main.insertBefore(d, main.firstChild);} };
                        new MutationObserver(add).observe(main,{childList:true});
                        addEventListener('resize', ()=>setTimeout(add,80));}""")
                w0 = pg.evaluate(RMEAS)
                pg.set_viewport_size({"width": 430, "height": 932}); pg.wait_for_timeout(900)
                p_rt = pg.evaluate(RMEAS)
                pg.set_viewport_size({"width": 1900, "height": 1000}); pg.wait_for_timeout(1000)
                w1 = pg.evaluate(RMEAS)

                #  R1 — 오른쪽 열 순서: 미션 현황이 먼저, 주간 보상이 아래("미션현황 아랫칸")
                def order_ok(m):
                    return (m.get("side") == ["lb-ms", "lb-wk-host"]
                            and m.get("ms") and m.get("host")
                            and m["ms"]["t"] < m["host"]["t"])
                ck("[resize] R1 왕복 뒤에도 주간 보상이 미션 현황 **아래**",
                   order_ok(w0) and order_ok(w1),
                   f"최초 {w0.get('side')} ms@{(w0.get('ms') or {}).get('t')} host@{(w0.get('host') or {}).get('t')} / "
                   f"왕복후 {w1.get('side')} ms@{(w1.get('ms') or {}).get('t')} host@{(w1.get('host') or {}).get('t')}")

                #  R3 — 주간 보상은 패널 안(#lb-wk) 아니면 밖(#lb-wk-host), **정확히 하나**
                def one_wk(m):
                    #  v216: 단일 열에서 decide() 가 rwOn 을 끄면(inner<190) 둘 다 안 보이는 것이 설계다.
                    #        '둘 다 보임' 은 어느 상태에서도 결함이다.
                    if m.get("wkVis") and m.get("hostVis"): return False
                    if not m.get("side"):   # 단일 열(폰)
                        return True
                    return bool(m.get("wkVis")) != bool(m.get("hostVis"))
                ck("[resize] R3 주간 보상이 정확히 한 벌만 보인다",
                   one_wk(w0) and one_wk(p_rt) and one_wk(w1),
                   f"와이드 wk={w0.get('wkVis')}/host={w0.get('hostVis')} · "
                   f"폰 wk={p_rt.get('wkVis')}/host={p_rt.get('hostVis')} · "
                   f"왕복후 wk={w1.get('wkVis')}/host={w1.get('hostVis')}")
                ck("[resize] JS 오류 0 (왕복)", not errs, str(errs[:2]))
                ctx.close()

                #  R2 — 멱등: 폰으로 돌아온 상태가 **폰에서 바로 연 것과 같다**
                ctx, pg2, errs2 = boot(430, 932)
                p_fresh = pg2.evaluate(RMEAS)
                ctx.close()
                ck("[resize] R2 좁은 폭 복귀 레이아웃이 폰 최초와 같다(멱등)",
                   p_rt.get("main") == p_fresh.get("main")
                   and p_rt.get("inner") == p_fresh.get("inner")
                   and (p_rt.get("hero") or {}).get("t") == (p_fresh.get("hero") or {}).get("t"),
                   f"복귀 main={p_rt.get('main')} inner={p_rt.get('inner')} hero@{(p_rt.get('hero') or {}).get('t')} / "
                   f"최초 main={p_fresh.get('main')} inner={p_fresh.get('inner')} hero@{(p_fresh.get('hero') or {}).get('t')}")

                #  R4 — 짧은 와이드 창에서도 주간 보상 수령 버튼에 닿는다
                #    [왜] 와이드에서는 패널 안 축약판이 숨으므로, 버튼이 잘리면 **받을 길이 없다**.
                #    .lb-main 은 overflow:hidden 이고 문서에 세로 스크롤이 없다.
                for sw, sh in SHORT_WIDE:
                    ctx, pg3, errs3 = boot(sw, sh)
                    m = pg3.evaluate(RMEAS)
                    w2 = pg3.evaluate("""()=>{ const q=s=>document.querySelector(s); const ev=q('#lb-ev'), nav=q('#global-nav'), cta=q('#s-lobby .lb-cta'), hero=q('#s-lobby .lb-hero');
                        const B=e=>e?Math.round(e.getBoundingClientRect().bottom):null, T=e=>e?Math.round(e.getBoundingClientRect().top):null;
                        const ms=q('#lb-ms'), now=q('#lb-now'), chips=q('#lb-chips'); const msB=B(ms);
                        const lis=chips&&getComputedStyle(chips).display!=='none' ? [...chips.querySelectorAll('li')].map(B) : [];
                        return { evB:B(ev), evT:T(ev), ctaB:B(cta), navT:(nav&&getComputedStyle(nav).display!=='none')?T(nav):null, heroH:hero?Math.round(hero.getBoundingClientRect().height):null,
                                 msB, nowB:B(now), noDm:ms?ms.classList.contains('no-dm'):null, chipB:lis.length?Math.max(...lis):null, inner:ms?ms.clientHeight-22:null }; }""")
                    #  v219 [검토] 짧은 와이드 창(패널 안쪽 110~159 = no-dm)에서 칩 1열 4줄이 켜지면 현재 미션 카드가 패널 밖으로 밀렸다(1280×540) → 칩을 끈다. 그 계약:
                    ck(f"[resize] L1n {sw}x{sh} 미션 패널 안에 현재 미션이 보이고 칩은 패널을 넘지 않는다(no-dm {w2['noDm']}, 안쪽 {w2['inner']})",
                       w2["msB"] is not None and w2["nowB"] is not None and w2["nowB"] <= w2["msB"] - 8 and (w2["chipB"] is None or w2["chipB"] <= w2["msB"] - 8),
                       f"현재 미션 bottom {w2['nowB']} / 칩 bottom {w2['chipB']} / 패널 bottom {w2['msB']}")
                    ctx.close()
                    #  v217h [검토] 짧은 와이드 창은 R4(주간 보상 버튼)만 재고 있었다 — 왼쪽 열(비주얼+2배 버튼+배너)의 세로 예산은 안 쟀다.
                    ck(f"[resize] L1w {sw}x{sh} 짧은 와이드 창에서도 배너가 네비 위·'게임 시작' 아래에 있다",
                       None not in (w2["evB"], w2["evT"], w2["ctaB"], w2["navT"]) and w2["evB"] <= w2["navT"] + 1 and w2["evT"] >= w2["ctaB"] - 2 and (w2["heroH"] or 0) >= 120,
                       f"배너 {w2['evT']}~{w2['evB']} / 네비 top {w2['navT']} / CTA bottom {w2['ctaB']} / 영역 높이 {w2['heroH']}")
                    b = m.get("btn")
                    ck(f"[resize] R4 {sw}x{sh} 주간 보상 수령 버튼에 닿는다",
                       bool(b) and m.get("btnReach") and b["b"] <= (m.get("mainB") or 0) + 1,
                       f"버튼바닥={b and b['b']} 본문바닥={m.get('mainB')} 클릭가능={m.get('btnReach')}")

                # ══ C1·C2 컨테이너 기준 판정 ═══════════════════════════════════
                #  [왜] 판정이 뷰포트였을 때는 710px 상자 안에 2단 레이아웃이 들어갔다.
                #    엠팍이 iframe 이 아니라 마크업을 그대로 심으면 그 그림이 된다.
                ctx, pgc, errsc = boot(1920, 1030)
                pgc.evaluate(WRAP710)
                if NEG.is_("10"):
                    NEG.expects("C1")
                    NEG.expects("C2")
                    pgc.evaluate("""()=>{document.body.setAttribute('data-bp','720 820 900 1040 1101');
                        if(typeof LB!=='undefined'&&LB.render) LB.render();}""")
                pgc.wait_for_timeout(1300)
                cm = pgc.evaluate(CMEAS)
                ctx.close()
                ck("[embed] C1 710px 상자 안이면 뷰포트가 넓어도 단일 열",
                   cm.get("hostW") == 710 and cm.get("dw") == "narrow"
                   and not cm.get("twoCol") and cm.get("lbW") == 710
                   and cm.get("heroW") == 694,   # v216: 상자 710 − .lb 패딩 16 = 전폭
                   f"상자폭={cm.get('hostW')} data-w={cm.get('dw')} data-bp={cm.get('bp')!r} "
                   f"2단={cm.get('twoCol')} 로비폭={cm.get('lbW')} 히어로폭={cm.get('heroW')}")
                ck("[embed] C2 data-bp 토큰은 한 요소에만 있다",
                   len(cm.get("tokenEls") or []) == 1,
                   f"{cm.get('tokenEls')} — 조상이 둘이면 와이드 규칙이 계속 먹는다")
                ck("[embed] JS 오류 0", not errsc, str(errsc[:2]))

            br.close()
    finally:
        srv.shutdown()

    print("\n".join("  ✅ " + n for n in notes))
    if skips:   # v227 [감사] 표본 0 — 통과 수에 넣지 않는다
        print("\n".join("  ⏭ SKIP(표본 0, 미집계) " + s for s in skips))
    if fails:
        print("\n".join("  ❌ " + f for f in fails))
    if NEG.on:
        raise SystemExit(NEG.verdict([f.split(" — ")[0] for f in fails]))
    mode = f"--kvset={KVSET}: 세트 의존 항목만" if KVSET else "평시"
    if fails:
        print(f"\n═══ [{mode}] 통과 {len(notes)} / 실패 {len(fails)} / 건너뜀 {len(skips)}(미집계) ═══")
        return 1
    print(f"\n═══ [{mode}] 전부 통과 ({len(notes)}항목 · 건너뜀 {len(skips)} 미집계) ═══")
    return 0


if __name__ == "__main__":
    sys.exit(main())
