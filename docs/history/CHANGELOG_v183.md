# 엠팍 콜업나인 v183 — 경기 화면 레이아웃 전면 교정 · 덱 패널 간격/방향

**실제 경기에 진입하는 검증 하네스를 만들어 4해상도로 재현했다.**
합성 화면(goScreen('game') 후 패널만 띄우기)으로는 재현되지 않던 문제였다.

---

## 1. 보고된 증상

```
전술창 접기 → 이닝 스킵 → 전술창 펴기  →  전술창이 중계 화면을 덮음
그 상태에서 중계창을 끝까지 올리면      →  경기장이 화면 밖으로, 아래에 공백
```

---

## 2. 원인 — 세 겹이었고, 둘은 v182 에서 내가 만든 것이다

### ⒜ v182 의 여백 예약 위치가 틀렸다

전술창은 `#cw-wrap` 의 자식이고 `position:absolute; bottom:0` 이다.
그런데 v182 는 자리 예약을 형제인 `.cw` 의 `padding-bottom` 으로 줬다.

`.cw` 는 고정 높이 컬럼(`#s-game`, 100dvh) 안의 flex 항목이라
**패딩만큼 바깥 크기가 커진다.** 패널을 펼치면 예약이 300px 를 넘어
래퍼가 화면을 넘치고 → 경기장이 밀려나고 아래에 공백이 생긴다.

```
예약 위치  .cw  →  .cw-wrap (부모)
.cw 는 min-height:0 으로 양보 → 래퍼는 그대로, 중계 영역만 줄어든다
```

### ⒝ v183 초판의 상한 CSS 가 접기를 무력화했다

```css
#s-game #tactic-panel.docked .tactic-body{ max-height:38dvh; }   /* ID 2개 */
#tactic-panel.docked .tactic-box.folded .tactic-body{ max-height:0 }  /* ID 1개 */
```

**ID 개수로 내 규칙이 접기 규칙을 이겼다.** 접기가 죽어
실측 `fold 242px > mini 149px` 로 뒤집혀 있었다.

```css
#s-game #tactic-panel.docked .tactic-box:not(.folded) .tactic-body{ max-height:38dvh; }
#s-game #tactic-panel.docked .tactic-box.folded .tactic-body{ max-height:0 !important; }
```

접기 40px 복원(mini 149 / full 252).

### ⒞ 필드가 화면의 72% 를 써서 풀 패널과 중계가 공존할 수 없었다

필드 671px + 풀 패널 394px + 중계 → 932px 화면에 들어가지 않는다.
여백만 클램프하면 **'넘치지는 않지만 가리는'** 상태가 그대로 남는다.

→ 패널 본문(`.tactic-body`)에 **동적 상한**을 걸어 자기 몫 안에서 스크롤시킨다.

```
allow   = 가용 높이 − 중계 최소(64px) − 여유
bodyMax = allow − 헤더 높이
```

---

## 3. 수정 과정에서 추가로 드러난 3건

### ⓐ `.gctrl` 을 별도 행으로 이중 계산했다

```html
<div class="field-w">
  <!-- ── 컨트롤 overlay (하단) ── -->
  <div class="gctrl"> …배속·스킵 바… </div>
```

`.gctrl` 은 `.field-w` **안의 오버레이**다. 컬럼은 `field-w + cw-wrap` 둘뿐이다.
이걸 빼고 계산하니 가용 높이를 과소평가해 보정이 폭주,
**필드가 671 → 261px 까지 줄었다**(실측).

### ⓑ ResizeObserver 콜백 안에서 DOM 을 바꿔 콜백이 죽었다

RO 콜백에서 `.tactic-body` 의 `max-height` 를 바꾸면 브라우저가 무한 루프로 판단해
`ResizeObserver loop` 를 내고 **콜백을 중단**한다. 이후 크기 변화가 반영되지 않는다
(실측: 진입 직후 여백 135px 로 굳고 25px 초과).

→ 콜백에서는 예약만 하고 **다음 프레임에 적용**한다.

### ⓒ 같은 프레임에서 잰 높이가 정착값과 달랐다

`bodyMax` 를 넣고 **곧바로** 잰 패널 높이가 127px, 정착값은 149px 이었다.
여백 산출을 다음 프레임 실측으로 분리했다.
(여백은 패널 크기를 바꾸지 않으므로 RO 루프를 유발하지 않는다)

---

## 4. 핸들 드래그 경계

