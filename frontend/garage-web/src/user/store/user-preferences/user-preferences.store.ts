import { computed, Injectable, signal } from '@angular/core';

import { UserPreferencesAction } from './user-preferences.actions';
import {
  initialUserPreferencesState,
  selectAreUserPreferencesSaving,
  selectUserPreferences,
  selectUserPreferencesError,
} from './user-preferences.selectors';

@Injectable()
export class UserPreferencesStore {
  private readonly state = signal(initialUserPreferencesState);

  readonly error = computed(() => selectUserPreferencesError(this.state()));
  readonly isSaving = computed(() => selectAreUserPreferencesSaving(this.state()));
  readonly preferences = computed(() => selectUserPreferences(this.state()));

  dispatch(action: UserPreferencesAction): void {
    switch (action.type) {
      case 'loadRequested':
      case 'saveRequested':
        this.state.update((state) => ({
          ...state,
          error: null,
          status: 'loading',
        }));
        break;
      case 'loadSucceeded':
        this.state.set({
          error: null,
          preferences: action.preferences,
          status: 'success',
        });
        break;
      case 'changed':
        this.state.update((state) => ({
          ...state,
          preferences: { ...state.preferences, ...action.changes },
        }));
        break;
      case 'saveSucceeded':
        this.state.update((state) => ({
          ...state,
          error: null,
          status: 'success',
        }));
        break;
      case 'failed':
        this.state.update((state) => ({
          ...state,
          error: action.error,
          status: 'error',
        }));
        break;
    }
  }
}
