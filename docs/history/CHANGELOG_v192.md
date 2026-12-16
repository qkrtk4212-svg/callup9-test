# CHANGELOG v192 — 경기 화면 프레이밍 안정화 · 주변 풍경 줌아웃 · 수동 투구/타격 회귀

## 요약

실제 플레이 영상에서 확인된 경기 화면 회귀를 원인 단위로 수정했다.
핵심은 **이닝 전환과 전술 내용 교체가 필드/카메라 기하를 다시 결정하지 않도록 분리**하고,
캔버스 backing store 선할당의 성능 최적화는 유지하되 빈 프레임과 선행 줌을 보정하는 것이다.

- 같은 mini 단계의 공격↔수비 전환: 필드/카메라 고정
- 기본 자동 카메라: 기존 중심 유지 + `CAM_IDLE_ZOOM=1.25`
- 사용자 수동 줌: 0.6까지 허용, 구장 바깥 주변 풍경 표시
- 외야 타구/플라이아웃: 카메라 축소·추적 후 1.25 복귀
- 라이브 삼진: 결정구 뒤 추가 공 투척 제거
- 히트앤런: 수동 공격에서도 매 구 노림 선택 유지
- 중계: 정확히 3줄을 우선 예약, 전술 패널과 함께 세로 기하 유지

---

## 1. 이닝 전환 녹색 플래시와 카메라 시점 변동

### 원인

`layoutGameColumn()`이 같은 `mini` 단계에서도 공격/수비 전술 내용의 현재 natural 높이를 따라
필드 높이를 다시 계산했다. 430×932에서 공격 mini와 수비 mini 사이 패널 필요 높이 차이 때문에
이닝 경계에서 필드가 약 128px 변할 수 있었다.

필드 보간 시작 시 `fieldBufPrealloc()`이 `cv.width/cv.height`를 목표 크기로 먼저 바꾸는데,
canvas backing store는 이 대입 순간 지워진다. 다음 rAF까지 기다리면 `.field-w`의 녹색 배경이
한 프레임 노출될 수 있었다.

### 수정

- `TACTIC_VIEW_PANEL_FLOOR = { fold:44, mini:280, full:400 }` 도입.
- 같은 전술 단계에서 내용만 공격↔수비로 교체될 때는 필드가 자동 확대되지 않는다.
- 현재 natural이 예약값보다 큰 경우에만 필요한 만큼 필드가 양보한다.
- 중계 3줄을 먼저 확정하고 남는 높이는 `.tactic-body`가 흡수한다.
- backing store 재할당 직후 `drawScene(false)`를 같은 JS 작업 안에서 호출해 빈 캔버스를 즉시 다시 그린다.

### 실측

430×932 mini 이닝 전환에서 `field 536 → 536`, `camZoom 1.25 → 1.25`.

---

## 2. 선할당 순간의 '한 프레임 선행 줌' 제거

### 원인

v191의 `fieldBufPrealloc()`은 프레임 스파이크를 줄이기 위해 최종 버퍼 크기를 먼저 잡는다.
그 직후 `syncSize()`가 **최종 `bgScale`**을 계산하지만 CSS 필드 높이는 아직 이전 값이므로,
빈 화면을 다시 그리더라도 구장 배율만 한 프레임 먼저 바뀔 수 있었다.

### 수정

- `layoutScaleCompNow()` / `armLayoutScaleComp()` 추가.
- 선할당 직전의 실제 보이는 배율 `bgScale × layoutScaleComp`를 보존한다.
- 재할당 직후 `oldVisibleScale / newBgScale`로 정확히 상쇄하고, 필드 높이 보간 시간에 맞춰 1.0으로 수렴한다.
- `camZoom` 자체는 건드리지 않아 기본 1.25/타구 추적 카메라 계약과 분리한다.
- `verify_v191.py`의 배경 스케일 판정도 backing-store 내부값이 아니라 **실제로 그려지는 유효 배율**을 기록하도록 이관했다.

전술창 높이 전이는 저프레임 환경에서 변화량이 특정 rAF에 몰리지 않도록 `height .78s linear`,
`padding .48s linear`로 완화하고 컬럼 보간 상한을 320px/s로 낮췄다.

---

## 3. 중계창 최대 높이와 주변 풍경 줌아웃 제한 해제

### 원인

v190의 `fenceMinFieldH()/fenceFitFieldH()`가 필드 크기 상·하한을 결정해 맵 여유가 있어도
중계창을 더 올리지 못했다. `_zoomMinDyn = coverScale/baseScale`도 사용자 줌아웃을
배경 이미지가 화면을 덮는 범위로 다시 끌어올렸다.

### 수정

- 제품 레이아웃 클램프에서 펜스 가시 범위 제한 제거.
- `fieldMinPx()`를 22% + HUD×1.35의 시각/조작성 안전선으로 변경.
- 사용자 줌 하한은 고정 `0.6`.
- `sceneryBuf`로 구장 이미지 바깥을 주변 지형으로 채운다. 크기 변화 때만 재생성한다.
- ± 버튼 연속 입력은 현재값이 아니라 `_uzTarget`에 누적한다.

`fenceMinFieldH()/fenceFitFieldH()` 자체는 진단/구계약 비교를 위해 삭제하지 않았다.

---

## 4. 기본 카메라 125% + 외야 타구 추적 복구

