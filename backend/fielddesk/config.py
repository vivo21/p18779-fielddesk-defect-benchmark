"""应用路径与运行参数。"""

from __future__ import annotations

import os
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
BACKEND_DIR = PACKAGE_DIR.parent
REPO_ROOT = BACKEND_DIR.parent


def default_db_path() -> Path:
    configured = os.environ.get("FIELDDESK_DB_PATH")
    if configured:
        return Path(configured)
    return REPO_ROOT / "data" / "fielddesk.db"


def default_static_dir() -> Path:
    configured = os.environ.get("FIELDDESK_STATIC_DIR")
    if configured:
        return Path(configured)
    return REPO_ROOT / "web" / "dist"
