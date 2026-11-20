import assert from 'node:assert/strict';
import test from 'node:test';

const { selectUserAndProject, selectUser, selectUserAndProjectForVu, selectUserForVu } =
  await import('../shared/multi-user-rotation.js');

const USERS = Array.from({ length: 50 }, (_, i) => ({
  index: i + 1,
  token: `token-${i}`,
  projectIds: Array.from({ length: 10 }, (_, p) => `proj-${i}-${p}`),
}));

test('selectUserAndProject rotates user every iteration', () => {
  assert.equal(selectUserAndProject(USERS, 0).userIndex, 0);
  assert.equal(selectUserAndProject(USERS, 0).projectIndex, 0);
  assert.equal(selectUserAndProject(USERS, 0).projectId, 'proj-0-0');

  assert.equal(selectUserAndProject(USERS, 1).userIndex, 1);
  assert.equal(selectUserAndProject(USERS, 1).projectId, 'proj-1-0');

  assert.equal(selectUserAndProject(USERS, 49).userIndex, 49);
});

test('selectUserAndProject advances project index every 50 iterations', () => {
  const at50 = selectUserAndProject(USERS, 50);
  assert.equal(at50.userIndex, 0);
  assert.equal(at50.projectIndex, 1);
  assert.equal(at50.projectId, 'proj-0-1');

  const at100 = selectUserAndProject(USERS, 100);
  assert.equal(at100.userIndex, 0);
  assert.equal(at100.projectIndex, 2);
  assert.equal(at100.projectId, 'proj-0-2');
});

test('selectUserAndProject cycles through 500 user-project pairs', () => {
  const first = selectUserAndProject(USERS, 0);
  const afterCycle = selectUserAndProject(USERS, 500);
  assert.deepEqual(
    { userIndex: afterCycle.userIndex, projectId: afterCycle.projectId },
    { userIndex: first.userIndex, projectId: first.projectId },
  );
});

test('selectUser rotates tokens without project context', () => {
  assert.equal(selectUser(USERS, 7).userIndex, 7);
  assert.equal(selectUser(USERS, 7).token, 'token-7');
  assert.equal(selectUser(USERS, 51).userIndex, 1);
});

test('selectUserAndProjectForVu pins VU id to the same user', () => {
  const first = selectUserAndProjectForVu(USERS, 1, 0);
  const later = selectUserAndProjectForVu(USERS, 1, 3);
  assert.equal(first.userIndex, 0);
  assert.equal(later.userIndex, 0);
  assert.equal(later.projectIndex, 3);
  assert.equal(later.projectId, 'proj-0-3');

  const vu25 = selectUserAndProjectForVu(USERS, 25, 0);
  assert.equal(vu25.userIndex, 24);
  assert.equal(vu25.projectId, 'proj-24-0');

  const vu50 = selectUserAndProjectForVu(USERS, 50, 11);
  assert.equal(vu50.userIndex, 49);
  assert.equal(vu50.projectIndex, 1);
  assert.equal(vu50.projectId, 'proj-49-1');
});

test('selectUserAndProjectForVu does not use another users projects', () => {
  for (let vu = 1; vu <= 50; vu++) {
    const pick = selectUserAndProjectForVu(USERS, vu, 4);
    assert.equal(pick.userIndex, vu - 1);
    assert.equal(pick.projectId, `proj-${vu - 1}-4`);
  }
});

test('selectUserForVu pins a user without rotating by iteration', () => {
  assert.equal(selectUserForVu(USERS, 10).userIndex, 9);
  assert.equal(selectUserForVu(USERS, 10).token, 'token-9');
});

test('selectUserAndProject rejects empty project list', () => {
  assert.throws(
    () => selectUserAndProject([{ token: 't', projectIds: [] }], 0),
    /no project IDs/i,
  );
});