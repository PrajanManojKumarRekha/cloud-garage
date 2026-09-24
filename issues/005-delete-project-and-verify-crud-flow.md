## Parent PRD

`issues/prd.md`

## Type

AFK

## What to build

Deliver deletion through `DELETE /api/v1/projects/{projectId}` and use the completed endpoint set to
verify the Project lifecycle end to end. Successful deletion returns HTTP 204 with no body.
Deleting or retrieving an absent Project returns the established RFC 9457 not-found contract.

The controller delegates deletion to one delete-project feature service and its feature repository.
The service verifies that the Project is active and invokes the existing soft-delete behavior
within its transaction, setting `deletedAt` rather than removing the row. Complete the slice by
running the real service and PostgreSQL through create, retrieve, partial update, second retrieval,
soft delete, and final not-found retrieval.

## Acceptance criteria

- [ ] `DELETE /api/v1/projects/{projectId}` marks an active Project's `deleted_at` timestamp and
      returns HTTP 204 with no response body.
- [ ] The Project row remains in the database after deletion, but get and list operations no longer
      expose it.
- [ ] Deleting a valid but unknown or already soft-deleted UUID returns HTTP 404 with
      `application/problem+json`.
- [ ] Deleting the same Project a second time returns the not-found contract rather than falsely
      reporting a second successful deletion or changing the original deletion timestamp.
- [ ] A malformed UUID path value returns HTTP 400 Problem Details.
- [ ] Unexpected deletion failures are logged and return sanitized HTTP 500 Problem Details.
- [ ] The controller delegates to exactly one delete-project feature-service method and does not
      call a repository directly.
- [ ] The delete feature service owns the transaction boundary, and the delete feature repository
      owns active-Project lookup and soft-delete persistence for this use case.
- [ ] Deletion does not delete, update, or require `code_repositories` or any other child table.
- [ ] No restore, archive, user verification, organization, owner filtering, or authorization
      behavior is introduced.
- [ ] PostgreSQL and the Project Service start successfully, Flyway migration succeeds, and the
      readiness endpoint reports ready before lifecycle verification begins.
- [ ] Runtime verification creates a valid Project using a UUID `X-User-Id`, a valid required
      architecture type, and captures the generated Project UUID.
- [ ] Runtime verification retrieves that UUID and observes `id`, `name`, `description`, and
      `architectureType`.
- [ ] Runtime verification patches at least one Project field, including verification that
      architecture type can be updated.
- [ ] Runtime verification retrieves the Project again and confirms supplied fields changed while
      omitted fields remained unchanged.
- [ ] Runtime verification deletes the Project and receives HTTP 204 with no body.
- [ ] Runtime verification retrieves the deleted UUID and receives the expected HTTP 404 RFC 9457
      Problem response.
- [ ] Runtime verification confirms the deleted Project is absent from list results and that a
      repeated PATCH or DELETE receives HTTP 404.
- [ ] Representative invalid create and PATCH requests are manually verified as HTTP 400 Problem
      responses, including missing/malformed owner context, unsupported architecture type, an empty
      PATCH, and an explicit null PATCH value.
- [ ] The complete endpoint set remains under `/api/v1/projects` and uses plain success DTOs/pages
      plus Problem Details errors consistently.
- [ ] The existing Maven verification lifecycle passes, including formatting, Checkstyle,
      compilation, and architecture checks, without adding a dedicated unit-test suite.

## Blocked by

- Blocked by `issues/002-get-project.md`.
- Blocked by `issues/003-list-projects.md`.
- Blocked by `issues/004-update-project.md`.

## User stories addressed

- User story 33
- User story 34
- User story 35
- User story 36
- User story 37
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
- User story 52
