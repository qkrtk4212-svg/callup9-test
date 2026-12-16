# QA REPORT v223

`npm test` — 59개 스크립트 호출(게이트 체인 전 단계 — test:usercss 추가) · 실패 0 · **GATE_EXIT=0** — v223 2026-10-13 2차 통과(48분 32초). play feel 21 PASS/0 FAIL/5 SKIP · motion contract 14/0 · merged_smoke ALL PASS · menu_hero 214항목 · 마지막 스크립트 67항목 전부 통과. 로그 scratch gate_v223_run2.log. 1차(유저 스테이터스를 넣기 전의 트리)는 test:feel 의 **F18**(포수 글라이드 2건 {1401·1416ms, 9.2m, 6.5~6.6m/s})에서 멈췄다 — 알려진 간헐 서명과 같고 엔진 소스(04·05·06)는 v223 에서 손대지 않았다. play_feel 단독 3회 0 FAIL 을 확인한 뒤 1회 재실행했다(재롤이 아니라 A/B — 기록). 게이트 통과 뒤 verify/menu_hero.py 한 파일만 보강했다(대조 nous 의 예외 · usfit/usover) — `npm run test:hero` 단독 재실행 214항목 통과, 납품본 바이트는 게이트가 본 것과 같다(sha256 9141e5da…).

## 사용자 지시 ↔ 검출기
| 지시 | 검출기 | 대조 |
|---|---|---|
| 1 배너 화살표(< > + 그림자) | menu_hero **A1** — 3뷰 | MENUHERO circle · softshadow · nochev |
| 2 상단 배경(상자 아님 · 아래 녹임) | menu_hero **H1** · **H4**(화면 픽셀) — 3뷰 × 5화면 | box · img · fade · sidefade |
| 3 별도 GNB 없음 | **H3** · **H5** · menu_layout **M4n** | gnb · chip |
| 4 문구·노란 CALLUP NINE 제거 | **H2** | tagline |
| 5 라인업 보드(구장 전체 · 실제 위치) | **B1~B8** — 5뷰(낮은 창 1366×660 · 360×640 포함) · verify_v175 ③ · verify_v176 | crop · rows · stack · noremove · gap · noreveal · headonly · nosticky · narrowhead · solidhead · clearhead · tallboard |
| 6 기록실 상단 배경 | **H0** | norecords |
| 8 상세 팝업 — 카드 밖 아무 곳 = 닫힘 | gres_cards **G11** — 폰·PC | GRES 16 |
| 9 유저캐 포트레이트·배경 | gres_cards **K8** · merged_smoke **M7b** | GRES 17 · MERGED 4 · 5 |
| 10 메뉴 상단에 유저 스테이터스 | menu_hero **U1~U5** — 3뷰 × 5화면(+ 320×568 자리) · 상태 행렬 5종 · verify_layout · **test:usercss** | nous · uslow · ustitle · usfit · uscover · usstyle · usstate · usid · uspulse · usobs · usfloat · usclick · kids |
| 11 큰 판 없이 요소별로 | menu_hero **U6** — 계산값 + 화면 픽셀 | uspanel · usbare · usabove |

## 음성 대조(결함을 넣으면 운다)
전부 발화(exit 42) — **MENUHERO 41종** + GRES 3 + MERGED 2 + USERCSS 1.
- **상단 배경** box(H1) · img(H1) · gnb(H3) · tagline(H2) · kids(H2 자식) · fade(H4) · sidefade(H4 좌우 — pc 뷰) · norecords(H0) · chip(H5)
- **배너 화살표** circle · softshadow · nochev(A1)
- **라인업 보드** crop(B1) · rows(B2·B3) · stack(B4) · noremove(B5) · gap(B6) · noreveal · headonly(embed 뷰) · nosticky(B7) · narrowhead · solidhead · clearhead · tallboard(short-wide 뷰)(B8)
- **유저 스테이터스** nous · uslow · ustitle · usfit · usover · uscover(U1) · usstyle · usstate(U2) · usid(U3) · uspulse · usobs · usfloat(U4) · usclick(U5) · uspanel · usbare · usabove(U6)
- **GRES** 6(portraitSrc null → G9) · 16(팝업 클릭 삼킴 → G11) · 17(ucRole 고정 → K8) · **MERGED** 4(상단 비주얼 한 장) · 5(유저캐 투수 포트레이트) — 패치 c 뒤 발화 확인, 이후 해당 코드 불변
- **USERCSS** `python tools/gen_userstatus_css.py --selftest` — 로비 규칙을 메모리에서만 3가지로 바꿔 --check 가 우는지(값 변경 · 태그 규칙 변경 · 뒤 파일에 새 규칙)
- 대조는 한 뷰에서 울면 발화다 — `MENUHERO_VIEWS=phone-s` 로 그 뷰만 돌렸다(본 실행은 6뷰 전부).

