# SEASON.md — 시즌 미션 (v217)

[사용자 지시] "미션에 시즌 보상 추가. 3개월 기준으로 둔 시즌에 이룰 만한 다양한 업적들을 미션으로 마련할 것."

구현: `src/13-season.js` (정의·집계·판정·시즌 탭 화면) · `api.js` (`claimSeason`) ·
`styles/28-v217-mail-season.css` · 미션 화면 세그먼트 `[일일][주간][시즌]` (`game.html #s-mission`).
검증: `verify/mail_season.py` (`npm run test:mail`).

---

> **v239(2026-12-07 · 30차)**: 시즌은 이제 **달력 분기**다 — `SEASON_DEFS` 표 대신 `seasonDefByNo(n)` 이 번호에서 날짜를 만든다
> (`S1` = 2026년 4분기 '베타 시즌 1' 그대로 · `S2` = 2027년 1분기 '2027 1분기 시즌' …). 아래에서 `SEASON_DEFS` 라고 적은 곳은 그 함수로 읽는다.
> 다음 시즌은 손으로 추가하지 않는다. 랭크 승점 이월(80%)도 같은 시즌 경계에서 일어난다 — `docs/RANK.md`.

## 1. 시즌 정의 — `SEASON_DEFS`

| id | 이름 | 기간(KST 달력) | 비고 |
|---|---|---|---|
| `S1` | 베타 시즌 1 | 2026-10-01 ~ 2026-12-31 | 3개월 |

- **경계는 RESET_HOUR(04:00)** — 일일/주간 리셋과 같은 기준. 첫날 04:00 에 열리고 마지막 날의 **다음 날 04:00** 에 닫힌다.
- 시각은 `Api.now()` 로만 읽는다(서버 전환 시 서버 시각이 그대로 기준).
- `Season.current()`: 진행 중 시즌 → 없으면 **마지막으로 시작했던 시즌을 '종료' 상태로** 계속 보여 준다 → 아무 시즌도 안 열렸으면 첫 시즌을 '예정' 으로.
- 다음 시즌은 `SEASON_DEFS` 에 한 줄 추가하면 된다. 서버가 생기면 같은 표를 서버가 들고 판정한다.

## 2. 유저 상태 — `G.season`

```js
G.season = {
  id:'S1', startedAt:ms,
  stats:{ games, wins, losses, draws, streak, streakBest,
          hr, hits, so, sb, runs,
          gacha, newCards, trains, shop, daily, weekly, loginDays:['2026-10-6', …] },
  claimed:['s_first', …],
  history:[ {id:'S0', stats:{…}, claimed:[…], endedAt:ms} ]   // 최대 4개
}
```

- `Season.state()` 가 늦게 만든다. 세이브/복원은 `02-state.js` 가 `season` 필드로 이미 다룬다.
- **시즌 교체 규칙**: `G.season.id !== Season.current().id` 이면 이전 시즌 `{id, stats, claimed, endedAt}` 을
  `history` 맨 앞에 넣고(4개 초과분은 버림) `stats`·`claimed` 를 비운다. 구 세이브에 빠진 통계 키는 0 으로 채운다.
- 시즌이 **진행 중이 아닐 때**(종료/예정) `track`/`onGame` 은 세지 않는다. 받지 않은 보상은 다음 시즌이 열리기 전까지 수령할 수 있다.

## 3. 집계 훅 — 발생 지점마다 한 줄

| 통계 | 어디서 | 훅 |
|---|---|---|
| games · wins/losses/draws · streak/streakBest · hr · hits · so · sb · runs | `showResult` (`src/07-main.js`) — `accumulateCareer` 직후 | `Season.onGame(savedRecord, won, draw)` — 박스스코어 `box.player` 의 타자 hr/sb, 팀 안타 h, 투수 so, 득점 score1 |
| gacha · newCards | `applyGachaResult` (`src/03-ui.js`) | `Season.track('gacha', n)` / `Season.track('newCards', 신규 수)` |
| trains | `doCardTraining` / `doTraining` (`src/03-ui.js`) | `Season.track('trains')` |
| shop | `LocalBackend.purchase` (`api.js`) | `Season.track('shop')` |
| daily | `LocalBackend.claimDaily` (`api.js`) | `Season.track('daily')` |
| weekly | `LocalBackend.claimWeekly` (`api.js`) — 7차전 수령 시 | `Season.track('weekly')` |
| loginDays | `LB.render` 출석 줄 (`src/03-ui.js`) | `Season.track('login')` — `lbToday()` 를 하루 1회만 push |

훅은 전부 `if(window.Season)` 로 감싼다. 무승부는 연승을 끊지 않는다(패배만 끊는다).

## 4. 미션표 — `SEASON_MISSIONS` (19개)

