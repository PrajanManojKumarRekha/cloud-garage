import { Project, ProjectDraft } from '../../../shared/data-access/project/project.types';
import { createProjectActions } from './create-project.actions';
import {
  createProjectFeature,
  initialCreateProjectState,
  selectIsCreatingProject,
} from './create-project.reducer';

describe('createProjectFeature', () => {
  const draft: ProjectDraft = {
    name: 'Payments API',
    description: 'Processes customer payments',
    architectureType: 'microservices',
  };

  const project: Project = {
    id: 'project-1',
    name: draft.name,
    description: draft.description,
    architectureType: 'microservices',
  };

  it('marks a create request as loading and clears stale results', () => {
    const previousState = {
      createdProject: project,
      error: 'Previous error',
      status: 'error' as const,
    };

    const state = createProjectFeature.reducer(
      previousState,
      createProjectActions.createRequested({ draft }),
    );

    expect(state).toEqual({
      createdProject: null,
      error: null,
      status: 'loading',
    });
    expect(selectIsCreatingProject.projector(state.status)).toBe(true);
  });

  it('stores the project after a successful request', () => {
    const state = createProjectFeature.reducer(
      { ...initialCreateProjectState, status: 'loading' },
      createProjectActions.createSucceeded({ project }),
    );

    expect(state).toEqual({
      createdProject: project,
      error: null,
      status: 'success',
    });
  });

  it('stores an error after a failed request', () => {
    const state = createProjectFeature.reducer(
      { ...initialCreateProjectState, status: 'loading' },
      createProjectActions.createFailed({ error: 'Unable to create project' }),
    );

    expect(state).toEqual({
      createdProject: null,
      error: 'Unable to create project',
      status: 'error',
    });
  });

  it('returns to the initial state when reset', () => {
    const state = createProjectFeature.reducer(
      {
        createdProject: project,
        error: null,
        status: 'success',
      },
      createProjectActions.reset(),
    );

    expect(state).toEqual(initialCreateProjectState);
  });
});
