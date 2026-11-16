export type DiagnosisStatus = 'SPEC_DRAFT' | 'SPEC_LOCKED' | 'RUNNING' | 'COMPLETED' | 'FAILED';

export type DiagnosisJobStatus = 'QUEUED' | 'RUNNING' | 'RETRYING' | 'COMPLETED' | 'FAILED';

export type FindingSeverity = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';

/** One past diagnosis run as listed in a project's history; full findings live on the run itself. */
/** One past diagnosis run as listed in a project's history; full results live on the run itself. */
export interface DiagnosisSummary {
  id: string;
  projectId: string;
  /** The goal typed when the diagnosis was started. */
  goal: string | null;
  status: DiagnosisStatus;
  /** ISO-8601 UTC timestamp of when the diagnosis was requested. */
  createdAt: string;
  /** Null until the run is COMPLETED or FAILED. */
  completedAt: string | null;
  /** Number of saved recommendations; null until the run has finished. */
  findingCount: number | null;
  /** Bottleneck type of the rank 1 recommendation (cpu, memory, io, ...); null until finished or when none. */
  topBottleneckType: string | null;
}

export interface DiagnosisPage {
  content: DiagnosisSummary[];
  page: number;
  size: number;
  totalElements: number;
  totalPages: number;
  last: boolean;
}

/** Matches contracts/sandbox-target.schema.json; the backend validates values. */
export interface SandboxTarget {
  componentId?: string;
  repositoryId: string;
  ref?: string;
  contextPath?: string;
  dockerfile?: string;
  port: number;
  healthPath: string;
  requests: SandboxWorkloadRequest[];
  /** Commands are argument lists, never shell scripts. */
  testCommand?: string[];
  seedCommand?: string[];
  /** Plain settings only; never credentials. */
  env?: Record<string, string>;
  dependencies?: {
    name: string;
    image: string;
    env?: Record<string, string>;
    port?: number;
  }[];
}

export interface SandboxWorkloadRequest {
  method: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';
  path: string;
  expectStatus: number;
  weight?: number;
  body?: unknown;
  headers?: Record<string, string>;
}

export interface CreateDiagnosisRequest {
  request_payload: {
    goal: string;
    sandbox?: SandboxTarget;
  };
}

export interface DiagnosisDetail {
  id: string;
  status: DiagnosisStatus;
  request_payload?: { goal?: string; sandbox?: SandboxTarget };
  draft_spec_payload?: unknown | null;
  job?: DiagnosisJob;
  recommendations?: DiagnosisRecommendation[];
  warnings?: string[];
}

export interface DiagnosisJob {
  status: DiagnosisJobStatus;
  error_code: string | null;
  error_message: string | null;
  next_retry_at: string | null;
}

export interface DiagnosisRecommendation {
  rank: number;
  title: string;
  bottleneck: {
    type: string;
    componentId: string;
  };
  rationale: string;
  proposedChange: string;
  strategy: string;
  expectedGain: {
    metric: string;
    estimatedImprovementPercent: number;
  };
  synergiesWith: number[];
  conflictsWith: number[];
  evidence?: string[];
}

export type DiagnosisResultSource = 'none' | 'simulated' | 'sandbox';
export type DiagnosisDecisionResult = 'winner' | 'tie' | 'noValidVariant' | 'notMeasured';
export type DiagnosisVariantDisposition =
  | 'scored'
  | 'insufficientRuns'
  | 'violatedConstraint'
  | 'failedCorrectness'
  | 'notBenchmarked'
  | 'notMeasured';

export interface DiagnosisVariantResult {
  variantId: 'baseline' | 'sandboxA' | 'sandboxB' | 'solo';
  disposition: DiagnosisVariantDisposition;
  runCount: number;
  failedChecks?: string[];
  violatedConstraints?: {
    metric: string;
    operator: 'lt' | 'lte' | 'gt' | 'gte';
    threshold: number;
    observed: number;
  }[];
  metrics?: Record<string, { median: number; variance: number }>;
  score?: number;
  inParetoSet?: boolean;
}

export interface DiagnosisResult {
  specHash: string;
  source: DiagnosisResultSource;
  workloadKind: 'synthetic';
  runsPerVariant: number;
  variants: DiagnosisVariantResult[];
  decision: {
    result: DiagnosisDecisionResult;
    variantIds: DiagnosisVariantResult['variantId'][];
  };
  explanation: string;
}
