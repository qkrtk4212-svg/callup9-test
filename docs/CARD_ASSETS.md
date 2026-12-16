# CARD_ASSETS.md — 선수 카드 스킨 에셋 (v217)

[사용자 지시] "도감/덱구성에서 선수 카드를 첨부한 에셋으로 변경. 다만 지금 육성선수가 없는데 그건 svg 태그 기반으로
컬러코드에 맞게 고쳐서 알아서 쓸 것. 필요하면 그 상태로 png 이미지화해서 자체 에셋 생성."

구현: `assets/cards/` (에셋 + `manifest.json`) · `src/01-data.js` (`TIER_ASSET` · `tierAssetKey()` · `cardBodyStyle()`) ·
`src/03-ui.js` (`cardHTML` 이 `data-cskin` + `.cd-bg`/`.cd-frame` 레이어를 낸다) · `styles/29-v217-cards.css` (레이어·두께·도감 3열).
검증: `verify/gres_cards.py` (G5 도감 3열 · G6 2열 가운데 정렬 · G7 스킨 레이어, `GRES_NEGCTRL=2/3`).

첨부 패키지(원본): `callup9_tiers_v1/` — `frames/<key>_frame.svg(+png)` · `backgrounds/<key>_background.svg(+240×336·480×672 png)` ·
`player-card.css` · `manifest.json` · `README.md`. 패키지는 4등급(캐치볼러·동네야구·사회인리거·선출)만 들어 있다.

---

## 1. 파일 → 등급

경로는 전부 `assets/cards/` 아래. `<key>` 는 `TIER_ASSET`(01-data.js) 의 값이고 CSS 의 `.card[data-cskin="<key>"]` 와 같다.

| 등급(`c.tier`) | `<key>` | 프레임 | 배경 | 출처 |
|---|---|---|---|---|
| 캐치볼러 | `catchballer` | `catchballer_frame.svg` | `catchballer_bg.svg` | 첨부 원본 (무변경) |
| 동네야구 | `neighborhood` | `neighborhood_frame.svg` | `neighborhood_bg.svg` | 첨부 원본 (무변경) |
| 사회인리거 | `amateur` | `amateur_frame.svg` | `amateur_bg.svg` | 첨부 원본 (무변경) |
| 선출 | `former_pro` | `former_pro_frame.svg` | `former_pro_bg.svg` | 첨부 원본 (무변경) |
| 육성선수 | `trainee` | `trainee_frame.svg` | `trainee_bg.svg` | **생성** (팔레트 치환) |
| 퓨처스 | `futures` | `futures_frame.svg` | `futures_bg.svg` | **생성** (팔레트 치환) |
| 1군 | `first` | `first_frame.svg` | `first_bg.svg` | **생성** (팔레트 치환) |
| 올스타 | `allstar` | `allstar_frame.svg` | `allstar_bg.svg` | **생성** (팔레트 치환) |
| 레전드 | `legend` | `legend_frame.svg` | `legend_bg.svg` | **생성** (팔레트 치환) |

- 모르는 등급(`TIER_ASSET` 에 없는 문자열)은 `tierAssetKey()` 가 `catchballer` 로 떨어뜨린다 — 스킨 없는 카드는 나오지 않는다.
- 파일명 규칙: 패키지의 `backgrounds/<key>_background.svg` 를 `<key>_bg.svg` 로, `frames/<key>_frame.svg` 는 그대로 — 한 폴더에 평탄화했다.
  **4종 원본 SVG 는 바이트 단위로 동일하다**(`shutil.copyfile`; `cmp` 로 8파일 모두 일치 확인).
- `manifest.json` 은 패키지 manifest 와 같은 꼴 + `source: given|generated` 필드. 프레임 `size 96 / slice 24 / center transparent`,
  배경 `240×336 / cover`.

## 2. 팔레트 — 원본 4종 vs 생성 5종

패키지 SVG 는 등급마다 **네 가지 색**만 쓴다. `color`(등급 주색 — 프레임 안쪽 띠·배경 글로우·구장 라인), `dark`(프레임 바깥 띠·하단 띠),
`deep`(프레임 하단 그림자 띠·배경 베이스 그라데이션 첫 스톱), `light`(프레임 상단 하이라이트·모서리 장식). 외곽선 `#050b15` 와
배경의 `#ffffff`/`#060d17`/`#111e2b`/`#060e19` 는 등급과 무관한 공통색이라 치환하지 않는다.

