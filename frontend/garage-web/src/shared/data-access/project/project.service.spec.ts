import { TestBed } from '@angular/core/testing';
import { firstValueFrom, of } from 'rxjs';

import { ProjectApiClient } from './project-api.client';
import { ProjectService } from './project.service';
import { Project, ProjectContextResponse, ProjectDraft, ProjectPage } from './project.types';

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
  };
  let service: ProjectService;

  beforeEach(() => {
    api = {
      createProject: vi.fn().mockReturnValue(of(project)),
      updateProject: vi.fn().mockReturnValue(of(project)),
      listProjects: vi.fn().mockReturnValue(of(page)),
      getProjectById: vi.fn().mockReturnValue(of(project)),
      getProjectContext: vi.fn().mockReturnValue(of(context)),
    };
    TestBed.configureTestingModule({ providers: [{ provide: ProjectApiClient, useValue: api }] });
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

  it('retrieves the project context by project ID', async () => {
    await expect(firstValueFrom(service.getProjectContext(project.id))).resolves.toEqual(context);
    expect(api.getProjectContext).toHaveBeenCalledWith(project.id);
  });
});
