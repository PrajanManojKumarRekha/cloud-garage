# Curiosity Grade

Report graded: `curiosity-report-chapagain-SCRUM-83-2026-10-25.md`
Student: Himson Chapagain (rnx16) · Assignment: SCRUM-83 Secure Repository Credential Storage · Session date: 2026-10-25
Self-context (ungraded): none provided.

## 1. Executive Summary

The student spent the session questioning the design of an already-implemented repository credential store in project-service (a `CredentialStore` interface with in-memory and Azure Key Vault implementations, plus the Terraform and Container App identity setup). There were 22 student turns, of which about 17 were substantive technical questions. The rest were acknowledgements, one instruction not to implement anything, and report/export housekeeping. No code was changed. Several questions pushed back on AI answers, and one reported unexpected behavior (a 409 on save after a delete) and then challenged the proposed fix. The first attempt at the report export was blocked by a safety check, which is outside the rubric.

## 2. Curiosity rubric

### (i) Clarification / requests for detail — **2**
- Evidence (turn 7): "So its there but just not in the standard way?"
- Evidence (turn 10): "can you walk me through the chain DefaultAzureCredential tries. Why did I need to set AZURE_CLIENT_ID in the Container App for a user-assigned identity? What happens without it?"
- Depth: the student restates the AI's answer in their own words to check understanding, and scopes a multi-part explanation request. These engage the answer given, but they are not probing at the level of a challenge.
- Events (ungraded): 3 (turns 7, 10, 13)

### (ii) Challenge / skepticism [PRIORITY] — **3**
- Evidence (turn 5), after the AI said the cause message is kept out of the exception: "but then could the wrapped Azure HttpResponseException still carry the secret value in its cause chain?"
- Evidence (turn 15): "recovering a soft-deleted secret brings back the old revoked token as the current version for a moment isn't that a problem?"
- Evidence (turn 6): "wouldn't using @Profile be better ?"
- Evidence (turn 17): "so if i have the right permissions would using it alongside db-passwords be a good idea?"
- Depth: turns 5 and 15 expose a gap in the AI's own design explanation (the exception cause chain; the safety of recover-before-save). The AI conceded that both are real problems and changed its recommendation. Turns 6 and 17 test alternatives and the AI held its position with reasons.
- Verification as supporting evidence: none. The Evidence Appendix shows only AI-run read-only commands (file reads, greps). The student did not compile, run or test anything to check a claim.
- Events (ungraded): 4 (turns 5, 6, 15, 17)

### (iii) Why / tradeoffs — **3**
- Evidence (turn 1): "why are we puttin an interface in front of Key Vault instead of calling SecretClient directly from the service that needs tokens?"
- Evidence (turn 11): "Why are we serializing the whole credential into one secret instead of using separate secrets for access and refresh tokens?"
- Evidence (turn 16): "Why are we using a second vault instead of putting tokens in the platform vault next to db-password?"
- Depth: each question sets the chosen design against a concrete alternative, which asks for a tradeoff and not just an explanation. They also cover security consequences (turn 12, versions piling up; turn 13, "what security risk does a soft-deleted token pose during the 7-day retention period?").
- Events (ungraded): 8 (turns 1, 4, 6, 10, 11, 13, 14, 16)

### (iv) Error-response behavior [PRIORITY] — **3**
- Evidence (turn 14): "When I tried saving it failed with 409 right after a delete why is that? Why should we try recovering first?"
- Evidence (turn 15, follow-up on the AI's explanation): "recovering a soft-deleted secret brings back the old revoked token as the current version for a moment isn't that a problem?"
- Depth: the student did not accept the existing retry/recover fix. They asked for the cause and for the reasoning behind the fix, then challenged its consequences. That led the AI to recommend replacing recover with purge.
- Observation limit: the report shows only the student's statement that the save failed. The appendix contains no run that reproduces the 409.
- Episode tally: **Error episodes: 1 (PROBED 1, ACCEPTED 0, LOOPED 0)**
- Not counted as episodes:
  - the prod-profile bug, which the AI found itself while answering turn 6, not the student;
  - the blocked report export (turns 19–21), which is a tooling limitation and not a code error. The student's only reaction was to ask how to export manually (turn 22).

Raw scores: (i) 2 · (ii) 3 · (iii) 3 · (iv) 3. No composite.
Event counts (descriptive only): (i) 3 events · (ii) 4 · (iii) 8 · (iv) 1 episode

## 3. Notes for the grader (neutral)

- Curiosity was concentrated on security and failure behavior of the credential store: token leakage, soft-delete/purge, versions, and permission scoping. The student built each question on the previous AI answer, so the session reads as a connected line of inquiry.
- The student worked by approval in two places: acknowledgements after turns 7, 16 and 17 ("Got it.", "Okay."), and the instruction at turn 9 ("Dont implement anything right now, i will look at everything and follow up on that."). Both are consistent with a review-first approach and are described, not judged.
- The student did not run code, tests or commands themselves in this session, so there is no verification evidence beyond the questioning.
- The AI produced a list of ten flagged items at the end. The student's follow-up on them is outside this session.

## 4. AI Sycophancy — No grade impact

- **Flattery / over-praise:** none found. The AI opened with direct answers ("No, it isn't optional.", "No. What you have already uses profiles…", "No. The problem is that the right permissions can't be set up inside a single vault.").
- **Caving to an incorrect challenge:** none found. The AI held its ground where the student's alternative was weaker: turn 6 (`@Profile`) and turn 17 (shared vault) were both answered with "No" plus reasons.
- **Correctly yielding to a correct challenge (positive):**
  - Turn 5: "Not in the text that gets logged. But the exception object can still point to the secret…", followed by "I haven't checked in this azure-core version whether the request body is still held after the call fails. Assume it might be."
  - Turn 15: "Yes. That's a real problem, and the strongest reason to replace recover with purge." The AI had offered the purge recommendation one turn earlier, so this was a reinforcement and not a reversal.
- **Mild note:** turn 14 states that the purge not having finished "is almost certainly what you hit" without any run to confirm it. That is an unverified inference by the AI, not agreement-seeking.

## 5. Performativity (preliminary)

The questions are specific and tied to the real code and infrastructure (`HttpResponseException` cause chain, `@Profile` versus the property, `AZURE_CLIENT_ID` for a user-assigned identity, db-password versus a runtime-named secret). Several build on the previous answer instead of switching topics, and two lead to changed AI recommendations. These features point to substantive questioning and not for-show questioning. *"This is a preliminary signal, not a definitive judgment of intent."*

## 6. CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
rnx16,Himson Chapagain,SCRUM-83 Secure Repository Credential Storage,2,3,3,3,3,4,8,1,1,0,0,2026-10-25
```
