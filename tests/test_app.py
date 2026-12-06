"""Smoke tests for the application module (no network, no Telegram)."""
import importlib
import inspect

from gaza_market_bot import __version__, app


def test_version_is_exposed():
    assert __version__


def test_main_menu_keyboard_has_the_four_sections():
    keyboard = app.main_menu_keyboard().inline_keyboard
    callbacks = [row[0].callback_data for row in keyboard]
    assert callbacks == ["browse_cats", "start_post", "my_listings", "admin_panel"]


def test_conversation_states_are_unique():
    states = [
        app.POST_CATEGORY, app.POST_AREA, app.POST_TITLE, app.POST_DESC,
        app.POST_TYPE, app.POST_PRICE_OR_EXCHANGE, app.POST_PHOTO, app.POST_CONFIRM,
        app.REPORT_REASON, app.BROADCAST_MSG, app.BROADCAST_CONFIRM,
        app.ADMIN_USER_SEARCH, app.ADMIN_CAT_NAME, app.ADMIN_EXPIRY_VAL,
    ]
    assert len(set(states)) == 14


def test_main_and_background_task_are_callable():
    assert inspect.iscoroutinefunction(app.auto_delete_task)
    assert inspect.iscoroutinefunction(app.post_init)
    assert callable(app.main)


def test_category_cache_is_invalidated(db_path):
    first = app.get_cached_categories()
    assert first
    # Cached: a direct database change is not visible yet ...
    app.db.add_category("قسم مؤقت", path=db_path)
    assert len(app.get_cached_categories()) == len(first)
    # ... until the cache is invalidated.
    app.invalidate_cache()
    assert len(app.get_cached_categories()) == len(first) + 1


def test_handlers_module_imports_cleanly():
    assert importlib.reload(app) is app
