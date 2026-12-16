# 경기 화면 원칙 — 전술창 · 중계창 · 카메라

**이 문서는 다음 작업자를 위한 인계 기준이다.**
세션 동안 요청된 요구사항, 확정된 규칙, 실측 근거, 미해결 항목을 한자리에 모았다.
경기 화면을 건드리기 전에 반드시 읽을 것.

---

## 1. 확정된 요구사항 (요청 원문 기준)

| # | 요구 | 상태 |
|---|---|---|
| R1 | 중계창은 절대 고정 높이가 아니라, **항상 전술창 위에 텍스트 3줄** 공간을 둔 높이. 전술창 fold 및 `투수 fold → 이닝 스킵 → 타자창` 전환에서도 예외 없음 | ✅ v195 |
| R2 | 중계창은 가변하되 **수동 높이 조절** 가능 | ✅ |
| R3 | 공격/수비 전술 콘텐츠 높이가 달라도 **렌더 캔버스·맵 스케일·카메라 시점은 유지**. `field-w`는 자연 전술창을 수용하는 clip 경계일 뿐 카메라 기준이 아니다 | ✅ v193 |
| R4 | 줌아웃 시 **실제로 노출되는 맵 영역에 빈 여백이 생기지 않는 최저 배율**까지만 허용한다. 하단 전폭 불투명 `.gctrl` 뒤의 가려진 영역은 cover 계산에서 제외하고, 원본 밖 임의 풍경·레터박스 노출은 금지 | ✅ v195 |
| R5 | 전술창이 **잘리지 않고 본문도 스크롤되지 않을 것** | ✅ |
| R6 | 경기장이 잘리거나 아래에 빈 공간이 생기지 않을 것 | ✅ |
| R7 | 기본 중심점은 유지하고, 사용자가 지정한 **실제 220% 프레이밍**을 기본 배율(`CAM_IDLE_ZOOM=2.20`)로 사용 | ✅ v194 |
| R8 | 중계창을 끝까지 내린 뒤에도 전술창이 펼쳐질 것 | ✅ |
| R9 | 화면 줌인/아웃은 **항상 부드럽게** | ✅ |
| R10 | 카메라 전환·창 조절이 급작스럽지 않을 것. 캔버스 재할당 직후 동기 repaint로 이닝 경계 녹색 플래시 금지 | ✅ v192 |

---

## 2. 레이아웃 규칙 (최종)

```
#s-game (height:100dvh, overflow:hidden)
  ├ .field-w          ← .gctrl(배속·스킵 바)은 이 안의 **오버레이**다. 별도 행이 아니다
  └ #cw-wrap          ← position:relative. 전술창 자리 예약은 여기의 padding-bottom
       ├ #cw-handle   ← 드래그로 높이 조절
       ├ .cw          ← 중계. border-box. 높이를 JS 가 확정
       └ #tactic-panel ← position:absolute; bottom:0 (래퍼 기준)

cw-wrap = 핸들 + 중계 3줄 + 전술창(**현재 콘텐츠 자연 높이**)
  mini/full: `tacBodyNat()` 기준으로 필요한 만큼만 사용 / fold: 헤더만
field-w = 화면 − cw-wrap                         ← 화면에서 보이는 clip 경계
field-canvas = viewport에서 가능한 최대 field-w 높이까지 선확보
               (접힌 전술 헤더 44px + 중계 정확히 3줄 기준)
카메라 bgScale 기준 = #s-game 높이의 72% 가상 reference height ← 실제 canvas CSS 높이와 분리
컬럼 합 = field-w + cw-wrap = #s-game 높이   (.gctrl 을 더하면 이중 계산)
```

### 핵심 불변식

