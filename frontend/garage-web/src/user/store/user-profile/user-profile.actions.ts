import { User } from '../../shared/user-types';

export const userProfileActions = {
  loadRequested: () => ({ type: 'loadRequested' }) as const,
  loadSucceeded: (user: User) => ({ type: 'loadSucceeded', user }) as const,
  updateRequested: (changes: Partial<Pick<User, 'displayName' | 'email'>>) =>
    ({ type: 'updateRequested', changes }) as const,
  updateSucceeded: (user: User) => ({ type: 'updateSucceeded', user }) as const,
  failed: (error: string) => ({ type: 'failed', error }) as const,
};

export type UserProfileAction = ReturnType<
  (typeof userProfileActions)[keyof typeof userProfileActions]
>;
