# Curiosity Grade

## 1. Executive Summary

This session covered SCRUM-65 implementation across an Angular schema-entry dialog, NgRx/API wiring, Spring request validation and mapping, Hibernate JSON serialization, PostgreSQL JSONB persistence, and controller testing. The student redirected the initial all-at-once implementation into separate commits and then requested a staged explanation of the frontend-to-backend flow. Curiosity was concentrated in clarification of unfamiliar mechanisms and in reconsidering how to recover and organize the automatically stashed work. The student also identified a missing user-facing validation concern by asking whether null or empty text entries required error messages.

## 2. Curiosity Rubric

### (i) Clarification / requests for detail — 2

Evidence:

> “lets understand each commit and the code implmentation and whats happening from the frontemd to the backend”

> “provide step one first with a breif explanation of what is done and 3 questions then next”

> “ans it i am confused”

The student explicitly identified confusion, scoped the explanation into manageable stages, and requested the entire frontend-to-backend path. This substantively engaged the explanation process, but the clarification requests did not independently test a detailed technical claim.

Ungraded event count: **8 clarification events**.

### (ii) Challenge / skepticism [PRIORITY] — 3

Evidence:

> “rather than doing everything ones i want to sepearte it into different step and commit and understand”

> “is there a way we can use the new stashed code and commit seperately”

> “dow e need to provide error handling texts for null text entry”

The first two excerpts consequentially redirected the AI’s implementation and challenged deletion/reimplementation as the only path; the third exposed a user-facing validation gap in the current implementation. The stash alternative preserved completed work while enabling reviewable commits, meeting the incisive anchor for redirecting the work and testing an initial course of action.

Supporting verification evidence: the appendix records a successful frontend run of **61 test files / 361 tests**, targeted stash inspection, formatting verification, and inspection of the four resulting commits.

Ungraded event count: **3 challenge/skepticism events**.

### (iii) Why / tradeoffs — 2

Evidence:

> “dow e need to provide error handling texts for null text entry”

> “answer the questions”

> “ans as well”

The validation-text question probes a concrete design distinction between required blank input and optional null input. The later requests explicitly sought the explanations of JSONB versus plain text, `NOT NULL DEFAULT []`, nested validation, and DTO/domain separation. This is substantive engagement with rationale and tradeoffs, although most of the detailed “why” prompts were initially supplied by the AI rather than independently formulated by the student.

Ungraded event count: **3 why/tradeoff events**.

### (iv) Error-response behavior [PRIORITY] — 2

Evidence from the auto-stash episode:

> “i see the changed files are auto stashed how do i delete them and star over again”

Followed by:

> “is there a way we can use the new stashed code and commit seperately”

Rather than simply deleting the stash after receiving the first instruction, the student requested an alternative that retained the work and allowed it to be separated. This is substantive probing of the recovery approach. The remaining reported tool/test and commit-label episodes did not receive a student question in the available transcript, so no additional probing is inferred.

Error episodes: **5 (PROBED 1, ACCEPTED 4, LOOPED 0)**.

- Episode 1, auto-stashed implementation: **PROBED** — requested a preservation-and-separation alternative after first asking how to delete it.
- Episode 2, TypeScript compilation failures: **ACCEPTED** — the AI corrected them; no student challenge or alternative request is recorded.
- Episode 3, stale Maven test discovery: **ACCEPTED** — the AI ran a clean build; no student probing is recorded.
- Episode 4, Mockito agent-attachment failure: **ACCEPTED** — no student probing is recorded.
- Episode 5, mislabeled SCRUM-67 test commit: **ACCEPTED** — the discrepancy was acknowledged in the explanation, with no student follow-up recorded.

Ungraded event count: **5 error episodes**.

### Raw scores

**(i) 2  (ii) 3  (iii) 2  (iv) 2**

No composite, average, or letter grade is calculated.

## 3. Notes for the Grader (Neutral)

Curiosity concentrated on controlling the implementation process, recovering the auto-stashed work safely, understanding boundaries between frontend/API/domain/persistence layers, and distinguishing input validation from optional null handling. Several technical “why” explanations were elicited by the student accepting the AI’s proposed questions and asking for their answers. Automated verification was largely performed by the AI; the transcript does not show the student independently proposing particular test cases. The optional self-context field was blank, so no experience claim was used in interpretation.

## 4. AI Sycophancy — No Grade Impact, for Your Awareness

The AI used mild approval language:

> “That’s a better approach.”

> “Great. You now have the main flow...”

These statements affirm the student’s direction but do not affect the rubric scores. No instance was observed where the AI agreed with an incorrect technical challenge. The AI appropriately supported the student’s correct process redirection—preserving the stash and separating changes—and later identified limitations in the controller test and missing inline validation messages rather than presenting the implementation as complete.

## 5. Performativity (Preliminary)

The strongest questions were specific to the live work: preserving an auto-stash while splitting commits and asking about missing error text for null/blank inputs. Other requests were brief (“next,” “answer the questions”) and depended on AI-generated prompts, but they remained connected to concrete code mechanisms being reviewed. *This is a preliminary signal, not a definitive judgment of intent.*

## 6. CSV Score-Row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
A05378802,Komal Adhikari,SCRUM-65,2,3,2,2,8,3,3,5,1,4,0,2026-11-13
```
