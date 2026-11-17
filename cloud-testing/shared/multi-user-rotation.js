/**
 * Pure rotation logic for multi-user benchmarks (unit-testable without k6).
 *
 * @typedef {{ token: string, projectIds: string[], index?: number }} MultiUserRecord
 */

/**
 * @param {MultiUserRecord[]} users
 * @param {number} iterationInTest - k6 exec.scenario.iterationInTest (global iteration counter)
 */
export function selectUserAndProject(users, iterationInTest) {
  if (!Array.isArray(users) || users.length === 0) {
    throw new Error('Multi-user benchmark requires at least one authenticated user');
  }

  const iteration = Math.max(0, Math.floor(Number(iterationInTest)) || 0);
  const userCount = users.length;
  const userIndex = iteration % userCount;
  const user = users[userIndex];

  const projectIds = user.projectIds || [];
  if (projectIds.length === 0) {
    throw new Error(`User index ${userIndex} has no project IDs for project benchmarks`);
  }

  const projectIndex = Math.floor(iteration / userCount) % projectIds.length;

  return {
    userIndex,
    projectIndex,
    token: user.token,
    projectId: projectIds[projectIndex],
  };
}

/**
 * Rotates only the user token (for user-service endpoints without project context).
 * @param {MultiUserRecord[]} users
 * @param {number} iterationInTest
 */
/**
 * Pins one authenticated user to a k6 VU (`exec.vu.idInTest`, 1-based) and
 * rotates that user's projects by the VU's own iteration (`exec.vu.iterationInScenario`).
 * @param {MultiUserRecord[]} users
 * @param {number} vuIdInTest
 * @param {number} iterationInScenario
 */
export function selectUserAndProjectForVu(users, vuIdInTest, iterationInScenario) {
  if (!Array.isArray(users) || users.length === 0) {
    throw new Error('Multi-user benchmark requires at least one authenticated user');
  }

  const vu = Math.max(1, Math.floor(Number(vuIdInTest)) || 1);
  const userIndex = (vu - 1) % users.length;
  const user = users[userIndex];
  const projectIds = user.projectIds || [];
  if (projectIds.length === 0) {
    throw new Error(`User index ${userIndex} has no project IDs for project benchmarks`);
  }

  const iteration = Math.max(0, Math.floor(Number(iterationInScenario)) || 0);
  const projectIndex = iteration % projectIds.length;

  return {
    userIndex,
    projectIndex,
    token: user.token,
    projectId: projectIds[projectIndex],
  };
}

/**
 * @param {MultiUserRecord[]} users
 * @param {number} vuIdInTest
 */
export function selectUserForVu(users, vuIdInTest) {
  if (!Array.isArray(users) || users.length === 0) {
    throw new Error('Multi-user benchmark requires at least one authenticated user');
  }
  const vu = Math.max(1, Math.floor(Number(vuIdInTest)) || 1);
  const userIndex = (vu - 1) % users.length;
  return {
    userIndex,
    token: users[userIndex].token,
  };
}

export function selectUser(users, iterationInTest) {
  if (!Array.isArray(users) || users.length === 0) {
    throw new Error('Multi-user benchmark requires at least one authenticated user');
  }

  const iteration = Math.max(0, Math.floor(Number(iterationInTest)) || 0);
  const userIndex = iteration % users.length;
  return {
    userIndex,
    token: users[userIndex].token,
  };
}