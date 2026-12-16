# QA REPORT v228

`npm test` — 58개 npm 스크립트 · 파이썬 검증기 55회 호출 · 실패 0 · **GATE_EXIT=0** — v228 2026-10-15 19:17:09 시작 · **53분 30초**. play feel 20 PASS/0 FAIL/6 SKIP · menu_hero 441항목 · gres_cards 198항목 · 로그 scratch gate228.log.

## 사용자 지시 ↔ 검출기
| 지시 | 검출기 | 대조 |
|---|---|---|
| 19-1 뜬공 다이빙 포구 | **dive_catch_probe**(새) C1 포구 간격 ≤ 1.5 m · C2 다이빙이 실제로 나온다 · C3 런지는 공 위에서 끝 · C4 땅볼 · 번트 슬라이딩 · C5 | DIVE 1 · 2 |
| 19-2 대전 준비 재구성 · 어깨 아래까지 | **verify_v228**(새) F1~F11 — 뷰 9 × 덱 4(7·7 / 6·5 / 5·6 / 긴 이름) · merged_smoke M7c · M8a · M8b · M2c | V228 8종 · MERGED 6~9 |
| 19-3 고화질본 우선 | verify_v228 F9 · merged_smoke M8a · M8b(디코드 폭 = 원본) | lowres · MERGED 7 · 8 |
| 19-4 PC 덱 오른쪽 열 스크롤 | menu_hero **B20**(다시 씀) · B5 · B6 · verify_v175 ③ · verify_v176 ①② | pagescroll · nocontain · nowheelguard · setnested · gridonly · headpin · setpin · setapart · setbox · setseam · setleft |
| 19-5 대전권 잔량 3px | menu_hero **U14**(새) · U10(하한 42) | tixpad · uswidetixt |
| 19-6 사선 · 덩어리 · 크기 · 태그 없음 | verify_v228 F6(얼굴) · F7(배지 없음 — 금지 문구) · 배치 탐색 | faceplate · oldtext |

## 게이트가 잡은 것
1. **다이빙 포구 — 고치기 전 실측이 '가끔'이 아니라 '매번'이었다.** v227 은 F22(연속 3회 조건)가 드물게 잡아 간헐로 기록했지만, 포구 종류를 기록하는 프로브로 재니 다이빙 · 슬라이딩 뜬공 3/3 이 3.7~4.8 m 였다. 새 결정적 검증기(dive_catch_probe)로 v227 납품본을 돌리면 C1 · C3 이 운다(5.3~9.6 m).
2. **프로브 맹점(g129)** — 고친 직후 같은 프로브가 '뜬공 8판 모두 보통 포구'로 찍었다. 포구 종류를 actAt 가로채기로 적었는데 고친 코드는 다이빙을 playAct 로 직접 재생한다. 결과 상태(그 야수의 sliding_catch 클립)로 판정을 바꾸고, 계획값 분포(구장 4 × 낙구점 189)를 따로 재 '다이빙이 대부분 가능'함을 확인했다.
3. **강제 연출 섞임(g130)** — 첫 dive_catch_probe 가 간격 19~60 m 를 찍었다. 앞 판의 공 돌려보내기(기다리지 않는 꼬리)가 다음 판의 holdBall/throwFrom 으로 잡혔다. 판 사이 awaitBallHome · 경기 루프는 수동 전술 + wait_panel 로 멈춘 뒤.
4. **음성 대조가 침묵해 다시 정의(2건)** — DIVE 1(옛 런지 몸통)은 새 흐름(실제 접근선 + 공을 바라봄)에서 이미 공 근처에서 끝나 43 → '공을 보지 않는 런지(홈 쪽)'로 바꿔 42. V228 nofit 은 실제 데이터의 가장 긴 이름(9자)이 맞춤 없이도 들어가 43 → 맞춤이 꼭 필요한 이름을 심어 42.
5. **대전 준비 배치표 폴백(g131)** — verify_v228 F6 이 '불펜이 외야수 얼굴을 덮음'을 잡았다(빠진 칸이 있는 덱에서 표를 선수 수로 골라 불펜이 표에 없는 자리로 떨어짐). 불펜 수로 고른다.
6. **낮은 창의 작은 이름표** — verify_v228 F5 가 1280×540 의 불펜 칸에서 원화가 74%만 보임을 잡았다(글자 하한 9px 이 작은 칸의 1/4 을 덮음). 작은 칸만 하한 8px.
7. **1차 시안 → 사용자 정정 → 2차** — 칸 배치표(서로 거의 안 겹침)를 보고 사용자가 '떨어져 있고 벽화가 많다 · 사선 · 태그 없음'을 지시했다. 겹친 덩어리 배치를 사각형 제약 탐색으로 고르고(얼굴 · 이름표 · VS · 팀 이름), 실제 원화 픽셀로 F6 을 다시 쟀다.
8. **검토 단계가 잡은 것** — dive_catch_probe 의 표본 0 일 때 형식 오류(대조 판정을 1 로 바꿀 수 있었다) · menu_hero setapart 설명의 낡은 수치(14 → 6px) · 38-v225 의 U10 하한 주석(48 → 42).

**대조:** menu_hero 바뀐 · 새 대조 23/23종 발화(42 — barshift · firstwins · gridnarrow · gridonly · headpin · nocontain · nofitin · nowheelguard · onecol · pagescroll · savepitch · setapart · setbox · setleft · setnested · setpin · setseam · smallboard · stayactive · tallboard · tixpad · trayleak · uswidetixt) · dive_neg1b 42 · dive_neg2 42 · smoke_neg1 42 · smoke_neg2 42 · smoke_neg3 42 · smoke_neg4 42 · smoke_neg5 42 · smoke_neg6 42 · smoke_neg7 42 · smoke_neg8 42 · smoke_neg9 42 · v228_neg_crop 42 · v228_neg_faceplate 42 · v228_neg_lowres 42 · v228_neg_nofit2 42 · v228_neg_nostart 42 · v228_neg_oldtext 42 · v228_neg_platebelow 42 · v228_neg_scroll 42.

(상세: CHANGELOG_v228.md ①~④)