## 게이트가 잡은 것
1. **게이트 1차 — F18(포수 글라이드)**: 알려진 간헐(d11). 서명 대조 → 엔진 무변경 확인 → play_feel 3회(25/0/1 · 21/0/5 · 23/0/3) → 게이트 재실행 통과. 제품은 고치지 않았다(전용 세션의 A/B 대상).
2. **본 실행이 잡은 제품 결함**: ⓐ 넓힌 U2(계산된 스타일 14 → 34종)가 ＋ 버튼의 cursor · 아이콘 max-width(태그만 쓴 로비 규칙 미이식)와 카드뽑기 배너의 text-align 상속을 잡았다. ⓑ menu_layout M4 가 상단 바 없는 화면에서 조용히 28건 사라진 것(→ M4n). ⓒ verify_v175 ③ 이 '구장 전체' 지시와 양립하지 않던 것(→ 인접으로 재조준).
3. **대조가 잡은 것**: ⓐ `chip` 대조가 openCol 의 무가드 `$('col-total')` 로 검증기를 쓰러뜨렸다(제품 가드 + 화면 진입 예외를 검사 실패로). ⓑ `nochev` 침묵 — ::before 는 display:none 이어도 width 계산값이 나온다. ⓒ `nous` 가 U4 스크롤 변형의 null 로 Traceback. ⓓ `usfit` 침묵 — 이름 칸 폭 하한은 칩을 밀지 않고 덮는다(→ 형제 겹침 검사 + usover).
4. **검토(Workflow 4회)가 잡은 것**: CONTINUATION g52~g68 — 아래 CHANGELOG '검토' 절.

## 실측 요약
- 상단 배경(scratch measure_us.py): 320 320×177 · 360 360×190 · 430 430×218 · 710 710×240 · 1248 880×252(기록실 1100×252) · 1366×660 880×210.
- 유저 스테이터스: 상단 배경 안 (8, 8) · 320 304×69 · 360 344×74 · 430 414×81 · 710 694×52 · 1248 864×52(기록실 1084×52). 로비 것은 304×83 · 344×84 · 414×91 · 694×62 · 1084×62(안쪽 여백 9·11 ↔ 4·6px 차이). 제목까지 50 · 53 · 65 · 98 · 109px, 칩까지 39~125px. 빡빡한 상태(대전권 3 · 999,999 · 칭호)에서도 320·360 폭에서 넘침 0(scratch measure_us320.py).
- (스테이터스를 넣기 전의 상단 배경: 360 360×144 · 430 430×172 · 710 710×240 · 1248 880×252.) top 0 · 좌우 0(넓은 화면은 본문 기둥 폭, 좌우 끝을 배경에 녹임). 이미지 2000×667 ×4 · 기록실 1672×941(로비 구장 그림).
- 라인업 보드: 구장 340×425(360) · 410×512(430) · 460×575(710·1248), 비율 0.800 = 1122/1402. 카드 폭 63 · 76 · 85px. 좌표(카드 중심 %): 외야수 50/13 · 내야수 30/38 · 선발 50/57 · 포수 50/84 · 지명타자 80/84 · 불펜 11/61 · 89/61.
- 덱 사용성(scratch measure_b7.py, 6뷰): 첫 화면에서 목록 첫 카드는 하단 내비보다 179px(360×800) · 164(430×932) · 427(710×800) · 405(1248×841) · 455(1366×660) · 319(360×640) 아래. 빈 칸 클릭 뒤 첫 카드 노출 143 · 186 · 86 · 77 · 77 · 105px(카드 높이 189 · 152 · 157 · 140 · 140 · 191). 맨 아래까지 내려도 보드 머리 y 0~50 · 저장 버튼 y 8~42. 머리 판: 붙기 전 rgba(0,0,0,0) · 붙은 뒤 rgb(8,27,59).
- 보드 크기: 340×425(360 폭) · 410×512(430) · 460×575(710×800 · 1248×841) · **415×518(1366×660 — 높이 제한)**. 머리가 맨 위에 붙은 위치에서 구장 y 56~574, 내비 584.
- 상세 팝업: 카드 그림 클릭 → 그대로 · 이름(카드 밖) 클릭 → 닫힘 · 어두운 바깥 클릭 → 닫힘 · '구단 소개' 버튼 → 구단 모달이 뜨고 상세는 유지.
- 유저캐: 방어력 40 vs 타자 21 → 투수 · 20 vs 29 → 타자 · 25 vs 25 → 타자. 포트레이트·배경 1122×1402(첨부 바이트 그대로).
- 병합본 60,840,152 B(v222 59,313,858 → +1.53MB: 유저캐 3장 0.74MB = base64 0.98MB · 기록실 상단 배경이 로비 구장 그림 0.37MB 를 한 번 더 인라인 = base64 0.50MB) · leftover 0.
(상세: CHANGELOG_v223.md ①~⑥)
