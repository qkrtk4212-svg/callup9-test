# v252 — 선수별 얼굴(CALLUP9_FACES_80) 통합

바탕: v251(ws_v251 — 납품본 SHA-256 이 팩 기준값 8a1895…a77d 와 일치). 팩 원본은 tools/faces80/ 에 보존.
- 팩의 build_v251.py 는 단일 HTML 을 고친다 — 같은 패치를 **소스에** 옮겼다: `tools/faces80/build_faces_src.py`(한 번만 실행 — 다시 돌리면 roster_hook 이 '이미 설치' 로 멈춘다).
  - `src/23-v252-faces.js` — runtime.js + adapter.js + faces.json(구단 머리 시트 8장 = assets/faces80/*.png, merge.py 가 인라인) + c9CardCell.
  - roster_hook.patch 그대로(04-engine 투수 교체 · 타자 · 06-render 수비 배치 · 주자 · 임시 주자 · 도루 주자에 카드 ID 인계).
  - drawSprite: 팀 색 텍스처 · 프레임 확정 뒤 그리기 직전에 카드 얼굴 셀로 교체(좌표 · 배율 · 판정 그대로). v249 빨강 텍스처에도 같이 적용.
- faces.json 의 `players`(실행에 안 쓰는 메타데이터)는 넣지 않았다 — 초상화 경로가 있어 merge.py 가 초상화 80장을 한 번 더 인라인했다(+22 MB).
