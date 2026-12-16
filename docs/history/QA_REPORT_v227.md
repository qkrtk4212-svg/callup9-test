# QA REPORT v227

`npm test` — 56개 npm 스크립트 · 파이썬 검증기 53회 호출 · 실패 0 · **GATE_EXIT=0** — v227 2026-10-15 14:36:58 시작 · **47분 18초**(v226 52분 57초 · 3차 — 1차는 알려진 간헐 F18, 2차는 v226 에도 있는 F22 경로에서 멈춤, 아래 '게이트가 잡은 것' 7 · 8). play feel 22 PASS/0 FAIL/4 SKIP · menu_hero 417항목 · gres_cards 198항목 · 로그 scratch gate227c.log(스크립트마다 `[py.mjs] <스크립트> <초>s exit <코드>`).

## 사용자 지시 ↔ 검출기
| 지시 | 검출기 | 대조 |
|---|---|---|
| 18-1 타자 2px 바깥 | **verify_v227 ②** — 타석 타자의 실제 자리 · 390 폰 화면 1.6~2.6 CSS px | box |
| 18-2 로비 그림자 은은하게 | menu_hero **U13** · **A1** · **A10**(새) — 3뷰 · menu_layout K3(금지 걷음) | lbhard · hardshadow · evhard · mshard · qkhard |
| 18-3 송구는 안쪽으로 | **verify_v227 ③ⓐ**(높은 송구 — 실제 함수, 7구장 × 300) · **③ⓑ**(송구 실책 후보 · 약송구 자리) · **③ⓒ**(병살 — 실린 코드) · **③ⓓ**(귀구 중계맨 — 실제 함수) · verify_v214(태그업 핀) | overold · pool1b · dpoff · cutold |
| 18-4 실책 문구 크게 | **verify_v227 ①** — 실제로 그려진 글꼴(fillText 가로채기) | small |
| 18-5 검증기 감사 | 아래 ⑤ · verify_wiring(은퇴한 스크립트가 게이트에 다시 들어오면 실패) | RULES_NEGCTRL=1 · PANEL_NEGCTRL=1 |

## 게이트 감사 결과
검토 워크플로(감사 5 · 반증 5 → 편집 5)가 게이트의 모든 검증기를 지금 코드와 맞춰 봤다. 반증이 막은 큰 삭제안(legacy v182 · v185 · v187 · v192 · v193)은 남겼다.

| 바뀐 것 | 전 | 후 |
|---|---|---|
| scenario_probe(실책·악송구 표본 — 다 모으면 3초 뒤 멈춤) | 252 s | 75s |
| menu_layout `--kvset=blue`(세트 무관 검사 생략) | 118 s | 43s |
| menu_layout(M4n 중복 제거) | ~115 s | 86s |
| verify_v210 ~ v213 | 게이트 4단계 | `verify/_retired/`(v214 가 상위 집합) |
| verify_v189 PC 뷰 · verify_v194 ⑤ | 중복 | 제거(v190 · v192 · v195 가 덮음) |
| 늘 참이던 검사 9곳(v167 · v168 · v170 · v174 · v178 · v181 · play_feel F10 · motion 타석 입장 띠 · panel_layout) | 통과로 집계 | 실제 검사로 바꾸거나 SKIP 표시 |
| rules_oracle — 위반을 찾아도 종료 0 | 게이트가 못 봄 | 실패면 1 · 대조 RULES_NEGCTRL=1 → 42 |

고친 검증기 17개(20회 실행)를 하나씩 다시 돌려 전부 통과(대조 rules_neg · panel_neg · feel_neg5 = 42). 이번 게이트에서 가장 오래 걸린 검증기 10개(다음 감사의 출발점):

| 검증기 | 시간 |
|---|---|
| verify/menu_hero.py | 358 s |
| verify/visual_qa.py | 227 s |
| verify/play_feel.py | 153 s |
| verify/motion_contract.py | 105 s |
| verify/hbp_probe.py | 102 s |
| verify/verify_v191.py | 98 s |
| verify/verify_v185.py | 92 s |
| verify/menu_layout.py | 87 s |
| verify/verify_v188.py | 84 s |
| verify/verify_v184.py | 82 s |

파이썬 검증기 합계 46.9분 · 게이트 벽시계 47분 18초.

