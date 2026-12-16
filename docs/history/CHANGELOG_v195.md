# CHANGELOG v195 — 첫 녹색 노출 제거 · 최대 무공백 축소 확대 · fold→이닝 스킵 3줄 보존

## 요약

실기기 캡처/재현으로 확인된 3건을 수정했다.

1. 경기 시작 전·첫 프레임 및 큰 field 상태에서 보이던 **녹색 영역 제거**
2. 최대 축소가 아직 맵 여유가 있는데 조기에 멈추던 문제를 고쳐, **실제 공백이 생기기 직전까지 축소**
3. **투수 전술창 fold → 이닝 스킵 → 타자 전술창**에서 문자중계 3줄 규칙이 깨지던 문제 수정

v194의 실제 220% 기본 카메라, 외야 자동 줌/복귀, 0.30초대 전술창 전이와 v192의 삼진/수동입력 수정은 유지한다.

---

## 1. 경기 시작 전 녹색 영역

### 재현/원인

두 경로가 겹쳤다.

- `.field-w`의 과거 fallback이 `#2b481d` 녹색이었다.
- `field-canvas` CSS 높이는 game height×72%로 고정되어 있었는데, fold처럼 `field-w`가 72%보다 커지는 상태에서는 캔버스 아래에 fallback이 물리적으로 존재했다.
- 경기 진입은 `goScreen('game')` 뒤 실제 canvas draw가 다음 rAF에 걸릴 수 있어 첫 compositor frame에서 fallback만 먼저 보일 수 있었다.

### 수정

- `.field-w` fallback → `#08101c` 중립색.
- `field-canvas` CSS 높이를 카메라 reference 72%와 분리했다.
  - 실제 canvas는 **접힌 전술 헤더 44px + 문자중계 정확히 3줄**일 때 가능한 viewport 최대 field 높이까지 한 번에 선확보한다.
  - 카메라 `bgScale` 계산은 계속 72% 가상 reference를 사용하므로 전술창 때문에 카메라 프레이밍은 바뀌지 않는다.
- `goScreen('game')` 직후 같은 JS task에서 `layoutGameColumn() → syncSize() → drawScene(false)`를 실행해 다음 rAF 전에 첫 장면을 확정한다.

430×932에서 mini field 667px / 최대 field 775px일 때 canvas CSS 높이 775px을 유지해 어떤 전술 상태에서도 canvas 아래 녹색 영역이 드러나지 않는다.

---

## 2. 최대 축소 — 맵 여유분 끝까지 사용

### v194가 왜 124%에서 잘렸는가

v194의 cover 공식 자체는 맞았지만 **cover 높이의 정의가 과도했다.**

`.gctrl`(배속·수동·이닝/경기 버튼)은 `.field-w` 하단을 가로 전체로 덮는 UI인데, v194는 그 뒤의 보이지 않는 약 40px까지 원본 맵이 덮도록 요구했다. 따라서 화면에는 공백이 전혀 보이지 않는데도 430×932 dome 기준 약124%에서 더 이상 축소하지 못했다.

### 수정

- `.gctrl`을 완전 불투명 배경으로 고정해 뒤쪽 맵 픽셀이 실제로 보이지 않음을 계약화.
- `syncSize()`에서
  - `_visibleFieldH` = field 전체 높이
  - `_coverFieldH` = **사용자에게 실제 보이는 맵 하단(gctrl.top)까지의 높이**
  를 별도로 실측한다.
- 줌 하한, autoPanY, 렌더 경계 clamp 모두 `_coverFieldH`를 사용한다.
- 검증기는 제품이 기록한 실제 `mapL/R/T/B`를 읽고, 한 축의 여유가 사실상 0인지까지 검사한다.

### 430×932 / dome / mini 실측

- v194 최대 축소: 약 **124%**
- v195 최대 축소: 약 **117%**
- device px:
  - visible field = 1334
  - 실제 노출 cover = 1254
  - 최대 축소 `mapT=0`, `mapB=1254`
- 한 축이 노출 경계에 정확히 닿으므로 여기서 더 줄이면 실제 빈 영역이 보인다.

즉 “맵 원본 전체를 보여준다”가 아니라 **공백이 보이지 않는 범위에서 가능한 끝까지 줄인다**가 현재 계약이다.

---

