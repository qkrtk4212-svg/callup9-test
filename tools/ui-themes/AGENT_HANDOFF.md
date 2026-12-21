# CALL UP 9 · 경기 UI 테마 통합 안내

> **v263 통합 상태(2026-12-21)** — 이 폴더(`tools/ui-themes/`)가 게임 저장소 안의 원본이다. 가격은 스탠다드 8,000P · 스페셜 15,000P(합계 61,000P)로 확정됐고
> 아래 표도 새 가격이다. 이식은 끝났다: `python -I tools/ui-themes/install.py --sync .` 가 `src/99-c9-themes.js` · `styles/99-c9-themes.css` 를 다시 쓰고
> 훅(02-state · 03-ui · game.html)은 이미 들어가 있으면 그대로 둔다. 그다음 `npm run build`. 검증은 `verify/verify_v263_themes.py`.
> v263 에서 바뀐 것: 기기 '동작 줄이기' 대신 게임 안 '연출 효과'(c9Reduced · html.c9-rm)를 따름 · 개발용 `?fx=` · 느린 재생 스위치 제거 ·
> 결제 판정(`C9Themes.quote`)을 로컬 Api 와 서버 계약(docs/SERVER_CONTRACT.md)이 같이 씀 · 서버 연동 경로(가격은 서버가 정함) 열림.

## 작업 범위

v257 기준 경기 화면 7종을 기존 프로필 설정과 굿즈샵에 연결한다. 적용 대상은 작업 중인 게임의 소스 사본이다. 이 패키지의 기준은 `callup-nine-v257.html`이며 후속 버전의 경기 로직, 그래픽, 상점 항목, 저장 필드를 유지한다. 기존 전체 HTML 교체 없이 아래 변경점만 이식한다.

**출시 기본값은 `old`다.** `drive`도 무료다. 예전 시안의 초기값 `heritage`, 개발용 `?skin=` 선택, 배속 메뉴의 `#dv-skins`는 출시 경로에서 제외했다. 이전 Aligned 시안이 이미 붙은 작업본이라면 중복된 장식 스크립트, 버튼 이벤트, 불꽃 모듈, 스타일을 먼저 식별하고 한 세트만 남긴다.

## 상품 및 저장 규격

`themes.json`이 이름, 정렬, 가격, SKU, 표시 문구, 외관 키의 기준이다. 내부 식별자는 변경하지 않는다. 표의 가격은 한 테마 기준이다.

| 이전 시안 | 표시 이름 | 저장 ID 및 data-layout | data-kit | 판매 구분 | 가격 | SKU |
|---|---|---|---|---|---:|---|
| v257 기존 | 오리지널 블루 | old | drive | 기본 적용 | 0P | 없음 |
| 기존 | 라이브 블루 | drive | drive | 기본 옵션 | 0P | 없음 |
| v257 네이비 클래식 | 네이비 엣지 | oldnavy | heritage | 스탠다드 | 8,000P | uiTheme:oldnavy |
| 네이비 클래식 | 네이비 크라운 | heritage | heritage | 스탠다드 | 8,000P | uiTheme:heritage |
| 클래식 | 빈티지 스코어북 | classic | classic | 스페셜 | 15,000P | uiTheme:classic |
| 카본 | 레드 카본 | carbon | carbon | 스페셜 | 15,000P | uiTheme:carbon |
| 아케이드 | 픽셀 나인 | arcade | arcade | 스페셜 | 15,000P | uiTheme:arcade |

- `G.player.settings.uiTheme`에는 선택한 **저장 ID** 하나만 쓴다. `data-kit`은 서로 다른 테마가 공유하므로 저장 키로 쓰지 않는다.
- `G.player.ownedUiThemes`에는 산 테마의 ID만 배열로 저장한다. 무료 2종의 보유 여부는 계산한다. 구입 내역을 불러올 때 알 수 없는 값, 무료 ID, 중복을 걸러낸다.
- 신규 프로필, 신규 필드가 없는 세이브, 미보유·미등록 ID 선택은 `old`로 복귀한다. 예전 프로필을 읽을 때 이전 이용자의 보유 목록을 물려받지 않도록 불러온 프로필에서 직접 정규화한다.
- v257의 `saveGame()`이 `G.player`를 함께 저장한다. 기존 v111 프로필 구조와 초기화 경로를 사용하며 별도 저장 키를 만들지 않는다. 저장 실패 시 세션에만 남을 수 있음을 표시한다.

