## Parent PRD

`issues/prd.md`

## Type

AFK

## What to build

Deliver retrieval of one persisted Project through `GET /api/v1/projects/{projectId}`. A valid,
active UUID must return the canonical plain Project response. A valid but unknown or soft-deleted
UUID must return an RFC 9457 not-found response, and a malformed UUID must be treated as invalid
request data.

The controller must delegate retrieval to one get-project feature service, which uses its own
feature repository against the existing Project entity. This service boundary is the future
insertion point for caller authorization; the UUID is only a lookup key.

## Acceptance criteria

- [ ] `GET /api/v1/projects/{projectId}` returns HTTP 200 for a persisted Project whose
      `deleted_at` is null.
- [ ] The response is the canonical plain Project DTO containing `id`, `name`, `description`, and
      `architectureType`, with no owner UUID, timestamps, deletion marker, child-resource data, or
      success envelope.
- [ ] A valid UUID that does not identify a Project returns HTTP 404 with
      `application/problem+json` and safe, stable Problem Details fields.
- [ ] A valid UUID for a soft-deleted Project returns the same HTTP 404 contract as an unknown UUID.
- [ ] A malformed UUID path value returns HTTP 400 Problem Details rather than HTTP 404 or HTTP 500.
- [ ] Unexpected retrieval failures are logged and use the sanitized HTTP 500 Problem Details
      policy established by the create slice.
- [ ] The controller delegates to exactly one get-project feature-service method and does not call
      a repository directly.
- [ ] The get-project feature repository owns active-Project lookup access for this use case and
      returns the existing Project entity to its service.
- [ ] No child table or entity, including `code_repositories`, is read or joined for this response.
- [ ] No authentication, user, organization, owner filtering, or authorization behavior is
      introduced, and Project ID knowledge is not represented as authorization.
- [ ] A manual runtime check creates a Project and then retrieves the same persisted representation
      by its returned UUID.
- [ ] A manual runtime check confirms the expected 404 Problem response for an unknown UUID.
- [ ] The existing Maven verification lifecycle passes without requiring dedicated unit tests.

## Blocked by

- Blocked by `issues/001-create-project.md`.

## User stories addressed

- User story 12
- User story 13
- User story 14
- User story 15
- User story 39
- User story 40
- User story 41
- User story 42
- User story 43
- User story 44
- User story 45
- User story 46
- User story 49
- User story 50
