# 엠팍 콜업나인 v166 — 정합성 검증 파이프라인 복구 · 연출 회귀 상시화

게임 코드 변경은 없다. **"매 업데이트마다 검증"이 왜 작동하지 않았는지**를 규명하고,
v165에서 만든 연출 검증을 상시 게이트에 편입한 릴리스다.

---

## 1. 원인 규명 — 상시 검증 체인은 v147부터 침묵 중단 상태였다

`package.json`의 표준 회귀는 **`&&` 체인**이다.

```
test = build && check && test:audio && test:rules && test:layout
```

`test:audio`가 가리키던 `verify/audio_contract.py`는 **v147 커밋(212d38c)에서
`tools/generate_audio.py`와 함께 삭제**됐다(파일 음원 폐기 → 전량 합성 전환).
그러나 `package.json`과 `CONTRIBUTING.md`는 삭제된 파일을 계속 가리켰다.

```
$ npm run test:audio
python3: can't open file 'verify/audio_contract.py': [Errno 2] No such file or directory
종료코드 2
```

`&&` 체인이므로 **뒤의 `test:rules`·`test:layout`은 한 번도 실행되지 않았다.**
`test:all`은 `npm run test`로 시작하므로 매트릭스·소크·CSS·밸런스까지 전부 도달 불가였다.
즉 v147~v165의 18개 버전 동안 상시 검증은 3단계에서 끊긴 채였고,
실제 검증은 개별 스크립트를 수동으로 골라 돌릴 때만 이뤄졌다.

**부수 파손 2건**도 같이 확인됐다.

| 대상 | 상태 |
|---|---|
| `verify/audio_runtime.py` | v147에 사라진 `AudioCore.loadManifest()` API를 계속 호출 → `ReferenceError`로 항상 실패 |
| 〃 | 14개 검증 스크립트 중 **이 파일만** Chromium 경로 폴백이 없어 `CHROME_BIN` 미설정 환경에서 즉시 종료 |
| `test:visual`(shot_compare) | 베이스라인 디렉터리 `shots/`가 존재하지 않음 — 비교 대상 없음 |

## 2. 원인 규명 — 렌더링 계층을 보는 검증기가 애초에 없었다

체인이 살아 있었더라도 v165에서 잡은 8건은 잡히지 않았다. 기존 검증기의 관측 계층이
두 갈래뿐이었기 때문이다.

| 검증기 | 관측 대상 |
|---|---|
| rules_oracle · scenario_matrix · sim_soak · balance · triple_play | **엔진 상태값**(outcome / runs / bases / outs) |
| verify_layout · verify_css_snapshot · shot_compare | **정적 화면**(뷰포트별 UI 좌표 · 계산 스타일) |

v165의 결함은 전부 "엔진 상태는 옳은데 **화면의 배우가 시간축에서 잘못 움직인다**" 유형이다.
scenario_matrix는 주석에 '애니메이션 포함 전체 라이브 경로 검증'이라 적혀 있지만 실제 판정은
`{outcome, outType, runs, after, dp, extraOut, isOut}` 상태값 대조뿐이고, sim_soak이 좌표를
보는 유일한 지점은 `isFinite(x)` NaN 검사다. **주자가 몇 초 멈춰 있었는지, 같은 진루를 두 번
연출했는지, 홈에서 즉시 사라졌는지를 판정하는 코드는 존재하지 않았다.**

특히 병살 룰 불일치(엔진 잔류 vs 연출 홈인)는 엔진 기대값이 "잔류"로 오라클에 박혀 있었으므로
엔진 검증기 입장에서는 **정상 통과**였다. 검증기가 틀린 기대값을 지키고 있었던 셈이다.

## 3. 조치 — 배선 복구

```
✔ generate:audio        삭제(대상 파일이 v147에 제거됨)
✔ test:audio            → verify/audio_runtime.py 로 재지정
✔ test:audio:runtime    삭제(test:audio 와 중복)
✔ verify/audio_runtime.py  현행 합성 API 로 재작성 + Chromium 폴백 추가
✔ CONTRIBUTING.md       삭제된 스크립트·파일 안내 4건 제거, 실제 절차로 갱신
✔ package.json version  1.6.4 → 1.6.6 (v165까지 갱신이 누락돼 있었다)
```

재작성한 `audio_runtime.py`의 검사 항목: AudioContext 기동, SFX 뱅크 키 수(실측 58),
`BGM.start('game')` 후 재생 상태, 트랙 수(정규 8 + 큐 스코어 2), 큐 이벤트 수, 페이지 JS 오류.
**v147 이후 처음으로 통과했다.**

