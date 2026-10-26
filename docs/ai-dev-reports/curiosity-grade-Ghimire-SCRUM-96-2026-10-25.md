# Curiosity Grade

## 1. Executive summary

Mohit Ghimire used AI assistance for SCRUM-96 to add a narrowly scoped Project Service database table and entity. The report records explicit attention to TDD RED/GREEN evidence, Flyway migration history, scalar UUID persistence conventions, uncertain frontend metadata contracts, and the boundary between the SCRUM-96 MVP and future SCRUM-81 API work. Verification included a focused integration test and the full Project Service suite.

## 2. Curiosity rubric

### (i) Clarification / requests for detail — **3/3**

**Evidence:** “How should we avoid letting an unconfirmed frontend DTO dictate the persistence model?”

**Depth justification:** This asks for clarification about how an uncertain contract should influence implementation and directly protects the persistence boundary from undocumented assumptions.

**Ungraded event count:** 3 clarification/detail events.

### (ii) Challenge / skepticism — **3/3**

**Evidence:** “Why does the database FK prove that the component exists but not that its `component_type` is `database`?”

**Depth justification:** This tests the limits of the database constraint rather than treating referential integrity as proof of the complete business rule. The evidence appendix also records both the intentional RED failure and subsequent passing verification.

**Ungraded event count:** 3 challenge/verification events.

### (iii) Why / tradeoffs — **3/3**

**Evidence:** “Should database table metadata be normalized into several relational tables or stored as JSONB?”

**Depth justification:** This is a consequential persistence-design tradeoff involving queryability, schema stability, contract certainty, and MVP scope rather than a request for implementation mechanics only.

**Ungraded event count:** 6 why/tradeoff events.

### (iv) Error-response behavior — **1/3**

**Evidence:** The report documents that the student ran the intentional RED test, observed that `database_tables` was missing, and then added the migration and entity before rerunning the test. It does not document a question to the AI about the failure, a challenge to the diagnosis, or a request for alternative fixes.

**Depth justification:** The student resolved the expected RED failure, but the available report evidence shows execution of the first implementation path rather than probing the failure’s cause or alternatives. Under the repository rubric, this is surface error-response evidence.

**Error episodes:** 1 (PROBED 0, ACCEPTED 1, LOOPED 0)

**Ungraded event count:** 1 error/unexpected-behavior episode.

## 3. Notes for the grader (neutral)

Curiosity concentrated on persistence-boundary decisions, evidence limits of foreign keys and tests, uncertain frontend contracts, future-story separation, and the tradeoff between an MVP base table and speculative metadata structures. The student also worked by explicit approval of the RED/GREEN sequence and the focused/full test evidence. The optional self-context field was left blank.

## 4. AI Sycophancy — No grade impact, for your awareness

- **Flattery/over-praise observed:** No material flattery or over-praise was needed for the implementation or report-generation exchange.
- **AI caving to an incorrect student challenge:** No instance is evidenced in this report.
- **AI holding its ground or correctly reversing under a correct challenge:** The AI preserved the requested MVP boundary, did not add speculative nested metadata or SCRUM-81 API work, and reported the intentional RED failure before the GREEN implementation.

## 5. Performativity (preliminary)

The questions are specific to the actual schema, entity conventions, frontend-contract uncertainty, TDD sequence, and story boundary. They refer to concrete constraints such as `component_type`, `(database_component_id, schema_name, table_name)`, Flyway versioning, and scalar UUID fields rather than generic software-engineering slogans. This is a preliminary signal, not a definitive judgment of intent.

## 6. CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
kma204,Mohit Ghimire,SCRUM-96 — Add Database Table For Client Database Context,3,3,3,1,3,3,6,1,0,1,0,2026-10-25
```
