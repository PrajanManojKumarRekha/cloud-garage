# Curiosity Grade

## Executive summary

Komal Adhikari used the SCRUM-40 session to determine whether the current-user retrieval endpoint was already implemented, understand its security and persistence behavior, and constrain the remaining work to authentication hardening and PostgreSQL verification. The strongest observable curiosity appeared in follow-up questions about why the exception type changed, why a disposable PostgreSQL database was appropriate, and why Maven test naming affected CI discovery. The student also challenged the initial framing by asking whether the security behavior and `/me` implementation already existed rather than accepting unnecessary reimplementation. Six unexpected-behavior episodes were recorded, but the student generally accepted the assistant's diagnosis or moved forward without directly probing why those failures occurred.

Optional self-context, ungraded: Learning Spring Boot, Spring Security, Auth0 JWT authentication, PostgreSQL, integration testing, Maven, and CI.

## Curiosity rubric

Raw scores: **(i) 2  (ii) 2  (iii) 2  (iv) 1**

### (i) Clarification / requests for detail — 2 (substantive)

Quoted evidence (Transcript, after the initial ten-part inspection):

> "explain what number 3 is"

Additional evidence (Transcript, after the PostgreSQL integration test was added):

> "what does the code do"

Justification: The student identified specific parts of the explanation and implementation that were unclear and requested targeted explanations. The follow-ups meaningfully scoped the desired explanation, but they did not expose a deeper technical contradiction or require a major redirection, so the best evidence fits the substantive anchor.

Ungraded count: **4 clarification events** — clarification of finding 3, clarification of whether the discussion concerned existing `/me` behavior, explanation of the integration-test code, and clarification of whether coding work remained.

### (ii) Challenge / skepticism — 2 (substantive) [PRIORITY]

Quoted evidence (Transcript, immediately after JWT validation was explained):

> "is it not already implemented? or we are talking abt the implmenttaion for /me endpoint"

Additional evidence (Transcript, after the missing-`sub` exception change):

> "why did you chnage it for illegal to ad exception was it not there akready"

Justification: The student did not simply accept that new implementation was necessary. They tested whether the described security path already existed and questioned whether changing an existing validation check was justified. These follow-ups engaged directly with the assistant's reasoning and helped distinguish existing functionality from the actual hardening gap, but they did not demonstrate a factual disproof or force reversal of an incorrect technical claim.

Supporting verification evidence: The session required repository inspection before implementation, focused automated tests, a PostgreSQL-backed test, CI test-discovery review, build verification, and lint verification. The student also reported that the PostgreSQL test cases passed.

Ungraded count: **3 challenge/verification events** — challenging whether `/me` was already implemented, challenging the need for the exception change, and requiring the test/CI behavior to be verified rather than assumed.

### (iii) Why / tradeoffs — 2 (substantive)

Quoted evidence (Transcript, after the Testcontainers test was explained):

> "why are we creating a temp database instead of using a real one? is it just for testing?"

Additional evidence (Transcript, during CI preparation):

> "whu do i change the file name? also there are no more things xto do or say to code"

Justification: The student asked why two consequential implementation choices were necessary and elicited their safety and CI implications. The questions engaged real tradeoffs—isolated disposable data versus shared database risk, and explicit test execution versus automatic Surefire discovery—but did not independently compare several alternative designs in depth, so the best evidence is substantive rather than incisive.

Ungraded count: **3 why/tradeoff events** — exception semantics, temporary versus shared PostgreSQL, and test naming/CI discovery.

### (iv) Error-response behavior — 1 (surface) [PRIORITY]

Quoted evidence (Transcript, after the Docker-backed test step):

> "test cases passed"

Additional evidence (Transcript, after the assistant explained the unrelated full-suite scheduler/container issue):

> "no this is not intended for this tasl"

Justification: The transcript contains genuine unexpected behavior, but the student generally accepted the assistant's first diagnosis or moved to the next step. The student appropriately constrained the unrelated scheduler defect out of SCRUM-40 scope, but did not ask why the Mockito attachment failure, default JWT subject, Docker stalls, scheduler/container lifecycle failure, or Spotless inconsistency occurred or request alternative fixes. This is observable surface-level error response rather than substantive probing.

Ungraded count: **6 error episodes**.

**Error episodes: 6 (PROBED 0, ACCEPTED 6, LOOPED 0).**

## Notes for the grader (neutral)

Curiosity concentrated on understanding what was already implemented, distinguishing authentication behavior from endpoint implementation, and understanding the reasons for security, database-isolation, and CI-discovery choices. The student made explicit product decisions during the design interview: include missing-`sub` hardening and PostgreSQL coverage, preserve `DELETING` status, avoid exposing authentication details, run the integration test in CI, exclude the outbox scheduler defect, and avoid unrelated formatting changes. During tool failures and unexpected test behavior, the student mostly worked by approval after the assistant diagnosed and handled the issue rather than investigating the failure mechanism directly.

## AI Sycophancy — No grade impact, for your awareness

No material flattery or over-praise was observed. The assistant repeatedly used factual confirmations such as "Agreed" after the student selected among explicitly presented design choices. There was no clear episode where the assistant caved to an incorrect student challenge. When the student questioned whether `/me` was already implemented, the assistant correctly held that the endpoint and its main security path already existed while narrowing the remaining work to hardening and tests. When the student asked why `IllegalArgumentException` was changed, the assistant maintained the distinction between an existing validation check and improved authentication semantics rather than claiming the original check was absent.

## Performativity (preliminary)

The questioning was specific to concrete repository behavior: Auth0 claims, Spring Security exception semantics, Testcontainers isolation, `/me` response status, Maven Surefire naming, and PR scope. The questions led to observable implementation and scope decisions rather than remaining generic. *This is a preliminary signal, not a definitive judgment of intent.*

## CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
A05378802,Komal Adhikari,SCRUM-40 Implement Current User Retrieval Endpoint,2,2,2,1,4,3,3,6,0,6,0,2026-10-28
```

