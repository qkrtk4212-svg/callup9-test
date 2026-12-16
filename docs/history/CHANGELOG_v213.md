# CHANGELOG v213 — 2026-09-28

기준: v212
범위: **사용자 지시 6건** + **하단패널 레이아웃 오류 1건** + **v212 가 미룬 23건 전부**

v212 는 자체 탐색에서 47건을 찾아 21건을 고치고 23건을 미뤘다. 이번 판은 그 23건을
남김없이 소진했고, 그 위에 사용자가 직접 지시한 6건과 2026-09-28 에 보고된
하단패널 레이아웃 오류를 얹었다.

⚠ 사용자 지시 ③④⑤ 는 **v212 에서 내가 새로 만든 동작**이다. 고친 것이 아니라
되돌린 것이므로 그렇게 적는다.

---

## 1. 사용자 지시 6건

### ① 타자가 미끄러져 등장한다 → 제자리에 바로

`stepIntoBox()` 가 타석 밖 지점에서 타석까지 1.1~1.4초 동안 액터를 이동시켰다.
**타자 걷기 원화가 없다.** 그래서 이 구간은 정지 그림 한 장이 미끄러지는 것으로
보일 수밖에 없었다 — 원화가 없는 동작은 시간을 들일수록 더 어색해진다.

```js
b._walkUp=false; b.x=bx; b.y=by; b.dir=4; b.run=false; b.vis=true;
return Promise.resolve();
```

⚠ `stepIntoBox();` 토큰과 함수 자체는 verify_v198~v213 이 정적으로 요구한다. 지우지 않는다.

### ② 플라이아웃 텍스트가 위아래로 두 개 깜빡인다 → 하나로

원인은 중복 생성이 아니라 **한 텍스트가 두 위치를 오간 것**이다.
플로트의 세로 보정이 `!b.vis` 를 보고 있었고, `blinkOutActor` 가 아웃된 타자의 `vis`
를 토글하므로 점멸 주기마다 보정이 켜졌다 꺼졌다 했다. 30fps 녹화에서는 두 위치가
같은 프레임에 겹쳐 '두 개가 번갈아 깜빡이는' 것으로 읽힌다.

보정을 **생성 시점에 한 번만** 계산해 `_lift` 로 얼려 둔다.

```js
function plateFloatLift(f){ return f._lift || 0; }
function computePlateLift(x, y){ /* 라벨 위로 밀 거리 — 한 번만 */ }
// floatText 가 push 할 때: _lift: computePlateLift(x, y)
```

→ 새 계약 `float_lift_is_frozen`.

### ③ 베이스를 지나쳤다 돌아온다 → 각 루에서 바로 정지

v212 가 넣은 1루 오버런(`BASEPT[1].x + _ox/_ol*22`)과 병살 오버런(`ox/ol*26`)을 제거했다.
야구 규칙으로는 오버런이 맞지만 화면에서는 군더더기로 읽힌다.
→ 새 계약 `no_overrun`.

### ④ 볼넷 주루가 느리다 → 2배

```js
await runActor(SC.batter, _b1.x, _b1.y, {mps:6.8, standing:true, minMs:160});  // v212: 3.4
```

`verify/motion_contract.py` 의 `walk-to-first` 밴드도 `2.0~4.5` → `5.0~10.0` 으로 함께 올렸다.
**밴드를 같이 옮기지 않으면 제품의 새 의도가 검증 실패로 돌아온다**(새 규칙 9).

### ⑤ 포수가 투수에게 공을 되던진다 → 그러지 않는다

v212 가 v211 의 '순간이동 토스' 를 고치며 넣은 진짜 송구(`throwFrom(c, MOUND…)`)를
제거했다. 단위 함정은 v212 가 고쳤지만 **연출 자체가 불필요**했다.

```js
if(SC.ball.vis){ SC.ball.vis=false; await sleep(Math.max(40, 80/gameSpeed)); }
```

보이지 않게 한 **뒤** 좌표를 옮긴다 — `ball_never_teleports` 계약을 깨지 않기 위해서다.

### ⑥ 주루가 끝날 때까지 수비가 공을 들고 서 있다 → 실책 박자로 채운다

