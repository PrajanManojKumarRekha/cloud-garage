import { createActionGroup, emptyProps, props } from '@ngrx/store';

import { Project, ProjectDraft } from '../../shared/project-types';

export const createProjectActions = createActionGroup({
  source: 'Create Project',
  events: {
    'Create Requested': props<{ draft: ProjectDraft }>(),
    'Create Succeeded': props<{ project: Project }>(),
    'Create Failed': props<{ error: string }>(),
    Reset: emptyProps(),
  },
});