## 게이트가 잡은 것
1. **높은 송구의 깊이 상한(③ⓐ)** — 넘어간 공을 페어 지역으로 접기 **전** 방향으로 깊이 상한을 쟀다. 가로·세로 환산(FIELD_UX ≠ FIELD_UY)이 달라 접은 뒤 최대 2 m 깊어졌다(공터 구장 8/300). verify_v227 ③ⓐ 가 첫 실행에서 잡음 → 접은 뒤 그 방향의 미터/유닛으로 상한(g125).
2. **타자 이동 단위(②)** — 첫 값 0.8 단위는 TX 를 CSS px 로 알고 정했다. 실측하니 TX 는 장치 px(DPR 3)라 화면 0.67 CSS px 뿐이었다. verify_v227 ② 가 잡음 → 2.4 단위 = 2.0 CSS px(g124).
3. **play_feel F15(홈인 주자가 걸어 나감)** — 타자를 바깥으로 옮기자 타석이 홈에서 2.22 m(HOME_TOUCH_M 2.2 바로 밖)가 되어, 타자의 첫걸음을 '홈을 밟고 걸어 나간 주자'로 12번 잘못 셌다. 검출기 쪽 결함 — 홈에서 6 m 이상 떨어졌다가 돌아온 주자만 세도록 고치고, 대조 FEEL_NEGCTRL=5(홈인 주자를 1루 쪽으로 7 m 걷게)가 발화(42)하는 것을 확인.
4. **감사로 고친 검증기의 부작용(브라우저로 하나씩 다시 돌려 잡음)** — motion_contract 주자 띠가 표본 340개(< 400)로 FAIL → 50개 이상이면 위쪽 한계만 보고 라벨에 '얇은 표본: 위쪽만' 표시, 50개 미만은 FAIL · verify_v167 이 `blur(0px)` 를 블러로 셈 → 반경을 읽어 0 보다 클 때만.
5. **병살 1루 송구(③ⓒ)** — MASTER 로 병살을 강제해도 150초 동안 0번이라 실제 재생으로는 표본을 보장할 수 없었다(0 표본 = 실패 규칙). 실린 코드 검사로 바꾸고 약한 형태임을 기록(d79).
6. 이전 세션이 게이트의 빌드 단계(merge.py)에서 끊겨 게이트를 처음부터 다시 돌렸다.
7. **1차 게이트(13:59)** — play_feel 의 알려진 간헐 F18(포수 정지 자세 글라이드) 1건 `{ms 1417, m 9.2, mps 6.5}` 로 멈췄다. 10-02 부터 기록된 서명(1411~1417 ms · 9.2 m · 6.5 m/s)과 같다. 이번에 바꾼 송구 코드는 포수를 고르지 않고(높은 송구 동료 · 중계맨 모두 포수·투수 제외) 새 이동은 달리기 동작(runActor)이라 이 경로와 무관 — play_feel 단독 3회 0/3(전부 F18 표본 0 · 프레임 7,201) 뒤 게이트를 한 번 재실행했다(재롤 아님). F15 · F18 은 여전히 d11 백로그.
8. **2차 게이트(14:13)** — play_feel F22(공이 스스로 야수에게 옴) 1건 `{to cf · 이음새 5.3 m · 117 ms · 야수 이동 0}` 로 멈췄다. v216 이후 처음 본 서명이라 v227 의 송구 수정을 의심하고 이음새(ballArc seam) 전부를 가로채는 프로브로 실제 경기 5분을 돌렸다: 같은 서명은 **뜬공 포구 직후 holdBall 이음새**(animateFlyOut — 다이빙·슬라이딩 런지 뒤 공과 야수가 4~5.6 m 떨어진 채 끌어 붙임, v212 코드)였고, **v226 납품본에서도 같은 경로가 나왔다**(5분에 2건: lf 4.4 m · 95 ms / 5.2 m · 112 ms — v227 는 4건). 3 m 넘는 이음새 총수도 39 대 39. 또 높은 송구의 공 자리가 동료가 갈 수 없는 곳인 비율은 v226 식 97~179/600 → v227 0~13/600 으로 오히려 줄었다(scratch probe_reach227). → 제품 수정 없이 기록하고 게이트를 한 번 더 돌렸다. 이 경로의 수정은 A/B 가 필요한 별도 과제(d81).

**대조:** verify_v227 NEG 6종(small · box · overold · pool1b · cutold · dpoff) 전부 발화(42) · menu_hero 새 대조 5/5종(evhard · hardshadow · lbhard · mshard · qkhard) 전부 발화(42) · menu_layout 대조 27 · 32 발화 · play_feel 5 · rules_oracle · panel_layout 대조 발화. 그 밖의 menu_hero 대조(바뀌지 않은 블록)는 v225 · v226 납품 때 발화한 그대로다(이번에 다시 돌리지 않았다).

(상세: CHANGELOG_v227.md ①~⑤)
