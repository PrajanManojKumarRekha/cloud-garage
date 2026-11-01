import {
  DiagnosisDetail,
  DiagnosisSummary,
} from '../../shared/data-access/diagnosis/diagnosis.types';
import { ProjectComponentDto } from '../../shared/data-access/project/project.types';
import {
  DashboardBottleneckCount,
  DashboardComponent,
  DashboardRecentRun,
  DashboardRecommendation,
  DashboardSummary,
} from './diagnosis-dashboard.types';

// The bottleneck types allowed by contracts/recommendation.schema.json.
const BOTTLENECK_LABELS: Readonly<Record<string, string>> = {
  database: 'Database',
  cpu: 'CPU',
  memory: 'Memory',
  network: 'Network',
  diskIo: 'Disk I/O',
  concurrency: 'Concurrency',
  externalDependency: 'External dependency',
  other: 'Other',
};

export function bottleneckLabel(type: string): string {
  return Object.hasOwn(BOTTLENECK_LABELS, type) ? BOTTLENECK_LABELS[type] : type;
}

/** "1m 05s" or "42s" between two timestamps; null while the run has not finished. */
export function formatDuration(start: string, end: string | null): string | null {
  if (!end) return null;
  const seconds = Math.round((Date.parse(end) - Date.parse(start)) / 1000);
  if (!Number.isFinite(seconds) || seconds < 0) return null;
  const minutes = Math.floor(seconds / 60);
  return minutes > 0 ? `${minutes}m ${String(seconds % 60).padStart(2, '0')}s` : `${seconds}s`;
}

/** The saved recommendations of a completed run, rank 1 first, with component names resolved. */
export function toRecommendations(
  run: DiagnosisSummary,
  detail: DiagnosisDetail,
  components: readonly ProjectComponentDto[],
): DashboardRecommendation[] {
  const names = new Map(components.map((component) => [component.id, component.name]));
  return [...(detail.recommendations ?? [])]
    .sort((a, b) => a.rank - b.rank)
    .map((recommendation) => ({
      id: `${run.id}-${recommendation.rank}`,
      rank: recommendation.rank,
      title: recommendation.title,
      rationale: recommendation.rationale,
      proposedChange: recommendation.proposedChange,
      bottleneckType: recommendation.bottleneck.type,
      bottleneckLabel: bottleneckLabel(recommendation.bottleneck.type),
      strategy: recommendation.strategy,
      componentId: recommendation.bottleneck.componentId,
      component: names.get(recommendation.bottleneck.componentId) ?? 'Unknown component',
      estimatedGainPercent: recommendation.expectedGain.estimatedImprovementPercent,
      estimatedGain: `${recommendation.expectedGain.estimatedImprovementPercent}% on ${recommendation.expectedGain.metric}`,
      evidence: recommendation.evidence ?? [],
      createdAt: run.completedAt ?? run.createdAt,
    }));
}

/** Recommendations per bottleneck type, most common first. */
export function countBottlenecks(
  recommendations: readonly DashboardRecommendation[],
): DashboardBottleneckCount[] {
  const counts = new Map<string, number>();
  for (const recommendation of recommendations) {
    counts.set(recommendation.bottleneckType, (counts.get(recommendation.bottleneckType) ?? 0) + 1);
  }
  return [...counts]
    .map(([type, count]) => ({ type, label: bottleneckLabel(type), count }))
    .sort((a, b) => b.count - a.count || a.label.localeCompare(b.label));
}

export function toDashboardSummary(
  run: DiagnosisSummary,
  recommendations: readonly DashboardRecommendation[],
  componentCount: number,
): DashboardSummary {
  return {
    latestRun: {
      id: run.id,
      goal: run.goal,
      status: run.status,
      startedAt: run.createdAt,
      completedAt: run.completedAt,
      duration: formatDuration(run.createdAt, run.completedAt),
      recommendationCount: recommendations.length,
      topBottleneck: recommendations[0]?.bottleneckLabel ?? null,
    },
    bottlenecks: countBottlenecks(recommendations),
    totalRecommendations: recommendations.length,
    componentCount,
  };
}

export function toRecentRuns(runs: readonly DiagnosisSummary[]): DashboardRecentRun[] {
  return runs.map((run) => ({
    id: run.id,
    goal: run.goal,
    status: run.status,
    createdAt: run.createdAt,
    recommendationCount: run.findingCount,
    duration: formatDuration(run.createdAt, run.completedAt),
  }));
}

/** Every project component, with how many of the latest recommendations point at it. */
export function toDashboardComponents(
  components: readonly ProjectComponentDto[],
  recommendations: readonly DashboardRecommendation[],
): DashboardComponent[] {
  return components.map((component) => ({
    id: component.id,
    name: component.name,
    recommendationCount: recommendations.filter(
      (recommendation) => recommendation.componentId === component.id,
    ).length,
  }));
}
