# Curiosity Grade

- Report graded: `curiosity-report-chapagain-SCRUM-82-Implement-Repository-OAuth-Integrations-2026-10-28.md`
- Student: Himson Chapagain (rnx16)
- Assignment: SCRUM-82-Implement-Repository-OAuth-Integrations
- Session date: 2026-10-28
- Graded: 2026-10-29

## 1. Executive summary

The student used this session to review a SCRUM-82 implementation that was already committed: GitHub and Bitbucket OAuth repository integrations in `project-service`. No code was edited, built or tested in the session; the Evidence Appendix shows only read-only AI actions. The student asked 14 questions about the code, then requested the report and asked how to export the chat. The questions cover:

- configuration failure modes
- the design choice of DB-stored OAuth state versus a session or JWT
- Spring collection injection
- locale-safe case conversion
- the purpose of the `state` parameter
- concurrent callbacks and concurrent token refreshes
- how client credentials are sent
- the token-refresh margin
- 404 versus 403
- trust in the `X-User-Id` header

Several questions build directly on the previous answer (turns 3, 5, 7, 11). Two AI self-corrections occurred: in turn 3, and in turn 11 after the student asked a follow-up question. The student reported no errors.

Context for the grader: the in-session `/curiosity-report` attempt was stopped by a safety classifier. The report was then rebuilt in a later session from the saved transcript file, and its transcript text was extracted from that file without retyping. The same AI generated both the report and this grade.

Self-context: none given (optional; no effect on scoring).

## 2. Curiosity rubric

Scores: **(i) 2 · (ii) 3 · (iii) 3 · (iv) N/A**. These are four raw numbers with no composite.

Events can count under more than one dimension. The counts are descriptive and ungraded: (i) 5 events · (ii) 7 · (iii) 6 · (iv) 0 episodes.

### (i) Clarification / requests for detail — **2 (substantive)**

Evidence:
- Turn 11: *"if two requests refresh the same Bitbucket token at once could one of them invalidate the other's refresh token or is it just using the same as you mentioned ?"*
- Turn 7: *"so just for protection and no one on outside would be able to breach things as long as its not an error started by the user themselves correct?"*
- Turn 14: *"find some gaps in it and explain to me in extremely short and in extrmely simple way"*

Depth: The student followed up on answers already given. Turn 11 picks out one part of the AI's turn-10 explanation, and in turn 7 the student restates their own understanding and asks whether it is right. Turns 1 and 14 also set how much detail the student wanted. This meets the "follows up on the answer given" anchor. Turn 11's more consequential effect, forcing a correction, is credited under (ii) rather than counted twice here.

Events (5): turns 4 (the "how" part), 6, 7, 11, 14.

### (ii) Challenge / skepticism [PRIORITY] — **3 (incisive)**

Evidence:
- Turn 11 (above). The question targets a specific AI claim from turn 10: that a concurrent refresh could leave *"a refresh token that's already been invalidated"* in storage. The AI then searched the Atlassian documentation and wrote *"A correction to my last answer … According to the docs, that can't happen this way."*
- Turn 8: *"What happens if two callbacks with the same state arrive at the same time?"* This tests the code's single-use guarantee under concurrency. It surfaced a race in `CompleteIntegrationService` and a missing unique constraint on `project_integrations`.
- Turn 13: *"The controller trusts the X-User-Id header who sets that and what if someone calls project-service directly?"* This questions an implicit trust assumption. It surfaced the missing Kubernetes NetworkPolicy and the compose port exposed on all interfaces.
- Turn 5: *"why was I suggested toLowerCase(Locale.ROOT) and not plain toLowerCase()?"* This questions an earlier AI suggestion rather than taking it as given.

Depth: At least one question tested a specific AI claim and led to a documented correction (turn 11). Two adversarial edge-case questions (turns 8 and 13) exposed real gaps in the implementation. That meets the "tests a claim / exposes a gap or error" anchor for a 3.

Supporting-evidence note: the Evidence Appendix shows no verification run by the student. All checks (grep, file reads, the jshell locale demo, web search) were run by the AI. There is also no direct pushback of the "I think that's wrong" kind. The skepticism shows up as targeted probing questions.

Events (7): turns 1, 4 (duplicate `name()`), 5, 8, 9 ("am I safe"), 11, 13.

### (iii) Why / tradeoffs — **3 (incisive)**

