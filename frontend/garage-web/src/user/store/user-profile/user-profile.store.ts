import { computed, Injectable, signal } from '@angular/core';

import { UserProfileAction } from './user-profile.actions';
import {
  initialUserProfileState,
  selectIsUserProfileLoading,
  selectUserProfile,
  selectUserProfileError,
} from './user-profile.selectors';

@Injectable()
export class UserProfileStore {
  private readonly state = signal(initialUserProfileState);

  readonly error = computed(() => selectUserProfileError(this.state()));
  readonly isLoading = computed(() => selectIsUserProfileLoading(this.state()));
  readonly user = computed(() => selectUserProfile(this.state()));

  dispatch(action: UserProfileAction): void {
    switch (action.type) {
      case 'loadRequested':
      case 'updateRequested':
        this.state.update((state) => ({
          ...state,
          error: null,
          status: 'loading',
        }));
        break;
      case 'loadSucceeded':
      case 'updateSucceeded':
        this.state.set({ error: null, status: 'success', user: action.user });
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