| key | color | dark | deep | light | 근거 |
|---|---|---|---|---|---|
| catchballer (원본) | `#e8eef5` | `#69788c` | `#151e2c` | `#ffffff` | 패키지 manifest |
| neighborhood (원본) | `#3f9bff` | `#14528f` | `#0b1b36` | `#b8e2ff` | 패키지 manifest |
| amateur (원본) | `#2ec46b` | `#12633d` | `#0a261f` | `#b0f5bf` | 패키지 manifest |
| former_pro (원본) | `#ffd23c` | `#956021` | `#2b2110` | `#fff4bb` | 패키지 manifest |
| trainee (생성) | `#c8743c` | `#8c491d` | `#2e1c0f` | `#f8d6bf` | 코퍼 — `TIER_COLOR['육성선수'].bg` 와 지시된 컬러코드 |
| futures (생성) | `#8b5cf6` | `#3b1e80` | `#160d2b` | `#cebafc` | 보라 — `TIER_COLOR['퓨처스'].bg`, H 258 |
| first (생성) | `#e23b3b` | `#851919` | `#2a0e0e` | `#fdb9b9` | 적색 — `TIER_COLOR['1군'].bg`, H 0 |
| allstar (생성) | `#f6f9fc` | `#8196b1` | `#1a2432` | `#ffffff` | 플래티넘 — `TIER_COLOR['올스타'].grad` 첫 스톱, 캐치볼러처럼 light=흰색 |
| legend (생성) | `#67e8f9` | `#117688` | `#0c2a32` | `#bef8fd` | 다이아 — `TIER_COLOR['레전드'].grad` 첫 스톱, H 185~192 |

생성 팔레트의 `dark`/`deep`/`light` 는 `color` 와 같은 색상(H)에서 **원본 4종의 명도 띠를 그대로 따른다** —
dark L .23~.36 · deep L .09~.13 · light L .83~.87 (HSL). 그래서 아홉 장을 나란히 놓아도 밝기 리듬이 같다
(카드 우상단 `.tier-b` 글자색은 여전히 `TIER_COLOR` 의 `fg` 다 — 배지는 에셋 색이 아니라 기존 등급 배지 규칙을 쓴다).

## 3. 생성 방법 — 패키지 SVG 의 팔레트 치환

생성기: 작업 스크래치의 `taskC/gen_assets.py` (프로젝트에 두지 않는다 — 결과물만 들어간다). 절차:

1. **템플릿** = 패키지 `frames/former_pro_frame.svg`(모서리 장식이 가장 많은 4개) + `backgrounds/catchballer_background.svg`.
2. **2단계 치환**: 템플릿 안의 `color/dark/deep/light` 네 값을 먼저 자리표(placeholder)로 바꾼 뒤 목표 팔레트로 채운다.
   한 번에 바꾸면 한 등급의 `light` 가 다른 등급의 `color` 와 겹칠 때(캐치볼러 `#ffffff` 등) 서로 덮어 쓴다.
   배경은 `dark` 를 쓰지 않으므로 세 값만 치환한다.
3. **구조 보존 증명**: 같은 템플릿으로 원본 4종을 다시 만들면 **프레임 4 / 배경 4 모두 원본과 바이트 일치**해야 한다(assert).
   장식 수는 원본 등급별로 다르다 — 캐치볼러 2 · 동네야구 3 · 사회인리거 3 · 선출 4 (`M20 14H23V17H20Z` 3번째, `M16 20H20V24H16Z` 4번째를
   빼면 하위 등급이 된다).
4. **생성 5종은 모서리 장식 5개**: 선출(4개) 위에 **5번째 장식** `<path d="M19 8H22V11H19Z" fill="{light}" opacity=".8"/>` 를 보탰다.
   위치는 링 안쪽 색 띠(y 7~11) — 투명한 가운데(마스크) 밖이라 실제로 보인다. 네 모서리 `<g transform>` 네 벌에 똑같이 들어간다.
   등급이 올라갈수록 장식이 하나씩 느는 패키지 규칙(2→3→3→4)을 5로 이어 상위 5등급을 구분한다.
5. **래스터**: Playwright(Chromium) 에서 SVG 를 `<img>` 로 띄워 `omit_background` 스크린샷. 프레임 96×96 · @2x 192×192,
   배경 240×336 · @2x 480×672 (패키지가 준 PNG 크기와 같다). 패키지의 PNG 는 복사하지 않았다 — `assets/cards/*.png` 는 전부
   우리가 원본 SVG(무변경)에서 다시 찍은 것이다. 원본 SVG 자체는 손대지 않았다.

