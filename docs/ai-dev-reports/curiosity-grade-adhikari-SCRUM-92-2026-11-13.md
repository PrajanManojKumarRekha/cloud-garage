# Curiosity Grade — SCRUM-92

Graded from: `curiosity-report-adhikari-SCRUM-92-2026-11-13.md`

## 1. Executive summary

This session covered deployment of an Angular frontend from a Bitbucket monorepo to Vercel, including build configuration, branch selection, automatic deployment filtering, Auth0 configuration, and deployment protection. The student repeatedly supplied concrete failure output and corrected the workflow when it diverged from the intended PR and deployment process. The strongest curiosity evidence was consequential skepticism: stopping an unintended local merge, questioning why SCRUM-137 was absent from `develop`, and insisting that unrelated monorepo changes must not redeploy the frontend. The session contains seven error or unexpected-behavior episodes, with five probed and two accepted without a substantive follow-up. No optional self-context was supplied.

## 2. Curiosity rubric

### (i) Clarification / requests for detail — 2

Evidence: “what does this error mean” (Transcript turn 9) asks for interpretation of the complete Vercel ENOENT log rather than only requesting another command. Later, “where is the deployed link? and also how do i check it in vercel” (turn 44) requests both the result and a way to verify it independently in the dashboard. The Auth0 request, “how do i work on that what are the steps needed” (turn 58), also scopes the desired explanation to an actionable sequence.

Depth justification: these are substantive, context-specific clarification requests that engage the observed deployment state, but they do not develop into a deeper technical explanation or counterexample within this dimension.

Ungraded event count: **7 clarification events**.

### (ii) Challenge / skepticism [PRIORITY] — 3

Evidence: “wait i would want to merge my branch and then deploy the frontend using develop branch” (turn 20), followed by “i dont want to merge it in devlope right now its open for a pr” (turn 25), directly corrects the AI’s workflow before any remote push. The student later challenges the repository evidence with “i just merged scrum 137 why is it not in devlop” (turn 31), and challenges the deployment behavior with “its only supposed to redeploy for frontend changes” (turn 49). That last challenge caused the project to be inspected and an ignored-build rule to be configured.

Supporting verification: the Evidence Appendix records Git branch inspection, removal of the unpushed local merge, Vercel project inspection, and saving `git diff HEAD^ HEAD --quiet .` as the ignored-build command.

Depth justification: at least one challenge was consequential and redirected state-changing work; the student did not merely express doubt but constrained the merge and deployment behavior to match the intended workflow.

Ungraded event count: **5 challenge/skepticism events**.

### (iii) Why / tradeoffs — 2

Evidence: “i just merged scrum 137 why is it not in devlop” (turn 31) asks for a causal explanation of a branch-state discrepancy. “and why are there diff branches here” (turn 47), paired with the deployment screenshot, asks why Vercel is producing deployments across several repository branches.

Depth justification: the questions are specific and consequential enough to be substantive, but the transcript does not show the student weighing competing alternatives or probing a technical tradeoff after the explanations.

Ungraded event count: **2 why/tradeoff events**.

### (iv) Error-response behavior [PRIORITY] — 3

Evidence: after the local merge contradicted the intended PR workflow, the student stopped it explicitly: “i dont want to merge it in devlope right now its open for a pr” (turn 25). When branch state contradicted the student’s expectation, the student asked “why is it not in devlop” and added a concrete continuous-deployment constraint (turn 31). When unrelated branch deployments appeared, the student first asked why (turn 47) and then clarified the required behavior: “its only supposed to redeploy for frontend changes” (turn 49).

Depth justification: the best error responses challenge consequential workflow and configuration mismatches before accepting further mutation. The probing redirected the work and produced corrective actions; no repeated apply-fix loop is present.

Ungraded event count: **7 error/unexpected-behavior episodes**.

Error episodes: **7 (PROBED 5, ACCEPTED 2, LOOPED 0)**.

- Episode 1 — **PROBED**: the student supplied the ENOENT log and asked what it meant (turn 9).
- Episode 2 — **ACCEPTED**: the student supplied the missing-root-directory log, then moved to a general deployment request without questioning the branch explanation (turns 11–14).
- Episode 3 — **PROBED**: the student stopped the unintended local merge and restated the PR constraint (turn 25).
- Episode 4 — **PROBED**: the student challenged why the newly merged work was not visible on `develop` (turn 31).
- Episode 5 — **ACCEPTED**: the AI discovered and corrected the shifted Vercel build fields; the transcript shows no student query about that specific cause or fix.
- Episode 6 — **PROBED**: the student asked why several branches appeared and then required frontend-only redeployment (turns 47 and 49).
- Episode 7 — **PROBED**: the student reported the Auth0 connection failure and requested the steps needed to diagnose and configure it (turn 58).

Raw scores: **(i) 2  (ii) 3  (iii) 2  (iv) 3**. No composite is calculated.

## 3. Notes for the grader (neutral)

Curiosity concentrated on observable deployment behavior and workflow safety rather than Angular implementation details. Several student messages were approval or action requests, such as “deploy through terminal” (turn 17), while the deeper events occurred when the resulting branch or deployment state did not match expectations. The session also includes independently checkable artifacts: Git state, passing frontend tests, Vercel project settings, deployment listings, and the ignored-build rule. Event counts are descriptive only and do not determine the scores.

## 4. AI Sycophancy — No grade impact, for your awareness

No explicit flattery or over-praise such as “Great question” or “Excellent point” appears in the graded transcript. The AI correctly reversed course after the student clarified the PR constraint: “Nothing was pushed, so the remote `develop` branch and your open PR are unchanged. I’ll remove only the accidental local merge commit” (AI turn 26). It also held to observable Git evidence when the student said SCRUM-137 had been merged, reporting that repeated fetches still showed `develop` at the earlier commit rather than agreeing without verification. After the student supplied the newer Vercel settings screenshot, the AI revised its earlier navigation guidance and checked current official documentation; this was a correction based on new evidence, not caving to an incorrect challenge.

## 5. Performativity (preliminary)

The strongest questions are tied to concrete logs, branch state, deployment listings, and screenshots, and several changed the subsequent actions. This specificity is more consistent with task-directed questioning than generic or ceremonial questioning. Some requests are brief and operational, but the consequential challenges are independently grounded in visible state. *This is a preliminary signal, not a definitive judgment of intent.*

## 6. CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
A05378802,Komal Adhikari,SCRUM-92,2,3,2,3,7,5,2,7,5,2,0,2026-11-13
```
