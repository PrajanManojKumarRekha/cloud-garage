import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { DiagnosisApiClient } from './diagnosis-api.client';
import { DiagnosisPage } from './diagnosis.types';

@Injectable({ providedIn: 'root' })
export class DiagnosisService {
  private readonly api = inject(DiagnosisApiClient);

  listProjectDiagnoses(projectId: string, page = 0): Observable<DiagnosisPage> {
    return this.api.listProjectDiagnoses(projectId, page);
  }

  createProjectDiagnosis(projectId: string, goal: string): Observable<unknown> {
    return this.api.createProjectDiagnosis(projectId, goal);
  }
}
