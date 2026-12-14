import assert from 'node:assert/strict';
import test from 'node:test';

const { sliceTestUserRoster, resolveTestUsersFilePath } = await import(
  '../shared/multi-user-roster.js'
);

test('resolveTestUsersFilePath defaults and overrides', () => {
  assert.equal(resolveTestUsersFilePath({}), 'auth0-test-users.json');
  assert.equal(
    resolveTestUsersFilePath({ AUTH0_TEST_USERS_FILE: 'custom/roster.json' }),
    'custom/roster.json',
  );
});

test('sliceTestUserRoster returns first N users', () => {
  const roster = [{ email: 'a' }, { email: 'b' }, { email: 'c' }];
  assert.deepEqual(sliceTestUserRoster(roster, 'auth0-test-users.json', 2), [
    { email: 'a' },
    { email: 'b' },
  ]);
});

test('sliceTestUserRoster rejects short roster', () => {
  assert.throws(
    () => sliceTestUserRoster([{ email: 'a' }], 'auth0-test-users.json', 50),
    /need at least 50/,
  );
});