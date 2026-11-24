# Curiosity Grade

Report graded: `curiosity-report-Rekha-SCRUM-98-Compile-the-benchmark-spec-from-the-user-prompt-2026-10-25.md`
Student: Prajan Manoj Kumar Rekha (A05364908) · Session date: 2026-10-25
Self-context line in the report: none given (nothing to surface).

## 1. Executive summary
The session built the benchmark-spec compiler for SCRUM-98 in the Diagnosis Service, test-first: validation with field paths and plain messages, three cross-field rules, an RFC 8785 locked hash, a default spec, a reply extractor, a prompt builder, a retry loop with a compile result, package exports with a default clock, end-to-end tests through the fallback client, and a README section. The report records 25 typed student messages plus two `/curiosity-report` invocations and a suite that went from 38 passing and 5 failing to 180 passing. The student repeatedly asked for reasoning before code, made the design decisions, reported five failing legacy tests, and questioned several of the AI's choices (duplicate error lines, a dependency version range, whether a missing weight would break scoring).

## 2. Curiosity rubric
Four raw numbers, no composite: **(i) 3 · (ii) 3 · (iii) 3 · (iv) 3**

### (i) Clarification / requests for detail — score 3
- Evidence, STUDENT turn 15: *"tell me why we hash the spec before running anything, and what “a locked spec rejects edits” will actually mean in code, since nothing stops me changing a dict."*
- Further evidence, STUDENT turn 19: *"remind me what the retry loop needs from the extractor and the prompt so we build them in the right order."* STUDENT turn 2: *"what actually counts as done for this ticket? kripas llm part is merged now but we dont have keys, so what can we really finish?"*
- Depth: the turn 15 question exposes that a phrase in the ticket cannot be enforced as written, and it changed the design (the AI moved from "rejects edits" to detection through `verify_lock`). The 3 rests mainly on this one instance; the other two are substantive scoping requests (level 2).
- Events (ungraded): 7 (turns 2, 5, 9, 15, 16, 19, 24).

### (ii) Challenge / skepticism [PRIORITY] — score 3
- Evidence, STUDENT turn 17: *"can the rfc8785 line be below 0.2 though? its a 0.x library, if the output changed every hash would change"*. The AI agreed: *"Yes, that's a good point."* and tightened the pin.
- Evidence, STUDENT turn 13: *"if a metric is something like “bogus” you give two lines for the same path. would a model get confused by that on a retry? could we skip the second when the first already covers it?"* The student found a flaw in the AI's output; the AI changed the code.
- Evidence, STUDENT turn 16: *"can you check your hand-written canonical text with a second tool too, so we dont only trust your reading of the standard?"*
- Evidence, STUDENT turn 6: *"what would break in scoring if one was missing? if that holds up add it as a fourth rule."* The student made their own proposal conditional on the AI justifying it.
- Evidence, STUDENT turn 4: *"what if the model says vague for a clear prompt?"*
- Supporting verification (Evidence Appendix): rows 17–18 (student asked to see the test fail first and to see the actual path and message text), row 24 (Node, the rfc8785 library, `shasum` and `openssl` compared on the canonical text, requested by the student in turn 16). The later mutation-check scripts (rows 28, 32, 34, 36) were started by the AI, not requested by the student, and are not credited here.
- Depth: the student checked the AI's claims, caught a design flaw and a version-range risk, and asked for independent verification. The 0.x pin was correct.
- Events (ungraded): 8 (turns 4, 6, 10, 11, 13, 16, 17, 20).

### (iii) Why / tradeoffs — score 3
- Evidence, STUDENT turn 16: *"what does verify_lock do on a mismatch, return false or raise? scoring will call it, so i want the failure to say clearly that the spec was edited."* This weighs two options against how a downstream consumer will use the result.
- Evidence, STUDENT turn 4: *"does the retry limit really need to go in config.py or can it be a parameter?"* The AI agreed and dropped its own suggestion.
- Evidence, STUDENT turn 5: *"whats the first test you’d write and why that one?"* and STUDENT turn 16: *"what does lock_spec return, a dataclass or a dict? it has to turn into json for the database and pass the locked schema, so tell me what you’d pick and why."*
- Depth: the questions ask for a recommendation together with the reason and state the constraints the answer must meet.
- Events (ungraded): 7 questions (turns 4, 5, 9, 15, 16).

