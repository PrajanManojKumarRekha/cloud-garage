## Problem Statement

Garage needs a Project Service API that persists projects and supports their complete lifecycle. The
current service has a Flyway-managed PostgreSQL schema and JPA domain entities, but it has no
project repositories, feature workflows, DTOs, or REST endpoints. Clients therefore cannot create,
retrieve, list, update, or delete projects through the service.

The first implementation must expose the existing core Project model without redesigning the
landed schema or pulling its child resources into scope. The schema requires owner identity even
though User Service and authorization are not implemented, so creation needs trusted caller
context that can later be supplied by the API Gateway. The workflow layer must remain the clear
insertion point for future authorization. Project IDs and owner IDs identify records and callers;
neither is authorization by itself.

## Solution

Implement a versioned Project REST resource backed by PostgreSQL. A client can create a project,
retrieve one project, retrieve a paginated project collection, partially update a project, and
soft-delete a project. Projects use service-generated UUIDs and expose a name, description, and
required architecture type. Creation obtains the required owner UUID from a trusted
`X-User-Id` request header and keeps ownership metadata out of request and response bodies.

The API returns plain success DTOs and stable pagination DTOs. Errors use RFC 9457 Problem Details.
Request DTOs are validated at the HTTP boundary, while feature services own each use case's
workflow and transaction boundary. Each use case owns its database access through a feature
repository, and all use cases reuse the existing Project entity in the domain model.

The implementation will not add authentication or organization behavior. Its service boundaries
will be the future insertion point for authorization based on trusted gateway-supplied identity
context. Code repositories, components, environments, integrations, and relationships remain
separate future resources and do not participate in this CRUD workflow.

## Git and Jira workflow

This work is tracked by Jira issue `SCRUM-62`.

Before implementation:
- Use the available Jira MCP integration to find `SCRUM-62` and confirm the task details.
- Ensure the working branch is associated with `SCRUM-62` and includes `SCRUM-62` in the branch name.
- If the current branch does not satisfy that, create or switch to an appropriate branch before implementation.

During implementation:
- Each completed API endpoint should be committed separately as a logical vertical slice.
- Every commit message must begin with `SCRUM-62`.
- Example:
  `SCRUM-62 Implement create project endpoint`
- Do not combine all CRUD endpoints into one large commit.

After pushing:
- Use the Jira MCP integration to re-open `SCRUM-62`.
- Verify that the development section shows the branch and commits associated with the issue.
- If the branch or commits are not linked, investigate the naming/reference problem before considering the implementation complete.
- Once tested and completed, open a pull request and add Prajan Manoj Kumar Rekha as a reviewer.

## User Stories

1. As an API client, I want to create a project, so that Garage can persist project information.
2. As an API client, I want a created project to receive a service-generated UUID, so that it has a
   stable identifier without relying on client-generated identity.
3. As an API client, I want a successful create request to return HTTP 201 and the created project,
   so that I can use the persisted representation immediately.
4. As an API client, I want project names to be required and nonblank, so that every project is
   meaningfully identifiable to users.
5. As an API client, I want project names limited to 80 characters, so that backend and frontend
   constraints remain consistent.
6. As an API client, I want project descriptions limited to 500 characters, so that oversized
   descriptions are rejected consistently.
7. As an API client, I want an empty description to be accepted, so that a project does not require
   descriptive text.
8. As an API client, I want architecture type required when creating a project, so that the
   project's high-level architecture is explicit.
9. As an API client, I want architecture type restricted to the values supported by the database,
   so that API writes cannot violate the Project schema.
10. As a platform component, I want creation to persist the trusted gateway-supplied owner UUID, so
    that the existing required ownership field is populated without accepting ownership in the
    request body.
11. As an API client, I want invalid create data or caller context to return HTTP 400 Problem
    Details, so that I can correct field-level input errors.
12. As an API client, I want to retrieve a project by UUID, so that I can display its current
    persisted state.
