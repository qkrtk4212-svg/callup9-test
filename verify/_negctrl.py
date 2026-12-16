# -*- coding: utf-8 -*-
"""_negctrl.py — 음성 대조(negative control)의 **단 하나의** 자리 (v215, QA 규칙 11)

[왜 생겼나] v215 파이프라인 감사에서 검출기 세 개가 사실상 죽어 있었다 —
  · play_feel F22    위반 조건이 산술적으로 성립 불가능했다(고를 때 3.0 m 안에서 고르고
                     위반에는 5.0 m 초과를 요구했다) → 영원히 통과.
  · hbp_probe        표본 0 에서 "ALL PASS" 를 찍었다 → 사구 임팩트가 통째로 사라져도 초록.
  · verify_v210      파일 중간에 exit 가 있어 뒤쪽 14개 검사의 실패를 삼켰고,
                     끝에서는 무조건 "all N checks passed" 를 찍었다 → 실패해도 종료코드 0.
  셋 다 **매번 통과했다.** 통과하는 검출기와 죽은 검출기는 출력이 같다.

[규칙 11] 새 검출기는 고치기 **전** 코드(또는 일부러 망가뜨린 상태)에서 반드시
  발화함을 증명해야 한다. 그 증명을 검증기 자신에게 붙인다:
  `<NAME>_NEGCTRL=<모드>` 로 켜면 검증기가 결함을 직접 만들고, 끝에서
  **그 검사가 실제로 FAIL 했는지 스스로 확인**한다.

[종료코드] 대조 모드에서는 **절대 0 을 내지 않는다.** 환경변수가 실수로 켜진 채
  게이트가 돌아도 초록으로 보이면 안 된다(그것이야말로 우리가 잡으려는 실패 양식이다).
     42  대조가 발화했다 — 검출기가 살아 있다(원하는 결과)
     43  대조가 죽었다   — 검출기가 눈이 멀었거나 대조 자체가 낡았다(고쳐야 한다)

[두 방식과 언제 어느 쪽인가]  verify/_retired/README.md '살리지 않은 것 하나' 참조.
  ⓐ **결함 재현** — 제품을 런타임에서 망가뜨려 검출기가 우는지 본다(verify_v191 방식).
     렌더 루프가 변조를 매 프레임 되돌리는 값에는 쓸 수 없다.
  ⓑ **측정기 자기점검** — 재현이 불가능하면, 측정이 살아 있는지를 매 실행 확인한다
     (verify_v186 방식: 캔버스 행을 단색으로 칠하고 100% 로 보고되는지 본다).
  재현이 가능하면 언제나 ⓐ 다. ⓑ 는 '왜 ⓐ 가 불가능한가' 를 주석에 적어야 쓸 수 있다.
"""
from __future__ import annotations

import os

FIRED = 42      # 대조가 발화했다(검출기 살아 있음)
DEAD = 43       # 대조가 죽었다(검출기 눈이 멀었음 / 대조가 낡았음)

_CUT = "/*NEGCTRL-CUT*/"


