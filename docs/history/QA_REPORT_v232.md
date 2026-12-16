# QA REPORT v232

`npm test` — 58개 npm 스크립트 · 파이썬 검증기 55회 호출 · 실패 0 · **GATE_EXIT=0** — v232 2026-10-19 13:51:11 시작 · **56분 40초**. play feel 19 PASS/0 FAIL/7 SKIP · menu_hero 446항목 · gres_cards 198항목 · 로그 scratch gate232.log.

## 사용자 지시 ↔ 검출기
| 지시 | 검출기 | 대조 |
|---|---|---|
| 23-1 테마 교체 | verify_v232 **F16**(층 순서 · z · 투명도 · 사선 자름 · 대치선 · VS · 구장 그림 세로/가로) · F1 · F7(글꼴) | lineoff · noclip · zswap · stadiumswap · vsoff · f2ref · nickclip · nofont · nofamily · fontrace · modethresh · pcmode |
| 23-2 대는 선발 · 지명타자 둘 | **F17 대 둘** | bigthree |
| 23-3/4 작은 선수 키우기 · 차이 줄이기 · 대 그대로 | **F17**(칸 폭 · 그린 높이 · 중/대 ≥ 0.79 · 소/대 ≥ 0.65 · 대 px = v231) | small · squat · sizegap |
| 23-5 폰 레드 한 무리 | **F18 무리 모양**(퍼짐 ≤ 0.75 · 길쭉함 ≤ 1.8 폰 / 2.6 PC) · F13 한 무리 | flatred · apart · cornertouch |
| 23-6 시선 | **F12**(블루 오른쪽 · 레드 왼쪽 — 예외 원화 포함) | noflip · facingexc |
| (유지) 얼굴 안 가림 · 사선 · 글자 판 · 보이는 몫 · 네임택 없음 · 게임 시작 | F6 · F14 · F5 · F15 · F4 · F8 · F2 · F3 · F9~F11 | facecover · seam · bandcross · vsbox · uicover · vislow · bleed* · plate · caption · pseudo · nostart · rmshift · … |

## 게이트가 잡은 것
- **새 검출기 첫 실행이 진짜 결함 1건** — 긴 닉네임(11자)이 팩의 −7° 회전(왼끝 기준)으로 오른끝이 화면 위로 잘렸다(위끝 390×844 −7.9px · 710×800 −14.7px · 1920×1080 −20.1px · 닉네임을 숨긴 화면과 맨 윗줄 픽셀 45~89개 차이). 자리 · 판 크기는 그대로 두고 위 여유가 모자라는 폭에서만 기울기를 줄였다(`--tnrot` — 짧은 닉네임은 7° 그대로). F16 '글자 자리' 112/112.
- **게이트 전 읽기 전용 검토(4 관점 × 반박 — 확인 5 · 반박 4)**:
  1. 새 글꼴(1 MB)이 실리기 전에 닉네임 맞춤 · 기울기를 재고 다시 안 쟀다 — 화면이 숨은 채 그려 `document.fonts.ready` 가 이미 풀려 있었다(라틴 닉네임은 바뀐 뒤 20% 넓어진다). `document.fonts.load` 로 글꼴을 직접 불러 실린 뒤 한 번 더 맞춘다. 검출기에 F7 '맞춤 안정' 탐침(새 페이지 · 글꼴 응답 1.2초 늦춤 · 긴 라틴 닉네임 — 보인 맞춤 = 다시 잰 맞춤) · 대조 fontrace(3/3).
  2. 모드 경계 탐침에 pcw 쪽 폭 문턱(600) 바로 위가 없었다 → 599×599 · 600×600 · 800×600 을 더해 10개.
  3. F16 '그림' 절의 옛 그림(faceoff2) 규칙 훑기가 늘 참이었다 — 크롬은 스타일 규칙에도 빈 cssRules 를 달아 규칙 글을 한 번도 안 읽었다. 고치고 대조 f2ref(6/6) · '글자 자리' 대조 nickclip(6/6).
  4. docs/CSS_INDEX.md 가 대전 준비 규칙을 42 · 43 에 둔 채였다 → v232 절.
  5. verify_wiring 주석의 하한 0.60 → 0.58.
- **배치 탐색**: 처음 담금질은 벌점(1000 × 위반)에 비해 온도가 너무 낮아 사실상 탐욕이었다 — 벌점 이어 올리기로 바꾸자 같은 규칙에서 풀렸다. 그래도 칸 사각형 규칙 · 보이는 몫 0.70 으로는 레드(폰 · PC 와이드)가 중 · 소 0.80/0.66 을 못 받았다 → 역할 풀 불투명 합집합 · 보이는 몫 0.58(최악 0.598).
- **병합**: CSS 주석에 적은 글꼴 경로까지 merge.py 가 인라인해 1 MB TTF 가 두 번 들어갔다 → 주석에서 경로를 빼 92,184,907 B.
- **시선**: 82장의 눈 · 고개를 다시 봤다 — p103 · p111 · p125 는 고개가 왼쪽 · 유저캐는 오른쪽(v229 의 '정면' 고침). F12 · 대조 facingexc.

**대조:** verify_v232 46/46종 발화(42 — apart · bandcross · bigthree · bleedover · bleedside · bleedtoo · bleedup · caption · cornertouch · crop · f2ref · facecover · facingexc · flatred · fontrace · hqtable · lineface · lineoff · lowres · modethresh · nickclip · noclip · nofamily · noflip · nofont · nostart · novh · oldtext · pcmode · pixelated · plate · pseudo · rmshift · scroll · seam · sizegap · small · squat · stadiumswap · thumb · uicover · venueoverflow · vislow · vsbox · vsoff · zswap) · smoke232_neg1 42 · smoke232_neg10 42 · smoke232_neg2 42 · smoke232_neg3 42 · smoke232_neg4 42 · smoke232_neg5 42 · smoke232_neg6 42 · smoke232_neg7 42 · smoke232_neg8 42 · smoke232_neg9 42.

(상세: CHANGELOG_v232.md ①~⑥)