```
· mini/full/**fold** 모두 중계는 **정확히 3줄**로 고정된다. 전술창 본문은 콘텐츠 자연 높이만 사용한다.
  → fold에서 남는 공간도 중계가 먹지 않고 `field-w`가 가져간다.
  → 특히 `투수 전술창 fold → 이닝 스킵 → 타자 전술창`에서도 3줄이어야 한다.
  → 빈 공간을 채우기 위해 본문을 억지로 늘리거나 단계별 280/400px을 예약하지 않는다.
· 공격↔수비 내용 교체로 `field-w` clip 높이는 달라질 수 있지만, **카메라의 72% reference scale과
  bgScale/bgX/bgY/camFX/camFY는 바뀌지 않는다.** `field-canvas` CSS 높이는 viewport별 최대 field-w까지
  선확보하며 전술 내용 교체/접힘 때문에 재할당하지 않는다. 이닝 전환이 카메라 재프레이밍을 일으키면 결함이다.
· 필드 하한 = `fieldMinPx()`의 시각/조작성 안전선(기본 22% + HUD 보정).
  `fenceMinFieldH()` / `fenceFitFieldH()` 는 역사·진단용 함수로 남지만 **제품 클램프에는 쓰지 않는다**
· 원본 구장 이미지 밖을 `sceneryBuf` 같은 합성 풍경으로 채우지 않는다. 최대 줌아웃은 원본 맵이
  **실제로 노출되는 맵 영역**을 가로·세로 모두 cover하는 동적 경계다. 하단 전폭 불투명 `.gctrl` 뒤는
  사용자가 볼 수 없으므로 cover 대상에서 제외한다. 그 결과 한 축이 실제 노출 경계에 맞닿는 지점까지
  추가 축소할 수 있어야 하며, 그보다 1px이라도 더 줄이면 빈 여백이 생기는 것이 정상 하한이다.
· 핸들 드래그는 위 시각 안전 하한과 '전술창+3줄'이 남는 상한 사이에서 사용자 값이 우선
· 모든 세로 계산 기준은 window.innerHeight 가 아니라 **#s-game 의 실제 높이**
  (100dvh 와 vh 는 모바일에서 다르다)
```

### 단일 계산 지점

```
src/04-engine.js  layoutGameColumn()   ← 여기서만 계산한다
  보조: fieldMinPx() / cwLineHeight() / cwSetUserHeight()
src/06-render.js  syncSize() / 원본 구장 직접 렌더 / 동적 cover 줌 하한 / 카메라 렌더
  참고(진단 전용): fenceMinFieldH() / fenceFitFieldH()
```

> ⚠ `field-w` / `cw-wrap` / `.cw` 의 높이를 **이 함수 밖에서 만지지 말 것.**
> v182~v190 사이 잘림·끊김이 여섯 번 재발한 원인이 전부 계산 분산이었다.

---

## 3. 카메라 규칙

```
· 기본 중심점(`camIdlePoint`)은 기존 타자/투수 중심을 유지하고, **CAM_IDLE_ZOOM=2.20(220%)**.
  단, baseScale 기준 분모 `CAMERA_BASE_REF_ZOOM=1.25`는 유지한다. 그래야 숫자만 220%가 아니라
  v193에서 사용자가 실제로 맞춘 220% 화면과 동일한 프레이밍이 기본이 된다.
· 게임 첫 페인트부터 2.20으로 확정한다. 이전 배율에서 2.20으로 진입하는 트윈은 만들지 않는다.
· 사용자 줌은 목표값(_uzTarget)에 수렴하되 **시간 기반 지수 감쇠**를 쓴다. FPS에 따라 수렴 시간이 달라지는
  프레임당 고정 비율 감쇠는 금지. 연속 ± 클릭은 현재값이 아니라 목표값에 누적한다.
· 사용자 줌아웃 하한은 고정 수치/contain이 아니다. `syncSize()`가 `.field-w` 전체 높이와 별도로
  **실제 노출 높이 `_coverFieldH`**를 잰다. 하단 전폭 불투명 `.gctrl`이 field bottom에 dock되어 있으면
  `_coverFieldH = gctrl.top - field.top`; 아니면 visible field 전체를 쓴다.
  `coverScale=max(viewW/mapW, coverFieldH/mapH)`를 `_viewZoomMin`으로 두고 `_zoomMinDyn`을 역산한다.
  **원본 맵의 실제 렌더 경계가 노출 영역을 네 방향 모두 덮어야 한다.** 빈 여백을 허용하지 않는다.
· 외야까지 간 타구는 카메라가 낙구점을 따라 실제 zoom/pan하고 플레이 종료 후 2.20으로 복귀한다.
  v193의 상대 연출 강도는 유지: 1루타 약197% / 2루타 약187% / 3루타 약176% / 플라이아웃 약183%.
  UI %도 `camZoom×userZoom` 실제값을 표시한다.
· 캔버스 크기가 바뀌면 camFX/camFY(**화면 좌표**)도 함께 옮기고 범위 안에 가둘 것
    버퍼만 갱신하면 초점이 캔버스 밖에 남아 버퍼 바깥이 화면에 잡힌다
· coverScale(배경 덮기 배율)이 프레이밍 스케일을 밀어올리지 않게 할 것
    맞춤 배율의 1.25배 이내일 때만 덮기를 적용한다
    넓고 낮은 화면(PC)에서는 **덮는 것보다 잘리지 않는 것이 우선**
· 카메라 여백은 절대값(HUD·배속 바)이므로 캔버스가 작아지면 비중이 폭증한다
    여백 합이 캔버스의 55% 를 넘지 않도록 비례 축소
· 상단 여백에 HUD + 라벨 높이를, 하단 여백에 .gctrl 높이를 반드시 포함할 것
```

