"""SQLite data access layer.

The bot keeps everything in one local SQLite file. All helpers accept an
optional ``path`` argument so tests can point them at a temporary database.
"""
from __future__ import annotations

import logging
import sqlite3
from datetime import datetime, timedelta
from typing import Any, Optional

from .config import settings

logger = logging.getLogger(__name__)

#: Database file used when no explicit path is passed.
DB_PATH = settings.db_path

DEFAULT_CATEGORIES = (
    ("مواد غذائية", "food"),
    ("أدوات منزلية", "home"),
    ("ملابس وأحذية", "clothes"),
    ("أدوية ومستلزمات طبية", "medical"),
    ("منظفات", "cleaners"),
)

DEFAULT_EXPIRY_DAYS = 7

_SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS telegramUsers (
        telegramUserId TEXT PRIMARY KEY,
        fullName TEXT,
        username TEXT,
        role TEXT DEFAULT 'user',
        isBanned INTEGER DEFAULT 0,
        createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        slug TEXT UNIQUE,
        isActive INTEGER DEFAULT 1,
        createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS listings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        categoryId INTEGER,
        telegramUserId TEXT,
        userFullName TEXT,
        username TEXT,
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        exchangeFor TEXT,
        dealType TEXT DEFAULT 'barter',
        price TEXT,
        area TEXT,
        photoFileId TEXT,
        status TEXT DEFAULT 'active',
        createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS reports (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        listingId INTEGER,
        reporterId TEXT,
        reason TEXT,
        status TEXT DEFAULT 'pending',
        createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS botSettings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        `key` TEXT UNIQUE,
        value TEXT
    )
    """,
)


def connect(path: Optional[str] = None) -> sqlite3.Connection:
    """Open a connection whose rows behave like dictionaries."""
    conn = sqlite3.connect(path or DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(path: Optional[str] = None) -> bool:
    """Create the schema, the default settings row and the default categories.

    Safe to call on every start: existing data is never touched.
    """
    conn = None
    try:
        conn = connect(path)
        for statement in _SCHEMA:
            conn.execute(statement)
        conn.execute(
            "INSERT OR IGNORE INTO botSettings (`key`, value) VALUES ('expiry_days', ?)",
            (str(DEFAULT_EXPIRY_DAYS),),
        )
        count = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO categories (name, slug, isActive) VALUES (?, ?, 1)",
                DEFAULT_CATEGORIES,
            )
        conn.commit()
        logger.info("تم تهيئة قاعدة البيانات المحلية SQLite بنجاح.")
        return True
    except sqlite3.Error as exc:
        logger.error("Init DB Error: %s", exc)
        return False
    finally:
        if conn is not None:
            conn.close()


def db_query(
    sql: str,
    params: tuple = (),
    fetch: str = "all",
    commit: bool = False,
    path: Optional[str] = None,
):
    """Run ``sql`` and return ``(rows, lastrowid)``.

    ``fetch`` is ``"all"``, ``"one"`` or anything else for "do not read rows".
    Errors are logged and reported as ``(None, None)`` so handlers can keep
    running instead of crashing the whole bot.
    """
    conn = None
    try:
        conn = connect(path)
        cursor = conn.execute(sql, params)
        result: Any = None
        if fetch == "all":
            result = [dict(row) for row in cursor.fetchall()]
        elif fetch == "one":
            row = cursor.fetchone()
            result = dict(row) if row else None
        if commit:
            conn.commit()
        return result, cursor.lastrowid
    except sqlite3.Error as exc:
        logger.error("DB Error: %s | SQL: %s", exc, sql)
        return None, None
    finally:
        if conn is not None:
            conn.close()


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
def get_setting(key: str, default: Optional[str] = None, path: Optional[str] = None) -> Optional[str]:
    row, _ = db_query(
        "SELECT value FROM botSettings WHERE `key` = ?", (key,), fetch="one", path=path
    )
    return row["value"] if row else default


def set_setting(key: str, value: str, path: Optional[str] = None) -> bool:
    _, _ = db_query(
        "UPDATE botSettings SET value = ? WHERE `key` = ?", (str(value), key), commit=True, path=path
    )
    return True


def get_expiry_days(path: Optional[str] = None) -> int:
    """How many days an active listing is kept before auto-deletion."""
    raw = get_setting("expiry_days", str(DEFAULT_EXPIRY_DAYS), path=path)
    try:
        return max(0, int(raw))
    except (TypeError, ValueError):
        return DEFAULT_EXPIRY_DAYS


def set_expiry_days(days: int, path: Optional[str] = None) -> bool:
    return set_setting("expiry_days", str(int(days)), path=path)


def expire_old_listings(days: Optional[int] = None, path: Optional[str] = None) -> Optional[int]:
    """Mark listings older than ``days`` as deleted; returns rows affected."""
    if days is None:
        days = get_expiry_days(path=path)
    limit = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    _, _ = db_query(
        "UPDATE listings SET status = 'deleted' WHERE status = 'active' AND createdAt < ?",
        (limit,),
        commit=True,
        path=path,
    )
    rows, _ = db_query(
        "SELECT COUNT(*) AS c FROM listings WHERE status = 'deleted'", fetch="one", path=path
    )
    return rows["c"] if rows else None


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------
def upsert_user(
    telegram_user_id: str,
    full_name: Optional[str],
    username: Optional[str],
    path: Optional[str] = None,
) -> bool:
    db_query(
        """
        INSERT INTO telegramUsers (telegramUserId, fullName, username, role)
        VALUES (?, ?, ?, 'user')
        ON CONFLICT(telegramUserId) DO UPDATE SET fullName=?, username=?
        """,
        (telegram_user_id, full_name, username, full_name, username),
        commit=True,
        path=path,
    )
    return True


def get_user(telegram_user_id: str, path: Optional[str] = None) -> Optional[dict]:
    row, _ = db_query(
        "SELECT * FROM telegramUsers WHERE telegramUserId = ?",
        (telegram_user_id,),
        fetch="one",
        path=path,
    )
    return row


def get_user_role(telegram_user_id: str, path: Optional[str] = None) -> Optional[str]:
    row = get_user(telegram_user_id, path=path)
    return row["role"] if row else None


def is_admin(telegram_user_id: str, developer_id: Optional[str], path: Optional[str] = None) -> bool:
    """The configured developer is always an admin; otherwise the role decides."""
    if developer_id and str(telegram_user_id) == str(developer_id):
        return True
    return get_user_role(str(telegram_user_id), path=path) in ("admin", "developer")


def set_banned(telegram_user_id: str, banned: bool = True, path: Optional[str] = None) -> bool:
    db_query(
        "UPDATE telegramUsers SET isBanned = ? WHERE telegramUserId = ?",
        (1 if banned else 0, str(telegram_user_id)),
        commit=True,
        path=path,
    )
    return True


def all_user_ids(path: Optional[str] = None) -> list[str]:
    rows, _ = db_query("SELECT telegramUserId FROM telegramUsers", path=path)
    return [row["telegramUserId"] for row in rows or []]


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------
def list_categories(active_only: bool = False, path: Optional[str] = None) -> list[dict]:
    sql = "SELECT * FROM categories"
    if active_only:
        sql += " WHERE isActive = 1"
    sql += " ORDER BY id DESC"
    rows, _ = db_query(sql, path=path)
    return rows or []


def add_category(name: str, path: Optional[str] = None) -> Optional[int]:
    _, last_id = db_query(
        "INSERT INTO categories (name, slug, isActive) VALUES (?, ?, 1)",
        (name, name.strip().lower()),
        commit=True,
        path=path,
    )
    return last_id


def toggle_category(category_id: Any, path: Optional[str] = None) -> bool:
    db_query(
        "UPDATE categories SET isActive = 1 - isActive WHERE id = ?",
        (category_id,),
        commit=True,
        path=path,
    )
    return True


def delete_category(category_id: Any, path: Optional[str] = None) -> bool:
    db_query("DELETE FROM categories WHERE id = ?", (category_id,), commit=True, path=path)
    return True


# ---------------------------------------------------------------------------
# Listings
# ---------------------------------------------------------------------------
def add_listing(
    category_id: Any,
    telegram_user_id: str,
    full_name: Optional[str],
    username: Optional[str],
    title: str,
    description: str,
    exchange_for: Optional[str],
    deal_type: str,
    price: Optional[str],
    area: Optional[str],
    photo_file_id: Optional[str],
    path: Optional[str] = None,
) -> Optional[int]:
    _, listing_id = db_query(
        """
        INSERT INTO listings (categoryId, telegramUserId, userFullName, username, title,
                              description, exchangeFor, dealType, price, area, photoFileId, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active')
        """,
        (
            category_id,
            str(telegram_user_id),
            full_name,
            username,
            title,
            description,
            exchange_for,
            deal_type,
            price,
            area,
            photo_file_id,
        ),
        commit=True,
        path=path,
    )
    return listing_id


def get_listing(listing_id: Any, path: Optional[str] = None) -> Optional[dict]:
    row, _ = db_query("SELECT * FROM listings WHERE id = ?", (listing_id,), fetch="one", path=path)
    return row


def get_active_listings(category_id: Any = None, path: Optional[str] = None) -> list[dict]:
    if category_id is None:
        rows, _ = db_query(
            "SELECT * FROM listings WHERE status = 'active' ORDER BY id DESC", path=path
        )
    else:
        rows, _ = db_query(
            "SELECT * FROM listings WHERE categoryId = ? AND status = 'active' ORDER BY id DESC",
            (category_id,),
            path=path,
        )
    return rows or []


def get_active_listings_page(category_id=None, page=0, page_size=5, path=None):
    """Return (listings, total) for one page of active listings."""
    page = max(0, page)
    page_size = max(1, page_size)
    where = "status = 'active'"
    params = []
    if category_id is not None:
        where = "categoryId = ? AND " + where
        params.append(category_id)
    count_row, _ = db_query(
        f"SELECT COUNT(*) AS total FROM listings WHERE {where}",
        tuple(params),
        fetch="one",
        path=path,
    )
    total = int(count_row["total"]) if count_row else 0
    rows, _ = db_query(
        f"SELECT * FROM listings WHERE {where} ORDER BY id DESC LIMIT ? OFFSET ?",
        (*params, page_size, page * page_size),
        path=path,
    )
    return rows or [], total


def get_user_listings(telegram_user_id: str, path: Optional[str] = None) -> list[dict]:
    rows, _ = db_query(
        "SELECT * FROM listings WHERE telegramUserId = ? AND status = 'active' ORDER BY id DESC",
        (str(telegram_user_id),),
        path=path,
    )
    return rows or []


def delete_listing(listing_id: Any, path: Optional[str] = None) -> bool:
    db_query(
        "UPDATE listings SET status = 'deleted' WHERE id = ?", (listing_id,), commit=True, path=path
    )
    return True


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------
def add_report(listing_id: Any, reporter_id: str, reason: str, path: Optional[str] = None) -> Optional[int]:
    _, report_id = db_query(
        "INSERT INTO reports (listingId, reporterId, reason) VALUES (?, ?, ?)",
        (listing_id, str(reporter_id), reason),
        commit=True,
        path=path,
    )
    return report_id


def pending_reports(limit: int = 10, path: Optional[str] = None) -> list[dict]:
    rows, _ = db_query(
        """
        SELECT r.*, l.title FROM reports r
        LEFT JOIN listings l ON r.listingId = l.id
        WHERE r.status = 'pending' ORDER BY r.id DESC LIMIT ?
        """,
        (limit,),
        path=path,
    )
    return rows or []


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------
def _count(sql: str, path: Optional[str]) -> int:
    row, _ = db_query(sql, fetch="one", path=path)
    return int(row["c"]) if row else 0


def get_stats(path: Optional[str] = None) -> dict:
    return {
        "users": _count("SELECT COUNT(*) AS c FROM telegramUsers", path),
        "listings": _count("SELECT COUNT(*) AS c FROM listings WHERE status='active'", path),
        "reports": _count("SELECT COUNT(*) AS c FROM reports WHERE status='pending'", path),
    }
