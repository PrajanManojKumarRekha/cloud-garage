# slow-orders-api

A small sample service for trying real benchmarking (SCRUM-103). It has one real, measurable bottleneck:
`GET /customers/{id}/orders` filters 300,000 orders by `customer_id`, and that column has no index, so every
request scans the whole table. The fix a diagnosis should find is one line in `shop/schema.sql`:

```sql
CREATE INDEX orders_customer_id ON orders (customer_id);
```

Standard library only (`http.server` and SQLite). `seed.py` builds the same database every time (1,000
customers, 300,000 orders) while the image is built, so each variant's schema change is part of its image.
`shop/test_app.py` is what a change must keep passing.
Each lookup closes its read-only database connection, including when a query fails, so short-lived request
threads do not leave database connections waiting for garbage collection during a benchmark.

```sh
docker build -t slow-orders-api .
docker run --rm -p 8000:8000 slow-orders-api
curl localhost:8000/customers/17/orders
```

`garage-target.json` is the sandbox target to send as `request_payload.sandbox` when creating a diagnosis;
replace `repositoryId` with the id of the repository linked to your project. The diagnosis service's
`tests/test_real_benchmark_e2e.py` runs a whole diagnosis against this service in Docker.
