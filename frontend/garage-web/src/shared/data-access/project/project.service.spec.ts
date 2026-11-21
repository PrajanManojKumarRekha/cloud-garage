import { TestBed } from '@angular/core/testing';
import { firstValueFrom, of, throwError } from 'rxjs';

import { IntegrationApiClient } from '../integration/integration-api.client';
import { ProjectApiClient } from './project-api.client';
import { ProjectService } from './project.service';
import {
  Project,
  ProjectContextResponse,
  ProjectDraft,
  ProjectPage,
  RepositoryDto,
} from './project.types';

describe('ProjectService', () => {
  const project: Project = {
    id: '0f070293-4040-4d38-8730-8085e49226a1',
    name: 'Payments API',
    description: 'Processes payments',
    architectureType: 'microservices',
  };
  const page: ProjectPage = {
    content: [project],
    page: 1,
    size: 20,
    totalElements: 21,
    totalPages: 2,
    last: true,
  };
  const context: ProjectContextResponse = {
    project,
    repositories: [],
    components: [],
    relationships: [],
    environments: [],
    integrations: [],
    databaseMetadata: [],
  };
  let api: {
    createProject: ReturnType<typeof vi.fn>;
    updateProject: ReturnType<typeof vi.fn>;
    listProjects: ReturnType<typeof vi.fn>;
    getProjectById: ReturnType<typeof vi.fn>;
    getProjectContext: ReturnType<typeof vi.fn>;
    createComponent: ReturnType<typeof vi.fn>;
    createDatabaseTable: ReturnType<typeof vi.fn>;
    createComponentRelationship: ReturnType<typeof vi.fn>;
    deleteComponentRelationship: ReturnType<typeof vi.fn>;
  };
  const repository: RepositoryDto = {
    id: '5e0a4d2c-8f0b-4c55-9a51-3f3f0ad3b8f1',
    name: 'project1',
    repositoryUrl: 'https://github.com/example/project1',
    provider: 'github',
    defaultBranch: 'master',
  };
  let integrations: { listRepositories: ReturnType<typeof vi.fn> };
  let service: ProjectService;

  beforeEach(() => {
    api = {
      createProject: vi.fn().mockReturnValue(of(project)),
      updateProject: vi.fn().mockReturnValue(of(project)),
      listProjects: vi.fn().mockReturnValue(of(page)),
      getProjectById: vi.fn().mockReturnValue(of(project)),
      getProjectContext: vi.fn().mockReturnValue(of(context)),
      createComponent: vi.fn(),
      createDatabaseTable: vi.fn(),
      createComponentRelationship: vi.fn(),
      deleteComponentRelationship: vi.fn(),
    };
    integrations = { listRepositories: vi.fn().mockReturnValue(of([repository])) };
    TestBed.configureTestingModule({
      providers: [
        { provide: ProjectApiClient, useValue: api },
        { provide: IntegrationApiClient, useValue: integrations },
      ],
    });
    service = TestBed.inject(ProjectService);
  });

  it('creates a project through the API client', async () => {
    const draft: ProjectDraft = {
      name: project.name,
      description: project.description,
      architectureType: project.architectureType,
    };
    await expect(firstValueFrom(service.createProject(draft))).resolves.toEqual(project);
    expect(api.createProject).toHaveBeenCalledWith(draft);
  });

  it('updates a project through the API client', async () => {
    const draft: ProjectDraft = {
      name: project.name,
      description: project.description,
      architectureType: project.architectureType,
    };
    await expect(firstValueFrom(service.updateProject(project.id, draft))).resolves.toEqual(
      project,
    );
    expect(api.updateProject).toHaveBeenCalledWith(project.id, draft);
  });

  it('lists the requested page', async () => {
    await expect(firstValueFrom(service.listProjects(1))).resolves.toEqual(page);
    expect(api.listProjects).toHaveBeenCalledWith(1);
  });

  it('retrieves a project by ID', async () => {
    await expect(firstValueFrom(service.getProjectById(project.id))).resolves.toEqual(project);
    expect(api.getProjectById).toHaveBeenCalledWith(project.id);
  });

  it('retrieves the project context with repositories from Repository Integration Service', async () => {
    await expect(firstValueFrom(service.getProjectContext(project.id))).resolves.toEqual({
      ...context,
      repositories: [repository],
    });
    expect(api.getProjectContext).toHaveBeenCalledWith(project.id);
    expect(integrations.listRepositories).toHaveBeenCalledWith(project.id);
  });

  it('still loads the project context when repositories cannot be listed', async () => {
    integrations.listRepositories.mockReturnValue(throwError(() => new Error('unavailable')));

    await expect(firstValueFrom(service.getProjectContext(project.id))).resolves.toEqual({
      ...context,
      repositories: [],
    });
  });

  it('creates a component through the API client', async () => {
    const request = {
      repositoryId: null,
      name: 'Orders',
      componentType: 'service' as const,
      description: null,
      technology: null,
      sourcePath: null,
    };
    const component = { id: '44444444-4444-4444-4444-444444444444', ...request };
    api.createComponent.mockReturnValue(of(component));
    await expect(firstValueFrom(service.createComponent(project.id, request))).resolves.toEqual(
      component,
    );
    expect(api.createComponent).toHaveBeenCalledWith(project.id, request);
  });

  it('creates and deletes component relationships through the API client', async () => {
    const request = {
      sourceComponentId: '44444444-4444-4444-4444-444444444444',
      targetComponentId: '55555555-5555-5555-5555-555555555555',
      relationshipType: 'DEPENDS_ON' as const,
    };
    const relationship = { id: '66666666-6666-6666-6666-666666666666', ...request };
    api.createComponentRelationship.mockReturnValue(of(relationship));
    api.deleteComponentRelationship.mockReturnValue(of(undefined));

    await expect(
      firstValueFrom(service.createComponentRelationship(project.id, request)),
    ).resolves.toEqual(relationship);
    await firstValueFrom(service.deleteComponentRelationship(project.id, relationship.id));

    expect(api.createComponentRelationship).toHaveBeenCalledWith(project.id, request);
    expect(api.deleteComponentRelationship).toHaveBeenCalledWith(project.id, relationship.id);
  });
});
