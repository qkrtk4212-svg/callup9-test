# 엠팍 콜업나인 v179 — 효과 패널 교차 전환 · 세트 발동 강조 · 리더보드 전환 연출

---

## 1. [전체] 클릭 시 칩줄 ↔ 전체 목록 교차 전환

칩줄이 접히면서 상세가 펼쳐지고, 닫을 때는 역순으로 돌아온다.

### 순서는 transition-delay 로 만든다

```
열 때  : 칩 접힘(0s)   → 상세 펼침(.14s 지연)
닫을 때: 상세 접힘(0s) → 칩 펼침(.14s 지연)
```

동시에 움직이면 두 높이 변화가 겹쳐 화면이 출렁인다. 한쪽이 자리를 비운 뒤 다른 쪽이 들어오게 한다.

### [전체] 버튼은 칩줄 밖으로 뺐다

```html
<div class="fx-line">
  <div class="fx-chips-w"><div class="fx-chips">…칩…</div></div>   <!-- 접히는 대상 -->
  <button class="fx-all">전체 ▾</button>                            <!-- 남는다 -->
</div>
```

칩줄 안에 두면 접힐 때 버튼도 함께 사라져 **다시 닫을 방법이 없어진다.**

### ⚠ 실제 버그 — innerHTML 재생성으로 전이가 걸리지 않았다

초판은 토글할 때 `updateTeamSetPanel()` 로 패널을 통째로 다시 그렸다.
**새로 삽입된 요소에는 transition 이 걸리지 않는다** — 시작 상태가 없기 때문이다.
`getAnimations()` 0개로 실측됐고, 칩줄이 애니메이션 없이 즉시 사라지고 있었다.

```js
// v179 — 기존 DOM 을 두고 클래스와 상세 내용만 바꾼다
function fxApplyOpen(){
  inner.innerHTML = fxDetailHTML(d);
  line.classList.toggle('all', allOpen);
  wrap.classList.toggle('open', !!_fxOpen);
  …
}
function toggleFxAll(){ …; if(!fxApplyOpen()) updateTeamSetPanel(); }
```

부수 수정 — `.fx-chips` 의 `margin-top:6px` 이 `0fr` 로 접어도 남아 **6px 잔여**가 있었다.
여백은 `.fx-line` 이 담당하도록 옮겼다.

---

## 2. 세트 발동 순간 강조

칩과 전체 목록의 해당 팀 설명란에 애니메이션을 넣었다.

### '넘어간 순간'에만 켠다

매 렌더마다 반짝이면 눈이 피로하다. 직전 상태를 보관해 **새로 3세트/5세트가 켜진 항목만** 표시한다.

```js
let _fxPrevSets = {};                    // tid → {on3, on5}
const new3 = s.on3 && !(was && was.on3); // 이번에 넘어간 것만
```

- 칩: 확산 링 + 밝기
- 상세 행: 초록 확산 글로우
- 발동한 줄(3세트 또는 5세트): 왼쪽에서 초록빛이 훑고 지나감

### ⚠ scale() 은 쓸 수 없었다

칩 강조를 `scale(1.14)` 로 만들었더니 **m360 에서 칩이 부모 밖으로 4px 넘쳤다**
(layout 검증 결함 1건). `box-shadow` 는 레이아웃 박스에 잡히지 않으므로
확산 링 + `filter:brightness` 만으로 '터지는' 느낌을 만들고 크기는 건드리지 않는다.

---

## 3. 리더보드 전환 연출

```
화면 진입      세그먼트·본문이 아래에서 올라온다 (.lbd-in)
축/스코프 전환  목록이 위에서부터 차례로 펼쳐진다 (.lbd-enter)
                행당 28ms 지연 · 12행에서 상한(그 뒤는 동시)
```

### ⚠ 실제 버그 — 비동기 렌더에 애니메이션이 어긋나 있었다

기존 `switchLbBoard` 는 `renderLeaderboard()` 직후 `playTabFx` 를 불렀다.
그런데 순위 조회가 **비동기**라 애니메이션이 *아직 안 바뀐 옛 내용*에 걸렸다.
응답 처리부에서 `lbPlayEnter()` 를 호출하도록 옮겼다.

### 행 연출은 transform 기반으로만 만든다

`height`·`margin` 을 건드리면 '내 티어' 모드의 자동 스크롤 위치 계산이 흔들린다
(v170 에서 `offsetTop` → rect 기반으로 고친 부분). 검증에
**"연출이 스크롤 위치를 깨지 않음"** 항목을 넣어 회귀를 막는다.

---

## 4. 검증 결과

```
$ npm run test:wiring
참조 스크립트 26개 · 게이트 체인 19단계 · 릴리스 체인 27단계
✅ 검증 배선 정합

$ npm test
build       leftover asset refs: 0
check       JavaScript syntax OK: 13 files
test:audio  ok: true
test:rules  72케이스 중 0건 룰 위반
test:layout 6뷰포트 결함 0건
test:v167 110 · v168 33 · v169 82 · v170 81 · v171 161 · v172 26 · v173 72
· v174 99 · v175 92 · v176 48 · v178 63   전부 통과
test:v179   58항목 통과 (모바일·태블릿·PC)
test:vqa    표적 17/17 이상 0 (단독 실행)

$ npm run test:matrix / test:css
matrix  pageErrors 0
css     변경 0건 — 재베이스라인 불필요
```

### `verify/verify_v179.py`

```
① 교차 전환  칩줄·전체버튼 구조 · 기본 칩줄 펼침
             · 전환 시 전이 등록(getAnimations)
             · 전체 펼침에서 칩줄 사라짐 / 상세 나타남 / 버튼 유지
             · 열 때 순서(칩 0s → 상세 .14s) · 닫을 때 역순
② 발동 강조  발동 순간 칩 강조 · **상태 그대로면 재강조 없음**
             · 상세 행 강조 · 발동한 세트 줄만 강조
③ 리더보드   화면 진입 연출 · 목록 펼침 · 행별 지연 인덱스 · 지연 상한(12행)
             · 축 전환 시 재연출 · 스코프 전환 시 재연출
             · **연출이 스크롤 위치를 깨지 않음**
```

⚠ 애니메이션은 '특정 시점의 중간값'으로 재지 않는다(v175 에서 3회 중 1회 오탐).
`getAnimations()` 로 등록 여부를, 클래스·최종 상태로 결과를 본다.

---

## 5. 남은 부채

```
· 리더보드 서버 미연동(높음) / 시각 조작 취약(높음)
· 리그 평균 상수 재측정 필요 (카드 풀·밸런스 변경 시)
· 선수별 아이템 장착 미구현 / 닉네임 필터 없음 / 리더보드 보상 미구현
· 파크 팩터 클라 상수 / 아바타 아이콘 임시본 / 미션 [시즌] 탭 미구현
· test:visual 베이스라인 부재 — v166부터 이월
· ⚠ VQA 와 soak 동시 실행 금지 (CPU 경합 → teleport 오탐, TECH_DEBT 3-i)
```

---

**파일**: `callup-nine-full-v179.zip`
