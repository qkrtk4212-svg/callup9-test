# CHANGELOG v191 — 전술창 전환 급변 해소(6-2) · 부수 실결함 4건 · 검증기 이관 2건

## 요약

인계된 미해결 1건(mini→full 전환 시 패널 높이 60~103px 급변)의 근본 원인을
프레임 분해 실측으로 확정하고 **height 단일 제어**로 해소했다.
진단 과정에서 같은 뿌리(사문화·피드백)의 실결함 4건을 추가로 잡았고,
전이 도입으로 계약이 바뀐 구세대 검증기 2건을 원칙대로 완화·이관했다.

전 판정: **v191 135/135 · v190 464/464 · v167~v189 전부 통과**
(v187 이관 후 108 · v188 273 · v189 144 · v175/v180 은 러너 병렬 부하 플래키로
단독 92/56 전부 통과) · VQA full · matrix · soak · balance · CSS 스냅샷 통과.

---

## 1. 6-2 해소 — mini→full 패널 급변 (근본 원인: 반쪽 시도 #8)

### 원인 (프레임 분해 실측으로 확정)

시도 #8 이 반쪽으로 남아 있었다. CSS(`styles/20-v183.css` §8)는
`transition: height .58s` + `max-height: none !important` 로 전환됐는데,
**JS 는 max-height 제어로 남았다.** `!important` 는 인라인 스타일을 이기므로

- JS 의 모든 상한 쓰기(전환 앵커·접힘 0px·보간 축소)가 **조용히 사문화**
- height 는 아무도 쓰지 않아 **auto** → 내용이 즉시 확정

증거: mini→full 한 프레임에 body 109→212(+103) = oppo+68 · sit+19 · btns+6.
앵커가 인라인 `max-height:109px` 를 건 **같은 프레임**에 rect 212 (인라인 무시).
fold 도 실제로는 안 접히고 body 202px 가 투명하게 잔존(opacity 0).

### 수정 (`src/04-engine.js`)

- `tacBodyNat()` — 자연 높이 실측. `scrollHeight` 는 clientHeight 를 바닥으로
  가져 명시 height 에 잠기므로 자식 rect 합산으로 잰다.
- `tacBodySetH()` — 단일 기록자. 최초 지정만 무전이(auto→px 스냅 1회 한정),
  이후 숫자→숫자로 CSS 전이(.58s)가 받는다.
- `layoutGameColumn` 본문 분기: height 기록으로 교체. 목표식은 구 의미론 유지
  `(headH+nat ≤ allow) ? nat : allow−headH`
  — `min(nat, allow−headH)` 는 PC mini 경계 스크롤(실측 회귀로 철회),
  `max(allow, nat)` 는 양성 피드백(need↑→field↓→allow↑, 본문 428px 폭주)로 철회.
- `applyTacticFold` 사문화 앵커 래퍼 제거(rAF→layout 만).
- `tacticContentSwap` 도 height 심기로 교체.
- CSS §8 전이 목록에 padding 추가(접힘 시 상하 10px 스냅 완화).

### 결과

mini→full 램프 최대 +14px/36ms(≈392px/s, 판정 상한 2200px/s) · fold 정상 접힘.

---

## 2. 부수 실결함 4건 (전부 진단 훅 실측)

| # | 결함 | 원인 → 수정 | 실측 |
|---|---|---|---|
| 1 | PC mini 3px 상시 스크롤 | `_panelNeed` 히스테리시스(12px)가 **증가 방향**까지 막아 need 고착. 예약은 바닥값이므로 증가 즉시/감소만 12px 로 비대칭화 | need 144 고착 vs 필요 147. 구버전에서 안 보인 이유 = 사문화된 CSS 가 우연히 R5 를 가림 |
| 2 | PC 최대올림 필드 크리프 | `#cw-handle` 이 flex 압착돼 hh↓ → needField↑ → field↑ → 더 압착의 무한 피드백. `flex:0 0 auto; min-height:22px` | hh 17→10, field 817→825… 패스당 1px |
| 3 | 이닝 전환 프레임 스파이크(v186 ②, PC) | 필드 보간(0.45s) 중 3840×1400+ 버퍼 재할당 13회, 1회당 100~350ms. → `fieldBufPrealloc`(보간 목표로 1회 선할당 + 560ms 잠금, camF 비율 이동) + `syncSize` 미세(≤6px) 재할당 억제 + 300ms 트레일링 정합 | 재할당 13→3 · 스파이크 9(117~350ms)→3 · v186 39/39. 드래그(즉시 경로)는 손 추종 우선으로 잠금 제외 |
| 4 | height=max(allow,nat) 폭주 | max-height '상한' 의미를 실높이로 그대로 옮기면 피드백 | mini 본문 428px → 목표식 교정으로 해소 |

