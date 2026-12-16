# QA REPORT v230

`npm test` — 58개 npm 스크립트 · 파이썬 검증기 55회 호출 · 실패 0 · **GATE_EXIT=0** — v230 2026-10-17 21:42:13 시작 · **56분 56초**. play feel 20 PASS/0 FAIL/6 SKIP · menu_hero 446항목 · gres_cards 198항목 · 로그 scratch gate230.log.

## 사용자 지시 ↔ 검출기
| 지시 | 검출기 | 대조 |
|---|---|---|
| 21-1 네임택 없앰 | verify_v230 **F4 네임택 없음**(이름표 요소 0 · 판 밖 글자가 원화와 안 겹침) | plate |
| 21-2 포트레이트 전체 | **F5 원화 전체**(보이는 곳 안 · 글자 판 아래 불투명 0 · 보이는 몫 ≥ 0.75 — 실제 픽셀) · F3 그림 비율 · F15 테두리 | uicover · vislow · crop |
| 21-3 PC 전용 | **F16 PC 전용**(화면 모드 · 그림 닻 3장 · 빛줄기 다섯 장 이음 · 글자 자리) · F1 한 화면(PC: 무대 = 화면 · 틀 = 가운데 상자) | pcmode · anchor · linesgap · scroll |
| 21-4/5 좁닥 → 위치 · 크기 재조정 | F5 보이는 몫 · **F13 한 무리**(불투명 접촉 그래프 — 외톨이 · 두 덩어리 없음) · F6 얼굴 | apart · cornertouch · facecover |
| 21-6 사선 침범 금지 | **F14 사선**(블루는 띠 위 · 레드는 아래 — 불투명 픽셀마다 · VS 상자와 안 겹침) | seam · bandcross |
| (유지) 시선 · 고화질 · 구장 · 게임 시작 · 글자 | F12 · F9 · F10 · F8 · F7 · F2 · F11 | noflip · lowres · hqtable · thumb · nostart · oldtext |

## 게이트가 잡은 것
1. **'가운데 사선' 을 엉뚱한 선으로 잡았다** — v229 의 사선은 합본 그림의 색 경계(워시, 기울기 −0.703)였는데, 눈에 보이는 사선은 빛줄기 띠의 흰 핵(−0.598)이다. 밝기 무게중심(−0.543)도 다르다. PC 에서 빛줄기 그림을 사선 방향으로 이어 붙였더니 1280×800 의 x 343 · 943 에서 띠가 47~140px 어긋났다 → 열마다 R·G·B 가 모두 가장 밝은 행을 직선으로 맞춰(53/53 열 · 양 끝 실측 126.3 / 68.3) 기준을 바꿨다. 띠 폭도 그 선 기준으로 다시 재니 ±9 그림 단위(밝기 20%↑ · 대칭)였다(엉뚱한 선 기준으로는 −6 ~ +12 처럼 넓게 보였다).
2. **빛줄기 그림 끝의 질감이 잘린 세로선** — 높이를 맞춰도 그림 끝에서 질감이 끊겨 세로선이 보였다 → 다섯 장을 0.8장 간격으로 겹치고 겹친 0.2장을 가로 마스크로 서로 스며들게.
3. **무리 연결 기준과 '보이는 몫' 의 충돌** — '96장 중 95% 이상 불투명한 핵심' 끼리 겹쳐야 이웃으로 치면 원화 폭의 38% 를 겹쳐야 해서 보이는 몫 85% 와 함께 풀리지 않았다(1차 탐색 24건 전부 실패) → 기대 불투명 겹침(평균 마스크의 곱) ≥ 작은 칸의 3%. 실제 덱의 불투명 접촉은 검출기 F13 이 잰다.
4. **'촘촘하게' 목표는 다시 좁닥한 무리 · 구석 무리를 만든다** — 2차 결과를 원화로 합성해 보니 무리가 작고 화면 구석으로 밀렸고(PC), 최소한으로만 닿은 두 덩어리로 갈라지기도 했다 → 누구나 최소 두 명과 닿기(최소 차수 2) + 사선 쪽으로 다가서기 가중치.
5. **글자 판 구역을 잴 때 '짧은 닉네임 + 칭호' 조합을 빠뜨렸다** — 긴 닉네임은 글자가 줄어 판이 낮았지만, 짧은 닉네임은 큰 글자 그대로 칭호 캡슐이 아래 붙어 판이 더 길다(폰 20u · PC 13.9h — 탐색은 14.6u · 11.3h 로 가정). 새 검출기 verify_v230 의 F5(글자 판 아래 불투명 0)가 900×800 · 1280×800 에서 홈 선발 원화 3~9 표본으로 잡았다 → 네 조합 전부로 다시 재고(probe_v230 p5) 표를 다시 풀었다.
6. **크기 반올림이 경계를 바꿨다** — 탐색은 20.16 같은 크기로 풀고 JSON 에는 20.2 로 적어, 다시 재면 보이는 몫이 0.85 → 0.849 로 떨어졌다 → 탐색 안에서부터 0.1 단위 크기를 쓴다.
7. **겹침 순서의 동률 처리가 탐색과 제품에서 달랐다** — 탐색은 같은 높이면 역할 순서(선발 · 지명타자 · 포수 · 내야수 · 외야수 · 불펜)로 뒤 → 앞을 정했고 제품은 덱 순서(포수 · 내야수 · 외야수 · 지명타자)로 정했다. PC 와이드 블루의 내야수 · 지명타자가 y 15.3 으로 같아 큰 지명타자가 앞에 와 내야수를 덮었다(실측 보이는 몫 0.68 — verify_v230 F5, 탐색 기대 0.85 · 오프라인 실측 0.81) → 제품도 역할 순서로(FO_ROLE_ORDER).
8. (게이트 전 읽기 전용 검토 — 4 렌즈 × 반박 검증, 17건 확인 · 반박 0) 제품: ① 동작 줄이기 설정에서 '게임 시작' 버튼이 hover/누름 때 반 폭 밀림(가운데 정렬을 transform 에 맡겼는데 전역 button:hover/active{transform:none!important} 가 지웠다) → left/right 0 + margin auto ② 원화가 전역 img{pixelated} 로 고화질본을 최근접 표본 축소 → image-rendering:auto ③ height:100dvh 만 있어 dvh 를 모르는 엔진에서 화면 높이 0 → 100vh 먼저 ④ 가로세로비 0.45 미만 폰(폴드 커버 등)에서 잘림이 10% 를 넘어 양 끝 원화가 잘림 → 보드 폭 상한 125cqw. 검출기: 화면 모드 경계 뷰 없음 · PC 빛줄기 마스크 무검사 · F14 표본이 성김 · 의사 요소 글자 · 대조가 한 절만 증명하지 못함(plate · uicover · VS 절) · 배경 덮개 크기 무검사 → verify_v230 보강.

