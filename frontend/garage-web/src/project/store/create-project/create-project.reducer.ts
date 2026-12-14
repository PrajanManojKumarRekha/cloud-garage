import { createFeature, createReducer, createSelector, on } from '@ngrx/store';

import { RequestStatus } from '../../../shared/types/request-status';
import { Project } from '../../../shared/data-access/project/project.types';
import { createProjectActions } from './create-project.actions';

export interface CreateProjectState {
  createdProject: Project | null;
  error: string | null;
  status: RequestStatus;
}

export const initialCreateProjectState: CreateProjectState = {
  createdProject: null,
  error: null,
  status: 'idle',
};

export const createProjectFeature = createFeature({
  name: 'createProject',
  reducer: createReducer(
    initialCreateProjectState,
    on(createProjectActions.createRequested, (state) => ({
      ...state,
      createdProject: null,
      error: null,
      status: 'loading' as const,
    })),
    on(createProjectActions.createSucceeded, (_state, { project }) => ({
      createdProject: project,
      error: null,
      status: 'success' as const,
    })),
    on(createProjectActions.createFailed, (state, { error }) => ({
      ...state,
      error,
      status: 'error' as const,
    })),
    on(createProjectActions.reset, () => initialCreateProjectState),
  ),
});

export const selectIsCreatingProject = createSelector(
  createProjectFeature.selectStatus,
  (status) => status === 'loading',
);
