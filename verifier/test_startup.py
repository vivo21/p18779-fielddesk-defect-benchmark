from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from support import LiveServer, worktree_path


def test_ac2_real_uvicorn_serves_api_and_built_ui(tmp_path: Path):
    worktree = worktree_path()
    dist = worktree / "web" / "dist"
    if not (dist / "index.html").is_file():
        pytest.fail(f"构建产物缺失：{dist / 'index.html'}")
    with LiveServer(worktree, tmp_path / "startup.db", seed=True) as server:
        with httpx.Client(base_url=server.base_url, timeout=10) as http:
            health = http.get("/api/health")
            assert health.status_code == 200
            assert health.json() == {"status": "ok"}

            page = http.get("/")
            assert page.status_code == 200
            assert "text/html" in page.headers.get("content-type", "")
            assert "现场派单台" in page.text
            assert "assets/" in page.text

            orders = http.get("/api/work-orders", params={"page_size": 2})
            assert orders.status_code == 200
            payload = orders.json()
            assert len(payload["items"]) == 2
            assert payload["total"] == 24
