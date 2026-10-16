import { createFeature, createReducer, on } from '@ngrx/store';
import { RequestStatus } from '../../../shared/types/request-status';
import { Project } from '../../../shared/data-access/project/project.types';
import { projectDetailsActions as actions } from './project-details.actions';

export interface ProjectDetailsState {
  project: Project | null;
  status: RequestStatus | 'not-found';
  error: string | null;
}

export const initialProjectDetailsState: ProjectDetailsState = {
  project: null,
  status: 'idle',
  error: null,
};

export const projectDetailsFeature = createFeature({
  name: 'projectDetails',
  reducer: createReducer(
    initialProjectDetailsState,
    on(actions.loadRequested, () => ({ project: null, status: 'loading' as const, error: null })),
    on(actions.loadSucceeded, (_state, { project }) => ({
      project,
      status: 'success' as const,
      error: null,
    })),
    on(actions.notFound, () => ({ project: null, status: 'not-found' as const, error: null })),
    on(actions.loadFailed, (_state, { error }) => ({
      project: null,
      status: 'error' as const,
      error,
    })),
  ),
});
