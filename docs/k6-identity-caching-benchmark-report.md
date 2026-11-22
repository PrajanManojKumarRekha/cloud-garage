# k6 User Identity Caching Benchmark Report

## Purpose

This report tracks the performance testing for the Garage Sprint 3 task **Implement User Identity Caching and Benchmark Performance Improvements**. The goal is to compare Auth0 `sub` to internal Garage user ID resolution before and after Redis identity caching is enabled.

The required comparison includes:

- average request latency;
- p95 and p99 request latency;
- throughput;
- error rate;
- identity-resolution database query volume;
- Redis cache hits and misses after caching is enabled.

## Test configuration

| Setting | Value |
|---|---|
| Test date | 2026-11-19 |
| Environment | `dev-local` |
| Service | `project` |
| Endpoint | `GET /api/v1/projects/{projectId}/context` |
| Workload | `baseline` |
| Arrival rate | 1 iteration/second |
| Duration | 2 minutes |
| Expected benchmark requests | 120 |
| Expected response | HTTP 200 with a valid project-context body |

Command used:

```bash
k6 run \
  -e TARGET_ENV=dev-local \
  -e SERVICE=project \
  -e ENDPOINT=get-project-context \
  -e WORKLOAD=baseline \
  -e LOAD_RATE=1 \
  -e LOAD_DURATION=2m \
  runner.js
```

## Initial run results

| Metric | Result |
|---|---:|
| Benchmark requests | 120 |
| Successful status checks | 0 |
| Failed status checks | 120 |
| Successful body checks | 0 |
| Failed body checks | 120 |
| HTTP status distribution | 120 × HTTP 404 |
| Benchmark error rate | 100% |
| Average latency | 132.15 ms |
| Median latency | 69.33 ms |
| p95 latency | 401.85 ms |
| p99 latency | 1.01 s |
| Maximum latency | 2.14 s |
| Benchmark throughput | 0.961806 requests/second |
| Threshold result | Failed: `benchmark_errors{benchmark:true}` |

These latency numbers measure failed 404 responses. They are **not a valid uncached performance baseline** and must not be used in the before-and-after caching comparison.

## Successful 4 RPS test

This successful test result was generated at `2026-11-20T02:29:23.626Z` (`2026-11-19 8:29:23 PM CST`). It exercised the same Project Context endpoint for two minutes, but used an arrival rate of **4 requests/second** rather than the original 1 request/second configuration.

Source result:

```text
cloud-testing/results/2026-11-20T02-29-23-626Z_dev-local_project_get-project-context_baseline.json
```

| Setting | Value |
|---|---|
| Environment | `dev-local` |
| Endpoint | `GET /api/v1/projects/{projectId}/context` |
| Workload | `baseline` |
| Arrival rate | 4 iterations/second |
| Duration | 2 minutes |
| Preallocated VUs | 10 |
| Maximum VUs | 20 |

| Metric | Result |
|---|---:|
| Benchmark requests | 481 |
| HTTP 200 responses | 481 |
| Failed responses | 0 |
| Error rate | 0% |
| Average latency | 94.89 ms |
| Minimum latency | 16.90 ms |
| Median latency | 37.21 ms |
| p90 latency | 106.46 ms |
| p95 latency | 191.39 ms |
| p99 latency | 1,746.94 ms |
| Maximum latency | 2,522.13 ms |
| Achieved throughput | 3.951 requests/second |
| Maximum active VUs | 10 |

All configured thresholds passed:

- average latency was below 1,500 ms;
- p95 latency was below 2,000 ms;
- benchmark error rate was below 1%;
- all requests returned HTTP 200.

This run confirms that the fixture and request path are now working. It is suitable as an uncached result only if it was run before identity caching was enabled and the later cached comparison uses the identical 4 requests/second workload, duration, environment, user, and fixture conditions. Database query volume was not included in the saved k6 result and must be collected separately to satisfy the Jira acceptance criteria.

## Latest test: 8 RPS baseline

The latest saved test result was generated at `2026-11-20T02:34:57.296Z` (`2026-11-19 8:34:57 PM CST`). It targeted the same Project Context endpoint for two minutes at **8 requests/second**.

Source result:

```text
cloud-testing/results/2026-11-20T02-34-57-296Z_dev-local_project_get-project-context_baseline.json
```

