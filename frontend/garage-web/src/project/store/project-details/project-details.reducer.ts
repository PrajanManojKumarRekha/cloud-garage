import { createFeature, createReducer, on } from '@ngrx/store';
import { RequestStatus } from '../../../shared/types/request-status';
import { Project } from '../../../shared/data-access/project/project.types';
import { projectDetailsActions as actions } from './project-details.actions';

export interface ProjectDetailsState {
  project: Project | null;
  status: RequestStatus | 'not-found';
  error: string | null;
  updateStatus: RequestStatus;
  updateError: string | null;
}

export const initialProjectDetailsState: ProjectDetailsState = {
  project: null,
  status: 'idle',
  error: null,
  updateStatus: 'idle',
  updateError: null,
};

export const projectDetailsFeature = createFeature({
  name: 'projectDetails',
  reducer: createReducer(
    initialProjectDetailsState,
    on(actions.loadRequested, () => ({
      ...initialProjectDetailsState,
      status: 'loading' as const,
    })),
    on(actions.loadSucceeded, (_state, { project }) => ({
      project,
      status: 'success' as const,
      error: null,
      updateStatus: 'idle' as const,
      updateError: null,
    })),
    on(actions.notFound, () => ({
      ...initialProjectDetailsState,
      status: 'not-found' as const,
    })),
    on(actions.loadFailed, (_state, { error }) => ({
      ...initialProjectDetailsState,
      status: 'error' as const,
      error,
    })),
    on(actions.updateRequested, (state, { id }) =>
      state.project?.id === id
        ? { ...state, updateStatus: 'loading' as const, updateError: null }
        : state,
    ),
    on(actions.updateSucceeded, (state, { id, project }) =>
      state.project?.id === id && project.id === id
        ? { ...state, project, updateStatus: 'success' as const, updateError: null }
        : state,
    ),
    on(actions.updateFailed, (state, { id, error }) =>
      state.project?.id === id
        ? { ...state, updateStatus: 'error' as const, updateError: error }
        : state,
    ),
  ),
});
