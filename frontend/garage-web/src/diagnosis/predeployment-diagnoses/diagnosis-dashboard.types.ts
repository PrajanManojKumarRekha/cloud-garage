import { DiagnosisStatus } from '../../shared/data-access/diagnosis/diagnosis.types';

export interface DashboardRecommendation {
  id: string;
  rank: number;
  title: string;
  rationale: string;
  proposedChange: string;
  bottleneckType: string;
  bottleneckLabel: string;
  strategy: string;
  componentId: string;
  component: string;
  estimatedGainPercent: number;
  /** For example "0.5% on latencyP95": the model's estimate, not a measurement. */
  estimatedGain: string;
  evidence: string[];
  createdAt: string;
}

export interface DashboardBottleneckCount {
  type: string;
  label: string;
  count: number;
}

export interface DashboardLatestRun {
  id: string;
  goal: string | null;
  status: DiagnosisStatus;
  startedAt: string;
  completedAt: string | null;
  duration: string | null;
  recommendationCount: number;
  topBottleneck: string | null;
}

export interface DashboardSummary {
  latestRun: DashboardLatestRun;
  bottlenecks: DashboardBottleneckCount[];
  totalRecommendations: number;
  componentCount: number;
}

export interface DashboardRecentRun {
  id: string;
  goal: string | null;
  status: DiagnosisStatus;
  createdAt: string;
  recommendationCount: number | null;
  duration: string | null;
}

export interface DashboardComponent {
  id: string;
  name: string;
  recommendationCount: number;
}
