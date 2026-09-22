import { UserPreferences } from '../../shared/user-types';

export const userPreferencesActions = {
  loadRequested: () => ({ type: 'loadRequested' }) as const,
  loadSucceeded: (preferences: UserPreferences) =>
    ({ type: 'loadSucceeded', preferences }) as const,
  changed: (changes: Partial<UserPreferences>) => ({ type: 'changed', changes }) as const,
  saveRequested: () => ({ type: 'saveRequested' }) as const,
  saveSucceeded: () => ({ type: 'saveSucceeded' }) as const,
  failed: (error: string) => ({ type: 'failed', error }) as const,
};

export type UserPreferencesAction = ReturnType<
  (typeof userPreferencesActions)[keyof typeof userPreferencesActions]
>;
