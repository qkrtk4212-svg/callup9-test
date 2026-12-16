# QA REPORT v224

`npm test` — 59개 스크립트 호출(게이트 체인 전 단계) · 실패 0 · **GATE_EXIT=0** — v224 2026-10-14 01:04:50 시작 · 50분 19초. play feel 22 PASS/0 FAIL/4 SKIP · menu_hero 368항목 · 마지막 스크립트 67항목 전부 통과 · 로그 scratch gate_v224.log. 1차 실행(00:49 시작)은 test:feel 에서 멈췄다 — **F15** 1건 {t 121091 · 타자 '청량의 사나이' · 터치 뒤 918ms · 홈에서 4.6m}(120초 표본의 끝자락) · **F18** 1건 {1434ms · 9.2m · 6.4m/s} — 알려진 간헐 서명(v223 의 F18 {1401·1416ms · 9.2m · 6.5~6.6m/s}와 같다)이고 엔진 소스(04-engine 10-12 · 05-playback 10-02 · 06-render 10-02)는 v224 에서 손대지 않았다. play_feel 단독 3회 0 FAIL(23/0/3 · 23/0/3 · 24/0/2)을 확인한 뒤 1회 재실행했다(재롤이 아니라 A/B — 기록). 1차 로그 scratch gate_v224_run1.log. 게이트가 본 병합본과 납품본은 같은 바이트다(재빌드해도 sha256 38d4fda9… 동일).

## 사용자 지시 ↔ 검출기
| 지시 | 검출기 | 대조 |
|---|---|---|
| 1 필드 위 정방형 카드 · 바깥 띠/그림자 없음 · (7차) 테두리·배경·이펙트 유지 · 이름은 카드 안 | menu_hero **B9** — 5뷰 | iconrect · iconshadow · iconsquash · iconflat · iconnoname |
| 2·3 가운데 일직선 · (7차) 불펜 1·2 = 선발 좌우 · 지명타자 = 포수 오른쪽(= 불펜 2 의 x) | **B2** · **B3** · **B4** — 5뷰 | rows · stack |
| 4 프로필 묶음 판 · 같은 높이 · 승점 그래프 | **U6** · **U7** · **U8** — 3뷰 × 5화면 | usuneven · usrowh · uslongxp · usxpmin · usplate · uspanel · usbare |
| 5 칩 축소 · 아이콘 2배 · ＋ 안쪽 끝 · 숫자 | **U7** · **U11** · **U1**(넘침 — 320 빡빡 상태) · **U10**(좁은 폰의 이름 자리) | usbigchip · usicon · usplus · uspluslift · usplusring · usfit · usover · usnogap · usrank · ustixt |
| 6 상단 30% 단축 | **H6** — 3뷰 × 5화면 + 320 · **U12** | tallhero · maskearly |
| 7 세트 효과는 보드 아래 | **B5** · **B6** · verify_v176 ① · verify_v175 ③ | setabove · gap |
| 8 넣고 빼는 연출 | **B10** · **B11** · **B12** · **B13** — 5뷰 | nofx · fxall · fxclip · staleremove · tabfx |
| 9 배너 버튼 가운데 · 공지 팝업 · 모션 · 바깥 클릭 | **A1** · **A2** · **A3~A8** — 3뷰(실제 마우스) | chevup · nopopup · nooutside · nomotion · idstyle · lbfilter · lbdblclose · lbreopen · lbdragclose · lbfar · lbswipe · lbgiftline · lbwrongmail |
| (7차) 카드 이름 굵기 | gres_cards **K9** · menu_hero B9 | GRES 18 |
| (7차) 도감 제목 | menu_hero **H2** | tagline · kids |
| (8차) 선발의 옥색 사각형 제거 | menu_hero **B15** · **B17** — 5뷰 | activebox · activering · activeempty · stayactive |
| (8차) 정방형 카드의 테두리 50% 굵게 | menu_hero **B14**(5뷰 · 링 깊이는 360 폭 2뷰의 DPR 3 화면) · B9 · **B16**(320) | framethin · framefloor · framestretch · framelopsided · frameghost · framecut · frameclip · iconsquash · namebreak |