```
기준   window.innerHeight  →  #s-game 의 실제 높이
        (100dvh 와 vh 가 달라 필드가 실제 화면보다 커졌다)
예약분  ch + 120  →  max(196, 화면의 23%)
        .gctrl 이중 계산 제거 + 작은 화면(m360)에서 31px 넘치던 것 해소
```

마지막 안전망으로 `fitGameColumn()` 을 뒀다. 컬럼이 그래도 넘치면 **필드가 양보**한다
(하한: 화면의 28%).

---

## 5. 검증 — 실제 경기 진입 하네스

`verify/_game_harness.py` 를 새로 뒀다.

```
serve()        정적 서버
enter_game()   광고 → 대진 → 경기 까지 실제로 진입
wait_panel()   전술창이 뜨고 **슬라이드 인이 끝날 때까지** 대기
```

`wait_panel` 이 중요하다. 높이만 보면 등장 애니메이션(translateY 100%→0) 중에 통과해
**'패널이 화면 아래로 25px 넘침' 같은 허위 측정**이 나온다. 실행 중인 애니메이션이
없고 값이 연속 2회 같을 때만 통과시킨다.

### 결과 (4해상도 × 시나리오)

| 시나리오 | m360 | mobile | tablet | pc |
|---|---|---|---|---|
| 초기 | 정상 | 정상 | 정상 | 정상 |
| 접기 | 정상 | 정상 | 정상 | 정상 |
| 이닝 스킵 후 | 정상 | 정상 | 정상 | 정상 |
| **접기→이닝스킵→펴기** | 정상 | 정상 | 정상 | 정상 |
| 중계 최대 드래그 | 정상 | 정상 | 정상 | 정상 |
| 필드 최대 드래그 | 정상 | 정상 | 정상 | 정상 |

각 지점에서 검사한 것 — 패널이 화면 아래로 안 넘침 · 경기장이 밀려나지 않음 ·
하단 공백 없음 · 중계 영역 유지(≥30px) · 화면 자체 스크롤 0 · 마지막 중계줄 가림 없음.

---

## 6. 덱 효과 패널 2건

```
칩 등장 방향  위 → 아래  ⇒  아래 → 위 (translateY(10px) → 0)
              새 칩·수치줄 항목도 같은 방향으로 통일
간격          수치줄 ↔ 칩줄 11px  =  칩줄 ↔ 전체목록 11px
```

---

## 7. 검증 결과

```
$ npm run test:wiring
참조 스크립트 30개 · 게이트 체인 23단계 · 릴리스 체인 31단계
✅ 검증 배선 정합

$ npm test
build       leftover asset refs: 0
check       JavaScript syntax OK: 13 files
test:audio  ok: true
test:rules  72케이스 중 0건 룰 위반
test:layout 6뷰포트 결함 0건
test:v167 110 · v168 33 · v169 82 · v170 81 · v171 161 · v172 26 · v173 72
· v174 99 · v175 92 · v176 48 · v178 57 · v179 58 · v180 56 · v181 40 · v182 42   전부 통과
test:v183   178항목 통과 (m360·모바일·태블릿·PC, 실제 경기 진입)
test:vqa    표적 17/17 이상 0 (단독 실행)

$ npm run test:matrix / test:css
matrix  pageErrors 0
css     변경 0건 — 재베이스라인 불필요
```

### 기존 검증기 갱신 3건

```
· verify_v182.py  여백 예약 대상 .cw → .cw-wrap (구조 변경 반영)
· verify_v181.py  등장 연출 이름 v181ItemIn → v183ItemUp 허용(방향 통일)
· verify_v180.py  칩줄 재등장 연출 v181ChipsIn → v183ChipsUp 허용
                  방향 검증은 verify_v183 ⑧ 이 담당한다
```

---

## 8. 남은 부채

```
· AD 칸 문구와 실제 동작의 불일치(의도적) — TECH_DEBT 3-p 참조
· 리더보드 서버 미연동(높음) / 시각 조작 취약(높음)
· 리그 평균 상수 재측정 필요 (카드 풀·밸런스 변경 시)
· 선수별 아이템 장착 미구현 / 닉네임 필터 없음 / 리더보드 보상 미구현
· 파크 팩터 클라 상수 / 아바타 아이콘 임시본 / 미션 [시즌] 탭 미구현
· test:visual 베이스라인 부재 — v166부터 이월
· ⚠ VQA 와 soak 동시 실행 금지 (CPU 경합 → teleport 오탐, TECH_DEBT 3-i)
```

---

**파일**: `callup-nine-full-v183.zip`
