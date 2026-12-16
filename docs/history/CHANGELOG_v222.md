# CHANGELOG v222 — 카드 키트(테두리·배경·표시형식) · 메뉴 상단 비주얼 · 덱 구장 배경 (2026-10-13)

## 사용자 지시 (2026-10-13, 원문)
1. 카드 테두리, 배경과 표시형식을 첨부한 파일을 기준으로 바꾼다.
2. 첨부한 예시 메뉴 사진을 토대로, 첨부한 상단 배경이미지를 활용해 상단부를 꾸민다.
3. 덱구성의 경우 야구장 배경은 첨부이미지를 사용한다.
4. 카드에 별표시는 사용되지 않는다.
5. 구단별 아이콘은 우측 하단 꼭지점에서 상하단이 같은 px의 지점에 위치해야 한다. 지금보단 더 내려야함
6. 카드 이미지에 표시되는 것은 좌하단에 이름, 우하단에 구단아이콘, 등급은 테두리가 표시해주니 제거.

**2차(같은 날, 키트 갱신과 함께)**: "로고 및 카드 정보 변경됨. 다만 실제로는 이름이 너무 작고, 로고와 이름 모두 너무 구석에 붙어있음. 더 뗄 것."

첨부: `callup-nine-card-kit-v220.zip`(배경 72 · 테두리 9 · 구단 아이콘 8 — 2차에 **아이콘 V3 + docs/card-layout.css** 로 갱신, kit_version `v220-icons-v3-minimal-card`) ·
상단 배경 4장(2000×667: 굿즈샵·덱·카드뽑기·도감) · 예시 메뉴 화면 5장 · 구장 평면(1122×1402).

## ① 카드 — 키트 레이어 (지시 1·4·5·6 + 2차) — `src/03-ui.js` cardHTML · `styles/33-v222-cards.css` ①② · `styles/34-v222-kitmap.css`(생성)
- **DOM**: `.card[data-cteam][data-cskin] > i.cd-bg · div.em>img · i.cd-shade · i.cd-frame · div.nm · i.cd-club · div.cd-count`.
  등급 배지(.tier-b)·포지션(.pos)·능력치 행(.stats)·구종 칩(.pchip)은 **카드 면에서 제거**(지시 6) — 상세 팝업(.cdm-stats/.cdm-pitch)이 그대로 보여 준다. 별 없음(지시 4).
- **기하(키트)**: 카드 4:5(`aspect-ratio`) · 배경 cover + 바깥 모서리 계단 클리핑 · 포트레이트 좌 3%·하 4%·94%×91% contain-bottom(갱신된 card-layout.css) · 하단 35% 가독성 셰이드 · 프레임 100%×100%.
- **구단 아이콘(지시 5 · V3)**: 요소 상자를 **그림 영역**(manifest `visible_bounds`)에 맞춘다 — 구단별 계수 `--lg-w/h/bw/bh/x/y`(34-v222-kitmap, 키트 card-layout.css 와 같은 값)로
  background-size/position 을 보정. 그래서 PNG 의 투명 여백과 무관하게 **눈에 보이는 그림의 오른쪽 여백 == 아래 여백(px)**. 긴 변 = `--logo-size: clamp(22px, 20cqw, 48px)`.
- **2차 지시 — 구석에서 떼기 · 이름 키우기**: 키트 기본값은 `--card-inset: clamp(6px,4cqw,12px)`(프레임 링 4cqw 에 바로 붙는다) · 이름 `clamp(10px,7.5cqw,20px)`.
  → **`--card-inset: clamp(9px, 8.5cqw, 22px)`**(아이콘 오른쪽 = 아이콘 아래 = 이름 왼쪽 = 이름 아래, 같은 px) · **이름 `min(11.5cqw, 이름 상자 폭 ÷ 가장 긴 낱말 글자 수)`**(하한 8px · 상한 26px).
  가장 긴 낱말이 한 줄에 들어가는 한도 안에서 최대 크기 — cardHTML 이 `.nm` 에 `--nw`(한글 1 · 그 밖 .6)를 준다. 80종 중 79종이 11.3~11.5cqw, 6자 낱말 '브레이크타임'만 9.2~10cqw(키트 기본 10px 로는 작은 카드에서 낱말이 중간에 끊긴다). 낱말이 둘 이상이면 위로 두 줄.
  | 카드(프레임 상자 폭) | 여백 키트 → v222 | 이름 키트 → v222 | 아이콘 긴 변 |
  |---|---|---|---|
  | 뽑기 결과 360(100.7px) | 6 → **9px** | 10 → **11.6px** | 22px |
  | 상세 팝업(144px) | 6 → **12.2px** | 10.8 → **16.6px** | 28.8px |
  | 도감 360 2열(159px) | 6.4 → **13.5px** | 11.9 → **18.3px** | 31.8px |
  | 도감 1248(198.5px) | 7.9 → **16.9px** | 14.9 → **22.8px** | 39.7px |