| Setting | Value |
|---|---|
| Environment | `dev-local` |
| Endpoint | `GET /api/v1/projects/{projectId}/context` |
| Workload | `baseline` |
| Arrival rate | 8 iterations/second |
| Duration | 2 minutes |
| Preallocated VUs | 10 |
| Maximum VUs | 20 |

| Metric | Result |
|---|---:|
| Completed benchmark requests | 816 |
| HTTP 200 responses | 784 |
| HTTP 503 responses | 32 |
| Error rate | 3.92% |
| Average latency | 781.00 ms |
| Minimum latency | 12.02 ms |
| Median latency | 26.71 ms |
| p90 latency | 142.55 ms |
| p95 latency | 5,773.17 ms |
| p99 latency | 20,185.82 ms |
| Maximum latency | 29,619.75 ms |
| Achieved throughput | 6.147 requests/second |
| Maximum active VUs | 20 |

Threshold results:

- **Passed:** average latency was below 1,500 ms.
- **Failed:** p95 latency was 5,773.17 ms, above the 2,000 ms limit.
- **Failed:** the 3.92% error rate was above the 1% limit.

The test did not sustain the requested 8 requests/second: achieved throughput was approximately 6.15 requests/second, all 20 allowed VUs were used, and 32 requests returned HTTP 503. The low median alongside the very high p95 and p99 shows that most requests remained fast while a smaller group experienced severe delays or identity-resolution/service-unavailable failures. This run should be retained as load-limit evidence, but it is not a clean baseline for measuring cache improvement unless the underlying 503 cause is resolved and the identical cached run is compared under the same conditions.

## Latest test: 1 RPS baseline

The latest saved test result was generated at `2026-11-20T02:46:15.181Z` (`2026-11-19 8:46:15 PM CST`). It targeted the Project Context endpoint for two minutes at **1 request/second**.

Source result:

```text
cloud-testing/results/2026-11-20T02-46-15-181Z_dev-local_project_get-project-context_baseline.json
```

| Setting | Value |
|---|---|
| Environment | `dev-local` |
| Endpoint | `GET /api/v1/projects/{projectId}/context` |
| Workload | `baseline` |
| Arrival rate | 1 iteration/second |
| Duration | 2 minutes |
| Preallocated VUs | 10 |
| Maximum VUs | 20 |

| Metric | Result |
|---|---:|
| Completed benchmark requests | 121 |
| HTTP 200 responses | 121 |
| Failed responses | 0 |
| Error rate | 0% |
| Average latency | 134.48 ms |
| Minimum latency | 19.66 ms |
| Median latency | 79.75 ms |
| p90 latency | 259.81 ms |
| p95 latency | 329.86 ms |
| p99 latency | 973.11 ms |
| Maximum latency | 2,185.16 ms |
| Achieved throughput | 0.985 requests/second |
| Maximum active VUs | 10 |

All configured thresholds passed:

- average latency was below 1,500 ms;
- p95 latency was below 2,000 ms;
- benchmark error rate was below 1%;
- every completed request returned HTTP 200.

This is a valid successful 1 RPS before-Redis result, provided identity caching was disabled for the run. The saved k6 result contains 121 completed benchmark iterations rather than exactly 120; comparisons should use the recorded request count and repeat the cached run with identical workload settings. The JSON result does not include the PostgreSQL `uq_users_auth0_identity` index-scan snapshots, so the identity-query delta must be recorded separately if it was captured around this run.

## Latest test: 4 RPS baseline rerun

The latest saved test result was generated at `2026-11-20T02:53:20.579Z` (`2026-11-19 8:53:20 PM CST`). It reran the Project Context baseline for two minutes at **4 requests/second**.

Source result:

```text
cloud-testing/results/2026-11-20T02-53-20-579Z_dev-local_project_get-project-context_baseline.json
```

| Setting | Value |
|---|---|
| Environment | `dev-local` |
| Endpoint | `GET /api/v1/projects/{projectId}/context` |
| Workload | `baseline` |
| Arrival rate | 4 iterations/second |
| Duration | 2 minutes |
| Preallocated VUs | 10 |
| Maximum VUs | 20 |

