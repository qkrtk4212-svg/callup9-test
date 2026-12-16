# CHANGELOG v193 — 전술창 자연 크기 · 원본 맵 전체 줌 · 실제 125% 카메라

## 요약

v192 플레이 화면에서 확인된 세 가지 실결함을 렌더/레이아웃 구조 수준에서 수정했다.

1. 공격 전술창이 콘텐츠보다 과도하게 커져 빈 영역을 차지하던 문제
2. 60% 축소 시 원본 맵 전체가 아니라 합성 녹색/수목 배경이 노출되던 문제
3. 내부 카메라가 1.25여도 UI가 100%로 보여 기본 125% 및 타구 줌 연출을 확인할 수 없던 문제

삼진 중복 투구·히트앤런 수동 입력 등 v192의 별도 수정은 유지했다.

---

## 1. 전술창 — 고정 280/400 예약 폐기, natural 높이 복귀

### 원인

v192는 이닝 전환 때 field/canvas가 흔들리는 것을 막으려고 mini 280px / full 400px을
단계별로 선예약하고, tactic-body를 `allow-headH`까지 강제로 늘렸다. 카메라는 안정됐지만
공격 전술처럼 실제 내용이 짧은 경우 큰 빈 패널이 화면을 차지했다.

### 수정

- `TACTIC_VIEW_PANEL_FLOOR`: mini/full 고정 예약 제거(헤더 안전 하한만 유지).
- `tacBodyNat()`을 다시 제품 높이의 기준으로 사용. 충분한 공간에서는 body=natural.
- mini/full 중계창은 정확히 3줄을 유지.
- 카메라 안정화 책임을 전술 패널 크기에서 렌더 캔버스로 이동.

### 430×932 실측(pro)

- 공격 mini: panel 149px / body 109px / natural 109px / commentary 91px(3줄)
- 수비 mini: panel 278px / body 238px / natural 238px / commentary 91px(3줄)

전술창은 내용에 필요한 만큼만 차지한다.

---

## 2. 이닝 전환 — field clip과 실제 렌더 캔버스 분리

전술창을 natural로 되돌리면 공격/수비에 따라 `field-w` 높이는 달라질 수 있다.
이를 다시 canvas resize로 연결하면 v191 계열의 카메라 재프레이밍/플래시가 재발한다.

### 수정

- `field-canvas`의 렌더 기준 높이를 `#s-game × 72%`로 안정 유지.
- `field-w`는 화면에 보이는 clip 경계만 담당.
- 같은 viewport에서 전술 내용 교체가 backing store, `bgScale/bgX/bgY`, `camFX/camFY`를
  재산출하지 않도록 분리.
- `fieldBufPrealloc()`도 변하는 field 목표가 아니라 안정된 canvas 기준으로 동작.

### 430×932 실측(pro)

- 공격 field 667px → 수비 field 539px(자연 전술창 때문에 clip은 변화)
- canvas CSS 671px → 671px
- backing 860×1342 → 860×1342
- camZoom 1.25 → 1.25
- bgScale/bgX/bgY 및 camFX/camFY 동일

즉, UI가 필요한 만큼 공간을 쓰더라도 경기장 자체의 시점은 바뀌지 않는다.

---

## 3. 최대 축소 — 합성 풍경 제거, 원본 맵 전체 경계

### 원인

v192의 `_zoomMinDyn=0.6` 고정 + `sceneryBuf`는 실제 구장 원본이 부족한 영역을
임의의 녹색/수목 배경으로 채웠다. 사용자가 요구한 '맵 전체 확인'과 다른 결과였다.

### 수정

- `sceneryBuf`, `sceneTree`, `drawScenery` 제거.
- `STADIUM` 원본을 `drawScene()`에서 직접 그린다.
- viewport/현재 visible field/original map 크기로 contain scale을 계산하여
  **원본 맵 전체가 처음 들어오는 지점**을 실제 줌아웃 하한으로 사용.
- PC의 극단적 종횡비도 full-map 경계에 도달하도록 전역 안전 하한을 0.32로 완화.
- 원본 종횡비와 화면이 달라 남는 영역은 임의 그림을 만들지 않고 중립 `#08101c` 레터박스만 사용.

430×932 pro 구장은 약 80%에서 원본 정사각 맵 전체가 정확히 들어온다. 따라서 v193에서는
'60%까지 무조건 축소'가 계약이 아니다. 구장/화면별 원본 전체 경계에서 멈춘다.

---

## 4. 카메라 — 125%를 실제 렌더/UI 공통값으로

### 수정

- 기본 `camZoom=CAM_IDLE_ZOOM=1.25`. 첫 페인트부터 125%.
- 좌상단 배율 UI도 `userZoom`이 아니라 `effectiveViewZoom = camZoom × userZoom` 표시.
- 외야 타구 추적 목표:
  - 1루타 1.12
  - 2루타 1.06
  - 3루타 1.00
  - 플라이아웃 1.04
- 플레이 종료 후 1.25로 복귀.
- 자동 타구 줌 중 원본이 viewport를 덮을 수 있는 축에는 최소 autoPan 보정을 적용해
  수동 full-map 모드가 아닌데 레터박스가 순간 노출되는 것을 방지.

검증에서 2루타 카메라는 125% → 약 106% → 125%로 실제 렌더와 UI가 함께 변했다.

---

## 5. v192 기능 회귀 유지

- live 삼진 결과에서 추가 `ballArc()` 0회.
- 히트앤런에서도 수동 공격이면 `choosePitchGuess()` 호출.
- 수동 수비에서 매 구 `choosePitch()` 호출.
- `liveNow()`를 매 구 재평가하여 자동진행/스킵 상태 스냅샷 고착 방지.

---

## 6. 검증기 이관

구 계약을 삭제하지 않고 새 제품 계약으로 이관했다.

- v187: fold는 확장 중계를 허용, mini/full은 정확히 3줄.
- v189: 공격/수비 field 높이 동일 대신 **render canvas/map/camera 기하 동일**을 검사.
- v190: 고정 0.6 대신 동적 full-map 하한 검사.
- v192: fixed panel/scenery 계약을 natural panel/original full-map 계약으로 이관.
- 신규 `verify_v193.py`: 자연 전술창, 3줄, 72% 렌더 기준, 실제 125%, 원본 full-map,
  이닝 카메라 불변, 외야 줌/복귀, 삼진/수동입력 회귀를 직접 검사.

---

## 7. 확인 결과

`verify_v193.py` (최종 제품 코드 기준):

- m360: 23/23 통과
- 430×932: 23/23 통과
- PC: 23/23 통과

최종 패키징 직전 정적/룰 게이트:

- `merge.py`: leftover asset refs 0
- `node tools/check_js.mjs`: 13개 JS 문법 OK
- `rules_oracle.py`: 72/72, 룰 위반 0
- `verify_wiring.py`: 죽은 참조·체인 누락 0
- 변경된 v187/v189/v190/v192/v193/rules oracle 검증기 `py_compile` 통과

`verify_v191.py`의 장시간 브라우저 프레임 회귀는 이 샌드박스에서 재실행을 시도했으나 제한시간 내
완주하지 못해 v193 통과로 재표기하지 않는다. matrix/soak/full VQA/CSS snapshot 및 모든 구버전
연속 회귀 역시 이번 변경 후 실제 완주한 항목만 통과로 표기하며, 이전 버전 결과를 v193 결과로 재사용하지 않는다.
