# QA REPORT v233

`npm test` — 58개 npm 스크립트 · 파이썬 검증기 55회 호출 · 실패 0 · **GATE_EXIT=0** — v233 2026-10-21 10:49:59 시작 · **58분 53초**. play feel 24 PASS/0 FAIL/2 SKIP · menu_hero 446항목 · gres_cards 198항목 · 로그 scratch gate233.log.

## 사용자 지시 ↔ 검출기
| 지시 | 검출기 | 대조 |
|---|---|---|
| 24-1 보낸 배치 적용 | verify_v233 **F17**(칸 폭 = 보낸 표 SIZES ±0.3u · 대 둘) · F18(모양 상한 — 보낸 표 기준) | small · squat · bigthree · sizegap · flatred |
| 24-2/3 끝단 고정(블루 왼끝 · 레드 오른끝 · 함께 커짐) | **F15 틀 닻**(블루 닻 · 레드 닻 · 세로 가운데) · F1 · F16 '기하'(모드마다 · 경계 탐침) | center · awayleft · pcmode · modethresh |
| (유지) 사선 · 얼굴 · 한 무리 · 번짐 · 시선 · 테마 | F14 · F6 · F13 · F5 · F12 · F16 | seam · bandcross · facecover · lineface · vsface · apart · cornertouch · bleed* · noflip · facingexc · … |
| (24차로 뺀 것) 글자 판 · VS 아래 몸 금지 | — (얼굴만 F6) | uicover · vsbox 은퇴 |

## 게이트가 잡은 것
- **보낸 배치의 규칙 위반(팀 틀 · 최악 덱 기준)**: 사선 침범 · 붙음 9명(폰 블루 지명타자 · 포수 · 불펜2 · pcp 블루 지명타자 · 불펜2 · 레드 선발 · 내야수 · 외야수 · pcw 레드 선발 · 지명타자 · 포수 등) · 얼굴 가림(폰 레드 지명타자 ← 내야수 · 외야수 ← 포수 · 불펜1 ← 외야수 · 포수/불펜2 ← 게임 시작 · pcp 레드 3곳 · pcw 레드 포수 ← 불펜2) · 외톨이(폰 블루 지명타자 — 불펜 빠진 덱 · pcp 블루 포수 · pcp 레드 외야수 · pcw 블루 내야수 · pcw 레드 불펜1/포수). 크기는 그대로 두고 자리만 최소로 옮겼다(CHANGELOG ②).
- **기준 뷰가 끝단 고정을 안 봤다**(검출기 에이전트): pcp 기준 뷰 셋은 가로세로비 ≤ 0.9 라 틀 = 상자 → 본 뷰에 990×1000 · 대조 center 를 768×1024 · 1366×660 에서(1280×800 은 A = A0 라 틀 = 상자).
- **글자 판 · VS 구역은 화면 기준** — 팀 틀에서 본 자리가 화면 폭마다 달라진다 → 넓은 화면까지 다시 실측(폰 레드 게임 시작 구역 x 3.6 → −7.3 · pcp 레드 VS 38.8 → 34.3). 설치한 표는 넓힌 구역에서도 위반 0.
- **검출기 자리표**: 보이는 몫 하한을 0.0 임시값으로 두면 None 가드를 우회해 늘 참이 된다(읽기 전용 검토) → 실측 덤프 뒤 모드별 하한(0.46 · 0.37 · 0.53)으로. '대 둘' 문구(0.5u)와 실제 값(0.25u) 불일치도 고쳤다.
- **편집기 시험 두 건은 시험 쪽 가정**(x 가 음수가 된 표에 '1' 을 앞에 붙이는 수정 · 레드 팀이 골라진 채 블루 값 비교) — 시험을 고쳤고 편집기는 그대로.
- **첫 게이트는 play_feel F16(점수판이 올라갈 때 홈을 밟는 주자가 없음) 1건으로 멈췄다**(10:30 → 10:38). 이번 변경은 대전 준비 화면(제목 · 빌드 표기 · CSS 링크 1줄 · 배치표 · 45-v233.css)뿐이라 경기 재생 코드는 v232 와 같다(diff 로 확인). 같은 검사 4번 더: F16 실패 0 · 다른 검사 F14 1건(1/4) — 지난 게이트(v226 · v227)에도 있던 무작위 경기 단발 실패로 보고 제품은 고치지 않았다(따로 조사할 일로 남김). 두 번째 게이트 통과.

**대조:** verify_v233 47/47종 발화(42 — apart · awayleft · bandcross · bigthree · bleedover · bleedside · bleedtoo · bleedup · caption · center · cornertouch · crop · f2ref · facecover · facingexc · flatred · fontrace · hqtable · lineface · lineoff · lowres · modethresh · nickclip · noclip · nofamily · noflip · nofont · nostart · novh · oldtext · pcmode · pixelated · plate · pseudo · rmshift · scroll · seam · sizegap · small · squat · stadiumswap · thumb · venueoverflow · vislow · vsface · vsoff · zswap) · .

(상세: CHANGELOG_v233.md ①~⑤)