### 래스터 크기

| 파일 | px | 용도 |
|---|---|---|
| `<key>_frame.png` | 96×96 | 9분할(24) 프레임, 가운데 알파 0 |
| `<key>_frame@2x.png` | 192×192 | DPR2 용 |
| `<key>_bg.png` | 240×336 | 배경(cover) |
| `<key>_bg@2x.png` | 480×672 | DPR2 용 |

폴더 합계 약 2.3MB(배경 PNG 가 대부분). **CSS 는 SVG 만 참조**하므로 `merge.py` 는 SVG 18장만 data URI 로 인라인한다
(참조되지 않는 PNG 는 합본에 들어가지 않는다 — PNG 는 SVG 를 못 쓰는 외부 용도·검수용 보관본). 패키지 README 가 권한 대로
SVG 가 모든 화면 밀도에서 더 선명하다.

## 4. CSS 가 쓰는 법 — `styles/29-v217-cards.css`

패키지 `player-card.css` 는 `::before`(배경)/`::after`(프레임) 의사요소를 쓰지만 우리 `.card` 는 의사요소를 이미 다른 상태에
쓴다(`.dim::after` '사용중', `#s-gres .gv-hi::before/::after` 광선). 그래서 `cardHTML` 이 **실제 자식 레이어**를 낸다:

```
.card[data-cskin=<key>]            position:relative · background/border-color 투명(.card.b/.card.p 단색 끔)
  ├ i.cd-bg      z0   inset: --cd-fw/3   background: var(--cd-bg) center/cover, var(--tier-bg) (폴백 그라데이션)
  ├ .cd-club     z7   좌상단 구단 캡슐 (top/left: --cd-in)
  ├ .tier-b      z7   우상단 등급 배지 (top/right: --cd-in)
  ├ .em .nm .pos .stats   z2  내용
  ├ .cd-count    z7   좌하단 보유 수 (bottom/left: --cd-in)
  └ i.cd-frame   z5   inset:0 · border: --cd-fw solid transparent · border-image: var(--cd-frame) 24 / --cd-fw stretch
```

- **`border-image-slice` 는 항상 24**(원본 96 의 9분할). 두께만 `--cd-fw` 로 바꾼다 → 모서리는 비율대로 축소되고 직선 변만 늘어난다.
- **`--cd-fw` (카드 폭별 프레임 두께)**

  | 조건 | 카드 폭 | `--cd-fw` | `--cd-pad`(내용 패딩) | `--cd-in`(배지 오프셋) |
  |---|---|---|---|---|
  | `@media (max-width:399px)` | 104~120 (320·360 폰) | 16px | 8px | 7px |
  | 기본 | 121~130 (430 폰 · 덱 풀) | 18px | 9px | 8px |
  | `[data-bp~="820"]` 도감·결과 / `.card.large` | 196~205 · 단일 결과 | 24px | 13px | 11px |

  산수(18px 기준): 1원본px = 18/24 = .75px → 불투명 링 0~12 → 0~9px, 구멍 가장자리 2px 선 → 8.25~9.75px.
  내용 패딩 = 링(9) + 3px, 배지 오프셋은 패딩 박스 기준 8px(= 바깥에서 11px, 선 바깥쪽 9.75 를 넘긴다) → **배지는 링 안쪽, 프레임 위(z7)**.
  배경 inset = `--cd-fw/3` (패키지의 24px:8px 비율) — 모서리 노치 안쪽까지 링이 덮어 배경이 새지 않는다.
- 선택 강조(`.sel`)는 `border-color` 가 프레임에 가려지므로 바깥 `box-shadow` 링으로, `.dim::after` '사용중' 은 z8 로 프레임보다 위.
- 초상 `.cspr` 은 카드 폭의 50%(최대 74px) — 130px 카드에서 기존 54px 과 같다. `.dslot .cspr`(덱 슬롯 38px)은 `.card` 밖이라 그대로.
- **인라인 등급색은 더 이상 내지 않는다**: `cardBodyStyle()` 은 `--tier-bd/--tier-bg` 커스텀 속성만 낸다(에셋이 못 뜰 때 `.cd-bg` 의
  폴백 그라데이션). `background`/`border-color` 인라인을 내면 에셋 배경을 덮어 버린다.
