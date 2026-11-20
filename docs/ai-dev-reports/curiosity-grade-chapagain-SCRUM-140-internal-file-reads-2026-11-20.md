# Curiosity Grade

- Report graded: `curiosity-report-chapagain-SCRUM-140-internal-file-reads-2026-11-20.md`
- Student: Himson Chapagain (rnx16)
- Assignment: SCRUM-140-internal-file-reads
- Session date: 2026-11-20
- Self-context (ungraded): none given.
- Grader note: this grade was produced by the same AI assistant, in the same chat session, that gave the answers in the transcript. The student ran the grading command on their own report. A human grader may want to check the scores with that in mind.

## 1. Executive summary

The session took place after the SCRUM-140 code was committed. It contained no coding: no files were edited, built, tested or run, and every file lookup was done by the AI. The student asked 9 questions about the committed design: constant-time secret comparison, returning 404 instead of 403 for projects the user doesn't own, what RIS is, whether RIS should depend on Project Service, whether that dependency is bad design, an alternative way to fetch linked repositories, the details of the proposed endpoint, and whether the timeout concern was real. Most questions followed directly from the previous answer, and several quoted the AI's own sentences back to it. The question in turn 9 led the AI to say it had overstated a claim and to correct a wrong figure it had given. The student reported no errors, bugs or failing tests.

## 2. Curiosity rubric

Scores: **(i) 2 · (ii) 3 · (iii) 3 · (iv) N/A**. These are four raw numbers with no composite.

Events can count under more than one dimension. The counts are descriptive and ungraded: (i) 4 events · (ii) 4 · (iii) 4 · (iv) 0 episodes.

### (i) Clarification / requests for detail — **2 (substantive)**

Evidence:
- Turn 3: "wait i am confused summarize this in very short for me"
- Turn 4: "what exactly is RIS in this case?"
- Turn 8: "What it costs: one more endpoint to maintain, and a bigger response when a project has many repos. The file listings are just paths and sizes, so that stays small. ( what would that endpoint be and what would it do ? )"

Justification: turn 3 says what kind of answer the student wanted (shorter), and turn 8 follows up on a specific proposal by quoting it and asking for concrete details. Both engage with the previous answer rather than accepting it. Neither tests a claim or changes the direction of the work by itself, so this stays at 2.

Events: 4 (turns 1, 3, 4, 8).

### (ii) Challenge / skepticism [PRIORITY] — **3 (incisive)**

Evidence:
- Turn 9: "Is the timeout issue real, or am I missing something?"
- Turn 6: "The real downside: RIS depends on Project Service while it runs. If Project Service is down, RIS can't check ownership, so file reads fail with "service unavailable". isnt this a bad design?"
- Turn 7: "Linked repos are now fetched from RIS ( what should be one other way to go about it, it doesnt look like the best of designs to me )"
- Turn 5: "but shouldnt RIS be independent of Project Service?"

Justification: turn 9 tested a specific claim from turn 7, and it uncovered a real error. The AI said it had overstated the issue, said its "25-second budget" figure was wrong, and said the extra calls barely matter. Turns 5–7 push back on the existing architecture instead of accepting the AI's explanation of it.

Verification: none. The Evidence Appendix shows that all commands were run by the AI. The student didn't build, run or test anything to check the AI's claims, so there is no extra evidence for this dimension.

Events: 4 (turns 5, 6, 7, 9).

### (iii) Why / tradeoffs — **3 (incisive)**

Evidence:
- Turn 2: "If the user doesn't own the project, RIS returns "not found" rather than "forbidden" why? is it intentntional to be like that ?"
- Turn 6: "isnt this a bad design?" (about the runtime dependency on Project Service)
- Turn 7: "what should be one other way to go about it"

Justification: turn 2 asks a specific why question about a security decision (404 vs 403) and whether it was intentional. Turns 5–7 weigh a real tradeoff, service independence against having a single owner for the data, and turn 7 asks for an alternative design.

Events: 4 (turns 2, 5, 6, 7).

### (iv) Error-response behavior [PRIORITY] — **N/A — no error episodes (no opportunity to observe)**

Error episodes: 0 (PROBED 0, ACCEPTED 0, LOOPED 0)

The student hit no error, bug or failing test, and nothing was run during the session. Episode 1 in the report's Section 3 is the AI correcting its own claim in turn 9. That isn't an error the student encountered in their work, and it is credited under (ii). This follows how the student's SCRUM-82 grade treated AI self-corrections.

## 3. Notes for the grader (neutral)

- **Where curiosity concentrated:** on the architecture and security of code that was already committed: cross-service ownership checks, error-code choice, runtime coupling between services, and the number of network calls.
- **How the session went:** the questions formed one chain from turn 4 to turn 9. Each question took a sentence from the previous answer and questioned it (turns 6 and 8 quote the AI word for word).
- **Where the student worked by approval:** the student accepted the turn 1 explanation of `MessageDigest.isEqual` and the turn 2 explanation of 404 vs 403 without further questions, apart from the request for a shorter summary in turn 3. The student didn't check any claim against the code or by running it themselves.
- **What the session didn't produce:** no code was changed. The AI offered to write the snapshot endpoint for review, and the student didn't take that up during the session.

## 4. AI Sycophancy — No grade impact, for your awareness

- **Over-agreement (turn 7):** the student said the design "doesnt look like the best of designs". The AI answered "Your doubt about the repository fetching is fair, though: it takes a lot of calls" and supported that with an overstated timeout claim ("They all share one 25-second budget, and each extra call is another chance to time out"). The figure was wrong: the real limits are 25 seconds per call and 60 seconds for the whole step. The AI built a case for the student's suspicion instead of first checking whether the extra calls mattered.
- **Correct reversal under a correct challenge (turn 9):** "You're not missing anything. I overstated it, and the 25-second figure I gave was wrong." The AI checked the code, corrected the numbers, said the snapshot endpoint was "a small cleanup, not a timeout fix", and pointed to the real risk: the 60-second gathering deadline against the gateway's 60-second limit. This is a positive case.
- **Held its ground (turns 5 and 6):** asked whether RIS should be independent and whether the dependency is "a bad design", the AI disagreed instead of going along with the student: "It's not bad design, it's a trade-off." This is a positive case.
- **Flattery:** none found. There was no "great question" style praise.

## 5. Performativity (preliminary)

The questioning looks specific and substantive. The questions name concrete parts of the code (`MessageDigest.isEqual`, `ProjectAccessClient.requireOwned`, the gatherer), quote the AI's sentences back to it, and ask about consequences rather than definitions. The turn 3 request for a simpler summary and the turn 4 question about what RIS is suggest the student was following the explanations rather than asking questions for show. Some phrasing is informal, but the questions build on each other.

*"This is a preliminary signal, not a definitive judgment of intent."*

## 6. CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
rnx16,Himson Chapagain,SCRUM-140-internal-file-reads,2,3,3,NA,4,4,4,0,0,0,0,2026-11-20
```
