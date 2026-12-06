"""Tests for the environment-driven settings."""
import pytest

from gaza_market_bot.config import DEFAULT_DB_PATH, Settings, load_settings


def test_empty_environment_has_no_token_and_default_db():
    settings = load_settings({})
    assert settings.bot_token is None
    assert settings.developer_id is None
    assert settings.archive_channel_id is None
    assert settings.db_path == DEFAULT_DB_PATH


def test_environment_values_are_stripped():
    settings = load_settings(
        {"BOT_TOKEN": "  123:abc  ", "DEVELOPER_ID": "42", "DB_PATH": " /tmp/market.db "}
    )
    assert settings.bot_token == "123:abc"
    assert settings.developer_id == "42"
    assert settings.db_path == "/tmp/market.db"


def test_blank_values_are_treated_as_missing():
    settings = load_settings({"BOT_TOKEN": "   ", "DEVELOPER_ID": ""})
    assert settings.missing_required() == ["BOT_TOKEN", "DEVELOPER_ID"]


def test_validate_exits_when_required_values_are_missing():
    with pytest.raises(SystemExit) as excinfo:
        Settings().validate()
    assert "BOT_TOKEN" in str(excinfo.value)
    assert "DEVELOPER_ID" in str(excinfo.value)


def test_validate_passes_when_configured():
    Settings(bot_token="t", developer_id="1").validate()


def test_archive_channel_is_optional():
    assert Settings(bot_token="t", developer_id="1").archive_enabled is False
    assert Settings(bot_token="t", developer_id="1", archive_channel_id="-100123").archive_enabled is True


def test_default_areas_cover_the_gaza_strip():
    areas = Settings().areas
    assert len(areas) == 5
    assert "رفح" in areas and "غزة" in areas
