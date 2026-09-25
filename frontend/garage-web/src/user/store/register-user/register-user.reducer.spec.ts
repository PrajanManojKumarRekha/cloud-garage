import { RegisterUserRequest, User } from '../../shared/user-types';
import { registerUserActions } from './register-user.actions';
import {
  initialRegisterUserState,
  registerUserFeature,
  selectIsRegisteringUser,
} from './register-user.reducer';

describe('registerUserFeature', () => {
  const request: RegisterUserRequest = {
    displayName: 'Garage User',
    email: 'user@example.com',
  };

  const user: User = { id: 'user-1', ...request };

  it('marks a submission as loading and clears stale results', () => {
    const state = registerUserFeature.reducer(
      { registeredUser: user, error: 'Previous error', status: 'error' },
      registerUserActions.submitted({ request }),
    );

    expect(state).toEqual({ registeredUser: null, error: null, status: 'loading' });
    expect(selectIsRegisteringUser.projector(state.status)).toBe(true);
  });

  it('stores the registered user after success', () => {
    const state = registerUserFeature.reducer(
      { ...initialRegisterUserState, status: 'loading' },
      registerUserActions.succeeded({ user }),
    );

    expect(state).toEqual({ registeredUser: user, error: null, status: 'success' });
  });

  it('stores an error after failure', () => {
    const state = registerUserFeature.reducer(
      { ...initialRegisterUserState, status: 'loading' },
      registerUserActions.failed({ error: 'Unable to register user' }),
    );

    expect(state).toEqual({
      registeredUser: null,
      error: 'Unable to register user',
      status: 'error',
    });
  });

  it('returns to the initial state when reset', () => {
    const state = registerUserFeature.reducer(
      { registeredUser: user, error: null, status: 'success' },
      registerUserActions.reset(),
    );

    expect(state).toEqual(initialRegisterUserState);
  });
});
