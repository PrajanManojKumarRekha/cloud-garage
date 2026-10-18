import { Injectable } from '@angular/core';
import { delay, Observable, of } from 'rxjs';

import { DiagnosisApiClient } from './diagnosis-api.client';
import { DiagnosisPage, DiagnosisSummary } from './diagnosis.types';

type SampleRun = Omit<DiagnosisSummary, 'id' | 'projectId'>;

// One run per state, newest first, so every row variant of the history page can be seen.
const SAMPLE_RUNS: SampleRun[] = [
  {
    status: 'RUNNING',
    createdAt: '2026-10-16T14:05:00Z',
    completedAt: null,
    findingCount: null,
    highestSeverity: null,
  },
  {
    status: 'COMPLETED',
    createdAt: '2026-10-14T18:30:00Z',
    completedAt: '2026-10-14T18:31:12Z',
    findingCount: 3,
    highestSeverity: 'HIGH',
  },
  {
    status: 'FAILED',
    createdAt: '2026-10-12T09:10:00Z',
    completedAt: '2026-10-12T09:12:40Z',
    findingCount: null,
    highestSeverity: null,
  },
  {
    status: 'COMPLETED',
    createdAt: '2026-10-09T16:45:00Z',
    completedAt: '2026-10-09T16:46:05Z',
    findingCount: 0,
    highestSeverity: null,
  },
];

/**
 * Stands in for the Diagnosis Service until its history endpoint exists. Swap it in with
 * `{ provide: DiagnosisApiClient, useClass: FakeDiagnosisApiClient }`.
 */
@Injectable()
export class FakeDiagnosisApiClient implements Pick<DiagnosisApiClient, 'listProjectDiagnoses'> {
  listProjectDiagnoses(projectId: string, page = 0, size = 20): Observable<DiagnosisPage> {
    const runs = SAMPLE_RUNS.map((run, index) => ({
      ...run,
      id: `00000000-0000-4000-8000-${String(index + 1).padStart(12, '0')}`,
      projectId,
    }));
    const content = runs.slice(page * size, (page + 1) * size);
    const totalPages = Math.ceil(runs.length / size);
    return of({
      content,
      page,
      size,
      totalElements: runs.length,
      totalPages,
      last: page >= totalPages - 1,
    }).pipe(delay(400));
  }
}
