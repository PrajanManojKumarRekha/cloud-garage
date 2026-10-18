import { createFeature, createReducer, on } from '@ngrx/store';
import { RequestStatus } from '../../../shared/types/request-status';
import { DiagnosisPage } from '../../../shared/data-access/diagnosis/diagnosis.types';
import { diagnosisHistoryActions as actions } from './diagnosis-history.actions';

export interface DiagnosisHistoryState {
  projectId: string;
  requestedPage: number;
  result: DiagnosisPage | null;
  status: RequestStatus | 'not-found';
  error: string | null;
}

export const initialDiagnosisHistoryState: DiagnosisHistoryState = {
  projectId: '',
  requestedPage: 0,
  result: null,
  status: 'idle',
  error: null,
};

export const diagnosisHistoryFeature = createFeature({
  name: 'diagnosisHistory',
  reducer: createReducer(
    initialDiagnosisHistoryState,
    on(actions.loadRequested, (state, { projectId, page }) => ({
      projectId,
      requestedPage: page,
      // Never show another project's history while the new one loads.
      result: projectId === state.projectId ? state.result : null,
      status: 'loading' as const,
      error: null,
    })),
    on(actions.loadSucceeded, (state, { result }) => ({
      ...state,
      result,
      status: 'success' as const,
      error: null,
    })),
    on(actions.notFound, (state) => ({
      ...state,
      result: null,
      status: 'not-found' as const,
      error: null,
    })),
    on(actions.loadFailed, (state, { error }) => ({
      ...state,
      status: 'error' as const,
      error,
    })),
  ),
});