## 음성 대조(결함을 넣으면 운다)
전부 발화(exit 42) — **MENUHERO 92종** + GRES 18 + USERCSS 자가검사.
- 1차(7차 정정까지의 트리): 80/80 발화 + GRES 18(K9 이름 굵기) + USERCSS — scratch _ctl_v224_round7.txt
- 2차(8차 최종 트리): 덱 블록 대조 전부 + 새 대조 + 다른 블록 표본 6종 = 41/41 발화 — scratch _ctl_v224_round8b.txt. 8차의 변경은 덱 보드의 CSS(37-v224 ①) · removeFromDeck · menu_hero 의 덱 블록뿐이라 로비·스테이터스 대조는 표본(box · lbfilter · usplate · usrank · ustixt · maskearly)만 다시 돌렸다(주입 함수 css() 를 고쳤으므로).
- **상단 배경** box · img(H1) · gnb(H3) · tagline · kids(H2) · fade · sidefade(H4 — pc 뷰) · norecords(H0) · chip(H5) · tallhero(H6) · maskearly(U12)
- **배너·공지 팝업** circle · softshadow · nochev · chevup(A1) · nopopup · nooutside · nomotion · idstyle · lbfilter(A2) · lbdblclose(A3) · lbreopen(A4) · lbdragclose(A5) · lbfar(A6) · lbswipe(A7) · lbgiftline · lbwrongmail(A8)
- **라인업 보드** crop(B1) · rows(B2·B3) · stack(B4) · noremove(B5) · gap · setabove(B6) · noreveal · headonly(embed 뷰) · nosticky(B7) · narrowhead · solidhead · clearhead · tallboard(short-wide 뷰)(B8) · iconrect · iconshadow · iconsquash · iconflat · iconnoname(B9) · nofx · fxall(B10) · fxclip(B11) · staleremove(B12) · tabfx(B13) · framethin · framefloor · framestretch · framelopsided(short-wide 뷰) · frameghost · framecut · frameclip(B14) · activebox · activering · activeempty(B15) · namebreak(B16 — phone-xs 뷰) · stayactive(B17)
- **유저 스테이터스** nous · uslow · ustitle · usfit · usover · uscover(U1) · usstyle · usstate(U2) · usid(U3) · uspulse · usobs · usfloat(U4) · usclick(U5) · uspanel · usbare · usabove(U6) · usuneven · usplus · usicon · uslongxp · usbigchip · usxpmin(embed 뷰) · usrowh(embed 뷰)(U7) · usplate(U8) · ussmallav(U9) · usnogap · usrank · ustixt(phone-xs 뷰)(U10) · uspluslift · usplusring(U11)
- 대조는 한 뷰에서 울면 발화다 — `MENUHERO_VIEWS=<뷰>` 로 그 뷰만 돌렸다(본 실행은 6뷰 전부). 대조는 하나씩 차례로 돌렸다. ⚠ 8차 1차 배치(scratch _ctl_v224_round8.txt)는 도는 중에 스크린샷 스크립트를 한 번 겹쳐 돌려 버려 그 결과는 쓰지 않았다(그 뒤 제품도 바뀌었다) — 위 2차가 최종 트리에서 다시 돌린 것이다.

