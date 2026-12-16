// ════════════════════════════════ v228 → v229 → v230 → v231 → v232 → v233 → v234 — 대전 준비(경기 시작 전) 화면 ════════════════════════════════
/* [v234 · 25차 · 2026-10-21] (배치 편집기로 폰 배치를 새로 보냄) "새로 보냄. 블루팀 선발은 외야보다 상위 레이어로 배치." + (작업 중) "지명타자와 선발투수의 얼굴은 가려지면 안 된다"
   · 두 별 맨 앞 FO_Z_TOP — 선발 · 지명타자는 두 팀 모두 팀의 맨 앞 겹(높이 정렬 뒤 두 별만 맨 앞으로 · 둘 사이는 높이 순). 앞 선수가 별 얼굴을 덮을 수 없다.
   · 별 얼굴 상자 — 두 별은 얼굴 전체(블루 u .28~.82 · 레드 u .18~.72 · v .36~.70 — 원화 8장 실측 · 눈썹~턱 · 양 볼)가 글자 판 · VS 에도 안 닿는다. 나머지 선수는 다섯 점 그대로.
   · 여섯 표를 이 규칙으로 다시 풀었다(사선 · 얼굴 · 외톨이 — 최악 덱 · 옮긴 거리는 사용자가 보낸 자리에서):
     phone 블루 (97% 축소): 선발 8.5 · 지명타자 8.9 · 포수 6.1 · 내야수 4.7 · 외야수 5.7 · 불펜1 2.5 · 불펜2 4.5(합 41.0)
     phone 레드 (94% 축소): 선발 9.3 · 지명타자 12.8 · 포수 2.7 · 내야수 8.6 · 외야수 7.8 · 불펜1 43.5 · 불펜2 8.3(합 93.0)
     pcp 블루: 지명타자 3.1 · 포수 1.3 · 외야수 0.9 · 불펜2 0.7(합 6.0)
     pcp 레드: 선발 2.7 · 지명타자 0.5 · 포수 5.5 · 내야수 6.5 · 외야수 6.2 · 불펜2 9.2(합 30.6)
     pcw 블루: 선발 0.8 · 지명타자 0.3 · 포수 2.0 · 외야수 1.0 · 불펜1 0.5 · 불펜2 0.7(합 5.3)
     pcw 레드: 선발 5.5 · 지명타자 7.8 · 포수 5.3 · 외야수 8.8 · 불펜1 3.8 · 불펜2 6.4(합 37.7)
     폰은 보낸 크기(대 49.8 · 51.7 / 49.8 · 49.8)로는 두 별 맨 앞 · 별 얼굴까지 지키는 배치가 없었다(거리를 무시한 탐색도 실패) → 발 위치(아래 가운데) 그대로
     블루 97% · 레드 94% 로 줄였다(블루 94 · 레드 88~91% 도 풀리지만 더 줄인다 — 가장 적게 줄인 것). scratch run234u · run234v.
   검출기 verify_v233(F6 별 얼굴 · 배치표 상수) · verify_v234 W12(두 별 맨 앞). */
