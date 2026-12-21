# v262 — 로비 치어리더 24차

바탕: v261(오프닝 하늘 띠 수정 포함).

- 하린·유나: `assets/cheer/lobby24` 투명 PNG 250장(원본 바이트 그대로). 대기 위치별 진입·복귀 경로 24개.
- 서윤: `assets/cheer/seoyun24` 투명 WebP 169장. 심호흡 s05 · 중단 시 release 처리(SeoyunActor).
- `src/05-v259-lobby-data.js` · `src/06-v255-cheer.js` 를 24차 패키지 파일로 교체(같은 기준본 · Hero9.diff 추가 적용 안 함).
- 쓰지 않게 된 `assets/cheer/lobby15`(15차 webp 509장)는 v262 사본에서 뺐다(ws_v261 · ws_v260 에 남아 있음).
- 합본이 PNG 때문에 약 48MB 커졌다(167.6 → 215.9MB).