---

## 4. 전환(부드러움) 규칙

```
· 레이아웃 값(필드·래퍼·예약)을 **즉시 대입하지 말 것.**
  목표값을 두고 매 프레임 수렴시킨다. 드래그 중에만 즉시 적용.
· 수렴은 **시간 기준**(px/s)으로 제한한다. 프레임 기반 상한은 저프레임에서 무의미하다.
  현재 값(v194): 컬럼 900px/s · 약 0.28초 수렴. tactic-body height .30s / padding .22s / opacity .16s
· `max-height: none ↔ 0px` 는 **보간되지 않는다.** 제한이 없을 때도 구체적 px 를 쓸 것.
· 예약(padding)에 보간기를 **우회하는 직접 대입 경로**를 만들지 말 것.
· 값 스냅(격자)과 갱신 임계를 같은 크기로 두지 말 것 — 경계에서 두 칸을 오간다.
  현재: 8px 격자 + 12px 임계
· 스냅한 값으로 자리를 예약할 때는 **실제 크기 이상**인지 확인할 것.
· `let` 은 호이스팅되지 않는다(TDZ). 상태 변수를 사용하는 함수보다 **앞**에 선언할 것.
  (v191 에서 축소 금지 검사가 이 이유로 조용히 무력화됐다)
· 전술창 본문은 **height 단일 제어**다(v191 확정, 6-2 해소).
    JS 는 `tacBodySetH()` 로만 쓴다 — 최초 지정은 무전이 심기, 이후는 숫자→숫자 전이.
    max-height 를 다시 쓰지 말 것: §8 CSS 가 `max-height:none !important` 로 막고 있고,
    인라인 max-height 는 !important 에 져서 **조용히 사문화**된다(6-2 의 근본 원인).
· `scrollHeight` 는 clientHeight 를 바닥으로 갖는다 — 명시 height 보다 내용이 작아지면
    제약값으로 읽힌다. 자연 높이는 `tacBodyNat()`(자식 rect 합산)로 잴 것.
· **v195 현재 계약:** 본문 실높이는 `min(natural, allow−headH)` 의미론이며, 충분한 공간에서는
    정확히 `tacBodyNat()`만 사용한다. v192의 `allow−headH` 채우기와 mini/full 280/400 예약은 폐기됐다.
    fold에서도 문자중계는 정확히 3줄이며 남는 공간은 field-w가 가져간다.
    카메라 안정성은 패널을 부풀리는 방식이 아니라 viewport 최대 field까지 선확보한 canvas와
    72% 카메라 reference를 `field-w` clip에서 분리해 확보한다.
```

---

## 5. 검증 방법

### 원칙 통합 — `verify/verify_v190.py` (464항목)

4해상도 × 기본/최대올림/최대내림/단계순환 6회/이닝전환.
각 지점에서 래퍼 규칙 · 3줄 · 잘림 · 빈공간 · 화면스크롤 · **시각 안전 하한** · 줌인 · 재현성을 본다.
(v192에서 펜스 범위 검증은 새 요구와 충돌해 삭제하지 않고 시각 안전 하한/전술+3줄 상한으로 이관했다.)

### 부드러움 — `verify/verify_v191.py` (135항목)

**코드 리뷰가 아니라 매 rAF 값을 기록해** 프레임 간 변화량으로 판정한다.

