# MAILBOX.md — 우편함 (v217)

[사용자 지시] "상단 구석의 미션과 보상 버튼을 카드뽑기와 우편함, 리더보드로 대체 … 우편함은
운영진이 유저에게 메시지나 알림, 아이템 선물을 보낼 때 사용. 그에 맞는 데이터 구조를 만들어 둘 것."

구현: `src/14-mailbox.js` (모델·상태·화면) · `api.js` (`fetchMail` / `claimMail`) ·
`styles/28-v217-mail-season.css` · 화면 `game.html #s-mail` · 로비 퀵아이콘 `lbQuick(el,'mail')`.
검증: `verify/mail_season.py` (`npm run test:mail`).

---

## 1. 데이터 모델 — MailItem

| 필드 | 타입 | 설명 |
|---|---|---|
| `ver` | number | 스키마 버전. 현재 `1`. |
| `id` | string | **유일한** 식별자. 읽음/수령/삭제 상태가 전부 이 id 에 매달린다. 한 번 보낸 id 는 재사용하지 않는다. 권장 형식 `m-<YYYY-MM>-<slug>`. |
| `type` | `'notice'` \| `'message'` \| `'gift'` | 공지 / 메시지 / 선물. 화면 아이콘과 버튼이 달라진다. `gift` 만 [받기] 가 뜬다. |
| `from` | string | 발신자 표기. 기본 `'운영진'`. |
| `title` | string | 제목(한 줄). |
| `body` | string | 본문. 일반 텍스트, `\n` 줄바꿈 허용. HTML 은 이스케이프되어 그대로 보인다. |
| `sentAt` | ISO 8601 | 발송 시각. **반드시 `+09:00` 오프셋**을 붙인다(`2026-10-01T10:00:00+09:00`). 정렬 기준. |
| `expiresAt` | ISO 8601 \| null | 만료 시각. 지나면 목록에서 사라지고 선물도 받을 수 없다(`EXPIRED`). 없으면 `null`. |
| `attachments` | `[{kind, id?, qty?}]` | 첨부 선물. `gift` 가 아니면 빈 배열. 아래 표 참조. |
| `audience` | `{all:true}` \| `{users:[uid…]}` \| `{segment:'…'}` | 수신 대상. **로컬(LocalBackend)은 전원 수신으로 취급**한다 — 대상 필터는 서버가 `GET /mail` 응답에서 이미 걸러 보내야 한다. |
| `pinned` | boolean | 고정. 목록 맨 위(📌). |

### 첨부(attachments[].kind)

| kind | 필드 | 지급 경로(LocalBackend.claimMail) | 검증 |
|---|---|---|---|
| `points` | `qty` (>0) | `G.player.points += qty` | 양의 수 |
| `tickets` | `qty` (>0) | `grantTicket(qty, {overflow:true})` — 상한(5) 초과 허용, 초과 중엔 시간 회복 정지 | 양의 수 |
| `card` | `id` | `addToCollection(id)` | `knownCardId(id)` — ALL_CARDS 에 있어야 한다 |
| `stadium` | `id` | `G.player.ownedStadiums` 에 추가(중복 무시) | `STADIUMS[id]` 존재 |
| `adcard` | `id` (team_id) | `G.player.adCards` 에 추가(중복 무시) | `teamById(id)` 존재 |

검증에 실패한 항목은 **통째로 버리고** `console.warn('[mailbox] 우편 항목을 버립니다 — …')` 를 남긴다.
(한 통이 안 보이는 쪽이 화면이 죽는 쪽보다 낫다.)

### JSON 예시

```jsonc
{
  "ver": 1,
  "id": "m-2026-10-open-gift",
  "type": "gift",
  "from": "운영진",
  "title": "콜업나인 오픈 기념 선물",
  "body": "콜업나인을 찾아 주셔서 감사합니다!\n오픈을 기념해 포인트 1,000과 대전권 3장을 보내 드립니다.",
  "sentAt": "2026-10-01T10:00:00+09:00",
  "expiresAt": null,
  "attachments": [
    { "kind": "points",  "qty": 1000 },
    { "kind": "tickets", "qty": 3 }
  ],
  "audience": { "all": true },
  "pinned": true
}
```

카드·구장·AD카드 선물 예시:

```jsonc
{ "kind": "card",    "id": "b105" }          // 돈방망이(선출)
{ "kind": "stadium", "id": "town" }          // 동네야구장
{ "kind": "adcard",  "id": "team_nakyeop" }  // 낙엽동환경미화단 AD카드
```

## 2. 유저 상태 — `G.mail`

```js
G.mail = { read:[id], claimed:[id], deleted:[id], seenAt:ms|null }
```

- `Mailbox.state()` 가 **늦게** 만든다(구 세이브에는 없다). 세이브/복원은 `02-state.js` 의
  `saveGame` / `applyProfile` 이 이미 `mail` 필드로 다룬다.
- 피드(우편 본문)는 상태에 저장하지 않는다. 시드 `MAIL_FEED` + `ingest()` 로 들어온 원격 피드를
  메모리에 두고, 상태는 id 참조만 가진다. → 운영진이 본문을 고치면 다음 진입에 그대로 반영된다.

## 3. 공개 API — `window.Mailbox`

