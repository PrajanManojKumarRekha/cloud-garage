import { textSummary } from 'https://jslib.k6.io/k6-summary/0.1.0/index.js';
import exec from 'k6/execution';

import { resolveEnvironment } from './config/environments.js';
import { buildWorkloadScenarios, buildThresholds } from './config/workloads.js';
import { userEndpoints, userEndpointKeys } from './services/user/endpoints.js';
import { projectEndpoints, projectEndpointKeys } from './services/project/endpoints.js';
import { loadAuthConfig, getAccessToken, assertTokenUsable } from './shared/auth.js';
import {
  isMultiUserEnabled,
  runMultiUserSetup,
  EXPECTED_MULTI_USER_COUNT,
  bindMultiUserRosterAtInit,
} from './shared/multi-user.js';
import { resolveTestUsersFilePath } from './shared/multi-user-roster.js';
import {
  selectUserAndProject,
  selectUser,
  selectUserAndProjectForVu,
  selectUserForVu,
} from './shared/multi-user-rotation.js';
import {
  sendEndpointRequest,
  validateEndpointResponse,
  warmUpGateway,
  provisionUser,
  ensureProjectFixture,
  deleteProjectFixture,
} from './shared/requests.js';
import {
  recordBenchmark,
  buildResultDocument,
} from './shared/metrics.js';

const SERVICE_ENDPOINTS = {
  user: userEndpoints,
  project: projectEndpoints,
};

function listCatalog() {
  console.log('Cloud Garage k6 endpoints:\n');
  console.log('  user:', userEndpointKeys.join(', '));
  console.log('  project:', projectEndpointKeys.join(', '));
}

function resolveSelection(env) {
  const service = (env.SERVICE || '').trim();
  const endpointKey = (env.ENDPOINT || '').trim();
  const workload = (env.WORKLOAD || '').trim();

  if (!service || !endpointKey || !workload) {
    throw new Error('SERVICE, ENDPOINT, and WORKLOAD are required (or LIST_ENDPOINTS=true)');
  }

  const catalog = SERVICE_ENDPOINTS[service];
  if (!catalog) {
    throw new Error(`Unknown SERVICE: ${service}. Use user or project`);
  }

  const endpoint = catalog[endpointKey];
  if (!endpoint) {
    throw new Error(
      `Unknown ENDPOINT: ${endpointKey} for service ${service}. Valid: ${Object.keys(catalog).join(', ')}`,
    );
  }

  const environment = resolveEnvironment(env);
  const { scenarios, params: workloadParams, workloadName } = buildWorkloadScenarios(
    workload,
    service,
    env,
  );

  return {
    environment,
    service,
    endpointKey,
    endpoint,
    workload: workloadName,
    workloadParams,
    scenarios,
  };
}

if (__ENV.LIST_ENDPOINTS === 'true') {
  listCatalog();
  throw new Error('Endpoint catalog printed. Set SERVICE, ENDPOINT, and WORKLOAD to run a test.');
}

const selection = resolveSelection(__ENV);
const multiUserEnabled = isMultiUserEnabled(__ENV);

if (multiUserEnabled) {
  const rosterPath = resolveTestUsersFilePath(__ENV);
  try {
    // k6 global open(): init context only; never import from 'k6'. Path is relative to runner.js.
    bindMultiUserRosterAtInit(rosterPath, JSON.parse(open(rosterPath)));
  } catch (err) {
    const detail = err && err.message ? err.message : String(err);
    throw new Error(
      `Could not read ${rosterPath} at init: ${detail}. AUTH0_TEST_USERS_FILE is relative to cloud-testing/runner.js.`,
    );
  }
}

export const options = {
  scenarios: selection.scenarios,
  thresholds: buildThresholds(selection.workload, selection.service),
  summaryTrendStats: ['avg', 'min', 'med', 'max', 'p(90)', 'p(95)', 'p(99)'],
  cloud: {
    name: `cloud-garage-${selection.environment.name}-${selection.service}-${selection.endpointKey}-${selection.workload}`,
  },
};

