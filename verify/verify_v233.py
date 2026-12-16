#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v233.py — v233 [사용자 지시 24차] 대전 준비(게임 시작 전) 화면의 계약 — 팀 틀 가로 닻(블루 왼끝 · 레드 오른끝) · 사용자 배치(배치 편집기) · 몸통 가림 허용
(src/15-faceoff.js · styles/44-v232.css ① · styles/45-v233.css ① — 45 는 선수 틀의 가로 닻만).

  24차(2026-10-20): "보냈다. 다만 mo, pcp, pcw 각각에서 화면 크기가 커질 수록 선수 무리는 가운데 남겨지고 화면만 좌우로 넒어지는 느낌이다.
   같은 묶음 안에서 화면 크기가 커질 경우, 선수 무리는 블루팀은 좌측으로, 레드팀은 우측으로 끝단에 붙은 채로 커질 것."
  → (1) 틀 닻(F1 · F15 · F16 '기하'): 블루 틀(#fo-c1) 왼끝 = 0 · 레드 틀(#fo-c2) 오른끝 = vw. 틀 크기(bw × hb — 모드의 가로세로비 · 화면 안 contain)와 세로 자리(가운데)는
        v232 그대로라 두 틀은 크기 · 위끝이 같다(v232 '틀 둘 같음' = 같은 사각형 → v233 = 같은 크기 + 같은 위끝). 사선 · VS · 대치선 · 효과 자르기는 v232 그대로
        가운데 상자 기준(F14 · F16) — 블루는 왼쪽 · 레드는 오른쪽으로 비켜 사선에서 더 멀어진다. 화면 가로세로비 ≤ 모드의 A0(bw = vw)면 두 틀과 상자가 겹친다 —
        닻이 보이는 본 뷰 = 320×568 · 375×667 · 768×1024(phone) · 1366×660 · 1280×540 · 1920×1080(pcw). pcp 본 뷰(600×740 · 710×800 · 900×1000)는 A ≤ A0 .9 라 겹치고
        1280×800 · 1024×768 도 겹친다(1280/800 = A0 1.6 · 1024×768 은 hb 가 폭에 묶인다) — pcp 의 닻은 모드 경계 탐침 999×1000 의 '기하' 가 본다.
    (2) 사용자 배치(F17 · F18 · F5(c)): 배치 편집기로 받은 칸(src/15-faceoff.js FO_SLOTS — 팀마다 제 틀 단위). 크기 = 이 검증기의 표 SIZES[모드][팀][역할](사용자가 고른
        팀마다의 크기 — 선발 · 지명타자가 가장 큰 둘이지만 같을 필요는 없다) · 무리 모양 상한 SPREAD_MAX · ELONG_MAX(모드마다) · 보이는 몫 하한 VIS_MIN · 최악 덱 WORST_DECK 은
        새 배치표로 다시 받는다(머리의 자리표 '@@FILL v233' — None 이면 그 표본은 '미설정' 으로 FAIL · 조용히 통과하지 않는다).
    (3) 몸통 가림 허용(24차 계약 갱신 — 사용자가 고른 배치): 몸통은 글자 판(닉네임 · AI 상대 · 구장 판 · 게임 시작) · VS 아래에 있어도 된다 — F5(b) '글자 판' 절 ·
        F14 'VS' 절을 뺐고 F5(c) 보이는 몫의 가림에서 글자 판을 뺐다. 얼굴은 여전히 아무것에도 안 가린다(F6 그대로 — 글자 판 · .fo4-vs · .fo4-line 등 층 · 앞 선수).
    (4) 원점(v233): 선수의 인라인 left/top 은 제 팀 틀(.fo3-players — 담는 블록) 기준이라, 선수를 다루는 격자(F5 · F13 · F14 표본) · 틀 단위 가운데(F18) · 칸 자리(덤프) ·
        보이는 곳 · 그린 뒤 대조의 옮김은 모두 그 선수 팀 틀의 원점으로 잰다(v232 는 상자 하나). 화면끼리 견주는 것(층 · 글자 판 · 얼굴 점)은 화면 px ·
        사선 띠(F14)는 가운데 상자에서 푼 화면 직선 — v232 그대로.
  23차 이전의 계약(테마 층 · 사선 띠 · 얼굴 안 가림 · 한 무리 · 번짐 규칙 · 글꼴 · 시선 표 · 닉네임 좌상단/우하단 · 네임택 없음)은 그대로다(verify_v232 에서 옮겨 왔다).

화면 모드 — 이 검증기는 뷰포트 W×H(A = W/H)로 기대 모드를 따로 정한다: W ≥ 600 · A ≥ 1 → pcw · W ≥ 600 · 0.8 ≤ A < 1 → pcp · 그 밖 → phone(제품의 --fo-mode 를 기대값으로 쓰지 않는다).
  상자(이 검증기의 표 MODES — 제품의 --A0 · FO_SLOTS · 인라인 변수를 쓰지 않는다): 가로세로비 A0 = .5 / .9 / 1.6 · 틀 단위 BW×BH = 100×200 / 90×100 / 160×100 ·
    hb = min(vh, vw/A0) · bw = A0·hb(≤ vw) · 틀 단위 u = bw/BW px(두 팀 같음).
    가운데 상자(사선 · VS · 대치선 · 효과 자르기) = ((vw − bw)/2, (vh − hb)/2, bw, hb).
    팀 틀(v233 — 선수 칸의 원점): 블루(#fo-c1 · home) = (0, (vh − hb)/2, bw, hb) · 레드(#fo-c2 · away) = (vw − bw, (vh − hb)/2, bw, hb).
  사선 = 가운데 상자의 yl → yr(phone · pcp .76 → .32 · pcw .94 → .16)을 화면 끝까지 늘인 직선. 보이는 곳(F5 · F15) = 선수의 제 팀 틀 ∩ 화면(팀마다 — v232 는 상자 ∩ 화면).
  층의 픽셀 = 계산된 background-image 를 new Image 로 풀어 background-size/position 대로 그 층의 로컬 상자에 놓고(회전한 대치선은 계산된 2D 행렬 · 원점으로 화면 점을 되돌린다 —
    네 모서리의 외접 상자가 getBoundingClientRect 와 0.75px 안이어야 해석 성공) · 실효 알파 = 그림 α/255 × 계산된 불투명도(조상까지) · clip-path 는 계산된 polygon 의 점마다
    그 층 안에 잠깐 둔 absolute 탐침의 left/top 으로 px 를 풀어(퍼센트 · calc) 점이 다각형 안일 때만 센다.
  칸 = .fo3-p 사각형 · 칸 폭(틀 단위) = 칸 폭 ÷ u · 그려진 칸 = 칸 안에 contain · 아래 가운데로 그려진 원화 사각형.

검사(뷰 16 — 폰 7 · pcp 4 · pcw 5 × 덱 구성 7 = 112 표본 · F1 은 + 정적 1 = 113 · F7 은 + 정적 1 + 맞춤 탐침 3(새 페이지 · 글꼴 1.2초 늦춤 · 긴 라틴 닉네임) = 116 · F16 은 + 모드 경계 탐침 10 = 122 · F18 은 7명 팀이 있는 덱 구성 5 × 16 = 80
    · F8 · F11 은 뷰마다 16 + 동작 줄이기 2 = 18):
  덱 구성 — 7·7 시안 명단 · 6·5 · 5·6 · 긴 이름 + 긴 닉네임 + 칭호 · 유저캐 지명타자 · 최악 덱(v233 배치표의 실제 원화 조합 최악 — 머리의 WORST_DECK · 배치표가 바뀌면 다시 고른다)
    · 왼쪽을 보는 원화(예외 — 홈 선발 p111 · 불펜1 p103 / 원정 선발 p125).
  F1 한 화면 — #s-faceoff = 화면(±1px) · 무대 = 화면(±1px) · 보드 = 무대(±1px) · 틀 = 위 팀 틀 공식(팀마다 ±1.5px) · 두 틀의 크기(±1px) · 위끝(±1px) 같음 · 스크롤 · 가로 넘침 없음
     · '게임 시작' 이 화면 안에서 눌린다. 절: '틀'(팀 틀 공식 · 크기 · 위끝 — 증인용).
     정적 1회: styles/44-v232.css 의 '#s-faceoff{' 규칙에 height:100vh 가 height:100dvh 보다 앞(dvh 를 모르는 브라우저의 대체값 — v233 에도 그 규칙은 44-v232.css 에 있다).
  F2 선수 — 홈 · 원정 그림 수 = 덱의 선수 수 · 전부 디코드.
  F3 그림 비율 — contain · 아래 가운데 · img 상자 = 칸 상자 · image-rendering auto · 칸 높이 = 1.25 × 폭(±1px — '칸 비율' 절).
  F4 네임택 없음 — 이름표 요소 0 · 허용된 글자 판 밖 글자(글자 노드 · ::before/::after)가 그려진 원화와 겹치지 않는다(v231 그대로).
  F5 원화 전체 — (a) 번짐 규칙: 얼굴 띠(그려진 칸 x .36~.64 · y .38~.56)가 보이는 곳(제 팀 틀 ∩ 화면) 안 · 여백 ≥ 1u(−0.5px) · 그려진 사각형이 보이는 곳을 왼 · 오른 · 아래로
       칸 폭 25%(+1px)까지 · 위 1px 까지(절은 방향마다 — '얼굴 띠' · '번짐-왼' · '번짐-오른' · '번짐-아래' · '번짐-위')
     (c) 보이는 몫 ≥ VIS_MIN(머리의 자리표 — None 이면 표본마다 'VIS_MIN 미설정' 으로 FAIL) · 불투명 표본 = α > 128 · 0.5u 제 팀 틀 원점 격자 — 가림 = 앞에 선 선수(팀 층 먼저 —
       층은 쌓임 맥락이라 원정 층 전체가 홈 위 · 같은 층은 제 z) · 선수 위 층 중 실효 알파 > .5(자르기 안)인 것 — 단 반투명 효과 층 .fo4-front 는 빼고(그 가린 몫은 끝의 '참고' 에만)
       · 보이는 곳 밖 표본도 가림 · 글자 판은 가림이 아니다(24차 — 글자 판 아래 불투명 표본 수는 상세의 '참고' 에만) · 페이지 쪽 보이는 곳 = 이 검증기의 보이는 곳(팀마다 ±0.5px). 절: '보이는 몫'.
     (b) 는 v233 에서 뺐다(v232 '글자 판' 절 — 불투명 표본이 글자 판 아래에 없다 · 24차에 몸통은 글자 판 아래 있어도 된다).
  F6 얼굴 — 얼굴 다섯 점이 글자 판 · 앞 선수의 불투명 픽셀 · 선수 위 층(.fo4-line · .fo4-vs 등 — 실효 알파 > .5 이고 그 층의 clip-path 다각형 안)에 가리지 않는다
     · v234(25차 "지명타자와 선발투수의 얼굴은 가려지면 안 된다"): 두 별(선발 · 지명타자)은 얼굴 전체 상자(STAR_PTS — 블루 u .28~.82 · 레드 u .18~.72 · v .36~.70 · 7 × 6 점)도 같은 셋에 안 가린다(절 '별 얼굴').
     · 층 해석 실패 0 · 알파 샘플러 오류 0. 절: '층' · '글자 판' · '앞 선수'(v232 그대로 — 24차에도 얼굴은 안 가린다).
     · v235: 글자 판의 '게임 시작' → PLAY BALL — 사각형이 아니라 그 그림의 불투명(α > 128 — 화면에 그려진 버튼 그림 위치로)이 가림이다(쐐기 모양 · 숨쉬기는 가장 큰 순간에 세워 잰다).
     반투명 장식 줄기 .fo4-front(z 30 · 불투명도 .8 — 팩의 '선수 앞' 효과)는 F6 에서도 뺀다(23차 계약 갱신) — 앞 효과가 얼굴 점에 걸린 수는 '참고' 에만
     (그 층의 실효 알파 > .5 · 자르기 다각형 안 = 블루 효과는 사선 위에서만 · 레드는 아래에서만).
  F7 글자 — 닉네임 = G.player.name · 좌상단 · 칭호 · AI 상대 우하단(버튼과 안 겹침) · 구장 판(이 검증기의 표 · 넘침 없음) · 금지 문구 없음 ·
     글꼴 절(v232): .fo3-tnm 전부의 계산된 font-family 첫 이름이 CallupDisplay · document.fonts.ready 뒤 document.fonts.check('20px CallupDisplay') 참
       · document.fonts 에 CallupDisplay 글꼴이 'loaded' 로 있다(check 는 없는 글꼴에도 참을 돌려준다 — 실측) · 그 @font-face 의 src 가 assets/BlackHanSans-Regular.ttf
       · 캔버스 measureText 로 'CallupDisplay, monospace' 와 'monospace' 의 폭이 다르다(실제로 그 글꼴로 그려진다).
     정적 1회: assets/BlackHanSans-Regular.ttf(TrueType 머리) · assets/BlackHanSans-OFL-License.txt(SIL OPEN FONT LICENSE) 가 있다.
  F8 게임 시작 — 진짜 더블클릭에 startGamePlay 1회 · 동작 줄이기 두 뷰에서 버튼이 제자리(v231 그대로).
     v235(26차 "가운데 vs가 무언가 힘찬 이펙트와 함께 플레이볼 버튼으로 변경"): 버튼 = PLAY BALL(.fo3-pb — 그림 assets/pb/p2.webp · 이름 'PLAY BALL'). 아래 '게임 시작' 알약은
       화면에서 숨긴다(DOM 에는 남는다 — 자동 검사 enter_game). 표본은 등장 연출을 끝낸 최종 그림(FaceoffFX.finish — 등장 · 연출 경로는 verify_v235).
  F9 고화질 · F10 구장 썸네일 · F11 자바스크립트 오류 0 — v231 그대로.
  F12 시선 — 이 검증기의 표(FACING: p103 · p111 · p125 = 'L' · 나머지 키트 · 유저캐 'uc' = 'R')로: 블루는 'L' 만 거울 · 레드는 'R' 만 거울(거울 = 계산된 transform matrix(-1,…))
     · 제품 data-face 도 표와 같다. 절: '시선'.
  F13 한 무리 — 팀마다 불투명 접촉 그래프(0.5u 제 팀 틀 원점 격자 · 문턱 max(6, 작은 쪽 불투명 표본 × 1%))가 하나로 이어지고 외톨이가 없다.
  F14 사선 — 블루 원화의 불투명 표본(1u 제 팀 틀 원점 격자 → 원화마다 최악값 둘레 1.5u 안 표본의 ±1u 를 ≤ 0.5px 격자로 다시 — 정밀 최악값)이 사선(가운데 상자에서 푼 화면 직선)에서
     위로 수직 ≥ 0.0125·hb − 0.5px · 레드는 아래로 같은 만큼. 절: '띠'.
     v233 에서 'VS' 절(그린 원화의 불투명 표본이 .fo4-vs 요소 사각형 안에 없다)을 뺐다 — 몸통은 VS 아래여도 된다(24차) · VS 안 불투명 표본 수(0.5px 제 팀 틀 원점 격자)는 상세의 '참고' 에만.
  F15 틀 닻 · 테두리(v233) — 블루 틀 왼끝 = 0 · 레드 틀 오른끝 = vw(±1px) · 둘 다 세로 가운데(위 · 아래 여백 같음 ±1px) · 원화마다 F5(a) 의 번짐 규칙(보이는 곳 = 제 팀 틀 ∩ 화면).
     절: '블루 닻' · '레드 닻' · '세로 가운데' · '번짐 규칙'(v232 '틀이 화면 가운데' 를 바꿨다).
  F16 화면 모드 · 테마(모든 뷰) — 절:
     '모드' 계산된 --fo-mode · --BW/--BH = 기대 모드의 것 · '기하' F1 과 같은 틀 기하(팀 틀 공식 · 크기 · 위끝)
     '층 순서' 보드 자식 DOM 차례 · 계산된 z-index · 불투명도가 위 목록 그대로(±0.001) · 글자 z(닉네임 · AI · 구장 판 50 · 버튼 55)
     '구장' .fo4-stadium 그림 = phone · pcp: fo4-stadium-mobile.webp · pcw: fo4-stadium-pc.webp · background-size cover · 무대 전체 · 디코드
     '그림' 층마다 assets/faceoff3/fo4-*.webp 의 제 그림 하나 · 디코드 · 효과 넷은 무대 전체에 background-size 100% 100%(그림 사각형 = 무대 ±1px) · 변환 없음
        · 문서의 스타일 규칙 · #s-faceoff 의 계산된 배경 어디에도 'faceoff2' 가 없다
     '사선 자르기' 효과 넷의 clip-path 다각형(풀린 px)이 블루 = {(0,0) (vw,0) (vw,yW) (0,y0)} · 레드 = {(0,y0) (vw,yW) (vw,vh) (0,vh)}(±1.5px · y0/yW = 사선을 x = 0 · vw 로 늘인 값)
     '대치선' 둘 다: 회전각(계산된 행렬) = atan2((yr − yl)·hb, bw)(±0.3°) · 배율 1(±0.01) · 가운데 = (가운데 상자 가운데 x, 사선 가운데 ∓ 0.004·hb)(±1.5px — 블루 위 · 레드 아래)
        · 높이 0.08·hb(±1px) · 폭 vw ÷ cos(각) × 1.12(±2px) · 제 그림 · 100% 100%
     'VS' 가운데 = (가운데 상자 가운데 x, 그 x 의 사선 y)(±1.5px) · 높이 = vsh·hb(.13 · .14 · .18 — ±1px) · 폭 = 높이 × 249/281(±1px) · fo4-vs.webp · contain
     '글자 자리' 닉네임(칭호 포함) 좌상 사분면 · AI 상대 우하 사분면 · 게임 시작 가로 가운데(±2px) · 아래 끝이 화면 아래 15% 안.
     v235: 'VS' 절 — VS 는 숨김(visibility hidden · 불투명도 0 — PLAY BALL 로 바뀌었다) · 자리 · 크기 · 그림(계산된 배경)은 그대로 위 기대 + PLAY BALL 가운데 = VS 가운데(±1.5px)
        · 레이아웃 크기 = VS 폭 × 1.8 × 2(시안 크기 1 × 사용자 2배) — 화면 폭 94% · 높이 50% 를 넘으면 그 비로 줄인다(±1px) · 그림 p2.webp 디코드.
       '글자 자리' 의 게임 시작 → PLAY BALL: 가로 가운데(±2px) · 세로 가운데 = 그 x 의 사선 y(±2px). 층 순서: 보드 자식 끝에 뒤 캔버스(z 42) · 앞 캔버스(z 50) · PLAY BALL(z 46).
     모드 경계 탐침(원화 표본 없이 '모드' · '기하' 만): 568×320 · 599×600 · 599×599 · 790×1000 → phone · 800×1000 · 999×1000 → pcp · 600×600 · 800×600 · 1000×1000 · 1040×800 → pcw.
  F17 크기(v233 — 사용자 표) — 이 검증기의 표 SIZES[모드][팀][역할](칸 폭 · 틀 단위 — 머리의 자리표 · 그 모드에 None 이 하나라도 있으면 표본은 'SIZES 미설정' 으로 FAIL). 절:
     '칸 폭' 모든 칸 폭(틀 단위) = SIZES ± 0.3u · '그린 높이' 그린 원화 높이 ≥ SIZES·1.25·min(1, 0.8 ÷ (nw/nh)) − 0.3
     · '대 둘' 팀마다 선발 · 지명타자 밖 모든 칸 폭 ≤ min(선발, 지명타자) − 0.25u(잰 값 — BIG_GAP).
     v232 의 FLOOR · TM/TS 배수 · '차이' · '대 픽셀' 절은 뺐다(크기는 사용자의 표 그대로 — 선발 · 지명타자가 같을 필요도 없다).
  F18 무리 모양(7명 팀이 있는 덱 구성만 · 팀마다 · 뷰마다) — 그린 사각형 가운데들(제 팀 틀 단위 — 같은 모드의 뷰끼리 같은 값): '퍼짐' 무게중심까지 평균 거리 ÷ L ≤ SPREAD_MAX[모드] ·
     '길쭉' 가운데들의 공분산(모집단) 고윳값 λ1 ≥ λ2 로 √(λ1/λ2) ≤ ELONG_MAX[모드](λ2 ≈ 0 이면 무한대 — 가로든 비스듬하든 한 줄로 늘어선 무리는 운다) · L = 그 팀 선발 칸 폭(틀 단위).
     두 상한은 머리의 자리표 — 그 모드에 None 이면 'F18:미설정' 으로 FAIL. 참고: v231 이 지적받은 폰 레드 = 퍼짐 0.825 · 길쭉 3.40.
  (그 밖) 참고 — 모드별 보이는 몫 최소 · 앞 효과 층(.fo4-front)이 가린 몫 최대 · 앞 효과가 얼굴 점에 걸린 수 · 사선까지 가장 가까운 정밀 거리 · 번짐 최대 · 칸 폭 어긋남 최대(SIZES 대비) ·
     칸 폭 최소 · 그린 높이 여유 최소 · F18 퍼짐 · 길쭉 최대 · 긴 닉네임 맞춤(보고만).
  표 일관성(v233 — 브라우저를 열기 전 한 번 · 어긋나면 '대조 표 일관성' FAIL · 대조 모드면 낡음 43): 아래 대조 목록(괄호 밖 이름) = NEGM 의 열쇠(정확히) · 뺀 대조는 NEGM 에 없고
     '뺀 대조' 줄에 있다 · 증인 · 뷰 · 덱 구성 표의 열쇠 ⊂ NEGM · 대조가 노린 검사 이름이 검사 이름표(NAMES)에 있다 · SIZES 가 다 채워진 팀은 '대 둘'(다른 칸 ≤ min(선발, 지명타자) − 0.25)을 지킨다.
음성 대조 V233_NEGCTRL(각각 위 검사 하나가 울어야 한다 — 기본 대조 뷰는 폰 390×844 · pcp 710×800 · pcw 1280×800 × 시안 명단 · 긴 이름):
  scroll · novh(정적) — F1 · crop · pixelated — F3 · plate · caption(post) · pseudo — F4 ·
  vislow · bleedover(post) · bleedtoo(post) · bleedside(post) · bleedup(post) — F5 ·
  facecover(post) · lineface(post — 블루 대치선의 진한 획 픽셀이 홈 얼굴 점에 오게 그 층을 화면에서 옮긴다 · 증인 F6 '층' 절)
    · pbface(post — v235 새 · v233 의 vsface 를 대신: VS 는 숨었다 — PLAY BALL 가운데를 홈 선발 얼굴 점 (.5, .44) 에 오게 옮긴다 · 증인 F6 '글자 판' 절 — 얼굴은 PLAY BALL 아래에 안 된다)
    · starcover(post — v234 새: 홈 팀원 하나를 맨 앞으로 올려 홈 별(선발 · 지명타자) 얼굴 상자의 볼 · 턱만 덮게 옮긴다 — 다섯 점은 피한다 · 증인 F6 '별 얼굴' 절 · '앞 선수' 절은 조용) — F6 ·
  oldtext · venueoverflow · nofont(@font-face 규칙을 지운다) · nofamily(.fo3-tnm 글꼴을 Noto 로) · fontrace(맞춤 탐침만) — F7 · nostart · rmshift — F8 · lowres · hqtable — F9 · thumb — F10 ·
  noflip · facingexc(post — 왼쪽을 보는 홈 원화의 거울을 벗긴다 · 예외 덱 구성에서만) — F12 · apart · cornertouch(post) — F13 · seam · bandcross — F14 ·
  center(v233 새 — 두 틀을 가운데 상자로 되돌린다 · 틀 ≠ 상자인 뷰 768×1024 · 1366×660 에서만) · awayleft(v233 새 — 레드 틀만 왼끝 0 · 1366×660) — F15 ·
  pcmode · modethresh(pcp 문턱 4/5 → 7/8 — 0.8 ≤ A ≤ 0.875 를 phone 기하로) · lineoff · noclip · zswap · stadiumswap · vsoff · pboff(v235 — PLAY BALL 을 상자 높이 5% 아래로) · f2ref · nickclip — F16 ·
  (v235: F8 의 두 대조는 PLAY BALL 로 — 그림을 지운다 · 옛 방식 left 50% + translateX(−50%) 가운데 맞춤)
  small · squat · bigthree(홈 포수 칸 = 선발 칸 — 대 둘 절) · sizegap(홈 불펜 칸 = 선발 × 0.53 — 칸 폭 절) — F17 · flatred(post — 원정 7명을 한 가로줄로) — F18.
  그린 뒤 거는 대조(post)는 실측 자리로 건다 — 걸 자리가 없으면 그 표본은 'SKIP' 으로 FAIL 하고 대조는 낡음(43). 선수를 옮기는 대조는 제 팀 틀 원점 · 제 팀 틀 단위로 옮긴다(v233).
  노린 절 증인(NEG_WITNESS): 라벨은 다른 절로도 울 수 있다(상위 집합) — 옮긴 선수(post 의 who) 또는 표본 전체(WIT_ALL)의 절별 판정을 모아
    울어야 할 절이 울고 조용해야 할 절이 조용한 표본이 하나도 없으면 낡음 43.
  자리표가 None 인 채로 그것에 기대는 대조(small · squat · bigthree · sizegap → SIZES · vislow → VIS_MIN · flatred → ELONG_MAX)를 걸면 낡음 43 — 늘 우는 검사는 대조를 증명하지 못한다.
  v235 에서 바꾼 대조: vsface → pbface(VS 가 PLAY BALL 로 바뀌어 숨는다 — 같은 얼굴 계약을 버튼으로).
  v233 에서 뺀 대조: uicover(F5 '글자 판' 절이 없어졌다 — 24차 몸통 가림 허용) · vsbox(F14 'VS' 절이 없어졌다 — 같은 까닭).
  v231 에서 뺀 대조: anchor · linesgap · nomask · bgsmall · halo(옛 빛줄기 층이 없어졌다). 23차 계약 갱신으로 fxface(앞 효과 층 → 얼굴)는 lineface 로 바꿨다(앞 효과는 F6 에서 빠졌다).
사용: python verify/verify_v233.py [port]   (V233_VIEWS=390x844,1366x660 — 개발용 뷰 거르기: 부분 실행은 끝에 FAIL 하나를 더해 게이트가 되지 않는다)
  V233_DUMP=경로.json — 표본마다 판정 · 상세 · 참고 값(칸 자리 · 무리 가운데는 제 팀 틀 단위)을 JSON 으로 남긴다(배치표 보정용 · 검사에는 영향 없음)."""
import sys, json, re, os, math
import time
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "verify"))
from _chrome import find_chrome
from _game_harness import serve, SETUP
from _negctrl import Control
from playwright.sync_api import sync_playwright

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8984
# 뷰: 폰 7(768×1024 는 폭 600↑ 이지만 가로세로비 0.75 < 0.8 이라 phone) · pcp 4(600×740 = A .81 · 710×800 = 엠팍 임베드 · 900×1000 · 990×1000 — v233 닻이 보이는 pcp) · pcw 5
#   v233 닻이 보이는 뷰(bw < vw — 팀 틀 ≠ 가운데 상자): 320×568 · 375×667 · 768×1024 · 1366×660 · 1280×540 · 1920×1080. 나머지는 A ≤ A0 라 셋이 겹친다
#   (pcp 는 990×1000 — A .99 > A0 .9 라 레드 틀이 상자보다 4.5u 오른쪽 — 를 v233 에 더했다. 나머지 pcp 본 뷰는 겹친다)
VIEWS = [(360, 800, 3), (390, 844, 3), (320, 568, 2), (375, 667, 2), (430, 932, 3), (412, 915, 3), (768, 1024, 1),
         (600, 740, 1), (710, 800, 1), (900, 1000, 1), (990, 1000, 1),
         (1024, 768, 1), (1280, 800, 1), (1366, 660, 1), (1280, 540, 1), (1920, 1080, 1)]
# 이 검증기의 모드 표(styles/44-v232.css 머리 주석의 설계 · 45-v233.css 의 틀 닻을 따로 적었다 — 제품의 --A0 · --yl/--yr · --vsh 를 기대값으로 쓰지 않는다)
MODES = {"phone": {"A0": .5, "BW": 100, "BH": 200, "yl": .76, "yr": .32, "vsh": .13},
         "pcp": {"A0": .9, "BW": 90, "BH": 100, "yl": .76, "yr": .32, "vsh": .14},
         "pcw": {"A0": 1.6, "BW": 160, "BH": 100, "yl": .94, "yr": .16, "vsh": .18}}
SEAM_CLEAR = 0.0125                 # F14 — 사선에서 원화까지 수직 하한(× hb) · 0.5px 허용
LINE_OFF, LINE_H, LINE_W = 0.004, 0.08, 1.12   # 대치선 — 사선에서 ∓0.004·hb(블루 위 · 레드 아래) · 높이 0.08·hb · 폭 vw ÷ cos × 1.12
LINE_OP = 0.6                       # v235 — PLAY BALL 뒤 대치선 불투명도(26차 시안에서 사용자가 보낸 '대치선 .6' — 빛줄기를 살린다 · 실효 알파 = α × .6 이라 층 가림은 α > 212 에서만)
VS_ASPECT = 249 / 281
# 보드 자식(DOM 차례) — (있어야 할 클래스, id, z, 불투명도) · 글자 z
EXP_KIDS = [(("fo4-stadium",), "", 0, 1.0), (("fo4-fx", "fo4-behind", "fo4-blue"), "", 10, .88), (("fo4-fx", "fo4-behind", "fo4-red"), "", 10, .94),
            (("fo3-players",), "fo-c1", 20, 1.0), (("fo3-players",), "fo-c2", 20, 1.0),
            (("fo4-fx", "fo4-front", "fo4-blue"), "", 30, .8), (("fo4-fx", "fo4-front", "fo4-red"), "", 30, .8),
            (("fo4-line", "fo4-blue"), "", 40, LINE_OP), (("fo4-line", "fo4-red"), "", 40, LINE_OP), (("fo4-vs",), "", 45, 0.0),       # v235: 대치선 .6(사용자가 보낸 값) · VS 는 PLAY BALL 로 바뀌어 숨김
            (("fo3-fxb",), "", 42, 1.0), (("fo3-fxf",), "", 50, 1.0), (("fo3-pbw", "on"), "", 46, 1.0)]                      # v235: 연출 캔버스(뒤 · 앞) · PLAY BALL
TEXT_Z = {"닉네임": 50, "AI 상대": 50, "구장 판": 50, "PLAY BALL": 46}
PB_SRC, PB_AR, PB_K = "assets/pb/p2.webp", 2000 / 650, 1.8 * 2      # v235: PLAY BALL 그림 · 가로세로비 · 크기(VS 폭 × 1.8(시안 크기 1) × 2(사용자 2배))
FX_KIDS = ("fo3-fxb", "fo3-fxf", "fo3-pbw")                           # v235: 그림 층 모형(배경 그림 · clip)에 넣지 않는 보드 자식 — 캔버스 · 버튼(버튼은 글자 판처럼 사각형으로 본다)
# 층 → 제 그림(assets/faceoff3/<이름>.webp) — 구장은 모드마다
LAYER_IMG = {("fo4-fx", "fo4-behind", "fo4-blue"): "fo4-blue-behind", ("fo4-fx", "fo4-behind", "fo4-red"): "fo4-red-behind",
             ("fo4-fx", "fo4-front", "fo4-blue"): "fo4-blue-front", ("fo4-fx", "fo4-front", "fo4-red"): "fo4-red-front",
             ("fo4-line", "fo4-blue"): "fo4-blue-line", ("fo4-line", "fo4-red"): "fo4-red-line"}   # v235: VS(숨김)는 'VS' 절이 계산된 배경으로 본다
STADIUM_IMG = {"phone": "fo4-stadium-mobile", "pcp": "fo4-stadium-mobile", "pcw": "fo4-stadium-pc"}
# F17 크기(v233 — 24차 사용자 배치표의 칸 폭 · 틀 단위 · 모드 × 팀 × 역할). v232 의 FLOOR · TM/TS 배수 · '차이' · '대 픽셀'(REF_PX)은 뺐다.
#   값 = 배치 편집기가 보낸 배치표(10/20)의 칸 폭(2026-10-20 채움). 그 모드에 None 이 하나라도 있으면 그 모드의 F17 표본은 'SIZES 미설정' 으로 FAIL(조용히 통과하지 않는다).
#   선발 · 지명타자가 가장 큰 둘(같을 필요는 없다) — 다른 칸은 min(선발, 지명타자) − BIG_GAP 이하여야 한다(표 일관성이 채워진 팀마다 미리 본다)
ROLES = ("선발", "지명타자", "포수", "내야수", "외야수", "불펜1", "불펜2")
BIG_ROLES = ("선발", "지명타자")
SIZES = {   # v233 — 24차 사용자 배치표(배치 편집기 10/20)의 칸 폭 · v234(25차): phone 은 10/21 에 보낸 표(블루 그대로 · 레드 97% — 보낸 크기로는 규칙을 다 지킬 수 없었다)
            # v235(26차): phone 은 10/22 에 보낸 표 — 블루 97% + 불펜2 26 · 레드 그대로 + 불펜1 26(PLAY BALL 2배 양 끝이 두 불펜 얼굴에 걸려 그 자리로는 풀리지 않았다)
    "phone":  {"home": {"선발": 51.8, "지명타자": 48.6, "포수": 35.6, "내야수": 35.6, "외야수": 35.6, "불펜1": 31.6, "불펜2": 26},
               "away": {"선발": 46.8, "지명타자": 46.8, "포수": 35.5, "내야수": 35.5, "외야수": 43.8, "불펜1": 26, "불펜2": 24.8}},
    "pcp":    {"home": {"선발": 25, "지명타자": 25, "포수": 22.5, "내야수": 22.5, "외야수": 22.5, "불펜1": 20, "불펜2": 20},
               "away": {"선발": 26.5, "지명타자": 25, "포수": 22.5, "내야수": 22.5, "외야수": 22.5, "불펜1": 20, "불펜2": 20}},
    "pcw":    {"home": {"선발": 35.1, "지명타자": 32.1, "포수": 27.9, "내야수": 27.9, "외야수": 27.9, "불펜1": 24.8, "불펜2": 24.8},
               "away": {"선발": 34, "지명타자": 31, "포수": 30.5, "내야수": 27.9, "외야수": 27.9, "불펜1": 24.8, "불펜2": 21.5}},
}
SIZE_TOL = 0.3   # '칸 폭' — 표 값 ± 0.3u · '그린 높이' 여유
BIG_GAP = 0.25   # '대 둘' — 다른 칸은 min(선발, 지명타자) − 0.25u 이하(v232 1u → v233 0.25u — 사용자 표 pcw 레드 포수 30.5 · 지명타자 31 이 0.5u 차)
SIZEGAP_K = 0.53 # sizegap 대조 — 홈 불펜 칸 = 홈 선발 칸 × 0.53(표 값과 1u 넘게 달라야 '칸 폭' 이 운다 — sizegap 을 걸 때 main 이 표로 미리 보고 아니면 낡음)
# F18 무리 모양(23차 정의 그대로): 퍼짐 = 무게중심까지 평균 거리 ÷ 선발 칸 폭 · 길쭉 = 주축 √(λ1/λ2)(공분산 — 제 팀 틀 단위 가운데).
#   v233 값(2026-10-20 채움 — None 이면 그 모드의 7명 팀 표본은 'F18:미설정' 으로 FAIL). v232 값: 퍼짐 0.75 · 길쭉 phone 1.8 · pcp · pcw 2.6
SPREAD_MAX = {"phone": 0.8, "pcp": 0.83, "pcw": 0.78}   # v234 — 설치한 표 · 보낸 표 중 큰 값 + 0.05(phone 설치 0.747 · 보낸 0.737 · pcp 0.76 · 0.773 · pcw 0.718 · 0.721)
ELONG_MAX = {"phone": 2.85, "pcp": 2.45, "pcw": 2.6}      # v234 — 같은 셈 + 0.2(phone 설치 2.14 · 보낸 2.33 · pcp 2.21 · 2.24 · pcw 2.28 · 2.35) · v235 phone: 설치 2.63(검출기 실측 · 블루) · 보낸 2.37(칸 가운데 근사) → 2.85

def expected_mode(w, h):
    """뷰포트 → 기대 화면 모드(제품의 --fo-mode 를 기대값으로 쓰지 않는다)"""
    a = w / h
    return "pcw" if w >= 600 and a >= 1 else "pcp" if w >= 600 and a >= 0.8 else "phone"

# F16 모드 경계 탐침(본 뷰와 따로 — 원화 표본 없이 모드 · --BW/--BH · 무대 · 틀만): (뷰, 이 검증기가 적은 기대 모드 — expected_mode 와 어긋나면 그 표본이 운다)
BVIEWS = [((568, 320, 1), "phone"), ((599, 600, 1), "phone"), ((599, 599, 1), "phone"), ((790, 1000, 1), "phone"), ((800, 1000, 1), "pcp"), ((999, 1000, 1), "pcp"),
          ((600, 600, 1), "pcw"), ((800, 600, 1), "pcw"), ((1000, 1000, 1), "pcw"), ((1040, 800, 1), "pcw")]   # v232 검토: pcw 쪽 폭 문턱(600) 바로 위를 더했다
# F7 맞춤 안정 탐침(v232 검토) — 새 페이지마다 첫 대전 준비 · 글꼴(TTF) 응답을 FIT_DELAY 초 늦춘다 · 긴 라틴 닉네임(Black Han Sans 에서 대체 글꼴보다 ≈ 20% 넓다)
FIT_VIEWS = [(390, 844, 3), (710, 800, 1), (1280, 800, 1)]
FIT_NICK = "homerunkid99"
FIT_DELAY = 1.2
RM_VIEWS = [(390, 844, 3), (1280, 800, 1)]

# 이 검증기의 표(제품의 표를 기대값으로 쓰지 않는다 — v225 교훈)
PARKS = {"empty": ("공터", "중립", ("0.0", "0.0", "0.0"), "stadium-base-empty"), "retro": ("복고풍 경기장", "홈런 친화", ("-0.8", "+1.0", "+1.5"), "stadium-base-retro"),
         "dome": ("돔 구장", "투수 친화", ("-1.0", "-1.2", "-2.0"), "stadium-base-dome"), "paradise": ("베이스볼 파라다이스", "극 타자 친화", ("+1.5", "+2.0", "+2.5"), "stadium-base-paradise")}
TITLE_NAMES = {"rookie": "신인", "win100": "프랜차이즈"}
HQ_IDS = ["b105", "b112", "b125", "b138", "b143", "b145", "b153", "p112", "p113", "p114", "p116", "p117", "p118", "p132"]
# 이 검증기의 시선 표(v232 — 원화 82장의 눈을 다시 본 결과 · 제품의 FO_FACING/data-face 를 기대값으로 쓰지 않는다): 왼쪽을 보는 투수 셋 · 나머지 키트와 유저캐('uc' — 둘 다)는 오른쪽
LEFT_FACING = ("p103", "p111", "p125")
def FACING(pid): return 'L' if str(pid) in LEFT_FACING else 'R'
BANNED = ["다시 보기", "건너뛰기", "이미지 준비 중", "양 팀 준비 완료", "선수 입장 중", "전환 완료", "경기 로직 연결 대기", "🆚", "🔵", "🔴", "대전 대치", "대전 준비", "선발", "지명타자", "불펜"]
FACE_PTS = [(.5, .44), (.38, .40), (.62, .40), (.42, .54), (.58, .54)]
# v234(25차 "지명타자와 선발투수의 얼굴은 가려지면 안 된다") — 두 별(선발 · 지명타자)은 얼굴 전체 상자(눈썹~턱 · 양 볼 — 원화 8장 실측)를 7 × 6 격자로:
#   블루(오른쪽을 본다) u .28~.82 · 레드(왼쪽) u .18~.72 · v .36~.70(그린 칸 단위). 다섯 점(FACE_PTS)은 모든 선수에 그대로.
STAR_ROLES = ('선발', '지명타자')
STAR_PTS = {side: [(u0 + (u1 - u0) * i / 6, .36 + .34 * j / 5) for i in range(7) for j in range(6)] for side, (u0, u1) in (('home', (.28, .82)), ('away', (.18, .72)))}
# F5(c) 보이는 몫 하한 — 모드마다(v233 — 설치한 배치표 · 덱 구성 7 · 뷰 16 실측 최소 − 0.02~0.03 · 글자 판은 가림에서 뺐다 · v232 값 0.58 하나).
#   실측(2026-10-21 v234 · VIS_MIN 0 덤프): phone 0.523(최악 덱 원정 포수) · pcp 0.381(최악 덱 원정 내야수) · pcw 0.490(최악 덱 원정 외야수). None 이면 그 모드 표본은 'VIS_MIN 미설정' 으로 FAIL
VIS_MIN = {"phone": 0.44, "pcp": 0.36, "pcw": 0.47}   # v234(10/21 — 두 별 맨 앞으로 다시 푼 여섯 표 · 새 최악 덱 실측 phone 0.523 · pcp 0.381 · pcw 0.490 − 0.02)
#   v235(10/22 — 폰 새 표 · 새 최악 덱 실측 phone 0.460(블루 외야수 · 390×844 · 412×915) − 0.02 = 0.44 · pcp · pcw 는 표가 그대로라 그대로)
FACE_BAND = (.36, .64, .38, .56)
BLEED_MAX = 0.25
BLEED_TOO = 0.40
BLEED_SIDE, BLEED_SIDE_MIN = 0.30, 0.27
BLEED_UP = 0.5
LONG_NICK = "아주아주긴닉네임열두자"
# 최악 덱(v233 — 설치한 배치표의 실제 원화 80장 조합 중 보이는 몫이 가장 낮은 덱 · scratch fo6_worst.py 탐욕 최악 · v234 2026-10-21 다시 고름 — 두 별 맨 앞 · 여섯 표 새로 풂):
#   원정 = pcp 레드 내야수 0.386(내야수 b117 · 포수 b107 · 외야수 b112 · 불펜2 p125 — 나머지는 시안 명단) · 홈 = pcp 블루 외야수 0.525(외야수 b119 · 포수 b142 · 내야수 b115 · 불펜1 p125)
WORST_DECK = ({"pitcher": "p111", "batters": ["b101", "b115", "b149", "b142"], "bullpen": ["p112", "p132"]},     # v235 — 폰 새 표의 최악(fo6_worst · 블루 외야수 0.459 · 레드 포수 0.485 조합)
              {"pitcher": "p105", "batters": ["b127", "b116", "b101", "b130"], "bullpen": ["p116", "p108"]})
SCEN = [
    ("7·7 시안 명단", {"pitcher": "p114", "batters": ["b153", "b145", "b105", "b101"], "bullpen": ["p112", "p132"]},
     {"pitcher": "p118", "batters": ["b125", "b112", "b138", "b143"], "bullpen": ["p116", "p117"]}, "User", "none", "retro"),
    ("6·5", {"pitcher": "p114", "batters": ["b101", "b102", "b103", "b105"], "bullpen": [None, "p113"]},
     {"pitcher": "p118", "batters": ["b125", "b112", "b138", "b143"], "bullpen": []}, "User", "rookie", "dome"),
    ("5·6", {"pitcher": "p102", "batters": ["b104", "b107", "b108", "b109"], "bullpen": [None, None]},
     {"pitcher": "p103", "batters": ["b110", "b111", "b114", "b115"], "bullpen": ["p105"]}, "User", "none", "empty"),
    ("긴 이름 · 긴 닉네임 + 칭호", "LONG", "LONG", LONG_NICK, "win100", "paradise"),
    ("7·7 유저캐 지명타자", {"pitcher": "p114", "batters": ["b153", "b145", "b105", "uc"], "bullpen": ["p112", "p132"]},
     {"pitcher": "p118", "batters": ["b125", "b112", "b138", "b143"], "bullpen": ["p116", "p117"]}, "User", "rookie", "dome"),
    ("최악 덱(v233 배치표의 실제 원화 조합 최악 — 보이는 몫 · WORST_DECK)", WORST_DECK[0], WORST_DECK[1], "User", "none", "empty"),
    # v232 시선 예외 — 왼쪽을 보는 원화가 블루(거울)와 레드(거울 없음) 양쪽에
    ("7·7 왼쪽을 보는 원화(홈 p111 · p103 / 원정 p125)", {"pitcher": "p111", "batters": ["b153", "b145", "b105", "b101"], "bullpen": ["p103", "p132"]},
     {"pitcher": "p125", "batters": ["b125", "b112", "b138", "b143"], "bullpen": ["p116", "p117"]}, "User", "none", "retro"),
]
SCEN_EXC = SCEN[6]
SETUP_SCEN = r"""(o)=>{
  const ALL = (typeof ALL_CARDS !== 'undefined') ? ALL_CARDS : [];
  const byId = id => ALL.find(c=>c.id===id) || null;
  let H = o.home, A = o.away;
  if(H === 'LONG'){
    const longest = ALL.slice().sort((a,b)=> (b.name||'').length - (a.name||'').length);
    const P = longest.filter(c=>c.type==='pitcher').slice(0,3), B = longest.filter(c=>c.type==='batter').slice(0,8);
    H = {pitcher:P[0].id, batters:B.slice(0,4).map(c=>c.id), bullpen:[P[1].id, P[2].id]};
    A = {pitcher:P[2].id, batters:B.slice(4,8).map(c=>c.id), bullpen:[P[0].id, P[1].id]};
  }
  const toObj = d => ({pitcher:byId(d.pitcher), batters:(d.batters||[]).map(byId), bullpen:(d.bullpen||[]).map(byId).filter(Boolean)});
  G.player.name = o.nick; G.player.title = o.title; G.player.stadium = o.park;
  const pk = (PARK_FACTORS[o.park] || PARK_NEUTRAL);
  G.battle = {playerDeck:{pitcher:H.pitcher, batters:H.batters.slice(), bullpen:(H.bullpen||[]).slice()}, aiDeck:toObj(A), parkKey:o.park, park:pk};
  renderFaceoff({playerDeck:G.battle.playerDeck, aiDeck:G.battle.aiDeck, playerName:o.nick, title:titleById(o.title), park:pk, stadium:STADIUMS[o.park]});
  goScreen('faceoff');
  if(typeof FaceoffFX !== 'undefined'){ FaceoffFX.prepare(); FaceoffFX.finish(); }   /* v235 — 등장 연출을 끝낸 최종 그림(PLAY BALL · VS 숨김) */
  const cnt = d => 1 + (d.batters||[]).filter(Boolean).length + (d.bullpen||[]).filter(Boolean).length;
  const ids = d => { const bp = (d.bullpen||[]).filter(Boolean); return {선발:d.pitcher, 포수:d.batters[0], 내야수:d.batters[1], 외야수:d.batters[2], 지명타자:d.batters[3], 불펜1:bp[0]||null, 불펜2:bp[1]||null}; };
  return {home:cnt(H), away:cnt(A), ids:{home:ids(H), away:ids(A)}};
}"""

def deck_n(d):
    """덱 정의 → 선수 수(긴 이름 'LONG' 은 7)"""
    if d == "LONG": return 7
    return 1 + sum(1 for b in d.get("batters", []) if b) + sum(1 for b in d.get("bullpen", []) if b)

def _fill(js):
    """페이지 쪽 스크립트의 자리표를 이 검증기의 표로 채운다"""
    return (js.replace("%FACE_PTS%", json.dumps(FACE_PTS)).replace("%STAR_PTS%", json.dumps(STAR_PTS)).replace("%STAR_ROLES%", json.dumps(list(STAR_ROLES))).replace("%FBAND%", json.dumps(list(FACE_BAND))).replace("%MODES%", json.dumps(MODES))
              .replace("%CLEAR%", json.dumps(SEAM_CLEAR)).replace("%LEFT%", json.dumps(list(LEFT_FACING))))

# ── 페이지 쪽 공용 도구(MEASURE 와 그린 뒤 대조가 같이 쓴다 — 같은 상자 · 같은 팀 틀 · 같은 격자 · 같은 알파 읽기 · 같은 층 모형 · 같은 가림 판정 · 같은 사선 정밀화).
#    v233: 선수를 다루는 격자 · 보이는 곳 · 옮김의 원점은 그 선수의 제 팀 틀(frameWant(side)) — 가운데 상자(boxWant)는 사선 · VS · 대치선에만 ──
HELPERS = _fill(r"""
  const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
  const R = el => { if(!el) return null; const r = el.getBoundingClientRect(); return {l:r.left, t:r.top, r:r.right, b:r.bottom, w:r.width, h:r.height}; };
  const settleImgs = async imgs => {
    await Promise.all(imgs.map(im => im.complete ? 0 : new Promise(r=>{ im.addEventListener('load', r, {once:true}); im.addEventListener('error', r, {once:true}); setTimeout(r, 8000); })));
    await Promise.all(imgs.map(im => im.decode ? im.decode().catch(()=>{}) : 0)); };
  const tick = ()=> new Promise(r => requestAnimationFrame(()=> requestAnimationFrame(r)));
  /* 그려진 원화 사각형 — object-fit 을 따라(contain: 작은 쪽 배율 · cover: 큰 쪽 배율에서 칸 안에 보이는 부분) · 아래 가운데 */
  const drawn = (img, fit)=>{ const r = img.getBoundingClientRect(), nw = img.naturalWidth, nh = img.naturalHeight; if(!nw || !nh) return null;
    const s = fit === 'cover' ? Math.max(r.width/nw, r.height/nh) : Math.min(r.width/nw, r.height/nh), w = Math.min(r.width, nw*s), h = Math.min(r.height, nh*s);
    return {l:r.left + (r.width - w)/2, t:r.bottom - h, w, h, r:r.left + (r.width + w)/2, b:r.bottom}; };
  const fitOf = img => getComputedStyle(img).objectFit;
  /* 그 자리 픽셀의 불투명도 — 그림마다 긴 변 ≤ 1024px 캔버스에 한 번 그려 알파를 통째로 읽어 둔다 · 읽기 실패는 ERR 로 센다(0 으로 삼키지 않는다) */
  const ERR = {n:0}, CV = new Map();
  const cvOf = img => { let c = CV.get(img);
    if(!c){ const nw = img.naturalWidth, nh = img.naturalHeight, s = Math.min(1, 1024/Math.max(1, nw, nh)), w = Math.max(1, Math.round(nw*s)), h = Math.max(1, Math.round(nh*s));
      const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const cx = cv.getContext('2d', {willReadFrequently:true}); cx.drawImage(img, 0, 0, w, h);
      c = {w, h, sx:w/nw, sy:h/nh, d:cx.getImageData(0, 0, w, h).data}; CV.set(img, c); }
    return c; };
  const alpha = (img, nx, ny)=>{ try{ const c = cvOf(img);
      if(!(nx >= 0 && ny >= 0 && nx < img.naturalWidth && ny < img.naturalHeight)) return 0;
      return c.d[(Math.min(c.h - 1, Math.floor(ny*c.sy))*c.w + Math.min(c.w - 1, Math.floor(nx*c.sx)))*4 + 3]; }catch(e){ ERR.n++; return -1; } };
  const alphaAt = (img, d, x, y, flip)=>{ let u = (x - d.l)/d.w; if(flip) u = 1 - u; return alpha(img, u*img.naturalWidth, (y - d.t)/d.h*img.naturalHeight); };
  /* 원점 fr 에 맞춘 격자(간격 g px) — x · y 이상인 첫 격자점. v233: 선수 표본은 fr = 그 선수의 제 팀 틀(frameWant(p.side)) — 두 팀의 원점이 다르다 */
  const grid = (fr, g)=>({x: x => fr.l + Math.ceil((x - fr.l)/g - 1e-9)*g, y: y => fr.t + Math.ceil((y - fr.t)/g - 1e-9)*g});
  const inR = (x, y, r)=> !!r && x >= r.l && x <= r.r && y >= r.t && y <= r.b;
  const interA = (a, b)=>{ if(!a || !b) return 0; const w = Math.min(a.r, b.r) - Math.max(a.l, b.l), h = Math.min(a.b, b.b) - Math.max(a.t, b.t); return w > 0 && h > 0 ? w*h : 0; };
  /* v233 기대 모드 · 가운데 상자 · 팀 틀 · 보이는 곳 · 사선 — 이 검증기의 표(MODES)로(파이썬 expected_mode · box_want · frame_want · vis_region 과 같은 문턱 · 공식 — 제품의 변수를 쓰지 않는다) */
  const MODES_ = %MODES%;
  const expMode = ()=>{ const w = innerWidth, a = w / innerHeight; return (w >= 600 && a >= 1) ? 'pcw' : (w >= 600 && a >= 0.8) ? 'pcp' : 'phone'; };
  /* 가운데 상자(사선 · VS · 대치선 · 효과 자르기 — v232 그대로) */
  const boxWant = ()=>{ const M = MODES_[expMode()], vw = innerWidth, vh = innerHeight, hb = Math.min(vh, vw / M.A0), bw = M.A0*hb, l = (vw - bw)/2, t = (vh - hb)/2;
    return {l, t, r:l + bw, b:t + hb, w:bw, h:hb, u:bw / M.BW, M}; };
  /* 팀 틀(v233 — 선수 칸의 원점 · 담는 블록 .fo3-players) — 크기 · 위끝은 상자 그대로 · 블루(home) 왼끝 0 · 레드(away) 오른끝 vw */
  const frameWant = side =>{ const b = boxWant(), l = side === 'home' ? 0 : innerWidth - b.w; return {l, t:b.t, r:l + b.w, b:b.b, w:b.w, h:b.h, u:b.u, M:b.M}; };
  /* 보이는 곳(v233 — 팀마다) = 그 팀 틀 ∩ 화면 */
  const visReg = side =>{ const b = frameWant(side), l = Math.max(b.l, 0), t = Math.max(b.t, 0), r = Math.min(b.r, innerWidth), bt = Math.min(b.b, innerHeight);
    return (r > l && bt > t) ? {l, t, r, b:bt, w:r - l, h:bt - t} : null; };
  /* 사선 — 가운데 상자의 (왼끝, 위 + yl·hb) → (오른끝, 위 + yr·hb) 를 화면 끝까지 늘인 직선. d = 부호 있는 수직 거리(px — − 위(블루) · + 아래(레드)) */
  const seamOf = B => { const k = (B.M.yr - B.M.yl)*B.h/B.w, kn = Math.hypot(1, k), y = x => B.t + B.h*B.M.yl + k*(x - B.l); return {k, y, d:(x, py)=> (py - y(x))/kn}; };
  const FB_ = %FBAND%, faceBand = d => ({l:d.l + FB_[0]*d.w, r:d.l + FB_[1]*d.w, t:d.t + FB_[2]*d.h, b:d.t + FB_[3]*d.h});
  /* 글자 판 — 상자와 그 안 모든 자손의 사각형을 합친 것 */
  const uni = el => { if(!el) return null; const rs = [el, ...el.querySelectorAll('*')].map(e => e.getBoundingClientRect()).filter(q => q.width > 0 && q.height > 0); if(!rs.length) return null;
    const l = Math.min(...rs.map(q => q.left)), t = Math.min(...rs.map(q => q.top)), r = Math.max(...rs.map(q => q.right)), b = Math.max(...rs.map(q => q.bottom)); return {l, t, r, b, w:r - l, h:b - t}; };
  const splitTop = (s, ws)=>{ const out = []; let dep = 0, cur = '';
    for(const ch of String(s)){ if(ch === '(') dep++; else if(ch === ')') dep--;
      if(dep === 0 && (ws ? /\s/.test(ch) : ch === ',')){ if(cur.trim()) out.push(cur.trim()); cur = ''; } else cur += ch; }
    if(cur.trim()) out.push(cur.trim()); return out; };
  /* 층의 로컬 틀(v232) — 변환이 없으면 사각형 그대로 · 2D 행렬이면 변환을 잠깐 끄고 잰 상자 + 계산된 행렬 · 원점(화면 점 ↔ 로컬 점).
     네 모서리를 화면으로 옮긴 외접 상자가 getBoundingClientRect 와 0.75px 안이 아니면 ok = false(해석 실패로 센다) */
  const toScreen = (F, lx, ly)=>{ if(!F.A) return {x:F.x + lx, y:F.y + ly}; const [a, b, c, d, e, f] = F.A, vx = lx - F.o[0], vy = ly - F.o[1];
    return {x:F.x + F.o[0] + a*vx + c*vy + e, y:F.y + F.o[1] + b*vx + d*vy + f}; };
  const toLocal = (F, x, y)=>{ if(!F.A) return {x:x - F.x, y:y - F.y}; const [a, b, c, d, e, f] = F.A, sx = x - F.x - F.o[0] - e, sy = y - F.y - F.o[1] - f, det = a*d - b*c;
    return {x:(d*sx - c*sy)/det + F.o[0], y:(-b*sx + a*sy)/det + F.o[1]}; };
  const frameOf = el => { const cs = getComputedStyle(el), tf = cs.transform;
    if(!tf || tf === 'none'){ const r = el.getBoundingClientRect(); return {x:r.left, y:r.top, w:r.width, h:r.height, A:null, o:[0, 0], ok:true, err:null}; }
    const m = /^matrix\(([^)]+)\)$/.exec(tf); if(!m) return {x:0, y:0, w:0, h:0, A:null, o:[0, 0], ok:false, err:'2D 행렬이 아닌 변환 ' + tf.slice(0, 40)};
    const A = m[1].split(',').map(parseFloat), o = cs.transformOrigin.split(/\s+/).map(parseFloat);
    const pv = el.style.getPropertyValue('transform'), pp = el.style.getPropertyPriority('transform');
    el.style.setProperty('transform', 'none', 'important'); const r = el.getBoundingClientRect();
    el.style.removeProperty('transform'); if(pv) el.style.setProperty('transform', pv, pp);
    const F = {x:r.left, y:r.top, w:r.width, h:r.height, A, o:[o[0] || 0, o[1] || 0], ok:true, err:null};
    const rb = el.getBoundingClientRect(), q = [[0, 0], [F.w, 0], [0, F.h], [F.w, F.h]].map(([a, b]) => toScreen(F, a, b));
    const l = Math.min(...q.map(p => p.x)), t = Math.min(...q.map(p => p.y)), rr = Math.max(...q.map(p => p.x)), bb = Math.max(...q.map(p => p.y));
    if(!(Math.abs(l - rb.left) <= .75 && Math.abs(t - rb.top) <= .75 && Math.abs(rr - rb.right) <= .75 && Math.abs(bb - rb.bottom) <= .75)){
      F.ok = false; F.err = `변환 해석 어긋남 — 모서리 외접 (${l.toFixed(1)},${t.toFixed(1)})-(${rr.toFixed(1)},${bb.toFixed(1)}) · 사각형 (${rb.left.toFixed(1)},${rb.top.toFixed(1)})-(${rb.right.toFixed(1)},${rb.bottom.toFixed(1)})`; }
    return F; };
  /* 층의 배경 그림 — 계산된 url 을 new Image 로 풀어(같은 url 은 한 번) background-size/position 대로 그 요소의 로컬 상자에 놓는다 → {x0, y0, w, h, iw, ih}(로컬 px).
     해석할 수 없는 값은 g = null — 0 으로 읽지 않고 검사가 운다 · 반복(repeat)은 받지 않는다(테마 층은 전부 no-repeat) */
  const IMG = new Map();
  const imgFor = async url => { if(IMG.has(url)) return IMG.get(url); const im = new Image(); im.src = url; try{ await im.decode(); }catch(e){} IMG.set(url, im); return im; };
  const NUM = /^-?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?(px|%)$/i;
  const place = S => { const iw = S.img.naturalWidth, ih = S.img.naturalHeight, W = S.F.w, H = S.F.h, sz = S.size.trim().split(/\s+/), ps = S.pos.trim().split(/\s+/); let w, h;
    if(!/^no-repeat/.test(S.rep)) return null;
    if(sz[0] === 'cover' || sz[0] === 'contain'){ const s = (sz[0] === 'cover' ? Math.max : Math.min)(W/iw, H/ih); w = iw*s; h = ih*s; }
    else { if(sz.length > 2 || !sz.every(v => v === 'auto' || NUM.test(v))) return null;
      const len = (v, ref)=> (!v || v === 'auto') ? null : v.endsWith('%') ? parseFloat(v)/100*ref : parseFloat(v); w = len(sz[0], W); h = len(sz[1], H);
      if(w == null && h == null){ w = iw; h = ih; } else if(w == null) w = h*iw/ih; else if(h == null) h = w*ih/iw; }
    if(ps.length !== 2 || !ps.every(v => NUM.test(v))) return null;
    const off = (v, room)=> v.endsWith('%') ? parseFloat(v)/100*room : parseFloat(v);
    return {x0:off(ps[0], W - w), y0:off(ps[1], H - h), w, h, iw, ih}; };
  const srcOf = async el => { if(!el) return null; const cs = getComputedStyle(el); if(cs.display === 'none' || cs.visibility === 'hidden') return null;
    const mu = /url\(["']?([^"')]+)["']?\)/.exec(cs.backgroundImage); if(!mu) return null;
    const F = frameOf(el), S = {el, url:mu[1], size:cs.backgroundSize, pos:cs.backgroundPosition, rep:cs.backgroundRepeat, F, img:null, ok:false, g:null, err:null};
    if(!F.ok || !(F.w > 0 && F.h > 0)){ S.err = F.err || '상자 0'; return S; }
    S.img = await imgFor(mu[1]); S.ok = S.img.naturalWidth > 0; if(!S.ok){ S.err = '디코드 실패'; return S; }
    S.g = place(S); if(!S.g) S.err = `배치 해석 실패(${S.size} / ${S.pos} / ${S.rep})`; return S; };
  /* 화면 점의 그 그림 알파(0~255 · 요소 상자 밖 0 · 샘플러 오류 −1) */
  const srcAlpha = (S, x, y)=>{ if(!(S.ok && S.g)) return 0; const p = toLocal(S.F, x, y); if(!(p.x >= 0 && p.y >= 0 && p.x < S.F.w && p.y < S.F.h)) return 0;
    const g = S.g; return alpha(S.img, (p.x - g.x0)/g.w*g.iw, (p.y - g.y0)/g.h*g.ih); };
  const inPoly = (P, x, y)=>{ let c = false; for(let i = 0, j = P.length - 1; i < P.length; j = i++){ const xi = P[i][0], yi = P[i][1], xj = P[j][0], yj = P[j][1];
      if(((yi > y) !== (yj > y)) && (x < (xj - xi)*(y - yi)/(yj - yi) + xi)) c = !c; } return c; };
  /* clip-path(v232) — 계산값 polygon(…)의 점마다 그 층 안에 잠깐 둔 absolute 탐침의 left/top 으로 px 를 푼다(퍼센트 · calc · 길이 — 로컬 좌표 · 테두리 상자 기준).
     polygon 이 아니거나 풀리지 않으면 err(층 해석 실패로 센다) · none 은 poly = null(요소 상자 전체) */
  const clipOf = el => { const raw = String(getComputedStyle(el).clipPath || 'none'), o = {raw:raw.slice(0, 160), poly:null, err:null};
    if(raw === 'none') return o;
    const mg = /^polygon\(([\s\S]*)\)$/.exec(raw.trim()); if(!mg){ o.err = 'polygon 이 아닌 clip-path ' + raw.slice(0, 40); return o; }
    let parts = splitTop(mg[1], false); if(parts.length && /^(nonzero|evenodd)$/i.test(parts[0])) parts = parts.slice(1);
    const pr = document.createElement('b'); pr.style.cssText = 'position:absolute;width:0;height:0;margin:0;padding:0;border:0;visibility:hidden'; el.appendChild(pr);
    try{ const pts = [];
      for(const p of parts){ const tk = splitTop(p, true); if(tk.length !== 2){ o.err = '점 해석 실패: ' + p.slice(0, 30); break; }
        pr.style.left = ''; pr.style.top = ''; pr.style.left = tk[0]; pr.style.top = tk[1];
        if(!pr.style.left || !pr.style.top){ o.err = '길이 해석 실패: ' + p.slice(0, 30); break; }
        const c = getComputedStyle(pr), x = parseFloat(c.left), y = parseFloat(c.top);
        if(!/px$/.test(c.left) || !/px$/.test(c.top) || !isFinite(x) || !isFinite(y)){ o.err = 'px 로 안 풀림: ' + p.slice(0, 30); break; }
        pts.push([x + el.clientLeft, y + el.clientTop]); }
      if(!o.err) o.poly = pts;
    } finally { pr.remove(); }
    return o; };
  const opOf = el => { let o = 1; for(let a = el; a && a !== document.documentElement; a = a.parentElement) o *= parseFloat(getComputedStyle(a).opacity); return o; };
  /* 보드의 층 — .fo3-players 호스트가 아닌 positioned 자식 전부: z(auto = 0) · DOM 순서 · 로컬 틀 · clip · 실효 불투명도 · 그 요소와 자손의 배경 그림 · 단색 배경 알파 */
  const layersOf = async board => { const kids = [...board.children], LY = [];
    for(const el of kids){ const cs = getComputedStyle(el); if(cs.position === 'static' || el.classList.contains('fo3-players') || ["fo3-fxb","fo3-fxf","fo3-pbw"].some(c => el.classList.contains(c))) continue;
      const mc = /rgba?\(([^)]+)\)/.exec(cs.backgroundColor), cp = mc ? mc[1].split(/[\s,\/]+/).filter(Boolean) : [];
      const srcs = []; for(const e of [el, ...el.querySelectorAll('*')]){ const S = await srcOf(e); if(S) srcs.push(S); }
      LY.push({el, cls:String(el.getAttribute('class') || '').trim(), z:+cs.zIndex || 0, dom:kids.indexOf(el), r:R(el), F:frameOf(el), clip:clipOf(el), op:opOf(el),
        front:el.classList.contains('fo4-front'), solid:cp.length ? (cp.length > 3 ? parseFloat(cp[3]) : 1) : 0, srcs}); }
    return {kids, LY}; };
  const lyOK = L => L.F.ok && !L.clip.err && L.srcs.every(S => S.ok && S.g);
  const lyWhy = L => [L.F.err, L.clip.err, ...L.srcs.filter(S => !(S.ok && S.g)).map(S => (S.err || '그림 해석 실패') + ' ' + String(S.url).slice(-30))].filter(Boolean).join(' · ');
  const lyName = L => L.cls + ' z' + L.z + (lyOK(L) ? '' : '(층 해석 실패: ' + lyWhy(L) + ')');
  /* 실효 알파(0~1) — clip 다각형 밖 0 · (단색 알파 · 그림 α/255 중 큰 것) × 실효 불투명도 */
  const effL = (L, x, y)=>{ const p = toLocal(L.F, x, y);
    if(L.clip.poly && !inPoly(L.clip.poly, p.x, p.y)) return 0;
    let a = (L.solid > 0 && p.x >= 0 && p.y >= 0 && p.x < L.F.w && p.y < L.F.h) ? L.solid : 0;
    for(const S of L.srcs){ const v = srcAlpha(S, x, y); if(v < 0) return 0; a = Math.max(a, v/255); }
    return a*L.op; };
  const covL = (L, x, y)=> effL(L, x, y) > .5;
  const aboveHost = (L, hz, hd)=> L.z > hz || (L.z === hz && L.dom > hd);     /* 호스트보다 z 가 크거나, 같고 DOM 에서 뒤면 선수 위에 그린다 */
  /* 선수 — 홈(#fo-c1) · 원정(#fo-c2) 칸마다 {el 칸, side, role, img, flip, z 제 z, i 호스트 안 차례, hz 팀 층 z, hd 팀 층 DOM 순서, d 그려진 사각형} */
  const playersOf = kids => { const P = [];
    for(const host of [$('#fo-c1'), $('#fo-c2')]){ if(!host) continue; const hz = +getComputedStyle(host).zIndex || 0, hd = kids.indexOf(host), side = host.id === 'fo-c1' ? 'home' : 'away';
      [...host.querySelectorAll('.fo3-p')].forEach((p, i)=>{ const img = p.querySelector('img');
        P.push({el:p, side, role:p.dataset.role, img, flip:p.classList.contains('fo3-flip'), z:+getComputedStyle(p).zIndex || 0, i, hz, hd, d:img ? drawn(img, fitOf(img)) : null}); }); }
    return P; };
  /* q 가 p 앞에 선다 — 팀 층 먼저(z · 같으면 DOM 뒤 — 층은 쌓임 맥락이라 원정 층 전체가 홈 위) · 같은 층이면 제 z(같으면 DOM 뒤)
     (v232: v231 은 팀 층 z 가 같을 때 제 z 로 팀을 넘어 견줬다) */
  const above = (q, p)=> q.hz !== p.hz ? q.hz > p.hz : q.hd !== p.hd ? q.hd > p.hd : q.z !== p.z ? q.z > p.z : q.i > p.i;
  /* 그린 원화의 불투명 표본(α > 128) 중 사각형 Rr 안(원점 O = 그 선수의 제 팀 틀 · h px 격자)인 것의 수 — F14 의 VS '참고'(v233 — 절은 뺐다) */
  const opqIn = (p, d, Rr, O, h)=>{ if(!d || !Rr) return 0; const l = Math.max(d.l, Rr.l), r = Math.min(d.r, Rr.r), t = Math.max(d.t, Rr.t), b = Math.min(d.b, Rr.b); if(r <= l || b <= t) return 0;
    const Gd = grid(O, h); let n = 0; for(let x = Gd.x(l); x < r; x += h) for(let y = Gd.y(t); y < b; y += h) if(alphaAt(p.img, d, x, y, p.flip) > 128) n++; return n; };
  const opqPts = (p, g, Gd)=>{ const d = p.d, a = []; if(!d) return a; for(let x = Gd.x(d.l); x < d.r; x += g) for(let y = Gd.y(d.t); y < d.b; y += g) if(alphaAt(p.img, d, x, y, p.flip) > 128) a.push([x, y]); return a; };
  /* 그 표본을 가리는 것 — 글자 판(UI) → 선수 위 층(over) → 앞에 선 선수 순으로 첫 것의 이름('ui:…' · 'layer:…' · 'art:…') · 없으면 null.
     v233 F5(c) 는 UI = [] 로 부른다(24차 — 글자 판은 몸통의 가림이 아니다) */
  const coverAt = (p, x, y, P, over, UI)=>{ const iu = UI.find(e => inR(x, y, e[1])); if(iu) return 'ui:' + iu[0];
    const ly = over.find(Q => covL(Q, x, y)); if(ly) return 'layer:' + ly.cls;
    const q = P.find(Q => Q !== p && Q.d && above(Q, p) && alphaAt(Q.img, Q.d, x, y, Q.flip) > 128); return q ? 'art:' + q.side + '/' + q.role : null; };
  /* F14 정밀 — 1u 격자의 최악값 worst 에서 1.5u 안의 불투명 표본마다 둘레 ±u 를 h ≤ 0.5px 격자로 다시 훑어 불투명 표본의 최악값(home: 가장 큰 값 · away: 가장 작은 값 — px) */
  const refineSeam = (p, d, s1, worst, u, seamD, home)=>{
    const band = 1.5*u, n = Math.max(1, Math.ceil(u/0.5 - 1e-9)), h = u/n, ox = s1.length ? s1[0][0] : 0, oy = s1.length ? s1[0][1] : 0, seen = new Set(); let w = worst, cnt = 0;
    for(const [x0, y0] of s1){ const dd = seamD(x0, y0); if(home ? dd < worst - band : dd > worst + band) continue;
      for(let i = -n; i <= n; i++) for(let j = -n; j <= n; j++){ const x = x0 + i*h, y = y0 + j*h, key = Math.round((x - ox)/h) + ',' + Math.round((y - oy)/h);
        if(seen.has(key)) continue; seen.add(key);
        if(alphaAt(p.img, d, x, y, p.flip) > 128){ cnt++; const v = seamD(x, y); if(home ? v > w : v < w) w = v; } } }
    return {worst:w, n:cnt}; };