13. As an API client, I want a successful project lookup to return HTTP 200 and a plain project
    DTO, so that the response contract is simple and stable.
14. As an API client, I want missing and soft-deleted project lookups to return HTTP 404 Problem
    Details, so that I can distinguish unavailable resources from service failures.
15. As an API client, I want a malformed UUID path value to return HTTP 400 Problem Details, so that
    invalid identifiers are not confused with valid but unavailable projects.
16. As an API client, I want to list projects using zero-based pages, so that collections can grow
    without requiring one unbounded response.
17. As an API client, I want the default page size to be 20, so that ordinary list requests remain
    efficient without extra query parameters.
18. As a service operator, I want list page sizes capped at 100, so that one request cannot load an
    excessive number of projects.
19. As an API client, I want list responses to include content, page, size, total element count,
    total page count, and last-page state, so that I can implement navigation without depending on
    framework-specific serialization.
20. As an API client, I want deterministic project ordering with an ID tie-breaker, so that records
    do not move unpredictably between pages.
21. As a service operator, I want sorting restricted to an explicit allowlist, so that clients
    cannot sort by unsupported persistence details.
22. As an API client, I want invalid pagination or sorting input to return HTTP 400 Problem Details,
    so that request errors are explicit.
23. As an API client, I want to partially update a project, so that I do not need to resend fields
    that have not changed.
24. As an API client, I want omitted PATCH fields to remain unchanged, so that partial updates do
    not erase existing data.
25. As an API client, I want only supplied PATCH fields to be changed, so that update intent is
    preserved exactly.
26. As an API client, I want supplied PATCH values to follow the same field constraints as create,
    so that updates cannot make a project invalid.
27. As an API client, I want explicit null PATCH values rejected, so that null cannot be mistaken
    for an omitted field.
28. As an API client, I want an empty PATCH object rejected, so that a successful update always
    represents an actual requested mutation.
29. As an API client, I want to clear a description by supplying an empty string, so that clearing
    optional text is distinct from omitting the field.
30. As an API client, I want to update a project's architecture type through PATCH, so that its
    current architecture classification can be corrected.
31. As an API client, I want a successful PATCH to return HTTP 200 and the updated project, so that
    I can observe the resulting state immediately.
32. As an API client, I want updating a missing or soft-deleted project to return HTTP 404 Problem
    Details, so that I know no available record was changed.
33. As an API client, I want to delete a project by UUID, so that projects can be removed from
    Garage.
34. As an API client, I want deletion to hide a project while preserving its row, so that the API
    follows the database model's soft-delete convention.
35. As an API client, I want a successful delete to return HTTP 204 with no body, so that deletion
    follows standard REST semantics.
36. As an API client, I want deleting a missing or already deleted project to return HTTP 404
    Problem Details, so that deletion does not falsely report success.
37. As an API client, I want retrieval after deletion to return HTTP 404 Problem Details, so that I
    can verify the project is no longer available through the API.
38. As an API client, I want all Project routes available under `/api/v1/projects`, so that the
    initial contract is explicitly versioned.
39. As an API client, I want success responses to avoid a service-specific envelope, so that I
    receive the resource or page representation directly.
40. As an API client, I want errors to use a consistent RFC 9457 media type and shape, so that error
    handling is predictable across Project endpoints.
41. As a service operator, I want unexpected persistence or service failures logged internally and
    returned as sanitized HTTP 500 Problem Details, so that failures are diagnosable without
    leaking implementation details.
42. As a service maintainer, I want controllers limited to HTTP concerns, so that workflows remain
    testable and authorization can later be added below the transport layer.
43. As a service maintainer, I want one feature service and repository per use case, so that CRUD
    behavior does not accumulate in a domain-wide god service.
44. As a service maintainer, I want transaction boundaries in feature services, so that workflows
    have explicit consistency boundaries.
45. As a service maintainer, I want all CRUD workflows to reuse the existing domain Project entity,
    so that the API does not duplicate or overwrite the landed database model.
