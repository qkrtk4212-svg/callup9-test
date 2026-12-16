# CHANGELOG v221 — 투수 세트 이동 · 상세 팝업 겹침 · 뽑기 테두리 · 모바일 도감 2열 · 선수 포트레이트 · 보상 연출 (2026-10-12)

## 사용자 지시 (2026-10-12, 원문)
1. 투수와인드업 모바일 캐릭터 살짝만 더 오른쪽으로 이동. --pl-l 기준 +3%
2. 투수 투구는 캐릭터 오른쪽으로 이동. --pl-l 기준 모바일은 16.08%, PC는 기준 19.08% 에 해당하는 위치까지 이동
3. 도감에서 선수 선택 시 모바일에서 카드 위에 선수 이름이 겹치는 화면 오류 발생함. 고칠 것.
4. 카드뽑기에서 카드에 초록색 테두리가 있음. 제거.
5. 모바일에서 도감은 2열로 나오도록 할 것.
6. 선수별 포트레이트키트 추가. 도감과 뽑기, 덱구성에서 해당 포트레이트로 적용할 것.
7. 보상 수령 이펙트에서 도넛형 레이어가 너무 완성도가 떨어져보임. 기존에 보상박스가 빛나며 터지는 연출을 복원가능하면 복원하고, 아니라면 다른 프로덕션 레벨의 연출로 변경할 것.

첨부: `callup-nine-portraits-v220.zip`(포트레이트 키트) · 화면 43(360px 도감 상세 팝업 — 카드 밖으로 넘친 내용 위에 이름 '황금 각도기' 겹침) · 44 · 45.
(v219/v220 에서 이월: 폴더명 `C:\c9\v198` → `workspace`, `C:\c9` → `C:\CALLUP9` 는 세션이 폴더를 잠가 세션 밖에서 `C:\c9\rename_to_CALLUP9.cmd` 로.)

## ① 투수 세트 스프라이트 이동 (지시 1·2) — `src/03-ui.js` KV_SETS `plShiftM/plShiftP` · `kvPlLeft()`
- 사용자가 지시한 값은 **CSS 변수 `--pl-l`**(프레임 안 스프라이트 left %) 이다. 세트 표에 레이아웃별 이동량을 두고 `kvPlLeft(S, pc)` 가 `--pl-l` 만 바꾼다.
  프레임(배경) 배치(`placeKeyVisual` 얼굴 목표점 규칙)는 **기준 plL** 로 계산 — 배경은 v220 과 같은 자리, 선수만 오른쪽으로 간다.
  | 세트 | 기준 plL | 모바일 `--pl-l` | PC `--pl-l` |
  |---|---|---|---|
  | 투수 와인드업(pitchA) | 5.11 | **8.11** (+3) | 5.11 (그대로) |
  | 투수 투구(pitchB) | 12.08 | **16.08** (+4) | **19.08** (+7) |
- **'PC' 의 경계 = 호스트 폭 600 이상**(`LayoutW.is(600)`; 710 엠팍 틀 포함). v220 의 얼굴 목표점(tgtP/tgtM)은 820(`wide()`) 기준이라 다르다 — 사용자가 보는 'PC' 가 710 미리보기일 가능성이 높아 600 으로 두었다(결정 필요: CONTINUATION d32). `placeKeyVisual` 이 매 렌더·리사이즈마다 `--pl-l` 를 다시 써 600 경계를 넘어도 갱신된다. 설정 썸네일은 기준 plL.
- 실측(얼굴 x 범위, 로비 px): 투구 360: 191~227/360 · 430: 228~270/430 · 710: 399~445/710(퀵아이콘 열 앞) · 1248: 551~655/1248. 와인드업 360: 203~269 · 430: 243~313 · 710: 376~427 · 1248: 438~536.
- 검출기: `verify/kv_sets.py` **K7** — 세트×뷰마다 `getComputedStyle(#lb-kv).--pl-l` 가 지시값 표(`PLL_DIRECTIVE`: pitchA 8.11/5.11, pitchB 16.08/19.08; 나머지 세트는 plL+이동 공식)와 ±0.01 — C3(얼굴이 화면 안·아이콘 뒤 아님)은 이동된 스프라이트 상자로 그대로 잰다. 대조 `KVSETS_NEGCTRL=shift`(`#lb-kv{--pl-l:0%!important}`).

