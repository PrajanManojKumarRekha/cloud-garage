import { UserPreferences } from '../../shared/user-types';
import { userPreferencesActions } from './user-preferences.actions';
import {
  initialUserPreferencesState,
  selectAreUserPreferencesSaving,
  userPreferencesFeature,
} from './user-preferences.reducer';

describe('userPreferencesFeature', () => {
  const preferences: UserPreferences = {
    emailNotifications: false,
    theme: 'dark',
  };

  it('marks load and save requests as loading', () => {
    const loadingFromLoad = userPreferencesFeature.reducer(
      initialUserPreferencesState,
      userPreferencesActions.loadRequested(),
    );
    const loadingFromSave = userPreferencesFeature.reducer(
      initialUserPreferencesState,
      userPreferencesActions.saveRequested(),
    );

    expect(loadingFromLoad.status).toBe('loading');
    expect(loadingFromSave.status).toBe('loading');
    expect(selectAreUserPreferencesSaving.projector(loadingFromSave.status)).toBe(true);
  });

  it('stores loaded preferences', () => {
    const state = userPreferencesFeature.reducer(
      { ...initialUserPreferencesState, status: 'loading' },
      userPreferencesActions.loadSucceeded({ preferences }),
    );

    expect(state).toEqual({ preferences, error: null, status: 'success' });
  });

  it('merges preference changes into the current values', () => {
    const state = userPreferencesFeature.reducer(
      initialUserPreferencesState,
      userPreferencesActions.changed({ changes: { theme: 'light' } }),
    );

    expect(state.preferences).toEqual({ emailNotifications: true, theme: 'light' });
  });

  it('marks a save as successful', () => {
    const state = userPreferencesFeature.reducer(
      { ...initialUserPreferencesState, error: 'Previous error', status: 'loading' },
      userPreferencesActions.saveSucceeded(),
    );

    expect(state).toEqual({ ...initialUserPreferencesState, status: 'success' });
  });

  it('stores an error after failure', () => {
    const state = userPreferencesFeature.reducer(
      initialUserPreferencesState,
      userPreferencesActions.failed({ error: 'Unable to save preferences' }),
    );

    expect(state).toEqual({
      ...initialUserPreferencesState,
      error: 'Unable to save preferences',
      status: 'error',
    });
  });
});