- `CAM_IDLE_ZOOM 1.45 → 1.25`.
- 기존 `camIdlePoint()` 중심점은 그대로 유지한다.
- 첫 페인트에서 1.0→1.25 트윈하지 않고 1.25로 즉시 확정한다.
- 외야 플라이아웃에도 `camFollowBall()` 적용.
- 타구별 자동 카메라 목표: 1루타 1.10 / 2루타 1.00 / 3루타 0.92 / 플라이아웃 1.02.
- 연출 종료 후 1.25로 복귀한다.

좌상단 줌 UI의 100%는 자동 카메라 1.25와 별개의 **사용자 수동 줌 상대값**이다.

---

## 5. 삼진 시 공이 여러 번 던져지는 오류

### 원인

`playAtBatLive()`가 3스트라이크 결정구를 `animatePitchLight()`로 이미 재생한 뒤,
`playEvent()`의 `animateStrikeout()`이 다시 `ballArc()`를 실행했다.

### 수정

- `animateStrikeout(finalPitchAlreadyShown)` 도입.
- `_liveBuildup` 삼진은 추가 `ballArc=0`; 포구/스트라이크/삼진 FX만 실행한다.
- 타석을 끝내는 결정구는 `animatePitchLight(..., holdAtPlate=true)`로 홈 근처에 유지한다.
- 비라이브/레거시 직접 삼진 연출은 기존 1회 투구를 유지한다.

---

## 6. 특정 상황의 자동 투구/타격 진행

### 확인된 원인

- 히트앤런에서 `userBatting()`이 `!hitAndRun`을 요구해 수동 모드에서도 매 구 노림 선택을 건너뛰었다.
- `live`가 타석 시작 시 한 번 계산된 상수라 타석 도중 스킵 상태 변경과 불일치할 수 있었다.

### 수정

- 히트앤런 예외 제거: 수동 공격이면 히트앤런에서도 매 구 `choosePitchGuess()` 경로 유지.
- `liveNow()`로 매 구 `gameSkipped/inningSkip`를 재평가.
- 수동 수비는 매 구 `choosePitch()` 경로를 유지.
- 번트/고의사구처럼 애초에 타석 단위로 확정되는 전술은 기존 설계대로 일괄 처리한다.

---

## 7. 검증기 계약 이관

요구가 바뀐 구검증을 삭제하지 않고 새 제품 계약으로 이관했다.

- `verify_v188.py`: 펜스 전체 노출 강제 대신 시각 안전 하한/전술창 보존 기준.
- `verify_v189.py`: 공격↔수비 **같은 mini 단계**의 필드/카메라 안정성 기준.
- `verify_v190.py`: 펜스 범위 계약을 시각 안전 하한 + 전술창/중계 3줄 상한으로 이관.
- `verify_v191.py`: 배경 스케일을 `bgScale × layoutScaleCompNow()`의 실제 표시 배율로 기록.
- 신규 `verify_v192.py`: 카메라 1.25, 이닝 안정성, 중계 확장, 줌 0.6/scenery,
  외야 추적, 삼진 중복 투구, 히트앤런/수비 수동 입력, canvas 즉시 repaint를 직접 검사.
- `package.json` / `verify_wiring.py`에 `test:v192`를 정식 게이트로 편입.

---

## 8. v192 변경 후 실행한 검증

### 통과

- `merge.py` — leftover asset refs 0
- `node tools/check_js.mjs` — JS syntax OK (13 files)
- `verify_wiring.py` — 참조 39개 / 게이트 32단계 / 릴리스 40단계, 정합
- `rules_oracle.py` — 72/72, 룰 위반 0
- `verify_layout.py` — m360/m390/m412/m540/t768/pc1280 결함 0
- `verify_v167.py` — 110/110
- `verify_v168.py` — 33/33
- `verify_v188.py` mobile — 91/91
- `verify_v189.py` mobile — 49/49
- `verify_v190.py` mobile — 126/126
- `verify_v191.py` — m360/mobile/PC 각 45/45
- `verify_v192.py` — m360/mobile/PC 각 21/21
- 430×932 수동 캡처: 기본 프레이밍과 0.6 주변 풍경 노출 시각 확인

### 이 런타임에서 재실행 완료하지 못한 장시간 묶음

`scenario_matrix`, `sim_soak 5000×20`, CSS snapshot 및 구세대 `v169~v187` 연속 실행은
현재 샌드박스의 Chromium 장시간 프로세스가 도구 세션 한계를 넘어 강제 분리되는 현상 때문에
**v192 변경 후의 완주 판정을 남기지 못했다.** 따라서 통과로 표기하지 않는다.
원본 v191의 `CHANGELOG_v191.md`에는 해당 릴리스 묶음의 통과 기록이 있으나,
v192 패키지에서는 위의 재실행 완료 목록만 새 판정으로 간주한다.

VQA와 soak는 CPU 경합 방지를 위해 동시에 실행하지 않았다.

---

## 9. 수정/추가 파일

### 제품
- `game.html` — 빌드 표기 v192
- `src/04-engine.js`
- `src/05-playback.js`
- `src/06-render.js`
- `styles/20-v183.css`
- `callup-nine-merged.html`
- `package.json`
- `PACKAGE_CONTENTS.txt` — v192 계약 우선순위 추가

### 검증
- `verify/verify_v188.py`
- `verify/verify_v189.py`
- `verify/verify_v190.py`
- `verify/verify_v191.py`
- `verify/verify_v192.py` (신규)
- `verify/verify_wiring.py`

### 문서
- `docs/GAME_SCREEN_RULES.md`
- `TECH_DEBT.md`
- `CHANGELOG_v192.md` (신규)
