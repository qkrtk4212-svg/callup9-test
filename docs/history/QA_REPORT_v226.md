# QA REPORT v226

`npm test` — 59개 스크립트 호출(게이트 체인 전 단계) · 실패 0 · **GATE_EXIT=0** — v226 2026-10-14 18:51:43 시작 · 52분 57초(재실행 — 1차 18:36 는 F18 간헐로 멈춤, 아래 '게이트가 잡은 것' 5). play feel 22 PASS/0 FAIL/4 SKIP · menu_hero 414항목 · gres_cards 198항목 · 로그 scratch gate226b.log.

## 사용자 지시 ↔ 검출기
| 지시 | 검출기 | 대조 |
|---|---|---|
| 16-1 PC 덱: 보유 카드 안에서만 스크롤 | menu_hero **B20**(실제 마우스 휠 — 목록만 · 끝까지 굴린 뒤에도 페이지 0 · 페이지 넘침 · 창 높이 790 · 리사이즈 왕복) · **B6**(이음매 0) — 1248×841 · 710×800 · 1366×660 · verify_v175 ③ · verify_v176 ② | pagescroll · nocontain · nowheelguard · setcollapse · onecol · smallboard · nofitin · gridnarrow · trayleak |
| 16-2 폰 저장 버튼 재디자인 | **B8**(남색 판 · 금색 체크 · 30px · 구장 안 · 실제 마우스) · **B23**(저장됨 → 저장 → 저장됨) — 5뷰 | savegold · savepill · nodirty · dirtyall · savefailok · barshift · saveout · savecover · savedead · savebar · savetwo |
| 16-3 폰 가로 목록 + 터치·드래그 교체 | **B22**(자리 · 내용 = 아래 목록 · 실제 마우스로 누르기 · 위로 끌어 놓기 · 다른 종류 칸 · 옆으로 끌기 · 닫기) · **B7** — 360×800 · 360×640 | notray · notrayreveal · traytype · notap · nodrag · dropany · trayfar · traytapup · noedgescroll · traymenu · keyfocus · noglow · sidegrab · trayoldslot |
| 17-1 가로 목록의 정렬·구단 선택(공간은 작게) | **B22**(머리 줄 한 줄 ≤ 32px · 상자 26~30 × ≤ 96 · 실제 select → 아래 목록도 같은 값) | traynoctl · traytallctl · traysortdead |
| 17-2 이름 가로 한 줄 | **B22**(카드 아래 · 한 줄 · ≥ 8px · 잘리지 않음) | traynamewrap |

## 음성 대조(결함을 넣으면 운다)
덱 블록에 걸리는 대조 **89/89종 전부 발화(exit 42)** — 16·17차 새 대조 30종 포함. 나머지 75종(상단 배경·로비 배너·스테이터스·기록실 — 이번에 바뀌지 않은 블록과 화면)은 v225 납품 때 전부 발화(139/139)한 그대로다(이번에 다시 돌리지 않았다).
- 최종 트리에서 하나씩 차례로 돌렸다(scratch run_controls_v226.py → _ctl_v226_deck.txt). 대조는 한 뷰에서 울면 발화다 — `MENUHERO_VIEWS=<뷰>` 로 그 계약이 걸리는 뷰만.
- **PC 보유 카드 안쪽 스크롤(B20)** pagescroll · trayleak · smallboard · setcollapse · nofitin · gridnarrow(pc) · nocontain · nowheelguard · onecol(short-wide)
- **저장 버튼(B8 · B23)** savegold · savepill · nodirty · dirtyall · savefailok(phone-short) · barshift(pc) · saveout · savecover · savedead · savebar · savetwo · headback · savepitch
- **가로 목록(B7 · B17 · B22)** notray · notrayreveal · traytype · notap · nodrag · dropany · trayfar · traynoctl · traytallctl · traysortdead · traynamewrap · traytapup · noedgescroll · traymenu · keyfocus · noglow · sidegrab · trayoldslot
- **그 밖의 덱(v225 계약)** crop · rows · yold · stack · noremove · confirmback · noselect · gap · setabove · setapart · setbox · setseam · setleft · iconrect · iconshadow · iconsquash · iconflat · iconnoname · nofx · fxall · slowout · slowtimer · fxclip · staleremove · tabfx · fxleft · framethin · framefloor · framestretch · framelopsided · frameghost · framecut · frameclip · activebox · activeempty · nomarker · markercyan · markerstill · markerfast · markerfilled · markerflat · markerghost · namesmall · talltabs · namebreak · tallboard · usrowh · firstwins · stayactive(두 열 뷰로 옮김 — '게이트가 잡은 것' 4)

