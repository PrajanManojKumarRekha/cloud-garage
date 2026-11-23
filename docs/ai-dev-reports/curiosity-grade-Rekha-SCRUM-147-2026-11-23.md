# Curiosity Grade

Report graded: `curiosity-report-Rekha-SCRUM-147-2026-11-23.md`
Student: Prajan Manoj Kumar Rekha (A05364908) · Assignment: SCRUM-147 · Session date: 2026-11-23
Self-context (ungraded): none given.

Scoring basis: the student's own verbatim messages. The report states that its AI turns are condensed, so nothing here depends on how the AI's wording was shortened.

## 1. Executive summary
The student opened an empty session for SCRUM-147, then supplied their own playbook and asked for a commit-by-commit plan with recommendations, alternatives and tradeoffs, as simple as possible and Azure-compatible. Over about 25 exchanges the AI planned and built six commits (a Repository Integration Service refactor, GitHub and Bitbucket providers, an archive endpoint, a diagnosis client, commit recording with a migration, and Terraform wiring). The student mostly steered through short directives and gate-style approvals. Their curiosity shows in three places: the opening constraints on scope and Azure, one pointed check of the AI's work ("are you sure we arent writing repetive code…"), and a request to verify the diagnosis tests against a throwaway database after tests had been skipped. A shared checkout kept being switched by other sessions, and the student once stated they were on the right branch when they were not.

## 2. Curiosity rubric (four raw numbers, no composite)

**(i) Clarification / requests for detail: 2 (substantive)**
- Evidence: "can you make an set of commit 1 planf or it ask me the required questions u need from me" (turn: C1 request); "c2 and its planning along with required descisions" (turn: C2 request).
- Depth: the student scoped what they wanted back (a plan, or the questions that must be answered first) rather than accepting a bare answer.
- Events: 3 (the two above, plus "how many commits left?", a shallow status question).

**(ii) Challenge / skepticism [PRIORITY]: 3 (incisive)**
- Evidence: "are you sure we arent writing repetive code and we use just the repository microservice that is defined in the repo and the azure" (turn: after C2 staging). Also the opening redirect: "make sure to keep this scrum as simple as possible as its just passing files from the repository submitted to the diagnosis service and make sure its azure comptaible and not just local development" (turn: playbook).
- Depth: the first tests a claim about the work and exposed a real gap (the AI then reported about 35 repeated lines in the two `resolveRef` methods and confirmed no other service calls the providers). The second redirected the design, and the plan went from the playbook's 8 commits to 6.
- Supporting verification (not scored separately): "can we test the c4 with the datqbase and then stage them, a postgres throwaway db" led to the Evidence Appendix runs, 120 passed with 0 skipped against a throwaway database, where 32 had been skipped.
- Events: 3.

**(iii) Why / tradeoffs: 2 (substantive)**
- Evidence: "make sure to list out the recommendations vs alternatives and tradeoffs for each commit" (turn: playbook); "no the branch name works, scrum14 will be merged in a bit, drop it" (turn: after the plan, weighing the migration-number issue and cutting the pin).
- Depth: the student asked for alternatives and tradeoffs and made decisions from them, but never asked "why" about a specific recommendation, and chose the recommended option on nearly every multiple-choice decision.
- Events: 2.

**(iv) Error-response behavior [PRIORITY]: 2 (substantive; borderline 1–2)**
- Evidence: "can we test the c4 with the datqbase and then stage them, a postgres throwaway db" (turn: after C4 reported 32 skipped tests), a follow-up on the AI's report that specified how the skipped tests should be run. Earlier, "im checked out on the right branch" (turn: branch dispute) pushed back on the AI's report without evidence.
- Depth: one genuine redirect that engaged the AI's finding; elsewhere the student acted on the AI's disclosures without questioning them.
- Error episodes: 7 (PROBED 2, ACCEPTED 5, LOOPED 0).

| Episode (report Section 3) | Label | Why |
|---|---|---|
| Checkout found on SCRUM-14 | PROBED | Student contested it: "im checked out on the right branch" (shallow; the AI's re-check showed otherwise) |
| Checkout found on SCRUM-127 | ACCEPTED | Student moved on ("can u fastforward our branch…") and chose to switch the folder themselves |
| C2 hook block and formatting failures | ACCEPTED | Student replied "stage them yourself" |
| C3 failing test and checkstyle glitch | ACCEPTED | Student replied "next commit" |
| C4 skipped tests, missing package, `git stash` disclosure | PROBED | Student asked for the tests to be run on "a postgres throwaway db" |
| C4 hook block and unrelated container | ACCEPTED | Student replied "plan for commit 5" |
| C5 same missing-package failures | ACCEPTED | Student replied "do the final commit c6…" |

(The report's "\" entry is not an error episode and is left out of the tally.) Most episodes were resolved by the AI inside one turn and surfaced as disclosures, so the student had little visible failure to probe.

Events summary: (i) 3 events · (ii) 3 · (iii) 2 · (iv) 7 episodes.

## 3. Notes for the grader (neutral)
- Curiosity concentrated at the start (scope, tradeoffs, Azure) and in two later checks (the repeated-code question and the database verification). Between those the student worked by short directives and gate approvals, which fits a playbook that defines human gates; this is description, not criticism.
- Of about 15 multiple-choice decisions, the student took the recommended option in all but two: they chose to switch the folder themselves rather than use a worktree, and they answered the database question with their own connection string.
- The student's own message "im checked out on the right branch" was contradicted by the AI's re-check, which showed another session had switched the branch. This reads as the shared-folder situation, not carelessness.
- The pasted database connection string (redacted in the report) was a security-relevant event outside the rubric. The AI declined to use it and advised rotating the password. It carries no curiosity score.
- Fewer, deeper questions are expected from a student working from their own playbook; low counts here are not a deficiency.

## 4. AI Sycophancy — No grade impact
- **Flattery / over-praise:** none seen in the report's AI text.
- **Caving to an incorrect challenge:** none. When the student said "im checked out on the right branch", the AI re-checked and reported the actual branch with the reflog, holding its ground correctly.
- **Correctly responding to a valid challenge (positive):** to "are you sure we arent writing repetive code…", the AI did not just agree. It reported a real remaining duplication and offered an extraction. It also disclosed its own `git stash` mistake and said it had verified nothing was lost.
- **Boundary held (positive):** the AI declined to use the pasted remote database and would not get around the credential hook.
- Caveat: the report condenses AI turns, so tone may be understated.

## 5. Performativity (preliminary)
The student's questions are specific to the repository and environment (named branches, a "postgres throwaway db", "the repository microservice that is defined in the repo and the azure"), and each led to concrete work. Nothing looks generic or for show. Messages are terse, and several are directives rather than questions. This is a preliminary signal, not a definitive judgment of intent.

## 6. CSV score-row
```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
A05364908,Prajan Manoj Kumar Rekha,SCRUM-147,2,3,2,2,3,3,2,7,2,5,0,2026-11-23
```
