import {
  DiagnosisDetail,
  DiagnosisRecommendation,
  DiagnosisSummary,
} from '../../shared/data-access/diagnosis/diagnosis.types';
import { ProjectComponentDto } from '../../shared/data-access/project/project.types';
import {
  bottleneckLabel,
  countBottlenecks,
  formatDuration,
  toDashboardComponents,
  toDashboardSummary,
  toRecentRuns,
  toRecommendations,
} from './diagnosis-dashboard.mapper';

const run: DiagnosisSummary = {
  id: 'run-1',
  projectId: 'project-1',
  goal: 'Make checkout faster',
  status: 'COMPLETED',
  createdAt: '2026-10-31T23:27:00Z',
  completedAt: '2026-10-31T23:28:05Z',
  findingCount: 3,
  topBottleneckType: 'cpu',
};

const components: ProjectComponentDto[] = [
  component('c-api', 'Checkout API'),
  component('c-web', 'Web client'),
];

function component(id: string, name: string): ProjectComponentDto {
  return {
    id,
    repositoryId: null,
    name,
    componentType: 'SERVICE',
    description: null,
    technology: null,
    sourcePath: null,
  };
}

function recommendation(
  rank: number,
  type: string,
  componentId: string,
  gain: number,
): DiagnosisRecommendation {
  return {
    rank,
    title: `Fix ${rank}`,
    bottleneck: { type, componentId },
    rationale: `Why ${rank}`,
    proposedChange: `Change ${rank}`,
    strategy: 'caching',
    expectedGain: { metric: 'latencyP95', estimatedImprovementPercent: gain },
    synergiesWith: [],
    conflictsWith: [],
  };
}

function detail(recommendations: DiagnosisRecommendation[]): DiagnosisDetail {
  return { id: run.id, status: 'COMPLETED', recommendations };
}

describe('diagnosis dashboard mapper', () => {
  it('labels bottleneck types and keeps unknown ones as they are', () => {
    expect(bottleneckLabel('cpu')).toBe('CPU');
    expect(bottleneckLabel('diskIo')).toBe('Disk I/O');
    expect(bottleneckLabel('externalDependency')).toBe('External dependency');
    expect(bottleneckLabel('gpu')).toBe('gpu');
  });

  it('formats how long a run took, and nothing for an unfinished one', () => {
    expect(formatDuration('2026-10-31T23:27:00Z', '2026-10-31T23:28:05Z')).toBe('1m 05s');
    expect(formatDuration('2026-10-31T23:27:00Z', '2026-10-31T23:27:42Z')).toBe('42s');
    expect(formatDuration('2026-10-31T23:27:00Z', null)).toBeNull();
  });

  it('turns saved recommendations into rank-ordered cards with component names', () => {
    const cards = toRecommendations(
      run,
      detail([recommendation(2, 'database', 'c-web', 9), recommendation(1, 'cpu', 'gone', 0.5)]),
      components,
    );

    expect(cards.map((card) => card.rank)).toEqual([1, 2]);
    expect(cards[0]).toMatchObject({
      id: 'run-1-1',
      title: 'Fix 1',
      rationale: 'Why 1',
      proposedChange: 'Change 1',
      bottleneckType: 'cpu',
      bottleneckLabel: 'CPU',
      component: 'Unknown component',
      estimatedGain: '0.5% on latencyP95',
      evidence: [],
      createdAt: run.completedAt,
    });
    expect(cards[1].component).toBe('Web client');
  });

  it('counts recommendations per bottleneck type, most common first', () => {
    const cards = toRecommendations(
      run,
      detail([
        recommendation(1, 'other', 'c-api', 1),
        recommendation(2, 'cpu', 'c-api', 1),
        recommendation(3, 'cpu', 'c-web', 1),
        recommendation(4, 'database', 'c-web', 1),
      ]),
      components,
    );

    expect(countBottlenecks(cards)).toEqual([
      { type: 'cpu', label: 'CPU', count: 2 },
      { type: 'database', label: 'Database', count: 1 },
      { type: 'other', label: 'Other', count: 1 },
    ]);
  });

  it('summarizes the latest run with its top bottleneck', () => {
    const cards = toRecommendations(
      run,
      detail([recommendation(1, 'cpu', 'c-api', 4), recommendation(2, 'database', 'c-web', 9)]),
      components,
    );

    const summary = toDashboardSummary(run, cards, components.length);

    expect(summary.latestRun).toEqual({
      id: 'run-1',
      goal: 'Make checkout faster',
      status: 'COMPLETED',
      startedAt: run.createdAt,
      completedAt: run.completedAt,
      duration: '1m 05s',
      recommendationCount: 2,
      topBottleneck: 'CPU',
    });
    expect(summary.totalRecommendations).toBe(2);
    expect(summary.componentCount).toBe(2);
    expect(summary.bottlenecks).toHaveLength(2);
  });

  it('lists recent runs with their duration and recommendation count', () => {
    const running: DiagnosisSummary = {
      ...run,
      id: 'run-2',
      status: 'RUNNING',
      completedAt: null,
      findingCount: null,
    };

    expect(toRecentRuns([running, run])).toEqual([
      {
        id: 'run-2',
        goal: 'Make checkout faster',
        status: 'RUNNING',
        createdAt: run.createdAt,
        recommendationCount: null,
        duration: null,
      },
      {
        id: 'run-1',
        goal: 'Make checkout faster',
        status: 'COMPLETED',
        createdAt: run.createdAt,
        recommendationCount: 3,
        duration: '1m 05s',
      },
    ]);
  });

  it('counts the recommendations that point at each component', () => {
    const cards = toRecommendations(
      run,
      detail([recommendation(1, 'cpu', 'c-api', 1), recommendation(2, 'cpu', 'c-api', 1)]),
      components,
    );

    expect(toDashboardComponents(components, cards)).toEqual([
      { id: 'c-api', name: 'Checkout API', recommendationCount: 2 },
      { id: 'c-web', name: 'Web client', recommendationCount: 0 },
    ]);
  });
});
