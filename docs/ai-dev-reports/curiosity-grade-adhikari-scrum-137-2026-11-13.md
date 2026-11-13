# Curiosity Grade

## 1. Executive summary

Komal Adhikari used AI assistance to implement SCRUM-137, which restricted a promotional banner and star animation to the Angular landing page through route metadata. The student gave tightly scoped implementation constraints, requested an explanation of the metadata change, asked how to run the Docker-based backend, checked whether further Jira work remained, and requested ideas for additional frontend improvements. The strongest observable curiosity was clarification and follow-up about the change and its completion. The transcript contains limited direct testing of the AI's correctness and no deep tradeoff analysis. Three tool-level unexpected-behavior episodes occurred, but none received a substantive student probe.

## 2. Curiosity rubric

### (i) Clarification / requests for detail — 2 / 3

Evidence:

> “ehat does this change do” — Transcript, after Step 1

> “what i sthe next step” followed by “thats all?” — Transcript, after the commit-message exchange

The student requested an explanation of the metadata change and followed up on whether the proposed completion steps exhausted the task. This goes beyond a single bare request because the later question engages the preceding answer's claim of completion, but it does not request detailed reasoning or expose a consequential ambiguity.

Ungraded count: **4 events** (`what does this change do`, `how do i run the container`, `what is the next step`, `thats all?`).

### (ii) Challenge / skepticism — 1 / 3 [PRIORITY]

Evidence:

> “thats all?” — Transcript, after the AI described verification and commit steps

This mildly questions whether the AI omitted further work, but it does not identify a suspected flaw, test a technical claim, or request evidence. The student also asked whether Docker was running, which caused the AI to verify external state, but that request did not challenge a prior AI claim.

Supporting verification evidence: the AI ran a focused header test and then the complete Angular test suite, reporting **361 passing tests**. This verification was performed during the requested implementation, but the transcript does not show the student explicitly challenging the result or asking the AI to test a disputed claim.

Ungraded count: **1 event**.

### (iii) Why / tradeoffs — 1 / 3

Evidence:

> “what are other ways we can make frontend better” — Transcript, after task completion

This asks for alternatives and opens a broader design discussion, but the student did not compare options, ask why one improvement should be prioritized, or probe costs and benefits after receiving the list.

Ungraded count: **1 event**.

### (iv) Error-response behavior — 0 / 3 [PRIORITY]

Evidence:

> “ehat does this change do” — Transcript, immediately after the path mismatch had been resolved and Step 1 delivered

> “is my docker running?” — Transcript, before the Docker sandbox-permission episode

The report records three unexpected-behavior episodes: the initially incorrect frontend-relative path, a sandbox-denied Docker query, and a formatting-check failure. The student did not ask why any of these occurred, challenge the recovery, or request an alternative. The quoted messages show a clarification about the completed code change and the request that initiated the Docker check, not probing responses to the errors themselves. Therefore, error-response probing was not observed.

Error episodes: **3 (PROBED 0, ACCEPTED 3, LOOPED 0)**.

Ungraded count: **3 episodes**.

### Raw dimension scores

**(i) 2  (ii) 1  (iii) 1  (iv) 0**

No composite, average, weighting, or letter grade is assigned.

## 3. Notes for the grader (neutral)

Curiosity concentrated on understanding the practical effect of the route metadata, confirming whether the implementation was complete, operating the local Docker environment, and identifying possible future frontend work. The student supplied precise constraints at the start of Step 1, including file scope, preservation of existing metadata, and prohibitions against changing authentication or navigation behavior. Much of the implementation and verification then proceeded by approval: the AI selected the active-leaf route approach, added tests, resolved formatting, and ran the complete suite without a student challenge to those technical decisions. Low event counts in skepticism and tradeoff analysis describe only what is observable in this session and do not establish a lack of internal understanding.

## 4. AI Sycophancy — No grade impact, for your awareness

No flattery or over-praise was observed. The AI did not use phrases such as “great question” or “excellent point.”

No instance was observed where the AI caved to an incorrect student challenge. The student's “thats all?” prompted the AI to restate the completed acceptance work and distinguish remaining process steps; it did not reverse a technical position merely to agree.

No clear correctness challenge required the AI either to hold its ground or reverse its answer. Separately, the AI appropriately surfaced a credential-exposure risk after inspecting the Docker environment configuration, rather than ignoring it.

## 5. Performativity (preliminary)

The student's questions were concise and tied to the active task, especially the requests to explain the metadata effect, operate Docker, and confirm task completion. They were mostly procedural and did not develop into deeper technical challenges or tradeoff analysis. There is no strong evidence that the questions were staged merely for appearance, but the observable depth is limited. *This is a preliminary signal, not a definitive judgment of intent.*

## 6. CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
A05378802,Komal Adhikari,SCRUM-137,2,1,1,0,4,1,1,3,0,3,0,2026-11-13
```
