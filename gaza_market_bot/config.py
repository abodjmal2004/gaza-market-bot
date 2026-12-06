"""Configuration for Gaza Market Bot.

Every setting comes from an environment variable (optionally loaded from a
``.env`` file). Importing this module never aborts the process: required values
are checked with :meth:`Settings.validate`, which the application calls before
it starts polling.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Mapping, Optional

from dotenv import load_dotenv

load_dotenv()

DEFAULT_DB_PATH = "barter_hub.db"


@dataclass(frozen=True)
class Settings:
    """Immutable snapshot of the bot configuration."""

    bot_token: Optional[str] = None
    developer_id: Optional[str] = None
    archive_channel_id: Optional[str] = None
    db_path: str = DEFAULT_DB_PATH
    areas: tuple[str, ...] = field(
        default=("شمال غزة", "غزة", "الوسطى", "خانيونس", "رفح")
    )

    @property
    def archive_enabled(self) -> bool:
        """True when a channel for archiving published listings is configured."""
        return bool(self.archive_channel_id)

    def missing_required(self) -> list[str]:
        """Names of required environment variables that are not set."""
        missing = []
        if not self.bot_token:
            missing.append("BOT_TOKEN")
        if not self.developer_id:
            missing.append("DEVELOPER_ID")
        return missing

    def validate(self) -> None:
        """Abort with a friendly message when required variables are missing."""
        missing = self.missing_required()
        if missing:
            raise SystemExit(
                "❌ المتغيرات التالية غير مضبوطة في ملف البيئة .env: " + ", ".join(missing)
            )


def _clean(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    value = value.strip()
    return value or None


def load_settings(env: Optional[Mapping[str, str]] = None) -> Settings:
    """Build :class:`Settings` from ``env`` (defaults to ``os.environ``)."""
    env = os.environ if env is None else env
    return Settings(
        bot_token=_clean(env.get("BOT_TOKEN")),
        developer_id=_clean(env.get("DEVELOPER_ID")),
        archive_channel_id=_clean(env.get("ARCHIVE_CHANNEL_ID")),
        db_path=_clean(env.get("DB_PATH")) or DEFAULT_DB_PATH,
    )


settings = load_settings()
