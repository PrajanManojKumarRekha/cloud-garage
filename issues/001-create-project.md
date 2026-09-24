## Parent PRD

`issues/prd.md`

## Type

AFK

## What to build

Deliver the first complete Project path: start the service against PostgreSQL, apply the existing
V1 schema, and accept `POST /api/v1/projects`. A valid request body containing `name`,
`description`, and `architectureType`, together with trusted `X-User-Id` caller context, must
persist the existing Project entity with a service-generated UUID and return its canonical plain
response with HTTP 201.

This slice reuses the landed `domain.model.Project` entity and V1 migration; it must not create a
replacement entity, edit V1, or write any child table. It establishes native version-1 path
routing, request/response mapping, and baseline RFC 9457 error handling needed by later slices.
Keep the controller limited to HTTP concerns; creation must pass through a create-project feature
service and its feature repository.

## Acceptance criteria

- [ ] Starting the service with PostgreSQL successfully applies the existing
      `V1__create_project_schema.sql` migration without editing it or enabling Hibernate schema
      generation.
- [ ] Creation reuses the existing `domain.model.Project` entity and `projects` table; it does not
      add a duplicate persistence model or a new schema migration.
- [ ] `POST /api/v1/projects` accepts a valid request and returns HTTP 201 with a plain Project
      response containing `id`, `name`, `description`, and `architectureType`.
- [ ] The returned UUID identifies the row that was actually persisted.
- [ ] The request body requires a nonblank name of at most 80 characters, a non-null description
      of at most 500 characters that may be empty, and a required architecture type.
- [ ] Architecture type accepts exactly `monolith`, `microservices`, `serverless`, `hybrid`, or
      `unknown`, matching the existing database check constraint.
- [ ] Creation requires an `X-User-Id` header containing a UUID and persists it as
      `owner_user_id`; the owner UUID is not accepted in the request body or returned in the
      canonical Project response.
- [ ] A missing or malformed `X-User-Id` returns HTTP 400 Problem Details and does not create a
      Project.
- [ ] Invalid JSON or invalid create fields return HTTP 400 with
      `application/problem+json`; safe field-level validation details are included without exposing
      implementation internals.
- [ ] Unexpected persistence or service failures are logged server-side and return a sanitized HTTP
      500 Problem Details response.
- [ ] Spring's native path-segment versioning routes version 1 at `/api/v1` without duplicating the
      controller for an API version.
- [ ] The Project controller calls one create feature-service method and does not access a
      repository or persistence entity directly.
- [ ] The create feature service owns the transaction boundary, and the create feature repository
      owns creation-related database access.
- [ ] The existing Project entity remains separate from request and response DTOs and is reused by
      the remaining feature slices.
- [ ] Creation does not read, write, join, or depend on `code_repositories` or any other child
      table/entity from V1.
- [ ] The owner UUID is stored as caller context only; no owner verification, filtering, or
      authorization decision is introduced.
- [ ] Existing readiness behavior reports ready after PostgreSQL is reachable and the migration has
      succeeded.
- [ ] The existing Maven verification lifecycle passes; no dedicated unit-test suite is added for
      this slice unless existing tooling requires a minimal test.
- [ ] A manual runtime check demonstrates successful service/database startup and creation of a
      valid project.

## Blocked by

None - can start immediately.

## User stories addressed

- User story 1
- User story 2
- User story 3
- User story 4
- User story 5
- User story 6
- User story 7
- User story 8
- User story 9
- User story 10
- User story 11
- User story 38
- User story 39
- User story 40
- User story 41
- User story 42
- User story 43
- User story 44
- User story 45
- User story 46
- User story 47
- User story 48
- User story 49
- User story 50
- User story 51
