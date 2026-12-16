#!/usr/bin/env python3
"""verify_wiring.py — 검증 배선 자체의 정합성 검사 (v166)

왜 필요한가.
  v147 에서 `verify/audio_contract.py` 와 `tools/generate_audio.py` 를 삭제했는데
  `package.json` 의 `test:audio` 와 CONTRIBUTING.md 가 계속 그 파일을 가리켰다.
  `test` 는 `build && check && test:audio && test:rules && test:layout` 형태의
  **&& 체인**이라, test:audio 가 종료코드 2로 죽는 순간 뒤의 rules·layout 이
  통째로 실행되지 않았다. `test:all` 은 `npm run test` 로 시작하므로 매트릭스·소크·
  CSS·밸런스까지 전부 도달 불가였다. 즉 "매 업데이트마다 정합성 검증"은
  v147~v165 동안 **체인 3단계에서 침묵 중단**돼 있었다.
  같은 방식으로 `verify/audio_runtime.py` 는 v147 에 사라진 AudioCore API 를 계속
  호출해 ReferenceError 로 실패했고, Chromium 경로 폴백도 이 파일에만 없었다.

검사 항목.
  1) package.json scripts 가 참조하는 verify/·tools/ 파일이 실제로 존재하는가
  2) 각 스크립트가 실제로 실행 가능한가(파이썬 구문 파싱 — import 오타·구문 오류 조기 검출)
  3) verify/*.py 가 Chromium 을 쓰면서 경로 폴백을 갖췄는가(환경별 침묵 실패 방지)
  4) 상시 체인(test / test:all)에 필수 검증기가 빠져 있지 않은가
  5) CONTRIBUTING.md 가 존재하지 않는 npm 스크립트를 안내하고 있지 않은가
  6) visual_qa 프로파일이 실제 케이스 이름과 일치하는가

종료코드 0=정상, 1=배선 결함.
"""
from __future__ import annotations

# v201: Windows 콘솔은 cp949 라 ✅ 같은 문자에서 UnicodeEncodeError 를 낸다.
#   검증기가 전부 통과하고도 마지막 print 에서 죽어 실패처럼 보였다.
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

import ast, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FAIL: list[str] = []
WARN: list[str] = []

# ── 1) scripts 참조 파일 존재 ───────────────────────────────────────────
pj = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
scripts: dict[str, str] = pj.get("scripts", {})
# ⚠ v227 [감사]: 이 정규식은 `verify/_retired/…` 를 **보지 못했다**(`[\w\-.]+` 가 `/` 를 못 넘는다).
#   그래서 v215 에 은퇴시킨 test:v197~v209 는 파일이 사라져도 아무도 몰랐고, v227 에 v210~v213 을
#   같은 자리로 옮기면 그 넷도 존재 검사(1)·구문 검사(2)에서 빠질 참이었다. 한 단계만 허용한다.
ref_re = re.compile(r"(?:verify|tools)/(?:_retired/)?[\w\-.]+\.(?:py|mjs)")
referenced: set[str] = set()
for name, cmd in scripts.items():
    for rel in ref_re.findall(cmd):
        referenced.add(rel)
        if not (ROOT / rel).exists():
            FAIL.append(f"scripts.{name} 가 존재하지 않는 파일을 참조: {rel}")

# ── 2) 참조된 파이썬 스크립트 구문 파싱 ────────────────────────────────
for rel in sorted(referenced):
    p = ROOT / rel
    if p.suffix != ".py" or not p.exists():
        continue
    try:
        ast.parse(p.read_text(encoding="utf-8"))
    except SyntaxError as e:
        FAIL.append(f"{rel} 구문 오류 (line {e.lineno}): {e.msg}")

