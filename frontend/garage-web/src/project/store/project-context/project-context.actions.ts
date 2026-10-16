import { createActionGroup, props } from '@ngrx/store';
import { ProjectContextResponse } from '../../../shared/data-access/project/project.types';

export const projectContextActions = createActionGroup({
  source: 'Project Context',
  events: {
    'Load Requested': props<{ projectId: string }>(),
    'Reload Requested': props<{ projectId: string }>(),
    'Load Started': props<{ projectId: string }>(),
    'Load Succeeded': props<{ projectId: string; context: ProjectContextResponse }>(),
    'Load Failed': props<{ projectId: string; error: string }>(),
  },
});
