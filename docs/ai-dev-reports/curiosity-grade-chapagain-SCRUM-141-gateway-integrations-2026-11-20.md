# Curiosity Grade — Himson Chapagain, SCRUM-141-gateway-integrations (2026-11-20)

Graded file: `curiosity-report-chapagain-SCRUM-141-gateway-integrations-2026-11-20.md`

## 1. Executive summary
The session came after the SCRUM-141 work (API Gateway route to Repository Integration Service) had been committed. No files were edited, built or tested. The student asked 10 questions, one of them sent while the AI was still answering the previous one, and then requested the report. The questions moved from gateway route order to test validity, then a teammate's rebase, transaction boundaries, frontend failure handling, fail-closed authorization, cross-service data migration, a leaked bearer token, and Terraform plan behavior. Most questions name a specific artifact (a route, a rebase, a migration, `-target`). Three build directly on the previous answer (turns 2, 5, 7). Six describe unexpected behavior; in each one the student asked why it happened or what the proper approach was, not for a fix.

Self-context: none given (blank; ungraded).

## 2. Curiosity rubric

### (i) Clarification / requests for detail — **2**
- Evidence: "what actually went wrong in SCRUM-139's rebase." (turn 3); "The bearer token in the debug logs stays valid for how long?" (turn 9); "what would proper data migration would look like?" (turn 8).
- Depth: Substantive. The requests are scoped. "Actually" asks for the real cause rather than a surface account, and "how long" asks for one specific consequence. There is no instance of the student asking the AI to clarify or re-explain one of its own answers, which keeps this at 2 rather than 3.
- Events (ungraded): 3

### (ii) Challenge / skepticism [PRIORITY] — **3**
- Evidence: "but the ownership check fails closed?" (turn 7); "why does the test that moved it below project-service matter more than the tests passing" (turn 2); "should a network call belongs inside a transaction at all?" (turn 5).
- Depth: Incisive.
  - Turn 7 pushes back on the AI's previous answer by setting the frontend's fail-soft handling against the backend's fail-closed check, and asks whether the two are consistent.
  - Turn 2 questions whether passing tests count as evidence at all, as opposed to breaking the code on purpose to see if the tests catch it.
  - Turn 5 questions the design premise behind the previous answer instead of accepting the fix it described.
  - These are design and verification challenges. None of them exposed a factual error by the AI (see Notes).
- Supporting verification evidence: none from the student. All commands in the Evidence Appendix were run by the AI; the student ran no build, test or plan in this session.
- Events (ungraded): 3

### (iii) Why / tradeoffs — **3**
- Evidence: "should a network call belongs inside a transaction at all?" (turn 5); "Why is one failing HTTP call to Project Service undoing the database save" (turn 4); "Why does inserting one env block make five look renamed and why did -target pull in other apps?" (turn 10).
- Depth: Incisive. Turn 5 steps back from a specific bug (turn 4) to the general design question of whether remote calls belong inside a transaction at all, which is a real architectural tradeoff. Other turns ask why with specific observed behavior (turns 1, 4, 6, 10) or ask for the proper alternative (turn 8).
- Events (ungraded): 7 (turns 1, 2, 4, 5, 6, 8, 10)

### (iv) Error-response behavior [PRIORITY] — **3**
- Evidence: "The dropping of a  table without moving its data leaves components pointing at nothing, what would proper data migration would look like?" (turn 8); "Why is one failing HTTP call to Project Service undoing the database save" (turn 4), followed by "should a network call belongs inside a transaction at all?" (turn 5).
- Depth: Incisive.
  - In turn 8 the student states the defect and its consequence themselves, then asks what a correct migration looks like rather than for a patch.
  - In turns 4 → 5 the student asks why the failure happened, then questions the design that allowed it.
  - In no episode did the student ask for or apply a quick fix.
- Episode tally:

