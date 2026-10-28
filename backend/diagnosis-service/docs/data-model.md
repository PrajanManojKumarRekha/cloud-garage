# Diagnosis storage design (SCRUM-31)

Status: diagnosis/job, locked-spec, recommendation, variant plan, and benchmark
run/metric and final-result storage implemented; verification recorded in README.
Kripa approved PostgreSQL, SQLAlchemy, Alembic, multiple jobs with at most one
active job per diagnosis, retries retaining the job ID, and retry_limit counting
additional attempts (2026-10-26). Diagnosis completion is `COMPLETED`.

Current files: `app/storage/models.py`, `app/storage/database.py`, and migration
`0001_diagnosis_and_jobs`, plus `app/storage/specs.py` and `0002_locked_specs`.
Recommendation storage adds `app/storage/recommendations.py` and
`0003_recommendations`. The first four tables are `diagnoses`, `diagnosis_jobs`,
`locked_specs`, and `recommendations`, extended by `app/storage/variants.py` and
`0004_variants` with `variants`/`variant_recommendations`. Persistence is available
through SQLAlchemy sessions; `app/storage/benchmarks.py` and `0005_benchmark_runs`
add `benchmark_runs`/`benchmark_metrics`. No HTTP or worker wiring has been added.
`app/storage/results.py` and `0006_diagnosis_results` add final result storage
and an internal successful-completion helper. Runtime integration remains separate.

## Purpose and boundaries

Save the input, findings, and completed result of an investigation so it can be
read later. Track background work separately, including retries and failures.
SCRUM-31 owns storage; SCRUM-88 owns execution and transition behavior, and
SCRUM-33 owns HTTP endpoints. History pages, comparison logic, and evidence APIs
are outside this task.

A model describes a stored record in Python. A table holds records in the
database. A migration is a versioned instruction that creates or changes tables.
A foreign key is a database rule requiring a referenced record to exist.

## Proposed relationships

```text
Diagnosis
  |-- Jobs (zero or more; one job retains its identity across retries)
  |-- Locked spec (zero or one)
  |-- Recommendations/findings (zero or more; five after successful generation)
  |-- Variants (zero or more; baseline, sandboxA, sandboxB, solo when planned)
  |     |-- Benchmark runs (zero or more)
  |           |-- Metrics (one row per measured metric)
  |-- Result (zero or one)
```

One diagnosis represents one investigation, not the whole project history.
Several diagnoses can refer to the same project. Project and owner IDs are
external references, not foreign keys into another service's tables.

Approved: allow multiple jobs for a diagnosis to preserve earlier failed
execution records, but at most one active job (`QUEUED`, `RUNNING`, `RETRYING`).
A retry updates the same job. Creating a replacement job is a separate action;
SCRUM-88 must agree on whether that action is supported. Completed diagnoses
are immutable; a new investigation creates a new diagnosis.

## Proposed records and Jira field mapping

Names below are storage names. Existing contract names such as `specHash` and
`variantId` remain unchanged when reading or writing contract-shaped data.
JSON means a structured object or list, suitable for preserving a complete
contract document without losing fields.

### diagnoses

| Field | Meaning and proposed rule |
|---|---|
| `id` | Unique diagnosis ID; proposed UUID (a randomly generated identifier) |
| `project_id` | Project analyzed; required UUID |
| `owner_id` | Owner for later authorization; supplied through trusted service context, never taken from request-body ownership claims |
| `status` | `SPEC_DRAFT`, `SPEC_LOCKED`, `RUNNING`, `COMPLETED`, `FAILED` |
| `request_payload` | Original goal and relevant request options as JSON; required |
| `analysis_context` | Snapshot of the project/components and revision identifiers actually analyzed; JSON, optional until context is available |
| `created_at`, `updated_at` | Required creation and last-change times |
| `completed_at` | Set on successful completion; otherwise empty |

The generated result is in the linked `diagnosis_results` row. Findings are in
`recommendations`; supporting evidence is in benchmark runs, metrics, and the
result summaries. Together these persist the Diagnosis described in Jira;
they do not require one large table with every field repeated.

