# 엠팍 콜업나인 v175 — 툴팁 접기 애니메이션 · 명칭 변경 · 덱 화면 스크롤 복구

---

## 1. 조정 지표 툴팁 — 열고 접기 애니메이션

### 왜 접히는 연출이 없었나

v174 는 `toggleLbInfo()` 가 `renderLeaderboard()` 를 호출해 **패널을 붙였다 뗐다** 했다.
DOM 에서 제거되는 요소에는 퇴장 연출을 줄 수 없다(즉시 사라진다).

### 조치

패널을 **항상 DOM 에 두고** 래퍼의 `grid-template-rows` 를 `0fr ↔ 1fr` 로 전이한다.

```css
#s-leaderboard .lbd-info-wrap{
  display:grid; grid-template-rows:0fr; opacity:0; margin-top:0;
  transition:grid-template-rows .28s cubic-bezier(.22,.9,.3,1),
             opacity .2s, margin-top .28s;
}
#s-leaderboard .lbd-info-wrap.open{ grid-template-rows:1fr; opacity:1; margin-top:9px; }
```

`0fr↔1fr` 은 **내용 높이를 몰라도 자연 높이까지** 부드럽게 전이된다.
`max-height` 를 임의로 크게 잡을 때 생기는 '끝에서 툭 끊기는' 속도 불균일이 없다.

`toggleLbInfo()` 도 전체 재렌더 대신 클래스만 토글하도록 바꿨다(깜빡임 제거).

### ⚠ 함정 — `0fr` 은 패딩·테두리를 접지 않는다

`grid-template-rows:0fr` 은 **콘텐츠 박스만** 0 으로 만든다.
패딩(12+12)과 테두리(1+1)는 그대로 남아 **접어도 26px 이 보였다**(실측).

```css
#s-leaderboard .lbd-info-wrap > .lbd-info{
  padding-top:0; padding-bottom:0; border-width:0;
  transition:transform .28s, padding .28s, border-width .28s;
}
#s-leaderboard .lbd-info-wrap.open > .lbd-info{
  padding-top:12px; padding-bottom:12px; border-width:1px;
}
```

부수 처리 — 인포 버튼이 열림 상태에서 180° 회전, 접힌 래퍼는
`aria-hidden="true" + visibility:hidden` 으로 스크린리더·탭 이동에서 제외,
`prefers-reduced-motion` 에서 전이 정지.

---

## 2. 명칭 변경 — 조정 ERA → 조정평균자책점

```
축 단위      조정 ERA          → 조정평균자책점
축 설명      … 최저 조정 ERA    → … 최저 조정평균자책점
패널 제목    조정 ERA란?        → 조정평균자책점이란?
산출식       조정ERA = …        → 조정평균자책점 = …
사유 문구    ERA 0.00           → 평균자책점 0.00
```

---

## 3. 덱 화면 — 보유 카드 목록 스크롤 복구

### 원인

`06-v78-overrides.css:72` 가 바깥 스크롤을 막고 있었다.

```css
#s-deck .deck-m  { height:auto!important; overflow:hidden!important; }
#s-deck .deck-pool{ flex:1 1 auto!important; overflow:hidden!important; }
#s-deck .pool-grid{ flex:1 1 auto!important; overflow-y:auto!important; }
```

화면 높이를 고정하고 **카드 그리드가 남은 공간만 차지하며 내부 스크롤**하는 설계였다.
그런데 그 위에 덱 슬롯 7칸 + (v168부터) 세트 패널이 쌓이면서 그리드에 남는 높이가

```
mobile 430   →  115px
m360         →   17px   ← 사실상 목록이 보이지 않는다
pc 1920      →  256px
```

까지 줄었다. 중첩 스크롤이라 스크롤 갇힘 문제도 함께 있었다.

### 조치 — 화면 전체를 하나의 스크롤 컨테이너로

```css
#s-deck .deck-m  { height:auto!important; min-height:0!important; overflow-y:auto!important; }
#s-deck .deck-pool{ flex:0 0 auto!important; overflow:visible!important; }
#s-deck .pool-grid{ flex:0 0 auto!important; max-height:none!important; overflow:visible!important; }
```

**결과 (카드 그리드 가시 높이)**

| 뷰포트 | v174 | v175 |
|---|---|---|
| m360 | **17px** | **311px** |
| mobile 430 | 115px | **460px** |
| pc 1920 | 256px | **607px** |