/* [v233 · 24차 · 2026-10-20] (배치 편집기로 보낸 표) "보냈다. 다만 mo, pcp, pcw 각각에서 화면 크기가 커질 수록 선수 무리는 가운데 남겨지고 화면만 좌우로 넒어지는 느낌이다.
      같은 묶음 안에서 화면 크기가 커질 경우, 선수 무리는 블루팀은 좌측으로, 레드팀은 우측으로 끝단에 붙은 채로 커질 것."
   · 끝단 고정: styles/45-v233.css — 블루 틀(#fo-c1)은 화면 왼끝 · 레드 틀(#fo-c2)은 화면 오른끝. 틀 크기 · 세로 자리는 그대로(화면이 커지면 선수도 커진다).
     사선 · VS · 대치선 · 효과는 가운데 상자 그대로 — 넓은 화면일수록 두 무리가 사선에서 멀어진다(좁은 화면이 가장 빡빡하다).
   · 배치: 사용자가 보낸 표(크기 · 자리)를 그대로 쓰되, 예전에 정한 규칙(가운데 사선 · 얼굴 가림 · 외톨이)에 걸린 선수만 가장 적게 옮겼다(틀 단위 거리):
     phone — 블루 지명타자 10.3 · 포수 5.8 · 내야수 2.4 · 외야수 0.2 · 불펜1 0.3 · 불펜2 9 / 레드 선발 1.1 · 지명타자 12.2 · 포수 8.9 · 내야수 0.5 · 외야수 15.3 · 불펜1 2 · 불펜2 12.6
     pcp — 블루 지명타자 3.1 · 포수 2.2 · 불펜2 0.7 / 레드 선발 2.6 · 지명타자 1 · 포수 5.6 · 내야수 6.1 · 외야수 6.8 · 불펜1 0.4 · 불펜2 9.4
     pcw — 블루 지명타자 0.3 · 포수 2 · 외야수 0.9 · 불펜1 0.5 · 불펜2 0.8 / 레드 선발 3.4 · 지명타자 7.5 · 포수 5.2 · 외야수 5 · 불펜1 4.6 · 불펜2 6.4
     규칙은 팀 틀 기준으로 잰다(scratch fo7_repair.py — 사선 · 앞 선수 → 얼굴은 역할 풀 불투명 합집합 · 글자 판/VS → 얼굴 다섯 점(원화 비율별 · 구역은 실측 합집합) ·
     무리는 실제 원화 80장 + 유저캐의 최악 덱 — 7 · 6 · 5명 어디서도 외톨이 없음 · 7명은 어떤 덱에서도 둘로 갈리지 않음).
     사용자 표에서 바꾸지 않은 것(직접 고른 것으로 본다): 크기(선발 · 지명타자가 가장 크다 — 둘이 같을 필요는 없다) · 글자 판 · VS 아래 몸(얼굴은 안 가린다) · 보이는 몫.
   검출기 verify/verify_v233.py. */
/* [v232 · 23차 · 2026-10-19] "변경. 이 테마로 바꿔보자. 블루팀 선수 크기 괜찮은데, 가장 큰 사이즈의 선수는 둘(선발, 지명타자)로 고정.
      작은 선수의 사이즈는 너무 작음. 큰 선수의 사이즈는 그대로 두되 선수간 사이즈 크기 차이를 줄일 것. 모바일에서 레드팀이 너무 가로 일자로 있음. PC처럼 더 무리 같은 느낌으로 모을 것."
      + "다시 말하지만 블루팀은 오른쪽을, 레드팀은 왼쪽을 봐야한다"
   (테마 = 첨부 callup-nine-layer-stage-05.zip)
   · 테마: styles/44-v232.css(구장 · 청/적 효과 뒤/앞 · 대치선 · VS · Black Han Sans). 틀 = 화면 안 contain 상자 — phone 100 × 200 · pcp 90 × 100(세로 PC — 엠팍 710×800) · pcw 160 × 100.
     사선 = 팩 규칙을 상자에(세로 76% → 32% · 가로 94% → 16%).
   · 크기: 대(선발 · 지명타자 둘만)는 화면 픽셀 그대로(390×844 · 710×800 · 1280×800 에서 v231 과 같은 px) — phone 39 · pcp 21.1 · pcw 33(상자 단위).
     중(포수 · 내야수 · 외야수) 0.72 → 0.80 · 소(불펜) 0.53 → 0.66(대와의 차이 28% → 20% · 47% → 34%).
   · 무리: 폰 레드를 블루 무리(사용자가 좋다고 한 모양)를 상자 가운데로 180° 돌린 모양에서 출발해 촘촘하게 — 퍼짐(무게중심까지 평균 거리 ÷ 대 폭) 0.83 → 0.64 ·
     길쭉함(주축 표준편차 비) 3.40 → 1.46. 여섯 표 모두 퍼짐 ≤ 0.70.
   · 규칙(배치 탐색 scratch fo6_opt.py · 최악 덱 보정 fo6_repair.py · 교차 검사 fo6_worst.py): 사선 · 글자 판 · VS · 얼굴은 역할 풀(투수 41 · 타자 39 + 유저캐)의
     불투명 합집합으로 잰다(검출기와 같은 뜻 — 칸의 투명한 모서리는 걸쳐도 된다) · 얼굴은 어떤 덱이 와도 가리지 않는다 · 한 무리(외톨이 없음) ·
     보이는 몫은 실제 원화 80장의 최악 조합으로 ≥ 0.598(v231 0.70 — 중 · 소를 키우고 더 모으면서 겹침이 늘었다) · 선수 앞 효과(팩의 앞 줄기)는 얼굴을 될 수 있는 대로 피한다(목표 벌점).
   · 시선: 82장의 눈을 다시 봤다 — p103 · p111 · p125 는 왼쪽, 유저캐는 오른쪽(FO_FACING). 블루는 'L' 원화만 · 레드는 'R' 원화만 화면에서 거울.
   검출기 verify/verify_v232.py(F1~F18). */
