# QA REPORT v225

`npm test` — 59개 스크립트 호출(게이트 체인 전 단계) · 실패 0 · **GATE_EXIT=0** — v225 2026-10-14 14:04:55 시작 · 51분 51초. play feel 23 PASS/0 FAIL/3 SKIP · menu_hero 407항목 · gres_cards 198항목 · 로그 scratch gate_v225.log. 1차 실행에서 통과(재실행 없음).

## 사용자 지시 ↔ 검출기
| 지시 | 검출기 | 대조 |
|---|---|---|
| 9-1 선택한 포지션: 다른 색으로 빛나며 느릿하게 점멸 | menu_hero **B15** — 5뷰(계산값 + 멈춰 놓고 잰 화면 픽셀 + 모션 최소화) | nomarker · markercyan · markerstill · markerfast · markerfilled · markerflat · markerghost · activebox · activeempty |
| 9-2 모든 포지션 y + 3% | **B2** · **B3** · **B4** — 5뷰 | yold · rows · stack |
| 9-3 확인 창 없이 바로 제거 | **B5**(실제 마우스) · **B12** · **B17** · **B21**(연속 빼기) — 5뷰 | confirmback · noremove · noselect · staleremove · stayactive · firstwins |
| 9-4 제거 연출 30% 빠르게 | **B10**(길이 3종 + 다시 그리기까지 135~186ms) — 5뷰 | slowout · slowtimer · nofx · fxall |
| 9-5 필드 선수명 크게 | **B18** · B9 · **B16**(320) | namesmall · namebreak |
| 9-6 '라인업 보드' 글자 제거 · 저장 버튼 필드 안(폰) | **B8**(한 열 — 실제 마우스로 saveDeck 1회) · B5 · B7 | headback · saveout · savecover · savedead · savebar · savetwo · pitchonly |
| 9-7 덱 탭·1군 지정 줄 낮춤 | **B19** — 5뷰 | talltabs |
| 9-8 흰색 메뉴명 제거 | **H2** — 3뷰 × 5화면 | titleback · loosetext · noaria · tagline · kids |
| 9-9 메인의 스테이터스도 메뉴처럼 | **U2**(로비 = 메뉴 · 상태 행렬) · **U13**(로비 판 — 불투명 단색 · 틈의 화면 픽셀) · **U10**(좁은 폰 — 로비·메뉴) · verify_v171 · kv_sets C3 | usstyle · usstate · lbpanel · lbpseudo · lbglass · lbsoft · lbgrad · usfoldrank · uswidetixt · uswrap |
| 10 PC 2행 · 프로필 이미지 | **U7** · **U9** — 로비 + 5화면 × 3뷰 | usrowh · lbonerow · uswideav · ussmallav · usuneven |
| 10 아이콘 35px | **U7**(상자 35px · 비율 · 보이는 그림 칩 안) · U1 | usicon · usiconsquash · usiconoff |
| 12·13 PC 두 열 · 보드 크게 · 710×800 · 세트 효과 + 보유 카드 한 묶음 | **B6** · **B20** — 710 · 1248 · 1366×660(+ 창 높이 790 · 360 · 리사이즈 왕복) + verify_v175 ③ · verify_v176 ① | setapart · setbox · setseam · setleft · onecol · nopin · smallboard · nofitin · pinlow · gridnarrow |
| 13 PC 저장 버튼은 1군 지정 옆 | **B8**(두 열) · B19 | savepitch · savetwo · savedead · tallboard |
| 14 리더보드 뒤로가기 = 이전 메뉴 | **L1** — 3뷰(기록실·도감은 실제 마우스) | lbbackhome |
| 14 기록실 '내 순위' · 안내문 아래 | **R1** — 3뷰 | rankchip · rankname |
| 14 메인 아이콘명 '내 순위' | **A9** · verify_v170 ⑥ | qkname |
| 15 도감 2열 간격 균등(화면 기준) | gres_cards **G12**(뷰 4종 + 창 폭 훑기) · G6 | GRES 19 · 21 · 2 |
| 15 도감 3열 단계 | gres_cards **G5** · **G13**(창 폭 440 → 600 훑기) | GRES 20 · 4 |
| 15 모바일 가로 목록(터치·드래그 교체) | 검토만 — 구현·검출기 없음 | — |