Store only the request/context needed to explain the analysis. Do not store API
keys, access tokens, authorization headers, or unrestricted environment dumps.
The exact request/context shape must be agreed with SCRUM-32/33 before coding.

### diagnosis_jobs

| Field | Meaning and proposed rule |
|---|---|
| `id` | Unique job UUID |
| `diagnosis_id` | Required foreign key to the diagnosis |
| `project_id` | Required; must equal the parent diagnosis's project ID |
| `status` | `QUEUED`, `RUNNING`, `RETRYING`, `COMPLETED`, `FAILED` |
| `attempt_count` | Starts at 0; increases when execution starts |
| `retry_limit` | Maximum additional attempts after the first; nonnegative |
| `error_code`, `error_message` | Optional sanitized failure category and explanation; never raw credentials or provider request bodies |
| `queued_at` | Required time the job was queued |
| `started_at` | First execution start; empty before execution |
| `completed_at` | Terminal time for either `COMPLETED` or `FAILED`; empty while active |
| `next_retry_at` | Scheduled next attempt; only populated while `RETRYING` |

Proposed retry example: `retry_limit=2` allows up to three total attempts.
The database enforces nonnegative counts and parent/project consistency.
SCRUM-88 must confirm counter meanings and timestamp semantics before these
become constraints. A final job failure marks the diagnosis failed; an
intermediate retry does not mean the diagnosis has permanently failed.

### locked_specs

One row per diagnosis, keyed by `diagnosis_id`. Store `spec_payload`, `spec_hash`,
and `locked_at`, preserving the complete existing LockedSpec contract. Use the
existing `lock_spec`/`verify_lock` functions rather than inventing another hash
algorithm. A hash is a fingerprint of the confirmed settings. It is not unique
across diagnoses: identical specs intentionally have identical hashes.

Implemented through `LockedSpecRecord` and the save/read helpers in
`app/storage/specs.py`. Helpers validate the shared contract, cross-field rules,
and hash on both save and read. The database rejects UPDATE statements through
a trigger. Direct administrative deletion is not prohibited; there is no public
delete helper. Raw inserts cannot bypass parent/uniqueness/hash-format rules, but
content/hash agreement is checked by Python helpers, not recomputed by PostgreSQL.
Helpers never commit or change diagnosis status; callers own those decisions.

Draft specs can be stored as a separate optional `draft_spec_payload` on the
diagnosis until confirmation. After confirmation, the locked spec cannot change.

### recommendations

Identify each row by `(diagnosis_id, rank)`; rank is 1 through 5, matching the
contract rather than introducing public recommendation IDs. Store the complete
recommendation JSON plus `bottleneck_type` and `component_id` for history queries.
These extracted values must agree with the JSON when written.

Implemented by `RecommendationRecord` and migration `0003_recommendations`.
Both the diagnosis and locked spec must exist. The save helper requires the
generator's source spec hash to match the stored spec, then reuses SCRUM-99
validation with the caller-supplied project context and saved measured metrics.
It saves exactly five ranks together under a savepoint and rejects a second
save; the caller controls the outer transaction. A parent-row lock serializes
cooperating writers. No recommendation generation or status behavior is added.
Reads return copied JSON in rank order and validate the list schema.

Database constraints enforce references, rank bounds/uniqueness, and agreement
between payload rank/bottleneck fields and extracted lookup columns. Complete
list/project/metric rules are helper-level checks, not database-wide guarantees
for administrative SQL. The context has no project ID; callers must supply it
for the authorized diagnosis's project. Direct administrative edits/deletes
are not blocked; no public modification helper exists.

The stable bottleneck key is the pair `(bottleneck_type, component_id)`, for
example `(database, component UUID)`. Several recommendations may address the
same bottleneck, so this pair is not a unique row identifier. Compare findings
within the same project and only between diagnoses with equal `spec_hash`.

### variants

Identify rows by `(diagnosis_id, variant_id)`; permitted IDs are exactly
`baseline`, `sandboxA`, `sandboxB`, and `solo`. Reconstruct full Variant JSON from
this table plus `variant_recommendations`, rather than duplicating membership
inside a JSON payload. Each link has `(diagnosis_id, rank)` as its identity and
references both `(diagnosis_id, variant_id)` and `(diagnosis_id, rank)` in the
variant and recommendation tables. This enforces same-diagnosis membership and
at most one assignment per rank. Database checks prohibit baseline links.

