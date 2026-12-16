# 개발 가이드 — v146

## 준비

```bash
npm install
npm run dev
# http://localhost:8000/game.html
```

`npm install`은 ESLint·Prettier와 자동화 도구 준비에 필요합니다. 게임 자체는 바닐라 JS이지만,
인계 전에는 의존성을 설치하고 정적 검사를 실행하는 것을 기준으로 합니다.

## 소스 구조와 의존 순서

`src/*.js`는 ES module이 아닌 클래식 스크립트 11개입니다. 모두 전역 스코프를 공유합니다.
파일 번호와 `game.html`의 로드 순서가 곧 의존 순서이므로 임의로 바꾸지 마십시오.

```text
01-data → 02-state → 03-ui → 04-engine → 05-playback → 06-render
        → 07-main → 08-audio → 09-bgm → 10-gate → 11-devtools
```

현재 인라인 `onclick`은 HTML 63곳, 동적 HTML 72곳으로 총 135곳입니다.
모듈 전환은 이벤트 위임으로 이 호출부를 먼저 제거한 뒤 진행해야 합니다.

## 일반 작업 순서

```bash
# 1. 편집 후 빠른 검사
npm run check
npm run lint
npm run format:check

# 2. 표준 게이트 — 납품 전 필수 (v226 실측 52분 57초)
npm test
#   순서는 **오늘의 계약이 먼저**입니다 — 1~2초짜리 정적 계약(v214)이 맨 앞,
#   그 다음 납품본 스모크, 런타임 검출기(panel·hbp·feel·motion·cells·sprite·probe),
#   상시 검사(audio·rules·layout·메뉴 계열·vqa), 상속 검증기 17개(v167~v196),
#   마지막에 test:legacy 12개(아래 2-1).
#   v227 부터 스크립트마다 `[py.mjs] <스크립트> <초>s exit <코드>` 한 줄이 stderr 로 찍힙니다 —
#   게이트 로그에서 어느 단계가 시간을 먹는지 그 줄로 봅니다.
#   ⚠ 예전 순서는 40판 전 상속 검증기가 앞에 있어, 거기서 끊기면 오늘의 계약이
#     **한 번도 실행되지 않았습니다**(v215 점검에서 발견).
#   ⚠ "약 5분"·"25~45분" 이라고 적혀 있던 것은 둘 다 실측과 달랐습니다. 편집마다 돌릴 수 있는
#     빠른 검사는 위의 1번과 `npm run test:v214` (정적, 1~2초) 입니다.
#   v210~v213 정적 계약은 v227 에 은퇴했습니다 — v214 가 누적 상위 집합입니다
#   (verify/_retired/README.md 의 v227 절. `npm run test:v213` 등으로 손으로는 여전히 돌릴 수 있지만,
#    옛 경로·체인 편입을 요구하는 자기 등록 검사는 FAIL 로 찍힙니다 — 은퇴의 결과입니다).

# 2-1. 상속 검증기 묶음 — 게이트 맨 끝에서 돕니다 (v215 부터 게이트 안)
npm run test:legacy
#   v182·v185~v195 12개. v215 가 오늘의 계약으로 다시 겨눴습니다
#   (기본 카메라는 idleZoom(), 중계는 '3줄 이상'(cwMin), wide-game 분기, v201 예약 해제).
#   `npm test` 의 마지막 단계이고 v226 게이트에서 12개 모두 통과했습니다.
#   검사 이름에 남은 220%·2.20·187%·'정확히 3줄' 은 옛 숫자일 뿐, 단언은 현재 계약입니다.
#   이 묶음만 따로 돌리면 약 16분(v227 감사의 코드 기반 추정 — 실측은 위 [py.mjs] 줄로 확인).

# 3. 릴리스 게이트 — 버전을 올려 배포할 때 (실측 1시간 남짓)
npm run test:all
#   = test:wiring → (표준 게이트) → matrix → soak → sets → css → balance → vqa:full
#   ⚠ 2단계가 표준 게이트이므로, 그것이 끊기면 아래 6개는 실행되지 않습니다.
#     v211~v214 네 판 동안 실제로 그랬습니다.

# 4. 납품물 증명 — 납품 직전
python tools/release_package.py          # sha256 기록 (+ --zip 이면 전체 패키지)
```

