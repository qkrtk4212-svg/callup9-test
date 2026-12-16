# v254 — 축소 · 팬에서 맵 바깥 노출 제거

바탕: v253.
- 06-render 그리기의 가장자리 보정 · panLimits · canPanView 가 화면 높이 대신 HUD 윗변(_coverFieldH)까지만 막았다.
  v248 에서 cover 하한은 캔버스 전체 높이(cvH)로 바꿨지만 이 셋은 그대로여서, 최대 축소에서 맵이 HUD 윗변 기준 가운데에 놓이고
  반투명 HUD 뒤(모바일 306 캔버스 px, 위로 끌면 648 px)가 비었다. 셋 다 cvH 로 맞춤.