| # | Episode | Turn | Label |
|---|---|---|---|
| 1 | SCRUM-139 rebase went wrong | 3 | PROBED (asked what actually went wrong) |
| 2 | Failing HTTP call rolled back a DB save | 4 | PROBED (asked why; followed up in turn 5) |
| 3 | Frontend loads project when repository list fails | 6 | PROBED (asked why) |
| 4 | Dropped table left components dangling | 8 | PROBED (requested the proper approach) |
| 5 | Bearer token in debug logs | 9 | PROBED (asked about impact and lifetime) |
| 6 | Terraform: five renamed env blocks; `-target` pulled in other apps | 10 | PROBED (asked why, for both) |

  The report's Section 3 also lists turn 7 ("but the ownership check fails closed?") as an episode. It is a challenge to the AI's answer, not an error or unexpected behavior, so it is scored under (ii) and excluded from this tally.

  **Error episodes: 6 (PROBED 6, ACCEPTED 0, LOOPED 0)**

**Scores: (i) 2 (ii) 3 (iii) 3 (iv) 3**
Events (ungraded): (i) 3 · (ii) 3 · (iii) 7 · (iv) 6 episodes

## 3. Notes for the grader (neutral)
- **Where curiosity concentrated:** backend correctness and failure modes (transactions, fail-closed checks, migrations), then infrastructure (Terraform) and security (token exposure). Frontend questions were limited to failure handling.
- **Whose code it was:** several episodes concern teammates' commits rather than the student's own SCRUM-141 changes: the SCRUM-139 rebase, the SCRUM-115 `V6` migration, and the token in another student's report. The questions are still specific and investigative. This is noted as description only.
- **Nothing was applied in the session.** The student asked questions only. No fixes were requested, accepted or applied, and the AI repeatedly offered code "for review." Error-response behavior is observable only as the shape of each question, not as what the student did with an answer.
- **No student-side verification.** For example, the mutation check described in turn 2 was not run in this session, so (ii) rests on questioning alone.
- **Nature of the challenges:** the student's challenges targeted design soundness and how much a test result proves. None targeted a factual claim by the AI that turned out to be wrong, and no AI correction resulted from them.
- **Grader independence:** this grade was produced by the same AI session that answered the questions and generated the report. A human check of the (ii) and (iii) scores is advisable.

## 4. AI Sycophancy — No grade impact, for your awareness
- **Flattery:** none observed. No "great question" or similar praise appears in any AI turn.
- **Caving to an incorrect challenge:** none observed.
- **Holding ground under challenge:** in turn 7 ("but the ownership check fails closed?"), the AI agreed with the factual premise ("Yes, both ownership checks fail closed") but did not accept the implied inconsistency: "That doesn't conflict with the frontend failing soft; the frontend's behaviour is only safe because the check fails closed." It then reported a separate real issue it found (two ownership checkers with different timeouts). This is the AI holding a correct position rather than folding.
- **Qualified claims:** the AI repeatedly marked unverified statements, for example "I haven't run this, so whether these tests actually catch a misordering isn't confirmed yet" (turn 2), "I worked all of this out from git history and didn't build `11e9141`" (turn 3), and "I'm explaining both from the Terraform config. I haven't seen your actual plan output" (turn 10).

## 5. Performativity (preliminary)
The questions look substantive rather than for show:
- Each names a concrete artifact or observed behavior: a specific route, a teammate's rebase, `-target`, five renamed env blocks, a fail-closed check.
- Three are direct follow-ups that use the previous answer's content: turn 2 on turn 1, turn 5 on turn 4, turn 7 on turn 6.
- Turn 8 states the defect in the student's own words before asking.
- There are no generic "explain more" prompts and no repeated questions.

*"This is a preliminary signal, not a definitive judgment of intent."*

## 6. CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
rnx16,Himson Chapagain,SCRUM-141-gateway-integrations,2,3,3,3,3,3,7,6,6,0,0,2026-11-20
```
