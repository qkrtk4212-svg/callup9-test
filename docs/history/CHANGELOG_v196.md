# CHANGELOG v196 — 소형 기기 결과 스크롤 · 자동 진행 후 전술창 복구 · 뽑기 최상단 헤더 제거

## 요약

소형/구형 모바일 WebView에서 확인된 세 결함을 수정했다.

1. 경기 종료 결과 화면에서 세로 스크롤이 먹지 않던 문제
2. 수동 전술 선택 도중 자동 진행/스킵으로 넘어간 뒤 전술창이 과대해지고 입력이 막히던 문제
3. 카드 뽑기 화면 최상단의 앱 헤더 바가 소형 화면에서 잘리던 문제

v195의 경기 화면 계약(220% 기본 카메라, 실제 노출영역 cover 축소 하한,
중계 3줄, natural 전술창, fold→이닝 스킵 3줄)은 유지한다.

---

## 1. 경기 결과 화면 — 소형 WebView 스크롤 복구

### 원인

`#s-result`는 `overflow:hidden`인 고정 화면인데 `.post-result-shell`도 `height:100%`였다.
일부 작은/구형 WebView의 flex min-size 계산에서는 자식이 남은 높이로 줄지 않고 콘텐츠 높이 쪽으로
커져 버려, 실제 스크롤포트가 화면 밖으로 빠졌다. 결과적으로 보이는 화면에서 터치해도
스크롤할 내부 영역이 형성되지 않았다.

### 수정

`styles/21-v196.css`에서 결과 화면을 다음 계약으로 고정했다.

- `#s-result.post-result-screen.on`: `height:100vh` + `height:100dvh`, `min-height:0`, `overflow:hidden`
- `.post-result-shell`: `flex:1 1 0`, `height:auto`, `min-height:0`, `max-height:100%`
- `overflow-y:auto`, `-webkit-overflow-scrolling:touch`, `touch-action:pan-y`

즉 부모 화면의 **남은 높이 자체**를 결과 shell의 스크롤포트로 사용한다.

### 검증

320×568 / 360×640 / 430×932에서 긴 결과 콘텐츠를 강제로 넣어
`scrollHeight > clientHeight`, 화면 내부 flex 수축, `scrollTop 0→260` 실제 이동을 검사했다.

---

## 2. 자동 진행 후 전술창 과대/입력 불능

### 원인 A — 열린 수동 선택 Promise 잔존

수동 투구/타격 선택 대기 중 `toggleAutoTactic()`으로 자동 전환해도 기존에는
`G.autoTactic`만 바뀌고 `_pendingSkipResolve`가 남았다. 따라서 경기 흐름과 직전 전술창의
상태가 분리되고, 직전 패널이 `locked`인 채 남을 수 있었다.

### 원인 B — `locked`가 패널 전체 입력을 차단

기존 CSS의 `#tactic-panel.locked{pointer-events:none}` 때문에 판정 중 잠금이 남으면
본문 버튼뿐 아니라 **접기/펼치기 헤더까지** 클릭할 수 없었다.

### 원인 C — 전이 중 예약값을 즉시 다시 축소

`layoutGameColumn()`에서 실제 전이 중 패널 높이까지 포함해 `setColPad(wrap, Math.max(panelH, realPanelH))`
를 계산한 직후, 같은 패스 후반에서 다시 `setColPad(wrap, panelH)`로 덮었다.
소형 화면에서 전술창 전이가 진행 중일 때 예약 높이가 실제 패널보다 먼저 줄어들 수 있어
레이아웃 재계산/겹침 피드백의 경로가 남아 있었다.

### 수정

- 자동 전환 순간 열려 있던 `_pendingSkipResolve`를 기본 선택으로 종료
- 자동 진행으로 들어갈 때 stale 전술창을 즉시 숨기고 `locked` 제거
- `skipGame()` / `skipInning()`도 동일하게 직전 패널 숨김 + 잠금 해제
- `showTacticPanel(false)` 자체가 숨은 패널의 `locked`를 정리
- `locked`의 범위를 `.tactic-body` 선택지에만 제한
  - `.tactic-head`는 항상 pointer 입력 가능
  - 접기/펼치기는 판정 중에도 죽지 않음
