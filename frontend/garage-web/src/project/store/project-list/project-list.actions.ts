import { createActionGroup, props } from '@ngrx/store';
import { ProjectPage } from '../../../shared/data-access/project/project.types';

export const projectListActions = createActionGroup({
  source: 'Project List',
  events: {
    'Load Requested': props<{ page: number }>(),
    'Load Succeeded': props<{ result: ProjectPage }>(),
    'Load Failed': props<{ error: string }>(),
  },
});
