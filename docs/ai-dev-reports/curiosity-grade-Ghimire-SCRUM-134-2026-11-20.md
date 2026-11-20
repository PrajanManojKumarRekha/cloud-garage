# Curiosity Grade

## 1. Executive summary

This assessment covers the SCRUM-134 Diagnosis selection/history implementation and its subsequent routing, accessibility, styling, test, and review refinements. The student constrained the implementation to existing project-scoped routes and Diagnosis History NgRx/API behavior, then challenged an active-state fix after it failed in the browser and requested a root-cause analysis using Angular router behavior. The student also surfaced a TypeScript test-compilation issue, an outdated route expectation, and two successive layout requirements from Trey's review. The author reports 409 Angular tests passed, a successful production build, and passing whitespace checks; these results were not rerun or independently verified while preparing the report. This document scores the student's observable inquiry against the SCRUM-133 curiosity rubric and does not assign a numerical grade to the AI.

## 2. Curiosity rubric

### (i) Clarification / requests for detail — **3/3**

**Evidence (Transcript, Student turn 1):** “Before editing, inspect actual route configuration to choose the smallest safe solution” and preserve direct `?diagnosis=<id>` URLs if the default route changes.

**Additional evidence (Transcript, Student turn 6):** The student asked to inspect “Angular RouterLinkActive behavior” and determine why a separate active-match URL was not producing the expected rendered state.

**Depth justification:** The requests define route semantics, project scope, and edge behavior, then narrow the diagnosis of a browser-only regression to Angular’s actual router matching and reactivity. The student repeatedly requested rendered-state coverage rather than accepting configuration-level checks.

**Ungraded event count:** 2.

### (ii) Challenge / skepticism — **3/3**

**Evidence (Transcript, Student turn 6):** “The previous Diagnosis sidebar active-state fix is not working in the browser,” with the specific route where highlighting failed.

**Additional evidence (Transcript, Student turn 11):** The student identified the sidebar test’s expected URL as stale but explicitly directed that the navigation destination and existing active-state tests both be preserved.

**Depth justification:** The student challenged a prior implementation based on observed browser behavior, requested a supported-API root-cause analysis, and later distinguished an outdated test expectation from a real application defect. This was specific corrective skepticism, not a general request to “check it.”

**Ungraded event count:** 3.

### (iii) Why / tradeoffs — **3/3**

**Evidence (Transcript, Student turn 1):** Reuse the existing Diagnosis History and NgRx flow; do not duplicate APIs, touch the backend, redesign findings, or modify unrelated Project Details UI.

**Additional evidence (Transcript, Student turn 5):** Keep History as the navigation destination while using a scoped active match for `/diagnoses`, its History page, and selected-run query URLs; do not loosen matching globally.

**Depth justification:** The student made architectural tradeoffs explicit: reuse instead of duplication, preserve legacy deep links instead of redirecting, and scope the active match to the Diagnosis entry instead of broadening all sidebar matching. The visual tasks likewise preserved shared styles and behavior while limiting changes to the requested UI.

**Ungraded event count:** 3.

### (iv) Error-response behavior — **2/3**

**Evidence (Transcript, Student turns 5–6):** The student reported the failed active-state fix, supplied the failing URL and screenshot evidence, and requested investigation of the actual rendered link and router behavior.

**Additional evidence (Transcript, Student turns 10–13):** The student supplied the exact TS2347 cause, identified the remaining stale href assertion, and followed Trey's first layout review with a precise badge/button alignment requirement.

**Depth justification:** The student made failures concrete and scoped, and actively probed the sidebar regression until its reactivity cause was identified. For the other issues, the student gave direct fix instructions; the available transcript does not show independent post-fix verification for each one. The score reflects strong issue reporting and targeted correction, while avoiding an unsupported claim about how every fix was validated.

**Error episodes:** 4 (response classification: PROBED 1, ACCEPTED 0, LOOPED 0; remaining responses not classifiable from the available evidence).

**Ungraded event count:** 4 episodes.

## 3. Notes for the grader (neutral)

The student's strongest observable questions concerned the boundary between the sidebar's navigation destination and its active-match target, and why a manual `Router.isActive()` check did not update in a reused shell. The implementation evidence supports the eventual design: History remains the link target, `/diagnoses` is the project-scoped matching URL, and a `NavigationEnd`-driven signal causes matching to refresh. The implementation also reused the existing history list API/store and detail route rather than creating another data path.

The student supplied test and layout feedback in incremental, actionable steps. Trey's card-layout comment resulted first in a two-column information/action split and then, after another review observation, a vertically stacked, right-aligned status/action group. The supplied local results are reported as user-provided evidence; this session did not rerun them. No claim is made about Bitbucket CI.

## 4. AI Sycophancy — No grade impact

- **Flattery/over-praise:** No material flattery is evidenced in the recorded implementation responses.
- **Caving to an incorrect challenge:** No such instance is evidenced. The sidebar test correction changed only the expected navigation href to match the fixture’s intended History destination while retaining the active-state cases.
- **Correctly holding its ground / reversing under a correct challenge:** The initial active-route adjustment did not solve the browser behavior. After the student reported the failure, the assistant revised the approach to observe `NavigationEnd` and explained why `RouterLinkActive` on the visible History link would not match the separate `/diagnoses` active target.
- **AI contribution limitations:** The first sidebar fix was incomplete; the student had to report the browser regression. UI alignment needed multiple rounds of direction, including the final status/action right-edge requirement. The student also had to provide the exact TS2347 compiler issue and the stale sidebar expectation. These are reasons to treat assistant implementation claims separately from successful validation results.
- **AI numeric grade:** None assigned; no AI grading scale or verified approval evidence was supplied.

## 5. Performativity (preliminary)

The prompts consistently name actual routes, components, accessibility behavior, shared classes, and test expectations. The student challenged a claimed fix using a concrete browser observation and preserved unrelated behavior while correcting a stale test. This is specific, task-directed evidence; it does not establish intent or internal understanding.

## 6. CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
kma204,Mohit Ghimire,SCRUM-134 — Diagnosis selection and navigation,3,3,3,2,2,3,3,4,1,0,0,2026-11-20
```