```js
async function fumbleBeat(f){        // 손에서 튄 공이 3~6 m 굴러가고, 야수가 달려가 줍는다
  const away = beyondM(PLATE.x, PLATE.y, f.x, f.y, 3 + Math.random()*3);
  SC.ball._held = null; SC.ball._heldPx = null;
  gameSfx('error', {gain:0.45});
  await ballArc(away.x, away.y, travelMs(f.x, f.y, away.x, away.y, 9, 140), 6, easeOut);
  faceActor(f, away.x, away.y);
  await runActor(f, away.x, away.y, {minMs:180});
  playAct(f, 'field', 300);
  await sleep(Math.max(80, 180/gameSpeed));
  holdBall(f);
}
async function fillUntilRunners(job, f){ /* 주루가 먼저 끝나면 삽입하지 않는다 */ }
```

거리를 **고정 ms** 로 옮기지 않았다(`travelMs`) — v211 이 두 번 빠진 함정이다.
아웃 카운트에는 영향이 없다. 순수한 연출 박자다.

---

## 2. 하단패널 레이아웃 오류 (2026-09-28 보고)

> "마저 진행하고, 하단패널 레이아웃 오류 수정 필요"

사용자 화면에서는 '투구 이력' 칸 위에 글자가 겹쳐 깨져 보였다.
**버튼이 잘린 것이 아니었다.**

### 실측 (m360×800)

| | before | after |
|---|---|---|
| `.field-w` | 643 | 534 |
| `#cw-wrap` | 157 | 266 |
| `.cw` (문자중계) | **666 ~ 757** | 557 ~ 650 |
| `#tactic-panel` | 650 ~ 800 | 650 ~ 800 |
| 겹친 중계 줄 | 2 | **0** |

`elementsFromPoint` 스택에서 `#tactic-panel` 바로 아래가 `#commentary` 였다 —
문자중계는 전술창 **뒤**에 통째로 깔려 한 줄도 보이지 않았고,
`.tactic-box` 배경이 `rgba(10,18,40,.97)` 이라 3% 가 통과해 잔상만 읽혔다.
그 잔상이 사용자가 본 '깨진 글씨' 다.

### 원인

v202 가 필드 쪽 예약을 **고정 44** 로 못 박았다.

```
필드 643 + 핸들 22 + 중계 91 + 전술창 150 = 906 > 800
```

넘친 106px 만큼 중계 상자가 래퍼의 예약 영역(`padding-bottom`)으로 밀려 내려가,
불투명한 오버레이 뒤로 들어갔다.

**v202 가 실제로 고친 것은 '줄어든 필드가 돌아오지 않는 것'** 이었다 —
전술창이 사라져도 `_panelNeed` 가 남아 필드를 계속 눌렀고, 전술창이 한 번도 뜨지 않는
자동진행에서 화면의 26.9% 가 빈 띠였다. 그 **복귀**만 보장하면 되는 문제였는데
예약 자체를 상수로 만들어 버린 것이다.

### 고침 — `src/04-engine.js layoutGameColumn()`

```js
// ① 예약은 화면에 떠 있는 전술창을 따른다. 자동진행에서만 바닥값으로 복귀한다.
const fieldReserve = (shown || !_tacAuto) ? needPanel : Math.max(44, viewFloor);

// ② .cw-wrap 은 border-box 이고 border-top:1px 을 갖는다 — 높이 산술에 넣는다.
const hhB = hh + wrapBord;               // 안 넣으면 밑단이 정확히 1px 겹친다(651 vs 650)

// ③ cwMin 은 '자리가 있을 때의 보장' 이지 '자리가 없을 때의 강제' 가 아니다.
const cwAvail = Math.round(wrapH - hhB - reserve);
const cwH = Math.max(24, cwAvail);       // v212: Math.max(24, cwMin, …)

// ④ 예약은 '핸들 + 중계' 가 content-box 에 들어가고 남는 만큼이다.
setColPad(wrap, Math.max(0, Math.min(reserve, Math.round(wrapH - hhB - cwH))));
```

수동 조작 중에는 전술창이 잠깐 숨어도(이닝 전환) 자리를 계속 잡아 둔다 —
숨을 때마다 106px 을 키웠다 줄이면 그것이 곧 v202 가 보고받은 '줌이 들락거린다' 이기 때문이다.

### 그리고 마지막 방어선 — `styles/23-v213.css`

```css
.tactic-box{ background:#0a1228; }   /* rgba(10,18,40,.97) → 완전 불투명 */
```

v185 가 HUD(`rgba .86` → `#040a16`)에 한 것과 같은 조치다. 합성색이 같아 색은 그대로다.
겹침 자체는 위의 레이아웃 계약이 막는다. 이 규칙은 높이 보간 중 한두 프레임 남을 수 있는
잔여 겹침이 **읽히지 않게** 한다.

