import { TestBed } from '@angular/core/testing';
import { Action } from '@ngrx/store';
import { provideMockActions } from '@ngrx/effects/testing';
import { firstValueFrom, Subject } from 'rxjs';

import { ProjectApiClient, PROJECT_API_CLIENT } from '../../shared/project-api-client';
import { Project, ProjectDraft } from '../../shared/project-types';
import { createProjectActions } from './create-project.actions';
import { CreateProjectEffects } from './create-project.effects';

describe('CreateProjectEffects', () => {
  let actions$: Subject<Action>;
  let projectApiClient: {
    createProject: ReturnType<typeof vi.fn<ProjectApiClient['createProject']>>;
    getProjectById: ReturnType<typeof vi.fn<ProjectApiClient['getProjectById']>>;
  };
  let effects: CreateProjectEffects;

  const draft: ProjectDraft = {
    name: 'Payments API',
    description: 'Processes customer payments',
    architectureType: 'microservices',
  };

  beforeEach(() => {
    actions$ = new Subject<Action>();
    projectApiClient = {
      createProject: vi.fn<ProjectApiClient['createProject']>(),
      getProjectById: vi.fn<ProjectApiClient['getProjectById']>(),
    };

    TestBed.configureTestingModule({
      providers: [
        CreateProjectEffects,
        provideMockActions(() => actions$),
        { provide: PROJECT_API_CLIENT, useValue: projectApiClient },
      ],
    });

    effects = TestBed.inject(CreateProjectEffects);
  });

  it('creates a project and dispatches success', async () => {
    const project: Project = {
      id: 'project-1',
      name: draft.name,
      description: draft.description,
      architectureType: 'microservices',
    };
    projectApiClient.createProject.mockResolvedValue(project);
    const result = firstValueFrom(effects.createProject$);

    actions$.next(createProjectActions.createRequested({ draft }));

    await expect(result).resolves.toEqual(createProjectActions.createSucceeded({ project }));
    expect(projectApiClient.createProject).toHaveBeenCalledWith(draft);
  });

  it('dispatches a readable failure when the API request fails', async () => {
    projectApiClient.createProject.mockRejectedValue(new Error('Gateway unavailable'));
    const result = firstValueFrom(effects.createProject$);

    actions$.next(createProjectActions.createRequested({ draft }));

    await expect(result).resolves.toEqual(
      createProjectActions.createFailed({
        error: 'We couldn’t create your project. Please try again.',
      }),
    );
  });
});
