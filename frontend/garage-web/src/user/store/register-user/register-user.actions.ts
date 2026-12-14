import { createActionGroup, emptyProps, props } from '@ngrx/store';

import { RegisterUserRequest, User } from '../../shared/user-types';

export const registerUserActions = createActionGroup({
  source: 'Register User',
  events: {
    Submitted: props<{ request: RegisterUserRequest }>(),
    Succeeded: props<{ user: User }>(),
    Failed: props<{ error: string }>(),
    Reset: emptyProps(),
  },
});
