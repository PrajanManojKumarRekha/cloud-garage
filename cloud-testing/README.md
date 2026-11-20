# Cloud Garage k6 load tests

Local k6 runs against the **API Gateway** only (`dev-local` or `dev-cloud`). Auth0 token acquisition and fixture setup are excluded from benchmark metrics.

## Prerequisites

- [k6](https://grafana.com/docs/k6/latest/set-up/install-k6/) installed on your machine
- Backend up for the target environment (see repository `docs/development/environments.md`)
- Dedicated Auth0 application with **Resource Owner Password** grant enabled (dev/test synthetic user only)
- For **dev-cloud**: User Service deployed and `USER_SERVICE_URI` on the gateway (SCRUM-122)

## CLI

From `cloud-testing/`, `run.ps1` loads `.env` into the current process (values are not printed) and runs `runner.js`.

```powershell
.\run.ps1 --help
.\run.ps1 --list
.\run.ps1 -Service user -Endpoint get-or-create-current-user
.\run.ps1 -Service project -Endpoint get-project-context -Workload baseline
.\run.ps1 -Service project -Endpoint get-project-context -Workload baseline -Environment dev-cloud
```

`-Environment` defaults to `dev-local` and `-Workload` to `smoke`. `dev-cloud` asks you to type `YES` before k6 starts.

## Configuration

1. Copy `.env.example` to `.env` and fill in Auth0 values (never commit `.env`). `run.ps1` loads this file. If you call `k6` yourself, load the file into the shell and do not pass secrets with `-e`:

   ```powershell
   Set-Location cloud-testing
   Get-Content .env | Where-Object { $_ -match '^\s*[A-Z_][A-Z0-9_]*=.' } | ForEach-Object {
     $n, $v = $_ -split '=', 2
     Set-Item -Path "env:$n" -Value $v
   }
   ```

2. Non-secret selection (set by `run.ps1`, or with `k6 run -e`):

   | Variable | Description |
   |---|---|
   | `TARGET_ENV` | `dev-local` or `dev-cloud` |
   | `SERVICE` | `user` or `project` |
   | `ENDPOINT` | See catalog below |
   | `WORKLOAD` | `smoke`, `baseline`, `stress`, `concurrent` |
   | `CONFIRM_SHARED_ENV` | Required `true` for `dev-cloud` |
   | `FIXTURE_PROJECT_ID` | Optional UUID; skips fixture create/delete for project tests |
| `MULTI_USER` | `true` to authenticate 50 users from `auth0-test-users.json` and rotate per request |
| `AUTH0_TEST_USERS_FILE` | Roster JSON path relative to `runner.js` (default `auth0-test-users.json`, gitignored) |
| `MULTI_USER_COUNT` | Users to load from the roster (default `50`, max `50`) |

### Multi-user project benchmarks

Enable with `MULTI_USER=true` in `.env`. Setup (Auth0 token, `PUT /users/me`, `GET /api/v1/projects`)
runs once in k6 `setup()` and is tagged `benchmark:false`, so it does not affect benchmark metrics.

- Loads 50 synthetic users from local `auth0-test-users.json` (never commit this file).
- Fails fast if any user cannot log in, JWT validation fails, or a user has no projects.
- Does not create or delete projects (`FIXTURE_PROJECT_ID` is ignored).
- `LOAD_RATE` is **total** requests per second across all users (constant-arrival-rate).
- `smoke`, `baseline`, and `stress` use `exec.scenario.iterationInTest`: user index = `iteration % 50`, project index = `floor(iteration / 50) % projectCount`.
- `concurrent` pins each VU with `exec.vu.idInTest` (VU 1 uses user 0, VU 50 uses user 49). That VU only requests its user's projects, rotating with `exec.vu.iterationInScenario % projectCount`.

Example (about 1,440 requests at 8 RPS for 3 minutes on dev-cloud):

```dotenv
MULTI_USER=true
LOAD_RATE=8
LOAD_DURATION=3m
```

```powershell
.\run.ps1 -Service project -Endpoint get-project-context -Workload baseline -Environment dev-cloud
```

Concurrent GetProjectContext (constant VUs, no extra sleep). Keep `MULTI_USER=true` in `.env`. From `cmd.exe` in `cloud-testing`:

```cmd
set LOAD_VUS=10
set LOAD_DURATION=3m
powershell -NoProfile -File run.ps1 -Service project -Endpoint get-project-context -Workload concurrent -Environment dev-cloud

set LOAD_VUS=25
powershell -NoProfile -File run.ps1 -Service project -Endpoint get-project-context -Workload concurrent -Environment dev-cloud

set LOAD_VUS=50
powershell -NoProfile -File run.ps1 -Service project -Endpoint get-project-context -Workload concurrent -Environment dev-cloud
```

### Endpoint catalog

| Service | Key | Request |
|---|---|---|
| `user` | `get-or-create-current-user` | `PUT /api/v1/users/me` |
| `project` | `get-project-context` | `GET /api/v1/projects/{projectId}/context` |

List endpoints: `.\run.ps1 --list`

## Direct k6 commands

```powershell
# User Service smoke (local Docker Compose on :8080)
k6 run -e TARGET_ENV=dev-local -e SERVICE=user -e ENDPOINT=get-or-create-current-user -e WORKLOAD=smoke runner.js

# Project context baseline (default 8 req/s — under gateway limit of 10/s)
k6 run -e TARGET_ENV=dev-local -e SERVICE=project -e ENDPOINT=get-project-context -e WORKLOAD=baseline runner.js

# dev-cloud (shared environment)
k6 run -e TARGET_ENV=dev-cloud -e CONFIRM_SHARED_ENV=true -e SERVICE=user -e ENDPOINT=get-or-create-current-user -e WORKLOAD=smoke runner.js

# Optional Grafana Cloud metrics (--out cloud); load still runs locally
k6 run --out cloud -e TARGET_ENV=dev-local -e SERVICE=user -e ENDPOINT=get-or-create-current-user -e WORKLOAD=baseline runner.js
```

## Workloads

| Workload | Executor | Defaults |
|---|---|---|
| `smoke` | constant-vus | 1 VU, 30s |
| `baseline` | constant-arrival-rate | 5 req/s (user), 8 req/s (project), 2m |
| `stress` | ramping-arrival-rate | project peak 25 req/s (expect 429 above ~10/s) |
| `concurrent` | constant-vus | `LOAD_VUS` default 10, `LOAD_DURATION` default 3m |

Overrides: `LOAD_VUS`, `LOAD_DURATION`, `LOAD_RATE`, `LOAD_PRE_ALLOCATED_VUS`, `LOAD_MAX_VUS`, `LOAD_PEAK_RATE`, `LOAD_STAGE_DURATION`.

## Results

JSON summaries are written under `results/` (gitignored). The file includes latency (avg, p95, p99), throughput, error rate, status distribution, and threshold results. Tokens and passwords are never written to disk.

## Security: Password Grant

This framework uses Auth0’s legacy **Resource Owner Password** grant for a dedicated test application and synthetic user only. The client handles the user’s password; credentials live on developer machines. Do not use production users or enable this grant in production tenants. Prefer Universal Login for real users.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| 401 on API calls | Wrong audience/issuer or expired token |
| 422 on `PUT /users/me` | Email claims missing or unverified on access token |
| 503 on project routes | User Service down or `USER_SERVICE_URI` missing (common on dev-cloud pre-SCRUM-122) |
| 429 on project routes | Exceeded ~10 req/s per user gateway rate limit |
| 503 on first dev-cloud request | Container Apps cold start — retry after warm-up |

Do not use `k6 run --http-debug=full`; it can log `Authorization` headers.