# ── 3) Chromium 경로 폴백 보유 ─────────────────────────────────────────
for p in sorted((ROOT / "verify").glob("*.py")):
    src = p.read_text(encoding="utf-8")
    if "chromium.launch" not in src and "CHROME" not in src:
        continue
    #  ⚠ v215: `pw-browsers` **문자열**을 요구하던 검사다. 그런데 v214 가 폴백을
    #    `verify/_chrome.py` 한 자리로 모았다(정본 find_chrome). 그 정본을 쓰는 파일에는
    #    문자열이 없으니, 올바르게 한 자리를 쓰는 파일이 오히려 결함으로 잡혔다
    #    (menu_layout.py 가 그랬다). 계약은 '폴백이 있다' 이지 '그 문자열이 있다' 가 아니다.
    #    정본을 import 하는 것도 폴백을 갖춘 것으로 본다.
    _has_own = "pw-browsers" in src
    _uses_canon = ("from _chrome import" in src) or ("import _chrome" in src)
    if not (_has_own or _uses_canon):
        FAIL.append(f"verify/{p.name}: Chromium 경로 폴백 없음 "
                    f"(CHROME_BIN 미설정 환경에서 침묵 실패). "
                    f"`from _chrome import find_chrome` 를 쓰거나 폴백을 직접 둘 것")

# ── 4) 상시 체인 필수 검증기 편입 ──────────────────────────────────────
def chain(name: str, seen: set[str] | None = None) -> set[str]:
    """npm run 체인을 재귀 전개해 실제로 도달하는 스크립트 집합을 만든다."""
    seen = seen or set()
    if name in seen or name not in scripts:
        return seen
    seen.add(name)
    for sub in re.findall(r"npm run ([\w:]+)", scripts[name]):
        chain(sub, seen)
    return seen

