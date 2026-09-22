import { RegisterUserRequest, User } from '../../shared/user-types';

export const registerUserActions = {
  submitted: (request: RegisterUserRequest) => ({ type: 'submitted', request }) as const,
  succeeded: (user: User) => ({ type: 'succeeded', user }) as const,
  failed: (error: string) => ({ type: 'failed', error }) as const,
  reset: () => ({ type: 'reset' }) as const,
};

export type RegisterUserAction = ReturnType<
  (typeof registerUserActions)[keyof typeof registerUserActions]
>;