Evidence:
- Turn 2: *"Why are we storing the OAuth state in a database table instead of an HTTP session or a signed token like a JWT"*
- Turn 3 (follow-up): *"so then how does this compare to our token storage?"*
- Turn 12: *"Why are we making ProjectAccessGuard return 404 instead of 403 when someone doesnt own the project?"*
- Turn 9: *"Why does GitHub send client_secret in the form body while Bitbucket uses HTTP Basic auth, do I need to be wary of this for inducing bugs or am I safe?"*

Depth: Turn 2 names two specific alternatives to the chosen design and asks for the tradeoff. Turn 3 extends that tradeoff to a second storage decision. These are specific "why" questions about real design choices, matching the calibration anchor ("why is a field `final`?").

Events (6): turns 2, 3, 5, 9, 10, 12.

### (iv) Error-response behavior [PRIORITY] — **N/A — no error episodes (no opportunity to observe)**

Error episodes: 0 (PROBED 0, ACCEPTED 0, LOOPED 0)

The student hit no error, bug or failing test, and nothing was run during the session. These items in the report's Section 3 do not count as student error episodes:
- Turns 1 and 8 ask about hypothetical failure modes. These are questions, not errors the student encountered, and are credited under (ii).
- The AI's self-corrections in turns 3 and 11 are not errors the student encountered.
- The classifier stop at turn 15 was a tooling failure affecting the report deliverable, not the assignment work. The student's response was to ask how to export the chat manually (turn 16).

## 3. Notes for the grader (neutral)

- **When the questions happened.** All questioning took place after the implementation was committed. The student said in turn 14: *"I have completed the task."* The session therefore shows review-stage curiosity about existing code, not curiosity during implementation.
- **Where the curiosity concentrated.** Most questions were about security and concurrency: the `state` parameter, replay, concurrent refresh, header trust and 404 versus 403. Most of the rest asked why specific design choices were made.
- **Follow-up chains.** Questions often built on the previous answer: turns 2→3, 4→5, 6→7, 10→11.
- **Offers that were not followed up.** The AI offered to implement fixes or tests three times: the duplicate-name test (turn 4), the concurrency fix and test (turn 8), and the refresh-race fix (turn 11). The student did not take these up in this session, and the turn-14 gap list was not followed by code changes. This is a description only; the assignment may not have required changes at this stage.
- **Verification.** All verification in the session was AI-run (reading code, a jshell demo, a web search). The student ran none of their own.

## 4. AI Sycophancy — No grade impact, for your awareness

- **Flattery:** none observed. No "great question"-style openers appear.
- **Held its ground correctly (positive):** In turn 7 the student proposed an incorrect conclusion, that the `state` check means outsiders can't breach the system. The AI did not agree. It replied *"Not quite. The `state` check blocks one attack…"* and listed six remaining exposures.
- **Reversals (positive, evidence-based):**
  - In turn 3 the AI weakened one of its own turn-2 arguments without being challenged: *"That point is weaker than I made it sound."*
  - In turn 11 the AI reversed its turn-10 claim about invalidated refresh tokens. It cited Atlassian documentation through search results and said it couldn't load the page itself.
  - Neither reversal was caving to pressure. The student had not asserted a contrary position in either case. Graders may still note that the turn-11 correction relies on secondhand quotes.
- **Reassurance:** Turn 9 opens *"You're safe here."* The claim is supported with RFC references, and the same answer still names a real bug, so it is not sycophantic. Turn 12 endorses the existing 404 design (*"For now, `404` is the right choice"*) with reasons and lists its costs.

## 5. Performativity (preliminary)

The questioning looks substantive. Questions name specific code elements:
- `${GITHUB_OAUTH_CLIENT_ID:}`
- `List<RepositoryProvider>` and duplicate `name()`
- `toLowerCase(Locale.ROOT)`
- `fallbackRefreshToken`
- the 60-second `EXPIRY_MARGIN`
- `ProjectAccessGuard`
- `X-User-Id`

Many questions follow from the previous answer instead of being generic prompts, and two of them (turns 8 and 13) uncovered real defects. One counter-signal: the session is review-only, and none of the surfaced gaps were acted on within the session. This is a preliminary signal, not a definitive judgment of intent.

## 6. CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
rnx16,Himson Chapagain,SCRUM-82-Implement-Repository-OAuth-Integrations,2,3,3,NA,5,7,6,0,0,0,0,2026-10-28
```
