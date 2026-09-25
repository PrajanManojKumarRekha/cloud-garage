import { createActionGroup, emptyProps, props } from '@ngrx/store';

import { UserPreferences } from '../../shared/user-types';

export const userPreferencesActions = createActionGroup({
  source: 'User Preferences',
  events: {
    'Load Requested': emptyProps(),
    'Load Succeeded': props<{ preferences: UserPreferences }>(),
    Changed: props<{ changes: Partial<UserPreferences> }>(),
    'Save Requested': emptyProps(),
    'Save Succeeded': emptyProps(),
    Failed: props<{ error: string }>(),
  },
});
