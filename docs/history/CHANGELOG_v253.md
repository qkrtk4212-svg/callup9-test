# v253 — 선수 머리카락(CALLUP9_HAIR_80) · 공터맵 R7(자연형 강변)

바탕: v252(ws_v252).

1. **머리카락 팩** — v252 얼굴 팩(FACES_80)을 HAIR_80 으로 대체. roster_hook · build_v251 은 줄끝만 다르고 같아 카드 연결 패치(v252)는 그대로 둔다.
   - src/23-v252-faces.js 를 HAIR_80 의 runtime.js(머리 윤곽 edge · 모자 틈 aperture · 머리색 tones) + faces.json(players 제외) + 구단 시트 8장(assets/faces80 교체)으로 다시 생성. 원본 tools/hair80.
2. **공터 R7** (empty_sports_r7_20261214 — v246 파생 후보판과 v246 납품본의 차이 14곳만 옮김, 후보판 코드 그대로)
   - 06-render: STADIUMS.empty plateX/Y · STADIUM_GEOM.empty BASEPT+MOUND · BG_SPR_K 1.75 · 시설 표시/펜스/출입문 모듈(C9EmptyMarkingsR3 · EMPTY_FIELD_R3 · C9ParkEntryR4) · 1·3루수 정위치 · FENCE_RC/RP · fenceR · clampToField · 외야 판정 · clampToIdleView 공터 분기 · 그리기 순서(펜스 뒤 → 표시 → 선수 → 펜스 앞 → 출입문).
   - 01-data PARK_FACTORS.empty.desc 문구(중립 효과 0 그대로).
   - 06-maps-reg empty: hole [0,0,0,0] · 층 north_bank_r7 → park_field_r5 → ground_r3. maps/1.0.0/empty 교체 · manifest maps.empty 교체.
   - assets/stadium-{base,world,thumb-1x/2x/3x}-empty.webp 교체(옛 그림은 legacy/v252-empty-map).
   - 06-maps: 맵 항목에 rev 가 있으면 타일 주소에 ?r= — 이름이 같은 새 타일이 옛 캐시와 섞이지 않게(공터 rev 'r7').
