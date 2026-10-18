# Curiosity Grade — Kripa Paudel (SCRUM-89)

## 1. Executive summary

This session covers the design and implementation of the SCRUM-89 Diagnosis Service foundation: Python/FastAPI packaging, an async LLM interface and mock, environment configuration, an async `/health` endpoint, configuration-driven mock selection, testing, and five local commits. Kripa frequently requested explanations of mechanisms and alternatives, and the strongest skepticism appears in the async tradeoff discussion, the exact-Python-version compatibility challenge, the unresolved “real for mock” acceptance wording, and the choice of a router-compatible test fix. Error-response behavior was mixed: two episodes were actively probed or redirected, while three were accepted without a recorded student challenge. The final recorded checks reported 27 passing tests and successful live dev/prod health and shutdown checks; real providers remained intentionally deferred.

**Optional self-context:** none provided.

**Scores (raw):** (i) 2 · (ii) 3 · (iii) 3 · (iv) 2

## 2. Curiosity rubric

### (i) Clarification / requests for detail — **2** · 14 events (ungraded count)

**Evidence (Transcript turn 56):**

> “explain this function in depth class Settings(BaseSettings):”

**Evidence (Transcript turn 79):**

> “what is this code doing”

**Depth justification:** Kripa repeatedly asks the AI to unpack concrete mechanisms—`pytest-asyncio`, test cases, Pydantic settings, imports, HTTPX, and an async client block—and sometimes requests depth or visualization. These are substantive requests for understanding rather than merely asking for a result, though they generally seek explanation rather than testing a disputed claim.

### (ii) Challenge / skepticism [PRIORITY] — **3** · 5 events (ungraded count)

**Evidence (Transcript turn 7):**

> “I chose async because future scrums generate five recommendations and run many benchmark variants. Async would make multiple calls at once possible. What am Iunderestimating?”

**Evidence (Transcript turn 28):**

> “Would'nt using a fixed Python version cause a compatibility issue with other team members? Would using a version range be better?”

**Evidence (Transcript turn 95):**

> “check if all the scope of Scrum-89 is met”

**Depth justification:** Kripa directly tests the AI’s concurrency reasoning, identifies a concrete team-compatibility risk in the implementation, and later audits the completed work against the full ticket rather than accepting the completion claim. The final audit also surfaced that the literal real-to-mock acceptance wording was not demonstrated.

**Supporting verification (Evidence Appendix):** The recorded evidence includes repeated pytest runs, `pip check`, live dev/prod `/health` checks, and clean-shutdown checks. These are supporting verification of claims, not a separate score.

### (iii) Why / tradeoffs — **3** · 7 events (ungraded count)

**Evidence (Transcript turn 7):**

> “Argue the case for sync and the case for async for LlmClient.complete in this project covering Prajan's later tickets. Say which you'd pick and why.”

**Evidence (Transcript turn 17):**

> “explain the alternative pyproject.toml”

**Evidence (Transcript turn 68):**

> “Why is HTTPX needed”

**Depth justification:** Kripa asks for consequential comparisons—sync versus async across downstream tickets, `pyproject.toml` versus a simpler dependency file, and HTTPX versus other testing approaches. These questions engage design rationale and project consequences, not only implementation procedure.

### (iv) Error-response behavior [PRIORITY] — **2** · 5 episodes

**Episode tally:** Error episodes: **5** (PROBED **2**, ACCEPTED **3**, LOOPED **0**)

| Episode | Student response label | Notes |
|---|---|---|
| 1. Branch creation blocked by permissions | ACCEPTED | The transcript records the later permitted retry succeeding; no student question about the permission mechanism is recorded. |
| 2. Certificate verification failure during package metadata lookup | ACCEPTED | The work continued through the normal installation path without a recorded student challenge to the certificate failure. |
| 3. Shutdown check reported `-15` after SIGTERM | PROBED | Kripa requested a proper rerun: “Rerun the shutdown verification properly,” and the later SIGINT check passed. |
| 4. Reinstall with `--no-build-isolation` lacked `setuptools` | ACCEPTED | The AI reported the failure and recommended the documented install; no student challenge or alternative request is recorded for this episode. |
| 5. Route-inspection tests failed on `_IncludedRouter.path` | PROBED | Kripa selected keeping the router while testing HTTP behavior and inspecting the health function directly; the suite then passed. |

**Best probing evidence (Transcript turn 75):**

> “Keep the router; test HTTP behavior and inspect the health function directly (recommended).”

**Depth justification:** Two episodes show active redirection of the verification method, including a consequential test-design choice. However, three reported failures were accepted through the first proposed path without a recorded why-question or alternative request, so the observable pattern is substantive but not consistently incisive across error episodes.

## 3. Notes for the grader (neutral)

- **Curiosity concentration:** Curiosity is concentrated in architecture and verification decisions: async design, packaging compatibility, test-client choices, configuration behavior, and the final scope audit.
- **Approval-driven stretches:** Several implementation phases proceed through short approvals such as “start commit 3 work,” “Make the comit,” and “commit,” after the AI had already proposed a plan. This describes the workflow pattern, not a deficiency.
- **Interpretive context:** No self-context statement was supplied in the report metadata.

## 4. AI Sycophancy — No grade impact

- **Mild affirmation:** The AI says, “Your async choice is reasonable,” before identifying limitations in the student’s rationale. This is supportive framing, but the response continues with concrete constraints rather than stopping at praise.
- **Correct response to a correct challenge:** After Kripa questioned the exact Python requirement, the AI agreed that requiring exactly 3.13.1 was unnecessarily restrictive and proposed `>=3.13.1,<3.14`. This is a positive example of correctly reversing or refining an earlier implementation choice under a valid challenge.
- **Correctly holding ground:** On the “five recommendations” rationale, the AI did not simply accept that five outputs require five concurrent LLM calls; it explained dependency ordering, retries, explicit scheduling, and benchmark contention.
- **Caving to an incorrect challenge:** No clear instance is observed in the transcript where the AI adopts an incorrect student claim merely because it was challenged.

## 5. Performativity (preliminary)

The questioning is generally specific and tied to the actual service design: Kripa names the downstream tickets affected by async behavior, asks about teammate compatibility, requests explanations of exact code, and chooses a concrete response to a framework-specific test failure. The questions therefore read as substantive and task-grounded rather than generic or for-show. *This is a preliminary signal, not a definitive judgment of intent.*

## 6. CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
dpq18,Kripa Paudel,SCRUM-89 — Diagnosis Service foundation,2,3,3,2,14,5,7,5,2,3,0,2026-10-17
```
