import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { DiagnosisApiClient } from './diagnosis-api.client';
import {
  DiagnosisDetail,
  DiagnosisEvidence,
  DiagnosisPage,
  DiagnosisResult,
  SandboxTarget,
} from './diagnosis.types';

@Injectable({ providedIn: 'root' })
export class DiagnosisService {
  private readonly api = inject(DiagnosisApiClient);

  listProjectDiagnoses(projectId: string, page = 0): Observable<DiagnosisPage> {
    return this.api.listProjectDiagnoses(projectId, page);
  }

  createProjectDiagnosis(
    projectId: string,
    goal: string,
    sandbox?: SandboxTarget,
  ): Observable<unknown> {
    return sandbox === undefined
      ? this.api.createProjectDiagnosis(projectId, goal)
      : this.api.createProjectDiagnosis(projectId, goal, sandbox);
  }

  getProjectDiagnosis(projectId: string, diagnosisId: string): Observable<DiagnosisDetail> {
    return this.api.getProjectDiagnosis(projectId, diagnosisId);
  }

  getProjectDiagnosisResult(projectId: string, diagnosisId: string): Observable<DiagnosisResult> {
    return this.api.getProjectDiagnosisResult(projectId, diagnosisId);
  }

  getProjectDiagnosisEvidence(
    projectId: string,
    diagnosisId: string,
  ): Observable<DiagnosisEvidence> {
    return this.api.getProjectDiagnosisEvidence(projectId, diagnosisId);
  }

  confirmProjectDiagnosisSpec(projectId: string, diagnosisId: string): Observable<unknown> {
    return this.api.confirmProjectDiagnosisSpec(projectId, diagnosisId);
  }
}
