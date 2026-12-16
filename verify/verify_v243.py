#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v243.py — 경기 화면 UI 인계 패키지 적용(v243)

[v245 — 사용자 지시 37차] 바뀐 계약(여기서 같이 본다)
  H1 · P1 이력 머리 단추 = 'N구 전체 이력 ›'(개수 → 글자) · 읽어 주기 '지난 투구 누적 N구' / '노림 이력 누적 N회' · 타자 키 '이름#칸u카드'(AI 키 패치)
  R2 머리 단추는 늘 보이고 누를 수 있다 · 누르면 '접기 ‹' · 넘침 흐림은 리사이즈를 따른다(옛 '3개 이하면 숨김' 계약은 없앴다)
  R13 대결 카드 — 얼굴 = 덱 카드 원화(로드됨) · 팀 = 점수판 색 · 체력 막대 = 성적 줄 체력 · 단계 = 엔진 문턱(45 · 22) · 이름 · 성적 안 잘림
  R1 점수판 — 비스듬한 판 둘 · 어두운 점수 칸 · B·S·O 글자 색 · 점유 베이스 노랑(#ffd23c)
  R5 · R11 구종 알약 — 반원 바깥 어깨에 붙는다(바깥 원과 틈 -0.5 ~ 12px · 알약마다, 4개는 아래 줄) · 숙련도 배지 = 엔진 숙련도 · '숙련도' 글자 · 세로 안 잘림
  [검토 고침] 수비 머리 단추 '노림 N회' · aria-expanded 동기 · 체력 단계 경계(46 · 45 · 44 · 23 · 22) · 타석 중 교체 투수(R13) · 얼굴 보임 · 비율 · 안 뒤집힘
  H7 은 펼친 이력을 연 채 새 경기에 들어간다 · H8 AI 키 — 같은 이름 다른 카드 = 다른 키 · 머리 단추 보임은 hidden 속성이 아니라 그려진 상자로 잰다
  [검토 2차] H9 공격에서 펼친 이력이 공수 교대(F07)로 접히면 aria-expanded 도 false · H10 문자중계 단추 aria-expanded · 이름이 펼침을 따른다
  [납품 감사] R1 메뉴 누름 밝기(:active 를 CDP 로 강제해 그림자 + brightness 1.1) · R2 폰 320×568 머리 단추(폭 349 이하는 '전체 이력' 숨김 · '›' 만)
  [재감사] R1 키보드 누름(:focus-visible + :active 는 포커스 밝기 1.35 그대로) · R2 폭 320 · 349 · 350 과 빈 개수 · 다섯 화면에서 '전체 이력' 이 보인다(반대 방향)
  읽어 주기 이름은 보이는 글자로 시작('3구 전체 이력 — 지난 투구 누적') · R1 메뉴 판(::before 사선) + 그림자 · R13 land 667×375(폭 600~699 가로)는 카드를 쌓는다

[사용자 지시 33차]
  "callup9_v241_ui_handoff … 압축을 해제한 뒤 AGENT_HANDOFF_KO.md 와 README_KO.md 부터 읽고, 포함된 실제 UI 구현 코드를
   기존 콜업나인 프로젝트에 적용해 주십시오. 화면에 표시하는 정보는 명세에 정리된 실제 게임 데이터만 사용하십시오."
  패키지: verify/v243_handoff_ui/ (hud_patch.js · hud_patch.css · wide_camera_patch.js — 받은 그대로 보관, 대조 기준)
  제품:   styles/50-v243-hud.css(= hud_patch.css 그대로) · styles/51-v243-hud-fix.css(보정)
          src/18-v243-hud.js(hud_patch.js + 'v243 보정 Fnn') · src/19-v243-camera.js(= wide_camera_patch.js 그대로) · src/20-v243-hud-fix.js(보정)

무엇을 보는가
  S  파일(브라우저 불필요)
     S1 패키지 그대로 — 50 CSS · 19 카메라가 보관한 패키지 원본과 바이트 같다 · 18 HUD 는 원본에 'v243 보정' 표시만 더했다(원본 첫 줄 유지)
     S2 배선 — game.html 의 마지막 두 CSS 가 50 → 51 · 17 다음에 18 → 19 → 20 이 사이 주석 없이 이어진다(merge.py 는 연속 묶음 하나만 인라인)
     S3 금지 표시 — HUD 소스(18 · 19 · 20 · 50 · 51)에 명세가 금지한 글자(km/h · 우투 · 좌투 · '구째' · '이 타석')가 없다
  H  실제 경기 데이터(개발본 · 폰 390×844@3 · 수동 → 자동 3배속 → 수동)
     H1 이력 = 엔진 기록 — 공격: G._pitcherLog[현재 투수] 최신순 3칸 · 'N구' = 배열 길이 / 수비: G._batterLog[현재 타자] · 'N회'
     H2 결과보다 먼저 공개하지 않는다(F04) — 노림을 고른 뒤 그 공의 중계 줄이 붙기 전에는 이력 개수가 늘지 않는다(매 프레임)
     H3 반이닝 경계에 상대 아닌 선수의 기록을 그리지 않는다(F01) — 1회말 · 2회초 경계 전후 매 프레임:
        공격 중 '투수' 칸 ≠ 내 투수 · 수비 중 '투수' 칸 ≠ 상대 투수 · 공격 중 보이는 이력 = 상대 투수 기록의 앞부분
     H4 비어 있는 키를 지난 선택으로 채우지 않는다(F02) — 엔진의 경기 시작 초기화(키 '')와 같은 상태에서 대결 선수 칸 0개
     H5 성적 줄(F03 · 명세 2절) — '타순 · 오늘 A타수 H안타'(박스스코어 · _batSlot+1) · '방어력 D · 체력 S%'(덱의 현재 투수) 가 원본 식 그대로
     H6 배속 표시(F09) — 메뉴 글자는 고른 배속 버튼을 따른다(엔진이 gameSpeed 를 잠시 1 로 바꿔도 '3×') · 경기 스킵 중 '99×' 가 한 번도 안 나온다
     H7 다음 경기 초기화(F21) — 메뉴 · 중계 펼침을 연 채 경기를 끝내고 새 경기에 들어가면 펼침 클래스 · aria · 버튼 글자가 처음 상태
  L  배치(폰 390×844@3 · 가로 폰 844×390@3 · PC 1280×800@1 · 공격 부채꼴 · 수비 투구 + 추가로 짧은 폰 360×780@3)
     L1 HUD 끼리 안 겹친다 — 스코어 · 메뉴 · 대결 선수 · 이력 조각 · 작전창 · 중계(펼치지 않은 상태)
     L2 핵심 장면을 덮지 않는다(명세 7절 '홈플레이트와 타자, 투수, 점유된 베이스') — 타자 · 투수 · 포수의 발과 몸(발에서 20px 위),
        홈플레이트, 1 · 2 · 3루 베이스와 그 위 16px(주자 발치 — 주자는 언제든 선다)가 어떤 HUD 상자 안에도 없다
     L3 HUD 가 화면 안에 있다
     L4 회전 왕복 — 세로 → 가로 → 세로 뒤에도 옛 배치 함수가 UI 를 덮어쓰지 않는다(wide-game 없음 · 캔버스 = 화면 ·
        L1 · L2 성립) · 돌아온 세로 배치가 회전 전과 같다(±2px)
     L5 펼친 문자중계는 문장을 자르지 않는다(F06) — 모든 줄 scrollWidth ≤ clientWidth · 이닝 줄은 원본 색(금색)
     L6 투수 교체 버튼이 작전창 안에 있다(F18 — 원본 20-v183.css 의 left:12px!important 가 밀어냈다)
     (짧은 폰 L1 은 F24 — 폭 390 미만에서 부채꼴과 이력 · 대결 상자가 안 겹친다)
     L7 대결 선수 상자 자리(F22) — 기준 폰(390×844)에서는 패키지 자리(이력 위 · 왼쪽) 그대로. 짧은 폰(360×780 — 추가 화면)은
        2차(35차)부터 쌓은 자리가 보호 지점을 덮지 않으므로 '덮을 때만 옮김'(자연 상태 need == dock) + 확대 · 끌기로 3루 베이스를
        쌓은 상자 한가운데에 넣으면 메뉴 아래(오른쪽 위)로 옮기고 옮긴 상자는 3루를 안 덮으며 되돌리면 제자리(강제 상태)
  C  카메라(패키지 wide_camera_patch 의 의도)
     C1 기본 배율 — 폰 150% · PC 160%(패키지 명세 '태블릿/PC 는 160% 전경') · 메뉴 % 글자가 같은 값
     C2 가로 폰 — 넓은 카메라가 켜지고 야수 9명 · 타자의 발이 화면 안 · 스코어 HUD 밖
     C3 공수 교대에 배율이 안 바뀐다(F17 · v198 계약) — 공격 부채꼴과 수비 투구에서 .gctrl 높이 · bgScale 이 같다(세 화면)
     C4 메뉴를 연 채 재맞춤해도 배율이 안 바뀐다(F19) — 메뉴 안 #zoom-ctrl 을 캔버스 위 HUD 로 재지 않는다
     C5 가로 카메라 아이들 배율이 1 근처(0.92~1.08)에 서지 않는다(F20) — 실제 값 + fit 이 1.01 을 내도 0.92 · 고정점이 화면 3배 안
  P  합본(callup-nine-merged.html · 폰) — v243 · 세 패치가 문서 안 · 경기 진입 뒤 HUD · 이력 · 대결 선수가 선다
  R  2차(사용자 지시 35차 · 12/10 — styles/52-v243-r2.css · src/21-v243-r2.js · 화면에 e710 710×800@1 추가)
     R1 점수판 — 슬림(offsetHeight ≤ 60 — 패키지 판은 폰 66) · 팀 색 띠(위 빨강 · 아래 파랑) · 두 줄 로고 · B·S·O 숫자 = 켜진 점 수(점은 숨김) ·
        ▶ 는 공격 팀 줄만 · 베이스 마름모 = 엔진 점유(흰색) · 회 / B·S·O 는 팀 띠 오른쪽 · 베이스는 그 오른쪽
     R2 이력 칩 — 칩 높이 ≤ 23 · 보이는 줄 ≤ 2 · data-c = 코스 글자 · 코스 색(v241 matchupLogHTML) · 칩 글자 안 넘침 · 가려진 칩이 있으면 '전체 이력 ›'
     R3 반원 제목 없음 — 공격 부채꼴 · 수비 투구에서 작전창의 보이는 글자에 '노림 (이 투구)' · '투구 선택' 이 없다
     R4 문자중계 — 제목 글자('문자중계') 없음 · 상자 높이 ≤ 80(v246: 3줄) · 펼치기 단추가 상자 안 · 중계 글이 단추 밑으로 안 감 · 보이는 줄 ≤ 3 ·
        단추를 실제로 누르면 펼침(높이 > 150) → 다시 누르면 접힘
     R5 투구 반원 — 작전창 ≤ 212×214(배율 제외) · 코스 세 조각의 글자 자리를 가리키면 그 조각 · 가운데 = 전력투구 ·
        구종 알약 · 거르기 · 교체가 창 안이고 글자가 안 잘린다 · 전력투구 글자(textContent) 그대로 · 실제 마우스로 코스를 누르면 투구가 나간다(잠김)
     R6 PC 이름표 — PC(1280 · 710)는 겹 캔버스(실제 DPR 크기 · image-rendering auto)에 이름표 9개 이상(그린 것 6개 이상 — 화면 위로 나간 외야수는 안 그림) ·
        배율을 1.25배 바꿔도 이름표 칩 높이가 그대로(±1px · 겹 캔버스 픽셀로 잰다) / 폰 · 가로 폰은 겹 캔버스를 안 쓴다
     R7 PC 시점 — 250% 에서 홈플레이트가 노출 높이(캔버스 − .gctrl)의 0.885 이하 · 포수가 중계 상자 위끝보다 4px 이상 위
     R8 투수 차례 자리 = 타자 차례 자리 — 이력의 x · 아래끝, 대결 선수 상자의 x 가 공격 부채꼴 때와 같다(±2px)
     C1 은 2차 값으로 — 폰 · 짧은 폰 190% · PC 1280 · 710 250% · 메뉴 % 글자가 같은 값(사용자 지시 '모바일 190% · 710 · 800 · PC 250%')
  R  2차 검토 반영(같은 날 — 검토 워크플로 R2-xx · Dx · Ax)
     모든 R 은 측정 순간의 모드를 단언한다(WAIT_MODE 가 내용까지 본다 — 부채꼴 4조각 · 투구 코스 · 작전 단추). 음성 대조는 '검사 이름&&사유' 로 판정.
     R1 + 공격 줄 ▶ = 측정한 공수 · 로고1 그림/글자 · 로고2 공(또는 'AI') · 메뉴 아래끝 = 점수판 아래끝(±2 — PC 는 점수판 1.12배) ·
        (폰 한 번) 프사를 그림(배트)으로 바꾸면 로고1 에 그림이 실린다 · 야구공 프사면 로고2 = 'AI'
     R2 이력 칩 = v241 처럼 한 줄 띠 — 모든 칩의 위끝이 같다 · 목록 높이 ≤ 24 · 넘치면 가로로 밀어 볼 수 있고 '전체 이력 ›' 이 보인다 ·
        e710 은 칩 3개 이상이 다 보인다(폭 600 이상 세로는 칸을 넓힘) · 펼친 상태에선 단추(접기)가 남는다(단위 시험) ·
        목록 폭이 바뀌면(리사이즈) 단추를 다시 정한다 · 실제로 '전체 이력' 을 누르면 펼친 판 폭 ≥ min(290, 화면 − 24)(세로 폰) → 다시 누르면 접힘
     R3 + 공격 쪽은 '지켜보기' · 수비 쪽은 '전력투구' 가 보여야(그 반원을 잰 것)
     R4 + 펼치기 화살표(::before 테두리)가 있다 · 화살표 왼쪽 6px 를 눌러도 단추(누르는 자리 넓힘)
     R5 + 잠긴 동안(코스를 누른 뒤) 투수 교체 단추도 흐리다(불투명도 ≤ .5)
     R6 + 겹 캔버스 층(z) > 구장 아래 어둡게 하는 층(.field-w::after) · 연출(배너)이 떠 있는 동안 이름표 0 → 연출이 끝나면 다시 그린다
     R7 + 0.80 ≤ 홈 자리 · 아이들 대기 실패 = FAIL · 배율 글자 250%
     R8 + 투구 창의 오른끝 · 아래끝도 같다 · 대결 상자 이름 줄간격이 같다 · 숨은 요소는 null(사라진 대상 = FAIL)
     R9  경기 창(06 clampToIdleView)이 좌 · 중 · 우익수 제자리를 가두지 않는다 — 보이는 배율만 190% · 250%(R2-01)
     R10 몸이 점수판 · 메뉴 밑이거나 화면 밖인 야수의 이름표는 안 그린다(폰은 06 __lblTrace · PC 는 겹 캔버스 큐로 잰다) · 폰은 그런 야수가 1명 이상(표본)
     R11 구종 3 · 4개(알약을 복제해 넣어 잼): 글자가 안 잘리고 화면 안 · ⓘ · 대결 상자와 안 겹침 · 4개면 2줄
     R12 확대 연출 트윈 중 리사이즈가 와도 트윈이 끊기지 않는다(폰)
  v244 — 2차 고침 재검토(워크플로 · 같은 날) 반영
     R1 + 점수판 팀 이름이 비지 않는다(검사기 AVIMG 가 이름을 지우던 오염 V2-02) · 메뉴 판이 메뉴 단추 아래로 4px 이상 띄워짐(폰 · PC)
     R2 + 가로 폰 · PC · 710 도 칩 3개가 다 보이고 접힌 · 펼친 칸 폭 = 350 · 414 · 342(PC 는 대결 상자 폭 · 710 은 v244 최종 실행에서 320 → 342 — 세 자리 번호 긴 칩 3개) ·
     넓은 세 화면은 세 자리 번호(101~103) · 한가운데 · 4글자 구종 칩 3개를 띠에 넣어 다 들어가는지 잰다(검토 6차) — :not 명시도 회귀(F1) ·
        단위 시험을 18 의 '3개 이하면 숨김' 상태에서: 좁히면 단추가 생기고 넓히면 숨는다(F7) · 오른끝 흐림은 끝까지 밀면 꺼진다
     R4 + 44px 누르는 자리(단추 아래 +12 · 왼쪽 −11 · 상자 오른쪽 위 모서리)가 중계 상자에 안 잘린다
     R6 + PC: 떠오르는 글자와 겹치는 이름표 칩만 비운다
     R8 + 성적 줄 높이 · 줄 사이 · 안쪽 여백이 타자 차례와 같고, 대결 상자 폭(±2)도 같다. 높이(±1) · 줄 수는 '같은 글자'로 — 타자 차례 상자 내용을
        투수 차례 상자에 잠깐 넣고 재서 비교한다(이름 길이로 줄이 갈리는 정상 화면은 빼고 투수 차례 CSS 차이만 본다 · v244 최종 실행 5)
     R10 + 반대 방향: 몸이 분명히 보이는 야수(가림막 · 화면 끝 · 메뉴 곁 제외)는 이름표가 있다 · 표본 ≥ 3 ·
        (폰 단위) 점수판에 걸친 칩은 밀어내서 그리고(몸이 아래) · 몸 가운데가 점수판 밑이면 안 그린다
     R12 + 아이들로 가는 트윈 도중 실제 창 크기 변경(폭 −30) → 트윈이 끝나면 새 크기의 아이들
     L1 작전 선택창에 못 간 화면(짧은 폰 제외)은 표본 0 이라 합계에서 뺀다 · L4 회전 뒤 사라지거나 생긴 상자도 달라진 칸이다
     음성 대조: 기대 밖 FAIL 도 '⚠ 기대 밖 실패' 로 찍는다 · 사유 토큰은 실패 줄에만 나오는 낱말로 바꿨다(F8)
  v244 — 변경분 반박 검토(워크플로 · 같은 날) 반영
     R2 + 띠를 끝까지 밀어 둔 채 목록을 다시 그리면 맨 앞(가장 최근 칩)으로 돌아온다(ui-1)
     R10 + (폰 단위) 칩 전체가 화면 위로 나간 선수는 점수판에 걸쳐도 안 그린다(ui-2)
     R12 + 아이들 트윈 중 실제 창 크기 변경 — 트윈 시작점도 캔버스 폭 비율로 옮겨졌다(ui-3 · 고정점이 옛 자리로 튀지 않게)
     L8 가로 폰 1루 피하기(F23) 상수 = 실제 투구 · 노림 상자 왼끝(±2 · ui-4)

음성 대조(V243_NEGCTRL=<모드>, QA 규칙 11 · verify/_negctrl.py)
  f01     18 HUD 의 키 검증을 끈다(언제나 믿음) — H3 가 울어야 한다
  f04     18 HUD 의 '공개 시점' 제한을 끈다(모든 갱신이 공개) — H2 가 울어야 한다
  pkg     18 HUD 를 받은 패키지 원본으로 바꿔 서빙한다 — H4(폴백) · H5(성적 줄 없음)가 울어야 한다
  overlap 대결 선수 상자를 타자 위로 옮긴다 — L2 가 울어야 한다
  rotate  옛 배치 함수(layoutGameColumn)를 HUD 배치로 바꾸지 않고 wide-game 도 걷지 않는다(소스 바꿔치기) — L4 가 울어야 한다
  token   HUD 소스에 'km/h' 를 넣어 읽힌 것으로 친다 — S3 가 울어야 한다
  gctrl   51 의 .gctrl 높이 고정(F17)을 뺀다 — C3 가 울어야 한다(폰)
  subbtn  51 의 교체 버튼 보정(F18)과 52 투구 반원의 교체 자리를 함께 뺀다 — 폰 R5 가 울어야 한다(2차에 다시 겨눔 — 52 가 자리를 새로 정해 51 만 빼면 결함이 없다)
  zoomctrl 20 의 상단 오버레이 목록에 '#zoom-ctrl' 을 되살린다(F19 전) — C4 가 울어야 한다(폰)
  idlez   20 의 0.92 가드(F20)를 뺀다 — C5 가 울어야 한다(가로)
  reset   18 의 경기 시작 초기화(F21)에서 클래스 지우기를 뺀다 — H7 이 울어야 한다
  dock    20 의 대결 상자 옮기기(F22)를 끈다 — 짧은 폰에서 L7 이 울어야 한다(2차: 자연 상태는 덮지 않아 강제로 3루를 상자 밑에 넣어 잰다)
  shift   20 의 가로 카메라 1루 베이스 여유(F23)를 끈다 — 가로 폰에서 L2 가 울어야 한다
  narrow  51 의 좁은 폭 이력 폭 보정(F24)과 52 의 공통 이력 폭을 뺀다 — 짧은 폰에서 L1 이 울어야 한다(2차에 다시 겨눔)
  narrowt 51 의 작전 선택창 이력 폭 보정(F25)과 52 의 공통 이력 폭을 뺀다 — 짧은 폰에서 L1 이 울어야 한다(2차에 다시 겨눔)
  cntnum  21 의 B·S·O 숫자 쓰기를 끈다 — 폰 R1 이 울어야 한다
  chip    52 의 칩 높이를 뺀다(패키지 30px 줄로) — 폰 R2 가 울어야 한다
  title   52 의 반원 제목 숨기기를 뺀다 — 폰 R3 이 울어야 한다
  cwtitle 52 의 중계 제목 숨기기를 뺀다 — 폰 R4 가 울어야 한다
  pitchdial 52 의 투구 반원 '한가운데' 조각 모양(clip-path)을 뺀다 — 폰 R5 가 울어야 한다
  lbl     21 의 PC 이름표 겹 캔버스를 끈다(구장 캔버스에 그림) — PC R6 이 울어야 한다
  homefrac 21 의 PC 홈 자리 0.88 을 0.97 로 — PC R7 이 울어야 한다
  pitchpos 52 의 공통 이력 자리를 뺀다(투수 차례가 51 의 쌓기로) — 폰 R8 이 울어야 한다
"""
import sys, os, re, json, time, hashlib
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "verify"))
from _chrome import find_chrome
from _game_harness import serve, enter_game
from _negctrl import Control
from playwright.sync_api import sync_playwright

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8942
LAUNCH = ["--no-sandbox", "--ignore-gpu-blocklist", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required"]
ONLY = set(x.strip().upper() for x in os.environ.get("V243_ONLY", "").split(",") if x.strip())
OUT = os.environ.get("V243_OUT", "")
VIEWS_ONLY = set(x.strip() for x in os.environ.get("V243_VIEWS", "").split(",") if x.strip())   # 시험용: 이 화면만(L 흐름)
SHOTS = os.environ.get("V243_SHOTS", "")          # 폴더를 주면 단계마다 실제 화면을 남긴다(보고서용)
MEAS = {}
PKG = ROOT / "verify" / "v243_handoff_ui"
PKG_SHA = {"hud_patch.css": "942cdb7f4e934ae747c3", "hud_patch.js": "faf607a393e21f405008", "wide_camera_patch.js": "3ad3e30f17e5b15a6e6b"}

NEG = Control("V243", {
    "f01": "18 HUD 의 키 검증을 끈다(반이닝 경계의 묵은 키도 믿음) — H3 가 울어야 한다",
    "f04": "18 HUD 의 공개 시점 제한을 끈다(패널 잠금 갱신도 공개) — H2 가 울어야 한다",
    "pkg": "18 HUD 를 받은 패키지 원본(hud_patch.js)으로 서빙한다 — H4 · H5 가 울어야 한다",
    "overlap": "대결 선수 상자를 타자 위로 옮긴다(20 의 F22 상자 옮기기는 끈다 — 2차부터 덮인 자리를 스스로 피한다) — L2 가 울어야 한다",
    "rotate": "옛 배치 함수(layoutGameColumn)를 HUD 배치로 바꾸지 않고 wide-game 도 걷지 않는다(소스 바꿔치기) — L4 가 울어야 한다",
    "token": "HUD 소스에 'km/h' 를 넣은 것으로 읽는다 — S3 가 울어야 한다",
    "gctrl": "51 의 .gctrl 높이 고정(F17)을 뺀다 — C3 가 울어야 한다",
    "subbtn": "51 의 교체 버튼 보정(F18)과 52 투구 반원의 교체 단추 자리를 함께 뺀다(옛 left:12px 가 이긴다) — 폰 R5 가 울어야 한다(2차: 52 가 자리를 새로 정해 51 만 빼면 결함이 안 생긴다)",
    "zoomctrl": "20 의 상단 오버레이 목록에 #zoom-ctrl 을 되살린다 — C4 가 울어야 한다",
    "idlez": "20 의 아이들 배율 0.92 가드(F20)를 뺀다 — C5 가 울어야 한다",
    "reset": "18 의 경기 시작 초기화(F21)에서 클래스 지우기를 뺀다 — H7 이 울어야 한다",
    "dock": "20 의 대결 상자 옮기기(F22)를 끈다 — 짧은 폰에서 L7(강제로 3루를 상자 밑에 넣은 상태)이 울어야 한다",
    "shift": "20 의 가로 카메라 1루 베이스 여유(F23)를 끈다 — 가로 폰에서 L2 가 울어야 한다",
    "narrow": "51 의 좁은 폭 이력 폭 보정(F24)과 52 의 공통 이력 폭을 함께 뺀다 — 짧은 폰에서 L1 이 울어야 한다(2차: 52 가 모든 모드의 폭을 정한다)",
    "narrowt": "51 의 작전 선택창 이력 폭 보정(F25)과 52 의 공통 이력 폭을 함께 뺀다 — 짧은 폰에서 L1 이 울어야 한다",
    "cntnum": "21 의 B·S·O 숫자 쓰기를 끈다 — 폰 R1 이 울어야 한다",
    "chip": "52 의 칩 높이를 뺀다 — 폰 R2 가 울어야 한다",
    "title": "52 의 반원 제목 숨기기를 뺀다 — 폰 R3 이 울어야 한다",
    "cwtitle": "52 의 중계 제목 숨기기를 뺀다 — 폰 R4 가 울어야 한다",
    "pitchdial": "52 의 투구 반원 한가운데 조각 모양을 뺀다 — 폰 R5 가 울어야 한다",
    "lbl": "21 의 PC 이름표 겹 캔버스를 끈다 — PC R6 이 울어야 한다",
    "homefrac": "21 의 PC 홈 자리 0.88 을 0.97 로 — PC R7 이 울어야 한다",
    "pitchpos": "52 의 공통 이력 자리를 뺀다 — 폰 R8 이 울어야 한다",
    "clamp": "21 의 경기 창 1차 배율(R2-01)을 뺀다 — 폰 R9 가 울어야 한다",
    "histmore": "v245 재조준: 53 끝에 '띠가 안 넘치면 머리 단추 숨김'(옛 계약)을 CSS 로 붙인다(hidden 속성은 53 의 display 가 덮어 효과가 없다 — 검토 js5) — 폰 R2 가 울어야 한다",
    "lblhide": "21 의 가려진 야수 이름표 건너뛰기(D1 · D7)를 뺀다 — 폰 R10 이 울어야 한다",
    "fxlbl": "21 의 연출 중 이름표 비우기(R2-03)를 뺀다 — PC R6 이 울어야 한다",
    "pt4": "v245 재조준(검토 2차 v1): 53 과 52 의 구종 4개 2줄 배치를 함께 끈다(53 만 끄면 명시도가 더 높은 52 의 옛 2줄 규칙이 살아난다) — 폰 R11 이 울어야 한다",
    "lblz": "52 의 이름표 층 z 16 을 1 로(D2) — PC R6 이 울어야 한다",
    "strip": "52 의 칩 한 줄 띠(nowrap)를 줄바꿈으로(V1 · D3) — 폰 R2 가 울어야 한다",
    "hist710": "52 의 폭 600 이상 세로 이력 넓힘(D3)을 뺀다 — e710 R2 가 울어야 한다",
    "ctxlh": "v245: 53 끝에 투수 차례만 이름 줄간격 15px 를 붙인다(타자 차례 16) — 폰 R8 이 울어야 한다",
    "pcalign": "52 의 PC 메뉴 높이 58(D8)을 뺀다 — PC R1 이 울어야 한다",
    "hit": "52 의 펼치기 화살표 누르는 자리(D9)를 뺀다 — 폰 R4 가 울어야 한다",
    "sublock": "52 의 잠긴 교체 단추 흐리게(R2-09)를 뺀다 — 폰 R5 가 울어야 한다",
    "openw": "52 의 펼친 이력 폭(R2-06 — 패키지 290)을 뺀다(51 의 좁은 폭이 펼친 상태까지 누른다) — 폰 R2 가 울어야 한다",
    "ro": "21 의 목록 리사이즈 감시(R2-07)를 뺀다 — 폰 R2 가 울어야 한다(v245: 넓혀도 흐림이 남는다)",
    "refit": "21 의 재맞춤 트윈 가드(R2-08)를 뺀다 — 폰 R12 가 울어야 한다",
    "histwide": "v244: 접힌 이력 145 규칙을 다시 미디어 밖으로 꺼낸다(:not 명시도로 넓은 화면 350 · 414 를 이긴 회귀) — 가로 폰 R2 가 울어야 한다",
    "ctxpad": "v245: 53 끝에 폭 700 이상 투수 차례만 대결 상자 안쪽 여백 6px 9px 를 붙인다(타자 차례 0) — 가로 폰 R8 이 울어야 한다",
    "statlh": "v245: 53 끝에 투수 차례만 성적 줄 높이 14px 를 붙인다(타자 차례 13) — 폰 R8 이 울어야 한다",
    "ctxw": "v244(최종 실행 4) · v245 는 53 끝에: 투수 차례 대결 상자만 폭 110px 로 좁힌다 — 폰 R8 이 폭으로 울어야 한다",
    "ctxwrap": "v245: 53 끝에 투수 차례만 성적 줄 줄바꿈(white-space:normal · 폭 44px)을 붙인다 — 폭 · 줄간격은 그대로라 폰 R8 이 같은 글자 높이로 울어야 한다",
    "toolsgap": "v244: PC 메뉴 판 위끝을 80 으로 되돌린다(메뉴 단추 아래끝에 붙음) — PC R1 이 울어야 한다",
    "hit2": "v244: 펼치기 단추 누르는 자리를 옛 inset(-9 -8)으로 되돌린다(중계 상자에 잘려 39×38) — 폰 R4 가 울어야 한다",
    "ovfend": "v244: 끝까지 밀어도 오른끝 흐림을 켜 둔다 — 폰 R2 가 울어야 한다",
    "hudclamp": "v244: hiddenLabel 이 점수판 클램프를 따라 하지 않고 점수판을 자르는 가림막으로 친다 — 폰 R10 이 울어야 한다",
    "lblall": "v244: 폰 이름표를 하나도 안 그린다(과잉 숨김) — 폰 R10 이 울어야 한다",
    "floatlbl": "v244: PC 이름표 칩이 떠오르는 글자를 덮어도 그린다 — PC R6 이 울어야 한다",
    "refit2": "v244: 아이들 트윈 중 리사이즈에 끝점을 새 아이들로 안 바꾼다 — 폰 R12 가 울어야 한다",
    "overoff": "v244: 띠 넘침(over)을 늘 거짓으로 — 폰 R2 가 울어야 한다(v245: 좁혀 넘쳐도 흐림 없음)",
    "hudname": "v244: 점수판 팀 이름을 비운다 — 폰 R1 이 울어야 한다",
    "scrollkeep": "v244(검토 ui-1): 목록을 다시 그릴 때 띠 맨 앞으로 되돌리기를 뺀다 — 폰 R2 가 울어야 한다",
    "offtop": "v244(검토 ui-2): 화면 위로 나간 칩 숨기기를 뺀다 — 폰 R10 이 울어야 한다",
    "syncscale": "v244(검토 ui-3): 리사이즈 때 트윈 시작점 · 끝점 옮기기를 뺀다 — 폰 R12 가 울어야 한다",
    "f23k": "v244(검토 ui-4): F23 상수를 51 의 12 · 258 로 되돌린다 — 가로 폰 L8 이 울어야 한다",
    "hist3d": "v244(검토 6차): 710 접힌 이력 폭을 342 → 330 으로 — 세 자리 번호 긴 칩 3개가 안 들어가 e710 R2 가 울어야 한다",
    "face": "v245: 18 의 포트레이트 경로(faceSrc)를 늘 없음으로 — 폰 R13 이 울어야 한다",
    "team": "v245: 18 의 카드 팀(공격 중 타자 = 유저)을 뒤집는다 — 폰 R13 이 울어야 한다",
    "stam": "v245: 18 의 체력 막대 폭을 늘 100% 로 — 폰 R13 이 울어야 한다",
    "stamlv": "v245(검토 js4): 18 의 체력 단계 문턱을 한 칸 어긋나게(45 미만 → 45 이하) — 폰 R13 경계 시험(45 → ok)이 울어야 한다",
    "bkey": "v245: 18 의 타자 키 읽기를 옛 '이름#칸' 만으로 — AI 키 패치의 '이름#칸u카드' 를 못 읽어 폰 R13 이 울어야 한다",
    "mastery": "v245: 21 의 숙련도 배지 글자를 늘 S 로 — 폰 R5 가 울어야 한다",
    "pillring": "v245: 53 의 구종 3개 줄을 32px 내려 반원 조각에 얹는다 — 폰 R11 이 울어야 한다",
    "pillup": "v245: 53 의 구종 3개 줄을 v244 처럼 반원에서 띄운다(위 0) — 폰 R11 이 울어야 한다('더 하단으로')",
    "hudpanel": "v245: 53 의 점수판 비스듬한 판(::before · ::after)을 뺀다 — 폰 R1 이 울어야 한다",
    "basecol": "v245: 53 의 점유 베이스 노랑을 뺀다 — 폰 R1 이 울어야 한다(점유 베이스는 검사기가 잠깐 세워 잰다)",
    "headorder": "v245: 53 의 머리 단추 안 순서(order)를 글자 → 개수로 — 폰 R2 가 울어야 한다(DOM 순서만 바꾸면 order 가 덮어 죽은 대조였다 — 검토 verifier0)",
    "subcard": "v245 검토 R4: 18 의 투수 찾기를 옛 이름 비교로 — 타석 중 교체 단위 시험에서 폰 R13 이 울어야 한다",
    "aefold": "v245 검토 2차: 18 updateHistory 의 aria-expanded 동기 줄을 뺀다 — F07 자동 접힘 뒤 H9 가 울어야 한다",
    "h8": "v245 검토 2차: 01 pitcherLogKey 의 객체 번호를 0 으로(옛 '#P0' 키) — H8 이 울어야 한다",
    "livearia": "v245 검토 2차: 18 문자중계 단추의 aria 동기를 뺀다 — H10 이 울어야 한다",
    "cardrow": "v245 검토 2차: 53 의 카드 나란히 미디어를 옛 (min-width:600px) 로 — land 667×375 R13 이 울어야 한다",
    "pillmid": "v246 재조준: 53 끝에 구종 3개 가운데 알약만 14px 올린다(같은 높이 깨짐) — 폰 R11 m3 높낮이가 울어야 한다",
    "stack96": "v246: 54 의 이력 자리(--c9-stack-b)를 뺀다 — 폰 L1 이력 겹침이 울어야 한다",
    "faceflip": "v245 검토 2차: 53 끝에 얼굴 좌우 뒤집기(scaleX(-1)) — 폰 R13 이 울어야 한다",
    "facesz": "v245 검토 2차: 53 의 얼굴 background-size 150% auto → 100% 100%(찌그러뜨림) — 폰 R13 이 울어야 한다",
    "pillh": "v245 검토 2차: 53 의 구종 4개 알약 높이 27 → 20px — 폰 R11 m4 세로 잘림이 울어야 한다",
    "menupress": "v245 납품 감사: 53 의 메뉴 :active 규칙을 뺀다(그림자 filter 가 누름 밝기를 덮는 회귀) — 폰 R1 이 울어야 한다",
    "head320": "v245 납품 감사: 53 의 폭 349 이하 '전체 이력' 숨김을 끈다 — 폰 320×568 R2 가 울어야 한다",
    "headleak": "v245 재감사: 53 의 숨김 미디어를 폭 419 이하로 넓힌다(새어 나감) — 폰 390 R2 '전체 이력' 숨김이 울어야 한다",
    "kbpress": "v245 재감사: 53 의 메뉴 :focus-visible:active 규칙을 뺀다(키보드로 누를 때 어두워짐) — 폰 R1 이 울어야 한다",
    "waitchev": "v245 재감사: 53 의 숨김에서 :not(:empty) 를 뺀다(빈 개수에 '›' 하나만) — 폰 320 R2 가 울어야 한다",
    "menuflat": "v245 검토 2차: 53 의 메뉴 그림자(filter)를 끈다 — 폰 R1 이 울어야 한다",
})

FLOW_OF = {"f01": "H", "f04": "H", "pkg": "H", "overlap": "L", "rotate": "L", "token": "S", "gctrl": "L", "subbtn": "L", "zoomctrl": "L", "idlez": "L", "reset": "H", "dock": "L", "shift": "L", "narrow": "L", "narrowt": "L"}
NEG_VIEW = {"overlap": "phone", "rotate": "phone", "gctrl": "phone", "subbtn": "phone", "zoomctrl": "phone", "idlez": "land", "dock": "short", "shift": "land", "narrow": "short", "narrowt": "short"}
if NEG.is_("f01"): NEG.expects("H3")
if NEG.is_("f04"): NEG.expects("H2")
if NEG.is_("pkg"): NEG.expects("H4", "H5")
if NEG.is_("overlap"): NEG.expects("L2&&@ctx")   # v244 검토 6차: 대결 상자가 덮었을 때만 발화(상태에 못 가 사유 [] 로 운 L2 는 세지 않는다)
if NEG.is_("rotate"): NEG.expects("L4")
if NEG.is_("token"): NEG.expects("S3")
if NEG.is_("gctrl"): NEG.expects("C3")
if NEG.is_("subbtn"): NEG.expects("R5 phone")
if NEG.is_("zoomctrl"): NEG.expects("C4")
if NEG.is_("idlez"): NEG.expects("C5")
if NEG.is_("reset"): NEG.expects("H7")
if NEG.is_("dock"): NEG.expects("L7 short")
if NEG.is_("shift"): NEG.expects("L2 land")   # 은퇴(2차 검토 A3): 2차 반원 왼끝 616 · 밀기 없을 때 1루 580 — 결함이 드러날 수 없다(43 이 맞다)
if NEG.is_("narrow"): NEG.expects("L1 short 공격")
if NEG.is_("narrowt"): NEG.expects("L1 short 작전")
_R_NEG = {"cntnum": ("R1", "phone", "BSO"), "chip": ("R2", "phone", "칩 높이"), "title": ("R3", "phone", "제목 글자가 보인다"), "cwtitle": ("R4", "phone", "제목 글자가 보인다"),
          "pitchdial": ("R5", "phone", "자리 → ptc:"), "lbl": ("R6", "pc", ""), "homefrac": ("R7", "pc", "홈 자리 벗어남"), "pitchpos": ("R8", "phone", "이력 공격"),
          "clamp": ("R9", "phone", "끌어당김"), "histmore": ("R2", "phone", "머리 단추가 숨는다"), "lblhide": ("R10", "phone", "가려진 야수 그려짐"), "fxlbl": ("R6", "pc", "연출"),
          "pt4": ("R11", "phone", "2줄이 아니다"), "lblz": ("R6", "pc", "어둡게 하는 층"), "strip": ("R2", "phone", "한 줄 아님"), "hist710": ("R2", "e710", "칩이 덜 보임"),
          "ctxlh": ("R8", "phone", "줄간격"), "pcalign": ("R1", "pc", "메뉴 아래끝"), "hit": ("R4", "phone", "누르는 자리"), "sublock": ("R5", "phone", "잠긴"),
          "openw": ("R2", "phone", "펼친 폭"), "ro": ("R2", "phone", "넓혀도 흐림"), "refit": ("R12", "phone", "리사이즈가 트윈을 끊음"),
          "histwide": ("R2", "land", "이력 칸 폭"), "ctxpad": ("R8", "land", "안쪽 여백"), "statlh": ("R8", "phone", "성적 줄"), "toolsgap": ("R1", "pc", "메뉴 판 간격"),
          "hit2": ("R4", "phone", "44px"), "ovfend": ("R2", "phone", "끝까지 밀어도 흐림"), "hudclamp": ("R10", "phone", "점수판 아래 칩"), "lblall": ("R10", "phone", "보이는 야수 안 그려짐"),
          "floatlbl": ("R6", "pc", "떠오르는 글자"), "refit2": ("R12", "phone", "새 아이들 아님"), "overoff": ("R2", "phone", "리사이즈로 넘쳐도"),
          "hudname": ("R1", "phone", "팀 이름 빈칸"), "scrollkeep": ("R2", "phone", "새 칩 가려짐"), "offtop": ("R10", "phone", "화면 위로 나간 칩"),
          "syncscale": ("R12", "phone", "시작점이 옛 크기"), "hist3d": ("R2", "e710", "세 자리 번호"), "ctxw": ("R8", "phone", "대결 상자 공격"), "ctxwrap": ("R8", "phone", "대결 상자 높이(같은 글자)"),
          "face": ("R13", "phone", "≠ 카드 원화"), "team": ("R13", "phone", "≠ user(공격"), "stam": ("R13", "phone", "체력 막대(30)"), "stamlv": ("R13", "phone", "체력 단계 경계"),
          "bkey": ("R13", "phone", "타자 성적 빈칸"), "mastery": ("R5", "phone", "≠ 엔진"), "pillring": ("R11", "phone", "반원 조각 겹침"), "pillup": ("R11", "phone", "반원에서 뜸"),
          "hudpanel": ("R1", "phone", "비스듬한 점수판 판 없음"), "basecol": ("R1", "phone", "점유로 세운 칸 색"), "headorder": ("R2", "phone", "개수 → 글자"),
          "subcard": ("R13", "phone", "타석 중 교체"), "cardrow": ("R13", "land", "가로 600~699 나란히"), "pillmid": ("R11", "phone", "m3 높낮이"), "stack96": ("L1", "phone", "×이력"),
          "faceflip": ("R13", "phone", "변형(뒤집기"), "facesz": ("R13", "phone", "비율 깨짐"), "pillh": ("R11", "phone", "m4 세로 잘림"), "menuflat": ("R1", "phone", "메뉴 판 · 그림자"),
          "menupress": ("R1", "phone", "누름 밝기"), "head320": ("R2", "phone", "320 머리 단추 잘림"),
          "headleak": ("R2", "phone", "'전체 이력' 숨김(폭"), "kbpress": ("R1", "phone", "키보드 누름 밝기"), "waitchev": ("R2", "phone", "빈 개수인데 '전체 이력' 숨김")}
for _m, (_k, _v, _why) in _R_NEG.items():
    FLOW_OF[_m] = "L"; NEG_VIEW[_m] = _v
    if NEG.is_(_m): NEG.expects(f"{_k} {_v}" + (f"&&{_why}" if _why else ""))
if NEG.is_("subbtn"): NEG.expect = ["R5 phone&&구석"]
FLOW_OF["f23k"] = "L"; NEG_VIEW["f23k"] = "land"
# v245 검토 2차 — H 흐름 대조
for _m, _x in (("aefold", "H9&&접힌 뒤"), ("h8", "H8&&'pd': False"), ("livearia", "H10&&문자중계 단추")):
    FLOW_OF[_m] = "H"
    if NEG.is_(_m): NEG.expects(_x)
if NEG.is_("f23k"): NEG.expects("L8 land&&반원 상자 자리")
# 소스 바꿔치기(라우트) — 18 HUD 의 보정 한 줄을 원래 동작으로 되돌린다. 없으면 대조가 낡은 것(43).
REWRITE = {
    "f01": [("src/18-v243-hud.js", "return trk.ok?{p,b,offense:side}:null;", "return {p,b,offense:side};")],
    "f04": [("src/18-v243-hud.js", "if(reveal&&key)snap={key,offense,len:all.length};", "if(key)snap={key,offense,len:all.length};")],
    "gctrl": [("styles/51-v243-hud-fix.css", "html #s-game.c9-ui[class] .gctrl{height:324px!important}", "")],
    "subbtn": [("styles/51-v243-hud-fix.css", "html #s-game.c9-ui #tactic-panel.docked #tactic-sub-btn,html #s-game.c9-ui #tactic-panel #tactic-sub-btn{left:auto!important}", ""),
               ("styles/52-v243-r2.css", 'html #s-game.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-sub-btn{right:0!important;left:auto!important}', "")],
    "zoomctrl": [("src/20-v243-hud-fix.js", "for (const sel of ['#game-hud', '.sb'])", "for (const sel of ['#game-hud', '.sb', '#zoom-ctrl'])")],
    "idlez": [("src/20-v243-hud-fix.js", "if (z > 0.92 && z < 1.08) z = 0.92;", "")],
    "rotate": [("src/18-v243-hud.js", "layoutGameColumn=layout;", ""),
               ("src/18-v243-hud.js", "if(sg.classList.contains('wide-game'))sg.classList.remove('wide-game');", "")],
    "reset": [("src/18-v243-hud.js", "sg.classList.remove('c9-menu-open','c9-history-open','c9-commentary-open');", "")],
    "dock": [("src/20-v243-hud-fix.js", "if(hit !== docked) sg.classList.toggle('c9-ctx-dock', hit);", "")],
    "overlap": [("src/20-v243-hud-fix.js", "if(hit !== docked) sg.classList.toggle('c9-ctx-dock', hit);", "")],   # v244 최종: F22 가 옮긴 상자를 스스로 피해 L2 가 침묵했다
    "shift": [("src/20-v243-hud-fix.js", "if (b1 <= limit) return f.tx;", "return f.tx;")],
    "narrow": [("styles/51-v243-hud-fix.css", ' html #s-game.c9-ui[data-c9-mode="fan"] #c9-history{width:min(145px, calc(100vw - 240px))!important}', ""),
               ("styles/52-v243-r2.css", 'html body #s-game.c9-ui[data-c9-mode]:not(.c9-history-open) #c9-history{width:min(145px', 'html body #s-game.c9-ui[data-c9-mode]:not(.c9-history-open):not([data-c9-mode="fan"]) #c9-history{width:min(145px')],
    "narrowt": [("styles/51-v243-hud-fix.css", ' html #s-game.c9-ui[data-c9-mode="tactic"] #c9-history{width:min(145px, calc(100vw - 240px))!important}', ""),
               ("styles/52-v243-r2.css", 'html body #s-game.c9-ui[data-c9-mode]:not(.c9-history-open) #c9-history{width:min(145px', 'html body #s-game.c9-ui[data-c9-mode]:not(.c9-history-open):not([data-c9-mode="tactic"]) #c9-history{width:min(145px')],
    "cntnum": [("src/21-v243-r2.js", "if(n.textContent !== v) n.textContent = v;", "")],
    "chip": [("styles/52-v243-r2.css", "height:20px!important;min-height:20px!important;box-sizing", "box-sizing")],
    "title": [("styles/52-v243-r2.css", 'html #s-game.c9-ui[data-c9-mode="fan"] #tactic-head,html #s-game.c9-ui[data-c9-mode="pitch"] #tactic-head{display:none!important}', "")],
    "cwtitle": [("styles/52-v243-r2.css", "html #s-game.c9-ui #c9-live-label>span{display:none!important}", "")],
    "pitchdial": [("styles/52-v243-r2.css", "{clip-path:path('M 54 35.5 A 105 105 0 0 1 156 35.5 L 127.9 87 A 47 47 0 0 0 82.1 87 Z')!important;justify-content", "{justify-content")],
    "lbl": [("src/21-v243-r2.js", "const k = cv.clientWidth / cvW, ov = lblOn();", "const k = cv.clientWidth / cvW, ov = false;")],
    "homefrac": [("src/21-v243-r2.js", "PC_HOME_FRAC = 0.88;", "PC_HOME_FRAC = 0.97;")],
    "pitchpos": [("styles/52-v243-r2.css", 'html body #s-game.c9-ui[data-c9-mode] #c9-history{left:12px!important;right:auto!important;bottom:76px!important}', ""),
                 ("styles/54-v246-hud.css", "html body #s-game.c9-ui.c9-ui[data-c9-mode] #c9-history{bottom:var(--c9-stack-b)!important}", "")],   # v246: 54 도 모든 모드 자리를 준다
    "stack96": [("styles/54-v246-hud.css", "html body #s-game.c9-ui.c9-ui[data-c9-mode] #c9-history{bottom:var(--c9-stack-b)!important}", "")],
    "clamp": [("src/21-v243-r2.js", "idleZoom = idle20; camIdlePoint = point20;", "")],
    "histmore": [("styles/53-v245-hud.css", 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns .mlog-info{top:68px!important;right:0!important}', 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns .mlog-info{top:68px!important;right:0!important}\nhtml body #s-game.c9-ui.c9-ui.c9-ui #c9-history:not(:has(.c9-ovf)) .c9-history-head{display:none!important}')],
    "lblhide": [("src/21-v243-r2.js", "if(hiddenLabel(bx * k, hw, top, bot, (by + bfy) * 0.5 * k, (screenDy || 0) < 0)) return;", "")],
    "fxlbl": [("src/21-v243-r2.js", "if(fxOn){", "if(false){")],
    "pt4_old": [("styles/52-v243-r2.css", ':has(>.ptk:nth-child(4)){top:-32px!important;height:60px!important;grid-auto-flow:row!important;grid-template-columns:1fr 1fr!important;grid-auto-rows:28px!important}', ':has(>.ptk:nth-child(99)){top:-32px}')],
    "lblz": [("styles/52-v243-r2.css", "pointer-events:none;z-index:16;", "pointer-events:none;z-index:1;")],
    "strip": [("styles/52-v243-r2.css", "flex-direction:row!important;flex-wrap:nowrap!important;align-content:flex-start!important;gap:3px!important;max-height:20px!important;", "flex-direction:row!important;flex-wrap:wrap!important;align-content:flex-start!important;gap:3px!important;max-height:20px!important;")],
    "hist710": [("styles/52-v243-r2.css", "@media (min-width:600px) and (max-aspect-ratio:6/5){", "@media (min-width:99999px){")],
    "ctxlh_old": [("styles/52-v243-r2.css", 'html body #s-game.c9-ui[data-c9-mode="pitch"] #c9-context{padding:6px 3px!important}', 'html body #s-game.c9-ui[data-c9-mode="pitch"] #c9-context{padding:6px 3px!important}\nhtml body #s-game.c9-ui[data-c9-mode="pitch"] #c9-matchup .c9-player-name{min-height:15px!important;line-height:15px!important}')],
    "pcalign": [("styles/52-v243-r2.css", " html #s-game.c9-ui #c9-menu-toggle{height:58px!important}", "")],
    "hit": [("styles/52-v243-r2.css", "html #s-game.c9-ui #c9-live-label button::after{content:'';position:absolute;inset:-3px -3px -15px -13px}", "")],
    "sublock": [("styles/52-v243-r2.css", 'html #s-game.c9-ui[data-c9-mode="pitch"] #tactic-panel.locked #tactic-sub-btn{opacity:.48!important}', "")],
    "openw": [("styles/52-v243-r2.css", ' html body #s-game.c9-ui.c9-history-open[data-c9-mode] #c9-history{width:min(290px, calc(100vw - 24px))!important}', "")],
    "ro": [("src/21-v243-r2.js", "if(typeof ResizeObserver === 'function') new ResizeObserver(() => { if(!roQ) roQ = requestAnimationFrame(() => { roQ = 0; chipify(false); }); }).observe(list);", "")],
    "refit": [("src/21-v243-r2.js", "if(_camIdleOn && !(_cdur > 0)){", "if(_camIdleOn){")],
    "histwide": [("styles/52-v243-r2.css", "@media (max-width:699px),(max-aspect-ratio:6/5){\n", "html body #s-game.c9-ui[data-c9-mode]:not(.c9-history-open) #c9-history{width:min(145px, calc(100vw - 240px))!important}\n@media (max-width:699px),(max-aspect-ratio:6/5){\n")],
    "ctxpad_old": [("styles/52-v243-r2.css", '@media (min-width:700px){html body #s-game.c9-ui[data-c9-mode="pitch"] #c9-context{padding:6px 9px!important}}', "")],
    "statlh_old": [("styles/52-v243-r2.css", '#c9-matchup span.c9-player-stat{line-height:14px}', '#c9-matchup span.c9-player-stat{line-height:13px}')],
    "ctxwrap_old": [("styles/52-v243-r2.css", 'html body #s-game.c9-ui[data-c9-mode="pitch"] #c9-context{padding:6px 3px!important}', 'html body #s-game.c9-ui[data-c9-mode="pitch"] #c9-context{padding:6px 3px!important}\nhtml body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #c9-matchup .c9-player-row{flex-wrap:nowrap!important}\nhtml body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #c9-matchup span.c9-player-stat{flex:0 1 auto!important}')],
    "ctxw_old": [("styles/52-v243-r2.css", 'html body #s-game.c9-ui[data-c9-mode="pitch"] #c9-context{padding:6px 3px!important}', 'html body #s-game.c9-ui[data-c9-mode="pitch"] #c9-context{padding:6px 3px!important}\nhtml body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #c9-context{width:110px!important;max-width:110px!important}')],
    "toolsgap": [("styles/52-v243-r2.css", " html #s-game.c9-ui #c9-tools{top:86px!important}", " html #s-game.c9-ui #c9-tools{top:80px!important}")],
    "hit2": [("styles/52-v243-r2.css", "position:absolute;inset:-3px -3px -15px -13px}", "position:absolute;inset:-9px -8px -9px -8px}")],
    "ovfend": [("src/21-v243-r2.js", "list.classList.toggle('c9-ovf', over && !open && list.scrollLeft + list.clientWidth < list.scrollWidth - 1);", "list.classList.toggle('c9-ovf', over && !open);")],
    "hudclamp": [("src/21-v243-r2.js", "for(const o of (F.clamp || [])){ if(R <= o.l || L >= o.r || top >= o.b) continue; const d = o.b - top + 3; top += d; bot += d; }", ""),
                 ("src/21-v243-r2.js", "for(const o of (F.cut || F.obs)){", "for(const o of F.obs){")],
    "lblall": [("src/21-v243-r2.js", "if(hiddenLabel(bx * k, hw, top, bot, (by + bfy) * 0.5 * k, (screenDy || 0) < 0)) return;", "return;")],
    "floatlbl": [("src/21-v243-r2.js", "if(fls.some(o => rx < o.r && rx + rw > o.l && ry < o.b && ry + rh > o.t)){ flt++; continue; }", "")],
    "refit2": [("src/21-v243-r2.js", "else if(idleTw && _cdur > 0){", "else if(false){")],
    "overoff": [("src/21-v243-r2.js", "const over = !!list.querySelector('.c9-history-item') && (", "const over = false && (")],
    "hudname": [("src/21-v243-r2.js", "const out = updateHudNames0.apply(this, arguments);", "const out = updateHudNames0.apply(this, []);")],
    "scrollkeep": [("src/21-v243-r2.js", "    if(fromList === true && !open && list.scrollLeft) list.scrollLeft = 0;\n", "")],
    "offtop": [("src/21-v243-r2.js", "    if(bot <= 0) return true;\n", "")],
    "syncscale": [("src/21-v243-r2.js", "_cfx0 *= r; _cfy0 *= r; _cfx1 *= r; _cfy1 *= r; _camTgtX *= r; _camTgtY *= r;", "")],
    "f23k": [("src/20-v243-hud-fix.js", "geo = { r: isFinite(r) ? r : 12, w: 210 * (isFinite(k) && k > 0 ? k : 1) };", "geo = { r: 12, w: 258 };")],   # v246: 상수 → panelGeo() — 검사기(L8)가 읽는 window.__c9F23 도 panelGeo 를 거치므로 그 안을 바꾼다(1차: 밀기 계산만 바꿔 침묵)
    # v245: 투수 차례 대결 상자 대조 다섯은 53 이 모든 모드의 카드를 정하므로 53 끝에 더 센 투수 차례 규칙을 붙인다(옛 52 주입은 _old 로 보관 — 53 에 진다)
    "ctxlh": [("styles/53-v245-hud.css", 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns .mlog-info{top:68px!important;right:0!important}', 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns .mlog-info{top:68px!important;right:0!important}' + "\n" + 'html body #s-game.c9-ui.c9-ui.c9-ui[data-c9-mode="pitch"] #c9-matchup .c9-player-name{min-height:15px!important;line-height:15px!important}')],
    "ctxpad": [("styles/53-v245-hud.css", 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns .mlog-info{top:68px!important;right:0!important}', 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns .mlog-info{top:68px!important;right:0!important}' + "\n" + '@media (min-width:700px){html body #s-game.c9-ui.c9-ui.c9-ui[data-c9-mode="pitch"] #c9-context{padding:6px 9px!important}}')],
    "statlh": [("styles/53-v245-hud.css", 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns .mlog-info{top:68px!important;right:0!important}', 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns .mlog-info{top:68px!important;right:0!important}' + "\n" + 'html body #s-game.c9-ui.c9-ui.c9-ui[data-c9-mode="pitch"] #c9-matchup span.c9-player-stat{line-height:14px!important}')],
    "ctxw": [("styles/53-v245-hud.css", 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns .mlog-info{top:68px!important;right:0!important}', 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns .mlog-info{top:68px!important;right:0!important}' + "\n" + 'html body #s-game.c9-ui.c9-ui.c9-ui[data-c9-mode="pitch"] #c9-context{width:110px!important;max-width:110px!important}')],
    "ctxwrap": [("styles/53-v245-hud.css", 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns .mlog-info{top:68px!important;right:0!important}', 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns .mlog-info{top:68px!important;right:0!important}' + "\n" + 'html body #s-game.c9-ui.c9-ui.c9-ui[data-c9-mode="pitch"] #c9-matchup span.c9-player-stat{white-space:normal!important;max-width:44px!important}')],
    "face": [("src/18-v243-hud.js", "function faceSrc(c){\n    if(!c)return null;", "function faceSrc(c){\n    return null;")],
    "team": [("src/18-v243-hud.js", "const bt=k&&k.offense?'user':'ai',pt=k&&k.offense?'ai':'user';", "const bt=k&&k.offense?'ai':'user',pt=k&&k.offense?'user':'ai';")],
    "stam": [("src/18-v243-hud.js", "fill.style.width=v+'%';", "fill.style.width='100%';")],
    "stamlv": [("src/18-v243-hud.js", "bar.dataset.lv=v<=22?'low':v<45?'tired':'ok';", "bar.dataset.lv=v<=22?'low':v<=45?'tired':'ok';")],
    "bkey": [("src/18-v243-hud.js", "const m=/^([\\s\\S]*)#(\\d+)(?:u\\d+)?$/.exec(key||'');", "const m=/^([\\s\\S]*)#(\\d+)$/.exec(key||'');")],
    "mastery": [("src/21-v243-r2.js", "g.textContent = t.slice(j + 1);", "g.textContent = m === 'S' ? 'D' : 'S';")],
    "pillring": [("styles/53-v245-hud.css", "left:0!important;top:22px!important;right:auto!important;bottom:auto!important;width:210px!important;height:26px", "left:0!important;top:54px!important;right:auto!important;bottom:auto!important;width:210px!important;height:26px")],
    "pillup": [("styles/53-v245-hud.css", "left:0!important;top:22px!important;right:auto!important;bottom:auto!important;width:210px!important;height:26px", "left:0!important;top:0px!important;right:auto!important;bottom:auto!important;width:210px!important;height:26px")],
    "hudpanel": [("styles/53-v245-hud.css", "#game-hud::after{content:'';display:block;", "#game-hud::after{content:none;display:block;")],
    "basecol": [("styles/53-v245-hud.css", "rect[fill=\"#ffd700\"]{fill:#ffd23c!important", "rect[fill=\"#ffd700\"]{fill:#d5dde6!important")],
    "headorder": [("styles/53-v245-hud.css", "#c9-history-count{order:0!important;", "#c9-history-count{order:2!important;")],
    "subcard": [("src/18-v243-hud.js", "    if(lastPo&&lastPo.key===key)return lastPo.obj;\n", ""), ("src/18-v243-hud.js", "    if(po&&kf(po)===key){lastPo={key,obj:po};return po;}\n", "    {const nm=String(key||'').replace(/#P[^#]*$/,'');return po&&po.name===nm?po:null;}\n")],
    "pt4": [("styles/53-v245-hud.css", ":has(>.ptk:nth-child(4)){top:0!important;height:48px!important;display:grid!important;", ":has(>.ptk:nth-child(99)){top:0!important;height:48px!important;display:grid!important;"),
            ("styles/52-v243-r2.css", ':has(>.ptk:nth-child(4)){top:-32px!important;height:60px!important;grid-auto-flow:row!important;grid-template-columns:1fr 1fr!important;grid-auto-rows:28px!important}', ':has(>.ptk:nth-child(99)){top:-32px}')],
    "aefold": [("src/18-v243-hud.js", "    $('c9-history-more').setAttribute('aria-expanded',historyExpanded?'true':'false');\n", "")],
    "h8": [("src/01-data.js", "function pitcherLogKey(p){ return p ? (p.name||'') + '#P' + mlogUid(p) : ''; }", "function pitcherLogKey(p){ return p ? (p.name||'') + '#P0' : ''; }")],
    "livearia": [("src/18-v243-hud.js", "lb.setAttribute('aria-expanded',open?'true':'false');lb.setAttribute('aria-label',open?'문자중계 접기':'문자중계 펼치기');}   /* v245 검토 2차 R6 */", "}")],
    "cardrow": [("styles/53-v245-hud.css", "@media (min-width:600px) and (max-aspect-ratio:6/5),(min-width:700px){", "@media (min-width:600px){")],
    "pillmid": [("styles/53-v245-hud.css", 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns .mlog-info{top:68px!important;right:0!important}', 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns#tactic-btns>div>div:nth-child(2) .ptk:nth-child(2){transform:translateY(-14px)!important}\nhtml body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns .mlog-info{top:68px!important;right:0!important}')],   # v246: 같은 높이 — 하나만 뜨면 높낮이
    "faceflip": [("styles/53-v245-hud.css", 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns .mlog-info{top:68px!important;right:0!important}', 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns .mlog-info{top:68px!important;right:0!important}\nhtml body #s-game.c9-ui.c9-ui.c9-ui #c9-matchup .c9-face{transform:scaleX(-1)!important}')],
    "facesz": [("styles/53-v245-hud.css", "background-size:auto 130%!important", "background-size:100% 100%!important")],
    "pillh": [("styles/53-v245-hud.css", ":has(>.ptk:nth-child(4)) .ptk{width:100%!important;height:23px!important;", ":has(>.ptk:nth-child(4)) .ptk{width:100%!important;height:10px!important;")],
    "menupress": [("styles/53-v245-hud.css", "html body #s-game.c9-ui.c9-ui #c9-menu-toggle:not(:disabled):active{filter:drop-shadow(0 3px 5px rgba(0,0,0,.5)) brightness(1.1)!important}", "")],
    "head320": [("styles/53-v245-hud.css", "+#c9-history-title .c9-ht-w{display:none!important}", "+#c9-history-title .c9-ht-w{display:inline!important}")],
    "headleak": [("styles/53-v245-hud.css", "@media (max-width:349px){", "@media (max-width:419px){")],
    "kbpress": [("styles/53-v245-hud.css", "html body #s-game.c9-ui.c9-ui #c9-menu-toggle:focus-visible:active{filter:drop-shadow(0 3px 5px rgba(0,0,0,.5)) brightness(1.35)!important}", "")],
    "waitchev": [("styles/53-v245-hud.css", "#c9-history-count:not(:empty)+#c9-history-title .c9-ht-w", "#c9-history-count+#c9-history-title .c9-ht-w")],
    "menuflat": [("styles/53-v245-hud.css", "background:none!important;isolation:isolate!important;filter:drop-shadow(0 3px 5px rgba(0,0,0,.5))!important}", "background:none!important;isolation:isolate!important;filter:none!important}")],
    "hist3d": [("styles/52-v243-r2.css", " html body #s-game.c9-ui[data-c9-mode]:not(.c9-history-open) #c9-history{width:min(342px, calc(100vw - 250px))!important}", " html body #s-game.c9-ui[data-c9-mode]:not(.c9-history-open) #c9-history{width:min(330px, calc(100vw - 250px))!important}")],
}

results = []
def ck(key, name, ok, det=""):
    results.append((key, name, bool(ok), det)); print(f"  {'✅' if ok else '❌'} {key} {name}" + (f" — {det}" if det else ""), flush=True)
def want_flow(f):
    if NEG.on: return FLOW_OF.get(NEG.m) == f
    return not ONLY or f in ONLY
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:20]

# ───────────────────────── S · 파일 ─────────────────────────
FORBID = ["km/h", "우투", "좌투", "구째", "이 타석"]
def flow_static():
    print("\n[S] 파일")
    ok1 = all(sha(PKG / n) == h for n, h in PKG_SHA.items())
    same_css = (ROOT / "styles/50-v243-hud.css").read_bytes() == (PKG / "hud_patch.css").read_bytes()
    same_cam = (ROOT / "src/19-v243-camera.js").read_bytes() == (PKG / "wide_camera_patch.js").read_bytes()
    hud = (ROOT / "src/18-v243-hud.js").read_text(encoding="utf-8"); pkg_hud = (PKG / "hud_patch.js").read_text(encoding="utf-8")
    first_kept = hud.splitlines()[0] == pkg_hud.splitlines()[0]
    nfix = len(re.findall(r"v243 보정 F\d\d", hud))
    ck("S1", f"패키지 그대로 — 보관 원본 sha · 50 CSS = hud_patch.css · 19 = wide_camera_patch.js · 18 = 원본 + 'v243 보정' 표시 {nfix}곳",
       ok1 and same_css and same_cam and first_kept and nfix >= 8, f"원본sha={ok1} css={same_css} cam={same_cam} 첫줄={first_kept}")
    html = (ROOT / "game.html").read_text(encoding="utf-8")
    links = re.findall(r'<link rel="stylesheet" href="(styles/[^"]+)">', html)
    m = re.search(r'<script src="src/17-faceoff-fx\.js"></script>\s*<script src="src/18-v243-hud\.js"></script>\s*<script src="src/19-v243-camera\.js"></script>\s*<script src="src/20-v243-hud-fix\.js"></script>\s*<script src="src/21-v243-r2\.js"></script>\s*<script src="src/22-v246-hud\.js"></script>', html)
    ck("S2", "배선 — 마지막 CSS 50 → 51 → 52 → 53(v245) → 54(v246) · 스크립트 17 → 18 → 19 → 20 → 21 → 22 연속",
       links[-5:] == ["styles/50-v243-hud.css", "styles/51-v243-hud-fix.css", "styles/52-v243-r2.css", "styles/53-v245-hud.css", "styles/54-v246-hud.css"] and bool(m), f"마지막 CSS={links[-5:]}")
    bad = []
    for f in ["src/18-v243-hud.js", "src/19-v243-camera.js", "src/20-v243-hud-fix.js", "src/21-v243-r2.js", "styles/50-v243-hud.css", "styles/51-v243-hud-fix.css", "styles/52-v243-r2.css", "styles/53-v245-hud.css", "src/22-v246-hud.js", "styles/54-v246-hud.css"]:
        t = (ROOT / f).read_text(encoding="utf-8")
        t = re.sub(r"/\*.*?\*/", "", t, flags=re.S)                    # 주석은 화면에 안 나온다
        t = "\n".join(l for l in t.splitlines() if not l.strip().startswith("//"))
        if NEG.is_("token") and f.endswith("18-v243-hud.js"): t += "\n'km/h'"
        for w in FORBID:
            if w in t: bad.append((f, w))
    ck("S3", "금지 표시 — HUD 소스(주석 제외)에 km/h · 우투 · 좌투 · 구째 · 이 타석 없음", not bad, str(bad[:4]))

# ───────────────────────── 공용 ─────────────────────────
def open_page(br, vw, vh, dsf, page="game.html", mobile=True):
    ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf, has_touch=mobile, is_mobile=mobile)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    if NEG.on and page == "game.html":
        if NEG.m in REWRITE:
            per = {}
            for f, a, b in REWRITE[NEG.m]: per.setdefault(f, []).append((a, b))
            for f, pairs in per.items():   # 한 파일의 여러 바꿔치기는 한 처리기에서(Playwright 는 같은 경로의 마지막 처리기만 부른다)
                def _rw(route, request=None, *, pairs=pairs):   # Playwright 가 (route, request) 로 부른다 — 키워드 전용(34차 음성 대조 고장 수리)
                    r = route.fetch(); body = r.text()
                    for a, b in pairs:
                        if a in body: body = body.replace(a, b)
                        else: NEG.stale.append("잘라낼 계약 문자열이 소스에 없다: " + a[:60])
                    hd = {k: v for k, v in r.headers.items() if k.lower() not in ("content-length", "content-encoding")}
                    route.fulfill(status=r.status, headers=hd, body=body)
                pg.route("**/" + f, _rw)
        if NEG.is_("pkg"):
            orig = (PKG / "hud_patch.js").read_text(encoding="utf-8")
            pg.route("**/src/18-v243-hud.js", lambda route: route.fulfill(status=200, content_type="application/javascript; charset=utf-8", body=orig))
    pg.goto(f"http://127.0.0.1:{PORT}/{page}", wait_until="load", timeout=300000); pg.wait_for_timeout(1200)
    pg.evaluate("()=>{try{TapGate.disable();}catch(e){} G._openingStarted=true; goScreen('lobby');}"); pg.wait_for_timeout(300)
    return ctx, pg, errs

def shot(pg, name):
    if SHOTS and not NEG.on:
        Path(SHOTS).mkdir(parents=True, exist_ok=True); pg.screenshot(path=str(Path(SHOTS) / f"{name}.png"))

def into_game(pg):
    pg.evaluate("()=>{ G.player.tickets = 9; }")
    ok = enter_game(pg, 120000)
    if ok:
        pg.wait_for_function("()=>document.getElementById('s-game').classList.contains('c9-ui')", timeout=20000)
        pg.evaluate("()=>{ if(G.autoTactic) toggleAutoTactic(); setSpeed(1); }")
    return ok

WAIT_MODE = """(want)=>{ const p = document.getElementById('tactic-panel'); const sg = document.getElementById('s-game');
  if(!p || p.classList.contains('hidden') || p.classList.contains('locked')) return 'wait';
  const m = sg.dataset.c9Mode || '';
  if(m === want){
    const ok = want === 'fan' ? document.querySelectorAll('#tactic-btns .pg').length >= 4 : want === 'pitch' ? !!document.querySelector('#tactic-btns .ptc')
      : want === 'tactic' ? !!document.querySelector('#tactic-btns .tactic-btn[data-v]') : true;
    return ok ? 'ok' : 'wait';
  }
  if(m === 'tactic'){ const b = document.querySelector('#tactic-btns .tactic-btn[data-v]') || document.querySelector('#tactic-btns button'); if(b){ b.click(); return 'tactic'; } }
  if(m === 'fan' && want !== 'fan'){ const b = document.querySelector('#tactic-btns .pg[data-i="3"]'); if(b){ b.click(); return 'skipfan'; } }
  if(m === 'pitch' && want !== 'pitch'){ const k = document.querySelector('#tactic-btns .ptk'); if(k) k.click(); const c = document.querySelector('#tactic-btns .ptc'); if(c){ c.click(); return 'skippitch'; } }
  return 'mode:' + m; }"""
WAIT_DIAG_JS = r"""()=>{ const p = document.getElementById('tactic-panel'), b = document.getElementById('tactic-btns'), sg = document.getElementById('s-game');
  return { mode: sg.dataset.c9Mode || '', panel: p ? p.className : null, btns: b ? [...b.querySelectorAll('button')].slice(0, 8).map(x => (x.className || '') + ':' + (x.textContent || '').trim().slice(0, 8) + (x.disabled ? ':dis' : '')) : null,
    title: (document.querySelector('#tactic-panel h3, #tactic-panel .tp-title') || {}).textContent || null, speed: window.G ? G.speed : null, inn: window.G ? [G.inning, G.half] : null }; }"""
def wait_mode(pg, want, timeout=90):
    # v245 재감사 게이트 5: 시간이 다 되면 마지막 판정 · 작전창 상태를 남긴다(PC 수비 미도달 진단)
    t1 = time.time(); last = None; seen = {}
    while time.time() - t1 < timeout:
        last = pg.evaluate(WAIT_MODE, want)
        if last == "ok": return True
        seen[last] = seen.get(last, 0) + 1
        pg.wait_for_timeout(150)
    try: d = pg.evaluate(WAIT_DIAG_JS)
    except Exception as ex: d = {"err": repr(ex)[:120]}
    d.update(want=want, last=last, seen=seen, timeout=timeout); MEAS.setdefault("WAIT_TIMEOUT", []).append(d)
    print(f"    [대기 시간 초과] {want} {timeout}s — 마지막 {last} · {d}"[:600])
    return False

# 부채꼴 조각의 보이는 자리(패치 CSS 의 글자 자리) — 버튼 상자 기준, 210px 폭 기준 좌표
PG_PT = {"0": (34, 100), "1": (105, 62), "2": (176, 100), "3": (105, 128)}
def tap_pg(pg, i):
    # 34차: 부채꼴이 '떴다' 고 본 직후 작전창이 바뀌면 감싸개가 잠깐 없다 — 다시 기다려 3번까지
    for _try in range(3):
        pt = pg.evaluate("""(a)=>{ const [i, ox, oy] = a; const wrap = document.querySelector('#tactic-btns > div'); if(!wrap) return null; const r = wrap.getBoundingClientRect();
      const sc = r.width / 210; const x = r.left + ox * sc, y = r.top + oy * sc; const hit = document.elementFromPoint(x, y); const b = hit && hit.closest('.pg');
      return { x, y, hit: b ? b.dataset.i : null }; }""", [i, *PG_PT[i]])
        if pt is not None: break
        wait_mode(pg, "fan", 40); pg.wait_for_timeout(300)
    if pt is None: raise RuntimeError(f"노림 조각 {i} — 부채꼴 감싸개가 3번 다 없었다")
    if pt["hit"] != i: raise RuntimeError(f"노림 조각 {i} 를 누를 자리가 다른 요소에 덮였다({pt['hit']})")
    pg.mouse.click(pt["x"], pt["y"])

# 현재 화면의 HUD 상자 · 장면 점(CSS px)
GEOM = r"""()=>{
  const R = e => { if(!e) return null; const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
    return (cs.display !== 'none' && cs.visibility !== 'hidden' && +cs.opacity > 0.01 && r.width > 0 && r.height > 0) ? {x:r.left, y:r.top, w:r.width, h:r.height} : null; };
  const sg = document.getElementById('s-game'), tp = document.getElementById('tactic-panel');
  const boxes = { hud: R(document.getElementById('game-hud')), menu: R(document.getElementById('c9-menu-toggle')),
    ctx: document.getElementById('c9-matchup').childElementCount ? R(document.getElementById('c9-context')) : null,
    tp: tp.classList.contains('hidden') ? null : R(tp), cw: R(document.getElementById('cw-wrap')) };
  // 2차: 칩은 한 줄 띠(가로 넘침은 목록이 잘라 안 보인다) — 목록 안 요소는 목록 상자로 잘라서 잰다
  const lst = R(document.getElementById('c9-history-list'));
  const clip = (b, inList) => { if(!b || !inList || !lst) return b; const x0 = Math.max(b.x, lst.x), y0 = Math.max(b.y, lst.y), x1 = Math.min(b.x + b.w, lst.x + lst.w), y1 = Math.min(b.y + b.h, lst.y + lst.h);
    return (x1 - x0 > 0.5 && y1 - y0 > 0.5) ? {x:x0, y:y0, w:x1 - x0, h:y1 - y0} : null; };
  const hist = [...document.querySelectorAll('#c9-history-title,#c9-history-count,.c9-history-empty,.c9-history-item,#c9-history-more')]
    .map(e => clip(R(e), !!e.closest('#c9-history-list') && !sg.classList.contains('c9-history-open'))).filter(Boolean);
  const V = (typeof _lblView !== 'undefined' && _lblView) || {z:1,fx:0,fy:0,px:0,py:0}; const c = document.getElementById('field-canvas'); const cr = c.getBoundingClientRect();
  const kx = cr.width / c.width, ky = cr.height / c.height;
  const P = a => [cr.left + (V.fx + V.z*(TX(a.x) - V.fx) + V.px)*kx, cr.top + (V.fy + V.z*(TY(a.y) - V.fy) + V.py)*ky];
  const spr = {}; if(SC.batter && SC.batter.vis !== false) spr.batter = P(SC.batter);
  for(const [k, a] of Object.entries(SC.fielders || {})) if(a && a.vis !== false) spr[k] = P(a);
  const marks = { plate: P(PLATE), base1: P(BASEPT[1]), base2: P(BASEPT[2]), base3: P(BASEPT[3]) };
  return { boxes, hist, spr, marks, vw: innerWidth, vh: innerHeight, mode: sg.dataset.c9Mode || '', wide: sg.classList.contains('wide-game'),
    canvas: R(c), fwH: (sg.querySelector('.field-w') || {style:{}}).style.height, cwPad: document.getElementById('cw-wrap').style.paddingBottom,
    zoomLv: (document.getElementById('zoom-lv') || {}).textContent, idle: typeof idleZoom === 'function' ? +idleZoom().toFixed(3) : null,
    camActive: window.__c9WideCamera ? !!window.__c9WideCamera.active() : null,
    bg: typeof bgScale !== 'undefined' ? bgScale : null, gh: (document.querySelector('#s-game .gctrl') || {getBoundingClientRect: () => ({height: -1})}).getBoundingClientRect().height,
    sub: R(document.getElementById('tactic-sub-btn')), dock: sg.classList.contains('c9-ctx-dock') };
}"""
def inter(a, b):
    if not a or not b: return 0
    x = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"]); y = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
    return max(0, x) * max(0, y)
def inside(pt, b, pad=0): return b and b["x"] - pad <= pt[0] <= b["x"] + b["w"] + pad and b["y"] - pad <= pt[1] <= b["y"] + b["h"] + pad
def layout_bad(g):
    """L1 겹침 · L2 핵심 장면 가림(타자 · 투수 · 포수 · 홈플레이트 · 베이스 셋 — 명세 7절) · L3 화면 밖 — 문제 목록 셋."""
    B = dict(g["boxes"]); H = g["hist"]; o1 = []; o2 = []; o3 = []
    names = [k for k in B if B[k]]
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a = inter(B[names[i]], B[names[j]])
            if a > 4: o1.append(f"{names[i]}×{names[j]}={a:.0f}")
        for h in H:
            a = inter(B[names[i]], h)
            if a > 4: o1.append(f"{names[i]}×이력={a:.0f}")
    paint = [(k, B[k]) for k in names] + [("이력", h) for h in H]
    for nm in ("batter", "pitcher", "catcher"):
        p = g["spr"].get(nm)
        if not p: continue
        for pt in (p, [p[0], p[1] - 20]):
            for k, b in paint:
                if inside(pt, b): o2.append(f"{nm}@{k}")
    # 베이스는 주자가 서는 자리 — 베이스 점과 그 위 16px(주자의 발 · 다리)
    for nm, p in (g.get("marks") or {}).items():
        for pt in ((p, [p[0], p[1] - 16]) if nm != "plate" else (p,)):
            for k, b in paint:
                if inside(pt, b): o2.append(f"{nm}@{k}")
    for k, b in paint:
        if b["x"] < -1 or b["y"] < -1 or b["x"] + b["w"] > g["vw"] + 1 or b["y"] + b["h"] > g["vh"] + 1: o3.append(k)
    return sorted(set(o1)), sorted(set(o2)), sorted(set(o3))

# HUD 가 그린 값 · 엔진이 가진 값(같은 식을 검사기가 따로 계산)
DATA = r"""()=>{
  const sg = document.getElementById('s-game'); const r0 = document.querySelector('#game-hud .hud-row'); const off = !!(r0 && r0.classList.contains('atk'));
  const rows = [...document.querySelectorAll('#c9-matchup .c9-player-row')].map(r => ({ role: (r.querySelector('.c9-player-role') || {}).textContent, name: (r.querySelector('.c9-player-name') || {}).textContent, stat: (r.querySelector('.c9-player-stat') || {}).textContent || '' }));
  const items = [...document.querySelectorAll('#c9-history-list .c9-history-item')].map(e => [...e.children].map(c => c.textContent.trim()).join(' '));
  const R = G.battle && G.battle.result; const pk = G._curPitcherName || '', bk = G._curBatterName || '';
  const exp = { batter: '', pitcher: '' };
  if(R && bk){ const mm = /^([\s\S]*)#(\d+)(?:u\d+)?$/.exec(bk), bn = mm ? mm[1] : '', slot = mm ? +mm[2] : -1;   /* v245: AI 키 패치 '이름#칸u카드' */ const deck = off ? R.deck1 : R.deck2; const bo = deck.batters[slot];
    if(bo && bo.name === bn){ const team = off ? G.battle.box.player : G.battle.box.ai; const rec = team.batters.find(x => x.name === bn); exp.batter = (slot + 1) + '번 · 오늘 ' + (rec ? rec.ab : 0) + '타수 ' + (rec ? rec.h : 0) + '안타'; } }
  if(R && pk){ const po = (off ? R.deck2 : R.deck1).pitcher; if(po && po.name === pk.replace(/#P[^#]*$/, '')) exp.pitcher = '방어력 ' + po.def + ' · 체력 ' + (typeof po.stamina === 'number' ? Math.round(po.stamina) : 100) + '%'; }
  const plog = ((G._pitcherLog || {})[pk] || []), blog = ((G._batterLog || {})[bk] || []);
  const hm = document.getElementById('c9-history-more');
  return { off, rows, items, title: (document.getElementById('c9-history-title') || {}).textContent, count: (document.getElementById('c9-history-count') || {}).textContent,
    head: hm ? hm.getAttribute('aria-label') : null, headAe: hm ? hm.getAttribute('aria-expanded') : null, hopen: sg.classList.contains('c9-history-open'),
    pk, bk, plog: plog.map(x => [x.type || '', x.course || '']), blog: blog.map(String), exp, mode: sg.dataset.c9Mode || '',
    menu: (document.getElementById('c9-menu-toggle') || {}).innerText, cl: document.querySelectorAll('#commentary .cl').length };
}"""
def fmt_items(log, off, n=3):
    out = []
    for i in range(len(log) - 1, max(-1, len(log) - 1 - n), -1):
        e = log[i]; out.append(f"{i + 1:02d} {e[0]} {e[1]}" if off else f"{i + 1:02d} {e}")
    return out

# 반이닝 경계 감시(매 프레임) — 화면의 '투수' 칸 · 공격 중 이력이 상대 투수의 기록인지
BOUNDARY = r"""()=>{
  if(window.__v243b) return; const S = window.__v243b = { n: 0, bad: [], flips: 0, last: null };
  const pad = i => String(i).padStart(2, '0');
  function tick(){
    try{
      const r0 = document.querySelector('#game-hud .hud-row'); const off = !!(r0 && r0.classList.contains('atk'));
      if(S.last !== null && S.last !== off) S.flips++; S.last = off;
      const R = G.battle && G.battle.result;
      if(R && document.getElementById('s-game').classList.contains('on')){
        S.n++;
        const myP = R.deck1.pitcher.name, aiP = R.deck2.pitcher.name;
        const prow = [...document.querySelectorAll('#c9-matchup .c9-player-row')].find(x => (x.querySelector('.c9-player-role') || {}).textContent === '투수');
        const pn = prow ? (prow.querySelector('.c9-player-name') || {}).textContent : '';
        if(myP !== aiP && pn){
          if(off && pn === myP) S.bad.push(['공격 중 투수 칸 = 내 투수', pn]);
          if(!off && pn === aiP) S.bad.push(['수비 중 투수 칸 = 상대 투수', pn]);
        }
        if(off){
          const aiKey = typeof pitcherLogKey === 'function' ? pitcherLogKey(R.deck2.pitcher) : aiP + '#P0';   // v245: AI 키 패치(01-data) — 엔진이 쓰는 그 키
          const log = (G._pitcherLog || {})[aiKey] || [];
          const cnt = (document.getElementById('c9-history-count') || {}).textContent || '';
          const items = [...document.querySelectorAll('#c9-history-list .c9-history-item')].map(e => [...e.children].map(c => c.textContent.trim()).join(' '));
          if(cnt){ const c = parseInt(cnt, 10);
            if(!(c <= log.length)) S.bad.push(['공격 중 이력 개수 > 상대 투수 기록', cnt, log.length]);
            else { const want = []; for(let i = c - 1; i >= Math.max(0, c - items.length); i--) want.push(pad(i + 1) + ' ' + (log[i].type || '') + ' ' + (log[i].course || ''));
              if(JSON.stringify(want.map(s => s.trim())) !== JSON.stringify(items)) S.bad.push(['공격 중 이력 ≠ 상대 투수 기록', items.slice(0, 2), want.slice(0, 2)]); } }
        }
      }
    }catch(e){ S.bad.push(['감시 오류', String(e)]); }
    if(S.bad.length > 40) S.bad.length = 40;
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}"""

# ───────────────────────── H · 실제 경기 데이터 ─────────────────────────
def flow_data(br):
    print("\n[H] 실제 경기 데이터 — 폰 390×844@3")
    ctx, pg, errs = open_page(br, 390, 844, 3)
    try:
        if not into_game(pg): ck("Hx", "경기 화면에 들어갔다", False); return errs
        if not wait_mode(pg, "fan", 90): ck("Hx", "공격 노림(부채꼴)이 열렸다", False); return errs
        pg.wait_for_timeout(500)
        d0 = pg.evaluate(DATA); shot(pg, "phone_offense_start")
        # H2 — 노림을 고른 뒤 결과 중계 전까지 이력 개수가 늘지 않는다
        pg.evaluate("""()=>{ const S = window.__v243e = { bad: [], n: 0, done: false };
          const cnt0 = (document.getElementById('c9-history-count') || {}).textContent || '';
          const k = G._curPitcherName; const log0 = ((G._pitcherLog || {})[k] || []).length; const cl0 = document.querySelectorAll('#commentary .cl').length;
          S.cnt0 = cnt0; S.log0 = log0; S.cl0 = cl0;
          function tick(){ const log = ((G._pitcherLog || {})[k] || []).length, cl = document.querySelectorAll('#commentary .cl').length, cnt = (document.getElementById('c9-history-count') || {}).textContent || '';
            S.n++; if(log > log0 && cl === cl0 && cnt !== cnt0) S.bad.push([cnt0, cnt, log]);
            if(cl > cl0){ S.done = true; S.after = cnt; return; } requestAnimationFrame(tick); }
          requestAnimationFrame(tick); }""")
        tap_pg(pg, "0")
        pg.wait_for_function("()=>window.__v243e && window.__v243e.done", timeout=30000)
        pg.wait_for_timeout(400)
        e = pg.evaluate("()=>window.__v243e"); d1 = pg.evaluate(DATA)
        pushed = len(d1["plog"]) == e["log0"] + 1
        ck("H2", f"결과 전 비공개(F04) — 고른 뒤 결과 중계 전 {e['n']}프레임 동안 이력 개수 그대로 · 중계 뒤 {d1['count']}",
           pushed and e["n"] >= 3 and not e["bad"] and d1["count"] == f"{len(d1['plog'])}구", f"위반 {e['bad'][:2]} · 기록 {e['log0']}→{len(d1['plog'])}")
        for i in ("3", "2"):
            if wait_mode(pg, "fan", 40): tap_pg(pg, i); pg.wait_for_function("(n)=>document.querySelectorAll('#commentary .cl').length > n", arg=pg.evaluate("()=>document.querySelectorAll('#commentary .cl').length"), timeout=30000)
        wait_mode(pg, "fan", 40); pg.wait_for_timeout(500)
        d2 = pg.evaluate(DATA); shot(pg, "phone_offense_history")
        okH1o = d2["off"] and d2["title"] == "전체 이력 ›" and d2["head"] == f"{len(d2['plog'])}구 전체 이력 — 지난 투구 누적" and d2["count"] == f"{len(d2['plog'])}구" and d2["items"] == fmt_items(d2["plog"], True) and len(d2["plog"]) >= 1
        MEAS["H1_offense"] = {"items": d2["items"], "log": d2["plog"][-3:], "count": d2["count"]}
        # H5 — 공격 중 성적 줄
        st = {r["role"]: r["stat"] for r in d2["rows"]}
        okH5o = st.get("타자") == d2["exp"]["batter"] and st.get("투수") == d2["exp"]["pitcher"] and d2["exp"]["batter"] and d2["exp"]["pitcher"]
        MEAS["H5_offense"] = {"shown": st, "exp": d2["exp"]}
        # H4 — 엔진의 경기 시작 초기화(키 '')와 같은 상태에서 대결 선수 칸이 비어야 한다(선택창이 열려 엔진이 기다리는 동안)
        h4 = pg.evaluate("""async()=>{ const p = G._curPitcherName, b = G._curBatterName; G._curPitcherName = ''; G._curBatterName = '';
          window.__c9ActualHUD.refresh(); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
          const n = document.querySelectorAll('#c9-matchup .c9-player-row').length, names = [...document.querySelectorAll('#c9-matchup .c9-player-name')].map(e => e.textContent);
          G._curPitcherName = p; G._curBatterName = b; window.__c9ActualHUD.refresh(); await new Promise(r => setTimeout(r, 400));
          return { n, names, back: document.querySelectorAll('#c9-matchup .c9-player-row').length }; }""")
        ck("H4", f"빈 키를 지난 선택으로 채우지 않는다(F02) — 키 '' 상태 대결 선수 칸 {h4['n']}개(되돌린 뒤 {h4['back']}개)", h4["n"] == 0 and h4["back"] == 2, str(h4["names"]))
        # L5 — 펼친 중계: 줄 안 자름 · 이닝 줄 원본 색
        LIVE_ST = "()=>{ const b = document.querySelector('#c9-live-label button'); return { ae: b.getAttribute('aria-expanded'), lbl: b.getAttribute('aria-label'), open: document.getElementById('s-game').classList.contains('c9-commentary-open') }; }"
        lv0 = pg.evaluate(LIVE_ST)
        pg.evaluate("()=>document.querySelector('#c9-live-label button').click()"); pg.wait_for_timeout(450)
        lv1 = pg.evaluate(LIVE_ST)
        l5 = pg.evaluate("""()=>{ const c = [...document.querySelectorAll('#commentary .cl')]; const cut = c.filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent.slice(0, 30));
          const inn = c.find(e => e.classList.contains('c-inn')); return { n: c.length, cut, innColor: inn ? getComputedStyle(inn).color : null }; }""")
        shot(pg, "phone_commentary_open")
        pg.evaluate("()=>document.querySelector('#c9-live-label button').click()"); pg.wait_for_timeout(300)
        lv2 = pg.evaluate(LIVE_ST)
        okH10 = lv0 == {"ae": "false", "lbl": "문자중계 펼치기", "open": False} and lv1 == {"ae": "true", "lbl": "문자중계 접기", "open": True} and lv2 == lv0
        ck("H10", f"문자중계 단추 상태(검토 2차) — 처음 {lv0['ae']} · 펼침 {lv1['ae']} '{lv1['lbl']}' · 다시 접음 {lv2['ae']}", okH10, "" if okH10 else f"문자중계 단추 상태가 펼침을 안 따른다 {lv0} → {lv1} → {lv2}")
        ck("L5", f"펼친 중계 — {l5['n']}줄 중 잘린 줄 {len(l5['cut'])} · 이닝 줄 색 {l5['innColor']}", l5["n"] >= 3 and not l5["cut"] and l5["innColor"] == "rgb(255, 215, 0)", str(l5["cut"][:2]))
        # 이력 펼침
        pg.evaluate("()=>{ const b = document.getElementById('c9-history-more'); if(b && !b.hidden) b.click(); }"); pg.wait_for_timeout(300); shot(pg, "phone_history_open")
        # v245(검토 2차): 펼친 채 둔다 — 1회말로 넘어가며 F07 이 접고, aria-expanded 도 따라 false 여야 한다(H9)
        h9a = pg.evaluate("()=>{ const m = document.getElementById('c9-history-more'); return { open: document.getElementById('s-game').classList.contains('c9-history-open'), ae: m.getAttribute('aria-expanded'), title: (document.getElementById('c9-history-title') || {}).textContent }; }")
        # H3 — 자동 3배속으로 1회말 · 2회초 경계를 지난다(매 프레임 감시)
        pg.evaluate(BOUNDARY)
        pg.evaluate("()=>{ if(!G.autoTactic) toggleAutoTactic(); setSpeed(3); }")
        pg.wait_for_function("()=>{ const r = document.querySelector('#game-hud .hud-row'); return r && !r.classList.contains('atk') && !!G._curBatterName; }", timeout=240000)
        pg.wait_for_timeout(600)
        # H6 — 엔진이 gameSpeed 를 잠시 1 로 바꿔도(사구 슬로 연출) 메뉴는 고른 배속
        h6a = pg.evaluate("""async()=>{ const s = gameSpeed; gameSpeed = 1; window.__c9ActualHUD.refresh(); await new Promise(r => setTimeout(r, 350)); const t = document.getElementById('c9-menu-toggle').innerText; gameSpeed = s; return t; }""")
        # 수비: 수동 1배속으로 투구 선택을 연다
        pg.evaluate("()=>{ if(G.autoTactic) toggleAutoTactic(); setSpeed(1); }")
        okp = wait_mode(pg, "pitch", 120); pg.wait_for_timeout(600)
        d3 = pg.evaluate(DATA); shot(pg, "phone_defense_pitch")
        okH9 = okp and h9a == {"open": True, "ae": "true", "title": "접기 ‹"} and (not d3["off"]) and (not d3["hopen"]) and d3["headAe"] == "false" and d3["title"] == "전체 이력 ›"
        ck("H9", f"공수 교대 자동 접힘(F07) — 공격 펼침 {h9a} → 수비 펼침 {d3['hopen']} · aria-expanded {d3['headAe']} · '{d3['title']}'", okH9,
           "" if okH9 else f"접힌 뒤 펼침 상태가 남는다 — open {d3['hopen']} · ae {d3['headAe']} · title {d3['title']!r}")
        okH1d = okp and (not d3["off"]) and d3["title"] == "전체 이력 ›" and d3["head"] == f"노림 {len(d3['blog'])}회 전체 이력 — 노림 이력 누적" and d3["count"] == f"노림 {len(d3['blog'])}회" and d3["items"] == fmt_items(d3["blog"], False)
        st = {r["role"]: r["stat"] for r in d3["rows"]}
        okH5d = okp and st.get("타자") == d3["exp"]["batter"] and st.get("투수") == d3["exp"]["pitcher"] and d3["exp"]["batter"] and d3["exp"]["pitcher"]
        MEAS["H5_defense"] = {"shown": st, "exp": d3["exp"]}
        h8 = pg.evaluate("()=>{ if(typeof pitcherLogKey !== 'function' || typeof batterLogKey !== 'function') return null; const a = { name: '동명 시험' }, b = { name: '동명 시험' };"
                         " return { pd: pitcherLogKey(a) !== pitcherLogKey(b), ps: pitcherLogKey(a) === pitcherLogKey(a), bd: batterLogKey(a, 0) !== batterLogKey(b, 0), bs: batterLogKey(a, 0) === batterLogKey(a, 0),"
                         " pk: /#P\\d+$/.test(pitcherLogKey(a)), bk: /#0u\\d+$/.test(batterLogKey(a, 0)), cur: !!G._curPitcherName && G._curPitcherName.startsWith(G.battle.result.deck2.pitcher.name + '#P') || !!G._curPitcherName && G._curPitcherName.startsWith(G.battle.result.deck1.pitcher.name + '#P') }; }")
        ck("H8", f"AI 키 패치 — 같은 이름 다른 카드 = 다른 키 · 같은 카드 = 같은 키 · 꼴 '이름#P번호' / '이름#칸u번호' · 지금 키 {d3.get('pk')} / {d3.get('bk')}",
           bool(h8) and all(h8.values()), str(h8))
        ck("H1", f"이력 = 엔진 기록 — 공격 {d2['count']} {d2['items'][:3]} · 수비 {d3['count']} · 머리 단추 '{d2['title']}'", okH1o and okH1d, f"공격={okH1o} 수비={okH1d} 읽어 주기 {d2.get('head')} / {d3.get('head')} · 키 {d2.get('bk')}")
        ck("H5", f"성적 줄(F03) — 공격 {MEAS['H5_offense']['shown']} · 수비 {st}", okH5o and okH5d, f"기대 공격 {d2['exp']} · 수비 {d3['exp']}")
        if okp:
            pg.evaluate("()=>{ const b = document.querySelectorAll('#tactic-btns .ptk'); b[b.length - 1].click(); }"); pg.wait_for_timeout(200)
            pg.evaluate("()=>document.querySelectorAll('#tactic-btns .ptc')[1].click()")
            pg.wait_for_timeout(1500); shot(pg, "phone_defense_after")
        # 2회초 경계까지 자동 3배속
        pg.evaluate("()=>{ if(!G.autoTactic) toggleAutoTactic(); setSpeed(3); }")
        pg.wait_for_function("()=>{ const r = document.querySelector('#game-hud .hud-row'); return r && r.classList.contains('atk') && (document.getElementById('hud-inn') || {}).textContent.indexOf('2') === 0; }", timeout=300000)
        pg.wait_for_timeout(2500)
        b = pg.evaluate("()=>window.__v243b")
        ck("H3", f"반이닝 경계(F01) — {b['n']}프레임 · 공수 전환 {b['flips']}회 · 상대 아닌 선수 기록 0", b["flips"] >= 2 and b["n"] > 200 and not b["bad"], str(b["bad"][:3]))
        # H6 — 경기 스킵 중 '99×' 가 나오지 않는다
        pg.evaluate("()=>{ const sg = document.getElementById('s-game'); if(!sg.classList.contains('c9-menu-open')) document.getElementById('c9-menu-toggle').click(); if(!sg.classList.contains('c9-commentary-open')) document.querySelector('#c9-live-label button').click(); }")
        pre = pg.evaluate("()=>document.getElementById('s-game').className")
        h6b = pg.evaluate("""async()=>{ const seen = new Set(); const m = document.getElementById('c9-menu-toggle'); const mo = new MutationObserver(() => seen.add(m.innerText.replace(/\\s+/g, ' ')));
          mo.observe(m, { childList: true, subtree: true, characterData: true }); skipGame(); await new Promise(r => setTimeout(r, 1200)); mo.disconnect(); return [...seen]; }""")
        ck("H6", f"배속 표시(F09) — 속도 1 로 바뀐 동안 '{h6a.splitlines()[0] if h6a else ''}' · 스킵 중 {h6b}",
           h6a.startswith("3×") and not any("99" in s for s in h6b), "")
        pg.wait_for_function("()=>currentScreen() !== 'game'", timeout=120000)
        # v245(검토 verifier2): 스킵 중 공수 전환이 이력을 자동으로 접으므로(F07) 경기가 끝난 뒤 펼쳐 둔 채 새 경기에 들어간다 — F21 이 접어야 한다
        pre2 = pg.evaluate("()=>{ const sg = document.getElementById('s-game'), m = document.getElementById('c9-history-more'); if(!sg.classList.contains('c9-history-open')) m.click(); return { open: sg.classList.contains('c9-history-open'), ae: m.getAttribute('aria-expanded'), title: (document.getElementById('c9-history-title') || {}).textContent }; }")
        okg2 = into_game(pg)
        h7 = pg.evaluate("""()=>{ const sg = document.getElementById('s-game'); return { cls: ['c9-menu-open','c9-history-open','c9-commentary-open'].filter(c => sg.classList.contains(c)),
          aria: document.getElementById('c9-menu-toggle').getAttribute('aria-expanded'), live: document.querySelector('#c9-live-label button').textContent,
          more: document.getElementById('c9-history-more').textContent, title: (document.getElementById('c9-history-title') || {}).textContent,
          ae: document.getElementById('c9-history-more').getAttribute('aria-expanded') }; }""")
        ck("H7", f"다음 경기 초기화(F21) — 지난 경기 끝 {[c for c in ('c9-menu-open','c9-commentary-open') if c in pre]} · 이력 펼침 {pre2} → 새 경기 {h7['cls']} · aria {h7['aria']} · '{h7['live']}'",
           okg2 and "c9-menu-open" in pre and "c9-commentary-open" in pre and pre2["open"] and pre2["ae"] == "true" and pre2["title"] == "접기 ‹" and not h7["cls"] and h7["aria"] == "false" and h7["live"] == "전체 보기 ↗" and h7["title"] == "전체 이력 ›" and h7["ae"] == "false", str(h7))
    except Exception as ex:
        ck("Hx", "H 흐름이 끝까지 돌았다", False, repr(ex)[:300]); shot(pg, "phone_error")
    finally:
        ctx.close()
    return errs

# ───────────────────────── L · 배치 ─────────────────────────
VIEWS = [("phone", 390, 844, 3, True), ("land", 844, 390, 3, True), ("pc", 1280, 800, 1, False), ("e710", 710, 800, 1, False), ("short", 360, 780, 3, True)]
def flow_layout(br):
    errs = []
    for name, w, h, d, mob in VIEWS:
        if NEG.on and NEG_VIEW.get(NEG.m, name) != name: continue
        if VIEWS_ONLY and name not in VIEWS_ONLY: continue
        print(f"\n[L] 배치 — {name} {w}×{h}@{d}")
        ctx, pg, e = open_page(br, w, h, d, mobile=mob); errs += e
        try:
            if not into_game(pg): ck("Lx", f"{name} 경기 진입", False); continue
            # F25: 공격 작전 선택창(주자가 있어야 뜬다 — 확률적)도 잰다. 짧은 폰(F25 대상)은 반드시, 나머지는 만나면 잰다.
            pg.evaluate("()=>setSpeed(3)")
            reached_t = wait_mode(pg, "tactic", 240 if name == "short" else 60)
            pg.evaluate("()=>setSpeed(1)"); pg.wait_for_timeout(700)
            okt = reached_t or name != "short"
            gt = pg.evaluate(GEOM) if reached_t else None
            if reached_t: shot(pg, f"{name}_tactic"); MEAS[f"L_{name}_tactic"] = gt
            else: print(f"    [L] {name}: 작전 선택창 미도달(주자 있는 유저 공격이 60초 안에 없음) — 이 화면은 작전창 측정 생략")
            pg.evaluate("()=>setSpeed(3)"); okf = wait_mode(pg, "fan", 150); pg.evaluate("()=>setSpeed(1)"); pg.wait_for_timeout(700)   # v244 최종: 1배속 90초는 수비 반 이닝을 못 넘겼다(PC)
            if NEG.is_("overlap"):
                pg.evaluate("""()=>{ const s = document.createElement('style'); s.textContent = '#c9-context{bottom:auto!important;top:' + Math.round(document.getElementById('field-canvas').getBoundingClientRect().height * 0.52) + 'px!important;left:' + Math.round(innerWidth / 2 - 60) + 'px!important}'; document.head.appendChild(s); }""")
                pg.wait_for_timeout(300)
            gf = pg.evaluate(GEOM); shot(pg, f"{name}_fan")
            # 이력 3칸까지
            pg.evaluate("()=>setSpeed(3)")   # 세 번 지켜보는 사이 공수가 바뀌어도(삼진 · 범타) 다음 공격까지 3배속으로 넘긴다
            for i in ("3", "3", "3"):
                if wait_mode(pg, "fan", 150): tap_pg(pg, i); pg.wait_for_function("(n)=>document.querySelectorAll('#commentary .cl').length > n", arg=pg.evaluate("()=>document.querySelectorAll('#commentary .cl').length"), timeout=30000)
            okf2 = wait_mode(pg, "fan", 150); pg.evaluate("()=>setSpeed(1)"); pg.wait_for_timeout(700)
            gf2 = pg.evaluate(GEOM); shot(pg, f"{name}_fan_history"); sig_f = pg.evaluate(SIG)
            f23_f = pg.evaluate(F23_JS) if (name == "land" and okf2) else None
            MEAS[f"L_{name}_fan"] = gf2
            if name == "phone":
                c4 = pg.evaluate(C4_JS); MEAS["C4"] = c4
                ck("C4", f"메뉴를 연 채 재맞춤 — bgScale 닫힘 {c4['closed']:.4f} · 열림 {c4['open']:.4f} · 다시 닫힘 {c4['back']:.4f}(F19)",
                   c4["opened"] and abs(c4["open"] - c4["closed"]) < 1e-6 and abs(c4["back"] - c4["closed"]) < 1e-6, str(c4))
            if name == "land":
                c5 = pg.evaluate(C5_JS); MEAS["C5"] = c5
                ck("C5", f"가로 카메라 아이들 배율 — 실제 {c5['real']} · fit 1.01 일 때 {c5['forced']} · 고정점 x/화면폭 {c5['fx']}(F20)",
                   c5["active"] and not (0.92 < c5["real"] < 1.08) and c5["forced"] == 0.92 and abs(c5["fx"]) <= 3, str(c5))
            if name == "land":
                ck("C2", f"가로 폰 넓은 카메라 — 켜짐 {gf2['camActive']} · 야수 · 타자 발 화면 안 · 스코어 HUD 밖",
                   gf2["camActive"] and all(0 <= p[0] <= w and 0 <= p[1] <= h and not inside(p, gf2["boxes"]["hud"]) for p in gf2["spr"].values()) and len(gf2["spr"]) >= 10,
                   str({k: [round(v[0]), round(v[1])] for k, v in gf2["spr"].items()}))
            if name in ("phone", "short", "pc", "e710"):
                MEAS.setdefault("C1", {})[name] = [gf2["idle"], gf2["zoomLv"]]
            r_fan(pg, name, gf2, okf2)
            pg.evaluate("()=>setSpeed(3)")
            okp = wait_mode(pg, "pitch", 180); pg.evaluate("()=>setSpeed(1)"); pg.wait_for_timeout(900)
            gp = pg.evaluate(GEOM); shot(pg, f"{name}_pitch"); MEAS[f"L_{name}_pitch"] = gp
            f23_p = pg.evaluate(F23_JS) if (name == "land" and okp) else None
            sig_p = pg.evaluate(SIG, (sig_f or {}).get("mu"))   # v244 최종 실행 5: 같은 글자 측정(R8)
            if okp and gp.get("mode") == "pitch": r_pitch(pg, name, gf2, gp, sig_f, sig_p)
            else: ck("R5", f"{name} 수비 측정 — 투구 반원 상태가 아니다({gp.get('mode')})", False, "측정 미도달")
            bad = [(m, layout_bad(g)) for m, g in (("작전", gt), ("공격", gf2), ("수비", gp)) if g is not None]
            o1 = [f"{m}:{x}" for m, b in bad for x in b[0]]; o2 = [f"{m}:{x}" for m, b in bad for x in b[1]]; o3 = [f"{m}:{x}" for m, b in bad for x in b[2]]
            for _m, _okm in (("작전", okt), ("공격", okf and okf2), ("수비", okp)):
                if _m == "작전" and gt is None and name != "short":   # v244(F11): 표본 0 은 통과로 세지 않는다
                    print(f"  ⏭ L1 {name} 작전 — 작전 선택창 미도달(표본 0) · 합계에서 뺌"); continue
                _om = [x for x in o1 if x.startswith(_m + ":")]
                ck("L1", f"{name} {_m} HUD 끼리 안 겹침", _okm and not _om, str(_om[:4]) if _okm else "그 상태에 못 감")
            ck("L2", f"{name} 타자 · 투수 · 포수 · 홈플레이트 · 1~3루 베이스를 덮지 않음", okf2 and okp and not o2, str(o2[:4]))
            ck("L3", f"{name} HUD 가 화면 안", not o3, str(o3[:4]))
            if name == "land":   # v244(검토 ui-4): F23 이 쓰는 상자 상수 = 실제 투구 · 노림 상자 왼끝(52 가 51 ① 을 이긴다)
                f8 = [x for x in (f23_f, f23_p) if x]; MEAS["L8"] = f8; b8 = []
                if len(f8) < 2: b8.append(f"표본 {len(f8)}(공격 · 수비 둘 다)")
                for x in f8:
                    if x.get("hidden") or abs((x["cw"] - x["k"]["r"] - x["k"]["w"]) - x["pl"]) > 2: b8.append(f"{x['mode']} 반원 상자 자리와 어긋남 — 상수 {x['k']} → 왼끝 {x['cw'] - x['k']['r'] - x['k']['w']:.0f} · 실제 왼끝 {x['pl']:.0f} 폭 {x['pw']:.0f}")
                ck("L8", f"{name} 1루 피하기(F23) 상수 = 실제 투구 · 노림 상자 왼끝(±2)", not b8, "; ".join(b8))
            okc3 = okf2 and okp and gf2["bg"] and gp["bg"] and abs(gf2["bg"] - gp["bg"]) / gf2["bg"] < 1e-6 and abs(gf2["gh"] - gp["gh"]) < 0.5
            ck("C3", f"{name} 공수 교대에 배율 그대로(F17) — .gctrl {gf2['gh']:.0f}/{gp['gh']:.0f}px · bgScale {gf2['bg']}/{gp['bg']}", okc3)
            if name in ("phone", "short"):
                hb = gp["boxes"]["hud"]; cb = gp["boxes"]["ctx"]
                if name == "phone":
                    ok7 = (not gf2["dock"]) and (not gp["dock"]) and cb and cb["x"] < 30
                    d7 = f"옮김 공격 {gf2['dock']} · 수비 {gp['dock']} · 상자 x {cb and round(cb['x'])}"
                else:
                    # 2차(35차): 190% · 낮아진 아래 UI 로 쌓은 자리가 보호 지점을 안 덮는다 → 자연 상태는 '덮을 때만 옮김'(need == dock),
                    # 그리고 화면을 확대 · 끌어 3루 베이스를 쌓은 상자 한가운데에 넣으면 실제로 옮기는지(강제 — 결함 재현) 본다.
                    gpts = [gp["marks"]["plate"]] + [q for k in ("base1", "base2", "base3") for q in (gp["marks"][k], [gp["marks"][k][0], gp["marks"][k][1] - 16])]
                    gpts += [q for k in ("batter", "pitcher", "catcher") if k in gp["spr"] for q in (gp["spr"][k], [gp["spr"][k][0], gp["spr"][k][1] - 20])]
                    need = bool(cb) and any(inside(q, cb) for q in gpts)
                    if gp["dock"]:   # 자연 상태가 이미 옮겨져 있다 — 옮긴 자리가 맞는지만(강제 생략)
                        ok7 = bool(cb and hb) and cb["y"] >= hb["y"] + hb["h"] - 0.5 and cb["x"] + cb["w"] > gp["vw"] - 30 and not need
                        d7 = f"자연 옮김 — 강제 생략 · 상자 {cb and [round(cb['x']), round(cb['y'])]} · HUD 아래끝 {hb and round(hb['y'] + hb['h'])} · 옮긴 상자가 덮음 {need}"
                    fz = pg.evaluate(FORCE_DOCK) if not gp["dock"] else None
                    MEAS["L7_short_force"] = fz
                    okf = bool(fz) and fz["inBox"] and fz["dock1"] and fz["box1"][1] >= fz["hudBottom"] - 0.5 and fz["box1"][0] + fz["box1"][2] > gp["vw"] - 30 and not fz["coveredAfter"] and not fz["dock2"]
                    if not gp["dock"]:
                      ok7 = (not need) and okf
                      d7 = (f"자연: 덮음 {need} · 옮김 {gp['dock']} / 강제: 3루가 상자 안 {fz and fz['inBox']} → 옮김 {fz and fz['dock1']} · 옮긴 상자 {fz and [round(v) for v in fz['box1'][:2]]} · "
                          f"HUD 아래끝 {fz and round(fz['hudBottom'])} · 옮긴 뒤 덮음 {fz and fz['coveredAfter']} · 되돌린 뒤 옮김 {fz and fz['dock2']}")
                ck("L7", f"{name} 대결 선수 상자 자리(F22) — " + ("패키지 자리 그대로" if name == "phone" else "덮을 때만 메뉴 아래로 옮김(자연 · 강제)"), ok7, d7)
            sub, tpb = gp["sub"], gp["boxes"]["tp"]
            if sub and tpb:
                ck("L6", f"{name} 투수 교체 버튼이 작전창 안(F18) — 버튼 오른쪽 {sub['x'] + sub['w']:.0f} · 작전창 오른쪽 {tpb['x'] + tpb['w']:.0f}",
                   sub["x"] >= tpb["x"] - 0.5 and sub["x"] + sub["w"] <= tpb["x"] + tpb["w"] + 0.5)
            else:
                ck("L6", f"{name} 투수 교체 버튼이 보인다(수비 투구)", False, f"sub={sub} tp={bool(tpb)}")
            if name == "phone":
                # L4 — 회전 왕복(수비 투구 선택 상태)
                sig0 = pg.evaluate(SIG)
                pg.set_viewport_size({"width": 844, "height": 390}); pg.wait_for_timeout(1600)
                gl = pg.evaluate(GEOM); shot(pg, "phone_rotated_land")
                bl = layout_bad(gl)
                okland = (not gl["wide"]) and gl["canvas"] and abs(gl["canvas"]["w"] - 844) <= 1 and abs(gl["canvas"]["h"] - 390) <= 1 and gl["fwH"] == "100%" and not bl[0] and not bl[1]
                pg.set_viewport_size({"width": 390, "height": 844}); pg.wait_for_timeout(1600)
                sig1 = pg.evaluate(SIG); shot(pg, "phone_rotated_back")
                diff = [k for k in sig0 if k in sig1 and isinstance(sig0[k], list) and sig0[k] and sig1[k] and any(abs(a - b) > 2 for a, b in zip(sig0[k], sig1[k]))]
                diff += [k for k in ("wide", "fwH", "mode") if sig0.get(k) != sig1.get(k)]
                diff += [k + '(사라짐/생김)' for k in ("hud", "ctx", "hist", "tp", "cw", "canvas", "menu") if bool(sig0.get(k)) != bool(sig1.get(k))]   # v244(F2)
                ck("L4", f"회전 왕복 — 가로에서 옛 배치 없음 · 캔버스 = 화면 · 겹침/가림 0 · 돌아온 세로 = 회전 전(±2px)",
                   okland and not diff, f"가로 wide={gl['wide']} 캔버스={gl['canvas'] and (round(gl['canvas']['w']), round(gl['canvas']['h']))} fw={gl['fwH']} 겹침={bl[0][:2]} 가림={bl[1][:2]} · 달라진 칸={diff}")
            if okp: r_pitch_click(pg, name)
            if name == "land": r_card667(pg)
            if name == "phone": r_head320(pg)
        except Exception as ex:
            ck("Lx", f"{name} L 흐름이 끝까지 돌았다", False, repr(ex)[:300]); shot(pg, f"{name}_error")
        finally:
            # 2차: 개발용 오류 상자(11-devtools — window error · unhandledrejection, 'ResizeObserver loop' 처럼 pageerror 로 안 오는 것까지)도 E1 에 넣는다
            try:
                db = pg.evaluate("()=>{ const b = document.getElementById('dev-errbox'); return b ? b.innerText.replace(/\\s+/g, ' ').slice(0, 240) : null; }")
                if db: errs.append(f"[{name}] 개발용 오류 상자: {db}")
            except Exception: pass
            ctx.close()
    if "C1" in MEAS and not NEG.on:
        c = MEAS["C1"]
        ck("C1", f"기본 배율 — 폰 {c.get('phone')} · 짧은 폰 {c.get('short')} · PC {c.get('pc')} · 710 {c.get('e710')}(35차: 모바일 190% · 710 · 800 · PC 250%)",
           c.get("phone") == [1.9, "190%"] and c.get("short") == [1.9, "190%"] and c.get("pc") == [2.5, "250%"] and c.get("e710") == [2.5, "250%"])
    return errs

FORCE_DOCK = r"""async ()=>{
  const sg = document.getElementById('s-game'), cx = document.getElementById('c9-context');
  const c = document.getElementById('field-canvas'); const cr = c.getBoundingClientRect(); const kx = cr.width / c.width, ky = cr.height / c.height;
  const P = a => { const V = (typeof _lblView !== 'undefined' && _lblView) || {z:1,fx:0,fy:0,px:0,py:0}; return [cr.left + (V.fx + V.z*(TX(a.x) - V.fx) + V.px)*kx, cr.top + (V.fy + V.z*(TY(a.y) - V.fy) + V.py)*ky]; };
  const tick = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const kick = async () => { sg.classList.toggle('c9-v243-probe'); await tick(); sg.classList.toggle('c9-v243-probe'); await tick(); await tick(); };
  const b0 = cx.getBoundingClientRect(); const tgt = [b0.left + b0.width * 0.5, b0.top + b0.height * 0.5];
  const out = { box0: [b0.left, b0.top, b0.width, b0.height] };
  const uz0 = userZoom, px0 = userPanX, py0 = userPanY;
  try{
    _uzTarget = 2; _uzWanted = 2; userZoom = 2;
    let p = null;
    for(let i = 0; i < 14; i++){
      drawScene(false); p = P(BASEPT[3]);
      const dx = tgt[0] - p[0], dy = tgt[1] - p[1];
      if(Math.abs(dx) < 3 && Math.abs(dy) < 3) break;
      userPanX += dx / kx; userPanY += dy / ky;
    }
    drawScene(false); p = P(BASEPT[3]); out.base3 = p;
    out.inBox = p[0] >= b0.left && p[0] <= b0.right && p[1] >= b0.top && p[1] <= b0.bottom;
    await kick();
    const b1 = cx.getBoundingClientRect(); out.dock1 = sg.classList.contains('c9-ctx-dock'); out.box1 = [b1.left, b1.top, b1.width, b1.height];
    out.hudBottom = document.getElementById('game-hud').getBoundingClientRect().bottom;
    drawScene(false); const p2 = P(BASEPT[3]);
    out.coveredAfter = p2[0] >= b1.left && p2[0] <= b1.right && p2[1] >= b1.top && p2[1] <= b1.bottom;
  } finally {
    _uzTarget = uz0; _uzWanted = uz0; userZoom = uz0; userPanX = px0; userPanY = py0; drawScene(false); updateZoomUI();
  }
  await kick(); out.dock2 = sg.classList.contains('c9-ctx-dock');
  return out; }"""
C4_JS = r"""()=>{ const sg = document.getElementById('s-game'), m = document.getElementById('c9-menu-toggle');
  const rs = () => { _forceResync = true; syncSize(); return bgScale; };
  const closed = rs(); m.click(); const opened = sg.classList.contains('c9-menu-open'); const open = rs(); m.click(); const back = rs();
  return { closed, open, back, opened }; }"""
C5_JS = r"""()=>{ const W = window.__c9WideCamera; const active = !!W.active(); const real = +idleZoom().toFixed(4);
  const fit0 = W.fit; W.fit = function(){ const f = fit0.apply(this, arguments); return f ? Object.assign({}, f, { z: 1.01 }) : f; };
  let forced = null, fx = null; try { forced = +idleZoom().toFixed(4); fx = +(camIdlePoint().x / cvW).toFixed(2); } finally { W.fit = fit0; }
  return { active, real, forced, fx }; }"""
SIG = r"""(muHtml)=>{ const rowsOf = mu => { if(!mu) return null; const L = []; const w = document.createTreeWalker(mu, NodeFilter.SHOW_TEXT); let n;
      while((n = w.nextNode())){ if(!n.textContent.trim()) continue; const rg = document.createRange(); rg.selectNodeContents(n);
        for(const r of rg.getClientRects()){ if(r.width < 1 || r.height < 1) continue;
          const hit = L.find(l => Math.min(l[1], r.bottom) - Math.max(l[0], r.top) > 0.5 * Math.min(l[1] - l[0], r.height));
          if(hit){ hit[0] = Math.min(hit[0], r.top); hit[1] = Math.max(hit[1], r.bottom); } else L.push([r.top, r.bottom]); } }
      return L.length; };
  const R = id => { const e = document.getElementById(id); if(!e) return null; const cs = getComputedStyle(e); const r = e.getBoundingClientRect();
    if(cs.display === 'none' || cs.visibility === 'hidden' || r.width < 1 || r.height < 1) return null; return [r.left, r.top, r.width, r.height].map(v => Math.round(v)); };
  const nm = document.querySelector('#c9-matchup .c9-player-name'), st = document.querySelector('#c9-matchup span.c9-player-stat'), rw = document.querySelector('#c9-matchup .c9-player-row'), cx = document.getElementById('c9-context');
  const sg = document.getElementById('s-game');
  return { hud: R('game-hud'), ctx: R('c9-context'), hist: R('c9-history'), tp: R('tactic-panel'), cw: R('cw-wrap'), canvas: R('field-canvas'), menu: R('c9-menu-toggle'),
    wide: sg.classList.contains('wide-game'), fwH: sg.querySelector('.field-w').style.height, mode: sg.dataset.c9Mode || '', lh: nm ? getComputedStyle(nm).lineHeight : null,
    pl: cx ? getComputedStyle(cx).paddingLeft + ' ' + getComputedStyle(cx).paddingRight : null, slh: st ? getComputedStyle(st).lineHeight : null, rg: rw ? getComputedStyle(rw).rowGap : null,
    // v244 최종 실행 3: 대결 상자에 실제로 그려진 글자 줄 수 — 짧은 폰(상자 120px)에서 긴 이름('박스 접는 남자')은 '타자' 옆에 안 들어가 다음 줄로 내려간다(높이 +22)
    rows: rowsOf(document.getElementById('c9-matchup')), mu: (document.getElementById('c9-matchup') || {}).innerHTML ?? null,
    // v244 최종 실행 5(검토 7차 R8-1): '같은 글자' 측정 — 타자 차례 대결 상자 내용(muHtml)을 지금(투수 차례) 상자에 잠깐 넣고 폭 · 높이 · 줄 수를 잰 뒤 원래 노드로 되돌린다.
    // 한 번의 동기 실행이라 화면에 안 그려지고, #c9-matchup 을 보는 관찰자는 없다(18 · 20 · 21 JS). 이름 길이로 줄이 갈리는 것은 빠지고, 투수 차례 CSS 차이만 남는다
    same: (() => { if(typeof muHtml !== 'string') return null; const mu = document.getElementById('c9-matchup'), cx = document.getElementById('c9-context'); if(!mu || !cx) return null;
      const keep = [...mu.childNodes], t = document.createElement('template'); t.innerHTML = muHtml;
      try { mu.replaceChildren(t.content); const r = cx.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height), rowsOf(mu)]; }
      finally { mu.replaceChildren(...keep); } })() }; }"""

# ───────────────────────── R · 2차(35차) ─────────────────────────
R_HUD = r"""()=>{ const hud = document.getElementById('game-hud'); const rows = [...hud.querySelectorAll('.hud-row')];
  const RB = e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; };
  const cnt = [...hud.querySelectorAll('.hud-cnt-row')].map(rw => ({ lbl: (rw.querySelector('.hud-lbl') || {}).textContent, num: (rw.querySelector('.c9-cnt-n') || {}).textContent,
    lc: rw.querySelector('.hud-lbl') ? getComputedStyle(rw.querySelector('.hud-lbl')).color : '',
    on: rw.querySelectorAll('.hud-dot.on').length, dotVis: [...rw.querySelectorAll('.hud-dot')].some(d => +getComputedStyle(d).opacity > 0.01 && d.getBoundingClientRect().width > 1) }));
  const av = [1, 2].map(i => { const e = document.getElementById('c9-av' + i); if(!e) return null; const r = e.getBoundingClientRect(); return { w: r.width, img: !!e.querySelector('img'), ball: e.classList.contains('ball'), txt: e.textContent }; });
  const rects = [...hud.querySelectorAll('.hud-bases rect')].map(r => ({ attr: r.getAttribute('fill'), fill: getComputedStyle(r).fill }));
  // v245: 점유 베이스 색 — 주자가 없을 수 있어 첫 베이스를 잠깐 점유로 세워 잰 뒤 되돌린다(동기 · 그리기 전)
  const fr = hud.querySelector('.hud-bases rect'); let forced = null;
  if(fr){ const a0 = fr.getAttribute('fill'); try{ fr.setAttribute('fill', '#ffd700'); forced = getComputedStyle(fr).fill; } finally { if(a0 === null) fr.removeAttribute('fill'); else fr.setAttribute('fill', a0); } }
  const pb = getComputedStyle(hud, '::before'), pa = getComputedStyle(hud, '::after'), rn = hud.querySelector('.hud-rn');
  const panel = { b: pb.content !== 'none' && pb.display !== 'none' && pb.visibility !== 'hidden' && +pb.opacity > 0.5 && pb.clipPath.startsWith('polygon') && pb.backgroundImage !== 'none',
    a: pa.content !== 'none' && pa.display !== 'none' && pa.visibility !== 'hidden' && +pa.opacity > 0.5 && pa.clipPath.startsWith('polygon') && pa.backgroundImage !== 'none',
    rn: rn ? getComputedStyle(rn).backgroundColor : '',
    menu: (m => m ? (mb => ({ b: mb.content !== 'none' && mb.display !== 'none' && mb.clipPath.startsWith('polygon') && mb.backgroundImage !== 'none', f: getComputedStyle(m).filter, mbg: getComputedStyle(m).backgroundImage }))(getComputedStyle(m, '::before')) : null)(document.getElementById('c9-menu-toggle')) };
  return { h: hud.offsetHeight, rows: rows.map(r => ({ bg: getComputedStyle(r).backgroundColor, atk: r.classList.contains('atk'), arrow: +getComputedStyle(r, '::before').opacity, box: RB(r),
      tn: (r.querySelector('.hud-tn') || {}).textContent, rn: (r.querySelector('.hud-rn') || {}).textContent })),
    inn: RB(hud.querySelector('.hud-inn')), innTxt: hud.querySelector('.hud-inn').textContent, cntBox: RB(hud.querySelector('.hud-cnt')), bases: RB(hud.querySelector('.hud-bases')), cnt, av, rects, forced, panel,
    hb: hud.getBoundingClientRect().bottom, mb: (() => { const m = document.getElementById('c9-menu-toggle'); if(!m) return null; const r = m.getBoundingClientRect(); return r.height > 0 ? r.bottom : null; })() }; }"""
R_CLAMP = r"""()=>{ if(typeof clampToIdleView !== 'function' || typeof FHOME === 'undefined') return null; const out = {};
  for(const k of ['lf', 'cf', 'rf']){ if(!FHOME[k]) continue; const fx = FHOME[k].x; out[k] = +(clampToIdleView(fx) - fx).toFixed(2); } return out; }"""
R_LBLVIS = r"""()=>{ const c = document.getElementById('field-canvas'); if(!c || typeof SC === 'undefined' || !SC.fielders) return null;
  const cr = c.getBoundingClientRect(); const k = cr.width / cvW;
  const obs = ['game-hud', 'c9-menu-toggle'].map(id => document.getElementById(id)).filter(Boolean).map(e => e.getBoundingClientRect()).filter(r => r.width > 0 && r.height > 0)
    .map(r => ({ l: r.left - cr.left, r: r.right - cr.left, t: r.top - cr.top, b: r.bottom - cr.top }));
  const lc = document.getElementById('c9-lbl-canvas'); const ovPath = !!(lc && getComputedStyle(lc).display !== 'none' && window.__c9R2 && innerWidth >= 600 && c.clientHeight > 540);
  let names;
  if(ovPath){ drawScene(false); names = ((window.__c9LblLast || {}).items || []).map(i => i.t); }
  else { window.__lblTrace = []; drawScene(false); names = (window.__lblTrace || []).map(e => e.t); window.__lblTrace = null; }
  const V = (typeof _lblView !== 'undefined' && _lblView) || { z: 1, fx: 0, fy: 0, px: 0, py: 0 };
  const D = (x, y) => [(V.fx + V.z * (TX(x) - V.fx) + V.px) * k, (V.fy + V.z * (TY(y) - V.fy) + V.py) * k];
  const hidden = [], clear = [];
  for(const id of FIELDER_IDS){ const a = SC.fielders[id]; if(!a || !a.name) continue;
    const f = D(a.x, a.y); const hgt = (a._fh || 100) * vS * SPR_K * BG_SPR_K * V.z * k; const mid = f[1] - hgt / 2;
    const under = obs.some(o => f[0] >= o.l && f[0] <= o.r && mid < o.b - 4);
    const off = f[0] < 0 || f[0] > cr.width;
    if(under || off) hidden.push({ id, name: a.name, x: Math.round(f[0]), mid: Math.round(mid), why: under ? '가림막 밑' : '화면 밖' });
    // v244(2차 재검토 F6) 반대 방향 — 몸이 분명히 보이는 야수(가림막 · 화면 끝 · 메뉴 곁에서 넉넉히 떨어짐)는 이름표가 있어야 한다
    else { const near = obs.some(o => f[0] >= o.l - 10 && f[0] <= o.r + 10 && mid < o.b + 8);
      const menu = obs.length > 1 ? obs[1] : null; const nearMenu = !!(menu && f[0] >= menu.l - 50 && f[0] <= menu.r + 50 && f[1] - hgt < menu.b + 30);
      if(!near && !nearMenu && f[0] >= 50 && f[0] <= cr.width - 50 && f[1] - hgt >= 12 && f[1] - hgt < cr.height) clear.push({ id, name: a.name, x: Math.round(f[0]), mid: Math.round(mid) }); } }
  const bad = hidden.filter(h => names.some(t => t.startsWith(h.name)));
  const missing = clear.filter(v => !names.some(t => t.startsWith(v.name)));
  return { n: hidden.length, drawn: names.length, hidden, bad, ovPath, clear: clear.length, missing }; }"""
REFIT = r"""async ()=>{ const tick = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const z0 = idleZoom(); tweenCamera(z0 * 1.4, camFX, camFY, 4000); await tick();
  const a = { cdur: _cdur, tgt: _camTgtZ, idleOn: _camIdleOn };
  window.dispatchEvent(new Event('resize')); await tick(); await tick();
  const b = { cdur: _cdur, tgt: _camTgtZ, z: camZoom };
  camToIdle(1); await tick(); await tick(); return { z0, a, b }; }"""
# v244(2차 재검토 R2B-02): 아이들로 가는 트윈(camToIdle) 도중 실제 창 크기 변경 — 트윈이 끝나면 새 크기의 아이들이어야 한다
REFIT2_A = r"""async ()=>{ const tick = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const p = camIdlePoint(); tweenCamera(idleZoom() * 1.25, p.x + 30, p.y + 20, 1); await tick(); await tick();
  camToIdle(2600); await tick();
  // v244(검토 ui-3): 캔버스 폭이 바뀐 첫 프레임의 트윈 시작점 — 06 syncSize 가 camFX 만 옮기면 시작점은 옛 크기 좌표로 남는다
  const rf = window.__rf2 = { b: { x0: _cfx0, y0: _cfy0, cw: cvW }, a: null };
  (function w(){ if(window.__rf2 !== rf || rf.a) return; if(cvW !== rf.b.cw){ rf.a = { x0: _cfx0, y0: _cfy0, cw: cvW, cdur: _cdur }; return; } requestAnimationFrame(w); })();
  return { cdur: _cdur, idleTw: window.__c9R2 && window.__c9R2.idleTw ? window.__c9R2.idleTw() : null, cw0: cvW }; }"""
REFIT2_B = r"""()=>{ const p = camIdlePoint(); return { rf2: window.__rf2 || null, cdur: _cdur, z: camZoom, iz: idleZoom(), dx: +(camFX - p.x).toFixed(2), dy: +(camFY - p.y).toFixed(2), cw1: cvW }; }"""
# v244(2차 재검토 R2B-01): 점수판은 칩을 밀어낸다(자르지 않는다) — 몸이 점수판 아래면 칩이 점수판에 걸쳐도 그린다 · 몸 가운데가 점수판 밑이면 안 그린다
# v244(검토 ui-4): F23 상수와 실제 상자(가로 폰)
F23_JS = r"""()=>{ const K = window.__c9F23, p = document.getElementById('tactic-panel'), c = document.getElementById('field-canvas'); if(!K || !p || !c) return null;
  const pr = p.getBoundingClientRect(), cr = c.getBoundingClientRect();
  return { k: K, cw: c.clientWidth, pl: pr.left - cr.left, pw: pr.width, mode: document.getElementById('s-game').dataset.c9Mode || '', hidden: p.classList.contains('hidden') || pr.width < 10 }; }"""
HUDCLAMP = r"""()=>{ const R = window.__c9R2; if(!R || !R.hiddenLabel || !R.measureObs) return null; R.measureObs(); const F = R.frame();
  const c = document.getElementById('field-canvas').getBoundingClientRect(), h = document.getElementById('game-hud').getBoundingClientRect();
  const hb = h.bottom - c.top, cx = (h.left + h.right) / 2 - c.left;
  const hr = h.right - c.left;   // v244(검토 ui-2): 점수판 오른끝에 걸친 채 화면 위로 다 나간 칩(몸 가운데는 점수판 오른쪽 밖) — 06 클램프가 칩만 끌어내리므로 숨겨야 한다
  return { clampN: F && F.clamp ? F.clamp.length : null, below: R.hiddenLabel(cx, 24, hb - 12, hb + 4, hb + 30, true), under: R.hiddenLabel(cx, 24, hb - 40, hb - 24, hb - 10, true),
    offtop: R.hiddenLabel(hr + 7, 12, -26, -4, -30, false) }; }"""
# v244(2차 재검토 R2B-03): PC 겹 캔버스 — 떠오르는 글자와 겹치는 칩은 비운다(다른 칩은 그대로)
FLOATLBL = r"""()=>{ if(typeof floats === 'undefined' || !window.__c9R2) return null; drawScene(false); const L0 = Object.assign({}, window.__c9LblLast || {});
  const a = FIELDER_IDS.filter(id => id !== 'catcher').map(id => SC.fielders[id]).find(x => x && x.name && (L0.items || []).some(i => i.t.startsWith(x.name)));
  if(!a) return { none: true, d0: L0.drawn };
  const sy = TY(1) - TY(0), hd = -((a._fh || 100) * vS * SPR_K * BG_SPR_K) - Math.max(4, 4 * vS);
  const n0 = floats.length; floats.push({ x: a.x, y: a.y + hd / sy, text: '실책!', color: '#fff', scale: 1, t0: performance.now(), dur: 60000, _lift: 0 });
  let L1; try{ drawScene(false); L1 = Object.assign({}, window.__c9LblLast || {}); } finally { floats.splice(n0); drawScene(false); }
  return { name: a.name, d0: L0.drawn, d1: L1.drawn, flt: L1.flt || 0, fx: !!L1.fx }; }"""
# v244(2차 재검토 R3-CSS-03): 메뉴 판(#c9-tools)이 메뉴 단추 아래로 띄워져 있다
TOOLS_GAP = r"""()=>{ const m = document.getElementById('c9-menu-toggle'), t = document.getElementById('c9-tools'), sg = document.getElementById('s-game'); if(!m || !t) return null;
  const was = sg.classList.contains('c9-menu-open'); if(!was) m.click();
  const mr = m.getBoundingClientRect(), tr = t.getBoundingClientRect(); const out = { gap: +(tr.top - mr.bottom).toFixed(1), th: tr.height, open: sg.classList.contains('c9-menu-open') };
  if(!was) m.click(); return out; }"""
PT4 = r"""async ()=>{ const row = document.querySelector('#tactic-btns>div>div:nth-child(2)'); const info = document.querySelector('#tactic-btns .mlog-info');
  if(!row) return null; const base = row.querySelector('.ptk'); if(!base) return null;
  const tick = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const boxes = ['c9-context', 'c9-history'].map(id => document.getElementById(id)).filter(e => e && getComputedStyle(e).display !== 'none').map(e => e.getBoundingClientRect()).filter(r => r.width > 0);
  const X = (a, b) => a.right > b.left + 0.5 && a.left < b.right - 0.5 && a.bottom > b.top + 0.5 && a.top < b.bottom - 0.5;
  const meas = () => { const ir = info ? info.getBoundingClientRect() : null; return [...row.querySelectorAll('.ptk')].map(e => { const r = e.getBoundingClientRect();
    return { t: e.textContent.replace(/\s+/g, ' ').trim().slice(0, 12), x: r.left, y: r.top, w: r.width, h: r.height, sw: e.scrollWidth, cw: e.clientWidth,
      infoHit: !!(ir && X(r, ir)), ctxHit: boxes.some(b => X(r, b)), gap: RG(r), sh: e.scrollHeight, ch: e.clientHeight,
      pm: (p => !p ? null : (q => !!(q.width > 4 && q.height > 4 && q.left >= r.left - 0.5 && q.right <= r.right + 0.5 && q.top >= r.top - 0.5 && q.bottom <= r.bottom + 0.5))(p.getBoundingClientRect()))(e.querySelector('.c9-pm')) }; }); };
  // v245: 반원 바깥 원(감싸개 기준 중심 105,164 · 반지름 105)과 알약 상자 사이 가장 가까운 거리 − 반지름
  const wrap = document.querySelector('#tactic-btns > div'), wr = wrap.getBoundingClientRect(), sc = wr.width / 210;
  const RG = r => { const x0 = (r.left - wr.left) / sc, x1 = (r.right - wr.left) / sc, y0 = (r.top - wr.top) / sc, y1 = (r.bottom - wr.top) / sc;
    const nx = Math.max(x0, Math.min(105, x1)), ny = Math.max(y0, Math.min(164, y1)); return +(Math.hypot(nx - 105, ny - 164) - 105).toFixed(2); };
  const names = ['⭐체인지업', '스플리터', '너클커브'], added = [], out = { n0: row.querySelectorAll('.ptk').length, vw: innerWidth };
  try{
    let i = 0;
    while(row.querySelectorAll('.ptk').length < 4 && i < names.length){
      const c = base.cloneNode(true); c.onclick = null; c.removeAttribute('style'); c.dataset.pt = names[i];
      const tn = [...c.childNodes].find(n => n.nodeType === 3); if(tn) tn.textContent = names[i]; else c.prepend(document.createTextNode(names[i]));
      row.appendChild(c); added.push(c); i++;
      await tick();
      const n = row.querySelectorAll('.ptk').length; if(n === 3) out.m3 = meas(); if(n === 4) out.m4 = meas();
    }
  } finally { added.forEach(c => c.remove()); await tick(); }
  return out; }"""
FXLBL = r"""()=>{ if(typeof curBanner === 'undefined') return null;
  const b0 = curBanner; curBanner = { text: 'TEST', sub: '', warm: false, t0: performance.now(), dur: 60000 }; drawScene(false);
  const a = Object.assign({}, window.__c9LblLast || {}); curBanner = b0; drawScene(false); const b = Object.assign({}, window.__c9LblLast || {});
  return { a: { drawn: a.drawn, fx: !!a.fx, n: a.n }, b: { drawn: b.drawn, n: b.n } }; }"""
AVIMG = r"""async ()=>{ if(typeof G === 'undefined' || !G.player || typeof updateHudNames !== 'function') return null;
  const p0 = G.player.avatar; const out = {};
  // v244(2차 재검토 V2-02): 엔진 updateHudNames(n1, n2) 는 인자 없이 부르면 팀 이름을 비운다 — 지금 이름을 그대로 다시 준다
  const n1 = (document.getElementById('hud-n1') || {}).textContent, n2 = (document.getElementById('hud-n2') || {}).textContent;
  try{
    G.player.avatar = 'bat'; updateHudNames(n1, n2); const im = document.querySelector('#c9-av1 img');
    if(im && !(im.complete && im.naturalWidth)) await new Promise(r => { im.addEventListener('load', r); im.addEventListener('error', r); setTimeout(r, 3000); });
    out.img = !!im; out.nw = im ? im.naturalWidth : 0; out.av2ball = document.getElementById('c9-av2').classList.contains('ball');
    G.player.avatar = 'ball'; updateHudNames(n1, n2); out.ballAv2 = document.getElementById('c9-av2').textContent;
  } finally { G.player.avatar = p0; updateHudNames(n1, n2); }
  out.names = [(document.getElementById('hud-n1') || {}).textContent, (document.getElementById('hud-n2') || {}).textContent];
  return out; }"""
R_CHIP = r"""()=>{ const list = document.getElementById('c9-history-list'); const lr = list.getBoundingClientRect();
  const items = [...list.querySelectorAll('.c9-history-item')].map(e => { const r = e.getBoundingClientRect(); const c = e.querySelector('.c9-history-course');
    return { top: Math.round(r.top), h: r.height, c: e.dataset.c || '', course: c ? c.textContent.trim() : '', color: c ? getComputedStyle(c).color : '', sw: e.scrollWidth, cw: e.clientWidth, vis: r.top < lr.bottom - 1 }; });
  const more = document.getElementById('c9-history-more');
  const full = [...list.querySelectorAll('.c9-history-item')].filter(e => { const r = e.getBoundingClientRect(); return r.left >= lr.left - 0.5 && r.right <= lr.right + 0.5 && r.top >= lr.top - 0.5 && r.bottom <= lr.bottom + 0.5; }).length;
  return { items, listH: list.clientHeight, sh: list.scrollHeight, sw: list.scrollWidth, cw: list.clientWidth, ovx: getComputedStyle(list).overflowX, full,
    histW: document.getElementById('c9-history').getBoundingClientRect().width, vw: innerWidth, ctxW: document.getElementById('c9-context').getBoundingClientRect().width,
    moreShown: (x => !!(x && getComputedStyle(x).display !== 'none' && getComputedStyle(x).visibility !== 'hidden' && x.getBoundingClientRect().height > 0))(more), /* v245(검토 js5): hidden 속성이 아니라 그려진 상자 — 53 의 display 가 [hidden] 을 덮는다 */ open: document.getElementById('s-game').classList.contains('c9-history-open'),
    // v245: 머리 단추 'N구 전체 이력 ›' — 개수 · 글자가 단추 안에, 개수가 먼저, 안 잘리고, 그 자리를 누르면 단추
    head: (() => { if(!more) return null; const c = document.getElementById('c9-history-count'), t = document.getElementById('c9-history-title');
      const B = e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }; const mr = more.getBoundingClientRect();
      const hit = document.elementFromPoint(mr.left + mr.width / 2, mr.top + mr.height / 2);
      const tw = t && t.querySelector('.c9-ht-w');   /* v245 재감사: 숨김은 CSS 만 — textContent 로는 안 보인다 */
      return { count: c ? c.textContent : null, title: t ? t.textContent : null, aria: more.getAttribute('aria-label'), ae: more.getAttribute('aria-expanded'), wvis: tw ? getComputedStyle(tw).display : null, wwid: tw ? tw.getBoundingClientRect().width : 0,
        inC: !!(c && more.contains(c)), inT: !!(t && more.contains(t)), mb: B(more), cb: c ? B(c) : null, tb: t ? B(t) : null,
        clip: more.scrollWidth > more.clientWidth + 1 || (t ? t.scrollWidth > t.clientWidth + 1 : false), hit: !!(hit && hit.closest('#c9-history-more') === more) }; })() }; }"""
# 2차 검토 R2-02 · R2-07: '전체 이력' 단추 — 펼친 동안 남는가(단위 시험) · 목록 폭이 바뀌면 다시 정하는가(ResizeObserver)
CHIP_UNIT = r"""async ()=>{ const sg = document.getElementById('s-game'), m = document.getElementById('c9-history-more'), l = document.getElementById('c9-history-list');
  const tick = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  if(!m || !l || !window.__c9R2) return null;
  const wasOpen = sg.classList.contains('c9-history-open'), h0 = m.hidden, out = {}, hist = document.getElementById('c9-history');
  const SHOWN = (x => !!(x && getComputedStyle(x).display !== 'none' && getComputedStyle(x).visibility !== 'hidden' && x.getBoundingClientRect().height > 0));   // v245(검토 js5): 그려진 상자로 잰다
  sg.classList.add('c9-history-open'); window.__c9R2.chipify(true); out.openShown = SHOWN(m);   // v245: 머리 단추는 늘 보인다(펼친 동안 포함)
  if(!wasOpen) sg.classList.remove('c9-history-open'); m.hidden = h0; window.__c9R2.chipify(true);
  // v245: 머리 단추는 넓혀도 · 좁혀도 보인다(옛 '3개 이하 · 안 넘치면 숨김' 계약은 없앴다). 흐림(c9-ovf)만 넘침을 따른다 — ResizeObserver 가 다시 정한다
  try{
    m.hidden = true; window.__c9R2.chipify(true);
    // v245: 넓힘 → 좁힘 순서(처음이 넘친 상태여도 흐림이 꺼졌다 켜지는 것을 본다) · 리사이즈 뒤 chipify 는 부르지 않는다(ResizeObserver 몫)
    l.scrollLeft = 0; hist.style.setProperty('width', (l.scrollWidth + 60) + 'px', 'important'); await tick(); await tick(); await tick();
    out.wideOver = l.scrollWidth > l.clientWidth + 1; out.wideShown = SHOWN(m); out.wideOvf = l.classList.contains('c9-ovf');
    hist.style.removeProperty('width'); l.style.maxWidth = '40px'; await tick(); await tick(); await tick();
    out.narrowOver = l.scrollWidth > l.clientWidth + 1; out.narrowShown = SHOWN(m); out.narrowOvf = l.classList.contains('c9-ovf');
  } finally { l.style.maxWidth = ''; hist.style.removeProperty('width'); await tick(); await tick(); m.hidden = h0; window.__c9R2.chipify(true); await tick(); }
  // 오른끝 흐림(넘침 표시) — 처음엔 켜지고, 끝까지 밀면 꺼진다
  if(l.scrollWidth > l.clientWidth + 1 && !sg.classList.contains('c9-history-open')){
    l.scrollLeft = 0; await tick(); await tick(); out.ovfStart = l.classList.contains('c9-ovf');
    l.scrollLeft = l.scrollWidth; await tick(); await tick(); out.ovfEnd = l.classList.contains('c9-ovf');
    // v244(검토 ui-1): 끝까지 밀어 둔 채 목록을 다시 그린다(같은 칩 노드를 다시 넣음 — 18 의 replaceChildren 과 같은 childList 변경) → 맨 앞으로
    out.endLeft = Math.round(l.scrollLeft); l.replaceChildren(...[...l.children]); await tick(); await tick(); out.rebuildLeft = Math.round(l.scrollLeft);
    l.scrollLeft = 0; await tick(); await tick(); }
  // v244(검토 6차 css330-3digit): 번호는 투수 누적 투구 수라 100구부터 세 자리 — 세 자리 번호 · 한가운데 · 4글자 구종 칩 3개(가장 넓은 칩)가
  //   접힌 띠에 다 들어가는가. 지금 칩을 복제해 글자만 바꿔 넣고 잰 뒤 원래 노드로 되돌린다(입력 대기 중이라 18 이 다시 그리지 않는다)
  if(!sg.classList.contains('c9-history-open')){ const src = l.querySelector('.c9-history-item');
    if(src){ const keep = [...l.childNodes], sl = l.scrollLeft;
      try{
        const mk = (n, ty) => { const c = src.cloneNode(true); c.dataset.c = '한가운데';
          const nb = c.querySelector('.c9-history-number'), co = c.querySelector('.c9-history-course'); let tp = c.querySelector('.c9-history-type');
          if(nb) nb.textContent = String(n); if(co) co.textContent = '한가운데';
          if(!tp){ tp = document.createElement('span'); tp.className = 'c9-history-type'; c.appendChild(tp); } tp.textContent = ty; return c; };
        l.replaceChildren(mk(103, '스플리터'), mk(102, '체인지업'), mk(101, '슬라이더')); l.scrollLeft = 0; await tick(); await tick();
        const lr = l.getBoundingClientRect(), ws = [...l.children].map(c => c.getBoundingClientRect());
        out.wide3 = { cw: l.clientWidth, sw: l.scrollWidth, w: ws.map(r => Math.round(r.width * 10) / 10),
          fit: ws.length === 3 && ws.every(r => r.left >= lr.left - 1 && r.right <= lr.right + 1) && l.scrollWidth <= l.clientWidth + 1 };
      } finally { l.replaceChildren(...keep); l.scrollLeft = sl; await tick(); await tick(); window.__c9R2.chipify(true); await tick(); } } }
  return out; }"""
R_CW = r"""()=>{ const w = document.getElementById('cw-wrap'), b = document.querySelector('#c9-live-label button'), lab = document.querySelector('#c9-live-label>span');
  const R = e => { if(!e) return null; const r = e.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height }; };
  const wr = R(w), br = R(b), cm = R(document.getElementById('commentary'));
  const lines = [...document.querySelectorAll('#commentary .cl')].map(R).filter(r => r && r.h > 0 && r.y >= wr.y - 1 && r.y + r.h <= wr.y + wr.h + 1);
  // 보이는 글자만(펼치기 단추는 접근성 글자 '전체 보기 ↗' 를 DOM 에 둔 채 글자 크기 0 · 투명 — innerText 는 그것도 센다)
  const txt = [...w.querySelectorAll('*')].filter(e => !e.closest('#commentary') && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())).filter(e => {
      const cs = getComputedStyle(e); const r = e.getBoundingClientRect();
      const al = (c => { const mm = c.match(/rgba?\(([^)]+)\)/); if(!mm) return c === 'transparent' ? 0 : 1; const p = mm[1].split(/[\s,\/]+/).filter(Boolean); return p.length >= 4 ? parseFloat(p[3]) : 1; })(cs.color);
      return cs.display !== 'none' && cs.visibility !== 'hidden' && parseFloat(cs.fontSize) > 0.5 && al > 0.01 && r.width > 0 && r.height > 0; })
    .map(e => [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('')).join(' ');
  const bb = b ? getComputedStyle(b, '::before') : null; const hitE = br ? document.elementFromPoint(br.x - 6, br.y + br.h / 2) : null;
  const onB = (x, y) => { const e = br ? document.elementFromPoint(x, y) : null; return !!(e && b && e.closest('button') === b); };
  const hit44 = br ? { below: onB(br.x + br.w / 2, br.y + br.h + 12), left: onB(br.x - 11, br.y + br.h / 2), corner: onB(wr.x + wr.w - 3, wr.y + 3) } : null;
  return { wr, br, cm, lines: lines.length, vtxt: txt.slice(0, 80), chev: bb ? { w: parseFloat(bb.width) || 0, bt: parseFloat(bb.borderTopWidth) || 0, c: bb.content } : null, hitL: !!(hitE && b && hitE.closest('button') === b), hit44, labVis: !!(lab && lab.getBoundingClientRect().width > 0 && getComputedStyle(lab).display !== 'none'), hasTitle: txt.includes('문자중계') || txt.includes('전체 보기'),
    open: document.getElementById('s-game').classList.contains('c9-commentary-open') }; }"""
R_LBL = r"""()=>{ const L = window.__c9LblLast; const c = document.getElementById('c9-lbl-canvas');
  if(!c) return { canvas: false, L: L ? { n: L.n } : null };
  const cs = getComputedStyle(c); const fw = document.querySelector('#s-game .field-w');
  const out = { canvas: true, disp: cs.display, ir: cs.imageRendering, cw: c.width, ccw: c.clientWidth, dpr: devicePixelRatio, L: L ? { n: L.n, drawn: L.drawn, fs: L.fs } : null, heights: [],
    z: parseInt(cs.zIndex) || 0, fz: fw ? (parseInt(getComputedStyle(fw, '::after').zIndex) || 0) : null };
  if(!L) return out; const g = c.getContext('2d'); const d = L.dpr;
  for(const it of L.items.slice(0, 16)){
    const x = Math.round(it.x * d); if(x < 0 || x >= c.width) continue;
    const ys = Math.max(0, Math.round((it.y - 40) * d)), ye = Math.min(c.height, Math.round((it.y + 24) * d)); if(ye <= ys) continue;
    const col = g.getImageData(x, ys, 1, ye - ys).data; let best = 0, run = 0;
    for(let i = 0; i < ye - ys; i++){ if(col[i * 4 + 3] > 20){ run++; if(run > best) best = run; } else run = 0; }
    if(best) out.heights.push(+(best / d).toFixed(2));
  }
  return out; }"""
def _med(a):
    a = sorted(a); return a[len(a) // 2] if a else None
CHIP_COLOR = {"몸쪽": "rgb(255, 138, 138)", "바깥쪽": "rgb(138, 208, 255)"}
# ───────────────────────── v245 · 대결 카드 · 숙련도 · 알약 자리 ─────────────────────────
PM_BG = {"S": "rgb(34, 211, 238)", "A": "rgb(255, 210, 60)", "B": "rgb(52, 207, 120)", "C": "rgb(125, 147, 179)", "D": "rgb(90, 102, 120)"}
# 숙련도 — 엔진 render 가 쓰는 그 배열(04-engine reps = pitcher.pitches)에서 구종으로 찾는다. 투구 선택창은 유저 투수(deck1)의 선택이다
PILLM_JS = r"""(() => { const R = G.battle && G.battle.result; const ctxP = (window.__c9ActualHUD && window.__c9ActualHUD.getContext && (window.__c9ActualHUD.getContext() || {}).pitcher) || null;
    const P = ctxP || (R && R.deck1 && R.deck1.pitcher); const ps = (P && P.pitches) || [];
    return [...document.querySelectorAll('#tactic-btns .ptk')].map(b => { const pt = b.dataset.pt, src = ps.find(p => p.type === pt), pm = b.querySelector('.c9-pm'), sub = b.querySelector('.btn-sub');
      const pr = pm ? pm.getBoundingClientRect() : null;
      return { pt, exp: src ? String(src.mastery) : null, badge: pm ? pm.textContent : null, dm: pm ? pm.dataset.m : null, bg: pm ? getComputedStyle(pm).backgroundColor : '',
        pre: sub ? getComputedStyle(sub, '::before').content : '', vis: !!(pr && pr.width > 4 && pr.height > 4 && getComputedStyle(pm).visibility !== 'hidden') }; }); })()"""
PILLRING_JS = r"""[...document.querySelectorAll('#tactic-btns .ptk')].map(e => { const r = e.getBoundingClientRect();
      const x0 = (r.left - wr.left) / sc, x1 = (r.right - wr.left) / sc, y0 = (r.top - wr.top) / sc, y1 = (r.bottom - wr.top) / sc;
      const nx = Math.max(x0, Math.min(105, x1)), ny = Math.max(y0, Math.min(164, y1)); return +(Math.hypot(nx - 105, ny - 164) - 105).toFixed(2); })"""
CARDS = r"""async ()=>{ const H = window.__c9ActualHUD; const R = G.battle && G.battle.result; if(!H || !R) return null;
  const tick = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const r0 = document.querySelector('#game-hud .hud-row'); const off = !!(r0 && r0.classList.contains('atk'));
  const hudBg = [...document.querySelectorAll('#game-hud .hud-row')].map(r => getComputedStyle(r).backgroundColor);
  const bk = G._curBatterName || '', mm = /^([\s\S]*)#(\d+)(?:u\d+)?$/.exec(bk), slot = mm ? +mm[2] : -1;
  const bo = (off ? R.deck1 : R.deck2).batters[slot], po = (off ? R.deck2 : R.deck1).pitcher;
  const src = c => { if(!c) return null; try{ return c.type === 'userchar' ? ucPortraitSrc(c) : portraitSrc(c.id); }catch(e){ return null; } };
  const abs = s => { try{ return new URL(s, location.href).href; }catch(e){ return s; } };
  const load = s => new Promise(res => { if(!s) return res(false); const im = new Image(); im.onload = () => res(im.naturalWidth > 0); im.onerror = () => res(false); im.src = s; setTimeout(() => res(false), 5000); });
  const B = e => { if(!e) return null; const q = e.getBoundingClientRect(); return [q.left, q.top, q.width, q.height]; };
  const read = () => [...document.querySelectorAll('#c9-matchup .c9-player-row')].map(r => { const f = r.querySelector('.c9-face'), nm = r.querySelector('.c9-player-name'), st = r.querySelector('.c9-player-stat'),
      bar = r.querySelector('.c9-stam'), fill = bar && bar.querySelector('b'), role = r.querySelector('.c9-player-role');
    const um = /url\("?(.*?)"?\)$/.exec(f ? getComputedStyle(f).backgroundImage : '');
    return { team: r.dataset.team, role: r.dataset.role, roleTxt: role ? role.textContent : '', name: nm ? nm.textContent : '', stat: st ? st.textContent : '',
      bg: f ? getComputedStyle(f).backgroundImage : '', url: um ? um[1] : null, fbox: B(f), nbox: B(nm), sbox: B(st), rbox: B(r), roleBox: B(role),
      nclip: nm ? (nm.scrollWidth > nm.clientWidth + 1 || nm.scrollHeight > nm.clientHeight + 1) : null, sclip: st ? st.scrollWidth > st.clientWidth + 1 : null,
      roleBg: role ? getComputedStyle(role).backgroundImage : '',
      fcs: f ? (cs => ({ vis: cs.visibility, op: +cs.opacity, tf: cs.transform, bs: cs.backgroundSize, disp: cs.display }))(getComputedStyle(f)) : null,
      bar: bar ? { lv: bar.dataset.lv, w: fill.getBoundingClientRect().width, W: bar.clientWidth, col: getComputedStyle(fill).backgroundColor + ' ' + getComputedStyle(fill).backgroundImage } : null }; });
  const rows = read();
  for(const r of rows){ const card = r.role === 'bat' ? bo : po; r.exp = src(card); r.expAbs = r.exp ? abs(r.exp) : null; r.cardName = card ? card.name : null; r.loaded = await load(r.url); }
  const ctx = B(document.getElementById('c9-context'));
  // 체력 단계 단위 시험 — 덱의 지금 투수 체력을 잠깐 30 · 10 으로 바꿔 다시 그리고 되돌린다(입력 대기 중이라 엔진이 안 읽는다)
  const lv = {}; const s0 = po ? po.stamina : undefined;
  if(po){ try{ for(const v of [30, 10, 46, 45, 44, 23, 22]){ po.stamina = v; H.refresh(); await tick(); await tick(); const b = document.querySelector('#c9-matchup .c9-player-row[data-role="pit"] .c9-stam');
        lv[v] = b ? { lv: b.dataset.lv, col: getComputedStyle(b.querySelector('b')).backgroundColor + ' ' + getComputedStyle(b.querySelector('b')).backgroundImage, w: b.querySelector('b').getBoundingClientRect().width, W: b.clientWidth } : null; } }
    finally { if(s0 === undefined) delete po.stamina; else po.stamina = s0; H.refresh(); await tick(); await tick(); } }
  // 타석 중 교체(검토 R4) — 덱 투수를 다른 객체로 바꿔도 이번 타석 키의 투수(지금 던지는 객체)를 그대로 보인다
  const sub = {}; if(po){ const D = off ? R.deck2 : R.deck1, keep = D.pitcher;
    try{ D.pitcher = Object.assign({}, keep, { name: keep.name + ' 교체 시험', id: 'zz_v245_sub' }); H.refresh(); await tick(); await tick();
      const r = read().find(x => x.role === 'pit'); sub.name = r ? r.name : null; sub.stat = r ? r.stat : null; sub.url = r ? r.url : null; sub.bar = !!(r && r.bar); sub.keep = keep.name; }
    finally { D.pitcher = keep; H.refresh(); await tick(); await tick(); } }
  const back = read().map(r => r.stat);
  return { off, hudBg, rows, ctx, lv, sub, back, vw: innerWidth }; }"""
CARD667 = r"""()=>{ const R = e => { if(!e) return null; const q = e.getBoundingClientRect(); return [q.left, q.top, q.width, q.height]; };
  const rows = [...document.querySelectorAll('#c9-matchup .c9-player-row')].map(r => { const n = r.querySelector('.c9-player-name');
    return { role: r.dataset.role, box: R(r), nbox: R(n), nclip: n ? (n.scrollWidth > n.clientWidth + 1) : null }; });
  const mu = document.getElementById('c9-matchup');
  return { rows, ctx: R(document.getElementById('c9-context')), dir: mu ? getComputedStyle(mu).flexDirection : null, vw: innerWidth, vh: innerHeight, mode: document.getElementById('s-game').dataset.c9Mode || '' }; }"""
HEAD320 = r"""(strs)=>{ const R = e => { if(!e) return null; const q = e.getBoundingClientRect(); return [Math.round(q.left*10)/10, Math.round(q.right*10)/10]; };
  const sg = document.getElementById('s-game'), m = document.getElementById('c9-history-more'), t = document.getElementById('c9-history-title'), c = document.getElementById('c9-history-count'), h = document.getElementById('c9-history');
  const w = t && t.querySelector('.c9-ht-w'), keep = c.textContent;
  const out = { vw: innerWidth, hist: R(h), title: t ? t.textContent : null, open: sg.classList.contains('c9-history-open'), forced: {} };
  for(const s of strs){ c.textContent = s; const hb = R(m), tb = R(t);
    out.forced[s] = { natural: m.scrollWidth, cw: m.clientWidth, tw: tb ? Math.round((tb[1] - tb[0]) * 10) / 10 : 0, wvis: w ? getComputedStyle(w).display : null, cut: tb && hb ? Math.round((tb[1] - (hb[1] - 6)) * 10) / 10 : null }; }
  c.textContent = keep; return out; }"""
def r_head320(pg):
    # v245 납품 감사 · 재감사: 접힌 이력 칸은 100vw−240 · 오른쪽 6px 에서 반원 — 폭 349 이하는 개수가 있으면 '전체 이력' 을 숨기고 개수 + '›' 만, 빈 개수(대기)는 '전체 이력 ›' 그대로.
    #   폭 320(가장 좁은 폰) · 349(숨김 끝) · 350(보임 시작, 두 자리 '노림 NN회' 여유 5px)을 잰다. 개수 글자를 잠깐 바꿔 재고 되돌린다 · 펼쳐 있으면 접고 재고 다시 편다
    tog = "()=>document.getElementById('c9-history-more').click()"
    was = pg.evaluate("()=>document.getElementById('s-game').classList.contains('c9-history-open')")
    if was: pg.evaluate(tog); pg.wait_for_timeout(300)
    vp = pg.viewport_size; res = {}
    try:
        for vw in (320, 349, 350):
            pg.set_viewport_size({"width": vw, "height": 568}); pg.wait_for_timeout(1800)
            res[vw] = pg.evaluate(HEAD320, ["16구", "123구", "노림 0회", "노림 12회", ""])
            if vw == 320: shot(pg, "phone320_head")
    finally:
        pg.set_viewport_size(vp); pg.wait_for_timeout(2500)
        if was: pg.evaluate(tog); pg.wait_for_timeout(300)
    MEAS["R2_phone320"] = res; bad = []
    for vw, c in res.items():
        for s, v in c["forced"].items():
            if v["cut"] is None or v["cut"] > 0.5 or v["natural"] > v["cw"] + 1: bad.append(f"{vw} 머리 단추 잘림 {s or '(빈 개수)'} {v}")
            if not v["tw"] > 1: bad.append(f"{vw} 머리 글자가 안 그려짐 {s or '(빈 개수)'} {v}")
            hide = vw <= 349 and s != ""
            if hide and v["wvis"] != "none": bad.append(f"{vw} — 349 이하인데 '전체 이력' 이 보인다 {s} ({v['wvis']})")
            if not hide and v["wvis"] in (None, "none"): bad.append(f"{vw} — " + ("빈 개수인데 '전체 이력' 숨김" if s == "" else f"350 이상인데 '전체 이력' 숨김 {s}") + f" ({v['wvis']})")
        if c["open"] or c["title"] != "전체 이력 ›": bad.append(f"{vw} 접힌 머리 글자 {c['title']!r} · 펼침 {c['open']}")
    ck("R2", "phone 320 · 349 · 350 이력 머리 단추(폭 349 이하 — 개수 + '›' · 빈 개수는 '전체 이력 ›') — " + " / ".join(f"{vw}: 칸 {c['hist']} " + " · ".join(f"{s or '빈'} {v['natural']}/{v['cw']}" for s, v in c["forced"].items()) for vw, c in res.items()), not bad, "; ".join(bad))
def r_card667(pg):
    # v245(검토 2차 css-r2-0): 폭 600~699 가로(667×375)는 대결 상자가 좁아 카드를 쌓는다 — 다섯 기본 화면은 옛 미디어와 새 미디어가 같은 결과라 따로 잰다. 잰 뒤 되돌린다
    pg.evaluate("()=>setSpeed(3)"); okf = wait_mode(pg, "fan", 120); pg.evaluate("()=>setSpeed(1)")
    vp = pg.viewport_size
    pg.set_viewport_size({"width": 667, "height": 375}); pg.wait_for_timeout(1800)
    try: c = pg.evaluate(CARD667); shot(pg, "land667_cards")
    finally: pg.set_viewport_size(vp); pg.wait_for_timeout(2500)
    MEAS["R13_land667"] = c; bad = []
    rows = {r["role"]: r for r in c["rows"]}
    b, p = rows.get("bat"), rows.get("pit")
    if not okf: bad.append("부채꼴 상태 미도달")
    if not (b and p): bad.append(f"카드 {list(rows)}")
    else:
        if not (p["box"][1] >= b["box"][1] + b["box"][3] - 0.5): bad.append(f"가로 600~699 나란히 — 타자 {[round(x) for x in b['box']]} · 투수 {[round(x) for x in p['box']]}")
        for k, r in rows.items():
            if r["nclip"] or not r["nbox"] or r["nbox"][2] <= 20: bad.append(f"이름 칸 {k} {r['nbox'] and [round(x) for x in r['nbox']]} 잘림 {r['nclip']}")
    ck("R13", f"land 667×375 대결 카드(폭 600~699 가로 — 쌓기) — {c['dir']} · 상자 폭 {c['ctx'] and round(c['ctx'][2])} · {c['mode']}", not bad, "; ".join(bad))
def r_cards(pg, name, tag):
    c = pg.evaluate(CARDS); MEAS[f"R13_{name}_{tag}"] = c; bad = []
    if not c: ck("R13", f"{name} 대결 카드({tag})", False, "측정 불가"); return
    rows = {r["role"]: r for r in c["rows"]}
    if set(rows) != {"bat", "pit"} or len(c["rows"]) != 2: bad.append(f"카드 {[r['role'] for r in c['rows']]}")
    want_team = {"bat": "user" if c["off"] else "ai", "pit": "ai" if c["off"] else "user"}
    team_bg = {"user": c["hudBg"][0] if c["hudBg"] else None, "ai": c["hudBg"][1] if len(c["hudBg"]) > 1 else None}
    for k, r in rows.items():
        if r["team"] != want_team[k]: bad.append(f"팀 {k} {r['team']} ≠ {want_team[k]}(공격 {c['off']})")
        elif not team_bg[r["team"]] or team_bg[r["team"]] not in r["roleBg"]: bad.append(f"팀 색 {k} 배지 {r['roleBg'][:60]} · 점수판 {team_bg[r['team']]}")
        if r["roleTxt"] != ("타자" if k == "bat" else "투수"): bad.append(f"배지 글자 {r['roleTxt']}")
        if not r["exp"] or r["url"] != r["expAbs"]: bad.append(f"얼굴 {k} {str(r['url'])[:60]} ≠ 카드 원화 {str(r['expAbs'])[:60]}")
        elif not r["loaded"]: bad.append(f"얼굴 {k} 그림 로드 실패")
        fc = r.get("fcs") or {}
        if not (fc.get("disp") != "none" and fc.get("vis") == "visible" and (fc.get("op") or 0) > 0.9): bad.append(f"얼굴 {k} 안 보임 {fc}")
        if fc.get("tf") not in ("none", None): bad.append(f"얼굴 {k} 변형(뒤집기 · 기울임 금지) {fc.get('tf')}")
        if "auto" not in (fc.get("bs") or ""): bad.append(f"얼굴 {k} 비율 깨짐(background-size {fc.get('bs')})")
        if "#" in r["name"] or r["name"] != r["cardName"]: bad.append(f"이름 {k} {r['name']!r} ≠ 카드 {r['cardName']!r}")
        if not r["stat"]: bad.append(("타자 성적 빈칸" if k == "bat" else "투수 성적 빈칸"))
        if r["nclip"]: bad.append(f"이름 잘림 {k} {r['name']}")
        if r["sclip"]: bad.append(f"성적 잘림 {k} {r['stat']}")
        rb = r["rbox"]
        for nm in ("fbox", "nbox", "sbox", "roleBox"):
            b = r[nm]
            if b and not (rb[0] - 0.5 <= b[0] and b[0] + b[2] <= rb[0] + rb[2] + 0.5 and rb[1] - 0.5 <= b[1] and b[1] + b[3] <= rb[1] + rb[3] + 0.5): bad.append(f"카드 밖 {k} {nm}"); break
        ib = lambda a, b: bool(a and b) and min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]) > 0.5 and min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]) > 0.5
        for a, b2 in (("fbox", "nbox"), ("fbox", "sbox"), ("nbox", "sbox"), ("roleBox", "nbox")):
            if ib(r[a], r[b2]): bad.append(f"겹침 {k} {a}×{b2}"); break
        cx = c["ctx"]
        if cx and not (cx[0] - 0.5 <= rb[0] and rb[0] + rb[2] <= cx[0] + cx[2] + 0.5): bad.append(f"카드가 대결 상자 밖 {k}")
    if "bat" in rows and rows["bat"]["bar"]: bad.append("타자 카드에 체력 막대")
    p = rows.get("pit")
    if p:
        m = re.search(r"체력 (\d+)%", p["stat"] or "")
        if not p["bar"]: bad.append("투수 체력 막대 없음")
        elif not m: bad.append(f"투수 성적 줄에 체력 없음 {p['stat']}")
        else:
            s = int(m.group(1)); fr = p["bar"]["w"] / max(1, p["bar"]["W"]) * 100
            if abs(fr - s) > 2: bad.append(f"체력 막대 {fr:.1f}% ≠ 성적 줄 {s}%")
            want = "low" if s <= 22 else "tired" if s < 45 else "ok"
            if p["bar"]["lv"] != want: bad.append(f"체력 단계 {p['bar']['lv']} ≠ {want}({s})")
    lv = c.get("lv") or {}
    l30, l10 = lv.get("30") or lv.get(30), lv.get("10") or lv.get(10)
    # 경계 — 엔진 식: 45 미만 구위 하락(fatigue) · 22 이하 AI 교체
    WANT = {46: "ok", 45: "ok", 44: "tired", 23: "tired", 22: "low"}
    got = {v: (lv.get(str(v)) or lv.get(v) or {}).get("lv") for v in WANT}
    if got != WANT: bad.append(f"체력 단계 경계 {got} ≠ {WANT}")
    sb = c.get("sub") or {}
    if p and not (sb.get("name") == sb.get("keep") and sb.get("stat") and sb.get("url") == p.get("url") and sb.get("bar")): bad.append(f"타석 중 교체 — 투수 카드 {sb} (지금 던지는 {sb.get('keep')} 그대로여야)")
    if not (l30 and l10): bad.append(f"체력 단계 단위 시험 표본 없음 {lv}")
    else:
        if l30["lv"] != "tired" or l10["lv"] != "low": bad.append(f"체력 단계 30→{l30['lv']} · 10→{l10['lv']}")
        if l30["col"] == l10["col"] or (p and p["bar"] and p["bar"]["col"] in (l30["col"], l10["col"]) and p["bar"]["lv"] == "ok"): bad.append(f"체력 단계 색이 같다 {l30['col'][:40]} / {l10['col'][:40]}")
        if abs(l30["w"] / max(1, l30["W"]) * 100 - 30) > 2: bad.append(f"체력 막대(30) {l30['w']}/{l30['W']}")
    if c.get("back") != [r["stat"] for r in c["rows"]]: bad.append(f"단위 시험 뒤 되돌림 실패 {c.get('back')}")
    ck("R13", f"{name} 대결 카드({tag}) — 팀 {[(k, r['team']) for k, r in rows.items()]} · 얼굴 = 카드 원화 · 체력 {p and p['bar'] and p['bar']['lv']} · 단계 30/10 → {l30 and l30['lv']}/{l10 and l10['lv']}",
       not bad, "; ".join(bad)[:400])
def r_hud(pg, name, tag):
    h = pg.evaluate(R_HUD)
    rows = h["rows"]; bad = []
    if rows and rows[0]["atk"] != (tag == "공격"): bad.append(f"▶ 줄 — 유저 줄 공격 {rows[0]['atk']} · 측정 {tag}")
    a1, a2 = (h["av"] + [None, None])[:2]
    if not (a1 and (a1["img"] or (a1["txt"] or "").strip())): bad.append(f"로고1 빈 칸 {a1}")
    if not (a2 and (a2["ball"] or a2["txt"] == "AI")): bad.append(f"로고2 {a2}")
    if h.get("mb") is not None and abs(h["mb"] - h["hb"]) > 2: bad.append(f"메뉴 아래끝 {h['mb']:.1f} ≠ 점수판 {h['hb']:.1f}")
    if h["h"] > 60: bad.append(f"높이 {h['h']}")
    if any(not (r["tn"] or "").strip() for r in rows): bad.append("팀 이름 빈칸 " + str([r["tn"] for r in rows]))   # v244(V2-02)
    if len(rows) != 2 or rows[0]["bg"] != "rgb(168, 38, 47)" or rows[1]["bg"] != "rgb(29, 79, 158)": bad.append("팀 색 " + str([r["bg"] for r in rows]))
    if sum(1 for r in rows if r["atk"]) != 1 or any((r["arrow"] > 0.5) != r["atk"] for r in rows): bad.append("▶ " + str([(r["atk"], r["arrow"]) for r in rows]))
    if not all(a and a["w"] >= 15 for a in h["av"]): bad.append("로고 " + str(h["av"]))
    if len(h["cnt"]) != 3 or any(c["num"] != str(c["on"]) or c["dotVis"] for c in h["cnt"]): bad.append("BSO " + str([(c["lbl"], c["num"], c["on"], c["dotVis"]) for c in h["cnt"]]))
    YEL = "rgb(255, 210, 60)"   # v245: 점유 베이스 = #ffd23c(중계 화면 노랑) · 빈 베이스는 노랑 아님
    for r in h["rects"]:
        if (r["attr"] == "#ffd700") != (r["fill"] == YEL): bad.append("베이스 " + str(r)); break
    if h.get("forced") != YEL: bad.append(f"베이스 — 점유로 세운 칸 색 {h.get('forced')} ≠ {YEL}")
    pn = h.get("panel") or {}
    if not (pn.get("b") and pn.get("a")): bad.append(f"판 — 비스듬한 점수판 판 없음 {pn}")
    if pn.get("rn") != "rgba(5, 9, 17, 0.82)": bad.append(f"점수 칸 색 {pn.get('rn')}")
    mn = pn.get("menu") or {}
    if not (mn.get("b") and "drop-shadow" in (mn.get("f") or "") and mn.get("mbg") == "none"): bad.append(f"메뉴 판 · 그림자 {mn}")
    # v245 납품 감사: 누를 때 전역 누름 밝기(brightness 1.1)가 그림자와 함께 살아 있다 — 클릭 없이 :active 만 CDP 로 강제하고 되돌린다
    cdp = nid = None
    try:
        cdp = pg.context.new_cdp_session(pg); cdp.send("DOM.enable"); cdp.send("CSS.enable")
        nid = cdp.send("DOM.querySelector", {"nodeId": cdp.send("DOM.getDocument", {"depth": 0})["root"]["nodeId"], "selector": "#c9-menu-toggle"})["nodeId"]
        F = "()=>getComputedStyle(document.getElementById('c9-menu-toggle')).filter"
        cdp.send("CSS.forcePseudoState", {"nodeId": nid, "forcedPseudoClasses": ["active"]}); pg.wait_for_timeout(450)   # filter 전환(transition)이 끝난 값을 읽는다
        fa = pg.evaluate(F)
        cdp.send("CSS.forcePseudoState", {"nodeId": nid, "forcedPseudoClasses": ["active", "focus-visible"]}); pg.wait_for_timeout(450)   # v245 재감사: 키보드 포커스 중 누름(Space)
        fk = pg.evaluate(F)
        cdp.send("CSS.forcePseudoState", {"nodeId": nid, "forcedPseudoClasses": []}); pg.wait_for_timeout(450)
        fb = pg.evaluate(F)
        h["menuPress"] = [fa, fk, fb]
        if not ("drop-shadow" in fa and "brightness(1.1)" in fa and "brightness" not in fb): bad.append(f"메뉴 누름 밝기 {fa!r} → 뗀 뒤 {fb!r}")
        if not ("drop-shadow" in fk and "brightness(1.35)" in fk): bad.append(f"메뉴 키보드 누름 밝기 {fk!r}(포커스 밝기 1.35 그대로여야)")
    except Exception as ex: bad.append(f"메뉴 누름 측정 실패 {ex!r}"[:200])
    finally:   # v245 재감사: 강제한 뒤 예외가 나도 강제를 풀고 세션을 닫는다(뒤 측정 오염 방지)
        if cdp is not None:
            if nid is not None:
                try: cdp.send("CSS.forcePseudoState", {"nodeId": nid, "forcedPseudoClasses": []})
                except Exception: pass
            try: cdp.detach()
            except Exception: pass
    LC = ["rgb(74, 222, 128)", "rgb(250, 204, 21)", "rgb(248, 113, 113)"]
    if [c.get("lc") for c in h["cnt"]] != LC: bad.append(f"B·S·O 글자 색 {[c.get('lc') for c in h['cnt']]}")
    rowR = max(r["box"][0] + r["box"][2] for r in rows)
    if not (h["inn"][0] >= rowR - 0.5 and h["cntBox"][0] >= rowR - 0.5 and h["bases"][0] >= max(h["inn"][0] + h["inn"][2], h["cntBox"][0] + h["cntBox"][2]) - 0.5): bad.append("칸 순서")
    MEAS[f"R1_{name}_{tag}"] = h
    ck("R1", f"{name} 점수판({tag}) — 높이 {h['h']} · {h['innTxt']} · " + " ".join(f"{c['lbl']}{c['num']}" for c in h["cnt"]) + " · 팀 색 · 로고 · ▶ · 베이스 노랑 · 비스듬한 판 · 점수 칸 · B·S·O 색", not bad, "; ".join(bad)[:300])
def r_fan(pg, name, g, okf=True):
    if not okf or g.get("mode") != "fan":
        ck("R2", f"{name} 공격 측정 — 부채꼴 상태가 아니다({g.get('mode')})", False, "측정 미도달"); return
    r_hud(pg, name, "공격"); r_cards(pg, name, "공격")
    c = pg.evaluate(R_CHIP); MEAS[f"R2_{name}"] = c; bad = []
    its = c["items"]
    if not its: bad.append("칩 0개")
    hmax = max([i["h"] for i in its] or [0])
    if hmax > 23: bad.append(f"칩 높이 {hmax}")
    if c["listH"] > 24: bad.append(f"목록 높이 {c['listH']}")
    rows_vis = len(set(i["top"] for i in its))
    if rows_vis > 1: bad.append(f"한 줄 아님 — 줄 {rows_vis}")
    over = c["sw"] > c["cw"] + 1
    if over and c["ovx"] not in ("auto", "scroll"): bad.append(f"넘치는데 밀어 볼 수 없음 overflow-x={c['ovx']}")
    # v244(2차 재검토 F1 · V2-01): 넓은 화면도 칩 3개가 다 보이고, 접힌 칸 폭이 1차 값(가로 350 · PC 414 = 대결 상자 · 710 320)이다
    EXP_HW = {"land": 350, "pc": 414, "e710": 342}   # v244 최종 · 검토 6차: 710 은 세 자리 번호 긴 칩 3개(340px)가 들어가게 342
    if name in EXP_HW and c["full"] < min(3, len(its)): bad.append(f"칩이 덜 보임 {c['full']} < {min(3, len(its))}(칸 {c['histW']:.0f})")
    if name in EXP_HW and abs(c["histW"] - EXP_HW[name]) > 2: bad.append(f"이력 칸 폭 {c['histW']:.0f} ≠ {EXP_HW[name]}")
    if name == "pc" and abs(c["histW"] - c["ctxW"]) > 2: bad.append(f"이력 칸 폭 {c['histW']:.0f} ≠ 대결 상자 {c['ctxW']:.0f}")
    u = pg.evaluate(CHIP_UNIT); MEAS[f"R2u_{name}"] = u
    if not u: bad.append("단위 시험 불가(__c9R2 없음)")
    else:
        # v245: 머리 단추는 늘 보인다(펼침 · 좁힘 · 넓힘) · 흐림은 리사이즈를 따른다(넓히면 꺼지고 좁혀 넘치면 켜진다)
        if not (u["openShown"] and u.get("narrowShown") and u.get("wideShown")): bad.append(f"머리 단추가 숨는다 — 펼침 {u['openShown']} · 좁힘 {u.get('narrowShown')} · 넓힘 {u.get('wideShown')}")
        if not (u.get("narrowOver") and u.get("wideOver") is False): bad.append(f"단위 시험 표본 실패 — 좁힘 넘침 {u.get('narrowOver')} · 넓힘 넘침 {u.get('wideOver')}")
        else:
            if u.get("wideOvf"): bad.append("넓혀도 흐림이 남는다(안 넘침)")
            if not u.get("narrowOvf"): bad.append("리사이즈로 넘쳐도 흐림이 안 생긴다")
        if u.get("ovfStart") is not None and not (u["ovfStart"] and not u["ovfEnd"]): bad.append(f"끝까지 밀어도 흐림 — 처음 {u['ovfStart']} · 끝 {u['ovfEnd']}")
        if name == "phone" and u.get("ovfStart") is None: bad.append("흐림 시험 표본 없음(폰 띠가 안 넘침)")
        if u.get("rebuildLeft") is not None and not (u.get("endLeft", 0) > 0 and u["rebuildLeft"] == 0): bad.append(f"새 칩 가려짐 — 밀어 둔 {u.get('endLeft')} → 다시 그린 뒤 {u['rebuildLeft']}")
        if name in EXP_HW:   # v244(검토 6차): 세 자리 번호(100구 이상) 긴 칩 3개
            w3 = u.get("wide3")
            if not w3: bad.append("세 자리 번호 칩 시험 표본 없음(칩 0개 또는 펼친 상태)")
            elif not w3["fit"]: bad.append(f"세 자리 번호 긴 칩 3개가 안 들어감 — 띠 {w3['sw']} > 칸 {w3['cw']} · 칩 {w3['w']}")
    c2 = pg.evaluate(R_CHIP)
    hd = c2.get("head") or {}; MEAS[f"R2h_{name}"] = hd
    if not hd: bad.append("머리 단추 없음")
    else:
        if not (hd["inC"] and hd["inT"]): bad.append(f"머리 단추 밖 개수 {hd['inC']} · 글자 {hd['inT']}")
        if not re.fullmatch(r"\d+구", hd["count"] or ""): bad.append(f"개수 글자 {hd['count']!r}")
        if hd["title"] != "전체 이력 ›": bad.append(f"단추 글자 {hd['title']!r}")
        if hd.get("wvis") in (None, "none") or not (hd.get("wwid") or 0) > 1: bad.append(f"'전체 이력' 숨김(폭 {c2['vw']} — 350 이상은 보여야) {hd.get('wvis')} · 폭 {hd.get('wwid')}")   # v245 재감사: 숨김 검사의 반대 방향
        if hd["cb"] and hd["tb"] and not (hd["cb"][0] + hd["cb"][2] <= hd["tb"][0] + 0.5): bad.append(f"개수 → 글자 순서 아님 {hd['cb']} {hd['tb']}")
        for k in ("cb", "tb"):
            b = hd[k]; mb = hd["mb"]
            if b and not (mb[0] - 0.5 <= b[0] and b[0] + b[2] <= mb[0] + mb[2] + 0.5 and mb[1] - 0.5 <= b[1] and b[1] + b[3] <= mb[1] + mb[3] + 0.5): bad.append(f"머리 단추 밖으로 나옴 {k} {b} ⊄ {mb}"); break
        if hd["clip"]: bad.append("머리 단추 글자 잘림")
        if not hd["hit"]: bad.append("머리 단추 자리가 다른 요소에 덮임")
        if not (hd["ae"] == "false" and (hd["aria"] or "") == f"{hd['count']} 전체 이력 — 지난 투구 누적"): bad.append(f"읽어 주기 {hd['aria']!r} · 펼침 {hd['ae']}")
    if c2["moreShown"]:
        mb = pg.evaluate("()=>{ const r = document.getElementById('c9-history-more').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
        pg.mouse.click(mb[0], mb[1]); pg.wait_for_timeout(400); co = pg.evaluate(R_CHIP)
        if not (co["open"] and co["moreShown"]): bad.append(f"누른 뒤 펼침 {co['open']} · 접기 단추 {co['moreShown']}")
        ho = co.get("head") or {}
        if not (ho.get("title") == "접기 ‹" and ho.get("ae") == "true" and (ho.get("aria") or "") == f"{ho.get('count')} 접기 — 지난 투구 누적"): bad.append(f"펼친 뒤 머리 단추 {ho.get('title')!r} · {ho.get('ae')} · {ho.get('aria')!r}")
        if name in ("phone", "short") and co["histW"] < min(290, co["vw"] - 24) - 1: bad.append(f"펼친 폭 {co['histW']:.0f} < {min(290, co['vw'] - 24)}")
        if name in EXP_HW and abs(co["histW"] - EXP_HW[name]) > 2: bad.append(f"펼친 폭 {co['histW']:.0f} ≠ {EXP_HW[name]}")
        if co["moreShown"]:
            mb = pg.evaluate("()=>{ const r = document.getElementById('c9-history-more').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
            pg.mouse.click(mb[0], mb[1]); pg.wait_for_timeout(400)
        if pg.evaluate(R_CHIP)["open"]: bad.append("다시 눌러도 안 접힌다")
    else:
        MEAS[f"R2_{name}_noopen"] = True
    for i in its:
        if i["c"] != i["course"]: bad.append(f"data-c {i['c']}≠{i['course']}"); break
        if i["c"] in CHIP_COLOR and i["color"] != CHIP_COLOR[i["c"]]: bad.append(f"코스 색 {i['c']} {i['color']}"); break
        if i["sw"] > i["cw"] + 1: bad.append(f"칩 글자 넘침 {i['sw']}>{i['cw']}"); break
    if not c["moreShown"]: bad.append("머리 단추가 숨는다(접힌 상태)")
    ck("R2", f"{name} 이력 칩 — {len(its)}개 · 한 줄 {rows_vis} · 높이 ≤ {hmax:.0f} · 다 보이는 칩 {c['full']} · 넘침 {over} · 코스 색", not bad, "; ".join(bad))
    t = pg.evaluate("()=>document.getElementById('tactic-panel').innerText")
    b3 = (["제목 글자가 보인다"] if ("노림 (이 투구)" in t or "투구 선택" in t) else []) + ([] if "지켜보기" in t else ["부채꼴 아님(지켜보기 없음)"])
    ck("R3", f"{name} 공격 부채꼴에 반원 제목 없음", not b3, "; ".join(b3) + " — " + t[:80].replace("\n", " "))
    if name == "phone":
        av = pg.evaluate(AVIMG); MEAS["R1_avatar"] = av
        ck("R1", f"{name} 프사 그림 — 배트 프사면 로고1 에 그림 · 야구공 프사면 로고2 = 'AI' · 팀 이름 그대로 {av and av.get('names')}",
           bool(av) and av["img"] and av["nw"] > 0 and av["av2ball"] and av["ballAv2"] == "AI" and all((x or '').strip() for x in (av.get('names') or [None])), f"프사 {av}")
    if name in ("phone", "pc"):
        tg = pg.evaluate(TOOLS_GAP); MEAS[f"R1_{name}_tools"] = tg
        ck("R1", f"{name} 메뉴 판이 메뉴 단추 아래로 띄워짐(2차 재검토 R3-CSS-03) — {tg}", bool(tg) and tg["open"] and tg["th"] > 0 and tg["gap"] >= 4, f"메뉴 판 간격 {tg}")
    cl = pg.evaluate(R_CLAMP); MEAS[f"R9_{name}"] = cl
    ck("R9", f"{name} 경기 창이 외야수 제자리를 가두지 않음(R2-01) — {cl}", bool(cl) and all(abs(v) < 0.5 for v in cl.values()), f"경기 창이 끌어당김 {cl}")
    lv = pg.evaluate(R_LBLVIS); MEAS[f"R10_{name}"] = lv
    b10 = []
    if not lv: b10.append("측정 불가")
    else:
        if lv["bad"]: b10.append(f"가려진 야수 그려짐 {lv['bad']}")
        if name in ("phone", "short") and lv["n"] < 1: b10.append("가려진 야수 표본 0")
        if lv.get("missing"): b10.append(f"보이는 야수 안 그려짐 {lv['missing']}")   # v244(2차 재검토 F6) — 반대 방향
        if lv.get("clear", 0) < 3: b10.append(f"보이는 야수 표본 {lv.get('clear')}")
    if name == "phone":
        hc = pg.evaluate(HUDCLAMP); MEAS["R10_hudclamp"] = hc
        if not (hc and hc["clampN"] and hc["below"] is False and hc["under"] is True): b10.append(f"점수판 아래 칩 {hc}")   # v244(R2B-01)
        if not (hc and hc.get("offtop") is True): b10.append(f"화면 위로 나간 칩 그림 {hc and hc.get('offtop')}")   # v244(검토 ui-2)
    ck("R10", f"{name} 이름표 — 가려진 야수는 안 그림(D1 · D7) · 보이는 야수는 그림 — 가려진 {lv and lv['n']}명 · 보이는 {lv and lv.get('clear')}명 · 그려진 {lv and lv['drawn']}", not b10, "; ".join(b10)[:400])
    if name == "phone":
        rf = pg.evaluate(REFIT); MEAS["R12"] = rf
        b12 = []
        if not rf: b12.append("측정 불가")
        else:
            if not (rf["a"]["idleOn"] and rf["a"]["cdur"] > 0): b12.append(f"트윈 안 걸림 {rf['a']}")
            if not rf["b"]["cdur"] > 0: b12.append(f"리사이즈가 트윈을 끊음 {rf['b']}")
            elif abs(rf["b"]["tgt"] - rf["z0"] * 1.4) >= 0.01: b12.append(f"연출 목표가 바뀜 {rf['b']}")
        ck("R12", f"{name} 확대 트윈 중 리사이즈에 트윈이 안 끊김(R2-08)", not b12, "; ".join(b12))
        # v244(R2B-02): 아이들로 가는 트윈 도중 실제 창 크기 변경 → 끝나면 새 크기의 아이들
        ra = pg.evaluate(REFIT2_A); vw0 = pg.viewport_size
        pg.set_viewport_size({"width": vw0["width"] - 30, "height": vw0["height"]}); pg.wait_for_timeout(3400)
        rb = pg.evaluate(REFIT2_B); MEAS["R12_real"] = {"a": ra, "b": rb}
        pg.set_viewport_size(vw0); pg.wait_for_timeout(1600)
        pg.evaluate("()=>{ if(typeof camToIdle === 'function') camToIdle(1); }"); pg.wait_for_timeout(300)
        b12b = []
        if not (ra and ra["cdur"] > 0 and ra["idleTw"]): b12b.append(f"아이들 트윈 안 걸림 {ra}")
        if not (rb and rb["cw1"] != (ra or {}).get("cw0")): b12b.append(f"캔버스 폭 그대로 {ra and ra.get('cw0')} → {rb and rb.get('cw1')}")
        elif not (rb["cdur"] <= 0 and abs(rb["z"] - rb["iz"]) < 0.01 and abs(rb["dx"]) < 1.5 and abs(rb["dy"]) < 1.5): b12b.append(f"새 아이들 아님 {rb}")
        r2 = (rb or {}).get("rf2") or {}; ra2, rb2 = r2.get("b") or {}, r2.get("a")   # v244(검토 ui-3): 트윈 시작점도 같은 비율로
        if not (rb2 and rb2.get("cdur", 0) > 0 and ra2.get("cw")): b12b.append(f"시작점 표본 없음 {r2}")
        else:
            k = rb2["cw"] / ra2["cw"]
            if abs(rb2["x0"] - ra2["x0"] * k) > 1 or abs(rb2["y0"] - ra2["y0"] * k) > 1: b12b.append(f"시작점이 옛 크기 — 폭 비 {k:.4f} · x0 {ra2['x0']:.1f}→{rb2['x0']:.1f} · y0 {ra2['y0']:.1f}→{rb2['y0']:.1f}")
        ck("R12", f"{name} 아이들 트윈 중 실제 창 크기 변경 → 끝난 뒤 새 크기의 아이들(2차 재검토 R2B-02) — 캔버스 {ra and ra.get('cw0')} → {rb and rb.get('cw1')}", not b12b, "; ".join(b12b))
    # R4 문자중계
    w = pg.evaluate(R_CW); MEAS[f"R4_{name}"] = w; bad = []
    if w["labVis"] or w["hasTitle"]: bad.append(f"제목 글자가 보인다 — {w['vtxt']}")
    if w["wr"]["h"] > 80: bad.append(f"상자 높이 {w['wr']['h']:.0f}")   # v246(38차): 3줄
    wr, br, cm = w["wr"], w["br"], w["cm"]
    if not (br and br["w"] >= 24 and wr["x"] - 0.5 <= br["x"] and br["x"] + br["w"] <= wr["x"] + wr["w"] + 0.5 and wr["y"] - 0.5 <= br["y"] and br["y"] + br["h"] <= wr["y"] + wr["h"] + 0.5): bad.append(f"단추 {br}")
    if cm and br and cm["x"] + cm["w"] > br["x"] + 1: bad.append(f"글이 단추 밑으로 {cm['x'] + cm['w']:.0f}>{br['x']:.0f}")
    if not (1 <= w["lines"] <= 3): bad.append(f"보이는 줄 {w['lines']}")
    if not (w.get("chev") and w["chev"]["w"] > 0 and w["chev"]["bt"] > 0): bad.append(f"펼치기 화살표 없음 {w.get('chev')}")
    if not w.get("hitL"): bad.append("누르는 자리 — 화살표 왼쪽 6px 가 단추가 아니다")
    h44 = w.get("hit44") or {}
    if not (h44.get("below") and h44.get("left") and h44.get("corner")): bad.append(f"44px 누르는 자리가 잘림 {h44}")   # v244(R3-CSS-04)
    opened = closed = None
    if br:
        pg.mouse.click(br["x"] + br["w"] / 2, br["y"] + br["h"] / 2); pg.wait_for_timeout(450); w2 = pg.evaluate(R_CW)
        opened = (w2["open"], round(w2["wr"]["h"]))
        b2 = w2["br"]; pg.mouse.click(b2["x"] + b2["w"] / 2, b2["y"] + b2["h"] / 2); pg.wait_for_timeout(450); w3 = pg.evaluate(R_CW)
        closed = (w3["open"], round(w3["wr"]["h"]))
        if not (opened[0] and opened[1] > 150 and not closed[0] and closed[1] <= 80): bad.append(f"펼침 {opened} → 접힘 {closed}")
    ck("R4", f"{name} 문자중계 — 제목 없음 · 높이 {wr['h']:.0f} · 보이는 줄 {w['lines']} · 단추로 펼침 {opened} · 접힘 {closed}", not bad, "; ".join(bad))
    # R6 이름표
    pcv = name in ("pc", "e710")
    l1 = pg.evaluate(R_LBL); MEAS[f"R6_{name}_1"] = l1
    if pcv:
        pg.evaluate("()=>zoomIn()"); pg.wait_for_timeout(900); z2 = pg.evaluate("()=>document.getElementById('zoom-lv').textContent")
        l2 = pg.evaluate(R_LBL); MEAS[f"R6_{name}_2"] = l2
        pg.evaluate("()=>zoomOut()"); pg.wait_for_timeout(900)
        h1, h2 = _med(l1.get("heights") or []), _med(l2.get("heights") or [])
        b6 = []
        if not (l1["canvas"] and l1.get("disp") != "none" and l1.get("ir") == "auto" and abs(l1["cw"] - l1["ccw"] * l1["dpr"]) <= 1):
            b6.append(f"캔버스={l1.get('canvas')} 그리기={l1.get('ir')} 버퍼={l1.get('cw')} css={l1.get('ccw')}")
        if not (l1["L"] and l1["L"]["n"] >= 6 and (l1["L"]["drawn"] or 0) >= 6 and l2["L"] and l2["L"]["n"] >= 6): b6.append(f"표본 {l1.get('L')} / {l2.get('L')}")
        if not (h1 and h2 and abs(h1 - h2) <= 1 and 14 <= h1 <= 20): b6.append(f"칩 높이 {h1} / {h2}")
        if l1["canvas"] and not (l1.get("z", 0) > (l1.get("fz") or 0)): b6.append(f"층 z {l1.get('z')} ≤ 어둡게 하는 층 {l1.get('fz')}")
        fx = pg.evaluate(FXLBL); MEAS[f"R6_{name}_fx"] = fx
        if not (fx and fx["a"]["fx"] and fx["a"]["drawn"] == 0 and (fx["b"]["drawn"] or 0) >= 6): b6.append(f"연출 중 이름표 {fx}")
        fl = pg.evaluate(FLOATLBL); MEAS[f"R6_{name}_float"] = fl   # v244(R2B-03)
        if not (fl and not fl.get("none") and not fl["fx"] and fl["flt"] >= 1 and (fl["d1"] or 0) >= (fl["d0"] or 0) - 2 and (fl["d1"] or 0) >= 5): b6.append(f"떠오르는 글자 위 칩 {fl}")
        ck("R6", f"{name} PC 이름표 겹 캔버스 — 이름표 {l1['L'] and l1['L']['n']}개(그림 {l1['L'] and l1['L'].get('drawn')}) · 칩 높이 {g.get('zoomLv')} {h1} / {z2} {h2}px · 층 {l1.get('z')}>{l1.get('fz')}",
           not b6, "; ".join(b6))
    else:
        ok = (not l1["canvas"]) or l1.get("disp") == "none"
        ck("R6", f"{name} 폰은 이름표 겹 캔버스를 안 쓴다(구장 캔버스에 그대로)", ok, str(l1)[:200])
    # R7 PC 시점
    if pcv:
        waited = False
        for _ in range(30):
            if pg.evaluate("()=>Math.abs(camZoom - idleZoom()) < 0.005 && _camIdleOn"): waited = True; break
            pg.wait_for_timeout(150)
        gg = pg.evaluate(GEOM)
        cv_ = gg["canvas"]; hexp = cv_["h"] - gg["gh"]; plate = gg["marks"]["plate"]; cat = gg["spr"].get("catcher"); cw = gg["boxes"]["cw"]
        frac = (plate[1] - cv_["y"]) / hexp
        b7 = []
        if not waited: b7.append("아이들 대기 실패")   # 진단값은 MEAS R7_* diag
        if gg["zoomLv"] != "250%": b7.append(f"배율 {gg['zoomLv']}")
        if not (0.80 <= frac <= 0.885): b7.append(f"홈 자리 벗어남 {frac:.3f}")
        if not (cat and cw and cat[1] + 4 <= cw["y"]): b7.append("포수 발이 중계 상자에 붙음")
        diag = pg.evaluate("()=>({ cz: camZoom, idle: idleZoom(), on: _camIdleOn, cdur: _cdur, tz: _camTgtZ, uz: userZoom, mode: document.getElementById('s-game').dataset.c9Mode || '', cl: (document.querySelector('#commentary .cl:first-child') || {}).textContent || '' })")   # v245: 아이들 대기 실패 진단
        MEAS[f"R7_{name}"] = {"frac": frac, "catcher": cat, "cwTop": cw and cw["y"], "zoom": gg["zoomLv"], "waited": waited, "diag": diag}
        ck("R7", f"{name} PC 시점 — {gg['zoomLv']} · 홈 자리 {frac:.3f}(노출 높이 비) · 포수 발 {cat and round(cat[1])} · 중계 위끝 {cw and round(cw['y'])}", not b7, "; ".join(b7))
def r_pitch(pg, name, gf, gp, sig_f, sig_p):
    r_hud(pg, name, "수비"); r_cards(pg, name, "수비")
    t = pg.evaluate("()=>document.getElementById('tactic-panel').innerText")
    b3 = (["제목 글자가 보인다"] if ("노림 (이 투구)" in t or "투구 선택" in t) else []) + ([] if "전력투구" in t else ["투구 반원 아님(전력투구 없음)"])
    ck("R3", f"{name} 수비 투구에 반원 제목 없음", not b3, "; ".join(b3) + " — " + t[:80].replace("\n", " "))
    d = pg.evaluate(r"""()=>{ const tp = document.getElementById('tactic-panel'), wrap = document.querySelector('#tactic-btns > div'); const wr = wrap.getBoundingClientRect(), tr = tp.getBoundingClientRect();
      const sc = wr.width / 210; const at = (x, y) => { const e = document.elementFromPoint(wr.left + x * sc, wr.top + y * sc); return e ? (e.closest('.ptc') ? 'ptc:' + e.closest('.ptc').dataset.c : e.closest('.ptpow') ? 'pow' : e.closest('.ptk') ? 'ptk' : (e.id || e.className || e.tagName)) : null; };
      const R = e => { const r = e.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width, h: r.height, sw: e.scrollWidth, cw: e.clientWidth, sh: e.scrollHeight, ch: e.clientHeight }; };
      const pills = [...document.querySelectorAll('#tactic-btns .ptk')].map(R); const ibb = document.querySelector('#tactic-btns .ptibb'), sub = document.getElementById('tactic-sub-btn'), pow = document.querySelector('#tactic-btns .ptpow');
      return { ow: tp.offsetWidth, oh: tp.offsetHeight, tr: { x: tr.left, y: tr.top, w: tr.width, h: tr.height }, sc,
        hit: { 몸쪽: at(34, 137), 한가운데: at(105, 99), 바깥쪽: at(176, 137), pow: at(105, 168) },
        pills, ibb: ibb ? R(ibb) : null, sub: sub && getComputedStyle(sub).display !== 'none' ? R(sub) : null, powTxt: pow ? pow.textContent : null,
        mast: PILLM(), ring: PILLRING(wr, sc) }; }""".replace("PILLM()", PILLM_JS).replace("PILLRING(wr, sc)", PILLRING_JS))
    MEAS[f"R5_{name}"] = d; bad = []
    if d["ow"] > 212 or d["oh"] > 214: bad.append(f"창 {d['ow']}×{d['oh']}")
    for k in ("몸쪽", "한가운데", "바깥쪽"):
        if d["hit"][k] != "ptc:" + k: bad.append(f"{k} 자리 → {d['hit'][k]}")
    if d["hit"]["pow"] != "pow": bad.append(f"가운데 → {d['hit']['pow']}")
    tr = d["tr"]
    def inside_tp(b): return b and tr["x"] - 0.5 <= b["x"] and b["x"] + b["w"] <= tr["x"] + tr["w"] + 0.5 and tr["y"] - 0.5 <= b["y"] and b["y"] + b["h"] <= tr["y"] + tr["h"] + 0.5
    for nm, b in [("구종", p) for p in d["pills"]] + [("거르기", d["ibb"]), ("교체", d["sub"])]:
        if b is None: continue
        if not inside_tp(b): bad.append(f"{nm} 창 밖"); break
        if b["sw"] > b["cw"] + 1 or b["sh"] > b["ch"] + 1: bad.append(f"{nm} 글자 잘림 {b['sw']}/{b['cw']} {b['sh']}/{b['ch']}"); break
    if not d["pills"]: bad.append("구종 알약 0")
    ib, sb = d["ibb"], d["sub"]
    if ib and ib["x"] > tr["x"] + 4: bad.append(f"거르기가 왼쪽 아래 구석이 아니다 x={ib['x']:.0f}")
    if sb and sb["x"] + sb["w"] < tr["x"] + tr["w"] - 4: bad.append(f"교체가 오른쪽 아래 구석이 아니다 오른끝={sb['x'] + sb['w']:.0f}")
    if ib and sb and inter(ib, sb) > 1: bad.append("거르기 × 교체 겹침")
    if not (d["powTxt"] or "").startswith("🔥 전력투구"): bad.append(f"전력투구 글자 {d['powTxt']}")
    # v245: 숙련도 배지 = 엔진 숙련도(투수 덱의 그 구종) · '숙련도' 글자 · 등급 색 / 알약이 반원 바깥 어깨에 붙는다
    for q in d.get("mast") or []:
        if q["badge"] != q["exp"] or q["dm"] != q["exp"]: bad.append(f"숙련도 {q['pt']} 배지 {q['badge']} · data-m {q['dm']} ≠ 엔진 {q['exp']}"); break
        if q["pre"] not in ("none", "normal", '""'): bad.append(f"'숙련도' 글자가 남음 {q['pre']}"); break   # v246(38차): 딱지만
        if q["exp"] in PM_BG and q["bg"] != PM_BG[q["exp"]]: bad.append(f"숙련도 {q['exp']} 색 {q['bg']}"); break
        if not q["vis"]: bad.append(f"숙련도 배지 안 보임 {q['pt']}"); break
    if not d.get("mast"): bad.append("숙련도 표본 0")
    rg = d.get("ring") or []
    if any(g < -0.5 for g in rg): bad.append(f"알약 × 반원 조각 겹침 {rg}")
    elif not rg: bad.append("알약 표본 0(반원 틈을 못 쟀다)")   # v246 2차 검토 N9: 빈 목록이면 min() 이 터진다
    elif len(rg) <= 3 and min(rg) > 14: bad.append(f"알약이 반원에서 뜸 {rg}")   # v246(38차): 같은 높이 한 줄 — 가장 가까운 틈만 '숙련도' 글자 만큼
    elif len(rg) == 4 and sorted(rg)[1] > 14: bad.append(f"알약이 반원에서 뜸(아래 줄) {rg}")
    ck("R5", f"{name} 투구 반원 — 창 {d['ow']}×{d['oh']} · 코스 세 조각 · 가운데 전력투구 · 구종 {len(d['pills'])} · 숙련도 {[q['badge'] for q in d.get('mast') or []]} · 반원 틈 {d.get('ring')} · 거르기 {bool(d['ibb'])} · 교체 {bool(d['sub'])}", not bad, "; ".join(bad))
    p4 = pg.evaluate(PT4); MEAS[f"R11_{name}"] = p4; b11 = []
    if not p4: b11.append("구종 줄 없음")
    else:
        for key in ("m3", "m4"):
            ps = p4.get(key) or []
            if not ps: b11.append(f"{key} 표본 0"); continue
            for q in ps:
                if q["sw"] > q["cw"] + 1: b11.append(f"{key} 글자 잘림 {q['t']} {q['sw']}/{q['cw']}"); break
                if q["x"] < -0.5 or q["x"] + q["w"] > p4["vw"] + 0.5 or q["y"] < -0.5: b11.append(f"{key} 화면 밖 {q['t']} x={q['x']:.0f}~{q['x'] + q['w']:.0f}"); break
                if q["infoHit"]: b11.append(f"{key} ⓘ 겹침 {q['t']}"); break
                if q["ctxHit"]: b11.append(f"{key} 대결 · 이력 상자 겹침 {q['t']}"); break
                if q["gap"] < -0.5: b11.append(f"{key} 반원 조각 겹침 {q['t']} 틈 {q['gap']}"); break
                if q["sh"] > q["ch"] + 1: b11.append(f"{key} 세로 잘림 {q['t']} {q['sh']}/{q['ch']}"); break
                if q["pm"] is False: b11.append(f"{key} 숙련도 배지가 알약 밖 · 안 보임 {q['t']}"); break
            # 뜸 — 알약마다(4개 2줄은 아래 줄만: 위 줄은 아래 줄에 얹힌다)
            if ps:
                ybot = max(round(q["y"]) for q in ps)
                near = [q for q in ps if round(q["y"]) == ybot] if key == "m4" else ps
                far = sorted(near, key=lambda q: q["gap"]) if min(q["gap"] for q in near) > 14 else []   # v246(38차): 같은 높이 한 줄 — 가장 가까운 알약만
                if far: b11.append(f"{key} 반원에서 뜸 {far[0]['t']} 틈 {far[0]['gap']}")
                if len(set(round(q["y"], 1) for q in near)) > 1: b11.append(f"{key} 높낮이 {[round(q['y'], 1) for q in near]}")
            if ps and all(q["pm"] is None for q in ps): b11.append(f"{key} 숙련도 배지 표본 없음")
        if p4.get("m4") and len(set(round(q["y"]) for q in p4["m4"])) != 2: b11.append(f"4개인데 2줄이 아니다 {[round(q['y']) for q in p4['m4']]}")
    ck("R11", f"{name} 구종 3 · 4개 알약(복제) — 글자 · 화면 · ⓘ · 상자 · 4개면 2줄(R2-04)", not b11, "; ".join(b11))
    hf, hp = sig_f.get("hist"), sig_p.get("hist"); cf, cp = sig_f.get("ctx"), sig_p.get("ctx")
    bad = []
    if not (hf and hp and abs(hf[0] - hp[0]) <= 2 and abs((hf[1] + hf[3]) - (hp[1] + hp[3])) <= 2): bad.append(f"이력 공격 {hf} · 수비 {hp}")
    tf, tq = sig_f.get("tp"), sig_p.get("tp")
    if not (tf and tq and abs((tf[0] + tf[2]) - (tq[0] + tq[2])) <= 2 and abs((tf[1] + tf[3]) - (tq[1] + tq[3])) <= 2): bad.append(f"투구 창 공격 {tf} · 수비 {tq}")
    if sig_f.get("lh") and sig_p.get("lh") and sig_f["lh"] != sig_p["lh"]: bad.append(f"줄간격 공격 {sig_f['lh']} · 수비 {sig_p['lh']}")
    # v244(2차 재검토 R3-CSS-02): 성적 줄 높이 · 줄 사이 · 안쪽 여백 · 상자 높이도 타자 차례와 같다
    if sig_f.get("slh") != sig_p.get("slh"): bad.append(f"성적 줄 공격 {sig_f.get('slh')} · 수비 {sig_p.get('slh')}")
    if sig_f.get("rg") != sig_p.get("rg"): bad.append(f"줄 사이 공격 {sig_f.get('rg')} · 수비 {sig_p.get('rg')}")
    if sig_f.get("pl") != sig_p.get("pl"): bad.append(f"안쪽 여백 공격 {sig_f.get('pl')} · 수비 {sig_p.get('pl')}")
    # v244 최종 실행 5(검토 7차 R8-1): 높이 · 폭 · 줄 수는 '같은 글자'로 비교한다 — 타자 차례 대결 상자 내용을 투수 차례 상자에 넣고 잰 값(same)이
    # 타자 차례 값과 같아야 한다. 이름 길이로 줄이 갈리는 정상 화면(최종 실행 3 짧은 폰 92/114)은 통과하고, 투수 차례만 줄바꿈 · 글자 · 폭이 다른 결함은 운다(대조 ctxwrap · ctxw)
    rows_f, rows_p, same = sig_f.get("rows"), sig_p.get("rows"), sig_p.get("same")
    if rows_f is None or rows_p is None: bad.append(f"대결 상자 줄 수 못 잼 {rows_f} · {rows_p}")
    if not (gf["dock"] or gp["dock"]):
        if not same: bad.append("같은 글자 측정 없음")
        elif cf and (abs(cf[3] - same[1]) > 1 or abs(cf[2] - same[0]) > 2 or same[2] != rows_f):
            bad.append(f"대결 상자 높이(같은 글자) 공격 {cf[2]}×{cf[3]} 줄 {rows_f} · 수비 {same[0]}×{same[1]} 줄 {same[2]}")
        if not (cf and cp and abs(cf[0] - cp[0]) <= 2 and abs(cf[2] - cp[2]) <= 2): bad.append(f"대결 상자 공격 {cf} · 수비 {cp}")
    ck("R8", f"{name} 투수 차례 자리 = 타자 차례 자리 — 이력 x {hf and hf[0]}/{hp and hp[0]} · 아래끝 {hf and hf[1] + hf[3]}/{hp and hp[1] + hp[3]} · "
             f"대결 상자 줄 {rows_f}/{rows_p} · 같은 글자 {same}", not bad, "; ".join(bad))
def r_pitch_click(pg, name):
    if not wait_mode(pg, "pitch", 60): ck("R5", f"{name} 실제 마우스로 코스를 누르면 투구가 나간다", False, "투구 선택창 미도달"); return
    pg.wait_for_timeout(500)
    pt = pg.evaluate("""()=>{ const wrap = document.querySelector('#tactic-btns > div'); const r = wrap.getBoundingClientRect(); const sc = r.width / 210;
      const x = r.left + 34 * sc, y = r.top + 137 * sc; const e = document.elementFromPoint(x, y); return { x, y, hit: e && e.closest('.ptc') ? e.closest('.ptc').dataset.c : null }; }""")
    n0 = pg.evaluate("()=>document.querySelectorAll('#commentary .cl').length")
    pg.mouse.click(pt["x"], pt["y"]); pg.wait_for_timeout(400)
    st = pg.evaluate("()=>{ const p = document.getElementById('tactic-panel'), s = document.getElementById('tactic-sub-btn'); const sv = s && getComputedStyle(s).display !== 'none' && s.getBoundingClientRect().width > 0;"
                     " return { locked: p.classList.contains('locked'), hidden: p.classList.contains('hidden'), subOp: sv ? +getComputedStyle(s).opacity : null }; }")
    ok = pt["hit"] == "몸쪽" and (st["locked"] or st["hidden"])
    if ok and st["locked"] and st["subOp"] is not None and st["subOp"] > 0.5:
        ok = False; st["잠긴"] = "잠긴 동안 교체 단추가 밝다"
    if ok:
        try: pg.wait_for_function("(n)=>document.querySelectorAll('#commentary .cl').length > n", arg=n0, timeout=30000)
        except Exception: ok = False
    ck("R5", f"{name} 실제 마우스로 몸쪽 조각을 누르면 투구가 나간다(잠김 → 중계 줄)", ok, f"{pt} {st}")

# ───────────────────────── P · 합본 ─────────────────────────
def flow_merged(br):
    print("\n[P] 합본")
    mp = ROOT / "callup-nine-merged.html"
    if not mp.is_file(): ck("P1", "합본이 있다", False); return []
    txt = mp.read_text(encoding="utf-8", errors="replace")
    static_ok = ("<title>콜업나인 v246</title>" in txt and 'href="styles/54-v246-hud.css"' not in txt and 'src="src/22-v246-hud.js"' not in txt and "window.__c9V246" in txt and ".c9-stam" in txt and 'href="styles/53-v245-hud.css"' not in txt and "pitcherLogKey" in txt and "window.__c9ActualHUD={refresh" in txt and "window.__c9HudFix" in txt and "__c9WideCamera" in txt
                 and 'src="src/18-v243-hud.js"' not in txt and 'href="styles/50-v243-hud.css"' not in txt)
    del txt
    ctx, pg, errs = open_page(br, 390, 844, 3, page="callup-nine-merged.html")
    ok = False; det = ""
    try:
        if into_game(pg) and wait_mode(pg, "fan", 90):
            pg.wait_for_timeout(600); d = pg.evaluate(DATA)
            cd = pg.evaluate(CARDS)
            faces = [(r["bg"] or "")[:30] for r in (cd or {}).get("rows", [])]
            ok = (len(d["rows"]) == 2 and d["title"] == "전체 이력 ›" and d["count"] == f"{len(d['plog'])}구" and all(r["stat"] for r in d["rows"])
                  and bool(cd) and len(cd["rows"]) == 2 and all(f.startswith('url("data:image') for f in faces) and all(r.get("loaded") for r in cd["rows"]))
            det = f"대결 {[(r['role'], r['name'], r['stat']) for r in d['rows']]} · 이력 {d['count']} {d['title']} · 얼굴 {faces} 로드 {[r.get('loaded') for r in (cd or {}).get('rows', [])]}"
            shot(pg, "merged_phone_fan")
    except Exception as ex:
        det = repr(ex)[:200]
    finally:
        ctx.close()
    ck("P1", "합본 — v246 · HUD · 보정 · 카메라 · 53 인라인 · 경기 진입 뒤 대결 카드 2장(성적 줄 · 데이터 URI 얼굴 로드) · 'N구 전체 이력 ›'", static_ok and ok, det)
    return errs

def main():
    t_all = time.time()
    if want_flow("S"): flow_static()
    allerrs = []
    if any(want_flow(f) for f in "HLP"):
        import socketserver
        socketserver.TCPServer.request_queue_size = 128   # 2차: 바꿔치기 경로(route.fetch)의 몰린 연결이 기본 대기열 5 를 넘쳐 ECONNREFUSED(f01 1회) — 이 검사기 안에서만 늘린다
        srv = serve(str(ROOT), PORT)
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=find_chrome(), args=LAUNCH)
            for f, fn in (("H", flow_data), ("L", flow_layout), ("P", flow_merged)):
                if not want_flow(f): continue
                t0 = time.time()
                try: allerrs += fn(br)
                except Exception as e:
                    ck(f + "x", f"{f} 흐름이 끝까지 돌았다", False, repr(e)[:300])
                print(f"    [{f}] {time.time() - t0:.0f}s", flush=True)
            br.close()
        srv.shutdown()
        if not NEG.on: ck("E1", "자바스크립트 오류 0", not allerrs, str(allerrs[:3]))
    if OUT:
        try: Path(OUT).write_text(json.dumps(MEAS, ensure_ascii=False, indent=1), encoding="utf-8")
        except Exception as e: print("측정 저장 실패:", e)
    failed = [f"{k} {n} — {d}" for k, n, ok, d in results if not ok]
    if NEG.on: raise SystemExit(NEG.verdict(failed))
    n_ok = sum(1 for r in results if r[2])
    print(f"\n{'═══ 전부 통과' if not failed else '═══ 실패 있음'} ({n_ok}/{len(results)}) ═══  {time.time() - t_all:.0f}s")
    if not results: print("표본 0 — FAIL"); raise SystemExit(1)
    raise SystemExit(0 if not failed else 1)

if __name__ == "__main__": main()
