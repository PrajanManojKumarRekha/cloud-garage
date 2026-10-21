# 0001: Cloud-dev uses a public HTTPS API Gateway protected by Auth0

- **Status:** Accepted
- **Date:** 2026-10-19
- **Scope:** `dev-cloud` only. Does not apply to production.

## Context

Developers run Angular on their own machines in both `dev-local` and `dev-cloud`. In
`dev-cloud`, the Angular dev-server proxy has to reach the API Gateway running in Azure
Container Apps (`garage-cloud-dev-cae`). That environment uses Azure-managed networking: no custom
VNet, VPN gateway, or private endpoint. Adding private connectivity would need a VNet-injected
environment (a dedicated subnet, a recreated environment) plus a VPN or Bastion path for every
developer. That costs money and adds setup work the Azure for Students subscription and the
team's timeline don't support right now.

## Decision

- The `api-gateway` Container App has **external HTTPS ingress**. Plain HTTP is not allowed.
- The gateway is the authentication boundary. Every `/api/**` request must carry a valid
  Auth0 access token (signature, issuer, audience, expiry). Missing or invalid tokens get
  `401`. Health endpoints are public. Every other path, including `/actuator/gateway`, is
  denied.
- The gateway removes any client-supplied `X-User-Id` header and sets it itself after the JWT
  is validated.
- `project-service` and `redis` have **internal ingress only**. They are reachable only from
  apps in `garage-cloud-dev-cae`, never from the internet.
- CORS allows only `http://localhost:4200`.
- The Supabase password is a Key Vault reference. It isn't stored in the repo, `.tfvars`, or
  Terraform state.

## Consequences

- The gateway URL is publicly discoverable. Its only protection against unauthenticated use
  is JWT validation plus Redis-backed rate limiting.
- Both development profiles replace the forwarded user ID with one fixed development UUID
  (Auth0 subjects are not UUIDs yet). Every authenticated cloud-dev user shares one project
  owner and sees the same projects. Cloud-dev must not hold real or sensitive data.
- Redis has no password. It's reachable only inside the environment, but any app deployed to
  `garage-cloud-dev-cae` could reach it.
- Cloud-dev runs in its own standard environment, `garage-cloud-dev-cae`, created by the
  cloud-dev Terraform root. The platform's `garage-dev-cae` was automatically migrated to
  Container Apps Express mode, which does not support TCP ingress (Redis), Key Vault secret
  references, insecure internal HTTP, or built-in service discovery. `garage-dev-cae` is left
  untouched and unused. New environments in this subscription are also created as Express,
  so the cloud-dev root pins `garage-cloud-dev-cae` to the standard `WorkloadProfiles` mode
  with the `azapi` provider (azurerm can't set the mode).
- Scale-to-zero keeps costs near zero, but a cold project-service start can exceed the
  gateway's 10s response timeout. The first request after idle may return `503`.

## Deferred technical debt

1. Private networking: a VNet-injected environment with internal-only gateway ingress, reached
   over VPN/Bastion (or the Angular app hosted inside the network).
2. Per-user identity: map the Auth0 subject to a Garage user UUID and remove the
   development override from `dev-cloud`.
3. Redis authentication (or a managed Redis with private access) once more apps share the
   environment.
4. Minikube coverage for User Service and Diagnosis Service, once their tickets add Dockerfiles.