- `layoutGameColumn()`의 두 번째 `setColPad(wrap, panelH)` 덮어쓰기를 제거해
  전이 중 실제 패널 높이보다 예약이 먼저 줄어들지 않게 함

### 검증

320×568 / 360×640 / 430×932 각각에서 다음을 확인했다.

- 열린 수동 선택 Promise 상태에서 자동 전환 → Promise 종료
- 자동 진행 중 stale 전술창 숨김 및 `locked` 제거
- 강제 `locked` 상태에서도 헤더 클릭으로 mini→fold 전환 가능
- 자동→수동 복귀 뒤 stale 잠금 없음, 본문 pointer 입력 가능
- 자동→수동 뒤 mini 본문 높이가 natural 높이에 수렴
- 중계창 정확히 3줄 유지
- 경기 전체 자동 집계 시 stale 패널/잠금/Pending Promise 0

`verify/verify_v196.py`: 각 뷰 16항목, 총 48항목을 뷰별 독립 실행으로 통과했다.

---

## 3. 카드 뽑기 상단 잘림 — 최상단 앱 헤더 제거

첨부 화면 기준 제거 대상은 화면 최상단의 파란 앱 헤더(`← / 카드 뽑기 / 포인트`)다.
소형 화면에서 이 바가 상단 공간을 크게 차지하고 잘리는 문제가 있어 **`#s-gacha > .hd` 마크업을 제거**했다.

아래 보라색 `.gacha-banner`는 화면 제목으로 유지하고, 그 아래에 등급별 확률 영역이 이어진다.
기존 코드가 `#ga-pts`를 갱신하므로 DOM 오류를 만들지 않도록 `#ga-pts`는 `hidden` 호환 노드로만 남겼다.

320×568 / 360×640 / 430×932에서 최상단 `.hd` 부재, 보라색 제목 배너 유지,
`#ga-pts[hidden]` 존재, 확률표의 배너 아래 배치를 검증한다.

---

## 4. 변경 파일

- `game.html`
  - v196 빌드 표기
  - `styles/21-v196.css` 로드
  - 뽑기 최상단 `.hd` 제거, `.gacha-banner` 유지, `#ga-pts` hidden 호환 노드 유지
- `styles/21-v196.css`
  - 결과 화면 소형 WebView 스크롤 계약
  - 전술창 `locked` 입력 범위 교정
- `src/04-engine.js`
  - 숨은 전술창 stale lock 정리
  - 전이 중 컬럼 예약값 이중 덮어쓰기 제거
- `src/05-playback.js`
  - 자동 전환 / 경기 스킵 / 이닝 스킵에서 pending 수동 선택 종료 및 stale 패널 정리
- `verify/verify_v196.py`
  - 320×568 / 360×640 / 430×932 전용 회귀
- `package.json`, `package-lock.json`
  - 1.9.6 / `test:v196` 및 표준 test 체인 추가
- `docs/GAME_SCREEN_RULES.md`, `TECH_DEBT.md`, `PACKAGE_CONTENTS.txt`
  - v196 계약 및 인계 내용 갱신

---

## 5. 검증 상태

### v196 신규 회귀

- 320×568: **17/17 통과**
- 360×640: **17/17 통과**
- 430×932 DSR2: **17/17 통과**

### v195 직접 회귀

- PC: **22/22 통과**
- 이 작업 세션에서 v195 전체 3뷰를 한 프로세스로 돌린 실행은 제한시간에 걸렸으므로
  그 실행 자체를 통과로 표기하지 않는다. 앞서 개별 실행된 m360/mobile 결과와 별개다.

### 정적/배선

- `python3 merge.py`: 성공, `leftover asset refs: 0`
- `node tools/check_js.mjs`: JavaScript 13파일 문법 정상
- `python3 verify/verify_wiring.py`: 죽은 참조·체인 누락 0

장시간 matrix/soak/full VQA/CSS snapshot은 v196 변경 후 새로 완주하지 않았으므로 통과로 간주하지 않는다.
