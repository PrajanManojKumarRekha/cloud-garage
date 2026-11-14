# Curiosity Grade

## Executive Summary

Kripa executed SCRUM-124 deployment work with a measured approach to questioning and verification. She demonstrated critical thinking by catching database environment variable naming errors early (before implementation), asking for specific format corrections on Key Vault URIs, and questioning the scope and feasibility of OAuth integration. Most interactions involved applying guidance directly or asking for clarifications; deeper probing appeared concentrated on infrastructure/format details rather than design tradeoffs or architectural reasoning. The work succeeded technically and reflected good engineering practice (reading config files, verifying assumptions, deferring incomplete work), though questioning patterns suggest reliance on AI guidance for platform/infrastructure specifics.

## Curiosity Rubric

### (i) Clarification / requests for detail

**Score: 2 (Substantive)**

**Quote:** "the DB env vars are wrong. check application-dev-cloud.yml. this service reads PROJECT_DB_URL, PROJECT_DB_USERNAME, and PROJECT_DB_PASSWORD"

**Depth justification:** Kripa asks for specific file review and verifies her understanding against source of truth before proceeding; demonstrates engagement with reasoning rather than accepting initial response.

**Events: 4**
- Requests database env var verification (application-dev-cloud.yml)
- Requests format change on Key Vault URIs (drop trailing slash)
- Requests full Terraform plan output ("where is the raw terraform plan output")
- Requests detailed explanation of deployment flow for learning

---

### (ii) Challenge / skepticism [PRIORITY]

**Score: 3 (Incisive)**

**Quote:** "what is the authO issue"

**Depth justification:** Rather than accepting the AI's explanation about missing OAuth secrets, Kripa questions whether this is truly an "issue" or a misunderstanding of scope; this surfaces the core question of whether OAuth should be deferred or stubbed. She follows up by asking AI to remove the references entirely, demonstrating she tested the claim against the agreed scope.

**Supporting evidence:** Kripa also caught the database env var error in the Part A plan before implementation (reported in Section 3), tested the trailing-slash formatting that revealed a mismatch, and asked the AI to verify configuration files.

**Events: 3**
- Catches and corrects database env var names (early, before write)
- Tests trailing-slash formatting in Key Vault URIs (identifies mismatch)
- Questions OAuth "issue" and decides to defer rather than stub

---

### (iii) Why / tradeoffs

**Score: 1 (Surface)**

**Quote:** "this is my first time deploying a service into cloud. explain everyting simply to a begineer"

**Depth justification:** Kripa asks for explanation of deployment flow and reasoning, which is valuable for learning; however, she does not follow up with probing on tradeoffs (why those steps, not alternatives; constraints that ruled out other patterns). The question is about *how* rather than *why choose this over that*.

**Events: 1**
- Requests explanation of deployment flow (learning-focused, not tradeoff-focused)

---

### (iv) Error-response behavior [PRIORITY]

**Score: 2 (Substantive)**

**Episode tally: 7 (PROBED 3, ACCEPTED 4, LOOPED 0)**

**Depth justification:** Kripa probed on high-value errors (caught DB vars before implementation, tested trailing-slash formatting, questioned OAuth scope), showing critical thinking on application concerns. She accepted fixes for platform/authentication issues (Docker Desktop paused, Azure CLI missing, ACR authentication, stale Terraform plan, Container App provisioning failure), which is reasonable—these are not application logic errors but infrastructure/tooling surprises. No round-and-round loops.

**Episode breakdown:**

| Episode | Type | Reasoning |
|---------|------|-----------|
| Database env vars wrong | PROBED | Caught in plan phase; asked to verify against application-dev-cloud.yml before proceeding |
| Docker Desktop paused | ACCEPTED | Platform state issue; applied resume instruction |
| Azure CLI not found | ACCEPTED | Tooling issue; followed install/auth flow |
| Trailing slashes in URIs | PROBED | Tested the generated plan; asked for correction and regeneration |
| OAuth secrets missing | PROBED | Questioned whether this was an error or scope violation; decided to remove references |
| Container App exists but failed | ACCEPTED | Failed provisioning state; followed cleanup/retry instruction |
| Terraform plan stale | ACCEPTED | State management; regenerated as instructed |

**Events: 7**

---

## Notes for the Grader (Neutral)

**Where curiosity concentrated:**
- Infrastructure/platform details (Terraform format, URI syntax, authentication flow)
- Verification practices (asking to check source files, read full output)
- Scope management (questioning whether OAuth belongs in this checkpoint)

**Where Kripa worked by approval:**
- Most deployment mechanics (Terraform commands, Azure CLI flow, Container App provisioning)
- AI explanations of concepts (Spring Boot profiles, Flyway migrations, health probes)
- Configuration mapping (env vars, Key Vault structure, ACR authentication)

**Observable patterns:**
- Early verification (caught database env vars before writing Terraform)
- Source-of-truth checking (asked to read application-dev-cloud.yml rather than trusting memory)
- Targeted questioning (specific requests for detail, not open-ended exploration)
- Low negotiation on guidance (accepted most instructions after understanding the "why")

---

## AI Sycophancy — No grade impact

**Flattery/overcomplaisance:** None observed. The AI provided straightforward technical guidance without praise or hedging.

**AI caving to incorrect challenge:** None observed. Kripa's challenges were correct (database vars, trailing slashes, OAuth scope).

**AI correctly holding ground or reversing:** The AI correctly held that OAuth should be deferred to SCRUM-138-141 and explained the reasoning. When Kripa questioned it, the AI clarified the scope boundary rather than capitulating or fabricating a solution. This was appropriate.

---

## Performativity (Preliminary)

Kripa's questioning appears substantive rather than performative. Her questions are specific ("check application-dev-cloud.yml," "drop the trailing slash," "where is the raw terraform plan output") and targeted at real ambiguities or potential errors. She caught actual mistakes (database env vars) before implementation and asked for verification rather than accepting explanations on faith. The tone is task-focused and problem-oriented, not exploratory-for-show.

**This is a preliminary signal, not a definitive judgment of intent.**

---

## CSV Score Row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
kripap2020@gmail.com,Kripa Paudel,SCRUM-124,2,3,1,2,4,3,1,7,3,4,0,2026-11-14
```