- 도감 3열·2열 가운데 정렬(`:where(:not([data-bp~="820"])) > #s-col .col-grid` 의 `clamp(104px, (100% − 2gap)/3, 130px)` + `justify-content:center`)
  도 같은 파일 ④ 절에 있다. 820↑ 는 `24-v215-wide.css` 의 196px 유동 규칙 그대로.

## 5. 바꾸고 싶을 때

- **등급 추가**: `TIER_ASSET` 에 등급명→key 한 줄, `29-v217-cards.css` ① 절에 `.card[data-cskin="<key>"]` 한 줄, `assets/cards/<key>_frame.svg`·`<key>_bg.svg`
  (생성기에 팔레트 네 값을 넣어 돌린다), `manifest.json` 에 항목.
- **색만 조정**: SVG 안의 네 색 값을 바꾼다(각 값이 여러 번 나온다 — 전체 치환). PNG 는 다시 찍는다.
- **원본 4종은 사용자 승인 에셋** — 리사이즈·미러·리컬러 금지(프로젝트 규칙). 생성 5종과 모든 PNG 는 우리 것이라 다시 만들 수 있다.

## 6. 선수 포트레이트 (v221)

[사용자 지시 2026-10-12] "선수별 포트레이트키트 추가. 도감과 뽑기, 덱구성에서 해당 포트레이트로 적용할 것."

- 키트: `callup-nine-portraits-v220.zip` — `manifest.json` 의 `players[id].path`(예 `portraits/team_jegu/p114.png`), 80장 1122×1402 투명 PNG(약 1.5MB/장),
  구단 엠블럼 8장(288px). README: `object-fit:contain; object-position:center bottom`.
- 게임 카드 80종(`01-data.js` PITCHERS/BATTERS 의 id p1xx·b1xx)과 키트 id·이름이 1:1 로 일치한다(검증: 불일치 0).
- **파생본**: 단일 HTML 에 원본 80장을 넣으면 +160MB 라 `assets/portraits/<id>.webp`(투명 여백 자르기 → 높이 224px LANCZOS → WebP q92, 평균 21KB, 합 1.7MB,
  병합본 +2.3MB)를 쓴다. 원본은 키트 zip 에만 있다(복제하지 않는다). 다시 만들 때: 세션 스크래치의 `portraits_build.py`(키트 경로·높이 224·q92) 와 같은 절차.
- 코드: `src/01-portraits.js`(`PORTRAITS` id→경로 표, `portraitSrc(id)`), `src/03-ui.js` `cardSprite()`(카드 `.em`), `cardSpriteImg()`, 덱 슬롯(`dpor`).
  유저캐릭터·미등록 id 는 종전 포지션 도트 스프라이트(POS_SPRITE). 경기 전 라인업 미리보기(fc)는 지시 범위 밖이라 도트 스프라이트 그대로.
- CSS: `styles/32-v221.css` ① `.cspr.por` — contain·center bottom, `image-rendering:auto`, 카드 안 58%/92px, 덱 슬롯 42px.
- 검증: `verify/gres_cards.py` G9(도감·결과·덱 슬롯·덱 풀 — 유저캐 빼고 전부 `img.por` 로드, 404 없음) · 대조 `GRES_NEGCTRL=6`.

## 7. 카드 키트 (v222) — 테두리·배경·구단 아이콘 V3

[사용자 지시 2026-10-13] "카드 테두리, 배경과 표시형식을 첨부한 파일을 기준으로 바꾼다." · "별표시는 사용되지 않는다." ·
"구단별 아이콘은 우측 하단 꼭지점에서 상하단이 같은 px" · "카드 이미지에 표시되는 것은 좌하단에 이름, 우하단에 구단아이콘, 등급은 테두리가 표시해주니 제거."
[2차] "로고 및 카드 정보 변경됨. 다만 실제로는 이름이 너무 작고, 로고와 이름 모두 너무 구석에 붙어있음. 더 뗄 것."

- 키트: `callup-nine-card-kit-v220.zip`(kit_version `v220-icons-v3-minimal-card`) — `backgrounds/<team>/<tier>.png` 72장(1122×1402) · `frames/<tier>.png|svg` 9종(800×1000, 4px 격자, 안쪽 32px 부터 투명) ·
  `logos/<team>.png` 8종(아이콘 V3, 1254² · jegu 1347×1167) · `manifest.json`(경로·해상도·sha256·**logos[].visible_bounds**) · `docs/card-layout.css`(표시 규칙) · README.