gate = chain("test")
release = chain("test:all")
# ⚠ v214 [파이프라인 점검]: 이 목록이 **v192 시절에 고정**돼 있었다. 그 뒤로 만든
#   핵심 검출기(play_feel·motion_contract·cell_coverage·sprite_registration·
#   panel_layout·hbp_probe)와 강제 프로브(scenario·catcher)는 하나도 요구되지 않았고,
#   그래서 scenario/catcher 는 스크립트로 **등록만 되고 체인에는 없는** 상태로 오래 있었다
#   (verify_v213/v214 의 "프로브가 npm 스크립트에 배선됐다" 검사는 scripts 사전만 봤다).
#   그리고 무엇보다 **납품본 자체를 검증하는 단계가 없었다** — test:merged.
REQUIRED_GATE = {"check", "test:rules", "test:layout", "test:vqa", "test:audio",
                 "test:merged",                      # 납품본이 실제로 굴러가는가
                 "test:v214",                        # 오늘의 계약
                 "test:feel", "test:motion", "test:cells", "test:sprite",
                 "test:panel", "test:hbp",
                 "test:scenario", "test:catcher",    # 표본 0 경로를 강제로 도는 프로브
                 "test:hero", "test:usercss",        # v223: 메뉴 상단 배경·유저 스테이터스 · 로비 스테이터스 규칙을 옮겨 적은 CSS 가 원본과 같은가
                 # v228 [사용자 지시 19차] "뜬공 다이빙 포구 이슈 해결할 것" · "게임시작의 경우 첨부한 이미지처럼 만들기 위하여 에셋팩을 전달하니 재구성할 것."
                 #   두 지시의 계약을 지키는 검증기를 **체인에** 요구한다 — scenario/catcher 가 '등록만 되고 체인에는 없던'(v214 위 주석)
                 #   모양을 되풀이하지 않게. test:dive = 다이빙 포구 간격(결정적 프로브).
                 # v229 [사용자 지시 20차] "게임 시작 전은 전달한 것을 토대로 화면 새로 구성." — 대전 준비 화면이 통째로 다시
                 #   짜여(.fo2-* → .fo3-*, assets/faceoff → assets/faceoff2) v228 의 계약(verify_v228.py)은 사라진 대상을 겨눈다.
                 #   그래서 test:v228 은 체인에서 빠지고 verify_v228.py 는 verify/_retired/ 로 내려간다(아래 RETIRED). 오늘의 계약은
                 #   test:v229(verify_v229.py — 7명 무리 · 얼굴 가림 없음 · 팀별 시선 방향 · 좌상단/우하단 닉네임)다.
                 # v230 [사용자 지시 21차] "네임택은 없애도 됨. … Pc용은 pc전용으로 개발. … 단 가운데 사선을 침범하면 안 됨" — 이름표 층이
                 #   사라지고 화면 모드가 셋(phone · pcs · pcw)이 되어 verify_v229 의 이름표 · 9:16 무대 전제가 사라진 대상을 겨눈다 → 은퇴(RETIRED).
                 #   오늘의 계약은 test:v230(verify_v230.py — 네임택 없음 · 원화 전체(보이는 몫) · 사선 띠 침범 없음 · PC 전용 모드 · 무리 · 시선).
                 # v231 [사용자 지시 22차] "전반적으로 포트레이트 크기를 훨씬 키워볼 것" — 크기를 키우려고 계약을 바꿨다(사선은 밝은 핵 ±6 · 가장자리 걸침 ≤ 25% ·
                 #   보이는 몫 ≥ 0.70 · 크기 하한 F17). verify_v230 의 ±9 · '원화 전체가 화면 안' 은 새 배치에서 운다 → 은퇴. 오늘의 계약은 test:v231(verify_v231.py).
                 # v232 [사용자 지시 23차] "변경. 이 테마로 바꿔보자." — 테마(레이어 스테이지 05)로 층 · 모드(phone · pcp · pcw — 상자 contain) · 사선 공식이 바뀌고
                 #   중/소를 0.80/0.66 으로 키우며 보이는 몫 하한 0.58(최악 조합 실측 0.598) · 불투명 합집합 규칙으로 바꿨다. verify_v231 의 보드 공식 · 빛줄기 다섯 장 · pcs 모드는
                 #   사라진 대상을 겨눈다 → 은퇴. 오늘의 계약은 test:v232(verify_v232.py — F1~F18 · F18 무리 모양).
                 # v233 [사용자 지시 24차] "같은 묶음 안에서 화면 크기가 커질 경우, 선수 무리는 블루팀은 좌측으로, 레드팀은 우측으로 끝단에 붙은 채로 커질 것"
                 #   + 편집기로 보낸 배치(사용자 크기 · 자리) — 팀 틀이 끝단에 붙고(사선 · VS 는 가운데 상자) 글자 판 · VS 아래 몸은 허용(얼굴은 그대로).
                 #   verify_v232 의 '틀 = 가운데 상자' · F5 글자 판 · F14 VS · F17 대 픽셀/비율은 사라진 계약을 겨눈다 → 은퇴. 오늘의 계약은 test:v233.
                 # v234 [사용자 지시 25차] 깃발 장면 전환(게임 시작 → 덮기 → 광고 카드 → 걷히며 대전 준비) · 광고 화면 카드 · 두 별(선발 · 지명타자) 맨 앞 = test:v234,
                 #   콜업 연출(건너뛰기 · 시중 게임식 단계) · 훈련 등급 게임 안 선택창 = test:v234c. verify_v233(대전 준비 계약)은 그대로 체인에 남는다.
                 # v237 [사용자 지시 28차] 첫 실행 로딩 — C9Load 우선순위 큐 · 오프닝 한 번 출발 · 로비 · 메뉴 미리 받기 · 덮개 아래 경기 그림 · 다시 받기 = test:v237.
                 # v236 [사용자 지시 27차] 대전 준비 첫 실행 끊김 — 빛줄기 띠 미리 자르기 · 덮인 동안 GPU 미리 쓰기 = test:v236.
                 # v235 [사용자 지시 26차] 대전 준비 등장('빡!') · VS → PLAY BALL · 흐르는 빛줄기 · 미리 받기(누름 → 깃발 지연 · 깜빡임) · 착지 섬광 묶음 = test:v235.
                 #   verify_v233 은 PLAY BALL 기준으로(F6 · F8 · F16), verify_v234 는 덮인 채 대전 준비 · 블루 불펜 겹(W1 · W12)으로 갱신해 체인에 남는다.
                 # v237 [d98] 공 소유권 — 공을 가져간 연출(삼진 · 도루)이 그 공을 혼자 쓰는가. 자연 플레이에서 여유가 15 ms 까지 붙는 경합이라
                 #   visual_qa 로는 못 본다(케이스 사이를 1초 넘게 쉰다) — 강제 프로브를 체인에 요구한다.
                 # v238 [사용자 지시 29차] 신규맵 통합(에셋팩 v1.0.0) — 월드 판 + 중앙 원본 + 상세층 · 레지스트리 배치식 · v237 과 같은 경기 좌표 ·
                 #   월드 cover 카메라 · 지금 맵만 받기 · 한 번에 전환 · 실패하면 기본 그림 = test:v238.
                 "test:dive", "test:v233", "test:v234", "test:v234c", "test:v235", "test:ballown", "test:v236", "test:v237", "test:v238",
                 # v239 [사용자 지시 30차] 티어 및 승점 운영 — 분기 시즌 · 80% 보전 · 강등 보호 구간 · 시작 승점 구간 등락폭 · 챌린저 자격 · 매칭 후보 검색 = test:v239.
                 "test:v239",
                 # v240 [사용자 지시 31차] 맵 원본 비율(눌린 4맵 펴기 · 경기 좌표 세로 보정 fy) · 축소 시 월드 끝까지 · 구장 전용 썸네일 · 우편함 배지 정렬 = test:v240.
                 "test:v240",
                 # v243 [사용자 지시 33차] 경기 화면 UI 인계 패키지 적용 — 실제 데이터만(엔진 기록 · 박스스코어 · 덱) · 반이닝 경계 · 결과 전 비공개 ·
                 #   세 화면(390×844 · 844×390 · 1280×800) 겹침/가림 · 회전 왕복 · 공수 교대 배율 고정(v198) = test:v243.
                 "test:v243"}