```
측정 대상  필드 / 래퍼 / 예약 / 패널 / 중계 / 카메라줌 / 배경스케일
판정 기준  프레임당 px 가 아니라 **속도(px/s)** — 저프레임에서 프레임당 값은 커진다
```

### 측정 시 반드시 지킬 것 (전부 실측으로 확인된 함정)

```
· 전술창이 `hidden` 인 동안은 translateY(100%) 로 **화면 밖**이다. 급변으로 세지 말 것
· 씬을 연속 실행하면 직전 전이 잔여가 다음 씬의 급변으로 잡힌다 → 정착 대기
· 진입 직후는 초기값이 섞인다 → 예열 전환 후 측정
· CSS transition 이 걸린 속성은 computed 값이 목표까지 1초 이상 흐른다 → 인라인 값으로 판정
· 검증기가 제품의 기하를 **다시 계산**하게 두지 말 것. 어림값은 경계에서 어긋난다
  (v188: 검증기 `top=y-18` vs 제품 `top=y-fs-padY*0.4` → 72건 허위 실패)
· 성능에 절대 임계를 쓰지 말 것. 해상도별 픽셀 수가 5배 차이난다
  (mobile 1.2M vs pc 6.4M → 정지 상태에서도 17ms vs 33ms)
· 캔버스 위 겹침은 스크린샷이 아니라 fillText 후킹으로 **좌표 실측**할 것
· 검증 실패가 제품 수정으로 사라지지 않으면 **제품에 진단 훅**을 넣어 판정 과정을 전수 기록할 것
· 전이·보간이 '실제로' 도는 코드에서 **고정 대기(700ms 등)는 수렴 도중 값**을 잡는다
  → `settle_layout`(값 연속 3회 동일)로 이관할 것 (v187 실측: fold 773/775/754 산포)
· 검증기 산식이 제품과 다르면 다른 결함이 오차를 **우연히 상쇄**해 통과할 수 있다
  (v190 feas: 핸들 미포함 어림식이 핸들 압착 크리프와 상쇄 → 압착을 고치자 허위 실패)
```
```
· 제품 진단 훅(플래그 게이트, 상시 무해):
    window.__layoutDiag=true  → __layoutLog 에 layoutGameColumn 패스별 클램프 입출력
    window.__cvDiag=true      → __cvLog 에 캔버스 버퍼 재할당(bw/bh/시각)
```

---

## 6. 해결된 결함 / 미해결

### 6-1. 해결 (실측 수치 포함)

| 결함 | 원인 | 수치 |
|---|---|---|
| 전술창이 중계를 덮음 | 높이 측정이 `showTacticPanel` 안에만 있었다 | v182 |
| 재발 + 경기장 밀림 | 예약을 `.cw`(형제)에 줘서 바깥 크기가 커짐 → 부모 `.cw-wrap` 으로 | v183 |
| 접기 기능 사망 | 새 규칙(ID 2개)이 `.folded{max-height:0}`(ID 1개)를 특이도로 이김 | fold 242 > mini 149 |
| 필드 붕괴 | `.gctrl` 을 별도 행으로 이중 계산 | 671 → 261px |
| ResizeObserver 콜백 사망 | 콜백 안에서 크기 영향 DOM 변경 → 루프 판정 | v183 |
| 이중 자리 예약 | v68 의 `.cw{padding-bottom:174px}` 잔재 | max-height 위에 가산 |
| 카메라 끊김 | 패널 토글마다 필드가 요동 | 832 ↔ 683 (149px) |
| 중계창 최대 시 빈 영역 | camFY 가 캔버스 밖에 남음 | 1052 / 캔버스 560 |
| 포수·타자 잘림 | `MARGIN_BOT` 이 `.gctrl` 을 빼지 않음 | v187 |
| 줌이 툭 튐 | `setUserZoom` 즉시 대입(1.25배) | v187 |
| 끝까지 내린 뒤 안 펼쳐짐 | `fieldMax` 가 헤더 44px 만 남김 | 패널 62 → 399px |
| 3줄 규칙 붕괴 + 줌인 풀림 | `_panelNeed` 가 **단조 증가** | 래퍼 434 → 247 |
| PC 선수 잘림 | `coverScale` 이 프레이밍을 지배 | 스프라이트 −357 → +391 |
| 전환 급변 5종 | 즉시 대입 / `none↔0px` / 우회 경로 / 프레임 기준 / 급한 곡선 | 필드 148 → 13px |