## 음성 대조(결함을 넣으면 운다)
전부 발화(exit 42) — **MENUHERO 139종** + GRES 19 · 20 · 21 · 2 · 4 전부 발화(최종 트리 — G12 를 화면 기준으로 고친 뒤) + USERCSS 자가검사(게이트의 test:usercss).
- 최종 트리에서 하나씩 차례로 돌렸다(scratch run_controls_v225.py → _ctl_v225.txt). 대조는 한 뷰에서 울면 발화다 — `MENUHERO_VIEWS=<뷰>` 로 그 계약이 걸리는 뷰만 돌렸다(본 실행은 6뷰 전부).
- **상단 배경** box · img(H1) · gnb(H3) · tagline · kids · titleback · loosetext · noaria(H2) · fade · sidefade(H4 — pc) · norecords(H0) · chip(H5) · tallhero(H6) · maskearly(U12)
- **로비 배너·공지 · 이름** circle · softshadow · nochev · chevup(A1) · nopopup · nooutside · nomotion · idstyle · lbfilter(A2) · lbdblclose(A3) · lbreopen(A4) · lbdragclose(A5) · lbfar(A6) · lbswipe(A7) · lbgiftline · lbwrongmail(A8) · qkname(A9)
- **기록실 · 리더보드** rankchip · rankname(R1) · lbbackhome(L1)
- **유저 스테이터스** nous · uslow · usfit · usover · uscover(U1) · usstyle · usstate(U2) · usid(U3) · uspulse · usobs · usfloat(U4) · usclick(U5) · uspanel · usbare · usabove(U6) · usuneven · usplus · usicon · usiconsquash · usiconoff · usnum · uslongxp · usxpshort · usbigchip · usrowh(embed)(U7) · usplate(U8) · ussmallav · uswideav(U9) · usnogap · usrank · ustixt(phone-xs) · usfoldrank(phone-s)(U10) · uspluslift · usplusring(U11) · lbpanel · lbpseudo · lbglass · lbsoft · lbgrad · lbonerow(U13)
- **라인업 보드** crop(B1) · rows · yold(B2·B3) · stack(B4) · noremove · confirmback(B5) · gap · setabove(한 열) · setapart · setbox · setseam · setleft(두 열)(B6) · noreveal · pitchonly(B7) · headback · saveout · savecover · savedead · savebar · savetwo(한 열) · savepitch(두 열) · tallboard(embed 창 높이 560)(B8) · iconrect · iconshadow · iconsquash · iconflat · iconnoname(B9) · nofx · fxall · slowout · slowtimer(B10) · fxclip(B11) · staleremove(B12) · tabfx(B13) · framethin · framefloor · framestretch · framelopsided · frameghost · framecut · frameclip(B14) · activebox · activeempty · nomarker · markercyan · markerstill · markerfast · markerfilled · markerflat · markerghost(B15) · namebreak(B16 — phone-xs) · stayactive(B17) · namesmall(B18) · talltabs(B19) · onecol · nopin · smallboard(short-wide) · nofitin · gridnarrow(pc)(B20)

## 게이트가 잡은 것
1. **관련 검증기(게이트 전)** — ⓐ test:kvsets C3: 로비 스테이터스를 56px 로 낮추자 320×568 의 가로 퀵아이콘 줄이 26px 올라가 '자리가 모자라면 생략' 조건이 풀렸고, 투수 와인드업 세트의 얼굴이 아이콘 줄에 7px 걸린 것이 드러났다 → placeKeyVisual 보정(g94). ⓑ verify_v170 ⑥(퀵아이콘 이름) · verify_v171 ②(이름 두 줄) · verify_v175 ③ · verify_v176 ①(보드 머리 · 한 열 인접)은 새 지시가 대체한 계약이라 다시 겨눴다(지시 원문을 주석에 적었다).
2. **구현 중 실측이 잡은 것** — 두 열 격자의 행을 auto 로 두자 목록이 행 밖으로 넘치고 스페이서가 그 위에 겹쳤다(g86) · 좁은 오른쪽 묶음(710 임베드 270px)에서 보유 카드 제목이 정렬 버튼 밑으로 잘렸다(g89) · 아이콘 상자 35px 가 '내용이 상자 안' 검사에 걸려 보이는 그림으로 재게 했다(g88).
3. **검토(Workflow — 5 렌즈 × (찾기 + 반증), 10 에이전트 · 읽기 전용)** — 확인 9 · 기각 4.
   제품: 도감 간격을 화면이 아니라 그리드 안에서 나눔(g90) · 연속 빼기에서 먼저 누른 칸이 고르는 칸으로 남음(g91) · 빼는 연출이 걸린 채 덱 탭을 바꾸면 새 카드가 한동안 안 보임(g92 — v224 에서 물려받은 것) · 아주 낮은 창에서 sticky 보드의 아래 칸이 내비 밑에 갇힘(g93).
   검출기: 격자가 아닐 때 쓰러지는 B20 · 색종이 층 위에서 시차를 두고 찍는 U13 · 늘 참인 조항 둘(U10 '한 줄' · B5 '빈 칸을 누르면 활성')(g95).
   기각·유지: 기록실 상세 복원(지시 범위 밖) · 아이콘 원본 해상도(지시 그대로 — 보고에 적음) · 360 폰의 등수 배지(실측 뒤 유지, g96).
