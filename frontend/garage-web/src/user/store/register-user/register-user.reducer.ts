import { createFeature, createReducer, createSelector, on } from '@ngrx/store';

import { RequestStatus } from '../../../shared/types/request-status';
import { User } from '../../shared/user-types';
import { registerUserActions } from './register-user.actions';

export interface RegisterUserState {
  error: string | null;
  registeredUser: User | null;
  status: RequestStatus;
}

export const initialRegisterUserState: RegisterUserState = {
  error: null,
  registeredUser: null,
  status: 'idle',
};

export const registerUserFeature = createFeature({
  name: 'registerUser',
  reducer: createReducer(
    initialRegisterUserState,
    on(registerUserActions.submitted, (state) => ({
      ...state,
      error: null,
      registeredUser: null,
      status: 'loading' as const,
    })),
    on(registerUserActions.succeeded, (_state, { user }) => ({
      error: null,
      registeredUser: user,
      status: 'success' as const,
    })),
    on(registerUserActions.failed, (state, { error }) => ({
      ...state,
      error,
      status: 'error' as const,
    })),
    on(registerUserActions.reset, () => initialRegisterUserState),
  ),
});

export const selectIsRegisteringUser = createSelector(
  registerUserFeature.selectStatus,
  (status) => status === 'loading',
);
