import { textSummary } from 'https://jslib.k6.io/k6-summary/0.1.0/index.js';

import { resolveEnvironment } from './config/environments.js';
import { buildWorkloadScenarios, buildThresholds } from './config/workloads.js';
import { userEndpoints, userEndpointKeys } from './services/user/endpoints.js';
import { projectEndpoints, projectEndpointKeys } from './services/project/endpoints.js';
import { loadAuthConfig, getAccessToken, assertTokenUsable } from './shared/auth.js';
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

export const options = {
  scenarios: selection.scenarios,
  thresholds: buildThresholds(selection.workload, selection.service),
  summaryTrendStats: ['avg', 'min', 'med', 'max', 'p(90)', 'p(95)', 'p(99)'],
  cloud: {
    name: `cloud-garage-${selection.environment.name}-${selection.service}-${selection.endpointKey}-${selection.workload}`,
  },
};

export function setup() {
  const auth = loadAuthConfig(__ENV);
  const token = getAccessToken(auth);

  const runDurationGuessSec = selection.workload === 'smoke' ? 60 : selection.workload === 'baseline' ? 180 : 400;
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
  const ctx = {
    baseUrl: setupData.meta.baseUrl,
    token: setupData.token,
    projectId: setupData.projectId,
  };

  const endpoint = SERVICE_ENDPOINTS[setupData.meta.service][setupData.meta.endpointKey];
  const response = sendEndpointRequest(endpoint, ctx, true);
  const { bodyOk } = validateEndpointResponse(response, endpoint, ctx);
  recordBenchmark(response, bodyOk);
}

export function teardown(setupData) {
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
  };

  const doc = buildResultDocument(data, docMeta);
  const ts = doc.generatedAt.replace(/[:.]/g, '-');
  const fileName = `results/${ts}_${selection.environment.name}_${selection.service}_${selection.endpointKey}_${selection.workload}.json`;

  return {
    stdout: textSummary(data, { indent: ' ', enableColors: true }),
    [fileName]: JSON.stringify(doc, null, 2),
  };
}