The save helper requires the saved locked spec and complete recommendations,
validates each shared Variant shape, requires all four IDs and exactly-once rank
assignment, and rejects conflicts in either direction. Baseline has none, A/B
two each, and solo one. It takes a parent-spec lock and saves all four variants
and five links under one savepoint; caller controls commit/rollback. It rejects
replacement. Reads reconstruct and validate the complete plan in fixed variant
order, with sorted ranks. No planner, status transitions, or execution is added.
Synergy/strategy decisions and impossible-grouping fallback remain SCRUM-100.
Complete counts/conflict checks live in helpers; direct administrative edits or
partial inserts are not prohibited. No modification helper is exposed.

### benchmark_runs and benchmark_metrics

Identify a run by `(diagnosis_id, variant_id, run_number)` and link it to that
diagnosis's variant. Store `seed`, `source`, `outcome`, `started_at`, `finished_at`,
optional `error_message`, and correctness-check JSON. Run numbers are 1 through 5.
`source` is `simulated` this sprint. An `ok` run stores measurements and
correctness checks; an `errored` run stores an error instead.

Store measured values in `benchmark_metrics`, keyed by the run identity plus
`metric_name`. Preserve contract units: latency in milliseconds, throughput in
requests per second, error rate as a fraction from 0 to 1. Metric names follow
`common.schema.json`. Reads reconstruct the BenchmarkResult contract from the
run and its metric rows. Medians, variance, scores, and winners belong in the
final result, not individual measured runs.

Implemented by BenchmarkRunRecord and BenchmarkMetricRecord, with save/read
helpers reconstructing the shared BenchmarkResult contract. Per-run saves are
atomic under a savepoint and reject duplicates. They require the complete plan,
verify the saved spec, and validate run count, metric membership, correctness
check types/counts, finite measurements, error-rate bounds and timestamp order.
The seed rule approved by Kripa is spec_seed + run_number - 1, independent of
variant. Generator alignment still needs confirmation; no runner is added.

Run seeds use integer-valued PostgreSQL numeric storage, avoiding a 64-bit limit
not present in the shared contract; measurements also use numeric storage.
The locked-spec fingerprint path has a separate numeric round-trip limitation:
very large integral float seeds can become out-of-domain integers after JSONB
retrieval. Tests cover the existing supported integer boundary `2**53 - 1`;
larger-seed serialization/hash compatibility is deferred follow-up work, not a
new restriction in the shared contract.
A metric's internal constant run_outcome='ok', included in
its parent reference, prohibits attaching metrics to errored runs. Admin writes
can bypass spec-dependent helper checks and omit metrics on an ok run; reads
validate reconstructed evidence. No edit/delete helper or status behavior is
introduced. Reported correctness pass/fail is preserved, not recomputed. UTC
timestamps use PostgreSQL microsecond precision. Full JSON strings may normalize
equivalent timestamp/number spellings when read back.

### diagnosis_results

One row per diagnosis, keyed by `diagnosis_id`. Store `spec_hash`, the complete
DiagnosisResult JSON, and `created_at`. The hash must match the locked spec;
extracted hash and JSON `specHash` must agree. Preserve all variant summaries,
correctness failures, constraint violations, run counts, medians, variances,
scores where applicable, decision, and explanation.

Do not assume there is always one winner. The contract allows `winner`, `tie`,
or `noValidVariant`. Keep every selected variant ID, not a single required
`winning_variant_id`. Preserve `source=simulated` and `workloadKind=synthetic` so
future readers can see that these are simulated results.

The result table rejects updates at the database level. Save/read helpers check
contract shape, finite numbers, locked-spec hash, requested run count, saved
variant membership and ok-run counts, metric/gate membership, and selection of
scored variants. SCRUM-101 owns all scoring calculations and correctness/
constraint decisions; storage does not recompute them. Reads require a completed
diagnosis and return an independent copy. A repeated completion is rejected.