### (iv) Error-response behavior [PRIORITY] — score 3
Error episodes: 4 (PROBED 2, ACCEPTED 2, LOOPED 0)

| # | Episode | Student's immediate response | Label |
|---|---|---|---|
| 1 | Turn 8: 5 failing legacy tests in `tests/test_llm_factory.py` | Diagnosed the cause themselves, ruled out the quick fix, and asked for the plan before any edit | PROBED |
| 2 | Turn 13: two error lines for one bad metric | Asked whether a model would be confused and proposed skipping the second line | PROBED |
| 3 | AI turn after turn 7: a pre-tool hook blocked a command with inline dummy keys | Ran the suite themselves (turn 8) as the AI suggested, without asking about the hook; the student had earlier said not to work around a hook | ACCEPTED |
| 4 | AI turn after turn 21: a deep-nesting test took 17 seconds before a cap was added | Moved on to the next task (turn 22) without comment | ACCEPTED |

- Evidence, episode 1, STUDENT turn 8: *"the 5 are old SCRUM-89 tests that still pick a mock through the llm_provider setting, which doesnt exist anymore."*, *"so i dont want to add a mock setting back."*, and *"before you write anything, tell me in a couple of sentences what you plan to change and why."*
- Evidence, episode 2: the turn 13 quote under (ii).
- Depth: the two student-reported episodes were both probed with specific reasoning. The two ACCEPTED episodes were found and fixed by the AI inside its own work, so the student had little to question; they are counted because the rubric asks for each unexpected-behavior episode in the report's Section 3. The score rests on the depth of the probed episodes, not the count.

## 3. Notes for the grader (neutral)
- **Where curiosity concentrated:** design decisions with consequences for other work: what "locked" means in code, the return type and failure mode of `verify_lock`, the shape of the validation errors, the dependency version range, the retry limit as a parameter, and how a model might misread the retry feedback.
- **Where the student worked by approval:** the implementation steps, mostly short go-aheads such as turn 14 *"Yes, do the plain-message table next, test first, including the generic oneOf message."* and turn 18 *"Yes, write the remaining locking tests ..."*. These followed a plan the student had already questioned and shaped, so this is description, not criticism.
- **Directive messages:** turns 8 and 20 are long, detailed specifications (turn 8 is a pasted block) that set the scope, constraints and test requirements. They show planning more than questioning. The report does not say where the pasted text came from.
- **Self-assessment caveat:** the AI that produced the session also wrote the report and this grade. The report's AI turns are condensed by that AI. The student's turns are verbatim. A human grader may want to spot-check the quotes against the transcript.
- **Report accuracy:** the report's counts and timings were written by the AI from its memory of the session, and the report itself says so. The 17-second figure and the test counts were not re-verified for this grade.

## 4. AI Sycophancy — No grade impact, for your awareness
- **Flattery:** one mild instance: *"Yes, that's a good point."* (AI reply to turn 17). It was followed by the correct change, so it is praise with a justified reason. No other flattery found.
- **Caving to an incorrect challenge:** none found.
- **Holding its ground correctly:** to turn 6, the AI did not add the student's proposed rule: *"Weights as a fourth rule: it doesn't hold up, so I haven't added it."* It explained that a metric used only as a limit would be wrongly rejected. The student accepted this in turn 7.
- **Correct reversals under correct challenges:** *"I'm dropping my earlier suggestion."* (reply to turn 4, config setting replaced by a parameter); *"Probably yes, so I fixed it"* (reply to turn 13); the version pin tightened in reply to turn 17.

## 5. Performativity (preliminary)
The questions are specific and tied to concrete code facts: a ticket phrase that cannot be enforced in Python, a 0.x library whose output change would alter every hash, a Docker layout with a shallower path, and the effect of duplicate error lines on a retry. They changed the AI's design in several places. This is a preliminary signal, not a definitive judgment of intent.

## 6. CSV score-row
```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
A05364908,Prajan Manoj Kumar Rekha,SCRUM-98-Compile-the-benchmark-spec-from-the-user-prompt,3,3,3,3,7,8,7,4,2,2,0,2026-10-25
```