`#cw-wrap{overflow:hidden}` 으로 막는 방법은 철회했다 —
ⓐ 전술창은 `#cw-wrap` 의 형제(부모는 `#s-game`)라 어차피 잘리지 않고,
ⓑ 클립은 padding-box 에서 일어나므로 예약 영역은 그대로 보이며,
ⓒ `.cw-handle::after` 의 확장 터치영역(위아래 10px)이 잘려 드래그가 어려워진다.

### 건드리지 않은 것

투구이력 줄(`.mlog-row{overflow-x:auto}`)의 가로 넘침은 **결함이 아니다.**
사용자 확인(2026-09-28): "영역 안이라면 무방한 것임. 외려 좌우 스와이프로 이력
확인도 가능한 지금이 맞음."

### 새 검증기 — `verify/panel_layout.py`

5개 뷰포트(360×800 · 390×844 · 412×915 · 360×640 · 768×1024)에서 R1~R6:

| | |
|---|---|
| R1 | 전술창이 떠 있을 때 `.cw` 밑단이 전술창 윗단을 넘지 않는다 |
| R2 | `.cw` 높이 ≥ 24px, 자리가 있으면 3줄(cwMin) 이상 |
| R3 | `field-w + cw-wrap ≤ #s-game` |
| R4 | `.tactic-box` 배경 알파 = 1 |
| R5 | `.cw` 상자가 래퍼 content-box 안에 있다 |
| R6 | 자동진행에서 빈 띠가 남지 않는다 |

---

## 3. v212 백로그 23건 — 전부

### #17 (high) 모든 투구가 화면상 완전히 동일하다

유저가 매 구 고르는 코스·구종이 그림으로 돌아오지 않았다.

```js
animatePackPitch(willSwing, holdAtPlate=false, inPlay=false, opt)
const _cz = {'몸쪽':4, '한가운데':0, '바깥쪽':-4}[_o.course] || 0;
const _ballOff = _o.isBall ? {…존 밖…} : {x:0, y:0};
const _arc = {'파워':9, '브레이킹':20, '무브먼트':14}[_o.arch] || 13;
const flightMs = travelMs(MOUND.x,MOUND.y,_tx,_ty, pitchMps(actorStat(p,60)), 120); // 하한 180→120
```

엔진의 7개 호출부가 모두 `{course, arch}` (+`isBall`/`foul`)를 넘긴다. 새 원화는 없다.

⚠ 비행시간이 짧아지자 v212 의 포수 포구 선행 재생(`flightMs - CATCH_RECEIVE_MS`)이 항상 0 이 됐다.
지연은 음수가 될 수 없으므로 **클립 배율**로 맞춘다.

```js
const _ck = Math.max(0.2, Math.min(1, flightMs / Math.max(1, CATCH_RECEIVE_MS)));
playAct(c, 'catch', 0, _ck);   // ⚠ 0 — CATCH_CLIP_MS 를 넘기면 actWallMs 하한이 배율을 무효화한다
```

**여기서 actMs 하한 함정에 또 빠졌다.** v211 에서 배운 것을 v213 에서 다시 밟았다.

### #19 (high) 파울이 헛스윙과 똑같다 — `bat_foul` 은 죽은 코드였다

파울 전용 박자를 넣었다: `bat_foul` 재생 · 포수 `block` · 백네트 쪽 높은 호(h=40) ·
주자 원위치. 파울은 이제 소리와 그림 모두 헛스윙과 다르다.

### 나머지 21건