/* [v231 · 22차 · 2026-10-18] "블루팀의 무리같은 느낌과 거리감 좋음. 전반적으로 포트레이트 크기를 훨씬 키워볼 것"
   · 크기: phone 대 27 → 32 · pcs 24 → 27 · pcw 29 → 33(중 × 0.72 · 소 × 0.53). 무리 규칙(한 덩어리 · 이웃 2명 — 팀당 한 명은 1명까지)은 그대로.
   · 키우려고 바꾼 것: 사선은 빛줄기 밝은 핵(흰 핵 ±6)만 비운다(옅은 번짐 6~9 는 선수 뒤) · 바깥 선수는 화면 가장자리로 칸 폭 25% 까지 걸친다(얼굴 띠는 화면 안) ·
     보이는 몫 ≥ 0.70 · 외톨이 없음을 실제 원화 80장의 **최악 조합**으로 보장(scratch fo5_repair.py — 역할 풀 행렬곱 · 교차 검사 fo4_worst.py) ·
     구장 정보 판을 두 줄로 납작하게(styles/43-v231.css — 폰 판 높이 34u → 15u).
   · 검출기 verify/verify_v231.py(F1~F17 — F17 크기 하한 · 최악 덱 시나리오). */
/* [v230 · 21차 · 2026-10-17] "네임택은 없애도 됨. 포트레이트 전체 사용 권장. Pc용은 pc전용으로 개발. 블루팀 포트레이트들 너무 좁닥하게 붙어있음.
      블루 레드 모두 캐릭터 위치, 크기 전면 재조정. 단 가운데 사선을 침범하면 안 됨"
   · 이름표(네임택) 없음 — 원화를 통째로 보인다(다른 선수 · VS · 글자 판에 덜 가리게: 배치 탐색의 '보이는 몫').
   · 화면 모드 셋(styles/42-v230.css 의 컨테이너 쿼리 — 무대의 --fo-mode): phone(세로 · 9:16 무대 = 배경 그림 보드) ·
     pcs(폭 600↑ · 가로세로비 0.8~1.3 — 엠팍 임베드 710×800) · pcw(폭 600↑ · 1.3↑ — 1280×800 등). PC 는 무대 = 화면 전체, 선수 틀 = 가운데 상자(115×100 · 160×100).
   · 배치표는 모드마다 따로(FO_SLOTS[mode][side][role] = [x, y, w] — 틀 단위). 세 모드의 값을 칸마다 인라인 변수로 다 싣고 CSS 가 모드에 맞는 것을 고른다(창 크기를 바꿔도 다시 그리지 않는다).
   · 사선 = 빛줄기 띠(팩 30·31)의 흰 핵 y = 126.87 − 0.598x(그림 단위). 띠(흰 핵 ±9 — 밝기 20%↑)와 VS 상자를 어떤 선수의 칸도 넘지 않는다(블루는 위 · 레드는 아래).
     6 · 5명은 7명 표에서 불펜만 뺀 같은 자리.
   검출기 verify/verify_v230.py(F1~F16 — 네임택 없음 · 원화 전체(보이는 몫) · 사선 · PC 전용) · merged_smoke. 아래 v229 문단의 이름표 · verify_v229 는 v230 에서 사라졌다(은퇴). */
