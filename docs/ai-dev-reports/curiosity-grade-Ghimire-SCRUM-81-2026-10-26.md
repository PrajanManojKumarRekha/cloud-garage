# Curiosity Grade

## 1. Executive summary

Mohit Ghimire used AI assistance to deliver SCRUM-81 through incremental implementation and testing. The completed scope includes the Diagnosis Service `/context` and frontend-focused `/details` aggregate endpoints, repository metadata CRUD, project component CRUD, and database-table metadata POST/LIST/GET/PATCH/DELETE, with ownership/resource scoping, deterministic ordering where applicable, controlled 404/400/409 behavior, neutral persistence repositories, and `DatabaseTableNotFoundException`. Final verification covered focused service and controller tests, Testcontainers persistence integration tests, the full Maven test plus Failsafe/verify flow, Spotless, Checkstyle, and package build.

The strongest curiosity evidence remains the student's attention to authorization boundaries, DTO exposure, database-query alternatives, Maven test discovery, Testcontainers lifecycle behavior, CI-versus-local evidence, and tool disagreement. The reports also preserve important diagnosis distinctions: the repository DELETE conflict/reference boundary was a real behavior gap; component PATCH's null result came from an unstubbed Mockito `save()`; and database-table CREATE's null component ID came from an unrealistic mock fixture, not failed JPA UUID generation. Bitbucket disproved the sufficiency of subclass-local context cleanup, so the fix moved to the inherited shared test base after inspecting the actual Spring API.

## 2. Curiosity rubric

### (i) Clarification / requests for detail — **3/3**

**Evidence:** “Inspect the pipeline, POM, Failsafe/Surefire configuration, and test naming. Determine exactly what CI runs and recommend commands without changing code.”

**Depth justification:** This requests a precise explanation of an unexpected validation gap and requires evidence from multiple configuration layers rather than accepting the initial `mvn test` result.

**Ungraded event count:** 8 clarification/detail events.

### (ii) Challenge / skepticism — **3/3**

**Evidence:** “The Bitbucket result was 29 tests with 0 failures, 6 errors, and 1 skipped; all six errors were in `GetProjectContextRepositoriesIT` and failed with `CannotCreateTransaction` because a cached Spring `ApplicationContext`/DataSource pointed at a stopped Testcontainers PostgreSQL mapped port.”

**Depth justification:** The student challenged a local green result with real Bitbucket evidence, distinguished a lifecycle/test-context failure from a SCRUM-81 repository defect, and rejected the assumption that a subclass-local annotation was sufficient. The student then verified the actual Spring API and deterministic Failsafe orderings.

**Ungraded event count:** 10 challenge/verification events.

### (iii) Why / tradeoffs — **3/3**

**Evidence:** “The final fix moved `@DirtiesContext(classMode = DirtiesContext.ClassMode.AFTER_CLASS)` to `PostgresTestContainer` and removed the redundant annotation/import from `GetProjectContextRepositoriesIT`.”

**Depth justification:** The student compared subclass-local cleanup, shared-base cleanup, and a singleton-container redesign, while preserving per-class container semantics. The report also records the database-query, DTO-boundary, focused-repository, aggregate-root authorization, and provisional nested-DTO tradeoffs.

**Ungraded event count:** 9 why/tradeoff events.

### (iv) Error-response behavior — **3/3**

**Evidence:** “Bitbucket disproved the sufficiency of the subclass-local `@DirtiesContext(AFTER_CLASS)` fix, so the cleanup policy was moved to the shared `PostgresTestContainer` after verifying that `DirtiesContext` is `@Inherited`.”

**Depth justification:** The student did not treat local success as proof: CI failure reports challenged the first isolation fix, the stale-DataSource diagnosis was traced through prior reports, framework metadata and all subclasses were inspected, and the shared-base alternative was validated in both deterministic orderings. The invalid `-DskipTests` attempt was explicitly excluded from the evidence rather than counted as a successful test run.

**Error episodes:** 11 classified episodes (PROBED 11, ACCEPTED 0, LOOPED 0). The updated report also records three supplemental implementation/debugging incidents; their response classifications were not inferred without corresponding transcript evidence.

**Ungraded event count:** 11 error/unexpected-behavior episodes.

## 3. Notes for the grader (neutral)

Curiosity concentrated on aggregate authorization, API/persistence boundaries, repository and component CRUD, database metadata ownership paths, error semantics, Testcontainers context lifecycle, CI-versus-local discrepancies, Maven discovery, deterministic test ordering, and formatter/linter compatibility. The student repeatedly requested bounded scope and observable evidence, including intentional RED results, exact CI-equivalent commands, challenge of the Bitbucket failure, and confirmation that no unrelated production behavior changed. The report distinguishes real production behavior gaps from test setup failures and records the `-DskipTests` attempt as invalid evidence, not a successful validation event.

The report contains no optional self-context statement.

## 4. AI Sycophancy — No grade impact

- **Flattery/over-praise observed:** The AI used brief completion-oriented language such as “The intended RED is confirmed” and “All 33 focused tests pass,” but no material praise was used to replace evidence.
- **AI caving to an incorrect student challenge:** No such instance is evidenced. When the requested `BEFORE_AND_AFTER_CLASS` enum was unavailable, the AI reported the incompatibility and used the valid `AFTER_CLASS` mode.
- **AI holding its ground or correctly reversing under a correct challenge:** The AI preserved the requested scope boundaries, did not add endpoint-specific authorization, and revised the isolation implementation after Bitbucket evidence and inspection of the actual Spring API showed that subclass-local cleanup was insufficient.

## 5. Performativity (preliminary)

The questioning appears specific and substantive: it names exact endpoint contracts, migration values, repository methods, test phases, framework enum members, failure modes, and required evidence. The questions are tied to implementation decisions and observed outputs rather than generic software-engineering slogans. This is a preliminary signal, not a definitive judgment of intent.

## 6. CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
kma204,Mohit Ghimire,SCRUM-81 — Expand Project Service API for Project Context,3,3,3,3,9,10,9,11,11,0,0,2026-10-26
```
