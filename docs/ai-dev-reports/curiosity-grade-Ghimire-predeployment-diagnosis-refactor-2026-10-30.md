# Curiosity Grade

## 1. Executive summary

Mohit Ghimire used AI assistance to implement the Predeployment Diagnosis frontend incrementally across create, lifecycle, result-rendering, and integration-refinement work. The strongest observable curiosity is the student's verification of real API behavior: during smoke testing, they identified that SCRUM-33 nested job errors differently from the frontend's current assumption and supplied the actual DTO. The student also made the requested implementation boundaries explicit and requested backend contract inspection before frontend models were defined.

## 2. Curiosity rubric

### (i) Clarification / requests for detail — **2/3**

**Evidence:** “Before editing, inspect the existing implementation and briefly report” the diagnosis page, types, API/state, current button behavior, fixtures, tests, UI patterns, and create-contract fit. (Transcript, STUDENT — Phase 1 scope and contract)

**Depth justification:** This asks for a broad, evidence-grounded account of the existing architecture before implementation, engaging the unknowns rather than asking only for a code change.

**Ungraded event count:** 3 inspection/detail requests across the Phase 1, Phase 2, and Phase 3 prompts.

### (ii) Challenge / skepticism [PRIORITY] — **3/3**

**Evidence:** “The real diagnosis detail DTO returned by SCRUM-33 includes job metadata nested under:” followed by the concrete `job` shape. (Transcript, STUDENT — Integration DTO correction)

**Depth justification:** The student used real integration evidence to correct an incorrect frontend assumption about the backend response shape and required the implementation to follow the observed contract.

**Ungraded event count:** 2 contract-verification/challenge events.

### (iii) Why / tradeoffs — **0/3**

**Evidence:** No direct “why” question or request to compare implementation alternatives was observed. The prompts specify design choices—such as polling, backend-owned context assembly, and phase boundaries—but do not ask the AI to weigh their rationale.

**Depth justification:** No qualifying why/tradeoff probe appears in the report; this may reflect a clearly specified implementation task rather than lack of curiosity.

**Ungraded event count:** 0 why/tradeoff events.

### (iv) Error-response behavior [PRIORITY] — **2/3**

**Evidence:** “There is already an `isDiagnosisJobStatus(...)` type guard.” The student then specified narrowing the local status value and constructing `detail.job` only inside the guarded branch. (Transcript, STUDENT — TypeScript error follow-up)

**Depth justification:** The student responded to the compile error with a type-safe, localized correction rather than accepting a cast or broad workaround. Across the interaction, the real nested DTO mismatch was also challenged with integration evidence; some intermediate tool-reported test errors were corrected without a student follow-up question.

**Error episodes:** 8 (PROBED 3, ACCEPTED 5, LOOPED 0). The probed episodes were investigation of the unmerged gateway route, provider-key failures, and the actual nested job DTO. The accepted episodes were execution-policy, compile, test, and type-error issues resolved without the student asking the AI to compare alternative causes or remedies. This categorization describes the observable transcript, not authorship of the fixes.

**Ungraded event count:** 8 error/unexpected-behavior episodes.

## 3. Notes for the grader (neutral)

Curiosity concentrated on scope control, API contract fidelity, architecture inspection, and verifying frontend behavior against the actual SCRUM-33 service. The student supplied observed responses and a specific diagnosis DTO shape when the frontend's error-field assumption was incorrect. The task prompts also explicitly constrained implementation approaches and phase boundaries. The student did not ask direct why/tradeoff questions in the available report excerpts; that is an observation about this task record, not an inference about general curiosity.

The optional self-context field was blank.

## 4. AI Sycophancy — No grade impact

- **Flattery/over-praise observed:** No material flattery or over-praise is evident in the recorded implementation exchanges.
- **AI caving to an incorrect student challenge:** No such instance is evidenced.
- **AI holding its ground or correctly reversing under a correct challenge:** The AI correctly updated the diagnosis DTO parsing after the student supplied the real nested `job` shape. The AI also followed the requested type-guard narrowing rather than using a cast.

## 5. Performativity (preliminary)

The requests are specific to the implementation: they identify API paths and exact payloads, require inspection of existing types and backend schemas, define lifecycle stop conditions, and report a concrete integration DTO and TypeScript error. This reads as task-specific engineering engagement rather than generic prompts. This is a preliminary signal, not a definitive judgment of intent.

## 6. CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
kma204,Mohit Ghimire,Predeployment Diagnosis Frontend Refactor,2,3,0,2,3,2,0,8,3,5,0,2026-10-30
```
