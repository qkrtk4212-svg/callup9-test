#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""로비 유저 스테이터스(header.lb-top)의 CSS 를 메뉴 화면용으로 **옮겨 적는다** → styles/36-v223-userstatus.css

[사용자 지시 2026-10-13] "메뉴들 상단에 메인 상단부에 있는 유저 스테이터스를 넣을 것."
  메뉴 5화면(굿즈샵·도감·덱·기록실·카드뽑기)의 상단 배경(.mh) 안에 로비와 **같은** 스테이터스를 둔다.
  그런데 그 모양을 만드는 규칙은 전부 `#s-lobby …` 로 묶여 6개 파일에 흩어져 있다(미디어쿼리·!important 포함).
  손으로 베끼면 한 줄만 놓쳐도 두 화면의 모양이 갈린다 → 원본 규칙을 **기계로** 찾아 범위만 바꿔 다시 적는다.

무엇을 옮기나
  · game.html 이 링크한 스타일시트를 링크 순서대로 읽는다(이 도구의 산출물은 뺀다).
  · 셀렉터에 `#s-lobby` 와 스테이터스 클래스(HUD)가 함께 있는 것만. 로비의 다른 부품(.lb-main · .lb-ev …)이 섞인 셀렉터는 버린다.
  · 태그만 쓴 로비 규칙(`#s-lobby button` · `#s-lobby img` · `#s-lobby *`)도 스테이터스 안까지 닿는다 → `… :where(.lb-top.us-top) button` 으로
    스테이터스 안에만 옮긴다(:where 는 특이도 0 — 원본과 같은 id 1 + 태그 1).
  · `#s-lobby` → `:is(#s-shop,#s-col,#s-deck,#s-records,#s-gacha)`. :is() 의 특이도는 인자 중 가장 높은 것(id 하나) = 원본과 같다 —
    옮긴 규칙끼리의 승부도, 범위 없는 규칙(.tier-* 등)과의 승부도 로비와 똑같이 난다.
  · @media / @supports / @container 는 그대로 감싼다. @keyframes · @font-face 는 건드리지 않는다(이름으로 공유된다).
  · 선언은 글자 그대로.

메뉴 상단 배경 안에서의 **자리**(여백·겹침 순서)는 손으로 쓴 styles/35-v223.css ⑤ 가 `.us-top` 한 클래스 더 높은 특이도로 덮는다.
모양이 로비와 같은지는 verify/menu_hero.py U2(계산된 스타일 대조)가 지킨다 — 로비 규칙을 고쳤으면 이 도구를 다시 돌린다:

    python tools/gen_userstatus_css.py            # 다시 생성
    python tools/gen_userstatus_css.py --check    # 산출물이 원본과 어긋났으면 종료코드 1 (게이트 test:usercss)
    python tools/gen_userstatus_css.py --selftest # 음성 대조: 원본을 메모리에서만 바꿔 --check 가 우는지(42 발화 / 43 침묵)
