import {
  DiagnosisStatus,
  FindingSeverity,
} from '../../shared/data-access/diagnosis/diagnosis.types';

export interface DiagnosisLatestRunViewModel {
  id: string;
  status: DiagnosisStatus;
  startedAt: string;
  completedAt: string | null;
  duration: string;
  findingsCount: number;
  highestSeverity: FindingSeverity | null;
}

export interface DiagnosisSeveritySummaryViewModel {
  critical: number;
  high: number;
  medium: number;
  low: number;
}

export interface DiagnosisDashboardSummaryViewModel {
  latestRun: DiagnosisLatestRunViewModel;
  severity: DiagnosisSeveritySummaryViewModel;
  totalFindings: number;
  componentsAnalyzed: number;
}

export interface DiagnosisFindingViewModel {
  id: string;
  title: string;
  description: string;
  severity: FindingSeverity;
  category: string;
  component: string;
  confidence: number;
  createdAt: string;
  evidence: string[];
  recommendation: string;
}

export interface DiagnosisRecentRunViewModel {
  id: string;
  status: DiagnosisStatus;
  relativeTime: string;
  findingCount: number;
  duration: string;
}

export interface DiagnosisAnalyzedComponentViewModel {
  id: string;
  name: string;
  status: 'COMPLETED';
}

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
