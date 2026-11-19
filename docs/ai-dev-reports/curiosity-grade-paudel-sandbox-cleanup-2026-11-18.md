# Curiosity Grade

## 0. Metadata
- Student: Kripa Paudel  
- Student ID: dpq18  
- Assignment: Clean up sandbox resources abandoned after a worker crash  
- Report date: 2026-11-18

---

## 1. Executive Summary (for grader triage)

Kripa implemented SCRUM-149 end-to-end: a reconciliation system that identifies and safely removes abandoned Docker resources on worker restart. The work spans 8 commits (ownership tracking, lifecycle tracking, identification, removal, worker integration, crash-scenario testing, and documentation), resulting in 57 passing tests with zero regressions. The student demonstrated critical thinking with two incisive challenges: asking why the removal operation is idempotent, and asking what happens to FAILED executions—the second question exposed a potential gap in design reasoning that warranted detailed clarification. The student also probed a build error (branch confusion) by asking for understanding of the fix approach rather than accepting it passively.

---

## 2. Curiosity Rubric

### (i) Clarification / requests for detail
**Score: 2** (Substantive)

**Evidence & depth:**
> "How did you fix it. How can cherry picking done here" (Turn 3)
> "Simplify the sandbox_lifecycle.py code logic to me" (Turn 15)
> "So it checks all the past history or just the recent one?" (Turn 16)

The student asks for clarification across multiple dimensions: understanding a git workflow, requesting code explanation in plain English, and following up on a previous answer to verify scope. These are substantive requests that scope the answer wanted and engage with the AI's reasoning.

**Events: 6** (Depth 2: 3 | Depth 1: 3)

---

### (ii) Challenge / skepticism [PRIORITY]
**Score: 3** (Incisive)

**Evidence & depth:**
> "Why is it idempotent" (Turn 20)
> "What handles the FAILED executions then?" (Turn 21)

The first question tests a correctness claim by asking the AI to justify it. The second question is incisive: it identifies a potential gap in the design. The student is asking: if reconciliation only settles PENDING executions, what happens to execution records that are already FAILED? This tests whether the system design is logically complete and coherent. The AI's clarification reveals that FAILED executions' *containers* get removed even though their *records* aren't re-settled—a subtle distinction the student's question exposed.

**Supporting evidence:** Evidence Appendix shows all 57 tests passed without manual discovery of failures, demonstrating verification via test suite.

**Events: 2** (Depth 3: 1 | Depth 2: 1)

---

### (iii) Why / tradeoffs
**Score: 0** (Not observed)

**Reasoning:**
The student approves plans that include detailed "Design Tradeoffs & Alternatives" sections (e.g., "Idempotent: query-based, not action-based" with explanation of why). The student does not, however, probe these tradeoffs themselves or ask why one alternative was chosen over another. No events where the student asks "why did you choose X over Y?" or "what about alternative Z?" This absence may reflect expertise (the tradeoff analysis in the plans is thorough) or simple division of labor (student approves plans, then moves to implementation). Either way, no observable probing of design philosophy.

**Events: 0**

---

### (iv) Error-response behavior [PRIORITY]
**Score: 2** (Substantive)

**Evidence & depth:**
> "Make a branch for scrum 149 first. this commit sits on 148" (reported error)
> "How did you fix it. How can cherry picking done here" (probed the fix)

When the student discovered that commits were on the wrong branch, they reported it and then asked for understanding of the fix approach (cherry-pick + reset). Rather than accepting "here's the command," the student asked "how can cherry picking be done here," indicating they wanted to learn the technique, not just execute it.

**Error episodes: 1 (PROBED 1, ACCEPTED 0, LOOPED 0)**

Depth of probing: **Substantive.** The student engaged with the fix mechanism rather than passively accepting it. Other errors (docker_backend approach, test fixtures, database setup) were not reported by the student—they were silently adapted during implementation—so they do not appear as error episodes.

---

## 3. Notes for the grader (descriptive, not evaluative)

**Where curiosity concentrated:**
- Dimension (ii) is the strongest signal: two explicit challenges, one incisive. The student is thinking about design coherence and testing claims.
- Dimension (i) shows secondary engagement: requests for clarification span multiple layers (git, code, conceptual scope), suggesting the student is building understanding rather than accepting surface explanations.

**Where the student worked by approval:**
- Dimension (iii) reflects that the student approved detailed plans but did not dispute or probe the design tradeoffs within them. This may indicate confidence in the planning phase or simply a preference to move to implementation; it is not a signal of incuriosity.
- Many turns are brief approval ("Yes proceed with next commit"), which is consistent with a student who has decided to trust the AI's planning and move forward with execution. This is pragmatic rather than incurious.

**Verification approach:**
- The Evidence Appendix shows the student checked each commit via test runs. All 57 tests passed. This is verification by execution, not by manual review or questioning—complementary to the challenge-based curiosity scores.

---

## 4. AI Sycophancy — No grade impact

**Flattery/over-praise:** None observed. The AI's explanations are technical and direct, without excessive praise of the student's questions or decisions.

**AI caving to incorrect challenges:** No instances. When the student challenged the design by asking "What handles the FAILED executions then?", the AI correctly held ground and provided a detailed, coherent explanation of why the design is sound (FAILED executions' containers still get removed; their records don't need re-settling). This is correct reasoning, not capitulation.

**AI correctly holding or reversing on challenge:** The response to the FAILED execution question demonstrates correct reasoning—the AI explains the distinction between execution records and resource cleanup, which is substantively correct and shows the student's question actually improved the clarity of the design explanation.

**Overall:** No sycophancy; the AI engages with challenges directly and correctly.

---

## 5. Performativity (preliminary)

The student's questions show **specificity, engagement, and substantive concern:**

- **Specific to implementation:** "How can cherry picking done here?" and "So it checks all the past history or just the recent one?" target concrete implementation details, not vague concepts.
- **Follow-up shows engagement:** The question "So it checks all the past history or just the recent one?" is a follow-up that tests the previous explanation, indicating the student is working through the logic.
- **Design probing, not gotcha questions:** "What handles the FAILED executions then?" is a real design question that improves the system's clarity, not a trick question.
- **Questions align with implementation priorities:** Idempotence, lifecycle scope, and design completeness are all critical to this system; the student's questions match the engineering concerns.

**Assessment:** This is a preliminary signal, not a definitive judgment of intent. The questioning pattern suggests substantive curiosity focused on understanding and verifying the design, rather than performative or surface-level questioning.

---

## 6. Copy-pasteable CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
dpq18,Kripa Paudel,Clean up sandbox resources abandoned after a worker crash,2,3,0,2,6,2,0,1,1,0,0,2026-11-18
```

---

## Summary

**Dimension (ii) Challenge/Skepticism is the strong signal:** Kripa asked two challenges, one of which (FAILED execution handling) is incisive and exposed a subtle gap in the system's design reasoning. This demonstrates critical thinking and design verification.

**Dimension (i) Clarification is secondary:** Substantive requests for understanding across git, code explanation, and design scope.

**Dimension (iii) Why/Tradeoffs is not observed:** No probing of design alternatives, though detailed tradeoff analysis was present in approved plans.

**Dimension (iv) Error-response is substantive:** When encountering a build error, the student probed the fix mechanism rather than accepting it passively.

