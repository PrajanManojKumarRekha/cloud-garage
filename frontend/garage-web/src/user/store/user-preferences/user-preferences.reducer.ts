import { createFeature, createReducer, createSelector, on } from '@ngrx/store';

import { RequestStatus } from '../../../shared/types/request-status';
import { UserPreferences } from '../../shared/user-types';
import { userPreferencesActions } from './user-preferences.actions';

export interface UserPreferencesState {
  error: string | null;
  preferences: UserPreferences;
  status: RequestStatus;
}

export const initialUserPreferencesState: UserPreferencesState = {
  error: null,
  preferences: {
    emailNotifications: true,
    theme: 'system',
  },
  status: 'idle',
};

export const userPreferencesFeature = createFeature({
  name: 'userPreferences',
  reducer: createReducer(
    initialUserPreferencesState,
    on(
      userPreferencesActions.loadRequested,
      userPreferencesActions.saveRequested,
      (state) => ({
        ...state,
        error: null,
        status: 'loading' as const,
      }),
    ),
    on(userPreferencesActions.loadSucceeded, (_state, { preferences }) => ({
      error: null,
      preferences,
      status: 'success' as const,
    })),
    on(userPreferencesActions.changed, (state, { changes }) => ({
      ...state,
      preferences: { ...state.preferences, ...changes },
    })),
    on(userPreferencesActions.saveSucceeded, (state) => ({
      ...state,
      error: null,
      status: 'success' as const,
    })),
    on(userPreferencesActions.failed, (state, { error }) => ({
      ...state,
      error,
      status: 'error' as const,
    })),
  ),
});

export const selectAreUserPreferencesSaving = createSelector(
  userPreferencesFeature.selectStatus,
  (status) => status === 'loading',
);
