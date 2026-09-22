import { RequestStatus } from '../../../shared/types/request-status';
import { UserPreferences } from '../../shared/user-types';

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

export const selectUserPreferences = (state: UserPreferencesState): UserPreferences =>
  state.preferences;

export const selectUserPreferencesError = (state: UserPreferencesState): string | null =>
  state.error;

export const selectAreUserPreferencesSaving = (state: UserPreferencesState): boolean =>
  state.status === 'loading';
