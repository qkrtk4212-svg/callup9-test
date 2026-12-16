#!/usr/bin/env python3
"""Build and byte-verify the offline v198 handoff ZIP. No network access."""
from __future__ import annotations
import hashlib, json, shutil, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT.parent / "deliverables"
DEST.mkdir(parents=True, exist_ok=True)
QA = ROOT / "verify/character-camera-results"

def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

# v198 검증 산출물. 정적/런타임 검증기는 verify/*.py 가 각자 PASS/FAIL 을 판정하고,
# 여기서는 그 결과 파일이 실제로 PASS 상태인지 다시 확인한다.
cov = json.loads((QA / "cell-coverage.json").read_text(encoding="utf-8"))
assert cov.get("covered") == cov.get("total") == 277, cov.get("covered")
assert not cov.get("missing") and not cov.get("failed") and not cov.get("javascript_errors")
motion = json.loads((QA / "motion-contract.json").read_text(encoding="utf-8"))
assert not motion.get("javascript_errors"), motion.get("javascript_errors")
assert motion["speeds_mps"]["runner"]["p50"] <= 10, motion["speeds_mps"]["runner"]
assert motion["action_cel_dwell_ms"]["p10"] >= 33, motion["action_cel_dwell_ms"]

release = json.loads((ROOT / "RELEASE_v198.json").read_text(encoding="utf-8"))
release["standalone_sha256"] = sha256(ROOT / "callup-nine-merged.html")
(ROOT / "RELEASE_v198.json").write_text(json.dumps(release, ensure_ascii=False, indent=2) + chr(10), encoding="utf-8")

excluded = {"assets/game-sprites.png", "PACKAGE_CONTENTS.txt", "verify/character-camera-results/merged-game.png"}
redundant_qa_shots = {
    f"verify/character-camera-results/{stadium}-{view}.png"
    for stadium in ("empty", "town", "school", "pro", "retro", "dome", "paradise")
    for view in ("150", "minimum")
}
excluded.update(redundant_qa_shots)
files = sorted(
    p for p in ROOT.rglob("*")
    if p.is_file()
    and "__pycache__" not in p.parts
    and p.relative_to(ROOT).as_posix() not in excluded
)
contents = ["CALLUP9 v198 — complete continuation source and standalone build", ""]
contents += [f"{p.relative_to(ROOT).as_posix()}\t{p.stat().st_size}\t{sha256(p)}" for p in files]
contents.append("PACKAGE_CONTENTS.txt\t(this generated index)")
(ROOT / "PACKAGE_CONTENTS.txt").write_text("\n".join(contents) + "\n", encoding="utf-8")
files.append(ROOT / "PACKAGE_CONTENTS.txt")

archive = DEST / "callup-nine-full-v198.zip"
with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    for path in sorted(files):
        rel = path.relative_to(ROOT).as_posix()
        zf.write(path, "callup-nine-v198/" + rel)

with zipfile.ZipFile(archive) as zf:
    assert zf.testzip() is None
    assert len(zf.infolist()) == len(files)
    for path in files:
        rel = "callup-nine-v198/" + path.relative_to(ROOT).as_posix()
        assert hashlib.sha256(zf.read(rel)).hexdigest() == sha256(path), rel

standalone = DEST / "callup-nine-v198.html"
shutil.copy2(ROOT / "callup-nine-merged.html", standalone)
delivery = {
    **release,
    "zip_entries": len(files),
    "outputs": [
        {"path": str(archive), "bytes": archive.stat().st_size, "sha256": sha256(archive)},
        {"path": str(standalone), "bytes": standalone.stat().st_size, "sha256": sha256(standalone)}
    ]
}
(DEST / "callup-nine-full-v198.delivery.json").write_text(
    json.dumps(delivery, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps(delivery, ensure_ascii=False, indent=2))
