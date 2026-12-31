# 엠팍 콜업나인 (mpark call-up9) — v269 소스

MLBPARK 웹뷰용 HTML5 픽셀아트 야구 카드 배틀 게임. 바닐라 JavaScript + Canvas 2D, 프레임워크 · 번들러 없음.
이 저장소는 **개발용 분리 소스**다. 납품용 단일 HTML(약 285 MB)은 빌드 산출물이라 넣지 않았다(`npm run build` 로 만든다).

## 이 패키지 (v269 · GitHub 업로드용)

- 모든 파일이 25 MB 미만(최대 약 10 MB) — GitHub 파일 한도 안. 웹 업로드는 한 번에 100개까지라 `git` 으로 올리는 것을 권한다.
- 빠진 것: 빌드 산출물(`callup-nine-merged.html`), 검증 스크린샷 · 비교 이미지, 로그, 옛 공터맵 백업. 지난 판의 CHANGELOG · QA · RELEASE · CONTINUATION 은 `docs/history/` 로 옮겼다(최신 판만 루트).
- 서버 연동 준비: 재화 · 가챠 · 보상 같은 권위 동작은 `api.js` 한 곳(LocalBackend ↔ RemoteBackend)을 거친다. 엔드포인트 계약은 [docs/SERVER_CONTRACT.md](docs/SERVER_CONTRACT.md).
- 맵: `maps/1.0.0/` 은 경기 중 HTTP 로 읽는 고해상도 타일(문서 밖). 없으면 `assets/` 의 기본 그림으로 경기한다. 등록 정보는 `src/06-maps-reg.js`, 로더는 `src/06-maps.js`.
- 선수 그림(v267 새 도트): 엔진 `src/05-v267b-dots.js`(window.DOT9) · 자료 `src/05-v267a-dots-data.js` + `assets/characters_v9/`(색 번호 판 · zlib 묶음, 생성 파일이라 손으로 고치지 않는다). 검사 `node verify/verify_v267_dots.mjs`(약 2초).
- **버그 사냥꾼**은 선수 장비 → 상점 → 전신에서 장착한다. 정식 명칭과 로어는 상품 상세에서 확인한다. `src/05-v269-hunter.js`와 `assets/hunter269/`를 함께 배포한다. 검사 명령은 `node verify/verify_v269.mjs`다.
- **이전 그림**을 선택하려면 설정 → 화면 → 선수 그림 또는 주소에 `?dots=old`를 사용한다. v268 소스로 복귀하는 절차는 `CHANGELOG_v269.md` 0절에 있다.
- 이전 선수 그림(되돌리기용): `src/06-character-pack.js` + `assets/characters_v8/`(V8.5 팩 · `tools/bake_v8_pack.py`), 선수별 얼굴 · 머리카락 `src/23-v252-faces.js` + `assets/faces80/`(원본 팩 `tools/hair80/`).
- 상점 의상 · 치어리더(v255): 의상 런타임 `src/05-v255a~c-*.js` + `assets/shop/`(원본 표 `tools/shop24/`), 치어리더 `src/06-v255-cheer.js` + `assets/cheer/`. 응원석 무대 · 발 좌표는 v256 맵팩(`C9StadiumPack` · `maps/1.0.0/cheer-20261218/`), 경기장 동작은 v257 128px 셀 시트(`assets/cheer/field/*-v1.png`). 로비 동작은 v259 전신 프레임(`src/05-v259-lobby-data.js` + `assets/cheer/lobby15/`).
- 경기 UI 테마(v265): 7종(무료 2 · 스탠다드 8,000P ×2 · 스페셜 15,000P ×3). 가격 · 이름의 기준은 `tools/ui-themes/themes.json` 하나 → `npm run build:themes` 가 `src/99-c9-themes.js` · `styles/99-c9-themes.css` 를 다시 만든다. 결제 판정 `C9Themes.quote`(로컬 `api.js` 와 서버 계약 `docs/SERVER_CONTRACT.md` 공용). 검증 `verify/verify_v265_themes.py`.
- 중단 경기 재개 · 기권 · 12시간 몰수패(v266): `src/99-z-resume.js` · `styles/99-z-resume.css`(window.C9Interrupted) — 게임시작 위 '몰수패까지 HH:MM' 스티커 · 기권 재확인 · 재입장 때 이어하기/보류/기권. 지금은 로컬 저장 기준이며 온라인 복구 · 만료 · 중복 정산 방지는 서버 계약 필요([docs/SERVER_CONTRACT.md](docs/SERVER_CONTRACT.md) §6).
- 인게임 연출(v266): A급 8종(홈런 · 역전 · 병살 · 삼중살 · 끝내기 · 풀카운트 · 만루홈런 · 사이클링)은 v12 확정 연출 `src/06-v266-major-fx.js`(window.C9Major — `tools/major-fx/port.py` 로 생성, 손으로 고치지 않음), B/C 배너 · 팝업은 `src/06-render.js` 의 CallupEvent(v7).
- 미니게임 v7(v266): 벤치클리어링 · 도루 저지 `src/06-v266-minigames.js`(window.C9MG) · `styles/59-v266-minigames.css` · `assets/minigame/`. 검사기 `verify/verify_v266_majorfx.py` · `verify/verify_v266_minigames.py`.
- 판마다 바뀐 점: 루트 `CHANGELOG_v269.md`, 지난 판은 `docs/history/`.