46. As a service maintainer, I want request and response DTOs separated from persistence entities,
    so that database changes do not implicitly alter the HTTP contract.
47. As a service operator, I want the existing V1 migration applied during startup, so that
    environments use the checked-in repeatable database definition.
48. As a service operator, I want the service readiness check to succeed after the database starts
    and migrations apply, so that deployments only receive traffic when persistence is usable.
49. As a future authorization implementer, I want every endpoint workflow to pass through a feature
    service, so that caller access checks can be added without moving business logic into
    controllers or repositories.
50. As a security stakeholder, I want UUIDs and propagated owner context treated only as
    identifiers, so that identifier knowledge is never interpreted as authorization.
51. As a developer, I want the service and PostgreSQL to start together in the existing development
    environment, so that the complete CRUD flow can be verified locally.
52. As a developer, I want the create, retrieve, update, retrieve, delete, and final not-found flow
    to work end to end, so that the initial Project lifecycle is demonstrably complete.

## Implementation Decisions

- The resource paths are `POST /api/v1/projects`, `GET /api/v1/projects/{projectId}`,
  `GET /api/v1/projects`, `PATCH /api/v1/projects/{projectId}`, and
  `DELETE /api/v1/projects/{projectId}`.
- Spring's native path-segment API versioning will provide version 1 routing rather than
  duplicating version-specific controllers.
- The service generates UUID Project IDs. IDs are resource identifiers only and do not convey
  authorization.
- A Project contains `id`, `name`, `description`, and `architectureType` in its public
  representation.
- Create request bodies require `name`, `description`, and `architectureType`. Description may be
  an empty string but not null.
- Architecture type must be one of `monolith`, `microservices`, `serverless`, `hybrid`, or
  `unknown`, matching the V1 database constraint.
- Name is nonblank and at most 80 characters. Description is at most 500 characters. These are
  intentionally stricter API-boundary limits than the existing `VARCHAR(255)` and `TEXT` columns.
- Create also requires a trusted gateway-injected `X-User-Id` header containing a UUID. The value
  populates `owner_user_id` but is not included in the body DTO or response DTO.
- A missing or malformed `X-User-Id` returns HTTP 400 Problem Details in this release; the service
  does not authenticate or verify that owner against User Service.
- Successful single-resource operations return plain Project response DTOs. Successful creation
  returns 201, retrieval returns 200, update returns 200, and deletion returns 204 with no body.
- Collection retrieval returns a stable page DTO rather than a framework persistence page. It uses
  zero-based pages, defaults to 20 items, and caps requested page size at 100.
- Collection ordering is deterministic. Client-supplied sort fields are checked against an
  allowlist, and an ID tie-breaker is appended when needed.
- PATCH uses a presence-aware request DTO for `name`, `description`, and `architectureType`.
  Omitted fields are unchanged, explicit nulls are invalid, at least one field must be supplied,
  and an empty description explicitly clears that field.
- Validation failures, malformed path identifiers, unsupported API versions, invalid pagination
  or sorting, and empty or invalid PATCH documents return 400 Problem Details.
- Missing and soft-deleted projects return 404 Problem Details for retrieve, update, and delete
  operations.
- Unexpected persistence and service failures return sanitized 500 Problem Details and are logged
  with diagnostic context on the server.
- Error responses follow RFC 9457 and use `application/problem+json`. Validation problems include
  safe field-level details as Problem Details extensions.
- One controller owns the Project HTTP resource and delegates each endpoint to exactly one feature
  service method.
- Create, retrieve, list, update, and delete are separate feature workflows. Each feature service
  owns business logic and transaction boundaries, and each feature repository owns database
  access for that use case.
- All workflows reuse the existing `domain.model.Project` entity and one canonical Project
  response mapping. Request DTOs remain specific to operations that accept request bodies.
- Controllers never access repositories or persistence entities directly. They bind and validate
  HTTP input, delegate once, map the result, and select the HTTP response status.