## 게이트가 잡은 것
1. **관련 검증기(게이트 전)** — menu_hero B6 · B20 이 1366×660 에서 두 열 격자의 세트 효과·목록 사이 23px 틈과 내비 밑으로 15px 밀린 목록을 잡았다(보드가 걸친 행들에 남는 높이가 나뉘어 들어갔다 → 4행 minmax(max-content, 1fr), g98). verify_v175 ③ · verify_v176 ② 는 16-1 이 뒤집은 '중첩 스크롤 제거' 계약을 두 열에서 '보유 카드 안쪽 스크롤'로 다시 겨눴다(지시 원문을 주석에).
2. **구현 중 실측이 잡은 것** — 금색 .btn.b-gold(!important)가 남색 재디자인을 이김(g99) · 카드 그림의 브라우저 '그림 끌기'가 포인터를 취소(g100) · PC 에 구장 안 저장 버튼이 다시 보임(g101) · 64px 카드 이름이 글자마다 줄바꿈(g102).
3. **검토(Workflow — 5 렌즈 × (찾기 + 반증), 10 에이전트 · 읽기 전용)** — 27건 중 확인 21(중복 2) · 기각 6.
   제품 13: 넘어가던 목록을 멈춘 누름이 카드를 넣음(g103) · 낮은 폰에서 외야수 칸에 못 끌어 놓음(g104) · 채워진 칸 누름 뒤 146ms 동안 앞 칸의 목록(g105) · 1366×660 에서 목록 제목·칩 위 휠이 페이지를 움직임(g106) · 낮은 창에서 세트 효과 0(g107) · 뜨는 연출 중 측정 1px(g108) · 저장 상태가 덱 전체 비교(g109) · 저장 버튼 모서리·글자 그림자(g110) · 쓰기 실패에도 '저장됨'(g111) · 탭 줄 저장 버튼 폭 변화(g112) · 길게 누르면 그림 메뉴(g113) · 아주 좁은 폰 머리 줄(g114) · Enter 뒤 초점 잃음(g115).
   검출기 6: B20 시안 문구(1366×660 은 320px — 사실대로) · notray 대조가 죽어 있음 · B7 이 빈 칸 누름을 못 잼 · B23 '빛난다' 무측정 · B22 옆으로 끌기 늘 참 · B22 빛을 클래스로만(g116~g121). 기각 6(g122).
4. **대조가 드러낸 것** — firstwins · stayactive 는 폰 뷰에서 침묵했다: v226 의 칸 처리기가 뺀 칸을 스스로 고르므로(g105) removeFromDeck 을 옛 것으로 바꿔도 폰에서는 결과가 같다 — 두 열 뷰(embed · pc · short-wide)에서는 B17 · B21 로 운다 → 두 열 뷰로 옮겼고, 폰 쪽 B17 은 새 대조 trayoldslot 이 지킨다. nocontain 은 새 휠 지킴이가 끝에서의 번짐도 막아 침묵 → '목록 위 휠만 지킴이를 건너뛰는' 주입으로 다시 정의(42).
5. **게이트** — 1차(18:36)는 test:feel F18(포수 글라이드 1건 — 1,433ms · 9.2 m · 6.4 m/s, 알려진 서명 1,411~1,417ms · 9.2 m · 6.5)에서 멈췄다. 엔진 파일 무변경(최종 수정 10-12 이전) · play_feel 3회 모두 F18 표본 없음(24 PASS) → 절차대로 게이트를 **한 번** 다시 돌려 통과(18:51 → 19:44). 1차는 89개 대조 배치 바로 뒤에 돌렸다(v220 기록과 같은 조건 — 긴 브라우저 작업 직후).
6. **규칙 위반 1건(내 실수)** — 검토 결과를 받고 대조 배치가 도는 동안 src/03-ui.js 를 고치기 시작했다(브라우저 검증 중 소스 수정 금지). 알아챈 즉시 배치를 멈추고 그 결과(새 대조 6개)는 버렸으며, 고친 뒤 대조 89개를 처음부터 다시 돌렸다.

## 실측 요약
- 덱 두 열(scratch probe_rows.py · shot_v225f.py): 1248×841 보드 414.5 · 넘침 0 / 1366×660 320 · 넘침 47(관중석) · 목록 아래 576 ≤ 내비 584 / 710×800 395 · 넘침 1 / 1920×1080 460 · 넘침 0. 세트 효과·목록 이음매 0. 실제 휠 240px → 그리드만 240 · 페이지 0, 끝까지 + 한 번 더 → 페이지 0.
  창 높이 560 이하(1366×560 · 710×560 · 800×480)에서는 하한 보드 때문에 페이지가 141~215px 스크롤한다(목록 위 휠은 목록만).
- 폰 저장 버튼: 30px · 남색 판 · 금색 체크. 들어오면 '저장됨', 칸을 빼면 '저장'(금색 테두리 + 빛), saveDeck 뒤 '저장됨'. PC 탭 줄의 버튼도 같은 글자.
- 가로 목록(scratch shot_v226a.py): 360×800 보드 아래 8px · 340×151 · 머리 줄 28px(320×568 에서도 한 줄: 제목 32 · 상자 146 · ✕ 28px) · 카드 64×80 · 이름 11px 한 줄(카드 아래, 높이 14) · 정렬 '공격력순' → 아래 목록도 · 구단 '제구' → 3장(아래 목록과 같다).
- 병합본 60,952,836 B(v225 60,918,694 → +34.1KB — 새 에셋 없음, CSS·JS·HTML 만) · leftover 0.
(상세: CHANGELOG_v226.md ①~⑥)
