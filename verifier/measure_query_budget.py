#!/usr/bin/env python3
"""独立测量 GET /api/work-orders 实际执行的 SQL 语句数。"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import event

VERIFIER_DIR = Path(__file__).resolve().parent
if str(VERIFIER_DIR) not in sys.path:
    sys.path.insert(0, str(VERIFIER_DIR))

from support import create_order  # noqa: E402


def git_commit(path: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(path), "rev-parse", "HEAD"],
        text=True,
        capture_output=True,
    )
    return result.stdout.strip() if result.returncode == 0 else "unknown"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worktree", required=True)
    parser.add_argument("--orders", type=int, default=50)
    args = parser.parse_args()

    worktree = Path(args.worktree).resolve()
    backend = worktree / "backend"
    if str(backend) not in sys.path:
        sys.path.insert(0, str(backend))
    os.environ["FIELDDESK_WORKTREE"] = str(worktree)
    os.environ["FIELDDESK_SEED"] = "0"
    os.environ["FIELDDESK_DB_PATH"] = str(
        Path(tempfile.gettempdir()) / f"fielddesk-budget-import-{os.getpid()}.db"
    )

    from fielddesk.main import create_app  # noqa: E402

    app = create_app(
        f"sqlite:///{(Path(tempfile.gettempdir()) / f'fielddesk-budget-{os.getpid()}.db').as_posix()}",
        seed=True,
        static_dir=worktree / "web" / "dist",
    )
    with TestClient(app) as client:
        token = "预算测量专用"
        for index in range(args.orders):
            create_order(
                client,
                f"{token} 第{index + 1:02d}条",
                assignee_id=(index % 6) + 1,
            )

        statements: list[str] = []

        def before_cursor_execute(
            conn, cursor, statement, parameters, context, executemany
        ):
            statements.append(statement)

        engine = app.state.engine
        event.listen(engine, "before_cursor_execute", before_cursor_execute)
        try:
            response = client.get(
                "/api/work-orders", params={"search": token, "page_size": args.orders}
            )
            count = len(statements)
        finally:
            event.remove(engine, "before_cursor_execute", before_cursor_execute)
        assert response.status_code == 200, response.text
        payload = response.json()
        result = {
            "worktree": str(worktree),
            "commit": git_commit(worktree),
            "orders_requested": args.orders,
            "items_returned": len(payload["items"]),
            "unique_assignees": len({item["assignee_id"] for item in payload["items"]}),
            "sql_statements": count,
            "budget": 5,
            "within_budget": count <= 5,
            "summary_total": payload["summary"]["total"],
        }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