| 메서드 | 설명 |
|---|---|
| `state()` | `G.mail` (없으면 생성). |
| `list()` | 보이는 목록: 삭제·만료 제외, **고정 먼저 → 최신(sentAt) 순**. 만료 판정은 `Api.now()`. |
| `badgeCount()` | **안 읽은 우편 + 안 받은 선물**(한 통은 한 번만 센다). 로비 퀵아이콘 배지 `#lb-qk-mail-dot` 가 `LB.render()` 에서 읽는다. |
| `open(id)` | 읽음 처리 + 본문 아코디언 펼침/접기. |
| `claim(id)` | `Api.claimMail(id)` → `saveGame()` → `playClaimFx(row)` → `openRewardModal('우편 선물', …)` → 재렌더 + `updateLobby()`. Promise<응답>. 응답이 `ALREADY_CLAIMED` 면 버튼을 되살리지 않고 로컬 `claimed` 에 받아 적은 뒤(원격 거절 대비) 다시 그린다. |
| `remove(id)` | 삭제(읽은 우편만, 선물은 받은 뒤에만). `G.mail.deleted` 에 기록. |
| `ingest(items)` | MailItem 배열을 id 기준으로 병합(같은 id 는 새 내용으로 덮어씀). 유효 항목 수 반환. 원격 피드·검증기가 쓴다. |
| `render()` | `#ml-wrap` 에 그린다. |
| `get(id)` / `isExpired(it)` / `isRead` / `isClaimed` / `hasGift` / `unreadCount` | 보조. |

`openMailbox()` 는 `goScreen('mail')` 이 부른다 — 즉시 그리고, `Api.fetchMail()` 결과를 `ingest()` 해
새 항목이 있으면 다시 그린다.

### Api (api.js)

| 호출 | LocalBackend | RemoteBackend | guard 키 |
|---|---|---|---|
| `Api.fetchMail()` | `MAIL_FEED` 복사본 `{items, stub:true}` | `GET /mail` | `mail` |
| `Api.claimMail(id)` | 판정 `NOT_FOUND` / `ALREADY_CLAIMED` / `EXPIRED` / `NO_ATTACHMENT` → 지급 → `G.mail.claimed.push(id)` → `ok({points,tickets},{id,points,tickets,granted:[…]})` | `POST /mail/claim {id}` | `mailclaim` |

엔드포인트 계약은 `docs/SERVER_CONTRACT.md` §5.

## 4. 화면

- 머리줄: `받은 우편` · `전체 n · 안 읽음 u`.
- 한 통(.ml-row): 종류 아이콘(선물 `assets/icon-reward.png`, 메시지 `assets/icon-mailbox.webp`, 공지는 CSS 알약) ·
  제목(📌 고정) · `발신자 · 상대시각(방금/n분 전/n시간 전/n일 전/YYYY.MM.DD)` · 만료가 있으면 `n분/시간 뒤 만료` 또는 `YYYY.MM.DD 까지` · 첨부 요약(`포인트 1,000 · 대전권 3`) ·
  안읽음 점 · 펼침 화살표.
- 누르면 본문이 아래로 펼쳐지고(아코디언) 버튼줄: 선물 → **[받기]**(수령 후 `수령 완료` 비활성), 모두 → **[삭제]**
  (읽은 뒤, 선물은 받은 뒤에만 활성).
- 빈 상태: `emptyState('📭', …)`.
- 스타일: 로비 글래스 토큰(`--lb-glass`, `--lb-glass-line`, `--lb-radius`). 글자 하한 11px, 버튼 44px, 360~1100px 폭.

## 5. 운영진이 보내는 방법

### 지금(서버 없음) — 시드에 추가

1. `src/14-mailbox.js` 의 `MAIL_FEED` 배열에 MailItem 을 **추가**한다(기존 항목의 id 는 바꾸지 않는다 —
   유저의 읽음/수령 상태가 id 로 묶여 있다).
2. `id` 는 새로 만든다(`m-<YYYY-MM>-<slug>`). 같은 id 를 다시 쓰면 이미 받은 유저에겐 `ALREADY_CLAIMED` 가 된다.
3. 선물이면 `type:'gift'` + `attachments`. 카드/구장/AD카드 id 는 실제 키여야 한다(틀리면 그 통은 통째로 버려진다 — 콘솔 경고 확인).
4. 기한을 둘 거면 `expiresAt` 에 `+09:00` 시각을 적는다. 지나면 목록에서 사라진다.
5. `npm run build` (merge.py) 로 합본을 다시 만든다. `npm run test:mail` 이 시드 3통을 전제로 하므로,
   시드를 **빼거나 id 를 바꾸면** 검증기의 기대값도 같이 고친다.

### 서버가 생기면 — `GET /mail`

- 서버가 `audience` 를 걸러 **그 유저가 받을 항목만** `{ items:[MailItem…] }` 로 내려준다.
- 클라는 `Mailbox.ingest(items)` 로 병합한다. 같은 id 가 오면 내용을 덮어쓴다(수정 반영).
- 수령 여부는 `POST /mail/claim {id}` 로 서버가 확정한다(로컬 `claimed` 목록은 표시용).
- 삭제/읽음은 클라 상태다. 서버에 올릴 거면 `G.mail` 을 프로필과 함께 저장하면 된다(이미 세이브에 포함).

### 콘솔에서 바로 테스트

```js
Mailbox.ingest([{ ver:1, id:'m-test-1', type:'gift', from:'운영진', title:'테스트 선물', body:'본문',
  sentAt:'2026-10-06T12:00:00+09:00', expiresAt:null,
  attachments:[{kind:'points', qty:500}], audience:{all:true}, pinned:false }]);
goScreen('mail');
```

## 6. 검증 (`verify/mail_season.py`)

M1 시드 3통 목록 · M2 로비 배지 = `Mailbox.badgeCount()` (>0) · M3 선물 수령 1,000P + 대전권 3 **정확히 한 번**
(두 번째는 `ALREADY_CLAIMED`) · M4 삭제가 화면에서 사라지고 `G.mail.deleted` 에 남는다 · M5 로비 퀵아이콘 → `#s-mail.on` 600ms 안.
음성 대조 `MAILSEASON_NEGCTRL=1`(수령 검사 생략 → M3 가 울어야 한다).