### 6-2. ✅ 해결 — `mini→full` 전환 시 패널 높이 급변 (v191)

```
현상  전환 시 패널 높이만 한 프레임에 60~103px 점프
근본  시도 #8 이 반쪽으로 남아 있었다.
      CSS(20-v183 §8)는 height .58s 전이 + max-height:none !important 로 전환됐는데
      JS 는 max-height 제어로 남았다 → !important 가 인라인을 이겨
      **JS 의 모든 상한 쓰기(전환 앵커·접힘 0px·보간 축소)가 사문화**,
      height 는 아무도 안 써 auto → 내용이 즉시 확정.
증거  프레임 분해 실측: body 109→212(+103) = oppo+68 · sit+19 · btns+6.
      앵커 인라인 max-height:109 를 건 같은 프레임에 rect 212 (인라인 무시 확정).
      fold 도 실제로 안 접히고 body 202px 가 투명 잔존.
해법  height 단일 제어를 JS 쪽에서 완성 — tacBodySetH / tacBodyNat 신설,
      layoutGameColumn 본문 분기를 height 기록으로 교체(구 판정식 유지),
      applyTacticFold 의 사문화 앵커 래퍼 제거.
결과  mini→full 램프 최대 +14px/36ms(≈392px/s) · fold 정상 접힘 ·
      verify_v191 135/135.
```

**함께 드러나 잡은 부수 결함** (전부 진단 훅 실측)

| 결함 | 원인 → 수정 | 수치 |
|---|---|---|
| PC mini 3px 상시 스크롤 | `_panelNeed` 히스테리시스가 증가 방향까지 막아 need 고착. 예약은 바닥값 → 증가 즉시/감소만 12px | 144 고착 vs 필요 147 |
| PC 최대올림 필드 크리프 | `#cw-handle` flex 압착 → hh↓ → needField↑ 양성 피드백 → `flex:0 0 auto` | hh 17→10, field 817→825… |
| 이닝 전환 프레임 스파이크 | 필드 보간 중 3840×1400+ 버퍼 재할당 13회 → 목표 선할당+560ms 잠금+미세(≤6px) 재할당 억제 | 스파이크 9(117~350ms)→3, v186 39/39 |
| height=max(allow,nat) 폭주 | max-height '상한'을 실높이로 그대로 옮기면 피드백 | mini 본문 428px |

**검증기 이관 2건** (원칙: 삭제 금지·완화 이관)

| 검증기 | 이관 |
|---|---|
| v187 ①② | 고정 대기(700/750ms) → settle_layout. 전이가 살아나며 수렴 도중 측정이 원인 |
| v190 ③ feas | `gameH−(cwMin+panel+8)` 어림식 → 제품 예약 산식 `gh−(hh+cwMin+need)` 동일화 |

### 6-3. ⚠ v192 역사 — 이닝 플래시·카메라 변동·축소 제한·수동입력 회귀 (레이아웃/풍경 해법은 v193에서 대체)

```
현상 A  이닝마다 전술 내용 높이가 달라져 field-w가 100px+ 변하고, 캔버스 재할당 직후
        .field-w 녹색 배경이 한 프레임 노출 + camFX/camFY 재산출 → 로딩/깜빡임·시점 변동
해법 A  mini/full 단계별 최대 실측 예약(mini 280 / full 400), 같은 단계에서는 필드 자동 확대 금지.
        fieldBufPrealloc()의 cv.width/height 재할당 뒤 같은 JS 작업 안에서 drawScene(false) 동기 repaint.
결과 A  430×932 mini 이닝 전환 field 536→536, camZoom 1.25→1.25.

현상 B  fenceMin/fenceFit + coverScale 동적 하한이 중계창 올림과 사용자 줌아웃을 막음
해법 B  제품 클램프에서 펜스 한계 제거, fieldMinPx를 22%+HUD 안전선으로 완화.
        _zoomMinDyn=0.6 고정, sceneryBuf로 구장 바깥 주변 풍경을 채움.

현상 C  외야 플라이아웃에는 camFollowBall 호출이 없고 1루타도 줌아웃이 없었음
해법 C  플라이아웃 포함 외야 타구 추적 복구, 기본 1.25에서 타구 깊이에 따라 1.10/1.00/0.92/1.02.

현상 D  라이브 삼진 결정구를 이미 animatePitchLight()로 던진 뒤 animateStrikeout()이 ballArc를 재호출
해법 D  `_liveBuildup`이면 결과 삼진에서 추가 ballArc=0. 결정구는 홈 근처에 유지 후 포구/아웃 FX만 실행.

현상 E  `userBatting = ... && !hitAndRun` 때문에 히트앤런 선택 시 수동 공격인데도 매 구 노림 입력이 사라짐.
        `live`도 타석 시작 시 스냅샷이라 타석 중 스킵 상태와 불일치할 수 있었음.
해법 E  히트앤런 예외 제거, `liveNow()`로 매 구 현재 상태 재평가.

현상 F  버퍼 선할당 시 최종 bgScale이 CSS 필드 높이보다 먼저 확정되어 빈 프레임을 막아도
        구장만 한 프레임 먼저 확대/축소될 수 있었음.
해법 F  선할당 직전의 실제 표시 배율을 layoutScaleComp로 보존하고, 새 bgScale을 역보정한 뒤
        컬럼 보간 시간에 맞춰 1.0으로 수렴. camZoom 값과는 분리.
```

