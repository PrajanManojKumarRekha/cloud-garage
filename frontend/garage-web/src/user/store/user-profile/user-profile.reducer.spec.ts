import { User } from '../../shared/user-types';
import { userProfileActions } from './user-profile.actions';
import {
  initialUserProfileState,
  selectIsUserProfileLoading,
  userProfileFeature,
} from './user-profile.reducer';

describe('userProfileFeature', () => {
  const user: User = {
    id: 'user-1',
    displayName: 'Garage User',
    email: 'user@example.com',
  };

  it('marks a load request as loading and clears a stale error', () => {
    const state = userProfileFeature.reducer(
      { ...initialUserProfileState, error: 'Previous error', status: 'error' },
      userProfileActions.loadRequested(),
    );

    expect(state).toEqual({ user: null, error: null, status: 'loading' });
    expect(selectIsUserProfileLoading.projector(state.status)).toBe(true);
  });

  it('marks an update request as loading while preserving the current user', () => {
    const state = userProfileFeature.reducer(
      { user, error: null, status: 'success' },
      userProfileActions.updateRequested({ changes: { displayName: 'Updated User' } }),
    );

    expect(state).toEqual({ user, error: null, status: 'loading' });
  });

  it('stores the user after a successful request', () => {
    const state = userProfileFeature.reducer(
      { ...initialUserProfileState, status: 'loading' },
      userProfileActions.loadSucceeded({ user }),
    );

    expect(state).toEqual({ user, error: null, status: 'success' });
  });

  it('stores an error after a failed request', () => {
    const state = userProfileFeature.reducer(
      { user, error: null, status: 'loading' },
      userProfileActions.failed({ error: 'Unable to load profile' }),
    );

    expect(state).toEqual({ user, error: 'Unable to load profile', status: 'error' });
  });

  it('clears the initialized user on logout', () => {
    const state = userProfileFeature.reducer(
      { user, error: null, status: 'success' },
      userProfileActions.cleared(),
    );

    expect(state).toEqual(initialUserProfileState);
  });
});