| # | 무엇 | 고침 |
|---|---|---|
| 13 | 도루 중계가 결과를 먼저 찍는다 | `armResultComm` 으로 붙잡고 도착 프레임에 '세이프!' + `flushResultComm` |
| 14 | 뜬공 병살에 DP 연출이 없다 | `triggerFx('doublePlay'/'triplePlay', …)` |
| 15 | FULL COUNT 오버레이가 무음 | `gameSfx('fullcount', {gain:0.9})` |
| 21 | 배트 바람 소리가 접촉보다 0.74초 빠르다 | `swingBat(silent)` + `SWING_CONTACT_MS` 뒤 재생 |
| 22 | 타구 직후 주자가 먼저 되돌아간다 | `returnLeadRunners(opt)` — 인플레이는 `minMs:0` |
| 23 | 주자가 리드를 한 번 걸러 잡는다 | 이미 서 있는 주자는 건너뛴다 |
| 24 | 사구 슬로모션에 공이 두 개 | 릴리스 시점을 `clipPhaseEndFrac` 에서 · 리코일은 좌표 대입 · `fetchBallIfLoose` |
| 28 | 2아웃 히트앤런에서 4번째 아웃 | `outs<2` / `outsBefore<2` 가드 3곳 |
| 29 | 이닝 스킵 직후 수비가 얼었다 순간이동 | 경계에서 `awaitBallHome` → `returnFielders(320)` → `camToIdle(320)` |
| 30 | 점수판이 한꺼번에 오른다 | 주자별 `_scoreFlash` 클로저 — 홈을 밟는 주자마다 1점 |
| 31 | 이닝 끝에 주자가 그 자리에서 사라진다 | `clearRunnersGraceful()` — 트윈을 멈추고 **점멸시킨 뒤** 사라진다(아웃 연출과 같은 문법) |
| 32 | 반이닝 경계에 공이 옛 포수 미트에 남는다 | `awaitBallHome()` 후 `SC.ball.vis=false` |
| 33 | 끝내기인데 HUD 가 3아웃으로 뒤집힌다 | `G._halfEndedByWalkoff` |
| 34 | 이닝 종료음이 초 공격 뒤에만 | 말 공격 경계에도 `inning_end` |
| 40 | 베이스 커버가 주자와 겹친다 | 홈→2루 축으로 `_fl*0.10` 물러섬 (`animateFlyOut` 에도) |
| 41 | 땅볼 포구 장면이 잘려 보이지 않는다 | `hitFlightMs - 320` 에 `actAt` + 남은 셀을 기다린 뒤 송구 |
| 42 | 땅볼 아웃 뒤 공이 흙바닥에 남는다 | 잡은 야수가 쥔다(`holdBall`) |
| 43 | 실책 때 야수가 홈에서 멀어지며 맞으러 간다 | `runActor(f, h.x, h.y+4, {minMs:240})` |
| 44 | 약송구에서 공이 1루수 도착 전에 끌려 들어간다 | `Promise.all([ballArc(…), runActor(first, shortP…)])` |
| 46 | 악송구 때 2루 커버가 허공을 본다 | `playAct(cv2.actor,'field',220)` + `releaseBase(cv2, 300)` |
| 47 | 삼중살에서 유격수가 2루를 커버한다 | `const coverId = (fid === '2b') ? 'ss' : '2b';` |

---

## 3-2. QA 라운드가 잡아낸 것 — 제품 6건

위 항목을 다 넣고 QA 를 돌리자 **새 결함 6건**이 나왔다. 다섯은 내가 이번/지난 판에
만든 것이다.

| # | 무엇 | 잡은 검출기 |
|---|---|---|
| 1 | **#30 의 '주자마다 1점' 클로저가 한 번만 불렸다** — `flushScoreFlash` 가 첫 호출에서 참조를 지웠다. `scoreFlash` 는 부분합을 **대입**하므로 2점 이상에서 총점이 모자란 채 남는다 | verify_v213 |
| 2 | **공이 소유자에게서 12.0 m 떨어져 있어도 한 프레임에 끌려왔다**(화면 705 m/s) — `followHeldBall` 의 가드는 '소유자가 순간이동했는가' 만 봤다 | F12 |
| 3 | **좌표 대입이 네 곳 남아 있었다** — `runActor` 는 `stopTweens` 로 조기 해제될 수 있어(v52) 야수가 목적지에 못 미친 채 다음 줄에 닿는다(7.5 m / 18 ms = 화면 415 m/s) | F12 |
| 4 | **장타 포구 이음새가 고정 110 ms** — v211 이 두 번 밟은 단위 함정이 한 곳 더 남아 있었다 | 위 조사 중 |
| 5 | **도루 성공인데 송구가 주자를 0.4~0.6초 앞질렀다** — 포수 팝타임이 통째로 빠져 있었다 | F21 |
| 6 | **리드오프 플래그가 겹치는 클로저에 공유됐다** — v203 이 `_walkUp` 에서 겪은 것과 같은 결함 | motion_contract |

