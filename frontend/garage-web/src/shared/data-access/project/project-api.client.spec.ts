import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { firstValueFrom } from 'rxjs';

import { PROJECT_IDENTITY_CONFIG, ProjectApiClient } from './project-api.client';
import { Project, ProjectComponentDto, ProjectContextResponse, ProjectPage } from './project.types';

describe('ProjectApiClient project reads', () => {
  let client: ProjectApiClient;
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
    client = TestBed.inject(ProjectApiClient);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('requests the first page sorted by name and preserves pagination metadata', async () => {
    const result = firstValueFrom(client.listProjects());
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
    const result = firstValueFrom(client.listProjects(2, 10));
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
    const result = firstValueFrom(client.getProjectById(project.id));
    const request = http.expectOne(`/api/v1/projects/${project.id}`);
    expect(request.request.method).toBe('GET');
    request.flush(project);
    await expect(result).resolves.toEqual(project);
  });

  it('encodes the project ID so it cannot change the request path', async () => {
    const result = firstValueFrom(client.getProjectById('a/b'));
    http.expectOne('/api/v1/projects/a%2Fb').flush(project);
    await result;
  });

  it('retrieves the project context through its encoded project URL', async () => {
    const context: ProjectContextResponse = {
      project,
      repositories: [],
      components: [],
      relationships: [],
      environments: [],
      integrations: [],
      databaseMetadata: [],
    };
    const result = firstValueFrom(client.getProjectContext(project.id));
    const request = http.expectOne(`/api/v1/projects/${project.id}/context`);
    expect(request.request.method).toBe('GET');
    request.flush(context);
    await expect(result).resolves.toEqual(context);

    const encoded = firstValueFrom(client.getProjectContext('a/b'));
    http.expectOne('/api/v1/projects/a%2Fb/context').flush(context);
    await encoded;
  });

  it('preserves HTTP errors so a page can distinguish a missing project', async () => {
    const result = firstValueFrom(client.getProjectById(project.id));
    const assertion = expect(result).rejects.toMatchObject({ status: 404 });
    http
      .expectOne(`/api/v1/projects/${project.id}`)
      .flush({ message: 'Project not found' }, { status: 404, statusText: 'Not Found' });
    await assertion;
  });

  it('creates a component and leaves the caller to the gateway', async () => {
    const request = {
      name: 'Project Service',
      componentType: 'SERVICE',
      description: null,
      technology: 'Spring Boot',
      sourcePath: 'backend/project-service',
      repositoryId: '5d0f8e2a-3b1c-4f6e-9a7d-2c4b6e8f0a12',
    };
    const created: ProjectComponentDto = {
      id: 'c1d2e3f4-0000-4000-8000-000000000001',
      name: 'Project Service',
      componentType: 'SERVICE',
      description: null,
      technology: 'Spring Boot',
      sourcePath: 'backend/project-service',
      repositoryId: '5d0f8e2a-3b1c-4f6e-9a7d-2c4b6e8f0a12',
    };

    const result = firstValueFrom(client.createComponent(project.id, request));
    const call = http.expectOne(`/api/v1/projects/${project.id}/components`);
    expect(call.request.method).toBe('POST');
    expect(call.request.body).toEqual(request);
    expect(call.request.headers.has('X-User-Id')).toBe(false);
    call.flush(created);

    await expect(result).resolves.toEqual(created);
  });
});

describe('ProjectApiClient project creation identity', () => {
  const ownerId = '00000000-0000-4000-8000-000000000010';
  const draft = {
    name: 'Garage',
    description: 'Cloud diagnostics',
    architectureType: 'monolith' as const,
  };

  function setup(production: boolean, mockProjectOwnerId: string | null) {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: PROJECT_IDENTITY_CONFIG, useValue: { production, mockProjectOwnerId } },
      ],
    });
    return {
      client: TestBed.inject(ProjectApiClient),
      http: TestBed.inject(HttpTestingController),
    };
  }

  it('posts the form through the relative gateway URL with the development owner header', async () => {
    const { client, http } = setup(false, ownerId);
    const result = firstValueFrom(client.createProject(draft));
    const request = http.expectOne('/api/v1/projects');
    expect(request.request.method).toBe('POST');
    expect(request.request.headers.get('X-User-Id')).toBe(ownerId);
    expect(request.request.body).toEqual(draft);
    const project = { id: '0f070293-4040-4d38-8730-8085e49226a1', ...draft };
    request.flush(project, { status: 201, statusText: 'Created' });
    await expect(result).resolves.toEqual(project);
    http.verify();
  });

  it('never sends the mock owner in production even if configured', async () => {
    const { client, http } = setup(true, ownerId);
    await expect(firstValueFrom(client.createProject(draft))).rejects.toThrow(
      'user identity is configured',
    );
    http.expectNone('/api/v1/projects');
    http.verify();
  });

  it('does not send an incomplete request when the development owner is missing', async () => {
    const { client, http } = setup(false, null);
    await expect(firstValueFrom(client.createProject(draft))).rejects.toThrow(
      'user identity is configured',
    );
    http.expectNone('/api/v1/projects');
    http.verify();
  });
});

describe('ProjectApiClient project updates', () => {
  const ownerId = '00000000-0000-4000-8000-000000000010';
  const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
  const draft = {
    name: 'Garage API',
    description: 'Updated cloud diagnostics',
    architectureType: 'hybrid' as const,
  };

  function setup(production: boolean, mockProjectOwnerId: string | null) {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: PROJECT_IDENTITY_CONFIG, useValue: { production, mockProjectOwnerId } },
      ],
    });
    return {
      client: TestBed.inject(ProjectApiClient),
      http: TestBed.inject(HttpTestingController),
    };
  }

  it('patches the encoded project URL with the draft and configured owner header', async () => {
    const { client, http } = setup(false, ownerId);
    const result = firstValueFrom(client.updateProject('project/one', draft));
    const request = http.expectOne('/api/v1/projects/project%2Fone');

    expect(request.request.method).toBe('PATCH');
    expect(request.request.headers.get('X-User-Id')).toBe(ownerId);
    expect(request.request.body).toEqual(draft);

    const updatedProject = { id: projectId, ...draft };
    request.flush(updatedProject);
    await expect(result).resolves.toEqual(updatedProject);
    http.verify();
  });

  it('does not send an update without the configured non-production owner', async () => {
    const { client, http } = setup(true, ownerId);
    await expect(firstValueFrom(client.updateProject(projectId, draft))).rejects.toThrow(
      'Project editing is unavailable until user identity is configured.',
    );
    http.expectNone(`/api/v1/projects/${projectId}`);
    http.verify();
  });
});
