"""Shared fixtures: point the bot at a temporary SQLite database."""
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Importing the package must not require a real token; main() validates it.
os.environ.setdefault("BOT_TOKEN", "123456:TEST-TOKEN")
os.environ.setdefault("DEVELOPER_ID", "1")

from gaza_market_bot import db  # noqa: E402


@pytest.fixture()
def db_path(tmp_path, monkeypatch):
    """An initialised temporary database used by every helper by default."""
    path = str(tmp_path / "market.db")
    monkeypatch.setattr(db, "DB_PATH", path)
    assert db.init_db()
    return path
