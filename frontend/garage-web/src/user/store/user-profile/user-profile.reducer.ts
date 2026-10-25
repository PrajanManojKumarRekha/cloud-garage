import { createFeature, createReducer, createSelector, on } from '@ngrx/store';

import { RequestStatus } from '../../../shared/types/request-status';
import { User } from '../../shared/user-types';
import { userProfileActions } from './user-profile.actions';

export interface UserProfileState {
  error: string | null;
  status: RequestStatus;
  user: User | null;
}

export const initialUserProfileState: UserProfileState = {
  error: null,
  status: 'idle',
  user: null,
};

export const userProfileFeature = createFeature({
  name: 'userProfile',
  reducer: createReducer(
    initialUserProfileState,
    on(userProfileActions.loadRequested, userProfileActions.updateRequested, (state) => ({
      ...state,
      error: null,
      status: 'loading' as const,
    })),
    on(
      userProfileActions.loadSucceeded,
      userProfileActions.updateSucceeded,
      (_state, { user }) => ({
        error: null,
        status: 'success' as const,
        user,
      }),
    ),
    on(userProfileActions.failed, (state, { error }) => ({
      ...state,
      error,
      status: 'error' as const,
    })),
    on(userProfileActions.cleared, () => initialUserProfileState),
  ),
});

export const selectIsUserProfileLoading = createSelector(
  userProfileFeature.selectStatus,
  (status) => status === 'loading',
);
