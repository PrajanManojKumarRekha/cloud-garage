const PROJECT_RATE_LIMIT_PER_SEC = 10;

/**
 * @param {string} service
 * @param {Record<string, string>} env
 */
function readNumber(env, key, fallback) {
  const raw = env[key];
  if (raw === undefined || raw === '') {
    return fallback;
  }
  const n = Number(raw);
  if (!Number.isFinite(n) || n < 0) {
    throw new Error(`${key} must be a non-negative number, got: ${raw}`);
  }
  return n;
}

/**
 * @param {string} workloadName
 * @param {string} service - user | project
 * @param {Record<string, string>} env
 */
export function buildWorkloadScenarios(workloadName, service, env) {
  const name = (workloadName || '').trim();
  if (!['smoke', 'baseline', 'stress', 'concurrent'].includes(name)) {
    throw new Error('WORKLOAD must be smoke, baseline, stress, or concurrent');
  }

  const duration =
    env.LOAD_DURATION ||
    (name === 'smoke'
      ? '30s'
      : name === 'baseline'
        ? '2m'
        : name === 'concurrent'
          ? '3m'
          : '6m');

  /** @type {Record<string, object>} */
  const scenarios = {};

  if (name === 'smoke') {
    const vus = readNumber(env, 'LOAD_VUS', 1);
    scenarios.benchmark = {
      executor: 'constant-vus',
      vus,
      duration,
      exec: 'benchmark',
    };
    return { workloadName: name, scenarios, params: { vus, duration } };
  }

  if (name === 'concurrent') {
    const vus = readNumber(env, 'LOAD_VUS', 10);
    scenarios.benchmark = {
      executor: 'constant-vus',
      vus,
      duration,
      exec: 'benchmark',
    };
    return { workloadName: name, scenarios, params: { vus, duration } };
  }

  if (name === 'baseline') {
    let rate =
      env.LOAD_RATE !== undefined && env.LOAD_RATE !== ''
        ? readNumber(env, 'LOAD_RATE', 5)
        : service === 'project'
          ? 8
          : 5;
    if (service === 'project' && rate > PROJECT_RATE_LIMIT_PER_SEC) {
      console.warn(
        `[cloud-testing] LOAD_RATE=${rate} exceeds gateway limit (~${PROJECT_RATE_LIMIT_PER_SEC}/s). Expect 429 responses.`,
      );
    }
    const preAllocatedVUs = readNumber(env, 'LOAD_PRE_ALLOCATED_VUS', 10);
    const maxVUs = readNumber(env, 'LOAD_MAX_VUS', 20);
    scenarios.benchmark = {
      executor: 'constant-arrival-rate',
      rate,
      timeUnit: '1s',
      duration,
      preAllocatedVUs,
      maxVUs,
      exec: 'benchmark',
    };
    return {
      workloadName: name,
      scenarios,
      params: { rate, duration, preAllocatedVUs, maxVUs },
    };
  }

  const stageDuration = env.LOAD_STAGE_DURATION || '90s';
  let peak =
    env.LOAD_PEAK_RATE !== undefined && env.LOAD_PEAK_RATE !== ''
      ? readNumber(env, 'LOAD_PEAK_RATE', 40)
      : service === 'project'
        ? 25
        : 40;
  if (service === 'project' && peak > PROJECT_RATE_LIMIT_PER_SEC) {
    console.warn(
      `[cloud-testing] stress peak ${peak}/s exceeds gateway limit (~${PROJECT_RATE_LIMIT_PER_SEC}/s). 429s will be reported separately.`,
    );
  }
  const maxVUs = readNumber(env, 'LOAD_MAX_VUS', 50);
  const startRate = service === 'project' ? 2 : 5;
  const midRate = service === 'project' ? 8 : 20;

  scenarios.benchmark = {
    executor: 'ramping-arrival-rate',
    startRate,
    timeUnit: '1s',
    preAllocatedVUs: Math.min(10, maxVUs),
    maxVUs,
    stages: [
      { target: startRate, duration: stageDuration },
      { target: midRate, duration: stageDuration },
      { target: peak, duration: stageDuration },
      { target: 0, duration: '30s' },
    ],
    exec: 'benchmark',
  };

  return {
    workloadName: name,
    scenarios,
    params: { startRate, midRate, peak, stageDuration, maxVUs },
  };
}

/**
 * @param {string} workloadName
 * @param {string} service
 */
export function buildThresholds(workloadName, service) {
  const strict = workloadName === 'smoke';
  const baseline = workloadName === 'baseline';

  const thresholds = {
    'benchmark_req_duration{benchmark:true}': strict
      ? ['p(95)<1000', 'avg<800']
      : baseline
        ? ['p(95)<2000', 'avg<1500']
        : [],
    'benchmark_errors{benchmark:true}': strict
      ? ['rate==0']
      : baseline
        ? ['rate<0.01']
        : [],
  };

  if (service === 'project') {
    thresholds['benchmark_status{status:429,benchmark:true}'] = [];
  }

  const statusCodes = [
    0, 200, 201, 204, 400, 401, 403, 404, 409, 422, 429, 500, 502, 503, 504,
  ];
  for (const code of statusCodes) {
    thresholds[`benchmark_status{status:${code},benchmark:true}`] = ['count>=0'];
  }

  return thresholds;
}
