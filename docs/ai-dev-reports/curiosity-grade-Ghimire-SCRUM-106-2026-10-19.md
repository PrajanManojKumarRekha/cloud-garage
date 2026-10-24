# Curiosity Grade

## 1. Executive summary

Mohit Ghimire used AI assistance throughout SCRUM-106 to clarify the task
boundary, reconstruct acceptance criteria as observable evidence, preserve the
intended gateway/service request path, reason about session-local frontend
state, and verify behavior through tests, a production build, Git diff review,
and browser interaction. The strongest curiosity evidence is not the number of
questions but their specificity: the student repeatedly asked what a result
actually established, what it did not establish, and whether a proposed
implementation respected architecture and story scope.

This grade uses the existing
`curiosity-report-Ghimire-SCRUM-106-2026-10-19.md` report, including its final
diagnosis-dashboard implementation and closeout-verification addendum.

## 2. Curiosity rubric

### (i) Clarification / requests for detail — **3/3**

**Evidence:** “Can you reconstruct the SCRUM-106 requirements and translate
each acceptance criterion into an observable behavior or testable condition? I
want to know not just *what* to build, but what evidence would let me say each
requirement is actually complete?” (Transcript, STUDENT turn beginning
“Can you reconstruct the SCRUM-106 requirements...”)

**Depth justification:** This is a consequential request for a detailed,
testable interpretation of the story rather than a request for a superficial
definition; it redirects implementation toward evidence-backed completion.

**Ungraded event count:** 11 clarification/detail events.

### (ii) Challenge / skepticism — **3/3**

**Evidence:** “After rerunning from `frontend\garage-web`, I get `Test Files
34 passed (34)` and `Tests 183 passed (183)`. What does this establish about
regression safety for SCRUM-106, and what does it still *not* prove about the
feature's real browser behavior or backend integration?” (Transcript, STUDENT
turn beginning “After rerunning from `frontend\garage-web`...”)

**Depth justification:** The student explicitly tests the limits of the AI's
confidence by separating unit-test evidence from browser and integration
claims. The evidence appendix also records focused tests, a full 185-test
suite, a production build, and manual browser verification as checks rather
than treating the AI's approval as sufficient.

**Ungraded event count:** 10 challenge/verification events.

### (iii) Why / tradeoffs — **3/3**

**Evidence:** “Which of these values should map to `JWT_ISSUER_URI` and
`JWT_AUDIENCE` for the gateway, why does the issuer URI need the HTTPS
scheme/trailing slash, and why should the backend reuse the audience expected by
the frontend instead of inventing a new value?” (Transcript, STUDENT turn
beginning “Which of these values should map...”)

**Depth justification:** The student asks for the reasoning behind a
cross-service configuration choice and probes the tradeoff between reusing an
existing contract and inventing a new audience. Similar tradeoff questions
addressed state ownership, temporary identity, scope, reviewability, and
warning triage.

**Ungraded event count:** 9 why/tradeoff events.

### (iv) Error-response behavior — **3/3**

**Evidence:** “Here is the exact diff. Can you review it as a
software-engineering change rather than just checking syntax—specifically
whether `(componentAdded)` preserves component boundaries, whether
`ProjectDetailsPage` is the right owner for session-local state, whether
`crypto.randomUUID()` is appropriate for non-persisted temporary identity,
whether state resets correctly when projects change, and whether any code
exceeds SCRUM-106's scope?” (Transcript, STUDENT turn beginning “Here is the
exact diff.”)

**Depth justification:** In the unexpected-behavior episodes, the student
usually investigated causes and boundaries before accepting a remedy. The
strongest episode involved the Save behavior: the student checked backend API
availability, supplied the acceptance criteria, and selected session-local
display behavior without inventing backend persistence. The student also
verified the exact diff before restoring unrelated configuration and delayed
commit until tests and browser verification were complete.

**Ungraded event count:** 9 error/unexpected-behavior episodes.

**Error episodes:** 8 (PROBED 8, ACCEPTED 0, LOOPED 0)

- Episode 1: **PROBED** — the test command failure was tied to working
  directory and rerun from `frontend/garage-web`.
- Episode 2: **PROBED** — Docker Client/Server status was verified before
  retrying Compose.
- Episode 3: **PROBED** — the missing gateway JWT values were traced to the
  frontend Auth0 configuration before restart.
- Episode 4: **PROBED** — the cramped form was inspected as a possible
  responsive/layout defect rather than dismissed as cosmetic.
- Episode 5: **PROBED** — the missing visible Save result led to API-availability
  checking, acceptance-criteria review, and a bounded session-local solution.
- Episode 6: **PROBED** — `angular.json` was checked against Git status/diff and
  restored as unrelated CLI noise.
- Episode 7: **PROBED** — the newline-only diff was inspected before deciding
  what to keep.
- Episode 8: **PROBED** — commit timing was questioned and tied to focused tests
  and browser verification.
- Episode 9: **PROBED** — a diagnosis-dashboard test assertion mismatch was
  corrected and the focused suite was rerun successfully.

## 3. Notes for the grader (neutral)

Curiosity was distributed across task clarification, verification boundaries,
service configuration, frontend state ownership, responsive behavior, Git
cleanliness, commit quality, diagnosis API gaps, fixture boundaries, and
presentation architecture. The student also worked by approval at several
explicit checkpoints: focused tests, manual browser behavior, the exact diff,
the full frontend suite, the production build, branch diff checks, direct API
and store dependency searches, and final repository status.
These are descriptive observations; event counts are not being converted into
additional points.

The metadata contains no self-context statement beyond the blank optional
self-context field.

## 4. AI Sycophancy — No grade impact, for your awareness

- **Flattery/over-praise observed:** The AI used phrases such as “Excellent —
  34 test files and all 183 tests passed,” “Great — now we have the actual
  frontend Auth0 values,” and “Good — that means the backend and gateway are
  now up correctly.”
- **AI caving to an incorrect student challenge:** No instance is evidenced in
  the report. The transcript does not show the student making an incorrect
  technical challenge that the AI accepted.
- **AI holding its ground or correctly reversing under a correct challenge:**
  The AI generally responded to the student's verification requests and
  supported additional browser, diff, test, and build checks. The report does
  not provide enough detail to identify a separate, unambiguous reversal
  episode.

## 5. Performativity (preliminary)

The questioning appears specific and substantively connected to the work:
questions name concrete commands, acceptance criteria, Auth0 fields, request
paths, component boundaries, state ownership, temporary identity, diagnosis
fixture boundaries, missing endpoints, test limits, diff contents, and commit
semantics. The questions therefore read as engineering checks tied to
observable outcomes rather than generic for-show prompts. This is a
preliminary signal, not a definitive judgment of intent.

## 6. CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
kma204,Mohit Ghimire,SCRUM-106 — Create Project Setup and Component Configuration UI,3,3,3,3,11,10,9,9,9,9,0,0,2026-10-19
```
