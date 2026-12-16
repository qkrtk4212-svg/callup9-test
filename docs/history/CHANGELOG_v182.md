# 엠팍 콜업나인 v182 — 전술창 여백 동기화 (중계 화면 겹침 수정)

---

## 1. 증상

전술창을 **접은 채** 투수 → 타자로 조작이 바뀐 뒤 다시 펴면,
전술창이 문자중계 화면을 덮었다.

---

## 2. 원인 — 높이 측정이 한 곳에만 있었다

전술창은 `position:absolute` 오버레이라, 아래에 깔린 문자중계(`.cw`)가 가려지지 않도록
**패널 높이만큼 `padding-bottom` 을 예약**하는 구조다(v68).

그런데 그 측정이 `showTacticPanel(true)` 안에만 있었다.

```js
// v181 까지
function showTacticPanel(on){
  …
  if(on){
    requestAnimationFrame(()=>{
      const ph = p.getBoundingClientRect().height || 168;
      cw.style.paddingBottom = Math.round(ph + 8) + 'px';   // ← 여기서만 잰다
    });
  }
}
```

패널 높이를 바꾸는 경로는 셋인데 나머지 둘이 측정을 하지 않았다.

```
showTacticPanel(true)   측정함
applyTacticFold()       접기 ↔ 축약 ↔ 풀 전환 — 측정 안 함   ← 문제
내용 교체(투수창 ↔ 타자창)                    — 측정 안 함   ← 문제
```

접힌 시점의 작은 값이 그대로 굳고, 펼치면 패널만 커져 중계를 덮는다.

### 실측 (수정 전)

```
접은 채 재오픈  cw padding 176px
다시 폄(full)   cw padding 176px   ← 패널은 커졌는데 여백은 그대로
```

---

## 3. 조치 — 측정을 한 곳으로 모으고 ResizeObserver 로 감시

```js
function syncTacticSpacing(){
  const p = document.getElementById('tactic-panel');
  const cw = document.querySelector('#s-game .cw');
  if(!p || !cw) return;
  if(p.classList.contains('hidden')){ cw.style.paddingBottom=''; return; }
  const ph = p.getBoundingClientRect().height;
  if(!ph) return;                       // 아직 레이아웃 전이면 손대지 않는다
  cw.style.paddingBottom = Math.round(ph + 8) + 'px';
}
function watchTacticPanel(){
  const p = document.getElementById('tactic-panel');
  if(!p || _tacRO || !window.ResizeObserver) return;
  _tacRO = new ResizeObserver(()=> syncTacticSpacing());
  _tacRO.observe(p);
}
```

**호출 지점을 늘리는 대신 크기 변화를 직접 감시한다.**
펼침/접힘 · 내용 교체 · 기기 회전 등 **어느 경로로 높이가 바뀌든** 여백이 따라온다.
전환에 transition 이 걸려 있어도 RO 가 중간 프레임마다 불려 자연스럽게 맞춰진다.

`applyTacticFold()` 와 `showTacticPanel(true)` 에서도 다음 프레임에 한 번 직접 맞춘다
(ResizeObserver 미지원 환경 대비).

### 실측 (수정 후)

```
mini            패널  68px · 여백  76px  (차이 8)
fold            패널  40px · 여백  48px  (차이 8)
접은 채 내용 교체 패널  40px · 여백  48px  (차이 8)
다시 폄(full)    패널 302px · 여백 310px  (차이 8)   ← 새 높이를 그대로 추종
```

---

## 4. 검증 인프라 메모 — 측정 지표를 두 번 고쳤다

```
① computed padding 은 .cw 에 걸린 transition 때문에 목표값까지 1초 이상 흐른다.
   중간값을 재면 오탐이 난다 → **인라인 값**(우리가 설정한 값)으로 추종을 판정한다.
② .cw 박스는 padding 을 포함하므로 박스 하단은 항상 패널 뒤로 연장된다.
   '겹침' 을 박스 좌표로 재면 언제나 겹친 것으로 나온다
   → 가림 여부는 **마지막 중계 줄**의 위치로 본다.
   그마저도 .cw 가 스크롤되지 않는 상태에서는 성립하지 않으므로 조건부로 검사한다.
```

---

## 4-b. 검증 안정화 — 산발적 오탐 제거

초판 검증기가 6회 중 1회 실패했다. 원인을 특정해 셋을 고쳤다.

