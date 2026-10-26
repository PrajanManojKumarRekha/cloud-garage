# Curiosity Grade

## Executive summary

Komal Adhikari directed a multi-component JIT provisioning effort spanning User Service, API Gateway, Angular, Auth0 claim readiness, integration review, and Git history separation. The strongest observable curiosity was in security and correctness challenges: requiring identity to come only from validated JWTs, demanding concurrency-safe UUID resolution, rejecting blind stash application, and verifying that ticket branches contained only intended changes. The student also requested explicit treatment of dependencies, risks, transaction boundaries, failure mappings, and live-demonstration blockers. Three unexpected-behavior episodes were recorded; one was explicitly investigated, while two were accepted without a follow-up question.

Optional self-context, ungraded: Learning Spring Boot, microservices, JWT authentication, databases, and frontend/backend integration.

## Curiosity rubric

Raw scores: **(i) 2  (ii) 3  (iii) 3  (iv) 2**

### (i) Clarification / requests for detail — 2 (substantive)

Quoted evidence (Transcript, User Service implementation request):

> "Before implementing, inspect how the existing code handles JWT claims, user creation, and transaction boundaries. If a necessary claim or security assumption is unresolved, report it rather than inventing a workaround."

Additional evidence (Transcript, branch-separation request):

> "Then propose the exact file/hunk allocation for each commit."

Justification: The student requested clarification grounded in the actual code and required unresolved assumptions to be surfaced before implementation. The requests were technically scoped and consequential, but they generally directed the depth of investigation rather than following up on a specific explanation that remained unclear.

Ungraded count: **4 clarification events**.

### (ii) Challenge / skepticism — 3 (incisive) [PRIORITY]

Quoted evidence (Transcript, Gateway request):

> "Do not allow client-supplied identity or profile headers to influence provisioning."

Quoted evidence (Transcript, Git separation request):

> "Do not apply a stash blindly if it contains unrelated changes."

Quoted evidence (Transcript, branch cleanup request):

> "Differences between the three original JIT commits and the three SCRUM-111 commits."

Justification: These instructions challenge concrete trust and correctness risks rather than accepting the first implementation or Git plan. They require proof that spoofed identity cannot cross the trust boundary, that a stash will not contaminate commits, and that apparently duplicate histories are actually compared before rewriting anything. The evidence appendix also shows repeated test, ancestry, diff, and stash verification.

Ungraded count: **6 skepticism/verification events**.

### (iii) Why / tradeoffs — 3 (incisive)

Quoted evidence (Transcript, initial design request):

> "Design concurrent-request handling so repeated provisioning always returns the same UUID."

Quoted evidence (Transcript, Gateway request):

> "Preserve the existing Redis cache if it can safely work with JIT provisioning. Do not remove caching unnecessarily."

Quoted evidence (Transcript, branch investigation):

> "Whether SCRUM-111 depends on SCRUM-86 commits not yet merged into develop."

Justification: The student probed consequential tradeoffs involving transaction races, caching safety, service dependencies, merge conflicts, and preservation of unrelated work. These questions force analysis of failure modes and architectural consequences, meeting the incisive anchor.

Ungraded count: **4 why/tradeoff events**.

### (iv) Error-response behavior — 2 (substantive) [PRIORITY]

Quoted evidence (Transcript, initial investigation request):

> "Investigate the separate `contextLoads` test datasource configuration error."

Justification: The student explicitly separated and requested investigation of the datasource failure instead of allowing it to be hidden by the JIT work, which is substantive probing. The later esbuild deadlock and Bitbucket credential failure were not followed by questions about cause or alternatives; the conversation moved to the next task. No repeated fix loop occurred.

Ungraded count: **3 error episodes**.

**Error episodes: 3 (PROBED 1, ACCEPTED 2, LOOPED 0).**

## Notes for the grader (neutral)

Curiosity concentrated on security boundaries, concurrency, component integration, and safe Git history management. The student frequently specified verification criteria and stop conditions before authorizing mutations. The short approvals such as "do it for me" followed earlier detailed investigative constraints and are not counted as curiosity events.

## AI Sycophancy — No grade impact, for your awareness

No clear flattery or over-praise was observed. The assistant did not cave to an incorrect challenge. It retained the security and preservation constraints during branch work, and when the Bitbucket push could not authenticate, it reported the blocker instead of claiming success or weakening authentication.

## Performativity (preliminary)

The questions were specific to named services, endpoints, claims, exception types, transaction behavior, response codes, commits, stashes, and files. Their constraints materially changed implementation and Git decisions rather than serving as generic requests for explanation. *This is a preliminary signal, not a definitive judgment of intent.*

## CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
A05378802,Komal Adhikari,SCRUM-111 - Implement User Creation Part 2,2,3,3,2,4,6,4,3,1,2,0,2026-10-25
```
