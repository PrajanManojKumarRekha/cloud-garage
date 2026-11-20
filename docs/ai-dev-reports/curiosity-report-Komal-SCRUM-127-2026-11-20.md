# Curiosity Report

## 0. Metadata

- Student: Komal Adhikari
- Student ID: A05378802
- Assignment: SCRUM-127 — Implement User Identity Caching and Benchmark Performance Improvements
- Self-context (OPTIONAL, ungraded): Learning Redis caching, Spring Boot cache behavior, Docker service wiring, PostgreSQL performance measurement, and k6 benchmark analysis.
- Session dates: 2026-11-18 through 2026-11-20
- Workspace: `cloud-garage`
- Branch: `feature/SCRUM-127ImplementUserIdentityCachingandBenchmarkPerformanceImprovements`
- Generated from: the visible SCRUM-127 development and benchmark conversation
- Transcript coverage note: This report condenses a long, iterative implementation session. It preserves the main student questions, decisions, verification evidence, failures, and conclusions without reproducing secrets or Auth0 credentials.

## 1. Executive Summary

This session implemented Redis-backed Auth0 identity caching inside User Service and measured its effect on the Project Context request path. The work began with a failed k6 baseline in which all requests returned HTTP 404. Investigation showed that k6 was using a stale fixture project ID, while Gateway identity resolution was functioning correctly. The fixture workflow was corrected so each test could create a project owned by the authenticated test user.

Before implementation, the repository was inspected to understand `IdentityResolutionService`, its PostgreSQL repository lookup, user lifecycle operations, Project Service's existing Redis patterns, Docker Compose services, and testing conventions. The implementation was then completed incrementally: deterministic hashed keys, Spring Redis configuration, cache fallback behavior, shared cached identity loading, transaction-aware invalidation, Docker and Terraform wiring, and integration tests.

Verification included the full User Service Maven suite, explicit Redis integration tests, a rebuilt local Docker image, service health checks, a Redis `PONG`, and an authenticated smoke test. The smoke test confirmed HTTP 200 responses and a Redis key containing only a SHA-256 hash rather than raw Auth0 identity data.

The student then ran repeated k6 tests at 1, 4, and 8 requests per second. The 1 req/s median showed lower average, p95, and p99 latency. The 4 req/s results were highly variable and included repeated HTTP 503 failures, so they were documented as inconclusive rather than presented as an improvement. Two 8 req/s runs were recorded, with one more required for a three-run median. PostgreSQL counter evidence was available for one cached run, which produced zero identity-index scans across 121 benchmark requests; later runs lacked counter snapshots and were explicitly marked unavailable.

## 2. Student-Led Questions and Requests

### Verbatim transcript evidence

The excerpts below preserve the student's own wording for grading. Minor surrounding benchmark output is omitted, but the requests are unchanged.

#### Turn 1 — interpreting the failed benchmark

> "what does this mean for the jira task i am working on"

The question followed k6 output showing 120 of 120 benchmark requests returning HTTP 404 and both response checks failing.

#### Turn 2 — challenging the 404 result and requesting a causal trace

> "The test executed 120 benchmark requests, but all 120 returned HTTP 404 instead of 200."

> "Please investigate the cause without modifying any files."

> "Specifically:
> 1. Trace how `cloud-testing` creates or selects the fixture project ID.
> 2. Verify whether the fixture project is created successfully before benchmarking.
> 3. Check whether the test user owns the fixture project.
> 4. Trace the Gateway route and identity-resolution filter for GET `/api/v1/projects/{projectId}/context`.
> 5. Identify where HTTP 404 could originate in Gateway, User Service, or Project Service.
> 6. Check whether the running Docker containers could be using stale images.
> 7. Identify how to inspect the 404 response safely without exposing Auth0 tokens.
> 8. Give me the smallest steps to fix the test setup without modifying production application code."

