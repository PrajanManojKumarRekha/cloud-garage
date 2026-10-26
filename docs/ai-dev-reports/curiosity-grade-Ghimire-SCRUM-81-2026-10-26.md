# Curiosity Grade

## 1. Executive summary

Mohit Ghimire used AI assistance to deliver SCRUM-81 through repeated TDD slices and to validate the endpoint through controller, service, persistence, Failsafe, lint, and package checks. The strongest evidence is the student's explicit attention to authorization boundaries, DTO exposure, database-query alternatives, Maven test discovery, Testcontainers lifecycle behavior, and tool disagreement. The report records several intentional RED failures and later refinements based on actual test output and API inspection.

## 2. Curiosity rubric

### (i) Clarification / requests for detail — **3/3**

**Evidence:** “Inspect the pipeline, POM, Failsafe/Surefire configuration, and test naming. Determine exactly what CI runs and recommend commands without changing code.”

**Depth justification:** This requests a precise explanation of an unexpected validation gap and requires evidence from multiple configuration layers rather than accepting the initial `mvn test` result.

**Ungraded event count:** 8 clarification/detail events.

### (ii) Challenge / skepticism — **3/3**

**Evidence:** “The full Failsafe run fails because `ProjectRepositoryIT` reuses a cached DataSource pointing at a dead Testcontainers port.”

**Depth justification:** The student distinguished a lifecycle/test-context failure from a SCRUM-81 repository defect, required the exact CI-equivalent command, and later verified the actual Spring API when the proposed enum constant was unavailable.

**Ungraded event count:** 8 challenge/verification events.

### (iii) Why / tradeoffs — **3/3**

**Evidence:** “Use Option A: reuse already-loaded project components, filter exact migration-compatible database components, query tables by database component IDs ... Do NOT add a custom JOIN query by projectId.”

**Depth justification:** This explicitly compares two persistence-query designs and ties the chosen design to authorization flow, query count, schema shape, and empty-set behavior. The report also records the DTO-boundary, focused-repository, aggregate-root authorization, and provisional nested-DTO tradeoffs.

**Ungraded event count:** 8 why/tradeoff events.

### (iv) Error-response behavior — **3/3**

**Evidence:** “The requested enum constant was not available in the actual Spring Test API. Inspection showed only `BEFORE_CLASS`, `BEFORE_EACH_TEST_METHOD`, `AFTER_EACH_TEST_METHOD`, and `AFTER_CLASS`.”

**Depth justification:** The student did not accept the requested fix blindly: the actual failure was investigated, the framework API was inspected, the unsupported option was rejected, and a valid scoped alternative was selected. The Spotless/Checkstyle conflict and stale Testcontainers DataSource were likewise diagnosed through reports and configuration rather than repeated guessing.

**Error episodes:** 10 (PROBED 10, ACCEPTED 0, LOOPED 0)

**Ungraded event count:** 10 error/unexpected-behavior episodes.

## 3. Notes for the grader (neutral)

Curiosity concentrated on aggregate authorization, API/persistence boundaries, incremental repository design, database metadata ownership paths, Testcontainers context lifecycle, Maven discovery, and formatter/linter compatibility. The student repeatedly requested bounded scope and observable evidence, including intentional RED results, exact CI-equivalent commands, and confirmation that no unrelated production behavior changed.

The report contains no optional self-context statement.

## 4. AI Sycophancy — No grade impact

- **Flattery/over-praise observed:** The AI used brief completion-oriented language such as “The intended RED is confirmed” and “All 33 focused tests pass,” but no material praise was used to replace evidence.
- **AI caving to an incorrect student challenge:** No such instance is evidenced. When the requested `BEFORE_AND_AFTER_CLASS` enum was unavailable, the AI reported the incompatibility and used the valid `AFTER_CLASS` mode.
- **AI holding its ground or correctly reversing under a correct challenge:** The AI preserved the requested scope boundaries, did not add endpoint-specific authorization, and revised the isolation implementation after inspecting the actual Spring API.

## 5. Performativity (preliminary)

The questioning appears specific and substantive: it names exact endpoint contracts, migration values, repository methods, test phases, framework enum members, failure modes, and required evidence. The questions are tied to implementation decisions and observed outputs rather than generic software-engineering slogans. This is a preliminary signal, not a definitive judgment of intent.

## 6. CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
kma204,Mohit Ghimire,SCRUM-81 — Expand Project Service API for Project Context,3,3,3,3,8,8,8,10,10,0,0,2026-10-26
```