## 소스 통합 순서

`port/`는 바로 복사할 수 있는 빌드다. v257의 `game.html`, `src/02-state.js`, `src/03-ui.js`가 있는 소스 루트에서 실행한다. 아래 첫 줄의 경로는 압축을 푼 폴더에 맞춘다.

```powershell
$kit = 'C:/CALLUP9_UI/powerfx/theme-release'
git apply --check "$kit/port/hooks.patch"
```

검사가 성공하고 두 대상 파일이 아직 없으면 아래를 실행한다. 파일이 이미 있으면 차이를 검토하고 기존 수정과 합친다. 패치가 맞지 않는 후속 버전에는 아래 표를 따라 같은 기능의 함수에 이식한다.

```powershell
if ((Test-Path 'src/99-c9-themes.js') -or (Test-Path 'styles/99-c9-themes.css')) { throw '기존 테마 모듈 확인 필요' }
git apply "$kit/port/hooks.patch"
if ($LASTEXITCODE -ne 0) { throw '패치 적용 실패' }
Copy-Item -LiteralPath "$kit/port/src/99-c9-themes.js" -Destination 'src/'
Copy-Item -LiteralPath "$kit/port/styles/99-c9-themes.css" -Destination 'styles/'
python -B -X utf8 merge.py
```

| 대상 | 삽입 지점 및 역할 |
|---|---|
| `game.html` | 마지막 스타일 링크 뒤에 테마 CSS를 놓고 연속된 게임 스크립트 묶음 마지막에 테마 JS를 한 번만 넣는다. |
| `src/02-state.js` · `applyProfile` | `Object.assign(G.player, d.player)` 직후 `window.C9Themes.restore(d.player)`로 보유 목록과 선택을 복원한다. |
| `src/02-state.js` · `goScreen` | 경기 진입 시 `window.C9Themes.sync()`를 호출해 첫 프레임에 반영한다. |
| `src/02-state.js` · `saveGame` | 기존 저장과 덱 상태 갱신을 보존하고 마지막에 `return wrote`를 추가한다. 테마 변경 시 저장 성공 여부를 확인하는 데 쓴다. |
| `src/03-ui.js` · `profileSettingsHTML` | 화면 섹션의 메인 비주얼 다음, 데이터 섹션 앞에 `window.C9Themes.settingsHTML()`을 삽입한다. |
| `src/03-ui.js` · `SHOP_CATS` | 경기장 다음에 `uiTheme` 키와 ‘경기 UI’ 탭을 넣고 기존 6개 탭은 유지한다. |
| `src/03-ui.js` · `shopStateKey`, `buildShopBodyHTML` | `uiTheme`일 때 각각 `shopKey()`, `shopHTML()`을 반환한다. 기존 의상 하위 분기보다 먼저 처리한다. |

`99-c9-themes.js`는 v257과 같은 일반 스크립트로 로드한다. 전역 렉시컬 변수인 `G`, `_shopCat`과 기존 함수들을 직접 참조한다. 모듈 번들러를 쓴다면 같은 의존성을 전달한다. `window.G`로 치환하면 동작하지 않는다.

## 상점과 미리보기