> "My immediate goal is to get a successful HTTP 200 smoke test before recording baseline measurements."

#### Turn 3 — separating identity queries from total PostgreSQL traffic

> "Before implementing Redis, I need to measure the number of PostgreSQL identity-resolution queries executed by User Service."

> "Please recommend a minimal measurement approach and provide the exact terminal commands needed to:
> - Capture identity-query count before a benchmark.
> - Run the 1 req/s benchmark for 2 minutes.
> - Capture identity-query count afterward.
> - Calculate how many identity queries occurred during the benchmark."

> "Do not reset database statistics without explaining the consequences."

> "Do not confuse total PostgreSQL queries with identity-resolution queries."

> "Check whether other requests, including fixture creation, could affect the measurements."

#### Turn 4 — requesting design and tradeoff analysis before implementation

> "Before modifying any code, please inspect the repository and provide a minimal implementation plan."

> "Avoid exposing raw identity information in Redis keys; consider a deterministic hash."

> "If Redis is unavailable, identity resolution must fall back to PostgreSQL."

> "Avoid stale cached ACTIVE status allowing requests after a user enters DELETING."

> "Specifically investigate:
> - Whether `@Cacheable` is appropriate or explicit Redis operations would be safer.
> - Whether Spring proxy behavior could prevent caching of private methods.
> - How cache invalidation interacts with database transactions.
> - How Redis failures should be handled.
> - Whether existing tests can be extended without requiring a running Redis container.
> - Whether there are concurrent identity-resolution requests that could cause duplicate database lookups."

#### Turn 5 — controlled implementation scope

> "lets implment step by step"

This was followed by repeated `next step` approvals, keeping implementation incremental rather than requesting one large unreviewed change.

#### Turn 6 — rerun and reporting strategy

> "we need to run the k6 tests again and then report it in aa new doc file
> suggest ways to do it"

#### Turn 7 — final documentation requests

> "create a ew file for reporting the k6 tests"

> "update the report with low load test report"

> "update the latest report"

> "direct yourself to the agnets folder and create a curisoity report and add that report in the doc file"

The student guided the work through a sequence of focused requests:

1. Asked what an all-404 k6 result meant for the Redis identity-caching Jira task.
2. Requested a read-only investigation of fixture creation, project ownership, Gateway routing, identity resolution, possible 404 sources, stale containers, and safe response inspection.
3. Requested a Markdown benchmark report and repeated updates as new k6 runs completed.
4. Asked how User Service identity resolution queries could be measured without changing application behavior.
5. Requested a pre-implementation repository inspection and a minimal Redis caching plan.
6. Directed implementation step by step with repeated `next` requests.
7. Requested a successful authenticated smoke test before post-Redis benchmarking.
8. Requested a new final benchmark report, repeated result updates, and commit-message suggestions.
9. Requested this curiosity report and its inclusion in the benchmark documentation.

These requests show an iterative approach: establish correctness first, inspect the existing architecture, implement in small pieces, verify each layer, and preserve failed benchmark evidence instead of discarding it.

## 3. Investigation and Learning

### 3.1 Why the original benchmark returned HTTP 404

The initial k6 run completed 120 benchmark requests, but all returned HTTP 404. The investigation traced the full path:

```text
k6 fixture selection
  -> API Gateway project route
  -> ResolveUserIdentity filter
  -> User Service identity lookup
  -> X-User-Id forwarded by Gateway
  -> Project Service owner/project lookup
```

The stale `FIXTURE_PROJECT_ID` prevented creation of a valid temporary project. Project Service then looked for a non-deleted project matching the supplied ID and resolved owner UUID and returned 404 when no row existed. Gateway's identity filter was not the source of that status; its handled identity failures map to other response codes.

The corrective test cleared the override:

```bash
-e FIXTURE_PROJECT_ID=
```

That allowed k6 to create a temporary project owned by the authenticated user and delete it during teardown.