/* [v228 · 19차] 시안 + 에셋팩(callup-nine-mural-match)으로 재구성 — 고화질본 우선 · 겹친 덩어리 · 사선 · 크기 대비 · 태그 없음.
   [v229 · 20차 · 2026-10-16] "게임 시작 전은 전달한 것을 토대로 화면 새로 구성." — 배경 레이어 팩(callup-nine-background-layers-02: 1080×1920 · 8장) + 첨부 두 장.
     "포트레이트는 기본적으로 전신을 사용하되, 상호간 얼굴을 가리면 안 됨. 캐릭터들이 모여 한 무리가 되어야 함. 캐릭터들은 반드시 혼자 따로 떨어지는 일이 없어야함.
      선발투수, 불펜투수1/2, 지정타자1,포수1,내야수1,외야수1로 총 7명. 각 캐릭터 무리들은 블루팀은 오른쪽 레드팀은 왼쪽을 보고 있어야함.
      그리고 유저닉네임을 좌상단우하단 닉네임자리에 얹어볼 것. 가급적 폰트는 스포티한 무료폰트로."
   · 배경: 팩의 8장을 README 순서대로 합성해 둘로 — 아래(구장 + 청/적 워시 + 청/적 외곽) · 위(청/적 VS 선 + VS). 합본(combined-02)과 픽셀 차 ≤ 2. 무손실 WebP.
     보드 = 그 그림(100u × 177.8u). 폰(9:16 보다 긴 화면)은 cover 로 좌우가 조금 잘리고(≤ 9u), PC 는 9:16 무대를 가운데 두고 양옆은 구장 레이어.
   · 선수: 덱 그대로 7명(선발 · 불펜 1 · 2 · 포수 · 내야수 · 외야수 · 지명타자 — 불펜이 없으면 5~6명). 원화(흉상 — 전신 원화는 없다)를 **자르지 않고** 통째로.
     한 무리: 몸이 서로 겹치고 겹침 그래프가 하나로 이어진다 · 얼굴은 서로 · 이름표 · VS · 판에 가리지 않는다(배치 탐색 scratch fo3_layout_search.py · 검출기 verify_v229).
     청은 사선 위(왼쪽이 깊다) · 적은 사선 아래. 크기: 선발 · 지명타자 36u · 포수 · 내야수 · 외야수 26u · 불펜 19u(44/30/22 · 40/28/20 은 폰 잘림(10%) 안에 이름표를 두는 규칙까지 넣으면 자리가 없었다 — scratch fo3_search*.log).
   · 시선: 블루 → 오른쪽 · 레드 → 왼쪽. 원화 80장은 전부 오른쪽을 본다(FO_FACING) → 레드 팀은 **화면에서만 거울**(CSS scaleX(-1) — 파일은 그대로).
     FO_MIRROR 로 끌 수 있다(가슴 엠블럼 · 글러브 손이 좌우로 바뀐다 — 보고에서 확인).
   · 글자: 닉네임(좌상단 · 칭호) · AI 상대(우하단) · 선수 이름표(등급 색 테두리 + 얼굴 아이콘 — 첨부 1) · 구장 정보 판(우상단 — 첨부 2: 썸네일 · 이름 · 성향 · 출루/장타/홈런) · '게임 시작'(아래 가운데 — 첨부 2).
     팀 이름 글꼴은 --fo-display(스포티한 무료 글꼴 — 아직 없으면 Noto Sans KR 900 기울임).
   검출기 verify/verify_v229.py · merged_smoke(납품본 안 디코드). */
const PORTRAITS_HQ = {
  'b105': 'assets/portraits-hq/b105.webp',
  'b112': 'assets/portraits-hq/b112.webp',
  'b125': 'assets/portraits-hq/b125.webp',
  'b138': 'assets/portraits-hq/b138.webp',
  'b143': 'assets/portraits-hq/b143.webp',
  'b145': 'assets/portraits-hq/b145.webp',
  'b153': 'assets/portraits-hq/b153.webp',
  'p112': 'assets/portraits-hq/p112.webp',
  'p113': 'assets/portraits-hq/p113.webp',
  'p114': 'assets/portraits-hq/p114.webp',
  'p116': 'assets/portraits-hq/p116.webp',
  'p117': 'assets/portraits-hq/p117.webp',
  'p118': 'assets/portraits-hq/p118.webp',
  'p132': 'assets/portraits-hq/p132.webp',
};
function faceoffPortraitSrc(c){
  if(!c) return null;
  if(c.type === 'userchar') return (typeof ucPortraitSrc === 'function') ? ucPortraitSrc(c) : null;
  return (Object.prototype.hasOwnProperty.call(PORTRAITS_HQ, c.id) ? PORTRAITS_HQ[c.id] : null) || portraitSrc(c.id);
}
/* 원화가 보는 쪽 — 'R' 오른쪽 · 'L' 왼쪽 · 'F' 정면(거울 안 함). 표에 없는 키트 원화는 'R'(3/4 시점 · 눈동자도 오른쪽).
   v232(23차 "다시 말하지만 블루팀은 오른쪽을, 레드팀은 왼쪽을 봐야한다"): 82장의 눈 부분을 한 장씩 다시 봤다(scratch v232/eyes_1~4.png) —
   투수 셋(p103 · p111 · p125)은 고개 · 눈동자가 **왼쪽**이고, 유저캐 둘(타자 · 투수)은 정면이 아니라 **오른쪽**을 본다(v229 의 'F' 를 고쳤다).
   → 칸마다: 보는 쪽이 팀 방향(블루 R · 레드 L)과 다르면 화면에서만 거울(파일은 그대로). */