## 4. 조치 — 연출 회귀를 상시 게이트에 편입

v165에서 만든 `verify/visual_qa.py`는 ZIP에 파일로만 들어 있었고 배선되지 않았다. 편입했다.

```
test:vqa       = visual_qa.py --profile core   (17케이스 · 약 2분 40초)
test:vqa:full  = visual_qa.py (전량)           (47케이스 · 약 7분 30초)

test     = build → check → test:audio → test:rules → test:layout → test:vqa
test:all = test:wiring → (test) → matrix → soak → sets → css → balance → test:vqa:full
```

`--profile core`를 신설했다. **서로 다른 연출 함수를 최소 1회씩 전부 통과**시키는 최소 집합이며,
v165에서 실제로 결함이 나왔던 케이스를 우선 포함해 회귀를 감시한다.

```
안타_1루 · 만루홈런 · 삼진_1루
땅볼_1루_0아웃 · 땅볼_13루_1아웃        (이중 주루 회귀 · 홈인 퇴장)
플라이_2루_0아웃 · 플라이_3루_1아웃      (태그업 이중 연출)
병살_1루_0아웃 · 병살_13루_0아웃 · 병살_1루_1아웃 · 삼중살_12루
볼넷_만루 · 실책_12루 · 악송구_무주자    (밀어내기 홈인 · 악송구 오주행)
도루_1루_A · 홈스틸_A · 히트앤런_1루_B   (홈스틸 퇴장 · 도루자 아웃 연출)
```

게이트로 쓰려면 실패가 실패로 잡혀야 하므로 **종료코드**도 넣었다.
`0` 통과 / `1` 연출 이상 검출 / `2` 프로파일 정의 오류 / `3` 미도달·JS 오류(검증 불완전).

## 5. 조치 — 배선 부패 자체를 검사하는 메타 검증기 신설

같은 사고가 재발하지 않게 `verify/verify_wiring.py`(`npm run test:wiring`)를 만들었다.
`test:all`의 **첫 단계**에 둔다.

| 검사 | 이번 사고와의 대응 |
|---|---|
| scripts 참조 파일 존재 | `test:audio → 삭제된 파일` 을 잡는다 |
| 참조 스크립트 구문 파싱 | 검증기 자체가 깨진 채 방치되는 것을 잡는다 |
| Chromium 경로 폴백 보유 | `audio_runtime.py` 만 폴백이 없던 문제를 잡는다 |
| 체인 전개 후 필수 검증기 편입 | 게이트에서 검증기가 조용히 빠지는 것을 잡는다 |
| 문서가 죽은 스크립트를 안내하는지 | `CONTRIBUTING.md` 부패를 잡는다 |
| visual_qa 프로파일 ↔ 케이스 이름 정합 | 오타로 커버리지가 비는 것을 잡는다 |

도입 즉시 **문서 부패 4건**을 검출했고(수정 완료), `test:vqa`를 체인에서 일부러 빼는
역검증에서도 정상적으로 실패를 반환했다.

## 6. 실행 결과

```
$ npm run test:wiring
참조 스크립트 14개 · 게이트 체인 7단계 · 릴리스 체인 15단계
✅ 검증 배선 정합 — 죽은 참조·체인 누락 없음

$ npm test
build            leftover asset refs: 0
check            JavaScript syntax OK: 12 files
test:audio       ok: true (sfxKeys 58 · tracks 10 · pageErrors 0)
test:rules       72케이스 중 0건 룰 위반
test:layout      m360·m390·m412·m540·t768·pc1280 — 총 결함 0건
test:vqa         표적 17/17 (이상 0) · 수동 이상 0/22 — 159.7s
```

**전 단계 완주는 v147 이후 처음이다.**

## 7. 남은 부채

```
· test:visual(shot_compare) 베이스라인 shots/ 부재 — 별도 과제. 현재 어떤 체인에도 없다.
· 오프닝 큐 시점 ↔ 화면 애니메이션 시점 일치는 자동 검사 불가(수동 확인 필요).
  v147에 삭제된 audio_contract.py 가 담당하던 역할로, 합성 구조에서는 재설계가 필요하다.
· visual_qa 는 헤드리스 rAF 스톨에 취약하다(20~26유닛 프레임 스킵을 순간이동으로 오인).
  속도 임계(0.55u/ms)로 억제했으나 CI 부하가 높으면 재발할 수 있다.
```

---

**파일**: `callup-nine-full-v166.zip` (프로젝트 전체 + `callup-nine-merged.html` 포함)