## 게이트가 잡은 것
1. **관련 검증기(게이트 전)** — test:layout 이 600 이상 메뉴의 아바타(검토 뒤 28×22 로 고친 것)를 t768 에서 '터치 타깃 과소'로 잡았다: 화면 진입 260ms 뒤에 재는데 820px 미만은 진입 애니메이션(scale .996)이 아직 돌아 27.99px. → 30×22(g75).
2. **새 검출기가 첫 실행에서 잡은 제품 결함** — ⓐ B14: 테두리 1.5배의 첫 구현이 1.43배(테두리 폭이 정수 px 로 내림) ⓑ 그 '수정'(길이로 줌)이 계산값만 고치고 화면은 그대로였다 — 검토가 스크린샷의 조각 길이를 재서 잡았고 픽셀 대조(scratch probe_biw.py)로 확인(g82) ⓒ 8차 뒤 스크린샷: 320 폰에서 6자 낱말 이름이 쪼개짐 → B9 '낱말을 쪼개지 않는다' + B16(g85).
3. **검토(Workflow 2회 — 6·7차 구현 4 렌즈 16 에이전트 / 8차 변경 3 렌즈 6 에이전트, 읽기 전용 + 반증)** — 확인 18 · 미검증 10 · 기각 4. 제품: 연출 클래스 이름 충돌로 칸이 잘림(g72) · 빼기의 지연된 상태 변경이 다른 덱·새 카드를 지움(g73) · 좁은 폰의 닉네임(g76) · 지어낸 선물 안내 문장(g77) · 팝업 더블클릭/글자 끌기/벗어나 떼기(g78) · 배너 밝기 특이도(g79) · 컨테이너 단위 없는 브라우저에서 프레임 소실(g83) · 고르는 칸이 안 보이는 부작용(g84). 검출기: 죽은 대조 rows · 구조상 늘 참인 U7 · 한 배너만 보던 A2 · 계산값만 읽던 B14 · 픽셀 조항에 대조가 없던 B15(g81 · g85).
4. **대조가 드러낸 것** — framesnap 은 숫자만 바꾸고 픽셀은 그대로였다(증명 0 → framefloor 로 교체) · framelopsided 는 의도한 조항이 아니라 배율 조항에서 울었다(→ 좌우만, 링 깊이 조항이 없는 뷰에서).

## 실측 요약
- 상단 배경(scratch shot_v224.py): 320 320×124.8 · 360 360×132.4 · 710 710×168 · 1248 880×176.6 — v223(177 · 190 · 240 · 252)의 70%. 마스크 멈춤 70%: 스테이터스 아래 온전한 그림 320 23px · 360 29px · 710 84px.
- 유저 스테이터스: 360 344×56 — 프로필 판(아바타 칸 48 + 이름 칸 118.6) 높이 56 = 칩들의 위·아래 끝(26 + 4 + 26). 칩 121×26(로비 132×30.4) · 아이콘 34×23(로비 17) · ＋ 30×24(칩 안, 오른쪽 끝) · 숫자 13px(로비 14) · 승점 그래프 64px(로비 105).
  710/1248: 한 줄 26px — 프로필 판 276.5×26 · 칩 105/121×26 · 아바타 30×22 · 승점 그래프 96px.
  좁은 폰(긴 닉네임 8자 + 대전권 3): 닉네임 폭 320 61.7px · 340 81.7px · 360 74px(등수 접힘) — 묶음 사이 틈 8px.
- 라인업 보드: 카드 62.9²(360) · 55.5²(320) · 85.1²(710·1248). box-shadow none · 바탕 투명 · 카드 테두리 0 · 등급 프레임 9조각 1.5배(120px 조각 · 폭 calc(22.5% + .5px) → 그려지는 폭 14px @62.9(1.484배) · 12px @55.5(1.441배) · 19px @85.1(1.489배) · 15px @65.7(375 폰, 1.522배) — 픽셀 대조 scratch probe_biw3.py · DPR 3 링 깊이 중앙값 .056 ~ .058) · 이름 카드 안(700 · 낱말 안 쪼갬) · 활성 칸 외곽선 없음 · 뺀 칸 = 고르는 칸. 좌표(카드 중심 %): 외야수 50/11 · 내야수 50/34 · 선발 50/57 · 포수 50/80 · 불펜 24/57 · 76/57 · 지명타자 76/80.
- 로비 배너: 꺾쇠 중심 − 배너 중심 = 0px(v223: −7.75px). 오버 scale 1.035 · 밝기 1.08 / 누름 .975 · .94 / 넘기는 중 1. 공지 팝업 360 324×342 · 710 420×371. 본문 = 우편함 피드의 그 글(줄 단위).
- 병합본 60,882,549 B(v223 60,840,152 → +42.4KB — 새 에셋 없음, CSS·JS 만) · leftover 0.
(상세: CHANGELOG_v224.md ①~⑦)
