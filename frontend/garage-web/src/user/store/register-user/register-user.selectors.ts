import { User } from '../../shared/user-types';
import { RequestStatus } from '../../../shared/types/request-status';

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

export const selectRegisteredUser = (state: RegisterUserState): User | null => state.registeredUser;

export const selectRegisterUserError = (state: RegisterUserState): string | null => state.error;

export const selectIsRegisteringUser = (state: RegisterUserState): boolean =>
  state.status === 'loading';