## 5분 안에 실행

```bash
npm run dev
# http://localhost:8000/game.html
```

개발 소스인 `game.html`은 외부 이미지·오디오를 읽으므로 HTTP 서버로 실행해야 합니다.
배포 산출물 `callup-nine-merged.html`은 모든 에셋을 인라인한 단일 파일입니다.

## 배포본 생성

```bash
npm run build
# → callup-nine-merged.html (현재 약 42.5 MiB)
```

`merge.py`가 다음 항목을 단일 HTML에 인라인합니다.

- `styles/*.css`
- `src/*.js`, `api.js`
- `opening.html`
- 이미지·폰트
- `assets/audio/manifest.json`
- OGG/MP3 오디오

마지막 출력의 `leftover asset refs: 0`이 필수입니다.

## 구조

```text
game.html              화면 마크업
styles/                 CSS 22개. 파일 번호가 캐스케이드 순서
opening.html            오프닝 시퀀스. 부모 창에 사운드 동기 신호 전송
src/01-data.js          카드 80종 · 구단 8팀 · 세트 효과 · 티어표
src/02-state.js         세이브·마이그레이션·화면 전환·기록
src/03-ui.js            로비·덱·도감·상점·가챠·모달
src/04-engine.js        야구 시뮬레이션 엔진
src/05-playback.js      경기 중계 재생 제어
src/06-render.js        Canvas 렌더링·동작 프레임·경기 SFX 큐
src/07-main.js          경기 종료·결과·초기화
src/08-audio.js         자산 기반 공용 오디오 코어·SFX·햅틱
src/09-bgm.js           BGM·오프닝/가챠 큐·화면별 트랙 전환
src/10-gate.js          TAP TO START·오프닝 동기
src/11-devtools.js      개발용 오류 오버레이
assets/audio/           원본 BGM·큐·SFX와 manifest.json
api.js                  LocalBackend / RemoteBackend 전환 계층
tools/generate_audio.py 오리지널 오디오 결정론적 생성기
verify/                 규칙·오디오·레이아웃·시나리오 검증
```

`src/*.js`는 ES module이 아니라 클래식 스크립트입니다. 전역 스코프를 공유하므로
`game.html`의 `<script>` 순서와 파일 번호를 바꾸면 안 됩니다.

## 오디오

v146부터 런타임 오실레이터 합성 방식을 폐기하고 사전 렌더링된 음원 자산을 사용합니다.

- 7개 BGM: 타이틀·로비·대전 전·경기·승리·무승부·패배
- 2개 연출 큐: 오프닝·카드 뽑기
- 36개 SFX: UI·투구·타격·포구·송구·주루·득점·관중·결과
- OGG 우선, 재생 불가 환경은 MP3 자동 폴백
- 제3자 샘플·멜로디 없이 프로젝트용으로 생성

음원을 다시 만들 때:

```bash
npm run generate:audio
npm run test:audio
npm run build
```

