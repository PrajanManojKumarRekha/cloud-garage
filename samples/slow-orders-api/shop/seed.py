"""Build shop.db from schema.sql with the same data every time: 1,000 customers and 300,000 orders."""

import random
import sqlite3
from pathlib import Path

HERE = Path(__file__).parent
CUSTOMERS = 1_000
ORDERS = 300_000


def build(path: Path = HERE / "shop.db") -> None:
    path.unlink(missing_ok=True)
    rng = random.Random(42)
    with sqlite3.connect(path) as db:
        db.executescript((HERE / "schema.sql").read_text())
        db.executemany("INSERT INTO customers (id, name) VALUES (?, ?)",
                       ((n, f"Customer {n}") for n in range(1, CUSTOMERS + 1)))
        db.executemany("INSERT INTO orders (customer_id, total) VALUES (?, ?)",
                       ((rng.randint(1, CUSTOMERS), round(rng.uniform(5, 500), 2)) for _ in range(ORDERS)))


if __name__ == "__main__":
    build()
