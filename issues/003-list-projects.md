## Parent PRD

`issues/prd.md`

## Type

AFK

## What to build

Deliver paginated collection retrieval through `GET /api/v1/projects`. The endpoint must return a
stable, plain page DTO of canonical Project responses instead of serializing a Spring persistence
page. It must apply bounded pagination, deterministic ordering, and an explicit sort-field
allowlist while excluding soft-deleted Projects.

The controller delegates once to a list-projects feature service. That service owns pagination and
sorting policy and obtains the requested active page through its feature repository against the
existing Project entity.

## Acceptance criteria

- [ ] `GET /api/v1/projects` returns HTTP 200 and a page DTO with `content`, `page`, `size`,
      `totalElements`, `totalPages`, and `last`.
- [ ] Each content item is the canonical Project response and no entity or Spring `PageImpl`
      representation leaks into JSON.
- [ ] Each content item contains only `id`, `name`, `description`, and `architectureType`; owner,
      timestamps, deletion markers, and child-resource data are not exposed.
- [ ] A database with no active Projects returns HTTP 200 with empty content and internally
      consistent page metadata.
- [ ] Rows whose `deleted_at` is set are excluded from content and page totals.
- [ ] Requests without pagination parameters use page 0 and a default page size of 20.
- [ ] Page size is capped at 100 so a client cannot request an unbounded collection.
- [ ] Supported sorting uses the explicit allowlist `id`, `name`, and `architectureType`;
      persistence-only, child-resource, and other fields are rejected.
- [ ] Ordering includes the Project UUID as a tie-breaker when the requested sort is not already
      unique, preventing unstable movement between pages.
- [ ] Invalid page, size, sort direction, or unsupported sort field input returns HTTP 400 RFC 9457
      Problem Details.
- [ ] Unexpected listing failures are logged and return sanitized HTTP 500 Problem Details.
- [ ] The controller calls exactly one list-projects feature-service method and never calls a
      repository directly.
- [ ] The list feature service owns collection policy, and the list feature repository owns
      paginated active-Project database access for this use case.
- [ ] Listing does not read, join, or depend on `code_repositories` or any other child table/entity.
- [ ] Manual runtime checks cover an empty page, a populated default page, a bounded page-size
      request, and one invalid sort request.
- [ ] The existing Maven verification lifecycle passes without requiring dedicated unit tests.

## Blocked by

- Blocked by `issues/001-create-project.md`.

## User stories addressed

- User story 16
- User story 17
- User story 18
- User story 19
- User story 20
- User story 21
- User story 22
- User story 38
- User story 39
- User story 40
- User story 41
- User story 42
- User story 43
- User story 44
- User story 45
- User story 46
- User story 49