4. **대조가 드러낸 것** — 빼기 타이머의 창을 135~176ms 로 잡았더니 실제 표본이 156~166ms 였다(여유 10ms). 190ms 타이머는 190 보다 일찍 울릴 수 없으므로 창을 135~186ms 로 넓혔다(대조 slowtimer 의 표본 200~210ms 는 그대로 밖). slowtimer 는 B21 도 같이 울린다(대조가 쓰는 옛 removeFromDeck 이 연속 빼기 고침 이전의 것이라 — 의도한 조항 B10 은 따로 운다).

## 실측 요약
- 유저 스테이터스(scratch shot_v225.py · probe_v225.py): 로비·메뉴 모두 56px. 아바타 40×40 · 칩 116×26 두 줄(틈 4) · 아이콘 상자 51.5×35(대전권) / 52.1×35(포인트) — 보이는 그림은 칩 위 2.7~21.7px · 0.4~25.6px(칩 26px 안), 숫자 왼끝 39px 앞에서 끝난다(37.7 · 33.9px).
  좁은 폰(긴 닉네임 8자 + 카운트다운 + 등수): 닉네임 폭 360 77.2px(등수 보임) · 320 77.7px(등수·카운트다운 접힘) · 390 84px.
- 덱(한 열 — 360×800): 구장 340×425 · 칸 y 14/37/60/83% · 저장 버튼 61.5×34(구장 오른쪽 위 8px) · 탭 줄 32px · 필드 선수명 10.69px(6자 한 낱말 6.58px).
- 덱(두 열 — scratch shot_v225c.py): 1248×841 보드 450.6×563(포수 칸 아래 끝 747.6 ≤ 내비 765) + 묶음 395.4 / 1366×660 400×500(붙으면 8~508 ≤ 584) + 446 / 710×800 406×507(포수 칸 687.6 ≤ 730) + 270 / 1920×1080 460×575 + 386.
  세트 효과 105px 가 보유 카드 상자의 윗부분(이음매 틈 0 · 바탕 rgb(16,47,102) → 목록 그라데이션의 시작색). 보유 카드가 4장뿐이어도 틈이 벌어지지 않는다(4행이 늘어난다).
- 빼기: 누른 그 자리에서 dfx-out .146s → 146ms 뒤 dfx-empty .2s · poolBack .323s.
- 리더보드 뒤로가기: 기록실 · 로비 · 도감 · 덱 · 굿즈샵 · 카드 뽑기 · 미션 · 우편함 8곳에서 들어가 ◀ → 그 화면(scratch shot_v225c.py).
- 도감(gres_cards G12 · G13 — 화면 기준): 320~382px 2열(10 | 10 | 10) · 390px 12.7 ×3 · 412px 20 ×3 · 430px 26 ×3 · 479px 42.3 ×3 · 480~599px 3열(599px 17.8 ×4) · 600px 4열 · 710px 5열.
- 병합본 60,918,694 B(v224 60,882,549 → +36.1KB — 새 에셋 없음, CSS·JS·HTML 만) · leftover 0.
(상세: CHANGELOG_v225.md ①~⑬)