### 3.2 Measuring identity resolution without changing application behavior

The identity lookup uses the unique PostgreSQL index created for:

```text
(auth0_issuer, auth0_sub)
```

Rather than reset PostgreSQL statistics, the session used differences in `pg_stat_user_indexes.idx_scan` for `uq_users_auth0_identity`. This avoids destroying historical statistics and measures the relevant identity index instead of confusing it with total database queries.

The measurement formula was:

```text
Identity scans during interval = counter after interval - counter before interval
```

The session also recognized that fixture setup, user provisioning, cache warm-up, and teardown can occur outside k6 benchmark metrics but inside a broad database-counter interval. The final recommended protocol therefore separates a cache warm-up snapshot from the benchmark snapshot.

### 3.3 Why caching belongs in User Service

Both `resolve()` and `resolveActive()` need the same Auth0 issuer/subject lookup. Placing caching in API Gateway would duplicate User Service's identity responsibility and make lifecycle invalidation harder. The implementation instead introduced a public cache-backed service used by both resolution methods.

This also avoided Spring proxy self-invocation problems. A private `@Cacheable` method called inside the same class would not pass through the Spring proxy, so caching was placed on a public method of a separate bean.

## 4. Implementation Decisions

### 4.1 Cache key privacy

Raw Auth0 issuer and subject values are not placed in Redis keys. The key generator creates a deterministic SHA-256 value from a length-prefixed issuer and subject representation. Length-prefixing avoids ambiguous concatenations.

Observed Redis key format:

```text
user-service:user-identity::<sha256>
```

The authenticated smoke test confirmed that the stored key contained a hash and did not expose the issuer or subject.

### 4.2 Cached value and status behavior

The cached `UserResponse` contains the internal Garage UUID, email, display name, and user status. Both resolution methods use the same cache-backed lookup:

- `resolve()` returns the cached user response.
- `resolveActive()` uses the same response and preserves the existing rejection behavior for a user in `DELETING` status.

Missing users are not cached, so a later account creation is not hidden by a negative entry.

### 4.3 TTL

The cache TTL is configurable and defaults to five minutes:

```text
SPRING_CACHE_REDIS_TIME_TO_LIVE=5m
```

The TTL does not refresh on ordinary cache hits. This bounds staleness but means long test sequences must warm the cache separately before each workload.

### 4.4 Invalidation and transactions

Identity entries are invalidated after user creation, updates, and deletion-state changes. Invalidation is transaction-aware so Redis is not evicted before a database transaction successfully commits.

If eviction fails, the identity key is marked untrusted in memory. Resolution then bypasses the potentially stale cached entry and uses PostgreSQL until eviction can be retried. This specifically reduces the risk that a stale cached `ACTIVE` status could continue authorizing a user after the database status changes to `DELETING`.

### 4.5 Redis failure behavior

Redis is treated as an optimization rather than a required identity authority. Cache read and write failures fall back to PostgreSQL, using short connection and command timeouts. User Service's readiness check does not fail merely because Redis is unavailable.

### 4.6 Infrastructure scope

A dedicated `user-redis` service was used instead of sharing Gateway rate-limit Redis or Project Service cache Redis. This prevents cache eviction policies from interfering with rate-limit state and keeps service ownership clear.

The same service was wired into:

- local Docker Compose;
- User Service environment variables;
- the dev-cloud Terraform configuration.

No API Gateway or Project Service production behavior was changed for identity caching.

## 5. Testing and Verification

### 5.1 Automated tests

The implementation added or extended tests for:

- deterministic, private cache-key generation;
- one PostgreSQL lookup across repeated identity resolutions;
- Redis TTL behavior;
- user-update invalidation;
- deletion-state invalidation and `DELETING` enforcement;
- no negative caching for missing users;
- PostgreSQL fallback during Redis failure.

The full User Service Maven verification completed successfully:

```text
88 tests, 0 failures, 0 errors
Spotless clean
0 Checkstyle violations
BUILD SUCCESS
```

The Redis integration tests were also run explicitly and passed.

### 5.2 Docker verification

The User Service image was rebuilt to avoid testing a stale container image. Runtime checks showed:

```text
user-redis: healthy
user-service: healthy
redis-cli ping: PONG
User Service readiness: {"status":"UP"}
```

Terraform formatting and validation could not be executed locally because the Terraform CLI was not installed. The new files followed the repository's existing dev-cloud pattern, and this limitation was reported rather than hidden.

### 5.3 Authenticated smoke test

An initial five-second looping smoke test produced 57 HTTP 200 responses followed by 24 HTTP 429 responses because it exceeded Gateway's configured rate limit. This was correctly identified as rate limiting rather than an identity-cache failure.

The minimum valid one-second smoke test then passed:

```text
22/22 HTTP 200
100% response-body checks
0% benchmark errors
```

No HTTP debug mode was enabled, and no Auth0 token was printed or added to documentation.

## 6. Benchmark Evidence

### 6.1 Before-Redis accepted results

| Target load | Requests | Error rate | Average | p95 | p99 | Throughput |
|---:|---:|---:|---:|---:|---:|---:|
| 1 req/s | 121 | 0% | 134.48 ms | 329.86 ms | 973.11 ms | 0.985 req/s |
| 4 req/s | 481 | 0% | 87.21 ms | 342.45 ms | 1,486.55 ms | 3.940 req/s |
| 8 req/s | 953 | 0% | 104.16 ms | 445.00 ms | 1,866.91 ms | 7.84 req/s |

### 6.2 Post-Redis low-load median

Three 1 req/s runs completed. Their median result was:

| Metric | Before Redis | Post-Redis median | Change |
|---|---:|---:|---:|
| Average | 134.48 ms | 95.01 ms | 29.35% lower |
| p95 | 329.86 ms | 272.00 ms | 17.54% lower |
| p99 | 973.11 ms | 424.04 ms | 56.42% lower |
| Throughput | 0.985 req/s | 0.977 req/s | 0.78% lower |

One post-Redis 1 req/s run captured PostgreSQL counters:

```text
Before: 3662
After:  3662
Delta:  0 identity-index scans across 121 requests
```

### 6.3 Medium-load variability

The three 4 req/s runs were inconsistent:

- one passed with 481 HTTP 200 responses and 44.54 ms average latency;
- one returned 58 HTTP 503 responses;
- one returned 30 HTTP 503 responses.

The median error rate was 6.40%, and the median p95 was 2,608.71 ms. These results were documented as unstable and inconclusive. The session did not selectively discard failed runs to create a more favorable caching claim.

### 6.4 High-load evidence

Two post-Redis 8 req/s runs were documented:

- run 1: 959/959 HTTP 200, 54.80 ms average, 133.48 ms p95;
- run 2: 951 HTTP 200 and one HTTP 503, 143.59 ms average, 593.11 ms p95.

A third run remains necessary before reporting a three-run median.

## 7. Curiosity, Decisions, and Tradeoffs

The session demonstrated curiosity through repeated investigation of unexpected evidence:

- The student did not accept the initial 404 benchmark as a baseline and requested a complete route and fixture trace.
- The student asked how to distinguish identity queries from all PostgreSQL activity.
- The implementation plan examined Spring proxy behavior, transaction boundaries, Redis outages, stale status risk, concurrent misses, and test isolation before code changes began.
- A rate-limited smoke test was not mistaken for a cache regression.
- Failed 4 req/s results were retained and explained instead of omitted.
- Missing PostgreSQL snapshots were marked unavailable rather than estimated from latency.
- The student requested repeated report updates so the documentation tracked the evidence as it changed.

The main engineering tradeoff was using a short TTL plus lifecycle invalidation. TTL limits stale data even if invalidation is missed, while explicit after-commit invalidation makes normal updates visible immediately. The cost is extra implementation complexity and the possibility of one PostgreSQL lookup whenever the fixed TTL expires.