## 3. 투수 fold → 이닝 스킵 → 타자창 3줄 붕괴

### 재현

430×932에서:

1. 1회말 유저 수비의 `투구 선택` 전술창 도달
2. 전술창 fold
3. 이닝 스킵
4. 2회초 타자 전술창으로 전환

v194에서는 fold 상태의 남는 공간을 문자중계가 흡수하도록 되어 있어:

- 실제 `.cw` = **199px**
- 정확한 3줄 높이 `cwMin` = **91px**

으로 R1을 위반했다. fold 상태가 다음 공격 전술창에 유지되면서 그대로 재현됐다.

### 수정

- fold 여부와 관계없이 `cwH = cwMin`.
- fold로 확보되는 여유 공간은 commentary가 아니라 `field-w`가 가져간다.
- 최대 field 상태도 미리 확보한 canvas가 전부 덮도록 했다.

같은 재현의 v195 결과:

- 투수 fold: `cw=91 / cwMin=91`
- 이닝 스킵 후 타자 fold: `cw=91 / cwMin=91`
- `field + cw-wrap = #s-game height` 유지
- canvas ≥ field 유지
- 기본 cam/UI 220% 유지

---

## 4. 검증기 이관

- `verify/verify_v194.py`
  - 삭제하지 않음.
  - v194의 “field 전체를 map이 cover” 계약에서, v195의 **실제 노출영역을 cover**하는 계약으로 이관.
  - `.gctrl` 뒤 비가시 영역을 빈 공간으로 오판하지 않는다.
- `verify/verify_v195.py` 신규
  - 첫 fallback 색/캔버스 범위
  - 220% 기본
  - natural mini + 정확히 3줄
  - 동적 최저 배율 도달
  - map 실제 네 방향 공백 0
  - 더 줄일 수 없는 실제 경계 도달
  - 430×932에서 v194 124%보다 추가 축소
  - 투수 fold 3줄
  - fold 상태 이닝 스킵 후 타자창 3줄
  - 컬럼 합/canvas 범위/220% 유지
  - JS 오류

### v195 신규 검증 결과

- m360: **22/22 통과**
- 430×932, dsr=2: **23/23 통과**
- PC 1920×1080: **22/22 통과**

세 뷰를 한 프로세스로 연속 실행하면 이 샌드박스의 실행 제한시간에 걸려, 각 뷰를 독립 실행해 판정했다.

---

## 5. 변경 파일

- `src/04-engine.js`
  - canvas viewport 최대 field 선확보
  - fold 포함 commentary 정확히 3줄
  - fold 잔여 공간을 field로 이관
- `src/05-playback.js`
  - 경기 진입 same-task layout/sync/draw
- `src/06-render.js`
  - `_coverFieldH`
  - 실제 노출영역 기반 줌 하한/autoPan/경계 clamp
- `styles/20-v183.css`
  - field fallback 중립화
  - `.gctrl` 완전 불투명화
- `verify/verify_v194.py` — 현행 노출영역 cover 계약으로 이관
- `verify/verify_v195.py` — 신규
- `docs/GAME_SCREEN_RULES.md`
- `TECH_DEBT.md`
- `PACKAGE_CONTENTS.txt`
- `game.html`
- `package.json`, `package-lock.json`

## 6. 빌드/정합 검증

- `python3 merge.py` — 성공, merged 38,140,814 bytes, leftover asset refs 0
- `node tools/check_js.mjs` — JavaScript syntax OK: 13 files
- `python3 verify/verify_wiring.py` — 참조 스크립트 42 / 게이트 35 / 릴리스 43, 죽은 참조·체인 누락 0
- `verify_v194.py` 현행 계약 이관 후 m360 21/21, 430×932 21/21, PC 최종 재실행 21/21 확인

`rules_oracle.py`, `verify_layout.py`, 구버전 localhost 기반 검증기는 현재 샌드박스 Chromium 정책에서
`http://127.0.0.1:*` 접근이 `ERR_BLOCKED_BY_ADMINISTRATOR`로 차단돼 v195 변경 후 완주 판정하지 않았다.
`verify_v195.py`는 같은 제품 파일을 route/set_content 방식으로 직접 로드해 위 핵심 계약을 검증한다.
장시간 VQA/soak/matrix/CSS snapshot은 이번 변경 후 새로 완주했다고 표기하지 않는다.
