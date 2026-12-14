import { loadAuth0ClientConfig, getAccessToken, assertTokenUsable } from './auth.js';
import { warmUpGateway, provisionUser, listAccessibleProjects } from './requests.js';
import { resolveTestUsersFilePath, sliceTestUserRoster } from './multi-user-roster.js';

export const EXPECTED_MULTI_USER_COUNT = 50;

/**
 * @param {Record<string, string>} env
 */
export function isMultiUserEnabled(env) {
  return (env.MULTI_USER || '').trim().toLowerCase() === 'true';
}

/** @type {unknown[] | null} */
let rosterParsedAtInit = null;
/** @type {string | null} */
let rosterFilePathAtInit = null;

/**
 * Called from runner.js init only (k6 open() paths are relative to the caller’s module).
 * @param {string} filePath
 * @param {unknown[]} parsed
 */
export function bindMultiUserRosterAtInit(filePath, parsed) {
  rosterFilePathAtInit = filePath;
  rosterParsedAtInit = parsed;
}

/**
 * @param {string} workload
 */
function estimateRunDurationSeconds(workload) {
  if (workload === 'smoke') {
    return 60;
  }
  if (workload === 'baseline') {
    return 180;
  }
  return 400;
}

/**
 * @param {Record<string, string>} env
 * @param {number} count
 */
function loadTestUsersFromFile(env, count) {
  const filePath = resolveTestUsersFilePath(env);
  if (rosterFilePathAtInit && filePath !== rosterFilePathAtInit) {
    throw new Error(
      `AUTH0_TEST_USERS_FILE=${filePath} does not match init path ${rosterFilePathAtInit}. ` +
        'Restart k6 after changing AUTH0_TEST_USERS_FILE.',
    );
  }
  if (rosterParsedAtInit === null) {
    throw new Error(
      'Multi-user roster was not loaded at init. Set MULTI_USER=true and ensure the file is readable.',
    );
  }
  return sliceTestUserRoster(rosterParsedAtInit, filePath, count);
}

/**
 * Authenticate synthetic users, validate JWTs, and load each user's project IDs (setup only).
 * @param {Record<string, string>} env
 * @param {{
 *   environment: { name: string, baseUrl: string },
 *   service: string,
 *   endpointKey: string,
 *   endpoint: object,
 *   workload: string,
 *   workloadParams: object,
 * }} selection
 */
export function runMultiUserSetup(env, selection) {
  const auth = loadAuth0ClientConfig(env);
  const userCount = readOptionalUserCount(env);
  const entries = loadTestUsersFromFile(env, userCount);

  const minRemainingSeconds = estimateRunDurationSeconds(selection.workload) + 120;
  const baseUrl = selection.environment.baseUrl;

  if (selection.environment.name === 'dev-cloud') {
    warmUpGateway(baseUrl);
  }

  /** @type {{ index: number, token: string, projectIds: string[] }[]} */
  const users = [];

  for (let i = 0; i < entries.length; i++) {
    const entry = entries[i];
    const email = (entry.email || '').trim();
    const password = (entry.password || '').trim();
    if (!email || !password) {
      throw new Error(`Test user at index ${i + 1} in auth0-test-users.json is missing email or password`);
    }

    let token;
    try {
      token = getAccessToken({ ...auth, email, password });
    } catch (err) {
      throw new Error(`Auth0 login failed for test user ${i + 1} (${email}): ${err.message}`);
    }

    try {
      assertTokenUsable(token, {
        audience: auth.audience,
        domain: auth.domain,
        minRemainingSeconds: minRemainingSeconds,
      });
    } catch (err) {
      throw new Error(`JWT validation failed for test user ${i + 1} (${email}): ${err.message}`);
    }

    const ctx = { baseUrl, token };
    try {
      provisionUser(ctx);
    } catch (err) {
      throw new Error(`User provisioning failed for test user ${i + 1} (${email}): ${err.message}`);
    }

    let projectIds = [];
    if (selection.service === 'project') {
      try {
        projectIds = listAccessibleProjects(ctx);
      } catch (err) {
        throw new Error(
          `Project list failed for test user ${i + 1} (${email}): ${err.message}`,
        );
      }
      if (projectIds.length === 0) {
        throw new Error(
          `Test user ${i + 1} (${email}) has no accessible projects; multi-user setup aborted`,
        );
      }
    }

    users.push({
      index: typeof entry.index === 'number' ? entry.index : i + 1,
      token,
      projectIds,
    });
  }

  console.log(
    `Multi-user setup: ${users.length} users authenticated` +
      (selection.service === 'project'
        ? `; project IDs loaded (${users.reduce((n, u) => n + u.projectIds.length, 0)} total)`
        : ''),
  );

  return {
    multiUser: true,
    users,
    projectId: null,
    createdFixture: false,
    meta: {
      environment: selection.environment,
      baseUrl,
      service: selection.service,
      endpointKey: selection.endpointKey,
      method: selection.endpoint.method,
      pathTemplate: selection.endpoint.pathTemplate,
      workload: selection.workload,
      workloadParams: selection.workloadParams,
      multiUserCount: users.length,
    },
  };
}

/**
 * @param {Record<string, string>} env
 */
function readOptionalUserCount(env) {
  const raw = (env.MULTI_USER_COUNT || '').trim();
  if (!raw) {
    return EXPECTED_MULTI_USER_COUNT;
  }
  const n = Number(raw);
  if (!Number.isFinite(n) || n < 1 || n > EXPECTED_MULTI_USER_COUNT) {
    throw new Error(`MULTI_USER_COUNT must be between 1 and ${EXPECTED_MULTI_USER_COUNT}`);
  }
  return Math.floor(n);
}