### 6-4. ✅ v193 — 전술창 자연 크기 · 원본 맵 전체 · 실제 125% 카메라

```
현상 A  v192의 mini 280/full 400 예약 + allow−headH 채우기로 공격 전술창에 큰 빈 영역이 발생.
해법 A  단계별 고정 예약을 제거하고 tacBodyNat() 자연 높이를 그대로 사용. mini/full 중계는 정확히 3줄.

현상 B  60% 축소에서 원본 구장이 아니라 sceneryBuf의 임의 녹색/수목 배경이 노출.
해법 B  sceneryBuf를 제거하고 STADIUM 원본을 drawScene()에서 직접 렌더. 줌 하한은 원본 전체가
        처음 들어오는 contain 경계로 동적 계산한다. 종횡비가 남으면 #08101c 중립 레터박스만 사용.

현상 C  내부 camZoom=1.25여도 UI가 사용자 줌 100%만 표시해 기본 125%와 타구 줌 연출을 확인할 수 없음.
해법 C  UI를 effectiveViewZoom(camZoom×userZoom) 실제값으로 표시. 첫 프레임부터 125%,
        2루타 예: 125→약106→125로 실제 숫자와 렌더가 함께 변한다.

현상 D  전술창 자연 높이를 되살리면 공격/수비 field-w가 달라져 v191 계열 카메라 재프레이밍이 재발할 위험.
해법 D  field-canvas를 game height×72% 렌더 기준으로 고정하고 field-w는 clip만 담당.
        canvas backing store·bgScale/bgX/bgY·camFX/camFY는 같은 viewport에서 이닝 전환으로 바뀌지 않는다.

현상 E  자동 외야 줌아웃 시 원본 경계 밖 레터박스가 잠깐 보일 수 있음.
해법 E  자동 카메라에는 원본 맵이 viewport를 덮을 수 있는 축에 대해 최소 autoPan 보정을 적용.
        수동 full-map 축소에서만 원본 전체 확인을 위해 레터박스를 허용한다.
```

`verify/verify_v193.py`와 `verify/verify_v192.py`는 삭제하지 않고 v194 현행 계약(220% 기본·cover 하한)으로 이관했다.
과거 125%/full-map contain 규칙 자체는 위 6-3/6-4에 역사 기록으로 남긴다.
`verify/verify_v191.py`는 프레임별 `bgScale × layoutScaleCompNow()`를 기록해 backing-store 내부값이 아니라
**실제 표시 배율의 연속성**을 판정한다.

### 6-5. ✅ v194 — 실제 220% 기본 · 축소 여백 0 · 전술창 전환 단축