export function setup() {
  if (isMultiUserEnabled(__ENV)) {
    return runMultiUserSetup(__ENV, selection);
  }

  const auth = loadAuthConfig(__ENV);
  const token = getAccessToken(auth);

  const runDurationGuessSec =
    selection.workload === 'smoke'
      ? 60
      : selection.workload === 'baseline'
        ? 180
        : selection.workload === 'concurrent'
          ? 240
          : 400;
  assertTokenUsable(token, {
    audience: auth.audience,
    domain: auth.domain,
    minRemainingSeconds: runDurationGuessSec + 60,
  });

  const ctx = {
    baseUrl: selection.environment.baseUrl,
    token,
  };

  if (selection.environment.name === 'dev-cloud') {
    warmUpGateway(ctx.baseUrl);
  }

  provisionUser(ctx);

  let projectId = (__ENV.FIXTURE_PROJECT_ID || '').trim();
  let createdFixture = false;

  if (selection.service === 'project') {
    const fixture = ensureProjectFixture(ctx, projectId || undefined);
    projectId = fixture.projectId;
    createdFixture = fixture.created;
  }

  return {
    token,
    projectId: projectId || null,
    createdFixture,
    meta: {
      environment: selection.environment,
      baseUrl: selection.environment.baseUrl,
      service: selection.service,
      endpointKey: selection.endpointKey,
      method: selection.endpoint.method,
      pathTemplate: selection.endpoint.pathTemplate,
      workload: selection.workload,
      workloadParams: selection.workloadParams,
    },
  };
}

export function benchmark(setupData) {
  const endpoint = SERVICE_ENDPOINTS[setupData.meta.service][setupData.meta.endpointKey];

  /** @type {{ baseUrl: string, token: string, projectId?: string | null }} */
  let ctx;
  if (setupData.multiUser) {
    const pinToVu = setupData.meta.workload === 'concurrent';
    const iteration = exec.scenario.iterationInTest;
    if (setupData.meta.service === 'project') {
      const pick = pinToVu
        ? selectUserAndProjectForVu(
            setupData.users,
            exec.vu.idInTest,
            exec.vu.iterationInScenario,
          )
        : selectUserAndProject(setupData.users, iteration);
      ctx = {
        baseUrl: setupData.meta.baseUrl,
        token: pick.token,
        projectId: pick.projectId,
      };
    } else {
      const pick = pinToVu
        ? selectUserForVu(setupData.users, exec.vu.idInTest)
        : selectUser(setupData.users, iteration);
      ctx = {
        baseUrl: setupData.meta.baseUrl,
        token: pick.token,
        projectId: null,
      };
    }
  } else {
    ctx = {
      baseUrl: setupData.meta.baseUrl,
      token: setupData.token,
      projectId: setupData.projectId,
    };
  }
  const response = sendEndpointRequest(endpoint, ctx, true);
  const { bodyOk } = validateEndpointResponse(response, endpoint, ctx);
  recordBenchmark(response, bodyOk);
}

export function teardown(setupData) {
  if (setupData.multiUser) {
    return;
  }
  if (setupData.createdFixture && setupData.projectId) {
    deleteProjectFixture(
      { baseUrl: setupData.meta.baseUrl, token: setupData.token },
      setupData.projectId,
    );
  }
}

export function handleSummary(data) {
  const docMeta = {
    environment: { name: selection.environment.name },
    baseUrl: selection.environment.baseUrl,
    service: selection.service,
    endpointKey: selection.endpointKey,
    method: selection.endpoint.method,
    pathTemplate: selection.endpoint.pathTemplate,
    workload: selection.workload,
    workloadParams: selection.workloadParams,
    cloudRunName: options.cloud?.name ?? null,
    multiUserCount: multiUserEnabled
      ? Number(__ENV.MULTI_USER_COUNT || EXPECTED_MULTI_USER_COUNT)
      : null,
  };

  const doc = buildResultDocument(data, docMeta);
  const ts = doc.generatedAt.replace(/[:.]/g, '-');
  const fileName = `results/${ts}_${selection.environment.name}_${selection.service}_${selection.endpointKey}_${selection.workload}.json`;

  return {
    stdout: textSummary(data, { indent: ' ', enableColors: true }),
    [fileName]: JSON.stringify(doc, null, 2),
  };
}
