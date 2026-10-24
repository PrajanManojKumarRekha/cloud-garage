import {
  DiagnosisAnalyzedComponentViewModel,
  DiagnosisFindingViewModel,
  DiagnosisDashboardSummaryViewModel,
  DiagnosisRecentRunViewModel,
} from './diagnosis-dashboard.types';

export const DIAGNOSIS_DASHBOARD_FIXTURE: DiagnosisDashboardSummaryViewModel = {
  latestRun: {
    id: 'fixture-run-2026-10-23',
    status: 'COMPLETED',
    startedAt: '2026-10-23T14:20:00Z',
    completedAt: '2026-10-23T14:24:32Z',
    duration: '4m 32s',
    findingsCount: 12,
    highestSeverity: 'HIGH',
  },
  severity: {
    critical: 0,
    high: 3,
    medium: 6,
    low: 3,
  },
  totalFindings: 12,
  componentsAnalyzed: 8,
};

export const DIAGNOSIS_FINDINGS_FIXTURE: DiagnosisFindingViewModel[] = [
  {
    id: 'finding-n-plus-one',
    title: 'N+1 queries in predictions',
    description:
      'Prediction processing loads related records one at a time, increasing database round trips.',
    severity: 'HIGH',
    category: 'Performance',
    component: 'Project Service',
    confidence: 96,
    createdAt: '2026-10-23T14:23:40Z',
    evidence: [
      'PredictionRepository.findById is called inside the prediction loop.',
      '12 database queries were observed for a 12-record prediction set.',
    ],
    recommendation:
      'Fetch the related records in one query and map them before processing predictions.',
  },
  {
    id: 'finding-database-index',
    title: 'Inefficient database index',
    description:
      'The findings lookup filters on project_id and created_at without a supporting compound index.',
    severity: 'MEDIUM',
    category: 'Database',
    component: 'Database',
    confidence: 88,
    createdAt: '2026-10-23T14:22:55Z',
    evidence: [
      'The query plan reports a sequential scan on diagnosis_findings.',
      'Estimated rows scanned are higher than the returned result set.',
    ],
    recommendation:
      'Add a compound index for project_id and created_at, then verify the query plan.',
  },
  {
    id: 'finding-bundle-size',
    title: 'Large bundle size',
    description:
      'The initial web client bundle contains dependencies that are not needed on the first route.',
    severity: 'LOW',
    category: 'Frontend',
    component: 'Web Client',
    confidence: 79,
    createdAt: '2026-10-23T14:21:45Z',
    evidence: [
      'The initial bundle is above the configured performance budget.',
      'Several feature chunks are loaded before navigation.',
    ],
    recommendation:
      'Lazy-load optional feature routes and remove unused dependencies from the initial bundle.',
  },
  {
    id: 'finding-cache-utilization',
    title: 'Underutilized cache layer',
    description:
      'Frequently requested project metadata is being read from the source service instead of the cache.',
    severity: 'MEDIUM',
    category: 'Reliability',
    component: 'Project Service',
    confidence: 84,
    createdAt: '2026-10-23T14:20:50Z',
    evidence: [
      'Cache hit ratio for project metadata is below the expected threshold.',
      'The metadata endpoint does not use the configured cache adapter.',
    ],
    recommendation: 'Cache stable project metadata with an appropriate expiration policy.',
  },
];

export const DIAGNOSIS_RECENT_RUNS_FIXTURE: DiagnosisRecentRunViewModel[] = [
  {
    id: 'fixture-run-2026-10-23',
    status: 'COMPLETED',
    relativeTime: 'Just now',
    findingCount: 12,
    duration: '4m 32s',
  },
  {
    id: 'fixture-run-2026-10-22',
    status: 'COMPLETED',
    relativeTime: 'Yesterday',
    findingCount: 8,
    duration: '3m 18s',
  },
  {
    id: 'fixture-run-2026-10-20',
    status: 'FAILED',
    relativeTime: '3 days ago',
    findingCount: 0,
    duration: '1m 05s',
  },
];

export const DIAGNOSIS_ANALYZED_COMPONENTS_FIXTURE: DiagnosisAnalyzedComponentViewModel[] = [
  { id: 'project-service', name: 'Project Service', status: 'COMPLETED' },
  { id: 'web-client', name: 'Web Client', status: 'COMPLETED' },
  { id: 'database', name: 'Database', status: 'COMPLETED' },
  { id: 'diagnosis-service', name: 'Diagnosis Service', status: 'COMPLETED' },
];