- The existing V1 Flyway migration and Project entity are the source of truth. CRUD adds no schema
  migration and does not edit V1. Hibernate schema generation and open-session-in-view remain
  disabled.
- DELETE calls the existing Project soft-delete behavior by setting `deleted_at`. Read, list,
  update, and repeated delete workflows exclude rows whose `deleted_at` is set.
- The owner UUID supplied through trusted request context is persisted but is not used for
  filtering or authorization in this release. Feature service boundaries are reserved for future
  access-policy checks.
- `CodeRepository` and every other Project child entity/table are outside this CRUD aggregate.
  Project CRUD does not read, write, join, expose, or delete child records.
- Existing package, constructor-injection, formatting, quality, health-check, deployment, and
  architecture conventions remain in force.

## Testing Decisions

- Verification focuses on externally observable behavior rather than implementation details.
- No dedicated controller, service, or repository unit test suite is required for this
  implementation.
- Existing build and architecture tests must continue to pass. A minimal additional test is
  permitted only if required to keep established project tooling operational.
- Runtime verification uses the real service with PostgreSQL and Flyway migrations applied.
- Verify that the database and service start successfully and that the readiness endpoint reports
  ready.
- Exercise the required lifecycle through HTTP: create a project, retrieve it, partially update it,
  retrieve it and verify the changed and unchanged fields, delete it, then retrieve it and verify a
  404 RFC 9457 Problem response.
- Manually verify representative invalid create and PATCH requests, including missing or blank
  required values, missing or malformed `X-User-Id`, unsupported architecture type, overlong
  values, an empty PATCH object, and explicit null PATCH values.
- Manually verify malformed UUID and unknown UUID behavior where relevant.
- Run the existing Maven verification lifecycle so formatting, Checkstyle, compilation, and
  architecture constraints remain green.
- The existing architecture test is the prior art for automated boundary enforcement. The existing
  Docker Compose and development startup flow are the prior art for service/database runtime
  verification.

## Out of Scope

- API Gateway implementation or configuration.
- Authentication, token validation, service security filters, gateway header injection, and
  authorization policy enforcement. Reading `X-User-Id` as required request context is in scope;
  producing or cryptographically verifying that context is not.
- User Service, Organization Service, owner verification, organization membership, authorization
  filtering, and organization-scoped URLs.
- Treating UUID secrecy or unguessability as an access-control mechanism.
- Frontend API integration or frontend behavior changes.
- OpenAPI generation, client SDK generation, and public API documentation tooling.
- Project search, filtering, bulk operations, restore, archival, or audit history beyond the
  existing soft-delete timestamp.
- PUT/full-replacement semantics.
- Code repository DTOs, routes, persistence workflows, connectivity checks, or source-control
  provider integrations.
- Project components, environments, integrations, component relationships, and component
  environment workflows.
- Duplicate-project business rules beyond the defined field and database constraints.
- Event publishing, queues, background jobs, retries, or cross-service integrations.
- Production database provisioning, secret management, registry publishing, networking, or public
  exposure changes.
- Dedicated unit-test coverage beyond tests required by existing tooling.

## Further Notes

- The current Project Service already contains the normalized V1 database schema and seven JPA
  entities. This work establishes the first REST workflows over only the core Project entity.
- The old planning assumption that `repositoryUrl` was a Project field is obsolete. Repository
  metadata belongs to `code_repositories` and is deliberately deferred.
- The existing frontend represents Project IDs as strings, which is compatible with UUIDs, and
  already applies the selected name and description limits. Frontend contract changes are outside
  this PRD.
- Soft deletion is part of the landed Project model. API not-found behavior hides deleted rows
  without removing the database row or touching child tables.
- Deployment infrastructure remains responsible for preventing direct public access to the
  service. That network boundary does not replace future resource-level authorization.
- The implementation should be delivered as thin vertical slices so each completed issue provides
  a verifiable endpoint path through HTTP, workflow, persistence, and error behavior.