키·경로·길이·연출 동기 계약은 `assets/audio/manifest.json`에 있습니다.
상세 내용은 `docs/AUDIO_SYSTEM.md`를 참고하십시오.

## 검증

### 표준 인계 검증

```bash
npm test
```

표준 검증은 다음을 순서대로 실행합니다.

1. 병합 빌드 및 외부 참조 0건 확인
2. JavaScript 전 파일 문법 검사
3. 오디오 자산·키·길이·화면 타임라인 계약 검사
4. 야구 규칙 오라클 72케이스
5. 6뷰포트 × 8화면 레이아웃 회귀

### 확장 검증

```bash
npm run test:audio:runtime  # 실제 브라우저 디코드·재생
npm run test:matrix         # 라이브 상황 매트릭스, 300초 상한
npm run test:soak           # 자동 경기 소크
npm run test:sets           # 세트·마이그레이션
npm run test:css            # 계산 스타일 회귀
npm run test:balance        # 덱 밸런스
npm run test:all            # 위 확장 검증 묶음
```

브라우저 자동화가 Chromium을 찾지 못하면 다음처럼 지정합니다.

```bash
CHROME_BIN=/path/to/chromium npm test
```

현재 라이브 상황 매트릭스는 일부 환경에서 300초 안에 끝나지 않는 알려진 문제가 있습니다.
표준 인계 검증에서는 분리했으며, 원인은 `docs/QA_HANDOFF_v146.md`에 기록했습니다.

## 문서

- `docs/QA_HANDOFF_v146.md` — 개발자 인계 적합성 평가·수정 내역·잔여 위험
- `docs/AUDIO_SYSTEM.md` — 기존 오디오 평가·신규 음악 설계·큐/SFX 계약
- `docs/changelog/CHANGELOG_v146.md` — 이번 버전 변경 내역
- `docs/CHANGELOG_INDEX.md` — v111~v146 변경 이력
- `docs/SERVER_CONTRACT.md` — RemoteBackend API 계약
- `docs/CSS_INDEX.md`, `docs/JS_INDEX.md` — 코드 탐색 보조
- `CONTRIBUTING.md` — 수정·검증 절차와 주의점
- `TECH_DEBT.md` — 현재 기술 부채와 우선순위

## v167 메타 시스템 요약

| 시스템 | 위치 | 진입 |
|---|---|---|
| 일일 미션 | `s-mission` [일일] 탭 | 로비 미션 패널 클릭 |
| 주간 보상 | `s-mission` [주간] 탭 | 로비 미션 패널 클릭 → 주간 탭 |
| 홈인 보상 | 로비 주루상황도 오버레이 | 4/4 달성 시 자동 노출 |
| 한 판 더 | 결과 화면 우측 상단 | 경기 종료 후 |
| 프로필·칭호·설정·마스터 | `#profile-modal` | 로비 아바타 / 톱니 |
| 가챠 마일스톤 | 가챠 확률표 하단 | 카드 뽑기 화면 |
| 파크 팩터 | 대진 화면 구장 안내 | 경기 시작 전 자동 |

주요 상수는 전부 `src/01-data.js` 말미에 모여 있습니다.

```js
RESET_HOUR = 4              // 일일·주간 리셋 기준 시각(KST)
WEEKLY_REWARDS[]            // 주간 보상 7칸
GACHA_MILESTONE             // 누적 뽑기 마일스톤 (step/first/inc/cap)
PARK_FACTORS{}              // 구장별 파크 팩터
TITLES[] / AVATARS[]        // 칭호 / 프로필 이미지
SEASON_CARRY_RATE = 0.5     // 시즌 소프트 강등 이월 비율
SEASON_WELCOME_RP  = 10     // 새 시즌 시작 승점 하한
```

## 운영 적용 전 설정

```js
// src/10-gate.js
const TAP_GATE = true;    // 자동재생 정책 대응. 운영 웹뷰에서도 유지 권장

// src/11-devtools.js
const DEV_TOOLS = false;  // 운영 배포에서는 반드시 false
```

운영 전에는 실제 대상 Android/iOS 웹뷰에서 오디오 지연·메모리·백그라운드 복귀,
RemoteBackend 연결, 저장 데이터 마이그레이션을 별도로 검수해야 합니다.
