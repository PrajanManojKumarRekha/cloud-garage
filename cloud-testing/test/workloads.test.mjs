import assert from 'node:assert/strict';
import test from 'node:test';

const { buildWorkloadScenarios } = await import('../config/workloads.js');

test('concurrent defaults to 10 constant VUs for 3m', () => {
  const built = buildWorkloadScenarios('concurrent', 'project', {});
  assert.equal(built.scenarios.benchmark.executor, 'constant-vus');
  assert.equal(built.scenarios.benchmark.exec, 'benchmark');
  assert.equal(built.scenarios.benchmark.vus, 10);
  assert.equal(built.scenarios.benchmark.duration, '3m');
});

test('concurrent reads LOAD_VUS and LOAD_DURATION', () => {
  const built = buildWorkloadScenarios('concurrent', 'project', {
    LOAD_VUS: '25',
    LOAD_DURATION: '3m',
  });
  assert.equal(built.scenarios.benchmark.vus, 25);
  assert.equal(built.scenarios.benchmark.duration, '3m');
});

test('baseline stays constant-arrival-rate', () => {
  const built = buildWorkloadScenarios('baseline', 'project', {});
  assert.equal(built.scenarios.benchmark.executor, 'constant-arrival-rate');
  assert.equal(built.scenarios.benchmark.rate, 8);
  assert.equal(built.scenarios.benchmark.duration, '2m');
});

test('smoke and stress executors are unchanged', () => {
  assert.equal(buildWorkloadScenarios('smoke', 'project', {}).scenarios.benchmark.executor, 'constant-vus');
  assert.equal(buildWorkloadScenarios('smoke', 'project', {}).scenarios.benchmark.vus, 1);
  assert.equal(
    buildWorkloadScenarios('stress', 'project', {}).scenarios.benchmark.executor,
    'ramping-arrival-rate',
  );
});