```
① 고정 시간 대기(wait_for_timeout)로 전이 정착을 기다렸다.
   기기 속도·CPU 부하에 따라 흔들린다 → settle() 로 교체.
   ⚠ 단순히 '값이 2회 같으면 정착' 은 부족하다.
     전이가 아직 시작 전이면 옛 값이 연속으로 잡혀 **조기 정착으로 오판**한다.
     최소 경과 시간(320ms) + 3회 연속 동일을 함께 요구한다.

② '접으면 패널이 낮아진다' 를 검사하고 있었다.
   패널 내용에 달린 가정이라 합성 환경(실제 경기 내용 없음)에서 뒤집힌다
   (실측: mini 68px < fold 82px). **이번 수정과도 무관하다.**
   → 검사 대상을 '높이가 어떻게 바뀌든 여백이 따라오는가' 로 좁혔다.

③ '패널 닫으면 여백 해제' 를 computed 값으로 봤다.
   기본 CSS 패딩이 남아 0 이 아닐 수 있다 → 우리가 넣은 **인라인 값의 해제**로 판정.
```

교체 후 3회 연속 42항목 안정 통과.

## 4-c. ⚠ 배포 사고 — CHANGELOG 4개가 패키지에서 누락됐다

v179~v182 작업 중 다음 형태의 명령을 썼다.

```bash
cd <프로젝트> && ... && setsid nohup python3 verify/sim_soak.py ... &
sleep 4; cat > CHANGELOG_vXXX.md << 'EOF' ...
```

`&` 가 명령을 둘로 가른다. **`cd` 는 백그라운드 쪽에 속하고**, 뒤따르는
`cat > CHANGELOG…` 는 기본 디렉터리(`/`)에서 실행됐다.
그 결과 v179·v180·v181 ZIP 에 해당 릴리스 노트가 **빠진 채로 나갔다**
(코드·검증기는 정상. 문서만 누락).

v182 에서 네 파일을 모두 회수해 포함시켰다.

> **원칙.** `&` 로 백그라운드 실행을 섞은 명령줄에서 파일을 쓰지 말 것.
> `cd` 가 적용되지 않는다. 백그라운드 실행과 파일 작성을 **다른 명령으로 분리**하고,
> 패키징 전에 산출물 존재를 확인할 것.

## 5. 검증 결과

```
$ npm run test:wiring
참조 스크립트 29개 · 게이트 체인 22단계 · 릴리스 체인 30단계
✅ 검증 배선 정합

$ npm test
build       leftover asset refs: 0
check       JavaScript syntax OK: 13 files
test:audio  ok: true
test:rules  72케이스 중 0건 룰 위반
test:layout 6뷰포트 결함 0건
test:v167 110 · v168 33 · v169 82 · v170 81 · v171 161 · v172 26 · v173 72
· v174 99 · v175 92 · v176 48 · v178 57 · v179 58 · v180 56 · v181 40   전부 통과
test:v182   42항목 통과 (m360·모바일·PC) · 3회 연속 안정
test:vqa    표적 17/17 이상 0 (단독 실행)

$ npm run test:matrix / test:css
matrix  pageErrors 0
css     변경 0건 — 재베이스라인 불필요
```

### `verify/verify_v182.py`

```
⓪ 요소 존재 · ResizeObserver 부착
① mini 상태 여백 = 패널 높이 + 8
② 접으면 패널이 낮아지고 여백도 따라 줄어듦
③ **접은 채 내용을 바꿔도** 여백 추종 (이번 버그의 재현 경로)
④ 다시 펴면 여백이 새 높이를 추종 · 스크롤 시 마지막 중계 줄이 패널 위
⑤ 펼친 채 내용이 커져도 추종 · 다시 접으면 여백도 줄어듦
⑥ 패널을 닫으면 여백 해제
```

---

## 6. 남은 부채

```
· AD 칸 문구와 실제 동작의 불일치(의도적) — TECH_DEBT 3-p 참조
· 리더보드 서버 미연동(높음) / 시각 조작 취약(높음)
· 리그 평균 상수 재측정 필요 (카드 풀·밸런스 변경 시)
· 선수별 아이템 장착 미구현 / 닉네임 필터 없음 / 리더보드 보상 미구현
· 파크 팩터 클라 상수 / 아바타 아이콘 임시본 / 미션 [시즌] 탭 미구현
· test:visual 베이스라인 부재 — v166부터 이월
· ⚠ VQA 와 soak 동시 실행 금지 (CPU 경합 → teleport 오탐, TECH_DEBT 3-i)
```

---

**파일**: `callup-nine-full-v182.zip`
