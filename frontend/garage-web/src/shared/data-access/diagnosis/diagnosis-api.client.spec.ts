import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { firstValueFrom } from 'rxjs';

import { DiagnosisApiClient } from './diagnosis-api.client';
import { DiagnosisPage } from './diagnosis.types';

describe('DiagnosisApiClient', () => {
  const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
  const page: DiagnosisPage = {
    content: [
      {
        id: '5b1e7a52-9a41-4f7b-9f0e-2d3c4b5a6f70',
        projectId,
        status: 'COMPLETED',
        createdAt: '2026-10-15T18:30:00Z',
        completedAt: '2026-10-15T18:31:12Z',
        findingCount: 3,
        highestSeverity: 'HIGH',
      },
    ],
    page: 0,
    size: 20,
    totalElements: 1,
    totalPages: 1,
    last: true,
  };
  let client: DiagnosisApiClient;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    client = TestBed.inject(DiagnosisApiClient);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('requests the newest diagnoses first for the given project', async () => {
    const result = firstValueFrom(client.listProjectDiagnoses(projectId));
    const request = http.expectOne(
      `/api/v1/diagnoses?projectId=${projectId}&page=0&size=20&sort=createdAt,desc`,
    );
    expect(request.request.method).toBe('GET');
    request.flush(page);
    await expect(result).resolves.toEqual(page);
  });

  it('requests a selected page and page size', async () => {
    const result = firstValueFrom(client.listProjectDiagnoses(projectId, 2, 10));
    http
      .expectOne(`/api/v1/diagnoses?projectId=${projectId}&page=2&size=10&sort=createdAt,desc`)
      .flush({ ...page, content: [], page: 2, size: 10 });
    await result;
  });

  it('creates a diagnosis for the project with only the required goal payload', async () => {
    const goal = 'Identify performance and reliability risks.';
    const result = firstValueFrom(client.createProjectDiagnosis(projectId, goal));
    const request = http.expectOne(`/api/v1/projects/${projectId}/diagnoses`);

    expect(request.request.method).toBe('POST');
    expect(request.request.body).toEqual({ request_payload: { goal } });
    request.flush({});
    await expect(result).resolves.toEqual({});
  });

  it('preserves HTTP errors so the page can tell a missing project apart', async () => {
    const result = firstValueFrom(client.listProjectDiagnoses(projectId));
    const assertion = expect(result).rejects.toMatchObject({ status: 404 });
    http
      .expectOne((request) => request.url === '/api/v1/diagnoses')
      .flush({ message: 'Project not found' }, { status: 404, statusText: 'Not Found' });
    await assertion;
  });
});
