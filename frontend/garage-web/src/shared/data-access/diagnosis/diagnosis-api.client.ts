import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import {
  CreateDiagnosisRequest,
  DiagnosisDetail,
  DiagnosisPage,
  DiagnosisResult,
} from './diagnosis.types';

@Injectable({ providedIn: 'root' })
export class DiagnosisApiClient {
  private readonly http = inject(HttpClient);

  // Diagnoses get their own gateway prefix; /api/v1/projects/** is routed to the Project Service.
  private readonly baseUrl = '/api/v1/diagnoses';

  listProjectDiagnoses(projectId: string, page = 0, size = 20): Observable<DiagnosisPage> {
    return this.http.get<DiagnosisPage>(this.baseUrl, {
      params: { projectId, page, size, sort: 'createdAt,desc' },
    });
  }

  createProjectDiagnosis(projectId: string, goal: string): Observable<unknown> {
    const body: CreateDiagnosisRequest = { request_payload: { goal } };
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

  confirmProjectDiagnosisSpec(projectId: string, diagnosisId: string): Observable<unknown> {
    return this.http.post<unknown>(
      `/api/v1/projects/${encodeURIComponent(projectId)}/diagnoses/${encodeURIComponent(diagnosisId)}/confirm-spec`,
      null,
    );
  }
}
