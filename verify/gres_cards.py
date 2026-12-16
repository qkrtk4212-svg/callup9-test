#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gres_cards.py — 카드뽑기 결과 카드가 도감 카드와 같은 크기인가 (v216) + 도감 3열·스킨 레이어 (v217)

[사용자 지시] "카드뽑기 결과창에서 카드의 크기를 PC 모바일 둘 다 도감만큼 키울 것"
[계약] 도감(.col-grid)과 결과창(.gres-grid)은 같은 토큰 --card-w 를 본다(02-main.css / 24-v215-wide.css).
  G1 폭    — 결과 카드 폭 == 도감 카드 폭 (±1.5px)
  G2 글자  — (v222 퇴역) .em 글자 크기 비교 — 카드 면에 글자 .em 이 없어져 '0px == 0px' 가 됐다. 이름 글자는 K4 가 표면마다 기대값과 맞춘다
  G3 710   — 엠팍 PC 폭에서 5열(=10장 2줄, 스크롤 없음)
  G4 잘림  — 폰에서 스크롤로 끝 카드까지 닿는다
[v217 사용자 지시] "도감에서 선수카드가 가급적 3열로 나오도록 조치. 화면 크기 상 2열로 나오게 될 경우, 가운데 정렬할것."
  "도감/덱구성에서 선수 카드를 첨부한 에셋으로 변경" (29-v217-cards.css · docs/CARD_ASSETS.md)
  G5 3열   — 360·430 폰에서 도감 카드의 서로 다른 left 가 정확히 3개
  G6 2열   — 320(legacy) 에서 2열이 되고, .col-grid 콘텐츠 박스 기준 좌·우 여백 차 ≤ 2px (가운데 정렬)
  G7 스킨  — 도감 첫 카드·결과 첫 카드의 .cd-bg 배경(background-image)과 .cd-frame 프레임(border-image-source)이 'none' 이 아니고
             화면에 폭을 가지며, assets/cards/* 가 404 로 떨어지지 않는다
⚠ 결과창 .gres-c 에는 1초짜리 flipIn 이 걸려 있어 끝날 때까지 기다려야 폭이 맞게 잡힌다.
[v221 사용자 지시] "모바일에서 도감은 2열로 나오도록 할 것." · "카드뽑기에서 카드에 초록색 테두리가 있음. 제거." · "선수별 포트레이트키트 추가. 도감과 뽑기, 덱구성에서"
  G1 폭    — 600 이상(embed·wide)에서만 결과 폭 == 도감 폭. 폰(360·430)·320 은 도감이 2열(130~176)이라 결과(3열 104~130)와 다르다 → G1m: 결과 카드가 3열 규칙 폭(104~130)
  G5 2열   — 360·430 폰에서 도감 카드의 서로 다른 left 가 정확히 2개 (32-v221.css ②)
  G8 링    — 결과 신규 카드(.is-new)의 box-shadow 에 초록(34,197,94)이 없고 'n' 배지는 남아 있다 (32-v221.css ③)
  G9 초상  — 도감·결과·덱(슬롯·풀) 카드가 유저캐 하나를 빼고 전부 포트레이트(img.por, 로드됨)이고 assets/portraits/* 가 404 가 아니다 (01-portraits.js · cardSprite)
  G10 팝업 — ≤379px(320·360) 카드 상세 팝업(openCardDetail): 카드 안 요소가 카드 상자 안에 있고(넘침 ≤ 2px) 이름(.cdm-name)이 카드 아래에 있다 (32-v221.css ④)
  G6(v221) — 2열 가운데 정렬은 폰 전 뷰(320·360·430·580)에서 본다 — 320 은 두 칸이 꽉 차(145×2+10=300) 동어반복이고 430/580 에 여유(24px/…)가 있어 justify 가 실제로 걸린다
[v222 사용자 지시] "카드 테두리, 배경과 표시형식을 첨부한 파일을 기준으로" · "별표시는 사용되지 않는다" · "구단별 아이콘은 우측 하단 꼭지점에서 상하단이 같은 px"
  · "카드 이미지에 표시되는 것은 좌하단에 이름, 우하단에 구단아이콘, 등급은 테두리가 표시해주니 제거."
  G7(v222) — 도감·결과 첫 구단 카드의 .cd-bg 배경이 키트 webp(url · kit/bg- 또는 data:image/webp)이고 .cd-frame 이 키트 png 를 background-image 로 가진다(border-image 아님)
  K1 비율  — 도감·결과·덱 풀·상세 팝업 카드 폭/높이 = 0.8(±.01)
  K2 아이콘 — .cd-club(요소 상자 = 그림 영역, 34-v222-kitmap --lg-*)이 우하단: 오른쪽 여백 px == 아래 여백 px(±1) ·
             **구석에서 떨어져 있다**(여백 ≥ 카드 안쪽 폭의 7.5% — 키트 기본 4% 는 프레임에 붙는다) · 긴 변 = clamp(22, 20%, 48)px(±1.5) · 이미지 있음
  K3 면    — 카드 안에 .tier-b/.pos/.stats 없음 · ★☆⭐ 글자 없음 · 이름(.nm)·아이콘(.cd-club) 있음(유저캐는 아이콘 없음)
  K4 이름  — .nm 이 좌하단: 왼쪽 여백 == 아이콘 오른쪽 여백(±1.5) · 아래 여백 == 아이콘 아래 여백(±1.5) ·
             **글자가 작지 않다**(가장 긴 낱말 ≤ 4.9자인 이름은 글자 ≥ 카드 안쪽 폭의 9.3% — 키트 기본 7.5%) · 가로 넘침 0
  [v222 사용자 지시 ②] "다만 실제로는 이름이 너무 작고, 로고와 이름 모두 너무 구석에 붙어있음. 더 뗄 것." → K2 의 7.5% 하한 · K4 의 9.3% 하한
  K5 배경  — 구단이 다른 카드 둘의 .cd-bg 배경이 다르다(구단×등급 72종)
[음성 대조] GRES_NEGCTRL=1 (G1) · =2 (G6 — 도감 그리드를 왼쪽 정렬로 되돌린다) · =3 (G7 — 프레임 레이어의 이미지를 뗀다(v222: background-image none))
            =4 (G5 — 도감을 104px 3열로 되돌린다) · =5 (G8 — 신규 카드에 초록 링을 다시 씌운다) · =6 (G9 — portraitSrc 를 null 로) · =7 (G10 — 팝업 카드 flex-basis 150px 재주입)
            =8 (K5/G7 — 배경 레이어 이미지를 뗀다) · =9 (K1 — 카드 비율 1:1 강제) · =10 (K2 — 아이콘 bottom 13%(키트 옛 예제) 로 되돌린다) · =11 (K3 — 카드마다 .tier-b '★' 를 끼워 넣는다)
            =12 (K4 — 이름 글자를 키트 기본 7.5cqw 로) · =13 (K2 — 여백을 키트 기본 4cqw 로: 구석에 붙는다)
            =14 (K7 — 아이콘 그림 영역 보정(--lg-x/--lg-y)을 0 으로) · =15 (K6 — 이름 글자 16cqw: 낱말이 줄 중간에서 끊긴다)
            =16 (G11 — 상세 팝업의 클릭을 캡처 단계에서 삼킨다: 바깥을 눌러도 안 닫힌다) · =17 (K8 — ucRole 을 늘 'batter' 로)
[v223 사용자 지시] "도감에서 카드 상세보기 상태에서 카드 밖 아무곳을 클릭하면 카드 상세보기 상태를 닫을 것." ·
  "유저캐 전용 포트레이트와 배경을 전달함. 유저캐 포트레이트 이미지는 현재 스탯 중 투수로서의 능력과 타자로서의 능력 중 더 우위인 쪽으로 표시할 것."
  G11 상세 팝업 — 카드 그림을 누르면 그대로 · 카드 밖(이름 글자)을 누르면 닫힘 · 어두운 바깥을 누르면 닫힘 · 팝업 안 버튼(구단 소개)은 제 일을 하고 닫지 않는다
  K8 유저캐 — 방어력 > (공격력+주력)/2 이면 투수 포트레이트, 아니면(같아도) 타자 · 이미지 1122×1402 로드 · 카드 배경이 유저캐 전용(userchar/uc-bg) · 구단 아이콘 없음
  K6 이름 80종 — 화면 밖 임시 상자에 전 카드를 폭 104·130·165·205px 로 그려: 줄 수 ≤ 낱말 수(줄 중간에서 안 끊긴다) · 2줄 이하 · 가로 넘침 0
  K7 아이콘 그림 — 8구단 아이콘을 캔버스로 읽어 알파 경계를 구하고, 그 그림이 요소 상자를 딱 채우는지(네 변 ±1.2px) 본다. K2 는 상자만 재므로 이게 있어야 '보이는 여백'이 맞다
[v225 사용자 지시] "모바일 도감에서 선수들 이미지가 지나치게 중앙에 2열로 모여있음. 2열일 때 좌측과 우측의 공백이 10px를 넘길 경우 좌측, 중간, 우측의 공백 가로폭을 동일하게" ·
  "지금은 화면크기에 따라 2열에서 바로 4열로 넘어가는데, 3열 옵션도 추가할 것." (38-v225.css ⑩)
  G5(v225) — 360·430 폰은 2열 · 580(480 이상 600 미만)은 3열
  G6(v225) — 그 열 수에서 가운데 정렬(좌·우 여백 차 ≤ 2px)
  G12 간격 — **화면 기준**(도감 화면 #s-col 의 가장자리 ~ 첫/끝 카드 — 그리드는 스크롤 컨테이너의 좌우 패딩 10px 안쪽에 있다): 좌·우 공백이 10px 를 넘으면 좌 = 카드 사이 = 우(±1px) /
            아니면 카드 사이 틈이 10px(±0.6). 430 뷰는 '넘는' 쪽이어야 한다(표본 확인 — 실측 26px ×3)
  G13 3열 단계 — (580 뷰에서 창 폭을 훑는다) 382·390·412·440·479: 2열 → 480·540·599: 3열 → 600: 4열. 2열에서 바로 4열로 넘어가지 않는다. 600 미만의 폭마다 G12 의 간격 규칙도 본다(390: 12.7 ×3)
            =19 (G12 — 도감의 카드 사이 틈을 10px 고정으로: 남는 폭이 전부 양옆으로 간다) · =20 (G13 — 480 이상에서도 2열로: 3열 단계가 없다)
            =21 (G12 — 그리드 안에서만 나누는 식(v225 첫 구현): 화면에서는 양옆이 가운데보다 10px 넓다)
표본 0(카드가 안 그려짐)이면 그 검사는 통과가 아니라 **건너뜀(⏭)** 으로 찍고 실패로 센다.
사용: python verify/gres_cards.py [port]
"""
from __future__ import annotations
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "verify"))
from _game_harness import serve, SETUP            # noqa: E402
from _chrome import find_chrome                    # noqa: E402
from _negctrl import Control                       # noqa: E402
from playwright.sync_api import sync_playwright    # noqa: E402

NEG = Control("GRES", {
    "1": "결과 카드 폭을 96px 로 되돌린다(v102 모양) — 도감(130)과 다르다. G1 이 깨져야 한다",
    "2": "도감 그리드를 justify-content:start 로 되돌린다 — 320 에서 2열이 왼쪽에 붙는다. G6 이 깨져야 한다",
    "3": "프레임 레이어(.cd-frame)의 background-image 를 none 으로 뗀다(v222 키트 png) — 테두리가 안 보인다. G7 이 깨져야 한다",
    "4": "도감을 104px 3열(repeat(3,104px))로 되돌린다 — 360·430 에서 3열. G5 가 깨져야 한다",
    "5": "결과 신규 카드에 초록 링(box-shadow)을 다시 씌운다. G8 이 깨져야 한다",
    "6": "portraitSrc 를 null 로 바꾼다 — 포지션 도트 스프라이트로 돌아간다. G9 가 깨져야 한다",
    "7": "≤379px 카드 상세 팝업의 .cdm-card 에 flex-basis 150px 을 다시 준다(v220 버그) — 카드가 눌려 이름과 겹친다. G10 이 깨져야 한다",
    "8": "배경 레이어(.cd-bg)의 background-image 를 none 으로 뗀다 — 구단×등급 배경이 사라진다. G7·K5 가 깨져야 한다",
    "9": "카드 비율을 1:1 로 강제한다 — 키트 4:5 가 아니다. K1 이 깨져야 한다",
    "10": "구단 아이콘을 키트 옛 예제 위치(bottom 13%)로 되돌린다 — 우하단 등간격(지시 5)이 깨진다. K2·K4 가 깨져야 한다",
    "11": "카드마다 등급 배지 .tier-b('★')를 끼워 넣는다 — 카드 면에 이름·심볼만 있어야 한다. K3 이 깨져야 한다",
    "12": "이름 글자를 키트 기본(7.5cqw)으로 되돌린다 — '이름이 너무 작다'. K4 가 깨져야 한다",
    "13": "여백(--card-inset)을 키트 기본(4cqw)으로 되돌린다 — 아이콘·이름이 구석(프레임)에 붙는다. K2 가 깨져야 한다",
    "14": "아이콘 그림 영역 보정(--lg-x/--lg-y)을 0 으로 — 그림이 상자 안에서 밀려 보이는 여백이 달라진다. K7 이 깨져야 한다",
    "15": "이름 글자를 16cqw 로 키운다 — 긴 낱말이 줄 중간에서 끊긴다. K6 이 깨져야 한다",
    "18": "카드의 선수명 굵기를 900 으로 되돌린다. K9 가 깨져야 한다",
    "16": "상세 팝업 안의 클릭을 document 캡처 단계에서 삼킨다 — 카드 밖을 눌러도 닫히지 않는다. G11 이 깨져야 한다",
    "17": "ucRole 을 늘 'batter' 로 바꾼다 — 투수 능력이 높아도 타자 그림. K8 이 깨져야 한다",
    "19": "도감의 카드 사이 틈을 10px 고정으로 되돌린다(v224) — 430 폰에서 남는 폭이 전부 양옆(24px)으로 간다. G12 가 깨져야 한다",
    "20": "480 이상에서도 도감을 2열로(v224) — 3열 단계가 없어 599 → 600 에서 2열이 바로 4열이 된다. G13 이 깨져야 한다",
    "21": "도감의 카드 사이 틈을 그리드 안에서만 나눈다(calc((100% − 카드 2장) ÷ 3) — 스크롤 컨테이너의 좌우 패딩 10px 를 빼먹은 식): 430 폰 화면에서 29.3 | 19.3 | 29.3. G12 가 깨져야 한다",
})
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8958
VIEWS = [("legacy320", 320, 568), ("phone-s", 360, 800), ("phone", 430, 932), ("phone-l", 580, 800), ("embed", 710, 800), ("wide", 1100, 900)]   # v221: 580 = 600 미만의 넓은 끝(2열 고정 확인)
TOL = 1.5


def gap_rule(cm):
    """G12 — 화면의 좌·우 공백이 10px 를 넘으면 좌 = 카드 사이 = 우(±1px), 아니면 카드 사이 틈이 10px(±0.6). cm = COLM(slm · srm = 화면 가장자리 기준)."""
    gaps = cm.get("gaps") or []
    if not gaps: return False
    side = (cm["slm"] + cm["srm"]) / 2.0
    if side > 10.5: return all(abs(g_ - cm["slm"]) <= 1.0 for g_ in gaps) and abs(cm["slm"] - cm["srm"]) <= 1.0
    return all(abs(g_ - 10) <= 0.6 for g_ in gaps)

ALIGN_TOL = 2.0     # G6 좌·우 여백 차 허용

OPEN = """()=>{ const cs=ALL_CARDS.slice(0,10).map((c,i)=>Object.assign({},c,{_isNew:i<2})); showGachaResult(cs); }"""   # v221: 앞 2장은 신규(G8 표본)
# v221 G8 — 결과 신규 카드의 그림자에 초록이 없고 배지는 남는다
NEWRING = """()=>{const c=document.querySelector('#s-gres .gres-grid .card.is-new'); if(!c) return null; const bs=getComputedStyle(c).boxShadow;
  return {bs:bs.slice(0,80), green:/34,\\s*197,\\s*94/.test(bs), badge:!!c.querySelector('.new-badge')};}"""
# v221 G9 — 포트레이트: 카드 수·포트레이트 수(로드된 것만)·유저캐 수
POR = """(sel)=>{const cs=[...document.querySelectorAll(sel)]; const im=cs.map(c=>c.querySelector('img.por')).filter(Boolean);
  /* 유저캐 수: 카드는 포지션 글자 '유저캐릭터', 덱 슬롯은 글자가 없어 덱 상태(G.deck)의 id 로 센다(검토) */
  let uc = cs.filter(c=>c.dataset.ctype==='userchar').length;   /* v222: 카드 면에 포지션 글자가 없다 → data-ctype */
  if(sel.indexOf('.dslot')>=0){ try{ const d=G.deck||{}; const ids=[d.pitcher].concat(d.bullpen||[], d.batters||[]).filter(Boolean);
    uc = ids.filter(id=>{ const c=findCard(id); return c && c.type==='userchar'; }).length; }catch(e){ uc = -1; } }
  return {n:cs.length, por:im.filter(i=>i.naturalWidth>0).length, uc,
    src:im.length?(im[0].getAttribute('src')||'').slice(0,30):null};}"""
MEAS = """()=>{const cards=[...document.querySelectorAll('#s-gres .gres-grid .card')];
  const ws=cards.map(c=>+c.getBoundingClientRect().width.toFixed(1));
  const tops=[...new Set(cards.map(c=>Math.round(c.getBoundingClientRect().top)))];
  const wrap=document.getElementById('gres-card-wrap');
  const last=cards[cards.length-1];
  return {n:cards.length, wmin:Math.min(...ws), wmax:Math.max(...ws), rows:tops.length,
    em:cards[0]?getComputedStyle(cards[0].querySelector('.em')).fontSize:null,
    scrollable: wrap.scrollHeight>wrap.clientHeight+1,
    lastReach: last? (last.getBoundingClientRect().bottom <= wrap.getBoundingClientRect().top + wrap.scrollHeight + 1) : null,
    anims: document.getAnimations().length};}"""
COL = """()=>{const c=document.querySelector('#s-col .col-grid .card'); const b=c.getBoundingClientRect();
  return {w:+b.width.toFixed(1), em:getComputedStyle(c.querySelector('.em')).fontSize};}"""
# v217 도감 열 수·정렬 — .col-grid 의 **콘텐츠 박스**(패딩 제외) 기준으로 첫 카드 왼쪽/끝 카드 오른쪽 여백을 잰다.
COLM = """()=>{const g=document.querySelector('#s-col .col-grid'); if(!g) return null;
  const cs=[...g.querySelectorAll(':scope>.card')]; if(!cs.length) return {n:0};
  const st=getComputedStyle(g), gb=g.getBoundingClientRect();
  const L=gb.left+parseFloat(st.paddingLeft), R=gb.right-parseFloat(st.paddingRight);
  const rs=cs.map(c=>c.getBoundingClientRect());
  const lefts=[...new Set(rs.map(r=>Math.round(r.left)))].sort((a,b)=>a-b);
  const firstL=Math.min(...rs.map(r=>r.left)), lastR=Math.max(...rs.map(r=>r.right));
  const top0=Math.min(...rs.map(r=>r.top)); const row=rs.filter(r=>Math.abs(r.top-top0)<2).sort((a,b)=>a.left-b.left); const gaps=[]; for(let i=1;i<row.length;i++) gaps.push(+(row[i].left-row[i-1].right).toFixed(1));
  const scr=document.getElementById('s-col').getBoundingClientRect();
  return {n:cs.length, cols:lefts.length, lefts, gaps, slm:+(firstL-scr.left).toFixed(1), srm:+(scr.right-lastR).toFixed(1), lm:+(firstL-L).toFixed(1), rm:+(R-lastR).toFixed(1),
    gridW:+(R-L).toFixed(1), w:+rs[0].width.toFixed(1), justify:st.justifyContent};}"""
# v217 스킨 레이어 — 계산값(이미지 유무)과 화면 폭(실제로 그려졌는가)을 같이 본다.
SKIN = """(sel)=>{const c=document.querySelector(sel); if(!c) return null;
  const bg=c.querySelector(':scope>.cd-bg'), fr=c.querySelector(':scope>.cd-frame');
  return {skin:c.dataset.cskin||'', team:c.dataset.cteam||'', bg:bg?getComputedStyle(bg).backgroundImage:'(no .cd-bg)',
    frame:fr?getComputedStyle(fr).backgroundImage:'(no .cd-frame)',   /* v222: 키트 프레임 png 는 background-image(100%×100%) */
    bgW:bg?+bg.getBoundingClientRect().width.toFixed(1):0, frW:fr?+fr.getBoundingClientRect().width.toFixed(1):0,
    fw:fr?getComputedStyle(fr).backgroundSize:null};}"""
# v222 K1~K5 — 카드 키트 기하: 비율 · 심볼 우하단 등간격 · 카드 면 구성 · 이름 좌하단 · 구단×등급 배경
KIT = """(sel)=>{const cs=[...document.querySelectorAll(sel)]; if(!cs.length) return null;
  const one=c=>{const r=c.getBoundingClientRect(); const q=s=>c.querySelector(s);
    const R=e=>{const b=e.getBoundingClientRect(); return {l:+(b.left-r.left).toFixed(1), w:+b.width.toFixed(1), r:+(r.right-b.right).toFixed(1), b:+(r.bottom-b.bottom).toFixed(1)};};
    const lg=q(':scope>.cd-club'), nm=q(':scope>.nm'), bg=q(':scope>.cd-bg');
    const pr={l:r.left+c.clientLeft, t:r.top+c.clientTop, w:c.clientWidth, h:c.clientHeight};   /* 패딩 상자 = 프레임이 그려지는 상자(카드 테두리 3px 안쪽) */
    const P=e=>{const b=e.getBoundingClientRect(); return {l:+(b.left-pr.l).toFixed(1), w:+b.width.toFixed(1), h:+b.height.toFixed(1), r:+(pr.l+pr.w-b.right).toFixed(1), b:+(pr.t+pr.h-b.bottom).toFixed(1)};};
    return {w:+r.width.toFixed(1), h:+r.height.toFixed(1), ratio:+(r.width/r.height).toFixed(3), team:c.dataset.cteam||'', uc:c.dataset.ctype==='userchar', cw:pr.w,
      logo:lg?Object.assign(P(lg),{img:/url\\(/.test(getComputedStyle(lg).backgroundImage)}):null,
      nm:nm?Object.assign(P(nm),{font:parseFloat(getComputedStyle(nm).fontSize), wt:getComputedStyle(nm).fontWeight, nw:parseFloat(nm.style.getPropertyValue('--nw'))||0, ovf:nm.scrollWidth-nm.clientWidth,
            lines:Math.round(nm.getBoundingClientRect().height/parseFloat(getComputedStyle(nm).lineHeight)), words:nm.textContent.trim().split(/\\s+/).length}):null,
      bg:bg?getComputedStyle(bg).backgroundImage.slice(0,120):'', tier:!!q('.tier-b'), pos:!!q('.pos'), stats:!!q('.stats'), star:/[★☆⭐]/.test(c.textContent)};};
  return cs.slice(0,8).map(one);}"""
INJ11 = """()=>document.querySelectorAll('.card[data-cskin]').forEach(c=>{ if(!c.querySelector('.tier-b')) c.insertAdjacentHTML('beforeend','<div class="tier-b">★</div>'); })"""


def skin_ok(s):
    return bool(s) and s["bg"] != "none" and s["bg"].startswith("url(") and s["bgW"] > 0 \
        and s["frame"] != "none" and s["frame"].startswith("url(") and s["frW"] > 0 \
        and ("kit/bg-" in s["bg"]) and ("kit/frame-" in s["frame"])   # dev 서버 경로. 납품본(data:)은 merged_smoke M7 이 실제 디코드로 본다


def name_font(cw, nw):
    """33-v222-cards.css ② 의 이름 글자 식을 그대로: clamp(8, min(11.5%·cw, (cw − 2·여백 − 아이콘 − 5) ÷ nw), 26)."""
    inset = min(22.0, max(9.0, cw * 0.085)); logo = min(48.0, max(22.0, cw * 0.20))
    return min(26.0, max(8.0, min(cw * 0.115, (cw - 2 * inset - logo - 5.0) / max(nw, 0.1))))


# v222 K6 — 이름 80종 × 폭 4종(화면 밖 임시 상자). 줄 수 ≤ 낱말 수 · 2줄 이하 · 넘침 0
NAMES = """()=>{ const host=document.createElement('div'); host.style.cssText='position:fixed;left:-6000px;top:0;width:900px'; document.body.appendChild(host);
  const cards=ALL_CARDS.filter(c=>c.type!=='userchar'); const bad=[]; let n=0, minFont=99, maxLines=0;
  for(const W of [104,130,165,205]){
    host.innerHTML=cards.map(c=>cardHTML(c)).join(''); host.querySelectorAll('.card').forEach(c=>{ c.style.width=W+'px'; c.style.display='inline-flex'; });
    host.querySelectorAll('.card').forEach(c=>{ const nm=c.querySelector(':scope>.nm'), lg=c.querySelector(':scope>.cd-club'); if(!nm) return; n++;
      const cs=getComputedStyle(nm); const lines=Math.round(nm.getBoundingClientRect().height/parseFloat(cs.lineHeight)); const words=nm.textContent.trim().split(/\\s+/).length;
      const f=parseFloat(cs.fontSize); minFont=Math.min(minFont,f); maxLines=Math.max(maxLines,lines);
      const over = lg ? nm.getBoundingClientRect().right > lg.getBoundingClientRect().left - 1 : false;
      if(lines>words || lines>2 || nm.scrollWidth-nm.clientWidth>1 || over) bad.push({W, name:nm.textContent, lines, words, font:+f.toFixed(1), ovf:nm.scrollWidth-nm.clientWidth, over}); }); }
  host.remove(); return {n, bad:bad.slice(0,6), nbad:bad.length, minFont:+minFont.toFixed(1), maxLines}; }"""
# v222 K7 — 구단 아이콘의 **그림**(알파 경계)이 요소 상자를 채우는가. 한 구단 한 장씩 화면 밖에 그려 캔버스로 읽는다.
ART = """async ()=>{ const load=u=>new Promise(r=>{ const i=new Image(); i.onload=()=>r(i); i.onerror=()=>r(null); i.src=u; });
  const host=document.createElement('div'); host.style.cssText='position:fixed;left:-6000px;top:0;width:400px'; document.body.appendChild(host);
  const base={}; ALL_CARDS.forEach(c=>{ if(c.team && c.type!=='userchar' && !base[c.team]) base[c.team]=c; });
  host.innerHTML=Object.values(base).map(c=>cardHTML(c)).join(''); host.querySelectorAll('.card').forEach(c=>{ c.style.width='165px'; });
  const out=[];
  for(const c of host.querySelectorAll('.card')){ const lg=c.querySelector(':scope>.cd-club'); const cs=getComputedStyle(lg);
    const m=/url\\(["']?(.*?)["']?\\)/.exec(cs.backgroundImage); const im=m?await load(m[1]):null; if(!im){ out.push({team:c.dataset.cteam, err:'no image'}); continue; }
    const cv=document.createElement('canvas'); cv.width=im.naturalWidth; cv.height=im.naturalHeight; const g=cv.getContext('2d'); g.drawImage(im,0,0);
    const d=g.getImageData(0,0,cv.width,cv.height).data; let x0=1e9,y0=1e9,x1=-1,y1=-1;
    for(let y=0;y<cv.height;y++) for(let x=0;x<cv.width;x++) if(d[(y*cv.width+x)*4+3]>32){ if(x<x0)x0=x; if(x>x1)x1=x; if(y<y0)y0=y; if(y>y1)y1=y; }
    const bs=cs.backgroundSize.split(' ').map(parseFloat), bp=cs.backgroundPosition.split(' ').map(parseFloat); const r=lg.getBoundingClientRect();
    const sx=bs[0]/cv.width, sy=(bs[1]||bs[0])/cv.height;
    out.push({team:c.dataset.cteam, w:+r.width.toFixed(1), h:+r.height.toFixed(1), dl:+(bp[0]+x0*sx).toFixed(2), dt:+(bp[1]+y0*sy).toFixed(2),
              dr:+(r.width-(bp[0]+(x1+1)*sx)).toFixed(2), db:+(r.height-(bp[1]+(y1+1)*sy)).toFixed(2)}); }
  host.remove(); return out; }"""


def kit_checks(ck, skip, tag, rows, want_min=2):
    """K1~K5 — rows = KIT 결과(카드 여러 장). 유저캐는 아이콘이 없어 K2/K4 의 아이콘 절에서 뺀다.
       ⚠ 건너뜀 라벨에는 'K1'…'K5' 를 쓰지 않는다 — 대조의 expects 가 부분 문자열이라 건너뜀만으로 '발화'가 된다(검토)."""
    if not rows: skip(f"{tag} 카드 키트 기하 검사", "카드 없음"); return
    team_rows = [x for x in rows if not x["uc"] and x["team"]]
    ck(f"{tag} K1 카드 비율 4:5", all(abs(x["ratio"] - 0.8) <= 0.01 for x in rows), " ".join(str(x["ratio"]) for x in rows))
    if not team_rows: skip(f"{tag} 구단 아이콘 우하단 검사", "구단 카드 없음")
    else:
        def logo_ok(x):
            g = x["logo"]
            if not g or not g["img"]: return False
            want = min(48.0, max(22.0, x["cw"] * 0.20))
            return abs(g["r"] - g["b"]) <= 1.0 and g["r"] >= x["cw"] * 0.075 and abs(max(g["w"], g["h"]) - want) <= 1.5
        bad = [x for x in team_rows if not logo_ok(x)]
        ck(f"{tag} K2 구단 아이콘 우하단 등간격(right px == bottom px) · 구석에서 ≥ 7.5% · 긴 변 20%", not bad, str([(x["cw"], x["logo"]) for x in bad[:2]]))
    ck(f"{tag} K3 카드 면 = 이름 + 아이콘(등급 배지·포지션·능력치·별 없음)",
       all((not x["tier"]) and (not x["pos"]) and (not x["stats"]) and (not x["star"]) and x["nm"] for x in rows) and all(x["logo"] for x in team_rows),
       str([(x["tier"], x["pos"], x["stats"], x["star"], bool(x["nm"]), bool(x["logo"])) for x in rows[:3]]))
    def name_ok(x):
        n, g = x["nm"], x["logo"]
        if not n: return False
        if n["ovf"] > 1: return False                                   # 가로 넘침
        if n["lines"] > n["words"] or n["lines"] > 2: return False     # 낱말이 줄 중간에서 끊겼다 / 3줄
        if not n["nw"] or abs(n["font"] - name_font(x["cw"], n["nw"])) > 0.6: return False   # 글자 = 기대값(11.5% 또는 가장 긴 낱말 맞춤) — 키트 기본 7.5% 면 운다
        if n["l"] < x["cw"] * 0.075: return False                       # 구석에서 떨어져 있다
        if g and (abs(n["l"] - g["r"]) > 1.5 or abs(n["b"] - g["b"]) > 1.5): return False   # 이름 여백 = 아이콘 여백
        return True
    bad = [x for x in rows if not name_ok(x)]
    ck(f"{tag} K4 이름 좌하단(여백 = 아이콘 여백 · 구석에서 ≥ 7.5% · 글자 ≥ 9.3% · 넘침 0)", not bad, str([(x["cw"], x["nm"], x["logo"] and (x["logo"]["r"], x["logo"]["b"])) for x in bad[:2]]))
    #  v224 [사용자 지시] "뽑기 도감 덱구성에서 전반적으로 카드의 선수명 폰트 굵기를 한단계 얇게 할 것." — 900 → 700(실린 글꼴의 굵기는 400·700·900)
    wts = sorted({x["nm"]["wt"] for x in rows if x.get("nm")})
    ck(f"{tag} K9 이름 굵기 700(한 단계 얇게 — 900 이 아니다)", wts == ["700"], f"굵기 {wts}")
    teams = {}
    for x in team_rows: teams.setdefault(x["team"], x["bg"])
    if len(teams) < want_min: skip(f"{tag} 구단×등급 배경 검사", f"구단 {len(teams)}종뿐")
    else:
        ck(f"{tag} K5 구단×등급 배경(구단이 다르면 배경이 다르다 · 키트 webp)", len(set(teams.values())) == len(teams) and all("kit/bg-" in b for b in teams.values()),
           str({k: v[:50] for k, v in teams.items()}))


def main():
    fails, notes, skips = [], [], []
    def ck(name, good, detail=""):
        (notes if good else fails).append(name + ("" if good else f" — {detail}"))
    #  건너뜀 라벨에는 검사 토큰(G1~G10·K1~K7)을 쓰지 않는다 — 대조의 expects 가 부분 문자열이라 표본 0 건너뜀만으로 '발화'가 된다(검토).
    def skip(name, why):
        skips.append(name + f" — 표본 0: {why}"); fails.append(name + f" — 건너뜀(표본 0: {why})")
    srv = serve(str(ROOT), PORT)
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=find_chrome(), args=["--no-sandbox", "--disable-gpu"])
            for vname, vw, vh in VIEWS:
                ctx = br.new_context(viewport={"width": vw, "height": vh})
                pg = ctx.new_page(); errs = []; n404 = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.on("response", lambda r: n404.append(r.url) if r.status == 404 else None)
                pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(2400)
                pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){}}")
                pg.evaluate(SETUP)
                if NEG.is_("1"):
                    NEG.expects("G1 결과 카드 폭 == 도감")   # 'G1' 만 쓰면 G1m·G10 라벨과도 맞는다(부분 문자열)
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-gres .gres-grid>.card{width:96px!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("2"):
                    NEG.expects("G6")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-col .col-grid{justify-content:start!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("3"):
                    NEG.expects("G7")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='.card[data-cskin]>.cd-frame{background-image:none!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("8"):
                    NEG.expects("G7", "K5")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='.card[data-cskin]>.cd-bg{background-image:none!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("9"):
                    NEG.expects("K1")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='.card[data-cskin]{aspect-ratio:1/1!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("10"):
                    NEG.expects("K2", "K4")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='.card[data-cskin]>.cd-club{bottom:13%!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("11"):
                    NEG.expects("K3")
                if NEG.is_("18"):
                    NEG.expects("K9 이름 굵기")
                    pg.evaluate("""()=>{const st=document.createElement('style'); st.textContent='.card[data-cskin]>.nm{font-weight:900!important}'; document.head.appendChild(st);}""")
                if NEG.is_("12"):
                    NEG.expects("K4")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='.card[data-cskin]>.nm{font-size:clamp(10px,7.5cqw,20px)!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("13"):
                    NEG.expects("K2")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='.card[data-cskin]{--card-inset:clamp(6px,4cqw,12px)!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("14"):
                    NEG.expects("K7")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='.card[data-cteam]{--lg-x:0!important;--lg-y:0!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("16"):
                    NEG.expects("G11")
                    pg.evaluate("()=>document.addEventListener('click', e=>{ if(e.target && e.target.closest && e.target.closest('#card-detail-modal')) e.stopImmediatePropagation(); }, true)")
                if NEG.is_("17"):
                    NEG.expects("K8")
                    pg.evaluate("()=>{ window.ucRole = ()=>'batter'; }")
                if NEG.is_("15"):
                    NEG.expects("K6")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='.card[data-cskin]>.nm{font-size:16cqw!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("19"):
                    NEG.expects("G12")
                    pg.evaluate("""()=>{const st=document.createElement('style'); st.textContent='#s-col .col-grid{column-gap:10px!important}'; document.head.appendChild(st);}""")
                if NEG.is_("21"):
                    NEG.expects("G12")
                    pg.evaluate("""()=>{const st=document.createElement('style'); st.textContent='@media (max-width:479px){ #s-col .col-grid{column-gap:max(10px, calc((100% - 2 * var(--card-w)) / 3))!important} }'; document.head.appendChild(st);}""")
                if NEG.is_("20"):
                    NEG.expects("G13")
                    pg.evaluate("""()=>{const st=document.createElement('style'); st.textContent='@media (min-width:480px) and (max-width:599px){ #s-col .col-grid{--card-w:clamp(130px, calc((100% - 10px) / 2), 176px)!important;grid-template-columns:repeat(2, var(--card-w))!important} }'; document.head.appendChild(st);}""")
                if NEG.is_("4"):
                    NEG.expects("G5")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-col .col-grid{--card-w:104px!important;grid-template-columns:repeat(3,104px)!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("5"):
                    NEG.expects("G8")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='#s-gres .card.is-new{box-shadow:0 0 0 2px rgba(34,197,94,.55)!important}';
                        document.head.appendChild(st);}""")
                if NEG.is_("6"):
                    NEG.expects("G9")
                    pg.evaluate("()=>{ window.portraitSrc = ()=>null; }")
                if NEG.is_("7"):
                    NEG.expects("G10")
                    pg.evaluate("""()=>{const st=document.createElement('style');
                        st.textContent='@media (max-width:379px){ #card-detail-modal .cdm-card{flex:0 0 150px!important} }';
                        document.head.appendChild(st);}""")
                pg.evaluate("()=>goScreen('col')"); pg.wait_for_timeout(700)
                if vw <= 379:   # v221 G10 [사용자 지시] 도감 상세 팝업 — 모바일에서 카드 위에 이름이 겹치던 오류(첨부 43)
                    pg.evaluate("()=>openCardDetail('p114')"); pg.wait_for_timeout(500)
                    cd = pg.evaluate("""()=>{const c=document.querySelector('#card-detail-modal .cdm-card'); const nm=document.querySelector('#card-detail-modal .cdm-name');
                        if(!c||!nm) return null; const r=c.getBoundingClientRect(), n=nm.getBoundingClientRect();
                        const inner=[...c.children].reduce((m,e)=>Math.max(m,e.getBoundingClientRect().bottom),0);
                        return {cardH:Math.round(r.height), inner:Math.round(inner), cardB:Math.round(r.bottom), nameT:Math.round(n.top), flex:getComputedStyle(c).flexBasis,
                                dir:getComputedStyle(c.parentElement).flexDirection};}""")
                    pg.evaluate("()=>{ const m=document.getElementById('card-detail-modal'); if(m) m.remove(); }")
                    if not cd: skip(f"[{vname}] 상세 팝업 요소 검사", "팝업/이름 없음")
                    else:
                        ck(f"[{vname}] G10 상세 팝업 카드가 상자 안·이름 아래(≤379 세로 배치)",
                           cd["dir"] == "column" and cd["inner"] <= cd["cardB"] + 2 and cd["nameT"] >= cd["inner"] - 1 and cd["cardH"] >= 180,   # v222: 키트 4:5 카드 150×187.5(옛 287)
                           f"{cd}")
                col = pg.evaluate(COL)
                cm = pg.evaluate(COLM)
                if NEG.is_("11"): pg.evaluate(INJ11)
                col_skin = pg.evaluate(SKIN, "#s-col .col-grid .card[data-cteam]:not([data-cteam=''])")   # v222: 첫 구단 카드(유저캐는 등급 SVG 폴백)
                kit_col = pg.evaluate(KIT, "#s-col .col-grid .card")
                pg.evaluate("()=>openCardDetail('p114')"); pg.wait_for_timeout(400)
                if NEG.is_("11"): pg.evaluate(INJ11)
                kit_cdm = pg.evaluate(KIT, "#card-detail-modal .cdm-card")
                pg.evaluate("()=>{ const m=document.getElementById('card-detail-modal'); if(m) m.remove(); }")
                pg.evaluate(OPEN)
                pg.wait_for_timeout(1500)
                for _ in range(10):
                    if pg.evaluate("()=>document.getAnimations().length") == 0: break
                    pg.wait_for_timeout(200)
                m = pg.evaluate(MEAS)
                if NEG.is_("11"): pg.evaluate(INJ11)
                gres_skin = pg.evaluate(SKIN, "#s-gres .gres-grid .card[data-cteam]:not([data-cteam=''])")
                kit_gres = pg.evaluate(KIT, "#s-gres .gres-grid .card")
                if vw >= 600:   # v221: 600 미만은 도감이 2열(32-v221.css ②)이라 결과(3열)와 폭이 다르다 — 거기선 G1m
                    ck(f"[{vname}] G1 결과 카드 폭 == 도감 카드 폭",
                       m["n"] == 10 and abs(m["wmin"] - col["w"]) <= TOL and abs(m["wmax"] - col["w"]) <= TOL,
                       f"결과 {m['wmin']}~{m['wmax']} / 도감 {col['w']} (n={m['n']})")
                else:
                    ck(f"[{vname}] G1m 결과 카드는 3열 규칙 폭(104~130) · 도감 카드(2열)는 그보다 넓다",
                       m["n"] == 10 and m["wmin"] >= 104 - TOL and m["wmax"] <= 130 + TOL and col["w"] >= 130 - TOL and col["w"] > m["wmax"],
                       f"결과 {m['wmin']}~{m['wmax']} / 도감 {col['w']} (n={m['n']})")
                #  G2(.em 글자 크기 동일)는 v222 에서 퇴역 — .em 은 포트레이트 상자(font-size 0)라 비교가 동어반복이 됐다. 이름 글자는 K4.
                if vname == "embed":
                    ck("[embed] G3 710 에서 5열 2줄(스크롤 없음)", m["rows"] == 2 and not m["scrollable"],
                       f"{m['rows']}줄 scrollable={m['scrollable']}")
                if vname.startswith("phone"):
                    ck(f"[{vname}] G4 스크롤로 끝 카드까지 닿는다", bool(m["lastReach"]), f"lastReach={m['lastReach']}")
                # ── v217 G5 / G6: 도감 열 수와 정렬 ──
                if vname.startswith("phone"):
                    if not cm or cm.get("n", 0) == 0: skip(f"[{vname}] 도감 열 수 검사", "도감 카드 없음")
                    else:
                        want_cols = 3 if vw >= 480 else 2      # v225 [사용자 지시] "3열 옵션도 추가" — 480 이상 600 미만은 3열(38-v225 ⑩). 폰(360·430)은 v221 의 2열 그대로
                        ck(f"[{vname}] G5 도감 {want_cols}열(360·430: 2열 / 480~599: 3열)", cm["cols"] == want_cols,
                           f"{cm['cols']}열 lefts={cm['lefts']} 카드 {cm['w']}px / 그리드 {cm['gridW']}px")
                if vname == "legacy320" or vname.startswith("phone"):   # v221: 2열 가운데 정렬은 폰 전 뷰 — 320 은 꽉 차 동어반복, 430/580 에 여유가 있어 실제로 걸린다
                    if not cm or cm.get("n", 0) == 0: skip(f"[{vname}] 도감 정렬 검사", "도감 카드 없음")
                    else:
                        want6 = 3 if vw >= 480 else 2
                        ck(f"[{vname}] G6 {want6}열이면 가운데 정렬",
                           cm["cols"] == want6 and abs(cm["lm"] - cm["rm"]) <= ALIGN_TOL,
                           f"{cm['cols']}열 좌 {cm['lm']}px / 우 {cm['rm']}px (justify={cm['justify']}) 카드 {cm['w']}px")
                        # ── v225 G12: 간격 — 좌·우 여백이 10px 를 넘으면 좌 = 카드 사이 = 우, 아니면 카드 사이 10px ──
                        side = (cm["slm"] + cm["srm"]) / 2.0; gaps = cm.get("gaps") or []      # 화면 가장자리 ~ 카드(그리드 안의 여백 + 스크롤 컨테이너의 패딩 10px)
                        if not gaps: skip(f"[{vname}] 도감 간격 검사", f"첫 줄에 카드가 하나뿐 {cm}")
                        elif vname == "phone" and side <= 10.5: skip(f"[{vname}] 도감 간격 검사", f"430 뷰인데 화면의 좌·우 공백이 10px 를 안 넘는다({side:.1f}px) — '넘는' 쪽을 잴 표본이 없다")
                        else:
                            ck(f"[{vname}] G12 도감 열 간격(화면 기준) — 좌·우 공백 {side:.1f}px " + ("> 10px → 좌 = 카드 사이 = 우(±1px)" if side > 10.5 else "≤ 10px → 카드 사이 10px"), gap_rule(cm),
                               f"화면 좌 {cm['slm']} · 사이 {gaps} · 우 {cm['srm']}px · 카드 {cm['w']}px / 그리드 {cm['gridW']}px")
                # ── v217 G7: 스킨 레이어(도감 첫 카드 · 결과 첫 카드) ──
                cards404 = [u for u in n404 if "assets/cards/" in u]
                if not col_skin or not gres_skin:
                    skip(f"[{vname}] 카드 레이어 검사", "첫 카드 없음(도감 %s / 결과 %s)" % (bool(col_skin), bool(gres_skin)))
                else:
                    ck(f"[{vname}] G7 카드 키트 레이어(배경 webp·프레임 png)", skin_ok(col_skin) and skin_ok(gres_skin) and not cards404,
                       "도감 %s bg=%s frame=%s(%s) / 결과 %s bg=%s frame=%s(%s) / 404=%s" % (
                           col_skin["skin"], col_skin["bg"][:40], col_skin["frame"][:40], col_skin["fw"],
                           gres_skin["skin"], gres_skin["bg"][:40], gres_skin["frame"][:40], gres_skin["fw"], cards404[:2]))
                # ── v222 K6 · K7: 화면 크기와 무관한 측정(임시 상자) — 첫 뷰에서 한 번 ──
                if vname == VIEWS[0][0]:
                    nmr = pg.evaluate(NAMES)
                    if not nmr or not nmr.get("n"): skip("이름 80종 맞춤 검사", "카드 없음")
                    else:
                        ck(f"K6 이름 80종 × 폭 4종 — 줄 수 ≤ 낱말 수 · 2줄 이하 · 넘침 0 · 아이콘과 안 겹침 (n={nmr['n']})", nmr["n"] >= 320 and nmr["nbad"] == 0,
                           f"나쁜 것 {nmr['nbad']}건 {nmr['bad']} · 최소 글자 {nmr['minFont']}px · 최대 {nmr['maxLines']}줄")
                    art = pg.evaluate(ART)
                    if not art: skip("구단 아이콘 그림 영역 검사", "카드 없음")
                    else:
                        badart = [a for a in art if a.get("err") or max(abs(a["dl"]), abs(a["dt"]), abs(a["dr"]), abs(a["db"])) > 1.2]
                        ck(f"K7 구단 아이콘의 그림(알파 경계)이 요소 상자를 채운다 — 네 변 ±1.2px ({len(art)}구단)", len(art) == 8 and not badart, str(badart[:3]))
                # ── v223 G11: 상세 팝업 — 카드 밖 아무 곳을 누르면 닫힌다 (폰·PC 한 번씩) ──
                if vname in ("phone-s", "wide"):
                    pg.evaluate("()=>goScreen('col')"); pg.wait_for_timeout(500)
                    g11 = {}
                    opened = lambda: pg.evaluate("()=>!!document.getElementById('card-detail-modal')")
                    pg.evaluate("()=>openCardDetail('p114')"); pg.wait_for_timeout(450); g11["open"] = opened()
                    if g11["open"]:
                        pg.click("#card-detail-modal .cdm-card", force=True); pg.wait_for_timeout(350); g11["card"] = opened()          # 카드 그림 → 그대로
                        pg.click("#card-detail-modal .cd-team", force=True); pg.wait_for_timeout(500)
                        g11["team"] = pg.evaluate("()=>!!document.getElementById('team-info-modal')"); g11["afterBtn"] = opened()          # 버튼 → 제 일, 닫지 않음
                        pg.evaluate("()=>{ const t=document.getElementById('team-info-modal'); if(t) t.remove(); }"); pg.wait_for_timeout(200)
                        if opened(): pg.click("#card-detail-modal .cdm-name", force=True); pg.wait_for_timeout(450)
                        g11["name"] = opened()                                                                                              # 카드 밖(이름) → 닫힘
                        pg.evaluate("()=>{ const m=document.getElementById('card-detail-modal'); if(m) m.remove(); openCardDetail('p114'); }"); pg.wait_for_timeout(450)
                        pg.mouse.click(3, 3); pg.wait_for_timeout(450); g11["backdrop"] = opened()                                         # 어두운 바깥 → 닫힘
                        pg.evaluate("()=>{ const m=document.getElementById('card-detail-modal'); if(m) m.remove(); }")
                    ck(f"[{vname}] G11 상세 팝업 — 카드 그림은 그대로 · 카드 밖(이름)·어두운 바깥은 닫힘 · 안쪽 버튼은 제 일",
                       g11.get("open") and g11.get("card") is True and g11.get("team") is True and g11.get("afterBtn") is True and g11.get("name") is False and g11.get("backdrop") is False, str(g11))
                # ── v223 K8: 유저캐 전용 포트레이트(능력이 높은 쪽) · 전용 배경 ──
                if vname == VIEWS[0][0]:
                    UC = """async (st)=>{ const load=u=>new Promise(r=>{ const i=new Image(); i.onload=()=>r([i.naturalWidth,i.naturalHeight]); i.onerror=()=>r([0,0]); i.src=u; });
                        const keep=Object.assign({}, G.player.userChar); Object.assign(G.player.userChar, st);
                        const host=document.createElement('div'); host.style.cssText='position:fixed;left:-6000px;top:0;width:200px'; document.body.appendChild(host);
                        host.innerHTML=cardHTML(G.player.userChar); const c=host.querySelector('.card'); c.style.width='165px';
                        const im=c.querySelector('.em img'); const bg=getComputedStyle(c.querySelector('.cd-bg')).backgroundImage;
                        const out={src:im?im.getAttribute('src'):null, role:im?im.dataset.ucrole:null, por:!!(im&&im.classList.contains('por')), nat:im?await load(im.getAttribute('src')):[0,0],
                                   bgUc:/userchar\\/uc-bg/.test(bg), club:!!c.querySelector('.cd-club'), star:/[★☆⭐]/.test(c.textContent)};
                        host.remove(); Object.assign(G.player.userChar, keep); return out; }"""
                    ucP = pg.evaluate(UC, {"def": 40, "atk": 20, "spd": 22})     # 투수 능력 우위(40 > 21)
                    ucB = pg.evaluate(UC, {"def": 20, "atk": 30, "spd": 28})     # 타자 능력 우위(20 < 29)
                    ucT = pg.evaluate(UC, {"def": 25, "atk": 20, "spd": 30})     # 같다(25 == 25) → 타자
                    okc = lambda u, role: bool(u) and u["role"] == role and ("uc-" + role) in (u["src"] or "") and u["por"] and u["nat"] == [1122, 1402] and u["bgUc"] and not u["club"] and not u["star"]
                    ck("K8 유저캐 포트레이트 — 능력이 높은 쪽(투수 40>21 · 타자 20<29 · 같으면 타자) · 1122×1402 · 전용 배경 · 아이콘 없음",
                       okc(ucP, "pitcher") and okc(ucB, "batter") and okc(ucT, "batter"), f"투수 {ucP} / 타자 {ucB} / 동률 {ucT}")
                # ── v222 K1~K5: 카드 키트 기하 — 도감 · 결과 · 상세 팝업 · (덱 풀은 G9 뒤) ──
                kit_checks(ck, skip, f"[{vname}] 도감", kit_col)
                kit_checks(ck, skip, f"[{vname}] 결과", kit_gres)
                kit_checks(ck, skip, f"[{vname}] 상세", kit_cdm, want_min=1)
                # ── v221 G8: 결과 신규 카드 초록 링 없음(배지는 유지) ──
                nr = pg.evaluate(NEWRING)
                if not nr: skip(f"[{vname}] 신규 카드 링 검사", "is-new 카드 없음")
                else: ck(f"[{vname}] G8 결과 신규 카드 초록 링 없음 · 'n' 배지 유지", (not nr["green"]) and nr["badge"], str(nr))
                # ── v221 G9: 포트레이트 — 도감 · 결과 · 덱(슬롯·풀) ──
                p_gres = pg.evaluate(POR, "#s-gres .gres-grid .card")
                p_col = pg.evaluate(POR, "#s-col .col-grid .card")
                pg.evaluate("()=>goScreen('deck')"); pg.wait_for_timeout(600)
                p_slot = pg.evaluate(POR, "#s-deck .dslot.filled")
                p_pool = pg.evaluate(POR, "#s-deck .pool-grid .card")
                if NEG.is_("11"): pg.evaluate(INJ11)
                kit_checks(ck, skip, f"[{vname}] 덱풀", pg.evaluate(KIT, "#s-deck .pool-grid .card"))
                por404 = [u for u in n404 if "assets/portraits/" in u]
                def por_ok(p): return bool(p) and p["n"] > 0 and p["por"] == p["n"]   # v223: 유저캐도 전용 포트레이트 — '유저캐 하나는 빼고' 허용치를 없앤다 [검토]
                if not (p_col and p_col["n"]) or not (p_gres and p_gres["n"]) or not (p_slot and p_slot["n"]):
                    skip(f"[{vname}] 포트레이트 검사", "카드 없음(도감 %s / 결과 %s / 덱 슬롯 %s)" % (p_col and p_col["n"], p_gres and p_gres["n"], p_slot and p_slot["n"]))
                else:
                    ck(f"[{vname}] G9 포트레이트(도감·결과·덱 슬롯·덱 풀) — 유저캐 빼고 전부 img.por 로드 · 404 없음",
                       por_ok(p_col) and por_ok(p_gres) and por_ok(p_slot) and por_ok(p_pool) and not por404,
                       "도감 %s / 결과 %s / 슬롯 %s / 풀 %s / 404 %s" % (p_col, p_gres, p_slot, p_pool, por404[:2]))
                if vname == "phone-l":      # ── v225 G13: 3열 단계 — 창 폭을 훑으며 도감의 열 수를 센다(다른 검사가 끝난 뒤, 이 뷰의 마지막에) ──
                    pg.evaluate("()=>goScreen('col')"); pg.wait_for_timeout(700)
                    seq = []
                    gapbad = []
                    for w_, want_ in ((382, 2), (390, 2), (412, 2), (440, 2), (479, 2), (480, 3), (540, 3), (599, 3), (600, 4)):
                        pg.set_viewport_size({"width": w_, "height": vh}); pg.wait_for_timeout(450)
                        c_ = pg.evaluate(COLM); seq.append((w_, want_, (c_ or {}).get("cols")))
                        if w_ < 600 and c_ and c_.get("n") and not gap_rule(c_): gapbad.append((w_, c_.get("slm"), c_.get("gaps"), c_.get("srm")))
                    pg.set_viewport_size({"width": vw, "height": vh}); pg.wait_for_timeout(450)
                    if any(got is None for _w, _want, got in seq): skip(f"[{vname}] 도감 열 단계 검사", f"도감 카드 없음 {seq}")
                    else:
                        ck(f"[{vname}] G13 도감 3열 단계 — 창 폭 382~479: 2열 → 480·540·599: 3열 → 600: 4열(2열에서 바로 4열로 넘어가지 않는다)", all(got == want_ for _w, want_, got in seq), str([(w_, got) for w_, _want, got in seq]))
                        ck(f"[{vname}] G12 도감 열 간격(화면 기준) — 창 폭 382~599 를 훑어도 같은 규칙(390: 12.7 ×3)", not gapbad, f"어긋난 폭 (폭, 좌, 사이, 우) {gapbad[:4]}")
                ck(f"[{vname}] JS 오류 0", not errs, str(errs[:2]))
                ctx.close()
            br.close()
    finally:
        srv.shutdown()
    print("\n".join("  ✅ " + n for n in notes))
    if skips: print("\n".join("  ⏭ " + s for s in skips))
    if fails: print("\n".join("  ❌ " + f for f in fails))
    if NEG.on:
        raise SystemExit(NEG.verdict([f.split(" — ")[0] for f in fails]))
    if fails:
        print(f"\n═══ 통과 {len(notes)} / 실패 {len(fails)} ═══"); return 1
    print(f"\n═══ 전부 통과 ({len(notes)}항목) ═══"); return 0


if __name__ == "__main__":
    sys.exit(main())