중첩 스크롤이 사라져 스크롤 갇힘도 함께 해소됐다.

---

## 4. 세트 / 아이템 효과 패널을 목록 아래로

```
v168~v174   덱 슬롯 → [세트·아이템 효과] → 보유 카드 목록
v175        덱 슬롯 → 보유 카드 목록 → [세트·아이템 효과]
```

덱 슬롯과 보유 카드 사이에 패널이 끼어 있으면 **카드를 고르는 흐름이 끊긴다.**
덱 상황을 보고 바로 아래에서 카드를 고를 수 있도록 붙이고, 효과 요약은 목록 뒤로 뺐다.
(패널이 목록 바로 아래에 인접하는지 검증에서 간격 ≤40px 로 확인)

---

## 5. 검증 결과

```
$ npm run test:wiring
참조 스크립트 23개 · 게이트 체인 16단계 · 릴리스 체인 24단계
✅ 검증 배선 정합

$ npm test
build       leftover asset refs: 0
check       JavaScript syntax OK: 13 files
test:audio  ok: true
test:rules  72케이스 중 0건 룰 위반
test:layout 6뷰포트 결함 0건
test:v167 110 · v168 33 · v169 81 · v170 81 · v171 161 · v172 26 · v173 72 · v174 99  전부 통과
test:v175   92항목 통과 (m360·모바일·태블릿·PC)
test:vqa    표적 17/17 이상 0 (단독 실행)

$ npm run test:matrix / test:css
matrix  pageErrors 0
css     재베이스라인 후 차이 0건 (변경 28건 전부 deck 화면)
```

### `verify/verify_v175.py`

```
① 툴팁      래퍼 상시 존재 · 접힘 높이 0 · 전이 속성 확인
            · 열기/접기 전이가 **실제 등록·재생되는지** getAnimations() 로 확인
            · aria-hidden 전환 · 버튼 활성 표시 · 축 전환 시 접힘
② 명칭      단위·설명문에 '조정평균자책점' / 'ERA' 미포함
③ 덱 스크롤  바깥 스크롤 가능 · 중첩 스크롤 제거 · 목록 가시 높이 ≥240px
            · 카드 렌더 · scrollIntoView 로 하단 도달
④ 패널 위치  보유 카드 목록 뒤 · 목록과 간격 ≤40px
```

### 검증 측정 방식 교정 — 산발적 오탐 제거

초판은 280ms 전이 중 **120ms 단발 샘플**로 중간 높이를 재서 애니메이션 진행을 확인했다.
프레임 타이밍이 밀리면 이미 끝나 있거나 아직 시작 전이라 **3회 중 1회 실패**했다.

```
getAnimations() 는 속성이 바뀌는 즉시 전이를 등록하므로 타이밍에 의존하지 않는다.
→ 교체 후 3회 연속 92항목 안정 통과
```

> **원칙.** 애니메이션 검증을 '특정 시점의 중간값'으로 하지 말 것.
> 전이 등록 여부(getAnimations)와 최종 상태를 보는 편이 확정적이다.

### 기존 검증기 갱신 2건

```
· verify_v174.py  '접힘 = DOM 에 없음' → '래퍼에 .open 없음'
                  (v175에서 패널이 상시 DOM 에 존재하도록 바뀌었다)
                  + 명칭 변경 반영(조정평균자책점)
· verify_v168.py  '세트효과가 목록 위' → '덱 화면 본문 안'
                  (v175에서 요구사항이 목록 아래로 바뀌었다. 위치 검증은 v175 담당)
```

---

## 6. 남은 부채

```
· 리더보드 서버 미연동(높음)   집계·규정 판정·어뷰징 대응 전부 서버 몫
· 리그 평균 상수 재측정 필요    카드 풀·밸런스 변경 시 LB_LEAGUE_AVG/ERA 갱신
· 시각 조작 취약(높음)         일일·주간 리셋·대전권 회복이 기기 시각 의존
· 선수별 아이템 장착 미구현      스키마·렌더는 준비 완료
· m360 프로필 행 2줄 고정 / 닉네임 필터 없음 / 리더보드 보상 미구현
· 파크 팩터 클라 상수 / 아바타 아이콘 임시본 / 미션 [시즌] 탭 미구현
· test:visual 베이스라인 부재 — v166부터 이월
· ⚠ VQA 와 soak 동시 실행 금지 (CPU 경합 → teleport 오탐, TECH_DEBT 3-i)
```

---

**파일**: `callup-nine-full-v175.zip`
