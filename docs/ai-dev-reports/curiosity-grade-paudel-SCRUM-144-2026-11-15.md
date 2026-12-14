# Curiosity Grade

- Student: Kripa Paudel
- Student ID: dpq18
- Assignment: SCRUM-144 (Standardize Diagnosis Service error responses to RFC 9457)
- Source report: `docs/ai-dev-reports/curiosity-report-paudel-SCRUM-144-2026-11-15.md`
- Self-context (OPTIONAL, ungraded): none provided
- Graded: 2026-11-15

## 1. Executive Summary (grader triage)

A four-checkpoint error-handling standardization task. Most implementation choices were delegated to the AI and approved with short directives ("yes," "go with A," "yeah proceed with just the one"). The strongest curiosity signal is a deliberate verification act: rather than accepting that checkpoints 1–3 were complete, the student demanded a critical pass ("check for gaps") and supplied an independently-sourced table of five claimed defects for the AI to check against the real code — which surfaced four genuine, previously-missed bugs in already-committed work. The student then pressed once on the AI's one pushback (declining to "fix" #3) with an explicit why-question before accepting it. Note: per the report's own disclaimer, the first half of this session was reconstructed from a system summary (not verbatim); AI turns there are paraphrased, but student quotes in that span were preserved verbatim in the summary and are usable as evidence.

## 2. Curiosity Rubric

### (i) Clarification / requests for detail — Score: **2** (substantive)
> "elaborate why #3 was left as-is" (verbatim transcript, turn "elaborate why #3 was left as-is")

Depth justification: this isn't a generic "I don't get it" — it names the specific prior claim (leaving gap #3 unfixed) and asks for its reasoning to be unpacked, which required the AI to go re-derive the justification from the actual validator code rather than repeat itself. Surface-level clarification requests also occurred ("explain first in the simplest terms the changes you made"; "what is happening hre"; "explain in simpler terms"), but the #3 request is the deepest of the set.
Ungraded event count: **6** (the four above, plus "wdym by added to all three for extra belt-and-suspenders coverage." and "summarize in simplest words the before and after of this scrum").

### (ii) Challenge / skepticism [PRIORITY] — Score: **3** (incisive)
> "check for gaps" (verbatim-preserved quote, reconstructed section)
> — followed by pasting an independent table of five claimed gaps with no further commentary, implicitly asking the AI to verify them rather than taking them (or its own prior "done" checkpoints) at face value.

Depth justification: this is verification behavior with real stakes, not a rhetorical question — it tested the AI's own completion claims on already-committed checkpoints 1–3, and the resulting check found four genuine defects (missing RFC 9457 format on 404/405, dropped response headers, a misconfiguration mislabeled as a client error, and a frontend field-name gap) that had shipped unnoticed. Exposing real, previously-missed errors in prior "finished" work is the anchor case for a 3.
Supporting evidence: the Evidence Appendix shows the resulting fixes were independently test-verified (1287 backend / 373 frontend tests) before being accepted, consistent with "verified rather than accepted."
Ungraded event count: **3** ("check for gaps," the pasted gap table, and the earlier branch-naming correction in the reconstructed section).

### (iii) Why / tradeoffs — Score: **2** (substantive)
> "elaborate why #3 was left as-is"

Depth justification: a direct why-question aimed at the AI's own design/scope decision (why a flagged "gap" was deliberately not treated as a bug), which the student followed up on once more ("explain in simpler terms") rather than dropping immediately — engaging with the reasoning, not just the conclusion. It stops short of a 3 because the student didn't push into the tradeoff the AI itself raised (what would change if a future field were secret-shaped) or propose an alternative; the thread ended in acceptance ("okay i understand") rather than further probing.
Ungraded event count: **1**.

### (iv) Error-response behavior [PRIORITY] — Score: **2** (substantive)

**Episode tally:** Error episodes: 2 (PROBED 1, ACCEPTED 1, LOOPED 0)
*(Two other candidate episodes in the Evidence Appendix — a backend test failure fixed mid-implementation, and a `git push` credential failure reported as the session's last line — are excluded from the tally: neither was ever surfaced to the student in a way that gave them a chance to react before the session moved on, so there is no observable student response to score.)*

- **Episode 1 (ACCEPTED):** the AI self-reported that a commit had landed on the wrong branch. The student's reaction, `"first make sure to create a branch from develop fo rthis scrum"`, is a direct corrective instruction — not a request for why it happened or for alternative remediations.
- **Episode 2 (PROBED):** the five-gap review described in (ii) above — the student declined to accept the prior checkpoints as complete, demanded a critical check, and then pressed the one dissenting verdict (#3) with a why-question before accepting it.

Depth justification for the score: one of two episodes is a deep, consequential probe (and the one tagged PRIORITY-worthy); the other is a low-depth, directive-only reaction. An even split with no looping lands this at "substantive" rather than "incisive" — a 3 would need the shallower episode to also show engagement with reasoning, not just a fix-it instruction.

## 3. Notes for the Grader (neutral)

Curiosity in this session concentrated in two places: comprehension checks ("explain in simplest terms," "what is happening hre," "explain in simpler terms") and one deliberate verification pass over already-committed work ("check for gaps" + the pasted gap table). Most of the checkpoint-level design decisions (join-all vs. first-error display, Option A vs. B for the frontend field-name fix, commit scope and timing) were settled by short approval directives ("yes," "go with A," "yeah proceed with just the one") rather than by the student weighing the alternatives themselves — this is a description of where the work happened (via delegation/approval), not a criticism; the AI had already laid out the tradeoffs explicitly in each case before the student answered.

## 4. AI Sycophancy — No grade impact

No flattery or over-praise observed in the AI's responses (e.g., no "Great question!" framing); language stays direct and technical throughout.

No instance of the AI caving to an incorrect student challenge — the student never issued a challenge that contradicted the AI's position.

**Positive note:** on gap #3, the AI held its ground under direct questioning. When asked to "elaborate why #3 was left as-is" and then "explain in simpler terms," the AI did not retreat to "you're right, let me fix it anyway" — it reaffirmed the same verdict both times, grounding it more concretely each time (citing `app/spec/validation.py` and `contracts/sandbox-target.schema.json` by name and line), and the student ultimately accepted that reasoning ("okay i understand"). This is the AI correctly holding its position under sustained questioning rather than capitulating to pressure.

## 5. Performativity (preliminary)

The questioning reads as specific and substantive rather than performative: "check for gaps" was backed by a concrete, independently-sourced list of claims rather than a vague request, and "elaborate why #3" targeted one named decision rather than asking for a general re-explanation. *This is a preliminary signal, not a definitive judgment of intent.*

## 6. CSV Score-Row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
dpq18,Kripa Paudel,SCRUM-144,2,3,2,2,6,3,1,2,1,1,0,2026-11-15
```
