#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""release_package.py — 납품물 증명 + 패키징 (버전 무관, v214)

[왜 생겼나] v214 파이프라인 점검에서 드러난 것 —
  ⓐ `tools/package_v197.py` … `package_v210.py` 로 **버전마다 복사본**이 쌓여 있었고,
     v211 이후로는 아무도 새로 만들지 않아 **패키징 단계가 사라졌다.**
  ⓑ 그 결과 RELEASE_v211~v214 에 `standalone_sha256` 이 없다 —
     **어떤 바이트를 납품했는지 아무 기록이 없다.**
  ⓒ 같은 내용을 파일마다 복사하는 방식이 검증기에서 이미 썩었다(v210~v213 이 조용히 깨졌다).
     그래서 버전 번호를 **인자가 아니라 game.html 에서 읽는** 한 벌짜리 도구로 만든다.

무엇을 하는가
  1. game.html 의 타이틀·뱃지에서 버전을 읽는다(단일 출처).
  2. 그 버전의 납품 문서 네 개가 모두 있는지 본다.
  3. callup-nine-merged.html 의 버전이 game.html 과 같은지 본다.
  4. RELEASE_v{N}.json 에 standalone 의 sha256 과 바이트 수를 써 넣는다.
  5. --zip 을 주면 v197 형식의 **전체 포함** zip 을 만들고 바이트 단위로 재검증한다.

⚠ 이 도구는 QA 를 대신하지 않는다. QA 는 `npm test` 가 한다.
  다만 **납품본이 그 QA 를 통과한 바로 그 바이트인지**를 여기서 고정한다.

