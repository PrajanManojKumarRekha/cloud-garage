import { createActionGroup, emptyProps, props } from '@ngrx/store';

import { User } from '../../shared/user-types';

export const userProfileActions = createActionGroup({
  source: 'User Profile',
  events: {
    'Load Requested': emptyProps(),
    'Load Succeeded': props<{ user: User }>(),
    'Update Requested': props<{
      changes: Partial<Pick<User, 'displayName' | 'email'>>;
    }>(),
    'Update Succeeded': props<{ user: User }>(),
    Failed: props<{ error: string }>(),
    Cleared: emptyProps(),
  },
});
