import { createActionGroup, emptyProps, props } from '@ngrx/store';
import { Project } from '../../../shared/data-access/project/project.types';

export const projectDetailsActions = createActionGroup({
  source: 'Project Details',
  events: {
    'Load Requested': props<{ id: string }>(),
    'Load Succeeded': props<{ project: Project }>(),
    'Not Found': emptyProps(),
    'Load Failed': props<{ error: string }>(),
  },
});
