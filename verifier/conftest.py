from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

WORKTREE = Path(
    os.environ.get("FIELDDESK_WORKTREE", str(Path(__file__).resolve().parents[1]))
).resolve()
BACKEND = WORKTREE / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

os.environ["FIELDDESK_SEED"] = "0"
os.environ["FIELDDESK_DB_PATH"] = str(
    Path(tempfile.gettempdir()) / f"fielddesk-verifier-import-{os.getpid()}.db"
)

from fielddesk.main import create_app  # noqa: E402


@pytest.fixture
def client(tmp_path: Path):
    app = create_app(
        f"sqlite:///{(tmp_path / 'verifier.db').as_posix()}",
        seed=False,
        static_dir=tmp_path / "dist",
    )
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def seeded_client(tmp_path: Path):
    app = create_app(
        f"sqlite:///{(tmp_path / 'verifier-seeded.db').as_posix()}",
        seed=True,
        static_dir=tmp_path / "dist",
    )
    with TestClient(app) as test_client:
        yield test_client