- **에셋**(docs/CARD_ASSETS.md §7 · `tools/import_card_kit.py`): 프레임 9종 PNG **바이트 그대로**(71,702 B) · ⚠ **파생본(원칙 예외 명시)**: 구단 아이콘 V3 1254²(jegu 1347×1167) → 긴 변 224px 무손실 WebP(합 214,998 B) ·
  구단×등급 배경 1122×1402 PNG(2MB × 72 = 150MB) → 400×500 WebP q80(합 3,280,096 B). 원본은 키트 zip 에만 둔다. 병합본 52.2 → **59.3MB**.
- 유저캐릭터(구단 없음): 등급 배경은 29-v217 의 SVG 폴백, 아이콘 없음, 도트 스프라이트(60% 폭·pixelated). 29-v217 의 옛 프레임 SVG 선언 9줄은 지웠다(병합본의 죽은 바이트).
- 선택 링(.sel)·'사용중'(.dim::after)·신규 'n'·보유 ×n 배지는 유지(배지는 좌상단 링 안쪽 6%).

## ② 메뉴 상단 비주얼 (지시 2) — `game.html` · `styles/33-v222-cards.css` ③
- 굿즈샵·카드 도감·덱 설정·카드 뽑기 상단에 첨부 2000×667 webp 를 **바이트 그대로** `<img class="mh-img">`(object-fit:cover) + 제목 판(.mh-t: 킥커 'CALLUP NINE' · 제목 · 한 줄 설명; 단색 반투명 + 하드 섀도). 비율 3:1, 높이 상한 280px.
- 배치: 도감·굿즈샵은 `.col-m` 첫 자식, 덱은 `.deck-m`(스크롤 컨테이너) 첫 자식. 카드뽑기는 기존 보라 배너(`.gacha-banner`)가 곧 비주얼(`gacha-banner mh`) — verify_v196 ① 계약 유지.
- 기록실·리더보드·우편·미션은 첨부 상단 이미지가 없어 그대로(CONTINUATION d40).

## ③ 덱 구장 배경 (지시 3) — `game.html` `.deck-field` · `styles/33-v222-cards.css` ④
- 선발·불펜 줄 + 타자 줄(.deck-slots ×2)을 `.deck-field` 로 감싸고 첨부 구장(1122×1402, 바이트 그대로)을 배경(cover, center 42%)으로. 슬롯은 반투명 남색 판. 폭 상한 600.
- `.deck-m` 자식 순서: 비주얼 → 선택바 → 세트 패널 → 구장 → 풀 → 여백 (verify_v176 재조준).

## 검토(Workflow 렌즈 + 반증 2인)와 수정
Workflow 2회(5렌즈 → 사용량 한도로 2렌즈만 완료 · 재실행 4렌즈: card-css · dom-contracts · ux-spec · verifier-soundness, 에이전트 60, 발견 28건 → 반증 2인/건). 고친 것(CONTINUATION g43~g49):
- g43 작은 카드에서 6자 낱말 이름이 줄 중간에서 끊김 → 글자 식에 이름 상자 폭을 그대로
- g44 이름의 var() 위치가 @supports 밖(cqw 미지원 시 폴백 사망) → 안으로
- g45 게이트 안 구형 검증기 5개가 실패해도 종료코드 0 → exit 추가(숨은 실패 없음)
- g46 K2 가 요소 상자만 봄 → K7(아이콘 그림의 알파 경계가 상자를 채운다)
- g47 동어반복·모호 라벨(K4 넘침·글자 하한·G2·expects G1/H3·건너뜀 라벨) → 재조준, G2 퇴역
- g48 상세 팝업 유저캐 스프라이트 · 와이드 글자 폴백(별) · 단일 결과 카드 높이 수축 · 덱 구장 슬롯 왼쪽 쏠림 → 수정
- g49 납품본의 키트·상단 비주얼 검출기 없음 → merged_smoke M7a/M7b · 반입 도구를 tools/ 로
남긴 것(결정 필요, deferred): d39 카드 면 정보 축소로 덱 풀·뽑기 결과에서 능력치를 볼 길이 없다 · d43 포트레이트 파생본 해상도 · d45 덱 화면 첫 화면의 목록 노출 · d46 test:css 기준선(v216) 낡음 · d47 ×n·n·사용중 표시.

