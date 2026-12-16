#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_v246.py — 경기 화면 HUD 4차(v246 · 사용자 지시 38차 · 12/11)의 새 동작만 본다(27차 규칙: 변경점 관련 검사).
   옛 계약(v243 ~ v245)은 verify_v243.py(재조준) · verify_v244.py 가 그대로 본다. 이 검사기는 그 공용 함수(경기 들어가기 · 모드 기다리기)를 빌려 쓴다.

무엇을 보는가(폰 390×844@3 한 경기 + 화면 바꿔 재기)
  W1  배선 — game.html 의 마지막 CSS 50 → 51 → 52 → 53 → 54 · 스크립트 17 → 18 → 19 → 20 → 21 → 22 가 사이 주석 없이 이어진다
  R2h 이력 머리 — '전체 이력 ›'(펼침 '접기 ‹')이 칸 오른끝(단추 오른끝 − 오른 여백 ±1.5) · 개수는 왼끝(+ 왼 여백 ±1.5) · 단추 = 칸 내용 폭(펼친 판은 안쪽 여백 12 · 테두리 1 안) · 빈 개수(대기)도 오른끝
      · 개수 오른끝 ↔ 제목 왼끝 틈 ≥ 8(감사: 360 폭에서 5 — 제목이 개수 바로 옆) · 일곱 화면(360 · 375 포함)
  R2a 이력 펼침/접힘 애니메이션 — 누른 그 순간 상태(클래스 · aria)가 이미 바뀜(상태 지연 금지) · 펼침 clip-path 애니메이션(≤260ms) · 접힘 장식 판(#c9-hg ≤260ms)
      · 끝나면 애니메이션 0 · clip-path none · 판 숨김 · 공수 교대 자동 접힘(F07 꼴)은 진행 중 애니메이션을 끊는다 · 모션 최소화면 0
  R4n 문자중계 — 접힘 높이 ≤80 · 줄 표본 ≥3 · 보이는 줄(줄 전체가 중계 내용 상자 안) = 3 · 폰 · PC 800 · 700 · 1280×649 · 가로 · 새 줄이 맨 위(첫 줄 = 보이는 첫 줄) · 접힘 scrollTop 0 · 강조 색 = 첫 줄 · 펼쳐 읽던 자리는 새 줄이 와도 그대로
  A1  메뉴 판 — 여는 순간 전이(transition)가 돈다 → 끝나면 opacity 1 · transform 없음 · 닫으면 visibility hidden · 그 자리를 눌러도 판 단추가 아님
  A2  메뉴 값 — 배속을 바꾸면 메뉴 단추 글자는 즉시 새 값 · 굴림 효과는 배속 칸에만 · 새 선택 단추가 튄다 / 자동·수동은 모드 칸에만
  A3  같은 값이면 효과 0(카운트 · 베이스를 같은 값으로 다시 불러도)
  A4  카운트 — 늘어난 칸에만 효과 · 리셋은 바뀐 칸에만 · 숫자는 즉시 맞음
  A5  베이스(도루 상황판) — 들어온 루 · 빠진 루에만 효과 · rect 계산 색은 즉시 최종 색
  A6  모션 최소화 · 스킵 중 효과 0
  M1  사기 판 — 점수판 바로 아래(왼끝 ±1.5 · 위 = 점수판 아래 + 5 ±1.5), 낮은 가로(높이 ≤395 · 폭 ≥520 · 가로세로비 ≥6/5)는 점수판 오른쪽 옆(왼끝 = 점수판 오른끝 + 6 · 세로 가운데 ±1.5)
      · 화면 안 · 다른 HUD 와 안 겹침 · 안 잘림 · 모노스페이스 아님 · 사선 판(::before clip-path) — 여덟 화면
  M7  낮은 가로(568×320 · 667×331 · 667×375 · 844×390) 이력 펼침 — 보이는 대결 카드 · 이력이 점수판 · 사기 판을 덮지 않는다 · 칩 40개를 더해 펼쳐도 이력 윗끝 ≥ 점수판 아래 + 4
      · 568×320 사기 툴팁이 판 아래 · 화면 안
  M2  사기 변화 효과 — 값이 바뀔 때만(1 → 2 · 2 → 1), 같은 값이면 0, 1초 안에 끝남
  M3  사기 판 누르기 — 가운데 elementFromPoint = 배지 · 실제 클릭으로 툴팁이 판 아래에 열리고 다시 누르면 닫힘 · 키보드 Enter
  M5  경기 시작 사기(엔진이 gamePlaying 을 켜기 직전에 부른다) — 켜진 뒤 배지가 보인다 · 화면 켜짐 관찰자가 같은 틱에 먼저 그렸으면 뒤늦은 보정이 다시 그리지 않아 등장 닦기(c9-morw)가 산다
  L9  작전창 오른끝 = 메뉴 단추 오른끝 ±1(열여섯 화면 · 사기 판을 켠 채) · PC 높이 단계 배율(800 → 1.24 · 700 → 1.12) · 다른 HUD 와 안 겹침 · 문서 가로 넘침 0
      · 투구 반원도 낮은 가로 네 화면(568×320 · 667×331 · 667×385 · 667×390)에서 메뉴 단추와 틈 ≥4 · 작전창 안 내용이 잘리지 않는다(판 scrollHeight ≤ clientHeight + 1 — 엔진 60vh 상한)
  L10 PC 이름표(겹 캔버스 픽셀 · 알파 > 40)가 3줄 문자중계 사각형 밑에 깔리지 않는다(행 아래끝 > 위끝이면 실패 · 여유 px 를 찍는다) — PC 여섯(1280×800 · 1280×700 · 1366×768 · 1100×650 · 1100×760 · 1024×768)
      + PC 카메라가 켜지는 넓고 짧은 화면 여섯(1280×649 · 600 · 560 · 1100×620 · 1366×640 · 1024×600) + 폭 900~1099 · 높이 650~759 셋(1099×650 · 1080×660 · 1024×700)
      · 이름표가 띠에 있는 열 화면은 표본 > 0 · 이름표가 중계 가로 범위 안인 PC 여섯은 범위 안 표본 > 0 · 잰 순간 부채꼴
  R5c 몸쪽 · 한가운데 · 바깥쪽 글자 가운데 = 조각 무게중심 ±2(부채꼴 · 투구 반원)
  R14 타격 ⓘ — 부채꼴에 하나 · 보이고 눌림 · 화면 자리 = 투구 ⓘ(작전창 오른쪽 아래 기준 ±1.5) · 누르면 구종 · 코스 툴팁 · 노림 조각 누르는 점은 그대로
      · 다시 누르면 닫힘 · Esc 로 닫힘(초점을 뺀 뒤 — 초점이 ⓘ 로 돌아온다) · 선택창이 바뀌면 · 작전창이 숨으면 · 경기 화면을 떠나면 닫힘
      · 투구 ⓘ 는 v245 자리(오른 0 · 아래 142 ±1.5) · 보이고 눌림
  R5e 거르기 · 투수 교체 — 이모지 숨김 · 글자(Range 로 잰 글자 상자 — 칸 상자는 늘 가운데라 안 본다) 가운데 ±1 · 안 잘림 · 글자(textContent)는 엔진 그대로
  R5L 구종 알약 — 한 줄(구종 + 등급 딱지) · 같은 높이 · '숙련도' 글자 없음 · 딱지 세로 가운데 · 반원 꼭대기와 틈 8~14(최소) · 모든 틈 ≥6 · 감싸개 안
  R5g 등급 딱지 색 — S · A · B · C · D 가 서로 다른 배경
  R15 구종 ON/OFF — 다른 알약을 실제로 누르면 새 알약 ON · 옛 알약 OFF 각 1회(다른 알약 0) · 600ms 뒤 떼어짐 · 전력투구 토글엔 0
  R5p 누름 · 확정 — :active(CDP 강제) 에서 scale .94(±.005) · 아래로 안 밀림 · 밝기 1.2(전역 button:active 의 translateY(1px) scale(.96) 이면 54 누름 규칙이 진 것)
      · 실제 클릭 직후 고른 조각 c9-picked · 나머지 흐림(≤.5)
  R13f(한계: 세로 창은 CSS 크롭 값과 겹친 딱지로 정해지는 상수 — 원화마다 다른 턱 위치는 53 주석의 오프라인 기준 .71 에 기댄다) 카드 원화 얼굴 — 보이는 창(띠 3px · 얼굴 위에 겹친 역할 딱지 제외)이 얼굴 범위를 덮는다(y0 ≤ .10 · y1 ≥ .73 · x0 ≤ .14 · x1 ≥ .89) · 원화 크기 · 창 값이 유한(NaN 이면 FAIL) · 카드 표본 ≥1
      · 폰 · 360 · 320 · 375 · PC(감사: 폭 ≤379 에서 '타자' · '투수' 딱지가 입 · 턱을 덮었다)
  R13u 유저캐 얼굴 — 18 이 단 data-art 로 자른다 · 창이 얼굴 범위를 덮고(batter y .22~.66 · x .37~.94 / pitcher y .03~.50 · x .19~.85) 너무 넓지 않다(높이 ≤ .62)
  R3t 작전 선택창(도루 찬스를 띄운 5칸 — 가장 높은 창) — 낮은 가로 네 화면 포함 · 메뉴 단추와 틈 ≥4 · 머리 숨김 · 판 배경 없음 · 이름 ≥14px · 단추 ≥40 · 설명 한 줄(…) · 이모지 숨김 · 단추 가운데가 눌림 · 작전창 안 · 고르면 잔상(누를 수 없음 · 0.5초 안에 사라짐)
  PV1 미리보기 판 목록 — tools/preview_versions.py bake → check 통과(가짜 판 폴더) · 빠진 판 / 옛 src 는 check 가 잡는다
  PV2 미리보기 브라우저 — 기본 판 · ?v= · #v= · 지난 선택 기억 · 목록 밖 경고(판 안내를 지우지 않고 앞에 붙임) · 해시 오류 경고(날 글자) · iframe 하나 · 710 × 800 유지
      · 해시 바뀜(hashchange) 오류도 옛 판 경고 앞에 붙고 쌓이지 않는다
      · '파일' — 판 읽기(제목) · 옛 판 안내 · 저장 형식 하한(v239) 아래 판은 거부 · file:// 로 연 미리보기도 기본 판 · 고르기 · 파일(blob: 틀 로드)
  A3~A5 는 엔진이 사람 입력을 기다리는 순간에 잰다(엔진의 카운트 · 베이스 갱신이 섞이지 않게)
  E1  자바스크립트 오류 0

[음성 대조] V246_NEGCTRL=<모드> — 제품 소스를 서빙할 때 바꿔치기(라우트)해 결함을 넣고, 기대한 검사가 기대한 사유로 FAIL 했는지 스스로 판정(42 발화 · 43 침묵/낡음).
실행: node tools/py.mjs verify/verify_v246.py [포트]   (포트와 포트+1 을 쓴다)
"""
import json, math, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "verify"))
os.environ.pop("V243_NEGCTRL", None)   # 빌려 쓰는 verify_v243 의 대조는 끈다
import verify_v243 as V                # into_game · wait_mode · WAIT_MODE (모듈 맨 위만 돈다 — main 은 __name__ 가드)
from _chrome import find_chrome
from _game_harness import serve
from _negctrl import Control
from playwright.sync_api import sync_playwright

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8970
LAUNCH = V.LAUNCH
OUT = os.environ.get("V246_OUT", "")
SHOTS = os.environ.get("V246_SHOTS", "")
MEAS = {}

NEG = Control("V246", {
    "headright": "54 의 제목 margin-left:auto 를 뺀다 — R2h '오른끝 어긋남' 이 울어야 한다",
    "histsb": "54 의 margin-left:auto 대신 머리 단추에 space-between — 빈 개수(대기)에서 R2h '대기 오른끝' 이 울어야 한다",
    "histanim": "22 의 펼침 clip-path 애니메이션을 뺀다 — R2a '펼침 애니메이션' 이 울어야 한다",
    "histfold": "22 의 접힘 장식 판 애니메이션을 뺀다 — R2a '접힘 애니메이션' 이 울어야 한다",
    "histlag": "22 가 원래 처리기를 250ms 늦게 부른다(상태 지연) — R2a '상태 지연' 이 울어야 한다",
    "cw3": "54 의 접힌 중계 높이 60 · 78 을 40 · 58 로 — R4n '보이는 줄' 이 울어야 한다",
    "clorder": "22 의 새 줄 맨 앞 옮기기를 뺀다 — R4n '최신 줄이 맨 위 아님' 이 울어야 한다",
    "clscroll": "18 의 접힘 scrollTop 을 옛 scrollHeight 로 — R4n '접힘 scrollTop' 이 울어야 한다",
    "clhl": "54 의 첫 줄 강조를 뺀다 — R4n '최신 강조' 가 울어야 한다",
    "fxmenu": "54 의 메뉴 판 전이를 뺀다 — A1 '여는 전이 없음' 이 울어야 한다",
    "fxroll": "22 의 메뉴 글자 굴림을 뺀다 — A2 '값 굴림' 이 울어야 한다",
    "fxpop": "22 의 배속 선택 팝을 뺀다 — A2 '선택 팝' 이 울어야 한다",
    "fxsame": "22 베이스 감싸기의 같은 값 비교를 뺀다 — A3 '같은 값에 효과' 가 울어야 한다",
    "fxcnt": "22 의 카운트 효과를 끈다 — A4 '카운트 효과' 가 울어야 한다",
    "fxbase": "22 의 updateHudStatus 감싸기를 끈다 — A5 '베이스 효과' 가 울어야 한다",
    "fxfill": "54 끝에 베이스 rect fill 전이 0.3s 를 붙인다 — A5 '즉시 색' 이 울어야 한다",
    "fxreduce": "22 의 모션 최소화 가드를 뺀다 — A6 '최소화에 효과' 가 울어야 한다",
    "tpalign": "54 의 작전창 right 변수를 뺀다 — L9 '메뉴 오른끝' 이 울어야 한다",
    "tpstep": "54 의 낮은 PC 배율 단계(1.12)를 뺀다 — L9 '배율 단계' 가 울어야 한다",
    "lblctr": "54 의 몸쪽 글자 자리를 뺀다 — R5c '무게중심' 이 울어야 한다",
    "faninfo": "22 의 타격 ⓘ 꽂기를 뺀다 — R14 '타격 ⓘ 없음' 이 울어야 한다",
    "faninfopos": "54 의 타격 ⓘ top 32 → 3 — R14 '자리 ≠ 투구 ⓘ' 가 울어야 한다",
    "ibbemoji": "54 의 거르기 · 교체 이모지 숨김을 뺀다 — R5e '이모지 보임' 이 울어야 한다",
    "pill2line": "53 끝에 알약 세로 배치 + '숙련도' 글자를 되살린다 — R5L '한 줄 아님' 이 울어야 한다",
    "pmsame": "53 의 A 딱지 색을 C 와 같게 — R5g '등급 색' 이 울어야 한다",
    "pkanim": "22 의 새 알약 ON 클래스를 뺀다 — R15 'ON 없음' 이 울어야 한다",
    "pkall": "22 의 같은 선택창 · 바뀐 구종 비교를 뺀다 — R15 '토글에 구종 효과' 가 울어야 한다",
    "tppress": "54 의 작전창 :active scale 을 뺀다 — R5p '누름' 이 울어야 한다",
    "tppick": "22 의 c9-picked 를 뺀다 — R5p '확정' 이 울어야 한다",
    "faceold": "53 의 얼굴 크롭을 v245 값(150% auto · 52% 18%)으로 — R13f '턱 잘림' 이 울어야 한다",
    "ucart": "18 의 data-art 줄을 뺀다 — R13u 가 울어야 한다",
    "morpos": "54 의 사기 판 자리(top · left)를 뺀다 — M1 '사기 판 자리' 가 울어야 한다",
    "morold": "54 의 사기 판 글꼴을 뺀다(엔진 monospace) — M1 '모노스페이스' 가 울어야 한다",
    "morfx": "22 의 사기 변화 효과를 뺀다 — M2 '변화 효과 없음' 이 울어야 한다",
    "morhit": "54 끝에 배지 자체 clip-path(오른쪽 반 잘라냄) — M3 '누르는 자리' 가 울어야 한다",
    "morstart": "22 의 경기 시작 사기 보정(켜진 뒤 다시 부르기)을 뺀다 — M5 가 울어야 한다",
    "tsel": "54 의 작전 선택창 이름 15px 규칙 둘(이름 · 단추)을 끈다 — R3t '이름 글자 크기' 가 울어야 한다(1차: 이름 규칙만 끄면 단추 15px 를 물려받아 침묵)",
    "clfx": "22 의 새 중계 줄 등장 효과(fx)를 뺀다 — R4n '새 줄 효과' 가 울어야 한다",
    "clcss": "54 끝에 옛 CSS 등장 애니메이션(.cl 전부)을 되살린다 — A6 '스킵 중 효과' 가 울어야 한다",
    "moradret": "22 의 경기 화면 복귀 사기 판 다시 부르기를 뺀다 — M6 이 울어야 한다",
    "picklock": "22 의 잠긴 작전창 확정 표시 막기를 뺀다 — R5p '잠긴 창' 이 울어야 한다",
    "fantoggle": "22 의 타격 ⓘ 다시 누르면 닫기를 뺀다 — R14 '다시 눌러도' 가 울어야 한다",
    "fanesc": "22 의 Esc 닫기를 뺀다 — R14 'Esc' 가 울어야 한다",
    "pill3fit": "53 의 구종 3개 한 줄 줄임 규칙을 뺀다 — R5L '3개 최악' 이 울어야 한다",
    "lowland": "54 의 낮은 가로(높이 ≤380) 작전창 내리기를 뺀다 — L9 '메뉴 겹침' 이 울어야 한다",
    "hgz": "54 의 접힘 잔상 z-index 37 → 30 — R2a '잔상 z' 가 울어야 한다",
    "pvdrop": "굽고 나서 가짜 판 하나를 지운다 — PV1 '목록의 파일 없음' 이 울어야 한다",
    "pvsrc": "굽고 나서 iframe 기본 src 를 옛 판으로 — PV1 '기본 src' 가 울어야 한다",
    "pvdec": "미리보기의 해시 해독 try 를 뺀다 — PV2 '해시 오류' 가 울어야 한다",
    "pvfile": "미리보기의 파일 연 뒤 드롭다운 비우기를 뺀다 — PV2 '드롭다운 비움' 이 울어야 한다",
    "pvstore": "미리보기의 지난 선택 기본 판 비교를 뺀다 — PV2 '지난 선택을 버린다' 가 울어야 한다",
    "fanfocus": "22 의 Esc 뒤 초점 되돌리기를 뺀다 — R14 'Esc 뒤 초점' 이 울어야 한다",
    "fanchg": "22 의 선택창 바뀜 → 타격 ⓘ 툴팁 닫기를 뺀다 — R14 '선택창이 바뀌어도' 가 울어야 한다",
    "tiphide": "22 의 작전창 숨김 → 타격 ⓘ 툴팁 닫기를 뺀다 — R14 '작전창이 숨어도' 가 울어야 한다",
    "tipoff": "22 의 경기 화면 이탈 → 타격 ⓘ 툴팁 닫기를 뺀다 — R14 '화면을 떠나도' 가 울어야 한다",
    "morwipe": "22 의 시작 사기 뒤늦은 보정의 같은 값 거르기를 뺀다 — M5 '등장 닦기' 가 울어야 한다",
    "textalign": "54 의 거르기 · 교체 글자 가운데 정렬을 왼쪽으로 — R5e '글자 가운데' 가 울어야 한다",
    "morlow": "54 의 낮은 가로 사기 판 옆자리 규칙을 뺀다 — M1 'l568 사기 판 자리' 가 울어야 한다",
    "ctxover": "20 의 펼친 이력 위 카드 숨김 판단을 뺀다 — M7 '카드가 점수판' 이 울어야 한다",
    "histcap": "54 의 펼친 이력 높이 상한을 뺀다 — M7 '이력이 점수판' 이 울어야 한다",
    "low395": "54 의 낮은 가로 경계 395 → 380(작전창 내리기) — R3t 'h390 메뉴 틈' 이 울어야 한다",
    "pvwarn": "미리보기의 주소 오류 안내를 판 안내 앞에 붙이지 않고 덮는다 — PV2 '같은 저장 공간' 이 울어야 한다",
    "pvfloor": "미리보기의 '파일' 저장 형식 하한 거부를 뺀다 — PV2 '하한' 이 울어야 한다",
    "tpcap": "54 의 작전창 높이 상한 늘리기를 뺀다(엔진 60vh) — L9 '투구 반원 잘림' 이 울어야 한다",
    "roleface": "53 의 좁은 폰 역할 딱지를 얼굴 창 위로 되돌린다(감사 전) — R13f '턱 잘림' 이 울어야 한다",
    "pccw": "54 의 PC 문자중계를 76 · 위아래 7 · 아래 여백 22 로 되돌린다(감사 전) — L10 '이름표가 문자중계 밑' 이 울어야 한다",
    "pc3cut": "54 의 PC 접힌 중계를 66 · 위아래 5 · #commentary 54 로 되돌린다(최종 검토 전) — R4n 'pc 보이는 줄' 이 울어야 한다",
    "wideband": "54 의 넓은 화면 규칙에서 폭 900~1099 · 높이 650~759 띠만 뺀다 — L10 'b1099 이름표가 문자중계 밑' 이 울어야 한다",
    "wideshort": "54 의 넓고 짧은 화면 중계 폭 줄이기를 뺀다 — L10 '이름표가 문자중계 밑'(w649 등) 이 울어야 한다",
    "pvfail": "미리보기 파일 거부를 덮어쓰기(note)로 — PV2 '파일 거부 안내가 옛 판' 이 울어야 한다",
    "pvhurl": "미리보기 해시 성공 뒤 주소 맞춤(setUrl)을 뺀다 — PV2 '해시로 고른 판의 주소' 가 울어야 한다",
    "pvtitle": "미리보기 탭 제목 갱신을 같은 src 일찍 돌아가기 뒤로(고치기 전 꼴) — PV2 '첫 판 탭 제목' 이 울어야 한다",
    "pvstack": "미리보기 오류를 판 안내(base) 대신 지금 글자 앞에 붙인다 — PV2 '첫 로드 오류 머리' 가 울어야 한다",
    "head360": "53 의 이력 머리 작은 글꼴 구간을 ≤369 → ≤359 로 되돌린다 — R2h '머리 틈'(360) 이 울어야 한다",
    "pvhash": "미리보기 해시 바뀜 오류를 옛 판 안내를 지우는 옛 문구로 — PV2 '해시 바뀜 오류' 가 울어야 한다",
})
S54, S53, S22, S18, S20 = "styles/54-v246-hud.css", "styles/53-v245-hud.css", "src/22-v246-hud.js", "src/18-v243-hud.js", "src/20-v243-hud-fix.js"
PVH = "embed/mlbpark-preview.html"
PPX = 'html body #s-game.c9-ui.c9-ui[data-c9-mode="pitch"] #tactic-panel #tactic-btns#tactic-btns'
REWRITE = {
    "headright": [(S54, "#c9-history-title{margin-left:auto!important}", "#c9-history-title{}")],
    "histsb": [(S54, "#c9-history-title{margin-left:auto!important}", "#c9-history-title{}\nhtml body #s-game.c9-ui.c9-ui.c9-ui #c9-history .c9-history-head.c9-history-head{justify-content:space-between!important}")],
    "histanim": [(S22, "histAnim = fx(hist, 'c9-hist', [{ clipPath: folded }, { clipPath: full }], { duration: 220 });", "histAnim = null;")],
    "histfold": [(S22, "hgAnim = fx(g, 'c9-hg', [{ clipPath: full, opacity: 1 }, { clipPath: folded, opacity: 0 }], { duration: 180, easing: 'cubic-bezier(.4,0,.6,1)' });", "hgAnim = null;")],
    "histlag": [(S22, "const out = click0.apply(this, arguments);", "const out = void setTimeout(() => click0.apply(this, []), 250);")],
    "cw3": [(S54, "#cw-wrap{height:78px!important}", "#cw-wrap{height:58px!important}"), (S54, "#commentary{height:60px!important;max-height:60px!important}", "#commentary{height:40px!important;max-height:40px!important}")],
    "clorder": [(S22, "if(div && div !== comm.firstElementChild) comm.insertBefore(div, comm.firstElementChild);", "")],
    "clscroll": [(S18, "c.scrollTop=0;}   /* v246(38차)", "c.scrollTop=c.scrollHeight;}   /* v246(38차)")],
    "clhl": [(S54, "#s-game.c9-ui #commentary .cl:first-child{color:#fff9ed!important}", "")],
    "fxmenu": [(S54, "transition:opacity .16s ease-out,transform .22s cubic-bezier(.2,.9,.3,1.25),visibility 0s}", "transition:none}"),
               (S54, "transition:opacity .14s ease-in,transform .16s ease-in,visibility 0s linear .16s}", "transition:none}")],
    "fxroll": [(S22, "fx(n, 'c9-roll', [{ transform: 'translateY(60%)', opacity: 0.1 }, { transform: 'none', opacity: 1 }], { duration: 220 });", "void 0;")],
    "fxpop": [(S22, "          fx(now, 'c9-pop', POP, { duration: 260, easing: 'cubic-bezier(.2,.9,.3,1.3)' });\n", "")],
    "fxsame": [(S22, "          if(before[i] === after[i]) return;\n", "")],
    "fxcnt": [(S22, "        if(!ch.size) return;\n", "        return;\n")],
    "fxbase": [(S22, "if(svgB && typeof updateHudStatus === 'function'){", "if(false){")],
    "fxfill": [(S54, "@keyframes c9PmPop{", "html body #s-game #game-hud svg.hud-bases rect{transition:fill .3s!important}\n@keyframes c9PmPop{")],
    "fxreduce": [(S22, "    if(RM && RM.matches) return false;\n", "")],
    "tpalign": [(S54, "#tactic-panel{right:var(--c9-tp-r)!important;bottom:var(--c9-tp-b)!important}", "#tactic-panel{bottom:var(--c9-tp-b)!important}")],
    "tpstep": [(S54, " html body #s-game.c9-ui{--c9-tp-k:1.12}\n", "")],
    "lblctr": [(S54, '.pg[data-i="0"] .c9-action-label{left:38.8px!important;top:90.6px!important}', '.pg[data-i="0"] .c9-action-label{}')],
    "faninfo": [(S22, "    try{ fanInfo(); }catch(e){}\n", "")],
    "faninfopos": [(S54, ".mlog-info.c9-fan-info{position:absolute!important;left:auto!important;right:0!important;top:32px!important;", ".mlog-info.c9-fan-info{position:absolute!important;left:auto!important;right:0!important;top:3px!important;")],
    "ibbemoji": [(S54, " #tactic-panel :is(.ptibb,#tactic-sub-btn) .c9-ic{display:none!important}", " #tactic-panel :is(.ptibb,#tactic-sub-btn) .c9-ic{}")],
    "pill2line": [(S53, PPX + ' .ptk .c9-pm[data-m="D"]{', PPX + " .ptk{flex-direction:column!important;height:40px!important}\n" + PPX + " .ptk .btn-sub::before{content:'숙련도'!important}\n" + PPX + ' .ptk .c9-pm[data-m="D"]{')],
    "pmsame": [(S53, '.c9-pm[data-m="A"]{background:#ffd23c!important;color:#3a2c00!important}', '.c9-pm[data-m="A"]{background:#7d93b3!important;color:#0b1828!important}')],
    "pkanim": [(S22, "sel.classList.add('c9-pk-on'); ", "")],
    "pkall": [(S22, "if(pkSeen.sess === pkSess && pkSeen.pt != null && pkSeen.pt !== pt && fxOk()){", "if(fxOk()){")],
    "tppress": [(S54, "#tactic-panel #tactic-btns button:not(:disabled):active{transform:scale(.94)!important;filter:brightness(1.2)!important}", "#tactic-panel #tactic-btns button:not(:disabled):active{filter:brightness(1.2)!important}")],
    "tppick": [(S22, "b.classList.add('c9-picked');", "void 0;")],
    "faceold": [(S53, "background-size:auto 130%!important;background-position:55% 25%!important", "background-size:150% auto!important;background-position:52% 18%!important")],
    "ucart": [(S18, "{const cd=role==='타자'?st.bo:st.po;if(src&&cd)face.dataset.art=", "{const cd=role==='타자'?st.bo:st.po;if(false)face.dataset.art=")],
    "morpos": [(S54, "#morale-badge{top:calc(var(--c9-hud-bottom, 78px) + 5px)!important;left:var(--c9-hud-left, 12px)!important;transform:none!important;", "#morale-badge{")],
    "morold": [(S54, "color:#fff!important;font:800 11px/16px 'Noto Sans KR',Arial,sans-serif!important;letter-spacing:-.2px!important;isolation:isolate;", "color:#fff!important;letter-spacing:-.2px!important;isolation:isolate;"),
               (S54, "#morale-badge .c9-mor-t{font:800 11px/16px 'Noto Sans KR',Arial,sans-serif}", "#morale-badge .c9-mor-t{}")],
    "morfx": [(S22, "    } else if(morPrev !== s){", "    } else if(false){")],
    "morhit": [(S54, "html:has(#s-game.c9-ui.on) #morale-badge:focus-visible{outline:0}", "html:has(#s-game.c9-ui.on) #morale-badge{clip-path:inset(0 0 0 100%)!important}\nhtml:has(#s-game.c9-ui.on) #morale-badge:focus-visible{outline:0}")],
    "morstart": [(S22, "          setTimeout(() => { try{ if(gamePlaying && morPrev !== ((G.morale && G.morale.s1) || 0)) updateMoraleHUD(); }catch(e){} }, 0);", "          void 0;")],
    "morwipe": [(S22, "if(gamePlaying && morPrev !== ((G.morale && G.morale.s1) || 0)) updateMoraleHUD();", "if(gamePlaying) updateMoraleHUD();")],
    "fanfocus": [(S22, "    const i = btns && btns.querySelector('.c9-fan-info'); if(i) try{ i.focus(); }catch(e){}\n", "")],
    "fanchg": [(S22, "    fanTipClose();   // 선택창이 바뀌면(다음 투구 · 공수 교대) 타격 ⓘ 로 연 툴팁은 닫는다\n", "")],
    "tiphide": [(S22, "    showTacticPanel = function(on){ if(!on) fanTipClose(); return stp0.apply(this, arguments); };", "    void stp0;")],
    "tipoff": [(S22, "    if(!on){ morPrev = null; fanTipClose(); return; }", "    if(!on){ morPrev = null; return; }")],
    "textalign": [(S54, ":is(.ptibb,#tactic-sub-btn) .c9-t{display:block!important;width:100%!important;text-align:center!important;", ":is(.ptibb,#tactic-sub-btn) .c9-t{display:block!important;width:100%!important;text-align:left!important;")],
    "morlow": [(S54, " html:has(#s-game.c9-ui.on) #morale-badge{top:calc((var(--c9-hud-top, 12px) + var(--c9-hud-bottom, 64px)) / 2 - 12px)!important;left:calc(var(--c9-hud-right, 269px) + 6px)!important}\n", "")],
    "ctxover": [(S20, "    overCheck(h);\n", "")],
    "histcap": [(S54, "html body #s-game.c9-ui.c9-ui.c9-history-open[data-c9-mode] #c9-history{max-height:min(55vh,", "html body #s-game.c9-ui.c9-ui.c9-history-open[data-c9-mode] #c9-history-x{max-height:min(55vh,")],
    "low395": [(S54, "@media (min-width:700px) and (min-aspect-ratio:6/5),(min-aspect-ratio:6/5) and (max-height:395px){\n html body #s-game.c9-ui{--c9-tp-b:14px}", "@media (min-width:700px) and (min-aspect-ratio:6/5),(min-aspect-ratio:6/5) and (max-height:380px){\n html body #s-game.c9-ui{--c9-tp-b:14px}")],
    "pvwarn": [(PVH, "    else if (q && !find(q)) fail(", "    else if (q && !find(q)) note(")],
    "pvfloor": [(PVH, "        if (n && n < min) {", "        if (false) {")],
    "tpcap": [(S54, ":is(#tactic-panel,#tactic-panel .tactic-box){max-height:max(60vh, calc(100vh - var(--c9-tp-b) - 68px))!important}", ":is(#tactic-panel-x){max-height:none}")],
    "roleface": [(S53, "#c9-matchup .c9-player-role{grid-area:role!important;align-self:end!important;justify-self:start!important;height:12px!important;", "#c9-matchup .c9-player-role{grid-area:face!important;align-self:end!important;justify-self:center!important;z-index:1;transform:translateY(2px);height:12px!important;"),
                 (S53, 'grid-template-rows:auto auto auto auto!important;grid-template-areas:"face role" "face name" "stat stat" "bar bar"!important', 'grid-template-areas:"face name" "stat stat" "bar bar"!important')],
    "pc3cut": [(S54, " #s-game.c9-ui:not(.c9-commentary-open) #cw-wrap{height:68px!important;padding-top:3px!important;padding-bottom:3px!important}\n}",
                " #s-game.c9-ui:not(.c9-commentary-open) #cw-wrap{height:66px!important;padding-top:5px!important;padding-bottom:5px!important}\n #s-game.c9-ui:not(.c9-commentary-open) #commentary{height:54px!important;max-height:54px!important}\n}")],
    "wideshort": [(S54, " html body #s-game.c9-ui.c9-ui #cw-wrap{max-width:min(630px, calc(50vw - 72px))!important}", " html body #s-game.c9-ui.c9-ui #cw-wrap-x{max-width:none}")],
    "wideband": [(S54, ",(min-width:900px) and (max-width:1099px) and (min-aspect-ratio:6/5) and (min-height:650px) and (max-height:759px){", "{")],
    "pccw": [(S54, " html body #s-game.c9-ui.c9-ui #cw-wrap{bottom:8px!important}\n #s-game.c9-ui:not(.c9-commentary-open) #cw-wrap{height:68px!important;padding-top:3px!important;padding-bottom:3px!important}",
                    " #s-game.c9-ui:not(.c9-commentary-open) #cw-wrap{height:76px!important;padding-top:7px!important;padding-bottom:7px!important}")],
    "head360": [(S53, "@media (max-width:369px){", "@media (max-width:359px){")],
    "pvhash": [(PVH, "      fail('주소의 판 ' + JSON.stringify(String(r)) + ' 이(가) 목록에 없거나 꼴이 잘못돼 '", "      note('주소의 판 ' + JSON.stringify(String(r)) + ' 이(가) 목록에 없거나 꼴이 잘못돼 '")],
    "pvfail": [(PVH, "        if (n && n < min) { fail(", "        if (n && n < min) { note(")],
    "pvhurl": [(PVH, "{ store(v); setUrl(v); return; }", "{ store(v); return; }")],
    "pvtitle": [(PVH, "      document.title = document.title.replace(/ — v\\d+.*$| — 파일.*$/, '') + ' — ' + label;   /* 첫 판(마크업 기본 src)도 탭 제목에 판을 붙인다 */\n      if (old.getAttribute('src') === src) return;\n",
                   "      if (old.getAttribute('src') === src) return;\n      document.title = document.title.replace(/ — v\\d+.*$| — 파일.*$/, '') + ' — ' + label;\n")],
    "pvstack": [(PVH, "    function fail(msg){ note(msg + (base.msg ? ' · ' + base.msg : ''), true); }", "    function fail(msg){ note(msg + ' · ' + vnote.textContent, true); }")],
    "pvdec": [("embed/mlbpark-preview.html", "function dec(s){ try { return decodeURIComponent(s); } catch (e) { return s; } }", "function dec(s){ return decodeURIComponent(s); }")],
    "pvfile": [("embed/mlbpark-preview.html", "      mv.selectedIndex = -1;", "      void 0;")],
    "pvstore": [("embed/mlbpark-preview.html", "if (sv && sv.d === data.default) saved = norm(sv.v);", "if (sv) saved = norm(sv.v);")],
    "clfx": [(S22, "          if(div) fx(div, 'c9-cl', [{ opacity: 0, transform: 'translateY(-5px)' }, { opacity: 1, transform: 'none' }], { duration: 260, easing: 'ease-out' });\n", "")],
    "clcss": [(S54, "@keyframes c9PmPop{", "#s-game.c9-ui #commentary .cl{animation:c9ClInX .26s ease-out!important}\n@keyframes c9ClInX{from{opacity:0}to{opacity:1}}\n@keyframes c9PmPop{")],
    "moradret": [(S22, "    try{ if(typeof updateMoraleHUD === 'function' && typeof gamePlaying !== 'undefined' && gamePlaying && typeof G !== 'undefined' && G.morale && G.morale.s1) updateMoraleHUD(); }catch(e){}\n", "")],
    "picklock": [(S22, "    const tp = $('tactic-panel'); if(tp && tp.classList.contains('locked')) return;", "    const tp = null;"), (S22, "    if(btns.querySelector('.c9-picked')) return;\n", "")],
    "fantoggle": [(S22, "        if(t0 && t0.dataset.c9From === 'fan'){ closeMlogTip(); return; }", "        void t0;")],
    "fanesc": [(S22, "    if(ev.key !== 'Escape' || !fanTipClose()) return;", "    return;")],
    "pill3fit": [(S53, "html body #s-game.c9-ui.c9-ui[data-c9-mode=\"pitch\"] #tactic-panel #tactic-btns#tactic-btns>div>div:nth-child(2):has(>.ptk:nth-child(3)):not(:has(>.ptk:nth-child(4))) .ptk{padding:0 4px 0 5px!important;font-size:10.5px!important;gap:2px!important}", "")],
    "lowland": [(S54, "@media (min-width:700px) and (min-aspect-ratio:6/5),(min-aspect-ratio:6/5) and (max-height:395px){\n html body #s-game.c9-ui{--c9-tp-b:14px}", "@media (min-width:700px) and (min-aspect-ratio:6/5){\n html body #s-game.c9-ui{--c9-tp-b:14px}")],
    "hgz": [(S54, "#s-game #c9-hg{position:fixed;display:none;left:0;top:0;z-index:37;", "#s-game #c9-hg{position:fixed;display:none;left:0;top:0;z-index:30;")],
    "tsel": [(S54, '[data-c9-mode="tactic"] #tactic-panel #tactic-btns .tb-label{display:flex!important;', '[data-c9-mode="tactic"] #tactic-panel #tactic-btns .tb-label-x{display:flex!important;'),
             (S54, "text-align:left!important;font-size:15px!important;white-space:nowrap!important;", "text-align:left!important;white-space:nowrap!important;")],
}
# 모드 → 기대 사유 · 필요한 구간(대조 실행은 그 구간만 돈다)
EXPECT = {
    "headright": ("R2h", "오른끝 어긋남", "hist"), "histsb": ("R2h", "대기 오른끝", "hist"), "histanim": ("R2a", "펼침 애니메이션", "hist"),
    "histfold": ("R2a", "접힘 애니메이션", "hist"), "histlag": ("R2a", "상태 지연", "hist"), "cw3": ("R4n", "보이는 줄", "comm"),
    "clorder": ("R4n", "최신 줄이 맨 위 아님", "comm"), "clscroll": ("R4n", "접힘 scrollTop", "comm"), "clhl": ("R4n", "최신 강조", "comm"),
    "fxmenu": ("A1", "여는 전이 없음", "menu"), "fxroll": ("A2", "값 굴림", "menu"), "fxpop": ("A2", "선택 팝", "menu"),
    "fxsame": ("A3", "같은 값에 효과", "hud"), "fxcnt": ("A4", "카운트 효과", "hud"), "fxbase": ("A5", "베이스 효과", "hud"), "fxfill": ("A5", "즉시 색", "hud"),
    "fxreduce": ("A6", "최소화에 효과", "hud"), "tpalign": ("L9", "메뉴 오른끝", "views"), "tpstep": ("L9", "배율 단계", "views"),
    "lblctr": ("R5c", "무게중심", "fan"), "faninfo": ("R14", "타격 ⓘ 없음", "fan"), "faninfopos": ("R14", "자리 ≠ 투구 ⓘ", "fan,pitch"),
    "ibbemoji": ("R5e", "이모지 보임", "pitch"), "pill2line": ("R5L", "한 줄 아님", "pitch"), "pmsame": ("R5g", "등급 색 겹침 {", "pitch"),
    "pkanim": ("R15", "ON 없음", "pitch"), "pkall": ("R15", "토글에 구종 효과", "pitch"), "tppress": ("R5p", "(.94 여야", "pitch"), "tppick": ("R5p", "(누른 곳", "pitch"),
    "faceold": ("R13f", "턱 잘림", "face"), "ucart": ("R13u", "유저캐", "face"), "morpos": ("M1", "사기 판 자리", "mor"), "morold": ("M1", "모노스페이스", "mor"),
    "morfx": ("M2", "변화 효과 없음", "mor"), "morhit": ("M3", "누르는 자리", "mor"), "morstart": ("M5", "시작 사기", "mor"), "tsel": ("R3t", "이름 글자 크기", "tactic"),
    "clfx": ("R4n", "새 줄 효과", "comm"), "clcss": ("A6", "스킵 중 효과", "hud"), "moradret": ("M6", "복귀", "mor"), "picklock": ("R5p", "다른 조각도 확정", "pitch"),
    "fantoggle": ("R14", "다시 눌러도", "fan"), "fanesc": ("R14", "Esc 로 안 닫힘", "fan"), "pill3fit": ("R5L", "3개 최악 글자 잘림", "pitch"), "lowland": ("L9", "메뉴 겹침", "views"), "hgz": ("R2a", "잔상 z", "hist"),
    "pvdrop": ("PV1", "목록의 파일 없음", "P"), "pvsrc": ("PV1", "기본 src", "P"), "pvdec": ("PV2", "해시 오류(#v=%)", "P2"), "pvfile": ("PV2", "드롭다운 비움", "P2"), "pvstore": ("PV2", "지난 선택을 버린다", "P2"),
    "fanfocus": ("R14", "Esc 뒤 초점", "fan"), "fanchg": ("R14", "선택창이 바뀌어도", "fan"), "tiphide": ("R14", "작전창이 숨어도", "fan"), "tipoff": ("R14", "화면을 떠나도", "fan"),
    "morwipe": ("M5", "등장 닦기", "mor"), "textalign": ("R5e", "글자 가운데", "pitch"), "morlow": ("M1", "l568 사기 판 자리", "mor"), "ctxover": ("M7", "카드가 점수판", "mor"),
    "histcap": ("M7", "이력이 점수판", "mor"), "low395": ("R3t", "h390 메뉴 틈", "tactic"), "pvwarn": ("PV2", "목록 밖 경고가 옛 판 안내", "P2"), "pvfloor": ("PV2", "거부 안내 없음", "P2"),
    "tpcap": ("L9", "투구 반원 잘림", "pitch"), "roleface": ("R13f", "p320 타자 턱 잘림", "face"), "head360": ("R2h", "머리 틈", "hist"), "pccw": ("L10", "pc 이름표가 문자중계 밑", "views"), "pc3cut": ("R4n", "pc 보이는 줄", "comm"), "wideshort": ("L10", "w649 이름표가 문자중계 밑", "views"), "wideband": ("L10", "b1099 이름표가 문자중계 밑", "views"),
    "pvfail": ("PV2", "파일 거부 안내가 옛 판", "P2"), "pvhurl": ("PV2", "해시로 고른 판의 주소", "P2"), "pvtitle": ("PV2", "첫 판 탭 제목", "P2"), "pvstack": ("PV2", "첫 로드 오류 머리", "P2"), "pvhash": ("PV2", "해시 바뀜 오류", "P2"),
}
SECTIONS = ["face", "fan", "hist", "comm", "menu", "hud", "mor", "views", "pitch", "tactic"]
if NEG.on and NEG.m in EXPECT:
    _k, _why, _ = EXPECT[NEG.m]; NEG.expects(f"{_k}&&{_why}")

def want(sec):
    if NEG.on: return NEG.m in EXPECT and sec in EXPECT[NEG.m][2].split(",")
    only = set(x.strip() for x in os.environ.get("V246_ONLY", "").split(",") if x.strip())
    return not only or sec in only

results = []
def ck(key, name, ok, det=""):
    results.append((key, name, bool(ok), det)); print(f"  {'✅' if ok else '❌'} {key} {name}" + (f" — {det}" if det and not ok else ""), flush=True)
def shot(pg, name):
    if SHOTS and not NEG.on:
        Path(SHOTS).mkdir(parents=True, exist_ok=True); pg.screenshot(path=str(Path(SHOTS) / f"v246_{name}.png"))

# ───────────────────────── W · 배선 ─────────────────────────
def flow_static():
    print("\n[W] 배선")
    html = (ROOT / "game.html").read_text(encoding="utf-8")
    links = re.findall(r'<link rel="stylesheet" href="(styles/[^"]+)">', html)
    m = re.search(r'<script src="src/17-faceoff-fx\.js"></script>\s*<script src="src/18-v243-hud\.js"></script>\s*<script src="src/19-v243-camera\.js"></script>\s*<script src="src/20-v243-hud-fix\.js"></script>\s*<script src="src/21-v243-r2\.js"></script>\s*<script src="src/22-v246-hud\.js"></script>', html)
    want_l = ["styles/50-v243-hud.css", "styles/51-v243-hud-fix.css", "styles/52-v243-r2.css", "styles/53-v245-hud.css", "styles/54-v246-hud.css"]
    ck("W1", "배선 — CSS 50 → 54 · 스크립트 17 → 22 연속 · 제목 v246", links[-5:] == want_l and bool(m) and "<title>콜업나인 v246</title>" in html, f"마지막 CSS={links[-5:]} 스크립트={bool(m)}")

# ───────────────────────── 공용 ─────────────────────────
def open_page(br, vw, vh, dsf, mobile=True):
    ctx = br.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=dsf, has_touch=mobile, is_mobile=mobile)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    if NEG.on and NEG.m in REWRITE:
        per = {}
        for f, a, b in REWRITE[NEG.m]: per.setdefault(f, []).append((a, b))
        for f, pairs in per.items():
            def _rw(route, request=None, *, pairs=pairs):
                r = route.fetch(); body = r.text()
                for a, b in pairs:
                    if body.count(a) == 1: body = body.replace(a, b)
                    else: NEG.stale.append(f"잘라낼 계약 문자열이 소스에 {body.count(a)}번: " + a[:70])
                hd = {k: v for k, v in r.headers.items() if k.lower() not in ("content-length", "content-encoding")}
                route.fulfill(status=r.status, headers=hd, body=body)
            pg.route("**/" + f, _rw)
    pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load", timeout=300000); pg.wait_for_timeout(1200)
    pg.evaluate("()=>{try{TapGate.disable();}catch(e){} G._openingStarted=true; goScreen('lobby');}"); pg.wait_for_timeout(300)
    return ctx, pg, errs

# 효과 기록 — Element.prototype.animate 를 감싸 22 의 WAAPI 효과(id 가 c9-)를 모은다. CSS 애니메이션 · 전이는 getAnimations 로 따로 본다
HOOK = r"""()=>{ if(window.__fxA) return; window.__fxA = []; const a0 = Element.prototype.animate;
  Element.prototype.animate = function(k, o){ const a = a0.call(this, k, o); window.__fxA.push({ a, el: this, t: performance.now() }); return a; }; }"""
FXLOG = r"""(since)=>window.__fxA.filter(x => x.t >= since && /^c9-/.test(x.a.id || '')).map(x => { const e = x.el, row = e.closest && e.closest('.hud-cnt-row');
  return { id: x.a.id, tid: e.id || '', cls: (e.className && e.className.baseVal != null) ? e.className.baseVal : String(e.className || ''), b: e.getAttribute ? e.getAttribute('data-b') : null,
    row: row ? [...row.parentElement.children].filter(n => n.classList.contains('hud-cnt-row')).indexOf(row) : -1,
    end: (x.a.effect.getTiming().delay || 0) + (+x.a.effect.getTiming().duration || 0) }; })"""
NOW = "()=>performance.now()"
R = """(e) => { if(!e) return null; const q = e.getBoundingClientRect(); return [+q.left.toFixed(2), +q.top.toFixed(2), +q.right.toFixed(2), +q.bottom.toFixed(2)]; }"""

def setv(pg, w, h, wait=900):
    pg.set_viewport_size({"width": w, "height": h}); pg.wait_for_timeout(wait)

def wait_input(pg, sec):
    """엔진이 사람 입력을 기다리는 순간(잠기지 않은 투구 반원 · 부채꼴) — 엔진은 그 약속을 기다리며 멈춰 있다"""
    try:
        pg.wait_for_function("()=>{ const p = document.getElementById('tactic-panel'), m = document.getElementById('s-game').dataset.c9Mode; return !!p && !p.classList.contains('locked') && !p.classList.contains('hidden') && (m === 'pitch' || m === 'fan'); }", timeout=sec * 1000)
        pg.wait_for_timeout(300); return True
    except Exception:
        return False

# ───────────────────────── 얼굴 ─────────────────────────
FACE_JS = r"""async () => { const out = [];
  for(const f of document.querySelectorAll('#c9-matchup .c9-face')){
    const cs = getComputedStyle(f), m = /url\("?(.*?)"?\)$/.exec(cs.backgroundImage); if(!m){ out.push({ art: f.dataset.art || null, none: true }); continue; }
    const img = new Image(); img.src = m[1]; try{ await img.decode(); }catch(e){}
    const W = f.clientWidth, H = f.clientHeight, iw = img.naturalWidth, ih = img.naturalHeight;
    const sz = cs.backgroundSize.split(' '), ps = cs.backgroundPosition.split(' ');
    const val = (s, ref) => s.endsWith('%') ? parseFloat(s) / 100 * ref : parseFloat(s);
    let bw, bh;
    if(sz[0] === 'auto' && sz[1]){ bh = val(sz[1], H); bw = bh * iw / ih; } else if(sz[1] === 'auto' || sz.length === 1){ bw = val(sz[0], W); bh = bw * ih / iw; } else { bw = val(sz[0], W); bh = val(sz[1], H); }
    const px = ps[0].endsWith('%') ? (W - bw) * parseFloat(ps[0]) / 100 : parseFloat(ps[0]), py = ps[1].endsWith('%') ? (H - bh) * parseFloat(ps[1]) / 100 : parseFloat(ps[1]);
    const band = 3, row = f.closest('.c9-player-row'), fr = f.getBoundingClientRect(), rl = row ? row.querySelector('.c9-player-role') : null;
    let top = 0, bot = H - band, rc = null;   // 얼굴 창 위에 겹친 역할 딱지(감사: ≤379 에서 입 · 턱을 덮었다)는 보이는 창에서 뺀다
    if(rl){ const q = rl.getBoundingClientRect(); if(q.width > 0 && q.right > fr.left + 1 && q.left < fr.right - 1 && q.bottom > fr.top + 1 && q.top < fr.bottom - 1){
      rc = [+(q.top - fr.top).toFixed(1), +(q.bottom - fr.top).toFixed(1)]; if((q.top + q.bottom) / 2 > fr.top + H / 2) bot = Math.min(bot, q.top - fr.top); else top = Math.max(top, q.bottom - fr.top); } }
    out.push({ art: f.dataset.art || null, role: row ? (row.querySelector('.c9-player-role') || {}).textContent : null, W, H, iw, ih, bw: +bw.toFixed(2), bh: +bh.toFixed(2),
      x0: +((0 - px) / bw).toFixed(3), x1: +((W - px) / bw).toFixed(3), y0: +((top - py) / bh).toFixed(3), y1: +((bot - py) / bh).toFixed(3), rc,
      tf: cs.transform, ratio: +((bw / bh) / (iw / ih)).toFixed(3) });
  }
  return out; }"""
FACE_CARD = dict(y0=0.10, y1=0.73, x0=0.14, x1=0.89)
FACE_UC = {"uc-batter": dict(y0=0.22, y1=0.66, x0=0.37, x1=0.94), "uc-pitcher": dict(y0=0.03, y1=0.50, x0=0.19, x1=0.85)}
def face_bad(v, lim, tag):
    bad = []
    if v.get("none"): return [f"{tag} 원화 없음"]
    nums = [v.get(k) for k in ("iw", "ih", "bw", "bh", "x0", "x1", "y0", "y1", "ratio")]
    if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in nums) or not (v["iw"] > 0 and v["ih"] > 0):
        return [f"{tag} 원화 크기 · 창 계산 불가(NaN · 0 — 비교가 늘 거짓이 된다) iw {v.get('iw')} ih {v.get('ih')} y {v.get('y0')}~{v.get('y1')}"]
    if abs(v["ratio"] - 1) > 0.01 or v["tf"] not in ("none", ""): bad.append(f"{tag} 비율 · 변형 {v['ratio']} {v['tf']}")
    if v["y1"] < lim["y1"]: bad.append(f"{tag} 턱 잘림 y1 {v['y1']} < {lim['y1']}")
    if v["y0"] > lim["y0"]: bad.append(f"{tag} 위 잘림 y0 {v['y0']} > {lim['y0']}")
    if v["x0"] > lim["x0"] or v["x1"] < lim["x1"]: bad.append(f"{tag} 옆 잘림 x {v['x0']}~{v['x1']}")
    return bad
def sec_face(pg):
    print("\n[face] 얼굴")
    for (nm, w, h) in (("phone", 390, 844), ("short", 360, 780), ("p320", 320, 568), ("s375", 375, 667), ("pc", 1280, 800)):
        setv(pg, w, h, 1500 if nm == "p320" else 900); pg.evaluate("()=>window.__c9ActualHUD.refresh()"); pg.wait_for_timeout(300)
        fs = pg.evaluate(FACE_JS); MEAS[f"R13f_{nm}"] = fs; bad = []
        cards = [v for v in fs if v.get("art") in (None, "card")]
        for v in cards: bad += face_bad(v, FACE_CARD, f"{nm} {v.get('role')}")
        ck("R13f", f"{nm} 카드 원화 얼굴 창 " + " · ".join(f"{v.get('role')} y {v.get('y0')}~{v.get('y1')} x {v.get('x0')}~{v.get('x1')}" for v in fs), bool(cards) and not bad, "; ".join(bad) or ("측정 불가(카드 원화 표본 0)" if not cards else ""))
    setv(pg, 390, 844, 900)
    # 유저캐: 지금 대결 카드 객체를 잠깐 유저캐로(18 의 faceSrc · data-art 경로 그대로) — 재고 되돌린다
    res = pg.evaluate(r"""async () => { const H = window.__c9ActualHUD, k = H.liveKeys && H.liveKeys(); if(!k) return { err: 'liveKeys 없음' };
      const st = H.liveStats(k), out = {}, keep = [];
      try{
        for(const [o, role] of [[st.bo, '타자'], [st.po, '투수']]){ if(!o) continue; keep.push([o, o.type, o.id]); o.type = 'userchar'; o.id = String(o.id) + '__v246'; }
        H.refresh(); await new Promise(r => setTimeout(r, 400));
        out.rows = [...document.querySelectorAll('#c9-matchup .c9-face')].map(f => ({ art: f.dataset.art || null, role: (f.closest('.c9-player-row').querySelector('.c9-player-role') || {}).textContent }));
      } finally { for(const [o, t, id] of keep){ o.type = t; o.id = id; } }
      return out; }""")
    # 유저캐 상태를 잰 뒤 되돌린 상태라 다시 유저캐로 세우고 재는 대신, 같은 evaluate 안에서 FACE_JS 를 부른다
    res2 = pg.evaluate("async () => { const H = window.__c9ActualHUD, k = H.liveKeys(), st = H.liveStats(k), keep = []; try{ for(const o of [st.bo, st.po]){ if(!o) continue; keep.push([o, o.type, o.id]); o.type = 'userchar'; o.id = String(o.id) + '__v246'; } H.refresh(); await new Promise(r => setTimeout(r, 400)); return await (" + FACE_JS + ")(); } finally { for(const [o, t, id] of keep){ o.type = t; o.id = id; } H.refresh(); } }")
    pg.wait_for_timeout(400)
    MEAS["R13u"] = {"arts": res, "faces": res2}; bad = []
    arts = sorted({v.get("art") for v in res2})
    for v in res2:
        a = v.get("art")
        if a not in FACE_UC: bad.append(f"{v.get('role')} 유저캐 data-art {a!r}"); continue
        bad += face_bad(v, FACE_UC[a], f"{v.get('role')} {a}")
        if v["y1"] - v["y0"] > 0.62: bad.append(f"{v.get('role')} {a} 창이 너무 넓음(얼굴이 작다) {v['y1'] - v['y0']:.3f}")
    after = pg.evaluate("()=>[...document.querySelectorAll('#c9-matchup .c9-face')].map(f => f.dataset.art || null)")
    if any(a not in (None, "card") for a in after): bad.append(f"되돌린 뒤 data-art {after}")
    ck("R13u", f"유저캐 얼굴 data-art {arts} · " + " · ".join(f"{v.get('art')} y {v.get('y0')}~{v.get('y1')} x {v.get('x0')}~{v.get('x1')}" for v in res2 if not v.get('none')),
       len(res2) >= 2 and not bad, "; ".join(bad) or ("측정 불가" if len(res2) < 2 else ""))

# ───────────────────────── 부채꼴 · 타격 ⓘ ─────────────────────────
LBL = {"0": (38.8, 90.6), "1": (105, 51.8), "2": (171.2, 90.6)}
FAN_LBL_JS = r"""(E) => { const w = document.querySelector('#tactic-btns > div'), sc = w.getBoundingClientRect().width / 210;
  return [...document.querySelectorAll('#tactic-btns .pg')].filter(b => E[b.dataset.i]).map(b => { const l = b.querySelector('.c9-action-label'), r = l.getBoundingClientRect(), br = b.getBoundingClientRect();
    const cx = (r.left + r.right) / 2, cy = (r.top + r.bottom) / 2, hit = document.elementFromPoint(cx, cy);
    return { i: b.dataset.i, t: l.textContent, dx: +((cx - br.left) / sc - E[b.dataset.i][0]).toFixed(2), dy: +((cy - br.top) / sc - E[b.dataset.i][1]).toFixed(2), hit: !!(hit && hit.closest('.pg') === b) }; }); }"""
INFO_JS = r"""() => { const p = document.getElementById('tactic-panel').getBoundingClientRect(), w = document.querySelector('#tactic-btns > div'), sc = w ? w.getBoundingClientRect().width / 210 : 1;
  return [...document.querySelectorAll('#tactic-btns .mlog-info')].map(i => { const r = i.getBoundingClientRect(), cs = getComputedStyle(i), hit = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2);
    return { fan: i.classList.contains('c9-fan-info'), w: +r.width.toFixed(1), h: +r.height.toFixed(1), vis: cs.visibility, op: +cs.opacity, disp: cs.display, hit: !!hit && (hit === i || i.contains(hit)),
      dr: +((p.right - r.right) / sc).toFixed(2), db: +((p.bottom - r.top) / sc).toFixed(2), role: i.getAttribute('role'), tab: i.tabIndex }; }); }"""
def sec_fan(pg):
    print("\n[fan] 부채꼴 글자 · 타격 ⓘ")
    ok = V.wait_mode(pg, "fan", 180)
    if not ok: ck("R5c", "부채꼴 도달", False, "fan 미도달"); return
    pg.wait_for_timeout(500)
    for (nm, w, h) in (("phone", 390, 844), ("pc", 1280, 800), ("p320", 320, 568)):
        setv(pg, w, h, 900)
        L = pg.evaluate(FAN_LBL_JS, {k: list(v) for k, v in LBL.items()}); MEAS[f"R5c_fan_{nm}"] = L
        shot(pg, f"fan_{nm}")
        bad = [f"{x['t']} 무게중심에서 ({x['dx']}, {x['dy']})" for x in L if abs(x["dx"]) > 2 or abs(x["dy"]) > 2] + [f"{x['t']} 글자 자리가 제 조각 밖" for x in L if not x["hit"]]
        ck("R5c", f"{nm} 부채꼴 글자 가운데 " + " · ".join(f"{x['t']} ({x['dx']},{x['dy']})" for x in L), len(L) == 3 and not bad, "; ".join(bad) or ("측정 불가" if len(L) != 3 else ""))
    setv(pg, 390, 844, 900)
    I = pg.evaluate(INFO_JS); MEAS["R14_fan"] = I; fan = [x for x in I if x["fan"]]
    bad = []
    if len(fan) != 1: bad.append(f"타격 ⓘ 없음(개수 {len(fan)})")
    else:
        f = fan[0]
        if not (f["w"] >= 18 and f["h"] >= 18 and f["vis"] == "visible" and f["op"] >= 0.8 and f["disp"] != "none"): bad.append(f"타격 ⓘ 안 보임 {f}")
        if not f["hit"]: bad.append("타격 ⓘ 가운데가 다른 요소")
        if f["role"] != "button" or f["tab"] != 0: bad.append(f"타격 ⓘ 키보드 {f['role']} {f['tab']}")
    pts = pg.evaluate(r"""(P) => { const w = document.querySelector('#tactic-btns > div'), r = w.getBoundingClientRect(), sc = r.width / 210;
      return Object.entries(P).map(([i, [ox, oy]]) => { const h = document.elementFromPoint(r.left + ox * sc, r.top + oy * sc), b = h && h.closest('.pg'); return [i, b ? b.dataset.i : null]; }); }""", {k: list(v) for k, v in V.PG_PT.items()})
    bad += [f"노림 조각 {i} 누르는 점이 {got}" for i, got in pts if i != got]
    opened = closed = None
    if fan:
        c = pg.evaluate("()=>{ const r = document.querySelector('#tactic-btns .c9-fan-info').getBoundingClientRect(); return [(r.left + r.right) / 2, (r.top + r.bottom) / 2]; }")
        TIP = "()=>{ const t = document.getElementById('mlog-tip'); return t ? [getComputedStyle(t).display, t.textContent.includes('구종')] : null; }"
        pg.mouse.click(*c); pg.wait_for_timeout(300); opened = pg.evaluate(TIP)
        pg.mouse.click(*c); pg.wait_for_timeout(300); closed = pg.evaluate(TIP) is None
        pg.mouse.click(*c); pg.wait_for_timeout(300); re_open = pg.evaluate(TIP)
        pg.evaluate("()=>{ const a = document.activeElement; if(a && a.blur) a.blur(); }")   # 클릭이 ⓘ 에 준 초점을 먼저 뺀다 — 안 빼면 '초점이 ⓘ 로 돌아옴' 이 늘 참(2차 검토)
        pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
        esc = [pg.evaluate(TIP) is None, pg.evaluate("()=>document.activeElement && document.activeElement.classList.contains('c9-fan-info')")]
        pg.evaluate("()=>{ try{ closeMlogTip(); }catch(e){} }"); pg.wait_for_timeout(150)
        if not (opened and opened[0] != "none" and opened[1]): bad.append(f"타격 ⓘ 를 눌러도 구종 툴팁 없음 {opened}")
        if not closed: bad.append("다시 눌러도 툴팁이 안 닫힘")
        if not re_open: bad.append("세 번째 누름에 안 열림")
        if not esc[0]: bad.append("Esc 로 안 닫힘")
        elif not esc[1]: bad.append("Esc 뒤 초점이 ⓘ 로 안 돌아옴")
        closed = [closed, re_open is not None, esc]
        # 선택창이 바뀌면 · 작전창이 숨으면 · 경기 화면을 떠나면 닫힌다(툴팁은 body 의 fixed 라 창과 같이 숨지 않는다)
        OPEN = "()=>{ const i = document.querySelector('#tactic-btns .c9-fan-info'); if(!i) return false; i.click(); const t = document.getElementById('mlog-tip'); return !!t && t.dataset.c9From === 'fan'; }"
        o1 = pg.evaluate(OPEN); pg.evaluate("()=>{ const b = document.getElementById('tactic-btns'); b.replaceChildren(...b.childNodes); }"); pg.wait_for_timeout(150); chg = pg.evaluate(TIP)
        o2 = pg.evaluate(OPEN); pg.evaluate("()=>{ showTacticPanel(false); showTacticPanel(true); }"); pg.wait_for_timeout(150); hid = pg.evaluate(TIP)
        o3 = pg.evaluate(OPEN)
        off = pg.evaluate("async ()=>{ const sg = document.getElementById('s-game'); sg.classList.remove('on'); await new Promise(r => setTimeout(r, 80)); const t = !!document.getElementById('mlog-tip'); sg.classList.add('on'); await new Promise(r => setTimeout(r, 120)); return t; }")
        pg.evaluate("()=>{ try{ closeMlogTip(); }catch(e){} }"); pg.wait_for_timeout(200)
        if not (o1 and o2 and o3): bad.append(f"닫힘 검사 준비 — 타격 ⓘ 로 툴팁이 안 열림 {[o1, o2, o3]}")
        if chg is not None: bad.append("선택창이 바뀌어도 툴팁이 남음")
        if hid is not None: bad.append("작전창이 숨어도 툴팁이 남음")
        if off: bad.append("경기 화면을 떠나도 툴팁이 남음")
        closed += [chg is None, hid is None, not off]
    MEAS["R14_fan_click"] = [opened, closed]
    ck("R14", f"부채꼴 타격 ⓘ {fan[0] if fan else None} · 노림 점 {pts}", not bad, "; ".join(bad))
    return fan[0] if fan else None

# ───────────────────────── 이력 머리 · 펼침 ─────────────────────────
HEAD_JS = r"""(strs) => { const m = document.getElementById('c9-history-more'), t = document.getElementById('c9-history-title'), c = document.getElementById('c9-history-count'), keep = c.textContent;
  const cs = getComputedStyle(m), pr = parseFloat(cs.paddingRight), pl = parseFloat(cs.paddingLeft), out = {}, H = document.getElementById('c9-history'), hs = getComputedStyle(H),
    hw = H.getBoundingClientRect().width - ['paddingLeft', 'paddingRight', 'borderLeftWidth', 'borderRightWidth'].reduce((a, k) => a + parseFloat(hs[k]), 0);
  for(const s of strs){ c.textContent = s; const hb = m.getBoundingClientRect(), tb = t.getBoundingClientRect(), cb = c.getBoundingClientRect();
    out[s || '(빈)'] = { right: +(hb.right - pr - tb.right).toFixed(2), left: s ? +(cb.left - (hb.left + pl)).toFixed(2) : null, gap: s ? +(tb.left - cb.right).toFixed(2) : null, bw: +hb.width.toFixed(1), hw: +hw.toFixed(1), title: t.textContent, tw: +tb.width.toFixed(1) }; }
  c.textContent = keep; return out; }"""
def head_bad(nm, st, res):
    bad = []
    for s, v in res.items():
        if s == "(빈)":
            if abs(v["right"]) > 1.5: bad.append(f"{nm} {st} 대기 오른끝 {v['right']}")
        else:
            if abs(v["right"]) > 1.5: bad.append(f"{nm} {st} {s} 오른끝 어긋남 {v['right']}")
            if v["left"] is None or abs(v["left"]) > 1.5: bad.append(f"{nm} {st} {s} 개수 왼끝 {v['left']}")
            if v["gap"] is None or v["gap"] < 8: bad.append(f"{nm} {st} {s} 머리 틈 {v['gap']} < 8(제목이 개수 바로 옆)")
        if abs(v["bw"] - v["hw"]) > 1: bad.append(f"{nm} {st} 단추 폭 {v['bw']} ≠ 칸 내용 폭 {v['hw']}")
        if v["tw"] < 1: bad.append(f"{nm} {st} 제목 안 그려짐")
    return bad
ANIM_JS = r"""() => { const sg = document.getElementById('s-game'), h = document.getElementById('c9-history'), m = document.getElementById('c9-history-more'), g = document.getElementById('c9-hg');
  const was = sg.classList.contains('c9-history-open'); m.click();
  const tm = a => { const t = a.effect.getTiming(); return Math.round((t.delay || 0) + (+t.duration || 0)); };
  return { was, now: sg.classList.contains('c9-history-open'), aria: m.getAttribute('aria-expanded'), ids: h.getAnimations().map(a => [a.id, tm(a)]), sub: h.getAnimations({ subtree: true }).map(tm),
    hg: g ? g.getAnimations().map(a => [a.id, tm(a)]) : [], hgd: g ? getComputedStyle(g).display : null, hgz: g ? +getComputedStyle(g).zIndex : null,
    hz: +getComputedStyle(h).zIndex, pz: +getComputedStyle(document.getElementById('tactic-panel')).zIndex, cz: +getComputedStyle(document.getElementById('cw-wrap')).zIndex,
    xz: +getComputedStyle(document.getElementById('c9-context')).zIndex }; }"""
AFTER_JS = r"""() => { const h = document.getElementById('c9-history'), g = document.getElementById('c9-hg');
  return { n: h.getAnimations({ subtree: true }).length, clip: getComputedStyle(h).clipPath, inl: h.style.clipPath, hgd: g ? getComputedStyle(g).display : 'none', hgn: g ? g.getAnimations().length : 0 }; }"""
def sec_hist(pg):
    print("\n[hist] 이력 머리 · 펼침")
    V.wait_mode(pg, "fan", 120); pg.wait_for_timeout(300)
    bad = []
    for (nm, w, h) in (("phone", 390, 844), ("land", 844, 390), ("pc", 1280, 800), ("e710", 710, 800), ("p320", 320, 568), ("short", 360, 780), ("s375", 375, 667)):
        setv(pg, w, h, 1500 if nm == "p320" else 900)
        r1 = pg.evaluate(HEAD_JS, ["16구", "노림 12회", "노림 0회", ""]); MEAS[f"R2h_{nm}"] = r1; bad += head_bad(nm, "접힘", r1)
        if nm in ("phone", "pc"):
            pg.evaluate("()=>document.getElementById('c9-history-more').click()"); pg.wait_for_timeout(500)
            r2 = pg.evaluate(HEAD_JS, ["16구"]); MEAS[f"R2h_{nm}_open"] = r2; bad += head_bad(nm, "펼침", r2)
            if "접기" not in r2["16구"]["title"]: bad.append(f"{nm} 펼침 제목 {r2['16구']['title']!r}")
            pg.evaluate("()=>document.getElementById('c9-history-more').click()"); pg.wait_for_timeout(500)
    setv(pg, 390, 844, 900)
    ck("R2h", "이력 머리 — 제목은 칸 오른끝 · 개수는 왼끝 · 틈 ≥ 8 · 단추 = 칸 내용 폭(일곱 화면 · 펼침 · 빈 개수)", not bad, "; ".join(bad[:8]))
    # 애니메이션
    bad = []; a1 = pg.evaluate(ANIM_JS); MEAS["R2a_open"] = a1
    if a1["was"] or not a1["now"] or a1["aria"] != "true": bad.append(f"상태 지연 — 누른 순간 펼침 {a1['now']} aria {a1['aria']}")
    hist = [d for i, d in a1["ids"] if i == "c9-hist"]
    if not hist: bad.append(f"펼침 애니메이션 없음 {a1['ids']}")
    elif max(hist) > 260: bad.append(f"펼침 애니메이션 길이 {hist}")
    if a1["sub"] and max(a1["sub"]) > 420: bad.append(f"칩 애니메이션 끝 {max(a1['sub'])}ms")
    pg.wait_for_timeout(650); e1 = pg.evaluate(AFTER_JS); MEAS["R2a_open_after"] = e1
    if e1["n"] or e1["clip"] != "none" or e1["inl"]: bad.append(f"펼친 뒤 남은 효과 {e1}")
    a2 = pg.evaluate(ANIM_JS); MEAS["R2a_close"] = a2
    if not a2["was"] or a2["now"] or a2["aria"] != "false": bad.append(f"상태 지연 — 누른 순간 접힘 {a2['now']} aria {a2['aria']}")
    hg = [d for i, d in a2["hg"] if i == "c9-hg"]
    if not hg or a2["hgd"] != "block": bad.append(f"접힘 애니메이션 없음 {a2['hg']} {a2['hgd']}")
    elif max(hg) > 260: bad.append(f"접힘 애니메이션 길이 {hg}")
    if hg and not ((a2["hgz"] or 0) > max(a2["pz"], a2["cz"]) and a2["hz"] > a2["hgz"] and a2["xz"] > a2["hgz"]): bad.append(f"잔상 z {a2['hgz']} — 작전창 {a2['pz']} · 중계 {a2['cz']} 위, 접히는 이력 {a2['hz']} · 대결 카드 {a2['xz']} 아래여야")
    pg.wait_for_timeout(650); e2 = pg.evaluate(AFTER_JS); MEAS["R2a_close_after"] = e2
    if e2["n"] or e2["hgd"] != "none" or e2["hgn"]: bad.append(f"접은 뒤 남은 효과 {e2}")
    # 공수 교대 자동 접힘(18 F07 은 클래스만 지운다) — 진행 중 애니메이션을 끊는다
    pg.evaluate("()=>document.getElementById('c9-history-more').click()")
    pg.evaluate("()=>document.getElementById('s-game').classList.remove('c9-history-open')")
    f7 = pg.evaluate(AFTER_JS); MEAS["R2a_f07"] = f7
    pg.evaluate("()=>{ const sg = document.getElementById('s-game'); sg.classList.add('c9-history-open'); }"); pg.wait_for_timeout(50)
    pg.evaluate("()=>document.getElementById('c9-history-more').click()"); pg.wait_for_timeout(650)
    if f7["n"] or f7["inl"]: bad.append(f"자동 접힘 뒤 애니메이션이 남음 {f7}")
    # 모션 최소화
    pg.emulate_media(reduced_motion="reduce")
    try:
        r1 = pg.evaluate(ANIM_JS); pg.wait_for_timeout(50); r2 = pg.evaluate(ANIM_JS)
        MEAS["R2a_reduce"] = [r1, r2]
        if r1["ids"] or r2["hg"] or not r1["now"] or r2["now"]: bad.append(f"최소화에서 효과 {r1['ids']} {r2['hg']}")
    finally:
        pg.emulate_media(reduced_motion="no-preference"); pg.wait_for_timeout(300)
    st = pg.evaluate("()=>document.getElementById('s-game').classList.contains('c9-history-open')")
    if st: pg.evaluate("()=>document.getElementById('c9-history-more').click()"); pg.wait_for_timeout(400)
    ck("R2a", f"이력 펼침/접힘 — 즉시 상태 · 펼침 {hist} · 접힘 {hg} · 뒤처리 · 자동 접힘 · 최소화", not bad, "; ".join(bad))

# ───────────────────────── 문자중계 ─────────────────────────
COMM_JS = r"""() => { const c = document.getElementById('commentary'), w = document.getElementById('cw-wrap'), cr = c.getBoundingClientRect(), ls = [...c.querySelectorAll('.cl')];
  const ws = getComputedStyle(w), wb = w.getBoundingClientRect(), it = Math.max(cr.top, wb.top + parseFloat(ws.borderTopWidth) + parseFloat(ws.paddingTop)), ib = Math.min(cr.bottom, wb.bottom - parseFloat(ws.borderBottomWidth) - parseFloat(ws.paddingBottom));
  const vis = ls.filter(l => { const r = l.getBoundingClientRect(), ov = Math.min(r.bottom, ib) - Math.max(r.top, it); return r.height > 0 && ov >= r.height - 0.5; });
  return { wh: +w.getBoundingClientRect().height.toFixed(1), ch: +cr.height.toFixed(1), n: ls.length, nv: vis.length, top: vis.length ? vis[0].textContent : null, first: ls.length ? ls[0].textContent : null,
    st: c.scrollTop, col0: ls[0] ? getComputedStyle(ls[0]).color : null, col1: ls[1] ? getComputedStyle(ls[1]).color : null, open: document.getElementById('s-game').classList.contains('c9-commentary-open') }; }"""
def sec_comm(pg):
    print("\n[comm] 문자중계")
    bad = []
    pg.evaluate(HOOK); t0 = pg.evaluate(NOW)
    pg.evaluate("()=>{ addComm('v246 검사 줄 A', ''); }"); pg.wait_for_timeout(500)
    clfx = [x for x in pg.evaluate(FXLOG, t0) if x["id"] == "c9-cl"]
    MEAS["R4n_clfx"] = clfx
    if not clfx: bad.append("새 줄 효과 없음(c9-cl)")
    for (nm, w, h) in (("phone", 390, 844), ("pc", 1280, 800), ("pc700", 1280, 700), ("w649", 1280, 649), ("land", 844, 390)):
        setv(pg, w, h, 800)
        c = pg.evaluate(COMM_JS); MEAS[f"R4n_{nm}"] = c
        if c["open"]: bad.append(f"{nm} 펼친 상태로 시작")
        if c["wh"] > 80: bad.append(f"{nm} 접힌 중계 높이 {c['wh']}")
        if c["n"] < 3: bad.append(f"{nm} 줄 표본 {c['n']} < 3 — 측정 불가")
        elif c["nv"] != 3: bad.append(f"{nm} 보이는 줄 {c['nv']} (줄 {c['n']})")
        if c["first"] != "v246 검사 줄 A" or c["top"] != c["first"]: bad.append(f"{nm} 최신 줄이 맨 위 아님 — 첫 줄 {c['first']!r} · 보이는 첫 줄 {c['top']!r}")
        if c["st"] > 0.5: bad.append(f"{nm} 접힘 scrollTop {c['st']}")
        if c["col0"] != "rgb(255, 249, 237)" or c["col1"] == c["col0"]: bad.append(f"{nm} 최신 강조 색 {c['col0']} / {c['col1']}")
    setv(pg, 390, 844, 800)
    # 펼쳐 읽던 자리 — 줄을 채우고 30px 내려 둔 채 새 줄이 와도 같은 줄이 같은 자리
    pg.evaluate("()=>{ for(let i = 1; i <= 10; i++) _commAppend('v246 채움 ' + i, ''); }")
    pg.evaluate("()=>document.querySelector('#c9-live-label button').click()"); pg.wait_for_timeout(500)
    keep = pg.evaluate(r"""() => { const c = document.getElementById('commentary'); c.scrollTop = 30; const cr = c.getBoundingClientRect();
      const a = [...c.querySelectorAll('.cl')].find(l => l.getBoundingClientRect().bottom > cr.top + 2); a.dataset.v246a = '1';
      return { st: c.scrollTop, y: +(a.getBoundingClientRect().top - cr.top).toFixed(2), t: a.textContent, max: c.scrollHeight - c.clientHeight }; }""")
    pg.evaluate("()=>_commAppend('v246 검사 줄 B', '')"); pg.wait_for_timeout(200)
    k2 = pg.evaluate(r"""() => { const c = document.getElementById('commentary'), cr = c.getBoundingClientRect(), a = c.querySelector('[data-v246a]');
      const y = +(a.getBoundingClientRect().top - cr.top).toFixed(2); delete a.dataset.v246a; return { st: c.scrollTop, y, first: c.firstElementChild.textContent }; }""")
    MEAS["R4n_keep"] = [keep, k2]
    if keep["max"] < 30: bad.append(f"펼친 중계 스크롤 여유 부족 {keep}")
    elif abs(k2["y"] - keep["y"]) > 2 or k2["st"] <= keep["st"]: bad.append(f"펼쳐 읽던 자리 이동 {keep} → {k2}")
    if k2["first"] != "v246 검사 줄 B": bad.append(f"펼친 중계 최신 줄이 맨 위 아님 {k2['first']!r}")
    pg.evaluate("()=>document.querySelector('#c9-live-label button').click()"); pg.wait_for_timeout(500)
    c = pg.evaluate(COMM_JS); MEAS["R4n_refold"] = c
    if c["st"] > 0.5 or c["top"] != "v246 검사 줄 B": bad.append(f"다시 접은 뒤 접힘 scrollTop {c['st']} · 보이는 첫 줄 {c['top']!r}")
    if c["wh"] > 80: bad.append(f"다시 접은 높이 {c['wh']}")
    ck("R4n", "문자중계 3줄 · 최신이 맨 위 · 새 줄 효과 · 접힘 scrollTop 0 · 강조 = 첫 줄 · 펼쳐 읽던 자리 유지", not bad, "; ".join(bad))

# ───────────────────────── 메뉴 ─────────────────────────
TOOLS_JS = r"""() => { const t = document.getElementById('c9-tools'), cs = getComputedStyle(t);
  return { tr: t.getAnimations().filter(a => a instanceof CSSTransition).map(a => a.transitionProperty), an: t.getAnimations({ subtree: true }).length, op: cs.opacity, tf: cs.transform, vis: cs.visibility, pe: cs.pointerEvents,
    open: document.getElementById('s-game').classList.contains('c9-menu-open') }; }"""
def sec_menu(pg):
    print("\n[menu] 메뉴 판 · 값")
    pg.evaluate(HOOK); bad = []
    pos = pg.evaluate("()=>{ const sg = document.getElementById('s-game'); if(sg.classList.contains('c9-menu-open')) document.getElementById('c9-menu-toggle').click(); return null; }"); pg.wait_for_timeout(400)
    pg.evaluate("()=>document.getElementById('c9-menu-toggle').click()")
    a = pg.evaluate(TOOLS_JS); pg.wait_for_timeout(450); b = pg.evaluate(TOOLS_JS)
    MEAS["A1"] = [a, b]
    if not a["open"] or not a["tr"]: bad.append(f"여는 전이 없음 {a}")
    if not (b["op"] == "1" and b["tf"] in ("none", "matrix(1, 0, 0, 1, 0, 0)") and b["vis"] == "visible" and b["pe"] != "none"): bad.append(f"연 뒤 판 {b}")
    # A2 값 굴림 · 팝
    t0 = pg.evaluate(NOW)
    txt = pg.evaluate("()=>{ setSpeed(2); return document.getElementById('c9-menu-toggle').innerText; }"); pg.wait_for_timeout(120)
    L1 = pg.evaluate(FXLOG, t0)
    t1 = pg.evaluate(NOW)
    txt2 = pg.evaluate("()=>{ toggleAutoTactic(); return document.getElementById('c9-menu-toggle').innerText; }"); pg.wait_for_timeout(120)
    L2 = pg.evaluate(FXLOG, t1)
    pg.evaluate("()=>{ toggleAutoTactic(); setSpeed(1); }"); pg.wait_for_timeout(300)
    MEAS["A2"] = {"txt": txt, "L1": L1, "txt2": txt2, "L2": L2}
    bad2 = []
    if not txt.startswith("2×"): bad2.append(f"배속 글자 즉시 아님 {txt!r}")
    roll1 = [x["cls"] for x in L1 if x["id"] == "c9-roll"]
    if roll1 != ["c9-menu-speed"]: bad2.append(f"배속 값 굴림 {roll1}")
    if not any(x["id"] == "c9-pop" and x["tid"] == "spd-2" for x in L1): bad2.append(f"선택 팝 없음 {[(x['id'], x['tid']) for x in L1]}")
    roll2 = [x["cls"] for x in L2 if x["id"] == "c9-roll"]
    if roll2 != ["c9-menu-mode"]: bad2.append(f"자동/수동 값 굴림 {roll2}")
    if "자동" not in txt2: bad2.append(f"자동 글자 즉시 아님 {txt2!r}")
    # 닫기
    btn = pg.evaluate("()=>{ const r = document.getElementById('spd-3').getBoundingClientRect(); return [(r.left + r.right) / 2, (r.top + r.bottom) / 2]; }")
    pg.evaluate("()=>document.getElementById('c9-menu-toggle').click()"); pg.wait_for_timeout(450)
    c = pg.evaluate(TOOLS_JS); hit = pg.evaluate("(p)=>{ const e = document.elementFromPoint(p[0], p[1]); return e ? (e.id || e.className || e.tagName) : null; }", btn)
    MEAS["A1_close"] = [c, hit]
    if c["open"] or c["vis"] != "hidden" or c["pe"] != "none": bad.append(f"닫힌 판 {c}")
    if hit in ("spd-3",): bad.append("닫힌 판 단추가 눌린다")
    ck("A1", f"메뉴 판 열기/닫기 — 전이 {a['tr']} · 연 뒤 {b['op']} {b['tf']} · 닫힘 {c['vis']}", not bad, "; ".join(bad))
    ck("A2", f"메뉴 값 — 배속 굴림 {roll1} · 팝 · 자동/수동 굴림 {roll2}", not bad2, "; ".join(bad2))

# ───────────────────────── 카운트 · 베이스 ─────────────────────────
BASEFILL = "()=>[1,2,3].map(k => getComputedStyle(document.getElementById('hud-base' + k)).fill)"
def sec_hud(pg):
    print("\n[hud] 카운트 · 베이스")
    # A2 의 자동/수동 토글이 걸려 있던 선택을 풀어 엔진이 투구 중일 수 있다 — 엔진의 카운트 · 베이스 갱신이 섞이지 않게 입력 대기에서 잰다(2차 검토 N5)
    if not wait_input(pg, 180):
        ck("A3", "카운트 · 베이스 — 엔진 입력 대기 도달", False, "입력 대기 미도달 — 측정 불가"); return
    pg.evaluate(HOOK)
    pg.evaluate("()=>{ updateHudCount(0, 0); updateHudStatus(0, [false, false, false]); }"); pg.wait_for_timeout(500)
    # A3 같은 값
    t0 = pg.evaluate(NOW)
    pg.evaluate("()=>{ updateHudCount(0, 0); updateHudStatus(0, [false, false, false]); }"); pg.wait_for_timeout(1000)
    L3 = pg.evaluate(FXLOG, t0); MEAS["A3"] = L3
    ck("A3", f"같은 값이면 효과 0 (1초 · {len(L3)}개)", not L3, f"같은 값에 효과 {[(x['id'], x['cls'], x['b']) for x in L3][:6]}")
    # A4 카운트
    bad = []
    t0 = pg.evaluate(NOW); pg.evaluate("()=>updateHudCount(1, 0)")
    n1 = pg.evaluate("()=>[...document.querySelectorAll('#game-hud .c9-cnt-n')].map(n => n.textContent)"); pg.wait_for_timeout(100)
    L = pg.evaluate(FXLOG, t0); rows = sorted(x["row"] for x in L if x["id"] == "c9-cnt")
    if n1[:2] != ["1", "0"]: bad.append(f"숫자 즉시 아님 {n1}")
    if rows != [0]: bad.append(f"B 증가 카운트 효과 줄 {rows}")
    pg.evaluate("()=>updateHudCount(2, 1)"); pg.wait_for_timeout(350)
    t0 = pg.evaluate(NOW); pg.evaluate("()=>updateHudCount(0, 0)"); pg.wait_for_timeout(100)
    L = pg.evaluate(FXLOG, t0); rows2 = sorted(x["row"] for x in L if x["id"] == "c9-cnt")
    if rows2 != [0, 1]: bad.append(f"리셋 카운트 효과 줄 {rows2}")
    MEAS["A4"] = [rows, rows2]
    ck("A4", f"카운트 — 증가 {rows} · 리셋 {rows2}(0 B · 1 S · 2 O)", not bad, "; ".join(bad))
    # A5 베이스
    bad = []
    t0 = pg.evaluate(NOW); f1 = pg.evaluate("()=>{ updateHudStatus(0, [true, false, false]); return [1,2,3].map(k => getComputedStyle(document.getElementById('hud-base' + k)).fill); }")
    pg.wait_for_timeout(120); L = pg.evaluate(FXLOG, t0); b1 = sorted(x["b"] for x in L if x["id"] == "c9-bfx")
    t0 = pg.evaluate(NOW); f2 = pg.evaluate("()=>{ updateHudStatus(0, [false, true, false]); return [1,2,3].map(k => getComputedStyle(document.getElementById('hud-base' + k)).fill); }")
    pg.wait_for_timeout(120); L = pg.evaluate(FXLOG, t0); b2 = sorted(x["b"] for x in L if x["id"] == "c9-bfx")
    shot(pg, "hud_base")
    pg.evaluate("()=>updateHudStatus(0, [false, false, false])"); pg.wait_for_timeout(300)
    MEAS["A5"] = {"f1": f1, "b1": b1, "f2": f2, "b2": b2}
    Y = "rgb(255, 210, 60)"
    if b1 != ["1"]: bad.append(f"베이스 효과 1루 진입 {b1}")
    if b2 != ["1", "2"]: bad.append(f"베이스 효과 1 → 2루 {b2}")
    if f1[0] != Y or f1[1] == Y or f2[1] != Y or f2[0] == Y: bad.append(f"즉시 색 아님 {f1} / {f2}")
    ck("A5", f"베이스 — 진입 {b1} · 이동 {b2} · 계산 색 즉시", not bad, "; ".join(bad))
    # A6 최소화 · 스킵
    bad = []
    pg.emulate_media(reduced_motion="reduce")
    try:
        t0 = pg.evaluate(NOW)
        pg.evaluate("()=>{ updateHudCount(1, 0); updateHudStatus(0, [true, false, false]); }"); pg.wait_for_timeout(120)
        pg.evaluate("()=>document.getElementById('c9-history-more').click()"); pg.wait_for_timeout(50); pg.evaluate("()=>document.getElementById('c9-history-more').click()")
        Lr = pg.evaluate(FXLOG, t0)
        tr = pg.evaluate("()=>{ document.getElementById('c9-menu-toggle').click(); const n = document.getElementById('c9-tools').getAnimations({ subtree: true }).length; document.getElementById('c9-menu-toggle').click(); return n; }")
    finally:
        pg.emulate_media(reduced_motion="no-preference")
    pg.evaluate("()=>{ updateHudCount(0, 0); updateHudStatus(0, [false, false, false]); }"); pg.wait_for_timeout(300)
    t0 = pg.evaluate(NOW)
    # 스킵 깃발은 관찰자(MutationObserver — 마이크로태스크)가 돈 뒤에 내린다(실제 스킵은 그동안 계속 켜져 있다)
    clskip = pg.evaluate("async ()=>{ gameSkipped = true; try{ updateHudCount(1, 0); updateHudStatus(0, [true, false, false]); _commAppend('v246 스킵 줄', ''); const c = document.querySelector('#commentary .cl'); await new Promise(r => setTimeout(r, 30)); return [c.textContent, c.getAnimations().map(a => a.animationName || a.id || 'x')]; } finally { gameSkipped = false; } }"); pg.wait_for_timeout(120)
    Ls = pg.evaluate(FXLOG, t0)
    pg.evaluate("()=>{ updateHudCount(0, 0); updateHudStatus(0, [false, false, false]); }"); pg.wait_for_timeout(300)
    MEAS["A6"] = {"reduce": Lr, "tools": tr, "skip": Ls, "clskip": clskip}
    if clskip[0] != "v246 스킵 줄" or clskip[1]: bad.append(f"스킵 중 효과 — 새 중계 줄 {clskip}")
    if Lr or tr: bad.append(f"최소화에 효과 {[(x['id'], x['cls']) for x in Lr]} · 메뉴 판 {tr}")
    if Ls: bad.append(f"스킵 중 효과 {[(x['id'], x['cls']) for x in Ls]}")
    ck("A6", "모션 최소화 · 스킵 중 효과 0", not bad, "; ".join(bad))

# ───────────────────────── 사기 판 ─────────────────────────
MOR_JS = r"""() => { const b = document.getElementById('morale-badge'), hud = document.getElementById('game-hud'); if(!b) return null; const R = e => { if(!e) return null; const q = e.getBoundingClientRect(); return q.width && q.height ? [q.left, q.top, q.right, q.bottom] : null; };
  const cs = getComputedStyle(b), t = b.querySelector('.c9-mor-t'), bf = getComputedStyle(b, '::before');
  const others = {}; for(const id of ['c9-menu-toggle', 'c9-context', 'tactic-panel', 'c9-history', 'cw-wrap']){ const e = document.getElementById(id); if(e && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden') others[id] = R(e); }
  return { b: R(b), hud: R(hud), disp: cs.display, font: (t ? getComputedStyle(t) : cs).fontFamily, bfont: cs.fontFamily, clip: bf.clipPath, sw: b.scrollWidth, cw: b.clientWidth, vw: innerWidth, vh: innerHeight, others, txt: b.textContent, mor: b.dataset.c9Mor }; }"""
def ov(a, b): return a and b and min(a[2], b[2]) - max(a[0], b[0]) > 0.5 and min(a[3], b[3]) - max(a[1], b[1]) > 0.5
M7_JS = r"""() => { const R = e => { if(!e) return null; const cs = getComputedStyle(e); if(cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity < 0.05) return null; const q = e.getBoundingClientRect(); return q.width && q.height ? [q.left, q.top, q.right, q.bottom] : null; };
  return { open: document.getElementById('s-game').classList.contains('c9-history-open'), hud: R(document.getElementById('game-hud')), mor: R(document.getElementById('morale-badge')), ctx: R(document.getElementById('c9-context')), hist: R(document.getElementById('c9-history')), vw: innerWidth, vh: innerHeight }; }"""
# 칩 40개를 잠깐 더해(복제) 펼친 이력의 높이 상한을 잰다 — 재고 되돌린다
M7_MANY_JS = r"""async () => { const list = document.getElementById('c9-history-list'); if(!list) return null;
  const sg = document.getElementById('s-game'), more = document.getElementById('c9-history-more'), add = [];
  try{ if(!sg.classList.contains('c9-history-open')) more.click(); await new Promise(r => setTimeout(r, 650));   // 펼칠 때 목록을 다시 그린다(g4: 먼저 넣은 복제가 사라짐) — 펼친 뒤 넣는다
    let it2 = list.querySelector('.c9-history-item');
    if(!it2){ it2 = document.createElement('div'); it2.className = 'c9-history-item';   // 표본 0(구간만 도는 음성 대조) — 18 의 칩 모양 그대로 하나 만든다
      for(const [c, t] of [['c9-history-number', '01'], ['c9-history-type', '직구'], ['c9-history-course', '몸쪽']]){ const s = document.createElement('span'); s.className = c; s.textContent = t; it2.appendChild(s); } }
    for(let i = 0; i < 40; i++){ const c = it2.cloneNode(true); c.classList.add('c9-v246-fake'); list.appendChild(c); add.push(c); }
    await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); await new Promise(r => setTimeout(r, 150));
    const hi = document.getElementById('c9-history'), h = hi.getBoundingClientRect(), hud = document.getElementById('game-hud').getBoundingClientRect();
    return { top: h.top, bottom: h.bottom, hb: hud.bottom, sh: hi.scrollHeight, ch: hi.clientHeight };
  } finally { if(sg.classList.contains('c9-history-open')) more.click(); await new Promise(r => setTimeout(r, 450)); add.forEach(c => c.remove()); await new Promise(r => setTimeout(r, 200)); } }"""
def sec_mor(pg):
    print("\n[mor] 사기 판")
    pg.evaluate(HOOK)
    s1_0 = pg.evaluate("()=>(G.morale && G.morale.s1) || 0")   # 끝에 되돌린다(2차 검토 N7)
    # M5 경기 시작 — 엔진은 gamePlaying 을 켜기 직전에 부른다(05-playback). (가) 그 순서만 (나) 그 뒤 같은 틱에 화면 켜짐 관찰자가 먼저 그린 경우
    m5 = pg.evaluate("async () => { G.morale.s1 = 0; updateMoraleHUD(); const gp = gamePlaying; gamePlaying = false; G.morale.s1 = 1; updateMoraleHUD(); gamePlaying = gp; await new Promise(r => setTimeout(r, 80)); const b = document.getElementById('morale-badge'); return [b.style.display, !!b.querySelector('.c9-mor'), b.textContent]; }")
    m5b = pg.evaluate("async () => { G.morale.s1 = 0; updateMoraleHUD(); const gp = gamePlaying; gamePlaying = false; G.morale.s1 = 1; updateMoraleHUD(); gamePlaying = gp; updateMoraleHUD(); await new Promise(r => setTimeout(r, 90)); const w = document.querySelector('#morale-badge .c9-mor'); return [!!w, w ? w.getAnimations().map(a => a.id) : null]; }")
    MEAS["M5"] = [m5, m5b]; bad5 = []
    if not (m5[0] == "block" and m5[1]): bad5.append(f"시작 사기 배지가 안 보임 {m5}")
    if not (m5b[0] and "c9-morw" in (m5b[1] or [])): bad5.append(f"뒤늦은 보정이 다시 그려 등장 닦기(c9-morw)가 끊김 {m5b}")
    ck("M5", f"경기 시작 사기 — 켜진 뒤 배지 {m5[0]} · 관찰자가 먼저 그린 뒤 닦기 {m5b[1]}", not bad5, "; ".join(bad5))
    bad = []
    pg.evaluate("()=>{ G.morale.s1 = 1; updateMoraleHUD(); }"); pg.wait_for_timeout(500)
    for (nm, w, h) in (("phone", 390, 844), ("short", 360, 780), ("land", 844, 390), ("pc", 1280, 800), ("e710", 710, 800), ("p320", 320, 568), ("l568", 568, 320), ("l667s", 667, 331)):
        setv(pg, w, h, 900)
        m = pg.evaluate(MOR_JS); MEAS[f"M1_{nm}"] = m
        if not m or not m["b"]: bad.append(f"{nm} 사기 판 없음 {m}"); continue
        b, hd = m["b"], m["hud"]
        low = h <= 395 and w >= 520 and w * 5 >= h * 6   # 54 §11 낮은 가로 — 점수판 오른쪽 옆 · 세로 가운데
        if low:
            if abs(b[0] - (hd[2] + 6)) > 1.5 or abs((b[1] + b[3]) / 2 - (hd[1] + hd[3]) / 2) > 1.5: bad.append(f"{nm} 사기 판 자리(낮은 가로 — 점수판 오른쪽 옆) {[round(x, 1) for x in b]} · 점수판 {[round(x, 1) for x in hd]}")
        elif abs(b[0] - hd[0]) > 1.5 or abs(b[1] - (hd[3] + 5)) > 1.5: bad.append(f"{nm} 사기 판 자리 {[round(x, 1) for x in b]} · 점수판 {[round(x, 1) for x in hd]}")
        if b[0] < 0 or b[1] < 0 or b[2] > m["vw"] or b[3] > m["vh"]: bad.append(f"{nm} 화면 밖 {b}")
        if m["sw"] > m["cw"] + 1: bad.append(f"{nm} 잘림 {m['sw']}/{m['cw']}")
        if "monospace" in (m["font"] or "") or "monospace" in (m["bfont"] or ""): bad.append(f"{nm} 모노스페이스 {m['font']} / {m['bfont']}")
        if not m["clip"] or m["clip"] == "none": bad.append(f"{nm} 사선 판 없음")
        for k, r in m["others"].items():
            if ov(b, r): bad.append(f"{nm} {k} 와 겹침")
        if nm in ("phone", "l568"): shot(pg, f"mor_{nm}")
    setv(pg, 390, 844, 900)
    ck("M1", "사기 판 — 점수판 바로 아래(낮은 가로는 오른쪽 옆) · 화면 안 · 안 겹침 · 안 잘림 · 글꼴 · 사선 판(여덟 화면)", not bad, "; ".join(bad[:8]))
    # M2 변화 효과
    bad = []
    t0 = pg.evaluate(NOW); pg.evaluate("()=>{ G.morale.s1 = 2; updateMoraleHUD(); }"); pg.wait_for_timeout(120); up = sorted({x["id"] for x in pg.evaluate(FXLOG, t0)})
    pg.wait_for_timeout(300)
    t0 = pg.evaluate(NOW); pg.evaluate("()=>updateMoraleHUD()"); pg.wait_for_timeout(120); same = sorted({x["id"] for x in pg.evaluate(FXLOG, t0)})
    t0 = pg.evaluate(NOW); pg.evaluate("()=>{ G.morale.s1 = 1; updateMoraleHUD(); }"); pg.wait_for_timeout(120); down = sorted({x["id"] for x in pg.evaluate(FXLOG, t0)})
    pg.wait_for_timeout(1000); left = pg.evaluate("()=>document.getElementById('morale-badge').getAnimations({ subtree: true }).length")
    MEAS["M2"] = {"up": up, "same": same, "down": down, "left": left}
    if "c9-morv" not in up or "c9-mord" not in up: bad.append(f"오름 변화 효과 없음 {up}")
    if "c9-morv" not in down: bad.append(f"내림 변화 효과 없음 {down}")
    if same: bad.append(f"같은 값에 효과 {same}")
    if left: bad.append(f"1초 뒤 남은 효과 {left}")
    ck("M2", f"사기 변화 — 오름 {up} · 같은 값 {same} · 내림 {down}", not bad, ("변화 효과 없음 · " if ("오름" in "".join(bad) or "내림" in "".join(bad)) else "") + "; ".join(bad))
    # M3 누르기
    bad = []
    c = pg.evaluate("()=>{ const r = document.getElementById('morale-badge').getBoundingClientRect(); const x = (r.left + r.right) / 2, y = (r.top + r.bottom) / 2, e = document.elementFromPoint(x, y); return [x, y, !!e && (e.id === 'morale-badge' || !!e.closest('#morale-badge'))]; }")
    if not c[2]: bad.append("누르는 자리 — 배지 가운데가 다른 요소")
    pg.mouse.click(c[0], c[1]); pg.wait_for_timeout(250)
    tip = pg.evaluate("()=>{ const t = document.getElementById('morale-tip'), b = document.getElementById('morale-badge').getBoundingClientRect(); if(!t) return null; const r = t.getBoundingClientRect(); return { top: r.top, bb: b.bottom, mor: t.dataset.c9Mor, head: t.firstElementChild ? t.firstElementChild.textContent : '' }; }")
    if not tip: bad.append("누르는 자리 — 클릭에 툴팁 안 열림")
    else:
        if tip["top"] < tip["bb"] - 1: bad.append(f"툴팁이 판 아래가 아님 {tip}")
        if re.match(r"^[\U0001F525\U0001F4A7]", tip["head"] or ""): bad.append(f"툴팁 머리 이모지 {tip['head']!r}")
    pg.mouse.click(c[0], c[1]); pg.wait_for_timeout(250)
    if pg.evaluate("()=>!!document.getElementById('morale-tip')"): bad.append("다시 눌러도 툴팁이 안 닫힘")
    pg.evaluate("()=>document.getElementById('morale-badge').focus()"); pg.keyboard.press("Enter"); pg.wait_for_timeout(250)
    kb = pg.evaluate("()=>!!document.getElementById('morale-tip')")
    pg.keyboard.press("Enter"); pg.wait_for_timeout(250)
    if not kb: bad.append("키보드 Enter 로 안 열림")
    MEAS["M3"] = {"c": c, "tip": tip, "kb": kb}
    pg.evaluate("()=>{ try{ hideMoraleTip(); }catch(e){} G.morale.s1 = 0; updateMoraleHUD(); }"); pg.wait_for_timeout(200)
    m3_ck = True
    ck("M3", f"사기 판 누르기 — 가운데 · 클릭 툴팁 {tip and round(tip['top'] - tip['bb'], 1)} · Enter {kb}", not bad, "; ".join(bad))
    # M6 클리닝 광고처럼 경기 화면이 꺼졌다 켜지면(엔진 goScreen 이 배지를 숨기고 되살리지 않는다) — 켜진 뒤 배지가 다시 보인다
    m6 = pg.evaluate("""async () => { const sg = document.getElementById('s-game'); G.morale.s1 = 1; updateMoraleHUD(); await new Promise(r => setTimeout(r, 300));
      const b = document.getElementById('morale-badge'); b.style.display = 'none'; try{ hideMoraleTip(); }catch(e){} sg.classList.remove('on');
      await new Promise(r => setTimeout(r, 120)); sg.classList.add('on'); await new Promise(r => setTimeout(r, 200));
      const out = [b.style.display, !!b.querySelector('.c9-mor'), b.textContent];
      G.morale.s1 = 0; updateMoraleHUD(); return out; }""")
    pg.wait_for_timeout(1200); MEAS["M6"] = m6
    ck("M6", f"경기 화면 복귀(광고 뒤) 사기 판 {m6}", m6[0] == "block" and m6[1], f"복귀 뒤 사기 판이 안 보임 {m6}")
    # M7 낮은 가로 이력 펼침 — 점수판 · 사기 판이 안 덮인다(카드는 20 overCheck 가 펼친 동안 숨긴다) · 칩을 늘려도 펼친 이력 윗끝 ≥ 점수판 아래 + 4
    bad = []; out7 = {}
    pg.evaluate("()=>{ G.morale.s1 = 1; updateMoraleHUD(); }"); pg.wait_for_timeout(400)
    for (nm, w, h) in (("l568", 568, 320), ("l667s", 667, 331), ("l667", 667, 375), ("land", 844, 390)):
        setv(pg, w, h, 700)
        if pg.evaluate("()=>document.getElementById('s-game').classList.contains('c9-history-open')"): pg.evaluate("()=>document.getElementById('c9-history-more').click()"); pg.wait_for_timeout(500)
        pg.evaluate("()=>document.getElementById('c9-history-more').click()"); pg.wait_for_timeout(650)
        g = pg.evaluate(M7_JS)
        if nm == "l568": shot(pg, "mor_l568_hist_open")
        pg.evaluate("()=>document.getElementById('c9-history-more').click()"); pg.wait_for_timeout(500)
        many = pg.evaluate(M7_MANY_JS); out7[nm] = {"open": g, "many": many}
        if not g["open"] or not g["hud"] or not g["hist"]: bad.append(f"{nm} 측정 불가 {g}"); continue
        for k, who in (("ctx", "카드"), ("hist", "이력")):
            if ov(g[k], g["hud"]): bad.append(f"{nm} 펼친 이력 위 {who}가 점수판을 덮음 {[round(x) for x in g[k]]} · 점수판 {[round(x) for x in g['hud']]}")
            if g["mor"] and ov(g[k], g["mor"]): bad.append(f"{nm} 펼친 이력 위 {who}가 사기 판을 덮음 {[round(x) for x in g[k]]} · 사기 {[round(x) for x in g['mor']]}")
        if not many: bad.append(f"{nm} 칩 늘리기 측정 불가")
        else:
            if many["top"] < many["hb"] + 4: bad.append(f"{nm} 칩 40개 — 펼친 이력이 점수판까지 {round(many['top'])} < {round(many['hb'])}+4")
            if many["sh"] <= many["ch"]: bad.append(f"{nm} 칩 40개가 판을 안 넘침 sh {many['sh']} ch {many['ch']} — 상한 미적용 또는 칩 없음(측정)")
    setv(pg, 568, 320, 700)
    c = pg.evaluate("()=>{ const r = document.getElementById('morale-badge').getBoundingClientRect(); return [(r.left + r.right) / 2, (r.top + r.bottom) / 2]; }")
    pg.mouse.click(*c); pg.wait_for_timeout(250)
    tip = pg.evaluate("()=>{ const t = document.getElementById('morale-tip'), b = document.getElementById('morale-badge').getBoundingClientRect(); if(!t) return null; const r = t.getBoundingClientRect(); return { t: [r.left, r.top, r.right, r.bottom], b: [b.left, b.top, b.right, b.bottom], vw: innerWidth, vh: innerHeight }; }")
    if tip: pg.mouse.click(*c); pg.wait_for_timeout(250)
    out7["tip"] = tip
    if not tip: bad.append("l568 사기 판을 눌러도 툴팁 없음")
    elif tip["t"][1] < tip["b"][3] - 1 or abs(tip["t"][0] - tip["b"][0]) > 1.5 or tip["t"][2] > tip["vw"] + 0.5 or tip["t"][3] > tip["vh"] + 0.5: bad.append(f"l568 사기 툴팁 자리(판 아래 · 화면 안) {tip}")
    pg.evaluate("()=>{ try{ hideMoraleTip(); }catch(e){} }")
    setv(pg, 390, 844, 900); MEAS["M7"] = out7
    ck("M7", "낮은 가로 이력 펼침 — 점수판 · 사기 판 안 덮임 · 칩 40개 상한 · 사기 툴팁 화면 안 — " + " · ".join(f"{k} 카드 {'숨김' if v['open'].get('ctx') is None else '보임'}" for k, v in out7.items() if k != "tip" and v.get("open")), not bad, "; ".join(bad[:8]))
    pg.evaluate("(s)=>{ G.morale.s1 = s; updateMoraleHUD(); }", s1_0); pg.wait_for_timeout(300)

# ───────────────────────── 화면별 자리 ─────────────────────────
L9_VIEWS = [("phone", 390, 844), ("short", 360, 780), ("p320", 320, 568), ("w430", 430, 932), ("land", 844, 390), ("l667", 667, 375), ("e710", 710, 800),
            ("pc", 1280, 800), ("pc700", 1280, 700), ("pc1100", 1100, 650), ("pc649", 1280, 649), ("l568", 568, 320), ("l640", 640, 360), ("l667s", 667, 331), ("h385", 667, 385), ("h390", 667, 390)]
LOW4 = [("l568", 568, 320), ("l667s", 667, 331), ("h385", 667, 385), ("h390", 667, 390)]
L9_JS = r"""() => { const p = document.getElementById('tactic-panel').getBoundingClientRect(), m = document.getElementById('c9-menu-toggle').getBoundingClientRect();
  return { pr: +p.right.toFixed(2), mr: +m.right.toFixed(2), pt: +p.top.toFixed(2), mb: +m.bottom.toFixed(2), ph: document.getElementById('tactic-panel').clientHeight, psh: document.getElementById('tactic-panel').scrollHeight, pw: +p.width.toFixed(2), lw: document.getElementById('tactic-panel').offsetWidth, k: getComputedStyle(document.getElementById('s-game')).getPropertyValue('--c9-tp-k').trim(),
    docw: document.documentElement.scrollWidth, bodyw: document.body.scrollWidth, vw: innerWidth, mode: document.getElementById('s-game').dataset.c9Mode,
    ov: (() => { const P = document.getElementById('tactic-panel').getBoundingClientRect(), out = [];
      for(const id of ['c9-menu-toggle', 'cw-wrap', 'c9-history', 'c9-context', 'game-hud', 'morale-badge']){ const e = document.getElementById(id); if(!e) continue; const cs = getComputedStyle(e); if(cs.display === 'none' || cs.visibility === 'hidden') continue;
        const r = e.getBoundingClientRect(); const a = Math.max(0, Math.min(r.right, P.right) - Math.max(r.left, P.left)) * Math.max(0, Math.min(r.bottom, P.bottom) - Math.max(r.top, P.top)); if(a > 4) out.push([id, Math.round(a)]); }
      return out; })() }; }"""
L10_VIEWS = [("pc", 1280, 800), ("pc700", 1280, 700), ("pc1366", 1366, 768), ("pc1100", 1100, 650), ("pc1100h", 1100, 760), ("t1024", 1024, 768),
             ("w649", 1280, 649), ("w600", 1280, 600), ("w560", 1280, 560), ("w1100", 1100, 620), ("w1366", 1366, 640), ("w1024", 1024, 600),
             ("b1099", 1099, 650), ("b1080", 1080, 660), ("b1024", 1024, 700)]
L10_NEED = ("pc", "pc700", "pc1366", "pc1100", "pc1100h", "w649", "w600", "w1100", "b1099", "b1080")
L10_IN = ("pc", "pc700", "pc1366", "pc1100", "pc1100h", "t1024")   # 이름표가 중계 가로 범위 안에 있는 화면(실측) — 범위 안 표본(lblMaxY)이 있어야 가로 범위 판정이 산다   # 띠(문자중계 위끝 60px 위 ~ 아래끝 · 화면 전체 폭)에 이름표 표본이 있어야 하는 화면(실측 — 나머지는 기록만)
# 겹 캔버스 #c9-lbl-canvas(21 — PC 이름표) 픽셀(알파 > 40): 화면 전체 폭 · 문자중계 위끝 60px 위 ~ 아래끝 띠. 문자중계 사각형 안(행 아래끝 > 위끝)에 칠한 픽셀 = 밑에 깔린 이름표
LBL_JS = r"""() => { const c = document.getElementById('c9-lbl-canvas'), cw = document.getElementById('cw-wrap'); if(!c || !cw) return { err: !c ? 'no lbl canvas' : 'no cw' };
  const cr = c.getBoundingClientRect(), wr = cw.getBoundingClientRect(), sx = c.width / cr.width, sy = c.height / cr.height;
  const wx0 = (wr.left - cr.left) * sx, wx1 = (wr.right - cr.left) * sx;
  const yA = Math.max(0, Math.floor((wr.top - 60 - cr.top) * sy)), yB = Math.min(c.height, Math.ceil((wr.bottom - cr.top) * sy));
  if(yB <= yA) return { err: 'empty' };
  const w = c.width, d = c.getContext('2d').getImageData(0, yA, w, yB - yA).data;
  let maxB = -1, over = 0, cnt = 0;   // maxB = 문자중계 가로 범위 안 칠한 행의 아래끝(행 위끝 + 1/sy)
  for(let y = 0; y < yB - yA; y++){ const bot = (yA + y + 1) / sy + cr.top; let inn = 0;
    for(let x = 0; x < w; x++){ if(d[(y * w + x) * 4 + 3] > 40){ cnt++; if(x + 1 > wx0 && x < wx1) inn++; } }
    if(inn){ maxB = Math.max(maxB, bot); if(bot > wr.top + .01) over += inn; } }
  return { cwTop: +wr.top.toFixed(2), cwH: +wr.height.toFixed(1), cwX: [Math.round(wr.left), Math.round(wr.right)], lblMaxY: maxB < 0 ? null : +maxB.toFixed(2), gap: maxB < 0 ? null : +(wr.top - maxB).toFixed(2),
    overPx: Math.round(over / (sx * sy)), lblPx: Math.round(cnt / (sx * sy)), mode: document.getElementById('s-game').dataset.c9Mode };
}"""

def sec_views(pg):
    print("\n[views] 작전창 자리 · 문서 넘침")
    V.wait_mode(pg, "fan", 120); bad = []; out = {}
    s1_0 = pg.evaluate("()=>{ const s = (G.morale && G.morale.s1) || 0; G.morale.s1 = 1; updateMoraleHUD(); return s; }"); pg.wait_for_timeout(300)   # 사기 판을 켠 채 겹침을 본다(N7)
    for (nm, w, h) in L9_VIEWS:
        setv(pg, w, h, 900); v = pg.evaluate(L9_JS); out[nm] = v
        if nm in ("l568", "pc700"): shot(pg, f"views_{nm}")
        if abs(v["pr"] - v["mr"]) > 1: bad.append(f"{nm} 메뉴 오른끝 {v['mr']} ≠ 작전창 {v['pr']}")
        kw = {"pc": 1.24, "pc700": 1.12, "pc1100": 1.12}.get(nm, 1.0)
        if abs(v["pw"] - v["lw"] * kw) > 1: bad.append(f"{nm} 배율 단계 — 보이는 폭 {v['pw']} ≠ {v['lw']}×{kw}")
        if max(v["docw"], v["bodyw"]) > v["vw"]: bad.append(f"{nm} 문서 가로 넘침 {v['docw']}/{v['bodyw']} > {v['vw']}")
        for k, a in v["ov"]: bad.append(f"{nm} {'메뉴 겹침' if k == 'c9-menu-toggle' else '겹침 ' + k} {a}")
        if v["psh"] > v["ph"] + 1: bad.append(f"{nm} 부채꼴 잘림 {v['psh']}/{v['ph']}")
    setv(pg, 390, 844, 900); MEAS["L9"] = out
    pg.evaluate("(s)=>{ G.morale.s1 = s; updateMoraleHUD(); }", s1_0); pg.wait_for_timeout(200)
    ck("L9", "작전창 오른끝 = 메뉴 단추 오른끝 · PC 배율 단계 · 다른 HUD 와 안 겹침(낮은 가로 포함) · 문서 가로 넘침 0 — " + " · ".join(f"{k} {v['pr']}/{v['mr']}" for k, v in out.items()), not bad, "; ".join(bad[:8]))
    # L10 PC 이름표 ↔ 문자중계(3줄 — 납품 감사 F2 · 최종 검토 release F9: PC 카메라가 켜지는 넓고 짧은 화면도)
    bad = []; out = {}
    if V.wait_mode(pg, "fan", 60) is not True: bad.append("부채꼴 대기 실패 — 측정 불가")
    for (nm, w, h) in L10_VIEWS:
        setv(pg, w, h, 1300); v = pg.evaluate(LBL_JS)
        for _ in range(3):   # 연출 중엔 21 이 겹 캔버스를 비운다 — 표본이 0 이면 조금 기다려 다시
            if v.get("err") or v.get("lblPx"): break
            pg.wait_for_timeout(600); v = pg.evaluate(LBL_JS)
        out[nm] = v
        if v.get("err"): bad.append(f"{nm} 측정 불가 {v['err']}"); continue
        if v["overPx"] > 0: bad.append(f"{nm} 이름표가 문자중계 밑 {v['overPx']}px(이름표 아래 {v['lblMaxY']} > 위끝 {v['cwTop']} · 중계 x {v['cwX']})")
        if v.get("mode") != "fan": bad.append(f"{nm} 잰 순간 모드 {v.get('mode')} — 측정 불가")
    for nm in L10_NEED:
        if not out.get(nm, {}).get("err") and not out.get(nm, {}).get("lblPx"): bad.append(f"{nm} 띠 안 이름표 픽셀 0 — 표본 없음")
    for nm in L10_IN:
        if not out.get(nm, {}).get("err") and out.get(nm, {}).get("lblMaxY") is None: bad.append(f"{nm} 중계 가로 범위 안 이름표 표본 0 — 측정 불가")
    setv(pg, 390, 844, 900); MEAS["L10"] = out
    ck("L10", f"PC 이름표가 문자중계 밑에 안 깔림({len(L10_VIEWS)} 화면 · 겹 캔버스 픽셀 · 여유 px) — " + " · ".join(f"{k} {v.get('gap')}" for k, v in out.items()), not bad, "; ".join(bad))

# ───────────────────────── 투구 ─────────────────────────
PTC_JS = r"""(E) => { const out = []; for(const b of document.querySelectorAll('#tactic-btns .ptc')){ const tn = [...b.childNodes].find(n => n.nodeType === 3 && n.textContent.trim()); if(!tn){ out.push({ c: b.dataset.c, err: '글자 노드 없음' }); continue; }
    const rg = document.createRange(); rg.selectNodeContents(tn); const r = rg.getBoundingClientRect(), br = b.getBoundingClientRect(), sc = br.width / b.offsetWidth, e = E[b.dataset.c];
    const cx = (r.left + r.right) / 2, cy = (r.top + r.bottom) / 2, hit = document.elementFromPoint(cx, cy);
    out.push({ c: b.dataset.c, dx: +((cx - br.left) / sc - e[0]).toFixed(2), dy: +((cy - br.top) / sc - e[1]).toFixed(2), hit: !!hit && (hit === b || b.contains(hit)) }); } return out; }"""
PILL_JS = r"""() => { const w = document.querySelector('#tactic-btns > div'), wr = w.getBoundingClientRect(), sc = wr.width / 210;
  const ring = x => 164 - Math.sqrt(Math.max(0, 105 * 105 - (x - 105) * (x - 105)));
  return [...document.querySelectorAll('#tactic-btns .ptk')].map(p => { const r = p.getBoundingClientRect(), pm = p.querySelector('.c9-pm'), sub = p.querySelector('.btn-sub');
    const tn = [...p.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim()); let nameMid = null, tops = new Set();
    if(tn.length){ const rg = document.createRange(); rg.setStartBefore(tn[0]); rg.setEndAfter(tn[tn.length - 1]); const q = rg.getBoundingClientRect(); nameMid = (q.top + q.bottom) / 2; for(const c of rg.getClientRects()) if(c.width > 1) tops.add(Math.round(c.top)); }
    const pr = pm ? pm.getBoundingClientRect() : null;
    const x0 = (r.left - wr.left) / sc, x1 = (r.right - wr.left) / sc, bot = (r.bottom - wr.top) / sc; let top = 1e9; for(let x = x0; x <= x1; x += 1) top = Math.min(top, ring(x));
    return { t: p.innerText.replace(/\s+/g, ' ').trim(), pt: p.dataset.pt, top: +((r.top - wr.top) / sc).toFixed(2), bot: +bot.toFixed(2), h: +(r.height / sc).toFixed(2), x0: +x0.toFixed(1), x1: +x1.toFixed(1),
      gap: +(top - bot).toFixed(2), lines: tops.size, pmMid: pr ? +(((pr.top + pr.bottom) / 2 - nameMid) / sc).toFixed(2) : null, m: pm ? pm.dataset.m : null, before: sub ? getComputedStyle(sub, '::before').content : null,
      sw: p.scrollWidth, cw: p.clientWidth, sel: (p.getAttribute('style') || '').includes('2px solid') }; }); }"""
PILL3_JS = r"""async (names) => { const row = document.querySelector('#tactic-btns>div>div:nth-child(2)'); if(!row) return null; const base = row.querySelector('.ptk'); if(!base) return null;
  const tick = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const keep = [...row.children]; keep.forEach(k => k.remove()); const added = [];
  const wrap = document.querySelector('#tactic-btns > div'), wr = wrap.getBoundingClientRect(), sc = wr.width / 210;
  const ring = x => 164 - Math.sqrt(Math.max(0, 105 * 105 - (x - 105) * (x - 105)));
  try{
    for(const n of names){ const c = base.cloneNode(true); c.onclick = null; c.removeAttribute('style'); c.classList.remove('c9-pk-on', 'c9-pk-off'); const tn = [...c.childNodes].find(x => x.nodeType === 3); if(tn) tn.textContent = n; row.appendChild(c); added.push(c); }
    await tick();
    return added.map(e => { const r = e.getBoundingClientRect(); const x0 = (r.left - wr.left) / sc, x1 = (r.right - wr.left) / sc; let top = 1e9; for(let x = x0; x <= x1; x++) top = Math.min(top, ring(x));
      return { t: e.textContent.replace(/\s+/g, ''), sw: e.scrollWidth, cw: e.clientWidth, x0: +x0.toFixed(1), x1: +x1.toFixed(1), top: +((r.top - wr.top) / sc).toFixed(1), gap: +(top - (r.bottom - wr.top) / sc).toFixed(1) }; });
  } finally { added.forEach(c => c.remove()); keep.forEach(k => row.appendChild(k)); await tick(); } }"""
GRADE_JS = r"""() => { const pm = document.querySelector('#tactic-btns .ptk .c9-pm'); if(!pm) return null; const keep = pm.dataset.m, out = {};
  for(const m of ['S', 'A', 'B', 'C', 'D']){ pm.dataset.m = m; out[m] = getComputedStyle(pm).backgroundColor; } pm.dataset.m = keep; return out; }"""
SUB_JS = r"""() => [...document.querySelectorAll('#tactic-panel .ptibb, #tactic-panel #tactic-sub-btn')].map(b => { const ic = b.querySelector('.c9-ic'), t = b.querySelector('.c9-t'), br = b.getBoundingClientRect(), tr = t ? t.getBoundingClientRect() : null;
  const tx = t ? (() => { const rg = document.createRange(); rg.selectNodeContents(t); return rg.getBoundingClientRect(); })() : null;   // 글자 상자(칸 .c9-t 는 폭 100% 라 늘 가운데)
  return { id: b.id || b.className, txt: b.textContent, ic: ic ? getComputedStyle(ic).display : '(없음)', dx: tx && tx.width ? +(((tx.left + tx.right) / 2) - ((br.left + br.right) / 2)).toFixed(2) : null, ta: t ? getComputedStyle(t).textAlign : null,
    sw: t ? t.scrollWidth : 0, cw: t ? t.clientWidth : 0, sh: b.scrollHeight, ch: b.clientHeight, vis: br.width > 0 }; })"""
def sec_pitch(pg, fan_info):
    print("\n[pitch] 투구 반원 · 구종 알약")
    pg.evaluate("()=>setSpeed(3)"); ok = V.wait_mode(pg, "pitch", 360); pg.evaluate("()=>setSpeed(1)")
    if not ok: ck("R5L", "투구 반원 도달", False, "pitch 미도달 — 측정 불가"); return
    pg.wait_for_timeout(700); pg.evaluate(HOOK)
    # R14 투구 ⓘ 와 타격 ⓘ 자리
    I = pg.evaluate(INFO_JS); MEAS["R14_pitch"] = I; pi = [x for x in I if not x["fan"]]
    if fan_info is not None and pi:
        d = (abs(fan_info["dr"] - pi[0]["dr"]), abs(fan_info["db"] - pi[0]["db"]))
        ck("R14", f"타격 ⓘ 화면 자리 = 투구 ⓘ (오른 {fan_info['dr']}/{pi[0]['dr']} · 아래 {fan_info['db']}/{pi[0]['db']})", d[0] <= 1.5 and d[1] <= 1.5, f"자리 ≠ 투구 ⓘ {d}")
    elif fan_info is None and want("fan"):
        ck("R14", "타격 ⓘ 자리 비교", False, "타격 ⓘ 없음(비교 불가)")
    elif not pi:
        ck("R14", "투구 ⓘ", False, f"투구 ⓘ 없음 {I}")
    if pi:
        q = pi[0]; bq = []
        if not (q["w"] >= 14 and q["vis"] == "visible" and q["op"] >= 0.8 and q["disp"] != "none" and q["hit"]): bq.append(f"투구 ⓘ 안 보임/안 눌림 {q}")
        if abs(q["dr"]) > 1.5 or abs(q["db"] - 142) > 1.5: bq.append(f"투구 ⓘ 자리가 v245 와 다름(오른 {q['dr']} · 아래 {q['db']} — 0 · 142)")
        ck("R14", f"투구 ⓘ v245 자리 · 보임(오른 {q['dr']} · 아래 {q['db']})", not bq, "; ".join(bq))
    # R5c 반원 글자
    E = {"몸쪽": [38.8, 90.6], "한가운데": [105, 51.8], "바깥쪽": [171.2, 90.6]}
    for (nm, w, h) in (("phone", 390, 844), ("pc", 1280, 800)):
        setv(pg, w, h, 900)
        P = pg.evaluate(PTC_JS, E); MEAS[f"R5c_ptc_{nm}"] = P
        bad = [f"{x['c']} 무게중심에서 ({x.get('dx')}, {x.get('dy')})" for x in P if x.get("err") or abs(x["dx"]) > 2 or abs(x["dy"]) > 2] + [f"{x['c']} 글자 자리가 제 조각 밖" for x in P if not x.get("hit")]
        ck("R5c", f"{nm} 투구 반원 글자 가운데 " + " · ".join(f"{x['c']} ({x.get('dx')},{x.get('dy')})" for x in P), len(P) == 3 and not bad, "; ".join(bad) or ("측정 불가" if len(P) != 3 else ""))
    setv(pg, 390, 844, 900)
    # R5e 거르기 · 교체
    S = pg.evaluate(SUB_JS); MEAS["R5e"] = S; bad = []
    if len(S) != 2: bad.append(f"단추 수 {len(S)}")
    for s in S:
        if s["ic"] not in ("none", "(없음)"): bad.append(f"{s['id']} 이모지 보임")
        if s["dx"] is None or abs(s["dx"]) > 1: bad.append(f"{s['id']} 글자 가운데 {s['dx']}")
        if s["sw"] > s["cw"] + 1 or s["sh"] > s["ch"] + 1: bad.append(f"{s['id']} 잘림")
    if not any("거르기" in s["txt"] for s in S) or not any("교체" in s["txt"] for s in S): bad.append(f"글자 {[(s['txt']) for s in S]}")
    ck("R5e", "거르기 · 투수 교체 — 이모지 숨김 · 글자 가운데 · 안 잘림 · " + " / ".join(f"{s['txt']!r} {s['dx']}" for s in S), not bad, "; ".join(bad))
    # R5L 알약
    for (nm, w, h) in (("phone", 390, 844), ("pc", 1280, 800), ("p320", 320, 568)):
        setv(pg, w, h, 900)
        Pk = pg.evaluate(PILL_JS); MEAS[f"R5L_{nm}"] = Pk; bad = []
        shot(pg, f"pitch_{nm}")
        n = len(Pk)
        if not n: bad.append("알약 0 — 측정 불가")
        if any(p["lines"] != 1 or p["h"] > 26.5 for p in Pk): bad.append("한 줄 아님 " + str([(p["t"], p["lines"], p["h"]) for p in Pk]))
        if any("숙련도" in p["t"] or (p["before"] not in (None, "none", "normal", '""')) for p in Pk): bad.append("한 줄 아님 — '숙련도' 글자 " + str([(p["t"], p["before"]) for p in Pk]))
        if n and n <= 3 and max(p["top"] for p in Pk) - min(p["top"] for p in Pk) > 0.5: bad.append("높낮이 " + str([p["top"] for p in Pk]))
        if n == 4:
            r1 = [p for p in Pk if p["top"] < 10]; r2 = [p for p in Pk if p["top"] >= 10]
            if len(r1) != 2 or len(r2) != 2: bad.append("4개 2줄 아님")
        if any(p["pmMid"] is None or abs(p["pmMid"]) > 2 for p in Pk): bad.append("딱지 세로 가운데 " + str([p["pmMid"] for p in Pk]))
        if any(p["x0"] < -0.5 or p["x1"] > 210.5 for p in Pk): bad.append("감싸개 밖 " + str([(p["x0"], p["x1"]) for p in Pk]))
        if any(p["sw"] > p["cw"] + 1 for p in Pk): bad.append("알약 글자 잘림 " + str([(p["t"], p["sw"], p["cw"]) for p in Pk]))
        gaps = [p["gap"] for p in Pk]
        if n and (min(gaps) < 8 or min(gaps) > 14 or any(g < 6 for g in gaps)): bad.append(f"반원과 틈 {gaps}")
        ck("R5L", f"{nm} 구종 알약 {n}개 — " + " · ".join(f"{p['t']} 위 {p['top']} 틈 {p['gap']}" for p in Pk), n > 0 and not bad, "; ".join(bad))
    # 구종 3개 한 줄 — 실제 투수 레퍼토리의 가장 긴 조합(원래 알약을 잠깐 떼고 복제로 재고 되돌린다)
    for (nm, w, h) in (("phone", 390, 844), ("p320", 320, 568)):
        setv(pg, w, h, 900); bad = []; out = {}
        for combo in (["⭐체인지업", "체인지업", "슬라이더"], ["포심", "⭐슬라이더", "체인지업"], ["⭐슬라이더", "체인지업", "포크볼"]):
            r = pg.evaluate(PILL3_JS, combo); out["·".join(combo)] = r
            if not r: bad.append("알약 복제 실패 — 측정 불가"); continue
            if any(x["sw"] > x["cw"] + 1 for x in r): bad.append("3개 최악 글자 잘림 " + str([(x["t"], x["sw"], x["cw"]) for x in r]))
            if min(x["x0"] for x in r) < -0.5 or max(x["x1"] for x in r) > 210.5: bad.append("3개 최악 감싸개 밖 " + str([(x["x0"], x["x1"]) for x in r]))
            if len({x["top"] for x in r}) != 1: bad.append("3개 최악 높낮이 " + str([x["top"] for x in r]))
            if min(x["gap"] for x in r) < 6: bad.append("3개 최악 반원과 겹침 " + str([x["gap"] for x in r]))
        MEAS[f"R5L3_{nm}"] = out
        ck("R5L", f"{nm} 구종 3개 한 줄 최악 조합 — " + " · ".join(f"{k} {min(x['x0'] for x in v):.1f}~{max(x['x1'] for x in v):.1f}" for k, v in out.items() if v), not bad, "; ".join(bad[:4]))
    # L9 투구 반원 — 낮은 가로 네 화면에서 메뉴 단추와 틈 ≥4 · 다른 HUD 와 안 겹침(알약 4개면 2 × 2 로 가장 높다)
    bad = []; o9 = {}
    for (nm, w, h) in LOW4:
        setv(pg, w, h, 800); v = pg.evaluate(L9_JS); o9[nm] = v
        if v["pt"] - v["mb"] < 4: bad.append(f"{nm} 투구 반원 메뉴 틈 {v['pt'] - v['mb']:.1f}")
        for k, a in v["ov"]: bad.append(f"{nm} 투구 반원 겹침 {k} {a}")
        if v["psh"] > v["ph"] + 1: bad.append(f"{nm} 투구 반원 잘림 {v['psh']}/{v['ph']}")
    MEAS["L9_pitch"] = o9
    ck("L9", "투구 반원 낮은 가로 — 메뉴 틈 " + " · ".join(f"{k} {v['pt'] - v['mb']:.0f}" for k, v in o9.items()) + f" · 알약 {len(Pk)}개", not bad, "; ".join(bad))
    setv(pg, 390, 844, 900)
    g = pg.evaluate(GRADE_JS); MEAS["R5g"] = g
    ck("R5g", f"등급 딱지 색 {g}", bool(g) and len(set(g.values())) == 5, f"등급 색 겹침 {g}" if g else "등급 딱지 표본 없음 — 측정 불가")
    # R15 구종 ON/OFF
    bad = []; info = {}
    pk = pg.evaluate("()=>[...document.querySelectorAll('#tactic-btns .ptk')].map(b => [b.dataset.pt, (b.getAttribute('style') || '').includes('2px solid')])")
    if len(pk) < 2: bad.append(f"구종 1개 — 측정 불가 {pk}")
    else:
        orig = next((p for p, s in pk if s), None); other = next(p for p, s in pk if not s)
        c = pg.evaluate("(pt)=>{ const b = [...document.querySelectorAll('#tactic-btns .ptk')].find(b => b.dataset.pt === pt); const r = b.getBoundingClientRect(); return [(r.left + r.right) / 2, (r.top + r.bottom) / 2]; }", other)
        pg.mouse.click(*c); pg.wait_for_timeout(60)
        cls = pg.evaluate("()=>[...document.querySelectorAll('#tactic-btns .ptk')].map(b => [b.dataset.pt, b.classList.contains('c9-pk-on'), b.classList.contains('c9-pk-off')])")
        pg.wait_for_timeout(650)
        cls2 = pg.evaluate("()=>[...document.querySelectorAll('#tactic-btns .ptk')].map(b => [b.dataset.pt, b.classList.contains('c9-pk-on'), b.classList.contains('c9-pk-off')])")
        info = {"orig": orig, "other": other, "cls": cls, "after": cls2}
        on = [p for p, a, b in cls if a]; off = [p for p, a, b in cls if b]
        if on != [other]: bad.append(f"ON 없음/엉뚱 {on}")
        if off != [orig]: bad.append(f"OFF {off} (옛 {orig})")
        if any(a or b for p, a, b in cls2): bad.append(f"600ms 뒤 클래스 남음 {cls2}")
        # 전력투구 두 번 — 구종 효과 0
        hits = []
        for _ in range(2):
            pg.evaluate("()=>{ const b = document.querySelector('#tactic-btns .ptpow'); if(b) b.click(); }"); pg.wait_for_timeout(60)
            hits.append(pg.evaluate("()=>[...document.querySelectorAll('#tactic-btns .ptk')].filter(b => b.classList.contains('c9-pk-on') || b.classList.contains('c9-pk-off')).length"))
            pg.wait_for_timeout(500)
        info["pow"] = hits
        if any(hits): bad.append(f"토글에 구종 효과 {hits}")
        # 되돌림
        if orig:
            pg.evaluate("(pt)=>{ const b = [...document.querySelectorAll('#tactic-btns .ptk')].find(b => b.dataset.pt === pt); if(b) b.click(); }", orig); pg.wait_for_timeout(600)
    MEAS["R15"] = info
    ck("R15", f"구종 ON/OFF — {info.get('other')} ON · {info.get('orig')} OFF · 전력투구 {info.get('pow')}", not bad, "; ".join(bad))
    # R5p 누름 · 확정
    bad = []; cdp = None
    try:
        cdp = pg.context.new_cdp_session(pg); cdp.send("DOM.enable"); cdp.send("CSS.enable")
        nid = cdp.send("DOM.querySelector", {"nodeId": cdp.send("DOM.getDocument", {"depth": 0})["root"]["nodeId"], "selector": '#tactic-btns .ptc[data-c="바깥쪽"]'})["nodeId"]
        cdp.send("CSS.forcePseudoState", {"nodeId": nid, "forcedPseudoClasses": ["active"]}); pg.wait_for_timeout(350)
        tf, flt = pg.evaluate("()=>{ const s = getComputedStyle(document.querySelector('#tactic-btns .ptc[data-c=\"바깥쪽\"]')); return [s.transform, s.filter]; }")
        cdp.send("CSS.forcePseudoState", {"nodeId": nid, "forcedPseudoClasses": []}); pg.wait_for_timeout(300)
    except Exception as ex:
        tf = f"err {ex!r}"[:120]; flt = None
    m = re.match(r"matrix\(([-\d.e]+), ([-\d.e]+), ([-\d.e]+), ([-\d.e]+), ([-\d.e]+), ([-\d.e]+)\)", tf or "")
    if not m: bad.append(f"눌린 변형 측정 불가 {tf}")
    else:
        sc_, ty_ = float(m.group(1)), float(m.group(6))
        if abs(sc_ - 0.94) > 0.005: bad.append(f"누름 scale {sc_}(.94 여야 — .96 이면 전역 button:active 에 54 누름 규칙이 진 것)")
        if abs(ty_) > 0.01: bad.append(f"누름이 아래로 밀림 ty {ty_}(전역 :active 의 translateY)")
    if "brightness(1.2)" not in (flt or ""): bad.append(f"누름 밝기 {flt}")
    c = pg.evaluate("()=>{ const r = document.querySelector('#tactic-btns .ptc[data-c=\"한가운데\"]').getBoundingClientRect(); return [(r.left + r.right) / 2, r.top + (r.bottom - r.top) * 0.35]; }")
    hit = pg.evaluate("(p)=>{ const e = document.elementFromPoint(p[0], p[1]); return e && e.closest('.ptc') ? e.closest('.ptc').dataset.c : null; }", c)
    pg.mouse.click(*c); pg.wait_for_timeout(40)
    pk1 = pg.evaluate("()=>[...document.querySelectorAll('#tactic-btns .c9-picked')].map(b => b.dataset.c || b.className)")
    pg.wait_for_timeout(320)
    op = pg.evaluate("()=>[document.getElementById('tactic-panel').classList.contains('locked'), [...document.querySelectorAll('#tactic-btns button')].map(b => [b.dataset.c || b.className.replace('tactic-btn ', ''), +getComputedStyle(b).opacity])]")
    pk2 = None
    if op[0]:
        pk2 = pg.evaluate("()=>{ const b = document.querySelector('#tactic-btns .ptc[data-c=\"몸쪽\"]'); if(!b || !document.getElementById('tactic-panel').classList.contains('locked')) return null; b.click(); return [...document.querySelectorAll('#tactic-btns .c9-picked')].map(b => b.dataset.c || b.className); }")
        if pk2 is not None and any(x != "한가운데" for x in pk2): bad.append(f"잠긴 창에서 다른 조각도 확정 표시 {pk2}")
        elif pk2 is not None and pk2 != ["한가운데"]: bad.append(f"잠긴 창 클릭 뒤 확정 표시가 사라짐 {pk2}")
    else: bad.append("확정 뒤 작전창이 안 잠김(잠금 미도달 — 측정 불가)")
    MEAS["R5p"] = {"tf": tf, "flt": flt, "hit": hit, "picked": pk1, "op": op, "locked2": pk2}
    if pk1 != ["한가운데"]: bad.append(f"확정 표시 {pk1} (누른 곳 {hit})")
    others = [o for k, o in op[1] if k != "한가운데"]
    if op[0] and others and max(others) > 0.5: bad.append(f"확정 뒤 나머지 흐림 {op[1]}")
    ck("R5p", f"작전창 누름 {tf[:40] if isinstance(tf, str) else tf} · 확정 {pk1} · 잠금 {op[0]}", not bad, "; ".join(bad))

# ───────────────────────── 작전 선택창 ─────────────────────────
TSEL_JS = r"""() => { const p = document.getElementById('tactic-panel'), pr = p.getBoundingClientRect(), head = document.getElementById('tactic-head'), cs = getComputedStyle(p);
  const bs = [...document.querySelectorAll('#tactic-btns .tactic-btn')].map(b => { const r = b.getBoundingClientRect(), t = b.querySelector('.c9-t'), ic = b.querySelector('.c9-ic'), d = b.querySelector('.tb-desc'), hit = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2);
    return { txt: b.textContent, h: +r.height.toFixed(1), fs: t ? parseFloat(getComputedStyle(t).fontSize) : (b.querySelector('.tb-label') ? parseFloat(getComputedStyle(b.querySelector('.tb-label')).fontSize) : 0), ic: ic ? getComputedStyle(ic).display : '(없음)',
      dws: d ? getComputedStyle(d).whiteSpace : null, dto: d ? getComputedStyle(d).textOverflow : null, hit: !!hit && (hit === b || b.contains(hit)), r: [r.left, r.top, r.right, r.bottom] }; });
  return { mode: document.getElementById('s-game').dataset.c9Mode, mb: document.getElementById('c9-menu-toggle').getBoundingClientRect().bottom, head: head ? [getComputedStyle(head).display, head.getBoundingClientRect().height] : null, bg: [cs.backgroundImage, cs.backgroundColor], pr: [pr.left, pr.top, pr.right, pr.bottom], vw: innerWidth, vh: innerHeight, bs }; }"""
def sec_tactic(pg):
    print("\n[tactic] 작전 선택창")
    # 엔진이 사람 입력을 기다리는 순간(잠기지 않은 투구 · 부채꼴 창)에 띄운다 — 엔진은 그 약속을 기다리며 멈춰 있어 선택창을 덮어쓰지 않는다
    #   (1차 실행: R5p 클릭 직후에 띄워 엔진의 다음 투구 창이 덮어씀 → 다섯 화면 모두 'pitch')
    try:
        pg.wait_for_function("()=>{ const p = document.getElementById('tactic-panel'), m = document.getElementById('s-game').dataset.c9Mode; return !!p && !p.classList.contains('locked') && !p.classList.contains('hidden') && (m === 'pitch' || m === 'fan'); }", timeout=180000)
    except Exception:
        ck("R3t", "작전 선택창 — 엔진 입력 대기 도달", False, "입력 대기 미도달 — 측정 불가"); return
    pg.wait_for_timeout(300)
    # 도루 찬스를 띄운 5칸(강공 · 번트 · 히트앤런 · 2루 도루 · 홈스틸) — 가장 높은 선택창. 찬스 배수는 바로 되돌린다(약속 실행부는 동기)
    pg.evaluate("()=>{ const m0 = STEAL.userOfferMult; STEAL.userOfferMult = 1e9; try{ window.__v246tp = chooseTactic(false, [{spd:70},null,{spd:60}], 0, null, null); } finally { STEAL.userOfferMult = m0; } }"); pg.wait_for_timeout(700)
    bad = []; out = {}
    for (nm, w, h) in (("phone", 390, 844), ("short", 360, 780), ("land", 844, 390), ("pc", 1280, 800), ("l667", 667, 375)) + tuple(LOW4):
        setv(pg, w, h, 800); t = pg.evaluate(TSEL_JS); out[nm] = t
        if t["mode"] != "tactic" or not t["bs"]: bad.append(f"{nm} 작전 선택창 아님 {t['mode']}"); continue
        if len(t["bs"]) != 5: bad.append(f"{nm} 도루 찬스 5칸 아님 {len(t['bs'])}")
        if t["pr"][1] - t["mb"] < 4: bad.append(f"{nm} 메뉴 틈 {t['pr'][1] - t['mb']:.1f}")
        if t["head"] and t["head"][0] != "none" and t["head"][1] > 0: bad.append(f"{nm} 머리 보임")
        if t["bg"][0] != "none" or t["bg"][1] not in ("rgba(0, 0, 0, 0)", "transparent"): bad.append(f"{nm} 판 배경 {t['bg']}")
        for b in t["bs"]:
            if b["fs"] < 14: bad.append(f"{nm} 이름 글자 크기 {b['fs']} {b['txt'][:8]}")
            if b["h"] < 40: bad.append(f"{nm} 단추 높이 {b['h']}")
            if b["ic"] not in ("none", "(없음)"): bad.append(f"{nm} 이모지 보임 {b['txt'][:6]}")
            if b["dws"] != "nowrap" or b["dto"] != "ellipsis": bad.append(f"{nm} 설명 한 줄 아님 {b['dws']} {b['dto']}")
            if not b["hit"]: bad.append(f"{nm} 단추 가운데가 다른 요소 {b['txt'][:8]}")
            r = b["r"]
            if r[0] < t["pr"][0] - 1 or r[2] > t["pr"][2] + 1 or r[1] < 0 or r[3] > t["vh"]: bad.append(f"{nm} 작전창 · 화면 밖 {b['txt'][:6]} {[round(x) for x in r]}")
        if nm == "phone": shot(pg, "tactic_phone")
    setv(pg, 390, 844, 800); MEAS["R3t"] = out
    ck("R3t", "작전 선택창 5칸 — 머리 · 판 없음 · 이름 ≥14 · 단추 ≥40 · 설명 한 줄 · 이모지 숨김 · 눌림 · 작전창 안 · 낮은 가로 메뉴 틈 " + " · ".join(f"{k} {v['pr'][1] - v['mb']:.0f}" for k, v in out.items() if v.get("bs") and k in dict((x[0], 1) for x in LOW4)), not bad, "; ".join(bad[:8]))
    # 잔상
    bad = []
    c = pg.evaluate("()=>{ const b = document.querySelector('#tactic-btns .tactic-btn[data-v]'); if(!b) return null; const r = b.getBoundingClientRect(); return [(r.left + r.right) / 2, (r.top + r.bottom) / 2]; }")
    if c is None: ck("R3g", "작전 잔상", False, "작전 단추 없음(선택창 아님)"); return
    pg.mouse.click(*c)
    g1 = pg.evaluate("(p)=>{ const g = document.querySelector('.c9-tgh'); const e = document.elementFromPoint(p[0], p[1]); return g ? [true, e === g || (!!e && g.contains(e))] : [false, false]; }", c)
    pg.wait_for_timeout(500); g2 = pg.evaluate("()=>document.querySelectorAll('.c9-tgh').length")
    MEAS["R3g"] = [g1, g2]
    if not g1[0]: bad.append("고른 작전 잔상 없음")
    if g1[1]: bad.append("잔상이 눌린다")
    if g2: bad.append(f"0.5초 뒤 잔상 남음 {g2}")
    ck("R3g", f"작전 잔상 {g1} → {g2}", not bad, "; ".join(bad))

# ───────────────────────── 미리보기 ─────────────────────────
PV_ST = "()=>({ src: document.getElementById('game').getAttribute('src'), who: (()=>{ try{ return document.getElementById('game').contentWindow.__who || null; }catch(e){ return 'x'; } })(), mv: document.getElementById('mv').value, n: document.getElementById('mv').options.length, note: document.getElementById('vnote').textContent, warn: document.getElementById('vnote').classList.contains('warn'), h: document.getElementById('game').style.height, lc: document.querySelector('.left_cont').style.width, frames: document.querySelectorAll('iframe').length, hl: history.length, hash: location.hash, search: location.search, tag: document.getElementById('vtag').textContent, title: document.title })"
def flow_preview(br):
    print("\n[P] 미리보기 판 선택")
    tmp = Path(tempfile.mkdtemp(prefix="v246pv_")); errs = []
    def fake(d, n, title=None):
        (d / f"callup-nine-v{n}.html").write_text(f'<!doctype html><html><head><meta charset="utf-8"><title>{title or f"콜업나인 v{n}"}</title></head><body><script>window.__who="v{n}"</script></body></html>', encoding="utf-8")
    try:
        for n in (238, 244, 245, 246): fake(tmp, n)
        (tmp / "callup-nine-v245.html.zip").write_bytes(b"PK")
        shutil.copy(ROOT / "embed" / "mlbpark-preview.html", tmp / "mlbpark-preview.html")
        if NEG.on and NEG.m in REWRITE:   # 미리보기 대조는 복사본에 바로 넣는다(라우트 없이 서빙)
            pv = tmp / "mlbpark-preview.html"; body = pv.read_bytes().decode("utf-8")
            for f, a, b2 in REWRITE[NEG.m]:
                if f != "embed/mlbpark-preview.html": continue
                if body.count(a) == 1: body = body.replace(a, b2)
                else: NEG.stale.append(f"잘라낼 계약 문자열이 미리보기에 {body.count(a)}번: " + a[:70])
            pv.write_bytes(body.encode("utf-8"))
        tool = [sys.executable, "-I", str(ROOT / "tools" / "preview_versions.py")]
        run = lambda *a: subprocess.run(tool + list(a), capture_output=True, text=True, encoding="utf-8")
        b = run("bake", str(tmp / "mlbpark-preview.html"), str(tmp))
        if NEG.is_("pvdrop"): (tmp / "callup-nine-v244.html").unlink()
        if NEG.is_("pvsrc"):
            p = tmp / "mlbpark-preview.html"; p.write_bytes(p.read_bytes().replace(b'src="callup-nine-v246.html"', b'src="callup-nine-v245.html"'))
        c = run("check", str(tmp / "mlbpark-preview.html"), str(tmp))
        blk = re.search(r'id="c9-versions">(.*?)</script>', (tmp / "mlbpark-preview.html").read_text(encoding="utf-8"), re.S)
        listed = [e["v"] for e in json.loads(blk.group(1))["versions"]] if blk else None
        # 도구의 거부 경로: 제목 불일치 판 · 옛 판 기본(핀 없음)
        t2 = Path(tempfile.mkdtemp(prefix="v246pvb_"))
        try:
            fake(t2, 246); fake(t2, 247, "콜업나인 v246"); shutil.copy(tmp / "mlbpark-preview.html", t2 / "p.html")
            r_bad = run("bake", str(t2 / "p.html"), str(t2)); r_bchk = run("check", str(t2 / "p.html"), str(t2))
            (t2 / "callup-nine-v247.html").unlink(); fake(t2, 245)
            r_old = run("bake", str(t2 / "p.html"), str(t2), "--default", "245")
        finally:
            shutil.rmtree(t2, ignore_errors=True)
        MEAS["PV1"] = {"bake": [b.returncode, b.stdout[-300:], b.stderr[-300:]], "check": [c.returncode, c.stdout[-600:]], "listed": listed,
                       "bad": [r_bad.returncode, r_bad.stderr[-200:]], "badchk": [r_bchk.returncode, r_bchk.stdout[-200:]], "old": [r_old.returncode, r_old.stderr[-200:]]}
        bad1 = []
        if b.returncode != 0: bad1.append(f"굽기 실패 {b.stderr[-200:]}")
        if c.returncode != 0: bad1.append("점검 FAIL — " + " / ".join(l for l in c.stdout.splitlines() if l.startswith("FAIL"))[:300])
        if listed != ["v246", "v245", "v244"]: bad1.append(f"목록 {listed}(v238 은 저장 형식 하한으로 빠져야)")
        if r_bad.returncode == 0: bad1.append("제목 불일치 판이 있는데 구웠다")
        if r_bchk.returncode == 0: bad1.append("제목 불일치 판이 있는데 점검 PASS")
        if r_old.returncode == 0: bad1.append("옛 판을 --pin-old 없이 기본으로 구웠다")
        ck("PV1", f"판 목록 굽기 → 점검 (bake {b.returncode} · check {c.returncode} · 목록 {listed} · 거부 {r_bad.returncode}/{r_bchk.returncode}/{r_old.returncode})", not bad1, "; ".join(bad1))
        if NEG.on and not want("P2"): return errs
        src0 = (ROOT / "embed" / "mlbpark-preview.html").read_bytes().decode("utf-8"); src1 = (tmp / "mlbpark-preview.html").read_bytes().decode("utf-8")
        if NEG.on and NEG.m in REWRITE:   # 복사본에 넣은 대조 바꿔치기를 원본 쪽에도 — 안 넣으면 '굽기가 블록 밖을 바꿨다' 가 늘 울어 어느 대조든 발화한다(2차 검토 N2)
            for f_, a_, b_ in REWRITE[NEG.m]:
                if f_ == PVH and src0.count(a_) == 1: src0 = src0.replace(a_, b_)
        strip = lambda s: re.sub(r'src="callup-nine-v\d+\.html"', "SRC", re.sub(r'(<script type="application/json" id="c9-versions">).*?(</script>)', r"\1\2", s, flags=re.S))
        same = strip(src0) == strip(src1)
        fake(tmp, 243)   # 목록 밖 — '파일' 로 연다
        srv2 = serve(str(tmp), PORT + 1)
        ctx = br.new_context(viewport={"width": 1280, "height": 1000}); pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        base = f"http://127.0.0.1:{PORT + 1}/mlbpark-preview.html"; res = {}; bad = []
        def go(u): pg.goto(u); pg.wait_for_timeout(450); return pg.evaluate(PV_ST)
        # 같은 초 안에 다시 구우면 서버(If-Modified-Since · 초 단위)가 304 로 옛 문서를 준다(2차 실행) — 구울 때마다 수정 시각을 몇 초씩 올린다
        bumpn = [int(time.time()) + 10]
        def rebake(*a):
            run("bake", str(tmp / "mlbpark-preview.html"), str(tmp), *a); bumpn[0] += 5; os.utime(tmp / "mlbpark-preview.html", (bumpn[0], bumpn[0]))
        try:
            res["default"] = go(base); hl0 = res["default"]["hl"]
            pg.select_option("#mv", "v244"); pg.wait_for_timeout(450); res["pick"] = pg.evaluate(PV_ST)
            pg.select_option("#mh", "900"); pg.wait_for_timeout(200); res["mh"] = pg.evaluate(PV_ST)
            res["saved"] = go(base)
            rebake("--default", "v245", "--pin-old")
            res["newdef"] = go(base)
            rebake()
            res["rebake"] = go(base)   # 다시 구운 목록(기본 v246)을 읽은 쪽에서 고른다 — 옛 쪽에서 고르면 옛 기본 판(v245)과 함께 저장돼 버려진다(1차 실행)
            pg.select_option("#mv", "v244"); pg.wait_for_timeout(300)
            res["q"] = go(base + "?v=245")
            res["unk"] = go(base + "?v=111")
            res["form"] = go(base + "?v=abc")
            pg.evaluate("()=>{ location.hash = '#v=999'; }"); pg.wait_for_timeout(400); res["formh"] = pg.evaluate(PV_ST)
            res["pct"] = go(base + "#v=%")
            pg.select_option("#mv", "v245"); pg.wait_for_timeout(450); res["pct_pick"] = pg.evaluate(PV_ST)
            pg.set_input_files("#mf", str(tmp / "callup-nine-v243.html")); pg.wait_for_timeout(500); res["file"] = pg.evaluate(PV_ST)
            pg.select_option("#mv", "v245"); pg.wait_for_timeout(450); res["file_back"] = pg.evaluate(PV_ST)
            pg.set_input_files("#mf", str(tmp / "callup-nine-v238.html")); pg.wait_for_timeout(600); res["file238"] = pg.evaluate(PV_ST)   # 저장 형식 하한 아래 — 거부
            res["hash"] = go(base + "#v=246")
            res["title"] = pg.evaluate("()=>document.title")
            go(base + "?v=244"); pg.evaluate("()=>{ location.hash = '#v=245'; }"); pg.wait_for_timeout(400)
            res["hurl"] = pg.evaluate("()=>({ who: document.getElementById('mv').value, search: location.search, hash: location.hash })")
            # 해시 바뀜(같은 문서) 오류 — 옛 판(v244) 경고 앞에 붙고, 두 번 바꿔도 쌓이지 않는다(감사 docs F10)
            pg.select_option("#mv", "v244"); pg.wait_for_timeout(450)
            pg.evaluate("()=>{ location.hash = '#v=999'; }"); pg.wait_for_timeout(400); res["hchg"] = pg.evaluate(PV_ST)
            pg.evaluate("()=>{ location.hash = '#v=abc'; }"); pg.wait_for_timeout(400); res["hchg2"] = pg.evaluate(PV_ST)
            # file:// — 탐색기 · 파일 앱에서 바로 연 미리보기(같은 폴더 판을 상대 경로로 · 부모가 iframe 안을 못 읽는다 — src · 표지로 판정)
            pg.goto((tmp / "mlbpark-preview.html").as_uri()); pg.wait_for_timeout(500); res["fdef"] = pg.evaluate(PV_ST)
            pg.select_option("#mv", "v244"); pg.wait_for_timeout(500); res["fpick"] = pg.evaluate(PV_ST)
            pg.set_input_files("#mf", str(tmp / "callup-nine-v243.html")); pg.wait_for_timeout(700); res["ffile"] = pg.evaluate(PV_ST)
            res["ffile_frames"] = [f_.url[:5] for f_ in pg.frames]
        finally:
            ctx.close(); srv2.shutdown()
        MEAS["PV2"] = res
        d = res["default"]
        if not (d["src"] == "callup-nine-v246.html" and d["who"] == "v246" and d["n"] == 3 and d["h"] == "800px" and d["lc"] == "710px" and d["frames"] == 1 and not d["warn"]): bad.append(f"기본 {d}")
        p = res["pick"]
        if not (p["who"] == "v244" and p["frames"] == 1 and p["hl"] == hl0 and p["hash"] == "#v=v244" and p["warn"]): bad.append(f"고르기(판 · iframe 하나 · 주소 #v= · 옛 판 경고) {p}")
        if res["mh"]["h"] != "900px": bad.append(f"높이 선택 {res['mh']['h']}")
        if res["saved"]["who"] != "v244": bad.append(f"지난 선택 기억 {res['saved']['who']}")
        if res["newdef"]["who"] != "v245": bad.append(f"기본 판이 바뀌면 지난 선택을 버린다 {res['newdef']['who']}")
        if res["rebake"]["who"] != "v246": bad.append(f"다시 구운 기본 판 {res['rebake']['who']}")
        if res["q"]["who"] != "v245": bad.append(f"?v= {res['q']['who']}")
        if not (res["unk"]["warn"] and res["unk"]["who"] == "v244"): bad.append(f"목록 밖 경고 {res['unk']}")
        if not (res["form"]["warn"] and "꼴" in res["form"]["note"]): bad.append(f"꼴이 잘못된 ?v= 경고 {res['form']['note']!r}")
        if "옛 판도 같은 저장 공간을 쓴다" not in res["unk"]["note"]: bad.append(f"목록 밖 경고가 옛 판 안내(같은 저장 공간)를 지웠다 {res['unk']['note']!r}")
        if not (res["pct"]["warn"] and "꼴" in res["pct"]["note"] and "%" in res["pct"]["note"]): bad.append(f"해시 오류(#v=%) 경고 {res['pct']['note']!r}")
        if res["pct_pick"]["who"] != "v245": bad.append(f"해시 오류(#v=%) 뒤 판 선택이 죽음 {res['pct_pick']}")
        f = res["file"]
        if not (f["who"] == "v243" and f["mv"] == "" and f["tag"].startswith("파일")): bad.append(f"파일 열기(드롭다운 비움) {f}")
        if not (f["warn"] and "v243" in f["note"] and "저장 공간" in f["note"]): bad.append(f"파일 판 안내(판 · 옛 판 경고) {f['note']!r}")
        f8 = res["file238"]
        if not (f8["who"] == "v245" and f8["warn"] and "하한" in f8["note"]): bad.append(f"파일 v238(저장 형식 하한 아래)을 열었다 · 거부 안내 없음 {f8}")
        if "옛 판도 같은 저장 공간을 쓴다" not in f8["note"]: bad.append(f"파일 거부 안내가 옛 판(v245) 경고를 지웠다 {f8['note'][:160]!r}")
        fh = res["formh"]
        if not (fh["warn"] and fh["note"].count("주소의 판") == 1 and "띄웠다" not in fh["note"] and '"999"' in fh["note"]): bad.append(f"첫 로드 오류 머리 뒤 해시 오류가 쌓이거나 안 떼짐 {fh['note'][:200]!r}")
        TB = "콜업나인 · 엠팍 임베드 미리보기 (개발용 목업)"   # 반복 변수 이름은 wt(want 는 구간 선택 함수 — 가리면 음성 대조 모드에서 UnboundLocalError) · 최종 확인 검토: 첫 판 경로(같은 src → 일찍 돌아감)를 새로 연 문서에서 잰다 · 정확히 같은 글자(쌓임까지)
        for (k, wt) in (("default", "v246"), ("fdef", "v246")):
            if res[k].get("title") != f"{TB} — {wt}": bad.append(f"첫 판 탭 제목({k}) {res[k].get('title')!r}")
        for (k, wt) in (("pick", "v244"), ("file", "파일: callup-nine-v243.html"), ("file_back", "v245")):
            if res[k].get("title") != f"{TB} — {wt}": bad.append(f"탭 제목({k}) 틀림 · 쌓임 {res[k].get('title')!r}")
        if res["title"] != f"{TB} — v246": bad.append(f"탭 제목(해시) 틀림 · 쌓임 {res['title']!r}")
        hu = res["hurl"]
        if not (hu["who"] == "v245" and hu["search"] == "" and hu["hash"] == "#v=v245"): bad.append(f"해시로 고른 판의 주소가 보이는 판과 다르다 {hu}")
        fd, fp, ff = res["fdef"], res["fpick"], res["ffile"]
        if not (fd["src"] == "callup-nine-v246.html" and fd["tag"] == "v246" and fd["mv"] == "v246" and fd["frames"] == 1): bad.append(f"file:// 기본 판 {fd}")
        if not (fp["src"] == "callup-nine-v244.html" and fp["tag"] == "v244" and fp["warn"] and fp["frames"] == 1): bad.append(f"file:// 고르기 {fp}")
        if not (ff["src"].startswith("blob:") and ff["tag"].startswith("파일") and "blob:" in res["ffile_frames"]): bad.append(f"file:// 파일 열기(blob: 틀 로드) {ff} · 틀 {res['ffile_frames']}")
        if res["file_back"]["who"] != "v245": bad.append(f"파일 뒤 목록 판 복귀 {res['file_back']['who']}")
        if res["hash"]["who"] != "v246": bad.append(f"#v= {res['hash']['who']}")
        hc, hc2 = res["hchg"], res["hchg2"]
        if not (hc["who"] == "v244" and hc["warn"] and "그대로 둔다" in hc["note"] and "같은 저장 공간" in hc["note"]): bad.append(f"해시 바뀜 오류가 옛 판 경고를 지웠다 {hc}")
        if not (hc2["who"] == "v244" and hc2["note"].count("주소의 판") == 1 and '"abc"' in hc2["note"] and "같은 저장 공간" in hc2["note"]): bad.append(f"해시 바뀜 오류가 쌓이거나 지웠다 {hc2['note']!r}")
        if not same: bad.append("굽기가 블록 · 기본 src 밖 바이트를 바꿨다")
        if errs: bad.append(f"오류 {errs[:2]}")
        ck("PV2", "미리보기 — 기본 판 · 고르기(주소 · 옛 판 경고) · 기억(기본 판 바뀌면 버림) · ?v= · #v= · 목록 밖 · 꼴 오류 · 해시 오류 · 파일 · iframe 하나 · 710×800", not bad, "; ".join(bad))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return []

# ───────────────────────── 실행 ─────────────────────────
def flow_game(br):
    ctx, pg, errs = open_page(br, 390, 844, 3)
    try:
        if not V.into_game(pg): ck("Gx", "경기 진입", False, "into_game 실패"); return errs
        pg.wait_for_timeout(1500)
        fan_info = None
        if want("face"): sec_face(pg)
        if want("fan"): fan_info = sec_fan(pg)
        if want("hist"): sec_hist(pg)
        if want("comm"): sec_comm(pg)
        if want("menu"): sec_menu(pg)
        if want("hud"): sec_hud(pg)
        if want("mor"): sec_mor(pg)
        if want("views"): sec_views(pg)
        if want("pitch"): sec_pitch(pg, fan_info)
        if want("tactic"): sec_tactic(pg)   # 강제로 띄운 선택창은 엔진 흐름을 끊는다 — 늘 마지막
    finally:
        ctx.close()
    return errs

def main():
    t_all = time.time()
    if not NEG.on or NEG.m not in EXPECT:
        flow_static()
    allerrs = []
    need_game = any(want(s) for s in SECTIONS)
    need_p = (want("P") or want("P2")) if NEG.on else (not os.environ.get("V246_ONLY") or "P" in os.environ.get("V246_ONLY", ""))
    if need_game or need_p:
        import socketserver
        socketserver.TCPServer.request_queue_size = 128
        srv = serve(str(ROOT), PORT)
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=find_chrome(), args=LAUNCH)
            for f, fn, on in (("G", flow_game, need_game), ("P", flow_preview, need_p)):
                if not on: continue
                t0 = time.time()
                try: allerrs += fn(br)
                except Exception as e: ck(f + "x", f"{f} 흐름이 끝까지 돌았다", False, repr(e)[:300])
                print(f"    [{f}] {time.time() - t0:.0f}s", flush=True)
            br.close()
        srv.shutdown()
        if not NEG.on: ck("E1", "자바스크립트 오류 0", not allerrs, str(allerrs[:3]))
    if OUT:
        try: Path(OUT).write_text(json.dumps(MEAS, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        except Exception as e: print("측정 저장 실패:", e)
    failed = [f"{k} {n} — {d}" for k, n, ok, d in results if not ok]
    if NEG.on: raise SystemExit(NEG.verdict([f"{k} — {d}" for k, n, ok, d in results if not ok]))   # 대조는 사유만 본다 — 기대 낱말이 검사 이름에 있으면 늘 발화(2차 검토 N3)
    n_ok = sum(1 for r in results if r[2])
    print(f"\n{'═══ 전부 통과' if not failed else '═══ 실패 있음'} ({n_ok}/{len(results)}) ═══  {time.time() - t_all:.0f}s")
    if not results: print("표본 0 — FAIL"); raise SystemExit(1)
    raise SystemExit(0 if not failed else 1)

if __name__ == "__main__": main()
