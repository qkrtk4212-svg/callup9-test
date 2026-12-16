# v250 — 캐릭터 렌더링 개선 패치(CALLUP9_v248_display_fix) 적용

바탕: v249(ws_v249). 원본: `C:\CALLUP9_CHARACTER\deliverables\CALLUP9_v248_display_fix.zip` 의 `callup-nine-v248-display.patch`(git apply — v249 에 오프셋만 있고 그대로 적용).
- 경기장 캔버스 image-rendering auto · 선수 셀 배율별 필터(축소 = 셀 떼어 보간 · 1.5배↑ = 정확히 2배 복제 후 경계만 보간) · 견제/벤치클리어링 미니게임 보간.
- **v250 손질:** 셀 캐시 키를 텍스처 이름 → 그림 개체 id 로. v249 의 상대팀 빨강 텍스처가 같은 이름을 쓰므로, 원래 키로는 두 팀이 번갈아 매 프레임 캐시를 다시 만든다. 상한 32 → 48(두 팀 몫, 최대 12 MiB).
