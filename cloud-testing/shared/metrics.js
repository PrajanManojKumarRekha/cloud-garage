import { Trend, Counter, Rate } from 'k6/metrics';

export const benchmarkReqDuration = new Trend('benchmark_req_duration', true);
export const benchmarkRequests = new Counter('benchmark_requests');
export const benchmarkErrors = new Rate('benchmark_errors');
export const benchmarkStatus = new Counter('benchmark_status');

/**
 * @param {import('k6/http').RefinedResponse} response
 * @param {boolean} bodyOk
 */
export function recordBenchmark(response, bodyOk) {
  const status = response.status;
  const tags = {
    benchmark: 'true',
    status: String(status),
    status_class: `${Math.floor(status / 100)}xx`,
  };

  benchmarkReqDuration.add(response.timings.duration, tags);
  benchmarkRequests.add(1, tags);
  benchmarkStatus.add(1, tags);

  const statusOk = status >= 200 && status < 400;
  const failed = !statusOk || !bodyOk;
  benchmarkErrors.add(failed ? 1 : 0, tags);
}

/**
 * Whitelisted JSON summary for results/ (no tokens).
 * @param {object} data - k6 handleSummary data
 * @param {object} meta
 */
export function buildResultDocument(data, meta) {
  const durationMetric = data.metrics['benchmark_req_duration'];
  const durationTagged = durationMetric?.values?.['benchmark:true'] ?? durationMetric?.values;

  const errorMetric = data.metrics['benchmark_errors'];
  const errorRate =
    errorMetric?.values?.['benchmark:true;rate'] ??
    errorMetric?.values?.rate ??
    errorMetric?.values?.['rate'];

  const requestMetric = benchmarkRequestMetric(data);
  const requestCount = requestMetric?.values?.count ?? null;
  const requestsPerSecond = requestMetric?.values?.rate ?? null;

  const env = typeof __ENV === 'undefined' ? {} : __ENV;

  return {
    schemaVersion: 1,
    generatedAt: new Date().toISOString(),
    k6Version: env.K6_VERSION || 'unknown',
    gitSha: env.GIT_SHA || null,
    environment: meta.environment,
    baseUrl: meta.baseUrl,
    service: meta.service,
    endpoint: meta.endpointKey,
    method: meta.method,
    pathTemplate: meta.pathTemplate,
    workload: meta.workload,
    workloadParams: meta.workloadParams,
    latency: durationTagged
      ? {
          avg: durationTagged.avg,
          min: durationTagged.min,
          med: durationTagged.med,
          max: durationTagged.max,
          p90: durationTagged['p(90)'],
          p95: durationTagged['p(95)'],
          p99: durationTagged['p(99)'],
        }
      : null,
    throughput: {
      benchmarkRequests: requestCount ?? null,
      requestsPerSecond: requestsPerSecond ?? null,
      iterations: data.metrics.iterations?.values?.count ?? null,
    },
    errorRate: errorRate ?? null,
    virtualUsers: {
      max: data.metrics.vus_max?.values?.max ?? null,
    },
    statusDistribution: extractStatusCounts(data),
    thresholdResults: summarizeThresholds(data),
    cloudRunName: meta.cloudRunName ?? null,
    multiUser: meta.multiUserCount != null ? { userCount: meta.multiUserCount } : null,
  };
}

function benchmarkRequestMetric(data) {
  return (
    data.metrics['benchmark_requests{benchmark:true}'] ??
    data.metrics.benchmark_requests
  );
}

/**
 * k6 emits one submetric per threshold tag set. Counts live on
 * `benchmark_status{status:200,benchmark:true}.values.count`, not inside
 * the parent counter's values object.
 */
export function extractStatusCounts(data) {
  const out = {};
  for (const [name, metric] of Object.entries(data.metrics ?? {})) {
    const tags = name.match(/^benchmark_status\{([^}]*)\}$/);
    if (!tags) {
      continue;
    }
    const status = tags[1].match(/(?:^|,)status:(\d+)(?:,|$)/);
    if (!status) {
      continue;
    }
    const count = metric?.values?.count;
    if (typeof count !== 'number') {
      continue;
    }
    out[status[1]] = count;
  }
  return out;
}

function summarizeThresholds(data) {
  const out = [];
  for (const [name, metric] of Object.entries(data.metrics)) {
    if (metric.thresholds) {
      for (const [expr, result] of Object.entries(metric.thresholds)) {
        out.push({ metric: name, expression: expr, ok: result.ok });
      }
    }
  }
  return out;
}
