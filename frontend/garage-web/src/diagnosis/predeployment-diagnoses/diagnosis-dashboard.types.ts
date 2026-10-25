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
