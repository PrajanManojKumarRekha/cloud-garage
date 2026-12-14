import assert from 'node:assert/strict';
import { register } from 'node:module';
import test from 'node:test';

register('../test/k6-loader.mjs', import.meta.url);

const { buildResultDocument, extractStatusCounts } = await import('./metrics.js');

const meta = {
  environment: { name: 'dev-local' },
  baseUrl: 'http://localhost:8080',
  service: 'user',
  endpointKey: 'get-or-create-current-user',
  method: 'PUT',
  pathTemplate: '/api/v1/users/me',
  workload: 'smoke',
  workloadParams: { vus: 1, duration: '30s' },
  cloudRunName: null,
};

function summaryData() {
  return {
    metrics: {
      benchmark_requests: {
        type: 'counter',
        values: { count: 120, rate: 4 },
      },
      'benchmark_requests{benchmark:true}': {
        type: 'counter',
        values: { count: 100, rate: 3.5 },
      },
      'benchmark_status{status:200,benchmark:true}': {
        type: 'counter',
        values: { count: 80, rate: 2.8 },
      },
      'benchmark_status{status:400,benchmark:true}': {
        type: 'counter',
        values: { count: 15, rate: 0.5 },
      },
      'benchmark_status{benchmark:true,status:500}': {
        type: 'counter',
        values: { count: 5, rate: 0.2 },
      },
      benchmark_status: {
        type: 'counter',
        values: { count: 100, rate: 3.5 },
      },
      iterations: { values: { count: 100, rate: 3.5 } },
      vus_max: { values: { max: 1, value: 1 } },
    },
  };
}

test('throughput uses the tagged counter rate as requests per second', () => {
  const doc = buildResultDocument(summaryData(), meta);
  assert.equal(doc.throughput.benchmarkRequests, 100);
  assert.equal(doc.throughput.requestsPerSecond, 3.5);
  assert.equal(doc.throughput.iterations, 100);
});

test('statusDistribution counts responses by HTTP status code', () => {
  const counts = extractStatusCounts(summaryData());
  assert.deepEqual(counts, { 200: 80, 400: 15, 500: 5 });

  const doc = buildResultDocument(summaryData(), meta);
  assert.deepEqual(doc.statusDistribution, { 200: 80, 400: 15, 500: 5 });
});

test('falls back to the untagged request counter when no submetric exists', () => {
  const data = summaryData();
  delete data.metrics['benchmark_requests{benchmark:true}'];
  const doc = buildResultDocument(data, meta);
  assert.equal(doc.throughput.benchmarkRequests, 120);
  assert.equal(doc.throughput.requestsPerSecond, 4);
});
