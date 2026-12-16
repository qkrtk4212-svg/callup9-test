#!/usr/bin/env python3
"""Generate docs/JS_INDEX.md from current classic-script sources."""
from __future__ import annotations
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [*sorted((ROOT / "src").glob("*.js")), ROOT / "api.js"]
FUNC_PATTERNS = [
    re.compile(r"\b(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\("),
    re.compile(r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\([^;\n]*?\)\s*=>"),
    re.compile(r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?[A-Za-z_$][\w$]*\s*=>"),
]
GLOBAL = re.compile(r"^(?:const|let|var|class)\s+([A-Za-z_$][\w$]*)\b|^(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(")

rows = []
globals_by_file = {}
counts = {}
for path in FILES:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    file_rows = []
    globals_ = []
    for no, line in enumerate(lines, 1):
        for pattern in FUNC_PATTERNS:
            for m in pattern.finditer(line):
                file_rows.append((m.group(1), path.name, no))
        if line and not line[0].isspace():
            m = GLOBAL.match(line)
            if m:
                globals_.append((m.group(1) or m.group(2), no))
    # stable de-duplication of same symbol on same line
    file_rows = list(dict.fromkeys(file_rows))
    rows.extend(file_rows)
    globals_by_file[path.name] = list(dict.fromkeys(globals_))
    counts[path.name] = len(file_rows)

rows.sort(key=lambda r: (r[0].lower(), r[1], r[2]))
lines = [
    "# JS 함수·전역 심볼 인덱스 — v146",
    "",
    "`src/*.js`와 `api.js`는 ES module이 아닌 클래식 스크립트입니다. 이 문서는 현재 소스에서",
    "자동 생성되며, 함수와 최상위 전역 심볼의 파일·줄 위치를 빠르게 찾기 위한 보조 인덱스입니다.",
    "",
    f"- 이름 있는 함수/화살표 함수 위치 **{len(rows)}건**",
    f"- 대상 파일 **{len(FILES)}개**",
    "- 재생성: `python3 tools/generate_js_index.py`",
    "",
    "## 파일별 함수 위치 수",
    "",
    "| 파일 | 수 |",
    "|---|---:|",
]
for path in FILES:
    lines.append(f"| `{path.name}` | {counts[path.name]} |")
lines += ["", "## 최상위 전역 심볼", ""]
for path in FILES:
    lines += [f"### `{path.name}`", "", "| 심볼 | 줄 |", "|---|---:|"]
    if globals_by_file[path.name]:
        for name, no in globals_by_file[path.name]:
            lines.append(f"| `{name}` | {no} |")
    else:
        lines.append("| — | — |")
    lines.append("")
lines += ["## 함수 → 위치", "", "| 함수 | 파일 | 줄 |", "|---|---|---:|"]
for name, file, no in rows:
    lines.append(f"| `{name}` | `{file}` | {no} |")
lines.append("")
(ROOT / "docs" / "JS_INDEX.md").write_text("\n".join(lines), encoding="utf-8")
print(f"wrote docs/JS_INDEX.md: {len(rows)} function locations")
