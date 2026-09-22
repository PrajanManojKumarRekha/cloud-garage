import { RequestStatus } from '../../../shared/types/request-status';
import { User } from '../../shared/user-types';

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

export const selectUserProfile = (state: UserProfileState): User | null => state.user;

export const selectUserProfileError = (state: UserProfileState): string | null => state.error;

export const selectIsUserProfileLoading = (state: UserProfileState): boolean =>
  state.status === 'loading';
