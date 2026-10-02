import { HttpErrorResponse } from '@angular/common/http';
import { Router } from '@angular/router';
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
        { provide: Router, useValue: { navigate: vi.fn().mockResolvedValue(true) } },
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
        error: 'Gateway unavailable',
      }),
    );
  });

  it('opens the created project details on success', async () => {
    const project: Project = { id: 'new-project', ...draft };
    const result = firstValueFrom(effects.openCreatedProject$);
    actions$.next(createProjectActions.createSucceeded({ project }));
    await result;
    expect(TestBed.inject(Router).navigate).toHaveBeenCalledWith(['/projects', project.id]);
  });

  it('ignores duplicate requests while creation is pending', async () => {
    let resolve!: (project: Project) => void;
    projectApiClient.createProject.mockReturnValue(
      new Promise<Project>((done) => {
        resolve = done;
      }),
    );
    const result = firstValueFrom(effects.createProject$);
    actions$.next(createProjectActions.createRequested({ draft }));
    actions$.next(createProjectActions.createRequested({ draft }));
    expect(projectApiClient.createProject).toHaveBeenCalledTimes(1);
    resolve({ id: 'new-project', ...draft });
    await result;
  });

  it('keeps listening after a failed request so the user can retry', async () => {
    const received: Action[] = [];
    projectApiClient.createProject.mockRejectedValueOnce(new HttpErrorResponse({ status: 400 }));
    const subscription = effects.createProject$.subscribe((action) => received.push(action));
    actions$.next(createProjectActions.createRequested({ draft }));
    await vi.waitFor(() => expect(received).toHaveLength(1));
    expect(received[0]).toEqual(
      createProjectActions.createFailed({
        error: 'The project could not be accepted. Check your details and try again.',
      }),
    );
    const project: Project = { id: 'new-project', ...draft };
    projectApiClient.createProject.mockResolvedValueOnce(project);
    actions$.next(createProjectActions.createRequested({ draft }));
    await vi.waitFor(() => expect(received).toHaveLength(2));
    expect(received[1]).toEqual(createProjectActions.createSucceeded({ project }));
    subscription.unsubscribe();
  });

  it('warns that a network failure may leave creation outcome uncertain', async () => {
    projectApiClient.createProject.mockRejectedValue(new HttpErrorResponse({ status: 0 }));
    const result = firstValueFrom(effects.createProject$);
    actions$.next(createProjectActions.createRequested({ draft }));
    await expect(result).resolves.toEqual(
      createProjectActions.createFailed({
        error:
          'Could not confirm project creation. Check Projects before retrying to avoid a duplicate.',
      }),
    );
  });
  it.each([
    [401, 'Your session has expired. Please sign in again.'],
    [403, 'You don’t have permission to do that.'],
    [429, 'Too many requests. Please wait a moment, then try again.'],
  ])('uses shared error guidance for status %s', async (status, message) => {
    projectApiClient.createProject.mockRejectedValue(new HttpErrorResponse({ status }));
    const result = firstValueFrom(effects.createProject$);
    actions$.next(createProjectActions.createRequested({ draft }));
    await expect(result).resolves.toEqual(createProjectActions.createFailed({ error: message }));
  });

  it('warns about uncertain creation after a timeout', async () => {
    const error = new Error('Timed out');
    error.name = 'TimeoutError';
    projectApiClient.createProject.mockRejectedValue(error);
    const result = firstValueFrom(effects.createProject$);
    actions$.next(createProjectActions.createRequested({ draft }));
    await expect(result).resolves.toEqual(
      createProjectActions.createFailed({
        error: 'Could not confirm project creation. Check Projects before retrying to avoid a duplicate.',
      }),
    );
  });

});
