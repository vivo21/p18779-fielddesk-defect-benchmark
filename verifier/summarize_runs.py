#!/usr/bin/env python3
"""把多份 run.py 结果 JSON 汇总成审查矩阵。"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", help="run.py 生成的 JSON 文件")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    rows = []
    for raw in args.inputs:
        path = Path(raw).resolve()
        data = json.loads(path.read_text(encoding="utf-8"))
        checks = data.get("checks", {})
        backend = checks.get("public_backend", {})
        frontend = checks.get("public_frontend", {})
        build = checks.get("web_build", {})
        verifier = checks.get("verifier", {})
        frontend_match = re.search(
            r"Tests\s+(\d+) passed", frontend.get("stdout", "")
        )
        rows.append(
            {
                "branch": data.get("branch"),
                "commit": data.get("commit"),
                "source": path.name,
                "public_backend_passed": backend.get("summary", {}).get("passed"),
                "public_backend_failed": backend.get("summary", {}).get("failed"),
                "public_frontend_passed": (
                    int(frontend_match.group(1)) if frontend_match else None
                ),
                "public_frontend_exit_code": frontend.get("exit_code"),
                "build_exit_code": build.get("exit_code"),
                "verifier_passed": verifier.get("summary", {}).get("passed"),
                "verifier_failed": verifier.get("summary", {}).get("failed"),
                "failed_tests": verifier.get("summary", {}).get("failed_tests", []),
                "pass": data.get("pass"),
                "duration_s": data.get("duration_s"),
            }
        )
    output = Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(
            {"generated_at": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(), "runs": rows},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
