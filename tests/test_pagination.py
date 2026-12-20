import os
import sqlite3
import tempfile
import unittest

from gaza_market_bot import db


class PaginationTests(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        db.init_db(self.path)
        conn = sqlite3.connect(self.path)
        for i in range(1, 13):
            conn.execute(
                "INSERT INTO listings (categoryId, title, description, status) VALUES (?, ?, ?, 'active')",
                (1, f"Item {i}", "desc"),
            )
        conn.execute(
            "INSERT INTO listings (categoryId, title, description, status) VALUES (?, ?, ?, 'sold')",
            (1, "Sold item", "desc"),
        )
        conn.execute(
            "INSERT INTO listings (categoryId, title, description, status) VALUES (?, ?, ?, 'active')",
            (2, "Other category", "desc"),
        )
        conn.commit()
        conn.close()

    def tearDown(self):
        os.unlink(self.path)

    def test_pages_of_five(self):
        page0, total = db.get_active_listings_page(1, page=0, page_size=5, path=self.path)
        page1, _ = db.get_active_listings_page(1, page=1, page_size=5, path=self.path)
        page2, _ = db.get_active_listings_page(1, page=2, page_size=5, path=self.path)
        page3, _ = db.get_active_listings_page(1, page=3, page_size=5, path=self.path)
        self.assertEqual(total, 12)
        self.assertEqual([item["id"] for item in page0], [12, 11, 10, 9, 8])
        self.assertEqual([item["id"] for item in page1], [7, 6, 5, 4, 3])
        self.assertEqual([item["id"] for item in page2], [2, 1])
        self.assertEqual(page3, [])

    def test_negative_page_clamps_to_first(self):
        items, total = db.get_active_listings_page(1, page=-1, page_size=5, path=self.path)
        self.assertEqual(total, 12)
        self.assertEqual(len(items), 5)
        self.assertEqual(items[0]["id"], 12)


if __name__ == "__main__":
    unittest.main()