```
현상 A  사용자가 맞춘 220% 화면을 기본으로 원했으나 v193은 CAM_IDLE_ZOOM=1.25라 매 경기 수동 확대가 필요.
해법 A  CAM_IDLE_ZOOM=2.20으로 승격하되 baseScale 기준 분모는 1.25에 고정.
        단순 숫자 치환으로 옛 125% 화면이 그대로 남는 오류를 방지하고, v193의 실제 220% 프레이밍을 기본화.

현상 B  v193 contain 하한에서는 원본 전체가 보이는 대신 화면 종횡비 차이만큼 상/하 또는 좌/우 레터박스가 남음.
해법 B  하한을 contain→cover로 변경. `_viewZoomMin = max(viewW/mapW, visibleH/mapH)/bgScale`.
        drawScene에서도 layoutScaleComp 때문에 실제 배율이 cover 아래로 내려가지 않게 하한을 재적용.
        `window.__viewDiag`의 실제 mapL/R/T/B로 네 방향 덮임을 검증.
결과 B  430×932 pro 구장 실측: 최대 축소 약124%, mapT=0 / mapB=visibleH, 좌우는 화면 밖까지 덮음 → 여백 0.

현상 C  tactic-body height .78s + 컬럼 320px/s가 접힘/펼침 체감을 지나치게 느리게 만듦.
해법 C  body height .30s, padding .22s, opacity .16s. 컬럼은 900px/s·약 .28s 수렴으로 단축.
        v191의 field/wrap/pad 안전 상한(1400px/s) 안에서 유지.
결과 C  430×932 실측: 접기 약 .30s, 펼치기 약 .30s, 0.42s 시점에는 각각 0px / natural 높이에 정착.

현상 D  사용자 줌의 고정 프레임당 22% 감쇠가 4K/저FPS에서 같은 시간 뒤 덜 수렴.
해법 D  rAF 시각을 이용한 시간 기반 지수 감쇠(dt, τ≈95ms)로 변경.
        해상도/FPS가 달라도 확대·리셋 수렴 시간이 일관된다.

외야 카메라  v193의 상대 줌 비율을 220% 기준으로 이식: 2루타 목표 약186.6%, 종료 후 220% 복귀.
```

`verify/verify_v194.py`는 m360 / 430×932 / PC에서 기본 220%, 실제 렌더 map cover(여백 0),
합성 풍경 부재, 외야 줌/복귀, 0.30초대 전술창 접힘·펼침, 자연 높이, 중계 3줄, 이닝 후 220%를 검사한다.


### 6-6. ✅ v195 — 첫 녹색 노출 제거 · 실제 가시영역까지 최대 축소 · fold→이닝스킵 3줄 보존

```
현상 A  경기 시작 직전/첫 프레임에 녹색 영역이 보임.
원인 A  `.field-w`의 옛 fallback이 #2b481d였고, field-canvas가 72% CSS 높이에 고정돼
        fold 등에서 field-w가 더 커지면 캔버스 아래 fallback이 드러날 수 있었다.
        게임 진입도 goScreen('game') 뒤 실제 draw가 다음 rAF까지 미뤄질 수 있었다.
해법 A  field-w fallback을 중립 #08101c로 교체. field-canvas는 viewport별 최대 field-w까지 선확보.
        goScreen('game') 직후 같은 JS task에서 layoutGameColumn → syncSize → drawScene(false)를 수행.

현상 B  v194 최대 축소가 430×932에서 약124%에 멈춰, 실제로는 더 줄일 맵 여유가 남음.
원인 B  `.gctrl`이 field 하단을 전폭으로 가리는데도 그 뒤의 비가시 40px까지 원본 맵이 cover하도록 계산.
해법 B  `.gctrl`을 완전 불투명으로 확정하고 `_coverFieldH`를 gctrl 상단까지 실측.
        줌 하한과 autoPan/경계 클램프 모두 이 실제 노출 높이를 사용.
결과 B  430×932 dome mini: v194 약124% → v195 약117%.
        device px 기준 visible field=1334, exposed cover=1254, 최대 축소에서 mapT=0 / mapB=1254.
        한 축 여유가 사실상 0이므로 더 축소하면 실제 빈 영역이 생기는 정확한 하한.

현상 C  투수 전술창을 접은 뒤 이닝 스킵하여 타자창으로 바뀌면 '전술창+3줄' 원칙이 깨짐.
원인 C  fold 분기가 남는 래퍼 공간을 commentary에 주도록 설계돼 430×932 재현에서 cw=199px, 3줄값=91px.
해법 C  fold도 cwH=cwMin으로 고정. 접어서 생긴 여유는 commentary가 아니라 field-w가 흡수.
결과 C  같은 재현에서 투수 fold cw=91/91, 이닝 스킵 후 타자 fold cw=91/91.
        field+wrap=#s-game 합도 유지하고 canvas가 최대 field를 전부 덮음.
```