## ② 카드 상세 팝업 — 모바일 이름 겹침 (지시 3) — `styles/32-v221.css` ④
- 원인: 30-v218 ⑤ `.cdm-card{flex:0 0 150px}` 는 가로 배치(카드 | 정보)의 **폭**인데, ≤379px 에서 `.cdm-hero` 가 세로(column)로 바뀌면 그 150px 이 **높이**가 된다 → 카드(실제 287px)가 150px 로 눌려 내용이 상자 밖으로 흘러 아래 `.cdm-name` 과 겹쳤다(첨부 43, 360px).
- 조치: `@media (max-width:379px){ #card-detail-modal .cdm-card{ flex:0 0 auto; width:150px } }`. 실측 360: 카드 150×287, 내용 바닥 334 < 이름 top 372(겹침 −38px). 380 이상 가로 배치는 변화 없음.

## ③ 뽑기 결과 초록 테두리 (지시 4) — `styles/32-v221.css` ③
- 10-v102-final.css:206 `#s-gres .card.is-new{box-shadow:0 0 0 2px rgba(34,197,94,.55),…}`(신규 카드 초록 링)을 같은 특이도·뒤 파일에서 `box-shadow:none`. 신규 'n' 배지는 남긴다.
- 검출기: `gres_cards.py` **G8** — 결과 신규 카드의 computed box-shadow 에 `34,197,94` 없음 + 배지 있음(결과 표본은 앞 2장을 신규로). 대조 `GRES_NEGCTRL=5`.

## ④ 모바일 도감 2열 (지시 5) — `styles/32-v221.css` ②
- `:where(:not([data-bp~="600"])) > #s-col .col-grid{ --card-w: clamp(130px, (100% − 간격)/2, 176px) }` — 호스트 600 미만에서 **도감만** 2열. 실측 카드 폭 320: 2열(가운데 정렬) · 360: 165 · 430: 176(가운데 정렬). 710 엠팍 틀(600 토큰 있음)·820↑ 는 종전(5열 130 / 와이드 유동).
- 뽑기 결과(`.gres-grid`)는 지시 범위 밖이라 29-v217 의 3열(104~130) 그대로. 그래서 v216 의 'G1 결과 폭 == 도감 폭' 은 600 이상에서만 보고, 폰·320 은 **G1m**(결과 104~130 · 도감 ≥130 · 도감 > 결과)로 바꿨다. **G5** 도감 3열 → **2열**(360·430), G6(320 2열 가운데) 유지. 대조 `GRES_NEGCTRL=4`(`--card-w:104px` 강제 → 3열).

## ⑤ 선수별 포트레이트 (지시 6) — `src/01-portraits.js` · `assets/portraits/` · `src/03-ui.js` cardSprite/cardSpriteImg/덱 슬롯 · `styles/32-v221.css` ①
- 키트: 80장 1122×1402 투명 PNG(장당 ~1.5MB) + manifest(`players[id].{name,team,path}`) + 엠블럼 8장. **게임 카드 80종과 id·이름이 1:1**(불일치 0).
- ⚠ **승인 에셋 무변경 원칙의 예외(명시)**: 원본 80장을 그대로 단일 HTML 에 넣으면 **+160MB** 라 납품 불가. `assets/portraits/<id>.webp` = 투명 여백 크롭 → 높이 224px(LANCZOS) → WebP q92(평균 21KB, 합 1.7MB; 병합본 49.9 → **52.2MB**, +2.3MB). 원본은 키트 zip(`C:\Users\<user>\Documents\Codex\2026-10-12\new-chat\outputs\callup-nine-portraits-v220.zip`)에만 두고 작업 트리에 복제하지 않았다(zip 납품이 160MB 가 되므로). 미러·리컬러 없음. 다시 만드는 절차는 docs/CARD_ASSETS.md §6.
- 적용: `cardSprite(c)`(도감·뽑기 결과·덱 풀 카드 `.em`) · `cardSpriteImg()` · 덱 슬롯(`dpor`) — `PORTRAITS[id]` 가 있으면 `<img class="cspr por">`, 유저캐릭터·미등록 id 는 종전 포지션 도트 스프라이트. CSS `.cspr.por{object-fit:contain; object-position:center bottom; image-rendering:auto}`(키트 README), 카드 안 58%/최대 92px, 덱 슬롯 42px. 경기 전 라인업 미리보기(03-ui.js `fc`)는 지시 범위 밖이라 도트 스프라이트 그대로(CONTINUATION d33).
- 검출기: `gres_cards.py` **G9** — 도감·결과·덱 슬롯·덱 풀 카드가 유저캐 하나를 빼고 전부 `img.por`(naturalWidth>0)이고 `assets/portraits/*` 404 없음(5뷰). 대조 `GRES_NEGCTRL=6`(`portraitSrc=()=>null`).