const FO_FACING = { 'uc': 'R', 'p103': 'L', 'p111': 'L', 'p125': 'L' };
function faceoffFacing(c){
  if(!c) return 'F';
  if(Object.prototype.hasOwnProperty.call(FO_FACING, c.id)) return FO_FACING[c.id];
  return (c.type === 'pitcher' || c.type === 'batter') ? 'R' : 'F';
}
const FO_MIRROR = true;                         // 반대로 보는 원화를 화면에서 거울로 돌린다(블루 → 오른쪽 · 레드 → 왼쪽)
/* 배치표 — 모드마다 제 팀 틀 단위 [x, y, w](칸 높이 1.25w · 원화 contain · 아래 가운데). 틀 = phone 100 × 200 · pcp 90 × 100 · pcw 160 × 100
   (v233: 블루 틀은 화면 왼끝 · 레드 틀은 화면 오른끝 — styles/45-v233.css). 6 · 5명은 7명 표에서 불펜만 뺀 같은 자리.
   v233 표 = 사용자가 배치 편집기로 보낸 표(10/20) + 규칙 보정(scratch fo7_repair.py — 위 머리말). */
const FO_SLOTS = {
  phone: {   // v235(26차 — 10/22 폰 배치 · PLAY BALL · 블루 불펜 겹 보정) 대(선발 · 지명타자) 블루 51.8/48.6 · 레드 46.8/46.8
    home: { 선발:[-2.2,0.6,51.8], 지명타자:[-9.3,49,48.6], 포수:[49.1,28.9,35.6], 내야수:[27.1,48.3,35.6], 외야수:[42.1,2.5,35.6], 불펜1:[65,4.4,31.6], 불펜2:[-5.8,98.4,26] },
    away: { 선발:[58.8,146.3,46.8], 지명타자:[58.1,100.2,46.8], 포수:[33.4,126.9,35.5], 내야수:[6.5,164.4,35.5], 외야수:[30.1,153.8,43.8], 불펜1:[78.2,80.1,26], 불펜2:[14.9,144.4,24.8] },
  },
  pcp: {   // v234 표 그대로(v235 — PLAY BALL 은 그림 모양으로 판정해 얼굴에 안 걸린다) 대(선발 · 지명타자) 블루 25/25 · 레드 26.5/25
    home: { 선발:[1.4,8.5,25], 지명타자:[-1.6,31.8,25], 포수:[51.5,6.4,22.5], 내야수:[18.7,11.5,22.5], 외야수:[34.7,2.3,22.5], 불펜1:[38.6,20.7,20], 불펜2:[19.8,30.4,20] },
    away: { 선발:[66.2,40.1,26.5], 지명타자:[63.9,63.8,25], 포수:[50.1,70,22.5], 내야수:[36.8,58,22.5], 외야수:[21.3,65.6,22.5], 불펜1:[52.7,49.6,20], 불펜2:[35.1,75,20] },
  },
  pcw: {   // v234 표 그대로(v235 — PLAY BALL 은 그림 모양으로 판정해 얼굴에 안 걸린다) 대(선발 · 지명타자) 블루 35.1/32.1 · 레드 34/31
    home: { 선발:[-0.5,5.7,35.1], 지명타자:[-0.6,37,32.1], 포수:[47,21.1,27.9], 내야수:[28.7,2.8,27.9], 외야수:[24.9,31.8,27.9], 불펜1:[53,2.4,24.8], 불펜2:[68.8,15.3,24.8] },
    away: { 선발:[128.9,26.2,34], 지명타자:[103.5,43,31], 포수:[79.9,54.5,30.5], 내야수:[126.8,57,27.9], 외야수:[104.7,68.6,27.9], 불펜1:[62.3,61.3,24.8], 불펜2:[92.7,75.6,21.5] },
  },
};
const FO_MODES = [['phone', 'p'], ['pcp', 's'], ['pcw', 'w']];   // 모드 → 인라인 변수 꼬리(--xp · --xs · --xw …) — v232: 세로 PC 는 pcp(꼬리 s 는 그대로)
const FO_BIG = { '선발':1, '지명타자':1 };
/* 같은 높이(y)일 때의 앞뒤 — 배치 탐색과 같은 순서(뒤 → 앞). 덱 순서로 정하면 탐색이 '뒤' 로 본 큰 칸이 앞에 와 작은 칸을 덮는다
   (v230 실측: pcw 블루 내야수 · 지명타자가 y 15.3 동률 → 지명타자가 앞 → 내야수 보이는 몫 0.68 — verify_v230 F5) */
