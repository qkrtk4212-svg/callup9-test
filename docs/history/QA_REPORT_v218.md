# QA REPORT v218

`npm test` — **53개 스크립트 · 실패 0 · GATE_EXIT=0** — 최종 게이트 v218(2026-10-07, 2차; `test:menu:kv2` 신설 포함). 1차 게이트는 play_feel 의 알려진 간헐 F15(1건)에서 멈춤 → A/B 4회(F15 0/4·F18 1/4, 엔진 무변경) 뒤 제품 무수정 재실행. 그 전 단계: menu_layout classic 237 + blue 237 · 대조 18/19/29/31 발화 · verify_layout 0건 · v167 90(+터짐 대조 발화) · v170 81 · v175 92 · v176 48.

## 사용자 지시 ↔ 검출기
| 지시 | 검출기 | 대조 |
|---|---|---|
| 배너 좌우 버튼 | 실측 프로브(도달·--lb-ev-i 전이) · verify_layout(부모 이탈 0) | — |
| 덱 카드 그림자 제거 | 실측(computed box-shadow none) · verify_v175/v176(덱 풀 레이아웃) | — |
| 카드 상세 팝업 | 실측(3종 · 넘침 0) · verify_sets(detail 상자 측정, test:all) | — |
| 보상 연출 | 실측(대상 가시성·터짐·플래시·모달) · verify_v167 "수령 연출 재생 — 보이는 대상"(closest) · **"수령 터짐(조각 ≥ 20)"** 신설 | `V167_NEGCTRL=burst` → 터짐 검사만 실패(89/1) ✔ |
| 키비주얼 2종 | menu_layout 평시(classic) + `--kvset=blue`(KV0·L5a/b/c·L6·K3·L1s/L1q/L5s) | 18·19·29·31 재확인 |

## 게이트가 잡은 것
1. **1차 게이트(gate_v218.log)** — `test:feel` 에서 멈춤: `F15_home_runner_walks_off 1건` {slot batter · ms_after_touch 933 · from_home 4.5}. 서명이 v216/v217 에 기록된 **알려진 간헐 쌍**(CONTINUATION d11: F15 '홈 밟은 타자주자가 0.92~0.93초 뒤 4.5~4.7 m' · F18 포수 글라이드)과 같다. 경기 엔진 파일(04~09)은 이번 버전에서 바이트 변경 없음(mtime 10-02~10-06). 규약(callup9-stochastic-qa)대로 제품을 건드리지 않고 **A/B — play_feel 4회**: F15 0/4(표본 2·7·1·0), F18 1/4(1회차 1건). → 검출기 쪽 간헐로 판정, 게이트 1회 재실행(결과는 맨 위 QA 줄). 백로그 d11 그대로.
2. **menu kv2 1차** — KV0 7건·L6/L5b 오탐: `window.LB` 가 늘 undefined → 아래 '검증기 결함'.
3. **verify_v167 1차** — "[mobile] 수령 연출 재생" 1건: 연출 대상이 보이는 조상(#lb-ms)으로 올라가서 `#lb-stage.claim-fx` 가 아니게 됨 → closest 로 재조준 + 터짐 검사 신설(대조 `V167_NEGCTRL=burst` 로 발화 증명).

## 검증기 결함(이번에 잡음)
- menu_layout `window.LB` 는 늘 undefined(`const LB`) → 세트별 비율이 classic 폴백 → blue 오탐(L6 440/L5b 56). `typeof LB` 로 고친 뒤 재실행(아래 게이트). WRAP710 의 `LB.render()` 도 같은 결함으로 미실행이었다.

## 납품본 스모크(단독 통합본 47,334,545 bytes · sha 361a99fc…)
- 신규 세트 에셋 2종이 data URI 로 인라인(잔여 `assets/` 참조 0) · `setKeyVisual('blue')` → 타자/배경 naturalWidth 1254 · 프레임 1:1 872² · BETA img 0 · 배너 버튼 2.
- 설정 영속: 세이브 `player.settings.keyVisual="blue"` → 새로고침 → `startGame()`(프로필 복원 지점) 뒤 blue 로 복원(개발 트리·납품본 동일). ⚠ 검증 흐름에서 `goScreen('lobby')` 로 직행하면 프로필 복원을 건너뛰어 classic 으로 보인다 — 스모크 착시였지 결함이 아니다.
- 대조 10(710px 상자 강제 wide → C1·C2) 발화(42).

## 실측 요약
(CHANGELOG_v218.md ②~⑦)
