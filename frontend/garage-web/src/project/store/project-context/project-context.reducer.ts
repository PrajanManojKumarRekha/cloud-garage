import { createFeature, createReducer, on } from '@ngrx/store';
import { RequestStatus } from '../../../shared/types/request-status';
import { ProjectContextResponse } from '../../../shared/data-access/project/project.types';
import { projectContextActions as actions } from './project-context.actions';

export interface ProjectContextState {
  projectId: string | null;
  context: ProjectContextResponse | null;
  status: RequestStatus;
  error: string | null;
}

export const initialProjectContextState: ProjectContextState = {
  projectId: null,
  context: null,
  status: 'idle',
  error: null,
};

export const projectContextFeature = createFeature({
  name: 'projectContext',
  reducer: createReducer(
    initialProjectContextState,
    on(
      actions.loadStarted,
      actions.reloadRequested,
      (_state, { projectId }): ProjectContextState => ({
        projectId,
        context: null,
        status: 'loading',
        error: null,
      }),
    ),
    on(actions.loadSucceeded, (state, { projectId, context }): ProjectContextState =>
      projectId === state.projectId ? { ...state, context, status: 'success', error: null } : state,
    ),
    on(actions.loadFailed, (state, { projectId, error }): ProjectContextState =>
      projectId === state.projectId ? { ...state, context: null, status: 'error', error } : state,
    ),
  ),
});
