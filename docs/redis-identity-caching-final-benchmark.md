# Redis Identity Caching Final k6 Benchmark Report

## Purpose

This report records the final before-and-after performance comparison for the Sprint 3 Jira task **Implement User Identity Caching and Benchmark Performance Improvements**.

The benchmark measures the Project Context request path because each request passes through API Gateway identity resolution before reaching Project Service:

```text
GET /api/v1/projects/{projectId}/context
```

The comparison focuses on:

- average, p95, and p99 request latency;
- achieved throughput and error rate;
- PostgreSQL identity-resolution index scans;
- the effect of caching Auth0 issuer and subject mappings in User Service Redis.

## Test environment

| Setting | Value |
|---|---|
| Environment | `dev-local` |
| Test runner | k6 |
| Service | `project` |
| Endpoint | `get-project-context` |
| Workload | `baseline` |
| Duration | 2 minutes per run |
| Target rates | 1, 4, and 8 requests/second |
| User Service cache | Dedicated Redis container, `user-redis` |
| Cache TTL | 5 minutes |
| User database | PostgreSQL database `garage_user` in `project-postgres` |
| Identity index | `uq_users_auth0_identity` |

The fixture project ID is intentionally cleared for every run so k6 creates a temporary project owned by the authenticated test user and removes it during teardown.

## Measurement method

Each cached benchmark follows the same procedure:

1. Confirm API Gateway, User Service, Project Service, PostgreSQL, and User Redis are healthy.
2. Clear only the User Service Redis database.
3. Capture the PostgreSQL identity-index scan counter.
4. Run a short authenticated smoke test to warm the identity cache.
5. Capture the counter again to measure warm-up queries.
6. Immediately run the two-minute benchmark.
7. Capture the counter after the benchmark.
8. Preserve the generated k6 JSON result.

The database measurements are calculated as:

```text
Warm-up identity scans = counter after warm-up - counter before warm-up
Benchmark identity scans = counter after benchmark - counter after warm-up
```

PostgreSQL statistics are not reset. Counter differences are used so other historical database activity is preserved.

## Commands

### Health check

```bash
docker compose -f infrastructure/docker/compose.yml \
  ps api-gateway user-service project-service user-redis project-postgres
```

### Clear the User Service cache

```bash
docker compose -f infrastructure/docker/compose.yml \
  exec -T user-redis redis-cli FLUSHDB
```

### Capture the identity-index counter

```bash
docker compose -f infrastructure/docker/compose.yml \
  exec -T project-postgres \
  psql -U garage -d garage_user -Atc \
  "SELECT COALESCE(idx_scan, 0)
   FROM pg_stat_user_indexes
   WHERE indexrelname = 'uq_users_auth0_identity';"
```

### Warm the cache

Run from `cloud-testing` after loading its `.env` file:

```bash
k6 run \
  -e TARGET_ENV=dev-local \
  -e SERVICE=project \
  -e ENDPOINT=get-project-context \
  -e WORKLOAD=smoke \
  -e LOAD_DURATION=1s \
  -e FIXTURE_PROJECT_ID= \
  runner.js
```

### Run a benchmark

Replace `<RATE>` with `1`, `4`, or `8`:

```bash
k6 run \
  -e TARGET_ENV=dev-local \
  -e SERVICE=project \
  -e ENDPOINT=get-project-context \
  -e WORKLOAD=baseline \
  -e LOAD_RATE=<RATE> \
  -e LOAD_DURATION=2m \
  -e FIXTURE_PROJECT_ID= \
  runner.js
```

Do not use k6 HTTP debug modes with real Auth0 credentials because authorization headers can contain bearer tokens.

## Accepted before-Redis baseline

These results were recorded before User Service Redis identity caching was enabled.

