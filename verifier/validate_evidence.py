#!/usr/bin/env python3
"""核对分支 SHA、验收矩阵、截图清单、查询预算与依赖清单的一致性。"""

from __future__ import annotations

import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "workspace": (10, 23),
    "solution-ref": (33, 0),
    "alt-ref": (33, 0),
    "evade-1": (31, 2),
    "evade-2": (32, 1),
    "evade-3": (31, 2),
    "evade-4": (32, 1),
    "evade-5": (32, 1),
    "evade-6": (32, 1),
    "evade-7": (32, 1),
    "evade-8": (32, 1),
}


def git_rev(repo: Path, branch: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", f"{branch}^{{commit}}"],
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"无法解析分支 {branch}：{result.stderr.strip()}")
    return result.stdout.strip()


def png_dimensions(path: Path) -> tuple[int, int]:
    with path.open("rb") as handle:
        header = handle.read(24)
    assert header[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", header[16:24])
    return int(width), int(height)


def main() -> int:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    branches = {}
    for branch in EXPECTED:
        sha = git_rev(ROOT, branch)
        assert sha in readme, f"README 未写当前 SHA：{branch} {sha}"
        branches[branch] = sha

    matrix = json.loads(
        (ROOT / "evidence" / "branch-matrix.json").read_text(encoding="utf-8")
    )
    matrix_by_branch = {row["branch"]: row for row in matrix["runs"]}
    for branch, (passed, failed) in EXPECTED.items():
        row = matrix_by_branch[branch]
        assert row["commit"] == branches[branch], f"{branch} 矩阵 commit 过期"
        assert row["verifier_passed"] == passed, f"{branch} passed 不一致"
        assert row["verifier_failed"] == failed, f"{branch} failed 不一致"
        assert row["public_backend_passed"] == 9
        assert row["public_frontend_passed"] == 6
        assert row["build_exit_code"] == 0

    manifest = json.loads(
        (ROOT / "evidence" / "screenshots" / "manifest.json").read_text(
            encoding="utf-8"
        )
    )
    assert manifest["commit"] == branches["solution-ref"]
    assert manifest["screenshot_count"] == 8
    hashes = []
    for entry in manifest["screenshots"]:
        target = ROOT / "evidence" / "screenshots" / entry["file"]
        assert target.is_file()
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        assert digest == entry["sha256"], entry["file"]
        hashes.append(digest)
        width, height = png_dimensions(target)
        assert (width, height) == (entry["image"]["width"], entry["image"]["height"])
    assert len(hashes) == len(set(hashes)) == 8

    for name, total in (("python_packages.json", 29), ("node_packages.json", 184)):
        raw = (ROOT / "third_party" / name).read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), f"{name} 仍有 BOM"
        data = json.loads(raw.decode("utf-8"))
        assert data["total"] == total == len(data["packages"])

    budget = json.loads(
        (ROOT / "evidence" / "query-budget.json").read_text(encoding="utf-8")
    )
    measured = {row["branch"]: row["sql_statements"] for row in budget["results"]}
    assert measured == {
        "workspace": 8,
        "solution-ref": 3,
        "alt-ref": 4,
        "evade-4": 8,
    }
    assert budget["orders_requested"] == 50

    for branch in branches:
        assert (ROOT / "evidence" / "runs" / f"{branch}.json").is_file()

    summary = {
        "branches": branches,
        "matrix": "11 branches consistent",
        "screenshots": 8,
        "unique_sha256": 8,
        "query_budget": measured,
        "third_party_counts": {"python": 29, "node": 184},
        "utf8_no_bom": True,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
