# v247 — 선수 통합팩 V8.5 캐릭터 교체

- 바탕: v246(ws_ui246). 원본: `CALLUP9_All_Players_v8_5.zip`(사용자 전달).
- `tools/bake_v8_pack.py` 가 팩의 투수·주자·야수·다이빙·포수·타자 시트를 v246 클립 계약(같은 클립 키 · phase 이름)으로 구워
  `assets/characters_v8/` + `src/06-character-pack.js` 를 만든다. 의상 classic, 12구간.
  - 야수 시트에 팩 finish-plan 적용 · 타자에 plate_v246 gameKit 색 치환 · 포수는 base+gear+mask 합성 · 주자는 헬멧 포함.
  - 프레임마다 `scale`(팩 배율 92/116 ÷ 렌더러 클립 배율) — 렌더러는 `fr.scale` 을 곱한다(06-render · 04-engine mgDrawFrame).
- 새로 쓰는 동작: 투수 준비(대기 루프) · 야수 송구(`fielder.throw.*`, 릴리스 350 ms) · 야수 포구(`fielder.field.*`) ·
  주자 전용 슬라이딩(`runner.slide.*`) · 타자 전용 준비 2자세 · 야수 focus 대기.
- 포수 catch_back 의 -2.5 px 등록 보정 해제(옛 원화 전용).
- **보존:** 옛 팩 `legacy/v246-character-pack/06-character-pack.js` · 옛 그림 `assets/characters/`(빌드에 인라인되지 않음).
- **검사 생략(사용자 지시 "토큰 최소화 · 불필요한 검사 생략"):** 게이트·play_feel·검출기 미실행. 병합 빌드와 경기 화면 1회 육안 확인만.
