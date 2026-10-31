"""The checks a code change must keep passing (run by the sandbox as the target's testCommand)."""

import sqlite3
import unittest

from app import DATABASE, customer_orders


class CustomerOrders(unittest.TestCase):
    def test_every_order_of_the_customer_is_counted_and_summed(self):
        with sqlite3.connect(DATABASE) as db:
            count, total = db.execute("SELECT count(*), sum(total) FROM orders WHERE customer_id = 17").fetchone()

        result = customer_orders(17)

        self.assertEqual((result["customerId"], result["orders"]), (17, count))
        self.assertAlmostEqual(result["total"], round(total, 2), places=2)

    def test_a_customer_without_orders_has_none(self):
        self.assertEqual(customer_orders(10_000), {"customerId": 10_000, "orders": 0, "total": 0})


if __name__ == "__main__":
    unittest.main()
