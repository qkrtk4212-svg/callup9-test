# QA REPORT v229

`npm test` — 58개 npm 스크립트 · 파이썬 검증기 55회 호출 · 실패 0 · **GATE_EXIT=0** — v229 2026-10-16 07:51:10 시작 · **52분 56초**. play feel 21 PASS/0 FAIL/5 SKIP · menu_hero 446항목 · gres_cards 198항목 · 로그 scratch gate229.log.

## 사용자 지시 ↔ 검출기
| 지시 | 검출기 | 대조 |
|---|---|---|
| 20-1 덱 빈 칸 → 가로 목록 | menu_hero **B24**(새 — 새 저장 · 비운 덱 · 빈 덱 2 탭 · 완성 덱은 닫힘 · PC 두 열 해당 없음) | traystay |
| 20-2 배경 레이어 팩 재구성 | **verify_v229**(새) F1 한 화면 · F3 그림 비율 · F15 폰 테두리 · merged_smoke M7c(새 그림 3장 디코드) | scroll · crop · MERGED 6 |
| 20-3 얼굴 안 가림 · 한 무리 · 7명 · 시선 · 닉네임 자리 | verify_v229 **F6**(얼굴 — 실제 픽셀) · **F13**(한 무리 — 겹침 그래프) · **F2**(7명) · **F12**(시선) · **F14**(진영) · **F7**(닉네임 좌상단 · AI 상대 우하단 · 구장 정보) · F4 이름표 | faceplate · facecover · apart · cornertouch · noflip · zone · vsplate · platex · platebtn · bigicon · oldtext · nofit · platebelow · lowres · hqtable · thumb |
| 20-4 첨부처럼(게임 시작 · 구장 정보) | verify_v229 F8(게임 시작 — 더블클릭 1회) · F7 · F10 | nostart |