# ⚠ v227 [감사] 문서 드리프트 정정: 여기에는 'v182·v185~v195 12개(test:legacy)는 폐기된 계약을
#   주장해 실패하므로 게이트에서 분리했다' 고 적혀 있었다. **사실이 아니다.** v215 가 12개를
#   오늘의 계약(idleZoom()·cwMin 이상·wide 분기·v201 예약 해제)으로 다시 겨눴고, 그 뒤로
#   `npm test` 맨 끝에 `npm run test:legacy` 로 **게이트 안에서** 돌며 통과한다(gate226b 12/12).
#   검사 이름에 남은 220%·2.20·187%·'정확히 3줄' 은 옛 숫자일 뿐 단언은 현재 계약이다.
#   스크립트 존재는 계속 요구한다 — 묶음 이름이 사라지면 체인 끝의 12개가 소리 없이 빠진다.
REQUIRED_RELEASE = REQUIRED_GATE | {"test:matrix", "test:soak", "test:css",
                                    "test:sets", "test:balance", "test:vqa:full"}
if "test:legacy" not in scripts:
    FAIL.append("test:legacy 가 없다 — 게이트 끝의 상속 검증기 12개(v182·v185~v195)가 체인에서 빠진다")
for need in sorted(REQUIRED_GATE - gate):
    FAIL.append(f"상시 게이트(test)에 {need} 가 빠져 있다")
for need in sorted(REQUIRED_RELEASE - release):
    FAIL.append(f"릴리스 게이트(test:all)에 {need} 가 빠져 있다")
# ⚠ v227 [감사]: 은퇴본은 체인 **밖**에서만 손으로 돌린다. v210~v213 은 v214 가 누적 상위 집합이라
#   verify/_retired/ 로 내렸다(_retired/README.md v227 절). 은퇴본은 자기 등록 검사
#   ('v213 test registered' 등)가 옛 경로를 요구하므로 체인에 다시 걸리면 결정론적으로 실패하고,
#   `&&` 뒤의 검증기를 전부 막는다 — v147~v165 의 '체인 3단계 침묵 중단' 과 같은 모양이다.
for name in sorted(gate | release):
    if "verify/_retired/" in scripts.get(name, ""):
        FAIL.append(f"{name} 가 은퇴한 검증기를 게이트 체인에서 돌린다: {scripts[name]} — "
                    f"은퇴본은 체인 밖에서만 돌린다(verify/_retired/README.md)")