`npm run test:wiring`은 **검증 배선 자체**를 검사합니다. package.json·이 문서가 삭제된
스크립트를 가리키거나, 상시 체인에서 검증기가 빠지거나, Chromium 경로 폴백이 없는
스크립트가 생기면 실패합니다. v147~v165 동안 `test:audio`가 삭제된 파일을 가리켜
**`&&` 체인이 3단계에서 끊긴 채 아무도 눈치채지 못한** 사고의 재발 방지 장치입니다.

Chromium 자동 탐색은 `CHROME_BIN` → `chromium` → `google-chrome` → 번들 경로 순입니다.

## 연출 회귀 — `npm run test:vqa`

엔진 검증기(rules_oracle·scenario_matrix·sim_soak)는 **상태값**만 봅니다. 화면의 배우가
시간축에서 어떻게 움직이는지는 보지 않으므로, "주자가 멈춰 있다 / 같은 진루를 두 번
연출한다 / 홈에서 즉시 사라진다 / 타자가 엉뚱한 베이스로 뛴다" 같은 결함은
**엔진 검증을 전부 통과합니다**(v165에서 8건이 이 경로로 누적돼 있었습니다).

`verify/visual_qa.py`가 이 공백을 담당합니다.

```bash
npm run test:vqa        # core 프로파일 17케이스 — 연출 함수별 대표 경로 1회씩 (약 3분)
npm run test:vqa:full   # 47케이스 전량 (약 8분)
python3 verify/visual_qa.py --seed 99 --out verify/vqa_s99.json   # 시드 교차 검증
```

동작 방식은 마스터 주입으로 원하는 상황(주자·아웃·결과)을 강제 재현하고, 매 프레임
배우 좌표를 샘플링해 8종 검출기로 판정하는 것입니다.

visual_qa 는 케이스 사이를 1초 넘게 쉬므로 '안타 직후 도루' 처럼 **붙은 순서**의 경합은 못 봅니다.
그 몫은 `npm run test:ballown`(`verify/ball_owner_probe.py`, v237)이 맡습니다 — 강제 케이스를 같은 타석 경계에서
이어 붙이고, 공을 가져간 연출(삼진 · 도루)이 그 공을 **혼자** 쓰는지(다른 흐름의 공 호 · 대입이 끼지 않는지) 쓰기마다 스택으로 가릅니다.

| 검출기 | 잡는 결함 |
|---|---|
| teleport | 속도 0.55u/ms 초과 이동 = 순간이동·위치 리셋 |
| ghost_respawn | 임시 주자가 원 베이스에서 재출현 = 이중 주루 연출 |
| frozen | 진루해야 할 주자가 원 베이스에 상주 = 정지 |
| vanish_at | 점멸 아웃이 아닌 즉시 소멸 |
| endpoint | 연출 종료 후 화면 주자 배치 ↔ 엔진 finalBases 대조 |
| ball_path | 공이 거쳐야 할 지점(펜스·베이스·포물선 높이) 통과 |
| fx_missing | 상황별 이펙트·효과음 누락 |
| batter_path | 타자가 도달해야 할 베이스 미도달·불필요 주루 |

**연출 코드(`src/06-render.js`)나 주자 상태 로직(`src/04-engine.js`)을 수정하면
`test:vqa`만으로 끝내지 말고 `test:vqa:full`을 시드 2개 이상으로 돌리십시오.**
새 연출 함수를 추가했다면 `PROFILES["core"]`에 대표 케이스를 추가해야 합니다
(추가하지 않으면 그 경로는 상시 게이트에서 영원히 검사되지 않습니다).

## 오디오 수정 절차

v147에서 파일 음원(OGG/MP3 + `assets/audio/manifest.json`)을 폐기하고 **전량 합성**으로
전환했습니다. `tools/generate_audio.py`·`verify/audio_contract.py`는 그때 함께 삭제됐으므로
더 이상 존재하지 않습니다.