## 게이트가 잡은 것
1. **덱 빈 칸 가로 목록** — 재현 프로브(scratch probe_tray_empty.py)로 세 경로(새 저장 · 비운 덱 재진입 · 빈 덱 2 탭)를 먼저 잡고 deckTraySync 로 고친 뒤 같은 프로브로 확인. menu_hero B24(새) 가 네 경우(열림 · 열림 · 완성 덱은 닫힘 · PC 두 열은 해당 없음)를 재고, 대조 traystay(42).
2. **시선 자동 판별 실패(g134)** — 살색 중심 · 모자챙 두 지표가 서로 다르고 둘 다 틀렸다(배트 · 글러브가 띠에 걸림). 80장 대조표를 눈으로 보니 **전부 오른쪽** — 가설 '타자 R · 투수 L' 도 틀렸다. 거울 처리는 레드 팀 전원(사용자 확인 사항).
3. **겹치기 모델의 빈틈(g133)** — 1차 탐색이 '위반 0' 이라던 배치가 실제 화면에서는 뒷줄 얼굴을 다 가렸다: 머리를 폭 30~70% 로 잡았는데 흉상 원화의 모자는 폭 80%. 그리고 같은 줄 이름표끼리 겹침 · 같은 자리 포개기(앞뒤 동률 틈) · VS 줄무늬 위 얼굴 · 폰 잘림 밖 이름표를 모델이 보지 않았다 → 하나씩 제약으로 넣었다. 실제 픽셀 검사(verify_v229 F6)가 최종 판정.
4. **배선** — verify_v228 을 은퇴 폴더로 옮기지 않은 채 돌린 verify_wiring 이 2건으로 잡았다(은퇴 목록 ↔ 폴더 불일치 · 같은 계약 두 자리). 옮긴 뒤 통과.
5. **verify_v229 F6 · F14 가 '위반 0' 배치에서 운 것** — 탐색 모델이 0 이라던 7·7 배치를 실제 픽셀로 재니 ① 빛줄기(팩 30·31 — VS 와 같은 층에 있었다)가 두 얼굴 위를 지났고 ② 이름표 세 개가 VS 상자에 0.1~0.4u 걸쳤다(회전 bbox · px 반올림). → 빛줄기를 선수 **뒤** 층으로 갈라 넣고(VS 만 위), 탐색 모델에 VS 여유(이름표 1.5u · 얼굴 1u)를 더해 다시 풀었다. 실제 렌더링 검사가 모델보다 늘 먼저다.
6. **이전 배치표의 F4 '이름표가 맨 위' 실패** — 검출기 결함이 아니라 옛 표에서 이름표끼리 겹쳐(앞 이름표가 뒤 이름표를 덮음) elementFromPoint 가 다른 이름표를 돌려준 것. 새 표(겹침 금지)에서는 36/36 통과.
7. 배치표(s2)가 모델에선 위반 0 이었는데 실제 알파 검사(verify_v229 F6)에선 36/36 전부 얼굴이 앞 선수 그림에 가렸다 — 포트레이트 96장(게임 80 · 고화질 14 · 유저캐 2)의 불투명 합집합을 재 보니(fo3_masks.py) 4:5 칸을 사실상 꽉 채움(모든 행 x 0~1). '머리 80% · 몸통 88%' 사각형 모델이 틀렸던 것 → 얼굴 보호 규칙을 '앞 선수의 칸 전체 + 1u' 로 바꿔(s3) 다시 탐색.
8. 'AI 상대' 글자(8.5cqw)가 게임 시작 버튼(꺾쇠 포함)과 360×800 · 390×844 에서 3px 겹침(probe_ai_btn.py 실측) → 7.6cqw · 꺾쇠 간격 1.8cqw.
9. 작은 보드(320×568 · 375×667, u ≈ 3.2px)에서 글자 하한 9px 때문에 긴 이름('전설의 자유인' · '수습 나사')의 이름표가 넓어져 VS 상자에 걸침(F14) → faceoffAvoidVS: 걸친 이름표를 제 편 쪽으로 민다(--dx). 대조 novsnudge 추가.
10. (검토 워크플로 g135 — 게이트 통과 뒤) faceoffAvoidVS 가 VS 와 닿지 않는 이름표를 밀어냈다: 회전 2° 의 외접 상자(getBoundingClientRect, +0.39u) + 1.5u 여유의 이중 계산으로 홈 7인 포수(−6u) · 홈 5인 내야수(−18.5u) 이름표가 제 칸을 떠났다. 검출기 F5 는 세로만 묶어 못 봤다 → 회전 전 상자(offset*) · 0.5u 여유 · ±8u 상한, F5 에 가로 결속 불변식 + platex 대조.
11. (검토) prefers-reduced-motion 규칙 (1,2,0) 이 등장 연출 규칙 (1,3,0) 에 특이도로 져서 동작 줄이기에서도 미끄러져 들어왔다 → 같은 특이도로.
12. (검토) .fo3-ic 가 상속 16px 의 em 이라 아이콘(20.8px)이 이름표 판(14~20px) 밖으로 나갔다 — 판에 font-size:var(--fs). F4 에 '아이콘이 판 안' 불변식 + bigicon 대조.
13. (검토) 320px 무대에서 긴 닉네임이 50cqw 를 넘어 구장 정보 판 밑으로 깔림 → 구장 판 왼끝까지 줄이고 말줄임.
14. (검토) 원정 불펜2 이름표(아래 끝 161.4u)가 1280×540(버튼 위 끝 160.3u) · 320×568 에서 게임 시작 버튼 꺾쇠와 겹침 — 탐색의 버튼 구역(163u)이 44px 최소 높이를 몰랐다 → 구역 160u 로 재검증, F7 에 '이름표가 버튼 · 닉네임 · AI 상대와 안 겹침' + platebtn 대조.
15. (검토) 검출기 쪽: F12 가 제품의 data-face 를 오라클로 씀 → 검증기 자체 시선 표 · F6 이 fo3-fx 한 장만 덮개로 봄 → 보드의 선수 위 층 전부 · 유저캐 표본 0 → 구성 추가 · F13 이 경계 상자 겹침 → 불투명 접촉 · lowres 대조가 상위 집합 → 경로만 바꾸는 주입 + hqtable · F10 의 data: 탈출구 제거 + thumb 대조 · 이름표 아이콘은 보통 포트레이트(병합본 innerHTML 선수당 ≈1 MB 절약).
16. (5차 검증 — 보강된 F6) 구장 정보 판이 짧은 보드(1280×540 · 320×568)에서 px 최소 글자 때문에 35u 까지 내려와 홈 지명타자의 오른쪽 얼굴 점(x 55.7u)을 덮었다 — 탐색의 판 구역(56,2,98,24)은 눈대중이었다. 9개 뷰에서 판 네 개를 보드 단위로 실측(probe_panels.py: 구장 판 54~97 × 2~35.3 · 닉네임(긴 것) 4~53 × 2~15 · AI 71~97.5 × 167~175 · 버튼 26.5~73.5 × 160.3~175.4)해 구역을 넣고 세 표를 다시 풀었다. 구역은 재지 않은 값이면 틀린다.

**대조:** menu_hero 바뀐 · 새 대조 29/29종 발화(42 — smoke_neg1 · smoke_neg2 · smoke_neg3 · smoke_neg4 · smoke_neg5 · smoke_neg6 · smoke_neg7 · smoke_neg8 · smoke_neg9 · traystay · v229_apart · v229_bigicon · v229_cornertouch · v229_crop · v229_facecover · v229_faceplate · v229_hqtable · v229_lowres · v229_nofit · v229_noflip · v229_nostart · v229_oldtext · v229_platebelow · v229_platebtn · v229_platex · v229_scroll · v229_thumb · v229_vsplate · v229_zone) · smoke_neg1 42 · smoke_neg2 42 · smoke_neg3 42 · smoke_neg4 42 · smoke_neg5 42 · smoke_neg6 42 · smoke_neg7 42 · smoke_neg8 42 · smoke_neg9 42 · v229_neg_apart 42 · v229_neg_bigicon 42 · v229_neg_cornertouch 42 · v229_neg_crop 42 · v229_neg_facecover 42 · v229_neg_faceplate 42 · v229_neg_hqtable 42 · v229_neg_lowres 42 · v229_neg_nofit 42 · v229_neg_noflip 42 · v229_neg_nostart 42 · v229_neg_oldtext 42 · v229_neg_platebelow 42 · v229_neg_platebtn 42 · v229_neg_platex 42 · v229_neg_scroll 42 · v229_neg_thumb 42 · v229_neg_vsplate 42 · v229_neg_zone 42.

(상세: CHANGELOG_v229.md ①~②)
