/**
 * Pure roster parsing (no k6 open()); unit-testable under Node.
 *
 * @param {unknown} parsed
 * @param {string} filePath - label for error messages only
 * @param {number} count
 */
export function sliceTestUserRoster(parsed, filePath, count) {
  if (!Array.isArray(parsed)) {
    throw new Error(`${filePath} must contain a JSON array of test users`);
  }
  if (parsed.length < count) {
    throw new Error(
      `${filePath} has ${parsed.length} users; need at least ${count} for multi-user mode`,
    );
  }
  return parsed.slice(0, count);
}

/**
 * @param {Record<string, string>} env
 */
export function resolveTestUsersFilePath(env) {
  const fromEnv = env?.AUTH0_TEST_USERS_FILE ?? env?.auth0_test_users_file;
  const path = (fromEnv || 'auth0-test-users.json').trim();
  if (!path) {
    throw new Error('AUTH0_TEST_USERS_FILE resolved to an empty path');
  }
  return path;
}