The completion helper locks the diagnosis, spec and job; the spec lock is also
used by benchmark saves. Caller owns job claims, authorization and stopping later
evidence writes. Administrative SQL can bypass spec/state checks, delete results,
or change run evidence; these are documented boundaries, not immutable experiment
snapshots enforced across every table. Result payload/hash agreement and existing
parents are database rules; equality to the locked spec and completed-state
consistency are helper checks.

## Consistency and retrieval

Approved: use PostgreSQL, with relational keys for connections and JSONB
(PostgreSQL's structured JSON storage) for complete contract documents. This
supports explicit relationships while preserving the experiment engine's data
shapes. An alternative is storing the whole diagnosis as one JSON document;
that uses fewer tables but makes relationships and history queries harder to
enforce. SQLAlchemy maps Python records to tables; Alembic versions table changes.

Implementation responsibilities and caller boundaries:

- Database rules enforce required fields, valid status values, unique identities,
  same-diagnosis relationships, and the single-active-job rule.
- Persistence code validates JSON against existing schemas and checks facts
  involving several records, including locked-spec agreement and variant ranks.
- `complete_diagnosis` saves the result, diagnosis `COMPLETED` status/time, and
  successful job completion under one savepoint; caller owns the outer commit.
  Both records must be RUNNING and the job must belong to this diagnosis.
  Job error/retry fields are cleared; its attempt count is preserved.
- Read a diagnosis using its ID and trusted owner ID, then load its saved input,
  spec, findings, experiments, and result. A saved result must not require another
  LLM call. Later HTTP authorization remains SCRUM-33's responsibility.
- Proposed indexes (lookup aids): diagnosis `(owner_id, project_id, created_at)`,
  locked spec hash, and job `(status, next_retry_at)`. Confirm query needs before
  adding further indexes.
- Preserve stored history; automatic deletion and cross-service deletion behavior
  are not introduced here. Use timezone-aware UTC timestamps throughout.

Transactions alone do not prevent two workers running the same job. Worker
claiming, duplicate delivery, and recovery behavior require SCRUM-88 alignment;
this document does not claim those behaviors are implemented.

## Completion spelling

Use diagnosis `COMPLETED`, per Kripa's 2026-10-26 decision. This matches the
description in `contracts/diagnosis-result.schema.json` and intentionally replaces
the earlier `COMPLETE` spelling for this implementation. Job completion is also
`COMPLETED`, but job and diagnosis statuses remain separate fields with different
allowed values. Coordinate downstream status handling with SCRUM-88/33.

## Verification planned for implementation

1. Apply migrations to an empty PostgreSQL database and verify repeat execution
   does not reapply completed migrations.
2. Save and retrieve a diagnosis with its original input, locked spec, findings,
   all four variants, run metrics, complete result, and timestamps.
3. Round-trip stored contract documents through their existing schema validators.
4. Reject invalid parent/project links, duplicate identities, invalid statuses,
   negative counters, and simultaneous active jobs for one diagnosis.
5. Verify a retry keeps the same job identity and preserves diagnosis input.
6. Verify completion changes save together and roll back together on failure.
7. Verify ties, no-valid-variant results, failed runs, and same-hash history data.

Storage tests cover these persistence checks, including final-result round-trips
and completion rollback. Engine scoring, worker claiming/recovery, endpoint
authorization, and deployed database ownership are not verified by these tests.
See the service README for actual verification results and test commands.

## Decisions still needed before implementation

- Deployment/database ownership and production connection configuration remain open.
- UUIDs and the diagnosis/job table names below are used in this increment.
  The request/context JSON shape still needs SCRUM-32/33 alignment.
- Approved job relationship and retry-limit meanings are enforced in storage.
  Align execution/counter updates and replacement-job behavior with SCRUM-88.
  Job `started_at` means first execution start; terminal `completed_at` covers
  both success and failure. Diagnosis `completed_at` means success only.
  Decide how job records capture the locked spec hash/requester.
- Confirm which immutability and cross-record checks live in persistence code
  versus database constraints; SCRUM-31 must test the chosen boundary.

Sources: SCRUM-31 Jira description supplied by Kripa in this conversation;
SCRUM-31/21 storage and history requirements; existing schemas in `contracts/`;
existing `app/spec/locking.py`. No live Jira refresh was performed for this draft.