## ⑥ 보상 수령 연출 (지시 7) — `src/03-ui.js` claimFxBox/spawnClaimBurst/playClaimFx · `styles/32-v221.css` ⑤ · 30-v218.css ② 링 삭제
- '기존 연출' 조사: v167~v217 의 수령 연출은 **대상 발광(brightness/scale) + 화면 플래시 → 모달** 뿐이고 '터짐' 은 없었다(v179: "확산 링 + brightness 만으로 터지는 느낌"). 링 2겹(`.cb-ring`) + 조각은 v218 에서 넣은 것이다 — 즉 되돌릴 '박스가 빛나며 터지는' 과거 구현은 없다. 그래서 그 묘사를 **새로 만들었다**:
  | 단계 | 요소 | 내용 |
  |---|---|---|
  | 박스 | `.claim-box`(보상 아이콘: 로비 `.lb-home-ic` · 미션 `.ms-reward img` · 우편 `img.ml-ico`) | 눌림(.9, ±4° 흔들림) → **부풀며 2.6배 밝기**(--pop 1.3) → 되튕김 → 제자리(.9s). 아이콘이 없는 대상(시즌 행·모바일 로비 패널)은 대상 자체를 약하게(1.06) |
  | 대상 | `.claim-fx`(재정의) | 금빛으로 밝아지기만(크기 불변 — v167Claim 의 scale 1.13 은 패널 전체가 커졌다) |
  | 후광 | `.cb-halo` ×2 | **안이 찬** 방사형 발광이 박스 중심에서 2.4배까지 퍼지며 사라진다(도넛 링 아님, screen 합성) |
  | 광선 | `.cb-ray` ×12 | 원뿔 광선이 뻗었다 사라진다 |
  | 별·조각 | `.cb-star` ×8 · `.cb-sp` ×26 | 4각 별 회전 비행 · 둥근/띠 조각(v218) |
  | 플래시·모달 | `.claim-flash` · reward-modal | 그대로 |
  크기는 박스 크기 `--bs`(56~220px)에 비례 — 미션 행(34px 아이콘)과 로비 오버레이(112~176px)가 같은 CSS 로 맞는다. 로비(모바일 단일 열)는 `#lb-stage` 가 숨어 박스 = `#lb-ms` 패널(bs 220).
- 실측(1248 로비·430 로비·430 미션 화면): 발광 1 · 박스 1 · 후광 2 · 광선 12 · 별 8 · 조각 26 · 링 0 · 플래시 → 모달. prefers-reduced-motion 에선 박스·터짐 없음(기존 규칙).
- 검출기: `verify_v167.py` — 기존(발광·보이는 대상·플래시·터짐 ≥20·v219 요소 0·모달) + **후광 ≥2·광선 ≥8·별 ≥4 · `.cb-ring` 0 · `.claim-box` 재생**. 대조 `V167_NEGCTRL=burst`(spawnClaimBurst 비움 → 터짐·후광 둘 다 운다).