# ⚠ v229: 위 검사는 **경로**만 본다. 은퇴본을 verify/ 에 다시 복사해 두고 체인에 걸면(경로에 _retired 가 없다)
#   통과한다 — v228 이 그럴 수 있는 첫 사례다. v228 의 대전 준비 화면 계약(verify_v228.py)은 v229 가 화면을
#   통째로 새로 짜면서(.fo2-* 가 사라짐) 사라진 대상을 겨누게 됐고, v210~v213 처럼 verify/_retired/ 로 내렸다.
#   은퇴본은 **이름으로** 적어 둔다 — ① verify/_retired/ 에 있어야 하고(지워졌으면 '되돌리려면' 이 거짓이 된다)
#   ② verify/ 에 같은 이름이 남아 있으면 안 되며('한 계약은 한 자리') ③ 게이트·릴리스 체인의 어느 스크립트도
#   그 이름을 어떤 경로로든 돌리면 안 된다.
RETIRED = {f"verify_v{v}" for v in range(197, 214)} | {"verify_v228", "verify_v229", "verify_v230", "verify_v231", "verify_v232"}
for _rname in sorted(RETIRED):
    if not (ROOT / "verify" / "_retired" / f"{_rname}.py").is_file():
        FAIL.append(f"은퇴본 verify/_retired/{_rname}.py 가 없다 — 은퇴 목록(RETIRED)과 폴더가 어긋난다"
                    f"(옮기지 않았거나 지웠다; verify/_retired/README.md)")
    if (ROOT / "verify" / f"{_rname}.py").is_file():
        FAIL.append(f"verify/{_rname}.py 가 은퇴본인데 verify/ 에도 남아 있다 — 한 계약은 한 자리"
                    f"(verify/_retired/ 로 옮기고 여기서는 지울 것)")
    for name in sorted(gate | release):
        if re.search(rf"\b{_rname}\.py\b", scripts.get(name, "")):
            FAIL.append(f"{name} 가 은퇴한 {_rname}.py 를 게이트 체인에서 돌린다: {scripts[name]} — "
                        f"오늘의 계약은 verify_v233.py(test:v233)다")

# ── 4b) 릴리스 문서의 숫자가 검증기의 실제 항목 수와 맞는가 (v215) ──────
#   RELEASE_v2NN.json 의 checks 에 "332 / 332" 같은 숫자를 적어 납품 증거로 삼는데,
#   **그 숫자를 아무도 대조하지 않았다.** verify_v210 은 실제로 178개를 돌리는데
#   최신 문서 두 곳이 177 이라고 적고 있었다(파일 끝의 무조건 통과 출력 때문에
#   한 검사가 네 판 동안 조용히 실패하고 있었고, 그 숫자가 그대로 문서에 실렸다).
#   검증기가 계약을 하나 잃어도 문서는 줄어든 숫자를 받아 적는다 — 그러면
#   checks 블록으로는 체인이 온전히 돌았는지 판별할 수 없다.
import re as _re2
# ⚠ v227 [감사]: v210~v213 이 verify/_retired/ 로 내려가면서 RELEASE_v210~v213 은 아래 is_file
#   가드에 걸려 건너뛴다(은퇴본은 게이트에서 돌지 않으니 그 숫자를 대조할 이유도 없다).
#   v215+ 의 RELEASE 는 checks 가 비어 있고 verify_v215+.py 도 없다 — 그래서 이 검사의 살아 있는
#   표본은 **RELEASE_v214 ↔ verify_v214 한 쌍뿐**이다. 대조한 쌍이 0 이 되면 4b 는 아무것도
#   증명하지 않으면서 통과로 찍히므로, 표본 0 을 FAIL 로 적는다(표본 0 은 통과가 아니다).
_compared = 0
for _rel in sorted(ROOT.glob("RELEASE_v2*.json")):
    _m = _re2.search(r"RELEASE_v(\d+)\.json$", _rel.name)
    if not _m:
        continue
    _v = _m.group(1)
    _vf = ROOT / f"verify/verify_v{_v}.py"
    if not _vf.is_file():
        continue
    try:
        _doc = json.loads(_rel.read_text(encoding="utf-8"))
    except Exception:
        FAIL.append(f"{_rel.name} 을 읽을 수 없다")
        continue
    _claim = str((_doc.get("checks") or {}).get(f"verify_v{_v}", ""))
    _n = _re2.match(r"\s*(\d+)", _claim)
    if not _n:
        continue
    # ⚠ 정적 계수의 한계: 루프 안의 check( 는 한 줄이지만 여러 번 돈다
    #   (모든 verify_v2NN 에 그런 블록이 하나씩 있어 실제 실행 수가 정확히 1 더 많다).
    #   그래서 '문서 숫자 ≥ 정적 계수' 이고 그 차이가 작을 때만 통과시킨다.
    #   이 검사가 잡으려는 것은 **블록이 통째로 사라지는** 드리프트다.
    _src = _vf.read_text(encoding="utf-8")
    _static = len(_re2.findall(r"(?m)^\s*check\(", _src))
    _looped = len(_re2.findall(r"(?m)^\s+check\(", _src))   # 들여쓰기 = 루프/조건 안
    _claim_n = int(_n.group(1))
    _compared += 1
    if not (_static <= _claim_n <= _static + max(2, _looped * 3)):
        FAIL.append(f"{_rel.name} 의 checks 는 {_claim_n} 인데 "
                    f"verify_v{_v}.py 의 정적 계수는 {_static} 이다(루프 {_looped}) — "
                    f"검증기에서 계약 블록이 사라졌거나 문서가 낡았다")