- **반입**: `python tools/import_card_kit.py <키트 zip 또는 폴더> [--bg-width 400] [--logo-long 224]`
  - 프레임은 **바이트 그대로** `assets/cards/kit/frame-<tier>.png`(sha256 대조).
  - ⚠ 원칙 예외(명시): 아이콘 → `logo-<team>.webp`(긴 변 224px 무손실) · 배경 → `bg-<team>-<tier>.webp`(400×500 q80). 원본(150MB + 8MB)은 단일 HTML 에 못 넣는다 — 키트 zip 에만 둔다.
  - `styles/34-v222-kitmap.css` 를 함께 쓴다: 등급 → `--cd-frame` · 구단 → `--cd-logo` + 그림 영역 계수(`--lg-w/h/bw/bh/x/y` = visible_bounds ÷ 긴 변) · 구단×등급 → `--cd-bg`. 손으로 고치지 말 것.
  - visible_bounds 가 실제 알파 경계와 ±3px 넘게 다르면 스크립트가 멈춘다.
- 레이어(33-v222-cards.css ②, `cardHTML`): `.cd-bg`(cover + 계단 클리핑) → `.em>img`(좌 3%·하 4%·94%×91% contain-bottom) → `.cd-shade`(하단 35%) → `.cd-frame`(100%×100%) → `.nm`(좌하단) · `.cd-club`(우하단).
- **여백·크기**: `--card-inset: clamp(9px, 8.5cqw, 22px)`(키트 기본 4cqw 를 사용자 지시로 넓혔다) — 아이콘 오른쪽 = 아이콘 아래 = 이름 왼쪽 = 이름 아래. `--logo-size: clamp(22px, 20cqw, 48px)`(그림 영역의 긴 변).
  이름 글자 `clamp(10px, min(11.5cqw, 57cqw ÷ --nw), 26px)` — `--nw` 는 cardHTML 이 주는 '가장 긴 낱말의 글자 폭 합'(한글 1 · 그 밖 .6). 값을 바꿀 때는 gres_cards K2(≥7.5%)·K4(≥9.3%) 하한도 같이 본다.
- 유저캐릭터는 구단이 없어 29-v217 의 등급 SVG 배경 폴백 + 아이콘 없음. 옛 `assets/cards/<key>_frame.svg|png` 는 더 이상 참조되지 않는다(배경 SVG 만 폴백으로 남는다).
- 검증: `verify/gres_cards.py` G7·K1~K5 · 대조 `GRES_NEGCTRL=3/8/9/10/11/12/13` · 납품본은 `verify/merged_smoke.py` M7a(72조합 실제 디코드) · 대조 `MERGED_NEGCTRL=3`.
- 메뉴 상단 비주얼·덱 구장(`assets/menu/hero-{shop,deck,gacha,col}.webp` 2000×667 · `field-deck.webp` 1122×1402)은 사용자 첨부를 **바이트 그대로** 복사한 것이다(파생 없음). 검증 `verify/menu_hero.py` · M7b.

## 8. 유저캐릭터 전용 포트레이트·배경 (v223)

[사용자 지시 2026-10-13] "유저캐 전용 포트레이트와 배경을 전달함. 유저캐 포트레이트 이미지는 현재 스탯 중 투수로서의 능력과 타자로서의 능력 중 더 우위인 쪽으로 표시할 것."

- 에셋(`assets/userchar/`, 첨부 webp **바이트 그대로** — 파생 없음): `uc-bg.webp`(1122×1402, 카드 배경) · `uc-pitcher.webp` · `uc-batter.webp`(각 1122×1402 투명).
- 판정(`src/01-portraits.js` `ucRole(c)`): 투수 능력 = `def`, 타자 능력 = `(atk + spd) / 2`. `def` 가 **더 클 때만** 'pitcher', 같거나 작으면 'batter'. `ucPortraitSrc(c)` 가 경로를 준다.
- 적용: `cardSprite()` 가 유저캐면 `<img class="cspr por uc" data-ucrole>` — 도감 · 덱 풀 · 덱 라인업 보드 · 상세 팝업 전부. 카드 배경은 `35-v223.css ④`(`.card[data-ctype="userchar"]`). 구단 아이콘은 없다.
- 경기 캔버스 스프라이트와 경기 전 라인업 미리보기(fc)는 건드리지 않았다(슬롯 위치로 역할을 정한다).
- 검증: `verify/gres_cards.py` K8(세 상태: 투수 우위 · 타자 우위 · 동률) · 대조 `GRES_NEGCTRL=17` · 납품본 `verify/merged_smoke.py` M7b.
