# A급 이벤트 v12 모듈 생성기 (v266)

`src/06-v266-major-fx.js`(window.C9Major)는 손으로 고치지 않고 이 생성기로 만든다.

- 원본(확정 시안 v12 소스): `C:/CALLUP9/work/mg/major/icons.js`, `work/mg/pace/art.js`, `work/mg/size/stadium.js` — 그림 코드는 바이트 그대로 옮긴다.
- 바꾸는 것은 `port.py` 가 단언하며 치환하는 곳뿐이다: 실제 점수·팀 색, 두 자리 점수(7세그먼트 두 자리), 히어로 컷인 얼굴(실제 초상화), 글꼴 Slug → CallupDisplay, glyph 내보내기.
- `head.js` · `tail.js` 는 게임 연결부(크기 표 · 띠 측정 · 시계 · 정리)다.

다시 만들기:

```
python -I tools/major-fx/port.py tools/major-fx/head.js tools/major-fx/tail.js src/06-v266-major-fx.js
```

v266 납품본의 모듈은 이 명령의 출력과 바이트가 같다(12/24 확인).