class Control:
    """한 검증기의 음성 대조 상태.

    사용:
        NEG = Control("FEEL", {"1": "F22 — 집어 들 수 없는 거리의 이음새 주입"})
        if NEG.is_("1"):
            NEG.expects("F22_ball_comes_by_itself")
            ...결함 주입...
        ...검증...
        if NEG.on:
            raise SystemExit(NEG.verdict(failed_labels))
    """

    def __init__(self, name: str, modes: dict[str, str] | None = None):
        self.name = name
        self.env = name + "_NEGCTRL"
        self.m = (os.environ.get(self.env) or "").strip()
        self.on = bool(self.m)
        self.modes = modes or {}
        self.expect: list[str] = []
        self.stale: list[str] = []          # 대조 자체가 낡았다(주입 지점이 사라졌다)
        if self.on:
            what = self.modes.get(self.m)
            if what is None:
                print(f"[{self.env}={self.m}] 정의되지 않은 모드다. 아는 모드: "
                      + (", ".join(sorted(self.modes)) or "(없음)"))
                self.stale.append(f"모드 {self.m} 가 정의되어 있지 않다")
            else:
                print(f"\n[{self.env}={self.m}] 음성 대조 — {what}")
                print(f"[{self.env}={self.m}] 이 모드에서는 아래 검사가 **반드시 FAIL** 이어야 한다.")

    # ── 모드 ──────────────────────────────────────────────────────────
    def is_(self, m) -> bool:
        return self.on and self.m == str(m)

    def expects(self, *labels: str) -> None:
        """이 모드에서 FAIL 로 찍혀야 하는 검사 이름(부분 문자열)."""
        for x in labels:
            if x not in self.expect:
                self.expect.append(x)

    # ── 정적 검증기용: 소스 텍스트에서 계약 문자열을 잘라낸다 ──────────
    def cut(self, text: str, *needles: str) -> str:
        """`needles` 를 텍스트에서 지운다.

        needle 이 **없으면 대조가 낡은 것**이다(제품이 정당하게 리팩터링됐거나
        검사가 사라졌다). 그때는 조용히 지나가지 않고 verdict 에서 DEAD 를 낸다 —
        통과하는 대조는 통과처럼 읽혀 더 나쁘다."""
        for n in needles:
            if n not in text:
                self.stale.append("잘라낼 계약 문자열이 소스에 없다: " + n[:60])
                continue
            text = text.replace(n, _CUT)
        return text

    def patch_reads(self, cuts: dict[str, list[str]]) -> None:
        """`Path.read_text` 를 감싸 **파일 이름별로** 계약 문자열을 잘라낸다.

        ⚠ 정적 검증기들은 같은 파일을 여러 번 **다시 읽는다**(verify_v210 은
          play_feel.py 를 네 번, 06-render.js 를 두 번 읽는다). 텍스트를 한 번만
          잘라내면 뒤쪽 검사는 원본을 보게 되고 — 정확히 그 뒤쪽 검사가 v215 에서
          실패를 삼키고 있던 구간이다 — 대조가 조용히 죽는다. 읽기 자체를 감싼다."""
        from pathlib import Path

        orig = Path.read_text
        hits: dict[str, int] = {n: 0 for ns in cuts.values() for n in ns}

        def patched(p, *a, **kw):
            t = orig(p, *a, **kw)
            for fname, needles in cuts.items():
                if p.name != fname:
                    continue
                for n in needles:
                    if n in t:
                        t = t.replace(n, _CUT)
                        hits[n] += 1
            return t

        Path.read_text = patched                      # type: ignore[assignment]
        self._cut_hits = hits
        self._cut_files = cuts
        for fname, needles in cuts.items():
            for n in needles:
                print(f"    잘라냄 · {fname} ← {n[:64]}")

    def _check_cuts(self) -> None:
        """잘라낸 적이 없는 needle 은 **대조가 낡은 것**이다(소스가 바뀌었거나 오타)."""
        for n, k in getattr(self, "_cut_hits", {}).items():
            if k == 0:
                self.stale.append("한 번도 잘라내지 못했다(소스에 없다): " + n[:60])

    def note(self, msg: str) -> None:
        if self.on:
            print(f"[{self.env}={self.m}] {msg}")

    # ── 판정 ──────────────────────────────────────────────────────────
    def verdict(self, failed_labels) -> int:
        """실제로 FAIL 로 찍힌 검사 이름들을 받아 대조의 생사를 판정한다."""
        self._check_cuts()
        got = [str(x) for x in (failed_labels or [])]
        print("\n" + "=" * 58)
        print(f"[{self.env}={self.m}] 음성 대조 판정")
        for s in self.stale:
            print("  ✖ 대조가 낡았다 — " + s)
        _has = lambda e, g: all(p in g for p in e.split("&&"))   # 'A&&B' — 같은 실패 줄(이름 — 사유)에 A · B 가 모두 있어야 발화
        missing = [e for e in self.expect
                   if not any(_has(e, g) for g in got)]
        # v244(2차 재검토 F5): 기대 밖 FAIL 도 보이게 — 종료코드는 그대로(결함 주입의 부작용일 수도 있다), 요약이 숨기지 않게만 한다
        for g in [g for g in got if not any(_has(e, g) for e in self.expect)][:10]:
            print("  ⚠ 기대 밖 실패 " + g[:160])
        for e in self.expect:
            hit = [g for g in got if _has(e, g)]
            print(("  ✔ 발화 " if hit else "  ✖ 침묵 ") + e
                  + (("  ← " + hit[0][:110]) if hit else ""))
        if not self.expect:
            print("  ✖ 이 모드가 기대하는 검사를 하나도 선언하지 않았다(expects 누락)")
        if self.stale or missing or not self.expect:
            print(f"\n{self.name}: ❌ 음성 대조가 죽었다 — 결함을 넣었는데 검출기가 울지 않았다.")
            print("   검출기를 고치기 전에는 이 검사의 PASS 를 믿을 수 없다(QA 규칙 11).")
            return DEAD
        print(f"\n{self.name}: ✅ 음성 대조 발화 — 결함을 넣으면 검출기가 실제로 운다.")
        print(f"   (기대한 {len(self.expect)}개 검사가 모두 FAIL 로 찍혔다. 종료코드 {FIRED})")
        return FIRED
