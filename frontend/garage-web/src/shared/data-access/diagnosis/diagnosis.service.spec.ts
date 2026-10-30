import { TestBed } from '@angular/core/testing';
import { firstValueFrom, of } from 'rxjs';

import { DiagnosisApiClient } from './diagnosis-api.client';
import { DiagnosisService } from './diagnosis.service';
import { DiagnosisPage } from './diagnosis.types';

describe('DiagnosisService', () => {
  const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
  const page: DiagnosisPage = {
    content: [],
    page: 1,
    size: 20,
    totalElements: 21,
    totalPages: 2,
    last: true,
  };
  let api: {
    listProjectDiagnoses: ReturnType<typeof vi.fn>;
    createProjectDiagnosis: ReturnType<typeof vi.fn>;
    getProjectDiagnosis: ReturnType<typeof vi.fn>;
    getProjectDiagnosisResult: ReturnType<typeof vi.fn>;
    confirmProjectDiagnosisSpec: ReturnType<typeof vi.fn>;
  };
  let service: DiagnosisService;

  beforeEach(() => {
    api = {
      listProjectDiagnoses: vi.fn().mockReturnValue(of(page)),
      createProjectDiagnosis: vi.fn().mockReturnValue(of({})),
      getProjectDiagnosis: vi.fn().mockReturnValue(of({})),
      getProjectDiagnosisResult: vi.fn().mockReturnValue(of({})),
      confirmProjectDiagnosisSpec: vi.fn().mockReturnValue(of({})),
    };
    TestBed.configureTestingModule({ providers: [{ provide: DiagnosisApiClient, useValue: api }] });
    service = TestBed.inject(DiagnosisService);
  });

  it('lists the requested page of a project’s diagnoses', async () => {
    await expect(firstValueFrom(service.listProjectDiagnoses(projectId, 1))).resolves.toEqual(page);
    expect(api.listProjectDiagnoses).toHaveBeenCalledWith(projectId, 1);
  });

  it('creates a diagnosis through the API client for the selected project', async () => {
    await expect(
      firstValueFrom(service.createProjectDiagnosis(projectId, 'Find reliability risks')),
    ).resolves.toEqual({});
    expect(api.createProjectDiagnosis).toHaveBeenCalledWith(projectId, 'Find reliability risks');
  });

  it('gets diagnosis detail through the API client for the selected project', async () => {
    await firstValueFrom(service.getProjectDiagnosis(projectId, 'diagnosis-id'));
    expect(api.getProjectDiagnosis).toHaveBeenCalledWith(projectId, 'diagnosis-id');
  });

  it('gets a diagnosis result through the API client for the selected project', async () => {
    await firstValueFrom(service.getProjectDiagnosisResult(projectId, 'diagnosis-id'));
    expect(api.getProjectDiagnosisResult).toHaveBeenCalledWith(projectId, 'diagnosis-id');
  });

  it('confirms a diagnosis specification through the API client', async () => {
    await firstValueFrom(service.confirmProjectDiagnosisSpec(projectId, 'diagnosis-id'));
    expect(api.confirmProjectDiagnosisSpec).toHaveBeenCalledWith(projectId, 'diagnosis-id');
  });
});