- 프로필의 **설정 → 화면 → 경기 UI 테마 → 변경**에서 7종을 미리 본다. 미리보기의 화살표, 좌우 스와이프, 방향키는 선택 저장이나 포인트 차감을 일으키지 않는다. 미보유 테마에서 **상점에서 보기**를 누르면 해당 상품이 열린다.
- **굿즈샵 → 경기 UI**에는 스탠다드 2종과 스페셜 3종을 진열한다. 보유 상품을 다시 열면 적용 버튼만 보인다. 현재 적용 중인 테마는 버튼을 비활성화한다.
- 결제 전 잔액, 보유 상태와 중복 입력을 확인한다. 확인 후 `Api.purchase(sku, price)`를 한 번 호출한다. v257 로컬 API가 포인트를 차감하고 시즌 미션을 집계한다. 별도 차감이나 `Season.track('shop')` 재호출을 추가하지 않는다.
- 결제 성공 시 보유 목록을 먼저 저장하고 상점 캐시와 잔액을 갱신한다. 적용 여부를 다시 묻는다. 이때 취소해도 구입한 테마는 유지한다. 부족·결제 취소·API 오류에는 구매 처리하지 않는다.
- **서버 연동 범위(v263)** · 원격 구매 경로를 열었다. 원격 요청에는 SKU 만 실리고 가격 · 보유 · 잔액 · 중복은 서버가 판정한다(docs/SERVER_CONTRACT.md `uiTheme:<id>`). 클라는 성공 응답과 `ALREADY_OWNED` 거절에 실린 `state:{points, ownedUiThemes}` 를 반영하고, 그 밖의 실패에는 아무것도 바꾸지 않는다. 서버가 이 SKU 를 등록하기 전에는 원격 모드로 바꾸지 않는다(구매가 '구매 실패'로 끝난다).

## 수정과 검증

`theme.js`는 카탈로그를 넣기 전의 템플릿이다. `theme.css`는 설정·상점·미리보기, `engine/field.css`와 `engine/field.js`는 경기 중 표시와 모션을 담당한다. `screens/`의 390×844 캡처는 미리보기에서만 쓴다. 실제 구장과 선수는 원래 게임이 렌더링한다. 투수 교체 시 보유 구종 수가 같으면 이름·등급·결정구 표시가 바뀌어도 크기와 위치가 유지된다.

카탈로그 또는 템플릿 변경 후 새 경로로 다시 내보낸다. Python 표준 라이브러리만 필요하다. `--source`에는 패치를 넣기 전 소스 트리를 지정한다. CSS·JS만 다시 만들려면 이 인수를 생략한다.

```powershell
python -B -X utf8 install.py --export port-new --source C:/CALLUP9/ws_v257
```

원본 단일 파일로 별도 적용판을 만드는 방식은 [README](README.md)를 참고한다. 이 방식은 v257 원본의 SHA-256을 확인하며, 소스 패치와 중복 적용하지 않는다. 원본 SHA-256은 `936b65325facdd9e712be4edaed9e541d4576a9dec120c749b8a6c3df75f38a7`이다.

패키지 루트에 `CALLUP9-Themes-v257.html`을 생성한 뒤 Python Playwright와 Chrome이 있는 환경에서 실행한다. 임시 Chrome 프로필에서만 동작하며 실제 사용자 세이브를 열지 않는다.

```powershell
python -B -X utf8 qa/screens.py
python -B -X utf8 qa/commerce.py
python -B -X utf8 qa/match.py
```

- 설정의 기본 적용과 7종 탐색, 무료 전환, 미보유 상품으로 이동, 상점 5종, 기존 경기장 탭 복귀를 확인한다.
- (v263) 신규 20,000P 계정은 스페셜 1종 구매 후 5,000P, 별도 테스트 계정(61,000P)은 5종 구매 후 0P가 남는지(총 61,000P 차감), 적용 보류·잔액 부족·구매 취소·보유 상품 재선택·재실행·초기화가 정상인지 확인한다.
- 320×568, 390×844, 710×800, 1440×900에서 경기장·HUD·투구 조작부 좌표, 구종 선택, 전력투구 ON/OFF와 점수판 터치를 비교한다. 새 버전에서 의도적으로 좌표가 달라졌다면 기준 캡처도 함께 검토한다.
- 결과는 `qa/`의 JSON에서 확인한다. 브라우저의 터치 모의 검증 결과이므로 실제 모바일 앱의 WebView와 서버 배포 검증은 별도 범위다.