if _compared == 0:
    FAIL.append("4b 릴리스 문서 대조 표본 0 — RELEASE_v2NN.json 의 checks 와 짝지을 "
                "verify/verify_v2NN.py 가 하나도 없다. 검사를 새 판에 맞춰 다시 겨누거나 지울 것")

# ── 5) 문서가 죽은 스크립트를 안내하는가 ───────────────────────────────
doc = ROOT / "CONTRIBUTING.md"
if doc.exists():
    text = doc.read_text(encoding="utf-8")
    for cited in set(re.findall(r"npm run ([\w:]+)", text)):
        if cited not in scripts:
            FAIL.append(f"CONTRIBUTING.md 가 존재하지 않는 스크립트를 안내: npm run {cited}")
    # 삭제 이력을 '설명'하는 문장은 부패가 아니다 — 안내와 구분한다.
    GONE = ("삭제", "제거", "폐기", "더 이상", "존재하지 않")
    for line in text.splitlines():
        if any(k in line for k in GONE):
            continue
        for rel in set(ref_re.findall(line)):
            if not (ROOT / rel).exists():
                FAIL.append(f"CONTRIBUTING.md 가 존재하지 않는 파일을 안내: {rel}")

# ── 6) visual_qa 프로파일 ↔ 케이스 이름 정합 ───────────────────────────
vq = (ROOT / "verify" / "visual_qa.py")
if vq.exists():
    src = vq.read_text(encoding="utf-8")
    names = set(re.findall(r'C\("([^"]+)"', src))
    m = re.search(r"PROFILES = \{(.*?)\n\}", src, re.S)
    if not m:
        FAIL.append("visual_qa.py: PROFILES 정의를 찾지 못했다")
    else:
        for prof, body in re.findall(r'"(\w+)":\s*\[(.*?)\]', m.group(1), re.S):
            want = set(re.findall(r'"([^"]+)"', body))
            missing = want - names
            if missing:
                FAIL.append(f"visual_qa PROFILES[{prof}] 에 존재하지 않는 케이스: {sorted(missing)}")
            elif len(want) < 10:
                WARN.append(f"visual_qa PROFILES[{prof}] 케이스 {len(want)}개 — 연출 경로 커버리지 부족 가능")

# ── 결과 ───────────────────────────────────────────────────────────────
print(f"참조 스크립트 {len(referenced)}개 · 게이트 체인 {len(gate)}단계 · 릴리스 체인 {len(release)}단계"
      f" · 릴리스 문서 대조 {_compared}쌍")
for w in WARN:
    print("⚠", w)
if FAIL:
    print(f"\n❌ 배선 결함 {len(FAIL)}건")
    for f in FAIL:
        print("  -", f)
    sys.exit(1)
print("✅ 검증 배선 정합 — 죽은 참조·체인 누락 없음")
