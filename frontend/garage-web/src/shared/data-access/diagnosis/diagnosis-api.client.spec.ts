import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { firstValueFrom } from 'rxjs';

import { httpFailureInterceptor } from '../../../core/http/http-failure.interceptor';

import { DiagnosisApiClient } from './diagnosis-api.client';
import { DiagnosisDetail, DiagnosisPage, DiagnosisResult, SandboxTarget } from './diagnosis.types';

describe('DiagnosisApiClient', () => {
  const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
  const wirePage = {
    content: [
      {
        id: '5b1e7a52-9a41-4f7b-9f0e-2d3c4b5a6f70',
        project_id: projectId,
        goal: 'Find reliability risks',
        status: 'COMPLETED',
        created_at: '2026-10-15T18:30:00Z',
        updated_at: '2026-10-15T18:31:12Z',
        completed_at: '2026-10-15T18:31:12Z',
        job_status: 'COMPLETED',
        top_bottleneck_type: 'cpu',
        finding_count: 3,
      },
    ],
    page: 0,
    size: 20,
    total_elements: 1,
    total_pages: 1,
    last: true,
  };
  const page: DiagnosisPage = {
    content: [
      {
        id: '5b1e7a52-9a41-4f7b-9f0e-2d3c4b5a6f70',
        projectId,
        goal: 'Find reliability risks',
        status: 'COMPLETED',
        createdAt: '2026-10-15T18:30:00Z',
        completedAt: '2026-10-15T18:31:12Z',
        findingCount: 3,
        topBottleneckType: 'cpu',
      },
    ],
    page: 0,
    size: 20,
    totalElements: 1,
    totalPages: 1,
    last: true,
  };

  const diagnosis: DiagnosisDetail = {
    id: '5b1e7a52-9a41-4f7b-9f0e-2d3c4b5a6f70',
    status: 'SPEC_DRAFT',
    request_payload: {
      goal: 'Find reliability risks',
      sandbox: {
        componentId: '11111111-1111-4111-8111-111111111111',
        repositoryId: '00000000-0000-4000-8000-000000000001',
        port: 8000,
        healthPath: '/health',
        requests: [{ method: 'GET', path: '/customers/17/orders', expectStatus: 200 }],
      },
    },
    draft_spec_payload: null,
  };
  const result: DiagnosisResult = {
    specHash: `sha256:${'a'.repeat(64)}`,
    source: 'none',
    workloadKind: 'synthetic',
    runsPerVariant: 3,
    variants: (['baseline', 'sandboxA', 'sandboxB', 'solo'] as const).map((variantId) => ({
      variantId,
      disposition: 'notMeasured' as const,
      runCount: 0,
    })),
    decision: { result: 'notMeasured', variantIds: [] },
    explanation: 'Real benchmarking has not been performed.',
  };
  let client: DiagnosisApiClient;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptors([httpFailureInterceptor])),
        provideHttpClientTesting(),
      ],
    });
    client = TestBed.inject(DiagnosisApiClient);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => {
    http.verify();
    vi.useRealTimers();
  });

  it('requests the newest diagnoses first and converts them to the app shape', async () => {
    const result = firstValueFrom(client.listProjectDiagnoses(projectId));
    const request = http.expectOne(
      `/api/v1/projects/${projectId}/diagnoses?page=0&size=20&sort=created_at,desc`,
    );
    expect(request.request.method).toBe('GET');
    request.flush(wirePage);
    await expect(result).resolves.toEqual(page);
  });

  it('requests a selected page and page size', async () => {
    const result = firstValueFrom(client.listProjectDiagnoses(projectId, 2, 10));
    http
      .expectOne(`/api/v1/projects/${projectId}/diagnoses?page=2&size=10&sort=created_at,desc`)
      .flush({ ...wirePage, content: [], page: 2, size: 10 });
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

  it('sends the configured sandbox target unchanged with the goal', async () => {
    const sandbox: SandboxTarget = {
      repositoryId: '00000000-0000-4000-8000-000000000001',
      componentId: '11111111-1111-4111-8111-111111111111',
      ref: 'main',
      contextPath: 'samples/slow-orders-api',
      dockerfile: 'Dockerfile',
      port: 8000,
      healthPath: '/health',
      testCommand: ['python', '-m', 'unittest', '-q'],
      requests: [
        { method: 'GET', path: '/customers/17/orders', weight: 3, expectStatus: 200 },
        { method: 'GET', path: '/customers/423/orders', weight: 2, expectStatus: 200 },
        { method: 'GET', path: '/customers/999/orders', weight: 1, expectStatus: 200 },
      ],
    };
    const goal = 'Reduce order lookup latency.';
    const result = firstValueFrom(client.createProjectDiagnosis(projectId, goal, sandbox));
    const request = http.expectOne(`/api/v1/projects/${projectId}/diagnoses`);

    expect(request.request.method).toBe('POST');
    expect(request.request.body).toEqual({ request_payload: { goal, sandbox } });
    request.flush({});
    await expect(result).resolves.toEqual({});
  });

  it('gets project-scoped diagnosis detail', async () => {
    const result = firstValueFrom(client.getProjectDiagnosis(projectId, diagnosis.id));
    const request = http.expectOne(`/api/v1/projects/${projectId}/diagnoses/${diagnosis.id}`);

    expect(request.request.method).toBe('GET');
    request.flush(diagnosis);
    await expect(result).resolves.toEqual(diagnosis);
  });

  it('confirms the project-scoped diagnosis specification', async () => {
    const result = firstValueFrom(client.confirmProjectDiagnosisSpec(projectId, diagnosis.id));
    const request = http.expectOne(
      `/api/v1/projects/${projectId}/diagnoses/${diagnosis.id}/confirm-spec`,
    );

    expect(request.request.method).toBe('POST');
    expect(request.request.body).toBeNull();
    request.flush(diagnosis);
    await expect(result).resolves.toEqual(diagnosis);
  });

  it('allows a slow confirmation beyond the ordinary 15-second timeout', async () => {
    vi.useFakeTimers();
    const response = firstValueFrom(client.confirmProjectDiagnosisSpec(projectId, diagnosis.id));
    const request = http.expectOne((r) => r.url.endsWith('/confirm-spec'));
    await vi.advanceTimersByTimeAsync(35_000);
    expect(request.cancelled).toBe(false);
    request.flush(diagnosis);
    await expect(response).resolves.toEqual(diagnosis);
  });

  it('times out confirmation at 75 seconds without repeating POST', async () => {
    vi.useFakeTimers();
    const response = firstValueFrom(client.confirmProjectDiagnosisSpec(projectId, diagnosis.id));
    const assertion = expect(response).rejects.toMatchObject({ name: 'TimeoutError' });
    const request = http.expectOne((r) => r.url.endsWith('/confirm-spec'));
    await vi.advanceTimersByTimeAsync(75_000);
    await assertion;
    expect(request.cancelled).toBe(true);
    http.expectNone((r) => r.method === 'POST');
  });

  it('does not repeat confirmation after a network error', async () => {
    vi.useFakeTimers();
    const response = firstValueFrom(client.confirmProjectDiagnosisSpec(projectId, diagnosis.id));
    const assertion = expect(response).rejects.toMatchObject({ status: 0 });
    http.expectOne((r) => r.url.endsWith('/confirm-spec')).error(new ProgressEvent('error'));
    await vi.advanceTimersByTimeAsync(500);
    await assertion;
    http.expectNone((r) => r.method === 'POST');
  });

  it('keeps the ordinary 15-second timeout for diagnosis reads', async () => {
    vi.useFakeTimers();
    const response = firstValueFrom(client.getProjectDiagnosis(projectId, diagnosis.id));
    const assertion = expect(response).rejects.toMatchObject({ name: 'TimeoutError' });
    const request = http.expectOne((r) => r.url.endsWith(diagnosis.id));
    await vi.advanceTimersByTimeAsync(15_000);
    await assertion;
    expect(request.cancelled).toBe(true);
  });

  it('gets the result for a project-scoped diagnosis', async () => {
    const requestResult = firstValueFrom(client.getProjectDiagnosisResult(projectId, diagnosis.id));
    const request = http.expectOne(
      `/api/v1/projects/${projectId}/diagnoses/${diagnosis.id}/result`,
    );

    expect(request.request.method).toBe('GET');
    request.flush(result);
    await expect(requestResult).resolves.toEqual(result);
  });

  it('returns measured sandbox results without dropping their metrics or decision', async () => {
    const measured: DiagnosisResult = {
      ...result,
      source: 'sandbox',
      variants: result.variants.map((variant, index) => ({
        variantId: variant.variantId,
        disposition: 'scored',
        runCount: 3,
        metrics: { latencyP95: { median: [120, 90, 110, 60][index], variance: 4 } },
        score: [1, 0.75, 0.92, 0.5][index],
        inParetoSet: variant.variantId === 'solo',
      })),
      decision: { result: 'winner', variantIds: ['solo'] },
      explanation: 'The solo variant had the lowest measured latency.',
    };
    const response = firstValueFrom(client.getProjectDiagnosisResult(projectId, diagnosis.id));
    const request = http.expectOne(
      `/api/v1/projects/${projectId}/diagnoses/${diagnosis.id}/result`,
    );

    expect(request.request.method).toBe('GET');
    request.flush(measured);
    await expect(response).resolves.toEqual(measured);
  });

  it('preserves HTTP errors so the page can tell a missing project apart', async () => {
    const result = firstValueFrom(client.listProjectDiagnoses(projectId));
    const assertion = expect(result).rejects.toMatchObject({ status: 404 });
    http
      .expectOne((request) => request.url === `/api/v1/projects/${projectId}/diagnoses`)
      .flush({ message: 'Project not found' }, { status: 404, statusText: 'Not Found' });
    await assertion;
  });
});