## 8. Files and Areas Affected

The work touched these main areas:

- User Service cache dependencies and configuration;
- identity cache key generation, loading, error handling, and invalidation;
- identity resolution and user lifecycle services;
- User Service unit and Redis integration tests;
- Docker Compose `user-redis` service and User Service environment wiring;
- dev-cloud Terraform Redis service and User Service connection variables;
- k6 benchmark documentation and final comparison report.

The final benchmark details are maintained in:

```text
docs/redis-identity-caching-final-benchmark.md
```

## 9. Remaining Work and Honest Limitations

- Run the third 8 req/s post-Redis benchmark to calculate its median.
- Capture controlled PostgreSQL snapshots around cache warm-up and each remaining benchmark.
- Investigate the source of intermittent HTTP 503 responses at 4 req/s before claiming performance improvement at that load.
- Run Terraform formatting and validation in an environment with Terraform installed.
- Repeat important benchmarks in a production-like environment because local Docker scheduling can affect latency and connection capacity.

## 10. Error and Unexpected-Behavior Episodes

This is a factual index for the grader; it does not assign curiosity scores.

| Episode | Unexpected behavior | Student response |
|---:|---|---|
| 1 | All 120 initial benchmark requests returned HTTP 404 instead of 200. | The student requested an eight-part causal investigation covering fixtures, ownership, Gateway routing, service-level 404 sources, stale containers, token-safe inspection, and the smallest setup-only fix. |
| 2 | A post-Redis 4 req/s run returned 58 HTTP 503 responses and failed its thresholds. | The student's next request was to update the report; no causal question or alternative investigation was requested in the visible transcript. |
| 3 | Another 4 req/s run returned 30 HTTP 503 responses with severe tail latency. | The student's next request was again to update the report; the failure was preserved in documentation, but no student-led causal probe followed in the visible transcript. |

The five-second smoke test that encountered HTTP 429 is excluded from the student-response tally because the assistant identified the rate-limit cause and completed a shorter successful smoke test within the same turn, before the student had an opportunity to respond. The Maven compile assertion issue is excluded for the same reason: the assistant found and corrected it during ongoing implementation before the next student turn.

## 11. Evidence Appendix

| Evidence | Verified result |
|---|---|
| User Service Maven verification | 88 tests, 0 failures, 0 errors; Spotless and Checkstyle passed |
| Redis integration tests | Explicit cache and Redis-failure integration tests passed |
| Docker image | User Service rebuilt from the current source |
| Container health | User Service and User Redis healthy |
| Redis connectivity | `PONG` |
| User Service readiness | `{"status":"UP"}` |
| Authenticated smoke test | 22/22 HTTP 200, 100% body checks, 0% errors |
| Cache key inspection | One SHA-256 identity key; no raw Auth0 issuer or subject in the key |
| 1 req/s cached database measurement | Identity-index counter remained 3662; delta 0 across 121 benchmark requests |
| Benchmark preservation | Successful and failed 1, 4, and 8 req/s runs were retained in the report |
| Secret handling | HTTP debug modes were not used and Auth0 tokens were not written to reports |

## 12. Outcome

The Jira task's implementation portion is substantially complete: User Service now caches identity mappings in Redis, uses hashed keys, has configurable TTL and fallback behavior, invalidates on lifecycle changes, and has automated coverage. The low-load benchmark shows meaningful median latency reductions and one measured run showed zero PostgreSQL identity scans during 121 cached requests.

The benchmark evidence is not uniformly positive. Medium-load tests exposed intermittent 503 failures, and most later runs did not capture PostgreSQL snapshots. The documentation therefore supports a cautious conclusion: caching works and reduces identity database access, but additional controlled measurements and 503 investigation are required before making a broad performance claim across all loads.
