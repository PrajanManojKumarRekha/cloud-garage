"""The checks a code change must keep passing (run by the sandbox as the target's testCommand)."""

import sqlite3
import unittest
from contextlib import closing
from unittest.mock import patch

from app import DATABASE, customer_orders


class CustomerOrders(unittest.TestCase):
    def test_every_order_of_the_customer_is_counted_and_summed(self):
        with closing(sqlite3.connect(DATABASE)) as db:
            count, total = db.execute("SELECT count(*), sum(total) FROM orders WHERE customer_id = 17").fetchone()

        result = customer_orders(17)

        self.assertEqual((result["customerId"], result["orders"]), (17, count))
        self.assertAlmostEqual(result["total"], round(total, 2), places=2)

    def test_a_customer_without_orders_has_none(self):
        self.assertEqual(customer_orders(10_000), {"customerId": 10_000, "orders": 0, "total": 0})


class ConnectionCleanup(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)

    def assert_connection_is_closed(self):
        with self.assertRaises(sqlite3.ProgrammingError):
            self.db.execute("SELECT 1")

    def test_connection_is_closed_after_a_successful_query(self):
        self.db.execute("CREATE TABLE orders (id INTEGER, customer_id INTEGER, total REAL)")
        self.db.execute("INSERT INTO orders VALUES (1, 17, 12.5)")

        with patch("app.sqlite3.connect", return_value=self.db):
            result = customer_orders(17)

        self.assertEqual(result, {"customerId": 17, "orders": 1, "total": 12.5})
        self.assert_connection_is_closed()

    def test_connection_is_closed_when_the_query_fails(self):
        with patch("app.sqlite3.connect", return_value=self.db):
            with self.assertRaises(sqlite3.OperationalError):
                customer_orders(17)  # This database deliberately has no orders table.

        self.assert_connection_is_closed()


if __name__ == "__main__":
    unittest.main()
