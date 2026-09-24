## Parent PRD

`issues/prd.md`

## Type

AFK

## What to build

Deliver strict partial updates through `PATCH /api/v1/projects/{projectId}`. The request contract
must distinguish omitted fields from explicitly supplied nulls. Only supplied valid fields are
changed; omitted fields retain their persisted values, and an empty string intentionally clears
the description. The patchable core fields are `name`, `description`, and `architectureType`.

A successful request returns the canonical updated Project response. The update-project feature
service owns mutation and its transaction, while its feature repository owns lookup and save
access for active Projects in this use case.

## Acceptance criteria

- [ ] `PATCH /api/v1/projects/{projectId}` returns HTTP 200 with the canonical updated Project
      response for a valid partial update.
- [ ] The canonical response contains `id`, `name`, `description`, and `architectureType` and does
      not expose owner, timestamps, deletion state, or child resources.
- [ ] Updating one field leaves every omitted Project field unchanged in persistence and in the
      returned representation.
- [ ] Updating multiple supplied fields applies all valid changes in one service transaction.
- [ ] Supplying an empty description clears the description to an empty string.
- [ ] The update request binding preserves field presence so omitted values and explicit JSON nulls
      are not treated as equivalent.
- [ ] Explicit null for any supplied Project field returns HTTP 400 RFC 9457 Problem Details.
- [ ] An empty JSON object returns HTTP 400 Problem Details because it requests no mutation.
- [ ] Supplied values enforce the create constraints: name is nonblank and at most 80 characters,
      description is at most 500 characters, and architecture type is one of `monolith`,
      `microservices`, `serverless`, `hybrid`, or `unknown`.
- [ ] A supplied valid `architectureType` updates the existing Project architecture field.
- [ ] Invalid JSON and invalid supplied field values return safe field-level validation details
      without changing the persisted Project.
- [ ] A valid but unknown or soft-deleted Project UUID returns HTTP 404 Problem Details and changes
      no record.
- [ ] A malformed UUID path value returns HTTP 400 Problem Details.
- [ ] Unexpected update failures are logged and return sanitized HTTP 500 Problem Details.
- [ ] The controller delegates to exactly one update-project feature-service method and does not
      contain mutation workflow or repository access.
- [ ] The update feature service owns the transaction boundary, and the update feature repository
      owns active-Project database access for this use case.
- [ ] PATCH does not accept or change `ownerUserId`, timestamps, `deletedAt`, or any child-resource
      field and does not read or write child tables.
- [ ] Manual runtime checks verify a single-field update, unchanged omitted fields, an empty
      description clear, an empty patch, an explicit null, an invalid value, and an unknown UUID.
- [ ] The existing Maven verification lifecycle passes without requiring dedicated unit tests.

## Blocked by

- Blocked by `issues/002-get-project.md`.

## User stories addressed

- User story 23
- User story 24
- User story 25
- User story 26
- User story 27
- User story 28
- User story 29
- User story 30
- User story 31
- User story 32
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