음색·시퀀스는 `src/08-audio.js`(SFX 뱅크)와 `src/09-bgm.js`(트랙·큐 스코어)에서 직접 정의합니다.

```bash
npm run test:audio          # verify/audio_runtime.py — 실제 브라우저에서 합성·재생 스모크
npm run test:audio -- --help
```

검사 내용은 AudioContext 기동, SFX 뱅크 키 수, `BGM.start('game')` 후 재생 상태,
트랙 수(정규 8 + 큐 스코어 2), 큐 이벤트 수, 페이지 JS 오류 유무입니다.

### 연출 동기 변경

오프닝이나 카드 뽑기 화면 타이밍을 바꾸면 다음 세 곳을 함께 수정해야 합니다.

1. `opening.html` 또는 `src/03-ui.js`의 실제 애니메이션 시점
2. `src/09-bgm.js`의 `CUE` 스코어 이벤트 시점(`ev[].t`)과 `endAt`

두 값이 어긋나면 화면과 소리가 따로 놉니다. `npm run test:audio`가 큐 이벤트 수와
`endAt` 존재를 확인하지만 **시점 일치까지는 검사하지 못하므로**, 타이밍을 바꿨다면
실제로 오프닝을 재생해 눈과 귀로 확인하십시오.

## 경기 SFX 연결 원칙

사운드는 결과 판정 시점이 아니라 화면에서 동작이 보이는 프레임에 연결합니다.

- 공이 손을 떠나는 프레임 → `pitch` 또는 `throw`
- 배트와 공이 만나는 프레임 → `bat_hit` / `bat_extra` / `bat_homer`
- 미트 또는 글러브 접촉 → `mitt` / `catch`
- 베이스 접촉 → `base_step`
- 슬라이딩 시작 → `slide`
- 판정 표시 → `out`, `steal_safe`, `steal_out`
- 홈 플레이트 도달 → `run_score`

동일 결과음을 `src/02-state.js` 같은 결과 처리 단계에서 다시 울리지 마십시오.

## CSS 수정

CSS는 `styles/` 10개 파일로 분리되어 있으며 파일 번호가 캐스케이드 순서입니다.
같은 선택자가 여러 번 정의되므로 `docs/CSS_INDEX.md`에서 최종 정의 위치를 먼저 찾으십시오.

```bash
npm run test:css:save
# 수정
npm run test:css
npm run test:layout
```

`callup-nine-merged.html`은 산출물이므로 직접 수정하지 마십시오.

## 표준 테스트와 확장 테스트

`npm test`는 반복 실행 비용이 제한된 인계 필수 검증만 포함합니다.
`test:matrix`는 실제 경기 상태가 특정 조건에 도달할 때까지 플레이하는 확장 검사이며,
현재 일부 실행에서 300초 상한에 도달합니다. 실패를 숨기지 않도록 종료 코드 124를 반환합니다.

## 운영 배포 전 체크

- `DEV_TOOLS = false`
- `TAP_GATE` 유지 여부를 대상 웹뷰 자동재생 정책과 함께 결정
- Android/iOS 실기기에서 OGG 또는 MP3 폴백 확인
- 화면 잠금·앱 전환 후 BGM 복귀 확인
- 저사양 기기에서 첫 디코드 지연과 메모리 확인
- LocalBackend 데모 데이터를 RemoteBackend로 전환
- 기존 저장 데이터 마이그레이션 테스트

## 현재 알려진 구조 부채

| 항목 | v146 실측 |
|---|---:|
| `src/*.js` | 11개 · 9,910줄 |
| 대형 파일 | `03-ui` 2,436 · `06-render` 2,360 · `04-engine` 1,951줄 |
| 인라인 `onclick` | 135곳 |
| 이벤트 리스너 | add 65 : remove 14 |
| 빈 `catch` | 50곳 |
| 단일 병합본 | 약 42.5 MiB |
| 오디오 원본 | 45논리 자산 × 2포맷, 약 5.9MB |

대형 파일을 단순 분할하면 전역 결합과 로드 순서 위험만 늘어납니다. 신규 기능은 먼저 명확한
API 경계를 만든 뒤 화면·엔진 단위로 분리하십시오.
