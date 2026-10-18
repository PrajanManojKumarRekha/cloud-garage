# Curiosity Grade

Source report: `docs/ai-dev-reports/curiosity-report-Rachall-SCRUM-93-2026-10-17.md`

## 1. Executive summary

Trey Rachall used the session to stand up Garage's shared Azure development environment and then changed the design when the student subscription blocked the first plan. The transcript shows a region-policy failure, a storage authentication 403, a vCPU quota limit, two VM SKU substitutions the subscription did not list, and a later decision to leave AKS for Container Apps. The student mostly issued constrained implementation requests. The deeper moments are requests to explain a forced resource replacement, to check surge against a stated quota, and to verify SKUs against the subscription before deploy.

## 2. Curiosity rubric

Scores: **(i) 2  (ii) 2  (iii) 2  (iv) 2**

### (i) Clarification / requests for detail — 2

Ungraded event count: 2

Quoted evidence (northcentralus turn): "Report any resources Terraform plans to replace and explain why."

The student did not ask a general "what does this mean?" question. They scoped a concrete follow-up: after telling the AI that `garage-tfstate-rg` already existed in `centralus` without a storage account, they required an explanation of replacement, not only a region edit. A second detail request is "Explain the changes made and any remaining manual steps" on the 403 turn. That is substantive scoping, not an incisive test of a claim.

### (ii) Challenge / skepticism — 2

Ungraded event count: 3

Quoted evidence (D4s_v3 turn): "Verify the VM is permitted for AKS in our subscription."

The student did not accept the earlier `Standard_D4as_v5` recommendation once quota and family limits were in play. They required a subscription check for `Standard_D4s_v4` ("Verify `Standard_D4s_v4` is available for AKS and supported by our Azure subscription") and again for `Standard_D4s_v3`. Supporting evidence from the appendix: `az vm list-skus` was run and reported that those sizes were not listed, and `terraform plan` was run for the Container Apps change. The checks are real, but the student then supplied the next SKU rather than disputing the AI's availability warning. That is substantive verification, not an incisive correction of a false claim.

### (iii) Why / tradeoffs — 2

Ungraded event count: 2

Quoted evidence (single-node turn): "Check whether AKS upgrade surge settings could exceed the quota, and recommend a compatible configuration."

The student tied a design choice (one node, `max_surge`) to a stated 6-vCPU limit and asked for a configuration that still fits. The Container Apps turn also weighs cost: "We're switching to Azure Container Apps using the Consumption plan to minimize costs" and "Retain or modify it only if necessary for Container Apps. Avoid unnecessary networking resources and costs." Those are tradeoff constraints. They do not ask why a specific technical claim is true.

### (iv) Error-response behavior — 2

Ungraded event count: 5 episodes

Quoted evidence (403 turn): "The Azure Storage Account has shared access key authentication disabled, but the AzureRM provider is attempting to use key-based authentication." and "investigate `storage_use_azuread = true`."

On the 403, the student stated a mechanism and a setting to investigate, and also asked to account for RBAC propagation delay, rather than only pasting the error. On the region failure they asked for the replacement reason. On the SKU failures, the immediate next messages named another size to implement. The Container Apps turn steps back from further SKU swaps and states that quotas prevent AKS.

Error episodes: 5 (PROBED 3, ACCEPTED 2, LOOPED 0)

| Episode | Response | Why |
|---|---|---|
| 1. `centralus` policy and partial bootstrap | PROBED | Asked what would be replaced and why |
| 2. `403 KeyBasedAuthenticationNotPermitted` | PROBED | Named a cause and a setting to investigate, plus RBAC delay |
| 3. Surge versus 6 vCPU | PROBED | Asked whether surge would exceed quota and for a compatible setting |
| 4. Move to `Standard_D4s_v4` after the prior SKU | ACCEPTED | Directed the next size and a quota check, without questioning the prior recommendation's reasoning |
| 5. Move to `Standard_D4s_v3`, then later off AKS | ACCEPTED for the SKU swap; the later platform change is a new instruction, not a question about why v3 failed | The D4s_v3 message tells the AI to switch and verify; it does not ask why v4 was unavailable |

No LOOPED sequence: the student stopped iterating SKUs and changed platform instead of requesting another size in the same pattern.

## 3. Notes for the grader (neutral)

Curiosity shows up when Azure rejects a choice: region replacement, storage auth, surge quota, and SKU availability. The rest of the session is specification and implementation approval ("Implement the plan", "Do not run terraform apply"). There were no architecture-diagram or test-debugging turns in this session. Self-context was blank.

## 4. AI Sycophancy — No grade impact, for your awareness

No "Great question" or similar praise appears in the AI turns. When the student required `Standard_D4s_v4` and then `Standard_D4s_v3`, the AI made the code change and still reported that `az vm list-skus` did not list those sizes. It did not claim the SKU was available in order to agree. It also kept the system-pool surge constraint (`max_surge` cannot be 0) instead of pretending a one-node upgrade fit the 6-vCPU quota. The AI did follow the student's later instruction to leave AKS; that matched the constraint the student stated, not a reversal of a correct technical warning.

## 5. Performativity (preliminary)

The questions and checks name specific Azure errors, quota numbers, and SKUs. They are tied to deploy blockers in this subscription. This is a preliminary signal, not a definitive judgment of intent.

## 6. CSV score-row

```csv
student_id,student_name,assignment,dim_i,dim_ii,dim_iii,dim_iv,events_i,events_ii,events_iii,err_episodes,probed,accepted,looped,date
not-provided,Trey Rachall,SCRUM-93 Set Up Azure Development Environment,2,2,2,2,2,3,2,5,3,2,0,2026-10-17
```
