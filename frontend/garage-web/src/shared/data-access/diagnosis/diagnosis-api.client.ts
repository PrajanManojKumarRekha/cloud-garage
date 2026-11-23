import { HttpClient, HttpContext } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { map, Observable } from 'rxjs';

import {
  REQUEST_TIMEOUT_MS,
  RETRY_NETWORK_FAILURE,
} from '../../../core/http/http-failure.interceptor';

import {
  CreateDiagnosisRequest,
  DiagnosisDetail,
  DiagnosisEvidence,
  DiagnosisPage,
  DiagnosisResult,
  DiagnosisStatus,
  SandboxTarget,
} from './diagnosis.types';

@Injectable({ providedIn: 'root' })
export class DiagnosisApiClient {
  private readonly http = inject(HttpClient);

  listProjectDiagnoses(projectId: string, page = 0, size = 20): Observable<DiagnosisPage> {
    return this.http
      .get<DiagnosisPageResponse>(`/api/v1/projects/${encodeURIComponent(projectId)}/diagnoses`, {
        params: { page, size, sort: 'created_at,desc' },
      })
      .pipe(map(toDiagnosisPage));
  }

  createProjectDiagnosis(
    projectId: string,
    goal: string,
    sandbox?: SandboxTarget,
  ): Observable<unknown> {
    const body: CreateDiagnosisRequest = { request_payload: { goal } };
    if (sandbox !== undefined) body.request_payload.sandbox = sandbox;
    return this.http.post<unknown>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/diagnoses`,
      body,
    );
  }

  getProjectDiagnosis(projectId: string, diagnosisId: string): Observable<DiagnosisDetail> {
    return this.http.get<DiagnosisDetail>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/diagnoses/${encodeURIComponent(diagnosisId)}`,
    );
  }

  getProjectDiagnosisResult(projectId: string, diagnosisId: string): Observable<DiagnosisResult> {
    return this.http.get<DiagnosisResult>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/diagnoses/${encodeURIComponent(diagnosisId)}/result`,
    );
  }

  getProjectDiagnosisEvidence(
    projectId: string,
    diagnosisId: string,
  ): Observable<DiagnosisEvidence> {
    return this.http.get<DiagnosisEvidence>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/diagnoses/${encodeURIComponent(diagnosisId)}/evidence`,
    );
  }

  confirmProjectDiagnosisSpec(projectId: string, diagnosisId: string): Observable<unknown> {
    return this.http.post<unknown>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/diagnoses/${encodeURIComponent(diagnosisId)}/confirm-spec`,
      null,
      {
        // Repository collection can take up to 60s. A lost response must be
        // reconciled by reading status, rather than automatically repeating POST.
        context: new HttpContext()
          .set(REQUEST_TIMEOUT_MS, 75_000)
          .set(RETRY_NETWORK_FAILURE, false),
      },
    );
  }
}

// The Diagnosis Service answers in snake_case; the rest of the app uses the camelCase DiagnosisPage.
interface DiagnosisSummaryResponse {
  id: string;
  project_id: string;
  goal: string | null;
  status: DiagnosisStatus;
  created_at: string;
  completed_at: string | null;
  top_bottleneck_type: string | null;
  finding_count: number | null;
}

interface DiagnosisPageResponse {
  content: DiagnosisSummaryResponse[];
  page: number;
  size: number;
  total_elements: number;
  total_pages: number;
  last: boolean;
}

function toDiagnosisPage(response: DiagnosisPageResponse): DiagnosisPage {
  return {
    content: response.content.map((run) => ({
      id: run.id,
      projectId: run.project_id,
      goal: run.goal,
      status: run.status,
      createdAt: run.created_at,
      completedAt: run.completed_at,
      findingCount: run.finding_count,
      topBottleneckType: run.top_bottleneck_type,
    })),
    page: response.page,
    size: response.size,
    totalElements: response.total_elements,
    totalPages: response.total_pages,
    last: response.last,
  };
}
