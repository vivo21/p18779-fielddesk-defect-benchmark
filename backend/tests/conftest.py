from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fielddesk.main import create_app  # noqa: E402


@pytest.fixture
def client(tmp_path: Path):
    app = create_app(
        f"sqlite:///{(tmp_path / 'public.db').as_posix()}",
        seed=False,
        static_dir=tmp_path / "dist",
    )
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def seeded_client(tmp_path: Path):
    app = create_app(
        f"sqlite:///{(tmp_path / 'seeded.db').as_posix()}",
        seed=True,
        static_dir=tmp_path / "dist",
    )
    with TestClient(app) as test_client:
        yield test_client