## 검토(Workflow 5 렌즈 + 반증 2인)와 수정
Workflow 5렌즈(kv-shift · portraits · css-cascade · claim-fx · verifier-soundness, 읽기 전용) → 발견 25건 → 반증 2인/건(에이전트 55, 뒤쪽 19건은 세션 한도로 반증 미완). 고친 것(CONTINUATION g33~g38):
- g33 모바일 도감 2열 규칙이 auto-fill 이라 560~599px 호스트에서 176px 3열 → `repeat(2, var(--card-w))` 고정 + gres 580 뷰
- g34 포트레이트 파생본은 잉크 크롭이라 폭/높이 .786~.875 — 폭 기준 높이 auto 면 카드마다 그림 높이가 달라 이름 줄이 어긋남 → 상자 aspect-ratio 176/224 + contain·bottom(실측 6장 85.3×108.5 동일)
- g35 kv_sets K7 이 변수(--pl-l)만 봄 → 렌더 offsetLeft(px ±1) 비교 · 지시값 표 세트 존재(K7t) · 리사이즈로 600 경계 통과(K7r 19.08→16.08→19.08) · 대조 render(변수는 두고 left 만 덮어씀)
- g36 수령 연출 검사가 모바일(박스=패널)에서만 → [pc] 박스=.lb-home-ic·--bs=아이콘 크기·링 0 + 대조 box/ring · 오버레이가 안 뜨면 표본 0 실패
- g37 후광 핵(.98)이 팝 순간(180~400ms) 박스를 덮음 → 핵 .7/.6 · 아이콘 없는 대상(행·패널)의 --bs 는 짧은 변 기준 ≤140 · 우편 행 overflow:hidden 이 팝을 자름 → `.ml-row.claim-fx{overflow:visible}` · claimFxBox 후보 순회
- g38 G6(320 가운데 정렬)이 repeat(2) 로 꽉 차 동어반복·대조 2 사망 → 폰 전 뷰(430/580 에 여유) · 상세 팝업 지시에 검출기 없음 → G10(≤379 카드 상자 안·이름 아래) + 대조 7 · G9 덱 슬롯 유저캐는 덱 상태로
기각(반증): 'n' 배지의 초록 맥박은 카드 테두리가 아니다 · 설정 썸네일은 기준 plL(의도) · 600/820 이중 기준은 결정 사항(d32) · 재렌더 경합은 v218 부터의 기존 동작(d36) 등.

## 검증
| 지시 | 검출기 | 대조(발화 확인) |
|---|---|---|
| ① 투수 세트 이동 | kv_sets K7(지시값 표) + C1~C4 전부 · menu_layout(기존·blue) | KVSETS_NEGCTRL=shift |
| ② 상세 팝업 | 스크린샷·실측(360 겹침 −38px) | — |
| ③ 초록 테두리 | gres_cards G8 | GRES_NEGCTRL=5 |
| ④ 도감 2열 | gres_cards G5(2열)·G6(320 가운데)·G1m/G1 | GRES_NEGCTRL=4 · =2 |
| ⑤ 포트레이트 | gres_cards G9(도감·결과·덱 슬롯·풀) · 빌드 leftover 0 | GRES_NEGCTRL=6 |
| ⑥ 보상 연출 | verify_v167 후광·광선·별·링 0·박스 | V167_NEGCTRL=burst |
게이트: 57개 스크립트 호출(게이트 체인 전 단계) · 실패 0 · GATE_EXIT=0 — v221 2026-10-12 1차 통과(알려진 간헐 F15/F18 없음: play feel 24 PASS/0 FAIL/2 SKIP · motion contract 14/0 · sprite registration 2/0 · 시나리오 PASS). 로그 scratch gate_v221.log

## 바뀐 파일
- `game.html`(v221 · 32-v221.css · 01-portraits.js) · `src/01-portraits.js`(신규) · `src/03-ui.js`(KV_SETS plShift · kvPlLeft · placeKeyVisual --pl-l · cardSprite/cardSpriteImg/덱 슬롯 · claimFxBox/spawnClaimBurst/playClaimFx)
- `styles/32-v221.css`(신규 ①~⑤) · `styles/30-v218.css`(② 링 규칙 삭제) · `assets/portraits/*.webp`(80장, 신규)
- `verify/gres_cards.py`(G1 범위·G1m·G5 2열·G8·G9·대조 4~6) · `verify/verify_v167.py`(후광·광선·별·링·박스) · `verify/kv_sets.py`(K7·PLL_DIRECTIVE·대조 shift)
- 문서: CHANGELOG/CONTINUATION/RELEASE/QA_REPORT v221 · docs/CSS_INDEX.md(v221) · docs/JS_INDEX.md(재생성) · docs/CARD_ASSETS.md §6

## 남은 것 / 결정 필요
- **'PC' 경계**: 스프라이트 이동은 600(710 틀 = PC), 얼굴 목표점은 820. 710 에서 모바일 값(16.08)을 원하면 `kvPlLeft` 와 kv_sets K7 의 기준을 `wide()`/820 으로.
- 경기 전 라인업 미리보기(fc)·구단 모달 등 카드 밖 화면의 선수 그림은 아직 포지션 도트 스프라이트 — 원하면 `cardSprite` 와 같은 분기 한 줄.
- 폴더명 변경(`rename_to_CALLUP9.cmd`)은 세션을 닫은 뒤 실행.