| Target load | Requests | HTTP 200 | Error rate | Average | p95 | p99 | Throughput |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 req/s | 121 | 121 | 0% | 134.48 ms | 329.86 ms | 973.11 ms | 0.985 req/s |
| 4 req/s | 481 | 481 | 0% | 87.21 ms | 342.45 ms | 1,486.55 ms | 3.940 req/s |
| 8 req/s | 953 | 953 | 0% | 104.16 ms | 445.00 ms | 1,866.91 ms | 7.84 req/s |

The final report must add the recorded before-Redis identity-index scan deltas before drawing a database-query reduction conclusion.

## Final post-Redis reruns

Enter results only from the new controlled reruns described above.

| Target load | Run | Requests | HTTP 200 | Error rate | Average | p95 | p99 | Throughput | Warm-up scans | Benchmark scans | Result file |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 req/s | 1 | 121 | 121 | 0% | 95.01 ms | 272.00 ms | 424.04 ms | 0.994 req/s | Not isolated | 0 | `2026-11-20T03-41-36-571Z_dev-local_project_get-project-context_baseline.json` |
| 1 req/s | 2 | 121 | 121 | 0% | 134.40 ms | 381.62 ms | 884.16 ms | 0.938 req/s | Not recorded | Not recorded | `2026-11-20T03-49-09-009Z_dev-local_project_get-project-context_baseline.json` |
| 1 req/s | 3 | 121 | 121 | 0% | 72.35 ms | 215.89 ms | 290.92 ms | 0.977 req/s | Not recorded | Not recorded | `2026-11-20T04-02-58-268Z_dev-local_project_get-project-context_baseline.json` |
| 4 req/s | 1 | 472 | 414 | 12.29% | 539.90 ms | 2,608.71 ms | 6,117.78 ms | 3.795 req/s | Not recorded | Not recorded | `2026-11-20T03-55-40-452Z_dev-local_project_get-project-context_baseline.json` |
| 4 req/s | 2 | 481 | 481 | 0% | 44.54 ms | 117.52 ms | 384.78 ms | 3.953 req/s | Not recorded | Not recorded | `2026-11-20T04-07-51-128Z_dev-local_project_get-project-context_baseline.json` |
| 4 req/s | 3 | 469 | 439 | 6.40% | 810.38 ms | 4,296.31 ms | 6,703.34 ms | 3.829 req/s | Not recorded | Not recorded | `2026-11-20T04-10-07-232Z_dev-local_project_get-project-context_baseline.json` |
| 8 req/s | 1 | 959 | 959 | 0% | 54.80 ms | 133.48 ms | 815.59 ms | 7.905 req/s | Not recorded | Not recorded | `2026-11-20T03-58-52-629Z_dev-local_project_get-project-context_baseline.json` |
| 8 req/s | 2 | 952 | 951 | 0.11% | 143.59 ms | 593.11 ms | 2,873.86 ms | 7.564 req/s | Not recorded | Not recorded | `2026-11-20T04-13-23-350Z_dev-local_project_get-project-context_baseline.json` |
| 8 req/s | 3 | Pending | Pending | Pending | Pending | Pending | Pending | Pending | Pending | Pending | Pending |

### Low-load result: 1 request/second

The first post-Redis low-load test was generated at `2026-11-20T03:41:36.571Z` (`2026-11-19 9:41:36 PM CST`). It ran for two minutes at one requested iteration per second.

Source result:

```text
cloud-testing/results/2026-11-20T03-41-36-571Z_dev-local_project_get-project-context_baseline.json
```

| Metric | Result |
|---|---:|
| Completed benchmark requests | 121 |
| HTTP 200 responses | 121 |
| Failed responses | 0 |
| Error rate | 0% |
| Average latency | 95.01 ms |
| Minimum latency | 21.68 ms |
| Median latency | 54.81 ms |
| p90 latency | 201.85 ms |
| p95 latency | 272.00 ms |
| p99 latency | 424.04 ms |
| Maximum latency | 533.98 ms |
| Achieved throughput | 0.994 req/s |
| Maximum configured VUs | 10 |

