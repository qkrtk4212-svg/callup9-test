#!/usr/bin/env python3
"""Build and byte-verify the offline v197 handoff ZIP. No network access."""
from __future__ import annotations
import hashlib, json, shutil, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT.parents[1]
DEST = WORKSPACE / "deliverables"
DEST.mkdir(parents=True, exist_ok=True)
QA = ROOT / "verify/character-camera-results"

def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

results = {
    name: json.loads((QA / name).read_text(encoding="utf-8"))
    for name in ("integration-results.json", "release-results.json", "final-smoke.json")
}
expected = {"integration-results.json": 316, "release-results.json": 30, "final-smoke.json": 10}
for name, count in expected.items():
    data = results[name]
    assert data.get("passed") == count, (name, data.get("passed"))
    assert data.get("failed") == 0 and not data.get("errors"), name

release = {
    "schema": "callup9.release/1",
    "version": "v197",
    "package_version": "1.9.7",
    "status": "READY_FOR_CONTINUED_DEVELOPMENT",
    "archive": "callup-nine-full-v197.zip",
    "standalone": "callup-nine-merged.html",
    "browser_checks": {"passed": 356, "failed": 0},
    "frame_ids": 277,
    "runtime_textures": 12,
    "stadiums": 7,
    "viewports": 5,
    "network_requests_during_qa": 0,
    "image_generation_requests": 0,
    "physical_device_tested": False,
    "full_legacy_npm_test_completed": False,
    "handoff": "AGENT_HANDOFF.md",
    "continuation_state": "CONTINUATION_v197.json",
    "standalone_sha256": sha256(ROOT / "callup-nine-merged.html")
}
(ROOT / "RELEASE_v197.json").write_text(json.dumps(release, ensure_ascii=False, indent=2), encoding="utf-8")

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
contents = ["CALLUP9 v197 — complete continuation source and standalone build", ""]
contents += [f"{p.relative_to(ROOT).as_posix()}\t{p.stat().st_size}\t{sha256(p)}" for p in files]
contents.append("PACKAGE_CONTENTS.txt\t(this generated index)")
(ROOT / "PACKAGE_CONTENTS.txt").write_text("\n".join(contents) + "\n", encoding="utf-8")
files.append(ROOT / "PACKAGE_CONTENTS.txt")

archive = DEST / "callup-nine-full-v197.zip"
with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    for path in sorted(files):
        rel = path.relative_to(ROOT).as_posix()
        zf.write(path, "callup-nine-v197/" + rel)

with zipfile.ZipFile(archive) as zf:
    assert zf.testzip() is None
    assert len(zf.infolist()) == len(files)
    for path in files:
        rel = "callup-nine-v197/" + path.relative_to(ROOT).as_posix()
        assert hashlib.sha256(zf.read(rel)).hexdigest() == sha256(path), rel

standalone = DEST / "callup-nine-v197.html"
shutil.copy2(ROOT / "callup-nine-merged.html", standalone)
delivery = {
    **release,
    "zip_entries": len(files),
    "outputs": [
        {"path": str(archive), "bytes": archive.stat().st_size, "sha256": sha256(archive)},
        {"path": str(standalone), "bytes": standalone.stat().st_size, "sha256": sha256(standalone)}
    ]
}
(DEST / "callup-nine-full-v197.delivery.json").write_text(
    json.dumps(delivery, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps(delivery, ensure_ascii=False, indent=2))