| Metric | Result |
|---|---:|
| Completed benchmark requests | 481 |
| HTTP 200 responses | 481 |
| Failed responses | 0 |
| Error rate | 0% |
| Average latency | 87.21 ms |
| Minimum latency | 14.22 ms |
| Median latency | 28.15 ms |
| p90 latency | 126.87 ms |
| p95 latency | 342.45 ms |
| p99 latency | 1,486.55 ms |
| Maximum latency | 1,990.32 ms |
| Achieved throughput | 3.940 requests/second |
| Maximum active VUs | 10 |

All configured thresholds passed:

- average latency was below 1,500 ms;
- p95 latency was below 2,000 ms;
- benchmark error rate was below 1%;
- every completed request returned HTTP 200.

This is a clean 4 RPS before-Redis result if identity caching was disabled. Compared with the earlier successful 4 RPS run, average latency decreased from 94.89 ms to 87.21 ms, while p95 increased from 191.39 ms to 342.45 ms and p99 decreased from 1,746.94 ms to 1,486.55 ms. Normal run-to-run variation is visible, so the post-Redis comparison should use repeated runs or clearly identify which run is the designated baseline. PostgreSQL identity-query counts remain separate from the k6 result file.

## Latest test: 8 RPS baseline rerun

The latest saved test result was generated at `2026-11-20T02:58:06.338Z` (`2026-11-19 8:58:06 PM CST`). It reran the Project Context baseline for two minutes at **8 requests/second**.

Source result:

```text
cloud-testing/results/2026-11-20T02-58-06-338Z_dev-local_project_get-project-context_baseline.json
```

| Setting | Value |
|---|---|
| Environment | `dev-local` |
| Endpoint | `GET /api/v1/projects/{projectId}/context` |
| Workload | `baseline` |
| Arrival rate | 8 iterations/second |
| Duration | 2 minutes |
| Preallocated VUs | 10 |
| Maximum VUs | 20 |

| Metric | Result |
|---|---:|
| Completed benchmark requests | 953 |
| HTTP 200 responses | 953 |
| Failed responses | 0 |
| Error rate | 0% |
| Average latency | 104.16 ms |
| Minimum latency | 10.29 ms |
| Median latency | 22.34 ms |
| p90 latency | 98.52 ms |
| p95 latency | 445.00 ms |
| p99 latency | 1,866.91 ms |
| Maximum latency | 3,255.10 ms |
| Achieved throughput | 7.842 requests/second |
| Maximum active VUs | 18 |

All configured thresholds passed:

- average latency was below 1,500 ms;
- p95 latency was below 2,000 ms;
- benchmark error rate was below 1%;
- every completed request returned HTTP 200.

This rerun is a successful 8 RPS before-Redis result if identity caching was disabled. It differs significantly from the earlier 8 RPS run, which produced 32 HTTP 503 responses, a 3.92% error rate, 781.00 ms average latency, and 5,773.17 ms p95. The successful rerun achieved approximately 7.84 requests/second with no errors and used a maximum of 18 VUs rather than exhausting all 20. This variation suggests that transient service availability, connection capacity, or warm-up state affected the earlier run. Use repeated runs or a clearly designated successful run for the post-Redis comparison, and investigate the earlier 503s separately.

## Investigation and root cause

The k6 setup supports two fixture paths:

1. If `FIXTURE_PROJECT_ID` is empty, setup creates a temporary project with `POST /api/v1/projects`, requires HTTP 201, extracts the returned project ID, and deletes the project during teardown.
2. If `FIXTURE_PROJECT_ID` is set, setup trusts that value and skips both project creation and validation.

`cloud-testing/.env` contained a `FIXTURE_PROJECT_ID`. A read-only query of the local Project Service database confirmed that this project ID did not exist. Therefore, k6 skipped fixture creation and sent all benchmark requests using a stale ID.

The request path was otherwise functioning as designed:

1. Gateway matched `/api/v1/projects/**` to the Project Service route.
2. `ResolveUserIdentity` called `PUT /api/v1/users/me` with the bearer token.
3. User Service resolved the verified Auth0 issuer and subject to an internal Garage user UUID.
4. Gateway replaced any incoming `X-User-Id` value with the resolved UUID.
5. Project Service checked for a non-deleted project matching both the project ID and owner UUID.
6. No project row existed, so Project Service raised `ProjectNotFoundException` and returned HTTP 404.