All configured thresholds passed, and every benchmark request returned the expected HTTP 200 response with a valid response body.

#### PostgreSQL identity-query measurement

| Snapshot | `uq_users_auth0_identity` index scans |
|---|---:|
| Before benchmark | 3,662 |
| After benchmark | 3,662 |
| Benchmark delta | **0** |

The unchanged index counter shows that the 121 benchmark requests did not perform a PostgreSQL identity lookup. User Service resolved the identity from Redis throughout the measured workload.

The cache was already warm when the initial database snapshot was taken, so this run does not isolate the single cold-cache warm-up lookup. Redis contained one hashed identity-cache key before the benchmark. The key had expired by the post-run inspection because the configured five-minute TTL does not refresh on cache hits. This expiration occurred after the benchmark requests were served and did not cause an identity-index scan during the measured interval.

#### Low-load comparison

| Metric | Before Redis | After Redis | Improvement |
|---|---:|---:|---:|
| Successful requests | 121 | 121 | Same |
| Error rate | 0% | 0% | Same |
| Average latency | 134.48 ms | 95.01 ms | **29.35% lower** |
| p95 latency | 329.86 ms | 272.00 ms | **17.54% lower** |
| p99 latency | 973.11 ms | 424.04 ms | **56.42% lower** |
| Throughput | 0.985 req/s | 0.994 req/s | **0.93% higher** |

This first low-load result indicates lower average and tail latency after Redis caching. Run 3 is still required before calculating and reporting a three-run median.

### Low-load result: 1 request/second, run 2

The second post-Redis low-load result was generated at `2026-11-20T03:49:09.009Z` (`2026-11-19 9:49:09 PM CST`).

Source result:

```text
cloud-testing/results/2026-11-20T03-49-09-009Z_dev-local_project_get-project-context_baseline.json
```

| Metric | Result |
|---|---:|
| Completed benchmark requests | 121 |
| HTTP 200 responses | 121 |
| Failed responses | 0 |
| Error rate | 0% |
| Average latency | 134.40 ms |
| Minimum latency | 23.27 ms |
| Median latency | 82.35 ms |
| p90 latency | 219.83 ms |
| p95 latency | 381.62 ms |
| p99 latency | 884.16 ms |
| Maximum latency | 1,037.06 ms |
| Achieved throughput | 0.938 req/s |
| Maximum configured VUs | 10 |

Every request returned HTTP 200 and all configured thresholds passed. Compared with the accepted before-Redis 1 req/s baseline, average latency was essentially unchanged, p95 was 15.69% higher, and p99 was 9.14% lower. This differs substantially from run 1 and confirms that repeated runs are necessary before using a median result.

PostgreSQL counter snapshots were not captured with this run and cannot be reconstructed from the k6 result file. Its identity-query count is therefore recorded as unavailable rather than assumed to be zero.

### Medium-load result: 4 requests/second, run 1

The first post-Redis 4 req/s result was generated at `2026-11-20T03:55:40.452Z` (`2026-11-19 9:55:40 PM CST`).

Source result:

```text
cloud-testing/results/2026-11-20T03-55-40-452Z_dev-local_project_get-project-context_baseline.json
```

| Metric | Result |
|---|---:|
| Completed benchmark requests | 472 |
| HTTP 200 responses | 414 |
| HTTP 503 responses | 58 |
| Error rate | 12.29% |
| Average latency | 539.90 ms |
| Minimum latency | 14.47 ms |
| Median latency | 44.10 ms |
| p90 latency | 2,188.37 ms |
| p95 latency | 2,608.71 ms |
| p99 latency | 6,117.78 ms |
| Maximum latency | 10,770.56 ms |
| Achieved throughput | 3.795 req/s |
| Maximum active VUs | 19 |

This run failed the configured error-rate and p95 thresholds. The low median but very high tail latency shows that most requests completed quickly while a smaller group stalled and returned HTTP 503. It must not be presented as evidence that Redis improved the 4 req/s workload. Preserve it as failure and variability evidence, investigate the 503 source, and rerun under the same conditions.

