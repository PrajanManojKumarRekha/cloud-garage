import http from 'k6/http';
import { check } from 'k6';

const BENCHMARK_FALSE = { benchmark: 'false' };

/**
 * @param {import('../services/types.js').EndpointDefinition} endpoint
 * @param {{ baseUrl: string, token: string, projectId?: string }} ctx
 */
export function buildPath(endpoint, ctx) {
  let path = endpoint.pathTemplate;
  if (endpoint.pathParams) {
    for (const param of endpoint.pathParams) {
      const value = ctx[param];
      if (!value) {
        throw new Error(`Missing path param ${param} for ${endpoint.pathTemplate}`);
      }
      path = path.replace(`{${param}}`, value);
    }
  }
  return `${ctx.baseUrl}${path}`;
}

/**
 * @param {import('../services/types.js').EndpointDefinition} endpoint
 * @param {{ baseUrl: string, token: string, projectId?: string }} ctx
 * @param {boolean} forBenchmark
 */
export function sendEndpointRequest(endpoint, ctx, forBenchmark) {
  const url = buildPath(endpoint, ctx);
  const tags = {
    benchmark: forBenchmark ? 'true' : 'false',
    name: `${endpoint.method} ${endpoint.pathTemplate}`,
  };
  const params = {
    headers: {
      Authorization: `Bearer ${ctx.token}`,
      Accept: 'application/json',
    },
    tags,
    timeout: '30s',
  };

  let body = endpoint.body;
  if (body !== undefined && body !== null) {
    params.headers['Content-Type'] = 'application/json';
    return http.request(endpoint.method, url, JSON.stringify(body), params);
  }

  return http.request(endpoint.method, url, null, params);
}

/**
 * @param {import('k6/http').RefinedResponse} response
 * @param {import('../services/types.js').EndpointDefinition} endpoint
 * @param {object} ctx
 */
export function validateEndpointResponse(response, endpoint, ctx) {
  const statusOk = response.status === endpoint.expectedStatus;
  let bodyOk = true;
  let parsed = null;

  if (endpoint.validateBody) {
    try {
      parsed = response.json();
      bodyOk = endpoint.validateBody(parsed, ctx);
    } catch {
      bodyOk = false;
    }
  }

  check(response, {
    'status matches expected': () => statusOk,
    'body valid': () => bodyOk,
  });

  return { statusOk, bodyOk, parsed };
}

/**
 * @param {string} baseUrl
 */
export function warmUpGateway(baseUrl) {
  const res = http.get(`${baseUrl}/actuator/health/readiness`, {
    tags: { ...BENCHMARK_FALSE, name: 'warmup readiness' },
    timeout: '60s',
  });
  if (res.status !== 200) {
    throw new Error(
      `Gateway readiness failed (HTTP ${res.status}). For dev-cloud, wait for cold start or merge SCRUM-122 for User Service.`,
    );
  }
}

/**
 * @param {{ baseUrl: string, token: string }} ctx
 */
export function provisionUser(ctx) {
  const res = sendEndpointRequest(
    {
      method: 'PUT',
      pathTemplate: '/api/v1/users/me',
      expectedStatus: 200,
      validateBody: (body) => body?.status === 'ACTIVE',
    },
    ctx,
    false,
  );
  if (res.status === 422) {
    throw new Error(
      'User provisioning failed: PROFILE_CLAIMS_REQUIRED (verified email claims missing on token)',
    );
  }
  if (res.status === 503) {
    throw new Error(
      'User identity resolution unavailable (503). Is User Service running and USER_SERVICE_URI set on the gateway?',
    );
  }
  if (res.status !== 200) {
    throw new Error(`User provisioning failed: HTTP ${res.status}`);
  }
  return res.json();
}

/**
 * @param {{ baseUrl: string, token: string }} ctx
 * @param {string} [existingProjectId]
 */
export function ensureProjectFixture(ctx, existingProjectId) {
  if (existingProjectId) {
    return { projectId: existingProjectId, created: false };
  }

  const suffix = Date.now();
  const createRes = http.post(
    `${ctx.baseUrl}/api/v1/projects`,
    JSON.stringify({
      name: `k6-fixture-${suffix}`.slice(0, 80),
      description: 'k6 load test fixture',
      architectureType: 'unknown',
    }),
    {
      headers: {
        Authorization: `Bearer ${ctx.token}`,
        'Content-Type': 'application/json',
      },
      tags: { benchmark: 'false', name: 'POST /api/v1/projects (fixture)' },
      timeout: '30s',
    },
  );

  if (createRes.status !== 201) {
    throw new Error(`Fixture project create failed: HTTP ${createRes.status}`);
  }

  const project = createRes.json();
  if (!project.id) {
    throw new Error('Fixture project response missing id');
  }

  return { projectId: project.id, created: true };
}

/**
 * Lists project IDs the bearer token may access (setup only; not benchmarked).
 * @param {{ baseUrl: string, token: string }} ctx
 * @returns {string[]}
 */
export function listAccessibleProjects(ctx) {
  const projectIds = [];
  let page = 0;
  const size = 50;

  while (true) {
    const url = `${ctx.baseUrl}/api/v1/projects?page=${page}&size=${size}&sort=id,asc`;
    const res = http.get(url, {
      headers: {
        Authorization: `Bearer ${ctx.token}`,
        Accept: 'application/json',
      },
      tags: { benchmark: 'false', name: 'GET /api/v1/projects (setup)' },
      timeout: '30s',
    });

    if (res.status !== 200) {
      throw new Error(`List projects failed: HTTP ${res.status}`);
    }

    const body = res.json();
    const content = body?.content;
    if (!Array.isArray(content)) {
      throw new Error('List projects response missing content array');
    }

    for (const item of content) {
      if (item?.id) {
        projectIds.push(String(item.id));
      }
    }

    if (body.last === true) {
      break;
    }
    page += 1;
    if (page > 20) {
      throw new Error('List projects pagination exceeded safety limit');
    }
  }

  return projectIds;
}

/**
 * @param {{ baseUrl: string, token: string }} ctx
 * @param {string} projectId
 */
export function deleteProjectFixture(ctx, projectId) {
  const res = http.del(`${ctx.baseUrl}/api/v1/projects/${projectId}`, null, {
    headers: { Authorization: `Bearer ${ctx.token}` },
    tags: { benchmark: 'false', name: 'DELETE /api/v1/projects/{id} (fixture)' },
    timeout: '30s',
  });
  if (res.status !== 204 && res.status !== 404) {
    console.warn(`Fixture cleanup returned HTTP ${res.status} for project ${projectId}`);
  }
}