```js
// ② 쥔 공도 한 프레임에 사람 한 걸음만 움직인다
const _bgap = metresBetween(SC.ball.x, SC.ball.y, h.x, h.y);
if(_bgap > HELD_FOLLOW_MAX_M){ const _k = HELD_FOLLOW_MAX_M / _bgap; ... return; }

// ⑤ 도루 성공은 주자가 먼저 닿는 장면이다
const _pop = Math.max(0, _runMs - _thrMs + 120);   // 포수 팝타임
const _slide = slideIntoBase(t, dest.x, dest.y);
if(_pop > 0) await sleep(_pop);
await Promise.all([ _slide, throwFrom(SC.fielders.catcher, thx, thy, {actMs:300}) ]);

// ⑥ 리드오프 플래그는 토큰으로 지킨다
r._lead=true; const _tok = ++_leadSeq; r._leadTok = _tok;
...
if(r._leadTok === _tok) r._lead=false;
```

검출기 자신이 틀린 것 **9건**과 빠뜨리고 있던 것 **3건**은 `QA_REPORT_v213.md` 에 적었다.
가장 값어치 있는 것은 **motion_contract 가 우익수(`rf`)를 주자로 세고 있었다**는 것이다 —
주자 슬롯을 첫 글자로만 골라, 우익수의 종종걸음 248프레임(p50 1.6)이 base running
밴드로 재졌고 동시에 fielder 표본에서는 빠져 있었다.

### 밴드를 낮추는 대신 모집단을 나눴다

v213 은 의도적으로 느린 공 움직임을 늘렸다(`fumbleBeat` 9 · 이음새 14 · 구르는 타구 7.5~11
· 백네트 파울). 섞이자 `ball` 중앙값이 **23.1 → 18.1** 로 내려가 밴드 하한(20)을 밑돌았다.
밴드를 낮추면 **느려진 송구도 통과한다.** v212 의 `walk-to-first` 분리와 같은 조치를 했다.

```js
function ballArc(toX,toY,dur,h,ease,seam){ SC.ball._seam = !!seam; ... }
```

```
ball       20.0 ~ 48.0   (내야 송구 30~38 · 투구 33~45)
ball-seam   5.0 ~ 18.0   (집어 들기·구르기·튀기기·파울)
```

`ball-seam` 의 **상한**이 핵심이다 — v211 이 두 번 밟은 '이음새가 송구보다 빨라지는'
함정을 이제 여기서 잡는다(당시 화면 167 · 205~245 m/s 였고 아무 검출기도 보지 않았다).

---

## 4. 검증기 변경

| 파일 | 변경 |
|---|---|
| `verify/panel_layout.py` | **신규** — R1~R6, 5개 뷰포트 |
| `verify/verify_v213.py` | v212 의 270건 승계 + v213 검사 약 43건. 상속된 `deferred_findings ≥ 10` 검사는 **v212 의 문서**를 보도록 바꿨다(v213 의 백로그는 비어 있는 것이 계약) |
| `verify/motion_contract.py` | `walk-to-first` 밴드 `2.0~4.5` → `5.0~10.0` |
| `verify/play_feel.py` | F14 · F21 판정행에 맥락(`ctx`, `cover`) 추가 |
| `package.json` | `test:panel` 등록 + `test` 체인에 편입 |

---

## 5. 새 계약 (CONTINUATION_v213.json `preserved_contracts`)

- `float_lift_is_frozen` — 판정 텍스트의 보정값은 생성 시점에 한 번만 계산한다
- `no_overrun` — 주자는 각 루에서 바로 멈춘다
- `column_sum` — 필드 + 래퍼 = `#s-game` 높이. 어느 항도 상수로 못 박지 않는다
- `tactic_panel_opaque` — 전술창 배경은 완전 불투명
- `mlog_row_scrolls` — 투구이력의 가로 넘침은 결함이 아니다

## 6. 새 QA 규칙

- **rule 9** — 제품을 의도대로 바꿨으면 밴드·문턱도 같이 옮긴다.
  옮기지 않은 밴드는 과거 값을 지키는 회귀 장치가 되어 새 의도를 실패로 찍는다.
- **rule 10** — 레이아웃은 **합**으로 검증한다.
  개별 상자가 모두 '정상' 이어도 컬럼 합이 화면을 넘으면, 넘친 것이 무엇인가에 가려진다.

---

## 7. 자산

새 원화 **0장**. 새 파생 클립 **0개**(v212 의 `batter.idle` 을 그대로 쓴다).
런타임 텍스처 12장 · 셀 277장 · 클립 76개 — v212 와 같다.
QA 중 네트워크 요청 0건, 이미지 생성 0건.