PostgreSQL counter snapshots were not captured with this run. The number of identity lookups cannot be derived from k6 latency or status metrics and remains unreported.

### High-load result: 8 requests/second, run 1

The first post-Redis 8 req/s result was generated at `2026-11-20T03:58:52.629Z` (`2026-11-19 9:58:52 PM CST`).

Source result:

```text
cloud-testing/results/2026-11-20T03-58-52-629Z_dev-local_project_get-project-context_baseline.json
```

| Metric | Result |
|---|---:|
| Completed benchmark requests | 959 |
| HTTP 200 responses | 959 |
| Failed responses | 0 |
| Error rate | 0% |
| Average latency | 54.80 ms |
| Minimum latency | 9.91 ms |
| Median latency | 21.61 ms |
| p90 latency | 69.22 ms |
| p95 latency | 133.48 ms |
| p99 latency | 815.59 ms |
| Maximum latency | 2,684.54 ms |
| Achieved throughput | 7.905 req/s |
| Maximum active VUs | 12 |

All configured thresholds passed, and every request returned HTTP 200 with a valid response body.

| Metric | Before Redis | After Redis | Improvement |
|---|---:|---:|---:|
| Successful requests | 953 | 959 | 6 more requests |
| Error rate | 0% | 0% | Same |
| Average latency | 104.16 ms | 54.80 ms | **47.39% lower** |
| p95 latency | 445.00 ms | 133.48 ms | **70.00% lower** |
| p99 latency | 1,866.91 ms | 815.59 ms | **56.31% lower** |
| Throughput | 7.84 req/s | 7.905 req/s | **0.83% higher** |

This first high-load result shows substantially lower average and tail latency than the accepted before-Redis 8 req/s baseline while sustaining the requested rate without errors. Two more controlled 8 req/s runs are required before reporting a median result.

PostgreSQL counter snapshots were not captured with this run. Its identity-query volume remains unavailable and must not be inferred from the successful latency result.

### Additional reruns

Four subsequent runs completed between `2026-11-20T04:02:58.268Z` and `2026-11-20T04:13:23.350Z`.

| Load and run | Requests | HTTP 200 | HTTP 503 | Error rate | Average | p95 | p99 | Throughput | Outcome |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 req/s, run 3 | 121 | 121 | 0 | 0% | 72.35 ms | 215.89 ms | 290.92 ms | 0.977 req/s | Passed |
| 4 req/s, run 2 | 481 | 481 | 0 | 0% | 44.54 ms | 117.52 ms | 384.78 ms | 3.953 req/s | Passed |
| 4 req/s, run 3 | 469 | 439 | 30 | 6.40% | 810.38 ms | 4,296.31 ms | 6,703.34 ms | 3.829 req/s | Failed |
| 8 req/s, run 2 | 952 | 951 | 1 | 0.11% | 143.59 ms | 593.11 ms | 2,873.86 ms | 7.564 req/s | Passed configured error threshold |

The third 1 req/s run completed the planned low-load set. The three 4 req/s runs also completed, but two of them failed with HTTP 503 responses and extreme tail latency. Their median therefore represents an unstable workload rather than a reliable cache improvement. The second 8 req/s run remained below the configured 1% error threshold, although its latency was substantially higher than run 1.

No PostgreSQL counter snapshots were saved for these four runs. Database-query reductions cannot be claimed from these result files alone.

## Median post-Redis results

Use the median of the three controlled reruns at each target rate.

| Target load | Requests | Error rate | Average | p95 | p99 | Throughput | Benchmark identity scans |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 req/s | 121 | 0% | 95.01 ms | 272.00 ms | 424.04 ms | 0.977 req/s | Not available |
| 4 req/s | 472 | 6.40% | 539.90 ms | 2,608.71 ms | 6,117.78 ms | 3.829 req/s | Not available |
| 8 req/s | Pending | Pending | Pending | Pending | Pending | Pending | Pending |

