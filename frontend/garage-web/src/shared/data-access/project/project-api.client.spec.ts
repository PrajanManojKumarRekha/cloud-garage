import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { firstValueFrom } from 'rxjs';

import { ProjectApiClient } from './project-api.client';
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

  it('creates a component without setting X-User-Id', async () => {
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

describe('ProjectApiClient project writes', () => {
  const draft = {
    name: 'Garage',
    description: 'Cloud diagnostics',
    architectureType: 'monolith' as const,
  };

  function setup() {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    return {
      client: TestBed.inject(ProjectApiClient),
      http: TestBed.inject(HttpTestingController),
    };
  }

  it('posts a new project through the gateway without X-User-Id', async () => {
    const { client, http } = setup();
    const result = firstValueFrom(client.createProject(draft));
    const request = http.expectOne('/api/v1/projects');
    expect(request.request.method).toBe('POST');
    expect(request.request.headers.has('X-User-Id')).toBe(false);
    expect(request.request.body).toEqual(draft);
    const project = { id: '0f070293-4040-4d38-8730-8085e49226a1', ...draft };
    request.flush(project, { status: 201, statusText: 'Created' });
    await expect(result).resolves.toEqual(project);
    http.verify();
  });

  it('patches the encoded project URL without X-User-Id', async () => {
    const { client, http } = setup();
    const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
    const updated = {
      name: 'Garage API',
      description: 'Updated cloud diagnostics',
      architectureType: 'hybrid' as const,
    };
    const result = firstValueFrom(client.updateProject('project/one', updated));
    const request = http.expectOne('/api/v1/projects/project%2Fone');

    expect(request.request.method).toBe('PATCH');
    expect(request.request.headers.has('X-User-Id')).toBe(false);
    expect(request.request.body).toEqual(updated);

    const updatedProject = { id: projectId, ...updated };
    request.flush(updatedProject);
    await expect(result).resolves.toEqual(updatedProject);
    http.verify();
  });

  it('posts a component and a database table without X-User-Id', async () => {
    const { client, http } = setup();
    const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
    const componentId = '44444444-4444-4444-4444-444444444444';
    const componentResult = firstValueFrom(
      client.createComponent(projectId, {
        repositoryId: null,
        name: 'Orders',
        componentType: 'service',
        description: null,
        technology: 'Java',
        sourcePath: null,
      }),
    );
    const componentRequest = http.expectOne(`/api/v1/projects/${projectId}/components`);
    expect(componentRequest.request.method).toBe('POST');
    expect(componentRequest.request.headers.has('X-User-Id')).toBe(false);
    componentRequest.flush(
      {
        id: componentId,
        repositoryId: null,
        name: 'Orders',
        componentType: 'service',
        description: null,
        technology: 'Java',
        sourcePath: null,
      },
      { status: 201, statusText: 'Created' },
    );
    await componentResult;

    const tableResult = firstValueFrom(
      client.createDatabaseTable(projectId, componentId, {
        tableName: 'orders',
        schemaName: 'public',
        description: null,
      }),
    );
    const tableRequest = http.expectOne(
      `/api/v1/projects/${projectId}/components/${componentId}/database-tables`,
    );
    expect(tableRequest.request.method).toBe('POST');
    expect(tableRequest.request.headers.has('X-User-Id')).toBe(false);
    tableRequest.flush(
      {
        id: '55555555-5555-5555-5555-555555555555',
        databaseComponentId: componentId,
        tableName: 'orders',
        schemaName: 'public',
        description: null,
        columns: [],
        foreignKeys: [],
        indexes: [],
        createdAt: '2026-01-01T00:00:00.000Z',
        updatedAt: '2026-01-01T00:00:00.000Z',
      },
      { status: 201, statusText: 'Created' },
    );
    await tableResult;
    http.verify();
  });
});

describe('ProjectApiClient component relationships', () => {
  const projectId = '0f070293-4040-4d38-8730-8085e49226a1';
  const relationshipId = '66666666-6666-6666-6666-666666666666';
  let client: ProjectApiClient;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    client = TestBed.inject(ProjectApiClient);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('posts a relationship and leaves identity to the bearer token', async () => {
    const request = {
      sourceComponentId: '44444444-4444-4444-4444-444444444444',
      targetComponentId: '55555555-5555-5555-5555-555555555555',
      relationshipType: 'CALLS' as const,
    };
    const result = firstValueFrom(client.createComponentRelationship(projectId, request));
    const call = http.expectOne(`/api/v1/projects/${projectId}/component-relationships`);

    expect(call.request.method).toBe('POST');
    expect(call.request.body).toEqual(request);
    expect(call.request.headers.has('X-User-Id')).toBe(false);
    const created = { id: relationshipId, ...request };
    call.flush(created, { status: 201, statusText: 'Created' });
    await expect(result).resolves.toEqual(created);
  });

  it('deletes a relationship through its encoded URL', async () => {
    const result = firstValueFrom(client.deleteComponentRelationship(projectId, 'a/b'));
    const call = http.expectOne(`/api/v1/projects/${projectId}/component-relationships/a%2Fb`);

    expect(call.request.method).toBe('DELETE');
    expect(call.request.headers.has('X-User-Id')).toBe(false);
    call.flush(null, { status: 204, statusText: 'No Content' });
    await result;
  });
});