const FO_ROLE_ORDER = ['선발', '지명타자', '포수', '내야수', '외야수', '불펜1', '불펜2'];
/* v234(25차 "블루팀 선발은 외야보다 상위 레이어로 배치" → "지명타자와 선발투수의 얼굴은 가려지면 안 된다"): 두 별(선발 · 지명타자)은 팀의 맨 앞 겹 —
   높이 정렬(아래가 앞)을 하되 두 별만 뒤로 빼 맨 앞에 둔다(둘 사이는 높이 순). 앞 선수가 별 얼굴을 덮을 수 없다. 나머지 선수 얼굴은 배치(규칙 보정)가 지킨다.
   배치 탐색 scratch fo7_search(FO7_ZTOP) · 편집기 zMap · 검출기 verify_v234 W12 와 같은 규칙. */
const FO_Z_TOP = ['선발', '지명타자'];
function faceoffZOrder(side, rows, T){
  const o = rows.slice().sort((a, b)=> (T[a.r.role][1] - T[b.r.role][1]) || (FO_ROLE_ORDER.indexOf(a.r.role) - FO_ROLE_ORDER.indexOf(b.r.role)));
  const z = o.filter(x => !FO_Z_TOP.includes(x.r.role)).concat(o.filter(x => FO_Z_TOP.includes(x.r.role)));
  /* v235 [사용자 지시 26차] "블루팀 진영 제일 아랫쪽의 불펜투수는 지명타자보다 상위 레이어로 설정" — 블루(홈)에서 발끝(y + 1.25w)이 가장 아래인 불펜을
     지명타자 바로 위 겹으로(같으면 역할 순서가 뒤인 것). 배치 탐색 scratch fo7_*(FO7_ZBP) · 편집기 · 검출기 verify_v234 W12 · verify_v235 와 같은 규칙. */
  if(side !== 'home') return z;
  const dh = z.find(x => x.r.role === '지명타자'), bps = z.filter(x => /^불펜/.test(x.r.role));
  if(!dh || !bps.length) return z;
  const foot = x => T[x.r.role][1] + 1.25 * T[x.r.role][2], ri = x => FO_ROLE_ORDER.indexOf(x.r.role);
  const b = bps.reduce((m, x) => (foot(x) > foot(m) || (foot(x) === foot(m) && ri(x) > ri(m))) ? x : m);
  const out = z.filter(x => x !== b); out.splice(out.indexOf(dh) + 1, 0, b); return out;
}
/* 덱(카드 id 또는 카드 객체) → [{card, role}] — 선발 · 타자 넷(포수 · 내야수 · 외야수 · 지명타자) · 불펜(있는 것만, 1 · 2 순서대로) */
function faceoffRoster(deck, resolve){
  const pick = v => (v && typeof v === 'object') ? v : (v ? resolve(v) : null);
  const out = [];
  const p = pick(deck && deck.pitcher); if(p) out.push({card:p, role:'선발'});
  const roles = ['포수','내야수','외야수','지명타자'];
  ((deck && deck.batters) || []).slice(0, 4).forEach((b, i)=>{ const c = pick(b); if(c) out.push({card:c, role:roles[i]}); });
  const bp = ((deck && deck.bullpen) || []).map(pick).filter(Boolean).slice(0, 2);
  bp.forEach((c, i)=> out.push({card:c, role:'불펜' + (i + 1)}));
  return out;
}
function _foEsc(s){ return String(s == null ? '' : s).replace(/[&<>"']/g, ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch])); }
/* 한 팀 — 칸마다 세 모드의 자리 · 크기 · 겹침 순서를 인라인 변수로(--x? --y? --w? --z?). 겹침 순서 = 그 모드에서 아래(앞)에 선 선수가 위(두 별 FO_Z_TOP 은 맨 앞). */
function faceoffTeamHTML(side, roster){
  const want = side === 'home' ? 'R' : 'L';
  const rows = roster.filter(r => FO_SLOTS.phone[side][r.role]).map((r, i)=>({ r, i }));
  const z = {};
  for(const [mode, k] of FO_MODES){
    const T = FO_SLOTS[mode][side];
    faceoffZOrder(side, rows, T).forEach((o, n)=>{ (z[o.i] = z[o.i] || {})[k] = n + 1; });
  }
  const art = rows.map(o=>{
    const src = faceoffPortraitSrc(o.r.card);
    const size = FO_BIG[o.r.role] ? 'l' : /^불펜/.test(o.r.role) ? 's' : 'm';
    const f = faceoffFacing(o.r.card), flip = FO_MIRROR && f !== 'F' && f !== want;
    const vars = FO_MODES.map(([mode, k])=>{ const s = FO_SLOTS[mode][side][o.r.role]; return `--x${k}:${s[0]};--y${k}:${s[1]};--w${k}:${s[2]};--z${k}:${z[o.i][k]}`; }).join(';');
    return `<div class="fo3-p fo3-p-${size}${flip ? ' fo3-flip' : ''}" data-role="${o.r.role}" data-face="${f}" style="${vars};--i:${o.i}">`
         + (src ? `<img class="fo3-por" src="${src}" alt="" draggable="false" decoding="async">` : '') + `</div>`;
  }).join('');
  return { art, n: rows.length };
}
/* 닉네임(좌상단) — 한 줄, 칸 폭을 넘치면 글자를 줄인다(하한 12px — v231) */
function faceoffFitTitle(){
  document.querySelectorAll('#s-faceoff .fo3-tn').forEach(tn=>{
    const el = tn.querySelector('.fo3-tnm'); if(!el) return;
    el.style.fontSize = ''; el.style.maxWidth = ''; el.style.removeProperty('--tnrot');
    let avail = tn.clientWidth;
    if(tn.classList.contains('home')){ const park = document.getElementById('fo-park'); if(park){ const lim = park.getBoundingClientRect().left - tn.getBoundingClientRect().left - 8; if(lim > 0) avail = Math.min(avail, lim); } }   // 구장 정보 판 왼끝 안쪽까지(검토 g135: 320px 무대의 긴 닉네임)
    const need = el.scrollWidth;
    if(avail > 0 && need > avail){ const fs = parseFloat(getComputedStyle(el).fontSize) || 24; el.style.fontSize = Math.max(12, Math.floor(fs * avail / need * 10) / 10) + 'px';   // 하한 12px(v231 — 구장 판이 넓어진 폰에서 긴 닉네임이 말줄임 전에 더 줄어든다)
      if(el.scrollWidth > avail + 1) el.style.maxWidth = Math.floor(avail) + 'px'; }   // 하한에서도 넘치면 말줄임(CSS overflow:hidden · text-overflow:ellipsis)
    /* v232 — 왼끝 기준 −7° 회전은 오른끝을 폭 × sin7° 올린다. 무대 위끝까지 여유(글자 상자 위 − 테두리 몫 − 3px)보다 오르면 그만큼만 기울인다(짧은 닉네임은 팩 그대로 7°) */
    if(tn.classList.contains('home')){
      const st = document.getElementById('fo3-stage'), w = el.offsetWidth;
      const room = (st ? el.getBoundingClientRect().top - st.getBoundingClientRect().top : 0) + Math.max(0, w * Math.sin(7 * Math.PI / 180)) - (parseFloat(getComputedStyle(el).webkitTextStrokeWidth) || 0) - 3;   // 회전 전 상자 위(지금 회전을 되돌려 셈)
      const deg = (w > 0 && room > 0) ? Math.min(7, Math.asin(Math.min(1, room / w)) * 180 / Math.PI) : 0;
      if(deg < 6.99) el.style.setProperty('--tnrot', deg.toFixed(2) + 'deg');
    }
  });
}
let _foStarting = false;
function faceoffStart(){
  if(_foStarting || typeof currentScreen !== 'function' || currentScreen() !== 'faceoff') return;
  if(typeof FlagWipe !== 'undefined' && FlagWipe.active) return;   // v234: 깃발이 걷히는 중에는 시작하지 않는다(자동 검사는 0.4초마다 다시 누른다)
  if(!G.battle || !G.battle.playerDeck) return;
  _foStarting = true;
  try{ startGamePlay(); } finally { setTimeout(()=>{ _foStarting = false; }, 400); }
}
/* showFaceoff(03-ui.js) 가 G.battle 을 정한 뒤 부른다 — 동기(검증기 · 재시작 경로가 곧바로 startGamePlay 를 부른다). */
function renderFaceoff(o){
  const scr = document.getElementById('s-faceoff'); if(!scr) return;
  const home = faceoffRoster(o.playerDeck, findCard), away = faceoffRoster(o.aiDeck, id=>id);
  const H = faceoffTeamHTML('home', home), A = faceoffTeamHTML('away', away);
  const set = (id, html)=>{ const el = document.getElementById(id); if(el) el.innerHTML = html; };
  set('fo-c1', H.art); set('fo-c2', A.art);
  const t = o.title, titleTag = (t && t.id !== 'none') ? `<span class="fo3-ttl" style="--tc:${t.color}">${_foEsc(t.name)}</span>` : '';
  set('fo-n1', `<span class="fo3-tnm">${_foEsc(o.playerName || '유저')}</span>${titleTag}`);
  set('fo-n2', `<span class="fo3-tnm">AI 상대</span>`);
  const board = document.getElementById('fo3-board'); if(board){ board.dataset.home = H.n; board.dataset.away = A.n; }
  // 구장 정보(우상단 — 첨부 2): 썸네일은 고른 구장의 그림(실행 중 주입 — 병합본에 같은 그림을 두 번 싣지 않는다) · 이름 · 성향 · 출루/장타/홈런(parkRows 와 같은 형식)
  const pk = o.park || {}, st = o.stadium || {};
  const tone = (!pk.onBase && !pk.power && !pk.hr) ? 'neutral' : ((pk.hr > 0 || pk.power > 0) ? 'hitter' : 'pitcher');
  const venue = document.getElementById('fo-park');
  if(venue){
    venue.className = 'fo3-venue ' + tone;
    const th = venue.querySelector('.fo3-thumb'); if(th) th.style.backgroundImage = st.src ? `url("${st.src}")` : '';
    const nm = venue.querySelector('.fo3-vn'); if(nm) nm.textContent = st.name || '공터';
    const tg = venue.querySelector('.fo3-vt'); if(tg) tg.textContent = pk.name || '';
    const rows = venue.querySelector('.fo3-vrows');
    if(rows){
      const R = (typeof parkRows === 'function') ? parkRows(pk) : [{label:'출루', val:+pk.onBase || 0}, {label:'장타', val:+pk.power || 0}, {label:'홈런', val:+pk.hr || 0}];
      rows.innerHTML = R.map(r=>`<div class="fo3-vr"><span class="fo3-vl">${_foEsc(r.label)}</span><span class="fo3-vv ${r.val > 0 ? 'up' : r.val < 0 ? 'dn' : ''}">${(r.val > 0 ? '+' : '') + (+r.val).toFixed(1)}</span></div>`).join('');
    }
  }
  const stage = document.getElementById('fo3-stage');
  if(stage){ stage.classList.remove('fo3-in'); void stage.offsetWidth; stage.classList.add('fo3-in'); }
  _foStarting = false;
  requestAnimationFrame(()=>{ faceoffFitTitle(); });
  /* v232 — 닉네임 글꼴(CallupDisplay · 1 MB)은 대전 준비에서만 쓰인다. 지금은 화면이 아직 숨어 있어(goScreen 은 이 함수 뒤) 글꼴 요청도 없으니
     document.fonts.ready 는 이미 풀려 있다 — 그 뒤 맞춤은 대체 글꼴(Noto)로 재고 글꼴이 바뀐 뒤 다시 재지 않았다(게이트 전 검토: 라틴 닉네임은 바뀐 뒤 20% 넓어져
     말줄임 · 구장 판 밑으로 · 기울기 여유 초과). 글꼴을 직접 불러(fonts.load — 숨은 화면에서도 내려받기를 시작한다) 실린 뒤 한 번 더 맞춘다. */
  if(document.fonts && document.fonts.load){
    const txt = ((document.getElementById('fo-n1') || {}).textContent || '') + ((document.getElementById('fo-n2') || {}).textContent || '') + '게임 시작';
    document.fonts.load('400 20px CallupDisplay', txt).then(()=>{ const s = document.getElementById('s-faceoff'); if(s && s.classList.contains('on')) requestAnimationFrame(()=>{ faceoffFitTitle(); }); }).catch(()=>{});
  }
}
window.addEventListener('resize', ()=>{ const s = document.getElementById('s-faceoff'); if(s && s.classList.contains('on')) requestAnimationFrame(()=>{ faceoffFitTitle(); }); });   // 모드 · 자리 전환은 CSS(컨테이너 쿼리)가 한다
