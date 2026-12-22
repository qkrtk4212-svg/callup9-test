# v263 — 경기 UI 테마 7종 통합

바탕: v262(로비 치어리더 24차). 원본 패키지: `CALLUP9-Theme-Integration-v257.zip`(AGENT_HANDOFF.md 기준) — [사용자 지시 2026-12-21 '인게임 UI 테마 통합 요청'].

## 상품 · 가격(단일 기준 = `tools/ui-themes/themes.json`)
| 구분 | 테마(저장 ID) | 가격 |
|---|---|---:|
| 기본 적용 | 오리지널 블루(`old`) | 무료 |
| 기본 옵션 | 라이브 블루(`drive`) | 무료 |
| 스탠다드 | 네이비 엣지(`oldnavy`) · 네이비 크라운(`heritage`) | 각 8,000P |
| 스페셜 | 빈티지 스코어북(`classic`) · 레드 카본(`carbon`) · 픽셀 나인(`arcade`) | 각 15,000P |

유료 5종 합계 61,000P. 패키지 시안 가격(2,000P/4,000P)은 폐기. 기존 재화 지급량 · 다른 상품 가격은 그대로다.

## 무엇이 들어갔나
- **설정:** 내 프로필 → 설정 → 화면에 '경기 UI 테마' 행을 추가했다(메인 비주얼 다음, 데이터 앞). 적용 중인 테마 이름과 보유 수(보유 n / 7종)를 보여 준다.
  - '변경'을 누르면 7종을 미리 볼 수 있다. 좌우 화살표 · 스와이프 · 방향키로 넘기며, 미리 보기만으로는 선택이나 차감이 일어나지 않는다.
  - 보유한 테마는 '테마 적용'으로 바로 적용된다. 미보유는 '상점에서 보기'를 누르면 굿즈샵의 그 상품으로 간다.
- **굿즈샵:** 경기장 다음에 '경기 UI' 탭을 추가했다. 스탠다드와 스페셜 구역이 나뉘고, 각 상품에 실제 경기 화면 미리보기 · 이름 · 가격 또는 보유/적용 중 표시가 붙는다.
  - 구매 전 확인창에 가격과 구매 후 잔액이 나온다. 구매가 끝나면 바로 적용할지 묻는다. 적용하지 않아도 구매한 테마는 남는다.
  - 산 테마는 영구 보유이고, 다시 적용해도 비용이 없다.
- **경기 화면:** 점수판 · 선수 정보 · 투구 이력 · 중계 · 투구/타격 조작부에 테마를 적용한다(`#s-game` data-layout / data-kit).
  - 구장과 선수 그래픽, v257 UI 위치는 그대로다.
  - 전력투구 ON/OFF 점화 · 회전 · 안쪽 불꽃 · 대기 모션 · 버튼 눌림 효과를 포함했다.
  - 투수 교체 때 구종 수가 같으면 버튼 크기와 위치가 바뀌지 않는다.
- **저장:** 기존 프로필(v111)에 `G.player.ownedUiThemes`(유료 id 배열)와 `G.player.settings.uiTheme` 을 저장한다. 따로 만든 저장 키는 없다.
  - 신규 사용자와 기록이 없는 기존 세이브는 `old` 로 시작한다.
  - 알 수 없거나 보유하지 않은 선택은 `old` 로 되돌린다. 보유 목록에서는 무료 id · 모르는 id · 중복을 걸러낸다(`C9Themes.restore`).

## 패키지에서 바꾼 것(v258 이후 빌드에 맞추기)
- 기기 '동작 줄이기'(prefers-reduced-motion)를 직접 읽던 곳 2군데(JS)와 CSS 2블록을 게임 안 '연출 효과' 스위치로 바꿨다(`c9Reduced()` · `html.c9-rm` · 'c9motion' 이벤트). v258 에서 고친 아이폰 연출 문제가 전력투구 불꽃에서 다시 생기지 않게 하려는 것이다.
- 개발용 `?fx=` 주소 도안 선택과 느린 재생 스위치(`#dv-slow`)를 지웠다. 패키지가 이미 뺀 `?skin=` · `#dv-skins` 와 함께, 출시 빌드에는 테마를 주소로 강제하는 길이 없다.
- 결제 판정 한 자리 `C9Themes.quote(sku, player)`를 두었다. 카탈로그 가격, 보유 시 `ALREADY_OWNED`, 없는 SKU 면 `UNKNOWN_SKU` 를 돌려준다.
  - 로컬 결제(`api.js` LocalBackend.purchase)가 이 판정을 쓴다. 호출부가 넘긴 가격은 쓰지 않고, 보유 기록까지 같은 자리에서 남기며, `state:{points, ownedUiThemes}` 를 돌려준다.
  - 시즌 미션 상점 구매 집계는 기존 그대로 한 번이다.
- 클라이언트는 결제 응답의 `state` 를 반영한다. 서버 연동 경로(원격 모드)를 열었다. 원격 요청에는 SKU 만 실리고 가격은 서버가 정한다. 서버가 `ALREADY_OWNED` 를 돌려주면 차감 없이 보유만 맞춘다.
- `docs/SERVER_CONTRACT.md` 에 `uiTheme:<id>` 규칙(가격 · 보유 · 잔액 · 중복 · 시즌 집계 · 적용 테마 저장 · 프로필 응답)을 적었다.
- 패키지 원본을 `tools/ui-themes/` 로 옮겼다. 가격을 바꾸려면 `themes.json` 을 고친 뒤 `npm run build:themes`(= `install.py --sync .`), 그다음 `npm run build` 를 돌린다.
  - `install.py` 는 출시 산출물에 `prefers-reduced-motion` · `matchMedia(` · `URLSearchParams` · `location.search` · `dv-slow` 가 있으면 멈춘다.
- 패키지 문서(README · AGENT_HANDOFF)와 패키지 검사(`qa/commerce.py` · `qa/screens.py`)를 새 가격으로 고쳤다.

## 파일
- 새 파일: `src/99-c9-themes.js`(1.32MB, 미리보기 · 불꽃 그림 포함), `styles/99-c9-themes.css`(7.06MB, 7종 미리보기 PNG 포함), `tools/ui-themes/`, `verify/verify_v263_themes.py`, `tools/ui-themes/qa/base_v257.json`
- 훅: `src/02-state.js`(applyProfile 복원 · goScreen('game') 동기화 · saveGame 이 쓰기 결과를 돌려줌), `src/03-ui.js`(설정 행 · 상점 탭 · 상점 캐시 키 · 상점 본문), `game.html`(스타일 · 스크립트 1줄씩, 제목 · 배지 v263)
- `api.js`(경기 UI 테마 SKU 판정), `docs/SERVER_CONTRACT.md`, `package.json`(`build:themes` · `test:v263`)
- 합본이 약 8.4MB 커졌다(215.9 → 224.3MB).