""")

MEASURE = _fill(r"""async ()=>{""" + HELPERS + r"""
  const scr = $('#s-faceoff'), stage = $('#fo3-stage'), board = $('#fo3-board'), imgs = $$('#s-faceoff img');
  await settleImgs(imgs);
  /* v235 — PLAY BALL 의 숨쉬기(크기 1 ↔ 1.0175)를 가장 큰 순간에 세운다(판정이 위상에 따라 흔들리지 않게 · 탐색기의 구역도 가장 큰 크기) */
  { const pw = $('#s-faceoff .fo3-pbw'); if(pw) pw.getAnimations().forEach(a => { try{ a.pause(); a.currentTime = 1500; }catch(e){} }); await tick(); }
  let fontsReady = true; try{ await Promise.race([document.fonts.ready, new Promise((_, rej)=> setTimeout(()=> rej(new Error('시간 초과')), 8000))]); }catch(e){ fontsReady = false; }
  const scs = getComputedStyle(stage), num = v => { const x = parseFloat(v); return isFinite(x) ? x : null; };
  const st = R(stage), bd = R(board), btn = $('#s-faceoff .fo3-pb'), br = R(btn), fr = R($('#fo-c1')), fr2 = R($('#fo-c2'));   /* v235: 버튼 = PLAY BALL */
  const hit = br ? document.elementFromPoint((br.l + br.r)/2, (br.t + br.b)/2) : null;
  /* B = 가운데 상자(사선) · FW = 팀 틀(v233 — 선수 격자의 원점 · 두 팀 u 같음) */
  const B = boxWant(), SM = seamOf(B), seamD = SM.d, u = B.u, FW = {home:frameWant('home'), away:frameWant('away')};
  const out = {mode:scs.getPropertyValue('--fo-mode').trim(), BW:num(scs.getPropertyValue('--BW')), BH:num(scs.getPropertyValue('--BH')), fr, fr2,
    scrSH:scr.scrollHeight, scrCH:scr.clientHeight, docSW:document.documentElement.scrollWidth, vw:innerWidth, vh:innerHeight, box:R(scr), st, bd, btn:br,
    btnHit: !!hit && !!btn && (hit === btn || btn.contains(hit)), btnText:btn ? (btn.getAttribute('aria-label') || '') : '', text:scr.textContent, em:expMode(),
    B:{l:B.l, t:B.t, w:B.w, h:B.h}, FW:{home:{l:FW.home.l, t:FW.home.t, w:FW.home.w, h:FW.home.h}, away:{l:FW.away.l, t:FW.away.t, w:FW.away.w, h:FW.away.h}},
    u, above:{}, players:[], occ:[], ui:{}, faces:[], vis:[], seam:[], teams:{}, plateEls:[], txtEls:[], pseudo:[], alphaNeg:0};
  out.ui = {nick:uni($('#fo-n1')), ai:uni($('#fo-n2')), venue:uni($('#fo-park')), btn:uni(btn)};
  const UI = Object.entries(out.ui).filter(e => e[1]);
  /* v235 — PLAY BALL 은 사각형이 아니라 그림의 불투명(α > 128)으로 가린다(쐐기 모양 — 상자의 60% · 위아래 13~20% 와 양 끝은 비었다) · 다른 글자 판은 사각형 그대로 */
  const pbImg = btn && btn.querySelector('img'), pbR = pbImg ? pbImg.getBoundingClientRect() : null, pbC = (pbImg && pbImg.naturalWidth > 0) ? cvOf(pbImg) : null;
  const pbA = (x, y)=>{ if(!pbR || !pbC || x < pbR.left || x >= pbR.right || y < pbR.top || y >= pbR.bottom) return 0;
    const cx = Math.min(pbC.w - 1, Math.floor((x - pbR.left) / pbR.width * pbC.w)), cy = Math.min(pbC.h - 1, Math.floor((y - pbR.top) / pbR.height * pbC.h)); return pbC.d[(cy*pbC.w + cx)*4 + 3]; };
  const hitUI = (e, x, y)=> e[0] === 'btn' ? pbA(x, y) > 128 : inR(x, y, e[1]);
  const VR = {home:visReg('home'), away:visReg('away')}; out.V = VR;      /* v233 — 보이는 곳은 팀마다(제 팀 틀 ∩ 화면) */
  const {kids, LY} = await layersOf(board);
  /* F16 테마 — 보드 자식 차례 · z · 불투명도 · 층마다 로컬 틀 · 가운데 · clip(화면 좌표) · 그림 */
  out.kids = kids.map(el => { const cs = getComputedStyle(el); return {cls:String(el.getAttribute('class') || '').trim().split(/\s+/), id:el.id || '', z:cs.zIndex, op:parseFloat(cs.opacity)}; });
  { const vs = $('#s-faceoff .fo4-vs'), pw = $('#s-faceoff .fo3-pbw'), pi = pw && pw.querySelector('img'), vcs = vs && getComputedStyle(vs), pcs = pw && getComputedStyle(pw);
    out.pb = pw ? {lw:pw.offsetWidth, lh:pw.offsetHeight, on:pw.classList.contains('on'), vis:pcs.visibility, op:parseFloat(pcs.opacity), src:pi ? pi.getAttribute('src') : '', nw:pi ? pi.naturalWidth : 0,
      vsw:vs ? vs.offsetWidth : 0, vsVis:vcs ? vcs.visibility : '', vsOp:vcs ? parseFloat(vcs.opacity) : null, vsBg:vcs ? vcs.backgroundImage.slice(-60) : '', vsSize:vcs ? vcs.backgroundSize : ''} : null; }
  out.textZ = [['닉네임', '#fo-n1'], ['AI 상대', '#fo-n2'], ['구장 판', '#fo-park'], ['PLAY BALL', '#s-faceoff .fo3-pbw']].map(([k, s]) => { const e = $(s); return [k, e ? getComputedStyle(e).zIndex : null]; });
  out.theme = LY.map(L => ({cls:L.cls, z:L.z, op:L.op, ok:lyOK(L), why:lyWhy(L), r:L.r,
    F:{x:L.F.x, y:L.F.y, w:L.F.w, h:L.F.h, A:L.F.A, ok:L.F.ok, err:L.F.err, c:L.F.ok ? toScreen(L.F, L.F.w/2, L.F.h/2) : null},
    clip:{raw:L.clip.raw, err:L.clip.err, poly:L.clip.poly ? L.clip.poly.map(([x, y]) => { const q = toScreen(L.F, x, y); return [q.x, q.y]; }) : null},
    srcs:L.srcs.map(S => ({url:String(S.url).slice(-80), ok:S.ok, nw:S.img ? S.img.naturalWidth : 0, nh:S.img ? S.img.naturalHeight : 0, size:S.size, pos:S.pos, rep:S.rep, err:S.err,
      g:S.g ? {x0:S.g.x0, y0:S.g.y0, w:S.g.w, h:S.g.h} : null}))}));
  out.lyBad = LY.filter(L => !lyOK(L)).map(L => L.cls + ': ' + lyWhy(L));
  /* 참고 — 제품의 --y0/--yW(보드의 사용자 변수 — 탐침 top 으로 푼다 · 검사는 이 검증기의 사선과 clip 다각형으로) */
  { const pb = document.createElement('div'); pb.style.cssText = 'position:absolute;left:0;width:0;height:0;visibility:hidden;top:var(--y0)'; board.appendChild(pb);
    const y0 = getComputedStyle(pb).top; pb.style.top = 'var(--yW)'; const yW = getComputedStyle(pb).top; pb.remove(); out.vars = {y0, yW}; }
  /* 'faceoff2' 참조 — 문서의 스타일 규칙(묶음 규칙 안까지) · #s-faceoff 의 계산된 배경 */
  { let n = 0, bad = 0; const walk = rs => { for(const r of rs){ if(r instanceof CSSStyleRule || !r.cssRules){ if(r.cssText && r.cssText.indexOf('faceoff2') >= 0) n++; } else walk(r.cssRules); } };   /* v232 검토: 스타일 규칙도 cssRules(빈 목록)를 가져 예전 훑기는 규칙 글을 한 번도 안 읽었다(늘 참) */
    for(const ss of document.styleSheets){ try{ walk(ss.cssRules); }catch(e){ bad++; } }
    const els = [scr, ...scr.querySelectorAll('*')].filter(e => getComputedStyle(e).backgroundImage.indexOf('faceoff2') >= 0).map(e => e.tagName.toLowerCase() + '.' + String(e.getAttribute('class') || '').trim().replace(/\s+/g, '.'));
    out.f2 = {rules:n, els, sheetErr:bad}; }
  /* F7 글꼴(v232) — .fo3-tnm 전부의 계산된 글꼴 · fonts.check · CallupDisplay 글꼴 상태 · @font-face src · 실제로 그 글꼴로 그려지는가(캔버스 폭) */
  { const fam = $$('#s-faceoff .fo3-tnm').map(e => getComputedStyle(e).fontFamily);
    const faces = [...document.fonts].filter(f => String(f.family).replace(/["']/g, '').trim() === 'CallupDisplay').map(f => f.status);
    const srcs = []; const walk = rs => { for(const r of rs){ if(r.cssRules) walk(r.cssRules); else if(r.constructor && r.constructor.name === 'CSSFontFaceRule'
        && r.style.getPropertyValue('font-family').replace(/["']/g, '').trim() === 'CallupDisplay') srcs.push(r.style.getPropertyValue('src').slice(0, 160)); } };
    for(const ss of document.styleSheets){ try{ walk(ss.cssRules); }catch(e){} }
    const cx = document.createElement('canvas').getContext('2d'), T = 'AI 상대 게임 시작 User 0123';
    cx.font = '40px CallupDisplay, monospace'; const w1 = cx.measureText(T).width; cx.font = '40px monospace'; const w2 = cx.measureText(T).width;
    out.font = {ready:fontsReady, check:document.fonts.check('20px CallupDisplay'), fam, faces, srcs, w1, w2}; }
  /* 선수 */
  for(const host of [$('#fo-c1'), $('#fo-c2')]){ if(!host) continue; out.above[host.id === 'fo-c1' ? 'home' : 'away'] = LY.filter(L => aboveHost(L, +getComputedStyle(host).zIndex || 0, kids.indexOf(host))).map(lyName); }
  const P = playersOf(kids);
  for(const p of P){ const img = p.img, cs = img ? getComputedStyle(img) : null;
    out.players.push({side:p.side, role:p.role, face:p.el.dataset.face, flip:p.flip, z:p.z, hz:p.hz, hd:p.hd, cell:R(p.el),
      src:img ? img.getAttribute('src') : null, nw:img ? img.naturalWidth : 0, nh:img ? img.naturalHeight : 0, fit:cs ? cs.objectFit : null, pos:cs ? cs.objectPosition : null, tf:cs ? cs.transform : null,
      ir:cs ? cs.imageRendering : null, d:p.d, imgBox:(()=>{ if(!img) return false; const pr = p.el.getBoundingClientRect(), ir = img.getBoundingClientRect();
        return Math.abs(ir.left - pr.left) <= 1 && Math.abs(ir.width - pr.width) <= 1 && Math.abs(ir.top - pr.top) <= 1 && Math.abs(ir.height - pr.height) <= 1; })()}); }
  /* F7 글자 */
  for(const [k, el] of [['nick', $('#fo-n1 .fo3-tnm')], ['ttl', $('#fo-n1 .fo3-ttl')], ['ai', $('#fo-n2 .fo3-tnm')], ['venue', $('#fo-park')], ['btn', btn]]) if(el) out.occ.push(Object.assign({k, text:el.textContent}, R(el)));
  /* F7 구장 판 넘침(v231 그대로) */
  { const pk = $('#fo-park'), pr = R(pk);
    const cl = e => typeof e.className === 'string' ? e.className : (e.className && e.className.baseVal) || '';
    const nm = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (cl(e).trim() ? '.' + cl(e).trim().split(/\s+/).join('.') : '');
    const inside = (q, b)=> !!q && !!b && q.l >= b.l - .5 && q.t >= b.t - .5 && q.r <= b.r + .5 && q.b <= b.b + .5;
    const at = q => `(${q.l.toFixed(1)},${q.t.toFixed(1)})-(${q.r.toFixed(1)},${q.b.toFixed(1)})`;
    const hidden = e =>{ for(let a = e; a && a !== pk.parentElement; a = a.parentElement){ const d = getComputedStyle(a).display; if(d === 'none') return true; if(a === e && d === 'contents') return true; } return false; };
    const vb = out.venueBox = {park:pr, stage:st, n:0, vt:0, vr:0, outPark:[], outStage:[], scroll:[], skipped:0};
    if(pk && pr){ if(!inside(pr, st)) vb.outStage.push(nm(pk) + ' ' + at(pr));
      for(const e of [pk, ...pk.querySelectorAll('*')]){
        if(e !== pk){ const r = R(e); if(hidden(e) || !r || (r.w === 0 && r.h === 0)){ vb.skipped++; continue; }
          vb.n++; if(e.classList.contains('fo3-vt')) vb.vt++; if(e.classList.contains('fo3-vr')) vb.vr++;
          if(!inside(r, pr)) vb.outPark.push(nm(e) + ' ' + at(r)); if(!inside(r, st)) vb.outStage.push(nm(e) + ' ' + at(r)); }
        if(!e.classList.contains('fo3-vn') && e.scrollWidth > e.clientWidth + 1) vb.scroll.push(`${nm(e)} ${e.scrollWidth}/${e.clientWidth}`); } } }
  { const el = $('#fo-n1 .fo3-tnm');
    out.nickFit = el ? {sw:el.scrollWidth, cw:el.clientWidth, maxW:el.style.maxWidth || '', inFs:el.style.fontSize || '', fs:parseFloat(getComputedStyle(el).fontSize) || 0,
      w:el.getBoundingClientRect().width, n:[...el.textContent].length} : null; }
  /* F4 — 네임택 요소 · 허용된 글자 판 밖 글자 · 의사 요소 글자(v231 그대로) */
  out.plateEls = $$('#fo3-plates, .fo3-plate, .fo3-nm, .fo3-ic').map(e => (e.id ? '#' + e.id : '') + '.' + String(e.getAttribute('class') || '').trim().split(/\s+/).join('.'));
  const allow = [$('#fo-n1'), $('#fo-n2'), $('#fo-park'), btn].filter(Boolean);
  for(const el of scr.querySelectorAll('*')){ if(allow.some(a => a.contains(el))) continue;
    if(![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    const cs = getComputedStyle(el); if(cs.display === 'none' || cs.visibility === 'hidden') continue;
    const r = R(el); if(!(r.w > 0 && r.h > 0)) continue;
    out.txtEls.push(Object.assign({tag:el.tagName.toLowerCase(), cls:String(el.getAttribute('class') || '').slice(0, 40), text:el.textContent.trim().slice(0, 16)}, r)); }
  for(const el of [scr, ...scr.querySelectorAll('*')]){ if(!el.getClientRects().length) continue;
    for(const pe of ['::before', '::after']){ const pc = getComputedStyle(el, pe), ct = pc.content;
      if(!ct || ct === 'none' || ct === 'normal' || ct === '""' || ct === "''") continue;
      if(pc.display === 'none' || pc.visibility === 'hidden') continue;
      const hr = R(el); let r = hr, how = '호스트 사각형';
      if(pc.position === 'absolute' && getComputedStyle(el).position !== 'static'){
        const px = k => /^-?(\d+\.?\d*|\.\d+)(e[-+]?\d+)?px$/i.test(pc[k]) ? parseFloat(pc[k]) : NaN, L = px('left'), T = px('top'), W = px('width'), H = px('height');
        if([L, T, W, H].every(isFinite)){ const x = hr.l + el.clientLeft + L, y = hr.t + el.clientTop + T; r = {l:x, t:y, r:x + W, b:y + H, w:W, h:H}; how = '계산값'; } }
      out.pseudo.push(Object.assign({tag:el.tagName.toLowerCase(), id:el.id || '', cls:String(el.getAttribute('class') || '').slice(0, 40), pe, content:String(ct).slice(0, 24), how}, r)); } }
  /* F6 얼굴 — 다섯 점을 글자 판 · 선수 위 층(실효 알파 > .5 · clip 안 — 반투명 장식 .fo4-front 는 빼고 그 걸린 점 수만 front 로) · 앞에 선 다른 선수가 덮는가 */
  for(const p of P){ const d = p.d; if(!d) continue; const cover = [], overA = LY.filter(L => aboveHost(L, p.hz, p.hd)), over = overA.filter(L => !L.front), fronts = overA.filter(L => L.front); let fpt = 0;
    for(const [fx_, fy] of %FACE_PTS%){ const x = d.l + d.w*fx_, y = d.t + d.h*fy;
      for(const e of UI) if(hitUI(e, x, y)) cover.push('ui:' + e[0]);
      for(const L of over) if(covL(L, x, y)) cover.push('layer:' + L.cls);
      if(fronts.some(L => covL(L, x, y))) fpt++;
      for(const q of P){ if(q === p || !q.d) continue; if(above(q, p) && alphaAt(q.img, q.d, x, y, q.flip) > 128) cover.push('art:' + q.side + '/' + q.role); } }
    const star = [], spts = %STAR_ROLES%.includes(p.role) ? %STAR_PTS%[p.side] : [];
    for(const [fx_, fy] of spts){ const x = d.l + d.w*fx_, y = d.t + d.h*fy;
      for(const e of UI) if(hitUI(e, x, y)) star.push('ui:' + e[0]);
      for(const L of over) if(covL(L, x, y)) star.push('layer:' + L.cls);
      for(const q of P){ if(q === p || !q.d) continue; if(above(q, p) && alphaAt(q.img, q.d, x, y, q.flip) > 128) star.push('art:' + q.side + '/' + q.role); } }
    out.faces.push({side:p.side, role:p.role, cover:[...new Set(cover)], front:fpt, star:[...new Set(star)], nstar:spts.length}); }
  /* F5 보이는 몫(앞 효과 층 · 글자 판 빼고 — 앞 효과 몫은 front · 글자 판 아래 표본 수는 ui 로 따로 '참고') · F13 접촉(0.5u) · F14 사선(1u + 정밀)
     — 격자 원점 = 그 선수의 제 팀 틀(v233 — v232 는 상자 하나) · 보이는 곳 = 제 팀 틀 ∩ 화면 · 사선은 가운데 상자에서 푼 화면 직선 그대로 */
  const vsEl = $('#s-faceoff .fo4-vs'), vr0 = R(vsEl), VSI = vr0 ? {l:vr0.l + .5, t:vr0.t + .5, r:vr0.r - .5, b:vr0.b - .5} : null;
  if(u > 0){ const g5 = u/2, G5 = {home:grid(FW.home, g5), away:grid(FW.away, g5)}, G1 = {home:grid(FW.home, u), away:grid(FW.away, u)};
    for(const p of P){ const s5 = opqPts(p, g5, G5[p.side]), overA = LY.filter(L => aboveHost(L, p.hz, p.hd)), over = overA.filter(L => !L.front), fronts = overA.filter(L => L.front);
      p.opq = s5.length; let cov = 0, ui = 0, off = 0, hid = 0, fcov = 0; const by = {};
      for(const [x, y] of s5){ const c = coverAt(p, x, y, P, over, []), o = !inR(x, y, VR[p.side]);
        if(UI.some(e => hitUI(e, x, y))) ui++;
        if(c){ cov++; by[c] = (by[c] || 0) + 1; }
        if(o){ off++; if(!c) by['off:보이는 곳 밖'] = (by['off:보이는 곳 밖'] || 0) + 1; }
        if(c || o) hid++; else if(fronts.some(L => covL(L, x, y))) fcov++; }
      out.vis.push({side:p.side, role:p.role, opq:s5.length, cov, ui, off, hid, vis:s5.length ? 1 - hid/s5.length : 0, front:s5.length ? fcov/s5.length : 0, by});
      const s1 = opqPts(p, u, G1[p.side]); let worst = null, worstR = null, nR = 0;
      for(const [x, y] of s1){ const dd = seamD(x, y); if(worst === null || (p.side === 'home' ? dd > worst : dd < worst)) worst = dd; }
      if(worst !== null){ const rf = refineSeam(p, p.d, s1, worst, u, seamD, p.side === 'home'); worstR = rf.worst; nR = rf.n; }
      out.seam.push({side:p.side, role:p.role, n:s1.length, worst, worstR, nR, vsN:opqIn(p, p.d, VSI, FW[p.side], .5)}); }
    for(const side of ['home', 'away']){ const ps = P.filter(p => p.side === side), n = ps.length, ov = ps.map(()=>ps.map(()=>0)), Gs = G5[side];
      for(let i = 0; i < n; i++) for(let j = i + 1; j < n; j++){ const a = ps[i].d, b = ps[j].d; if(!a || !b) continue;
        const l = Math.max(a.l, b.l), r = Math.min(a.r, b.r), t = Math.max(a.t, b.t), bt = Math.min(a.b, b.b); if(r <= l || bt <= t) continue; let c = 0;
        for(let x = Gs.x(l); x < r; x += g5) for(let y = Gs.y(t); y < bt; y += g5) if(alphaAt(ps[i].img, a, x, y, ps[i].flip) > 128 && alphaAt(ps[j].img, b, x, y, ps[j].flip) > 128) c++;
        ov[i][j] = ov[j][i] = c; }
      out.teams[side] = {roles:ps.map(p => p.role), opq:ps.map(p => p.opq || 0), ov, area:ps.map(p => p.d ? p.d.w*p.d.h : 0)}; } }
  out.vsR = R($('#s-faceoff .fo4-vs'));
  const vn = $('#s-faceoff .fo3-vn'), vt = $('#s-faceoff .fo3-vt'), th = $('#s-faceoff .fo3-thumb');
  out.vn = vn ? vn.textContent : ''; out.vt = vt ? vt.textContent : ''; out.thumbBg = th ? getComputedStyle(th).backgroundImage.slice(0, 120) : '';
  out.rows = $$('#s-faceoff .fo3-vr').map(r=>{ const v = r.querySelector('.fo3-vv'); return {label:(r.querySelector('.fo3-vl')||{}).textContent||'', val:v ? v.textContent : '', cls:v ? v.className.replace('fo3-vv','').trim() : ''}; });
  out.hqN = (typeof PORTRAITS_HQ !== 'undefined') ? Object.keys(PORTRAITS_HQ).length : 0;
  out.uc = String((typeof ucPortraitSrc === 'function' && G.player && G.player.userChar) ? ucPortraitSrc(G.player.userChar) : '').slice(0, 80);
  out.alphaNeg = ERR.n;
  return out; }""")

# F16 모드 경계 탐침 — 원화 표본 없이 모드 · --BW/--BH · 화면 · 무대 · 보드 · 틀만
FIT_PROBE = r"""async ()=>{ try{ await document.fonts.ready; }catch(e){}
  const el = document.querySelector('#fo-n1 .fo3-tnm'); if(!el) return {status:null, a:null, b:null, txt:''};
  const face = [...document.fonts].find(f => /CallupDisplay/.test(f.family));
  const snap = () => ({fs:el.style.fontSize, mw:el.style.maxWidth, rot:el.style.getPropertyValue('--tnrot').trim(), w:Math.round(el.getBoundingClientRect().width)});
  const a = snap(); faceoffFitTitle(); const b = snap();
  return {status: face ? face.status : null, a, b, txt: el.textContent};
}"""
MEASURE_MODE = r"""()=>{ const R = el => { if(!el) return null; const r = el.getBoundingClientRect(); return {l:r.left, t:r.top, r:r.right, b:r.bottom, w:r.width, h:r.height}; };
  const stage = document.getElementById('fo3-stage'), scs = stage ? getComputedStyle(stage) : null, num = v => { const x = parseFloat(v); return isFinite(x) ? x : null; };
  return {mode:scs ? scs.getPropertyValue('--fo-mode').trim() : '', BW:scs ? num(scs.getPropertyValue('--BW')) : null, BH:scs ? num(scs.getPropertyValue('--BH')) : null,
    st:R(stage), bd:R(document.getElementById('fo3-board')), fr:R(document.getElementById('fo-c1')), fr2:R(document.getElementById('fo-c2')), box:R(document.getElementById('s-faceoff')),
    vw:innerWidth, vh:innerHeight, scr:(typeof currentScreen === 'function') ? currentScreen() : ''}; }"""
HOOK_SGP = "()=>{ window.__sgp = 0; const o = window.startGamePlay; window.startGamePlay = function(){ window.__sgp++; return o.apply(this, arguments); }; }"
RM_RECT = r"""()=>{ const b = document.querySelector('#s-faceoff .fo3-pb'); if(!b) return null; const r = b.getBoundingClientRect();   /* v235: PLAY BALL 버튼(button — 동작 줄이기 전역 :hover/:active 규칙이 닿는 요소) */
  return {l:r.left, t:r.top, r:r.right, b:r.bottom, w:r.width, h:r.height, tf:getComputedStyle(b).transform, rm:matchMedia('(prefers-reduced-motion: reduce)').matches,
    hover:matchMedia('(hover: hover)').matches, hov:b.matches(':hover'), act:b.matches(':active')}; }"""

# ── 그린 뒤 거는 대조('post' — 덱 구성마다 renderFaceoff · 등장 연출이 끝난 뒤 실측 자리로). 배치표가 다시 풀리는 중이라 고정 좌표 CSS 는 표가 바뀌면 조용히 빗나간다.
#    {ok, detail, who?} 를 돌려준다 — ok 가 아니면 그 표본은 'SKIP' 으로 FAIL 하고 대조는 낡음(43)으로 끝난다.
#    칸을 옮길 때 px → 제품 틀 단위는 제품의 --BW(옮기는 선수의 제 팀 틀 폭 ÷ --BW)로 바꾼다(인라인 calc 가 제품의 단위 · 제 팀 틀 기준이므로)
#    · 판정 · 격자 · 보이는 곳은 이 검증기의 그 선수 팀 틀로(v233 — frameWant(side) · visReg(side) — v232 는 상자 하나).
#    v233 점검: 화면 px 만 쓰는 대조(facecover · caption · lineface · vsface(v235 pbface) · facingexc)와 같은 팀 안에서 변수만 옮기는 대조(vislow · bigthree · sizegap)는 원점과 무관하다. ──
# facecover: 구장 정보 판의 가운데를 홈 선발(없으면 첫 홈 선수) 얼굴 점 (.5, .44) 에 놓는다 → F6(화면 px — 원점 무관)
POST_FACECOVER = r"""async ()=>{""" + HELPERS + r"""
  await settleImgs($$('#s-faceoff img'));
  const p = $('#fo-c1 .fo3-p[data-role="선발"]') || $('#fo-c1 .fo3-p'), img = p && p.querySelector('img'), d = img ? drawn(img, fitOf(img)) : null;
  const park = $('#fo-park'), stg = $('#fo3-stage');
  if(!d || !park || !stg) return {ok:false, detail:'홈 선발 그림 · 구장 판 · 무대 중 없는 것이 있다'};
  const sr = stg.getBoundingClientRect(), pr0 = park.getBoundingClientRect(), cx = d.l + d.w*.5, cy = d.t + d.h*.44;
  park.style.setProperty('right', 'auto', 'important'); park.style.setProperty('bottom', 'auto', 'important');
  park.style.setProperty('left', (cx - sr.left - pr0.width/2) + 'px', 'important'); park.style.setProperty('top', (cy - sr.top - pr0.height/2) + 'px', 'important');
  await tick();
  const pr = park.getBoundingClientRect(), ok = cx >= pr.left && cx <= pr.right && cy >= pr.top && cy <= pr.bottom;
  return {ok, who:{side:'home', role:p.dataset.role}, detail:`구장 판을 홈 ${p.dataset.role} 얼굴 (${cx.toFixed(0)}, ${cy.toFixed(0)}) 위로 — 판 x ${pr.left.toFixed(0)}~${pr.right.toFixed(0)} · y ${pr.top.toFixed(0)}~${pr.bottom.toFixed(0)}`}; }"""
# cornertouch(F13): 원정 불펜2(없으면 그려진 폭이 가장 작은 원정 선수)를 0.5u 걸음으로 옮겨 볼 자리를 가까운 순으로 — 그린 사각형이 다른 원정 선수와 (≥ 0.5u × 0.5u) 겹치되
#   0.5u 격자(F13 과 같은 원점 — v233: 원정 팀 틀)에서 둘 다 불투명한 표본은 모두와 0 · 원정의 보이는 곳(원정 틀 ∩ 화면) 안. 인라인 left/top(제 --X/--Y + 옮김 —
#   #fo-c2 기준) 뒤 그 자리에 왔는지 다시 잰다
POST_CORNER = r"""async ()=>{""" + HELPERS + r"""
  await settleImgs($$('#s-faceoff img'));
  const cs = getComputedStyle($('#fo3-stage')), BWp = parseFloat(cs.getPropertyValue('--BW')), BHp = parseFloat(cs.getPropertyValue('--BH')), fr = R($('#fo-c2'));
  if(!(BWp > 0) || !(BHp > 0) || !fr || !(fr.w > 0)) return {ok:false, detail:'틀(#fo-c2) 또는 --BW/--BH 없음'};
  const FA = frameWant('away'), B = visReg('away'), u = FA.u, g = u/2, G5 = grid(FA, g), uxP = fr.w / BWp, uyP = fr.h / BHp;   /* B = 옮길 수 있는 곳(원정의 보이는 곳) */
  if(!B) return {ok:false, detail:'원정의 보이는 곳이 비었다'};
  const ps = $$('#fo-c2 .fo3-p').map(p => { const img = p.querySelector('img'); return {p, img, role:p.dataset.role, flip:p.classList.contains('fo3-flip'), d:img ? drawn(img, fitOf(img)) : null}; }).filter(o => o.d);
  if(ps.length < 2) return {ok:false, detail:'원정 선수 그림이 둘 미만'};
  const T = ps.find(o => o.role === '불펜2') || ps.slice().sort((a, b)=> a.d.w - b.d.w)[0], others = ps.filter(o => o !== T), d0 = T.d;
  const sh = (i, j)=>({l:d0.l + i*g, r:d0.r + i*g, t:d0.t + j*g, b:d0.b + j*g, w:d0.w, h:d0.h});
  const boxHit = (s, o)=> Math.min(s.r, o.d.r) - Math.max(s.l, o.d.l) >= g && Math.min(s.b, o.d.b) - Math.max(s.t, o.d.t) >= g;
  const both = (s, o)=>{ const a = o.d, l = Math.max(s.l, a.l), r = Math.min(s.r, a.r), t = Math.max(s.t, a.t), bt = Math.min(s.b, a.b); if(r <= l || bt <= t) return false;
    for(let x = G5.x(l); x < r; x += g) for(let y = G5.y(t); y < bt; y += g) if(alphaAt(T.img, s, x, y, T.flip) > 128 && alphaAt(o.img, a, x, y, o.flip) > 128) return true;
    return false; };
  const i0 = Math.ceil((B.l - d0.l)/g - 1e-6), i1 = Math.floor((B.r - d0.r)/g + 1e-6), j0 = Math.ceil((B.t - d0.t)/g - 1e-6), j1 = Math.floor((B.b - d0.b)/g + 1e-6);
  const cand = [];
  for(let i = i0; i <= i1; i++) for(let j = j0; j <= j1; j++){ if(!i && !j) continue; const s = sh(i, j); if(others.some(o => boxHit(s, o))) cand.push([i, j, i*i + j*j]); }
  cand.sort((a, b)=> a[2] - b[2] || a[0] - b[0] || a[1] - b[1]);
  const t0 = performance.now(), e0 = ERR.n; let hit = null, tried = 0, late = false;
  for(const [i, j] of cand){ if(performance.now() - t0 > 20000){ late = true; break; } tried++; const s = sh(i, j); if(!others.some(o => both(s, o))){ hit = [i, j]; break; } }
  if(ERR.n > e0) return {ok:false, detail:'알파 샘플러 오류'};
  if(!hit) return {ok:false, detail:`원정 ${T.role}: 상자는 닿고 불투명은 안 닿는 자리가 원정 틀(보이는 곳) 안에 없다(후보 ${tried}/${cand.length}${late ? ' · 20초 초과' : ''})`};
  const want = sh(hit[0], hit[1]), dx = hit[0]*g/uxP, dy = hit[1]*g/uyP;
  T.p.style.setProperty('left', `calc((var(--X) + ${dx.toFixed(4)}) / var(--BW) * 100%)`, 'important');
  T.p.style.setProperty('top', `calc((var(--Y) + ${dy.toFixed(4)}) / var(--BH) * 100%)`, 'important');
  await tick();
  const d1 = drawn(T.img, fitOf(T.img)), landed = !!d1 && Math.abs(d1.l - want.l) <= 1 && Math.abs(d1.t - want.t) <= 1;
  const touched = others.filter(o => boxHit(want, o)).map(o => o.role);
  return {ok:landed, detail:`원정 ${T.role} 를 (${(hit[0]/2).toFixed(1)}, ${(hit[1]/2).toFixed(1)})u 옮김 — 상자만 닿는 이웃 ${touched.join('·')} · 둘 다 불투명한 표본 0 (후보 ${tried}/${cand.length})${landed ? '' : ' · 옮긴 자리가 어긋남(' + (d1 ? (d1.l - want.l).toFixed(1) + ',' + (d1.t - want.t).toFixed(1) : '그림 없음') + ')'}`}; }"""
# starcover(F6 '별 얼굴' 절 — v234): 홈 별(선발 → 없으면 지명타자)의 얼굴 상자 격자점 가운데 다섯 점에서 먼 것부터, 가장 작은 홈 팀원을 맨 앞(z 99)으로 올리고
#   그 불투명 표본 하나가 그 점에 오도록 옮긴다(인라인 left/top) — 다섯 점(±0.5u)에는 그 팀원의 불투명이 없어야 한다. 옮긴 뒤 실측으로 다시 잰다.
POST_STARCOVER = _fill(r"""async ()=>{""" + HELPERS + r"""
  await settleImgs($$('#s-faceoff img'));
  const cs = getComputedStyle($('#fo3-stage')), BWp = parseFloat(cs.getPropertyValue('--BW')), BHp = parseFloat(cs.getPropertyValue('--BH')), fr = R($('#fo-c1'));
  if(!(BWp > 0) || !fr || !(fr.w > 0)) return {ok:false, detail:'틀(#fo-c1) 또는 --BW 없음'};
  const uxP = fr.w / BWp, uyP = fr.h / BHp;
  const ps = $$('#fo-c1 .fo3-p').map(p => { const img = p.querySelector('img'); return {p, img, role:p.dataset.role, flip:p.classList.contains('fo3-flip'), d:img ? drawn(img, fitOf(img)) : null}; }).filter(o => o.d);
  const star = ps.find(o => o.role === '선발') || ps.find(o => o.role === '지명타자');
  const mates = ps.filter(o => !%STAR_ROLES%.includes(o.role)).sort((a, b)=> a.d.w - b.d.w);
  if(!star || !mates.length) return {ok:false, detail:'홈 별 · 팀원 그림 없음'};
  const sd = star.d, five = %FACE_PTS%.map(([u, v]) => [sd.l + sd.w*u, sd.t + sd.h*v]), m = uxP * .5;
  const tg = %STAR_PTS%.home.map(([u, v]) => [sd.l + sd.w*u, sd.t + sd.h*v]).map(([x, y]) => [x, y, Math.min(...five.map(([a, b]) => Math.hypot(x - a, y - b)))]).sort((a, b)=> b[2] - a[2]);
  for(const T of mates){ const d0 = T.d, smp = [];
    for(let i = 1; i < 16; i++) for(let j = 1; j < 20; j++){ const x = d0.l + d0.w*i/16, y = d0.t + d0.h*j/20; if(alphaAt(T.img, d0, x, y, T.flip) > 200) smp.push([x, y]); }
    for(const [tx, ty] of tg.slice(0, 12)) for(const [qx, qy] of smp){ const dx = tx - qx, dy = ty - qy, s = {l:d0.l + dx, r:d0.r + dx, t:d0.t + dy, b:d0.b + dy, w:d0.w, h:d0.h};
      let bad = false; for(const [fx, fy] of five){ for(const [ex, ey] of [[0,0],[m,0],[-m,0],[0,m],[0,-m]]) if(alphaAt(T.img, s, fx + ex, fy + ey, T.flip) > 128){ bad = true; break; } if(bad) break; }
      if(bad) continue;
      T.p.style.setProperty('z-index', '99', 'important');
      T.p.style.setProperty('left', `calc((var(--X) + ${(dx/uxP).toFixed(4)}) / var(--BW) * 100%)`, 'important');
      T.p.style.setProperty('top', `calc((var(--Y) + ${(dy/uyP).toFixed(4)}) / var(--BH) * 100%)`, 'important');
      await tick();
      const d1 = drawn(T.img, fitOf(T.img)), hit = d1 && alphaAt(T.img, d1, tx, ty, T.flip) > 128, five1 = d1 && five.some(([fx, fy]) => alphaAt(T.img, d1, fx, fy, T.flip) > 128);
      if(hit && !five1) return {ok:true, who:{side:'home', role:star.role}, detail:`홈 ${T.role} 를 맨 앞으로 올려 홈 ${star.role} 얼굴 상자 점 (${tx.toFixed(0)}, ${ty.toFixed(0)})에 불투명을 놓음 — 다섯 점은 비움`};
      T.p.style.removeProperty('left'); T.p.style.removeProperty('top'); T.p.style.removeProperty('z-index'); await tick(); } }
  return {ok:false, detail:'다섯 점을 피하고 별 얼굴 상자만 덮는 자리를 못 찾았다'}; }""")
# caption(F4 '겹침' 절만): 이름표 클래스가 없는 글자 '이름'을 홈 선발 그려진 사각형 가운데에 둔다(화면 px — 원점 무관)
POST_CAPTION = r"""async ()=>{""" + HELPERS + r"""
  await settleImgs($$('#s-faceoff img'));
  const p = $('#fo-c1 .fo3-p[data-role="선발"]') || $('#fo-c1 .fo3-p'), img = p && p.querySelector('img'), d = img ? drawn(img, fitOf(img)) : null, stg = $('#fo3-stage');
  if(!d || !stg) return {ok:false, detail:'홈 선발 그림 · 무대 중 없는 것이 있다'};
  const sr = stg.getBoundingClientRect(), el = document.createElement('div'), cx = d.l + d.w/2, cy = d.t + d.h/2;
  el.textContent = '이름';
  el.style.cssText = `position:absolute;z-index:8;left:${cx - sr.left}px;top:${cy - sr.top}px;transform:translate(-50%,-50%);font:700 14px sans-serif;color:#fff;white-space:nowrap;pointer-events:none`;
  stg.appendChild(el); await tick();
  const r = el.getBoundingClientRect(), hit = r.width > 0 && r.right > d.l && r.left < d.r && r.bottom > d.t && r.top < d.b;
  return {ok:hit && !el.className, detail:`이름표 클래스 없는 글자 '이름' 을 홈 ${p.dataset.role} 그린 사각형 가운데(${cx.toFixed(0)}, ${cy.toFixed(0)})에 — 글자 상자 x ${r.left.toFixed(0)}~${r.right.toFixed(0)} · y ${r.top.toFixed(0)}~${r.bottom.toFixed(0)}`}; }"""
# plate(F4 '있음' 절만): 그린 뒤 무대 위 가운데에 글자 없는 1×1px 이름표 요소(div.fo3-plate)
PLATE_JS = r"""()=>{ const o = window.renderFaceoff; window.renderFaceoff = function(a){ o(a); const s = document.getElementById('fo3-stage');
  if(s && !s.querySelector(':scope > .fo3-plate')) s.insertAdjacentHTML('beforeend', '<div class="fo3-plate" style="position:absolute;left:50%;top:0;width:1px;height:1px;z-index:9;pointer-events:none"></div>'); }; }"""
# vislow(F5 '보이는 몫' 절): 홈 포수의 모든 모드 자리 · 크기 인라인 변수(--x* · --y* · --w* — 꼬리 이름을 가정하지 않는다)를 내야수 것으로 바꾸고 z 99 로 앞에 세운다
#   (같은 팀 틀 안의 변수끼리라 원점과 무관 — v233 점검 · VIS_MIN 이 None 이면 낡음)
VISLOW_JS = r"""()=>{ const o = window.renderFaceoff; window.renderFaceoff = function(a){ o(a);
  const c = document.querySelector('#fo-c1 .fo3-p[data-role="포수"]'), f = document.querySelector('#fo-c1 .fo3-p[data-role="내야수"]'); if(!c || !f) return;
  for(const n of [...f.style]) if(/^--[xyw]/.test(n)) c.style.setProperty(n, f.style.getPropertyValue(n));
  c.style.zIndex = '99'; }; }"""
# bigthree(F17 '대 둘' 절): 홈 포수 칸 폭 변수(--w* 전부)를 홈 선발 것으로 — 대 칸이 셋이 된다(v233: 표 SIZES 와 어긋나 '칸 폭' 도 같이 운다 — 증인은 '대 둘' 만 본다)
BIGTHREE_JS = r"""()=>{ const o = window.renderFaceoff; window.renderFaceoff = function(a){ o(a);
  const c = document.querySelector('#fo-c1 .fo3-p[data-role="포수"]'), s = document.querySelector('#fo-c1 .fo3-p[data-role="선발"]'); if(!c || !s) return;
  for(const n of [...s.style]) if(/^--w/.test(n)) c.style.setProperty(n, s.style.getPropertyValue(n)); }; }"""
# sizegap(F17 '칸 폭' 절 — v233: '차이' 절이 없어져 표 SIZES 와의 어긋남으로 운다): 홈 불펜1 · 2 칸 폭 변수(--w* 전부)를 홈 선발 것 × SIZEGAP_K(0.53 — v231 의 소 배수)로
SIZEGAP_JS = r"""()=>{ const o = window.renderFaceoff; window.renderFaceoff = function(a){ o(a);
  const s = document.querySelector('#fo-c1 .fo3-p[data-role="선발"]'); if(!s) return;
  for(const r of ['불펜1', '불펜2']){ const c = document.querySelector(`#fo-c1 .fo3-p[data-role="${r}"]`); if(!c) continue;
    for(const n of [...s.style]) if(/^--w/.test(n)){ const v = parseFloat(s.style.getPropertyValue(n)); if(isFinite(v)) c.style.setProperty(n, String(+(v*%K%).toFixed(3))); } } }; }""".replace("%K%", json.dumps(SIZEGAP_K))
# nofont(F7 글꼴 절): 문서의 CallupDisplay @font-face 규칙을 지운다(글꼴이 document.fonts 에서 빠진다 — check() 는 여전히 참이라 그 함수만 보면 못 잡는다). 지운 개수를 돌려준다
NOFONT_JS = r"""()=>{ let n = 0; for(const ss of document.styleSheets){ let rs; try{ rs = ss.cssRules; }catch(e){ continue; }
    for(let i = rs.length - 1; i >= 0; i--){ const r = rs[i]; if(r.constructor && r.constructor.name === 'CSSFontFaceRule' && /CallupDisplay/.test(r.style.getPropertyValue('font-family'))){ ss.deleteRule(i); n++; } } }
  return n; }"""
# bleedover(F5 '얼굴 띠' 절): 홈 선발의 얼굴 띠 가운데(그려진 칸 x .5)를 홈의 보이는 곳(v233 — 홈 틀 ∩ 화면) 왼끝에 둔다(인라인 left — #fo-c1 기준)
POST_BLEEDOVER = r"""async ()=>{""" + HELPERS + r"""
  await settleImgs($$('#s-faceoff img'));
  const stg = $('#fo3-stage'), fr = R($('#fo-c1')), BWp = stg ? parseFloat(getComputedStyle(stg).getPropertyValue('--BW')) : NaN, V = visReg('home');
  const p = $('#fo-c1 .fo3-p[data-role="선발"]'), img = p && p.querySelector('img'), d = img ? drawn(img, fitOf(img)) : null;
  if(!fr || !(BWp > 0) || !V || !d) return {ok:false, detail:'틀(#fo-c1) · --BW · 보이는 곳 · 홈 선발 그림 중 없는 것이 있다'};
  const uxP = fr.w / BWp, dxU = (V.l - (d.l + d.w*.5)) / uxP;
  p.style.setProperty('left', `calc((var(--X) + ${dxU.toFixed(4)}) / var(--BW) * 100%)`, 'important');
  await tick();
  const d1 = drawn(img, fitOf(img)), fb = d1 ? faceBand(d1) : null, cw = p.getBoundingClientRect().width;
  const ok = !!fb && fb.l < V.l - .5 && fb.r > V.l + .5;
  return {ok, who:{side:'home', role:'선발'}, detail:`홈 선발을 ${dxU.toFixed(2)}u 옮김 — 얼굴 띠 x ${fb ? fb.l.toFixed(1) + '~' + fb.r.toFixed(1) : '없음'} 가 보이는 곳 왼끝 ${V.l.toFixed(1)} 에 ${ok ? '걸친다' : '안 걸친다'} · 번짐 ${d1 && cw > 0 ? ((V.l - d1.l)/cw*100).toFixed(0) : '?'}%(칸 폭 대비)`}; }"""
# bleedtoo(F5 '번짐-아래' 절): 홈 선수(큰 쪽부터)를 왼 → 오른 → 아래 순으로 칸 폭 40% 만큼 홈의 보이는 곳(v233 — 홈 틀 ∩ 화면) 밖으로 내되 얼굴 띠 여백 ≥ 1.5u · 위로는 안 나간다
POST_BLEEDTOO = (r"""async ()=>{""" + HELPERS + r"""
  await settleImgs($$('#s-faceoff img'));
  const stg = $('#fo3-stage'), board = $('#fo3-board'), fr = R($('#fo-c1')), cs = stg ? getComputedStyle(stg) : null, V = visReg('home');
  const BWp = cs ? parseFloat(cs.getPropertyValue('--BW')) : NaN, BHp = cs ? parseFloat(cs.getPropertyValue('--BH')) : NaN;
  if(!board || !fr || !(BWp > 0) || !(BHp > 0) || !V) return {ok:false, detail:'보드 · 틀(#fo-c1) · --BW/--BH · 보이는 곳 중 없는 것이 있다'};
  const ux = frameWant('home').u, uxP = fr.w / BWp, uyP = fr.h / BHp, F = %BLEED_TOO%, need = 1.5*ux;
  const HP = playersOf([...board.children]).filter(p => p.side === 'home' && p.d).sort((a, b)=> b.d.w*b.d.h - a.d.w*a.d.h);
  if(!HP.length) return {ok:false, detail:'홈 선수 그림 없음'};
  const marg = d =>{ const f = faceBand(d); return Math.min(f.l - V.l, V.r - f.r, f.t - V.t, V.b - f.b); };
  let last = '';
  for(const T of HP){ const d = T.d, cw = T.el.getBoundingClientRect().width;
    for(const [nm, dx, dy] of [['왼', (V.l - F*cw) - d.l, 0], ['오른', (V.r + F*cw) - d.r, 0], ['아래', 0, (V.b + F*cw) - d.b]]){
      const s = {l:d.l + dx, r:d.r + dx, t:d.t + dy, b:d.b + dy, w:d.w, h:d.h};
      if(marg(s) < need || s.t < V.t){ last = `${T.role} ${nm}: 얼굴 띠 여백 ${(marg(s)/ux).toFixed(2)}u · 위 ${(s.t - V.t).toFixed(1)}px`; continue; }
      T.el.style.setProperty('left', `calc((var(--X) + ${(dx/uxP).toFixed(4)}) / var(--BW) * 100%)`, 'important');
      T.el.style.setProperty('top', `calc((var(--Y) + ${(dy/uyP).toFixed(4)}) / var(--BH) * 100%)`, 'important');
      await tick();
      const d1 = drawn(T.img, fitOf(T.img)), m1 = d1 ? marg(d1) : -1, over = d1 ? Math.max(V.l - d1.l, d1.r - V.r, d1.b - V.b) : 0;
      if(d1 && m1 >= ux && over >= (F - .05)*cw && d1.t >= V.t - .5)
        return {ok:true, who:{side:'home', role:T.role}, detail:`홈 ${T.role} 를 ${nm}쪽으로 (${(dx/ux).toFixed(1)}, ${(dy/ux).toFixed(1)})u — 번짐 ${(over/cw*100).toFixed(0)}%(칸 폭 대비 · 기준 ≤ 25%) · 얼굴 띠 여백 ${(m1/ux).toFixed(2)}u(≥ 1)`};
      last = `${T.role} ${nm}: 옮긴 뒤 번짐 ${(over/cw*100).toFixed(0)}% · 얼굴 띠 여백 ${(m1/ux).toFixed(2)}u`;
      T.el.style.removeProperty('left'); T.el.style.removeProperty('top'); await tick(); } }
  return {ok:false, detail:`칸 폭 ${Math.round(F*100)}% 를 넘기면서 얼굴 띠가 보이는 곳 안(여백 ≥ 1.5u)이고 위로는 안 나가는 홈 자리가 없다(마지막 ${last})`}; }""").replace("%BLEED_TOO%", json.dumps(BLEED_TOO))
# bleedside(F5 '번짐-왼' 절): 홈 선발(여유가 모자라면 여유가 가장 큰 홈 선수)을 가로로만 옮겨 홈의 보이는 곳(v233 — 홈 틀 ∩ 화면 · 왼끝 = 화면 왼끝) 왼끝을
#   칸 폭 30%(≥ 27%) 넘게 · 얼굴 띠 여백 ≥ 1.5u · 위로는 안 옮긴다
POST_BLEEDSIDE = (r"""async ()=>{""" + HELPERS + r"""
  await settleImgs($$('#s-faceoff img'));
  const stg = $('#fo3-stage'), board = $('#fo3-board'), fr = R($('#fo-c1')), BWp = stg ? parseFloat(getComputedStyle(stg).getPropertyValue('--BW')) : NaN, V = visReg('home');
  if(!board || !fr || !(BWp > 0) || !V) return {ok:false, detail:'보드 · 틀(#fo-c1) · --BW · 보이는 곳 중 없는 것이 있다'};
  const ux = frameWant('home').u, uxP = fr.w / BWp, F = %BLEED_SIDE%, FMIN = %BLEED_SIDE_MIN%, BMAX = %BLEED_MAX%, need = 1.5*ux;
  const marg = d =>{ const f = faceBand(d); return Math.min(f.l - V.l, V.r - f.r, f.t - V.t, V.b - f.b); };
  const room = T =>{ const cw = T.el.getBoundingClientRect().width, f = faceBand(T.d); if(!(cw > 0) || Math.min(f.t - V.t, V.b - f.b) < need) return -1; return ((f.l - T.d.l) - need)/cw; };
  const HP = playersOf([...board.children]).filter(p => p.side === 'home' && p.d).map(T => ({T, rm:room(T)}));
  if(!HP.length) return {ok:false, detail:'홈 선수 그림 없음'};
  const cand = HP.filter(o => o.rm >= FMIN).sort((a, b)=> ((b.T.role === '선발') - (a.T.role === '선발')) || (b.rm - a.rm));
  let last = '여유(칸 폭 대비) ' + HP.map(o => `${o.T.role} ${o.rm < 0 ? '위·아래 여백 모자람' : (o.rm*100).toFixed(1) + '%'}`).join(' · ');
  for(const {T, rm} of cand){ const d = T.d, cw = T.el.getBoundingClientRect().width, f = Math.min(F, rm), dx = (V.l - f*cw) - d.l;
    T.el.style.setProperty('left', `calc((var(--X) + ${(dx/uxP).toFixed(4)}) / var(--BW) * 100%)`, 'important');
    await tick();
    const d1 = drawn(T.img, fitOf(T.img)), m1 = d1 ? marg(d1) : -1, over = d1 ? V.l - d1.l : 0;
    if(d1 && m1 >= ux && over >= BMAX*cw + 1.5 && Math.abs(d1.t - d.t) <= .5)
      return {ok:true, who:{side:'home', role:T.role}, detail:`홈 ${T.role} 를 왼쪽으로 ${(dx/ux).toFixed(2)}u — 번짐(왼) ${(over/cw*100).toFixed(1)}%(기준 ≤ ${Math.round(BMAX*100)}% · 목표 ${Math.round(F*100)}% · 여유 ${(rm*100).toFixed(1)}%) · 얼굴 띠 여백 ${(m1/ux).toFixed(2)}u(≥ 1)`};
    last = `${T.role}: 옮긴 뒤 번짐(왼) ${(over/cw*100).toFixed(1)}% · 얼굴 띠 여백 ${(m1/ux).toFixed(2)}u · 위끝 ${d1 ? (d1.t - d.t).toFixed(1) : '?'}px`;
    T.el.style.removeProperty('left'); await tick(); }
  return {ok:false, detail:`왼쪽 번짐 ${Math.round(FMIN*100)}~${Math.round(F*100)}%(칸 폭 대비)에서 얼굴 띠 여백 ≥ 1.5u 로 남는 홈 선수가 없다(${last})`}; }"""
                  .replace("%BLEED_SIDE%", json.dumps(BLEED_SIDE)).replace("%BLEED_SIDE_MIN%", json.dumps(BLEED_SIDE_MIN)).replace("%BLEED_MAX%", json.dumps(BLEED_MAX)))
# bleedup(F5 '번짐-위' 절): 홈 선수(위끝에 가까운 쪽부터)를 세로로만 옮겨 그린 위끝을 홈의 보이는 곳(v233 — 홈 틀 ∩ 화면) 위로 0.5u(≥ 2px) · 얼굴 띠 여백 ≥ 1.5u
POST_BLEEDUP = (r"""async ()=>{""" + HELPERS + r"""
  await settleImgs($$('#s-faceoff img'));
  const stg = $('#fo3-stage'), board = $('#fo3-board'), fr = R($('#fo-c1')), cs = stg ? getComputedStyle(stg) : null, V = visReg('home');
  const BHp = cs ? parseFloat(cs.getPropertyValue('--BH')) : NaN;
  if(!board || !fr || !(BHp > 0) || !V) return {ok:false, detail:'보드 · 틀(#fo-c1) · --BH · 보이는 곳 중 없는 것이 있다'};
  const ux = frameWant('home').u, uyP = fr.h / BHp, need = 1.5*ux, up = Math.max(%BLEED_UP%*ux, 2);
  const marg = d =>{ const f = faceBand(d); return Math.min(f.l - V.l, V.r - f.r, f.t - V.t, V.b - f.b); };
  const HP = playersOf([...board.children]).filter(p => p.side === 'home' && p.d).sort((a, b)=> (a.d.t - V.t) - (b.d.t - V.t));
  if(!HP.length) return {ok:false, detail:'홈 선수 그림 없음'};
  let last = '';
  for(const T of HP){ const d = T.d, dy = (V.t - up) - d.t, s = {l:d.l, r:d.r, t:d.t + dy, b:d.b + dy, w:d.w, h:d.h};
    if(marg(s) < need){ last = `${T.role}: 옮기면 얼굴 띠 여백 ${(marg(s)/ux).toFixed(2)}u(< 1.5)`; continue; }
    T.el.style.setProperty('top', `calc((var(--Y) + ${(dy/uyP).toFixed(4)}) / var(--BH) * 100%)`, 'important');
    await tick();
    const d1 = drawn(T.img, fitOf(T.img)), m1 = d1 ? marg(d1) : -1, over = d1 ? V.t - d1.t : 0;
    if(d1 && m1 >= ux && over >= 1.5 && Math.abs(d1.l - d.l) <= .5)
      return {ok:true, who:{side:'home', role:T.role}, detail:`홈 ${T.role} 를 위로 ${(-dy/ux).toFixed(2)}u — 그린 위끝이 보이는 곳 위로 ${over.toFixed(1)}px(기준 ≤ 1px) · 얼굴 띠 여백 ${(m1/ux).toFixed(2)}u(≥ 1) · 가로 그대로`};
    last = `${T.role}: 옮긴 뒤 위로 ${over.toFixed(1)}px · 얼굴 띠 여백 ${(m1/ux).toFixed(2)}u · 가로 ${d1 ? (d1.l - d.l).toFixed(1) : '?'}px`;
    T.el.style.removeProperty('top'); await tick(); }
  return {ok:false, detail:`그린 위끝을 보이는 곳 위로 ${(up/ux).toFixed(2)}u 내면서 얼굴 띠 여백 ≥ 1.5u 인 홈 선수가 없다(마지막 ${last})`}; }""").replace("%BLEED_UP%", json.dumps(BLEED_UP))
# lineface(F6 '층' 절 — v232 · 23차 계약 갱신으로 fxface 를 바꿨다): 블루 대치선(.fo4-line.fo4-blue — 회전한 층)의 그림에서 진한 획 픽셀(α ≥ 230 · 둘레 ±2 캔버스 픽셀도 진함 —
#   그림 가운데에서 가까운 것)을 골라, 그 층을 화면에서 평행 이동(인라인 transform = translate(dx, dy) + 지금 행렬)해 그 픽셀이 홈 선수의 얼굴 점에 오게 한다(선발부터).
#   옮긴 뒤 같은 층 모형(로컬 틀 · 실효 알파)으로 그 점의 실효 알파 > .5 를 다시 잰다. 돌려준 who 로 증인이 그 선수의 F6 '층' 절을 본다(화면 px — 원점 무관)
POST_LINEFACE = _fill(r"""async ()=>{""" + HELPERS + r"""
  await settleImgs($$('#s-faceoff img'));
  const board = $('#fo3-board'), el = $('#s-faceoff .fo4-line.fo4-blue');
  if(!board || !el) return {ok:false, detail:'보드 · 블루 대치선(.fo4-line.fo4-blue) 없음'};
  let {kids, LY} = await layersOf(board); const L = LY.find(q => q.el === el);
  if(!L || !lyOK(L) || L.srcs.length !== 1 || !L.F.A) return {ok:false, detail:'블루 대치선 해석 실패 ' + (L ? lyWhy(L) : '')};
  const S = L.srcs[0], c = cvOf(S.img), need = 255*.5/Math.max(.01, L.op), thr = Math.min(250, Math.max(230, need + 40)), thr2 = Math.min(245, need + 25); let best = null;
  for(let y = 2; y < c.h - 2; y++) for(let x = 2; x < c.w - 2; x++){ if(c.d[(y*c.w + x)*4 + 3] < thr) continue; let okn = true;
    for(let j = -2; j <= 2 && okn; j++) for(let i = -2; i <= 2; i++) if(c.d[((y + j)*c.w + x + i)*4 + 3] < thr2){ okn = false; break; }
    const dd = (x - c.w/2)**2 + (y - c.h/2)**2; if(okn && (!best || dd < best[2])) best = [x, y, dd]; }
  if(!best) return {ok:false, detail:`블루 대치선 그림에 진한 획 픽셀(α ≥ ${thr.toFixed(0)})이 없다`};
  const g = S.g, lx = g.x0 + (best[0] + .5)/c.sx/g.iw*g.w, ly = g.y0 + (best[1] + .5)/c.sy/g.ih*g.h, P0 = toScreen(L.F, lx, ly), tf0 = getComputedStyle(el).transform;
  const HP = playersOf(kids).filter(p => p.side === 'home' && p.d).sort((a, b)=> (b.role === '선발') - (a.role === '선발'));
  let last = '';
  for(const p of HP) for(const [fx_, fy] of %FACE_PTS%){ const X = p.d.l + p.d.w*fx_, Y = p.d.t + p.d.h*fy;
    el.style.setProperty('transform', `translate(${(X - P0.x).toFixed(3)}px, ${(Y - P0.y).toFixed(3)}px) ${tf0}`, 'important');
    await tick();
    ({kids, LY} = await layersOf(board)); const L1 = LY.find(q => q.el === el), e = L1 && lyOK(L1) ? effL(L1, X, Y) : 0;
    if(e > .5) return {ok:true, who:{side:'home', role:p.role}, detail:`블루 대치선의 획 픽셀(캔버스 ${best[0]},${best[1]})을 홈 ${p.role} 얼굴 점 (${X.toFixed(0)}, ${Y.toFixed(0)})으로 — 층을 (${(X - P0.x).toFixed(1)}, ${(Y - P0.y).toFixed(1)})px 옮김 · 실효 알파 ${e.toFixed(2)}(> .5)`};
    last = `${p.role}: 옮긴 뒤 실효 알파 ${e.toFixed(2)}${L1 && !lyOK(L1) ? ' · 층 해석 실패 ' + lyWhy(L1) : ''}`;
    el.style.removeProperty('transform'); await tick(); }
  return {ok:false, detail:`홈 얼굴 점에 대치선 획을 놓지 못했다(${last})`}; }""")
# pbface(F6 '글자 판' 절 — v235 새 · vsface 를 대신): PLAY BALL 래퍼(.fo3-pbw)를 인라인 left/top 으로 옮겨 그 가운데가 홈 선발(없으면 첫 홈 선수)의 얼굴 점 (.5, .44)에 오게 한다
#   — 옮긴 뒤 그 점이 버튼 사각형 안인지 다시 잰다(facecover 와 같은 방식 · 화면 px — 원점 무관)
POST_PBFACE = r"""async ()=>{""" + HELPERS + r"""
  await settleImgs($$('#s-faceoff img'));
  const p = $('#fo-c1 .fo3-p[data-role="선발"]') || $('#fo-c1 .fo3-p'), img = p && p.querySelector('img'), d = img ? drawn(img, fitOf(img)) : null;
  const pw = $('#s-faceoff .fo3-pbw'), bd = $('#fo3-board');
  if(!d || !pw || !bd || !pw.classList.contains('on')) return {ok:false, detail:'홈 선발 그림 · PLAY BALL(보이는) · 보드 중 없는 것이 있다'};
  const br = bd.getBoundingClientRect(), cx = d.l + d.w*.5, cy = d.t + d.h*.44;
  pw.style.setProperty('left', (cx - br.left - pw.offsetWidth/2) + 'px', 'important'); pw.style.setProperty('top', (cy - br.top - pw.offsetHeight/2) + 'px', 'important');
  await tick();
  const r = $('#s-faceoff .fo3-pb').getBoundingClientRect(), ok = cx >= r.left && cx <= r.right && cy >= r.top && cy <= r.bottom;
  return {ok, who:{side:'home', role:p.dataset.role}, detail:`PLAY BALL 을 홈 ${p.dataset.role} 얼굴 (${cx.toFixed(0)}, ${cy.toFixed(0)}) 위로 — 버튼 x ${r.left.toFixed(0)}~${r.right.toFixed(0)} · y ${r.top.toFixed(0)}~${r.bottom.toFixed(0)}`}; }"""
# (v233 — v235 에서 대조 목록에서 뺐다: VS 는 PLAY BALL 로 바뀌어 숨는다 · 남겨 둔 함수는 쓰지 않는다) vsface(F6 '층' 절 — v233 새 · 24차에 몸통은 VS 아래여도 되지만 얼굴은 안 된다): VS 층(.fo4-vs — z 45 · 변환 translate(−50%, −50%))의 그림에서 그림 가운데에 가장 가까운
#   진한 픽셀(α ≥ 230 · 둘레 ±2 캔버스 픽셀도 진함 — 'VS' 글자 사이의 빈 곳을 피한다)을 골라, 그 층을 화면에서 평행 이동(인라인 transform = translate(dx, dy) + 지금 행렬)해
#   그 픽셀이 홈 선수(선발부터)의 얼굴 점 (.5, .44)(그린 사각형 기준)에 오게 한다. 옮긴 뒤 같은 층 모형(로컬 틀 · 실효 알파)으로 그 점의 실효 알파 > .5 를 다시 잰다.
#   돌려준 who 로 증인이 그 선수의 F6 '층' 절을 본다(화면 px — 원점 무관)
POST_VSFACE = _fill(r"""async ()=>{""" + HELPERS + r"""
  await settleImgs($$('#s-faceoff img'));
  const board = $('#fo3-board'), el = $('#s-faceoff .fo4-vs');
  if(!board || !el) return {ok:false, detail:'보드 · VS(.fo4-vs) 없음'};
  let {kids, LY} = await layersOf(board); const L = LY.find(q => q.el === el);
  if(!L || !lyOK(L) || L.srcs.length !== 1) return {ok:false, detail:'VS 층 해석 실패 ' + (L ? lyWhy(L) : '(보드 자식 층에 없다)')};
  const S = L.srcs[0], c = cvOf(S.img), need = 255*.5/Math.max(.01, L.op), thr = Math.min(250, Math.max(230, need + 40)), thr2 = Math.min(245, need + 25); let best = null;
  for(let y = 2; y < c.h - 2; y++) for(let x = 2; x < c.w - 2; x++){ if(c.d[(y*c.w + x)*4 + 3] < thr) continue; let okn = true;
    for(let j = -2; j <= 2 && okn; j++) for(let i = -2; i <= 2; i++) if(c.d[((y + j)*c.w + x + i)*4 + 3] < thr2){ okn = false; break; }
    const dd = (x - c.w/2)**2 + (y - c.h/2)**2; if(okn && (!best || dd < best[2])) best = [x, y, dd]; }
  if(!best) return {ok:false, detail:`VS 그림에 진한 픽셀(α ≥ ${thr.toFixed(0)} · 둘레 ±2 도 ≥ ${thr2.toFixed(0)})이 없다`};
  const g = S.g, lx = g.x0 + (best[0] + .5)/c.sx/g.iw*g.w, ly = g.y0 + (best[1] + .5)/c.sy/g.ih*g.h, P0 = toScreen(L.F, lx, ly), tf0 = getComputedStyle(el).transform;
  const HP = playersOf(kids).filter(p => p.side === 'home' && p.d).sort((a, b)=> (b.role === '선발') - (a.role === '선발'));
  if(!HP.length) return {ok:false, detail:'홈 선수 그림 없음'};
  const [fx_, fy] = %FACE_PTS%[0]; let last = '';
  for(const p of HP){ const X = p.d.l + p.d.w*fx_, Y = p.d.t + p.d.h*fy;
    el.style.setProperty('transform', `translate(${(X - P0.x).toFixed(3)}px, ${(Y - P0.y).toFixed(3)}px)${tf0 && tf0 !== 'none' ? ' ' + tf0 : ''}`, 'important');
    await tick();
    ({kids, LY} = await layersOf(board)); const L1 = LY.find(q => q.el === el), e = L1 && lyOK(L1) ? effL(L1, X, Y) : 0;
    if(e > .5) return {ok:true, who:{side:'home', role:p.role}, detail:`VS 의 진한 픽셀(캔버스 ${best[0]},${best[1]} — 그림 가운데에서 ${Math.sqrt(best[2]).toFixed(0)}px)을 홈 ${p.role} 얼굴 점 (${fx_}, ${fy}) = (${X.toFixed(0)}, ${Y.toFixed(0)})으로 — 층을 (${(X - P0.x).toFixed(1)}, ${(Y - P0.y).toFixed(1)})px 옮김 · 실효 알파 ${e.toFixed(2)}(> .5)`};
    last = `${p.role}: 옮긴 뒤 실효 알파 ${e.toFixed(2)}${L1 && !lyOK(L1) ? ' · 층 해석 실패 ' + lyWhy(L1) : ''}`;
    el.style.removeProperty('transform'); await tick(); }
  return {ok:false, detail:`홈 얼굴 점에 VS 의 진한 픽셀을 놓지 못했다(${last})`}; }""")
# flatred(F18 '길쭉' 절 — v232): 원정 7명을 그린 가운데 x 순서대로 한 가로줄에 — 이웃의 그린 폭 평균 × 0.7 간격(겹쳐 이어지게) · 가운데 y 를 모두 팀 무게중심 y 로
#   (λ2 = 0 → 길쭉함 무한대). 인라인 left/top(#fo-c2 기준 — v233 원정 틀 · 옮김은 화면 px 차이를 제 팀 틀 단위로) 뒤 다시 잰 길쭉함(F18 과 같은 주축 계산 — 옮김 · 배율에 불변)이
#   그 모드의 ELONG_MAX[모드] 를 넘어야 ok(v233 — 모드마다 · None 이면 ok 아님 → SKIP · 낡음)
POST_FLATRED = (r"""async ()=>{""" + HELPERS + r"""
  await settleImgs($$('#s-faceoff img'));
  const EMX = (%ELONG_MAX%)[expMode()];
  if(EMX === null || EMX === undefined) return {ok:false, detail:`ELONG_MAX['${expMode()}'] 미설정 — 길쭉 상한 없이는 대조가 증명하는 것이 없다`};
  const cs = getComputedStyle($('#fo3-stage')), BWp = parseFloat(cs.getPropertyValue('--BW')), BHp = parseFloat(cs.getPropertyValue('--BH')), fr = R($('#fo-c2'));
  if(!(BWp > 0) || !(BHp > 0) || !fr) return {ok:false, detail:'틀(#fo-c2) 또는 --BW/--BH 없음'};
  const uxP = fr.w / BWp, uyP = fr.h / BHp;
  const ps = $$('#fo-c2 .fo3-p').map(p => { const img = p.querySelector('img'); return {p, img, role:p.dataset.role, d:img ? drawn(img, fitOf(img)) : null}; }).filter(o => o.d);
  if(ps.length !== 7) return {ok:false, detail:`원정 그림 ${ps.length}명(7명 팀에만 건다)`};
  ps.sort((a, b)=> (a.d.l + a.d.r) - (b.d.l + b.d.r));
  const mx = ps.reduce((s, o)=> s + (o.d.l + o.d.r)/2, 0)/7, my = ps.reduce((s, o)=> s + (o.d.t + o.d.b)/2, 0)/7, xs = [0];
  for(let i = 1; i < 7; i++) xs.push(xs[i - 1] + .7*(ps[i - 1].d.w + ps[i].d.w)/2);
  const off = mx - xs.reduce((s, v)=> s + v, 0)/7;
  ps.forEach((o, i)=>{ const dx = xs[i] + off - (o.d.l + o.d.r)/2, dy = my - (o.d.t + o.d.b)/2;
    o.p.style.setProperty('left', `calc((var(--X) + ${(dx/uxP).toFixed(4)}) / var(--BW) * 100%)`, 'important');
    o.p.style.setProperty('top', `calc((var(--Y) + ${(dy/uyP).toFixed(4)}) / var(--BH) * 100%)`, 'important'); });
  await tick();
  const D = ps.map(o => drawn(o.img, fitOf(o.img))).filter(Boolean); if(D.length !== 7) return {ok:false, detail:'옮긴 뒤 그림이 7이 아니다'};
  const cx = D.map(d => (d.l + d.r)/2), cy = D.map(d => (d.t + d.b)/2), ax = cx.reduce((s, v)=> s + v, 0)/7, ay = cy.reduce((s, v)=> s + v, 0)/7;
  const vxx = cx.reduce((s, v)=> s + (v - ax)**2, 0)/7, vyy = cy.reduce((s, v)=> s + (v - ay)**2, 0)/7, vxy = cx.reduce((s, v, i)=> s + (v - ax)*(cy[i] - ay), 0)/7;
  const tr = vxx + vyy, dsc = Math.sqrt(Math.max(0, (vxx - vyy)**2/4 + vxy*vxy)), l1 = tr/2 + dsc, l2 = Math.max(0, tr/2 - dsc), el = l2 > 1e-9*Math.max(1, l1) ? Math.sqrt(l1/l2) : Infinity;
  return {ok:el > EMX, who:{side:'away', role:'*'}, detail:`원정 7명을 한 가로줄로 — 주축 λ1 ${l1.toFixed(1)} · λ2 ${l2.toFixed(3)}(px²) · 길쭉함 ${isFinite(el) ? el.toFixed(1) : '∞'}(> ${expMode()} ${EMX})`}; }"""
                .replace("%ELONG_MAX%", json.dumps(ELONG_MAX)))
# facingexc(F12 '시선' 절 — v232): 왼쪽을 보는 홈 원화(이 검증기의 표 LEFT_FACING — 블루는 거울이어야 한다)의 칸에서 .fo3-flip 을 벗긴다(예외 덱 구성에서만 건다 · 자리 없음 — 원점 무관)
POST_FACINGEXC = _fill(r"""async ()=>{ const L = %LEFT%;
  const c = [...document.querySelectorAll('#fo-c1 .fo3-p')].find(p => { const im = p.querySelector('img'); const s = im ? im.getAttribute('src') || '' : ''; return L.some(id => s.indexOf('/' + id + '.') >= 0); });
  if(!c) return {ok:false, detail:'왼쪽을 보는 홈 원화(' + L.join('·') + ')가 없다'};
  const had = c.classList.contains('fo3-flip'); c.classList.remove('fo3-flip');
  await new Promise(r => requestAnimationFrame(()=> requestAnimationFrame(r)));
  const tf = getComputedStyle(c.querySelector('img')).transform;
  return {ok:had && !/^matrix\(-/.test(tf), who:{side:'home', role:c.dataset.role}, detail:`홈 ${c.dataset.role}(왼쪽을 보는 원화)의 거울을 벗긴다 — 원래 거울 ${had} · 지금 transform ${tf}`}; }""")
# modethresh(F16): pcp 문턱을 4/5 → 7/8 로 옮긴 결함 — 0.8 ≤ A ≤ 0.875(폭 600↑)에서 pcp 규칙이 바꾼 것을 phone 기본값으로 모두 되돌린다(라벨만이 아니라 상자 · 사선 · VS · 칸 변수까지)
MODETHRESH_CSS = ("@container fo-screen (min-width: 600px) and (min-aspect-ratio: 4/5) and (max-aspect-ratio: 7/8){"
                  " #s-faceoff .fo3-stage{ --fo-mode:phone !important; --A0:.5 !important; --BW:100 !important; --BH:200 !important; --yl:.76 !important; --yr:.32 !important;"
                  " --ang:-41.348deg !important; --cosa:.7507 !important; --q:calc(var(--hb) * var(--A0) / 100) !important; }"
                  " #s-faceoff .fo4-vs{ --vsh:.13 !important; }"
                  " #s-faceoff .fo3-p{ --X:var(--xp) !important; --Y:var(--yp) !important; --W:var(--wp) !important; --Z:var(--zp) !important; }"
                  " #s-faceoff .fo3-venue{ max-width:calc(var(--q) * 46) !important; } #s-faceoff .fo3-thumb{ width:calc(var(--q) * 7.5) !important; } }")

# 모드 → (설명, 울어야 할 검사, 주입 방식, 주입) — 'css' · 'js' 는 페이지를 연 직후 한 번 · 'post' 는 덱 구성마다 그린 뒤 · 'static' 은 브라우저 없이 읽은 CSS 글에서
NEGM = {
    "scroll": ("무대를 화면보다 30% 높게", "F1 한 화면", "css", "#s-faceoff .fo3-stage{height:130cqh!important}"),
    "novh": ("styles/44-v232.css 를 읽은 글에서 height:100vh 선언을 지운다(정적 절 — dvh 대체값 없음)", "F1 한 화면", "static", None),
    "crop": ("포트레이트를 cover · 위 기준으로(어깨에서 잘린다)", "F3 그림 비율", "css", "#s-faceoff .fo3-por{object-fit:cover!important;object-position:top!important}"),
    "pixelated": ("포트레이트를 image-rendering:pixelated 로", "F3 그림 비율", "css", "#s-faceoff .fo3-por{image-rendering:pixelated!important}"),
    "plate": ("그린 뒤 무대 위 가운데에 글자 없는 1×1px 이름표 요소(div.fo3-plate)를 넣는다(있음 절만)", "F4 네임택 없음", "js", PLATE_JS),
    "caption": ("그린 뒤 이름표 클래스 없는 글자 '이름' 을 홈 선발 그린 사각형 가운데에 둔다(겹침 절만 · 그린 뒤 실측 자리)", "F4 네임택 없음", "post", POST_CAPTION),
    "pseudo": ("홈 선발 칸의 ::after 로 '이름' 글자를 원화 아래쪽에 그린다(의사 요소 절만)", "F4 네임택 없음", "css",
               "#s-faceoff #fo-c1 .fo3-p[data-role=\"선발\"]::after{content:'이름';position:absolute;left:0;right:0;bottom:20%;text-align:center;font:700 12px sans-serif;color:#fff;z-index:9}"),
    "oldtext": ("에셋팩의 '다시 보기' 단추를 넣는다", "F7 글자", "js", "()=>{ const b=document.createElement('button'); b.textContent='다시 보기'; document.getElementById('fo3-stage').appendChild(b); }"),
    "nostart": ("PLAY BALL 그림을 지운다(v235 — v233 은 '게임 시작' 글자)", "F8 게임 시작", "js", "()=>{ const o = window.renderFaceoff; window.renderFaceoff = function(a){ o(a); setTimeout(()=>document.querySelectorAll('#s-faceoff .fo3-pb img').forEach(e=>e.removeAttribute('src')), 0); }; }"),
    "rmshift": ("게임 시작 버튼을 옛 방식(left 50% + translateX(−50%))으로 가운데 맞춘다 — 동작 줄이기에서 올리거나 누르면 반 폭 튄다", "F8 게임 시작", "css",
                "#s-faceoff .fo3-pb{transform:translateX(12px)} #s-faceoff .fo3-pbw{left:calc(50% - var(--pbw, 200px) / 2 - 12px)!important}"),   # v235: PLAY BALL 버튼의 transform 으로 제자리 — 전역 규칙이 벗기면 12px 튄다
    "lowres": ("고화질 표의 경로를 전부 저화질 경로로 바꾼다(표 크기 14 는 그대로)", "F9 고화질", "js", "()=>{ for(const k of Object.keys(PORTRAITS_HQ)) PORTRAITS_HQ[k]='assets/portraits/'+k+'.webp'; }"),
    "hqtable": ("고화질 포트레이트 표를 비운다(표 크기 절)", "F9 고화질", "js", "()=>{ for(const k of Object.keys(PORTRAITS_HQ)) delete PORTRAITS_HQ[k]; }"),
    "thumb": ("구장 썸네일을 1픽셀 data: gif 로 바꿔치기한다", "F10 구장 썸네일", "js", "()=>{ const o = window.renderFaceoff; window.renderFaceoff = function(a){ o(a); const t = document.querySelector('#s-faceoff .fo3-thumb'); if(t) t.style.backgroundImage = 'url(\"data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw==\")'; }; }"),
    "noflip": ("거울을 끈다(레드가 오른쪽을 본다)", "F12 시선", "js", "()=>{ const o = window.renderFaceoff; window.renderFaceoff = function(a){ o(a); document.querySelectorAll('#s-faceoff .fo3-flip').forEach(e=>e.classList.remove('fo3-flip')); }; }"),
    "facingexc": ("왼쪽을 보는 홈 원화(p103 · p111 · p125)의 거울을 벗긴다 — 블루가 왼쪽을 본다(예외 덱 구성에서만 · 그린 뒤)", "F12 시선", "post", POST_FACINGEXC),
    "apart": ("원정 불펜2 를 틀 폭 하나만큼 오른쪽(틀 밖)으로 떼어 놓는다", "F13 한 무리", "css", "#s-faceoff #fo-c2 .fo3-p[data-role=\"불펜2\"]{left:calc((var(--X) + var(--BW)) / var(--BW) * 100%)!important}"),
    "cornertouch": ("원정 불펜2(없으면 가장 작은 원정 선수)를 다른 원정 선수와 상자만 겹치고 불투명은 안 닿는 자리로 옮긴다(그린 뒤 실측 탐색)", "F13 한 무리", "post", POST_CORNER),
    "seam": ("홈 선수 층을 틀 높이의 25% 아래로(사선 너머로)", "F14 사선", "css", "#s-faceoff #fo-c1{transform:translateY(25%)!important}"),
    "bandcross": ("홈 불펜2 만 틀 단위 18 아래로(사선 쪽으로)", "F14 사선", "css", "#s-faceoff #fo-c1 .fo3-p[data-role=\"불펜2\"]{top:calc((var(--Y) + 18) / var(--BH) * 100%)!important}"),
    "facecover": ("구장 정보 판을 홈 선발 얼굴 위로(그린 뒤 실측 자리)", "F6 얼굴", "post", POST_FACECOVER),
    "lineface": ("블루 대치선을 화면에서 옮겨 진한 획 픽셀이 홈 얼굴 점에 오게 한다(층 절 · 그린 뒤 실측)", "F6 얼굴", "post", POST_LINEFACE),
    "pbface": ("PLAY BALL 을 화면에서 옮겨 그 가운데가 홈 선발 얼굴 점 (.5, .44) 에 오게 한다(글자 판 절 · 그린 뒤 실측 — v235: 얼굴은 PLAY BALL 아래에 안 된다)", "F6 얼굴", "post", POST_PBFACE),
    "starcover": ("홈 팀원 하나를 맨 앞으로 올려 홈 별(선발 · 지명타자) 얼굴 상자의 볼 · 턱만 덮는다 — 다섯 점은 피한다(그린 뒤 실측 — 25차)", "F6 얼굴", "post", POST_STARCOVER),
    "center": ("두 팀 틀을 v232 처럼 가운데 상자로 되돌린다(left = 50cqw − bw/2 — 틀 ≠ 상자인 넓은 뷰에서만 다르다)", "F15 틀 닻 · 테두리", "css",
               "#s-faceoff .fo3-players.fo3-home, #s-faceoff .fo3-players.fo3-away{ left:calc(50cqw - var(--hb) * var(--A0) / 2) !important; }"),
    "awayleft": ("레드 틀만 왼끝 0 에 붙인다(블루 틀은 그대로 — 레드 닻 절만)", "F15 틀 닻 · 테두리", "css", "#s-faceoff .fo3-players.fo3-away{ left:0 !important; }"),
    "vislow": ("홈 포수를 내야수와 같은 자리 · 크기로 겹치고 앞(z 99)에 세운다", "F5 원화 전체", "js", VISLOW_JS),
    "bleedover": ("홈 선발의 얼굴 띠 가운데를 보이는 곳 왼끝에 걸친다(얼굴 띠 절 · 그린 뒤 실측 자리)", "F5 원화 전체", "post", POST_BLEEDOVER),
    "bleedtoo": ("홈 선수 하나를 칸 폭 40% 만큼 보이는 곳 밖으로 내되 얼굴 띠는 여백 ≥ 1.5u(번짐-아래 절 · 그린 뒤 실측 탐색)", "F5 원화 전체", "post", POST_BLEEDTOO),
    "bleedside": ("홈 선발(또는 여유가 가장 큰 홈 선수)을 가로로만 옮겨 보이는 곳 왼끝을 칸 폭 30%(≥ 27%) 넘게 · 얼굴 띠 여백 ≥ 1.5u(번짐-왼 절 · 그린 뒤 실측)", "F5 원화 전체", "post", POST_BLEEDSIDE),
    "bleedup": ("홈 선수 하나를 세로로만 옮겨 그린 위끝을 보이는 곳 위로 0.5u(≥ 2px) · 얼굴 띠 여백 ≥ 1.5u(번짐-위 절 · 그린 뒤 실측)", "F5 원화 전체", "post", POST_BLEEDUP),
    "venueoverflow": ("구장 정보 판 폭을 20q 로 묶고 overflow:visible — 판 안 칸 · 글자가 판 밖으로 넘친다(구장 판 넘침 절)", "F7 글자", "css",
                      "#s-faceoff .fo3-venue{ max-width:calc(var(--q) * 20) !important; overflow:visible !important }"),
    "nofont": ("CallupDisplay @font-face 규칙을 문서에서 지운다(글꼴이 안 실린다 — fonts.check 는 그래도 참)", "F7 글자", "js", NOFONT_JS),
    "nofamily": ("닉네임 · AI 상대(.fo3-tnm) 글꼴을 Noto Sans KR 로 덮는다", "F7 글자", "css", "#s-faceoff .fo3-tnm{ font-family:'Noto Sans KR', sans-serif !important }"),
    "pcmode": ("PC 화면에서 --fo-mode 를 phone 으로 적는다(기하 · 그림은 그대로 — 모드 절만)", "F16 화면 모드 · 테마", "css", "@container fo-screen (min-width: 600px){ #s-faceoff .fo3-stage{ --fo-mode:phone !important; } }"),
    "modethresh": ("pcp 문턱을 4/5 → 7/8 로 — 0.8 ≤ A ≤ 0.875 에서 상자 · 사선 · VS · 칸 변수 · 라벨을 phone 으로 되돌린다(기하가 실제로 바뀐다)", "F16 화면 모드 · 테마", "css", MODETHRESH_CSS),
    "lineoff": ("대치선 둘을 상자 높이 3% 아래로 옮긴다(대치선 절)", "F16 화면 모드 · 테마", "css",
                "#s-faceoff .fo4-line.fo4-blue{ top:calc(var(--ym) - var(--hb) * .004 + var(--hb) * .03) !important } #s-faceoff .fo4-line.fo4-red{ top:calc(var(--ym) + var(--hb) * .004 + var(--hb) * .03) !important }"),
    "noclip": ("블루 뒤 효과 층의 clip-path 를 없앤다(사선 자르기 절)", "F16 화면 모드 · 테마", "css", "#s-faceoff .fo4-behind.fo4-blue{ clip-path:none !important }"),
    "zswap": ("앞 효과 층(.fo4-front) z-index 를 15 로 — 선수 뒤로 간다(층 순서 절)", "F16 화면 모드 · 테마", "css", "#s-faceoff .fo4-front{ z-index:15 !important }"),
    "stadiumswap": ("가로 PC(pcw)에서 구장 그림을 세로 화면용(mobile)으로(구장 절)", "F16 화면 모드 · 테마", "css",
                    "@container fo-screen (min-width: 600px) and (min-aspect-ratio: 1/1){ #s-faceoff .fo4-stadium{ background-image:url(\"assets/faceoff3/fo4-stadium-mobile.webp\") !important } }"),
    "vsoff": ("VS 를 상자 높이 5% 아래로 옮긴다(VS 절)", "F16 화면 모드 · 테마", "css", "#s-faceoff .fo4-vs{ top:calc(var(--ym) + var(--hb) * .05) !important }"),
    "pboff": ("PLAY BALL 을 상자 높이 5% 아래로 옮긴다(VS 절 — v235)", "F16 화면 모드 · 테마", "css", "#s-faceoff .fo3-pbw{ top:calc(var(--ym) - var(--pbh, 60px) / 2 + var(--hb) * .05) !important }"),
    "f2ref": ("아무 요소에도 안 맞는 규칙으로 옛 그림 경로(assets/faceoff2)를 문서에 넣는다(그림 절 — 규칙 훑기)", "F16 화면 모드 · 테마", "css", '#s-faceoff .fo4-nope{ background:url("assets/faceoff2/x.webp") }'),
    "nickclip": ("닉네임 묶음을 화면 위로 q×6 올린다(글자 자리 절)", "F16 화면 모드 · 테마", "css", "#s-faceoff .fo3-tn.home{ top:calc(var(--q) * -6) !important }"),
    "fontrace": ("글꼴을 직접 부르는 맞춤(fonts.load)을 끊는다 — 늦게 온 글꼴로 다시 맞추지 않는다(맞춤 안정 절 · 탐침만)", "F7 글자", "js", "()=>{ if(document.fonts) document.fonts.load = ()=>new Promise(()=>{}); return true; }"),
    "small": ("선수 칸 폭을 80% 로 줄인다(.fo3-p width × 0.8)", "F17 크기", "css", "#s-faceoff .fo3-p{ width:calc(var(--W) / var(--BW) * 80%) !important }"),
    "squat": ("선수 칸을 정사각(aspect-ratio 1/1)으로 — 칸 폭은 그대로 · 그린 원화 높이가 준다(F17 그린 높이 절 · F3 칸 비율 절)", "F17 크기", "css", "#s-faceoff .fo3-p{ aspect-ratio:1/1 !important }"),
    "bigthree": ("홈 포수 칸 폭 변수를 홈 선발 것으로 — 대 칸이 셋(대 둘 절 · 표와 어긋나 칸 폭 절도 운다)", "F17 크기", "js", BIGTHREE_JS),
    "sizegap": (f"홈 불펜 칸 폭 변수를 홈 선발 × {SIZEGAP_K:g} 로(칸 폭 절 — 표 SIZES 와 어긋난다)", "F17 크기", "js", SIZEGAP_JS),
    "flatred": ("원정 7명을 한 가로줄로(가운데 y 같음 · 이웃 겹침 — 길쭉 절 · 그린 뒤)", "F18 무리 모양", "post", POST_FLATRED),
}
NEG = Control("V233", {k: f"{v[0]} — {v[1]} 이(가) 울어야 한다" for k, v in NEGM.items()})
# 노린 절 증인 — {모드: (울어야 할 절, 조용해야 할 절)}. post 대조는 옮긴 선수(who — role '*' 이면 그 팀)의 절, WIT_ALL 은 표본 전체의 절을 모은다
NEG_WITNESS = {"bleedover": ({"F5:얼굴 띠"}, set()), "bleedtoo": ({"F5:번짐-아래"}, {"F5:얼굴 띠"}),
               "bleedside": ({"F5:번짐-왼"}, {"F5:얼굴 띠"}), "bleedup": ({"F5:번짐-위"}, {"F5:얼굴 띠"}),
               "lineface": ({"F6:층"}, set()), "pbface": ({"F6:글자 판"}, set()), "starcover": ({"F6:별 얼굴"}, {"F6:앞 선수"}), "facecover": ({"F6:글자 판"}, set()), "facingexc": ({"F12:시선"}, set()),
               "flatred": ({"F18:길쭉"}, set()),
               "squat": ({"F17:그린 높이", "F3:칸 비율"}, {"F17:칸 폭"}), "venueoverflow": ({"F7:구장 판 넘침"}, set()),
               "bigthree": ({"F17:대 둘"}, set()), "sizegap": ({"F17:칸 폭"}, set()), "small": ({"F17:칸 폭"}, set()),
               "vislow": ({"F5:보이는 몫"}, set()),
               "center": ({"F15:블루 닻", "F15:레드 닻", "F1:틀"}, set()), "awayleft": ({"F15:레드 닻", "F1:틀"}, {"F15:블루 닻"}),
               "nofont": ({"F7:글꼴"}, set()), "nofamily": ({"F7:글꼴"}, set()),
               "pcmode": ({"F16:모드"}, {"F16:기하"}), "lineoff": ({"F16:대치선"}, set()), "noclip": ({"F16:사선 자르기"}, set()),
               "zswap": ({"F16:층 순서"}, set()), "stadiumswap": ({"F16:구장"}, set()), "vsoff": ({"F16:VS"}, set()), "pboff": ({"F16:VS"}, set()),
               "f2ref": ({"F16:그림"}, set()), "nickclip": ({"F16:글자 자리"}, set()), "fontrace": ({"F7:맞춤 안정"}, set())}
WIT_ALL = {"squat", "venueoverflow", "bigthree", "sizegap", "small", "vislow", "center", "awayleft", "nofont", "nofamily", "pcmode", "lineoff", "noclip", "zswap", "stadiumswap",
           "vsoff", "pboff", "f2ref", "nickclip"}
NEG_VIEWS_DEFAULT = [(390, 844, 3), (710, 800, 1), (1280, 800, 1)]
PC3 = [(710, 800, 1), (1280, 800, 1), (1280, 540, 1)]
# center · awayleft(v233) — 틀 ≠ 가운데 상자(bw < vw)인 뷰에서만 제품과 다르다: 768×1024(phone · bw 512) · 1366×660(pcw · bw 1056).
#   1280×800 은 가로세로비 = A0 1.6 이라 셋이 겹쳐(bw = vw) 두 대조가 아무것도 바꾸지 못한다 — 쓰지 않는다
NEG_VIEWS = {"center": [(768, 1024, 1), (1366, 660, 1)], "awayleft": [(1366, 660, 1)], "pcmode": PC3, "stadiumswap": [(1280, 800, 1), (1366, 660, 1)], "modethresh": [(800, 1000, 1), (710, 800, 1)], "rmshift": [(390, 844, 3)], "novh": [], "fontrace": []}
NEG_SCEN = {"facingexc": [SCEN_EXC]}

def inter(a, b):
    """두 사각형의 겹친 넓이(px²)"""
    if not a or not b: return 0.0
    iw = min(a["r"], b["r"]) - max(a["l"], b["l"]); ih = min(a["b"], b["b"]) - max(a["t"], b["t"])
    return iw * ih if iw > 0 and ih > 0 else 0.0

def rect_near(a, b, tol):
    """두 사각형의 l · t · w · h 가 ±tol px 안에서 같다"""
    return bool(a) and bool(b) and all(abs(a[k] - b[k]) <= tol for k in ("l", "t", "w", "h"))

def rr(r):
    return "없음" if not r else f"({r['l']:.1f},{r['t']:.1f} {r['w']:.1f}×{r['h']:.1f})"

def box_want(em, vw, vh):
    """기대 가운데 상자(뷰포트 좌표 — 사선 · VS · 대치선 · 효과 자르기) — 화면 안에 contain 한 가운데 상자: hb = min(vh, vw/A0) · bw = A0·hb"""
    A0 = MODES[em]["A0"]; hb = min(vh, vw / A0); bw = A0 * hb
    l, t = (vw - bw) / 2, (vh - hb) / 2
    return {"l": l, "t": t, "w": bw, "h": hb, "r": l + bw, "b": t + hb, "u": bw / MODES[em]["BW"]}

def frame_want(em, vw, vh, side):
    """v233 기대 팀 틀(뷰포트 좌표 — 선수 칸의 원점 · 담는 블록) — 크기 · 위끝은 가운데 상자 그대로 · 블루(home) 왼끝 0 · 레드(away) 오른끝 vw.
       페이지 쪽 frameWant 와 같은 공식"""
    B = box_want(em, vw, vh); l = 0.0 if side == "home" else vw - B["w"]
    return {"l": l, "t": B["t"], "w": B["w"], "h": B["h"], "r": l + B["w"], "b": B["b"], "u": B["u"]}

def seam_y(em, B):
    """사선 — 가운데 상자의 (왼, 위 + yl·hb) → (오른, 위 + yr·hb) 를 늘인 직선의 y(x)"""
    yl, yr = MODES[em]["yl"], MODES[em]["yr"]
    return lambda x: B["t"] + B["h"] * yl + (yr - yl) * B["h"] * (x - B["l"]) / B["w"]

def geom(em, m):
    """그 모드의 기하(v233) — #s-faceoff = 화면(±1) · 무대 = 화면(±1) · 보드 = 무대(±1) · 블루 틀 = (0, (vh − hb)/2, bw, hb) · 레드 틀 = (vw − bw, …)(팀마다 ±1.5)
       · 두 틀의 크기 · 위끝 같음(±1 — v232 '틀 둘 같음'(같은 사각형)을 바꿨다). → (ok, 상세, {'home': 기대 틀, 'away': 기대 틀}, 틀 절 ok — F1 '틀' 절)"""
    st, bd, box, fr, fr2, vw, vh = m.get("st"), m.get("bd"), m.get("box"), m.get("fr"), m.get("fr2"), m.get("vw"), m.get("vh")
    VPr = {"l": 0, "t": 0, "w": vw, "h": vh}
    scr_ok, st_ok, bd_ok = rect_near(box, VPr, 1), rect_near(st, VPr, 1), rect_near(bd, st, 1)
    wh, wa = frame_want(em, vw, vh, "home"), frame_want(em, vw, vh, "away")
    fr_ok, fr2_ok = rect_near(fr, wh, 1.5), rect_near(fr2, wa, 1.5)
    same = bool(fr) and bool(fr2) and abs(fr["w"] - fr2["w"]) <= 1 and abs(fr["h"] - fr2["h"]) <= 1 and abs(fr["t"] - fr2["t"]) <= 1
    frames_ok = fr_ok and fr2_ok and same
    ok = scr_ok and st_ok and bd_ok and frames_ok
    return ok, (f"{em} 기하 — 화면 {rr(box)}/{vw}×{vh} {scr_ok} · 무대 {rr(st)} {st_ok} · 보드 {rr(bd)} {bd_ok} · 블루 틀 {rr(fr)}/기대 {rr(wh)} {fr_ok}"
                f" · 레드 틀 {rr(fr2)}/기대 {rr(wa)} {fr2_ok} · 두 틀 크기 · 위끝 같음 {same}"), {"home": wh, "away": wa}, frames_ok

def static_vh(css_text):
    """F1 정적 — styles/44-v232.css 의 '#s-faceoff{' 규칙(주석 뺀 글)의 height 선언(min-/max- 아님)을 차례로 읽어 마지막이 100dvh 이고 그 앞에 100vh 가 있다"""
    css = re.sub(r"/\*.*?\*/", "", css_text, flags=re.S)
    bodies = [mm.group(1) for mm in re.finditer(r"(?<![\w.#:-])#s-faceoff\s*\{([^{}]*)\}", css)]
    if not bodies: return False, "styles/44-v232.css 에 '#s-faceoff{' 규칙이 없다"
    hs = [re.sub(r"\s+", "", v).lower() for v in re.findall(r"(?<![\w-])height\s*:\s*([^;}]+)", "\n".join(bodies))]
    last_dvh = bool(hs) and hs[-1].startswith("100dvh")
    vh_before = any(re.match(r"100vh(?![\w])", v) for v in hs[:-1])
    return last_dvh and vh_before, (f"'#s-faceoff{{' 규칙 {len(bodies)}개 · height 선언 차례 {hs} — 마지막이 100dvh {last_dvh} · 그 앞에 100vh {vh_before}")

def static_font():
    """F7 정적 — 글꼴 파일(TrueType 머리 · 50KB 이상) · OFL 사용 허락서(SIL OPEN FONT LICENSE · Black Han Sans) · 44-v232.css 의 @font-face(CallupDisplay → 그 파일)"""
    ttf, lic = ROOT / "assets" / "BlackHanSans-Regular.ttf", ROOT / "assets" / "BlackHanSans-OFL-License.txt"
    head = ttf.read_bytes()[:4] if ttf.is_file() else b""
    ttf_ok = head in (b"\x00\x01\x00\x00", b"true", b"OTTO") and ttf.stat().st_size > 50000
    lt = lic.read_text(encoding="utf-8", errors="replace") if lic.is_file() else ""
    lic_ok = "SIL OPEN FONT LICENSE" in lt.upper() and "Black Han Sans" in lt
    css = re.sub(r"/\*.*?\*/", "", (ROOT / "styles" / "44-v232.css").read_text(encoding="utf-8"), flags=re.S)
    ff = [b for b in re.findall(r"@font-face\s*\{([^{}]*)\}", css) if "CallupDisplay" in b]
    ff_ok = any("../assets/BlackHanSans-Regular.ttf" in b for b in ff)
    return ttf_ok and lic_ok and ff_ok, (f"글꼴 파일 {ttf.name} 머리 {head!r} {ttf.stat().st_size if ttf.is_file() else 0}B {ttf_ok} · 사용 허락서 {lic.name} OFL {lic_ok}"
                                         f" · @font-face CallupDisplay → ../assets/BlackHanSans-Regular.ttf {ff_ok}")

def same_rect(a, b, tol=.5):
    return bool(a) and bool(b) and all(abs(a[k] - b[k]) <= tol for k in ("l", "t", "r", "b"))

def vis_region(B, vw, vh):
    """v233 보이는 곳(F5 · F15) — B = 그 선수의 기대 팀 틀(frame_want) · 그 틀 ∩ 화면(팀마다 · 세 모드 모두 — v232 는 상자 ∩ 화면).
       페이지 쪽 visReg(side) 와 같은 정의(F5 가 팀마다 둘을 맞대 본다)"""
    l, t, r, bt = max(B["l"], 0), max(B["t"], 0), min(B["r"], vw), min(B["b"], vh)
    return {"l": l, "t": t, "r": r, "b": bt, "w": r - l, "h": bt - t} if r > l and bt > t else None

def face_band(d):
    x0, x1, y0, y1 = FACE_BAND
    return {"l": d["l"] + x0 * d["w"], "r": d["l"] + x1 * d["w"], "t": d["t"] + y0 * d["h"], "b": d["t"] + y1 * d["h"]}

def bleed_eval(p, V, u):
    """번짐 규칙(F5(a) · F15 — v231 그대로 · V = 그 선수 팀의 보이는 곳) → {face, bleed, ok, viol, margin(틀 단위), frac, fr, side, top}"""
    d, c = p.get("d"), p.get("cell")
    if not d or not c or not V or not (c["w"] > 0) or not (u > 0):
        return {"face": False, "bleed": False, "ok": False, "viol": {"판정 불가"}, "margin": None, "frac": None, "fr": {},
                "side": "그림 · 칸 · 보이는 곳 · 틀 단위 중 없는 것", "top": 0.0}
    fb = face_band(d)
    margin = min(fb["l"] - V["l"], V["r"] - fb["r"], fb["t"] - V["t"], V["b"] - fb["b"])
    face = margin >= u - 0.5
    over = {"왼": V["l"] - d["l"], "오른": d["r"] - V["r"], "아래": d["b"] - V["b"]}
    side, px = max(over.items(), key=lambda kv: kv[1])
    top = V["t"] - d["t"]
    viol = set() if face else {"얼굴 띠"}
    viol |= {"번짐-" + k for k, v in over.items() if v > BLEED_MAX * c["w"] + 1}
    if top > 1: viol.add("번짐-위")
    bleed = not any(x.startswith("번짐") for x in viol)
    return {"face": face, "bleed": bleed, "ok": face and bleed, "viol": viol, "margin": margin / u, "frac": max(px, 0.0) / c["w"],
            "fr": {k: v / c["w"] for k, v in over.items()}, "side": side, "top": top}

def be_txt(be):
    if not be or be.get("margin") is None: return f"번짐 규칙 판정 불가({be and be.get('side')})"
    dirs = " · ".join(f"{k} {max(be['fr'][k], 0.0) * 100:.0f}%" for k in ("왼", "오른", "아래") if k in be["fr"])
    return (f"얼굴 띠 여백 {be['margin']:.2f}u(≥ 1) · 번짐 {dirs}(칸 폭 대비 ≤ {BLEED_MAX * 100:.0f}%) · 위 {max(be['top'], 0.0):.1f}px(≤ 1)"
            + (f" · 어긋난 절 {sorted(be['viol'])}" if be["viol"] else " · 어긋난 절 없음"))

def grouped(team):
    """F13 — 불투명 접촉 그래프(v231 그대로) → (하나로 이어졌는가, 외톨이 index, 외톨이의 (최대 접촉, 문턱))"""
    opq, ov, area = team["opq"], team["ov"], team["area"]; n = len(opq)
    if n == 0: return False, [], []
    thr = lambda i, j: max(6, 0.01 * opq[i if area[i] <= area[j] else j])
    adj = [[i != j and ov[i][j] >= thr(i, j) for j in range(n)] for i in range(n)]
    lonely = [i for i in range(n) if n > 1 and not any(adj[i])]
    best = [max(((ov[i][j], thr(i, j)) for j in range(n) if j != i), default=(0, 6)) for i in lonely]
    seen, stack = {0}, [0]
    while stack:
        i = stack.pop()
        for j in range(n):
            if adj[i][j] and j not in seen: seen.add(j); stack.append(j)
    return (not lonely and len(seen) == n), lonely, best

def pts_match(got, want, tol):
    """다각형 꼭짓점 목록이 기대 꼭짓점 집합과 같다(개수 같음 · 기대 점마다 ±tol 안의 서로 다른 점)"""
    if not got or len(got) != len(want): return False
    left = list(got)
    for w in want:
        k = next((i for i, g in enumerate(left) if abs(g[0] - w[0]) <= tol and abs(g[1] - w[1]) <= tol), None)
        if k is None: return False
        left.pop(k)
    return True

def find_layer(theme, need):
    return next((L for L in theme if set(need) <= set(L["cls"].split())), None)

def theme_eval(em, m, mode_ok, geo_ok, geo_det):
    """F16 — 화면 모드 · 테마(모든 뷰). → (ok, 상세, 운 절 집합)"""
    vw, vh = m["vw"], m["vh"]; B = box_want(em, vw, vh); hb, bw = B["h"], B["w"]; M = MODES[em]; sy = seam_y(em, B)
    hits, det = set(), []
    if not mode_ok: hits.add("F16:모드")
    if not geo_ok: hits.add("F16:기하")
    det.append(f"모드 '{m['mode']}'/기대 {em} · --BW/--BH {m['BW']}/{m['BH']}(기대 {M['BW']}/{M['BH']}) · {geo_det}")
    stage = {"l": 0, "t": 0, "w": vw, "h": vh}
    # 층 순서 · z · 불투명도 · 글자 z
    kids, bad_k = m["kids"], []
    if len(kids) != len(EXP_KIDS): bad_k.append(f"보드 자식 {len(kids)}/{len(EXP_KIDS)} {['.'.join(k['cls']) for k in kids]}")
    for i, (need, idw, z, op) in enumerate(EXP_KIDS):
        k = kids[i] if i < len(kids) else None
        if not k: continue
        if not (set(need) <= set(k["cls"]) and (not idw or k["id"] == idw) and str(k["z"]) == str(z) and abs(k["op"] - op) <= .001):
            bad_k.append(f"{i + 1}번 {'.'.join(k['cls'])}{'#' + k['id'] if k['id'] else ''} z {k['z']} 불투명도 {k['op']:g}(기대 {'.'.join(need)}{'#' + idw if idw else ''} z {z} {op:g})")
    tz = dict((k, z) for k, z in m["textZ"])
    bad_k += [f"{k} z {tz.get(k)}(기대 {z})" for k, z in TEXT_Z.items() if str(tz.get(k)) != str(z)]
    if bad_k: hits.add("F16:층 순서")
    det.append(f"층 순서 어긋남 {bad_k[:3]}")
    theme = m["theme"]
    # 구장
    sL, s_name = find_layer(theme, ("fo4-stadium",)), STADIUM_IMG[em]
    s_src = (sL or {}).get("srcs") or []
    s_ok = (bool(sL) and len(s_src) == 1 and s_src[0]["url"].endswith(f"/assets/faceoff3/{s_name}.webp") and s_src[0]["ok"] and s_src[0]["size"] == "cover"
            and rect_near(sL["r"], stage, 1))
    if not s_ok: hits.add("F16:구장")
    det.append(f"구장 {s_ok} {[(s['url'][-34:], s['size'], s['ok']) for s in s_src]}(기대 {s_name} · cover)")
    # 그림 — 층마다 제 그림 하나 · 디코드 · 효과 넷은 무대 전체 100% 100% · 변환 없음 · faceoff2 없음
    bad_i = []
    for need, name in LAYER_IMG.items():
        L = find_layer(theme, need)
        if not L: bad_i.append(f"{'.'.join(need)} 없음"); continue
        ss = L["srcs"]
        if not (len(ss) == 1 and ss[0]["url"].endswith(f"/assets/faceoff3/{name}.webp") and ss[0]["ok"] and ss[0]["nw"] > 0):
            bad_i.append(f"{'.'.join(need)} 그림 {[(s['url'][-30:], s['ok'], s.get('err')) for s in ss]}(기대 {name})"); continue
        if "fo4-fx" in need:
            g, F = ss[0]["g"], L["F"]
            fx_ok = (ss[0]["size"] in ("100% 100%",) and bool(g) and F["A"] is None and rect_near(L["r"], stage, 1)
                     and abs(g["x0"]) <= 1 and abs(g["y0"]) <= 1 and abs(g["w"] - F["w"]) <= 1 and abs(g["h"] - F["h"]) <= 1)
            if not fx_ok: bad_i.append(f"{'.'.join(need)} 크기 {ss[0]['size']} · 그림 {g and {k: round(v, 1) for k, v in g.items()}} · 층 {rr(L['r'])} · 변환 {F['A']}")
    f2 = m.get("f2") or {}
    if f2.get("rules") or f2.get("els"): bad_i.append(f"faceoff2 참조 — 규칙 {f2.get('rules')} · 요소 {f2.get('els', [])[:3]}")
    if bad_i: hits.add("F16:그림")
    det.append(f"그림 어긋남 {bad_i[:3]}")
    # 사선 자르기 — 효과 넷의 clip 다각형
    y0, yW = sy(0), sy(vw)
    want_c = {"fo4-blue": [(0, 0), (vw, 0), (vw, yW), (0, y0)], "fo4-red": [(0, y0), (vw, yW), (vw, vh), (0, vh)]}
    bad_c = []
    for kind in ("fo4-behind", "fo4-front"):
        for side in ("fo4-blue", "fo4-red"):
            L = find_layer(theme, ("fo4-fx", kind, side)); cp = (L or {}).get("clip") or {}
            if not L or cp.get("err") or not pts_match(cp.get("poly"), want_c[side], 1.5):
                bad_c.append(f"{kind}.{side} {cp.get('err') or [[round(a, 1), round(b, 1)] for a, b in (cp.get('poly') or [])]}")
    if bad_c: hits.add("F16:사선 자르기")
    det.append(f"사선 y0 {y0:.1f} · yW {yW:.1f}(제품 --y0/--yW {m.get('vars')}) · 자르기 어긋남 {bad_c[:2]}")
    # 대치선
    ang = math.degrees(math.atan2((M["yr"] - M["yl"]) * hb, bw)); cx = B["l"] + bw / 2; mid = B["t"] + hb * (M["yl"] + M["yr"]) / 2
    h_w, w_w = LINE_H * hb, vw / math.cos(math.radians(ang)) * LINE_W
    bad_l = []
    for side, sgn in (("fo4-blue", -1), ("fo4-red", 1)):
        L = find_layer(theme, ("fo4-line", side))
        if not L or not L["F"]["ok"] or not L["F"]["A"] or not L["F"]["c"]:
            bad_l.append(f"{side} 없음/변환 해석 실패 {L and L['F'].get('err')}"); continue
        a, b = L["F"]["A"][0], L["F"]["A"][1]; ga = math.degrees(math.atan2(b, a)); sc = math.hypot(a, b); c = L["F"]["c"]; cy_w = mid + sgn * LINE_OFF * hb
        ss = L["srcs"]; img_ok = len(ss) == 1 and ss[0]["url"].endswith(f"/assets/faceoff3/{side}-line.webp") and ss[0]["size"] == "100% 100%"
        ok = (abs(ga - ang) <= .3 and abs(sc - 1) <= .01 and abs(c["x"] - cx) <= 1.5 and abs(c["y"] - cy_w) <= 1.5 and abs(L["F"]["h"] - h_w) <= 1
              and abs(L["F"]["w"] - w_w) <= 2 and img_ok)
        if not ok:
            bad_l.append(f"{side} 각 {ga:.2f}°/{ang:.2f} · 배율 {sc:.3f} · 가운데 ({c['x']:.1f},{c['y']:.1f})/({cx:.1f},{cy_w:.1f}) · 높이 {L['F']['h']:.1f}/{h_w:.1f}"
                         f" · 폭 {L['F']['w']:.1f}/{w_w:.1f} · 그림 {img_ok}")
    if bad_l: hits.add("F16:대치선")
    det.append(f"대치선 어긋남 {bad_l}")
    # VS
    vr, vsh = m.get("vsR"), M["vsh"] * hb; pb = m.get("pb") or {}
    vs_ok = (bool(vr) and abs((vr["l"] + vr["r"]) / 2 - cx) <= 1.5 and abs((vr["t"] + vr["b"]) / 2 - sy(cx)) <= 1.5 and abs(vr["h"] - vsh) <= 1
             and abs(vr["w"] - vsh * VS_ASPECT) <= 1 and str(pb.get("vsBg", "")).rstrip('")\'').endswith("assets/faceoff3/fo4-vs.webp") and pb.get("vsSize") == "contain"
             and pb.get("vsVis") == "hidden" and pb.get("vsOp") == 0)                       # v235: VS 는 숨김(PLAY BALL 로 바뀌었다) — 자리 · 크기 · 그림은 그대로
    pw_ = vsh * VS_ASPECT * PB_K; ph_ = pw_ / PB_AR; kk = min(1, vw * .94 / pw_, vh * .5 / ph_); pw_, ph_ = pw_ * kk, ph_ * kk
    br_ = m.get("btn")
    pb_ok = (bool(br_) and pb.get("on") and pb.get("vis") == "visible" and pb.get("op") == 1 and str(pb.get("src", "")).endswith(PB_SRC) and pb.get("nw", 0) > 0
             and abs((br_["l"] + br_["r"]) / 2 - cx) <= 1.5 and abs((br_["t"] + br_["b"]) / 2 - sy(cx)) <= 1.5 and abs(pb.get("lw", 0) - pw_) <= 1 and abs(pb.get("lh", 0) - ph_) <= 1)
    if not (vs_ok and pb_ok): hits.add("F16:VS")
    det.append(f"VS(숨김) {vs_ok} {rr(vr)}(가운데 기대 ({cx:.1f},{sy(cx):.1f}) · 높이 {vsh:.1f} · 폭 {vsh * VS_ASPECT:.1f} · 보임 {pb.get('vsVis')} · 불투명도 {pb.get('vsOp')} · 그림 …{str(pb.get('vsBg'))[-28:]})"
               f" · PLAY BALL {pb_ok} {rr(br_)} 레이아웃 {pb.get('lw')}×{pb.get('lh')}(기대 {pw_:.1f}×{ph_:.1f}) · {pb.get('vis')} {pb.get('op')} · 그림 {str(pb.get('src'))[-20:]} nw {pb.get('nw')}")
    # 글자 자리
    ui, btn = m["ui"], m["btn"]; nku, aiu = ui.get("nick"), ui.get("ai")
    nick_q = bool(nku) and nku["l"] >= -.5 and nku["t"] >= -.5 and nku["r"] <= vw / 2 and nku["b"] <= vh / 2
    ai_q = bool(aiu) and aiu["l"] >= vw / 2 and aiu["t"] >= vh / 2 and aiu["r"] <= vw + .5 and aiu["b"] <= vh + .5
    btn_q = bool(btn) and abs((btn["l"] + btn["r"]) / 2 - vw / 2) <= 2 and abs((btn["t"] + btn["b"]) / 2 - sy(cx)) <= 2   # v235: PLAY BALL — 가로 가운데 · 세로 = 사선 가운데
    if not (nick_q and ai_q and btn_q): hits.add("F16:글자 자리")
    det.append(f"닉네임 좌상 {nick_q} {rr(nku)} · AI 우하 {ai_q} {rr(aiu)} · PLAY BALL 가운데 · 사선 가운데 {btn_q} {rr(btn)}")
    return not hits, " · ".join(det), hits

def by_role(plist, role):
    return next((p for p in plist if p["role"] == role and p.get("cell")), None)

def scen_args(sc):
    return {"home": sc[1], "away": sc[2], "nick": sc[3], "title": sc[4], "park": sc[5]}

def _g(v):
    """자리표 값 → 글(None 은 '미설정')"""
    return "미설정" if v is None else f"{v:g}"

# 검사 이름표(끝의 대조표 · 음성 대조 판정이 이 이름의 ' — ' 앞을 쓴다 — 표 일관성이 NEGM 의 노린 검사와 맞대 본다)
NAMES = {"F1": "F1 한 화면 — 화면 = 무대 = 보드 · 블루 틀 왼끝 0 · 레드 틀 오른끝 vw(contain · 두 틀 크기 · 위끝 같음) · 스크롤 · 가로 넘침 없음 · 게임 시작이 화면 안에서 눌린다 · height:100vh 대체값",
         "F2": "F2 선수 — 그림 수 = 덱의 선수 수 · 전부 디코드",
         "F3": "F3 그림 비율 — contain · 아래 가운데 · img 상자 = 칸 상자 · image-rendering auto · 칸 높이 = 1.25 × 폭",
         "F4": "F4 네임택 없음 — 이름표 요소 0 · 허용된 글자 판 밖 글자(글자 노드 · 의사 요소)가 원화와 겹치지 않는다",
         "F5": f"F5 원화 전체 — 얼굴 띠가 보이는 곳(제 팀 틀 ∩ 화면) 안 · 번짐 ≤ 칸 폭 25%(위 1px) · 보이는 몫 ≥ VIS_MIN(모드마다 {' · '.join(f'{k} {_g(v)}' for k, v in VIS_MIN.items())})(앞 효과 층 · 글자 판은 가림 아님)",
         "F6": "F6 얼굴 — 별(선발 · 지명타자)은 얼굴 전체 상자 · 모든 선수는 얼굴 다섯 점이 선수 위 층(대치선 · VS 등 — 실효 알파 > .5 · 자르기 안 · 반투명 앞 효과는 제외) · 글자 판 · 앞 선수에 가리지 않는다",
         "F7": "F7 글자 — 닉네임 좌상단 · 칭호 · AI 상대 우하단 · 구장 판(표 · 넘침 없음) · 금지 문구 없음 · 글꼴 CallupDisplay(실제로 실림 · OFL 파일) · 맞춤 안정(글꼴이 늦게 와도)",
         "F9": "F9 고화질 — 에셋팩 14명은 고화질본 · 나머지는 게임 포트레이트 · 유저캐는 userchar",
         "F10": "F10 구장 썸네일 — 고른 구장의 그림(파일 이름 줄기 — data: 불가)",
         "F12": "F12 시선 — 이 검증기의 표로 블루는 오른쪽 · 레드는 왼쪽(왼쪽을 보는 p103 · p111 · p125 예외 포함 · 거울은 matrix(-1,…)) · 제품 data-face = 표",
         "F13": "F13 한 무리 — 팀마다 불투명 접촉 그래프(제 팀 틀 원점 격자)가 하나로 이어지고 외톨이가 없다",
         "F14": "F14 사선 — 블루는 사선 위 · 레드는 아래 0.0125·hb − 0.5px 이상(1u + 정밀 · 제 팀 틀 원점 격자 · VS 절은 v233 에서 뺐다)",
         "F15": "F15 틀 닻 · 테두리 — 블루 틀 왼끝 0 · 레드 틀 오른끝 vw · 둘 다 세로 가운데 · 원화마다 번짐 규칙(제 팀 틀 ∩ 화면)",
         "F16": "F16 화면 모드 · 테마 — 모드 · 기하 · 층 순서 · 구장 · 그림 · 사선 자르기 · 대치선 · VS · 글자 자리 · 모드 경계 탐침",
         "F17": "F17 크기 — 칸 폭 = 표 SIZES(모드 · 팀 · 역할 ±0.3u) · 그린 높이 하한 · 대 둘(선발 · 지명타자 밖 칸 ≤ 둘 중 작은 쪽 − 0.25u)",
         "F18": "F18 무리 모양 — 7명 팀의 퍼짐 · 길쭉함(주축 — 한 줄 금지 · 모드마다 상한 SPREAD_MAX · ELONG_MAX)"}
EXTRA_LABELS = ("F8 게임 시작", "F11 자바스크립트 오류 0")          # 뷰마다 ck 로 바로 찍는 검사
RETIRED = {"uicover": "F5 '글자 판' 절이 없어졌다", "vsbox": "F14 'VS' 절이 없어졌다"}   # v233 에서 뺀 대조(24차 몸통 가림 허용)
# 자리표(@@FILL v233)에 기대는 대조 — 그 자리표가 None 이면 검사가 늘 울어 대조가 아무것도 증명하지 못한다(낡음 43)
NEEDS = {"small": "SIZES", "squat": "SIZES", "bigthree": "SIZES", "sizegap": "SIZES", "vislow": "VIS_MIN", "flatred": "ELONG_MAX"}

def unset_fills():
    """@@FILL v233 자리표 중 None 인 것 → {이름: [자리]}(SIZES 는 '모드/팀/역할' · SPREAD_MAX · ELONG_MAX 는 모드)"""
    out = {}
    miss = [f"{md}/{sd}/{r}" for md in MODES for sd in ("home", "away") for r in ROLES if ((SIZES.get(md) or {}).get(sd) or {}).get(r) is None]
    if miss: out["SIZES"] = miss
    vm_miss = [md for md in MODES if VIS_MIN.get(md) is None]
    if vm_miss: out["VIS_MIN"] = vm_miss
    for nm, tb in (("SPREAD_MAX", SPREAD_MAX), ("ELONG_MAX", ELONG_MAX)):
        mm = [md for md in MODES if tb.get(md) is None]
        if mm: out[nm] = mm
    return out

def table_problems():
    """표 일관성(v233 — 브라우저 없이) → 어긋남 글 목록: 머리의 대조 목록(괄호 밖 소문자 이름) = NEGM 열쇠 · 뺀 대조는 NEGM 에 없고 '뺀 대조' 줄에 있다 ·
       증인 · 뷰 · 덱 구성 · 자리표 의존 표의 열쇠 ⊂ NEGM · WIT_ALL ⊂ NEG_WITNESS · 노린 검사 이름이 검사 이름표에 있다 · 다 채워진 SIZES 팀의 '대 둘'"""
    probs, doc = [], __doc__ or ""
    try:
        a = doc.index("\n", doc.index("음성 대조 V233_NEGCTRL")); b = doc.index("그린 뒤 거는 대조(post)", a); sec = doc[a:b]
        while True:                                   # 괄호(겹친 것까지) 안의 설명을 걷어 낸다
            s2 = re.sub(r"\([^()]*\)", "", sec)
            if s2 == sec: break
            sec = s2
        listed = re.findall(r"(?<![A-Za-z0-9_])[a-z][a-z0-9]*(?![A-Za-z0-9_])", sec)
        dup = sorted({x for x in listed if listed.count(x) > 1})
        if dup: probs.append(f"머리의 대조 목록에 두 번 나온 이름 {dup}")
        if set(listed) != set(NEGM):
            probs.append(f"머리의 대조 목록 ≠ NEGM — 머리에만 {sorted(set(listed) - set(NEGM))} · NEGM 에만 {sorted(set(NEGM) - set(listed))}")
        ret_line = next((ln for ln in doc.splitlines() if ln.strip().startswith("v233 에서 뺀 대조")), "")
        miss_ret = [k for k in RETIRED if not re.search(r"(?<![a-z])" + k + r"(?![a-z])", ret_line)]
        if miss_ret: probs.append(f"머리의 'v233 에서 뺀 대조' 줄에 없는 뺀 대조 {miss_ret}")
    except ValueError as e:
        probs.append(f"머리에서 대조 목록 구역을 못 찾았다({e})")
    back = sorted(k for k in RETIRED if k in NEGM)
    if back: probs.append(f"뺀 대조가 NEGM 에 남았다 {back}")
    for nm, keys in (("NEG_WITNESS", NEG_WITNESS), ("WIT_ALL", WIT_ALL), ("NEG_VIEWS", NEG_VIEWS), ("NEG_SCEN", NEG_SCEN), ("NEEDS", NEEDS)):
        bad = sorted(set(keys) - set(NEGM))
        if bad: probs.append(f"{nm} 의 열쇠가 NEGM 에 없다 {bad}")
    bad = sorted(set(WIT_ALL) - set(NEG_WITNESS))
    if bad: probs.append(f"WIT_ALL 인데 NEG_WITNESS 에 노린 절이 없다 {bad}")
    labels = [v.split(" — ")[0] for v in NAMES.values()] + list(EXTRA_LABELS)
    for k, v in NEGM.items():
        if not any(v[1] in lb for lb in labels): probs.append(f"{k}: 노린 검사 '{v[1]}' 가 검사 이름표에 없다")
        if v[2] not in ("css", "js", "post", "static"): probs.append(f"{k}: 모르는 주입 방식 '{v[2]}'")
    for k, (fire, quiet) in NEG_WITNESS.items():
        if fire & quiet: probs.append(f"{k}: 울어야 할 절과 조용해야 할 절이 겹친다 {sorted(fire & quiet)}")
    for md in MODES:
        for sd in ("home", "away"):
            t = (SIZES.get(md) or {}).get(sd) or {}
            if any(t.get(r) is None for r in ROLES): continue
            lmin = min(t[r] for r in BIG_ROLES)
            big = [(r, t[r]) for r in ROLES if r not in BIG_ROLES and t[r] > lmin - BIG_GAP + 1e-9]
            if big: probs.append(f"SIZES {md}/{sd}: 선발 · 지명타자 밖 칸이 min(선발, 지명타자) {lmin:g} − {BIG_GAP:g} 보다 크다 {big} — F17 '대 둘' 과 어긋난다")
    return probs

def main():
    global VIEWS, SCEN
    bviews, rm_views, fit_views = BVIEWS, RM_VIEWS, FIT_VIEWS
    partial = None
    if NEG.on:                                   # 대조는 '울리는가' 만 본다 — 모드별 뷰 × 시안 명단 · 긴 이름(facingexc 는 예외 덱 구성만)
        VIEWS = NEG_VIEWS.get(NEG.m, NEG_VIEWS_DEFAULT); SCEN = NEG_SCEN.get(NEG.m, [SCEN[0], SCEN[3]])
        bviews = BVIEWS if NEG.is_("modethresh") else []
        rm_views = RM_VIEWS if NEG.is_("rmshift") else []
        fit_views = FIT_VIEWS if NEG.is_("fontrace") else []
    elif os.environ.get("V233_VIEWS"):          # 개발용 뷰 거르기 — 부분 실행은 게이트가 아니다(끝에 FAIL 하나를 더한다)
        want = {tuple(int(x) for x in s.lower().split("x")) for s in os.environ["V233_VIEWS"].split(",") if s.strip()}
        VIEWS = [v for v in VIEWS if (v[0], v[1]) in want]; bviews = [b for b in BVIEWS if (b[0][0], b[0][1]) in want]; rm_views = [v for v in RM_VIEWS if (v[0], v[1]) in want]
        fit_views = [v for v in FIT_VIEWS if (v[0], v[1]) in want]
        partial = f"V233_VIEWS={os.environ['V233_VIEWS']} — 뷰 {len(VIEWS)}"
        print(f"[부분 실행] {partial}")
    fails, notes = [], []
    def ck(label, ok, detail=""):
        print(("  PASS " if ok else "  FAIL ") + label + ("" if ok else f" — {detail}"))
        (notes if ok else fails).append(label)
    neg = NEGM.get(NEG.m) if NEG.on else None
    if neg: NEG.expects(neg[1])
    # 표 일관성(v233 — 브라우저를 열기 전) · 자리표(@@FILL v233) 알림 · 자리표에 기대는 대조의 낡음
    tp = table_problems()
    ck("대조 표 일관성 — 머리의 대조 목록 = NEGM · 뺀 대조 · 증인/뷰/덱 구성 표 · 검사 이름표 · SIZES 대 둘", not tp, " | ".join(tp))
    if NEG.on: NEG.stale.extend("표 일관성: " + x for x in tp)
    unset = unset_fills()
    if unset: print("  [자리표 @@FILL v233 미설정 — 그 검사는 FAIL 한다] " + " · ".join(f"{k} {v[:4]}{' …' if len(v) > 4 else ''}({len(v)})" for k, v in unset.items()))
    if NEG.on and NEG.m in NEEDS and NEEDS[NEG.m] in unset:
        NEG.stale.append(f"{NEG.m}: 자리표 {NEEDS[NEG.m]} 미설정 {unset[NEEDS[NEG.m]][:4]} — 그 검사가 늘 울어 대조가 아무것도 증명하지 못한다")
    if NEG.is_("sizegap"):                      # 표 값이 선발 × SIZEGAP_K 와 가까우면 '칸 폭' 이 울지 않는다
        for md in MODES:
            t = (SIZES.get(md) or {}).get("home") or {}
            for r in ("불펜1", "불펜2"):
                if t.get("선발") is not None and t.get(r) is not None and abs(t["선발"] * SIZEGAP_K - t[r]) <= SIZE_TOL + 0.7:
                    NEG.stale.append(f"sizegap: {md} 홈 {r} 표 값 {t[r]:g} 가 선발 × {SIZEGAP_K:g} = {t['선발'] * SIZEGAP_K:.2f} 와 1u 안 — '칸 폭' 이 울지 않을 수 있다")
    post = (neg[1].split()[0], neg[3]) if neg and neg[2] == "post" else None
    def inject(pg):
        """대조 주입('css' · 'js') — 페이지를 열고 SETUP 한 직후 한 번(본 뷰 · 경계 탐침 · 동작 줄이기 같이)"""
        if neg and neg[2] == "css": pg.add_style_tag(content=neg[3])
        elif neg and neg[2] == "js":
            ret = pg.evaluate(neg[3])
            if NEG.is_("nofont") and not ret: NEG.stale.append("nofont: 지울 CallupDisplay @font-face 규칙이 문서에 없다")
    def open_page(br, vw, vh, dsf, **kw):
        ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf, **kw); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(2400)
        pg.evaluate("()=>{try{if(window.TapGate)TapGate.disable();}catch(e){} try{G._openingStarted=true;}catch(e){} }")
        pg.evaluate(SETUP)
        return ctx, pg, errs
    keys = ("F1", "F2", "F3", "F4", "F5", "F6", "F7", "F9", "F10", "F12", "F13", "F14", "F15", "F16", "F17", "F18")
    agg = {k: [] for k in keys}
    calib = {"vis": {}, "front": {}, "frontface": {}, "seam": {}, "bleed": {}, "size": {}, "wmin": {}, "hmar": {}, "shape": {}, "cells": [], "nick": []}   # 참고(배치표 보정용)
    wit = []                                        # 노린 절 증인 — (표본, 운 절 집합)
    geo_moved = []                                  # modethresh — 기하 절이 운 표본
    css_txt = (ROOT / "styles" / "44-v232.css").read_text(encoding="utf-8")
    if NEG.is_("novh"):
        css_txt, k_vh = re.subn(r"(?<![\w-])height\s*:\s*100vh\s*(?:!important\s*)?;?", "", css_txt)
        if not k_vh: NEG.stale.append("novh: 지울 height:100vh 가 styles/44-v232.css 에 없다")
    ok_vh, det_vh = static_vh(css_txt)
    agg["F1"].append(("[정적 styles/44-v232.css]", ok_vh, det_vh))
    ok_ft, det_ft = static_font()
    agg["F7"].append(("[정적 글꼴 파일 · 사용 허락서]", ok_ft, det_ft))
    n7 = sum(1 for sc in SCEN if deck_n(sc[1]) == 7 or deck_n(sc[2]) == 7)
    srv = serve(str(ROOT), PORT)
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=find_chrome(), args=["--no-sandbox", "--disable-gpu"])
            for (vw, vh, dsf) in VIEWS:
                ctx, pg, errs = open_page(br, vw, vh, dsf)
                T = f"[{vw}×{vh}]"
                inject(pg)
                for sc in SCEN:
                    (sname, home, away, nick, title, park) = sc
                    info = pg.evaluate(SETUP_SCEN, scen_args(sc))
                    pg.wait_for_timeout(1300)                         # 등장 연출(≤ 0.93초)이 끝난 뒤
                    S = f"{T} {sname}"; skip = None; who = None; who_hit = set(); smp_hit = set()
                    if post:
                        pr = pg.evaluate(post[1]) or {}; pg.wait_for_timeout(150)
                        if pr.get("ok"):
                            NEG.note(f"{S}: {pr.get('detail')}"); w_ = pr.get("who") or {}
                            who = (w_.get("side"), w_.get("role")) if w_ else None
                        else:
                            skip = f"대조 SKIP — {pr.get('detail')}"
                            NEG.stale.append(f"{S}: {NEG.m} 대조를 걸 자리가 없다 — {pr.get('detail')}")
                            print(f"  [{NEG.env}={NEG.m}] {S}: {skip}")
                    def hit_p(side, role, hs):
                        """선수 하나의 운 절 — 표본 전체에 모으고 옮긴 선수(또는 그 팀)면 증인에도"""
                        smp_hit.update(hs)
                        if who and who[0] == side and (who[1] == role or who[1] == "*"): who_hit.update(hs)
                    m = pg.evaluate(MEASURE)
                    st, bd, btn, fr, fr2 = m["st"], m["bd"], m["btn"], m["fr"], m["fr2"]
                    vwm, vhm = m["vw"], m["vh"]
                    em = expected_mode(vwm, vhm)
                    B = box_want(em, vwm, vhm); hb = B["h"]; ue = B["u"]          # B = 가운데 상자(사선 · VS · 대치선) · 틀 단위 u 는 두 팀 같음
                    BW, BH = m["BW"] or 0, m["BH"] or 0
                    PL = m["players"]; hp = [p for p in PL if p["side"] == "home"]; ap = [p for p in PL if p["side"] == "away"]
                    geo_ok, geo_det, FW, frames_ok = geom(em, m)                   # FW = 기대 팀 틀(v233 — 선수의 원점)
                    # F1 — 한 화면
                    scroll_ok = m["scrSH"] <= m["scrCH"] + 1 and m["docSW"] <= vwm + 1
                    btn_in = bool(btn) and btn["t"] >= 0 and btn["b"] <= vhm + 0.5 and btn["l"] >= 0 and btn["r"] <= vwm + 0.5 and m["btnHit"]
                    if not frames_ok: smp_hit.add("F1:틀")
                    agg["F1"].append((S, scroll_ok and geo_ok and btn_in,
                                      f"{em} · scroll {m['scrSH']}/{m['scrCH']} · docW {m['docSW']}/{vwm} · {geo_det} · btn {rr(btn)} hit {m['btnHit']}"))
                    agg["F2"].append((S, len(hp) == info["home"] and len(ap) == info["away"] and all(p["nw"] > 0 for p in PL),
                                      f"home {len(hp)}/{info['home']} away {len(ap)}/{info['away']} · 디코드 안 됨 {[p['role'] for p in PL if not p['nw']]}"))
                    # F3 — 그림 비율 · 칸 비율
                    cell_ok = lambda c: bool(c) and c["w"] > 0 and abs(c["h"] - 1.25 * c["w"]) <= 1
                    if any(not cell_ok(p.get("cell")) for p in PL): smp_hit.add("F3:칸 비율")
                    bad3 = [(p["side"], p["role"], p["fit"], p["pos"], f"image-rendering {p['ir']}",
                             f"칸 {p['cell']['w']:.1f}×{p['cell']['h']:.1f}(높이 = 1.25×폭 ±1px {cell_ok(p['cell'])})" if p.get("cell") else "칸 없음") for p in PL
                            if not (p["fit"] == "contain" and p["pos"] in ("50% 100%", "center bottom") and p["d"] and p["nh"] and p["imgBox"] and p["ir"] == "auto"
                                    and cell_ok(p.get("cell")))]
                    agg["F3"].append((S, not bad3 and bool(PL), str(bad3[:3])))
                    # F4 — 네임택 없음
                    drs = [p["d"] for p in PL if p["d"]]
                    txt_hit = [(t["text"], t["cls"] or t["tag"]) for t in m["txtEls"] if any(inter(t, d) > 0 for d in drs)]
                    ps_hit = [(q["pe"], ("#" + q["id"] if q["id"] else "") + ("." + q["cls"].replace(" ", ".") if q["cls"] else q["tag"]), q["content"], q["how"]) for q in m["pseudo"] if any(inter(q, d) > 0 for d in drs)]
                    f4 = bool(PL) and len(drs) == len(PL) and not m["plateEls"] and not txt_hit and not ps_hit
                    agg["F4"].append((S, f4, f"이름표 요소 {m['plateEls'][:3]} · 원화와 겹친 글자 {txt_hit[:3]} · 원화와 겹친 의사 요소 글자 {ps_hit[:3]} · 그려진 원화 {len(drs)}/{len(PL)}"))
                    # F5 — 원화 전체(v233: 보이는 곳 = 제 팀 틀 ∩ 화면 · (b) 글자 판 절 없음 · 보이는 몫의 가림에 글자 판 없음)
                    V = {sd: vis_region(FW[sd], vwm, vhm) for sd in ("home", "away")}
                    mV = m.get("V") or {}
                    v_ok = all(same_rect(mV.get(sd), V[sd], .5) for sd in V)
                    vmn = VIS_MIN.get(em)                                         # 이 모드의 보이는 몫 하한
                    if vmn is None: smp_hit.add("F5:VIS_MIN 미설정")
                    vis_of = {(v["side"], v["role"]): v for v in m["vis"]}; bad5 = []; be_of = {}
                    for p in PL:
                        d, v = p["d"], vis_of.get((p["side"], p["role"]))
                        if not d or not v: bad5.append((p["side"], p["role"], "그림 · 표본 없음")); continue
                        be = be_of[(p["side"], p["role"])] = bleed_eval(p, V[p["side"]], ue)
                        hs = {"F5:" + x for x in be["viol"]}
                        if v["opq"] <= 0 or (vmn is not None and v["vis"] < vmn): hs.add("F5:보이는 몫")
                        hit_p(p["side"], p["role"], hs)
                        if hs:
                            top = sorted(v["by"].items(), key=lambda kv: -kv[1])[:3]
                            bad5.append((p["side"], p["role"], f"{be_txt(be)} · 불투명 {v['opq']} · 보이는 몫 {v['vis']:.3f}(보이는 곳 밖 {v.get('off', 0)}) · 가림 {top}"))
                    vmin = min(m["vis"], key=lambda v: v["vis"]) if m["vis"] else None
                    fmax = max(m["vis"], key=lambda v: v["front"]) if m["vis"] else None
                    umax = max(m["vis"], key=lambda v: v["ui"] / max(1, v["opq"])) if m["vis"] else None      # 참고 — 글자 판 아래 불투명 표본(24차에 허용 · 절 아님)
                    bl = [(be["frac"], k) for k, be in be_of.items() if be["frac"] is not None]; bmx = max(bl) if bl else None
                    fm = [(be["margin"], k) for k, be in be_of.items() if be["margin"] is not None]; fmn = min(fm) if fm else None
                    agg["F5"].append((S, vmn is not None and bool(PL) and len(m["vis"]) == len(PL) and v_ok and not bad5,
                                      (f"VIS_MIN 미설정({em} — 보이는 몫 절을 판정할 수 없다) · " if vmn is None else "")
                                      + (f"보이는 몫 최소 {vmin['vis']:.3f}({vmin['side']}/{vmin['role']} · 기준 ≥ {_g(vmn)}) · " if vmin else "표본 0 · ")
                                      + (f"번짐 최대 {bmx[0] * 100:.0f}%({bmx[1][0]}/{bmx[1][1]}) · " if bmx else "번짐 — · ")
                                      + (f"얼굴 띠 여백 최소 {fmn[0]:.2f}u({fmn[1][0]}/{fmn[1][1]}) · " if fmn else "")
                                      + (f"(참고) 글자 판 아래 불투명 몫 최대 {umax['ui'] / max(1, umax['opq']):.3f}({umax['side']}/{umax['role']} · {umax['ui']}표본) · " if umax else "")
                                      + ("" if v_ok else f"보이는 곳 어긋남 — 페이지 블루 {rr(mV.get('home'))} · 레드 {rr(mV.get('away'))} / 기대({em}) 블루 {rr(V['home'])} · 레드 {rr(V['away'])} · ")
                                      + str(bad5[:4])))
                    if vmin: calib["vis"].setdefault(em, []).append((vmin["vis"], f"{S} {vmin['side']}/{vmin['role']}"))
                    if fmax: calib["front"].setdefault(em, []).append((fmax["front"], f"{S} {fmax['side']}/{fmax['role']}"))
                    if bmx: calib["bleed"].setdefault(em, []).append((bmx[0], f"{S} {bmx[1][0]}/{bmx[1][1]}"))
                    # F6 — 얼굴(층 · 글자 판 · 앞 선수)
                    bad6 = []
                    for f in m["faces"]:
                        hs = {"F6:" + ("글자 판" if c.startswith("ui:") else "층" if c.startswith("layer:") else "앞 선수") for c in f["cover"]}
                        if f.get("star"): hs.add("F6:별 얼굴")
                        if f["role"] in STAR_ROLES and not f.get("nstar"): hs.add("F6:별 얼굴 표본 0")     # 별 얼굴 격자가 사라지면 조용히 통과하지 않는다
                        hit_p(f["side"], f["role"], hs)
                        if f["cover"] or f.get("star") or (f["role"] in STAR_ROLES and not f.get("nstar")): bad6.append({k: f.get(k) for k in ("side", "role", "cover", "star")})
                    fhit = [(f["side"], f["role"], f["front"]) for f in m["faces"] if f.get("front")]      # 참고 — 앞 효과가 얼굴 점에 걸린 수(F6 에서 뺀 것)
                    calib["frontface"].setdefault(em, []).append((sum(n for _a, _b, n in fhit), S, fhit))
                    agg["F6"].append((S, not bad6 and not m["lyBad"] and m["alphaNeg"] == 0 and bool(PL) and len(m["faces"]) == len(PL),
                                      f"선수 위 층 {m['above'].get('home')} · 층 해석 실패 {m['lyBad'][:3]} · 샘플러 오류 {m['alphaNeg']} · {str(bad6[:4])}"
                                      f" · (참고) 앞 효과가 얼굴 점에 걸린 수 {sum(n for _a, _b, n in fhit)} {fhit[:4]}"))
                    # F7 — 글자 · 구장 판 · 글꼴
                    txt = m["text"]; banned = [b for b in BANNED if b in txt]; pn, pt, vals, _ = PARKS[park]; occ = {o["k"]: o for o in m["occ"]}
                    nk = occ.get("nick"); ai = occ.get("ai"); tt = occ.get("ttl")
                    nick_ok = bool(nk) and nk["text"] == nick and nk["r"] <= st["l"] + st["w"] * .55 + 1 and nk["b"] <= st["t"] + st["h"] * .20 + 1
                    ttl_ok = (bool(tt) == (title != "none")) and (not tt or tt["text"] == TITLE_NAMES.get(title))
                    ai_ok = bool(ai) and bool(btn) and ai["text"] == "AI 상대" and ai["l"] >= st["l"] + st["w"] * .45 - 1 and ai["t"] >= st["t"] + st["h"] * .70 - 1 and not (ai["l"] < btn["r"] and ai["r"] > btn["l"] and ai["t"] < btn["b"] and ai["b"] > btn["t"])
                    rows_ok = ([r["label"] for r in m["rows"]] == ["출루", "장타", "홈런"] and tuple(r["val"] for r in m["rows"]) == vals
                               and all(r["cls"] == ("up" if r["val"].startswith("+") else "dn" if r["val"].startswith("-") else "") for r in m["rows"]))
                    vb = m.get("venueBox") or {}
                    venue_ok = (bool(vb) and vb.get("n", 0) > 0 and vb.get("vt", 0) >= 1 and vb.get("vr", 0) >= 3
                                and not vb.get("outPark") and not vb.get("outStage") and not vb.get("scroll"))
                    if not venue_ok: smp_hit.add("F7:구장 판 넘침")
                    vtxt = (f"구장 판 넘침 없음 {venue_ok}(자손 {vb.get('n', 0)} · .fo3-vt {vb.get('vt', 0)} · .fo3-vr {vb.get('vr', 0)}/3"
                            f" · 판 밖 {(vb.get('outPark') or [])[:3]} · 무대 밖 {(vb.get('outStage') or [])[:3]} · 가로 넘침 {(vb.get('scroll') or [])[:3]})")
                    fo = m.get("font") or {}
                    fam_ok = len(fo.get("fam") or []) >= 2 and all(f.split(",")[0].strip().strip("\"'") == "CallupDisplay" for f in fo["fam"])
                    font_ok = (fam_ok and fo.get("ready") and fo.get("check") and "loaded" in (fo.get("faces") or [])
                               and any("assets/BlackHanSans-Regular.ttf" in s for s in (fo.get("srcs") or [])) and abs((fo.get("w1") or 0) - (fo.get("w2") or 0)) > .5)
                    if not font_ok: smp_hit.add("F7:글꼴")
                    ftxt = (f"글꼴 {font_ok}(.fo3-tnm {[f.split(',')[0] for f in fo.get('fam') or []]} · ready {fo.get('ready')} · check {fo.get('check')} · 글꼴 상태 {fo.get('faces')}"
                            f" · src {[s[-48:] for s in fo.get('srcs') or []]} · 캔버스 폭 {fo.get('w1', 0):.1f}/{fo.get('w2', 0):.1f})")
                    f7 = not banned and nick_ok and ttl_ok and ai_ok and m["vn"] == pn and m["vt"] == pt and rows_ok and venue_ok and font_ok
                    agg["F7"].append((S, f7, f"금지 {banned} · 닉네임 {nick_ok} {nk and (nk['text'], round(nk['r'] - st['l']), round(nk['b'] - st['t']))} · 칭호 {ttl_ok} '{tt and tt['text']}' · AI {ai_ok} {rr(ai)} 버튼 {rr(btn)} · 구장 {m['vn']}/{m['vt']}/{[(r['label'], r['val'], r['cls']) for r in m['rows']]} (기대 {pn}/{pt}/{vals}) · {vtxt} · {ftxt}"))
                    if nick == LONG_NICK:
                        qpx = (B["w"] / 100) if em == "phone" else hb * 0.007
                        calib["nick"].append((T, em, m.get("nickFit"), qpx))
                    # F9 — 고화질
                    bad9 = []
                    for p in PL:
                        pid, src = info["ids"][p["side"]].get(p["role"]), p["src"] or ""
                        ok9 = ("assets/userchar/" in src and p["nw"] > 0) if pid == "uc" else (f"portraits-hq/{pid}" in src and p["nw"] >= 1000) if pid in HQ_IDS else (f"portraits/{pid}" in src and "portraits-hq" not in src and p["nw"] > 0)
                        if not ok9: bad9.append((p["side"], p["role"], pid, src[-30:], p["nw"]))
                    agg["F9"].append((S, not bad9 and bool(PL) and m["hqN"] == 14 and "assets/userchar/" in m["uc"], f"표 {m['hqN']}/14 · 유저캐 '{m['uc'][-30:]}' · {bad9[:3]}"))
                    stem = PARKS[park][3]
                    agg["F10"].append((S, bool(m["thumbBg"]) and m["thumbBg"] != "none" and stem in m["thumbBg"], f"{m['thumbBg'][:80]} · 기대 {stem}"))
                    # F12 — 시선(v232 표): 블루 → 오른쪽(왼쪽을 보는 원화만 거울) · 레드 → 왼쪽(오른쪽을 보는 원화만 거울)
                    bad12 = []
                    for p in PL:
                        pid = info["ids"][p["side"]].get(p["role"]); exp = FACING(pid); want = "R" if p["side"] == "home" else "L"; want_flip = exp != want
                        tf = str(p["tf"]); tf_ok = (tf.startswith("matrix(") and float(tf[7:].split(",")[0]) < 0) if want_flip else tf in ("none", "matrix(1, 0, 0, 1, 0, 0)")
                        if not (p["flip"] == want_flip and tf_ok and p["face"] == exp):
                            bad12.append((p["side"], p["role"], pid, f"face {p['face']}/기대 {exp}", f"flip {p['flip']}/기대 {want_flip}", p["tf"]))
                            hit_p(p["side"], p["role"], {"F12:시선"})
                    n_exc = sum(1 for p in PL if FACING(info["ids"][p["side"]].get(p["role"])) == "L")
                    agg["F12"].append((S, not bad12 and len(PL) > 0, f"왼쪽을 보는 원화 {n_exc}명 · {bad12[:4]}"))
                    # F13 — 한 무리
                    det13 = []
                    for side, plist in (("home", hp), ("away", ap)):
                        tm = m["teams"].get(side) or {}
                        okg, lonely, best = grouped(tm) if tm and all(p["d"] for p in plist) and len(tm["opq"]) == len(plist) else (False, [], [])
                        if not okg: det13.append((side, ("외톨이 " + str([f"{plist[i]['role']}(최대 접촉 {b[0]} < 문턱 {b[1]:.0f})" for i, b in zip(lonely, best)])) if lonely else "끊김/그림 없음"))
                    agg["F13"].append((S, not det13 and bool(hp and ap) and m["u"] > 0, f"u {m['u']:.2f}px · {det13}"))
                    # F14 — 사선(px · 상자 높이 비 — 사선은 가운데 상자 · 표본 격자는 제 팀 틀 원점). v233: 'VS' 절을 뺐다(VS 안 불투명 표본 수는 참고만)
                    lim = SEAM_CLEAR * hb - 0.5
                    seam_of = {(s["side"], s["role"]): s for s in m["seam"]}; bad14 = []; worst14 = {"home": None, "away": None}
                    for p in PL:
                        s = seam_of.get((p["side"], p["role"]))
                        if not s or not s["n"] or s["worstR"] is None:
                            bad14.append((p["side"], p["role"], "불투명 표본 0")); hit_p(p["side"], p["role"], {"F14:띠"}); continue
                        w = s["worstR"]; home_side = p["side"] == "home"
                        cur = worst14[p["side"]]
                        if cur is None or (w > cur[0] if home_side else w < cur[0]): worst14[p["side"]] = (w, p["role"], s["worst"], s["nR"])
                        if not (w <= -lim if home_side else w >= lim):
                            bad14.append((p["side"], p["role"], f"정밀 {w:+.1f}px({w / hb * 100:+.2f}%hb) · 1u {s['worst']:+.1f}px")); hit_p(p["side"], p["role"], {"F14:띠"})
                    vs = m.get("vsR")                                         # (참고) VS 요소(0.5px 줄임) 안 불투명 표본(0.5px 제 팀 틀 원점 격자) — 24차에 몸통은 VS 아래여도 된다
                    on_vs = [(s["side"], s["role"], s.get("vsN")) for s in m["seam"] if s.get("vsN")]
                    f14 = bool(PL) and not bad14
                    wtxt = " · ".join(f"{'블루' if sd == 'home' else '레드'} {worst14[sd][0]:+.1f}px = {worst14[sd][0] / hb * 100:+.2f}%hb({worst14[sd][1]} · 1u {worst14[sd][2]:+.1f} · 정밀 표본 {worst14[sd][3]})"
                                      for sd in ("home", "away") if worst14[sd])
                    agg["F14"].append((S, f14, f"가장 가까운 정밀 거리(블루 ≤ −{lim:.1f} · 레드 ≥ +{lim:.1f}px = {SEAM_CLEAR * 100:g}%hb − 0.5px) {wtxt or '없음'} · 띠 안 {bad14[:4]} · (참고 — 절 아님) VS {rr(vs)} 안 불투명 표본 {on_vs[:3]}"))
                    for sd in ("home", "away"):
                        if worst14[sd]: calib["seam"].setdefault(em, {}).setdefault(sd, []).append((worst14[sd][0] / hb, f"{S} {worst14[sd][1]}"))
                    # F15 — 틀 닻 · 테두리(v233): 블루 틀 왼끝 = 0 · 레드 틀 오른끝 = vw(±1px) · 둘 다 세로 가운데(±1px) · 원화마다 번짐 규칙(제 팀 틀 ∩ 화면)
                    anc_h = bool(fr) and abs(fr["l"]) <= 1
                    anc_a = bool(fr2) and abs(fr2["r"] - vwm) <= 1
                    vmid = bool(fr) and bool(fr2) and all(abs(f_["t"] - (vhm - f_["b"])) <= 1 for f_ in (fr, fr2))
                    for bad, cl in ((not anc_h, "F15:블루 닻"), (not anc_a, "F15:레드 닻"), (not vmid, "F15:세로 가운데")):
                        if bad: smp_hit.add(cl)
                    be15 = [(p, be_of.get((p["side"], p["role"])) or bleed_eval(p, V[p["side"]], ue)) for p in PL]
                    out15 = [(p["side"], p["role"], be_txt(be)) for p, be in be15 if not be["ok"]]
                    for p, be in be15:
                        if not be["ok"]: hit_p(p["side"], p["role"], {"F15:번짐 규칙"})
                    bl15 = [(be["frac"], p["side"] + "/" + p["role"]) for p, be in be15 if be["frac"] is not None]; bmx15 = max(bl15) if bl15 else None
                    agg["F15"].append((S, bool(PL) and V["home"] is not None and V["away"] is not None and anc_h and anc_a and vmid and not out15,
                                       f"{em} · 블루 닻(왼끝 {fr and round(fr['l'], 1)} = 0) {anc_h} · 레드 닻(오른끝 {fr2 and round(fr2['r'], 1)} = {vwm}) {anc_a}"
                                       f" · 세로 가운데(위/아래 여백 블루 {fr and round(fr['t'], 1)}/{fr and round(vhm - fr['b'], 1)} · 레드 {fr2 and round(fr2['t'], 1)}/{fr2 and round(vhm - fr2['b'], 1)}) {vmid}"
                                       f" · 보이는 곳(제 팀 틀 ∩ 화면) 블루 {rr(V['home'])} · 레드 {rr(V['away'])} · 가운데 상자 {rr(B)}"
                                       f" · {('번짐 최대 ' + str(round(bmx15[0] * 100)) + '%(' + bmx15[1] + ')') if bmx15 else '번짐 —'} · 번짐 규칙 어긋난 원화 {out15[:4]}"))
                    # F16 — 화면 모드 · 테마
                    M = MODES[em]
                    mode_ok = m["mode"] == em and abs(BW - M["BW"]) <= .01 and abs(BH - M["BH"]) <= .01
                    if NEG.is_("modethresh") and not geo_ok: geo_moved.append(S)
                    f16, det16, h16 = theme_eval(em, m, mode_ok, geo_ok, geo_det)
                    smp_hit.update(h16)
                    agg["F16"].append((S, f16, f"운 절 {sorted(h16)} · {det16}"))
                    # F17 — 크기(v233 — 이 검증기의 표 SIZES[모드][팀][역할] · 틀 단위 · 칸 폭 = 표 ± 0.3u · 그린 높이 하한 · 대 둘)
                    SZ = SIZES.get(em) or {}
                    unset17 = [f"{sd}/{r}" for sd in ("home", "away") for r in ROLES if (SZ.get(sd) or {}).get(r) is None]
                    if unset17: smp_hit.add("F17:SIZES 미설정")
                    bad17 = []; hmar = None; dev = None; wmin = None
                    for p in PL:
                        c, d = p.get("cell"), p.get("d"); want = (SZ.get(p["side"]) or {}).get(p["role"])
                        wu = (c["w"] / ue) if c and ue > 0 else None
                        hu = (d["h"] / ue) if d and ue > 0 else None
                        if p["role"] not in ROLES or wu is None or hu is None or not (p["nw"] > 0 and p["nh"] > 0):
                            bad17.append((p["side"], p["role"], "역할 모름" if p["role"] not in ROLES else "칸 없음" if wu is None else "그림 없음"))
                            hit_p(p["side"], p["role"], {"F17:판정 불가"}); continue
                        Fs = FW[p["side"]]                                       # 칸 자리(제 팀 틀 단위 — 덤프 · 배치표 보정용)
                        calib["cells"].append((S, em, p["side"], p["role"], round((c["l"] - Fs["l"]) / ue, 3), round((c["t"] - Fs["t"]) / ue, 3), round(wu, 3)))
                        if wmin is None or wu < wmin[0]: wmin = (wu, f"{p['side']}/{p['role']}")
                        if want is None: continue
                        dw = wu - want
                        if dev is None or abs(dw) > abs(dev[0]): dev = (dw, f"{p['side']}/{p['role']}")
                        need_h = want * 1.25 * min(1.0, 0.8 / (p["nw"] / p["nh"])) - SIZE_TOL
                        if hmar is None or hu - need_h < hmar[0]: hmar = (hu - need_h, f"{p['side']}/{p['role']}")
                        if abs(dw) > SIZE_TOL:
                            bad17.append((p["side"], p["role"], f"칸 폭 {wu:.2f}u ≠ 표 {want:g}u(±{SIZE_TOL:g})")); hit_p(p["side"], p["role"], {"F17:칸 폭"})
                        if hu < need_h:
                            bad17.append((p["side"], p["role"], f"그린 높이 {hu:.2f}u < {need_h:.2f}u(표 {want:g} · nw/nh {p['nw'] / p['nh']:.3f})")); hit_p(p["side"], p["role"], {"F17:그린 높이"})
                    for side, plist in (("home", hp), ("away", ap)):
                        by = {p["role"]: p for p in plist if p.get("cell")}
                        L1, L2 = by.get("선발"), by.get("지명타자")
                        if not L1 or not L2 or not ue:
                            bad17.append((side, "대 칸(선발 · 지명타자) 없음")); smp_hit.add("F17:판정 불가"); continue
                        Lmin = min(L1["cell"]["w"], L2["cell"]["w"]) / ue           # '대 둘' — 잰 값 중 선발 · 지명타자의 작은 쪽
                        big = [(p["role"], p["cell"]["w"] / ue) for p in plist if p["role"] not in BIG_ROLES and p.get("cell") and p["cell"]["w"] / ue > Lmin - BIG_GAP + 1e-6]
                        if big:
                            bad17.append((side, f"대 둘 — 선발 · 지명타자 밖 칸이 min(선발, 지명타자) {Lmin:.2f}u − {BIG_GAP:g} 보다 크다 {[(r, round(w, 2)) for r, w in big]}"))
                            for r, _w in big: hit_p(side, r, {"F17:대 둘"})
                    calib["size"].setdefault(em, []).append((dev, S))
                    if wmin: calib["wmin"].setdefault(em, []).append((wmin[0], f"{S} {wmin[1]}"))
                    if hmar: calib["hmar"].setdefault(em, []).append((hmar[0], f"{S} {hmar[1]}"))
                    agg["F17"].append((S, not unset17 and bool(PL) and not bad17,
                                       (f"{em} SIZES 미설정(@@FILL v233) {unset17[:4]}{' …' if len(unset17) > 4 else ''}({len(unset17)}) · " if unset17 else f"{em} 표 SIZES(±{SIZE_TOL:g}u · 대 둘 − {BIG_GAP:g}u) · ")
                                       + (f"칸 폭 어긋남 최대 {dev[0]:+.2f}u({dev[1]}) · " if dev else "")
                                       + (f"칸 폭 최소 {wmin[0]:.2f}u({wmin[1]})" if wmin else "칸 없음")
                                       + (f" · 그린 높이 여유 최소 {hmar[0]:+.2f}u({hmar[1]})" if hmar else "") + f" · 어긋남 {bad17[:4]}"))
                    # F18 — 무리 모양(7명 팀이 있는 덱 구성만 · 팀마다)
                    if deck_n(home) == 7 or deck_n(away) == 7:
                        det18 = []; ok18 = True
                        for side, plist, dk, n_got in (("home", hp, home, info["home"]), ("away", ap, away, info["away"])):
                            if deck_n(dk) != 7: continue
                            ds = [p["d"] for p in plist if p.get("d")]
                            if n_got != 7 or len(ds) != 7:
                                ok18 = False; det18.append((side, f"판정 불가 — 선수 {n_got} · 그림 {len(ds)}")); hit_p(side, "*", {"F18:판정 불가"}); continue
                            Lu = by_role(plist, "선발")["cell"]["w"] / ue if by_role(plist, "선발") and ue > 0 else 0    # L = 선발 칸 폭(틀 단위)
                            if not (Lu > 0):
                                ok18 = False; det18.append((side, "판정 불가 — 선발 칸 없음")); hit_p(side, "*", {"F18:판정 불가"}); continue
                            Fs = FW[side]                                        # v233 — 제 팀 틀 원점(퍼짐 · 길쭉은 옮김에 불변이지만 덤프 · 보정은 제 틀 단위로)
                            cx = [((d["l"] + d["r"]) / 2 - Fs["l"]) / ue for d in ds]; cy = [((d["t"] + d["b"]) / 2 - Fs["t"]) / ue for d in ds]   # 제 팀 틀 단위 가운데
                            mx, my = sum(cx) / 7, sum(cy) / 7
                            spread = sum(math.hypot(x - mx, y - my) for x, y in zip(cx, cy)) / 7 / Lu
                            vxx = sum((x - mx) ** 2 for x in cx) / 7; vyy = sum((y - my) ** 2 for y in cy) / 7; vxy = sum((x - mx) * (y - my) for x, y in zip(cx, cy)) / 7
                            dsc = math.sqrt(max(0.0, (vxx - vyy) ** 2 / 4 + vxy * vxy)); l1 = (vxx + vyy) / 2 + dsc; l2 = max(0.0, (vxx + vyy) / 2 - dsc)
                            elong = math.sqrt(l1 / l2) if l2 > 1e-9 * max(1.0, l1) else float("inf")
                            ang = math.degrees(math.atan2(l1 - vxx, vxy)) if abs(vxy) > 1e-12 else (0.0 if vxx >= vyy else 90.0)   # 주축 방향(가로 0°)
                            hs = set(); sp_max, el_max = SPREAD_MAX.get(em), ELONG_MAX.get(em)      # 모드마다 상한(@@FILL v233 — None 이면 '미설정' FAIL)
                            if sp_max is None or el_max is None: hs.add("F18:미설정")
                            if sp_max is not None and spread > sp_max: hs.add("F18:퍼짐")
                            if el_max is not None and elong > el_max: hs.add("F18:길쭉")
                            hit_p(side, "*", hs)
                            if hs: ok18 = False
                            det18.append((side, (f"상한 미설정(SPREAD_MAX['{em}'] {_g(sp_max)} · ELONG_MAX['{em}'] {_g(el_max)}) · " if "F18:미설정" in hs else "")
                                          + f"퍼짐 {spread:.3f}(≤ {_g(sp_max)}) · 길쭉 {elong:.2f}(≤ {_g(el_max)} · 주축 {ang:+.0f}°) · L {Lu:.2f}u"
                                          + f" · 무게중심({mx:.1f}, {my:.1f})u(제 팀 틀)"))
                            calib["shape"].setdefault(em, []).append((spread, elong, f"{S} {side}"))
                        agg["F18"].append((S, ok18, str(det18)))
                    if who is not None: wit.append((S, set(who_hit)))
                    elif NEG.on and NEG.m in WIT_ALL: wit.append((S, set(smp_hit)))
                    if skip:                                             # 그린 뒤 대조를 걸 자리가 없었다 — 그 검사의 이 표본을 크게 FAIL
                        rows = agg[post[0]]
                        if rows and rows[-1][0] == S: rows[-1] = (S, False, skip)
                        else: rows.append((S, False, skip))
                # F8 — 진짜 더블클릭 · 한 번만 시작 (뷰마다 마지막에)
                pg.evaluate(SETUP_SCEN, {"home": SCEN[0][1], "away": SCEN[0][2], "nick": "User", "title": "none", "park": "retro"})
                pg.wait_for_timeout(900)
                txt8 = pg.evaluate("()=>{ const b = document.querySelector('#s-faceoff .fo3-pb'), i = b && b.querySelector('img'); return b && i && i.naturalWidth > 0 && /p2\\.webp$/.test(i.getAttribute('src') || '') ? (b.getAttribute('aria-label') || '') : ''; }")   # v235: PLAY BALL
                pg.evaluate(HOOK_SGP)
                ok_click = True
                # v235: PLAY BALL 은 늘 숨쉰다(크기 1 ↔ 1.0175) — Playwright 의 '멈춤' 대기를 못 넘으므로 그 버튼 가운데를 진짜 마우스로 더블클릭(맨 위 요소가 버튼인지 같이 본다)
                c8 = pg.evaluate("()=>{ const b = document.querySelector('#s-faceoff .fo3-pb'); if(!b) return null; const r = b.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2, e = document.elementFromPoint(x, y); return [x, y, !!e && b.contains(e)]; }")
                if c8 and c8[2]: pg.mouse.dblclick(c8[0], c8[1])
                else: ok_click = False
                pg.wait_for_timeout(600)
                n8 = pg.evaluate("()=>window.__sgp"); scr8 = pg.evaluate("()=>currentScreen()")
                ck(f"F8 게임 시작 {T} — PLAY BALL(그림 디코드 · 이름 'PLAY BALL') · 진짜 더블클릭에 startGamePlay 1회 · 경기 화면", "PLAY BALL" in (txt8 or "") and ok_click and n8 == 1 and scr8 == "game",
                   f"text '{txt8}' click {ok_click} calls {n8} screen {scr8}")
                ck(f"F11 자바스크립트 오류 0 {T}", not errs, str(errs[:2]))
                ctx.close()
            # F16 모드 경계 탐침 — 문턱 양쪽(폭 600 · 가로세로비 0.8 · 1): 시안 명단을 그린 뒤 모드 · --BW/--BH · 기하만
            for (vw, vh, dsf), want_m in bviews:
                ctx, pg, errs = open_page(br, vw, vh, dsf)
                inject(pg)
                pg.evaluate(SETUP_SCEN, scen_args(SCEN[0])); pg.wait_for_timeout(1300)
                mm = pg.evaluate(MEASURE_MODE); em = expected_mode(mm["vw"], mm["vh"]); M = MODES[em]
                mode_ok = mm["mode"] == em and abs((mm["BW"] or 0) - M["BW"]) <= .01 and abs((mm["BH"] or 0) - M["BH"]) <= .01
                geo_ok, geo_det, _fw, _fok = geom(em, mm)                 # v233 — 팀 틀 공식(블루 왼끝 · 레드 오른끝)까지 — pcp 의 닻은 999×1000 이 본다
                S = f"[{vw}×{vh} 경계] {SCEN[0][0]}"
                if NEG.is_("modethresh") and not geo_ok: geo_moved.append(S)
                agg["F16"].append((S, mm["scr"] == "faceoff" and em == want_m and mode_ok and geo_ok,
                                   f"화면 {mm['scr']} · 모드 '{mm['mode']}'/기대 {em}(표 {want_m}) · --BW/--BH {mm['BW']}/{mm['BH']}(기대 {M['BW']}/{M['BH']}) · {geo_det}"))
                ctx.close()
            # F7 맞춤 안정(v232 검토) — 새 페이지의 첫 대전 준비에서 글꼴 응답을 늦춰도, 보이는 닉네임 맞춤(글자 크기 · 최대 폭 · 기울기)이 글꼴이 실린 뒤 다시 잰 값과 같다
            for (vw, vh, dsf) in fit_views:
                S = f"[{vw}×{vh} 맞춤 탐침] {FIT_NICK}"
                ctx, pg, errs = open_page(br, vw, vh, dsf)
                hit_font = []
                def _slow(route):   # 인자 하나 — Playwright 는 인자 수를 보고 (route, request) 를 넘긴다
                    hit_font.append(route.request.url[-40:]); time.sleep(FIT_DELAY); route.continue_()
                pg.route("**/BlackHanSans-Regular.ttf", _slow)
                inject(pg)
                pg.evaluate(SETUP_SCEN, {"home": SCEN[0][1], "away": SCEN[0][2], "nick": FIT_NICK, "title": "none", "park": "retro"})
                pg.wait_for_timeout(int(FIT_DELAY * 1000) + 1800)
                fz = pg.evaluate(FIT_PROBE)
                ok_fit = bool(hit_font) and fz["status"] == "loaded" and fz["txt"] == FIT_NICK and fz["a"] == fz["b"]
                agg["F7"].append((S, ok_fit, f"글꼴 요청 {len(hit_font)}(늦춤 {FIT_DELAY}s) · 상태 {fz['status']} · 보인 맞춤 {fz['a']} · 다시 잰 맞춤 {fz['b']}"
                                  + ("" if hit_font else " · 글꼴 요청을 못 잡았다(늦춤 없이는 이 탐침이 아무것도 증명하지 못한다)")))
                if NEG.is_("fontrace"): wit.append((S, set() if ok_fit else {"F7:맞춤 안정"}))
                ck(f"F11 자바스크립트 오류 0 {S}", not errs, str(errs[:2]))
                ctx.close()
            # F8 동작 줄이기
            for (vw, vh, dsf) in rm_views:
                T = f"[{vw}×{vh} 동작 줄이기]"
                ctx, pg, errs = open_page(br, vw, vh, dsf, reduced_motion="reduce")
                inject(pg)
                pg.evaluate(SETUP_SCEN, scen_args(SCEN[0])); pg.wait_for_timeout(1300)
                pg.evaluate(HOOK_SGP)
                pg.mouse.move(2, 2); pg.wait_for_timeout(150)
                r0 = pg.evaluate(RM_RECT); r1 = r2 = None; n_pre = n_rm = scr_rm = None; qx = qy = 0.0
                if r0:
                    cx, cy = (r0["l"] + r0["r"]) / 2, (r0["t"] + r0["b"]) / 2
                    pg.mouse.move(cx, cy); pg.wait_for_timeout(250); r1 = pg.evaluate(RM_RECT)
                    pg.mouse.down(); pg.wait_for_timeout(250); r2 = pg.evaluate(RM_RECT)
                    pg.mouse.move(2, 2); pg.wait_for_timeout(100); pg.mouse.up(); pg.wait_for_timeout(300)
                    n_pre = pg.evaluate("()=>window.__sgp")
                    r3 = pg.evaluate(RM_RECT) or r0
                    qx, qy = r3["l"] + r3["w"] / 4, (r3["t"] + r3["b"]) / 2
                    pg.mouse.click(qx, qy); pg.wait_for_timeout(700)
                    n_rm = pg.evaluate("()=>window.__sgp"); scr_rm = pg.evaluate("()=>currentScreen()")
                ok_rm = (bool(r0 and r1 and r2) and r0["rm"] and r1["hov"] and r2["act"] and same_rect(r0, r1) and same_rect(r0, r2)
                         and n_pre == 0 and n_rm == 1 and scr_rm == "game")
                ck(f"F8 게임 시작 {T} — 동작 줄이기에서도 버튼이 제자리(멈춤 · 올림 · 누름 ±0.5px) · 바깥에서 떼면 시작 안 함 · 왼쪽 1/4 클릭에 startGamePlay 1회 · 경기 화면", ok_rm,
                   f"동작 줄이기 {r0 and r0['rm']} · 멈춤 {rr(r0)} · 올림 {rr(r1)}(:hover {r1 and r1['hov']}) · 누름 {rr(r2)}(:active {r2 and r2['act']})"
                   f" · transform {r0 and r0['tf']} → {r1 and r1['tf']} → {r2 and r2['tf']} · 바깥에서 뗀 뒤 호출 {n_pre} · 왼쪽 1/4 ({qx:.0f},{qy:.0f}) 클릭 호출 {n_rm} · 화면 {scr_rm}")
                ck(f"F11 자바스크립트 오류 0 {T}", not errs, str(errs[:2]))
                ctx.close()
            br.close()
    finally:
        srv.shutdown()
    if NEG.is_("modethresh") and not geo_moved:
        NEG.stale.append("modethresh: 주입이 상자 기하를 한 번도 바꾸지 못했다(라벨만 바뀐 대조는 문턱을 증명하지 못한다)")
    if NEG.on and NEG.m in NEG_WITNESS:
        fire, quiet = NEG_WITNESS[NEG.m]
        good = [s for s, h in wit if fire <= h and not (quiet & h)]
        whom = "표본 전체" if NEG.m in WIT_ALL else "옮긴 선수(팀)"
        if good: NEG.note(f"노린 절 증인 — {whom}에서 {sorted(fire)} 울고 {sorted(quiet) or '—'} 조용: {len(good)}/{len(wit)} 표본")
        else:
            NEG.stale.append(f"{NEG.m}: {whom}에서 노린 절 {sorted(fire)} 이 울고 {sorted(quiet) or '—'} 은 조용한 표본이 없다 — 다른 절만 울었다(상위 집합)"
                             f" · 표본별 운 절 {[(s, sorted(h)) for s, h in wit][:3] or '없음(대조를 건 표본 0)'}")
    n_main = len(VIEWS) * len(SCEN)
    want_n = {k: n_main for k in agg}; want_n["F1"] += 1; want_n["F7"] += 1 + len(fit_views); want_n["F16"] += len(bviews); want_n["F18"] = len(VIEWS) * n7
    print(f"\n대조표 — 뷰 {len(VIEWS)} × 덱 구성 {len(SCEN)} = 검사마다 {n_main} 표본 (F1 · F7 + 정적 1 · F16 + 모드 경계 {len(bviews)} · F18 = 뷰 × 7명 덱 구성 {n7} = {want_n['F18']}) · 동작 줄이기 {len(rm_views)} 뷰")
    for k, rows in agg.items():
        bad = [r for r in rows if not r[1]]
        ck(NAMES[k] + f" ({len(rows) - len(bad)}/{len(rows)})", not bad and len(rows) == want_n[k] and len(rows) > 0,
           (f"표본 {len(rows)}/{want_n[k]} · " if len(rows) != want_n[k] or not rows else "") + " | ".join(f"{r[0]}: {r[2]}" for r in bad[:3]))
    print("\n참고(배치표 보정용 — 검사 아님 · 모드별 가장 나쁜 표본 셋):")
    for md in ("phone", "pcp", "pcw"):
        v = sorted(calib["vis"].get(md, []))[:3]; s = calib["seam"].get(md, {})
        print(f"  {md} 보이는 몫(덱 구성마다 최소 · 기준 ≥ {_g(VIS_MIN.get(md))} · 글자 판은 가림 아님): " + (" | ".join(f"{x:.3f} {w}" for x, w in v) if v else "표본 없음"))
        fv = sorted(calib["front"].get(md, []), reverse=True)[:3]
        print(f"  {md} 앞 효과 층(.fo4-front)이 더 가린 몫 최대(F5(c) 에서 뺀 것): " + (" | ".join(f"{x:.3f} {w}" for x, w in fv) if fv else "표본 없음"))
        ff_ = calib["frontface"].get(md, []); fz = sorted(ff_, key=lambda t: -t[0])[:3]
        print(f"  {md} 앞 효과가 얼굴 점에 걸린 수(F6 에서 뺀 것 — 표본 {sum(1 for t in ff_ if t[0])}/{len(ff_)} 에서 걸림): "
              + (" | ".join(f"{n} {w} {h[:3]}" for n, w, h in fz) if fz else "표본 없음"))
        for sd in ("home", "away"):
            ws = sorted(s.get(sd, []), reverse=(sd == "home"))[:3]
            print(f"  {md} 사선까지 가장 가까운 정밀 거리(상자 높이 % · {'블루 ≤ −' if sd == 'home' else '레드 ≥ +'}{SEAM_CLEAR * 100:g}%): " + (" | ".join(f"{x * 100:+.2f}% {w}" for x, w in ws) if ws else "표본 없음"))
        b = sorted(calib["bleed"].get(md, []), reverse=True)[:3]
        print(f"  {md} 번짐 최대(칸 폭 대비 · 기준 ≤ {BLEED_MAX * 100:.0f}%): " + (" | ".join(f"{x * 100:.0f}% {w}" for x, w in b) if b else "표본 없음"))
        dv = sorted(((d_, s_) for d_, s_ in calib["size"].get(md, []) if d_), key=lambda t: -abs(t[0][0]))[:3]
        print(f"  {md} 칸 폭 어긋남 최대(표 SIZES 대비 · ±{SIZE_TOL:g}u{' — SIZES 미설정' if 'SIZES' in unset and any(x.startswith(md + '/') for x in unset['SIZES']) else ''}): "
              + (" | ".join(f"{d_[0]:+.2f}u {s_} {d_[1]}" for d_, s_ in dv) if dv else "표본 없음"))
        wm = sorted(calib["wmin"].get(md, []))[:3]
        print(f"  {md} 칸 폭 최소(틀 단위): " + (" | ".join(f"{x:.2f}u {w}" for x, w in wm) if wm else "표본 없음"))
        hm = sorted(calib["hmar"].get(md, []))[:3]
        print(f"  {md} 그린 높이 여유 최소(틀 단위): " + (" | ".join(f"{x:+.2f}u {w}" for x, w in hm) if hm else "표본 없음"))
        sh = calib["shape"].get(md, [])
        if sh:
            sp = sorted(sh, key=lambda t: -t[0])[:3]; fl_ = sorted(sh, key=lambda t: -t[1])[:3]
            print(f"  {md} F18 퍼짐 최대(≤ {_g(SPREAD_MAX.get(md))}): " + " | ".join(f"{a:.3f} {w}" for a, _b, w in sp))
            print(f"  {md} F18 길쭉 최대(≤ {_g(ELONG_MAX.get(md))}): " + " | ".join(f"{_b:.2f} {w}" for _a, _b, w in fl_))
        else:
            print(f"  {md} F18 퍼짐 · 길쭉: 표본 없음")
    print(f"  닉네임 맞춤(보고만 — 긴 닉네임 '{LONG_NICK}' {len(LONG_NICK)}자): " + ("" if calib["nick"] else "표본 없음"))
    for T_, em_, nf, qpx in calib["nick"]:
        if not nf:
            print(f"    {T_} {em_}: 닉네임 요소(#fo-n1 .fo3-tnm) 없음"); continue
        ell = nf["sw"] > nf["cw"] + 1 or bool(nf["maxW"])
        print(f"    {T_} {em_}: 말줄임 {'예' if ell else '아니오'}(scrollWidth {nf['sw']}/clientWidth {nf['cw']} · 인라인 max-width '{nf['maxW'] or '—'}')"
              f" · 글자 {nf['fs']:.1f}px" + (f" = {nf['fs'] / qpx:.2f}q" if qpx > 0 else "") + f"(인라인 font-size '{nf['inFs'] or '—'}') · 글자 상자 폭 {nf['w']:.1f}px")
    if unset: print(f"  자리표 @@FILL v233 미설정(그 검사들이 FAIL 한 까닭): " + " · ".join(f"{k} {len(v)}자리" for k, v in unset.items()))
    if os.environ.get("V233_DUMP"):                # 보정용 — 표본마다 판정 · 상세 · 참고 값(칸 자리 cells = (표본, 모드, 팀, 역할, x, y, 폭) — 제 팀 틀 단위)을 JSON 으로(검사에는 영향 없음)
        try:
            Path(os.environ["V233_DUMP"]).write_text(json.dumps({"agg": agg, "calib": calib, "fails": fails, "unset": unset}, ensure_ascii=False, default=str), encoding="utf-8")
            print(f"  (V233_DUMP → {os.environ['V233_DUMP']})")
        except Exception as e:
            print(f"  (V233_DUMP 실패 — {e})")
    if partial: ck("부분 실행 — 게이트가 아니다", False, partial)
    print(f"\n═══ {'전부 통과' if not fails else '실패 ' + str(len(fails))} ({len(notes) + len(fails)}항목) ═══")
    if NEG.on:
        raise SystemExit(NEG.verdict([x.split(" — ")[0].split(" (")[0].split(" [")[0] for x in fails]))
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
