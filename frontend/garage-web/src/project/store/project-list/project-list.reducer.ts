import { createFeature, createReducer, on } from '@ngrx/store';
import { RequestStatus } from '../../../shared/types/request-status';
import { ProjectPage } from '../../../shared/data-access/project/project.types';
import { projectListActions } from './project-list.actions';

export interface ProjectListState {
  result: ProjectPage | null;
  requestedPage: number;
  status: RequestStatus;
  error: string | null;
}

export const initialProjectListState: ProjectListState = {
  result: null,
  requestedPage: 0,
  status: 'idle',
  error: null,
};

export const projectListFeature = createFeature({
  name: 'projectList',
  reducer: createReducer(
    initialProjectListState,
    on(projectListActions.loadRequested, (state, { page }) => ({
      ...state,
      requestedPage: page,
      status: 'loading' as const,
      error: null,
    })),
    on(projectListActions.loadSucceeded, (state, { result }) => ({
      ...state,
      result,
      status: 'success' as const,
      error: null,
    })),
    on(projectListActions.loadFailed, (state, { error }) => ({
      ...state,
      status: 'error' as const,
      error,
    })),
  ),
});