"""
from __future__ import annotations
import io
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "styles" / "36-v223-userstatus.css"
SCOPE_FROM = "#s-lobby"
SCOPE_TO = ":is(#s-shop,#s-col,#s-deck,#s-records,#s-gacha)"
#  스테이터스를 이루는 클래스(game.html header.lb-top 과 LB.render 가 만드는 것 전부)
HUD = ("top", "avwrap", "av", "prof", "nm", "tier", "tier-ic", "tier-rk", "title", "xpw", "xp", "res", "chip", "cl", "tixt", "plus")
LB_TOKEN = re.compile(r"\.lb-([a-z0-9]+(?:-[a-z0-9]+)*)")
BLOCK_AT = ("@media", "@supports", "@container", "@layer")


def strip_comments(css: str) -> str:
    """주석을 같은 길이의 공백으로(줄바꿈은 유지) — 오프셋·줄 번호가 원본과 맞는다."""
    out, i, n = [], 0, len(css)
    while i < n:
        c = css[i]
        if c in "\"'":
            j = i + 1
            while j < n and css[j] != c:
                j += 2 if css[j] == "\\" else 1
            out.append(css[i:j + 1]); i = j + 1
        elif css.startswith("/*", i):
            j = css.find("*/", i + 2); j = n if j < 0 else j + 2
            out.append("".join(ch if ch == "\n" else " " for ch in css[i:j])); i = j
        else:
            out.append(c); i += 1
    return "".join(out)


def match_brace(s: str, i: int) -> int:
    """s[i] == '{' 의 짝 '}' 위치."""
    depth, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in "\"'":
            j = i + 1
            while j < n and s[j] != c:
                j += 2 if s[j] == "\\" else 1
            i = j
        elif c == "{": depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0: return i
        i += 1
    raise ValueError("짝이 없는 '{'")


def split_top(s: str, sep: str = ",") -> list[str]:
    """괄호·대괄호·문자열 밖의 sep 로만 자른다."""
    out, depth, cur, i, n = [], 0, [], 0, len(s)
    while i < n:
        c = s[i]
        if c in "\"'":
            j = i + 1
            while j < n and s[j] != c:
                j += 2 if s[j] == "\\" else 1
            cur.append(s[i:j + 1]); i = j + 1; continue
        if c in "([": depth += 1
        elif c in ")]": depth -= 1
        if c == sep and depth == 0: out.append("".join(cur)); cur = []
        else: cur.append(c)
        i += 1
    out.append("".join(cur))
    return [x.strip() for x in out if x.strip()]


def walk(s: str, start: int, end: int, chain: tuple, sink: list, base_line) -> None:
    """s[start:end] 의 규칙을 훑는다. sink 에 (chain, 줄, 셀렉터들, 선언 본문)."""
    i = start
    while i < end:
        while i < end and s[i] in " \t\r\n;": i += 1
        if i >= end: break
        j = i
        while j < end and s[j] not in "{;":
            if s[j] in "\"'":
                k = j + 1
                while k < end and s[k] != s[j]:
                    k += 2 if s[k] == "\\" else 1
                j = k
            j += 1
        if j >= end: break
        prelude = s[i:j].strip()
        if s[j] == ";": i = j + 1; continue           # @import · @charset
        close = match_brace(s, j)
        if prelude.startswith("@"):
            if prelude.lower().startswith(BLOCK_AT): walk(s, j + 1, close, chain + (prelude,), sink, base_line)
            # @keyframes · @font-face · @property … 는 통째로 건너뛴다
        else:
            body = s[j + 1:close]
            if "{" in body: raise ValueError(f"중첩 규칙은 다루지 않는다: {prelude[:60]}")
            sink.append((chain, base_line(i), split_top(prelude), body.strip()))
        i = close + 1


GENERIC = re.compile(r"^" + re.escape(SCOPE_FROM) + r"\s+(\*|[A-Za-z][\w-]*)$")


def hud_selector(sel: str) -> str | None:
    """옮길 셀렉터면 범위를 바꾼 것을, 아니면 None."""
    if SCOPE_FROM not in sel: return None
    g = GENERIC.match(sel)
    if g:   # `#s-lobby button` · `#s-lobby img` · `#s-lobby *` — 클래스 없이 태그만으로 스테이터스 안까지 닿는 규칙.
            # 스테이터스 안으로만 좁히되 :where() 로 감싸 특이도(id 1 + 태그 1)는 원본 그대로 둔다 — 클래스 하나를 보태면 `.lb-plus` 의 글자 크기를 `font:inherit` 가 이겨 버린다.
        return f"{SCOPE_TO} :where(.lb-top.us-top) {g.group(1)}"
    toks = LB_TOKEN.findall(sel)
    if not toks or any(t not in HUD for t in toks): return None      # 스테이터스 클래스가 없거나, 로비의 다른 부품이 섞였다
    if re.search(re.escape(SCOPE_FROM) + r"[\[.:]", sel): return None  # #s-lobby[data-…] · #s-lobby.x — 로비 뿌리의 상태에 묶인 규칙(메뉴에는 그 상태가 없다)
    return sel.replace(SCOPE_FROM, SCOPE_TO)


def sheets() -> list[Path]:
    html = (ROOT / "game.html").read_text(encoding="utf-8")
    hrefs = re.findall(r'<link[^>]+href="(styles/[^"]+\.css)"', html)
    return [ROOT / h for h in hrefs if (ROOT / h).resolve() != OUT.resolve()]


def generate(mutate=None) -> tuple[str, dict]:
    """mutate(path, raw) → raw: 읽은 원본을 메모리에서만 바꿔 본다(--selftest 의 음성 대조용 — 파일은 건드리지 않는다)."""
    parts, stat = [], {"rules": 0, "selectors": 0, "dropped": [], "files": {}, "urls": 0}
    for path in sheets():
        raw = path.read_text(encoding="utf-8")
        if mutate: raw = mutate(path, raw)
        s = strip_comments(raw)
        sink: list = []
        walk(s, 0, len(s), (), sink, lambda off, s=s: s.count("\n", 0, off) + 1)
        for chain, line, sels, body in sink:
            keep = []
            for sel in sels:
                moved = hud_selector(sel)
                if moved: keep.append(moved)
                elif SCOPE_FROM in sel and any(t in HUD for t in LB_TOKEN.findall(sel)): stat["dropped"].append(f"{path.name}:{line} {sel}")
            if not keep or not body: continue
            stat["rules"] += 1; stat["selectors"] += len(keep); stat["files"][path.name] = stat["files"].get(path.name, 0) + 1
            stat["urls"] += body.count("url(")
            rule = f"/* ← {path.name}:{line} */\n" + ",\n".join(keep) + "{ " + re.sub(r"\s+", " ", body) + " }"
            for at in reversed(chain): rule = at + "{\n" + rule + "\n}"
            parts.append(rule)
    head = ("/* ═══ 자동 생성 — tools/gen_userstatus_css.py. 손으로 고치지 않는다 ═══\n"
            "   로비 유저 스테이터스(header.lb-top)의 규칙을 메뉴 5화면 범위로 옮겨 적은 것.\n"
            "   [사용자 지시 2026-10-13] \"메뉴들 상단에 메인 상단부에 있는 유저 스테이터스를 넣을 것.\"\n"
            f"   범위: {SCOPE_FROM} → {SCOPE_TO} (특이도 동일). 원본 위치는 규칙마다 주석으로.\n"
            "   로비 쪽 규칙을 고쳤으면 이 도구를 다시 돌린다(게이트의 --check 가 어긋남을 잡는다).\n"
            "   메뉴 상단 배경 안에서의 자리(여백·겹침)는 styles/35-v223.css ⑤. */\n")
    return head + "\n".join(parts) + "\n", stat


def selftest() -> int:
    """음성 대조 — 로비 쪽 규칙이 바뀌면 --check 가 정말 우는가. 원본을 **메모리에서만** 세 가지로 바꿔 본다(파일 불변).
       42 = 셋 다 산출물과 어긋남으로 잡힌다(발화) · 43 = 하나라도 못 잡는다(침묵)."""
    cur = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
    base, _ = generate()
    if cur != base: print("❌ 대조 전에 본 검사부터 실패한다(산출물이 낡았다) — 대조는 본 실행이 초록일 때만 뜻이 있다"); return 1
    cases = {
        "스테이터스 클래스 규칙의 값이 바뀜": lambda p, raw: raw.replace("#s-lobby .lb-chip{", "#s-lobby .lb-chip{outline:1px solid red;", 1) if p.name == "02-main.css" else raw,
        "태그만 쓴 로비 규칙이 바뀜": lambda p, raw: raw.replace("#s-lobby button{font:inherit;cursor:pointer", "#s-lobby button{font:inherit;cursor:help", 1) if p.name == "02-main.css" else raw,
        "새 규칙이 뒤 파일에 더해짐": lambda p, raw: (raw + "\n@media(max-width:340px){#s-lobby .lb-plus{width:26px}}\n") if p.name == "26-v217-lobby.css" else raw,
    }
    silent = []
    for name, mut in cases.items():
        drift, _ = generate(mut)
        fired = drift != cur
        print(("  ✔ 발화 " if fired else "  ✘ 침묵 ") + name)
        if not fired: silent.append(name)
    print("USERCSS: " + ("✅ 음성 대조 발화 — 원본이 바뀌면 --check 가 운다." if not silent else f"❌ 음성 대조 침묵 {silent}"))
    return 43 if silent else 42


def main() -> int:
    if "--selftest" in sys.argv: return selftest()
    text, stat = generate()
    if "--check" in sys.argv:
        cur = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
        if cur != text:
            print(f"❌ {OUT.name} 이 원본 규칙과 어긋났다 — python tools/gen_userstatus_css.py 로 다시 생성한다"); return 1
        print(f"✅ {OUT.name} 최신 — 규칙 {stat['rules']} · 셀렉터 {stat['selectors']}"); return 0
    io.open(OUT, "w", encoding="utf-8", newline="\n").write(text)
    print(f"wrote {OUT.relative_to(ROOT)}: 규칙 {stat['rules']} · 셀렉터 {stat['selectors']} · {len(text):,} B · url() {stat['urls']}")
    for k, v in stat["files"].items(): print(f"   {k}: {v}")
    if stat["dropped"]:
        print(f"   버린 셀렉터 {len(stat['dropped'])}개(로비 뿌리 상태에 묶였거나 다른 부품이 섞임):")
        for d in stat["dropped"]: print("     " + d[:200])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
