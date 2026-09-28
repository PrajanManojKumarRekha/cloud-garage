import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { HttpProjectApiClient } from './http-project-api-client';
import { Project, ProjectPage } from './project-types';

describe('HttpProjectApiClient project reads', () => {
  let client: HttpProjectApiClient;
  let http: HttpTestingController;
  const project: Project = {
    id: '0f070293-4040-4d38-8730-8085e49226a1',
    name: 'Payments API',
    description: 'Processes payments',
    architectureType: 'microservices',
  };

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    client = TestBed.inject(HttpProjectApiClient);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('requests the first page sorted by name and preserves pagination metadata', async () => {
    const result = client.listProjects();
    const request = http.expectOne('/api/v1/projects?page=0&size=20&sort=name,asc');
    expect(request.request.method).toBe('GET');
    const page: ProjectPage = {
      content: [project],
      page: 0,
      size: 20,
      totalElements: 1,
      totalPages: 1,
      last: true,
    };
    request.flush(page);
    await expect(result).resolves.toEqual(page);
  });

  it('keeps name sorting when requesting a selected page and page size', async () => {
    const result = client.listProjects(2, 10);
    http.expectOne('/api/v1/projects?page=2&size=10&sort=name,asc').flush({
      content: [],
      page: 2,
      size: 10,
      totalElements: 20,
      totalPages: 2,
      last: true,
    });
    await result;
  });

  it('retrieves a project using its ID', async () => {
    const result = client.getProjectById(project.id);
    const request = http.expectOne(`/api/v1/projects/${project.id}`);
    expect(request.request.method).toBe('GET');
    request.flush(project);
    await expect(result).resolves.toEqual(project);
  });

  it('preserves HTTP errors so a page can distinguish a missing project', async () => {
    const result = client.getProjectById(project.id);
    const assertion = expect(result).rejects.toMatchObject({ status: 404 });
    http
      .expectOne(`/api/v1/projects/${project.id}`)
      .flush({ message: 'Project not found' }, { status: 404, statusText: 'Not Found' });
    await assertion;
  });
});