---

## 3. 검증기 이관 2건 (원칙: 삭제 금지 · 새 기준으로 완화·이관, 근거 주석 명기)

| 검증기 | 문제 | 이관 |
|---|---|---|
| v187 ①② | 고정 대기(700/750ms) 세대. 전이(0.58s)+보간(0.45s)이 실제로 돌자 수렴 도중 측정 — fold 773/775/754 산포, 드래그 before=754 허상 vs 진짜 하한 886 | `settle_layout`(값 연속 3회 동일)로 교체 → 108/108 |
| v190 ③ feas | `gameH−(cwMin+panel+8)` 어림식(핸들 미포함·실패널 기준)이 **핸들 압착 크리프와 우연히 상쇄**돼 통과해 왔음. 압착을 고치자 허위 실패(제품 하한 812 vs 어림 829→815) | 제품 예약 산식 `gh−(hh+cwMin+max(_panelNeed,44))` 로 동일화(PROBE 에 hh·need 추가) → 464/464 |

---

## 4. 진단 훅 (플래그 게이트 — 제품 무해, 유지)

```
window.__layoutDiag = true   → window.__layoutLog
  layoutGameColumn 패스별: gh / need / needField / softMin / fieldMin·Max /
  user / fH / hh / cwMin / lineH / cwPad / gap / cw 마지막 자식 높이
window.__cvDiag = true       → window.__cvLog
  캔버스 버퍼 재할당: 시각 / bw×bh / 직전 크기
```

"검증 실패가 제품 수정으로 사라지지 않으면 제품에 진단 훅을 넣어 전수 기록"
원칙의 구현체다. 이번 세션의 결함 2·3 이 전부 이 훅으로 특정됐다.

---

## 5. VQA 수동 스캔 간헐 1건 — 미재현, 진단 훅 상시화

첫 full 실행(체인 내, 462.6s)에서 수동 스캔 1건: 1사·3루 1루타 연출 중
타자 텔레포트 28u @t=500ms — from 은 홈→1루의 66% 지점, to 는 정확히
BASEPT[1](322,288). 520ms 주루 트윈이 67% 지점에서 목표로 스냅된 형태다.

재현 시도 3중 — 전부 클린:
- 동일 seed 42 로 full 재실행(399.7s): 표적 47/47 + 수동 52건 이상 0
  (수동 세그 수 62→52 — 수동 스캔은 실시간 타이밍 의존, 시드 결정론 아님)
- 동일 조합(single·3루·1아웃) salt 0~11 표적 강제 12회 + 수동 26건: 이상 0
- 코드 정독: 목표-스냅 경로는 skip 분기 2곳뿐인데 발화자 부재
  (VQA 는 skip 미사용, 세그 dur 2081ms 는 정상 완주 길이)

원칙(여백·상한 추측 수정 금지)대로 제품은 수정하지 않는다. 대신
`src/06-render.js` 에 **트윈 진단 훅**을 상시 심었다(SC.batter 한정, 경량):
tweenTo 즉시대입 / updateTweens 스킵대입 / stopTweens 도중 제거(잔여>6u)
세 경로가 `window.__twLog` 에 시각·좌표·잔여거리를 남긴다.
다음 발생 시 로그 대조로 경로가 즉시 확정된다.

## 6. 문서

- `docs/GAME_SCREEN_RULES.md` — 6-2 를 해결로 이동(원인·증거·해법·수치),
  §4 에 height 단일 제어·scrollHeight 바닥 함정·목표식 근거,
  §5 에 settle 이관·검증기 어림식 상쇄 함정·진단 훅 사용법, §7 현재 상태 갱신.
- 본 CHANGELOG.

## 7. 파일

- `src/04-engine.js` — tacBodyNat/tacBodySetH, 본문 분기 height 화,
  applyTacticFold 정리, need 비대칭 히스테리시스, applyColumnHeights 선할당 호출,
  진단 훅(__layoutDiag)
- `src/06-render.js` — fieldBufPrealloc + 잠금, syncSize 미세 재할당 억제·정합,
  진단 훅(__cvDiag)
- `styles/20-v183.css` — §1 핸들 압착 금지, §8 padding 전이
- `verify/verify_v187.py` — settle_layout 이관
- `verify/verify_v190.py` — feas 산식 제품 동일화(PROBE hh·need)
