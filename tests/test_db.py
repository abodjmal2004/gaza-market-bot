"""Database helper tests running against a temporary SQLite file."""
from gaza_market_bot import db


def _tables(path):
    rows, _ = db.db_query("SELECT name FROM sqlite_master WHERE type='table'", path=path)
    return {row["name"] for row in rows}


def test_init_db_creates_schema_defaults_and_is_idempotent(db_path):
    assert {"telegramUsers", "categories", "listings", "reports", "botSettings"} <= _tables(db_path)
    assert len(db.list_categories(path=db_path)) == len(db.DEFAULT_CATEGORIES)
    assert db.get_expiry_days(path=db_path) == db.DEFAULT_EXPIRY_DAYS

    # Running it again must not duplicate the default categories.
    assert db.init_db(db_path)
    assert len(db.list_categories(path=db_path)) == len(db.DEFAULT_CATEGORIES)


def test_db_query_returns_rows_and_last_insert_id(db_path):
    _, listing_id = db.db_query(
        "INSERT INTO listings (categoryId, title, description) VALUES (?, ?, ?)",
        (1, "t", "d"),
        commit=True,
        path=db_path,
    )
    assert listing_id == 1
    rows, _ = db.db_query("SELECT title FROM listings", path=db_path)
    assert rows == [{"title": "t"}]
    one, _ = db.db_query("SELECT title FROM listings WHERE id = ?", (listing_id,), fetch="one", path=db_path)
    assert one == {"title": "t"}
    none, _ = db.db_query("SELECT title FROM listings WHERE id = 99", fetch="one", path=db_path)
    assert none is None


def test_db_query_reports_errors_instead_of_raising(db_path):
    rows, last_id = db.db_query("SELECT * FROM missing_table", path=db_path)
    assert rows is None and last_id is None


def test_settings_roundtrip_and_expiry(db_path):
    assert db.get_setting("missing", "fallback", path=db_path) == "fallback"
    db.set_expiry_days(3, path=db_path)
    assert db.get_setting("expiry_days", path=db_path) == "3"
    assert db.get_expiry_days(path=db_path) == 3
    db.set_setting("expiry_days", "not-a-number", path=db_path)
    assert db.get_expiry_days(path=db_path) == db.DEFAULT_EXPIRY_DAYS


def test_expire_old_listings_only_touches_old_active_rows(db_path):
    old_id = db.add_listing(1, "10", "Old", None, "old", "d", "x", "barter", "p", "غزة", None, path=db_path)
    new_id = db.add_listing(1, "11", "New", None, "new", "d", "x", "barter", "p", "غزة", None, path=db_path)
    db.db_query(
        "UPDATE listings SET createdAt = '2000-01-01 00:00:00' WHERE id = ?",
        (old_id,),
        commit=True,
        path=db_path,
    )
    db.expire_old_listings(7, path=db_path)
    active = [item["id"] for item in db.get_active_listings(path=db_path)]
    assert active == [new_id]


def test_users_and_admin_roles(db_path):
    db.upsert_user("10", "Ahmed", "ahmed", path=db_path)
    db.upsert_user("10", "Ahmed Updated", "ahmed2", path=db_path)
    user = db.get_user("10", path=db_path)
    assert user["fullName"] == "Ahmed Updated"
    assert user["username"] == "ahmed2"
    assert user["role"] == "user"
    assert db.is_admin("10", "999", path=db_path) is False
    assert db.is_admin("999", "999", path=db_path) is True

    db.db_query("UPDATE telegramUsers SET role = 'admin' WHERE telegramUserId = '10'", commit=True, path=db_path)
    assert db.is_admin("10", "999", path=db_path) is True

    db.set_banned("10", path=db_path)
    assert db.get_user("10", path=db_path)["isBanned"] == 1
    assert db.all_user_ids(path=db_path) == ["10"]


def test_listing_lifecycle(db_path):
    listing_id = db.add_listing(
        1, "10", "Ahmed", "ahmed", "Rice", "1kg", "Sugar", "barter", "مقايضة", "غزة", "file-id", path=db_path
    )
    assert listing_id
    item = db.get_listing(listing_id, path=db_path)
    assert item["title"] == "Rice"
    assert item["photoFileId"] == "file-id"
    assert [x["id"] for x in db.get_active_listings(1, path=db_path)] == [listing_id]
    assert db.get_active_listings(2, path=db_path) == []
    assert [x["id"] for x in db.get_user_listings("10", path=db_path)] == [listing_id]

    db.delete_listing(listing_id, path=db_path)
    assert db.get_active_listings(path=db_path) == []
    assert db.get_listing(listing_id, path=db_path)["status"] == "deleted"


def test_categories_crud_and_stats(db_path):
    new_id = db.add_category("ألعاب", path=db_path)
    assert new_id
    db.toggle_category(new_id, path=db_path)
    inactive = {c["id"]: c for c in db.list_categories(path=db_path)}
    assert inactive[new_id]["isActive"] == 0
    assert all(c["id"] != new_id for c in db.list_categories(active_only=True, path=db_path))

    db.delete_category(new_id, path=db_path)
    assert all(c["id"] != new_id for c in db.list_categories(path=db_path))


def test_reports_and_statistics(db_path):
    listing_id = db.add_listing(1, "10", "A", None, "t", "d", "x", "barter", "p", "غزة", None, path=db_path)
    db.upsert_user("10", "A", None, path=db_path)
    report_id = db.add_report(listing_id, "11", "spam", path=db_path)
    assert report_id

    reports = db.pending_reports(path=db_path)
    assert len(reports) == 1
    assert reports[0]["reason"] == "spam"
    assert reports[0]["title"] == "t"

    assert db.get_stats(path=db_path) == {"users": 1, "listings": 1, "reports": 1}
