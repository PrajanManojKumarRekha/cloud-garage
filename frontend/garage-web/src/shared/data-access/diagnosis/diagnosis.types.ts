export type DiagnosisStatus = 'SPEC_DRAFT' | 'SPEC_LOCKED' | 'RUNNING' | 'COMPLETED' | 'FAILED';

export type DiagnosisJobStatus = 'QUEUED' | 'RUNNING' | 'RETRYING' | 'COMPLETED' | 'FAILED';

export type FindingSeverity = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';

/** One past diagnosis run as listed in a project's history; full findings live on the run itself. */
export interface DiagnosisSummary {
  id: string;
  projectId: string;
  status: DiagnosisStatus;
  /** ISO-8601 UTC timestamp of when the diagnosis was requested. */
  createdAt: string;
  /** Null until the run is COMPLETED or FAILED. */
  completedAt: string | null;
  /** Null until the run has finished. */
  findingCount: number | null;
  /** Null until the run has finished, or when it found nothing. */
  highestSeverity: FindingSeverity | null;
}

export interface DiagnosisPage {
  content: DiagnosisSummary[];
  page: number;
  size: number;
  totalElements: number;
  totalPages: number;
  last: boolean;
}

export interface CreateDiagnosisRequest {
  request_payload: {
    goal: string;
  };
}

export interface DiagnosisDetail {
  id: string;
  status: DiagnosisStatus;
  request_payload?: { goal?: string };
  draft_spec_payload?: unknown | null;
  error_message?: string | null;
}
