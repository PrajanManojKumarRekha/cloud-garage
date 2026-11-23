# Sandbox worker (SCRUM-146)

Runs the diagnosis service's benchmark sandboxes on a separate VM, so users' code never runs next to the service.
The diagnosis service sends each sandbox command (build, start, finished, stop, remove image) as a message on an
Azure Storage queue; the worker on this VM takes it, runs it on its own Docker engine and answers on a reply queue.

```
diagnosis service ──queue/blobs──▶ Azure Storage ──queue/blobs──▶ worker (VM, Docker) ──▶ sandboxes + harness
        ▲                                                                   │
        └────────────── report (blob), relayed to /internal/v1/… ◀──────────┘
```

## What this creates

| Resource | Notes |
|---|---|
| Storage account `garagesandbox<suffix>` | No shared keys: every caller signs in with an Azure identity. Queue `sandbox-commands`, containers `sandbox-contexts` and `sandbox-results`. A rule deletes blobs older than 1 day. |
| VM `garage-sandbox-worker` | Ubuntu 24.04, `Standard_D4as_v5` (4 cores, fixed performance; never a burstable B-series). Deallocated every night at 23:00 Central. |
| Identity `garage-sandbox-worker` | The VM's identity. Pulls images, takes commands, sends replies, reads build folders, writes reports. It cannot create or delete queues. |
| Network | Subnet with an explicit deny-all-inbound rule. A public IP exists for outbound traffic only. No SSH, no open ports. |
| Roles for `diagnosis_principal_ids` | Queue Data Contributor (it creates and deletes a reply queue per command) and Blob Data Contributor. |

Reply queues (`sandbox-reply-<id>`) are made at run time. A diagnosis service that dies while waiting leaves an empty
one behind; storage lifecycle rules do not cover queues, so delete stragglers by hand if they ever matter.

## How a sandbox is kept away from Azure's identity service

Every sandbox runs on its own Docker network with `internal=True`, which has no route out at all. As a backstop, a
firewall rule (`sandbox-block-metadata.service`) drops traffic to `169.254.169.254` from every Docker bridge. The
worker itself runs on the VM's own network (`--network host`), which that rule never sees, so it can still sign in.
The harnesses start on Docker's default bridge and reach the worker's receiver at `host.docker.internal`.

## Testing on a burstable VM

Azure for Students may allow no fixed-performance 4-core size in a region. `allow_burstable_vm = true` lets `vm_size`
be a B-series size such as `Standard_B4as_v2` so the whole path (queue, blobs, roles, worker, reports) can be verified.
A burstable VM changes speed as its CPU credits run down, so **benchmark numbers from it are not comparable**: use it to
test the pipeline, and move to `Standard_D4as_v5` for measurements. Changing `vm_size` replaces the VM; the storage
account, network and roles stay.

## Before the first apply

- **Roles.** The role assignments need an Owner (or User Access Administrator). A Contributor can plan but not apply.
- **Quota and cost.** Check cores with `az vm list-usage -l northcentralus -o table` (this size needs 4 in the
  `standardDASv5Family` row) and look at the plan's cost estimate before applying.
- **Images.** Push them first, from the repository root:
  `az acr build -r <acr> -t sandbox-worker:<sha> -f backend/diagnosis-service/worker.Dockerfile backend/diagnosis-service`
  `az acr build -r <acr> -t sandbox-harness:<sha> -f backend/diagnosis-service/harness/Dockerfile backend/diagnosis-service`
- **A public key.** Azure insists on one even though nothing can connect: `ssh-keygen -t ed25519 -N "" -f /tmp/sandbox-key`,
  pass `/tmp/sandbox-key.pub`'s contents as `admin_ssh_public_key`, then delete both files.

```
terraform -chdir=infrastructure/terraform-sandbox init -backend-config=environments/dev.backend.hcl
terraform -chdir=infrastructure/terraform-sandbox plan -var-file=environments/dev.tfvars \
  -var="worker_image_tag=<sha>" -var="harness_image_tag=<sha>" \
  -var='diagnosis_principal_ids=["<object id>"]' -var="admin_ssh_public_key=<public key>"
```

## Day to day

- **Start it** (it is off overnight and by default): `az vm start -g garage-dev-rg -n garage-sandbox-worker`. Commands sent
  while it is off time out and the diagnosis job retries later; they do not hang.
- **Look at it** with `az vm run-command invoke -g garage-dev-rg -n garage-sandbox-worker --command-id RunShellScript --scripts "docker ps; journalctl -u sandbox-worker -n 50 --no-pager"`.
- **Roll out a new image.** The tags are used on the VM's first boot only. To change them, edit `/etc/sandbox-worker/images.env`
  with Run Command and restart, which pulls the new images:
  `--scripts "printf 'WORKER_IMAGE=<acr>/sandbox-worker:<sha>\nHARNESS_IMAGE=<acr>/sandbox-harness:<sha>\n' > /etc/sandbox-worker/images.env && systemctl restart sandbox-worker"`.
  Terraform does not track the running tags, and changes to the first-boot script never replace the VM, so the tag
  variables only matter for a freshly created VM.

## What the diagnosis app needs (set by whoever deploys it)

In Azure, `infrastructure/terraform-cloud-dev` sets these from two variables: `diagnosis_sandbox_backend` (`none` by
default, so nothing changes until it is `remote`) and `diagnosis_sandbox_storage_account_url` (the output below).
`AZURE_CLIENT_ID` is already set there.

- `DIAGNOSIS_SANDBOX_BACKEND=remote`
- `DIAGNOSIS_SANDBOX_STORAGE_ACCOUNT_URL=<the storage_account_url output>`
- `DIAGNOSIS_SANDBOX_RESULTS_URL=<the diagnosis service's own internal address>`
- `AZURE_CLIENT_ID=<client id of the app's identity>`, because the app's identity is user-assigned.
- That identity's object id in `diagnosis_principal_ids`.