## Before-and-after comparison

Percentage latency improvement is calculated as:

```text
Improvement (%) = ((before - after) / before) * 100
```

| Target load | Metric | Before Redis | After Redis median | Improvement |
|---:|---|---:|---:|---:|
| 1 req/s | Average latency | 134.48 ms | 95.01 ms | **29.35% lower** |
| 1 req/s | p95 latency | 329.86 ms | 272.00 ms | **17.54% lower** |
| 1 req/s | p99 latency | 973.11 ms | 424.04 ms | **56.42% lower** |
| 1 req/s | Throughput | 0.985 req/s | 0.977 req/s | **0.78% lower** |
| 1 req/s | Identity scans | Pending | Not available | Cannot calculate |
| 4 req/s | Average latency | 87.21 ms | 539.90 ms | **519.07% higher** |
| 4 req/s | p95 latency | 342.45 ms | 2,608.71 ms | **661.78% higher** |
| 4 req/s | p99 latency | 1,486.55 ms | 6,117.78 ms | **311.54% higher** |
| 4 req/s | Throughput | 3.940 req/s | 3.829 req/s | **2.81% lower** |
| 4 req/s | Identity scans | Pending | Not available | Cannot calculate |
| 8 req/s | Average latency | 104.16 ms | Pending | Pending |
| 8 req/s | p95 latency | 445.00 ms | Pending | Pending |
| 8 req/s | p99 latency | 1,866.91 ms | Pending | Pending |
| 8 req/s | Throughput | 7.84 req/s | Pending | Pending |
| 8 req/s | Identity scans | Pending | Pending | Pending |

## Observations

Complete this section after all controlled reruns finish.

- Cache warm-up cost: Not isolated in the first low-load run; no warm-up snapshots were saved for the later runs.
- Identity queries during the first warm-cache 1 req/s benchmark: 0 index scans across 121 requests. Query snapshots were not captured for the other runs.
- All three 1 req/s runs passed. Their median average, p95, and p99 improved by 29.35%, 17.54%, and 56.42%, respectively.
- The 4 req/s workload was unstable: run 2 passed with 44.54 ms average latency, while runs 1 and 3 returned 58 and 30 HTTP 503 responses.
- The first 8 req/s run passed with 0% errors and improved average latency by 47.39%, p95 by 70.00%, and p99 by 56.31% compared with the accepted before-Redis result.
- The second 8 req/s run returned one HTTP 503 and had higher tail latency, but its 0.11% error rate remained below the configured 1% threshold.
- Run-to-run variability: the third 8 req/s run and controlled database counter measurements remain pending.

## Limitations

- These tests run in a local Docker environment and include local scheduling and container-resource variability.
- Auth0 token acquisition, user provisioning, fixture creation, and fixture deletion are excluded from k6 benchmark metrics.
- PostgreSQL counter snapshots can include unrelated identity lookups made between snapshots. The local environment should remain otherwise idle during each measurement.
- Redis TTL is five minutes. The cache must be warmed immediately before each benchmark so expiration does not invalidate the comparison.
- A successful local result does not replace testing in a production-like environment.

## Conclusion

The completed 1 req/s set shows lower median latency after Redis caching. The 4 req/s set is inconclusive because two of three runs suffered HTTP 503 responses and severe tail-latency spikes. Two 8 req/s runs have completed, with one additional run required for a median. PostgreSQL counter snapshots are also required before making a final database-query reduction claim.

## Related development report

The implementation process, investigation decisions, verification evidence, and learning outcomes are documented in [the SCRUM-127 curiosity report](ai-dev-reports/curiosity-report-Komal-SCRUM-127-2026-11-20.md). The evidence-based rubric assessment is available in [the corresponding curiosity grade](ai-dev-reports/curiosity-grade-Komal-SCRUM-127-2026-11-20.md).