사용:  python tools/release_package.py [--zip]
"""
from __future__ import annotations
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

import hashlib, json, re, shutil, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT.parent / "release"   # v219 [사용자 지시] deliverables → release(완성품 제출용)
MERGED = ROOT / "callup-nine-merged.html"
WANT_ZIP = "--zip" in sys.argv[1:]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def die(msg: str):
    print("  FAIL  " + msg)
    sys.exit(1)


# ── 1. 버전은 game.html 이 단일 출처다 ──────────────────────────────────
dev = (ROOT / "game.html").read_text(encoding="utf-8", errors="replace")
t = re.search(r"콜업나인 v(\d+)", dev)
b = re.search(r">v(\d+)</div>", dev)
if not (t and b):
    die("game.html 에서 버전을 읽지 못했다")
if t.group(1) != b.group(1):
    die(f"game.html 의 타이틀(v{t.group(1)})과 뱃지(v{b.group(1)})가 다르다")
V = t.group(1)
print(f"  버전 v{V} (game.html 에서 읽음)")

# ── 2. 납품 문서 ────────────────────────────────────────────────────────
docs = [f"RELEASE_v{V}.json", f"CHANGELOG_v{V}.md",
        f"CONTINUATION_v{V}.json", f"QA_REPORT_v{V}.md"]
missing = [d for d in docs if not (ROOT / d).is_file()]
if missing:
    die(f"납품 문서가 없다: {missing}")
print(f"  PASS  납품 문서 4종")

# ── 3. 납품본이 같은 버전인가 ───────────────────────────────────────────
if not MERGED.is_file():
    die("callup-nine-merged.html 이 없다 — merge.py 를 먼저 돌린다")
mg = MERGED.read_text(encoding="utf-8", errors="replace")
mt = re.search(r"콜업나인 v(\d+)", mg)
mb = re.search(r">v(\d+)</div>", mg)
if not (mt and mb) or mt.group(1) != V or mb.group(1) != V:
    die(f"납품본 버전이 다르다 — merged v{mt.group(1) if mt else '?'} vs dev v{V}. "
        f"merge.py 를 다시 돌린다")
print(f"  PASS  납품본 버전 일치")

# 인라인되지 않은 외부 참조가 남아 있으면 그것은 깨진 빌드다
left = re.findall(r'<script[^>]+src="([^"]+)"', mg) + \
       re.findall(r'<link[^>]+href="(styles/[^"]+)"', mg)
if left:
    die(f"납품본에 외부 참조가 남아 있다: {left[:4]} — merge.py 가 빠뜨렸다")
print(f"  PASS  외부 참조 없음(전부 인라인)")

# ── 4. 바이트 증명 ──────────────────────────────────────────────────────
rel_path = ROOT / f"RELEASE_v{V}.json"
release = json.loads(rel_path.read_text(encoding="utf-8"))
digest = sha256(MERGED)
release["standalone"] = MERGED.name
release["standalone_bytes"] = MERGED.stat().st_size
release["standalone_sha256"] = digest
rel_path.write_text(json.dumps(release, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(f"  PASS  RELEASE_v{V}.json 에 sha256 기록 — {digest[:16]}… "
      f"({MERGED.stat().st_size:,} bytes)")

# ── 4.5 단독본은 **언제나** 납품 폴더에 놓는다 ──────────────────────
#  [사용자 지시 2026-09-30] "향후 C:\\c9\\deliverables 에 놓을 것."
#  [왜 v198 에 남아 있었나] merge.py 는 빌드 산출물을 프로젝트 루트에 쓴다
#    (OUT = ROOT/callup-nine-merged.html). 납품 폴더 복사는 아래 zip 분기 안에만
#    있어서 `--zip` 없이 돌리면 도달하지 않았다 — 그래서 deliverables 에
#    v206~v213 은 있는데 v214 만 빠졌고, 전달도 빌드 경로에서 나갔다.
#  ⚠ 이 복사를 다시 zip 분기 안으로 넣지 말 것. 같은 일이 반복된다.
DEST.mkdir(parents=True, exist_ok=True)
_standalone = DEST / f"callup-nine-v{V}.html"
shutil.copy2(MERGED, _standalone)
print(f"  단독본   {_standalone}  ({_standalone.stat().st_size:,} bytes)")

# ── 4.6 맵 폴더는 단독본 **옆에** 놓는다 (v238) ─────────────────────
#  신규맵(에셋팩 v1.0.0)은 문서 안에 넣지 않는다 — 단독본은 같은 폴더의 maps/<버전>/ 를 상대 주소로 읽는다.
#  그래서 HTML 만 옮기면 기본 그림(문서 안)으로 떨어진다. 납품 폴더에도 같은 자리에 둔다.
#  내용이 같은 파일은 다시 쓰지 않는다(크기 + sha256).
MAPS = ROOT / "maps"
if MAPS.is_dir():
    n_copy = n_same = total = 0
    for src in sorted(p for p in MAPS.rglob("*") if p.is_file()):
        dst = DEST / "maps" / src.relative_to(MAPS)
        total += src.stat().st_size
        if dst.is_file() and dst.stat().st_size == src.stat().st_size and sha256(dst) == sha256(src):
            n_same += 1
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        n_copy += 1
    mans = sorted(MAPS.glob("*/manifest.json"))
    release["maps"] = {"folder": "maps/", "files": n_copy + n_same, "bytes": total,
                       "manifests": {m.parent.name: sha256(m) for m in mans},
                       "note": "단독본과 같은 폴더에 둔다(상대 주소). 없으면 문서 안 기본 그림으로 경기한다."}
    rel_path.write_text(json.dumps(release, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"  맵 폴더  {DEST / 'maps'}  ({n_copy + n_same} 파일 · {total:,} bytes · 새로 쓴 것 {n_copy})")

if not WANT_ZIP:
    print("\n  (--zip 을 주면 전체 포함 패키지를 만든다)")
    print("release_package: OK")
    sys.exit(0)

# ── 5. 전체 포함 zip ────────────────────────────────────────────────────
DEST.mkdir(parents=True, exist_ok=True)
excluded = {"assets/game-sprites.png", "PACKAGE_CONTENTS.txt",
            "verify/character-camera-results/merged-game.png",
            "src/06-render.js.v208bak"}
excluded |= {f"verify/character-camera-results/{st}-{vw}.png"
             for st in ("empty", "town", "school", "pro", "retro", "dome", "paradise")
             for vw in ("150", "minimum")}
SKIP_DIRS = {".claude", ".git", "node_modules", "__pycache__", "deliverables", "release", "maps"}   # maps: tools/build_maps.py 가 에셋팩에서 다시 만든다 · 납품 폴더에는 4.6 이 따로 놓는다
VERSION_DIR = re.compile(r"v\d+")
files = sorted(
    p for p in ROOT.rglob("*")
    if p.is_file()
    and not (SKIP_DIRS & set(p.parts))
    and not any(VERSION_DIR.fullmatch(part) for part in p.relative_to(ROOT).parts[:-1])
    and p.relative_to(ROOT).as_posix() not in excluded
)
contents = [f"CALLUP9 v{V} — complete continuation source and standalone build", ""]
contents += [f"{p.relative_to(ROOT).as_posix()}\t{p.stat().st_size}\t{sha256(p)}" for p in files]
contents.append("PACKAGE_CONTENTS.txt\t(this generated index)")
(ROOT / "PACKAGE_CONTENTS.txt").write_text("\n".join(contents) + "\n", encoding="utf-8")
files.append(ROOT / "PACKAGE_CONTENTS.txt")

archive = DEST / f"callup-nine-full-v{V}.zip"
with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    for path in sorted(files):
        zf.write(path, f"callup-nine-v{V}/" + path.relative_to(ROOT).as_posix())
with zipfile.ZipFile(archive) as zf:
    assert zf.testzip() is None
    assert len(zf.infolist()) == len(files)
    for path in files:
        rel = f"callup-nine-v{V}/" + path.relative_to(ROOT).as_posix()
        assert hashlib.sha256(zf.read(rel)).hexdigest() == sha256(path), rel
print(f"  PASS  zip 바이트 재검증 — {len(files)} 항목")

standalone = _standalone          # 위 4.5 에서 이미 복사했다
delivery = {**release, "zip_entries": len(files),
            "outputs": [
                {"path": str(archive), "bytes": archive.stat().st_size, "sha256": sha256(archive)},
                {"path": str(standalone), "bytes": standalone.stat().st_size,
                 "sha256": sha256(standalone)}]}
(DEST / f"callup-nine-full-v{V}.delivery.json").write_text(
    json.dumps(delivery, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\n  zip      {archive}  ({archive.stat().st_size:,} bytes)")
print(f"  단독본   {standalone}  ({standalone.stat().st_size:,} bytes)")
print("release_package: OK")
