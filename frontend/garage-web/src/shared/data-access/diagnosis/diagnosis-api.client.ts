import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { DiagnosisPage } from './diagnosis.types';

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
}
