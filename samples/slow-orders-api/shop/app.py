"""A small orders API with one real bottleneck: GET /customers/{id}/orders filters orders by an unindexed column.

Standard library only. The database is built into the image by seed.py.
"""

import json
import re
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DATABASE = Path(__file__).parent / "shop.db"
ORDERS_PATH = re.compile(r"^/customers/(\d+)/orders$")
_local = threading.local()


def connection() -> sqlite3.Connection:
    if not hasattr(_local, "db"):
        _local.db = sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True)
    return _local.db


def customer_orders(customer_id: int) -> dict:
    rows = connection().execute(
        "SELECT id, total FROM orders WHERE customer_id = ? ORDER BY id", (customer_id,)).fetchall()
    return {"customerId": customer_id, "orders": len(rows), "total": round(sum(total for _, total in rows), 2)}


class Handler(BaseHTTPRequestHandler):
    def _json(self, status: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        if self.path == "/health":
            return self._json(200, {"status": "UP"})
        match = ORDERS_PATH.match(self.path)
        if not match:
            return self._json(404, {"error": "not found"})
        return self._json(200, customer_orders(int(match.group(1))))

    def log_message(self, *args) -> None:
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