## 검증
| 지시 | 검출기 | 대조(발화 확인) |
|---|---|---|
| ① 키트 테두리·배경 | gres_cards **G7**(배경 webp·프레임 png) · **K5**(구단이 다르면 배경이 다르다) · merged_smoke **M7a**(납품본에서 72조합 실제 디코드) | GRES 3 · 8 · MERGED 3 |
| ① 4:5 · 표시형식 · 별 없음 | gres_cards **K1**(비율 .8) · **K3**(카드 면 = 이름+아이콘, 배지·포지션·능력치·★ 없음) | GRES 9 · 11 |
| ⑤ 아이콘 우하단 등간격 | **K2**(요소 상자 right px == bottom px ±1 · 긴 변 20%) · **K7**(그림의 알파 경계가 요소 상자를 채운다 ±1.2px, 8구단) | GRES 10 · 14 |
| 2차: 구석에서 떼기 | **K2**(여백 ≥ 프레임 상자 폭의 7.5%) · **K4**(이름 여백 = 아이콘 여백 ±1.5) | GRES 13(키트 기본 4cqw) |
| 2차: 이름 키우기 | **K4**(글자 = 기대값 ±0.6px · 줄 수 ≤ 낱말 수) · **K6**(이름 80종 × 폭 4종: 낱말이 줄 중간에서 안 끊긴다) | GRES 12(키트 기본 7.5cqw) · 15(16cqw) |
| ② 상단 비주얼 | **menu_hero** H1(2000×667·선언 비율 3/1) · H2(제목 판) · H3(.hd 아래 / v196 ①) · H5(cover) · merged_smoke **M7b** | MENUHERO img · ratio · title · top · fit · MERGED 4 |
| ③ 덱 구장 | menu_hero **H4**(구장 배경·슬롯 7·자식 순서) · verify_v176 · verify_v175 | MENUHERO field |
게이트: 58개 스크립트 호출(게이트 체인 전 단계) · 실패 0 · GATE_EXIT=0 — v222 2026-10-13 1차 통과(알려진 간헐 F15/F18 없음: play feel 23 PASS/0 FAIL/3 SKIP · motion contract 14/0 · merged_smoke ALL PASS(M7a·M7b 포함)). 로그 scratch gate_v222.log

## 바뀐 파일
- `game.html`(v222 · 33/34 css · 상단 비주얼 4종 · `.deck-field`) · `src/03-ui.js`(cardHTML) · `styles/33-v222-cards.css`(신규) · `styles/34-v222-kitmap.css`(생성, 89 규칙) · `styles/29-v217-cards.css`·`32-v221.css`(옛 포트레이트 크기·프레임 SVG 규칙 제거)
- `assets/cards/kit/`(frame-*.png 9 · logo-*.webp 8 · bg-*-*.webp 72) · `assets/menu/`(hero-{shop,deck,gacha,col}.webp · field-deck.webp) · `tools/import_card_kit.py`(신규)
- `verify/gres_cards.py`(G7·G9·G10·K1~K7·대조 3/8~15 · G2 퇴역) · `verify/menu_hero.py`(신규, test:hero) · `verify/merged_smoke.py`(M7a/M7b·대조 3/4) · `verify/verify_v168.py` ⑥ · `verify/verify_v176.py` · 구형 5개(v168·v170·v172·v173·v175) 종료코드 · `package.json`
- 문서: CHANGELOG/CONTINUATION/RELEASE/QA v222 · docs/CARD_ASSETS.md §7 · docs/CSS_INDEX.md(v222) · docs/JS_INDEX.md(재생성)

## 남은 것 / 결정 필요
- 카드 면에서 능력치·구종이 빠져 **덱 풀에서 카드를 고를 때** 이름·초상·테두리 색(등급)만 보인다. 풀 카드에 작은 수치 배지를 원하면 알려 주세요(d39).
- 포트레이트 파생본(높이 224px, v221)은 새 카드에서 더 크게 그려진다(360 도감 182px = DPR2 364px) — 더 선명히 원하면 키트에서 높이를 올려 다시 반입(d43).
- 보유 수 ×n · 신규 n · 사용중 표시는 상태 표시라 남겼다(d47). 덱 화면은 상단 비주얼만큼 보유 카드 목록이 아래로 밀린다(d45).
- 기록실 상단 비주얼 에셋 없음(d40) · `.hd` 제목과 비주얼 제목 중복(d38).
