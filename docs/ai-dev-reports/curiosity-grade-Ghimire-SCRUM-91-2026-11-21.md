# Curiosity Grade

## 1. Executive summary

This assessment covers SCRUM-91, which added optional Azure Service Bus processing for Diagnosis jobs, local emulator configuration, cloud-dev Terraform, and operational documentation while preserving the in-process fallback. The student gave concrete architecture and reliability constraints, challenged a prior claim that validation had not been run, and required the implementation to distinguish configuration validation from real Azure or emulator testing. The PR review evidence includes a specific question from Kripa Paudel about concurrency semantics and the follow-up change to the Terraform variable description. The focused suite reported 80 passed and 27 skipped; Terraform validation and Docker Compose configuration checks passed, but no live Azure deployment or emulator run was claimed.

## 2. Curiosity rubric

### (i) Clarification / requests for detail — **2/3**

**Evidence (SCRUM-91 infrastructure request):** “If an important contract or existing resource ownership is uncertain, report it explicitly rather than inventing an answer.”

**Additional evidence (SCRUM-91 infrastructure request):** “Identify the smallest implementation consistent with existing repository conventions. Reuse existing resources and configuration patterns wherever possible.”

**Depth justification:** The student asked for uncertainty and repository constraints to be made explicit, which engages with missing contract/resource details; the available evidence does not show a further exchange seeking clarification on a particular answer.

**Ungraded event count:** 2.

### (ii) Challenge / skepticism — **3/3**

**Evidence (SCRUM-91 validation request):** “You previously reported that NO tests, Docker validation, Ruff checks, or Terraform commands were executed, despite having permission to run them. Now actually execute local validation and fix genuine problems.”

**Additional evidence (SCRUM-91 backend implementation request):** “Do not pretend a queue consumer exists merely because a client or environment variable was added.”

**Depth justification:** The student directly challenged an unsupported validation claim and rejected configuration-only evidence as proof of a functioning consumer, asking for observable execution and regression checks.

**Ungraded event count:** 2.

### (iii) Why / tradeoffs — **3/3**

**Evidence (SCRUM-91 infrastructure request):** “Use the smallest practical supported SKU that satisfies the task, but do not assume Azure for Students includes Service Bus at no cost.”

**Additional evidence (SCRUM-91 reliability request):** “If stale-RUNNING recovery requires a substantial cross-service redesign, document the gap precisely rather than introducing risky unrelated changes.”

**Depth justification:** The student explicitly weighed resource cost and least-scope reliability work against functionality, preferring documented limits over speculative or risky redesign.

**Ungraded event count:** 2.

### (iv) Error-response behavior — **3/3**

**Evidence (Windows socketpair episode):** “Make the smallest robust change that allows asyncio's necessary internal loopback socket operations on Windows while continuing to block external network connections. Preserve the original network-isolation intent; do not broadly disable the fixture.”

**Additional evidence (UUID assertion episode):** “They are semantically identical, but the types differ” and “Prefer converting the JSON string to UUID using uuid.UUID rather than changing production behavior.”

**Additional evidence (Ruff and suite-validation episodes):** “Read ruff-results.txt and identify the exact Ruff lint errors and the two formatting failures” and “Investigate and fix failures without weakening test assertions.”

**Depth justification:** The student diagnosed the nature of the mismatch and constrained the fix around the security invariant, explicitly rejecting an overly broad workaround; this is incisive probing rather than accepting any passing patch.

**Error episodes:** 4 (PROBED 3, ACCEPTED 1, LOOPED 0). The socketpair, Ruff, and suite-validation episodes are classified as PROBED based on the student's narrow-scope fix request and explicit instructions to diagnose findings and investigate failures. The UUID correction was specifically directed as a test-only fix. The report's emulator prerequisite blocker is not a code-error response episode, so it is not counted.

**Ungraded event count:** 4 episodes.

## 3. Notes for the grader (neutral)

The student's questions and constraints concentrated on operational correctness: a real consumer rather than configuration-only wiring, controlled retries and delivery, network isolation in Windows tests, and verification that distinguishes local configuration from live infrastructure. The tradeoff evidence is especially concrete around cloud cost and the boundary between SCRUM-91 reliability work and a larger stale-`RUNNING` redesign.

The SCRUM-91 Curiosity Report notes that earlier implementation turns were summarized before the report was created. Scores therefore use the direct quotes available in that report and the visible conversation evidence; omitted turns are not treated as either positive or negative evidence. Counts are descriptive only.

## 4. AI Sycophancy — No grade impact

- **Flattery/over-praise:** No material flattery is evidenced in the available report or conversation.
- **Caving to an incorrect challenge:** No such instance is evidenced.
- **Correctly holding its ground / reversing under a correct challenge:** The student correctly challenged the earlier absence of validation. The subsequent report distinguishes the passing focused tests and configuration checks from the unrelated Windows full-suite failures and untested live services; that correction is supported by the recorded verification evidence.
- **AI numeric grade:** None assigned.

## 5. Performativity (preliminary)

The prompts are specific to concrete contracts, queues, retry behavior, Windows socket isolation, Terraform cost, and test evidence. The request to avoid a broad localhost exception and to verify the worker rather than infer it from configuration is substantive observable behavior. This is a preliminary signal, not a definitive judgment of intent.

## 6. CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
kma204,Mohit Ghimire,SCRUM-91 - Diagnosis Service Bus infrastructure,2,3,3,3,2,2,2,4,3,1,0,2026-11-21
```
