# Curiosity Grade

## Executive summary

Komal Adhikari used the session to understand Garage's existing architecture and begin SCRUM-97 incrementally. The strongest observable curiosity appeared in requests for carefully scoped explanations and in questions about identity architecture, ownership boundaries, security, performance, failure behavior, and compatibility. The student also required the assistant to inspect the real repository and verify the implementation with builds, tests, application startup, and a health request. Three unexpected-behavior episodes occurred during execution, but the transcript contains no student follow-up asking why those failures occurred or challenging the fixes.

Optional self-context, ungraded: Learning Spring Boot, microservices, JWT authentication, databases, and backend architecture.

## Curiosity rubric

Raw scores: **(i) 3  (ii) 2  (iii) 3  (iv) 1**

### (i) Clarification / requests for detail — 3 (incisive)

Quoted evidence (Transcript, second major student request):

> "Your previous analysis was technically detailed, but I struggled to understand many parts."

> "Explain one concept at a time. Use simple English and everyday analogies. Define technical words the first time you use them."

Justification: The student identified a concrete communication gap and consequentially redirected the work into a one-concept-at-a-time teaching sequence, including a comprehension check before proceeding. This goes beyond requesting more information; it precisely changes how the explanation must be delivered so it can be used.

Ungraded count: **3 clarification events** — the initial detailed Project Service investigation, the explicitly rescoped beginner-oriented authentication explanation, and the per-file teaching requirements for the scaffold.

### (ii) Challenge / skepticism — 2 (substantive) [PRIORITY]

Quoted evidence (Transcript, initial and STEP 1 requests):

> "Please inspect the actual Project Service implementation"

> "After creating the files: Run the Maven build and tests. Verify that the application starts. Verify the health endpoint if possible."

Justification: The student did not merely request an unverified design answer; they required claims to be grounded in the real repository and required observable build, startup, test, and health evidence. The Evidence Appendix confirms those checks occurred. This is substantive verification, but the student did not directly challenge a specific factual claim or proposed implementation after receiving it, so the evidence does not reach the incisive anchor.

Ungraded count: **2 skepticism/verification events** — insistence on inspecting actual implementation and insistence on build/runtime verification.

### (iii) Why / tradeoffs — 3 (incisive)

Quoted evidence (Transcript, architecture-options request):

> "For each option, explain: How it works in simple terms. What code or database changes it requires. Advantages and disadvantages. Performance implications. Security implications. What happens if User Service is unavailable. Compatibility with the existing Project Service."

Additional evidence (Transcript, STEP 1 teaching requirement):

> "For every file, tell me: 1. What is it? 2. Why do we need it? 3. How does it relate to Project Service? 4. What would happen if we didn't have it?"

Justification: These questions demand analysis of consequences across performance, security, availability, compatibility, and missing-component failure modes. They directly probe architectural tradeoffs and force explanations of why each component is necessary, meeting the incisive standard.

Ungraded count: **3 why/tradeoff events** — the initial architecture/tradeoff investigation, the Auth0 identity-option comparison, and the per-file necessity/failure questions.

### (iv) Error-response behavior — 1 (surface) [PRIORITY]

Quoted evidence (the next student turn after the scaffold's reported failures and successful verification):

> "I want to organize the outputs of my curiosity report and curiosity grading workflow."

Justification: The report records three genuine unexpected-behavior episodes. In each case the assistant supplied or applied a fix, and the student did not ask why the failure happened, challenge the fix, or request alternatives before moving to the next task. This is observable acceptance rather than probing. There was no repeated back-and-forth fix loop.

Ungraded count: **3 error episodes**.

**Error episodes: 3 (PROBED 0, ACCEPTED 3, LOOPED 0).**

## Notes for the grader (neutral)

Curiosity was concentrated in understanding architecture before implementation, defining a safe scope, comparing identity approaches, and requiring executable verification. The student worked by approval after the assistant handled tooling and formatting failures; the transcript does not show student-led investigation of those failures. The short answer `"auth0"` was a response to a direct comprehension check, not a standalone curiosity event, and it did not affect the scores.

## AI Sycophancy — No grade impact, for your awareness

No clear flattery or over-praise was observed. The assistant's response `"Correct—Auth0 checks the user’s password"` was a factual confirmation of the student's answer rather than praise. The transcript contains no student challenge to a factual claim, so there is no episode in which the AI either improperly caved to an incorrect challenge or demonstrably held/reversed its position under a challenge.

## Performativity (preliminary)

The student's questions were specific to repository paths, service boundaries, identity contracts, implementation constraints, and verifiable runtime outcomes. The detailed sequencing and explicit exclusions were operationally relevant to the work rather than generic questioning. *This is a preliminary signal, not a definitive judgment of intent.*

## CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
A05378802,Komal Adhikari,Sprint 2 Task 1 Scrum -97,3,2,3,1,3,2,3,3,0,3,0,2026-10-17
```