The Gateway identity filter itself does not produce HTTP 404. Its handled failures map to HTTP 401, 409, 422, or 503. The observed 404 originated in Project Service.

## Docker runtime check

The Gateway, User Service, and Project Service containers were healthy and had been rebuilt and restarted shortly before inspection. Runtime Gateway configuration showed the expected Project Service route and `ResolveUserIdentity` filter. Stale container images are therefore unlikely to have caused this failure.

## Corrective smoke test

Override `FIXTURE_PROJECT_ID` with an empty value so k6 creates a temporary project owned by the authenticated test user:

```bash
k6 run \
  -e TARGET_ENV=dev-local \
  -e SERVICE=project \
  -e ENDPOINT=get-project-context \
  -e WORKLOAD=smoke \
  -e LOAD_DURATION=5s \
  -e FIXTURE_PROJECT_ID= \
  runner.js
```

The smoke test is successful when:

- fixture setup returns HTTP 201;
- every benchmark request returns HTTP 200;
- the response-body validation passes;
- `benchmark_errors` is 0%;
- teardown removes the temporary fixture.

## Uncached baseline rerun

After the smoke test passes, repeat the original workload under identical conditions while continuing to clear the stale fixture override:

```bash
k6 run \
  -e TARGET_ENV=dev-local \
  -e SERVICE=project \
  -e ENDPOINT=get-project-context \
  -e WORKLOAD=baseline \
  -e LOAD_RATE=1 \
  -e LOAD_DURATION=2m \
  -e FIXTURE_PROJECT_ID= \
  runner.js
```

## Benchmark comparison

Complete this table after successful uncached and cached runs:

| Metric | Uncached baseline | Redis cached | Improvement |
|---|---:|---:|---:|
| Successful requests | Pending | Pending | N/A |
| Error rate | Pending | Pending | Pending |
| Average latency | Pending | Pending | Pending |
| p95 latency | Pending | Pending | Pending |
| p99 latency | Pending | Pending | Pending |
| Throughput | Pending | Pending | Pending |
| Identity database queries | Pending | Pending | Pending |
| Redis cache hits | N/A | Pending | N/A |
| Redis cache misses | N/A | Pending | N/A |

For latency and database-query reductions:

```text
improvement (%) = ((uncached value - cached value) / uncached value) × 100
```

For throughput increases:

```text
improvement (%) = ((cached throughput - uncached throughput) / uncached throughput) × 100
```

## Security note

Do not use `--http-debug=full` or `--http-debug=headers` with real Auth0 credentials. Both modes can expose the bearer token. Gateway DEBUG logs may also include outbound authorization headers, so those logs must not be copied into reports or shared.

If a response body must be inspected manually, keep the token in an environment variable and direct only the response body to a temporary file. Never write the token into this report.

## Current status

- Initial run completed but is invalid as a baseline because every request returned HTTP 404.
- Root cause confirmed: stale, nonexistent `FIXTURE_PROJECT_ID` caused fixture creation to be skipped.
- Gateway routing and identity resolution were successfully traced.
- Docker runtime appeared current and healthy.
- A later two-minute baseline at 4 requests/second completed successfully with 481 HTTP 200 responses, 0% errors, 94.89 ms average latency, 191.39 ms p95, and 1,746.94 ms p99.
- The two-minute baseline at 8 requests/second completed 816 requests: 784 returned HTTP 200 and 32 returned HTTP 503. Its 3.92% error rate and 5,773.17 ms p95 failed the configured thresholds.
- A subsequent two-minute baseline at 1 request/second completed 121 requests, all with HTTP 200 and 0% errors. Average latency was 134.48 ms, p95 was 329.86 ms, and p99 was 973.11 ms.
- The latest 4 requests/second rerun completed 481 requests, all with HTTP 200 and 0% errors. Average latency was 87.21 ms, p95 was 342.45 ms, and p99 was 1,486.55 ms.
- The latest 8 requests/second rerun completed 953 requests, all with HTTP 200 and 0% errors. Average latency was 104.16 ms, p95 was 445.00 ms, and p99 was 1,866.91 ms; all thresholds passed.
- Next action: record the identity-index scan deltas associated with the accepted before-Redis runs, retain the earlier failed 8 RPS run as variability evidence, and repeat each accepted workload under identical conditions after Redis identity caching is enabled.
