# v257 — 인게임 치어리더 3인 동작 교체

바탕: v256(응원석 맵팩 R2). 입력: `CALLUP9-FieldCheer-v1.zip`(2026-12-18).

## 무엇이 바뀌었나
- 팩 도구 `integrate.cjs check` = status ok · map R2(v256 의 경기 모듈 해시가 팩의 R2 기준값과 일치) → `stage` 로 만든 변경분만 반영했다.
- `src/06-v255-cheer.js`: `C9Cheer` 경기 모듈(C9_FIELD_CELS_V1_BEGIN~END)만 교체. 앞의 `CHEER_NAMES` · `c9CheerOwned()` 와 뒤의 `Hero9`(메인 캐릭터) · 프로필 코드는 그대로.
  - 시트: 209px 셀 · 포즈별 기준점 → 768×768 · 6×6 · 128px 셀(1인 36컷), 공통 발 기준점 (64,122), 선수와 같은 `c9DrawPlayerCell` 로 그린다.
  - 동작: 인물별 시간표(대기 · 환호 · 격려). 대기 중 결과가 오면 가까운 0번 자세로 돌아가 시작, 겹치면 최근 요청 하나만, 반응은 배속 최대 2배, 스킵 중엔 비운다.
  - 배치: R2 의 `C9StadiumPack.slot` 을 그대로 쓴다(1 뒷열 가운데 · 2 앞열 2 · 3 + 뒷열 가운데).
- `assets/cheer/field/harin-v1.png` · `yuna-v1.png` · `seoyun-v1.png` 추가. 옛 `0~2.webp` 는 참조가 없어 `legacy/v256-field-webp/` 로 옮겼다.
- 이벤트 연결(타격 결과 · 도루 2곳 · 초기화 · 그리기)은 v255 의 것을 그대로 쓴다(추가 호출 없음).
- 단독본 151.7 → 149.7 MB.