| 분류 | id | 미션 | 조건(metric ≥ target) | 보상 |
|---|---|---|---|---|
| 경기 | `s_first` | 시즌 첫 출전 | games ≥ 1 | 300P |
| 경기 | `s_g10` | 10경기 출전 | games ≥ 10 | 1,000P |
| 경기 | `s_g30` | 30경기 출전 | games ≥ 30 | 3,000P + 대전권 3 |
| 경기 | `s_w10` | 10승 달성 | wins ≥ 10 | 2,000P |
| 경기 | `s_w25` | 25승 달성 | wins ≥ 25 | 5,000P |
| 경기 | `s_streak3` | 3연승 | streakBest ≥ 3 | 1,500P |
| 경기 | `s_streak5` | 5연승 | streakBest ≥ 5 | 3,000P |
| 타격 | `s_hr10` | 홈런 10개 | hr ≥ 10 | 2,000P |
| 타격 | `s_hits100` | 안타 100개 | hits ≥ 100 | 2,500P |
| 투구 | `s_so50` | 탈삼진 50개 | so ≥ 50 | 2,000P |
| 주루 | `s_sb10` | 도루 10개 | sb ≥ 10 | 1,500P |
| 수집 | `s_gacha30` | 카드 뽑기 30회 | gacha ≥ 30 | 1,000P |
| 수집 | `s_new20` | 새 카드 20종 | newCards ≥ 20 | 2,000P |
| 성장 | `s_train10` | 카드 강화 10회 | trains ≥ 10 | 1,500P |
| 활동 | `s_shop3` | 굿즈샵 구매 3회 | shop ≥ 3 | 1,000P |
| 활동 | `s_login20` | 출석 20일 | loginDays.length ≥ 20 | 3,000P + 대전권 5 |
| 활동 | `s_daily15` | 홈인 보상 15회 | daily ≥ 15 | 2,000P |
| 활동 | `s_weekly2` | 주간 보상 완주 2회 | weekly ≥ 2 | 3,000P |
| 완주 | `s_complete` | 시즌 완주 | 나머지 18개 **달성**(수령 여부 무관) | 10,000P + 카드 `b105` 돈방망이(선출) |

합계: 포인트 49,300P + 대전권 8 + 선출 카드 1장. 목표치는 '하루 한 경기 × 3개월' 을 기준으로 잡았다
(90경기 가능 → 30경기·25승은 그 1/3 수준, 안타 100은 경기당 ~4안타 × 25경기).

`Season.progress(m)` → `{cur, target, done, claimed}` (cur 는 target 에서 멈춰 표시).

## 5. 보상 수령

- 화면: 미션 > 시즌 탭(`missionSeasonHTML()`). 머리줄(시즌 이름 · `수령 n / 19`) · 기간 + D-day · 진행 바 ·
  분류별 목록. 각 줄: `cur / target`, 보상 문구, 버튼 **[보상 수령]**(달성·미수령) / `수령 완료`(비활성) / `진행 중`(비활성).
  시즌 탭 세그먼트의 `.ms-dot` = 받을 수 있는 보상이 하나라도 있을 때.
- `claimSeasonMission(id)` → `Api.claimSeason(id)` → `saveGame()` → `playClaimFx(row)` →
  `openRewardModal('시즌 미션 보상', …)` → `renderMissionScreen()` → `updateLobby()`. Promise 를 돌려준다.
  `ALREADY_CLAIMED` 응답이면 버튼을 되살리지 않고 로컬 `claimed` 에 받아 적은 뒤(원격 거절 대비) 다시 그린다 — 버튼은 `수령 완료` 비활성으로 남는다.
- `LocalBackend.claimSeason(id)`: `BAD_ID` / `ALREADY_CLAIMED` / `NOT_DONE` → 포인트 가산, 대전권 `grantTicket(n,{overflow:true})`,
  카드 `addToCollection` → `G.season.claimed.push(id)` → `ok({points,tickets},{id,points,tickets,cardId})`. **멱등** — 두 번째 호출은 거절.
- facade guard 키 `season`. RemoteBackend `POST /season/claim {id}` (`docs/SERVER_CONTRACT.md` §5).

## 6. 초기화 규칙 요약

| 언제 | 무엇 |
|---|---|
| 매일 04:00 | 아무것도 — 시즌 통계는 누적이다(일일 미션과 다르다). `loginDays` 의 '하루' 만 이 경계로 센다 |
| 시즌 종료(마지막 날 다음 04:00) | 집계 중단. 보상은 계속 받을 수 있다 |
| 다음 시즌 시작(`SEASON_DEFS` 의 새 id 가 활성) | 첫 `Season.state()` 호출에서 이전 시즌을 `history` 로 보관(최대 4)하고 `stats`·`claimed` 초기화 |

## 7. 개발 도구 (`src/04-engine.js` 마스터 패널 보조 함수)

- `umSeasonAll()` — 모든 시즌 미션 목표치를 채운다(완주 미션 포함).
- `umSeasonReset()` — `G.season = null`.
- `umMailReset()` — `G.mail = null` (읽음/수령/삭제 초기화).

## 8. 검증 (`verify/mail_season.py`, 430×932 · 710×800)

S1 시즌 탭에 미션 ≥16 + 시즌 이름 · S2 `Season.onGame` 3승 → `3연승` 3/3 · 수령 가능 · S3 `claimSeasonMission` 두 번 호출 → 포인트는 **한 번만** +1,500, `G.season.claimed` 와 세이브에 남는다 · S4 `G.season.id='S0'` → `Season.state()` → 새 통계 + `history` 1개.
음성 대조 `MAILSEASON_NEGCTRL=2`(교체 시 보관 생략 → S4 가 울어야 한다).
