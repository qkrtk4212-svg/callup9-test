# QA REPORT v231

`npm test` — 58개 npm 스크립트 · 파이썬 검증기 55회 호출 · 실패 0 · **GATE_EXIT=0** — v231 2026-10-18 21:06:52 시작 · **55분 5초**. play feel 23 PASS/0 FAIL/3 SKIP · menu_hero 446항목 · gres_cards 198항목 · 로그 scratch gate231.log.

## 사용자 지시 ↔ 검출기
| 지시 | 검출기 | 대조 |
|---|---|---|
| 22-1 무리 느낌 · 거리감 유지 | verify_v231 **F13 한 무리**(불투명 접촉 그래프) · **F5 보이는 몫 ≥ 0.70** · F6 얼굴 | apart · cornertouch · vislow · facecover |
| 22-2 포트레이트 훨씬 크게 | **F17 크기**(대 칸 · 그려진 높이 ≥ 32 · 27 · 33 — 모드별) | small · squat |
| (바뀐 계약) 사선 밝은 핵 ±6 · 걸침 ≤ 25% · 얼굴은 화면 안 | **F14 사선** · **F5 원화 전체** · F15 테두리 | halo · seam · bandcross · vsbox · bleedover · bleedtoo · uicover |
| (유지) 네임택 없음 · PC 전용 · 시선 · 고화질 · 구장 · 게임 시작 · 글자 | F4 · F16 · F12 · F9 · F10 · F8 · F7 · F1~F3 · F11 | plate · caption · pseudo · pcmode · modethresh · anchor · linesgap · nomask · bgsmall · noflip · lowres · hqtable · thumb · nostart · rmshift · oldtext · scroll · novh · crop · pixelated |

## 게이트가 잡은 것
1. **지금 규칙 그대로는 크기를 거의 못 키운다** — 사용자가 좋다고 한 무리 모양을 그대로 확대(모양 유지 항)한 탐색 28건이 폰 블루 30 말고는 전부 실패했고, 자유 탐색도 폰 레드 28 · PC 정방 25 · PC 와이드 30 에서 막혔다(+4~11%). 폰 레드 영역(사선 띠와 버튼 줄 사이)이 블루보다 17% 좁아 늘 레드가 병목. 구장 정보 판 납작(폰 판 34u → 15u) · 사선은 밝은 핵 ±6 만 · 가장자리 걸침 ≤ 25% · 보이는 몫 기대 0.80 으로 바꿔 32 · 27 · 34 에서 풀었다.
2. **'이웃 2명' 규칙의 한 명 모자람** — 큰 크기에서 남은 위반이 대부분 가장자리 선수 하나가 이웃 1명뿐인 경우였다(외톨이는 아님) → 팀당 한 명까지 이웃 1명 허용(DEG1). 외톨이 금지 · 하나로 연결은 그대로.
3. **탐색 기록의 위반 수는 그때 규칙 기준** — 규칙을 바꾼 뒤 설치기가 옛 위반 수로 거부했다 → 여섯 표를 지금 규칙으로 다시 재서(fo4_check) 0 을 확인한 뒤 설치.
4. (게이트 전 읽기 전용 검토 — 3 렌즈 × 반박, 8건 확인 · 3건 반박) **평균 마스크 모형은 '어떤 덱이든' 을 막지 못한다** — 실제 원화 80장의 최악 조합으로 PC 와이드 레드 불펜2 가 아무와도 안 닿을 수 있었고(접촉 비 0.02), 보이는 몫은 0.63 까지 떨어졌다. 검출기의 고정 덱 5종 · 무작위 200덱 어디에도 없던 조합 → 역할 풀 최악 조합을 행렬곱으로 재는 수리기로 여섯 표를 고쳤고(PC 와이드 34 → 33), 찾은 최악 덱을 검출기 시나리오로 넣었다.
5. (검토) 구장 판 격자가 줄어들 수 없어 좁은 화면에서 판 밖으로 넘침 · 판이 넓어져 폰에서 긴 닉네임이 일찍 말줄임 · 머리 줄을 숨겨 접근성 라벨이 사라짐 → 줄어드는 격자 · 폰 폭 46q · 칩 없이 글자 · 닉네임 하한 12px · aria-label. 검출기: F17 이 칸 폭만 보던 것 → 그려진 높이 · 칸 비율, 걸침 방향별 절과 단독 대조(bleedside · bleedup · squat · venueoverflow).

**대조:** menu_hero 바뀐 · 새 대조 45/45종 발화(42 — smoke231_neg1 · smoke231_neg2 · smoke231_neg3 · smoke231_neg4 · smoke231_neg5 · smoke231_neg6 · smoke231_neg7 · smoke231_neg8 · smoke231_neg9 · v231_anchor · v231_apart · v231_bandcross · v231_bgsmall · v231_bleedover · v231_bleedside · v231_bleedtoo · v231_bleedup · v231_caption · v231_cornertouch · v231_crop · v231_facecover · v231_halo · v231_hqtable · v231_linesgap · v231_lowres · v231_modethresh · v231_noflip · v231_nomask · v231_nostart · v231_novh · v231_oldtext · v231_pcmode · v231_pixelated · v231_plate · v231_pseudo · v231_rmshift · v231_scroll · v231_seam · v231_small · v231_squat · v231_thumb · v231_uicover · v231_venueoverflow · v231_vislow · v231_vsbox) · smoke231_neg1 42 · smoke231_neg2 42 · smoke231_neg3 42 · smoke231_neg4 42 · smoke231_neg5 42 · smoke231_neg6 42 · smoke231_neg7 42 · smoke231_neg8 42 · smoke231_neg9 42 · v231_neg_anchor 42 · v231_neg_apart 42 · v231_neg_bandcross 42 · v231_neg_bgsmall 42 · v231_neg_bleedover 42 · v231_neg_bleedside 42 · v231_neg_bleedtoo 42 · v231_neg_bleedup 42 · v231_neg_caption 42 · v231_neg_cornertouch 42 · v231_neg_crop 42 · v231_neg_facecover 42 · v231_neg_halo 42 · v231_neg_hqtable 42 · v231_neg_linesgap 42 · v231_neg_lowres 42 · v231_neg_modethresh 42 · v231_neg_noflip 42 · v231_neg_nomask 42 · v231_neg_nostart 42 · v231_neg_novh 42 · v231_neg_oldtext 42 · v231_neg_pcmode 42 · v231_neg_pixelated 42 · v231_neg_plate 42 · v231_neg_pseudo 42 · v231_neg_rmshift 42 · v231_neg_scroll 42 · v231_neg_seam 42 · v231_neg_small 42 · v231_neg_squat 42 · v231_neg_thumb 42 · v231_neg_uicover 42 · v231_neg_venueoverflow 42 · v231_neg_vislow 42 · v231_neg_vsbox 42.

(상세: CHANGELOG_v231.md ①~③)
