# CHANGELOG v194 — 220% 기본 카메라 · 축소 여백 0 · 전술창 전환 단축

## 요약

사용자 실기기 캡처에서 확인된 3건을 수정했다.

1. 사용자가 수동으로 맞춘 **220% 실제 프레이밍을 기본 카메라**로 승격
2. 축소 시 원본 전체를 contain하며 남기던 **상·하/좌·우 빈 여백 제거**
3. 전술창 접힘·펼침의 체감 지연을 **약 0.30초대**로 단축

v193의 자연 전술창, 중계 정확히 3줄, 렌더 캔버스/맵/카메라 기하 분리,
삼진 중복 투구 수정과 수동 입력 수정은 유지한다.

---

## 1. 기본 카메라: 실제 220%

### 원인

v193은 `camZoom=1.25`가 기본이고 사용자가 `userZoom≈1.76`까지 올렸을 때만 실제 220% 화면이 됐다.
`CAM_IDLE_ZOOM`만 2.20으로 바꾸면서 `baseScale`도 2.20으로 나누면 UI 숫자만 220%가 되고
화면 자체는 옛 125% 프레이밍에 머문다.

### 수정

- `CAM_IDLE_ZOOM = 2.20`
- `CAMERA_BASE_REF_ZOOM = 1.25`는 유지
- `baseScale = defaultCoverScale / CAMERA_BASE_REF_ZOOM`
- 첫 페인트에서 곧바로 2.20으로 초기화
- 기본에서 `+` 버튼도 죽지 않도록 사용자 확대 상한은 한 단계 더 허용(실효 약 275%)

결과적으로 **v193에서 사용자가 실제 220%로 보던 화면과 동일한 프레이밍**이 진입 기본값이다.

---

## 2. 축소 시 여백 0

### 원인

v193의 동적 하한은 `contain=min(viewW/mapW, visibleH/mapH)`였다.
원본 맵 전체를 보는 데는 맞지만 화면과 맵의 종횡비가 다르면 한 축에 레터박스/빈 영역이 남는다.

### 수정

축소 하한을 `cover`로 변경했다.

```text
coverScale = max(viewW / mapW, visibleH / mapH)
_viewZoomMin = coverScale / bgScale
_zoomMinDyn = _viewZoomMin / CAM_IDLE_ZOOM
```

`drawScene()`에서도 `layoutScaleComp`가 적용되는 순간 실제 draw zoom이 cover 하한 아래로 내려가지 않도록
최종 렌더 배율을 다시 클램프한다. `sceneryBuf` 등 합성 풍경은 계속 사용하지 않는다.

진단 훅 `window.__viewDiag=true`를 켜면 `window.__viewState`에 실제 렌더된 맵의
`mapL/mapR/mapT/mapB`가 기록된다. 검증기는 자체 기하 어림값 대신 이 값을 사용한다.

### 430×932 / pro 구장 실측

- 기본: 220%
- 최대 축소: 약 124%
- `mapT = 0`, `mapB = visibleFieldH`
- 좌우는 viewport 바깥까지 원본 맵이 덮음
- 결과: **상·하·좌·우 빈 여백 0**

---

## 3. 전술창 접힘·펼침 속도

### 이전

- `height .78s linear`
- `padding .48s linear`
- 컬럼 보간 320px/s, 약 0.45초 계수

### 변경

- `height .30s cubic-bezier(.22,.72,.25,1)`
- `padding .22s ease-out`
- `opacity .16s ease-out`
- 컬럼 보간 상한 900px/s, 시간 계수 약 0.28초
- 후행 재정렬 타이머 40/100/220/400ms

430×932 실측:
- 접기: 약 300ms에 body 0px 도달
- 펼치기: 약 300ms에 natural height(109px) 근접
- 420ms 판정 시 접기 0px / 펼치기 natural±3px

컬럼 900px/s는 v191에서 쓰는 field/wrap/pad 안전 상한 1400px/s보다 낮다.

---

## 4. 사용자 줌 수렴을 시간 기준으로 변경

프레임마다 고정 22%씩 이동하던 방식은 4K/저FPS에서 같은 실제 시간이 지나도 목표에 덜 수렴했다.
`stepUserZoom(now)`을 rAF `dt` 기반 지수 감쇠(`τ≈95ms`)로 변경해 FPS와 무관하게 비슷한 시간에 정착하도록 했다.

---

## 5. 외야 타구 카메라

v193의 125% 기준 상대 변화량을 220% 기본 시점에 그대로 이식했다.

- 1루타: 약 197%
- 2루타: 약 187%
- 3루타: 약 176%
- 외야 플라이: 약 183%
- 연출 종료: 220% 복귀

430×932 2루타 강제 검증에서 220% → 약 187% → 220%를 확인했다.

---

## 6. 검증

`verify/verify_v194.py` 신규. 각 뷰포트에서 다음을 제품 진단값으로 검사한다.

- 기본 camera/UI 220%
- 전술 본문 natural / 중계 정확히 3줄
- 확대 버튼 유지
- 동적 cover 하한 도달
- 실제 렌더 map 네 방향 여백 0
- 합성 풍경 없음
- 2루타 줌아웃 및 220% 복귀
- tactic-body 전이 최대 0.30초대
- 접기/펼치기 0.42초 내 정착
- 이닝 전환 후 220% 및 중계 3줄 유지
- JS 오류 0

실행 결과:

- m360: **21/21 통과**
- 430×932, dsr=2: **21/21 통과**
- PC 1920×1080: **21/21 통과**

장시간 matrix / soak / full VQA / CSS snapshot / 구버전 전체 연속 회귀는 v194 변경 후 이 세션에서
완주했다고 표기하지 않는다. 해당 항목은 릴리스 환경에서 순차 실행할 것(VQA와 soak 동시 실행 금지).

---

## 7. 변경 파일

- `src/06-render.js`
- `src/04-engine.js`
- `styles/20-v183.css`
- `game.html`
- `verify/verify_v192.py` — 옛 125/contain 계약을 현행 기준으로 이관
- `verify/verify_v193.py` — 옛 contain 계약을 cover 기준으로 이관
- `verify/verify_v194.py` — 신규 회귀
- `docs/GAME_SCREEN_RULES.md`
- `TECH_DEBT.md`
- `PACKAGE_CONTENTS.txt`
- `package.json`, `package-lock.json`