**대조:** menu_hero 바뀐 · 새 대조 37/37종 발화(42 — smoke230_neg1 · smoke230_neg2 · smoke230_neg3 · smoke230_neg4 · smoke230_neg5 · smoke230_neg6 · smoke230_neg7 · smoke230_neg8 · smoke230_neg9 · v230_anchor · v230_apart · v230_bandcross · v230_bgsmall · v230_caption · v230_cornertouch · v230_crop · v230_facecover · v230_hqtable · v230_linesgap · v230_lowres · v230_modethresh · v230_noflip · v230_nomask · v230_nostart · v230_novh · v230_oldtext · v230_pcmode · v230_pixelated · v230_plate · v230_pseudo · v230_rmshift · v230_scroll · v230_seam · v230_thumb · v230_uicover · v230_vislow · v230_vsbox) · smoke230_neg1 42 · smoke230_neg2 42 · smoke230_neg3 42 · smoke230_neg4 42 · smoke230_neg5 42 · smoke230_neg6 42 · smoke230_neg7 42 · smoke230_neg8 42 · smoke230_neg9 42 · v230_neg_anchor 42 · v230_neg_apart 42 · v230_neg_bandcross 42 · v230_neg_bgsmall 42 · v230_neg_caption 42 · v230_neg_cornertouch 42 · v230_neg_crop 42 · v230_neg_facecover 42 · v230_neg_hqtable 42 · v230_neg_linesgap 42 · v230_neg_lowres 42 · v230_neg_modethresh 42 · v230_neg_noflip 42 · v230_neg_nomask 42 · v230_neg_nostart 42 · v230_neg_novh 42 · v230_neg_oldtext 42 · v230_neg_pcmode 42 · v230_neg_pixelated 42 · v230_neg_plate 42 · v230_neg_pseudo 42 · v230_neg_rmshift 42 · v230_neg_scroll 42 · v230_neg_seam 42 · v230_neg_thumb 42 · v230_neg_uicover 42 · v230_neg_vislow 42 · v230_neg_vsbox 42.

(상세: CHANGELOG_v230.md ①~⑥)