`verify/verify_v195.py`는 m360 / 430×932 / PC에서 위 세 결함과 기본 220%·자연 전술창을 직접 검사한다.
`verify/verify_v194.py`의 옛 'field 전체 cover' 판정은 삭제하지 않고 v195의 '실제 노출영역 cover' 기준으로 이관했다.


### 6-7. ✅ v196 — 소형 결과 스크롤 · 자동 진행 stale 전술창 제거

```
현상 A  작은/구형 WebView에서 경기 결과 화면이 보이지만 아래 결과를 스크롤할 수 없음.
원인 A  overflow:hidden 부모 안에서 `.post-result-shell{height:100%}`가 flex 남은 높이로 수축하지 않고
        콘텐츠 높이 쪽으로 커져 실제 스크롤포트가 화면 밖으로 빠지는 구현차.
해법 A  결과 shell을 `flex:1 1 0; height:auto; min-height:0; max-height:100%; overflow-y:auto`로 확정.
        `touch-action:pan-y`와 iOS momentum scroll도 명시한다.

현상 B  수동 선택 중 자동 진행/스킵 뒤 전술창을 접었다 펼치면 과대해지고 버튼이 먹지 않는 경우.
원인 B  자동 전환이 열린 `_pendingSkipResolve`를 끝내지 않아 직전 패널 상태가 남고,
        `locked{pointer-events:none}`가 헤더까지 막았다. 전이 중 컬럼 예약도 실제 패널 높이를 포함한 뒤
        같은 패스에서 더 작은 panelH로 다시 덮어쓰는 이중 기록이 남아 있었다.
해법 B  auto/skip 진입에서 pending 선택을 종료하고 stale 패널을 숨김+unlock.
        숨은 패널도 `showTacticPanel(false)`에서 unlock. `locked`는 tactic-body만 막고 head는 항상 입력 가능.
        컬럼 예약은 `max(panelH, realPanelH)` 단일 기록을 유지해 전이 중 실제 높이보다 먼저 줄이지 않는다.

현상 C  뽑기 화면 최상단 앱 헤더(`← / 카드 뽑기 / 포인트`)가 소형 화면에서 잘리고 세로 공간을 과다 점유.
해법 C  `#s-gacha > .hd` 마크업 삭제. 보라색 `.gacha-banner`는 화면 제목으로 유지.
        코드 호환을 위해 `#ga-pts`는 hidden 상태 노드로 남겨 기존 포인트 갱신에서 null 오류가 나지 않게 한다.
```

`verify/verify_v196.py`는 320×568 / 360×640 / 430×932에서 결과 shell 실제 scrollTop 이동,
가챠 최상단 앱 헤더 부재·보라색 제목 배너 유지, auto 진입 pending 종료, stale lock 제거, locked 헤더 조작,
auto→manual natural 높이 및 중계 3줄, skipGame 정리를 직접 검사한다.

## 7. 현재 상태

```
v196 핵심 회귀: verify_v196
  · 320×568 17/17 통과
  · 360×640 17/17 통과
  · 430×932 DSR2 17/17 통과
  · 결과 화면 shell = flex:1 1 0 / min-height:0 / overflow-y:auto / touch-action:pan-y
  · 자동/경기스킵/이닝스킵 진입 시 열린 수동 선택 종료 + stale 전술창 숨김/잠금 해제
  · tactic-panel.locked는 본문 선택지만 차단, 접기/펼치기 헤더는 항상 입력 가능
  · 전술 컬럼 예약은 전이 중 실제 panel height를 포함한 단일 값으로 유지
  · 가챠 최상단 `.hd` 제거, 보라색 `.gacha-banner` 유지, `#ga-pts` hidden 호환 노드 유지

v195의 220% 기본 카메라·실제 노출영역 최대 축소·fold 포함 중계 3줄,
v194의 시간기반 줌·0.30초 전술 전이, v192의 삼진/수동입력 수정은 유지한다.
장시간 release 묶음(matrix/soak/full VQA/CSS snapshot 및 구버전 전체 연속 회귀)은
v196 변경 후 별도 완주 판정이 없는 항목을 임의로 통과 표기하지 않는다. 상세는 CHANGELOG_v196.md.
```
