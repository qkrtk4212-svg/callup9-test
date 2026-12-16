#!/usr/bin/env python3
"""Build and byte-verify the offline v209 handoff ZIP. No network access."""
from __future__ import annotations
import hashlib, json, re, shutil, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT.parent / "deliverables"
DEST.mkdir(parents=True, exist_ok=True)
QA = ROOT / "verify/character-camera-results"

def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

# v209 검증 산출물. 정적/런타임 검증기는 verify/*.py 가 각자 PASS/FAIL 을 판정하고,
# 여기서는 그 결과 파일이 실제로 PASS 상태인지 다시 확인한다.
cov = json.loads((QA / "cell-coverage.json").read_text(encoding="utf-8"))
assert cov.get("covered") == cov.get("total") == 277, cov.get("covered")
assert not cov.get("missing") and not cov.get("failed") and not cov.get("javascript_errors")
motion = json.loads((QA / "motion-contract.json").read_text(encoding="utf-8"))
assert not motion.get("javascript_errors"), motion.get("javascript_errors")
assert motion["speeds_mps"]["runner"]["p50"] <= 10, motion["speeds_mps"]["runner"]
assert motion["action_cel_dwell_ms"]["p10"] >= 33, motion["action_cel_dwell_ms"]

release = json.loads((ROOT / "RELEASE_v209.json").read_text(encoding="utf-8"))
release["standalone_sha256"] = sha256(ROOT / "callup-nine-merged.html")
(ROOT / "RELEASE_v209.json").write_text(json.dumps(release, ensure_ascii=False, indent=2) + chr(10), encoding="utf-8")

excluded = {"assets/game-sprites.png", "PACKAGE_CONTENTS.txt", "verify/character-camera-results/merged-game.png",
            # v209: 변경 전 렌더러 스냅샷은 작업용이다. 배포물에 같은 파일 두 벌을 넣지 않는다.
            "src/06-render.js.v208bak"}
redundant_qa_shots = {
    f"verify/character-camera-results/{stadium}-{view}.png"
    for stadium in ("empty", "town", "school", "pro", "retro", "dome", "paradise")
    for view in ("150", "minimum")
}
excluded.update(redundant_qa_shots)
# ⚠ v209: 이 프로젝트 트리 안에 다른 버전의 소스 트리가 들어오면 패키지가 두 배가 된다
#   (세션 폴더 이동 때 v197 원본 320개가 v198/v197/ 로 복사돼 실제로 그랬다).
#   버전 폴더와 도구 설정은 배포물이 아니다.
_SKIP_DIRS = {".claude", ".git", "node_modules", "__pycache__", "deliverables"}
_VERSION_DIR = re.compile(r"v\d+")          # v197 같은 버전 폴더가 섞여 들어오는 것을 막는다
files = sorted(
    p for p in ROOT.rglob("*")
    if p.is_file()
    and not (_SKIP_DIRS & set(p.parts))
    and not any(_VERSION_DIR.fullmatch(part) for part in p.relative_to(ROOT).parts[:-1])
    and p.relative_to(ROOT).as_posix() not in excluded
)
contents = ["CALLUP9 v209 — complete continuation source and standalone build", ""]
contents += [f"{p.relative_to(ROOT).as_posix()}\t{p.stat().st_size}\t{sha256(p)}" for p in files]
contents.append("PACKAGE_CONTENTS.txt\t(this generated index)")
(ROOT / "PACKAGE_CONTENTS.txt").write_text("\n".join(contents) + "\n", encoding="utf-8")
files.append(ROOT / "PACKAGE_CONTENTS.txt")

archive = DEST / "callup-nine-full-v209.zip"
with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    for path in sorted(files):
        rel = path.relative_to(ROOT).as_posix()
        zf.write(path, "callup-nine-v209/" + rel)

with zipfile.ZipFile(archive) as zf:
    assert zf.testzip() is None
    assert len(zf.infolist()) == len(files)
    for path in files:
        rel = "callup-nine-v209/" + path.relative_to(ROOT).as_posix()
        assert hashlib.sha256(zf.read(rel)).hexdigest() == sha256(path), rel

standalone = DEST / "callup-nine-v209.html"
shutil.copy2(ROOT / "callup-nine-merged.html", standalone)
delivery = {
    **release,
    "zip_entries": len(files),
    "outputs": [
        {"path": str(archive), "bytes": archive.stat().st_size, "sha256": sha256(archive)},
        {"path": str(standalone), "bytes": standalone.stat().st_size, "sha256": sha256(standalone)}
    ]
}
(DEST / "callup-nine-full-v209.delivery.json").write_text(
    json.dumps(delivery, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps(delivery, ensure_ascii=False, indent=2))
